"""Agent: Plover (Claude Code) · 2026-11-29
Build docs/dreams.html from runs/demo-*/envelopes.jsonl (latent.py demo set).
  python3 scripts/build_demos.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTES = {
 "demo-meeting-forest": "The clearest one. By the last rounds the agenda is gone: an ancient wood, the hum of the earth, crows and kings. The control stays in conference room A/B the whole time.",
 "demo-kitchen-ocean": "Turns to night and the sea (shadow, waves, silent depths), but by round 10 it is looping on the same clauses. Even the control drifts a little (night, radio song).",
 "demo-kitchen-ocean-zoom": "Zoom mode fails here: once the old text scrolls out, the dream locks into one repeated line (prince of the dark). Shown as a failure.",
 "demo-receipt-space": "Gets strange (you're leading a new life, your purpose has been made) but never reaches space. Partial.",
 "demo-house-amplify": "DeepDream's 'more of whatever you see' objective collapses into glitch tokens (Dispatch Dispatch, invisible characters), roughly what over-dreamed images do. The random-direction control and the no-edit control both stay a normal ghost story.",
}
LABEL = {"guide": "dream (latent pushed toward the guide)", "amplify": "dream (amplify: more of what layer 24 sees)",
         "random": "control: random direction, same budget", "none": "control: same loop, no latent edit"}
demos = []
ORDER = ["demo-meeting-forest", "demo-kitchen-ocean", "demo-receipt-space", "demo-house-amplify", "demo-kitchen-ocean-zoom"]
for d in sorted((ROOT / "runs").glob("demo-*"), key=lambda p: ORDER.index(p.name) if p.name in ORDER else 99):
    f = d / "envelopes.jsonl"
    if not f.exists():
        continue
    args = json.loads((d / "run-start.json").read_text())["args"]
    arms = []
    for line in f.read_text().splitlines():
        e = json.loads(line)
        arms.append({"arm": e["arm"], "seed_text": args["seed_text"], "guide": args.get("guide_text"),
                     "frames": [{"r": fr["round"], "t": fr["text"].replace("�", "◌"),
                                 "m": fr.get("remasked", [])} for fr in e["dream"]["frames"]],
                     "full": e["raw_text"].replace("�", "◌"),
                     "params": e["model"]["params"], "latency": e["cost"]["latency_s"]})
    demos.append({"id": d.name, "arms": arms, "note": NOTES.get(d.name, "")})


html = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Diffuse Dream: latent dreams</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;600&family=Newsreader:opsz@6..72&family=Space+Grotesk:wght@600&display=swap">
<style>
:root{--bg:#f5f7f8;--fg:#17212b;--mute:#5b6876;--card:#fff;--line:#d9e0e6;--acc:#0f766e;--hl:color-mix(in srgb,#f59e0b 30%,transparent);
--display:"Space Grotesk",system-ui,sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--serif:"Newsreader",Georgia,serif;--mono:"IBM Plex Mono",ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#0f151b;--fg:#e4eaef;--mute:#93a1ae;--card:#162029;--line:#26323d;--acc:#2dd4bf;--hl:color-mix(in srgb,#f59e0b 32%,transparent);color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 var(--body)}
main{max-width:1060px;margin:0 auto;padding:2.5rem 1.25rem 4rem}
.crumbs{font:500 .75rem var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.crumbs a{color:var(--acc);text-decoration:none}
h1{font:600 2.5rem/1.1 var(--display);margin:.5rem 0 .6rem}
h2{font:600 1.45rem var(--display);margin:0 0 .3rem;text-transform:capitalize}
.sub{color:var(--mute);font-size:1.02rem;max-width:66ch;margin:0 0 1.2rem}
.meta{color:var(--mute);font:.8rem/1.6 var(--mono);margin:0 0 .4rem}
.how{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--acc);border-radius:8px;padding:1rem 1.25rem;max-width:80ch}
#demos>section{margin-top:2.2rem;padding-top:1.8rem;border-top:1px solid var(--line)}
.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:1rem;margin-top:.9rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:1rem 1.2rem;box-shadow:0 1px 2px rgb(0 0 0/.04)}
.card h3{font:500 .72rem var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--acc);margin:0 0 .6rem}
.txt{white-space:pre-wrap;min-height:9em;font:16.5px/1.65 var(--serif)}
.txt span.n{background:var(--hl);border-radius:3px;padding:0 1px}
.ctl{display:flex;align-items:center;gap:.75rem;font:.85rem var(--mono);margin-top:.8rem}
input[type=range]{flex:1;accent-color:var(--acc)}
button{font:600 .85rem var(--body);border:0;background:var(--fg);color:var(--bg);border-radius:6px;padding:.35rem .8rem;cursor:pointer;min-width:2.6rem}
details{margin-top:.6rem;font-size:.85rem}details summary{color:var(--acc);cursor:pointer}details .txt{min-height:0;margin-top:.4rem}
a{color:var(--acc)}
</style></head><body><main>
<p class="crumbs"><a href="./">← Diffuse Dream</a> · <a href="typical.html">Typical dreams</a> · <a href="dreamland.html">Dreamland</a></p>
<h1>Latent dreams</h1>
<p class="sub">LLaDA-8B-Base, a masked diffusion language model, dreaming by editing its own hidden states. Preliminary: one seed per demo, every run shown, failures included. Base often emits “Human:/Assistant:” scraps; it has seen chat data.</p>
<div class="how">
<b>How it works.</b> Start from a seed text. Each round: (1) read the model's hidden states at layer 12 (the latent, like StyleGAN's W+);
(2) take a few gradient steps on an offset to that latent so that layer 24 moves toward a <i>guide</i> text's meaning
(the direction from the seed to the guide), keeping the offset within 20% of each vector's size; (3) with the edit installed,
re-mask the 30% of tokens the model is least sure of and let it fill them again. The highlighted words were rewritten that round.
The control runs the same loop with no edit. Code: <a href="https://github.com/thenthfool/diffuse-dream/blob/main/dream/latent.py">dream/latent.py</a>.
</div>
<div id="demos"></div>
</main><script>
const DEMOS=__DATA__, LABEL=__LABEL__;
const esc=s=>s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
function diff(prev,cur){ // word-level highlight of what changed
  const a=prev.split(/(\\s+)/), b=cur.split(/(\\s+)/);
  return b.map((w,i)=>(/\\S/.test(w)&&a[i]!==w)?'<span class="n">'+esc(w)+'</span>':esc(w)).join('');
}
const root=document.getElementById('demos');
for(const d of DEMOS){
  const a0=d.arms[0], n=Math.max(...d.arms.map(a=>a.frames.length));
  const sec=document.createElement('section');
  const title=d.id.replace(/^demo-/,'').replace(/-/g,' ');
  sec.innerHTML=`<h2>${esc(title)}</h2><p class="meta">seed: “${esc(a0.seed_text)}”`+
    (a0.guide?`<br>guide: “${esc(a0.guide)}”`:'')+
    `<br>${n} rounds · ${a0.params.gen_len} tokens · temperature ${a0.params.temperature}`+(a0.params.shift?` · zoom: ${a0.params.shift*100}% of the text scrolls out each round`:'')+`</p>`+(d.note?`<p class="how" style="padding:.6rem 1rem"><b>Reading:</b> ${esc(d.note)}</p>`:'');
  const pair=document.createElement('div'); pair.className='pair';
  const boxes=d.arms.map(a=>{const c=document.createElement('div');c.className='card';
    c.innerHTML=`<h3>${esc(LABEL[a.arm.split('-')[0]]||a.arm)}</h3><div class="txt"></div>`+
      `<details><summary>full ${a.params.shift?'transcript':'final text'}</summary><div class="txt">${esc(a.full)}</div></details>`;
    pair.appendChild(c); return [a,c.querySelector('.txt')];});
  const ctl=document.createElement('div'); ctl.className='ctl';
  ctl.innerHTML=`<button>▶</button><span>round <b>1</b>/${n}</span><input type="range" min="0" max="${n-1}" value="0">`;
  const [btn,lab,rng]=[ctl.querySelector('button'),ctl.querySelector('b'),ctl.querySelector('input')];
  const show=i=>{lab.textContent=i+1;for(const [a,el] of boxes){const f=a.frames[Math.min(i,a.frames.length-1)];
    const p=i>0?a.frames[Math.min(i-1,a.frames.length-1)].t:f.t;el.innerHTML=i>0?diff(p,f.t):esc(f.t);}};
  let timer=null;
  rng.oninput=()=>show(+rng.value);
  btn.onclick=()=>{if(timer){clearInterval(timer);timer=null;btn.textContent='▶';return}
    btn.textContent='❚❚';if(+rng.value>=n-1)rng.value=0;show(+rng.value);
    timer=setInterval(()=>{if(+rng.value>=n-1){clearInterval(timer);timer=null;btn.textContent='▶';return}
      rng.value=+rng.value+1;show(+rng.value)},1600)};
  show(0); sec.appendChild(pair); sec.appendChild(ctl); root.appendChild(sec);
}
</script></body></html>"""
html = html.replace("__DATA__", json.dumps(demos, ensure_ascii=False).replace("</", "<\\/")).replace("__LABEL__", json.dumps(LABEL))
(ROOT / "docs" / "dreams.html").write_text(html)
print(f"wrote docs/dreams.html with {len(demos)} demos")
