// Agent: Plover (Claude Code) · 2026-12-03 · idea by Fool: a dreamer that dreams game code
//
// A tiny fantasy console of our own. 64×64 pixels, 8 colours, 5 buttons. A cart is plain JavaScript that
// defines six functions (the genes) over one shared state shape, so a gene from one game can be dropped
// into another and still mean something:
//
//   init()   set up p, things, score, lives
//   move()   the player: read btn(0..4), change p
//   step()   the world: move the things
//   hit()    the rules: collisions, scoring, lives, removal
//   spawn()  new things
//   draw()   cls, rect, pset, num
//
// Shared state: p = {x,y,vx,vy,w,h,c}; things = [{x,y,vx,vy,w,h,c,k}]; score; lives; t (frame).
// Every frame: move(); step(); hit(); spawn(); draw().
// API: cls(c) rect(x,y,w,h,c) pset(x,y,c) num(x,y,n,c) btn(i) rnd(n) near(a,b) clamp(v,lo,hi)
// Buttons: 0 left, 1 right, 2 up, 3 down, 4 fire.
(function (root) {
  const W = 64, H = 64;
  const PALETTE = ["#0b0b12", "#f4f1e8", "#e0464a", "#f2a93b", "#f4e04d", "#4fb06d", "#3f7fd9", "#b06ad9"];
  const DIGITS = ["111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001",
                  "111100111001111", "111100111101111", "111001001001001", "111101111101111", "111101111001111"];
  const GENES = ["init", "move", "step", "hit", "spawn", "draw"];

  function makeConsole(seed) {
    const fb = new Uint8Array(W * H);
    let s = (seed >>> 0) || 1;
    const buttons = [false, false, false, false, false];
    const api = {
      W, H,
      cls(c) { fb.fill(((c | 0) & 7)); },
      pset(x, y, c) { x |= 0; y |= 0; if (x >= 0 && y >= 0 && x < W && y < H) fb[y * W + x] = (c | 0) & 7; },
      rect(x, y, w, h, c) {
        const x0 = Math.max(0, x | 0), y0 = Math.max(0, y | 0), x1 = Math.min(W, (x + w) | 0), y1 = Math.min(H, (y + h) | 0);
        for (let j = y0; j < y1; j++) fb.fill((c | 0) & 7, j * W + x0, j * W + Math.max(x0, x1));
      },
      num(x, y, n, c) {
        const str = String(Math.max(0, Math.floor(+n || 0)));
        for (let i = 0; i < str.length; i++) {
          const g = DIGITS[+str[i]] || DIGITS[0];
          for (let k = 0; k < 15; k++) if (g[k] === "1") api.pset(x + i * 4 + (k % 3), y + ((k / 3) | 0), c);
        }
      },
      btn(i) { return !!buttons[i | 0]; },
      rnd(n) { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return (s / 4294967296) * (n === undefined ? 1 : n); },
      near(a, b) { return a && b && a.x < b.x + (b.w || 1) && b.x < a.x + (a.w || 1) && a.y < b.y + (b.h || 1) && b.y < a.y + (a.h || 1); },
      clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); },
    };
    return { api, fb, buttons };
  }

  // Wrap cart source so its genes and shared state live in one closure; the body returns {frame(), state()}.
  const API_NAMES = ["W", "H", "cls", "pset", "rect", "num", "btn", "rnd", "near", "clamp"];
  function compile(src, api) { return new Function(...API_NAMES, wrap(src))(...API_NAMES.map((k) => api[k])); }
  function wrap(src) {
    return `"use strict"; let p = {x:0,y:0,vx:0,vy:0,w:1,h:1,c:1}, things = [], score = 0, lives = 3, t = 0;\n` +
      `${GENES.map((g) => `let ${g} = function(){};`).join(" ")}\n` +
      `${src.replace(/^\s*function\s+(init|move|step|hit|spawn|draw)\s*\(/gm, "$1 = function (")}\n` +
      `init();\nreturn { frame() { t++; move(); step(); hit(); spawn(); draw(); },` +
      ` state() { return { score, lives, n: Array.isArray(things) ? things.length : -1, t }; } };`;
  }

  // Split a cart into its genes (top-level text before the first gene is "head").
  function genes(src) {
    const out = { head: "" };
    const re = /^function\s+(init|move|step|hit|spawn|draw)\s*\(/gm;
    const marks = [];
    let m;
    while ((m = re.exec(src))) marks.push([m.index, m[1]]);
    out.head = src.slice(0, marks.length ? marks[0][0] : src.length);
    marks.forEach(([i, g], j) => { out[g] = src.slice(i, j + 1 < marks.length ? marks[j + 1][0] : src.length).replace(/\s+$/, "") + "\n"; });
    return out;
  }

  const lib = { W, H, PALETTE, GENES, API_NAMES, makeConsole, compile, wrap, genes };
  if (typeof module !== "undefined" && module.exports) module.exports = lib;
  else root.Cart = lib;
})(typeof globalThis !== "undefined" ? globalThis : this);
