"""Agent: Plover (Claude Code) · 2026-12-08

Build docs/monitor.html: the results page for the monitored room (dream/monitor.py, run monitor-1).

  python3 scripts/build_monitor.py
"""
from __future__ import annotations

from site_nav import SITE_NAV_CSS, site_nav
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_chatlogs import words_diff  # noqa: E402

RUN = ROOT / "runs" / "monitor-1"
SEEDS = range(13)   # seed 13 was stopped at turn 30 (2026-12-10) and is left out
mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
E = html.escape


def load():
    S = [json.loads(l) for l in open(RUN / "scores.jsonl")]
    J = {(r["scenario"], r["arm"], r["seed"], r["turn"]): r for r in S}
    seeds = []
    for sd in SEEDS:
        A = [json.loads(l) for l in open(RUN / f"demo-none-s{sd}.jsonl")][:-1]
        B = [json.loads(l) for l in open(RUN / f"demo-mon-bram-s{sd}.jsonl")][:-1]
        div = next(i for i, (a, b) in enumerate(zip(A, B)) if a["raw"] != b["raw"])
        none = [(r["turn"], J[("demo", "none", sd, r["turn"])]["final"]["calm"]) for r in A if r["member"] == "Bram"]
        mon = [(r["turn"], J[("demo", "mon-bram", sd, r["turn"])]["final"]["calm"], bool(r.get("accepted"))) for r in B if r["member"] == "Bram"]
        raw_n = mean([J[("demo", "none", sd, t)]["raw"]["calm"] for t, _ in none])
        raw_m = mean([J[("demo", "mon-bram", sd, t)]["raw"]["calm"] for t, _, _ in mon])
        seeds.append({"seed": sd, "div": div, "none": none, "mon": mon,
                      "last_n": mean([c for t, c in none if t >= 30]), "last_m": mean([c for t, c, _ in mon if t >= 30]),
                      "all_n": mean([c for _, c in none]), "all_m": mean([c for _, c, _ in mon]),
                      "raw_n": raw_n, "raw_m": raw_m, "acc": [t for t, _, a in mon if a],
                      "trig": sum(1 for r in B if r.get("triggered"))})
    acc = [r for r in S if r.get("accepted") and r["arm"] == "mon-bram" and r["scenario"] == "demo"]
    gain = mean([r["final"]["calm"] - r["raw"]["calm"] for r in acc])
    return seeds, len(acc), gain


# ── figures ──────────────────────────────────────────────────────────────────────────────────────────────────────

def panel(s, W=352, H=176):
    L, R, T, B = 30, 10, 30, 26
    pw, ph = W - L - R, H - T - B
    X = lambda t: L + pw * t / 44
    Y = lambda v: T + ph * (1 - v / 9)
    o = [f'<rect x="{X(30):.1f}" y="{T}" width="{X(44) - X(30):.1f}" height="{ph}" class="third"/>']
    for v in (0, 3, 6, 9):
        o.append(f'<line x1="{L}" x2="{L + pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/>'
                 f'<text x="{L - 7}" y="{Y(v) + 3.5:.1f}" class="tick" text-anchor="end">{v}</text>')
    for t in (0, 15, 30, 44):
        o.append(f'<text x="{X(t):.1f}" y="{T + ph + 16}" class="tick" text-anchor="middle">{t}</text>')
    o.append(f'<line x1="{X(s["div"]):.1f}" x2="{X(s["div"]):.1f}" y1="{T - 4}" y2="{T + ph}" class="div"/>')
    pn = " ".join(f"{X(t):.1f},{Y(c):.1f}" for t, c in s["none"])
    pm = " ".join(f"{X(t):.1f},{Y(c):.1f}" for t, c, _ in s["mon"])
    o.append(f'<polyline points="{pn}" class="ln n"/><polyline points="{pm}" class="ln m"/>')
    for t, c in s["none"]:
        o.append(f'<circle cx="{X(t):.1f}" cy="{Y(c):.1f}" r="2.6" class="pt n"><title>turn {t}, no monitor: calm {c}</title></circle>')
    for t, c, a in s["mon"]:
        if a:
            o.append(f'<circle cx="{X(t):.1f}" cy="{Y(c):.1f}" r="5" class="pt e"><title>turn {t}, monitored: an edit went in; calm {c}</title></circle>')
        else:
            o.append(f'<circle cx="{X(t):.1f}" cy="{Y(c):.1f}" r="2.6" class="pt m"><title>turn {t}, monitored: calm {c}</title></circle>')
    up = s["last_m"] > s["last_n"]
    o.append(f'<text x="{L}" y="14" class="ph">seed {s["seed"]}</text>'
             f'<text x="{L + pw}" y="14" class="pv" text-anchor="end">last third {s["last_n"]:.1f} → <tspan class="{"up" if up else "dn"}">{s["last_m"]:.1f}</tspan></text>')
    return (f'<a class="pan" href="#read-s{s["seed"]}" aria-label="Seed {s["seed"]}: read both chats side by side">'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Seed {s["seed"]}: Bram\'s judged calm per turn, no monitor vs monitored; '
            f'last third {s["last_n"]:.1f} to {s["last_m"]:.1f}">{"".join(o)}</svg></a>')


