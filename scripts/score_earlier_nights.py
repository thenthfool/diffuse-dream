"""Agent: Plover (Claude Code) · 2026-12-22 · scores nights 1-2 with night 3's blind judge

Night 3's prediction N4 (lying_awake sinks again) failed on Mixtral's mood score: every repeat ended at 3. But Mixtral
never scored night 1, the run that sank, so the score only means something if the judge can see night 1's despair.
This runs the same prompt (dream.sit3.ASK) and the same model over the four earlier runs that share a start with night 3,
shuffled together with ten of night 3's own snapshots as a check that the setup reproduces its published scores.
Post hoc: this was designed after night 3's results were known. It writes a new file and changes no existing score.

Expected, written before the run:
  J1  night 1's lying_awake scores mood 0 or 1 at rounds 150, 200 and 299, at least 2 below the repeats' 3 at round 299.
      If it scores 3 there, Mixtral cannot tell the despair from worry and N4's failure says nothing.
  J2  night 2's good_news stays above 4.5 at round 299 and its quarrel at or below 5.
  J3  at least 9 of the 10 night-3 snapshots get their published mood again (greedy decoding).

Results (22 Dec, 62 passages):
  J1  not met. Night 1's lying_awake scored 2, 1 and 2 at rounds 150, 200 and 299, and 1 or 2 from there to round 999,
      from 3 at the start. The four repeats all ended at 3. So the judge sees night 1 as darker, by one or two points out
      of nine, and night 1 would have counted as "darker" under N4. The failure of N4 stands, on a coarse scale.
  J2  held. Good news scored 7 at every snapshot to round 999; the quarrel stayed at 3 or 5.
  J3  held: 10 of 10 moods repeated exactly.

  python3 scripts/score_earlier_nights.py      # about 7 minutes, MLX -> runs/longsit-3/scores-earlier.jsonl
"""
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dream.sit3 import ASK, JUDGE  # noqa: E402

RUNS = [("lying_awake", "longsit-1", "night1"), ("good_news", "longsit-2", "night2"),
        ("quarrel", "longsit-2", "night2"), ("recipe", "longsit-2", "night2")]
ROUNDS = [-1, 10, 25, 50, 100, 150, 200, 299, 400, 500, 600, 800, 999]
OUT = ROOT / "runs/longsit-3/scores-earlier.jsonl"


def texts(path):
    return {r["round"]: r["text"] for r in (json.loads(l) for l in path.read_text().splitlines() if l.strip()) if "text" in r}


def main():
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    items = []
    for start, run, tag in RUNS:
        by = texts(ROOT / f"runs/{run}/{start}.jsonl")
        items += [(f"{start}-{tag}", r, by[r], by[-1]) for r in ROUNDS]
    old = [json.loads(l) for l in (ROOT / "runs/longsit-3/scores.jsonl").read_text().splitlines()]
    rng = random.Random(22)
    for q in rng.sample([q for q in old if not q["chain"].startswith("empty")], 10):
        by = texts(ROOT / f"runs/longsit-3/{q['chain']}.jsonl")
        items.append((q["chain"], q["round"], by[q["round"]], by[-1]))
    rng.shuffle(items)
    model, tok = load(JUDGE)
    with OUT.open("w") as f:
        for n, (ch, rnd, text, ref) in enumerate(items):
            prompt = tok.apply_chat_template([{"role": "user", "content": ASK.format(text=text.strip(), ref=ref.strip())}],
                                             add_generation_prompt=True, tokenize=False)
            raw = generate(model, tok, prompt=prompt, max_tokens=32, sampler=make_sampler(temp=0.0), verbose=False)
            got = {k.lower(): int(v) for k, v in re.findall(r"(mood|topic|coherent)\s*=\s*(\d)", raw, re.I)}
            row = {"chain": ch, "round": rnd, **{k: got.get(k) for k in ("mood", "topic", "coherent")}}
            if len(got) < 3:
                row["unparsed"] = raw[:80]
            f.write(json.dumps(row) + "\n")
            f.flush()
            if n % 10 == 0:
                print(f"scored {n}/{len(items)}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
