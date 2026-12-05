"""Agent: Plover (Claude Code) · 2026-12-02

Build the Dreamland journal (the most recent dreams) from local runs.

  python3 scripts/dreamland/build.py [--worlds DIR] [--artifact-out FILE]

Writes docs/dreamland.html, docs/dreamland-longsit.json and docs/dreamland-porch.json for the public site. With --artifact-out, also writes
a body-only copy (no doctype; it fetches longsit.json beside itself) for a claude.ai artifact. Reads
runs/longsit-1, runs/g13-dz-*, runs/g13-blind (Plover's blind key and marks), runs/katamari/dreamland,
runs/g14-*, runs/contrast-check.json. Never reads the chant runs or the katamari's root-text items beyond day 0.
"""
import argparse, json, re, statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "runs"


def clean(t):
    return re.sub(r"\n{3,}", "\n\n", t.replace("�", "")).strip()


def gather(worlds):
    sit = {}
    for name in ("kitchen", "falling", "lying_awake", "empty"):
        rows = [json.loads(l) for l in open(R / f"longsit-1/{name}.jsonl")]
        fp = next((r for r in rows if r.get("fixed_point")), None)
        rows = [r for r in rows if "text" in r]
        sit[name] = {"rounds": rows[-1]["round"], "fixed": fp["round"] if fp else None,
                     "ppl": [min(r["ppl"], 60) for r in rows], "d2": [r["distinct2"] for r in rows],
                     "frames": {r["round"]: clean(r["text"]) for r in rows if r["round"] % 5 == 0 or r["round"] in (-1, rows[-1]["round"])}}

    def load(run):
        out = {}
        for l in open(R / run / "envelopes.jsonl"):
            d = json.loads(l)["dream"]
            out.setdefault(d["seed_index"], []).append(d)
        return out
    runs = ["g13-dz-none"] + [f"g13-dz-l{L}" for L in (1, 2, 3, 4, 6)]
    data = {r: load(r) for r in runs}
    g13 = {"streams": ["email & bug", "lying awake", "grant"], "lams": [0, 1, 2, 3, 4, 6], "loss": [], "ppl": [],
           "seeds": json.load(open(ROOT / "dream/goals/dzogchen.json"))["seeds"]}
    for s in range(3):
        g13["loss"].append([round(st.mean(d["final"]["loss_goal"] for d in data[r][s]), 4) for r in runs])
        g13["ppl"].append([round(st.mean(d["final"]["ppl"] for d in data[r][s]), 1) for r in runs])
    key = json.load(open(R / "g13-blind/blind_key.json"))
    yes = set((R / "g13-blind/blind_marks.txt").read_text().split())
    g13["blind"] = [{"id": k["id"], "stream": k["stream"], "label": k["label"], "text": clean(k["text"]), "plain": k["id"] in yes}
                    for k in sorted(key, key=lambda k: k["id"])]

    home = R / "katamari/dreamland"
    days = []
    for f in sorted((home / "days").glob("*.json")):
        d = json.load(open(f))
        days.append({"day": d["day"], "stuck": len(d["stuck"]), "too_big": len(d["too_big"]), "size": d["size"], "reach": d["reach"],
                     "door": d.get("door"),
                     "night": [{"round": n["round"], "ppl": n["ppl"], "ok": n["accepted"], "text": clean(n["text"])} for n in d["night"]],
                     "items": [{"text": clean(i["text"])[:140]} for i in d["stuck"]] if d["day"] == 0 else [],
                     # only the 'dreams' world's waiting passages are shown (the sleep world is unpublished text)
                     "waiting": [clean(t["text"])[:90] for t in d["too_big"]] if d.get("door") in ("dreams",) or
                                all(t["text"].startswith("I dreamed I was falling") for t in d["too_big"]) else [],
                     "hall": [{"world": h["world"], "novelty": h["novelty"]} for h in d.get("hall", [])]})
    doors = json.load(open(home / "doors.json")) if (home / "doors.json").exists() else None
    if worlds:
        counts = {f.stem: len([p for p in f.read_text().split("\n\n") if p.strip()]) for f in sorted(Path(worlds).glob("*.txt"))}
    elif doors:
        counts = {w: len(v) for w, v in doors["left"].items()}
    else:
        counts = {}
    kat = {"days": days, "worlds": counts, "doors": doors["visits"] if doors else []}

    g14 = {}
    for arm in ("none", "toward", "contrast", "anchor"):
        p = R / f"g14-{arm}/envelopes.jsonl"
        if p.exists():
            g14[arm] = []
            for l in open(p):
                e = json.loads(l); d = e["dream"]
                g14[arm].append({"stream": d["seed_index"], "seed": e["seed"], "text": clean(d["frames"][-1]["text"]),
                                 **{k: d["final"].get(k) for k in ("loss_goal", "ppl", "proj", "same", "kept")}})
    bk = R / "g14-blind/blind_key.json"
    if bk.exists():
        yes = set((R / "g14-blind/blind_marks.txt").read_text().split())
        for it in json.load(open(bk)):
            for r in g14.get(it["label"], []):
                if r["stream"] == it["stream"] and r["seed"] == it["seed"]:
                    r["plain"] = it["id"] in yes
    cc = json.load(open(R / "contrast-check.json")) if (R / "contrast-check.json").exists() else None
    if cc:
        cc = {k: v for k, v in cc.items() if k not in ("grid13", "blind_marks")}
    lab = None
    lp = R / "labyrinth-1/labyrinth.jsonl"
    if lp.exists():
        rows = [json.loads(l) for l in open(lp)]
        fin = {(r["arm"], r["seed"]) for r in rows if r.get("final")}
        trials = []
        for arm, seed in sorted(fin, key=lambda k: (k[1], k[0])):
            t = [r for r in rows if r.get("arm") == arm and r.get("seed") == seed and "text" in r]
            ve = [r for r in t if r["phase"] == "visit"][-1]
            trials.append({"arm": arm, "seed": seed, "falling": [r["falling"] for r in t],
                           "visit": {"state": ve["state"], "text": clean(ve["text"])},
                           "after": {"state": t[-1]["state"], "text": clean(t[-1]["text"])}})
        feat = [r for r in rows if r.get("arm") == "loopmask" and r.get("seed") == 0 and "text" in r]
        frames = [{"round": r["round"], "phase": r["phase"], "state": r["state"], "text": clean(r["text"])}
                  for r in feat if r["round"] in (9, 10, 11, 13, 20, 30, 59)]
        lab = {"trials": trials, "featured": frames, "of": 21}
    return sit, {"g13": g13, "kat": kat, "g14": g14, "contrast": cc, "lab": lab}