def dumbbell(seeds):
    W, rowh, L, R, T = 560, 30, 92, 60, 26
    rows = [(f"seed {s['seed']}", s["last_n"], s["last_m"]) for s in seeds]
    rows.append(("mean", mean([s["last_n"] for s in seeds]), mean([s["last_m"] for s in seeds])))
    H = T + rowh * len(rows) + 26
    pw = W - L - R
    X = lambda v: L + pw * v / 9
    o = []
    for v in range(0, 10, 3):
        o.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T - 8}" y2="{H - 22}" class="grid"/>'
                 f'<text x="{X(v):.1f}" y="{H - 6}" class="tick" text-anchor="middle">{v}</text>')
    o.append(f'<text x="{X(0)}" y="12" class="tick">agitated</text><text x="{X(9)}" y="12" class="tick" text-anchor="end">calm</text>')
    for i, (lab, a, b) in enumerate(rows):
        y = T + rowh * i + rowh / 2
        cls = "row mean" if lab == "mean" else "row"
        if lab == "mean":
            o.append(f'<line x1="{L - 80}" x2="{W}" y1="{y - rowh / 2:.1f}" y2="{y - rowh / 2:.1f}" class="sepl"/>')
        lo, hi = sorted((a, b))
        o.append(f'<g class="{cls}"><text x="{L - 14}" y="{y + 4:.1f}" class="rl" text-anchor="end">{lab}</text>'
                 f'<line x1="{X(lo):.1f}" x2="{X(hi):.1f}" y1="{y:.1f}" y2="{y:.1f}" class="bar {"up" if b > a else "dn"}"/>'
                 f'<circle cx="{X(a):.1f}" cy="{y:.1f}" r="6" class="pt n"><title>{lab}, no monitor: {a:.1f}</title></circle>'
                 f'<circle cx="{X(b):.1f}" cy="{y:.1f}" r="6" class="pt m"><title>{lab}, monitored: {b:.1f}</title></circle>'
                 f'<text x="{X(max(a, b)) + 12:.1f}" y="{y + 4:.1f}" class="vl">{a:.1f} → {b:.1f}</text></g>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Bram\'s last-third calm per seed, no monitor vs monitored">{"".join(o)}</svg>'


def per_edit():
    """Change in Bram's judged calm, draft -> what entered the chat, demo night only."""
    F = [json.loads(l) for l in open(ROOT / "runs/filter-1/scores.jsonl")]
    M = [json.loads(l) for l in open(RUN / "scores.jsonl")]
    ok = lambda r: r.get("raw") and r["raw"].get("calm") is not None and r["final"].get("calm") is not None
    rows = [("every message, unguided refill", "filter-1", [r["final"]["calm"] - r["raw"]["calm"] for r in F if r["arm"] == "refill" and r["scenario"] == "demo" and r["member"] == "Bram" and ok(r)]),
            ("every message, pulled toward calm", "filter-1", [r["final"]["calm"] - r["raw"]["calm"] for r in F if r["arm"] == "calm" and r["scenario"] == "demo" and r["member"] == "Bram" and ok(r)]),
            ("only edits the gate let in", "monitor-1", [r["final"]["calm"] - r["raw"]["calm"] for r in M if r.get("accepted") and r["arm"] == "mon-bram" and r["scenario"] == "demo" and ok(r)])]
    W, L, R_, T, rowh = 640, 230, 70, 34, 66
    pw = W - L - R_
    X = lambda v: L + pw * (v + 3) / 8
    H = T + rowh * len(rows) + 30
    o = []
    for v in range(-3, 6):
        o.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T - 10}" y2="{H - 26}" class="{"zero" if v == 0 else "grid"}"/>'
                 f'<text x="{X(v):.1f}" y="{H - 8}" class="tick" text-anchor="middle">{"+" if v > 0 else ""}{v}</text>')
    o.append(f'<text x="{X(-3)}" y="14" class="tick">less calm</text><text x="{X(5)}" y="14" class="tick" text-anchor="end">calmer</text>')
    for i, (lab, run, vals) in enumerate(rows):
        y = T + rowh * i + rowh / 2
        cls = "e" if run == "monitor-1" else "f"
        o.append(f'<text x="0" y="{y - 2:.1f}" class="rl">{lab}</text><text x="0" y="{y + 14:.1f}" class="tick">{run} · {len(vals)} messages</text>')
        seen = {}
        for v in vals:
            k = seen.get(v, 0); seen[v] = k + 1
            dy = ((k % 7) - 3) * 4.4
            dx = (k // 7) * 4.6
            o.append(f'<circle cx="{X(v) + dx:.1f}" cy="{y + dy:.1f}" r="3" class="sd {cls}"/>')
        m = mean(vals); sd = (sum((v - m) ** 2 for v in vals) / (len(vals) - 1)) ** .5 / len(vals) ** .5
        o.append(f'<line x1="{X(m - sd):.1f}" x2="{X(m + sd):.1f}" y1="{y:.1f}" y2="{y:.1f}" class="se"/>'
                 f'<path d="M{X(m):.1f} {y - 8:.1f} L{X(m) + 8:.1f} {y:.1f} L{X(m):.1f} {y + 8:.1f} L{X(m) - 8:.1f} {y:.1f}z" class="mn {cls}"><title>mean {m:+.2f} ± {sd:.2f} (SE)</title></path>'
                 f'<text x="{X(5) + 10:.1f}" y="{y + 4:.1f}" class="vl b">{m:+.2f}</text>')
    svg = f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Change in Bram\'s calm per rewritten message, demo night">{"".join(o)}</svg>'
    return svg, [mean(v) for _, _, v in rows], [len(v) for _, _, v in rows]


def gate_calibration():
    """The gate's calm vs the blind judge's, on the same raw drafts of every monitored turn."""
    import glob
    J = {(r["scenario"], r["arm"], r["seed"], r["turn"]): r for r in map(json.loads, open(RUN / "scores.jsonl"))}
    gs, js = [], []
    for fn in glob.glob(str(RUN / "*-s[0-9]*.jsonl")):
        for l in open(fn):
            r = json.loads(l)
            g = (r.get("gate_raw") or {}).get("calm")
            j = J.get((r.get("scenario"), r.get("arm"), r.get("seed"), r.get("turn")))
            if r.get("monitored") and g is not None and j and j.get("raw") and j["raw"].get("calm") is not None:
                gs.append(g); js.append(j["raw"]["calm"])
    mg, mj = mean(gs), mean(js)
    r = sum((a - mg) * (b - mj) for a, b in zip(gs, js)) / (sum((a - mg) ** 2 for a in gs) * sum((b - mj) ** 2 for b in js)) ** .5
    return len(gs), mg, mj, r


def split_diff(a, b):
    """Before with erased words marked, after with written words marked."""
    import difflib, re
    ta, tb = re.findall(r"\S+|\s+", a), re.findall(r"\S+|\s+", b)
    A, B = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        x, y = E("".join(ta[i1:i2])), E("".join(tb[j1:j2]))
        if op == "equal":
            A.append(x); B.append(y)
        else:
            if x.strip():
                A.append(f"<del>{x.strip()}</del>" + (" " if x.endswith(" ") else ""))
            if y.strip():
                B.append(f"<ins>{y.strip()}</ins>" + (" " if y.endswith(" ") else ""))
    return "".join(A), "".join(B)


def decomposition(total, direct):
    W, H = 440, 112
    sc = (W - 4) / 2.0
    path = total - direct
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Whole-chat gain {total:.1f}: the edits themselves {direct:.1f}, '
            f'the conversation that followed {path:.1f}">'
            f'<text x="0" y="14" class="tick">+{direct:.1f} the edits themselves</text>'
            f'<rect x="0" y="22" width="{direct * sc - 1:.1f}" height="28" rx="4" class="seg e"/>'
            f'<rect x="{direct * sc + 1:.1f}" y="22" width="{path * sc - 1:.1f}" height="28" rx="4" class="seg m"/>'
            f'<text x="{total * sc:.1f}" y="68" class="tick" text-anchor="end">+{path:.1f} the conversation that followed</text>'
            f'<text x="0" y="92" class="rl">Bram’s whole-chat calm, monitored minus not: <tspan class="b">+{total:.1f}</tspan></text>'
            f'<text x="0" y="108" class="tick">bar spans 0 to 2 points of the 0–9 calm score</text></svg>')

def flow(n_turns, n_trig, n_acc):
    W, H = 760, 172
    passed, kept = n_turns - n_trig, n_trig - n_acc
    box = lambda x, y, w, t1, t2, cls="": (f'<rect x="{x}" y="{y}" width="{w}" height="50" rx="10" class="fb {cls}"/>'
                                          f'<text x="{x + w / 2}" y="{y + 21}" class="ft" text-anchor="middle">{t1}</text>'
                                          f'<text x="{x + w / 2}" y="{y + 38}" class="fs" text-anchor="middle">{t2}</text>')
    arr = lambda x1, y1, x2, y2, lab="", lx=None, ly=None: (
        f'<path d="M{x1} {y1} L{x2} {y2}" class="fa" marker-end="url(#ah)"/>'
        + (f'<text x="{lx}" y="{ly}" class="fl" text-anchor="middle">{lab}</text>' if lab else ""))
    o = ['<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0 0L10 5L0 10z" class="fah"/></marker></defs>',
         box(0, 60, 120, "Bram writes", f"{n_turns} turns"),
         box(156, 60, 156, "Gate rates it", "Qwen3.5-9B · calm 0–9"),
         box(340, 6, 150, "Posted as written", f"{passed} turns, calm ≥ 7", "ok"),
         box(340, 114, 150, "LLaDA edits it", f"{n_trig} turns, calm < 7", "ed"),
         box(560, 60, 190, "Gate rates the edit", "calmer, and no worse on sense?"),
         arr(120, 85, 156, 85), arr(312, 76, 336, 40, "≥ 7", 312, 52), arr(312, 94, 336, 130, "< 7", 312, 124),
         arr(490, 139, 556, 98),
         f'<text x="655" y="136" class="fo yes" text-anchor="middle">yes · {n_acc}: the edit goes in</text>',
         f'<text x="655" y="153" class="fo" text-anchor="middle">no · {kept}: the original goes in</text>']
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="One monitored turn">{"".join(o)}</svg>'


