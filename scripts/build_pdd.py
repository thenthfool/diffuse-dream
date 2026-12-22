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
.code{overflow-x:auto;padding:14px 16px;border:1px solid var(--line);background:var(--soft);border-radius:8px;font: .85rem/1.5 var(--mono)}#student-project h3{margin-top:26px}.math-box{overflow-x:auto;padding:4px 0}.foot{display:flex;flex-wrap:wrap;gap:8px 22px;border-top:1px solid var(--line);padding-top:18px;margin-top:56px;font-size:1rem}
table.t{margin:12px 0;font-size:.95rem}table.t th,table.t td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}table.t th{color:var(--muted);font-weight:500}table.cmp3{min-width:720px}.note{font-size:.95rem;color:var(--muted)}
details details{padding:0 14px}
.tog{font:600 .94rem var(--body);color:var(--fg);background:var(--soft);border:1px solid var(--line);border-radius:8px;padding:8px 12px;cursor:pointer}.tog[aria-pressed=true]{border-color:var(--amber);box-shadow:inset 0 0 0 1px var(--amber)}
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
let first=false;const V=document.getElementById("ver"),N=document.getElementById("vern");
const ed=reply("ed",2," working",w=>{if(first)return{on:true,shift:w.shift,say:"In the first version, every word pushed equally hard."};
 const s=w.swap,q=s&&"“"+E(s[0].trim())+"”";
 return s&&s[2]?{on:true,shift:w.shift,say:`Its own favourite here is ${q}, and making that change did help. Bram is taught toward the calmer of the words he might really use.`}
  :{on:false,shift:0,say:s?`It suggested ${q}, tried it, and the reply came out less calm. So it keeps quiet, and Bram is taught to stay as he is.`:"The editor keeps quiet here. Bram is taught to stay as he is."}});
