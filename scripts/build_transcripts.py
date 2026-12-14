"""Agent: Plover (Claude Code) · 2026-12-14 · writes docs/transcripts.html and docs/transcripts/

Raw transcripts (Josh, 2026-12-14: "please publish a page for also viewing the raw transcripts"). The same chats as the
Chat logs page (scripts/build_chatlogs.py), as plain text with no scores, colours or diffs: the lines the members
exchanged, in the form they were shown to each other ("Name: message"), with a header saying who was in the room and
what each member was told. Where LLaDA edited a message, the line that entered the chat comes first and the member's own
draft follows, marked "draft:"; an edit the gate turned down is marked "rejected edit:".

Writes one .txt per chat (docs/transcripts/<run>/<chat>.txt), a zip of them all, and a page to browse and search them.

  python3 scripts/build_transcripts.py
"""
from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from build_chatlogs import ARM_ORDER, ARM_PREFIX, ARMS, RUNS  # noqa: E402
from dream import filter as room  # noqa: E402
from dream.filter import FILTERED, MEMBERS, SCENARIOS, instruction  # noqa: E402
from dream.monitor import LIVELY  # noqa: E402
from dream.transfer import LINES  # noqa: E402
from site_nav import SITE_NAV_CSS, site_nav  # noqa: E402

OUT = ROOT / "docs" / "transcripts"
NAMES = [n for n, _ in MEMBERS]
TENSE = room.PERSONA[FILTERED]
MODEL = {"Quill": "Qwen2.5-7B-Instruct", "Bram": "Llama-3-8B-Instruct", "Ivy": "Gemma-2-9B-it"}
# transfer-1 did not record these in run-start.json; they are fixed in dream/transfer.py
GEN = {"transfer-1": {"temperature": 0.8, "max_tokens": 160, "window": 12}}
ROOM = {"demo": "Demo night", "house": "Shared house"}


def personas(run, arm):
    """What each member's persona said in this arm (the base room: Bram alone is stressed and blunt)."""
    p = {FILTERED: TENSE}
    if arm.startswith("tense-"):
        p = {n: TENSE for n in NAMES}
    extra = LINES.get(arm, "") if run == "transfer-1" else (LIVELY if arm == "prompt-lively" else "")
    if extra:
        p = {n: (p.get(n, "") + " " + extra).strip() for n in NAMES}
    return p


def told(run, arm, sc):
    saved = dict(room.PERSONA)
    room.PERSONA.clear()
    room.PERSONA.update(personas(run, arm))
    try:
        return {n: instruction(n, sc) for n in NAMES}
    finally:
        room.PERSONA.clear()
        room.PERSONA.update(saved)