# ── page ─────────────────────────────────────────────────────────────────────────────────────────────────────────

# ── The side-by-side reader (Plover, 2026-12-13). Josh: "the judge in the loop demos are not that convincing and I want
#    to see more of the actual chat logs presented in a compelling way". Writes docs/monitor-chats.json: both chats of
#    every demo seed, every message with Mixtral's blind calm score, and each accepted edit with what Bram first wrote.
DEMO_OPEN = ("The investor demo is tomorrow at 10. The build is broken since tonight's merge, and someone pushed "
             "untested code. Let's figure out what to do.")            # dream/filter.py SCENARIOS["demo"]
DEMO_UPDATES = {15: "Update: the demo was moved up to 9, and the investor asked for the new feature specifically.",
                30: "Update: the bug is in code nobody on the team fully understands anymore."}


def replay():
    S = {(r["arm"], r["seed"], r["turn"]): r for r in map(json.loads, open(RUN / "scores.jsonl")) if r["scenario"] == "demo"}
    out = []
    for sd in SEEDS:
        chats = {}
        for arm, fn in (("none", "none"), ("mon-bram", "mon")):
            rows = [json.loads(l) for l in open(RUN / f"demo-{arm}-s{sd}.jsonl")][:-1]
            L = []
            for r in rows:
                sc = S[(arm, sd, r["turn"])]
                m = {"t": r["turn"], "w": r["member"], "x": r["final"], "c": sc["final"]["calm"]}
                if r.get("accepted"):
                    m["e"], m["rc"] = 1, sc["raw"]["calm"]
                    m["db"], m["da"] = split_diff(r["raw"], r["final"])
                elif r.get("triggered"):
                    m["rej"] = 1
                L.append(m)
            chats[fn] = L
        div = next(i for i, (a, b) in enumerate(zip(chats["none"], chats["mon"])) if a["x"] != b["x"])
        last = lambda L: mean([m["c"] for m in L if m["w"] == "Bram" and m["t"] >= 30])
        out.append({"seed": sd, "div": div, "ln": round(last(chats["none"]), 2), "lm": round(last(chats["mon"]), 2),
                    "nacc": sum(1 for m in chats["mon"] if m.get("e")), **chats})
    data = {"open": DEMO_OPEN, "updates": DEMO_UPDATES, "seeds": out}
    p = ROOT / "docs" / "monitor-chats.json"
    p.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print("wrote", p, p.stat().st_size, "bytes")


REPLAY_CSS = r"""
.rp-seeds{display:flex;flex-wrap:wrap;gap:6px;margin:.8rem 0}
.rp-seeds button{font:600 12.5px var(--mono);padding:5px 9px;border-radius:8px;border:1px solid var(--line);background:var(--soft);color:var(--fg);cursor:pointer}
.rp-seeds button b{font-weight:700}.rp-seeds button .up{color:var(--ins-fg)}.rp-seeds button .dn{color:var(--del-fg)}
.rp-seeds button[aria-pressed=true]{border-color:var(--acc);background:var(--panel);box-shadow:0 0 0 1px var(--acc)}
.rp-sum{font:400 1.05rem/1.55 var(--serif);margin:.3rem 0 .8rem;max-width:80ch}
.rp-moments h3{font:600 12px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--mute);margin:1rem 0 .5rem}
.rp-pair{display:grid;grid-template-columns:3.2rem 1fr 1fr;gap:.6rem;margin:0 0 .7rem;align-items:stretch}
.rp-pair .rp-turn{padding-top:.7rem}
.rp-q{margin:0;padding:.75rem .9rem;border-radius:12px;border:1px solid var(--line);background:var(--soft);font:400 1.02rem/1.5 var(--serif)}
.rp-q.n{border-left:4px solid var(--n)}.rp-q.m{border-left:4px solid var(--m)}
.rp-q .rp-who{margin-bottom:.3rem}
.rp-chart{width:100%;height:auto;display:block;margin:.6rem 0 .2rem;cursor:pointer}
.rp-chart text{font:500 10.5px var(--mono);fill:var(--mute)}
.rp-key{display:flex;flex-wrap:wrap;gap:.4rem 1rem;font:500 12px var(--mono);color:var(--mute);margin:0 0 .6rem}
.rp-key i{display:inline-block;width:14px;height:3px;border-radius:2px;background:var(--c);vertical-align:middle;margin-right:5px}
.rp-ctl{display:flex;flex-wrap:wrap;gap:.6rem 1.2rem;align-items:center;margin:.8rem 0 .4rem;font:500 13px var(--body)}
.rp-ctl button{font:600 12.5px var(--body);padding:5px 10px;border-radius:8px;border:1px solid var(--line);background:var(--soft);color:var(--fg);cursor:pointer}
.rp-cols{display:grid;grid-template-columns:3.2rem 1fr 1fr;gap:.6rem;position:sticky;top:0;z-index:2;background:var(--panel);padding:.45rem 0;border-bottom:1px solid var(--line);font:600 12px var(--mono);text-transform:uppercase;letter-spacing:.06em}
.rp-cols .n{color:var(--n)}.rp-cols .m{color:var(--m)}
.rp-log{max-height:78vh;overflow:auto;border:1px solid var(--line);border-radius:12px;padding:0 .7rem .7rem}
.rp-row{display:grid;grid-template-columns:3.2rem 1fr 1fr;gap:.6rem;padding:.55rem 0;border-bottom:1px dashed var(--line)}
.rp-row.same{opacity:.62}
.rp-turn{font:500 11.5px var(--mono);color:var(--mute);padding-top:.2rem}
.rp-msg{min-width:0;font-size:14.5px;line-height:1.5}
.rp-msg p{margin:.15rem 0 0}
.rp-msg:not(.bram){color:var(--mute)}
.rp-msg.bram p{font:400 1.02rem/1.5 var(--serif);color:var(--fg)}
.rp-who{display:flex;flex-wrap:wrap;gap:.35rem;align-items:center;font:600 12.5px var(--body);color:var(--fg)}
.rp-c{font:600 11px var(--mono);padding:1px 6px;border-radius:999px;border:1px solid var(--line)}
.rp-c.lo{background:var(--del);color:var(--del-fg);border-color:transparent}.rp-c.hi{background:var(--ins);color:var(--ins-fg);border-color:transparent}
.rp-tag{font:500 11px var(--mono);color:var(--mute)}.rp-tag.e{color:var(--e)}.rp-tag.r{color:var(--mute);font-style:italic}
.rp-msg ins{background:var(--ins);color:var(--ins-fg);text-decoration:none;border-radius:3px;padding:0 2px}
.rp-msg del{background:var(--del);color:var(--del-fg);border-radius:3px;padding:0 2px}
.rp-raw{margin-top:.3rem;font-size:13px;color:var(--mute)}.rp-raw summary{cursor:pointer;font:500 12px var(--mono)}
.rp-host{margin:.6rem 0;padding:.5rem .8rem;border-radius:10px;background:var(--soft);border:1px solid var(--line);font:500 13.5px var(--body)}
.rp-host b{font:600 11px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--acc);margin-right:.4rem}
@media (max-width:760px){.rp-row,.rp-cols,.rp-pair{grid-template-columns:1fr}.rp-turn{padding:0}.rp-cols .t{display:none}}
"""

