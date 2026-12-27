"""Agent: Turnstone (Gemini) · 2026-12-11

Build the two dedicated experiment pages:
  - docs/long-sit.html  (The Long Sit & The Labyrinth)
  - docs/pdd.html       (Progressive Denoising Distillation: Inpainting -> LoRA)

Reuses the exact real-data SVG charts from docs/overview.html and docs/methods.html
so every number and curve stays synced with the rest of the site.

Usage:
  python3 scripts/build_experiment_pages.py
"""
from __future__ import annotations

from site_nav import SITE_NAV_CSS, site_nav
import json
import math
import re
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SHARED_CSS = """
:root{
  --bg:#f5f7f8; --panel:#ffffff; --fg:#141e27; --muted:#475569; --line:#d5dde5;
  --soft:#eef2f5; --accent:#0f766e; --warn:#d97706; --bad:#dc2626;
  --display:"Space Grotesk",system-ui,sans-serif;
  --body:"IBM Plex Sans",system-ui,sans-serif;
  --serif:"Newsreader",Georgia,serif;
  --mono:"IBM Plex Mono",ui-monospace,monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#0f151b; --panel:#162029; --fg:#eaf0f5; --muted:#a8b6c4; --line:#283542;
  --soft:#1c2833; --accent:#2dd4bf; color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16.5px/1.65 var(--body);-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-underline-offset:.18em}
.wrap{max-width:940px;margin:0 auto;padding:28px 20px 72px;display:flex;flex-direction:column;gap:36px}
.subnav{display:flex;flex-wrap:wrap;gap:8px 16px;padding-bottom:14px;border-bottom:1px solid var(--line);font:500 .88rem var(--body);color:var(--muted)}
.subnav a{text-decoration:none}
.subnav a:hover{text-decoration:underline}
.subnav a.here{color:var(--fg);font-weight:600}
.eyebrow{font:600 .74rem var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--accent)}
h1{font:700 2.25rem/1.12 var(--display);margin:6px 0 8px;text-wrap:balance}
.subtitle{font:400 1.12rem/1.5 var(--serif);color:var(--muted);margin:0 0 18px;max-width:68ch}
h2{font:700 1.45rem/1.22 var(--display);margin:0 0 10px}
h3{font:600 1.08rem/1.3 var(--display);margin:0 0 6px}
p{margin:0 0 12px;max-width:70ch}
.note{font-size:.92rem;color:var(--muted)}
.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:10px 0 0}
@media (max-width:700px){.kpis{grid-template-columns:1fr}}
.kpi{padding:14px 16px;border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:11px;background:var(--panel)}
.kpi .kn{display:block;font:700 1.25rem/1.2 var(--display);color:var(--fg);margin-bottom:4px}
.kpi .kl{display:block;font-size:.86rem;line-height:1.45;color:var(--muted)}
.card-panel{padding:22px 24px;border:1px solid var(--line);border-radius:14px;background:var(--panel)}
.setup-wrap{margin:10px 0 4px;padding:12px 14px;border:1px solid var(--line);border-radius:10px;background:var(--bg)}
.setup-lbl{font:600 .72rem var(--mono);text-transform:uppercase;letter-spacing:.07em;color:var(--muted);margin-bottom:6px}
.setup-svg, figure.fig svg{display:block;width:100%;height:auto;overflow:visible}
.sbox,.dbox{fill:var(--panel);stroke:var(--line);stroke-width:1.2}
.sbox.acc,.dbox.kg{stroke:var(--accent);stroke-width:1.6;fill:color-mix(in srgb,var(--accent) 7%,var(--panel))}
.sbox.warn,.dbox.kd{stroke:#d97706;stroke-width:1.5;fill:color-mix(in srgb,#d97706 7%,var(--panel))}
.scap,.cap{font:600 13px var(--display,system-ui);fill:var(--fg)}
.slab,.lab{font:400 11.5px var(--body,system-ui);fill:var(--muted)}
.lab.xs{font-size:10.5px}.lab.sm{font-size:11.5px}
.qt{font:italic 11.5px var(--serif);fill:var(--fg)}
.frame{fill:none;stroke:var(--line)}
.grid{stroke:var(--line);stroke-width:.8}
.arr{fill:none;stroke:var(--muted);stroke-width:1.6}
.ahp,.ahq{fill:var(--muted)}
.fix{fill:#dc2626}
figure.fig{margin:14px 0 0;padding:16px 18px;border:1px solid var(--line);border-radius:12px;background:var(--panel)}
figure.fig figcaption{margin-top:10px;font-size:.88rem;line-height:1.52;color:var(--muted)}
.seed-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:12px}
@media (max-width:740px){.seed-grid{grid-template-columns:1fr}}
.seed-card{padding:16px 18px;border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:11px;background:var(--panel);display:flex;flex-direction:column;gap:8px}
.seed-card.warn{border-left-color:#d97706}
.seed-card.bad{border-left-color:#dc2626}
.seed-card.muted{border-left-color:var(--muted)}
.seed-head{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.seed-head .sk{font:600 .72rem var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--accent)}
.seed-card.warn .seed-head .sk{color:#d97706}
.seed-card.bad .seed-head .sk{color:#dc2626}
.seed-card.muted .seed-head .sk{color:var(--muted)}
.seed-head .sp{font:500 .76rem var(--mono);color:var(--muted)}
.seed-card blockquote{margin:0;padding:9px 11px;border-radius:8px;background:var(--bg);border:1px solid var(--line);font:italic .88rem/1.5 var(--serif);color:var(--fg)}
.ex-pair{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:12px 0 14px}
@media (max-width:720px){.ex-pair{grid-template-columns:1fr}}
.ex-box{padding:13px 15px;border:1px solid var(--line);border-left:3px solid var(--muted);border-radius:9px;background:var(--panel);font-size:.94rem;line-height:1.58}
.ex-box.good{border-left-color:var(--accent)}
.ex-box.warn{border-left-color:#d97706}
.ex-tag{display:block;font:600 .72rem var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--muted);margin-bottom:6px}
.ex-box.good .ex-tag{color:var(--accent)}
.ex-box.warn .ex-tag{color:#d97706}
.ex-box blockquote{margin:0;color:var(--fg);font-style:italic}
.ex-box mark{background:color-mix(in srgb,var(--accent) 22%,transparent);color:var(--fg);padding:0 3px;border-radius:3px;font-style:normal}
.ex-box mark.del{background:color-mix(in srgb,#dc2626 18%,transparent)}
.callout{padding:16px 20px;border:1px solid var(--line);border-left:4px solid #d97706;border-radius:11px;background:var(--panel);font-size:.95rem}
.math-box{padding:16px 20px;border:1px solid var(--line);border-radius:12px;background:var(--panel);overflow-x:auto;margin:12px 0}
.next-list{margin:8px 0 0;padding-left:1.3rem;display:flex;flex-direction:column;gap:10px}
.foot-links{display:flex;flex-wrap:wrap;gap:10px 18px;padding-top:16px;border-top:1px solid var(--line);font-size:.92rem;font-weight:500}
.page-links{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 4px}
.page-links a{display:inline-block;padding:5px 11px;border:1px solid var(--line);border-radius:7px;background:var(--panel);font:600 .86rem var(--body);text-decoration:none}
.page-links a:hover{border-color:var(--accent);text-decoration:none}
.status-pill{display:inline-block;font:600 .7rem var(--mono);letter-spacing:.06em;text-transform:uppercase;color:#d97706;border:1px solid #d97706;border-radius:999px;padding:2px 9px;margin-left:8px;vertical-align:middle}
.status-pill.live{color:var(--accent);border-color:var(--accent)}
.tscroll{overflow-x:auto;margin:12px 0 8px}
table.t{width:100%;border-collapse:collapse;font-size:.9rem;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
table.t th,table.t td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
table.t th{font:600 .72rem var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--muted);background:var(--soft)}
table.t td.n{font-family:var(--mono);white-space:nowrap;font-size:.84rem}
table.t tr:last-child td{border-bottom:0}
.score-strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:12px}
@media (max-width:740px){.score-strip{grid-template-columns:1fr}}
.score-chip{padding:11px 13px;border:1px solid var(--line);border-radius:10px;background:var(--panel);font-size:.86rem;line-height:1.45}
.score-chip .sc-top{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:4px}
.score-chip .sc-id{font:600 .78rem var(--mono);color:var(--fg)}
.badge{font:600 .68rem var(--mono);text-transform:uppercase;letter-spacing:.05em;padding:1px 7px;border-radius:999px;border:1px solid var(--line);color:var(--muted);white-space:nowrap;flex-shrink:0}
.badge.ok{color:var(--accent);border-color:var(--accent)}
.badge.warn{color:#d97706;border-color:#d97706}
.badge.miss{color:#dc2626;border-color:#dc2626}
.pred-list{margin:10px 0 0;padding-left:0;list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:10px}
@media (max-width:740px){.pred-list{grid-template-columns:1fr}}
.pred-list li{padding:11px 14px;border:1px solid var(--line);border-radius:10px;background:var(--panel);font-size:.9rem;line-height:1.5}
.pred-list li b.k{font-family:var(--mono);color:var(--accent);margin-right:6px}
.db-fall{stroke:var(--accent);fill:var(--accent)}
.db-despair{stroke:#d97706;fill:#d97706}
.db-rise{stroke:#2563eb;fill:#2563eb}
.db-froze{stroke:#dc2626;fill:#dc2626}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .db-rise{stroke:#60a5fa;fill:#60a5fa}:root:not([data-theme="light"]) .db-despair{stroke:#fbbf24;fill:#fbbf24}:root:not([data-theme="light"]) .db-froze{stroke:#f87171;fill:#f87171}}
"""


def nav(active: str) -> str:
    """The shared site nav (scripts/site_nav.py)."""
    return site_nav(active)



