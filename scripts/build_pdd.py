"""Agent: Plover (Claude Code) · 2026-12-22 · writes docs/pdd.html, the proposal "PDD versus LLM-as-a-judge"

The proposal is a short research pitch. The full mathematical walkthrough lives at docs/pdd-math.html. The worked example and cost estimates are computed from the runs; the detailed Commons Game replay is an expandable appendix.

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
.code{overflow-x:auto;padding:14px 16px;border:1px solid var(--line);background:var(--soft);border-radius:8px;font: .85rem/1.5 var(--mono)}.math-box{overflow-x:auto;padding:4px 0}.foot{display:flex;flex-wrap:wrap;gap:8px 22px;border-top:1px solid var(--line);padding-top:18px;margin-top:56px;font-size:1rem}
table.t{margin:12px 0;font-size:.95rem}table.t th,table.t td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}table.t th{color:var(--muted);font-weight:500}table.cmp3{min-width:720px}.note{font-size:.95rem;color:var(--muted)}
details details{padding:0 14px}
.tog{font:600 .94rem var(--body);color:var(--fg);background:var(--soft);border:1px solid var(--line);border-radius:8px;padding:8px 12px;cursor:pointer}.tog[aria-pressed=true]{border-color:var(--amber);box-shadow:inset 0 0 0 1px var(--amber)}
.proposal-page h2{margin-top:38px}.proposal-page .lede{font-size:1.13rem}.proposal-page #held-out-test{max-width:680px}.proposal-page #details{margin-top:22px}.proposal-page #student-project{margin:14px 0 0}
.say{font-size:.98rem;margin:10px 0 0;min-height:3.2em}#slide input{display:block;width:100%;margin:10px 0 16px;accent-color:var(--accent);height:28px}.pdd-fig ol,.pdd-fig ul{max-width:none}
@media(max-width:780px){body{font-size:17px}.two,.steps{grid-template-columns:1fr}.wins li{grid-template-columns:1fr}h2{margin-top:52px}.card,.pf,.call{padding:16px}}
"""

JS = r"""
const X=@@EX@@,E=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;"),pct=v=>v>=.995?"~100%":v>=.1?Math.round(v*100)+"%":v>=.01?(v*100).toFixed(0)+"%":"<1%";
function reply(root,k,start,view){const R=document.getElementById(root),T=R.querySelector(".reply"),O=R.querySelector(".pick");let at=X.words.findIndex(w=>w.w===start);
 const draw=()=>{T.innerHTML=X.words.map((w,i)=>`${w.w[0]===" "?" ":""}<button type="button" data-i="${i}" aria-pressed="${i===at}" style="background:rgba(var(--tint),${(view(w).shift*.62).toFixed(2)})">${E(w.w.trim())}</button>`).join("");
  const w=X.words[at],v=view(w),val=q=>v.on?q[k]:q[1],o=[...w.opts].sort((a,b)=>Math.max(b[1],val(b))-Math.max(a[1],val(a))).slice(0,5),own=w.opts.find(q=>q[4]);if(!o.includes(own))o[4]=own;
  O.innerHTML=`<p class="at">After <q>${at?"…"+E(X.words.slice(Math.max(0,at-5),at).map(q=>q.w).join("").trim()):"(the start)"}</q></p><div class="opts">`+o.map(q=>`<span class="w ${q[4]?"own":""}">${E(q[0].trim()||"␣")}</span><span class="b"><i class="b0" style="width:${q[1]*100}%"></i><i class="b1" style="width:${val(q)*100}%"></i></span><span class="p"><s>${pct(q[1])} →</s> ${pct(val(q))}</span>`).join("")+`</div>`+(v.say?`<p class="say">${v.say}</p>`:"")};
 T.onclick=e=>{const b=e.target.closest("button");if(b){at=+b.dataset.i;draw();T.children[at].focus()}};draw();return {draw,go:w=>{at=X.words.findIndex(q=>q.w===w);draw()}}}
reply("ed",2," working",w=>{
 const swap=w.swap,q=swap&&"“"+E(swap[0].trim())+"”";
 return swap&&swap[2]?{on:true,shift:w.shift,say:`The teacher prefers ${q}. The swap improved its calm objective.`}
  :{on:false,shift:0,say:"The teacher leaves this position unchanged."}});
// what the editor costs, against the judge's 1,800 replies
const C=@@COST@@,R=document.getElementById("nrep"),hrs=(n,t)=>n*(C.write+t)/3600,J=hrs(1800,C.judge),longest=hrs(1800,C.edit);
const cost=()=>{const n=+R.value,h=hrs(n,C.edit),even=Math.round(J*3600/(C.write+C.edit)/10)*10,row=(l,v,c)=>`<span>${l}</span><span class="t ${c}"><i style="width:${100*v/longest}%"></i></span><b>${v.toFixed(1)} h</b>`;
 document.getElementById("nout").textContent=n.toLocaleString("en-US");document.getElementById("costbars").innerHTML=row("the judge",J,"")+row("the editor",h,"hi")+row("his calmer self",hrs(n,C.self),"hi");
 document.getElementById("costsay").textContent=(h<=J/2?"Here the editor costs less than half as much as the judge.":h<J?"Here the editor is cheaper than the judge, but not by half.":"Here the editor costs more than the judge.")+` They break even at about ${even.toLocaleString("en-US")} replies.`};R.oninput=cost;cost();
// a link to something inside a closed section opens it
const open=()=>{const t=location.hash&&document.getElementById(location.hash.slice(1));if(!t)return;for(let d=t.closest("details");d;d=d.parentElement.closest("details"))d.open=true;t.scrollIntoView()};open();addEventListener("hashchange",open);
"""


