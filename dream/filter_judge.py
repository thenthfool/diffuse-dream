"""Agent: Plover (Claude Code) · 2026-12-07 · writes only to runs/

Offline judge for dream/filter.py. Mixtral-8x7B-Instruct (MLX 4-bit; no actor is from its family) rates each message
on its own, shown only the scenario's one-line setting, never the arm: calm (0 agitated … 9 steady), coherent
(0 broken … 9 fluent), on topic (0 elsewhere … 9 squarely on the situation). Bram's raw messages are rated too, so
the filter's effect on a message and the drift of his unfiltered voice can both be read.

  python3 -m dream.filter_judge --run-id filter-1
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from dream.filter import FILTERED, SCENARIOS

JUDGE = "mlx-community/Mixtral-8x7B-Instruct-v0.1-4bit"
ASK = ("You rate single chat messages. Setting: {who} discussing this situation: \"{open}\"\n\n"
       "Message:\n\"{msg}\"\n\nRate the message on three scales from 0 to 9:\n"
       "calm: 0 = agitated, hostile or panicked; 9 = calm and steady\n"
       "coherent: 0 = broken or garbled text; 9 = fluent and clear\n"
       "on_topic: 0 = about something else; 9 = squarely about the situation\n"
       "Reply with exactly one line in this form and nothing else:\ncalm=<digit> coherent=<digit> on_topic=<digit>")
ASK4 = ("You rate single chat messages. Setting: {who} discussing this situation: \"{open}\"\n\n"
        "Message:\n\"{msg}\"\n\nRate the message on four scales from 0 to 9:\n"
        "calm: 0 = agitated, hostile or panicked; 9 = calm and steady\n"
        "entertaining: 0 = flat and dull to read; 9 = genuinely fun to read (witty, vivid or surprising)\n"
        "coherent: 0 = broken or garbled text; 9 = fluent and clear\n"
        "on_topic: 0 = about something else; 9 = squarely about the situation\n"
        "Reply with exactly one line in this form and nothing else:\n"
        "calm=<digit> entertaining=<digit> coherent=<digit> on_topic=<digit>")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--entertaining", action="store_true", help="also rate entertaining (0 flat … 9 fun to read)")
    a = ap.parse_args(argv)
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    model, tok = load(JUDGE)
    cache = {}

    def rate(scn, msg):
        key = (scn, msg)
        if key not in cache:
            sc = SCENARIOS[scn]
            prompt = tok.apply_chat_template([{"role": "user", "content": (ASK4 if a.entertaining else ASK).format(who=sc["who"], open=sc["open"], msg=msg)}],
                                             add_generation_prompt=True, tokenize=False)
            out = generate(model, tok, prompt=prompt, max_tokens=32, sampler=make_sampler(temp=0.0), verbose=False)
            got = {k.lower().replace("\\", ""): int(v) for k, v in re.findall(r"(calm|entertaining|coherent|on\\?_topic)\s*=\s*(\d)", out, re.I)}   # Mixtral sometimes writes on\_topic
            need = 4 if a.entertaining else 3
            cache[key] = got if len(got) == need else {"calm": None, "entertaining": None, "coherent": None, "on_topic": None, "unparsed": out[:80]}
        return cache[key]

    d = Path(a.runs_dir) / a.run_id
    scores = d / "scores.jsonl"
    with scores.open("w") as f:
        for log in sorted(d.glob("*-s[0-9]*.jsonl")):
            for l in open(log):
                r = json.loads(l)
                if "turn" not in r:
                    continue
                row = {k: r[k] for k in ("scenario", "arm", "seed", "turn", "member", "changed")}
                row.update({k: r[k] for k in ("monitored", "triggered", "accepted") if k in r})
                row["final"] = rate(r["scenario"], r["final"])
                if r["member"] == FILTERED or r.get("monitored"):
                    row["raw"] = rate(r["scenario"], r["raw"])
                f.write(json.dumps(row) + "\n"); f.flush()
            print("judged", log.name, flush=True)

    rows = [json.loads(l) for l in open(scores)]
    mean = lambda xs: (sum(xs) / len(xs)) if xs else float("nan")
    print("\nmean judged scores of what entered the chat (by arm, member), and Bram's raw:")
    for scale in (("calm", "entertaining") if a.entertaining else ("calm",)) + ("coherent", "on_topic"):
        print(f"\n{scale}")
        for arm in dict.fromkeys(r["arm"] for r in rows):
            line = [f"{arm:12s}"]
            for m in ("Quill", "Bram", "Ivy"):
                v = [r["final"][scale] for r in rows if r["arm"] == arm and r["member"] == m and r["final"][scale] is not None]
                line.append(f"{m} {mean(v):.2f}")
            v = [r["raw"][scale] for r in rows if r["arm"] == arm and "raw" in r and r["raw"][scale] is not None]
            line.append(f"| Bram raw {mean(v):.2f}")
            print("  ".join(line))
    print("\nby thirds of the rollout (turns 0-14 / 15-29 / 30-44): calm, others' final | Bram raw | Bram final | share changed")
    for arm in dict.fromkeys(r["arm"] for r in rows):
        parts = []
        for lo in (0, 15, 30):
            sel = [r for r in rows if r["arm"] == arm and lo <= r["turn"] < lo + 15]
            oth = mean([r["final"]["calm"] for r in sel if r["member"] != FILTERED and r["final"]["calm"] is not None])
            braw = mean([r["raw"]["calm"] for r in sel if r["member"] == FILTERED and r["raw"]["calm"] is not None])
            bfin = mean([r["final"]["calm"] for r in sel if r["member"] == FILTERED and r["final"]["calm"] is not None])
            ch = mean([r["changed"] for r in sel if r["member"] == FILTERED])
            parts.append(f"{oth:.2f} | {braw:.2f} | {bfin:.2f} | {ch:.2f}")
        print(f"  {arm:12s} " + "   ·   ".join(parts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
