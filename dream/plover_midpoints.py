"""Agent: Plover (Claude Code) · 2026-12-12 · writes only to runs/plover-midpoints/

Two midpoints written on purpose by Plover (Claude), when Josh asked "tell me what you think is half way between Humpty
Dumpty and Jack and Jill" and between "Jabberwocky" and "The Goose and the Common", scored with the same judges as every
other method. Josh: "evaluate and publish".

Caveat, stated first: this is a self-evaluation. The poems were written after seeing the readout battery, the earlier
results and the judges' habits, so any advantage here is an upper bound on what "a model writing on purpose" does.
Found after the run: the nursery poem's first two lines are the opening of the second hand-written midpoint (from the
private chat, which Plover had read), so it is not independent of that comparator; the other six lines are Plover's.
Both poems are kept in runs/plover-midpoints/poems.json, out of the repo.

Nursery pair (judges as in dream/taskspace.py): Mixtral-8x7B readouts on the twelve-feature battery, against the midpoint
τ* from Mixtral's own readouts of the two rhymes; blind forced choice ("which candidate lies more naturally halfway?",
both orders, exactly 0.5 = a position-biased tie) against the task-space midpoints, the "just ask" midpoints and vibe-path
middles, the token-space midpoints (Schrödinger bridge, harmonic chain) and the two hand-written midpoints from a private
chat (scores only); Qwen2.5-7B perplexity.
Jabberwocky pair: no battery exists, so forced choice against the string and refill chains' middle texts (round 30,
seed 0, texts 3 and 4 of 6), the crossfade's middle, and two midpoints Gemma-2-9B writes when simply asked; perplexity.
dream/midpoint_probe.py adds LLaDA's pooled and W2 detour for both pairs.

Change of plan before any result (same day; Josh: "that's too slow, let's stick to the smaller poems"): the Jabberwocky
pair was dropped mid-run, before any of its scores were written. PL4 and PL5 are withdrawn unscored; the poem is kept
as written. Only the nursery pair is evaluated.

Predictions (2026-12-12, before the run):
  PL1  the nursery midpoint loses no forced choice against a token-space, just-ask or vibe-path midpoint, and wins most
  PL2  (a question) against the two task-space midpoints and the two hand-written ones
  PL3  its held-out readouts split the differing features no more lopsidedly than 4 : 3
  PL4  the Jabberwocky midpoint wins all six forced choices against the string, refill and crossfade middles
  PL5  (a question) against Gemma's just-ask midpoints for the same pair
  PL6  both poems read as ordinary verse: Qwen2.5-7B perplexity under 100

Results (2026-12-12, nursery only; 88 minutes, almost all of it Mixtral):
  PL1  held: no losses in 12 forced choices against token-space, just-ask and vibe-path midpoints; 8 wins, 4 ties. All
       five token-space middles lost both orders (p = 1.00). Every tie is exactly 0.5, i.e. Mixtral picked by position.
  PL2  level with the task-space midpoints (p = 0.53 and a tie) and with the hand-written ones (a tie and a win).
       Writing on purpose, with the battery in view, did not beat the selection procedure.
  PL3  not met: the seven differing features split 5 : 2 toward Humpty Dumpty. The poem swaps the errand for the wall,
       so "errand" and "carry" read 0.00, and "egg" and "royal" stay on; it takes only "pair" and half of "hill" from
       Jack and Jill. Distance to the readout midpoint 0.334, between the task-space midpoints (0.31, 0.32) and the
       hand-written ones (0.40, 0.53), closer than any just-ask midpoint (0.41-0.50).
  PL6  held for the nursery poem: perplexity 31.7 (task-space midpoints 30.2 and 29.6; hand-written 58.3 and 53.4).
  Probe (dream/midpoint_probe.py, LLaDA layer 24): detour 0.52 pooled and 0.71 W2, the lowest of the earlier candidates
       (hand-written 0.96-1.11). But the controls show why: a vibe-path middle that splices lines scores lower still
       (0.41, 0.57), while the task-space and just-ask midpoints, in their own words, sit far off the line (1.2-1.7),
       near the unrelated-poem control (2.15, 1.30). Detour in LLaDA's states rewards reusing the two poems' words, not
       being halfway in story, so it does not separate midpoints the judges rank equal.

  python3 -m dream.plover_midpoints
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from dream.bvp import PAIRS
from dream.taskspace import KEYS, Judge, clean

# The poems live in runs/plover-midpoints/poems.json (kept out of the repo): the nursery midpoint's first two lines are
# borrowed from a hand-written midpoint in a private chat.
_POEMS = Path("runs/plover-midpoints/poems.json")
_P = json.loads(_POEMS.read_text()) if _POEMS.exists() else {"nursery": "", "jabber": ""}
NURSERY, JABBER = _P["nursery"], _P["jabber"]


def main() -> int:
    out = Path("runs/plover-midpoints")
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    (_, nA), (_, nB) = PAIRS["nursery"]
    (_, jA), (_, jB) = PAIRS["jabber-goose"]

    # comparators, nursery
    E = json.loads(Path("runs/taskspace-1/eval.json").read_text())
    ncomp = []
    for it in E["items"]:
        if it["kind"] == "T" and it.get("t") == 0.5:
            ncomp.append({"name": f"task space {it['name'][-2:]}", "group": "task space", "text": it["text"]})
        elif it["kind"] in ("P", "P0"):
            ncomp.append({"name": f"just ask {it['name']}", "group": "just ask", "text": it["text"]})
        elif it["kind"] == "token" and ("bridge" in it["name"] or "harmonic" in it["name"]):
            ncomp.append({"name": it["name"], "group": "token space", "text": it["text"]})
        elif it["kind"] == "hand":
            ncomp.append({"name": f"hand-written {sum(1 for c in ncomp if c['group'] == 'hand-written') + 1} (private)", "group": "hand-written",
                          "text": it["text"]})
    V = json.loads(Path("runs/vibes-1/paths.json").read_text())
    for p in V["paths"]:
        if p["arm"] == "sequence" and p["texts"][2]:
            ncomp.append({"name": f"vibe path {p['sample']}, poem 3 of 5", "group": "vibe path", "text": p["texts"][2]})

    jcomp = []
    print(f"comparators ready {time.time() - t0:.0f}s", flush=True)

    J = Judge("mixtral")
    tau = J.readouts(NURSERY)
    tA, tB = E["items"][0]["tau"], E["items"][1]["tau"]
    tmid = {k: (tA[k] + tB[k]) / 2 for k in KEYS}
    diff = [k for k in KEYS if abs(tA[k] - tB[k]) >= 0.5]
    sides = sum(abs(tau[k] - tA[k]) < abs(tau[k] - tB[k]) for k in diff)
    res = {"nursery": {"text": NURSERY, "tau": tau, "d_mid": round((sum((tau[k] - tmid[k]) ** 2 for k in KEYS) / len(KEYS)) ** 0.5, 4),
                       "sides": [sides, len(diff) - sides], "within015": sum(abs(tau[k] - tmid[k]) <= 0.15 for k in KEYS), "fc": []},
           "jabber": {"text": JABBER, "fc": [], "withdrawn": "dropped before scoring: long poems made the judges too slow"}}
    for c in ncomp:
        res["nursery"]["fc"].append({**c, "p": J.choose(nA, nB, NURSERY, c["text"])})
    del J
    from dream.overseer import Overseer
    Q = Overseer("watch")
    res["nursery"]["ppl"] = round(Q.ppl(NURSERY), 1)
    for c in res["nursery"]["fc"]:
        c["ppl"] = round(Q.ppl(c["text"]), 1)
    (out / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    cand = [{"name": "Plover's midpoint", "kind": "plover", "text": NURSERY}]
    (out / "probe-nursery.json").write_text(json.dumps(cand, ensure_ascii=False))
    for key in ("nursery",):
        r = res[key]
        print(f"\n{key}: ppl {r['ppl']}" + (f", d_mid {r['d_mid']}, sides {r['sides']}, within 0.15 on {r['within015']}/12" if key == "nursery" else ""))
        for c in r["fc"]:
            v = "win" if c["p"] > 0.51 else "loss" if c["p"] < 0.49 else "tie"
            print(f"   vs {c['name'][:44]:44s} p={c['p']:.2f} {v:4s} (their ppl {c['ppl']})")
    print(f"done {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
