// shoot: seed pods drift down on the wind; shoot them before they land, dodge what they drop
function init() {
  p = { x: 30, y: 58, vx: 0, vy: 0, w: 5, h: 3, c: 5, cool: 0 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.x -= 1.5;
  if (btn(1)) p.x += 1.5;
  p.x = clamp(p.x, 0, W - p.w);
  if (p.cool > 0) p.cool--;
  if (btn(4) && p.cool === 0) { things.push({ x: p.x + 2, y: p.y - 2, vx: 0, vy: -2.5, w: 1, h: 2, c: 1, k: 1 }); p.cool = 10; }
}
function step() {
  for (const s of things) {
    if (s.k === 0) { s.x += Math.sin((t + s.vx * 50) / 20) * 0.6; s.y += s.vy; }
    else { s.x += s.vx; s.y += s.vy; }
  }
}
function hit() {
  for (const b of things) if (b.k === 1) for (const e of things) if (e.k === 0 && !e.gone && near(b, e)) { e.gone = true; b.gone = true; score++; }
  for (const s of things) {
    if (s.k === 2 && near(s, p)) { s.gone = true; lives--; }
    if (s.k === 0 && s.y > H - 4) { s.gone = true; lives--; }
  }
  things = things.filter((s) => !s.gone && s.y > -4 && s.y < H);
  if (lives <= 0) init();
}
function spawn() {
  if (rnd(1) < 0.02 + score / 2000) things.push({ x: 4 + rnd(W - 8), y: 8, vx: rnd(1), vy: 0.15 + rnd(0.15), w: 4, h: 3, c: 7, k: 0 });
  for (const e of things) if (e.k === 0 && rnd(1) < 0.004) things.push({ x: e.x + 1, y: e.y + 3, vx: 0, vy: 1, w: 1, h: 2, c: 2, k: 2 });
}
function draw() {
  cls(0);
  for (let i = 0; i < 8; i++) pset((i * 37) % W, (i * 23 + t / 6) % H, 6);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
  rect(p.x + 2, p.y - 1, 1, 1, p.c);
}
