"""Agent: Plover (Claude Code) · 2026-12-23
Build the two pages where the dreamed games can be played:

  python3 scripts/carts/build_arcade.py                      docs/carts/arcade.html and arcade-all.json
  python3 scripts/carts/build_arcade.py --worlds worlds-all  docs/carts/worlds.html and worlds-all.json, from runs/worlds-all

Both use the same page code (arcade_page.js, arcade.css) and the same engine (arcade_engine.js + carts/play.js), which runs the
dreamed code in a sandboxed frame. The arcade's scores come from scripts/carts/arcade_scores.jsonl: one line per cart, written
by carts/play.js, plus what the good player and its best blind rival get on the first dice.
"""
import argparse, concurrent.futures as cf, difflib, html, json, math, re, statistics, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--root", default=str(HERE.parents[1])); ap.add_argument("--parts", default=str(HERE)); ap.add_argument("--carts", default="")
ap.add_argument("--out", default=""); ap.add_argument("--scores", default=""); ap.add_argument("--worlds", default=""); ap.add_argument("--runs", default="")
a = ap.parse_args()
ROOT, PARTS = Path(a.root), Path(a.parts)
CARTS, RUNS, OUT = Path(a.carts or ROOT / "carts"), Path(a.runs or ROOT / "runs"), Path(a.out or ROOT / "docs" / "carts")
sys.path.insert(0, str(ROOT))
GENES = ["init", "move", "step", "hit", "spawn", "draw"]
SIG = re.compile(r"^function\s+(init|move|step|hit|spawn|draw)\s*\(", re.M)
BLIND = {"idle": "doing nothing", "random": "random buttons", **{k: f"holding {k}" for k in ("left", "right", "up", "down", "fire")}}


