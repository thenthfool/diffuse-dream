"""python3 typos.py file.jsonl ... : how many "typos" does a level have? A typo is a patch of 3 x 3 tiles that occurs in none of the 10,000 practice levels.
Needs no model: it just knows every patch the makers ever made."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import json, sys, numpy as np
from dream.levels import GAMES, PATCH, encode, plenty
KNOWN = {}
def patches(game, x):                                                 # each patch as one number of nine digits
    rows, cols = GAMES[game]; p = np.asarray(x)[:, PATCH:].reshape(len(x), cols, rows).astype(np.int64); return sum(p[:, i:cols - 2 + i, j:rows - 2 + j] * 10 ** (3 * i + j) for i in range(3) for j in range(3))
def typos(game, texts, known=True):
    """for each level: how many of its patches were never seen"""
    if game not in KNOWN: KNOWN[game] = np.unique(patches(game, np.stack([encode(game, r["text"]) for r in plenty(game)])))
    return (~np.isin(patches(game, np.stack([encode(game, t) for t in texts])), KNOWN[game])).sum((1, 2))
if __name__ == "__main__":
    for f in sys.argv[1:]:
        rows = [json.loads(l) for l in open(f)]; g = rows[0].get("game") or next(g for g in GAMES if g in f); t = typos(g, [r["text"] for r in rows]); print(f"{f}: {len(t)} levels, typos a level: half have {np.median(t):.0f} or fewer, nine in ten {np.percentile(t, 90):.0f} or fewer, none at all {np.mean(t == 0):.0%}")
