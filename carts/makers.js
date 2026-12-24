// Three plain level makers. They write the first levels, on purpose a little dull: the same few ideas every time.
'use strict';
const V = require('./levels.js');
function dice(seed) { let a = seed >>> 0; const f = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  f.int = (a, b) => a + Math.floor(f() * (b - a + 1)); f.pick = l => l[Math.floor(f() * l.length)]; f.chance = p => f() < p; return f; }
const page = (H, W, ch) => Array.from({ length: H }, () => Array(W).fill(ch)), text = m => m.map(r => r.join('')).join('\n');

function jungle(R) {
  const H = 16, W = 128, m = page(H, W, '.'); let c = 0, g = R.int(3, 5);
  const put = (r, c, ch) => { if (r >= 0 && r < H && c >= 0 && c < W) m[r][c] = ch; };
  const flat = n => { for (let i = 0; i < n && c < W; i++, c++) for (let r = 1; r <= g; r++) put(H - r, c, '#'); };
  const top = () => H - g - 1;
  flat(6); put(top(), 2, '@');
  while (c < 117) {
    const what = R.pick(['flat', 'gap', 'gap', 'step', 'step', 'spikes', 'foe', 'coins', 'float', 'pillar']), a = c;
    if (what === 'flat') flat(R.int(3, 7));
    if (what === 'gap') { c += R.int(2, 4); flat(R.int(3, 6)); }
    if (what === 'step') { g = Math.max(2, Math.min(8, g + R.pick([-2, -1, 1, 2, 3]))); flat(R.int(3, 7)); }
    if (what === 'spikes') { const n = R.int(1, 3); flat(n + 4); for (let i = 0; i < n; i++) put(top(), a + 2 + i, '^'); }
    if (what === 'foe') { flat(R.int(6, 9)); put(top(), a + 3, 'e'); }
    if (what === 'coins') { const n = R.int(3, 5); flat(n + 2); for (let i = 0; i < n; i++) put(top() - R.int(0, 1), a + 1 + i, 'o'); }
    if (what === 'float') { const n = R.int(3, 6), h = R.int(3, 4); flat(n + 3); for (let i = 0; i < n; i++) { put(top() - h + 1, a + 2 + i, '#'); if (R.chance(.6)) put(top() - h, a + 2 + i, 'o'); } }
    if (what === 'pillar') { const n = R.int(1, 2), h = R.int(1, 3); flat(n + 5); for (let i = 0; i < n; i++) for (let k = 0; k < h; k++) put(top() - k, a + 3 + i, '#'); }
  }
  flat(W); put(top(), 124, 'F');
  return text(m);
}

function dungeon(R) {
  const H = 32, W = 64, m = page(H, W, '.'), N = 16, rooms = [];
  for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) if (r % N === 0 || r % N === N - 1 || c % N === 0 || c % N === N - 1) m[r][c] = '#';
  for (let i = 0; i < 8; i++) rooms.push({ i, r: i >> 2, c: i & 3, to: [], from: null });
  const links = [], seen = new Set([R.int(0, 7)]), start = [...seen][0];     // a random tree of rooms, and sometimes a short cut
  const beside = i => [i % 4 ? i - 1 : -1, i % 4 < 3 ? i + 1 : -1, i - 4, i + 4].filter(j => j >= 0 && j < 8);
  while (seen.size < 8) { const a = R.pick([...seen]), b = R.pick(beside(a)); if (!seen.has(b)) { seen.add(b); links.push([a, b]); rooms[b].from = a; } }
  const depth = i => rooms[i].from === null ? 0 : 1 + depth(rooms[i].from), end = [0, 1, 2, 3, 4, 5, 6, 7].sort((a, b) => depth(b) - depth(a))[0];
  const hole = (a, b, ch) => { if (a > b) [a, b] = [b, a]; const k = 7, A = rooms[a];               // a doorway is always in the middle of its wall
   
    for (let w = 0; w < 2; w++) for (let d = 0; d < 2; d++) { if (b === a + 1) m[A.r * N + k + w][A.c * N + N - 1 + d] = ch; else m[A.r * N + N - 1 + d][A.c * N + k + w] = ch; } };
  const way = []; for (let i = end; i !== start; i = rooms[i].from) way.unshift(i);
  const locks = new Set(); if (way.length) { locks.add(R.pick(way)); if (way.length > 3 && R.chance(.4)) locks.add(R.pick(way)); }
  const free = [];
  for (const [a, b] of links) hole(a, b, locks.has(b) ? 'D' : '.');
  for (const q of rooms) {                                                    // what is in a room: mirrored left and right
    const r0 = q.r * N, c0 = q.c * N, set = (r, c, ch) => { if (m[r0 + r][c0 + c] === '.') m[r0 + r][c0 + c] = ch; }, both = (r, c, ch) => { set(r, c, ch); set(r, 15 - c, ch); };
    const what = R.pick(['empty', 'four', 'block', 'bars', 'dots', 'arms']);
    if (what === 'four') for (const r of [4, 10]) for (let k = 0; k < 4; k++) both(r + (k >> 1), 4 + (k & 1), '#');
    if (what === 'block') for (let r = 6; r < 10; r++) for (let c = 6; c < 8; c++) both(r, c, '#');
    if (what === 'bars') for (let r = 4; r < 12; r++) both(r, 4, '#');
    if (what === 'dots') for (const r of [3, 6, 9, 12]) for (const c of [3, 6]) both(r, c, '#');
    if (what === 'arms') for (let c = 3; c < 7; c++) { both(4, c, '#'); both(11, c, '#'); }
    if (q.i !== start) { for (let n = R.int(0, 2); n--;) set(R.int(2, 13), R.int(2, 13), 'e'); if (R.chance(.4)) { const r = R.int(3, 12), c = R.int(3, 6); both(r, c, '^'); } }
    for (let n = R.int(0, 3); n--;) set(R.int(2, 13), R.int(2, 13), 'o');
  }
  const spot = (i, ch) => { for (let k = 0; k < 99; k++) { const r = rooms[i].r * N + R.int(3, 12), c = rooms[i].c * N + R.int(3, 12); if (m[r][c] === '.') { m[r][c] = ch; return; } } };
  spot(start, '@'); spot(end, 'F');
  const under = (i, l) => i === l || (rooms[i].from !== null && under(rooms[i].from, l));
  const order = way.filter(i => locks.has(i));                                // each key lies on this side of its door
  order.forEach((l, n) => { const side = rooms.map(q => q.i).filter(i => !under(i, l) && (!n || under(i, order[n - 1])) && i !== start && i !== end); spot(side.length ? R.pick(side) : n ? order[n - 1] : start, 'k'); });
  return text(m);
}

