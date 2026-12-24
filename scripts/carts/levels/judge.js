// node judge.js < levels.jsonl > verdicts.jsonl : can the good player finish it, how, and if not, which box should be dreamed again
'use strict';
const V = require('../../../carts/levels.js'), { dice } = require('../../../carts/makers.js');
const bare = d => V.load(d.game, d.text.replace(/b/g, '.')), tooHigh = V.tooHigh;
if (process.argv[2] === 'check') {                                          // does the quick proof ever contradict the full search?
  let quick = 0, n = 0, wrong = 0, t1 = 0, t2 = 0; for (const f of process.argv.slice(3)) for (const l of require('fs').readFileSync(f, 'utf8').trim().split('\n').slice(0, 70)) { const d = { game: 'cave', text: JSON.parse(l).text }, L = bare(d); if (!L.start || !L.flags) continue; let t = performance.now(); const q = tooHigh(L); t1 += performance.now() - t; t = performance.now(); const w = V.solve(L).won; t2 += performance.now() - t; n++; if (q) quick++; if (q && w) wrong++; }
  console.log({ n, quick, wrong, 'ms quick': +(t1 / n).toFixed(1), 'ms full': +(t2 / n).toFixed(1) }); process.exit(0);
}
const rows = require('fs').readFileSync(0, 'utf8').trim().split('\n').filter(Boolean).map(JSON.parse), out = [];
for (const d of rows) {
  const L = V.load(d.game, d.text), a = V.solve(L), o = { id: d.id, won: a.won, why: a.why, seen: a.seen, starts: d.text.split('@').length - 1, flags: L.flags, coins: L.coins, foes: L.foes.length, keys: L.keys, doors: L.doors };
  if (a.won) {
    const p = V.replay(L, a.tape); if (p.end !== 2 || p.frames !== a.frames) o.won = false, o.why = 'the proof failed';
    const w = V.weigh(L, d.text, a); Object.assign(o, { frames: a.frames, jumps: a.jumps, boots: a.end.boots, opened: V.count(a.end.open), killed: V.count(a.end.dead), steps: w.steps });
    if (d.game === 'cave') o.needs = w.proper;
    if (w.easy) o.box = V.leakBox(L, w.easy, d.n || 0, dice((d.seed || 0) * 7919 + (d.n || 0) * 31 + 11));       // too easy: where to dream again
    if (d.tape) o.tape = a.tape.join(',');
  } else o.box = V.mendBox(L, a, d.n || 0, dice((d.seed || 0) * 7919 + (d.n || 0) * 31 + 7));
  out.push(JSON.stringify(o));
}
process.stdout.write(out.join('\n') + '\n');
