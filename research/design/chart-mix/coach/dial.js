/* The coach's dial (window.CoachDial). One canvas, one wide ring with a gap at the bottom.
   During a trade: the entry is at the top, the stop at the left end, the goal at the right end, the hand is where price is now.
   After the exit the ring becomes the five rules of the grade. Without a trade it is the day from 6 PM to 4 PM with ATLAS's hours lit. */
(function (root) {
  'use strict';
  const FONT = '-apple-system,"SF Pro Text",Inter,"Segoe UI",system-ui,sans-serif', TAU = Math.PI * 2, A0 = -Math.PI * 5 / 4, SWEEP = Math.PI * 1.5, TOP = -Math.PI / 2;
  const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), mix = (a, b, k) => a + (b - a) * k, ease = (k) => 1 - Math.pow(1 - clamp(k, 0, 1), 3);
  const BLUE = [70, 170, 255], RED = [255, 82, 62], ICE = [150, 220, 255], CORAL = [255, 122, 105], WHITE = [240, 249, 255], c = (k, a) => `rgba(${k[0]},${k[1]},${k[2]},${a})`;
  class Dial {
    constructor(cv) { this.cv = cv; this.g = cv.getContext('2d'); this.S = 0; this.s = { m: 0, frac: 0, light: 0, sel: 0 }; this.busy = false; this.base = null; }
    /** w, h in css pixels; pad = room above the ring for the names of the rules (desktop) */
    size(w, h, pad) { const d = Math.min(3, root.devicePixelRatio || 1); if (w === this.W && h === this.S && d === this.d && pad === this.pad) return; this.W = w; this.S = h; this.d = d; this.pad = pad || 0; this.cv.width = Math.round(w * d); this.cv.height = Math.round(h * d); this.cv.style.width = w + 'px'; this.cv.style.height = h + 'px'; this.base = null; this.bl = null; const m = this.pad ? 2 : 8, R = (h - this.pad - m - (this.pad ? 15 : 7)) / 1.89, k = R / 80; this.q = { x: w / 2, y: this.pad + m + R, R, k, w: 11.5 * k, rg: R - 7.8 * k }; }
    /** the well behind the numbers: drawn once */
    still() { const q = this.q, cv = document.createElement('canvas'); cv.width = this.cv.width; cv.height = this.cv.height; const g = cv.getContext('2d'); g.setTransform(this.d, 0, 0, this.d, 0, 0); const hole = g.createRadialGradient(q.x, q.y, 0, q.x, q.y, q.rg); hole.addColorStop(0, 'rgba(20,46,78,.55)'); hole.addColorStop(.72, 'rgba(9,22,40,.42)'); hole.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = hole; g.beginPath(); g.arc(q.x, q.y, q.rg, 0, TAU); g.fill(); this.base = cv; return cv; }
    /** soft light around an arc: bright in the middle of the band, nothing at its edges */
    bloom(g, q, r, a, b, w, col, al) { if (al < .004 || Math.abs(b - a) < .004) return; const k = `${r.toFixed(1)}|${w.toFixed(1)}|${col}`, M = this.bl || (this.bl = new Map()); let st = M.get(k); if (!st) { st = g.createRadialGradient(q.x, q.y, Math.max(0, r - w), q.x, q.y, r + w); for (let i = 0; i <= 12; i++) { const x = i / 12, e = 1 - Math.abs(x * 2 - 1); st.addColorStop(x, c(col, (e * e * e * .9 + e * .1 * e).toFixed(3))); } if (M.size > 60) M.clear(); M.set(k, st); } const o = g.globalAlpha; g.globalAlpha = o * al; g.globalCompositeOperation = 'lighter'; this.arc(g, q, r, a, b, w * 2, st); g.globalCompositeOperation = 'source-over'; g.globalAlpha = o; }
    /** the shine of a glass tube, laid over a lit arc */
    shine(g, q, r, a, b, w, al) { if (Math.abs(b - a) < .02) return; const G = g.createRadialGradient(q.x, q.y, r - w / 2, q.x, q.y, r + w / 2); G.addColorStop(0, 'rgba(0,12,28,.42)'); G.addColorStop(.34, 'rgba(0,12,28,0)'); G.addColorStop(.62, 'rgba(255,255,255,.60)'); G.addColorStop(.80, 'rgba(255,255,255,.10)'); G.addColorStop(1, 'rgba(0,12,28,.30)'); const o = g.globalAlpha; g.globalAlpha = o * al; this.arc(g, q, r, a, b, w, G); g.globalAlpha = o; }
    arc(g, q, r, a, b, w, col, cap) { g.lineCap = cap || 'butt'; g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.arc(q.x, q.y, r, a, b, b < a); g.stroke(); }
    hand(g, q, a, col) { const k = q.k, x = Math.cos(a), y = Math.sin(a), hx = q.x + x * q.rg, hy = q.y + y * q.rg, r = 20 * k; if (col) { const h = g.createRadialGradient(hx, hy, 0, hx, hy, r); h.addColorStop(0, c(WHITE, .85)); h.addColorStop(.22, c(col, .5)); h.addColorStop(1, c(col, 0)); g.globalCompositeOperation = 'lighter'; g.fillStyle = h; g.fillRect(hx - r, hy - r, r * 2, r * 2); g.globalCompositeOperation = 'source-over'; }
      g.lineCap = 'round'; g.beginPath(); g.moveTo(q.x + x * (q.rg - q.w * .86), q.y + y * (q.rg - q.w * .86)); g.lineTo(q.x + x * (q.rg + q.w * .56), q.y + y * (q.rg + q.w * .56)); g.strokeStyle = '#02070d'; g.lineWidth = 5.6 * k; g.stroke(); g.strokeStyle = '#fff'; g.lineWidth = 2.7 * k; g.stroke(); }
    /** v = { mode:'idle'|'count'|'live'|'grade', key, frac, best, worst, near, tone, word, big, bigSize, sub, left, right, quiet, hours:[a,b], dots:[f], spans:[[a,b,tone]], rules:[score], letter, sel, names } ; still = no animation */
    draw(v, dt, still) {
      const g = this.g, q = this.q, s = this.s; this.busy = false; if (!this.S) return;
      const go = (n, to, sp) => { if (still || s[n] == null) { s[n] = to; return to; } const e = 1 - Math.exp(-dt * sp); s[n] = mix(s[n], to, e); if (Math.abs(s[n] - to) > .0015) this.busy = true; else s[n] = to; return s[n]; };
      const grade = v.mode === 'grade'; if (grade) this.last = { rules: v.rules, names: v.names, letter: v.letter, gradeSub: v.gradeSub, gradeTone: v.gradeTone }; if (s.key !== v.key) { s.key = v.key; if (!still) s.t = 0; } if (grade) { if (still) s.t = 9; else if ((s.t = (s.t || 0) + dt) < 1.6) this.busy = true; } const m = go('m', grade ? 1 : 0, 7), f = go('frac', v.frac || 0, v.fast ? 40 : 14);
      g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, this.cv.width, this.cv.height); g.drawImage(this.base || this.still(), 0, 0); g.setTransform(this.d, 0, 0, this.d, 0, 0);
      if (m < .995) { g.globalAlpha = 1 - m; if (v.mode === 'live') this.gauge(g, q, v, f); else this.clock(g, q, v, f); g.globalAlpha = 1; } const w = grade ? v : this.last || v; if (m > .005 && w.rules) this.rules(g, q, w, m, grade ? s.t || 0 : 9, go('sel', v.sel == null ? -1 : v.sel, 12));
      this.words(g, q, m < .5 ? v : w, m);
    }
    /** no trade: the ring is the day, or (count) the wait for the entry of the replay he asked for */
    clock(g, q, v, f) {
      const k = q.k, at = (x) => A0 + SWEEP * clamp(x, 0, 1); this.arc(g, q, q.rg, at(0), at(1), q.w, 'rgba(120,150,180,.15)'); const [h0, h1] = v.hours || [0, 1], n = clamp(f, h0, h1); this.arc(g, q, q.rg, at(h0), at(h1), q.w, c(ICE, .16));
      if (n > h0 + .002) { this.bloom(g, q, q.rg, at(h0), at(n), q.w * 1.7, BLUE, .4); this.arc(g, q, q.rg, at(h0), at(n), q.w, c([104, 178, 226], .92)); this.shine(g, q, q.rg, at(h0), at(n), q.w, .5); }
      for (const [a, b, tone] of v.spans || []) { const e = Math.max(at(b), at(a) + .06); this.arc(g, q, q.rg, at(a) - .02, e + .02, q.w + 1.5, '#02070d'); this.arc(g, q, q.rg, at(a), e, q.w, c(tone < 0 ? CORAL : WHITE, 1)); }
      g.lineCap = 'butt'; for (const [w, col] of [[4.6, '#02101f'], [1.7, '#f2faff']]) { g.strokeStyle = col; g.lineWidth = w * k; g.beginPath(); for (const d of v.dots || []) { const a = at(d), x = Math.cos(a), y = Math.sin(a); g.moveTo(q.x + x * (q.rg - q.w / 2), q.y + y * (q.rg - q.w / 2)); g.lineTo(q.x + x * (q.rg + q.w / 2), q.y + y * (q.rg + q.w / 2)); } g.stroke(); }
      if (v.hot != null) { const a = at(v.hot), x = q.x + Math.cos(a) * q.rg, y = q.y + Math.sin(a) * q.rg; g.fillStyle = '#02101f'; g.beginPath(); g.arc(x, y, 6.4 * k, 0, TAU); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 2 * k; g.stroke(); }
      this.hand(g, q, at(f)); this.ends(g, q, v, '#b4c5da', '#b4c5da');
    }
    ends(g, q, v, a, b) { const z = Math.max(13, 13.5 * q.k), y = q.y + q.rg * .985; this.text(g, v.left, q.x - q.rg * .79, y, z, 650, a); this.text(g, v.right, q.x + q.rg * .79, y, z, 650, b); }
    gauge(g, q, v, f) {
      const H = SWEEP / 2, k = q.k, A = (x) => TOP + clamp(x, -1, 1) * H, gap = .012;
      const wash = (dir, col, lo, hi) => { if (!g.createConicGradient) return c(col, (lo + hi) / 2); const st = g.createConicGradient(TOP, q.x, q.y), e = H / TAU; if (dir > 0) { st.addColorStop(0, c(col, lo)); st.addColorStop(e, c(col, hi)); st.addColorStop(Math.min(1, e + .01), c(col, hi)); } else { st.addColorStop(1 - e - .01, c(col, hi)); st.addColorStop(1 - e, c(col, hi)); st.addColorStop(1, c(col, lo)); } return st; };
      this.arc(g, q, q.rg, A(-1), A(0) - gap, q.w, wash(-1, v.quiet ? [120, 150, 180] : CORAL, .10, v.quiet ? .14 : .30 + .34 * (v.near || 0))); this.arc(g, q, q.rg, A(0) + gap, A(1), q.w, wash(1, ICE, .10, .34));
      g.fillStyle = 'rgba(214,236,255,.30)'; for (const t of [-.75, -.5, -.25, .25, .5, .75]) { const a = A(t); g.save(); g.translate(q.x + Math.cos(a) * q.rg, q.y + Math.sin(a) * q.rg); g.rotate(a); g.fillRect(-q.w / 2 + 2 * k, -.5, q.w - 4 * k, 1); g.restore(); }
      // where it has been: a quiet band out to the best and the worst moment
      if (v.best > .004) this.arc(g, q, q.rg, A(0) + gap, A(v.best), q.w, c(ICE, .20)); if (v.worst < -.004) this.arc(g, q, q.rg, A(v.worst), A(0) - gap, q.w, c(CORAL, .22));
      const col = f >= 0 ? ICE : CORAL, a = A(0) + (f >= 0 ? gap : -gap), e = A(f), sweep = (w, x, y) => { if (Math.abs(e - a) < .004) return; let st; if (g.createConicGradient) { st = g.createConicGradient(TOP, q.x, q.y); const z = Math.abs(f) * H / TAU; if (f >= 0) { st.addColorStop(0, c(col, x)); st.addColorStop(Math.max(.002, z), c(col, y)); st.addColorStop(Math.min(1, z + .01), c(col, y)); } else { st.addColorStop(Math.max(0, 1 - z - .01), c(col, y)); st.addColorStop(1 - z, c(col, y)); st.addColorStop(1, c(col, x)); } } else st = c(col, y); g.strokeStyle = st; g.lineWidth = w; g.lineCap = 'butt'; g.beginPath(); g.arc(q.x, q.y, q.rg, a, e, f < 0); g.stroke(); };
      this.bloom(g, q, q.rg, a, e, q.w * 1.8, f >= 0 ? BLUE : RED, .62); sweep(q.w, .42, 1); this.shine(g, q, q.rg, a, e, q.w, .8);
      // small pointers inside the ring at the best and the worst moment
      const notch = (x, col) => { const n = A(x), r = q.rg - q.w / 2 - 2 * k; g.fillStyle = c(col, 1); g.beginPath(); g.moveTo(q.x + Math.cos(n) * r, q.y + Math.sin(n) * r); for (const s of [-1, 1]) { const b = n + s * 3.6 * k / r; g.lineTo(q.x + Math.cos(b) * (r - 5.4 * k), q.y + Math.sin(b) * (r - 5.4 * k)); } g.closePath(); g.fill(); }; if (v.best > .02) notch(v.best, ICE); if (v.worst < -.02) notch(v.worst, CORAL);
      this.hand(g, q, A(f), Math.abs(f) < .025 ? ICE : col); this.ends(g, q, v, v.quiet ? '#b4c5da' : '#ffa294', '#a6e1ff');
    }
    rules(g, q, v, m, t, sel) {
      const n = v.rules.length, G = .05, W = SWEEP / n, k = q.k; for (let i = 0; i < n; i++) {
        const on = ease((t - .12 - i * .13) / .42) * m, a = A0 + W * i + (i ? G / 2 : 0), b = A0 + W * (i + 1) - (i < n - 1 ? G / 2 : 0), sc = v.rules[i], pick = clamp(1 - Math.abs(sel - i), 0, 1), w = q.w + 2.5 * k * pick, quiet = sel >= -.5 && pick < .5; this.arc(g, q, q.rg, a, b, w, sc > 0 ? `rgba(150,190,230,${.16 * m})` : c(CORAL, .28 * m));
        const e = mix(a, a + (b - a) * sc, on); if (sc > 0 && on > .01) { this.bloom(g, q, q.rg, a, e, w * 1.8, BLUE, (quiet ? .22 : .7) * on); this.arc(g, q, q.rg, a, e, w, c(quiet ? [74, 134, 178] : [150, 220, 255], on)); this.shine(g, q, q.rg, a, e, w, (quiet ? .3 : .9) * on); }
        if (v.names && m > .5) { const z = (a + b) / 2, r = q.R + 11 * k; this.text(g, v.names[i], q.x + Math.cos(z) * r, q.y + Math.sin(z) * r, 14, pick > .5 ? 700 : 560, sc >= 1 ? '#d9f1ff' : sc > 0 ? '#b4c5da' : '#ffa294', Math.abs(Math.cos(z)) < .3 ? 'center' : Math.cos(z) < 0 ? 'right' : 'left'); } }
    }
    /** which of n ring parts lies under a finger at (x, y) in css pixels, or -1 */
    part(x, y, n) { const q = this.q, d = Math.hypot(x - q.x, y - q.y); if (d < q.rg * .62 || d > q.R + 26) return -1; let a = Math.atan2(y - q.y, x - q.x); while (a < A0) a += TAU; const f = (a - A0) / SWEEP; return f > 1 ? -1 : Math.min(n - 1, Math.floor(f * n)); }
    text(g, t, x, y, z, w, col, al) { if (!t) return; g.font = `${w} ${z}px ${FONT}`; g.textAlign = al || 'center'; g.textBaseline = 'middle'; g.fillStyle = col; g.fillText(t, x, y); }
    fit(g, t, z, w, max) { g.font = `${w} ${z}px ${FONT}`; const q = g.measureText(t).width; return q > max ? z * max / q : z; }
    words(g, q, v, m) {
      const k = q.k, room = (q.rg - q.w / 2) * 1.66; if (m < .5) { const al = clamp(1 - m * 2.4, 0, 1); g.globalAlpha = al; const col = v.tone > 0 ? '#aee6ff' : v.tone < 0 ? '#ff9a8b' : '#f2f9ff', z = this.fit(g, v.big, (v.bigSize || 34) * k, 690, room), s = Math.max(13, 13 * k);
        this.text(g, v.word, q.x, q.y - 28 * k, s, 560, '#c6d6ea'); this.text(g, v.big, q.x, q.y, z, 690, col); this.text(g, v.sub, q.x, q.y + 28 * k, s, 520, '#b4c5da'); g.globalAlpha = 1; }
      else { const al = clamp((m - .5) * 2.4, 0, 1); g.globalAlpha = al; g.save(); g.globalCompositeOperation = 'lighter'; const h = g.createRadialGradient(q.x, q.y, 0, q.x, q.y, 50 * k); h.addColorStop(0, 'rgba(110,190,240,.26)'); h.addColorStop(1, 'rgba(110,190,240,0)'); g.fillStyle = h; g.fillRect(q.x - 52 * k, q.y - 52 * k, 104 * k, 104 * k); g.restore();
        this.text(g, v.letter, q.x, q.y - 5 * k, 80 * k, 720, '#f4fbff'); this.text(g, v.gradeSub, q.x, q.y + 42 * k, Math.max(15, 18 * k), 680, v.gradeTone < 0 ? '#ff9a8b' : '#aee6ff'); g.globalAlpha = 1; }
    }
  }
  root.CoachDial = Dial;
})(window);
