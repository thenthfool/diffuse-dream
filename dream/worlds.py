"""Agent: Plover (Claude Code) · 2026-12-23 · Fool asked: "can we try dreaming different stable envs?"

LLaDA dreams small simulated worlds for training agents. The seeds (carts/worlds/) are eleven miniatures of tasks that
stable-envs has (github.com/galilai-group/stable-envs): cart-pole, mountain car, pendulum, two rooms, push-T, reacher,
ball in cup, rocket landing, slide the puck, hop the traffic jam, a 3D room of moving blocks. They are written for our own
console (carts/console.js), not for that library. Every world has named knobs at the top (gravity, push, ...), then the
six functions of a cart: init, move (buttons), step (physics), hit (goals and failures), spawn, draw.

Each child gets a report card (carts/card.js) that asks what stable-envs asks of its own: does it run, does a saved state
carry on exactly, can the task be solved (a good player beats every blind one), and does each knob do something?

Six ways to make a child:
  cross    one world's player and physics with another's things and goals: a rocket that has to push the T. mix() does it line by
           line, without a model. Then the model names the new world and redoes the 6% of its tokens that it finds least likely
  change   one function (or the knobs) of one world is blanked and refilled: its whole body, or 1-4 lines of it
  twist    the model thinks of one new rule for the parent, in words, after three examples. Then it writes a few lines of code for it, in
           the function where the rule seems to belong, after six examples of rules in code (HOW). Nothing that was there is removed. Kept are the fewest of the new lines
           that run and change the picture or the score (card.js --same); if there are none, it is on to another world and another rule, up to --repairs
           times. At the end it names the world
  idea     the model writes the name and one-line description of a new world, a twist on the parent (in the first runs: after reading
           the list of all worlds). Then two or three of the parent's functions are blanked whole and written again to fit
  again    a child that runs but can't be solved gets another chance: its move, step, hit or spawn is written again
  scratch  the baseline, "just ask": one world as an example, a new description, and all six bodies written at once
A draft that doesn't run is repaired, up to --repairs times: the functions that don't parse, and the lines that use a name nobody
declared, are blanked and written again (a name used like a number becomes a new knob). If it runs but there is nothing to see or
do, the part that card.js blames is written again, at most twice. The error of every check is recorded. From the second round on,
parents are the worlds that can be solved, weighted by how differently they behave from the rest.

The predictions (W1 to W11), what came of them, and why there are so many runs: PREDICTIONS.md, "Dreaming small worlds".

  python3 -m dream.worlds --run-id worlds-3 --rounds cross:16
  python3 -m dream.worlds --run-id worlds-10 --parents runs/worlds-parents --rounds twist:25/twist:10 --seed 5
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARTS = ROOT / "carts"
GENES = ["init", "move", "step", "hit", "spawn", "draw"]
CONSOLE = set("W H cls pset rect num btn rnd near clamp p things score lives t".split()) | set(GENES)
JS = set("""break case catch const continue default delete do else false finally for function if in instanceof let new null of return
switch this throw true try typeof undefined var void while Math Number Array Object Infinity NaN Boolean String parseInt parseFloat
isNaN isFinite Set Map""".split())
NAME = r"[A-Za-z_$][\w$]*"
word = lambda n: r"(?<![\w$.])" + re.escape(n) + r"(?![\w$])"
SIG = re.compile(r"^function\s+(init|move|step|hit|spawn|draw)\s*\(", re.M)
MANUAL = """// Small worlds for training agents: 64x64 pixels, colours 0 black 1 white 2 red 3 orange 4 yellow 5 green 6 blue 7 purple.
// First the knobs, one per line. p = the agent, things = everything else; score; lives; t (frame). Each frame runs
// move() (buttons), step() (physics), hit() (goals and failures), spawn() (new goals), draw().
// cls(c) rect(x,y,w,h,c) pset(x,y,c) num(x,y,n,c) rnd(n) near(a,b) clamp(v,lo,hi); btn(0 left, 1 right, 2 up, 3 down, 4 fire).
"""


def split(src):
    m = [(x.start(), x.group(1)) for x in SIG.finditer(src)]
    out = {"head": src[: m[0][0] if m else len(src)]}
    for j, (i, g) in enumerate(m):
        out.setdefault(g, src[i: m[j + 1][0] if j + 1 < len(m) else len(src)].rstrip() + "\n")
    return out


def join(g):
    return g.get("head", "") + "".join(g.get(k, "") for k in GENES)


def title(src):
    m = re.match(r"\s*//\s*([^\n]*)", src)
    return m.group(1).strip() if m else ""


def closed(part):
    """A function up to its closing brace, plus any helper functions written after it. Whatever else follows is dropped: the
    model likes to add a main loop of its own."""
    out, rest = "", part
    while (m := re.search(r"^function\s+\w+\s*\(", rest, re.M)):
        depth, i, quote = 0, m.end(), ""
        while i < len(rest):
            c = rest[i]
            if quote:
                i += c == "\\"; quote = "" if c == quote else quote
            elif rest.startswith("//", i):
                i = (rest + "\n").find("\n", i)
            elif c in "'\"`":
                quote = c
            elif c in "{}":
                depth += 1 if c == "{" else -1
                if not depth:
                    break
            i += 1
        else:
            return out + rest[m.start():]                                  # never closed: leave it for the repairs
        out += rest[m.start(): i + 1] + "\n"; rest = rest[i + 1:]
    return out


def pieces(s, marks):
    """s cut at the marks, except inside brackets, quotes and comments."""
    out, depth, quote, i, a = [], 0, "", 0, 0
    while i < len(s):
        c = s[i]
        if quote:
            i += c == "\\"; quote = "" if c == quote else quote
        elif s.startswith("//", i):
            i = (s + "\n").find("\n", i) - 1
        elif c in "'\"`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c in marks and depth <= 0:
            out.append(s[a:i]); a = i + 1
        i += 1
    return out + [s[a:]]


def loosen(part):
    """A const that the code goes on to change becomes a let."""
    out, pos = [], 0
    for m in re.finditer(r"\bconst\s+", part):
        said = re.split(r"[;\n]|\bof\b|\bin\b", part[m.end():], maxsplit=1)[0]; after = part[m.end() + len(said):]
        names = [n.group(1) for d in pieces(said, ",") if (n := re.match(r"\s*([A-Za-z_$][\w$]*)", d))]
        change = any(re.search(rf"(?<![\w$.]){re.escape(n)}\s*(?:[-+*/%]=|\+\+|--|=(?![=>]))|(?:\+\+|--){re.escape(n)}(?![\w$])", re.sub(r"\b(?:const|let|var)\s[^;\n]*", " ", after)) for n in names)
        out += [part[pos:m.start()], "let " if change else m.group()]; pos = m.end()
    return "".join(out) + part[pos:]


def tidy(src):
    """One knob per line at the top, and no more than that: declarations of what the console already has, of the same name twice, or of
    something never used are dropped, and so is any code outside the functions."""
    g = split(src)
    g.update({k: loosen(closed(g[k])) for k in GENES if k in g})
    first, _, head = g["head"].partition("\n")
    found = []
    for st in pieces(head, ";\n"):
        if m := re.match(r"\s*(?:let|const|var)\s+(.*)", st, re.S):
            for d in pieces(m.group(1), ","):
                if n := re.match(r"\s*([A-Za-z_$][\w$]*)\s*(?:=(.*))?$", d, re.S):
                    v = (n.group(2) or "0").strip() or "0"
                    found.append((n.group(1), f"{'const' if '=>' in v or v.startswith('function') else 'let'} {n.group(1)} = {v};"))
        elif m := re.match(r"\s*function\s+(\w+)", st):
            found.append((m.group(1), st.strip()))
    rest, seen, out = "".join(g.get(k, "") for k in GENES), set(CONSOLE), [first]
    for i, (name, line) in enumerate(found):
        others = rest + "\n".join(l for j, (_, l) in enumerate(found) if j != i)
        if name not in seen and re.search(r"(?<![\w$.])" + re.escape(name) + r"(?![\w$])", others):
            seen.add(name); out.append(line)
    g["head"] = "\n".join(out) + "\n"
    return join(g)


def unknown(src):
    """The names that the code uses and never declares."""
    code = re.sub(r"//[^\n]*|'[^'\n]*'|\"[^\"\n]*\"|`[^`]*`", " ", src)
    made = set(re.findall(r"\bfunction\s+([A-Za-z_$][\w$]*)", code)) | set(re.findall(r"([A-Za-z_$][\w$]*)\s*=>", code))
    for args in re.findall(r"\(([^()]*)\)\s*=>|\bfunction\s*\w*\s*\(([^()]*)\)|\bcatch\s*\(([^()]*)\)", code):
        made |= set(re.findall(r"[A-Za-z_$][\w$]*", " ".join(args)))
    for m in re.finditer(r"\b(?:let|const|var)\s+", code):
        for d in pieces(re.split(r"[;\n]|\bof\b|\bin\b", code[m.end():], maxsplit=1)[0], ","):
            made |= set(re.findall(r"[A-Za-z_$][\w$]*", d.split("=")[0]))
    out = []
    for m in re.finditer(r"(?<![\w$.])[A-Za-z_$][\w$]*", code):
        n = m.group(); key = code[m.end():].lstrip()[:1] == ":" and code[:m.start()].rstrip()[-1:] in "{,"
        if n not in made | CONSOLE | JS and n not in out and not key:
            out.append(n)
    return out


def cross_heads(a, b, name):
    body = lambda h: [l for l in h.splitlines() if l.strip() and not l.strip().startswith("//")]
    return "\n".join([f"// {name}"] + body(a) + [l for l in body(b) if l not in body(a)]) + "\n"


def body(src, g):
    """What is between a function's braces."""
    m = next((x for x in SIG.finditer(src) if x.group(1) == g), None)
    if not m:
        return ""
    nxt = next((x.start() for x in SIG.finditer(src) if x.start() > m.start()), len(src))
    lb, rb = src.find("{", m.end()), src.rfind("}", m.start(), nxt)
    return src[lb + 1: rb].strip("\n") if 0 <= lb < rb else ""