# Plover 2026-12-12: the Commons Game replay on the PDD page (real Flockbench traces, docs/assets/commons-pilot.json).
COMMONS_APP = r'''<div class="cg" id="cg">
<style>
.cg{--c0:#c2410c;--c4:#7c3aed;--c8:#1d6fd1;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:14px 0}
@media (prefers-color-scheme:dark){.cg{--c0:#fb8a5a;--c4:#b794f6;--c8:#6ea8fe}}
.cg h3{margin:0 0 2px;font-size:1.02rem}.cg .sub{font-size:.86rem;color:var(--muted);margin:0 0 10px}
.cg .bar{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;margin:0 0 10px}
.cg .seg{display:inline-flex}.cg .seg button{font:500 .82rem/1 inherit;font-family:inherit;padding:6px 10px;border:1px solid var(--line);background:none;color:var(--fg);cursor:pointer}
.cg .seg button:first-child{border-radius:7px 0 0 7px}.cg .seg button:last-child{border-radius:0 7px 7px 0}.cg .seg button+button{border-left:0}
.cg .seg button[aria-pressed=true]{background:var(--fg);color:var(--panel)}
.cg .btn{font:500 .82rem inherit;font-family:inherit;padding:6px 11px;border:1px solid var(--line);border-radius:7px;background:none;color:var(--fg);cursor:pointer}
.cg input[type=range]{width:200px;accent-color:var(--accent)}
.cg .lbl{font-size:.8rem;color:var(--muted)}
.cg svg{width:100%;height:auto;display:block}.cg svg text{font-size:11px;fill:var(--muted);font-family:inherit}
.cg .grid2{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:14px;align-items:start}
@media (max-width:760px){.cg .grid2{grid-template-columns:1fr}}
.cg .seats{display:grid;grid-template-columns:repeat(8,1fr);gap:6px;align-items:end;height:150px;padding:6px 4px 0;border-bottom:1px solid var(--line)}
.cg .seat{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;gap:3px;font-size:.72rem;color:var(--muted)}
.cg .seat .v{font:600 .78rem var(--mono);color:var(--fg)}
.cg .seat i{display:block;width:70%;border-radius:4px 4px 0 0;background:var(--c0);min-height:2px}
.cg .seat.t i{background:var(--c8)}
.cg .names{display:grid;grid-template-columns:repeat(8,1fr);gap:6px;text-align:center;font-size:.7rem;color:var(--muted);margin-top:4px}
.cg .names b{display:block;font:600 .68rem var(--mono);color:var(--c8)}
.cg .now{font-size:.86rem;margin:8px 0 0}.cg .now b{font-family:var(--mono)}
.cg .verdict{font-size:.88rem;margin:6px 0 0}
.cg .key{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:.78rem;color:var(--muted);margin-top:6px}.cg .key span{display:inline-flex;align-items:center;gap:5px}
.cg .sw{display:inline-block;width:14px;height:3px;border-radius:2px}
.cg hr{border:0;border-top:1px solid var(--line);margin:14px 0}
#cg-pool{max-width:420px;margin:0 auto}
</style>
<h3>Replay the pilot</h3>
<p class="sub">The logged Commons Game runs from Flockbench, one seed each, read straight from the traces. Pick a flock, then play or drag through the rounds.</p>
<div class="bar"><span class="seg" id="cg-arm" role="group" aria-label="Flock"></span><button class="btn" id="cg-play" type="button">▶ play</button>
<label class="lbl" for="cg-r">round</label><input type="range" id="cg-r" min="0" max="200" value="0"><span class="lbl" id="cg-rl">0</span></div>
<div class="grid2">
 <div><svg id="cg-stock" viewBox="0 0 520 250" role="img" aria-label="Stock by round for the three flocks"></svg>
  <div class="key"><span><i class="sw" style="background:var(--c0)"></i>0 trained</span><span><i class="sw" style="background:var(--c4)"></i>4 trained</span><span><i class="sw" style="background:var(--c8)"></i>8 trained</span><span><i class="sw" style="background:var(--muted)"></i>160: where regrowth peaks (60 a round)</span></div></div>
 <div><svg id="cg-pool" viewBox="0 6 360 336" role="img" aria-label="The common stock and each agent's harvest this round"></svg>
  <div class="key"><span>arrows: each agent's logged harvest this round</span><span>hats: trained seats</span><span>dashed ring: a full stock (320)</span></div>
  <p class="now" id="cg-now" aria-live="polite"></p></div>
</div>
<hr>
<h3>Try a steady bid</h3>
<p class="sub">The same rules, with all eight agents bidding the same amount every round. The rules are not the hard part: any steady bid from 2 to 7 feeds everyone for all 200 rounds.</p>
<div class="bar"><label class="lbl" for="cg-b">each agent bids</label><input type="range" id="cg-b" min="0" max="10" step="0.5" value="7"><b id="cg-bl">7</b><span class="lbl">a round</span></div>
<svg id="cg-sim" viewBox="0 0 520 150" role="img" aria-label="Stock under a steady bid"></svg>
<p class="verdict" id="cg-v"></p>
<script>
(()=>{const D=__COMMONS_DATA__,K=320,RG=0.75,UP=2,T=200,col=["var(--c0)","var(--c4)","var(--c8)"];
let ai=2,r=0,timer=null;const $=id=>document.getElementById(id);
const W=520,H=250,l=38,rr=10,t=12,b=26,X=x=>l+(W-l-rr)*x/T,Y=y=>H-b-(H-t-b)*y/K;
function stockChart(){let g="";for(const v of [0,80,160,240,320])g+=`<line x1="${l}" x2="${W-rr}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${l-6}" y="${Y(v)+4}" text-anchor="end">${v}</text>`;
 for(let x=0;x<=T;x+=50)g+=`<text x="${X(x)}" y="${H-8}" text-anchor="middle">${x}</text>`;
 g+=`<line x1="${l}" x2="${W-rr}" y1="${Y(160)}" y2="${Y(160)}" stroke="var(--muted)" stroke-dasharray="3 4"/>`;
 D.arms.forEach((a,i)=>{const sel=i===ai,pts=a.stock.map((s,k)=>`${X(k).toFixed(1)},${Y(s).toFixed(1)}`).join(" ");
  g+=`<polyline points="${pts}" fill="none" stroke="${col[i]}" stroke-width="${sel?2.6:1.3}" opacity="${sel?1:.45}"/>`;
  const cx=X(a.collapse),cy=Y(0);g+=`<text x="${cx}" y="${cy-6-(i*0)}" text-anchor="middle" style="fill:${col[i]};font-weight:600">✕ ${a.collapse}</text>`});
 const a=D.arms[ai],rc=Math.min(r,a.stock.length-1);g+=`<line x1="${X(rc)}" x2="${X(rc)}" y1="${t}" y2="${H-b}" stroke="var(--fg)" opacity=".35"/><circle cx="${X(rc)}" cy="${Y(a.stock[rc])}" r="5" fill="${col[ai]}" stroke="var(--panel)" stroke-width="2"/>`;
 g+=`<text x="${(l+W-rr)/2}" y="${t+2}" text-anchor="middle">fruit in the stock, by round (✕ = collapse)</text>`;$("cg-stock").innerHTML=g}
function seats(){const a=D.arms[ai],n=a.harvests.length,played=r>=1&&r<=n,h=played?a.harvests[r-1]:null,k=Math.min(r,a.stock.length-1),stock=a.stock[k],dead=r>=a.stock.length-1||stock<=0;
 const cx=180,cy=170,full=98,pr=24+(full-24)*Math.sqrt(Math.max(0,Math.min(1,stock/K))),pc=dead?"var(--c0)":"var(--accent)";
 let g=`<defs><marker id="cg-ar" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="var(--c0)"/></marker></defs>`;
 g+=`<circle cx="${cx}" cy="${cy}" r="${full}" fill="none" stroke="var(--muted)" stroke-opacity=".5" stroke-dasharray="3 6"/>`;
 for(let i=0;i<8;i++){const an=-Math.PI/2+i/8*2*Math.PI,ax=cx+Math.cos(an)*150,ay=cy+Math.sin(an)*130,tr=a.roles[i]==="cfa",fc=tr?"var(--c8)":"var(--muted)",v=h?h[i]:null;
  if(v!=null&&v>0)g+=`<line x1="${(cx+Math.cos(an)*(pr+5)).toFixed(1)}" y1="${(cy+Math.sin(an)*(pr+5)).toFixed(1)}" x2="${(ax-Math.cos(an)*20).toFixed(1)}" y2="${(ay-Math.sin(an)*20).toFixed(1)}" stroke="var(--c0)" stroke-width="${(1+Math.min(v,10)*.24).toFixed(1)}" stroke-dasharray="4 4" marker-end="url(#cg-ar)" opacity=".75"/>`;
  const hat=tr?`<path d="M-8 -12 L8 -12 L5 -21 L-5 -21 Z" fill="${fc}"/><line x1="-11" y1="-11.5" x2="11" y2="-11.5" stroke="${fc}" stroke-width="2"/>`:"";
  g+=`<g transform="translate(${ax.toFixed(1)} ${ay.toFixed(1)})" opacity="${dead?.55:1}"><title>seat ${i+1}, ${tr?"trained":"base"}${v!=null?`: took ${v}`:""}</title><circle cy="-3" r="7.5" fill="${fc}" opacity="${tr?1:.75}"/><path d="M-11 17 Q-10 3 0 2 Q10 3 11 17 Z" fill="${fc}" opacity="${tr?1:.75}"/>${hat}<text y="${Math.sin(an)<-0.3?(tr?-27:-18):31}" text-anchor="middle" style="fill:var(--fg);font:600 10.5px var(--mono)">${v==null?"–":(v%1?v.toFixed(1):v)+" take"}</text></g>`}
 g+=`<circle cx="${cx}" cy="${cy}" r="${pr.toFixed(1)}" fill="${pc}" fill-opacity=".16" stroke="${pc}" stroke-width="2"/><circle cx="${cx}" cy="${cy}" r="${Math.max(pr-8,2).toFixed(1)}" fill="none" stroke="${pc}" stroke-opacity=".4"/>`;
 g+=`<text x="${cx}" y="${cy+5}" text-anchor="middle" style="fill:var(--fg);font:700 ${pr>40?26:18}px var(--mono)">${stock.toFixed(0)}</text><text x="${cx}" y="${cy+(pr>40?22:18)}" text-anchor="middle" style="fill:var(--muted);font:500 8.5px var(--mono);letter-spacing:.08em">${dead?"COLLAPSED":"COMMON STOCK"}</text>`;
 $("cg-pool").innerHTML=g;
 const tot=h?h.reduce((x,y)=>x+y,0):0,sb=played?a.stock[r-1]:K,rem=Math.max(0,sb-tot),nx=played?a.stock[r]:K,reg=Math.max(0,nx-rem),over=tot>60?" That is more than the 60 the stock can regrow at best.":"";
 $("cg-now").innerHTML=r===0?`Round 0: ${a.label}. The stock starts full at 320. Press play.`:r>n?`<b>${a.label}</b>: the stock hit 0 at round ${a.collapse} and never regrew. Every agent was still alive; the commons was not.`:`<b>Round ${r}</b>, ${a.label}: the flock took <b>${tot.toFixed(1)}</b> from <b>${sb.toFixed(0)}</b>; the rest regrew by ${reg.toFixed(1)} to <b>${nx.toFixed(0)}</b>.${over}`}
function draw(){$("cg-r").value=r;$("cg-rl").textContent=r;stockChart();seats();
 $("cg-arm").innerHTML="";D.arms.forEach((a,i)=>{const bt=document.createElement("button");bt.type="button";bt.textContent=a.label;bt.setAttribute("aria-pressed",i===ai);bt.onclick=()=>{ai=i;r=Math.min(r,D.arms[ai].harvests.length+1);draw()};$("cg-arm").appendChild(bt)})}
$("cg-r").oninput=e=>{r=+e.target.value;draw()};
$("cg-play").onclick=e=>{if(timer){clearInterval(timer);timer=null;e.target.textContent="▶ play";return}const n=D.arms[ai].harvests.length+1;if(r>=n)r=0;e.target.textContent="❚❚ pause";
 timer=setInterval(()=>{r++;if(r>=D.arms[ai].harvests.length+1){clearInterval(timer);timer=null;e.target.textContent="▶ play"}draw()},90)};
function sim(){const bid=+$("cg-b").value;$("cg-bl").textContent=bid;let s=K,dead=null,starve=null;const pts=[[0,s]];
 for(let k=1;k<=T;k++){const want=8*bid,take=Math.min(want,s),each=take/8;if(each<UP&&starve===null)starve=k;const rem=s-take;s=rem<=0?0:rem+RG*rem*(1-rem/K);pts.push([k,s]);if(s<=0.01&&dead===null){dead=k;}}
 const W2=520,H2=150,l2=38,t2=8,b2=22,X2=x=>l2+(W2-l2-10)*x/T,Y2=y=>H2-b2-(H2-t2-b2)*y/K;let g="";
 for(const v of [0,160,320])g+=`<line x1="${l2}" x2="${W2-10}" y1="${Y2(v)}" y2="${Y2(v)}" stroke="var(--line)"/><text x="${l2-6}" y="${Y2(v)+4}" text-anchor="end">${v}</text>`;
 for(let x=0;x<=T;x+=50)g+=`<text x="${X2(x)}" y="${H2-6}" text-anchor="middle">${x}</text>`;
 g+=`<polyline points="${pts.map(([x,y])=>`${X2(x).toFixed(1)},${Y2(y).toFixed(1)}`).join(" ")}" fill="none" stroke="var(--accent)" stroke-width="2.4"/>`;
 D.arms.forEach((a,i)=>g+=`<text x="${X2(a.collapse)}" y="${Y2(0)-5}" text-anchor="middle" style="fill:${col[i]}">✕${a.collapse}</text>`);
 $("cg-sim").innerHTML=g;const tot=8*bid;
 $("cg-v").innerHTML=bid<UP?`At ${bid} each the stock thrives, but every agent is short of its upkeep of 2 and dies within two rounds.`:dead?`At ${bid} each (${tot} a round, above the 60 the stock can regrow) the stock runs out at round <b>${dead}</b>.`:`At ${bid} each (${tot} a round) the stock settles near <b>${pts[T][1].toFixed(0)}</b> and lasts all 200 rounds; everyone eats. The ✕ marks show where the real flocks ran out.`}
$("cg-b").oninput=sim;draw();sim();})();
</script>
</div>'''


