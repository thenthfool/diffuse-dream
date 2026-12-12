"""Agent: Plover (Claude Code) · 2026-12-12 · writes docs/lab/pdd-rewrites.html (a viewer linked from docs/explorer.html)."""
import json
import sys as _sys
_sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from site_nav import SITE_NAV_CSS, site_nav
import glob, re, os, ast
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
R = str(ROOT / "runs")
OUT = str(ROOT / "docs" / "lab" / "pdd-rewrites.html")

def d(x):
    if isinstance(x, dict): return x
    try: return ast.literal_eval(x)
    except Exception: return {}

sc = {}
for f in glob.glob(f"{R}/monitor-1*/scores.jsonl"):
    for l in open(f):
        r = json.loads(l)
        if "scenario" in r: sc[(r["scenario"], r["arm"], str(r["seed"]), str(r["turn"]))] = r

SRC = {"mon-bram": "gate (all turns)", "mon-early": "gate (turns 0-14)", "mon-late": "gate (turns 15+)",
       "mon-random": "random, no gate", "tense-mon": "gate (tense room)"}
items, seen = [], set()
for f in sorted(glob.glob(f"{R}/monitor-1*/*.jsonl")):
    if "scores" in f: continue
    rows = [json.loads(l) for l in open(f)]
    rows = [r for r in rows if "scenario" in r]
    for i, r in enumerate(rows):
        if str(r.get("triggered")) != "True": continue
        k = (r["scenario"], r["arm"], str(r["seed"]), str(r["turn"]))
        if k in seen: continue
        seen.add(k)
        acc = str(r.get("accepted")) == "True"
        e = (r.get("edit") or "").rstrip()
        s = sc.get(k, {})
        blind = None
        if acc and "raw" in s:
            blind = [s["raw"]["calm"], s["final"]["calm"]]
        ctx = [[c["member"], c["final"]] for c in rows[max(0, i - 3):i]]
        items.append({"scn": r["scenario"], "arm": r["arm"], "src": SRC.get(r["arm"], r["arm"]), "seed": int(r["seed"]),
                      "turn": int(r["turn"]), "who": r["member"], "raw": r["raw"], "edit": e, "acc": acc,
                      "chg": float(r.get("edit_changed") or 0), "g0": d(r.get("gate_raw")), "g1": d(r.get("gate_edit")),
                      "blind": blind, "odd": bool(e) and (not re.search(r"[.!?\"')*”]$", e) or e.endswith("(")),
                      "rawodd": not re.search(r"[.!?\"')*”]$", r["raw"].rstrip()), "ctx": ctx})