def units(body):
    """The lines of a function's body, with blocks and `else` kept together."""
    out, depth = [], 0
    for ln in body.split("\n"):
        if out and (depth > 0 or re.match(r"\s*else\b", ln)):
            out[-1] += "\n" + ln
        elif ln.strip():
            out.append(ln)
        code = re.sub(r"//.*|'[^']*'|\"[^\"]*\"", "", ln)
        depth += sum(code.count(c) for c in "([{") - sum(code.count(c) for c in ")]}")
    return out


def declares(unit):
    """The names that a line of code declares with const, let or var."""
    m = re.match(r"\s*(?:const|let|var)\s+([^;]*)", unit)
    return [n.group(1) for d in pieces(m.group(1), ",") if (n := re.match(rf"\s*({NAME})", d))] if m else []


def about_things(us, fields=()):
    """The numbers of the lines about the things (or about these fields of p); of the other lines that those can't do without; and of
    the rest, minus what only the first kind used."""
    uses = lambda u, names: any(re.search(word(n), u) for n in names)
    its = {i for i, u in enumerate(us) if uses(u, ["things"]) or any(re.search(rf"\bp\.{re.escape(f)}\s*=[^=]", u) for f in fields)}
    while more := {i for i, u in enumerate(us) if i not in its and any(uses(u, declares(us[j])) for j in its)}:
        its |= more
    need = {i for i, u in enumerate(us) if i not in its and (any(uses(us[j], declares(u)) for j in its) or ("return;" in u and its and i < max(its)))}
    rest = set(range(len(us))) - its
    while idle := {i for i in rest if (n := declares(us[i])) and not any(uses(us[j], n) for j in rest - {i})}:
        rest -= idle
    return its, need, rest


