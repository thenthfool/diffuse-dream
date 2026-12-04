// tower: drop the sliding block onto the stack; only the overlap stays
function init() {
  p = { x: 0, y: 20, vx: 0.8, vy: 0, w: 20, h: 4, c: 4, was: false };
  things = [{ x: 22, y: 58, vx: 0, vy: 0, w: 20, h: 4, c: 3, k: 0 }];
  score = 0; lives = 3;
}
function move() {
  const press = (btn(4) || btn(3)) && !p.was;
  p.was = btn(4) || btn(3);
  if (press) {
    const top = things[things.length - 1];
    const a = Math.max(p.x, top.x), b = Math.min(p.x + p.w, top.x + top.w);
    if (b - a >= 1) { things.push({ x: a, y: top.y - 4, vx: 0, vy: 0, w: b - a, h: 4, c: 3 + things.length % 5, k: 0 }); score++; p.w = b - a; }
    else { lives--; p.w = 20; }
    p.x = 0; p.vx = 0.8 + score / 30;
  }
}
function step() {
  p.x += p.vx;
  if (p.x < 0 || p.x > W - p.w) p.vx = -p.vx;
}
function hit() {
  const top = things[things.length - 1];
  if (top.y < 32) for (const s of things) s.y += 1;
  things = things.filter((s) => s.y < H);
  if (!things.length) things.push({ x: 22, y: 58, vx: 0, vy: 0, w: p.w, h: 4, c: 3, k: 0 });
  if (lives <= 0) init();
}
function spawn() {
  if (p.w < 3) { p.w = 12; lives--; }
}
function draw() {
  cls(0);
  for (let i = 0; i < 6; i++) pset((i * 23 + t / 4) % W, 10 + i * 7, 1);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
}
