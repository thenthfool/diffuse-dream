"""Agent: Plover (Claude Code) · 2026-11-29 · writes only to runs/

Deep dream for a masked-diffusion LLM (LLaDA-8B, Instruct or Base), variant A
(unguided), mechanism 1 (activation steering). It follows LLaDA's reference
low-confidence-remasking sampler: start fully masked, and at each step predict
every position, then commit the most confident masked ones.

Amplification: a forward hook on transformer block L adds  alpha * n_tok * d  to
the hidden state at every generated position, where n_tok is the mean per-token
hidden norm at that step and d is a unit direction:
  feature  d = top-K-sparse sign-preserving mean of the current hidden states over
           generated positions (re-derived each step: "amplify what's active")
  random   d = a fixed random unit vector per seed (matched norm). This is the control:
           anything it shares with `feature` is about perturbation, not these features
alpha = 0 is plain sampling at the same seed (the baseline).

Predictions (written before the first full grid, 2026-11-29):
  D1  At alpha 2, the top-20 recurring word 4-grams under `feature` differ from those under
      `random` (Jaccard < 0.3). If not, "attractors" are perturbation artifacts.
  D2  Perplexity under a separate AR model rises with alpha for both directions, and faster
      for `random` than `feature` at alpha 0.5 (amplifying what's active should stay more
      fluent than an arbitrary push of the same size).
  D3  At alpha 0, texts across 10 seeds share no 4-gram in more than 3 seeds (the prior isn't
      itself strongly attractor-like at this length).
  D4  Amplified positions commit earlier: the mean commit step of the first 25% of committed
      positions is lower at alpha 2 than at alpha 0.

  python3 -m dream.llada --run-id dream-smoke \
      --alphas 0,2 --directions feature,random --seeds 0 --gen-len 32 --steps 32
"""
from __future__ import annotations

import argparse
import os
import resource
import sys
import time
from importlib.metadata import version
from pathlib import Path

from dream.envelope import RunStore, finish, new_envelope

os.environ.setdefault("PYTORCH_MPS_HIGH_WATERMARK_RATIO", "0.0")
MODEL = "GSAI-ML/LLaDA-8B-Instruct"
MASK_ID = 126336


def patch_transformers():
    """Compatibility shims for LLaDA's remote code on current transformers
    (adapted from an earlier private loader)."""
    import inspect

    import transformers

    class TiedKeys:
        def __get__(self, inst, owner):
            if inst is None:
                return self
            v = getattr(inst, "_all_tied_weights_keys_cached", None) or getattr(inst, "_tied_weights_keys", {}) or {}
            return v if hasattr(v, "keys") else ({k: None for k in v} if isinstance(v, list) else {})

        def __set__(self, inst, value):
            inst._all_tied_weights_keys_cached = value

    if not hasattr(transformers.PreTrainedModel, "all_tied_weights_keys"):
        transformers.PreTrainedModel.all_tied_weights_keys = TiedKeys()
    old = transformers.PreTrainedModel._finalize_model_loading

    @classmethod
    def new_finalize(cls, model, *a, **kw):
        tie = model.tie_weights

        def safe_tie(*ta, **tk):
            sig = inspect.signature(tie)
            if not any(p.kind == p.VAR_KEYWORD for p in sig.parameters.values()):
                tk = {k: v for k, v in tk.items() if k in sig.parameters}
            return tie(*ta, **tk)

        model.tie_weights = safe_tie
        return old(model, *a, **kw)

    transformers.PreTrainedModel._finalize_model_loading = new_finalize


def find_blocks(model):
    for name, mod in model.named_modules():
        if name.endswith("transformer.blocks"):
            return mod
    raise RuntimeError("LLaDA transformer.blocks not found")


class Steer:
    """Forward hook adding alpha * n_tok * d at generated positions of one block."""

    def __init__(self, torch, start: int, topk: int):
        self.torch, self.start, self.topk = torch, start, topk
        self.alpha, self.mode, self.rand_dir, self.last_norm = 0.0, "feature", None, None

    def __call__(self, module, inputs, output):
        if self.alpha == 0:
            return None
        torch = self.torch
        h = output[0] if isinstance(output, tuple) else output
        g = h[:, self.start:, :]
        n_tok = g.float().norm(dim=-1).mean()
        if self.mode == "feature":
            m = g.float().mean(dim=1)                                   # (B, D)
            idx = m.abs().topk(self.topk, dim=-1).indices
            d = torch.zeros_like(m).scatter(-1, idx, m.gather(-1, idx))
        else:
            d = self.rand_dir.expand(g.shape[0], -1)
        d = d / d.norm(dim=-1, keepdim=True).clamp_min(1e-6)
        self.last_norm = float(n_tok)
        g2 = g + (self.alpha * n_tok * d).unsqueeze(1).to(g.dtype)
        h = torch.cat([h[:, :self.start, :], g2], dim=1)
        return (h,) + tuple(output[1:]) if isinstance(output, tuple) else h