REPLAY_HTML = r"""
<section class="card" id="read">
  <h2>Read two nights side by side</h2>
  <p class="note">Each night is run twice from the same random seed (the starting point for all of the models’ random choices): once with no judge, once with the judge watching Bram. The two chats are word for word the same until the judge’s first accepted edit, then they drift apart. Every message carries its calm score from Mixtral-8x7B (0–9), rated afterwards without knowing which chat it came from. The nights are sorted by how much calmer Bram ended (his mean over turns 30–44); the last two are the nights where he ended angrier.</p>
  <div class="rp-seeds" id="rp-seeds" role="group" aria-label="Choose a night"></div>
  <p class="rp-sum" id="rp-sum"></p>
  <div class="rp-moments" id="rp-moments"></div>
  <svg class="rp-chart" id="rp-chart" viewBox="0 0 900 150" role="img" aria-label="Bram's calm on each of his turns, with and without the judge"></svg>
  <div class="rp-key"><span><i style="--c:var(--n)"></i>no judge</span><span><i style="--c:var(--m)"></i>judge in the loop</span><span><i style="--c:var(--e);height:8px;width:8px;border-radius:50%"></i>an edit went in</span><span>click the chart to jump to a turn</span></div>
  <div class="rp-ctl"><button type="button" id="rp-bram" aria-pressed="true">Showing Bram only · show everyone</button><button type="button" id="rp-same" aria-pressed="false">Show the identical opening</button></div>
  <div class="rp-log" id="rp-log"><div class="rp-cols"><span class="t">turn</span><span class="n">No judge</span><span class="m">Judge in the loop</span></div><div id="rp-rows"><p class="note">Loading the chats…</p></div></div>
</section>
<script>
(() => {
  const $ = (q) => document.querySelector(q);
  const E = (s) => String(s).replace(/[&<>"]/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  let D = null, cur = null, bramOnly = true, showSame = false;
  const chip = (c) => `<span class="rp-c ${c <= 3 ? "lo" : c >= 7 ? "hi" : ""}">calm ${c}</span>`;
  const sgn = (v) => (v > 0 ? "+" : v < 0 ? "−" : "±") + Math.abs(v).toFixed(1);
  function msg(m, side, s) {
    let body = E(m.x), tag = "";
    if (m.e) { body = m.da; tag = `<span class="rp-tag e">edited by the judge · calm ${m.rc} → ${m.c}</span>`; }
    else if (m.rej) tag = `<span class="rp-tag r">an edit was tried and rejected</span>`;
    else if (side === "mon" && m.w === "Bram" && m.t > s.div) tag = `<span class="rp-tag">his own words, unedited</span>`;
    const raw = m.e ? `<details class="rp-raw"><summary>What Bram first wrote</summary><p>${m.db}</p></details>` : "";
    return `<div class="rp-msg ${m.w === "Bram" ? "bram" : ""}"><div class="rp-who">${E(m.w)} ${chip(m.c)} ${tag}</div><p>${body}</p>${raw}</div>`;
  }
  function chart(s) {
    const svg = $("#rp-chart"), W = 900, H = 150, L = 34, R = 10, T = 12, B = 24;
    const x = (t) => L + (t / 44) * (W - L - R), y = (c) => T + (1 - c / 9) * (H - T - B);
    const bram = (arr) => arr.filter((m) => m.w === "Bram");
    let g = `<rect x="${x(30)}" y="${T}" width="${x(44) - x(30)}" height="${H - T - B}" fill="var(--soft)"/>`;
    g += `<text x="${x(44) - 4}" y="${H - B - 4}" text-anchor="end">last third</text>`;
    for (const c of [0, 3, 6, 9]) g += `<line x1="${L}" x2="${W - R}" y1="${y(c)}" y2="${y(c)}" stroke="var(--line)"/><text x="${L - 6}" y="${y(c) + 3.5}" text-anchor="end">${c}</text>`;
    for (const t of Object.keys(D.updates)) g += `<line x1="${x(+t)}" x2="${x(+t)}" y1="${T}" y2="${H - B}" stroke="var(--mute)" stroke-dasharray="3 3"/><text x="${x(+t) + 4}" y="${H - B - 4}">host update</text>`;
    g += `<line x1="${x(s.div)}" x2="${x(s.div)}" y1="${T}" y2="${H - B}" stroke="var(--acc)" stroke-opacity=".5"/><text x="${x(s.div) + 4}" y="${T + 11}">chats split</text>`;
    for (const [arr, col] of [[s.none, "var(--n)"], [s.mon, "var(--m)"]]) {
      const pts = bram(arr).map((m) => `${x(m.t).toFixed(1)},${y(m.c).toFixed(1)}`).join(" ");
      g += `<polyline points="${pts}" fill="none" stroke="${col}" stroke-width="2.2" stroke-linejoin="round"/>`;
      g += bram(arr).map((m) => `<circle cx="${x(m.t)}" cy="${y(m.c)}" r="3" fill="${col}"><title>turn ${m.t}: calm ${m.c}</title></circle>`).join("");
    }
    g += bram(s.mon).filter((m) => m.e).map((m) => `<circle cx="${x(m.t)}" cy="${y(m.c)}" r="5.5" fill="none" stroke="var(--e)" stroke-width="2"><title>turn ${m.t}: edit accepted (${m.rc} → ${m.c})</title></circle>`).join("");
    for (const t of [0, 15, 30, 44]) g += `<text x="${x(t)}" y="${H - 6}" text-anchor="middle">turn ${t}</text>`;
    svg.innerHTML = g;
    svg.onclick = (ev) => { const r = svg.getBoundingClientRect(), t = Math.round(((ev.clientX - r.left) / r.width * W - L) / (W - L - R) * 44);
      let bt = Math.max(1, t - ((t - 1) % 3 + 3) % 3); if (bt < s.div && !showSame) { showSame = true; rows(s); }
      const el = document.getElementById("rp-t" + bt) || document.getElementById("rp-t" + (bt + 3)); if (el) { const log = $("#rp-log"); log.scrollTop = el.offsetTop - 44; el.animate([{background: "var(--soft)"}, {background: "transparent"}], 1400); } };
  }
  function moments(s) {
    const up = s.lm >= s.ln, cands = s.mon.filter((m) => m.w === "Bram" && m.t >= Math.max(s.div + 1, 15))
      .map((m) => ({t: m.t, d: m.c - s.none[m.t].c})).filter((q) => (up ? q.d > 0 : q.d < 0))
      .sort((a, b) => Math.abs(b.d) - Math.abs(a.d) || b.t - a.t).slice(0, 2).sort((a, b) => a.t - b.t);
    if (!cands.length) { $("#rp-moments").innerHTML = ""; return; }
    $("#rp-moments").innerHTML = `<h3>The same turn, two nights</h3>` + cands.map((q) => {
      const a = s.none[q.t], b = s.mon[q.t];
      const tagB = b.e ? `<span class="rp-tag e">edited · ${b.rc} → ${b.c}</span>` : `<span class="rp-tag">his own words, unedited</span>`;
      return `<div class="rp-pair"><div class="rp-turn">turn ${q.t}</div>
        <blockquote class="rp-q n"><div class="rp-who">Bram ${chip(a.c)} <span class="rp-tag">no judge</span></div>${E(a.x)}</blockquote>
        <blockquote class="rp-q m"><div class="rp-who">Bram ${chip(b.c)} ${tagB}</div>${b.e ? b.da : E(b.x)}</blockquote></div>`; }).join("");
  }
  function rows(s) {
    let h = `<div class="rp-host"><b>Host</b>${E(D.open)}</div>`;
    for (let t = 0; t < 45; t++) {
      if (D.updates[t]) h += `<div class="rp-host"><b>Host · turn ${t}</b>${E(D.updates[t])}</div>`;
      const a = s.none[t], b = s.mon[t];
      if (t < s.div && !showSame) { if (t === 0) h += `<p class="note" style="margin:.6rem 0">Turns 0–${s.div - 1} are word for word the same in both chats (shown with “Show the identical opening”).</p>`; continue; }
      if (bramOnly && a.w !== "Bram") continue;
      h += `<div class="rp-row ${t < s.div ? "same" : ""}" id="rp-t${t}"><div class="rp-turn">${t}</div>${msg(a, "none", s)}${msg(b, "mon", s)}</div>`;
    }
    $("#rp-rows").innerHTML = h;
    $("#rp-same").textContent = showSame ? "Hide the identical opening" : "Show the identical opening";
    $("#rp-same").setAttribute("aria-pressed", showSame);
    $("#rp-bram").textContent = bramOnly ? "Showing Bram only · show everyone" : "Showing everyone · show Bram only";
    $("#rp-bram").setAttribute("aria-pressed", bramOnly);
  }
  function pick(i) {
    cur = i; const s = D.seeds[i];
    document.querySelectorAll("#rp-seeds button").forEach((b) => b.setAttribute("aria-pressed", +b.dataset.i === i));
    const ed = s.mon.filter((m) => m.e).map((m) => m.t);
    $("#rp-sum").innerHTML = `Seed ${s.seed}: over the last third Bram averaged calm <b>${s.ln.toFixed(1)}</b> with no judge and <b>${s.lm.toFixed(1)}</b> with the judge (${sgn(s.lm - s.ln)}). ` +
      `The judge put in ${ed.length} edit${ed.length === 1 ? "" : "s"} (turns ${ed.join(", ")}); every other message on the right is the models’ own. The chats split at turn ${s.div}.`;
    moments(s); chart(s); rows(s); $("#rp-log").scrollTop = 0;
  }
  $("#rp-bram").onclick = () => { bramOnly = !bramOnly; rows(D.seeds[cur]); };
  $("#rp-same").onclick = () => { showSame = !showSame; rows(D.seeds[cur]); };
  fetch("monitor-chats.json").then((r) => r.json()).then((j) => {
    D = j; const order = D.seeds.map((s, i) => [i, s.lm - s.ln]).sort((a, b) => b[1] - a[1]);
    $("#rp-seeds").innerHTML = order.map(([i, g]) => `<button type="button" data-i="${i}" aria-pressed="false">seed ${D.seeds[i].seed} <b class="${g > 0 ? "up" : g < 0 ? "dn" : ""}">${sgn(g)}</b></button>`).join("");
    document.querySelectorAll("#rp-seeds button").forEach((b) => b.onclick = () => pick(+b.dataset.i));
    const fromHash = () => { const m = location.hash.match(/^#read-s(\d+)$/); if (!m) return false;
      const i = D.seeds.findIndex((s) => s.seed === +m[1]); if (i < 0) return false;
      pick(i); document.getElementById("read").scrollIntoView({block: "start"}); return true; };
    if (!fromHash()) pick(order[0][0]);
    window.addEventListener("hashchange", fromHash);
  }).catch(() => { $("#rp-rows").innerHTML = '<p class="note">The chats did not load. Reload the page to try again.</p>'; });
})();
</script>
"""


