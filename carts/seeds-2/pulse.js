// pulse: a ring grows from the centre; press fire as it crosses the target circle
function init() {
  p = { x: 32, y: 34, vx: 0, vy: 0.4, w: 0, h: 0, c: 6, r: 0, tr: 16, was: false };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(2)) p.vy = Math.min(1.2, p.vy + 0.01);
  if (btn(3)) p.vy = Math.max(0.2, p.vy - 0.01);
  const press = btn(4) && !p.was;
  p.was = btn(4);
  if (press) {
    if (Math.abs(p.r - p.tr) < 2) { score += 1 + Math.floor(p.vy * 3); p.c = 5; for (let i = 0; i < 8; i++) things.push({ x: p.x, y: p.y, vx: Math.cos(i) * 1.5, vy: Math.sin(i) * 1.5, w: 1, h: 1, c: 4, k: 20 }); }
    else { lives--; p.c = 2; }
    p.r = 0; p.tr = 6 + rnd(22);
  }
}
function step() {
  p.r += p.vy;
  for (const s of things) { s.x += s.vx; s.y += s.vy; s.k--; }
}
function hit() {
  if (p.r > 30) { lives--; p.c = 2; p.r = 0; p.tr = 6 + rnd(22); }
  things = things.filter((s) => s.k > 0);
  if (lives <= 0) init();
}
function spawn() {
  if (t % 30 === 0 && p.c !== 6) p.c = 6;
}
function draw() {
  cls(0);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  rect(1, 60, Math.floor(p.vy * 40), 2, 7);
  for (let a = 0; a < 6.28; a += 0.08) pset(p.x + Math.cos(a) * p.tr, p.y + Math.sin(a) * p.tr, 7);
  for (let a = 0; a < 6.28; a += 0.06) pset(p.x + Math.cos(a) * p.r, p.y + Math.sin(a) * p.r, p.c);
  for (const s of things) pset(s.x, s.y, s.c);
}
