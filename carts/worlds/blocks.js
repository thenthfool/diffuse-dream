// blocks: a room seen through your own eyes; walk into the green block, not the red ones
let speed = 0.09;
let turn = 0.06;
let room = 9;
function init() {
  p = { x: 1.5, y: 1.5, vx: 0, vy: 0, w: 0.4, h: 0.4, c: 1, a: 0.7 };
  things = [];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.a -= turn;
  if (btn(1)) p.a += turn;
  const go = btn(2) ? speed : btn(3) ? -speed : 0;
  p.x = clamp(p.x + Math.cos(p.a) * go, 0.3, room - 0.7); p.y = clamp(p.y + Math.sin(p.a) * go, 0.3, room - 0.7);
}
function step() {
  for (const s of things) {
    s.x += s.vx; s.y += s.vy;
    if (s.x < 0.3 || s.x > room - s.w - 0.3) s.vx = -s.vx;
    if (s.y < 0.3 || s.y > room - s.h - 0.3) s.vy = -s.vy;
  }
}
function hit() {
  for (const s of things) if (near(s, p)) { s.gone = true; if (s.k === 0) score += 5; else lives--; }
  things = things.filter((s) => !s.gone);
  if (lives <= 0) init();
}
function spawn() {
  const add = (k, c) => { const x = 1 + rnd(room - 2), y = 1 + rnd(room - 2); if (Math.abs(x - p.x) + Math.abs(y - p.y) > 3) things.push({ x: x, y: y, vx: rnd(0.06) - 0.03, vy: rnd(0.06) - 0.03, w: 0.9, h: 0.9, c: c, k: k }); };
  if (!things.some((s) => s.k === 0)) add(0, 5);
  if (things.filter((s) => s.k === 1).length < 2) add(1, 2);
}
function draw() {
  rect(0, 0, W, 32, 0); rect(0, 32, W, 32, 7);
  for (let i = 0; i < 32; i++) {
    const q = p.a + (i - 16) / 28, dx = Math.cos(q) * 0.12, dy = Math.sin(q) * 0.12;
    let x = p.x + 0.2, y = p.y + 0.2, d = 0, c = 6;
    while (x > 0 && y > 0 && x < room && y < room) {
      const s = things.find((s) => x > s.x && x < s.x + s.w && y > s.y && y < s.y + s.h);
      if (s) { c = s.c; break; }
      x += dx; y += dy; d += 0.12;
    }
    const tall = Math.min(48, 40 / (d * Math.cos(q - p.a) + 0.2));
    rect(i * 2, 32 - tall / 2, 2, tall, c);
  }
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
}
