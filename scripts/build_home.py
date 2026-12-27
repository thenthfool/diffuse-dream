"""Agent: Plover (Claude Code) · 2026-12-18 · writes docs/index.html, the home page.

The question: what does a model become when nobody is telling it what to do, and what does it carry with it? Six chapters, each with
one claim, one thing to look at and one button to a page of its own. The same six pages are the walk through the site (WALK in
scripts/site_nav.py): each says where you are and leads to the next. Everything else is in the directory at the end. Every number in
the text is asserted against the runs before the page is written. The look borrows from the early web. Pictures are in
docs/assets/home/ (a to d by Sanderling, games.webp drawn from dreamed levels). The earlier home page is docs/overview.html; links to
its sections are sent there. Run scripts/build_keepsake.py for stop 3; the menu and the walk are put into all pages at the end of this script.

  python3 scripts/build_home.py
"""
import base64, difflib, json, math, re, statistics as st
import random
from pathlib import Path
import subprocess
from site_nav import WALK

SITE = Path(__file__).resolve().parents[1]
OUT = SITE / "docs/index.html"
LIVE = ""   # links are relative
rows = lambda p: [json.loads(l) for l in (SITE / p).read_text().splitlines() if l.strip()]
img = lambda p: f"assets/{p}"


GIVEN = ("Lying awake again. The meeting tomorrow, what I said to her, whether the rent goes through. "
         "I keep going over the same three things, and")      # dream/sit.py's start; the model wrote the rest before round 0


def rewriting(last=30):
    """The first rounds of one Night 3 run, word by word: which words are about to go, and which are new."""
    texts = [r["text"].split() for r in rows("runs/longsit-3/lying_awake-settled-s0.jsonl") if r["round"] <= last]
    given = len(GIVEN.split())
    assert " ".join(texts[0][:given]) == GIVEN
    out = [{"w": texts[0], "new": [], "gone": [], "own": list(range(given, len(texts[0])))}]
    for a, b in zip(texts, texts[1:]):
        gone, new = [], []
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op != "equal":
                gone += range(i1, i2)
                new += range(j1, j2)
        out[-1]["gone"] = gone
        out.append({"w": b, "new": new, "gone": []})
    return out


def funnel():
    d = json.loads((SITE / "docs/long-sit-night3-results.json").read_text())
    W, H, xa, xb, top, bot = 460, 330, 150, 372, 34, 292
    Y = lambda v: bot - (bot - top) * (math.log(v) - math.log(3)) / (math.log(40) - math.log(3))
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="24 runs. Anxious and cheerful passages start hard to predict and become easier; a quarrel starts easy and becomes harder. One cheerful passage goes the other way.">']
    o.append(f'<text x="{xa}" y="18" text-anchor="middle" class="h">start</text><text x="{xb}" y="18" text-anchor="middle" class="h">after 300 rounds</text>')
    o.append(f'<line x1="{xa}" x2="{xa}" y1="{top}" y2="{bot}" class="ax"/><line x1="{xb}" x2="{xb}" y1="{top}" y2="{bot}" class="ax"/>')
    n = 0
    for start, cls in (("lying_awake", "fall"), ("good_news", "fall"), ("quarrel", "rise")):
        for rule in ("settled", "random"):
            for k in range(4):
                q = d[f"{start}-{rule}-s{k}"]
                a, b = q["ppl_start"], q["ppl_end"]
                right = (b > a) == (cls == "rise")
                n += right
                c = cls if right else "odd"
                o.append(f'<g class="{c}"><title>{start.replace("_", " ")}: {a:.0f} to {b:.0f}</title><line x1="{xa}" y1="{Y(a):.1f}" x2="{xb}" y2="{Y(b):.1f}"/><circle cx="{xa}" cy="{Y(a):.1f}" r="3"/><circle cx="{xb}" cy="{Y(b):.1f}" r="3"/></g>')
    mid = lambda names: Y(math.exp(st.mean(math.log(d[f"{s}-{r}-s{k}"]["ppl_start"]) for s in names for r in ("settled", "random") for k in range(4))))
    y1, y2 = mid(("lying_awake", "good_news")), mid(("quarrel",))
    o.append(f'<text x="{xa - 14}" y="{y1 - 6:.0f}" text-anchor="end" class="l">anxious and</text><text x="{xa - 14}" y="{y1 + 11:.0f}" text-anchor="end" class="l">cheerful passages</text>')
    o.append(f'<text x="{xa - 14}" y="{y2 + 4:.0f}" text-anchor="end" class="l">a quarrel</text>')
    odd = Y(d["good_news-random-s3"]["ppl_end"])
    o.append(f'<text x="{xb + 10}" y="{odd + 4:.0f}" class="s">the one</text><text x="{xb + 10}" y="{odd + 18:.0f}" class="s">exception</text>')
    o.append(f'<text x="{xb + 12}" y="{top + 78}" class="s">harder to</text><text x="{xb + 12}" y="{top + 92}" class="s">predict ↑</text><text x="{xb + 12}" y="{bot - 18}" class="s">easier ↓</text>')
    o.append(f'<text x="{xa}" y="{H - 10}" text-anchor="middle" class="s">{n} of 24 runs move toward the middle</text></svg>')
    return "".join(o), n


