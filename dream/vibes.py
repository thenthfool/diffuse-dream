"""Agent: Plover (Claude Code) · 2026-12-12 · writes only to runs/vibes-1/

The "just ask" interpolation: a chat model, shown both poems, is asked to morph one into the other. Josh, 2026-12-12: "I
want to be able to compare the results from harmonic interpolation to the results from schrodinger bridges to the
results from asking the language model directly to try to interpolate based on vibes."

The task-space experiment's "just ask" arm only asked for a midpoint. This asks for whole paths, so they can be played
side by side with the harmonic chain, the Schrödinger bridge and the task-space path (docs/lab/interpolations.html).
Writer: Gemma-2-9B-it (MLX), the same writer as the task-space experiment; perplexity: Qwen2.5-7B, as everywhere.
  sequence   one prompt: five poems that gradually morph poem A into poem B, in order (three samples)
  stepwise   one prompt per step: a poem about k/6 of the way from A to B, k = 1 ... 5 (two samples per step)
Word mix: for each poem, the share of its words found only in A, only in B, in both, or in neither (as in the viewers).

Predictions (2026-12-12, before the run):
  V1  vibe paths are fluent: median perplexity of the intermediate poems at most 60 in both arms
  V2  the sequence arm moves steadily: its share of B-only words minus A-only words rises at at least 5 of the 6 steps
      (A, poems 1-5, B) in at least 2 of the 3 samples
  V3  (a question) does the stepwise arm move as steadily, without seeing its neighbours?

Results (2026-12-12):
  V1  held: median perplexity 10.6 (sequence) and 7.3 (stepwise)
  V2  held: the sequence arm moved toward B at 4, 5 and 5 of its 6 steps. It works by splicing whole lines: "Humpty
      Dumpty sat on a wall … Jack came tumbling", then "Jack and Jill went up the hill … All the king's horses". Every
      sample's poem 1 was poem A copied verbatim, and one sample drifted (perplexity up to 154).
  V3  no: asked one step at a time, the writer lost both poems and wrote other existing rhymes ("Mary had a little
      lamb", "Little Bo Peep", "Mary, Mary, quite contrary"); its low perplexity is memorization, and its word-mix
      "progress" is noise around zero.

  python3 -m dream.vibes
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from dream.bvp import PAIRS


def words(s):
    return [w.strip("'").lower() for w in re.findall(r"[A-Za-z']+", s) if w.strip("'")]


def mix(text, A, B):
    sa, sb = set(words(A)), set(words(B))
    ws = words(text) or ["_"]
    c = {"a": 0, "b": 0, "s": 0, "n": 0}
    for w in ws:
        c["s" if (w in sa and w in sb) else "a" if w in sa else "b" if w in sb else "n"] += 1
    return {k: round(v / len(ws), 4) for k, v in c.items()}


def clean(t):
    t = t.split("<end_of_turn>")[0].replace("```", "").strip()
    lines = [l.strip().strip("*").strip() for l in t.splitlines()]
    return "\n".join(l for l in lines if l).strip().strip('"')


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", default="nursery")
    ap.add_argument("--run-id", default="")
    a = ap.parse_args(argv)
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    out = Path("runs") / (a.run_id or ("vibes-1" if a.pair == "nursery" else f"vibes-{a.pair}"))
    out.mkdir(parents=True, exist_ok=True)
    (_, A), (_, B) = PAIRS[a.pair]
    t0 = time.time()
    wm, wt = load("mlx-community/gemma-2-9b-it-4bit")
    mx.random.seed(0)
    ask = lambda msg, n: wt.apply_chat_template([{"role": "user", "content": msg}], add_generation_prompt=True, tokenize=False)

    def write(msg, max_tokens):
        return generate(wm, wt, prompt=ask(msg, 0), max_tokens=max_tokens, sampler=make_sampler(temp=0.8), verbose=False)

    paths = []
    kind = "nursery rhymes" if a.pair in ("nursery", "sky") else "poems"
    seq_msg = (f"Here are two {kind}.\n\nPoem A:\n{A}\n\nPoem B:\n{B}\n\nWrite five new short poems that gradually morph "
               "poem A into poem B, so that read in order they form a smooth path: poem 1 is still mostly A, poem 5 is almost B, "
               "and each step changes only a little. Format exactly as:\nPoem 1:\n...\n\nPoem 2:\n...\n(and so on to Poem 5). "
               "Reply with the five poems only.")
    for s in range(3):
        raw = write(seq_msg, 900)
        parts = re.split(r"\**Poem\s*([1-5])\s*:?\**\s*\n", raw)
        poems = {}
        for i in range(1, len(parts) - 1, 2):
            poems[int(parts[i])] = clean(parts[i + 1])
        steps = [poems.get(k, "") for k in range(1, 6)]
        paths.append({"arm": "sequence", "sample": s + 1, "texts": steps, "raw": raw})
        print(f"  sequence sample {s + 1}: parsed {sum(bool(x) for x in steps)}/5 {time.time() - t0:.0f}s", flush=True)
    for s in range(2):
        steps = []
        for k in range(1, 6):
            msg = (f"Here are two nursery rhymes.\n\nPoem A:\n{A}\n\nPoem B:\n{B}\n\nWrite one new short poem that sits about {k} "
                   f"sixths of the way from poem A to poem B (so {'mostly like A' if k < 3 else 'halfway between them' if k == 3 else 'mostly like B'}). "
                   "Reply with the poem only.")
            steps.append(clean(write(msg, 220)))
        paths.append({"arm": "stepwise", "sample": s + 1, "texts": steps})
        print(f"  stepwise sample {s + 1} {time.time() - t0:.0f}s", flush=True)
    del wm, wt
    from dream.overseer import Overseer
    Q = Overseer("watch")
    for p in paths:
        p["ppl"] = [round(Q.ppl(t), 1) if t else None for t in p["texts"]]
        p["mix"] = [mix(t, A, B) for t in p["texts"]]
        seq = [mix(A, A, B)] + p["mix"] + [mix(B, A, B)]
        prog = [m["b"] - m["a"] for m in seq]
        p["rises"] = sum(prog[i + 1] > prog[i] for i in range(len(prog) - 1))
    (out / "paths.json").write_text(json.dumps({"A": A, "B": B, "paths": paths}, indent=1, ensure_ascii=False))
    for p in paths:
        print(f"{p['arm']:9s} #{p['sample']} ppl {p['ppl']} rises {p['rises']}/6", flush=True)
        for t in p["texts"]:
            print("    | " + t.replace("\n", " / ")[:130])
    print(f"done {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
