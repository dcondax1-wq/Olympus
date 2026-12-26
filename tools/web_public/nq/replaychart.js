// REPLAY CHART (lane t-terminal 2026-12-25): the one candle chart + the one set of touch controls of the Replay page and the Replay Trainer.
//   RCHART.touch(cv, o)   one finger slides the chart (it glides on), two fingers zoom, a held finger is the crosshair, a tap clears it, a
//                         double tap goes back to the play head. Up and down still scrolls the page. Mouse: drag, ctrl + wheel, hover.
//                         o = { get() -> { start, n, px }, set(start, n), fit(), cross({ x, y } | null), skip(e) -> true = not ours }
//   RCHART.view()         the bars on screen: { n, start | null (null = follow the play head) }
//   RCHART.paint(cv, o)   the candles, the scales, the crosshair. Returns the scales for the page's own lines.
// Every bar is drawn whole, as it closed: the data holds no path inside a bar, so none is shown. No network, no storage, no markup.
(function () {
  'use strict';
  var HOLD = 320, FONT = 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif';
  var clamp = function (v, a, b) { return Math.max(a, Math.min(b, v)); };

  function touch(cv, o) {
    var pts = new Map(), mode = '', hold = 0, raf = 0, vel = 0, lastX = 0, lastT = 0, x0 = 0, y0 = 0, s0 = null, d0 = 1, anchor = 0, crossOn = false, tapT = 0, wasCross = false;
    cv.style.touchAction = 'pan-y';
    var at = function (e) { var r = cv.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    var stop = function () { cancelAnimationFrame(raf); raf = 0; };
    var cross = function (p) { crossOn = !!p; o.cross(p); };
    function glide() {
      var prev = performance.now(), end = prev + 1400;
      (function f(now) {
        var dt = Math.min(40, now - prev); prev = now; vel *= Math.pow(0.994, dt);
        if (Math.abs(vel) < .02 || now > end) return;
        var s = o.get(); o.set(s.start - vel * dt / s.px, s.n); raf = requestAnimationFrame(f);
      })(prev);
    }
    function pinch() {
      var p = Array.from(pts.values()), mid = (p[0].x + p[1].x) / 2;
      clearTimeout(hold); mode = 'pinch'; if (crossOn) cross(null);
      s0 = o.get(); d0 = Math.max(24, Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y)); anchor = s0.start + mid / s0.px;
    }
    cv.addEventListener('pointerdown', function (e) {
      if (o.skip && o.skip(e)) return;
      stop(); var p = at(e); pts.set(e.pointerId, p);
      if (pts.size === 2) { pinch(); return; }
      if (pts.size > 2) return;
      x0 = p.x; y0 = p.y; lastX = p.x; lastT = performance.now(); vel = 0; s0 = o.get(); wasCross = crossOn; mode = 'wait';
      clearTimeout(hold);
      if (e.pointerType !== 'mouse') hold = setTimeout(function () { if (mode === 'wait') { mode = 'cross'; cross(pts.get(e.pointerId) || p); } }, HOLD);
    });
    cv.addEventListener('pointermove', function (e) {
      var p = at(e);
      if (!pts.has(e.pointerId)) { if (e.pointerType === 'mouse' && !e.buttons && !(o.skip && o.skip(e))) cross(p); return; }
      pts.set(e.pointerId, p);
      if (mode === 'pinch' && pts.size === 2) {
        var q = Array.from(pts.values()), d = Math.max(24, Math.hypot(q[0].x - q[1].x, q[0].y - q[1].y)), mid = (q[0].x + q[1].x) / 2, n = s0.n * d0 / d, w = s0.n * s0.px;
        n = clamp(n, o.min || 12, o.max || 300); o.set(anchor - mid / (w / n), n); return;
      }
      if (mode === 'wait') {
        var dx = Math.abs(p.x - x0), dy = Math.abs(p.y - y0);
        if (dx > 6 && dx >= dy) { mode = 'pan'; clearTimeout(hold); if (crossOn) cross(null); try { cv.setPointerCapture(e.pointerId); } catch (_) { /* gone */ } }
        else if (dy > 9) { mode = 'scroll'; clearTimeout(hold); }
      }
      if (mode === 'pan') {
        var now = performance.now(), dt = Math.max(1, now - lastT);
        vel = vel * .6 + (p.x - lastX) / dt * .4; lastX = p.x; lastT = now;
        o.set(s0.start - (p.x - x0) / s0.px, s0.n);
      } else if (mode === 'cross') cross(p);
    });
    function up(e) {
      if (!pts.delete(e.pointerId)) return;
      clearTimeout(hold);
      if (pts.size) { if (mode === 'pinch') mode = 'done'; return; }
      var m = mode, now = performance.now(); mode = '';
      if (e.type === 'pointercancel') return;
      if (m === 'pan' && now - lastT < 90 && Math.abs(vel) > .15) { glide(); return; }
      if (m !== 'wait') return;
      if (wasCross && e.pointerType !== 'mouse') { cross(null); tapT = 0; return; }
      if (now - tapT < 320) { tapT = 0; o.fit(); } else tapT = now;
    }
    cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
    cv.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse' && !pts.size) cross(null); });
    // the page must not scroll or zoom under a finger that is using the chart
    cv.addEventListener('touchmove', function (e) { if (e.cancelable && (e.touches.length > 1 || mode === 'cross' || mode === 'pan')) e.preventDefault(); }, { passive: false });
    cv.addEventListener('contextmenu', function (e) { if (mode === 'cross') e.preventDefault(); });
    cv.addEventListener('wheel', function (e) {
      var s = o.get(), x = at(e).x;
      if (e.ctrlKey) { e.preventDefault(); stop(); var n = clamp(s.n * Math.exp(e.deltaY * .004), o.min || 12, o.max || 300), a = s.start + x / s.px; o.set(a - x / (s.n * s.px / n), n); }
      else if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) { e.preventDefault(); stop(); o.set(s.start + e.deltaX / s.px, s.n); }
    }, { passive: false });
    return { stop: stop, clear: function () { if (crossOn) cross(null); } };
  }

  function light() { var d = document.documentElement; return (d.getAttribute('data-scheme') || d.getAttribute('data-oly-scheme')) === 'light'; }
  var DARK = { bg: '#050608', grid: 'rgba(160, 180, 205, .09)', text: '#a9b1bb', strong: '#eef1f5', up: '#77db89', down: '#7d858f', win: '#77db89', loss: '#f87171', ice: '#4baff1', winBg: 'rgba(119, 219, 137, .10)', lossBg: 'rgba(239, 68, 68, .11)', tag: '#1b2128' };
  var LIGHT = { bg: '#fbfcfd', grid: 'rgba(30, 60, 95, .10)', text: '#55606c', strong: '#16202b', up: '#17803c', down: '#6d7681', win: '#17803c', loss: '#c42b2b', ice: '#0b6aa6', winBg: 'rgba(23, 128, 60, .10)', lossBg: 'rgba(196, 43, 43, .09)', tag: '#e4e9ef' };
  function palette() { return light() ? LIGHT : DARK; }

  function nice(raw) { var m = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / m; return (f <= 1 ? 1 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * m; }
  var NF = {}, num = function (v, d) { d = d || 0; return (NF[d] = NF[d] || new Intl.NumberFormat('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })).format(v); };   // written on every frame: one formatter a kind

  /** o = { bars [[t, o, h, l, c]], upto (last bar shown), start, n, levels [prices kept in view], ease (eases the price scale while it
   *  plays: a kept object), cross { x, y } | null, hm(t) -> 'HH:MM', under(S), over(S) } */
  function paint(cv, o) {
    var W = Math.max(240, cv.clientWidth), H = cv.clientHeight || 280, dpr = Math.min(3, window.devicePixelRatio || 1), P = palette();
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    var g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.fillStyle = P.bg; g.fillRect(0, 0, W, H);
    var B = o.bars, R = W - 60, top = 46, bot = H - 28, px = R / o.n, a = clamp(Math.floor(o.start), 0, B.length - 1), z = clamp(Math.ceil(o.start + o.n), a, o.upto), k, lo = Infinity, hi = -Infinity;
    for (k = a; k <= z; k++) { lo = Math.min(lo, B[k][3]); hi = Math.max(hi, B[k][2]); }
    (o.levels || []).forEach(function (v) { if (v) { lo = Math.min(lo, v); hi = Math.max(hi, v); } });
    var pad = Math.max(3, (hi - lo) * .07); lo -= pad; hi += pad;
    if (o.ease) { var E = o.ease; if (E.on && isFinite(E.lo)) { lo = E.lo + (lo - E.lo) * .18; hi = E.hi + (hi - E.hi) * .18; } E.lo = lo; E.hi = hi; }
    var X = function (i) { return (i + .5 - o.start) * px; }, Y = function (v) { return bot - (bot - top) * (v - lo) / (hi - lo); };
    var S = { g: g, W: W, H: H, R: R, top: top, bot: bot, px: px, a: a, z: z, X: X, Y: Y, lo: lo, hi: hi, P: P, font: function (w, s) { g.font = w + ' ' + s + 'px ' + FONT; } };
    // price scale
    var step = nice((hi - lo) / Math.max(3, (bot - top) / 58)); g.lineWidth = 1; g.textBaseline = 'middle'; g.textAlign = 'left'; S.font(500, 13);
    for (var v = Math.ceil(lo / step) * step; v <= hi; v += step) { var y = Math.round(Y(v)) + .5; g.strokeStyle = P.grid; g.beginPath(); g.moveTo(0, y); g.lineTo(R, y); g.stroke(); if (y > top - 6 && y < bot + 4) { g.fillStyle = P.text; g.fillText(num(v, step < 1 ? 2 : 0), R + 7, y); } }
    // time scale: round clock times only, never closer than 70 px
    var per = [6, 12, 24, 48, 96].find(function (m) { return m * px >= 70; }) || 96; g.textAlign = 'center';
    for (k = a; k <= Math.min(B.length - 1, Math.ceil(o.start + o.n)); k++) { if (Math.round(B[k][0] / 300) % per) continue; var tx = X(k); if (tx < 20 || tx > R - 18) continue; g.strokeStyle = P.grid; g.beginPath(); g.moveTo(Math.round(tx) + .5, top); g.lineTo(Math.round(tx) + .5, bot); g.stroke(); g.fillStyle = P.text; g.fillText(o.hm(B[k][0]), tx, H - 12); }
    g.save(); g.beginPath(); g.rect(0, 0, R, bot + 2); g.clip();
    if (o.under) o.under(S);
    var cw = Math.max(1, Math.min(18, px * .66));
    for (k = a; k <= z; k++) {
      var b = B[k], up = b[4] >= b[1], cx = X(k); g.strokeStyle = g.fillStyle = up ? P.up : P.down;
      g.beginPath(); g.moveTo(cx, Y(b[2])); g.lineTo(cx, Y(b[3])); g.stroke();
      var yt = Y(Math.max(b[1], b[4])); g.fillRect(cx - cw / 2, yt, cw, Math.max(1, Y(Math.min(b[1], b[4])) - yt));
    }
    if (o.over) o.over(S);
    g.restore();
    // the play head: its price on the scale, one soft light on the newest bar
    var L = B[o.upto], hx = X(o.upto), ly = clamp(Y(L[4]), top, bot);
    if (hx > 0 && hx < R + px) {
      var rg = g.createRadialGradient(hx, ly, 0, hx, ly, 42); rg.addColorStop(0, light() ? 'rgba(11, 106, 166, .22)' : 'rgba(75, 175, 241, .34)'); rg.addColorStop(1, 'rgba(75, 175, 241, 0)');
      g.fillStyle = rg; g.fillRect(Math.max(0, hx - 42), ly - 42, Math.min(R, hx + 42) - Math.max(0, hx - 42), 84);
    }
    g.strokeStyle = P.ice; g.globalAlpha = .55; g.setLineDash([2, 4]); g.beginPath(); g.moveTo(0, ly); g.lineTo(R, ly); g.stroke(); g.setLineDash([]); g.globalAlpha = 1;
    g.fillStyle = P.ice; g.fillRect(R + 1, ly - 11, W - R - 1, 22); g.fillStyle = light() ? '#ffffff' : '#04121d'; g.textAlign = 'left'; S.font(700, 13); g.fillText(num(L[4]), R + 7, ly + .5);
    // the crosshair: the bar under the finger, its time and its four prices
    if (o.cross) {
      var i = clamp(Math.floor(o.start + o.cross.x / px), a, z), c = B[i], xx = X(i), yy = clamp(o.cross.y, top, bot), pv = lo + (bot - yy) / (bot - top) * (hi - lo);
      g.strokeStyle = P.strong; g.globalAlpha = .6; g.setLineDash([4, 4]); g.beginPath(); g.moveTo(xx, top); g.lineTo(xx, bot); g.moveTo(0, yy); g.lineTo(R, yy); g.stroke(); g.setLineDash([]); g.globalAlpha = 1;
      g.fillStyle = P.tag; g.fillRect(R + 1, yy - 11, W - R - 1, 22); g.fillStyle = P.strong; S.font(600, 13); g.fillText(num(pv), R + 7, yy + .5);
      var t = o.hm(c[0]), tw = 52, bx = clamp(xx - tw / 2, 0, R - tw); g.fillStyle = P.tag; g.fillRect(bx, bot + 4, tw, 22); g.fillStyle = P.strong; g.textAlign = 'center'; g.fillText(t, bx + tw / 2, bot + 15.5);
      g.fillStyle = P.bg; g.fillRect(0, 0, W, 40); g.textAlign = 'left'; var tx0 = 12, q = (W - 24) / 4;
      [['O', c[1]], ['H', c[2]], ['L', c[3]], ['C', c[4]]].forEach(function (r, j) { S.font(500, 13); g.fillStyle = P.text; g.fillText(r[0], tx0 + j * q, 21); S.font(600, 13); g.fillStyle = j === 3 ? (c[4] >= c[1] ? P.win : P.loss) : P.strong; g.fillText(num(r[1], 2), tx0 + 14 + j * q, 21); });
    }
    g.textBaseline = 'alphabetic';
    return S;
  }

  /** the bars on screen for a page: follows the play head until a finger moves it; fit() follows again */
  function view(n, total, room) {
    var V = { n: n, base: n, start: null };
    V.at = function (head) { return V.start === null ? clamp(head - V.n + room, -1, Math.max(-1, total() + room - V.n)) : V.start; };
    V.set = function (s, m, head) { V.n = m; var t = total(); V.start = clamp(s, Math.min(0, head + room - m), Math.max(0, Math.min(t, head + 1) - Math.min(8, m / 2))); };
    V.fit = function () { V.start = null; V.n = V.base; };
    return V;
  }

  window.RCHART = { touch: touch, paint: paint, palette: palette, view: view, num: num };
})();
