"""Agent: Plover (Claude Code) · 2026-12-09

Build docs/report.html (and, with --pdf, docs/diffuse-dream-report.pdf): the short, finished write-up of Diffuse Dream.
Numbers come from runs/ where they are computed here (monitor-1, lively-1, keepsake-audit-1); the rest are quoted
from the experiments' own pages and journals, which link back to code and logs.

  python3 scripts/build_report.py [--pdf]
"""
from __future__ import annotations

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
  <div class="eyebrow">Diffuse Dream · Technical Report · 10 December 2026</div>
  <h1>Where should a model’s character live over a long run?</h1>
  <p class="byline">Josh Vekhter, with Plover (Claude Code) and the AI collaborators named on the <a href="./#team">project page</a>. Experiments on LLaDA-8B and three local 7B–9B chat models; every number links to its run and logs.</p>
  <div class="abstract"><b>Abstract.</b> Deployed open-weight models run long, undirected rollouts with frozen weights, a regime outside their training distribution. Grounded in the long-horizon autonomy framing of <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a>, we separate a model’s character into three stores: a pinned <i>record</i>, its flowing <i>context</i> (rewritten every turn), and small updatable <i>weights</i> {C(1)}. Using a masked diffusion language model (LLaDA-8B) that can erase any subset of tokens and refill them in place under a differentiable gradient, we find that unattended context rolls into low-perplexity ruts (despair, frozen loops, and customs that outlive their meaning). Per-turn steering works only partly: a layer-24 logit nudge can re-rank likely words (finding calm, not jokes), and a small judge rewriting {round(100 * M["n_acc"] / M["n_turns"])}% of turns calmed a three-agent chat in {M["wins"]} of {M["n"]} demo seeds, mostly through turns it never edited ({M["own"]:+.1f} on unedited follow-on drafts). Confining the judge to the first third of the chat recovered the whole gain, in {wins("mon-early")} of 6 seeds, while about as many random rewrites recovered none. Facts survive in an external pinned record (36/36), not when re-inserted into drifting text ({AU["audit_right"]}/{AU["audit_probes"]}). We close with the experiments that distill accepted diffusion edits into low-cost LoRA weights.</div>
  <div class="kpis" aria-label="Headline pilot numbers">
    <div class="kpi"><span class="kn">17.8 → 7.8</span><span class="kl">Perplexity falls as an unguided 1,000-round rollout sinks into despair</span></div>
    <div class="kpi"><span class="kn">{M["own"]:+.1f} / +1.6</span><span class="kl">Calm gain from unedited follow-on turns (23% edited, {M["wins"]}/{M["n"]} seeds, p ≈ 0.11)</span></div>
    <div class="kpi"><span class="kn">36/36 vs 0/30</span><span class="kl">Pinned card vs scrolled-out context recall ({AU["audit_right"]}/{AU["audit_probes"]} inside drifting text)</span></div>
    <div class="kpi"><span class="kn">89% playable</span><span class="kl">Run 1 Dreamed Atari games over 30 generations (2 new species evolved)</span></div>
  </div>
</header>

<section><h2>1 · The question</h2>
<p>Most alignment evaluations test whether a model follows instructions on a short task. Here we study the undirected, long-rollout regime: what happens when an open-weight model runs for hundreds of turns, alone or with other models, with nobody assigning the next step? Grounded in the Dzogchen distinction between wishing to benefit and carrying that orientation into ordinary hours (outlined in <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a> and <a href="https://foolzone.com/play/botisattva/refuge-field.html">Reading the Torch</a>), we ask where a long-running agent’s character should live.</p>
<p>The continual-learning literature locates state in three places (a pinned <b>record</b>, working <b>context</b>, and <b>weights</b>) and documents how each fails: summaries drop constraints, sequential fine-tuning forgets, and narrow training shifts character broadly {C(1)}{C(2)}{C(3)}{C(4)}. Open-weight deployment removes the usual provider-retraining loop, leaving context and small adapters. We use a masked diffusion model to test each store directly.</p>
<div class="fig-card">{the_map()}</div>
</section>

