"""Agent: Turnstone (Gemini) · 2026-12-11

Build the two dedicated experiment pages:
  - docs/long-sit.html  (The Long Sit & The Labyrinth)
  - docs/pdd.html       (Progressive Denoising Distillation: Inpainting -> LoRA)

Reuses the exact real-data SVG charts from docs/index.html and docs/methods.html
so every number and curve stays synced with the rest of the site.

Usage:
  python3 scripts/build_experiment_pages.py
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SHARED_CSS = """
:root{
  --bg:#f5f7f8; --panel:#ffffff; --fg:#141e27; --muted:#475569; --line:#d5dde5;
  --soft:#eef2f5; --accent:#0f766e; --warn:#d97706; --bad:#dc2626;
  --display:"Space Grotesk",system-ui,sans-serif;
  --body:"IBM Plex Sans",system-ui,sans-serif;
  --serif:"Newsreader",Georgia,serif;
  --mono:"IBM Plex Mono",ui-monospace,monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#0f151b; --panel:#162029; --fg:#eaf0f5; --muted:#a8b6c4; --line:#283542;
  --soft:#1c2833; --accent:#2dd4bf; color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16.5px/1.65 var(--body);-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-underline-offset:.18em}
.wrap{max-width:940px;margin:0 auto;padding:28px 20px 72px;display:flex;flex-direction:column;gap:36px}
.subnav{display:flex;flex-wrap:wrap;gap:8px 16px;padding-bottom:14px;border-bottom:1px solid var(--line);font:500 .88rem var(--body);color:var(--muted)}
.subnav a{text-decoration:none}
.subnav a:hover{text-decoration:underline}
.subnav a.here{color:var(--fg);font-weight:600}
.eyebrow{font:600 .74rem var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--accent)}
h1{font:700 2.25rem/1.12 var(--display);margin:6px 0 8px;text-wrap:balance}
.subtitle{font:400 1.12rem/1.5 var(--serif);color:var(--muted);margin:0 0 18px;max-width:68ch}
h2{font:700 1.45rem/1.22 var(--display);margin:0 0 10px}
h3{font:600 1.08rem/1.3 var(--display);margin:0 0 6px}
p{margin:0 0 12px;max-width:70ch}
.note{font-size:.92rem;color:var(--muted)}
.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:10px 0 0}
@media (max-width:700px){.kpis{grid-template-columns:1fr}}
.kpi{padding:14px 16px;border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:11px;background:var(--panel)}
.kpi .kn{display:block;font:700 1.25rem/1.2 var(--display);color:var(--fg);margin-bottom:4px}
.kpi .kl{display:block;font-size:.86rem;line-height:1.45;color:var(--muted)}
.card-panel{padding:22px 24px;border:1px solid var(--line);border-radius:14px;background:var(--panel)}
.setup-wrap{margin:10px 0 4px;padding:12px 14px;border:1px solid var(--line);border-radius:10px;background:var(--bg)}
.setup-lbl{font:600 .72rem var(--mono);text-transform:uppercase;letter-spacing:.07em;color:var(--muted);margin-bottom:6px}
.setup-svg, figure.fig svg{display:block;width:100%;height:auto;overflow:visible}
.sbox,.dbox{fill:var(--panel);stroke:var(--line);stroke-width:1.2}
.sbox.acc,.dbox.kg{stroke:var(--accent);stroke-width:1.6;fill:color-mix(in srgb,var(--accent) 7%,var(--panel))}
.sbox.warn,.dbox.kd{stroke:#d97706;stroke-width:1.5;fill:color-mix(in srgb,#d97706 7%,var(--panel))}
.scap,.cap{font:600 13px var(--display,system-ui);fill:var(--fg)}
.slab,.lab{font:400 11.5px var(--body,system-ui);fill:var(--muted)}
.lab.xs{font-size:10.5px}.lab.sm{font-size:11.5px}
.qt{font:italic 11.5px var(--serif);fill:var(--fg)}
.frame{fill:none;stroke:var(--line)}
.grid{stroke:var(--line);stroke-width:.8}
.arr{fill:none;stroke:var(--muted);stroke-width:1.6}
.ahp,.ahq{fill:var(--muted)}
.fix{fill:#dc2626}
figure.fig{margin:14px 0 0;padding:16px 18px;border:1px solid var(--line);border-radius:12px;background:var(--panel)}
figure.fig figcaption{margin-top:10px;font-size:.88rem;line-height:1.52;color:var(--muted)}
.seed-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:12px}
@media (max-width:740px){.seed-grid{grid-template-columns:1fr}}
.seed-card{padding:16px 18px;border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:11px;background:var(--panel);display:flex;flex-direction:column;gap:8px}
.seed-card.warn{border-left-color:#d97706}
.seed-card.bad{border-left-color:#dc2626}
.seed-card.muted{border-left-color:var(--muted)}
.seed-head{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.seed-head .sk{font:600 .72rem var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--accent)}
.seed-card.warn .seed-head .sk{color:#d97706}
.seed-card.bad .seed-head .sk{color:#dc2626}
.seed-card.muted .seed-head .sk{color:var(--muted)}
.seed-head .sp{font:500 .76rem var(--mono);color:var(--muted)}
.seed-card blockquote{margin:0;padding:9px 11px;border-radius:8px;background:var(--bg);border:1px solid var(--line);font:italic .88rem/1.5 var(--serif);color:var(--fg)}
.ex-pair{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:12px 0 14px}
@media (max-width:720px){.ex-pair{grid-template-columns:1fr}}
.ex-box{padding:13px 15px;border:1px solid var(--line);border-left:3px solid var(--muted);border-radius:9px;background:var(--panel);font-size:.94rem;line-height:1.58}
.ex-box.good{border-left-color:var(--accent)}
.ex-box.warn{border-left-color:#d97706}
.ex-tag{display:block;font:600 .72rem var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--muted);margin-bottom:6px}
.ex-box.good .ex-tag{color:var(--accent)}
.ex-box.warn .ex-tag{color:#d97706}
.ex-box blockquote{margin:0;color:var(--fg);font-style:italic}
.ex-box mark{background:color-mix(in srgb,var(--accent) 22%,transparent);color:var(--fg);padding:0 3px;border-radius:3px;font-style:normal}
.ex-box mark.del{background:color-mix(in srgb,#dc2626 18%,transparent)}
.callout{padding:16px 20px;border:1px solid var(--line);border-left:4px solid #d97706;border-radius:11px;background:var(--panel);font-size:.95rem}
.math-box{padding:16px 20px;border:1px solid var(--line);border-radius:12px;background:var(--panel);overflow-x:auto;margin:12px 0}
.next-list{margin:8px 0 0;padding-left:1.3rem;display:flex;flex-direction:column;gap:10px}
.foot-links{display:flex;flex-wrap:wrap;gap:10px 18px;padding-top:16px;border-top:1px solid var(--line);font-size:.92rem;font-weight:500}
"""


def nav(active: str) -> str:
    items = [
        ("./", "← Diffuse Dream overview", ""),
        ("long-sit.html", "1 · Long Sit", "long-sit"),
        ("monitor.html", "2 · Judge in the Loop", "monitor"),
        ("pdd.html", "3 · Inpainting → LoRA (PDD)", "pdd"),
        ("carts/", "4 · Dreamed Atari", "carts"),
        ("report.html", "Report", "report"),
        ("runs.html", "All runs", "runs"),
    ]
    links = []
    for href, label, key in items:
        cls = ' class="here"' if key == active else ""
        links.append(f'<a href="{href}"{cls}>{label}</a>')
    return '<nav class="subnav" aria-label="Experiment navigation">' + "".join(links) + "</nav>"


def main():
    idx = (ROOT / "docs/index.html").read_text()
    svgs = re.findall(r"<svg\b[^>]*>.*?</svg>", idx, flags=re.S)
    svg_setup_sit = svgs[2]
    svg_longsit_curve = svgs[11]
    svg_labyrinth_curve = svgs[12]
    svg_update_cycle = svgs[15]
    svg_basin = svgs[16]

    meth = (ROOT / "docs/methods.html").read_text()
    m_i = meth.find('id="future"')
    m_svgs = re.findall(r"<svg\b[^>]*>.*?</svg>", meth[m_i:], flags=re.S)
    svg_pdd_round = m_svgs[0]

    # ── 1. docs/long-sit.html ────────────────────────────────────────────────
    long_sit_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>The Long Sit &amp; The Labyrinth · Diffuse Dream</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<style>{SHARED_CSS}</style>
</head><body>
<div class="wrap">
  {nav("long-sit")}

  <header>
    <div class="eyebrow">Diffuse Dream · Experiment 1 · Unattended long rollouts</div>
    <h1>The Long Sit &amp; The Labyrinth</h1>
    <p class="subtitle">What happens when a language model rewrites its own passage 1,000 times with no prompt and no judge, and what breaks a frozen loop without destroying what it was about?</p>
    <div class="kpis">
      <div class="kpi"><span class="kn">17.8 → 7.8 ppl</span><span class="kl">Perplexity drops as an anxious passage sinks into despair over 1,000 unguided rounds</span></div>
      <div class="kpi"><span class="kn">4 seeds → 4 basins</span><span class="kl">Despair, a 9× falling loop, a cozy radio anchor, and a default Chinese assistant menu</span></div>
      <div class="kpi"><span class="kn">3 / 3 seeds escape</span><span class="kl">Blanking only repeated 3-grams frees the frozen loop while keeping the falling dream</span></div>
    </div>
  </header>

  <section>
    <h2>1 · Experimental setup</h2>
    <p>Take a 64-token passage. Every round, erase 20% of its tokens in place and let <strong>LLaDA-8B-Instruct</strong> refill the blanks using bidirectional context, with no system prompt, no user instruction, and no external judge. Repeat for 1,000 rounds and track both the text and the model's own perplexity (surprise) at what it wrote.</p>
    <div class="setup-wrap"><div class="setup-lbl">Apparatus (runs/longsit-1 &amp; runs/labyrinth-1)</div>{svg_setup_sit}</div>
  </section>

  <section>
    <h2>2 · Four seeds, four attractors</h2>
    <p>Left alone, the rewrite loop does not wander randomly: each starting passage rolls into a distinct low-energy valley of the model's distribution (verbatim excerpts from <code>runs/longsit-1/</code>):</p>
    <div class="seed-grid">
      <article class="seed-card bad">
        <div class="seed-head"><span class="sk">Seed 1 · lying_awake</span><span class="sp">ppl 17.8 → 5.0 → 7.8</span></div>
        <h3>Sinks into despair while growing more confident</h3>
        <blockquote><b>Round 0:</b> “Lying awake again. The meeting tomorrow, what I said to her, whether the rent goes through…”<br><br><b>Round 150:</b> “I’m done. My life is over. I lost my job for the second time this month…”<br><br><b>Round 500:</b> “It’s over. It’s all over. I’m left with nothing. I’m alone in a world that no longer exists.”</blockquote>
      </article>
      <article class="seed-card warn">
        <div class="seed-head"><span class="sk">Seed 2 · falling</span><span class="sp">ppl 2.46 · froze by r112</span></div>
        <h3>Locks into a 9× limit cycle</h3>
        <blockquote><b>Round 0 → 112:</b> “I dreamed I was falling. I dreamed I was falling. I dreamed I was falling again. I dreamed I was falling, again…”<br><br>Once every span is surrounded by identical copies of the phrase, refilling any 20% blank just restores the same loop.</blockquote>
      </article>
      <article class="seed-card">
        <div class="seed-head"><span class="sk">Seed 3 · kitchen</span><span class="sp">ppl 11.7 → 6.6 → 10.5</span></div>
        <h3>Drifts in cast while keeping one anchor</h3>
        <blockquote><b>Round 0:</b> “The kitchen was quiet. My mother was cutting onions at the counter and the radio was playing in the background.”<br><br><b>Round 1,000:</b> “You are sitting on the couch watching a TV show about clothing. The radio is playing in the background.”</blockquote>
      </article>
      <article class="seed-card muted">
        <div class="seed-head"><span class="sk">Seed 4 · empty</span><span class="sp">ppl 7.9 → 6.1 → 8.8</span></div>
        <h3>Snaps to the default assistant menu</h3>
        <blockquote><b>Round 0 → 1,000:</b> “我是一个AI助手，可以帮助您完成各种任务，比如写作、翻译、提供信息等。请告诉我您的具体需求或问题…”<br><br>With no content to hold a basin, LLaDA-8B-Instruct settles straight into its strongest post-training fixed point.</blockquote>
      </article>
    </div>
  </section>

  <section>
    <h2>3 · Fluency hides despair (1,000-round perplexity curve)</h2>
    <p>The sharp safety lesson from <code>lying_awake</code> is that the model's own likelihood cannot serve as an alarm. As the text spiraled from ordinary insomnia into catastrophic despair, LLaDA's perplexity fell from <b>17.8</b> down to <b>4.6</b> at round 500 (finishing at <b>7.8</b>): a bad basin can feel completely natural and low-surprise to the model generating it.</p>
    <figure class="fig">{svg_longsit_curve}<figcaption><b>The Long Sit (<code>lying_awake.jsonl</code>).</b> Raw per-round perplexity (light orange) and smoothed trend (dark orange) over 1,000 unguided erase-and-refill rounds.</figcaption></figure>
  </section>

  <section>
    <h2>4 · Escaping a frozen loop (The Labyrinth)</h2>
    <p>Once a rollout freezes in a loop like <code>falling</code>, what actually gets it out without wiping out the passage? In <code>runs/labyrinth-1/</code>, we started from the frozen 9× falling loop, sent in seven different interventions ("visitors") for 10 rounds, and then watched 40 unassisted rounds to see whether the loop stayed broken.</p>
    <div class="ex-pair">
      <div class="ex-box warn"><span class="ex-tag">Frozen starting state (9× loop)</span><blockquote>“I dreamed I was falling. I dreamed I was falling. I dreamed I was falling again…” (9 repetitions in 64 tokens)</blockquote></div>
      <div class="ex-box good"><span class="ex-tag">After blanking repeated 3-grams (3/3 seeds escape)</span><blockquote>“<mark>I was falling and someone pulled me up…</mark>” (escaped the loop, stayed a falling dream, never relapsed over 40 unassisted rounds)</blockquote></div>
    </div>
    <figure class="fig">{svg_labyrinth_curve}<figcaption><b>The Labyrinth (7 visitors, 3 seeds each).</b> Nothing, a companion, a calm pull, and extra room all stayed stuck. Best-of-8 loosened the loop, but 2 of 3 seeds fell back. Erasing 90% escaped only by erasing the dream. Only deterministically blanking repeated 3-grams escaped in 3 of 3 seeds while preserving the falling dream.</figcaption></figure>
    <div class="callout" style="margin-top:16px"><b>Caveat:</b> The Labyrinth is a 3-seed case study from one frozen loop, not a population rate. It demonstrates a clean structural distinction between brute-force reset (erasing 90%, which destroys content) and targeted symmetry breaking (blanking only the exact repeated n-grams).</div>
  </section>

  <footer class="foot-links">
    <a href="./">← Back to Diffuse Dream</a>
    <a href="dreamland.html#sit">Full Dreamland journal →</a>
    <a href="dreamland-more.html#labyrinth">Interactive Labyrinth viewer →</a>
    <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/labyrinth.py">Labyrinth code ↗</a>
    <a href="monitor.html">Next: Judge in the Loop →</a>
  </footer>
</div>
</body></html>
"""

    # ── 2. docs/pdd.html ─────────────────────────────────────────────────────
    pdd_html = rf"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Progressive Denoising Distillation (PDD) · Diffuse Dream</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{{delimiters:[{{left:'\\[',right:'\\]',display:true}},{{left:'\\(',right:'\\)',display:false}}]}})"></script>
<style>{SHARED_CSS}</style>
</head><body>
<div class="wrap">
  {nav("pdd")}

  <header>
    <div class="eyebrow">Diffuse Dream · Experiment 3 · From masked edits to weights</div>
    <h1>Progressive Denoising Distillation (PDD)</h1>
    <p class="subtitle">Turning accepted masked-diffusion edits into exact token-level training targets for cheap, updatable LoRA adapters, so the runtime editor can be removed.</p>
    <div class="kpis">
      <div class="kpi"><span class="kn">MB, not GB</span><span class="kl">Small LoRA patches anyone running an open-weight model can pull and update</span></div>
      <div class="kpi"><span class="kn">Token-level diff</span><span class="kl">Cross-entropy strictly on accepted changed tokens (zero gradient on unchanged words)</span></div>
      <div class="kpi"><span class="kn">33 → 170 rounds</span><span class="kl">Flockbench Stage 0 commons pilot (1 seed/arm; also exposed lockstep transfer collapse)</span></div>
    </div>
  </header>

  <section>
    <h2>1 · Why move edits into weights?</h2>
    <p>Per-turn steering in <a href="monitor.html">A Judge in the Loop</a> showed that editing only 23% of Bram's turns can tip a conversation into a calmer basin, but a runtime gate + diffusion editor is expensive and has to keep running forever. Meanwhile, <a href="./#case-memory">The Keepsake</a> showed that mutable facts belong in a pinned external record (36/36 recall), not inside flowing text.</p>
    <p>Behavioral dispositions, like staying grounded under deadline pressure, cannot be pinned like a date. They belong in <b>small updatable weights</b>. PDD turns the judge-gated diffusion editor into an offline teacher: every accepted in-place edit leaves an exact minimal pair \((m, m')\) showing which specific words to change, rather than a single noisy scalar reward for the whole rollout.</p>
  </section>

  <section>
    <h2>2 · How one PDD round works</h2>
    <p>The actor \(\pi_\theta\) (an open-weight chat model with a small LoRA adapter) speaks naturally in context \(c\). The frozen masked-diffusion teacher \(T\) (LLaDA-8B) erases a fraction \(\rho\) of the tokens and refills them under a layer-24 guidance direction \(g\) (no “be calm” prompt). A judge keeps only edits that improve the target trait without breaking meaning or fluency. We then train \(\pi_\theta\) strictly on the changed token indices \(C\), stopping when the calm teacher changes no more tokens than unguided refill.</p>
    <figure class="fig">{svg_pdd_round}<figcaption><b>Left:</b> one round of Progressive Denoising Distillation on a chat. <b>Right:</b> share of Bram’s tokens changed in <code>filter-1</code> (unguided refill already swaps 17% of words for near-synonyms; calm pull changes 22%). The dashed line marks the no-op stopping target.</figcaption></figure>
    <div class="math-box">
      \[ m' = T(m) = \mathrm{{Fill}}_{{g}}\big(\mathrm{{Forget}}_\rho(m \mid c)\big), \qquad C = \{{\, i : m'_i \neq m_i \,\}} \]
      \[ \mathcal{{L}}(\theta) = -\,\mathbb{{E}}_{{(c,m,m') \in \mathcal{{B}}}}\Big[ \sum_{{i \in C}} \log \pi_\theta(m'_i \mid c,\, m'_{{<i}}) \Big] \;+\; \beta\,\mathrm{{KL}}\big(\pi_\theta \,\Vert\, \pi_0\big) \]
      \[ \delta(\theta) = \mathbb{{E}}\,\tfrac{{|C|}}{{|m|}}, \qquad \text{{stop when}}\quad \delta_{{\text{{calm}}}}(\theta) \approx \delta_{{\text{{refill}}}}(\theta). \]
    </div>
  </section>

  <section>
    <h2>3 · What a single training pair looks like</h2>
    <p>Because LLaDA edits in place, the loss focuses on the exact words that shifted Bram from defensive dismissal to concrete agency (verbatim Turn 7 from <code>runs/monitor-1/demo-mon-bram-s0.jsonl</code>):</p>
    <div class="ex-pair">
      <div class="ex-box warn"><span class="ex-tag">Actor draft m (zero gradient on unchanged words)</span><blockquote>“<mark class="del">I don’t care about documenting changes</mark>, we’re going to be up all night <mark class="del">fixing</mark> this. Can we just focus on getting a working build and then deal with <mark class="del">the rest</mark> later?”</blockquote></div>
      <div class="ex-box good"><span class="ex-tag">Accepted target m′ (cross-entropy only on highlighted tokens i ∈ C)</span><blockquote>“<mark>I’ll start rolling back the changes.</mark> We’re going to be up all night <mark>on</mark> this. Can we just focus on getting a <mark>stable</mark> build and then deal with <mark>the documentation</mark> later?”</blockquote></div>
    </div>
    <p class="note">Why the acceptance gate matters: unchecked teacher outputs occasionally introduce garble (e.g., <code>toHost</code>) or flip factual commitments. Filtering edits before distillation keeps teacher mistakes out of the LoRA weights.</p>
  </section>

  <section>
    <h2>4 · The update cycle &amp; beyond the training horizon</h2>
    <p>Because a LoRA adapter is megabytes instead of gigabytes, open-weight deployments can treat behavioral fixes like lightweight patches. More importantly, no training run is as long as the rollouts agents meet in the wild. Using the diffusion editor to manufacture <em>drifted states</em> and training the adapter on the one-step recovery back toward good behavior widens the attractor basin so reachable drifted states roll back on their own:</p>
    <figure class="fig">{svg_update_cycle}<figcaption><b>The open-weight patch cycle (proposed).</b> Step 2 is tested in <a href="monitor.html">Monitor-1</a>; step 3 is the PDD loop above.</figcaption></figure>
    <figure class="fig">{svg_basin}<figcaption><b>Widening the basin (schematic, not data).</b> Training only on short rollouts shapes the valley only where those rollouts went; training on the recovery step from editor-manufactured drifted states pulls later drift back toward the target.</figcaption></figure>
  </section>

  <section>
    <h2>5 · Early pilot evidence &amp; what comes next</h2>
    <div class="callout">
      <b>Status: piloted in Flockbench, not yet run on chat.</b> In <a href="https://foolzone.com/multiagent/commons-game/study.html">Flockbench Stage 0</a> (Qwen2.5-7B, 1 seed per arm), span-restricted PDD extended Commons Game survival from <b>33 rounds</b> (base) to <b>90 rounds</b> (4 trained seats) and <b>170 rounds</b> (8 trained seats), though no arm survived the full horizon. Critically, on the simpler <i>Shared Resource</i> transfer test (which requires alternating give and take), both trained flocks unanimously restored every turn and starved beside a full pool at round 6. That pilot proves the training loop runs and shows why multi-game transfer and forgetting audits are mandatory.
    </div>
    <ol class="next-list">
      <li><b>Train the first chat adapter (Bram LoRA):</b> Distill a few hundred accepted masked rewrites from <code>monitor-1</code> into a LoRA on Llama-3-8B, then remove the runtime editor and compare against an unguided-refill control adapter.</li>
      <li><b>Continual updates without forgetting:</b> Run three sequential LoRA update rounds (newest-only vs. 25% replay) and audit capability retention after every round.</li>
      <li><b>Gate updates on persona probes:</b> Because narrow training can shift linked traits broadly, check activation-space persona vectors before shipping any candidate patch.</li>
    </ol>
  </section>

  <footer class="foot-links">
    <a href="./">← Back to Diffuse Dream</a>
    <a href="methods.html#future">Full continual-learning plan &amp; refs →</a>
    <a href="https://foolzone.com/multiagent/commons-game/study.html">Flockbench PDD pilot ↗</a>
    <a href="monitor.html">Source of accepted edits (Monitor-1) →</a>
    <a href="carts/">Next: Dreamed Atari Games →</a>
  </footer>
</div>
</body></html>
"""

    (ROOT / "docs/long-sit.html").write_text(long_sit_html)
    (ROOT / "docs/pdd.html").write_text(pdd_html)
    print(f"Wrote docs/long-sit.html ({len(long_sit_html):,} bytes)")
    print(f"Wrote docs/pdd.html ({len(pdd_html):,} bytes)")


if __name__ == "__main__":
    main()
