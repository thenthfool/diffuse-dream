// Runs beside the page, so that nothing stutters: the dreamer and the good player. levels.js and dreamer.js come first.
let NET = null, now = 0;                                                     // now: the newest job; older ones stop
const { MASK: HOLE, PATCH: FIRST, SHAPE: SIZE, slot: at, toString: text, fromString: page } = DREAMER, letter = c => LETTERS.indexOf(c), START = letter('@'), GOAL = letter('F');
const short = a => ({ won: a.won, why: a.why, tape: a.tape, frames: a.frames, jumps: a.jumps, stuck: a.stuck, boots: a.end && a.end.boots, opened: a.end && count(a.end.open) });
const nap = ms => new Promise(r => setTimeout(r, Math.max(0, ms)));

// A page is dreamed in layers, as in dream/levels.py. The walls come first, and before the other walls the passages: the ten doorways of a dungeon, the
// three floors of a cave with their shafts. A place without a wall is only marked as free. Then the few things that everything hangs on, and then the rest.
const INSIDE = [...'.^oekDb@F'].map(letter), THING = new Set([...'F@bDk'].map(letter)), one = c => [letter(c), [letter(c)]], BRICK = letter('#');
const WALLS = [one('#'), [FREE, INSIDE]], REST = [...'.^oe'].map(one), THINGS_OF = { jungle: 'F@', cave: 'F@b', dungeon: 'DF@k' }, MOST = { F: 1, '@': 1, b: 1, D: 8, k: 2 };
// Every hidden letter gets a random turn. The letters of one turn don't know of each other, and the first ones decide the most, so they come one at a
// time; the last ones follow from what is there, so many can come at once. kinds: what can be written, and whose scores count for it.
async function paint(x, hole, steps, kinds, { me, pace = 0, ban, show, only }) {
  const todo = []; for (let i = FIRST; i < x.length; i++) if (x[i] === hole && (!only || only.has(i))) todo.push([Math.floor(Math.cbrt(Math.random()) * steps), i]);
  todo.sort((a, b) => a[0] - b[0]); const p = new Float64Array(kinds.length);
  for (let k = 0; k < todo.length;) {
    const began = performance.now(), turn = todo[k][0], score = NET(x);
    for (; k < todo.length && todo[k][0] === turn; k++) {
      const i = todo[k][1], o = i * K; let top = -1e9, sum = 0, j = 0; for (let c = 0; c < 10; c++) top = Math.max(top, score[o + c]);
      kinds.forEach(([c, from], n) => { p[n] = 0; if (!ban || !ban(i, c)) for (const q of from) p[n] += Math.exp(score[o + q] - top); sum += p[n]; });
      let d = Math.random() * sum; while (j < kinds.length - 1 && (d -= p[j]) > 0) j++;
      x[i] = kinds[j][0];
    }
    show(turn + 1, steps); await nap(pace - (performance.now() - began)); if (now !== me) return false;
  }
  return true;
}
const DOORWAYS = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [1, 2]].map(([r, c]) => [16 * r + 7, 16 * c + 15]).concat([0, 1, 2, 3].map(c => [15, 16 * c + 7])).map(([r, c]) => [0, 1, 2, 3].map(k => at('dungeon', r + (k & 1), c + (k >> 1))));
const FLOORS = new Set([8, 16, 24].flatMap(r => Array.from({ length: 64 }, (_, c) => at('cave', r, c)))), PASSAGES = { dungeon: new Set(DOORWAYS.flat()), cave: FLOORS, jungle: new Set() };
const passages = (x, game, steps, job) => game === 'dungeon' ? doorways(x, job) : game === 'cave' ? paint(x, HOLE, steps, WALLS, { ...job, only: FLOORS }) : true;
async function doorways(x, { me, pace = 0, show }) {                         // is this doorway open? One after the other, because each one depends on the others
  const todo = DOORWAYS.map(d => d.filter(i => x[i] === HOLE)).filter(d => d.length).sort(() => Math.random() - .5);
  for (const d of todo) {
    const began = performance.now(), score = NET(x); let wall = 0;
    for (const i of d) { const o = i * K; let sum = 0; for (const j of INSIDE) sum += Math.exp(score[o + j] - score[o + BRICK]); wall += 1 / (1 + sum) / d.length; }
    const v = Math.random() < wall ? BRICK : FREE; for (const i of d) x[i] = v;
    show(); await nap(pace - (performance.now() - began)); if (now !== me) return false;
  }
  return true;
}
// Second thoughts: hide an eighth of the walls and free places at a time, and look which ones don't fit all the others. Dream those spots again.
async function proofread(x, mine, game, rounds, job) {
  const H = SIZE[game][0];
  for (let r = 0; r < rounds; r++) {
    const turn = mine.map(m => m ? Math.floor(Math.random() * 8) : -1), bad = [];
    for (let k = 0; k < 8; k++) {
      const y = x.map((v, i) => turn[i] === k ? HOLE : v), score = NET(y);
      for (let i = FIRST; i < x.length; i++) if (turn[i] === k) { const o = i * K; let sum = 0; for (const j of INSIDE) sum += Math.exp(score[o + j] - score[o + BRICK]); const wall = 1 / (1 + sum); if ((x[i] === BRICK ? wall : 1 - wall) < .1) bad.push(i); }
      await nap(0); if (now !== job.me) return false;
    }
    if (!bad.length) return true;
    for (const i of bad) { const c = Math.floor((i - FIRST) / H), q = (i - FIRST) % H; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const j = i + a * H + b; if (q + b >= 0 && q + b < H && j >= FIRST && j < x.length && mine[j]) x[j] = HOLE; } }
    if (!await paint(x, HOLE, 8, WALLS, job)) return false;
  }
  return true;
}
// The things, on the finished map. There is one flag, so the scores for "flag" say where it is: draw its place, look again, and go on with the start
// and the boots. In a dungeon the door comes first and the key last. A second door or key comes as often as the model still expects one. A door is four tiles: once the first is
// there, the others go where they fit best.
async function furnish(x, kinds, { me, pace = 0, show }) {
  const p = new Float64Array(x.length);
  for (const ch of kinds) for (const c = letter(ch), part = ch === 'D' ? 4 : 1; ;) {
    const began = performance.now(); let n = 0, left = 0, free = 0; for (let i = FIRST; i < x.length; i++) { if (x[i] === c) n++; if (x[i] === FREE) free++; } if (n >= MOST[ch] || !free) break;
    const score = NET(x); for (let i = FIRST; i < x.length; i++) { p[i] = 0; if (x[i] !== FREE) continue; const o = i * K; let sum = 0; for (const j of INSIDE) sum += Math.exp(score[o + j] - score[o + c]); left += p[i] = 1 / sum; }
    if (n && n % part === 0 && Math.random() > left / part) break;
    let d = Math.random() * left, i = FIRST; if (n % part) i = p.indexOf(Math.max(...p)); else { while (i < x.length - 1 && (d -= p[i]) > 0) i++; while (x[i] !== FREE) i--; } x[i] = c;
    show(); await nap((n + 1) % part ? 0 : pace - (performance.now() - began)); if (now !== me) return false;
  }
  return true;
}
const lift = (x, keep = () => false) => { for (let i = FIRST; i < x.length; i++) if (!keep(i) && (!x[i] || THING.has(x[i]))) x[i] = FREE; }, drop = x => { for (let i = FIRST; i < x.length; i++) if (x[i] === FREE) x[i] = 0; };       // pick up the things, to put them in new places on the same map
function hide(x, game, box, all, keep = () => false) { let n = 0; for (let c = box.c; c < box.c + box.w; c++) for (let r = box.r; r < box.r + box.h; r++) { const i = at(game, r, c); if (!keep(i) && (all || x[i] !== START && x[i] !== GOAL)) { x[i] = HOLE; n++; } } return n; }
function lone(game, t, kinds = [['@', false], ['F', true]]) {                // one start, one flag: wipe the extra ones, put a missing one somewhere to stand
  const rows = t.split('\n').map(r => [...r]), H = rows.length, W = rows[0].length;
  for (const [ch, last] of kinds) {
    const found = [], free = [];
    for (let c = 0; c < W; c++) for (let r = 0; r < H; r++) { if (rows[r][c] === ch) found.push([r, c]); else if (rows[r][c] === '.' && (game === 'dungeon' || (rows[r + 1] || [])[c] === '#')) free.push([r, c]); }
    found.forEach(([r, c], i) => { if (i !== (last ? found.length - 1 : 0)) rows[r][c] = '.'; });
    if (!found.length && free.length) { const [r, c] = free[Math.floor(Math.random() * free.length)]; rows[r][c] = ch; }
  }
  return rows.map(r => r.join('')).join('\n');
}

