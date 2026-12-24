"""Agent: Plover (Claude Code) · 2026-12-24
Crosses without a model: the player and the physics of one small world with the things and the goal of another, by the fixed rule
in dream/worlds.py (mix). No GPU; about ten minutes.

  python3 scripts/carts/cross.py          all 72 pairs of ten worlds, with report cards, in runs/worlds-crosses; and the 25 that the
                                          model's twists start from, in runs/worlds-parents
  python3 scripts/carts/cross.py --merge  the same, and then every dream run so far and the crosses as one run, for build_arcade.py:
                                          runs/worlds-all. a-, b-, c-... stand for worlds-1, -2, -3...
  python3 scripts/carts/cross.py --learn  also train the small agent of carts/learn.js in every world there that can be won (of the
                                          crosses, only in the parents): learn.json. About half a minute a world

A pair is a parent if it can be won, its player has no goal of its own (a pole to balance is enough to win any world) and the score
doesn't run away. Parents get a plain first line, because the model reads it: "rocket arm" made it dream about arms.
"""
import argparse, concurrent.futures as cf, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from dream.worlds import mix, title  # noqa: E402

TITLES = {
    "cup+pusht": "shove: push the T onto its shadow with the cup", "cup+reacher": "lamps: move the cup to the light before it goes out",
    "cup+slide": "nudge: knock the puck with the cup so that it stops inside the ring", "mountain+reacher": "climber: rock the weak car up the hill and reach the light before it goes out",
    "pusht+cup": "yoyo: move the dot so that the ball on its string swings up, and catch it", "pusht+mountain": "flag: move the dot to the flag",
    "pusht+reacher": "fireflies: move the dot to the light before it goes out", "pusht+slide": "billiards: knock the puck with the dot so that it stops inside the ring",
    "reacher+cup": "fisher: turn the robot arm so that the ball on its string swings up, and catch it", "reacher+mountain": "flagpole: turn the robot arm until its hand touches the flag",
    "rocket+cup": "wrecker: fly the rocket so that the ball on its string swings up, and catch it", "rocket+mountain": "outpost: fly the rocket to the flag before the fuel runs out",
    "rocket+pusht": "tug: fly the rocket and push the T onto its shadow", "rocket+reacher": "beacon: fly the rocket to the light before it goes out",
    "rocket+rooms": "canyon: fly the rocket through the gap in the wall to the green mark", "rocket+slide": "hockey: bump the puck with the rocket so that it stops inside the ring",
    "rocket+traffic": "flyover: fly the rocket over the traffic without touching a car", "rooms+cup": "pendant: walk the dot so that the ball on its string swings up, and catch it",
    "rooms+mountain": "flag walk: walk the dot to the flag", "rooms+reacher": "lamplighter: walk the dot to the light before it goes out",
    "slide+cup": "wrecking ball: slide the block so that the ball on its string swings up, and catch it", "slide+mountain": "delivery: slide the block to the flag",
    "slide+reacher": "spotlight: slide the block to the light before it goes out", "slide+rooms": "doorway: slide the block through the door to the green mark",
    "traffic+cup": "jet ball: fire the jets of the car so that the ball on its string swings up, and catch it"}


def rows(path):
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def card(f):
    r = subprocess.run(["nice", "node", str(ROOT / "carts" / "card.js"), str(f)], capture_output=True, text=True, timeout=900)
    return {**json.loads(next((l for l in r.stdout.splitlines() if l.startswith("{")), '{"runs": false, "error": "no report"}')), "world": f.stem}


