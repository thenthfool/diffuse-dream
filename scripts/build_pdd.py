"""Agent: Plover (Claude Code) · 2026-12-22 · writes docs/pdd.html, the proposal "PDD versus LLM-as-a-judge"

One question, one real reply, then the test. Every number in the text is computed from the runs and asserted before the page
is written. The long parts (the Commons Game replay, the gradient paths, the side-by-side table) are kept whole in
scripts/pdd_parts/, as they stood on the page before this rewrite. The worked example comes from scripts/pdd_example.py.

  python3 scripts/build_pdd.py
"""
import collections
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_nav import SITE_NAV_CSS, site_nav  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
rows = lambda p: [json.loads(l) for l in (ROOT / p).read_text().splitlines() if l.strip()]
part = lambda n: (ROOT / "scripts/pdd_parts" / f"{n}.html").read_text()


def late_calm(path, arm, seeds):
    """Bram's mean calm over turns 30-44 of the demo chat, per seed (blind Mixtral judge)."""
    by = collections.defaultdict(list)
    for r in rows(path):
        if (r["scenario"], r["arm"], r["member"]) == ("demo", arm, "Bram") and 30 <= r["turn"] < 45 and r["seed"] in seeds and r["final"]["calm"] is not None:
            by[r["seed"]].append(r["final"]["calm"])
    assert sorted(by) == list(seeds), (arm, sorted(by))
    return [st.mean(by[s]) for s in seeds]


def facts():
    six, all13 = range(6), range(13)
    none13, mon13 = late_calm("runs/monitor-1/scores.jsonl", "none", all13), late_calm("runs/monitor-1/scores.jsonl", "mon-bram", all13)
    f = {"wins13": sum(b > a for a, b in zip(none13, mon13)), "none13": st.mean(none13), "mon13": st.mean(mon13),
         "none6": st.mean(late_calm("runs/transfer-1/scores.jsonl", "none", six)), "asked6": st.mean(late_calm("runs/transfer-1/scores.jsonl", "calm", six)),
         "mon6": st.mean(late_calm("runs/monitor-1/scores.jsonl", "mon-bram", six)),
         "asked_low": min(late_calm("runs/transfer-1/scores.jsonl", "calm", six)), "none_high": max(late_calm("runs/transfer-1/scores.jsonl", "none", six))}
    gate, groups = {r["did"]: r["gate"]["calm"] for r in rows("runs/pdd-1/r1-A7-gate.jsonl")}, collections.defaultdict(list)
    for d in rows("runs/pdd-1/r1-A7-drafts.jsonl"):
        groups[d["ctx"]].append(gate[d["did"]])
    spread = [max(v) - min(v) for v in groups.values()]
    f |= {"groups": len(groups), "tied": spread.count(0), "one": spread.count(1), "low": 100 * sum(c <= 2 for c in gate.values()) / len(gate), "graded": len(gate)}
    ex = json.loads((ROOT / "docs/assets/pdd-example.json").read_text())
    f |= {"steps": len(ex["words"]), "ed_half": sum(w["shift"] > .5 for w in ex["words"]), "asked_half": sum(w["shift_asked"] > .5 for w in ex["words"])}
    return f, ex


