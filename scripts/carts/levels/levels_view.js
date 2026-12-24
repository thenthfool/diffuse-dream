// How a level looks: eight by eight pixels for a tile, sixteen colours.
const INKS = { 1: '#17121f', 2: '#f7f2e4', 3: '#e9b48c', 4: '#e2503f', 5: '#ee8b36', 6: '#f8d24c', 7: '#a5d95a', 8: '#56a846', 9: '#2f6e3f', a: '#8fdcf2', b: '#3f74c4', c: '#a272c9', d: '#5d437f', e: '#94603a', f: '#5b3a2a', g: '#aab0bd', h: '#d9a854', i: '#a87436', j: '#3a2a55', k: '#ff8fb3' };
const ART = {
  stand: ['..6666..', '.666666.', '..3313..', '..3333..', '.444444.', '.344443.', '..b..b..', '..f..f..'],
  walk1: ['..6666..', '.666666.', '..3313..', '..3333..', '.444443.', '..4444..', '..bbbb..', '.f....f.'],
  walk2: ['..6666..', '.666666.', '..3313..', '..3333..', '.344444.', '..4444..', '...bb...', '...ff...'],
  jump: ['..6666..', '.666666.', '..3313..', '3.3333.3', '.444444.', '..4444..', '.bb..bb.', '.f....f.'],
  jungleTop: ['77777777', '78778778', '88888888', '8e88e8e8', 'eeeeeeee', 'eefeeeee', 'eeeeeefe', 'eeeeeeee'],
  jungleWall: ['eeeeeeee', 'eefeeeee', 'eeeeeeee', 'eeeeeefe', 'eeeeeeee', 'efeeeeee', 'eeeeefee', 'eeeeeeee'],
  caveTop: ['cccccccc', 'cddcddcd', 'dddddddd', 'dddddddd', 'ddjddddd', 'dddddjdd', 'dddddddd', 'djdddddd'],
  caveWall: ['dddddddd', 'dddjdddd', 'dddddddd', 'djdddddd', 'dddddjdd', 'dddddddd', 'ddjddddd', 'dddddddd'],
  dungeonTop: ['hhhhhhhi', 'hhhhhhhi', 'hhhhhhhi', 'iiiiiiii', 'hhhihhhh', 'hhhihhhh', 'hhhihhhh', 'iiiiiiii'],
  jungleSpike: ['........', '........', '..2...2.', '..g...g.', '.ggg.ggg', '.ggg.ggg', '.ggg.ggg', 'gggggggg'],
  caveSpike: ['........', '........', '..a...a.', '..a...a.', '.aba.aba', '.aba.aba', '.bbb.bbb', 'bbbbbbbb'],
  dungeonSpike: ['........', '.2...2..', '.g...g..', 'ggg.ggg.', '........', '...2...2', '...g...g', '..ggg.gg'],
  coin1: ['........', '..6666..', '.662266.', '.626656.', '.626656.', '.665566.', '..6666..', '........'],
  coin2: ['........', '...66...', '..6226..', '..6265..', '..6265..', '..6556..', '...66...', '........'],
  walker1: ['........', '........', '..k..k..', '.kkkkkk.', '.k1kk1k.', 'kkkkkkkk', 'k.kkkk.k', '..k..k..'],
  walker2: ['........', '........', '..k..k..', '.kkkkkk.', '.k1kk1k.', 'kkkkkkkk', '.kkkkkk.', '.k....k.'],
  flyer1: ['........', 'c......c', 'cc.cc.cc', 'cccccccc', '.c6cc6c.', '..cccc..', '........', '........'],
  flyer2: ['........', '........', '...cc...', '.cccccc.', 'cc6cc6cc', 'c.cccc.c', '........', '........'],
  ghost1: ['..aaaa..', '.aaaaaa.', '.a1aa1a.', '.aaaaaa.', '.aaaaaa.', '.aaaaaa.', '.a.aa.a.', '........'],
  ghost2: ['..aaaa..', '.aaaaaa.', '.a1aa1a.', '.aaaaaa.', '.aaaaaa.', '.aaaaaa.', '..a..a..', '........'],
  key: ['........', '.666....', '.6.6....', '.666666.', '....6.6.', '....6.6.', '........', '........'],
  door: ['ffffffff', 'fiiffiif', 'fiiffiif', 'fiiffiif', 'fiif66if', 'fiiffiif', 'fiiffiif', 'ffffffff'],
  boots: ['........', '.aa.aa..', '.aa.aa..', '.aa.aa..', '.aa.aa..', '.aaaaaa.', '.222222.', '........'],
  flag1: ['.2777...', '.277777.', '.2777777', '.27777..', '.2......', '.2......', '.2......', '.2......'],
  flag2: ['.2.77...', '.2777777', '.277777.', '.277....', '.2......', '.2......', '.2......', '.2......'],
  hidden: ['........', '........', '........', '...gg...', '...gg...', '........', '........', '........'],
};
const made = {};
function art(name, flip) {
  const k = name + (flip ? '<' : ''); if (made[k]) return made[k];
  const c = document.createElement('canvas'); c.width = c.height = 8; const x = c.getContext('2d');
  ART[name].forEach((row, r) => { for (let i = 0; i < 8; i++) { const p = INKS[row[flip ? 7 - i : i]]; if (p) { x.fillStyle = p; x.fillRect(i, r, 1, 1); } } });
  return made[k] = c;
}
const BACK = { jungle: '#1f5a78', cave: '#120d20', dungeon: '#2a2230' };

