// The helper beside the page, run without a browser: with a stand-in that copies old levels, or with a real network: node test_worker.js [file.bin]
'use strict';
const fs = require('fs'), vm = require('vm'), here = __dirname + '/', root = here + '../../../', src = f => fs.readFileSync(f === 'levels.js' ? root + 'carts/levels.js' : f.startsWith('data/') ? root + 'runs/levels-lab/' + f : here + f, 'utf8'), real = process.argv[2];
const plain = g => src(`data/plain-${g}.jsonl`).trim().split('\n').slice(0, 300).map(l => JSON.parse(l).text);
const box = { performance, setTimeout, TextDecoder, WebAssembly, console, onmessage: null }; let hear = null; box.postMessage = m => hear && hear(m); vm.createContext(box);
vm.runInContext(src('levels.js') + '\n' + src('dreamer.js').replace("'use strict';\n", '') + '\n' + src('levels_worker.js') + '\nglobalThis.setNet = f => { NET = f; }; globalThis.api = { load, begin, step, carry, HOLD, DREAMER };', box);
const { load, begin, step, carry, HOLD, DREAMER } = box.api, K = DREAMER.LETTERS.length;
if (real) { const b = fs.readFileSync(real), m = DREAMER.unpack(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); box.setNet(DREAMER.fast(m, fs.readFileSync(here + 'dreamer.wasm'))); }
else { const pool = { j: plain('jungle'), d: plain('dungeon'), c: plain('cave') }, name = { j: 'jungle', d: 'dungeon', c: 'cave' }; let pages = {}, turn = 0;
  for (const g in pool) pages[g] = pool[g].map(t => DREAMER.fromString(name[g], t));
  box.setNet(x => { const g = 'jdc'[[11, 12, 13].indexOf(x[0])], p = pages[g][Math.floor(turn++ / 24) % 300], o = new Float32Array(x.length * K).fill(-8); for (let i = 0; i < x.length; i++) o[i * K + p[i]] = 4; return o; }); }
const ask = (m, end) => new Promise(done => { const seen = []; hear = q => { seen.push(q); if (end(q)) { hear = null; done(seen); } }; box.onmessage({ data: m }); });
(async () => {
  let id = 0; const blank = g => { const [h, w] = DREAMER.SHAPE[g]; return Array(h).fill('?'.repeat(w)).join('\n'); };
  for (const game of process.argv[3] ? [process.argv[3]] : ['jungle', 'dungeon', 'cave']) {
    const t = Date.now(), all = [], good = []; for (let n = 0; n < 8; n++) { const seen = await ask({ id: ++id, game, page: blank(game), whole: true }, q => q.done), z = seen.at(-1); if (/[?-]/.test(z.page) || z.page.split('@').length !== 2 || z.page.split('F').length !== 2) throw new Error('not one start and one flag, or a hole'); all.push(`${z.won ? (z.frames / 30).toFixed(1) + ' s' : 'no'}${z.proper ? '' : ' (easy)'}/${z.n}`); if (z.proper) good.push(z); }
    console.log(game, 'eight levels, seconds for the good player / pieces dreamed again:', all.join('  '), '| proper', good.length, 'of 8 |', Math.round((Date.now() - t) / 8), 'ms each');
    for (const z of good.slice(0, 2)) { const t1 = Date.now(), seen = await ask({ id: ++id, game, page: z.page, harder: true, tries: 24 }, q => q.done), y = seen.at(-1), L = load(game, y.page), s = begin(L); let r = 0, f = 0; for (const b of y.tape) for (let k = 0; k < HOLD && !r; k++) { r = step(L, s, b); f++; }
      if (r !== 2 || f !== y.frames) throw new Error('the proof failed'); if (/[?-]/.test(y.page)) throw new Error('hole'); console.log('  harder:', game === 'jungle' ? `${z.jumps} -> ${y.jumps} jumps` : `${(z.frames / 30).toFixed(1)} -> ${(y.frames / 30).toFixed(1)} s`, `${y.kept} of 24 pieces kept, ${Math.round((Date.now() - t1) / 24)} ms a piece`); }
  }
  if (real) for (const game of process.argv[3] ? [process.argv[3]] : ['jungle', 'dungeon', 'cave']) {       // the right half of a plain level is hidden, and the model finishes it
    const got = [], same = []; for (const t of plain(game).slice(0, 8)) { const half = t.split('\n').map(r => r.slice(0, r.length / 2) + '?'.repeat(r.length / 2)).join('\n'), z = (await ask({ id: ++id, game, page: half }, q => q.done)).at(-1); got.push(`${z.won ? (z.frames / 30).toFixed(1) + ' s' : 'no'}${z.proper ? '' : ' (easy)'}/${z.n}`); let d = 0, n = 0; z.page.split('\n').forEach((r, i) => { for (let c = 0; c < r.length / 2; c++) { n++; if (r[c] !== half.split('\n')[i][c]) d++; } }); same.push(d); }
    console.log(game, 'half a level given, half dreamed:', got.join('  '), '| letters changed in the given half', same.join(' ')); }
  if (process.argv[3] && process.argv[3] !== 'jungle') return;
  const t0 = Date.now(); let m = (await ask({ id: ++id, ahead: true }, q => q.ready)).at(-1), tape = [...m.tape], L = load('jungle', m.page), s = begin(L), away = 0, far = 0, n = m.n; const windows = [];
  for (let k = 0; k < 11; k++) { m = (await ask({ id: ++id, ahead: true, page: m.page, rest: m.rest }, q => q.ready)).at(-1); if (/[F?-]/.test(m.page)) throw new Error('flag'); windows.push(m.page); tape.push(...m.tape); n += m.n; }
  let w = 0, dead = false; for (const b of tape) for (let q = 0; q < HOLD && !dead; q++) { if (s.x >> 4 >= 80 && w < windows.length) { const N = load('jungle', windows[w++]); s = carry(L, s, N, 64); L = N; away += 64; } dead = step(L, s, b) === 1; far = Math.max(far, away + (s.x >> 4)); }
  console.log('without an end: 12 stretches,', far, 'tiles,', Math.round(tape.length * 4 / 30), 's of running,', n, 'pieces dreamed again,', dead ? 'DIED' : 'no fall', '|', Math.round((Date.now() - t0) / 12), 'ms a stretch'); if (dead) process.exit(1);
})().catch(e => { console.error(e); process.exit(1); });
