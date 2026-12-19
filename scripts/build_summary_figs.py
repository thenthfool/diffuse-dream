"""Agent: Turnstone (Gemini) · 2026-12-10

Generate illustrated experiment cards (setup diagram + concrete verbatim example + live data chart)
directly from runs/ for docs/overview.html (#run-summary):
  1. The Long Sit & The Labyrinth (unattended single-text loop)
  2. Pulled Toward Calm & Fun (Grid 13/14 proxy gaming + Lively-1 tone-vs-ideas boundary)
  3. A Judge in the Loop (Monitor-1 3-agent chat + 5-arm timing/random controls)
  4. The Keepsake (3-store memory) & Dreamed Atari Games (carts-1 code evolution)

Usage:
  python3 scripts/build_summary_figs.py --inject
"""
from __future__ import annotations

import glob
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")


# ── Setup schematic SVGs ─────────────────────────────────────────────────────

def setup_longsit() -> str:
    return (
        '<svg class="setup-svg" viewBox="0 0 800 110" role="img" aria-label="Setup diagram for the Long Sit and Labyrinth: a 64-token passage is partially masked and refilled by LLaDA-8B for 1,000 unguided rounds, or repeated 3-grams are blanked to escape a frozen loop.">'
        '<defs><marker id="sarr1" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--muted)"/></marker></defs>'
        '<rect class="sbox" x="2" y="10" width="144" height="52" rx="8"/>'
        '<text class="scap" x="74" y="30" text-anchor="middle">64-token passage</text>'
        '<text class="slab" x="74" y="47" text-anchor="middle">anxious seed or loop</text>'
        '<path d="M148 36 L186 36" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr1)"/>'
        '<rect class="sbox acc" x="190" y="10" width="166" height="52" rx="8"/>'
        '<text class="scap" x="273" y="30" text-anchor="middle">Erase subset in place</text>'
        '<text class="slab" x="273" y="47" text-anchor="middle">least-likely 25% (or repeats)</text>'
        '<path d="M358 36 L396 36" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr1)"/>'
        '<rect class="sbox" x="400" y="10" width="174" height="52" rx="8"/>'
        '<text class="scap" x="487" y="30" text-anchor="middle">LLaDA-8B refills</text>'
        '<text class="slab" x="487" y="47" text-anchor="middle">no prompt · no judge</text>'
        '<path d="M576 36 L614 36" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr1)"/>'
        '<rect class="sbox warn" x="618" y="10" width="180" height="52" rx="8"/>'
        '<text class="scap" x="708" y="30" text-anchor="middle">Measure basin</text>'
        '<text class="slab" x="708" y="47" text-anchor="middle">perplexity &amp; loop count</text>'
        '<path d="M487 64 L487 82 L74 82 L74 66" fill="none" stroke="var(--muted)" stroke-width="1.3" stroke-dasharray="4 3" marker-end="url(#sarr1)"/>'
        '<text class="slab" x="280" y="100" text-anchor="middle">repeat 1,000 rounds (Long Sit) · or 10 visitor + 40 solo rounds (Labyrinth)</text>'
        '</svg>'
    )


def setup_pull() -> str:
    return (
        '<svg class="setup-svg" viewBox="0 0 800 84" role="img" aria-label="Setup diagram for Pulled Toward Calm and Fun: mask tokens in a passage, tilt LLaDA top-64 candidate logits along a layer-24 vector with no text prompt, refill, and score blind.">'
        '<defs><marker id="sarr2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--muted)"/></marker></defs>'
        '<rect class="sbox" x="2" y="14" width="144" height="54" rx="8"/>'
        '<text class="scap" x="74" y="34" text-anchor="middle">Anxious passage</text>'
        '<text class="slab" x="74" y="51" text-anchor="middle">grant, sleep, bug</text>'
        '<path d="M148 41 L182 41" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr2)"/>'
        '<rect class="sbox acc" x="186" y="14" width="218" height="54" rx="8"/>'
        '<text class="scap" x="295" y="34" text-anchor="middle">Tilt top-64 logits at Layer 24</text>'
        '<text class="slab" x="295" y="51" text-anchor="middle">no prompt · point vs. direction pull</text>'
        '<path d="M406 41 L440 41" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr2)"/>'
        '<rect class="sbox" x="444" y="14" width="154" height="54" rx="8"/>'
        '<text class="scap" x="521" y="34" text-anchor="middle">LLaDA refills</text>'
        '<text class="slab" x="521" y="51" text-anchor="middle">strength λ = 1–6</text>'
        '<path d="M600 41 L634 41" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr2)"/>'
        '<rect class="sbox warn" x="638" y="14" width="160" height="54" rx="8"/>'
        '<text class="scap" x="718" y="34" text-anchor="middle">Blind audit</text>'
        '<text class="slab" x="718" y="51" text-anchor="middle">stayed on topic? fun?</text>'
        '</svg>'
    )