def sample(torch, model, prompt_ids, gen_len, steps, temperature, gen, banned=(), init=None):
    """LLaDA low-confidence remasking, one block. Returns token ids and commit step per position.
    `banned` token ids get -inf logits (used to stop the Instruct model filling with EOS)."""
    dev = prompt_ids.device
    span = torch.full((1, gen_len), MASK_ID, dtype=torch.long, device=dev) if init is None \
        else torch.tensor([init], dtype=torch.long, device=dev)        # init: a partly re-masked previous dream
    x = torch.cat([prompt_ids, span], dim=1)
    P = prompt_ids.shape[1]
    commit = [-1] * gen_len
    n = int((span[0] == MASK_ID).sum())
    steps = max(1, min(steps, n))
    per_step = [n // steps + (1 if i < n % steps else 0) for i in range(steps)]
    for s, k in enumerate(per_step):
        masked = x[0] == MASK_ID
        if not masked.any():
            break
        logits = model(x).logits[0].float()
        if banned:
            logits[:, list(banned)] = float("-inf")
        noisy = logits
        if temperature > 0:
            u = torch.rand(logits.shape, generator=gen, device="cpu").to(dev).clamp(1e-10, 1)
            noisy = logits / temperature - torch.log(-torch.log(u))     # Gumbel-max sample
        x0 = noisy.argmax(-1)
        # confidence from the un-noised distribution, as in LLaDA's low_confidence remasking
        conf = torch.softmax(logits, -1).gather(-1, x0[:, None])[:, 0]
        conf = torch.where(masked, conf, torch.tensor(-1e9, device=dev))
        pick = conf.topk(min(k, int(masked.sum()))).indices
        x[0, pick] = x0[pick]
        for p in pick.tolist():
            commit[p - P] = s
    return x[0, P:].tolist(), commit


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=MODEL, help="e.g. GSAI-ML/LLaDA-8B-Base for the unconditional prior")
    ap.add_argument("--alphas", default="0,0.5,2")
    ap.add_argument("--directions", default="feature,random")
    ap.add_argument("--seeds", default="0,1,2,3,4,5,6,7,8,9")
    ap.add_argument("--layer", type=int, default=16)
    ap.add_argument("--topk", type=int, default=64)
    ap.add_argument("--gen-len", type=int, default=64)
    ap.add_argument("--steps", type=int, default=64)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--iterations", type=int, default=1,
                    help="dream loop: re-mask part of the output and denoise again, this many times in total")
    ap.add_argument("--renoise", type=float, default=0.5, help="fraction of positions re-masked between iterations")
    ap.add_argument("--shift", type=float, default=0.0,
                    help="DeepDream zoom: each pass, emit this fraction of the oldest tokens to the transcript, "
                         "shift the rest left and mask the freed tail (0 = loop in place)")
    ap.add_argument("--frame", choices=["bos", "chat"], default="bos")
    ap.add_argument("--user", default="", help="user-turn text for --frame chat (default: empty)")
    ap.add_argument("--allow-eos", action="store_true",
                    help="don't suppress <|endoftext|>/<|eot_id|> (with BOS only, the Instruct model then fills with EOS)")
    a = ap.parse_args(argv)

    import torch
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer

    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    t0 = time.time()
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, torch_dtype=torch.float16,
                                      low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False   # LLaDA's remote code reads it; current transformers doesn't set it
    print(f"loaded {a.model} on {dev} in {time.time() - t0:.0f}s", flush=True)
    if a.frame == "chat":   # minimal chat frame: an empty user turn, dream in the assistant span
        rendered = tok.apply_chat_template([{"role": "user", "content": a.user}], add_generation_prompt=True,
                                           tokenize=False)
        prompt_ids = tok(rendered, return_tensors="pt", add_special_tokens=False).input_ids.to(dev)
    else:                   # variant A as first specified: nothing but BOS
        rendered = tok.bos_token
        prompt_ids = torch.tensor([[tok.bos_token_id]], device=dev)
    print(f"frame={a.frame} prompt={rendered!r}", flush=True)
    banned = () if a.allow_eos else tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    steer = Steer(torch, start=prompt_ids.shape[1], topk=a.topk)
    find_blocks(model)[a.layer].register_forward_hook(steer)

    store = RunStore(Path(a.runs_dir), a.run_id)
    store.write_once("run-start.json", {"argv": sys.argv, "args": vars(a), "model": a.model, "device": dev})
    done = store.done_keys()
    model_meta = {"provider": "local", "surface": "torch-" + dev, "model_id": a.model, "quantization": "fp16",
                  "decoding": {"sampler": "llada-low-confidence-remask", "temperature": a.temperature,
                               "gen_len": a.gen_len, "steps": a.steps, "banned_token_ids": list(banned)},
                  "steering": {"mechanism": "activation-add", "layer": a.layer, "topk": a.topk},
                  "frame": a.frame,
                  "versions": {"torch": torch.__version__, "transformers": version("transformers")}}

    for seed in [int(s) for s in a.seeds.split(",")]:
        for direction in a.directions.split(","):
            for alpha in [float(x) for x in a.alphas.split(",")]:
                if alpha == 0 and direction != a.directions.split(",")[0]:
                    continue                      # one baseline per seed is enough
                arm = f"{direction if alpha else 'baseline'}-a{alpha:g}" + (f"-t{a.temperature:g}" if a.temperature != 1 else "")
                if (arm, f"dream-s{seed}", 0) in done:
                    continue
                torch.manual_seed(seed)
                gen = torch.Generator().manual_seed(seed)
                steer.alpha, steer.mode = alpha, direction
                steer.rand_dir = torch.nn.functional.normalize(
                    torch.randn(1, model.config.d_model, generator=torch.Generator().manual_seed(10_000 + seed)), dim=-1).to(dev)
                req = {"case_id": f"dream-s{seed}", "prompt": rendered, "kit_id": None}
                env = new_envelope(request=req, run_id=a.run_id, experiment_id="diffusion-deep-dream-A",
                                   arm=arm, replicate=0, seed=seed, model=model_meta,
                                   rendered_prompt=rendered, chat_template="llada-chat (empty user)" if a.frame == "chat" else "none (BOS only)")
                t1 = time.time()
                history = []
                with torch.no_grad():
                    ids, commit = sample(torch, model, prompt_ids, a.gen_len, a.steps, a.temperature, gen, banned)
                    history.append({"text": tok.decode(ids, skip_special_tokens=False), "token_ids": ids, "commit_step": commit})
                    transcript = []
                    for it in range(1, a.iterations):
                        sh = int(round(a.shift * a.gen_len))
                        transcript += ids[:sh]                       # scrolled out: kept as the long rollout
                        carry = ids[sh:]
                        k = int(round(a.renoise * len(carry)))
                        remask = set(torch.randperm(len(carry), generator=gen)[:k].tolist())
                        init = [MASK_ID if i in remask else t for i, t in enumerate(carry)] + [MASK_ID] * sh
                        n_mask = k + sh
                        ids, commit = sample(torch, model, prompt_ids, a.gen_len, max(1, a.steps * n_mask // a.gen_len),
                                             a.temperature, gen, banned, init=init)
                        history.append({"text": tok.decode(ids, skip_special_tokens=False), "token_ids": ids,
                                        "commit_step": commit, "remasked": sorted(remask), "shift": sh})
                    transcript += ids
                    if a.iterations > 1:
                        text = tok.decode(transcript, skip_special_tokens=False)
                dt = time.time() - t1
                if a.iterations <= 1:
                    text = tok.decode(ids, skip_special_tokens=False)
                finish(env, raw_text=text, stop_reason="steps", cost={
                    "latency_s": round(dt, 2), "s_per_step": round(dt / a.steps, 3),
                    "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, 1), "usd": 0.0})
                env["response"], env["parse_error"] = None, None   # free text: nothing to parse
                env["dream"] = {"direction": direction, "alpha": alpha, "token_ids": ids, "commit_step": commit,
                                "mean_token_norm_last_step": steer.last_norm,
                                "temperature": a.temperature, "iterations": history if a.iterations > 1 else None}
                store.append(env)
                print(f"s{seed} {arm:14} {dt:6.1f}s | {text[:110]!r}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