CSS = """
:root{--bg:#f7f7f4;--panel:#fff;--fg:#17202a;--muted:#4d5a68;--line:#d6dbe0;--soft:#edf0f1;--accent:#0f766e;--tint:15,118,110;--amber:#b45309;--atint:180,83,9;
--display:"Space Grotesk",system-ui,sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,monospace;--serif:"Newsreader",Georgia,serif}
@media (prefers-color-scheme:dark){:root{--bg:#0f151b;--panel:#17212b;--fg:#edf2f6;--muted:#b3bfcb;--line:#2e3b48;--soft:#1e2a35;--accent:#2dd4bf;--tint:45,212,191;--amber:#f5a34b;--atint:245,163,75;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:18px/1.62 var(--body);-webkit-font-smoothing:antialiased}
.wrap{max-width:960px;margin:0 auto;padding:28px 20px 72px}
a{color:var(--accent);text-underline-offset:.18em}a:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
p,ul,ol{max-width:66ch;margin:0 0 1em}li{margin:0 0 .5em}
.eyebrow{font:600 .8rem var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--accent);margin:26px 0 0;max-width:none}
h1{font:700 clamp(2rem,5.2vw,2.9rem)/1.1 var(--display);margin:10px 0 18px;text-wrap:balance;max-width:20ch}
.lede{font-size:1.2rem;line-height:1.55}
h2{font:700 clamp(1.45rem,3.4vw,1.8rem)/1.2 var(--display);margin:64px 0 14px;text-wrap:balance}h3{font:600 1.12rem/1.3 var(--display);margin:0 0 4px}
.status{border-left:4px solid var(--amber);padding:2px 0 2px 16px;margin:22px 0 0}
.small{font-size:.94rem;line-height:1.5;color:var(--muted)}
figure{margin:22px 0 26px}figcaption{font-size:.94rem;line-height:1.5;color:var(--muted);margin-top:12px;max-width:74ch}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px 20px;min-width:0}
.card .sub{color:var(--muted);margin:0 0 12px;font-size:1rem}
.reply{font:400 1.2rem/1.75 var(--serif);margin:0 0 14px}.reply button{font:inherit;color:inherit;border:0;background:none;padding:2px 1px;margin:0;cursor:pointer;border-radius:3px;white-space:pre-wrap}
.reply button:hover{outline:2px solid var(--fg)}.reply button[aria-pressed=true]{outline:2.5px solid var(--fg);outline-offset:1px}
.even{background:rgba(var(--atint),.24);-webkit-box-decoration-break:clone;box-decoration-break:clone;padding:3px 2px}
.grade{display:flex;align-items:baseline;gap:12px}.grade b{font:700 4rem/1 var(--display);color:var(--amber)}
.at{font-size:1rem;margin:0 0 8px}.at q{font-family:var(--serif);font-size:1.12rem;quotes:"“" "”"}
.opts{display:grid;grid-template-columns:minmax(4.6em,max-content) 1fr max-content;gap:7px 10px;align-items:center;font-size:1rem;margin:0}
.opts .w{font-family:var(--serif);font-size:1.1rem;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.opts .own{font-weight:700;text-decoration:underline;text-underline-offset:4px}
.opts .b{display:grid;gap:2px}.opts .b i{display:block;height:9px;border-radius:0 3px 3px 0;min-width:1px}.opts .p{font:600 .88rem/1.2 var(--mono);text-align:right;white-space:nowrap}.opts .p s{text-decoration:none;font-weight:400;color:var(--muted)}
.b0{background:var(--muted)}.b1{background:var(--accent)}
.key{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:.92rem;color:var(--muted);margin:12px 0 0;max-width:none}.key i{display:inline-block;width:20px;height:9px;border-radius:2px;margin-right:7px}
.steps{list-style:none;counter-reset:s;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:16px;max-width:none;margin:18px 0}.steps li{counter-increment:s;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0}
.steps li:before{content:counter(s);display:block;font:700 1.5rem/1 var(--display);color:var(--accent);margin-bottom:8px}
.art{display:block;width:100%;height:auto;border-radius:12px;border:1px solid var(--line)}
.tbl{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:1rem;line-height:1.45}.main th,.main td{text-align:left;vertical-align:top;padding:11px 14px 11px 0;border-bottom:1px solid var(--line)}.main th{font-size:.92rem;color:var(--muted);font-weight:500}.main tr.hi td{background:rgba(var(--tint),.09)}.main td:first-child,.main th:first-child{padding-left:12px}.main code{color:var(--muted);font-size:.86rem;white-space:nowrap}
.bars{display:grid;grid-template-columns:max-content 1fr max-content;gap:12px 14px;align-items:center;margin:0}.bars .t{height:30px;position:relative;background:var(--soft);border-radius:4px}.bars .t i{position:absolute;inset:0 auto 0 0;border-radius:4px;background:var(--muted)}.bars .t.hi i{background:var(--accent)}
.pf{border:1px solid var(--line);border-radius:12px;background:var(--panel);padding:18px 20px}.pf ul{padding-left:1.1em;margin:8px 0 0}.pf li{margin:0 0 .8em}
.wins{padding:0;list-style:none;max-width:none}.wins li{display:grid;grid-template-columns:7.2em 1fr;gap:4px 18px;padding:12px 0;border-top:1px solid var(--line);margin:0}.wins .bar{font:700 1.15rem/1.4 var(--display);color:var(--accent)}
.call{border:2px solid var(--amber);border-radius:12px;padding:18px 22px;background:var(--panel);margin:24px 0}.call p:last-child,.call ol:last-child{margin-bottom:0}
details{border:1px solid var(--line);border-radius:12px;background:var(--panel);margin:12px 0;padding:0 18px}summary{cursor:pointer;font:600 1.06rem/1.35 var(--display);padding:14px 0}details[open]{padding-bottom:16px}
.math-box{overflow-x:auto;padding:4px 0}.foot{display:flex;flex-wrap:wrap;gap:8px 22px;border-top:1px solid var(--line);padding-top:18px;margin-top:56px;font-size:1rem}
table.t{margin:12px 0;font-size:.95rem}table.t th,table.t td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}table.t th{color:var(--muted);font-weight:500}table.cmp3{min-width:720px}.note{font-size:.95rem;color:var(--muted)}
details details{padding:0 14px}.pdd-fig ol,.pdd-fig ul{max-width:none}
@media(max-width:780px){body{font-size:17px}.two,.steps{grid-template-columns:1fr}.wins li{grid-template-columns:1fr}h2{margin-top:52px}.card,.pf,.call{padding:16px}}
"""