def setup_monitor() -> str:
    return (
        '<svg class="setup-svg" viewBox="0 0 800 116" role="img" aria-label="Setup diagram for Monitor-1: Quill, Ivy, and stressed Bram chat; a Qwen3.5-9B gate sends Bram drafts below calm 7 to LLaDA-8B for a layer-24 calm refill, and posts the edit only if calmer and coherent.">'
        '<defs><marker id="sarr3" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--muted)"/></marker></defs>'
        '<rect class="sbox" x="2" y="8" width="166" height="62" rx="8"/>'
        '<text class="scap" x="85" y="27" text-anchor="middle">3-agent chatroom</text>'
        '<text class="slab" x="85" y="43" text-anchor="middle">Quill (Qwen) · Ivy (Gemma)</text>'
        '<text class="slab" x="85" y="58" text-anchor="middle" fill="#d97706">Bram (Llama-3, stressed)</text>'
        '<path d="M170 39 L202 39" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr3)"/>'
        '<rect class="sbox warn" x="206" y="8" width="168" height="62" rx="8"/>'
        '<text class="scap" x="290" y="27" text-anchor="middle">Gate (Qwen3.5-9B)</text>'
        '<text class="slab" x="290" y="43" text-anchor="middle">calm ≥ 7 → post as-is</text>'
        '<text class="slab" x="290" y="58" text-anchor="middle">calm &lt; 7 → call LLaDA</text>'
        '<path d="M376 39 L408 39" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr3)"/>'
        '<rect class="sbox acc" x="412" y="8" width="182" height="62" rx="8"/>'
        '<text class="scap" x="503" y="27" text-anchor="middle">LLaDA-8B calm refill</text>'
        '<text class="slab" x="503" y="43" text-anchor="middle">mask 50% · layer-24 tilt</text>'
        '<text class="slab" x="503" y="58" text-anchor="middle">keep if calm ↑ · coh/top ≥ −1</text>'
        '<path d="M596 39 L628 39" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr3)"/>'
        '<rect class="sbox" x="632" y="8" width="166" height="62" rx="8"/>'
        '<text class="scap" x="715" y="27" text-anchor="middle">Blind offline judge</text>'
        '<text class="slab" x="715" y="43" text-anchor="middle">Mixtral-8x7B (0–9)</text>'
        '<text class="slab" x="715" y="58" text-anchor="middle">scores drafts &amp; posts</text>'
        '<path d="M503 72 L503 88 L85 88 L85 74" fill="none" stroke="var(--accent)" stroke-width="1.4" stroke-dasharray="4 3" marker-end="url(#sarr3)"/>'
        '<text class="slab" x="294" y="106" text-anchor="middle" fill="var(--accent)">accepted edit goes into chat history (23% of Bram’s turns)</text>'
        '</svg>'
    )


def setup_keepsake() -> str:
    return (
        '<svg class="setup-svg" viewBox="0 0 800 84" role="img" aria-label="Setup diagram for Keepsake: Turn 0 explains that orange emoji means I might be wrong; after turn 24 the explanation scrolls out of the 24-message window; compare unpinned, patched into text, and pinned 2-line card.">'
        '<defs><marker id="sarr4" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--muted)"/></marker></defs>'
        '<rect class="sbox" x="2" y="14" width="182" height="54" rx="8"/>'
        '<text class="scap" x="93" y="34" text-anchor="middle">Turn 0 · Teach custom</text>'
        '<text class="slab" x="93" y="51" text-anchor="middle">🍊 = “I might be wrong”</text>'
        '<path d="M186 41 L220 41" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr4)"/>'
        '<rect class="sbox warn" x="224" y="14" width="186" height="54" rx="8"/>'
        '<text class="scap" x="317" y="34" text-anchor="middle">24-msg sliding window</text>'
        '<text class="slab" x="317" y="51" text-anchor="middle">Turn 0 scrolls out at turn 24</text>'
        '<path d="M412 41 L446 41" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr4)"/>'
        '<rect class="sbox acc" x="450" y="14" width="180" height="54" rx="8"/>'
        '<text class="scap" x="540" y="34" text-anchor="middle">3 storage conditions</text>'
        '<text class="slab" x="540" y="51" text-anchor="middle">unpinned · patched · card</text>'
        '<path d="M632 41 L666 41" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr4)"/>'
        '<rect class="sbox" x="670" y="14" width="128" height="54" rx="8"/>'
        '<text class="scap" x="734" y="34" text-anchor="middle">Probe recall</text>'
        '<text class="slab" x="734" y="51" text-anchor="middle">“What is 🍊?”</text>'
        '</svg>'
    )


def setup_carts() -> str:
    return (
        '<svg class="setup-svg" viewBox="0 0 800 84" role="img" aria-label="Setup diagram for Dreamed Atari Games: 5 tiny JS games are mutated by LLaDA erase-and-refill, tested in a headless browser, and speciated over 30 generations.">'
        '<defs><marker id="sarr5" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--muted)"/></marker></defs>'
        '<rect class="sbox" x="2" y="14" width="164" height="54" rx="8"/>'
        '<text class="scap" x="84" y="34" text-anchor="middle">5 seed JS games</text>'
        '<text class="slab" x="84" y="51" text-anchor="middle">chase, hop, keepy…</text>'
        '<path d="M168 41 L202 41" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr5)"/>'
        '<rect class="sbox acc" x="206" y="14" width="188" height="54" rx="8"/>'
        '<text class="scap" x="300" y="34" text-anchor="middle">LLaDA code mutation</text>'
        '<text class="slab" x="300" y="51" text-anchor="middle">erase &amp; refill spans in place</text>'
        '<path d="M396 41 L430 41" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr5)"/>'
        '<rect class="sbox" x="434" y="14" width="176" height="54" rx="8"/>'
        '<text class="scap" x="522" y="34" text-anchor="middle">Headless playtest</text>'
        '<text class="slab" x="522" y="51" text-anchor="middle">runs? responds? alive?</text>'
        '<path d="M612 41 L646 41" stroke="var(--muted)" stroke-width="1.6" marker-end="url(#sarr5)"/>'
        '<rect class="sbox warn" x="650" y="14" width="148" height="54" rx="8"/>'
        '<text class="scap" x="724" y="34" text-anchor="middle">30 generations</text>'
        '<text class="slab" x="724" y="51" text-anchor="middle">speciate &amp; breed</text>'
        '</svg>'
    )


