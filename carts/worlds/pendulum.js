// pendulum: swing the weight up and hold it there; the motor is too weak to lift it in one go
let gravity = 0.1;
let push = 0.0024;
let rod = 20;
function init() {
  p = { x: 32, y: 54, vx: 0, vy: 0, w: 4, h: 4, c: 4, a: rnd(0.6) - 0.3, va: 0 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.va -= push;
  if (btn(1)) p.va += push;
}
function step() {
  p.va -= gravity * Math.sin(p.a) / rod;
  p.va *= 0.996;
  p.a += p.va;
  p.x = 32 + Math.sin(p.a) * rod - 2;
  p.y = 36 + Math.cos(p.a) * rod - 2;
}
function hit() {
  p.up = Math.cos(p.a) < -0.85;
  if (p.up && t % 6 === 0) score++;
}
function spawn() {
  if (t % 90 === 0) p.va += rnd(0.02) - 0.01;
}
function draw() {
  cls(0);
  rect(20, 36 - rod - 4, 24, 1, 7);
  for (let i = 0; i < rod; i++) pset(32 + Math.sin(p.a) * i, 36 + Math.cos(p.a) * i, 1);
  rect(31, 35, 3, 3, 6);
  rect(p.x, p.y, p.w, p.h, p.up ? 5 : p.c);
  num(1, 1, score, 1);
}
