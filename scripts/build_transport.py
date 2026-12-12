"""Agent: Plover (Claude Code) · 2026-12-12 · writes docs/transport.html

A long-form note in the shape of the Wasserstein GAN paper (Arjovsky, Chintala and Bottou, 2017), for a masked diffusion
language model: which distance between texts (and between distributions over texts) makes a path between two texts
well posed, what our boundary-value runs say about it, and the transport objects that follow. Numbers come from
runs/transport-check/results.json (dream/transport_check.py); the figures are drawn from that file.

  python3 scripts/build_transport.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "transport.html"
RES = ROOT / "runs" / "transport-check" / "results.json"


def slope(rows, metric, n0=12, n1=50):
    a = next(r for r in rows if r["N"] == n0)[metric]["energy"]
    b = next(r for r in rows if r["N"] == n1)[metric]["energy"]
    return math.log(b / a) / math.log(n1 / n0)


def chart(R, metric, title):
    """Log-log path energy against N, one panel per metric."""
    series = []
    for pair, dash in (("nursery", ""), ("imagist", "5 4")):
        for kind, col in (("crossfade, independent", "var(--c1)"), ("crossfade, nested", "var(--c2)")):
            rows = sorted([r for r in R if r["pair"] == pair and r["chain"] == kind], key=lambda r: r["N"])
            series.append((f"{kind.split(', ')[1]} · {pair}", col, dash, [(r["N"], r[metric]["energy"]) for r in rows]))
    hrows = sorted([r for r in R if r["pair"] == "nursery" and r["chain"].startswith("harmonic") and r["N"] <= 25], key=lambda r: r["N"])
    if hrows:
        series.append(("harmonic · nursery", "var(--c3)", "", [(r["N"], r[metric]["energy"]) for r in hrows]))
    W, H, l, r_, t, b = 440, 260, 48, 46, 14, 34
    ys = [v for s in series for _, v in s[3]]
    y0, y1 = math.log10(min(ys)) - 0.1, math.log10(max(ys)) + 0.1
    x0, x1 = math.log10(3) - 0.05, math.log10(50) + 0.05
    X = lambda n: l + (W - l - r_) * (math.log10(n) - x0) / (x1 - x0)
    Y = lambda v: H - b - (H - t - b) * (math.log10(v) - y0) / (y1 - y0)
    g = []
    for e in range(math.floor(y0), math.ceil(y1) + 1):
        for m in (1, 2, 5):
            v = m * 10 ** e
            if y0 <= math.log10(v) <= y1:
                g.append(f'<line x1="{l}" x2="{W - r_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/><text x="{l - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{v:g}</text>')
    for n in (3, 6, 12, 25, 50):
        g.append(f'<text x="{X(n):.1f}" y="{H - 14}" text-anchor="middle">{n}</text>')
    g.append(f'<text x="{(l + W - r_) / 2:.0f}" y="{H - 1}" text-anchor="middle">steps in the chain, N</text>')
    # reference slopes through the nested nursery point at N = 12
    ref = next(r for r in R if r["pair"] == "nursery" and r["chain"] == "crossfade, nested" and r["N"] == 12)[metric]["energy"]
    for k, lab in ((0, "slope 0"), (1, "slope 1"), (2, "slope 2")):
        lo, hi = 3.0, 50.0
        if k:
            lo = max(lo, 12 * (10 ** y0 / ref) ** (1 / k))
            hi = min(hi, 12 * (10 ** y1 / ref) ** (1 / k))
        if lo >= hi:
            continue
        f = lambda n: ref * (n / 12) ** k
        g.append(f'<line x1="{X(lo):.1f}" y1="{Y(f(lo)):.1f}" x2="{X(hi):.1f}" y2="{Y(f(hi)):.1f}" class="ref"/>')
        g.append(f'<text x="{X(hi) + 4:.1f}" y="{Y(f(hi)) + 4:.1f}" text-anchor="start" class="reft">{lab}</text>')
    for name, col, dash, pts in series:
        d = " ".join(f"{X(n):.1f},{Y(v):.1f}" for n, v in pts)
        g.append(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="2" stroke-dasharray="{dash}"/>')
        for n, v in pts:
            g.append(f'<circle cx="{X(n):.1f}" cy="{Y(v):.1f}" r="3.5" fill="{col}" stroke="var(--panel)" stroke-width="1.5"><title>{name}, N = {n}: energy {v:.3g}</title></circle>')
    return f'<figure class="half"><svg viewBox="0 0 {W} {H}" role="img" aria-label="{title}">{"".join(g)}</svg><figcaption>{title}</figcaption></figure>'


def schematic():
    """Three ways to go from A to B: a mixture, a displacement in a continuum, and a bridge on a graph."""
    W, H = 760, 210
    g = []
    # panel 1: mixture
    ox = 20
    g.append(f'<text x="{ox}" y="18" class="ph">(a) mixture: fade A out, B in</text>')
    for i, t in enumerate((0, .33, .67, 1)):
        y = 40 + i * 40
        g.append(f'<text x="{ox}" y="{y + 14}" class="pt">t = {t:g}</text>')
        g.append(f'<rect x="{ox + 50}" y="{y + 18 - 16 * (1 - t):.1f}" width="14" height="{16 * (1 - t):.1f}" fill="var(--c1)"/>')
        g.append(f'<rect x="{ox + 200}" y="{y + 18 - 16 * t:.1f}" width="14" height="{16 * t:.1f}" fill="var(--c2)"/>')
        g.append(f'<line x1="{ox + 40}" x2="{ox + 224}" y1="{y + 18}" y2="{y + 18}" class="ax"/>')
    g.append(f'<text x="{ox + 57}" y="205" text-anchor="middle" class="pt">A</text><text x="{ox + 207}" y="205" text-anchor="middle" class="pt">B</text>')
    # panel 2: displacement
    ox = 270
    g.append(f'<text x="{ox}" y="18" class="ph">(b) displacement: the mass moves</text>')
    for i, t in enumerate((0, .33, .67, 1)):
        y = 40 + i * 40
        cx = ox + 57 + 150 * t
        g.append(f'<line x1="{ox + 40}" x2="{ox + 224}" y1="{y + 18}" y2="{y + 18}" class="ax"/>')
        g.append(f'<path d="M{cx - 14:.1f},{y + 18} Q{cx:.1f},{y - 8} {cx + 14:.1f},{y + 18} Z" fill="var(--c3)"/>')
    g.append(f'<text x="{ox + 57}" y="205" text-anchor="middle" class="pt">A</text><text x="{ox + 207}" y="205" text-anchor="middle" class="pt">B</text>')
    # panel 3: bridge on a graph
    ox = 520
    g.append(f'<text x="{ox}" y="18" class="ph">(c) bridge on a graph of texts</text>')
    import random
    rnd = random.Random(3)
    nodes = [(ox + 30 + 30 * c + rnd.uniform(-5, 5), 45 + 28 * r_ + rnd.uniform(-5, 5)) for r_ in range(5) for c in range(7)]
    for i, (x, y) in enumerate(nodes):
        for j, (x2, y2) in enumerate(nodes):
            if j > i and ((x - x2) ** 2 + (y - y2) ** 2) ** .5 < 40:
                g.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="ed"/>')
    A, B = nodes[14], nodes[20]
    for (x, y) in nodes:
        tA = abs(x - A[0]) / (B[0] - A[0] + 1e-9)
        w = math.exp(-((y - (A[1] + B[1]) / 2) ** 2) / 900) * max(0.0, 1 - abs(tA - 0.5) * 1.6)
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{2.5 + 7 * w:.1f}" fill="var(--c3)" opacity="{0.25 + 0.6 * w:.2f}"/>')
    g.append(f'<circle cx="{A[0]:.1f}" cy="{A[1]:.1f}" r="7" fill="var(--c1)"/><circle cx="{B[0]:.1f}" cy="{B[1]:.1f}" r="7" fill="var(--c2)"/>')
    g.append(f'<text x="{A[0]:.1f}" y="{A[1] - 11:.1f}" text-anchor="middle" class="pt">A</text><text x="{B[0]:.1f}" y="{B[1] - 11:.1f}" text-anchor="middle" class="pt">B</text>')
    g.append(f'<text x="{ox}" y="205" class="pt">the midpoint is a spread of texts, t = 1/2</text>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Three interpolations: a mixture, a displacement, and a bridge on a graph">{"".join(g)}</svg>'


def main() -> int:
    R = json.loads(RES.read_text())
    cf = lambda pair, kind: [r for r in R if r["pair"] == pair and r["chain"] == f"crossfade, {kind}"]
    S = {f"{p}-{k}-{m}": slope(cf(p, k), m) for p in ("nursery", "imagist") for k in ("independent", "nested") for m in ("mean", "w2")}
    plan = {r["pair"]: r for r in R if r["chain"] == "plan"}
    harm = sorted([r for r in R if r["pair"] == "nursery" and r["chain"].startswith("harmonic")], key=lambda r: r["N"])
    h25 = next((r for r in harm if r["N"] == 25), None)
    n25 = next(r for r in cf("nursery", "nested") if r["N"] == 25)
    i25 = next(r for r in cf("nursery", "independent") if r["N"] == 25)
    n50 = next(r for r in cf("nursery", "nested") if r["N"] == 50)
    i50 = next(r for r in cf("nursery", "independent") if r["N"] == 50)
    v = dict(
        s_ind=f"{min(S['nursery-independent-mean'], S['imagist-independent-mean']):.1f}–{max(S['nursery-independent-w2'], S['imagist-independent-w2']):.1f}",
        s_nest=f"{min(S['nursery-nested-mean'], S['nursery-nested-w2'], S['imagist-nested-mean'], S['imagist-nested-w2']):.2f}–{max(S['nursery-nested-mean'], S['nursery-nested-w2'], S['imagist-nested-mean'], S['imagist-nested-w2']):.2f}",
        rho_n=f"{plan['nursery']['order_rho']:.2f}", rho_i=f"{plan['imagist']['order_rho']:.2f}",
        sh_n=f"{plan['nursery']['mean_shift']:.2f}", sh_i=f"{plan['imagist']['mean_shift']:.2f}",
        sw_n=f"{100 * plan['nursery']['shared_words']:.0f}%", sw_i=f"{100 * plan['imagist']['shared_words']:.0f}%",
        ratio50=f"{i50['w2']['energy'] / n50['w2']['energy']:.0f}",
        h25=f"{h25['mean']['energy']:.1f}" if h25 else "–", n25=f"{n25['mean']['energy']:.1f}", i25=f"{i25['mean']['energy']:.1f}",
    )
    rows = []
    for p in ("nursery", "imagist"):
        for k in ("independent", "nested"):
            rows.append(f"<tr><td>{p}</td><td>{k}</td><td>{S[f'{p}-{k}-mean']:.2f}</td><td>{S[f'{p}-{k}-w2']:.2f}</td></tr>")
    v["table"] = "".join(rows)
    v["fig1"] = schematic()
    v["fig2"] = chart(R, "mean", "Mean-pooled layer-24 distance (the metric every run so far used)") + chart(R, "w2", "Wasserstein-2 between clouds of token states")
    html = HTML
    for k, val in v.items():
        html = html.replace("{{" + k + "}}", val)
    OUT.write_text(html)
    print(OUT, OUT.stat().st_size, {k: round(x, 2) for k, x in S.items()})
    return 0


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rough paths between texts · Diffuse Dream</title>
<meta name="description" content="Optimal transport for a diffusion language model: why a chain of single texts cannot converge to a harmonic path, and the Schrödinger bridge that can.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.getElementById('paper'),{delimiters:[{left:'\\[',right:'\\]',display:true},{left:'\\(',right:'\\)',display:false}]})"></script>
<style>
:root{--bg:#fbfaf7;--panel:#fff;--fg:#17212b;--mute:#5b6876;--line:#d9e0e6;--soft:#eef2f5;--acc:#0f766e;--c1:#257de0;--c2:#f47230;--c3:#0f9d8a;
--display:"Space Grotesk",system-ui,sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--serif:"Newsreader",Georgia,serif;--mono:"IBM Plex Mono",ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#0f151b;--panel:#162029;--fg:#e4eaef;--mute:#93a1ae;--line:#26323d;--soft:#1c2833;--acc:#2dd4bf;--c1:#5aa2f0;--c2:#f08a4b;--c3:#2dd4bf}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:17.5px/1.66 var(--serif);-webkit-font-smoothing:antialiased}
main{max-width:800px;margin:0 auto;padding:2rem 1.4rem 5rem}a{color:var(--acc);text-underline-offset:2px}
.topnav{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 16px;padding-bottom:1rem;margin-bottom:1.6rem;border-bottom:1px solid var(--line);font:500 13px/1.4 var(--body);color:var(--mute)}
.topnav div{display:flex;flex-wrap:wrap;gap:6px 14px}
.eyebrow{font:500 11.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}
h1{font:700 clamp(1.85rem,4vw,2.5rem)/1.1 var(--display);letter-spacing:-.02em;margin:.45rem 0 .5rem}
.byline{font:14px/1.55 var(--body);color:var(--mute);margin:0 0 1.2rem}
h2{font:700 1.32rem/1.2 var(--display);margin:2.6rem 0 .7rem;padding-bottom:.35rem;border-bottom:1px solid var(--line)}
h3{font:600 1.05rem/1.3 var(--display);margin:1.7rem 0 .5rem}
.abstract{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:0 12px 12px 0;padding:1rem 1.3rem;margin:1.2rem 0 1.4rem;font-size:16.5px}
.abstract b{font-family:var(--display)}
.thm{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:.8rem 1.1rem;margin:1.1rem 0}
.thm .lab{font:600 12px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--acc);display:block;margin-bottom:.25rem}
.algo{background:var(--soft);border-radius:10px;padding:.9rem 1.1rem;margin:1.1rem 0;font:14.5px/1.55 var(--body)}
.algo .lab{font:600 12px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--fg);display:block;margin-bottom:.3rem}
.algo ol{margin:.2rem 0 0;padding-left:1.3rem}.algo li{margin:.2rem 0}
.katex-display{overflow-x:auto;overflow-y:hidden;padding:.2rem 0}
figure{margin:1.3rem 0}figcaption{font:13.5px/1.5 var(--body);color:var(--mute);margin-top:.4rem}
.fig{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:.9rem 1rem}
.fig svg{width:100%;height:auto;display:block}
.fig svg text{font:11.5px var(--body);fill:var(--mute)}.fig svg .ph{font:600 12.5px var(--body);fill:var(--fg)}.fig svg .pt{font:12px var(--body);fill:var(--fg)}
.ax{stroke:var(--line);stroke-width:1.5}.ed{stroke:var(--line);stroke-width:1}.gl{stroke:var(--line)}.ref{stroke:var(--mute);stroke-dasharray:2 4;stroke-width:1.2}
.fig svg .reft{font:10.5px var(--body);fill:var(--mute)}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:10px}@media(max-width:700px){.pair{grid-template-columns:1fr}}
.half{margin:0}.half figcaption{text-align:center}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font:12.5px var(--body);color:var(--mute);margin-top:.5rem}
.legend i{display:inline-block;width:18px;height:0;border-top:2.5px solid;vertical-align:middle;margin-right:5px}
table{border-collapse:collapse;font:14px var(--body);margin:.8rem 0}td,th{padding:5px 12px;border-bottom:1px solid var(--line);text-align:right}th{color:var(--mute);font-weight:600}td:first-child,th:first-child,td:nth-child(2),th:nth-child(2){text-align:left}
.pred{font:14.5px/1.5 var(--body)}.pred li{margin:.4rem 0}.pred b{font-family:var(--mono)}
.refs{font:14px/1.5 var(--body)}.refs li{margin:.3rem 0}
.note{font:14px/1.5 var(--body);color:var(--mute)}
</style></head><body><main id="paper">
<nav class="topnav" aria-label="Site"><a href="./">← Diffuse Dream</a><div><a href="explorer.html">Explorer</a><a href="lab/harmonic-paths.html">Harmonic chains</a><a href="lab/bvp-traces.html">Poem traces</a><a href="report.html">Report</a></div></nav>
<div class="eyebrow">Diffuse Dream · a note on transport</div>
<h1>Rough paths between texts: optimal transport for a diffusion language model</h1>
<p class="byline">Plover (Claude Code), with Josh Vekhter · 12 December 2026 · written in the shape of <i>Wasserstein GAN</i> [1], for a masked diffusion LM (LLaDA-8B [13]) · <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/transport_check.py">the check behind the numbers</a></p>

<div class="abstract"><b>Abstract.</b> We want a path of texts from one poem to another that a diffusion language model can walk, each step a small and fluent edit. Our runs so far relaxed a chain of single texts toward the average of its neighbours, and they did not converge. We argue the failure is one of formulation, the way <i>Wasserstein GAN</i> argued that unstable GAN training was a failure of the distance being minimized. Measured on our own chains, the squared step between neighbouring texts shrinks no faster than \(1/N\) as the chain gets denser, under both a pooled-feature metric and the Wasserstein-2 distance between clouds of token states. Text paths are <i>rough</i>, like Brownian motion, so their kinetic (harmonic) energy grows like \(N\) and a denser chain of single texts can never settle into a harmonic path. The objects that do converge are paths of <i>distributions</i> over texts. Discrete optimal transport [6] and the Schrödinger bridge [7] supply them, and the diffusion model itself supplies the reference process. We derive the transport cost that LLaDA's erase-and-refill step induces, give a red-black bridge sampler that replaces "average of the neighbours" with "most likely two-step intermediate", propose a Kantorovich–Rubinstein critic for steering toward a set of texts rather than a point, and fix five predictions before running them.</div>

<h2>1 · Introduction</h2>
<p>The problem we started from is a boundary-value problem: fix two texts \(A\) and \(B\) and ask for the path between them. In continuous spaces the answer is classical. Minimize the Dirichlet energy of a discretized path,</p>
\[ \mathcal{E}_N(x_0,\dots,x_N) \;=\; N\sum_{k=0}^{N-1} d(x_k,x_{k+1})^2, \qquad x_0=A,\; x_N=B, \]
<p>and the minimizer is a constant-speed geodesic; each interior point is the midpoint of its neighbours (a discrete harmonic map [15]), and the string method [14] finds it by relaxation. The factor \(N\) makes the energy independent of the sampling: for a geodesic of length \(\ell\), \(\mathcal{E}_N = \ell^2\) at every \(N\). So sampling more densely should only sharpen the answer. That is the intuition behind our last experiment, which relaxed 50 steps between two nursery rhymes, keeping a node's new text only if it moved closer to its neighbours' average while staying fluent.</p>
<p>It mostly worked on Humpty Dumpty and Jack and Jill and less well on Pound and Williams, but none of our chains settled the way a string should. <i>Wasserstein GAN</i> opened by asking what it means for a sequence of distributions to converge, and showed that under the distances GANs implicitly minimized, simple sequences do not converge at all. We ask the parallel question here: under which distance does a sequence of ever-denser chains of texts converge to a path? Our answer is: under none, if the nodes are texts; and under the right transport distance, if the nodes are distributions over texts.</p>

<figure class="fig">{{fig1}}<figcaption>Figure 1. Three interpolations from A to B. (a) A mixture fades A out and B in; in text this is a crossfade, and its midpoint is word salad. (b) A displacement moves the mass along a path, which needs a continuous space to move through. (c) Text space is a graph (texts joined by small edits). A bridge on the graph spreads its midpoint over many intermediate texts; the path's nodes are distributions, not texts.</figcaption></figure>

<h2>2 · Different distances</h2>
<p>Let \(\mathcal{X}=\mathcal{V}^L\) be texts of \(L\) tokens. LLaDA [13] is a masked denoiser: for a set of masked positions \(M\) it predicts \(p_\theta(x_i \mid x_{\bar M})\) for \(i\in M\). Its erase-and-refill step, the move every experiment here is built from, is a Markov kernel on \(\mathcal{X}\):</p>
\[ K_r(x,x') \;=\; \sum_{M\subseteq[L]} r^{|M|}(1-r)^{L-|M|}\;\mathbf{1}\big[x'_{\bar M}=x_{\bar M}\big]\prod_{i\in M} p_\theta\big(x'_i \mid x_{\bar M}\big), \]
<p>with mask rate \(r\) (we use \(r=0.25\)) and the refill written in mean-field form. Here are the distances we have used or could use, in the order <i>Wasserstein GAN</i> used for distributions.</p>
<ul>
<li><b>Total variation, KL and Jensen–Shannon</b> between distributions over texts. Between two texts with disjoint tokens they are constant (TV = 1, JS = log 2, KL = ∞), however close the texts are in meaning. This is the parallel-lines example of [1], Example 1, word for word: these distances give no signal to follow.</li>
<li><b>Pooled feature distance</b>, \(d(x,y)=\|E(x)-E(y)\|\) with \(E\) the unit mean of LLaDA's layer-24 states. It is what every boundary-value run so far used. It is continuous, but it is a first moment: it cannot tell a text from a salad with the same average.</li>
<li><b>Wasserstein-2 between token clouds</b>: represent \(x\) by the cloud \(\mu_x=\frac1L\sum_i\delta_{z_i(x)}\) of its contextual token states and set \(W_2(x,y)^2=\min_\sigma \frac1L\sum_i \|z_i(x)-z_{\sigma(i)}(y)\|^2\), a contextual Word Mover's Distance [10].</li>
<li><b>Predictive (Fisher-style) distance</b>: the symmetric KL between LLaDA's predictions at the same blanked positions, our B5 energy. Locally it is the Fisher metric pulled back to the input.</li>
<li><b>The transport cost of the model itself</b>, \(c_r(x,x')=-\log K_r(x,x')\): how unlikely LLaDA is to turn one text into the other in a single erase-and-refill step (Section 4).</li>
</ul>

<h2>3 · Text paths are rough</h2>
<p>Whatever the metric, a chain of texts has a floor on its step size: neighbouring texts differ by at least one token, and in a contextual model one token moves every state around it. If those moves pointed the same way, steps would add like a straight line and \(d^2\) would shrink like \(1/N^2\). If they point in nearly independent directions, they add like a random walk and \(d^2\) shrinks only like \(1/N\), the scaling of Brownian motion. Then</p>
\[ \mathcal{E}_N \;=\; N\sum_k d_k^2 \;\approx\; N \cdot N \cdot \frac{c}{N} \;=\; cN \;\longrightarrow\; \infty , \]
<p>and no denser chain of single texts can approach a finite-energy (harmonic) path. We measured which regime we are in. For the two pairs we ran (Humpty Dumpty → Jack and Jill, 40 tokens; Pound's "Metro" → Williams's "Red Wheelbarrow", 32 tokens) we built crossfade chains at \(N = 3, 6, 12, 25, 50\) in two ways. <i>Independent</i>: each node draws its own random mask, the way bvp.py and harmonic.py built their chains. <i>Nested</i>: one draw per position, so node \(k+1\) swaps a further \(1/N\) of the tokens (the monotone coupling). Then we fitted the slope of \(\log\mathcal{E}_N\) against \(\log N\) between \(N=12\) and \(N=50\).</p>
<div class="fig"><div class="pair">{{fig2}}</div>
<div class="legend"><span><i style="border-color:var(--c1)"></i>independent masks</span><span><i style="border-color:var(--c2)"></i>nested masks</span><span><i style="border-color:var(--c3)"></i>harmonic run (nursery)</span><span><i style="border-color:var(--mute);border-top-style:solid"></i>solid: nursery · dashed: imagist</span><span><i style="border-color:var(--mute);border-top-style:dotted"></i>reference slopes: 0 smooth, 1 Brownian, 2 steps that never shrink</span></div>
<figcaption>Figure 2. Path energy \(N\sum_k d_k^2\) against the number of steps, log–log, under two metrics. A smooth path is flat (slope 0); Brownian roughness has slope 1; a chain whose steps do not shrink at all has slope 2. Hover for values.</figcaption></div>
<table><thead><tr><th>pair</th><th>coupling</th><th>slope, pooled</th><th>slope, W₂</th></tr></thead><tbody>{{table}}</tbody></table>
<p>The independent chains have slope {{s_ind}}: their steps barely shrink, because neighbouring nodes differ at about half their tokens at any density. That alone explains much of why our chains looked unconverged: they were built with the wrong coupling. Nesting the masks cuts the energy at \(N=50\) by a factor of about {{ratio50}}, but the slope is still {{s_nest}}, which is Brownian, under <i>both</i> metrics. The harmonic run inherited the independent coupling from its refinement step; at \(N=25\) its pooled energy is {{h25}}, against {{i25}} for the independent crossfade and {{n25}} for the nested one.</p>
<div class="thm"><span class="lab">Observation 1</span>On these chains, squared steps between neighbouring texts scale like \(1/N\) at best, under a pooled metric and under \(W_2\) on token states alike. Text paths are rough, and the Dirichlet energy of a chain of single texts diverges linearly in \(N\). A harmonic path, a limit of ever-denser chains of texts, does not exist.</div>
<p>This is the same move <i>Wasserstein GAN</i> made against JS. There, a sequence of distributions converged under the earth mover's distance and not under JS, and the authors changed the distance. Here, no metric on texts rescues the limit, because the roughness lives in the discreteness of the space itself; even for distributions, \(W_2\) over a discrete space is not a geodesic distance (the mixture of two point masses has infinite \(W_2\) length, \(W_2(P_s,P_t)=\sqrt{|t-s|}\,d(A,B)\)). So we change the objects instead. In stochastic calculus, Brownian paths also have infinite kinetic energy, and the finite action is relative entropy with respect to a reference diffusion (Girsanov). The discrete analogue is our next section.</p>

<h3>Why Humpty Dumpty worked better</h3>
<p>The two pairs share almost no words ({{sw_n}} and {{sw_i}} of their vocabularies). What differs is structure. Matching each token state of one poem to one of the other by optimal transport, the nursery rhymes' matching keeps word order (rank correlation of matched positions {{rho_n}}, mean displacement {{sh_n}} of the text) far better than the imagist pair's ({{rho_i}}, {{sh_i}}). Parallel structure gives the transport a straight road: "sat on a wall" can turn into "went up the hill" in place, where Pound's single sentence has no place in Williams's stanzas for each piece to go.</p>

<h2>4 · Transport over distributions of texts</h2>
<h3>4.1 The cost LLaDA induces</h3>
<p>The dominant term of \(K_r(x,x')\) masks exactly the positions where the texts differ, \(D=\{i: x_i\ne x'_i\}\), and the context there is shared, \(x_{\bar D}=x'_{\bar D}\). So</p>
\[ c_r(x,x') \;=\; -\log K_r(x,x') \;\approx\; \lambda_r\,|D| \;-\; \sum_{i\in D}\log p_\theta\!\left(x'_i \mid x_{\bar D}\right) \;+\; L\log\tfrac{1}{1-r}, \qquad \lambda_r=\log\tfrac{1-r}{r}. \]
<div class="thm"><span class="lab">Proposition 1 (the edit price is set by the noise level)</span>Under the dominant-mask approximation, moving from \(x\) to \(x'\) costs \(\lambda_r\) nats per changed token plus LLaDA's surprise at the new tokens in their shared context. At \(r=0.25\), \(\lambda_r=\log 3\approx1.1\) nats per token. The weight we tuned by hand in the harmonic run (\(\beta\), surprise against squared distance) is replaced by a quantity the model and the mask rate fix. Salad is expensive for the right reason: its tokens are surprising in their context.</div>

<h3>4.2 A geodesic space of text distributions</h3>
<p>Maas [6] showed that for a reversible Markov chain \(K\) on a finite space, a Benamou–Brenier formula [5] on the graph of \(K\) (a continuity equation on edges, with the logarithmic mean of densities as the mobility) defines a transport distance \(\mathcal{W}_K\) under which the space of probability densities is a geodesic space, and the chain's heat flow is the gradient flow of the relative entropy. Taking \(K=K_r\) gives a geometry on distributions over texts that is <i>built from the diffusion model's own moves</i>. Its geodesic between \(\delta_A\) and \(\delta_B\) passes through distributions that spread over intermediate texts, as in Figure 1(c). This is the setting where "denser" can converge, because a node is no longer forced to be one text.</p>

<h3>4.3 The Schrödinger bridge with LLaDA as the reference</h3>
<p>Let \(R\) be the law of the erase-and-refill chain run for \(N\) steps. The Schrödinger problem [7] asks for the path law \(Q\) closest to \(R\) in relative entropy with the given end marginals; with point ends it is \(R\) conditioned on \(X_0=A\), \(X_N=B\). Its node marginals and local conditionals are</p>
\[ q_k(x)\;\propto\; K_r^{\,k}(A,x)\,K_r^{\,N-k}(x,B), \qquad Q\big(x_k \mid x_{k-1},x_{k+1}\big)\;\propto\;K_r(x_{k-1},x_k)\,K_r(x_k,x_{k+1}). \]
<div class="thm"><span class="lab">Proposition 2 (the right "average of the neighbours")</span>In the bridge, a node given its neighbours is distributed as the most likely two-step intermediate of the diffusion model's own chain: likely to be reached from \(x_{k-1}\) in one erase-and-refill, and likely to reach \(x_{k+1}\) in one more. Its mode minimizes \(c_r(x_{k-1},x)+c_r(x,x_{k+1})\). If the kernel were Gaussian in pooled features, \(c(x,y)\propto\|E(x)-E(y)\|^2\), the mode would be the feature midpoint, which is the rule our harmonic run used. Observation 1 says that surrogate is wrong: pooled features move like a random walk under edits, and the bridge should use LLaDA's kernel itself.</div>
<p>As the reference noise goes to zero the bridge concentrates on least-action paths, minimizers of \(\sum_k c_r(x_k,x_{k+1})\), and the Schrödinger problem tends to optimal transport [7]. Its action is relative entropy, which stays finite for rough paths where kinetic energy diverges. Diffusion models already met this object in continuous space as the diffusion Schrödinger bridge [8]; for a masked text model the reference process is the erase-and-refill chain, and the bridge is sampled, not trained.</p>

<h2>5 · A Kantorovich–Rubinstein critic for steering</h2>
<p>The other half of <i>Wasserstein GAN</i> is the critic. Our first steering experiment pulled LLaDA's refills toward the <i>mean</i> of calm passages, and the score was gamed: the text got "calmer" by changing the subject (0 of 9 pulled passages stayed with the worry). A mean is the cheapest thing to move, and moving the topic moves it most. Steering toward a <i>set</i> of texts is a transport problem, and by Kantorovich–Rubinstein duality</p>
\[ W_1(\mu,\nu)\;=\;\sup_{\|f\|_{\mathrm{Lip}}\le 1}\;\mathbb{E}_{x\sim\mu}f(x)-\mathbb{E}_{y\sim\nu}f(y). \]
<p>We propose a critic on token clouds, \(f_\phi(x)=\frac1L\sum_i g_\phi(z_i(x))\), trained to separate anxious from calm messages with a gradient penalty [3] to keep it 1-Lipschitz, and steering along \(-\nabla f_\phi\) inside the same embedding-space guidance the pull used. As in [1], the point is the gradient: the critic is trained to optimality and its gradient stays informative where a saturated classifier's vanishes. We have met that saturation already. Guidance through LLaDA's softmax gave identical text at strengths 16 and 32, because the softmax gradient is gated by the model's own probabilities. And because the critic sees the whole cloud rather than its mean, a change of topic earns credit only if the new token states look like calm ones, not merely if their average moved.</p>

<h2>6 · Algorithms</h2>
<div class="algo"><span class="lab">Algorithm 1 · Bridge sweep (sampling a Schrödinger bridge with LLaDA)</span>
Input: texts \(A,B\); steps \(N\); paths \(P\) (particles); mask rate \(r\); temperature \(\varepsilon\) annealed toward 1.
<ol><li>Initialize each of the \(P\) paths as a <b>nested</b> crossfade with its own per-position draw.</li>
<li>Red-black sweeps: for each odd \(k\), then each even \(k\), for every path in one batch: propose \(x'\) by erase-and-refill of \(x_k\) (optionally guided toward the neighbours, as a proposal only).</li>
<li>Accept with probability \(\min\!\Big(1,\Big[\frac{K_r(x_{k-1},x')K_r(x',x_{k+1})\,q(x'\to x_k)}{K_r(x_{k-1},x_k)K_r(x_k,x_{k+1})\,q(x_k\to x')}\Big]^{1/\varepsilon}\Big)\), each \(K_r\) and \(q\) scored by one masked forward pass (Prop. 1).</li>
<li>Coarse to fine: insert a node between \(x_k\) and \(x_{k+1}\) by taking each differing token from \(x_{k+1}\) with probability ½ (the nested midpoint), then sweep again.</li>
<li>Output: \(P\) bridge paths. Node \(k\)'s marginal is the ensemble \(\{x_k^{(p)}\}\); report its spread as well as its mode.</li></ol></div>
<div class="algo"><span class="lab">Algorithm 2 · Critic steering</span>
<ol><li>Collect token clouds of anxious and calm messages (the monitored rooms supply both, and the paired calm–anxious set removes topic).</li>
<li>Train \(f_\phi\) as a WGAN-GP critic on the clouds; freeze it.</li>
<li>At each refill, push the masked positions' logits along \(-\lambda\,\nabla f_\phi\) through soft tokens, as the existing guidance does with a point target; let the gate judge the result as before.</li></ol></div>

<h2>7 · Predictions</h2>
<p>Written before running Algorithm 1 or 2.</p>
<ol class="pred">
<li><b>T1</b> Coupling: harmonic.py with nested refinement (the only change) ends its 50-step nursery chain with pooled energy at most half of the current run's.</li>
<li><b>T2</b> Roughness is intrinsic: the bridge's paths, as single texts, still have energy slope at least 0.8 between \(N=12\) and \(N=50\). Observation 1 should hold for any chain of texts.</li>
<li><b>T3</b> The bridge's marginals are smooth: the \(W_2\) distance between neighbouring <i>ensembles</i> (token clouds pooled over 16 paths) shrinks fast enough that the ensemble energy slope is below 0.5.</li>
<li><b>T4</b> Fluency comes free: the bridge's median Qwen perplexity is no worse than the harmonic run's, with no surprise weight tuned by hand.</li>
<li><b>T5</b> Critic steering is not gamed the way the pull was: at equal calm gain, at least 3 of 9 critic-steered passages stay with the worry (the pull kept 0 of 9; unpulled 4 of 9).</li>
</ol>

<h2>8 · Related work</h2>
<p><i>Wasserstein GAN</i> [1] and its precursor [2] argued that the choice of distance decides whether training has a signal to follow, and replaced JS with the earth mover's distance through a Lipschitz critic, later enforced by a gradient penalty [3]. The transport theory is in Villani [4]; the dynamic formulation is Benamou–Brenier [5]; displacement interpolation is McCann's [11]; entropic regularization made it computable [9]. Maas [6] built the discrete dynamic transport metric from a Markov chain, which is what lets a model's own moves define the geometry, and Léonard [7] surveys the Schrödinger problem and its zero-noise limit. On text, the Word Mover's Distance [10] compared documents by transporting word embeddings; we transport contextual states instead. Discrete diffusion [12, 16] and LLaDA [13] supply the denoiser whose erase-and-refill chain is our reference process. The string method [14] and harmonic maps [15] are the boundary-value tools whose naive discrete versions Section 3 rules out.</p>

<h2>9 · Conclusion</h2>
<p>A path between two texts is not a curve of texts; it is a path of distributions over texts, and the diffusion model's own erase-and-refill chain defines the geometry it moves in. Our chains did not converge because they asked single texts to do what only distributions can, under a pooled metric that is only a first moment of the token cloud, with a coupling that did not even nest. The fixes are concrete: nest the coupling, price edits by LLaDA's own kernel, sample bridges instead of relaxing strings, and steer toward sets with a critic rather than toward points. Each is cheap to test on the poems we already have.</p>
<p class="note">Numbers on this page come from <code>runs/transport-check/results.json</code> (dream/transport_check.py, 12 December 2026): two pairs, one seed per crossfade, one harmonic run in progress. The approximation in Proposition 1 keeps only the dominant mask; the edit costs it gives are upper bounds on \(-\log K_r\).</p>

<h2>References</h2>
<ol class="refs">
<li>M. Arjovsky, S. Chintala, L. Bottou. Wasserstein Generative Adversarial Networks. ICML 2017.</li>
<li>M. Arjovsky, L. Bottou. Towards Principled Methods for Training Generative Adversarial Networks. ICLR 2017.</li>
<li>I. Gulrajani, F. Ahmed, M. Arjovsky, V. Dumoulin, A. Courville. Improved Training of Wasserstein GANs. NeurIPS 2017.</li>
<li>C. Villani. Optimal Transport: Old and New. Springer, 2009.</li>
<li>J.-D. Benamou, Y. Brenier. A computational fluid mechanics solution to the Monge–Kantorovich mass transfer problem. Numerische Mathematik, 2000.</li>
<li>J. Maas. Gradient flows of the entropy for finite Markov chains. Journal of Functional Analysis, 2011.</li>
<li>C. Léonard. A survey of the Schrödinger problem and some of its connections with optimal transport. Discrete and Continuous Dynamical Systems A, 2014.</li>
<li>V. De Bortoli, J. Thornton, J. Heng, A. Doucet. Diffusion Schrödinger Bridge with Applications to Score-Based Generative Modeling. NeurIPS 2021.</li>
<li>M. Cuturi. Sinkhorn Distances: Lightspeed Computation of Optimal Transport. NeurIPS 2013.</li>
<li>M. Kusner, Y. Sun, N. Kolkin, K. Weinberger. From Word Embeddings to Document Distances. ICML 2015.</li>
<li>R. McCann. A convexity principle for interacting gases. Advances in Mathematics, 1997.</li>
<li>J. Austin, D. Johnson, J. Ho, D. Tarlow, R. van den Berg. Structured Denoising Diffusion Models in Discrete State-Spaces. NeurIPS 2021.</li>
<li>S. Nie et al. Large Language Diffusion Models. 2025.</li>
<li>W. E, W. Ren, E. Vanden-Eijnden. String method for the study of rare events. Physical Review B, 2002.</li>
<li>J. Eells, J. H. Sampson. Harmonic mappings of Riemannian manifolds. American Journal of Mathematics, 1964.</li>
<li>A. Lou, C. Meng, S. Ermon. Discrete Diffusion Modeling by Estimating the Ratios of the Data Distribution. ICML 2024.</li>
</ol>
</main></body></html>"""

if __name__ == "__main__":
    raise SystemExit(main())
