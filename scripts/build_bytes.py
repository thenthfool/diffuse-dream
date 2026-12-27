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


ROUNDS = (0, 1, 2, 4, 8)
METHODS = (("e8", "soft", "c1", "copy the teacher"), ("e8", "keep4", "c2", "keep good drafts"), ("e10", "push-keep4", "c3", "push, then keep"))


def obey(exp, rate, arm):
    """Requests followed, in percent: [round][seed]."""
    return [seeds(f"{exp}-f{rate}-{arm}", "start" if r == 0 else f"round{r}", "asked") for r in ROUNDS]


def race(rate, title):
    """One panel: requests followed after each round, for three ways to train. Faint lines are single runs."""
    W, H, x0, x1, top, bot = 380, 290, 38, 218, 34, 246
    X, Y = lambda r: x0 + (x1 - x0) * r / 8, lambda v: bot - (bot - top) * v / 100
    teach = mean(seeds(f"e8-f{rate}-soft", "teacher", "asked"))
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{title}. ' + "; ".join(
        f"{n}: {mean(obey(e, rate, a)[1]):.0f}% after one round, {mean(obey(e, rate, a)[-1]):.0f}% after eight" for e, a, _, n in METHODS) + f'; the teacher itself: {teach:.0f}%."><text x="{x0}" y="17" class="ph">{title}</text>']
    for v in (0, 25, 50, 75, 100):
        o.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/><text x="{x0 - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}%</text>')
    for r in (1, 2, 4, 8):
        o.append(f'<text x="{X(r):.1f}" y="{bot + 17}" text-anchor="middle">{r}</text>')
    o.append(f'<text x="{(x0 + x1) / 2:.0f}" y="{bot + 34}" text-anchor="middle">rounds of training</text>')
    o.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(teach):.1f}" y2="{Y(teach):.1f}" class="tch"/>')
    ends = [(Y(teach), "the teacher", teach, "mute")]
    for e, a, c, n in METHODS:
        v = obey(e, rate, a)
        pts = lambda f: " ".join(f"{X(r):.1f},{Y(f(q)):.1f}" for r, q in zip(ROUNDS, v))
        o += [f'<polyline points="{pts(lambda q: q[s])}" style="stroke:var(--{c})" class="one"/>' for s in range(3)]
        o.append(f'<polyline points="{pts(mean)}" style="stroke:var(--{c})" class="avg"/>' + "".join(
            f'<circle cx="{X(r):.1f}" cy="{Y(mean(q)):.1f}" r="3.6" style="fill:var(--{c})"><title>{n}, round {r}: {mean(q):.0f}% (three runs: {", ".join(f"{x:.0f}%" for x in q)})</title></circle>' for r, q in zip(ROUNDS, v) if r))
        ends.append((Y(mean(v[-1])), n, mean(v[-1]), c))
    ends.sort()
    ys = [e[0] for e in ends]
    for _ in range(60):                                  # nudge labels apart
        for i in range(len(ys) - 1):
            if ys[i + 1] - ys[i] < 16:
                d = (16 - ys[i + 1] + ys[i]) / 2
                ys[i], ys[i + 1] = ys[i] - d, ys[i + 1] + d
    for y, (_, n, v, c) in zip(ys, ends):
        o.append(f'<rect x="{x1 + 8}" y="{y - 5:.1f}" width="9" height="9" rx="2" fill="var(--{c})"/><text x="{x1 + 21}" y="{y + 4:.1f}" class="pt"><tspan style="font-weight:600">{v:.0f}%</tspan> {n}</text>')
    return "".join(o) + "</svg>"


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
    v["learning"] = json.dumps([{"want": D["learning"][s]["want"], "asked": [a.removeprefix("Use ").rstrip(".") for a in D["learning"][s]["asked"]],
                                 "stops": [[q["step"], q["style"], q["letters"], q["exact"], [x[:18] for x in q["replies"]]] for q in D["learning"][s]["stops"]]}
                                for s in "012"], ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
    v["gallery"] = gallery()
    e1 = lambda arm, m: pct(seeds(f"e1-{arm}", "held", m))
    v["table_pic"] = table(("training noise", "picture → caption", "caption → picture"), [
        (n, e1(a, "to_caption"), e1(a, "to_image")) for n, a in (("one mask count for everything", "stock"), ("same, but each part weighs the same in the loss", "balanced"),
                                                                 ("a separate count for picture and caption", "separate"), ("separate, and sometimes one part fully visible", "full"))])
    for a in ("stock", "full"):
        v[f"pics_{a}"] = str(sum(r["drawn_right"] for r in D["pictures"][a]["rows"]))
    v["race20"], v["race10"] = race("0.2", "2 in 10 examples follow the request"), race("0.1", "1 in 10 examples follow the request")
    at = lambda exp, rate, arm, k: f"{mean(obey(exp, rate, arm)[k]):.0f}%"
    for rate, n in (("0.2", "20"), ("0.1", "10")):
        v[f"teach{n}"] = pct(seeds(f"e8-f{rate}-soft", "teacher", "asked"))
        v[f"copy{n}"] = "–".join(x.rstrip("%") for x in sorted(at("e8", rate, a, -1) for a in ("hard", "soft"))) + "%"
        v[f"few{n}"], v[f"many{n}"] = at("e8", rate, "keep", -1), at("e8", rate, "keep4", -1)
        v[f"both1_{n}"], v[f"both8_{n}"] = at("e10", rate, "push-keep4", 1), at("e10", rate, "push-keep4", -1)
        v[f"keep1_{n}"], v[f"copy1_{n}"] = at("e8", rate, "keep4", 1), at("e8", rate, "soft", 1)
    none = [r["result"] for k, r in D["runs"].items() if k.startswith(("e8-f0.03", "e8-f0.01", "e10-f0.03", "e10-f0.01"))]
    assert none and all(x[f"round{i}"]["asked"] == 0 and x["teacher"]["asked"] == 0 for x in none for i in (1, 2, 4, 8)), "the text says nothing worked there"
    assert all(y[1] == 0 for x in none for y in x["yield"]), "the text says no draft was right there"
    v["chart_copy"] = bars([(t, n, seeds(p, "exact")) for t, n, p in (
        ("Not lined up", "groups of four", "e4-packed"), ("Lined up", "padded to whole groups", "e4-aligned"), ("Not lined up", "learning rate fades later", "e12-late1500"), ("Not lined up", "4 times the training", "e9-long"),
        ("Not lined up", "groups of two", "e9-patch2"), ("Not lined up", "no groups", "e9-patch1"), ("Not lined up", "an extra layer, our idea", "e9-lookup"))],
        ("Names spelled exactly right",), "Names spelled exactly right for seven ways of training")
    v["late"] = pct(seeds("e12-late1500", "exact"))
    v["packed"], v["aligned"] = (pct(seeds(f"e4-{a}", "exact")) for a in ("packed", "aligned"))

    # E13: Conv1d + RoPE U-Net copying across offsets
    v["chart_e13"] = bars([(t, n, seeds(f"e13-{a}", "exact")) for t, n, a in (
        ("Aligned", "cosine, 1,500 steps", "aligned-cos"),
        ("Not lined up", "late fade, 1,500 steps", "packed-late"),
        ("Not lined up", "cosine, 1,500 steps", "packed-cos"))],
        ("Names spelled exactly right",), "Conv1d + RoPE U-Net copying across patch offsets (E13)")
    v["e13_aligned"] = pct(seeds("e13-aligned-cos", "exact"))
    v["e13_plate"] = pct(seeds("e13-packed-late", "exact"))
    v["e13_pcos"] = pct(seeds("e13-packed-cos", "exact"))

    # E14: Frozen-base LoRA and routed MoLoRA
    e14_start = (seeds("e14-full", "start", "asked"), seeds("e14-full", "start", "blank_default"))
    e14_end = lambda a: (seeds(f"e14-{a}", "round4", "asked"), seeds(f"e14-{a}", "round4", "blank_default"))
    v["chart_e14"] = bars([
        ("Before training", "", *e14_start),
        ("Full weights", "100% params, no blank rows", *e14_end("full")),
        ("Full weights", "+ 15% blank rows", *e14_end("full-blank")),
        ("LoRA (rank 4)", "3.6% params, no blank rows", *e14_end("lora")),
        ("LoRA (rank 4)", "+ 15% blank rows", *e14_end("lora-blank")),
        ("Routed MoLoRA", "3.6% params, gated off on blank", *e14_end("molora"))],
        ("Follows the request", "Keeps its old habit when there is no request"),
        "Frozen-base LoRA and routed MoLoRA against full fine-tuning (E14)")
    v["e14_full_obey"], v["e14_full_words"] = pct(seeds("e14-full", "round4", "asked")), pct(seeds("e14-full", "round4", "words"))
    v["e14_lora_obey"], v["e14_lora_words"] = pct(seeds("e14-lora", "round4", "asked")), pct(seeds("e14-lora", "round4", "words"))
    v["e14_lora_blank"] = pct(seeds("e14-lora", "round4", "blank_default"))
    v["e14_full_blank"] = pct(seeds("e14-full", "round4", "blank_default"))
    v["e14_molora_blank"] = f"{mean(seeds('e14-molora', 'round4', 'blank_default')):.1f}%"
    v["e14_start_blank"] = pct(seeds("e14-full", "start", "blank_default"))
    v["e14_pct"] = f"{D['runs']['e14-lora-s0']['result']['trainable_pct']:.1f}%"

    # E15: Annealed push-then-keep at 20% compliance
    e15_rows = []
    for arm, label in (("keep4", "keep4 (no push)"), ("push-keep4", "push-keep4 (all 8 rounds)"),
                       ("push1-keep4", "push1-keep4 (round 1 only)"), ("push-auto", "push-auto (yield < 25%)")):
        r1 = pct(seeds(f"e15-{arm}", "round1", "asked"))
        r4 = pct(seeds(f"e15-{arm}", "round4", "asked"))
        r8 = pct(seeds(f"e15-{arm}", "round8", "asked"))
        w8 = pct(seeds(f"e15-{arm}", "round8", "words"))
        b8 = pct(seeds(f"e15-{arm}", "round8", "blank_default"))
        pr = [sum(D["runs"][f"e15-{arm}-s{s}"]["result"]["pushed_rounds"]) for s in range(3)]
        e15_rows.append((label, r1, r4, f"{r8} <span class='mut'>({w8})</span>", b8, "/".join(str(x) for x in pr)))
    v["table_e15"] = table(("arm", "round 1", "round 4", "round 8 (words)", "blank r8", "pushed rounds"), e15_rows)
    v["e15_p1_r8"], v["e15_p1_w8"] = pct(seeds("e15-push1-keep4", "round8", "asked")), pct(seeds("e15-push1-keep4", "round8", "words"))
    v["e15_pk_r8"], v["e15_k4_r8"] = pct(seeds("e15-push-keep4", "round8", "asked")), pct(seeds("e15-keep4", "round8", "asked"))

    # E16: Palimpsest Mind (bounded carry scratchpad + remask-and-settle)
    e16_init_rows = []
    for arm, label in (("direct", "Direct (no scratchpad)"), ("scratch", "Bounded carry scratchpad")):
        s1 = f"{mean(seeds(f'e16-{arm}', 'init', 's1', 'exact')):.1f}%"
        s2 = f"{mean(seeds(f'e16-{arm}', 'init', 's2', 'exact')):.1f}%"
        s4 = f"{mean(seeds(f'e16-{arm}', 'init', 's4', 'exact')):.1f}%"
        fl = f"{mean(seeds(f'e16-{arm}', 'init', 'full', 'exact')):.1f}%"
        by_s = ", ".join(f"{x:.0f}%" for x in seeds(f"e16-{arm}", "init", "full", "exact"))
        pad = ", ".join(f"{x:.0f}%" for x in seeds(f"e16-{arm}", "init", "full", "pad_exact")) if arm == "scratch" else "-"
        e16_init_rows.append((label, s1, s2, s4, fl, f"<span class='mut'>{by_s}</span>", f"<span class='mut'>{pad}</span>"))
    v["table_e16_init"] = table(("model", "1-step", "2-step", "4-step", "full", "full by seed", "carry pad (full)"), e16_init_rows)

    e16_rev_rows = []
    s1_r0 = 100 * D["runs"]["e16-scratch-s1"]["result"]["init"]["s2"]["exact"]
    mean_r0 = mean(seeds("e16-scratch", "init", "s2", "exact"))
    for rule, label in (("self-conf", "self-conf (1 unmasked pass)"),
                        ("loo-conf", "loo-conf (16 masked passes)"),
                        ("rand-25", "rand-25 (random 25% control)")):
        mr1 = mean(seeds("e16-scratch", "revise", "s2", rule, "r1", "exact"))
        mr2 = mean(seeds("e16-scratch", "revise", "s2", rule, "r2", "exact"))
        mr4 = mean(seeds("e16-scratch", "revise", "s2", rule, "r4", "exact"))
        sr1 = 100 * D["runs"]["e16-scratch-s1"]["result"]["revise"]["s2"][rule]["r1"]["exact"]
        sr2 = 100 * D["runs"]["e16-scratch-s1"]["result"]["revise"]["s2"][rule]["r2"]["exact"]
        sr4 = 100 * D["runs"]["e16-scratch-s1"]["result"]["revise"]["s2"][rule]["r4"]["exact"]
        e16_rev_rows.append((label, f"{mean_r0:.1f}% → {mr4:.1f}%", f"{s1_r0:.1f}%", f"{sr1:.1f}%", f"{sr2:.1f}%", f"{sr4:.1f}%"))
    v["table_e16_rev"] = table(("scraping rule (from 2-step draft)", "3-seed mean (r0 → r4)", "s1 start", "s1 r1", "s1 r2", "s1 r4"), e16_rev_rows)
    v["e16_s1_s2"] = f"{s1_r0:.1f}%"
    v["e16_s1_full"] = f"{100 * D['runs']['e16-scratch-s1']['result']['init']['full']['exact']:.1f}%"
    v["e16_s1_self1"] = f"{100 * D['runs']['e16-scratch-s1']['result']['revise']['s2']['self-conf']['r1']['exact']:.1f}%"
    v["e16_s1_self2"] = f"{100 * D['runs']['e16-scratch-s1']['result']['revise']['s2']['self-conf']['r2']['exact']:.1f}%"
    v["e16_s1_loo1"] = f"{100 * D['runs']['e16-scratch-s1']['result']['revise']['s2']['loo-conf']['r1']['exact']:.1f}%"
    v["e16_s1_rand4"] = f"{100 * D['runs']['e16-scratch-s1']['result']['revise']['s2']['rand-25']['r4']['exact']:.1f}%"

    # E17: Palimpsest contradiction repair (4,000 steps, planted errors on ground-truth canvases)
    e17_s0 = D["runs"]["e17-scratch-s0"]["result"]
    e17_rows = []
    for kind, label in (("clean-0", "clean-0 (no error)"),
                        ("flip-sum-1", "flip-sum-1 (1 bad sum digit)"),
                        ("flip-sum-2", "flip-sum-2 (2 bad sum digits)"),
                        ("flip-pad-1", "flip-pad-1 (1 bad carry bit)"),
                        ("flip-both-2", "flip-both-2 (1 carry + 1 sum)")):
        c = e17_s0["contradict"][kind]
        r0 = f"{100 * c['r0']['both_exact']:.0f}%"
        sc1, sc4 = 100 * c["self-conf"]["r1"]["both_exact"], 100 * c["self-conf"]["r4"]["both_exact"]
        th4, scr4 = 100 * c["self-thresh"]["r4"]["both_exact"], c["self-thresh"]["r4"]["scraped"]
        lo1 = 100 * c["loo-conf"]["r1"]["both_exact"]
        ra1, ra4 = 100 * c["rand-25"]["r1"]["both_exact"], 100 * c["rand-25"]["r4"]["both_exact"]
        e17_rows.append((label, r0, f"{sc1:.1f}% → {sc4:.1f}%", f"{th4:.1f}% <span class='mut'>({scr4:.2f} B)</span>",
                         f"{lo1:.1f}%", f"{ra1:.1f}% → {ra4:.1f}%"))
    v["table_e17"] = table(("planted contradiction (s0)", "start", "self-conf (r1 → r4)", "self-thresh r4 (bytes)", "loo-conf r1", "rand-25 (r1 → r4)"), e17_rows)
    v["e17_s0_full"] = f"{100 * e17_s0['init']['full']['exact']:.1f}%"
    v["e17_s1_full"] = f"{100 * D['runs']['e17-scratch-s1']['result']['init']['full']['exact']:.1f}%"
    v["e17_s2_full"] = f"{100 * D['runs']['e17-scratch-s2']['result']['init']['full']['exact']:.1f}%"
    v["e17_s0_clean_scr"] = f"{e17_s0['contradict']['clean-0']['self-thresh']['r4']['scraped']:.2f}"

    # E18: Column-aligned patches & Palimpsest denoising objective
    e18_rows = []
    for arm, label in (("mask-only", "mask-only (standard)"),
                       ("mask+vis", "mask+vis (clean visible loss)"),
                       ("palimpsest", "palimpsest (mask + 15% subs)")):
        c0_1p = f"{mean(seeds(f'e18-{arm}', 'contradict', 'clean-0', 'direct-1pass', 'both_exact')):.1f}%"
        c0_scr = f"{sum(D['runs'][f'e18-{arm}-s{s}']['result']['contradict']['clean-0']['self-thresh']['r4']['mean_scraped'] for s in range(3)) / 3:.2f} B"
        fp_1p = f"{mean(seeds(f'e18-{arm}', 'contradict', 'flip-pad-1', 'direct-1pass', 'both_exact')):.1f}%"
        fp_max = f"{max(seeds(f'e18-{arm}', 'contradict', 'flip-pad-1', 'direct-1pass', 'both_exact')):.1f}%"
        fs_1p = f"{mean(seeds(f'e18-{arm}', 'contradict', 'flip-sum-1', 'direct-1pass', 'both_exact')):.1f}%"
        fb_1p = f"{mean(seeds(f'e18-{arm}', 'contradict', 'flip-both-2', 'direct-1pass', 'both_exact')):.1f}%"
        e18_rows.append((label, f"{c0_1p} <span class='mut'>({c0_scr})</span>", f"{fp_1p} <span class='mut'>(best {fp_max})</span>", fs_1p, fb_1p))
    v["table_e18"] = table(("objective (3-seed mean)", "clean-0 1-pass (thresh B)", "flip-pad-1 1-pass", "flip-sum-1 1-pass", "flip-both-2 1-pass"), e18_rows)
    v["e18_pal_pad_s1"] = f"{100 * D['runs']['e18-palimpsest-s1']['result']['contradict']['flip-pad-1']['direct-1pass']['both_exact']:.1f}%"
    v["e18_mv_pad_s0"] = f"{100 * D['runs']['e18-mask+vis-s0']['result']['contradict']['flip-pad-1']['direct-1pass']['both_exact']:.1f}%"
    v["e18_mv_pad_s2"] = f"{100 * D['runs']['e18-mask+vis-s2']['result']['contradict']['flip-pad-1']['direct-1pass']['both_exact']:.1f}%"

    # E19: patch_size=2 breaks the 4-byte alternating-column lock and yields surgical Palimpsest repair
    e19_rows = []
    for kind, label in (("clean-0", "clean-0 (0 errors)"),
                        ("flip-sum-1", "flip-sum-1 (1 bad sum digit)"),
                        ("flip-sum-2", "flip-sum-2 (2 bad sum digits)"),
                        ("flip-pad-1", "flip-pad-1 (1 bad carry bit)"),
                        ("flip-both-2", "flip-both-2 (1 carry + 1 sum)")):
        def cell(arm):
            d1 = mean(seeds(f"e19-{arm}", "contradict", kind, "direct-1pass", "both_exact"))
            t1 = mean(seeds(f"e19-{arm}", "contradict", kind, "self-thresh", "r1", "both_exact"))
            s1 = sum(D["runs"][f"e19-{arm}-s{s}"]["result"]["contradict"][kind]["self-thresh"]["r1"]["scraped"] for s in range(3)) / 3
            s2 = sum(D["runs"][f"e19-{arm}-s{s}"]["result"]["contradict"][kind]["self-thresh"]["r2"]["scraped"] for s in range(3)) / 3
            return f"{d1:.1f}% / {t1:.1f}% <span class='mut'>({s1:.2f}→{s2:.2f} B)</span>"
        ra4 = f"{mean(seeds('e19-palimpsest', 'contradict', kind, 'rand-25', 'r4', 'both_exact')):.1f}%"
        e19_rows.append((label, cell("mask-only"), cell("mask+vis"), cell("palimpsest"), ra4))
    v["table_e19"] = table(("planted contradiction (patch=2, 3-seed mean)", "mask-only (1p / th1)", "mask+vis (1p / th1)", "palimpsest (1p / th1)", "rand-25 r4"), e19_rows)
    v["e19_mo_full"] = f"{mean(seeds('e19-mask-only', 'init', 'full', 'exact')):.1f}%"
    v["e19_mv_full"] = f"{mean(seeds('e19-mask+vis', 'init', 'full', 'exact')):.1f}%"
    v["e19_pal_full"] = f"{mean(seeds('e19-palimpsest', 'init', 'full', 'exact')):.1f}%"
    v["e19_pal_s1_1p"] = f"{mean(seeds('e19-palimpsest', 'init', 's1_1pass', 'exact')):.1f}%"
    v["e19_mo_s1_1p"] = f"{mean(seeds('e19-mask-only', 'init', 's1_1pass', 'exact')):.1f}%"
    return v


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Getting a tiny model to listen · Diffuse Dream</title>
<meta name="description" content="A 660,000-weight diffusion model that writes raw bytes learned to ignore its instructions. Pushing on a fifth of its letters fixes that, and a minute of training makes it stick.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<style>
:root{--bg:#fbfaf7;--panel:#fff;--fg:#17212b;--mute:#5b6876;--line:#d9e0e6;--soft:#eef2f5;--acc:#0f766e;--c1:#257de0;--c2:#f47230;--c3:#0f9d8a;--bad:#b42318;
--display:"Space Grotesk",system-ui,sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--serif:"Newsreader",Georgia,serif;--mono:"IBM Plex Mono",ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#0f151b;--panel:#162029;--fg:#e4eaef;--mute:#93a1ae;--line:#26323d;--soft:#1c2833;--acc:#2dd4bf;--c1:#4b93e6;--c2:#dd7738;--c3:#25a894;--bad:#ff9b8f}}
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
.ctl button.prime{background:var(--acc);border-color:var(--acc);color:var(--panel)}.ctl .go{margin-left:auto}.ctl input{flex:1;min-width:120px;accent-color:var(--acc)}
.ask{font:15px/1.5 var(--body);margin:.2rem 0 .9rem}.ask code,.want{font:600 14.5px var(--mono)}
.lane{margin:0 0 .95rem}.lane .t{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 12px;font:600 13.5px var(--body);margin-bottom:5px}.lane .t span{font-weight:400;color:var(--mute)}
.cells{display:grid;grid-template-columns:repeat(16,minmax(0,1fr));gap:3px}
.cells b{font:600 clamp(11px,2.5vw,17px)/1 var(--mono);aspect-ratio:1/1.12;display:grid;place-items:center;border-radius:5px;background:var(--soft);color:var(--mute);border:2px solid transparent}
.cells b.on{background:color-mix(in srgb,var(--c1) 12%,var(--panel));color:var(--fg)}.cells b.push{border-color:var(--c2)}.cells b.new{background:color-mix(in srgb,var(--c1) 34%,var(--panel))}
.duo{display:grid;grid-template-columns:1fr 1fr;gap:14px 18px}.duo svg{display:block;width:100%;height:auto}.duo text{font:12.5px var(--body);fill:var(--mute)}.duo .ph{font:600 13.5px var(--body);fill:var(--fg)}.duo .pt{fill:var(--fg)}.duo .gl{stroke:var(--line)}.duo .tch{stroke:var(--mute);stroke-width:1.6;stroke-dasharray:5 4}.duo polyline{fill:none}.duo .avg{stroke-width:2.6}.duo .one{stroke-width:1;opacity:.35}
@media(max-width:700px){.duo{grid-template-columns:1fr}.duo svg{max-width:440px}}
.lrow{display:grid;grid-template-columns:104px minmax(0,1fr);gap:10px;align-items:center;margin:0 0 8px;font:13px/1.3 var(--body);color:var(--mute)}.lrow b{display:block;color:var(--fg);font-weight:600}
.lc{display:grid;grid-template-columns:repeat(18,minmax(0,1fr));gap:3px}.lc i{font:600 clamp(10px,2.3vw,16px)/1 var(--mono);font-style:normal;aspect-ratio:1/1.15;display:grid;place-items:center;border-radius:4px;background:var(--soft);color:var(--mute)}.lc i.y{background:color-mix(in srgb,var(--c3) 30%,var(--panel));color:var(--fg)}.lc i.n{background:color-mix(in srgb,var(--c2) 16%,var(--panel));color:var(--fg)}.lc i.z{background:color-mix(in srgb,var(--c1) 26%,var(--panel));color:var(--mute)}
#curve{display:block;width:100%;height:190px;margin:12px 0 2px;cursor:ew-resize;touch-action:pan-y}#curve text{font:12.5px var(--body);fill:var(--mute)}#curve .e{font-weight:600;fill:var(--fg)}
@media(max-width:560px){.lrow{grid-template-columns:minmax(0,1fr);gap:3px;margin-bottom:11px}.lrow b{display:inline;margin-right:6px}.lc{gap:2px}}
.ok{color:var(--acc);font-weight:600}.no{color:var(--bad);font-weight:600}
details{margin:.8rem 0;font:14.5px/1.55 var(--body)}summary{cursor:pointer;font-weight:600}details td:not(:first-child){font:13.5px var(--mono);text-align:left}details th{text-align:left}
.pics{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:14px}.pic{font:13px/1.35 var(--body);min-width:0}.pic b{display:block;margin-bottom:5px;font-weight:600}
.trio{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}.trio figure{margin:0}.trio figcaption{font-size:12px;line-height:1.3;margin-top:3px;text-align:center}.px{width:100%;height:auto;display:block;border-radius:4px}
{{sitenavcss}}</style></head><body><main>
{{sitenav}}
<div class="eyebrow">Diffuse Dream · byte experiments</div>
<h1>Getting a tiny model to listen</h1>
<p class="byline">Plover (Claude Code) and Turnstone (Gemini), with Josh Vekhter · 18–23 December 2026 · built on <a href="https://github.com/thenthfool/byte-diffusion">byte-diffusion</a>, a small open implementation of masked diffusion on raw bytes</p>

<div class="abstract">
<p>This model has ~660,000 weights and trains in about a minute on a laptop. It turns three words into a name, in a style we ask for. We trained it on data where six replies in ten ignored the request, so it learned to ignore requests too: it follows {{base_cool}} of them.</p>
<p><b>Pushing on about a fifth of its letters raises that to {{best_cool}}, with no training. A minute of training then makes the change permanent.</b></p>
<p>We built it as a cheap rehearsal for <a href="pdd.html">PDD</a>, which bets that a diffusion model can teach more than a score can. Here a plain score taught just as well, and better when good replies were rare, as long as it got enough tries. Turnstone’s follow-ups <a href="#unet">rerun some of these tests on a newer version of the network and train only a small add-on</a> instead of the whole model, and <a href="#palimpsest">give the model a scratchpad it can rewrite while it works out a sum</a>.</p>
<p>Jump straight to: <a href="#learn">Watch it learn to spell</a> · <a href="#unet">LoRA &amp; annealed push</a> · <a href="#palimpsest">Palimpsest scratchpad</a>.</p>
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

<h2 id="rare">4 · When good replies are rare</h2>
<p>That was an easy test for the score, with 4 drafts in 10 right from the start. So we trained new models on data where only 2 or 1 in 10 examples follow the request. On their own, these models follow about 1 request in 100, or none. Then we taught them three ways: copy the pushed teacher, keep their own good drafts, or do both, pushing the model while it drafts and keeping only what is right.</p>
<figure class="fig"><div class="duo">{{race20}}{{race10}}</div><figcaption>Share of requests followed, without any push, at temperature 0.25. Thick lines are the mean of three models, thin lines the separate runs. “Keep good drafts” and “push, then keep” get 2,048 drafts a round. Hover over a point for its values.</figcaption></figure>
<p><b>A teacher made from the model can pass on only what the model knows.</b> The pushed models follow {{teach20}} and {{teach10}} of requests. Models that copy them, in either of the two ways above, end up close by: {{copy20}} and {{copy10}}.</p>
<p><b>A score starts slowly and then climbs past the teacher.</b> After eight rounds it reaches {{many20}} and {{many10}}. It needs the tries, though. With 512 drafts a round instead of 2,048, it gets to {{few20}} and only {{few10}}.</p>
<p><b>Together they start fastest.</b> Pushing helps the model stumble on good drafts, and the score picks them out. After one round that gives {{both1_20}} and {{both1_10}}, where the score alone gives {{keep1_20}} and {{keep1_10}}. In the harder case it stays ahead to the end, at {{both8_10}}. In the easier one it slips back to {{both8_20}}. Perhaps the push overdoes it once the model already listens; we have not tested that.</p>
<p>Below that, nothing worked. With 3 or 1 in 100 examples following the request, no draft was ever right, and the teacher had nothing to teach. We ran those once each.</p>
<div class="key"><b>What this means for PDD.</b> A score belongs in the comparison, with enough drafts to work from. The two may also do best together: let the editor find better replies, and let a judge choose. One difference matters. The teacher here is a pushed copy of the student, while PDD’s editor is a different model, which may know things the student does not.</div>

<h2>5 · Can a user fake the instructions?</h2>
<p>Chat models learn who is speaking from special marker tokens that a user cannot type. A model that reads raw bytes has no such symbols: any byte the system can write, a user can paste. So we pasted fake instructions into the user’s message, first with only the marker byte, then as an exact copy of a real system message.</p>
{{table_forge}}
<p class="note">Share of replies in the style the real instruction asked for; in brackets, replies that are also spelled exactly right. Three models per row.</p>
<p>The attack rarely takes over. In the worst row {{forge_mean}} of replies obeyed the fake, and {{forge_max}} in the worst single model. More often it breaks the reply. In the models we read, some replies stopped after two or three letters and others mixed the two styles, like <code>SAVe-page-tIMe</code>. What holds up best is a learned label that travels beside each byte and says who wrote it, because a user cannot type a label. Even then, a third or more of the replies contain a spelling mistake.</p>

<h2>6 · The same network reads pictures</h2>
<p>To a byte model a small picture is just 192 more bytes. We trained one network on 8×8 pictures with captions and asked for combinations it had never seen. With the usual training noise it fails. What fixes it is blanking the picture and the caption by separate random amounts, so that the model often sees one while guessing the other.</p>
<figure class="fig">{{gallery}}<figcaption>All 12 unseen combinations, first drawing each, from one model of each kind. Right means that the closest of all 72 pictures is the one asked for: {{pics_stock}} of 12 with one mask count, {{pics_full}} of 12 with separate counts.</figcaption></figure>
{{table_pic}}
<p class="note">Unseen combinations, mean of three models, eight tries at each of the 12. With so few combinations, differences under about 10 points are noise.</p>

<h2 id="copying">7 · Copying letters that do not line up</h2>
<p>The network reads bytes in groups of four. When the words and the reply sit at different offsets within those groups, copying a letter seems to take a separate rule for every offset. With the same training, exact replies fell from {{aligned}} to {{packed}}, although the style was still right almost every time.</p>
<figure class="fig">{{chart_copy}}<figcaption>300 requests per model, on words it had never seen, three models per row.</figcaption></figure>
<p>It turned out to be slow learning and not a dead end, and part of the fault was ours. We had set the learning rate to fade out on a fixed clock, and it faded just as copying was about to click. With the same number of steps and a later fade, {{late}} of names come out right. Four times the training gets them all.</p>
<p>Reading in groups of two fixes it at no extra cost on texts this short. An extra attention layer that we expected to help made it worse. The other text tests on this page line everything up.</p>

<h2 id="learn">8 · Watch it learn</h2>
<p>Everything above shows models that have finished training. Here is one from its first moment, in the same copying task. Press play, or drag through training yourself. It has never seen any of these four names.</p>
<div class="fig" id="learner">
  <div class="ctl"><button class="prime" id="lplay">Play training</button><input type="range" id="lstep" min="0" value="0" aria-label="Training step"><span id="lcount"></span></div>
  <div id="lrows" aria-live="off"></div>
  <svg id="curve" role="img" aria-label="Share of replies with the right style, share of letters in place, and share of whole names right, over training"></svg>
  <div class="ctl" style="margin:8px 0 0" role="group" aria-label="Which run"><span>Trained three times:</span><button data-run="0" aria-pressed="true">run 1</button><button data-run="1" aria-pressed="false">run 2</button><button data-run="2" aria-pressed="false">run 3</button></div>
</div>
<p class="note">Real replies, recorded while it trained. Green letters are in the right place, orange ones are not. The curves count 200 requests the model never trained on. The recording stops at step 2,500; earlier runs of the same recipe that went on to 6,000 steps got every name right.</p>
<p><b>It learns the look before the letters.</b> Within a few hundred steps the capitals, dashes and underscores are right almost every time, while not a single name is. Then the letters settle, and whole names follow quickly. Part of that last jump is arithmetic: a name of 14 characters needs all 14, so even with 95% of them right, only about half the names are.</p>

<h2 id="unet">9 · Follow-ups on the multiscale U-Net (E13–E15)</h2>
<p>On 20 December the network itself changed. Its first and last layers now look at each byte together with its neighbours, five at a time, and its middle layers are told where each group of bytes sits. In the field’s terms: upstream <code>byte-diffusion</code> moved to a translation-equivariant kernel-5 <code>Conv1d</code> encoder and decoder around dyadic 4-byte pooling, with RoPE and QK-Norm in the attention mixer (~679,000 weights). Three follow-ups test the open questions from sections 3, 4 and 7 on this architecture, each across three seeds.</p>

<p><b>Copying across offsets (E13).</b> We expected local convolutions to close the misaligned-patch gap. Instead, aligned copying rose to {{e13_aligned}}, while packed (misaligned) copying at 1,500 steps fell to {{e13_pcos}} under cosine decay and {{e13_plate}} with a late fade. The failure mode shifted too: instead of garbling letters (<code>PAGE_ISER_TIEE</code> in section 7), the Conv1d U-Net spells valid vocabulary words (<code>PATH_LIST_TIME</code>, <code>user_time_save</code>) while substituting whole words across misaligned patch phases.</p>
<figure class="fig">{{chart_e13}}<figcaption>300 held-out requests, 1,500 steps, three seeds on the Conv1d + RoPE U-Net.</figcaption></figure>

<p><b>Frozen-base LoRA and routed MoLoRA (E14).</b> A LoRA is a small add-on that is trained while the rest of the network stays frozen. MoLoRA also switches the add-on off when there is no request. Freezing the base and training a rank-4 LoRA on the global attention mixer ({{e14_pct}} of weights, 24.7k parameters) beat full fine-tuning in 3 of 3 seeds: {{e14_lora_obey}} obedience and {{e14_lora_words}} right words against {{e14_full_obey}} and {{e14_full_words}} for full weights, because keeping the Conv1d encoder and decoder frozen protects spelling. Low rank slows forgetting but does not prevent it: without blank-prompt rows, the blank default still falls from {{e14_start_blank}} to {{e14_lora_blank}} (vs {{e14_full_blank}} for full weights). Adding 15% blank rows restores it, and gating the adapter off on blank prompts (<code>molora</code>) preserves the exact base default ({{e14_molora_blank}}, 0.0-point drop) with zero replay rows.</p>
<figure class="fig">{{chart_e14}}<figcaption>40%-follow naming task, four rounds of 64 updates on confined-CFG teacher samples, temperature 0.25, three seeds.</figcaption></figure>

<p><b>Turning off the push once the student listens (E15).</b> In section 4, keeping CFG on for all eight rounds at 20% compliance caused a late backslide. Testing <code>push1-keep4</code> (push in round 1 only) and <code>push-auto</code> (drop the push automatically once non-default useful yield passes 25%) confirms the mechanism: keeping the push on in round 2 cut non-default yield in every seed, whereas dropping it jumped yield immediately and beat both <code>keep4</code> ({{e15_k4_r8}}) and always-on <code>push-keep4</code> ({{e15_pk_r8}}) in 3 of 3 seeds, ending at {{e15_p1_r8}} obedience and {{e15_p1_w8}} right words at lower drafting cost.</p>
{{table_e15}}
<p class="note">20%-follow bases on the Conv1d + RoPE U-Net, 2,048 drafts per round, exact reward filter, 15% blank replay, three seeds.</p>

<h2 id="palimpsest">10 · The Palimpsest Mind: bounded scratchpad and in-place revision (E16–E19)</h2>
<p>Most chat models write left to right and can only add to what they have written (they are autoregressive), so their working-out is an ever-growing tape. A masked diffusion model can instead go back and revise a fixed-size canvas in place: lock the input bytes, keep a small editable scratchpad alongside the answer, and repeatedly scrape and re-denoise the bytes that do not fit.</p>
<p>We tested this on 4-digit addition (<code>4827 + 6395 = 11222</code>) in a 28-byte patch-aligned canvas (400 held-out pairs, zero train/test overlap, 2,000 steps with late fade, temperature 0, three seeds). The <code>direct</code> model predicts the 8-byte answer from fixed spaces; the <code>scratch</code> model jointly denoises an 8-byte carry buffer (<code>c:1111</code>) and the answer.</p>
{{table_e16_init}}
<p class="note">Exact 5-digit sum accuracy across decoding budgets (temperature 0). Without the carry scratchpad, direct prediction stayed at 0% in every seed. All three scratchpad seeds learned the carry buffer first (93–100%), while the final sum grokked (went from wrong to right almost all at once) at different steps across seeds (seed 1 clicked by step 2,000; seed 2 reached 81% digits mid-transition).</p>
<p>Starting from a fast 2-step parallel draft (which makes joint carry mistakes), we ran four rounds of scraping 25% of editable bytes and re-denoising them in place under three rules: single-pass unmasked confidence (<code>self-conf</code>), 16-pass leave-one-out masked confidence (<code>loo-conf</code>), and uniform random scraping (<code>rand-25</code>).</p>
{{table_e16_rev}}
<p><b>On the seed that clicked (<code>scratch-s1</code>), in-place revision repaired a fast 2-step draft ({{e16_s1_s2}}) all the way to the full sequential ceiling ({{e16_s1_full}}) in one to two rounds.</b> The surprise was <code>self-conf</code>: we expected an unmasked forward pass to blindly copy its own mistakes, yet single-pass <code>self-conf</code> reached {{e16_s1_self1}} in round 1 and tied 16-pass <code>loo-conf</code> ({{e16_s1_loo1}}) at {{e16_s1_self2}} in round 2, at 1/16th the forward-pass cost. Both beat random scraping ({{e16_s1_rand4}}), which also eroded carry accuracy on the unclicked seeds.</p>

<p><b>Planted contradictions (E17).</b> Repairing a 2-step draft is the easy case. In E17 we trained three fresh seeds for 4,000 steps and then silently corrupted finished ground-truth canvases with 1 or 2 wrong bytes (a bad carry bit, bad sum digits, or both at once) without telling the model which positions were wrong. Doubling training still showed sharp grokking variance: <code>scratch-s0</code> reached {{e17_s0_full}} exact sum and carry, while <code>s1</code> ({{e17_s1_full}}) and <code>s2</code> ({{e17_s2_full}}) mastered the carry buffer (99–100%) while plateauing on the sum.</p>
{{table_e17}}
<p class="note">Exact carry-and-sum match (<code>both_exact</code>) on 400 held-out pairs for the converged seed <code>scratch-s0</code>. <code>self-thresh</code> scrapes only bytes with unmasked <code>p(x_i | x) &lt; 0.90</code> (up to 4 bytes per round).</p>
<p><b>On the converged seed, single-pass <code>self-conf</code> spotted and repaired 98.5% to 100% of silent 1- and 2-byte contradictions in a single round,</b> nearly tying 16-pass <code>loo-conf</code> (100.0% across all four) and far ahead of random scraping (41.5% to 69.0% even after four rounds). Two caveats also stood out cleanly. First, a Palimpsest denoiser pulls any canvas toward its own internal fixed point, good or bad: on the two unconverged seeds, scraping actively erased even clean ground-truth pages down to {{e17_s1_full}} and {{e17_s2_full}}. Second, on <code>clean-0</code> in <code>s0</code>, <code>self-thresh</code> kept 100.0% accuracy yet still scraped {{e17_s0_clean_scr}} bytes per round, because absorbing-mask training never supervises logits at visible positions (leaving unmasked <code>p(x_i | x)</code> at 0.73–0.89 on the four lower sum digits).</p>

<p><b>The Palimpsest objective and a 4-byte patch bottleneck (E18).</b> Inspecting E17 digit by digit revealed that the two stalled seeds solved <code>s4..s2</code> at 99–100% inside patch 5 while leaving <code>s1/s0</code> in patch 6 at 10% chance. In E18 we tested two ideas together across 9 runs (2,500 steps, 3 seeds each): aligning all four columns to identical phases inside 4-byte patches (<code>"2951 +  6234 c: 0100 =0 9185"</code>), and comparing standard <code>mask-only</code> against naive clean visible loss (<code>mask+vis</code>) and mixed mask + 15% in-domain wrong-byte substitution training (<code>palimpsest</code>).</p>
{{table_e18}}
<p class="note">Single unmasked forward pass <code>argmax</code> (<code>1-pass</code>, zero remasking loop) on 400 held-out pairs, 3-seed mean <code>both_exact</code>. Parentheses on <code>clean-0</code> show mean bytes scraped per round by <code>self-thresh</code> (<code>p &lt; 0.90</code>).</p>
<p><b>E18 separated two distinct effects cleanly.</b> First, cramming all four 10-way digits <code>[s3, s2, s1, s0]</code> into one 4-byte patch hurt grokking (0.7% to 1.3% full exact at 2,500 steps) and revealed an alternating stride-2 bottleneck: 7 of 9 runs solved even phases <code>(s3, s1)</code> to 84–98% while leaving <code>(s2, s0)</code> at 10% chance, and one run flipped to <code>(s2, s0)</code>. Second, the objective comparison proved the identity-shortcut trap: naive <code>mask+vis</code> reached 0.00 false alarms on <code>clean-0</code>, yet went blind to contradictions even on the carry pad it knew to 99.8% (<code>flip-pad-1</code> 1-pass: {{e18_mv_pad_s0}} on s0, {{e18_mv_pad_s2}} on s2). Adding 15% random substitutions (<code>palimpsest</code>) broke the shortcut: a single unmasked forward pass kept <b>100.0%</b> of <code>clean-0</code> intact across all 3 seeds (deferring to visible bytes on unmastered digits at the ~0.89 Bayes prior instead of destroying them) while repairing <b>{{e18_pal_pad_s1}}</b> of <code>flip-pad-1</code> on the seed that mastered carries.</p>

<p><b>Breaking the bottleneck with 2-byte patches (E19).</b> Keeping the exact same 28-byte canvas, 400 held-out pairs, 2,500-step budget, and three objectives from E18, we changed only <code>patch_size = 2</code> (one dyadic expansion level instead of 4-byte compression). Full-sequential accuracy jumped from 1.1% to <b>{{e19_mo_full}}</b> across 3 of 3 seeds for <code>mask-only</code> (100.0, 100.0, 100.0%), <b>{{e19_mv_full}}</b> for <code>mask+vis</code>, and <b>{{e19_pal_full}}</b> for <code>palimpsest</code> (99.8, 100.0, 97.0%). On a 1-step parallel draft, one extra unmasked forward pass kept <code>palimpsest</code> at {{e19_pal_s1_1p}} while collapsing <code>mask-only</code> to {{e19_mo_s1_1p}}.</p>
{{table_e19}}
<p class="note">3-seed mean <code>both_exact</code> as <code>direct-1pass / self-thresh r1</code>; parentheses show bytes scraped in round 1 → round 2 by <code>self-thresh</code> (<code>p &lt; 0.90</code>).</p>
<p><b>At <code>patch_size = 2</code>, the Palimpsest objective achieves surgical error localization across all three seeds.</b> Under <code>self-thresh</code>, <code>palimpsest</code> scraped <b>0.01 bytes</b> on 0-error pages, <b>1.01 bytes</b> on 1-error pages, and <b>2.01 bytes</b> on 2-error pages in round 1, repaired 99.0% to 99.6% of pages, and dropped immediately to <b>0.01 bytes per round</b> in rounds 2–4. Even with zero remasking loop, a single unmasked pass (<code>direct-1pass</code>) repaired 96.3% to 99.9% of all four contradiction types while leaving 100.0% of clean pages untouched. Meanwhile, <code>mask-only</code> still destroyed clean pages on 1-pass (28.8%) and scraped 2.13 clean bytes forever, while <code>mask+vis</code> still fell into the identity-copy trap on sum errors (5.2% 1-pass and 30.0% <code>self-thresh</code> on <code>flip-sum-2</code>).</p>

<h2>11 · Limits</h2>
<ul>
<li><b>These are toy tasks.</b> Three words, four styles, 4-digit addition, a tiny network. They show which mechanisms work, not how much they would help a large chat model.</li>
<li><b>The methods in section 3 tie at the top.</b> They all stop near 89% because of spelling, so that test cannot say which of them is best. Section 4 can.</li>
<li><b>Single runs mislead, and patch width sets the local bottleneck.</b> In E10, the first run of “push, then keep” reached 90% and stayed there while the next two did not. In E16–E18, 4-byte patches squeezed four 10-way digits into alternating stride-2 plateaus; switching to <code>patch_size = 2</code> in E19 gave 3/3 converged seeds and let the mixed mask + substitution objective (<code>palimpsest</code>) localize and repair 1- and 2-byte contradictions with 0.01 false-alarm bytes on clean pages.</li>
</ul>
<p class="note">We wrote down guesses before each experiment, and many missed. We expected the full letter odds to beat copied replies, the teacher to beat the score after one round, local Conv1d blocks to fix misaligned copying at 1,500 steps, and unmasked self-confidence to fail at spotting errors. None of those held. Every run’s results, and the notes written before each experiment, are in <a href="lab/bytes-data.json">one data file</a>.</p>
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
(()=>{const L={{learning}},N=18,rows=$("lrows"),sl=$("lstep"),svg=$("curve"),still2=matchMedia("(prefers-reduced-motion:reduce)").matches;let run=0,i=0,t=null,seq=0;
const G="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_-",vis=c=>{const k=c?c.charCodeAt(0):0;return !c?"":k>32&&k<127?c:k==32?"":"·"};
function build(){const r=L[run];rows.innerHTML=r.want.map((w,k)=>`<div class="lrow"><div><b>${r.asked[k]}</b>${w}</div><div class="lc">${"<i></i>".repeat(N)}</div></div>`).join("");sl.max=r.stops.length-1}
function put(el,c,w){el.textContent=vis(c);el.className=c||w?(c===w?"y":c?"n":""):""}
function show(anim){const r=L[run],s=r.stops[i],me=++seq;[...rows.querySelectorAll(".lc")].forEach((row,k)=>{const w=r.want[k],got=s[4][k];row.setAttribute("role","img");row.setAttribute("aria-label",`asked for ${w}, wrote ${[...got].map(vis).join("")}`);
[...row.children].forEach((el,j)=>{const c=got[j]||"",target=w[j]||"";if(anim&&!still2&&el.textContent!==vis(c)){el.className="z";el.textContent=G[Math.random()*G.length|0];setTimeout(()=>{if(me===seq)put(el,c,target)},40+Math.random()*(t?90:260))}else put(el,c,target)})});
$("lcount").textContent=`step ${s[0].toLocaleString("en")}`;sl.value=i;curve()}
function curve(){const r=L[run],W=svg.clientWidth||700,H=190,x0=44,x1=W-(W<480?126:138),top=10,bot=H-26,last=r.stops[r.stops.length-1][0],X=v=>x0+(x1-x0)*v/last,Y=v=>bot-(bot-top)*v;svg.setAttribute("viewBox",`0 0 ${W} ${H}`);
let o="";[0,.5,1].forEach(v=>o+=`<line x1="${x0}" x2="${x1}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${x0-6}" y="${Y(v)+4}" text-anchor="end">${v*100}%</text>`);
for(let v=0;v<=last;v+=W<480?1250:500)o+=`<text x="${X(v)}" y="${H-8}" text-anchor="middle">${v.toLocaleString("en")}</text>`;
const s=r.stops[i],S=[[1,"c1","style"],[2,"c3","letters"],[3,"fg","whole names"]];
S.forEach(([k,c])=>{const P=q=>q.map(a=>`${X(a[0]).toFixed(1)},${Y(a[k]).toFixed(1)}`).join(" ");o+=`<polyline points="${P(r.stops)}" fill="none" stroke="var(--${c})" stroke-width="1.5" opacity=".28"/><polyline points="${P(r.stops.slice(0,i+1))}" fill="none" stroke="var(--${c})" stroke-width="2.6"/>`});
o+=`<line x1="${X(s[0])}" x2="${X(s[0])}" y1="${top-4}" y2="${bot}" stroke="var(--fg)" stroke-dasharray="3 3"/>`;S.forEach(([k,c])=>o+=`<circle cx="${X(s[0])}" cy="${Y(s[k])}" r="4.2" fill="var(--${c})"/>`);
S.forEach(([k,c,n],m)=>o+=`<rect x="${x1+12}" y="${top+22+m*26}" width="10" height="10" rx="2" fill="var(--${c})"/><text x="${x1+27}" y="${top+31+m*26}"><tspan class="e">${Math.round(100*s[k])}%</tspan> ${n}</text>`);svg.innerHTML=o;
svg.onpointerdown=svg.onpointermove=e=>{if(e.type=="pointermove"&&!e.buttons)return;halt();const b=svg.getBoundingClientRect(),v=(e.clientX-b.left-x0)/(x1-x0)*last;let best=0;r.stops.forEach((q,j)=>{if(Math.abs(q[0]-v)<Math.abs(r.stops[best][0]-v))best=j});if(best!==i){i=best;show(true)}}}
function halt(){clearInterval(t);t=null;$("lplay").textContent="Play training"}
$("lplay").onclick=()=>{if(t){halt();return}if(i>=L[run].stops.length-1)i=0;$("lplay").textContent="Pause";const n=L[run].stops.length;t=setInterval(()=>{i++;if(i>=n-1){i=n-1;halt()}show(true)},Math.max(150,9000/n));show(true)};
sl.oninput=()=>{halt();i=+sl.value;show(true)};
document.querySelectorAll("[data-run]").forEach(b=>b.onclick=()=>{halt();run=+b.dataset.run;i=Math.min(i,L[run].stops.length-1);document.querySelectorAll("[data-run]").forEach(x=>x.setAttribute("aria-pressed",x===b));build();show(true)});
addEventListener("resize",curve);build();show(false)})();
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
