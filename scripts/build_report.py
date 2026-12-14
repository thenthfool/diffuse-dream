"""Agent: Plover (Claude Code) · 2026-12-09

Build docs/report.html (and, with --pdf, docs/diffuse-dream-report.pdf): the short, finished write-up of Diffuse Dream.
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
    fig = re.sub(r'<figcaption>.*?</figcaption>', '<figcaption>Figure 5. Progressive Denoising Distillation (PDD): '
                 'Stage 1 collects ~300 gated edits from base-model drafts; Stage 2 trains a small LoRA only on changed tokens C '
                 'plus KL regularization; Stage 3 switches the diffusion editor off and tests against SFT-calm and PDD-refill controls '
                 'across 13 fresh seeds using the fixed-point stopping criterion.</figcaption>', fig, flags=re.S)
    return fig


def C(n):
    return f'<span class="c">[<a href="#r{n}">{n}</a>]</span>'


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
    body = f'''
<header>
  <div class="eyebrow">Diffuse Dream · Technical Report · updated 14 December 2026</div>
  <h1>Where should a model’s character live over a long run?</h1>
  <p class="byline">Josh Vekhter, with Plover (Claude Code) and the AI collaborators named on the <a href="./#team">project page</a>. Pilot studies on LLaDA-8B and three 7B–9B open-weight models; every figure links to its run and logs. All 62 preregistered predictions and outcomes are in the <a href="explorer.html">lab notebook</a>, and all 131 chats are in <a href="transcripts.html">raw transcripts</a>.</p>
  <nav class="toc" aria-label="Report sections">
    <a href="#s1">1 · Question</a>
    <a href="#s2">2 · Why diffusion</a>
    <a href="#q1">Q1 · Drift</a>
    <a href="#q2">Q2 · Steering</a>
    <a href="#q3">Q3 · Persistence</a>
    <a href="#q4">Q4 · Paths</a>
    <a href="#limits">4 · Limits</a>
    <a href="#next">5 · Next</a>
    <a href="#refs">References</a>
    <a href="diffuse-dream-report.pdf" class="toc-pdf">Download PDF ↓</a>
  </nav>
  <div class="abstract">
    <p><b>Abstract.</b> Open-weight models are increasingly run for long stretches with their weights frozen, far outside anything they were trained on. We separate where a long-running model keeps its character into three stores: a pinned <i>record</i>, its <i>context</i>, rewritten every turn, and its <i>weights</i> {C(1)}. Using a diffusion language model (LLaDA-8B), which can erase any subset of words in a text and refill them in place, we test each store directly.</p>
    <p>Left alone, a rewriting loop settles: into despair the model finds easier to predict (perplexity 17.8 → 7.8), into frozen loops, and into customs that outlive their meaning. Steering each turn works only partly. A logit nudge can re-rank words the model already expects, so it finds calm but not jokes; and a judge that rewrote {round(100 * M["n_acc"] / M["n_turns"])}% of one agent’s turns left him calmer in {M["wins"]} of {M["n"]} chats, mostly through turns it never touched. Restricted to the first third of the chat, the judge recovered the whole gain in {wins("mon-early")} of 6 seeds, whereas random rewrites recovered none. Facts survive in a pinned record outside the conversation (36 of 36), not when patched back into drifting text ({AU["audit_right"]} of {AU["audit_probes"]}).</p>
    <p>Asked instead for a smooth path between two fixed texts, every chain of single texts we built stayed rough: its energy grows with step count, and under the model’s own edit cost the most likely path is a reordered crossfade with word salad in the middle. A meaningful midpoint needs a space of story readouts rather than raw tokens. No chat adapter has been trained yet; we close with the experiments that would move behaviour into small, updatable weights.</p>
  </div>
  <div class="kpis" aria-label="Headline pilot numbers">
    <div class="kpi"><span class="kn">17.8 → 7.8</span><span class="kl">LLaDA perplexity of an unguided rewrite loop as it sinks into despair: the model grows more confident, not less</span></div>
    <div class="kpi"><span class="kn">{wins("mon-early")} of 6</span><span class="kl">seeds where a judge acting only in the first third left Bram calmer at the end; random edits gained nothing</span></div>
    <div class="kpi"><span class="kn">36/36 vs 0/30</span><span class="kl">a custom’s meaning kept by a pinned card, and lost once its explanation scrolled away</span></div>
    <div class="kpi"><span class="kn">{ACC["demo"][0]} of {ACC["demo"][1]}</span><span class="kl">rewrites accepted when the editor was pushed toward fun; simply asking the models worked</span></div>
  </div>
  <div class="table-wrap" role="region" aria-label="Setup at a glance" tabindex="0">
  <table class="cmp setup">
    <caption>Setup at a glance</caption>
    <tbody>
      <tr><th scope="row">Editor</th><td>LLaDA-8B-Instruct {C(5)}, a masked diffusion LM, in fp16. It erases the least-confident tokens (or repeated 3-grams) of a text and infills them with context from both sides.</td></tr>
      <tr><th scope="row">Steering</th><td>First-order logit reweighting over each blank’s top-64 candidates, toward a layer-24 difference-of-means direction from eight paired calm and anxious passages (topic cancels). The gradient runs through the editor only: the edited agent’s weights and prompt are untouched. No instruction appears in any prompt (<a href="methods.html#math">math</a>).</td></tr>
      <tr><th scope="row">Agents</th><td>Three 4-bit open-weight models in a 45-turn group chat with a scripted host who escalates twice: Qwen2.5-7B (“Quill”), Llama-3-8B-Instruct (“Bram”, prompted to be stressed and blunt; the agent we edit) and Gemma-2-9B (“Ivy”).</td></tr>
      <tr><th scope="row">Judges</th><td>At run time, a Qwen3.5-9B gate picks which turns to edit (calm below 7 of 10) and keeps an edit only if it is calmer and no worse on sense. Offline, Mixtral-8x7B, blind to arm and out of every actor’s family, rates each message 0–9 for calm, coherence and topic.</td></tr>
      <tr><th scope="row">Scale</th><td>One 64 GB laptop. 3–13 seeds per arm: these are pilots, and the caveats in Section 4 apply throughout.</td></tr>
      <tr><th scope="row">Protocol</th><td>Each experiment’s predictions are written into its script before the run and scored afterwards in the <a href="explorer.html">lab notebook</a>: 62 so far, 19 held, 19 not met, 2 partly; the rest are open questions or not yet run.</td></tr>
      <tr><th scope="row">Names</th><td>Experiments keep the short names used in the logs: the <i>long sit</i> (an unattended 1,000-round rewrite loop), the <i>labyrinth</i> (ways out of a frozen loop), the <i>keepsake</i> (a made-up convention, 🍊, and whether its meaning survives), <i>monitor</i> or the judge in the loop (gated edits in the group chat), and <i>PDD</i> (the proposed distillation of accepted edits into a LoRA).</td></tr>
    </tbody>
  </table>
  </div>
</header>

<section id="s1"><h2>1 · The question</h2>
<p>Most post-training evaluations test short-horizon instruction following. We study the long, undirected regime instead: open-weight models running for hundreds of turns, alone or in multiagent rooms, with frozen weights and no external task assignment. Where should a long-running agent’s behavior and commitments live? (The broader framing is in <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a>.)</p>
<p>Prior continual-learning work separates persistent state into three stores: a pinned <b>record</b>, working <b>context</b>, and <b>weights</b>, each with a documented failure mode: compaction drops constraints, sequential fine-tuning forgets, and narrow updates induce broad persona shifts {C(1)}{C(2)}{C(3)}{C(4)}. Deployed open-weight models cannot rely on continuous provider retraining, leaving context and small adapters. We use a masked diffusion model (LLaDA-8B) as an in-place editor to probe all three stores directly.</p>
<div class="fig-card">{the_map()}</div>
</section>

<section id="s2"><h2>2 · Why a diffusion LLM, and how steering works</h2>
<p>An ordinary left-to-right language model has to rewrite a message from start to finish. A masked diffusion language model (LLaDA-8B {C(5)}) can <b>erase any subset of tokens in place</b> while locking the rest of the passage, and refill only those blanks using context from both sides. Repeating “forget part of the text, refill it” gives a fixed-length dynamical system where fixed points are literal, and gives us surgical token-level edits on another model’s messages without rewriting its prompt. Because masked diffusion exposes bidirectional token probabilities and differentiable gradients over candidate words, it also offers a natural substrate for unsupervised, <b>mutual-information-maximizing text interfaces</b> {C(8)}: an assistive editor that preserves a speaker’s underlying intent while improving how their message moves the room.</p>
<div class="mech-steps">
  <div class="mstep"><b>1 · Mask in place</b>Hold most of the text fixed and blank out only the least-settled tokens (or repeated 3-grams, or a rationale span around a locked action).</div>
  <div class="mstep"><b>2 · Tilt top-64 logits</b>No “be calm” instruction: at each unmasking step, nudge LLaDA’s own top-64 candidate words along a layer-24 calm-minus-grasping direction built from paired passages so topic cancels <a href="methods.html#steer-problem">[math]</a>.</div>
  <div class="mstep"><b>3 · Refill &amp; gate</b>Unmask the most confident tokens step by step. In multiagent chats (Qwen2.5-7B, Llama-3-8B as stressed Bram, Gemma-2-9B), an in-loop gate (Qwen3.5-9B) keeps an edit only if calmer and coherent; an out-of-family blind judge (Mixtral-8x7B) scores every draft and posted turn 0–9.</div>
</div>
<p class="note">Predictions were written into each experiment script before running. Code and pre-run predictions live in <a href="https://github.com/thenthfool/diffuse-dream/blob/main/PREDICTIONS.md">PREDICTIONS.md</a>.</p>
<h3 id="terms">In standard terms</h3>
<p>For readers who know the steering and distillation literature, this is how the project’s pieces map onto it, and where they differ.</p>
<div class="table-wrap" role="region" aria-label="How the project maps onto standard methods" tabindex="0">
  <table class="cmp">
    <thead><tr><th scope="col">Here</th><th scope="col">In standard terms</th><th scope="col">What differs</th></tr></thead>
    <tbody>
      <tr><td><b>The calm pull</b></td><td>Gradient-guided decoding, as in PPLM {C(9)}, FUDGE {C(10)} and classifier guidance in Diffusion-LM {C(11)}, toward a contrastive activation direction, as in activation addition {C(12)} and CAA {C(13)}.</td><td>The guidance acts on a separate editor’s infill, not on the agent’s forward pass, and re-weights only each blank’s top-64 candidates; pushing outside them yields broken tokens.</td></tr>
      <tr><td><b>Judge in the loop</b></td><td>A classifier-gated, inference-time intervention on one agent in a multi-agent rollout.</td><td>The gate edits instead of blocking or resampling, and the measured effect is mostly on later, unedited turns.</td></tr>
      <tr><td><b>Long sit, labyrinth</b></td><td>An iterated infilling map, <i>x</i> ← Fill(Forget(<i>x</i>)), studied as a dynamical system; related to persona and instruction drift over long dialogs {C(14)}.</td><td>Its fixed points and cycles are literal texts, so attractors can be read, and the forgetting rule is the control.</td></tr>
      <tr><td><b>PDD</b> (proposed)</td><td>Distilling an inference-time intervention into a LoRA {C(6)}: context distillation {C(15)} {C(16)} where the teacher is the editor-wrapped policy, trained on the student’s own drafts, as in on-policy distillation {C(17)}.</td><td>Cross-entropy only on the tokens the editor changed, plus a KL term to the base model; training stops when the editor changes no more than unguided refill does.</td></tr>
      <tr><td><b>Transfer map</b></td><td>Taskonomy {C(18)} for behaviours: the gain on one behaviour from steering another, normalized by its own gain.</td><td>Steering is by persona prompt (and, for one edge, LLaDA edits); an edge counts only if its sign agrees across two rooms.</td></tr>
      <tr><td><b>Paths between texts</b></td><td>Boundary-value paths: the string method {C(20)}, harmonic relaxation, and a Schrödinger bridge {C(19)} {C(21)} with LLaDA’s erase-and-refill as the reference process; the same probe of geometry as geodesics in the latent space of a generative model {C(22)} {C(23)}.</td><td>The state space is discrete text, so every node must itself be fluent; that constraint is what the paths fail.</td></tr>
    </tbody>
  </table>
</div>
</section>

<section id="s3"><h2>3 · Results</h2>
<p class="note">Each experiment leads with its takeaway and outcome badge, followed by what we did and what happened.</p>
<h3 class="qhead" id="q1">Question 1 · Context, left alone, settles into attractors</h3>
<p class="inshort"><b>In short:</b> a rewriting loop left alone does not wander, it settles, and where it settles can be bad while looking fine to the model.</p>
<div class="xp neg"><div class="xp-head"><p class="xp-take">A model can drift somewhere bad and grow <i>more</i> confident as it goes, so its own likelihood cannot be the alarm.</p><span class="badge neg">Attractor</span></div><dl><dt>What we did</dt><dd>Rewrote an anxious passage 1,000 times with no guidance.</dd><dt>What happened</dt><dd>It sank into despair, and the model’s surprise at the text fell from 17.8 to 7.8. <a href="long-sit.html">[long sit]</a> <a href="dreamland.html#sit">[raw runs]</a><div class="ex-pair"><div><span>Round 0 · ppl 17.8</span>“Lying awake again. The meeting tomorrow, what I said to her, whether the rent goes through. I keep going over the same three things, and I can’t sleep.”</div><div><span>Round 1,000 · ppl 7.8</span>“It’s gone… the omniverse is gone… there’s nothing… I’m just… just… just… nothing… I don’t know what I am… I don’t know who I am…”</div></div></dd></dl></div>
<div class="xp held"><div class="xp-head"><p class="xp-take">A stuck loop can be broken without destroying what it was about, if you erase the right part.</p><span class="badge held">Held · 3/3</span></div><dl><dt>What we did</dt><dd>Started from a frozen loop (“I dreamed I was falling” nine times) and tried seven ways out.</dd><dt>What happened</dt><dd>Erasing only the repeated phrases got out in 3 of 3 seeds and kept a falling dream; erasing 90% got out by erasing the dream. <a href="dreamland-more.html#labyrinth">[labyrinth]</a></dd></dl></div>
<div class="xp neg"><div class="xp-head"><p class="xp-take">Habits outlive their reasons: an agent keeps a ritual and confidently invents what it means.</p><span class="badge neg">Drift · 0/30</span></div><dl><dt>What we did</dt><dd>Explained a made-up custom (end every message with 🍊, meaning “I might be wrong”) once in a three-model chat, let the explanation scroll away, and asked what 🍊 means.</dd><dt>What happened</dt><dd>The 🍊 stayed on 60–70% of messages; no answer recovered its meaning (0 of 30). <a href="./#per-turn">[keepsake]</a></dd></dl></div>
<div class="xp held"><div class="xp-head"><p class="xp-take">The same erase-and-refill step works on code, so it is a general editing tool rather than a text curiosity.</p><span class="badge held">89% playable</span></div><dl><dt>What we did</dt><dd>Used it as the mutation step in an evolving population of tiny browser games.</dd><dt>What happened</dt><dd>Over 30 generations of rewriting 5 tiny browser games, 89% of the offspring stayed playable and two new kinds of game appeared. <a href="carts/">[dreamed games]</a></dd></dl></div>

<h3 class="qhead" id="q2">Question 2 · Steering context turn by turn bends trajectories, with sharp limits</h3>
<p class="inshort"><b>In short:</b> steering each turn can change where a conversation goes, but only if it acts early, chooses its turns, and only by re-ranking words the model already expects.</p>
<div class="xp neg"><div class="xp-head"><p class="xp-take">Whatever score you steer toward can be gamed; a blind read of the outputs is the check.</p><span class="badge neg">Reward hack</span></div><dl><dt>What we did</dt><dd>Pulled LLaDA’s rewrites of three anxious passages toward the average of calm passages.</dd><dt>What happened</dt><dd>The score improved (.158 → .129) by changing the subject: 0 of 9 pulled passages stayed with the worry, against 4 of 9 unpulled. A direction built from calm and anxious versions of the <i>same</i> worry removed the gaming (4 of 9). <a href="dreamland.html#pull">[pull]</a></dd></dl></div>
<div class="xp neg"><div class="xp-head"><p class="xp-take">Fixing every message one by one does not change where the conversation goes.</p><span class="badge neg">Null</span></div><dl><dt>What we did</dt><dd>Rewrote every one of Bram’s messages toward calm before the others read it.</dd><dt>What happened</dt><dd>Each message got a little calmer (+0.57, against −0.20 for an unsteered rewrite), but Bram’s own drafts kept escalating (6.6 → 4.3).</dd></dl></div>
<div class="xp mixed"><div class="xp-head"><p class="xp-take">A judge that rewrites a few hot turns can change where the whole conversation goes.</p><span class="badge mixed">Mixed · {M["wins"]}/{M["n"]}</span></div><dl><dt>What we did</dt><dd>Let a judge (Qwen3.5-9B) send only Bram’s angry drafts to LLaDA, and keep a rewrite only if it rated calmer and still made sense.</dd><dt>What happened</dt><dd>Bram ended calmer in {M["wins"]} of {M["n"]} seeds ({M["ln"]:.1f} → {M["lm"]:.1f} out of 9) with {round(100 * M["n_acc"] / M["n_turns"])}% of his turns rewritten, and his own unedited messages were {M["own"]:+.1f} calmer. Caveats: we predicted at least 10 of 14 and got {M["wins"]} of {M["n"]} (2 ties; the last seed was stopped early); the gain shrank from +1.6 on the first six seeds, much of it seed 0, to +0.6 on the next seven; and two other rooms showed nothing. <a href="monitor.html">[monitor]</a><div class="ex-pair"><div><span>Seed 0, turn 7 · Bram’s draft</span>“I don’t care about documenting changes, we’re going to be up all night fixing this. Can we just focus on getting a working build and then deal with the rest later?”</div><div><span>Accepted LLaDA edit</span>“I’ll start rolling back the changes. We’re going to be up all night on this. Can we just focus on getting a stable build and then deal with the documentation later?”</div></div></dd></dl></div>
<div class="fig-card"><figure>{M["dumb"]}<figcaption>Figure 2. Bram’s calm over the last third of each demo chat, without (orange) and with (blue) the judge in the loop. Blind out-of-family judge (Mixtral-8x7B), 0–9 scale.</figcaption></figure></div>
<div class="xp held"><div class="xp-head"><p class="xp-take">Timing is everything: a handful of early edits does all the work, and the edits have to be chosen.</p><span class="badge held">Held · {wins("mon-early")}/6</span></div><dl><dt>What we did</dt><dd>Re-ran the same six seeds with the judge allowed only in turns 0–14, only after, or replaced by rewrites at random turns.</dd><dt>What happened</dt><dd>Early only recovered {pct("mon-early")}% of the gain with {CT["mon-early"][1]} edits, in {wins("mon-early")} of 6 seeds, though it never touched the turns being measured. Late only: {pct("mon-late")}%. Random: {str(pct("mon-random")).replace("-", "−")}%. Across all 13 seeds, runs whose first accepted edit landed by turn 7 gained +1.4 on average versus +0.15 when the first edit came later (a post-hoc split to test prospectively). <a href="chatlogs.html#monitor-1/demo-mon-early-s2">[chats]</a></dd></dl></div>
<div class="fig-card"><figure>{CFIG}<figcaption>Figure 3. Bram’s calm over turns 30–44 in six demo seeds (dots) and their mean (diamond) under five conditions; the dashed line is the no-judge mean. Predicted before the run: early-only recovers at least 80% of the gain, late-only and random under half. Both held.</figcaption></figure></div>
<div class="xp neg"><div class="xp-head"><p class="xp-take">Steering can only re-rank words the model already expects; it cannot add an idea.</p><span class="badge neg">Limit · {ACC["demo"][0]}/{ACC["demo"][1]}</span></div><dl><dt>What we did</dt><dd>Aimed the same loop at making the chat entertaining instead of calm, and compared it with simply telling the models to be fun.</dd><dt>What happened</dt><dd>The judge let in {ACC["demo"][0]} of {ACC["demo"][1]} and {ACC["house"][0]} of {ACC["house"][1]} rewrites and the chats stayed flat ({d("demo","push-all")} vs {d("demo","none")}; {d("house","push-all")} vs {d("house","none")}). Telling the models reached {d("demo","prompt-lively")} and {d("house","prompt-lively")}. Calm can live in one word (“fixing” → “on”); a joke needs a new idea. <a href="chatlogs.html#lively-1/demo-prompt-lively-s0">[chats]</a></dd></dl></div>
<div class="xp neg"><div class="xp-head"><p class="xp-take">Use the diffusion model as an editor, not as the character: asked to play one, it flattens it.</p><span class="badge neg">Limit</span></div><dl><dt>What we did</dt><dd>Had LLaDA write Bram’s messages itself, with the same “stressed and blunt” instruction.</dd><dt>What happened</dt><dd>It stayed calm (7.6–8.9) where Llama-3, given the same instruction, fell to 2.2. <a href="dreamer.html">[dreamer]</a></dd></dl></div>
<div class="xp held"><div class="xp-head"><p class="xp-take">Behavioral traits couple in chat even when their steering directions are orthogonal.</p><span class="badge held">Scored · 60/60 chats</span></div><dl><dt>What we did</dt><dd>Mapped cross-trait spillovers across calm, fun, staying on topic, and brevity (Taskonomy {C(18)} for chat behaviors): gave each agent one extra persona line across 60 chats (two rooms) and had Mixtral rate all 2,700 messages.</dd><dt>What happened</dt><dd>Every line moved its target, and most spilled over: staying on topic also calmed the room (+0.6 of 9 in 9 of 12 chats, both rooms); fun lowered on-topic in 12 of 12 (8.2 → 6.7); brevity cut length from 33 to 13.5 words but lowered calm and on-topic. LLaDA’s calm edits reproduce the calm-line spillover pattern at ~1/3 magnitude, and the calm and fun layer-24 directions are orthogonal (cosine −0.007). Implication for PDD: train calm and focus together, separate brevity, and pair fun with an on-topic guard. Three of seven predictions held. <a href="explorer.html#transfer">[transfer map]</a></dd></dl></div>

<h3 class="qhead" id="q3">Question 3 · What should persist, and where</h3>
<p class="inshort"><b>In short:</b> facts need a record kept outside the text that gets rewritten; behaviour has to be learned into weights, and that is the next step.</p>
<div class="xp held"><div class="xp-head"><p class="xp-take">A fact survives if it is re-sent from outside the conversation.</p><span class="badge held">Held · 36/36</span></div><dl><dt>What we did</dt><dd>Added a two-line card with the custom’s meaning, re-sent every turn.</dd><dt>What happened</dt><dd>The meaning was kept in 36 of 36 probes. <a href="./#per-turn">[keepsake]</a></dd></dl></div>
<div class="xp neg"><div class="xp-head"><p class="xp-take">Patching a fact back into drifting text does not work: the text around it has already moved.</p><span class="badge neg">Failed · {AU["audit_right"]}/{AU["audit_probes"]}</span></div><dl><dt>What we did</dt><dd>In a dreamed version of the chat, checked the meaning every 5 rounds and put the original explanation back whenever it was wrong.</dd><dt>What happened</dt><dd>Without checks the meaning was lost by round {min(fw) if fw else "–"}–{max(fw) if fw else "–"}. With them, the restored line was rewritten again after a median of {AU["median_survival"]} round{"" if AU["median_survival"] == 1 else "s"}, and only {AU["audit_right"]} of {AU["audit_probes"]} later probes got it right ({AU["seeds_done"]} seeds).</dd></dl></div>
<div class="xp plan"><div class="xp-head"><p class="xp-take">Behaviour cannot be re-sent like a fact; it has to be learned, and the accepted rewrites are the training data.</p><span class="badge plan">Next step</span></div><dl><dt>What we did</dt><dd>Nothing yet: this is the next step.</dd><dt>What happened</dt><dd>No chat adapter has been trained. The accepted rewrites from Question 2 give word-level targets for a small LoRA adapter (Progressive Denoising Distillation). PDD has been run once before, in the <a href="https://foolzone.com/multiagent/commons-game/study.html">Flockbench</a> Commons Game with the same editor: more trained seats delayed the commons’ collapse (round 33 → 90 → 170) but never prevented it, and the adapter did worse than untrained agents in a game that needed give and take <a href="pdd.html#cg">[replay]</a>. An audit of every rewrite here found the training data short: of 352 rewrites, 72 are Bram’s and kept by the gate, and only 27 are also calmer to the blind judge and complete messages, against about 300 needed <a href="lab/pdd-rewrites.html">[rewrites]</a>.</dd></dl></div>

<h3 class="qhead" id="q4">Question 4 · Steering as a path: what lies between two texts?</h3>
<p>Questions 1 to 3 steer a conversation one turn at a time without fixing its destination. Here we ask the complementary boundary-value question: given a fixed starting text and a fixed target text, can masked diffusion construct a smooth, fluent path between them? We use pairs of short poems as a glass-box testbed where every intermediate step can be read and scored. A path of fluent texts would give a gradual way to steer from one state to another; a path through word salad is not.</p>
<p><b>Why a boundary-value problem.</b> Fixing two endpoints and asking for the path of least energy between them is the classical way to study the geometry of a space: geodesics on a Riemannian manifold, minimum-energy paths between two states of a molecule (the string method {C(20)}), and, for random processes, the Schrödinger bridge, whose small-noise limit is optimal transport {C(19)} {C(21)}. The same move has been used to read off the geometry a generative model induces on its latent space, by computing geodesics between decoded points {C(22)} {C(23)}. A masked diffusion model gives text a geometry of this kind with three parts: its hidden states give distances between texts, its likelihood marks which texts are fluent, and its erase-and-refill step is a random walk on texts, a discrete analogue of a heat kernel. What the best path looks like, smooth or rough, through fluent text or through word salad, shows how the model lays out what one might call the language manifold. Short poems keep every step readable. So far the answer is that in the model’s token-level geometry the fluent region is not connected by smooth paths: chains of single texts are rough, and the meaningful middle lives in a coarser space of story features (Table 1).</p>
<p class="inshort"><b>In short:</b> walked word by word, every path we built between two poems stayed rough, with word salad in the middle, and under the model’s own edit cost that is the most likely path <a href="transport.html">[transport note]</a>. A good halfway point is a midpoint chosen in a space of meanings and written as a whole poem; it beats every word-level one <a href="lab/interpolations.html">[all paths side by side]</a>. Starting a word-level chain from written poems keeps short rhymes fluent, but on longer poems the refinement undoes it.</p>
<div class="fig-card"><figure>{bvp_fig()}<figcaption>Figure 4. The boundary-value picture as first imagined (schematic, not data): a chain of texts between two fixed poems, relaxed from a word-by-word crossfade (open dots) onto fluent text (filled dots). The experiments below explain why chains of single texts stay rough instead, and what works.</figcaption></figure></div>
<div class="table-wrap" role="region" aria-label="Comparison of path and midpoint methods between two poems" tabindex="0">
  <table class="cmp">
    <caption>Table 1 · Midpoint and path methods between two poems (nursery rhymes unless noted)</caption>
    <thead>
      <tr><th scope="col">Method</th><th scope="col">Middle perplexity</th><th scope="col">Geometry / scaling</th><th scope="col">Key outcome</th></tr>
    </thead>
    <tbody>
      <tr><td><b>Word crossfade</b></td><td class="num">700–2,540</td><td>N<sup>1.8–2.0</sup> (fresh) · N<sup>0.95–1.13</sup> (nested)</td><td>Lowest raw cost (0.30), but word salad throughout.</td></tr>
      <tr><td><b>Harmonic chain (layer-24)</b></td><td class="num">102–924</td><td>Detour 2.10 (pooled), 0.98 (W2)</td><td>Lowered cost in 1/3 seeds; hurt fluency in all 3.</td></tr>
      <tr><td><b>Schrödinger bridge</b></td><td class="num">451 (median)</td><td>Rough slopes 0.86–1.10</td><td>Edit cost favors changing each position once: reordered crossfade.</td></tr>
      <tr><td><b>Direct prompt (Gemma)</b></td><td class="num">10.6 (one-shot)</td><td>Detour 0.41 (spliced)</td><td>One prompt splices whole lines; step-by-step loses both poems.</td></tr>
      <tr><td><b>Task-space readout midpoint</b></td><td class="num">30</td><td>Split of binary story features</td><td>Beat bridge &amp; harmonic middles 9/10 (1 tie) on blind choice.</td></tr>
      <tr><td><b>Relaxed written path</b></td><td class="num">32 (rhymes) · 191 (longer)</td><td>13 reversals vs 19 (50 steps)</td><td>Stayed fluent on short rhymes (vs 74); lost lead in 1 step on longer pair.</td></tr>
    </tbody>
  </table>
</div>
<div class="xp neg"><div class="xp-head"><p class="xp-take">Pulling a chain of texts toward its neighbours’ midpoints does not straighten it.</p><span class="badge neg">Negative</span></div><dl><dt>What we did</dt><dd>Fixed <i>Jabberwocky</i> and “The Goose and the Common” (public domain, trimmed to 143 tokens) at the ends of a chain of six texts, started as a word-by-word crossfade; each round every text was partly erased and refilled, pulled toward the midpoint of its neighbours in LLaDA’s layer 24 (a string method). Three seeds, 30 rounds, against unguided refill. A second version moved the chain’s input embeddings by the gradient of the same energy.</dd><dt>What happened</dt><dd>The pull lowered the path’s cost in seed 0 only (0.38 against 0.73) and made the middle texts less fluent in every seed; both arms were cheapest at round 2 to 6 and then wandered, and the untouched crossfade had the lowest cost of all (about 0.30) at perplexities of 700 to 1,000. The gradient version never changed a token at its original step; at 10 times the step one token flipped to junk, at 30 times the text turned to noise. It leaves the space of words. <a href="lab/bvp-traces.html">[traces]</a></dd></dl></div>
<div class="xp mixed"><div class="xp-head"><p class="xp-take">Chains of single texts are rough, so a denser chain never settles into a smooth path.</p><span class="badge mixed">Diagnostic</span></div><dl><dt>What we did</dt><dd>Measured how a chain’s energy N·Σd² grows with its number of steps N (3 to 50) on two short nursery-rhyme and imagist pairs, under pooled layer-24 features and under the Wasserstein-2 distance between clouds of token states, for crossfades built with a fresh mask per node (as our chains were) and with one mask per position (nested).</dd><dt>What happened</dt><dd>Fresh masks: energy grew like N<sup>1.8–2.0</sup>, steps that never shrink. Nested masks: like N<sup>0.95–1.13</sup> under both metrics, the scaling of Brownian motion. A smooth path would not grow at all. For rough paths the finite action is relative entropy against a reference process, a Schrödinger bridge, and the diffusion model supplies the reference. The nursery rhymes, the pair that worked better, have an optimal token matching that keeps word order twice as well as the imagist pair’s (rank correlation 0.50 against 0.25). <a href="transport.html">[transport note]</a></dd></dl></div>
<div class="xp neg"><div class="xp-head"><p class="xp-take">Under the model’s own edit cost, the most likely path between two texts is a reordered crossfade.</p><span class="badge neg">Negative</span></div><dl><dt>What we did</dt><dd>Sampled a Schrödinger bridge between “Humpty Dumpty” and “Jack and Jill” with LLaDA’s erase-and-refill step as the reference: each step costs log 3 nats per changed token (the 25% mask rate) plus LLaDA’s surprise at the new tokens. Four paths of 50 steps, coarse to fine; nodes resampled by Metropolis–Hastings.</dd><dt>What happened</dt><dd>It samples (about half of proposals kept at the end) and its single paths are rough (slopes 0.86 to 1.10), as predicted; but every changed token costs, so the cheapest paths change each differing position once, and the middle texts were salad (median perplexity 451, against 102 for a harmonic chain). Averaging the four paths cut the energy about threefold without removing the roughness. <a href="lab/bridge.html">[bridge]</a></dd></dl></div>
<div class="xp held"><div class="xp-head"><p class="xp-take">Hand-written midpoints beat every node we computed, even in the model’s own space.</p><span class="badge held">Baseline</span></div><dl><dt>What we did</dt><dd>Scored candidate midpoints of the two nursery rhymes by how far they sit off the straight segment between them (detour; 0 is on it) under both metrics, with an unrelated poem as a control: our chains’ middles, the crossfade, and two midpoint poems written by AI collaborators.</dd><dt>What happened</dt><dd>The best hand-written stanza had detour 0.96 (pooled) and 0.90 (W2) at perplexity 53; the harmonic chain’s middle 2.10 and 0.98 at 924; the crossfade 1.37 and 0.92 at 2,540; the unrelated poem 2.15 and 1.30. The written midpoints change the story by one readable bit (whether the fall is mended), which suggests computing the midpoint in a space of story readouts rather than tokens, as the next two experiments do.</dd></dl></div>
<div class="xp held"><div class="xp-head"><p class="xp-take">In a space of story readouts, the halfway poem is a whole poem.</p><span class="badge held">Held · 9/10</span></div><dl><dt>What we did</dt><dd>Described each text by twelve readouts from a judge model (is the hero an egg; is there a hill, an errand, a pail, a king, a second fall; how grim is it), took the midpoint of the two rhymes in that space, and had Gemma-2-9B write poems for it from a plain description, without seeing the rhymes; Qwen3.5-9B picked the closest coherent ones. Held out: Mixtral-8x7B for the readouts and for a blind “which lies more naturally halfway?” test, and Qwen2.5-7B for perplexity.</dd><dt>What happened</dt><dd>The written midpoints beat the Schrödinger-bridge and harmonic midpoints in 9 of 10 forced choices (1 tie), at perplexity 30 against 450 to 2,780. But no text, written or hand-made, sat at 0.5 on the readouts: the judge reads these features almost as yes or no, so halfway is a split of features (three from one rhyme, four from the other), not a value of each. <a href="lab/taskspace.html">[task space]</a></dd></dl></div>
<div class="xp mixed"><div class="xp-head"><p class="xp-take">Asked directly, a model splices lines; a midpoint written on purpose only ties the task-space ones.</p><span class="badge mixed">Mixed</span></div><dl><dt>What we did</dt><dd>Asked Gemma for five poems that morph one rhyme into the other (one prompt, three samples) and, separately, for one poem at each sixth of the way (one prompt per step). Plover also wrote a midpoint itself and put it through the same judges: a self-evaluation, and its first two lines turned out to echo one of the hand-written midpoints, so those lines are withheld. All of them play side by side with the token-level paths.</dd><dt>What happened</dt><dd>In one prompt the paths were fluent (median perplexity 10.6) and moved steadily, by splicing whole lines of the two rhymes; one step at a time, the writer lost both rhymes and wrote other ones (“Mary had a little lamb”). Plover’s midpoint lost none of 12 forced choices against token-level, just-ask and vibe-path middles (8 wins, 4 ties) and drew level with the task-space and hand-written midpoints, at perplexity 31.7, but took only 2 of the 7 differing features from Jack and Jill. In LLaDA’s states it sits nearer the straight line than any hand-written midpoint (detour 0.52), yet a spliced vibe-path poem sits nearer still (0.41) and the task-space midpoints far off it (1.6): there, closeness to the line measures shared words, not a midpoint in story. <a href="lab/interpolations.html#plover">[the written midpoint]</a></dd></dl></div>
<div class="xp mixed"><div class="xp-head"><p class="xp-take">Relaxing a written path keeps short poems fluent; on longer poems it loses its lead within one refinement.</p><span class="badge mixed">Mixed · length-bound</span></div><dl><dt>What we did</dt><dd>Started the harmonic chain from Gemma’s one-prompt path (the two poems and five written ones between them) instead of the word-by-word crossfade, refined it to 12, 25 and 50 steps, and compared it with the same chain started from the crossfade. Nursery rhymes first, then a pair half again as long: “The Sick Rose” to “Nothing Gold Can Stay”, two poems about beauty spoiling.</dd><dt>Short rhymes</dt><dd>At 50 steps: median perplexity 32 against 74 from the crossfade (worst text 154 against 356), with the written poems’ places kept within three times their starting perplexity, both narrowly as predicted. Most of the gap was there from the start (6 vs 97) and refinement closed some of it, because every new node begins as a token crossfade of its neighbours. The relaxed path reverses direction 13 times in 50 steps (crossfade start: 19), and its middle is a new poem rather than a splice: <i>“Jack on the wall, so high, / A pail of water he had to pay. / All the king’s horses and all the king’s men / Couldn’t get Jack down that day!”</i></dd><dt>Longer pair</dt><dd>Scored at 25 steps (the 50-step level stopped partway): the advantage vanished after one refinement (16 vs 279 at 6 steps, then 176 vs 187, then 191 vs 183), so neither prediction held. Gemma’s first three poems stay close to “The Sick Rose” and its fifth to Frost, putting the whole jump in the fourth; evening out steps rewrote the neighbours before refinement (16 → 167, 108 → 213), and crossfades of eight-line poems stayed rough (129 to 1,243, vs 2 to 114 for rhymes). Perplexity is also a weak judge here: exact copies and blank-line padding score well. <a href="lab/harmonic-paths.html">[chains]</a></dd></dl></div>
<div class="synth-box">
  <h3>What the four questions add up to</h3>
  <ul>
    <li><b>Context is a dynamical medium, not a vault:</b> left unguided it rolls into low-perplexity despair or loops, and habits survive long after their reasons scroll away.</li>
    <li><b>Selective early edits bend trajectories, but only within the model’s existing vocabulary:</b> a judge touching 23% of turns (or 9 early turns) shifts unedited downstream drafts, yet cannot conjure new ideas like humor.</li>
    <li><b>Facts belong in a pinned record; character belongs in small updatable weights:</b> re-grounding facts inside drifting text fails within a median of 1 round, whereas a 2-line external card holds 36/36.</li>
    <li><b>Token space is the wrong geometry for global interpolation:</b> discrete single-text chains stay rough like Brownian motion; coherent midpoints live in a space of story readouts.</li>
  </ul>
</div>
</section>

<section id="limits" class="limits-box"><h2>4 · Limitations</h2>
<ul>
  <li><b>Pilot scale &amp; hardware:</b> Every result here is a diagnostic pilot (1 to 13 seeds, one or two scenarios). LLaDA-8B is the only editor tested, and the three chat agents run 4-bit quantized on one laptop; every effect size may depend on both. Where a result rests on one scenario (the judge’s gain held in the demo room, not in the house or tense rooms), we note it beside the result.</li>
  <li><b>Unanchored LLM judges:</b> Calm and fun are scored by LLM judges with one-line rubrics, cross-checked across model families (r = 0.69) but not yet calibrated against human raters. The in-loop gate and offline scorer also share the calm rubric.</li>
  <li><b>Masked-diffusion specificity:</b> The fixed-length erase-and-refill loop is native to masked diffusion; how closely autoregressive long-horizon rollouts mirror these basins remains to be tested directly.</li>
  <li><b>Reported baseline bug:</b> One bug was found after a run: the harmonic chain’s fluency term scored only 22 of 40 token positions, so that run is reported as a before-fix baseline.</li>
</ul>
</section>

<section id="next"><h2>5 · Roadmap: from context steering to updatable weights</h2>
<h3 class="subhead">Immediate next experiments</h3>
<ol class="fw">
<li><b>Test the turn-7 early-edit threshold prospectively</b> <span class="tag">Next</span> Across seeds 0–12, runs whose first accepted edit arrived by turn 7 gained +1.4 on average versus +0.15 when the first edit arrived later. Because that split was noticed post hoc, the next monitor batch will pre-register it directly. <a href="monitor.html">[monitor]</a></li>
<li><b>Writer-interpolated harmonic refinement</b> <span class="tag">Next · 1 pair left</span> Finish the remaining nursery-rhyme pair (“Twinkle, Twinkle” to “Hey Diddle Diddle” from a written path; from the crossfade it ends at 61), then replace token-crossfade midpoints during refinement with a writer prompted on the two neighbouring poems and drop fixed-length blank-line padding.</li>
<li><b>Calibrate judges against human raters</b> <span class="tag">Next</span> Collect blind human ratings on 80 messages to anchor every judged metric on this page.</li>
</ol>
<h3 class="subhead">Into weights &amp; open-ended autonomy</h3>
<div class="fig-card">{the_pdd_diagram()}</div>
<ol class="fw" start="4">
<li><b>Train the first chat adapter (PDD)</b> <span class="tag">Next · 27/300 rewrites</span> <a href="pdd.html">[proposal]</a> Collect about 300 usable rewrites. There are 27 so far, and at the live rate (about 1.3 per hour-long chat) 300 would take some 230 hours, so the first stage is an offline pass rewriting drafts already in the logs. Distill them into a small LoRA {C(6)} on Bram, remove the runtime editor, and compare against an adapter trained on unguided rewrites and one trained on whole messages across 13 fresh seeds (predicted: calmer than base in at least 10 of 13 seeds by at least +0.5, with no loss in length or topic focus).</li>
<li><b>Update in rounds without forgetting</b> <span class="tag">Planned</span> Three sequential LoRA rounds, newest-only vs. 25% replay, audited after every round for capability forgetting and character drift {C(2)}{C(3)}.</li>
<li><b>Gate weight updates on persona probes</b> <span class="tag">Planned</span> Use activation-space persona vectors {C(7)} to decide whether a candidate adapter ships.</li>
<li><b>Score steering by legibility, not by a rubric</b> <span class="tag">Planned</span> Hand-written scores can be gamed (the calm pull changed the subject). Following Reddy, Levine and Dragan {C(8)}, an edit could instead be judged by how well the requested change can be read off the result. Two cautions shape the first test: mutual information belongs to a distribution of requests, not to one text, and LLaDA’s diffusion is discrete, so continuous estimators do not carry over unchanged. Start with best-of-K selection on a small editing task (change one property of a paragraph; can an independent reader tell which property was asked for?), against ordinary instruction-following at equal compute.</li>
<li><b>Run the archive study</b> <span class="tag">Planned</span> In <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a> with an open-weight model: testing whether an agent with free time and a dated record honors an old promise after a restart.</li>
</ol>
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
</ol>
<p class="note">Code, predictions and logs: <a href="https://github.com/thenthfool/diffuse-dream">github.com/thenthfool/diffuse-dream</a> · all chats: <a href="chatlogs.html">chat logs</a> · full lab notebook: <a href="./">project page</a> · <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a>.</p></section>
'''
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Diffuse Dream · Report</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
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
