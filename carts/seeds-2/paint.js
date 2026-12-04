// paint: colour the floor tile by tile while the eraser wanders and wipes it
function init() {
  p = { x: 30, y: 34, vx: 0, vy: 0, w: 4, h: 4, c: 1 };
  things = [{ x: 4, y: 12, vx: 0.7, vy: 0.5, w: 4, h: 4, c: 2, k: 1 }];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.x -= 1;
  if (btn(1)) p.x += 1;
  if (btn(2)) p.y -= 1;
  if (btn(3)) p.y += 1;
  p.x = clamp(p.x, 0, W - p.w); p.y = clamp(p.y, 8, H - p.h);
}
function step() {
  for (const e of things) if (e.k === 1) {
    e.x += e.vx; e.y += e.vy;
    if (e.x < 0 || e.x > W - e.w) e.vx = -e.vx;
    if (e.y < 8 || e.y > H - e.h) e.vy = -e.vy;
  }
}
function hit() {
  const cx = Math.floor((p.x + 2) / 4) * 4, cy = Math.floor((p.y + 2) / 4) * 4;
  if (!things.some((s) => s.k === 0 && s.x === cx && s.y === cy)) { things.push({ x: cx, y: cy, vx: 0, vy: 0, w: 4, h: 4, c: 4 + (score % 3), k: 0 }); score++; }
  for (const e of things) if (e.k === 1) {
    for (const s of things) if (s.k === 0 && near(e, s)) s.gone = true;
    if (near(e, p)) { lives--; p.x = 30; p.y = 34; e.x = 4; e.y = 12; }
  }
  things = things.filter((s) => !s.gone);
  if (things.length > 140) { things = things.filter((s) => s.k === 1); score += 50; }
  if (lives <= 0) init();
}
function spawn() {
  if (things.filter((s) => s.k === 1).length < 1 + Math.floor(score / 150)) things.push({ x: rnd(60), y: 8, vx: 0.6, vy: 0.6, w: 4, h: 4, c: 2, k: 1 });
}
function draw() {
  cls(0);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  rect(0, 7, W, 1, 7);
  for (const s of things) if (s.k === 0) rect(s.x, s.y, s.w, s.h, s.c);
  for (const s of things) if (s.k === 1) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
}
