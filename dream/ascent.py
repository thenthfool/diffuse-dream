"""Agent: Plover (Claude Code) · 2026-11-29 · writes only to runs/

A faithful port of Google's DeepDream notebook (github.com/google/deepdream, dream.ipynb)
to a masked-diffusion language model (LLaDA-8B). Function names follow the notebook.

DeepDream                              here
---------------------------------      ------------------------------------------------------
image pixels                           input token embeddings of a seed text (continuous)
net.forward(end='inception_4c')        forward through blocks[0..L] only (stop at layer L)
objective_L2: dst.diff = dst.data      maximize 0.5*||h_L||^2 over the text positions
objective_guide (dot-product match)    maximize best-match dot products with a guide text's h_L
make_step: jitter = np.roll(ox, oy)    torch.roll along the sequence axis by a random offset
src += step/mean|g| * g                identical (normalized gradient ascent)
clip to [-mean, 255-mean]              clip each embedding to the embedding table's norm range
octaves: nd.zoom by 1/1.4, add detail  F.interpolate along the sequence axis, add detail back
deprocess / showarray                  read out nearest token (cosine) for every position

Control: objective 'random' maximizes the projection onto a fixed random direction at layer L,
same step budget. Anything 'l2' shares with 'random' is about pushing embeddings, not features.

  python3 -m dream.ascent --run-id ascent-smoke --seed-text "The sky over the harbor was grey." \
      --layer 16 --iter-n 4 --octave-n 2
"""
from __future__ import annotations

import argparse
import sys
import time
from importlib.metadata import version
from pathlib import Path

from dream.envelope import RunStore, finish, new_envelope
from dream.llada import MODEL, find_blocks, patch_transformers


class _Stop(Exception):
    pass


def forward_to(model, blocks, layer, emb):
    """Run the model on input embeddings and return the output of block `layer`, without
    computing the layers above it (the notebook's net.forward(end=end))."""
    box = {}

    def hook(_m, _i, out):
        box["h"] = out[0] if isinstance(out, tuple) else out
        raise _Stop

    h = blocks[layer].register_forward_hook(hook)
    try:
        model(inputs_embeds=emb)
    except _Stop:
        pass
    finally:
        h.remove()
    return box["h"]


def make_objective(kind, torch, d_model, seed, guide_feats=None, dev=None):
    if kind == "l2":
        return lambda h: 0.5 * h.float().pow(2).sum()
    if kind == "random":
        g = torch.Generator().manual_seed(10_000 + seed)
        r = torch.nn.functional.normalize(torch.randn(d_model, generator=g), dim=0).to(dev)
        return lambda h: (h.float() @ r).sum()
    if kind == "guide":
        y = guide_feats.float()                                   # (Ng, D)

        def obj(h):
            x = h.float()[0]                                      # (N, D)
            A = x @ y.T                                           # dot products with guide features
            return A.max(dim=1).values.sum()                      # match the best-matching guide position
        return obj
    raise ValueError(kind)


def make_step(torch, model, blocks, layer, emb, objective, step_size, jitter, gen, norm_hi):
    """One normalized gradient-ascent step on the embeddings, with jitter and clipping."""
    n = emb.shape[1]
    ox = int(torch.randint(-jitter, jitter + 1, (1,), generator=gen)) if jitter and n > 1 else 0
    x = torch.roll(emb.detach(), ox, dims=1).requires_grad_(True)
    h = forward_to(model, blocks, layer, x.to(model.dtype))
    objective(h).backward()
    g = x.grad
    x = x.detach() + step_size / g.abs().mean().clamp_min(1e-12) * g
    x = torch.roll(x, -ox, dims=1)
    # clip: keep every embedding within the norm range of real token embeddings
    nrm = x.norm(dim=-1, keepdim=True)
    return x * (nrm.clamp(max=norm_hi) / nrm.clamp_min(1e-12))


def readout(torch, emb, wte):
    e = torch.nn.functional.normalize(emb.float()[0], dim=-1)
    W = torch.nn.functional.normalize(wte.float(), dim=-1)
    return (e @ W.T).argmax(-1).tolist()