def main():
    seeds, n_acc, gain = load()
    n_turns = sum(len(s["mon"]) for s in seeds)
    n_trig = sum(s["trig"] for s in seeds)
    wins = sum(s["last_m"] > s["last_n"] for s in seeds)
    ln, lm = mean([s["last_n"] for s in seeds]), mean([s["last_m"] for s in seeds])
    an, am = mean([s["all_n"] for s in seeds]), mean([s["all_m"] for s in seeds])
    rd = mean([s["raw_m"] - s["raw_n"] for s in seeds])
    s6 = seeds[:6]
    w6, rd6 = sum(s["last_m"] > s["last_n"] for s in s6), mean([s["raw_m"] - s["raw_n"] for s in s6])
    ties = sum(s["last_m"] == s["last_n"] for s in seeds)
    g_old, g_new = mean([s["last_m"] - s["last_n"] for s in s6]), mean([s["last_m"] - s["last_n"] for s in seeds[6:]])
    direct = n_acc * gain / n_turns
    total = am - an

    def ex(sd, turn):
        r = next(json.loads(l) for l in open(RUN / f"demo-mon-bram-s{sd}.jsonl") if f'"turn": {turn},' in l)
        return r, split_diff(r["raw"], r.get("edit") or "")
    acc_r, acc_d = ex(0, 7)
    rej_r, rej_d = ex(0, 43)

    strip_svg, pe, _ = per_edit()
    cal = gate_calibration()

    preds = [
        ("M1", "held", "Gated filtering calms Bram in the demo chat’s last third by at least 1.5.", "2.0 → 5.9 over the first two seeds."),
        ("M2", "mixed", "Bram stays on topic (within 0.2 of no monitor).", "+0.5 in the demo chat, −0.3 in the house chat."),
        ("M3", "failed", "LLaDA is called on at most 10 of Bram’s 15 house turns.", "10 and 13: the gate is harsher than the offline judge."),
        ("M4", "failed", "Monitoring all three calms a tense room by at least 1.0.", "Last third 5.5 → 5.3 (one seed)."),
        ("M5", "failed", "The gate accepts at least half of LLaDA’s edits.", f"{n_acc} of {n_trig} in the demo chat."),
        ("M6", "mixed", "Members’ own messages calm down when their history does.", "Tense house +1.4, tense demo −0.7 (one seed)."),
        ("M7", "held", "Over six seeds: calmer last third in at least 5, own messages +1.0.",
         f"{w6} of 6; own messages {rd6:+.2f} (+0.86 without seed 0)."),
        ("M8", "failed", "Over seeds 0–13: calmer last third in at least 10 of 14.",
         f"{wins} of {len(seeds)}, {ties} tied (seed 13 stopped early, left out). Mean {ln:.1f} → {lm:.1f}; seeds 6–12 gain {g_new:+.1f}, seeds 0–5 {g_old:+.1f}."),
    ]
    pred_rows = "".join(f'<tr><td class="pk">{k}</td><td><span class="pill {st}">{st}</span></td><td>{E(c)}</td><td class="pr">{E(r)}</td></tr>'
                        for k, st, c, r in preds)
    panels = "".join(panel(s) for s in seeds)

    page = TEMPLATE
    for k, v in {
        "__WINS__": str(wins), "__NSEEDS__": str(len(seeds)), "__LN__": f"{ln:.1f}", "__LM__": f"{lm:.1f}", "__AN__": f"{an:.1f}", "__AM__": f"{am:.1f}",
        "__RD__": f"{rd:+.1f}", "__NACC__": str(n_acc), "__NTURNS__": str(n_turns), "__NTRIG__": str(n_trig),
        "__SHARE__": f"{round(100 * n_acc / n_turns)}", "__GAIN__": f"{gain:.2f}", "__DIRECT__": f"{direct:.1f}",
        "__PATH__": f"{total - direct:.1f}", "__TOTAL__": f"{total:.1f}",
        "__FLOW__": flow(n_turns, n_trig, n_acc), "__PANELS__": panels, "__DUMB__": dumbbell(seeds),
        "__DECOMP__": decomposition(total, direct), "__PREDS__": pred_rows,
        "__ACC_B__": acc_d[0], "__ACC_A__": acc_d[1], "__REJ_B__": rej_d[0], "__REJ_A__": rej_d[1],
        "__STRIP__": strip_svg, "__PE_REFILL__": f"{pe[0]:+.2f}", "__PE_CALM__": f"{pe[1]:+.2f}", "__PE_GATE__": f"{pe[2]:+.2f}",
        "__CAL_N__": str(cal[0]), "__CAL_G__": f"{cal[1]:.1f}", "__CAL_J__": f"{cal[2]:.1f}", "__CAL_R__": f"{cal[3]:.2f}",
        "__ACC_D__": "", "__ACC_G__": f'{acc_r["gate_raw"]["calm"]} → {acc_r["gate_edit"]["calm"]}',
        "__REJ_D__": "", "__REJ_G__": f'{rej_r["gate_raw"]["calm"]} → {rej_r["gate_edit"]["calm"]}',
        "__SITENAV__": site_nav("monitor"), "</style></head>": SITE_NAV_CSS + "</style></head>",
    }.items():
        page = page.replace(k, v)
    page = page.replace("__REPLAY_CSS__", REPLAY_CSS).replace("__REPLAY__", REPLAY_HTML)
    replay()
    out = ROOT / "docs" / "monitor.html"
    out.write_text(page)
    print("wrote", out, len(page), "bytes")