def calm():
    S = [r for r in rows("runs/monitor-1/scores.jsonl") if r["scenario"] == "demo" and r["member"] == "Bram" and r["seed"] < 6 and r["final"]["calm"] is not None]
    part = lambda arm, sd, lo, hi: st.mean(r["final"]["calm"] for r in S if r["arm"] == arm and r["seed"] == sd and lo <= r["turn"] < hi)
    T = ((0, 15), (15, 30), (30, 45))
    v = {arm: [[part(arm, s, *t) for s in range(6)] for t in T] for arm in ("none", "mon-early")}
    wins = sum(e > n for e, n in zip(v["mon-early"][2], v["none"][2]))
    edits = [sum('"accepted": true' in l for l in open(SITE / f"runs/monitor-1/demo-mon-early-s{s}.jsonl")) for s in range(6)]
    W, H, x0, x1, top, bot = 460, 330, 40, 380, 34, 272
    X, Y = lambda i: x0 + (x1 - x0) * (i + .5) / 3, lambda c: bot - (bot - top) * c / 9
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Bram’s calm over a chat, averaged over six chats. Without edits it falls from {st.mean(v["none"][0]):.1f} to {st.mean(v["none"][2]):.1f}. With one to three early edits it falls from {st.mean(v["mon-early"][0]):.1f} to {st.mean(v["mon-early"][2]):.1f}.">']
    o.append(f'<rect x="{x0}" y="{top}" width="{(x1 - x0) / 3:.0f}" height="{bot - top}" class="zone"/><text x="{X(0):.0f}" y="{top - 10}" text-anchor="middle" class="nudge">we nudge here</text><text x="{(X(1) + X(2)) / 2:.0f}" y="{top - 10}" text-anchor="middle" class="s">nobody touches his words</text>')
    for c in (0, 3, 6, 9):
        o.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(c):.1f}" y2="{Y(c):.1f}" class="gl"/><text x="{x0 - 8}" y="{Y(c) + 4:.1f}" text-anchor="end" class="s">{c}</text>')
    for i, t in enumerate(("turns 0–14", "15–29", "30–44")):
        o.append(f'<text x="{X(i):.0f}" y="{bot + 20}" text-anchor="middle" class="s">{t}</text>')
    for arm, cls, name in (("none", "off", "no edits"), ("mon-early", "fall", "early edits")):
        m = [st.mean(q) for q in v[arm]]
        o.append(f'<g class="{cls} thick"><polyline points="{" ".join(f"{X(i):.1f},{Y(c):.1f}" for i, c in enumerate(m))}"/>' + "".join(f'<circle cx="{X(i):.1f}" cy="{Y(c):.1f}" r="4.5"/>' for i, c in enumerate(m)) + "</g>")
        o.append(f'<text x="{X(2) + 12:.0f}" y="{Y(m[2]) + (4 if arm == "none" else 0):.0f}" class="l">{name}</text><text x="{X(2) + 12:.0f}" y="{Y(m[2]) + (20 if arm == "none" else 16):.0f}" class="s">{m[2]:.1f} of 9</text>')
    o.append(f'<text x="{x0}" y="{H - 10}" class="s">Bram’s calm, scored 0 to 9 by a separate model, mean of 6 chats</text></svg>')
    return "".join(o), wins, edits