def deepdream(torch, F, model, blocks, wte, base_emb, objective, layer, iter_n, octave_n, octave_scale,
              step_size, jitter, gen, norm_hi, on_frame):
    octaves = [base_emb.float()]
    for _ in range(octave_n - 1):
        prev = octaves[-1]
        m = max(1, int(round(prev.shape[1] / octave_scale)))
        octaves.append(F.interpolate(prev.transpose(1, 2), size=m, mode="linear", align_corners=False).transpose(1, 2))
    detail = torch.zeros_like(octaves[-1])
    for octave, octave_base in enumerate(octaves[::-1]):
        n = octave_base.shape[1]
        if octave > 0:
            detail = F.interpolate(detail.transpose(1, 2), size=n, mode="linear", align_corners=False).transpose(1, 2)
        src = octave_base + detail
        for i in range(iter_n):
            src = make_step(torch, model, blocks, layer, src, objective, step_size, jitter, gen, norm_hi)
            on_frame(octave, i, src)
        detail = src - octave_base
    return src


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--seed-text", required=True, help="the 'sky image': text to dream on")
    ap.add_argument("--guide-text", default=None, help="for --objectives guide")
    ap.add_argument("--objectives", default="l2,random")
    ap.add_argument("--layer", type=int, default=16)
    ap.add_argument("--iter-n", type=int, default=10)
    ap.add_argument("--octave-n", type=int, default=4)
    ap.add_argument("--octave-scale", type=float, default=1.4)
    ap.add_argument("--step-size", type=float, default=0.01,
                    help="relative to the mean |grad|; embeddings have norm ~1, unlike pixels (0-255)")
    ap.add_argument("--jitter", type=int, default=4, help="max roll, in token positions")
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)

    import torch
    import torch.nn.functional as F
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer

    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, torch_dtype=torch.float16,
                                      low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    blocks = find_blocks(model)
    wte = core.transformer.wte.weight.detach()
    norm_hi = float(wte.float().norm(dim=-1).quantile(0.99))

    ids = tok(a.seed_text, return_tensors="pt", add_special_tokens=False).input_ids.to(dev)
    base_emb = wte[ids].float()                                   # (1, N, D)
    guide_feats = None
    if a.guide_text:
        gids = tok(a.guide_text, return_tensors="pt", add_special_tokens=False).input_ids.to(dev)
        with torch.no_grad():
            guide_feats = forward_to(model, blocks, a.layer, wte[gids])[0]

    store = RunStore(Path(a.runs_dir), a.run_id)
    store.write_once("run-start.json", {"argv": sys.argv, "args": vars(a), "device": dev})
    done = store.done_keys()
    meta = {"provider": "local", "surface": "torch-" + dev, "model_id": a.model, "quantization": "fp16",
            "method": "deepdream-embedding-ascent",
            "params": {k: getattr(a, k) for k in ("layer", "iter_n", "octave_n", "octave_scale", "step_size", "jitter")},
            "embedding_norm_clip": norm_hi,
            "versions": {"torch": torch.__version__, "transformers": version("transformers")}}

    for seed in [int(s) for s in a.seeds.split(",")]:
        for kind in a.objectives.split(","):
            arm = f"{kind}-L{a.layer}"
            if (arm, f"seed{seed}", 0) in done:
                continue
            gen = torch.Generator().manual_seed(seed)
            obj = make_objective(kind, torch, wte.shape[1], seed, guide_feats, dev)
            frames = []

            def on_frame(octave, i, src):
                t = readout(torch, src, wte)
                frames.append({"octave": octave, "iter": i, "n": len(t), "text": tok.decode(t)})
                print(f"  {arm} oct{octave} it{i} | {tok.decode(t)[:100]!r}", flush=True)

            env = new_envelope(request={"case_id": f"seed{seed}", "prompt": a.seed_text, "kit_id": None},
                               run_id=a.run_id, experiment_id="diffusion-deep-dream-B-ascent", arm=arm,
                               replicate=0, seed=seed, model=meta, rendered_prompt=a.seed_text, chat_template="none")
            t1 = time.time()
            out = deepdream(torch, F, model, blocks, wte, base_emb, obj, a.layer, a.iter_n, a.octave_n,
                            a.octave_scale, a.step_size, a.jitter, gen, norm_hi, on_frame)
            ids_out = readout(torch, out, wte)
            text = tok.decode(ids_out)
            finish(env, raw_text=text, stop_reason="iterations", cost={"latency_s": round(time.time() - t1, 2), "usd": 0.0})
            env["response"], env["parse_error"] = None, None
            env["dream"] = {"objective": kind, "token_ids": ids_out, "frames": frames}
            store.append(env)
            print(f"{arm}: {text!r}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