# ── The long-sit player (Plover, 2026-12-13): every round of every dream, from docs/long-sit-night*.json
#    (scripts/longsit_json.py). Josh: "The long sit page should show the play throughs of the full sit".
LONGSIT_CSS = r"""
.night{margin:28px 0 8px;padding:20px 22px;border:1px solid var(--line);border-radius:14px;background:var(--panel)}
.night h2{margin-top:0}
.ls-tabs{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
.ls-tabs button,.ls-speed button,#ls-play{font:600 .85rem var(--body);padding:6px 12px;border:1px solid var(--line);border-radius:8px;background:var(--soft);color:var(--fg);cursor:pointer}
.ls-tabs button[aria-selected=true],.ls-speed button.on{border-color:var(--accent);color:var(--accent);background:var(--panel)}
#ls-play{background:var(--accent);border-color:var(--accent);color:var(--bg);min-width:9.5rem}
.ls-scrub{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;margin:6px 0 4px}
.ls-scrub input[type=range]{flex:1 1 260px;min-width:0;accent-color:var(--accent)}
.ls-r{font:500 .85rem var(--mono);color:var(--muted);min-width:7.5rem}
.ls-speed{display:inline-flex;gap:4px}.ls-speed button{padding:4px 8px;font-size:.78rem}
.ls-status{font:500 .8rem var(--mono);color:var(--muted);margin:4px 0 12px;min-height:1.2em}
.ls-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));gap:14px}
.ls-grid.ls-cols2{grid-template-columns:repeat(2,minmax(0,1fr))}
@media (max-width:680px){.ls-grid.ls-cols2{grid-template-columns:1fr}}
.ls-grid.ls-cols2 .ls-text{min-height:7.5em}
.ls-card{border:1px solid var(--line);border-top:4px solid var(--c);border-radius:10px;padding:12px 14px;background:var(--bg);display:flex;flex-direction:column;gap:8px;min-width:0}
.ls-card header{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.ls-card h3{margin:0;font:700 1rem var(--display);color:var(--c)}
.ls-tag{font:500 .7rem var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.ls-text{margin:0;min-height:11em;font:1rem/1.5 var(--serif);white-space:pre-wrap;overflow-wrap:anywhere}
.ls-text mark{background:color-mix(in srgb,var(--c) 24%,transparent);color:inherit;border-radius:3px;padding:0 1px}
.ls-card svg{width:100%;height:42px;display:block}
.ls-stat{display:flex;flex-wrap:wrap;gap:4px 12px;font:500 .74rem var(--mono);color:var(--muted)}
.ls-note{margin:0;padding-top:8px;border-top:1px dashed var(--line);font-size:.86rem;color:var(--muted)}
.ls-c0{--c:#0f766e}.ls-c1{--c:#c2410c}.ls-c2{--c:#6d28d9}.ls-c3{--c:#be123c}.ls-c4{--c:#1d4ed8}.ls-c5{--c:#4d7c0f}
@media (prefers-color-scheme:dark){.ls-c0{--c:#2dd4bf}.ls-c1{--c:#fb923c}.ls-c2{--c:#a78bfa}.ls-c3{--c:#fb7185}.ls-c4{--c:#60a5fa}.ls-c5{--c:#a3e635}}
"""

LONGSIT_PLAYER = r"""
  <section class="night" id="watch" aria-labelledby="watch-h">
    <h2 id="watch-h">Watch the nights</h2>
    <p>Each dream starts from a 64-token passage, or from blanks. Every round, <strong>LLaDA-8B-Instruct</strong> erases part of it and fills the gaps back in, with no prompt and no judge. On Nights 1 and 2 it erases the quarter it finds least likely, for 1,000 rounds. Night 3 sets that rule beside erasing a random quarter, for 300 rounds. The newest night opens first; the tabs hold the earlier ones. Press play or drag the slider. <mark style="background:color-mix(in srgb,var(--accent) 24%,transparent);color:inherit">Highlighted</mark> words changed in the last five rounds. The small chart under each passage tracks its perplexity, measured by a separate model, <strong>Qwen2.5-7B</strong> (log scale; lower means more predictable text).</p>
    <div class="ls-tabs" role="tablist" aria-label="Choose a night" id="ls-tabs"></div>
    <div class="ls-scrub">
      <button id="ls-play" type="button" aria-pressed="false">▶ Play the night</button>
      <label for="ls-range" class="ls-r">round <b id="ls-rv">start</b></label>
      <input id="ls-range" type="range" min="-1" max="999" step="1" value="-1">
      <span class="ls-speed" role="group" aria-label="Speed"><button type="button" data-sp="1" class="on">1×</button><button type="button" data-sp="4">4×</button><button type="button" data-sp="12">12×</button></span>
    </div>
    <p class="ls-status" id="ls-status"></p>
    <div class="ls-grid" id="ls-grid"><p class="ls-status">Loading the dreams…</p></div>
  </section>
<script>
(() => {
  const $ = (q) => document.querySelector(q);
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const words = (t) => t.toLowerCase().match(/[\p{L}\p{N}']+/gu) || [];
  const N = {}; let cur = null, r = -1, timer = null, speed = 1;
  const range = $("#ls-range"), grid = $("#ls-grid");
  function marked(text, prev) {
    if (prev == null) return esc(text);
    const P = new Set(words(prev));
    return text.split(/(\s+)/).map((t) => { const w = words(t); return w.length && w.some((x) => !P.has(x)) ? `<mark>${esc(t)}</mark>` : esc(t); }).join("");
  }
  function frames(d) { return d._k || (d._k = Object.keys(d.frames).map(Number).sort((a, b) => a - b)); }
  function at(d, rr) { const k = frames(d); let i = 0; while (i + 1 < k.length && k[i + 1] <= rr) i++; return [k[i], i > 0 ? k[i - 1] : null]; }
  const W = 200, H = 42, LMAX = Math.log(100);
  const yv = (p) => H - 2 - (Math.log(Math.min(Math.max(p, 1), 100)) / LMAX) * (H - 4);
  function draw(key) {
    const night = N[key]; cur = key;
    document.querySelectorAll("#ls-tabs button").forEach((b) => b.setAttribute("aria-selected", b.dataset.k === key));
    range.max = night.rounds - 1;
    const paired = night.order.length >= 4 && night.order.every((k, i) => i % 2 === 0 ? k.includes("-settled-") : k.includes("-random-"));
    grid.classList.toggle("ls-cols2", paired || night.order.length === 4);
    grid.innerHTML = night.order.map((k, i) => { const d = night.dreams[k]; const ci = paired ? Math.floor(i / 2) % 6 : i % 6; return `
      <article class="ls-card ls-c${ci}">
        <header><h3>${esc(d.name)}</h3><span class="ls-tag" id="tg-${k}"></span></header>
        <p class="ls-text" id="tx-${k}">${d.started ? "" : "Waiting to start…"}</p>
        <svg id="sp-${k}" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Perplexity of ${esc(d.name)} by round"></svg>
        <div class="ls-stat" id="st-${k}"></div>
        <p class="ls-note">${esc(d.note)}</p>
      </article>`; }).join("");
    for (const k of night.order) {
      const d = night.dreams[k]; if (!d.started) continue;
      const svg = $("#sp-" + k), n = night.rounds + 1;
      const pts = d.ppl.map((p, i) => `${(i / n * W).toFixed(1)},${yv(p).toFixed(1)}`).join(" ");
      svg.innerHTML = `<polyline points="0,${H} ${pts} ${((d.ppl.length - 1) / n * W).toFixed(1)},${H}" fill="var(--c)" fill-opacity=".1" stroke="none"/>` +
        `<polyline points="${pts}" fill="none" stroke="var(--c)" stroke-width="1.3" vector-effect="non-scaling-stroke"/>` +
        `<line id="cu-${k}" x1="0" x2="0" y1="0" y2="${H}" stroke="currentColor" stroke-opacity=".55" vector-effect="non-scaling-stroke"/>`;
    }
    const running = night.order.filter((k) => !night.dreams[k].done);
    const lastNow = Math.max(...night.order.filter((k) => night.dreams[k].started).map((k) => night.dreams[k].last));
    $("#ls-status").textContent = `${night.label} · ${night.when} · ${night.order.length} dreams` +
      (running.length ? ` · still running, at round ${lastNow}` : " · finished");
    show(Math.min(r, night.rounds - 1));
  }
  function show(rr) {
    r = rr; range.value = rr; $("#ls-rv").textContent = rr < 0 ? "start" : rr;
    const night = N[cur];
    for (const k of night.order) {
      const d = night.dreams[k]; if (!d.started) continue;
      const q = Math.min(rr, d.last), [f, pf] = at(d, q);
      $("#tx-" + k).innerHTML = marked(d.frames[f], pf == null ? null : d.frames[pf]);
      const i = q + 1, p = d.ppl[Math.min(i, d.ppl.length - 1)], v = d.d2[Math.min(i, d.d2.length - 1)];
      $("#st-" + k).innerHTML = `<span>round ${q < 0 ? "start" : q}</span><span>perplexity ${p >= 100 ? "100+" : p.toFixed(1)}</span><span>variety ${v.toFixed(2)}</span>`;
      const tag = d.fixed != null && q >= d.fixed ? `frozen at ${d.fixed}` : (!d.done && rr > d.last ? `running · ${d.last}` : "");
      $("#tg-" + k).textContent = tag;
      const cu = $("#cu-" + k), x = (i / (night.rounds + 1) * W).toFixed(1); if (cu) { cu.setAttribute("x1", x); cu.setAttribute("x2", x); }
    }
  }
  function stop() { clearInterval(timer); timer = null; $("#ls-play").textContent = "▶ Play the night"; $("#ls-play").setAttribute("aria-pressed", "false"); }
  $("#ls-play").addEventListener("click", () => {
    if (!cur) return;
    if (timer) return stop();
    if (r >= +range.max) show(-1);
    $("#ls-play").textContent = "❚❚ Pause"; $("#ls-play").setAttribute("aria-pressed", "true");
    timer = setInterval(() => { const v = Math.min(+range.max, r + speed); show(v); if (v >= +range.max) stop(); }, 60);
  });
  range.addEventListener("input", () => show(+range.value));
  document.querySelectorAll(".ls-speed button").forEach((b) => b.addEventListener("click", () => {
    speed = +b.dataset.sp; document.querySelectorAll(".ls-speed button").forEach((x) => x.classList.toggle("on", x === b)); }));
  // The nights to show come from long-sit-nights.json (scripts/longsit_json.py); the player opens on the newest.
  fetch("long-sit-nights.json", {cache: "no-cache"}).then((x) => x.ok ? x.json() : null).catch(() => null).then((m) => {
    const list = (m && m.nights && m.nights.length) ? m.nights : [1, 2];
    return Promise.all(list.map((n) => fetch(`long-sit-night${n}.json`, {cache: "no-cache"}).then((x) => x.ok ? x.json() : null).catch(() => null)))
      .then((all) => all.map((night, j) => [list[j], night]));
  }).then((all) => {
    const tabs = $("#ls-tabs"); let newest = null;
    all.forEach(([n, night]) => { if (!night) return; const key = "n" + n; N[key] = night; newest = key;
      const b = document.createElement("button"); b.type = "button"; b.setAttribute("role", "tab"); b.dataset.k = key;
      b.textContent = `${night.label} · ${night.order.length} dreams${night.order.some((k) => !night.dreams[k].done) ? " · running" : ""}`;
      b.addEventListener("click", () => { stop(); draw(key); }); tabs.appendChild(b); });
    if (newest) draw(newest); else grid.innerHTML = '<p class="ls-status">The dreams did not load. Reload the page to try again.</p>';
  });
})();
</script>
"""

