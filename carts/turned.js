// Agent: Plover (Claude Code) · 2026-12-23 · does an agent that has learned a world cope when one of its knobs is turned?
// stable-envs names every number that shapes a world (its factors of variation) so that this can be asked. Two agents of
// carts/learn.js per world and training seed, 3,840 games each:
//   still    practises with the knobs as they were written
//   moving   practises with the knobs moving: each generation plays two settings, every knob drawn between half and double
// Then one knob at a time is halved or doubled. An agent copes if it is at least 2 ahead of the best blind player at that
// setting on average, and ahead of it on each of play.js's three seeds (the rule for "learns"). Settings where the good player
// can't win either are left out. The agents can't see the knobs.
//
// Written before the run (seven of our worlds, the ones learn.js can learn; training seeds 5, 6, 7):
//   T1  still copes with fewer than half of the turned settings
//   T2  moving copes with more of them than still does
//   T3  and pays for it: with the knobs as written it scores less than still in at least 4 of the 7 worlds
//
//   node carts/turned.js world.js [--seeds 5,6,7]   → one JSON line per world
const fs = require("fs"), vm = require("vm"), { context, blind, play, SEEDS } = require("./play.js"), { knobs, turn } = require("./card.js"), { LEARN, GENS } = require("./learn.js");
const mean = (q) => q.reduce((x, y) => x + y, 0) / q.length, worth = (x) => x.points - 5 * x.lost, r1 = (v) => Math.round(10 * v) / 10;
function floor(src) {                                         // the best blind player at this setting, on each seed
  const b = SEEDS.map((_, i) => blind(src, i)), best = Object.keys(b[0]).reduce((x, y) => (mean(b.map((q) => worth(q[y]))) > mean(b.map((q) => worth(q[x]))) ? y : x));
  return b.map((q) => worth(q[best]));
}
function turned(src, seeds) {
  const ks = knobs(src).slice(0, 5), z = { s: 99 }, rnd = () => { z.s ^= z.s << 13; z.s >>>= 0; z.s ^= z.s >>> 17; z.s ^= z.s << 5; z.s >>>= 0; return z.s / 4294967296; };
  const at = (f) => ks.reduce((q, k) => turn(q, knobs(q).find((x) => x.name === k.name), k.value * f(k)), src);
  const tests = [{ knob: "", times: 1, src }];
  for (const k of ks) for (const times of [.5, 2]) { const s = turn(src, k, k.value * times), r = play(s); if (r.ok && r.game) tests.push({ knob: k.name, times, src: s }); }
  const deals = Array.from({ length: 2 * GENS }, () => at(() => Math.pow(2, 2 * rnd() - 1)));
  const ctx = context(src); vm.runInContext(LEARN, ctx);
  const made = (s) => vm.runInContext("__make", context(s));
  ctx.__base = vm.runInContext("__make", ctx); ctx.__deals = deals.map(made); ctx.__tests = tests.map((t) => made(t.src)); ctx.__seeds = seeds;
  const got = JSON.parse(vm.runInContext(`(function () { const L = __lib, S = __learn, out = {}; L.trydraw();
    for (const arm of ["still", "moving"]) out[arm] = __seeds.map((seed) => { __make = __base; const s = S.school(seed, arm === "moving" ? (g, e) => { __make = __deals[2 * g + e]; } : null); while (s.gen < ${GENS}) s.lesson();
      return __tests.map((m) => { __make = m; return [${SEEDS}].map((q) => L.worth(S.run(s.mean, s.z, q))); }); });
    return JSON.stringify(out); })()`, ctx, { timeout: 1200000 }));
  const low = tests.map((t) => floor(t.src)), copes = (v, b) => { const d = v.map((x, i) => x - b[i]); return mean(d) >= 2 && d.every((x) => x > 0); };
  return tests.map((t, i) => ({ knob: t.knob, times: t.times, blind: r1(mean(low[i])), ...Object.fromEntries(["still", "moving"].map((arm) => [arm, { score: got[arm].map((g) => r1(mean(g[i]))), copes: got[arm].map((g) => copes(g[i], low[i])) }])) }));
}
module.exports = { turned };
if (require.main === module) {
  const a = process.argv.slice(2), seeds = (a.includes("--seeds") ? a[a.indexOf("--seeds") + 1] : "5,6,7").split(",").map(Number);
  for (const f of a.filter((x) => x.endsWith(".js"))) { let r; try { r = { tests: turned(fs.readFileSync(f, "utf8"), seeds) }; } catch (e) { r = { error: String(e && e.message || e).slice(0, 160) }; } console.log(JSON.stringify({ world: f.split("/").pop().replace(/\.js$/, ""), ...r })); }
}
