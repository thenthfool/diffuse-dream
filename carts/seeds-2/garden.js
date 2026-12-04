// garden: water the sprouts before they wilt; a sprout that grows tall blooms and is picked
function init() {
  p = { x: 30, y: 12, vx: 0, vy: 0, w: 5, h: 3, c: 6 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.x -= 1.5;
  if (btn(1)) p.x += 1.5;
  p.x = clamp(p.x, 0, W - p.w);
  if (btn(4) && t % 3 === 0) things.push({ x: p.x + 2, y: p.y + 3, vx: 0, vy: 1, w: 1, h: 2, c: 6, k: 1 });
}
function step() {
  for (const s of things) {
    if (s.k === 1) s.y += s.vy;
    if (s.k === 0) { s.water--; if (s.water > 0 && t % 30 === 0) { s.h++; s.y--; } s.c = s.water > 80 ? 5 : 3; }
  }
}
function hit() {
  for (const d of things) if (d.k === 1) for (const s of things) if (s.k === 0 && near(d, s)) { s.water = 260; d.gone = true; }
  for (const s of things) {
    if (s.k === 0 && s.water <= 0) { s.gone = true; lives--; }
    if (s.k === 0 && s.h >= 12) { s.gone = true; score += 5; }
  }
  things = things.filter((s) => !s.gone && s.y < 58);
  if (lives <= 0) init();
}
function spawn() {
  const n = things.filter((s) => s.k === 0).length;
  if (n === 0 || (n < 5 && t % 160 === 0)) {
    const x = 4 + Math.floor(rnd(7)) * 8;
    if (!things.some((s) => s.k === 0 && s.x === x)) things.push({ x: x, y: 55, vx: 0, vy: 0, w: 2, h: 3, c: 5, k: 0, water: 260 });
  }
}
function draw() {
  cls(6);
  rect(0, 0, W, 9, 6);
  rect((t / 3) % (W + 16) - 16, 10, 14, 3, 1);
  rect(0, 58, W, 6, 3);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  for (const s of things) if (s.k === 0 && s.h >= 9) rect(s.x - 1, s.y - 1, 4, 2, 7);
  rect(p.x, p.y, p.w, p.h, 1);
  rect(p.x + 4, p.y + 2, 2, 1, 1);
}