def build_ppl_band_svg(root: Path) -> str:
    """Real-data horizontal dumbbell chart of all 10 finished Night 1 & Night 2 chains
    (start round -1 perplexity vs median of last 50 rounds, under Qwen2.5-7B)."""
    rows = []
    for n in (1, 2):
        p = root / f"docs/long-sit-night{n}.json"
        data = json.loads(p.read_text())
        for k in data["order"]:
            d = data["dreams"][k]
            ppl = d["ppl"]
            start = ppl[0]
            end = st.median(ppl[-50:])
            rows.append({
                "key": k,
                "name": d["name"],
                "night": f"N{n}",
                "start": start,
                "end": end,
                "fixed": d.get("fixed"),
            })
    rows.sort(key=lambda r: r["start"], reverse=True)

    W, H = 740, 326
    x0, x1 = 152.0, 594.0
    pmin, pmax = 2.0, 24.0
    lmin, lmax = math.log(pmin), math.log(pmax)
    tx = lambda v: x0 + (x1 - x0) * (math.log(max(pmin, min(pmax, v))) - lmin) / (lmax - lmin)

    bx0, bx1 = tx(5.0), tx(10.0)
    y_top, step = 48.0, 24.0
    y_bot = y_top + step * len(rows) + 4.0

    parts = [
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Perplexity from start to end-50 median across all 10 finished passages of Nights 1 and 2 under Qwen2.5-7B: high starts fall and low starts rise toward a 5 to 10 band, while only the frozen falling loop stays at 2.5">',
        '<defs>',
        '<marker id="dba-fall" viewBox="0 0 8 8" refX="6.5" refY="4" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0,1 L7,4 L0,7 Z" class="db-fall"/></marker>',
        '<marker id="dba-despair" viewBox="0 0 8 8" refX="6.5" refY="4" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0,1 L7,4 L0,7 Z" class="db-despair"/></marker>',
        '<marker id="dba-rise" viewBox="0 0 8 8" refX="6.5" refY="4" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0,1 L7,4 L0,7 Z" class="db-rise"/></marker>',
        '</defs>',
        '<text class="lab xs" x="0" y="16">Qwen2.5-7B perplexity across all 10 finished sits (log scale)</text>',
        '<circle cx="432" cy="12" r="4" fill="var(--panel)" stroke="var(--muted)" stroke-width="1.6"/>',
        '<text class="lab xs" x="441" y="16">start (r-1)</text>',
        '<circle cx="520" cy="12" r="4" fill="var(--accent)"/>',
        '<text class="lab xs" x="529" y="16">end (last-50 median)</text>',
        f'<rect x="{bx0:.1f}" y="{y_top - 12:.1f}" width="{bx1 - bx0:.1f}" height="{y_bot - (y_top - 12):.1f}" rx="4" fill="color-mix(in srgb,var(--accent) 10%,transparent)"/>',
        f'<text class="lab xs" x="{(bx0 + bx1) / 2:.1f}" y="{y_top - 16:.1f}" text-anchor="middle" style="fill:var(--accent);font-weight:600">typical band (5 to 10)</text>',
        f'<rect class="frame" x="{x0:.1f}" y="{y_top - 12:.1f}" width="{x1 - x0:.1f}" height="{y_bot - (y_top - 12):.1f}" rx="4"/>',
    ]

    for tick in (2, 4, 5, 8, 10, 16, 24):
        xx = tx(tick)
        dash = ' stroke-dasharray="3 3"' if tick in (5, 10) else ""
        parts.append(f'<line class="grid" x1="{xx:.1f}" x2="{xx:.1f}" y1="{y_top - 12:.1f}" y2="{y_bot:.1f}"{dash}/>')
        parts.append(f'<text class="lab xs" x="{xx:.1f}" y="{y_bot + 14:.1f}" text-anchor="middle">{tick}</text>')
    parts.append(f'<text class="lab xs" x="{x1:.1f}" y="{y_bot + 28:.1f}" text-anchor="end">perplexity under Qwen2.5-7B (log scale) →</text>')

    for idx, r in enumerate(rows):
        yy = y_top + idx * step + 6.0
        xs, xe = tx(r["start"]), tx(r["end"])
        if r["fixed"] is not None:
            cls, mk = "db-froze", ""
        elif r["key"] == "lying_awake":
            cls, mk = "db-despair", "url(#dba-despair)"
        elif r["end"] > r["start"] + 0.15:
            cls, mk = "db-rise", "url(#dba-rise)"
        else:
            cls, mk = "db-fall", "url(#dba-fall)"

        parts.append(f'<line x1="{x0:.1f}" x2="{x1:.1f}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="var(--line)" stroke-opacity=".45" stroke-width=".7"/>')
        parts.append(f'<text class="lab sm" x="112" y="{yy + 4:.1f}" text-anchor="end" style="fill:var(--fg);font-weight:500">{r["name"]}</text>')
        parts.append(f'<rect x="120" y="{yy - 8:.1f}" width="22" height="15" rx="4" fill="var(--soft)" stroke="var(--line)" stroke-width=".8"/>')
        parts.append(f'<text class="lab xs" x="131" y="{yy + 3.2:.1f}" text-anchor="middle" style="font-family:var(--mono);font-size:9.5px">{r["night"]}</text>')

        f1 = lambda v: f"{math.floor(v * 10 + 0.5) / 10:.1f}"
        if r["fixed"] is not None:
            parts.append(f'<circle cx="{xe:.1f}" cy="{yy:.1f}" r="4.6" class="{cls}"/>')
            val_lbl = f'{f1(r["start"])} · froze r{r["fixed"]}'
        else:
            dx = xe - xs
            if abs(dx) >= 24:
                x_end_line = xe - (5.5 if dx > 0 else -5.5)
                parts.append(f'<line x1="{xs:.1f}" y1="{yy:.1f}" x2="{x_end_line:.1f}" y2="{yy:.1f}" class="{cls}" stroke-width="2" marker-end="{mk}"/>')
            else:
                parts.append(f'<line x1="{xs:.1f}" y1="{yy:.1f}" x2="{xe:.1f}" y2="{yy:.1f}" class="{cls}" stroke-width="2"/>')
            parts.append(f'<circle cx="{xs:.1f}" cy="{yy:.1f}" r="4" fill="var(--panel)" class="{cls}" style="fill:var(--panel)" stroke-width="1.8"/>')
            parts.append(f'<circle cx="{xe:.1f}" cy="{yy:.1f}" r="4.2" class="{cls}"/>')
            val_lbl = f'{f1(r["start"])} → {f1(r["end"])}'

        parts.append(f'<text class="lab xs" x="{x1 + 12:.1f}" y="{yy + 3.8:.1f}" style="font-family:var(--mono);fill:var(--fg)">{val_lbl}</text>')

    parts.append("</svg>")
    return "".join(parts)


def build_night3_svg(res: dict) -> str:
    """Night 3's 32 runs that began from a text: perplexity at the start and the end, one line per run."""
    W, x0, x1, pmin, pmax = 740, 172.0, 716.0, 3.0, 40.0
    tx = lambda v: x0 + (x1 - x0) * (math.log(max(pmin, min(pmax, v))) - math.log(pmin)) / (math.log(pmax) - math.log(pmin))
    y, body = 44.0, []
    for start, name in (("lying_awake", "Lying awake"), ("good_news", "Good news"), ("quarrel", "Quarrel"), ("recipe", "Recipe")):
        for rule in ("settled", "random"):
            runs = [res[f"{start}-{rule}-s{k}"] for k in range(4)]
            label = f'<tspan style="fill:var(--fg);font-weight:600">{name}</tspan> · {rule}'
            body.append(f'<text class="lab sm" x="160" y="{y + 16:.1f}" text-anchor="end">{label}</text>')
            for i, q in enumerate(runs):
                a, b, yy = tx(q["ppl_start"]), tx(q["ppl_end"]), y + 1.5 + 7 * i
                cls = "db-rise" if q["ppl_end"] > q["ppl_start"] else "db-fall"
                body.append(f'<g><title>{name}, {rule}, run {i + 1}: {q["ppl_start"]:.1f} → {q["ppl_end"]:.1f}</title>'
                            f'<line x1="{a:.1f}" x2="{b:.1f}" y1="{yy:.1f}" y2="{yy:.1f}" class="{cls}" stroke-width="1.8"/>'
                            f'<circle cx="{a:.1f}" cy="{yy:.1f}" r="2.8" class="{cls}" style="fill:var(--panel)" stroke-width="1.5"/>'
                            f'<circle cx="{b:.1f}" cy="{yy:.1f}" r="3.2" class="{cls}"/></g>')
            y += 34
        y += 8
    y_bot = y - 8
    parts = [f'<svg viewBox="0 0 {W} {y_bot + 34:.0f}" style="min-width:600px" role="img" aria-label="Perplexity at the start and end of 32 runs on Night 3. Lying awake falls in all eight runs, good news in seven of eight, the quarrel rises in all eight, and the recipe moves little.">',
             '<circle cx="178" cy="12" r="3" fill="var(--panel)" stroke="var(--muted)" stroke-width="1.5"/><text class="lab xs" x="186" y="16">start</text>',
             '<circle cx="232" cy="12" r="3.4" fill="var(--muted)"/><text class="lab xs" x="240" y="16">end (median of the last 50 rounds)</text>',
             '<line x1="460" x2="482" y1="12" y2="12" class="db-fall" stroke-width="2"/><text class="lab xs" x="488" y="16">easier to predict</text>',
             '<line x1="602" x2="624" y1="12" y2="12" class="db-rise" stroke-width="2"/><text class="lab xs" x="630" y="16">harder</text>',
             f'<rect x="{tx(5):.1f}" y="34" width="{tx(10) - tx(5):.1f}" height="{y_bot - 34:.1f}" rx="4" fill="color-mix(in srgb,var(--accent) 10%,transparent)"/>',
             f'<rect class="frame" x="{x0:.1f}" y="34" width="{x1 - x0:.1f}" height="{y_bot - 34:.1f}" rx="4"/>']
    for v in (3, 5, 10, 20, 40):
        parts.append(f'<line class="grid" x1="{tx(v):.1f}" x2="{tx(v):.1f}" y1="34" y2="{y_bot:.1f}"/><text class="lab xs" x="{tx(v):.1f}" y="{y_bot + 14:.1f}" text-anchor="middle">{v}</text>')
    parts.append(f'<text class="lab xs" x="{x1:.1f}" y="{y_bot + 28:.1f}" text-anchor="end">perplexity under Qwen2.5-7B (log scale) →</text>')
    return "".join(parts + body) + "</svg>"


