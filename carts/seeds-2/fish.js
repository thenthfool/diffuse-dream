// fish: drop the line, hook a fish, reel it up; the jellyfish cut the line
function init() {
  p = { x: 30, y: 6, vx: 0, vy: 0, w: 8, h: 3, c: 3, hy: 10, down: 0, got: null };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (p.hy <= 10) { if (btn(0)) p.x -= 1; if (btn(1)) p.x += 1; }
  p.x = clamp(p.x, 0, W - p.w);
  if (btn(4) && p.hy <= 10) p.down = 1;
  if (btn(2)) p.down = -1;
}
function step() {
  p.hy += p.down > 0 ? 0.8 : p.down < 0 ? -1.2 : 0;
  if (p.hy >= 60) p.down = -1;
  if (p.hy <= 10) { p.hy = 10; if (p.down < 0) p.down = 0; }
  for (const f of things) {
    if (f === p.got) { f.x = p.x + 3; f.y = p.hy; continue; }
    f.x += f.vx;
    if (f.k === 2) f.y += Math.sin(t / 15 + f.x) * 0.3;
  }
}
function hit() {
  const hook = { x: p.x + 4, y: p.hy, w: 1, h: 1 };
  for (const f of things) {
    if (f.k === 0 && !p.got && near(f, hook)) { p.got = f; p.down = -1; }
    if (f.k === 2 && near(f, hook)) { lives--; if (p.got) p.got.gone = true; p.got = null; p.hy = 10; p.down = 0; }
  }
  if (p.got && p.hy <= 10) { score += 1 + Math.floor(p.got.k0 / 10); p.got.gone = true; p.got = null; }
  things = things.filter((f) => !f.gone && f.x > -8 && f.x < W + 8);
  if (lives <= 0) init();
}
function spawn() {
  if (rnd(1) < 0.03) {
    const y = 16 + rnd(44), left = rnd(1) < 0.5, jelly = rnd(1) < 0.25;
    things.push({ x: left ? -6 : W, y: y, vx: (left ? 1 : -1) * (0.3 + rnd(0.6)), vy: 0, w: jelly ? 3 : 5, h: jelly ? 4 : 2, c: jelly ? 7 : 3 + Math.floor(y / 20), k: jelly ? 2 : 0, k0: y });
  }
}
function draw() {
  cls(6);
  rect(0, 0, W, 9, 0);
  for (let x = 0; x < W; x += 4) pset(x + (t / 8) % 4, 9, 1);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  rect(p.x, p.y, p.w, p.h, p.c);
  rect(p.x + 4, p.y + 3, 1, p.hy - p.y - 3, 1);
  pset(p.x + 4, p.hy, 4);
  for (const f of things) rect(f.x, f.y, f.w, f.h, f.c);
}
