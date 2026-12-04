// dig: tunnel through the earth for the gems; rocks fall when you dig out what holds them
function init() {
  p = { x: 30, y: 12, vx: 0, vy: 0, w: 4, h: 4, c: 1 };
  things = [];
  for (let x = 0; x < W; x += 4) for (let y = 20; y < H; y += 4) {
    const r = rnd(1);
    things.push({ x: x, y: y, vx: 0, vy: 0, w: 4, h: 4, c: r < 0.08 ? 7 : r < 0.12 ? 4 : 3, k: r < 0.08 ? 2 : r < 0.12 ? 0 : 1 });
  }
  score = 0; lives = 3;
}
function move() {
  const sp = t % 2 === 0 ? 1 : 0;
  if (btn(0)) p.x -= sp;
  if (btn(1)) p.x += sp;
  if (btn(2)) p.y -= sp;
  if (btn(3)) p.y += sp;
  p.x = clamp(p.x, 0, W - p.w); p.y = clamp(p.y, 12, H - p.h);
}
function step() {
  if (t % 6 !== 0) return;
  for (const r of things) if (r.k === 2) {
    if (r.y < H - 4 && !things.some((o) => o !== r && o.k !== 0 && o.x === r.x && o.y === r.y + 4)) { r.y += 4; r.vy = 1; } else r.vy = 0;
  }
}
function hit() {
  for (const s of things) {
    if (s.k === 1 && near(s, p)) s.gone = true;
    if (s.k === 0 && near(s, p)) { s.gone = true; score += 5; }
    if (s.k === 2 && s.vy > 0 && near(s, p)) { lives--; s.gone = true; p.x = 30; p.y = 12; }
  }
  for (const s of things) if (s.k === 2 && s.vy === 0 && near(s, p)) { p.y = s.y - p.h; }
  things = things.filter((s) => !s.gone);
  if (lives <= 0) init();
}
function spawn() {
  if (!things.some((s) => s.k === 0)) {
    const earth = things.filter((s) => s.k === 1);
    for (let i = 0; i < 4 && earth.length; i++) { const e = earth[Math.floor(rnd(earth.length))]; e.k = 0; e.c = 4; }
    if (!earth.length) init();
  }
}
function draw() {
  cls(0);
  rect(0, 12, W, 8, 6);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  for (const s of things) if (s.k === 0 && t % 20 < 10) pset(s.x + 1, s.y + 1, 1);
  rect(p.x, p.y, p.w, p.h, p.c);
}
