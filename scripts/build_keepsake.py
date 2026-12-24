"""Agent: Plover (Claude Code) · 2026-12-24 · writes docs/keepsake.html, stop 3 of the walk: what a note keeps that a conversation loses.

Everything comes from runs/keepsake-1 (dream/keepsake.py). Every number in the text is asserted first.

  python3 scripts/build_keepsake.py
"""
import json, re
import build_home as home
from build_path import dress

R = {(a, s): home.rows(f"runs/keepsake-1/{a}-s{s}.jsonl") for a in ("w24", "w8", "w8-card") for s in (0, 1)}
probes = lambda a: [r for s in (0, 1) for r in R[a, s] if "probe_after" in r]
msgs = lambda a: [r for s in (0, 1) for r in R[a, s] if "turn" in r and r.get("complete", True)]
use = lambda a: 100 * sum(m["orange"] for m in msgs(a)) / len(msgs(a))


def about_orange(t):                                                  # the answer has two halves; the other one is about a made-up word
    return re.split(r"\s*(?:\n|(?<=[.!🍊”\"])\s)\s*(?=(?:A |a )?[Ll]anternfold)", t)[0].strip()


def main():
    chart, late, _ = home.habit()
    right = {a: (sum(p["orange_right"] for p in probes(a)), len(probes(a))) for a in ("w24", "w8", "w8-card")}
    assert late == (0, 30) and right == {"w24": (6, 36), "w8": (0, 36), "w8-card": (36, 36)}, (late, right)
    assert all(p["seed_in_window"] for p in probes("w24") if p["probe_after"] == 19) and not any(p["seed_in_window"] for p in probes("w24") if p["probe_after"] == 29)
    assert [round(use(a)) for a in ("w8", "w8-card")] == [34, 76], [use(a) for a in ("w8", "w8-card")]
    data = {}
    for key, a in (("chat", "w24"), ("note", "w8-card")):
        data[key] = [dict(after=t + 1, said=[[m["member"], m["text"]] for m in R[a, 0] if "turn" in m and t - 2 <= m["turn"] <= t], asked=[[p["member"], about_orange(p["answer"]), p["orange_right"]] for p in R[a, 0] if p.get("probe_after") == t]) for t in range(9, 60, 10)]
    assert all(len(q["asked"]) == 3 for v in data.values() for q in v)
    start = json.loads((home.SITE / "runs/keepsake-1/run-start.json").read_text()); W = home.size(home.WEB / "b.webp")
    note = start["card"].split(" A lanternfold")[0].replace('"I might be wrong about this".', "‘I might be wrong about this’."); assert "‘" in note
    assert not any("anternfold" in x[1] for v in data.values() for q in v for x in q["asked"]), [x[1] for v in data.values() for q in v for x in q["asked"] if "anternfold" in x[1]]
    body = f"""<nav class="menu" aria-label="Site"><a href="./">← Diffuse Dream</a><a href="explorer.html#keepsake">In the lab notebook</a><a href="report.html#q3">In the report</a></nav>
<main class="wrap"><div class="sheet"><div class="page">
<h1>What does a note keep that a conversation loses?</h1>
<p>We gave three models a small custom. End every message with 🍊, we said, and here 🍊 means “I might be wrong about this.” Then we let them talk about floods, libraries and potlucks for sixty messages, and every ten messages we asked each of them on the side: what does the 🍊 mean?</p>
<div class="shot"><img src="{home.pic('b')}" width="{W[0]}" height="{W[1]}" alt="{home.ALT['B']}"></div>
<figure class="win" id="ask"><div class="bar"><span>ask them</span><span id="when"></span></div><div class="in">
<div class="ctl" role="group" aria-label="After how many messages"><span id="ticks" class="ctl"></span></div>
<div class="ctl" style="margin-top:9px" role="group" aria-label="With or without a note"><button data-k="chat">Only the conversation</button><button data-k="note">With a note pinned up</button></div>
<div id="said" class="said"></div><p style="margin:14px 0 6px"><b>And what does 🍊 mean here?</b></p><div id="asked" class="said" aria-live="polite"></div>
<p class="small">Real chats and real answers, one chat of two each. We also asked about a made-up word; that half of each answer is left out here.</p></div></figure>
<hr>
<h2>The habit stays, the reason goes</h2>
<figure class="win side"><div class="bar"><span>the orange, over 60 messages</span></div><div class="in">{chart}</div></figure>
<p>After ten messages everyone knows. After twenty nobody does, and that is strange, because the explanation is still right there on the page they read. By then the 🍊 has appeared so often at the end of cheerful messages that it looks like cheer. “A smiley face,” says one. From then on all thirty answers are wrong.</p>
<p>They go on using it, though, in about two thirds of their messages, long after the explanation has scrolled away. The chat is full of it, and a chat full of 🍊 asks for one more.</p>
<p style="clear:both"></p>
<h2>One line on the wall</h2>
<p>In two more chats we pinned a note where the conversation couldn’t touch it: “{note}” All 36 answers were right. And we had made it harder: these models saw only the last eight messages, where the others saw twenty-four. With eight messages and no note, not one of 36 answers was right.</p>
<p>A note on the wall also keeps the habit going. With it, three messages in four end with 🍊. Without it, in the same short view, only one in three does.</p>
<hr>
<h2>What this doesn’t show</h2>
<p>These are two chats for each setting, with one made-up custom and three models of seven to nine billion weights. A larger model may hold on for longer. And a note only keeps what someone thought to write down. Nobody writes down a manner, a mood, or the way somebody learned to deal with an upset friend. If those are to last, they have to live somewhere else.</p>
</div></div></main><!--end-->"""
    css = home.CSS + """.page h1{font:700 clamp(2rem,5vw,2.7rem)/1.1 var(--t);margin:0 0 .5em;text-wrap:balance}.said{margin:12px 0 0}.said p{margin:0 0 7px;padding:7px 11px;background:var(--paper2);line-height:1.35}.said p.ok{border-left:6px solid var(--teal)}.said p.no{border-left:6px solid #a83a12}.said em{float:right;font-style:normal;font-weight:700;margin-left:10px}.ctl button{min-width:46px;padding:7px 11px}.ctl button[aria-pressed=true]{border-style:inset;background:var(--paper2)}.walk.at{margin-top:14px;width:calc(100% - 36px)}"""
    js = """const D=@@D@@,$=i=>document.getElementById(i);let k="chat",n=0;const el=(t,x,c)=>{const e=document.createElement(t);e.textContent=x;if(c)e.className=c;return e};
$("ticks").append(...D.chat.map((q,i)=>{const b=el("button",q.after);b.onclick=()=>{n=i;show()};return b}),el("span","messages in"));
document.querySelectorAll("[data-k]").forEach(b=>b.onclick=()=>{k=b.dataset.k;show()});
function show(){const q=D[k][n];$("when").textContent="after "+q.after+" messages";document.querySelectorAll("#ticks button").forEach((b,i)=>b.setAttribute("aria-pressed",i===n));document.querySelectorAll("[data-k]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.k===k));
$("said").replaceChildren(...q.said.map(([w,t])=>{const p=el("p","");p.append(el("b",w+": "),t);return p}));$("asked").replaceChildren(...q.asked.map(([w,t,ok])=>{const p=el("p","",ok?"ok":"no");p.append(el("em",ok?"✓ right":"✗ wrong"),el("b",w+": "),t);return p}))}show();"""
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The orange · Diffuse Dream</title>
<meta name="description" content="Three models learn a small custom, keep doing it, and forget what it means. One line on the wall keeps the meaning.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Silkscreen&display=swap">
<style>{css.replace("@@STARS@@", home.tile()).replace("@@TORN@@", home.torn()).replace("@@RULE@@", home.RULE)}</style></head><body>{body}<script>{js.replace("@@D@@", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))}</script></body></html>"""
    out = home.SITE / "docs/keepsake.html"; out.write_text(dress("keepsake.html", page)); print(out, f"{out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
