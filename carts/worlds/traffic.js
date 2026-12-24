// traffic: a car with jets; hop over the traffic jam and land on the road beyond
let gravity = 0.09;
let jets = 0.17;
let speed = 1.1;
function init() {
  p = { x: 12, y: 50, vx: 0, vy: 0, w: 7, h: 3, c: 2, fuel: 40, on: false };
  things = [];
  score = 0; lives = 3;
}
function move() {
  p.on = (btn(2) || btn(4)) && p.fuel > 0;
  if (p.on) { p.vy -= jets; p.fuel--; }
  p.vx = speed;
  if (btn(1)) p.vx = speed * 1.6;
  if (btn(0)) p.vx = speed * 0.5;
}
function step() {
  p.vy += gravity;
  p.y = clamp(p.y + p.vy, 9, 50);
  if (p.y >= 50) { p.vy = 0; p.fuel = Math.min(40, p.fuel + 2); }
  for (const s of things) s.x -= p.vx;
}
function hit() {
  for (const s of things) {
    if (near(s, p)) { s.gone = true; lives--; p.vy = 0; }
    else if (!s.done && s.x + s.w < p.x) { s.done = true; score += 2; }
  }
  things = things.filter((s) => !s.gone && s.x > -20);
  if (lives <= 0) init();
}
function spawn() {
  const last = things[things.length - 1];
  if (last && last.x > W - 24 - rnd(40)) return;
  const n = 1 + Math.floor(rnd(3));
  for (let i = 0; i < n; i++) things.push({ x: W + i * 9, y: 50 - (i === 1 ? 4 : 0), vx: 0, vy: 0, w: 8, h: i === 1 ? 7 : 3, c: 6 + i % 2, k: 1 });
}
function draw() {
  cls(0);
  rect(0, 54, W, 1, 1);
  for (const s of things) { rect(s.x, s.y, s.w, s.h, s.c); rect(s.x + 1, s.y + s.h, 1, 1, 4); }
  rect(p.x, p.y, p.w, p.h, p.c); rect(p.x + 2, p.y - 2, 3, 2, 1);
  if (p.on) rect(p.x + 1, p.y + p.h, 5, 1 + t % 3, 3);
  rect(1, 60, p.fuel / 2, 2, 3);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
}
