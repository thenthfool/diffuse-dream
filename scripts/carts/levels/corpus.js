// node corpus.js jungle 0 500 > data/jungle-0.jsonl : plain levels first to first + n, each one finished by the good player
const { level } = require('../../../carts/makers.js'); const [game, first, n] = [process.argv[2], +process.argv[3], +process.argv[4]];
for (let i = first; i < first + n; i++) { const a = level(game, 7919 * i + 1); console.log(JSON.stringify({ id: `${game}-${i}`, text: a.text, jumps: a.jumps, frames: a.frames, tries: a.tries })); }
