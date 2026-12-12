"""Agent: Plover (Claude Code) · 2026-12-12 · shared pieces for the site's page generators.

One source of truth for the site navigation, so adding a page to the nav is a one-line change here instead of an edit to
every generator (Josh: "make a system that reduces boilerplate"). Generators call site_nav(active, base) where their
old nav was and add SITE_NAV_CSS to their <style>. The CSS reads each page's own colour variables, falling back across
the names the pages use (--fg/--ink, --muted/--mute, --accent/--acc), so it fits every page's light and dark themes.

  from site_nav import site_nav, SITE_NAV_CSS          # scripts/ is on sys.path when a script in it runs
"""
from __future__ import annotations

# (key, href relative to docs/, label). The lab notebook is styled as the one highlighted entry.
NAV = [
    ("home", "./", "Diffuse Dream"),
    ("notebook", "explorer.html", "Lab notebook · timeline"),
    ("report", "report.html", "Report"),
    ("long-sit", "long-sit.html", "Long Sit"),
    ("monitor", "monitor.html", "Judge in the Loop"),
    ("pdd", "pdd.html", "PDD"),
    ("carts", "carts/", "Dreamed Atari"),
    ("transport", "transport.html", "Transport note"),
    ("chatlogs", "chatlogs.html", "Chat logs"),
    ("runs", "runs.html", "All runs"),
    ("code", "https://github.com/thenthfool/diffuse-dream", "Code"),
]

SITE_NAV_CSS = """
.sitenav{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;font:500 13px/1.4 "IBM Plex Sans",system-ui,sans-serif;
padding:0 0 12px;margin:0 0 18px;border-bottom:1px solid var(--line,#d9e0e6)}
.sitenav a{color:var(--muted,var(--mute,#5b6876));text-decoration:none}
.sitenav a:hover{color:var(--fg,var(--ink,#17212b));text-decoration:underline;text-underline-offset:2px}
.sitenav a.home{color:var(--fg,var(--ink,#17212b));font-weight:600}
.sitenav a.here{color:var(--fg,var(--ink,#17212b));font-weight:600;text-decoration:underline;text-underline-offset:3px}
.sitenav a.nb{color:var(--accent,var(--acc,#0f766e));border:1.5px solid currentColor;border-radius:999px;padding:1px 10px;font-weight:600}
.sitenav a.nb:hover{text-decoration:none;background:color-mix(in srgb,currentColor 12%,transparent)}
.sitenav a.nb.here{background:var(--accent,var(--acc,#0f766e));color:var(--panel,var(--card,#fff));text-decoration:none}
"""


def site_nav(active: str = "", base: str = "") -> str:
    """The shared nav bar. `active` is a NAV key; `base` prefixes relative links (e.g. "../" for docs/lab/ pages)."""
    out = []
    for key, href, label in NAV:
        url = href if href.startswith("http") else ((base or "./") if href == "./" else base + href)
        cls = [c for c, on in (("home", key == "home"), ("nb", key == "notebook"), ("here", key == active)) if on]
        attr = f' class="{" ".join(cls)}"' if cls else ""
        cur = ' aria-current="page"' if key == active else ""
        text = ("← " + label) if key == "home" else label
        out.append(f'<a href="{url}"{attr}{cur}>{text}</a>')
    return '<nav class="sitenav" aria-label="Site">' + "".join(out) + "</nav>"
