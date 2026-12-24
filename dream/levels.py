"""Dream whole levels with byte-diffusion's recipe: hide a random share of the letters, guess them, and later fill in a blank page a few letters at a time.

A level is a page of letters (carts/levels.js), read column by column. Sixteen letters make one token, so the network sees a column of the jungle at a
time, or half a column of the taller cave and dungeon. The first token says which game it is. Every game has its own small network.

A page is dreamed in layers: first the walls, then the few things that everything hangs on (door, flag, start, boots, key), then the rest. The
passages come before the other walls, because they decide where one can go: a dungeon's ten doorways, and the three floors of a cave with their shafts.
So a letter can be hidden in two ways. A "?" can be anything. A " " is a free place, one without a wall, but nobody has said yet what is there.
"""
import json, math, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
import mlx.core as mx, mlx.nn as nn, mlx.optimizers as optim, numpy as np
from mlx.utils import tree_flatten, tree_unflatten

ROOT = Path(__file__).resolve().parents[1]; HERE = ROOT / "runs" / "levels-lab"       # practice levels, networks and results live here, outside git
LETTERS = ".#^oekDb@F jdc"                                           # ten tiles, a free place, and a letter for each game
K, PATCH, TOKENS = len(LETTERS), 16, 129; MASK, N = K, PATCH * TOKENS
GAMES = {"jungle": (16, 128), "dungeon": (32, 64), "cave": (32, 64)}
CODE = np.full(256, 0, np.uint8); CODE[[ord(c) for c in LETTERS]] = np.arange(K)
TILES = np.array([c for c in LETTERS]); I = LETTERS.index
FREE, WALL, THINGS = I(" "), I("#"), [I(c) for c in "F@bDk"]; ROWS = {I(g[0]): rows for g, (rows, _) in GAMES.items()}

def encode(game, text):
    page = CODE[np.array([list(r.encode()) for r in text.split("\n")])]                       # rows x columns
    return np.concatenate([np.full(PATCH, I(game[0])), page.T.reshape(-1)]).astype(np.uint8)
def decode(game, x):
    rows, cols = GAMES[game]; page = np.asarray(x)[PATCH:].reshape(cols, rows).T
    return "\n".join("".join(TILES[r]) for r in np.where(page > 9, 0, page))

class Block(nn.Module):
    def __init__(self, width, heads):
        super().__init__(); d = width // heads; self.heads = heads; hidden = (int(width * 8 / 3) + 7) // 8 * 8
        self.n1, self.n2, self.qn, self.kn = nn.RMSNorm(width), nn.RMSNorm(width), nn.RMSNorm(d), nn.RMSNorm(d)
        self.qkv, self.proj = nn.Linear(width, 3 * width, bias=False), nn.Linear(width, width, bias=False)
        self.w12, self.w3 = nn.Linear(width, 2 * hidden, bias=False), nn.Linear(hidden, width, bias=False)
        self.proj.weight = mx.zeros_like(self.proj.weight); self.w3.weight = mx.zeros_like(self.w3.weight)
    def __call__(self, x):
        b, t, c = x.shape; q, k, v = (a.reshape(b, t, self.heads, -1).transpose(0, 2, 1, 3) for a in mx.split(self.qkv(self.n1(x)), 3, -1))
        q, k = (mx.fast.rope(a, a.shape[-1], traditional=False, base=10000., scale=1., offset=0) for a in (self.qn(q), self.kn(k)))
        y = mx.fast.scaled_dot_product_attention(q, k, v, scale=q.shape[-1] ** -.5)
        x = x + self.proj(y.transpose(0, 2, 1, 3).reshape(b, t, c)); g, u = mx.split(self.w12(self.n2(x)), 2, -1)
        return x + self.w3(nn.silu(g) * u)

