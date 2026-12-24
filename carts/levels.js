// Whole levels for three small games, and a good player that finds a way through them.
// A level is a page of letters, one letter for one tile:
//   . air   # wall   ^ spikes   o coin   e creature   k key   D door   b boots   @ start   F flag
// jungle   run and jump                        16 rows x 128 columns
// cave     the same hero, with boots to find   32 rows x 64 columns
// dungeon  seen from above, four directions    32 rows x 64 columns
// What happens next depends only on the state and the buttons, so any moment can be saved and played again exactly.
// Lengths are whole numbers of half pixels: a tile is 16 of them.
'use strict';
const TILE = 16, WIDE = 12, PERIOD = 128, HOLD = 4, LEFT = 1, RIGHT = 2, UP = 4, DOWN = 8, JUMP = 16;
const GAMES = { jungle: { rows: 16, cols: 128, side: 1 }, cave: { rows: 32, cols: 64, side: 1 }, dungeon: { rows: 32, cols: 64, side: 0 } };
const AIR = 0, WALL = 1, SPIKE = 2, DOOR = 3, KEY = 4, BOOTS = 5, COIN = 6, FLAG = 7;
const CODE = { '#': WALL, '^': SPIKE, D: DOOR, k: KEY, b: BOOTS, o: COIN, F: FLAG };

function load(game, text) {
  const { rows: H, cols: W, side } = GAMES[game], page = text.split('\n'), N = W * H;
  const L = { game, side, W, H, tall: side ? 16 : 12, tile: new Uint8Array(N), id: new Uint8Array(N), near: new Uint16Array(N), keys: 0, doors: 0, foes: [], start: null, flags: 0, coins: 0 };
  const tile = L.tile, foes = [], beside = i => [i - W, i + W, i % W ? i - 1 : -1, i % W < W - 1 ? i + 1 : -1].filter(j => j >= 0 && j < N);
  for (let c = 0; c < W; c++) for (let r = 0; r < H; r++) {
    const ch = (page[r] || '')[c] || '.', i = r * W + c, code = ch === 'k' && L.keys > 5 ? COIN : CODE[ch] || AIR;      // six keys at most
    tile[i] = code;
    if (ch === '@' && !L.start) L.start = [r, c];
    if (ch === 'e' && foes.length < 14) foes.push([r, c]);
    if (code === KEY) L.id[i] = L.keys++;
    if (code === FLAG) L.flags++;
    if (code === COIN) L.coins++;
  }
  for (let i = 0; i < N; i++) if (tile[i] === DOOR && !L.id[i]) {            // door tiles that touch are one door; six doors at most
    const n = ++L.doors, todo = [i]; L.id[i] = n;
    while (todo.length) for (const j of beside(todo.pop())) if (tile[j] === DOOR && !L.id[j]) { L.id[j] = n; todo.push(j); }
  }
  if (L.doors > 6) { for (let i = 0; i < N; i++) if (tile[i] === DOOR && L.id[i] > 6) tile[i] = WALL; L.doors = 6; }
  const free = (r, c) => r >= 0 && r < H && c >= 0 && c < W && tile[r * W + c] !== WALL && tile[r * W + c] !== DOOR && tile[r * W + c] !== SPIKE;
  foes.forEach(([r, c], n) => {                                              // a creature walks to and fro over at most five tiles
    const floor = side && r + 1 < H && tile[(r + 1) * W + c] === WALL;       // on a floor it stays on the floor, elsewhere it flies
    const ok = (q, d) => free(q, d) && (!floor || tile[(q + 1) * W + d] === WALL);
    const upright = !side && !ok(r, c - 1) && !ok(r, c + 1), dr = upright ? 1 : 0, dc = upright ? 0 : 1;
    let a = 0, b = 0;
    while (b - a < 4 && ok(r + dr * (b + 1), c + dc * (b + 1))) b++;
    while (b - a < 4 && ok(r + dr * (a - 1), c + dc * (a - 1))) a--;
    const go = new Int32Array(PERIOD);
    for (let t = 0; t < PERIOD; t++) go[t] = a * TILE + Math.min(t < 64 ? t : PERIOD - t, (b - a) * TILE);
    L.foes.push({ x: c * TILE, y: r * TILE, dr, dc, go, floor });
    for (let q = r + dr * a - 4; q <= r + dr * b + 4; q++) for (let d = c + dc * a - 3; d <= c + dc * b + 3; d++) if (q >= 0 && q < H && d >= 0 && d < W) L.near[q * W + d] |= 1 << n;
  });
  return L;
}

