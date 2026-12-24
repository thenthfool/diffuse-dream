// cup: swing the ball on its string and catch it in the cup
let gravity = 0.06;
let speed = 1.4;
let string = 18;
function init() {
  p = { x: 28, y: 26, vx: 0, vy: 0, w: 9, h: 3, c: 6 };
  things = [{ x: 31, y: 44, vx: 0, vy: 0, w: 3, h: 3, c: 4, k: 0 }];
  score = 0; lives = 3;
}
function move() {
  const ox = p.x, oy = p.y;
  if (btn(0)) p.x -= speed;
  if (btn(1)) p.x += speed;
  if (btn(2)) p.y -= speed;
  if (btn(3)) p.y += speed;
  p.x = clamp(p.x, 6, W - p.w - 6); p.y = clamp(p.y, 20, 44);
  p.vx = p.x - ox; p.vy = p.y - oy;
}
function step() {
  for (const b of things) {
    b.vy += gravity;
    b.x += b.vx; b.y += b.vy;
    const dx = b.x - p.x - 3, dy = b.y - p.y, d = Math.sqrt(dx * dx + dy * dy);
    if (d > string) {
      const nx = dx / d, ny = dy / d, v = (b.vx - p.vx) * nx + (b.vy - p.vy) * ny;
      b.x -= (d - string) * nx; b.y -= (d - string) * ny;
      if (v > 0) { b.vx -= v * nx; b.vy -= v * ny; }
    }
    b.vx *= 0.995;
  }
}
function hit() {
  for (const b of things) if (b.vy > p.vy && b.y < p.y && near(b, p)) { score += 5; b.x = p.x + 3; b.y = p.y + string; b.vx = 0; b.vy = 0; }
}
function spawn() {
  if (t % 80 === 0) for (const b of things) b.vx += rnd(0.6) - 0.3;
}
function draw() {
  cls(0);
  for (const b of things) {
    for (let i = 0; i < string; i++) pset(p.x + 4 + (b.x - p.x - 3) * i / string, p.y + (b.y - p.y) * i / string, 7);
    rect(b.x, b.y, b.w, b.h, b.c);
  }
  rect(p.x, p.y - 3, 1, 6, p.c); rect(p.x + p.w - 1, p.y - 3, 1, 6, p.c); rect(p.x, p.y + 2, p.w, 1, p.c);
  num(1, 1, score, 1);
}
