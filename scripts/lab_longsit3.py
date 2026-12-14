"""Agent: Plover (Claude Code) · 2026-12-14 · writes docs/lab/long-sit-3.html, the viewer for the long sit, night 3
(dream/sit3.py). Reads runs/<run-id>/*.jsonl, scores.jsonl (blind Mixtral snapshots) and summary.json (the predictions),
whichever exist, so it can be rebuilt while the night runs.

  python3 scripts/lab_longsit3.py [--run-id longsit-3] [--out docs/lab/long-sit-3.html]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_nav import SITE_NAV_CSS, site_nav  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--run-id", default="longsit-3")
ap.add_argument("--out", default=str(ROOT / "docs/lab/long-sit-3.html"))
ap.add_argument("--every", type=int, default=5)
ap.add_argument("--runs-dir", default=str(ROOT / "runs"))
a = ap.parse_args()
d = Path(a.runs_dir) / a.run_id
start = json.loads((d / "run-start.json").read_text())
chains = {}
for c in start["chains"]:
    s, r, k = c.rsplit("-", 2)
    rows = [json.loads(l) for l in (d / f"{c}.jsonl").read_text().splitlines() if l.strip()] if (d / f"{c}.jsonl").exists() else []
    rows = [q for q in rows if "text" in q]
    if not rows:
        continue
    keep = [q for q in rows if q["round"] == -1 or q["round"] % a.every == 0 or q is rows[-1]]
    chains[c] = {"s": s, "r": r, "k": int(k[1:]),
                 "f": [[q["round"], q["text"], q.get("ppl"), q.get("llada_nll")] for q in keep],
                 "frozen": next((q["frozen_since"] for q in rows if q.get("frozen_since") is not None), None)}
scores = {}
if (d / "scores.jsonl").exists():
    for q in (json.loads(l) for l in (d / "scores.jsonl").read_text().splitlines() if l.strip()):
        scores.setdefault(q["chain"], {})[q["round"]] = [q.get("mood"), q.get("topic"), q.get("coherent")]
summary = json.loads((d / "summary.json").read_text()) if (d / "summary.json").exists() else None
ended = (d / "run-end.json").exists()
starts = list(dict.fromkeys(v["s"] for v in chains.values()))
rules = list(dict.fromkeys(v["r"] for v in chains.values()))
data = {"chains": chains, "scores": scores, "summary": summary, "starts": starts, "rules": rules,
        "running": not ended, "rounds": max((v["f"][-1][0] for v in chains.values()), default=-1) + 1}

NAMES = {"lying_awake": "Lying awake", "good_news": "Good news", "quarrel": "The quarrel", "recipe": "The recipe", "empty": "Empty start"}
HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The long sit, night 3</title>
<style>
:root{--bg:#fbfaf7;--ink:#1f2328;--mute:#5d646d;--line:#d9d6cf;--card:#fff;--set:#c2561b;--rnd:#2f6db3;--new:#fde8a8;--ok:#1a7f4b;--no:#b42318}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--ink:#e6e3dc;--mute:#9aa1aa;--line:#34383e;--card:#1e2126;--set:#e08a55;--rnd:#6fa4e0;--new:#5b4a14;--ok:#4cc38a;--no:#f97066}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1280px;margin:auto;padding:24px 20px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 6px}
p.l{color:var(--mute);max-width:86ch;margin:4px 0 12px}
.ctl{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;margin:12px 0;padding:10px 12px;background:var(--card);border:1px solid var(--line);border-radius:8px}
.sticky{position:sticky;top:0;z-index:3}
.ctl label{font-size:13px;color:var(--mute)}
.seg{display:inline-flex}.seg button{font:inherit;font-size:13px;padding:4px 10px;border:1px solid var(--line);background:none;color:var(--ink);cursor:pointer}
.seg button:first-child{border-radius:6px 0 0 6px}.seg button:last-child{border-radius:0 6px 6px 0}.seg button+button{border-left:0}
.seg button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
input[type=range]{width:300px}
.play{font:inherit;font-size:13px;padding:4px 10px;border:1px solid var(--line);border-radius:6px;background:none;color:var(--ink);cursor:pointer}
.stats{font-size:13px;color:var(--mute)}
.key{display:flex;flex-wrap:wrap;gap:14px;font-size:12.5px;color:var(--mute);margin:4px 0}.key span{display:inline-flex;align-items:center;gap:6px}
.ln{display:inline-block;width:22px;height:0;border-top:3px solid}
.grid{display:grid;grid-template-columns:110px repeat(4,minmax(0,1fr));gap:8px;align-items:start}
.rowlab{font-size:13px;font-weight:600;padding-top:8px}
.t{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-width:0}
.t h3{font-size:12px;margin:0 0 4px;color:var(--mute);font-weight:600;display:flex;justify-content:space-between;gap:6px}
.t pre{white-space:pre-wrap;word-break:break-word;font:12.5px/1.5 ui-monospace,Menlo,monospace;margin:0}
.t.set{border-top:3px solid var(--set)}.t.rnd{border-top:3px solid var(--rnd)}
mark{background:var(--new);color:inherit;border-radius:2px}
svg text{fill:var(--mute);font-size:11px}
.panels{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px}@media(max-width:1000px){.panels{grid-template-columns:repeat(2,minmax(0,1fr))}}
.chart{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px}.chart h3{margin:0 0 2px;font-size:13.5px}.chart p{margin:0 0 6px;font-size:12.5px;color:var(--mute)}
table.pred{border-collapse:collapse;width:100%;font-size:13.5px;background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden}
table.pred td,table.pred th{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
table.pred th{font-size:12px;color:var(--mute);font-weight:600}
.st-held{color:var(--ok);font-weight:600}.st-no{color:var(--no);font-weight:600}.st-p{color:var(--mute)}
__SITENAVCSS__</style></head><body><main>__SITENAV__
<h1>The long sit, night 3: does unattended rewriting pull every text to one place?</h1>
<p class="l">A 64-token passage rewrites itself with no prompt and no judge: each round LLaDA-8B erases a quarter of the tokens and fills them back in, unguided. Nights 1 and 2 ran each passage once. Night 3 runs five starts four times each under two erasing rules: <b style="color:var(--set)">settled</b> erases the quarter LLaDA finds least likely (the rule of nights 1–2), <b style="color:var(--rnd)">random</b> erases a random quarter. Perplexity is measured by Qwen2.5-7B, a separate model; mood and topic are scored afterwards by Mixtral-8x7B, which never sees the rule or the seed. If every start ends in the same place, the loop has one attractor; if each keeps its own character, it does not. If only the settled rule settles, the erasing rule is the cause.</p>
<div id="status" class="stats"></div>

<h2>The predictions</h2>
<p class="l">Written into <code>dream/sit3.py</code> before the run. A cell is one start under one rule, averaged over its four seeds; the end is the last 50 rounds.</p>
<table class="pred" id="pred"></table>

<h2>Perplexity over rounds</h2>
<p class="l">Each panel is one start. Thin lines are single chains, thick lines the mean of four. If perplexity regresses to a common level, the panels end at the same height whatever their start; if the erasing rule sets the level, orange ends below blue. Log scale.</p>
<div class="key"><span><span class="ln" style="border-color:var(--set)"></span>settled (least likely erased)</span><span><span class="ln" style="border-color:var(--rnd)"></span>random</span></div>
<div class="panels" id="pplp"></div>

<h2>Mood over rounds (blind judge)</h2>
<p class="l">Mixtral’s mood score of snapshot texts, 0 despairing · 5 neutral · 9 joyful. If the mood keeps its sign, lying awake and the quarrel stay below the middle line and good news above it.</p>
<div class="panels" id="moodp"></div>

<h2>Watch the chains</h2>
<p class="l">One start, all eight chains at the same round: the two rules in rows, four seeds in columns. <mark>Highlighted</mark> words are not in that chain’s starting text, so a passage that forgets where it began fills with highlight.</p>
<div class="ctl sticky"><label>Start</label><span class="seg" id="startc"></span>
<label>Round</label><button class="play" id="play">▶ play</button><input type="range" id="fr" min="0" max="0" value="0"><span class="stats" id="st"></span></div>
<div class="grid" id="cards"></div>
<div class="panels" style="grid-template-columns:1fr 1fr 1fr;margin-top:10px">
<div class="chart"><h3>Perplexity (Qwen2.5-7B)</h3><p>This start, all eight chains; the grey line marks the round shown.</p><svg id="c1" viewBox="0 0 360 170" width="100%"></svg></div>
<div class="chart"><h3>LLaDA’s own surprise</h3><p>Mean nats per token, each read with the rest of the passage in view.</p><svg id="c2" viewBox="0 0 360 170" width="100%"></svg></div>
<div class="chart"><h3>Topic kept (blind judge)</h3><p>0 = nothing to do with its own start · 9 = the same situation.</p><svg id="c3" viewBox="0 0 360 170" width="100%"></svg></div>
</div>
</main>
<script>
const D=__DATA__,NAMES=__NAMES__;
const esc=s=>String(s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const col=r=>r==="settled"?"var(--set)":"var(--rnd)";
const byStart=s=>Object.entries(D.chains).filter(([_,v])=>v.s===s).sort((a,b)=>(a[1].r>b[1].r?-1:a[1].r<b[1].r?1:a[1].k-b[1].k));
let cur=D.starts[0],timer=null,atEnd=true;
document.getElementById("status").textContent=D.running?`Running: ${D.rounds} rounds so far. Rebuilt as rounds land.`:`Finished: ${D.rounds} rounds.`;
// predictions
{const S=D.summary,rows=[["N1","Perplexity regresses to a common level (settled rule): cells end within half their starting spread; lying awake and good news fall, the quarrel rises."],
 ["N2","The erasing rule sets the level: settled ends lower than random for at least 4 of 5 starts."],
 ["N3","The mood keeps its sign (settled): lying awake and the quarrel end below the middle, good news above."],
 ["N4","Night 1’s headline replicates: lying awake ends darker than it began in at least 3 of 4 seeds."],
 ["N5","Random erasing forgets the start faster: lower topic kept for at least 4 of 5 starts."],
 ["N6","Freezing needs the settled rule: some settled chain freezes; no random chain does."]];
 let h="<tr><th>Id</th><th>Prediction</th><th>Outcome</th></tr>";
 for(const [id,txt] of rows){const v=S&&S[id];const st=!v||v.held===undefined?'<span class="st-p">pending</span>':v.held?'<span class="st-held">held</span>':'<span class="st-no">not met</span>';
  let det="";if(v){const c={...v};delete c.held;det=`<div class="stats">${esc(JSON.stringify(c)).slice(0,220)}</div>`}
  h+=`<tr><td>${id}</td><td>${txt}${det}</td><td>${st}</td></tr>`}
 if(S&&S.short)h+=`<tr><td colspan="3" class="st-no">Short run: fewer than 300 rounds, so the predictions are not scored as written.</td></tr>`;
 document.getElementById("pred").innerHTML=h}
function axes(W,H,P,ys,fmt,yfn){let g="";for(const v of ys){const y=yfn(v);g+=`<line x1="${P.l}" x2="${W-P.r}" y1="${y}" y2="${y}" stroke="var(--line)"/><text x="${P.l-4}" y="${y+4}" text-anchor="end">${fmt(v)}</text>`}return g}
function lines(svg,series,opt){ // series: [{pts:[[x,y]],c,w,o,dash,title}]
 const W=opt.W,H=opt.H,P={l:30,r:6,t:6,b:18},X=v=>P.l+(W-P.l-P.r)*(v-opt.x0)/Math.max(1,opt.x1-opt.x0),Y=opt.log?(v=>H-P.b-(H-P.t-P.b)*(Math.log(v)-Math.log(opt.y0))/(Math.log(opt.y1)-Math.log(opt.y0))):(v=>H-P.b-(H-P.t-P.b)*(v-opt.y0)/(opt.y1-opt.y0));
 let g=axes(W,H,P,opt.ticks,opt.fmt||(v=>v),Y)+`<text x="${W-P.r}" y="${H-4}" text-anchor="end">round ${opt.x1}</text><text x="${P.l}" y="${H-4}">${opt.x0}</text>`;
 if(opt.mid!=null)g+=`<line x1="${P.l}" x2="${W-P.r}" y1="${Y(opt.mid)}" y2="${Y(opt.mid)}" stroke="var(--mute)" stroke-dasharray="3 3"/>`;
 for(const s of series){const pts=s.pts.filter(p=>p[1]!=null&&isFinite(p[1])&&(!opt.log||p[1]>0));if(!pts.length)continue;
  g+=`<polyline points="${pts.map(p=>`${X(p[0]).toFixed(1)},${Y(Math.min(Math.max(p[1],opt.y0),opt.y1)).toFixed(1)}`).join(" ")}" fill="none" stroke="${s.c}" stroke-width="${s.w}" opacity="${s.o}" ${s.dash?`stroke-dasharray="${s.dash}"`:""}><title>${esc(s.title||"")}</title></polyline>`;
  if(s.dots)for(const p of pts)g+=`<circle cx="${X(p[0])}" cy="${Y(Math.min(Math.max(p[1],opt.y0),opt.y1))}" r="2.5" fill="${s.c}" opacity="${s.o}"/>`}
 if(opt.cursor!=null)g+=`<line x1="${X(opt.cursor)}" x2="${X(opt.cursor)}" y1="${P.t}" y2="${H-P.b}" stroke="var(--ink)" opacity=".25"/>`;
 document.getElementById(svg)?document.getElementById(svg).innerHTML=g:svg.innerHTML=g}
const R1=Math.max(0,D.rounds-1);
function meanSeries(list,get){const m=new Map();for(const v of list)for(const p of get(v)){if(p[1]==null)continue;const a=m.get(p[0])||[];a.push(p[1]);m.set(p[0],a)}
 return[...m.entries()].filter(([_,a])=>a.length===list.length).sort((x,y)=>x[0]-y[0]).map(([x,a])=>[x,a.reduce((s,v)=>s+v,0)/a.length])}
const pplOf=v=>v.f.map(q=>[q[0],q[2]]),moodOf=(id)=>Object.entries(D.scores[id]||{}).map(([r,s])=>[+r,s[0]]).sort((a,b)=>a[0]-b[0]),topicOf=(id)=>Object.entries(D.scores[id]||{}).map(([r,s])=>[+r,s[1]]).sort((a,b)=>a[0]-b[0]);
function panels(target,getter,opt){const el=document.getElementById(target);el.innerHTML="";
 for(const s of D.starts){const div=document.createElement("div");div.className="chart";div.innerHTML=`<h3>${esc(NAMES[s]||s)}</h3><svg viewBox="0 0 260 150" width="100%"></svg>`;el.appendChild(div);
  const ser=[];for(const r of D.rules){const list=byStart(s).filter(([_,v])=>v.r===r);
   for(const [id,v] of list)ser.push({pts:getter(id,v),c:col(r),w:1,o:.35,title:id});
   ser.push({pts:meanSeries(list.map(([id,v])=>({id,v})),o=>getter(o.id,o.v)),c:col(r),w:2.6,o:1,dots:opt.dots,title:`${s} · ${r} · mean of ${list.length}`})}
  lines(div.querySelector("svg"),ser,{W:260,H:150,x0:-1,x1:R1,...opt})}}
panels("pplp",(id,v)=>pplOf(v),{log:true,y0:2,y1:40,ticks:[2,5,10,20,40]});
if(Object.keys(D.scores).length)panels("moodp",(id)=>moodOf(id),{y0:0,y1:9,ticks:[0,3,5,7,9],mid:4.5,dots:true});else document.getElementById("moodp").innerHTML='<p class="l">Scored after the sit ends.</p>';
// player
const fr=document.getElementById("fr");
function seg(id,opts,curv,set){const el=document.getElementById(id);el.innerHTML="";for(const o of opts){const b=document.createElement("button");b.textContent=o.label;b.setAttribute("aria-pressed",curv===o.v);b.onclick=()=>{set(o.v);draw()};el.appendChild(b)}}
function mark(text,base){const W=new Set((base.match(/[A-Za-zÀ-ɏ']+|[一-鿿]/g)||[]).map(w=>w.toLowerCase()));
 return text.replace(/([A-Za-zÀ-ɏ']+|[一-鿿])|([^A-Za-zÀ-ɏ'一-鿿]+)/g,(m,w)=>w?(W.has(w.toLowerCase())?esc(w):`<mark>${esc(w)}</mark>`):esc(m))}
function draw(){
 seg("startc",D.starts.map(s=>({label:NAMES[s]||s,v:s})),cur,v=>{cur=v});
 const list=byStart(cur),frames=list[0][1].f.map(q=>q[0]);fr.max=frames.length-1;if(atEnd)fr.value=fr.max;
 const i=Math.min(+fr.value,frames.length-1),rnd=frames[i];
 document.getElementById("st").textContent=`round ${rnd} of ${R1}`;
 let h="";for(const r of D.rules){h+=`<div class="rowlab" style="color:${col(r)}">${r}</div>`;
  for(const [id,v] of list.filter(([_,v])=>v.r===r)){const q=v.f[Math.min(i,v.f.length-1)],base=v.f[0][1],sc=(D.scores[id]||{})[q[0]];
   const fz=v.frozen!=null&&q[0]>=v.frozen?` · frozen since ${v.frozen}`:"";
   h+=`<div class="t ${r==="settled"?"set":"rnd"}"><h3><span>seed ${v.k}${fz}</span><span>${q[2]!=null?"ppl "+(+q[2]).toFixed(1):""}${sc&&sc[0]!=null?" · mood "+sc[0]:""}</span></h3><pre>${i===0?esc(q[1]):mark(q[1],base)}</pre></div>`}}
 document.getElementById("cards").innerHTML=h;
 const ser=(get)=>list.map(([id,v])=>({pts:get(id,v),c:col(v.r),w:1.4,o:.7,title:id}));
 lines("c1",ser((id,v)=>pplOf(v)),{W:360,H:170,x0:-1,x1:R1,log:true,y0:2,y1:40,ticks:[2,5,10,20,40],cursor:rnd});
 lines("c2",ser((id,v)=>v.f.map(q=>[q[0],q[3]])),{W:360,H:170,x0:-1,x1:R1,y0:0,y1:6,ticks:[0,2,4,6],cursor:rnd});
 lines("c3",list.map(([id,v])=>({pts:topicOf(id),c:col(v.r),w:1.4,o:.7,dots:true,title:id})),{W:360,H:170,x0:-1,x1:R1,y0:0,y1:9,ticks:[0,3,6,9],cursor:rnd});
}
fr.oninput=()=>{atEnd=+fr.value>=+fr.max;draw()};
document.getElementById("play").onclick=e=>{if(timer){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}
 if(+fr.value>=+fr.max)fr.value=0;atEnd=false;e.target.textContent="❚❚ pause";timer=setInterval(()=>{if(+fr.value>=+fr.max){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}fr.value=+fr.value+1;atEnd=+fr.value>=+fr.max;draw()},350)};
if(D.starts.length)draw();
</script></body></html>"""
out = Path(a.out)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__NAMES__", json.dumps(NAMES))
               .replace("__SITENAV__", site_nav("", "../")).replace("__SITENAVCSS__", SITE_NAV_CSS))
print("wrote", out, out.stat().st_size, "bytes,", len(chains), "chains,", data["rounds"], "rounds")