// What is behind a level: old trees, or the glimmer of a cave. It is only painted there, the model knows nothing of it. It repeats every 64 columns, so that
// the jungle without an end can move on by 64 without a jump.
const TREES = [[2, 13], [9, 7], [15, 16], [23, 9], [29, 6], [34, 15], [42, 8], [47, 12], [54, 6], [58, 14]], LEAVES = [9, 13, 16, 14, 10, 7, 11, 17, 19, 15, 11, 8, 6, 10, 14, 12], GLIMMER = [[3, 2], [11, 5], [18, 1], [22, 6], [29, 3], [37, 5], [41, 1], [48, 4], [55, 2], [61, 6]];
function behind(ctx, game, W, H) {
  const box = (c, x, y, w, h) => { ctx.fillStyle = c; ctx.fillRect(x, y, w, h); };
  if (game === 'jungle') {
    [['#1b4f6c', 0], ['#1f5a78', 40], ['#256684', 72], ['#2c728f', 100]].forEach(([c, y]) => box(c, 0, y, W * 8, H * 8 - y));
    for (let a = 0; a < W; a += 64) TREES.forEach(([c, w], i) => { const x = (a + c) * 8, dark = i % 2 ? '#1c526b' : '#184860'; box(dark, x, 0, w, H * 8); box(dark, x - 2, H * 8 - 34, w + 4, 34); if (i % 3 === 0) box(dark, x + w, 44 + i * 3, 9, 4); if (i % 2 === 0) box('#1f5670', x + 2, 20, 2, H * 8 - 20); });
    for (let x = 0; x < W * 8; x += 8) { const d = LEAVES[x / 8 % 16], v = (x / 8 * 5) % 32; box('#1d5b4d', x, 0, 8, d); box('#26705a', x + (v & 3), 0, 5, d - 5); if (v === 3 || v === 14 || v === 25) box('#1d5b4d', x + 3, d, 1, 12 + v); }
  } else if (game === 'cave') for (let a = 0; a < W; a += 64) for (let r = 0; r < H; r += 8) for (const [c, q] of GLIMMER) { const x = (a + (c + r * 3) % 64) * 8, y = (r + q) * 8; box('#1d1633', x + 1, y + 3, 5, 2); box('#1d1633', x + 3, y + 1, 2, 5); box('#2a2148', x + 3, y + 3, 1, 1); }
}
// The walls and spikes of a whole level, one tile = 8 x 8 pixels. letters: a string of rows, '?' for what is still hidden.
function backdrop(ctx, game, page) {
  const H = page.length, W = page[0].length, at = (r, c) => (page[r] || '')[c]; ctx.fillStyle = BACK[game]; ctx.fillRect(0, 0, W * 8, H * 8); behind(ctx, game, W, H);
  for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
    const ch = at(r, c), x = c * 8, y = r * 8;
    if (game === 'dungeon' && ch !== '#' && ch !== '?') { ctx.fillStyle = '#332a3a'; ctx.fillRect(x, y, 7, 7); }
    if (game === 'jungle' && ch !== '#' && ch !== '?' && r > H - 4) { ctx.fillStyle = ['#17405a', '#112f45', '#0b1f30'][r - H + 3]; ctx.fillRect(x, y, 8, 8); }       // the bottom of a pit
    if (ch === '#') ctx.drawImage(art(game === 'dungeon' ? 'dungeonTop' : game + (r && at(r - 1, c) !== '#' ? 'Top' : 'Wall')), x, y);
    else if (ch === '^') ctx.drawImage(art(game + 'Spike'), x, y);
    else if (ch === '-') { ctx.fillStyle = 'rgba(247,242,228,.3)'; ctx.fillRect(x + 3, y + 3, 2, 2); }
    else if (ch === '?') { ctx.fillStyle = (r + c) % 2 ? '#0d1626' : '#111c30'; ctx.fillRect(x, y, 8, 8); ctx.drawImage(art('hidden'), x, y); }
  }
}
const THING = { o: 'coin1', k: 'key', D: 'door', b: 'boots', F: 'flag1', '@': 'stand' }, FOE = { jungle: ['walker', 'flyer'], cave: ['walker', 'flyer'], dungeon: ['ghost', 'ghost'] };
function things(ctx, game, page, skip = {}, right = 0) {                    // everything else, standing still
  page.forEach((row, r) => { for (let c = 0; c < row.length; c++) { const ch = row[c]; if (skip[ch]) continue; const n = ch === 'e' ? FOE[game][(page[r + 1] || '')[c] === '#' ? 0 : 1] + '1' : THING[ch]; if (n) ctx.drawImage(art(n), (c + right) * 8, r * 8); } });
}
// One moment of a game. s: the state from levels.js, taken: which coins are gone, t: frames, look: 1 right, -1 left
function scene(ctx, L, page, back, s, taken, look, cam, t) {
  const G = L.game, beat = t >> 3 & 1; ctx.drawImage(back, -cam.x, -cam.y);
  const c0 = Math.max(0, cam.x >> 3), c1 = Math.min(L.W - 1, cam.x + 127 >> 3), r0 = Math.max(0, cam.y >> 3), r1 = Math.min(L.H - 1, cam.y + 127 >> 3);
  for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) {
    const i = r * L.W + c, ch = page[r][c], k = L.tile[i], x = c * 8 - cam.x, y = r * 8 - cam.y;
    if (k === COIN) { if (!taken.has(i)) ctx.drawImage(art(beat ? 'coin1' : 'coin2'), x, y); }
    else if (k === KEY) { if (!(s.got >> L.id[i] & 1)) ctx.drawImage(art('key'), x, y - beat); }
    else if (k === DOOR) { if (!(s.open >> L.id[i] & 1)) ctx.drawImage(art('door'), x, y); }
    else if (k === BOOTS) { if (!s.boots) ctx.drawImage(art('boots'), x, y - beat); }
    else if (k === FLAG) ctx.drawImage(art(beat ? 'flag1' : 'flag2'), x, y);
  }
  L.foes.forEach((f, i) => { if (s.dead >> i & 1) return; const g = f.go[s.t % PERIOD], x = (f.x + f.dc * g) / 2 - cam.x, y = (f.y + f.dr * g) / 2 - cam.y; if (x < -8 || x > 128 || y < -8 || y > 128) return;
    ctx.drawImage(art(FOE[G][f.floor ? 0 : 1] + (beat ? 1 : 2), s.t % PERIOD > 63), Math.round(x), Math.round(y)); });
  const moving = L.side ? Math.abs(s.vx) > 1 : s.moving, pose = L.side && !s.on ? 'jump' : moving ? (t >> 2 & 1 ? 'walk1' : 'walk2') : 'stand', x = Math.round(s.x / 2) - 1 - cam.x, y = Math.round(s.y / 2) - (L.side ? 0 : 1) - cam.y;
  ctx.drawImage(art(pose, look < 0), x, y);
  if (s.boots) { ctx.fillStyle = INKS.a; ctx.fillRect(x + 2, y + 7, 2, 1); ctx.fillRect(x + 5, y + 7, 2, 1); }
}
function camera(L, s, look) {                                               // the dungeon shows one room at a time, the others follow the hero
  const x = s.x / 2, y = s.y / 2; if (!L.side) return { x: Math.min(384, Math.floor((x + 3) / 128) * 128), y: Math.min(128, Math.floor((y + 3) / 128) * 128) };
  const put = (v, max) => Math.round(Math.max(0, Math.min(max, v))); return { x: put(x - 61 + 18 * look, L.W * 8 - 128), y: put(y - 72, L.H * 8 - 128) };
}
