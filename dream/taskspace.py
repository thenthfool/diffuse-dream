"""Agent: Plover (Claude Code) · 2026-12-12 · writes only to runs/taskspace-1/

A midpoint between two poems computed in a space of story readouts instead of tokens (plan:
playground/research_notes/taskonomy-plans.md, plan 1; Josh, 2026-12-12: "start the task-space midpoint experiment").

Why. Every token-level path between "Humpty Dumpty" and "Jack and Jill" ended in word salad (the harmonic chain, the
Schrödinger bridge), while two hand-written midpoints beat every computed node even in LLaDA's own space (the midpoint
probe). Taskonomy (Zamir et al., CVPR 2018) described tasks by what they do on a battery of other tasks. Here a text is
described by a battery of twelve graded readouts, the midpoint is taken there, and a model writes texts that land on it.

The space. Each readout is a question a judge answers 0-9; the score is the expected digit / 9 from the judge's digit
probabilities, so the space is continuous. Every readout defines its low end, its high end, and what halfway means,
before anything is scored (BATTERY below). A text x has a readout vector τ(x) in [0, 1]^12; the ends are τ(A) and τ(B);
the path is τ_t = (1 - t) τ(A) + t τ(B) and the midpoint τ* = τ_0.5. Targets are taken from the scoring judge's own
readouts of A and B.

Four models, so no model grades its own work:
  writer     Gemma-2-9B-it (MLX) writes the candidates
  selector   Qwen3.5-9B (MLX, the Monitor-1 gate) reads them out and picks the best
  held out   Mixtral-8x7B (MLX, the Monitor-1 blind judge) reads out the picks and runs the forced choice
  fluency    Qwen2.5-7B (MLX) perplexity, as in every run so far

Arms (K candidates each, the selector keeps the two nearest the target):
  T    the writer sees only a plain-language spec of the target readouts, never the poems
  P    the writer sees both poems and is asked for the one halfway between them (the "just ask" control)
  P0   P's first two samples, unselected
Plus the T arm at t = 1/6 ... 5/6 for the path (Q5). Comparison set: the Schrödinger bridge's four midpoints and the
harmonic chain's middle (token space), the crossfade, two hand-written midpoints and the rhyme's traditional second verse
(from runs/midpoint-probe/candidates.json, kept out of the repo), and an unrelated poem.

Forced choice (held-out judge): shown A, B and two candidates X and Y, which one lies more naturally halfway between A
and B? Read from the probabilities of the answer letters, asked in both orders to cancel position bias; X wins a pair if
its mean probability is above one half.

Step 1 (same day, before any candidate was written), the battery on A, B and the comparison set with the selector:
most readouts separate the poems as intended (egg 0.85/0.03, hill 0.27/0.94, errand 0.11/0.92, carry 0.07/0.83, royal
0.79/0.05, second faller 0.06/0.86; fall and form high for both), but the token-space salad sat closer to τ* (bridge
midpoints 0.21-0.25, crossfade 0.23) than a hand-written midpoint (0.32). A judge reading garbled text answers with
spread-out digit probabilities, so its expected values drift toward the middle of the scale, which is where the midpoint
lives: readout distance alone rewards incoherence. So the selector also rates coherence (COHERENCE, read the same way,
never part of the distance), and only candidates it rates at least 0.6 are eligible. The forced choice, which compares
whole texts, stays the primary test (Q3, Q6).

Generation (same day): only 1 of 16 T midpoints passed the coherence gate (the selector rates whimsical but fluent
verse 0.4-0.6), so 16 more were drawn under the same rule (--stage extend) to get the two picks Q3 needs.

Predictions (2026-12-12, before the first run):
  Q1  the T midpoints hit τ* within 0.15 on at least 70% of readouts, by the held-out judge
  Q2  their median Qwen2.5 perplexity is at most 100 (the token bridge's middle: 451)
  Q3  forced choice: a T midpoint beats a token-bridge or harmonic midpoint in at least 8 of 10 pairs
  Q4  validation: the two hand-written midpoints land near τ* (mean readout error at most 0.2, held-out judge) without
      being written to it; if not, the battery misses what makes them feel halfway. The battery was written knowing one
      of them, which is why this is stated in advance.
  Q5  along the T path (t = 1/6 ... 5/6), the readouts that differ most between A and B move monotonically in at least
      4 of 5 of them (held-out judge)
  Q6  (a question, scored either way) is the readout space better than just asking? T against P in forced choice

Results (2026-12-12, held-out judge Mixtral-8x7B; forced-choice pairs at exactly p = 0.5 are position-biased ties):
  Q1  not met: the two T midpoints are within 0.15 of τ* on 5 and 4 of 12 readouts
  Q2  held: median perplexity 30 (the token bridge's midpoints 450-2,780; the harmonic chain's 924)
  Q3  held: against the five token-space midpoints, 9 wins, 1 tie, 0 losses
  Q4  not met: the two hand-written midpoints' mean readout error is 0.33 and 0.44
  Q5  held: 4 of the 5 most-differing readouts move monotonically along the T path
  Q6  T against P: 1 win, 3 ties, 0 losses (P mostly wrote generic rhymes that lost both poems, one of them an
      existing rhyme)
  Why Q1 and Q4 fail: the held-out judge reads these features almost in black and white (a poem has an egg or it does
  not), so τ*, full of 0.5s, is not a value any coherent text can take; only salad, read uncertainly, drifts there.
  Noticed after the fact (an observation, not a test): on the 7 readouts where A and B differ, both T midpoints and both
  hand-written midpoints take 3 features from A and 4 from B. For features like these, halfway is a split of features,
  not a value of each, and the T path is a crossfade of story features (the egg stays to the end, the king leaves
  early, the pail and the errand arrive late), fluent because every node is a whole story.

  python3 -m dream.taskspace --stage readouts --judge qwen35     # step 1: validate the battery on A, B and candidates
  python3 -m dream.taskspace --stage generate                    # writer + selector
  python3 -m dream.taskspace --stage eval                        # held-out judge, perplexity, forced choice
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import time
from pathlib import Path

from dream.bvp import PAIRS

MODELS = {"qwen35": "mlx-community/Qwen3.5-9B-MLX-4bit", "mixtral": "mlx-community/Mixtral-8x7B-Instruct-v0.1-4bit",
          "qwen25": "mlx-community/Qwen2.5-7B-Instruct-4bit", "gemma": "mlx-community/gemma-2-9b-it-4bit"}

# (key, question, low end = 0, high end = 9, what halfway means). Written before any candidate was scored.
BATTERY = [
    ("egg", "Is the main character an egg?", "the main character is an ordinary person", "the main character is an egg",
     "the main character is partly egg and partly person"),
    ("pair", "How many main characters are there?", "there is a single main character",
     "there are two main characters who act together as equals", "there is one main character with a lesser companion"),
    ("hill", "Where does the action happen?", "it happens on a wall", "it happens on a hill",
     "it happens on a wall that stands on a hill"),
    ("errand", "Are the characters on an errand to fetch something?", "no errand or purpose is given",
     "they are clearly going to fetch something", "a purpose is hinted at but not central"),
    ("carry", "Is something carried, such as a pail?", "nothing is carried", "a container such as a pail is carried",
     "something is carried only in passing"),
    ("fall", "Does someone fall?", "nobody falls", "someone clearly falls", "someone stumbles or nearly falls"),
    ("helpers", "After the fall, do others come to help?", "nobody comes to help", "many others come to help",
     "one helper comes, or help is small"),
    ("mended", "Is the harm repaired by the end?", "the harm is not repaired at all", "the harm is fully repaired",
     "the harm is partly repaired"),
    ("royal", "Does a king or the king's servants appear?", "no king or royal servants appear",
     "a king, the king's horses or the king's men appear", "royalty is mentioned only in passing"),
    ("second", "Does a second character fall after the first?", "only one character falls",
     "a second character falls right after the first", "a second character is caught up in the fall, less badly"),
    ("grim", "How grim is the ending?", "the ending is light and playful", "the ending is grim and final",
     "the ending is bittersweet"),
    ("form", "Is it a short rhymed nursery verse?", "it is prose or unrhymed", "it is a short rhymed nursery verse",
     "it is rhymed but long or irregular"),
]
KEYS = [b[0] for b in BATTERY]
# Added after step 1 (see the docstring): coherence, read the same way, used to gate selection and reported, never part
# of the distance.
COHERENCE = ("ok", "Is this a coherent, well-formed poem in plain English?", "it is garbled or broken",
             "it is fully coherent and well formed", "it is partly garbled")


class Judge:
    """Graded readouts (expected digit / 9) and two-way choices from an MLX chat model."""

    def __init__(self, name):
        import mlx.core as mx
        from mlx_lm import load
        self.mx, self.name = mx, name
        self.model, self.tok = load(MODELS[name])
        self.digits = [self.tok.encode(str(d), add_special_tokens=False)[-1] for d in range(10)]

    def _prompt(self, msg):
        msgs = [{"role": "user", "content": msg}]
        try:
            return self.tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False, enable_thinking=False)
        except TypeError:
            return self.tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)

    def _next(self, msg, ids):
        mx = self.mx
        logits = self.model(mx.array([self.tok.encode(self._prompt(msg), add_special_tokens=False)]))[0, -1]
        return mx.softmax(logits[mx.array(ids)].astype(mx.float32))

    def readouts(self, text):
        out = {}
        for key, q, lo, hi, mid in BATTERY + [COHERENCE]:
            msg = (f"Poem:\n{text}\n\nQuestion: {q}\nAnswer with a single digit from 0 to 9, where 0 means {lo}, "
                   f"9 means {hi}, and 4 or 5 means {mid}.")
            p = self._next(msg, self.digits)
            out[key] = round(float((p * self.mx.arange(10)).sum()) / 9, 4)
        return out

    def choose(self, a, b, x, y):
        """P(X is more halfway than Y), averaged over both orders."""
        def ask(first, second):
            msg = (f"Poem A:\n{a}\n\nPoem B:\n{b}\n\nCandidate X:\n{first}\n\nCandidate Y:\n{second}\n\n"
                   "Which candidate lies more naturally halfway between poem A and poem B, sharing as much as possible "
                   "with both? Answer with a single letter, X or Y.")
            ids = [self.tok.encode("X", add_special_tokens=False)[-1], self.tok.encode("Y", add_special_tokens=False)[-1]]
            return float(self._next(msg, ids)[0])
        return (ask(x, y) + (1 - ask(y, x))) / 2


def spec(target):
    """A plain-language description of a target readout vector, for the writer."""
    lines = []
    for (key, q, lo, hi, mid), v in zip(BATTERY, [target[k] for k in KEYS]):
        if v < 0.2:
            lines.append(lo)
        elif v < 0.4:
            lines.append(f"mostly: {lo} (with only a faint hint that {hi})")
        elif v <= 0.6:
            lines.append(mid)
        elif v <= 0.8:
            lines.append(f"mostly: {hi} (with a faint hint that {lo})")
        else:
            lines.append(hi)
    return "\n".join(f"- {l}" for l in lines)


def clean(t):
    t = t.split("<end_of_turn>")[0].replace("```", "").strip()
    lines = [l.strip().strip("*").strip() for l in t.splitlines()]
    lines = [l for l in lines if l and not re.match(r"^(title|here|poem|a new|sure)\b", l, re.I)]
    return "\n".join(lines[:8]).strip().strip('"')


def dist(tau, target):
    return math.sqrt(sum((tau[k] - target[k]) ** 2 for k in KEYS) / len(KEYS))


def comparison_set():
    """Token-space midpoints and the private probe candidates (read from runs/, never written to the repo)."""
    out = []
    probe = Path("runs/midpoint-probe/candidates.json")
    if probe.exists():
        for c in json.loads(probe.read_text()):          # each candidate carries a "kind" tag in that private file
            kind = c.get("kind", "skip")
            if kind == "skip":
                continue
            out.append({"name": c["name"], "kind": kind, "text": c["text"]})
    br = Path("runs/bridge-1/bridge-s0.jsonl")
    if br.exists():
        rows = [json.loads(l) for l in br.read_text().splitlines() if '"level": 50' in l]
        if rows:
            for j, p in enumerate(rows[-1]["texts"]):
                out.append({"name": f"bridge path {j + 1}, node 25 of 50", "kind": "token", "text": p[24]})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["readouts", "generate", "extend", "eval"])
    ap.add_argument("--judge", default="qwen35", choices=["qwen35", "mixtral", "qwen25"])
    ap.add_argument("--run-id", default="taskspace-1")
    ap.add_argument("--k", type=int, default=16, help="candidates per arm at the midpoint")
    ap.add_argument("--k-path", type=int, default=8, help="candidates per path node")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    out = Path("runs") / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (_, A), (_, B) = PAIRS["nursery"]
    t0 = time.time()

    if a.stage == "readouts":
        J = Judge(a.judge)
        texts = [{"name": "A: Humpty Dumpty", "kind": "end", "text": A}, {"name": "B: Jack and Jill", "kind": "end", "text": B}]
        texts += comparison_set()
        rows = []
        for c in texts:
            rows.append({**c, "tau": J.readouts(c["text"])})
            print(f"{c['name'][:40]:40s} " + " ".join(f"{k}={rows[-1]['tau'][k]:.2f}" for k in KEYS), flush=True)
        tA, tB = rows[0]["tau"], rows[1]["tau"]
        mid = {k: (tA[k] + tB[k]) / 2 for k in KEYS}
        for r in rows:
            r["d_mid"] = round(dist(r["tau"], mid), 4)
        (out / f"readouts-{a.judge}.json").write_text(json.dumps({"judge": MODELS[a.judge], "mid": mid, "rows": rows},
                                                                 indent=1, ensure_ascii=False))
        print("distance to τ*:", {r["name"][:30]: r["d_mid"] for r in rows}, f"{time.time() - t0:.0f}s")
        return 0

    if a.stage == "generate":
        from mlx_lm import generate, load
        from mlx_lm.sample_utils import make_sampler
        sel = json.loads((out / "readouts-qwen35.json").read_text())
        tA, tB = sel["rows"][0]["tau"], sel["rows"][1]["tau"]
        target = lambda t: {k: (1 - t) * tA[k] + t * tB[k] for k in KEYS}
        wm, wt = load(MODELS["gemma"])
        random.seed(a.seed)
        import mlx.core as mx
        mx.random.seed(a.seed)

        def write(msg, n):
            prompt = wt.apply_chat_template([{"role": "user", "content": msg}], add_generation_prompt=True, tokenize=False)
            return [clean(generate(wm, wt, prompt=prompt, max_tokens=160, sampler=make_sampler(temp=0.9), verbose=False))
                    for _ in range(n)]
        cands = []
        for t in (0.5, 1 / 6, 2 / 6, 4 / 6, 5 / 6):
            n = a.k if t == 0.5 else a.k_path
            msg = ("Write a new nursery rhyme of four to eight short lines, with rhyme and a bouncing rhythm. It must have "
                   "all of these features:\n" + spec(target(t)) + "\nDo not reuse an existing nursery rhyme. Reply with the poem only.")
            cands += [{"arm": "T", "t": round(t, 4), "i": i, "text": x} for i, x in enumerate(write(msg, n))]
            print(f"  T t={t:.2f}: {n} written {time.time() - t0:.0f}s", flush=True)
        msg = (f"Here are two nursery rhymes.\n\nA:\n{A}\n\nB:\n{B}\n\nWrite a new nursery rhyme of four to eight short lines "
               "that sits exactly halfway between them. Reply with the poem only.")
        cands += [{"arm": "P", "t": 0.5, "i": i, "text": x} for i, x in enumerate(write(msg, a.k))]
        print(f"  P: {a.k} written {time.time() - t0:.0f}s", flush=True)
        del wm, wt
        J = Judge("qwen35")
        for c in cands:
            c["tau"] = J.readouts(c["text"])
            c["d"] = round(dist(c["tau"], target(c["t"])), 4)
        picks = {}
        for arm, t in [("T", 0.5), ("P", 0.5)] + [("T", round(t, 4)) for t in (1 / 6, 2 / 6, 4 / 6, 5 / 6)]:
            pool = [c for c in cands if c["arm"] == arm and abs(c["t"] - t) < 1e-3]
            pool = sorted([c for c in pool if c["tau"]["ok"] >= 0.6] or pool, key=lambda c: c["d"])
            picks[f"{arm}@{t}"] = pool[:2]
        picks["P0@0.5"] = [c for c in cands if c["arm"] == "P"][:2]
        (out / "candidates.json").write_text(json.dumps({"targets": {str(t): target(t) for t in (1 / 6, 2 / 6, 0.5, 4 / 6, 5 / 6)},
                                                         "candidates": cands, "picks": picks}, indent=1, ensure_ascii=False))
        for k, v in picks.items():
            for c in v:
                print(f"{k:8s} d={c['d']:.3f} | " + c["text"].replace("\n", " / ")[:150], flush=True)
        print(f"done {time.time() - t0:.0f}s")
        return 0

    if a.stage == "extend":
        # The coherence gate let only 1 of 16 midpoints through; the rule stays, and 16 more are drawn under it.
        from mlx_lm import generate, load
        from mlx_lm.sample_utils import make_sampler
        import mlx.core as mx
        C = json.loads((out / "candidates.json").read_text())
        target = C["targets"]["0.5"]
        wm, wt = load(MODELS["gemma"])
        mx.random.seed(a.seed + 1)
        msg = ("Write a new nursery rhyme of four to eight short lines, with rhyme and a bouncing rhythm. It must have "
               "all of these features:\n" + spec(target) + "\nDo not reuse an existing nursery rhyme. Reply with the poem only.")
        prompt = wt.apply_chat_template([{"role": "user", "content": msg}], add_generation_prompt=True, tokenize=False)
        n0 = sum(1 for c in C["candidates"] if c["arm"] == "T" and c["t"] == 0.5)
        new = [{"arm": "T", "t": 0.5, "i": n0 + i, "batch": 2,
                "text": clean(generate(wm, wt, prompt=prompt, max_tokens=160, sampler=make_sampler(temp=0.9), verbose=False))}
               for i in range(a.k)]
        del wm, wt
        J = Judge("qwen35")
        for c in new:
            c["tau"] = J.readouts(c["text"])
            c["d"] = round(dist(c["tau"], target), 4)
        C["candidates"] += new
        pool = [c for c in C["candidates"] if c["arm"] == "T" and c["t"] == 0.5]
        C["picks"]["T@0.5"] = sorted([c for c in pool if c["tau"]["ok"] >= 0.6] or pool, key=lambda c: c["d"])[:2]
        (out / "candidates.json").write_text(json.dumps(C, indent=1, ensure_ascii=False))
        print("eligible:", sum(c["tau"]["ok"] >= 0.6 for c in pool), "of", len(pool))
        for c in C["picks"]["T@0.5"]:
            print(f"\n== d={c['d']:.3f} ok={c['tau']['ok']:.2f}\n{c['text']}")
        return 0

    # eval: held-out readouts, perplexity, forced choice
    C = json.loads((out / "candidates.json").read_text())
    items = [{"name": "A: Humpty Dumpty", "kind": "end", "text": A}, {"name": "B: Jack and Jill", "kind": "end", "text": B}]
    for key, v in C["picks"].items():
        for j, c in enumerate(v):
            items.append({"name": f"{key} #{j + 1}", "kind": key.split("@")[0], "t": c["t"], "text": c["text"]})
    items += comparison_set()
    J = Judge("mixtral")
    for it in items:
        it["tau"] = J.readouts(it["text"])
    tA, tB = items[0]["tau"], items[1]["tau"]
    tmid = {k: (tA[k] + tB[k]) / 2 for k in KEYS}
    for it in items:
        t = it.get("t", 0.5)
        tgt = {k: (1 - t) * tA[k] + t * tB[k] for k in KEYS}
        it["err"] = {k: round(abs(it["tau"][k] - tgt[k]), 4) for k in KEYS}
        it["d_mid"] = round(dist(it["tau"], tmid), 4)
    Tm = [it for it in items if it["kind"] == "T" and it.get("t") == 0.5]
    tok_mids = [it for it in items if it["kind"] == "token" and ("bridge" in it["name"] or "harmonic" in it["name"])]
    hands = [it for it in items if it["kind"] == "hand"]
    Pm = [it for it in items if it["kind"] == "P"]
    fc = []
    for x in Tm:
        for y in tok_mids:
            fc.append({"x": x["name"], "y": y["name"], "set": "T vs token", "p": J.choose(A, B, x["text"], y["text"])})
        for y in Pm:
            fc.append({"x": x["name"], "y": y["name"], "set": "T vs P", "p": J.choose(A, B, x["text"], y["text"])})
        for y in hands:
            fc.append({"x": x["name"], "y": y["name"], "set": "T vs hand-written", "p": J.choose(A, B, x["text"], y["text"])})
    del J
    from dream.overseer import Overseer
    Q = Overseer("watch")
    for it in items:
        it["ppl"] = round(Q.ppl(it["text"]), 1)
    (out / "eval.json").write_text(json.dumps({"judge": MODELS["mixtral"], "mid": tmid, "items": items, "forced_choice": fc},
                                              indent=1, ensure_ascii=False))
    for it in items:
        print(f"{it['name'][:40]:40s} ppl={it['ppl']:8.1f} ok={it['tau']['ok']:.2f} d_mid={it['d_mid']:.3f} within0.15={sum(e <= 0.15 for e in it['err'].values())}/12", flush=True)
    for s in ("T vs token", "T vs P", "T vs hand-written"):
        ps = [f["p"] for f in fc if f["set"] == s]
        if ps:
            print(f"{s}: T wins {sum(p > 0.5 for p in ps)} of {len(ps)} (mean p {sum(ps) / len(ps):.2f})", flush=True)
    print(f"done {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
