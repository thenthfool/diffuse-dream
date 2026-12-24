// Agent: Plover (Claude Code) · 2026-12-23 · can a small agent learn in this world?
// The good player of play.js looks ahead with a perfect copy of the world. This one doesn't: it is a tiny network that sees the
// numbers in p and the nearest thing of each kind, and holds buttons. It starts out random and learns by trial and error (the
// cross-entropy method): 48 variations of the network play 20 seconds each, the best 8 decide where the next 48 are drawn.
// Nothing about any particular world is built in.
//
//   node carts/learn.js world.js [--gens 40]   → one JSON line: its result on play.js's three seeds, which it never trains on
const LEARN = `
globalThis.__learn = (function () {
  const L = __lib, F = 600, HOLD = 4, HID = 10, N = 48, TOP = 8, KEYS = ["w", "h", "c", "k"];
  function rng(s) { s = s >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
  const num = (v) => (typeof v === "boolean" ? +v : Number.isFinite(v) ? v : 0);
  function sight(g, z) {                                     // what it sees: p's numbers, then the nearest thing of each kind
    const [p, things] = g.cart.eyes(), o = [];
    for (const k of z.own) o.push(num(p[k]));
    for (const kind of z.kinds) {
      let best = null, d = 1e9;
      if (Array.isArray(things)) for (const s of things) if (s && (s.k || 0) === kind) { const e = Math.abs(s.x - p.x) + Math.abs(s.y - p.y); if (e < d) { d = e; best = s; } }
      if (best) o.push(num(best.x + (best.w || 0) / 2 - p.x - (p.w || 0) / 2), num(best.y + (best.h || 0) / 2 - p.y - (p.h || 0) / 2), num(best.vx), num(best.vy), 1); else o.push(0, 0, 0, 0, 0);
    }
    return o;
  }
  const lean = (m) => { if ((m & 3) === 3) m &= ~2; if ((m & 12) === 12) m &= ~8; return m; };
  // Learn what there is to see, and its usual size, from 6 random runs.
  function meet(seed) {
    const r = rng(seed), z = { own: [], kinds: [], mean: [], sd: [] }, seen = new Set(), own = new Set(), rows = [], games = [];
    for (let e = 0; e < 6; e++) { const g = L.fresh(seed + e); let m = 0; const q = []; for (let f = 0; f < F; f++) { if (f % 8 === 0) { m = 0; for (let i = 0; i < 5; i++) if (r() < .35) m |= 1 << i; m = lean(m); q.push(m); } L.frame(g, m); if (f % 8 === 0) { const [p, th] = g.cart.eyes(); for (const k of Object.keys(p)) if (!KEYS.includes(k) && (typeof p[k] === "number" || typeof p[k] === "boolean")) own.add(k); if (Array.isArray(th)) for (const s of th) if (s) seen.add(s.k || 0); } } games.push(q); }
    z.own = [...own].slice(0, 10); z.kinds = [...seen].filter((k) => typeof k === "number").sort((a, b) => a - b).slice(0, 4);
    for (let e = 0; e < 6; e++) { const g = L.fresh(seed + e); for (let f = 0; f < F; f++) { if (f % 8 === 0) rows.push(sight(g, z)); L.frame(g, games[e][f >> 3]); } }
    const n = rows[0].length; for (let i = 0; i < n; i++) { const m = rows.reduce((a, x) => a + x[i], 0) / rows.length, v = rows.reduce((a, x) => a + (x[i] - m) ** 2, 0) / rows.length; z.mean.push(m); z.sd.push(Math.sqrt(v) > 1e-4 ? Math.sqrt(v) : 1); }
    z.n = n; z.size = (n + 1) * HID + (HID + 1) * 3; return z;
  }
  function buttons(w, z, g) {
    const x = sight(g, z), h = new Array(HID), o = [0, 0, 0]; let q = 0;
    for (let i = 0; i < x.length; i++) x[i] = Math.max(-4, Math.min(4, (x[i] - z.mean[i]) / z.sd[i]));
    for (let j = 0; j < HID; j++) { let s = w[q++]; for (let i = 0; i < x.length; i++) s += w[q++] * x[i]; h[j] = Math.tanh(s); }
    for (let k = 0; k < 3; k++) { let s = w[q++]; for (let j = 0; j < HID; j++) s += w[q++] * h[j]; o[k] = s; }
    return (o[0] < -.3 ? 1 : o[0] > .3 ? 2 : 0) | (o[1] < -.3 ? 4 : o[1] > .3 ? 8 : 0) | (o[2] > .5 ? 16 : 0);
  }
  function run(w, z, seed) { const g = L.fresh(seed); let m = 0; for (let f = 0; f < F; f++) { if (f % HOLD === 0) m = buttons(w, z, g); L.frame(g, m); } return g; }
  // deal, if given, is called before each practice game with (generation, 0 or 1) and may put another version of the world in __make
  function school(seed, deal) {
    const z = meet(seed), r = rng(seed * 7 + 3), gauss = () => Math.sqrt(-2 * Math.log(r() || 1e-9)) * Math.cos(6.283185307 * r());
    const mean = new Float64Array(z.size), sd = new Float64Array(z.size).fill(.7), all = { z, gen: 0, mean, curve: [] }; let kids = [], best = null;
    // one lesson = one network playing two games; returns true at the end of a generation
    all.lesson = () => {
      const w = new Float64Array(z.size); for (let i = 0; i < z.size; i++) w[i] = kids.length || !all.gen ? mean[i] + sd[i] * gauss() : mean[i];
      const s = 10000 + 17 * all.gen; let v = 0; for (let e = 0; e < 2; e++) { if (deal) deal(all.gen, e); v += L.worth(run(w, z, s + e)); } kids.push([v, w]);
      if (kids.length < N) return false;
      kids.sort((a, b) => b[0] - a[0]); const top = kids.slice(0, TOP).map((k) => k[1]), floor = Math.max(.04, .35 * Math.pow(.93, all.gen));
      for (let i = 0; i < z.size; i++) { let m = 0, v2 = 0; for (const t of top) m += t[i] / TOP; for (const t of top) v2 += (t[i] - m) ** 2 / TOP; mean[i] = m; sd[i] = Math.max(floor, Math.sqrt(v2)); }
      all.gen++; all.curve.push(kids.reduce((a, k) => a + k[0], 0) / N / 2); kids = []; return true;
    };
    return all;
  }
  return { school, run, buttons, HOLD };
})();`;
const fs = require("fs"), vm = require("vm"), { context, blind, SEEDS } = require("./play.js"), GENS = 40;
// learns: at least 2 ahead of the best blind player on average, and ahead of it on each of the three test seeds (as in play.js)
function learn(src, gens = GENS) {
  const ctx = context(src); vm.runInContext(LEARN, ctx);
  const r = JSON.parse(vm.runInContext(`(function () { const L = __lib, S = __learn; L.trydraw(); const s = S.school(5); while (s.gen < ${gens | 0}) s.lesson();
    return JSON.stringify({ size: s.z.size, curve: s.curve.map((v) => Math.round(10 * v) / 10), test: [${SEEDS}].map((q) => L.worth(S.run(s.mean, s.z, q))) }); })()`, ctx, { timeout: 600000 }));
  const mean = (q) => q.reduce((x, y) => x + y, 0) / q.length, b = SEEDS.map((_, i) => blind(src, i)), worth = (x) => x.points - 5 * x.lost;
  const best = Object.keys(b[0]).reduce((x, y) => (mean(b.map((q) => worth(q[y]))) > mean(b.map((q) => worth(q[x]))) ? y : x)), d = r.test.map((v, i) => v - worth(b[i][best]));
  return { learns: mean(d) >= 2 && d.every((v) => v > 0), agent: Math.round(10 * mean(r.test)) / 10, ahead: d.map((v) => Math.round(10 * v) / 10), ...r };
}
module.exports = { LEARN, GENS, learn };
if (require.main === module) {
  const a = process.argv.slice(2), g = a.includes("--gens") ? +a[a.indexOf("--gens") + 1] : GENS;
  for (const f of a.filter((x) => x.endsWith(".js"))) { let r; try { r = learn(fs.readFileSync(f, "utf8"), g); } catch (e) { r = { learns: false, error: String(e && e.message || e).slice(0, 160) }; } console.log(JSON.stringify({ world: f.split("/").pop().replace(/\.js$/, ""), ...r })); }
}
