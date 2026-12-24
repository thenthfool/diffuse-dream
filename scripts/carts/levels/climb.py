"""python3 climb.py GAME MODEL|chance [n] [tries] : one level at a time gets harder. Hide a piece and dream it again, or change it by chance; it stays if
the good player needs longer. The same unseen plain levels and the same judge for both."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import json, sys, numpy as np
from dream import levels as L
from evolve import child
def scatter(rng, game, text):                                         # chance's way to find new places for the things
    rows, cols = L.GAMES[game]; p = np.array([list(r) for r in text.split("\n")])
    for ch in "@Fkb":
        n = int((p == ch).sum()); p[p == ch] = "."
        for _ in range(n):
            free = p == "."
            if game != "dungeon": free[:-1] &= p[1:] == "#"; free[-1] = False
            at = np.argwhere(free); r, c = at[rng.integers(len(at))]; p[r, c] = ch
    return "\n".join("".join(r) for r in p)
def hidden(rng, game, text):                                          # the model's: a box, as on the page
    rows, cols = L.GAMES[game]; x = L.encode(game, text).astype(np.int32); h = rows if game == "jungle" else rng.integers(7, 15); w = rng.integers(6, 15); L.cover(x, game, dict(r=rng.integers(0, rows - h + 1), c=rng.integers(0, cols - w + 1), h=h, w=w)); return x
if __name__ == "__main__":
    g, who = sys.argv[1:3]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 48; tries = int(sys.argv[4]) if len(sys.argv) > 4 else 40; rng = np.random.default_rng(12); m = None if who == "chance" else L.dreamer(who, g)
    held = [json.loads(l)["text"] for l in open(L.HERE / "data" / f"held-{g}.jsonl")]; now, others = held[:n], held[48:]; letters = [c for t in others for c in t if c not in "@F\n"]; best = [L.effort(g, v) for v in L.judge([dict(game=g, text=t) for t in now])]; assert all(best); line = [round(float(np.mean(best)), 2)]; kept = 0
    for k in range(1, tries + 1):
        move = g != "jungle" and k % 3 == 0
        if m is None: new = [scatter(rng, g, t) if move else child(rng, g, t, others[rng.integers(len(others))], letters) for t in now]
        else:
            x = np.stack([L.encode(g, t).astype(np.int32) if move else hidden(rng, g, t) for t in now])
            new = [L.tidy(g, L.decode(g, y), rng) for y in (L.move(m, x, 900 + k) if move else L.dream(m, x, 12, seed=900 + k))]
        for i, v in enumerate(L.judge([dict(game=g, text=t) for t in new])):
            e = L.effort(g, v)
            if e and e > best[i]: now[i], best[i] = new[i], e; kept += 1
        line.append(round(float(np.mean(best)), 2))
    from typos import typos
    t0, t1 = typos(g, held[:n]), typos(g, now); name = "chance" if m is None else "model"; row = dict(game=g, who=name, line=line, kept=round(kept / n, 1), typos=[round(float(t0.mean()), 1), round(float(t1.mean()), 1)], typos_median=[float(np.median(t0)), float(np.median(t1))]); print(json.dumps(row), flush=True)
    (L.HERE / "out" / f"climb-{name}-{g}.json").write_text(json.dumps(row)); (L.HERE / "out" / f"climb-{name}-{g}.jsonl").write_text("\n".join(json.dumps(dict(game=g, text=t, before=h, effort=e)) for t, h, e in zip(now, held, best)) + "\n")
