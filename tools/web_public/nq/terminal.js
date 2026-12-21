// QUANT TERMINAL (night-1221-quantview): the page engine for nq/terminal.html. Numbers + rules: tqcore.js (window.TQ, node-tested).
// One requestAnimationFrame loop draws every canvas that changed (chart, crosshair, DOM, tape, footprint, delta / CVD); nothing
// is drawn while the tab is hidden. Read only: GET requests to this site's own files and, on the PC's private link, the PC's own
// /api/live/* market-data routes. It sends nothing, stores nothing but the layer toggles, and places nothing.
(function () {
  'use strict';
  var T = window.TQ;

  // ================================================================== THE SWITCH (the lead flips it after the owner's answer)
  // Open owner question: "NQ prices on the public site delayed >= 10 min (A) or private link only (B)".
  //   'off'     (B, default): the public site shows ONLY the recorded replay; live prices only on the PC's private link (/site/ or ?priv=1)
  //   'delayed' (A): the public site also shows the PC's public 5-minute candles, never newer than DELAY_S
  var PUBLIC_PRICES = 'off';
  var DELAY_S = 600;
  // ==================================================================

  var $ = function (id) { return document.getElementById(id); };
  var ROOT = document.documentElement;
  var REDUCED = (function () { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } })();
  var LS = 'olympus.tq.v1';
  var isPriv = function () { return /^\/site\//.test(location.pathname) || /[?&]priv=1\b/.test(location.search); };

  var S = {
    mode: 'loading', day: '', tick: 0.25, bucket: 2, tf: 5,
    rec: [], done: [], forming: null, V: [], vw: [], prof: null, cvd: [], imb: [],
    last: null, lastSide: 0, open: null, tape: [], tapeMin: 1, book: null, books: [], tickVol: {},
    levels: [], room: null, regime: null, draws: null, econ: null, days: null, gex: null, lite: null, liteAt: 0,
    tog: { fp: true, heat: true, vwap: true, prof: true, lv: true }, v3d: false, view3d: 'skyline',
    note: '', asofT: null, derivedAt: 0, needDerived: true,
    R: { i: 0, clock: 0, speed: 30, playing: true, prints: [], k: 0, hold: 0 },
    live: { stateFails: 0, fpFails: 0, tapeFails: 0, tapeOff: false, seen: [], since: 0, sbars: [], fp: [], t: null },
  };
  var SPEEDS = [10, 30, 60, 120, 300];
  var START_HM = '11:05';
  var STATS = { frames: 0, draws: 0, ms: 0, max: 0, slow: 0 };
  window.__tq = { S: S, stats: STATS, PUBLIC_PRICES: PUBLIC_PRICES, ver: 0 };

  try { var saved = JSON.parse(localStorage.getItem(LS) || 'null'); if (saved && saved.tog) Object.keys(S.tog).forEach(function (k) { if (typeof saved.tog[k] === 'boolean') S.tog[k] = saved.tog[k]; }); if (saved && [5, 15, 60].indexOf(saved.tf) >= 0) S.tf = saved.tf; if (saved && typeof saved.v3d === 'boolean') S.v3d = saved.v3d; if (saved && /^(skyline|canyon|terrain)$/.test(saved.view3d)) S.view3d = saved.view3d; } catch (e) { /* private mode */ }
  function keep() { try { localStorage.setItem(LS, JSON.stringify({ tog: S.tog, tf: S.tf, v3d: S.v3d, view3d: S.view3d })); } catch (e) { /* private mode */ } }

  // ------------------------------------------------------------------ palette (from the CSS tokens: dark / light)
  var P = {}, HEAT = [];
  function hex2rgb(c) {
    c = String(c || '').trim();
    var m = /^#([0-9a-f]{6})$/i.exec(c); if (m) { var n = parseInt(m[1], 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; }
    m = /rgba?\(([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)/.exec(c); return m ? [+m[1], +m[2], +m[3]] : [128, 128, 128];
  }
  function rgba(c, a) { var r = hex2rgb(c); return 'rgba(' + r[0] + ',' + r[1] + ',' + r[2] + ',' + a + ')'; }
  function pal() {
    var cs = getComputedStyle(ROOT), g = function (k) { return cs.getPropertyValue(k).trim(); };
    ['bg', 'panel', 'panel2', 'line', 'line2', 'grid', 'text', 'dim', 'faint', 'ice', 'ice2', 'ice3', 'white', 'up', 'down', 'edge', 'mono', 'sans'].forEach(function (k) { P[k] = g('--' + k); });
    P.light = ROOT.getAttribute('data-scheme') === 'light';
    var stops = ['--heat0', '--heat1', '--heat2', '--heat3', '--heat4'].map(function (k) { return hex2rgb(g(k)); }), at = [0, 0.3, 0.62, 0.86, 1];
    HEAT = [];
    for (var i = 0; i < 256; i++) {
      var x = i / 255, j = 0; while (j < 3 && x > at[j + 1]) j++;
      var f = (x - at[j]) / (at[j + 1] - at[j]), a = stops[j], b = stops[j + 1];
      HEAT.push('rgb(' + Math.round(a[0] + (b[0] - a[0]) * f) + ',' + Math.round(a[1] + (b[1] - a[1]) * f) + ',' + Math.round(a[2] + (b[2] - a[2]) * f) + ')');
    }
    P.font = function (px, w) { return (w || 500) + ' ' + px + 'px ' + (P.mono || 'monospace'); };
  }

  // ------------------------------------------------------------------ a crisp canvas
  function Surface(c, clear) { this.c = c; this.x = c.getContext('2d', { alpha: !!clear }); this.w = 0; this.h = 0; this.d = 1; this.dirty = true; this.on = true; }
  Surface.prototype.fit = function () {
    var r = this.c.getBoundingClientRect(), d = Math.min(3, window.devicePixelRatio || 1), w = Math.round(r.width), h = Math.round(r.height);
    if (w !== this.w || h !== this.h || d !== this.d) { this.w = w; this.h = h; this.d = d; this.c.width = Math.max(1, Math.round(w * d)); this.c.height = Math.max(1, Math.round(h * d)); this.dirty = true; }
    return w > 2 && h > 2;
  };
  Surface.prototype.begin = function (clear) {
    var x = this.x; x.setTransform(this.d, 0, 0, this.d, 0, 0);
    if (clear === 'none') x.clearRect(0, 0, this.w, this.h); else { x.fillStyle = clear || P.bg; x.fillRect(0, 0, this.w, this.h); }
    return x;
  };
  Surface.prototype.snap = function (v) { return Math.round(v * this.d) / this.d; };
  Surface.prototype.hl = function (y, x0, x1, col, th) { var x = this.x, t = (th || 1) / this.d; x.fillStyle = col; x.fillRect(x0, this.snap(y), x1 - x0, t); };
  Surface.prototype.vl = function (xp, y0, y1, col, th) { var x = this.x, t = (th || 1) / this.d; x.fillStyle = col; x.fillRect(this.snap(xp), y0, t, y1 - y0); };
  Surface.prototype.dash = function (y, x0, x1, col, on, off, th) { var x = this.x, t = (th || 1) / this.d, yy = this.snap(y); x.fillStyle = col; for (var a = x0; a < x1; a += on + off) x.fillRect(a, yy, Math.min(on, x1 - a), t); };
  Surface.prototype.vdash = function (xp, y0, y1, col, on, off) { var x = this.x, t = 1 / this.d, xx = this.snap(xp); x.fillStyle = col; for (var a = y0; a < y1; a += on + off) x.fillRect(xx, a, t, Math.min(on, y1 - a)); };

  function niceStep(raw) { var p = Math.pow(10, Math.floor(Math.log10(raw))), m = raw / p; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p; }
  function tag(s, y, text, bg, fg, x0) {
    var x = s.x, w = s.w - x0, h = 17; y = Math.max(h / 2, Math.min(s.h - h / 2 - 22, y));
    x.fillStyle = bg; x.beginPath();
    if (x.roundRect) x.roundRect(x0 + 1, y - h / 2, w - 3, h, 3); else x.rect(x0 + 1, y - h / 2, w - 3, h);
    x.fill(); x.fillStyle = fg; x.textBaseline = 'middle'; x.textAlign = 'left'; x.fillText(text, x0 + 6, y + 0.5);
  }

  // ================================================================== THE CHART VIEW (main chart + the phone's footprint panel)
  function Chart(surf, over, o) {
    this.s = surf; this.o = over; this.opt = o; this.sp = o.sp || 9; this.spAuto = true; this.off = 0; this.yAuto = true; this.yLo = 0; this.yHi = 1; this.hover = null;
    this.drag = null; this.ptr = {}; this.L = {};
    if (over) this.bind(over.c);
  }
  Chart.prototype.layout = function () {
    var s = this.s, o = this.opt, aw = s.w < 520 ? 72 : 76, th = o.timeH == null ? 22 : o.timeH;
    var pw = s.w - aw, ph = s.h - th, vh = o.vol ? Math.round(ph * (s.h < 420 ? 0.16 : 0.14)) : 0;
    var pad = o.pad == null ? 3 : o.pad; if (o.prof && S.tog.prof) pad = Math.max(pad, Math.ceil(this.profW(pw) / this.sp) + 1.5);
    this.L = { aw: aw, pw: pw, ph: ph, th: th, top: 4, mh: ph - vh - (vh ? 6 : 0) - 4, vt: ph - vh, vh: vh, pad: pad };
    return this.L;
  };
  Chart.prototype.profW = function (pw) { return Math.min(this.s.w < 520 ? 70 : 150, pw * (this.s.w < 520 ? 0.17 : 0.13)); };
  Chart.prototype.xOf = function (i, n) { var L = this.L; return L.pw - L.pad * this.sp - (n - 1 - i + this.off) * this.sp - this.sp / 2; };
  Chart.prototype.iAt = function (x, n) { var L = this.L; return n - 1 + this.off - (L.pw - L.pad * this.sp - this.sp / 2 - x) / this.sp; };
  Chart.prototype.yOf = function (p) { var L = this.L; return L.top + (this.yHi - p) / (this.yHi - this.yLo) * L.mh; };
  Chart.prototype.pAt = function (y) { var L = this.L; return this.yHi - (y - L.top) / L.mh * (this.yHi - this.yLo); };
  Chart.prototype.range = function (V) {
    var n = V.length, a = Math.max(0, Math.floor(this.iAt(0, n)) - 1), b = Math.min(n - 1, Math.ceil(this.iAt(this.L.pw, n)) + 1);
    return [a, b];
  };
  Chart.prototype.fitY = function (V, a, b) {
    if (!this.yAuto) return;
    var lo = Infinity, hi = -Infinity, o = this.opt;
    for (var i = a; i <= b; i++) { var bar = V[i]; if (!bar) continue; if (bar.l < lo) lo = bar.l; if (bar.h > hi) hi = bar.h; }
    var cells = Math.max(10, Math.floor(this.L.mh / (o.focus ? 15 : 13))), fpz = o.focus || (S.tog.fp && this.sp >= 62);
    if (fpz && S.last != null && (hi - lo) / S.bucket > cells) {   // footprint zoom: a price window of readable cells around the action (drag to scroll)
      var half = cells * S.bucket / 2, lb = V[V.length - 1], anchor = b >= V.length - 1 ? Math.max(S.last - half * 0.6, Math.min(S.last + half * 0.6, (lb.h + lb.l) / 2)) : (lo + hi) / 2, mid = this.fx == null ? anchor : this.fx;
      if (!this.fxUser && (anchor > mid + half * 0.7 || anchor < mid - half * 0.7)) mid = anchor;
      this.fx = mid; lo = mid - half; hi = mid + half;
    } else if (!o.focus) { this.fx = null; this.fxUser = false; }
    if (!isFinite(lo)) { lo = (S.last || 100) - 10; hi = (S.last || 100) + 10; }
    var pad = this.fx != null && fpz ? 0 : (hi - lo) * 0.07 + S.tick * 4;
    this.yLo = lo - pad; this.yHi = hi + pad;
  };

  Chart.prototype.draw = function () {
    var s = this.s; if (!s.fit()) return;
    if (this.spAuto && this.opt.auto && !this.off) this.sp = this.opt.sp0();   // until the owner zooms: the bars fill the width (lead 12-20)
    var x = s.begin(), L = this.layout(), V = S.V, n = V.length, o = this.opt;
    if (!n) { x.fillStyle = P.dim; x.font = P.font(12); x.textAlign = 'center'; x.fillText(S.mode === 'loading' ? 'Loading the order flow…' : 'No bars to show', s.w / 2, s.h / 2); return; }
    var rg = this.range(V), a = rg[0], b = rg[1]; this.fitY(V, a, b);
    var sp = this.sp, bk = S.bucket, cellH = bk * L.mh / (this.yHi - this.yLo), self = this;
    var fpOn = S.tog.fp && sp >= (o.focus ? 8 : 16), nums = fpOn && sp >= 62 && cellH >= 9.5;
    x.save(); x.beginPath(); x.rect(0, 0, L.pw, L.top + L.mh + 2); x.clip();

    // grid
    var pStep = niceStep((this.yHi - this.yLo) / Math.max(2, L.mh / 64)), p0 = Math.ceil(this.yLo / pStep) * pStep;
    for (var p = p0; p <= this.yHi; p += pStep) s.hl(this.yOf(p), 0, L.pw, P.grid);
    var mins = S.tf, cand = [5, 15, 30, 60, 120, 240, 480], tStep = 60;
    for (var ci = 0; ci < cand.length; ci++) if (cand[ci] >= mins && cand[ci] / mins * sp >= 84) { tStep = cand[ci]; break; }
    for (var i = a; i <= b; i++) { var bt = V[i].t; if (Math.round(bt / 60) % tStep === 0) s.vl(this.xOf(i, n), 0, L.ph, P.grid); }

    var maxCell = 1, maxAbsD = 1;
    for (i = a; i <= b; i++) { var cs = V[i].cells; for (var k = 0; k < cs.length; k++) { var cv = cs[k][1] + cs[k][2]; if (cv > maxCell) maxCell = cv; var ad = Math.abs(cs[k][1] - cs[k][2]); if (ad > maxAbsD) maxAbsD = ad; } }

    // heatmap underlay: resting size (live depth) or the traded volume at each price (replay / no depth)
    if (S.tog.heat && o.heat) {
      x.globalAlpha = fpOn ? 0.16 : 0.9;
      if (S.books.length && S.mode === 'live') this.depthHeat(x, V, n);
      else for (i = a; i <= b; i++) {
        var cs2 = V[i].cells, xl = this.xOf(i, n) - sp / 2;
        for (k = 0; k < cs2.length; k++) {
          var f = (cs2[k][1] + cs2[k][2]) / maxCell; if (f < 0.015) continue;
          x.fillStyle = HEAT[Math.min(255, Math.round(Math.sqrt(f) * 255))];
          var y1 = this.yOf(cs2[k][0] + bk), y0 = this.yOf(cs2[k][0]);
          x.fillRect(xl, y1, sp + 0.6, y0 - y1 + 0.6);
        }
      }
      x.globalAlpha = 1;
    }

    // volume profile (right edge of the plot) + VPOC / value area
    var pr = S.prof;
    if (S.tog.prof && o.prof && pr && pr.rows.length) {
      var mw = this.profW(L.pw), rx = L.pw;
      for (k = 0; k < pr.rows.length; k++) {
        var r = pr.rows[k], tv = r[1] + r[2], w = tv / pr.max * mw, yt = this.yOf(r[0] + bk), yb = this.yOf(r[0]);
        if (yb < 0 || yt > L.mh + L.top) continue;
        var inVA = r[0] >= pr.val - 1e-9 && r[0] + bk <= pr.vah + 1e-9, hgt = Math.max(1, yb - yt - (cellH > 3 ? 1 : 0));
        x.fillStyle = rgba(P.ice2, inVA ? 0.24 : 0.1); x.fillRect(rx - w, yt, w, hgt);
        x.fillStyle = rgba(P.ice, inVA ? 0.42 : 0.17); x.fillRect(rx - w, yt, w * (r[1] / Math.max(1, tv)), hgt);
        if (Math.abs(r[0] + bk / 2 - pr.poc) < 1e-9) { x.fillStyle = P.white; x.globalAlpha = 0.7; x.fillRect(rx - w, yt, w, hgt); x.globalAlpha = 1; }
      }
      s.dash(this.yOf(pr.vah), 0, L.pw, P.edge, 6, 5); s.dash(this.yOf(pr.val), 0, L.pw, P.edge, 6, 5);
      s.dash(this.yOf(pr.poc), 0, L.pw, rgba(P.ice, 0.7), 2, 3);
    }

    // VWAP + 1 / 2 sd bands
    if (S.tog.vwap && o.vwap && S.vw.length) {
      var band = function (k2, col, dash) {
        x.beginPath(); var st = false;
        for (var j = a; j <= b; j++) { var q = S.vw[j]; if (!q) { st = false; continue; } var yy = self.yOf(q.vw + k2 * q.sd), xx = self.xOf(j, n); if (!st) { x.moveTo(xx, yy); st = true; } else x.lineTo(xx, yy); }
        x.strokeStyle = col; x.setLineDash(dash || []); x.stroke(); x.setLineDash([]);
      };
      x.beginPath(); var started = false, back = [];
      for (i = a; i <= b; i++) { var q = S.vw[i]; if (!q) continue; var xx = this.xOf(i, n); if (!started) { x.moveTo(xx, this.yOf(q.vw + q.sd)); started = true; } else x.lineTo(xx, this.yOf(q.vw + q.sd)); back.push([xx, this.yOf(q.vw - q.sd)]); }
      for (k = back.length - 1; k >= 0; k--) x.lineTo(back[k][0], back[k][1]);
      if (started) { x.fillStyle = rgba(P.ice, P.light ? 0.06 : 0.045); x.fill(); }
      x.lineWidth = 1; band(2, rgba(P.ice, 0.28), [2, 4]); band(-2, rgba(P.ice, 0.28), [2, 4]); band(1, rgba(P.ice, 0.45), [5, 4]); band(-1, rgba(P.ice, 0.45), [5, 4]);
      x.lineWidth = 1.6; if (!P.light) { x.shadowColor = P.ice; x.shadowBlur = 6; } band(0, P.ice); x.shadowBlur = 0; x.lineWidth = 1;
    }

    // LIT levels + sweep marks
    if (S.tog.lv && o.lv) {
      x.font = P.font(9.5, 600); x.textBaseline = 'middle';
      var boxes = [], legB = 0, le = o.legend;
      if (le && le.textContent) { var lr = le.getBoundingClientRect(), cr = s.c.getBoundingClientRect(); legB = lr.bottom - cr.top + 2; }
      for (k = 0; k < S.levels.length; k++) {
        var lv = S.levels[k], yl = this.yOf(lv.px); if (yl < -2 || yl > L.mh + L.top + 2) continue;
        var col = lv.side === 'high' ? rgba(P.down, 0.7) : rgba(P.up, 0.7);
        s.dash(yl, 0, L.pw, col, 9, 4);
        var lab = lv.k.toUpperCase(), tw = x.measureText(lab).width + 8, ty = Math.max(yl, legB + 7), tx = 4, moved = true;
        while (moved) { moved = false; for (var q = 0; q < boxes.length; q++) { var bx = boxes[q]; if (Math.abs(bx.y - ty) < 14 && tx < bx.x + bx.w + 3 && tx + tw > bx.x - 3) { tx = bx.x + bx.w + 4; moved = true; } } }
        boxes.push({ x: tx, y: ty, w: tw });
        x.fillStyle = P.bg; x.fillRect(tx, ty - 7, tw, 14); x.strokeStyle = col; x.strokeRect(tx + 0.5, ty - 6.5, tw - 1, 13);
        x.fillStyle = col; x.textAlign = 'left'; x.fillText(lab, tx + 4, ty + 0.5);
        if (lv.t) {
          var at = -1; for (i = 0; i < n; i++) if (V[i].hm <= lv.t) at = i;
          if (at >= a && at <= b) { var mx = this.xOf(at, n); x.strokeStyle = P.ice; x.lineWidth = 1.5; x.beginPath(); x.arc(mx, yl, 5, 0, 7); x.stroke(); x.beginPath(); x.moveTo(mx - 3, yl - 3); x.lineTo(mx + 3, yl + 3); x.moveTo(mx + 3, yl - 3); x.lineTo(mx - 3, yl + 3); x.stroke(); x.lineWidth = 1; }
        }
      }
    }

    // candles / footprint
    x.font = P.font(Math.min(11, Math.max(8.5, cellH - 1.5)), 500); x.textBaseline = 'middle';
    for (i = a; i <= b; i++) {
      var B = V[i], cx = this.xOf(i, n), up = B.c >= B.o, cc = up ? P.up : P.down;
      if (fpOn && B.cells.length) {
        var bw = Math.max(2, Math.min(7, sp * 0.1)), xl2 = cx - sp / 2 + 1, xr = cx + sp / 2 - 2, kx = xl2 + bw / 2 + 1, cx0 = xl2 + bw + 4;
        s.vl(kx, this.yOf(B.h), this.yOf(B.l), cc, 1);
        var yo = this.yOf(B.o), yc = this.yOf(B.c); x.fillStyle = cc; x.fillRect(kx - bw / 2, Math.min(yo, yc), bw, Math.max(1, Math.abs(yc - yo)));
        var imb = S.imb[i] || T.imbalances(B.cells, bk), poc = null, pv = -1, midx = (cx0 + xr) / 2;
        for (k = 0; k < B.cells.length; k++) {
          var c = B.cells[k], yT = this.yOf(c[0] + bk), yB = this.yOf(c[0]), hh = Math.max(1, yB - yT - (cellH > 4 ? 1 : 0)), dd = c[1] - c[2];
          if (yB < 0 || yT > L.mh + L.top) continue;
          x.fillStyle = rgba(dd >= 0 ? P.up : P.down, (nums ? 0.07 : 0.14) + 0.55 * Math.min(1, Math.abs(dd) / maxAbsD));
          x.fillRect(cx0, yT, xr - cx0, hh);
          if (c[1] + c[2] > pv) { pv = c[1] + c[2]; poc = [yT, hh]; }
          if (imb.buy[c[0]]) { x.fillStyle = P.up; x.fillRect(xr - 2, yT, 2, hh); }
          if (imb.sell[c[0]]) { x.fillStyle = P.down; x.fillRect(cx0, yT, 2, hh); }
          if (nums) {
            var ym = yT + hh / 2 + 0.5, big = (c[1] + c[2]) / maxCell;
            x.textAlign = 'right'; x.fillStyle = imb.sell[c[0]] ? P.down : big > 0.5 ? P.white : P.text; x.fillText(T.kfmt(c[2]), midx - 4, ym);
            x.textAlign = 'left'; x.fillStyle = imb.buy[c[0]] ? P.up : big > 0.5 ? P.white : P.text; x.fillText(T.kfmt(c[1]), midx + 4, ym);
            x.fillStyle = P.faint; x.textAlign = 'center'; x.fillText('×', midx, ym);
          }
        }
        if (poc) { x.strokeStyle = P.ice; x.lineWidth = 1; x.strokeRect(s.snap(cx0) + 0.5 / s.d, s.snap(poc[0]) + 0.5 / s.d, s.snap(xr - cx0) - 1 / s.d, s.snap(poc[1])); }
        var stacks = imb.buyStacks.concat(imb.sellStacks);
        for (k = 0; k < stacks.length; k++) { var isB = k < imb.buyStacks.length; x.fillStyle = isB ? P.up : P.down; x.fillRect(isB ? xr + 0.5 : cx0 - 2.5, this.yOf(stacks[k][1]), 1.5, this.yOf(stacks[k][0]) - this.yOf(stacks[k][1])); }
        if (B.forming) { x.strokeStyle = rgba(P.ice, 0.5); x.setLineDash([3, 3]); x.strokeRect(cx0 - 1.5, this.yOf(B.h) - 1, xr - cx0 + 3, this.yOf(B.l) - this.yOf(B.h) + 2); x.setLineDash([]); }
      } else {
        var bw2 = Math.max(1, Math.min(sp * 0.72, sp - 1.5)), yo2 = this.yOf(B.o), yc2 = this.yOf(B.c);
        s.vl(cx, this.yOf(B.h), this.yOf(B.l), cc, sp < 4 ? 1 : 1);
        x.fillStyle = cc; x.fillRect(s.snap(cx - bw2 / 2), Math.min(yo2, yc2), Math.max(1 / s.d, s.snap(bw2)), Math.max(1 / s.d, Math.abs(yc2 - yo2)));
      }
    }

    // big prints (the tape's >= 25-lot trades) as bubbles where they traded
    if (o.vol && sp >= 5 && S.tape.length) {
      var tfS = S.tf * 60, thr = Math.max(25, S.tapeMin, bigCut()), bi = n - 1, lastT = Infinity;
      for (var q = S.tape.length - 1, cnt = 0; q >= 0 && cnt < 60; q--) {
        var pz = S.tape[q]; if (pz.z < thr) continue;
        if (pz.t > lastT + 1) bi = n - 1; lastT = pz.t;
        while (bi > 0 && V[bi].t > pz.t) bi--;
        if (bi < a || bi > b) { if (bi < a) break; continue; }
        if (pz.t >= V[bi].t + tfS) continue;
        var bx = this.xOf(bi, n) - sp / 2 + (pz.t - V[bi].t) / tfS * sp, by = this.yOf(pz.px), rr = Math.min(16, 2.5 + Math.sqrt(pz.z) * 0.75);
        x.beginPath(); x.arc(bx, by, rr, 0, 6.2832);
        x.fillStyle = rgba(pz.s > 0 ? P.up : P.down, 0.22); x.fill(); x.strokeStyle = rgba(pz.s > 0 ? P.up : P.down, 0.85); x.lineWidth = 1; x.stroke(); cnt++;
      }
    }

    // the last price line
    if (S.last != null) s.dash(this.yOf(S.last), 0, L.pw, S.lastSide < 0 ? P.down : S.lastSide > 0 ? P.up : P.ice, 2, 2);
    x.restore();

    // volume + delta sub-pane
    if (o.vol && L.vh > 10) {
      x.save(); x.beginPath(); x.rect(0, L.vt - 4, L.pw, L.vh + 4); x.clip();
      s.hl(L.vt - 3, 0, L.pw, P.line);
      var mv = 1; for (i = a; i <= b; i++) mv = Math.max(mv, V[i].v || 0);
      var hasV = mv > 1;
      for (i = a; i <= b; i++) {
        var Bv = V[i]; if (!hasV) break;
        var hv = (Bv.v || 0) / mv * (L.vh - 13), xv = this.xOf(i, n), wv = Math.max(1, sp * 0.72);
        x.fillStyle = rgba(Bv.d >= 0 ? P.up : P.down, 0.5); x.fillRect(s.snap(xv - wv / 2), L.ph - hv, s.snap(wv), hv);
        if (sp >= 40 && Bv.v) { x.font = P.font(9.5, 600); x.textAlign = 'center'; x.fillStyle = Bv.d >= 0 ? P.up : P.down; x.fillText(T.signed(Bv.d), xv, L.vt + 4); }
      }
      x.font = P.font(9.5, 600); x.textAlign = 'left'; x.fillStyle = P.dim; x.fillText(hasV ? 'VOL · Δ' : 'VOL: footprint bars only', 6, L.vt + 4);
      x.restore();
    }


    // ---- price axis
    x.fillStyle = P.panel; x.fillRect(L.pw, 0, L.aw, s.h); s.vl(L.pw, 0, s.h, P.line);
    x.font = P.font(10.5); x.textBaseline = 'middle'; x.textAlign = 'left'; x.fillStyle = P.dim;
    for (p = p0; p <= this.yHi; p += pStep) { var yy2 = this.yOf(p); if (yy2 > 6 && yy2 < L.mh) { s.hl(yy2, L.pw, L.pw + 4, P.line2); x.fillText(T.fmt(p, pStep < 1 ? 2 : pStep < 10 ? 1 : 0).replace(/\.0$/, ''), L.pw + 7, yy2); } }
    x.font = P.font(10, 600);
    var nm = function (y, t, c) { if (y < 8 || y > L.mh) return; x.font = P.font(9, 700); x.textAlign = 'right'; x.fillStyle = c; x.fillText(t, L.pw - 4, y - 7); x.textAlign = 'left'; x.font = P.font(10, 600); };
    var occ = [], tagAt = function (y) {   // the nearest free spot on the axis (tags are 17 px tall)
      for (var t = 0; t < 14; t++) { var hit = null; for (var j = 0; j < occ.length; j++) if (Math.abs(occ[j] - y) < 17.5) { hit = occ[j]; break; } if (hit == null) break; y = y >= hit ? hit + 17.5 : hit - 17.5; }
      occ.push(y); return y;
    };
    var ly = null, left = '';
    if (S.last != null) { ly = this.yOf(S.last); occ.push(ly); left = this.countdown(); if (left && o.vol) occ.push(Math.min(L.mh, ly + 17)); }
    if (S.tog.prof && o.prof && pr && pr.poc != null) { tag(s, tagAt(this.yOf(pr.poc)), T.fmt(pr.poc, 2), P.ice3, P.white, L.pw); nm(this.yOf(pr.poc), 'POC', P.ice); tag(s, tagAt(this.yOf(pr.vah)), T.fmt(pr.vah, 2), rgba(P.edge, 0.95), '#fff', L.pw); nm(this.yOf(pr.vah), 'VAH', P.edge); tag(s, tagAt(this.yOf(pr.val)), T.fmt(pr.val, 2), rgba(P.edge, 0.95), '#fff', L.pw); nm(this.yOf(pr.val), 'VAL', P.edge); }
    var lvw = S.vw.length ? S.vw[S.vw.length - 1] : null;
    if (S.tog.vwap && o.vwap && lvw) { tag(s, tagAt(this.yOf(lvw.vw)), T.fmt(lvw.vw, 2), P.ice2, '#fff', L.pw); nm(this.yOf(lvw.vw), 'VWAP', P.ice); }
    if (ly != null) {
      var lc = S.lastSide < 0 ? P.down : S.lastSide > 0 ? P.up : P.ice2;
      x.font = P.font(11, 650); tag(s, ly, T.fmt(S.last, 2), lc, '#fff', L.pw);
      if (left && o.vol) { x.font = P.font(9.5, 600); tag(s, Math.min(L.mh, ly + 17), left, P.panel2, P.dim, L.pw); }
    }
    // ---- time axis
    x.fillStyle = P.panel; x.fillRect(0, L.ph, L.pw, L.th); s.hl(L.ph, 0, s.w, P.line);
    x.font = P.font(10); x.fillStyle = P.dim; x.textAlign = 'center'; x.textBaseline = 'middle';
    for (i = a; i <= b; i++) { if (Math.round(V[i].t / 60) % tStep === 0) { var tx = this.xOf(i, n); if (tx > 18 && tx < L.pw - 18) x.fillText(V[i].hm, tx, L.ph + L.th / 2 + 1); } }
    this.drawn = { a: a, b: b, nums: nums, fpOn: fpOn };
  };
  Chart.prototype.depthHeat = function (x, V, n) {
    var L = this.L, books = S.books, mx = 1, sp = this.sp, step = S.tick;
    for (var i = 0; i < books.length; i++) { var bk = books[i]; for (var j = 0; j < bk.l.length; j++) if (bk.l[j][1] > mx) mx = bk.l[j][1]; }
    var t0 = V[0].t, tfS = S.tf * 60;
    for (i = 0; i < books.length; i++) {
      var B = books[i], nx = books[i + 1], ia = (B.t - t0) / tfS, ib = nx ? (nx.t - t0) / tfS : ia + 5 / tfS;
      var bi = 0; while (bi < n - 1 && V[bi + 1].t <= B.t) bi++;
      var xa = this.xOf(bi + (B.t - V[bi].t) / tfS, n) - sp / 2, xb = this.xOf(bi + ((nx ? nx.t : B.t + 5) - V[bi].t) / tfS, n) - sp / 2;
      if (xb < 0 || xa > L.pw) continue;
      for (j = 0; j < B.l.length; j++) {
        var f = B.l[j][1] / mx; if (f < 0.02) continue;
        x.fillStyle = HEAT[Math.min(255, Math.round(Math.sqrt(f) * 255))];
        var y1 = this.yOf(B.l[j][0] + step / 2), y0 = this.yOf(B.l[j][0] - step / 2);
        x.fillRect(xa, y1, Math.max(1, xb - xa + 0.5), Math.max(1, y0 - y1));
      }
      void ia; void ib;
    }
  };
  Chart.prototype.countdown = function () {
    var f = S.forming; if (!f) return '';
    var into = S.mode === 'replay' ? S.R.clock : (S.live.t != null ? S.live.t - f.t : null);
    if (into == null) return '';
    var left = Math.max(0, Math.round(300 - into)); return Math.floor(left / 60) + ':' + ('0' + (left % 60)).slice(-2);
  };
  Chart.prototype.drawOver = function () {
    var o = this.o; if (!o || !o.fit()) return; var x = o.begin('none'), L = this.L, V = S.V, n = V.length, h = this.hover;
    this.legend(h);
    if (!h || !n || !L.pw) return;
    var i = Math.round(this.iAt(h.x, n)), cx = this.xOf(Math.max(0, Math.min(n - 1, i)), n);
    o.vdash(h.x > L.pw ? cx : cx, 0, L.ph, rgba(P.text, 0.45), 4, 4);
    if (h.y < L.mh + L.top) {
      o.dash(h.y, 0, L.pw, rgba(P.text, 0.45), 4, 4);
      x.font = P.font(10.5, 650); var pv = Math.round(this.pAt(h.y) / S.tick) * S.tick; tag(o, h.y, T.fmt(pv, 2), P.white, P.bg, L.pw);
    }
    var bar = V[Math.max(0, Math.min(n - 1, i))];
    if (bar) { x.font = P.font(10.5, 600); var lab = S.day + '  ' + bar.hm, tw = x.measureText(lab).width + 12; x.fillStyle = P.white; x.fillRect(Math.max(0, Math.min(L.pw - tw, cx - tw / 2)), L.ph + 2, tw, L.th - 4); x.fillStyle = P.bg; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(lab, Math.max(tw / 2, Math.min(L.pw - tw / 2, cx)), L.ph + L.th / 2 + 1); }
  };
  Chart.prototype.legend = function (h) {
    var el = this.opt.legend; if (!el) return; var V = S.V, n = V.length; if (!n) { el.textContent = ''; return; }
    var i = h ? Math.max(0, Math.min(n - 1, Math.round(this.iAt(h.x, n)))) : n - 1, B = V[i], q = S.vw[i];
    var key = [i, B.c, B.v, S.tf, S.mode, S.books.length > 0, phone(), S.tog.heat, S.tog.vwap].join('|'); if (key === this.lk) return; this.lk = key;
    while (el.firstChild) el.removeChild(el.firstChild);
    var add = function (txt, cls) { var sp = document.createElement('span'); if (cls) sp.className = cls; sp.textContent = txt; el.appendChild(sp); return sp; };
    var b0 = add('', ''); var bb = document.createElement('b'); bb.textContent = 'NQ1! · ' + (S.tf === 60 ? '1h' : S.tf + 'm'); b0.appendChild(bb);
    var dir = B.c >= B.o ? 'u' : 'd';
    if (!phone()) { add('O ' + T.fmt(B.o), dir); add('H ' + T.fmt(B.h), dir); add('L ' + T.fmt(B.l), dir); } add('C ' + T.fmt(B.c), dir);
    if (B.v) { add('V ' + T.kfmt(B.v)); add('Δ ' + T.signed(B.d), B.d >= 0 ? 'u' : 'd'); }
    if (q && S.tog.vwap && !phone()) add('VWAP ' + T.fmt(q.vw), 'i');
    if (S.tog.heat && this.opt.heat && !phone()) add(S.books.length && S.mode === 'live' ? 'Heat: resting size' : 'Heat: traded volume');
  };
  Chart.prototype.bind = function (c) {
    var self = this;
    var pos = function (e) { var r = c.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    c.addEventListener('pointerdown', function (e) {
      var p = pos(e); self.ptr[e.pointerId] = p; try { c.setPointerCapture(e.pointerId); } catch (_) { /* old browser */ }
      var ids = Object.keys(self.ptr);
      if (ids.length === 2) { var A = self.ptr[ids[0]], Z = self.ptr[ids[1]]; self.drag = { pinch: Math.abs(A.x - Z.x) || 1, sp: self.sp, mid: (A.x + Z.x) / 2 }; return; }
      self.drag = { x: p.x, y: p.y, off: self.off, lo: self.yLo, hi: self.yHi, axis: p.x > self.L.pw, moved: false, touch: e.pointerType !== 'mouse' };
    });
    c.addEventListener('pointermove', function (e) {
      var p = pos(e); if (self.ptr[e.pointerId]) self.ptr[e.pointerId] = p;
      var d = self.drag, n = S.V.length;
      if (d && d.pinch) {
        var ids = Object.keys(self.ptr); if (ids.length < 2) return;
        var A = self.ptr[ids[0]], Z = self.ptr[ids[1]], f = (Math.abs(A.x - Z.x) || 1) / d.pinch;
        self.zoomAt(d.mid, d.sp * f / self.sp); return;
      }
      if (d) {
        var dx = p.x - d.x, dy = p.y - d.y; if (Math.abs(dx) + Math.abs(dy) > 4) d.moved = true;
        if (d.axis) { var f2 = Math.exp(dy * 0.006), mid = (d.lo + d.hi) / 2, half = (d.hi - d.lo) / 2 * f2; self.yAuto = false; self.yLo = mid - half; self.yHi = mid + half; }
        else {
          self.off = Math.max(-(n - 3), Math.min(self.L.pw / self.sp * 0.7, d.off - dx / self.sp));
          if (!self.opt.focus && Math.abs(dy) > 14 && !d.touch) { self.yAuto = false; }
          if (!self.yAuto || self.opt.focus || self.fx != null) { var pp = (d.hi - d.lo) / self.L.mh * dy; self.yLo = d.lo + pp; self.yHi = d.hi + pp; if (self.fx != null) { self.fx = (self.yLo + self.yHi) / 2; if (Math.abs(dy) > 6) self.fxUser = true; } }
        }
        if (d.touch) self.hover = null; else self.hover = p;
        self.s.dirty = true; if (self.o) self.o.dirty = true; syncFlow(); return;
      }
      if (e.pointerType === 'mouse') { self.hover = p; if (self.o) self.o.dirty = true; syncFlow(); }
    });
    var up = function (e) {
      var d = self.drag; delete self.ptr[e.pointerId];
      if (d && !d.pinch && !d.moved && d.touch) { self.hover = self.hover ? null : pos(e); if (self.o) self.o.dirty = true; syncFlow(); }
      if (!Object.keys(self.ptr).length) self.drag = null;
    };
    c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up);
    c.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse' && !self.drag) { self.hover = null; if (self.o) self.o.dirty = true; syncFlow(); } });
    c.addEventListener('wheel', function (e) {
      e.preventDefault(); var p = pos(e);
      if (Math.abs(e.deltaX) > Math.abs(e.deltaY) || e.shiftKey) { var n = S.V.length; self.off = Math.max(-(n - 3), Math.min(self.L.pw / self.sp * 0.7, self.off + (e.deltaX || e.deltaY) / self.sp)); }
      else if (p.x > self.L.pw) { var f = Math.exp(e.deltaY * 0.0015), mid = (self.yLo + self.yHi) / 2, half = (self.yHi - self.yLo) / 2 * f; self.yAuto = false; self.yLo = mid - half; self.yHi = mid + half; }
      else self.zoomAt(p.x, Math.exp(-e.deltaY * 0.0016));
      self.s.dirty = true; if (self.o) self.o.dirty = true; syncFlow();
    }, { passive: false });
    c.addEventListener('dblclick', function () { self.reset(); });
  };
  Chart.prototype.zoomAt = function (xp, f) {
    var n = S.V.length, i = this.iAt(xp, n), sp = Math.max(this.opt.minSp || 1.6, Math.min(this.opt.maxSp || 180, this.sp * f));
    this.sp = sp; this.spAuto = false; var L = this.L; this.off = (L.pw - L.pad * sp - sp / 2 - xp) / sp - (n - 1 - i);
    this.off = Math.max(-(n - 3), Math.min(L.pw / sp * 0.7, this.off));
    this.s.dirty = true; if (this.o) this.o.dirty = true; syncFlow();
  };
  Chart.prototype.reset = function () { this.sp = this.opt.sp0(); this.spAuto = true; this.off = 0; this.yAuto = true; this.fx = null; this.fxUser = false; this.s.dirty = true; if (this.o) this.o.dirty = true; syncFlow(); };

  var cutAt = 0, cutV = 25;
  /** the 98th percentile of the recent print sizes (recomputed at most twice a second) */
  function bigCut() {
    var now = performance.now(); if (now - cutAt < 500) return cutV; cutAt = now;
    var z = S.tape.slice(-1500).map(function (p) { return p.z; }).sort(function (a, b) { return a - b; });
    cutV = z.length ? z[Math.floor(z.length * 0.98)] : 25; return cutV;
  }

  // ================================================================== DELTA + CVD pane (shares the main chart's time axis)
  function drawFlow(s) {
    if (!s.fit()) return; var x = s.begin(), V = S.V, n = V.length, M = main; if (!n || !M.L.pw) return;
    var aw = M.L.aw, pw = s.w - aw, H = s.h - 4, cvdH = Math.round(H * 0.6), dTop = cvdH + 8, dH = H - dTop;
    var rg = M.range(V), a = rg[0], b = rg[1], cv = S.cvd, lo = Infinity, hi = -Infinity, md = 1;
    for (var i = a; i <= b; i++) { if (cv[i] == null) continue; lo = Math.min(lo, cv[i]); hi = Math.max(hi, cv[i]); md = Math.max(md, Math.abs(V[i].d || 0)); }
    if (!isFinite(lo)) { x.fillStyle = P.dim; x.font = P.font(11); x.textAlign = 'center'; x.fillText('Delta needs footprint bars', s.w / 2, s.h / 2); return; }
    if (hi - lo < 10) { hi += 5; lo -= 5; }
    var pad = (hi - lo) * 0.1; lo -= pad; hi += pad;
    var yOf = function (v) { return 6 + (hi - v) / (hi - lo) * (cvdH - 6); }, xOf = function (j) { return M.L.pw - M.L.pad * M.sp - (n - 1 - j + M.off) * M.sp - M.sp / 2; };
    x.save(); x.beginPath(); x.rect(0, 0, pw, s.h); x.clip();
    var st = niceStep((hi - lo) / 3);
    for (var g = Math.ceil(lo / st) * st; g <= hi; g += st) s.hl(yOf(g), 0, pw, P.grid);
    if (lo < 0 && hi > 0) s.dash(yOf(0), 0, pw, rgba(P.text, 0.25), 3, 3);
    // CVD area
    var grd = x.createLinearGradient(0, 6, 0, cvdH); grd.addColorStop(0, rgba(P.ice, 0.28)); grd.addColorStop(1, rgba(P.ice, 0));
    x.beginPath(); var first = null, lastX = 0;
    for (i = a; i <= b; i++) { if (cv[i] == null) continue; var xx = xOf(i), yy = yOf(cv[i]); if (first == null) { first = xx; x.moveTo(xx, yy); } else x.lineTo(xx, yy); lastX = xx; }
    if (first != null) { var path = new Path2D(); void path; x.lineTo(lastX, cvdH); x.lineTo(first, cvdH); x.closePath(); x.fillStyle = grd; x.fill(); }
    x.beginPath(); first = null;
    for (i = a; i <= b; i++) { if (cv[i] == null) continue; if (first == null) { first = 1; x.moveTo(xOf(i), yOf(cv[i])); } else x.lineTo(xOf(i), yOf(cv[i])); }
    x.strokeStyle = P.ice; x.lineWidth = 1.5; x.stroke(); x.lineWidth = 1;
    // delta bars
    s.hl(dTop - 4, 0, pw, P.line);
    var z0 = dTop + dH / 2; s.hl(z0, 0, pw, rgba(P.text, 0.18));
    for (i = a; i <= b; i++) {
      var d = V[i].d || 0, hh = d / md * (dH / 2 - 1), xv = xOf(i), wv = Math.max(1, M.sp * 0.7);
      x.fillStyle = d >= 0 ? P.up : P.down; x.globalAlpha = V[i].forming ? 0.55 : 0.85;
      x.fillRect(s.snap(xv - wv / 2), d >= 0 ? z0 - hh : z0, s.snap(wv), Math.max(1 / s.d, Math.abs(hh)));
    }
    x.globalAlpha = 1;
    if (M.hover) s.vdash(xOf(Math.max(0, Math.min(n - 1, Math.round(M.iAt(M.hover.x, n))))), 0, s.h, rgba(P.text, 0.4), 4, 4);
    x.restore();
    x.fillStyle = P.panel; x.fillRect(pw, 0, aw, s.h); s.vl(pw, 0, s.h, P.line);
    x.font = P.font(10); x.fillStyle = P.dim; x.textAlign = 'left'; x.textBaseline = 'middle';
    for (g = Math.ceil(lo / st) * st; g <= hi; g += st) { var yg = yOf(g); if (yg > 8 && yg < cvdH - 4) x.fillText(T.signed(g), pw + 7, yg); }
    var lc = cv[cv.length - 1]; x.font = P.font(10.5, 650); if (lc != null) tag(s, Math.max(10, Math.min(cvdH - 10, yOf(lc))), T.signed(lc), P.ice2, '#fff', pw);
    x.font = P.font(9.5, 600); x.fillStyle = P.dim; x.fillText('CVD', 8, 12); x.fillText('Δ PER BAR', 8, dTop + 6);
    var sub = $('cvdSub'); if (sub && lc != null) { var hv = M.hover ? Math.max(0, Math.min(n - 1, Math.round(M.iAt(M.hover.x, n)))) : n - 1; sub.textContent = V[hv].hm + '  Δ ' + T.signed(V[hv].d || 0) + '  CVD ' + T.signed(cv[hv] || 0); }
  }

  // ================================================================== DOM ladder
  var domOff = 0, domCenter = null, flashes = {};
  function drawDom(s) {
    if (!s.fit()) return; var x = s.begin(P.panel), w = s.w, h = s.h;
    if (S.last == null) { x.fillStyle = P.dim; x.font = P.font(11); x.textAlign = 'center'; x.fillText('Waiting for prices…', w / 2, h / 2); return; }
    var book = S.mode === 'live' && S.book, step = book ? S.tick : S.bucket, rh = w < 380 ? 20 : 18, rows = Math.floor((h - 22) / rh);
    var lastRow = Math.floor(S.last / step + 1e-9) * step;
    if (domCenter == null || Math.abs((lastRow - domCenter) / step) > rows * 0.32) domCenter = lastRow;
    var top = domCenter + (Math.floor(rows / 2) + domOff) * step;
    // columns
    var cols = book ? [['SOLD', 0.17], ['BID', 0.15], ['PRICE', 0.22], ['ASK', 0.15], ['BOUGHT', 0.17], ['VOL', 0.14]] : [['SOLD', 0.24], ['PRICE', 0.26], ['BOUGHT', 0.24], ['VOL', 0.26]];
    var X = [], acc = 0; cols.forEach(function (c) { X.push([acc * w, c[1] * w]); acc += c[1]; });
    var col = function (name) { for (var q = 0; q < cols.length; q++) if (cols[q][0] === name) return X[q]; return null; };
    x.fillStyle = P.panel2; x.fillRect(0, 0, w, 20); s.hl(20, 0, w, P.line);
    x.font = P.font(9, 650); x.fillStyle = P.dim; x.textBaseline = 'middle'; x.textAlign = 'center';
    cols.forEach(function (c, q) { x.fillText(c[0], X[q][0] + X[q][1] / 2, 10.5); });
    // traded volume per row (session) + this bar
    var tv = {}, bar = {}, mx = 1, bmx = 1, key = function (p) { return (Math.round(p / step) * step).toFixed(2); };
    if (step === S.bucket && S.prof) S.prof.rows.forEach(function (r) { tv[key(r[0])] = [r[2], r[1]]; });
    else Object.keys(S.tickVol).forEach(function (k) { tv[k] = S.tickVol[k]; });
    if (S.forming) S.forming.cells.forEach(function (r) { if (step === S.bucket) bar[key(r[0])] = r[1] - r[2]; });
    var vis = [], sizes = [];
    for (var r = 0; r < rows; r++) { var pr = top - r * step, t = tv[key(pr)]; if (t) { mx = Math.max(mx, t[0], t[1]); sizes.push(t[0] + t[1]); } vis.push(pr); }
    var avg = sizes.length ? sizes.reduce(function (a2, b2) { return a2 + b2; }, 0) / sizes.length : 1;
    var bk = {}, bmed = 1;
    if (book) { var all = []; book.bids.forEach(function (q) { bk[key(q[0])] = [q[1], 0]; all.push(q[1]); }); book.asks.forEach(function (q) { var e = bk[key(q[0])] || (bk[key(q[0])] = [0, 0]); e[1] = q[1]; all.push(q[1]); }); all.sort(function (a3, b3) { return a3 - b3; }); bmed = all.length ? Math.max(1, all[all.length >> 1]) : 1; bmx = all.length ? all[all.length - 1] : 1; }
    Object.keys(bar).forEach(function (k) { bmx = Math.max(bmx, Math.abs(bar[k])); });
    var now = performance.now(), anyFlash = false;
    x.font = P.font(w < 380 ? 11 : 10.5, 500);
    for (r = 0; r < rows; r++) {
      var p = vis[r], y = 22 + r * rh, kk = key(p), T0 = tv[kk] || [0, 0], isLast = Math.abs(p - lastRow) < 1e-9;
      if (r % 2) { x.fillStyle = rgba(P.text, 0.018); x.fillRect(0, y, w, rh); }
      if (S.prof && step === S.bucket && p >= S.prof.val - 1e-9 && p + step <= S.prof.vah + 1e-9) { var cp = col('PRICE'); x.fillStyle = rgba(P.edge, 0.08); x.fillRect(cp[0], y, cp[1], rh); }
      if (isLast) { x.fillStyle = rgba(P.ice, 0.13); x.fillRect(0, y, w, rh); s.hl(y, 0, w, rgba(P.ice, 0.6)); s.hl(y + rh - 1, 0, w, rgba(P.ice, 0.6)); }
      var fl = flashes[kk];
      if (fl && now - fl.at < 420 && !REDUCED) { anyFlash = true; var al = 0.5 * (1 - (now - fl.at) / 420), cc = col(fl.s > 0 ? 'BOUGHT' : 'SOLD'); x.fillStyle = rgba(fl.s > 0 ? P.up : P.down, al); x.fillRect(cc[0], y, cc[1], rh); }
      var ym = y + rh / 2 + 0.5;
      // sold / bought bars + numbers
      [['SOLD', T0[0], P.down, -1], ['BOUGHT', T0[1], P.up, 1]].forEach(function (z) {
        var c = col(z[0]); if (!z[1]) return; var bw = z[1] / mx * (c[1] - 6);
        x.fillStyle = rgba(z[2], 0.2); x.fillRect(z[3] < 0 ? c[0] + c[1] - 3 - bw : c[0] + 3, y + 3, bw, rh - 6);
        var bigR = z[1] >= avg * 1.1 && z[1] / mx > 0.55;
        x.fillStyle = bigR ? P.white : z[2]; x.font = P.font(w < 380 ? 11 : 10.5, bigR ? 700 : 500);
        x.textAlign = z[3] < 0 ? 'right' : 'left'; x.fillText(T.kfmt(z[1]), z[3] < 0 ? c[0] + c[1] - 6 : c[0] + 6, ym);
      });
      if (book) {
        var e = bk[kk];
        [['BID', e && e[0], P.up], ['ASK', e && e[1], P.down]].forEach(function (z) {
          var c = col(z[0]); if (!z[1]) return; var big = z[1] >= bmed * 3;
          x.fillStyle = rgba(z[2], big ? 0.38 : 0.12 + 0.2 * Math.min(1, z[1] / bmx)); x.fillRect(c[0] + 1, y + 1, c[1] - 2, rh - 2);
          if (big) { x.strokeStyle = z[2]; x.strokeRect(c[0] + 1.5, y + 1.5, c[1] - 3, rh - 3); }
          x.fillStyle = big ? P.white : P.text; x.font = P.font(10.5, big ? 700 : 500); x.textAlign = 'center'; x.fillText(String(z[1]), c[0] + c[1] / 2, ym);
        });
      }
      var pc = col('PRICE'); x.textAlign = 'center'; x.font = P.font(w < 380 ? 11.5 : 11, isLast ? 700 : 500);
      x.fillStyle = isLast ? P.white : (S.prof && Math.abs(p + step / 2 - S.prof.poc) < 1e-9) ? P.ice : P.text;
      x.fillText(T.fmt(p, 2), pc[0] + pc[1] / 2, ym);
      var vc = col('VOL'), tot = T0[0] + T0[1];
      if (tot) { var vw = tot / (mx * 2) * (vc[1] - 8); x.fillStyle = rgba(P.ice2, 0.55); x.fillRect(vc[0] + 4, y + 4, Math.max(1, vw), rh - 8); }
      var bd = bar[kk]; if (bd) { x.fillStyle = bd > 0 ? P.up : P.down; x.font = P.font(9, 600); x.textAlign = 'right'; x.fillText(T.signed(bd), vc[0] + vc[1] - 4, ym); }
    }
    X.slice(1).forEach(function (c) { s.vl(c[0], 20, h, P.line); });
    s.dirty = anyFlash;
  }

  // ================================================================== TAPE
  var tapeOff = 0;
  function drawTape(s) {
    if (!s.fit()) return; var x = s.begin(P.panel), w = s.w, h = s.h, rh = w < 380 ? 19 : 17, rows = Math.ceil(h / rh);
    var list = [], mn = S.tapeMin;
    for (var i = S.tape.length - 1 - tapeOff; i >= 0 && list.length < rows; i--) if (S.tape[i].z >= mn) list.push(S.tape[i]);
    if (!list.length) { x.fillStyle = P.dim; x.font = P.font(11); x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(S.live.tapeOff && S.mode === 'live' ? 'Live prints need the PC tape route' : 'Waiting for prints…', w / 2, h / 2); return; }
    var big = Math.max(20, mn * 3), c1 = w * 0.04, c2 = w * 0.42, c3 = w * 0.72, c4 = w * 0.96;
    x.textBaseline = 'middle';
    for (var r = 0; r < list.length; r++) {
      var p = list[r], y = r * rh, ym = y + rh / 2 + 0.5, isBig = p.z >= big, col = p.s > 0 ? P.up : P.down;
      if (isBig) { x.fillStyle = rgba(col, 0.2); x.fillRect(0, y, w, rh); x.fillStyle = col; x.fillRect(0, y, 2, rh); }
      else if (r % 2) { x.fillStyle = rgba(P.text, 0.02); x.fillRect(0, y, w, rh); }
      if (r === 0 && !REDUCED && S.mode !== 'loading') { x.fillStyle = rgba(P.ice, 0.06); x.fillRect(0, y, w, rh); }
      x.font = P.font(w < 380 ? 11 : 10.5, 500); x.fillStyle = P.dim; x.textAlign = 'left'; x.fillText(T.hmsOf(p.t), c1, ym);
      x.fillStyle = isBig ? P.white : col; x.font = P.font(w < 380 ? 11 : 10.5, isBig ? 700 : 500); x.textAlign = 'right'; x.fillText(T.fmt(p.px, 2), c3 - 6, ym);
      x.fillText(String(p.z), c4 - 14, ym);
      x.fillStyle = col; x.font = P.font(9, 700); x.fillText(p.s > 0 ? 'B' : 'S', c4, ym);
      void c2;
    }
    var sub = $('p-tape').querySelector('.tq-ph h2'); void sub;
  }

  // ================================================================== small canvases (regime ATR, recorded days)
  function spark(c, vals, opt) {
    var s = new Surface(c); if (!s.fit()) return; var x = s.begin(P.panel), w = s.w, h = s.h; opt = opt || {};
    if (opt.bars) {
      var mx = 1; opt.bars.forEach(function (v) { mx = Math.max(mx, Math.abs(v)); }); var bw = w / opt.bars.length;
      opt.bars.forEach(function (v, i) { var hh = Math.abs(v) / mx * (h / 2 - 2); x.fillStyle = rgba(v >= 0 ? P.up : P.down, 0.7); x.fillRect(i * bw + 1, v >= 0 ? h / 2 - hh : h / 2, Math.max(1, bw - 2), Math.max(1, hh)); });
    }
    if (vals && vals.length > 1) {
      var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals); if (hi - lo < 1e-9) hi = lo + 1;
      x.beginPath(); vals.forEach(function (v, i) { var xx = i / (vals.length - 1) * (w - 2) + 1, yy = 3 + (hi - v) / (hi - lo) * (h - 6); if (i) x.lineTo(xx, yy); else x.moveTo(xx, yy); });
      x.strokeStyle = P.ice; x.lineWidth = 1.4; x.stroke(); x.lineWidth = 1;
      if (opt.ref != null) { var yr = 3 + (hi - opt.ref) / (hi - lo) * (h - 6); if (yr > 0 && yr < h) s.dash(yr, 0, w, P.edge, 3, 3); }
    }
  }

  // ================================================================== derived numbers
  function derive() {
    var bars = S.done.slice(); if (S.forming) bars.push(S.forming);
    S.V = S.tf === 5 ? bars : T.aggregate(bars, S.tf);
    if (S.forming && S.V.length) S.V[S.V.length - 1].forming = true;
    S.vw = T.vwap(S.V, S.bucket); S.cvd = T.cvd(S.V);
    S.prof = T.profile(bars, S.bucket);
    S.imb = S.V.map(function (b) { return b.cells.length ? T.imbalances(b.cells, S.bucket) : null; });
    S.needDerived = false; S.derivedAt = performance.now(); window.__tq.ver++;
    dirtyAll();
  }
  function dirtyAll() { [mainS, overS, fpS, fpO, domS, tapeS, flowS].forEach(function (s) { if (s) s.dirty = true; }); }

  // ================================================================== REPLAY: the last recorded session, rebuilt print by print
  function replayStart(hm) {
    var R = S.R, n = S.rec.length; if (!n) return;
    var i = 0; while (i < n - 1 && S.rec[i].hm < hm) i++;
    replaySeek(i * 300 + 1);
  }
  function replaySeek(sec) {
    var R = S.R, n = S.rec.length; sec = Math.max(0, Math.min(n * 300 - 1, sec));
    R.i = Math.floor(sec / 300); R.clock = sec - R.i * 300;
    R.prints = T.rebuild(S.rec[R.i], R.i * 7919 + 13, S.tick, S.bucket);
    R.k = 0; while (R.k < R.prints.length && R.prints[R.k].f * 300 <= R.clock) R.k++;
    S.done = S.rec.slice(0, R.i);
    // the tape: the end of the previous bar + this bar so far
    S.tape = [];
    if (R.i > 0) { var pb = S.rec[R.i - 1], pp = T.rebuild(pb, (R.i - 1) * 7919 + 13, S.tick, S.bucket); pp.slice(-400).forEach(function (q) { S.tape.push({ t: pb.t + q.f * 300, px: q.px, z: q.z, s: q.s }); }); }
    var cb = S.rec[R.i]; R.prints.slice(0, R.k).forEach(function (q) { S.tape.push({ t: cb.t + q.f * 300, px: q.px, z: q.z, s: q.s }); });
    S.forming = T.partial(cb, R.prints, Math.max(1, R.k), S.bucket);
    var lp = S.tape[S.tape.length - 1]; S.last = lp ? lp.px : cb.o; S.lastSide = lp ? lp.s : 0;
    S.asofT = cb.t + R.clock; S.needDerived = true; tapeOff = 0;
  }
  function replayStep(dt) {
    var R = S.R; if (!R.playing || !S.rec.length) return false;
    if (R.hold > 0) { R.hold -= dt; if (R.hold <= 0) replayStart('09:45'); return true; }
    R.clock += dt * R.speed;
    var cb = S.rec[R.i], moved = false;
    while (R.k < R.prints.length && R.prints[R.k].f * 300 <= R.clock) {
      var q = R.prints[R.k++]; S.tape.push({ t: cb.t + q.f * 300, px: q.px, z: q.z, s: q.s }); S.last = q.px; S.lastSide = q.s; moved = true;
      flashes[(Math.round(q.px / S.bucket - 0.5 + 1e-9) * S.bucket).toFixed(2)] = { at: performance.now(), s: q.s };
    }
    if (S.tape.length > 3000) S.tape.splice(0, S.tape.length - 2000);
    if (R.clock >= 300) {
      S.done.push(cb); R.i++; R.clock -= 300;
      if (R.i >= S.rec.length) { R.i = S.rec.length - 1; R.clock = 299.9; S.done.pop(); R.hold = 4; S.forming = cb; S.needDerived = true; return true; }
      R.prints = T.rebuild(S.rec[R.i], R.i * 7919 + 13, S.tick, S.bucket); R.k = 0; cb = S.rec[R.i]; moved = true;
      if (main.off < -0.5) main.off -= S.tf === 5 ? 1 : 0;
    }
    if (moved) { S.forming = T.partial(cb, R.prints, Math.max(1, R.k), S.bucket); S.needDerived = true; }
    S.asofT = cb.t + R.clock;
    return moved;
  }

  // ================================================================== LIVE: the PC's private link (same origin)
  function etWall(sec) {
    try {
      var f = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
      var o = {}; f.formatToParts(new Date(sec * 1000)).forEach(function (p) { o[p.type] = p.value; });
      return Date.UTC(+o.year, +o.month - 1, +o.day, +o.hour % 24, +o.minute, +o.second) / 1000;
    } catch (e) { return sec - 5 * 3600; }
  }
  function getJSON(url, ms) {
    var ac = typeof AbortController === 'function' ? new AbortController() : null, tm = ac ? setTimeout(function () { ac.abort(); }, ms || 6000) : 0;
    return fetch(url, Object.assign({ cache: 'no-store', credentials: 'same-origin' }, ac ? { signal: ac.signal } : {}))
      .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
      .finally(function () { clearTimeout(tm); });
  }
  function liveState() {
    if (document.hidden) return Promise.resolve();
    return getJSON('/api/live/state', 3000).then(function (j) {
      var rows = (j && Array.isArray(j.bars) ? j.bars : []).map(function (r) { return r && [etWall(+r.time), +r.open, +r.high, +r.low, +r.close]; }).filter(Boolean);
      var st = (j && j.state) || {}, price = +st.price || +((st.brain || {}).price) || null;
      S.live.sbars = T.fromOhlc(rows); S.live.stateFails = 0;
      var nowW = etWall(Date.now() / 1000); S.live.t = nowW;
      if (price) { S.last = price; S.live.seen.push({ t: nowW, p: price }); S.live.seen = S.live.seen.filter(function (q) { return q.t >= nowW - 900; }); }
      liveBuild();
    }).catch(function () { S.live.stateFails++; if (S.live.stateFails >= 3 && !S.live.fp.length && S.mode === 'live') toReplay('The PC did not answer: showing the recorded replay.'); });
  }
  function liveFp() {
    if (document.hidden) return Promise.resolve();
    return getJSON('/api/live/footprint', 5000).then(function (j) {
      var st = T.parseStrip(j); if (!st || !st.bars.length) return;
      S.live.fp = st.bars; S.bucket = st.bucket; S.tick = st.tick; S.day = st.day; S.live.fpFails = 0; liveBuild();
    }).catch(function () { S.live.fpFails++; });
  }
  function liveTape() {
    if (document.hidden || S.live.tapeOff) return Promise.resolve();
    return getJSON('/api/live/tape?since=' + Math.floor(S.live.since || 0), 2500).then(function (j) {
      S.live.tapeFails = 0;
      (Array.isArray(j.prints) ? j.prints : []).forEach(function (r) {
        if (!Array.isArray(r) || r.length < 4) return; var t = +r[0] / 1000, px = +r[1], z = +r[2], sd = +r[3] > 0 ? 1 : -1;
        if (!isFinite(t) || !isFinite(px) || !(z > 0)) return;
        S.tape.push({ t: etWall(t), px: px, z: z, s: sd }); S.live.since = Math.max(S.live.since, +r[0]);
        var k = (Math.round(px / S.tick) * S.tick).toFixed(2), e = S.tickVol[k] || (S.tickVol[k] = [0, 0]); e[sd > 0 ? 1 : 0] += z;
        flashes[k] = { at: performance.now(), s: sd }; S.last = px; S.lastSide = sd;
      });
      if (S.tape.length > 3000) S.tape.splice(0, S.tape.length - 2000);
      var bk = j.book; if (bk && Array.isArray(bk.bids) && Array.isArray(bk.asks)) S.book = { bids: bk.bids.slice(0, 20), asks: bk.asks.slice(0, 20), t: +bk.t || 0 };
      if (Array.isArray(j.books)) S.books = j.books.filter(function (b) { return b && Array.isArray(b.l); }).map(function (b) { return { t: etWall(+b.t / 1000), l: b.l }; }).slice(-720);
      domS.dirty = tapeS.dirty = mainS.dirty = true;
    }).catch(function (e) { S.live.tapeFails++; if (S.live.tapeFails >= 3 || e === 404) { S.live.tapeOff = true; tapeS.dirty = true; } });
  }
  function liveBuild() {
    var bars = T.mergeCells(S.live.sbars, S.live.fp); if (!bars.length) return;
    if (S.mode !== 'live') setMode('live');
    var nowW = S.live.t || etWall(Date.now() / 1000), lastB = bars[bars.length - 1];
    var fm = null;
    if (lastB.t + 300 > nowW) { fm = lastB; bars = bars.slice(0, -1); }
    else if (S.live.seen.length) {                       // the forming bar from the prices SEEN since it opened (honest high / low)
      var t0 = Math.floor(nowW / 300) * 300, ps = S.live.seen.filter(function (q) { return q.t >= t0; }).map(function (q) { return q.p; });
      if (ps.length && t0 === lastB.t + 300) fm = { t: t0, hm: T.hmOf(t0), o: lastB.c, h: Math.max(lastB.c, Math.max.apply(null, ps)), l: Math.min(lastB.c, Math.min.apply(null, ps)), c: ps[ps.length - 1], v: 0, d: 0, big: 0, cells: [], abs: [] };
    }
    S.done = bars; S.forming = fm; if (S.last == null) S.last = (fm || lastB).c;
    S.asofT = nowW; S.needDerived = true;
  }
  function toReplay(why) { S.note = why || ''; if (S.rec.length) { setMode('replay'); replayStart(START_HM); } }

  // ================================================================== DELAYED (only when the switch says 'delayed')
  function delayed() {
    return import('./nqbars.js?v=b4').then(function (B) {
      return fetch('../status_feed.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (feed) {
        var urls = B.feedUrls(feed); if (!urls.length) return false;
        return fetch(urls[0], { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (t) {
          var post = t ? B.parse(t) : null; if (!post) return false;
          var cut = Date.now() / 1000 - DELAY_S, rows = B.unpack(post).filter(function (r) { return r[0] + 300 <= cut; }).map(function (r) { return [etWall(r[0]), r[1], r[2], r[3], r[4]]; });
          if (!rows.length) return false;
          S.done = T.fromOhlc(rows); S.forming = null; S.last = S.done[S.done.length - 1].c; S.asofT = S.done[S.done.length - 1].t + 300;
          S.tape = []; setMode('delayed'); S.needDerived = true; return true;
        });
      });
    }).catch(function () { return false; });
  }

  // ================================================================== mode + words
  function setMode(m) {
    S.mode = m; $('app').setAttribute('data-mode', m);
    var b = $('badge'); b.setAttribute('data-mode', m);
    b.textContent = m === 'live' ? 'Live' : m === 'replay' ? 'Replay' : m === 'delayed' ? 'Delayed ≥ 10 min' : 'Loading';
    $('play').hidden = m !== 'replay';
    var tfb = document.querySelector('[data-tf="1"]'); if (tfb) tfb.title = '1-minute bars need the live tick feed';
    var note = $('chartNote');
    if (m === 'delayed') { note.hidden = false; note.textContent = 'Delayed candles from the PC (at least 10 minutes old). Order flow, DOM and tape run on the PC\'s private link.'; }
    else note.hidden = true;
    dirtyAll();
  }
  var WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function stamp() {
    var t = S.asofT; if (t == null) return '';
    var d = new Date(t * 1000);
    return WD[d.getUTCDay()] + ' ' + MO[d.getUTCMonth()] + ' ' + d.getUTCDate() + ' · ' + T.hmsOf(t) + ' ET';
  }
  var lastWords = 0;
  function words(force) {
    var now = performance.now(); if (!force && now - lastWords < 250) return; lastWords = now;
    $('asof').textContent = stamp() + (S.mode === 'replay' ? ' · rebuilt prints' : S.mode === 'live' ? ' · your PC' : '');
    var R = S.R; if (S.mode === 'replay') { var sc = $('scrub'); sc.max = String(S.rec.length * 300 - 1); if (!scrubbing) sc.value = String(Math.round(R.i * 300 + R.clock)); }
    if (S.last != null) {
      $('qLast').textContent = T.fmt(S.last, 2);
      var ref = S.done.length ? S.done[0].o : null, ch = $('qChg');
      if (ref != null) { var dv = S.last - ref; ch.textContent = (dv >= 0 ? '+' : '−') + T.fmt(Math.abs(dv), 2) + ' (' + (dv >= 0 ? '+' : '−') + (Math.abs(dv) / ref * 100).toFixed(2) + '%)'; ch.setAttribute('data-dir', dv > 0 ? '1' : dv < 0 ? '-1' : '0'); }
    }
    session();
    var ds = $('domSub');
    if (ds) ds.textContent = S.mode === 'live' && S.book ? ('Bid ' + T.fmt((S.book.bids[0] || [])[0]) + ' × ' + ((S.book.bids[0] || [])[1] || '–') + ' · Ask ' + T.fmt((S.book.asks[0] || [])[0]) + ' × ' + ((S.book.asks[0] || [])[1] || '–'))
      : S.mode === 'live' ? 'traded / 2 pts · book: PC tape route' : 'traded / 2 pts · book: live link';
  }
  var sessKey = '';
  function session() {
    var pr = S.prof, lvw = S.vw.length ? S.vw[S.vw.length - 1] : null, bars = S.done.concat(S.forming ? [S.forming] : []);
    var vol = 0, dl = 0, hi = -Infinity, lo = Infinity, st = 0;
    bars.forEach(function (b) { vol += b.v || 0; dl += b.d || 0; hi = Math.max(hi, b.h); lo = Math.min(lo, b.l); });
    var ib = 0, is = 0; S.imb.forEach(function (m) { if (m) { st += m.buyStacks.length + m.sellStacks.length; ib += Object.keys(m.buy).length; is += Object.keys(m.sell).length; } });
    var rows = [['VWAP', lvw ? T.fmt(lvw.vw) : '–', 'i'], ['± 1 sd', lvw ? T.fmt(lvw.sd, 1) : '–'], ['VPOC', pr && pr.poc != null ? T.fmt(pr.poc) : '–', 'i'], ['VAH / VAL', pr && pr.vah != null ? T.fmt(pr.vah, 0) + ' / ' + T.fmt(pr.val, 0) : '–'],
      ['Δ / vol', vol ? T.signed(dl) + ' / ' + T.kfmt(vol) : '–', dl >= 0 ? 'u' : 'd'], ['Range', isFinite(hi) ? T.fmt(hi - lo, 2) + ' pts' : '–'], ['Imbalances', ib + ' buy · ' + is + ' sell' + (st ? ' · ' + st + ' stacked' : '')]];
    var key = JSON.stringify(rows); if (key === sessKey) return; sessKey = key;
    var dlEl = $('sess'); while (dlEl.firstChild) dlEl.removeChild(dlEl.firstChild);
    rows.forEach(function (r) { var dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = r[0]; dd.textContent = r[1]; if (r[2]) dd.className = r[2]; dlEl.appendChild(dt); dlEl.appendChild(dd); });
  }
  function li(list, a, b, attrs) { var e = document.createElement('li'), x = document.createElement('span'), y = document.createElement('span'); x.textContent = a; y.textContent = b; e.appendChild(x); e.appendChild(y); Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); }); list.appendChild(e); }
  function clear(el) { while (el.firstChild) el.removeChild(el.firstChild); return el; }
  function quant() {
    // levels
    var ul = clear($('lvList'));
    var lvs = S.levels.length ? S.levels : T.levels(S.room);
    if (!lvs.length) li(ul, 'No levels published', '');
    if (!S.levels.length && lvs.length && S.room) li(ul, 'levels of ' + String(S.room.day || ''), '');
    lvs.forEach(function (l) { li(ul, l.k.toUpperCase() + ' ' + T.fmt(l.px, 2), l.t ? 'swept ' + l.t : l.read || '–', { 'data-hit': l.t ? '1' : '0', title: l.label + ': ' + l.read }); });
    // regime
    var rg = S.regime;
    if (rg) {
      $('regime').textContent = String(rg.regime || '–').toUpperCase() + (rg.atr_ratio ? '  ×' + (+rg.atr_ratio).toFixed(1) : '');
      $('regime').setAttribute('data-tone', rg.regime === 'busy' ? 'down' : rg.regime === 'calm' ? 'up' : 'ice');
      $('regLine').textContent = T.clean(rg.line, 90) + (rg.atr_today ? ' · ATR ' + rg.atr_today + ' vs ' + rg.atr_normal : '');
      var ser = Array.isArray(rg.atr_series) ? rg.atr_series.map(function (r) { return +r[1]; }).filter(isFinite) : [];
      spark($('cAtr'), ser, { ref: +rg.atr_normal || null });
    }
    // gamma
    if (S.gex) { $('gex').textContent = S.gex.value; $('gex').setAttribute('data-tone', S.gex.neg ? 'down' : 'up'); $('gexLine').textContent = S.gex.read + ' (S&P, daily)'; }
    else $('gexLine').textContent = 'No dealer-gamma reading published';
    // news
    var ev = clear($('evList')), today = etToday(), list = T.econ(S.econ, today).slice(0, 5);
    if (!list.length) li(ev, 'No scheduled news', '');
    list.forEach(function (e) { var it = document.createElement('li'), b = document.createElement('b'), t = document.createElement('span'); b.textContent = e.title; t.textContent = (e.date === today ? 'today' : e.date.slice(5)) + ' ' + e.time; it.setAttribute('data-impact', e.impact); it.appendChild(b); it.appendChild(t); ev.appendChild(it); });
    // draws
    var dr = clear($('drawList')), D = S.draws;
    if (D && Array.isArray(D.levels)) {
      D.levels.slice(0, 5).forEach(function (l) { if (l && isFinite(+l.px)) li(dr, T.clean(l.label, 18), T.fmt(+l.px, 2) + (l.taken ? ' ✓' : ''), { 'data-hit': l.taken ? '1' : '0' }); });
      $('drawNote').textContent = 'as of ' + String(D.day || '') + (D.day !== S.day ? ' (not the chart day)' : '');
    } else li(dr, 'No draws published', '');
    // recorded days
    var dy = S.days;
    if (dy && Array.isArray(dy.days) && dy.days.length) {
      var rows = dy.days.slice(-30), ds = rows.map(function (r) { return +r[1] || 0; }), cv = [], acc = 0; ds.forEach(function (v) { acc += v; cv.push(acc); });
      spark($('cDays'), cv, { bars: ds });
      $('daysLine').textContent = rows.length + ' RTH days · summed delta ' + T.signed(acc);
    }
  }
  function etToday() { var t = etWall(Date.now() / 1000), d = new Date(t * 1000); return d.toISOString().slice(0, 10); }
  function etMinNow() { var t = etWall(Date.now() / 1000), d = new Date(t * 1000); return { m: d.getUTCHours() * 60 + d.getUTCMinutes(), dow: d.getUTCDay() }; }
  function bots() {
    var c = etMinNow(), r = S.lite ? T.botLine(S.lite, c.m) : { src: 'clock', text: T.clockLine(c.m, c.dow) };
    if (r.src === 'clock') r.text = T.clockLine(c.m, c.dow);
    $('botLine').textContent = r.text;
    $('botSrc').textContent = r.src === 'pc' ? 'From the PC\'s status post' + (S.liteAt ? ' · ' + ageWords(Date.now() / 1000 - S.liteAt) : '') : 'From the clock (the bots\' schedule, New York time)';
  }
  function ageWords(s) { s = Math.max(0, Math.round(s)); return s < 90 ? 'just now' : s < 3600 ? Math.round(s / 60) + ' min ago' : Math.round(s / 3600) + ' h ago'; }

  // ================================================================== the loop
  var mainS, overS, fpS, fpO, domS, tapeS, flowS, main, fpv, visible = { dom: true, tape: true, fp: true, flow: true, quant: true };
  var last = 0, lastLive = { st: 0, fp: 0, tp: 0 };
  function syncFlow() { if (flowS) flowS.dirty = true; }
  function frame(ts) {
    requestAnimationFrame(frame);
    if (document.hidden) { last = 0; return; }
    var dt = last ? Math.min(0.25, (ts - last) / 1000) : 0; last = ts; STATS.frames++;
    if (S.mode === 'replay' && replayStep(dt)) { domS.dirty = tapeS.dirty = mainS.dirty = fpS.dirty = true; }
    if (S.mode === 'live') {
      var now = Date.now();
      if (now - lastLive.st > 2000) { lastLive.st = now; liveState(); }
      if (now - lastLive.fp > 5000) { lastLive.fp = now; liveFp(); }
      if (now - lastLive.tp > 1000) { lastLive.tp = now; liveTape(); }
    }
    if (S.needDerived && ts - S.derivedAt > 90) derive();
    var t0 = performance.now(), drew = false;
    if (F3 && F3.on) F3.tick(ts);   // 3D Flow showing: the 2D chart waits (stays dirty) until Chart is picked again
    else {
      if (mainS.dirty) { mainS.dirty = false; main.draw(); overS.dirty = true; drew = true; pulseAt(); }
      if (overS.dirty) { overS.dirty = false; main.drawOver(); drew = true; }
    }
    if (visible.fp && fpS.dirty) { fpS.dirty = false; fpv.draw(); drew = true; }
    if (visible.flow && flowS.dirty) { flowS.dirty = false; drawFlow(flowS); drew = true; }
    if (visible.dom && domS.dirty) { domS.dirty = false; drawDom(domS); drew = true; }
    if (visible.tape && tapeS.dirty) { tapeS.dirty = false; drawTape(tapeS); drew = true; }
    if (drew) { var ms = performance.now() - t0; STATS.draws++; STATS.ms += ms; if (ms > STATS.max) STATS.max = ms; if (ms > 16) STATS.slow++; }
    words(false);
  }

  // the last price breathes on the 2D chart: a CSS ring on a small dot (no extra canvas work), placed after each chart draw
  var pulseEl = null, pulseK = '';
  function pulseAt() {
    pulseEl = pulseEl || $('pulse'); var L = main.L, n = S.V.length;
    if (!pulseEl || S.last == null || !n || !L || !L.pw) { if (pulseEl) pulseEl.hidden = true; return; }
    var x = main.xOf(n - 1, n), y = main.yOf(S.last), ok = x > 0 && x < L.pw && y > L.top && y < L.top + L.mh;
    pulseEl.hidden = !ok; if (!ok) return;
    var k = Math.round(x) + ',' + Math.round(y) + ',' + S.lastSide; if (k === pulseK) return; pulseK = k;
    pulseEl.style.transform = 'translate(' + Math.round(x) + 'px,' + Math.round(y) + 'px)';
    pulseEl.setAttribute('data-side', S.lastSide < 0 ? 'down' : S.lastSide > 0 ? 'up' : 'flat');
  }

  // ================================================================== 3D FLOW (flow3d.js, loaded with import() the first time it is opened)
  var F3 = null, f3Loading = false, noteTm = 0;
  function note3d(msg) { var n = $('chartNote'); n.textContent = msg; n.hidden = false; clearTimeout(noteTm); noteTm = setTimeout(function () { n.hidden = true; }, 6000); }
  function paintView() {
    document.querySelectorAll('.tq-view button').forEach(function (b) { b.setAttribute('aria-pressed', String((b.getAttribute('data-view') === '3d') === S.v3d)); });
    $('app').classList.toggle('is3d', S.v3d && !!F3);
  }
  function fail3d(why) { S.v3d = false; if (F3) F3.hide(); paintView(); dirtyAll(); main.lk = ''; note3d(why); }
  function set3d(on, user) {
    S.v3d = !!on; if (user) keep();
    if (!S.v3d) { if (F3) F3.hide(); paintView(); dirtyAll(); main.lk = ''; return; }
    if (F3) { F3.show(S.view3d); paintView(); return; }
    if (f3Loading) return; f3Loading = true; paintView();
    import('./flow3d.js?v=1').then(function (m) {
      f3Loading = false;
      if (!m.supported()) return fail3d('3D Flow needs WebGL, which this browser has switched off: showing the chart.');
      F3 = m.mount(document.querySelector('.tq-chart'), { S: S, T: T, reduced: REDUCED,
        onView: function (v) { S.view3d = v; keep(); }, onFail: fail3d });
      if (!F3) return fail3d('3D Flow could not start the graphics (WebGL): showing the chart.');
      if (S.v3d) F3.show(S.view3d); else F3.hide();
      paintView();
    }).catch(function () { f3Loading = false; fail3d('3D Flow did not load (offline?): showing the chart.'); });
  }

  // ================================================================== controls
  var scrubbing = false;
  function wire() {
    document.querySelectorAll('.tq-tf button').forEach(function (b) {
      b.setAttribute('aria-pressed', String(+b.getAttribute('data-tf') === S.tf));
      b.addEventListener('click', function () {
        if (b.disabled) return; S.tf = +b.getAttribute('data-tf'); keep();
        document.querySelectorAll('.tq-tf button').forEach(function (z) { z.setAttribute('aria-pressed', String(z === b)); });
        derive(); main.reset();
      });
    });
    document.querySelectorAll('.tq-tog button').forEach(function (b) {
      var k = b.getAttribute('data-t'); b.setAttribute('aria-pressed', String(!!S.tog[k]));
      b.addEventListener('click', function () { S.tog[k] = !S.tog[k]; b.setAttribute('aria-pressed', String(S.tog[k])); keep(); dirtyAll(); main.lk = ''; });
    });
    document.querySelectorAll('.tq-filt button').forEach(function (b) {
      b.addEventListener('click', function () { S.tapeMin = +b.getAttribute('data-min'); document.querySelectorAll('.tq-filt button').forEach(function (z) { z.setAttribute('aria-pressed', String(z === b)); }); tapeS.dirty = true; });
    });
    document.querySelectorAll('.tq-view button').forEach(function (b) { b.addEventListener('click', function () { set3d(b.getAttribute('data-view') === '3d', true); }); });
    $('pp').addEventListener('click', function () { S.R.playing = !S.R.playing; $('pp').textContent = S.R.playing ? '❚❚' : '▶'; $('pp').setAttribute('aria-label', S.R.playing ? 'Pause' : 'Play'); });
    $('spd').addEventListener('click', function () { var i = SPEEDS.indexOf(S.R.speed); S.R.speed = SPEEDS[(i + 1) % SPEEDS.length]; $('spd').textContent = S.R.speed + '×'; });
    var sc = $('scrub');
    sc.addEventListener('input', function () { scrubbing = true; replaySeek(+sc.value); derive(); });
    sc.addEventListener('change', function () { scrubbing = false; });
    // DOM + tape scroll
    var domC = $('cDom');
    domC.addEventListener('wheel', function (e) { e.preventDefault(); domOff += e.deltaY > 0 ? -2 : 2; domS.dirty = true; }, { passive: false });
    domC.addEventListener('dblclick', function () { domOff = 0; domCenter = null; domS.dirty = true; });
    var dy0 = null; domC.addEventListener('pointerdown', function (e) { dy0 = [e.clientY, domOff]; });
    domC.addEventListener('pointermove', function (e) { if (dy0 && e.buttons) { domOff = dy0[1] + Math.round((e.clientY - dy0[0]) / 20); domS.dirty = true; } });
    domC.addEventListener('pointerup', function () { dy0 = null; });
    $('cTape').addEventListener('wheel', function (e) { e.preventDefault(); tapeOff = Math.max(0, Math.min(S.tape.length - 5, tapeOff + (e.deltaY > 0 ? 3 : -3))); tapeS.dirty = true; }, { passive: false });
    // phone tabs: swipe panels
    var panes = $('panes'), tabs = document.querySelectorAll('.tq-tabs button');
    tabs.forEach(function (b) { b.addEventListener('click', function () { var p = $('p-' + b.getAttribute('data-p')); panes.scrollTo({ left: p.offsetLeft - panes.offsetLeft, behavior: REDUCED ? 'auto' : 'smooth' }); setTab(b.getAttribute('data-p')); }); });
    var st = 0; panes.addEventListener('scroll', function () { clearTimeout(st); st = setTimeout(function () { var i = Math.round(panes.scrollLeft / Math.max(1, panes.clientWidth)), ids = ['dom', 'tape', 'fp', 'flow', 'quant']; if (phone()) setTab(ids[Math.max(0, Math.min(4, i))]); }, 60); }, { passive: true });
    document.addEventListener('keydown', function (e) {
      if (e.target && /input|textarea/i.test(e.target.tagName)) return;
      if (e.key === ' ' && S.mode === 'replay') { e.preventDefault(); $('pp').click(); }
      else if (e.key === '+' || e.key === '=') main.zoomAt(main.L.pw * 0.85, 1.25);
      else if (e.key === '-') main.zoomAt(main.L.pw * 0.85, 0.8);
      else if (e.key === 'Escape' || e.key === '0') main.reset();
    });
    document.addEventListener('visibilitychange', function () { if (!document.hidden) { last = 0; dirtyAll(); } });
    var mo = new MutationObserver(function () { pal(); dirtyAll(); main.lk = ''; quant(); }); mo.observe(ROOT, { attributes: true, attributeFilter: ['data-scheme', 'data-theme'] });
    if (typeof ResizeObserver === 'function') { var ro = new ResizeObserver(function () { dirtyAll(); }); ['cMain', 'cDom', 'cTape', 'cFp', 'cCvd'].forEach(function (id) { ro.observe($(id)); }); }
    addEventListener('resize', function () { dirtyAll(); applyPhone(); });
  }
  function phone() { return matchMedia('(max-width: 820px)').matches; }
  function setTab(id) {
    document.querySelectorAll('.tq-tabs button').forEach(function (b) { b.setAttribute('aria-selected', String(b.getAttribute('data-p') === id)); });
    if (phone()) { Object.keys(visible).forEach(function (k) { visible[k] = k === id; }); dirtyAll(); }
  }
  var wasPhone = null;
  function applyPhone() {
    var ph = phone(); if (ph === wasPhone) return; wasPhone = ph;
    if (ph) { var sel = document.querySelector('.tq-tabs button[aria-selected="true"]'); setTab(sel ? sel.getAttribute('data-p') : 'dom'); }
    else Object.keys(visible).forEach(function (k) { visible[k] = k !== 'fp'; });
    if (main) main.reset();
  }

  // ================================================================== boot
  function load(url) { return fetch(url, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  function boot() {
    pal();
    mainS = new Surface($('cMain')); overS = new Surface($('cOver'), true); domS = new Surface($('cDom')); tapeS = new Surface($('cTape')); flowS = new Surface($('cCvd')); fpS = new Surface($('cFp'));
    main = new Chart(mainS, overS, { vol: true, heat: true, prof: true, vwap: true, lv: true, legend: $('legend'), minSp: 1.6, maxSp: 200, auto: true,
      sp0: function () {   // fill the width: n bars + the right pad (profile) + a half-slot margin; capped below the footprint-numbers zoom (62)
        var W = mainS.w || 1200, pw = W - (W < 520 ? 72 : 76), n = S.V.length || 40, pr = S.tog.prof && main ? main.profW(pw) : 0;
        var sp = pr ? (pw - pr) / (Math.max(n, phone() ? 12 : 16) + 2.6) : pw / (Math.max(n, phone() ? 12 : 16) + 3.6);
        return Math.max(4, Math.min(phone() ? 34 : 58, sp)); } });
    main.sp = main.opt.sp0();
    fpv = new Chart(fpS, null, { vol: false, heat: false, prof: false, vwap: true, lv: true, focus: true, pad: 0.4, timeH: 20, minSp: 40, maxSp: 400,
      sp0: function () { return Math.max(110, (fpS.w - 60) / 2.4); } });
    fpv.bind($('cFp'));
    wire(); applyPhone(); fpv.sp = fpv.opt.sp0(); paintView();
    if (S.v3d) set3d(true, false);
    requestAnimationFrame(frame);
    // the bots' public status words (the shared NQ feed: the same post every NQ page reads)
    try { if (window.NQ_FEED && window.NQ_FEED.subscribe) window.NQ_FEED.subscribe(function (j) { S.lite = j; S.liteAt = +j.t || 0; bots(); }); } catch (e) { /* no feed */ }
    bots(); setInterval(bots, 30000);
    Promise.all([load('of_strip.json'), load('of_room.json'), load('lit_regime.json'), load('econ_calendar.json'), load('liquidity_draws.json'), load('of_days.json'), load('../pantheon/pantheon.json')])
      .then(function (r) {
        var st = T.parseStrip(r[0]);
        S.room = r[1]; S.regime = r[2]; S.econ = r[3]; S.draws = r[4]; S.days = r[5]; S.gex = T.gex(r[6]);
        if (st) { S.rec = st.bars; S.bucket = st.bucket; S.tick = st.tick; S.day = st.day; }
        S.levels = S.room && S.room.day === S.day ? T.levels(S.room) : [];
        quant();
        if (isPriv()) {
          setMode('live'); S.done = []; S.forming = null; S.last = null; S.tape = []; S.levels = [];
          return Promise.all([liveState(), liveFp()]).then(function () {
            if (!S.done.length) toReplay('The PC has no bars right now: showing the recorded replay.');
            else { S.levels = S.room && S.room.day === S.day ? T.levels(S.room) : []; quant(); liveTape(); }
          });
        }
        if (PUBLIC_PRICES === 'delayed') return delayed().then(function (ok) { if (!ok) toReplay(); });
        toReplay();
      })
      .then(function () { derive(); main.reset(); fpv.reset(); words(true); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
