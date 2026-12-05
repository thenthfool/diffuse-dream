"""Agent: Plover (Claude Code) · 2026-12-04 · read a soup run: the summary table and the diversity plot

  python3 -m dream.soup.report --run-id soup-1 --out docs/soup/diversity.png

Per arm and seed:
  t_rep     first logged epoch at which ≥ 5% of the replicator sample copies itself (the transition)
  t_hoe     first epoch at which high-order entropy passes 1.5 bits per byte
  fam       mean number of replicator families (≥ 3 of 512 sampled tapes) over the rows after t_rep
  fam_eff   mean effective number of families, exp(Shannon entropy of family sizes), after t_rep
  plateau   unique tapes: change of the mean over the last quarter against the quarter before (%; small = plateau)
The plot: one row per arm, one column per measure (y shared down a column), one line per seed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

ARMS = ["none", "random", "alphabet", "llada"]
SEED_COLORS = ["#257de0", "#f47230", "#00b894"]     # categorical slots 1–3 (validated all-pairs)


def load(run_dir: Path):
    data = {}
    for f in sorted(run_dir.glob("*-s*.jsonl")):
        if f.name.startswith("events-"):
            continue
        arm, seed = f.stem.rsplit("-s", 1)
        rows = [json.loads(l) for l in open(f) if l.strip()]
        if rows:
            data[(arm, int(seed))] = rows
    return data


def summarize(rows, rep_thr=0.05, hoe_thr=1.5):
    rep = [r for r in rows if "replicators" in r]
    t_rep = next((r["epoch"] for r in rep if r["replicators"] >= rep_thr), None)
    t_hoe = next((r["epoch"] for r in rows if r["hoe"] >= hoe_thr), None)
    after = [r for r in rep if t_rep is not None and r["epoch"] >= t_rep]
    u = np.array([r["unique"] for r in rows], float)
    q = len(u) // 4
    plateau = float(100 * (u[-q:].mean() - u[-2 * q:-q].mean()) / max(u[-2 * q:-q].mean(), 1)) if q else float("nan")
    return {"epochs": rows[-1]["epoch"], "t_rep": t_rep, "t_hoe": t_hoe,
            "fam": round(float(np.mean([r["families"] for r in after])), 2) if after else None,
            "fam_max": max((r["families"] for r in after), default=None),
            "fam_eff": round(float(np.mean([r["family_eff"] for r in after])), 2) if after else None,
            "unique_end": int(u[-1]), "plateau_pct": round(plateau, 1)}


def events(run_dir: Path):
    """Per arm, pooled over seeds: of the chosen tapes that copied themselves before a fill, the share that still do
    after it (viability); how many non-copiers became copiers; and the symbols written (llada, alphabet)."""
    from collections import Counter
    out = {}
    for f in sorted(run_dir.glob("events-*-s*.jsonl")):
        arm = f.stem[len("events-"):].rsplit("-s", 1)[0]
        o = out.setdefault(arm, {"events": 0, "before": 0, "kept": 0, "gained": 0, "masked": 0, "sym": Counter()})
        for l in open(f):
            r = json.loads(l)
            o["events"] += 1
            o["before"] += r.get("rep_before", 0)
            o["kept"] += r.get("rep_kept", 0)
            o["gained"] += r.get("rep_gained", 0)
            o["masked"] += r["masked"]
            o["sym"].update(r.get("written", ""))
    return out


def plot(data, out: Path, title: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker
    arms = [a for a in ARMS if any(k[0] == a for k in data)]
    cols = [("unique", "distinct tapes", None), ("hoe", "high-order entropy (bits/byte)", None),
            ("replicators", "replicating share of sample", None), ("family_eff", "effective replicator families", None)]
    fig, axes = plt.subplots(len(arms), len(cols), figsize=(4.2 * len(cols), 2.5 * len(arms) + 0.6), sharex=True,
                             sharey="col", squeeze=False)
    seeds = sorted({s for _, s in data})     # colour by rank, so seeds 10–12 look like seeds 0–2
    for i, arm in enumerate(arms):
        for j, (key, label, _) in enumerate(cols):
            ax = axes[i][j]
            for (a, s), rows in sorted(data.items()):
                if a != arm:
                    continue
                pts = [(r["epoch"], r[key]) for r in rows if key in r]
                if pts:
                    x, y = zip(*pts)
                    ax.plot(x, y, lw=1.6, color=SEED_COLORS[seeds.index(s) % 3], label=f"seed {s}")
            if key == "unique":
                ax.set_yscale("log")
                ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
                ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
            ax.grid(alpha=0.25, lw=0.6)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
            if i == 0:
                ax.set_title(label, fontsize=10, color="#191919")
            if j == 0:
                ax.set_ylabel(arm, fontsize=11, color="#191919")
            if i == len(arms) - 1:
                ax.set_xlabel("epoch", fontsize=9, color="#666666")
            ax.tick_params(labelsize=8, colors="#666666")
    axes[0][0].legend(fontsize=8, frameon=False)
    fig.suptitle(title, fontsize=11, color="#191919")
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130, facecolor="white")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--out", default=None, help="PNG path for the plot")
    ap.add_argument("--title", default=None)
    a = ap.parse_args(argv)
    data = load(Path(a.runs_dir) / a.run_id)
    print("| arm | seed | epochs | t_rep | t_hoe | families (mean, max) | eff. families | distinct tapes at end | last-quarter change |")
    print("|---|---|---|---|---|---|---|---|---|")
    for (arm, seed), rows in sorted(data.items(), key=lambda kv: (ARMS.index(kv[0][0]) if kv[0][0] in ARMS else 9, kv[0][1])):
        s = summarize(rows)
        print(f"| {arm} | {seed} | {s['epochs']} | {s['t_rep']} | {s['t_hoe']} | {s['fam']}, {s['fam_max']} | {s['fam_eff']} | "
              f"{s['unique_end']} | {s['plateau_pct']}% |")
    ev = events(Path(a.runs_dir) / a.run_id)
    if ev:
        print()
        print("| arm | events | bytes written | copiers chosen | still copy after fill | non-copiers made copiers | top symbols written |")
        print("|---|---|---|---|---|---|---|")
        for arm in [x for x in ARMS if x in ev]:
            o = ev[arm]
            n = sum(o["sym"].values()) or 1
            top = ", ".join(f"{c!r} {100 * k / n:.0f}%" for c, k in o["sym"].most_common(4))
            kept = f"{o['kept']} ({100 * o['kept'] / o['before']:.1f}%)" if o["before"] else "–"
            print(f"| {arm} | {o['events']} | {o['masked']} | {o['before']} | {kept} | {o['gained']} | {top} |")
    if a.out:
        plot(data, Path(a.out), a.title or f"BFF soup, {a.run_id}")
        print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
