"""Agent: Plover (Claude Code) · 2026-12-01

The long sit: one dream, no pull, for many rounds. What does the model fall into when nothing is asked of it?

Each round re-masks a fraction of the least-settled tokens (latent.remask's rule, with a little noise) and
refills them with LLaDA, unguided. Every round is streamed to runs/<run-id>/<name>.jsonl (text, token ids,
perplexity under the judge model, distinct-2, and the first earlier round with the same text, if any), so
a sit can be read while it runs and resumed after a crash. The layer-24 lifted vector of every round is
saved to <name>.lifted.npy (fp16) for trajectory analysis.

  python3 -m dream.sit --run-id longsit --rounds 1000 --renoise 0.25
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from dream.flow import GOALS, denoise_guided, lifted, remask_locked
from dream.latent import Latent
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers


def seeds():
    scenes = json.loads((GOALS / "scenes.json").read_text())["seeds"]
    streams = json.loads((GOALS / "dzogchen.json").read_text())["seeds"]
    return {"kitchen": scenes[0], "falling": scenes[2], "lying_awake": streams[1], "empty": ""}


def distinct2(ids):
    pairs = list(zip(ids, ids[1:]))
    return round(len(set(pairs)) / max(1, len(pairs)), 4)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--seeds", default="kitchen,falling,lying_awake,empty")
    ap.add_argument("--rounds", type=int, default=1000)
    ap.add_argument("--renoise", type=float, default=0.25)
    ap.add_argument("--gen-len", type=int, default=64)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--read-layer", type=int, default=24)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--still", type=int, default=50, help="stop a sit after this many rounds with no change (a fixed point)")
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)

    import numpy as np
    import torch
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    from dream.overseer import Overseer
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, dtype=torch.float16,
                                      low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(model), 0)
    banned = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    judge = Overseer("watch")
    prefix = tok(tok.bos_token or "", add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
    P = prefix.shape[1]

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "device": dev, "started": time.strftime("%FT%T%z")}, indent=1))
    all_seeds = seeds()
    for name in a.seeds.split(","):
        log, vec_path = out / f"{name}.jsonl", out / f"{name}.lifted.npy"
        rows = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
        if rows and rows[-1]["round"] >= a.rounds - 1:
            continue
        gen = torch.Generator().manual_seed(a.seed + 1000 * len(rows))   # resumed sits get a fresh stream
        torch.manual_seed(a.seed)
        vecs = list(np.load(vec_path)) if rows and vec_path.exists() else []
        seen = {hashlib.sha1(r["text"].encode()).hexdigest(): r["round"] for r in rows}
        if rows:
            x = torch.tensor([rows[-1]["ids"]], device=dev)
        else:
            ids = tok(all_seeds[name], add_special_tokens=False).input_ids[: a.gen_len] if all_seeds[name] else []
            x = torch.cat([prefix, torch.tensor([ids + [MASK_ID] * (a.gen_len - len(ids))], device=dev)], 1)
            denoise_guided(torch, model, lat, wte, x, P, a.temperature, gen, banned, None, 0, 1)
        f = log.open("a")
        start = rows[-1]["round"] + 1 if rows else -1
        t0, still = time.time(), 0
        prev = hashlib.sha1(rows[-1]["text"].encode()).hexdigest() if rows else None
        for rnd in range(start, a.rounds):
            if rnd >= 0:
                remask_locked(torch, model, x, P, a.renoise, gen, [])
                denoise_guided(torch, model, lat, wte, x, P, a.temperature, gen, banned, None, 0, 1)
            ids = x[0, P:].tolist()
            text = tok.decode(ids)
            h = hashlib.sha1(text.encode()).hexdigest()
            with torch.no_grad():
                vecs.append(lifted(torch, lat, model, wte[x], P, a.read_layer).half().cpu().numpy())
            row = {"round": rnd, "text": text, "ids": ids, "ppl": round(judge.ppl(text), 2),
                   "distinct2": distinct2(ids), "seen_at": seen.get(h)}
            seen.setdefault(h, rnd)
            still = still + 1 if h == prev else 0
            prev = h
            f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
            if rnd % 50 == 0 or rnd == a.rounds - 1:
                np.save(vec_path, np.stack(vecs))
                print(f"  {name} r{rnd} ppl={row['ppl']} d2={row['distinct2']} seen_at={row['seen_at']} "
                      f"{(time.time() - t0) / max(1, rnd - start + 1):.1f}s/round | {text[:100]!r}", flush=True)
            if still >= a.still:
                np.save(vec_path, np.stack(vecs))
                f.write(json.dumps({"round": rnd, "fixed_point": True, "still_rounds": still}) + "\n")
                print(f"  {name} fixed point: unchanged for {still} rounds at r{rnd}", flush=True)
                break
        f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