def mix(a, b, name):
    """a's player and physics with b's things and goals, line by line and without a model. None if b has no things, p can't be read, or their scales differ."""
    ua, ub = ({g: units(body(s, g)) for g in GENES} for s in (a, b))
    pa, pb = (re.search(r"\bp = \{(.*?)\};", "\n".join(u["init"]), re.S) for u in (ua, ub))
    if not pa or not pb or not any("things" in u for g in ("hit", "spawn") for u in ub[g]):
        return None
    field = lambda m: {f.split(":")[0].strip(): f.strip() for f in pieces(m.group(1), ",") if f.strip()}
    fa, fb, new = field(pa), field(pb), {}
    if any(re.match(r"w:\s*0?\.", f.get("w", "")) for f in (fa, fb)):
        return None                                                # the 3D room is 9 wide, not 64: its things don't fit anywhere else
    pick = lambda g, w: [u for i, u in enumerate(ub[g]) if i in w[0] | w[1]]
    while True:                                                    # b's lines may keep things in p that a's p doesn't have
        its = {g: pick(g, about_things(ub[g], new)) for g in GENES}; lines = "\n".join(u for g in GENES for u in its[g])
        more = {k: v for k, v in fb.items() if k not in fa and k not in new and re.search(rf"\bp\.{re.escape(k)}\b", lines)}
        if not more:
            break
        new.update(more)
    # what a keeps in p only for its own goal goes too (p.best in push-T)
    seen = lambda k: [(g, i) for g in GENES[1:] for i, u in enumerate(ua[g]) if re.search(rf"\bp\.{re.escape(k)}\b", u)]
    goal = [k for k in fa if k not in ("x", "y", "vx", "vy", "w", "h", "c") and seen(k) and all(i in about_things(ua[g])[0] or re.match(rf"\s*p\.{re.escape(k)}\s*=[^=]", ua[g][i]) for g, i in seen(k))]
    mine = {g: [ua[g][i] for i in sorted(about_things(ua[g], goal)[2])] for g in GENES}

    def both(x, y):
        """x and then y; y first if x may return early; x in a function of its own if that doesn't help or they share a name."""
        stops = lambda us: any("return;" in u for u in us)
        clash = {n for u in x for n in declares(u)} & {n for u in y for n in declares(u)}
        if x and y and (clash or stops(x) and stops(y)):
            return ["  (() => {"] + ["  " + u.replace("\n", "\n  ") for u in x] + ["  })();"] + y
        return y + x if stops(x) else x + y
    out = {"init": mine["init"][:1] + [u for u in its["init"] if "things" in u] + mine["init"][1:], "move": mine["move"], "step": both(mine["step"], its["step"]),
           "hit": both(its["hit"], mine["hit"]), "spawn": both(its["spawn"], mine["spawn"])}
    if "lives--" in "\n".join(its["hit"]) and "init()" not in "\n".join(out["hit"]):
        out["hit"].append("  if (lives <= 0) init();")
    if its["move"]:                                                # walls: where the player was, its move, then the check
        g = "step" if re.search(r"\bp\.x\s*[-+*]?=", "\n".join(mine["step"])) else "move"
        was = [u for u in its["move"] if "things" not in u]
        out[g] = was + [u for u in out[g] if u not in was] + [u for u in its["move"] if u not in was]
    k = next((i for i, u in enumerate(mine["draw"]) if re.search(r"\bp\.", u)), len(mine["draw"]))
    out["draw"] = mine["draw"][:k] + its["draw"] + mine["draw"][k:]
    if new:
        out["init"] = [u.replace(pa.group(1), pa.group(1).rstrip() + ", " + ", ".join(new.values()) + " ") for u in out["init"]]
    return tidy(join({"head": cross_heads(split(a)["head"], split(b)["head"], name), **{g: f"function {g}() {{\n" + "\n".join(out[g]) + "\n}\n" for g in GENES}}))