const begin = L => ({ x: L.start[1] * TILE + 2, y: L.start[0] * TILE + (L.side ? 0 : 2), vx: 0, vy: 0, on: 0, held: 0, got: 0, open: 0, boots: 0, dead: 0, t: 0, jumps: 0 });
const count = n => { let k = 0; while (n) { n &= n - 1; k++; } return k; };
const tileOf = (L, s) => { const r = s.y + 8 >> 4, c = s.x + 6 >> 4; return (r < 0 ? 0 : r >= L.H ? L.H - 1 : r) * L.W + (c < 0 ? 0 : c >= L.W ? L.W - 1 : c); };

function shut(L, s, i) {                                                     // a key in hand opens the door you push
  const bit = 1 << L.id[i];
  if (s.open & bit) return false;
  if (count(s.got) > count(s.open)) s.open |= bit;
  return true;
}
function solid(L, s, r, c) {
  if (c < 0 || c >= L.W) return true;
  if (r < 0 || r >= L.H) return !L.side;
  const i = r * L.W + c, k = L.tile[i];
  return k === WALL || (k === DOOR && shut(L, s, i));
}
function shift(L, s, dx, dy) {                                               // move, and stop at walls. 1: stopped sideways, 2: up or down
  const h = L.tall; let hit = 0;
  if (dx) {
    const x = s.x + dx, c = (dx > 0 ? x + WIDE - 1 : x) >> 4, end = s.y + h - 1 >> 4;
    for (let r = s.y >> 4; r <= end; r++) if (solid(L, s, r, c)) hit = 1;
    s.x = !hit ? x : dx > 0 ? c * TILE - WIDE : c * TILE + TILE;
  }
  if (dy) {
    const y = s.y + dy, r = (dy > 0 ? y + h - 1 : y) >> 4, end = s.x + WIDE - 1 >> 4; let stop = false;
    for (let c = s.x >> 4; c <= end; c++) if (solid(L, s, r, c)) stop = true;
    s.y = !stop ? y : dy > 0 ? r * TILE - h : r * TILE + TILE;
    if (stop) hit |= 2;
  }
  return hit;
}
const Q = { x: 0, y: 0, got: 0, open: 0 };
function round(L, s, dx, dy) {                                               // caught on a corner: slide around it
  for (let k = 2; k >= -2; k -= 4) for (let n = 1; n <= 3; n++) {
    Q.x = s.x; Q.y = s.y; Q.got = s.got; Q.open = s.open;
    if (!shift(L, Q, dx ? 0 : k * n, dx ? k * n : 0) && !shift(L, Q, dx, dy)) { if (dx) s.y += k; else s.x += k; return; }
  }
}

