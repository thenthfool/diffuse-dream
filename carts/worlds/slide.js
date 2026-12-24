// slide: knock the puck so that it glides and stops inside the ring
let speed = 1.3;
let friction = 0.95;
let ring = 16;
function init() {
  p = { x: 8, y: 34, vx: 0, vy: 0, w: 6, h: 6, c: 3 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  p.vx *= 0.7; p.vy *= 0.7;
  if (btn(0)) p.vx -= speed * 0.3;
  if (btn(1)) p.vx += speed * 0.3;
  if (btn(2)) p.vy -= speed * 0.3;
  if (btn(3)) p.vy += speed * 0.3;
  p.x = clamp(p.x + p.vx, 0, W - p.w); p.y = clamp(p.y + p.vy, 8, H - p.h);
}
function step() {
  for (const s of things) if (s.k === 1) {
    if (near(s, p)) { s.vx = p.vx * 1.6; s.vy = p.vy * 1.6; }
    s.vx *= friction; s.vy *= friction;
    s.x += s.vx; s.y += s.vy;
    if (s.x < 1 || s.x > W - s.w - 1) { s.vx = -s.vx; s.x = clamp(s.x, 1, W - s.w - 1); }
    if (s.y < 9 || s.y > H - s.h - 1) { s.vy = -s.vy; s.y = clamp(s.y, 9, H - s.h - 1); }
  }
}
function hit() {
  const puck = things.find((s) => s.k === 1), goal = things.find((s) => s.k === 0);
  if (!puck || !goal || near(puck, p)) return;
  const d = Math.abs(puck.x + 2 - goal.x - goal.w / 2) + Math.abs(puck.y + 2 - goal.y - goal.h / 2);
  if (d < goal.best - 5) { goal.best = d; score++; }
  if (Math.abs(puck.vx) + Math.abs(puck.vy) < 0.25 && puck.x > goal.x && puck.x + puck.w < goal.x + goal.w && puck.y > goal.y && puck.y + puck.h < goal.y + goal.h) { score += 10; goal.gone = true; }
  things = things.filter((s) => !s.gone);
}
function spawn() {
  if (!things.some((s) => s.k === 1)) things.push({ x: 24, y: 34, vx: 0, vy: 0, w: 5, h: 5, c: 1, k: 1 });
  if (!things.some((s) => s.k === 0)) {
    const g = { x: 4 + rnd(44), y: 12 + rnd(38), vx: 0, vy: 0, w: ring, h: ring, c: 5, k: 0, best: 60 }, puck = things.find((s) => s.k === 1);
    if (Math.abs(g.x - puck.x) + Math.abs(g.y - puck.y) > 20) { g.best = Math.abs(puck.x + 2 - g.x - ring / 2) + Math.abs(puck.y + 2 - g.y - ring / 2); things.push(g); }
  }
}
function draw() {
  cls(0);
  for (const s of things) if (s.k === 0) { rect(s.x, s.y, s.w, s.h, s.c); rect(s.x + 1, s.y + 1, s.w - 2, s.h - 2, 0); }
  for (const s of things) if (s.k === 1) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
  num(1, 1, score, 1);
}
