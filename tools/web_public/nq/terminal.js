// QUANT TERMINAL (night-1221-quantview): the page engine for nq/terminal.html. Numbers + rules: tqcore.js (window.TQ, node-tested).
// One requestAnimationFrame loop draws every canvas that changed (chart, crosshair, DOM, tape, footprint, delta / CVD); nothing
// is drawn while the tab is hidden. Read only: GET requests to this site's own files and, on the PC's private link, the PC's own
// /api/live/* market-data routes. It sends nothing, stores nothing but the layer toggles, and places nothing.
// REPLAY (12-25): the recorded 5-minute bars come back one by one, exactly as recorded. The files hold volume at each 2-point price per bar,
// not single trades, so no print, second or in-bar path is ever made up: the tape lists what traded at each price, bar by bar.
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
    R: { pos: 0, speed: 1, playing: false }, full: null, sessions: [], flowDay: '', flowRec: [],
    live: { stateFails: 0, fpFails: 0, tapeFails: 0, tapeOff: false, seen: [], since: 0, sbars: [], fp: [], t: null },
  };
  var SPEEDS = [1, 2, 4, 0.5], BPS = 2;                 // 1x = two 5-minute bars a second: a whole session in about 40 seconds
  var FILT = { live: [1, 5, 10, 25], replay: [1, 100, 250, 500] };
  var STATS = { frames: 0, draws: 0, ms: 0, max: 0, slow: 0 };
  window.__tq = { S: S, stats: STATS, get main() { return main; }, PUBLIC_PRICES: PUBLIC_PRICES, ver: 0 };

  try { var saved = JSON.parse(localStorage.getItem(LS) || 'null'); if (saved && saved.tog) Object.keys(S.tog).forEach(function (k) { if (typeof saved.tog[k] === 'boolean') S.tog[k] = saved.tog[k]; }); if (saved && [5, 15, 60].indexOf(saved.tf) >= 0) S.tf = saved.tf; if (saved && typeof saved.v3d === 'boolean') S.v3d = saved.v3d; if (saved && /^(skyline|canyon|terrain)$/.test(saved.view3d)) S.view3d = saved.view3d; } catch (e) { /* private mode */ }
  function keep() { try { localStorage.setItem(LS, JSON.stringify({ tog: S.tog, tf: S.tf, v3d: S.v3d, view3d: S.view3d })); } catch (e) { /* private mode */ } }

  // ------------------------------------------------------------------ palette (from the CSS tokens: dark / light)
  var P = {}, HEAT = [], MIX = { up: [], down: [] };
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
    MIX = { up: [], down: [] };                        // the footprint's 100 shades, made once: thousands of cells a draw only look one up
    for (var m = 0; m <= 100; m++) { MIX.up.push(rgba(P.up, m / 100)); MIX.down.push(rgba(P.down, m / 100)); }
    HEAT = [];
    for (var i = 0; i < 256; i++) {
      var x = i / 255, j = 0; while (j < 3 && x > at[j + 1]) j++;
      var f = (x - at[j]) / (at[j + 1] - at[j]), a = stops[j], b = stops[j + 1];
      HEAT.push('rgb(' + Math.round(a[0] + (b[0] - a[0]) * f) + ',' + Math.round(a[1] + (b[1] - a[1]) * f) + ',' + Math.round(a[2] + (b[2] - a[2]) * f) + ')');
    }
    P.ph = phone(); P.tagH = P.ph ? 21 : 20;
    P.font = function (px, w) { return (w || 500) + ' ' + Math.max(13, px) + 'px ' + P.sans; };   // no text under 13 px, phone or desktop
  }

  // ------------------------------------------------------------------ a crisp canvas
  function Surface(c, clear) { this.c = c; this.x = c.getContext('2d', { alpha: !!clear }); this.w = 0; this.h = 0; this.d = 1; this.dirty = true; this.on = true; }
  Surface.prototype.fit = function () {
    if (this.fitted && this.fdpr === window.devicePixelRatio) return this.w > 2 && this.h > 2;     // measured once; the ResizeObserver clears it
    this.fitted = typeof ResizeObserver === 'function' && this.watched; this.fdpr = window.devicePixelRatio;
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
    var x = s.x, w = s.w - x0, h = P.tagH; y = Math.max(h / 2, Math.min(s.h - h / 2 - 22, y));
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
    var s = this.s, o = this.opt, aw = 76, th = o.timeH == null ? (P.ph ? 24 : 22) : o.timeH;
    var pw = s.w - aw, ph = s.h - th, vh = o.vol ? Math.round(ph * (s.h < 420 ? 0.16 : 0.14)) : 0;
    var pad = o.pad == null ? 3 : o.pad; if (o.prof && S.tog.prof) pad = Math.max(pad, Math.ceil(this.profW(pw) / this.sp) + 1.5);
    if (this.pinned()) pad += S.full.V.length - S.V.length;      // the whole session keeps its place on the time axis while it plays
    var top = o.legend && !P.ph ? 32 : 4;      // desktop: the readout has its own line above the candles
    this.L = { aw: aw, pw: pw, ph: ph, th: th, top: top, mh: ph - vh - (vh ? 6 : 0) - top, vt: ph - vh, vh: vh, pad: pad };
    return this.L;
  };
  /** replay, not zoomed or moved: the time and price axes hold the whole session still */
  Chart.prototype.pinned = function () { return S.mode === 'replay' && !!S.full && this.opt.auto && this.spAuto; };
  Chart.prototype.free = function () { if (this.pinned()) { this.off += S.full.V.length - S.V.length; this.spAuto = false; this.layout(); } };
  Chart.prototype.profW = function (pw) { return Math.min(this.s.w < 520 ? 46 : 150, pw * 0.13); };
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
    if (this.pinned() && !(S.tog.fp && this.sp >= 96)) { var fp0 = (S.full.hi - S.full.lo) * 0.06 + S.tick * 4; this.fx = null; this.yLo = S.full.lo - fp0; this.yHi = S.full.hi + fp0; return; }
    var lo = Infinity, hi = -Infinity, o = this.opt;
    for (var i = a; i <= b; i++) { var bar = V[i]; if (!bar) continue; if (bar.l < lo) lo = bar.l; if (bar.h > hi) hi = bar.h; }
    var cells = Math.max(10, Math.floor(this.L.mh / 18)), fpz = o.focus || (S.tog.fp && this.sp >= 96);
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
    if (this.spAuto && this.opt.auto && (!this.off || this.pinned())) this.sp = this.opt.sp0();   // until the owner zooms: the bars fill the width (lead 12-20)
    var x = s.begin(), L = this.layout(), V = S.V, n = V.length, o = this.opt;
    if (!n) { x.fillStyle = P.dim; x.font = P.font(12); x.textAlign = 'center'; x.fillText(S.mode === 'loading' ? 'Loading the order flow…' : 'No bars to show', s.w / 2, s.h / 2); return; }
    var rg = this.range(V), a = rg[0], b = rg[1]; this.fitY(V, a, b);
    var sp = this.sp, bk = S.bucket, cellH = bk * L.mh / (this.yHi - this.yLo), self = this;
    var fpOn = S.tog.fp && sp >= (o.focus ? 8 : 16), nums = fpOn && sp >= 96 && cellH >= 14;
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
          var f = (cs2[k][1] + cs2[k][2]) / maxCell; if (f < (fpOn ? 0.08 : 0.015)) continue;       // under the footprint only the heavy prices glow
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
          x.fillStyle = (dd >= 0 ? MIX.up : MIX.down)[Math.round((nums ? 7 : 14) + 55 * Math.min(1, Math.abs(dd) / maxAbsD))];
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

    // LIT levels + sweep marks
    if (S.tog.lv && o.lv) {
      x.font = P.font(9.5, 600); var lh = 18; x.textBaseline = 'middle';
      var boxes = [], legB = 0, le = o.legend;
      if (le && le.textContent) { var lr = le.getBoundingClientRect(), cr = s.c.getBoundingClientRect(); legB = Math.max(0, lr.bottom - cr.top + 2); }
      for (k = 0; k < S.levels.length; k++) {
        var lv = S.levels[k]; if (S.mode === 'replay' && /^or[hl]$/i.test(lv.k) && S.asofT != null && T.hmOf(S.asofT) < '10:00') continue;   // the opening range is not known yet
        var yl = this.yOf(lv.px); if (yl < -2 || yl > L.mh + L.top + 2) continue;
        var col = lv.side === 'high' ? rgba(P.down, 0.7) : rgba(P.up, 0.7);
        s.dash(yl, 0, L.pw, col, 9, 4);
        var lab = lv.k.toUpperCase(), tw = x.measureText(lab).width + 8, ty = Math.max(yl, legB + lh / 2), tx = 4, moved = true, bi2 = -1;
        if (lv.t) { for (i = 0; i < n; i++) if (V[i].hm <= lv.t) bi2 = i; if (bi2 >= a && bi2 <= b) boxes.push({ x: this.xOf(bi2, n) - 8, y: ty, w: 16 }); }   // its own sweep mark keeps its place
        while (moved) { moved = false; for (var q = 0; q < boxes.length; q++) { var bx = boxes[q]; if (Math.abs(bx.y - ty) < lh && tx < bx.x + bx.w + 3 && tx + tw > bx.x - 3) { tx = bx.x + bx.w + 4; moved = true; } } }
        boxes.push({ x: tx, y: ty, w: tw });
        x.fillStyle = P.bg; x.fillRect(tx, ty - lh / 2, tw, lh); x.strokeStyle = col; x.strokeRect(tx + 0.5, ty - lh / 2 + 0.5, tw - 1, lh - 1);
        x.fillStyle = col; x.textAlign = 'left'; x.fillText(lab, tx + 4, ty + 0.5);
        if (lv.t) {
          var at = -1; for (i = 0; i < n; i++) if (V[i].hm <= lv.t) at = i;
          if (at >= a && at <= b) { var mx = this.xOf(at, n); x.strokeStyle = P.ice; x.lineWidth = 1.5; x.beginPath(); x.arc(mx, yl, 5, 0, 7); x.stroke(); x.beginPath(); x.moveTo(mx - 3, yl - 3); x.lineTo(mx + 3, yl + 3); x.moveTo(mx + 3, yl - 3); x.lineTo(mx - 3, yl + 3); x.stroke(); x.lineWidth = 1; }
        }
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
      x.font = P.font(9.5, 600); x.textAlign = 'left'; x.fillStyle = P.dim; x.fillText(hasV ? 'VOL · Δ' : 'Volume not on file', 6, L.vt + 4);
      x.restore();
    }


    // ---- price axis
    x.fillStyle = P.panel; x.fillRect(L.pw, 0, L.aw, s.h); s.vl(L.pw, 0, s.h, P.line);
    x.font = P.font(10.5); x.textBaseline = 'middle'; x.textAlign = 'left'; x.fillStyle = P.dim;
    for (p = p0; p <= this.yHi; p += pStep) { var yy2 = this.yOf(p); if (yy2 > 8 && yy2 < L.mh && !(S.last != null && Math.abs(yy2 - this.yOf(S.last)) < P.tagH)) { s.hl(yy2, L.pw, L.pw + 4, P.line2); x.fillStyle = P.dim; x.fillText(T.fmt(p, pStep < 1 ? 2 : pStep < 10 ? 1 : 0).replace(/\.0$/, ''), L.pw + 7, yy2); } }
    x.font = P.font(10, 600);
    var said = [], nm = function (y, t, c) { if (y < L.top + 8 || y > L.top + L.mh || said.some(function (q) { return Math.abs(q - y) < 15; })) return; said.push(y); x.font = P.font(9, 700); x.textAlign = 'right'; x.fillStyle = c; x.fillText(t, L.pw - 4, y - 10); x.textAlign = 'left'; x.font = P.font(10, 600); };
    var gap = P.tagH + 0.5, occ = [], tagAt = function (y) {   // the nearest free spot on the axis (tags are 17 px tall)
      for (var t = 0; t < 14; t++) { var hit = null; for (var j = 0; j < occ.length; j++) if (Math.abs(occ[j] - y) < gap) { hit = occ[j]; break; } if (hit == null) break; y = y >= hit ? hit + gap : hit - gap; }
      occ.push(y); return y;
    };
    var ly = null, left = '';
    if (S.last != null) { ly = this.yOf(S.last); occ.push(ly); left = this.countdown(); if (left && o.vol) occ.push(Math.min(L.mh, ly + P.tagH)); }
    if (!P.ph && S.tog.prof && o.prof && pr && pr.poc != null) { tag(s, tagAt(this.yOf(pr.poc)), T.fmt(pr.poc, 2), P.ice3, P.white, L.pw); nm(this.yOf(pr.poc), 'POC', P.ice); tag(s, tagAt(this.yOf(pr.vah)), T.fmt(pr.vah, 2), rgba(P.edge, 0.95), '#fff', L.pw); nm(this.yOf(pr.vah), 'VAH', P.edge); tag(s, tagAt(this.yOf(pr.val)), T.fmt(pr.val, 2), rgba(P.edge, 0.95), '#fff', L.pw); nm(this.yOf(pr.val), 'VAL', P.edge); }
    var lvw = S.vw.length ? S.vw[S.vw.length - 1] : null;
    if (!P.ph && S.tog.vwap && o.vwap && lvw) { tag(s, tagAt(this.yOf(lvw.vw)), T.fmt(lvw.vw, 2), P.ice2, '#fff', L.pw); nm(this.yOf(lvw.vw), 'VWAP', P.ice); }
    if (P.ph) {   // phone: one tag on the axis (the last price); the others are named in the plot, the most useful first, never on top of each other
      var names = []; if (S.tog.vwap && o.vwap && lvw) names.push(['VWAP', lvw.vw, P.ice]);
      if (S.tog.prof && o.prof && pr && pr.poc != null) names.push(['POC', pr.poc, P.white], ['VAH', pr.vah, P.dim], ['VAL', pr.val, P.dim]);
      var put = ly != null ? [ly] : []; x.font = P.font(13, 600); x.textAlign = 'right'; x.lineJoin = 'round'; x.lineWidth = 4; x.strokeStyle = P.bg;
      names.forEach(function (q) {
        var yn = self.yOf(q[1]) - 9; if (yn < 12 || yn > L.mh - 4 || put.some(function (z) { return Math.abs(z - yn) < 19; })) return;
        put.push(yn); var tx2 = q[0] + ' ' + T.fmt(q[1], 0); x.strokeText(tx2, L.pw - 6, yn); x.fillStyle = q[2]; x.fillText(tx2, L.pw - 6, yn);
      });
      x.lineWidth = 1; x.textAlign = 'left';
    }
    if (ly != null) {
      var lc = S.lastSide < 0 ? P.down : S.lastSide > 0 ? P.up : P.ice2;
      x.font = P.font(11, 650); tag(s, ly, T.fmt(S.last, 2), lc, '#fff', L.pw);
      if (left && o.vol) { x.font = P.font(9.5, 600); tag(s, Math.min(L.mh, ly + P.tagH), left, P.panel2, P.dim, L.pw); }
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
    var into = S.mode === 'live' && S.live.t != null ? S.live.t - f.t : null;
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
    if (bar) { x.font = P.font(10.5, 600); var lab = dayWords(S.day) + '  ' + bar.hm, tw = x.measureText(lab).width + 12; x.fillStyle = P.white; x.fillRect(Math.max(0, Math.min(L.pw - tw, cx - tw / 2)), L.ph + 2, tw, L.th - 4); x.fillStyle = P.bg; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(lab, Math.max(tw / 2, Math.min(L.pw - tw / 2, cx)), L.ph + L.th / 2 + 1); }
  };
  Chart.prototype.legend = function (h) {
    var el = this.opt.legend; if (!el) return; var V = S.V, n = V.length; if (!n) { el.textContent = ''; return; }
    var i = h ? Math.max(0, Math.min(n - 1, Math.round(this.iAt(h.x, n)))) : n - 1, B = V[i], q = S.vw[i];
    if (P.ph) { var k9 = h ? i + '|' + B.c + '|' + S.tf + S.day : ''; if (k9 === this.lk) return; this.lk = k9; el.textContent = ''; el.classList.toggle('on', !!h); if (!h) return; }   // phone: the readout shows only with the crosshair
    else {
    var key = [i, B.c, B.v, S.tf, S.mode, S.books.length > 0, phone(), S.tog.heat, S.tog.vwap].join('|'); if (key === this.lk) return; this.lk = key; }
    while (el.firstChild) el.removeChild(el.firstChild);
    var add = function (txt, cls) { var sp = document.createElement('span'); if (cls) sp.className = cls; sp.textContent = txt; el.appendChild(sp); return sp; };
    var b0 = add('', ''); var bb = document.createElement('b'); bb.textContent = P.ph ? B.hm : 'NQ1! · ' + (S.tf === 60 ? '1h' : S.tf + 'm'); b0.appendChild(bb);
    var dir = B.c >= B.o ? 'u' : 'd';
    { add('O ' + T.fmt(B.o), dir); add('H ' + T.fmt(B.h), dir); add('L ' + T.fmt(B.l), dir); } add('C ' + T.fmt(B.c), dir);
    if (B.v) { add('V ' + T.kfmt(B.v)); add('Δ ' + T.signed(B.d), B.d >= 0 ? 'u' : 'd'); }
    if (q && S.tog.vwap) add('VWAP ' + T.fmt(q.vw), 'i');
    if (S.tog.heat && this.opt.heat && !phone()) add(S.books.length && S.mode === 'live' ? 'Heat: resting size' : 'Heat: traded volume');
  };
  /** touch: one finger moves the chart (it glides), two fingers zoom time and price, hold = crosshair (then any drag moves it, a tap
   *  clears it), double tap = fit. Mouse: drag, wheel, hover, double click. */
  Chart.prototype.touched = function () { this.s.dirty = true; if (this.o) this.o.dirty = true; syncFlow(); if (this.opt.onView) this.opt.onView(!(this.spAuto && !this.off && this.yAuto)); };
  Chart.prototype.panTo = function (off) { var n = S.V.length; this.off = Math.max(-(n - 3), Math.min(this.L.pw / this.sp - 3, off)); };
  Chart.prototype.glide = function (dt) {
    if (!this.vel) return; var was = this.off; this.panTo(this.off - this.vel * dt * 1000 / this.sp); this.vel *= Math.exp(-dt * 4.2);
    if (Math.abs(this.vel) < 0.02 || this.off === was) this.vel = 0; this.touched();
  };
  Chart.prototype.bind = function (c) {
    var self = this, hold = 0, lastTap = 0, tapAt = null;
    var pos = function (e) { var r = c.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    var startDrag = function (p, touch) { self.drag = { x: p.x, y: p.y, off: self.off, lo: self.yLo, hi: self.yHi, axis: p.x > self.L.pw, moved: false, touch: touch, dir: '', cross: touch && self.hover ? { x: self.hover.x, y: self.hover.y } : null, vx: 0, px: p.x, pt: performance.now() }; };
    var startPinch = function () {
      var ids = Object.keys(self.ptr), A = self.ptr[ids[0]], Z = self.ptr[ids[1]], dx = Math.abs(A.x - Z.x), dy = Math.abs(A.y - Z.y), mx = (A.x + Z.x) / 2, my = (A.y + Z.y) / 2;
      self.free(); self.drag = { pinch: true, dx: dx, dy: dy, sp: self.sp, i: self.iAt(mx, S.V.length), n: S.V.length, lo: self.yLo, hi: self.yHi, p: self.pAt(my), useX: dx > 36 && dx > dy * 0.45, useY: dy > 36 && dy > dx * 0.45 };
    };
    c.addEventListener('contextmenu', function (e) { e.preventDefault(); });
    c.addEventListener('pointerdown', function (e) {
      var p = pos(e), touch = e.pointerType !== 'mouse'; self.vel = 0; self.ptr[e.pointerId] = p; try { c.setPointerCapture(e.pointerId); } catch (_) { /* old browser */ }
      clearTimeout(hold);
      if (Object.keys(self.ptr).length === 2) { startPinch(); return; }
      startDrag(p, touch);
      if (touch && self.o) hold = setTimeout(function () { var d = self.drag; if (!d || d.pinch || d.moved || p.x > self.L.pw) return; self.hover = { x: d.x, y: d.y }; d.cross = { x: d.x, y: d.y }; d.held = true; self.touched(); }, 320);
    });
    c.addEventListener('pointermove', function (e) {
      var p = pos(e); if (self.ptr[e.pointerId]) self.ptr[e.pointerId] = p;
      var d = self.drag;
      if (!d) { if (e.pointerType === 'mouse') { self.hover = p; if (self.o) self.o.dirty = true; syncFlow(); } return; }
      if (d.pinch) {
        var ids = Object.keys(self.ptr); if (ids.length < 2) return;
        var A = self.ptr[ids[0]], Z = self.ptr[ids[1]], mx = (A.x + Z.x) / 2, my = (A.y + Z.y) / 2, L = self.L;
        if (d.useX) self.sp = Math.max(self.opt.minSp || 1.6, Math.min(self.opt.maxSp || 180, d.sp * Math.abs(A.x - Z.x) / d.dx));
        var pad = self.layout().pad; self.panTo((L.pw - pad * self.sp - self.sp / 2 - mx) / self.sp - (S.V.length - 1 - d.i));
        if (d.useY) {
          var span = Math.max(S.tick * 16, Math.min(20000, (d.hi - d.lo) * d.dy / Math.max(12, Math.abs(A.y - Z.y)))), f = (my - L.top) / L.mh;
          self.yAuto = false; self.fx = null; self.yHi = d.p + f * span; self.yLo = self.yHi - span;
        }
        self.touched(); return;
      }
      var dx = p.x - d.x, dy = p.y - d.y;
      if (!d.moved && Math.abs(dx) + Math.abs(dy) < (d.touch ? 7 : 4)) return;
      if (!d.moved) { d.moved = true; clearTimeout(hold); d.dir = Math.abs(dy) > Math.abs(dx) * 1.6 ? 'y' : 'x'; if (!d.cross && !d.axis) { self.free(); d.off = self.off; } }
      if (d.cross && !d.axis) { self.hover = { x: Math.max(0, Math.min(self.L.pw, d.cross.x + dx)), y: Math.max(4, Math.min(self.L.mh, d.cross.y + dy)) }; self.touched(); return; }
      if (d.axis) { var f2 = Math.exp(dy * 0.006), mid = (d.lo + d.hi) / 2, half = (d.hi - d.lo) / 2 * f2; self.yAuto = false; self.fx = null; self.yLo = mid - half; self.yHi = mid + half; }
      else {
        self.panTo(d.off - dx / self.sp);
        var now = performance.now(), gap = now - d.pt; if (gap > 8) { d.vx = 0.6 * (p.x - d.px) / gap + 0.4 * d.vx; d.px = p.x; d.pt = now; }
        if (d.dir === 'y' && !self.opt.focus && self.fx == null) self.yAuto = false;
        if (!self.yAuto || self.opt.focus || self.fx != null) { var pp = (d.hi - d.lo) / self.L.mh * dy; self.yLo = d.lo + pp; self.yHi = d.hi + pp; if (self.fx != null) { self.fx = (self.yLo + self.yHi) / 2; if (Math.abs(dy) > 6) self.fxUser = true; } }
      }
      self.hover = d.touch ? null : p; self.touched();
    });
    var up = function (e) {
      var d = self.drag; delete self.ptr[e.pointerId]; clearTimeout(hold);
      var left = Object.keys(self.ptr);
      if (left.length === 1 && d && d.pinch) { startDrag(self.ptr[left[0]], true); self.drag.moved = true; self.drag.dir = 'x'; self.drag.off = self.off; return; }   // one finger stays down: go on moving the chart
      if (left.length) return; self.drag = null; if (!d || d.pinch || e.type === 'pointercancel') return;
      if (d.touch && !d.moved && !d.held) {
        var now = performance.now(), p = pos(e);
        if (now - lastTap < 320 && tapAt && Math.abs(tapAt.x - p.x) + Math.abs(tapAt.y - p.y) < 40) { lastTap = 0; self.reset(); return; }
        lastTap = now; tapAt = p; if (self.hover) { self.hover = null; self.touched(); }
      } else if (d.touch && d.moved && !d.cross && !d.axis && d.dir === 'x' && performance.now() - d.pt < 60 && Math.abs(d.vx) > 0.15 && !REDUCED) self.vel = Math.max(-4, Math.min(4, d.vx));
    };
    c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up);
    c.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse' && !self.drag) { self.hover = null; if (self.o) self.o.dirty = true; syncFlow(); } });
    c.addEventListener('wheel', function (e) {
      e.preventDefault(); var p = pos(e);
      if (Math.abs(e.deltaX) > Math.abs(e.deltaY) || e.shiftKey) { self.free(); self.panTo(self.off + (e.deltaX || e.deltaY) / self.sp); }
      else if (p.x > self.L.pw) { var f = Math.exp(e.deltaY * 0.0015), mid = (self.yLo + self.yHi) / 2, half = (self.yHi - self.yLo) / 2 * f; self.yAuto = false; self.yLo = mid - half; self.yHi = mid + half; }
      else self.zoomAt(p.x, Math.exp(-e.deltaY * 0.0016));
      self.touched();
    }, { passive: false });
    c.addEventListener('dblclick', function () { self.reset(); });
  };
  Chart.prototype.zoomAt = function (xp, f) {
    this.free(); var n = S.V.length, i = this.iAt(xp, n), sp = Math.max(this.opt.minSp || 1.6, Math.min(this.opt.maxSp || 180, this.sp * f));
    this.sp = sp; this.spAuto = false; var L = this.L; this.off = (L.pw - L.pad * sp - sp / 2 - xp) / sp - (n - 1 - i);
    this.panTo(this.off); this.touched();
  };
  Chart.prototype.reset = function () { this.sp = this.opt.sp0(); this.spAuto = true; this.off = 0; this.yAuto = true; this.fx = null; this.fxUser = false; this.vel = 0; this.hover = null; this.touched(); };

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
    x.font = P.font(9.5, 600); x.fillStyle = P.dim; x.strokeStyle = P.bg; x.lineWidth = 4; x.lineJoin = 'round'; [['CVD', 12], ['Δ per bar', dTop + 6]].forEach(function (q) { x.strokeText(q[0], 8, q[1]); x.fillText(q[0], 8, q[1]); }); x.lineWidth = 1;
    var sub = $('cvdSub'); if (sub && lc != null) { var hv = M.hover ? Math.max(0, Math.min(n - 1, Math.round(M.iAt(M.hover.x, n)))) : n - 1; sub.textContent = V[hv].hm + '  Δ ' + T.signed(V[hv].d || 0) + '  CVD ' + T.signed(cv[hv] || 0); }
  }

  // ================================================================== DOM ladder
  /** a day whose order flow is not on file: say so, never fill it in */
  function noFlow(s) {
    if (S.mode !== 'replay' || S.flowRec === S.rec) return false;
    var x = s.x, y = s.h / 2; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = P.text; x.font = P.font(13, 600); x.fillText('Prices only for ' + dayWords(S.day), s.w / 2, y - 11);
    x.fillStyle = P.dim; x.font = P.font(13); x.fillText(S.flowDay ? 'Order flow is on file for ' + dayWords(S.flowDay) : 'No order flow on file', s.w / 2, y + 11); return true;
  }
  var domOff = 0, domCenter = null, flashes = {};
  function drawDom(s) {
    if (!s.fit()) return; var x = s.begin(P.panel), w = s.w, h = s.h;
    if (noFlow(s)) return;
    if (S.last == null) { x.fillStyle = P.dim; x.font = P.font(11); x.textAlign = 'center'; x.fillText('Waiting for prices…', w / 2, h / 2); return; }
    var book = S.mode === 'live' && S.book, step = book ? S.tick : S.bucket, rh = P.ph ? 24 : 21, rows = Math.floor((h - 22) / rh);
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
    var newest = S.forming || (S.mode === 'replay' && S.done[S.done.length - 1]); if (newest) newest.cells.forEach(function (r) { if (step === S.bucket) bar[key(r[0])] = r[1] - r[2]; });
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
      if (tot) { var vw = tot / (mx * 2) * (vc[1] - 8) * (P.ph ? 0.55 : 1); x.fillStyle = rgba(P.ice2, 0.55); x.fillRect(vc[0] + 4, y + 4, Math.max(1, vw), rh - 8); }
      var bd = bar[kk]; if (bd) { x.fillStyle = bd > 0 ? P.up : P.down; x.font = P.font(9, 600); x.textAlign = 'right'; x.fillText(T.signed(bd), vc[0] + vc[1] - 4, ym); }
    }
    X.slice(1).forEach(function (c) { s.vl(c[0], 20, h, P.line); });
    s.dirty = anyFlash;
  }

  // ================================================================== TAPE
  var tapeOff = 0, tradedRows = [], tradedKey = '';
  /** replay: what traded at each 2-point price, newest 5-minute bar first (the recording keeps volume per price, not single trades) */
  function drawTraded(s, x, w, h, rh) {
    var k = S.day + '|' + S.done.length + '|' + S.tapeMin;
    if (k !== tradedKey) { tradedKey = k; tradedRows = []; for (var i = S.done.length - 1; i >= 0; i--) for (var j = S.done[i].cells.length - 1; j >= 0; j--) { var c = S.done[i].cells[j]; if (c[1] + c[2] >= S.tapeMin) tradedRows.push([S.done[i].hm, c[0], c[2], c[1], i]); } }
    tapeOff = Math.max(0, Math.min(Math.max(0, tradedRows.length - Math.floor((h - rh) / rh)), tapeOff));
    var X = [w * 0.04, w * 0.42, w * 0.69, w * 0.96], hd = rh, mx = 1, first = Math.floor(tapeOff), list = tradedRows.slice(first, first + Math.ceil(h / rh));
    list.forEach(function (r) { mx = Math.max(mx, r[2], r[3]); });
    x.textBaseline = 'middle';
    list.forEach(function (r, q) {
      var y = hd + (q - (tapeOff - first)) * rh, ym = y + rh / 2 + 0.5, win = r[3] >= r[2] ? 1 : -1, strong = Math.max(r[2], r[3]) >= 3 * Math.max(1, Math.min(r[2], r[3])) && r[2] + r[3] >= 20;
      if (r[4] % 2) { x.fillStyle = rgba(P.text, 0.028); x.fillRect(0, y, w, rh); }
      if (strong) { x.fillStyle = win > 0 ? P.up : P.down; x.fillRect(0, y + 2, 3, rh - 4); }
      x.fillStyle = rgba(P.down, 0.16); x.fillRect(X[2] - r[2] / mx * w * 0.22, y + 3, r[2] / mx * w * 0.22 + 4, rh - 6);
      x.fillStyle = rgba(P.up, 0.16); x.fillRect(X[3] - r[3] / mx * w * 0.22, y + 3, r[3] / mx * w * 0.22 + 4, rh - 6);
      x.font = P.font(11, 500); x.textAlign = 'left'; x.fillStyle = P.dim; x.fillText(r[0], X[0], ym);
      x.textAlign = 'right'; x.fillStyle = P.text; x.fillText(T.fmt(r[1], 0), X[1], ym);
      x.font = P.font(11, win < 0 ? 650 : 500); x.fillStyle = P.down; x.fillText(String(r[2]), X[2], ym);
      x.font = P.font(11, win > 0 ? 650 : 500); x.fillStyle = P.up; x.fillText(String(r[3]), X[3], ym);
    });
    x.fillStyle = P.panel2; x.fillRect(0, 0, w, hd); s.hl(hd, 0, w, P.line); x.font = P.font(9, 650); x.fillStyle = P.dim;
    ['BAR', 'PRICE', 'SOLD', 'BOUGHT'].forEach(function (t, q) { x.textAlign = q ? 'right' : 'left'; x.fillText(t, X[q], hd / 2 + 0.5); });
    if (!list.length) { x.textAlign = 'center'; x.font = P.font(13); x.fillText(S.done.length ? 'No price traded that much yet' : 'Press play', w / 2, h / 2); }
  }
  function drawTape(s) {
    if (!s.fit()) return; var x = s.begin(P.panel), w = s.w, h = s.h, rh = P.ph ? 24 : 21, rows = Math.ceil(h / rh);
    if (S.mode === 'replay') { if (!noFlow(s)) drawTraded(s, x, w, h, P.ph ? 24 : 21); return; }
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
  var lenWas = 0;
  /** the whole recorded session in this time frame (3D Flow and the still axes read it) + the VPOC as it stood after each bar */
  function fullSession() {
    var k = S.day + '|' + S.tf + '|' + S.rec.length; if (S.full && S.full.k === k) return;
    var V = S.tf === 5 ? S.rec.slice() : T.aggregate(S.rec, S.tf), lo = Infinity, hi = -Infinity, vol = {}, best = null, poc = [];
    V.forEach(function (b) {
      lo = Math.min(lo, b.l); hi = Math.max(hi, b.h);
      b.cells.forEach(function (c) { vol[c[0]] = (vol[c[0]] || 0) + c[1] + c[2]; if (best == null || vol[c[0]] > vol[best]) best = c[0]; });
      poc.push(best == null ? null : best + S.bucket / 2);
    });
    S.full = { k: k, V: V, vw: T.vwap(V, S.bucket), poc: poc, lo: lo, hi: hi };
  }
  function derive() {
    var bars = S.done.slice(); if (S.forming) bars.push(S.forming);
    S.V = S.tf === 5 ? bars : T.aggregate(bars, S.tf);
    if (S.forming && S.V.length) S.V[S.V.length - 1].forming = true;
    S.vw = T.vwap(S.V, S.bucket); S.cvd = T.cvd(S.V);
    S.prof = T.profile(bars, S.bucket);
    S.imb = S.V.map(function (b) { return b.cells.length ? T.imbalances(b.cells, S.bucket) : null; });
    if (S.mode === 'replay') fullSession();
    if (S.mode === 'replay' && main && main.off < -0.5 && !main.spAuto && S.V.length > lenWas && lenWas) main.off -= S.V.length - lenWas;   // looking back: the view stays where it is while it plays
    lenWas = S.V.length;
    S.needDerived = false; S.derivedAt = performance.now(); window.__tq.ver++;
    dirtyAll();
  }
  function dirtyAll() { [mainS, overS, fpS, fpO, domS, tapeS, flowS].forEach(function (s) { if (s) s.dirty = true; }); }

  // ================================================================== REPLAY: a recorded session, bar by bar (nothing between the bars is made up)
  function replaySeek(pos) {
    var R = S.R, n = S.rec.length; if (!n) return;
    R.pos = Math.max(1, Math.min(n, pos)); var i = Math.floor(R.pos + 1e-6), b = S.rec[i - 1];
    if (S.done.length === i && S.forming === null && S.doneDay === S.day) return false;
    S.done = S.rec.slice(0, i); S.doneDay = S.day; S.forming = null; S.tape = []; S.last = b.c; S.lastSide = 0; S.asofT = b.t + 300; S.needDerived = true; return true;
  }
  function replayStep(dt) {
    var R = S.R; if (!R.playing || !S.rec.length) return false;
    var moved = replaySeek(R.pos + dt * R.speed * BPS);
    if (R.pos >= S.rec.length) playing(false);
    return moved;
  }
  function playing(on) {
    var R = S.R; if (on && R.pos >= S.rec.length) { replaySeek(1); derive(); }
    R.playing = !!on; var b = $('pp'); b.setAttribute('data-on', on ? '1' : '0'); b.setAttribute('aria-label', on ? 'Pause' : R.pos >= S.rec.length ? 'Play the session from the open' : 'Play');
  }
  function dayWords(d) { var t = T.wall(d, '12:00'); if (t == null) return String(d || ''); var x = new Date(t * 1000); return WD[x.getUTCDay()] + ', ' + MO[x.getUTCMonth()] + ' ' + x.getUTCDate(); }
  /** the sessions on file: the one with recorded order flow first, then the days with prices only (replay/index.json) */
  function fillSessions() {
    var sel = $('day'); while (sel.firstChild) sel.removeChild(sel.firstChild);
    S.sessions.forEach(function (d) { var o = document.createElement('option'); o.value = d; o.textContent = dayWords(d) + (d === S.flowDay ? '' : ' (prices)'); sel.appendChild(o); });
    sel.value = S.day;
  }
  var dayTry = 0;
  function openSession(d) {
    playing(false); var my = ++dayTry;
    var show = function (bars) {
      if (my !== dayTry) return; S.day = d; S.rec = bars; S.full = null; S.doneDay = ''; lenWas = 0; domCenter = null; domOff = 0; tapeOff = 0;
      S.levels = S.room && S.room.day === d ? T.levels(S.room) : []; $('day').value = d;
      replaySeek(bars.length); derive(); main.reset(); fpv.reset(); playing(false); quant(); words(true);
    };
    if (d === S.flowDay) { show(S.flowRec); return; }
    load('replay/' + d + '.json').then(function (j) {
      var bars = T.fromOhlc((j && j.bars || []).map(function (r) { return [etWall(+r[0]), r[1], r[2], r[3], r[4]]; })).filter(function (b) { return b.hm >= '09:30' && b.hm < '16:00'; });
      if (bars.length) show(bars); else if (my === dayTry) { $('day').value = S.day; note3d('That day could not load. Showing ' + dayWords(S.day) + '.'); }
    });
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
  function toReplay(why) { S.note = why || ''; S.sessions = S.days2 || []; if (S.flowRec.length) { setMode('replay'); fillSessions(); openSession(S.flowDay); if (why) note3d(why); } else if (S.sessions.length) { setMode('replay'); fillSessions(); openSession(S.sessions[0]); } }

  // ================================================================== DELAYED (only when the switch says 'delayed')
  function delayed() {
    return import('./nqbars.js?v=b5').then(function (B) {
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
  function filters() { var f = FILT[S.mode === 'live' ? 'live' : 'replay']; document.querySelectorAll('.tq-filt button').forEach(function (b, i) { b.setAttribute('data-min', f[i]); b.textContent = i ? f[i] + '+' : 'All'; if (b.getAttribute('aria-pressed') === 'true') S.tapeMin = f[i]; }); }
  function setMode(m) {
    S.mode = m; $('app').setAttribute('data-mode', m);
    var b = $('badge'); b.setAttribute('data-mode', m);
    b.textContent = m === 'live' ? 'Live' : m === 'replay' ? 'Replay' : m === 'delayed' ? 'Delayed ≥ 10 min' : 'Loading';
    $('play').hidden = $('dayBox').hidden = m !== 'replay'; $('app').setAttribute('data-src', m === 'live' ? 'live' : 'replay'); filters();
    $('tapeH').textContent = m === 'replay' ? 'Traded at each price' : 'Time & sales';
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
    return WD[d.getUTCDay()] + ' ' + MO[d.getUTCMonth()] + ' ' + d.getUTCDate() + ' · ' + (S.mode === 'live' ? T.hmsOf(t) : T.hmOf(t)) + ' ET';
  }
  var lastWords = 0;
  function words(force) {
    var now = performance.now(); if (!force && now - lastWords < 250) return; lastWords = now;
    $('asof').textContent = P.ph && S.mode === 'replay' ? T.hmOf(S.asofT || 0) + ' ET' : stamp() + (S.mode === 'live' ? ' · your PC' : '');
    var R = S.R; if (S.mode === 'replay') { var sc = $('scrub'); sc.max = String(Math.max(1, S.rec.length)); if (!scrubbing) sc.value = String(R.pos); sc.setAttribute('aria-valuetext', T.hmOf(S.asofT || 0) + ' ET'); }
    if (S.last != null) {
      $('qLast').textContent = T.fmt(S.last, 2);
      var ref = S.done.length ? S.done[0].o : null, ch = $('qChg');
      if (ref != null) { var dv = S.last - ref; ch.textContent = (dv >= 0 ? '+' : '−') + T.fmt(Math.abs(dv), 2) + ' (' + (dv >= 0 ? '+' : '−') + (Math.abs(dv) / ref * 100).toFixed(2) + '%)'; ch.setAttribute('data-dir', dv > 0 ? '1' : dv < 0 ? '-1' : '0'); }
    }
    session();
    var ds = $('domSub');
    if (ds) ds.textContent = S.mode === 'live' && S.book ? ('Bid ' + T.fmt((S.book.bids[0] || [])[0]) + ' × ' + ((S.book.bids[0] || [])[1] || '–') + ' · Ask ' + T.fmt((S.book.asks[0] || [])[0]) + ' × ' + ((S.book.asks[0] || [])[1] || '–'))
      : S.mode === 'live' ? 'Traded per 2 points · no order book from the PC' : 'What traded, every 2 points';
  }
  var sessKey = '';
  function session() {
    var pr = S.prof, lvw = S.vw.length ? S.vw[S.vw.length - 1] : null, bars = S.done.concat(S.forming ? [S.forming] : []);
    var vol = 0, dl = 0, hi = -Infinity, lo = Infinity, st = 0;
    bars.forEach(function (b) { vol += b.v || 0; dl += b.d || 0; hi = Math.max(hi, b.h); lo = Math.min(lo, b.l); });
    var ib = 0, is = 0; S.imb.forEach(function (m) { if (m) { st += m.buyStacks.length + m.sellStacks.length; ib += Object.keys(m.buy).length; is += Object.keys(m.sell).length; } });
    var rows = [['VWAP', lvw ? T.fmt(lvw.vw) : '–', 'i'], ['± 1 SD', lvw ? T.fmt(lvw.sd, 1) : '–'], ['VPOC', pr && pr.poc != null ? T.fmt(pr.poc) : '–', 'i'], ['VAH / VAL', pr && pr.vah != null ? T.fmt(pr.vah, 0) + ' / ' + T.fmt(pr.val, 0) : '–'],
      ['Δ / vol', vol ? T.signed(dl) + ' / ' + T.kfmt(vol) : '–', dl >= 0 ? 'u' : 'd'], ['Range', isFinite(hi) ? T.fmt(hi - lo, 2) + ' pts' : '–'], ['Imbalance', ib + ' buy / ' + is + ' sell']];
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
    if (!S.levels.length && lvs.length && S.room) li(ul, 'Levels of ' + dayWords(S.room.day), '');
    lvs.forEach(function (l) { li(ul, l.k.toUpperCase() + ' ' + T.fmt(l.px, 2), l.t ? 'hit ' + l.t : 'not hit', { 'data-hit': l.t ? '1' : '0', title: l.label + ': ' + l.read }); });
    // regime
    var rg = S.regime;
    if (rg) {
      $('regime').textContent = ({ calm: 'Normal', busy: 'Bigger', wide: 'Very big' })[rg.regime] || '–';
      $('regime').setAttribute('data-tone', rg.regime === 'calm' ? 'ice' : 'down');
      $('regLine').textContent = rg.atr_today ? 'A 5-minute candle moves about ' + rg.atr_today + ' points; normal is ' + rg.atr_normal + (rg.asof ? ' (' + dayShort(rg.asof) + ')' : '') : '';
      var ser = Array.isArray(rg.atr_series) ? rg.atr_series.map(function (r) { return +r[1]; }).filter(isFinite) : [];
      spark($('cAtr'), ser, { ref: +rg.atr_normal || null });
    }
    // gamma
    if (S.gex) { $('gex').textContent = S.gex.value; $('gex').setAttribute('data-tone', S.gex.neg ? 'down' : 'up'); $('gexLine').textContent = S.gex.read + '. S&P 500, close of ' + dayShort(S.gex.day) + (T.daysApart(S.gex.day, etToday()) > 7 ? ': old, not today' : ''); }
    else $('gexLine').textContent = 'No dealer-gamma reading published';
    // news
    var ev = clear($('evList')), today = etToday(), list = T.econ(S.econ, today).slice(0, 5);
    if (!list.length) li(ev, 'No scheduled news', '');
    list.forEach(function (e) { var it = document.createElement('li'), b = document.createElement('b'), t = document.createElement('span'); b.textContent = e.title.replace(/\s*\([^)]*\)$/, ''); t.textContent = (e.date === today ? 'today' : dayShort(e.date)) + ' ' + e.time; it.setAttribute('data-impact', e.impact); it.appendChild(b); it.appendChild(t); ev.appendChild(it); });
    // draws
    var dr = clear($('drawList')), D = S.draws;
    var pull = T.pulls(D);
    if (pull.length) {
      pull.forEach(function (l) { li(dr, l.above ? '▲ ' + T.fmt(l.px) : '▼ ' + T.fmt(l.px), Math.round(l.p * 100) + '%', { title: l.name }); });
      $('drawNote').textContent = 'Chance NQ touches it, for ' + dayWords(D.for_session);
    } else li(dr, 'No levels published', '');
    // recorded days
    var dy = S.days;
    if (dy && Array.isArray(dy.days) && dy.days.length) {
      var rows = dy.days.slice(-30), ds = rows.map(function (r) { return +r[1] || 0; }), cv = [], acc = 0; ds.forEach(function (v) { acc += v; cv.push(acc); });
      spark($('cDays'), cv, { bars: ds });
      $('daysLine').textContent = 'Last ' + rows.length + ' day sessions: ' + (acc >= 0 ? 'more bought' : 'more sold') + ', ' + T.signed(acc) + ' contracts';
    }
  }
  function dayShort(d) { var t = T.wall(d, '12:00'); if (t == null) return String(d || ''); var x = new Date(t * 1000); return MO[x.getUTCMonth()] + ' ' + x.getUTCDate(); }
  function etToday() { var t = etWall(Date.now() / 1000), d = new Date(t * 1000); return d.toISOString().slice(0, 10); }
  function etMinNow() { var t = etWall(Date.now() / 1000), d = new Date(t * 1000); return { m: d.getUTCHours() * 60 + d.getUTCMinutes(), dow: d.getUTCDay() }; }
  /** trading is off by the owner's word until this day (the PC's own post first, else renaissance/trading_state.json), or '' */
  function pausedUntil() {
    var e = S.lite && S.lite.ep, p = S.pause && S.pause.pause, d = p && etToday() < String(p.until || '') ? String(p.until) : '';
    if (e && e.label && (!e.until || Date.now() / 1000 < +e.until)) return String(e.label);
    var t = d ? T.wall(d, '12:00') : null; if (t == null) return '';
    var x = new Date(t * 1000); return WD[x.getUTCDay()] + ' ' + MO[x.getUTCMonth()] + ' ' + x.getUTCDate();
  }
  function bots() {
    var pu = pausedUntil();
    if (pu) { $('botLine').textContent = 'Trading is paused until ' + pu; $('botSrc').textContent = 'Your decision. No strategy takes a trade; only the small keep-alive trades run.'; return; }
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
    if (S.needDerived && (S.mode === 'replay' || ts - S.derivedAt > 90)) derive();
    main.glide(dt); fpv.glide(dt);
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
    import('./flow3d.js?v=2').then(function (m) {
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
    $('pp').addEventListener('click', function () { playing(!S.R.playing); });
    $('day').addEventListener('change', function () { openSession($('day').value); });
    var lay = $('layBtn'), tog = $('layers'), openLay = function (on) { tog.classList.toggle('open', on); lay.setAttribute('aria-expanded', String(on)); };
    lay.addEventListener('click', function (e) { e.stopPropagation(); openLay(!tog.classList.contains('open')); });
    document.addEventListener('pointerdown', function (e) { if (tog.classList.contains('open') && !tog.contains(e.target) && !lay.contains(e.target)) openLay(false); });
    $('fit').addEventListener('click', function () { main.reset(); });
    $('big').addEventListener('click', function () { var on = $('app').classList.toggle('bigpane'); $('big').setAttribute('aria-pressed', String(on)); $('big').setAttribute('aria-label', on ? 'Show the chart again' : 'Bigger panel'); dirtyAll(); });
    $('spd').addEventListener('click', function () { var i = SPEEDS.indexOf(S.R.speed); S.R.speed = SPEEDS[(i + 1) % SPEEDS.length]; $('spd').textContent = (S.R.speed === 0.5 ? '½' : S.R.speed) + '×'; $('spd').setAttribute('aria-label', 'Replay speed: ' + S.R.speed * BPS + ' bars a second'); });
    var sc = $('scrub');
    sc.addEventListener('input', function () { scrubbing = true; if (S.R.playing) playing(false); if (replaySeek(+sc.value)) derive(); });
    sc.addEventListener('change', function () { scrubbing = false; playing(S.R.playing); });
    // DOM + tape scroll
    var domC = $('cDom');
    domC.addEventListener('wheel', function (e) { e.preventDefault(); domOff += e.deltaY > 0 ? -2 : 2; domS.dirty = true; }, { passive: false });
    domC.addEventListener('dblclick', function () { domOff = 0; domCenter = null; domS.dirty = true; });
    // one finger scrolls the ladder / the list; a double tap goes back to the price / the newest row
    var scroller = function (c, get, set, home) {
      var st = null, tap = 0; c.addEventListener('contextmenu', function (e) { e.preventDefault(); });
      c.addEventListener('pointerdown', function (e) { st = { y: e.clientY, v: get(), m: false }; try { c.setPointerCapture(e.pointerId); } catch (_) { /* old browser */ } });
      c.addEventListener('pointermove', function (e) { if (!st) return; var dy = e.clientY - st.y; if (Math.abs(dy) > 6) st.m = true; if (st.m) set(st.v, dy / (P.ph ? 24 : 21)); });
      c.addEventListener('pointerup', function (e) { if (st && !st.m && e.pointerType !== 'mouse') { var n = performance.now(); if (n - tap < 320) home(); tap = n; } st = null; });
      c.addEventListener('pointercancel', function () { st = null; });
    };
    scroller(domC, function () { return domOff; }, function (v, d) { domOff = v + Math.round(d); domS.dirty = true; }, function () { domOff = 0; domCenter = null; domS.dirty = true; });
    scroller($('cTape'), function () { return tapeOff; }, function (v, d) { tapeOff = Math.max(0, v - (S.mode === 'live' ? Math.round(d) : d)); tapeS.dirty = true; }, function () { tapeOff = 0; tapeS.dirty = true; });
    $('cTape').addEventListener('wheel', function (e) { e.preventDefault(); tapeOff = Math.max(0, Math.min((S.mode === 'live' ? S.tape.length : tradedRows.length) - 5, tapeOff + (e.deltaY > 0 ? 3 : -3))); tapeS.dirty = true; }, { passive: false });
    // phone tabs: one panel at a time (no sideways swipe: a drag on a panel belongs to that panel)
    document.querySelectorAll('.tq-tabs button[data-p]').forEach(function (b) { b.addEventListener('click', function () { setTab(b.getAttribute('data-p')); }); });
    document.addEventListener('keydown', function (e) {
      if (e.target && /input|textarea/i.test(e.target.tagName)) return;
      if (e.key === ' ' && S.mode === 'replay') { e.preventDefault(); $('pp').click(); }
      else if (e.key === '+' || e.key === '=') main.zoomAt(main.L.pw * 0.85, 1.25);
      else if (e.key === '-') main.zoomAt(main.L.pw * 0.85, 0.8);
      else if (e.key === 'Escape' || e.key === '0') main.reset();
    });
    document.addEventListener('visibilitychange', function () { if (!document.hidden) { last = 0; dirtyAll(); } });
    var mo = new MutationObserver(function () { pal(); dirtyAll(); main.lk = ''; quant(); }); mo.observe(ROOT, { attributes: true, attributeFilter: ['data-scheme', 'data-theme'] });
    if (typeof ResizeObserver === 'function') { var ro = new ResizeObserver(function () { [mainS, overS, domS, tapeS, flowS, fpS].forEach(function (s) { if (s) s.fitted = false; }); dirtyAll(); }); ['cMain', 'cDom', 'cTape', 'cFp', 'cCvd'].forEach(function (id) { ro.observe($(id)); }); }
    addEventListener('resize', function () { dirtyAll(); applyPhone(); });
  }
  function phone() { return matchMedia('(max-width: 820px), (max-height: 500px) and (pointer: coarse)').matches; }
  function setTab(id) {
    document.querySelectorAll('.tq-tabs button[data-p]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-p') === id)); });
    document.querySelectorAll('.tq-pane').forEach(function (n) { n.classList.toggle('cur', n.getAttribute('data-p') === id); });
    if (phone()) { Object.keys(visible).forEach(function (k) { visible[k] = k === id; }); dirtyAll(); }
  }
  var wasPhone = null;
  function applyPhone() {
    var ph = phone(); if (ph === wasPhone) return; wasPhone = ph; pal();
    if (ph) { var sel = document.querySelector('.tq-tabs button[data-p][aria-pressed="true"]'); setTab(sel ? sel.getAttribute('data-p') : 'dom'); }
    else Object.keys(visible).forEach(function (k) { visible[k] = k !== 'fp'; });
    if (main) main.reset();
  }

  // ================================================================== boot
  function load(url) { return fetch(url, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  function boot() {
    pal();
    mainS = new Surface($('cMain')); overS = new Surface($('cOver'), true); domS = new Surface($('cDom')); tapeS = new Surface($('cTape')); flowS = new Surface($('cCvd')); fpS = new Surface($('cFp'));
    [mainS, overS, domS, tapeS, flowS, fpS].forEach(function (s) { s.watched = true; });
    main = new Chart(mainS, overS, { vol: true, heat: true, prof: true, vwap: true, lv: true, legend: $('legend'), minSp: 1.6, maxSp: 200, auto: true, onView: function (moved) { $('fit').hidden = !moved; },
      sp0: function () {   // fill the width: n bars + the right pad (profile) + a half-slot margin; capped below the footprint-numbers zoom (62)
        var W = mainS.w || 1200, pw = W - 76, n = (S.mode === 'replay' && S.full ? S.full.V.length : S.V.length) || 40, pr = S.tog.prof && main ? main.profW(pw) : 0;
        var sp = pr ? (pw - pr) / (Math.max(n, phone() ? 12 : 16) + 2.6) : pw / (Math.max(n, phone() ? 12 : 16) + 3.6);
        return Math.max(phone() ? 2.6 : 4, Math.min(phone() ? 34 : 58, sp)); } });
    main.sp = main.opt.sp0();
    fpv = new Chart(fpS, null, { vol: false, heat: false, prof: false, vwap: true, lv: true, focus: true, pad: 0.4, timeH: 20, minSp: 40, maxSp: 400,
      sp0: function () { return Math.max(110, (fpS.w - 60) / 2.4); } });
    fpv.bind($('cFp'));
    wire(); applyPhone(); fpv.sp = fpv.opt.sp0(); paintView();
    requestAnimationFrame(frame);
    // the bots' public status words (the shared NQ feed: the same post every NQ page reads)
    try { if (window.NQ_FEED && window.NQ_FEED.subscribe) window.NQ_FEED.subscribe(function (j) { S.lite = j; S.liteAt = +j.t || 0; bots(); }); } catch (e) { /* no feed */ }
    bots(); setInterval(bots, 30000);
    Promise.all([load('of_strip.json'), load('of_room.json'), load('lit_regime.json'), load('econ_calendar.json'), load('hubs/liquidity.json'), load('of_days.json'), load('hubs/gamma.json'), load('replay/index.json'), load('../renaissance/trading_state.json')])
      .then(function (r) {
        var st = T.parseStrip(r[0]);
        S.room = r[1]; S.regime = r[2]; S.econ = r[3]; S.draws = r[4]; S.days = r[5]; S.gex = T.gamma(r[6]); S.pause = r[8]; bots();
        if (st) { S.rec = S.flowRec = st.bars; S.flowDay = st.day; S.bucket = st.bucket; S.tick = st.tick; S.day = st.day; }
        S.days2 = ((r[7] && r[7].days) || []).map(function (d) { return d.day; }).concat(S.flowDay ? [S.flowDay] : []).filter(function (d, i, a) { return d && a.indexOf(d) === i; }).sort().reverse();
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
      .then(function () { derive(); main.reset(); fpv.reset(); words(true); if (S.v3d) set3d(true, false); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
