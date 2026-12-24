// cartpole: push the cart left and right to keep the pole standing
let gravity = 0.04;
let push = 0.06;
let pole = 24;
function init() {
  p = { x: 28, y: 50, vx: 0, vy: 0, w: 8, h: 4, c: 6, a: rnd(0.2) - 0.1, va: 0, f: 0 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  p.f = 0;
  if (btn(0)) p.f = -push;
  if (btn(1)) p.f = push;
}
function step() {
  p.vx = (p.vx + p.f) * 0.98;
  p.x += p.vx;
  if (p.x < 0 || p.x > W - p.w) { p.x = clamp(p.x, 0, W - p.w); p.vx = 0; }
  p.va += (gravity * Math.sin(p.a) - p.f * Math.cos(p.a)) / pole;
  p.a += p.va;
}
function hit() {
  if (t % 15 === 0) score++;
  if (Math.abs(p.a) > 0.9) { lives--; p.a = rnd(0.2) - 0.1; p.va = 0; p.x = 28; p.vx = 0; }
  if (lives <= 0) init();
}
function spawn() {
  if (t % 60 === 0) p.va += rnd(0.02) - 0.01;
}
function draw() {
  cls(0);
  rect(0, 54, W, 1, 5);
  for (let i = 0; i < pole; i++) rect(p.x + p.w / 2 + Math.sin(p.a) * i, p.y - Math.cos(p.a) * i, 2, 2, 4);
  rect(p.x, p.y, p.w, p.h, p.c);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
}