// One frame. Returns 0 (go on), 1 (lost a life) or 2 (reached the flag).
function step(L, s, b) {
  s.t++;
  const h = L.tall, W = L.W;
  if (L.side) {
    const want = (b & RIGHT ? 4 : 0) - (b & LEFT ? 4 : 0), jump = b & (JUMP | UP) ? 1 : 0;
    if (s.vx < want) s.vx++; else if (s.vx > want) s.vx--;
    if (jump && s.on && !s.held) { s.vy = s.boots ? -16 : -12; s.on = 0; s.jumps++; }
    s.held = jump;
    s.vy += s.vy < 0 && !jump ? 2 : 1; if (s.vy > 12) s.vy = 12;             // let go early for a small jump
    const down = s.vy > 0, hit = shift(L, s, s.vx, s.vy);
    if (hit & 1) s.vx = 0;
    if (hit & 2) { s.on = down ? 3 : 0; s.vy = 0; } else if (s.on) s.on--;    // three frames of grace after a ledge
    if (s.y > L.H * TILE) return 1;
  } else {
    const dx = (b & RIGHT ? 4 : 0) - (b & LEFT ? 4 : 0), dy = (b & DOWN ? 4 : 0) - (b & UP ? 4 : 0), hit = shift(L, s, dx, dy);
    if (hit === 1 && !dy) round(L, s, dx, 0); else if (hit === 2 && !dx) round(L, s, 0, dy);
  }
  const x = s.x, y = s.y, r1 = Math.min(L.H - 1, y + h - 1 >> 4), c1 = Math.min(W - 1, x + WIDE - 1 >> 4);
  for (let r = Math.max(0, y >> 4); r <= r1; r++) for (let c = Math.max(0, x >> 4); c <= c1; c++) {
    const i = r * W + c, k = L.tile[i];
    if (k < SPIKE) continue;
    if (k === SPIKE) { if (x + WIDE > c * TILE + 3 && x < c * TILE + 13 && y + h > r * TILE + 6 && y < r * TILE + 14) return 1; }
    else if (k === KEY) s.got |= 1 << L.id[i];
    else if (k === BOOTS) s.boots = 1;
    else if (k === FLAG) return 2;
  }
  let m = L.near[tileOf(L, s)] & ~s.dead;
  for (let i = 0; m; m >>= 1, i++) if (m & 1) {
    const f = L.foes[i], g = f.go[s.t % PERIOD], fx = f.x + f.dc * g + 2, fy = f.y + f.dr * g + 4;
    if (x + WIDE > fx && x < fx + 12 && y + h > fy && y < fy + 12) {
      if (L.side && s.vy > 0 && y + h - fy <= 12) { s.dead |= 1 << i; s.vy = -8; s.on = 0; } else return 1;    // land on it, or be bitten
    }
  }
  return 0;
}

// ---- the good player: a search over exact moments, holding the buttons for four frames at a time
const GROUND = [RIGHT, RIGHT | JUMP, LEFT, LEFT | JUMP, JUMP, 0], FALLING = [RIGHT, LEFT, 0], ABOVE = [RIGHT, LEFT, UP, DOWN, 0];

function reach(L) {                                                          // steps to the flag from every tile; going through a wall counts as forty
  const { W, H, tile } = L, N = W * H, d = new Int32Array(N).fill(1e6), q = [[]];
  for (let i = 0; i < N; i++) if (tile[i] === FLAG) { d[i] = 0; q[0].push(i); }
  const go = (j, f) => { const n = f + (tile[j] === WALL ? 40 : 1); if (n < d[j]) { d[j] = n; (q[n] ||= []).push(j); } };
  for (let f = 0; f < q.length; f++) for (const i of q[f] || []) if (d[i] === f) {
    if (i >= W) go(i - W, f); if (i + W < N) go(i + W, f); if (i % W) go(i - 1, f); if (i % W < W - 1) go(i + 1, f);
  }
  return d;
}

