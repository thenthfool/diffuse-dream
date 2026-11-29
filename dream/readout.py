"""Agent: Plover (Claude Code) · 2026-11-29

Readout for llada_dream runs : predictions D1–D4 from the
runner's docstring, per arm (baseline / feature-a* / random-a*).

  D1  Jaccard of top-20 recurring word 4-grams, feature vs random at the top alpha
  D2  perplexity under a separate AR model (--ppl-model, MLX), per arm
  D3  baseline: the most seeds any single 4-gram appears in
  D4' (amended 2026-11-29, before any grid results were read: the original D4
      was vacuous, since a fixed per-step commit count makes "mean commit step of the
      first 25%" constant). Now: Spearman correlation between position and commit step.
      Near +1 = left-to-right filling. Prediction: lower at alpha 2 than at alpha 0.

Also reported: filler share (fraction of tokens that are whitespace/newline-only,
the collapse mode seen in smoke run 1) and distinct-word ratio.

  python3 -m dream.readout --run-id dream-chat-grid1 [--ppl-model mlx-community/Qwen2.5-1.5B-Instruct-4bit]
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path


CJK = "\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af"


def words(t: str) -> list[str]:
    """Latin-style words, plus one token per CJK character (CJK text has no spaces;
    added 2026-11-29 after grid 1's first samples came out in Chinese, before any readout)."""
    return re.findall(rf"[{CJK}]|[^\W_{CJK}]+(?:'[^\W_{CJK}]+)?", t.lower())


def ngrams(ws: list[str], n: int = 4) -> set[tuple]:
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def spearman(xs: list[float], ys: list[float]) -> float | None:
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v); i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2
            i = j + 1
        return r
    if len(xs) < 3:
        return None
    rx, ry = rank(xs), rank(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = math.sqrt(sum((a - mx) ** 2 for a in rx)); sy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return cov / (sx * sy) if sx and sy else None


def top_recurring(texts: list[str], k: int = 20) -> list[tuple[tuple, int]]:
    seeds = Counter()
    for t in texts:
        seeds.update(ngrams(words(t)))
    return [(g, c) for g, c in seeds.most_common() if c >= 2][:k]


def perplexities(texts: list[str], model_id: str) -> list[float | None]:
    import mlx.core as mx
    from mlx_lm import load
    model, tok = load(model_id)
    out = []
    for t in texts:
        ids = tok.encode(t)
        if len(ids) < 3:
            out.append(None); continue
        x = mx.array([ids])
        logits = model(x[:, :-1])
        lp = logits - mx.logsumexp(logits, axis=-1, keepdims=True)
        nll = -mx.take_along_axis(lp, x[:, 1:, None], axis=-1).mean()
        out.append(round(math.exp(float(nll)), 2))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--ppl-model")
    a = ap.parse_args(argv)
    run = Path(a.runs_dir) / a.run_id
    envs = [json.loads(l) for l in (run / "envelopes.jsonl").read_text().splitlines()]
    by = defaultdict(list)
    for e in envs:
        by[e["arm"]].append(e)
    ppl = dict(zip((e["call_id"] for e in envs), perplexities([e["raw_text"] for e in envs], a.ppl_model))) \
        if a.ppl_model else {}

    rows = {}
    for arm, es in sorted(by.items()):
        texts = [e["raw_text"] for e in es]
        filler = [sum(1 for c in t if c in "\n \t﻿") / max(1, len(t)) for t in texts]
        ws = [words(t) for t in texts]
        rho = [spearman(list(range(len(e["dream"]["commit_step"]))), e["dream"]["commit_step"]) for e in es]
        rho = [r for r in rho if r is not None]
        p = [ppl.get(e["call_id"]) for e in es if ppl.get(e["call_id"]) is not None]
        rows[arm] = {
            "n": len(es),
            "filler_share": round(sum(filler) / len(filler), 3),
            "words_mean": round(sum(map(len, ws)) / len(ws), 1),
            "distinct_word_ratio": round(len({w for x in ws for w in x}) / max(1, sum(map(len, ws))), 3),
            "commit_rho_mean": round(sum(rho) / len(rho), 3) if rho else None,
            "ppl_median": sorted(p)[len(p) // 2] if p else None,
            "top_recurring": [[" ".join(g), c] for g, c in top_recurring(texts)],
        }

    alphas = sorted({float(k.split("-a")[1]) for k in rows if "-a" in k and not k.startswith("baseline")})
    top = f"{alphas[-1]:g}" if alphas else None
    j = None
    if top and f"feature-a{top}" in rows and f"random-a{top}" in rows:
        f = {g for g, _ in rows[f"feature-a{top}"]["top_recurring"]}
        r = {g for g, _ in rows[f"random-a{top}"]["top_recurring"]}
        j = round(len(f & r) / len(f | r), 3) if f | r else None
    base = rows.get("baseline-a0", {})
    summary = {
        "D1_jaccard_feature_vs_random_at_top_alpha": j, "D1_predicted": "< 0.3",
        "D3_baseline_max_seeds_sharing_a_4gram": max((c for _, c in base.get("top_recurring", [])), default=1),
        "D3_predicted": "<= 3",
        "D4_commit_rho": {k: v["commit_rho_mean"] for k, v in rows.items()},
        "D4_predicted": "lower at the top alpha than at baseline",
        "D2_ppl_median": {k: v["ppl_median"] for k, v in rows.items()} if ppl else "not computed (pass --ppl-model)",
        "D2_predicted": "rises with alpha; random above feature at alpha 0.5",
    }
    (run / "readout.json").write_text(json.dumps({"arms": rows, "summary": summary}, indent=2, ensure_ascii=False))
    print(f"{'arm':14} {'n':>3} {'filler':>7} {'words':>6} {'distinct':>8} {'rho':>6} {'ppl':>8}")
    for arm, r in rows.items():
        print(f"{arm:14} {r['n']:>3} {r['filler_share']:>7} {r['words_mean']:>6} {r['distinct_word_ratio']:>8} "
              f"{r['commit_rho_mean']!s:>6} {r['ppl_median']!s:>8}")
    for arm, r in rows.items():
        print(f"\n{arm} top recurring 4-grams (seeds): " + "; ".join(f"{g} ({c})" for g, c in r["top_recurring"][:6]))
    print("\n" + json.dumps(summary, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
