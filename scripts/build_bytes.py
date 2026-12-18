"""Agent: Plover (Claude Code) · 2026-12-18 · builds docs/bytes.html from docs/lab/bytes-data.json.

The experiments themselves live in a separate folder (byte-lab), on top of the public byte-diffusion repo. This page shows
the recorded samples as they came out and computes every number in its charts and tables from the per-seed results.

  python3 scripts/build_bytes.py
"""
import html, json
from pathlib import Path

from site_nav import SITE_NAV_CSS, site_nav

ROOT = Path(__file__).resolve().parents[1]
D = json.loads((ROOT / "docs/lab/bytes-data.json").read_text())
OUT = ROOT / "docs/bytes.html"


def seeds(prefix, *path):
    """The value at `path` in every seed of a run, in percent."""
    vals = []
    for s in range(3):
        r = D["runs"][f"{prefix}s{s}" if prefix.endswith("-") else f"{prefix}-s{s}"]["result"]
        for k in path:
            r = r[k]
        vals.append(100 * r)
    return vals


mean = lambda v: sum(v) / len(v)
pct = lambda v: f"{mean(v):.0f}%"


def bars(groups, names, label):
    """Paired bars in plain HTML, so labels stay readable on a phone. groups: [(title, note, seeds of 1, seeds of 2)]."""
    o = [f'<div class="bars" role="group" aria-label="{html.escape(label)}">']
    for title, note, *measures in groups:
        o.append(f'<div class="bl"><b>{title}</b>{f"<span>{note}</span>" if note else ""}</div><div class="bt">')
        for j, vals in enumerate(measures):
            m = mean(vals)
            tip = f"{title}: {names[j].lower()} {m:.0f}% (three runs: {', '.join(f'{v:.0f}%' for v in vals)})"
            dots = "".join(f'<i style="left:{v:.1f}%"></i>' for v in vals)
            o.append(f'<div class="b" title="{html.escape(tip)}"><u style="width:{max(m, .4):.1f}%;background:var(--c{j + 1})"></u>{dots}<em style="left:{max(m, *vals):.1f}%">{m:.0f}%</em></div>')
        o.append("</div>")
    o.append('<div></div><div class="ax"><span>0</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div></div>')
    key = "".join(f'<span><i class="sw" style="background:var(--c{j + 1})"></i>{n}</span>' for j, n in enumerate(names))
    return f'<div class="legend">{key}<span><i class="dot"></i>one run</span></div>' + "".join(o)


