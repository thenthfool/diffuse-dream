"""Agent: Plover (Claude Code) · 2026-11-29
Build docs/typical.html: typical dreams x starting texts (runs/dt-*), and toward/away (runs/ta-*).
  python3 scripts/build_typical.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    d = ROOT / "runs" / name
    f = d / "envelopes.jsonl"
    if not f.exists():
        return None
    args = json.loads((d / "run-start.json").read_text())["args"]
    out = {}
    for line in f.read_text().splitlines():
        e = json.loads(line)
        out[e["arm"]] = {"seed": args["seed_text"], "guide": args.get("guide_text"),
                         "frames": [fr["text"].replace("�", "◌") for fr in e["dream"]["frames"]]}
    return out


DREAMS = ["falling", "chased", "flying", "teeth", "exam", "rooms"]
SEEDS = ["memo", "recipe", "code", "child", "news", "empty"]
grid = {"dreams": DREAMS, "seeds": SEEDS, "cells": {}}
for s in SEEDS:
    r = load(f"dt-none-{s}")
    if r:
        grid["cells"][f"none|{s}"] = r["none"]
    for d in DREAMS:
        r = load(f"dt-{d}-{s}")
        if r:
            grid["cells"][f"{d}|{s}"] = r["guide"]

TA_D, TA_S = ["falling", "chased", "teeth", "rooms"], ["self", "child", "empty"]
ta = {"dreams": TA_D, "seeds": TA_S, "cells": {}}
for d in TA_D:
    for s in TA_S:
        r = load(f"ta-{d}-{s}")
        if r:
            for arm, v in r.items():
                ta["cells"][f"{d}|{s}|{arm}"] = v

G4 = {"dreams": TA_D, "cells": {}}
for d in TA_D:
    for s_ in ("child", "self"):
        f = ROOT / "runs" / f"g4-{d}-{s_}" / "envelopes.jsonl"
        if not f.exists():
            continue
        args = json.loads((f.parent / "run-start.json").read_text())["args"]
        for line in f.read_text().splitlines():
            e = json.loads(line)
            G4["cells"][f"{d}|{s_}|{e['arm']}|{e['seed']}"] = {"seed": args["seed_text"], "guide": args["guide_text"],
                "frames": [fr["text"].replace("\ufffd", "◌") for fr in e["dream"]["frames"]]}

GUIDES = {}
for d in DREAMS:
    for s in SEEDS:
        c = grid["cells"].get(f"{d}|{s}")
        if c:
            GUIDES[d] = c["guide"]; break
SEEDTXT = {s: (grid["cells"].get(f"none|{s}") or {}).get("seed", "") for s in SEEDS}

html = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Diffuse Dream: typical dreams</title>
<style>
:root{--bg:#faf8f4;--fg:#1d1b18;--mute:#6d675e;--card:#fff;--line:#e4dfd6;--acc:#2b5d8a;--sel:#fbe3a6}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--fg:#e9e6e0;--mute:#9a958c;--card:#1f2226;--line:#33373c;--acc:#8cb8e0;--sel:#5a4a1c}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 Georgia,serif}
main{max-width:1200px;margin:0 auto;padding:2.5rem 1.25rem 4rem}
h1{font-size:2rem;margin:.2rem 0}h2{font-size:1.3rem;margin:2.5rem 0 .3rem}
.sub{color:var(--mute);font:14px/1.5 system-ui,sans-serif}
.how{font:15px/1.6 system-ui,sans-serif;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:1rem 1.25rem;margin:1rem 0}
.scroll{overflow-x:auto}
table{border-collapse:collapse;font:13px/1.45 system-ui,sans-serif;min-width:900px}
th,td{border:1px solid var(--line);padding:.5rem;vertical-align:top;text-align:left}
th{background:var(--card);font-weight:600}
td{background:var(--card);cursor:pointer;max-width:180px}
td:hover{outline:2px solid var(--acc);outline-offset:-2px}
td.sel{background:var(--sel)}
td .t{display:-webkit-box;-webkit-line-clamp:6;-webkit-box-orient:vertical;overflow:hidden;white-space:pre-wrap;font:13px/1.45 Georgia,serif}
th.row{white-space:nowrap}
.view{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:1rem 1.25rem;margin-top:1rem}
.view h3{font:600 13px system-ui;text-transform:uppercase;letter-spacing:.04em;color:var(--acc);margin:0 0 .4rem}
.view .meta{font:13px/1.5 system-ui;color:var(--mute)}
.rounds{display:grid;gap:.4rem;margin-top:.6rem}
.rounds div{white-space:pre-wrap;border-left:3px solid var(--line);padding-left:.6rem}
.rounds b{font:600 12px system-ui;color:var(--mute)}
a{color:var(--acc)}
</style></head><body><main>
<p class="sub"><a href="./">← Diffuse Dream</a> · <a href="dreams.html">Latent dreams</a></p>
<h1>Typical dreams, from anywhere</h1>
<p class="sub">LLaDA-8B-Base dreaming toward six common dream themes, starting from six kinds of text. Preliminary: one seed per cell, every run shown. 64 tokens, 8 rounds.</p>
<div class="how"><b>Where the guide comes from.</b> Each dream theme is one sentence written by hand (below each column head; themes follow the Typical Dreams Questionnaire used in dream research).
The model encodes it at layer 24; the push is the direction from the starting text's encoding to the dream's. The <b>no edit</b> column is the same loop with no push.
Click any cell to read it round by round.</div>
<div id="reading" class="how"></div>
<div class="scroll"><table id="grid"></table></div>
<div class="view" id="view1"></div>
<h2>Toward and away</h2>
<p class="sub">DeepDream-style: <b>match</b> is DeepDream's own guide objective (each position pulled toward its best-matching part of the dream); <b>unmatch</b> is its reverse; <b>away</b> reverses the direction push. Starting texts: the dream's own sentence (“I dreamed I was …”), the rabbit story, and an empty canvas.</p>
<div id="ta-wrap"></div>
<div class="view" id="view2"></div>
<h2>More seeds (grid 4)</h2>
<p class="sub">Seeds 1–4 for the two most interesting cells, each against a no-edit run with the same seed. Scored in advance by theme-word counts; outcomes in <a href="https://github.com/thenthfool/diffuse-dream/blob/main/PREDICTIONS.md">PREDICTIONS.md</a>.</p>
<div id="g4-wrap"></div>
<div class="view" id="view3"></div>
</main><script>
const G4=__G4__, G=__GRID__, TA=__TA__, GUIDES=__GUIDES__, SEEDS=__SEEDTXT__, READING=__READING__;
const esc=s=>(s||'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
document.getElementById('reading').innerHTML=READING;
function show(view,title,c){const v=document.getElementById(view);
  v.innerHTML=`<h3>${esc(title)}</h3><div class="meta">start: “${esc(c.seed)||'(empty canvas)'}”${c.guide?`<br>dream: “${esc(c.guide)}”`:''}</div>`+
  `<div class="rounds">${c.frames.map((t,i)=>`<div><b>round ${i+1}</b><br>${esc(t)}</div>`).join('')}</div>`;}
function table(el,rows,cols,key,label,view,colHead){
  const t=document.createElement('table');
  t.innerHTML='<tr><th></th>'+cols.map(c=>`<th>${colHead(c)}</th>`).join('')+'</tr>';
  for(const r of rows){const tr=document.createElement('tr');tr.innerHTML=`<th class="row">${esc(label(r))}</th>`;
    for(const c of cols){const td=document.createElement('td');const cell=key(r,c);
      if(cell){td.innerHTML=`<div class="t">${esc(cell.frames[cell.frames.length-1])}</div>`;
        td.onclick=()=>{el.querySelectorAll('td.sel').forEach(x=>x.classList.remove('sel'));td.classList.add('sel');show(view,`${label(r)} × ${c}`,cell)}}
      else td.innerHTML='<span class="sub">not run</span>';
      tr.appendChild(td);}
    t.appendChild(tr);}
  el.replaceChildren(...t.childNodes.length?[t]:[]); return t;}
const g=document.getElementById('grid');
const cols1=['none',...G.dreams];
const t1=table(g.parentElement,G.seeds,cols1,(s,d)=>G.cells[d+'|'+s],s=>s,'view1',
  d=>d==='none'?'no edit':`${d}<div class="sub" style="font-weight:400">${esc(GUIDES[d]||'')}</div>`);
const wrap=document.getElementById('ta-wrap');
for(const d of TA.dreams){const h=document.createElement('h3');h.textContent=d;h.style.font='600 15px system-ui';wrap.appendChild(h);
  const box=document.createElement('div');box.className='scroll';wrap.appendChild(box);
  table(box,TA.seeds,['match','unmatch','away'],(s,o)=>TA.cells[d+'|'+s+'|'+o],s=>s==='self'?'the dream itself':s,'view2',o=>o);}
const g4=document.getElementById('g4-wrap');
for(const [s,obj,lab] of [['child','match','match, from the rabbit story'],['self','away','away, from the dream\'s own sentence']]){
  const h=document.createElement('h3');h.textContent=lab;h.style.font='600 15px system-ui';g4.appendChild(h);
  const box=document.createElement('div');box.className='scroll';g4.appendChild(box);
  const cols=[1,2,3,4].flatMap(k=>[obj+' s'+k,'no edit s'+k]);
  table(box,G4.dreams,cols,(d,c)=>{const [a,k]=c.startsWith('no edit')?['none',c.slice(-1)]:[obj,c.slice(-1)];return G4.cells[d+'|'+s+'|'+a+'|'+k]},d=>d,'view3',c=>c);}
</script></body></html>"""

READING = __import__("os").environ.get("READING", "")
rd = (ROOT / "scripts" / "typical_reading.html")
READING = rd.read_text() if rd.exists() else ""
for k, v in {"__G4__": G4, "__GRID__": grid, "__TA__": ta, "__GUIDES__": GUIDES, "__SEEDTXT__": SEEDTXT, "__READING__": READING}.items():
    html = html.replace(k, json.dumps(v, ensure_ascii=False).replace("</", "<\\/"))
(ROOT / "docs" / "typical.html").write_text(html)
print(f"wrote docs/typical.html: {len(grid['cells'])} grid cells, {len(ta['cells'])} toward/away cells")