async function dream(job) {                                                  // a whole level, or the holes in one; then mend it until it can be finished
  const me = now = job.id, { game, pace = 0, passes = 48, tries = 8 } = job; let x = page(game, job.page), n = 0; const given = Array.from(x, v => v !== HOLE && v !== FREE), mine = given.includes(false) && !job.whole, keep = i => mine && n < 6 && given[i];       // what somebody painted stays, as long as there is hope
  const tell = (more) => postMessage({ id: me, page: text(game, x), n, ...more });
  const place = more => furnish(x, THINGS_OF[game], { me, pace: pace * 4, show: () => tell({ layer: 2, ...more }) });
  const fill = async (steps, more) => { const mine = Array.from(x, (v, i) => v === HOLE && !PASSAGES[game].has(i)), walls = proof => ({ me, pace: proof ? pace / 2 : pace, show: () => tell({ layer: 1, proof, ...more }) });
    return await passages(x, game, steps >> 1, { me, pace: game === 'dungeon' ? pace * 2 : pace, show: () => tell({ layer: 0, ...more }) }) && await paint(x, HOLE, steps, WALLS, walls(false)) && await proofread(x, mine, game, 1, walls(true)) && await place(more) && await paint(x, FREE, steps >> 2, REST, { me, pace: pace * 2, show: () => tell({ layer: 3, ...more }) }); };
  if (!await fill(passes)) return;
  for (let last = null; ;) {
    const t = text(game, x), clean = lone(game, t); if (clean !== t) { x = page(game, clean); tell({ layer: 3 }); }
    const L = load(game, clean), a = solve(L), w = a.won ? weigh(L, clean, a) : null; if (a.won) last = { x: x.slice(), a, proper: w.proper };
    if (w && (w.proper || !job.whole) || n >= tries) { if (last) x = last.x; return tell({ done: true, ...short(last ? last.a : a), proper: !!last && last.proper }); }       // no luck: the last version that could be finished
    n++; const again = game === 'dungeon' ? n % 3 > 0 : a.won && (n % 2 === 0 || game === 'jungle'), box = again ? null : a.won ? leakBox(L, w.easy, n, Math.random) : mendBox(L, a, n, Math.random);       // often it is enough when the things find new places on the same map. In a dungeon the walls are hardly ever wrong
    tell({ stuck: a.won ? null : a.stuck, easy: a.won, again, box }); await nap(pace ? 700 : 0); if (now !== me) return; if (again) { lift(x, keep); tell({ layer: 2 }); if (!await place()) return; drop(x); continue; }
    if (hide(x, game, box, false, keep) < 12) hide(x, game, box); tell({ layer: 1, box }); if (!await fill(16, { box })) return;
  }
}

