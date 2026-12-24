"""python3 without.py : levels made without any model, to compare with. Columns cut from the plain levels and glued in a chain; and letters drawn at random."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import json, numpy as np, collections, sys
import os; os.environ["MLX_METAL_DEBUG"] = "0"
from dream.levels import GAMES, HERE, judge, plain, proper, tidy
def chain(texts, cols, order, rng, same):
    """each next column is one that followed the last few somewhere (same: at the same place in its level)"""
    pages = [["".join(r[c] for r in t.split("\n")) for c in range(cols)] for t in texts]; nxt = collections.defaultdict(list)
    for p in pages:
        for c in range(cols - order): nxt[(c + order if same else 0, *p[c:c + order])].append(p[c + order])
    head, tail = (6, 6) if not same else (order, 0)                    # the jungle's chain gets a real beginning and a real end
    def make():
        while True:
            out = list(pages[rng.integers(len(pages))][:max(head, order)])
            while len(out) < cols - tail and nxt[(len(out) if same else 0, *out[-order:])]: q = nxt[(len(out) if same else 0, *out[-order:])]; out.append(q[rng.integers(len(q))])
            if len(out) == cols - tail: out += pages[rng.integers(len(pages))][cols - tail:] if tail else []; return "\n".join("".join(c[r] for c in out) for r in range(len(out[0])))
    return make
def longest(texts, news, cols):
    """the longest stretch of columns that a new level shares with an old one, for each new level"""
    ids = {}; code = lambda t: [ids.setdefault("".join(r[c] for r in t.split("\n")), len(ids)) for c in range(cols)]
    old, new = [code(t) for t in texts], [code(t) for t in news]; best = np.zeros(len(new), int)
    for n in range(4, cols + 1, 4):
        seen = {hash(tuple(p[c:c + n])) for p in old for c in range(cols - n + 1)}; hit = [any(hash(tuple(p[c:c + n])) in seen for c in range(cols - n + 1)) for p in new]
        if not any(hit): break
        best[hit] = n
    return best
if __name__ == "__main__":
    rng, res, n = np.random.default_rng(3), {}, 192
    for g, (rows, cols) in GAMES.items():
        if sys.argv[1:] and g not in sys.argv[1:]: continue
        texts = [r["text"] for r in plain(g, 1400)]; res[g] = {}
        for order in (1, 2, 4):
            make = chain(texts, cols, order, rng, g != "jungle"); pages = [tidy(g, make(), rng) for _ in range(n)]; v = judge([dict(game=g, text=t, need=True) for t in pages]); copy = longest(texts, pages, cols)
            res[g][f"chain {order}"] = dict(finished=round(sum(q["won"] for q in v) / n, 3), proper=round(sum(proper(g, q) for q in v) / n, 3), copied=int(np.median(copy))); print(g, "chain", order, res[g][f"chain {order}"], dict(collections.Counter(q.get("why", "won") for q in v)), flush=True)
            open(HERE / "out" / f"chain{order}-{g}.jsonl", "w").write("\n".join(json.dumps(dict(game=g, text=t, won=q["won"], proper=proper(g, q))) for t, q in zip(pages, v)) + "\n")
        al = np.array([list(t.replace("\n", "")) for t in texts[:300]]).reshape(300, rows, cols); pages = []
        for _ in range(n): pages.append(tidy(g, "\n".join("".join(al[rng.integers(300), r, rng.integers(cols)] for _ in range(cols)) for r in range(rows)), rng))
        v = judge([dict(game=g, text=t, need=True) for t in pages]); res[g]["random"] = dict(finished=round(sum(q["won"] for q in v) / n, 3), proper=round(sum(proper(g, q) for q in v) / n, 3)); print(g, "random letters", res[g]["random"], flush=True)
        half = len(texts) // 2; print(g, "two plain levels share", np.percentile(longest(texts[:half], texts[half:half + n], cols), [50, 90]), flush=True)
        json.dump(res[g], open(HERE / "out" / f"without-{g}.json", "w"), indent=1)