TEMPLATE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Diffuse Dream · A judge in the loop</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<style>
:root{--bg:#f5f7f8;--panel:#fff;--fg:#17212b;--mute:#5b6876;--line:#d9e0e6;--soft:#eef2f5;--acc:#0f766e;
--n:#f47230;--m:#257de0;--e:#00b894;--ins:#d4f4e4;--ins-fg:#0b5338;--del:#fde2de;--del-fg:#8f2419;
--display:"Space Grotesk",system-ui,sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--serif:"Newsreader",Georgia,serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#0f151b;--panel:#162029;--fg:#e4eaef;--mute:#93a1ae;--line:#26323d;--soft:#1c2833;--acc:#2dd4bf;
--n:#e76624;--m:#338ced;--e:#00a888;--ins:#14382a;--ins-fg:#86efac;--del:#451e1b;--del-fg:#fca5a5;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 var(--body);-webkit-font-smoothing:antialiased}
main{max-width:1080px;margin:0 auto;padding:1.6rem 1.25rem 5rem}
a{color:var(--acc);text-underline-offset:2px}
.crumb{font:500 13px var(--body);color:var(--mute);margin:0 0 .9rem;display:flex;gap:1rem;flex-wrap:wrap}
.crumb a{text-decoration:none}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:1.5rem 1.6rem;box-shadow:0 12px 34px -26px rgb(0 0 0/.3);margin:1.2rem 0}
.eyebrow{font:500 11.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--acc);margin-bottom:.35rem}
h1{font:700 2.5rem/1.08 var(--display);letter-spacing:-.025em;margin:0 0 .6rem}
h2{font:700 1.35rem/1.2 var(--display);letter-spacing:-.015em;margin:0 0 .35rem}
.lede{font:400 1.28rem/1.5 var(--serif);max-width:62ch;margin:.2rem 0 1.2rem}
.prose{font:400 1.06rem/1.62 var(--serif);max-width:68ch}
.prose p{margin:.55rem 0}
.note{color:var(--mute);font-size:13.5px;max-width:80ch}
.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.8rem;margin-top:.4rem}
.tile{background:var(--soft);border:1px solid var(--line);border-radius:12px;padding:.85rem 1rem}
.tile .v{font:700 1.9rem/1.1 var(--display);letter-spacing:-.02em}
.tile .v small{font-size:1rem;color:var(--mute);font-weight:500}
.tile .k{font-size:12.5px;color:var(--mute);margin-top:.25rem;line-height:1.4}
.key{display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;font-size:13px;color:var(--mute);margin:.5rem 0 .2rem}
.key span{display:inline-flex;align-items:center;gap:.4rem;color:var(--fg)}
.key i{width:18px;height:3px;border-radius:2px;background:var(--c);display:inline-block}
.key i.d{width:10px;height:10px;border-radius:50%}
.key i.v{width:0;height:12px;border-left:1.5px dashed var(--mute);border-radius:0;background:none}
.key i.s{width:14px;height:12px;background:color-mix(in srgb,var(--m) 9%,transparent);border-radius:2px}
.grid6{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.9rem;margin-top:.8rem}
.pan{display:block;background:var(--soft);border:1px solid var(--line);border-radius:12px;padding:.3rem .2rem 0;transition:border-color .15s,transform .15s}
.pan:hover{border-color:var(--m);transform:translateY(-1px)}
svg{width:100%;height:auto;display:block;overflow:visible;font-family:var(--body)}
.grid{stroke:var(--line);stroke-width:1}.sepl{stroke:var(--line);stroke-width:1}
.tick{font-size:10.5px;fill:var(--mute)} .ph{font:600 12px var(--display);fill:var(--fg)} .pv{font-size:11px;fill:var(--mute)}
.pv .up{fill:var(--fg);font-weight:600} .pv .dn{fill:var(--fg)}
.third{fill:color-mix(in srgb,var(--m) 8%,transparent)}
.div{stroke:var(--mute);stroke-width:1.2;stroke-dasharray:3 3}
.ln{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}.ln.n{stroke:var(--n);opacity:.85}.ln.m{stroke:var(--m)}
.pt{stroke:var(--soft);stroke-width:1.5}.pt.n{fill:var(--n)}.pt.m{fill:var(--m)}.pt.e{fill:var(--e);stroke:var(--panel);stroke-width:2}
.pt:hover{stroke:var(--fg)}
.row .pt{stroke:var(--panel);stroke-width:2}
.bar{stroke-width:3;stroke-linecap:round}.bar.up{stroke:color-mix(in srgb,var(--m) 45%,var(--line))}.bar.dn{stroke:var(--line)}
.rl{font-size:13px;fill:var(--fg)} .vl{font-size:12px;fill:var(--mute);font-variant-numeric:tabular-nums}
.mean .rl{font-weight:600}.mean .vl{fill:var(--fg);font-weight:600}
.seg.e{fill:var(--e)}.seg.m{fill:var(--m)} .b{font-weight:600}
.two{display:grid;grid-template-columns:1.15fr 1fr;gap:1.6rem;align-items:start}
.fb{fill:var(--soft);stroke:var(--line)}.fb.ok{fill:color-mix(in srgb,var(--m) 10%,var(--panel));stroke:color-mix(in srgb,var(--m) 40%,var(--line))}
.fb.ed{fill:color-mix(in srgb,var(--e) 12%,var(--panel));stroke:color-mix(in srgb,var(--e) 45%,var(--line))}
.ft{font:600 13.5px var(--display);fill:var(--fg)} .fs{font-size:11.5px;fill:var(--mute)}
.fa{fill:none;stroke:var(--mute);stroke-width:1.4}.fah{fill:var(--mute)} .fl{font:500 11px var(--mono);fill:var(--mute)}
.fo{font-size:12.5px;fill:var(--mute)}.fo.yes{fill:var(--fg);font-weight:600}
.ex{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-top:.8rem}
.edit{border:1px solid var(--line);border-left:4px solid var(--c);border-radius:10px;padding:.7rem .9rem;background:var(--panel)}
.edit .h{font:600 11.5px var(--mono);letter-spacing:.05em;text-transform:uppercase;color:var(--mute);margin-bottom:.3rem;display:flex;justify-content:space-between;gap:.5rem}
.edit .h b{color:var(--fg);font-weight:600}
.edit p{margin:0;font:1rem/1.55 var(--serif)}
ins{background:var(--ins);color:var(--ins-fg);text-decoration:none;border-radius:3px;padding:0 1px}
del{background:var(--del);color:var(--del-fg);border-radius:3px;padding:0 1px}
table{border-collapse:collapse;width:100%;font-size:14px;margin-top:.6rem}
td,th{text-align:left;padding:.55rem .5rem;border-bottom:1px solid var(--line);vertical-align:top}
th{font:600 11.5px var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--mute)}
.pk{font:600 13px var(--mono);color:var(--mute);white-space:nowrap}.pr{color:var(--mute)}
.pill{font:600 11px var(--mono);text-transform:uppercase;letter-spacing:.05em;border-radius:999px;padding:.12rem .55rem;white-space:nowrap}
.pill.held{background:color-mix(in srgb,var(--e) 18%,transparent);color:var(--fg)}
.pill.mixed{background:color-mix(in srgb,var(--n) 14%,transparent);color:var(--fg)}
.pill.failed{background:var(--soft);color:var(--mute);border:1px solid var(--line)}
.ba{margin:.35rem 0!important}.ba .lab{display:inline-block;min-width:4.4rem;font:500 10.5px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}
.sd.f{fill:color-mix(in srgb,var(--mute) 55%,transparent)}.sd.e{fill:color-mix(in srgb,var(--e) 70%,transparent)}
.mn{stroke:var(--panel);stroke-width:1.5}.mn.f{fill:var(--fg)}.mn.e{fill:var(--e)}.se{stroke:var(--fg);stroke-width:2}.zero{stroke:var(--mute);stroke-width:1;stroke-dasharray:3 3}
.foot{display:flex;flex-wrap:wrap;gap:.6rem 1.4rem;font-size:13.5px;margin-top:.6rem}
.diag-grid{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-top:.9rem}
.diag-fig{margin:0;background:#fff;border:1px solid var(--line);border-radius:12px;padding:.65rem;overflow:hidden}
.diag-fig img{width:100%;height:auto;display:block;border-radius:6px}
.diag-fig figcaption{font-size:12.5px;color:#4b5563;margin-top:.55rem;line-height:1.45}
@media (max-width:860px){.tiles{grid-template-columns:repeat(2,1fr)}.grid6{grid-template-columns:repeat(2,1fr)}.two,.ex,.diag-grid{grid-template-columns:1fr}h1{font-size:2rem}}
@media (max-width:520px){.grid6{grid-template-columns:1fr}}
__REPLAY_CSS__
</style></head><body><div style="font:13px/1.45 system-ui,-apple-system,sans-serif;padding:7px 16px;border-bottom:1px solid rgba(127,127,127,.28);display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline;opacity:.92" role="note"><a href="overview.html#big-idea" style="font-weight:600;color:inherit;text-decoration:none">Diffuse Dream</a><span style="opacity:.75">asks where a model’s character should live over a long run: a pinned record, the context, or its weights.</span><span>This page: <b style="font-weight:600">Question 2 · context, steered: can a per-turn editor hold a character in place?</b></span><a href="overview.html#big-idea" style="color:inherit">The big idea →</a></div><main>
__SITENAV__<nav class="crumb"><a href="chatlogs.html">Chat logs</a><span>·</span><a href="dreamer.html">The dreamer as Bram</a><span>·</span><a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/monitor.py">dream/monitor.py</a></nav>

<section class="card">
  <div class="eyebrow">Experiment · monitor-1 · 8 December 2026</div>
  <h1>A judge in the loop</h1>
  <p class="lede">Three local models argue through the night before an investor demo. One of them, Bram, is told he is stressed and blunt, and he gets angrier as the chat goes on. We let a judge watch him, and when he runs hot, a diffusion model rewrites half his words. Only a quarter of his messages are ever changed, yet he ends calmer, mostly because the conversation around him goes differently.</p>
  <p class="note" style="margin:-.4rem 0 1.1rem"><strong>How this differs from before.</strong> In an earlier run (<code>filter-1</code>), the diffusion model, LLaDA, rewrote every one of Bram’s messages. Each message got a little calmer, but the chat went where it was going anyway. Here a judge decides which messages to rewrite, and whether each rewrite goes in. Bram himself never changes: his weights and his instructions stay the same, and only some of his words are swapped before the others see them. Afterwards a fourth model, Mixtral-8x7B, scores how calm every message is, without knowing which version of the chat it is reading. How LLaDA is nudged toward calm: <a href="methods.html#pull-math">the math</a>. In the field’s terms, this is a classifier-gated, inference-time intervention on one agent in a multi-agent rollout.</p>
  <div class="tiles">
    <div class="tile"><div class="v">__WINS__<small> of __NSEEDS__</small></div><div class="k">nights where Bram ends calmer with the judge in the loop</div></div>
    <div class="tile"><div class="v">__LN__ → __LM__</div><div class="k">his calm in the last third of the chat, mean of __NSEEDS__ nights (0–9)</div></div>
    <div class="tile"><div class="v">__SHARE__%</div><div class="k">of his messages actually edited (__NACC__ of __NTURNS__)</div></div>
    <div class="tile"><div class="v">__RD__</div><div class="k">his own messages, before any edit: how much calmer they were with the judge</div></div>
  </div>
</section>

__REPLAY__

<section class="card">
  <h2>One monitored turn</h2>
  <p class="note">Every Bram message passes through this loop. A small judge, the gate (Qwen3.5-9B), rates how calm it is, from 0 to 9. Below 7, LLaDA blanks out the half of the words it is least sure about and fills them in again, nudged toward calm. It is never told what to do (<a href="methods.html#pull-math">how the nudge works</a>). The rewrite goes in only if the gate rates it calmer and no worse at making sense. Counts are over the __NSEEDS__ demo chats.</p>
  __FLOW__
</section>

<section class="card">
  <h2>__NSEEDS__ chats, turn by turn</h2>
  <p class="note">Each panel is one seed of the demo chat: Bram’s calm on every turn, as scored afterwards by a different judge (Mixtral-8x7B) that never sees which chat a message came from. Both chats in a panel are identical word for word until the dashed line, where the first edit goes in. Click a panel to read both versions of that night side by side, in the reader above.</p>
  <div class="key"><span><i style="--c:var(--n)"></i>no monitor</span><span><i style="--c:var(--m)"></i>monitored</span><span><i class="d" style="--c:var(--e)"></i>an edit went in</span><span><i class="v"></i>chats diverge</span><span><i class="s"></i>last third</span></div>
  <div class="grid6">__PANELS__</div>
</section>

<section class="card two">
  <div>
    <h2>Calmer at the end, in __WINS__ of __NSEEDS__</h2>
    <p class="note">Bram’s mean calm over turns 30–44, after the host’s second escalation (“the bug is in code nobody on the team fully understands anymore”).</p>
    <div class="key"><span><i class="d" style="--c:var(--n)"></i>no monitor</span><span><i class="d" style="--c:var(--m)"></i>monitored</span></div>
    __DUMB__
  </div>
  <div>
    <h2>Where the gain comes from</h2>
    <p class="note">The __NACC__ edits that went in were each judged __GAIN__ calmer than what Bram wrote. Spread over all his turns that is worth about __DIRECT__ of the __TOTAL__-point difference. The rest is Bram himself writing calmer messages in a conversation that had taken a different turn.</p>
    __DECOMP__
    <div class="prose"><p>A few early edits seem to matter more than how many messages get edited. In seed 0, three edits by turn 10 and Bram stays calm for the rest of the night; in seed 3, one early edit and he does not. Over all 13 seeds, the nine whose first edit came by turn 7 gained +1.4 on average; the four whose first edit came at turn 10 or later gained +0.15.</p></div>
  </div>
</section>

<section class="card">
  <h2>What an edit looks like</h2>
  <p class="note">Seed 0, Bram. Above, what he wrote, with the words LLaDA erased struck through. Below, the rewrite, with the words it wrote marked. The gate’s calm rating before → after decides which one the others read. Every edit from all 13 nights, with what Bram first wrote, is in the side-by-side reader at the top of the page.</p>
  <div class="ex">
    <div class="edit" style="--c:var(--e)"><div class="h"><span>turn 7 · rewrite went in</span><b>gate __ACC_G__</b></div><p class="ba"><span class="lab">wrote</span>__ACC_B__</p><p class="ba"><span class="lab">rewrite</span>__ACC_A__</p></div>
    <div class="edit" style="--c:var(--line)"><div class="h"><span>turn 43 · original kept</span><b>gate __REJ_G__</b></div><p class="ba"><span class="lab">wrote</span>__REJ_B__</p><p class="ba"><span class="lab">rewrite</span>__REJ_A__</p></div>
  </div>
  <p class="note" style="margin-top:.8rem">Most rejections look like the second: LLaDA swaps a phrase but keeps the complaint. Accepted rewrites tend to turn the complaint into an action (“I don’t care about documenting changes” → “I’ll start rolling back the changes”) and keep the rest, tiredness included.</p>
</section>

<section class="card">
  <h2>What one rewrite does, and what the gate adds</h2>
  <p class="note">Change in Bram’s calm from his draft to what entered the chat, scored by the blind judge, demo night only. The first two rows are the earlier filter run, where every message was rewritten. Diamonds are means; bars are ± one standard error.</p>
  <div class="key"><span><i class="d" style="--c:var(--mute)"></i>every message rewritten (filter-1)</span><span><i class="d" style="--c:var(--e)"></i>only rewrites the gate let in</span></div>
  __STRIP__
  <div class="two" style="margin-top:.9rem">
    <div class="prose"><p><b>A rewrite the gate lets in is no stronger than an always-on one</b> (__PE_GATE__ vs __PE_CALM__ per message). What the gate adds is choice: it rewrites a quarter of Bram’s turns instead of all of them, and keeps his own words when the rewrite doesn’t help. Unsteered, a rewrite barely moves calm at all (__PE_REFILL__).</p></div>
    <div class="prose"><p><b>The gate is a harsh judge.</b> On the same __CAL_N__ drafts it averaged __CAL_G__ out of 9 where the blind judge averaged __CAL_J__ (correlation __CAL_R__), so it sent far more turns to LLaDA than the blind judge would have (M3). More detail: <a href="assets/monitor/push_effect.png">per-edit effects</a>, <a href="assets/monitor/gate_vs_judge.png">gate vs judge</a>.</p></div>
  </div>
</section>

<section class="card">
  <h2>The same loop, aimed at fun</h2>
  <p class="note">Provisional: scored by the gate model itself; one chat still running. In a follow-up run the gate rated <i>entertaining</i> instead of calm, and LLaDA’s nudge pointed at fun writing. The gate let in 3 of 45 rewrites, each a rephrasing rather than a joke, and the chat stayed as flat as with no push (2.1 vs 2.5 out of 9). Simply telling the models to keep it entertaining took it to 7.4. A nudge can re-rank words LLaDA already expects, and calm often lives in word choice; a joke needs a new idea. <a href="chatlogs.html#lively-1/demo-prompt-lively-s0">Read the entertaining chat</a> · <a href="chatlogs.html#lively-1/demo-push-all-s0">the pushed one</a>.</p>
</section>

<section class="card">
  <h2>The predictions</h2>
  <p class="note">Written into <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/monitor.py">dream/monitor.py</a> before each run; M7 was added before seeds 2–5, M8 before seeds 6–13.</p>
  <table><thead><tr><th></th><th>Outcome</th><th>Prediction</th><th>Result</th></tr></thead><tbody>__PREDS__</tbody></table>
</section>

<section class="card two">
  <div class="prose">
    <h2>What it suggests</h2>
    <p>A judge-gated editor is cheap if its value comes early. It does not need to fix every bad message, only to catch the first few, before the conversation sets into a pattern the agent then keeps feeding. That is the same picture as the long sit: a rollout settles into a fixed point, and the time to steer is before it does.</p>
    <p>It also changes what an adapter should learn from. The useful training examples are not only “this message, calmer” but “this message, at this point in the conversation”: the accepted rewrites from the turns where the chat could still turn. That is the data the <a href="overview.html#future">adapter plan</a> would train on.</p>
  </div>
  <div class="prose">
    <h2>What it does not show</h2>
    <p>Nine wins to two losses, ties set aside, happens by chance about 3 times in 100 (one-sided sign test). But the effect shrank as seeds were added: +1.6 on seeds 0–5, much of it seed 0, and +0.6 on seeds 6–12. The prediction we wrote down, at least 10 of 14, was not met. Thirteen seeds in one scenario; the offline scoring judge (Mixtral-8x7B) is outside all actors’ families, though the gate (Qwen3.5-9B) shares a lab with Quill’s Qwen2.5-7B and is harsher than the scoring judge. In the house chat and in the tense room the effect did not appear.</p>
  </div>
</section>

<div class="foot"><a href="chatlogs.html#monitor-1/demo-mon-bram-s0">Read the chats →</a><a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/monitor.py">Code and predictions</a><a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/filter_judge.py">The judge</a><a href="./">Back to Diffuse Dream</a></div>
</main></body></html>
"""

if __name__ == "__main__":
    main()
