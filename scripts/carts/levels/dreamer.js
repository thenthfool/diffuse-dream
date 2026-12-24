// The small network that dreams levels, in plain JavaScript. It reads a level column by column, sixteen letters at a time, every tile sees the
// 7 x 7 tiles around it, and every hidden letter gets a score for each of the ten tiles. The same sums as dream/levels.py, checked against it.
// A letter can be hidden in two ways: "?" can be anything, "-" is a free place, but nobody has said yet what is there.
'use strict';
const LETTERS = '.#^oekDb@F jdc', K = LETTERS.length, PATCH = 16, TOKENS = 129, MASK = K, FREE = 10, SEE = 7;
const SHAPE = { jungle: [16, 128], dungeon: [32, 64], cave: [32, 64] };

function unpack(buffer) {                                                    // a line of JSON says what is where; most numbers are stored in one byte
  const bytes = new Uint8Array(buffer), end = bytes.indexOf(10), head = JSON.parse(new TextDecoder().decode(bytes.subarray(0, end))), w = {};
  let at = end + 1; const f32 = n => { const a = new Float32Array(buffer.slice(at, at + 4 * n)); at += 4 * n; return a; };
  for (const [name, shape, exact] of head.parts) {
    if (exact) { w[name] = f32(shape.reduce((a, b) => a * b)); continue; }
    const [rows, cols] = shape, scale = f32(rows), data = new Int8Array(buffer, at, rows * cols), out = new Float32Array(rows * cols); at += rows * cols;
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) out[r * cols + c] = data[r * cols + c] * scale[r];
    w[name] = out;
  }
  return { ...head, w };
}

function rms(x, at, n, weight, out, to) {
  let s = 0; for (let i = 0; i < n; i++) s += x[at + i] * x[at + i];
  s = 1 / Math.sqrt(s / n + 1e-5); for (let i = 0; i < n; i++) out[to + i] = x[at + i] * s * weight[i];
}
function times(W, rows, cols, x, at, out, to) {                              // one matrix, one vector
  for (let r = 0, k = 0; r < rows; r++) {
    let a = 0, b = 0, c = 0, d = 0, i = 0;
    for (; i + 3 < cols; i += 4, k += 4) { a += W[k] * x[at + i]; b += W[k + 1] * x[at + i + 1]; c += W[k + 2] * x[at + i + 2]; d += W[k + 3] * x[at + i + 3]; }
    for (; i < cols; i++, k++) a += W[k] * x[at + i];
    out[to + r] = a + b + c + d;
  }
}

function network({ width: C, layers, heads, eyes: E, w }) {
  const T = TOKENS, D = C / heads, half = D / 2, F = (Math.floor(C * 8 / 3) + 7 >> 3) * 8;
  const cos = new Float32Array(T * half), sin = new Float32Array(T * half);
  for (let t = 0; t < T; t++) for (let i = 0; i < half; i++) { const a = t * Math.exp(-i * Math.log(10000) / half); cos[t * half + i] = Math.cos(a); sin[t * half + i] = Math.sin(a); }
  const h = new Float32Array(T * C), n = new Float32Array(C), q = new Float32Array(3 * T * C), g = new Float32Array(2 * F), u = new Float32Array(F), y = new Float32Array(C), add = new Float32Array(C), out = new Float32Array(T * PATCH * K), p = new Float32Array(T), near = new Float32Array(T * PATCH * E), e = new Float32Array(PATCH * E), z = new Float32Array(E), silu = v => v / (1 + Math.exp(-v));
  return x => {
    const read = w['read.weight'], place = w['place.weight'], start = (x[0] - 11) * T, rows = x[0] === 11 ? 16 : 32, cols = (T - 1) * PATCH / rows, see = w['see.weight'], base = w['see.bias'];
    for (let c = 0; c < cols; c++) for (let r = 0; r < rows; r++) {          // what is around this tile
      const at = (PATCH + c * rows + r) * E; for (let k = 0; k < E; k++) z[k] = base[k];
      for (let a = 0; a < SEE; a++) for (let b = 0; b < SEE; b++) { const q = c + a - 3, d = r + b - 3; if (q < 0 || d < 0 || q >= cols || d >= rows) continue; const o = ((a * SEE + b) * (K + 1) + x[PATCH + q * rows + d]) * E; for (let k = 0; k < E; k++) z[k] += see[o + k]; }
      for (let k = 0; k < E; k++) z[k] = silu(z[k]); times(w['think.weight'], E, E, z, 0, near, at); for (let k = 0; k < E; k++) near[at + k] = silu(near[at + k] + w['think.bias'][k]);
    }
    for (let t = 0; t < T; t++) { times(w['up.weight'], C, PATCH * E, near, t * PATCH * E, h, t * C); for (let c = 0; c < C; c++) { let s = place[(start + t) * C + c]; for (let i = 0; i < PATCH; i++) s += read[(i * (K + 1) + x[t * PATCH + i]) * C + c]; h[t * C + c] += s; } }
    for (let l = 0; l < layers; l++) {
      const m = `mix.${l}.`, qkv = w[m + 'qkv.weight'], proj = w[m + 'proj.weight'], w12 = w[m + 'w12.weight'], w3 = w[m + 'w3.weight'], n1 = w[m + 'n1.weight'], n2 = w[m + 'n2.weight'], qn = w[m + 'qn.weight'], kn = w[m + 'kn.weight'];
      for (let t = 0; t < T; t++) {
        rms(h, t * C, C, n1, n, 0); times(qkv, 3 * C, C, n, 0, q, t * 3 * C);
        for (let a = 0; a < heads; a++) for (const [o, weight] of [[0, qn], [C, kn]]) {          // norm, then turn by the position
          const at = t * 3 * C + o + a * D; rms(q, at, D, weight, q, at);
          for (let i = 0; i < half; i++) { const e = q[at + i], f = q[at + half + i], c = cos[t * half + i], s = sin[t * half + i]; q[at + i] = e * c - f * s; q[at + half + i] = e * s + f * c; }
        }
      }
      for (let t = 0; t < T; t++) {
        y.fill(0);
        for (let a = 0; a < heads; a++) {
          const at = t * 3 * C + a * D; let top = -1e9, sum = 0;
          for (let j = 0; j < T; j++) { const b = j * 3 * C + C + a * D; let s = 0; for (let i = 0; i < D; i++) s += q[at + i] * q[b + i]; p[j] = s / Math.sqrt(D); if (p[j] > top) top = p[j]; }
          for (let j = 0; j < T; j++) sum += p[j] = Math.exp(p[j] - top);
          for (let j = 0; j < T; j++) { const f = p[j] / sum; if (f < 1e-7) continue; const b = j * 3 * C + 2 * C + a * D; for (let i = 0; i < D; i++) y[a * D + i] += f * q[b + i]; }
        }
        times(proj, C, C, y, 0, add, 0); for (let c = 0; c < C; c++) h[t * C + c] += add[c];
      }
      for (let t = 0; t < T; t++) {
        rms(h, t * C, C, n2, n, 0); times(w12, 2 * F, C, n, 0, g, 0);
        for (let i = 0; i < F; i++) u[i] = g[i] / (1 + Math.exp(-g[i])) * g[F + i];
        times(w3, C, F, u, 0, add, 0); for (let c = 0; c < C; c++) h[t * C + c] += add[c];
      }
    }
    for (let t = 0; t < T; t++) {
      rms(h, t * C, C, w['norm.weight'], n, 0); times(w['down.weight'], PATCH * E, C, n, 0, e, 0);
      for (let i = 0; i < PATCH; i++) { const at = (t * PATCH + i) * E, o = (t * PATCH + i) * K; for (let k = 0; k < E; k++) z[k] = silu(e[i * E + k] + near[at + k]); times(w['write.weight'], K, E, z, 0, out, o); for (let k = 0; k < K; k++) out[o + k] += w['write.bias'][k]; }
    }
    return out;
  };
}

