// Agent: Plover (Claude Code) · 2026-12-23
// Is there a game in this cart? run.js asks whether the buttons change the picture. This asks whether playing WELL pays.
//
// Complete state (the idea is from stable-envs, github.com/galilai-group/stable-envs): save() copies everything a cart
// needs to carry on: p, things, score, lives, t, any variable declared outside the functions, and the position in the
// random numbers, keeping links between objects (the fish on the hook is also in `things`). load() puts it back. So a
// player can try many futures from one moment without replaying the game up to it. --check tests that a restored cart
// carries on exactly: same buttons, same pictures.
//
// Every player gets the same 600 frames, on three rnd seeds that the judge and the tuner do not use.
// Seven of them never look at the screen:
//   idle     presses nothing
//   held     holds one button down the whole time (five players, one per button)
//   random   holds random buttons for 6–20 frames (the mean of 8 runs per seed)
// and one does:
//   planner  knows the rules but not the dice. Every 8 frames it tries 15 plans in the real cart, from this exact moment but
//            with other random numbers than the ones that will really come: all of them for 64 frames, then its last plan and the
//            best 4 others for 128 frames, twice more. The plans: its last one, 5 small changes to it, 5 single buttons held down, 4 fresh ones.
//            It plays 8 frames of the winner.
// A run's result = points gained − 5 per life lost (a game over counts as a life). One frame can give at most 20 points.
//   lead     planner − the best of the seven blind players, as means over the seeds
//   beats    share of the 24 random runs it does better than (a tie counts half)
//   game     lead ≥ 2, ahead of that rival on every seed, and beats ≥ .8
// The rule and the player were set on the 18 hand-made games and five fakes (points on a timer, luck, two dice games, no
// points), then frozen before any dreamed cart was read: 17 of 18 pass (hop ties with holding jump on one seed), and
// the three luck fakes pass 0 of 72 times.
//
// Guesses, written before running this on the saved runs (carts-1 and carts-2, 317 playable children):
//   K2  at least a quarter of the playable children have no game in them
//   K3  novelty, which picks the parents, says little about it: |rank correlation| with lead under .3 in both runs
//   K4  in carts-1 the share with a game is lower in generations 21–30 than in 1–10 (nothing selects for it)
//   K5  every playable cart can be restored exactly
//
//   node carts/play.js cart.js [more.js ...] [--check]   → one JSON line per cart
const fs = require("fs");
const vm = require("vm");
const path = require("path");
const Cart = require("./console.js");
const CONSOLE_SRC = fs.readFileSync(path.join(__dirname, "console.js"), "utf8");
const FRAMES = 600, SEEDS = [4041, 5053, 6067], LIFE = 5;

// Names declared at the top level of the cart (outside its functions).
function topLevel(src) {
  const out = [];
  for (const m of src.matchAll(/^(let|const|var)\s+([^;\n]*)/gm)) {
    let depth = 0, part = "";
    const parts = [];
    for (const ch of m[2]) { if ("([{".includes(ch)) depth++; if (")]}".includes(ch)) depth--; if (ch === "," && !depth) { parts.push(part); part = ""; } else part += ch; }
    parts.push(part);
    for (const q of parts) { const n = /^\s*([A-Za-z_$][\w$]*)/.exec(q); if (n) out.push([n[1], m[1] === "const"]); }
  }
  return out;
}

// Cart.wrap's closure, with save() and load() added to what it returns.
function withState(wrapped, src) {
  const vars = topLevel(src), free = ["p", "things", "score", "lives", "t", ...vars.filter(([, c]) => !c).map(([n]) => n)], fixed = vars.filter(([, c]) => c).map(([n]) => n);
  const at = wrapped.lastIndexOf("return { frame()");
  if (at < 0) throw new Error("console.js changed: no frame() to extend");
  const extra = `return { save() { return __copy({ free: [${free.join(", ")}], fixed: [${fixed.join(", ")}] }); },
    tick() { t++; move(); step(); hit(); spawn(); },
    eyes() { return [p, things]; },
    load(z) { const live = [${fixed.join(", ")}], q = __copy(z, live); [${free.join(", ")}] = q.free; },
    frame()`;
  return wrapped.slice(0, at) + extra + wrapped.slice(at + "return { frame()".length);
}

