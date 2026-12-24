"""python3 build_levels.py OUT_FOLDER : puts the page for dreamed levels together, from the parts in this folder and the results in out/"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import base64, json, re, sys
from pathlib import Path
from pack import pack
CODE = Path(__file__).resolve().parent; ROOT = CODE.parents[2]; HERE = ROOT / "runs" / "levels-lab"; OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "docs" / "carts"); CSS = Path(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else ROOT / "scripts" / "carts" / "arcade.css"
read = lambda n: (ROOT / "carts" / n if n == "levels.js" else CODE / n).read_text()
rows = lambda p: [json.loads(l) for l in open(p)]
about = dict(jungle="Run to the right and jump over what is in the way. Landing on a creature gets rid of it.",
    dungeon="Find the key, push the door open with it, and get to the flag. Don’t touch the ghosts.",
    endless="This jungle has no flag and no end. While you run, the model dreams the next stretch, and the good player checks that there is a way through.",
    cave="The flag is up on a ledge too high to reach. Somewhere there are boots that let you jump higher.")
keys = dict(jungle="Arrows to run, space to jump. Hold it for a higher jump.", dungeon="Arrows to walk.", cave="Arrows to run, space to jump. Hold it for a higher jump.")
hint = dict(jungle="Or paint on the map yourself. Hide a stretch, and the model fills it in so that one can get through.",
    dungeon="Or paint on the map yourself. Rub out a few walls, and the model works out where the doorways have to be.",
    cave="Or paint on the map yourself. Hide a shaft, and the model finds another way down.")
def build(first, shelf, models, lede, body):
    """models: list of (name on the page, label, name in models/). Every game has its own network"""
    files, games = {}, ("jungle", "dungeon", "cave")
    for name, label, which in models:
        files[name] = {g: f"levels-{name}-{g}.bin" for g in games}
        for g in games: pack(HERE / "models" / f"{which}-{g}.npz", OUT / files[name][g])
    size = [(OUT / f).stat().st_size / 1e6 for v in files.values() for f in v.values()]
    data = dict(shape=dict(jungle=[16, 128], dungeon=[32, 64], cave=[32, 64]), first=first, shelf=shelf, files=files, size=round(max(size), 1), who=[[n, label] for n, label, _ in models], about=about, hint=hint, keys=keys, code=base64.b64encode((CODE / "dreamer.wasm").read_bytes()).decode())
    s = read("levels.html").replace("/*CSS*/", CSS.read_text()).replace("/*LEDE*/", lede).replace("/*BODY*/", body)
    s = s.replace("/*ENGINE*/", read("levels.js") + "\n" + read("dreamer.js").replace("'use strict';\n", "")).replace("/*WORKER*/", read("levels_worker.js")).replace("/*VIEW*/", read("levels_view.js"))
    s = s.replace("/*JS*/", read("levels_page.js")).replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    assert not re.search(r"\{\{\w+\}\}|/\*[A-Z]+\*/", s), re.search(r"\{\{\w+\}\}|/\*[A-Z]+\*/", s)
    (OUT / "levels.html").write_text(s); print(OUT / "levels.html", round(len(s.encode()) / 1000), "kB,", [round(1000 * v) for v in size], "kB of numbers")
def pages(base, chosen):
    """chosen: numbers of levels in out/BASE-GAME.jsonl. The first one is on the screen when somebody comes in, the others are on the shelf"""
    from dream.levels import judge, proper
    out = {}
    for g, n in chosen.items():
        r = rows(HERE / "out" / f"{base}-{g}.jsonl"); t = [r[i]["text"] for i in n]; v = judge([dict(game=g, text=x, need=True) for x in t]); assert all(proper(g, q) for q in v), g
        out[g] = [dict(text=x, won=True, frames=q["frames"], jumps=q["jumps"], opened=q.get("opened") or 0, boots=bool(q.get("needs")), tape=None) for x, q in zip(t, v)]
    return {g: v[0] for g, v in out.items()}, {g: v[1:] for g, v in out.items()}
if __name__ == "__main__":
    import figure, words
    n = {}                                                            # the first proper ones, whatever they look like
    for g in ("jungle", "dungeon", "cave"): n[g] = [i for i, r in enumerate(rows(HERE / "out" / f"hard-8-{g}.jsonl")) if r["effort"]][:5 if g == "jungle" else 7]
    first, shelf = pages("hard-8", n)
    lede = "Can a diffusion model dream a whole level of a game? Yes, if the game is small. These three are little cousins of Pitfall, Adventure and Montezuma’s Revenge, from the years before Mario, Zelda and Metroid. Press the button, watch a level appear, and play it."
    build(first, shelf, [("plain", "before practice", "good"), ("practised", "after practice", "practised")], lede, "<style>" + figure.CSS + "</style>" + words.body("good") + words.climb("hard", "anyone") + words.SMALL)
