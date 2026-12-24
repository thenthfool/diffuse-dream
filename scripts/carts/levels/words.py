"""The words under the game. Every number comes from out/."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import json
from pathlib import Path
import figure
OUT = Path(__file__).resolve().parents[3] / "runs" / "levels-lab" / "out"; G = ("jungle", "dungeon", "cave")
js = lambda n: json.loads((OUT / n).read_text()); rows = lambda n: [json.loads(l) for l in (OUT / n).read_text().splitlines() if l.strip()]
pc = lambda x: f"{100 * x:.0f}%"; of100 = lambda x: f"{100 * x:.0f}"
def window(title, note, body): return f'<section class="win"><div class="bar"><span>{title}</span><span>{note}</span></div><div class="in text">\n{body}\n</div></section>\n'
def body(base):
    T = {g: js(f"{base}-{g}-test.json") for g in G}; W = {g: js(f"without-{g}.json") for g in G}; any_ = {g: rows(f"any-{g}.jsonl") for g in ("dungeon", "cave")}; free = {g: sum(r["proper"] for r in any_[g]) / len(any_[g]) for g in any_}
    how = window("how it dreams", "", '''<p>To the model, a level is a page of 2,048 letters. <code>#</code> is a wall, <code>o</code> is a coin, <code>@</code> is where you start. It learned from ten thousand plain levels of each game by filling in blanks: hide some of the letters, guess them, look, get a little better. To dream, it starts with a page of question marks and fills them in, a few at a time.</p>
<p>The recipe is <a href="https://github.com/thenthfool/byte-diffusion">byte-diffusion</a>’s, which writes text that way. Each game has a small network of its own, a million numbers, and it runs right here in your browser.</p>
<p>Then a good player tries the level. That isn’t a model but a patient search: it tries one way after another until it gets to the flag, and plays its moves back as proof. Where it gets stuck, the model dreams that piece again. When it was too easy, say because you can get to the flag without the key, the model picks the things up and finds new places for them.</p>''')
    first = window("what comes first?", "", f'''<p>Our first dungeons were ruins. Walls had holes in them, and the flag lay on the wrong side of the door. A network three times as big and more practice helped only a little.</p>
<p>It helped to give the example dungeons their doorways in the middle of the walls, as Zelda does. What helped most was an order. Nobody draws a dungeon brick by brick, wherever the pencil happens to land. You decide which rooms are joined and where the lock goes, and the bricks follow. So now the model starts with the passages: the ten doorways of a dungeon, the three shafts of a cave. Then it draws the walls. Then it hangs the door, and only then does it look for places for the flag, the start and the key.</p>
<p>The same network with the same examples, but free to fill in its letters in any order, gets {of100(free["dungeon"])} dungeons in a hundred right, and {of100(free["cave"])} caves. With the order it gets {of100(T["dungeon"]["proper"][0])} and {of100(T["cave"]["proper"][0])}.</p>''')
    row = lambda name, cells, us=False: f'<tr{" class=you" if us else ""}><td>{name}</td>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
    table = '<table class="tab"><thead><tr><th>real levels in a hundred tries</th><th>jungle</th><th>dungeon</th><th>cave</th></tr></thead><tbody>'
    table += row("The model, straight from a blank page", [of100(T[g]["proper"][0]) for g in G], True) + row("The model, with up to eight repairs", [of100(T[g]["proper"][3]) for g in G], True)
    table += row("Columns cut from the examples and glued together, each one fitting the last", [of100(W[g]["chain 1"]["proper"]) for g in G]) + row("The same, each one fitting the last four", [of100(W[g]["chain 4"]["proper"]) for g in G])
    table += row("Letters thrown at random", [of100(W[g]["random"]["proper"]) for g in G]) + "</tbody></table>"
    know = window("does it know what a level is?", "", f'''<p>A level is real here if it has one start and one flag, the good player can finish it, and the way asks for something: a hundred tiles of jungle, a key for a door, or the boots.</p>
{table}
<p>A jungle is a row of small obstacles, so good glue does nearly as well. It even wins in the cave before repairs, but then the cave is mostly copied: {W["cave"]["chain 4"]["copied"]} of its 64 columns in a row come from a single example. Glue fails in the dungeon. A key only makes sense together with a door some rooms away.</p>
<p>The model doesn’t copy. In half of its jungles, the longest stretch shared with any of the ten thousand examples is {T["jungle"]["copied"][0]} columns of 128 or less. For new jungles from the program that made the examples it is {T["jungle"]["plain_copied"][0]}, too.</p>
<p>We also tried the obvious thing: show LLaDA, a language model eight thousand times bigger, two levels and ask for a third. Five tries a game gave five jungles, four dungeons and one cave that were right. Every one of them was one of the two levels we had shown it, with at most five tiles in a hundred changed.</p>
<p>That program is a hundred lines long, and if plain levels are all you want, you should use it. But it can’t finish a level that you began to paint, or mend one, or keep a jungle going ahead of you, and it never gets better at anything. The model does.</p>''')
    return how + first + know
SMALL = window("what these aren’t", "", '''<p>Only the map is dreamed. The rules, the pictures and the good player are ours. The games are small, too: eight rooms, one lock, no boss, no music. The model has never seen a real cartridge, only levels from our own little program, so its jungles are variations on ours and not on Pitfall’s.</p>
<p>And “harder” only means that the good player needs longer. Whether a level is any fun, we haven’t measured. That part is up to you.</p>
<p>We like levels for another reason. A poem can be good in a hundred ways, but a level can be checked: there is a way through, or there isn’t. That makes it a fine place to watch a model learn from its own dreams, which is what <a href="../">the rest of this site</a> is about.</p>''')
def climb(hard, anyone):
    """fresh levels after each round of practice: the middle one of 256"""
    unit = dict(jungle="jumps", dungeon="seconds", cave="seconds"); H, A, E = ({g: rows(f"{n}-{g}.jsonl") for g in G} for n in (hard, anyone, "evolve")); mid = lambda r: [x["effort"][1] for x in r]; d = lambda v, g: f"{v:.0f}" if g == "jungle" else f"{v:.1f}"
    charts = "".join(figure.small(g, unit[g] + " the good player needs", [("learning from the hardest", "m", mid(H[g])), ("learning from any that work", "a", mid(A[g]))]) for g in G)
    def fair(g):                                                      # the last round after which the model had had no more plays than the random changes
        c = 0; plays = sum(r["plays"] for r in E[g]); last = H[g][0]
        for r in H[g]:
            c += r["plays"]
            if c <= plays: last = r
        return d(last["chosen"], g)
    M = {n: {g: js(f"climb-{n}-{g}.json") for g in G} for n in ("model", "chance")}
    return window("can it get better than its examples?", "", f'''<p>The examples are all easy. So the model practises. It dreams 256 levels and the good player plays them. The hardest 500 so far are kept, the model learns from those for half a minute, and then it dreams again. Eight times over.</p>
<div class="climb">{charts}</div>{figure.legend([("m", "learning from the hardest"), ("a", "learning from any that work")])}
<p class="mute">The middle one of 256 freshly dreamed levels, after each round.</p>
<p>A fresh dungeon now takes the good player {d(H["dungeon"][-1]["effort"][1], "dungeon")} seconds instead of {d(H["dungeon"][0]["effort"][1], "dungeon")}, a cave {d(H["cave"][-1]["effort"][1], "cave")} instead of {d(H["cave"][0]["effort"][1], "cave")}, and a jungle {d(H["jungle"][-1]["effort"][1], "jungle")} jumps instead of {d(H["jungle"][0]["effort"][1], "jungle")}. If it learns from any level that works, hard or not, nothing changes. So it is the choosing that does it. There is a price: straight from a blank page, only about half of the caves are right after practice, against three quarters before.</p>
<p>Do you need a model for that? You could also change levels at random and keep the hardest. After eight rounds of that, 3,200 levels played, the middle one of the 500 kept dungeons takes {d(E["dungeon"][-1]["chosen"], "dungeon")} seconds. With the model and no more plays it takes {fair("dungeon")}. In the cave it is {d(E["cave"][-1]["chosen"], "cave")} against {fair("cave")}, and in the jungle {d(E["jungle"][-1]["chosen"], "jungle")} jumps against {fair("jungle")}, hardly a difference.</p>
<p>“Make it harder” works on one level: it dreams a piece again and keeps it if the good player needs longer. In the jungle, random changes do that just as well, but they leave litter behind. After forty tries a jungle had {M["chance"]["jungle"]["typos"][1]:.0f} spots that look like nothing in the examples. The model’s had {M["model"]["jungle"]["typos"][1]:.0f}.</p>
<p>We wrote down what we expected before each run. <a href="https://github.com/thenthfool/diffuse-dream/blob/main/PREDICTIONS.md">Quite a few guesses were wrong.</a></p>''')
