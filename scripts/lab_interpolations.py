"""Agent: Plover (Claude Code) · 2026-12-12 · writes docs/lab/interpolations.html (a viewer linked from docs/explorer.html).

Play the interpolations from "Humpty Dumpty" to "Jack and Jill" side by side on one slider: the converged harmonic
chain (dream/harmonic.py), the Schrödinger bridge (dream/bridge.py), the task-space path (dream/taskspace.py), and the
model simply asked to morph one into the other (dream/vibes.py). Each column shows the text nearest the slider's position
on its own path, coloured by which poem each word comes from, with its perplexity (Qwen2.5-7B).

  python3 scripts/lab_interpolations.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_nav import SITE_NAV_CSS, site_nav  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "lab" / "interpolations.html"
R = ROOT / "runs"


def rows(f, level=50):
    return [x for x in (json.loads(l) for l in f.read_text().splitlines() if f'"level": {level}' in l) if x.get("ppl")]


A = B = None
methods = []
for name, run, note in (("harmonic", "harm-nursery", "before the fluency fix"), ("harmonic", "harm-nursery-v2", "fluency fixed"),
                        ("harmonic", "harm-nursery-vibes", "fluency fixed, from a written path")):
    f = R / run / "multigrid-s0.jsonl"
    if f.exists():
        rr = rows(f)
        lvl = 50
        if not rr:  # still running: show the last finished level
            for lvl in (25, 12):
                rr = rows(f, lvl)
                if rr:
                    break
        if rr and (f.parent / "run-start.json").exists():
            st = json.loads((f.parent / "run-start.json").read_text())
            A, B = (st["A"], st["B"]) if A is None else (A, B)
            methods.append({"key": "harmonic", "variant": note + ("" if lvl == 50 else f" ({lvl} steps so far, running)"), "texts": rr[-1]["texts"], "ppl": rr[-1]["ppl"]})
f = R / "bridge-1" / "bridge-s0.jsonl"
if f.exists():
    rr = rows(f)
    if rr:
        for j, (texts, ppl) in enumerate(zip(rr[-1]["texts"], rr[-1]["ppl"])):
            methods.append({"key": "bridge", "variant": f"path {j + 1}", "texts": texts, "ppl": ppl})
f = R / "taskspace-1" / "eval.json"
if f.exists():
    E = json.loads(f.read_text())
    for pick in ("#1", "#2"):
        steps = sorted([it for it in E["items"] if it["kind"] == "T" and (it["name"].endswith("#1") or (it.get("t") == 0.5 and it["name"].endswith(pick)))
                        and not (it.get("t") == 0.5 and not it["name"].endswith(pick))], key=lambda it: it["t"])
        methods.append({"key": "taskspace", "variant": f"midpoint {pick}", "texts": [it["text"] for it in steps], "ppl": [it["ppl"] for it in steps]})
f = R / "vibes-1" / "paths.json"
if f.exists():
    V = json.loads(f.read_text())
    for p in V["paths"]:
        methods.append({"key": "vibes", "variant": f"{p['arm']} {p['sample']}", "texts": p["texts"], "ppl": p["ppl"]})

INFO = {
    "harmonic": ("Harmonic chain", "Up to 50 steps of LLaDA erase-and-refill, each node kept only if it moves toward its neighbours' average among fluent texts; coarse to fine, from a crossfade or from a written path."),
    "bridge": ("Schrödinger bridge", "50 steps sampled from LLaDA's own erase-and-refill chain conditioned on both ends; four paths."),
    "taskspace": ("Task space", "Gemma writes a poem for each point on a straight line through twelve story readouts, never seeing the rhymes."),
    "vibes": ("Just ask (vibes)", "Gemma, shown both rhymes, asked to morph one into the other: in one prompt (sequence) or one step at a time (stepwise)."),
}
# One midpoint written on purpose (dream/plover_midpoints.py). Its first two lines come from a private hand-written
# midpoint, so they are withheld here; comparator texts are not copied, only their names, scores and perplexities.
plover = None
f = R / "plover-midpoints" / "results.json"
if f.exists() and (R / "taskspace-1" / "eval.json").exists():
    from dream.taskspace import BATTERY  # noqa: E402
    P = json.loads(f.read_text())["nursery"]
    E0 = json.loads((R / "taskspace-1" / "eval.json").read_text())["items"]
    plover = {"lines": P["text"].splitlines()[2:], "withheld": 2, "ppl": P["ppl"], "d_mid": P["d_mid"], "sides": P["sides"],
              "within": P["within015"], "feat": [{"k": k, "q": q, "a": E0[0]["tau"][k], "b": E0[1]["tau"][k], "m": P["tau"][k]} for k, q, *_ in BATTERY],
              "fc": [{"name": c["name"], "group": c["group"], "p": c["p"], "ppl": c["ppl"]} for c in P["fc"]], "probe": []}
    pr = R / "midpoint-probe"
    keep = {"Humpty Dumpty (end A)": "Humpty Dumpty (end)", "Jack and Jill (end B)": "Jack and Jill (end)", "Jack and Jill, second verse (trad.)": "Jack and Jill, traditional second verse",
            "harmonic node 25 of 50 (sweep 10)": "harmonic node 25 of 50 (before the fix)", "crossfade, t = 0.5": "crossfade, t = 0.5",
            "Fire and Ice (unrelated control)": "an unrelated poem (control)"}
    # the hand-written midpoints' private titles are read from the (gitignored) eval file, in the order the judges saw them
    keep.update({it["name"]: f"hand-written {j + 1} (private)" for j, it in enumerate(x for x in E0 if x["kind"] == "hand")})
    rows_ = []
    if (pr / "results-plover-nursery.json").exists():
        rows_ += [dict(r, name="Plover's midpoint", me=True) for r in json.loads((pr / "results-plover-nursery.json").read_text())["rows"] if r["name"] == "Plover's midpoint"]
    if (pr / "results-plover-controls.json").exists():
        rows_ += json.loads((pr / "results-plover-controls.json").read_text())["rows"]
    if (pr / "results.json").exists():
        rows_ += [dict(r, name=keep[r["name"]]) for r in json.loads((pr / "results.json").read_text())["rows"] if r["name"] in keep]
    plover["probe"] = [{"name": r["name"], "me": r.get("me", False), "ppl": r["ppl"], "pd": round(r["pooled"]["detour"], 2), "pb": round(r["pooled"]["balance"], 2),
                        "wd": round(r["w2"]["detour"], 2), "wb": round(r["w2"]["balance"], 2)} for r in rows_]
data = {"A": A, "B": B, "methods": methods, "info": INFO, "plover": plover}

HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Four ways from Humpty Dumpty to Jack and Jill</title>
<style>
:root{--bg:#fbfaf7;--ink:#1f2328;--mute:#5d646d;--line:#d9d6cf;--card:#fff;--a:#2f6db3;--b:#c2561b;--aw:#dde8f6;--bw:#f7e1d4;--nw:#ebe8e1;
--c-harmonic:#b45309;--c-bridge:#6b7280;--c-taskspace:#1f2328;--c-vibes:#7c3aed}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--ink:#e6e3dc;--mute:#9aa1aa;--line:#34383e;--card:#1e2126;--a:#6fa4e0;--b:#e08a55;--aw:#1d3350;--bw:#4a2b1a;--nw:#2c2f34;
--c-harmonic:#f2b14a;--c-bridge:#9aa1aa;--c-taskspace:#e6e3dc;--c-vibes:#b197fc}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}main{max-width:1320px;margin:auto;padding:24px 20px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:26px 0 6px}p.l{color:var(--mute);max-width:90ch;margin:4px 0 12px}
.ctl{position:sticky;top:0;z-index:3;display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;padding:10px 12px;background:var(--card);border:1px solid var(--line);border-radius:8px;margin:12px 0}
.ctl input[type=range]{flex:1;min-width:220px}.play{font:inherit;font-size:13px;padding:5px 12px;border:1px solid var(--line);border-radius:6px;background:none;color:var(--ink);cursor:pointer}
.ctl .t{font:600 14px ui-monospace,Menlo,monospace;min-width:7.5em}
.key{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12.5px;color:var(--mute)}
.cols{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}@media(max-width:1100px){.cols{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){.cols{grid-template-columns:1fr}}
.col{background:var(--card);border:1px solid var(--line);border-top:4px solid var(--cc);border-radius:8px;padding:10px 12px;min-width:0;display:flex;flex-direction:column;gap:6px}
.col h3{margin:0;font-size:15px;display:flex;justify-content:space-between;gap:6px;align-items:baseline}.col h3 small{font-weight:400;font-size:12px;color:var(--mute)}
.col select{font:inherit;font-size:12.5px;padding:2px 4px;background:var(--bg);color:var(--ink);border:1px solid var(--line);border-radius:5px;max-width:100%}
.col .desc{font-size:12px;color:var(--mute);line-height:1.35}
.col .where{font-size:12px;color:var(--mute)}
.col pre{white-space:pre-wrap;word-break:break-word;font:13.5px/1.5 ui-monospace,Menlo,monospace;margin:0;min-height:9em}
.mix{display:flex;height:6px;border-radius:3px;overflow:hidden;gap:1px}.mix i{display:block;height:100%}
.w-a{background:var(--aw);border-bottom:2px solid var(--a)}.w-b{background:var(--bw);border-bottom:2px dotted var(--b)}.w-n{background:var(--nw);font-style:italic}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:900px){.charts{grid-template-columns:1fr}}
.chart{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}.chart h3{margin:0 0 2px;font-size:14px}.chart p{margin:0 0 6px;font-size:12.5px;color:var(--mute)}
svg text{font:11px system-ui;fill:var(--mute)}
table{border-collapse:collapse;width:100%;font-size:13px;background:var(--card);border:1px solid var(--line)}td,th{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left}th{color:var(--mute);font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums}
.pm{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.4fr);gap:12px}@media(max-width:900px){.pm{grid-template-columns:1fr}}
.pm pre{white-space:pre-wrap;font:13.5px/1.55 ui-monospace,Menlo,monospace;margin:0}.pm .wh{color:var(--mute);font-style:italic}
.feat{display:grid;grid-template-columns:minmax(9em,15em) 1fr;gap:3px 10px;align-items:center;font-size:12.5px}.feat .q{color:var(--mute)}
.trk{position:relative;height:18px;border-bottom:1px solid var(--line)}.trk i{position:absolute;top:3px;width:12px;height:12px;margin-left:-6px;border-radius:50%;border:2px solid var(--card)}
.trk i.a{background:var(--a)}.trk i.b{background:var(--b)}.trk i.m{background:none;border:2px solid var(--ink);border-radius:2px;transform:rotate(45deg) scale(.8)}.feat .diff{color:var(--ink);font-weight:600}
td.win{color:var(--ink);font-weight:600}td.tie,td.loss{color:var(--mute)}tr.me td{font-weight:600}
</style></head><body><main>__SITENAV__
<h1>Four ways from Humpty Dumpty to Jack and Jill</h1>
<p class="l">The same two nursery rhymes, joined four ways. Drag the slider or press play: each column shows the text nearest that point on its own path, with each word coloured by where it comes from, and its perplexity under Qwen2.5-7B (lower reads more like ordinary English). The token-level methods (harmonic chain, Schrödinger bridge) take 50 small steps; the methods that write whole poems take six.</p>
<div class="ctl"><button class="play" id="play">▶ play</button><input type="range" id="t" min="0" max="1000" value="500" aria-label="Position from Humpty Dumpty to Jack and Jill"><span class="t" id="tl">t = 0.50</span>
<span class="key"><span><span class="w-a">blue</span> only in Humpty Dumpty</span><span><span class="w-b">orange</span> only in Jack and Jill</span><span>plain: both</span><span><span class="w-n">grey italic</span> neither</span></span></div>
<div class="cols" id="cols"></div>
<h2>Along the whole path</h2>
<div class="charts">
<div class="chart"><h3>Fluency</h3><p>Perplexity at every step (log scale); the line marks the slider.</p><svg id="ppl" viewBox="0 0 560 250" width="100%"></svg></div>
<div class="chart"><h3>How far it has moved</h3><p>Share of words only in Jack and Jill minus share only in Humpty Dumpty: −1 is all Humpty, +1 all Jill. A smooth interpolation climbs steadily. This counts shared words, so it favours splicing lines from the two rhymes; the task-space poems use their own words, so they sit near zero in the middle even when they mean halfway.</p><svg id="prog" viewBox="0 0 560 250" width="100%"></svg></div>
</div>
<div class="key" id="ckey" style="margin-top:6px"></div>
<h2>In numbers</h2>
<div style="overflow-x:auto"><table id="tab"></table></div>
<section id="plover" hidden>
<h2>One midpoint written on purpose</h2>
<p class="l">Asked what poem sits halfway between the two rhymes, Plover (the Claude agent running these experiments) wrote one, and it was put through the same held-out judges as every method above: Mixtral-8x7B's twelve story readouts, Mixtral's blind forced choice ("which lies more naturally halfway?", asked in both orders), and Qwen2.5-7B perplexity. Two caveats. This is a self-evaluation, written after seeing the readouts and the earlier results, so treat any edge as an upper bound. And its first two lines turned out to be the opening of one of the two private hand-written midpoints, which Plover had read; they are withheld here, and it is not independent of that comparator.</p>
<div class="pm"><div class="chart"><h3>The poem</h3><p id="pmstat"></p><pre id="pmtext"></pre></div>
<div class="chart"><h3>Where it sits, feature by feature</h3><p>Mixtral's readout of each question, 0 to 1: <span style="color:var(--a)">●</span> Humpty Dumpty, <span style="color:var(--b)">●</span> Jack and Jill, ◆ this poem. Bold questions are the seven on which the rhymes differ; a midpoint should take about half of them from each side.</p><div class="feat" id="pmfeat"></div></div></div>
<h3 style="font-size:15px;margin:16px 0 6px">Head to head</h3><p class="l" style="margin-top:0">p is the share of the two orderings in which Mixtral picked this poem. Exactly 0.5 means it picked whichever came first both times, a tie.</p>
<div style="overflow-x:auto"><table id="pmfc"></table></div>
<div id="pmprobe"></div>
</section>
</main><script>
const D=__DATA__,esc=s=>String(s??"").replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const norm=w=>w.toLowerCase().replace(/^'|'$/g,""),wl=s=>(s.match(/[A-Za-z']+/g)||[]).map(norm).filter(Boolean),SA=new Set(wl(D.A)),SB=new Set(wl(D.B));
const origin=t=>esc(t).replace(/[A-Za-z']+/g,m=>{const w=norm(m),a=SA.has(w),b=SB.has(w);return a&&b?m:a?`<span class="w-a">${m}</span>`:b?`<span class="w-b">${m}</span>`:`<span class="w-n">${m}</span>`});
const share=t=>{const ws=wl(t);const c={a:0,b:0,s:0,n:0};ws.forEach(w=>{const a=SA.has(w),b=SB.has(w);c[a&&b?"s":a?"a":b?"b":"n"]++});const n=ws.length||1;return{a:c.a/n,b:c.b/n,s:c.s/n,n:c.n/n}};
const KEYS=["harmonic","bridge","taskspace","vibes"],pick={};KEYS.forEach(k=>{const v=D.methods.filter(m=>m.key===k);pick[k]=v.length?v.length-1-(k==="harmonic"?0:v.length-1):0;if(k!=="harmonic")pick[k]=0});
const full=m=>({texts:[D.A,...m.texts,D.B],ppl:[null,...m.ppl,null]});
const ENDP={A:null,B:null};
let t=.5,timer=null;
function cols(){document.getElementById("cols").innerHTML=KEYS.map(k=>{const vs=D.methods.filter(m=>m.key===k);if(!vs.length)return "";const m=vs[pick[k]],F=full(m),N=F.texts.length-1,i=Math.round(t*N),txt=F.texts[i],s=share(txt),[title,desc]=D.info[k];
  const ppl=F.ppl[i],shown=txt.replace(/\n[ \t]*(\n[ \t]*)+/g,"\n\n").trim();return `<div class="col" style="--cc:var(--c-${k})"><h3>${esc(title)} <small>${i===0?"Humpty Dumpty":i===N?"Jack and Jill":`step ${i} of ${N}`}${ppl!=null?` · ppl ${ppl<100?(+ppl).toFixed(1):Math.round(ppl)}`:""}</small></h3>
  ${vs.length>1?`<select data-k="${k}" aria-label="${esc(title)} variant">${vs.map((v,j)=>`<option value="${j}" ${j===pick[k]?"selected":""}>${esc(v.variant)}</option>`).join("")}</select>`:`<div class="where">${esc(m.variant)}</div>`}
  <div class="desc">${esc(desc)}</div><div class="mix" title="${Math.round(100*s.a)}% Humpty only · ${Math.round(100*s.s)}% both · ${Math.round(100*s.b)}% Jill only · ${Math.round(100*s.n)}% neither"><i style="flex:${s.a};background:var(--a)"></i><i style="flex:${s.s};background:var(--line)"></i><i style="flex:${s.b};background:var(--b)"></i><i style="flex:${s.n};background:var(--mute);opacity:.4"></i></div><pre>${origin(shown)}</pre></div>`}).join("");
 document.querySelectorAll("#cols select").forEach(sel=>sel.onchange=()=>{pick[sel.dataset.k]=+sel.value;draw()})}
function charts(){const W=560,H=250,l=46,r=10,tp=10,b=28,X=v=>l+(W-l-r)*v;
 const axisX=()=>[0,.25,.5,.75,1].map(v=>`<text x="${X(v)}" y="${H-8}" text-anchor="${v===0?"start":v===1?"end":"middle"}">${v===0?"Humpty":v===1?"Jill":v}</text>`).join("")+`<line x1="${X(t)}" x2="${X(t)}" y1="${tp}" y2="${H-b}" stroke="var(--ink)" opacity=".35"/>`;
 let g1="",g2="";const lo=0,hi=Math.log10(6000),Y1=v=>H-b-(H-tp-b)*(Math.log10(Math.max(1,v))-lo)/(hi-lo),Y2=v=>H-b-(H-tp-b)*(v+1)/2;
 for(const v of [1,10,100,1000])g1+=`<line x1="${l}" x2="${W-r}" y1="${Y1(v)}" y2="${Y1(v)}" stroke="var(--line)"/><text x="${l-5}" y="${Y1(v)+4}" text-anchor="end">${v}</text>`;
 for(const v of [-1,-.5,0,.5,1])g2+=`<line x1="${l}" x2="${W-r}" y1="${Y2(v)}" y2="${Y2(v)}" stroke="var(--line)" ${v===0?"":'stroke-dasharray="2 3"'}/><text x="${l-5}" y="${Y2(v)+4}" text-anchor="end">${v>0?"+":""}${v}</text>`;
 const ppA=null;
 for(const k of KEYS){const vs=D.methods.filter(m=>m.key===k);if(!vs.length)continue;const m=vs[pick[k]],F=full(m),N=F.texts.length-1,c=`var(--c-${k})`,w=k==="taskspace"?2.6:2;
  const pp=F.ppl.map((v,i)=>v==null?(i===0?1.9:2.3):v),pts1=pp.map((v,i)=>`${X(i/N).toFixed(1)},${Y1(v).toFixed(1)}`).join(" ");
  const pr=F.texts.map(s=>{const z=share(s);return z.b-z.a}),pts2=pr.map((v,i)=>`${X(i/N).toFixed(1)},${Y2(v).toFixed(1)}`).join(" ");
  g1+=`<polyline points="${pts1}" fill="none" stroke="${c}" stroke-width="${w}"><title>${esc(D.info[k][0])} · ${esc(m.variant)}</title></polyline>`;
  g2+=`<polyline points="${pts2}" fill="none" stroke="${c}" stroke-width="${w}"><title>${esc(D.info[k][0])} · ${esc(m.variant)}</title></polyline>`;
  if(N<=8){g1+=pp.map((v,i)=>`<circle cx="${X(i/N)}" cy="${Y1(v)}" r="3.5" fill="${c}"/>`).join("");g2+=pr.map((v,i)=>`<circle cx="${X(i/N)}" cy="${Y2(v)}" r="3.5" fill="${c}"/>`).join("")}}
 document.getElementById("ppl").innerHTML=g1+axisX();document.getElementById("prog").innerHTML=g2+axisX();
 document.getElementById("ckey").innerHTML=KEYS.filter(k=>D.methods.some(m=>m.key===k)).map(k=>`<span><i style="display:inline-block;width:16px;height:3px;background:var(--c-${k});vertical-align:middle;margin-right:5px"></i>${esc(D.info[k][0])} (${esc(D.methods.filter(m=>m.key===k)[pick[k]].variant)})</span>`).join("")}
function table(){const med=a=>{const s=[...a].filter(v=>v!=null).sort((x,y)=>x-y);return s.length?s[s.length>>1]:null};
 document.getElementById("tab").innerHTML="<tr><th>method</th><th>variant</th><th>steps</th><th>median perplexity, middle texts</th><th>worst perplexity</th><th>steps that move toward Jill</th></tr>"+D.methods.map(m=>{const F=full(m),N=F.texts.length-1,pr=F.texts.map(s=>{const z=share(s);return z.b-z.a}),rises=pr.slice(1).filter((v,i)=>v>pr[i]).length;
  return `<tr><td>${esc(D.info[m.key][0])}</td><td>${esc(m.variant)}</td><td class="n">${N}</td><td class="n">${Math.round(med(m.ppl))}</td><td class="n">${Math.round(Math.max(...m.ppl.filter(v=>v!=null)))}</td><td class="n">${rises} of ${N}</td></tr>`}).join("")}
function draw(){document.getElementById("t").value=Math.round(t*1000);document.getElementById("tl").textContent=`t = ${t.toFixed(2)}`;cols();charts()}
document.getElementById("t").oninput=e=>{t=e.target.value/1000;draw()};
document.getElementById("play").onclick=e=>{if(timer){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}if(t>=1)t=0;e.target.textContent="❚❚ pause";timer=setInterval(()=>{t=Math.min(1,t+0.01);draw();if(t>=1){clearInterval(timer);timer=null;e.target.textContent="▶ play"}},120)};
function plover(){const P=D.plover;if(!P)return;document.getElementById("plover").hidden=false;
 document.getElementById("pmtext").innerHTML=`<span class="wh">[two lines withheld: borrowed from a private hand-written midpoint]</span>\n`+P.lines.map(esc).join("\n");
 document.getElementById("pmstat").textContent=`Perplexity ${P.ppl} · distance to the readout midpoint ${P.d_mid} · the seven differing features split ${P.sides[0]} : ${P.sides[1]} toward Humpty Dumpty`;
 document.getElementById("pmfeat").innerHTML=P.feat.map(f=>{const d=Math.abs(f.a-f.b)>=.5;return `<div class="q ${d?"diff":""}" title="${esc(f.q)}">${esc(f.q)}</div><div class="trk" title="Humpty ${f.a.toFixed(2)} · Jill ${f.b.toFixed(2)} · this poem ${f.m.toFixed(2)}"><i class="a" style="left:calc(7px + (100% - 14px)*${f.a})"></i><i class="b" style="left:calc(7px + (100% - 14px)*${f.b})"></i><i class="m" style="left:calc(7px + (100% - 14px)*${f.m})"></i></div>`}).join("");
 const v=p=>p>.51?"win":p<.49?"loss":"tie";
 document.getElementById("pmfc").innerHTML="<tr><th>against</th><th>which</th><th>p</th><th>result</th><th>its perplexity</th></tr>"+P.fc.map(c=>`<tr><td>${esc(c.group)}</td><td>${esc(c.name)}</td><td class="n">${c.p.toFixed(2)}</td><td class="${v(c.p)}">${v(c.p)}</td><td class="n">${c.ppl<100?c.ppl.toFixed(1):Math.round(c.ppl)}</td></tr>`).join("")+
  `<tr><td colspan="5" style="color:var(--mute)">${["win","tie","loss"].map(k=>`${P.fc.filter(c=>v(c.p)===k).length} ${k}${k==="loss"?"es":"s"}`).join(" · ")}</td></tr>`;
 if(P.probe.length)document.getElementById("pmprobe").innerHTML=`<h3 style="font-size:15px;margin:16px 0 6px">Inside the editor</h3><p class="l" style="margin-top:0">LLaDA's own hidden states (layer 24), two ways: the pooled mean the harmonic chain uses, and exact optimal transport (W2) between the two clouds of token states. Detour 0 means on the straight segment between the rhymes; balance 0 means equally far from each. Read with care: texts that reuse lines from both rhymes (this poem, the vibe-path poems) sit near the segment, while poems in their own words (task space, just ask) sit as far off it as an unrelated poem, though the judges rank them equal. Here, closeness to the line measures shared words, not a midpoint in story.</p><div style="overflow-x:auto"><table><tr><th>text</th><th>perplexity</th><th>pooled detour</th><th>pooled balance</th><th>W2 detour</th><th>W2 balance</th></tr>`+
  P.probe.map(r=>`<tr class="${r.me?"me":""}"><td>${esc(r.name)}</td><td class="n">${r.ppl<100?(+r.ppl).toFixed(1):Math.round(r.ppl)}</td><td class="n">${r.pd.toFixed(2)}</td><td class="n">${r.pb.toFixed(2)}</td><td class="n">${r.wd.toFixed(2)}</td><td class="n">${r.wb.toFixed(2)}</td></tr>`).join("")+"</table></div>"}
draw();table();plover();
</script></body></html>"""

OUT.write_text(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__SITENAV__", site_nav("", "../"))
               .replace("</style>", SITE_NAV_CSS + "</style>", 1))
print(OUT, OUT.stat().st_size, [(m["key"], m["variant"], len(m["texts"])) for m in methods])
