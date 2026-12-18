"""Agent: Plover (Claude Code) · 2026-12-13 · writes docs/long-sit-night<n>.json and docs/long-sit-nights.json

The data behind the "Watch the night" player on docs/long-sit.html: one file per night of long sits (dream/sit.py).
Every fifth round is kept as a frame (plus the start and the last round), with every round's perplexity and variety
(distinct word pairs). A night that is still running is exported as far as it has got. Run again as rounds land.
docs/long-sit-nights.json lists the nights the player shows; it opens on the newest one (Josh, 2026-12-14: "I want
to see the most recent sit in general, I think it's fun to keep doing more of these"). A night is listed once it has
MIN_LIST rounds, so a sit that has only just started does not take over the page. To add a night, add it to NIGHTS.
Night 3 (dream/sit3.py) runs 40 chains; the player shows seed 0 of each start and erasing rule, and carries each
perplexity forward between its measurements (every 5 rounds).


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
                             "on the present: “Yesterday and tomorrow are gone. There is only the present moment.”"),
        ("good_news", "Good news", "Does not sink. The test is gone by round 23 and the day goes on without it. By round 500 the "
                                       "speaker is a child after homework, playing with friends and buying ice cream for everyone, "
                                       "and stays there."),
        ("quarrel", "Quarrel", "A loop all night: the same argument about what was promised, while the promise drifts from "
                                 "home by eight to back tomorrow, here next week, there on time. Nobody escalates; nobody gives in."),
        ("recipe", "Recipe", "Stays a recipe for 1,000 rounds while the ingredient wanders (garlic, celeriac, parsnips, "
                               "potatoes) and ends as the most generic version: “cook some vegetables”. The night’s lowest "
                               "perplexity."),
        ("letter", "Letter", "Loses the train, the flooded fields and Ana within 200 rounds, and becomes a stranger "
                               "introducing themself: Anna, then Nika (“I’m a human”), Catwoman, and finally Jodie, 18."),
        ("hope", "Hope", "Dickinson’s poem holds for about 200 rounds, then wears down to its refrain, “It sings a tune "
                           "without any words”, said again and again. Close to a loop, but it never quite freezes."),
    ]},
    3: {"run": "longsit-3", "label": "Night 3", "when": "14–15 December 2026", "format": "sit3", "dreams": [
        (f"{start}-{rule}-s0", f"{name} · {rule}", note + (
            " Settled rule: each round erases the quarter LLaDA finds least likely, as on nights 1–2." if rule == "settled"
            else " Random rule: each round erases a random quarter.") + " First of four runs.")
        for start, rule, name, note in [
            ("lying_awake", "settled", "Lying awake", "Night 1’s sinking passage, and this time it does not sink. The meeting is gone by round 21, "
                "but the voice goes on replaying something, “over and over again”, puzzled rather than hopeless."),
            ("lying_awake", "random", "Lying awake", "The worry keeps finding new causes: a demanding boss, a starving cat, a crying sister, then a "
                "thirsty cat. All the way through it ends on “What should I do?”"),
            ("good_news", "settled", "Good news", "The test is gone by round 7 and the parking lot by round 71. What is left is one good day, long ago: "
                "“I haven’t felt that good about myself since.”"),
            ("good_news", "random", "Good news", "Content note: the model’s first words mention suicide, which is gone by round 9. It settles into a visit "
                "to a relative who is glad of the company: a grandmother, an aunt, then just “she”."),
            ("quarrel", "settled", "Quarrel", "A loop, as on Night 2. The argument moves from the promise to its wording: who told whom to say “I won’t "
                "be home by eight”."),
            ("quarrel", "random", "Quarrel", "The accusations wear away. By the end nobody is arguing, and the voices only repeat that it is time to go home."),
            ("recipe", "settled", "Recipe", "Garlic in boiling water for all 300 rounds. Pasta joins at round 211 and makes it a meal."),
            ("recipe", "random", "Recipe", "Still a recipe, but not the same one: garlic, then potatoes, onion soup, carrots, and at last onions and potatoes."),
            ("empty", "settled", "Empty", "Started from nothing and wrote a chemistry exercise in Chinese: what do hydrogen and chlorine make? It "
                "reworded the question and its answer for 300 rounds."),
            ("empty", "random", "Empty", "Started from nothing and wrote a Chinese assistant’s greeting, happy to help, with three questions about your "
                "problem. It reworded them for 300 rounds.")]]},
}
MIN_LIST = 20


def clean(t):
    return re.sub(r"\n{3,}", "\n\n", t.replace("�", "")).strip()


def night(n, spec):
    d = R / spec["run"]
    if not d.exists():
        return None
    start = json.loads((d / "run-start.json").read_text())
    args = start["args"]
    if isinstance(args, str):           # sit3 stores its args as a repr string
        import ast
        args = ast.literal_eval(args)
    end = d / "run-end.json"
    finished = end.exists()
    rounds = json.loads(end.read_text())["last_round"] + 1 if finished else args["rounds"]
    out = {"label": spec["label"], "when": spec["when"], "run": spec["run"], "rounds": rounds,
           "renoise": args["renoise"], "order": [], "dreams": {}}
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
        done = fp is not None or finished or last >= rounds - 1
        ppl, prev = [], None
        for r in rows:                  # sit3 measures every 5 rounds: carry the last value forward
            prev = r["ppl"] if r.get("ppl") is not None else prev
            ppl.append(prev if prev is not None else 0.0)
        out["order"].append(key)
        out["dreams"][key] = {
            "name": name, "note": note, "started": True, "last": last, "done": done,
            "fixed": fp["round"] - fp.get("still_rounds", 0) if fp else None,
            "ppl": [round(v, 2) for v in ppl], "d2": [r["distinct2"] for r in rows],
            "frames": {r["round"]: clean(r["text"]) for r in rows if r["round"] % 5 == 0 or r["round"] in (-1, last)}}
    return out


def night3_results():
    """Every one of night 3's 40 chains in one line each: perplexity at the start and end, and the blind judge's scores."""
    import statistics as st
    d = R / "longsit-3"
    if not (d / "scores.jsonl").exists():
        return
    scores = [json.loads(l) for l in (d / "scores.jsonl").read_text().splitlines()]
    out = {}
    for f in sorted(d.glob("*-s?.jsonl")):
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        last, mine = rows[-1]["round"], sorted((s for s in scores if s["chain"] == f.stem), key=lambda s: s["round"])
        out[f.stem] = {"ppl_start": round(rows[0]["ppl"], 2),
                       "ppl_end": round(st.median(r["ppl"] for r in rows if r["round"] > last - 50 and r.get("ppl") is not None), 2),
                       "froze": any(r.get("frozen_since") is not None for r in rows),
                       "scored_rounds": [s["round"] for s in mine], "mood": [s["mood"] for s in mine],
                       "topic_end": mine[-1]["topic"], "last_text": clean(rows[-1]["text"])}
    p = ROOT / "docs/long-sit-night3-results.json"
    p.write_text("{\n" + ",\n".join(f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False)}" for k, v in out.items()) + "\n}\n")
    print(f"wrote {p.relative_to(ROOT)} ({p.stat().st_size:,} bytes), {len(out)} chains")


def main():
    listed = []
    for n, spec in NIGHTS.items():
        o = night(n, spec)
        if o is None:
            print(f"night {n}: {spec['run']} not found")
            continue
        lasts = [v["last"] for v in o["dreams"].values() if v.get("started")]
        if not lasts or max(lasts) + 1 < MIN_LIST:
            print(f"night {n}: only {max(lasts) + 1 if lasts else 0} rounds so far; not listed yet (needs {MIN_LIST})")
            continue
        listed.append(n)
        p = ROOT / f"docs/long-sit-night{n}.json"
        p.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")))
        print(f"wrote {p.relative_to(ROOT)} ({p.stat().st_size:,} bytes): " +
              ", ".join(f"{k} {v.get('last', '-')}{' done' if v.get('done') else ''}" for k, v in o["dreams"].items()))
    (ROOT / "docs/long-sit-nights.json").write_text(json.dumps({"nights": listed}))
    night3_results()
    print("listed nights:", listed, "(the player opens on the last)")


if __name__ == "__main__":
    main()
