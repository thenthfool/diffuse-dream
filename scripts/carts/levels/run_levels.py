"""python3 run_levels.py base NAME GAME [steps] | test NAME [n] [GAME] | practice NAME GAME hard|any START : the experiments of "Dreaming whole levels" (PREDICTIONS.md)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import json, sys, time, numpy as np, mlx.core as mx
from dream import levels as L

OUT = L.HERE / "out"; OUT.mkdir(exist_ok=True)

def fresh(m, game, n, seed, passes=48):
    return np.concatenate([L.dream(m, L.blank(game, min(64, n - k)), passes, seed=seed + k) for k in range(0, n, 64)])
def straight(game, pages, seed):
    rng = np.random.default_rng(seed + 5); y = np.stack([L.encode(game, L.tidy(game, L.decode(game, x), rng)) for x in pages]).astype(np.int32); y[:, :L.PATCH] = pages[:, :L.PATCH]; return y       # the plan stays the model's own
def look(game, pages, seed=0): return L.judge([dict(game=game, text=L.decode(game, x), need=True, n=0, seed=seed * 1000 + i) for i, x in enumerate(pages)])

def base(name, game, steps=14000, width=128, layers=4, heads=4, eyes=32, batch=32, muon=.02, lr=2e-3):
    mx.random.seed(1); m = L.Dreamer(width, layers, heads, eyes); print(f"{name} {game}: {L.size(m):,} numbers", flush=True); L.wait_turn()
    last = L.train(m, L.drawer(game, [r["text"] for r in L.plenty(game)]), steps, batch, lr, muon, seed=1, say=max(200, steps // 12)); L.save(m, L.HERE / "models" / f"{name}-{game}.npz"); print("saved", name, game, round(last, 4), flush=True)

def test(name, n=192, only=None):
    """from blank pages: straight, then mended where the player is stuck, mended in random places, and mended where it is too easy as well"""
    from without import longest
    for g in [only] if only else L.GAMES:
        m = L.dreamer(name, g); t = time.time(); x = straight(g, fresh(m, g, n, 1000), 1); v = look(g, x); a = L.mend(m, [g] * n, x, v, seed=3); b = L.mend(m, [g] * n, x, v, seed=3, where="random"); c = L.mend(m, [g] * n, x, v, tries=8, seed=3, leaks=True)
        good = lambda z: round(float(np.mean([L.proper(g, q) for q in z])), 3); hard = lambda z: [round(float(e), 1) for e in np.percentile([L.effort(g, q) for q in z if L.effort(g, q)] or [0], [10, 50, 90])]
        texts = [L.decode(g, p) for p in x]; old = [r["text"] for r in L.plenty(g)]; new = [json.loads(l)["text"] for l in open(L.HERE / "data" / f"held-{g}.jsonl")]; cols = L.GAMES[g][1]; why = {}
        for q in v: why[q.get("why", "won")] = why.get(q.get("why", "won"), 0) + 1
        res = dict(finished=[round(float(np.mean([q["won"] for q in z])), 3) for z in (v, a[1], b[1], c[1])], proper=[good(z) for z in (v, a[1], b[1], c[1])], tries=c[2], effort=[hard(v), hard(c[1])], why=why,
            copied=[int(q) for q in np.percentile(longest(old, texts, cols), [50, 90, 100])], plain_copied=[int(q) for q in np.percentile(longest(old, new, cols), [50, 90, 100])], secs=round(time.time() - t))
        with open(OUT / f"{name}-{g}.jsonl", "w") as f:
            for i in range(n): f.write(json.dumps(dict(game=g, text=L.decode(g, c[0][i]), straight=texts[i], first=L.proper(g, v[i]), proper=L.proper(g, c[1][i]), **{k: c[1][i].get(k) for k in ("won", "why", "jumps", "frames", "opened", "needs", "mended")})) + "\n")
        print(g, json.dumps(res), flush=True); (OUT / f"{name}-{g}-test.json").write_text(json.dumps(res, indent=1))

def choose(rows, game, n, least=.03):
    """the hardest first; a level that differs from a kept one in fewer than 3% of its tiles stays out"""
    kept, keep = np.zeros((n, 2048), np.uint8), []
    for r in sorted(rows, key=lambda r: -r["effort"]):
        s = np.frombuffer(r["text"].replace("\n", "").encode(), np.uint8)
        if keep and (kept[:len(keep)] != s).mean(1).min() < least: continue
        kept[len(keep)] = s; keep.append(r)
        if len(keep) == n: break
    return keep

def alike(rows, n=120):
    """how much of a level differs from the one most like it, in percent of its tiles (the middle one of n levels)"""
    a = np.stack([np.frombuffer(r["text"].replace("\n", "").encode(), np.uint8) for r in rows]); out = []
    for i in np.linspace(0, len(a) - 1, min(n, len(a))).astype(int): d = (a != a[i]).mean(1); d[i] = 1; out.append(d.min())
    return round(100 * float(np.median(out)), 1)

def practice(name, g, how="hard", start="base", rounds=8, n=256, keep=500, steps=400, muon=5e-3, lr=5e-4):
    """dream, play, keep, learn, eight times over. how: "hard" keeps the hardest levels, "any" any that are proper"""
    m = L.dreamer(start, g); rng = np.random.default_rng(5); pool = L.first_pool(g); log = open(OUT / f"{name}-{g}.jsonl", "w")
    for k in range(rounds + 1):
        L.wait_turn(); t = time.time()                                             # dream and play
        x = straight(g, fresh(m, g, n, 10000 * (k + 1)), k); v = look(g, x, k); p, w, share, plays = L.mend(m, [g] * n, x, v, tries=4, seed=k + 10, leaks=True); e = [L.effort(g, q) for q in w]; good = [q for q in e if q]
        if k < rounds: pool += [dict(text=L.decode(g, a), effort=b, round=k + 1) for a, b in zip(p, e) if b]
        top = choose(pool, g, keep); mine = [dict(text=L.decode(g, a)) for a, b in zip(p, e) if b]
        row = dict(round=k, game=g, chosen=round(float(np.median([r["effort"] for r in top])), 2), differ=alike(top) if len(top) > 1 else 0, fresh_differ=alike(mine) if len(mine) > 1 else 0, share=share, plays=n + plays, usable=len(good), effort=[round(float(q), 2) for q in np.percentile(good or [0], [10, 50, 90, 100])], pool=len(pool), secs=round(time.time() - t))
        with open(OUT / f"{name}-{k}-{g}.jsonl", "w") as f:
            for a, b, q in zip(p, e, w): f.write(json.dumps(dict(game=g, text=L.decode(g, a), effort=b, won=q["won"], jumps=q.get("jumps"), frames=q.get("frames"), mended=q.get("mended", 0))) + "\n")
        print(json.dumps(row), flush=True); log.write(json.dumps(row) + "\n"); log.flush(); L.save(m, L.HERE / "models" / f"{name}-{k}-{g}.npz")
        if k == rounds: break
        chosen = choose(pool, g, keep) if how == "hard" else [pool[i] for i in rng.permutation(len(pool))[:keep]]
        print("  learns from", len(chosen), "levels, middle effort", round(float(np.median([r["effort"] for r in chosen])), 1), "dreamed %.0f%%" % (100 * np.mean([r["round"] > 0 for r in chosen])), flush=True)
        L.train(m, L.drawer(g, [r["text"] for r in chosen]), steps, lr=lr, muon=muon, seed=100 + k, warm=20, say=0)

if __name__ == "__main__":
    what, args = sys.argv[1], sys.argv[2:]
    if what == "base": base(*args[:2], *[float(v) if "." in v or "e" in v else int(v) for v in args[2:]])
    if what == "test": test(args[0], *map(int, args[1:2]), *args[2:3])
    if what == "practice": practice(args[0], *args[1:4], **{k: float(v) if "." in v or "e" in v else int(v) for k, v in (a.split("=") for a in args[4:])})
