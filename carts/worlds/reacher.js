// reacher: turn the two joints of the arm to touch the light before it goes out
let turn = 0.05;
let upper = 14;
let lower = 12;
function init() {
  p = { x: 32, y: 36, vx: 0, vy: 0, w: 3, h: 3, c: 4, a: -1, b: 1, ex: 32, ey: 36 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.a -= turn;
  if (btn(1)) p.a += turn;
  if (btn(2)) p.b -= turn * 1.5;
  if (btn(3)) p.b += turn * 1.5;
}
function step() {
  p.ex = 32 + Math.cos(p.a) * upper; p.ey = 36 + Math.sin(p.a) * upper;
  p.x = p.ex + Math.cos(p.a + p.b) * lower - 1; p.y = p.ey + Math.sin(p.a + p.b) * lower - 1;
  for (const s of things) s.left--;
}
function hit() {
  for (const s of things) {
    if (near(s, p)) { s.gone = true; score += 5; }
    else if (s.left <= 0) { s.gone = true; lives--; }
  }
  things = things.filter((s) => !s.gone);
  if (lives <= 0) init();
}
function spawn() {
  if (things.length) return;
  const q = rnd(6.28), r = 6 + rnd(18);
  things.push({ x: 30 + Math.cos(q) * r, y: 34 + Math.sin(q) * r, vx: 0, vy: 0, w: 4, h: 4, c: 5, k: 0, left: 180 });
}
function draw() {
  cls(0);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.left < 60 && t % 8 < 4 ? 0 : s.c);
  for (let i = 0; i < upper; i++) rect(32 + (p.ex - 32) * i / upper, 36 + (p.ey - 36) * i / upper, 2, 2, 6);
  for (let i = 0; i < lower; i++) pset(p.ex + (p.x + 1 - p.ex) * i / lower, p.ey + (p.y + 1 - p.ey) * i / lower, 1);
  rect(p.x, p.y, p.w, p.h, p.c);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
}
