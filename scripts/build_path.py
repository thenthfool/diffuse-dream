"""Agent: Plover (Claude Code) · 2026-12-24 · puts the shared menu and the walk (both in scripts/site_nav.py) into the built pages.

Run it after any page generator; running it twice changes nothing. scripts/build_home.py runs it at the end.

  python3 scripts/build_path.py
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_nav import WALK, WALK_CSS, site_nav, walk

DOCS = Path(__file__).resolve().parents[1] / "docs"
KEYS = {"explorer.html": "notebook", "report.html": "report", "pdd.html": "pdd"}
OLD = re.compile(r"<!--walk-->.*?<!--/walk-->", re.S); MENU = re.compile(r'<nav class="sitenav".*?</nav>', re.S)


def dress(rel, html):
    """rel: the page's path under docs/"""
    base = "../" * rel.count("/"); html = MENU.sub(lambda _: site_nav(KEYS.get(rel, ""), base), OLD.sub("", html), count=1)
    if rel in [w[0] for w in WALK]:
        top, end = walk(rel, base); wrap = lambda x: f"<!--walk-->{x}<!--/walk-->"
        i = html.index("</nav>") + len("</nav>"); html = html[:i] + wrap(f"<style>{WALK_CSS}</style>{top}") + html[i:]
        j = html.index("<!--end-->") if "<!--end-->" in html else html.rindex("</body>"); html = html[:j] + wrap(end) + html[j:]
    return html


def main():
    for f in sorted(DOCS.rglob("*.html")):
        rel = f.relative_to(DOCS).as_posix(); old = f.read_text()
        if 'class="sitenav"' not in old and rel not in [w[0] for w in WALK]: continue
        new = dress(rel, old)
        if new != old: f.write_text(new); print("menu and walk:", rel)


if __name__ == "__main__":
    main()
