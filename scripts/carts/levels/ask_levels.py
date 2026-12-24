"""python3 ask_levels.py GAME [tries] : the obvious thing first. LLaDA-8B sees two levels and is asked for a third. A jungle is written one line for each
column, the others row by row, and only tokens made of the ten tile letters are allowed. Whatever comes out is cut or filled up to the right size."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import json, os, sys, time; os.environ.setdefault("HF_HUB_OFFLINE", "1")
from pathlib import Path
HERE = Path(__file__).resolve().parents[3] / "runs" / "levels-lab"
import random, torch
from dream.llada import MASK_ID, MODEL, patch_transformers
GAME = sys.argv[1]; TRY = int(sys.argv[2]) if len(sys.argv) > 2 else 5; DRY = "--dry" in sys.argv; WIDE, LINES = dict(jungle=(16, 128), dungeon=(64, 32), cave=(64, 32))[GAME]
rows = [json.loads(l) for l in open(HERE / "data" / f"plain-{GAME}.jsonl")]
turn = lambda t: "\n".join("".join(r[c] for r in t.split("\n")) for c in range(len(t.split("\n")[0]))) if GAME == "jungle" else t; turned = turn
patch_transformers()
from transformers import AutoModel, AutoTokenizer
tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True); enc = lambda s: tok(s, add_special_tokens=False).input_ids
SAY = dict(jungle="""Levels for a small run-and-jump game, written as text. Each line is one column of the level, from the sky down to the ground, always 16 letters. The hero starts at @ on the left and has to reach the flag F on the right, 128 columns further on.
. air   # ground   ^ spikes   o coin   e creature   @ start   F flag
The hero can jump up 4 tiles and across 6. Pits, spikes and creatures are in the way, but every level can be finished.

""", dungeon="""Levels for a small game seen from above, written as text. A dungeon is 64 letters wide and 32 lines high, with eight rooms in two rows of four. The hero starts at @, has to find the key k, open the locked door DD with it, and reach the flag F.
. floor   # wall   D door   k key   ^ spikes   o coin   e ghost   @ start   F flag
The flag is always behind the door and the key in front of it. Every dungeon can be finished.

""", cave="""Levels for a small jumping game, written as text. A cave is 64 letters wide and 32 lines high, with halls one above the other and shafts between them. The hero starts at @, has to find the boots b, which let it jump twice as high, and reach the flag F further up.
. air   # rock   b boots   ^ spikes   o coin   e creature   @ start   F flag
The hero can jump up 4 tiles, and 8 with the boots. Every cave can be finished, but not without the boots.

""")[GAME]
ok = [i for i in range(len(tok)) if (t := tok.decode([i])) and set(t) <= set({"jungle": ".#^oe@F\n", "dungeon": ".#^oe@FkD\n", "cave": ".#^oe@Fb\n"}[GAME]) and len(t) <= WIDE + 1 and t.count("\n") <= 1]
print(len(ok), "tokens allowed;", "one level is", [len(enc(turned(r["text"]))) for r in rows[:6]], "tokens", flush=True)
if DRY: sys.exit()
dev = "mps"; model = AutoModel.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval(); model.config.use_cache = False; model.requires_grad_(False)
allowed = torch.tensor(ok, device=dev); out = open(HERE / "out" / f"asked-{GAME}.jsonl", "w")
from dream.levels import judge, proper, tidy
import numpy as np
for k in range(TRY):
    t = time.time(); rng = random.Random(50 + k); gen = torch.Generator().manual_seed(k); a, b = rng.sample(rows, 2); la, lb = enc(turned(a["text"])), enc(turned(b["text"]))
    x = torch.tensor([enc((tok.bos_token or "") + SAY + "Level 1\n") + la + enc("\n\nLevel 2\n") + lb + enc("\n\nLevel 3\n") + [MASK_ID] * ((len(la) + len(lb)) // 2) + enc("\n\nLevel 4\n")], device=dev); start = (x[0] == MASK_ID).nonzero()[0, 0].item(); n = (x[0] == MASK_ID).sum().item(); passes = 0
    while True:                                                                  # the surest first, among the 64 leftmost blanks
        at = (x[0] == MASK_ID).nonzero()[:64, 0]
        if not len(at): break
        with torch.no_grad(): lo = model(x).logits[0, at][:, allowed].float()
        u = torch.rand(lo.shape, generator=gen).to(dev).clamp(1e-10, 1); pick = (lo / .8 - torch.log(-torch.log(u))).argmax(-1); conf = torch.softmax(lo, -1).gather(-1, pick[:, None])[:, 0]
        best = conf.topk(min(8, len(at))).indices; x[0, at[best]] = allowed[pick[best]]; passes += 1; torch.mps.empty_cache()
    raw = tok.decode(x[0, start:start + n].tolist()); cols = [c for c in raw.split("\n") if c]; good = sum(len(c) == WIDE for c in cols); cols = [(c + "#" * WIDE)[:WIDE] for c in cols][:LINES]
    while len(cols) < LINES: cols.append(cols[-1] if cols else "." * WIDE)
    text = "\n".join("".join(c[r] for c in cols) for r in range(WIDE)) if GAME == "jungle" else "\n".join(cols); fixed = tidy(GAME, text, np.random.default_rng(k)); v = judge([dict(game=GAME, text=fixed, need=True)], 1)[0]
    d = dict(n=k, won=v["won"], proper=proper(GAME, v), why=v.get("why"), jumps=v.get("jumps"), lines=len([c for c in raw.split("\n") if c]), right=good, starts=text.count("@"), flags=text.count("F"), passes=passes, secs=round(time.time() - t), text=fixed, raw=raw)
    out.write(json.dumps(d) + "\n"); out.flush(); print(json.dumps({q: d[q] for q in d if q not in ("text", "raw")}), flush=True)