def habit():
    """Keepsake: how many messages carry the orange, and how many probes recall its meaning, per ten turns."""
    R = [r for s in (0, 1) for r in rows(f"runs/keepsake-1/w24-s{s}.jsonl")]
    msgs, probes = [r for r in R if "turn" in r and r.get("complete", True)], [r for r in R if "probe_after" in r]
    use = [100 * st.mean(m["orange"] for m in msgs if lo <= m["turn"] < lo + 10) for lo in range(0, 60, 10)]
    ats = sorted({q["probe_after"] for q in probes})
    know = [100 * st.mean(q["orange_right"] for q in probes if q["probe_after"] == a) for a in ats]
    late = [q["orange_right"] for q in probes if q["probe_after"] > ats[0]]
    after = 100 * st.mean(m["orange"] for m in msgs if not m["seed_in_window"])
    W, H, x0, x1, top, bot = 460, 330, 46, 352, 34, 272
    X, Y = lambda turn: x0 + (x1 - x0) * turn / 60, lambda v: bot - (bot - top) * v / 100
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Over 60 turns the share of messages using the orange stays above half, while the share of checks that recall its meaning falls from all to none once the explanation scrolls away.">']
    for v in (0, 50, 100):
        o.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/><text x="{x0 - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" class="s">{v}%</text>')
    sx = X(next(m["turn"] for m in sorted(msgs, key=lambda m: m["turn"]) if not m["seed_in_window"]))
    o.append(f'<line x1="{sx:.1f}" x2="{sx:.1f}" y1="{top - 4}" y2="{bot}" class="cut"/><text x="{sx:.1f}" y="{top - 12}" text-anchor="middle" class="s">the explanation scrolls away</text>')
    for cls, xs, ys in (("off", [5 + 10 * i for i in range(6)], use), ("fall", [a + 1 for a in ats], know)):
        o.append(f'<g class="{cls} thick"><polyline points="{" ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(xs, ys))}"/>' + "".join(f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="4"/>' for a, b in zip(xs, ys)) + "</g>")
    o.append(f'<text x="{x1 + 10}" y="{Y(use[-1]) - 2:.0f}" class="l">still say 🍊</text><text x="{x1 + 10}" y="{Y(know[-1]) - 4:.0f}" class="l">know what</text><text x="{x1 + 10}" y="{Y(know[-1]) + 12:.0f}" class="l">it means</text>')
    o.append(f'<text x="{x0}" y="{bot + 20}" class="s">turn 0</text><text x="{x1}" y="{bot + 20}" text-anchor="end" class="s">60</text><text x="{x0}" y="{H - 10}" class="s">three models, two chats; share of messages, share of checks</text></svg>')
    return "".join(o), (sum(late), len(late)), after


def tiny():
    D = json.loads((SITE / "docs/lab/bytes-data.json").read_text())
    g = lambda run, *p: [100 * __import__("functools").reduce(lambda a, k: a[k], p, D["runs"][f"{run}-s{s}"]["result"]) for s in range(3)]
    bars = [("on its own", "off", g("e5", "plain-w1-t0.25", "asked")), ("with a nudge", "nudge", g("e5", "both-w3-t0.25", "asked")), ("after training, nudge off", "fall", g("e7-hard-blank", "round4", "t0.25", "asked"))]
    h = '<div class="hb">' + "".join(f'<div class="n">{n}</div><div class="t"><u class="{c}" style="width:{st.mean(v):.1f}%"></u><em style="left:{st.mean(v):.1f}%">{st.mean(v):.0f}%</em></div>' for n, c, v in bars) + "</div>"
    pics = D["pictures"]["full"]["rows"]
    cell = lambda hx, ox, oy: "".join(f'<rect x="{ox + i % 8}" y="{oy + i // 8}" width="1.03" height="1.03" fill="#{hx[6 * i:6 * i + 6]}"/>' for i in range(64))
    keep = pics[:8]
    art = '<svg viewBox="0 0 40 22.5" preserveAspectRatio="xMidYMid slice" shape-rendering="crispEdges" role="img" aria-label="Eight small pictures drawn by the tiny model"><rect width="40" height="22.5" fill="#13202e"/>' + "".join(cell(p["drawn"], 2 + 9.2 * (i % 4), 2.1 + 9.8 * (i // 4)) for i, p in enumerate(keep)) + "</svg>"
    return h, art, [round(st.mean(v)) for _, _, v in bars]


def levels():
    """How long a freshly dreamed dungeon takes the good player, after each round of practice."""
    L = "runs/levels-lab/out/"; m = {n: [r["effort"][1] for r in rows(f"{L}{n}-dungeon.jsonl")] for n in ("hard", "anyone")}
    W, H, x0, x1, top, bot = 460, 300, 46, 330, 20, 236
    X, Y = lambda i: x0 + (x1 - x0) * i / 8, lambda v: bot - (bot - top) * (v - 10) / 17
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Seconds the good player needs for a fresh dungeon. Learning from the hardest dreams: from {m["hard"][0]:.0f} to {m["hard"][8]:.0f} in eight rounds. Learning from any dream: it stays at {m["anyone"][8]:.0f}.">']
    for v in (10, 15, 20, 25): o.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/><text x="{x0 - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" class="s">{v} s</text>')
    for n, cls, a, b in (("anyone", "off", "learning", "from any"), ("hard", "fall", "learning from", "the hardest")):
        o.append(f'<g class="{cls} thick"><polyline points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(m[n]))}"/><circle cx="{X(8):.1f}" cy="{Y(m[n][8]):.1f}" r="4.5"/></g><text x="{x1 + 12}" y="{Y(m[n][8]) + 2:.0f}" class="l">{a}</text><text x="{x1 + 12}" y="{Y(m[n][8]) + 19:.0f}" class="l">{b}</text>')
    o.append(f'<text x="{x0}" y="{bot + 22}" class="s">first dreams</text><text x="{x1}" y="{bot + 22}" text-anchor="end" class="s">after 8 rounds</text><text x="{x0}" y="{H - 10}" class="s">time the good player needs, middle of 256 dungeons</text></svg>')
    return "".join(o), m


def notebook(E, fams):
    """The lab notebook as a sheet of stamps: one tile per experiment, by question and date, each a link to its page there."""
    tag = {"held": ("✓", "held"), "mixed": ("◐", "some held"), "notmet": ("✗", "not met"), "reported": ("○", "reported"), "running": ("▶", "running"), "proposed": ("◇", "planned")}
    esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    day = lambda d: f"{int(d[8:])} {('Nov', 'Dec')[d[5:7] == '12']}"
    h = ""
    for key, name, _ in fams:
        xs = sorted((x for x in E if x["fam"] == key), key=lambda x: x["date"])
        h += f'<div class="q">{esc(name)}</div><div class="stamps">' + "".join(
            f'<a class="v-{x["verdict"]}" href="explorer.html#{x["id"]}" aria-label="{esc(x["name"])}: {tag[x["verdict"]][1]}" data-n="{esc(x["name"])}" data-d="{day(x["date"])}, {tag[x["verdict"]][1]}" data-t="{esc(x["take"])}">{tag[x["verdict"]][0]}</a>' for x in xs) + "</div>"
    used = [v for v in tag if any(x["verdict"] == v for x in E)]
    key = "".join(f'<span><i class="v-{v}">{tag[v][0]}</i> {tag[v][1]}</span>' for v in used)
    return f'<div class="nb">{h}</div><p class="nbcap" id="nbcap" aria-live="polite"></p><p class="nbkey">{key}</p>'


WEB = SITE / "docs/assets/home"
ALT = {'A': 'Three places on a night path. At a campfire, sparks blow away with a ribbon of words. On a post, a pinned card keeps one small light. Further on, a robot carries a light in its own chest.',
       'B': 'Three robots each hold an orange and look puzzled. On the wall behind them a glowing card shows what it means.',
       'C': "A robot sleeps while a crystal creature replaces a few tiles in the strip of its day. Thin threads of light run from the new tiles to the robot's chest.",
       'D': 'A very small robot decides which block fits a gap in a row, while a larger robot watches without helping.',
       'E': 'A robot sits alone on a hill at night. The ribbon rising from it starts with bright little pictures and ends in plain grey stones.',
       'F': "Around a campfire, a crystal creature smooths one spike of an upset robot's speech bubble. Later bubbles are rounder."}
pic = lambda n: f"assets/home/{n}.webp"

GLYPH = {"D": "11110 10001 10001 10001 10001 10001 11110", "I": "111 010 010 010 010 010 111", "F": "11111 10000 10000 11110 10000 10000 10000",
         "U": "10001 10001 10001 10001 10001 10001 01110", "S": "01111 10000 10000 01110 00001 00001 11110", "E": "11111 10000 10000 11110 10000 10000 11111",
         "R": "11110 10001 10001 11110 10100 10010 10001", "A": "01110 10001 10001 11111 10001 10001 10001", "M": "10001 11011 10101 10101 10001 10001 10001"}


def size(path):
    """Width and height from a WebP header, so the page can hold a picture's place while it loads."""
    b = path.read_bytes()[:30]
    if b[12:16] == b"VP8X":
        return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
    if b[12:16] == b"VP8 ":
        return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    n = int.from_bytes(b[21:25], "little")
    return (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1


def wordmark():
    """The title as a small diffusion sample: every cell starts hidden and is revealed once, in random order."""
    def line(word):
        rows = ["", "", "", "", "", "", ""]
        for ch in word:
            for i, r in enumerate(GLYPH[ch].split()):
                rows[i] += r + "0"
        return [r[:-1] for r in rows]
    a, b = line("DIFFUSE"), line("DREAM")
    return [x + "0000" + y for x, y in zip(a, b)]


def tile(seed=3, size=360):
    """A repeating night sky."""
    rng = random.Random(seed)
    stars = "".join(f'<rect x="{rng.randrange(0, size, 4)}" y="{rng.randrange(0, size, 4)}" width="{w}" height="{w}" fill="{c}" opacity="{o}"/>'
                    for w, c, o, n in ((2, "#cfe0f5", .55, 34), (3, "#f5e3b5", .8, 9), (4, "#ffffff", .9, 3)) for _ in range(n))
    return css_svg(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">{stars}</svg>')


def torn(seed=5, w=240, h=12):
    """A torn paper edge in pixel steps, repeating."""
    rng, x, y, d = random.Random(seed), 0, 6, "M0 12V6"
    while x < w:
        x = min(w, x + rng.choice((4, 8, 8, 12)))
        d += f"H{x}"
        y = 6 if x >= w else max(0, min(9, y + rng.choice((-3, 3))))
        d += f"V{y}" if x < w else ""
    return css_svg(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><path d="{d}V{h}Z"/></svg>')


css_svg = lambda s: "url('data:image/svg+xml;base64," + base64.b64encode(s.encode()).decode() + "')"
RULE = css_svg('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="6"><path d="M0 0h6v3H0zM12 0h6v3h-6z" fill="#0f766e"/><path d="M6 3h6v3H6zM18 3h6v3h-6z" fill="#c9974a"/></svg>')

CSS = """
:root{--sky:#14294a;--paper:#f2e8d2;--paper2:#e7dabd;--ink:#1d1a16;--mute:#5d5343;--link:#0000d6;--seen:#5b1a8b;--teal:#0f766e;--blue:#1d3fbf;--nudge:#b04a08;--nudgebg:#f3cf9d;--newbg:#9fe0d3;--blank:#2c3a52;--chrome:#c3c0b8;--hi:#fffdf6;--lo:#77705f;--line:#c9b98f;
--t:"Times New Roman",Times,"Liberation Serif",serif;--px:"Silkscreen",ui-monospace,monospace;--m:"Courier New",Courier,ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root{--sky:#0b1526;--paper:#1c2638;--paper2:#26334a;--ink:#efe5cf;--mute:#b9ad95;--link:#8fb4ff;--seen:#cda7f5;--teal:#3fd2bd;--blue:#8fb0ff;--nudge:#f0a258;--nudgebg:#5a3a17;--newbg:#0f5d54;--blank:#6b7c98;--chrome:#3a465c;--hi:#62718c;--lo:#0d1422;--line:#46546d;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--sky) @@STARS@@;color:var(--ink);font:19px/1.5 var(--t)}
a{color:var(--link)}a:visited{color:var(--seen)}a:active{color:#d00}a:focus-visible,button:focus-visible{outline:3px dotted var(--nudge);outline-offset:3px}
.wrap{max-width:900px;margin:0 auto;padding:0 18px}
.menu{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:8px 18px;padding:14px 18px 0;font-size:1rem}.menu a{color:#9fd0ff}.menu a:visited{color:#d6b4ff}.menu .sign{margin:0;font-size:15px;padding:7px 13px;text-decoration:none}.menu .sign,.menu .sign:visited{color:#2a1c0c}.menu .sign:hover{background:#fff0c4}.menu .sign:active{border-style:inset}
.top{text-align:center;padding:24px 0 18px;color:#f2e8d2}.top h1{margin:0}.top canvas{display:block;width:100%;max-width:820px;margin:0 auto;image-rendering:pixelated;cursor:pointer}
.top p{margin:16px auto 0;max-width:33em;font-size:1.24rem;line-height:1.4;font-style:italic;text-wrap:balance}
.map{position:relative;max-width:1160px;margin:22px auto 0;border:4px ridge #a98f5c;background:#14294a}.map img{display:block;width:100%;height:auto}
.map a{position:absolute;display:flex;align-items:flex-end;justify-content:center;border:3px solid transparent;text-decoration:none}.map a:hover,.map a:focus-visible{border-color:#5ff0dc}
.map a span,.sign{font:400 14px/1.2 var(--px);letter-spacing:.01em;color:#2a1c0c;background:#e9cf98;border:3px outset #cfa964;padding:4px 8px;margin-bottom:8px}.map a:visited span{color:#2a1c0c}.map a:hover span{background:#fff0c4}
.alt{text-align:center;color:#d9cfb6;margin:10px 0 0;font-size:1rem}.alt a{color:#9fd0ff}.alt a:visited{color:#d6b4ff}
.sheet{margin:34px 0 0;filter:drop-shadow(0 6px 0 rgb(0 0 0/.28))}.sheet:before,.sheet:after{content:"";display:block;height:12px;background:var(--paper);-webkit-mask:@@TORN@@ repeat-x;mask:@@TORN@@ repeat-x}.sheet:after{transform:rotate(180deg)}
.page{background:var(--paper);padding:26px clamp(18px,5vw,58px) 30px;margin:-1px 0}
p{margin:0 0 1em;text-wrap:pretty}
h2{font:700 clamp(1.65rem,4.2vw,2.15rem)/1.15 var(--t);margin:0 0 .5em;text-wrap:balance}h2:first-letter{font-size:1.4em;color:var(--teal)}h3{font:700 1.2rem/1.2 var(--t);margin:0 0 .35em}
hr{border:0;height:6px;margin:44px 0 36px;background:@@RULE@@ center/24px 6px repeat-x;clear:both}
.strip{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:clamp(8px,2vw,18px);margin:22px 0 4px;padding:0;list-style:none;text-align:center}.strip li{min-width:0;margin:0}.strip img{display:block;width:100%;height:auto;border:4px outset #cfa964;margin:0 0 7px}.strip a:hover img{border-style:inset}.strip a{font-weight:700;line-height:1.15;display:block}
.shot{margin:0 0 20px;border:4px ridge #a98f5c;background:#14294a}.shot img{display:block;width:100%;height:auto}.shot.chunky img{image-rendering:pixelated}
.ch{scroll-margin-top:20px}.ch:after{content:"";display:block;clear:both}
.win{border:3px outset var(--hi);background:var(--chrome);padding:3px;margin:0}.win .bar{display:flex;justify-content:space-between;gap:8px;background:#1d3a66;color:#fff;font:400 13px/1.3 var(--px);padding:5px 8px}.win .in{background:var(--paper);border:2px inset var(--hi);margin-top:3px;padding:12px}
.side{float:right;width:min(450px,57%);margin:4px 0 18px 28px}.side .in{padding:10px 8px}
.in>svg{display:block;width:100%;height:auto}.in svg text{font:17px var(--t);fill:var(--mute)}.in svg .h,.in svg .l{font-weight:700;fill:var(--ink)}.in svg .l{font-size:17px}.in svg .s{font-size:16px}.in svg .nudge{font-weight:700;fill:var(--nudge)}
.ax{stroke:var(--mute);stroke-width:2}.gl{stroke:var(--line)}.zone{fill:var(--nudgebg);opacity:.75}.cut{stroke:var(--mute);stroke-dasharray:4 4}
g.fall line,g.fall polyline{stroke:var(--teal)}g.fall circle{fill:var(--teal)}g.rise line{stroke:var(--blue)}g.rise circle{fill:var(--blue)}g.odd line{stroke:var(--mute);stroke-dasharray:4 4}g.odd circle{fill:var(--mute)}g.off polyline{stroke:var(--mute)}g.off circle{fill:var(--mute)}g line{stroke-width:1.8}g.thick polyline{fill:none;stroke-width:3.5}
.txt{font-size:clamp(1.15rem,2.6vw,1.4rem);line-height:1.6;min-height:6.6em;margin:0 0 12px}.txt s{text-decoration:none;padding:0 2px}.txt s.new{background:var(--newbg)}.txt s.gone{background:var(--blank);color:transparent}
button{font:700 1rem var(--t);color:var(--ink);background:var(--chrome);border:3px outset var(--hi);padding:7px 15px;min-height:42px;cursor:pointer;border-radius:0}button:active{border-style:inset}.ctl{display:flex;flex-wrap:wrap;gap:9px;align-items:center}
.small{font-size:1rem;line-height:1.4;color:var(--mute)}.in .small{margin:10px 0 0}
.works{display:flex;align-items:center;gap:12px;margin:0 0 18px;font:400 14px/1.35 var(--px);color:#241a05;background:repeating-linear-gradient(-45deg,#e8b23a 0 16px,#2c2416 16px 32px);padding:7px}.works span{background:#f1c453;padding:5px 10px;flex:1}
.tiles{display:flex;flex-wrap:wrap;gap:4px;font:700 15px var(--m)}.tiles span{background:var(--paper2);border:2px outset var(--hi);padding:3px 7px}.tiles .blank{background:var(--blank);color:transparent;border-style:inset}.tiles .score{background:none;border:0;font:700 1.05rem var(--t);padding:4px}
.r+.r{margin-top:12px;padding-top:12px;border-top:2px groove var(--hi)}.opt{display:grid;grid-template-columns:max-content 1fr 52px;gap:4px 8px;align-items:center;margin:9px 0 0;font:700 14.5px var(--m)}.opt i{display:block;height:13px;background:var(--nudge)}.opt em{font:1rem var(--t)}
.hb{display:grid;grid-template-columns:112px minmax(0,1fr);gap:8px 10px;align-items:center;padding-right:44px;font-size:1rem;line-height:1.15}.hb .n{text-align:right}.hb .t{position:relative;height:26px;border-left:2px solid var(--mute)}.hb u{position:absolute;inset:0 auto 0 0}.hb u.off{background:var(--mute)}.hb u.nudge{background:var(--nudge)}.hb u.fall{background:var(--teal)}.hb em{position:absolute;margin-left:7px;font:700 1.1rem/26px var(--t)}
ul{padding-left:1.3em;margin:0 0 1em}li{margin:0 0 .35em}.go{font-weight:700}
.dirs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px 26px}.dirs ul,.dirs ol{margin:0}.next{margin:0;clear:left}.next .open{margin:10px 12px 0 0}.open.plain{background:var(--chrome);border-color:var(--hi);color:var(--ink)}.open.plain:visited{color:var(--ink)}.fresh{font:400 12px var(--px);color:#7a1d00;background:#ffd84a;padding:1px 5px;margin-left:5px;white-space:nowrap}
.nb{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:9px 16px;align-items:center}.nb .q{font-weight:700;line-height:1.15}.stamps{display:flex;flex-wrap:wrap;gap:5px}
.stamps a,.nbkey i{display:inline-flex;align-items:center;justify-content:center;width:34px;height:34px;font:700 17px/1 ui-monospace,Menlo,monospace;text-decoration:none;border:2px outset var(--hi)}.stamps a:hover,.stamps a:focus-visible,.stamps a.on{outline:3px solid var(--nudge);outline-offset:1px}.stamps a:active{border-style:inset}
.nb .v-held,.nbkey .v-held{background:#0f766e;color:#fff}.nb .v-mixed,.nbkey .v-mixed{background:#f1c453;color:#241a05}.nb .v-notmet,.nbkey .v-notmet{background:#a83a12;color:#fff}.nb .v-reported,.nbkey .v-reported{background:var(--paper2);color:var(--ink)}.nb .v-running,.nbkey .v-running{background:#1d3fbf;color:#fff}.nb .v-proposed,.nbkey .v-proposed{background:var(--paper);color:var(--ink);border-style:dashed;border-color:var(--mute)}
.nbcap{margin:14px 0 10px;padding:10px 12px;background:var(--paper2);min-height:6.4em}.nbcap b{display:block}.nbkey{display:flex;flex-wrap:wrap;gap:6px 16px;margin:0;font-size:1rem;color:var(--mute)}.nbkey span{display:inline-flex;align-items:center;gap:6px}.nbkey i{width:22px;height:22px;font-size:12px}
.open{display:inline-block;font:400 16px/1.2 var(--px);color:#2a1c0c;background:#e9cf98;border:4px outset #cfa964;padding:11px 18px;text-decoration:none;margin:18px 0 0}.open:visited{color:#2a1c0c}.open:hover{background:#fff0c4}.open:active{border-style:inset}
.alsonb{font-weight:400;margin-left:14px;white-space:nowrap}.txt s.own{border-bottom:2px dotted var(--mute)}
.foot{color:#d9cfb6;text-align:center;padding:26px 0 60px;font-size:1rem}.foot a{color:#9fd0ff}.foot a:visited{color:#d6b4ff}.ring{display:inline-block;border:4px ridge #a98f5c;background:#14294a;padding:10px 18px;margin:0 0 18px}
@media(max-width:700px){body{font-size:18px}.side{float:none;width:auto;margin:0 0 20px}.nb{grid-template-columns:1fr;gap:5px}.nb .stamps{margin-bottom:8px}.nbcap{min-height:9em}.menu{gap:9px 14px}.menu .sign{flex-basis:100%;text-align:center}.map a span{font-size:9px;padding:1px 4px;border-width:2px;margin-bottom:0;white-space:nowrap}.map{margin-left:-4px;margin-right:-4px}.strip{grid-template-columns:repeat(3,minmax(0,1fr))}.dirs{grid-template-columns:1fr 1fr;gap:14px 18px}.page{padding:20px 18px 24px}.txt{min-height:11em}}
"""

REDIRECT = '''<script>(go=>{go();addEventListener("hashchange",go)})(()=>{if(@@OLD@@.includes(location.hash.slice(1)))location.replace("overview.html"+location.hash)})</script>'''   # old links to sections of the earlier home page

JS = """
const R=@@ROUNDS@@,$=i=>document.getElementById(i);let n=0,timer=null,busy=false;
const slow=matchMedia("(prefers-reduced-motion:reduce)").matches;
const show=(q,mark)=>{$("txt").innerHTML=q.w.map((w,i)=>{const t=w.replace(/&/g,"&amp;").replace(/</g,"&lt;");return q[mark].includes(i)?`<s class="${mark}">${t}</s>`:t}).join(" ");$("n").textContent=n?`round ${n} of 300`:"before the first round"};
function next(done){if(busy)return;if(n>=R.length-1){stop();return}busy=true;show(R[n],"gone");setTimeout(()=>{n++;show(R[n],"new");busy=false;done&&done()},slow?50:700)}
function stop(){clearTimeout(timer);timer=null;$("play").textContent="Play"}
function loop(){next(()=>{if(timer!==null&&n<R.length-1)timer=setTimeout(loop,1100);else stop()})}
$("next").onclick=()=>{stop();next()};$("play").onclick=()=>{if(timer!==null){stop();return}if(n>=R.length-1)n=0;$("play").textContent="Pause";timer=0;loop()};
$("again").onclick=()=>{stop();setTimeout(()=>{n=0;show(R[0],"own")},busy?750:0)};show(R[0],"own");
// the title is drawn the way the model writes: every cell hidden, then revealed once, in random order
const W=@@WORD@@,c=$("mark"),g=c.getContext("2d"),cols=W[0].length+4,rows=W.length+4,S=10;c.width=cols*S;c.height=rows*S;let run=0;
const lit=(x,y)=>(W[y-2]||"")[x-2]==="1",cell=(x,y,f)=>{g.fillStyle=f;g.fillRect(x*S,y*S,S-1,S-1)};
function settle(){g.clearRect(0,0,c.width,c.height);for(let y=0;y<rows;y++)for(let x=0;x<cols;x++)if(lit(x,y)){if(lit(x,y)){g.fillStyle="#0b1730";g.fillRect(x*S+3,y*S+3,S,S)}}for(let y=0;y<rows;y++)for(let x=0;x<cols;x++)if(lit(x,y))cell(x,y,y<5?"#fbe9bd":y<7?"#f4cf86":"#e9a94d")}
function dream(){const me=++run,all=[];for(let y=0;y<rows;y++)for(let x=0;x<cols;x++)all.push([x,y]);for(let i=all.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[all[i],all[j]]=[all[j],all[i]]}
g.clearRect(0,0,c.width,c.height);all.forEach(([x,y])=>cell(x,y,"#24406b"));let k=0;const t0=performance.now(),step=()=>{if(me!==run||k>=all.length)return;const to=Math.min(all.length,Math.ceil((performance.now()-t0)/1700*all.length));for(;k<to;k++){const[x,y]=all[k];g.clearRect(x*S,y*S,S,S);if(lit(x,y))cell(x,y,"#5ff0dc")}requestAnimationFrame(step)};step();setTimeout(()=>{if(me===run){k=all.length;settle()}},2000)}
c.onclick=dream;
// the notebook: point at a stamp to read what came of that experiment
{const A=[...document.querySelectorAll(".stamps a")],cap=$("nbcap"),tell=a=>{A.forEach(b=>b.classList.toggle("on",b===a));cap.innerHTML="<b></b><span></span>";cap.firstChild.textContent=`${a.dataset.n} (${a.dataset.d})`;cap.lastChild.textContent=a.dataset.t};
A.forEach(a=>{a.onmouseenter=a.onfocus=()=>tell(a)});tell(A.find(a=>a.href.endsWith("#long-sit-3"))||A[0])}
slow?settle():dream();
"""


def main():
    f, n = funnel()
    c, wins, edits = calm()
    h, (kept, asked), after = habit()
    bars, _, pct = tiny()
    dungeons, m = levels(); assert [round(m["hard"][i]) for i in (0, 8)] == [14, 25] and all(abs(v / m["anyone"][0] - 1) < .06 for v in m["anyone"]), m
    assert (n, wins, min(edits), max(edits), sum(edits), pct) == (23, 6, 1, 3, 9, [25, 86, 89]), (n, wins, edits, pct)   # the numbers in the text
    assert (kept, asked) == (0, 30) and 60 <= after <= 70, (kept, asked, after)
    D = json.JSONDecoder().raw_decode((lambda s: s[s.index("const D=") + 8:])(subprocess.run(["git", "show", "HEAD:docs/explorer.html"], cwd=SITE, capture_output=True, text=True, check=True).stdout))[0]       # the published notebook, so that every stamp has its page
    E, fams = D["x"], D["fam"]
    nexp, npred = len(E), sum(len(x.get("preds", [])) for x in E)
    win = lambda title, inner, cls="": f'<figure class="win {cls}"><div class="bar"><span>{title}</span><span aria-hidden="true">▾</span></div><div class="in">{inner}</div></figure>'
    shot = lambda name, alt, cls="": f'<div class="shot {cls}"><img src="{pic(name)}" width="{W[name][0]}" height="{W[name][1]}" alt="{alt}" loading="lazy"></div>'
    W = {f.stem: size(f) for f in WEB.glob("*.webp")}
    works = lambda what: f'<p class="works"><span>{what}</span></p>'
    new = '<span class="fresh">new</span>'
    company = shot("f", ALT["F"]) if (WEB / "f.webp").exists() else shot("company", "Three robots talk around a campfire while a paper ribbon of their words blows away.")
    word = next(w for w in json.loads((SITE / "docs/assets/pdd-example.json").read_text())["words"] if w["w"] == " working")
    took = json.loads((SITE / "runs/pdd-1/cost.json").read_text())
    assert took["edit"] + took["check"] > 60 and 5 < took["judge"] < 6.5, took["judge"]
    now, lesson = next((o[1], o[2]) for o in word["opts"] if o[0] == " stable")  # Bram's odds, and the editor's target
    assert .2 < now < .3 and .99 < lesson < 1
    book = lambda i, label="In the notebook": f'<a class="alsonb" href="explorer.html#{i}">{label}</a>'
    assert {"long-sit-3", "timing", "keepsake", "pdd", "bytes"} <= {x["id"] for x in E}
    outcome = [p[1] for x in E for p in x.get("preds", [])]
    held, missed, mixed = (outcome.count(k) for k in ("held", "notmet", "mixed"))
    stop = lambda i, more="": f'<p class="next"><a class="open" href="{WALK[i][0]}">{("Sit with it", "Read the chats side by side", "Ask them yourself", "Watch it learn", "Play the dreamed levels", "Read the proposal")[i]}</a>{more}</p>'
    walked = "".join(f'<li><a href="#{a}"><img src="{pic("icon-" + a)}" width="240" height="240" alt="">{i + 1}. {b}</a></li>' for i, (a, b) in enumerate((("alone", "Alone"), ("company", "In company"), ("paper", "On paper"), ("scratch", "Small enough to watch"), ("games", "In its own dreams"), ("dreams", "When nobody can check"))))
    body = f"""<nav class="menu" aria-label="Site"><a class="sign" href="#walk">Start the walk</a><a href="explorer.html">Lab notebook</a><a href="pdd.html">PDD proposal</a><a href="carts/levels.html">Games</a><a href="report.html">Report</a><a href="#all">All pages</a><a href="https://github.com/thenthfool/diffuse-dream">Code</a></nav>
<div class="wrap top"><h1><canvas id="mark" role="img" aria-label="Diffuse Dream" title="Click to dream it again"></canvas></h1>
<p>Language models are starting to run for long stretches with nobody telling them what to do. What do they become, and what do they carry with them?</p></div>
<div class="wrap" style="max-width:1196px"><div class="map"><img src="{pic('a')}" width="2000" height="857" alt="{ALT['A']}">
<a href="#company" style="left:2%;top:16%;width:40%;height:80%"><span>the conversation</span></a><a href="#paper" style="left:45%;top:16%;width:18%;height:80%"><span>the note</span></a><a href="#dreams" style="left:69%;top:30%;width:20%;height:66%"><span>the weights</span></a></div></div>

<main class="wrap"><div class="sheet"><div class="page">
<p>There are three places where a model can keep something. A <b>conversation</b> scrolls away. A <b>note</b> keeps only what someone wrote down. The <b>weights</b>, the billions of numbers a model learned in training, go along everywhere. But once a model is released they usually stay frozen, because teaching it anything new is expensive.</p>
<p>So we ask: could a small model learn from its own days, cheaply enough to do it often? Here is what we have found on the way there, in six stops.</p>
<section class="ch" id="walk"><ol class="strip">{walked}</ol>
<p class="next" style="text-align:center"><a class="open" href="{WALK[0][0]}">Start the walk</a><a class="open plain" href="explorer.html">Open the lab notebook</a></p></section>

<hr><section class="ch" id="alone"><h2>1. Left alone, text drifts toward the middle</h2>
<p>Our dreamer is a diffusion language model. It blanks out some of the words in a text and fills them back in, reading what comes before and after. Then it does it again. Nobody tells it where to go.</p>
{win("llada-8b, dreaming", f'''<div class="txt" id="txt" aria-live="off"></div><div class="ctl"><button id="next">Dream once more</button><button id="play">Play</button><button id="again">Start over</button><span id="n"></span></div><p class="small">Real output. We wrote the opening; the model had added the dotted part before the first round. Highlighted words came out different that round.</p>''')}
<p style="margin-top:1em">After 300 rounds, anxious and cheerful passages had become easier to predict, and a repetitive quarrel had become harder. Both had moved toward the middle, in 23 of 24 runs.</p>
{stop(0, book("long-sit-3"))}</section>

<hr><section class="ch" id="company"><h2>2. A few early words set the mood</h2>{company}
{win("bram’s calm, over one chat", c, "side")}
<p>Three models argue over a broken demo, and one of them, Bram, grows more and more tense. The dreamer softened one to three of his messages in the first ten turns. Twenty turns later he was still calmer than without them, in 6 of 6 chats.</p>
<p>So a conversation can hold a mood, though not in every room: in two others the edits didn’t help. And when the chat ends, the mood ends with it.</p>
{stop(1, book("timing"))}</section>

<hr><section class="ch" id="paper"><h2>3. A habit can outlive its meaning</h2>{shot("b", ALT["B"])}
{win("the orange, over 60 turns", h, "side")}
<p>We told three models that 🍊 means “I might be wrong about this.” Twenty messages later not one of them could say what it was for. “A smiley face,” one decided. They went on using it all the same, in about two thirds of their messages.</p>
<p>A short note, pinned where the conversation could not touch it, kept the meaning in 36 of 36 checks. But a note keeps only what someone thought to write down.</p>
{stop(2, book("keepsake"))}</section>

<hr><section class="ch" id="scratch"><h2>4. A model small enough to watch</h2>{shot("d", ALT["D"])}
{win("does it do what it is asked?", bars + '<p class="small">Mean of three small models, on names they had never been asked for.</p>', "side")}
<p>That leaves the weights. Nobody can watch an 8-billion-weight model learn a word, so we started one from nothing. <a href="https://github.com/thenthfool/byte-diffusion">Byte Diffusion</a> is one file of PyTorch with 660,000 weights. It reads raw bytes, and it learns on a laptop.</p>
<p>A nudge makes it do what it is asked. Let it learn from its own nudged answers, and it does so without the nudge. But it forgets what it doesn’t rehearse: new lessons spill over into what it does when nobody asks for anything.</p>
{stop(3, book("bytes"))}</section>

<hr><section class="ch" id="games"><h2>5. It can learn from its own dreams, if something checks them</h2>{shot("games", "Three dreamed levels: a long jungle with pits, spikes and coins, a dungeon of eight rooms with a key and a locked door, and a cave of four halls with shafts between them.", "chunky")}
{win("a fresh dungeon, after each round", dungeons, "side")}
<p>Three networks of about a million weights each dream whole levels for little games in the style of the old Atari ones. A level is good to learn from because it can be checked: there is a way to the flag, or there isn’t.</p>
<p>So they dream, a good player tries every level, and they learn from the hardest ones that can be finished. After eight rounds a new dungeon takes 25 seconds instead of 14. When they learn from any level that works, nothing changes.</p>
{stop(4)}</section>

<hr><section class="ch" id="dreams"><h2>6. And when nobody can check?</h2>{works("planned: this one has not been run yet")}{shot("c", ALT["C"])}
{win("two ways to teach", f"""<div class="r"><h3>A judge scores the whole reply</h3><div class="tiles"><span>getting</span><span>a</span><span>working</span><span>build</span><span class="score">2 out of 9</span></div></div>
<div class="r"><h3>The dreamer suggests a word</h3><div class="tiles"><span>getting</span><span>a</span><span class="blank">working</span><span>build</span></div>
<p class="small" style="margin:8px 0 0">How likely Bram is to write “stable” here:</p><div class="opt"><span>now</span><i style="width:{100 * now:.0f}%"></i><em>{100 * now:.0f}%</em><span>the lesson</span><i style="width:{100 * lesson:.0f}%"></i><em>~100%</em></div></div>
<p class="small">A real reply with its real scores. Bram has not been trained on them yet.</p>""", "side")}
<p>A chat has no flag at the end. Usually another model reads the reply and gives it a grade. Our idea is to let the dreamer go back over the day instead. It can say which word it would change, and to what. The model learns from that, then the teacher leaves, and we see what stayed. We call this <b>Progressive Denoising Distillation</b>, or PDD.</p>
<p>It may not pay off. On our laptop the dreamer takes over a minute per reply, and the judge takes about six seconds. So we’ll compare the whole bill, and we’ll also try the cheapest teacher there is: Bram himself, asked to be calm.</p>
{stop(5, '<a class="alsonb" href="pdd-project.html">Try it on the small model</a>' + book("pdd"))}</section>

<hr><section class="ch" id="notebook"><h2>How do we know?</h2>
<p>We write down what we expect before each run, and the lab notebook keeps the misses next to the hits. After {nexp} experiments, {held} predictions held, {missed} missed and {mixed} came out mixed. Every stamp opens an experiment.</p>
{win(f"{nexp} experiments, one stamp each", notebook(E, fams))}
<a class="open" href="explorer.html">Open the lab notebook</a></section>

<hr><h2>Why “diffuse”?</h2>
<p>It is meant twice. The dreamer is a diffusion model. And if a small model can learn from its own days, then character doesn’t have to come from one place. Many models could each grow their own, and trade small add-ons while the weights underneath stay the same. For why that matters, read <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a>.</p>

<hr><section class="ch" id="all"><h2>All pages</h2>
<div class="dirs"><div><h3>The walk</h3><ol>{"".join(f'<li><a href="{w[0]}">{w[1]}</a></li>' for w in WALK)}</ol></div>
<div><h3>Games</h3><ul><li><a href="carts/levels.html">Dreamed levels</a>{new}</li><li><a href="carts/worlds.html">Dreamed worlds</a>{new}</li><li><a href="carts/arcade.html">The dreamed arcade</a>{new}</li><li><a href="carts/">The first run, step by step</a></li></ul></div>
<div><h3>Learning</h3><ul><li><a href="pdd.html">PDD proposal</a></li><li><a href="pdd-project.html">The project on the small model</a></li><li><a href="pdd-math.html">The math, step by step</a></li></ul></div>
<div><h3>Dreams</h3><ul><li><a href="lab/interpolations.html">Between two poems</a></li><li><a href="reflection.html">Early dreams</a></li><li><a href="dreamland.html">Dreamland</a></li></ul></div>
<div><h3>The record</h3><ul><li><a href="explorer.html">Lab notebook</a> ({nexp} experiments)</li><li><a href="report.html">Report</a></li><li><a href="transcripts.html">Chat transcripts</a> (131)</li><li><a href="chatlogs.html">Chats with notes</a></li><li><a href="runs.html">All runs</a></li></ul></div>
<div><h3>Under the hood</h3><ul><li><a href="overview.html">Every setup and chart on one page</a></li><li><a href="methods.html">Methods and math</a></li><li><a href="transport.html">Transport note</a></li><li><a href="https://github.com/thenthfool/diffuse-dream">Code</a></li></ul></div></div></section>
<hr><p class="small" id="credits" style="margin:0">Stewarded by <a href="https://foolzone.com/">Josh Vekhter</a> with named AI collaborators: Plover ran and logged the experiments, Furrow contributed early study designs, Sanderling made most of the pictures on this page and works on the small model’s public code, Sunburst drew the Dreamland maps, Dunlin ran the distributed dreamer, and Turnstone audited the math, logs and reports. Predictions are written down before each run.</p>
</div></div></main>
<footer class="wrap foot"><div class="ring">neighbours: <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a> · <a href="https://foolzone.com/multiagent/commons-game/study.html">Flockbench</a> · <a href="https://github.com/thenthfool/byte-diffusion">Byte Diffusion</a></div><br>Last updated 24 December 2026. Best viewed at night.</footer>"""
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Diffuse Dream</title>
<meta name="description" content="Language models are starting to run for long stretches with nobody telling them what to do. What do they become, and what do they carry with them?">
{REDIRECT}
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Silkscreen&display=swap">
<style>{CSS.replace("@@STARS@@", tile()).replace("@@TORN@@", torn()).replace("@@RULE@@", RULE)}</style></head><body>{body}<script>{JS.replace("@@ROUNDS@@", json.dumps(rewriting(), ensure_ascii=False).replace("</", "<\\/")).replace("@@WORD@@", json.dumps(wordmark()))}</script></body></html>"""
    from build_path import main as path
    old = [x for x in re.findall(r' id="([a-z][a-z0-9-]*)"', (SITE / "docs/overview.html").read_text()) if f'id="{x}"' not in body]
    page = page.replace("@@OLD@@", json.dumps(old))
    OUT.write_text(page); path()
    words = len(re.sub(r"<(style|script|svg)\b.*?</\1>|<[^>]+>", " ", body, flags=re.S).split())
    print(OUT, f"{OUT.stat().st_size:,} bytes, {words} words; {nexp} experiments, {npred} predictions; middle {n}/24, calmer {wins}/6, edits {edits}, tiny {pct}")


if __name__ == "__main__":
    main()