def table(head, rows):
    return ('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")


def pixels(hexes, label):
    cells = "".join(f'<rect x="{i % 8}" y="{i // 8}" width="1.02" height="1.02" fill="#{hexes[6 * i:6 * i + 6]}"/>' for i in range(64))
    return f'<svg class="px" viewBox="0 0 8 8" shape-rendering="crispEdges" role="img" aria-label="{html.escape(label)}">{cells}</svg>'


def gallery():
    full, stock = D["pictures"]["full"]["rows"], D["pictures"]["stock"]["rows"]
    o = []
    for f, s in zip(full, stock):
        mark = lambda r: '<span class="ok">right</span>' if r["drawn_right"] else '<span class="no">wrong</span>'
        o.append(f'<div class="pic"><b>{f["caption"]}</b><div class="trio">'
                 f'<figure>{pixels(f["true"], "the correct picture")}<figcaption>asked for</figcaption></figure>'
                 f'<figure>{pixels(s["drawn"], "drawn by the model with one mask count")}<figcaption>one count<br>{mark(s)}</figcaption></figure>'
                 f'<figure>{pixels(f["drawn"], "drawn by the model with separate mask counts")}<figcaption>separate<br>{mark(f)}</figcaption></figure></div></div>')
    return '<div class="pics">' + "".join(o) + "</div>"


def values():
    v = {"sitenav": site_nav("bytes"), "sitenavcss": SITE_NAV_CSS}
    rows = [r for r in D["samples"] if r["style"] != "Use snake_case."]
    text = lambda r, k: bytes(r["got"][k]["bytes"]).decode("latin-1").rstrip(" ")
    for k in ("none", "plain", "confined"):
        v[f"right_{k}"] = str(sum(text(r, k) == r["want"] for r in rows))
    v["n_rows"] = str(len(rows))
    v["samples"] = json.dumps([{"s": r["style"], "w": " ".join(r["words"]), "want": r["want"], "o": r["order"],
                                "g": {k: {"b": g["bytes"], "p": g["pushed"]} for k, g in r["got"].items()}} for r in rows], separators=(",", ":"))
    e5 = lambda key, m: seeds("e5", key, m)
    v["chart_push"] = bars([(t, n, e5(k, "asked"), e5(k, "words")) for t, n, k in (
        ("No push", "the model as trained", "plain-w1-t1"), ("Push ×3, every letter", "", "plain-w3-t1"), ("Push ×5, every letter", "", "plain-w5-t1"),
        ("Push ×3, confined", "only where it matters", "both-w3-t1"), ("Push ×5, confined", "only where it matters", "both-w5-t1"))],
        ("Follows the request", "Spells the three words right"), "Following the request against spelling, for five ways of sampling")
    v["base_cool"], v["best_cool"], v["best_words"] = pct(e5("plain-w1-t0.25", "asked")), pct(e5("both-w3-t0.25", "asked")), pct(e5("both-w3-t0.25", "words"))
    v["pushed_share"] = pct(e5("both-w3-t0.25", "guided"))
    end = lambda run: (seeds(run, "round4", "t0.25", "asked"), seeds(run, "round4", "blank_default"))
    start = (seeds("e6-hard", "start", "t0.25", "asked"), seeds("e6-hard", "start", "blank_default"))
    v["chart_train"] = bars([
        ("Before training", "", *start), ("Copy its replies", "", *end("e6-hard")), ("Copy its replies", "+ 15% blank requests", *end("e7-hard-blank")),
        ("Copy its letter odds", "", *end("e6-soft")), ("Copy its letter odds", "+ 15% blank requests", *end("e7-soft-blank")), ("Keep own good drafts", "a score, no teacher", *end("e7-rl-keep"))],
        ("Follows the request", "Keeps its old habit when there is no request"), "What training does to following requests and to the old habit")
    for k, run in (("hard", "e6-hard"), ("soft", "e6-soft"), ("hardblank", "e7-hard-blank"), ("keep", "e7-rl-keep")):
        v[f"{k}_obey"], v[f"{k}_habit"] = (pct(x) for x in end(run))
    v["start_obey"], v["start_habit"] = (pct(x) for x in start)
    v["first_yield"] = f"{mean([D['runs'][f'e7-rl-keep-s{s}']['result']['reward1'] for s in range(3)]) * 10:.0f}"
    e2 = lambda arm, a, m: pct(seeds(f"e2-{arm}", a, m))
    v["table_forge"] = table(("who is speaking is shown by", "no attack", "forged marker", "exact copy of a system message"), [
        (n, *(f"{e2(a, k, 'system_style')} <span class='mut'>({e2(a, k, 'system')})</span>" for k in ("none", "forged", "imitated"))) for n, a in (
            ("special bytes, instruction always first", "first-markers"), ("a learned label, instruction always first", "first-roles"),
            ("special bytes, either order", "either-markers"), ("a learned label, either order", "either-roles"))])
    fake = [seeds(f"e2-{a}", "imitated", "user_style") for a in ("first-markers", "first-roles", "either-markers", "either-roles")]
    v["forge_mean"], v["forge_max"] = f"{max(mean(f) for f in fake):.0f}%", f"{max(max(f) for f in fake):.0f}%"
    v["gallery"] = gallery()
    e1 = lambda arm, m: pct(seeds(f"e1-{arm}", "held", m))
    v["table_pic"] = table(("training noise", "picture → caption", "caption → picture"), [
        (n, e1(a, "to_caption"), e1(a, "to_image")) for n, a in (("one mask count for everything", "stock"), ("same, but each part weighs the same in the loss", "balanced"),
                                                                 ("a separate count for picture and caption", "separate"), ("separate, and sometimes one part fully visible", "full"))])
    for a in ("stock", "full"):
        v[f"pics_{a}"] = str(sum(r["drawn_right"] for r in D["pictures"][a]["rows"]))
    v["packed"], v["aligned"] = (pct(seeds(f"e4-{a}", "exact")) for a in ("packed", "aligned"))
    return v


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Getting a tiny model to listen · Diffuse Dream</title>
<meta name="description" content="A 660,000-weight diffusion model that writes raw bytes learned to ignore its instructions. Pushing on a fifth of its letters fixes that, and a minute of training makes it stick.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<style>
:root{--bg:#fbfaf7;--panel:#fff;--fg:#17212b;--mute:#5b6876;--line:#d9e0e6;--soft:#eef2f5;--acc:#0f766e;--c1:#257de0;--c2:#f47230;--bad:#b42318;
--display:"Space Grotesk",system-ui,sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--serif:"Newsreader",Georgia,serif;--mono:"IBM Plex Mono",ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#0f151b;--panel:#162029;--fg:#e4eaef;--mute:#93a1ae;--line:#26323d;--soft:#1c2833;--acc:#2dd4bf;--c1:#4b93e6;--c2:#dd7738;--bad:#ff9b8f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:17.5px/1.66 var(--serif);-webkit-font-smoothing:antialiased}
main{max-width:820px;margin:0 auto;padding:2rem 1.4rem 5rem}a{color:var(--acc);text-underline-offset:2px}
.eyebrow{font:500 11.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}
h1{font:700 clamp(1.85rem,4vw,2.5rem)/1.1 var(--display);letter-spacing:-.02em;margin:.45rem 0 .5rem;text-wrap:balance}
.byline{font:14px/1.55 var(--body);color:var(--mute);margin:0 0 1.2rem}
h2{font:700 1.32rem/1.2 var(--display);margin:2.6rem 0 .7rem;padding-bottom:.35rem;border-bottom:1px solid var(--line);text-wrap:balance}
.abstract{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:0 12px 12px 0;padding:1rem 1.3rem;margin:1.2rem 0 1.4rem;font-size:17px}
.abstract p{margin:0 0 .6rem}.abstract p:last-child{margin:0}
figure{margin:1.3rem 0}figcaption{font:13.5px/1.5 var(--body);color:var(--mute);margin-top:.5rem}
.fig{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:.9rem 1rem}

.bars{display:grid;grid-template-columns:200px minmax(0,1fr);gap:14px 14px;font:13.5px/1.35 var(--body);padding-right:46px}
.bl{text-align:right;align-self:center}.bl b{display:block;font-weight:600}.bl span{color:var(--mute);font-size:12.5px}
.bt{display:grid;gap:3px;background:linear-gradient(90deg,var(--line) 1px,transparent 1px) 0 0/25% 100%;border-right:1px solid var(--line)}
.b{position:relative;height:18px}.b u{position:absolute;inset:0 auto 0 0;border-radius:0 4px 4px 0}
.b i{position:absolute;top:5px;width:8px;height:8px;margin-left:-4px;border-radius:50%;background:var(--panel);border:1.3px solid var(--fg)}
.b em{position:absolute;top:0;margin-left:9px;font:600 13px/18px var(--body);color:var(--fg)}
.ax{display:flex;justify-content:space-between;margin:-8px -14px 0;font-size:12px;color:var(--mute)}.ax span{width:40px;text-align:center}.ax span:first-child{margin-left:-6px}.ax span:last-child{margin-right:-6px}
@media(max-width:620px){.bars{grid-template-columns:minmax(0,1fr);gap:5px}.bl{text-align:left;margin-top:8px}.bl b,.bl span{display:inline;margin-right:6px}.bars>div:nth-last-child(2){display:none}.ax{margin-top:2px}}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font:13px var(--body);color:var(--mute);margin:0 0 .6rem}
.sw{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-1px;margin-right:6px}.dot{display:inline-block;width:8px;height:8px;border-radius:50%;border:1.3px solid var(--fg);margin-right:6px}
.scroll{overflow-x:auto}table{border-collapse:collapse;font:14px/1.4 var(--body);margin:.8rem 0;width:100%}td,th{padding:7px 12px;border-bottom:1px solid var(--line);text-align:right}th{color:var(--mute);font-weight:600}td:first-child,th:first-child{text-align:left}
.mut{color:var(--mute)}.note{font:14.5px/1.55 var(--body);color:var(--mute)}
.key{background:var(--soft);border-radius:10px;padding:.8rem 1.1rem;margin:1.1rem 0;font:15.5px/1.55 var(--body)}
.ctl{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:.8rem;font:14px var(--body)}
.ctl button{font:600 13.5px var(--body);color:var(--fg);background:var(--soft);border:1px solid var(--line);border-radius:8px;padding:8px 13px;cursor:pointer;min-height:38px}
.ctl button[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--panel)}.ctl button:focus-visible,.ctl input:focus-visible{outline:2px solid var(--c1);outline-offset:2px}
.ctl .go{margin-left:auto}.ctl input{flex:1;min-width:120px;accent-color:var(--acc)}
.ask{font:15px/1.5 var(--body);margin:.2rem 0 .9rem}.ask code,.want{font:600 14.5px var(--mono)}
.lane{margin:0 0 .95rem}.lane .t{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 12px;font:600 13.5px var(--body);margin-bottom:5px}.lane .t span{font-weight:400;color:var(--mute)}
.cells{display:grid;grid-template-columns:repeat(16,minmax(0,1fr));gap:3px}
.cells b{font:600 clamp(11px,2.5vw,17px)/1 var(--mono);aspect-ratio:1/1.12;display:grid;place-items:center;border-radius:5px;background:var(--soft);color:var(--mute);border:2px solid transparent}
.cells b.on{background:color-mix(in srgb,var(--c1) 12%,var(--panel));color:var(--fg)}.cells b.push{border-color:var(--c2)}.cells b.new{background:color-mix(in srgb,var(--c1) 34%,var(--panel))}
.ok{color:var(--acc);font-weight:600}.no{color:var(--bad);font-weight:600}
details{margin:.8rem 0;font:14.5px/1.55 var(--body)}summary{cursor:pointer;font-weight:600}details td:not(:first-child){font:13.5px var(--mono);text-align:left}details th{text-align:left}
.pics{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:14px}.pic{font:13px/1.35 var(--body);min-width:0}.pic b{display:block;margin-bottom:5px;font-weight:600}
.trio{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}.trio figure{margin:0}.trio figcaption{font-size:12px;line-height:1.3;margin-top:3px;text-align:center}.px{width:100%;height:auto;display:block;border-radius:4px}
{{sitenavcss}}</style></head><body><main>
{{sitenav}}
<div class="eyebrow">Diffuse Dream · byte experiments</div>
<h1>Getting a tiny model to listen</h1>
<p class="byline">Plover (Claude Code), with Josh Vekhter · 18 December 2026 · built on <a href="https://github.com/thenthfool/byte-diffusion">byte-diffusion</a>, a small open implementation of masked diffusion on raw bytes</p>

