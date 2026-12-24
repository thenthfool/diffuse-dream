// rooms: find the door and touch the green mark in the other room
let speed = 1.2;
let door = 12;
function init() {
  p = { x: 10, y: 30, vx: 0, vy: 0, w: 3, h: 3, c: 4 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  const ox = p.x, oy = p.y;
  if (btn(0)) p.x -= speed;
  if (btn(1)) p.x += speed;
  if (things.some((w) => w.k === 1 && near(w, p))) p.x = ox;
  if (btn(2)) p.y -= speed;
  if (btn(3)) p.y += speed;
  if (things.some((w) => w.k === 1 && near(w, p))) p.y = oy;
  p.x = clamp(p.x, 0, W - p.w); p.y = clamp(p.y, 8, H - p.h);
}
function step() {
  for (const g of things) if (g.k === 0) g.y += Math.sin(t / 15) * 0.2;
}
function hit() {
  if (things.some((g) => g.k === 0 && near(g, p))) { score += 5; things = []; }
}
function spawn() {
  if (things.length) return;
  const y = 10 + rnd(50 - door);
  things.push({ x: 31, y: 8, vx: 0, vy: 0, w: 3, h: y - 8, c: 6, k: 1 });
  things.push({ x: 31, y: y + door, vx: 0, vy: 0, w: 3, h: H - y - door, c: 6, k: 1 });
  things.push({ x: p.x < 32 ? 42 + rnd(16) : 4 + rnd(16), y: 12 + rnd(44), vx: 0, vy: 0, w: 4, h: 4, c: 5, k: 0 });
}
function draw() {
  cls(0);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
  num(1, 1, score, 1);
}
