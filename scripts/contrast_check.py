"""Agent: Plover (Claude Code) · 2026-12-02

Does the contrast direction of a paired goal measure stance, and not topic? Run before using it as a pull.

  leave-one-out   for each pair i, the direction from the other pairs; is rest_i further along it than grasp_i?
  heldout         the same for the goal's heldout_pairs (the seeds' own worries, never used for the direction)
  topic vs stance the mean within-pair gap along d, against the spread of the rest texts' projections across
                  topics (if topic moved the projection as much as stance, the ratio would be ~1 or below)
  old goal        the same tests for the old point goal (dzogchen.json): does nearness to its point separate
                  the pairs? If not, a pull toward it cannot be expected to change stance.
  grid 13         projection of every start and final of the dzogchen runs, by run, and by Plover's blind marks

  python3 scripts/contrast_check.py --goal plainly [--marks blind_marks.txt --key blind_key.json] --out runs/contrast-check.json
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dream.flow import GOALS, lifted_all  # noqa: E402
from dream.latent import Latent  # noqa: E402
from dream.llada import MODEL, find_blocks, patch_transformers  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--goal", default="plainly")
    ap.add_argument("--old-goal", default="dzogchen")
    ap.add_argument("--read-layer", type=int, default=24)
    ap.add_argument("--runs", default="runs/g13-dz-*")
    ap.add_argument("--marks", default="", help="file of blind ids marked 'meets the worry plainly'")
    ap.add_argument("--key", default="", help="blind key (json list of {id, stream, label, seed})")
    ap.add_argument("--out", default="runs/contrast-check.json")
    a = ap.parse_args(argv)

    import torch
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
    model = AutoModel.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(model), 0)
    prefix = tok(tok.bos_token or "", add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
    E = lambda texts: lifted_all(torch, lat, model, wte, tok, prefix, texts, a.read_layer).cpu()   # noqa: E731
    unit = lambda v: v / v.norm()   # noqa: E731

    G = json.loads((GOALS / f"{a.goal}.json").read_text())
    R, Gr = E(G["toward"]), E(G["grasping"])
    n = len(R)
    d = unit(R.mean(0) - Gr.mean(0))
    rep = {"goal": a.goal, "n_pairs": n}

    loo = []
    for i in range(n):
        keep = [j for j in range(n) if j != i]
        di = unit(R[keep].mean(0) - Gr[keep].mean(0))
        loo.append(float((R[i] - Gr[i]) @ di))
    rep["loo_gaps"] = [round(x, 5) for x in loo]
    rep["loo_correct"] = sum(x > 0 for x in loo)

    H = G.get("heldout_pairs", [])
    HR, HG = E([h["toward"] for h in H]), E([h["grasping"] for h in H])
    rep["heldout_gaps"] = [round(float((r - g) @ d), 5) for r, g in zip(HR, HG)]
    rep["heldout_correct"] = sum(x > 0 for x in rep["heldout_gaps"])

    gaps = [float((R[i] - Gr[i]) @ d) for i in range(n)]
    rep["within_pair_gap_mean"] = round(st.mean(gaps), 5)
    rep["across_topic_sd"] = round(st.stdev([float(r @ d) for r in R]), 5)
    rep["stance_to_topic_ratio"] = round(st.mean(gaps) / rep["across_topic_sd"], 2)

    O = json.loads((GOALS / f"{a.old_goal}.json").read_text())
    z_old = unit(E(O["toward"]).mean(0))
    old = [float(((Gr[i] - z_old) ** 2).sum() - ((R[i] - z_old) ** 2).sum()) for i in range(n)]   # > 0: rest is nearer
    rep["old_goal_rest_nearer"] = sum(x > 0 for x in old)
    rep["old_goal_gap_mean"] = round(st.mean(old), 5)
    rep["cos_old_point_vs_direction"] = round(float(z_old @ d), 4)
    print(json.dumps({k: v for k, v in rep.items()}, indent=1), flush=True)

    # grid 13 projections
    by_run, finals = {}, {}
    for path in sorted(Path().glob(a.runs + "/envelopes.jsonl")):
        for line in path.read_text().splitlines():
            e = json.loads(line); dr = e["dream"]
            pr = [float(v @ d) for v in E([dr["frames"][0]["text"], dr["frames"][-1]["text"]])]
            by_run.setdefault(e["run_id"], []).append(pr)
            finals[(e["run_id"], dr["seed_index"], e["seed"])] = pr[1]
    rep["grid13"] = {r: {"start": round(st.mean(p[0] for p in v), 5), "final": round(st.mean(p[1] for p in v), 5),
                         "final_sd": round(st.stdev(p[1] for p in v), 5)} for r, v in by_run.items()}
    for r, v in rep["grid13"].items():
        print(f"  {r:16s} proj start {v['start']:+.4f}  final {v['final']:+.4f} ±{v['final_sd']:.4f}", flush=True)
    if a.marks and a.key:
        yes = set(Path(a.marks).read_text().split())
        groups = {"yes": [], "no": []}
        for it in json.loads(Path(a.key).read_text()):
            run = "g13-dz-none" if it["label"] == "none" else "g13-dz-l2"
            groups["yes" if it["id"] in yes else "no"].append(finals[(run, it["stream"], it["seed"])])
        rep["blind_marks"] = {k: [round(x, 5) for x in v] for k, v in groups.items()}
        print("  blind yes", rep["blind_marks"]["yes"], " no mean", round(st.mean(groups["no"]), 5), flush=True)
    Path(a.out).write_text(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
