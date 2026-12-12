"""Agent: Plover (Claude Code) · 2026-12-12 · writes docs/lab/bvp-traces.html (a viewer linked from docs/explorer.html)."""
import json
import sys as _sys
_sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from site_nav import SITE_NAV_CSS, site_nav
import glob, os
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
R = str(ROOT / "runs")
OUT = str(ROOT / "docs" / "lab" / "bvp-traces.html")

def rows(f):
    out = []
    for l in open(f):
        try: r = json.loads(l)
        except Exception: continue
        if r.get("final") or "start_dist" in r: continue
        out.append({"t": r.get("round", r.get("step")), "action": r.get("action"), "max": r.get("max_step"),
                    "kl": r.get("kl_action"), "ppl": r.get("ppl"), "texts": r.get("texts"),
                    "dist": r.get("dist_to_goose"), "loss": r.get("loss")})
    return out

pairs = []
for name, run in [("nursery", "bvp-short-nursery"), ("imagist", "bvp-short-imagist"), ("decay", "bvp-short-decay"),
                  ("wit", "bvp-short-wit"), ("jabber-goose", "bvp-1")]:
    d = f"{R}/{run}"
    if not os.path.exists(f"{d}/run-start.json"): continue
    st = json.load(open(f"{d}/run-start.json"))
    names = st.get("names", ["Jabberwocky", "The Goose and the Common"])
    p = {"key": name, "names": names, "A": st["A"], "B": st["B"], "L": st["L"],
         "rounds": st["args"]["rounds"], "runs": {}}
    for f in sorted(glob.glob(f"{d}/*-s*.jsonl")):
        arm, seed = os.path.basename(f)[:-6].rsplit("-s", 1)
        rr = rows(f)
        if rr: p["runs"].setdefault(arm, {})[seed] = rr
    if "string" in p["runs"]:                # skip pairs that were stopped before the string arm ran
        pairs.append(p)

probe = []
for lr in ["0.1", "0.3", "1", "3"]:
    f = f"{R}/bvp-1/cflow-s0.jsonl" if lr == "0.1" else f"{R}/bvp-lrprobe-{lr}/cflow-s0.jsonl"
    if not os.path.exists(f): continue
    r = json.loads(open(f).readline())
    probe.append({"lr": lr, "loss": r["loss"], "dist": r["dist_to_goose"], "pre": r["pre_texts"][0],
                  "post": r["texts"][0], "pre_ppl": r["pre_ppl"][0], "ppl": r["ppl"][0]})

HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Interpolating between poems</title>
<style>
:root{--bg:#fbfaf7;--ink:#1f2328;--mute:#5d646d;--line:#d9d6cf;--card:#fff;--a:#2f6db3;--b:#c2561b;--aw:#dde8f6;--bw:#f7e1d4;--nw:#ebe8e1;--hi:#fde8a8}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--ink:#e6e3dc;--mute:#9aa1aa;--line:#34383e;--card:#1e2126;--a:#6fa4e0;--b:#e08a55;--aw:#1d3350;--bw:#4a2b1a;--nw:#2c2f34;--hi:#5b4a14}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1280px;margin:auto;padding:24px 20px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:30px 0 6px}
p.l{color:var(--mute);max-width:80ch;margin:4px 0 12px}
.ctl{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;margin:12px 0;padding:10px 12px;background:var(--card);border:1px solid var(--line);border-radius:8px}
.ctl label{font-size:13px;color:var(--mute)}
.seg{display:inline-flex}.seg button{font:inherit;font-size:13px;padding:4px 10px;border:1px solid var(--line);background:none;color:var(--ink);cursor:pointer}
.seg button:first-child{border-radius:6px 0 0 6px}.seg button:last-child{border-radius:0 6px 6px 0}.seg button+button{border-left:0}
.seg button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
.sticky{position:sticky;top:0;z-index:3}
input[type=range]{width:200px}
.play{font:inherit;font-size:13px;padding:4px 10px;border:1px solid var(--line);border-radius:6px;background:none;color:var(--ink);cursor:pointer}
.stats{font-size:13px;color:var(--mute)}
.key{display:flex;flex-wrap:wrap;gap:12px;font-size:12.5px;color:var(--mute)}.key span{display:inline-flex;align-items:center;gap:5px}
.sw{display:inline-block;width:12px;height:12px;border-radius:3px}
.chain{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.t{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-width:0}
.t.end{border-style:dashed}
.t h3{font-size:12px;margin:0 0 4px;color:var(--mute);font-weight:600;display:flex;justify-content:space-between;gap:6px}
.mix{display:flex;height:6px;border-radius:3px;overflow:hidden;margin:0 0 6px;gap:1px;background:var(--card)}
.mix i{display:block;height:100%}
.t pre{white-space:pre-wrap;word-break:break-word;font:13px/1.5 ui-monospace,Menlo,monospace;margin:0}
.w-a{background:var(--aw);border-bottom:2px solid var(--a)}.w-b{background:var(--bw);border-bottom:2px dotted var(--b)}.w-n{background:var(--nw);font-style:italic}
mark{background:var(--hi);color:inherit;border-radius:2px}
svg text{fill:var(--mute);font-size:11px}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:900px){.charts{grid-template-columns:1fr}}
.chart{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}.chart h3{margin:0 0 2px;font-size:14px}.chart p{margin:0 0 6px;font-size:12.5px;color:var(--mute)}
table{border-collapse:collapse;font-size:13px}td,th{padding:4px 10px;border-bottom:1px solid var(--line);text-align:right}th:first-child,td:first-child{text-align:left}
.probe{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}@media (max-width:900px){.probe{grid-template-columns:1fr}}
details.old{margin-top:34px}details.old summary{cursor:pointer;font-weight:600}
__SITENAVCSS__</style></head><body><main>__SITENAV__
<h1>Interpolating between poems</h1>
<p class="l">Two poems stay fixed at the ends of a chain. Six texts between them start as a crossfade: position by position, text <i>k</i> takes the second poem's token with probability <i>k</i>/7. Each round, LLaDA erases the quarter of every middle text it is least sure of and fills it back in. <b>refill</b> fills in unguided. <b>string</b> pulls each fill toward the midpoint of its two neighbours' layer-24 states, so the chain is pulled taut between the ends. The shorter poem is padded with blank lines, which a refill can turn into words.</p>

<div class="ctl sticky">
<label>Poems</label><span class="seg" id="pairc"></span>
<label>Arm</label><span class="seg" id="armc"></span>
<label>Seed</label><span class="seg" id="seedc"></span>
</div>

<div class="ctl">
<label>Round</label><button class="play" id="play">▶ play</button><input type="range" id="fr" min="0" max="0" value="0"><span class="stats" id="st"></span>
<label>Colour</label><span class="seg" id="modec"></span>
<span class="key" id="key"></span>
</div>
<div class="chain" id="chain"></div>

<div class="charts">
<div class="chart"><h3>Where the words come from</h3><p id="mixnote">Share of each text's words found only in the first poem, only in the second, in both, or in neither. A good bridge falls from left to right in blue and rises in orange.</p><svg id="mixsvg" viewBox="0 0 520 210" width="100%"></svg></div>
<div class="chart"><h3>Path cost by round</h3><p>Sum of squared steps between neighbours in LLaDA's layer 24. Lower is a straighter path. Dashed: the untouched crossfade.</p><svg id="cost" viewBox="0 0 520 210" width="100%"></svg><div class="key"><span><i class="sw" style="background:var(--a)"></i>refill</span><span><i class="sw" style="background:var(--b)"></i>string</span></div></div>
</div>
<p class="l" id="costnote"></p>

<details class="old"><summary>The gradient (adjoint) arm and its step-size probe, on Jabberwocky</summary>
<p class="l">The loss backpropagated to LLaDA's input embeddings, snapped back to the nearest tokens every 10 steps. Highlighted words differ from Jabberwocky. Distance to the Goose starts at about 0.17 and never falls.</p>
<table id="ptab"></table><div id="probe"></div></details>
</main>
<script>
const D=__DATA__,PR=__PROBE__;
let pi=0,arm="string",seed="0",mode="origin",timer=null,atEnd=true;
const esc=s=>s.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const words=s=>new Set((s.toLowerCase().match(/[a-z']+/g)||[]).map(w=>w.replace(/^'|'$/g,"")).filter(Boolean));
function origin(txt,SA,SB){return txt.replace(/[A-Za-z']+|[^A-Za-z']+/g,m=>{if(!/[A-Za-z]/.test(m))return esc(m);const w=m.toLowerCase().replace(/^'|'$/g,"");
 const a=SA.has(w),b=SB.has(w);return a&&b?esc(m):a?`<span class="w-a">${esc(m)}</span>`:b?`<span class="w-b">${esc(m)}</span>`:`<span class="w-n">${esc(m)}</span>`})}
function share(txt,SA,SB){const ws=(txt.toLowerCase().match(/[a-z']+/g)||[]).map(w=>w.replace(/^'|'$/g,"")).filter(Boolean);const c={a:0,b:0,s:0,n:0};
 for(const w of ws){const a=SA.has(w),b=SB.has(w);c[a&&b?"s":a?"a":b?"b":"n"]++}const n=ws.length||1;return{a:c.a/n,b:c.b/n,s:c.s/n,n:c.n/n,len:ws.length}}
function diff(prev,cur){if(!prev)return esc(cur);const a=prev.split(/(\s+)/),b=cur.split(/(\s+)/),n=a.length,m=b.length,L=Array.from({length:n+1},()=>new Int16Array(m+1));
 for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)L[i][j]=a[i]===b[j]?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
 let i=0,j=0,o="";while(j<m){if(i<n&&a[i]===b[j]){o+=esc(b[j]);i++;j++}else if(i<n&&L[i+1][j]>=L[i][j+1])i++;else{o+=/^\s+$/.test(b[j])?esc(b[j]):"<mark>"+esc(b[j])+"</mark>";j++}}return o}
function seg(id,opts,cur,set){const el=document.getElementById(id);el.innerHTML="";for(const o of opts){const b=document.createElement("button");b.textContent=o.label;b.setAttribute("aria-pressed",cur===o.v);b.onclick=()=>{set(o.v);draw()};el.appendChild(b)}}
const P=()=>D[pi];
function frames(){const r=(P().runs[arm]||{})[seed]||[];const F=r.filter(x=>x.texts);if(arm!=="crossfade"){const cf=((P().runs.crossfade||{})[seed]||[])[0];if(cf&&cf.texts)return[cf,...F]}return F}
const fr=document.getElementById("fr");
function draw(){
 const p=P(),SA=words(p.A),SB=words(p.B);
 seg("pairc",D.map((d,i)=>({label:d.names[0].replace(/^The /,"")+" → "+d.names[1].replace(/^The /,""),v:i})),pi,v=>{pi=v;atEnd=true});
 const arms=["refill","string","crossfade","cstring","cflow"].filter(a=>p.runs[a]);if(!p.runs[arm])arm=arms.includes("string")?"string":arms[0];
 seg("armc",arms.map(a=>({label:a,v:a})),arm,v=>{arm=v;atEnd=true});
 const seeds=Object.keys(p.runs[arm]||{}).sort();if(!seeds.includes(seed))seed=seeds[0];
 seg("seedc",seeds.map(s=>({label:s,v:s})),seed,v=>{seed=v});
 seg("modec",[{label:"by source poem",v:"origin"},{label:"changed this round",v:"diff"}],mode,v=>{mode=v});
 document.getElementById("key").innerHTML=mode==="origin"?`<span><span class="w-a">blue, underlined</span> only in ${esc(p.names[0])}</span><span><span class="w-b">orange, dotted</span> only in ${esc(p.names[1])}</span><span>plain: in both</span><span><span class="w-n">grey italic</span> in neither</span>`:`<span><mark>highlighted</mark> changed since the previous round</span>`;
 const F=frames();fr.max=Math.max(0,F.length-1);if(atEnd||+fr.value>F.length-1)fr.value=fr.max;
 const k=+fr.value,f=F[k]||{texts:[]},pv=k>0?F[k-1]:null;
 const unit=(arm==="cstring"||arm==="cflow")?"step":"round";
 document.getElementById("st").textContent=`${unit} ${f.t??0} of ${unit==="round"?p.rounds:100}`+(f.action!=null?` · cost ${f.action.toFixed(3)}`:"")+(f.ppl?` · mean perplexity ${(f.ppl.reduce((a,b)=>a+b)/f.ppl.length).toFixed(0)}`:"")+(F.length<2&&arm!=="crossfade"?" · still running":"");
 const card=(h,txt,cls,ppl,raw)=>{const s=share(raw,SA,SB);return `<div class="t ${cls}"><h3><span>${h}</span>${ppl!=null?`<span title="perplexity under Qwen2.5-7B">ppl ${ppl<100?ppl.toFixed(1):Math.round(ppl)}</span>`:""}</h3>
  <div class="mix" title="${Math.round(100*s.a)}% first poem · ${Math.round(100*s.s)}% both · ${Math.round(100*s.b)}% second · ${Math.round(100*s.n)}% neither"><i style="flex:${s.a};background:var(--a)"></i><i style="flex:${s.s};background:var(--line)"></i><i style="flex:${s.b};background:var(--b)"></i><i style="flex:${s.n};background:var(--mute);opacity:.45"></i></div><pre>${txt}</pre></div>`};
 const render=(t,i)=>mode==="origin"?origin(t,SA,SB):diff(pv&&pv.texts?pv.texts[i]:null,t);
 let c="",n=0;
 if(arm==="cflow"){c=card(p.names[0],origin(p.A,SA,SB),"end",null,p.A)+card("moving text",render(f.texts[0]||"",0),"",f.ppl&&f.ppl[0],f.texts[0]||"")+card(p.names[1],origin(p.B,SA,SB),"end",null,p.B);n=3}
 else{c=card(p.names[0],origin(p.A,SA,SB),"end",null,p.A);(f.texts||[]).forEach((t,i)=>c+=card("T"+(i+1),render(t,i),"",f.ppl&&f.ppl[i],t));c+=card(p.names[1],origin(p.B,SA,SB),"end",null,p.B);n=(f.texts||[]).length+2}
 const ch=document.getElementById("chain");ch.style.setProperty("--cols",n);ch.innerHTML=c;
 // mix chart for current frame
 {const S=[p.A,...(f.texts||[]),p.B].map(t=>share(t,SA,SB)),W=520,H=210,l=34,r=8,t=8,b=26,bw=(W-l-r)/S.length;let g="";
  for(let v=0;v<=1;v+=.25)g+=`<line x1="${l}" x2="${W-r}" y1="${t+(H-t-b)*(1-v)}" y2="${t+(H-t-b)*(1-v)}" stroke="var(--line)"/><text x="${l-5}" y="${t+(H-t-b)*(1-v)+4}" text-anchor="end">${Math.round(v*100)}%</text>`;
  S.forEach((s,i)=>{let y=H-b;const x=l+i*bw+3,w=bw-6,lab=i===0?"A":i===S.length-1?"B":"T"+i;
   for(const [kk,col,op] of [["a","var(--a)",1],["s","var(--line)",1],["b","var(--b)",1],["n","var(--mute)",.45]]){const h=(H-t-b)*s[kk];if(h>0){g+=`<rect x="${x}" y="${y-h}" width="${w}" height="${Math.max(0,h-1)}" fill="${col}" opacity="${op}" rx="2"><title>${lab}: ${Math.round(100*s[kk])}% ${({a:"first poem only",s:"both",b:"second poem only",n:"neither"})[kk]}</title></rect>`;y-=h}}
   g+=`<text x="${x+w/2}" y="${H-8}" text-anchor="middle">${lab}</text>`});
  document.getElementById("mixsvg").innerHTML=g}
 // cost chart
 {const s=document.getElementById("cost"),W=520,H=210,Pd={l:40,r:10,t:10,b:28},R=a=>((p.runs[a]||{})[seed]||[]).filter(r=>r.action!=null);
  const cf=R("crossfade")[0],all=[...R("refill"),...R("string")].map(r=>r.action).concat(cf?[cf.action]:[]);
  if(!all.length){s.innerHTML="";return}
  const ymax=Math.max(...all)*1.08,T=p.rounds,x=tt=>Pd.l+(W-Pd.l-Pd.r)*tt/T,y=v=>H-Pd.b-(H-Pd.t-Pd.b)*v/ymax;let g="";
  for(let q=0;q<=4;q++){const v=ymax*q/4;g+=`<line x1="${Pd.l}" x2="${W-Pd.r}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${Pd.l-6}" y="${y(v)+4}" text-anchor="end">${v.toFixed(2)}</text>`}
  for(let q=0;q<=T;q+=T>20?5:3)g+=`<text x="${x(q)}" y="${H-8}" text-anchor="middle">${q}</text>`;
  if(cf)g+=`<line x1="${Pd.l}" x2="${W-Pd.r}" y1="${y(cf.action)}" y2="${y(cf.action)}" stroke="var(--mute)" stroke-dasharray="4 4" stroke-width="1.5"/>`;
  if(unit==="round"&&f.t!=null)g+=`<line x1="${x(f.t)}" x2="${x(f.t)}" y1="${Pd.t}" y2="${H-Pd.b}" stroke="var(--ink)" opacity=".25"/>`;
  for(const [a,col] of [["refill","var(--a)"],["string","var(--b)"]]){const rr=R(a);if(!rr.length)continue;g+=`<polyline points="${rr.map(r=>`${x(r.t)},${y(r.action)}`).join(" ")}" fill="none" stroke="${col}" stroke-width="2"/>`;
   for(const r of rr)g+=`<circle cx="${x(r.t)}" cy="${y(r.action)}" r="7" fill="transparent"><title>${a} round ${r.t}: cost ${r.action.toFixed(3)}</title></circle>`}
  s.innerHTML=g;
  const lr=R("refill").at(-1),ls=R("string").at(-1);
  document.getElementById("costnote").textContent=lr&&ls?`${p.names[0]} → ${p.names[1]}, seed ${seed}, latest round: string ${ls.action.toFixed(3)} (round ${ls.t}), refill ${lr.action.toFixed(3)} (round ${lr.t})`+(cf?`, crossfade ${cf.action.toFixed(3)}.`:"."):""}
}
fr.oninput=()=>{atEnd=+fr.value>=+fr.max;draw()};
document.getElementById("play").onclick=e=>{if(timer){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}
 if(+fr.value>=+fr.max)fr.value=0;atEnd=false;e.target.textContent="❚❚ pause";timer=setInterval(()=>{if(+fr.value>=+fr.max){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}fr.value=+fr.value+1;atEnd=+fr.value>=+fr.max;draw()},700)};
draw();
document.getElementById("ptab").innerHTML="<tr><th>step size</th><th>loss after 10 steps</th><th>distance to Goose</th><th>ppl before snap</th><th>ppl after refill</th></tr>"+PR.map(p=>`<tr><td>${p.lr}${p.lr==="0.1"?" (original)":""}</td><td>${p.loss.toFixed(3)}</td><td>${p.dist.toFixed(4)}</td><td>${p.pre_ppl}</td><td>${p.ppl}</td></tr>`).join("");
document.getElementById("probe").innerHTML=PR.map(p=>`<h3 style="font-size:14px;margin:18px 0 6px">step ${p.lr}</h3><div class="probe"><div class="t"><h3><span>before snap</span><span>ppl ${p.pre_ppl}</span></h3><pre>${diff(D.at(-1).A,p.pre)}</pre></div><div class="t"><h3><span>after refill</span><span>ppl ${p.ppl}</span></h3><pre>${diff(D.at(-1).A,p.post)}</pre></div></div>`).join("");
</script></body></html>"""
open(OUT, "w").write(HTML.replace("__DATA__", json.dumps(pairs, ensure_ascii=False)).replace("__PROBE__", json.dumps(probe, ensure_ascii=False)).replace("__SITENAV__", site_nav("", "../")).replace("__SITENAVCSS__", SITE_NAV_CSS))
print(OUT, os.path.getsize(OUT), [(p["key"], {a: len(v) for a, v in p["runs"].items()}) for p in pairs])
