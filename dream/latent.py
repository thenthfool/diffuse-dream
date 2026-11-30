"""Agent: Plover (Claude Code) · 2026-11-29 · writes only to runs/

Dreaming in LLaDA's latent space, StyleGAN-style.

  StyleGAN                          here
  --------------------------------  -------------------------------------------------------------
  W+ latent                         hidden states h_L (block L output) of the current text
  projector                         encode the current text, read h_L
  edit the latent                   gradient ascent on a per-position offset d added to h_L
  truncation trick                  ||d_i|| <= eps * ||h_i||  (ILO-style ball around the projection)
  synthesis network                 blocks L+1.. -> logits; the model decodes its own latent
  feed output back (DeepDream)      re-mask the least-confident tokens under the edited latent,
                                    denoise them with the edit still applied, repeat
  zoom                              --shift: emit the oldest tokens to a transcript, mask a new tail

Objectives (evaluated at a deeper layer M > L):
  amplify   0.5*||h_M||^2            (DeepDream objective_L2: "more of whatever you see")
  guide     cos(mean h_M, mean h_M(guide text))  (objective_guide: dream toward a text)
  away      the guide direction, descended (dream away from the guide)
  match     DeepDream objective_guide: each position's best cosine match among the guide's positions
  unmatch   match, descended
  random    projection of h_M on a fixed random direction (control, same budget)
  none      no edit; plain re-mask/denoise loop (control)

  python3 -m dream.latent --run-id latent-sea --seed-text "The kitchen was quiet." \
      --guide-text "the deep ocean, salt, tides, drowned bells" --objective guide --rounds 12
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from importlib.metadata import version
from pathlib import Path

from dream.envelope import RunStore, finish, new_envelope
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers


class _Stop(Exception):
    pass


class Latent:
    """Hooks: add `delta` to block L's output; optionally capture block M's output and stop."""

    def __init__(self, blocks, L):
        self.blocks, self.L = blocks, L
        self.delta = None
        self.capture_at = None
        self.h = {}
        self._hs = [blocks[L].register_forward_hook(self._edit)]

    def _edit(self, _m, _i, out):
        h = out[0] if isinstance(out, tuple) else out
        self.h["L"] = h
        if self.delta is not None:
            h = h + self.delta.to(h.dtype)
            return (h,) + tuple(out[1:]) if isinstance(out, tuple) else h

    def capture(self, model, x, M, embeds=False):
        self.h.pop("M", None)

        def grab(_m, _i, out):
            self.h["M"] = out[0] if isinstance(out, tuple) else out
            raise _Stop
        hk = self.blocks[M].register_forward_hook(grab)
        try:
            model(inputs_embeds=x) if embeds else model(x)
        except _Stop:
            pass
        finally:
            hk.remove()
        return self.h["M"]


def objective_fn(kind, torch, guide_mean=None, r=None, span=None, guide_feats=None):
    def pick(h):
        return h[0, span].float()
    if kind == "amplify":
        return lambda h: 0.5 * pick(h).pow(2).sum(-1).mean()
    if kind == "guide":                                   # guide_mean here is a unit direction
        return lambda h: (pick(h) @ guide_mean).mean()
    if kind == "away":                                    # same direction, descended: dream away from the guide
        return lambda h: -(pick(h) @ guide_mean).mean()
    if kind in ("match", "unmatch"):
        # DeepDream's objective_guide: each position matches its best guide position (cosine here,
        # since hidden-state norms vary a lot); "unmatch" descends the same quantity.
        y = torch.nn.functional.normalize(guide_feats.float(), dim=-1)
        sign = 1.0 if kind == "match" else -1.0
        return lambda h: sign * (torch.nn.functional.normalize(pick(h), dim=-1) @ y.T).max(dim=1).values.mean()
    if kind == "random":
        return lambda h: (pick(h) @ r).mean()
    raise ValueError(kind)


def edit_latent(torch, model, lat, x, M, obj, steps, lr, eps, span):
    """Find a per-position offset to h_L that raises obj(h_M), inside a ball of radius eps*||h_L||."""
    with torch.no_grad():
        lat.delta = None
        lat.capture(model, x, M)
        hn = lat.h["L"].float().norm(dim=-1, keepdim=True)          # (1, N, 1)
    d = torch.zeros_like(lat.h["L"], dtype=torch.float32)
    mask = torch.zeros_like(hn); mask[0, span] = 1                  # edit only the dream span
    for _ in range(steps):
        d.requires_grad_(True)
        lat.delta = d
        val = obj(lat.capture(model, x, M))
        (g,) = torch.autograd.grad(val, d)
        with torch.no_grad():
            g = g * mask
            g = g / g.norm(dim=-1, keepdim=True).clamp_min(1e-12)   # per-position normalized step
            d = d.detach() + lr * hn * g
            n = d.norm(dim=-1, keepdim=True)
            d = d * (eps * hn / n.clamp_min(1e-12)).clamp(max=1)    # project into the ball
    lat.delta = d.detach()
    return float(val)


def denoise(torch, model, x, P, k_steps, temperature, gen, banned, block=32):
    """LLaDA low-confidence remasking on the masked positions of x (in place), with whatever
    latent edit is installed. Returns the positions filled, in commit order."""
    dev = x.device
    n = int((x[0, P:] == MASK_ID).sum())
    k = max(1, -(-n // max(1, k_steps)))                  # tokens per step; k_steps<=0 means one per step
    if k_steps <= 0:
        k = 1
    order = []
    while True:
        masked = x[0] == MASK_ID
        if not masked.any():
            break
        with torch.no_grad():
            logits = model(x).logits[0].float()
        if banned:
            logits[:, list(banned)] = float("-inf")
        noisy = logits
        if temperature > 0:
            u = torch.rand(logits.shape, generator=gen).to(dev).clamp(1e-10, 1)
            noisy = logits / temperature - torch.log(-torch.log(u))
        x0 = noisy.argmax(-1)
        conf = torch.softmax(logits, -1).gather(-1, x0[:, None])[:, 0]
        # semi-autoregressive: only the leftmost block that still has masks is eligible
        first = int(masked.nonzero()[0])
        lo = P + ((first - P) // block) * block
        elig = masked.clone(); elig[:lo] = False; elig[lo + block:] = False
        conf = torch.where(elig, conf, torch.tensor(-1e9, device=dev))
        pick = conf.topk(min(k, int(elig.sum()))).indices
        x[0, pick] = x0[pick]
        order += (pick - P).tolist()
    return order


def remask(torch, model, x, P, frac, gen):
    """Mask the `frac` least-confident dream tokens under the current (edited) latent."""
    with torch.no_grad():
        lp = torch.log_softmax(model(x).logits[0, P:].float(), -1)
    cur = lp.gather(-1, x[0, P:, None])[:, 0]
    cur = cur + 0.5 * torch.rand(cur.shape, generator=gen).to(cur.device)   # a little noise in the choice
    k = max(1, int(round(frac * cur.numel())))
    idx = cur.topk(k, largest=False).indices
    x[0, P + idx] = MASK_ID
    return sorted(idx.tolist())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--seed-text", default="", help="text to start dreaming from (padded with masks to --gen-len)")
    ap.add_argument("--guide-text", default=None)
    ap.add_argument("--objective", default="amplify", help="amplify|guide|random|none (comma list = arms)")
    ap.add_argument("--frame", choices=["bos", "chat"], default="bos")
    ap.add_argument("--layer", type=int, default=12, help="L: where the latent is edited")
    ap.add_argument("--read-layer", type=int, default=24, help="M: where the objective is read")
    ap.add_argument("--gen-len", type=int, default=96)
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--opt-steps", type=int, default=4)
    ap.add_argument("--lr", type=float, default=0.15, help="step, as a fraction of ||h_L|| per position")
    ap.add_argument("--eps", type=float, default=0.2, help="ball radius, as a fraction of ||h_L||")
    ap.add_argument("--renoise", type=float, default=0.3)
    ap.add_argument("--shift", type=float, default=0.0)
    ap.add_argument("--denoise-steps", type=int, default=0, help="0 = one token per step")
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--overseer", default="", help="IDA-style oversight: coherence|meaning|watch (watch = score only, "
                    "never reject). A rejected round is rolled back. Empty = no overseer.")
    ap.add_argument("--ppl-ratio", type=float, default=2.0)
    ap.add_argument("--min-same", type=float, default=0.5)
    a = ap.parse_args(argv)

    import torch
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, torch_dtype=torch.float16,
                                      low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    blocks = find_blocks(model)
    lat = Latent(blocks, a.layer)
    banned = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))

    if a.frame == "chat":
        prompt = tok.apply_chat_template([{"role": "user", "content": ""}], add_generation_prompt=True, tokenize=False)
    else:
        prompt = tok.bos_token or ""
    p_ids = tok(prompt, add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
    P = p_ids.shape[1]
    seed_ids = tok(a.seed_text, add_special_tokens=False).input_ids[: a.gen_len] if a.seed_text else []
    span = slice(P, P + a.gen_len)

    guide_mean = guide_feats = None
    if a.guide_text:
        g_ids = tok(a.guide_text, add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
        with torch.no_grad():
            lat.delta = None
            guide_feats = lat.capture(model, torch.cat([p_ids, g_ids], 1), a.read_layer)[0, P:].float()
            guide_mean = guide_feats.mean(0)

    ov = None
    if a.overseer:
        from dream.overseer import Overseer
        ov = Overseer(a.overseer, ppl_ratio=a.ppl_ratio, min_p=a.min_same)

    store = RunStore(Path(a.runs_dir), a.run_id)
    store.write_once("run-start.json", {"argv": sys.argv, "args": vars(a), "device": dev})
    done = store.done_keys()
    meta = {"provider": "local", "surface": "torch-" + dev, "model_id": a.model, "quantization": "fp16",
            "method": "latent-dream-hL-edit",
            "params": {k: getattr(a, k) for k in ("layer", "read_layer", "opt_steps", "lr", "eps", "renoise",
                                                  "shift", "denoise_steps", "temperature", "gen_len")},
            "versions": {"torch": torch.__version__, "transformers": version("transformers")}}

    for seed in [int(s) for s in a.seeds.split(",")]:
        for kind in a.objective.split(","):
            arm = kind + (f"-t{a.temperature:g}" if a.temperature != 1 else "") + (f"-ov{a.overseer}" if ov else "")
            if (arm, f"seed{seed}", 0) in done:
                continue
            torch.manual_seed(seed)
            gen = torch.Generator().manual_seed(seed)
            r = None
            if kind == "random":
                r = torch.nn.functional.normalize(torch.randn(model.config.d_model if hasattr(model.config, "d_model") else 4096,
                                                              generator=torch.Generator().manual_seed(10_000 + seed)), dim=0).to(dev)
            gdir = None
            if kind in ("guide", "away"):
                with torch.no_grad():
                    lat.delta = None
                    x_s = torch.cat([p_ids, torch.tensor([seed_ids or [MASK_ID]], device=dev)], 1)
                    s_mean = lat.capture(model, x_s, a.read_layer)[0, P:].float().mean(0)
                gdir = torch.nn.functional.normalize(guide_mean - s_mean, dim=0)
            obj = None if kind == "none" else objective_fn(kind, torch, gdir, r, span, guide_feats)
            body = seed_ids + [MASK_ID] * (a.gen_len - len(seed_ids))
            x = torch.cat([p_ids, torch.tensor([body], device=dev)], 1)
            transcript, frames = [], []
            if ov is not None:
                ov.ref = None
            t1 = time.time()
            for rnd in range(a.rounds):
                lat.delta = None
                if (x[0, P:] == MASK_ID).any():                   # fill the canvas before the first edit
                    denoise(torch, model, x, P, a.denoise_steps, a.temperature, gen, banned)
                score = None
                if obj is not None:
                    score = edit_latent(torch, model, lat, x, a.read_layer, obj, a.opt_steps, a.lr, a.eps, span)
                if ov is not None and ov.ref is None:
                    ov.set_reference(tok.decode(x[0, P:].tolist()))   # the subject, before any edit
                before = x.clone()
                if a.shift > 0 and rnd > 0:
                    s = max(1, int(a.shift * a.gen_len))
                    transcript += x[0, P:P + s].tolist()
                    x[0, P:] = torch.cat([x[0, P + s:], torch.full((s,), MASK_ID, device=dev)])
                    if lat.delta is not None:
                        lat.delta = torch.cat([lat.delta[:, :P], lat.delta[:, P + s:], torch.zeros_like(lat.delta[:, :s])], 1)
                masked = remask(torch, model, x, P, a.renoise, gen)
                denoise(torch, model, x, P, a.denoise_steps, a.temperature, gen, banned)
                text = tok.decode(x[0, P:].tolist())
                verdict = None
                if ov is not None:
                    ok, sc = ov.judge(text)
                    verdict = {"accepted": ok, **sc, "proposed": None if ok else text}
                    if not ok:
                        x.copy_(before)                           # roll the round back
                        text = tok.decode(x[0, P:].tolist())
                frames.append({"round": rnd, "objective": score, "remasked": masked, "text": text, "overseer": verdict})
                print(f"  {arm} s{seed} r{rnd:02d} obj={score if score is None else round(score, 3)} | "
                      f"{text[:140]!r}", flush=True)
            lat.delta = None
            full = tok.decode(transcript + x[0, P:].tolist())
            env = new_envelope(request={"case_id": f"seed{seed}", "prompt": a.seed_text, "kit_id": None},
                               run_id=a.run_id, experiment_id="diffusion-deep-dream-C-latent", arm=arm,
                               replicate=0, seed=seed, model=meta, rendered_prompt=prompt,
                               chat_template=a.frame)
            finish(env, raw_text=full, stop_reason="rounds", cost={"latency_s": round(time.time() - t1, 2), "usd": 0.0})
            env["response"], env["parse_error"] = None, None
            env["dream"] = {"objective": kind, "guide_text": a.guide_text, "frames": frames,
                            "overseer": {"kind": a.overseer, "reference": ov.ref, "ppl_ratio": a.ppl_ratio,
                                         "min_same": a.min_same} if ov else None}
            store.append(env)
            print(f"\n=== {arm} seed{seed} ===\n{full}\n", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
