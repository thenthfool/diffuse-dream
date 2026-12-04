// Agent: Plover (Claude Code) · 2026-12-03 · after Backprop NEAT: evolution makes the structure, a local
// optimizer tunes the weights. Here the dreamer makes the code and this tunes its numbers (speeds, sizes, spawn
// rates, timers). The judge is not differentiable, so the optimizer is a (1+1) evolution strategy:
//
//   propose  scale 1–3 of the cart's numbers by exp(N(0, .35)) (integers stay integers and move at least 1)
//   score    "eventful" under random play, averaged over two held-out seeds (not the judge's own seeds):
//              1 if it would count as playable + responds (≤ .9) + .5·distinct frames (≤ .9)
//              + .5 if the score moves (saturating at 10) + .3 if a life can be lost;  −1 if it breaks
//   keep     the proposal only if it scores strictly higher
//   guard    a total gain under .01 is dropped as noise. At the end, both versions are scored once on the judge's own seeds; the tuned one is returned only
//            if it does not score lower there (so tuning to the two tuning seeds can't overfit unnoticed)
//
// Not tuned: zeros, numbers in comments and in draw() (layout, not play), array indices, button numbers in btn(),
// kinds (k: …, k === n) and colours (c: …, c = n, cls(n), and the last argument of rect, pset and num).
//
//   node carts/tune.js cart.js [--evals 20] [--seed 1]   → one JSON line: {cart, tuned, evals, before, after,
//                                                            std_before, std_after, changes: [[old, new], ...], src}
const fs = require("fs");
const path = require("path");
const { judge } = require("./run.js");

const TUNE_SEEDS = [[101, 1001], [202, 2002]];
const MIN_GAIN = 0.01;   // smaller gains are noise; taking them would let numbers drift at random over generations

function eventful(r) {
  if (!r.ok) return -1;
  const playable = r.responds >= 0.3 && r.still < 120 && r.blank < 0.5;
  const scoreN = r.sig[11], lost = r.sig[12];
  return (playable ? 1 : 0) + Math.min(r.responds, 0.9) + 0.5 * Math.min(r.alive, 0.9) + 0.5 * Math.min(1, scoreN * 10) + 0.3 * (lost > 0 ? 1 : 0);
}
const r3 = (x) => Math.round(x * 1000) / 1000;
const tuneScore = (src) => TUNE_SEEDS.reduce((a, [seed, playSeed]) => a + eventful(judge(src, 600, { seed, playSeed, scripts: ["idle", "play"] })), 0) / TUNE_SEEDS.length;
const stdScore = (src) => eventful(judge(src, 600));

// The tunable numbers: [start, end, value, decimals]
function numbers(src) {
  const comments = [];
  for (const m of src.matchAll(/\/\/[^\n]*/g)) comments.push([m.index, m.index + m[0].length]);
  const dm = /^function\s+draw\s*\(/m.exec(src);
  if (dm) { const nx = /^function\s/m.exec(src.slice(dm.index + 1)); comments.push([dm.index, nx ? dm.index + 1 + nx.index : src.length]); }
  const out = [];
  for (const m of src.matchAll(/(?<![\w.$])\d+(?:\.\d+)?(?![\w.])/g)) {
    const i = m.index, j = i + m[0].length, v = +m[0];
    if (!v || comments.some(([a, b]) => i >= a && i < b)) continue;
    const before = src.slice(Math.max(0, i - 40), i), after = src.slice(j);
    if (/\[\s*$/.test(before) || /\bbtn\(\s*$/.test(before) || /\b[ck]\s*:[^,}\n]*$/.test(before) || /\b[ck]\s*(?:[!=]==?|=)\s*$/.test(before) || /\bcls\(\s*$/.test(before)) continue;
    if (/^\s*\)/.test(after) && lastArgOf(src, i, ["rect", "pset", "num"])) continue;
    out.push([i, j, v, (m[0].split(".")[1] || "").length]);
  }
  return out;
}
function lastArgOf(src, i, names) {
  // walk back to the unmatched "(" that encloses i and read the name before it
  let depth = 0;
  for (let k = i - 1; k >= 0; k--) {
    const ch = src[k];
    if (ch === ")") depth++;
    else if (ch === "(") { if (depth === 0) { const m = /([A-Za-z_$][\w$]*)\s*$/.exec(src.slice(Math.max(0, k - 20), k)); return !!m && names.includes(m[1]); } depth--; }
    else if (ch === "\n" && depth === 0 && /^\s*function\b/.test(src.slice(k + 1))) return false;
  }
  return false;
}

function main() {
  const args = process.argv.slice(2);
  const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? +args.splice(i, 2)[1] : d; };
  const evals = opt("--evals", 20);
  let s = (opt("--seed", 1) >>> 0) || 1;
  const rnd = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
  const gauss = () => Math.sqrt(-2 * Math.log(rnd() || 1e-9)) * Math.cos(2 * Math.PI * rnd());
  const file = args[0];
  const src0 = fs.readFileSync(file, "utf8");
  const nums = numbers(src0);
  const out = { cart: path.basename(file), tuned: false, evals: 0, numbers: nums.length };
  const first = judge(src0, 600, { scripts: ["idle", "play"] });
  if (!first.ok && first.error && first.error.frame < 0) { console.log(JSON.stringify({ ...out, skipped: "does not compile" })); return; }
  let vals = nums.map((n) => n[2]);
  const render = (vs) => { let o = "", at = 0; nums.forEach(([i, j, , d], k) => { o += src0.slice(at, i) + (d ? vs[k].toFixed(d) : String(vs[k])); at = j; }); return o + src0.slice(at); };
  let best = tuneScore(src0);
  out.before = r3(best);
  for (let e = 0; e < evals && nums.length; e++) {
    const vs = vals.slice();
    const k = 1 + Math.floor(rnd() * Math.min(3, nums.length));
    for (let n = 0; n < k; n++) {
      const q = Math.floor(rnd() * nums.length), d = nums[q][3];
      let v = vs[q] * Math.exp(0.35 * gauss());
      if (d === 0) { v = Math.round(v); if (v === vs[q]) v = vs[q] + (rnd() < 0.5 && vs[q] > 1 ? -1 : 1); }
      else { const f = 10 ** d; v = Math.max(1 / f, Math.round(v * f) / f); }
      vs[q] = v;
    }
    const sc = tuneScore(render(vs));
    out.evals++;
    if (sc > best) { best = sc; vals = vs; }
  }
  out.after = r3(best);
  const changes = nums.map((n, k) => [n[2], vals[k]]).filter(([a, b]) => a !== b);
  if (changes.length && out.after - out.before < MIN_GAIN) out.rejected = `gained less than ${MIN_GAIN} on the tuning seeds`;
  else if (changes.length) {
    const src1 = render(vals);
    out.std_before = r3(stdScore(src0)); out.std_after = r3(stdScore(src1));
    if (out.std_after >= out.std_before) { out.tuned = true; out.changes = changes; out.src = src1; }
    else out.rejected = "scored lower on the judge's own seeds";
  }
  console.log(JSON.stringify(out));
}

if (require.main === module) main();
module.exports = { numbers, eventful };