// Everything below runs inside the cart's own context; only numbers and strings cross.
const LIB = `
  // Deep copy that keeps links. With \`live\`, objects held in a const go back into the same const objects.
  globalThis.__copy = function (v, live) {
    const seen = new Map();
    const go = (x) => {
      if (x === null || typeof x !== "object") return x;
      if (seen.has(x)) return seen.get(x);
      const y = Array.isArray(x) ? [] : Object.create(Object.getPrototypeOf(x));
      seen.set(x, y); for (const k of Object.keys(x)) y[k] = go(x[k]); return y;
    };
    if (live) v.fixed.forEach((x, i) => { const o = live[i]; if (x !== null && typeof x === "object") seen.set(x, o); });
    const out = go(v);
    if (live) v.fixed.forEach((x, i) => { const o = live[i]; if (x !== null && typeof x === "object") { for (const k of Object.keys(o)) delete o[k]; if (Array.isArray(o)) o.length = 0; for (const k of Object.keys(x)) o[k] = go(x[k]); } });
    return out;
  };
  globalThis.__lib = (function () {
    const FRAMES = ${FRAMES}, LIFE = ${LIFE}, nop = () => {};
    function rng(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
    function fresh(seed, pictures) {
      const m = Cart.makeConsole(seed), a = m.api, r = { s: (seed >>> 0) || 1 };
      a.rnd = (n) => { let s = r.s; s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; r.s = s; return (s / 4294967296) * (n === undefined ? 1 : n); };
      if (!pictures) { a.cls = nop; a.rect = nop; a.pset = nop; a.num = nop; }
      return { cart: __make(...Cart.API_NAMES.map((k) => a[k])), b: m.buttons, pictures, px: new Uint32Array(m.fb.buffer), r, s: 0, l: null, points: 0, lost: 0 };
    }
    function save(g) { return { z: g.cart.save(), r: g.r.s, s: g.s, l: g.l, points: g.points, lost: g.lost }; }
    function load(g, q) { g.cart.load(q.z); g.r.s = q.r; g.s = q.s; g.l = q.l; g.points = q.points; g.lost = q.lost; }
    // Most carts only draw in draw(). Where 600 frames of random play end in exactly the same state without it, skip it.
    let skip = false;
    function trydraw() {
      const run = (q) => { skip = q; const g = random(97, 98), z = JSON.stringify(g.cart.save()); return z + g.r.s + "|" + g.points + "|" + g.lost; };
      let same = false; try { same = run(false) === run(true); } catch (e) { /* links that JSON cannot follow */ }
      skip = same; return same;
    }
    function frame(g, mask) {
      for (let i = 0; i < 5; i++) g.b[i] = !!(mask >> i & 1);
      if (skip && !g.pictures) g.cart.tick(); else g.cart.frame();
      const st = g.cart.state(), s = Number.isFinite(+st.score) ? +st.score : 0, l = Number.isFinite(+st.lives) ? +st.lives : 0;
      if (g.l === null) { g.l = l; g.s = 0; }
      if (s > g.s) g.points += Math.min(20, s - g.s);
      if (l < g.l) g.lost += Math.min(3, g.l - l);
      else if (l > g.l && s < g.s) g.lost += 1;                 // game over: the cart restarted itself
      g.s = s; g.l = l;
    }
    const worth = (g) => g.points - LIFE * g.lost;
    function press(r, p) { let m = 0; for (let i = 0; i < 5; i++) if (r() < p) m |= 1 << i; if ((m & 3) === 3) m &= r() < .5 ? ~1 : ~2; if ((m & 12) === 12) m &= r() < .5 ? ~4 : ~8; return m; }
    function held(seed, mask) { const g = fresh(seed); for (let f = 0; f < FRAMES; f++) frame(g, mask); return g; }
    function random(seed, ps) {
      const g = fresh(seed), r = rng(ps); let hold = 0, m = 0;
      for (let f = 0; f < FRAMES; f++) { if (hold-- <= 0) { hold = 6 + Math.floor(r() * 14); m = press(r, .3); } frame(g, m); }
      return g;
    }
    // pilot(g, ps) says which buttons to hold for the next 8 frames of g. It tries its plans in g itself, then puts g back; or in
    // h, a second copy of the same cart that draws nothing (the page does this, so that the picture stays still).
    const STEP = 8, SEG = 16;
    function pilot(g, ps, h) {
      const r = rng(ps), real = g, die = () => 1 + Math.floor(r() * 4294967294);
      const some = () => { const q = []; let m = press(r, .35); for (let i = 0; i < SEG; i++) { if (r() < .3) m = press(r, .35); q.push(m); } return q; };
      let last = some(); g = h || g;
      return () => {
        const at = save(real), plans = [last];
        for (let k = 0; k < 5; k++) { const q = last.slice(), i = Math.floor(r() * r() * SEG), n = 1 + Math.floor(r() * 5), m = press(r, .35); for (let j = i; j < Math.min(SEG, i + n); j++) q[j] = m; plans.push(q); }
        for (const m of [1, 2, 4, 8, 16]) plans.push(new Array(SEG).fill(m));
        for (let k = 0; k < 4; k++) plans.push(some());
        const value = (q, d, segs) => {                        // sooner is a little better
          load(g, at); g.r.s = d; let sum = 0;
          for (let i = 0; i < segs; i++) { for (let j = 0; j < STEP; j++) frame(g, q[i]); sum += worth(g); }
          return worth(g) + .1 * sum / segs;
        };
        const d0 = die(), d1 = die(), d2 = die();
        const top = plans.map((q, i) => [value(q, d0, SEG / 2) + r() * 1e-6 + (i ? 0 : 1e9), q]).sort((a, b) => b[0] - a[0]).slice(0, 5);
        const pick = top.map(([, q]) => [value(q, d1, SEG) + value(q, d2, SEG) + r() * 1e-6, q]).sort((a, b) => b[0] - a[0])[0][1];
        load(g, at);
        last = pick.slice(1).concat(r() < .7 ? pick[SEG - 1] : press(r, .35));
        return pick[0];
      };
    }
    function planner(seed, ps) {
      const g = fresh(seed), next = pilot(g, ps), taken = []; let seen = 0;
      for (let f = 0; f < FRAMES; f += STEP) {
        const m = next();
        for (let j = 0; j < STEP && taken.length < FRAMES; j++) { frame(g, m); taken.push(m); }
        const o = g.cart.save().free[0]; if (o && o.x + (o.w || 1) > 0 && o.x < Cart.W && o.y + (o.h || 1) > 0 && o.y < Cart.H) seen += STEP / FRAMES;
      }
      g.taken = taken; g.seen = seen; return g;
    }
    // The seven blind players on one seed (the i-th of SEEDS), each as points and lives lost; random is the mean of its 8 runs.
    function blind(seed, i) {
      const pl = (g) => ({ points: g.points, lost: g.lost }), out = { idle: pl(held(seed, 0)) }, q = [0,1,2,3,4,5,6,7].map((k) => random(seed, 900 + 31 * i + k));
      ["left", "right", "up", "down", "fire"].forEach((n, k) => { out[n] = pl(held(seed, 1 << k)); });
      out.random = { points: q.reduce((a, g) => a + g.points, 0) / 8, lost: q.reduce((a, g) => a + g.lost, 0) / 8 }; return out;
    }
    // A restored cart must carry on exactly: play 150 frames, save, play 150, wander off for 60, restore, play the same 150.
    function check(seed) {
      const r = rng(seed + 5), g = fresh(seed, true), tape = Array.from({ length: 300 }, () => 0); let m = 0;
      for (let f = 0; f < 300; f++) { if (f % 9 === 0) m = press(r, .35); tape[f] = m; }
      const shot = () => { let h = 2166136261; for (let i = 0; i < g.px.length; i++) h = Math.imul(h ^ g.px[i], 16777619) ^ h >>> 13; const st = g.cart.state(); return h + "|" + st.score + "|" + st.lives + "|" + st.n + "|" + st.t; };
      for (let f = 0; f < 150; f++) frame(g, tape[f]);
      const at = save(g), a = [], b = [];
      for (let f = 150; f < 300; f++) { frame(g, tape[f]); a.push(shot()); }
      for (let f = 0; f < 60; f++) frame(g, press(r, .5));
      load(g, at); for (let f = 150; f < 300; f++) { frame(g, tape[f]); b.push(shot()); }
      load(g, at); let twice = true; for (let f = 150; f < 300; f++) { frame(g, tape[f]); if (shot() !== a[f - 150]) twice = false; }
      const i = a.findIndex((x, k) => x !== b[k]); return { exact: i < 0 && twice, first: i };
    }
    // The judge's test for playable (carts/run.js), on its own seeds, without its 50 ms clock on each frame: on a busy machine
    // that clock fails good carts. Random buttons must change at least 30% of frames; no 120 still frames; not mostly blank.
    function playable() {
      const r = rng(12345), a = fresh(7, true), b = fresh(7, true); let hold = 0, m = 0, still = 0, cur = 0, blank = 0, differ = 0, last = null;
      for (let f = 0; f < FRAMES; f++) {
        if (hold-- <= 0) { hold = 6 + Math.floor(r() * 14); let q = 0; for (let i = 0; i < 5; i++) if (r() < .3) q |= 1 << i; if ((q & 3) === 3) q &= r() < .5 ? ~1 : ~2; m = q; }
        frame(a, m); frame(b, 0); const px = a.px; let same = true, one = true, eq = true;
        for (let i = 0; i < px.length; i++) { if (last && px[i] !== last[i]) same = false; if (px[i] !== b.px[i]) eq = false; if (px[i] !== px[0]) one = false; }
        if (last && same) cur++; else cur = 0; still = Math.max(still, cur); if (one && (px[0] & 255) === (px[0] >>> 8 & 255)) blank++; if (!eq) differ++; last = px.slice();
      }
      return differ / FRAMES >= .3 && still < 120 && blank / FRAMES < .5;
    }
    const show = (g) => ({ worth: worth(g), points: g.points, lost: g.lost });
    return { playable, fresh, frame, save, load, held, random, pilot, planner, blind, check, show, trydraw, worth, STEP };
  })();`;

