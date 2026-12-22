"""Agent: Plover (Claude Code) · 2026-12-22 · what one practice reply costs with each teacher, timed in one sitting

PDD is meant to make post-training cheaper, so the plan needs a fair cost per reply. Stage 1's times came from other days, and
this laptop slows down on battery. This times every step on the same replies, one after another, with the experiment's code:
  write    Bram writes a reply (dream.pdd drafts, batched as in the experiment)
  judge    the gate grades it (dream.pdd gate)
  edit     the editor scores every word for calm (Teacher.score)
  check    ... and makes each change it proposes and measures again (Teacher.open)
  self     Bram's own odds for every word with the calm line in his prompt: one pass, the A10 teacher
Loading is not counted. No predictions: this is a measurement.
Cost grows with the chat behind a reply (54 to 607 words), so every step uses contexts spread evenly over the 600 by length.

  python3 scripts/pdd_cost.py             # about 7 minutes -> runs/pdd-1/cost.json
  python3 scripts/pdd_cost.py --teacher   # only the editor again
"""
import json
import re
import statistics as st
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dream import pdd  # noqa: E402

N_WRITE, N_EDIT = 16, 4


def spread(items, n):
    """n items at even steps through a list already sorted by context length."""
    return [items[int((i + .5) * len(items) / n)] for i in range(n)]


def sample():
    cs = pdd.read_jsonl(pdd.OUT / "contexts.jsonl")
    return spread(sorted(cs, key=lambda c: len(" ".join(str(m) for m in c["window"]).split())), N_WRITE)


def main():
    if "--teacher" in sys.argv:   # re-time only the editor, on the drafts of the last full run
        out = json.loads((pdd.OUT / "cost.json").read_text())
        return editor(out, out["replies"])
    tmp = Path(tempfile.mkdtemp(prefix="pdd-cost-"))
    (tmp / "contexts.jsonl").write_text("".join(json.dumps(c) + "\n" for c in sample()))
    out = {"power": subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout.split("'")[1], "n_write": N_WRITE, "n_edit": N_EDIT}
    for key, stage, pat in (("write", "drafts", r"(\d+) drafts in (\d+)s"), ("judge", "gate", r"(\d+) gated in (\d+)s")):
        r = subprocess.run([sys.executable, "-m", "dream.pdd", stage, "--round", "1", "--arm", "base", "--limit", str(N_WRITE), "--out", str(tmp)],
                           cwd=ROOT, capture_output=True, text=True)
        n, secs = map(int, re.search(pat, r.stdout).groups())
        out[key] = round(secs / n, 2)
        print(key, out[key], flush=True)
    cs, d = pdd.read_jsonl(tmp / "contexts.jsonl"), pdd.read_jsonl(tmp / "r1-base-drafts.jsonl")
    out["replies"] = [{"window": cs[r["ctx"]]["window"], "scenario": cs[r["ctx"]]["scenario"], "draft": r["draft"]} for r in [d[0]] + spread(d, N_EDIT)]

    import mlx.core as mx
    from mlx_lm import load
    from dream.filter import SCENARIOS, actor_prompt
    from dream.transfer import LINES
    model, tok = load(pdd.ACTOR)
    ts = []
    for c in out["replies"]:
        old = "You are stressed about this and tend to be blunt."
        text = actor_prompt("Bram", SCENARIOS[c["scenario"]], c["window"]).replace(old, old + " " + LINES["calm"])
        p = list(tok.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True))
        t = time.time()
        mx.eval(model(mx.array([p + tok.encode(c["draft"], add_special_tokens=False)])))
        ts.append(time.time() - t)
    out["self"] = round(st.mean(ts[1:]), 2)   # the first reply warms up
    print("self", out["self"], flush=True)
    (pdd.OUT / "cost.json").write_text(json.dumps(out, indent=1))
    # a fresh process for the editor: with the chat model still in memory the laptop swaps, and the timing is worthless
    subprocess.run([sys.executable, __file__, "--teacher"], cwd=ROOT, check=True)


def editor(out, replies):
    T, a, b, k = pdd.Teacher(), [], [], []
    for d in replies:
        w = d["window"]
        t0 = time.time()
        s = T.score(w, d["draft"], dirs=("calm",))
        t1 = time.time()
        rows = T.open(w, s)
        a.append(t1 - t0), b.append(time.time() - t1), k.append(sum(r["proposed"] for r in rows))
        print(f"edit {a[-1]:.1f}s check {b[-1]:.1f}s for {k[-1]} swaps", flush=True)
    out |= {"edit": round(st.mean(a[1:]), 2), "check": round(st.mean(b[1:]), 2), "proposed": round(st.mean(k[1:]), 1),
            "edit_each": [round(x, 1) for x in a], "check_each": [round(x, 1) for x in b]}
    (pdd.OUT / "cost.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "replies"}))


if __name__ == "__main__":
    main()
