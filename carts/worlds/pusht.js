// pusht: push the T onto its shadow
let speed = 1.1;
let slip = 1;
function init() {
  p = { x: 6, y: 54, vx: 0, vy: 0, w: 3, h: 3, c: 3, best: 0 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  p.vx = 0; p.vy = 0;
  if (btn(0)) p.vx = -speed;
  if (btn(1)) p.vx = speed;
  if (btn(2)) p.vy = -speed;
  if (btn(3)) p.vy = speed;
}
function step() {
  const T = things.filter((s) => s.k === 1);
  p.x = clamp(p.x + p.vx, 0, W - p.w);
  if (T.some((s) => near(s, p))) {
    if (T.some((s) => s.x + p.vx < 4 || s.x + s.w + p.vx > W - 4)) p.x -= p.vx; else for (const s of T) s.x += p.vx * slip;
  }
  p.y = clamp(p.y + p.vy, 8, H - p.h);
  if (T.some((s) => near(s, p))) {
    if (T.some((s) => s.y + p.vy < 12 || s.y + s.h + p.vy > H - 4)) p.y -= p.vy; else for (const s of T) s.y += p.vy * slip;
  }
}
function hit() {
  const bar = things.find((s) => s.k === 1), goal = things.find((s) => s.k === 0);
  if (!bar || !goal) return;
  const d = Math.abs(bar.x - goal.x) + Math.abs(bar.y - goal.y);
  if (d < p.best - 4) { p.best = d; score++; }
  if (d < 3) { score += 10; things = []; }
}
function spawn() {
  if (things.length) return;
  const x = 14 + rnd(24), y = 18 + rnd(24), gx = 6 + rnd(40), gy = 13 + rnd(34);
  things.push({ x: gx, y: gy, vx: 0, vy: 0, w: 12, h: 4, c: 7, k: 0 }, { x: gx + 4, y: gy + 4, vx: 0, vy: 0, w: 4, h: 8, c: 7, k: 2 });
  things.push({ x: x, y: y, vx: 0, vy: 0, w: 12, h: 4, c: 1, k: 1 }, { x: x + 4, y: y + 4, vx: 0, vy: 0, w: 4, h: 8, c: 1, k: 1 });
  p.best = Math.abs(x - gx) + Math.abs(y - gy);
}
function draw() {
  cls(0);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
  num(1, 1, score, 1);
}