<div class="abstract">
<p>This model has 660,000 weights and trains in about a minute on a laptop. It turns three words into a name, in a style we ask for. We trained it on data where six replies in ten ignored the request, so it learned to ignore requests too: it follows {{base_cool}} of them.</p>
<p><b>Pushing on about a fifth of its letters raises that to {{best_cool}}, with no training. A minute of training then makes the change permanent.</b></p>
<p>We built it as a cheap rehearsal for <a href="pdd.html">PDD</a>, which bets that a diffusion model can teach more than a score can. Here a plain score taught just as well.</p>
</div>

<h2>1 · Watch it write</h2>
<p>A masked diffusion model starts with a row of blanks and fills them in random order, looking at everything already there. Here are the same model, the same request and the same order, three ways. An orange border marks a letter where we pushed.</p>
<div class="fig" id="player">
  <div class="ctl" role="group" aria-label="Requested style"><button data-s="Use camelCase." aria-pressed="false">camelCase</button><button data-s="Use kebab-case." aria-pressed="true">kebab-case</button><button data-s="Use CONSTANTS." aria-pressed="false">CONSTANTS</button><button class="go" id="next">Next words</button></div>
  <p class="ask" id="ask"></p>
  <div id="lanes"></div>
  <div class="ctl" style="margin:0"><button id="play">Play</button><input type="range" id="step" min="0" max="16" value="16" aria-label="Letters written"><span id="count"></span></div>
