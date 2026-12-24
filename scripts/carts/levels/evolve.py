"""python3 evolve.py GAME [plays] : the same rounds as practice, without a model. Each new level is an old one changed by chance: a box pasted in from
another level at the same place, or up to a dozen letters thrown in. The good player judges, the hardest 500 stay."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import json, sys, numpy as np
from dream.levels import GAMES, HERE, effort, first_pool, judge, plain, tidy
from run_levels import alike, choose
def child(rng, game, a, b, letters):
    rows, cols = GAMES[game]; A, B = (np.array([list(r) for r in t.split("\n")]) for t in (a, b))
    if rng.random() < .5: h, w = rng.integers(5, rows + 1), rng.integers(4, 25); r, c = rng.integers(0, rows - h + 1), rng.integers(0, cols - w + 1); A[r:r + h, c:c + w] = B[r:r + h, c:c + w]
    else:
        for _ in range(rng.integers(1, 13)): A[rng.integers(rows), rng.integers(cols)] = letters[rng.integers(len(letters))]
    return tidy(game, "\n".join("".join(r) for r in A), rng)
if __name__ == "__main__":
    g, plays = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 400; rng = np.random.default_rng(9); log = open(HERE / "out" / f"evolve-{g}.jsonl", "w")
    pool = first_pool(g); print(g, 'at first', round(float(np.median([r['effort'] for r in choose(pool, g, 500)])), 2), flush=True)
    letters = [c for r in plain(g, 200) for c in r["text"] if c not in "@F\n"]
    for k in range(1, 9):
        top = choose(pool, g, 500); made = [child(rng, g, top[rng.integers(len(top))]["text"], top[rng.integers(len(top))]["text"], letters) for _ in range(plays)]
        v = judge([dict(game=g, text=t, need=True) for t in made]); e = [effort(g, q) for q in v]; good = [q for q in e if q]
        pool += [dict(text=t, effort=q, round=k) for t, q in zip(made, e) if q]
        best = choose(pool, g, 500); row = dict(round=k, usable=len(good), plays=plays, effort=[round(float(q), 2) for q in np.percentile(good or [0], [10, 50, 90, 100])], chosen=round(float(np.median([r["effort"] for r in best])), 2), differ=alike(best)); print(g, json.dumps(row), flush=True); log.write(json.dumps(row) + "\n"); log.flush()
    (HERE / "out" / f"evolve-{g}-top.jsonl").write_text("\n".join(json.dumps(dict(game=g, **r)) for r in choose(pool, g, 500)) + "\n")