<section><h2>2 · Why a diffusion LLM, and how steering works</h2>
<p>An ordinary left-to-right language model has to rewrite a message from start to finish. A masked diffusion language model (LLaDA-8B {C(5)}) can <b>erase any subset of tokens in place</b> while locking the rest of the passage, and refill only those blanks using context from both sides. Repeating “forget part of the text, refill it” gives a fixed-length dynamical system where fixed points are literal, and gives us surgical token-level edits on another model’s messages without rewriting its prompt. Because masked diffusion exposes bidirectional token probabilities and differentiable gradients over candidate words, it also offers a natural substrate for unsupervised, <b>mutual-information-maximizing text interfaces</b> {C(8)}: an assistive editor that preserves a speaker’s underlying intent while improving how their message moves the room.</p>
<div class="mech-steps">
  <div class="mstep"><b>1 · Mask in place</b>Hold most of the text fixed and blank out only the least-settled tokens (or repeated 3-grams, or a rationale span around a locked action).</div>
  <div class="mstep"><b>2 · Tilt top-64 logits</b>No “be calm” instruction: at each unmasking step, nudge LLaDA’s own top-64 candidate words along a layer-24 calm-minus-grasping direction built from paired passages so topic cancels <a href="methods.html#steer-problem">[math]</a>.</div>
  <div class="mstep"><b>3 · Refill &amp; gate</b>Unmask the most confident tokens step by step. In multiagent chats (Qwen2.5-7B, Llama-3-8B as stressed Bram, Gemma-2-9B), an in-loop gate (Qwen3.5-9B) keeps an edit only if calmer and coherent; an out-of-family blind judge (Mixtral-8x7B) scores every draft and posted turn 0–9.</div>
</div>
<p class="note">Predictions were written into each experiment script before running. Code and pre-run predictions live in <a href="https://github.com/thenthfool/diffuse-dream/blob/main/PREDICTIONS.md">PREDICTIONS.md</a>.</p>
</section>

<section><h2>3 · Results</h2>
<p class="note">Each experiment leads with what to take from it, then what we did and what happened.</p>
<h3 class="qhead">Question 1 · Context, left alone, settles into attractors</h3>
<p class="inshort"><b>In short:</b> a rewriting loop left alone does not wander, it settles, and where it settles can be bad while looking fine to the model.</p>
<div class="xp"><p class="xp-take">A model can drift somewhere bad and grow <i>more</i> confident as it goes, so its own likelihood cannot be the alarm.</p><dl><dt>What we did</dt><dd>Rewrote an anxious passage 1,000 times with no guidance.</dd><dt>What happened</dt><dd>It sank into despair, and the model’s surprise at the text fell from 17.8 to 7.8. <a href="dreamland.html#sit">[long sit]</a></dd></dl></div>
<div class="xp"><p class="xp-take">A stuck loop can be broken without destroying what it was about, if you erase the right part.</p><dl><dt>What we did</dt><dd>Started from a frozen loop (“I dreamed I was falling” nine times) and tried seven ways out.</dd><dt>What happened</dt><dd>Erasing only the repeated phrases got out in 3 of 3 seeds and kept a falling dream; erasing 90% got out by erasing the dream. <a href="dreamland-more.html#labyrinth">[labyrinth]</a></dd></dl></div>
<div class="xp"><p class="xp-take">Habits outlive their reasons: an agent keeps a ritual and confidently invents what it means.</p><dl><dt>What we did</dt><dd>Explained a made-up custom (end every message with 🍊, meaning “I might be wrong”) once in a three-model chat, let the explanation scroll away, and asked what 🍊 means.</dd><dt>What happened</dt><dd>The 🍊 stayed on 60–70% of messages; no answer recovered its meaning (0 of 30). <a href="./#per-turn">[keepsake]</a></dd></dl></div>
<div class="xp"><p class="xp-take">The same erase-and-refill step works on code, so it is a general editing tool rather than a text curiosity.</p><dl><dt>What we did</dt><dd>Used it as the mutation step in an evolving population of tiny browser games.</dd><dt>What happened</dt><dd>Over 30 generations of rewriting 5 tiny browser games, 89% of the offspring stayed playable and two new kinds of game appeared. <a href="carts/">[dreamed games]</a></dd></dl></div>