function fast(model, code) {                                                // the same pass, compiled (dreamer.c)
  const { width: C, layers, heads, eyes: E, w } = model, half = C / heads / 2, F = (Math.floor(C * 8 / 3) + 7 >> 3) * 8;
  const list = ['read.weight', 'place.weight', 'see.weight', 'see.bias', 'think.weight', 'think.bias', 'up.weight']; for (let l = 0; l < layers; l++) for (const k of ['n1', 'qkv', 'qn', 'kn', 'proj', 'n2', 'w12', 'w3']) list.push(`mix.${l}.${k}.weight`);
  list.push('norm.weight', 'down.weight', 'write.weight', 'write.bias');
  let end = 1024; const room = n => { const at = end; end = at + 4 * n + 15 & ~15; return at; };
  const table = room(list.length), at = list.map(k => room(w[k].length)), x = room(TOKENS * PATCH / 4), cos = room(TOKENS * half), sin = room(TOKENS * half), work = room(4 * TOKENS * C + 5 * C + 2 * F + TOKENS + (TOKENS * PATCH + PATCH + 1) * E + 64), out = room(TOKENS * PATCH * K);
  const memory = new WebAssembly.Memory({ initial: (end >> 16) + 2 }), f = new Float32Array(memory.buffer);
  new Int32Array(memory.buffer).set(at, table >> 2); list.forEach((k, i) => f.set(w[k], at[i] >> 2));
  for (let t = 0; t < TOKENS; t++) for (let i = 0; i < half; i++) { const a = t * Math.exp(-i * Math.log(10000) / half); f[(cos >> 2) + t * half + i] = Math.cos(a); f[(sin >> 2) + t * half + i] = Math.sin(a); }
  const { pass } = new WebAssembly.Instance(new WebAssembly.Module(code), { env: { __linear_memory: memory } }).exports, answer = f.subarray(out >> 2, (out >> 2) + TOKENS * PATCH * K), letters = new Uint8Array(memory.buffer, x, TOKENS * PATCH);
  return page => { letters.set(page); pass(C, E, layers, heads, x, table, cos, sin, work, out); return answer; };
}

const slot = (game, r, c) => PATCH + c * SHAPE[game][0] + r;                 // where the letter of row r, column c sits in the string
function toString(game, x) { const [H, W] = SHAPE[game], out = []; for (let r = 0; r < H; r++) { let s = ''; for (let c = 0; c < W; c++) { const v = x[slot(game, r, c)]; s += v === MASK ? '?' : v === FREE ? '-' : LETTERS[v]; } out.push(s); } return out.join('\n'); }
function fromString(game, text) { const [H, W] = SHAPE[game], x = new Uint8Array(TOKENS * PATCH).fill(MASK); x.fill(LETTERS.indexOf(game[0]), 0, PATCH); text.split('\n').forEach((s, r) => { for (let c = 0; c < W; c++) { const k = LETTERS.indexOf(s[c]); x[slot(game, r, c)] = s[c] === '-' ? FREE : k < 0 || k > 9 ? MASK : k; } }); return x; }

const DREAMER = { LETTERS, MASK, FREE, PATCH, SHAPE, unpack, network, fast, slot, toString, fromString };
if (typeof module !== 'undefined') module.exports = DREAMER;