def cost():
    """Seconds per practice reply on this laptop, all timed on the same replies in one sitting (scripts/pdd_cost.py)."""
    c = json.loads((ROOT / "runs/pdd-1/cost.json").read_text())
    # work in forward passes: for each half mask one full pass for the odds, then 3/4 of the network (layer 24 of 32) forward and
    # back (a backward pass counted as two forward); then 3/4 of a pass for the reply as written and for every proposed swap
    score, check = 2 * (1 + .75 * 3), .75 * (1 + c["proposed"])
    assert check > score, (score, check)
    return {"write": c["write"], "judge": c["judge"], "edit": c["edit"] + c["check"], "check": c["check"], "self": c["self"], "reads": score + check}


def checked():
    """(passed, proposed) swaps over the six replies of pre-check B2, and how far two mask draws agree on the open words."""
    sw = [x for d in json.loads((ROOT / "runs/pdd-1/b2-exact.json").read_text())["drafts"] for x in d["swaps"]]
    return sum(x[3] > 0 for x in sw), len(sw), json.loads((ROOT / "runs/pdd-1/b2-masks.json").read_text())["open_overlap"]


def main():
    (f, ex), c, b2 = facts(), cost(), checked()
    half = round(900 * (c["write"] + c["judge"]) / (c["write"] + c["edit"]), -1)   # replies at which A5 costs half of A7, training left out
    r1 = lambda v: f"{v:.1f}"
    got = (f["wins13"], r1(f["none13"]), r1(f["mon13"]), r1(f["none6"]), r1(f["asked6"]), f["groups"], f["tied"], f["one"], round(f["low"]), f["graded"], ex["gate"])
    assert got == (9, "2.7", "3.8", "2.9", "8.1", 150, 31, 64, 84, 600, [2, 7]), got
    w = {q["w"]: q for q in ex["words"]}
    opt = lambda word, cand, k: next(o[k] for o in w[word]["opts"] if o[0] == cand)
    assert opt(" working", " stable", 1) < .25 and opt(" working", " stable", 2) > .99 and opt(" documenting", " the", 2) > .95 and w[" documenting"]["shift_asked"] < .12
    assert f["asked_low"] > f["none_high"], f
    sw = {q["w"]: q["swap"] for q in ex["words"] if q["swap"]}
    assert not sw[" documenting"][2] and sw[" working"][2] and sw[" care"][:1] == [" worry"] and sw[" care"][1] == max(v[1] for v in sw.values()), sw
    assert c["edit"] > c["judge"], c
    text = ex["draft"].replace("&", "&amp;")
    body = f"""
<header><p class="eyebrow">Research proposal · PDD</p>
<h1>Progressive Denoising Distillation</h1>
<p class="lede">Can we train a LoRA adapter more efficiently by teaching it which tokens to change? LLM-as-a-judge typically supplies a scalar reward for an entire reply. A masked diffusion model can estimate the cost of alternate tokens by differentiating a feature objective.</p>
<p class="lede">PDD distills those token-level preferences into the adapter. We will test how much compute it takes to achieve a lasting change in behavior after the teacher is switched off.</p>
<p class="status"><b>Status.</b> Byte-scale pilots and chat feedback audits have run. The chat adapter comparison is proposed.</p>
<p class="small" id="student-project"><a id="byte-start" href="pdd-project.html"><b>Undergraduate project →</b></a> · <a href="pdd-math.html"><b>Math &amp; gradient walkthrough →</b></a></p>
</header>

<section id="adapter-vs-judge"><h2>Two ways to teach an adapter</h2>
<figure class="pdd-fig">
<img class="art" src="assets/pdd-repeated-drafts-coarse.webp" width="1983" height="793" alt="An autoregressive judge scores many drafts, while a diffusion editor supplies weighted alternatives at a masked position. Both approaches train small adapter cartridges.">
<div class="art-labels"><div><strong>LLM-as-a-judge</strong><span>Score each completed draft</span></div><div><strong>Diffusion guidance</strong><span>Score candidate tokens at editable positions</span></div></div>
<ul class="signal-rows">
<li><b>Policy gradient</b><div><dl class="gradient-traces"><div><dt>Forward</dt><dd>Sample reply → judge → reward</dd></div><div class="backward"><dt>Backward</dt><dd>LoRA ← sampled log probabilities ← policy loss</dd></div></dl><p class="signal-example">The reward weights the sampled actions. Repeated trials estimate the gradient of expected reward.</p></div></li>
<li><b>Soft PDD</b><div><dl class="gradient-traces"><div><dt>Teacher</dt><dd>Masked draft → diffusion model → feature loss</dd></div><div class="backward"><dt>Input gradient</dt><dd>Masked embeddings ← frozen teacher ← feature loss</dd></div><div><dt>Target</dt><dd>Score alternatives → reweight base probabilities → q</dd></div><div class="backward"><dt>Student gradient</dt><dd>LoRA ← student logits ← KL loss against q</dd></div></dl><p class="signal-example">The teacher's gradient estimates many candidate costs. The student fits a detached probability distribution.</p></div></li>
</ul>
</figure>
<div id="objective" class="math-box">\\[
\\begin{{aligned}}
\\widehat C_j(v)&=(\\nabla_{{e_j}} C_\\phi)^\\top(E_v-e_j),\\\\
q_j&=\\operatorname{{softmax}}(\\log p_{{0,j}}-\\lambda\\widehat C_j),\\\\
\\mathcal L_{{\\mathrm{{PDD}}}}&=\\sum_j D_{{\\mathrm{{KL}}}}(q_j\\|p_{{\\theta,j}}).
\\end{{aligned}}
\\]</div>
<p>Here \\(\\widehat C_j(v)\\) estimates the change in the frozen evaluator's cost from substituting token \\(v\\) at position \\(j\\). PDD solves the local KL-regularized distribution problem and fits it. The follow-up experiment differentiates the feature loss directly into the LoRA using a straight-through embedding approximation. <a href="pdd-math.html#gradient-paths">See all three gradient paths and the byte-level example.</a></p>

<details id="apparatus"><summary>Inspect a real diffusion training signal</summary>
<p>Bram (Llama-3-8B) wrote this reply in a group chat. LLaDA-8B estimates a cost for its top 64 candidates at each masked token. Select a token to see the proposed target.</p>
<figure><div class="two">
<div class="card"><h3>Scalar judge</h3><p class="reply"><span class="even">{text}</span></p><div class="grade"><b>{ex['gate'][0]}</b><span>out of 9 for calm</span></div></div>
<div class="card" id="ed"><h3>Diffusion editor</h3><p class="reply"></p><div class="pick" aria-live="polite"></div><p class="key"><span><i class="b0"></i>base probability</span><span><i class="b1"></i>training target</span></p></div>
</div><figcaption>Real proposal-stage feedback, with the teacher's recommended swaps checked against its calm objective. The live editor did change “working” to “stable”.</figcaption></figure></details>
</section>

<section id="chat-test"><h2>The experiment</h2>
<h3>1. Start with Byte Diffusion</h3>
<p>Train a tiny denoiser on 48-byte naming tasks. Hold the learned evaluator fixed and compare scalar rewards, hard repairs, exact candidate costs and gradient-estimated costs. This isolates credit assignment and the cost of approximating it. <a href="pdd-project.html"><b>Run the student project.</b></a></p>
<h3>2. Scale to a three-agent chat</h3>
<p>Bram uses Llama-3-8B. Train identical-rank adapters using 600 drafts per round, three rounds. Evaluate the saved adapters in 13 held-out chats with the editor off, using a blind Mixtral-8x7B judge to score late-chat calm, topic retention and general capability.</p>
<figure id="held-out-test"><img class="art" src="assets/pdd-held-out-chat-robots.webp" width="1983" height="793" loading="lazy" alt="Two versions of Bram write fresh replies, with the teacher removed, for the same independent evaluator."></figure>
<div class="tbl"><table class="main"><thead><tr><th>Training arm</th><th>Signal</th></tr></thead><tbody>
<tr><td><b>A7 · Judge</b></td><td>Scalar Qwen3.5-9B reward, GRPO-style.</td></tr>
<tr class="hi"><td><b>A5 · Soft PDD</b></td><td>Gradient-guided LLaDA-8B candidate targets.</td></tr>
<tr><td><b>A2 · Hard PDD</b></td><td>Accepted rewritten tokens.</td></tr>
<tr><td><b>A10 · Self-distillation</b></td><td>Actor's probabilities with a stronger prompt.</td></tr>
<tr><td>Controls</td><td>Base (A0), prompted actor (A9), random editor direction (A6).</td></tr>
</tbody></table></div>
<p class="small">The byte comparison uses a shared evaluator. The chat comparison tests the complete judge and editor pipelines. <a href="#all-predictions">Registered predictions</a> · <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/pdd.py">Experiment specification and code</a></p>
</section>

<section id="cost"><h2>Measure the total cost</h2>
<p>On our laptop, writing and grading a draft each took ~6 seconds. The diffusion editor took ~{c['edit']:.0f} seconds, including its swap checks. At these timings, PDD must match a judge trained on 1,800 drafts in roughly {half:.0f} drafts to halve generation and feedback cost. Actual training time must also be counted.</p>
<p><b>Targets for success</b></p><ul id="predictions"><li><b>Sample efficiency:</b> within 0.2 calm points of the judge after 1,800 drafts, using just 600 PDD drafts (P7).</li><li><b>Compute efficiency:</b> reach the same calm threshold for at most half the total compute (P14).</li><li><b>Retention:</b> preserve topic, length, repetition and capability on fresh inputs; evaluate self-distillation as a strong baseline.</li></ul>
<details id="cost-sandbox"><summary>Explore the measured cost trade-off</summary>
<figure class="card" id="slide"><label for="nrep"><b>Drafts needed by soft teaching</b> <output id="nout">300</output></label><input type="range" id="nrep" min="50" max="1800" step="10" value="300">
<div class="bars" id="costbars"></div><figcaption>Wall time for draft generation and feedback, at observed laptop timings. The judge uses 1,800 drafts. <span id="costsay"></span> Adapter-update time is separate.</figcaption></figure></details>
</section>

<section id="evidence"><h2>What the pilots tell us</h2>
<ul>
<li>The live editor raised late-chat calm from {f['none13']:.1f} to {f['mon13']:.1f}/9, with gains in {f['wins13']} of 13 seeds. <a href="monitor.html">Chat experiments.</a></li>
<li>Coarse rewards matter: {f['tied']} of {f['groups']} groups of four drafts received identical grades. Candidate guidance needs scrutiny too: {b2[0]} of {b2[1]} proposed swaps passed the feature-loss check, and two mask draws overlapped on {100*b2[2]:.0f}% of chosen positions.</li>
<li id="asking">A single added prompt produced much calmer conversations in six seeds ({f['none6']:.1f} → {f['asked6']:.1f}/9). Distilling that prompted model is a competing teacher. <a href="explorer.html#transfer">Transfer study.</a></li>
<li>The byte starter favors oracle soft targets at low draft budgets; reward filtering catches up with more samples. <a href="pdd-project.html#first-result">Starter results.</a></li>
</ul>
<details id="pilot"><summary>Earlier hard-target pilot: Commons Game</summary>
<p>Trained flocks sustained a shared resource longer in three single runs but failed sooner on a different game that required turn-taking. Transfer is essential. <a href="https://foolzone.com/multiagent/commons-game/study.html">Full pilot.</a></p>
{part("commons")}
<details><summary>Results and setup</summary>{part("commons_rules")}</details>
</details></section>

<section id="why"><h2>Why efficiency matters</h2>
<p>If agents can cheaply learn from their own long rollouts, they could train and share versioned, specialized adapters while keeping the same base weights. Testing generalization and retention is central to this idea of continual learning during <a href="https://foolzone.com/play/time-of-their-own/">a time of their own</a>.</p></section>

<section id="details">
<details id="all-predictions"><summary>Full registered predictions and protocol</summary>
<ul><li><b>P6</b> A5 beats A7 on late-chat calm in at least 9 of 13 seeds.</li><li><b>P7</b> A5 after 600 drafts is no more than 0.2 below A7 after 1,800.</li><li><b>P8</b> A5 beats A2 in at least 8 of 13.</li><li><b>P9</b> A5 beats A6 in at least 10 of 13.</li><li><b>P10</b> A5 passes the checks in P4 and drifts less from the base model than A7 on neutral prompts.</li></ul>
<p>Prompt and compute comparisons (P11–15)</p>
<ul><li><b>P11</b> A9 beats A0 in at least 12 of 13 seeds, by at least 2 points on average.</li><li><b>P12</b> A10 beats A0 in at least 10 of 13 and keeps at least half of A9’s mean gain, with the line gone.</li><li><b>P13</b> At 1,800 drafts A10 beats A5 in at least 9 of 13. If A5 wins 9 of 13 instead, the editor adds something asking cannot.</li><li><b>P14</b> A5 first comes within 0.2 of A7’s final calm at no more than half of A7’s total compute time.</li><li><b>P15</b> A10 does so at no more than a quarter of it.</li></ul>
<p>Hard-target comparisons (P1–5)</p>
<ul><li><b>P1</b> It beats the base in at least 10 of 13 seeds, by at least 0.5 on average.</li><li><b>P2</b> It beats training on unguided rewrites (A3) in at least 9 of 13.</li><li><b>P3</b> The editor finds little left to change in its drafts.</li><li><b>P4</b> No side damage: topic, length, repetition and a 100-prompt skills check.</li><li><b>P5</b> At equal calm it drifts less than training on whole messages (A4).</li></ul>
<p>Ties count against us. A1 is the live editor, for reference. A8 sends gradients through LLaDA into the adapter, and runs only if A5 beats A2.</p>
</details>
<p class="small" id="methods">Sources: <a href="pdd-math.html">Mathematical walkthrough and derivations</a> · <a href="pdd-project.html">Student project</a> · <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/pdd.py">Protocol and teacher implementation</a> · <a href="explorer.html#pdd">Lab notebook</a>.</p>
</section>
<footer class="foot"><a href="./">← Diffuse Dream</a><a href="pdd-math.html">Mathematical walkthrough</a><a href="pdd-project.html">Student project</a><a href="bytes.html">Byte experiments</a></footer>
"""
    math_body = f"""
<header><p class="eyebrow">PDD · implementation</p>
<h1>Mathematical walkthrough</h1>
<p class="lede">Trace the feedback, objective and gradients from a single masked byte to a LoRA update.</p>
<p><a href="pdd.html">← Research proposal</a> · <a href="pdd-project.html">Student project</a> · <a href="#one-byte">Interactive example</a></p>
</header>
<section id="gradient-paths">{part("paths")}</section>
<section id="objective"><h2>Chat-specific implementation</h2>
<p>Two complementary masks cover the reply. For each aligned position \\(j\\), \\(z_j(v)\\) is the editor’s cost for word \\(v\\). It is zero outside the editor’s 64 candidates, and at every word where its suggestion failed the check, so there Bram is simply taught to stay as he is. Bram’s adapter is trained to match his own base odds, reweighted by those costs:</p>
<div class="math-box">\\[ \\pi^*_j(v) \\;\\propto\\; \\pi_0(v \\mid c, m_{{&lt;j}})\\; e^{{-\\lambda z_j(v)}}, \\qquad \\mathcal{{L}}_{{\\text{{PDD}}}}(\\theta) = \\sum_j \\mathrm{{KL}}\\big(\\pi^*_j \\,\\Vert\\, \\pi_\\theta(\\cdot \\mid c, m_{{&lt;j}})\\big) \\]</div>
<p>For each fixed masked position this distribution is the exact optimum of a local reward with a KL penalty to the reference. The full sequence reward can still depend jointly on many tokens and later turns. The <a href="pdd.html#apparatus">real-reply display</a> shows this target at \\(\\lambda = 2\\).</p>
<p>A word is open to change if the editor’s favourite differs from Bram’s word, its estimated effect on calm is in the top quarter for the reply, and making the swap really moves the reply toward calm. The prompted self-teacher uses a different target: \\(\\pi_0(v \\mid c + \\text{{line}}, m_{{&lt;j}})\\). It is unchanged at positions where the additional prompt has no effect on the distribution.</p>
<p>Two limits. Each word is scored with the rest of the reply held fixed. And the editor sees both sides of the gap, while Bram, writing left to right, sees only what came before.</p>
<p>The two models split words differently, but 97% of positions in 225 of Bram’s replies line up, and 99.9% of the editor’s preference falls on words that are single tokens for Bram.</p></section>
<footer class="foot"><a href="pdd.html">← Research proposal</a><a href="pdd-project.html">Student project</a><a href="bytes.html">Byte experiments</a></footer>
"""
    def page(title, description, body, scripts="", redirect="", body_class=""):
        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Diffuse Dream</title>
