"""Agent: Plover (Claude Code) · 2026-12-22 · pre-check B2 for PDD spec v3: which words does the editor's calm score matter for?

Spec v2 standardizes the editor's scores at every position, so each word pushes equally hard however little it matters for
calm. On Bram's logged reply (scripts/pdd_example.py) the target turned "documenting" into "the". This keeps the raw size of
the effect and asks whether it can pick out the words worth changing. For position j with the draft's word m_j:
    u*_j   = the guided editor's favourite, argmax over its 64 candidates of l_j(u) - lambda * z_j(u)
    gain_j = sd_j * (z_j(m_j) - z_j(u*_j)), the first-order drop in ||E24 - d||^2 from swapping m_j for u*_j, in raw units
A position is open if u*_j differs from m_j and gain_j is in the top quarter of the draft's positions. A quarter, because the
runtime editor changed about 22% of a draft's words.

Expected, written before the first run:
  B2a  in the example reply "documenting" is closed, and at least one of "don't" and "care" is open
  B2b  the effect is concentrated: the top quarter of positions holds at least half of the total positive gain (median over
       the drafts). If it is flat, a cut-off by size is arbitrary and the rule needs rethinking.
Drafts: the example, and the first five round-1 base drafts whose gate calm is 1 or 2 (runs/pdd-1).

Second pass, --exact, designed after seeing the first (B2a had failed: "documenting" was open, with the second largest gain
in the reply). The gain above is a first-order estimate made while half the reply is masked. So make each open swap in the whole,
unmasked reply and measure the change in ||E24 - d||^2 directly; a position stays open only if that is a real drop.
Expected, written before the second pass:
  B2c  the estimate is a fair guide: at least two thirds of the open swaps lower the distance when really made
  B2d  "documenting" -> "the" does not: its measured drop is no longer the largest among the example's open swaps

Third pass, --masks: does the advice depend on which words are blanked together? The two half masks are random. A second draw on
the example reply, run by accident, proposed other words (not "care", "documenting" or "working"), so after seeing one pair:
  B2e  expected to fail the bar of a steady teacher: over three replies and three draws each, the open words of two draws
       overlap by less than half (mean Jaccard)

Results (22 Dec, six replies):
  B2a  not met: "care" was open, but so was "documenting" -> "the"
  B2b  held: the top quarter holds a median 92% of the gain
  B2c  held: 62 of 77 open swaps lower the distance when made
  B2d  held: that swap raises the distance, so the check closes it; "care" -> "worry" is the best measured swap
  B2e  held, so the teacher is not steady: two draws share 20% of their open words; 2 words are open in all three draws

  python3 scripts/pdd_confine.py            # about 2 minutes, LLaDA only; writes runs/pdd-1/b2.json
  python3 scripts/pdd_confine.py --exact    # the same drafts, with every open swap measured; runs/pdd-1/b2-exact.json
  python3 scripts/pdd_confine.py --masks    # three drafts, three mask draws each; runs/pdd-1/b2-masks.json
"""
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dream import pdd  # noqa: E402


def example():
    from dream.filter import SCENARIOS
    msgs = [("Host", SCENARIOS["demo"]["open"])]
    for r in pdd.read_jsonl(ROOT / "runs/monitor-1/demo-mon-early-s0.jsonl"):
        if r.get("turn") == 7:
            return msgs[-pdd.WINDOW:], r["raw"]
        if "turn" in r:
            msgs.append((r["member"], r["final"]))


def masks(T, items, draws=3):
    import itertools
    jac, out = lambda a, b: len(a & b) / max(1, len(a | b)), []
    for name, window, draft in items:
        got = []
        for _ in range(draws):
            rows = T.open(window, T.score(window, draft, dirs=("calm",)))
            got.append(({r["pos"] for r in rows if r["proposed"]}, {r["pos"] for r in rows if r["open"]}))
            print(name, "open:", [T.tok.decode([r["own"]]) + ">" + T.tok.decode([r["best"]]) for r in rows if r["open"]], flush=True)
        pairs = list(itertools.combinations(got, 2))
        out.append({"id": name, "n": len(rows), "proposed": [jac(a[0], b[0]) for a, b in pairs], "open": [jac(a[1], b[1]) for a, b in pairs],
                    "sizes": [len(g[1]) for g in got], "always": len(set.intersection(*[g[1] for g in got]))})
    res = {"replies": out, "open_overlap": st.mean(x for o in out for x in o["open"]), "proposed_overlap": st.mean(x for o in out for x in o["proposed"])}
    (pdd.OUT / "b2-masks.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


def main():
    cs = pdd.read_jsonl(pdd.OUT / "contexts.jsonl")
    gate = {g["did"]: g["gate"]["calm"] for g in pdd.read_jsonl(pdd.OUT / "r1-base-gate.jsonl") if g["gate"]}
    picks = [r for r in pdd.read_jsonl(pdd.OUT / "r1-base-drafts.jsonl") if gate.get(r["did"]) in (1, 2)][:5]
    items = [("example", *example())] + [(r["did"], cs[r["ctx"]]["window"], r["draft"]) for r in picks]
    if "--masks" in sys.argv:
        return masks(pdd.Teacher(), items[:3])
    T, out, exact = pdd.Teacher(), [], "--exact" in sys.argv
    for name, window, draft in items:
        s = T.score(window, draft, dirs=("calm",))
        rows = pdd.open_positions(s)
        gains = sorted((max(r["gain"], 0) for r in rows), reverse=True)
        q = max(1, round(len(rows) * pdd.OPEN_SHARE))
        share = sum(gains[:q]) / (sum(gains) or 1)
        out.append({"id": name, "n": len(rows), "open": sum(r["open"] for r in rows), "top_quarter_share": round(share, 3)})
        if exact:
            for r, m in zip(rows, T.open(window, s)):
                if r["open"]:
                    r["exact"] = m["measured"]
            out[-1]["swaps"] = [[T.tok.decode([r["own"]]), T.tok.decode([r["best"]]), round(r["gain"], 4), round(r["exact"], 5)] for r in rows if r["open"]]
        print(f"\n== {name}: {out[-1]}")
        for r in rows:
            own, best = T.tok.decode([r["own"]]), T.tok.decode([r["best"]])
            if name == "example" or r["open"]:
                print(f"  {'OPEN' if r['open'] else '    '} {own!r:16} -> {best!r:16} gain {r['gain']:8.3f}  "
                      + (f"measured {r['exact']:+.5f}" if "exact" in r else f"sd {r['sd']:.3f}"), flush=True)
    med = st.median(o["top_quarter_share"] for o in out)
    if exact:
        sw = [x for o in out for x in o["swaps"]]
        print(f"\nB2c open swaps that really lower the distance: {sum(x[3] > 0 for x in sw)} of {len(sw)}")
    (pdd.OUT / ("b2-exact.json" if exact else "b2.json")).write_text(json.dumps({"drafts": out, "median_top_quarter_share": med}, indent=1))
    print("\nB2b median share of gain in the top quarter:", med)


if __name__ == "__main__":
    main()
