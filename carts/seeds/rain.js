// rain: catch the yellow, dodge the red
function init() {
  p = { x: 28, y: 56, vx: 0, vy: 0, w: 8, h: 4, c: 6 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.vx -= 0.6;
  if (btn(1)) p.vx += 0.6;
  p.vx *= 0.8;
  p.x = clamp(p.x + p.vx, 0, W - p.w);
}
function step() {
  for (const d of things) { d.vy += 0.03; d.y += d.vy; d.x += d.vx; }
}
function hit() {
  for (const d of things) {
    if (near(d, p)) { d.gone = true; if (d.k === 0) score++; else lives--; }
    if (d.y > H) d.gone = true;
  }
  things = things.filter((d) => !d.gone);
  if (lives <= 0) init();
}
function spawn() {
  if (t % 20 === 0) {
    const bad = rnd() < 0.3;
    things.push({ x: rnd(W - 3), y: 0, vx: 0, vy: 0.4, w: 3, h: 3, c: bad ? 2 : 4, k: bad ? 1 : 0 });
  }
}
function draw() {
  cls(0);
  for (let x = 0; x < W; x += 8) pset(x + (t >> 2) % 8, 60, 5);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  rect(p.x, p.y, p.w, p.h, p.c);
  for (const d of things) rect(d.x, d.y, d.w, d.h, d.c);
}
