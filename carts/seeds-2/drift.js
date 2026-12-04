// drift: steer down the winding road, miss the cones, stay off the grass
function init() {
  p = { x: 30, y: 50, vx: 0, vy: 1, w: 3, h: 5, c: 2, s: 0 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.vx -= 0.15;
  if (btn(1)) p.vx += 0.15;
  if (btn(2)) p.vy = Math.min(2.5, p.vy + 0.03);
  if (btn(3)) p.vy = Math.max(0.5, p.vy - 0.05);
  p.vx *= 0.9;
  p.x = clamp(p.x + p.vx, 0, W - p.w);
}
function step() {
  p.s += p.vy;
  for (const c of things) c.y += p.vy;
  if (t % 10 === 0) score += Math.floor(p.vy);
}
function hit() {
  const cx = 32 + Math.sin((p.y - p.s) / 14) * 14, half = 12 - Math.min(5, score / 100);
  if (p.x < cx - half || p.x + p.w > cx + half) { lives--; p.x = cx - 1; p.vx = 0; p.vy = 1; }
  for (const c of things) if (near(c, p)) { c.gone = true; lives--; p.vy = 0.5; }
  things = things.filter((c) => !c.gone && c.y < H);
  if (lives <= 0) init();
}
function spawn() {
  if (rnd(1) < 0.02 * p.vy) things.push({ x: 32 + Math.sin(-p.s / 14) * 14 + rnd(16) - 8, y: 0, vx: 0, vy: 0, w: 2, h: 2, c: 3, k: 1 });
}
function draw() {
  cls(5);
  const half = 12 - Math.min(5, score / 100);
  for (let y = 0; y < H; y++) {
    const cx = 32 + Math.sin((y - p.s) / 14) * 14;
    rect(cx - half, y, half * 2, 1, 0);
    pset(cx - half, y, (y + Math.floor(p.s)) % 4 < 2 ? 2 : 1);
    pset(cx + half - 1, y, (y + Math.floor(p.s)) % 4 < 2 ? 2 : 1);
  }
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const c of things) rect(c.x, c.y, c.w, c.h, c.c);
  rect(p.x, p.y, p.w, p.h, p.c);
}
