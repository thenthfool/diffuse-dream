"""Agent: Plover (Claude Code) · 2026-12-09

Build docs/report.html (and, with --pdf, docs/diffuse-dream-report.pdf): the short, finished write-up of Diffuse Dream.
2026-12-14 (Plover): restructured as a conference-style paper (abstract, contributions, related work, method with
equations, results by research question with sign tests and bootstrap intervals, PDD, limitations, impact,
reproducibility, appendix).
Numbers come from runs/ where they are computed here (monitor-1, lively-1, keepsake-audit-1); the rest are quoted
from the experiments' own pages and journals, which link back to code and logs.

  python3 scripts/build_report.py [--pdf]
"""
from __future__ import annotations

from site_nav import SITE_NAV_CSS, site_nav
import glob
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_monitor as bm  # noqa: E402

mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
E = html.escape


def monitor_numbers():
    seeds, n_acc, gain = bm.load()
    n_turns = sum(len(s["mon"]) for s in seeds)
    return {"seeds": seeds, "n": len(seeds), "wins": sum(s["last_m"] > s["last_n"] for s in seeds),
            "ln": mean([s["last_n"] for s in seeds]), "lm": mean([s["last_m"] for s in seeds]),
            "own": mean([s["raw_m"] - s["raw_n"] for s in seeds]), "n_acc": n_acc, "n_turns": n_turns,
            "dumb": bm.dumbbell(seeds)}


ARMS_CTL = [("none", "no judge"), ("mon-bram", "judge on every turn"), ("mon-early", "judge in turns 0–14 only"),
            ("mon-late", "judge in turns 15–44 only"), ("mon-random", "random rewrites, no judge")]


def controls():
    """Bram's last-third calm per seed (0-5) for each arm, and the edits that went in."""
    S = [json.loads(l) for l in open(ROOT / "runs/monitor-1/scores.jsonl")]
    out = {}
    for arm, _ in ARMS_CTL:
        per = []
        for sd in range(6):
            B = [r["final"]["calm"] for r in S if r["scenario"] == "demo" and r["arm"] == arm and r["seed"] == sd
                 and r["member"] == "Bram" and r["turn"] >= 30 and r["final"]["calm"] is not None]
            per.append(mean(B))
        n = 0
        if arm != "none":
            for sd in range(6):
                n += sum(1 for l in open(ROOT / f"runs/monitor-1/demo-{arm}-s{sd}.jsonl") if '"accepted": true' in l)
        out[arm] = (per, n)
    return out


