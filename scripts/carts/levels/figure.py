"""The figure of the page: how hard the new levels get, round by round. Three small charts side by side, one for each game."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import html, math
def ticks(lo, hi, n=3):
    step = 10 ** math.floor(math.log10((hi - lo) / n)); step = next(s for s in (step, 2 * step, 5 * step, 10 * step) if (hi - lo) / s <= n + .5)
    a = math.ceil(lo / step) * step; return [round(a + i * step, 6) for i in range(int((hi - a) / step + 1e-9) + 1)]
def small(title, unit, lines, w=320, h=196):
    """lines: (name, class, values for round 0, 1, ...)"""
    L, R, T, B = 34, 10, 12, 28; vals = [v for _, _, vs in lines for v in vs if v is not None]; lo, hi = min(vals), max(vals); pad = (hi - lo) * .08 or 1; lo, hi = lo - pad, hi + pad; n = max(len(vs) for _, _, vs in lines) - 1
    x = lambda i: round(L + (w - L - R) * i / n, 1); y = lambda v: round(T + (h - T - B) * (1 - (v - lo) / (hi - lo)), 1); s = []
    for t in ticks(lo, hi): s.append(f'<line class="grid" x1="{L}" x2="{w - R}" y1="{y(t)}" y2="{y(t)}"/><text x="{L - 6}" y="{y(t) + 4}" text-anchor="end">{t:g}</text>')
    for i in range(0, n + 1, 2): s.append(f'<text x="{x(i)}" y="{h - 9}" text-anchor="middle">{i}</text>')
    for name, cls, vs in lines:
        s.append(f'<polyline class="{cls}" points="{" ".join(f"{x(i)},{y(v)}" for i, v in enumerate(vs) if v is not None)}"/>')
        for i, v in enumerate(vs):
            if v is not None: s.append(f'<circle class="{cls}" cx="{x(i)}" cy="{y(v)}" r="{4 if i == len(vs) - 1 else 2.2}"/><circle class="hit" cx="{x(i)}" cy="{y(v)}" r="11"><title>{html.escape(name)}, round {i}: {v:.1f} {unit}</title></circle>')
    say = "; ".join(f"{name} from {next(v for v in vs if v is not None):.1f} to {vs[-1]:.1f}" for name, _, vs in lines)
    return f'<figure><figcaption><b>{title}</b> {unit}</figcaption><svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title)}, {html.escape(unit)}: {html.escape(say)}">{"".join(s)}</svg></figure>'
CSS = """.climb{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin:8px 0 6px}.climb figcaption{margin:0 0 4px;color:var(--mute)}.climb figcaption b{color:var(--ink)}.climb svg{width:100%;height:auto;display:block;overflow:visible}.climb svg text{font:12.5px var(--t);fill:var(--mute)}.climb .grid{stroke:var(--line);stroke-width:1}
.climb polyline{fill:none;stroke-width:2;stroke-linejoin:round}.climb polyline.m,.legend .m{stroke:var(--teal)}.climb polyline.r,.legend .r{stroke:var(--rust);stroke-dasharray:7 3}.climb polyline.a,.legend .a{stroke:var(--mute);stroke-dasharray:2 3}.climb circle.m{fill:var(--teal)}.climb circle.r{fill:var(--rust)}.climb circle.a{fill:var(--mute)}.climb circle{stroke:var(--paper);stroke-width:1}.climb .hit{fill:transparent;stroke:none}
.legend{display:flex;flex-wrap:wrap;gap:4px 20px;margin:0;padding:0;list-style:none;font-size:.95rem}.legend svg{width:30px;height:10px;vertical-align:middle;margin-right:6px}.legend line{stroke-width:2.5}@media(max-width:820px){.climb{grid-template-columns:minmax(0,1fr)}}"""
def legend(items): return '<ul class="legend">' + "".join(f'<li><svg viewBox="0 0 30 10" aria-hidden="true"><line class="{c}" x1="0" x2="30" y1="5" y2="5"/></svg>{html.escape(t)}</li>' for c, t in items) + "</ul>"