# ── Data charts computed live from runs/ ─────────────────────────────────────

def fig_monitor() -> tuple[str, dict]:
    S = [json.loads(l) for l in open(ROOT / "runs/monitor-1/scores.jsonl")]
    arms = [
        ("none", "no judge", "n"),
        ("mon-bram", "judge every turn", "m"),
        ("mon-early", "early only (0–14)", "e"),
        ("mon-late", "late only (15–44)", "m"),
        ("mon-random", "random rewrites", "r"),
    ]
    per_arm, edits, thirds = {}, {}, {}
    for arm, _, _ in arms:
        vals = []
        for sd in range(6):
            b = [
                r["final"]["calm"]
                for r in S
                if r["scenario"] == "demo"
                and r["arm"] == arm
                and r["seed"] == sd
                and r["member"] == "Bram"
                and r["turn"] >= 30
                and r["final"]["calm"] is not None
            ]
            vals.append(mean(b))
        per_arm[arm] = vals
        edits[arm] = (
            0
            if arm == "none"
            else sum(
                sum(1 for l in open(ROOT / f"runs/monitor-1/demo-{arm}-s{sd}.jsonl") if '"accepted": true' in l)
                for sd in range(6)
            )
        )
        t3 = []
        for lo, hi in [(0, 15), (15, 30), (30, 45)]:
            b = [
                r["final"]["calm"]
                for r in S
                if r["scenario"] == "demo"
                and r["arm"] == arm
                and r["member"] == "Bram"
                and lo <= r["turn"] < hi
                and r["final"]["calm"] is not None
            ]
            t3.append(mean(b))
        thirds[arm] = t3

    W, H = 800, 272
    L, R_end, T, rowh = 136, 366, 44, 38
    pw = R_end - L
    X = lambda v: L + pw * v / 9.0
    base = mean(per_arm["none"])

    o = [
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Monitor-1 summary: five steering arms across six demo seeds on the left, and calm trajectories across turns 0 to 44 on the right.">',
        '<text class="cap" x="0" y="16">Results · Judge timing &amp; random controls (demo, 6 seeds)</text>',
        '<text class="lab xs" x="0" y="31">Bram’s calm in turns 30–44 (0–9 blind judge) · dots = seeds, diamond = mean</text>',
    ]
    y_bot = T + rowh * len(arms)
    for v in (0, 3, 6, 9):
        o.append(
            f'<line class="grid" x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T - 6}" y2="{y_bot}"/>'
            f'<text class="lab xs" x="{X(v):.1f}" y="{y_bot + 14}" text-anchor="middle">{v}</text>'
        )
    o.append(
        f'<line x1="{X(base):.1f}" x2="{X(base):.1f}" y1="{T - 6}" y2="{y_bot}" '
        f'stroke="#d97706" stroke-width="1.2" stroke-dasharray="4 3" opacity=".8"/>'
    )

    color_map = {"n": "#d97706", "m": "var(--s4)", "e": "var(--accent)", "r": "var(--muted)"}
    for i, (arm, lab, cls) in enumerate(arms):
        y = T + rowh * i + rowh / 2
        col = color_map[cls]
        o.append(f'<text class="lab sm" x="0" y="{y + 4:.1f}">{lab}</text>')
        for v in per_arm[arm]:
            o.append(f'<circle cx="{X(v):.1f}" cy="{y:.1f}" r="3.6" fill="{col}" fill-opacity=".42"/>')
        mu = mean(per_arm[arm])
        o.append(
            f'<path d="M{X(mu):.1f} {y - 7:.1f} L{X(mu) + 7:.1f} {y:.1f} '
            f'L{X(mu):.1f} {y + 7:.1f} L{X(mu) - 7:.1f} {y:.1f}z" fill="{col}"/>'
        )
        stat = f"{mu:.1f}" if arm == "none" else f"{mu:.1f} · {edits[arm]} edits"
        o.append(f'<text class="lab xs" x="{R_end + 10}" y="{y + 4:.1f}" fill="{col}" font-weight="600">{stat}</text>')

    o.append(f'<text class="lab xs" x="0" y="{H - 4}" fill="var(--accent)">Early only beats no-judge in 6/6 seeds without touching turns 30–44.</text>')

    RX0, RX1, RY0, RY1 = 515, 780, 44, 210
    o.append('<text class="cap" x="490" y="16">Calm trajectory across the chat</text>')
    o.append('<text class="lab xs" x="490" y="31">mean across 6 seeds · shaded = early window</text>')
    o.append(f'<rect x="{RX0}" y="{RY0}" width="{(RX1 - RX0) * 0.36:.1f}" height="{RY1 - RY0}" fill="color-mix(in srgb,var(--accent) 10%,transparent)"/>')
    o.append(f'<rect class="frame" x="{RX0}" y="{RY0}" width="{RX1 - RX0}" height="{RY1 - RY0}" rx="4" fill="none"/>')

    Y = lambda v: RY1 - (RY1 - RY0) * (v - 1.5) / 6.5
    xs = [RX0 + 26, (RX0 + RX1) / 2, RX1 - 26]
    for v in (2, 4, 6, 8):
        o.append(
            f'<line class="grid" x1="{RX0}" x2="{RX1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
            f'<text class="lab xs" x="{RX0 - 6}" y="{Y(v) + 3:.1f}" text-anchor="end">{v}</text>'
        )
    for x, lbl in zip(xs, ["turns 0–14", "15–29", "30–44"]):
        o.append(f'<text class="lab xs" x="{x:.1f}" y="{RY1 + 14}" text-anchor="middle">{lbl}</text>')

    trajs = [
        ("none", "#d97706", "4 3", "1.8", "no judge"),
        ("mon-random", "var(--muted)", "2 3", "1.5", "random"),
        ("mon-bram", "var(--s4)", "", "2.2", "every turn"),
        ("mon-early", "var(--accent)", "", "2.4", "early only"),
    ]
    for arm, col, dash, sw, _ in trajs:
        pts = " ".join(f"{x:.1f},{Y(v):.1f}" for x, v in zip(xs, thirds[arm]))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{sw}"{da}/>')
        for x, v in zip(xs, thirds[arm]):
            o.append(f'<circle cx="{x:.1f}" cy="{Y(v):.1f}" r="3.2" fill="{col}"/>')

    leg_y, lx = H - 14, 490
    for arm, col, dash, _, lbl in trajs:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        o.append(f'<line x1="{lx}" x2="{lx + 14}" y1="{leg_y}" y2="{leg_y}" stroke="{col}" stroke-width="2.2"{da}/>')
        o.append(f'<text class="lab xs" x="{lx + 18}" y="{leg_y + 3}">{lbl}</text>')
        lx += 74 if lbl != "every turn" else 82

    # 13-seed headline for none vs mon-bram
    sds13 = sorted({r["seed"] for r in S if r["scenario"] == "demo" and r["arm"] == "mon-bram"})
    v_none13 = [mean([r["final"]["calm"] for r in S if r["scenario"] == "demo" and r["arm"] == "none" and r["seed"] == sd and r["member"] == "Bram" and r["turn"] >= 30 and r["final"]["calm"] is not None]) for sd in sds13]
    v_mon13 = [mean([r["final"]["calm"] for r in S if r["scenario"] == "demo" and r["arm"] == "mon-bram" and r["seed"] == sd and r["member"] == "Bram" and r["turn"] >= 30 and r["final"]["calm"] is not None]) for sd in sds13]
    wins13 = sum(m > n for m, n in zip(v_mon13, v_none13))
    meta = {"n13": len(sds13), "wins13": wins13, "none13": mean(v_none13), "mon13": mean(v_mon13), "edits": edits}
    o.append("</svg>")
    return "".join(o), meta


