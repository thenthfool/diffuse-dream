// Agent: Plover (Claude Code) · 2026-12-03
// Headless judge for carts. Each cart runs in its own vm context (no require, no process, a time limit per frame)
// under three input scripts, and gets a report:
//   ok        compiles and runs every frame of every script without throwing
//   error     {script, frame, message} of the first failure
//   alive     distinct frames in the "play" script / frames
//   still     longest run of identical consecutive frames in "play"
//   responds  share of frames that differ between "idle" and "play" (same rnd seed): do the buttons matter?
//   blank     share of "play" frames that are a single colour
//   sig       a behaviour signature for novelty: colour histogram (8), motion, responds, mean things, score, lives lost
//   thumbs    5 frames of "play" as base64 palette indices (64×64)
//
//   node carts/run.js cart.js [more.js ...] [--frames 600]   → one JSON line per cart
const fs = require("fs");
const vm = require("vm");
const path = require("path");
const C = require("./console.js");

function inputs(name, frames, playSeed = 12345) {
  // returns frame -> [l, r, u, d, fire]
  if (name === "idle") return () => [0, 0, 0, 0, 0];
  if (name === "sweep") return (f) => { const ph = Math.floor(f / 40) % 4; return [ph === 0 || ph === 3 ? 1 : 0, ph === 1 || ph === 2 ? 1 : 0, ph >= 2 ? 1 : 0, ph < 2 ? 1 : 0, f % 12 < 2 ? 1 : 0]; };
  // play: random presses held for 6–20 frames (its own generator, so the cart's rnd stream is untouched)
  let s = playSeed >>> 0 || 1, hold = 0, cur = [0, 0, 0, 0, 0];
  const r = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
  return () => {
    if (hold-- <= 0) { hold = 6 + Math.floor(r() * 14); cur = [0, 1, 2, 3, 4].map(() => (r() < 0.3 ? 1 : 0)); if (cur[0] && cur[1]) cur[r() < 0.5 ? 0 : 1] = 0; }
    return cur;
  };
}