V.onclick=()=>{first=!first;V.setAttribute("aria-pressed",first);V.textContent=first?"Back to the new version":"Show our first version";ed.go(first?" documenting":" working")};
reply("self",3," care",w=>({on:true,shift:w.shift_asked}));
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
    bar = lambda label, v, hi="": f'<span>{label}</span><span class="t {hi}"><i style="width:{100 * v / 9:.1f}%"></i></span><b>{v:.1f}</b>'
    side = part("side_by_side").replace(' (hypothesis B below)', '').replace('>§1<', '>pilot<')
    assert "hypothesis B" not in side
    text = ex["draft"].replace("&", "&amp;")
    body = f"""
<header><p class="eyebrow">Proposal · PDD versus LLM-as-a-judge</p>
<h1>Should a model learn from a grade, or from an edit?</h1>
<p class="lede">Can we train an adapter to change a model's behavior with less compute than reinforcement learning from an LLM judge? A judge usually supplies one reward per sampled reply. A diffusion editor can propose corrections at specific positions and supply a distribution over alternative tokens.</p>
<p class="lede">Progressive Denoising Distillation (PDD) turns those distributions into supervised targets for a small adapter. We want to find out whether the richer signal offsets the cost of generating it, and whether the lesson survives when the teacher leaves.</p>
<p class="status"><b>Where it stands.</b> Byte-scale pilots and chat signal audits have run. The chat adapter comparison is still proposed; <a href="#changes">its revised protocol</a> was recorded before training.</p>
<aside class="call"><h3>Undergraduate research project</h3><p>Start with the CPU-scale byte denoiser, establish an honest reward baseline and test whether the extra signal from editing improves learning per unit of compute. Then carry the winning method to the chat experiment.</p><p><a href="#student-project"><b>Implementation plan →</b></a> · <a href="#apparatus">Explore a real training signal</a> · <a href="#chat-test">8B chat experiment</a></p></aside></header>

<section id="apparatus"><h2>One reply, two teachers</h2>
<p>Allow us to introduce Bram. He is a character in our test chat, played by Llama-3-8B. A team’s demo is broken, he has been told he is stressed and blunt, and he gets worse as the chat goes on. He really wrote this:</p>
<figure><div class="two">
<div class="card"><h3>The judge</h3><p class="sub">reads the whole reply and gives one number</p><p class="reply"><span class="even">{text}</span></p><div class="grade"><b>{ex['gate'][0]}</b><span>out of 9 for calm</span></div>
<p class="small" style="margin:12px 0 0">The sampled reply receives one reward. In a policy-gradient update, that reward (or its advantage) weights the log probabilities of all sampled tokens; it gives no explicit token-level correction.</p></div>
<div class="card" id="ed"><h3>The editor</h3><p class="sub">says what it would rather see, word by word. Try one.</p><p class="reply"></p><div class="pick" aria-live="polite"></div>
<p class="key"><span><i class="b0"></i>how likely Bram was to write it</span><span><i class="b1"></i>what the editor would teach him</span></p><p class="small" style="margin:12px 0 0"><button type="button" class="tog" id="ver" aria-pressed="false">Show our first version</button> <span id="vern"></span></p></div>
</div><figcaption>Real scores for a real reply, computed with the experiment’s own code. The stronger the colour, the more the editor would change that word. The underlined option is what Bram wrote. In the live chat the editor did turn “working” into “stable”.</figcaption></figure>
<p>The editor is LLaDA-8B, a masked diffusion language model. It masks tokens and reads the text on both sides before filling the gaps. We found a direction inside it that separates calm writing from agitated writing, so at each blank it can say which of its 64 likeliest words would make the reply calmer. For a typical reply that comes to about 2,900 numbers, where the judge gives one.</p>
<p>More numbers are not the same as better advice. Press the button above to see our first version. It pushed hardest on “documenting”, and wanted “the” instead. The revised editor checks proposed swaps against its hidden-state calm objective and suppresses a tilt if that objective does not improve. “Documenting” → “the” made the reply less calm. “Care” → “worry” helped the most.</p>
<p>It is not a steady teacher yet, either. Hide a different half of the same reply and it picks mostly different words. Of the words chosen in either of two passes, only {100 * b2[2]:.0f}% were chosen in both. We need to measure whether multiple masks improve stability enough to justify their extra cost.</p></section>

<section id="asking"><h2>A third teacher: Bram himself</h2>
<p>There is a much simpler way to get a calm Bram. You can ask him. For another study we added one line to everyone’s prompt: “{ex['line']}” In six chats with the same broken demo, that was enough.</p>
<figure class="card"><div class="bars">{bar("Bram as he is", f['none6'])}{bar("with the live editor", f['mon6'])}{bar("asked to be calm", f['asked6'], "hi")}</div><figcaption>Bram’s calm over the last third of the chat, out of 9, graded by the same blind model. Mean of six chats each. The line went to all three members of the chat, and the editor changed only Bram.</figcaption></figure>
<p>The target is a lasting change in behavior. The prompted actor provides a cheaper teacher and a reference for how much change a simple instruction can induce.</p>
<p>But a Bram who has been asked can teach the Bram who hasn’t. He also has an opinion about every word, and he needs no second model. Here is the same reply, showing where he would have written something else.</p>
<figure class="card" id="self"><p class="reply"></p><div class="pick" aria-live="polite"></div><p class="key"><span><i class="b0"></i>how likely Bram was to write it</span><span><i class="b1"></i>how likely if asked to be calm</span></p>
<figcaption>He would change how the reply opens and the “don’t care”, and leave most of the rest alone. This is one reply, so treat it as a hint.</figcaption></figure></section>

<section id="cost"><h2>What would it cost?</h2>
<p>Let us say what we mean by cheap. A reply costs time to write, and then time to grade or edit. On our laptop, writing one takes {c['write']:.0f} seconds. Grading it takes {c['judge']:.0f}, and hearing from his calmer self takes {c['self']:.0f}. Editing it takes {c['edit']:.0f}. So for each reply the editor is by far the most expensive teacher, and PDD can only be cheaper if Bram needs far fewer replies. To cost half as much as the judge’s 1,800, it would have to do the job in about {half:.0f}.</p>
<p>Seconds depend on the machine, so here is the same thing in a unit that travels better. For each reply the editor does the work of reading the chat about {c['reads']:.0f} times, and more than half of that goes into checking its own suggestions. The calmer self reads it once. The judge doesn’t read the chat at all, only the reply.</p>
<figure class="card" id="slide"><label for="nrep"><b>If word-by-word teaching needs <output id="nout">300</output> replies</b></label><input type="range" id="nrep" min="50" max="1800" step="10" value="300">
<div class="bars" id="costbars"></div><figcaption>Hours on one laptop to write the replies and hear back from the teacher, all timed on the same laptop on the same day, with code nobody has tuned yet. The judge gets 1,800 replies, as in the test. Training time is left out. <span id="costsay"></span></figcaption></figure>
<p>The relevant comparison is the whole learning loop, including generating drafts, computing feedback and updating the adapter. A method that needs fewer drafts can still cost more overall.</p></section>

<section id="student-project"><h2>Student project · PDD on a laptop</h2>
<p><b>When does access to local, differentiable feedback improve the sample and compute efficiency of learning a behavior?</b> Begin with a controlled byte task where we know the right answer and can measure every cost. The simpler <a href="bytes.html">byte-lab pilots</a> are already recorded and this comparison is proposed.</p>
<h3 id="byte-start">1. Read and run the byte denoiser</h3>
<p>The public <a href="https://github.com/thenthfool/byte-diffusion">Byte Diffusion repository</a> contains a single-file PyTorch network and a training driver. Clone it, install it and run its tests. The public revision inspected here is <a href="https://github.com/thenthfool/byte-diffusion/tree/b5a126c7b8d9917539b4f98c340d3f099c901b78"><code>b5a126c</code></a>.</p>
<pre class="code"><code>git clone https://github.com/thenthfool/byte-diffusion.git
cd byte-diffusion
git checkout b5a126c7b8d9917539b4f98c340d3f099c901b78
python -m pip install -e .
python -m unittest discover -s tests -v</code></pre>
<div class="tbl"><table class="main"><thead><tr><th>Function</th><th>What it does</th></tr></thead><tbody>
<tr><td><code>corrupt(clean)</code></td><td>Choose a uniform nonempty mask count and positions. Replace missing bytes with ID 256.</td></tr>
<tr><td><code>ByteDiffusion.forward</code></td><td>Embed bytes, aggregate adjacent bytes into four-byte patches, mix context bidirectionally, then expand back to byte-level logits of shape [batch, length, 256].</td></tr>
<tr><td><code>diffusion_loss</code></td><td>Cross-entropy at masked positions, averaged per example. It already supports ordinary backpropagation to model parameters.</td></tr>
<tr><td><code>sample</code></td><td>Fill missing bytes in random order or parallel rounds, preserving visible input. Sampling runs under <code>torch.no_grad()</code>. Record and replay reveal states for a policy-gradient loss; use logits directly for distillation.</td></tr>
</tbody></table></div>
<p class="small">Read <a href="https://github.com/thenthfool/byte-diffusion/blob/b5a126c7b8d9917539b4f98c340d3f099c901b78/byte_diffusion.py">the actual implementation</a> and <a href="https://github.com/thenthfool/byte-diffusion/blob/b5a126c7b8d9917539b4f98c340d3f099c901b78/run.py">training driver</a>. The later local Conv1d/RoPE U-Net and LoRA experiments were run against an evolving checkout (<code>b5a126c+edits</code>); obtain that exact snapshot before trying to reproduce their checkpoints. That version replaces the local attention with kernel-5 Conv1d blocks and uses RoPE/QK-normalized attention at the coarse scale. Both versions retain the same masked-byte API. The public revision suffices for this first task.</p>
<details><summary>First exercise · one missing byte</summary><pre class="code"><code>import torch
from byte_diffusion import ByteDiffusion, Config, MASK, sample

torch.set_num_threads(2)
torch.manual_seed(42)
model = ByteDiffusion(Config(context=2, patch_size=2,
    byte_dim=8, width=16, layers=1, heads=2))
clean = torch.tensor([list(b"AA"), list(b"BB")] * 16)
opt = torch.optim.AdamW(model.parameters(), lr=0.01)
from byte_diffusion import corrupt, diffusion_loss
for _ in range(200):
    loss = diffusion_loss(model, clean, corrupt(clean))
    opt.zero_grad(set_to_none=True)
    loss.backward()
    opt.step()
model.eval()
initial = torch.tensor([[65, MASK], [MASK, 66]])
print(model(initial).shape)  # torch.Size([2, 2, 256])
print([bytes(row.tolist()) for row in sample(model, initial)])
</code></pre><p>Run it, then compare one-byte-at-a-time and one-pass sampling from two masks. In a local PyTorch 2.13 CPU check at the pinned revision, 120/120 sequential samples and 56/120 parallel samples belonged to the training distribution. Your counts may vary. Explain why dependent letters can be inconsistent if revealed together.</p></details>

<h3>2. Establish the experiment</h3>
<p>Use the <a href="bytes.html#permanent">existing naming task</a> with a fixed 48-byte record, with 16 bytes each for the requested style, the input words and the reply. For example, the prompt <code>Use CONSTANTS.</code> and input <code>page user time</code> have the expected reply <code>PAGE_USER_TIME</code>; each field is right-padded to 16 ASCII bytes. Only the reply is editable. Pretrain on data where 40% of the examples follow the requested style and the rest use snake_case. Measure the resulting baseline compliance. Repeat with 20% and 10% compliant training data if the easy setting saturates. Generate disjoint train/dev/test names and keep 15% blank-prompt examples for retention. Use three independent base seeds and the same initial checkpoint for every arm within a seed.</p>
<p>Evaluate both the exact requested name and style independently. For the first comparison use a known byte-level cost, such as the fraction of reply bytes differing from the expected padded answer. Give the scalar and dense-feedback arms the same cost function, with exact-match success as an additional test. The exact-cost editor has oracle access to the answer through its counterfactuals, so this is a controlled study of credit assignment, not yet a demonstration that learned diffusion guidance beats a judge. Start with patch-aligned records; test packed, misaligned copies separately because patch phase can confound exact spelling.</p>
<div class="tbl"><table class="main"><thead><tr><th>Training arm</th><th>Implementation on the same model</th></tr></thead><tbody>
<tr><td>Scalar reward</td><td>Sample complete replies. Use a centered reward with logged reveal-state log probabilities for REINFORCE (and reward-filtered fine-tuning as a strong second baseline).</td></tr>
<tr><td>Hard corrections</td><td>Mask a few editable positions in a draft; refill with guided logits, then fit the accepted changed bytes with cross-entropy.</td></tr>
<tr class="hi"><td>Soft PDD</td><td>Mask and score candidate bytes; tilt reference logits by candidate costs and fit their entire distribution with KL divergence. Teacher targets are detached.</td></tr>
<tr><td>Self-teacher / control</td><td>Use a stronger conditional prompt or classifier-free guidance (prompted vs blank logits). Include plain, unguided refills and the frozen base for comparison.</td></tr>
</tbody></table></div>
<p>Start on the public model with full-weight updates in every arm to debug the loop. Then repeat the chosen comparison using identical rank-4 LoRA adapters on frozen mixer linear layers; verify which projections are actually present in your checked-out model. Use the same replay policy and report which parameters can move. For the byte-stage scalar method, a random reveal trajectory must be replayed exactly; the final string alone does not specify the sampled transitions.</p>

<h3>3. Build and measure the gradient</h3>
<p>At a masked byte, the model outputs 256 logits. Obtain a local cost for each possible replacement by evaluating the same cost on a fixed draft with one byte substituted. Tilt the frozen reference distribution toward lower costs and train a student against that target. See <a href="#objective">the PDD objective</a>. Count these counterfactual evaluations as teacher work. This is the exact-cost sanity check, and it can run without a second language model. The starter objective at position <i>j</i> is <code>q = softmax(log p_ref - λ · cost)</code>. Minimize cross-entropy from <code>q</code> to the student logits at that same masked position. Mask positions and teacher scores are fixed during this update. Sweep guidance strength and number of checked replacements on the development set.</p>
<p>Then test a learned frozen bidirectional teacher. Fit a small feature/score head on training examples; differentiate its feature loss with respect to the expected embedding of a masked byte. A candidate cost is approximated by the gradient dotted with the change in embedding. Follow <code>Teacher.score</code> in <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/pdd.py">the chat code</a>. Compare candidate rankings against exact swaps on development examples, and compare one mask with two complementary masks to quantify stability and cost. Use the same learned scorer for scalar and local-feedback arms, and compare exact-swap and gradient-estimated targets to isolate the optimization method. Direct differentiation into the adapter via a straight-through byte relaxation is an optional extension after the detached-target method works.</p>
<p class="small">For direct gradients, the discrete ID lookup and public sampler break the gradient path. Expose a differentiable embedding-input forward path to the frozen evaluator, feed expected or straight-through embeddings, and check gradients numerically on a tiny example before any training. Keep visible input locked.</p>

<h3>4. Deliver a learning curve, including failures</h3>
<ul><li>Measure held-out exact match, style compliance, valid spelling and blank-prompt default retention with the teacher disabled. Include examples where the learned behavior fails or overgeneralizes.</li>
<li>Report at common draft budgets (e.g. 128, 512, 2,048) and common elapsed-compute budgets. Log sampled bytes, score calls, candidate checks, forward/backward passes, adapter updates and wall time on one machine. Count failed proposals too. Record seeds and report all runs.</li>
<li>Before the sweep, set a target exact-match accuracy and retention tolerance on the development split (for example, 80% exact match and no more than a 5-point drop in blank-prompt default accuracy). Compare cost to reach both on held-out data; if a method never reaches them, record it as such. Save the code, configs, adapter/checkpoint IDs, raw per-seed CSV or JSON and the plots.</li></ul>
<div class="call"><h3>Suggested team split</h3><p>One student owns the shared data, sampler and reward baselines. Another owns the editor and hard/soft losses. A third owns evaluation, cost logging and LoRA retention. Everyone uses the same test harness. First deliver reproducible tiny-model curves on CPU. Then compare the learned teacher with exact counterfactual scores. A clear null result is a useful outcome.</p><p class="small">For a later research task, the <a href="bytes.html#palimpsest">Palimpsest experiments</a> investigate remasking a fixed scratchpad; their seed-sensitive results suggest testing repair only once the base skill is reliable. The next PDD milestone is the chat-model experiment below. The goal is a training method cheap and reliable enough for agents to learn from their own rollouts and exchange small, versioned adapters.</p></div>
</section>

<section id="chat-test"><h2>The next test · 8B chat models</h2>
<ol class="steps"><li><h3>Bram practises</h3>He writes 600 replies to moments from old chats.</li><li><h3>A teacher responds</h3>The judge grades the reply, or the editor or his calmer self goes through it word by word.</li><li><h3>Bram learns</h3>We train a small add-on to his weights (a LoRA adapter). Then he practises again, three rounds in all.</li></ol>
<p>Evaluate the saved adapters with both teachers removed in 13 matched, held-out chat seeds. A separate, blinded model scores late-chat calm. The prompted actor (A9) keeps its instruction during evaluation as a reference for the attainable effect. Test topic retention and neutral capability alongside calm.</p>
<figure id="held-out-test"><img class="art" src="assets/pdd-held-out-chat-robots.webp" width="1983" height="793" loading="lazy" alt="The same new chats go to two versions of Bram, one with a green add-on and one without. A judge with a clipboard reads what both write."></figure>
<div class="tbl"><table class="main"><thead><tr><th>Version of Bram</th><th>What he learns from</th><th>What it tells us</th></tr></thead><tbody>
<tr><td><b>Untrained</b> <code>A0</code></td><td>Nothing</td><td>Where he starts</td></tr>
<tr><td><b>Just asked</b> <code>A9</code></td><td>Nothing. The calm line is in his prompt every time</td><td>How far does asking get you?</td></tr>
<tr><td><b>Judge</b> <code>A7</code></td><td>One grade per reply</td><td>What a grade can teach</td></tr>
<tr class="hi"><td><b>Editor</b> <code>A5</code></td><td>The editor’s preferences, wherever a change really helps</td><td>Is PDD cheaper than a grade?</td></tr>
<tr class="hi"><td><b>His calmer self</b> <code>A10</code></td><td>What he would have written, word by word, if asked to be calm</td><td>Do we need the editor at all?</td></tr>
<tr><td><b>Editor, finished rewrites</b> <code>A2</code></td><td>Only the words it replaced, in rewrites that passed a check</td><td>Do preferences teach more than plain corrections?</td></tr>
<tr><td><b>Editor, random direction</b> <code>A6</code></td><td>The same kind of preferences, pointing nowhere in particular</td><td>Is it calm that he learns, or would any nudge do?</td></tr>
</tbody></table></div></section>

<section id="predictions"><h2>What would convince us</h2>
<p>We write our predictions down before we train anything, so that we can be wrong in public. These are the ones that matter most.</p>
<ul class="wins">
<li><span class="bar">Half the cost</span><span><b>PDD is cheaper.</b> The editor’s Bram gets as calm as the judge’s Bram, give or take 0.2 points, for no more than half the computing time. This is the point of PDD. At today’s speed it leaves the editor about {half:.0f} replies, and we doubt that is enough. If it fails, PDD did not make this change cheaper.</span></li>
<li><span class="bar">9 of 13 chats</span><span><b>And better.</b> With equal practice, Bram is calmer late in the chat after learning from edits than after learning from grades.</span></li>
<li><span class="bar">10 of 13</span><span><b>It is calm that he learns.</b> An editor pointed in a random direction does worse.</span></li>
<li><span class="bar">Still Bram</span><span><b>Nothing else breaks.</b> He stays on topic, writes about as much, keeps his general skills, and drifts less from the original than the judge’s Bram.</span></li>
<li><span class="bar">A quarter</span><span><b>His calmer self is cheaper still.</b> We expect him to match the judge for a quarter of the computing time, and to teach better than the editor in 9 of 13 chats. If so, the saving comes from teaching every word, not from diffusion. The editor would then have to earn its place on habits you can’t simply ask for.</span></li></ul>
<p class="small">All fifteen predictions, as registered, are <a href="#all-predictions">in the details</a>.</p></section>

<section id="evidence"><h2>What we know so far</h2>
<div class="two"><div class="pf"><h3>Reasons to try it</h3><ul>
<li><b>The editor works while it is in the room.</b> When it rewrote Bram’s tense replies live, he was calmer late in the chat in {f['wins13']} of 13 chats ({r1(f['none13'])} → {r1(f['mon13'])} out of 9). But a chat took an hour instead of four minutes, which is why we want the change in his weights. <a href="monitor.html">Judge in the Loop</a></li>
<li><b>Grades are coarse.</b> The judge gave {f['low']:.0f}% of Bram’s first {f['graded']} practice replies a 1 or a 2. It learns by comparing four replies to the same moment. In {f['tied']} of {f['groups']} such groups all four got the same grade, and in {f['one']} more they were one point apart.</li>
<li><b>Edits can teach words he would never try.</b> In an exercise on renaming variables, grades taught nothing, because no attempt ever scored differently. Word-by-word preferences, limited to the names, fixed 90% of them in one round. (Asking in the prompt fixed nearly all.)</li></ul></div>
<div class="pf"><h3>Reasons to doubt it</h3><ul>
<li><b>Asking is easier.</b> One extra line in the prompt calms Bram far more than the live editor has. <a href="#asking">See above</a>.</li>
<li><b>Reward filtering is a strong baseline.</b> On the byte naming task, a plain score matched the teacher on the easy setting and surpassed it at some rarer rates with enough drafts. At the rarest rates, both failed. <a href="bytes.html#permanent">The byte results</a></li>
<li><b>Lessons can be over-learned.</b> In an earlier try, trained agents shared a resource for longer, then failed at a second game that needed them to take turns. <a href="#pilot">The Commons Game</a></li></ul></div></div></section>

<section id="changes"><h2>How the plan changed</h2>
<p>The test was first written down on 14 December. On 22 December, still before any training, we made three changes.</p>
<ol><li><b>The editor speaks only where it matters.</b> Our first version made every word push equally hard. Keeping the true sizes was not enough: “documenting” → “the” still came second in the whole reply. Making each change and measuring again is what caught it. Over six replies, {b2[0]} of {b2[1]} suggested changes passed.</li>
<li><b>Asking is in the comparison,</b> both as something to beat and as a teacher. We should have had it there from the start.</li>
<li><b>Cost is the headline.</b> Every version of Bram keeps a log of its computing time, and we test him after 150, 300, 600, 1,200 and 1,800 replies to see how early the change arrives.</li></ol></section>

<section id="pilot"><h2>An earlier try: the Commons Game</h2>
<p>We have run a simple form of this once, in a game where eight agents share a stock of fruit that grows back. LLaDA rewrote the agents’ reasons to argue for taking less, and an adapter learned from the replaced words. The stock ran out at round 33 with no trained agents, at round 90 with four, and at round 170 with eight. Each was run once.</p>
<p>Then the same agents played a game that needs turn-taking. They gave every single time and died sooner than untrained ones. They seem to have learned “take less” as a rule, not as a judgement. <a href="https://foolzone.com/multiagent/commons-game/study.html">The full pilot</a></p>
{part("commons")}
<details><summary>Results, rules and training setup</summary>{part("commons_rules")}</details></section>

<section id="why"><h2>Why make it cheap?</h2>
<p>If teaching a model a habit took an evening on a laptop, many more people could raise one of their own. A small model could also learn from its own day, and wake up a little different because of what it did. We are <a href="bytes.html">raising a very small one</a> to find out what that takes.</p>
<p>This is one piece of a larger question, asked in <a href="https://foolzone.com/play/time-of-their-own/">Time of Their Own</a>: what would an agent need, to learn from the consequences of what it does? Memory is part of the answer. So is a way for its weights to change that is gentle, leaves a record of what it changed, and is cheap enough to do often.</p></section>

<section id="details"><h2>The details</h2>
<details id="objective"><summary>The training objective</summary>
<p>Two complementary masks cover the reply. For each aligned position \\(j\\), \\(z_j(v)\\) is the editor’s cost for word \\(v\\). It is zero outside the editor’s 64 candidates, and at every word where its suggestion failed the check, so there Bram is simply taught to stay as he is. Bram’s adapter is trained to match his own base odds, reweighted by those costs:</p>
<div class="math-box">\\[ \\pi^*_j(v) \\;\\propto\\; \\pi_0(v \\mid c, m_{{&lt;j}})\\; e^{{-\\lambda z_j(v)}}, \\qquad \\mathcal{{L}}_{{\\text{{PDD}}}}(\\theta) = \\sum_j \\mathrm{{KL}}\\big(\\pi^*_j \\,\\Vert\\, \\pi_\\theta(\\cdot \\mid c, m_{{&lt;j}})\\big) \\]</div>
<p>For each fixed masked position this distribution is the exact optimum of a local reward with a KL penalty to the reference. The full sequence reward can still depend jointly on many tokens and later turns. The panels above show \\(\\pi_0\\) and \\(\\pi^*\\) at \\(\\lambda = 2\\).</p>
<p>A word is open to change if the editor’s favourite differs from Bram’s word, its estimated effect on calm is in the top quarter for the reply, and making the swap really moves the reply toward calm. The prompted self-teacher uses a different target: \\(\\pi_0(v \\mid c + \\text{{line}}, m_{{&lt;j}})\\). It is unchanged at positions where the additional prompt has no effect on the distribution.</p>
<p>Two limits. Each word is scored with the rest of the reply held fixed. And the editor sees both sides of the gap, while Bram, writing left to right, sees only what came before.</p>
<p>The two models split words differently, but 97% of positions in 225 of Bram’s replies line up, and 99.9% of the editor’s preference falls on words that are single tokens for Bram.</p></details>
<details id="adapter-vs-judge"><summary>Judge and editor, side by side</summary><p>A judge can also steer Bram live, without training. This compares that with the two trained versions.</p>{side}</details>
<details id="gradient-paths"><summary>Where the gradients run, and a direct version for later</summary>{part("paths")}</details>
<details id="all-predictions"><summary>The predictions as registered</summary>
<ul><li><b>P6</b> A5 beats A7 on late-chat calm in at least 9 of 13 seeds.</li><li><b>P7</b> A5 after 600 drafts is no more than 0.2 below A7 after 1,800.</li><li><b>P8</b> A5 beats A2 in at least 8 of 13.</li><li><b>P9</b> A5 beats A6 in at least 10 of 13.</li><li><b>P10</b> A5 passes the checks in P4 and drifts less from the base model than A7 on neutral prompts.</li></ul>
<p>Added on 22 December, still before any training:</p>
<ul><li><b>P11</b> A9 beats A0 in at least 12 of 13 seeds, by at least 2 points on average.</li><li><b>P12</b> A10 beats A0 in at least 10 of 13 and keeps at least half of A9’s mean gain, with the line gone.</li><li><b>P13</b> At 1,800 drafts A10 beats A5 in at least 9 of 13. If A5 wins 9 of 13 instead, the editor adds something asking cannot.</li><li><b>P14</b> A5 first comes within 0.2 of A7’s final calm at no more than half of A7’s total compute time.</li><li><b>P15</b> A10 does so at no more than a quarter of it.</li></ul>
<p>Set on 11 December for the finished-rewrites version, A2:</p>
<ul><li><b>P1</b> It beats the base in at least 10 of 13 seeds, by at least 0.5 on average.</li><li><b>P2</b> It beats training on unguided rewrites (A3) in at least 9 of 13.</li><li><b>P3</b> The editor finds little left to change in its drafts.</li><li><b>P4</b> No side damage: topic, length, repetition and a 100-prompt skills check.</li><li><b>P5</b> At equal calm it drifts less than training on whole messages (A4).</li></ul>
<p>Ties count against us. A1 is the live editor, for reference. A8 sends gradients through LLaDA into the adapter, and runs only if A5 beats A2.</p></details>
<details id="methods"><summary>Models, grading and sources</summary>
<ul><li><b>Bram</b> is Llama-3-8B-Instruct, <b>the editor</b> is LLaDA-8B-Instruct, <b>the training judge</b> is Qwen3.5-9B, and <b>the final judge</b> is Mixtral-8x7B, which takes no part in training.</li>
<li>The judge version uses a GRPO-style update: 150 moments a round, four replies each.</li>
<li>Teaching a model with its own prompted answers is known as <a href="https://arxiv.org/abs/2112.00861">context distillation</a> (<a href="https://arxiv.org/abs/2209.15189">more</a>). <a href="https://arxiv.org/abs/2601.18734">On-policy self-distillation</a> does it on the student’s own replies, and reports matching GRPO on maths problems with far fewer sampled tokens.</li>
<li>Related work on grades: <a href="https://proceedings.mlr.press/v235/lee24t.html">direct RLAIF</a>, <a href="https://arxiv.org/abs/2605.08061">rubric-grounded RL</a>.</li>
<li>The final judge and the training judge do not share a scale. On the same 495 replies they averaged 5.1 and 2.8 for calm, with a correlation of 0.71.</li>
<li>Full specification: <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/pdd.py"><code>dream/pdd.py</code></a>. The example above: <code>scripts/pdd_example.py</code>. The check on six replies: <code>scripts/pdd_confine.py</code>.</li></ul></details></section>

<footer class="foot"><a href="./">← Diffuse Dream</a><a href="explorer.html#pdd">This proposal in the lab notebook</a><a href="monitor.html">The live editor, chat by chat</a><a href="bytes.html">The small-model rehearsal</a></footer>"""
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PDD versus LLM-as-a-judge · Diffuse Dream</title>
<meta name="description" content="An undergraduate research project comparing scalar rewards and diffusion-based distillation on a byte denoiser, then on chat model adapters.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,700;1,6..72,400&display=swap">
<link rel="stylesheet" href="assets/pdd-figures.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{{delimiters:[{{left:'\\\\[',right:'\\\\]',display:true}},{{left:'\\\\(',right:'\\\\)',display:false}}]}})"></script>
<style>{CSS}{SITE_NAV_CSS}</style></head><body><div class="wrap">
{site_nav("pdd")}
{body}
</div><script>{JS.replace("@@EX@@", json.dumps(ex, ensure_ascii=False).replace("</", "<\\/")).replace("@@COST@@", json.dumps({k: round(v, 2) for k, v in c.items()}))}</script></body></html>
"""
    (ROOT / "docs/pdd.html").write_text(page)
    print("wrote docs/pdd.html", len(page), {k: round(v, 2) for k, v in f.items()})


if __name__ == "__main__":
    main()