// Harder: hide a piece, dream it again, and keep it if the good player now needs more jumps, or more time.
const asks = (game, a) => game === 'jungle' ? a.jumps + a.frames / 1e4 : a.frames, some = n => Math.floor(Math.random() * n);
async function harder(job) {
  const me = now = job.id, { game, pace = 0, tries = 40 } = job, { rows: H, cols: W } = GAMES[game];
  const judge = x => { const t = text(game, x), L = load(game, t), a = solve(L); return { a, proper: a.won && weigh(L, t, a).proper }; };
  let x = page(game, job.page), top = judge(x), kept = 0; if (!top.a.won) return;
  for (let n = 1; n <= tries; n++) {
    const y = x.slice(), h = game === 'jungle' ? H : 7 + some(8), w = 6 + some(9), moved = game === 'dungeon' ? n % 3 > 0 : game === 'cave' && n % 3 === 0, box = moved ? null : { r: some(H - h + 1), c: some(W - w + 1), h, w };       // or the things find new places instead: every third time, in a dungeon two times out of three
    if (moved) lift(y); else hide(y, game, box); const show = () => postMessage({ id: me, harder: n, kept, page: text(game, y), box }); show(); await nap(pace); if (now !== me) return;
    if (!moved && (!await passages(y, game, 6, { me, show: () => 0 }) || !await paint(y, HOLE, 12, WALLS, { me, pace, show })) || !await furnish(y, THINGS_OF[game], { me, pace, show })) return;
    if (moved) drop(y); else if (!await paint(y, FREE, 3, REST, { me, pace, show })) return;
    const t = lone(game, text(game, y)); y.set(page(game, t)); const q = judge(y), up = q.a.won && (q.proper || !top.proper) && asks(game, q.a) > asks(game, top.a); if (up) { x = y; top = q; kept++; }
    postMessage({ id: me, harder: n, up, kept, tried: true, page: text(game, x), ...short(top.a) }); await nap(pace * (up ? 9 : 2)); if (now !== me) return;
  }
  postMessage({ id: me, harder: tries, kept, done: true, page: text(game, x), ...short(top.a) });
}