def crosses(runs):
    D, P = runs / "worlds-crosses", runs / "worlds-parents"
    W = {f.stem: f.read_text() for f in sorted((ROOT / "carts" / "worlds").glob("*.js"))}
    for d in (D, P):
        d.mkdir(parents=True, exist_ok=True)
    for x in W:
        for y in W:
            m = mix(W[x], W[y], f"{x} + {title(W[y])}") if x != y else None
            if m:
                (D / f"{x}+{y}.js").write_text(m)
    have = {d["world"] for d in rows(D / "cards.jsonl")}               # graded before
    with cf.ThreadPoolExecutor(4) as ex, (D / "cards.jsonl").open("a") as out:
        for d in ex.map(card, [f for f in sorted(D.glob("*.js")) if f.stem not in have]):
            out.write(json.dumps(d) + "\n"); out.flush()
    C = rows(D / "cards.jsonl"); good = [d for d in C if d.get("solvable") and d["world"].split("+")[0] not in ("cartpole", "pendulum") and d["lead"] <= 500]
    for d in good:
        (P / f"{d['world']}.js").write_text(f"// {TITLES[d['world']]}\n" + (D / f"{d['world']}.js").read_text().split("\n", 1)[1])
    (P / "cards.jsonl").write_text("".join(json.dumps(d) + "\n" for d in good))
    print(len(C), "crosses:", sum(bool(d.get("runs")) for d in C), "run,", sum(bool(d.get("solvable")) for d in C), "can be won,", len(good), "are parents")
    return C


def merge(runs, C):
    out = runs / "worlds-all"; (out / "carts").mkdir(parents=True, exist_ok=True); done = []
    number = lambda p: int(p.name.split("-")[1])
    pre = lambda name, i: "abcdefghijklmnopqrstuvwxyz"[int(name.split("-")[1]) - 1] + "-" + i
    for r in sorted((p for p in runs.glob("worlds-[0-9]*") if (p / "lineage.jsonl").exists()), key=number):
        L = rows(r / "lineage.jsonl")
        new = {d["id"]: pre(d["from"], d["id"]) if d.get("from") else d["id"] if d["op"] in ("seed", "rule") else pre(r.name, d["id"]) for d in L}
        for d in L:
            if d.get("from") or d["op"] == "rule" or d["op"] == "seed" and number(r) > 1:
                continue
            f = r / "carts" / f"{d['id']}.js"
            if f.exists():
                shutil.copy(f, out / "carts" / f"{new[d['id']]}.js")
            op = "swap" if d["op"] == "cross" and number(r) < 3 else d["op"]       # in the first two runs whole functions were swapped at random
            done.append({**d, "id": new[d["id"]], "run": r.name, "parents": [new.get(p, p) for p in d["parents"]], "op": op})
    for d in C:
        i = d["world"]; f = next(p for p in (runs / "worlds-parents" / f"{i}.js", runs / "worlds-crosses" / f"{i}.js") if p.exists())
        shutil.copy(f, out / "carts" / f"{i}.js"); done.append({**d, "id": i, "run": "rule", "op": "rule", "parents": i.split("+"), "title": title(f.read_text())})
    (out / "lineage.jsonl").write_text("".join(json.dumps(d) + "\n" for d in done))
    print(len(done), "worlds in", out, {o: sum(d["op"] == o for d in done) for o in dict.fromkeys(d["op"] for d in done)})


def learn(run, parents):
    f = run / "learn.json"; got = json.loads(f.read_text()) if f.exists() else {}
    ids = [d["id"] for d in rows(run / "lineage.jsonl") if d.get("solvable") and (d["op"] != "rule" or (parents / f"{d['id']}.js").exists())]
    train = lambda i: json.loads(subprocess.run(["nice", "node", str(ROOT / "carts" / "learn.js"), str(run / "carts" / f"{i}.js")], capture_output=True, text=True, timeout=1800).stdout or '{"learns": null}')
    todo = [i for i in ids if i not in got]
    with cf.ThreadPoolExecutor(2) as ex:
        for i, r in zip(todo, ex.map(train, todo)):
            got[i] = r; f.write_text(json.dumps(got))
    print("the agent learned", sum(got[i].get("learns") is True for i in ids), "of", len(ids))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--merge", action="store_true"); ap.add_argument("--learn", action="store_true"); ap.add_argument("--runs", default=str(ROOT / "runs")); a = ap.parse_args()
    C = crosses(Path(a.runs))
    if a.merge or a.learn:
        merge(Path(a.runs), C)
    if a.learn:
        learn(Path(a.runs) / "worlds-all", Path(a.runs) / "worlds-parents")
