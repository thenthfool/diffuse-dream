"""Agent: Plover (Claude Code) · 2026-12-05

Split the built Dreamland page in two: docs/dreamland.html keeps the strongest dreams
(the long sit, the pull, Furrow's porch matrix and tide); docs/dreamland-more.html holds
the katamari, the doors and the Looping Labyrinth. Both share one script; the other
page's sections are hidden, not removed, so the shared JS still finds every element.

  python3 scripts/dreamland/split.py   (build.py calls it after writing dreamland.html)
"""
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[2] / "docs"
MORE = ("katamari", "labyrinth", "doors")
MAIN = ("sit", "pull", "porch", "tide", "questions")
LEAD_MAIN = ("A diffusion language model dreams by forgetting part of a short passage and filling it back in, round after round. "
             "Four experiments, each with its question, setup and finding up front.</p>"
             '<ul class="glance col">'
             "<li><b>The long sit.</b> Left alone, a dream digs deeper into what it began as; one froze into a loop, one sank into despair.</li>"
             "<li><b>Pulled toward calm.</b> Tilting word choices reaches calm only by changing the subject, and past λ2 it breaks the text.</li>"
             "<li><b>The porch matrix.</b> A friend from the first round kept an empty dream a dream; on a loop it cut both ways.</li>"
             "<li><b>The tide.</b> Forgetting more breaks a loop, but only by erasing it; the dream lands in a new loop.</li>"
             '</ul><p class="lead col" hidden>')
LEAD_MORE = ("Side rooms from the same nights: a dreamer that rolls up a ball of its memories, walks it through doors into new worlds, "
             "and a labyrinth where visitors try to talk a looping dream out of its loop. Rougher than the main journal, kept for the record.")


def split(html):
    nav_a = re.compile(r'\s*<a href="#(\w+)"><span class="t">.*?</a>')

    def page(keep_nav, hide, lead, extra_link, title):
        h = nav_a.sub(lambda m: m.group(0) if m.group(1) in keep_nav else "", html)
        h = re.sub(r'(<p class="lead col">).*?(</p>)', lambda m: m.group(1) + lead + m.group(2), h, count=1, flags=re.S)
        h = h.replace('<nav class="index" aria-label="Sections">', '<nav class="index" aria-label="Sections">' + extra_link, 1)
        h = h.replace("</style>", "#" + ",#".join(hide) + "{display:none!important}</style>", 1)
        return re.sub(r"<title>.*?</title>", f"<title>{title}</title>", h, count=1)

    more_link = '\n      <a href="dreamland-more.html"><span class="t">More dreams →</span><span class="d">The katamari, the doors, the labyrinth</span></a>'
    back_link = '\n      <a href="dreamland.html"><span class="t">← Dreamland</span><span class="d">The main journal</span></a>'
    main = page(MAIN, MORE, LEAD_MAIN, "", "Dreamland Night Journal")
    main = main.replace('<nav class="index" aria-label="Sections">', '<nav class="index" aria-label="Sections">', 1)
    main = re.sub(r'(<nav class="index"[^>]*>.*?)(\s*</nav>)', lambda m: m.group(1) + more_link + m.group(2), main, count=1, flags=re.S)
    more = page(MORE, MAIN, LEAD_MORE, back_link, "Dreamland: more dreams")
    more = more.replace("<h1>Dreamland</h1>", "<h1>Dreamland: more dreams</h1>", 1)
    more = more.replace('href="#porch"', 'href="dreamland.html#porch"').replace('href="#tide"', 'href="dreamland.html#tide"')
    more = re.sub(r'\s*<a href="https://thenthfool[^"]*carts[^"/]*/">.*?</a>', "", more, count=1, flags=re.S)
    return main, more


def main():
    src = DOCS / "dreamland.html"
    html = src.read_text()
    if "dreamland-more.html" in html:
        raise SystemExit("dreamland.html is already split; rebuild it with build.py first")
    a, b = split(html)
    src.write_text(a)
    (DOCS / "dreamland-more.html").write_text(b)
    print("split dreamland.html", len(a), "and dreamland-more.html", len(b))


if __name__ == "__main__":
    main()