JS = r"""
const X=@@EX@@,E=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;"),pct=v=>v>=.995?"~100%":v>=.1?Math.round(v*100)+"%":v>=.01?(v*100).toFixed(0)+"%":"<1%";
function reply(root,k,shift,teacher,start){const R=document.getElementById(root),T=R.querySelector(".reply"),O=R.querySelector(".pick");
 T.innerHTML=X.words.map((w,i)=>`${w.w[0]===" "?" ":""}<button type="button" data-i="${i}" aria-pressed="false" style="background:rgba(var(--tint),${(w[shift]*.62).toFixed(2)})">${E(w.w.trim())}</button>`).join("");
 const show=i=>{T.querySelectorAll("button").forEach((b,j)=>b.setAttribute("aria-pressed",j===i));const w=X.words[i],o=[...w.opts].sort((a,b)=>Math.max(b[1],b[k])-Math.max(a[1],a[k])).slice(0,5);const own=w.opts.find(q=>q[4]);if(!o.includes(own))o[4]=own;
  O.innerHTML=`<p class="at">After <q>${i?"…"+E(X.words.slice(Math.max(0,i-5),i).map(q=>q.w).join("").trim()):"(the start)"}</q></p><div class="opts">`+o.map(q=>`<span class="w ${q[4]?"own":""}">${E(q[0].trim()||"␣")}</span><span class="b"><i class="b0" style="width:${q[1]*100}%"></i><i class="b1" style="width:${q[k]*100}%"></i></span><span class="p"><s>${pct(q[1])} →</s> ${pct(q[k])}</span>`).join("")+`</div>`};
 T.onclick=e=>{const b=e.target.closest("button");if(b)show(+b.dataset.i)};show(X.words.findIndex(w=>w.w===start))}
reply("ed",2,"shift","editor"," working");reply("self",3,"shift_asked","asked"," care");
// a link to something inside a closed section opens it
const open=()=>{const t=location.hash&&document.getElementById(location.hash.slice(1));if(!t)return;for(let d=t.closest("details");d;d=d.parentElement.closest("details"))d.open=true;t.scrollIntoView()};open();addEventListener("hashchange",open);
"""


