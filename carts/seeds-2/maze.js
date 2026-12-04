// maze: walk the corridors between the walls, eat the dots, stay away from the hunters
function init() {
  p = { x: 1, y: 10, vx: 0, vy: 0, w: 3, h: 3, c: 4 };
  things = [];
  for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) things.push({ x: 6 + i * 16, y: 15 + j * 16, vx: 0, vy: 0, w: 9, h: 9, c: 6, k: 1 });
  score = 0; lives = 3;
}
function move() {
  const ox = p.x, oy = p.y;
  if (btn(0)) p.x -= 1;
  if (btn(1)) p.x += 1;
  if (btn(2)) p.y -= 1;
  if (btn(3)) p.y += 1;
  p.x = clamp(p.x, 0, W - p.w); p.y = clamp(p.y, 9, H - p.h);
  if (things.some((w) => w.k === 1 && near(w, p))) { p.x = ox; p.y = oy; }
}
function step() {
  for (const e of things) if (e.k === 2) {
    const ox = e.x;
    e.x += Math.sign(p.x - e.x) * e.vx;
    if (things.some((w) => w.k === 1 && near(w, e))) e.x = ox;
    const oy = e.y;
    e.y += Math.sign(p.y - e.y) * e.vx;
    if (things.some((w) => w.k === 1 && near(w, e))) e.y = oy;
    if (e.x === ox && e.y === oy) { e.x = clamp(e.x + (rnd(1) < 0.5 ? -1 : 1), 0, W - e.w); if (things.some((w) => w.k === 1 && near(w, e))) e.x = ox; }
  }
}
function hit() {
  for (const d of things) if (d.k === 0 && near(d, p)) { d.gone = true; score++; }
  for (const e of things) if (e.k === 2 && near(e, p)) { lives--; p.x = 1; p.y = 10; e.x = 60; e.y = 60; }
  things = things.filter((d) => !d.gone);
  if (lives <= 0) init();
}
function spawn() {
  if (!things.some((d) => d.k === 0)) {
    for (let x = 2; x < W; x += 8) for (let y = 11; y < H; y += 8) {
      const d = { x: x, y: y, vx: 0, vy: 0, w: 1, h: 1, c: 1, k: 0 };
      if (!things.some((w) => w.k === 1 && near(w, d))) things.push(d);
    }
  }
  if (things.filter((e) => e.k === 2).length < 1 + Math.floor(t / 600) && things.filter((e) => e.k === 2).length < 3) things.push({ x: 60, y: 60, vx: 0.5, vy: 0, w: 3, h: 3, c: 2, k: 2 });
}
function draw() {
  cls(0);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) rect(s.x, s.y, s.w, s.h, s.c);
  rect(p.x, p.y, p.w, p.h, p.c);
}