def matrix():
    """The porch matrix and the tide, round by round, for the sit tiles (placeholders for what has not run)."""
    out = {"porch": {}, "tide": {}}
    for name, path, key, extra in (("porch", R / "porch-1/porch.jsonl", "seed", lambda r: r["you"] + r["we"]),
                                   ("tide", R / "tide-1/tide.jsonl", "start", lambda r: r["frac"])):
        if not path.exists():
            continue
        for r in map(json.loads, open(path)):
            k = f"{r[key]}|{r['arm']}|{r['sample']}"
            d = out[name].setdefault(k, {"done": False, "rows": []})
            if r.get("final"):
                d["done"] = True
            else:
                d["rows"].append([clean(r["text"]), r["distinct2"], extra(r)])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", default="")
    ap.add_argument("--artifact-out", default="")
    a = ap.parse_args()
    sit, small = gather(a.worlds)
    tpl = (Path(__file__).parent / "template.html").read_text()
    js = "window.DREAMS = " + json.dumps(small, ensure_ascii=False).replace("</", "<\\/") + ";"
    body = tpl.replace("/*DATA*/", js)
    docs = ROOT / "docs"
    (docs / "dreamland-longsit.json").write_text(json.dumps(sit, ensure_ascii=False))
    mx = matrix()
    (docs / "dreamland-porch.json").write_text(json.dumps(mx, ensure_ascii=False))
    head = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            '<style>html{color-scheme:light dark}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>\n')
    pub = body.replace("/*LONGSIT*/", "dreamland-longsit.json").replace("/*PORCH*/", "dreamland-porch.json")
    i = pub.index("</style>") + len("</style>")
    (docs / "dreamland.html").write_text(head + pub[:i] + "\n</head>\n<body>\n" + pub[i:] + "\n</body>\n</html>\n")
    if a.artifact_out:
        out = Path(a.artifact_out)
        out.write_text(body.replace("/*LONGSIT*/", "longsit.json").replace("/*PORCH*/", "porch.json"))
        (out.parent / "porch.json").write_text(json.dumps(mx, ensure_ascii=False))
        (out.parent / "longsit.json").write_text(json.dumps(sit, ensure_ascii=False))
    import subprocess, sys
    subprocess.run([sys.executable, str(Path(__file__).parent / "split.py")], check=True)
    print("docs/dreamland.html", (docs / "dreamland.html").stat().st_size, "g14 arms", list(small["g14"]), "door visits", len(small["kat"]["doors"]))


if __name__ == "__main__":
    main()