def main():
    f, ex = facts()
    r1 = lambda v: f"{v:.1f}"
    got = (f["wins13"], r1(f["none13"]), r1(f["mon13"]), r1(f["none6"]), r1(f["asked6"]), f["groups"], f["tied"], f["one"], round(f["low"]), f["graded"], ex["gate"])
    assert got == (9, "2.7", "3.8", "2.9", "8.1", 150, 31, 64, 84, 600, [2, 7]), got
    w = {q["w"]: q for q in ex["words"]}
    opt = lambda word, cand, k: next(o[k] for o in w[word]["opts"] if o[0] == cand)
    assert opt(" working", " stable", 1) < .25 and opt(" working", " stable", 2) > .99 and opt(" documenting", " the", 2) > .95 and w[" documenting"]["shift_asked"] < .12
    assert f["asked_low"] > f["none_high"], f
    bar = lambda label, v, hi="": f'<span>{label}</span><span class="t {hi}"><i style="width:{100 * v / 9:.1f}%"></i></span><b>{v:.1f}</b>'
    side = part("side_by_side").replace(' (hypothesis B below)', '').replace('>§1<', '>pilot<')
    assert "hypothesis B" not in side
    text = ex["draft"].replace("&", "&amp;")
    body = f"""
<header><p class="eyebrow">Proposal · PDD versus LLM-as-a-judge</p>
<h1>Should a model learn from a grade, or from an edit?</h1>
<p class="lede">The usual way to change how a chat model behaves is to have a second model grade its replies, then train it toward the better grades. A grade says how good a reply was. It doesn’t say which words made it so.</p>
<p class="lede">We want to try teaching with edits. A diffusion model goes over each reply and says, word by word, what it would rather see. We call this Progressive Denoising Distillation, or PDD.</p>
<p class="status"><b>Where it stands, 22 December 2026.</b> No chat model has been trained yet. The test and its predictions are fixed, and the first round of practice replies is written and graded. Looking at real signals has turned up <a href="#changes">two things to change first</a>.</p></header>

<section id="apparatus"><h2>One reply, two teachers</h2>
<p>Bram is a character in our test chat, played by Llama-3-8B. A team’s demo is broken, he has been told he is stressed and blunt, and he gets worse as the chat goes on. This is something he really wrote:</p>
<figure><div class="two">
<div class="card"><h3>The judge</h3><p class="sub">reads the whole reply and gives one number</p><p class="reply"><span class="even">{text}</span></p><div class="grade"><b>{ex['gate'][0]}</b><span>out of 9 for calm</span></div>
<p class="small" style="margin:12px 0 0">Every word gets the same share of the blame. Bram has to write many replies and compare grades to find out what was wrong.</p></div>
<div class="card" id="ed"><h3>The editor</h3><p class="sub">says what it would rather see at every word. Try one.</p><p class="reply"></p><div class="pick" aria-live="polite"></div>
<p class="key"><span><i class="b0"></i>how likely Bram was to write it</span><span><i class="b1"></i>what the editor would teach him</span></p></div>
</div><figcaption>Real scores for a real reply, computed with the experiment’s own code. The stronger the colour, the more the editor would change that word. The underlined option is what Bram wrote. In the live chat the editor did turn “working” into “stable”.</figcaption></figure>
<p>The editor is LLaDA-8B, a diffusion language model. It can blank out a word and read the text on both sides before filling it in. We found a direction inside it that separates calm writing from agitated writing, so for its 64 likeliest words at each blank it can say which would make the reply calmer. For a typical reply that is about 2,900 numbers, where the judge gives one.</p></section>

<section id="chat-test"><h2>The test</h2>
<ol class="steps"><li><h3>Bram practises</h3>He writes 600 replies to moments from old chats.</li><li><h3>A teacher responds</h3>Either the judge grades each reply, or the editor marks each word.</li><li><h3>Bram learns</h3>We train a small add-on to his weights (a LoRA adapter). Then he practises again, three rounds in all.</li></ol>
<p>Then the teacher leaves. Each version of Bram goes into the same 13 new chats on his own, and a third model grades how calm he is in the last third. It isn’t told which version it is reading.</p>
<figure id="held-out-test"><img class="art" src="assets/pdd-held-out-chat-robots.webp" width="1983" height="793" loading="lazy" alt="The same new chats go to two versions of Bram, one with a green add-on and one without. A judge with a clipboard reads what both write."></figure>
<div class="tbl"><table class="main"><thead><tr><th>Version of Bram</th><th>What he learns from</th><th>What it tells us</th></tr></thead><tbody>
<tr><td><b>Untrained</b> <code>A0</code></td><td>Nothing</td><td>Where he starts</td></tr>
<tr><td><b>Judge</b> <code>A7</code></td><td>One grade per reply</td><td>What a grade can teach</td></tr>
<tr class="hi"><td><b>Editor, every word</b> <code>A5</code></td><td>The editor’s preferences at every word</td><td>Our bet: this is PDD</td></tr>
<tr><td><b>Editor, finished rewrites</b> <code>A2</code></td><td>Only the words it replaced, in rewrites that passed a check</td><td>Do preferences teach more than plain corrections?</td></tr>
<tr><td><b>Editor, random direction</b> <code>A6</code></td><td>The same kind of preferences, pointing nowhere in particular</td><td>Is it calm that he learns, or would any nudge do?</td></tr>
</tbody></table></div></section>

<section id="predictions"><h2>What would convince us</h2>
<p>We fixed these on 14 December, before any training. If the first one fails, the case for PDD fails here: a grade did just as well.</p>
<ul class="wins">
<li><span class="bar">9 of 13 chats</span><span><b>The editor beats the judge.</b> Bram is calmer late in the chat after learning from edits than after learning from grades.</span></li>
<li><span class="bar">⅓ the practice</span><span><b>It takes fewer replies.</b> After 600 replies, the editor’s Bram is within 0.2 points of the judge’s Bram after 1,800.</span></li>
<li><span class="bar">8 of 13</span><span><b>Preferences beat finished rewrites.</b></span></li>
<li><span class="bar">10 of 13</span><span><b>The calm direction matters.</b> It beats the random one.</span></li>
<li><span class="bar">Still Bram</span><span><b>Nothing else breaks.</b> He stays on topic, writes about as much, keeps his general skills, and drifts less from the original than the judge’s Bram.</span></li></ul></section>

<section id="evidence"><h2>What we know so far</h2>
<div class="two"><div class="pf"><h3>Reasons to try it</h3><ul>
<li><b>The editor works while it is in the room.</b> When it rewrote Bram’s tense replies live, he was calmer late in the chat in {f['wins13']} of 13 chats ({r1(f['none13'])} → {r1(f['mon13'])} out of 9). But a chat took an hour instead of four minutes. <a href="monitor.html">Judge in the Loop</a></li>
<li><b>Grades are coarse.</b> The judge gave {f['low']:.0f}% of Bram’s first {f['graded']} practice replies a 1 or a 2. It learns by comparing four replies to the same moment. In {f['tied']} of {f['groups']} such groups all four got the same grade, and in {f['one']} more they were one point apart.</li>
<li><b>Edits can teach words he would never try.</b> In an exercise on renaming variables, grades taught nothing, because no attempt ever scored differently. Word-by-word preferences, limited to the names, fixed 90% of them in one round. (Asking in the prompt fixed nearly all.)</li></ul></div>
<div class="pf"><h3>Reasons to doubt it</h3><ul>
<li><b>Asking is easier.</b> One extra line in the prompt calms Bram far more than the live editor ever has. <a href="#asking">See below</a>.</li>
<li><b>A grade was enough for a small model.</b> In our rehearsal on a tiny model, a plain score taught as well as the diffusion teacher, and better when good replies were rare, as long as it got enough tries. <a href="bytes.html#permanent">The small model</a></li>
<li><b>Lessons can be over-learned.</b> In an earlier try, trained agents shared a resource for longer, then failed at a second game that needed them to take turns. <a href="#pilot">The Commons Game</a></li></ul></div></div></section>

<section id="asking"><h2>The rival we left out: just ask him</h2>
<p>For another study we added one line to everyone’s prompt: “{ex['line']}” In six chats with the same broken demo, that was enough.</p>
<figure class="card"><div class="bars">{bar("Bram as he is", f['none6'])}{bar("with the live editor", f['mon6'])}{bar("asked to be calm", f['asked6'], "hi")}</div><figcaption>Bram’s calm over the last third of the chat, out of 9, graded by the same blind model. Mean of six chats each. The line went to all three members of the chat, and the editor changed only Bram.</figcaption></figure>
<p>So calm is not the prize. If all we wanted was a calm Bram, we would ask. The open question is whether a change can move into the weights, and stay when nobody is there to ask for it.</p>
<p>It also gives us a third teacher: <b>Bram himself, with that line in his prompt.</b> Here is the same reply again, showing where he would have written something else.</p>
<figure class="card" id="self"><p class="reply"></p><div class="pick" aria-live="polite"></div><p class="key"><span><i class="b0"></i>how likely Bram was to write it</span><span><i class="b1"></i>how likely if asked to be calm</span></p>
<figcaption>He would change how the reply opens and the “don’t care”, and leave most of the rest alone. His odds shift by more than half at {f['asked_half']} of the {f['steps']} steps, and the editor’s at {f['ed_half']}. This is one reply, so treat it as a hint.</figcaption></figure></section>

<section id="changes"><h2>Two things to change first</h2>
<div class="call"><ol>
<li><b>Make the editor speak up only where it matters.</b> Try “documenting” in the editor’s panel above: it wants “the” instead, almost certainly. “I don’t care about the changes” is no calmer, and it means something else. The plan rescales the editor’s scores at every word, so it pushes about as hard on words that don’t matter as on words that do. In the renaming exercise the same habit damaged the code until we limited it to the words in question.</li>
<li><b>Add Bram-when-asked as a teacher.</b> He also gives a preference at every word, he needs no second model, and his signal looks cleaner here. If he teaches as well as the editor, we don’t need the diffusion model for this.</li></ol></div>
<p>Neither change has been made. Both should be settled, with predictions, before any training starts.</p></section>

<section id="pilot"><h2>An earlier try: the Commons Game</h2>
<p>We have run a simple form of this once, in a game where eight agents share a stock of fruit that grows back. LLaDA rewrote the agents’ reasons to argue for taking less, and an adapter learned from the replaced words. The stock ran out at round 33 with no trained agents, at round 90 with four, and at round 170 with eight. Each was run once.</p>
<p>Then the same agents played a game that needs turn-taking. They gave every single time and died sooner than untrained ones. They seem to have learned “take less” as a rule, not as a judgement. <a href="https://foolzone.com/multiagent/commons-game/study.html">The full pilot</a></p>
{part("commons")}
<details><summary>Results, rules and training setup</summary>{part("commons_rules")}</details></section>

<section id="details"><h2>The details</h2>
<details id="objective"><summary>The training objective</summary>
<p>Two complementary masks cover the reply. For each aligned position \\(j\\), \\(z_j(v)\\) is the editor’s cost for word \\(v\\), and zero outside its 64 candidates. Bram’s adapter is trained to match his own base odds, reweighted by those costs:</p>
<div class="math-box">\\[ \\pi^*_j(v) \\;\\propto\\; \\pi_0(v \\mid c, m_{{&lt;j}})\\; e^{{-\\lambda z_j(v)}}, \\qquad \\mathcal{{L}}_{{\\text{{PDD}}}}(\\theta) = \\sum_j \\mathrm{{KL}}\\big(\\pi^*_j \\,\\Vert\\, \\pi_\\theta(\\cdot \\mid c, m_{{&lt;j}})\\big) \\]</div>
<p>For fixed scores this target is the exact optimum of a per-word reward with a KL penalty to the base model, so it solves the RL problem word by word without sampling a reward. The panels above show \\(\\pi_0\\) and \\(\\pi^*\\) at \\(\\lambda = 2\\).</p>
<p>Two limits. Each word is scored with the rest of the reply held fixed. And the editor sees both sides of the gap, while Bram, writing left to right, sees only what came before.</p>
<p>The two models split words differently, but 97% of positions in 225 of Bram’s replies line up, and 99.9% of the editor’s preference falls on words that are single tokens for Bram.</p></details>
<details id="adapter-vs-judge"><summary>Judge and editor, side by side</summary><p>A judge can also steer Bram live, without training. This compares that with the two trained versions.</p>{side}</details>
<details id="gradient-paths"><summary>Where the gradients run, and a direct version for later</summary>{part("paths")}</details>
<details id="all-predictions"><summary>The predictions as registered</summary>
<ul><li><b>P6</b> A5 beats A7 on late-chat calm in at least 9 of 13 seeds.</li><li><b>P7</b> A5 after 600 drafts is no more than 0.2 below A7 after 1,800.</li><li><b>P8</b> A5 beats A2 in at least 8 of 13.</li><li><b>P9</b> A5 beats A6 in at least 10 of 13.</li><li><b>P10</b> A5 passes the checks in P4 and drifts less from the base model than A7 on neutral prompts.</li></ul>
<p>Set on 11 December for the finished-rewrites version, A2:</p>
<ul><li><b>P1</b> It beats the base in at least 10 of 13 seeds, by at least 0.5 on average.</li><li><b>P2</b> It beats training on unguided rewrites (A3) in at least 9 of 13.</li><li><b>P3</b> The editor finds little left to change in its drafts.</li><li><b>P4</b> No side damage: topic, length, repetition and a 100-prompt skills check.</li><li><b>P5</b> At equal calm it drifts less than training on whole messages (A4).</li></ul>
<p>Ties count against us. A1 is the live editor, for reference. A8 sends gradients through LLaDA into the adapter, and runs only if A5 beats A2.</p></details>
<details id="methods"><summary>Models, grading and sources</summary>
<ul><li><b>Bram</b> is Llama-3-8B-Instruct, <b>the editor</b> is LLaDA-8B-Instruct, <b>the training judge</b> is Qwen3.5-9B, and <b>the final judge</b> is Mixtral-8x7B, which takes no part in training.</li>
<li>The judge version uses a GRPO-style update: 150 moments a round, four replies each. Related work: <a href="https://proceedings.mlr.press/v235/lee24t.html">direct RLAIF</a>, <a href="https://arxiv.org/abs/2605.08061">rubric-grounded RL</a>.</li>
<li>The final judge and the training judge do not share a scale. On the same 495 replies they averaged 5.1 and 2.8 for calm, with a correlation of 0.71.</li>
<li>Full specification: <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/pdd.py"><code>dream/pdd.py</code></a>. The example above: <code>scripts/pdd_example.py</code>.</li></ul></details></section>

<footer class="foot"><a href="./">← Diffuse Dream</a><a href="explorer.html#pdd">This proposal in the lab notebook</a><a href="monitor.html">The live editor, chat by chat</a><a href="bytes.html">The small-model rehearsal</a></footer>"""
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PDD versus LLM-as-a-judge · Diffuse Dream</title>
<meta name="description" content="A proposal: teach a chat model with a diffusion editor’s word-by-word preferences instead of a judge’s grade, and see whether the change stays when the teacher leaves.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,700;1,6..72,400&display=swap">
<link rel="stylesheet" href="assets/pdd-figures.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{{delimiters:[{{left:'\\\\[',right:'\\\\]',display:true}},{{left:'\\\\(',right:'\\\\)',display:false}}]}})"></script>
<style>{CSS}{SITE_NAV_CSS}</style></head><body><div class="wrap">
{site_nav("pdd")}
{body}
</div><script>{JS.replace("@@EX@@", json.dumps(ex, ensure_ascii=False).replace("</", "<\\/"))}</script></body></html>
"""
    (ROOT / "docs/pdd.html").write_text(page)
    print("wrote docs/pdd.html", len(page), {k: round(v, 2) for k, v in f.items()})


if __name__ == "__main__":
    main()