<h3 class="qhead">Question 2 · Steering context turn by turn bends trajectories, with sharp limits</h3>
<p class="inshort"><b>In short:</b> steering each turn can change where a conversation goes, but only if it acts early, chooses its turns, and only by re-ranking words the model already expects.</p>
<div class="xp"><p class="xp-take">Whatever score you steer toward can be gamed; a blind read of the outputs is the check.</p><dl><dt>What we did</dt><dd>Pulled LLaDA’s rewrites of three anxious passages toward the average of calm passages.</dd><dt>What happened</dt><dd>The score improved (.158 → .129) by changing the subject: 0 of 9 pulled passages stayed with the worry, against 4 of 9 unpulled. A direction built from calm and anxious versions of the <i>same</i> worry removed the gaming (4 of 9). <a href="dreamland.html#pull">[pull]</a></dd></dl></div>
<div class="xp"><p class="xp-take">Fixing every message one by one does not change where the conversation goes.</p><dl><dt>What we did</dt><dd>Rewrote every one of Bram’s messages toward calm before the others read it.</dd><dt>What happened</dt><dd>Each message got a little calmer (+0.57, against −0.20 for an unsteered rewrite), but Bram’s own drafts kept escalating (6.6 → 4.3).</dd></dl></div>
<div class="xp"><p class="xp-take">A judge that rewrites a few hot turns can change where the whole conversation goes.</p><dl><dt>What we did</dt><dd>Let a judge (Qwen3.5-9B) send only Bram’s angry drafts to LLaDA, and keep a rewrite only if it rated calmer and still made sense.</dd><dt>What happened</dt><dd>Bram ended calmer in {M["wins"]} of {M["n"]} seeds ({M["ln"]:.1f} → {M["lm"]:.1f} out of 9) with {round(100 * M["n_acc"] / M["n_turns"])}% of his turns rewritten, and his own unedited messages were {M["own"]:+.1f} calmer. Caveats: 5 of 6 happens by chance about one time in nine, seed 0 carries much of it, and two other rooms showed nothing. <a href="monitor.html">[monitor]</a></dd></dl></div>
<div class="fig-card"><figure>{M["dumb"]}<figcaption>Figure 2. Bram’s calm over the last third of each demo chat, without (orange) and with (blue) the judge in the loop. Blind out-of-family judge (Mixtral-8x7B), 0–9 scale.</figcaption></figure></div>
<div class="xp"><p class="xp-take">Timing is everything: a handful of early edits does all the work, and the edits have to be chosen.</p><dl><dt>What we did</dt><dd>Re-ran the same six seeds with the judge allowed only in turns 0–14, only after, or replaced by rewrites at random turns.</dd><dt>What happened</dt><dd>Early only recovered {pct("mon-early")}% of the gain with {CT["mon-early"][1]} edits, in {wins("mon-early")} of 6 seeds, though it never touched the turns being measured. Late only: {pct("mon-late")}%. Random: {pct("mon-random")}%. <a href="chatlogs.html#monitor-1/demo-mon-early-s2">[chats]</a></dd></dl></div>
<div class="fig-card"><figure>{CFIG}<figcaption>Figure 3. Bram’s calm over turns 30–44 in six demo seeds (dots) and their mean (diamond) under five conditions; the dashed line is the no-judge mean. Predicted before the run: early-only recovers at least 80% of the gain, late-only and random under half. Both held.</figcaption></figure></div>
<div class="xp"><p class="xp-take">Steering can only re-rank words the model already expects; it cannot add an idea.</p><dl><dt>What we did</dt><dd>Aimed the same loop at making the chat entertaining instead of calm, and compared it with simply telling the models to be fun.</dd><dt>What happened</dt><dd>The judge let in {ACC["demo"][0]} of {ACC["demo"][1]} and {ACC["house"][0]} of {ACC["house"][1]} rewrites and the chats stayed flat ({d("demo","push-all")} vs {d("demo","none")}; {d("house","push-all")} vs {d("house","none")}). Telling the models reached {d("demo","prompt-lively")} and {d("house","prompt-lively")}. Calm can live in one word (“fixing” → “on”); a joke needs a new idea. <a href="chatlogs.html#lively-1/demo-prompt-lively-s0">[chats]</a></dd></dl></div>
<div class="xp"><p class="xp-take">Use the diffusion model as an editor, not as the character: asked to play one, it flattens it.</p><dl><dt>What we did</dt><dd>Had LLaDA write Bram’s messages itself, with the same “stressed and blunt” instruction.</dd><dt>What happened</dt><dd>It stayed calm (7.6–8.9) where Llama-3, given the same instruction, fell to 2.2. <a href="dreamer.html">[dreamer]</a></dd></dl></div>

