// chase: gather the seeds, keep away from the hunters
function init() {
  p = { x: 30, y: 30, vx: 0, vy: 0, w: 3, h: 3, c: 4 };
  things = [{ x: 2, y: 10, vx: 0, vy: 0, w: 3, h: 3, c: 2, k: 1 }, { x: 58, y: 58, vx: 0, vy: 0, w: 3, h: 3, c: 2, k: 1 }];
  score = 0; lives = 3;
}
function move() {
  const sp = 1.2;
  if (btn(0)) p.x -= sp;
  if (btn(1)) p.x += sp;
  if (btn(2)) p.y -= sp;
  if (btn(3)) p.y += sp;
  p.x = clamp(p.x, 0, W - p.w); p.y = clamp(p.y, 8, H - p.h);
}
function step() {
  for (const h of things) if (h.k === 1) {
    h.vx = Math.sign(p.x - h.x) * 0.5; h.vy = Math.sign(p.y - h.y) * 0.5;
    h.x += h.vx; h.y += h.vy;
  }
}
function hit() {
  for (const s of things) {
    if (!near(s, p)) continue;
    if (s.k === 0) { s.gone = true; score++; }
    else { lives--; p.x = 30; p.y = 30; for (const h of things) if (h.k === 1) { h.x = rnd(2) < 1 ? 2 : 58; h.y = rnd(2) < 1 ? 10 : 58; } break; }
  }
  things = things.filter((s) => !s.gone);
  if (lives <= 0) init();
}
function spawn() {
  if (things.filter((s) => s.k === 0).length < 4) things.push({ x: rnd(W - 2), y: 8 + rnd(H - 10), vx: 0, vy: 0, w: 2, h: 2, c: 5, k: 0 });
  if (score > 0 && score % 8 === 0 && things.filter((s) => s.k === 1).length < 2 + score / 8) things.push({ x: 2, y: 58, vx: 0, vy: 0, w: 3, h: 3, c: 2, k: 1 });
}
function draw() {
  cls(0);
  rect(0, 7, W, 1, 7);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
}