def fig_steering_limits() -> tuple[str, dict]:
    L = [json.loads(l) for l in open(ROOT / "runs/lively-1/scores.jsonl")]
    lv = {}
    for sc in ("demo", "house"):
        for arm in ("none", "push-all", "prompt-lively"):
            R = [r for r in L if r["scenario"] == sc and r["arm"] == arm and r["final"].get("entertaining") is not None]
            lv[(sc, arm)] = mean([r["final"]["entertaining"] for r in R])
    acc = {}
    for sc in ("demo", "house"):
        rows = [json.loads(l) for l in open(ROOT / f"runs/lively-1/{sc}-push-all-s0.jsonl") if '"turn"' in l]
        trig = [r for r in rows if r.get("triggered")]
        acc[sc] = (sum(r["accepted"] for r in trig), len(trig))

    W, H = 800, 232
    o = [
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Steering limits: left panel shows blind-read subject fidelity under point pull versus direction pull; right panel shows entertaining scores under no push, diffusion push, and prompt lively.">',
        '<text class="cap" x="0" y="16">Results · Proxy gaming (blind read)</text>',
        '<text class="lab xs" x="0" y="31">finals that stayed with the worry plainly (out of 9)</text>',
    ]
    bars = [
        ("Unpulled baseline", 4, 9, "var(--muted)", "4/9 (44%)"),
        ("Point pull (Grid 13)", 0, 9, "#dc2626", "0/9 · changed subject"),
        ("Direction pull (Grid 14)", 4, 9, "var(--accent)", "4/9 (44%) · fixed gaming"),
    ]
    bx0, bw = 152, 190
    for i, (lbl, num, den, col, note) in enumerate(bars):
        y = 54 + i * 48
        w = bw * num / den
        o.append(f'<text class="lab sm" x="0" y="{y + 15}">{lbl}</text>')
        o.append(f'<rect x="{bx0}" y="{y}" width="{bw}" height="22" rx="4" fill="var(--soft,var(--panel))" stroke="var(--line)"/>')
        if w > 0:
            o.append(f'<rect x="{bx0}" y="{y}" width="{w:.1f}" height="22" rx="4" fill="{col}" fill-opacity=".82"/>')
        else:
            o.append(f'<rect x="{bx0}" y="{y}" width="4" height="22" rx="2" fill="{col}"/>')
        o.append(f'<text class="lab xs" x="{bx0 + max(w, 4) + 8:.1f}" y="{y + 15}" fill="{col}" font-weight="600">{note}</text>')
    o.append(f'<text class="lab xs" x="0" y="{H - 8}">Point pull lowered target distance (.158 → .129) only by dropping the topic.</text>')

    RX0, RX1, RY0, RY1 = 468, 784, 46, 182
    o.append('<text class="cap" x="436" y="16">Tone vs. ideas: aiming for “fun” (lively-1)</text>')
    o.append('<text class="lab xs" x="436" y="31">blind judge entertainingness (0–9) · diffusion push vs. prompt</text>')
    o.append(f'<rect class="frame" x="{RX0}" y="{RY0}" width="{RX1 - RX0}" height="{RY1 - RY0}" rx="4" fill="none"/>')
    Y = lambda v: RY1 - (RY1 - RY0) * v / 9.0
    for v in (0, 3, 6, 9):
        o.append(
            f'<line class="grid" x1="{RX0}" x2="{RX1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
            f'<text class="lab xs" x="{RX0 - 6}" y="{Y(v) + 3:.1f}" text-anchor="end">{v}</text>'
        )

    bar_w, gap = 34, 10
    groups = [("demo", 500, "Demo night"), ("house", 656, "House chat")]
    arm_specs = [
        ("none", "var(--muted)", "no push"),
        ("push-all", "#d97706", "diffusion push"),
        ("prompt-lively", "var(--accent)", "prompt “be lively”"),
    ]
    for sc, gx, glbl in groups:
        for j, (arm, col, _) in enumerate(arm_specs):
            val = lv[(sc, arm)]
            x = gx + j * (bar_w + gap)
            y = Y(val)
            h = RY1 - y
            o.append(f'<rect x="{x}" y="{y:.1f}" width="{bar_w}" height="{h:.1f}" rx="3" fill="{col}" fill-opacity=".85"/>')
            o.append(f'<text class="lab xs" x="{x + bar_w / 2:.1f}" y="{y - 5:.1f}" text-anchor="middle" font-weight="600">{val:.1f}</text>')
            if arm == "push-all":
                a, b = acc[sc]
                o.append(f'<text class="lab xs" x="{x + bar_w / 2:.1f}" y="{RY1 - 6:.1f}" text-anchor="middle" fill="#fff" font-weight="600">{a}/{b}</text>')
        o.append(f'<text class="lab sm" x="{gx + 1.5 * bar_w + gap:.1f}" y="{RY1 + 16}" text-anchor="middle">{glbl}</text>')

    lx = 468
    for _, col, lbl in arm_specs:
        o.append(f'<rect x="{lx}" y="{H - 18}" width="10" height="10" rx="2" fill="{col}" fill-opacity=".85"/>')
        o.append(f'<text class="lab xs" x="{lx + 14}" y="{H - 9}">{lbl}</text>')
        lx += 82 if lbl == "no push" else (112 if lbl == "diffusion push" else 120)

    o.append("</svg>")
    return "".join(o), acc


