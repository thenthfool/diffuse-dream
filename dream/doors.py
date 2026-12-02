"""Agent: Plover (Claude Code) · 2026-12-02

Doors: a katamari dreamer that chooses which world to roll through.

Fool: "Continue rolling around katamari dreamland going through different doors. World labs. Genie." In a world
model (Genie, World Labs' Marble) a world is a place you can walk into and it stays put while you are away. Here
a *world* is a file of passages, and a *door* is the way into it. Each day the dreamer stands in its hall of
doors and looks through every one:

  novelty(w)    squared distance from the ball's centre to the world's centre (unit mean of its passages left)
  enterable(w)  at least one of its passages is within the ball's reach right now

It walks through the most novel door it can enter ("curiosity collects worlds"; if none is enterable, the
nearest). Inside, it meets the world's --per-door passages nearest the ball (the threshold first; a later visit
goes deeper), rolls up what it can, dreams that night toward the day's catch, and wakes with the dream stuck to
the ball (dream/katamari.py). Each world's unread passages are kept, so worlds can be revisited.

Worlds are local files; nothing is fetched or sent. State: <runs-dir>/katamari/<name>/ (doors.json beside the
ball), not in git.

  python3 -m dream.doors --name dreamland --worlds dir/ --days 6 [--per-door 12]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from dream.katamari import Dreamer, add_args, passages


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    add_args(ap)
    ap.add_argument("--worlds", required=True, help="a folder of <world>.txt files (passages separated by blank lines)")
    ap.add_argument("--days", type=int, default=6)
    ap.add_argument("--per-door", type=int, default=12, help="passages met per visit, nearest the ball first")
    a = ap.parse_args(argv)
    D = Dreamer(a)
    np = D.np
    state_path = D.home / "doors.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {"left": {}, "visits": []}
    for f in sorted(Path(a.worlds).glob("*.txt")):
        state["left"].setdefault(f.stem, passages(f))
    cache = {}

    def vec(t):
        if t not in cache:
            cache[t] = D.embed(t)
        return cache[t]

    for _ in range(a.days):
        hall = []
        for w, texts in state["left"].items():
            if not texts:
                continue
            vs = [vec(t) for t in texts]
            if not D.vecs:
                hall.append({"world": w, "novelty": 0.0, "enterable": True, "nearest": 0.0, "left": len(texts)})
                continue
            ds = [D.dist(v) for v in vs]
            c = np.mean(vs, 0); c = c / np.linalg.norm(c)
            hall.append({"world": w, "novelty": round(D.dist(c), 4), "nearest": round(min(ds), 4),
                         "enterable": min(ds) <= D.reach(len(D.vecs)), "left": len(texts)})
        if not hall:
            print("every world is read; the hall is empty", flush=True)
            break
        open_ = [h for h in hall if h["enterable"]]
        door = max(open_, key=lambda h: h["novelty"]) if open_ else min(hall, key=lambda h: h["nearest"])
        texts = state["left"][door["world"]]
        if D.vecs:
            texts = sorted(texts, key=lambda t: D.dist(vec(t)))
        today, state["left"][door["world"]] = texts[: a.per_door], texts[a.per_door:]
        print("== hall: " + "  ".join(f"{h['world']}(nov {h['novelty']:.3f}{'' if h['enterable'] else ', shut'})" for h in hall)
              + f"  → through {door['world']}", flush=True)
        rep = D.live_day(today, extra={"door": door["world"], "hall": hall})
        state["visits"].append({"day": rep["day"], "door": door["world"], "stuck": len(rep["stuck"]),
                                "too_big": len(rep["too_big"]), "dream": D.ball["dreams"][-1]["text"] if rep["night"] else None})
        state_path.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
