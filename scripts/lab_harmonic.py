"""Agent: Plover (Claude Code) · 2026-12-12 · writes docs/lab/harmonic-paths.html (a viewer linked from docs/explorer.html)."""
import json
import sys as _sys
_sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from site_nav import SITE_NAV_CSS, site_nav
import glob, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
R = str(ROOT / "runs")
OUT = str(ROOT / "docs" / "lab" / "harmonic-paths.html")
include_smoke = "--smoke" in sys.argv

pairs = []
for d in sorted(glob.glob(f"{R}/harm-*")):
    if not os.path.isdir(d) or not os.path.exists(f"{d}/run-start.json"): continue
    if d.endswith("smoke") and not include_smoke: continue
    st = json.load(open(f"{d}/run-start.json"))
    k = os.path.basename(d)
    note = ("from a written path" if st.get("init") else "before the fluency fix" if k == "harm-nursery" else "fluency fixed" if k.endswith("-v2") else "")
    p = {"key": k, "names": st["names"], "note": note, "A": st["A"], "B": st["B"], "L": st["L"], "runs": {}}
    for f in sorted(glob.glob(f"{d}/*-s*.jsonl")):
        arm, seed = os.path.basename(f)[:-6].rsplit("-s", 1)
        rows, done = [], False
        for l in open(f):
            try: r = json.loads(l)
            except Exception: continue
            if r.get("final"): done = True; continue
            rows.append({k: r.get(k) for k in ["level", "sweep", "global", "acc", "changed", "J", "nd", "length", "resid",
                                               "steps", "nll", "texts", "ppl", "frac"]})
        stopped = not done and time.time() - os.path.getmtime(f) > 3600  # unfinished and silent for an hour
        if rows: p["runs"].setdefault(arm, {})[seed] = {"rows": rows, "done": done, "stopped": stopped}
    if p["runs"] and not all(r["done"] for a in p["runs"].values() for r in a.values()):
        live = any(not r["done"] and not r["stopped"] for a in p["runs"].values() for r in a.values())
        p["note"] = ", ".join(x for x in (p["note"], "running" if live else "stopped early") if x)
    if p["runs"]: pairs.append(p)

HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Harmonic paths between poems</title>
<style>
:root{--bg:#fbfaf7;--ink:#1f2328;--mute:#5d646d;--line:#d9d6cf;--card:#fff;--a:#2f6db3;--b:#c2561b;--aw:#dde8f6;--bw:#f7e1d4;--nw:#ebe8e1;--hi:#fde8a8}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--ink:#e6e3dc;--mute:#9aa1aa;--line:#34383e;--card:#1e2126;--a:#6fa4e0;--b:#e08a55;--aw:#1d3350;--bw:#4a2b1a;--nw:#2c2f34;--hi:#5b4a14}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1280px;margin:auto;padding:24px 20px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 6px}
p.l{color:var(--mute);max-width:84ch;margin:4px 0 12px}
.ctl{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;margin:12px 0;padding:10px 12px;background:var(--card);border:1px solid var(--line);border-radius:8px}
.sticky{position:sticky;top:0;z-index:3}
.ctl label{font-size:13px;color:var(--mute)}
.seg{display:inline-flex}.seg button{font:inherit;font-size:13px;padding:4px 10px;border:1px solid var(--line);background:none;color:var(--ink);cursor:pointer}
.seg button:first-child{border-radius:6px 0 0 6px}.seg button:last-child{border-radius:0 6px 6px 0}.seg button+button{border-left:0}
.seg button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
input[type=range]{width:240px}
.play{font:inherit;font-size:13px;padding:4px 10px;border:1px solid var(--line);border-radius:6px;background:none;color:var(--ink);cursor:pointer}
.stats{font-size:13px;color:var(--mute)}
.key{display:flex;flex-wrap:wrap;gap:12px;font-size:12.5px;color:var(--mute)}.key span{display:inline-flex;align-items:center;gap:5px}
.sw{display:inline-block;width:12px;height:12px;border-radius:3px}
.chain{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px}
.t{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-width:0}
.t.end{border-style:dashed}
.t h3{font-size:12px;margin:0 0 4px;color:var(--mute);font-weight:600;display:flex;justify-content:space-between;gap:6px}
.mix{display:flex;height:6px;border-radius:3px;overflow:hidden;margin:0 0 6px;gap:1px}
.mix i{display:block;height:100%}
.t pre{white-space:pre-wrap;word-break:break-word;font:13px/1.5 ui-monospace,Menlo,monospace;margin:0}
.t .sub{font-size:11.5px;color:var(--mute);margin-top:6px}
.w-a{background:var(--aw);border-bottom:2px solid var(--a)}.w-b{background:var(--bw);border-bottom:2px dotted var(--b)}.w-n{background:var(--nw);font-style:italic}
mark{background:var(--hi);color:inherit;border-radius:2px}
svg text{fill:var(--mute);font-size:11px}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}@media(max-width:900px){.charts{grid-template-columns:1fr}}
.chart{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}.chart h3{margin:0 0 2px;font-size:14px}.chart p{margin:0 0 6px;font-size:12.5px;color:var(--mute)}
.wide{grid-column:1/-1}
__SITENAVCSS__</style></head><body><main>__SITENAV__
<h1>Harmonic paths between poems</h1>
<p class="l">Two poems are fixed at the ends of a chain of 50 steps. Each node is pulled toward the average of its two neighbours in LLaDA's layer 24, but only among fluent texts: a proposal (erase the node's least settled tokens, let LLaDA refill them pulled toward that average) is kept only if it lowers <i>distance to the neighbours' average</i> (in units of the current step) plus <i>β × LLaDA's surprise</i> at the node. Every kept proposal lowers the chain's total energy, so it has to settle. The chain is relaxed coarse to fine: 3 steps, then 6, 12, 25, 50, each new node starting as a word-by-word blend of the two settled nodes around it. <b>flat</b> starts at 50 steps straight from the crossfade, with the same number of node updates. The chain marked <i>from a written path</i> starts instead at 6 steps from five poems a chat model wrote to morph one rhyme into the other, then refines the same way.</p>

