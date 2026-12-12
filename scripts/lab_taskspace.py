"""Agent: Plover (Claude Code) · 2026-12-12 · writes docs/lab/taskspace.html (a viewer linked from docs/explorer.html).

The task-space midpoint experiment (dream/taskspace.py): the path of written poems, every midpoint compared, the forced
choices, and the readout battery. Hand-written midpoints from a private chat appear by their scores only, never their text.

  python3 scripts/lab_taskspace.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from site_nav import SITE_NAV_CSS, site_nav  # noqa: E402
from dream.taskspace import BATTERY, KEYS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "lab" / "taskspace.html"
E = json.loads((ROOT / "runs" / "taskspace-1" / "eval.json").read_text())

items = []
hand_n = 0
for it in E["items"]:
    private = it["kind"] == "hand"
    if private:
        hand_n += 1
    items.append({"name": f"hand-written midpoint {hand_n} (private chat; text not shown)" if private else it["name"],
                  "kind": it["kind"], "t": it.get("t"), "ppl": it["ppl"], "tau": it["tau"],
                  "text": None if private else it["text"]})
names = {it["name"]: items[i]["name"] for i, it in enumerate(E["items"])}
fc = [{"x": names[f["x"]], "y": names[f["y"]], "set": f["set"], "p": f["p"]} for f in E["forced_choice"]]
ppl = {}
_b = ROOT / "runs" / "bridge-1" / "bridge-s0.jsonl"
if _b.exists():
    _r = [x for x in (json.loads(l) for l in _b.read_text().splitlines() if '"level": 50' in l) if x.get("ppl")]
    if _r:
        ppl["bridge"] = _r[-1]["ppl"]
_h = ROOT / "runs" / "harm-nursery" / "multigrid-s0.jsonl"
if _h.exists():
    _r = [x for x in (json.loads(l) for l in _h.read_text().splitlines() if '"level": 50' in l) if x.get("ppl")]
    if _r:
        ppl["harmonic"] = _r[-1]["ppl"]
data = {"items": items, "fc": fc, "keys": KEYS, "battery": [list(b) for b in BATTERY], "mid": E["mid"], "ppl": ppl}

HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>A midpoint in task space</title>
<style>
:root{--bg:#fbfaf7;--ink:#1f2328;--mute:#5d646d;--line:#d9d6cf;--card:#fff;--a:#2f6db3;--b:#c2561b;--mid:#9aa1aa;--shared:#ebe8e1}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--ink:#e6e3dc;--mute:#9aa1aa;--line:#34383e;--card:#1e2126;--a:#6fa4e0;--b:#e08a55;--mid:#6b7280;--shared:#2c2f34}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:24px 20px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 6px}p.l{color:var(--mute);max-width:88ch;margin:4px 0 12px}
.path{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-width:0}.card.end{border-style:dashed}
.card h3{font-size:12px;margin:0 0 6px;color:var(--mute);font-weight:600;display:flex;justify-content:space-between;gap:6px}
.card pre{white-space:pre-wrap;font:12.5px/1.45 ui-monospace,Menlo,monospace;margin:6px 0 0}
.strip{display:grid;grid-template-columns:repeat(12,1fr);gap:2px}.strip i{display:block;height:12px;border-radius:2px}
.sa{background:var(--a)}.sb{background:var(--b)}.sm{background:var(--mid)}.ss{background:var(--shared);outline:1px solid var(--line)}
.key{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12.5px;color:var(--mute);margin:6px 0}.key span{display:inline-flex;align-items:center;gap:5px}.key i{display:inline-block;width:12px;height:12px;border-radius:2px}
table{border-collapse:collapse;width:100%;font-size:13px;background:var(--card);border:1px solid var(--line)}td,th{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{color:var(--mute);font-weight:600}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}td .strip{min-width:180px}
.res{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px}.res div{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px}.res b{display:block;font-size:20px}
.bat td:first-child{font-family:ui-monospace,Menlo,monospace}
.fm{width:auto;min-width:640px}.fm td{text-align:center;font-variant-numeric:tabular-nums;min-width:62px;color:#fff;font-weight:600}.fm td.sh{color:var(--ink);font-weight:400}.fm th{text-align:center;font-size:12px}.fm th.r{text-align:right;white-space:nowrap}
#map text{font:11px system-ui;fill:var(--mute)}#map .lab{fill:var(--ink);font-size:11.5px}#pplpath text{font:11px system-ui;fill:var(--mute)}
:root{--m1:#b45309}@media (prefers-color-scheme:dark){:root{--m1:#f2b14a}}
</style></head><body><main>__SITENAV__
<h1>A midpoint in task space</h1>
<p class="l">Token-level paths between "Humpty Dumpty" and "Jack and Jill" end in word salad. Here each poem is described instead by twelve graded story readouts (is the hero an egg, a wall or a hill, an errand, a king, a second faller, how grim), the midpoint is taken in that space, and Gemma-2-9B writes poems from a plain-language description of the target without ever seeing the two rhymes. Qwen3.5-9B picks the closest coherent ones; Mixtral-8x7B, which never saw the targets, reads them out and judges which candidate sits more naturally halfway. <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/taskspace.py">dream/taskspace.py</a></p>
<div class="res" id="res"></div>
<h2>The path</h2>
<p class="l">One written poem per step from Humpty Dumpty to Jack and Jill (two at the midpoint). Each strip is the held-out judge's twelve readouts: a cell is <span style="color:var(--a)">blue</span> where the poem sits on Humpty's side of that feature, <span style="color:var(--b)">orange</span> on Jill's, grey in between, pale where the two rhymes agree. Read left to right, the path is a crossfade of story features, and every step is a whole story.</p>
<div class="key"><span><i class="sa"></i>Humpty's side</span><span><i class="sb"></i>Jack and Jill's side</span><span><i class="sm"></i>in between</span><span><i class="ss"></i>shared by both rhymes</span></div>
<div class="path" id="path"></div>
<h2>The features along the path</h2>
<p class="l">The held-out judge's twelve readouts for each step of the path, as numbers. Colour runs from <span style="color:var(--a)">Humpty's value</span> through grey (halfway) to <span style="color:var(--b)">Jill's value</span> for the features where the rhymes differ; the rest are shared and left grey. Features switch one or two at a time, each step a whole poem: the egg stays to the end, the king leaves first, the pail and the errand arrive late.</p>
<div style="overflow-x:auto"><table class="fm" id="fm"></table></div>
<h2>Where every text sits</h2>
<p class="l">Each text placed in readout space by how far along it sits from Humpty Dumpty to Jack and Jill (left to right), and how far it sits off that straight line (up). The star is the midpoint the writer was aiming at. The written midpoints land almost exactly halfway along (0.52 to 0.55), and nearer the line than the poems the writer produced when simply asked, which drift off toward generic verse. The token-space midpoints sit nearer the line still, but that is uncertainty, not meaning: a judge reading salad answers with spread-out probabilities that drift to the middle of every scale, and their perplexity runs to the thousands. No coherent poem sits on the line, because a coherent poem either has an egg or doesn't.</p>
<svg id="map" viewBox="0 0 900 430" width="100%" role="img" aria-label="Texts placed by progress from Humpty Dumpty to Jack and Jill and by distance off that line"></svg>
<div class="key" id="mapkey"></div>
<h2>Fluency along the path, three ways</h2>
<p class="l">Perplexity (Qwen2.5-7B, log scale) along the way from Humpty Dumpty to Jack and Jill for the four Schrödinger-bridge paths, the harmonic chain, and this experiment's written path. The token-level methods climb a hump of salad; the task-space path stays near ordinary verse.</p>
<svg id="pplpath" viewBox="0 0 900 300" width="100%"></svg>
<div class="key" id="pplkey"></div>
<h2>Every midpoint, compared</h2>
<p class="l">T: written from the readout description. P: the writer was shown both rhymes and simply asked for the one halfway between (P0: its first two samples, unpicked). Token-space midpoints come from the Schrödinger bridge and the harmonic chain. Perplexity is Qwen2.5-7B's.</p>
<div style="overflow-x:auto"><table id="cmp"></table></div>
<h2>The forced choices</h2>
<p class="l">Mixtral saw both rhymes and two candidates and picked the one lying more naturally halfway, asked in both orders. Exactly 0.5 means it answered by position both times: a tie.</p>
<div style="overflow-x:auto"><table id="fc"></table></div>
<h2>The battery</h2>
<p class="l">Each readout is answered 0–9 and read as the expected digit, with what 0, 9 and halfway mean fixed before any poem was scored.</p>
<table class="bat" id="bat"></table>
</main><script>
const D=__DATA__,K=D.keys,esc=s=>String(s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const A=D.items[0].tau,B=D.items[1].tau;
function strip(t){return `<div class="strip">${K.map((k,i)=>{const d=B[k]-A[k];let c="ss";if(Math.abs(d)>=0.3){const s=(t[k]-A[k])/d;c=s<=0.33?"sa":s>=0.67?"sb":"sm"}return `<i class="${c}" title="${esc(D.battery[i][0])}: ${t[k].toFixed(2)} (Humpty ${A[k].toFixed(2)}, Jill ${B[k].toFixed(2)})"></i>`}).join("")}</div>`}
const res=[["9 of 10","forced choices won against token-space midpoints (1 tie, no losses)"],["30","median perplexity of the written midpoints; token midpoints 450–2,780"],["4 of 5","most-differing readouts move monotonically along the path"],["3 : 4","features taken from each rhyme by the written midpoints, and by both hand-written ones"]];
document.getElementById("res").innerHTML=res.map(([b,t])=>`<div><b>${b}</b>${esc(t)}</div>`).join("");
const path=[D.items[0],...D.items.filter(x=>x.kind==="T").sort((a,b)=>a.t-b.t||a.name.localeCompare(b.name)).filter((x,i,arr)=>x.t===0.5||x.name.endsWith("#1")),D.items[1]];
document.getElementById("path").innerHTML=path.map((x,i)=>`<div class="card ${i===0||i===path.length-1?"end":""}"><h3><span>${i===0?"Humpty Dumpty":i===path.length-1?"Jack and Jill":"t = "+x.t.toFixed(2)+(x.t===0.5?" · "+x.name.split(" ").pop():"")}</span><span>ppl ${x.ppl}</span></h3>${strip(x.tau)}<pre>${esc(x.text)}</pre></div>`).join("");
const cmp=D.items.filter((x,i)=>i>1&&(x.kind!=="T"||x.t===0.5));
const sides=t=>{const ks=K.filter(k=>Math.abs(B[k]-A[k])>=0.5);const a=ks.filter(k=>Math.abs(t[k]-A[k])<Math.abs(t[k]-B[k])).length;return a+" : "+(ks.length-a)};
document.getElementById("cmp").innerHTML="<tr><th>candidate</th><th>readouts</th><th>sides</th><th>ppl</th><th>text</th></tr>"+cmp.map(x=>`<tr><td>${esc(x.name)}</td><td>${strip(x.tau)}</td><td class="n">${sides(x.tau)}</td><td class="n">${x.ppl}</td><td>${x.text?esc(x.text).replace(/\n/g," / "):"<i>private</i>"}</td></tr>`).join("");
document.getElementById("fc").innerHTML="<tr><th>comparison</th><th>T midpoint</th><th>against</th><th>P(T more halfway)</th><th>result</th></tr>"+D.fc.map(f=>`<tr><td>${esc(f.set)}</td><td>${esc(f.x)}</td><td>${esc(f.y)}</td><td class="n">${f.p.toFixed(2)}</td><td>${f.p>0.51?"T wins":f.p<0.49?"T loses":"tie"}</td></tr>`).join("");
{const dark=matchMedia("(prefers-color-scheme:dark)").matches,ca=dark?[111,164,224]:[47,109,179],cb=dark?[224,138,85]:[194,86,27],cg=dark?[107,114,128]:[150,150,150];
 const mixc=(x,y,f)=>`rgb(${x.map((v,i)=>Math.round(v+(y[i]-v)*f)).join(",")})`,colr=s=>s<=.5?mixc(ca,cg,s*2):mixc(cg,cb,(s-.5)*2);
 const order=[...K].sort((a,b)=>Math.abs(B[b]-A[b])-Math.abs(B[a]-A[a])),cols=path;
 const head=cols.map((x,i)=>i===0?"Humpty":i===cols.length-1?"Jill":"t "+x.t.toFixed(2)+(x.t===0.5?" "+x.name.split(" ").pop():"")).map(h=>`<th>${esc(h)}</th>`).join("");
 document.getElementById("fm").innerHTML=`<tr><th></th>${head}</tr>`+order.map(k=>{const bi=D.battery.find(b=>b[0]===k),d=B[k]-A[k];
  return `<tr><th class="r" title="${esc(bi[1])}">${esc(k)} <span style="font-weight:400;color:var(--mute)">${esc(bi[1].replace(/\?$/,""))}</span></th>`+cols.map(x=>{const v=x.tau[k];if(Math.abs(d)<0.3)return `<td class="sh" style="background:var(--shared)">${v.toFixed(2)}</td>`;const s=Math.max(0,Math.min(1,(v-A[k])/d));return `<td style="background:${colr(s)}" title="${esc(k)}: ${v.toFixed(2)}">${v.toFixed(2)}</td>`}).join("")+"</tr>"}).join("")}
{const ab=K.map(k=>B[k]-A[k]),nab=ab.reduce((a,v)=>a+v*v,0),len=Math.sqrt(nab);
 const place=t=>{const v=K.map(k=>t[k]-A[k]),s=v.reduce((a,x,i)=>a+x*ab[i],0)/nab,off=Math.sqrt(v.reduce((a,x,i)=>a+(x-s*ab[i])**2,0))/len;return[s,off]};
 const W=900,H=430,l=56,r=20,t=14,b=40,pts=D.items.map(x=>({x,p:place(x.tau)})),ymax=Math.max(.6,...pts.map(q=>q.p[1]))*1.08;
 const X=s=>l+(W-l-r)*(s+.1)/1.2,Y=o=>H-b-(H-t-b)*o/ymax;let g="";
 for(const v of [0,.25,.5,.75,1])g+=`<line x1="${X(v)}" x2="${X(v)}" y1="${t}" y2="${H-b}" stroke="var(--line)"/><text x="${X(v)}" y="${H-b+16}" text-anchor="middle">${v===0?"Humpty":v===1?"Jill":v}</text>`;
 for(let o=0;o<=ymax;o+=.2)g+=`<line x1="${l}" x2="${W-r}" y1="${Y(o)}" y2="${Y(o)}" stroke="var(--line)" stroke-dasharray="2 3"/><text x="${l-6}" y="${Y(o)+4}" text-anchor="end">${o.toFixed(1)}</text>`;
 g+=`<text x="${(l+W-r)/2}" y="${H-6}" text-anchor="middle">how far along, from Humpty Dumpty to Jack and Jill</text><text x="14" y="${(t+H-b)/2}" transform="rotate(-90 14 ${(t+H-b)/2})" text-anchor="middle">off the line</text>`;
 g+=`<line x1="${X(0)}" x2="${X(1)}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--ink)" stroke-width="1.5"/>`;
 const pathPts=path.map(x=>place(x.tau));g+=`<polyline points="${pathPts.map(([s,o])=>`${X(s).toFixed(1)},${Y(o).toFixed(1)}`).join(" ")}" fill="none" stroke="var(--ink)" stroke-width="1.6" stroke-dasharray="5 3" opacity=".7"/>`;
 g+=`<path d="M${X(.5)},${Y(0)-9} l2.6,6 6.4,.5 -4.9,4.2 1.5,6.3 -5.6,-3.4 -5.6,3.4 1.5,-6.3 -4.9,-4.2 6.4,-.5z" fill="var(--b)" stroke="var(--card)"><title>the target midpoint</title></path>`;
 const shape=(q)=>{const [s,o]=q.p,x=X(s),y=Y(o),k=q.x.kind,tip=`<title>${esc(q.x.name)} · ppl ${q.x.ppl}${q.x.text?" · "+esc(q.x.text.split("\n")[0]):""}</title>`;
  if(k==="end")return `<circle cx="${x}" cy="${y}" r="7" fill="${q.x.name.startsWith("A")?"var(--a)":"var(--b)"}">${tip}</circle>`;
  if(k==="T")return `<circle cx="${x}" cy="${y}" r="5" fill="var(--ink)">${tip}</circle>`;
  if(k==="P"||k==="P0")return `<circle cx="${x}" cy="${y}" r="5" fill="var(--card)" stroke="var(--mute)" stroke-width="1.6">${tip}</circle>`;
  if(k==="token")return `<rect x="${x-4.5}" y="${y-4.5}" width="9" height="9" fill="var(--m1)">${tip}</rect>`;
  if(k==="hand")return `<path d="M${x},${y-6} l6,6 -6,6 -6,-6z" fill="#2b8a3e">${tip}</path>`;
  if(k==="trad")return `<path d="M${x},${y-6} l6,10 h-12z" fill="var(--mute)">${tip}</path>`;
  return `<path d="M${x-5},${y-5} l10,10 M${x+5},${y-5} l-10,10" stroke="var(--mute)" stroke-width="2">${tip}</path>`};
 g+=pts.map(shape).join("");
 for(const q of pts){if(q.x.kind==="end"||(q.x.kind==="T"&&q.x.t===0.5)){const lab=q.x.kind==="end"?(q.x.name.startsWith("A")?"Humpty Dumpty":"Jack and Jill"):"written midpoint "+q.x.name.split(" ").pop();const two=q.x.kind==="T"&&q.x.name.endsWith("#2");g+=`<text class="lab" x="${X(q.p[0])+(two?-9:9)}" y="${Y(q.p[1])+(q.x.kind==="T"&&!two?16:-8)}" text-anchor="${two?"end":"start"}">${esc(lab)}</text>`}}
 document.getElementById("map").innerHTML=g;
 document.getElementById("mapkey").innerHTML=[["circle","var(--ink)","written from the readouts (T), path dashed"],["hollow","var(--mute)","just asked (P, P0)"],["square","var(--m1)","token-space midpoints (bridge, harmonic, crossfade)"],["diamond","#2b8a3e","hand-written midpoints (private)"],["tri","var(--mute)","the rhyme's traditional second verse"],["x","var(--mute)","unrelated poem"]].map(([s,c,t])=>`<span><svg width="14" height="14" viewBox="-7 -7 14 14">${s==="circle"?`<circle r="5" fill="${c}"/>`:s==="hollow"?`<circle r="5" fill="none" stroke="${c}" stroke-width="1.6"/>`:s==="square"?`<rect x="-4.5" y="-4.5" width="9" height="9" fill="${c}"/>`:s==="diamond"?`<path d="M0,-6 l6,6 -6,6 -6,-6z" fill="${c}"/>`:s==="tri"?`<path d="M0,-6 l6,10 h-12z" fill="${c}"/>`:`<path d="M-5,-5 l10,10 M5,-5 l-10,10" stroke="${c}" stroke-width="2"/>`}</svg>${esc(t)}</span>`).join("")}
{const P=D.ppl,W=900,H=300,l=52,r=14,t=10,b=30,x=v=>l+(W-l-r)*v,lo=0,hi=Math.log10(6000),y=v=>H-b-(H-t-b)*(Math.log10(Math.max(1,v))-lo)/(hi-lo);let g="";
 for(const v of [1,10,100,1000])g+=`<line x1="${l}" x2="${W-r}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${l-6}" y="${y(v)+4}" text-anchor="end">${v}</text>`;
 for(const v of [0,.25,.5,.75,1])g+=`<text x="${x(v)}" y="${H-10}" text-anchor="${v===0?"start":v===1?"end":"middle"}">${v===0?"Humpty Dumpty":v===1?"Jack and Jill":v}</text>`;
 const ends=[D.items[0].ppl,D.items[1].ppl],line=(vals,c,w,op,name)=>{const n=vals.length+1,pts=[[0,ends[0]],...vals.map((v,i)=>[(i+1)/n,v]),[1,ends[1]]];return `<polyline points="${pts.map(([a,v])=>`${x(a).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}" fill="none" stroke="${c}" stroke-width="${w}" opacity="${op}"><title>${name}</title></polyline>`};
 (P.bridge||[]).forEach((v,j)=>g+=line(v,"var(--mute)",1.3,.7,"bridge path "+(j+1)));
 if(P.harmonic)g+=line(P.harmonic,"var(--m1)",2.2,1,"harmonic chain");
 const tp=[[0,ends[0]],...path.slice(1,-1).filter((q,i,arr)=>!(q.t===0.5&&arr.findIndex(z=>z.t===0.5)!==i)).map(q=>[q.t,q.ppl]),[1,ends[1]]];
 g+=`<polyline points="${tp.map(([a,v])=>`${x(a).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}" fill="none" stroke="var(--ink)" stroke-width="2.6"/>`+tp.map(([a,v])=>`<circle cx="${x(a)}" cy="${y(v)}" r="4" fill="var(--ink)"><title>t = ${a.toFixed(2)}: perplexity ${v}</title></circle>`).join("");
 g+=`<text x="${l+4}" y="${t+10}">perplexity (log)</text>`;document.getElementById("pplpath").innerHTML=g;
 document.getElementById("pplkey").innerHTML=`<span><i style="display:inline-block;width:14px;height:3px;background:var(--mute)"></i> Schrödinger bridge, 4 paths</span><span><i style="display:inline-block;width:14px;height:3px;background:var(--m1)"></i> harmonic chain</span><span><i style="display:inline-block;width:14px;height:3px;background:var(--ink)"></i> task-space path (this experiment)</span>`}
document.getElementById("bat").innerHTML="<tr><th>readout</th><th>question</th><th>0</th><th>9</th><th>halfway</th></tr>"+D.battery.map(b=>`<tr>${b.map(c=>`<td>${esc(c)}</td>`).join("")}</tr>`).join("");
</script></body></html>"""

OUT.write_text(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__SITENAV__", site_nav("", "../"))
               .replace("</style>", SITE_NAV_CSS + "</style>", 1))
print(OUT, OUT.stat().st_size, len(items), "items")
