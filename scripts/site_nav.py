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



# The four stops built before the night look get it from here: a paper sheet on the night sky, as on the home page,
# the orange and the dreamed levels. build_path.py wraps the page's content in <div class="wsheet"><div class="wpage">.
NIGHT = {"keepsake.html", "carts/levels.html"}          # stops that already have the look: they only get the shared menu
SKY_NAV_CSS = ("body:has(.walk) .sitenav{--fg:#f2e8d2;--ink:#f2e8d2;--muted:#c3d2e6;--mute:#c3d2e6;--accent:#9fd0ff;--acc:#9fd0ff;--panel:#14294a;--card:#14294a;"
               "--line:#3c5684;font-family:'Times New Roman',Times,serif;font-size:16px;border-bottom-color:#3c5684}"
               ".sitenav.wtop{box-sizing:border-box;max-width:900px;margin:0 auto 6px;padding:14px 14px 10px}.sitenav.wtop+nav>a:first-child{display:none}")
STARS = "url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzNjAiIGhlaWdodD0iMzYwIj48cmVjdCB4PSIxMjAiIHk9IjMwMCIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjI3NiIgeT0iNjQiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIxODgiIHk9IjMwOCIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjI0MCIgeT0iMzIwIiB3aWR0aD0iMiIgaGVpZ2h0PSIyIiBmaWxsPSIjY2ZlMGY1IiBvcGFjaXR5PSIwLjU1Ii8+PHJlY3QgeD0iMjk2IiB5PSIzMiIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjMwOCIgeT0iNCIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjI0MCIgeT0iMTMyIiB3aWR0aD0iMiIgaGVpZ2h0PSIyIiBmaWxsPSIjY2ZlMGY1IiBvcGFjaXR5PSIwLjU1Ii8+PHJlY3QgeD0iMjgwIiB5PSIxMTYiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSI5NiIgeT0iMjQwIiB3aWR0aD0iMiIgaGVpZ2h0PSIyIiBmaWxsPSIjY2ZlMGY1IiBvcGFjaXR5PSIwLjU1Ii8+PHJlY3QgeD0iMjc2IiB5PSIyODAiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIyNDAiIHk9IjIwMCIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjMyNCIgeT0iNzYiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIxMTYiIHk9IjMyNCIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9Ijc2IiB5PSIyNjQiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIxOTYiIHk9IjQiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIzNDAiIHk9IjMyIiB3aWR0aD0iMiIgaGVpZ2h0PSIyIiBmaWxsPSIjY2ZlMGY1IiBvcGFjaXR5PSIwLjU1Ii8+PHJlY3QgeD0iODAiIHk9IjMwMCIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjIwIiB5PSIxNTIiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIxMiIgeT0iMTM2IiB3aWR0aD0iMiIgaGVpZ2h0PSIyIiBmaWxsPSIjY2ZlMGY1IiBvcGFjaXR5PSIwLjU1Ii8+PHJlY3QgeD0iMjQwIiB5PSIzMDQiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIxOTYiIHk9IjIxNiIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjIwMCIgeT0iMjkyIiB3aWR0aD0iMiIgaGVpZ2h0PSIyIiBmaWxsPSIjY2ZlMGY1IiBvcGFjaXR5PSIwLjU1Ii8+PHJlY3QgeD0iMjI0IiB5PSI2OCIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjE4NCIgeT0iNDgiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIxNiIgeT0iNjgiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIyNTIiIHk9IjEwOCIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjEzMiIgeT0iMzQ0IiB3aWR0aD0iMiIgaGVpZ2h0PSIyIiBmaWxsPSIjY2ZlMGY1IiBvcGFjaXR5PSIwLjU1Ii8+PHJlY3QgeD0iMjIwIiB5PSIzMjAiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIxNTIiIHk9IjIxMiIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjI1NiIgeT0iMTk2IiB3aWR0aD0iMiIgaGVpZ2h0PSIyIiBmaWxsPSIjY2ZlMGY1IiBvcGFjaXR5PSIwLjU1Ii8+PHJlY3QgeD0iMjkyIiB5PSIxNzYiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIyNzIiIHk9IjI5NiIgd2lkdGg9IjIiIGhlaWdodD0iMiIgZmlsbD0iI2NmZTBmNSIgb3BhY2l0eT0iMC41NSIvPjxyZWN0IHg9IjIwOCIgeT0iMjk2IiB3aWR0aD0iMiIgaGVpZ2h0PSIyIiBmaWxsPSIjY2ZlMGY1IiBvcGFjaXR5PSIwLjU1Ii8+PHJlY3QgeD0iMTE2IiB5PSIxNzIiIHdpZHRoPSIyIiBoZWlnaHQ9IjIiIGZpbGw9IiNjZmUwZjUiIG9wYWNpdHk9IjAuNTUiLz48cmVjdCB4PSIzNDgiIHk9IjEyIiB3aWR0aD0iMyIgaGVpZ2h0PSIzIiBmaWxsPSIjZjVlM2I1IiBvcGFjaXR5PSIwLjgiLz48cmVjdCB4PSIxNDAiIHk9IjMwOCIgd2lkdGg9IjMiIGhlaWdodD0iMyIgZmlsbD0iI2Y1ZTNiNSIgb3BhY2l0eT0iMC44Ii8+PHJlY3QgeD0iMzQwIiB5PSIzNTYiIHdpZHRoPSIzIiBoZWlnaHQ9IjMiIGZpbGw9IiNmNWUzYjUiIG9wYWNpdHk9IjAuOCIvPjxyZWN0IHg9IjgwIiB5PSIzNTYiIHdpZHRoPSIzIiBoZWlnaHQ9IjMiIGZpbGw9IiNmNWUzYjUiIG9wYWNpdHk9IjAuOCIvPjxyZWN0IHg9IjE2NCIgeT0iMjc2IiB3aWR0aD0iMyIgaGVpZ2h0PSIzIiBmaWxsPSIjZjVlM2I1IiBvcGFjaXR5PSIwLjgiLz48cmVjdCB4PSIyOTIiIHk9IjI4OCIgd2lkdGg9IjMiIGhlaWdodD0iMyIgZmlsbD0iI2Y1ZTNiNSIgb3BhY2l0eT0iMC44Ii8+PHJlY3QgeD0iNTIiIHk9IjMzMiIgd2lkdGg9IjMiIGhlaWdodD0iMyIgZmlsbD0iI2Y1ZTNiNSIgb3BhY2l0eT0iMC44Ii8+PHJlY3QgeD0iMTA4IiB5PSIzMjQiIHdpZHRoPSIzIiBoZWlnaHQ9IjMiIGZpbGw9IiNmNWUzYjUiIG9wYWNpdHk9IjAuOCIvPjxyZWN0IHg9IjI5MiIgeT0iMTM2IiB3aWR0aD0iMyIgaGVpZ2h0PSIzIiBmaWxsPSIjZjVlM2I1IiBvcGFjaXR5PSIwLjgiLz48cmVjdCB4PSIxNDQiIHk9IjYwIiB3aWR0aD0iNCIgaGVpZ2h0PSI0IiBmaWxsPSIjZmZmZmZmIiBvcGFjaXR5PSIwLjkiLz48cmVjdCB4PSIzMiIgeT0iMjQ0IiB3aWR0aD0iNCIgaGVpZ2h0PSI0IiBmaWxsPSIjZmZmZmZmIiBvcGFjaXR5PSIwLjkiLz48cmVjdCB4PSIzMjQiIHk9IjI0NCIgd2lkdGg9IjQiIGhlaWdodD0iNCIgZmlsbD0iI2ZmZmZmZiIgb3BhY2l0eT0iMC45Ii8+PC9zdmc+')"
TORN = "url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNDAiIGhlaWdodD0iMTIiPjxwYXRoIGQ9Ik0wIDEyVjZIOFY5SDEyVjlIMjBWNkgyOFYzSDM2VjZINDRWOUg0OFY2SDUyVjNINjRWNkg3MlY5SDgwVjZIODhWOUg5NlY2SDEwMFYzSDEwOFYwSDExNlYwSDEyNFYzSDEzMlYwSDE0MFYwSDE1MlYzSDE1NlY2SDE2OFYzSDE3NlY2SDE4MFY5SDE4OFY2SDE5NlYzSDIwNFY2SDIxMlY5SDIyMFY2SDIzMlY5SDI0MFYxMloiLz48L3N2Zz4=')"
SHEET_CSS = (
    "body:has(.wsheet){background:#14294a " + STARS + " !important;color:#f2e8d2}"
    "body:has(.wsheet)>div[role=note]{display:none !important}"
    ".wsheet{--paper:#f2e8d2;--ink:#1d1a16;--bg:#f2e8d2;--panel:#fbf6ea;--card:#fbf6ea;--fg:#1d1a16;--muted:#5d5343;--mute:#5d5343;--line:#c9b98f;--soft:#e7dabd;"
    "--accent:#0f766e;--acc:#0f766e;--link:#0000d6;--seen:#5b1a8b;--display:'Times New Roman',Times,'Liberation Serif',serif;--body:var(--display);--serif:var(--display);"
    "color:var(--ink);font-family:var(--body);font-size-adjust:.5;margin:18px 0 0;filter:drop-shadow(0 6px 0 rgb(0 0 0/.28));color-scheme:light}"
    ".wsheet:before,.wsheet:after{content:'';display:block;height:12px;background:var(--paper);-webkit-mask:" + TORN + " repeat-x;mask:" + TORN + " repeat-x}"
    ".wsheet:after{transform:rotate(180deg)}"
    ".wpage{background:var(--paper);padding:24px clamp(16px,4.5vw,52px) 30px;margin:-1px 0}"
    ".wsheet a{color:var(--link)}.wsheet a:visited{color:var(--seen)}"
    ".wsheet h1,.wsheet h2,.wsheet h3{letter-spacing:0}"
    # labels that were faint on white and fainter on paper (Long Sit and monitor pages)
    ".wsheet .seed-card.warn .seed-head .sk,.wsheet .ex-box.warn .ex-tag,.wsheet .badge.warn,.wsheet .status-pill{color:#9a4a05}"
    ".wsheet .rp-cols .n{color:#a8440f}.wsheet .rp-tag.e{color:#0b7a62}"
    "@media (prefers-color-scheme:dark){body:has(.wsheet){background-color:#0b1526 !important}"
    ".wsheet{--paper:#1c2638;--ink:#efe5cf;--bg:#1c2638;--panel:#26334a;--card:#26334a;--fg:#efe5cf;--muted:#b9ad95;--mute:#b9ad95;--line:#46546d;--soft:#26334a;"
    "--accent:#3fd2bd;--acc:#3fd2bd;--link:#8fb4ff;--seen:#cda7f5;color-scheme:dark}"
    ".wsheet .seed-card.warn .seed-head .sk,.wsheet .ex-box.warn .ex-tag,.wsheet .badge.warn,.wsheet .status-pill{color:#f2a65a}"
    ".wsheet .seed-card.bad .seed-head .sk,.wsheet .badge.miss{color:#ff8f86}.wsheet .rp-cols .n{color:#f08a4b}.wsheet .rp-tag.e{color:#3fd2bd}}"
    "@media (max-width:600px){.wpage{padding:18px 14px 22px}}")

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
