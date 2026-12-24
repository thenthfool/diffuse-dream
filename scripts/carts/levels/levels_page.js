const D = /*DATA*/null, $ = i => document.getElementById(i), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const url = URL.createObjectURL(new Blob([$('engine').textContent, $('worker').textContent], { type: 'text/javascript' })), helper = new Worker(url);
const code = Uint8Array.from(atob(D.code), c => c.charCodeAt(0)), models = {};
let game = 'jungle', page = [], L = null, back = null, best = null, id = 0, who = D.who[D.who.length - 1][0];
// mode: ready, you, watch, over, dream. In a page, ? can still be anything, and - is a free place where nobody has said yet what is there
const open = r => /[?-]/.test(r);
let mode = 'ready', s = null, taken = new Set(), look = 1, t = 0, tape = null, at = 0, falls = 0, safe = [], pause = 0, box = null, fresh = null, stuck = null, brush = null, edited = false;
let idle = true;                                                             // nobody has touched anything yet: the good player shows the way
for (const v of ['pointerdown', 'keydown']) addEventListener(v, () => { idle = false; }, { once: true, capture: true });
let run = null;                                                            // the jungle without an end: how far away its beginning is, and what comes next

// ---- the map of the whole level. In the jungle without an end, the stretch that is being dreamed hangs on to its right side
const map = $('map'), mx = map.getContext('2d'), wide = () => run ? page.map((r, i) => r + run.coming[i]) : page;
function drawMap() {
  if (!page.length) return; const all = wide(), H = all.length, W = all[0].length, k = 2048 / (W * 8); if (map.width !== 2048 || map.height !== Math.round(H * 8 * k)) { map.width = 2048; map.height = Math.round(H * 8 * k); }
  mx.setTransform(k, 0, 0, k, 0, 0); mx.imageSmoothingEnabled = false; mx.drawImage(back, 0, 0);
  const live = L && s && (mode === 'you' || mode === 'watch' || mode === 'over');
  all.forEach((row, r) => { for (let c = 0; c < W; c++) { const n = THING[row[c]]; if (!n || live && row[c] === '@') continue;
    if (live && c < L.W) { const i = r * L.W + c, q = L.tile[i]; if (q === COIN && taken.has(i) || q === KEY && s.got >> L.id[i] & 1 || q === DOOR && s.open >> L.id[i] & 1 || q === BOOTS && s.boots) continue; }
    mx.drawImage(art(n), c * 8, r * 8); } });
  if (!live) things(mx, game, all, THING); else {
    if (run) things(mx, game, run.coming, THING, L.W);
    L.foes.forEach((f, i) => { if (!(s.dead >> i & 1)) { const g = f.go[s.t % PERIOD]; mx.drawImage(art(FOE[game][f.floor ? 0 : 1] + '1'), (f.x + f.dc * g) / 2, (f.y + f.dr * g) / 2); } });
    const cam = camera(L, s, look); mx.drawImage(art('stand', look < 0), s.x / 2 - 1, s.y / 2 - (L.side ? 0 : 1)); mx.strokeStyle = '#f7f2e4'; mx.lineWidth = 1.5; mx.strokeRect(cam.x + .75, cam.y + .75, 126.5, 126.5);
    const m = $('mapbox'), more = m.scrollWidth - m.clientWidth; if (more > 8) m.scrollLeft = (cam.x + 64) / (W * 8) * m.scrollWidth - m.clientWidth / 2; }       // on a phone the map follows the hero
  if (fresh) { mx.fillStyle = 'rgba(247,242,228,.55)'; for (const [r, c] of fresh) mx.fillRect(c * 8, r * 8, 8, 8); }
  if (box) { mx.strokeStyle = '#f8d24c'; mx.lineWidth = 3; mx.strokeRect(box.c * 8, box.r * 8, box.w * 8, box.h * 8); }
  if (stuck !== null) { const w = page[0].length; mx.strokeStyle = '#e2503f'; mx.lineWidth = 3; mx.beginPath(); mx.arc(stuck % w * 8 + 4, (stuck / w | 0) * 8 + 4, 13, 0, 7); mx.stroke(); }
}
function setPage(text, quiet, coming) {                                       // quiet: don't light up the letters that are new
  const old = page.length ? wide() : []; if (text) page = text.split('\n'); if (run && coming) run.coming = coming;
  const all = wide(), W = all[0].length, H = all.length; fresh = null;
  if (!quiet && old.length === H && old[0].length === W) { fresh = []; all.forEach((r, i) => { if (r !== old[i]) for (let c = 0; c < W; c++) if (r[c] !== old[i][c] && r[c] !== '?' && r[c] !== '-') fresh.push([i, c]); }); }
  if (!back || back.width !== W * 8 || back.height !== H * 8) { back = document.createElement('canvas'); back.width = W * 8; back.height = H * 8; }
  backdrop(back.getContext('2d'), game, all); drawMap();
}
// ---- the game
const cv = $('cv'), cx = cv.getContext('2d'); cx.imageSmoothingEnabled = false;
function say(x) { $('say').innerHTML = x ? '<span></span>' : ''; if (x) $('say').firstChild.textContent = x; }
function blank() { L = s = best = null; cx.fillStyle = BACK[game]; cx.fillRect(0, 0, 128, 128); say(''); score(); }
function draw() { if (!L || !s) return; scene(cx, L, page, back, s, taken, look, camera(L, s, look), t); }
function mark(m) { mode = m; $('mode').textContent = { ready: '', you: 'you are playing', watch: 'the good player', over: '', dream: 'dreaming' }[m]; $('go').textContent = m === 'ready' || m === 'dream' ? 'Play' : 'Start again'; $('watch').classList.toggle('on', m === 'watch'); for (const b of ['go', 'watch']) $(b).disabled = m === 'dream' || page.some(open) || !L || !L.start || (b === 'watch' && !(best && best.won)); $('dream').textContent = m === 'dream' && !run ? 'Stop' : run ? 'Dream another one' : 'Dream a new level'; if (run) $('watch').disabled = m === 'dream'; if (m === 'dream') $('harder').hidden = true; }
function setUp(text, verdict) { run = null; setPage(text, true); L = load(game, text); best = verdict; box = stuck = null; reset(); mark('ready'); say(L.start ? 'press a button to play' : 'no start yet'); note(); drawMap(); }
function reset() { s = L.start ? begin(L) : null; taken = new Set(); look = 1; t = at = falls = pause = 0; safe = []; if (s) draw(); score(); }
const secs = f => (f / 30).toFixed(1) + ' s';
function score() { const c = L ? L.coins : 0, me = s && (mode === 'you' || mode === 'over' && !tape); $('ys').textContent = me ? secs(t) : '–'; $('yf').textContent = me ? falls : '–'; $('yc').textContent = me ? taken.size + ' of ' + c : '–'; if (run) { $('far').textContent = L ? run.far : 0; $('left').textContent = 3 - falls; $('gold').textContent = run.coins + taken.size; $('best').textContent = Math.max(record, mode === 'you' ? run.far : 0) || '–'; } $('gs').textContent = best && best.won ? secs(best.frames) : '–'; $('gj').textContent = best && best.won ? 0 : '–'; $('gc').textContent = best && best.won && best.tape ? (best.coins ??= purse(best.tape)) + ' of ' + c : '–'; }
function purse(tape) { const q = begin(L), got = new Set(); for (const b of tape) for (let k = 0; k < HOLD; k++) { const r = step(L, q, b); touch(q, i => got.add(i)); if (r) return got.size; } return got.size; }
function touch(q, f) { for (let r = q.y >> 4; r <= q.y + L.tall - 1 >> 4; r++) for (let c = q.x >> 4; c <= q.x + WIDE - 1 >> 4; c++) if (r >= 0 && r < L.H && c >= 0 && c < L.W && L.tile[r * L.W + c] === COIN) f(r * L.W + c); }
function start() { if (run && run.away) return endless(true); if (!L || !L.start || mode === 'dream') return; tape = null; reset(); mark('you'); say(''); $('out').textContent = ''; }
function watch() { if (run && (run.away || mode === 'over')) return endless(true, true); if (!run && (!best || !best.won)) return; tape = run ? run.tape : best.tape; reset(); mark('watch'); say('press a button to take over'); $('out').textContent = ''; }
const held = new Set(), KEYS = { ArrowLeft: LEFT, ArrowRight: RIGHT, ArrowUp: UP, ArrowDown: DOWN, ' ': JUMP, z: JUMP, x: JUMP, a: LEFT, d: RIGHT, w: UP, s: DOWN };
const buttons = () => { let b = 0; for (const k of held) b |= k; return b; };
function frame() {
  if (pause) { if (!--pause) { const q = safe.length > 1 ? safe[Math.max(0, safe.length - 5)] : null; if (q) { s = { ...q.s }; look = q.look; safe.length = Math.max(1, safe.length - 4); } else s = begin(L); say(''); } return; }
  if (run) { const c = s.x >> 4; if (c >= 80 && run.ready) slide(); if (s.x >> 4 > 114 && !run.ready || mode === 'watch' && at >= tape.length * HOLD) { if (!run.slow) { run.slow = true; say('dreaming…'); } return; } if (run.slow) { run.slow = false; say(''); } }
  let b = mode === 'watch' ? tape[Math.floor(at / HOLD)] || 0 : buttons(); if (mode === 'watch') at++;
  if (b & LEFT) look = -1; if (b & RIGHT) look = 1; const r = step(L, s, b); s.moving = !L.side && b & 15; t++; if (run) run.far = Math.max(run.far, run.away + (s.x >> 4) - run.from);
  touch(s, i => taken.add(i));
  if (mode === 'you' && t % 6 === 0 && (L.side ? s.on === 3 : true)) { safe.push({ s: { ...s }, look }); if (safe.length > 60) safe.shift(); }
  if (r === 1) { if (mode === 'watch') { mark('over'); return; } falls++; if (run && falls === 3) { const top = run.far > record; if (top) { record = run.far; try { localStorage.setItem('dreamed-jungle', record); } catch (_) {} } score(); mark('over'); say(run.far + ' tiles'); $('out').textContent = `You got ${run.far} tiles far.` + (top ? ' That is your best so far.' : ` Your best is ${record}.`) + ' Nobody will ever run through this jungle again.'; return; } pause = 18; say('ouch'); score(); }
  if (r === 2) { const was = mode; mark('over'); score(); say(was === 'you' ? 'you made it' : 'your turn?'); $('out').textContent = was === 'you' ? (falls ? `You made it in ${secs(t)}, with ${falls} ${falls === 1 ? 'fall' : 'falls'}.` : `You made it in ${secs(t)} without a fall.`) + (best && best.won ? t < best.frames ? ' Faster than the good player!' : ` The good player needs ${secs(best.frames)}.` : ' The good player never managed that!') : `The good player: ${secs(best.frames)}${L.side ? ', ' + some(best.jumps, 'jump', 'jumps') : ''}.`; }
}
let last = 0, seen = true; if ('IntersectionObserver' in window) new IntersectionObserver(z => { seen = z[z.length - 1].isIntersecting; }).observe($('stage'));
(function loop(ts) { requestAnimationFrame(loop); if (ts - last < 32) return; const n = Math.min(6, Math.round((ts - last) / 33.33)); last = n < 6 ? last + n * 33.33 : ts;       // a slow screen skips pictures, not time
  if (!seen || mode !== 'you' && mode !== 'watch') return; for (let k = 0; k < n && (mode === 'you' || mode === 'watch'); k++) frame(); draw(); drawMap(); if (mode === 'you' || run) score(); })(0);
