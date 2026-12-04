// grow: the weeds spread cell by cell; pull them, and plant flowers (fire) that hold them back
function init() {
  p = { x: 30, y: 34, vx: 0, vy: 0, w: 4, h: 4, c: 1, cool: 0 };
  things = [{ x: 8, y: 16, vx: 0, vy: 0, w: 4, h: 4, c: 5, k: 0 }, { x: 52, y: 52, vx: 0, vy: 0, w: 4, h: 4, c: 5, k: 0 }];
  score = 0; lives = 3;
}
function move() {
  if (btn(0)) p.x -= 1;
  if (btn(1)) p.x += 1;
  if (btn(2)) p.y -= 1;
  if (btn(3)) p.y += 1;
  p.x = clamp(p.x, 0, W - p.w); p.y = clamp(p.y, 8, H - p.h);
  if (p.cool > 0) p.cool--;
  if (btn(4) && p.cool === 0) {
    const x = Math.floor((p.x + 2) / 4) * 4, y = Math.floor((p.y + 2) / 4) * 4;
    if (!things.some((s) => s.x === x && s.y === y)) { things.push({ x: x, y: y, vx: 0, vy: 0, w: 4, h: 4, c: 7, k: 2 }); p.cool = 30; }
  }
}
function step() {
  if (t % 6 === 0) {
    const weeds = things.filter((s) => s.k === 0);
    const s = weeds[Math.floor(rnd(weeds.length))];
    if (s) {
      const d = Math.floor(rnd(4)), x = s.x + (d === 0 ? 4 : d === 1 ? -4 : 0), y = s.y + (d === 2 ? 4 : d === 3 ? -4 : 0);
      if (x >= 0 && x < W && y >= 8 && y < H) {
        const there = things.find((o) => o.x === x && o.y === y);
        if (!there) things.push({ x: x, y: y, vx: 0, vy: 0, w: 4, h: 4, c: 5, k: 0 });
        else if (there.k === 2 && rnd(1) < 0.2) there.k = 0, there.c = 5;
      }
    }
  }
}
function hit() {
  for (const s of things) if (s.k === 0 && near(s, p)) { s.gone = true; score++; }
  if (t % 60 === 0) score += things.filter((s) => s.k === 2).length;
  things = things.filter((s) => !s.gone);
  if (things.filter((s) => s.k === 0).length > 90) { lives--; things = things.filter((s, i) => s.k !== 0 || i % 3 === 0); }
  if (lives <= 0) init();
}
function spawn() {
  if (!things.some((s) => s.k === 0)) things.push({ x: Math.floor(rnd(16)) * 4, y: 8 + Math.floor(rnd(14)) * 4, vx: 0, vy: 0, w: 4, h: 4, c: 5, k: 0 });
}
function draw() {
  cls(3);
  rect(0, 0, W, 8, 0);
  num(1, 1, score, 1);
  for (let i = 0; i < lives; i++) rect(W - 4 - i * 4, 2, 2, 2, 2);
  for (const s of things) { rect(s.x, s.y, s.w, s.h, s.c); if (s.k === 2) pset(s.x + 1, s.y + 1, 4); }
  rect(p.x, p.y, p.w, p.h, p.c);
}
