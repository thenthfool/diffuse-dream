"""Agent: Plover (Claude Code) · 2026-12-12 · writes docs/lab/bridge.html (a viewer linked from docs/explorer.html).

The Schrödinger-bridge runs (dream/bridge.py): each node is shown as an ensemble, every path's text stacked, because a
node of the bridge is a distribution over texts, not one text.

  python3 scripts/lab_bridge.py
"""
import glob
import json
import sys as _sys
_sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from site_nav import SITE_NAV_CSS, site_nav
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "lab" / "bridge.html"

runs = []
for d in sorted(glob.glob(str(ROOT / "runs" / "bridge-*"))):
    if (d.endswith("smoke") and "--smoke" not in sys.argv) or not os.path.exists(f"{d}/run-start.json"):
        continue
    st = json.load(open(f"{d}/run-start.json"))
    for f in sorted(glob.glob(f"{d}/bridge-s*.jsonl")):
        rows, done = [], False
        for l in open(f):
            try:
                r = json.loads(l)
            except Exception:
                continue
            if r.get("final"):
                done = True
                continue
            rows.append({k: r.get(k) for k in ["level", "sweep", "global", "eps", "acc", "action", "d_mean", "texts", "ppl",
                                               "energy", "energy_mean_path"]})
        if rows:
            runs.append({"key": f"{os.path.basename(d)} · seed {os.path.basename(f)[8:-6]}", "names": st["names"], "A": st["A"],
                         "B": st["B"], "lam": st.get("lambda"), "args": st["args"], "rows": rows, "done": done})

HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Schrödinger bridges between poems</title>
<style>
:root{--bg:#fbfaf7;--ink:#1f2328;--mute:#5d646d;--line:#d9d6cf;--card:#fff;--a:#2f6db3;--b:#c2561b;--aw:#dde8f6;--bw:#f7e1d4;--nw:#ebe8e1;--p0:#2f6db3;--p1:#c2561b;--p2:#2b8a3e;--p3:#8a3ffc}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--ink:#e6e3dc;--mute:#9aa1aa;--line:#34383e;--card:#1e2126;--a:#6fa4e0;--b:#e08a55;--aw:#1d3350;--bw:#4a2b1a;--nw:#2c2f34;--p0:#6fa4e0;--p1:#e08a55;--p2:#69db7c;--p3:#b197fc}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1280px;margin:auto;padding:24px 20px 60px}
h1{font-size:24px;margin:0 0 4px}p.l{color:var(--mute);max-width:86ch;margin:4px 0 12px}
.ctl{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;margin:12px 0;padding:10px 12px;background:var(--card);border:1px solid var(--line);border-radius:8px}
.ctl label{font-size:13px;color:var(--mute)}input[type=range]{width:240px}
.seg{display:inline-flex}.seg button{font:inherit;font-size:13px;padding:4px 10px;border:1px solid var(--line);background:none;color:var(--ink);cursor:pointer}
.seg button:first-child{border-radius:6px 0 0 6px}.seg button:last-child{border-radius:0 6px 6px 0}.seg button+button{border-left:0}.seg button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
.play{font:inherit;font-size:13px;padding:4px 10px;border:1px solid var(--line);border-radius:6px;background:none;color:var(--ink);cursor:pointer}
.stats{font-size:13px;color:var(--mute)}.key{display:flex;flex-wrap:wrap;gap:12px;font-size:12.5px;color:var(--mute)}
.chain{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px}
.t{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-width:0}.t.end{border-style:dashed}
.t h3{font-size:12px;margin:0 0 6px;color:var(--mute);font-weight:600}
.t pre{white-space:pre-wrap;word-break:break-word;font:12.5px/1.45 ui-monospace,Menlo,monospace;margin:0 0 6px;padding:0 0 6px 7px;border-left:3px solid var(--line);border-bottom:1px dashed var(--line)}
.t pre:last-child{border-bottom:0;margin-bottom:0}
.t pre small{display:block;font:11px system-ui;color:var(--mute);margin-top:2px}
.w-a{background:var(--aw);border-bottom:2px solid var(--a)}.w-b{background:var(--bw);border-bottom:2px dotted var(--b)}.w-n{background:var(--nw);font-style:italic}
svg text{fill:var(--mute);font-size:11px}.charts{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}@media(max-width:900px){.charts{grid-template-columns:1fr}}
.chart{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}.chart h3{margin:0 0 2px;font-size:14px}.chart p{margin:0 0 6px;font-size:12.5px;color:var(--mute)}.wide{grid-column:1/-1}
__SITENAVCSS__</style></head><body><main>
__SITENAV__
<h1>Schrödinger bridges between poems</h1>
<p class="l">LLaDA's own erase-and-refill step is the reference process. A path from one poem to the other is a sample of that chain conditioned on both ends: each step costs λ per changed token plus LLaDA's surprise at the new tokens. Several paths run at once, so each node below is a small <i>ensemble</i>, every path's text stacked: a node of the bridge is a distribution over texts. Sampled by Metropolis–Hastings with switch moves (take the other neighbour's token where they disagree) and refill moves, coarse to fine.</p>
<div class="ctl"><label>Run</label><span class="seg" id="runc"></span></div>
<div class="ctl"><label>Sweep</label><button class="play" id="play">▶ play</button><input type="range" id="fr" min="0" max="0" value="0"><span class="stats" id="st"></span>
<span class="key"><span><span class="w-a">blue</span> only in the first poem</span><span><span class="w-b">orange</span> only in the second</span><span>plain: both</span><span><span class="w-n">grey italic</span> neither</span></span></div>
<div class="chain" id="chain"></div>
<div class="charts">
<div class="chart wide"><h3>Word mix along the chain, averaged over the paths</h3><p>Share of each node's words found only in the first poem, in both, only in the second, or in neither.</p><svg id="mix" viewBox="0 0 900 180" width="100%"></svg></div>
<div class="chart"><h3>Path action by sweep</h3><p>Σ cost of each step, one line per path (lower is a more likely path). Vertical lines mark refinements.</p><svg id="act" viewBox="0 0 520 200" width="100%"></svg></div>
<div class="chart"><h3>Proposals kept</h3><p>Share of proposals accepted per sweep; the temperature anneals to 1 within each level.</p><svg id="acc" viewBox="0 0 520 200" width="100%"></svg></div>
</div></main>
<script>
const D=__DATA__;let ri=0,timer=null,atEnd=true;const fr=document.getElementById("fr");
const esc=s=>s.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));const norm=w=>w.toLowerCase().replace(/^'|'$/g,"");
const words=s=>new Set((s.match(/[A-Za-z']+/g)||[]).map(norm).filter(Boolean));
function origin(t,SA,SB){return t.replace(/[A-Za-z']+|[^A-Za-z']+/g,m=>{if(!/[A-Za-z]/.test(m))return esc(m);const w=norm(m),a=SA.has(w),b=SB.has(w);return a&&b?esc(m):a?`<span class="w-a">${esc(m)}</span>`:b?`<span class="w-b">${esc(m)}</span>`:`<span class="w-n">${esc(m)}</span>`})}
function share(t,SA,SB){const ws=(t.match(/[A-Za-z']+/g)||[]).map(norm).filter(Boolean),c={a:0,b:0,s:0,n:0};for(const w of ws){const a=SA.has(w),b=SB.has(w);c[a&&b?"s":a?"a":b?"b":"n"]++}const n=ws.length||1;return{a:c.a/n,b:c.b/n,s:c.s/n,n:c.n/n}}
const PC=["var(--p0)","var(--p1)","var(--p2)","var(--p3)","var(--mute)","var(--ink)"];
function axis(W,H,Pd,y0,y1,f){let g="";for(let q=0;q<=4;q++){const v=y0+(y1-y0)*q/4,y=H-Pd.b-(H-Pd.t-Pd.b)*q/4;g+=`<line x1="${Pd.l}" x2="${W-Pd.r}" y1="${y}" y2="${y}" stroke="var(--line)"/><text x="${Pd.l-6}" y="${y+4}" text-anchor="end">${f(v)}</text>`}return g}
function draw(){const run=D[ri],R=run.rows,SA=words(run.A),SB=words(run.B);
 const rc=document.getElementById("runc");rc.innerHTML="";D.forEach((d,i)=>{const b=document.createElement("button");b.textContent=d.key+(d.done?"":" (running)");b.setAttribute("aria-pressed",i===ri);b.onclick=()=>{ri=i;atEnd=true;draw()};rc.appendChild(b)});
 fr.max=R.length-1;if(atEnd||+fr.value>R.length-1)fr.value=fr.max;const f=R[+fr.value],N=f.level,P=f.texts.length;
 const am=f.action.reduce((a,b)=>a+b,0)/P;document.getElementById("st").textContent=`${N} steps, sweep ${f.sweep}${f.eps?` · ε ${f.eps}`:""} · kept ${f.acc==null?"–":Math.round(100*f.acc)+"%"} · mean action ${am.toFixed(1)} · ${f.d_mean.toFixed(2)} tokens changed per step`+(run.done?"":" · still running");
 const pick=[0];for(let q=1;q<=5;q++){const k=Math.round(q/6*N);if(k>0&&k<N&&!pick.includes(k))pick.push(k)}pick.push(N);
 document.getElementById("chain").innerHTML=pick.map(k=>{if(k===0||k===N){const t=k===0?run.A:run.B;return `<div class="t end"><h3>${esc(run.names[k===0?0:1])}</h3><pre>${origin(t,SA,SB)}</pre></div>`}
  return `<div class="t"><h3>node ${k} of ${N} · ${P} paths</h3>${f.texts.map((p,j)=>`<pre style="border-left-color:${PC[j%PC.length]}">${origin(p[k-1],SA,SB)}${f.ppl?`<small>path ${j+1} · ppl ${Math.round(f.ppl[j][k-1])}</small>`:`<small>path ${j+1}</small>`}</pre>`).join("")}</div>`}).join("");
 {const W=900,H=180,l=34,r=6,t=8,b=20,n=N+1,bw=(W-l-r)/n;let g=axis(W,H,{l,r,t,b},0,1,v=>Math.round(v*100)+"%");
  for(let k=0;k<=N;k++){const ts=k===0?[run.A]:k===N?[run.B]:f.texts.map(p=>p[k-1]),S=ts.map(x=>share(x,SA,SB)),m={a:0,s:0,b:0,n:0};S.forEach(s=>{for(const q in m)m[q]+=s[q]/S.length});let y=H-b;const x=l+k*bw;
   for(const [q,c,o] of [["a","var(--a)",1],["s","var(--line)",1],["b","var(--b)",1],["n","var(--mute)",.4]]){const h=(H-t-b)*m[q];if(h>0){g+=`<rect x="${x}" y="${y-h}" width="${Math.max(1,bw-1)}" height="${h}" fill="${c}" opacity="${o}"><title>node ${k}: ${Math.round(100*m[q])}%</title></rect>`;y-=h}}
   if(pick.includes(k))g+=`<text x="${x+bw/2}" y="${H-5}" text-anchor="middle">▲</text>`}
  document.getElementById("mix").innerHTML=g}
 const W=520,H=200,Pd={l:46,r:8,t:8,b:22},G=R.length-1,X=i=>Pd.l+(W-Pd.l-Pd.r)*(G?i/G:0);
 const lv=R.map((r,i)=>r.sweep===0&&i>0?`<line x1="${X(i)}" x2="${X(i)}" y1="${Pd.t}" y2="${H-Pd.b}" stroke="var(--line)"/><text x="${X(i)+3}" y="${Pd.t+10}">${r.level}</text>`:"").join("")+`<line x1="${X(+fr.value)}" x2="${X(+fr.value)}" y1="${Pd.t}" y2="${H-Pd.b}" stroke="var(--ink)" opacity=".3"/>`;
 {const vs=R.flatMap(r=>r.action),y0=Math.min(...vs)*0.95,y1=Math.max(...vs)*1.03,Y=v=>H-Pd.b-(H-Pd.t-Pd.b)*(v-y0)/(y1-y0);let g=axis(W,H,Pd,y0,y1,v=>v.toFixed(0))+lv;
  for(let j=0;j<P;j++)g+=`<polyline points="${R.map((r,i)=>`${X(i)},${Y(r.action[j])}`).join(" ")}" fill="none" stroke="${PC[j%PC.length]}" stroke-width="1.8"/>`;
  document.getElementById("act").innerHTML=g}
 {const Y=v=>H-Pd.b-(H-Pd.t-Pd.b)*v;let g=axis(W,H,Pd,0,1,v=>Math.round(v*100)+"%")+lv;g+=`<polyline points="${R.map((r,i)=>r.acc==null?null:`${X(i)},${Y(r.acc)}`).filter(Boolean).join(" ")}" fill="none" stroke="var(--ink)" stroke-width="2"/>`;
  document.getElementById("acc").innerHTML=g}}
fr.oninput=()=>{atEnd=+fr.value>=+fr.max;draw()};
document.getElementById("play").onclick=e=>{if(timer){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}if(+fr.value>=+fr.max)fr.value=0;atEnd=false;e.target.textContent="❚❚ pause";timer=setInterval(()=>{if(+fr.value>=+fr.max){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}fr.value=+fr.value+1;atEnd=+fr.value>=+fr.max;draw()},600)};
if(D.length)draw();else document.querySelector("main").insertAdjacentHTML("beforeend","<p>No bridge runs yet.</p>");
</script></body></html>"""

if __name__ == "__main__":
    OUT.write_text(HTML.replace("__DATA__", json.dumps(runs, ensure_ascii=False)).replace("__SITENAV__", site_nav("", "../")).replace("__SITENAVCSS__", SITE_NAV_CSS))
    print(OUT, OUT.stat().st_size, [(r["key"], len(r["rows"])) for r in runs])