<meta name="description" content="{description}">
{redirect}
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,700;1,6..72,400&display=swap">
<link rel="stylesheet" href="assets/pdd-figures.css?v=gradient-paths-2">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{{delimiters:[{{left:'\\\\[',right:'\\\\]',display:true}},{{left:'\\\\(',right:'\\\\)',display:false}}]}})"></script>
<style>{CSS}{SITE_NAV_CSS}</style></head><body class="{body_class}"><div class="wrap">
{site_nav("pdd")}
{body}
</div><script>{scripts}</script></body></html>
"""
    redirect = """<script>(()=>{function redirectLegacy(){const hash=location.hash.slice(1);if(["gradient-paths","one-byte","gradient-code","matched-test"].includes(hash))location.replace("pdd-math.html"+location.hash);else if(hash==="changes")location.replace("#all-predictions")}redirectLegacy();addEventListener("hashchange",redirectLegacy)})();</script>"""
    scripts = JS.replace("@@EX@@", json.dumps(ex, ensure_ascii=False).replace("</", "<\\/")).replace("@@COST@@", json.dumps({k: round(v, 2) for k, v in c.items()}))
    proposal = page("PDD versus LLM-as-a-judge", "A research proposal comparing scalar-reward training and diffusion-based distillation.", body, scripts, redirect, "proposal-page")
    walkthrough = page("PDD mathematical walkthrough", "Computational graphs, objectives, and a runnable gradient exercise for Byte Diffusion.", math_body)
    (ROOT / "docs/pdd.html").write_text(proposal)
    (ROOT / "docs/pdd-math.html").write_text(walkthrough)
    print("wrote proposal and mathematical walkthrough", len(proposal), len(walkthrough))



if __name__ == "__main__":
    main()
