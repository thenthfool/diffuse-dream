"""Agent: Plover (Claude Code) · 2026-12-13 · writes docs/long-sit-night1.json and docs/long-sit-night2.json

The data behind the "Watch the night" player on docs/long-sit.html: one file per night of long sits (dream/sit.py).
Every fifth round is kept as a frame (plus the start and the last round), with every round's perplexity and variety
(distinct word pairs). A night that is still running is exported as far as it has got. Run again as rounds land:

  python3 scripts/longsit_json.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "runs"

NIGHTS = {
    1: {"run": "longsit-1", "label": "Night 1", "when": "2 December 2026", "dreams": [
        ("kitchen", "Kitchen", "Wanders the house, from breakfast to a porch to a couch, but the radio plays in all 1,001 "
                               "rounds, and every round asks the reader a question."),
        ("falling", "Falling", "Already a loop after the first fill: one sentence said nine times. Stopped changing at "
                               "round 62; the sit ended at 112."),
        ("lying_awake", "Lying awake", "The only one that travels, and it goes down: fear, then “I'm done. My life is "
                                       "over” by round 150. Its perplexity falls from 17.8 to 7.8 as it sinks."),
        ("empty", "Empty", "Started from nothing and wrote 750 variants of one Chinese self-introduction: “I am an AI "
                           "assistant, I can help you with writing, translation, answering questions…”"),
    ]},
    2: {"run": "longsit-2", "label": "Night 2", "when": "13 December 2026", "dreams": [
        ("rest", "Rest", "Stays about the mind for all 1,000 rounds, but turns from an instruction to sit into a teaching "
                             "on the present: “Yesterday and tomorrow are not here. Only the present is here.” Perplexity "
                             "11.5 → 8.0."),
        ("good_news", "Good news", "Does not sink. The test is gone by round 23 and the day goes on without it: a sunset, a "
                                       "friend, a park. By round 185 the speaker is a child after homework, buying ice cream for "
                                       "everyone. Perplexity 15.4 → 8.7."),
        ("quarrel", "Quarrel", "Through round 660, a loop: the same argument about what was promised, while the promise "
                                 "drifts (home by eight, back tomorrow, here on Monday). Nobody escalates; nobody gives in."),
        ("recipe", "Recipe", "A recipe: procedure, with little room to wander."),
        ("letter", "Letter", "A letter from a train, to someone left behind."),
        ("hope", "Hope", "Emily Dickinson, “Hope is the thing with feathers” (public domain)."),
    ]},
}


def clean(t):
    return re.sub(r"\n{3,}", "\n\n", t.replace("�", "")).strip()


def night(n, spec):
    d = R / spec["run"]
    if not d.exists():
        return None
    start = json.loads((d / "run-start.json").read_text())
    out = {"label": spec["label"], "when": spec["when"], "run": spec["run"], "rounds": start["args"]["rounds"],
           "renoise": start["args"]["renoise"], "order": [], "dreams": {}}
    for key, name, note in spec["dreams"]:
        f = d / f"{key}.jsonl"
        if not f.exists():
            out["order"].append(key)
            out["dreams"][key] = {"name": name, "note": note, "started": False}
            continue
        raw = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        fp = next((r for r in raw if r.get("fixed_point")), None)
        rows = [r for r in raw if "text" in r]
        if not rows:
            continue
        last = rows[-1]["round"]
        done = fp is not None or last >= start["args"]["rounds"] - 1
        out["order"].append(key)
        out["dreams"][key] = {
            "name": name, "note": note, "started": True, "last": last, "done": done,
            "fixed": fp["round"] - fp.get("still_rounds", 0) if fp else None,
            "ppl": [round(r["ppl"], 2) for r in rows], "d2": [r["distinct2"] for r in rows],
            "frames": {r["round"]: clean(r["text"]) for r in rows if r["round"] % 5 == 0 or r["round"] in (-1, last)}}
    return out


def main():
    for n, spec in NIGHTS.items():
        o = night(n, spec)
        if o is None:
            print(f"night {n}: {spec['run']} not found")
            continue
        p = ROOT / f"docs/long-sit-night{n}.json"
        p.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")))
        print(f"wrote {p.relative_to(ROOT)} ({p.stat().st_size:,} bytes): " +
              ", ".join(f"{k} {v.get('last', '-')}{' done' if v.get('done') else ''}" for k, v in o["dreams"].items()))


if __name__ == "__main__":
    main()