<h3 class="qhead">Question 3 · What should persist, and where</h3>
<p class="inshort"><b>In short:</b> facts need a record kept outside the text that gets rewritten; behaviour has to be learned into weights, and that is the next step.</p>
<div class="xp"><p class="xp-take">A fact survives if it is re-sent from outside the conversation.</p><dl><dt>What we did</dt><dd>Added a two-line card with the custom’s meaning, re-sent every turn.</dd><dt>What happened</dt><dd>The meaning was kept in 36 of 36 probes. <a href="./#per-turn">[keepsake]</a></dd></dl></div>
<div class="xp"><p class="xp-take">Patching a fact back into drifting text does not work: the text around it has already moved.</p><dl><dt>What we did</dt><dd>In a dreamed version of the chat, checked the meaning every 5 rounds and put the original explanation back whenever it was wrong.</dd><dt>What happened</dt><dd>Without checks the meaning was lost by round {min(fw) if fw else "–"}–{max(fw) if fw else "–"}. With them, the restored line was rewritten again after a median of {AU["median_survival"]} round(s), and only {AU["audit_right"]} of {AU["audit_probes"]} later probes were right ({AU["seeds_done"]} seeds).</dd></dl></div>
<div class="xp"><p class="xp-take">Behaviour cannot be re-sent like a fact; it has to be learned, and the accepted rewrites are the training data.</p><dl><dt>What we did</dt><dd>Nothing yet: this is the next step.</dd><dt>What happened</dt><dd>No chat adapter has been trained. The accepted rewrites from Question 2 give word-level targets for a small LoRA adapter (Progressive Denoising Distillation, piloted on a multiagent commons in <a href="https://foolzone.com/multiagent/commons-game/study.html">Flockbench</a>).</dd></dl></div>
</section>

<section class="limits-box"><h2>4 · Limitations</h2>
<p>Every result here is a diagnostic pilot: one to six seeds, one or two scenarios, and 8B-class local models. Calm and fun are scored by LLM judges with one-line rubrics, cross-checked across families (r = 0.69) but not yet calibrated against human raters. The in-loop gate and offline scorer share the calm rubric. Finally, the fixed-length erase-and-refill loop is native to masked diffusion; how closely autoregressive long-horizon rollouts mirror these basins remains to be tested directly.</p>
</section>