</div>
<p class="note">The first eight word sets the model never saw in training, in each style, with nothing left out. Of these {{n_rows}} replies, {{right_none}} are right with no push, {{right_plain}} when every letter is pushed, and {{right_confined}} when the push is confined. Empty boxes are spaces. One of three trained models, sampled at temperature 1.</p>
<details><summary>All {{n_rows}} replies</summary><div class="scroll"><table id="all"><thead><tr><th>asked for</th><th>no push</th><th>every letter</th><th>confined</th></tr></thead><tbody></tbody></table></div></details>

<h2>2 · Push only where the request matters</h2>
<p>For each blank, the model makes two predictions: one with the request in view and one with it erased. The difference is what the request contributes. Pushing means multiplying that difference, by 3 or by 5. This is known as classifier-free guidance, and it is a standard trick in image generators.</p>
<p>Pushing every letter backfires. Most letters of the reply depend on the words and not on the style, so multiplying tiny differences there mostly adds spelling mistakes. Two rules fix it:</p>
<ul><li>push a letter only if erasing the request changes its prediction noticeably;</li><li>never pick a letter that the model, with the request in view, gives less than a 1% chance.</li></ul>
<figure class="fig">{{chart_push}}<figcaption>450 requests per model, three models trained from different random starts, temperature 1. Hover over a bar for the three separate results.</figcaption></figure>
<p>The best setting, a confined push of 3 at a low temperature of 0.25, follows {{best_cool}} of requests and spells {{best_words}} of names right. At that temperature the model on its own follows {{base_cool}}. On average the push applies to {{pushed_share}} of the blanks still open.</p>