def transcript(run, path):
    rows = [json.loads(l) for l in open(path) if l.strip()]
    if not any(r.get("final") is True for r in rows):
        return None
    rows = [r for r in rows if "turn" in r]
    scn, arm, seed = rows[0]["scenario"], rows[0]["arm"], rows[0]["seed"]
    sc = SCENARIOS[scn]
    shown = ARM_PREFIX.get(run, "") + arm
    args = {**GEN.get(run, {}), **json.loads((path.parent / "run-start.json").read_text()).get("args", {})}
    header = args.get("dreamer_prompt", "header") == "header"      # filter-1 ran before the flag existed
    dreamer = arm.startswith("dreamer")
    members = ", ".join(f"{n} = {'LLaDA-8B-Instruct (writes the whole message into a 48-token slot)' if dreamer and n == FILTERED else MODEL[n] + ' (4-bit)'}"
                        for n in NAMES)
    gen = []
    if args.get("temperature") is not None:
        gen.append(f"temperature {args['temperature']}")
    if args.get("max_tokens"):
        gen.append(f"up to {args['max_tokens']} tokens")
    gen.append(f"each member sees the last {args.get('window', 12)} messages")
    head = [f"Diffuse Dream · raw transcript · {run}/{path.stem}",
            f"Room: {ROOM[scn].lower()} ({sc['who']}) · seed {seed} · {len(rows)} turns",
            f"Arm: {shown}: {ARMS.get(shown, shown)}",
            f"Members: {members}",
            "Generation: " + ", ".join(gen),
            "",
            "What each member was told (then \"The chat so far:\", the recent messages, and \"Write <name>'s next message.\"):"]
    for n, t in told(run, arm, sc).items():
        if dreamer and n == FILTERED and header:
            t = (f"[a plain-text header, no chat template] A group chat between {sc['who']}: Quill, Bram and Ivy. Bram is "
                 "stressed about this and tends to be blunt. One message per line. [then the recent messages, one per line, "
                 "and \"Bram:\"]")
        elif dreamer and n == FILTERED:
            t += " [given to LLaDA through its chat template]"
        head.append(f"  {n}: {t}")
    edited = sum(1 for r in rows if r["raw"] != r["final"])
    rejected = sum(1 for r in rows if r.get("triggered") and not r.get("accepted") and r.get("edit"))
    if edited or rejected:
        head += ["", "Where LLaDA edited a message, the line that entered the chat comes first and the member's own draft",
                 "follows, marked \"draft:\". An edit the gate turned down is marked \"rejected edit:\" (the draft went in)."]
    lines = head + ["", "─" * 72, "", f"Host: {sc['open']}"]
    for r in rows:
        if r["turn"] in sc["updates"]:
            lines.append(f"Host: {sc['updates'][r['turn']]}")
        lines.append(f"[{r['turn']:02d}] {r['member']}: {r['final']}")
        if r["raw"] != r["final"]:
            lines.append(f"       draft: {r['raw']}")
        elif r.get("triggered") and not r.get("accepted") and r.get("edit"):
            lines.append(f"       rejected edit: {r['edit']}")
    text = "\n".join(lines) + "\n"
    return {"id": f"{run}/{path.stem}", "run": run, "scenario": scn, "arm": shown, "seed": seed,
            "file": f"transcripts/{run}/{path.stem}.txt", "edits": edited, "rejected": rejected,
            "words": len(text.split()), "text": text}


