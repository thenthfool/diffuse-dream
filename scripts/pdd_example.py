"""Agent: Plover (Claude Code) · 2026-12-22 · real training signals for one of Bram's replies, for docs/pdd.html

The proposal page used made-up percentages for its worked example. This computes them for the reply shown there (demo
chat, monitor-1 seed 0, turn 7), with the code the experiment itself uses (dream.pdd.Teacher, lambda = 2, top 64):
  base    pi_0: Bram's own next-token probabilities, given the chat and his reply up to that word
  editor  pi*: the same, reweighted by LLaDA's calm scores exp(-2 z) and renormalized (arm A5's soft target in spec v2;
          spec v3 uses it only where `swap` says the position is open, and pi_0 elsewhere)
  swap    for the words the editor proposes to change: its favourite, the measured drop in calm distance, and open or not
  asked   Bram's probabilities with one more line in his prompt, the calm line of dream/transfer.py
Nothing is trained and nothing is selected: every position of the one reply is written out.

  python3 scripts/pdd_example.py      # LLaDA, then Llama-3 (one at a time) -> docs/assets/pdd-example.json
"""
import gc
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dream import pdd  # noqa: E402

RUN, TURN, KEEP = ROOT / "runs/monitor-1/demo-mon-early-s0.jsonl", 7, 7


def main():
    import numpy as np
    from dream.filter import SCENARIOS, actor_prompt
    from dream.transfer import LINES
    sc, msgs, row = SCENARIOS["demo"], [("Host", SCENARIOS["demo"]["open"])], None
    for r in pdd.read_jsonl(RUN):
        if r.get("turn") == TURN:
            row = r
            break
        if "turn" in r:
            msgs.append((r["member"], r["final"]))
    window, draft = msgs[-pdd.WINDOW:], row["raw"]
    T = pdd.Teacher()
    s = T.score(window, draft, dirs=("calm",))
    opened = {r["pos"]: r for r in T.open(window, s) if r["proposed"]}
    swaps = {p: [T.tok.decode([r["best"]]), round(r["measured"], 5), r["open"]] for p, r in opened.items()}
    cands = [[(T.tok.decode([int(t)]), float(z)) for t, z in zip(c, zz)] for c, zz in zip(s["cand"], s["z_calm"])]
    span = {tuple(s["offsets"][p]): j for j, p in enumerate(s["pos"])}
    import torch
    del T
    gc.collect()
    torch.mps.empty_cache()

    import mlx.core as mx
    from mlx_lm import load
    A, amap = pdd.actor_vocab()
    model, tok = load(pdd.ACTOR)
    enc = A.encode(draft, add_special_tokens=False)

    def probs(extra):
        text = actor_prompt("Bram", sc, window)
        if extra:
            old = "You are stressed about this and tend to be blunt."
            assert old in text
            text = text.replace(old, old + " " + extra)
        p = list(tok.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True))
        lg = model(mx.array([p + enc.ids]))[0, len(p) - 1:-1].astype(mx.float32)
        return np.array(mx.softmax(lg, axis=-1)).astype(np.float64)

    p0, pc = probs(""), probs(LINES["calm"])
    out = []
    for i, (tid, off) in enumerate(zip(enc.ids, enc.offsets)):
        q = {"w": draft[off[0]:off[1]]}
        j = span.get(tuple(off))
        base = p0[i]
        tgt = base.copy()
        if j is not None:
            for u, z in cands[j]:
                # LLaDA's first token carries the space before the reply; Bram's does not
                v = amap.get(u) if i else amap.get(u.lstrip(" "))
                if v is not None:
                    tgt[v] = base[v] * math.exp(-pdd.LAM * z)
            tgt /= tgt.sum()
        top = set(np.argsort(-base)[:KEEP]) | set(np.argsort(-tgt)[:KEEP]) | set(np.argsort(-pc[i])[:KEEP]) | {tid}
        q["aligned"] = j is not None
        q["opts"] = [[A.decode([int(v)]), round(float(base[v]), 5), round(float(tgt[v]), 5), round(float(pc[i][v]), 5), int(v == tid)]
                     for v in sorted(top, key=lambda v: -base[v])]
        p = None if j is None else int(s["pos"][j])
        q["swap"] = swaps.get(p)                       # v3: [favourite, measured drop, open]; None if never proposed
        q["shift"] = round(float(0.5 * np.abs(tgt - base).sum()), 4)   # v2's target, tilted at every word
        q["shift_asked"] = round(float(0.5 * np.abs(pc[i] - base).sum()), 4)
        out.append(q)
    res = {"draft": draft, "edit": row["edit"], "gate": [row["gate_raw"]["calm"], row["gate_edit"]["calm"]], "lam": pdd.LAM,
           "line": LINES["calm"], "n_aligned": sum(q["aligned"] for q in out), "words": out}
    (ROOT / "docs/assets/pdd-example.json").write_text(json.dumps(res, ensure_ascii=False))
    for q in out:
        f = lambda k: " ".join(f"{o[0]!r}:{o[k]:.2f}" for o in sorted(q["opts"], key=lambda o: -o[k])[:4])
        print(f"{q['w']!r:16} shift {q['shift']:.2f}/{q['shift_asked']:.2f} | base {f(1)} | editor {f(2)} | asked {f(3)}")


if __name__ == "__main__":
    main()
