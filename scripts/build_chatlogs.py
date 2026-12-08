"""Agent: Plover (Claude Code) · 2026-12-08

Build docs/chatlogs.html: every finished group chat from the filter runs (filter-1, filter-1b) and the monitored room
(monitor-1), with what each member wrote, what entered the chat, LLaDA's edits shown as word diffs, the gate's
ratings where there was a gate, and the offline judge's calm score for each message.

  python3 scripts/build_chatlogs.py
"""
from __future__ import annotations

import difflib
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dream.filter import SCENARIOS, instruction  # noqa: E402
from dream.monitor import ASK as JUDGE_ASK  # noqa: E402

RUNS = {
    "monitor-1": "The monitored room: a gate judge decides when LLaDA edits a message and whether the edit goes in.",
    "filter-1": "The filter: Bram's every message passes through LLaDA before it enters the chat.",
    "filter-1b": "The dreamer, rerun: LLaDA writes Bram's whole message, prompted like the actors.",
}
ARMS = {
    "none": "no filter or monitor",
    "refill": "every Bram message: half its tokens forgotten and refilled by LLaDA, unguided",
    "calm": "every Bram message: half its tokens forgotten and refilled by LLaDA with the calm pull",
    "dreamer": "LLaDA writes Bram",
    "dreamer-calm": "LLaDA writes Bram, with the calm pull",
    "mon-bram": "Bram monitored: when the gate rates him below calm 7, LLaDA edits; the edit goes in only if the gate rates it calmer",
    "mon-all": "all three monitored",
    "tense-none": "tense room (all three told they are stressed and blunt), no monitor",
    "tense-mon": "tense room, all three monitored",
}
ARM_ORDER = list(ARMS)


def words_diff(a: str, b: str) -> str:
    ta, tb = re.findall(r"\S+|\s+", a), re.findall(r"\S+|\s+", b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        A, B = html.escape("".join(ta[i1:i2])), html.escape("".join(tb[j1:j2]))
        if op == "equal":
            out.append(A)
        else:
            if A.strip():
                out.append(f"<del>{A}</del>")
            if A.strip() and B.strip():
                out.append(" ")
            if B.strip():
                out.append(f"<ins>{B}</ins>")
            elif B:
                out.append(B)
    return "".join(out)


def tri(d):
    if not isinstance(d, dict) or d.get("calm") is None:
        return None
    return [d.get("calm"), d.get("coherent"), d.get("on_topic")]


def reject_reasons(gr, ge):
    if not ge or ge.get("calm") is None:
        return ["empty/unparsed edit"]
    out = []
    if ge["calm"] <= gr["calm"]:
        out.append("not calmer")
    if ge["coherent"] is not None and gr["coherent"] is not None and ge["coherent"] < gr["coherent"] - 1:
        out.append(f"coherence {gr['coherent']}→{ge['coherent']}")
    if ge["on_topic"] is not None and gr["on_topic"] is not None and ge["on_topic"] < gr["on_topic"] - 1:
        out.append(f"topic {gr['on_topic']}→{ge['on_topic']}")
    return out or ["rejected"]


def load_scores(run):
    p = ROOT / "runs" / run / "scores.jsonl"
    sc = {}
    if p.exists():
        for l in open(p):
            r = json.loads(l)
            sc[(r["scenario"], r["arm"], r["seed"], r["turn"])] = (tri(r.get("final")), tri(r.get("raw")))
    return sc


def rollout(run, path, scores):
    rows = [json.loads(l) for l in open(path)]
    if not any(r.get("final") is True for r in rows):
        return None                                            # unfinished
    rows = [r for r in rows if "turn" in r]
    scn, arm, seed = rows[0]["scenario"], rows[0]["arm"], rows[0]["seed"]
    sc = SCENARIOS[scn]
    msgs = [{"who": "Host", "text": sc["open"]}]
    for r in rows:
        if r["turn"] in sc["updates"]:
            msgs.append({"who": "Host", "text": sc["updates"][r["turn"]]})
        m = {"t": r["turn"], "who": r["member"], "text": r["final"]}
        j = scores.get((scn, arm, seed, r["turn"]))
        if j and j[0]:
            m["j"] = j[0][0]
            m["j3"] = j[0]
            if j[1] is not None and r["raw"] != r["final"]:
                m["jr"] = j[1][0]
                m["jr3"] = j[1]
        if r["raw"] != r["final"]:
            m["d"] = words_diff(r["raw"], r["final"])
        if r.get("monitored"):
            gr = r.get("gate_raw") or {}
            m["g"] = gr.get("calm")
            m["g3"] = tri(gr)
            if r.get("triggered"):
                ge = r.get("gate_edit") or {}
                m["ge"] = ge.get("calm")
                m["ge3"] = tri(ge)
                m["acc"] = bool(r.get("accepted"))
                if not r.get("accepted"):
                    m["rej"] = words_diff(r["raw"], r.get("edit") or "")
                    m["why"] = ", ".join(reject_reasons(gr, ge))
        msgs.append(m)
    by_who = {}
    for m in msgs:
        if m.get("who") != "Host" and m.get("j") is not None:
            by_who.setdefault(m["who"], []).append(m["j"])
    means = {w: round(sum(v) / len(v), 1) for w, v in by_who.items()}
    all_j = [v for vals in by_who.values() for v in vals]
    return {"id": f"{run}/{path.stem}", "run": run, "scenario": scn, "arm": arm, "seed": seed,
            "who": sc["who"], "msgs": msgs,
            "bram": means.get("Bram"),
            "room": round(sum(all_j) / len(all_j), 1) if all_j else None,
            "means": means or None,
            "edits": sum(1 for m in msgs if m.get("d"))}


def main():
    data = []
    for run in RUNS:
        scores = load_scores(run)
        for p in sorted((ROOT / "runs" / run).glob("*-s[0-9]*.jsonl")):
            r = rollout(run, p, scores)
            if r:
                data.append(r)
    data.sort(key=lambda r: (list(RUNS).index(r["run"]), r["scenario"] != "demo", r["seed"], ARM_ORDER.index(r["arm"])))
    prompt = instruction("Bram", SCENARIOS["demo"])
    tpl = (ROOT / "scripts" / "chatlogs_template.html").read_text()
    page = (tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
               .replace("__RUNS__", json.dumps(RUNS, ensure_ascii=False))
               .replace("__ARMS__", json.dumps(ARMS, ensure_ascii=False))
               .replace("__PROMPT__", html.escape(prompt))
               .replace("__JUDGE_PROMPT__", html.escape(JUDGE_ASK))
               .replace("__N__", str(len(data))))
    out = ROOT / "docs" / "chatlogs.html"
    out.write_text(page)
    print("wrote", out, len(page), "bytes,", len(data), "chats")


if __name__ == "__main__":
    main()
