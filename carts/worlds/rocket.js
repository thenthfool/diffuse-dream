// rocket: land it gently, best of all on the pad, before the fuel runs out
let gravity = 0.03;
let thrust = 0.07;
let wind = 0.004;
let tank = 50;
function init() {
  p = { x: 10 + rnd(40), y: 9, vx: rnd(0.6) - 0.3, vy: 0, w: 4, h: 7, c: 1, on: false, fuel: tank };
  things = [];
  score = 0; lives = 3;
}
function move() {
  p.on = btn(2) && p.fuel > 0;
  if (p.on) { p.vy -= thrust; p.fuel--; }
  if (btn(0)) p.vx -= thrust * 0.6;
  if (btn(1)) p.vx += thrust * 0.6;
}
function step() {
  p.vy += gravity;
  p.vx += Math.sin(t / 50) * wind;
  p.x = clamp(p.x + p.vx, 0, W - p.w); p.y = Math.max(8, p.y + p.vy);
}
function hit() {
  if (p.y + p.h < 60) return;
  const pad = things.find((s) => s.k === 0);
  if (p.vy > 0.8) lives--;
  else score += pad && p.x + p.w > pad.x && p.x < pad.x + pad.w ? 10 : 2;
  things = [];
  p.x = 10 + rnd(40); p.y = 9; p.vx = rnd(0.6) - 0.3; p.vy = 0; p.fuel = tank;
  if (lives <= 0) init();
}
function spawn() {
  if (things.length === 0) things.push({ x: 3 + rnd(44), y: 60, vx: 0, vy: 0, w: 13, h: 2, c: 5, k: 0 });
}
function draw() {
  cls(0);
  for (let i = 0; i < 12; i++) pset((i * 23) % 64, 10 + (i * 17) % 40, 7);
  rect(0, 61, W, 3, 3);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x + 1, p.y, 2, p.h, p.c); rect(p.x, p.y + 4, p.w, 2, p.vy < 0.8 ? 5 : 2);
  if (p.on) rect(p.x + 1, p.y + p.h, 2, 1 + t % 3, 4);
  rect(20, 3, p.fuel / 3, 2, 3);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
}