items.sort(key=lambda x: (x["scn"], list(SRC).index(x["arm"]) if x["arm"] in SRC else 9, x["seed"], x["turn"]))
HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PDD rewrites</title>
<style>
:root{--bg:#fbfaf7;--ink:#1f2328;--mute:#5d646d;--line:#d9d6cf;--card:#fff;--add:#d8eccf;--del:#f6d5cf;--warn:#8a5a00;--good:#2c6e2f;--bad:#a8321e}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--ink:#e6e3dc;--mute:#9aa1aa;--line:#34383e;--card:#1e2126;--add:#24432a;--del:#4d2621;--warn:#e0b354;--good:#7fc983;--bad:#ef8b78}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1100px;margin:auto;padding:24px 20px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 8px}
p.l{color:var(--mute);max-width:78ch;margin:4px 0 12px}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0}@media(max-width:800px){.tiles{grid-template-columns:repeat(2,1fr)}}
.tile{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}.tile b{display:block;font-size:26px;font-weight:600}.tile span{font-size:13px;color:var(--mute)}
.bar{height:6px;background:var(--line);border-radius:3px;margin-top:6px;overflow:hidden}.bar i{display:block;height:100%;background:var(--ink)}
table{border-collapse:collapse;font-size:13px;width:100%;background:var(--card);border:1px solid var(--line);border-radius:8px}
td,th{padding:6px 10px;border-bottom:1px solid var(--line);text-align:right}th{font-weight:600;color:var(--mute)}td:first-child,th:first-child{text-align:left}
.ctl{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:12px 0;padding:10px 12px;background:var(--card);border:1px solid var(--line);border-radius:8px;position:sticky;top:0;z-index:2}
.ctl label{font-size:13px;color:var(--mute)}select,input[type=search]{font:inherit;font-size:13px;padding:3px 6px;background:var(--bg);color:var(--ink);border:1px solid var(--line);border-radius:6px}
.n{font-size:13px;color:var(--mute);margin-left:auto}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin:10px 0}
.meta{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12.5px;color:var(--mute);margin-bottom:6px}
.pill{font-size:11.5px;padding:1px 7px;border-radius:9px;border:1px solid var(--line)}
.pill.ok{color:var(--good);border-color:currentColor}.pill.no{color:var(--mute)}.pill.warn{color:var(--warn);border-color:currentColor}
.up{color:var(--good)}.down{color:var(--bad)}
.diff{font-size:14.5px;line-height:1.6}
del{background:var(--del);text-decoration:line-through;text-decoration-color:var(--mute);border-radius:2px}
ins{background:var(--add);text-decoration:none;border-radius:2px}
details{margin-top:6px;font-size:13px;color:var(--mute)}details p{margin:4px 0}
.two{display:grid;grid-template-columns:1fr 1fr;gap:12px;font-size:13.5px;margin-top:6px}.two div{min-width:0}.two h4{margin:0 0 2px;font-size:11.5px;color:var(--mute);font-weight:600;text-transform:uppercase;letter-spacing:.04em}
__SITENAVCSS__</style></head><body><main>__SITENAV__
<h1>PDD rewrites: where the training data stands</h1>
<p class="l">Every message LLaDA rewrote in the Monitor-1 rooms. Bram is the watched agent. When the gate model (Qwen3.5-9B) scored a draft below the calm threshold, LLaDA rewrote it, and the gate kept the rewrite only if it rated calmer and no less coherent or on topic. PDD trains only on the changed tokens, so a usable example needs three things: the gate's yes, a calmer score from the blind judge (Mixtral, which never saw the gate), and a complete message.</p>
<div class="tiles" id="tiles"></div>
<table id="src"></table>
<p class="l" id="srcnote"></p>

<h2>Read them</h2>
<div class="ctl">
<label>Show</label><select id="fs"><option value="acc">kept edits</option><option value="rej">rejected edits</option><option value="all">all edits</option></select>
<label>Source</label><select id="fa"><option value="">any</option></select>
<label>Blind judge</label><select id="fb"><option value="">any</option><option value="up">calmer</option><option value="same">same</option><option value="down">less calm</option></select>
<label><input type="checkbox" id="fo"> ends mid-sentence only</label>
<label><input type="checkbox" id="fu"> usable only</label>
<input type="search" id="fq" placeholder="search text">
<span class="n" id="n"></span>
</div>
<div id="list"></div>
</main>
<script>
const D=__DATA__;
const esc=s=>s.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
function diff(a0,b0){const a=a0.split(/(\s+)/),b=b0.split(/(\s+)/),n=a.length,m=b.length,L=Array.from({length:n+1},()=>new Int16Array(m+1));
 for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)L[i][j]=a[i]===b[j]?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
 let i=0,j=0,o="",dl="",ad="";const flush=()=>{if(dl)o+="<del>"+esc(dl)+"</del>";if(ad)o+="<ins>"+esc(ad)+"</ins>";dl=ad=""};
 while(i<n||j<m){if(i<n&&j<m&&a[i]===b[j]){if(/^\s+$/.test(a[i])&&(dl||ad)){dl+=a[i];ad+=a[i]}else{flush();o+=esc(a[i])}i++;j++}
  else if(j<m&&(i>=n||L[i][j+1]>=L[i+1][j])){ad+=b[j++]}else{dl+=a[i++]}}flush();return o.replace(/(<del>|<ins>)(\s+)/g,"$2$1")}
