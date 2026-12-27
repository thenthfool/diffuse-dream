"""Agent: Plover (Claude Code) · 2026-12-24 · puts the shared menu and the walk (both in scripts/site_nav.py) into the built pages.

Run it after any page generator; running it twice changes nothing. scripts/build_home.py runs it at the end.

  python3 scripts/build_path.py
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_nav import NIGHT, SHEET_CSS, SITE_NAV_CSS, SKY_NAV_CSS, WALK, WALK_CSS, site_nav, walk

DOCS = Path(__file__).resolve().parents[1] / "docs"
KEYS = {"explorer.html": "notebook", "report.html": "report", "pdd.html": "pdd"}
OLD = re.compile(r"<!--walk-->.*?<!--/walk-->", re.S); MENU = re.compile(r'<nav class="sitenav".*?</nav>', re.S)


def box_end(html, before):
    """Where the page's outer box (the .wrap or main that holds the menu) closes: the last </div> or </main> before `before`,
    not counting scripts, styles or comments."""
    hide = lambda m: " " * len(m.group(0))
    bare = re.sub(r"<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->", hide, html[:before], flags=re.S)
    k = max(bare.rfind("</div>"), bare.rfind("</main>"))
    assert k > html.index('class="wsheet"'), "no outer box after the menu"
    return k


def dress(rel, html):
    """rel: the page's path under docs/"""
    base = "../" * rel.count("/"); html = MENU.sub(lambda _: site_nav(KEYS.get(rel, ""), base), OLD.sub("", html), count=1)
    if rel in [w[0] for w in WALK]:
        top, end = walk(rel, base); wrap = lambda x: f"<!--walk-->{x}<!--/walk-->"
        sheet = rel not in NIGHT
        i = html.index("</nav>") + len("</nav>")
        html = html[:i] + wrap(f"<style>{WALK_CSS}{SKY_NAV_CSS}{SHEET_CSS if sheet else SITE_NAV_CSS}</style>{top}" + ('<div class="wsheet"><div class="wpage">' if sheet else "")) + html[i:]
        if not sheet:                               # the shared menu above the page's own links
            n = html.index("<nav"); html = html[:n] + wrap(site_nav("", base).replace('class="sitenav"', 'class="sitenav wtop"', 1)) + html[n:]
        if sheet:                                   # close the sheet where the page's own box closes
            k = box_end(html, html.index("<!--end-->") if "<!--end-->" in html else html.rindex("</body>"))
            html = html[:k] + wrap("</div></div>") + html[k:]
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