function context(src) {
  if (/\bimport\s*\(|\brequire\b|\bprocess\b/.test(src)) throw new Error("uses import, require or process");
  const ctx = vm.createContext(Object.create(null), { codeGeneration: { strings: false, wasm: false } });
  new vm.Script(CONSOLE_SRC).runInContext(ctx, { timeout: 2000 });
  ctx.__src = src;
  const names = vm.runInContext("Cart.API_NAMES.join(',')", ctx), wrapped = vm.runInContext("Cart.wrap(__src)", ctx, { timeout: 2000 });
  new vm.Script(LIB).runInContext(ctx, { timeout: 2000 });
  new vm.Script(`globalThis.__make = function(${names}){ ${withState(wrapped, src)} };`).runInContext(ctx, { timeout: 2000 });
  return ctx;
}

function play(src, { seeds = SEEDS, timeout = 90000 } = {}) {
  let runs;
  try {
    const ctx = context(src);
    vm.runInContext("__lib.trydraw()", ctx, { timeout });
    runs = JSON.parse(vm.runInContext(`JSON.stringify([${seeds.map((s) => s | 0).join(",")}].map((s, i) => { const L = __lib, g = L.planner(s, 77 + i);
      return { idle: L.show(L.held(s, 0)), held: [1,2,4,8,16].map((m) => L.show(L.held(s, m))), random: [0,1,2,3,4,5,6,7].map((k) => L.show(L.random(s, 900 + 31 * i + k))), planner: L.show(g), seen: g.seen, tape: String.fromCharCode(...g.taken.map((m) => 48 + m)) }; }))`, ctx, { timeout }));
  } catch (e) { return { ok: false, error: String(e && e.message || e).slice(0, 200) }; }
  const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length, r2 = (x) => Math.round(x * 100) / 100;
  const blind = { idle: runs.map((r) => r.idle.worth), random: runs.map((r) => mean(r.random.map((q) => q.worth))) };
  ["left", "right", "up", "down", "fire"].forEach((k, i) => { blind[k] = runs.map((r) => r.held[i].worth); });
  const rival = Object.keys(blind).reduce((a, b) => (mean(blind[b]) > mean(blind[a]) ? b : a));
  const d = runs.map((r, i) => r.planner.worth - blind[rival][i]), lead = mean(d), se = Math.sqrt(mean(d.map((x) => (x - lead) ** 2)) / (d.length - 1));
  const beats = mean(runs.flatMap((r) => r.random.map((q) => (r.planner.worth > q.worth ? 1 : r.planner.worth === q.worth ? .5 : 0))));
  const avg = (f) => ({ points: r2(mean(runs.map((r) => f(r).points))), lost: r2(mean(runs.map((r) => f(r).lost))) });
  return {
    ok: true, game: lead >= 2 && d.every((x) => x > 0) && beats >= .8, lead: r2(lead), se: r2(se), beats: r2(beats), rival, leads: d.map(r2), seen: r2(mean(runs.map((r) => r.seen))),
    planner: avg((r) => r.planner), random: avg((r) => ({ points: mean(r.random.map((q) => q.points)), lost: mean(r.random.map((q) => q.lost)) })), idle: avg((r) => r.idle),
    tapes: runs.map((r) => r.tape.replace(/(.)\1*/g, (m, c) => c + m.length + " ").trim()),
  };
}
function check(src, seeds = [11, 12]) {
  try { const ctx = context(src); return seeds.map((s) => JSON.parse(vm.runInContext(`JSON.stringify(__lib.check(${s | 0}))`, ctx, { timeout: 20000 }))); }
  catch (e) { return [{ exact: false, error: String(e && e.message || e).slice(0, 160) }]; }
}

// For the arcade page (scripts/carts/build_arcade.py): PAGE is the code its sandboxed frame needs, so the page plays a cart
// exactly as this file does; replay says what a tape scores.
const unroll = (tape) => tape.split(" ").map((x) => x[0].repeat(+x.slice(1))).join("");
const maker = (src) => `function(${Cart.API_NAMES.join(", ")}){ ${withState(Cart.wrap(src), src)} }`;
const PAGE = [topLevel, withState].map(String).join("\n") + `\nconst maker = ${maker};\n` + LIB;
const replay = (src, seed, tape) => JSON.parse(vm.runInContext(`(function () { const L = __lib, g = L.fresh(${seed | 0}, true), q = ${JSON.stringify(unroll(tape))};
  for (let i = 0; i < q.length; i++) L.frame(g, q.charCodeAt(i) - 48); return JSON.stringify({ points: g.points, lost: g.lost }); })()`, context(src), { timeout: 60000 }));
const blind = (src, i) => JSON.parse(vm.runInContext(`JSON.stringify(__lib.blind(${SEEDS[i]}, ${i | 0}))`, context(src), { timeout: 60000 }));
const playable = (src) => { try { return vm.runInContext("__lib.playable()", context(src), { timeout: 60000 }); } catch (e) { return false; } };

const shots = (src, seed, tape, at) => JSON.parse(vm.runInContext(`(function () { const L = __lib, g = L.fresh(${seed | 0}, true), q = ${JSON.stringify(tape)}, at = [${at.map(Number)}], out = [];
  for (let i = 0; i < q.length; i++) { L.frame(g, q.charCodeAt(i) - 48); if (at.includes(i)) { const b = new Uint8Array(g.px.buffer); let t = ""; for (let k = 0; k < b.length; k++) t += String.fromCharCode(48 + (b[k] & 7)); out.push(t); } } return JSON.stringify(out); })()`, context(src), { timeout: 30000 }));
module.exports = { play, playable, check, replay, blind, unroll, shots, context, SEEDS, PAGE };
if (require.main === module) {
  const args = process.argv.slice(2), test = args.includes("--check");
  for (const f of args.filter((a) => a !== "--check")) {
    const src = fs.readFileSync(f, "utf8");
    if (test) { const c = check(src); console.log(JSON.stringify({ cart: path.basename(f), exact: c.every((x) => x.exact), ...(c.every((x) => x.exact) ? {} : { runs: c }) })); }
    else console.log(JSON.stringify({ cart: path.basename(f), ...play(src) }));
  }
}