function cave(R) {
  const H = 32, W = 64, m = page(H, W, '#');
  const dig = (r, c, h, w) => { for (let i = r; i < r + h; i++) for (let j = c; j < c + w; j++) if (i > 0 && i < H - 1 && j > 0 && j < W - 1) m[i][j] = '.'; };
  const halls = [];                                                           // four halls, one above the other
  for (let k = 0; k < 4; k++) { const w = R.int(26, 50), c = R.int(1, W - 1 - w), h = R.int(4, 6); halls.push({ k, c, w, f: 8 * k + 7, h }); dig(8 * k + 7 - h, c, h, w); }
  const high = R.int(0, 2);                                                   // the shaft that needs the boots goes up out of hall high + 1
  for (let k = 0; k < 3; k++) {
    const a = halls[k], b = halls[k + 1], lo = Math.max(a.c, b.c) + 1, hi = Math.min(a.c + a.w, b.c + b.w) - 5; if (hi < lo) return null;
    const c = R.int(lo, hi), w = R.int(3, 4), top = a.f, floor = b.f; dig(top, c, floor - top, w);
    if (k !== high) { m[floor - 3][c] = '#'; if (floor - top > 6) { m[floor - 6][c + w - 1] = '#'; } }
    else if (R.chance(.5)) m[floor - 2][c] = '#';
  }
  const ground = (r, c) => m[r][c] === '.' && m[r + 1][c] === '#';
  for (const h of halls) {
    for (let n = R.int(1, 3); n--;) { const c = R.int(h.c + 2, h.c + h.w - 6), w = R.int(2, 4), t = R.int(1, 2); for (let j = c; j < c + w; j++) if (m[h.f][j] === '#') for (let i = 1; i <= t; i++) m[h.f - i][j] = '#'; }
    const some = ch => { for (let k = 0; k < 60; k++) { const c = R.int(h.c + 1, h.c + h.w - 2), r = [1, 2, 3].map(i => h.f - i).find(r => ground(r, c)); if (r) { m[r][c] = ch; return; } } };
    if (R.chance(.6)) some('^'); if (R.chance(.7)) some('e'); for (let n = R.int(1, 3); n--;) some('o');
    h.some = some;
  }
  const below = halls.slice(high + 1), above = halls.slice(0, high + 1), s = R.pick(below), b = R.pick(below), f = R.pick(above);
  s.some('@'); b.some('b'); f.some('F');
  return text(m);
}

const MAKE = { jungle, dungeon, cave };
function level(game, seed) {                                                  // makes levels until the good player can finish one (in the cave: only with the boots)
  const R = dice(seed); let tries = 0;
  for (;;) {
    tries++; const t = MAKE[game](R); if (!t) continue;
    const L = V.load(game, t); if (!L.start || !L.flags) continue;
    const a = V.solve(L); if (!a.won) continue;
    if (game === 'cave' && (!a.end.boots || V.solve(V.load(game, t.replace('b', '.'))).won)) continue;
    return { text: t, tries, jumps: a.jumps, frames: a.frames, seen: a.seen, tape: a.tape };
  }
}
module.exports = { MAKE, level, dice };
if (require.main === module) {
  const [game, n, first] = [process.argv[2], +process.argv[3] || 3, +process.argv[4] || 0];
  for (let i = 0; i < n; i++) { const t0 = Date.now(), a = level(game, 7919 * (first + i) + 1), L = V.load(game, a.text), p = V.replay(L, a.tape);
    if (process.argv[5] === 'show') console.log(a.text);
    console.log(JSON.stringify({ game, tries: a.tries, jumps: a.jumps, secs: +(a.frames / 30).toFixed(1), seen: a.seen, proof: p.end === 2 && p.frames === a.frames, ms: Date.now() - t0 })); }
}
