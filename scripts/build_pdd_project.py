"""Agent: Plover (Claude Code) · 2026-12-22 · writes docs/pdd-project.html, the byte-scale PDD research proposal

The brief was first written into docs/pdd.html (692ab5a). It now has its own page, so the proposal can make its argument and
the brief can say what to do. The starter's results come from runs/pdd-starter/s*.txt, the plain output of
docs/assets/pdd_starter.py for three seeds; the first exercise is run by hand from the page's own code before publishing.

  python3 scripts/build_pdd_project.py
"""
import re
import statistics as st
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_pdd import CSS  # noqa: E402
from site_nav import SITE_NAV_CSS, site_nav  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REV = "b5a126c7b8d9917539b4f98c340d3f099c901b78"
REPO = "https://github.com/thenthfool/byte-diffusion"

EXERCISE = '''import torch
from byte_diffusion import ByteDiffusion, Config, MASK, corrupt, diffusion_loss, sample

torch.manual_seed(42)
model = ByteDiffusion(Config(context=2, patch_size=2, byte_dim=8, width=16, layers=1, heads=2))
clean = torch.tensor([list(b"AA"), list(b"BB")] * 16)
opt = torch.optim.AdamW(model.parameters(), lr=0.01)
for _ in range(200):
    loss = diffusion_loss(model, clean, corrupt(clean))
    opt.zero_grad(set_to_none=True)
    loss.backward()
    opt.step()

model.eval()
# Give it one letter and it should fill in the other: AA, BB
print([bytes(r.tolist()) for r in sample(model, torch.tensor([[65, MASK], [MASK, 66]]))])

# Now give it nothing, 120 times: one letter at a time, then both at once
nothing = torch.full((120, 2), MASK)
for steps in (None, 1):
    names = [bytes(r.tolist()) for r in sample(model, nothing, steps=steps)]
    print(steps, sum(n in (b"AA", b"BB") for n in names), "of 120")'''

STYLE = """
.rec{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:0}.rec div{border-radius:10px;padding:12px 14px;background:var(--soft);min-width:0}.rec b{display:block;font:600 .86rem var(--body);color:var(--muted);margin-bottom:4px}
.rec code{font:500 1.06rem/1.5 var(--mono);white-space:pre-wrap;overflow-wrap:anywhere}.rec .r{background:rgba(var(--tint),.15);box-shadow:inset 0 0 0 1.5px var(--accent)}
.miles{list-style:none;counter-reset:m;padding:0;max-width:none;margin:18px 0}.miles>li{counter-increment:m;display:grid;grid-template-columns:2.6em 1fr;gap:0 10px;padding:20px 0;border-top:1px solid var(--line);margin:0}
.miles>li:before{content:counter(m);font:700 1.9rem/1 var(--display);color:var(--accent)}.miles p{margin:0 0 .7em}.done{border-left:4px solid var(--accent);padding:1px 0 1px 12px}
.code{margin:0 0 16px}td.n,th.n{text-align:right!important;font-variant-numeric:tabular-nums}.main td.n{white-space:nowrap}
@media(max-width:780px){.rec{grid-template-columns:1fr}.miles>li{grid-template-columns:1fr;gap:6px}}
"""


def results():
    """{(arm, drafts): {"usable", "obeys", "habit"}}, each a list over seeds, from the starter's printed tables."""
    out, secs = {}, []
    files = sorted((ROOT / "runs/pdd-starter").glob("s*.txt"))
    assert len(files) == 3, files
    for f in files:
        t = f.read_text()
        for arm, a, b, obeys, habit, s in re.findall(r"^(base|grade|edit)\s+(?:(\d+)\s+(\d+))?\s*(\d+)%\s+(\d+)%\s+(\d+)$", t, re.M):
            d = out.setdefault((arm, int(a or 0)), {"usable": [], "obeys": [], "habit": []})
            d["usable"].append(int(b or 0)), d["obeys"].append(int(obeys)), d["habit"].append(int(habit))
            secs.append(int(s))
    assert all(len(v["obeys"]) == 3 for v in out.values()) and len(out) == 7, out
    return out