PAIR = """// Give the player of one world the goal of another, and you have a new world. One line each:
// boat: steer the boat past the rocks with the wind behind you
// apples: catch the falling apples in the basket
// new world: harvest: steer the boat under the trees and catch the apples before they fall in the river
//
// kite: keep the kite up in the gusty wind
// maze: find the way out without touching the walls
// new world: skyway: keep the kite flying and steer it out of the maze
//
// {}
// {}
// new world:"""


TWIST = """// A world, and a new world that grew out of it with a twist. One line each:
// boat: steer the boat past the rocks with the wind behind you
// new world: storm: steer the boat past the rocks while the waves push you back
//
// kite: keep the kite up in the gusty wind
// new world: rainmaker: keep the kite up and touch the clouds to make it rain
//
// {}
// new world:"""


RULE = """// A world, and one new rule that makes it more interesting. One line each:
// boat: steer the boat past the rocks
// new rule: now and then a gust of wind pushes the boat to the left
//
// basket: catch the apples that fall from the tree
// new rule: a rotten apple costs a life
//
// fox: chase the rabbit around the field
// new rule: the rabbit runs away when the fox comes near
//
// {}
// new rule:"""


NAMED = """// A world, a new rule, and a name and one line for the world that it became:
// boat: steer the boat past the rocks
// new rule: now and then a gust of wind pushes the boat to the left
// new world: storm: steer the boat past the rocks and mind the gusts of wind
//
// basket: catch the apples that fall from the tree
// new rule: a rotten apple costs a life
// new world: orchard: catch the good apples and let the rotten ones fall
//
// {}
// new rule: {}
// new world:"""


HOW = """// A new rule takes one or two lines of code. Things only move if you change their x or y. Some from other worlds:
  // new rule: the wind blows the boxes to the left
  for (const b of things) b.x -= 0.1;
  // new rule: the boxes sink slowly and start again at the top
  for (const b of things) { b.y += 0.2; if (b.y > H) b.y = 8; }
  // new rule: the fire button gives a short burst of speed
  if (btn(4)) p.vx *= 1.2;
  // new rule: hanging about in the corner costs a point now and then
  if (t % 60 === 0 && p.x < 8 && p.y < 16) score--;
  // new rule: now and then a red bomb appears
  if (t % 90 === 0) things.push({ x: rnd(60), y: 10 + rnd(40), vx: 0, vy: 0, w: 3, h: 3, c: 2, k: 9 });
  // new rule: touching a red bomb costs a life
  for (const b of things) if (b.k === 9 && near(b, p)) { lives--; b.x = -50; }

"""


def where(rule):
    """The function that a new rule belongs in, going by its words."""
    if re.search(r"\b(press|button|fire|jump|brake|steer|faster|slower)", rule): return "move"
    if re.search(r"\b(life|lives|points?|scores?|costs?|counts?|double|catch|touch|hit)", rule): return "hit"
    if re.search(r"\b(appear|falls?|drops?|new|another|every|now and then|sometimes)", rule): return "spawn"
    return "step"


