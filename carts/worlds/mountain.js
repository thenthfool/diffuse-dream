// mountain: the engine is too weak for the hill; rock back and forth to reach the flag
let gravity = 0.03;
let push = 0.02;
let hill = 14;
const ground = (x) => 38 + hill * Math.cos((x - 26) / 10);
function init() {
  p = { x: 26, y: 40, vx: 0, vy: 0, w: 4, h: 3, c: 6 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.vx -= push;
  if (btn(1)) p.vx += push;
}
function step() {
  p.vx -= gravity * Math.sin((p.x - 26) / 10);
  p.vx *= 0.995;
  p.x += p.vx;
  if (p.x < 0 || p.x > W - p.w) { p.x = clamp(p.x, 0, W - p.w); p.vx = 0; }
  p.y = ground(p.x + 2) - p.h;
}
function hit() {
  for (const f of things) if (f.k === 0 && near(f, p)) { f.gone = true; score += 10; p.x = 20 + rnd(12); p.vx = 0; }
  things = things.filter((f) => !f.gone);
}
function spawn() {
  if (things.length === 0) things.push({ x: 57, y: ground(57) - 9, vx: 0, vy: 0, w: 2, h: 9, c: 2, k: 0 });
}
function draw() {
  cls(0);
  for (let x = 0; x < W; x++) rect(x, ground(x), 1, H, 5);
  for (const f of things) { rect(f.x, f.y, 1, f.h, 1); rect(f.x + 1, f.y, 4, 3, f.c); }
  rect(p.x, p.y, p.w, p.h, p.c);
  num(1, 1, score, 1);
}
