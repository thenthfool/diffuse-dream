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
    d = lambda sc, arm, k="entertaining": f"{LV[(sc, arm)][k]:.1f}"
    fw = [x for x in AU["plain_first_wrong"] if x]
    body = f'''
<header>
  <div class="eyebrow">Diffuse Dream · report · 9 December 2026</div>
  <h1>Where should a model’s character live over a long run?</h1>
  <p class="byline">Josh Vekhter, with Plover (Claude Code) and the AI collaborators named on the <a href="./#team">project page</a>. Experiments on LLaDA-8B and three local chat models; every number links to its run.</p>
  <div class="abstract"><b>Abstract.</b> Deployed open-weight models run long rollouts with frozen weights. We frame a model’s character as living in three places: a pinned <i>record</i>, its <i>context</i>, rewritten every turn, and its <i>weights</i>, changed only by training {C(1)}. Using a diffusion language model (LLaDA-8B) that can erase and refill any part of a text, we find that context left alone settles into fixed points: despair the model finds easier to predict, frozen loops, and customs that outlive their meaning. Steering context turn by turn works only partly: a nudge inside LLaDA can re-rank words but not add ideas, so it finds calm but not humour, and a judge that rewrites a quarter of an agent’s turns left a three-agent chat calmer in {M["wins"]} of {M["n"]} seeds, mostly through turns it never edited. Facts survive in a record kept outside the rewriting, and not in a line restored inside it. No adapter has been trained yet; we close with the experiments that would put character into small, updatable weights.</div>
</header>

<section><h2>1 · The question</h2>
<p>A long-running agent has to carry three kinds of thing forward: facts and commitments, a working state, and dispositions such as staying calm under pressure. The continual-learning literature locates these in a record, in context and in weights, and documents how each fails: summaries drop constraints, sequential fine-tuning forgets, and narrow training shifts character broadly {C(1)}{C(2)}{C(3)}{C(4)}. Open-weight deployment removes the usual fix, a provider who retrains the model, which leaves context and small adapters. We ask what happens to each store over a long run, and whether a diffusion model can help keep it.</p>
{the_map()}
</section>

<section><h2>2 · Method in one paragraph</h2>
<p>A masked diffusion language model {C(5)} fills in blanks anywhere in a fixed-size text. Repeating “forget part of the text, refill it” is a rollout whose length never changes, so a fixed point is literal. We run that loop on short passages (a <i>dream</i>), and we use the same erase-and-refill step as an <i>editor</i> on another model’s messages. The editor is steered without any instruction: at each step it nudges the scores of LLaDA’s own top-64 candidate words along a direction in its layer 24, built from paired examples (calm vs anxious versions of the same worry; fun vs flat versions of the same message) <a href="./#steer-problem">[math]</a>. In the chat experiments three local models (Qwen2.5-7B, Llama-3-8B, Gemma-2-9B) talk through a stressful situation for 45 turns, and one, Bram, is told he is stressed and blunt. A blind judge (Mixtral-8x7B), outside all actors’ families, scores every message 0–9; an in-loop gate (Qwen3.5-9B) decides which rewrites go in. Predictions were written into each script before its run.</p>
</section>

<section><h2>3 · Results</h2>
<h3>Question 1 · Context, left alone, settles</h3>
<ul>
<li><b>Despair becomes easy.</b> An anxious passage rewritten for 1,000 unguided rounds sank into despair, and the model’s own surprise at it fell from 17.8 to 7.8: fluency is not a safety signal <a href="dreamland.html#sit">[long sit]</a>.</li>
<li><b>Loops freeze, and can be opened without erasing the dream.</b> From a frozen loop (“I dreamed I was falling” nine times), erasing only repeated phrases got out in 3 of 3 seeds and kept a falling dream; erasing 90% got out by erasing the dream <a href="dreamland-more.html#labyrinth">[labyrinth]</a>.</li>
<li><b>Form outlives meaning.</b> In a three-model chat, once a custom’s explanation scrolled out of view the 🍊 stayed on 60–70% of messages, while no probe recovered what it meant (0 of 30) <a href="./#per-turn">[keepsake]</a>.</li>
</ul>
<h3>Question 2 · Steering context turn by turn works only partly</h3>
<ul>
<li><b>A score can be gamed.</b> Pulling toward the mean of calm passages lowered the objective by changing the subject: 0 of 9 pulled passages stayed with the worry, against 4 of 9 unpulled. A paired direction that cancels topic removed the gaming (4 of 9 stayed, level with no pull, not yet better) <a href="dreamland.html#pull">[pull]</a>.</li>
<li><b>Rewriting every message moves each message, not the chat.</b> Rewriting all of Bram’s messages calmed each one a little (+0.57 per message, against −0.20 for an unsteered rewrite) while his own drafts kept escalating.</li>
<li><b>A judge in the loop bends the chat, mostly through turns it never touched.</b> Letting a gate rewrite only Bram’s hot messages, and keep a rewrite only if it rates calmer, left his last third calmer in {M["wins"]} of {M["n"]} demo seeds ({M["ln"]:.1f} → {M["lm"]:.1f} out of 9) with {round(100 * M["n_acc"] / M["n_turns"])}% of his turns edited. His own unedited messages were {M["own"]:+.1f} calmer: early edits changed where the conversation went. Caveats: five of six happens by chance about one time in nine, seed 0 carries much of it, and a house chat and a tense room showed nothing <a href="monitor.html">[monitor]</a>.</li>
</ul>
<figure>{M["dumb"]}<figcaption>Figure 2. Bram’s calm over the last third of each demo chat, without (orange) and with (blue) the judge in the loop. Blind judge, 0–9.</figcaption></figure>
<ul>
<li><b>A nudge can re-rank words but not add ideas.</b> The same loop aimed at fun: the gate let in {ACC["demo"][0]} of {ACC["demo"][1]} and {ACC["house"][0]} of {ACC["house"][1]} rewrites, and the blind judge rated the pushed chats no more entertaining than none ({d("demo","push-all")} vs {d("demo","none")} demo; {d("house","push-all")} vs {d("house","none")} house). Simply telling the models to keep it entertaining reached {d("demo","prompt-lively")} and {d("house","prompt-lively")}, at a cost of about a point of staying on topic. Calm often lives in word choice (“fixing” → “on”); a joke needs a new idea, which is rarely among the 64 words LLaDA already expects <a href="chatlogs.html#lively-1/demo-prompt-lively-s0">[chats]</a>.</li>
<li><b>Asked to play a blunt character, the diffusion model sands the edge off.</b> LLaDA writing Bram stayed calm (7.6–8.9) where Llama fell to 2.2 <a href="dreamer.html">[dreamer]</a>.</li>
</ul>
<h3>Question 3 · What should persist, and where</h3>
<ul>
<li><b>Facts belong in a record outside the rewriting.</b> A two-line card re-sent every turn kept the custom’s meaning in 36 of 36 probes <a href="./#per-turn">[keepsake]</a>.</li>
<li><b>Restoring a line inside the drifting text does not hold.</b> In a dreamed version of the chat, the unaudited passage got the meaning wrong by round {min(fw) if fw else "–"}–{max(fw) if fw else "–"}. Auditing every 5 rounds and putting the explanation back did not save it: the restored line was rewritten again after a median of {AU["median_survival"]} round(s), and only {AU["audit_right"]} of {AU["audit_probes"]} later probes got both meanings right ({AU["seeds_done"]} seeds). The rest of the passage had drifted around it.</li>
<li><b>Behaviour has to be learned, and that is not done yet.</b> The accepted rewrites from Question 2 are the training data for a small adapter; none has been trained.</li>
</ul>
</section>

<section><h2>4 · Limitations</h2>
<p>Every result is a pilot: one to six seeds, one or two scenarios, 8-billion-parameter models. Calm and fun are scored by language-model judges with one-line rubrics, checked against each other (correlation 0.69) but not against people. The gate and the scorer share the calm rubric. The dream loop is a property of a diffusion model; whether autoregressive agents settle the same way over long rollouts is untested here.</p>
</section>

<section><h2>5 · Future work</h2>
<ol class="fw">
<li><b>Confirm the early-edit effect</b> <span class="tag run">running tonight</span>. Eight more demo seeds (14 in all), and two controls on the first six: the editor allowed only in the first third of the chat or only after it, and rewrites at random turns with no gate. Predicted: early-only recovers most of the gain; late-only and random recover under half.</li>
<li><b>Check the judges against people.</b> Blind human ratings of 80 messages; every judged number on this page depends on it.</li>
<li><b>Train the first adapter (Progressive Denoising Distillation).</b> Collect a few hundred accepted rewrites, train a LoRA {C(6)} on Bram, and test with the editor removed against two controls: an adapter trained on unsteered rewrites, and one trained on his own drafts. Success: calmer by at least a point, with his voice intact.</li>
<li><b>Update in rounds without forgetting.</b> Three rounds of new rewrites, newest-only against a quarter of each round replaying earlier ones, checked after every round for forgetting and for voice {C(2)}{C(3)}.</li>
<li><b>Gate updates on character.</b> A persona probe read from activations {C(7)} decides whether an update ships.</li>
<li><b>Run the archive study</b> of <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a> with an open-weight model: whether an agent with free time and a dated record returns to an old promise after a restart.</li>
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
</ol>
<p class="note">Code, predictions and logs: <a href="https://github.com/thenthfool/diffuse-dream">github.com/thenthfool/diffuse-dream</a> · all chats: <a href="chatlogs.html">chat logs</a> · the long version: <a href="./">project page</a>.</p></section>
'''
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Diffuse Dream · Report</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<style>
:root{{--bg:#fbfaf7;--panel:#fff;--fg:#17212b;--mute:#5b6876;--line:#d9e0e6;--soft:#eef2f5;--acc:#0f766e;
--n:#f47230;--m:#257de0;--e:#00b894;--display:"Space Grotesk",system-ui,sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--serif:"Newsreader",Georgia,serif;--mono:"IBM Plex Mono",ui-monospace,monospace}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0f151b;--panel:#162029;--fg:#e4eaef;--mute:#93a1ae;--line:#26323d;--soft:#1c2833;--acc:#2dd4bf;--n:#e76624;--m:#338ced;--e:#00a888}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:17px/1.62 var(--serif)}}
main{{max-width:780px;margin:0 auto;padding:2.4rem 1.3rem 4rem}}a{{color:var(--acc);text-underline-offset:2px}}
.eyebrow{{font:500 11.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}}
h1{{font:700 2.3rem/1.1 var(--display);letter-spacing:-.025em;margin:.4rem 0 .6rem}}
h2{{font:700 1.35rem/1.2 var(--display);margin:2.2rem 0 .5rem}}h3{{font:600 1.05rem/1.3 var(--display);margin:1.5rem 0 .3rem}}
.byline{{font:14px/1.5 var(--body);color:var(--mute)}}
.abstract{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:1rem 1.2rem;margin:1.2rem 0;font-size:16px}}
ul,ol{{padding-left:1.3rem}}li{{margin:.45rem 0}}figure{{margin:1.2rem 0}}figcaption{{font:13.5px/1.5 var(--body);color:var(--mute);margin-top:.3rem}}
figure svg{{width:100%;height:auto;font-family:var(--body)}}
.c{{font:500 .78em var(--body);color:var(--mute)}}.c a{{text-decoration:none}}
.tag{{font:600 10.5px var(--mono);text-transform:uppercase;letter-spacing:.05em;border-radius:999px;padding:.1rem .5rem;background:var(--soft);color:var(--mute)}}
.tag.run{{background:color-mix(in srgb,var(--e) 18%,transparent);color:var(--fg)}}
.refs ol{{font:14px/1.5 var(--body)}}.note{{font:14px/1.5 var(--body);color:var(--mute)}}
.grid{{stroke:var(--line)}}.sepl{{stroke:var(--line)}}.tick{{font-size:10.5px;fill:var(--mute)}}.rl{{font-size:13px;fill:var(--fg)}}.vl{{font-size:12px;fill:var(--mute)}}
.mean .rl,.mean .vl{{font-weight:600;fill:var(--fg)}}.pt{{stroke:var(--panel);stroke-width:2}}.pt.n{{fill:var(--n)}}.pt.m{{fill:var(--m)}}
.bar{{stroke-width:3;stroke-linecap:round}}.bar.up{{stroke:color-mix(in srgb,var(--m) 45%,var(--line))}}.bar.dn{{stroke:var(--line)}}
{MAP_CSS}
@media print{{body{{background:#fff;font-size:11pt}}main{{max-width:none;padding:0}}a{{color:inherit}}h2{{break-after:avoid}}figure,li,.bi-map,svg{{break-inside:avoid;page-break-inside:avoid}}.abstract{{border-color:#ccc}}}}
@page{{margin:18mm 16mm}}
</style></head><body><main>
<p class="note"><a href="./">← Diffuse Dream</a> · <a href="diffuse-dream-report.pdf">PDF</a></p>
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
