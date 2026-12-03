// sparks: shoot the drifting lights before they land
let cool = 0;
function init() {
  p = { x: 30, y: 57, vx: 0, vy: 0, w: 5, h: 4, c: 5 };
  things = [];
  score = 0; lives = 3; cool = 0;
}
function move() {
  if (btn(0)) p.x -= 1.5;
  if (btn(1)) p.x += 1.5;
  p.x = clamp(p.x, 0, W - p.w);
  if (cool > 0) cool--;
  if (btn(4) && cool === 0) { things.push({ x: p.x + 2, y: p.y - 2, vx: 0, vy: -3, w: 1, h: 3, c: 1, k: 0 }); cool = 8; }
}
function step() {
  for (const s of things) {
    s.x += s.vx; s.y += s.vy;
    if (s.k === 1) { s.vx += Math.sin((t + s.y) / 9) * 0.05; if (s.x < 0 || s.x > W - s.w) s.vx = -s.vx; }
  }
}
function hit() {
  const shots = things.filter((s) => s.k === 0), lights = things.filter((s) => s.k === 1);
  for (const a of shots) for (const b of lights) if (!a.gone && !b.gone && near(a, b)) { a.gone = b.gone = true; score++; }
  for (const b of lights) if (b.y > p.y) { b.gone = true; lives--; }
  things = things.filter((s) => !s.gone && s.y > -4);
  if (lives <= 0) init();
}
function spawn() {
  if (t % 30 === 0) things.push({ x: rnd(W - 4), y: 8, vx: rnd(1) - 0.5, vy: 0.15 + score / 200, w: 4, h: 3, c: 7, k: 1 });
}
function draw() {
  cls(0);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  rect(p.x, p.y, p.w, p.h, p.c);
  rect(p.x + 2, p.y - 1, 1, 1, p.c);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
}