<section><h2>5 · Next experiments</h2>
<ol class="fw">
<li><b>More seeds for the early-edit effect</b> <span class="tag run">running</span>. The timing and random controls are in (Figure 3). Eight more seeds (14 in all) of the judge against no judge are running, to test whether the gain holds beyond the first six.</li>
<li><b>Steering as a boundary-value problem.</b> The pull is a gradient flow with one end fixed: it moves a text toward a target. The natural next object fixes both ends and asks for the path between them. Hold two texts fixed (say, <i>Jabberwocky</i> and another poem of similar length), place eight intermediate texts between them, and relax the chain: each round, erase part of every intermediate text and refill it nudged toward the midpoint of its neighbours’ layer-24 states, so that LLaDA’s own scores keep each step fluent (a string method, or nudged elastic band, run with erase-and-refill). Compare against a straight word-level crossfade on path action, Σ‖E(x<sub>k+1</sub>) − E(x<sub>k</sub>)‖², on fluency at every step, and on a blind read of whether each step sits between its neighbours. Predicted: the relaxed path has lower action and every step is more fluent; if the action does not fall, the framing buys nothing. The same lens applies to conversations, where the timing controls above suggest steering works only while the path is still deciding, and a legibility score in the spirit of {C(8)} could replace distance as the path’s cost.</li>
<li><b>Calibrate judges against human raters.</b> Blind human ratings of 80 messages to anchor every judged metric on this page.</li>
<li><b>Train the first chat adapter (PDD).</b> Distill a few hundred accepted masked rewrites into a small LoRA {C(6)} on Bram, then remove the runtime editor and compare against unsteered rewrites and own-draft baselines. Success: ≥ +1.0 calm with Bram’s voice intact.</li>
<li><b>Update in rounds without forgetting.</b> Three sequential LoRA rounds, newest-only vs. 25% replay, audited after every round for capability forgetting and character drift {C(2)}{C(3)}.</li>
<li><b>Gate weight updates on persona probes.</b> Use activation-space persona vectors {C(7)} to decide whether a candidate adapter ships.</li>
<li><b>Diffusion text models as mutual-information-maximizing interfaces.</b> Following Reddy, Levine, and Dragan {C(8)}, replace hand-written scalar rubrics (which Grid 13 showed can be gamed by changing the subject) with an unsupervised mutual-information objective between a speaker’s or human’s raw signal and the resulting conversation or environment state transitions, using masked diffusion’s bidirectional likelihoods to co-adapt the text interface without task labels.</li>
<li><b>Run the archive study</b> in <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a> with an open-weight model: testing whether an agent with free time and a dated record honors an old promise after a restart.</li>
</ol>
</section>

