"""Agent: Plover (Claude Code) · 2026-12-03
Build the cart lineage browser from a dream.carts run.

  python3 scripts/carts/build.py --run-id carts-1 [--out docs/carts]

Writes <out>/index.html (template + data inline), <out>/console.js. For each cart: source, judge stats, thumbnails,
parents, the operation, a word diff against its first parent (dreamed words marked), and gene ancestry: for each
of the six functions, the seed whose same function it is closest to (difflib ratio) and how close.
"""
from __future__ import annotations

import argparse
import difflib
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0, str(ROOT))
from dream.carts import GENES, join_genes, merge_heads, split_genes  # noqa: E402


def word_diff(a, b):
    """b as HTML with the words not in a marked."""
    ta, tb = re.findall(r"\s+|\w+|[^\w\s]", a), re.findall(r"\s+|\w+|[^\w\s]", b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        seg = html.escape("".join(tb[j1:j2]))
        if op in ("replace", "insert") and seg.strip():
            out.append(f"<mark>{seg}</mark>")
        else:
            out.append(seg)
    return "".join(out)


def word_diff3(a, pre, b):
    """b as HTML: words the model wrote (in pre, not in a) marked, and words the tuner changed (in b, not in pre)
    marked as tuned."""
    tok = lambda x: re.findall(r"\s+|\w+(?:\.\d+)?|[^\w\s]", x)
    ta, tp, tb = tok(a), tok(pre), tok(b)
    model = [False] * len(tp)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tp, autojunk=False).get_opcodes():
        if op in ("replace", "insert"):
            for j in range(j1, j2):
                model[j] = True
    flags = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, tp, tb, autojunk=False).get_opcodes():
        flags += [("model" if model[i] else "") for i in range(i1, i2)] if op == "equal" else ["tuned"] * (j2 - j1)
    out, run, cur = [], [], None
    for t, f in zip(tb, flags):
        f = f if t.strip() else (cur or "")
        if f != cur and run:
            seg = html.escape("".join(run)); out.append(seg if not cur else f'<mark class="{cur}">{seg}</mark>' if cur == "tuned" else f"<mark>{seg}</mark>"); run = []
        cur = f; run.append(t)
    if run:
        seg = html.escape("".join(run)); out.append(seg if not cur else f'<mark class="{cur}">{seg}</mark>' if cur == "tuned" else f"<mark>{seg}</mark>")
    return "".join(out)


def before(r, src):
    """What the model was handed: the parent, or for a cross the splice of the two parents' functions."""
    par = r["parents"]
    if r["op"] == "cross" and len(par) == 2 and r.get("take"):
        ga, gb = split_genes(src[par[0]]), split_genes(src[par[1]])
        child = {"head": merge_heads(ga["head"], gb["head"])}
        for k, c in zip(GENES, r["take"]):
            child[k] = (ga if c == "a" else gb).get(k) or (gb if c == "a" else ga).get(k, "")
        return join_genes(child)
    return src[par[0]]


def rejudge(path):
    """Judge one cart again (the run's first judge can time out when the machine is busy)."""
    carts = ROOT / "carts"
    cmd = ["node", "--permission", f"--allow-fs-read={carts}/*", f"--allow-fs-read={path.parent.resolve()}/*", str(carts / "run.js"), str(path)]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
        return json.loads(next(l for l in out.splitlines() if l.startswith("{")))
    except Exception:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--runs-dir", default=str(ROOT / "runs"))
    ap.add_argument("--out", default=str(ROOT / "docs" / "carts"))
    ap.add_argument("--note", default="", help="a sentence shown under the intro")
    a = ap.parse_args(argv)
    run = Path(a.runs_dir) / a.run_id
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in (run / "lineage.jsonl").read_text().splitlines() if l.strip()]
    src = {r["id"]: (run / "carts" / f"{r['id']}.js").read_text() for r in rows}
    seeds = [r["id"] for r in rows if r["op"] == "seed"]
    seed_genes = {s: split_genes(src[s]) for s in seeds}
    sp_rows = [json.loads(l) for l in (run / "species.jsonl").read_text().splitlines() if l.strip()] if (run / "species.jsonl").exists() else []
    member = {i: sp for sp, m in (sp_rows[-1]["species"].items() if sp_rows else []) for i in m}
    nodes = []
    for r in rows:
        rep = json.loads((run / "carts" / f"{r['id']}.json").read_text()) if (run / "carts" / f"{r['id']}.json").exists() else {}
        rejudged = False
        if not r.get("ok") and "timed out" in ((r.get("error") or {}).get("message") or ""):
            again = rejudge(run / "carts" / f"{r['id']}.js")
            if again and again.get("ok"):
                rep, rejudged = again, True
                r = {**r, **{k: again.get(k) for k in ("ok", "alive", "still", "responds", "blank", "sig")}, "error": None,
                     "playable": again["responds"] >= 0.3 and again["still"] < 120 and again["blank"] < 0.5}
        g = split_genes(src[r["id"]])
        anc = {}
        for k in GENES:
            best = max(((difflib.SequenceMatcher(None, g.get(k, ""), seed_genes[s].get(k, ""), autojunk=False).ratio(), s) for s in seeds), default=(0, ""))
            anc[k] = [best[1], round(best[0], 2)]
        par = r.get("parents") or []
        nodes.append({
            "id": r["id"], "gen": r["gen"], "op": r["op"], "parents": par, "playable": r.get("playable", False), "ok": r.get("ok", False),
            "error": (r.get("error") or {}).get("message"), "errframe": (r.get("error") or {}).get("frame"),
            "gene": r.get("gene"), "scale": r.get("scale"), "take": r.get("take"),
            "alive": r.get("alive"), "still": r.get("still"), "responds": r.get("responds"),
            "thumbs": rep.get("thumbs", []), "rejudged": rejudged,
            "tune": r.get("tune"),
            "sp": member.get(r["id"]), "bred": r.get("species"), "xspecies": r.get("xspecies", False), "src": src[r["id"]], "anc": anc,
            "diff": (word_diff3(before(r, src), pre.read_text(), src[r["id"]]) if (pre := run / "carts" / f"{r['id']}.pre.js").exists()
                     else word_diff(before(r, src), src[r["id"]])) if par and par[0] in src else html.escape(src[r["id"]]),
        })
    species = None
    if sp_rows:
        last = sp_rows[-1]
        species = {"gen": last["gen"], "threshold": last["threshold"], "active": last.get("active", list(last["species"])),
                   "members": last["species"], "children": last["children"],
                   "history": [{"gen": x["gen"], "n": len(x["species"]), "active": len(x.get("active", x["species"])), "threshold": x["threshold"]} for x in sp_rows]}
    data = {"run": a.run_id, "note": a.note, "species": species, "seeds": seeds, "genes": GENES, "nodes": nodes}
    tpl = (ROOT / "scripts" / "carts" / "template.html").read_text()
    (out / "index.html").write_text(tpl.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    shutil.copy(ROOT / "carts" / "console.js", out / "console.js")
    print(out / "index.html", len(nodes), "carts,", sum(n["playable"] for n in nodes), "playable")


if __name__ == "__main__":
    main()