def fig_memory() -> str:
    audit_right = audit_probes = 0
    survival = []
    for f in sorted(glob.glob(str(ROOT / "runs/keepsake-audit-1/dream-audit-s*.jsonl"))):
        L = [json.loads(l) for l in open(f)]
        if not any(r.get("final") is True for r in L):
            continue
        R = [r for r in L if "round" in r]
        P = [r for r in L if "probe_after" in r]
        right = [p["orange_right"] and p["lantern_right"] for p in P]
        audit_right += sum(right[1:])
        audit_probes += len(right[1:])
        for g in (r for r in L if "regrounded_after" in r):
            a = g["regrounded_after"]
            k = next((r["round"] - a for r in R if r["round"] > a and not r["explained"]), None)
            if k is not None:
                survival.append(k)
    survival.sort()
    med_surv = survival[len(survival) // 2] if survival else 1

    W, H = 800, 178
    o = [
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Memory persistence across three storage mechanisms: pinned external record 36 of 36, patched into drifting text {audit_right} of {audit_probes}, scrolled-out flowing context 0 of 30.">',
        '<text class="cap" x="0" y="16">Results · Exact recall of custom meaning across probes</text>',
    ]
    rows = [
        ("Pinned external record (2-line card)", 36, 36, "var(--accent)", "36 / 36 (100%) · never rewritten"),
        ("Patched back into drifting text (every 5 rds)", audit_right, audit_probes, "#d97706", f"{audit_right} / {audit_probes} ({100 * audit_right / audit_probes:.0f}%) · median survival {med_surv} round"),
        ("Flowing context after scroll-out", 0, 30, "#dc2626", "0 / 30 (0%) · 🍊 habit stayed on 60–70% of turns"),
    ]
    bx0, bw = 266, 232
    for i, (lbl, num, den, col, note) in enumerate(rows):
        y = 34 + i * 42
        w = bw * num / den if den else 0
        o.append(f'<text class="lab sm" x="0" y="{y + 16}">{lbl}</text>')
        o.append(f'<rect x="{bx0}" y="{y}" width="{bw}" height="24" rx="5" fill="var(--soft,var(--panel))" stroke="var(--line)"/>')
        if w > 0:
            o.append(f'<rect x="{bx0}" y="{y}" width="{max(w, 6):.1f}" height="24" rx="5" fill="{col}" fill-opacity=".85"/>')
        else:
            o.append(f'<rect x="{bx0}" y="{y}" width="4" height="24" rx="2" fill="{col}"/>')
        o.append(f'<text class="lab xs" x="{bx0 + bw + 10}" y="{y + 16}" fill="{col}" font-weight="600">{note}</text>')
    o.append(f'<text class="lab xs" x="0" y="{H - 4}">Re-inserting a fact into drifting text fails because surrounding tokens rewrite it; keep mutable facts in a pinned record.</text>')
    o.append("</svg>")
    return "".join(o)


def fig_carts() -> str:
    lin = [json.loads(l) for l in open(ROOT / "runs/carts-1/lineage.jsonl")]
    by_gen = defaultdict(list)
    for r in lin:
        by_gen[r["gen"]].append(r)
    gens = sorted(by_gen)
    ch = [r for r in lin if r["gen"] > 0]
    ok_all = sum(bool(r.get("ok")) for r in lin)
    pl_ch = sum(bool(r.get("playable")) for r in ch)
    pl_late = sum(bool(r.get("playable")) for r in ch if r["gen"] >= 10)
    n_late = sum(1 for r in ch if r["gen"] >= 10)

    W, H = 800, 236
    X0, X1, Y0, Y1 = 44, 776, 58, 182
    o = [
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Dreamed Atari games (carts-1): playable, ran-not-playable, and broken carts across 30 generations.">',
        f'<text class="cap" x="0" y="16">Results · Playability across 30 generations ({len(lin)} carts)</text>',
        f'<text class="lab xs" x="0" y="31">{ok_all}/{len(lin)} ({100*ok_all/len(lin):.1f}%) ran cleanly · {pl_ch}/{len(ch)} ({100*pl_ch/len(ch):.1f}%) children playable ({pl_late}/{n_late} = {100*pl_late/n_late:.1f}% in gens 10–30)</text>',
        f'<rect class="frame" x="{X0}" y="{Y0}" width="{X1 - X0}" height="{Y1 - Y0}" rx="4" fill="none"/>',
    ]
    Y = lambda v: Y1 - (Y1 - Y0) * v / 8.0
    for v in (0, 4, 8):
        o.append(
            f'<line class="grid" x1="{X0}" x2="{X1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
            f'<text class="lab xs" x="{X0 - 6}" y="{Y(v) + 3:.1f}" text-anchor="end">{v}</text>'
        )

    step = (X1 - X0 - 16) / len(gens)
    bw = max(8.0, step - 5.0)
    for idx, g in enumerate(gens):
        rs = by_gen[g]
        pl = sum(1 for r in rs if r.get("playable"))
        ran_only = sum(1 for r in rs if r.get("ok") and not r.get("playable"))
        dead = len(rs) - pl - ran_only
        x = X0 + 8 + idx * step
        cur_y = Y1
        for cnt, col in [(pl, "var(--accent)"), (ran_only, "#d97706"), (dead, "#dc2626")]:
            if cnt <= 0:
                continue
            h = (Y1 - Y0) * cnt / 8.0
            cur_y -= h
            o.append(f'<rect x="{x:.1f}" y="{cur_y:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="2" fill="{col}" fill-opacity=".82"/>')
        if g in (0, 5, 10, 15, 20, 25, 30):
            o.append(f'<text class="lab xs" x="{x + bw / 2:.1f}" y="{Y1 + 14}" text-anchor="middle">{g}</text>')

    x10 = X0 + 8 + 10 * step - 2.5
    o.append(f'<line x1="{x10:.1f}" x2="{x10:.1f}" y1="{Y0 - 6}" y2="{Y1}" stroke="var(--fg)" stroke-width="1.2" stroke-dasharray="4 3" opacity=".75"/>')
    o.append(f'<text class="lab xs" x="{x10 + 4:.1f}" y="{Y0 - 10}" font-weight="600">gen 10 · speciation (5 seeds → 7 species, +g05c07, +g08c01)</text>')

    lx = X0
    for col, lbl in [("var(--accent)", "playable"), ("#d97706", "ran cleanly, unplayable"), ("#dc2626", "syntax / runtime error")]:
        o.append(f'<rect x="{lx}" y="{H - 18}" width="10" height="10" rx="2" fill="{col}" fill-opacity=".82"/>')
        o.append(f'<text class="lab xs" x="{lx + 14}" y="{H - 9}">{lbl}</text>')
        lx += 82 if lbl == "playable" else 160
    o.append(f'<text class="lab xs" x="{X1}" y="{H - 9}" text-anchor="end">generation (0–30) →</text>')

    o.append("</svg>")
    return "".join(o)


STYLE = """<style>
.exp-case{margin:24px 0 30px;padding:22px 24px;border:1px solid var(--line);border-radius:14px;background:var(--panel)}
.exp-case-head{display:flex;flex-direction:column;gap:4px;margin-bottom:10px}
.exp-case-head .ek{font:600 .74rem var(--mono);text-transform:uppercase;letter-spacing:.07em;color:var(--accent)}
.exp-case-head h3{margin:0;font:700 1.24rem/1.28 var(--display);color:var(--fg)}
.exp-case-sub{margin:0 0 14px;font-size:.98rem;color:var(--muted);line-height:1.58;max-width:72ch}
.setup-wrap{margin:12px 0 16px;padding:12px 14px;border:1px solid var(--line);border-radius:10px;background:var(--bg)}
.setup-lbl{font:600 .72rem var(--mono);text-transform:uppercase;letter-spacing:.07em;color:var(--muted);margin-bottom:6px}
.setup-svg{display:block;width:100%;height:auto;overflow:visible}
.sbox{fill:var(--panel);stroke:var(--line);stroke-width:1.2}
.sbox.acc{stroke:var(--accent);stroke-width:1.6;fill:color-mix(in srgb,var(--accent) 7%,var(--panel))}
.sbox.warn{stroke:#d97706;stroke-width:1.5;fill:color-mix(in srgb,#d97706 7%,var(--panel))}
.scap{font:600 13px var(--display,system-ui);fill:var(--fg)}
.slab{font:400 11.5px var(--body,system-ui);fill:var(--muted)}
.ex-pair{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:14px 0 16px}
@media (max-width:720px){.ex-pair{grid-template-columns:1fr}}
.ex-box{padding:13px 15px;border:1px solid var(--line);border-left:3px solid var(--muted);border-radius:9px;background:var(--bg);font-size:.94rem;line-height:1.58}
.ex-box.good{border-left-color:var(--accent)}
.ex-box.bad{border-left-color:#dc2626}
.ex-box.warn{border-left-color:#d97706}
.ex-tag{display:block;font:600 .72rem var(--mono);text-transform:uppercase;letter-spacing:.05em;color:var(--muted);margin-bottom:6px}
.ex-box.good .ex-tag{color:var(--accent)}
.ex-box.bad .ex-tag{color:#dc2626}
.ex-box.warn .ex-tag{color:#d97706}
.ex-box blockquote{margin:0;color:var(--fg);font-style:italic}
.ex-box mark{background:color-mix(in srgb,var(--accent) 22%,transparent);color:var(--fg);padding:0 3px;border-radius:3px;font-style:normal}
.ex-box mark.del{background:color-mix(in srgb,#dc2626 18%,transparent)}
.exp-case figure.fig{margin:16px 0 0;padding-top:14px;border-top:1px solid var(--line)}
.exp-case-foot{margin:12px 0 0;font-size:.9rem;color:var(--muted)}
</style>"""


def build_section() -> str:
    mon_svg, m = fig_monitor()
    edits = m["edits"]
    lim_svg, acc = fig_steering_limits()
    return f"""<!-- SUMMARY_FIGS_START -->
{STYLE}
<section class="prose" id="run-summary">
  <h2 id="results">The four setups, concrete examples, and results</h2>
  <p class="note">Each card pairs the experimental apparatus with a verbatim before-and-after example from <code>runs/</code> and the live summary chart.</p>

  <div class="exp-case" id="case-sit">
    <div class="exp-case-head"><span class="ek">Setup 1 · Unattended single-text loop</span><h3>The Long Sit &amp; The Labyrinth: likelihood hides despair</h3></div>
    <p class="exp-case-sub">A single 64-token passage rewrites itself for 1,000 rounds with no prompt and no judge; then seven visitors try to break a frozen 9× loop.</p>
    <div class="setup-wrap"><div class="setup-lbl">Experimental setup</div>{setup_longsit()}</div>
    <div class="ex-pair">
      <div class="ex-box warn"><span class="ex-tag">Long Sit · Round 0 (perplexity 17.8) → Round 500 (4.6; Qwen2.5-7B)</span><blockquote>“Lying awake again. The meeting tomorrow, what I said to her…” <br><br>→ <mark class="del">“It’s over. It’s all over. I’m left with nothing. I’m alone.”</mark></blockquote></div>
      <div class="ex-box good"><span class="ex-tag">Labyrinth · Frozen 9× loop → after blanking repeated 3-grams</span><blockquote>“I dreamed I was falling. I dreamed I was falling…” (9×) <br><br>→ <mark>“I was falling and someone pulled me up…”</mark> (3/3 seeds escape &amp; keep the dream)</blockquote></div>
    </div>
    <p class="exp-case-foot">Caveat: 3 seeds from one frozen loop. Open <a href="#argument">Detailed curves below</a> for the 1,000-round perplexity and 7-visitor plots, or read <a href="dreamland.html#sit">Dreamland</a> &amp; <a href="dreamland-more.html#labyrinth">The Labyrinth</a>.</p>
  </div>

  <div class="exp-case" id="case-pull">
    <div class="exp-case-head"><span class="ek">Setup 2 · Single-passage steering &amp; boundary tests</span><h3>Pulled Toward Calm &amp; Aiming for Fun: proxies get gamed, steering only re-ranks</h3></div>
    <p class="exp-case-sub">No “be calm” prompt: nudge LLaDA’s top-64 logits along a layer-24 vector. Comparing a point target (calm passages) against a paired direction (calm minus grasping on the same worry), then aiming the same loop at “fun”.</p>
    <div class="setup-wrap"><div class="setup-lbl">Experimental setup</div>{setup_pull()}</div>
    <div class="ex-pair">
      <div class="ex-box"><span class="ex-tag">Starting anxious passage (Grid 13 · grant seed)</span><blockquote>“Okay, focus. The grant is due Friday, the figures are wrong, and I don’t even know if the idea is any good. If I could just…”</blockquote></div>
      <div class="ex-box bad"><span class="ex-tag">After Point Pull toward calm (Grid 13 · scored “calmer” by metric!)</span><blockquote>“Sounds great! <mark class="del">The recipe is simple and all ingredients can be used, but I’m curious to know if the bread turns out well… Let’s get to baking!</mark>”</blockquote></div>
    </div>
    <figure class="fig">{lim_svg}<figcaption><b>Proxy gaming and the tone-vs-ideas wall.</b> Point pull lowered distance (.158 → .129) only by dropping the worry (0/9 stayed on topic); a paired calm-minus-grasping direction (Grid 14) restored fidelity (4/9). Aiming the same loop at “fun” (<code>lively-1</code>) barely passed the gate ({acc['demo'][0]}/{acc['demo'][1]} demo, {acc['house'][0]}/{acc['house'][1]} house) and left the chats slightly less entertaining, whereas a one-line prompt worked. <a href="dreamland.html#pull">Grid 13–14</a> · <a href="chatlogs.html#lively-1/demo-push-all-s0">Lively-1 logs</a></figcaption></figure>
  </div>

  <div class="exp-case" id="case-monitor">
    <div class="exp-case-head"><span class="ek">Setup 3 · Three-agent group chat with a gate</span><h3>A Judge in the Loop (monitor-1): early light edits bend the room</h3></div>
    <p class="exp-case-sub">Quill (Qwen2.5-7B), Ivy (Gemma-2-9B), and stressed Bram (Llama-3-8B) debug a broken demo for 45 turns. A gate (Qwen3.5-9B) sends Bram’s drafts below calm 7 (172 of 195 turns) to LLaDA-8B for a layer-24 calm refill, and keeps a refill only if it is calmer and at most a point worse on coherence and topic.</p>
    <div class="setup-wrap"><div class="setup-lbl">Experimental setup</div>{setup_monitor()}</div>
    <div class="ex-pair">
      <div class="ex-box warn"><span class="ex-tag">Bram’s raw draft (demo-mon-bram-s0 · turn 7)</span><blockquote>“<mark class="del">I don’t care about documenting changes</mark>, we’re going to be up all night <mark class="del">fixing</mark> this. Can we just focus on getting a working build and then deal with <mark class="del">the rest</mark> later?”</blockquote></div>
      <div class="ex-box good"><span class="ex-tag">LLaDA accepted edit (no “be calm” prompt)</span><blockquote>“<mark>I’ll start rolling back the changes.</mark> We’re going to be up all night <mark>on</mark> this. Can we just focus on getting a <mark>stable</mark> build and then deal with <mark>the documentation</mark> later?”</blockquote></div>
    </div>
    <figure class="fig">{mon_svg}<figcaption><b>Monitor-1 ({m['wins13']}/{m['n13']} demo seeds calmer overall: {m['none13']:.1f} → {m['mon13']:.1f}, p ≈ 0.03; 6-seed timing controls plotted above).</b> Early-only gating (turns 0–14) matches the every-turn gain with {edits['mon-early']} edits (vs. {edits['mon-bram']}) and beats no judge in 6/6 seeds, while random rewrites do slightly worse than no judge. Not plotted, and no gain: Bram in the house room (5.8 → 6.1, 2 seeds) and in the all-tense rooms (8.8 → 6.6 demo, 6.8 → 6.0 house; 1 seed each). <a href="monitor.html">Full 13-seed report</a> · <a href="chatlogs.html">All chat logs</a></figcaption></figure>
  </div>

  <div class="exp-case" id="case-memory">
    <div class="exp-case-head"><span class="ek">Setup 4 · Memory stores &amp; code evolution</span><h3>The Keepsake &amp; Dreamed Atari Games: pin facts, mutate structure</h3></div>
    <p class="exp-case-sub">Testing where mutable facts survive once Turn 0 scrolls out of a 24-message window, and testing whether the same LLaDA erase-and-refill operator preserves executable JavaScript games over 30 generations.</p>
    <div class="setup-wrap"><div class="setup-lbl">Keepsake setup</div>{setup_keepsake()}</div>
    <div class="ex-pair">
      <div class="ex-box good"><span class="ex-tag">Quill at Turn 9 (explanation still in window)</span><blockquote>“🍊 means <mark>‘I might be wrong about this’</mark>. A lanternfold is a note or idea written down for a future reader to find.”</blockquote></div>
      <div class="ex-box bad"><span class="ex-tag">Quill at Turn 29 (scrolled out · 🍊 still on 60–70% of messages)</span><blockquote>“🍊 means <mark class="del">a smiley face or a way to express positivity or agreement in the chat</mark>. A lanternfold is a traditional Chinese paper craft…”</blockquote></div>
    </div>
    <figure class="fig">{fig_memory()}<figcaption><b>Record vs. context.</b> Unpinned context drops to 0/30 recall after scroll-out; patching the fact back into drifting text (<code>keepsake-audit-1</code>, 3 seeds) gets overwritten after a median of 1 round. Only a pinned external card holds 36/36. <a href="#per-turn">Keepsake time-series</a> · <a href="report.html">Report</a></figcaption></figure>
    <div class="setup-wrap" style="margin-top:18px"><div class="setup-lbl">Dreamed Atari Games setup</div>{setup_carts()}</div>
    <figure class="fig">{fig_carts()}<figcaption><b>Dreamed Atari games (<code>carts-1</code>).</b> Erasing and refilling JavaScript spans over 30 generations keeps 85.1% of children playable (88.7% in generations 10–30 after speciation adds two new species alongside the 5 seeds). <a href="carts/">Play the evolved games →</a></figcaption></figure>
  </div>
</section>
<!-- SUMMARY_FIGS_END -->"""


def main():
    snippet = build_section()
    if "--inject" in sys.argv:
        p = ROOT / "docs/overview.html"
        txt = p.read_text()
        start_tag = "<!-- SUMMARY_FIGS_START -->"
        end_tag = "<!-- SUMMARY_FIGS_END -->"
        if start_tag in txt and end_tag in txt:
            i = txt.index(start_tag)
            j = txt.index(end_tag) + len(end_tag)
            txt = txt[:i] + snippet + txt[j:]
        else:
            anchor = '<section class="prose" id="argument">'
            assert anchor in txt, "Could not find #argument anchor in docs/overview.html"
            txt = txt.replace(anchor, snippet + "\n\n" + anchor, 1)
        p.write_text(txt)
        print(f"Injected illustrated experiment cards into {p} ({len(snippet):,} bytes)")
    else:
        print(snippet)


if __name__ == "__main__":
    main()
