"""python3 anyorder.py NAME GAME steps : the control. The same network, the same practice levels, the same number of steps, but no layers: every letter can be hidden
at any time, a hidden letter can be anything, and a dream fills them in in random order. Then: how many of its pages are proper?"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import math, sys, time, numpy as np, mlx.core as mx, mlx.nn as nn, mlx.optimizers as optim
from dream import levels as L
from functools import partial
from run_levels import look, straight
def hide(rng, x):                                                     # a random share, on a whole page or in a box
    n = len(x); rows = L.ROWS[x[0, 0]]; cols = (L.N - L.PATCH) // rows; share = np.where(rng.random(n) < .3, 1 - rng.random(n) ** 2, rng.random(n)); h = rng.random((n, cols, rows)) < share[:, None, None]
    for i in np.flatnonzero(rng.random(n) < .3): a, b = rng.integers(5, rows + 1), rng.integers(4, 25); r, c = rng.integers(0, rows - a + 1), rng.integers(0, cols - b + 1); box = np.zeros((cols, rows), bool); box[c:c + b, r:r + a] = True; h[i] &= box
    y = x.copy(); y[:, L.PATCH:][h.reshape(n, -1)] = L.MASK; return y
def train(m, draw, steps, batch=32, lr=2e-3, muon=.02, seed=1, warm=100, fade=.3, rare=4.):       # as in levels.py, with the plain loss
    L.lean(m, rare); extra = mx.array([rare if i in L.THINGS else 1. for i in range(L.K)]); rng = np.random.default_rng(seed); last = int(steps * (1 - fade)); rate = lambda s: min(1, (s + 1) / warm) * (1 if s < last else .5 * (1 + math.cos(math.pi * (s - last) / max(1, steps - last))) * .95 + .05)
    big = lambda k, v: v.ndim == 2 and (k.startswith("mix.") or k in ("up.weight", "down.weight")); slow, fast = optim.AdamW(lr, weight_decay=.01), optim.Muon(muon, weight_decay=0.); opt = optim.MultiOptimizer([fast, slow], [big]); opt.init(m.trainable_parameters()); state = [m.state, opt.state]; rows = L.ROWS[draw(rng, 1)[0, 0]]
    def loss(m, x, y): o = m(y, rows)[..., :10]; h = y == L.MASK; mine = mx.take_along_axis(o, mx.minimum(x, 9)[..., None], -1)[..., 0]; return -((mine - mx.logsumexp(o, -1)) * h * extra[x]).sum(1).__truediv__(mx.maximum(1, h.sum(1))).mean()
    @partial(mx.compile, inputs=state, outputs=state)
    def one(x, y): l, g = nn.value_and_grad(m, loss)(m, x, y); g, _ = optim.clip_grad_norm(g, 1.); opt.update(m, g); return l
    tail, t = [], time.time()
    for s in range(steps):
        for o, top in ((slow, lr), (fast, muon)): o.learning_rate = mx.array(top * rate(s))
        x = draw(rng, batch); l = one(mx.array(x.astype(np.int32)), mx.array(hide(rng, x).astype(np.int32))); mx.eval(l, state); tail.append(l.item())
        if (s + 1) % 1000 == 0: print(f"  step {s+1}: {np.mean(tail[-1000:]):.4f}, {(time.time() - t) / (s + 1) * 1000:.0f} ms a step", flush=True)
    L.lean(m, 1 / rare)
def dream(m, start, passes=96, seed=0, slow=3.):
    x = np.array(start, np.int32); rng = np.random.default_rng(seed); f = mx.compile(partial(m, rows=L.ROWS[x[0, 0]])); when = L.turns(x == L.MASK, passes, slow, rng)
    for p in range(passes):
        now = when == p
        if now.any(): o = L.scores(f, x); x = np.where(now, L.some(np.exp(o - o.max(-1, keepdims=True)), rng), x)
    return x
if __name__ == "__main__":
    name, g, steps = sys.argv[1], sys.argv[2], int(sys.argv[3]); path = L.HERE / "models" / f"{name}-{g}.npz"; mx.random.seed(1)
    if path.exists(): m = L.load(path)
    else: m = L.Dreamer(128, 4, 4, 32); L.wait_turn(); train(m, L.drawer(g, [r["text"] for r in L.plenty(g)]), steps); L.save(m, path)
    x = straight(g, np.concatenate([dream(m, L.blank(g, 64), seed=1000 + k) for k in range(3)]), 1); v = look(g, x); T = [L.decode(g, y) for y in x]
    from typos import typos
    print(f"{name} {g}, any order: finished {np.mean([q['won'] for q in v]):.1%}, proper {np.mean([L.proper(g, q) for q in v]):.1%}, typos {typos(g, T).mean():.1f}", flush=True)
    if g == "dungeon":
        import collections; from rooms import verdict; print("  ", ", ".join(f"{100 * k / len(T):.0f}% {w}" for w, k in collections.Counter(map(verdict, T)).most_common()))
    (L.HERE / "out" / f"{name}-{g}.jsonl").write_text("\n".join(__import__("json").dumps(dict(game=g, text=t, won=q["won"], proper=L.proper(g, q))) for t, q in zip(T, v)) + "\n")
