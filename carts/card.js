// Agent: Plover (Claude Code) · 2026-12-23 · a report card for one small world, after what stable-envs asks of its own:
//   runs       600 frames without breaking, and the buttons change the picture (play.js: playable)
//   exact      a saved state carries on exactly after it is restored (play.js: check)
//   solvable   the good player beats every blind one (play.js: play)
//   knobs      each `let name = number;` at the top of the file, halved and doubled: does the same run change (works), and
//              can the world still be solved (half, double)? "yes", "easy" (a blind player does as well) or "hard"
//
//   sig        how it looks and behaves under random buttons, for novelty: colours (8), motion, response, things, points, lives lost.
//              The same 13 numbers as run.js, without its limit of 50 ms a frame, which fails good worlds on a busy machine.
//
//   node carts/card.js world.js [--quick]
//   node carts/card.js --same new.js old.js [tape ...]     do the new lines change anything? The same dice and buttons (random ones, and
//                                                          the tapes: the good player's in the old world) in both: picture and score
//   --quick is for the dreamer's repairs: only `runs`, and if it doesn't: the error, the parts that don't parse (bad), the
//   name that the error is about (name), or that it runs but is frozen, blank or deaf to the buttons, and which part is to blame (dull)
const fs = require("fs"), vm = require("vm");
const { play, playable, check, context, unroll, SEEDS } = require("./play.js");
const KNOB = /^let\s+([A-Za-z_$][\w$]*)\s*=\s*(-?\d*\.?\d+)\s*;[^\n]*$/gm;