const ROOM = 150000, BOX = 1 << 19, own = {};                               // working memory, made once and used again
function solve(L, { limit = ROOM, from = null } = {}) {
  if (!L.start && !from || !L.flags) return { won: false, why: !L.flags ? 'no flag' : 'no start', seen: 0 };
  if (!own.X) {
    for (const k of ['X', 'Y', 'T', 'G', 'J', 'BACK', 'DEAD']) own[k] = new Int32Array(ROOM + 8);
    for (const k of ['VX', 'VY']) own[k] = new Int8Array(ROOM + 8);
    for (const k of ['ON', 'HELD', 'GOT', 'OPEN', 'SHOES', 'ACT']) own[k] = new Uint8Array(ROOM + 8);
    own.K1 = new Int32Array(BOX); own.K2 = new Int32Array(BOX);
  }
  const { X, Y, VX, VY, T, G, J, BACK, ON, HELD, GOT, OPEN, SHOES, ACT, DEAD, K1, K2 } = own; K1.fill(-1);
  const far = reach(L), side = L.side, first = from || begin(L), z = { ...first }, q = [], trod = new Uint8Array(L.W * L.H);
  const fresh = tile => {                                                    // the same place, speed and belongings count as the same moment; the clock only matters near creatures
    const m = L.near[tile], v = side ? (z.vx < -2 ? 0 : z.vx > 2 ? 2 : 1) * 5 + (z.on ? 0 : z.vy < -6 ? 1 : z.vy < 0 ? 2 : z.vy < 6 ? 3 : 4) : 0;
    const k1 = (((z.x >> 3) * 100 + (z.y + 256 >> 3)) * 15 + v) * 33 + (m ? 1 + (z.t % PERIOD >> 2) : 0), k2 = z.got | z.open << 6 | z.boots << 13 | z.held << 14 | (z.dead & m) << 15;
    let h = Math.imul(k1, 0x9E3779B1) ^ Math.imul(k2, 0x85EBCA6B); h = (h ^ h >>> 15) & BOX - 1;
    while (K1[h] !== -1) { if (K1[h] === k1 && K2[h] === k2) return false; h = h + 1 & BOX - 1; }
    K1[h] = k1; K2[h] = k2; return true;
  };
  const keep = n => { X[n] = z.x; Y[n] = z.y; VX[n] = z.vx; VY[n] = z.vy; T[n] = z.t; J[n] = z.jumps; ON[n] = z.on; HELD[n] = z.held; GOT[n] = z.got; OPEN[n] = z.open; SHOES[n] = z.boots; DEAD[n] = z.dead; };
  let now = 0; const queue = (n, tile) => { const f = Math.max(now, G[n] + (side ? far[tile] * 4 / 5 | 0 : far[tile])); (q[f] ||= []).push(n); };
  let size = 1, best = tileOf(L, first); keep(0); G[0] = 0; BACK[0] = -1; queue(0, best); fresh(best); trod[best] = 1;
  for (; now < q.length; now++) { const box = q[now]; if (!box) continue;
    while (box.length) {
      const n = box.pop(), jumps = J[n], moves = !side ? ABOVE : ON[n] || VY[n] < 0 ? GROUND : FALLING;
      for (const b of moves) {
        z.x = X[n]; z.y = Y[n]; z.vx = VX[n]; z.vy = VY[n]; z.t = T[n]; z.jumps = jumps; z.on = ON[n]; z.held = HELD[n]; z.got = GOT[n]; z.open = OPEN[n]; z.boots = SHOES[n]; z.dead = DEAD[n];
        let r = 0; for (let k = 0; k < HOLD && !r; k++) r = step(L, z, b);
        if (r === 1) continue;
        const tile = tileOf(L, z); trod[tile] = 1;
        if (r === 2) { const tape = [b]; for (let k = n; k > 0; k = BACK[k]) tape.push(ACT[k]); return { won: true, tape: tape.reverse(), frames: z.t - first.t, jumps: z.jumps, end: { ...z }, seen: size, trod }; }
        if (!fresh(tile)) continue;
        const m = size++; keep(m); G[m] = G[n] + 1 + (z.jumps - jumps) * 2; BACK[m] = n; ACT[m] = b; queue(m, tile);
        if (far[tile] < far[best]) best = tile;
        if (m >= limit) return { won: false, why: 'gave up', seen: m, trod, stuck: best };
      }
    }
  }
  return { won: false, why: 'no way through', seen: size, trod, stuck: best };
}

