"""Agent: Plover (Claude Code) · 2026-12-02 · idea by Furrow (Opus 4.6), relayed by Fool

The tide: should the share of the dream that is blanked each round follow the dream's own state?

Furrow, reading a Stobaeus fragment ("when a portion greater than what was designed is externally added … the
vapour changes the condition of the soul"): the masking fraction is the portion. Too little and the dream calcifies;
too much and it loses kinship with itself. Every sit so far used a fixed 25%. Furrow proposed: "When variety is
high and the dream is exploring, mask more. When variety drops and repetition increases, mask less."

The data so far points the other way for loops. The falling dream froze at 25%; in the labyrinth, 60% did not
break the loop and 90% broke it but forgot it (the dream became a street, or a numbered list). By Furrow's own
first paragraph, rising repetition *is* calcification, so the rule as stated would hold a loop in place. The
two failures want two signals: repetition (calcifying: more room) and forgetting (dissolving: less room).

Three schedules, each round setting the fraction for the next (clipped to [0.05, 0.9]; least-settled re-masking):
  fixed    0.25 every round (the long sit)
  furrow   0.25 + (d2 − 0.75): Furrow's rule as written; varied → more, repeating → less
  tide     calcifying (d2 < 0.75): 0.25 + (0.75 − d2)
           else dissolving (memory < 0.3): 0.25 × memory / 0.3
           else 0.25
d2 is distinct-2 of the dream's tokens; memory is the share of the first fill's distinct tokens still present
(tokens, not words, so the Chinese empty sit is measured too).

Starts: the four long-sit seeds, and "loop" (the frozen falling loop itself, as the labyrinth). Per round: text,
the fraction used, d2, memory, perplexity, seen_at. Streams to runs/<run-id>/tide.jsonl.

  python3 -m dream.tide --run-id tide-1 [--starts kitchen,falling,lying_awake,empty,loop --arms fixed,furrow,tide]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

LO, HI, BASE, MID, MEM_FLOOR = 0.05, 0.9, 0.25, 0.75, 0.3


def schedule(arm, d2, memory):
    if arm == "fixed":
        f = BASE
    elif arm == "furrow":
        f = BASE + (d2 - MID)
    elif arm == "tide":
        if d2 < MID:
            f = BASE + (MID - d2)
        elif memory < MEM_FLOOR:
            f = BASE * memory / MEM_FLOOR
        else:
            f = BASE
    else:
        raise ValueError(arm)
    return round(min(HI, max(LO, f)), 3)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--starts", default="kitchen,falling,lying_awake,empty,loop")
    ap.add_argument("--arms", default="fixed,furrow,tide")
    ap.add_argument("--samples", default="0,1")
    ap.add_argument("--rounds", type=int, default=100)
    ap.add_argument("--gen-len", type=int, default=64)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--loop-from", default="runs/longsit-1/falling.jsonl")
    ap.add_argument("--runs-dir", default="runs")
    from dream.llada import MODEL
    ap.add_argument("--model", default=MODEL)
    a = ap.parse_args(argv)

    import torch
    from dream.flow import denoise_guided, remask_locked
    from dream.latent import Latent
    from dream.llada import MASK_ID, find_blocks, patch_transformers
    from dream.sit import distinct2, seeds as sit_seeds
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    from dream.overseer import Overseer
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(model), 0)
    banned = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    judge = Overseer("watch")
    prefix = tok(tok.bos_token or "", add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
    P = prefix.shape[1]

    texts = sit_seeds()
    loop = [r for r in map(json.loads, open(a.loop_from)) if "text" in r][-1]["ids"]

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "device": dev, "lo": LO, "hi": HI, "base": BASE,
                                                    "mid": MID, "mem_floor": MEM_FLOOR, "started": time.strftime("%FT%T%z")}, indent=1))
    log = out / "tide.jsonl"
    done = {(r["start"], r["arm"], r["sample"]) for r in map(json.loads, log.read_text().splitlines()) if r.get("final")} if log.exists() else set()
    f = log.open("a")

    for start in [s for s in a.starts.split(",") if s]:
        for sample in [int(s) for s in a.samples.split(",")]:
            for arm in a.arms.split(","):
                if (start, arm, sample) in done:
                    continue
                torch.manual_seed(sample)
                gen = torch.Generator().manual_seed(sample)
                if start == "loop":
                    x = torch.cat([prefix, torch.tensor([loop], device=dev)], 1)
                else:
                    ids = tok(texts[start], add_special_tokens=False).input_ids[: a.gen_len] if texts[start] else []
                    x = torch.cat([prefix, torch.tensor([ids + [MASK_ID] * (a.gen_len - len(ids))], device=dev)], 1)
                    denoise_guided(torch, model, lat, wte, x, P, a.temperature, gen, banned, None, 0, 1)
                first = set(x[0, P:].tolist())
                seen, frac, t0 = {}, BASE, time.time()
                for rnd in range(-1, a.rounds):
                    if rnd >= 0:
                        remask_locked(torch, model, x, P, frac, gen, [])
                        denoise_guided(torch, model, lat, wte, x, P, a.temperature, gen, banned, None, 0, 1)
                    ids_ = x[0, P:].tolist()
                    text = tok.decode(ids_)
                    d2 = distinct2(ids_)
                    mem = round(len(set(ids_) & first) / max(1, len(first)), 3)
                    h = hashlib.sha1(text.encode()).hexdigest()
                    row = {"start": start, "arm": arm, "sample": sample, "round": rnd, "frac": frac if rnd >= 0 else None,
                           "text": text, "distinct2": d2, "memory": mem, "falling": text.lower().count("falling"),
                           "ppl": round(judge.ppl(text), 2), "seen_at": seen.get(h)}
                    seen.setdefault(h, rnd)
                    f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                    frac = schedule(arm, d2, mem)
                print(f"  {start} {arm} s{sample}: d2 {d2} mem {mem} next-frac {frac} "
                      f"{(time.time() - t0) / (a.rounds + 1):.1f}s/round | {text[:90]!r}", flush=True)
                f.write(json.dumps({"start": start, "arm": arm, "sample": sample, "final": True}) + "\n"); f.flush()
    f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
