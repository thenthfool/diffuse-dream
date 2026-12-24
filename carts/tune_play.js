// Agent: Plover (Claude Code) · 2026-12-23 · a second number tuner for dreamed carts.
// tune.js changes a cart's numbers until more happens under random buttons. This one changes them until playing well
// pays: its score is how far the good player of play.js beats the best blind one.
//
//   propose  as in tune.js: scale 1–3 of the cart's numbers by exp(N(0, .35)); whole numbers stay whole and move at least 1
//   score    the lead on each of two tuning seeds, capped at 12 and averaged, less 4 for each seed without a lead;
//            −99 if the cart breaks or the judge would no longer call it playable
//   keep     a proposal only if it scores strictly higher; stop early when it is a clear game on both seeds (leads ≥ 4)
//   test     is not done here: run play.js on the result. Its three seeds are never used in the search.
//
//   node carts/tune_play.js cart.js [--evals 24] [--seed 1]   → one JSON line {cart, tuned, evals, before, after, changes, src}
const fs = require("fs");
const path = require("path");
const { numbers } = require("./tune.js");
const { play, playable } = require("./play.js");
const SEEDS = [101, 202];

function lead(src) {
  if (!playable(src)) return { v: -99 };
  const r = play(src, { seeds: SEEDS });
  if (!r.ok) return { v: -99 };
  return { v: r.leads.reduce((a, x) => a + Math.max(-12, Math.min(12, x)) - (x > 0 ? 0 : 4), 0) / r.leads.length, clear: r.leads.every((x) => x >= 4) && r.beats >= .9 };
}
function tune(src0, { evals = 24, seed = 1, value = lead } = {}) {
  let s = seed >>> 0 || 1; const rnd = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
  const gauss = () => Math.sqrt(-2 * Math.log(rnd() || 1e-9)) * Math.cos(2 * Math.PI * rnd());
  const nums = numbers(src0); let vals = nums.map((n) => n[2]), done = 0;
  const render = (vs) => { let o = "", at = 0; nums.forEach(([i, j, , d], k) => { o += src0.slice(at, i) + (d ? vs[k].toFixed(d) : String(vs[k])); at = j; }); return o + src0.slice(at); };
  const propose = (from) => {
    const vs = from.slice(), k = 1 + Math.floor(rnd() * Math.min(3, nums.length));
    for (let n = 0; n < k; n++) {
      const q = Math.floor(rnd() * nums.length), d = nums[q][3]; let v = vs[q] * Math.exp(.35 * gauss());
      if (d === 0) { v = Math.round(v); if (v === vs[q]) v = vs[q] + (rnd() < .5 && vs[q] > 1 ? -1 : 1); } else { const f = 10 ** d; v = Math.max(1 / f, Math.round(v * f) / f); }
      vs[q] = v;
    }
    return vs;
  };
  let best = value(src0); const before = best.v;
  for (; done < evals && nums.length && !best.clear; done++) { const vs = propose(vals), r = value(render(vs)); if (r.v > best.v) { best = r; vals = vs; } }
  const changes = nums.map((n, k) => [n[2], vals[k]]).filter(([a, b]) => a !== b);
  return { tuned: changes.length > 0, evals: done, before: Math.round(before * 100) / 100, after: Math.round(best.v * 100) / 100, changes, src: render(vals), random: render(propose(propose(nums.map((n) => n[2])))) };
}
module.exports = { tune };
if (require.main === module) {
  const a = process.argv.slice(2), opt = (k, d) => (a.includes(k) ? +a[a.indexOf(k) + 1] : d), f = a.find((x, i) => !x.startsWith("--") && !(a[i - 1] || "").startsWith("--"));
  console.log(JSON.stringify({ cart: path.basename(f), ...tune(fs.readFileSync(f, "utf8"), { evals: opt("--evals", 24), seed: opt("--seed", 1) }) }));
}