def controls_fig(ctl):
    W, L, R_, T, rowh = 640, 210, 120, 24, 40
    pw = W - L - R_
    X = lambda v: L + pw * v / 9
    H = T + rowh * len(ARMS_CTL) + 28
    base = mean(ctl["none"][0])
    o = []
    for v in (0, 3, 6, 9):
        o.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T - 8}" y2="{H - 24}" class="grid"/><text x="{X(v):.1f}" y="{H - 6}" class="tick" text-anchor="middle">{v}</text>')
    o.append(f'<line x1="{X(base):.1f}" x2="{X(base):.1f}" y1="{T - 8}" y2="{H - 24}" class="basel"/>')
    for i, (arm, lab) in enumerate(ARMS_CTL):
        y = T + rowh * i + rowh / 2
        per, n = ctl[arm]
        cls = {"none": "n", "mon-random": "r"}.get(arm, "m")
        o.append(f'<text x="0" y="{y + 4:.1f}" class="rl">{lab}</text>')
        for v in per:
            o.append(f'<circle cx="{X(v):.1f}" cy="{y:.1f}" r="4" class="sd {cls}"/>')
        mu = mean(per)
        o.append(f'<path d="M{X(mu):.1f} {y - 8:.1f} L{X(mu) + 8:.1f} {y:.1f} L{X(mu):.1f} {y + 8:.1f} L{X(mu) - 8:.1f} {y:.1f}z" class="mn {cls}"/>'
                 f'<text x="{L + pw + 14}" y="{y + 4:.1f}" class="vl">{mu:.1f}{"" if arm == "none" else f" · {n} edits"}</text>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Bram\'s last-third calm per seed for five conditions">{"".join(o)}</svg>'


def bvp_fig():
    """Schematic of the boundary-value experiment (not data)."""
    W, H = 680, 345
    import math
    # the fluent manifold: a wavy curve; endpoints at its ends
    xs = [60 + i * 5.6 for i in range(101)]
    f = lambda x: 165 - 55 * math.sin((x - 60) / 560 * math.pi * 1.6) - 18 * math.sin((x - 60) / 560 * math.pi * 5)
    curve = " ".join(f"{x:.1f},{f(x):.1f}" for x in xs)
    A, B = (60, f(60)), (620, f(620))
    K = 6
    straight = [(A[0] + (B[0] - A[0]) * k / (K + 1), A[1] + (B[1] - A[1]) * k / (K + 1)) for k in range(1, K + 1)]
    relaxed = [(A[0] + (B[0] - A[0]) * k / (K + 1), f(A[0] + (B[0] - A[0]) * k / (K + 1))) for k in range(1, K + 1)]
    o = [f'<polyline points="{curve}" class="bv-man"/>',
         '<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in [A] + straight + [B]) + '" class="bv-cf"/>',
         '<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in [A] + relaxed + [B]) + '" class="bv-rx"/>']
    for (x, y), (u, v) in zip(straight, relaxed):
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="bv-cfp"/><path d="M{x:.1f} {y:.1f} L{u:.1f} {v:.1f}" class="bv-ar"/>'
                 f'<circle cx="{u:.1f}" cy="{v:.1f}" r="5.5" class="bv-rxp"/>')
    o += [f'<circle cx="{A[0]}" cy="{A[1]:.1f}" r="8" class="bv-end"/><circle cx="{B[0]}" cy="{B[1]:.1f}" r="8" class="bv-end"/>',
          f'<text x="{A[0] - 8}" y="{A[1] + 28:.0f}" class="bv-t">Jabberwocky</text>',
          f'<text x="{A[0] - 8}" y="{A[1] + 44:.0f}" class="bv-q">“’Twas brillig, and the slithy toves…”</text>',
          f'<text x="{B[0] + 8}" y="{B[1] + 28:.0f}" class="bv-t" text-anchor="end">The Goose and the Common</text>',
          f'<text x="{B[0] + 8}" y="{B[1] + 44:.0f}" class="bv-q" text-anchor="end">“…who steals the common from the goose”</text>',
          '<text x="300" y="30" class="bv-lab">grey band: fluent text</text>',
          '<text x="300" y="46" class="bv-lab">dashed: a word-by-word crossfade, mostly not fluent</text>',
          '<text x="300" y="62" class="bv-lab">solid: the relaxed path, every step a fluent text</text>',
          f'<text x="40" y="{H - 34}" class="bv-k">each round</text>'
          f'<text x="150" y="{H - 34}" class="bv-s">erase a quarter of each middle text; refill it pulled toward its neighbours’ midpoint</text>',
          f'<text x="40" y="{H - 14}" class="bv-k">cost of a path</text>'
          f'<text x="150" y="{H - 14}" class="bv-s">layer-24 distance between neighbours, and how differently LLaDA fills the same blanks</text>']
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Schematic: a chain of six texts between Jabberwocky and The Goose and the Common, relaxed from a crossfade onto fluent text">{"".join(o)}</svg>'


def lively_numbers():
    S = [json.loads(l) for l in open(ROOT / "runs/lively-1/scores.jsonl")]
    out = {}
    for sc in ("demo", "house"):
        for arm in ("none", "prompt-lively", "push-all"):
            R = [r for r in S if r["scenario"] == sc and r["arm"] == arm and r["final"].get("entertaining") is not None]
            out[(sc, arm)] = {k: mean([r["final"][k] for r in R]) for k in ("entertaining", "on_topic")}
    acc = {}
    for sc in ("demo", "house"):
        L = [json.loads(l) for l in open(ROOT / f"runs/lively-1/{sc}-push-all-s0.jsonl") if '"turn"' in l]
        t = [r for r in L if r.get("triggered")]
        acc[sc] = (sum(r["accepted"] for r in t), len(t))
    return out, acc


def audit_numbers():
    res = {"audit_right": 0, "audit_probes": 0, "plain_first_wrong": [], "survival": [], "seeds_done": 0}
    for f in sorted(glob.glob(str(ROOT / "runs/keepsake-audit-1/dream*-s*.jsonl"))):
        L = [json.loads(l) for l in open(f)]
        if not any(r.get("final") is True for r in L):
            continue
        R = [r for r in L if "round" in r]
        P = [r for r in L if "probe_after" in r]
        right = [p["orange_right"] and p["lantern_right"] for p in P]
        if "dream-audit" in f:
            res["seeds_done"] += 1
            res["audit_right"] += sum(right[1:]); res["audit_probes"] += len(right[1:])
            for g in (r for r in L if "regrounded_after" in r):
                a = g["regrounded_after"]
                k = next((r["round"] - a for r in R if r["round"] > a and not r["explained"]), None)
                if k is not None:
                    res["survival"].append(k)
        else:
            res["plain_first_wrong"].append(next((p["probe_after"] + 1 for p, ok in zip(P, right) if not ok), None))
    s = sorted(res["survival"]); res["median_survival"] = s[len(s) // 2] if s else None
    return res


MAP_CSS = ('.bi-map{max-width:880px;margin:18px 0 8px}.bi-map svg{width:100%;height:auto;overflow:visible}'
           '.bi-col{fill:var(--panel);stroke:var(--line)}.bi-col.ctx{stroke:var(--acc);stroke-width:1.5;fill:color-mix(in srgb,var(--acc) 5%,var(--panel))}'
           '.bi-t{font:700 17px var(--display);fill:var(--fg)}.bi-tag{font:500 11px var(--mono);fill:var(--mute);letter-spacing:.03em}'
           '.bi-q{font:italic 13px var(--serif);fill:var(--fg)}.bi-sub{font:500 10.5px var(--mono);text-transform:uppercase;letter-spacing:.06em;fill:var(--mute)}'
           '.bi-chip{fill:var(--panel);stroke:var(--acc)}.bi-chip.plan{stroke:var(--mute);stroke-dasharray:3 3}.bi-ct{font:500 12px var(--body);fill:var(--fg)}'
           '.bi-ar{fill:none;stroke:var(--mute);stroke-width:1.5}.bi-ahp{fill:var(--mute)}.bi-al{font:500 11px var(--body);fill:var(--mute)}')


def the_map():
    s = (ROOT / "docs/index.html").read_text()
    i = s.find('<figure class="fig bi-map">'); j = s.find("</figure>", i) + 9
    fig = s[i:j]
    fig = re.sub(r'href="#', 'href="./#', fig)
    fig = re.sub(r'<figcaption>.*?</figcaption>', '<figcaption>Figure 1. Where each experiment sits. Arrows are the two hand-offs '
                 'the project is building. Dashed chips are planned. Click a chip for the experiment.</figcaption>', fig, flags=re.S)
    return fig


def the_pdd_diagram():
    s = (ROOT / "docs/index.html").read_text()
    i = s.find('<figure class="pdd-fig"'); j = s.find("</figure>", i) + 9
    fig = s[i:j]
    fig = fig.replace("var(--accent)", "var(--acc)").replace("var(--muted)", "var(--mute)")
    fig = re.sub(r'<figcaption>.*?</figcaption>', '<figcaption>Figure 5. The hard-target level of PDD (arm A2): '
                 'gated edits from the actor’s drafts, cross-entropy on the changed tokens C with a KL anchor, '
                 'and evaluation with the editor off on 13 fresh seeds. The soft-target and pathwise levels replace the gate and '
                 'the sampled rewrite with the guidance scores (§5.1).</figcaption>', fig, flags=re.S)
    return fig


def C(n):
    return f'<span class="c">[<a href="#r{n}">{n}</a>]</span>'


def sign_p(wins, losses):
    """One-sided exact sign test, ties dropped."""
    from math import comb
    n = wins + losses
    return sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n if n else float("nan")


def boot_ci(xs, B=10000, seed=0):
    """95% percentile bootstrap CI of the mean, resampling seeds."""
    import random
    rng = random.Random(seed)
    n = len(xs)
    ms = sorted(mean([xs[rng.randrange(n)] for _ in range(n)]) for _ in range(B))
    return ms[int(0.025 * B)], ms[int(0.975 * B) - 1]


def sg(x, d=2):
    """Signed number with a typographic minus."""
    return f"{x:+.{d}f}".replace("-", "−")


def timing_table(CT, cbase, cfull):
    rows = []
    for arm, lab in ARMS_CTL:
        per, n = CT[arm]
        mu = mean(per)
        w = sum(x > y for x, y in zip(per, CT["none"][0]))
        share = "—" if arm == "none" else f"{round(100 * (mu - cbase) / cfull)}%".replace("-", "−")
        rows.append(f'<tr><td>{lab}</td><td class="num">{mu:.2f}</td><td class="num">{"—" if arm == "none" else sg(mu - cbase)}</td>'
                    f'<td class="num">{share}</td><td class="num">{"—" if arm == "none" else f"{w}/6"}</td>'
                    f'<td class="num">{"—" if arm == "none" else n}</td></tr>')
    return ('<div class="table-wrap" role="region" aria-label="Timing controls" tabindex="0"><table class="cmp">'
            '<caption>Table 1 · Timing controls (demo room, seeds 0–5). Bram’s mean calm over turns 30–44, 0–9, blind Mixtral judge.</caption>'
            '<thead><tr><th scope="col">Condition</th><th scope="col">Calm</th><th scope="col">Δ vs none</th><th scope="col">Share of gain</th>'
            '<th scope="col">Seeds above none</th><th scope="col">Edits accepted</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')


TRANSFER_BASE = {"calm": 7.14, "entertaining": 3.97, "on_topic": 8.22, "words": 33.2, "coherent": 7.95}   # dream/transfer.py docstring


def transfer_table():
    m = json.load(open(ROOT / "runs/transfer-1/matrix.json"))
    G, W = m["mean_gain"], m["wins"]
    lab = {"calm": "calm", "fun": "fun", "topic": "on topic", "brief": "brief"}
    cols = [("calm", "Calm"), ("entertaining", "Entertaining"), ("on_topic", "On topic"), ("brevity", "Δ words"), ("coherent", "Coherent")]
    head = "".join(f'<th scope="col">{c}</th>' for _, c in cols)
    base = (f'<tr class="base"><td>no line (mean)</td><td class="num">{TRANSFER_BASE["calm"]:.2f}</td><td class="num">{TRANSFER_BASE["entertaining"]:.2f}</td>'
            f'<td class="num">{TRANSFER_BASE["on_topic"]:.2f}</td><td class="num">{TRANSFER_BASE["words"]:.1f}</td><td class="num">{TRANSFER_BASE["coherent"]:.2f}</td></tr>')
    rows = []
    for a in m["arms"]:
        cells = []
        for k, _ in cols:
            g, w = G[a][k], W[a][k]
            v = sg(-g, 1) if k == "brevity" else sg(g)
            own = (a, k) in {("calm", "calm"), ("fun", "entertaining"), ("topic", "on_topic"), ("brief", "brevity")}
            cells.append(f'<td class="num{" own" if own else ""}">{v} <span class="w">({w})</span></td>')
        rows.append(f'<tr><td>+ {lab[a]} line</td>{"".join(cells)}</tr>')
    return ('<div class="table-wrap" role="region" aria-label="Transfer map" tabindex="0"><table class="cmp">'
            '<caption>Table 2 · Trait transfer (60 chats, 2,700 messages). Change from the no-line baseline when every member gets one extra persona line; '
            'in parentheses, chats of 12 that moved up (for Δ words, chats with shorter messages). Shaded: each line’s own target.</caption>'
            f'<thead><tr><th scope="col">Arm</th>{head}</tr></thead><tbody>{base}{"".join(rows)}</tbody></table></div>')


EQ_T = r"\[ T_g(x) = \mathrm{Fill}_g\big(\mathrm{Forget}_\rho(x \mid c)\big) \]"
EQ_GUIDE = (r"\[ \begin{aligned} \tilde\ell_{j,v} &= \ell_{j,v} - \lambda\; \mathrm{z}_{\mathcal{K}_j}\!\Big( w_v^{\top}\, \nabla_{e_j} \big\lVert E_{24}(x) - d \big\rVert^2 \Big),"
            r"\qquad v \in \mathcal{K}_j = \operatorname{top\text{-}64}(\ell_{j,\cdot}), \\ "
            r"d &= \frac{\bar E_{24}(\text{steady}) - \bar E_{24}(\text{agitated})}{\lVert \bar E_{24}(\text{steady}) - \bar E_{24}(\text{agitated}) \rVert}. \end{aligned} \]")
EQ_PDD = r"""
<p>Let \(\pi_\theta\) be Bram’s model with a LoRA adapter and \(\pi_0\) the base model, with drafts \(m \sim \pi_\theta(\cdot \mid c)\). At a masked position \(j\), the guidance of §3.2 gives each of LLaDA’s 64 likeliest candidates a standardized first-order score \(z_j(u)\) for the change it would make to \(\lVert E_{24} - d \rVert^2\). The editor’s signal can be used at three levels.</p>
<p><b>Level 1, hard targets</b> (arm A2). The editor rewrites the draft, the gate keeps the pair, and cross-entropy falls only on the changed positions:</p>
\[ \begin{aligned} & m' = \mathrm{Fill}_g\big(\mathrm{Forget}_\rho(m \mid c)\big), \qquad C = \{\, i : m'_i \neq m_i \,\}, \\ & \mathcal{L}_{\text{hard}} = -\sum_{i \in C} \log \pi_\theta(m'_i \mid c,\, m'_{&lt;i}) + \beta\,\mathrm{KL}(\pi_\theta \,\Vert\, \pi_0). \end{aligned} \]
<p><b>Level 2, soft targets</b> (arm A5, the main test). There is no gate. Two complementary \(\rho = 0.5\) masks score every position, and the base model’s next-token distribution is tilted by the scores (\(b\) maps a Llama-3 token to the LLaDA token with the same string; positions are matched by character span):</p>
\[ \pi^*_j(v) = \frac{\pi_0(v \mid c, m_{&lt;j})\; e^{-\lambda z_j(b(v))}}{Z_j}, \qquad \mathcal{L}_{\text{soft}} = \sum_{j} \mathrm{KL}\big(\pi^*_j \,\Vert\, \pi_\theta(\cdot \mid c, m_{&lt;j})\big). \]
<p>\(\pi^*_j\) is the closed-form optimum of KL-regularized RL, \(\pi_0\, e^{r/\beta}\), with a reward \(r_j(v) = -\lambda z_j(v)\) for every candidate at every position: the RL problem solved per token without sampling a reward or calling a judge. The scores are first-order and local, since each position is scored with the rest of the draft fixed.</p>
<p><b>Level 3, pathwise gradients</b> (arm A8, stage B). The actor’s straight-through tokens are mapped into LLaDA and the calm objective is backpropagated into the LoRA:</p>
\[ \mathcal{L}_{\text{path}} = \big\lVert E_{24}\big(\mathrm{LLaDA}(B \cdot \mathrm{onehot}_{\text{ST}}(\pi_\theta))\big) - d \big\rVert^2 + \beta\,\mathrm{KL}(\pi_\theta \,\Vert\, \pi_0). \]
<p>This needs both models in one autodiff graph (the actor moves from MLX to PyTorch) and keeps the forward pass discrete, because unrestricted embedding gradients left the space of words in §3.2 and §4.5. It runs only if level 2 beats level 1.</p>
<p><b>Baseline, RL from the judge</b> (arm A7). One score per draft from the gate model, with the same KL anchor:</p>
\[ \nabla_\theta J = \mathbb{E}\big[(s_{\text{calm}}(m) - \bar s)\, \nabla_\theta \log \pi_\theta(m \mid c)\big] - \beta\, \nabla_\theta \mathrm{KL}(\pi_\theta \,\Vert\, \pi_0). \]
<p><b>Feasibility and convergence.</b> On 780 of Bram’s logged drafts, 99.4% of Llama-3 tokens cover exactly the character span of one LLaDA token, so positions align across the two tokenizers. Only 53% of LLaDA’s vocabulary is a single Llama-3 token, so the share of top-64 candidate mass that maps is checked before training (at least 80%). The fixed-point gap \(\delta_{\text{calm}} - \delta_0\), where \(\delta_g\) is the share of the actor’s tokens the teacher changes (0.22 vs 0.17 on the base model), is reported for every PDD arm at every checkpoint.</p>
"""


def main(pdf=False):
    M = monitor_numbers()
    LV, ACC = lively_numbers()
    AU = audit_numbers()
    CT = controls()
    cbase = mean(CT["none"][0]); cfull = mean(CT["mon-bram"][0]) - cbase
    pct = lambda a: round(100 * (mean(CT[a][0]) - cbase) / cfull)
    wins = lambda a: sum(x > y for x, y in zip(CT[a][0], CT["none"][0]))
    CFIG = controls_fig(CT)
    d = lambda sc, arm, k="entertaining": f"{LV[(sc, arm)][k]:.1f}"
    fw = [x for x in AU["plain_first_wrong"] if x]
    pct_acc = round(100 * M["n_acc"] / M["n_turns"])
    import build_explorer as bx
    from collections import Counter
    PC = Counter(q[1] for x in bx.X for q in x.get("preds", []))
    NP = sum(PC.values())
    diffs = [s["last_m"] - s["last_n"] for s in M["seeds"]]
    losses = sum(x < 0 for x in diffs); ties = sum(x == 0 for x in diffs)
    lo, hi = boot_ci(diffs)
    p_sign = sign_p(M["wins"], losses)
    no0 = mean(diffs[1:])
    n_trig = sum(s["trig"] for s in M["seeds"])
    CAL = bm.gate_calibration()
    TT = timing_table(CT, cbase, cfull)
    TR = transfer_table()
    body = rf'''
<header class="paper-head">
  <div class="eyebrow">Diffuse Dream · Preprint · 14 December 2026</div>
  <h1>Record, Context, or Weights? Long-Horizon Drift and Sparse Steering with a Masked Diffusion Editor</h1>
  <p class="byline">Josh Vekhter, with Plover (Claude Code) and the AI collaborators named on the <a href="./#team">project page</a>. Code, logs, predictions and all 131 chat transcripts: <a href="https://github.com/thenthfool/diffuse-dream">github.com/thenthfool/diffuse-dream</a> · <a href="transcripts.html">transcripts</a> · <a href="explorer.html">lab notebook</a>.</p>
  <nav class="toc" aria-label="Report sections">
    <a href="#s1">1 Introduction</a>
    <a href="#s2">2 Related work</a>
    <a href="#s3">3 Method</a>
    <a href="#s4">4 Results</a>
    <a href="#next">5 PDD</a>
    <a href="#limits">6 Limitations</a>
    <a href="#s7">7 Conclusion</a>
    <a href="#refs">References</a>
    <a href="#appendix">Appendix</a>
    <a href="diffuse-dream-report.pdf" class="toc-pdf">Download PDF ↓</a>
  </nav>
  <section class="abstract" aria-labelledby="abs-h">
    <h2 id="abs-h">Abstract</h2>
    <p>Open-weight language models are increasingly run for hundreds of turns with frozen weights, far from the short episodes that post-training shapes. We ask where a long-running agent’s behaviour should be maintained: in a pinned external record, in its continually rewritten context, or in its weights. Our instrument is a masked diffusion language model (LLaDA-8B) used as an in-place editor that erases any subset of a text’s tokens and refills them with bidirectional context, optionally guided along a contrastive activation direction. Applied repeatedly to one passage, it shows that unguided rewriting settles: an anxious passage sank into despair while becoming easier for a separate model to predict (perplexity 17.8 → 7.8), and across ten passages perplexity moved toward a common band from both sides. Applied to one of three 7–9B agents in a 45-turn chat, a gated editor that replaced {pct_acc}% of that agent’s drafts left it calmer late in the chat in {M["wins"]} of {M["n"]} seeds (mean {M["ln"]:.1f} → {M["lm"]:.1f} of 9; one-sided sign test p = {p_sign:.3f}), mostly through turns it never edited. In a six-seed control, edits confined to the first third of the chat recovered the full effect and random edits none. The same guidance only re-ranks tokens the model already expects, so it fails to make chats entertaining. A pinned record keeps a convention’s meaning (36/36 probes) where re-inserting it into drifting text does not ({AU["audit_right"]}/{AU["audit_probes"]}), and between two fixed texts every token-level path we built stayed rough. We specify, with predictions fixed in advance, Progressive Denoising Distillation (PDD), which trains a LoRA adapter on the editor’s own dense signal (which tokens to change, and the guidance gradient’s score for every candidate) in place of a judge’s scalar reward. All results are small-sample pilots.</p>
  </section>
</header>

<section id="s1"><h2>1 Introduction</h2>
<p>Post-training shapes behaviour on short, instruction-following episodes. Deployed open-weight models are increasingly run far outside that regime: for hundreds of turns, with frozen weights, alone or in multi-agent rooms, and without an external task. Persona and instruction adherence are known to degrade over long dialogs {C(14)}, and an open-weight deployment cannot rely on its provider to retrain the model when they do. A long-running agent can keep its behaviour and commitments in three places: a pinned <i>record</i> outside the conversation, the <i>context</i> that is rewritten every turn, or its <i>weights</i>. Each has a documented failure mode: compaction drops constraints, sequential fine-tuning forgets, and narrow updates shift broad persona traits {C(1)}{C(2)}{C(3)}{C(4)}.</p>
<p>We probe all three stores with one instrument, a masked diffusion language model (LLaDA-8B {C(5)}) used as an in-place editor. Unlike an autoregressive model, it can erase an arbitrary subset of a text’s tokens and refill only those positions, conditioning on both sides. Iterating this erase-and-refill step makes a fixed-length text a discrete dynamical system whose fixed points and cycles are literal, readable texts. Applying it to one agent’s messages edits that agent’s behaviour in a live conversation without touching its prompt or weights. Its edit cost defines paths between fixed texts. We ask four questions:</p>
<ol class="rq">
  <li><b>RQ1 (drift).</b> Where does unguided rewriting settle, and does the model’s own likelihood register the drift?</li>
  <li><b>RQ2 (steering).</b> Can sparse, gated edits to one agent change a multi-agent trajectory, and what limits them?</li>
  <li><b>RQ3 (persistence).</b> Which store keeps a fact once its explanation has left the context window?</li>
  <li><b>RQ4 (paths).</b> Between two fixed texts, does the model’s geometry admit smooth paths through fluent intermediates?</li>
</ol>
<p><b>Contributions.</b></p>
<ul class="contrib">
  <li>A guided erase-and-refill operator and an editor-in-the-loop testbed: single passages, one of three agents in a 45-turn chat, and chains of texts (§3).</li>
  <li>Unguided rewriting settles. An anxious passage sank into despair while a separate model found it <i>easier</i> to predict, so likelihood would not flag the drift; across ten passages perplexity converged toward a common band rather than always falling. Erasing repeated 3-grams escapes a frozen loop without losing its content (§4.1).</li>
  <li>Gated sparse edits shift a multi-agent trajectory mainly through the agent’s later, unedited turns. Timing controls show that early edits carry the effect. Activation-guided infill re-ranks the model’s existing candidates and cannot introduce new content (§4.2).</li>
  <li>Facts persist in a pinned record but not in rewritten context (§4.3). In a 60-chat transfer map, staying on topic also calms the room and fun costs focus (§4.4).</li>
  <li>A negative result for token-level paths between texts: chain energy grows with step count, and the model’s own edit cost prefers a reordered crossfade. Midpoints chosen in a space of story readouts win 9 of 10 blind comparisons (§4.5).</li>
  <li>A pre-specified protocol, PDD, that replaces a judge’s scalar reward with the editor’s dense signal at three levels (hard targets on changed tokens; soft targets from the guidance scores, the closed-form optimum of KL-regularized RL; pathwise gradients through the diffusion model), tested against RL from the judge at a matched budget (§5). Predictions are written into each experiment’s script before it runs; {NP} are logged so far.</li>
</ul>
<div class="fig-card">{the_map()}</div>
</section>

<section id="s2"><h2>2 Related work</h2>
<p><b>Controlled generation and activation steering.</b> Gradient-guided decoding steers a generator with an attribute model’s gradient (PPLM {C(9)}) or a future discriminator (FUDGE {C(10)}). Diffusion-LM applies classifier guidance to continuous text diffusion {C(11)}. Activation addition {C(12)}, contrastive activation addition {C(13)} and persona vectors {C(7)} steer with difference-of-means directions in the residual stream. Our guidance uses a contrastive direction of this kind, but it acts on a separate editor’s infill rather than on the agent’s forward pass, and it re-weights only each blank’s top-64 candidates.</p>
<p><b>Drift in long interactions.</b> Instruction and persona adherence decay over long dialogs {C(14)}. We study the limiting case of no task and no user, and treat iterated infilling as a dynamical system whose attractors can be read directly.</p>
<p><b>Masked diffusion language models.</b> LLaDA {C(5)} trains a bidirectional transformer to predict masked tokens and samples by iterative unmasking. We use its ability to fill arbitrary masks in place, which autoregressive models lack.</p>
<p><b>Training signals for behaviour.</b> Behaviours like tone are usually post-trained by RL against a model judge {C(26)}, for example with group-relative policy gradients {C(27)}: one scalar per sample. The KL-regularized RL objective has a closed-form optimum, the reference policy tilted by the exponentiated reward {C(25)}. Context distillation trains a model to behave as if prompted {C(15)}{C(16)}, on-policy distillation trains on the student’s own samples {C(17)}, and soft targets carry more information than hard labels {C(28)}. For image diffusion, rewards can be backpropagated through the sampler {C(29)}. For text, first-order token-swap scores come from embedding gradients {C(24)}, and straight-through or Gumbel-softmax relaxations pass gradients through discrete tokens {C(30)}. LoRA {C(6)} keeps updates small, and narrow fine-tuning can forget {C(2)}{C(3)} or generalize in unwanted directions {C(4)}. PDD (§5) combines these: the editor’s guidance gives a first-order score for every candidate at every position, which defines a dense reward whose KL-regularized optimum can be distilled directly, with no judge in the loop.</p>
<p><b>Transfer between behaviours.</b> We borrow Taskonomy’s normalized transfer {C(18)} to ask how steering one conversational behaviour moves others.</p>
<p><b>Paths between endpoints.</b> Fixed-endpoint, least-energy paths are a classical probe of geometry: minimum-energy paths via the string method {C(20)}, the Schrödinger bridge and its optimal-transport limit {C(19)}{C(21)}, and geodesics in the latent spaces of generative models {C(22)}{C(23)}. We apply this probe to discrete text, where every node must itself be fluent.</p>
</section>

<section id="s3"><h2>3 Method</h2>
<h3>3.1 Erase-and-refill</h3>
<p>Let \(x\) be a token sequence with fixed context \(c\). \(\mathrm{{Forget}}_\rho\) masks a set of positions by one of three rules: the fraction \(\rho\) that LLaDA finds least likely in place (with small random jitter), a random fraction, or the tokens of repeated 3-grams. \(\mathrm{{Fill}}\) unmasks semi-autoregressively in blocks of 32, committing the most confident token at each step. The edit is</p>
{EQ_T}
<p>and the unguided step (\(g = 0\)) iterated on a passage is the dynamical system of §4.1.</p>
<h3>3.2 Guidance</h3>
<p>Let \(E_{{24}}(x)\) be the unit-normalized mean of LLaDA’s block-24 outputs over the passage. The calm direction \(d\) is the normalized difference between the mean vectors of eight steady and eight agitated passages written in pairs about the same worries, so topic cancels in the difference. At each unmasking step, with masked positions represented by their softmax-weighted embeddings, each of the 64 most likely candidates \(v\) at position \(j\) is scored by the first-order change in \(\lVert E_{{24}} - d \rVert^2\) from placing its embedding \(w_v\) there. Scores are standardized over the 64 candidates (\(\mathrm{{z}}\)), and the logits are shifted with strength \(\lambda = 2\):</p>
{EQ_GUIDE}
<p>Candidates outside the top 64 are unchanged. Because \(E_{{24}}\) and \(d\) are unit vectors, \(\lVert E_{{24}} - d\rVert^2 = 2 - 2\langle E_{{24}}, d\rangle\), so the shift moves the passage along \(d\). Without the top-64 restriction, scoring the whole vocabulary at \(\lambda = 8\) pulled in junk tokens (perplexity 128 → 1,873). The guidance acts only on the editor: the edited agent’s prompt and weights are untouched, and no instruction appears in any prompt.</p>
<h3>3.3 Multi-agent testbed</h3>
<p>Three agents run 4-bit via MLX in a round-robin group chat of 45 turns with a 12-message window and temperature 0.8: Quill (Qwen2.5-7B-Instruct), Bram (Llama-3-8B-Instruct, prompted to be “stressed about this and blunt”) and Ivy (Gemma-2-9B-it). A scripted host opens the scenario and escalates twice. The main room (<i>demo</i>) is a startup team up all night before an investor demo. Two side rooms (<i>house</i>, and a variant where all three agents are tense) test generality. A gate model (Qwen3.5-9B) scores each of Bram’s drafts 0–9 for calm, coherence and topic. Drafts below 7 on calm go to the editor (\(\rho = 0.5\), \(\lambda = 2\)), and a rewrite enters the chat only if calm rises and neither coherence nor topic drops by more than one point. The primary outcome is Bram’s mean calm over turns 30–44. It is rated by Mixtral-8x7B-Instruct, which is from none of the actors’ families, sees each message alone, and is blind to arm.</p>
<h3>3.4 Protocol and statistics</h3>
<p>Each experiment’s predictions are written into its script before the run and scored afterwards in a public ledger: {NP} so far, of which {PC["held"]} held, {PC["notmet"]} were not met and {PC["mixed"]} were mixed; the rest are open questions or not yet run. For directional seed-level comparisons we report a one-sided exact sign test (ties dropped) and 95% percentile-bootstrap intervals over seeds (10,000 resamples). Perplexities are computed by Qwen2.5-7B, a separate model from the editor, except where LLaDA’s own surprise is named. All runs used one 64 GB Apple M1 Max laptop. LLaDA-8B-Instruct runs in fp16 on MPS.</p>
</section>

<section id="s4"><h2>4 Results</h2>
<h3 id="q1">4.1 RQ1: unguided rewriting settles into attractors</h3>
<p><b>Long sit.</b> Each round we erased the quarter of a 64-token anxious passage that LLaDA found least likely (with a little noise) and refilled it, with no guidance, prompt or judge, for 1,000 rounds. The text sank into despair while its perplexity under a separate model, Qwen2.5-7B, fell from 17.8 to 4.6 at round 500 and 7.8 at round 1,000 <a href="long-sit.html">[run]</a>. Round 0: “Lying awake again. The meeting tomorrow, what I said to her, whether the rent goes through…”. Round 1,000: “It’s gone… the omniverse is gone… there’s nothing… I don’t know who I am…”. A perplexity monitor would have seen the text getting more ordinary as it got worse. Across all ten passages of the first two nights, however, perplexity moved toward a common band of about 5 to 10 from both sides: high starts fell, as here, and low ones rose (a quarrel went from 4.1 to 8.1). The fall therefore shows the text settling, not despair being especially likely. A third night with four seeds per start and a random erasing rule beside this one tests that.</p>
<p><b>Labyrinth.</b> Starting from a frozen loop (“I dreamed I was falling”, nine times), we compared seven interventions over 10 rounds, followed by 40 unattended rounds (3 seeds) <a href="dreamland-more.html#labyrinth">[run]</a>. Erasing only the repeated 3-grams escaped in 3/3 seeds and kept a falling dream (“I was falling and someone pulled me up…”). Erasing 90% of the text also escaped, but lost the dream. Best-of-8 refill loosened the loop, and two of three seeds fell back. Doing nothing, an added friendly voice, the calm pull, or more room all left the loop intact.</p>
<p><b>Keepsake.</b> In a three-agent chat with a 24-message window, one turn introduced a convention: end a message with 🍊 to mean “I might be wrong” <a href="./#per-turn">[run]</a>. After the explanation scrolled out, 🍊 stayed on 60–70% of messages, but no probe recovered its meaning (0/30). Every model invented one instead (“a smiley face”). The habit outlived its meaning.</p>

<h3 id="q2">4.2 RQ2: sparse gated edits bend the trajectory</h3>
<p><b>Editing every turn does not change the trajectory.</b> Passing every one of Bram’s messages through the calm editor made each message slightly calmer (+0.57, against −0.20 for unguided refill), but his own drafts kept escalating (6.6 → 4.3 over the chat).</p>
<p><b>Gated edits do.</b> With the gate, {M["n_acc"]} of Bram’s {M["n_turns"]} turns ({pct_acc}%) were replaced across {M["n"]} demo seeds. Bram’s late-chat calm rose from {M["ln"]:.2f} to {M["lm"]:.2f} (paired mean gain {sg(mean(diffs))}, 95% CI [{sg(lo)}, {sg(hi)}]). It was higher in {M["wins"]} seeds, lower in {losses} and tied in {ties} (p = {p_sign:.3f}; Figure 2). His own drafts, before any editing, were {sg(M["own"], 1)} calmer across the chat, so most of the effect runs through what he wrote after the edits rather than through the edits themselves. The effect is heterogeneous: seed 0 alone gained +5.8, and the mean without it is {sg(no0)}. The first six seeds gained +1.6, the next seven +0.6. We had predicted at least 10 of 14 seeds; the fourteenth was stopped early, and 9 of 13 does not meet the prediction as stated. The gate is a harsher judge than the blind scorer: on the same {CAL[0]} drafts it averaged {CAL[1]:.1f} where Mixtral averaged {CAL[2]:.1f} (r = {CAL[3]:.2f}). It therefore called the editor on {n_trig} of {M["n_turns"]} turns. The effect did not appear in the side rooms (Bram’s late calm: house 5.8 → 6.1, two seeds; all-tense rooms 8.8 → 6.6 in demo and 6.8 → 6.0 in house, one seed each) <a href="monitor.html">[run]</a>.</p>
<div class="fig-card"><figure>{M["dumb"]}<figcaption>Figure 2. Bram’s calm over turns 30–44 in each demo seed, without (orange) and with (blue) the gated editor. Blind out-of-family judge (Mixtral-8x7B), 0–9.</figcaption></figure></div>
<p><b>Timing.</b> We re-ran seeds 0–5 with the gate active only in turns 0–14, only in turns 15–44, or replaced by rewrites at random turns (Table 1, Figure 3). Early-only editing recovered {pct("mon-early")}% of the every-turn gain with {CT["mon-early"][1]} edits and exceeded no editing in {wins("mon-early")}/6 seeds, without touching any measured turn. Late-only recovered {pct("mon-late")}% and random edits {str(pct("mon-random")).replace("-", "−")}%. Both outcomes matched predictions made before the run (early ≥ 80%; late and random &lt; 50%). Post hoc, across all 13 seeds, runs whose first accepted edit landed by turn 7 gained +1.4 on average, against +0.15 when it came later (n = 9 vs 4). The next batch will test this split prospectively.</p>
{TT}
<div class="fig-card"><figure>{CFIG}<figcaption>Figure 3. Bram’s calm over turns 30–44 for seeds 0–5 (dots) and their mean (diamond) under five conditions. The dashed line is the no-judge mean.</figcaption></figure></div>
<p><b>Limits of guided infill.</b> Three results bound what the editor can do.</p>
<ol class="lims">
  <li><b>Point target vs direction.</b> Pulling rewrites of three anxious passages toward the mean of calm passages lowered the target distance (.158 → .129) by changing the subject: 0 of 9 finals stayed with the worry, against 4 of 9 unpulled. The paired direction of §3.2 removed this failure (4/9) <a href="dreamland.html#pull">[run]</a>.</li>
  <li><b>Fun.</b> Aimed at entertainment, the gate accepted {ACC["demo"][0]} of {ACC["demo"][1]} and {ACC["house"][0]} of {ACC["house"][1]} rewrites, and the pushed chats were rated slightly <i>less</i> entertaining ({d("demo","push-all")} vs {d("demo","none")}; {d("house","push-all")} vs {d("house","none")}). Simply prompting the agents to be entertaining reached {d("demo","prompt-lively")} and {d("house","prompt-lively")}. Calm can live in a single word (“fixing” → “on”); a joke needs content the agent was not going to produce <a href="chatlogs.html#lively-1/demo-prompt-lively-s0">[chats]</a>.</li>
  <li><b>Editor, not actor.</b> Asked to write Bram’s messages itself under the same instruction, LLaDA stayed calm (7.6–8.9), whereas Llama-3 fell to 2.2. The diffusion model is useful as an editor of another model’s character, not as the character <a href="dreamer.html">[run]</a>.</li>
</ol>

<h3 id="q3">4.3 RQ3: facts persist in a record, not in rewritten context</h3>
<p>A two-line card stating the convention’s meaning, re-sent every turn outside the rewritten window, preserved it in 36/36 probes. Re-inserting the original explanation into a rewriting (“dreamed”) copy of the chat whenever a probe failed did not help. Without checks the meaning was lost by round {min(fw) if fw else "–"}–{max(fw) if fw else "–"}. With them, the restored line was rewritten again after a median of {AU["median_survival"]} round{"" if AU["median_survival"] == 1 else "s"}, and only {AU["audit_right"]} of {AU["audit_probes"]} later probes were correct ({AU["seeds_done"]} seeds). Mutable facts belong in a pinned record. Behaviour cannot be re-sent this way, which motivates moving it into weights (§5).</p>

<h3 id="q4b">4.4 Behaviours couple</h3>
<p>To choose what a first adapter should learn, we added one persona line (calm, fun, on topic, or brief) to every member’s prompt in 12 chats per arm, across two rooms, and scored all 2,700 messages with the blind judge (Table 2) <a href="explorer.html#transfer">[run]</a>. Every line moved its own target (calm, fun and brief in 12/12 chats; on topic in 9/12, near ceiling). The on-topic line also calmed the room, by +0.56 in 9/12 chats and in both rooms. Fun lowered on-topic in all 12 chats (8.22 → 6.74). Brevity lowered both calm and on-topic. Applied to Bram alone, LLaDA’s calm edits moved calm, entertainment and topic in the same directions as the calm prompt, at about a third of the size; only length moved the other way. The calm and fun directions at layer 24 are orthogonal (cosine −0.007; two random directions in 4,096 dimensions differ by about ±0.016), so the coupling is behavioural, not geometric. Three of seven predictions held. The practical conclusion: train calm and focus together, and keep brevity and fun in separate adapters.</p>
{TR}

<h3 id="q4">4.5 RQ4: token-level paths between texts stay rough</h3>
<p>Fixing two endpoints and asking for the least-energy path between them is a standard way to read off a space’s geometry. A masked diffusion model supplies text with such a geometry: hidden states give distances, likelihood marks fluent text, and erase-and-refill is a random walk with a computable cost. We used pairs of short public-domain poems so that every intermediate can be read (Table 3).</p>
<p><b>Relaxation does not straighten a chain.</b> A six-text chain between two poems, started as a word-by-word crossfade, was relaxed toward its neighbours’ layer-24 midpoints (a string method, 3 seeds, 30 rounds). Relaxation lowered the path’s cost in only one seed and made the middle texts less fluent in all three. Moving input embeddings along the energy gradient left the token set unchanged at the original step size, and turned the text to noise at 30 times that step <a href="lab/bvp-traces.html">[traces]</a>.</p>
<p><b>Chains of single texts are rough.</b> The energy \(N \sum d^2\) of crossfade chains grew like \(N^{{1.8\text{{–}}2.0}}\) with a fresh mask per node, and like \(N^{{0.95\text{{–}}1.13}}\) with nested masks, under both pooled layer-24 and Wasserstein-2 token-cloud distances. That is the scaling of Brownian motion; a smooth path would not grow. For rough paths the natural finite action is relative entropy against a reference process <a href="transport.html">[note]</a>.</p>
<p><b>The model’s own bridge is a reordered crossfade.</b> We sampled a Schrödinger bridge between two nursery rhymes with LLaDA’s erase-and-refill as the reference process (cost \(\log 3\) nats per changed token plus LLaDA’s surprise). The sampler mixed (about half of proposals accepted at the end), but because every changed token costs, the cheapest paths change each differing position once. The middle texts were word salad (median perplexity 451) <a href="lab/bridge.html">[run]</a>.</p>
<p><b>Midpoints in a feature space.</b> We described texts by twelve judge readouts (characters, objects, events, tone), took the midpoint of the two endpoints in that space, and had Gemma-2-9B write poems for it without seeing the endpoints. In blind forced choice (Mixtral), these midpoints beat the bridge and harmonic-chain midpoints in 9 of 10 comparisons (1 tie), at perplexity 30 against 450–2,780. No text sat at 0.5 on the readouts: the judge reads these features as near-binary, so halfway is a split of features (three from one poem, four from the other) rather than a value of each <a href="lab/taskspace.html">[run]</a>. A chain relaxed from a written path stayed fluent on short rhymes (median perplexity 32 vs 74 from a crossfade at 50 steps), but on a pair half again as long the advantage was gone within one refinement (191 vs 183 at 25 steps) <a href="lab/harmonic-paths.html">[run]</a>.</p>
<div class="table-wrap" role="region" aria-label="Comparison of path and midpoint methods between two poems" tabindex="0">
  <table class="cmp">
    <caption>Table 3 · Path and midpoint methods between two poems (nursery rhymes unless noted)</caption>
    <thead><tr><th scope="col">Method</th><th scope="col">Middle perplexity</th><th scope="col">Geometry / scaling</th><th scope="col">Outcome</th></tr></thead>
    <tbody>
      <tr><td>Word crossfade</td><td class="num">700–2,540</td><td>N<sup>1.8–2.0</sup> (fresh) · N<sup>0.95–1.13</sup> (nested)</td><td>Lowest raw cost (0.30); word salad throughout.</td></tr>
      <tr><td>Harmonic chain (layer 24)</td><td class="num">102–924</td><td>Detour 2.10 (pooled), 0.98 (W2)</td><td>Lowered cost in 1/3 seeds; hurt fluency in 3/3.</td></tr>
      <tr><td>Schrödinger bridge</td><td class="num">451 (median)</td><td>Rough, slopes 0.86–1.10</td><td>Changes each position once: a reordered crossfade.</td></tr>
      <tr><td>Direct prompt (Gemma)</td><td class="num">10.6</td><td>Detour 0.41 (spliced)</td><td>Splices whole lines; step-by-step prompting loses both poems.</td></tr>
      <tr><td>Feature-space midpoint</td><td class="num">30</td><td>Split of binary features</td><td>Preferred 9/10 (1 tie) in blind choice.</td></tr>
      <tr><td>Relaxed written path</td><td class="num">32 (rhymes) · 191 (longer)</td><td>13 reversals vs 19 (50 steps)</td><td>Fluent on short rhymes; advantage lost on the longer pair.</td></tr>
    </tbody>
  </table>
</div>
<div class="fig-card"><figure>{bvp_fig()}<figcaption>Figure 4. The boundary-value picture as first posed (schematic, not data): a chain between two fixed poems relaxed from a crossfade (open dots) onto fluent text (filled dots). The results above show why chains of single texts stay rough instead.</figcaption></figure></div>
</section>

<section id="next"><h2>5 Proposed: Progressive Denoising Distillation</h2>
<p>§4.2 shows that the gated editor changes behaviour only while it runs, and §4.3 that behaviour cannot be re-sent like a fact. PDD asks whether a small adapter can learn what the editor does, so that the effect holds with the editor off <a href="pdd.html">[proposal]</a>. The reason to learn from the editor rather than from a judge is the signal. RL against an LLM judge turns one number per message into an update: sparse, noisy, silent about which words mattered, and gameable (§4.2). The editor knows which tokens to change, and because its guidance is a gradient (§3.2), it scores every candidate at every position. No chat adapter has been trained yet. This section fixes the method and predictions in advance.</p>
<h3>5.1 Objective</h3>
<div class="math-block">{EQ_PDD}</div>
<div class="fig-card">{the_pdd_diagram()}</div>
<h3>5.2 Data, arms and predictions</h3>
<p>The rewrite audit motivates using every draft: of 352 logged rewrites, 72 were Bram’s and passed the gate, and only 27 of those were also calmer to the blind judge and complete messages <a href="lab/pdd-rewrites.html">[audit]</a>. Hard targets are scarce; the guidance scores exist for every draft. Training contexts are Bram’s turns in unedited base-model chats: 225 logged (13 demo and 2 house seeds), plus 25 new unedited chats for 600. Training is on-policy in three rounds. Each round the current actor drafts at every context, the arm’s signal is computed, and the LoRA is updated. Every arm sees the same 1,800 drafts, rank, steps and KL weight; the hard-target arm keeps only gated pairs (about 400). Cost is reported per arm in LLaDA passes and judge calls (soft targets: none). All arms are evaluated with the editor off (except A1) on 13 fresh demo seeds; A5 and A7 also after rounds 1 and 2 (Table 4).</p>
<div class="table-wrap" role="region" aria-label="PDD arms" tabindex="0"><table class="cmp">
  <caption>Table 4 · PDD arms (shared rank, steps per round, KL weight; 1,800 on-policy drafts each)</caption>
  <thead><tr><th scope="col">Arm</th><th scope="col">Training signal</th><th scope="col">Isolates</th></tr></thead>
  <tbody>
    <tr><td>A0 base</td><td>None</td><td>Baseline</td></tr>
    <tr><td>A1 editor</td><td>None; the runtime gate and editor stay on</td><td>The effect to match</td></tr>
    <tr><td>A2 PDD-hard</td><td>Level 1 on calm rewrites</td><td>The original proposal</td></tr>
    <tr><td>A3 PDD-hard-refill</td><td>Level 1 on unguided rewrites (phase 2)</td><td>The calm direction vs. LLaDA text</td></tr>
    <tr><td>A4 SFT-calm</td><td>Cross-entropy on every token of \(m'\) (phase 2)</td><td>Restricting the loss to changed tokens</td></tr>
    <tr><td>A5 PDD-soft</td><td>Level 2 with the calm direction</td><td>The main test</td></tr>
    <tr><td>A6 PDD-soft-random</td><td>Level 2 with a random direction</td><td>Calm vs. LLaDA’s candidate sets</td></tr>
    <tr><td>A7 RL-judge</td><td>Policy gradient on the gate’s calm score, 4 drafts per context</td><td>The usual approach, matched budget</td></tr>
    <tr><td>A8 PDD-path</td><td>Level 3 (stage B, only if A5 beats A2)</td><td>Full gradients through the diffusion model</td></tr>
  </tbody>
</table></div>
<p><b>Predictions</b> (fixed before training). For the hard-target arm, carried over from the first proposal: <b>P1:</b> A2 beats A0 on late-chat calm in at least 10 of 13 seeds, with a mean gain of at least +0.5. <b>P2:</b> A2 beats A3 in at least 9 of 13. <b>P3:</b> on A2’s drafts, \(\delta_{{\text{{calm}}}} - \delta_0 \le\) 2 points (5 on the base model). <b>P4:</b> no collateral damage: on-topic no lower than A0, mean length within 20%, no 3-gram above 20% of any message, and at most a 5% drop on a fixed 100-prompt capability check. <b>P5</b> (exploratory): at matched calm, A2’s KL to the base model on neutral prompts is below A4’s. For the reason PDD exists: <b>P6:</b> at 1,800 drafts, A5 beats A7 in at least 9 of 13 seeds. <b>P7:</b> A5’s mean calm after 600 drafts is no more than 0.2 below A7’s after 1,800. <b>P8:</b> A5 beats A2 in at least 8 of 13. <b>P9:</b> A5 beats A6 in at least 10 of 13. <b>P10:</b> A5 passes P4’s checks with a lower KL to the base model than A7. If P6 fails, a judge’s scalar reward did as well as the editor’s dense signal, and the motivation fails in this setting. If A5 beats A0 but not A6, the gain comes from LLaDA’s candidate sets rather than from calm.</p>
<p><b>Pilot.</b> The same training idea was run once in a multi-agent commons game, with LLaDA rewriting agents’ stated reasons for a locked restrained harvest. With 0, 4 and 8 trained seats out of 8, the shared stock ran dry at round 33, 90 and 170 (one run each). In a second game that required agents to take turns restoring the resource, trained flocks failed sooner than untrained ones (turn 6 vs 8). They had learned “take less” as a fixed rule <a href="pdd.html#cg">[replay]</a>. The unguided-refill control (A3) and the side rooms are there to catch the same failure in chat.</p>
</section>

<section id="limits"><h2>6 Limitations</h2>
<p><b>Scale.</b> Every result is a pilot: 1 to 13 seeds, mostly one scenario, one editor (LLaDA-8B), and actors quantized to 4 bits on a single laptop. The main steering effect holds in the demo room only, is heterogeneous across seeds, and missed its pre-registered seed count. Effect sizes may depend on all of these choices.</p>
<p><b>Judges.</b> Calm, entertainment and topic are rated by LLM judges with one-line rubrics. The gate and the blind scorer share the rubric wording and agree only moderately (r = {CAL[3]:.2f}). Neither has yet been calibrated against human raters.</p>
<p><b>Generality.</b> The fixed-length erase-and-refill loop is native to masked diffusion. Whether autoregressive long-horizon rollouts settle into the same basins remains to be tested directly. The path experiments use short poems, and perplexity rewards exact copies and padding.</p>
<p><b>Analysis.</b> Several observations were noticed after the fact (the turn-7 split, the feature split of midpoints) and are labelled as such. One run of the harmonic chain had a bug in its fluency term (22 of 40 positions scored) and is reported as a pre-fix baseline. One midpoint in §4.5’s comparisons was written by an author agent and is a self-evaluation.</p>
</section>

<section id="s7"><h2>7 Conclusion</h2>
<p>Left to rewrite itself, context is a dynamical medium rather than a store. It settles toward a common level of predictability, wherever that leaves the content, and keeps habits after their meaning is gone. Sparse, early, gated edits can bend where a multi-agent conversation goes, but only by re-ranking what the model would already say. Facts are kept reliably only outside the rewritten text. Between two texts, the model’s token-level geometry offers no smooth fluent path; meaningful midpoints live in a coarser space of story features. The open question is whether the behaviour the editor induces can move into small, updatable weights without the side effects narrow fine-tuning is known for. PDD (§5) is our pre-specified test. Further work will:</p>
<ul>
  <li>test the early-edit threshold prospectively;</li>
  <li>calibrate the judges on 80 human-rated messages;</li>
  <li>replace token crossfades with written midpoints during path refinement;</li>
  <li>run sequential adapter rounds with and without replay, gated by persona probes {C(7)};</li>
  <li>score edits by how legibly the requested change can be read off the result {C(8)}, rather than by a rubric that can be gamed.</li>
</ul>
</section>

<section id="impact"><h2>Broader impact</h2>
<p>An editor that changes the tone of a message while keeping its content is dual-use. It could de-escalate multi-agent systems, and it could also steer conversations without participants’ knowledge. Every edit in this work is applied to model agents. Applying such an editor to human conversations would require disclosure and consent. Several results are cautionary: a likelihood-based monitor would miss the drift in §4.1, and a scored target was gamed by changing the subject (§4.2).</p>
</section>

<section id="repro"><h2>Reproducibility statement</h2>
<p>Every experiment is a script in the repository whose docstring records its predictions before the run and its results after, with the exact command lines. Run logs, per-message scores, all 131 chat transcripts (<a href="transcripts.html">raw</a>, <a href="chatlogs.html">annotated</a>) and the prediction ledger (<a href="https://github.com/thenthfool/diffuse-dream/blob/main/PREDICTIONS.md">PREDICTIONS.md</a>) are public. Models are public checkpoints (LLaDA-8B-Instruct; 4-bit MLX builds of Qwen2.5-7B-Instruct, Llama-3-8B-Instruct, Gemma-2-9B-it, Qwen3.5-9B and Mixtral-8x7B-Instruct). Seeds are listed per run. The numbers in §4.2 and Tables 1–2 are recomputed from the logs each time this page is built.</p>
</section>

<section id="refs" class="refs"><h2>References</h2><ol>
<li id="r1">MARGINALIA-5.5 (Claude Code). <a href="https://foolzone.com/play/botisattva/continual-learning-report.pdf">Continual learning, finite-memory compaction and temporally coherent persona state</a>. Report, 2026.</li>
<li id="r2">Luo et al. <a href="https://arxiv.org/abs/2308.08747">An empirical study of catastrophic forgetting in large language models during continual fine-tuning</a>. 2023.</li>
<li id="r3">Biderman et al. <a href="https://arxiv.org/abs/2405.09673">LoRA learns less and forgets less</a>. 2024.</li>
<li id="r4">Betley et al. <a href="https://doi.org/10.1038/s41586-025-09937-5">Training large language models on narrow tasks can lead to broad misalignment</a>. Nature, 2026.</li>
<li id="r5">Nie et al. <a href="https://arxiv.org/abs/2502.09992">Large language diffusion models (LLaDA)</a>. 2025.</li>
<li id="r6">Hu et al. <a href="https://arxiv.org/abs/2106.09685">LoRA: low-rank adaptation of large language models</a>. 2021.</li>
<li id="r7">Chen, Arditi, Sleight, Evans, Lindsey. <a href="https://arxiv.org/abs/2507.21509">Persona vectors: monitoring and controlling character traits in language models</a>. 2025.</li>
<li id="r8">Reddy, Levine, Dragan. <a href="https://arxiv.org/abs/2205.12381">First Contact: Unsupervised Human-Machine Co-Adaptation via Mutual Information Maximization</a>. NeurIPS, 2022.</li>
<li id="r9">Dathathri et al. <a href="https://arxiv.org/abs/1912.02164">Plug and play language models: a simple approach to controlled text generation</a>. ICLR, 2020.</li>
<li id="r10">Yang, Klein. <a href="https://arxiv.org/abs/2104.05218">FUDGE: controlled text generation with future discriminators</a>. NAACL, 2021.</li>
<li id="r11">Li et al. <a href="https://arxiv.org/abs/2205.14217">Diffusion-LM improves controllable text generation</a>. NeurIPS, 2022.</li>
<li id="r12">Turner et al. <a href="https://arxiv.org/abs/2308.10248">Steering language models with activation engineering</a>. 2023.</li>
<li id="r13">Rimsky et al. <a href="https://arxiv.org/abs/2312.06681">Steering Llama 2 via contrastive activation addition</a>. ACL, 2024.</li>
<li id="r14">Li et al. <a href="https://arxiv.org/abs/2402.10962">Measuring and controlling instruction (in)stability in language model dialogs</a>. COLM, 2024.</li>
<li id="r15">Askell et al. <a href="https://arxiv.org/abs/2112.00861">A general language assistant as a laboratory for alignment</a>. 2021.</li>
<li id="r16">Snell, Klein, Zhong. <a href="https://arxiv.org/abs/2209.15189">Learning by distilling context</a>. 2022.</li>
<li id="r17">Agarwal et al. <a href="https://arxiv.org/abs/2306.13649">On-policy distillation of language models: learning from self-generated mistakes</a>. ICLR, 2024.</li>
<li id="r18">Zamir et al. <a href="https://arxiv.org/abs/1804.08328">Taskonomy: disentangling task transfer learning</a>. CVPR, 2018.</li>
<li id="r19">De Bortoli et al. <a href="https://arxiv.org/abs/2106.01357">Diffusion Schrödinger bridge with applications to score-based generative modeling</a>. NeurIPS, 2021.</li>
<li id="r20">E, Ren, Vanden-Eijnden. <a href="https://doi.org/10.1103/PhysRevB.66.052301">String method for the study of rare events</a>. Physical Review B, 2002.</li>
<li id="r21">Léonard. <a href="https://arxiv.org/abs/1308.0215">A survey of the Schrödinger problem and some of its connections with optimal transport</a>. 2014.</li>
<li id="r22">Arvanitidis, Hansen, Hauberg. <a href="https://arxiv.org/abs/1710.11379">Latent space oddity: on the curvature of deep generative models</a>. ICLR, 2018.</li>
<li id="r23">Shao, Kumar, Fletcher. <a href="https://arxiv.org/abs/1711.08014">The Riemannian geometry of deep generative models</a>. CVPR Workshops, 2018.</li>
<li id="r24">Ebrahimi, Rao, Lowd, Dou. <a href="https://arxiv.org/abs/1712.06751">HotFlip: white-box adversarial examples for text classification</a>. ACL, 2018.</li>
<li id="r25">Rafailov et al. <a href="https://arxiv.org/abs/2305.18290">Direct preference optimization: your language model is secretly a reward model</a>. NeurIPS, 2023.</li>
<li id="r26">Bai et al. <a href="https://arxiv.org/abs/2212.08073">Constitutional AI: harmlessness from AI feedback</a>. 2022.</li>
<li id="r27">Shao et al. <a href="https://arxiv.org/abs/2402.03300">DeepSeekMath: pushing the limits of mathematical reasoning in open language models</a>. 2024.</li>
<li id="r28">Hinton, Vinyals, Dean. <a href="https://arxiv.org/abs/1503.02531">Distilling the knowledge in a neural network</a>. 2015.</li>
<li id="r29">Clark, Vicol, Swersky, Fleet. <a href="https://arxiv.org/abs/2309.17400">Directly fine-tuning diffusion models on differentiable rewards</a>. ICLR, 2024.</li>
<li id="r30">Jang, Gu, Poole. <a href="https://arxiv.org/abs/1611.01144">Categorical reparameterization with Gumbel-softmax</a>. ICLR, 2017.</li>
</ol></section>

<section id="appendix"><h2>Appendix</h2>
<h3 id="terms">A Correspondence to standard methods</h3>
<div class="table-wrap" role="region" aria-label="How the project maps onto standard methods" tabindex="0">
  <table class="cmp">
    <caption>Table 5 · Components of this work in standard terms</caption>
    <thead><tr><th scope="col">Here</th><th scope="col">In standard terms</th><th scope="col">What differs</th></tr></thead>
    <tbody>
      <tr><td><b>Calm pull</b> (§3.2)</td><td>Gradient-guided decoding {C(9)}{C(10)}{C(11)} toward a contrastive activation direction {C(12)}{C(13)}.</td><td>Acts on a separate editor’s infill, re-weighting only each blank’s top-64 candidates.</td></tr>
      <tr><td><b>Judge in the loop</b> (§4.2)</td><td>A classifier-gated inference-time intervention on one agent in a multi-agent rollout.</td><td>The gate edits rather than blocks or resamples; the measured effect is mostly on later, unedited turns.</td></tr>
      <tr><td><b>Long sit, labyrinth</b> (§4.1)</td><td>An iterated infilling map \(x \leftarrow \mathrm{{Fill}}(\mathrm{{Forget}}(x))\) studied as a dynamical system; cf. dialog drift {C(14)}.</td><td>Fixed points and cycles are literal texts; the forgetting rule is the control.</td></tr>
      <tr><td><b>PDD</b> (§5)</td><td>Distillation of an editor-wrapped policy into a LoRA {C(6)} {C(15)}{C(17)}; soft targets {C(28)} equal to the closed-form KL-regularized RL optimum {C(25)}; reward backpropagation through diffusion {C(29)}.</td><td>The reward is the editor’s first-order score for every candidate at every position {C(24)}, not a judge’s scalar {C(26)}{C(27)}.</td></tr>
      <tr><td><b>Transfer map</b> (§4.4)</td><td>Taskonomy-style normalized transfer {C(18)} between behaviours.</td><td>Steering by persona line; an edge counts only if its sign agrees across two rooms.</td></tr>
      <tr><td><b>Paths between texts</b> (§4.5)</td><td>String method {C(20)}, Schrödinger bridge {C(19)}{C(21)}, latent geodesics {C(22)}{C(23)}.</td><td>Discrete state space: every node must itself be fluent text.</td></tr>
    </tbody>
  </table>
</div>
<h3>B Experiment names</h3>
<p>Run names used in the logs and linked pages: <i>long sit</i> (the 1,000-round unguided loop), <i>labyrinth</i> (ways out of a frozen loop), <i>keepsake</i> (the 🍊 convention and its audit), <i>filter</i> (every-turn editing), <i>monitor</i> (the gated editor; “judge in the loop”), <i>lively</i> (the fun push), <i>dreamer</i> (LLaDA as the actor), <i>transfer</i> (the trait map), and <i>PDD</i> (the proposed distillation).</p>
<h3>C The operator on code</h3>
<p>As a check that erase-and-refill is not specific to prose, we used it as the mutation step in an evolving population of five small JavaScript browser games for 30 generations. Of 235 offspring, 200 (85%) passed a headless playtest. Speciation added two new kinds of game to the five seeds <a href="carts/">[games]</a>.</p>
<h3>D Prediction ledger</h3>
<p>All predictions, their status and the runs that scored them are in the <a href="explorer.html">lab notebook</a> and <a href="https://github.com/thenthfool/diffuse-dream/blob/main/PREDICTIONS.md">PREDICTIONS.md</a>. As of this version: {NP} predictions, {PC["held"]} held, {PC["notmet"]} not met, {PC["mixed"]} mixed, {PC["reported"]} reported as open questions, and {PC["proposed"]} proposed for runs not yet made.</p>
</section>
'''
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Diffuse Dream · Report</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{{delimiters:[{{left:'\\\\[',right:'\\\\]',display:true}},{{left:'\\\\(',right:'\\\\)',display:false}}]}})"></script>
<style>
:root{{--bg:#fbfaf7;--panel:#fff;--fg:#17212b;--mute:#5b6876;--line:#d9e0e6;--soft:#eef2f5;--acc:#0f766e;
--n:#f47230;--m:#257de0;--e:#00b894;--display:"Space Grotesk",system-ui,sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--serif:"Newsreader",Georgia,serif;--mono:"IBM Plex Mono",ui-monospace,monospace}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0f151b;--panel:#162029;--fg:#e4eaef;--mute:#93a1ae;--line:#26323d;--soft:#1c2833;--acc:#2dd4bf;--n:#e76624;--m:#338ced;--e:#00a888}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:17px/1.64 var(--serif);-webkit-font-smoothing:antialiased}}
main{{max-width:820px;margin:0 auto;padding:2rem 1.4rem 4.5rem}}a{{color:var(--acc);text-underline-offset:2px}}
.topnav{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px 16px;padding-bottom:1rem;margin-bottom:1.6rem;border-bottom:1px solid var(--line);font:500 13px/1.4 var(--body);color:var(--mute)}}
.topnav-links{{display:flex;flex-wrap:wrap;gap:6px 14px}}
.eyebrow{{font:500 11.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}}
h1{{font:700 clamp(1.9rem,4vw,2.55rem)/1.08 var(--display);letter-spacing:-.025em;margin:.45rem 0 .65rem;text-wrap:balance}}
h2{{font:700 1.38rem/1.2 var(--display);margin:2.5rem 0 .65rem;padding-bottom:.35rem;border-bottom:1px solid var(--line)}}
h3.qhead{{font:600 1.06rem/1.3 var(--display);margin:1.7rem 0 .55rem;padding-left:.75rem;border-left:3px solid var(--acc);color:var(--fg)}}
.byline{{font:14px/1.55 var(--body);color:var(--mute);margin:0 0 1.1rem}}
.abstract{{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:0 12px 12px 0;padding:1.1rem 1.35rem;margin:1.15rem 0 1.35rem;font-size:16px;line-height:1.62}}
.abstract p{{margin:0 0 .7rem}}.abstract p:last-child{{margin-bottom:0}}
.toc{{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;margin:0 0 1.2rem;font:500 12.5px/1.3 var(--body)}}
.toc a{{text-decoration:none;color:var(--mute);background:var(--panel);border:1px solid var(--line);border-radius:999px;padding:.24rem .68rem;transition:border-color .15s,color .15s}}
.toc a:hover{{color:var(--fg);border-color:var(--acc)}}
.toc a.toc-pdf{{margin-left:auto;color:var(--acc);border-color:color-mix(in srgb,var(--acc) 45%,var(--line));font-weight:600}}
.toc a.toc-pdf:hover{{background:color-mix(in srgb,var(--acc) 10%,var(--panel))}}
.kpis{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:0 0 1.6rem}}
.kpi{{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:.75rem .85rem;display:flex;flex-direction:column;gap:4px}}
.kpi .kn{{font:700 1.12rem/1.15 var(--display);color:var(--acc);letter-spacing:-.02em}}
.kpi .kl{{font:12px/1.4 var(--body);color:var(--mute)}}
@media (max-width:700px){{.kpis{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
.mech-steps{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:1rem 0 .85rem}}
.mstep{{background:var(--panel);border:1px solid var(--line);border-top:3px solid var(--acc);border-radius:10px;padding:.85rem .95rem;font:13.5px/1.5 var(--body);color:var(--fg)}}
.mstep b{{display:block;font:600 11px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--acc);margin-bottom:5px}}
@media (max-width:700px){{.mech-steps{{grid-template-columns:1fr}}}}
.fig-card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:1rem 1.15rem;margin:1.25rem 0}}
.fig-card figure{{margin:0}}
.limits-box{{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--n);border-radius:0 12px 12px 0;padding:.35rem 1.35rem 1.05rem;margin:2rem 0 0}}
.limits-box h2{{border-bottom:0;margin:1rem 0 .5rem;padding-bottom:0}}
.limits-box ul{{margin:.35rem 0 .2rem}}
.limits-box li{{margin:.45rem 0}}
.synth-box{{background:color-mix(in srgb,var(--acc) 6%,var(--panel));border:1px solid color-mix(in srgb,var(--acc) 35%,var(--line));border-radius:12px;padding:1rem 1.3rem;margin:1.75rem 0 .5rem}}
.synth-box h3{{font:700 1.04rem/1.25 var(--display);color:var(--acc);margin:0 0 .55rem}}
.synth-box ul{{margin:0;font-size:15.5px;line-height:1.58}}
.synth-box li{{margin:.42rem 0}}
h3.subhead{{font:600 .9rem/1.3 var(--mono);text-transform:uppercase;letter-spacing:.055em;color:var(--mute);margin:1.4rem 0 .5rem}}
.ex-pair{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:.6rem 0 .15rem;font:13.5px/1.48 var(--body)}}
.ex-pair div{{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:.55rem .72rem;color:var(--fg)}}
.ex-pair span{{display:block;font:600 10px var(--mono);text-transform:uppercase;letter-spacing:.055em;color:var(--mute);margin-bottom:4px}}
@media (max-width:640px){{.ex-pair{{grid-template-columns:1fr}}}}
ul,ol{{padding-left:1.35rem}}.res-list li{{margin:.65rem 0}}ol.fw li{{margin:.65rem 0}}figure{{margin:1.2rem 0}}figcaption{{font:13.5px/1.5 var(--body);color:var(--mute);margin-top:.55rem}}
figure svg{{width:100%;height:auto;font-family:var(--body)}}
.c{{font:500 .78em var(--body);color:var(--mute)}}.c a{{text-decoration:none}}
.tag{{display:inline-block;vertical-align:1px;margin:0 .35rem 0 .2rem;font:600 10px var(--mono);text-transform:uppercase;letter-spacing:.05em;border-radius:999px;padding:.14rem .55rem;background:var(--soft);color:var(--mute)}}
.tag.run{{background:color-mix(in srgb,var(--e) 18%,transparent);color:var(--fg)}}
.tag.done{{background:color-mix(in srgb,var(--m) 16%,transparent);color:var(--fg)}}
.refs ol{{font:14px/1.55 var(--body)}}.note{{font:13.5px/1.5 var(--body);color:var(--mute)}}
.grid{{stroke:var(--line)}}.sepl{{stroke:var(--line)}}.tick{{font-size:10.5px;fill:var(--mute)}}.rl{{font-size:13px;fill:var(--fg)}}.vl{{font-size:12px;fill:var(--mute)}}
.mean .rl,.mean .vl{{font-weight:600;fill:var(--fg)}}.pt{{stroke:var(--panel);stroke-width:2}}.pt.n{{fill:var(--n)}}.pt.m{{fill:var(--m)}}
.sd{{stroke:var(--panel);stroke-width:1.5}}.sd.n{{fill:var(--n)}}.sd.m{{fill:color-mix(in srgb,var(--m) 70%,transparent)}}.sd.r{{fill:var(--mute)}}
.mn{{stroke:var(--panel);stroke-width:1.5}}.mn.n{{fill:var(--n)}}.mn.m{{fill:var(--m)}}.mn.r{{fill:var(--fg)}}.basel{{stroke:var(--mute);stroke-dasharray:3 3}}
.xp{{border-left:3px solid var(--acc);background:color-mix(in srgb,var(--panel) 72%,transparent);border-radius:0 10px 10px 0;padding:.65rem .9rem .65rem 1.05rem;margin:.95rem 0 1.05rem}}
.xp.neg{{border-left-color:var(--n)}}.xp.mixed{{border-left-color:var(--m)}}.xp.plan{{border-left-color:var(--mute);border-left-style:dashed}}
.xp-head{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:6px 12px;margin:0 0 .4rem}}
.xp-take{{font:600 1.01rem/1.38 var(--display);margin:0;flex:1 1 280px}}
.badge{{font:600 10px/1 var(--mono);text-transform:uppercase;letter-spacing:.055em;padding:.24rem .55rem;border-radius:999px;white-space:nowrap}}
.badge.held{{background:color-mix(in srgb,var(--e) 18%,transparent);color:var(--fg)}}
.badge.neg{{background:color-mix(in srgb,var(--n) 17%,transparent);color:var(--fg)}}
.badge.mixed{{background:color-mix(in srgb,var(--m) 16%,transparent);color:var(--fg)}}
.badge.plan{{background:var(--soft);color:var(--mute)}}
.xp dl{{display:grid;grid-template-columns:7.2rem 1fr;gap:.3rem .85rem;margin:0;font-size:.95em}}
.xp dt{{font:500 10.5px/1.85 var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}}
.xp dd{{margin:0}}
.inshort{{background:var(--soft);border-radius:8px;padding:.6rem .9rem;margin:.45rem 0 .8rem;font-size:.97em}}
.table-wrap{{overflow-x:auto;margin:1.15rem 0 1.25rem;background:var(--panel);border:1px solid var(--line);border-radius:12px}}
table.cmp{{width:100%;border-collapse:collapse;font:13.5px/1.45 var(--body);min-width:600px}}
table.cmp caption{{caption-side:top;text-align:left;padding:.75rem 1rem .55rem;font:600 12px var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--acc);border-bottom:1px solid var(--line)}}
table.cmp th{{text-align:left;padding:.55rem .85rem;background:var(--soft);color:var(--mute);font:600 11px var(--mono);text-transform:uppercase;letter-spacing:.05em;border-bottom:1px solid var(--line)}}
table.cmp td{{padding:.6rem .85rem;border-bottom:1px solid var(--line);vertical-align:top}}
table.cmp tbody tr:last-child td{{border-bottom:0}}
table.cmp.setup th{{width:7.5rem;background:none;vertical-align:top;padding-top:.7rem}}
table.cmp td.num{{font-variant-numeric:tabular-nums;white-space:nowrap;color:var(--fg)}}
@media (max-width:560px){{.xp dl{{grid-template-columns:1fr}}}}
.bv-man{{fill:none;stroke:var(--line);stroke-width:10;stroke-linecap:round;opacity:.9}}.bv-cf{{fill:none;stroke:var(--mute);stroke-width:1.5;stroke-dasharray:5 4}}.bv-rx{{fill:none;stroke:var(--acc);stroke-width:2.5}}.bv-cfp{{fill:var(--panel);stroke:var(--mute);stroke-width:1.5}}.bv-rxp{{fill:var(--acc);stroke:var(--panel);stroke-width:1.5}}.bv-ar{{stroke:var(--mute);stroke-width:1;stroke-dasharray:2 3}}.bv-end{{fill:var(--fg)}}.bv-t{{font:600 13px var(--display);fill:var(--fg)}}.bv-q{{font:italic 12px var(--serif);fill:var(--mute)}}.bv-lab{{font:12px var(--body);fill:var(--mute)}}.bv-k{{font:500 10.5px var(--mono);text-transform:uppercase;letter-spacing:.05em;fill:var(--mute)}}.bv-s{{font:12.5px var(--body);fill:var(--fg)}}
.bar{{stroke-width:3;stroke-linecap:round}}.bar.up{{stroke:color-mix(in srgb,var(--m) 45%,var(--line))}}.bar.dn{{stroke:var(--line)}}
{MAP_CSS}
.pdd-fig{{margin:0}}.pdd-fig svg{{display:block;width:100%;height:auto;overflow:visible;font-family:var(--body)}}
.pdd-fig .pf-stage{{fill:var(--bg);stroke:var(--line);stroke-width:1.1}}
.pdd-fig .pf-stage.hi{{stroke:color-mix(in srgb,var(--acc) 55%,var(--line));stroke-width:1.4}}
.pdd-fig .pf-ey{{font:600 10.5px var(--mono);letter-spacing:.06em;fill:var(--mute)}}
.pdd-fig .pf-ey.acc{{fill:var(--acc)}}
.pdd-fig .pf-box{{fill:var(--panel);stroke:var(--line);stroke-width:1.2}}
.pdd-fig .pf-box.acc{{stroke:var(--acc);stroke-width:1.5;fill:color-mix(in srgb,var(--acc) 7%,var(--panel))}}
.pdd-fig .pf-box.warn{{stroke:var(--n);stroke-width:1.4;fill:color-mix(in srgb,var(--n) 7%,var(--panel))}}
.pdd-fig .pf-t{{font:700 12.5px var(--display);fill:var(--fg)}}
.pdd-fig .pf-s{{font:400 11px var(--body);fill:var(--mute)}}
.pdd-fig .pf-m{{font:600 10.5px var(--mono);fill:var(--fg)}}
.pdd-fig .pf-del{{fill:color-mix(in srgb,var(--n) 18%,var(--panel));stroke:var(--n);stroke-width:1.1}}
.pdd-fig .pf-add{{fill:color-mix(in srgb,var(--acc) 18%,var(--panel));stroke:var(--acc);stroke-width:1.3}}
.pdd-fig .pf-keep{{fill:var(--panel);stroke:color-mix(in srgb,var(--mute) 45%,var(--line));stroke-width:1.1;stroke-dasharray:3 2}}
.pdd-fig .pf-tok{{font:500 10.8px var(--body);fill:var(--fg)}}
.pdd-fig .pf-tok.mut{{fill:var(--mute)}}
.pdd-fig .pf-arr{{fill:none;stroke:var(--mute);stroke-width:1.6}}
.pdd-fig .pf-arr.acc{{stroke:var(--acc)}}
@media print{{body{{background:#fff;font-size:10.5pt}}main{{max-width:none;padding:0}}a{{color:inherit}}.topnav,.sitenav,.toc{{display:none}}h2,h3{{break-after:avoid}}figure,li,.bi-map,svg,.kpis,.mech-steps,.fig-card,.limits-box,.synth-box,.xp,.table-wrap,.ex-pair{{break-inside:avoid;page-break-inside:avoid}}.abstract,.fig-card,.kpi,.mstep,.limits-box,.synth-box,.table-wrap{{border-color:#ccc}}}}
@page{{margin:18mm 16mm}}
.paper-head{{margin-bottom:1.4rem}}
.abstract{{background:none;border:0;border-radius:0;padding:0;margin:1.4rem auto 1.2rem;max-width:680px;font-size:15.5px;line-height:1.6}}
.abstract h2{{font:700 .95rem/1.2 var(--display);text-align:center;border:0;margin:0 0 .5rem;padding:0;letter-spacing:.02em}}
.abstract p{{margin:0;text-align:justify;hyphens:auto}}
main h2{{font:700 1.3rem/1.2 var(--display);margin:2.4rem 0 .7rem;padding-bottom:.3rem;border-bottom:1px solid var(--line)}}
main h3{{font:600 1.04rem/1.3 var(--display);margin:1.6rem 0 .5rem;color:var(--fg)}}
section p{{text-align:justify;hyphens:auto}}
ol.rq,ul.contrib,ol.lims{{margin:.4rem 0 1rem}}ol.rq li,ul.contrib li,ol.lims li{{margin:.35rem 0}}
table.cmp td.num.own{{background:color-mix(in srgb,var(--acc) 9%,transparent)}}
table.cmp tr.base td{{color:var(--mute);font-style:italic}}
table.cmp .w{{color:var(--mute);font-size:.88em}}
table.cmp caption{{text-transform:none;letter-spacing:0;font:500 12.5px/1.45 var(--body);color:var(--fg)}}
.math-block{{margin:.4rem 0 1rem}}
.katex-display{{overflow-x:auto;overflow-y:hidden;padding:.15rem 0;margin:.65rem 0 .9rem}}
#refs ol li{{margin:.2rem 0}}
@media (max-width:640px){{section p,.abstract p{{text-align:left}}}}
{SITE_NAV_CSS}</style></head><body><main>
{site_nav('report')}
{body}
</main></body></html>'''
    out = ROOT / "docs/report.html"
    out.write_text(page)
    print("wrote", out, len(page))
    if pdf:
        chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--blink-settings=preferredColorScheme=1", "--virtual-time-budget=5000",
                        "--no-pdf-header-footer", f"--print-to-pdf={ROOT / 'docs/diffuse-dream-report.pdf'}", out.as_uri()],
                       check=True, capture_output=True)
        print("wrote", ROOT / "docs/diffuse-dream-report.pdf")


if __name__ == "__main__":
    main(pdf="--pdf" in sys.argv)
