"""Agent: Plover (Claude Code) · 2026-12-23 · Does a learning agent agree with play.js? 30 dreamed carts that passed and 30 that failed, drawn at random
(seed 1) from both runs. carts/learn.js trains one small network in each: 40 generations, about 3,840 games.
Written before the run:
  L1  it learns (beats the best blind player on all three test dice) in at least half of the 30 that passed
  L2  it learns in at most 3 of the 30 that failed
"""
import json, random, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; R = ROOT / "runs"; S = [d for d in map(json.loads, (ROOT / "scripts/carts/arcade_scores.jsonl").open()) if d.get("ok") and d["id"][0] == "g" and d["id"][1:3].isdigit()]
rng = random.Random(1); jobs = [(g, d["run"], d["id"]) for g in (True, False) for d in rng.sample(sorted((d for d in S if d["game"] == g), key=lambda d: (d["run"], d["id"])), 30)]; rng.shuffle(jobs)
out, lock = R / "carts-agents" / "learncheck.jsonl", threading.Lock(); out.parent.mkdir(exist_ok=True); out.write_text("")
def one(j):
    g, run, i = j
    try: r = json.loads(subprocess.run(["nice", "-n", "15", "node", str(ROOT / "carts/learn.js"), str(R / run / "carts" / f"{i}.js")], capture_output=True, text=True, timeout=900).stdout)
    except Exception as e: r = {"learns": None, "error": str(e)[:100]}
    with lock, out.open("a") as f: f.write(json.dumps({"run": run, "id": i, "game": g, **{k: r.get(k) for k in ("learns", "agent", "ahead", "error")}, "curve": (r.get("curve") or [])[::4]}) + "\n")
with ThreadPoolExecutor(3) as ex: list(ex.map(one, jobs))
D = [json.loads(l) for l in out.open()]
for g in (True, False): q = [d for d in D if d["game"] == g]; print("passed" if g else "failed", len(q), "learned", sum(bool(d["learns"]) for d in q), "no answer", sum(d["learns"] is None for d in q))
