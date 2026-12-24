"""Agent: Plover (Claude Code) · 2026-12-12 · shared pieces for the site's page generators.

One source of truth for the site navigation, so adding a page to the nav is a one-line change here instead of an edit to
every generator (Josh: "make a system that reduces boilerplate"). Generators call site_nav(active, base) where their
old nav was and add SITE_NAV_CSS to their <style>. The CSS reads each page's own colour variables, falling back across
the names the pages use (--fg/--ink, --muted/--mute, --accent/--acc), so it fits every page's light and dark themes.

  from site_nav import site_nav, SITE_NAV_CSS          # scripts/ is on sys.path when a script in it runs
"""
from __future__ import annotations

# (key, href relative to docs/, label). The lab notebook is styled as the one highlighted entry. Everything else is one click away, in the
# directory at the foot of the home page; scripts/build_path.py puts this menu and the walk below into pages that are already built.
NAV = [
    ("home", "./", "Diffuse Dream"),
    ("notebook", "explorer.html", "Lab notebook"),
    ("report", "report.html", "Report"),
    ("pdd", "pdd.html", "PDD proposal"),
    ("levels", "carts/levels.html", "Games"),
    ("all", "./#all", "All pages"),
    ("code", "https://github.com/thenthfool/diffuse-dream", "Code"),
]

# The walk through the site: six stops, each with the question that leads to it. The chapters of the home page are the same six.
WALK = [
    ("long-sit.html", "Alone", "What does a model do when nobody tells it what to do?"),
    ("monitor.html", "In company", "Can a few early words change a whole conversation?"),
    ("keepsake.html", "On paper", "What does a note keep that a conversation loses?"),
    ("bytes.html", "Small enough to watch", "What does learning look like from the inside?"),
    ("carts/levels.html", "Learning from its own dreams", "Can a model get better from what it dreamed itself?"),
    ("pdd.html", "When nobody can check", "Can an edit teach what a grade can’t?"),
]
WALK_CSS = """.walk{clear:both;box-sizing:border-box;max-width:900px;margin:0 auto 18px;font:17px/1.4 "Times New Roman",Times,serif;color:#f2e8d2;background:#14294a;border:3px ridge #a98f5c;padding:7px 14px}
.walk *{box-sizing:border-box}.walk a,.walk a:visited{color:#9fd0ff}.walk a:focus-visible{outline:3px dotted #f0a258;outline-offset:2px}.walk.at{display:flex;width:100%;flex-wrap:wrap;justify-content:space-between;gap:2px 18px}.walk.on{margin:40px auto 28px;padding:18px 20px;width:calc(100% - 24px)}
.walk .q{display:block;margin:0 0 12px;font-size:1.25rem;font-style:italic}.walk a.go,.walk a.go:visited{display:inline-block;color:#2a1c0c;background:#e9cf98;border:4px outset #cfa964;padding:9px 16px;font-weight:700;text-decoration:none;margin:0 16px 0 0}.walk a.go:hover{background:#fff0c4}.walk .back{display:inline-block;margin:10px 0 0}"""


def walk(page: str, base: str = "") -> tuple[str, str]:
    """For one stop: the strip at the top, which says where you are, and the signpost at the end, which says what comes next."""
    i = [w[0] for w in WALK].index(page); home = base or "./"
    link = lambda j, cls, text: f'<a class="{cls}" href="{base}{WALK[j][0]}">{text}</a>'
    top = f'<div class="walk at"><span>Stop {i + 1} of {len(WALK)}: <b>{WALK[i][1]}</b></span><a href="{home}#walk">See the whole walk</a></div>'
    before = link(i - 1, "back", f"← {WALK[i - 1][1]}") if i else f'<a class="back" href="{home}">← The home page</a>'
    if i + 1 < len(WALK):
        return top, f'<nav class="walk on" aria-label="The walk"><span class="q">{WALK[i + 1][2]}</span>{link(i + 1, "go", f"Next: {WALK[i + 1][1]} →")}{before}</nav>'
    return top, f'<nav class="walk on" aria-label="The walk"><span class="q">That is as far as we have got. This question is still open.</span><a class="go" href="{base}pdd-project.html">Work on it with us →</a><a class="back" href="{base}explorer.html">See every experiment</a> &nbsp; {before}</nav>'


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