const head = (src) => { const m = /^\s*function\s+(init|move|step|hit|spawn|draw)\s*\(/m.exec(src); return m ? src.slice(0, m.index) : ""; };
const knobs = (src) => [...head(src).matchAll(KNOB)].map((m) => ({ name: m[1], value: +m[2], at: m.index, text: m[0] }));
const turn = (src, k, v) => src.slice(0, k.at) + `let ${k.name} = ${+v.toPrecision(4)};` + src.slice(k.at + k.text.length);
function why(src) {
  try { const ctx = context(src); vm.runInContext("(function(){ const L = __lib; for (const s of [7, 8]) L.random(s, 97 + s); })()", ctx, { timeout: 60000 }); return ""; }
  catch (e) { return String(e && e.message || e).slice(0, 160); }
}
const end = (src, tape) => { try { return vm.runInContext(`(function(){ const L = __lib, g = L.fresh(${SEEDS[0]}, true), q = ${JSON.stringify(tape)}; let h = 7; for (let i = 0; i < 300; i++) { L.frame(g, q.charCodeAt(i) - 48); if (i % 5 === 0) for (let k = 0; k < g.px.length; k++) h = Math.imul(h ^ g.px[k], 16777619); } return h; })()`, context(src), { timeout: 60000 }); } catch (e) { return "broke"; } };

const SIG = /^function\s+(init|move|step|hit|spawn|draw)\s*\(/gm;
// It runs, but there is nothing to see or to do. Play it with random buttons next to one with none pressed: does p leave the
// screen (step), do the buttons make no difference to it (move), does it hardly change (step), or does the picture not show it (draw)?
const DULL = `(function () {
  const L = __lib, a = L.fresh(7, true), b = L.fresh(7, true), N = 300; let z = 12345, hold = 0, m = 0, moved = 0, apart = 0, off = 0, last = "";
  const r = () => { z ^= z << 13; z >>>= 0; z ^= z >>> 17; z ^= z << 5; z >>>= 0; return z / 4294967296; };
  for (let f = 0; f < N; f++) {
    if (hold-- <= 0) { hold = 6 + Math.floor(r() * 14); m = 0; for (let i = 0; i < 5; i++) if (r() < .3) m |= 1 << i; }
    L.frame(a, m); L.frame(b, 0); const p = a.cart.save().free[0] || {}, s = JSON.stringify(p);
    if (s !== last) moved++; if (s !== JSON.stringify(b.cart.save().free[0] || {})) apart++; last = s;
    if (!(p.x + (p.w || 1) > 0 && p.x < Cart.W && p.y + (p.h || 1) > 0 && p.y < Cart.H)) off++;
  }
  return off > N / 2 ? "step" : apart < .3 * N ? "move" : moved < .3 * N ? "step" : "draw";
})()`;
function dull(src) { try { return vm.runInContext(DULL, context(src), { timeout: 60000 }); } catch (e) { return "step"; } }
function blame(src) {
  const error = why(src); if (!error) return { runs: false, error: "frozen, blank or deaf to the buttons", dull: dull(src) };
  const at = [...src.matchAll(SIG)], parts = [["head", head(src)], ...at.map((m, i) => [m[1], src.slice(m.index, i + 1 < at.length ? at[i + 1].index : src.length)])];
  const bad = parts.filter(([g, x]) => { try { new vm.Script(g === "head" ? x : "(" + x + "\n)"); return false; } catch (e) { return true; } }).map(([g]) => g);
  const m = /([A-Za-z_$][\w$]*) is not (?:defined|iterable)|(?:\.|^)([A-Za-z_$][\w$]*) is not a function|reading '([\w$]+)'|setting '([\w$]+)'|Identifier '([\w$]+)' has already|before initialization/.exec(error);
  return { runs: false, error, bad, name: (m && m.slice(1).find(Boolean)) || "" };
}
const LOOK = `(function () {
  const L = __lib, a = L.fresh(7, true), b = L.fresh(7, true), hist = [0, 0, 0, 0, 0, 0, 0, 0]; let z = 12345, hold = 0, m = 0, motion = 0, differ = 0, things = 0, last = null;
  const r = () => { z ^= z << 13; z >>>= 0; z ^= z >>> 17; z ^= z << 5; z >>>= 0; return z / 4294967296; };
  for (let f = 0; f < 600; f++) {
    if (hold-- <= 0) { hold = 6 + Math.floor(r() * 14); m = 0; for (let i = 0; i < 5; i++) if (r() < .3) m |= 1 << i; if ((m & 3) === 3) m &= r() < .5 ? ~1 : ~2; }
    L.frame(a, m); L.frame(b, 0); const x = new Uint8Array(a.px.buffer), y = new Uint8Array(b.px.buffer); let same = true, d = 0;
    for (let j = 0; j < 4096; j++) { if (j % 4 === 0) hist[x[j] & 7]++; if (last && j % 2 === 0 && x[j] !== last[j]) d++; if (x[j] !== y[j]) same = false; }
    motion += d / 2048; if (!same) differ++; if (f % 10 === 0) things += Math.min(1000, +a.cart.state().n || 0) / 60; last = x.slice();
  }
  const c = (v) => Math.round(1000 * Math.min(1, Math.max(0, v))) / 1000, t = hist.reduce((p, q) => p + q, 0);
  return JSON.stringify([...hist.map((h) => c(h / t)), c(motion / 599), c(differ / 600), c(things / 20), c(a.points / 100), c(a.lost / 10)]);
})()`;
const look = (src) => JSON.parse(vm.runInContext(LOOK, context(src), { timeout: 60000 }));
const how = (r) => (!r.ok ? "breaks" : r.game ? "yes" : r.planner.points - 5 * r.planner.lost - r.lead >= 2 ? "easy" : "hard");
// 60 frames that never come back mean an endless loop: say so at once, and blame the parts with the loops
function hangs(src) {
  try { vm.runInContext("(function(){ const L = __lib, g = L.fresh(7, true); for (let i = 0; i < 60; i++) L.frame(g, i % 9 ? 0 : 31); })()", context(src), { timeout: 6000 }); return null; }
  catch (e) { if (!/timed out/.test(String(e && e.message))) return null; }
  const at = [...src.matchAll(SIG)].map((m, i, all) => [m[1], src.slice(m.index, i + 1 < all.length ? all[i + 1].index : src.length)]), w = at.filter(([, x]) => /\b(while|do)\b/.test(x));
  return { runs: false, error: "a loop never ends", bad: (w.length ? w : at.filter(([, x]) => /\bfor\b/.test(x))).map(([g]) => g), name: "" };
}
function card(src, quick) {
  const stuck = hangs(src); if (stuck) return stuck;
  const runs = playable(src);
  if (!runs) return blame(src);
  if (quick) return { runs };
  const exact = check(src).every((x) => x.exact), sig = look(src), r = play(src);
  if (!r.ok) return { runs, exact, solvable: false, sig, error: r.error, knobs: [] };
  const tape = unroll(r.tapes[0]), base = end(src, tape);
  const ks = knobs(src).slice(0, 5).map((k) => {
    const lo = turn(src, k, k.value / 2), hi = turn(src, k, k.value * 2), works = end(lo, tape) !== base || end(hi, tape) !== base;
    return { name: k.name, value: k.value, works, ...(works ? { half: how(play(lo)), double: how(play(hi)) } : {}) };
  });
  return { runs, exact, solvable: r.game, sig, ...r, knobs: ks };
}
const TRACE = `(function (tapes) {
  const L = __lib, out = []; let z = 12345;
  const r = () => { z ^= z << 13; z >>>= 0; z ^= z >>> 17; z ^= z << 5; z >>>= 0; return z / 4294967296; };
  for (let k = 0; k < 6; k++) { let q = ""; while (q.length < 600) { let m = 0; for (let i = 0; i < 5; i++) if (r() < .3) m |= 1 << i; q += String.fromCharCode(48 + m).repeat(6 + Math.floor(r() * 14)); } tapes.push([100 + k, q]); }
  for (const [seed, q] of tapes) { const g = L.fresh(seed, true); let h = 7; for (let i = 0; i < 600; i++) { L.frame(g, q.charCodeAt(i) - 48); if (i % 5 === 0) for (let k = 0; k < g.px.length; k++) h = Math.imul(h ^ g.px[k], 16777619); } out.push(h + " " + g.points + "/" + g.lost); }
  return out.join();
})`;
function same(a, b, tapes = []) {
  const q = JSON.stringify(tapes.map((t, i) => [SEEDS[i], unroll(t)])), [x, y] = [a, b].map((src) => { try { return vm.runInContext(`${TRACE}(${q})`, context(src), { timeout: 60000 }); } catch (e) { return String(e && e.message || e); } });
  return x === y;
}
module.exports = { card, knobs, turn, look, same };
if (require.main === module) {
  const a = process.argv.slice(2), quick = a.includes("--quick"), read = (f) => fs.readFileSync(f, "utf8");
  if (a[0] === "--same") console.log(JSON.stringify({ same: same(read(a[1]), read(a[2]), a.slice(3)) }));
  else for (const f of a.filter((x) => x !== "--quick")) console.log(JSON.stringify({ world: f.split("/").pop().replace(/\.js$/, ""), ...card(read(f), quick) }));
}