def node(code, data=None, timeout=600, args=()):
    r = subprocess.run(["nice", "node", "-e", f"const P=require({json.dumps(str(CARTS / 'play.js'))}),fs=require('fs');" + code, *args], input=json.dumps(data), capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    return json.loads(r.stdout) if r.stdout.strip().startswith(("{", "[")) else r.stdout


def rows(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def split(src):
    m = [(x.start(), x.group(1)) for x in SIG.finditer(src)]
    out = {"head": src[: m[0][0] if m else len(src)]}
    for j, (i, g) in enumerate(m):
        out.setdefault(g, src[i: m[j + 1][0] if j + 1 < len(m) else len(src)].rstrip() + "\n")
    return out


def words(x):
    return re.findall(r"\s+|\w+(?:\.\d+)?|[^\w\s]", x)


def marked(olds, new):
    """new as HTML, with the words that none of the old texts has in that function marked."""
    parts, out = [split(o) for o in olds], []
    for k, part in split(new).items():
        tb, seen = words(part), [False] * len(words(part))
        for o in parts:
            for op, _, _, j1, j2 in difflib.SequenceMatcher(None, words(o.get(k, "")), tb, autojunk=False).get_opcodes():
                if op == "equal":
                    seen[j1:j2] = [True] * (j2 - j1)
        run, cur = [], None
        for t, s in list(zip(tb, seen)) + [("", None)]:
            s = cur if s is not None and not t.strip() else s
            if s != cur and run:
                seg = html.escape("".join(run)); out.append(seg if cur is not False else f"<mark>{seg}</mark>"); run = []
            cur = s; run.append(t)
    return "".join(out)


def head(src):
    m = re.match(r"\s*//\s*([^\n]*)", src)
    return m.group(1).strip()[:160] if m else ""


def wins(r):
    return {"points": round(r["points"], 1), "lost": round(r["lost"], 1)}


def page(name, data, fill):
    s = (PARTS / name).read_text()
    engine = (CARTS / "console.js").read_text() + "\n;" + node("process.stdout.write(P.PAGE+'\\n;'+require(process.argv[1]).LEARN)", args=[str(CARTS / "learn.js")]) + "\n;" + (PARTS / "arcade_engine.js").read_text()
    blob = json.dumps({"frames": 600, "engine": engine, **data}, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    s = s.replace("/*CSS*/", (PARTS / "arcade.css").read_text())
    for k, v in fill.items():
        s = s.replace(k, str(v))
    left = re.findall(r"\{\{\w+\}\}", s)
    if left:
        sys.exit(f"{name}: nothing to put in {left}")
    s = s.replace("/*JS*/", (PARTS / "arcade_page.js").read_text()).replace("/*DATA*/null", blob)
    OUT.mkdir(parents=True, exist_ok=True); (OUT / name).write_text(s)
    print(OUT / name, round(len(s.encode()) / 1000), "kB")


def rank(v):
    o, r, i = sorted(range(len(v)), key=lambda i: v[i]), [0] * len(v), 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2
        i = j + 1
    return r


def arcade():
    S = {f"{d['run']}/{d['id']}": d for d in rows(a.scores or PARTS / "arcade_scores.jsonl")}
    L = {f"{run}/{x['id']}": {**x, "run": run} for run in ("carts-1", "carts-2") for x in rows(RUNS / run / "lineage.jsonl")}
    src = {c: (RUNS / x["run"] / "carts" / f"{x['id']}.js").read_text() for c, x in L.items()}
    kids = [c for c, x in L.items() if x["op"] != "seed" and x["playable"]]
    seeds = {run: [split(src[c]) for c, x in L.items() if x["run"] == run and x["op"] == "seed"] for run in ("carts-1", "carts-2")}
    game = lambda c: bool(S.get(c, {}).get("game"))

    def made(c):
        x = L[c]; p = [i if L[f"{x['run']}/{i}"]["op"] == "seed" else f"game {x['run'][-1]}·{i}" for i in x["parents"]]
        by = {"cross": f"the model joined {p[0]} and {p[-1]} and smoothed over the seams", "dream": f"the model touched up {p[0]} all over",
              "mutate": f"the model rewrote {dict(body='all', line='a few lines', atoms='words and numbers').get(x.get('scale'), 'part')} {'in' if x.get('scale') == 'atoms' else 'of'} {x.get('gene')}() in {p[0]}"}[x["op"]]
        return f"Generation {x['gen']}: {by}{', and a tuner changed some of its numbers' if x.get('tune') else ''}."

    tapes = node("const q=JSON.parse(fs.readFileSync(0));process.stdout.write(JSON.stringify(q.map((t)=>t?P.unroll(t):'')))", [S[c]["tapes"][0] if S.get(c, {}).get("ok") else "" for c in kids])
    seed0 = node("process.stdout.write(JSON.stringify(P.SEEDS))")[0]
    everything = {}
    for c, tape in zip(kids, tapes):
        d = S.get(c, {})
        everything[c] = {"seed": seed0, "src": src[c], "tape": tape or None, "good": d.get("good") or {"points": 0, "lost": 0}, "rival": wins(d.get("blind") or {"points": 0, "lost": 0}),
                         "rname": BLIND.get(d.get("rival"), "nobody"), "made": made(c), **({} if d.get("ok") else {"err": html.escape(d.get("error", "it was too slow to test"))})}
    picks = json.loads((PARTS / "arcade_picks.json").read_text())
    games = []
    for k in picks:
        c = f"{k['run']}/{k['cart']}"; x, e = L[c], everything[c]
        games.append({"id": k["name"].lower().replace(" ", "-"), "cart": c, **{q: k[q] for q in ("name", "short", "about", "keys", "made")}, **{q: e[q] for q in ("seed", "src", "tape", "good", "rival", "rname")},
                      "diff": marked([src[f"{x['run']}/{p}"] for p in x["parents"]], src[c])})
        if not game(c):
            sys.exit(f"{c} is on the shelf but did not pass")
    first = {c: f"{L[c]['run']}/{L[c]['parents'][0]}" for c in kids}
    squares = sorted(([c, int(game(c)), int(game(first[c])), S[c].get("lead") if S.get(c, {}).get("ok") else None, head(src[c])] for c in kids), key=lambda q: (-q[1], q[0]))
    # how new is the newest function of each game? 1 = the same as a hand-made one
    like, typical = {}, []
    for c in kids:
        g = split(src[c]); q = [max(difflib.SequenceMatcher(None, g.get(k, ""), s.get(k, ""), autojunk=False).ratio() for s in seeds[L[c]["run"]]) for k in GENES]
        like[c] = min(q); typical += q
    new, old = [c for c in kids if like[c] < .7], [c for c in kids if like[c] >= .7]
    pct = lambda q: math.floor(100 * sum(map(game, q)) / len(q) + .5)      # as the page rounds
    clip = lambda s: [min(1, max(0, float(v))) for v in s]
    rho = []
    for run in ("carts-1", "carts-2"):
        arch = [x for x in L.values() if x["run"] == run and x["playable"] and x.get("sig")]; mine = [c for c in kids if L[c]["run"] == run and S.get(c, {}).get("ok")]
        nov = [statistics.mean(sorted(math.dist(clip(L[c]["sig"]), clip(o["sig"])) for o in arch if o is not L[c] and o["id"] != L[c]["id"])[:5]) for c in mine]
        rho.append(statistics.correlation(rank(nov), rank([S[c]["lead"] for c in mine])))
    n = len(kids); fams = [[c for c in kids if game(first[c]) == q] for q in (True, False)]
    fill = {"{{n}}": n, "{{games}}": sum(map(game, kids)), "{{rho1}}": f"{rho[0]:.2f}".replace("-", "−"), "{{rho2}}": f"{rho[1]:.2f}".replace("-", "−"), "{{pgg}}": pct(fams[0]), "{{png}}": pct(fams[1]),
            "{{like}}": round(100 * statistics.median(typical)), "{{pnew}}": pct(new), "{{pold}}": pct(old),
            "{{unseen}}": sum(1 for c in kids if game(c) and S[c]["seen"] < .2), "{{crash}}": sum(1 for c in kids if "not defined" in S.get(c, {}).get("error", "")), "{{rescue}}": (PARTS / "arcade_rescue.html").read_text() if (PARTS / "arcade_rescue.html").exists() else ""}
    print({k.strip("{}"): v for k, v in fill.items() if len(str(v)) < 20}, "| new:", len(new), "of", n, "| first parent a game:", len(fams[0]), "| not scored:", [c for c in kids if not S.get(c, {}).get("ok")])
    page("arcade.html", {"games": games, "all": squares}, fill)
    (OUT / "arcade-all.json").write_text(json.dumps(everything, ensure_ascii=False)); print(OUT / "arcade-all.json", round((OUT / "arcade-all.json").stat().st_size / 1000), "kB")


PLAY = """const q=JSON.parse(fs.readFileSync(0));process.stdout.write(JSON.stringify(q.map(({src,tape,at})=>({seed:P.SEEDS[0],tape:P.unroll(tape),good:P.replay(src,P.SEEDS[0],tape),blind:P.blind(src,0),shot:at?P.shots(src,P.SEEDS[0],P.unroll(tape),[at])[0]:""}))))"""


def knobs(src, card):
    lines = {m.group(1): m.group(0) for m in re.finditer(r"^let\s+([A-Za-z_$][\w$]*)\s*=\s*-?\d*\.?\d+\s*;[^\n]*$", split(src)["head"], re.M)}
    return [{"name": q["name"], "value": q["value"], "line": lines[q["name"]], "whole": float(q["value"]).is_integer() and q["value"] >= 5} for q in card["knobs"] if q["name"] in lines and q["value"] and q["works"]]


def grid(names, R, src):
    """Every player with every goal: a small picture each for the page, and worlds-all.json with the worlds themselves."""
    G = json.loads((PARTS / "worlds_grid.json").read_text()); every, table = {}, []
    todo = [p["id"] + ("" if p is g or p["id"] == g["id"] else "+" + g["id"]) for p in G["players"] for g in G["goals"]]; todo = [i for i in dict.fromkeys(todo) if R[i].get("runs")]
    with cf.ThreadPoolExecutor(3) as ex:
        got = dict(zip(todo, (x for part in ex.map(lambda k: node(PLAY, [{"src": src[i], "tape": R[i]["tapes"][0], "at": 100} for i in todo[k:k + 9]]), range(0, len(todo), 9)) for x in part)))
    pack = lambda px: "".join(c + chr(39 + len(m)) for m, c in re.findall(r"((.)\2{0,79})", px))     # colour, then how many in a row
    for p in G["players"]:
        line = []
        for g in G["goals"]:
            own = p["id"] == g["id"]; i = p["id"] if own else p["id"] + "+" + g["id"]; r = R[i]
            if not r.get("runs"):
                line.append([i, 0, ""]); continue
            q = got[i]; line.append([i, 3 if own else 2 if r["solvable"] else 1, pack(q["shot"])])
            if own: continue
            best = max(q["blind"], key=lambda b: q["blind"][b]["points"] - 5 * q["blind"][b]["lost"]); easy = r["planner"]["points"] - 5 * r["planner"]["lost"] - r["lead"] >= 2
            ks = knobs(src[i], r)      # with knobs, the page itself says whether it can be won
            end = "" if r["solvable"] else " The good player does well here, but not every time." if r["lead"] >= 2 else "" if ks else " A blind player does just as well." if easy else " The good player found no way to win here."
            every[i] = {"name": f"{names[p['id']]} × {names[g['id']]}", "about": p["about"] + " " + g["about"] + end, "keys": p["keys"], "made": f"The player of “{names[p['id']]}” with the things and the goal of “{names[g['id']]}”, put together by a fixed rule.",
                        "seed": q["seed"], "src": src[i], "tape": q["tape"], "good": wins(q["good"]), "rival": wins(q["blind"][best]), "rname": BLIND[best], "knobs": ks}
        table.append([p["label"], names[p["id"]], line])
    OUT.mkdir(parents=True, exist_ok=True); f = OUT / "worlds-all.json"; f.write_text(json.dumps(every, ensure_ascii=False)); print(f, round(f.stat().st_size / 1000), "kB,", len(every), "worlds")
    return {"goals": [[g["label"], names[g["id"]]] for g in G["goals"]], "rows": table}


def worlds():
    W = json.loads((PARTS / "worlds_picks.json").read_text())
    run = RUNS / a.worlds
    R = {r["id"]: r for r in rows(run / "lineage.jsonl")} if (run / "lineage.jsonl").exists() else {}
    src = {i: (run / "carts" / f"{i}.js").read_text() for i in R if (run / "carts" / f"{i}.js").exists()}
    games = []
    for k in W["dreamed"] + W["crossed"] + W["ours"]:
        r, s = R[k["world"]], src[k["world"]]; shelf = {"seed": "ours", "rule": "crossed"}.get(r["op"], "dreamed")
        got = node(PLAY, [{"src": s, "tape": r["tapes"][0]}])[0]
        best = max(got["blind"], key=lambda b: got["blind"][b]["points"] - 5 * got["blind"][b]["lost"])
        new = {}
        if shelf == "dreamed":                                     # the model's rule in words, and the lines it wrote for it
            old, mine = src[r["parents"][0]].splitlines()[1:], s.splitlines()[1:]
            lines = [x.strip() for op, _, _, j1, j2 in difflib.SequenceMatcher(None, old, mine, autojunk=False).get_opcodes() if op != "equal" for x in mine[j1:j2] if x.strip() and not x.strip().startswith("//")]
            new = {"rule": k.get("rule") or r["rule"], "wrote": "\n".join(lines), "does": k["does"]}
        games.append({"id": k["world"], "cart": k["world"], "shelf": shelf, **new, **{q: k.get(q, "") for q in ("name", "about", "keys", "made")}, "short": k.get("short") or f"“{new['rule']}”", "seed": got["seed"], "src": s, "tape": got["tape"],
                      "good": wins(got["good"]), "rival": wins(got["blind"][best]), "rname": BLIND[best], "knobs": knobs(s, r), "diff": marked([src[p] for p in r["parents"]], s) if shelf == "dreamed" else ""})
    kids = [r for r in R.values() if r["op"] != "seed"]; table = ""
    for op, what in (("scratch", "Just ask for a new one"), ("change", "Rewrite one piece of a world"), ("idea", "Think of a new one, rewrite two or three pieces to fit"), ("swap", "Swap pieces of two at random"),
                     ("rule", "One’s player, another’s things and goal: no model"), ("cross", "The same, then the model goes over it"), ("twist", "A cross that works, and one new rule by the model")):
        q = [r for r in kids if r["op"] == op]
        if q: table += f'<tr><td>{what}</td><td>{len(q)}</td><td>{sum(1 for r in q if r.get("runs"))}</td><td>{sum(1 for r in q if r.get("solvable"))}</td></tr>'
    table = '<table class="tab"><thead><tr><th>how to make a world</th><th>tries</th><th>run</th><th>can be won</th></tr></thead><tbody>' + table + "</tbody></table>"
    rules = json.loads((PARTS / "worlds_rules.json").read_text()); every = ""      # every rule that could be read: its words, its code, and what that does
    for key, what in (("yes", "Does what it says"), ("near", "Comes close"), ("no", "Does something else")):
        q = [r for r in rules if r["verdict"] == key]
        every += f'<h3>{what}: {len(q)}</h3><ul class="said">' + "".join(f'<li><q>{html.escape(r["rule"])}</q><code>{html.escape(chr(10).join(r["wrote"]))}</code><span>{html.escape(r["does"])}</span></li>' for r in q) + "</ul>"
    lf = run / "learn.json"; learned = {i: v.get("learns") is True for i, v in json.loads(lf.read_text()).items()} if lf.exists() else {}
    ran = [r for r in kids if r.get("runs")]; rule = [r for r in kids if r["op"] == "rule"]; tried = [r for r in rule if r["id"] in learned]
    new = [r for r in kids if r["op"] == "twist" and r.get("solvable") and r["id"] in learned]
    fill = {"{{table}}": table, "{{rran}}": sum(1 for r in rule if r.get("runs")), "{{rwin}}": sum(1 for r in rule if r.get("solvable")), "{{cn}}": len(tried), "{{clearn}}": sum(learned[r["id"]] for r in tried), "{{tn}}": len(new), "{{tlearn}}": sum(learned[r["id"]] for r in new), "{{verdict}}": W.get("verdict", ""), "{{every}}": f"<details><summary>See all {len(rules)}: its words, its code, what the code does</summary>{every}</details>"}
    print("all:", len(kids), "tries,", len(ran), "run,", sum(1 for r in ran if r.get("solvable")), "can be won,", sum(1 for r in ran if r.get("exact")), "exact"); body = (PARTS / "worlds_body.html").read_text()
    if not W["dreamed"]: fill["{{table}}"] = "<p><b>It is dreaming right now.</b> The results go here.</p>"; body = body[body.index("</section>") + 11:]   # a draft before the run is done
    print("not trained yet:", [k["world"] for k in W["dreamed"] + W["crossed"] + W["ours"] if k["world"] not in learned], "| the agent learned", [k["world"] for k in W["dreamed"] + W["crossed"] + W["ours"] if learned.get(k["world"])])
    for k, v in fill.items(): body = body.replace(k, str(v))
    print({k.strip("{}"): v for k, v in fill.items() if k not in ("{{table}}", "{{every}}")})
    page("worlds.html", {"games": games, "grid": grid({k["world"]: k["name"] for k in W["ours"]}, R, src)}, {"/*LEDE*/": W["lede"], "/*BODY*/": body})


if a.worlds:
    worlds()
else:
    arcade()
