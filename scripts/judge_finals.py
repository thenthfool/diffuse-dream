"""Agent: Plover (Claude Code) · 2026-12-01

Score the start and final text of every run with judge files, after the fact (the judges never
enter the loss or the gate). Reasoned scoring: the judge writes its analysis, then the score.

  python3 scripts/judge_finals.py --runs 'runs/g13-dz-*' --judge a.md,b.md --out runs/g13-judged.json
"""
import argparse, glob, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dream.overseer import JUDGE, Overseer

ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True, help="glob of run folders")
ap.add_argument("--judge", required=True, help="judge .md files, comma list")
ap.add_argument("--judge-model", default=JUDGE)
ap.add_argument("--out", required=True)
ap.add_argument("--limit", type=int, default=0, help="score only the first N envelopes (smoke)")
a = ap.parse_args()
judges = {Path(f).stem: Path(f).read_text() for f in a.judge.split(",") if f}
ov = Overseer("watch", model_id=a.judge_model)
out = json.loads(Path(a.out).read_text()) if Path(a.out).exists() else []
done = {(r["run"], r["arm"], r["seed"], r["which"]) for r in out}
n = 0
for d in sorted(glob.glob(a.runs)):
    f = Path(d) / "envelopes.jsonl"
    if not f.exists():
        continue
    for line in f.read_text().splitlines():
        r = json.loads(line)
        frames = r["dream"]["frames"]
        for which, text in (("start", frames[0]["text"]), ("final", frames[-1]["text"])):
            key = (Path(d).name, r["arm"], r["seed"], which)
            if key in done:
                continue
            each = {}
            for name, md in judges.items():
                sc, why = ov.prm_reasoned(text, md)
                each[name] = {"score": round(sc, 3), "analysis": why}
            out.append({"run": key[0], "arm": key[1], "seed": key[2], "which": which, "judges": each,
                        "mean": round(sum(v["score"] for v in each.values()) / len(each), 3)})
            Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False))
            print(key, out[-1]["mean"], flush=True)
        n += 1
        if a.limit and n >= a.limit:
            sys.exit(0)