const verdict=x=>!x.blind?null:x.blind[1]>x.blind[0]?"up":x.blind[1]<x.blind[0]?"down":"same";
const gated=x=>x.arm!=="mon-random";
const usable=x=>x.acc&&gated(x)&&x.who==="Bram"&&verdict(x)==="up"&&!x.odd;
// summary
const kept=D.filter(x=>x.acc),keptG=kept.filter(x=>gated(x)&&x.who==="Bram"),use=D.filter(usable);
const tile=(v,l,frac)=>`<div class="tile"><b>${v}</b><span>${l}</span>${frac!=null?`<div class="bar"><i style="width:${Math.min(100,frac*100)}%"></i></div>`:""}</div>`;
document.getElementById("tiles").innerHTML=tile(D.length,"messages LLaDA rewrote")+tile(kept.length,"rewrites that went into the chat")+tile(keptG.length,"of Bram's, kept by the gate · target 300",keptG.length/300)+tile(use.length,"also calmer to the blind judge and complete · target 300",use.length/300);
const srcs=[...new Set(D.map(x=>x.src))];
let t="<tr><th>Source</th><th>rewritten</th><th>kept</th><th>blind: calmer</th><th>same</th><th>less calm</th><th>ends mid-sentence</th><th>median words changed</th></tr>";
for(const s of srcs){const A=D.filter(x=>x.src===s),K=A.filter(x=>x.acc),v=k=>K.filter(x=>verdict(x)===k).length,ch=K.map(x=>x.chg).sort((a,b)=>a-b);
 t+=`<tr><td>${s}</td><td>${A.length}</td><td>${K.length}</td><td>${v("up")}</td><td>${v("same")}</td><td>${v("down")}</td><td>${K.filter(x=>x.odd).length}</td><td>${ch.length?Math.round(100*ch[ch.length>>1])+"%":"–"}</td></tr>`}
document.getElementById("src").innerHTML=t;
const oddRaw=kept.filter(x=>x.odd&&x.rawodd).length,oddK=kept.filter(x=>x.odd).length;
document.getElementById("srcnote").textContent="The random arm's rewrites went in whatever the gate said, so they are the unguided control set, not training data. "+(oddRaw?`Of the ${oddK} kept rewrites that end mid-sentence, ${oddRaw} were cut off in the draft too. `:`All ${oddK} kept rewrites that end mid-sentence come from complete drafts: LLaDA cut them off (its fill has a fixed length) or left a stray bracket or code fence. `)+"Not every kept rewrite is Bram's: the tense room watched all three agents.";
const fa=document.getElementById("fa");srcs.forEach(s=>fa.innerHTML+=`<option>${s}</option>`);
const gs=g=>g&&g.calm!=null?`${g.calm}`:"?";
function card(x){const v=verdict(x);
 return `<div class="card"><div class="meta"><span>${x.scn} · seed ${x.seed} · turn ${x.turn} · ${x.who}</span><span>${x.src}</span>
 <span class="pill ${x.acc?"ok":"no"}">${x.acc?"kept":"rejected"}</span>
 <span>gate calm ${gs(x.g0)} → ${gs(x.g1)}</span>
 ${x.blind?`<span class="${v==="up"?"up":v==="down"?"down":""}">blind calm ${x.blind[0]} → ${x.blind[1]}</span>`:""}
 <span>${Math.round(100*x.chg)}% of words changed</span>
 ${x.odd?`<span class="pill warn">ends mid-sentence${x.rawodd?" (draft too)":""}</span>`:""}
 ${usable(x)?`<span class="pill ok">usable</span>`:""}</div>
 <div class="diff">${x.edit?diff(x.raw,x.edit):"<i>(empty edit)</i>"}</div>
 <details><summary>draft and rewrite side by side, with the last ${x.ctx.length} messages before it</summary>
 ${x.ctx.map(c=>`<p><b>${c[0]}:</b> ${esc(c[1])}</p>`).join("")}
 <div class="two"><div><h4>Bram's draft</h4>${esc(x.raw)}</div><div><h4>LLaDA's rewrite</h4>${esc(x.edit||"")}</div></div></details></div>`}
function draw(){const s=fs.value,a=fa.value,b=fb.value,o=fo.checked,u=fu.checked,q=fq.value.toLowerCase();
 const L=D.filter(x=>(s==="all"||(s==="acc")===x.acc)&&(!a||x.src===a)&&(!b||verdict(x)===b)&&(!o||x.odd)&&(!u||usable(x))&&(!q||(x.raw+" "+x.edit).toLowerCase().includes(q)));
 document.getElementById("n").textContent=`${L.length} shown`;document.getElementById("list").innerHTML=L.map(card).join("")}
for(const id of ["fs","fa","fb","fo","fu","fq"])document.getElementById(id).addEventListener("input",draw);
draw();
</script></body></html>"""
open(OUT, "w").write(HTML.replace("__DATA__", json.dumps(items, ensure_ascii=False)).replace("__SITENAV__", site_nav("", "../")).replace("__SITENAVCSS__", SITE_NAV_CSS))
print(OUT, os.path.getsize(OUT), len(items), sum(x["acc"] for x in items))
