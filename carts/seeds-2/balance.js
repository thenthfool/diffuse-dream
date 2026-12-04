// balance: tilt the beam to keep the ball on it while the wind gusts
function init() {
  p = { x: 32, y: 40, vx: 0, vy: 0, w: 2, h: 2, c: 4, a: 0, u: 0, wind: 0 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.a -= 0.01;
  if (btn(1)) p.a += 0.01;
  if (btn(4)) p.a *= 0.9;
  p.a = clamp(p.a, -0.5, 0.5);
}
function step() {
  if (t % 90 === 0) p.wind = (rnd(1) - 0.5) * 0.02;
  p.vx += Math.sin(p.a) * 0.08 + p.wind;
  p.vx *= 0.99;
  p.u += p.vx;
  p.x = 32 + Math.cos(p.a) * p.u; p.y = 40 + Math.sin(p.a) * p.u - 2;
  for (const s of things) { s.x += s.vx; s.k--; }
}
function hit() {
  if (Math.abs(p.u) > 24) { lives--; p.u = 0; p.vx = 0; p.a = 0; }
  else if (t % 30 === 0) score++;
  things = things.filter((s) => s.k > 0 && s.x > -2 && s.x < W + 2);
  if (lives <= 0) init();
}
function spawn() {
  if (Math.abs(p.wind) > 0.004 && rnd(1) < 0.3) things.push({ x: p.wind > 0 ? 0 : W - 1, y: 10 + rnd(50), vx: p.wind * 150, vy: 0, w: 2, h: 1, c: 1, k: 40 });
}
function draw() {
  cls(0);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  for (let u = -24; u <= 24; u += 0.5) pset(32 + Math.cos(p.a) * u, 40 + Math.sin(p.a) * u, 6);
  rect(31, 41, 2, 20, 3);
  rect(p.x - 1, p.y - 1, p.w, p.h, p.c);
}