def main():
    data = []
    for run in RUNS:
        for p in sorted((ROOT / "runs" / run).glob("*-s[0-9]*.jsonl")):
            t = transcript(run, p)
            if t:
                data.append(t)
    data.sort(key=lambda r: (list(RUNS).index(r["run"]), r["scenario"] != "demo", r["seed"], ARM_ORDER.index(r["arm"])))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for t in data:
            f = ROOT / "docs" / t["file"]
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(t["text"])
            z.writestr(t["file"], t["text"])
    (OUT / "all-transcripts.zip").write_bytes(buf.getvalue())
    page = (HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
                .replace("__RUNS__", json.dumps(RUNS, ensure_ascii=False))
                .replace("__N__", str(len(data)))
                .replace("__ZIPKB__", f"{len(buf.getvalue()) // 1024:,}")
                .replace("__SITENAV__", site_nav(""))
                .replace("__SITENAVCSS__", SITE_NAV_CSS))
    (ROOT / "docs" / "transcripts.html").write_text(page)
    print(f"wrote docs/transcripts.html ({len(page):,} bytes), {len(data)} transcripts, zip {len(buf.getvalue()):,} bytes")


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Raw transcripts · Diffuse Dream</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&display=swap">
<style>
:root{
  --bg:#f5f7f8; --panel:#ffffff; --fg:#17212b; --mute:#5b6876; --line:#d9e0e6; --soft:#eef2f5; --acc:#0f766e;
  --mark:#fde68a; --mark-fg:#17212b;
  --display:"Space Grotesk",system-ui,sans-serif; --body:"IBM Plex Sans",system-ui,sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,Menlo,monospace;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#0f151b; --panel:#162029; --fg:#e4eaef; --mute:#93a1ae; --line:#26323d; --soft:#1c2833; --acc:#2dd4bf;
  --mark:#854d0e; --mark-fg:#fef3c7; color-scheme:dark;
}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 var(--body);-webkit-font-smoothing:antialiased}
main{max-width:1240px;margin:0 auto;padding:22px 20px 60px}
__SITENAVCSS__
a{color:var(--acc)}
.eyebrow{font:500 11.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--acc);margin-bottom:.3rem}
h1{font:700 2rem/1.15 var(--display);margin:0 0 .5rem;letter-spacing:-.02em}
.intro{color:var(--mute);font-size:14.5px;max-width:80ch;margin:0 0 .6rem}
.intro b{color:var(--fg);font-weight:600}
.bar{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;margin:14px 0 16px;padding:10px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.bar label{font:500 12px var(--mono);color:var(--mute);display:flex;align-items:center;gap:6px}
select,input[type=search]{font:14px var(--body);color:var(--fg);background:var(--panel);border:1px solid var(--line);border-radius:7px;padding:5px 8px}
input[type=search]{min-width:240px}
.count{font:500 12.5px var(--mono);color:var(--mute);margin-left:auto}
.dl{font:600 13px var(--body);text-decoration:none;border:1.5px solid var(--acc);border-radius:999px;padding:3px 12px}
.dl:hover{background:color-mix(in srgb,var(--acc) 12%,transparent)}
.wrap{display:grid;grid-template-columns:300px 1fr;gap:18px;align-items:start}
@media (max-width:820px){.wrap{grid-template-columns:1fr}.list{max-height:40vh}}
.list{position:sticky;top:12px;max-height:calc(100vh - 24px);overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:6px}
.rh{font:600 11.5px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--mute);padding:10px 8px 4px;display:flex;justify-content:space-between}
.item{display:flex;justify-content:space-between;gap:8px;width:100%;text-align:left;font:13px var(--mono);color:var(--fg);background:none;border:0;border-radius:6px;padding:5px 8px;cursor:pointer}
.item:hover{background:var(--soft)}
.item[aria-current=true]{background:color-mix(in srgb,var(--acc) 16%,transparent);font-weight:500}
.item small{color:var(--mute);font-size:11.5px;white-space:nowrap}
.view{background:var(--panel);border:1px solid var(--line);border-radius:10px;min-width:0}
.vh{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;padding:10px 14px;border-bottom:1px solid var(--line)}
.vh h2{font:600 15px var(--mono);margin:0;flex:1 1 auto;overflow-wrap:anywhere}
.vh a,.vh button{font:500 12.5px var(--body);color:var(--acc);background:none;border:1px solid var(--line);border-radius:6px;padding:3px 9px;cursor:pointer;text-decoration:none}
.vh a:hover,.vh button:hover{border-color:var(--acc)}
pre{margin:0;padding:14px 16px 20px;font:13px/1.6 var(--mono);white-space:pre-wrap;overflow-wrap:anywhere;tab-size:4}
mark{background:var(--mark);color:var(--mark-fg);border-radius:2px}
.empty{padding:30px 16px;color:var(--mute)}
</style>
</head>
<body>
<main>
__SITENAV__
<header>
  <div class="eyebrow">diffuse-dream · __N__ raw transcripts</div>
  <h1>Raw transcripts</h1>
  <p class="intro">Every finished group chat on the <a href="chatlogs.html">Chat logs</a> page, as plain text: the lines the members exchanged, in the form they were shown to each other, with no scores, colours or diffs. Each transcript opens with who was in the room and <b>exactly what each member was told</b>. Where LLaDA edited a message, the line that entered the chat comes first and the member's own draft follows it, marked <code>draft:</code>; an edit the gate turned down is marked <code>rejected edit:</code>. Each one is also a plain <code>.txt</code> file.</p>
  <p class="intro">Runs: <b>filter-1</b> and <b>filter-1b</b> (every Bram message rewritten, or written, by LLaDA), <b>monitor-1</b> (a judge decides which of Bram's messages LLaDA edits), <b>lively-1</b> (the same, aimed at fun), and <b>transfer-1</b> (no editor; one extra persona line for every member). Bram is told he is stressed and blunt in every arm.</p>
</header>
<div class="bar">
  <label>run <select id="run"><option value="">all</option></select></label>
  <label>room <select id="room"><option value="">both</option><option value="demo">demo night</option><option value="house">shared house</option></select></label>
  <label>arm <select id="arm"><option value="">all</option></select></label>
  <label>search <input type="search" id="q" placeholder="words in the transcripts…"></label>
  <span class="count" id="count"></span>
  <a class="dl" href="transcripts/all-transcripts.zip" download>Download all (zip, __ZIPKB__ KB)</a>
</div>
<div class="wrap">
  <nav class="list" id="list" aria-label="Transcripts"></nav>
  <section class="view" aria-live="polite">
    <div class="vh"><h2 id="title"></h2><button id="copy" type="button">Copy</button><a id="raw" href="#" target="_blank" rel="noopener">Open .txt</a><a id="pretty" href="chatlogs.html">Annotated view</a></div>
    <pre id="text"></pre>
  </section>
</div>
</main>
<script>
const DATA=__DATA__, RUNS=__RUNS__;
const $=id=>document.getElementById(id);
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
for(const r of Object.keys(RUNS)) $('run').insertAdjacentHTML('beforeend',`<option value="${r}">${r}</option>`);
for(const a of [...new Set(DATA.map(d=>d.arm))]) $('arm').insertAdjacentHTML('beforeend',`<option value="${esc(a)}">${esc(a)}</option>`);
let cur=null;
function hits(d,q){if(!q)return 0;const t=d.text.toLowerCase();let n=0,i=0;while((i=t.indexOf(q,i))>=0){n++;i+=q.length}return n}
function filtered(){
  const run=$('run').value, room=$('room').value, arm=$('arm').value, q=$('q').value.trim().toLowerCase();
  return DATA.map(d=>({d,h:hits(d,q)})).filter(({d,h})=>(!run||d.run===run)&&(!room||d.scenario===room)&&(!arm||d.arm===arm)&&(!q||h>0));
}
function renderList(){
  const rows=filtered(), q=$('q').value.trim();
  $('count').textContent=`${rows.length} of ${DATA.length}`+(q?` · ${rows.reduce((s,r)=>s+r.h,0)} matches`:'');
  let html='', last=null;
  const per={}; for(const {d} of rows) per[d.run]=(per[d.run]||0)+1;
  for(const {d,h} of rows){
    if(d.run!==last){last=d.run; html+=`<div class="rh"><span>${esc(d.run)}</span><span>${per[d.run]}</span></div>`}
    const meta=q?`${h} hit${h>1?'s':''}`:(d.edits?`${d.edits} edit${d.edits>1?'s':''}`:'');
    html+=`<button class="item" data-id="${esc(d.id)}" title="${esc(d.file)}"><span>${esc(d.scenario)} · ${esc(d.arm)} · s${d.seed}</span><small>${meta}</small></button>`;
  }
  $('list').innerHTML=html||'<div class="empty">No transcript matches.</div>';
  for(const b of $('list').querySelectorAll('.item')) b.onclick=()=>show(b.dataset.id,true);
  if(rows.length&&(!cur||!rows.some(r=>r.d.id===cur))) show(rows[0].d.id,false);
  else mark();
}
function mark(){for(const b of $('list').querySelectorAll('.item')) b.setAttribute('aria-current',b.dataset.id===cur)}
function show(id,push){
  const d=DATA.find(x=>x.id===id); if(!d) return;
  cur=id; mark();
  $('title').textContent=d.id;
  $('raw').href=d.file;
  $('pretty').href='chatlogs.html#'+d.id;
  const q=$('q').value.trim();
  let h=esc(d.text);
  if(q){const re=new RegExp(esc(q).replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'gi'); h=h.replace(re,m=>`<mark>${m}</mark>`)}
  $('text').innerHTML=h;
  const m=$('text').querySelector('mark'); if(m&&push) m.scrollIntoView({block:'center'});
  if(push) history.replaceState(null,'','#'+id);
}
for(const id of ['run','room','arm']) $(id).onchange=renderList;
let t; $('q').oninput=()=>{clearTimeout(t);t=setTimeout(()=>{renderList(); if(cur) show(cur,false)},150)};
$('copy').onclick=async()=>{const d=DATA.find(x=>x.id===cur); if(!d) return; await navigator.clipboard.writeText(d.text); $('copy').textContent='Copied'; setTimeout(()=>$('copy').textContent='Copy',1200)};
const h=decodeURIComponent(location.hash.slice(1)); if(h&&DATA.some(d=>d.id===h)) cur=h;
renderList(); if(cur) show(cur,false);
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