def novelty(sig, others, k=5):
    clip = lambda s: [min(1.0, max(0.0, float(v))) for v in s]
    d = sorted(math.dist(clip(sig), clip(o)) for o in others)
    return sum(d[:k]) / max(1, min(k, len(d)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--rounds", default="cross:16", help="op:children,... for each round, rounds split by /")
    ap.add_argument("--first", type=int, default=0, help="count rounds from here")
    ap.add_argument("--after", help="start from the worlds of an earlier run too")
    ap.add_argument("--parents", help="a folder with worlds and their cards.jsonl: breed from the ones that can be solved, not from the seeds")
    ap.add_argument("--seed-dir", default=str(CARTS / "worlds")); ap.add_argument("--runs-dir", default=str(ROOT / "runs"))
    ap.add_argument("--tries", type=int, default=1); ap.add_argument("--repairs", type=int, default=5); ap.add_argument("--per-step", type=int, default=8)
    ap.add_argument("--sure", type=float, default=0.8, help="also commit every blank the model is at least this sure of")
    ap.add_argument("--window", type=int, default=64, help="how many of the leftmost blanks a pass may fill")
    ap.add_argument("--temperature", type=float, default=0.6); ap.add_argument("--seed", type=int, default=0)
    from dream.llada import MASK_ID, MODEL, patch_transformers
    ap.add_argument("--model", default=MODEL)
    a = ap.parse_args(argv)
    import torch
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    newlines = [i for i, t in enumerate(tok.convert_ids_to_tokens(range(len(tok)))) if t and ("\u010a" in t or "\n" in t)]   # Ċ
    comments = [i for i in range(len(tok)) if (t := tok.decode([i])) and ("//" in t or "/*" in t)]
    banned = [i for i in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(i, int)]
    rng = random.Random(a.seed); gen = torch.Generator().manual_seed(a.seed); used = {"steps": 0}
    enc = lambda s: tok(s, add_special_tokens=False).input_ids
    start = enc((tok.bos_token or "") + MANUAL)

    def fill(ctx, ids, temperature=None, ban=(), prose=False, least=None):
        """Fill the blanks in ids, given ctx before them. A pass looks at the --window leftmost blanks and keeps the surest: at least
        --per-step of them, and all that are --sure. Neighbours are kept together only if both are near certain, because they were
        guessed without seeing each other (that is how `W = = 64` comes about). prose: one token a pass. least: instead of --per-step."""
        temp = temperature or a.temperature
        x = torch.tensor([ctx + ids], device=dev)
        while True:
            at = (x[0] == MASK_ID).nonzero()[: a.window, 0]
            if not len(at):
                return x[0, len(ctx):].tolist()
            with torch.no_grad():
                lo = model(x).logits[0, at].float()
            lo[:, banned + list(ban)] = float("-inf")
            u = torch.rand(lo.shape, generator=gen).to(dev).clamp(1e-10, 1)
            pick = (lo / temp - torch.log(-torch.log(u))).argmax(-1)
            conf = torch.softmax(lo, -1).gather(-1, pick[:, None])[:, 0]
            took = {}
            for c, i, w in sorted(zip(conf.tolist(), at.tolist(), pick.tolist()), reverse=True):
                if took and (prose or len(took) >= (least or a.per_step) and c < a.sure):
                    break
                if c >= 0.97 or not took.keys() & {i - 2, i - 1, i + 1, i + 2}:
                    took[i] = w
            x[0, list(took)] = torch.tensor(list(took.values()), device=dev)
            used["steps"] += 1

    def redo(src, spans, grow=(0.8, 1.4), **how):
        """Blank these character spans of src and let the model refill them."""
        e = tok(src, add_special_tokens=False, return_offsets_mapping=True)
        hit = [any(s < q and f > r for r, q in spans) for s, f in e.offset_mapping]
        ids, i = [], 0
        while i < len(hit):
            j = i
            while j < len(hit) and hit[j]:
                j += 1
            if j > i:
                ids += [MASK_ID] * max(2, round((j - i) * rng.uniform(*grow))); i = j
            else:
                ids.append(e.input_ids[i]); i += 1
        return tok.decode(fill(start, ids, **how))

    def smooth(src, frac):
        """Redo the share of tokens that the model finds least likely where they stand (never the signatures or braces)."""
        e = tok(src, add_special_tokens=False, return_offsets_mapping=True)
        lock = [(m.start(), m.end()) for m in SIG.finditer(src)] + [(m.start(), m.end()) for m in re.finditer(r"^\}|^// [^\n]*\n|^let \w+", src, re.M)]
        x = torch.tensor([start + e.input_ids], device=dev)
        with torch.no_grad():
            lp = torch.log_softmax(model(x).logits[0, len(start):].float(), -1).gather(-1, x[0, len(start):, None])[:, 0]
        used["steps"] += 1
        free = [i for i, (s, f) in enumerate(e.offset_mapping) if not any(s < q and f > r for r, q in lock)]
        worst = sorted(free, key=lambda i: float(lp[i]) + 0.5 * rng.random())[: max(1, round(frac * len(free)))]
        ids = list(e.input_ids)
        for i in worst:
            ids[i] = MASK_ID
        return tok.decode(fill(start, ids))

    def body_span(src, g):
        """The part of a function between its braces; for "head", everything under the title."""
        if g == "head":
            m = SIG.search(src); first = src.find("\n") + 1
            return (first, m.start()) if m and m.start() > first else None
        m = next((x for x in SIG.finditer(src) if x.group(1) == g), None)
        if not m:
            return None
        nxt = next((x.start() for x in SIG.finditer(src) if x.start() > m.start()), len(src))
        lb, rb = src.find("{", m.end()), src.rfind("}", m.start(), nxt)
        return (lb + 1, rb) if 0 <= lb < rb else None

    def repair(src, q):
        """Blank what is wrong and let the model write it again: the functions that don't parse; the lines that use a name nobody
        declared (if it is used like a number, it becomes a new knob, and the model picks its value); else up to three of the lines with
        the name in the error message. If nothing is broken but nothing happens either, that is the part that card.js blames."""
        bad = [sp for g in q.get("bad", []) if (sp := body_span(src, g))]
        rest = src
        for s0, s1 in sorted(bad, reverse=True):
            rest = rest[:s0] + rest[s1:]
        word = lambda n: r"(?<![\w$.])" + re.escape(n) + r"(?![\w$])"
        names = unknown(rest)
        fresh = [n for n in names if not re.search(word(n) + r"\s*(?:[\[(.]|[-+*/]?=(?!=)|\+\+|--)", rest)][:3] if SIG.search(src) else []
        for n in fresh:
            at = SIG.search(src).start(); src = src[:at] + f"let {n} = 0.5;\n" + src[at:]
        spans = [sp for g in q.get("bad", []) if (sp := body_span(src, g))]
        spans += [m.span(1) for n in fresh for m in re.finditer(rf"^let {re.escape(n)} = (0\.5);", src, re.M)]

        def lines(pattern):
            out, pos = [], 0
            for ln in src.split("\n"):
                if pos and re.search(pattern, ln) and not SIG.match(ln):
                    out.append((pos + len(ln) - len(ln.lstrip()), pos + len(ln)))
                pos += len(ln) + 1
            return out
        if odd := [n for n in names if n not in fresh]:
            hit = lines("|".join(map(word, odd))); spans += rng.sample(hit, min(6, len(hit)))
        if not spans and q.get("name"):
            hit = lines((r"(let|const|var)\b[^;]*" if "already" in q["error"] else "") + r"(?<![\w$])" + re.escape(q["name"]) + r"(?![\w$])")
            spans = rng.sample(hit, min(3, len(hit)))
        spans = spans or [sp for g in ([q["dull"]] if q.get("dull") else ["move", "step"]) if (sp := body_span(src, g))]
        return tidy(redo(src, spans, (0.9, 1.3))) if spans else src

    def new_title(known, before=""):
        """A name and one line for a world that isn't among the known ones; before is the text that leads up to it."""
        for _ in range(3 if before else 6):
            ctx = start + enc(before or "// The worlds so far, one line each:\n" + "".join(f"// {k}\n" for k in rng.sample(known, len(known))) + "//")
            ids = fill(ctx, [MASK_ID] * rng.randint(13, 22) + enc("\n"), temperature=0.8, ban=newlines, prose=True)
            s = re.sub(r"\s+", " ", tok.decode(ids).split("\n")[0]).strip(" /")
            m = re.match(r"([a-zT][a-zT ]{2,18}): (.{15,140})$", s)
            if m and m.group(1) not in [k.split(":")[0] for k in known]:
                return s
        return None

    def new_rule(name):
        for _ in range(6):
            ids = fill(start + enc(RULE.format(name)), [MASK_ID] * rng.randint(8, 16) + enc("\n"), temperature=0.8, ban=newlines, prose=True)
            s = re.sub(r"[^\w ,.+=<>*-]", "", tok.decode(ids).split("\n")[0]); s = re.sub(r"\s+", " ", s).strip(" .,")
            if len(s) > 12 and s not in rules:
                rules.add(s); return s
        return None

    def turn():
        """The worlds take turns to be the parent, in a random order."""
        if not queue:
            queue.extend(rng.sample(list(archive), len(archive)))
        return queue.pop()

    def twist(path, drafts):
        """One new rule: the model puts it in words, then writes a few lines of code for it somewhere in the function where it seems to
        belong. Kept are the fewest of those lines, from the first on, that run and change something. If there are none: another
        world, another rule."""
        while len(drafts) <= a.repairs:
            pa = turn(); base = src_of[pa]; rule = new_rule(title(base)); g = where(rule or "") if rng.random() < 0.75 else rng.choice(["step", "hit", "spawn"]); sp = body_span(base, g)
            if not rule or not sp:
                drafts.append("no rule"); continue
            us = units(base[sp[0]:sp[1]]); k = rng.randint(0, len(us)); at = base.find(us[k - 1], sp[0]) + len(us[k - 1]) if k else sp[0]
            own = split(base); top = next(m.start() for m in SIG.finditer(base) if m.group(1) == g); body = base[top:sp[1] + 2]     # it reads the knobs, init() and this function
            pre = enc(HOW + own["head"] + (own["init"] if g != "init" else "") + body[:at - top] + f"\n  // new rule: {rule}\n  "); n = rng.randint(14, 32)
            new = units(tok.decode(fill(start, pre + [MASK_ID] * n + enc(body[at - top:]), temperature=0.4, ban=comments, least=2)[len(pre):len(pre) + n]))
            new = [u for u in new if u.strip() not in HOW] or [""]                                              # an example copied whole isn't a new rule
            some = [new[:j] for j in range(1, len(new) + 1)] + [[u] for u in new[1:]]; first = None
            for part in some[:8]:
                src = tidy(base[:at] + f"\n  // new rule: {rule}\n" + "\n".join("  " + u.strip() for u in part) + base[at:])
                q = check(src, path, pa)
                if q.get("error", "").endswith("is not defined") and not (first or {}).get("error", "").endswith("is not defined"):
                    first = q; src = repair(src, q); q = check(src, path, pa)
                first = first or q
                if q.get("runs"):
                    break
            drafts.append("" if q.get("runs") else first.get("error", "?") if first else "no code")
            if q.get("runs"):
                name = new_title(titles, NAMED.format(title(base), rule)) or f"{title(base).split(':')[0]} two: {rule}"; titles.append(name)
                return f"// {name}\n" + src[src.find("\n") + 1:], {"parents": [pa], "rule": rule, "added": [g], "kept": f"{len(part)} of {len(new)}"}, True
        return src_of[pa], {"parents": [pa], "error": "no rule that works"}, False

    def check(src, path, pa=None):
        """Does it run? And for a twist on pa: does it change anything?"""
        path.write_text(src); q = node("card.js", path, "--quick", timeout=120)
        if q.get("runs") and pa and node("card.js", "--same", path, out / "carts" / f"{pa}.js", *tape_of.get(pa, []), timeout=120).get("same"):
            return {"runs": False, "error": "the new lines change nothing"}
        return q

    out = Path(a.runs_dir) / a.run_id
    (out / "carts").mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "device": dev, "manual": MANUAL, "started": time.strftime("%FT%T%z")}, indent=1))

    def node(script, *args, timeout=600):
        cmd = ["nice", "node", "--permission", f"--allow-fs-read={CARTS}/*", f"--allow-fs-read={out.resolve()}/*", str(CARTS / script), *map(str, args)]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            return json.loads(next(l for l in r.stdout.splitlines() if l.startswith("{")))
        except Exception as e:
            return {"runs": False, "error": f"no report: {str(e)[:120]}"}

    log = (out / "lineage.jsonl").open("a")
    pool = ThreadPoolExecutor(2)
    archive, src_of, stuck, tried, tape_of = {}, {}, [], {}, {}                          # stuck: runs, but can't be solved

    def settle(row, rep):
        row.update(rep); tape_of[row["id"]] = rep.get("tapes") or []
        if rep.get("solvable") and rep.get("sig"):
            archive[row["id"]] = rep["sig"]
        elif rep.get("runs"):
            stuck.append(row["id"])
        log.write(json.dumps(row) + "\n"); log.flush()

    def grade(path):
        return node("card.js", path)

    seeds = sorted(Path(a.seed_dir).glob("*.js"))
    for s in seeds:
        src_of[s.stem] = s.read_text(); (out / "carts" / f"{s.stem}.js").write_text(src_of[s.stem])
    for s, rep in zip(seeds, pool.map(grade, [out / "carts" / f"{s.stem}.js" for s in seeds])):
        settle({"id": s.stem, "round": 0, "op": "seed", "parents": [], "title": title(src_of[s.stem])}, rep)
    print(f"{len(archive)} of {len(seeds)} seeds can be solved", flush=True)
    if a.after:
        old = Path(a.runs_dir) / a.after
        for d in map(json.loads, (old / "lineage.jsonl").read_text().splitlines()):
            if d["op"] != "seed" and d.get("runs"):
                i = d["id"]; src_of[i] = (old / "carts" / f"{i}.js").read_text(); (out / "carts" / f"{i}.js").write_text(src_of[i])
                log.write(json.dumps({**d, "from": a.after}) + "\n")
                if d.get("solvable") and d.get("sig"):
                    archive[i] = d["sig"]
                else:
                    stuck.append(i)
        print(f"and from {a.after}: {len(archive) - len(seeds)} that can be solved, {len(stuck)} that can't", flush=True)
    titles, rules = [title(src_of[s.stem]) for s in seeds], set(); queue = []
    if a.parents:
        archive.clear()
        for d in map(json.loads, (Path(a.parents) / "cards.jsonl").read_text().splitlines()):
            i = d["world"]; src_of[i] = (Path(a.parents) / f"{i}.js").read_text(); (out / "carts" / f"{i}.js").write_text(src_of[i])
            settle({"id": i, "round": 0, "op": "rule", "parents": i.split("+"), "title": title(src_of[i])}, d)
        print(f"breeding from {len(archive)} crosses instead", flush=True)

    def pick(skip=()):
        ids = [i for i in archive if i not in skip]
        w = [(0.05 + novelty(archive[i], [archive[j] for j in archive if j != i])) * (3 if a.parents and i in made else 1) for i in ids]   # rather build on what it made itself
        return rng.choices(ids, w)[0]

    def make(op):
        pa = pick(); src = src_of[pa]; info = {"parents": [pa]}
        if op == "again" and stuck:
            pa = min(stuck, key=lambda i: (tried.get(i, 0), rng.random())); tried[pa] = tried.get(pa, 0) + 1; src = src_of[pa]; g = rng.choice(["move", "step", "hit", "spawn"]); info = {"parents": [pa], "gene": g}
            sp = body_span(src, g); src = redo(src, [sp], (0.8, 1.3)) if sp else src
        elif op in ("change", "again"):
            g = rng.choice(["head"] + GENES); sp = body_span(src, g); part = src[sp[0]:sp[1]] if sp else ""
            info.update(gene=g)
            if g != "head" and rng.random() < 0.5 and part.count("\n") > 3:
                ln, pos = [], sp[0]
                for l in part.split("\n"):
                    if l.strip():
                        ln.append((pos + len(l) - len(l.lstrip()), pos + len(l)))
                    pos += len(l) + 1
                i = rng.randrange(len(ln)); j = min(len(ln), i + rng.randint(1, 4)); sp = (ln[i][0], ln[j - 1][1]); info["lines"] = j - i
            src = redo(src, [sp]) if sp else src
        elif op == "cross":
            kid = None
            for _ in range(40):                                    # a pair that is new, fits together and runs
                pb = pick((pa,)); na, nb = (title(src_of[i]).split(":")[0] for i in (pa, pb))
                if (pa, pb) not in crossed and (kid := mix(src_of[pa], src_of[pb], f"{na} {nb}: the {na} world with the goal of the {nb} world")):
                    crossed.add((pa, pb)); trial = out / "carts" / "trial.js"; trial.write_text(kid)
                    if node("card.js", trial, "--quick", timeout=120).get("runs"):
                        break
                    kid = None
                pa = pick()
            info["parents"] = [pa, pb]
            if not kid:
                return None, {**info, "error": "no pair left that fits"}
            name = new_title([title(src_of[pa]), title(src_of[pb])], PAIR.format(title(src_of[pa]), title(src_of[pb])))
            src = smooth(f"// {name}\n" + kid[kid.find("\n") + 1:] if name else kid, 0.06)
        else:
            name = new_title(titles, TWIST.format(title(src)) if op == "idea" else "")
            if not name:
                return None, {**info, "error": "no new title"}
            info["title_asked"] = name; titles.append(name)
            if op == "idea":
                src = f"// {name}\n" + src[src.find("\n") + 1:]
            if op == "idea":
                new = rng.sample(["move", "step", "hit", "spawn"], 2) + ["draw"] * (rng.random() < 0.5)
                info["rewrote"] = [g for g in GENES if g in new]
                for g in info["rewrote"]:
                    if sp := body_span(src, g):
                        src = redo(src, [sp], (0.8, 1.3))
            else:
                M = lambda lo, hi: [MASK_ID] * rng.randint(lo, hi)
                pa = min(rng.sample(list(archive), min(3, len(archive))), key=lambda i: len(src_of[i])); info["parents"] = [pa]   # a short example
                ids = enc(f"// {name}\n")
                for _ in range(rng.randint(2, 4)):
                    ids += enc("let") + M(2, 3) + enc(" =") + M(2, 5) + enc(";\n")
                for g, lo, hi in (("init", 60, 100), ("move", 50, 110), ("step", 40, 120), ("hit", 60, 130), ("spawn", 40, 100), ("draw", 90, 160)):
                    ids += enc(f"function {g}() {{\n") + M(lo, hi) + enc("\n}\n")
                src = tok.decode(fill(start + enc("// An example world:\n" + src_of[pa] + "// Another world:\n"), ids))
        return tidy(src), info

    waiting, crossed, made = [], set(), set()
    for r, plan in enumerate(a.rounds.split("/"), 1):
        jobs = [op for op, n in (x.split(":") for x in plan.split(",")) for _ in range(int(n))]
        jobs = [j for k in range(max(jobs.count(o) for o in set(jobs))) for j in dict.fromkeys(jobs) if jobs.count(j) > k]   # take turns
        for c, op in enumerate(jobs):
            cid, drafts, t0, s0, path, ok = f"r{r + a.first}w{c:02d}", [], time.time(), used["steps"], None, False
            while len(drafts) < a.tries and not ok:
                drafts.append([]); path = out / "carts" / f"{cid}.js"
                if op == "twist":
                    src, info, ok = twist(path, drafts[-1])
                    path.write_text(src); continue
                (src, info), q = make(op), {}
                while src is not None and not ok and len(drafts[-1]) <= a.repairs and sum(e.startswith("frozen") for e in drafts[-1]) < 3:
                    if drafts[-1]:
                        src = repair(src, q)
                    q = check(src, path); ok = bool(q.get("runs")); drafts[-1].append("" if ok else q.get("error", "?"))
            row = {"id": cid, "round": r + a.first, "op": op, **info, "title": title(src or ""), "drafts": drafts, "steps": used["steps"] - s0, "secs": round(time.time() - t0, 1)}
            if src is not None:
                src_of[cid] = src; made.add(cid)
            waiting.append((row, pool.submit(grade, path) if ok else None))
            for w in [w for w in waiting if w[1] is None or w[1].done()]:
                waiting.remove(w); settle(w[0], w[1].result() if w[1] else {"runs": False})
            print(f"{cid} {op:7} {row['secs']:5.0f}s {row['steps']:4d} passes, {'runs' if ok else 'broken'} after {[len(d) for d in drafts]} checks · {row['title'][:80]}{' · ' + info['rule'] if info.get('rule') else ''}{' · ' + str(drafts[-1][:-1])[:200] if len(drafts[-1]) > 1 else ''}", flush=True)
        for w in list(waiting):                                    # the next round breeds from what this one made
            waiting.remove(w); settle(w[0], w[1].result() if w[1] else {"runs": False})
        print(f"round {r + a.first} done: {len(archive)} solvable worlds", flush=True)
    log.close()


if __name__ == "__main__":
    main()
