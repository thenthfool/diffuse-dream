// hop: jump the blocks that slide in from the right
function init() {
  p = { x: 10, y: 50, vx: 0, vy: 0, w: 4, h: 6, c: 3 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  const ground = p.y >= 50;
  if ((btn(2) || btn(4)) && ground) p.vy = -3.2;
  p.vy += 0.2;
  p.y = Math.min(50, p.y + p.vy);
  if (p.y >= 50) p.vy = 0;
}
function step() {
  for (const b of things) b.x += b.vx;
  if (t % 6 === 0) score++;
}
function hit() {
  for (const b of things) if (!b.gone && near(b, p)) { b.gone = true; lives--; }
  things = things.filter((b) => !b.gone && b.x > -b.w);
  if (lives <= 0) init();
}
function spawn() {
  const last = things[things.length - 1];
  if (!last || last.x < W - 20 - rnd(30)) {
    const h = 3 + Math.floor(rnd(5));
    things.push({ x: W, y: 56 - h, vx: -1 - score / 300, vy: 0, w: 3, h: h, c: 6, k: 1 });
  }
}
function draw() {
  cls(0);
  rect(0, 56, W, 8, 5);
  for (let x = 0; x < W; x += 6) pset((x - t) % W + (x - t < 0 ? W : 0), 58, 0);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  rect(p.x, p.y, p.w, p.h, p.c);
  for (const b of things) rect(b.x, b.y, b.w, b.h, b.c);
}