def main():
    R = results()
    m = lambda k, f: round(st.mean(R[k][f]))
    each = lambda k, f: ", ".join(map(str, R[k][f]))
    ns = sorted({n for _, n in R if n})
    base = ("base", 0)
    gap = {n: m(("edit", n), "obeys") - m(("grade", n), "obeys") for n in ns}
    print({k: v for k, v in R.items()}, gap)
    rows = f'<tr><td>Before any lesson</td><td class="n"></td><td class="n">{m(base, "obeys")}%</td><td class="n">{m(base, "habit")}%</td></tr>'
    for n in ns:
        rows += f'<tr><td>Grade, {n} drafts</td><td class="n">{m(("grade", n), "usable")}</td><td class="n">{m(("grade", n), "obeys")}%</td><td class="n">{m(("grade", n), "habit")}%</td></tr>'
        rows += f'<tr class="hi"><td>Edit, {n} drafts</td><td class="n">{m(("edit", n), "usable")}</td><td class="n">{m(("edit", n), "obeys")}%</td><td class="n">{m(("edit", n), "habit")}%</td></tr>'
    lo, hi = ns[0], ns[-1]
    assert gap[lo] >= 20 and abs(gap[hi]) <= 5 and gap[lo] > gap[ns[1]] > 0, gap
    verdict = f"""<p>With only {lo} drafts, the edit is far ahead: {m(("edit", lo), "obeys")}% against {m(("grade", lo), "obeys")}%. It can learn from a wrong draft, while the grade has to throw that draft away. But the lead shrinks fast. By {hi} drafts the two are {"level" if gap[hi] == 0 else f"{abs(gap[hi])} points apart"}, even though this editor knows every answer. So an editor may only be worth its price when drafts are scarce or expensive. That is the thing to pin down.</p>"""
    body = f"""
<header><p class="eyebrow">Research proposal · Byte Diffusion</p>
<h1>Can an edit teach more cheaply than a grade?</h1>
<p class="lede">Most models learn new habits from grades: write a reply, get a score, do more of what scored well. An editor could say more. It could point at the letter that’s wrong and say what it would rather see. But an editor costs more than a grader, so is it worth it?</p>
<p class="lede">We propose a controlled comparison using a laptop-scale byte denoiser. A naming task with known answers lets us measure the quality and compute cost of each form of feedback.</p>
<p class="status"><b>Research question</b> how much a model learns per unit of computing from grades, from corrections, and from an editor’s full opinion. A clear “no, it isn’t worth it” is a good result. The larger question behind this is in <a href="pdd.html">the PDD proposal</a>.</p></header>

<section id="start"><h2>Reproduce the pilot</h2>
<p>The model is <a href="{REPO}">Byte Diffusion</a>: one readable PyTorch file. It learns to fill in missing letters. Install it and run its tests.</p>
<pre class="code"><code>git clone {REPO}.git
cd byte-diffusion
git checkout {REV[:7]}
python -m pip install -e .
python -m unittest discover -s tests</code></pre>
<p>Then put <a href="assets/pdd_starter.py" download><b>pdd_starter.py</b></a> in the same folder and run it. It trains a small model, teaches it both ways and prints a table. That took about four minutes on our laptop, without a graphics card.</p>
<pre class="code"><code>python pdd_starter.py --seed 0</code></pre></section>

<section id="task"><h2>The task</h2>
<p>The model sees a request and three words, and has to write a name in the style it was asked for.</p>
<figure><div class="rec"><div><b>the request</b><code>Use CONSTANTS.</code></div><div><b>the words</b><code>page user time</code></div><div class="r"><b>the reply, which it writes</b><code>PAGE_USER_TIME</code></div></div>
<figcaption>Each part is 16 bytes, so a row is 48. Only the reply is ever hidden or changed.</figcaption></figure>
<p>We give it a bad habit first. In its training data only 40% of the replies follow the request, and the rest use snake_case whatever was asked. This creates a deliberately biased base model whose instruction following can be measured before and after training. There are two things to measure:</p>
<ul><li><b>Does it obey?</b> The share of exactly right names, in the three styles that aren’t its habit. The names are new to it, though it has usually seen the same three words in another order.</li>
<li><b>Does it forget?</b> With no request at all, it should still use snake_case. Lessons tend to spill over.</li></ul></section>

<section id="first-result"><h2>What the starter shows</h2>
<div class="tbl"><table class="main"><thead><tr><th>Lesson</th><th class="n">Usable drafts</th><th class="n">Obeys</th><th class="n">Keeps its habit</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="small" style="margin-top:12px">Mean of three seeds, on development names. Obeys, seed by seed: {"; ".join(f"grade {n}: {each(('grade', n), 'obeys')}, edit {n}: {each(('edit', n), 'obeys')}" for n in ns)}. Every student gets the same number of updates.</p>
{verdict}
<div class="call"><h3>What remains to test</h3><p>This editor was handed the answer key. For every hidden letter it knows exactly which byte is right, so of course its lessons are good. This is an implementation check with privileged supervision. The proposed experiment replaces the oracle with a learned evaluator shared by all arms.</p></div></section>

<section id="ways"><h2>Four ways to teach</h2>
<p>Start every student from the same model, and give each the same drafts.</p>
<div class="tbl"><table class="main"><thead><tr><th>Teacher</th><th>What it says about a draft</th><th>How the student learns</th></tr></thead><tbody>
<tr><td><b>Grade</b></td><td>One score</td><td>Keep the drafts that were right and train on those. Also try REINFORCE with a baseline.</td></tr>
<tr><td><b>Correction</b></td><td>“Change this letter to that one”</td><td>Hide a few letters, let the editor refill them, and train on the changes it accepts.</td></tr>
<tr class="hi"><td><b>Opinion</b></td><td>A cost for every possible letter</td><td>Tilt the base model’s own odds away from the costly letters and train toward that. <b>This is PDD.</b></td></tr>
<tr><td><b>Itself, asked louder</b></td><td>What it would write if the request mattered more</td><td>Push the model along the difference between having a request and having none, and copy the result.</td></tr>
</tbody></table></div>
<p>Two controls keep you honest: the untouched base model, and an editor that refills letters with no goal at all.</p>
<div class="call" id="gradient-check"><h3>See where the gradients go</h3><p>The <a href="pdd-math.html#gradient-paths">mathematical walkthrough</a> shows three computational graphs: policy gradients from a scalar reward, soft targets from a frozen editor, and a direct feature-loss gradient into the adapter. Download <a href="assets/pdd_gradient_check.py" download><code>pdd_gradient_check.py</code></a> and run it next to <code>byte_diffusion.py</code> at the pinned revision. It traces actual input and LoRA gradients, verifies them against the soft-target formula and a finite-difference check, and uses random weights to isolate the graph.</p><pre class="code"><code>python pdd_gradient_check.py</code></pre><p class="small">The starter above already runs the reward-filtering and oracle soft-target comparison. The diagnostic also enumerates all 256 discrete swaps and checks the exact expected-cost gradient. Explore the <a href="pdd-math.html#one-byte">single-byte credit assignment applet</a> to see when sparse grades contain useful information.</p></div></section>

<section id="steps"><h2>Experimental plan</h2>
<ol class="miles">
<li><div><h3 id="byte-start">Get to know the model</h3><p>Read <a href="{REPO}/blob/{REV}/byte_diffusion.py">byte_diffusion.py</a>, then do the <a href="#exercise">minimal sampling check</a> below. It takes seconds to run.</p>
<p class="done"><b>Milestone:</b> you can explain why filling in both letters at once goes wrong, and filling them in one at a time doesn’t.</p></div></li>
<li><div><h3>Make the grade as strong as you can</h3><p>A weak rival makes any method look good. Give the grade more drafts, more rounds and a fair tuning budget. Then make the task harder: retrain the base model so that only 20% or 10% of its training replies obey (<code>--rate .2</code>), and see where grades run out of good drafts to keep.</p>
<p class="done"><b>Milestone:</b> you have a curve of obedience against drafts for the grade, for three seeds at each rate.</p></div></li>
<li><div><h3>Check the opinion against the answer key</h3><p>At each hidden letter the target is <code>softmax(log p_base − strength · cost)</code>. The starter does this with the exact cost. Vary the strength, and the number of letters you ask about. Count every question to the editor as work.</p>
<p class="done"><b>Milestone:</b> you know how strong the tilt must be before a letter the model would hardly ever write can win.</p></div></li>
<li><div><h3>Take away the answer key</h3><p>Train a small learned cost evaluator. Generate complete replies from the base and a range of corrupted or partially corrected training examples. For each record, label the normalized Hamming error of the 16-byte reply against the requested name. Fit a scalar head over the byte network's reply features to regress that cost using squared error. Check its held-out predictive accuracy, then freeze the evaluator.</p>
<p>Use the same learned cost in every arm. A grade is its negative value on a complete reply. For the editor, first enumerate all 256 replacements of a masked byte and score each changed record. Then estimate the same costs from one input gradient and the embedding matrix. Verify the estimate on development swaps. Both sets of costs can be converted into the same KL-regularized target. Keep the base, replay, adapter rank and optimization budget consistent. Once a one-byte comparison works, repeat across successive reveal steps at the same denoising budget. Log the intermediate states and the costs of every teacher query.</p>
<p class="done"><b>Milestone:</b> you have a matched comparison of scalar reward, exact candidate scores and gradient-estimated scores. Report the cost-ranking agreement, improvement after actual swaps, held-out task accuracy and the complete compute bill for each. The <a href="pdd-math.html#matched-test">matched experiment table</a> specifies the controls.</p></div></li>
<li><div><h3>Draw the cost curve</h3><p>Before you run it, write down what would count as enough: say, 80% obedience with no more than 5 points of the old habit lost. Then plot obedience against total computing, for every teacher, on test names you haven’t touched. Include the drafts nobody could use and the suggestions that were rejected.</p>
<p class="done"><b>Milestone:</b> someone who disagrees with you could rerun it and get the same picture.</p></div></li></ol></section>

<section id="traps"><h2>Experimental controls</h2>
<ul><li><b>Tuning on the test names.</b> The starter scores on development names until you pass <code>--test</code>. Pass it once. For a stricter test, hold out some words, or sets of three words, altogether.</li>
<li><b>Comparing drafts and forgetting the teacher.</b> An editor that needs half the drafts and ten times the work has lost.</li>
<li><b>Giving the editor a better judge than the grade gets.</b> Then you have compared two judges, not two ways of teaching.</li>
<li><b>Losing the old habit without noticing.</b> Always score blank requests. Mixing in some blank rows, as the starter does, usually protects it.</li>
<li><b>Reading one seed.</b> Use at least three, with the same starting model for every teacher within a seed, and report them all.</li>
<li><b>Moving the text by a byte.</b> The model reads four bytes at a time, and copying gets harder when a word straddles that boundary. Keep the 16-byte fields until you mean to test this. <a href="bytes.html#copying">More on that</a></li></ul></section>

<section id="hand-in"><h2>Research deliverables</h2>
<p>Publish the implementation and configuration, per-seed results, compute–accuracy curves, retention measurements, and examples of failure. Record predictions before training so the results can be assessed against them.</p>
<p>Use a shared evaluation harness. The data and reward baseline, the editor and its losses, and the independent evaluation and cost accounting can be developed in parallel.</p>
<p>Repeat the strongest method with a rank-4 LoRA adapter and frozen base weights, the intended setup for <a href="pdd.html#chat-test">the 8-billion-parameter chat experiment</a>. If it works there too, small models could learn from their own days cheaply enough to do it often. <a href="https://foolzone.com/play/time-of-their-own/">That is what we’re after</a>.</p></section>

<section id="notes"><h2>Implementation notes</h2>
<details id="exercise"><summary>Sampling check: two bytes that must agree</summary><p>This model only ever sees “AA” and “BB”. Save this next to <code>byte_diffusion.py</code> and run it.</p><pre class="code"><code>{escape(EXERCISE, quote=False)}</code></pre>
<p>Filling in one letter at a time, nearly all of the 120 come out as AA or BB. Filling in both at once, only about half do. Why?</p></details>
<details><summary>The functions you’ll use</summary><div class="tbl"><table class="main"><tbody>
<tr><td><code>corrupt(clean)</code></td><td>Hides a random number of letters, at least one, at random places. A hidden letter has the value 256.</td></tr>
<tr><td><code>model(noisy)</code></td><td>Reads the whole row in both directions and returns 256 scores for every position.</td></tr>
<tr><td><code>diffusion_loss</code></td><td>How surprised the model was by the hidden letters, averaged per row. You can backpropagate through it.</td></tr>
<tr><td><code>sample</code></td><td>Fills in the hidden letters, one at a time in random order or several at once, and never touches the visible ones. It keeps no gradients.</td></tr></tbody></table></div></details>
<details><summary>If you try REINFORCE</summary><p>A reply is written by revealing letters in a random order, and the finished text doesn’t tell you which order. Record what was visible at every step and replay it exactly when you compute the log probabilities. In our own trial a version that pushed bad drafts down <a href="bytes.html#permanent">wrecked the model</a> in one round, so subtract a baseline and watch the habit score.</p></details>
<details><summary>If you send gradients straight into the student</summary><p>Do this only after the detached version works. Two things cut the path: the lookup from a letter to its embedding, and the sampler. Feed the scorer a weighted mix of letter embeddings, or use a straight-through estimate, and keep the visible letters fixed. Check the gradient against small numerical changes on a tiny example first.</p></details>
<details><summary>Which version of the model?</summary><p>Use revision <a href="{REPO}/tree/{REV}"><code>{REV[:7]}</code></a>, which everything on this page was run with. Some later experiments on <a href="bytes.html#unet">the small model’s page</a> used a newer network that isn’t in that revision, so their saved weights won’t load into it.</p></details></section>

<footer class="foot"><a href="pdd.html">The PDD proposal</a><a href="bytes.html">What the small model has taught us</a><a href="explorer.html#pdd">Lab notebook</a><a href="{REPO}">Code</a></footer>"""
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Byte-scale PDD research proposal · Diffuse Dream</title>
<meta name="description" content="A laptop-sized research project: teach a tiny byte model to follow requests, from grades, corrections or an editor’s full opinion, and measure what each lesson costs.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap">
<style>{CSS}{STYLE}{SITE_NAV_CSS}</style></head><body><div class="wrap">
{site_nav("pdd")}
{body}
</div><script>const open=()=>{{const t=location.hash&&document.getElementById(location.hash.slice(1));if(!t)return;const d=t.closest("details");if(d)d.open=true;t.scrollIntoView()}};open();addEventListener("hashchange",open)</script></body></html>
"""
    (ROOT / "docs/pdd-project.html").write_text(page)
    print("wrote docs/pdd-project.html", len(page))


if __name__ == "__main__":
    main()
