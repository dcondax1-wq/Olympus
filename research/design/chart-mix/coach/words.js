/* The coach's words on the chart (window.CoachWords). A word keeps its place next to its spot and rides with the chart. It moves at most once a second,
   and only when its place has been taken for half a second; then it glides to a free place close by, or fades out here and comes up at one further away (it
   never slides over the candles). While the camera flies, a word that loses its place fades at once and comes back when the camera has landed. Nothing blinks.
   Free = inside the picture, not on a candle, not on another word, not on a line the coach kept free (the chart's own test, ch.labels.free). */
(function (root) {
  'use strict';
  const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
  class Words {
    constructor(ch) { this.ch = ch; this.m = new Map(); this.q = []; this.n = 0; }
    begin() { this.q.length = 0; this.n++; }
    /** places around a spot for words w pixels wide, nearest first; d = the side that is better: -1 over it, 1 under it. Worked out once per width. */
    around(d, w) { const M = this.near || (this.near = new Map()), W = Math.ceil(w / 8) * 8, k = d + '|' + W; let A = M.get(k); if (A) return A; A = []; const add = (x, y, c) => A.push([x, y, c]); for (const y of [17, 21, 25, 30, 36, 43, 51, 60, 70, 82, 95]) for (const s of [d, -d]) for (const x of [0, .16, -.16, .32, -.32, .5, -.5, .66, -.66]) add(x * W, y * s, y + Math.abs(x) * W * .22 + (s === d ? 0 : 15)); for (const s of [1, -1]) for (const y of [0, 9, -9]) add(s * (W / 2 + 12), y, 26 + Math.abs(y)); A.sort((a, b) => a[2] - b[2]); M.set(k, A); return A; }
    /** { id, x, y (the spot it belongs to), text, alt (shorter words, when text finds no place), near: -1 | 1 (places around the spot, see around) or side 'r' starts at x | 'l' ends at x | 'c' centred, at: [[dx, dy, 'r'|'e'?], ...] places in order of choice ('r' = here the words start at x, 'e' = here they end at x), tone, size, weight, pri, tie: rgb of a short line to its spot, plate: false } */
    put(o) { this.q.push(o); }
    box(o, i, w, h) { const p = o.at[i], x = o.x + p[0] - (p[2] === 'r' ? 0 : p[2] === 'e' || o.side === 'l' ? w : o.side === 'c' ? w / 2 : 0); return [x, o.y + p[1] - h / 2]; }
    draw(g, dt) {
      const ch = this.ch, L = ch.labels, still = ch.still, fly = !still && (!!ch.anim || (ch.follows && ch.ease > .3)), P = ch.plot, F = root.MixChart.font, TONE = root.MixChart.TONE; let busy = false; this.q.sort((a, b) => (b.pri || 0) - (a.pri || 0));
      for (const o of this.q) {
        const z = o.size || 13, f = F(z, o.weight || 600), h = z + 7, W = (alt) => L.width(alt ? o.alt : o.text, f) + 10, P1 = (alt) => (o.near ? this.around(o.near, W(alt)) : o.at); if (o.near) o.side = 'c'; let k = this.m.get(o.id); if (k && this.n - k.n > 1) { if (k.a < .02 || this.n - k.n > 90) k = null; }
        const fit = (i, alt) => { o.at = P1(alt); const w = W(alt), b = this.box(o, i, w, h); return L.free(b[0], b[1], w, h); }, find = () => { for (const alt of o.alt ? [0, 1] : [0]) for (let i = 0, n = P1(alt).length; i < n; i++) if (fit(i, alt)) return [i, alt]; return null; };
        if (!k || still) { if (fly) { busy = true; continue; } const q = find(); if (!q) { if (k) k.a = 0; continue; } const e = P1(q[1])[q[0]]; k = { i: q[0], alt: q[1], x: e[0], y: e[1], a: still ? 1 : 0, bad: 0, age: 9 }; this.m.set(o.id, k); }
        else {
          if (k.alt && !o.alt) k.alt = 0; k.i = Math.min(k.i, P1(k.alt).length - 1); k.age += dt; const go = (q) => { k.i = q[0]; k.alt = q[1]; k.age = k.bad = 0; k.go = false; busy = true; };
          if (k.go) { if (k.a > .03) { k.a = Math.max(0, k.a - dt * 6); busy = true; } else { k.a = 0; const q = fly ? null : find(); if (q) { const e = P1(q[1])[q[0]]; k.x = e[0]; k.y = e[1]; go(q); } } }
          else if (fit(k.i, k.alt)) { k.bad = 0; k.a = Math.min(1, k.a + dt * 5); }
          else { k.bad += dt; busy = true; if (fly ? k.bad > .04 : k.bad > .5) { const q = fly || k.age < 1 ? null : find(), e = q && P1(q[1])[q[0]]; if (q && q[1] === k.alt && Math.hypot(e[0] - k.x, e[1] - k.y) < 26) go(q); else if (q || fly || k.age >= 1) k.go = true; } }
          const t = P1(k.alt)[k.i], e = 1 - Math.exp(-dt * 11); k.x += (t[0] - k.x) * e; k.y += (t[1] - k.y) * e; if (k.a < 1 || Math.abs(t[0] - k.x) + Math.abs(t[1] - k.y) > .4) busy = true; else { k.x = t[0]; k.y = t[1]; }
        }
        o.at = P1(k.alt); const w = W(k.alt);
        k.n = this.n; const x = Math.round((o.x + k.x - (o.at[k.i][2] === 'r' ? 0 : o.at[k.i][2] === 'e' || o.side === 'l' ? w : o.side === 'c' ? w / 2 : 0)) * ch.dpr) / ch.dpr, y = Math.round((o.y + k.y - h / 2) * ch.dpr) / ch.dpr, al = k.a * (o.alpha == null ? 1 : o.alpha); if (k.a > .3 || !k.go) L.block(x - 2, y - 1, w + 4, h + 2); if (al < .02) continue;
        if (o.tie && o.at[k.i][2] !== 'r') { const tx = clamp(o.x, x + 5, x + w - 5), ty = clamp(o.y, y, y + h), d = Math.hypot(tx - o.x, ty - o.y); if (d > (Math.abs(tx - o.x) > 3 ? 9 : 15) && d < 62) { g.globalAlpha = al * .75; g.strokeStyle = `rgba(${o.tie},.9)`; g.lineWidth = 1; g.beginPath(); g.moveTo(o.x + (tx - o.x) * 5 / d, o.y + (ty - o.y) * 5 / d); g.lineTo(tx, ty); g.stroke(); } }
        if (o.plate !== false) { g.globalAlpha = al * .62; g.fillStyle = '#01040a'; g.beginPath(); g.roundRect(x, y, w, h, 5); g.fill(); }
        g.globalAlpha = al; g.font = f; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillStyle = TONE[o.tone] || o.tone || '#eef6ff'; g.fillText(k.alt ? o.alt : o.text, x + 5, y + h / 2 + .5); g.globalAlpha = 1;
      }
      if (this.m.size > 60) for (const [id, k] of this.m) if (this.n - k.n > 600) this.m.delete(id);
      return busy;
    }
    /** is this word on the picture now? */
    shown(id) { const k = this.m.get(id); return !!k && this.n - k.n < 2 && k.a > .5; }
  }
  root.CoachWords = Words;
})(window);