class Dreamer(nn.Module):
    """[levels, letters], all of one shape -> [levels, letters, a score for each letter of the alphabet]"""
    def __init__(self, width=192, layers=6, heads=6, eyes=32):
        super().__init__(); self.shape = dict(width=width, layers=layers, heads=heads, eyes=eyes); C = eyes
        self.read, self.place = nn.Embedding(PATCH * (K + 1), width), nn.Embedding(3 * TOKENS, width)       # what the letters are, and where
        self.read.weight = mx.random.normal(self.read.weight.shape) * .1; self.place.weight = mx.random.normal(self.place.weight.shape) * .1
        self.see, self.think, self.up = nn.Conv2d(K + 1, C, 7, padding=3), nn.Linear(C, C), nn.Linear(PATCH * C, width, bias=False)       # each tile sees the 7 x 7 tiles around it
        self.mix = [Block(width, heads) for _ in range(layers)]; self.norm = nn.RMSNorm(width); self.down = nn.Linear(width, PATCH * C, bias=False); self.write = nn.Linear(C, K); self.write.weight = mx.zeros_like(self.write.weight)
    def __call__(self, x, rows):
        b, n = x.shape; t = n // PATCH
        near = nn.silu(self.think(nn.silu(self.see(mx.eye(K + 1)[x[:, PATCH:]].reshape(b, -1, rows, K + 1))))).reshape(b, n - PATCH, -1); near = mx.pad(near, ((0, 0), (PATCH, 0), (0, 0)))
        h = self.read(x.reshape(b, t, PATCH) + mx.arange(PATCH) * (K + 1)).sum(2) + self.place((x[:, :1] - I("j")) * TOKENS + mx.arange(t)) + self.up(near.reshape(b, t, -1))
        for f in self.mix: h = f(h)
        return self.write(nn.silu(self.down(self.norm(h)).reshape(b, n, -1) + near))

def size(m): return sum(v.size for _, v in tree_flatten(m.parameters()))
def save(m, path): mx.savez(str(path), **dict(tree_flatten(m.parameters())), shape=mx.array(list(m.shape.values())))
def load(path):
    w = dict(mx.load(str(path))); m = Dreamer(*[int(v) for v in w.pop("shape")]); m.update(tree_unflatten(list(w.items()))); mx.eval(m.parameters()); return m