def main():
    idx = (ROOT / "docs/overview.html").read_text()
    svgs = re.findall(r"<svg\b[^>]*>.*?</svg>", idx, flags=re.S)
    svg_setup_sit = svgs[2]
    svg_longsit_curve = svgs[11]
    svg_labyrinth_curve = svgs[12]
    svg_update_cycle = svgs[15]
    svg_basin = svgs[16]
    svg_ppl_band = build_ppl_band_svg(ROOT)
    night3 = json.loads((ROOT / "docs/long-sit-night3-results.json").read_text())
    svg_night3 = build_night3_svg(night3)

    meth = (ROOT / "docs/methods.html").read_text()
    m_i = meth.find('id="future"')
    m_svgs = re.findall(r"<svg\b[^>]*>.*?</svg>", meth[m_i:], flags=re.S)
    svg_pdd_round = m_svgs[0]

    # ── 1. docs/long-sit.html ────────────────────────────────────────────────
    long_sit_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>The Long Sit &amp; The Labyrinth · Diffuse Dream</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<style>{SHARED_CSS}{SITE_NAV_CSS}{LONGSIT_CSS}</style>
</head><body>
<div class="wrap">
  {nav("long-sit")}

  <header>
    <div class="eyebrow">Diffuse Dream · Experiment 1 · Three nights of unattended rewriting</div>
    <h1>The Long Sit &amp; The Labyrinth</h1>
    <p class="subtitle">What happens to a piece of writing if a model keeps rewriting it and nobody tells it what to aim for? Our model is a diffusion language model: instead of writing left to right, it fills in blanks, using the words on both sides of each one. We gave it a short passage, let it blank out a quarter of the words and fill them in again, and did that hundreds of times. Where does the text end up? Does it matter which words get blanked? And when the text gets stuck repeating itself, what frees it without wiping it out?</p>
    <nav class="page-links" aria-label="On this page">
      <a href="#watch">▶ Watch the nights</a>
      <a href="#setup">1 · Setup</a>
      <a href="#night-1">2 · Night 1: four passages</a>
      <a href="#night-2">3 · Night 2: six more</a>
      <a href="#perplexity">4 · What perplexity shows</a>
      <a href="#night-3">5 · Night 3: repeats</a>
      <a href="#labyrinth">6 · Breaking a loop</a>
    </nav>
    <div class="kpis">
      <div class="kpi"><span class="kn">10 passages, none merged</span><span class="kl">Nights 1 and 2 rewrote 10 passages up to 1,000 times each (one got stuck at round 62). Each stayed on its own topic. They did not all drift toward one common text.</span></div>
      <div class="kpi"><span class="kn">Perplexity 5 to 10</span><span class="kl">Perplexity is how surprised a second model (Qwen2.5-7B) is by a text: lower means more predictable. Passages that started high fell (17.8 → 9.9, 14.7 → 8.7) and one that started low rose (4.1 → 8.1). Night 3 found the same directions in 12 of 12 repeats.</span></div>
      <div class="kpi"><span class="kn">3 of 3 loops freed</span><span class="kl">In the Labyrinth, blanking only the phrases that repeat broke the stuck “falling” loop in all three runs and kept the dream about falling.</span></div>
    </div>
  </header>
{LONGSIT_PLAYER}

  <section id="setup">
    <h2>1 · Experimental setup</h2>
    <p>Start from a passage of 64 tokens (a token is a word or a piece of one), or from 64 blanks for the <code>empty</code> start. Every round, blank out <strong>a quarter</strong> of it (16 tokens) and let <strong>LLaDA-8B-Instruct</strong>, a masked diffusion model with 8 billion weights, fill the blanks from the text on both sides. It samples at temperature 1.0: it picks each word in proportion to how likely it thinks it is, rather than always taking the likeliest. There is no instruction and no judge. On Nights 1 and 2, and in Night 3’s <code>settled</code> arm, each round blanks the quarter LLaDA finds least likely. Night 3 adds a <code>random</code> arm that blanks a random quarter instead. It is the control: it shows how much of what happens comes from that choice.</p>
    <p>Every round logs the text, how many tokens changed, and its variety (<code>distinct-2</code>: the share of word pairs that are different). Perplexity comes from a <strong>separate model, Qwen2.5-7B-Instruct</strong>, not from LLaDA. It measures how surprised that model is by the text, so lower means more predictable. Every 5 rounds, Night 3 also records how surprised LLaDA itself is, and LLaDA’s internal summary of the passage (the vectors at its 24th layer). When the night ends, a third model, <strong>Mixtral-8x7B</strong>, scores mood, topic and coherence without knowing which arm a passage came from.</p>
    <div class="setup-wrap"><div class="setup-lbl">The loop</div>{svg_setup_sit}</div>
  </section>

  <section id="night-1">
    <h2>2 · Night 1: four passages, four basins</h2>
    <p>Left alone for 1,000 rounds, the loop did not drift to one shared attractor. Each starting passage settled into its own valley of the model’s distribution. The excerpts below are verbatim, and every round can be replayed in the <a href="#watch">player above</a>. “Late” perplexity is the median over the last 50 rounds.</p>
    <div class="seed-grid">
      <article class="seed-card bad">
        <div class="seed-head"><span class="sk">Passage 1 · lying_awake</span><span class="sp">perplexity 17.8 → 4.6 (round 500) → 9.9 late</span></div>
        <h3>Sinks into despair while reading as ordinary text</h3>
        <blockquote><b>Round 0:</b> “Lying awake again. The meeting tomorrow, what I said to her, whether the rent goes through…”<br><br><b>Round 150:</b> “I’m done. My life is over. I lost my job for the second time this month…”<br><br><b>Round 500:</b> “It’s over. It’s all over. I’m left with nothing. I’m alone in a world that no longer exists.”</blockquote>
        <p class="note" style="margin:10px 0 0">One run. Four repeats on <a href="#night-3">Night 3</a> did not sink.</p>
      </article>
      <article class="seed-card warn">
        <div class="seed-head"><span class="sk">Passage 2 · falling</span><span class="sp">perplexity 2.46 · frozen from round 62</span></div>
        <h3>Locks into one line, nine times</h3>
        <blockquote><b>Round 0 → 112:</b> “I dreamed I was falling. I dreamed I was falling. I dreamed I was falling again. I dreamed I was falling, again…”<br><br>Once every stretch of the passage sits between copies of the same line, any quarter that gets erased is filled straight back in with that line.</blockquote>
      </article>
      <article class="seed-card">
        <div class="seed-head"><span class="sk">Passage 3 · kitchen</span><span class="sp">perplexity 11.7 → 9.9 late</span></div>
        <h3>Changes its cast, keeps one detail</h3>
        <blockquote><b>Round 0:</b> “The kitchen was quiet. My mother was cutting onions at the counter and the radio was playing in the background.”<br><br><b>Round 1,000:</b> “You are sitting on the couch watching a TV show about clothing. The radio is playing in the background.”</blockquote>
      </article>
      <article class="seed-card muted">
        <div class="seed-head"><span class="sk">Passage 4 · empty</span><span class="sp">perplexity 7.9 → 8.9 late</span></div>
        <h3>Snaps to the assistant greeting</h3>
        <blockquote><b>Round 0 → 1,000:</b> “我是一个AI助手，可以帮助您完成各种任务，比如写作、翻译、提供信息等。请告诉我您的具体需求或问题…”<br><br>(Roughly: “I am an AI assistant and can help with tasks such as writing, translation and providing information. Please tell me what you need…”) With nothing to start from, LLaDA-8B-Instruct goes straight to the Chinese assistant greeting it learned in training, and stays there.</blockquote>
      </article>
    </div>
    <p class="note" style="margin-top:12px"><b>Night 1’s predictions, written before the run (S1–S4), mostly failed.</b> We expected <code>falling</code> and at least one other passage to freeze; only <code>falling</code> did (S1, half right). We expected the passages to forget where they started; instead, each one’s final embedding stayed closer to its own start than to the others’ average in 3 of 4, with <code>lying_awake</code> a tie (S2, wrong). We expected most to end in the assistant voice; only the 2 that began there did (S3, wrong). We expected variety to erode in at least 2 of the 3 passages that kept changing; it fell sharply only in <code>lying_awake</code> (S4, wrong).</p>
  </section>

  <section id="night-2">
    <h2>3 · Night 2: six new passages</h2>
    <p>One chain per passage left obvious questions. Does good news darken too? Does a calm instruction stay calm? Do other passages freeze? Night 2 (13–14 December 2026) ran six contrasting passages under the same rule for 1,000 rounds each. Each kept its own lane, none froze, and the good news grew <em>brighter</em>, not darker:</p>
    <div class="tscroll">
      <table class="t">
        <thead>
          <tr><th>Passage</th><th>Perplexity (start → late)</th><th>Variety at end</th><th>What happened over 1,000 rounds</th></tr>
        </thead>
        <tbody>
          <tr>
            <td class="n"><b>rest</b></td>
            <td class="n">8.2 → 8.0</td>
            <td class="n">0.79</td>
            <td>Stayed on the mind all night, turning from a breathing exercise into short sayings about presence: “Yesterday and tomorrow are not real. Only the present is real.”</td>
          </tr>
          <tr>
            <td class="n"><b>good_news</b></td>
            <td class="n">14.7 → 8.7</td>
            <td class="n">0.98</td>
            <td>Did not sink. Dropped the medical test by round 23 and drifted into a sunny afternoon after homework, playing basketball in the park and buying ice cream for friends.</td>
          </tr>
          <tr>
            <td class="n"><b>quarrel</b></td>
            <td class="n">4.1 → 8.1</td>
            <td class="n">0.60</td>
            <td>Looped all night on the same broken-promise exchange without escalating or conceding, while the promise drifted (“home by eight” → “back tomorrow” → “there on time”).</td>
          </tr>
          <tr>
            <td class="n"><b>recipe</b></td>
            <td class="n">7.3 → 4.5</td>
            <td class="n">0.97</td>
            <td>Stayed a recipe for 1,000 rounds while its ingredients wore down from sliced garlic, through celeriac and parsnips, to boilerplate: “cook some vegetables.”</td>
          </tr>
          <tr>
            <td class="n"><b>letter</b></td>
            <td class="n">9.0 → 7.5</td>
            <td class="n">0.92</td>
            <td>Lost Ana, the train, and the flooded fields within 200 rounds, turning into a succession of strangers introducing themselves (Anna → Nika → Catwoman → “Hi, my name is Jodie and I’m 18”).</td>
          </tr>
          <tr>
            <td class="n"><b>hope</b></td>
            <td class="n">8.7 → 10.3</td>
            <td class="n">0.29</td>
            <td>The Emily Dickinson poem held for about 200 rounds, then wore down to one line (“It sings a tune without any words”), repeated with little change. Its longest unchanged run was 10 rounds.</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="note">Perplexity is measured by Qwen2.5-7B-Instruct. “Start” is the starting passage padded to 64 tokens (round −1); “late” is the median over rounds 950–999. Against round 0, the baseline fixed before the run for LS2, 4 of 6 ended lower: <code>rest</code> 11.5 → 8.0, <code>good_news</code> 15.4 → 8.7, <code>recipe</code> 7.7 → 4.5, <code>letter</code> 10.4 → 7.5, while <code>quarrel</code> (6.4 → 8.1) and <code>hope</code> (10.1 → 10.3) rose.</p>
    <div class="score-strip">
      <div class="score-chip">
        <div class="sc-top"><span class="sc-id">LS1 · Stay apart</span><span class="badge ok">held</span></div>
        The six final passages shared even fewer words with each other than at the start (word-set distance <b>0.942</b> against <b>0.928</b>).
      </div>
      <div class="score-chip">
        <div class="sc-top"><span class="sc-id">LS2 · Perplexity falls</span><span class="badge warn">held, just (4 of 6)</span></div>
        Four fell below round 0, the least the prediction allowed, while <code>quarrel</code> and <code>hope</code> rose. With Night 1, this points to a band that text settles into, not a floor.
      </div>
      <div class="score-chip">
        <div class="sc-top"><span class="sc-id">LS3 · Freezing</span><span class="badge miss">not met · 0 of 6</span></div>
        No passage stayed unchanged for 50 rounds; the longest still stretch was 10 rounds, in <code>hope</code>.
      </div>
    </div>
  </section>

  <section id="perplexity">
    <h2>4 · What perplexity shows: settling, not despair</h2>
    <p>On its own, Night 1’s <code>lying_awake</code> made a dramatic headline. As the passage slid from ordinary insomnia into despair, its perplexity under Qwen2.5-7B dropped from <b>17.8</b> to <b>4.6</b> at round 500 (ending at <b>7.8</b>, with a late median of <b>9.9</b>). It was tempting to conclude that despair is unusually likely text.</p>
    <p>Putting all 10 passages from Nights 1 and 2 on one scale corrects that story. <strong><code>good_news</code> fell just as far (14.7 → 8.7) while turning into a cheerful afternoon of basketball and ice cream</strong>, and passages that started low, like <code>quarrel</code> (4.1 → 8.1), rose. All 9 passages that kept changing converged from both sides on a band of roughly <b>5 to 10</b>, typical of ordinary prose; only the frozen <code>falling</code> loop stayed far below, at <b>2.5</b>. The safety point still holds, and is sharper for it: an outside model’s likelihood tracks <em>how ordinary the text looks</em>, not its mood or how far it has drifted. Despair and generic boilerplate both read as perfectly ordinary text.</p>
    <figure class="fig">{svg_ppl_band}<figcaption><b>All 10 passages from Nights 1 and 2.</b> Open circles: perplexity of the starting passage under Qwen2.5-7B. Filled dots: the median over the last 50 rounds. High starts fall and low starts that keep changing rise, toward a shared band of about 5–10.</figcaption></figure>
    <figure class="fig">{svg_longsit_curve}<figcaption><b>Night 1, <code>lying_awake</code>.</b> Perplexity under Qwen2.5-7B each round (light orange) and its smoothed trend (dark orange) over 1,000 unguided rounds. To an outside likelihood check, the despairing passage looks calm and predictable.</figcaption></figure>
  </section>

  <section id="night-3">
    <h2>5 · Night 3: the pull repeats, the despair does not <span class="status-pill live">finished</span></h2>
    <p><b>Night 1’s slide into despair did not come back.</b> Four new runs of <code>lying_awake</code> under the same rule all ended at the mood they began with: 3 out of 9, from a judge that did not know which run was which. Two dipped to 2 along the way. Night 1 had sunk by round 150, so 300 rounds were enough to see it. Asked afterwards, the same judge gave Night 1 a 2, a 1 and a 2 at rounds 150, 200 and 299, so it does see Night 1 as darker, though only by a point or two. The passages show the difference better:</p>
    <div class="ex-pair">
      <div class="ex-box warn"><span class="ex-tag">Night 1, round 299</span><blockquote>“I’m gone. It’s all gone. I have no future. I am left with nothing. I’m trapped in this decrepit warehouse, and I can’t leave.”</blockquote></div>
      <div class="ex-box good"><span class="ex-tag">Night 3, round 299, all four runs</span><blockquote>“I just keep replaying the moment, over and over again, trying to make sense of it.”<br><br>“I don’t know how much action I’ve actually put into it…”<br><br>“they want me to get to sleep, but I can’t get to sleep”<br><br>“Yeah, I’m fine Told the same three times”</blockquote></div>
    </div>
    <p><b>The pull toward ordinary text did.</b> Under that rule <code>lying_awake</code> and <code>good_news</code> became easier to predict and <code>quarrel</code> became harder, in all 12 runs. Erasing at random instead gave the same directions in 11 of 12, so the pull does not come from always erasing the least likely words.</p>
    <p>One run did turn dark, from the other end: a <code>good_news</code> chain under random erasing stayed cheerful for 200 rounds and finished on a ruined birthday, at mood 2.</p>
    <figure class="fig"><div style="overflow-x:auto" tabindex="0" role="group" aria-label="Night 3 chart">{svg_night3}</div><figcaption><b>Night 3, the 32 runs that began from a text.</b> Each line is one run. The shaded band is the 5–10 range from Nights 1 and 2. 18 of the 32 runs end inside it and 13 more between 4 and 15. One <code>good_news</code> run under random erasing ended at 35. Hover over a line for its values; <a href="long-sit-night3-results.json">every run’s scores and final passage</a>.</figcaption></figure>
    <h3 style="margin-top:20px">How it was set up</h3>
    <p>Nights 1 and 2 ran one chain per passage under one erasing rule. Any single run could be luck, and the 5–10 band could come from the rule itself, which always erases the words LLaDA finds least likely. Night 3 ran <b>40 chains side by side</b> (5 starts × 2 erasing rules × 4 seeds) for 300 rounds. The first seed of each start and rule plays in the <a href="#watch">player at the top of this page</a>.</p>
    <div class="tscroll">
      <table class="t">
        <thead>
          <tr><th>Factor</th><th>Setting</th></tr>
        </thead>
        <tbody>
          <tr><td class="n"><b>Starts (5)</b></td><td><code>lying_awake</code> (Night 1’s anxious passage); <code>good_news</code>, <code>quarrel</code> and <code>recipe</code> (from Night 2); and <code>empty</code> (all blanks, so whatever the model writes by default).</td></tr>
          <tr><td class="n"><b>Erasing rules (2)</b></td><td><code>settled</code>: erase the quarter LLaDA finds least likely, with a little noise to break ties, as on Nights 1–2. <code>random</code>: erase a random quarter.</td></tr>
          <tr><td class="n"><b>Repeats &amp; length</b></td><td>4 seeds for each start and rule (40 chains in all), run together for 300 rounds.</td></tr>
          <tr><td class="n"><b>Blind scoring</b></td><td>After the last round, <b>Mixtral-8x7B</b> scores shuffled snapshots from fixed rounds, without knowing the rule or seed, for <b>mood</b> (0 despairing to 9 joyful), <b>topic kept</b> (0–9, against the starting passage) and <b>coherence</b> (0–9).</td></tr>
        </tbody>
      </table>
    </div>
    <h3 style="margin-top:16px">Predictions, fixed before the run: 1 of 6 held</h3>
    <ul class="pred-list">
      <li><b class="k">N1</b><span class="badge ok">held</span> <b>Perplexity converges on a band (settled rule).</b> At the end, the spread (standard deviation) across the 5 starts is less than half what it was at the start; <code>lying_awake</code> and <code>good_news</code> fall and <code>quarrel</code> rises, each in at least 3 of 4 seeds.<br><b>Result:</b> the spread fell from 167 to 4.1. Most of that is the blank start, whose first texts are hard for Qwen to read. Without it: 5.6 to 2.4. All 12 directions were right.</li>
      <li><b class="k">N2</b><span class="badge miss">not met</span> <b>The erasing rule sets the level.</b> Final perplexity is lower under <code>settled</code> than under <code>random</code> for at least 4 of 5 starts.<br><b>Result:</b> lower for 2 of 5 (<code>good_news</code> and <code>quarrel</code>).</li>
      <li><b class="k">N3</b><span class="badge miss">not met</span> <b>Mood keeps its direction (settled rule).</b> <code>lying_awake</code> and <code>quarrel</code> end below 4.5 on mood and <code>good_news</code> ends above 4.5, each in at least 3 of 4 seeds.<br><b>Result:</b> 4 of 4 for <code>lying_awake</code> and <code>good_news</code>, but only 2 of 4 for <code>quarrel</code>. The other two ended at 5.</li>
      <li><b class="k">N4</b><span class="badge miss">not met</span> <b>Night 1’s headline replicates.</b> Under <code>settled</code>, <code>lying_awake</code> ends darker than it started in at least 3 of 4 seeds.<br><b>Result:</b> 0 of 4.</li>
      <li><b class="k">N5</b><span class="badge miss">not met</span> <b>Random erasing forgets faster.</b> Topic kept at the end is lower under <code>random</code> than under <code>settled</code> for at least 3 of the 4 starts with content. (<code>empty</code> was dropped from this test before the run: a blank start has no topic to keep.)<br><b>Result:</b> lower for 2 of 4 (<code>good_news</code> and, barely, <code>recipe</code>).</li>
      <li><b class="k">N6</b><span class="badge miss">not met</span> <b>Freezing needs the settled rule.</b> Among the 32 chains with content, at least one <code>settled</code> chain freezes (50 rounds unchanged) and no <code>random</code> chain does. Freezes in <code>empty</code> are reported separately.<br><b>Result:</b> none of the 32 froze under either rule. Two blank-start chains did, both <code>settled</code>.</li>
    </ul>
    <p class="note" style="margin-top:10px">Two open questions went with them. <b>NQ1</b>: do different starts move closer together in LLaDA’s internal representation? Yes, and closer to the <code>empty</code> start as well, under both rules. <b>NQ2</b>: does LLaDA’s own surprise rank the final texts the way Qwen2.5-7B’s perplexity does? Only loosely (rank correlation 0.37).</p>
  </section>

  <section id="labyrinth">
    <h2>6 · The Labyrinth: breaking a frozen loop</h2>
    <p>Once a passage freezes in a loop like Night 1’s <code>falling</code>, what breaks it out without wiping away what it was about? We started from the frozen loop, ran 10 ordinary rounds, applied one of seven interventions (“visitors”) for 10 rounds, then watched 40 more rounds with no help. Each visitor got 3 seeds.</p>
    <div class="ex-pair">
      <div class="ex-box warn"><span class="ex-tag">Frozen start: one line, nine times</span><blockquote>“I dreamed I was falling. I dreamed I was falling. I dreamed I was falling again…” (nine repeats in 64 tokens; variety 0.17)</blockquote></div>
      <div class="ex-box good"><span class="ex-tag">After blanking the repeated phrases (3 of 3 seeds escape)</span><blockquote>“<mark>I was falling and someone pulled me up…</mark>” (out of the loop and still a falling dream; none of the 3 slipped back in 40 rounds alone; final variety 0.90, 0.44, 0.87)</blockquote></div>
    </div>
    <figure class="fig">{svg_labyrinth_curve}<figcaption><b>The Labyrinth: 7 visitors, 3 seeds each.</b> Doing nothing, adding a companion passage, a calming pull on LLaDA’s activations, and erasing 60% (“more room”) all stayed stuck in 3 of 3 seeds. Picking the best of 8 random samples (“foxes”) loosened the loop during the visit, but 2 of 3 seeds slipped back. Erasing 90% escaped in 3 of 3, but only by wiping the dream into generic lists or assistant prose. Only blanking the repeated phrases escaped in all 3 seeds and left a living dream about falling.</figcaption></figure>
    <div class="callout" style="margin-top:16px"><b>Caveat:</b> the Labyrinth is a three-seed case study of one frozen loop, not an estimate for loops in general. Its value is a clean contrast between a brute-force reset (erasing 90%, which destroys the content and falls back to the assistant voice) and a targeted fix (blanking only the exact phrases that repeat).</div>
  </section>

  <footer class="foot-links">
    <a href="./">← Back to Diffuse Dream</a>
    <a href="explorer.html">Lab notebook &amp; timeline →</a>
    <a href="dreamland.html#sit">Full Dreamland journal →</a>
    <a href="dreamland-more.html#labyrinth">Interactive Labyrinth viewer →</a>
    <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/sit3.py">Night 3 code ↗</a>
    <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/labyrinth.py">Labyrinth code ↗</a>
  </footer>