<div class="ctl sticky">
<label>Poems</label><span class="seg" id="pairc"></span>
<label>Arm</label><span class="seg" id="armc"></span>
<label>Seed</label><span class="seg" id="seedc"></span>
</div>
<div class="ctl">
<label>Sweep</label><button class="play" id="play">▶ play</button><input type="range" id="fr" min="0" max="0" value="0"><span class="stats" id="st"></span>
<label>Colour</label><span class="seg" id="modec"></span>
<span class="key" id="key"></span>
</div>
<div class="chain" id="chain"></div>

<div class="charts">
<div class="chart wide"><h3>All nodes: where the words come from</h3><p id="mixnote">Every node of the chain at this sweep, left to right. Share of its words found only in the first poem (blue), in both (grey), only in the second (orange), or in neither (pale). The five nodes shown above are marked.</p><svg id="mixsvg" viewBox="0 0 900 190" width="100%"></svg></div>
<div class="chart"><h3>Step sizes along the chain</h3><p>Squared layer-24 distance between neighbours. A harmonic path spaces its nodes evenly, so this should flatten as it settles.</p><svg id="stepsvg" viewBox="0 0 520 190" width="100%"></svg></div>
<div class="chart"><h3>LLaDA's surprise at each node</h3><p>Mean nats per blanked token (the potential in the objective). The ends are the poems themselves.</p><svg id="nllsvg" viewBox="0 0 520 190" width="100%"></svg></div>
<div class="chart"><h3>Path energy by sweep</h3><p>N × sum of squared steps: comparable across levels (for an evenly sampled path it tends to the squared path length). Vertical lines mark refinements.</p><svg id="ndsvg" viewBox="0 0 520 190" width="100%"></svg></div>
<div class="chart"><h3>Settling</h3><p>Share of proposals kept (dark line) and mean surprise as a share of its highest value (light line; exact values on hover). A settled level keeps few proposals.</p><svg id="accsvg" viewBox="0 0 520 190" width="100%"></svg></div>
</div>
</main>
<script>
const D=__DATA__;
let pi=0,arm="multigrid",seed="0",mode="origin",timer=null,atEnd=true;
const esc=s=>s.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const norm=w=>w.toLowerCase().replace(/^'|'$/g,"");
const words=s=>new Set((s.match(/[A-Za-z']+/g)||[]).map(norm).filter(Boolean));
function origin(txt,SA,SB){return txt.replace(/[A-Za-z']+|[^A-Za-z']+/g,m=>{if(!/[A-Za-z]/.test(m))return esc(m);const w=norm(m),a=SA.has(w),b=SB.has(w);
 return a&&b?esc(m):a?`<span class="w-a">${esc(m)}</span>`:b?`<span class="w-b">${esc(m)}</span>`:`<span class="w-n">${esc(m)}</span>`})}
function share(txt,SA,SB){const ws=(txt.match(/[A-Za-z']+/g)||[]).map(norm).filter(Boolean),c={a:0,b:0,s:0,n:0};for(const w of ws){const a=SA.has(w),b=SB.has(w);c[a&&b?"s":a?"a":b?"b":"n"]++}const n=ws.length||1;return{a:c.a/n,b:c.b/n,s:c.s/n,n:c.n/n}}
function diff(prev,cur){if(!prev)return esc(cur);const a=prev.split(/(\s+)/),b=cur.split(/(\s+)/),n=a.length,m=b.length,L=Array.from({length:n+1},()=>new Int16Array(m+1));
 for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)L[i][j]=a[i]===b[j]?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
 let i=0,j=0,o="";while(j<m){if(i<n&&a[i]===b[j]){o+=esc(b[j]);i++;j++}else if(i<n&&L[i+1][j]>=L[i][j+1])i++;else{o+=/^\s+$/.test(b[j])?esc(b[j]):"<mark>"+esc(b[j])+"</mark>";j++}}return o}
function seg(id,opts,cur,set){const el=document.getElementById(id);el.innerHTML="";for(const o of opts){const b=document.createElement("button");b.textContent=o.label;b.setAttribute("aria-pressed",cur===o.v);b.onclick=()=>{set(o.v);draw()};el.appendChild(b)}}
const fr=document.getElementById("fr");
function axis(W,H,Pd,ymin,ymax,fmt){let g="";for(let q=0;q<=4;q++){const v=ymin+(ymax-ymin)*q/4,y=H-Pd.b-(H-Pd.t-Pd.b)*q/4;g+=`<line x1="${Pd.l}" x2="${W-Pd.r}" y1="${y}" y2="${y}" stroke="var(--line)"/><text x="${Pd.l-6}" y="${y+4}" text-anchor="end">${fmt(v)}</text>`}return g}
function draw(){
 const p=D[pi],SA=words(p.A),SB=words(p.B);
 seg("pairc",D.map((d,i)=>({label:d.names[0].replace(/^The /,"")+" → "+d.names[1].replace(/^The /,"")+(d.note?` (${d.note})`:""),v:i})),pi,v=>{pi=v;atEnd=true});
 const arms=Object.keys(p.runs).sort((a,b)=>a==="multigrid"?-1:1);if(!p.runs[arm])arm=arms[0];
 seg("armc",arms.map(a=>({label:a,v:a})),arm,v=>{arm=v;atEnd=true});
 const seeds=Object.keys(p.runs[arm]).sort();if(!seeds.includes(seed))seed=seeds[0];
 seg("seedc",seeds.map(s=>({label:s+(p.runs[arm][s].done?"":p.runs[arm][s].stopped?" (stopped)":" (running)"),v:s})),seed,v=>{seed=v;atEnd=true});
 seg("modec",[{label:"by source poem",v:"origin"},{label:"changed this sweep",v:"diff"}],mode,v=>{mode=v});
 document.getElementById("key").innerHTML=mode==="origin"?`<span><span class="w-a">blue</span> only in ${esc(p.names[0])}</span><span><span class="w-b">orange</span> only in ${esc(p.names[1])}</span><span>plain: both</span><span><span class="w-n">grey italic</span> neither</span>`:`<span><mark>highlighted</mark> changed since the previous sweep</span>`;
 const run=p.runs[arm][seed],R=run.rows;fr.max=R.length-1;if(atEnd||+fr.value>R.length-1)fr.value=fr.max;
 const k=+fr.value,f=R[k],pv=k>0&&R[k-1].level===f.level?R[k-1]:null,N=f.level;
 document.getElementById("st").textContent=`${N} steps, sweep ${f.sweep}${f.sweep===0?" (just refined)":""} · kept ${f.acc==null?"–":Math.round(100*f.acc)+"%"} · path energy ${f.nd.toFixed(3)} · mean surprise ${(f.nll.reduce((a,b)=>a+b)/f.nll.length).toFixed(2)}`+(run.done?"":run.stopped?" · stopped before the end":" · still running");
 // pick nodes: ends + 5 at t=1/6..5/6
 const all=[p.A,...f.texts,p.B],pick=[0];for(let q=1;q<=5;q++){const kk=Math.round(q/6*N);if(!pick.includes(kk)&&kk>0&&kk<N)pick.push(kk)}pick.push(N);
 const card=(idx)=>{const t=all[idx],end=idx===0||idx===N,s=share(t,SA,SB);const body=end||mode==="origin"?origin(t,SA,SB):diff(pv?[p.A,...pv.texts,p.B][idx]:null,t);
  const ppl=f.ppl&&!end?f.ppl[idx-1]:null,nl=!end?f.nll[idx-1]:null;
  return `<div class="t ${end?"end":""}"><h3><span>${idx===0?esc(p.names[0]):idx===N?esc(p.names[1]):`node ${idx} of ${N}`}</span>${ppl!=null?`<span title="perplexity under Qwen2.5-7B, held out">ppl ${ppl<100?ppl.toFixed(1):Math.round(ppl)}</span>`:""}</h3>
  <div class="mix" title="${Math.round(100*s.a)}% first · ${Math.round(100*s.s)}% both · ${Math.round(100*s.b)}% second · ${Math.round(100*s.n)}% neither"><i style="flex:${s.a};background:var(--a)"></i><i style="flex:${s.s};background:var(--line)"></i><i style="flex:${s.b};background:var(--b)"></i><i style="flex:${s.n};background:var(--mute);opacity:.4"></i></div>
  <pre>${body}</pre>${nl!=null?`<div class="sub">t = ${(idx/N).toFixed(2)} · surprise ${nl.toFixed(2)}</div>`:""}</div>`};
 document.getElementById("chain").innerHTML=pick.map(card).join("");
 // dense mix strip
 {const S=all.map(t=>share(t,SA,SB)),W=900,H=190,l=34,r=6,tp=8,b=22,bw=(W-l-r)/S.length;let g=axis(W,H,{l,r,t:tp,b},0,1,v=>Math.round(v*100)+"%");
  S.forEach((s,i)=>{let y=H-b;const x=l+i*bw+(bw>6?1:0),w=Math.max(1,bw-(bw>6?2:0.5));
   for(const [kk,col,op] of [["a","var(--a)",1],["s","var(--line)",1],["b","var(--b)",1],["n","var(--mute)",.4]]){const h=(H-tp-b)*s[kk];if(h>0){g+=`<rect x="${x}" y="${y-h}" width="${w}" height="${h}" fill="${col}" opacity="${op}"><title>node ${i}: ${Math.round(100*s[kk])}% ${({a:"first poem only",s:"both",b:"second poem only",n:"neither"})[kk]}</title></rect>`;y-=h}}
   if(pick.includes(i))g+=`<text x="${x+w/2}" y="${H-6}" text-anchor="middle">▲</text>`});
  document.getElementById("mixsvg").innerHTML=g}
 // step profile
 {const st=f.steps,W=520,H=190,Pd={l:40,r:8,t:8,b:22},ym=Math.max(...st)*1.1,bw=(W-Pd.l-Pd.r)/st.length;let g=axis(W,H,Pd,0,ym,v=>v.toFixed(3));
  st.forEach((v,i)=>{const h=(H-Pd.t-Pd.b)*v/ym;g+=`<rect x="${Pd.l+i*bw+0.5}" y="${H-Pd.b-h}" width="${Math.max(1,bw-1)}" height="${h}" fill="var(--ink)" opacity=".7"><title>step ${i}→${i+1}: ${v.toFixed(4)}</title></rect>`});
  const mean=st.reduce((a,b)=>a+b)/st.length,y=H-Pd.b-(H-Pd.t-Pd.b)*mean/ym;g+=`<line x1="${Pd.l}" x2="${W-Pd.r}" y1="${y}" y2="${y}" stroke="var(--b)" stroke-dasharray="4 3"/><text x="${W-Pd.r}" y="${y-4}" text-anchor="end">mean</text>`;
  document.getElementById("stepsvg").innerHTML=g}
 // nll profile
 {const nl=f.nll,W=520,H=190,Pd={l:40,r:8,t:8,b:22},ym=Math.max(...nl,1)*1.1,bw=(W-Pd.l-Pd.r)/nl.length;let g=axis(W,H,Pd,0,ym,v=>v.toFixed(1));
  nl.forEach((v,i)=>{const h=(H-Pd.t-Pd.b)*v/ym;g+=`<rect x="${Pd.l+i*bw+0.5}" y="${H-Pd.b-h}" width="${Math.max(1,bw-1)}" height="${h}" fill="var(--a)" opacity=".8"><title>node ${i+1}: ${v.toFixed(2)} nats/token</title></rect>`});
  document.getElementById("nllsvg").innerHTML=g}
 // convergence charts
 const W=520,H=190,Pd={l:44,r:8,t:8,b:22},G=R.length-1,x=i=>Pd.l+(W-Pd.l-Pd.r)*(G?i/G:0);
 const lv=R.map((r,i)=>r.sweep===0&&i>0?`<line x1="${x(i)}" x2="${x(i)}" y1="${Pd.t}" y2="${H-Pd.b}" stroke="var(--line)"/><text x="${x(i)+3}" y="${Pd.t+10}" text-anchor="start">${r.level}</text>`:"").join("");
 const cur=`<line x1="${x(k)}" x2="${x(k)}" y1="${Pd.t}" y2="${H-Pd.b}" stroke="var(--ink)" opacity=".3"/>`;
 {const v=R.map(r=>r.nd),ym=Math.max(...v)*1.08,y=q=>H-Pd.b-(H-Pd.t-Pd.b)*q/ym;let g=axis(W,H,Pd,0,ym,q=>q.toFixed(2))+lv+cur;
  g+=`<polyline points="${v.map((q,i)=>`${x(i)},${y(q)}`).join(" ")}" fill="none" stroke="var(--b)" stroke-width="2"/>`;
  v.forEach((q,i)=>g+=`<circle cx="${x(i)}" cy="${y(q)}" r="6" fill="transparent"><title>${R[i].level} steps, sweep ${R[i].sweep}: ${q.toFixed(3)}</title></circle>`);
  document.getElementById("ndsvg").innerHTML=g}
 {const ym=1,y=q=>H-Pd.b-(H-Pd.t-Pd.b)*q/ym;let g=axis(W,H,Pd,0,1,q=>Math.round(q*100)+"%")+lv+cur;
  const nlm=R.map(r=>r.nll.reduce((a,b)=>a+b)/r.nll.length),nmax=Math.max(...nlm);
  g+=`<polyline points="${nlm.map((q,i)=>`${x(i)},${y(q/nmax)}`).join(" ")}" fill="none" stroke="var(--a)" stroke-width="2" opacity=".5"/>`;
  const pts=R.map((r,i)=>r.acc==null?null:`${x(i)},${y(r.acc)}`).filter(Boolean);g+=`<polyline points="${pts.join(" ")}" fill="none" stroke="var(--ink)" stroke-width="2"/>`;
  R.forEach((r,i)=>g+=`<circle cx="${x(i)}" cy="${y(r.acc??0)}" r="6" fill="transparent"><title>${r.level} steps, sweep ${r.sweep}: kept ${r.acc==null?"–":Math.round(100*r.acc)+"%"}, mean surprise ${nlm[i].toFixed(2)}</title></circle>`);
  document.getElementById("accsvg").innerHTML=g}
}
fr.oninput=()=>{atEnd=+fr.value>=+fr.max;draw()};
document.getElementById("play").onclick=e=>{if(timer){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}
 if(+fr.value>=+fr.max)fr.value=0;atEnd=false;e.target.textContent="❚❚ pause";timer=setInterval(()=>{if(+fr.value>=+fr.max){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}fr.value=+fr.value+1;atEnd=+fr.value>=+fr.max;draw()},600)};
if(D.length)draw();else document.querySelector("main").insertAdjacentHTML("beforeend","<p>No runs yet.</p>");
</script></body></html>"""
open(OUT, "w").write(HTML.replace("__DATA__", json.dumps(pairs, ensure_ascii=False)).replace("__SITENAV__", site_nav("", "../")).replace("__SITENAVCSS__", SITE_NAV_CSS))
print(OUT, os.path.getsize(OUT), [(p["key"], {a: {s: len(v["rows"]) for s, v in r.items()} for a, r in p["runs"].items()}) for p in pairs])