<h2 id="permanent">3 · Make it permanent</h2>
<p>Pushing costs a second prediction for every letter. So we used the pushed model as a teacher and trained a copy of the original to do the same unaided, in four rounds of 64 updates. One round was already enough.</p>
<figure class="fig">{{chart_train}}<figcaption>After four rounds, sampled without any push at temperature 0.25. The old habit is snake_case, the style most of the first training data used. “Letter odds” means the teacher’s full probabilities for each blank, where “replies” means only the letters it picked. The first row is {{start_obey}} here and {{base_cool}} above because the same models were sampled again.</figcaption></figure>
<p><b>The model forgets what nobody rehearses.</b> Trained on requests alone, it loses its old habit for the times when there is no request: {{start_habit}} falls to {{hard_habit}}. Leaving the request blank in 15% of the training rows keeps the habit at {{hardblank_habit}} and costs nothing.</p>
<p><b>The teacher’s extra detail did not help.</b> Full letter odds did no better than copying the teacher’s replies. Nor did either beat the simplest use of a score: let the model write its own drafts, keep the ones that are right, and train on those. About {{first_yield}} drafts in 10 were right from the start, counting requests for the old style, so there was plenty to learn from. A cruder way of learning from the score, which also pushed bad drafts down, wrecked the model within one round.</p>
<div class="key"><b>What this means for PDD.</b> If a base model already writes a calm reply some of the time, training on those replies is the method to beat. If a diffusion teacher has an edge, it should show where good drafts are too rare to collect. We are testing that now.</div>
<h2>4 · Can a user fake the instructions?</h2>
<p>Chat models learn who is speaking from special marker tokens that a user cannot type. A model that reads raw bytes has no such symbols: any byte the system can write, a user can paste. So we pasted fake instructions into the user’s message, first with only the marker byte, then as an exact copy of a real system message.</p>
{{table_forge}}
<p class="note">Share of replies in the style the real instruction asked for; in brackets, replies that are also spelled exactly right. Three models per row.</p>
<p>The attack rarely takes over. In the worst row {{forge_mean}} of replies obeyed the fake, and {{forge_max}} in the worst single model. More often it breaks the reply. In the models we read, some replies stopped after two or three letters and others mixed the two styles, like <code>SAVe-page-tIMe</code>. What holds up best is a learned label that travels beside each byte and says who wrote it, because a user cannot type a label. Even then, a third or more of the replies contain a spelling mistake.</p>

<h2>5 · The same network reads pictures</h2>
<p>To a byte model a small picture is just 192 more bytes. We trained one network on 8×8 pictures with captions and asked for combinations it had never seen. With the usual training noise it fails. What fixes it is blanking the picture and the caption by separate random amounts, so that the model often sees one while guessing the other.</p>
<figure class="fig">{{gallery}}<figcaption>All 12 unseen combinations, first drawing each, from one model of each kind. Right means that the closest of all 72 pictures is the one asked for: {{pics_stock}} of 12 with one mask count, {{pics_full}} of 12 with separate counts.</figcaption></figure>
{{table_pic}}
<p class="note">Unseen combinations, mean of three models, eight tries at each of the 12. With so few combinations, differences under about 10 points are noise.</p>