// Plays a tape of moves again from the start: the proof that a level can be finished.
function replay(L, tape) { const s = begin(L); let r = 0, n = 0; for (const b of tape) for (let k = 0; k < HOLD && !r; k++) { r = step(L, s, b); n++; } return { end: r, frames: n, s }; }

// Where to dream again when the good player is stuck: a box around the first wall between it and the flag. A little bigger every time.
function mendBox(L, a, n, dice) {
  const { W, H, tile } = L; let r = Math.floor(dice() * H), c = Math.floor(dice() * W);
  if (a.stuck !== undefined) {
    const far = reach(L); let i = a.stuck;
    for (let k = 0; k < 14 && far[i] > 0; k++) {                              // walk towards the flag until something is in the way
      const next = [i - W, i + W, i % W ? i - 1 : -1, i % W < W - 1 ? i + 1 : -1].filter(j => j >= 0 && j < W * H).sort((p, q) => far[p] - far[q])[0];
      i = next; if (!a.trod[i]) break;
    }
    r = i / W | 0; c = i % W;
  }
  const h = Math.min(H, 7 + n + Math.floor(dice() * 4)), w = Math.min(W, 8 + n * 2 + Math.floor(dice() * 5));
  return { r: Math.max(0, Math.min(H - h, r - Math.floor(h * (.3 + .4 * dice())))), c: Math.max(0, Math.min(W - w, c - Math.floor(w * (.3 + .4 * dice())))), h, w };
}

// A quick proof that the flag is out of reach without the boots: a player who could float sideways for ever, but never rise more than five
// tiles above the last thing it stood on (a jump is four), would not get there either. If this can't tell, the full search has to.
function tooHigh(L) {
  const { W, H, tile } = L, N = W * H, top = new Int32Array(N).fill(H + 9), perch = new Uint8Array(N), start = L.start[0] * W + L.start[1], todo = [[start, L.start[0] - 5]];
  for (const f of L.foes) for (const g of new Set(f.go)) for (let k = 0; k < 2; k++) { const i = (f.y + f.dr * g >> 4) * W + Math.min(W - 1, (f.x + f.dc * g >> 4) + k); perch[i] = 1; if (i >= W) perch[i - W] = 1; }     // one can bounce off a creature
  while (todo.length) {
    const [i, lim] = todo.pop(), r = i / W | 0, c = i % W; if (tile[i] === WALL || r < lim) continue;
    const mine = r + 1 >= H || tile[i + W] === WALL || tile[i + W] === DOOR || perch[i] ? Math.min(lim, r - 5) : lim; if (mine >= top[i]) continue; top[i] = mine; if (tile[i] === FLAG) return false;
    if (r) todo.push([i - W, mine]); if (r + 1 < H) todo.push([i + W, mine]); if (c) todo.push([i - 1, mine]); if (c + 1 < W) todo.push([i + 1, mine]);
  }
  return true;
}
// A way to the flag isn't enough, it has to ask for something: a hundred tiles of jungle, a door to open, or the boots.
// a: what solve() found. Returns the number of tiles on the way, and if it is too easy, the moves that show it.
function weigh(L, text, a) {
  const s = begin(L); let steps = 0, last = -1; for (const b of a.tape) { for (let k = 0; k < HOLD; k++) if (step(L, s, b)) break; const t = tileOf(L, s); if (t !== last) { steps++; last = t; } }
  if (L.game !== 'cave') { const proper = L.game === 'jungle' ? steps >= 100 : a.end.open > 0; return { steps, proper, easy: proper ? null : a.tape }; }
  if (!a.end.boots) return { steps, proper: false, easy: a.tape };
  const bare = load('cave', text.replace(/b/g, '.')), q = tooHigh(bare) ? { won: false } : solve(bare); return { steps, proper: !q.won, easy: q.won ? q.tape : null };
}
// Where to dream again when a level is too easy: a box around a narrow place on that way, best one that nobody can go around.
function leakBox(L, tape, n, dice) {
  const { W, H, tile } = L, s = begin(L), seen = new Set(), only = [], more = [], flag = tile.indexOf(FLAG), first = L.start[0] * W + L.start[1];
  const span = (i, d) => { const out = [i], ok = j => j >= 0 && j < W * H && (d === W || (j / W | 0) === (i / W | 0)) && tile[j] !== WALL; for (let j = i - d; ok(j) && out.length < 7; j -= d) out.push(j); for (let j = i + d; ok(j) && out.length < 7; j += d) out.push(j); return out; };
  const cuts = gate => { const been = new Uint8Array(W * H), todo = [first]; for (const g of gate) been[g] = 1; if (been[first] || been[flag]) return false; been[first] = 1;
    while (todo.length) { const i = todo.pop(); if (i === flag) return false; for (const j of [i - W, i + W, i % W ? i - 1 : -1, i % W < W - 1 ? i + 1 : -1]) if (j >= 0 && j < W * H && !been[j] && tile[j] !== WALL) { been[j] = 1; todo.push(j); } } return true; };
  for (const b of tape) { for (let k = 0; k < HOLD; k++) if (step(L, s, b)) break; const i = tileOf(L, s); if (seen.has(i)) continue; seen.add(i);
    for (const d of L.side ? [1] : [1, W]) { const gate = span(i, d); if (gate.length < (L.side ? 6 : 4)) (cuts(gate) ? only : more).push(i); } }
  const from = only.length && dice() < .85 ? only : more.length ? more : only.length ? only : [...seen], i = from[Math.floor(dice() * from.length)], h = Math.min(H, L.side ? 10 : 7 + (n >> 1)), w = Math.min(W, 8 + (n >> 1));
  return { r: Math.max(0, Math.min(H - h, (i / W | 0) - Math.floor(h * (.35 + .3 * dice())))), c: Math.max(0, Math.min(W - w, i % W - Math.floor(w * (.35 + .3 * dice())))), h, w };
}

