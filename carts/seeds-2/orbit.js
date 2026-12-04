// orbit: circle the sun, steer and thrust, pick up the stars
function init() {
  p = { x: 32, y: 12, vx: 0.9, vy: 0, w: 2, h: 2, c: 1, a: 0, on: 0 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.a -= 0.15;
  if (btn(1)) p.a += 0.15;
  p.on = btn(4) || btn(2);
  if (p.on) { p.vx += Math.cos(p.a) * 0.05; p.vy += Math.sin(p.a) * 0.05; }
  if (btn(3)) { p.vx *= 0.97; p.vy *= 0.97; }
}
function step() {
  const dx = 32 - p.x, dy = 32 - p.y, d = Math.max(4, Math.sqrt(dx * dx + dy * dy));
  p.vx += dx * 16 / (d * d * d); p.vy += dy * 16 / (d * d * d);
  p.x = (p.x + p.vx + W) % W; p.y = (p.y + p.vy + H) % H;
  for (const s of things) s.c = (t + s.k) % 20 < 10 ? 4 : 3;
}
function hit() {
  for (const s of things) if (near(s, p)) { s.gone = true; score++; }
  things = things.filter((s) => !s.gone);
  if (Math.abs(p.x - 32) < 4 && Math.abs(p.y - 32) < 4) { lives--; p.x = 32; p.y = 12; p.vx = 0.9; p.vy = 0; }
  if (lives <= 0) init();
}
function spawn() {
  if (things.length < 3) {
    const a = rnd(6.28), r = 10 + rnd(18);
    things.push({ x: 32 + Math.cos(a) * r, y: 32 + Math.sin(a) * r, vx: 0, vy: 0, w: 2, h: 2, c: 4, k: Math.floor(rnd(20)) });
  }
}
function draw() {
  cls(0);
  rect(29, 29, 6, 6, 3);
  rect(30, 30, 4, 4, 4);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
  pset(p.x + 1 + Math.cos(p.a) * 3, p.y + 1 + Math.sin(p.a) * 3, 6);
  if (p.on) pset(p.x + 1 - Math.cos(p.a) * 3, p.y + 1 - Math.sin(p.a) * 3, 2);
}
