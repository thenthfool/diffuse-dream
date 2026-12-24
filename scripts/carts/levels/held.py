"""python3 held.py NAME GAME ... : what does the model know about levels it has never seen? Bits for each hidden wall-or-not when a share of the page is open, the
ten doorways one after the other, bits for the place of each thing on a finished map, and bits for the rest."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import json, sys, numpy as np, mlx.core as mx
from dream import levels as L
from functools import partial
def bits(f, x, y):                                                    # for each hidden letter
    o = np.concatenate([np.array(f(mx.array(y[k:k + 32]))) for k in range(0, len(y), 32)])[..., :10].astype(np.float64); lse = lambda a: np.log(np.exp(a - a.max(-1, keepdims=True)).sum(-1)) + a.max(-1); every, free = lse(o), lse(np.delete(o, L.WALL, -1))
    mine = np.take_along_axis(o, np.minimum(x, 9)[..., None], -1)[..., 0]; return np.where(y == L.MASK, every - np.where(x == L.WALL, mine, free), np.where(y == L.FREE, free - mine, 0)) / np.log(2)
if __name__ == "__main__":
    name = sys.argv[1]
    for g in sys.argv[2:] or L.GAMES:
        m = L.dreamer(name, g); x = np.stack([L.encode(g, json.loads(l)["text"]) for l in open(L.HERE / "data" / f"held-{g}.jsonl")]).astype(np.int32); f = mx.compile(partial(m, rows=L.GAMES[g][0])); rng = np.random.default_rng(3); bare = np.where((x != L.WALL) & (np.arange(L.N) >= L.PATCH), L.FREE, x); out = []; d = L.DOORWAYS
        for s in (.5, .9, 1.):
            h = rng.random(x.shape) < s; h[:, :L.PATCH] = False
            if g == "dungeon": h[:, d.reshape(-1)] = False
            y = np.where(h, L.MASK, bare); out.append((bits(f, x, y) * h).sum() / h.sum())
        line = f"{name} {g}: walls " + " ".join(f"{b:.4f}" for b in out) + " bits (50%, 90%, 100% open)"
        if g == "dungeon":
            y = np.where(np.arange(L.N) < L.PATCH, x, L.MASK).astype(np.int32); total = 0
            for j in rng.permutation(10): total += bits(f, x, y)[:, d[j]].mean(1); y[:, d[j]] = bare[:, d[j]]
            line += f" | ten doorways {total.mean():.1f} bits (a perfect guesser: 5.7)"
        y = bare.copy(); rest = np.where(np.isin(x, L.THINGS) & (np.arange(L.N) >= L.PATCH), x, bare); places = []
        for ch in {"jungle": "F@", "cave": "F@b", "dungeon": "DF@k"}[g]: t = x == L.I(ch); t[:, :L.PATCH] = False; one = t.sum(1) == (4 if ch == "D" else 1); places.append(f"{ch} {np.median((bits(f, x, y) * t).sum(1)[one]):.1f}"); y[t] = L.I(ch)
        print(line + " | bits to place", ", ".join(places), f"| the rest {(bits(f, x, rest) * (rest == L.FREE)).sum() / len(x):.0f} bits a level", flush=True)
