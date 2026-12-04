// flock: you are the dog; herd the sheep into the pen on the right and keep the wolf off them
function init() {
  p = { x: 8, y: 32, vx: 0, vy: 0, w: 3, h: 3, c: 3 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.x -= 1.4;
  if (btn(1)) p.x += 1.4;
  if (btn(2)) p.y -= 1.4;
  if (btn(3)) p.y += 1.4;
  p.x = clamp(p.x, 0, W - p.w); p.y = clamp(p.y, 8, H - p.h);
}
function step() {
  for (const s of things) {
    const dx = s.x - p.x, dy = s.y - p.y, d = Math.max(1, Math.sqrt(dx * dx + dy * dy));
    if (s.k === 0) {
      if (d < 16) { s.vx += dx / d * 0.12; s.vy += dy / d * 0.12; }
      s.vx = s.vx * 0.9 + (rnd(1) - 0.5) * 0.08; s.vy = s.vy * 0.9 + (rnd(1) - 0.5) * 0.08;
    } else {
      const prey = things.find((o) => o.k === 0);
      if (prey) { s.vx = Math.sign(prey.x - s.x) * 0.35; s.vy = Math.sign(prey.y - s.y) * 0.35; }
    }
    s.x = clamp(s.x + s.vx, 0, W - s.w); s.y = clamp(s.y + s.vy, 8, H - s.h);
  }
}
function hit() {
  for (const s of things) {
    if (s.k === 0 && s.x > 54 && s.y > 24 && s.y < 40) { s.gone = true; score++; }
    if (s.k === 1 && near(s, p)) { s.x = 0; s.y = 8 + rnd(50); }
    if (s.k === 1) for (const o of things) if (o.k === 0 && !o.gone && near(s, o)) { o.gone = true; lives--; }
  }
  things = things.filter((s) => !s.gone);
  if (lives <= 0) init();
}
function spawn() {
  if (things.filter((s) => s.k === 0).length < 5) things.push({ x: 10 + rnd(30), y: 12 + rnd(46), vx: 0, vy: 0, w: 3, h: 2, c: 1, k: 0 });
  if (!things.some((s) => s.k === 1) && t % 200 === 0) things.push({ x: 0, y: 8 + rnd(50), vx: 0, vy: 0, w: 3, h: 3, c: 2, k: 1 });
}
function draw() {
  cls(5);
  rect(0, 0, W, 8, 0);
  rect(54, 22, 10, 1, 3); rect(54, 41, 10, 1, 3); rect(63, 22, 1, 20, 3);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
}