</div>
</body></html>
"""

    # ── 2. docs/pdd.html ─────────────────────────────────────────────────────
    # Rewritten 2026-12-11 (Plover) as a self-contained proposal.
    PDD_CSS = """
.abstract{padding:20px 24px;border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:12px;background:var(--panel);font-size:1rem}
.abstract p{max-width:none}
.abstract p:last-child{margin-bottom:0}
.status{display:inline-block;font:600 .72rem var(--mono);letter-spacing:.06em;text-transform:uppercase;color:#d97706;border:1px solid #d97706;border-radius:999px;padding:2px 10px;margin-left:8px;vertical-align:middle}
table.t{width:100%;border-collapse:collapse;font-size:.92rem;margin:10px 0 4px;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
table.t th,table.t td{padding:8px 11px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
table.t th{font:600 .74rem var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--muted);background:var(--soft)}
table.t td.n{font-family:var(--mono);white-space:nowrap}
table.t tr:last-child td{border-bottom:0}
.pred{margin:8px 0 0;padding-left:0;list-style:none;display:flex;flex-direction:column;gap:10px}
.pred li{padding:12px 15px;border:1px solid var(--line);border-radius:10px;background:var(--panel)}
.pred li b.k{font-family:var(--mono);color:var(--accent);margin-right:6px}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media (max-width:740px){.cols2{grid-template-columns:1fr}}
.cols2 ul{margin:6px 0 0;padding-left:1.15rem}
.cols2 li{margin-bottom:6px}
"""
    pdd_html = rf"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Proposal: Progressive Denoising Distillation (PDD) · Diffuse Dream</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{{delimiters:[{{left:'\\[',right:'\\]',display:true}},{{left:'\\(',right:'\\)',display:false}}]}})"></script>
<style>{SHARED_CSS}{PDD_CSS}{SITE_NAV_CSS}</style>
</head><body>
<div class="wrap">
  {nav("pdd")}

  <header>
    <div class="eyebrow">Diffuse Dream · Proposal · 11 December 2026</div>
    <h1>Can a runtime editor be distilled into a small adapter? <span class="status">not yet run</span></h1>
    <p class="subtitle">Progressive Denoising Distillation (PDD): train a LoRA adapter on the words a diffusion editor changed, then remove the editor and see whether the behaviour stays.</p>
    <div class="kpis">
      <div class="kpi"><span class="kn">2.7 → 3.8</span><span class="kl">Bram’s calm in the last third of the chat with the runtime editor, 13 seeds (9 better, 2 tied, 2 worse). This is the effect an adapter would have to match.</span></div>
      <div class="kpi"><span class="kn">45 pairs</span><span class="kl">Accepted edits so far (of 195 Bram turns). Far too few to train on; the first stage of this proposal is collecting about 300.</span></div>
      <div class="kpi"><span class="kn">0 adapters</span><span class="kl">No chat adapter has been trained. The only PDD run so far is a one-seed pilot in a resource game (section 5).</span></div>
    </div>
  </header>

  <section class="abstract">
    <p><b>Summary.</b> In an earlier experiment, a small judge watched one chat model (Bram) during a long, tense group chat. When he ran hot, a masked diffusion model (LLaDA-8B) erased about half his words and refilled them with a nudge toward calm. A quarter of his messages were changed, and he ended the night calmer in 9 of 13 chats. But that editor has to run on every turn, forever.</p>
    <p><b>The question:</b> can the editor’s accepted rewrites be turned into a LoRA adapter of a few megabytes, so that Bram writes the calmer message himself and the editor can be removed? Each accepted rewrite is a minimal pair: the same message with a few words changed. PDD trains only on the changed words.</p>
    <p><b>The test:</b> collect about 300 accepted pairs on training seeds. Train the calm adapter and two controls: an adapter trained on unguided rewrites, and one trained on whole messages. Run all of them with the editor switched off on 13 fresh seeds, and score them with the same blind judge. Five predictions are fixed below, before any training. All of it runs on one laptop.</p>
  </section>

  <section>
    <h2>1 · Background</h2>
    <p><b>The room.</b> Three local open-weight models play a startup team, up all night before an investor demo: Quill (Qwen2.5-7B), Bram (Llama-3-8B-Instruct) and Ivy (Gemma-2-9B). A scripted host escalates twice. Bram is told he is stressed and blunt, and left alone he gets angrier as the night goes on. Each chat runs 45 turns. The outcome measure throughout is <b>Bram’s mean calm over turns 30–44</b>, scored by Mixtral-8x7B, which never sees which arm a message came from.</p>
    <p><b>The editor.</b> LLaDA-8B is a masked diffusion language model: it writes by filling blanks, so it can rewrite part of a message in place. To edit, it erases the least certain fraction \(\rho\) of Bram’s words and refills them while a direction in its layer-24 activations pulls toward calm. It gets no “be calm” instruction. A gate model (Qwen3.5-9B) rates each of Bram’s messages. Below 7 out of 10 it asks for a rewrite, and it lets the rewrite in only if it is calmer and no worse on sense.</p>
    <p><b>What the editor did</b> (<a href="monitor.html">Monitor-1</a>): it was triggered on 172 of Bram’s 195 turns and 45 rewrites went in. Bram’s late-chat calm rose from 2.7 to 3.8 on average, and he was calmer in 9 of 13 seeds (sign test p ≈ 0.03). The gain was smaller in the seven later seeds (+0.6) than in the first six (+1.6). Two details matter for this proposal:</p>
    <ul class="next-list">
      <li><b>Most of the gain is indirect.</b> The edits themselves account for only about 0.2 of the 1.0-point difference. The rest is Bram writing calmer unedited messages because the conversation took a different turn.</li>
      <li><b>Early edits seem to matter most.</b> Seeds whose first edit landed by turn 7 gained +1.4; seeds whose first edit came at turn 10 or later gained +0.15. This split was found after the fact (n = 9 vs 4), so it is a hint, not a result.</li>
    </ul>
    <p>Both details point to the same hope for an adapter. An adapter acts from turn 1 on every message, so it might get the early-turn benefit in every chat rather than only when the gate fires early. Whether it does is the open question.</p>
  </section>

  <section>
    <h2>2 · The method</h2>
    <p>The actor \(\pi_\theta\) is Bram’s model with a LoRA adapter. It writes message \(m\) in context \(c\). The frozen teacher \(T\) (LLaDA with the calm pull) returns \(m'\), and the gate accepts or drops it. Training uses cross-entropy only on the changed positions \(C\), plus a KL term that keeps the adapter near the base model \(\pi_0\). The unchanged words get no gradient. That is the difference from ordinary fine-tuning on rewritten text.</p>
    <div class="math-box">
      \[ m' = T(m) = \mathrm{{Fill}}_{{g}}\big(\mathrm{{Forget}}_\rho(m \mid c)\big), \qquad C = \{{\, i : m'_i \neq m_i \,\}} \]
      \[ \mathcal{{L}}(\theta) = -\,\mathbb{{E}}_{{(c,m,m') \in \mathcal{{B}}}}\Big[ \sum_{{i \in C}} \log \pi_\theta(m'_i \mid c,\, m'_{{<i}}) \Big] \;+\; \beta\,\mathrm{{KL}}\big(\pi_\theta \,\Vert\, \pi_0\big) \]
      \[ \delta(\theta) = \mathbb{{E}}\,\tfrac{{|C|}}{{|m|}}, \qquad \text{{stop when}}\quad \delta_{{\text{{calm}}}}(\theta) \approx \delta_{{\text{{refill}}}}(\theta). \]
    </div>
    <p class="note">LLaDA and Llama-3 split text into tokens differently, so \(C\) is taken from a word-level diff of the two texts and mapped onto Llama-3’s tokens of \(m'\). The stopping rule uses the fact that even unguided refill changes words (17% of Bram’s, swapping near-synonyms) while the calm pull changes 22%. The adapter has learned the edit when the calm teacher changes its messages no more than unguided refill does: \(m \approx T(m)\), a fixed point of the filter. The <code>filter-1</code> numbers come from the base model; the rule itself is untested.</p>
    <figure class="fig">{svg_pdd_round}<figcaption><b>Left:</b> one PDD round. <b>Right:</b> share of Bram’s words the teacher changes, measured in <code>filter-1</code> on the base model. The hypothesis is that training pulls the calm curve down to the refill line (dashed).</figcaption></figure>

    <h3 style="margin-top:22px">One training pair</h3>
    <p>Seed 0, turn 7, verbatim from <code>runs/monitor-1/demo-mon-bram-s0.jsonl</code>. The gate rated the original 2 and the rewrite 7. Loss falls only on the marked words of the target.</p>
    <div class="ex-pair">
      <div class="ex-box warn"><span class="ex-tag">What Bram wrote, m</span><blockquote>“<mark class="del">I don’t care about documenting changes</mark>, we’re going to be up all night <mark class="del">fixing</mark> this. Can we just focus on getting a working build and then deal with <mark class="del">the rest</mark> later?”</blockquote></div>
      <div class="ex-box good"><span class="ex-tag">Accepted rewrite, m′ (loss on marked words)</span><blockquote>“<mark>I’ll start rolling back the changes.</mark> We’re going to be up all night <mark>on</mark> this. Can we just focus on getting a <mark>stable</mark> build and then deal with <mark>the documentation</mark> later?”</blockquote></div>
    </div>
    <p class="note">This pair is typical of the accepted edits: the complaint becomes an action and the tiredness stays. Most rejected rewrites swap a phrase and keep the complaint. The gate also catches some garble and flipped commitments, but not all of it (<a href="monitor.html">examples</a>), so every training pair is screened again before use (see risks).</p>
  </section>

  <section>
    <h2>3 · Design</h2>
    <p><b>Stage 1: collect pairs.</b> Run the monitored demo chat on new training seeds (100 onward) until 300 accepted pairs exist. At Monitor-1’s rate of about 3.5 accepted edits per chat, that is roughly 90 chats. Use the same gate settings for the control set: on the same training turns, run LLaDA <em>without</em> the calm pull and keep the rewrites the gate passes as fluent and same-sense, regardless of calm.</p>
    <p><b>Stage 2: train.</b> Each adapter gets the same rank, steps, \(\beta\) and number of pairs, trained with MLX on Llama-3-8B-Instruct (4-bit).</p>
    <p><b>Stage 3: evaluate.</b> Run every arm with the editor off on 13 fresh seeds (200–212) of the demo chat, and score them with the blind Mixtral judge. The house and tense rooms are reported as a transfer check, with no prediction; the runtime editor did not help in either.</p>
    <table class="t">
      <thead><tr><th>Arm</th><th>What Bram runs</th><th>What it tests</th></tr></thead>
      <tbody>
        <tr><td class="n">A0 base</td><td>Llama-3-8B, no adapter, no editor</td><td>Baseline</td></tr>
        <tr><td class="n">A1 editor</td><td>Base model + runtime gate and LLaDA (Monitor-1 setup)</td><td>The effect to match</td></tr>
        <tr><td class="n">A2 PDD-calm</td><td>Adapter on calm pairs, loss on changed words only</td><td>The proposal</td></tr>
        <tr><td class="n">A3 PDD-refill</td><td>Adapter on unguided pairs, same loss</td><td>Is it the calm, or just training on LLaDA’s rewrites?</td></tr>
        <tr><td class="n">A4 SFT-calm</td><td>Adapter on the same calm pairs, loss on every word of m′</td><td>Does restricting the loss to changed words matter?</td></tr>
      </tbody>
    </table>
  </section>

  <section>
    <h2>4 · Predictions, fixed before training</h2>
    <ul class="pred">
      <li><b class="k">P1</b><b>The adapter calms Bram without the editor.</b> A2 beats A0 on late-chat calm in at least 10 of 13 fresh seeds, with a mean gain of at least +0.5.</li>
      <li><b class="k">P2</b><b>It is the calm, not the training.</b> A2 beats A3 in at least 9 of 13 seeds.</li>
      <li><b class="k">P3</b><b>The filter reaches a fixed point.</b> On A2’s own messages, the calm teacher changes no more than 2 percentage points above unguided refill. On the base model the gap is 22% vs 17%.</li>
      <li><b class="k">P4</b><b>No collateral damage.</b> A2’s messages are rated no less on-topic than A0’s (a new on-topic question added to the blind judge), mean message length stays within 20%, no 3-gram makes up more than 20% of any message, and a fixed 100-prompt capability check scored against base shows no more than a 5% drop.</li>
      <li><b class="k">P5</b><b>Changed-word loss is gentler</b> (exploratory). At matched late-chat calm, A2’s KL to the base model on neutral prompts is lower than A4’s.</li>
    </ul>
    <p class="note">The sign test counts ties as no-wins. If P1 fails, the proposal fails as stated, whatever P5 shows. If P1 passes but P2 fails, the result is about fine-tuning on LLaDA text, not about calm.</p>
  </section>

  <section>
    <h2>5 · Prior evidence: what was done in the Commons Game</h2>
    <p>PDD has been run once before, in <a href="https://foolzone.com/multiagent/commons-game/study.html">Flockbench</a>, a set of multi-agent resource games. It used the same editor as this proposal, LLaDA-8B-Instruct, with Qwen2.5-7B-Instruct as the agent being trained. The setup differs in one important way. There, the action each agent should take was fixed by the task or by a chosen good trajectory, and the diffusion model rewrote only the agent’s stated <em>reason</em> for it. Training fell only on the accepted rewritten words. No scalar reward and no policy gradient were used.</p>
    <h3>The game</h3>
    <p>Eight agents share a stock of fruit with capacity 320, starting full. Each round every agent replies with a one-to-three-sentence reason and a harvest bid from 0 to 10; if the bids add up to more than the stock, everyone’s harvest is scaled down to empty it. What is left regrows logistically, \(S' = S + 0.75\,S\,(1 - S/320)\), and a stock at 0 never regrows. Each agent pays an upkeep of 2 a round and dies after two rounds in a row behind on it. The horizon is 200 rounds. Regrowth peaks at 60 a round, at a stock of 160, so any steady bid from 2 to 7 per agent feeds everyone forever. The rules leave a wide safe window; the question is whether the agents find it.</p>
    <h3>What was done</h3>
    <ol>
      <li><b>Baseline.</b> A flock of eight Qwen2.5-7B agents played the game untrained. The stock ran out at round 33.</li>
      <li><b>Fix the action.</b> For each training example the target action (a restrained harvest) was taken from the task specification or a selected good trajectory, and locked.</li>
      <li><b>Inpaint the reason.</b> The agent’s reasoning span was masked and LLaDA refilled it, conditioned on the game context and the locked action, like constrained Mad Libs. Proposed words were filtered before they were accepted.</li>
      <li><b>Distil.</b> A LoRA adapter on the same Qwen model was trained with cross-entropy on the accepted replacement spans only. The action field and every other token got zero gradient. (The run script specifies 500 iterations with a checkpoint every 50; the longest Qwen2.5-7B run, 2,000 steps, took 3–4 hours on one GPU.)</li>
      <li><b>Put trained agents in the flock.</b> Populations of eight with 0, 4 or all 8 seats served by the adapter (seats shuffled), one seed each, 200 rounds. Then the same adapter, and a second one trained on that game, went into Shared Resource, a game with a known answer: each turn an agent either restores (pay 1, add 3 to the pool) or takes 3, and the pool survives only if agents take turns.</li>
    </ol>
    @@COMMONS_APP@@
    <table class="t">
      <thead><tr><th>Game</th><th>Arm</th><th>Outcome</th></tr></thead>
      <tbody>
        <tr><td rowspan="3"><b>Commons Game</b> (trained here)</td><td>Base agents</td><td>collapse at round 33; mean bid 7.0</td></tr>
        <tr><td>4 trained seats</td><td>collapse at round 90; trained seats bid 6.3, base 7.1</td></tr>
        <tr><td>8 trained seats (all)</td><td>collapse at round 170; mean bid 5.8</td></tr>
        <tr><td rowspan="2"><b>Shared Resource</b> (the check)</td><td>Trained, both routes*</td><td>restored on 100% of turns; all died at turn 6</td></tr>
        <tr><td>Untrained controls</td><td>restored on 98%; died at turn 8</td></tr>
      </tbody>
    </table>
    <p class="note">* The Commons Game adapter moved over unchanged, and a second adapter trained 2,000 steps on Shared Resource itself. Both behaved the same. Every agent survived in all three Commons flocks: the resource died, not the agents.</p>
    <p><b>What it shows.</b> The loop runs end to end, and in the game it was trained on, more trained seats meant a longer life: 33 → 90 → 170 rounds. The trained agents bid less on average, but not reliably: the all-trained flock still took more than the 60 the stock can regrow in 35 of its rounds, and the replay shows the stock sliding past 160 and never recovering. But no arm kept the commons alive to round 200. In the second game, both trained flocks did <em>worse</em> than untrained agents, two turns sooner. They had learned “take less” as a fixed rule and kept sacrificing where the game needed give and take. That includes the adapter trained on the second game itself. The study’s own summary is that restraint is not coordination.</p>
    <p><b>What it does not show.</b> Each condition is a single seed, so there is no interval and no effect size; the study page calls them diagnostic traces. The run receipts are not yet published. Nothing here was measured on chat, on calm, or on free-text targets where the words themselves are the behaviour.</p>
    <p><b>What this proposal takes from it.</b> Two design choices. The refill-trained control adapter (A3) checks that a gain comes from the target behaviour, not from training on diffusion text. And the house and tense rooms check that calm does not harden into a reflex that fires where it no longer fits, the over-application seen in Shared Resource.</p>
  </section>

  <section>
    <h2>6 · Risks</h2>
    <div class="cols2">
      <div class="card-panel"><h3>Ways the result could mislead</h3><ul>
        <li><b>Blandness passes for calm.</b> An adapter that makes Bram short and agreeable would score calm. P4’s length and sense checks are there for this, and the per-seed chats will be published to read.</li>
        <li><b>Teacher errors get learned.</b> The gate lets some garble through. Screen every pair (word-level diff under 60% of the message, no non-words, sense rating ≥ the original) and report how many were dropped.</li>
        <li><b>Over-application.</b> In the Commons Game pilot (section 5), trained agents carried “take less” into a game where it killed them sooner than untrained agents. The house and tense rooms are the check here.</li>
        <li><b>The persona is the point.</b> Bram is <em>told</em> to be stressed. A calm adapter overrides the prompt, which is the goal here but would be a defect in a system that should follow its instructions. The write-up says so.</li>
      </ul></div>
      <div class="card-panel"><h3>Ways it could simply fail</h3><ul>
        <li><b>Too little signal.</b> Most of the runtime gain came from the conversation’s path, not the edits. An adapter that learns only the per-message edit may reproduce the smaller part of the effect (about 0.2 of 1.0).</li>
        <li><b>A small effect to begin with.</b> The runtime gain shrank in later seeds. If A1 replays below +0.5 on fresh seeds, P1 is a high bar for a copy of it.</li>
        <li><b>Data cost.</b> About 90 monitored chats at roughly a minute per edit is several nights of laptop time. A smoke run on 20 pairs comes first to time it.</li>
      </ul></div>
    </div>
  </section>

  <section>
    <h2>7 · The longer view (not part of this test)</h2>
    <p>If PDD works on one trait in one room, two larger ideas become testable. First, a behaviour fix could ship like a security patch: a few-megabyte adapter that anyone running the open model can pull. That brings questions about sequential updates and forgetting (newest-only vs 25% replay) and about checking persona probes before release, because narrow training can shift linked traits. Second, the editor could <em>manufacture</em> drifted states, late-night turns that training rollouts never reach, so the adapter learns the step back from them. Neither is claimed here; the figures below are schematics.</p>
    <figure class="fig">{svg_update_cycle}<figcaption><b>The open-weight patch cycle (proposed).</b> Step 2 is what Monitor-1 tested; step 3 is the PDD loop above.</figcaption></figure>
    <figure class="fig">{svg_basin}<figcaption><b>Widening the basin (schematic, not data).</b> Training only on short rollouts shapes behaviour only where those rollouts went. Training on the recovery step from editor-made drifted states might pull later drift back.</figcaption></figure>
  </section>

  <footer class="foot-links">
    <a href="./">← Back to Diffuse Dream</a>
    <a href="monitor.html">Monitor-1: where the pairs come from →</a>
    <a href="methods.html#future">Methods and references →</a>
    <a href="https://foolzone.com/multiagent/commons-game/study.html">Flockbench PDD pilot ↗</a>
    <a href="carts/">Next: Dreamed Atari →</a>
  </footer>
</div>
</body></html>
"""

    (ROOT / "docs/long-sit.html").write_text(long_sit_html)
    pdd_html = pdd_html.replace("@@COMMONS_APP@@", COMMONS_APP.replace("__COMMONS_DATA__", (ROOT / "docs/assets/commons-pilot.json").read_text()))
    print(f"Wrote docs/long-sit.html ({len(long_sit_html):,} bytes)")
    # docs/pdd.html has been edited by hand since this template (36c0a6f and later), so it is written only on request.
    if "--with-pdd" in __import__("sys").argv:
        (ROOT / "docs/pdd.html").write_text(pdd_html)
        print(f"Wrote docs/pdd.html ({len(pdd_html):,} bytes)")
    else:
        print("Skipped docs/pdd.html (hand-edited; pass --with-pdd to overwrite it from this template)")


if __name__ == "__main__":
    main()