// The console itself is loaded inside the context, so nothing the cart can reach comes from this realm;
// only primitives cross (the button mask in, base64 frames and JSON state out).
const CONSOLE_SRC = fs.readFileSync(path.join(__dirname, "console.js"), "utf8");
process.on("unhandledRejection", () => {});
function runOne(src, script, frames, seed = 7, playSeed = 12345) {
  if (/\bimport\s*\(|\brequire\b|\bprocess\b/.test(src)) return { frames: [], states: [], error: { script, frame: -1, message: "uses import, require or process" } };
  const ctx = vm.createContext(Object.create(null), { codeGeneration: { strings: false, wasm: false } });
  const out = { frames: [], states: [], error: null };
  try {
    new vm.Script(CONSOLE_SRC).runInContext(ctx, { timeout: 2000 });
    ctx.__src = src;
    new vm.Script(`(function(){ const m = Cart.makeConsole(${seed | 0}); const a = m.api; const N = Cart.API_NAMES;
      globalThis.__m = m; globalThis.__fb64 = () => { let s = ""; for (let i = 0; i < m.fb.length; i++) s += String.fromCharCode(48 + m.fb[i]); return s; };
      globalThis.__cart = undefined; globalThis.__wrapped = Cart.wrap(__src); delete globalThis.__src; })();`).runInContext(ctx, { timeout: 2000 });
    const names = vm.runInContext("Cart.API_NAMES.join(',')", ctx);
    const wrapped = vm.runInContext("__wrapped", ctx);
    new vm.Script(`globalThis.__cart = (function(${names}){ ${wrapped} })(${names.split(",").map((k) => "__m.api." + k).join(",")});
      delete globalThis.__wrapped; delete globalThis.Cart;`, { filename: "cart.js" }).runInContext(ctx, { timeout: 2000 });
  } catch (e) { out.error = { script, frame: -1, message: String(e && e.message || e).slice(0, 200) }; return out; }
  const step = new vm.Script("for (let i = 0; i < 5; i++) __m.buttons[i] = !!(__mask >> i & 1); __cart.frame(); __fb64()");
  const press = inputs(script, frames, playSeed);
  for (let f = 0; f < frames; f++) {
    const b = press(f);
    ctx.__mask = b.reduce((m, v, i) => m | (v ? 1 << i : 0), 0);
    let fr;
    try { fr = step.runInContext(ctx, { timeout: 50 }); }
    catch (e) { out.error = { script, frame: f, message: String(e && e.message || e).slice(0, 200) }; return out; }
    if (typeof fr !== "string" || fr.length !== C.W * C.H) { out.error = { script, frame: f, message: "frame buffer replaced" }; return out; }
    out.frames.push(Buffer.from(fr, "latin1").map((c) => (c - 48) & 7));
    if (f % 10 === 0) { try { out.states.push(JSON.parse(vm.runInContext("JSON.stringify(__cart.state())", ctx, { timeout: 20 }))); } catch (e) { /* optional */ } }
  }
  return out;
}

// A timeout can be the machine being busy (the dreamer shares it), not the cart: retry twice before calling it broken.
const isTimeout = (e) => e && /timed out/i.test(e.message);
// opts: seed (the cart's rnd), playSeed (the random presses), scripts (the tuner skips "sweep").
function judge(src, frames = 600, opts = {}) {
  const { seed = 7, playSeed = 12345, scripts = ["idle", "play", "sweep"] } = opts;
  const runs = {};
  for (const s of scripts) {
    for (let tries = 0; tries < 3; tries++) { runs[s] = runOne(src, s, frames, seed, playSeed); if (!isTimeout(runs[s].error)) break; }
    if (runs[s].error) return { ok: false, error: runs[s].error, framesRun: runs[s].frames.length };
  }
  const play = runs.play.frames, idle = runs.idle.frames;
  const hash = (b) => b.toString("base64");
  const hashes = play.map(hash);
  let still = 0, cur = 0;
  for (let i = 1; i < hashes.length; i++) { cur = hashes[i] === hashes[i - 1] ? cur + 1 : 0; still = Math.max(still, cur); }
  const hist = new Array(8).fill(0);
  let motion = 0, blank = 0;
  for (let i = 0; i < play.length; i++) {
    const fr = play[i];
    let first = fr[0], single = true;
    for (let j = 0; j < fr.length; j += 4) { hist[fr[j]]++; if (fr[j] !== first) single = false; }
    if (single) blank++;
    if (i) { let d = 0; for (let j = 0; j < fr.length; j += 2) if (fr[j] !== play[i - 1][j]) d++; motion += d / (fr.length / 2); }
  }
  const tot = hist.reduce((a, b) => a + b, 0) || 1;
  let differ = 0;
  for (let i = 0; i < play.length; i++) if (!play[i].equals(idle[i])) differ++;
  const st = runs.play.states;
  const mean = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0);
  const livesLost = st.reduce((n, s, i) => n + (i && typeof s.lives === "number" && s.lives < st[i - 1].lives ? 1 : 0), 0);
  const r3 = (x) => Math.round(x * 1000) / 1000;
  return {
    ok: true,
    alive: r3(new Set(hashes).size / play.length),
    still,
    responds: r3(differ / play.length),
    blank: r3(blank / play.length),
    sig: [...hist.map((h) => r3(h / tot)), r3(motion / (play.length - 1)), r3(differ / play.length), r3(Math.min(1, mean(st.map((s) => +s.n || 0)) / 20)),
          r3(Math.min(1, Math.max(0, +(st[st.length - 1] || {}).score || 0) / 100)), r3(Math.min(1, livesLost / 10))],
    thumbs: [60, 180, 300, 420, 540].filter((i) => i < play.length).map((i) => play[i].toString("base64")),
  };
}

module.exports = { judge };

if (require.main === module) {
  const args = process.argv.slice(2);
  const fi = args.indexOf("--frames");
  const frames = fi >= 0 ? +args.splice(fi, 2)[1] : 600;
  for (const f of args) {
    const r = judge(fs.readFileSync(f, "utf8"), frames);
    if (process.stdout.isTTY) { delete r.thumbs; r.sig = r.sig && r.sig.join(" "); }
    console.log(JSON.stringify({ cart: path.basename(f), ...r }));
  }
}