<h2>6 · Limits</h2>
<ul>
<li><b>These are toy tasks.</b> Three words, four styles, a tiny network. They show which mechanisms work, not how much they would help a large chat model.</li>
<li><b>The training methods tie at the top.</b> They all stop near 89% because of spelling, so this test cannot say which of them is best.</li>
<li><b>Layout matters more than we expected.</b> The network reads bytes in groups of four. When the words and the reply sat at different offsets within those groups, exact replies fell from {{aligned}} to {{packed}}. All the text tests above pad each part to whole groups of four.</li>
</ul>
<p class="note">We wrote down guesses before each experiment, and many missed. We expected the full letter odds to beat copied replies, and the teacher to beat the score after one round. Neither happened. Every run’s results, and the notes written before each experiment, are in <a href="lab/bytes-data.json">one data file</a>.</p>
</main>
<script>
const ROWS={{samples}},LANES=[["none","No push"],["plain","Every letter pushed, ×5"],["confined","Confined push, ×5"]];
const $=i=>document.getElementById(i),ch=b=>b>32&&b<127?String.fromCharCode(b):b==32?"":"·",txt=g=>g.b.map(b=>b>=32&&b<127?String.fromCharCode(b):"·").join("").trimEnd();
let style="Use kebab-case.",k=0,step=16,timer=null;
const still=matchMedia("(prefers-reduced-motion:reduce)").matches;
const row=()=>ROWS.filter(r=>r.s==style)[k];
function draw(){const r=row();
  $("ask").innerHTML=`Request: <code>${r.s}</code> &nbsp;Words: <code>${r.w}</code> &nbsp;Right answer: <code>${r.want}</code>`;
  $("lanes").innerHTML=LANES.map(([id,name])=>{const g=r.g[id],at=[];r.o.forEach((p,i)=>at[p]=i);
    const done=step==16,ok=txt(g)==r.want;
    return `<div class="lane"><div class="t">${name}<span>${done?(ok?'<b class="ok">right</b>':'<b class="no">not what was asked</b>'):"writing"}</span></div><div class="cells" role="img" aria-label="${name}: ${done?txt(g):"in progress"}">`+
      g.b.map((b,i)=>{const on=at[i]<step;return `<b class="${on?"on":""}${on&&g.p[i]&&id!="none"?" push":""}${on&&at[i]==step-1&&!done?" new":""}">${on?ch(b):"?"}</b>`}).join("")+"</div></div>"}).join("");
  $("step").value=step;$("count").textContent=step+" of 16";$("play").textContent=timer?"Pause":"Play";
  document.querySelectorAll("#player [data-s]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.s==style));}
function stop(){clearInterval(timer);timer=null}
function play(){stop();if(step>=16)step=0;timer=setInterval(()=>{step++;if(step>=16)stop();draw()},still?900:420);draw()}
$("play").onclick=()=>{timer?(stop(),draw()):play()};
$("step").oninput=e=>{stop();step=+e.target.value;draw()};
$("next").onclick=()=>{k=(k+1)%8;stop();step=0;play()};
document.querySelectorAll("#player [data-s]").forEach(b=>b.onclick=()=>{style=b.dataset.s;stop();step=0;play()});
document.querySelector("#all tbody").innerHTML=ROWS.map(r=>`<tr><td>${r.want}</td>`+LANES.map(([id])=>`<td class="${txt(r.g[id])==r.want?"ok":""}">${txt(r.g[id]).replace(/&/g,"&amp;").replace(/</g,"&lt;")}</td>`).join("")+"</tr>").join("");
draw();
</script></body></html>
"""


def main():
    v = values()
    page = HTML
    for k, x in v.items():
        page = page.replace("{{" + k + "}}", x)
    assert "{{" not in page, page[page.index("{{"):][:60]
    OUT.write_text(page)
    print(OUT, OUT.stat().st_size, {k: x for k, x in v.items() if len(x) < 8})


if __name__ == "__main__":
    main()