async function ahead(job) {                                                  // the next stretch of a jungle without an end
  const me = now = job.id, { pace = 0, passes = 24 } = job, H = 16, W = 128, half = W / 2, first = !job.page;
  const old = first ? null : load('jungle', job.page), blank = () => page('jungle', first ? Array(H).fill('?'.repeat(W)).join('\n') : job.page.split('\n').map(r => r.slice(half) + '?'.repeat(half)).join('\n'));
  const ban = (i, c) => c === letter('e') && i >= at('jungle', 0, W - 5);          // no creature that would walk over the edge
  let x = blank(), n = 0; const tell = more => postMessage({ id: me, ahead: true, page: text('jungle', x), n, ...more });
  for (let steps = first ? 48 : passes; ; steps = 12) {
    const show = () => tell({ layer: 1 }); const mine = Array.from(x, v => v === HOLE); if (!await paint(x, HOLE, steps, WALLS, { me, pace, show }) || !await proofread(x, mine, 'jungle', 1, { me, pace: pace / 2, show })) return;
    if (first && !await furnish(x, '@', { me, pace, show }) || !await paint(x, FREE, steps >> 2, REST, { me, pace, ban, show })) return;
    if (first) x = page('jungle', lone('jungle', text('jungle', x), [['@', false]]));
    let foes = 0; for (let i = FIRST; i < x.length; i++) if (x[i] === 4 && ++foes > 14) x[i] = 0;
    const L = load('jungle', text('jungle', x)), a = onward(L, first ? null : carry(old, job.rest, L, half));
    if (a.won) return tell({ ready: true, tape: a.tape, rest: a.rest });
    if (++n % 7 === 0) x = blank();                                          // no luck: start this stretch over
    else { const box = mendBox(L, a, n % 7, Math.random); if (!first) { box.c = Math.max(half, box.c); box.w = Math.min(box.w, W - box.c); } hide(x, 'jungle', box, true); }
  }
}
onmessage = e => { const m = e.data;
  if (m.model) { const net = DREAMER.unpack(m.model); try { NET = DREAMER.fast(net, m.code); } catch (_) { NET = DREAMER.network(net); } }
  else if (m.stop) now = -1;
  else if (m.check) { now = m.id; postMessage({ id: m.id, checked: true, page: m.check, ...short(solve(load(m.game, m.check))) }); }
  else if (m.ahead) ahead(m); else if (m.harder) harder(m); else dream(m);
};
