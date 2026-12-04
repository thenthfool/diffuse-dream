// keepy: keep the balls in the air with the paddle
function init() {
  p = { x: 26, y: 58, vx: 0, vy: 0, w: 12, h: 2, c: 1 };
  things = [{ x: 30, y: 20, vx: 1, vy: 1, w: 2, h: 2, c: 4, k: 0 }];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.x -= 2;
  if (btn(1)) p.x += 2;
  p.x = clamp(p.x, 0, W - p.w);
}
function step() {
  for (const b of things) {
    b.x += b.vx; b.y += b.vy;
    if (b.x < 0 || b.x > W - b.w) b.vx = -b.vx;
    if (b.y < 8) b.vy = Math.abs(b.vy);
  }
}
function hit() {
  for (const b of things) {
    if (b.vy > 0 && near(b, p)) { b.vy = -b.vy; b.vx += (b.x - p.x - p.w / 2) / 8; score++; }
  }
  const before = things.length;
  things = things.filter((b) => b.y < H);
  if (things.length < before) lives--;
  if (lives <= 0) init();
}
function spawn() {
  if (things.length === 0 || (score > 0 && score % 10 === 0 && things.length < 1 + score / 10)) {
    things.push({ x: rnd(W - 2), y: 10, vx: rnd(2) - 1, vy: 1, w: 2, h: 2, c: 3 + things.length % 3, k: 0 });
  }
}
function draw() {
  cls(0);
  rect(0, 7, W, 1, 6);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  rect(p.x, p.y, p.w, p.h, p.c);
  for (const b of things) rect(b.x, b.y, b.w, b.h, b.c);
}