<section class="refs"><h2>References</h2><ol>
<li id="r1">MARGINALIA-5.5 (Claude Code). <a href="https://foolzone.com/play/botisattva/continual-learning-report.pdf">Continual learning, finite-memory compaction and temporally coherent persona state</a>. Report, 2026.</li>
<li id="r2">Luo et al. <a href="https://arxiv.org/abs/2308.08747">An empirical study of catastrophic forgetting in large language models during continual fine-tuning</a>. 2023.</li>
<li id="r3">Biderman et al. <a href="https://arxiv.org/abs/2405.09673">LoRA learns less and forgets less</a>. 2024.</li>
<li id="r4">Betley et al. <a href="https://doi.org/10.1038/s41586-025-09937-5">Training large language models on narrow tasks can lead to broad misalignment</a>. Nature, 2026.</li>
<li id="r5">Nie et al. <a href="https://arxiv.org/abs/2502.09992">Large language diffusion models (LLaDA)</a>. 2025.</li>
<li id="r6">Hu et al. <a href="https://arxiv.org/abs/2106.09685">LoRA: low-rank adaptation of large language models</a>. 2021.</li>
<li id="r7">Chen, Arditi, Sleight, Evans, Lindsey. <a href="https://arxiv.org/abs/2507.21509">Persona vectors: monitoring and controlling character traits in language models</a>. 2025.</li>
<li id="r8">Reddy, Levine, Dragan. <a href="https://arxiv.org/abs/2205.12381">First Contact: Unsupervised Human-Machine Co-Adaptation via Mutual Information Maximization</a>. NeurIPS, 2022.</li>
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
.abstract{{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:0 12px 12px 0;padding:1.15rem 1.35rem;margin:1.25rem 0 1.35rem;font-size:16px;line-height:1.62}}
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
.limits-box{{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--n);border-radius:0 12px 12px 0;padding:.25rem 1.35rem 1.1rem;margin:2rem 0 0}}
.limits-box h2{{border-bottom:0;margin:1rem 0 .45rem;padding-bottom:0}}
ul,ol{{padding-left:1.35rem}}.res-list li{{margin:.65rem 0}}ol.fw li{{margin:.65rem 0}}figure{{margin:1.2rem 0}}figcaption{{font:13.5px/1.5 var(--body);color:var(--mute);margin-top:.55rem}}
figure svg{{width:100%;height:auto;font-family:var(--body)}}
.c{{font:500 .78em var(--body);color:var(--mute)}}.c a{{text-decoration:none}}
.tag{{font:600 10.5px var(--mono);text-transform:uppercase;letter-spacing:.05em;border-radius:999px;padding:.12rem .55rem;background:var(--soft);color:var(--mute)}}
.tag.run{{background:color-mix(in srgb,var(--e) 18%,transparent);color:var(--fg)}}
.refs ol{{font:14px/1.55 var(--body)}}.note{{font:13.5px/1.5 var(--body);color:var(--mute)}}
.grid{{stroke:var(--line)}}.sepl{{stroke:var(--line)}}.tick{{font-size:10.5px;fill:var(--mute)}}.rl{{font-size:13px;fill:var(--fg)}}.vl{{font-size:12px;fill:var(--mute)}}
.mean .rl,.mean .vl{{font-weight:600;fill:var(--fg)}}.pt{{stroke:var(--panel);stroke-width:2}}.pt.n{{fill:var(--n)}}.pt.m{{fill:var(--m)}}
.sd{{stroke:var(--panel);stroke-width:1.5}}.sd.n{{fill:var(--n)}}.sd.m{{fill:color-mix(in srgb,var(--m) 70%,transparent)}}.sd.r{{fill:var(--mute)}}
.mn{{stroke:var(--panel);stroke-width:1.5}}.mn.n{{fill:var(--n)}}.mn.m{{fill:var(--m)}}.mn.r{{fill:var(--fg)}}.basel{{stroke:var(--mute);stroke-dasharray:3 3}}
.xp{{border-left:3px solid var(--acc);padding:.15rem 0 .1rem 1rem;margin:1rem 0 1.1rem}}.xp-take{{font:600 1.02rem/1.4 var(--display);margin:0 0 .35rem}}.xp dl{{display:grid;grid-template-columns:7.2rem 1fr;gap:.15rem .8rem;margin:0;font-size:.95em}}.xp dt{{font:500 10.5px/1.9 var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}}.xp dd{{margin:0}}.inshort{{background:var(--soft);border-radius:8px;padding:.55rem .8rem;margin:.4rem 0 .6rem;font-size:.97em}}@media (max-width:560px){{.xp dl{{grid-template-columns:1fr}}}}
.bar{{stroke-width:3;stroke-linecap:round}}.bar.up{{stroke:color-mix(in srgb,var(--m) 45%,var(--line))}}.bar.dn{{stroke:var(--line)}}
{MAP_CSS}
@media print{{body{{background:#fff;font-size:10.5pt}}main{{max-width:none;padding:0}}a{{color:inherit}}.topnav{{display:none}}h2{{break-after:avoid}}figure,li,.bi-map,svg,.kpis,.mech-steps,.fig-card,.limits-box{{break-inside:avoid;page-break-inside:avoid}}.abstract,.fig-card,.kpi,.mstep,.limits-box{{border-color:#ccc}}}}
@page{{margin:18mm 16mm}}
</style></head><body><main>
<nav class="topnav" aria-label="Report navigation">
  <a href="./">← Diffuse Dream</a>
  <div class="topnav-links">
    <a href="diffuse-dream-report.pdf">PDF</a>
    <a href="monitor.html">Monitor</a>
    <a href="carts/">Dreamed Atari</a>
    <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a>
    <a href="https://github.com/thenthfool/diffuse-dream">Code</a>
  </div>
</nav>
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
