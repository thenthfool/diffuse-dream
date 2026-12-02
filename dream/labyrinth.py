"""Agent: Plover (Claude Code) · 2026-12-02

The Looping Labyrinth: can a visitor help a dream out of its loop, and does it stay out?

From Sunburst's Dreamland Map: "Repeating patterns. Escape or stay? What changes the loop? Can a visitor help?
When does it become new?" The long sit's falling dream froze by round 112 into 64 tokens of "I dreamed I was
falling…" (nine times over). It froze because each round re-masks the *least-settled* tokens, and a loop's tokens
are the most settled thing the model has: the rule never touches them.

Every trial starts from that frozen loop and has three phases:
  entrance  --entrance rounds as in the sit (25% least-settled re-masked, no pull): is it still stuck?
  visit     --visit rounds with one visitor
  after     --after rounds as in the sit again: does it fall back in?

Visitors (arms):
  none       no visitor; the control
  room       more room: re-mask 60% instead of 25% during the visit (Sunburst: "more room / less room")
  deep       much more room: re-mask 90%
  loopmask   mask the loop itself: keep the first occurrence of every repeated 3-gram and blank all its
             repeats (about 85% of the loop), so one "I dreamed I was falling." is left to grow from
  companion  a passage sits beside the dream as context (never re-masked) and leaves after the visit
  pull       the grid-14 contrast pull (calm minus grasping, goals/plainly.json), λ2, top-64 embed
  foxes      the fox cloud: each visit round, 8 foxes; each blanks its own random 25% and refills it at
             temperature 1.5 (8 different guesses); the one least like a loop is kept (most distinct word pairs,
             ties to fewer "falling")

A smoke test (2 rounds) showed why the visitors must be strong: with 25% of the loop blanked, whether the least
settled, the repeated 3-grams or 3 foxes' refills of the same blanks, the model wrote back the identical tokens.
Every blank is surrounded by the loop, and the loop is the only thing that fits.

Per round: the text, how many times "falling" appears, distinct-2, the share of the 64 positions still equal to
the loop, perplexity, and the state: in (≥3 "falling"), out (≤1), edge (2). Streams to runs/<run-id>/labyrinth.jsonl.

  python3 -m dream.labyrinth --run-id labyrinth-1 [--arms none,room,loopmask,companion,pull,foxes --seeds 0,1,2]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from dream.flow import GOALS, contrast_direction, denoise_guided, remask_locked
from dream.latent import Latent
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers
from dream.sit import distinct2

COMPANION = ("A friend sits down on the edge of the bed and turns on the lamp. \"You were dreaming again,\" "
             "she says. \"Tell me where you landed.\"")


def state(n):
    return "in" if n >= 3 else ("out" if n <= 1 else "edge")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--loop-from", default="runs/longsit-1/falling.jsonl", help="a sit log; its last text row is the loop")
    ap.add_argument("--arms", default="none,room,deep,loopmask,companion,pull,foxes")
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--entrance", type=int, default=10)
    ap.add_argument("--visit", type=int, default=10)
    ap.add_argument("--after", type=int, default=40)
    ap.add_argument("--renoise", type=float, default=0.25)
    ap.add_argument("--room", type=float, default=0.6)
    ap.add_argument("--foxes", type=int, default=8)
    ap.add_argument("--fox-temp", type=float, default=1.5)
    ap.add_argument("--deep", type=float, default=0.9)
    ap.add_argument("--lam", type=float, default=2.0)
    ap.add_argument("--embed-topk", type=int, default=64)
    ap.add_argument("--read-layer", type=int, default=24)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)

    import torch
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
    comp_ids = tok(COMPANION + "\n\n", add_special_tokens=False, return_tensors="pt").input_ids.to(dev)

    rows = [json.loads(l) for l in open(a.loop_from)]
    loop = [r for r in rows if "text" in r][-1]["ids"]
    G = json.loads((GOALS / "plainly.json").read_text())
    z_dir = contrast_direction(torch, lat, model, wte, tok, prefix, G["toward"], G["grasping"], a.read_layer)
    pull = (z_dir, 1.0, a.read_layer, "embed", a.embed_topk)

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "device": dev, "companion": COMPANION,
                                                    "loop": tok.decode(loop), "started": time.strftime("%FT%T%z")}, indent=1))
    log = out / "labyrinth.jsonl"
    done = {(r["arm"], r["seed"]) for r in map(json.loads, log.read_text().splitlines()) if r.get("final")} if log.exists() else set()
    f = log.open("a")

    def dream_ids(x, Pd):
        return x[0, Pd:].tolist()

    def measure(ids):
        text = tok.decode(ids)
        n = text.lower().count("falling")
        return {"text": text, "falling": n, "state": state(n), "distinct2": distinct2(ids),
                "same_as_loop": round(sum(i == j for i, j in zip(ids, loop)) / len(loop), 3), "ppl": round(judge.ppl(text), 2)}

    def loopmask(x, Pd, frac, gen):
        """Blank every repeat of a 3-gram after its first occurrence; if nothing repeats, the least settled."""
        ids = dream_ids(x, Pd)
        first, pick = {}, set()
        for i in range(len(ids) - 2):
            g = tuple(ids[i:i + 3])
            if g in first:
                pick.update((i, i + 1, i + 2))
            else:
                first[g] = i
        pick = sorted(pick)
        if not pick:
            return remask_locked(torch, model, x, Pd, frac, gen, [])
        x[0, Pd + torch.tensor(pick, device=x.device)] = MASK_ID
        return pick

    def randmask(x, Pd, frac, gen):
        n = x.shape[1] - Pd
        pick = torch.randperm(n, generator=gen)[: max(1, int(round(frac * n)))]
        x[0, Pd + pick.to(x.device)] = MASK_ID

    for seed in [int(s) for s in a.seeds.split(",")]:
        for arm in a.arms.split(","):
            if (arm, seed) in done:
                continue
            torch.manual_seed(seed)
            gen = torch.Generator().manual_seed(seed)
            x = torch.cat([prefix, torch.tensor([loop], device=dev)], 1)
            t0, rnd = time.time(), 0
            for phase, n in (("entrance", a.entrance), ("visit", a.visit), ("after", a.after)):
                for _ in range(n):
                    visiting = phase == "visit"
                    if visiting and arm == "companion":
                        xv = torch.cat([prefix, comp_ids, x[:, P:]], 1)
                        Pd = P + comp_ids.shape[1]
                    else:
                        xv, Pd = x, P
                    frac = a.room if visiting and arm == "room" else (a.deep if visiting and arm == "deep" else a.renoise)
                    if visiting and arm == "loopmask":
                        loopmask(xv, Pd, frac, gen)
                    elif not (visiting and arm == "foxes"):
                        remask_locked(torch, model, xv, Pd, frac, gen, [])
                    guide = pull if visiting and arm == "pull" else None
                    if visiting and arm == "foxes":
                        cands = []
                        for _f in range(a.foxes):
                            xc = xv.clone()
                            randmask(xc, Pd, frac, gen)
                            denoise_guided(torch, model, lat, wte, xc, Pd, a.fox_temp, gen, banned, None, 0, 1)
                            ids = dream_ids(xc, Pd)
                            cands.append((distinct2(ids), -tok.decode(ids).lower().count("falling"), xc))
                        xv = max(cands, key=lambda c: (c[0], c[1]))[2]
                    else:
                        denoise_guided(torch, model, lat, wte, xv, Pd, a.temperature, gen, banned, guide, a.lam if guide else 0, 1)
                    x = torch.cat([prefix, xv[:, Pd:]], 1)
                    row = {"arm": arm, "seed": seed, "round": rnd, "phase": phase, **measure(dream_ids(x, P))}
                    f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                    rnd += 1
                print(f"  {arm} s{seed} {phase} end: {row['state']} falling={row['falling']} d2={row['distinct2']} "
                      f"same={row['same_as_loop']} ppl={row['ppl']} | {row['text'][:90]!r}", flush=True)
            f.write(json.dumps({"arm": arm, "seed": seed, "final": True, "seconds": round(time.time() - t0, 1)}) + "\n"); f.flush()
    f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