# ---- learning
BETWEEN = [(r, c, 0) for r in range(2) for c in range(3)] + [(0, c, 1) for c in range(4)]       # two rooms of a dungeon side by side, or one above the other
DOORWAYS = np.array([[PATCH + (16 * c + (7 if down else 15) + i) * 32 + 16 * r + (15 if down else 7) + j for i in (0, 1) for j in (0, 1)] for r, c, down in BETWEEN])       # four tiles each
PASSAGES = dict(d=DOORWAYS.reshape(-1), c=np.array([PATCH + c * 32 + r for r in (8, 16, 24) for c in range(64)]))       # a cave has a floor of rock at each of these rows, with a shaft through it
def hide(rng, x):
    """What the model gets to see of finished pages, and how much each hidden letter counts. It practises the layers of a dream one by one, on whole pages and,
    for mending, in a box. Hidden shares of all sizes come equally often, and nearly empty pages a little more often."""
    n, game = len(x), LETTERS[x[0, 0]]; rows = ROWS[x[0, 0]]; page = x[:, PATCH:].reshape(n, -1, rows); cols = page.shape[1]
    dice = lambda *k: rng.random((n, *k), np.float32); each = lambda a: np.asarray(a).reshape(n, 1, 1); u = dice(cols, rows)
    h, w = rng.integers(5, rows + 1, n), rng.integers(4, 25, n); r, c = (dice() * (rows - h + 1)).astype(int), (dice() * (cols - w + 1)).astype(int); R, C = np.arange(rows)[None, None], np.arange(cols)[None, :, None]
    whole = dice() > .3; box = each(whole) | ((R >= each(r)) & (R < each(r + h)) & (C >= each(c)) & (C < each(c + w)))
    wall, thing = page == WALL, np.isin(page, THINGS); free = box & ~wall; pick = dice(); layer = np.searchsorted(np.cumsum(SHARE[game]), pick, "right").clip(0, 3); one, two, three = each(layer < 2), each(layer == 2), each(layer == 3)
    # the walls. Of the other places one only knows that they are free, or now and then what is there
    share = np.where(dice() < .3, 1 - dice() ** 2, dice()); share = np.where((layer == 0) & (dice() < .7), 1, share); part = box & (u < each(share)); known = each(dice() < .3) & (dice(cols, rows) < each(dice())) | each(~whole & (dice() < .5)) & ((page == I("F")) | (page == I("@")))
    show = np.where(one & free & ~known, FREE, page); show = np.where(one & part & ~(known & thing), MASK, show)
    # the things, one after the other, on the finished map
    turn = ORDER[page]; now = each(rng.integers(0, 4, n)); seen = (turn < now) | (turn == now) & each(dice() < .5) & (u < each(dice())); show = np.where(two & free & (thing & ~seen | ~thing & (each(dice() < .5) | (page == 0))), FREE, show)
    # the rest
    show = np.where(three & free & ~thing & (u < each(dice())), FREE, show); show = show.reshape(n, -1); y = np.concatenate([x[:, :PATCH], show], 1); wrong = y != x; count = wrong * 4. / (N - PATCH); mean = lambda q: q / np.maximum(1, q.sum(1, keepdims=True))
    if game in PASSAGES:                                              # the passages are known before the other walls. Or they are what it has to guess, bit by bit
        d = PASSAGES[game]; true = x[:, d]; bare = np.where(true == WALL, WALL, FREE); a = layer == 0; b = layer == 1; y[:, d] = np.where((a | b)[:, None], bare, y[:, d]); part = 4 if game == "d" else 1
        open_ = np.repeat(rng.random((n, len(d) // part)) < dice(1), part, 1) & a[:, None] & box.reshape(n, -1)[:, d - PATCH]; y[:, d] = np.where(open_, MASK, y[:, d]); wrong = y != x; first = np.zeros_like(wrong); first[:, d] = open_; count = np.where(a[:, None], .3 * mean(first), count)
    return y, np.where((layer == 1)[:, None], mean(y == MASK), count).astype(np.float32)
ORDER = np.full(256, 9); ORDER[[I(c) for c in "DF@kb"]] = 0, 1, 2, 3, 3       # the door first: then the others only have to know on which side of it they are
SHARE = dict(j=(0, .6, .15, .25), d=(.12, .35, .38, .15), c=(.12, .5, .23, .15))        # how much of the practice goes to the passages, the walls, the things and the rest

def lean(m, rare): m.write.bias = m.write.bias + mx.array([math.log(rare) if i in THINGS else 0. for i in range(K)])       # undo (or prepare) the extra weight of the rare letters
def train(m, draw, steps, batch=32, lr=2e-3, muon=.02, seed=0, warm=100, fade=.3, say=200, rare=4.):
    """The big square tables learn with Muon, the rest with AdamW.
    rare: how many times a hidden flag, start, key, door or pair of boots counts. There are a handful among two thousand letters, and everything hangs on
    them. Letters that count w times as much come out w times as likely, so afterwards log w is taken off their scores again."""
    lean(m, rare); extra = mx.array([rare if i in THINGS else 1. for i in range(K)]); shut = mx.array([-1e9 if i == WALL else 0. for i in range(10)])
    rng = np.random.default_rng(seed); last = int(steps * (1 - fade)); rate = lambda s: min(1, (s + 1) / warm) * (1 if s < last else .5 * (1 + math.cos(math.pi * (s - last) / max(1, steps - last))) * .95 + .05)
    big = lambda k, v: v.ndim == 2 and (k.startswith("mix.") or k in ("up.weight", "down.weight")); slow, fast = optim.AdamW(lr, weight_decay=.01), optim.Muon(muon, weight_decay=0.); opt = optim.MultiOptimizer([fast, slow], [big]); opt.init(m.trainable_parameters()); state = [m.state, opt.state]
    rows = ROWS[draw(rng, 1)[0, 0]]
    def loss(m, x, y, w):
        o = m(y, rows)[..., :10]; every, free = mx.logsumexp(o, -1), mx.logsumexp(o + shut, -1); mine = mx.take_along_axis(o, mx.minimum(x, 9)[..., None], -1)[..., 0]
        a = (mx.where(x == WALL, mine, free) - every) * (y == MASK); b = (mine - free) * (y == FREE) * extra[x]       # "?": a wall, or free. " ": what is there
        return -((a + b) * w).sum() / len(x)
    @partial(mx.compile, inputs=state, outputs=state)
    def one(x, y, w): l, g = nn.value_and_grad(m, loss)(m, x, y, w); g, _ = optim.clip_grad_norm(g, 1.); opt.update(m, g); return l
    def pages(): x = draw(rng, batch); y, w = hide(rng, x); return x.astype(np.int32), y.astype(np.int32), w
    tail, t = [], time.time()
    with ThreadPoolExecutor(1) as ahead:                              # the next pages are made while the network works on these
        ready = ahead.submit(pages)
        for s in range(steps):
            for o, top in ((slow, lr), (fast, muon)): o.learning_rate = mx.array(top * rate(s))
            xyw, ready = ready.result(), ahead.submit(pages); l = one(*map(mx.array, xyw)); mx.eval(l, state); tail.append(l.item())
            if say and (s + 1) % say == 0: print(f"  step {s+1}: {np.mean(tail[-say:]):.4f}, {(time.time() - t) / (s + 1) * 1000:.0f} ms a step", flush=True)
    lean(m, 1 / rare); return float(np.mean(tail[-100:]))

# ---- dreaming
def scores(f, x): return np.array(f(mx.array(x)))[..., :10].astype(np.float64)
def some(p, rng): return (p.cumsum(-1) < rng.random((*p.shape[:-1], 1)) * p.sum(-1, keepdims=True)).sum(-1).clip(0, p.shape[-1] - 1)       # one of them, by chance
def turns(holes, passes, slow, rng): return np.where(holes, (passes * rng.random(holes.shape) ** (1 / slow)).astype(int), -1)
def dream(m, start, passes=48, seed=0, slow=3., watch=None, proof=1, sharp=1.):
    """Fill in whatever is hidden in a batch of pages of one game. What is there already stays.
    Every hidden letter gets a random turn. The letters of one turn don't know of each other, and the first ones decide the most, so they come one at a
    time; the last ones follow from what is there, so many can come at once (slow = 1: the same number in every turn)."""
    x = np.array(start, np.int32); rng = np.random.default_rng(seed); f = mx.compile(partial(m, rows=ROWS[x[0, 0]])); soft = lambda o: np.exp(o - o.max(-1, keepdims=True)); see = lambda: watch.append(x.copy()) if watch is not None else None
    solid = lambda x: (lambda q: q[..., WALL] / q.sum(-1))(soft(scores(f, x)))       # how likely each place is a wall
    def walls(x, passes, only=slice(None)):
        here = np.zeros(x.shape, bool); here[:, only] = True; when = turns((x == MASK) & here, passes, slow, rng)
        for p in range(passes):
            now = when == p
            if now.any(): x = np.where(now, np.where(rng.random(x.shape) < solid(x), WALL, FREE), x); see()
        return x
    mine = x == MASK
    if x[0, 0] == I("c"): x = walls(x, passes // 2, PASSAGES["c"])    # the shafts
    if x[0, 0] == I("d"):                                             # the doorways, one after the other
        for j in rng.permutation(10):
            d = DOORWAYS[j]; now = x[:, d] == MASK
            if now.any(): q = solid(x)[:, d]; shut = rng.random(len(x)) < (q * now).sum(1) / np.maximum(1, now.sum(1)); x[:, d] = np.where(now, np.where(shut[:, None], WALL, FREE), x[:, d]); see()
    if LETTERS[x[0, 0]] in PASSAGES: mine[:, PASSAGES[LETTERS[x[0, 0]]]] = False
    x = walls(x, passes)                                              # the walls
    for _ in range(proof):                                            # second thoughts: where a tile doesn't fit all the others, dream that spot again
        bad = mine & (doubt(solid, x, mine, rng) < .1)
        if not bad.any(): break
        x = np.where(spread(bad, ROWS[x[0, 0]]) & mine, MASK, x); see(); x = walls(x, 8)
    x = furnish(f, x, rng, see, sharp); when = turns(x == FREE, max(1, passes // 4), slow, rng)
    for p in range(max(1, passes // 4)):                              # the rest
        now = when == p
        if now.any(): q = soft(scores(f, x)); q[..., [WALL] + THINGS] = 0; x = np.where(now, some(q, rng), x); see()
    return x
def doubt(solid, x, mine, rng, folds=8):
    """how likely each wall and each free place is, given all the others: an eighth of them is hidden at a time"""
    turn = rng.integers(0, folds, x.shape); out = np.ones(x.shape)
    for k in range(folds): h = mine & (turn == k); q = solid(np.where(h, MASK, x)); out[h] = np.where(x == WALL, q, 1 - q)[h]
    return out
def spread(spots, rows):                                              # the spots and the eight tiles around each
    p = np.pad(spots[:, PATCH:].reshape(len(spots), -1, rows), ((0, 0), (1, 1), (1, 1))); q = np.zeros_like(p)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): q |= np.roll(p, (a, b), (1, 2))
    out = np.zeros_like(spots); out[:, PATCH:] = q[:, 1:-1, 1:-1].reshape(len(spots), -1); return out
def furnish(f, x, rng, see=lambda: None, sharp=1.):
    """The things, on the finished map. There is one flag, so the scores for "flag" say where it is: draw its place, look again, and go on with the start
    and the boots. In a dungeon the door comes first and the key last. A second door or key comes as often as the model still expects one. A door is four tiles: once the first is
    there, the others go where they fit best."""
    game, b = LETTERS[x[0, 0]], len(x)
    for ch, most in {"j": (("F", 1), ("@", 1)), "c": (("F", 1), ("@", 1), ("b", 1)), "d": (("D", 8), ("F", 1), ("@", 1), ("k", 2))}[game]:
        c, part = I(ch), 4 if ch == "D" else 1; on = np.ones(b, bool)
        while True:
            n = (x == c).sum(1); on &= (n < most) & (x == FREE).any(1)
            if not on.any(): break
            o = scores(f, x); o[..., WALL] = -1e9; o -= o.max(-1, keepdims=True); p = np.exp(o); p = p[..., c] / p.sum(-1) * (x == FREE); left = p.sum(1); on &= (n == 0) | (n % part > 0) | (rng.random(b) < left / part); p = p ** sharp
            for i in np.flatnonzero(on): x[i, p[i].argmax() if n[i] % part else rng.choice(x.shape[1], p=p[i] / p[i].sum())] = c
            see()
    return x
def blank(game, n): x = np.full((n, N), MASK, np.int32); x[:, :PATCH] = I(game[0]); return x
def move(m, x, seed=0):
    """pick up the flag, the start, the boots, the doors and the keys, and find new places for them on the same map"""
    x = np.array(x, np.int32); x[np.isin(x, [0] + THINGS)] = FREE; x = furnish(mx.compile(partial(m, rows=ROWS[x[0, 0]])), x, np.random.default_rng(seed)); x[x == FREE] = 0; return x

# ---- playing: carts/levels.js decides
def judge(rows, workers=int(os.environ.get("WORKERS", 3))):
    """rows: dicts with game, text and what else judge.js wants. Returns its verdicts, in the same order."""
    rows = [{**r, "id": i} for i, r in enumerate(rows)]; parts = [rows[k::workers] for k in range(workers)]
    jobs = [subprocess.Popen(["nice", "-n", "4", "node", str(ROOT / "scripts" / "carts" / "levels" / "judge.js")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) for p in parts if p]
    with ThreadPoolExecutor(workers) as ex: outs = list(ex.map(lambda jp: jp[0].communicate("\n".join(map(json.dumps, jp[1])) + "\n")[0], zip(jobs, [p for p in parts if p])))
    v = sorted((json.loads(l) for o in outs for l in o.splitlines()), key=lambda d: d["id"]); assert len(v) == len(rows); return v

def cover(x, game, box, keep=True):
    """hide a box of a page, but leave the start and the flag where they are"""
    rows, cols = GAMES[game]; page = x[PATCH:].reshape(cols, rows); part = page[box["c"]:box["c"] + box["w"], box["r"]:box["r"] + box["h"]]
    part[~np.isin(part, [LETTERS.index("@"), LETTERS.index("F")]) if keep else slice(None)] = MASK

def mend(m, games, pages, verdicts, tries=6, passes=16, where="stuck", seed=0, need=True, leaks=False):
    """Where the good player is stuck, hide a box and dream it again.
    leaks: also where it is too easy, because the player got to the flag without a key, or without the boots. Then the things can be picked up instead,
    start, flag, boots, keys and doors, and find new places on the same map: always in the jungle, every other time in the cave. In a dungeon the
    walls are hardly ever wrong, so there the things move two times out of three, also when the player is stuck."""
    pages, verdicts, rng = np.array(pages, np.int32), list(verdicts), np.random.default_rng(seed + 77); plays, last = 0, {i: (pages[i].copy(), v) for i, v in enumerate(verdicts) if v["won"]}
    fine = lambda i: proper(games[i], verdicts[i]) if leaks else verdicts[i]["won"]; count = lambda: np.mean([fine(i) for i in range(len(pages))]); share = [count()]
    for n in range(tries):
        bad = [i for i in range(len(pages)) if not fine(i)]
        if not bad: share.append(share[-1]); continue
        lift = [i for i in bad if leaks and (n % 3 < 2 if games[i] == "dungeon" else verdicts[i]["won"] and (n % 2 or games[i] == "jungle"))]; stay = [i for i in bad if i not in lift]
        for i in stay:
            box = dict(verdicts[i]["box"])
            if where == "random": rows, cols = GAMES[games[i]]; box["r"], box["c"] = int(rng.integers(0, rows - box["h"] + 1)), int(rng.integers(0, cols - box["w"] + 1))
            cover(pages[i], games[i], box)
        for k in range(0, len(stay), 64): pages[stay[k:k + 64]] = dream(m, pages[stay[k:k + 64]], passes, seed=seed * 1000 + n * 50 + k)
        for k in range(0, len(lift), 64): pages[lift[k:k + 64]] = move(m, pages[lift[k:k + 64]], seed=seed * 1000 + n * 50 + k + 7)
        new = judge([dict(game=games[i], text=decode(games[i], pages[i]), n=n + 1, seed=seed * 100000 + i, need=need) for i in bad]); plays += len(bad)
        for i, v in zip(bad, new):
            verdicts[i] = {**v, "mended": n + 1}
            if v["won"]: last[i] = pages[i].copy(), verdicts[i]
        share.append(count())
    for i, v in enumerate(verdicts):                                  # no luck: go back to the last version that could be finished
        if not v["won"] and i in last: pages[i], verdicts[i] = last[i]
    return pages, verdicts, [round(float(s), 3) for s in share], plays

def proper(game, v):
    """A way to the flag isn't enough: letters thrown at random put it next to the start now and then. One start, one flag, and a way that asks
    for something: a hundred tiles of jungle, a key for a door, or the boots."""
    return bool(v["won"] and v["starts"] == 1 and v["flags"] == 1 and {"jungle": v.get("steps", 0) >= 100, "dungeon": v.get("opened", 0) > 0, "cave": v.get("needs", False)}[game])
def effort(game, v):                                                  # how much a proper level asks of the player
    return None if not proper(game, v) else v["jumps"] + v["frames"] / 1e4 if game == "jungle" else v["frames"] / 30

def tidy(game, text, rng):
    """the same help for every method: only the first start and the last flag stay, and a missing one goes to a random spot to stand on"""
    rows, cols = GAMES[game]; page = np.array([list(r) for r in text.split("\n")])
    for ch, keep in (("@", 0), ("F", -1)):
        there = np.argwhere(page.T == ch)                              # column by column
        for i, (c, r) in enumerate(there):
            if i != (keep % len(there)): page[r, c] = "."
        if not len(there):
            free = page == "."
            if game != "dungeon": free[:-1] &= page[1:] == "#"; free[-1] = False
            spots = np.argwhere(free)
            if len(spots): page[tuple(spots[rng.integers(len(spots))])] = ch
    return "\n".join("".join(r) for r in page)
def plain(game, n=None, skip=0):
    rows = [json.loads(l) for l in open(HERE / "data" / f"plain-{game}.jsonl")][skip:]; return rows[:n] if n else rows
def plenty(game):                                                     # ten thousand plain levels: the first two thousand, and data/more
    return plain(game) + [json.loads(l) for f in sorted((HERE / "data" / "more").glob(f"{game}-*.jsonl")) for l in open(f)]
def first_pool(game):
    """the plain levels with their efforts. carts/makers.js has played them already; only for dungeons it didn't write down whether a door is opened"""
    rows = plain(game)
    if game != "dungeon": return [dict(text=r["text"], effort=r["jumps"] + r["frames"] / 1e4 if game == "jungle" else r["frames"] / 30, round=0) for r in rows]
    return [dict(text=r["text"], effort=e, round=0) for r, v in zip(rows, judge([dict(game=game, text=r["text"]) for r in rows])) if (e := effort(game, v))]
def drawer(game, texts):
    """batches of one game. Dungeons and caves are mirrored half of the time, and dungeons turned upside down as well"""
    data = np.stack([encode(game, t) for t in texts]); page = data[:, PATCH:].reshape(len(data), GAMES[game][1], -1)
    data = np.concatenate([data] + [np.concatenate([data[:, :PATCH], np.flip(page, w).reshape(len(data), -1)], 1) for w in {"jungle": [], "dungeon": [(1,), (2,), (1, 2)], "cave": [(1,)]}[game]])
    return lambda rng, b: data[rng.integers(len(data), size=b)]
def dreamer(name, game):                                              # every game has its own network
    p = HERE / "models" / f"{name}-{game}.npz"; return load(p if p.exists() else HERE / "models" / f"{name}.npz")
def busy():                                                           # somebody else's model on the GPU? then wait
    rows = subprocess.run(["ps", "-axo", "command="], capture_output=True, text=True).stdout.splitlines()
    return next((r for r in rows if re.match(r"\S*[Pp]ython\S* .*(stable_dream|dream\.carts|dream\.worlds)", r)), "")
def wait_turn():
    said = False
    while busy():
        if not said: print("waiting: another model is on the GPU", flush=True); said = True
        time.sleep(20)