function press(k, d) { if (d && mode === 'ready' && s) start(); if (d && mode === 'watch') { mark('you'); tape = null; say(''); if (run) { run.from = run.away + (s.x >> 4); run.far = 0; run.coins = -taken.size; } } d ? held.add(k) : held.delete(k); }
addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey || e.altKey || !(e.key in KEYS)) return; const on = e.target.closest && e.target.closest('button,summary,a,input,select'); if (on && (e.key === ' ' || e.target.type === 'range')) return; if (!seen || mode === 'over' || mode === 'dream') return; e.preventDefault(); if (!e.repeat) press(KEYS[e.key], true); });
addEventListener('keyup', e => { if (e.key in KEYS) press(KEYS[e.key], false); }); addEventListener('blur', () => held.clear());
document.querySelectorAll('#pad [data-b]').forEach(b => { const k = +b.dataset.b; b.addEventListener('pointerdown', e => { e.preventDefault(); press(k, true); b.classList.add('on'); try { b.setPointerCapture(e.pointerId); } catch (_) {} }); for (const v of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(v, () => { press(k, false); b.classList.remove('on'); }); });

// ---- dreaming
const status = (x, quiet) => { $('status').textContent = x; if (!quiet) $('tell').textContent = x; };
async function model() {
  const k = who + game; if (models[k]) return models[k]; status(`Fetching the dreamer (${D.size} MB)…`); const r = await fetch(D.files[who][game]); if (!r.ok) throw new Error(r.status); return models[k] = await r.arrayBuffer();
}
let loaded = null;
async function fetched(mine) { try { const k = who + game, m = await model(); if (id !== mine) return false; if (loaded !== k) { helper.postMessage({ model: m, code }); loaded = k; } return true; } catch (e) { status('Couldn’t fetch the dreamer. Try again?'); mark('ready'); return false; } }
async function dream(pageText) {
  if (run) return endless();
  if (mode === 'dream' && climb) { helper.postMessage({ stop: 1 }); return settled(); }
  if (mode === 'dream') { id++; helper.postMessage({ stop: 1 }); page.some(open) ? (mark('ready'), status('Stopped. Press “Fill in the holes” to go on.'), say(''), holes()) : setUp(page.join('\n'), null); return; }
  const mine = ++id; mark('dream'); tape = null; best = null; box = stuck = null; say(''); $('out').textContent = ''; edited = false;
  if (!await fetched(mine)) return;
  setPage(pageText || Array(D.shape[game][0]).fill('?'.repeat(D.shape[game][1])).join('\n'), true); blank(); say('dreaming…');
  status('Dreaming…'); helper.postMessage({ id: mine, game, page: page.join('\n'), whole: !pageText, pace: calm ? 0 : 70 });
}
// a piece at a time is dreamed again, and stays if the good player needs longer
let climb = null;
async function harder() {
  if (mode === 'dream' || run || !best || !best.won) return; const mine = ++id; climb = { from: best, now: best, page: page.join('\n') }; mark('dream'); tape = null; box = stuck = null; $('out').textContent = ''; blank(); say('dreaming…');
  if (!await fetched(mine)) return; helper.postMessage({ id: mine, harder: true, game, page: climb.page, pace: calm ? 0 : 45 });
}
const much = q => game === 'jungle' ? some(q.jumps, 'jump', 'jumps') : secs(q.frames);
function climbed(m) {
  if (m.tried || m.done) { climb.now = m; climb.page = m.page; } box = m.box || null; setPage(m.page, m.tried && !m.up); if (!m.up) fresh = null;
  if (m.done) return settled(); status(`Piece ${m.harder} of 40. The good player needed ${much(climb.from)} at first` + (climb.now === climb.from ? '.' : `, now ${much(climb.now)}.`), true);
}
function settled() { const c = climb; climb = null; id++; setUp(c.page, c.now); holes(); status(c.now === c.from || much(c.from) === much(c.now) ? 'No harder than before. Try again?' : `Harder: the good player needed ${much(c.from)}, now ${much(c.now)}.`); drawMap(); }
helper.onmessage = e => { const m = e.data; if (m.id !== id) return; if (m.ahead) return stretch(m); if (m.harder) return climbed(m);
  if (m.checked) { if (m.page !== page.join('\n')) return; best = m; stuck = m.won ? null : m.stuck ?? null; note(); score(); mark(mode === 'dream' ? 'ready' : mode); holes(); drawMap(); if (idle && m.won && !calm) watch(); return; }
  if (m.done) { setUp(m.page, m); stuck = m.won ? null : m.stuck ?? null; holes(); drawMap(); return; }
  if (m.stuck !== undefined) { stuck = m.stuck ?? null; box = m.box; setPage(m.page, true); status((m.easy ? 'Too easy: ' + ({ jungle: 'the flag is just around the corner.', dungeon: 'the good player got to the flag without opening a door.', cave: 'the good player got to the flag without the boots.' })[game] : 'The good player gets stuck here.') + (m.again ? ` It looks for new places for ${{ jungle: 'the start and the flag', dungeon: 'the start, the flag, the key and the door', cave: 'the start, the flag and the boots' }[game]} (${m.n}).` : ` It dreams that piece again${m.n > 1 ? ' (' + m.n + ')' : ''}.`)); drawMap(); return; }
  stuck = null; box = m.box || null; setPage(m.page); if (!m.box) { const n = page.reduce((a, r) => a + r.split('?').length - 1, 0);
    status(m.layer === 0 ? ({ dungeon: 'First it decides which of the ten doorways between the rooms are open…', cave: 'First the three floors, with a shaft through each…' })[game] : m.proof ? 'It checks its walls. Where a tile doesn’t fit the others, it dreams that spot again…' : m.layer === 1 ? `${game === 'jungle' ? 'First' : 'Then'} the walls. ${n.toLocaleString('en')} of 2,048 places are still open…` : m.layer === 2 ? `Then the things that everything hangs on: ${{ jungle: 'the flag and the start', dungeon: 'the door, the flag, the start and the key', cave: 'the flag, the start and the boots' }[game]}…` : 'And last the coins, the creatures and the spikes…', true); } drawMap(); };
const some = (n, one, many) => n === 1 ? 'one ' + one : n + ' ' + many;
function words(q) { return [secs(q.frames) + ' for the good player', game === 'dungeon' ? q.opened ? some(q.opened, 'locked door', 'locked doors') : 'no locked door' : some(q.jumps, 'jump', 'jumps'), game === 'cave' ? q.boots ? 'with the boots' : 'without the boots' : ''].filter(Boolean).join(', '); }
function note() {
  if (!best) { status(''); return; } const n = best.n;
  status(best.won ? `It can be finished: ${words(best)}.` + (n ? ` It took ${n === 1 ? 'one repair' : n + ' repairs'}.` : '') : best.why === 'no start' ? 'It has no start. Paint one?' : best.why === 'no flag' ? 'It has no flag. Paint one?' : best.why === 'gave up' ? 'The good player gave up. Maybe you find a way?' : 'The good player can’t finish this one. The red ring shows how far it got.');
}
// ---- a jungle without an end: a window of 128 columns that moves on by 64 as soon as the next stretch is there
let record = 0; try { record = +localStorage.getItem('dreamed-jungle') || 0; } catch (_) {}
const holesOf = w => Array(16).fill('?'.repeat(w));
async function endless(go, watching) {
  const mine = ++id; helper.postMessage({ stop: 1 }); L = s = best = null; tape = null; box = stuck = null; page = holesOf(128); run = { away: 0, far: 0, from: 0, coins: 0, coming: holesOf(64), ready: null, tape: [], go, watching }; setPage(null, true); mark('dream'); blank(); say('dreaming…'); $('out').textContent = ''; score();
  if (!await fetched(mine)) return; status('The model dreams the first stretch…'); helper.postMessage({ id: mine, ahead: true, pace: calm ? 0 : 40 });
}
function stretch(m) {                                                         // news from the dreamer
  const rows = m.page.split('\n');
  if (!L) { setPage(m.page); if (!m.ready) return; L = load('jungle', m.page); run.tape.push(...m.tape); reset(); run.from = L.start[1]; mark('ready'); say('press a button to run'); status('The model is always one stretch ahead of you. Three falls and it’s over.'); const { go, watching } = run; if (watching) watch(); else if (go) start(); next(m.page, m.rest); return; }
  setPage(null, false, rows.map(r => r.slice(64))); if (m.ready) { run.ready = m; run.tape.push(...m.tape); }
}
const next = (page, rest) => helper.postMessage({ id, ahead: true, page, rest, pace: calm ? 0 : 40 });
function slide() {
  const m = run.ready, M = load('jungle', m.page), move = q => carry(L, q, M, 64); s = Object.assign(move(s), { moving: s.moving });
  safe = safe.filter(q => q.s.x > 65 * TILE).map(q => ({ ...q, s: move(q.s) })); for (const i of taken) if (i % 128 < 64) run.coins++; taken = new Set([...taken].filter(i => i % 128 >= 64).map(i => i - 64));
  L = M; run.away += 64; run.ready = null; page = m.page.split('\n'); setPage(null, true, holesOf(64)); next(m.page, m.rest);
}
// ---- painting
const BRUSH = [['?', 'hide', 'hidden'], ['.', 'air', null], ['#', 'wall', 'Wall'], ['^', 'spikes', 'Spike'], ['o', 'coin', 'coin1'], ['e', 'creature', 'foe'], ['k', 'key', 'key'], ['D', 'door', 'door'], ['b', 'boots', 'boots'], ['@', 'start', 'stand'], ['F', 'flag', 'flag1']];
const useful = c => !({ k: 'dungeon', D: 'dungeon', b: 'cave' })[c] || ({ k: 'dungeon', D: 'dungeon', b: 'cave' })[c] === game;       // no boots in a dungeon
function brushes() { $('brushes').innerHTML = BRUSH.map((b, i) => !useful(b[0]) ? '' : `<button data-k="${i}" aria-pressed="${brush === i}"><canvas width="8" height="8" aria-hidden="true"></canvas><span>${b[1]}</span></button>`).join(''); $('brushes').querySelectorAll('button').forEach(b => { const i = +b.dataset.k, x = b.firstChild.getContext('2d'), n = BRUSH[i][2]; x.fillStyle = i ? BACK[game] : '#0d1626'; x.fillRect(0, 0, 8, 8); if (n) x.drawImage(art(n === 'Wall' ? game + (game === 'dungeon' ? 'Top' : 'Wall') : n === 'Spike' ? game + 'Spike' : n === 'foe' ? FOE[game][0] + '1' : n), 0, 0); b.onclick = () => { brush = brush === i ? null : i; brushes(); $('map').style.touchAction = brush === null ? '' : 'none'; $('map').style.cursor = brush === null ? '' : 'crosshair'; $('brushes').querySelector(`[data-k="${i}"]`).focus(); }; }); }
function holes() { const n = page.reduce((a, r) => a + r.split(/[?-]/).length - 1, 0), sick = !n && best && !best.won; $('fill').hidden = !n && !sick || mode === 'dream'; $('fill').textContent = n ? 'Fill in the holes' : 'Let the model mend it'; $('harder').hidden = !!n || !best || !best.won || mode === 'dream' || !!run; return n; }
let down = false, from = null;                                               // from: where the brush was a moment ago, so that a quick stroke has no gaps
function dab(e) { const r = map.getBoundingClientRect(), W = page[0].length, H = page.length, c = Math.floor((e.clientX - r.left) / r.width * W), q = Math.floor((e.clientY - r.top) / r.height * H), ch = BRUSH[brush][0], R = ch === '?' ? 2 : 0, rows = page.map(x => [...x]); let hit = false;
  const single = ch === '@' || ch === 'F', [c0, q0] = from && !single ? from : [c, q], n = Math.max(1, Math.abs(c - c0), Math.abs(q - q0)); from = [c, q];
  if (single) rows.forEach(x => x.forEach((v, i) => { if (v === ch) x[i] = '.'; }));
  for (let k = 0; k <= n; k++) { const a = Math.round(q0 + (q - q0) * k / n), b = Math.round(c0 + (c - c0) * k / n); for (let i = a - R; i <= a + R; i++) for (let j = b - R; j <= b + R; j++) if (rows[i] && rows[i][j] !== undefined && rows[i][j] !== ch) { rows[i][j] = ch; hit = true; } }
  if (hit) { if (mode !== 'ready') { mark('ready'); tape = null; } edited = true; best = null; stuck = box = null; setPage(rows.map(x => x.join('')).join('\n'), true); } }
map.addEventListener('pointerdown', e => { if (brush === null || mode === 'dream' || run) return; e.preventDefault(); down = true; from = null; try { map.setPointerCapture(e.pointerId); } catch (_) {} dab(e); });
map.addEventListener('pointermove', e => { if (down) dab(e); });
for (const v of ['pointerup', 'pointercancel']) map.addEventListener(v, () => { if (!down) return; down = false; if (!edited) return; const text = page.join('\n');
  if (holes()) { blank(); mark('ready'); status('Paint what you like, then let it fill in the holes.'); return; }
  L = load(game, text); reset(); mark('ready'); say(L.start ? 'press a button to play' : ''); status('Asking the good player…'); helper.postMessage({ check: text, game, id: ++id }); });
// ---- choosing
function choose(g, level) { if (mode === 'dream' || run) { id++; helper.postMessage({ stop: 1 }); } const free = g === 'endless', tab = g; if (free) g = 'jungle'; run = climb = null; mode = 'ready'; game = g; page = []; back = null; document.querySelectorAll('[data-game]').forEach(b => b.setAttribute('aria-pressed', b.dataset.game === tab)); $('keys').textContent = D.keys[g]; $('about').textContent = D.about[tab]; $('hint').textContent = D.hint[g]; $('name').textContent = free ? 'jungle without an end' : g; for (const i of ['hint', 'brushes', 'times', 'past']) $(i).hidden = free; $('miles').hidden = !free; if (free) { $('fill').hidden = $('harder').hidden = true; $('mapbox').className = 'mapbox long'; $('pad').classList.remove('above'); brush = null; map.style.touchAction = map.style.cursor = ''; endless(); return; } $('mapbox').className = 'mapbox ' + (g === 'jungle' ? 'long' : 'tall'); $('pad').classList.toggle('above', g === 'dungeon'); shelf(); const q = level || D.first[g]; setUp(q.text, q); holes(); $('fill').hidden = true; if (brush !== null && !useful(BRUSH[brush][0])) { brush = null; map.style.touchAction = map.style.cursor = ''; } brushes(); if (!q.tape) helper.postMessage({ check: q.text, game, id: ++id }); }
function shelf() { const u = $('shelf'); u.className = 'levels' + (game === 'jungle' ? ' long' : ''); u.innerHTML = D.shelf[game].map((q, i) => `<li><button data-i="${i}"><canvas aria-hidden="true"></canvas>${words(q)}</button></li>`).join(''); u.querySelectorAll('button').forEach((b, i) => { const q = D.shelf[game][i], p = q.text.split('\n'), c = b.querySelector('canvas'), x = c.getContext('2d'); c.width = p[0].length * 8; c.height = p.length * 8; backdrop(x, game, p); things(x, game, p); b.onclick = () => { b.blur(); if (mode === 'dream') { id++; helper.postMessage({ stop: 1 }); } $('fill').hidden = true; setUp(q.text, q); helper.postMessage({ check: q.text, game, id: ++id }); $('stage').scrollIntoView({ behavior: calm ? 'auto' : 'smooth' }); }; }); }
document.querySelectorAll('[data-game]').forEach(b => { b.onclick = () => { b.blur(); choose(b.dataset.game); }; });
$('go').onclick = () => { $('go').blur(); start(); }; $('watch').onclick = () => { $('watch').blur(); watch(); }; $('dream').onclick = () => { $('dream').blur(); $('fill').hidden = true; dream(); }; $('harder').onclick = () => { $('harder').blur(); harder(); }; $('fill').onclick = () => { $('fill').blur(); $('fill').hidden = true; dream(page.join('\n')); };
if (D.who.length > 1) { $('who').innerHTML = '<span class="mute">by the model</span>' + D.who.map(w => `<button data-w="${w[0]}">${w[1]}</button>`).join(''); const set = w => { who = w; $('who').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.w === w)); }; $('who').querySelectorAll('button').forEach(b => { b.onclick = () => set(b.dataset.w); }); set(who); }
choose('jungle');
