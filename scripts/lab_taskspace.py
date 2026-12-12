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
data = {"items": items, "fc": fc, "keys": KEYS, "battery": [list(b) for b in BATTERY], "mid": E["mid"]}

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
</style></head><body><main>__SITENAV__
<h1>A midpoint in task space</h1>
<p class="l">Token-level paths between "Humpty Dumpty" and "Jack and Jill" end in word salad. Here each poem is described instead by twelve graded story readouts (is the hero an egg, a wall or a hill, an errand, a king, a second faller, how grim), the midpoint is taken in that space, and Gemma-2-9B writes poems from a plain-language description of the target without ever seeing the two rhymes. Qwen3.5-9B picks the closest coherent ones; Mixtral-8x7B, which never saw the targets, reads them out and judges which candidate sits more naturally halfway. <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/taskspace.py">dream/taskspace.py</a></p>
<div class="res" id="res"></div>
<h2>The path</h2>
<p class="l">One written poem per step from Humpty Dumpty to Jack and Jill (two at the midpoint). Each strip is the held-out judge's twelve readouts: a cell is <span style="color:var(--a)">blue</span> where the poem sits on Humpty's side of that feature, <span style="color:var(--b)">orange</span> on Jill's, grey in between, pale where the two rhymes agree. Read left to right, the path is a crossfade of story features, and every step is a whole story.</p>
<div class="key"><span><i class="sa"></i>Humpty's side</span><span><i class="sb"></i>Jack and Jill's side</span><span><i class="sm"></i>in between</span><span><i class="ss"></i>shared by both rhymes</span></div>
<div class="path" id="path"></div>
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
document.getElementById("bat").innerHTML="<tr><th>readout</th><th>question</th><th>0</th><th>9</th><th>halfway</th></tr>"+D.battery.map(b=>`<tr>${b.map(c=>`<td>${esc(c)}</td>`).join("")}</tr>`).join("");
</script></body></html>"""

OUT.write_text(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__SITENAV__", site_nav("", "../"))
               .replace("</style>", SITE_NAV_CSS + "</style>", 1))
print(OUT, OUT.stat().st_size, len(items), "items")
