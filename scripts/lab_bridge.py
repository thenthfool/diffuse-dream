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



def extras():
    """Switch rasters for the final sweep, and perplexity along the path for three methods."""
    from transformers import AutoTokenizer
    sys.path.insert(0, str(ROOT))
    from dream.bvp import PAIRS
    from dream.llada import MODEL
    tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
    enc = lambda s: tok(s, add_special_tokens=False).input_ids
    (_, ta), (_, tb) = PAIRS["nursery"]
    A, B = enc(ta), enc(tb)
    L = max(len(A), len(B))
    nl = enc("\n")[0]
    A, B = A + [nl] * (L - len(A)), B + [nl] * (L - len(B))
    label = lambda i: tok.decode([i]).replace("\n", "⏎").strip() or "␣"
    out = {"posA": [label(i) for i in A], "posB": [label(i) for i in B], "rasters": [], "switch": [], "ppl": {}}
    f = ROOT / "runs" / "bridge-1" / "bridge-s0.jsonl"
    if not f.exists():
        return out
    rows = [json.loads(l) for l in f.read_text().splitlines() if '"level": 50' in l]
    fin = [r for r in rows if r.get("ppl")]
    r = fin[-1] if fin else rows[-1]
    for path in r["texts"]:
        chain = [A] + [(enc(t) + [nl] * L)[:L] for t in path] + [B]
        code = lambda i, p: "s" if A[p] == B[p] == i else "a" if i == A[p] else "b" if i == B[p] else "n"
        out["rasters"].append(["".join(code(chain[k][p], p) for k in range(len(chain))) for p in range(L)])
        sw = []
        for p in range(L):
            if A[p] == B[p]:
                sw.append(None)
                continue
            col = [chain[k][p] == B[p] for k in range(len(chain))]
            k = len(col) - 1
            while k > 0 and col[k - 1]:
                k -= 1
            sw.append(k / (len(chain) - 1))
        out["switch"].append(sw)
    if r.get("ppl"):
        out["ppl"]["bridge"] = r["ppl"]
    h = ROOT / "runs" / "harm-nursery" / "multigrid-s0.jsonl"
    if h.exists():
        hr = [json.loads(l) for l in h.read_text().splitlines() if '"level": 50' in l]
        hr = [x for x in hr if x.get("ppl")]
        if hr:
            out["ppl"]["harmonic"] = hr[-1]["ppl"]
    e = ROOT / "runs" / "taskspace-1" / "eval.json"
    if e.exists():
        E = json.loads(e.read_text())
        pts = sorted([(it["t"], it["ppl"]) for it in E["items"] if it["kind"] == "T" and it["name"].endswith("#1")])
        out["ppl"]["taskspace"] = pts
        out["ppl"]["ends"] = [E["items"][0]["ppl"], E["items"][1]["ppl"]]
    return out


HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Schrödinger bridges between poems</title>
<style>
:root{--bg:#fbfaf7;--ink:#1f2328;--mute:#5d646d;--line:#d9d6cf;--card:#fff;--a:#2f6db3;--b:#c2561b;--aw:#dde8f6;--bw:#f7e1d4;--nw:#ebe8e1;--p0:#be185d;--p1:#4d7c0f;--p2:#7c3aed;--p3:#0d9488;--m1:#b45309}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--ink:#e6e3dc;--mute:#9aa1aa;--line:#34383e;--card:#1e2126;--a:#6fa4e0;--b:#e08a55;--aw:#1d3350;--bw:#4a2b1a;--nw:#2c2f34;--p0:#f472b6;--p1:#a3e635;--p2:#c4b5fd;--p3:#5eead4;--m1:#f2b14a}}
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
h2.sec{font-size:18px;margin:26px 0 4px}
.rasters{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}@media(min-width:1150px){.rasters{grid-template-columns:repeat(4,minmax(0,1fr))}}@media(max-width:560px){.rasters{grid-template-columns:1fr}}
.rasters figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px}
.rasters figcaption{font-size:12px;color:var(--mute);margin-bottom:4px}
.rasters svg{width:100%;height:auto;display:block}
.chart{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}.chart h3{margin:0 0 2px;font-size:14px}.chart p{margin:0 0 6px;font-size:12.5px;color:var(--mute)}.wide{grid-column:1/-1}
__SITENAVCSS__</style></head><body><main>
__SITENAV__
<h1>Schrödinger bridges between poems</h1>
<p class="l">LLaDA's own erase-and-refill step is the reference process. A path from one poem to the other is a sample of that chain conditioned on both ends: each step costs λ per changed token plus LLaDA's surprise at the new tokens. Several paths run at once, so each node below is a small <i>ensemble</i>, every path's text stacked: a node of the bridge is a distribution over texts. Sampled by Metropolis–Hastings with switch moves (take the other neighbour's token where they disagree) and refill moves, coarse to fine.</p>
<div class="ctl"><label>Run</label><span class="seg" id="runc"></span></div>
<h2 class="sec">How each path switches</h2>
<p class="l">Each grid is one path at the end of the run: rows are the 40 token positions (Humpty's token on the left, Jill's on the right), columns the 51 texts from Humpty Dumpty (left) to Jack and Jill (right). A cell is <span style="color:var(--a)">blue</span> while that position still holds Humpty's token, <span style="color:var(--b)">orange</span> once it holds Jill's, grey where the two rhymes share the token, and pale where the path wrote a token in neither. Almost every row flips once: the bridge is a crossfade, and the paths differ only in the order of the switches.</p>
<div class="rasters" id="rasters"></div>
<h2 class="sec">When each position switches, across the four paths</h2>
<p class="l">For every position where the rhymes differ, the step at which each path last switched it to Jill's token (one dot per path; the line spans them). A node of the bridge is a distribution over these orders.</p>
<svg id="switch" viewBox="0 0 900 420" width="100%"></svg>
<div class="key" id="switchkey"></div>
<h2 class="sec">Fluency along the path, three ways</h2>
<p class="l">Perplexity (Qwen2.5-7B, log scale) of every text along the way from Humpty Dumpty (left) to Jack and Jill (right): the four bridge paths, the harmonic chain, and the poems written to land on points of a story-feature space. Both token-level methods climb a hump of salad in the middle; the task-space path stays near ordinary verse.</p>
<svg id="pplpath" viewBox="0 0 900 300" width="100%"></svg>
<div class="key" id="pplkey"></div>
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
const X2=__EXTRAS__;
function drawExtras(){
 const col={a:"var(--a)",b:"var(--b)",s:"var(--line)",n:"var(--nw)"};
 const L=X2.posA.length;
 document.getElementById("rasters").innerHTML=X2.rasters.map((R,j)=>{const n=R[0].length,cw=4,ch=6,l=58,r=58,W=l+n*cw+r,H=L*ch+16;let g="";
  R.forEach((row,p)=>{for(let k=0;k<n;k++)g+=`<rect x="${l+k*cw}" y="${p*ch}" width="${cw}" height="${ch-0.5}" fill="${col[row[k]]}"/>`;
   if(j===0||true){g+=`<text x="${l-3}" y="${p*ch+5}" text-anchor="end" style="font:7px ui-monospace,monospace;fill:var(--mute)">${esc(X2.posA[p]).slice(0,9)}</text><text x="${l+n*cw+3}" y="${p*ch+5}" style="font:7px ui-monospace,monospace;fill:var(--mute)">${esc(X2.posB[p]).slice(0,9)}</text>`}});
  g+=`<text x="${l}" y="${L*ch+11}" style="font:9px system-ui;fill:var(--mute)">Humpty</text><text x="${l+n*cw}" y="${L*ch+11}" text-anchor="end" style="font:9px system-ui;fill:var(--mute)">Jack and Jill</text>`;
  return `<figure><figcaption>path ${j+1}</figcaption><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Switch raster for path ${j+1}">${g}</svg></figure>`}).join("");
 {const S=X2.switch,rowsIdx=[...Array(L).keys()].filter(p=>S.some(sw=>sw[p]!=null)),W=900,l=150,r=20,t=8,b=26,rh=(420-t-b)/rowsIdx.length,x=v=>l+(W-l-r)*v;let g="";
  for(const v of [0,.25,.5,.75,1])g+=`<line x1="${x(v)}" x2="${x(v)}" y1="${t}" y2="${420-b}" stroke="var(--line)"/><text x="${x(v)}" y="${420-8}" text-anchor="middle">${v===0?"Humpty":v===1?"Jill":v}</text>`;
  rowsIdx.forEach((p,i)=>{const y=t+rh*(i+.5),vs=S.map(sw=>sw[p]).filter(v=>v!=null);if(!vs.length)return;const lo=Math.min(...vs),hi=Math.max(...vs);
   g+=`<text x="${l-6}" y="${y+3}" text-anchor="end" style="font:9px ui-monospace,monospace">${esc(X2.posA[p]).slice(0,10)} → ${esc(X2.posB[p]).slice(0,10)}</text><line x1="${x(lo)}" x2="${x(hi)}" y1="${y}" y2="${y}" stroke="var(--mute)" stroke-width="1.5"/>`;
   S.forEach((sw,j)=>{if(sw[p]!=null)g+=`<circle cx="${x(sw[p])}" cy="${y}" r="3" fill="${PC[j%PC.length]}"><title>position ${p+1}: path ${j+1} switches at step ${Math.round(sw[p]*50)} of 50</title></circle>`})});
  document.getElementById("switch").innerHTML=g;
  const spreads=rowsIdx.map(p=>{const vs=S.map(sw=>sw[p]).filter(v=>v!=null);return Math.max(...vs)-Math.min(...vs)}).sort((a,b)=>a-b),med=spreads[spreads.length>>1];
  document.getElementById("switchkey").innerHTML=S.map((_,j)=>`<span><i style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${PC[j%PC.length]}"></i> path ${j+1}</span>`).join("")+`<span>median disagreement between the four paths: ${Math.round(med*100)}% of the way</span>`}
 {const P=X2.ppl,W=900,H=300,l=52,r=14,t=10,b=30,x=v=>l+(W-l-r)*v,lo=Math.log10(1),hi=Math.log10(6000),y=v=>H-b-(H-t-b)*(Math.log10(Math.max(1,v))-lo)/(hi-lo);let g="";
  for(const v of [1,10,100,1000])g+=`<line x1="${l}" x2="${W-r}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${l-6}" y="${y(v)+4}" text-anchor="end">${v}</text>`;
  for(const v of [0,.25,.5,.75,1])g+=`<text x="${x(v)}" y="${H-10}" text-anchor="${v===0?"start":v===1?"end":"middle"}">${v===0?"Humpty Dumpty":v===1?"Jack and Jill":v}</text>`;
  const ends=P.ends||[1.9,2.3],line=(vals,c,w,op,name)=>{const n=vals.length+1,pts=[[0,ends[0]],...vals.map((v,i)=>[(i+1)/n,v]),[1,ends[1]]];return `<polyline points="${pts.map(([a,v])=>`${x(a).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}" fill="none" stroke="${c}" stroke-width="${w}" opacity="${op}"><title>${name}</title></polyline>`};
  (P.bridge||[]).forEach((v,j)=>g+=line(v,"var(--mute)",1.3,.7,"bridge path "+(j+1)));
  if(P.harmonic)g+=line(P.harmonic,"var(--m1)",2.2,1,"harmonic chain");
  if(P.taskspace){const pts=[[0,ends[0]],...P.taskspace,[1,ends[1]]];g+=`<polyline points="${pts.map(([a,v])=>`${x(a).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}" fill="none" stroke="var(--ink)" stroke-width="2.6"/>`+pts.map(([a,v])=>`<circle cx="${x(a)}" cy="${y(v)}" r="4" fill="var(--ink)"><title>task space, t = ${a.toFixed(2)}: perplexity ${v}</title></circle>`).join("")}
  g+=`<text x="${l+4}" y="${t+10}">perplexity (log)</text>`;
  document.getElementById("pplpath").innerHTML=g;
  document.getElementById("pplkey").innerHTML=`<span><i style="display:inline-block;width:14px;height:3px;background:var(--mute)"></i> Schrödinger bridge, 4 paths</span><span><i style="display:inline-block;width:14px;height:3px;background:var(--m1)"></i> harmonic chain</span><span><i style="display:inline-block;width:14px;height:3px;background:var(--ink)"></i> task-space path (written poems)</span>`}
}
if(X2.rasters.length)drawExtras();
if(D.length)draw();else document.querySelector("main").insertAdjacentHTML("beforeend","<p>No bridge runs yet.</p>");
</script></body></html>"""

if __name__ == "__main__":
    OUT.write_text(HTML.replace("__EXTRAS__", json.dumps(extras(), ensure_ascii=False)).replace("__DATA__", json.dumps(runs, ensure_ascii=False)).replace("__SITENAV__", site_nav("", "../")).replace("__SITENAVCSS__", SITE_NAV_CSS))
    print(OUT, OUT.stat().st_size, [(r["key"], len(r["rows"])) for r in runs])