// A jungle without an end is a window that slides over it. The same moment, after the window has moved n tiles to the right:
function carry(L, s, M, n) {
  let dead = 0; L.foes.forEach((f, i) => { if (s.dead >> i & 1) { const j = M.foes.findIndex(g => g.x === f.x - n * TILE && g.y === f.y); if (j >= 0) dead |= 1 << j; } });
  return { ...s, x: s.x - n * TILE, dead };
}
// Can the next stretch be run? The flag is the whole right edge. Returns the moves up to the last moment on firm ground in the new half,
// and that moment: the proof for the stretch after this one starts there, so that the proofs hang together.
function onward(L, from) {
  for (let r = 0; r < L.H; r++) { const i = r * L.W + L.W - 1; if (L.tile[i] === AIR || L.tile[i] === COIN) { L.tile[i] = FLAG; L.flags = 1; } }
  const a = solve(L, { from }); if (!a.won) return a;
  const s = from ? { ...from } : begin(L); let cut = 0, rest = null;
  a.tape.forEach((b, i) => { for (let k = 0; k < HOLD; k++) if (step(L, s, b)) return; if (s.on === 3 && s.x >= (L.W / 2 + 2) * TILE) { cut = i + 1; rest = { ...s }; } });
  return rest ? { ...a, tape: a.tape.slice(0, cut), rest } : { ...a, won: false, why: 'no firm ground', stuck: tileOf(L, s) };
}

const LEVELS = { TILE, WIDE, PERIOD, HOLD, LEFT, RIGHT, UP, DOWN, JUMP, GAMES, AIR, WALL, SPIKE, DOOR, KEY, BOOTS, COIN, FLAG, load, begin, step, solve, replay, reach, mendBox, tooHigh, weigh, leakBox, tileOf, count, carry, onward };
if (typeof module !== 'undefined') module.exports = LEVELS;
