/* chartzoom (fx10 lane 6). Mount: <div data-chartzoom></div> (optional data-title="Live chart", data-src="bars.json").
   Draws its OWN overlay chart from the bars the NQ chart page already has (window.NQCHART.S.model: candles {time,open,high,low,close,[volume]},
   lines {kind:entry|stop|target, price}) and never invents numbers. Pages without that model can call el.chartzoom.setData({candles, lines, sample}).
   Pinch / wheel / double-tap zoom with easing, one finger scrubs a crosshair with a glass tooltip, the strip below pans, "3D" tilts the plane back
   like a floor (volume or bar-size columns rise, glowing price trail, entry / stop / target as glowing walls). Pure canvas 2D: no WebGL needed. */
(function () {
  'use strict';
  var GOLD = '#f1c14b', MINT = '#77db89', RED = '#ff5d73', VIO = '#7a7d81', LAV = '#cfd2d6', MUTE = '#929599', PT = 20;   // NQ: $20 a point
  var MAXTILT = 0.86, MINSPAN = 10, FONT = '600 12px system-ui, -apple-system, sans-serif';
  var reduce = false;
  try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* motion on */ }
  function fxOff() {
    if (reduce) return true;
    try { var O = window.OLYMPUS; if (O && O.fx) return O.fx() === 'off'; return localStorage.getItem('jfx') === 'off'; } catch (e) { return false; }
  }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function fmt(p, d) { return Number(p).toLocaleString('en-US', { minimumFractionDigits: d == null ? 2 : d, maximumFractionDigits: d == null ? 2 : d }); }
  function ease(t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function hm(t) { var d = new Date(t * 1000); return pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()); }   // feed times are already shifted to ET
  function dayLbl(t) { var d = new Date(t * 1000); return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getUTCDay()] + ' ' + hm(t); }

  function Chart(host) {
    var me = this;
    me.host = host; me.C = []; me.lines = []; me.sample = false; me.title = host.getAttribute('data-title') || 'NQ price';
    me.left = 0; me.span = 60; me.tl = 0; me.ts = 60;               // viewport (current / target): first visible bar index, bars across
    me.y0 = 0; me.y1 = 1; me.ty0 = 0; me.ty1 = 1;                    // price window (current / target)
    me.tilt = 0; me.ttilt = 0; me.mode3 = false; me.scrub = -1; me.W = 0; me.H = 0; me.dpr = 1;
    me.ptrs = {}; me.visible = false; me.raf = 0; me.last = 0; me.dirty = true; me.intro = 0; me.lastTap = null; me.sig = '';
    me.build();
  }
  var P = Chart.prototype;

  P.build = function () {
    var me = this, h = me.host;
    h.classList.add('czm'); h.textContent = '';
    var head = el('div', 'czm-head'), tt = el('div', 'czm-title', me.title); me.sub = el('small', '', 'Pinch, double-tap, drag to scrub'); tt.appendChild(me.sub);
    me.b3 = el('button', 'czm-btn', '3D'); me.b3.type = 'button'; me.b3.setAttribute('aria-pressed', 'false'); me.b3.setAttribute('aria-label', 'Tilt the chart into 3D');
    me.bi = el('button', 'czm-btn', '+'); me.bi.type = 'button'; me.bi.setAttribute('aria-label', 'Zoom in');
    me.bo = el('button', 'czm-btn', '−'); me.bo.type = 'button'; me.bo.setAttribute('aria-label', 'Zoom out');
    head.appendChild(tt); head.appendChild(me.bo); head.appendChild(me.bi); head.appendChild(me.b3);
    me.stage = el('div', 'czm-stage'); me.cv = el('canvas', 'czm-cv'); me.cv.setAttribute('role', 'img'); me.cv.setAttribute('aria-label', 'Zoomable NQ price chart');
    me.tip = el('div', 'czm-tip'); me.dot = el('div', 'czm-dot'); me.hint = el('div', 'czm-hint', 'Pinch or double-tap to zoom');
    me.msg = el('div', 'czm-msg', 'Waiting for the PC’s bars...'); me.badge = el('div', 'czm-badge', 'SAMPLE'); me.badge.hidden = true;
    me.stage.appendChild(me.cv); me.stage.appendChild(me.dot); me.stage.appendChild(me.tip); me.stage.appendChild(me.hint); me.stage.appendChild(me.badge); me.stage.appendChild(me.msg);
    me.map = el('canvas', 'czm-map'); me.map.setAttribute('aria-label', 'Drag to move along the day');
    me.foot = el('div', 'czm-foot', '');
    h.appendChild(head); h.appendChild(me.stage); h.appendChild(me.map); h.appendChild(me.foot);
    me.g = me.cv.getContext ? me.cv.getContext('2d') : null; me.mg = me.map.getContext ? me.map.getContext('2d') : null;
    if (!me.g) { me.msg.textContent = 'This browser cannot draw the chart.'; return; }
    me.dot.style.display = 'none';
    me.b3.addEventListener('click', function () { me.set3d(!me.mode3); });
    me.bi.addEventListener('click', function () { me.zoomBy(0.5, 0.5 + 0 * me.span); });
    me.bo.addEventListener('click', function () { me.zoomBy(2, 0.5); });
    var s = me.stage;
    s.addEventListener('pointerdown', function (e) { me.down(e); });
    s.addEventListener('pointermove', function (e) { me.move(e); });
    s.addEventListener('pointerup', function (e) { me.up(e); }); s.addEventListener('pointercancel', function (e) { me.up(e, true); });
    s.addEventListener('wheel', function (e) { if (!me.C.length) return; e.preventDefault(); var r = s.getBoundingClientRect(); me.zoomBy(e.deltaY > 0 ? 1.25 : 0.8, (e.clientX - r.left) / r.width); }, { passive: false });
    me.map.addEventListener('pointerdown', function (e) { me.map.setPointerCapture && me.map.setPointerCapture(e.pointerId); me.mapPan(e); });
    me.map.addEventListener('pointermove', function (e) { if (e.buttons || e.pressure > 0) me.mapPan(e); });
    var ro = window.ResizeObserver ? new ResizeObserver(function () { me.resize(); }) : null; if (ro) ro.observe(s); else window.addEventListener('resize', function () { me.resize(); });
    if (window.IntersectionObserver) new IntersectionObserver(function (l) { me.visible = l[l.length - 1].isIntersecting; if (me.visible) me.kick(); }).observe(h); else me.visible = true;
    document.addEventListener('visibilitychange', function () { if (!document.hidden) me.kick(); });
    me.resize();
    me.pull(); me.poll = setInterval(function () { if (me.visible && !document.hidden) me.pull(); }, 2000);
  };

  // ---------------------------------------------------------------- data
  P.pull = function () {
    var me = this, src = me.host.getAttribute('data-src');
    if (me.manual) return;
    try {
      var N = window.NQCHART, m = N && N.S && N.S.model;
      if (m && m.candles && m.candles.length > 5) { me.setData({ candles: m.candles, lines: m.lines || [] }, true); return; }
    } catch (e) { /* page chart not ready */ }
    if (src && !me.fetching && !me.C.length) {
      me.fetching = true;
      fetch(src, { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
        me.fetching = false; var c = j.candles || j.bars; if (c && c.length) me.setData({ candles: c, lines: j.lines || [], sample: !!j.demo }, true);
      }).catch(function () { me.fetching = false; });
    }
  };
  /** d = {candles:[{time,open,high,low,close,volume?}], lines:[{kind,price}], sample?:bool}. Called by the page or by pull(). */
  P.setData = function (d, auto) {
    var me = this, c = (d && d.candles) || [], n = c.length; if (!auto) me.manual = true;
    if (n < 6) return;
    var sig = n + ':' + c[n - 1].time + ':' + c[n - 1].close + ':' + (d.lines || []).length; if (sig === me.sig) return; me.sig = sig;
    var first = !me.C.length, keepEnd = !first && me.tl + me.ts >= me.C.length - 1;
    me.C = c; me.lines = (d.lines || []).filter(function (l) { return l && isFinite(l.price); });
    me.sample = !!d.sample; me.badge.hidden = !me.sample; me.msg.style.display = 'none'; me.dot.style.display = '';
    var haveVol = c.some(function (x) { return x.volume > 0; }); me.vol = haveVol;
    me.vmax = 1; for (var i = 0; i < n; i++) { var v = haveVol ? (c[i].volume || 0) : (c[i].high - c[i].low); if (v > me.vmax) me.vmax = v; }
    me.foot.textContent = (me.sample ? 'Sample data for the lab. ' : '') + (haveVol ? 'Columns = volume. ' : 'Columns = bar size (the feed has no volume). ') + 'NQ is $' + PT + ' a point.';
    var def = Math.min(n, 78);
    if (first) { me.ts = def; me.tl = n - def + 3; me.span = fxOff() ? me.ts : n; me.left = fxOff() ? me.tl : 0; me.intro = fxOff() ? 0 : 1; me.fitY(true); me.sync(true); }
    else if (keepEnd) { me.tl = Math.min(n - me.ts + 3, n); me.fitY(); }
    me.sub.textContent = fmt(c[n - 1].close) + '  ·  ' + hm(c[n - 1].time) + ' ET';
    me.kick();
  };
  P.fitY = function (snap) {
    var me = this, a = Math.max(0, Math.floor(me.tl)), b = Math.min(me.C.length - 1, Math.ceil(me.tl + me.ts)), lo = 1e12, hi = -1e12, i, c;
    for (i = a; i <= b; i++) { c = me.C[i]; if (c.low < lo) lo = c.low; if (c.high > hi) hi = c.high; }
    if (hi <= lo) { hi = lo + 1; }
    var p = (hi - lo) * 0.1; me.ty0 = lo - p; me.ty1 = hi + p;
    if (snap) { me.y0 = me.ty0; me.y1 = me.ty1; }
  };
  P.sync = function () { this.syncBtns(); };
  P.syncBtns = function () { this.b3.setAttribute('aria-pressed', this.mode3 ? 'true' : 'false'); };

  // ---------------------------------------------------------------- view control
  P.set3d = function (on) { this.mode3 = !!on; this.ttilt = on ? MAXTILT : 0; this.syncBtns(); this.hideHint(); this.kick(); };
  P.zoomBy = function (k, fx) {
    var me = this, n = me.C.length; if (!n) return;
    var ns = clamp(me.ts * k, Math.min(MINSPAN, n), n + 6), anchor = me.tl + fx * me.ts;
    me.ts = ns; me.tl = anchor - fx * ns; me.clampView(); me.fitY(); me.hideHint(); me.kick();
  };
  P.clampView = function () { var n = this.C.length; this.tl = clamp(this.tl, -this.ts * 0.2, n - this.ts * 0.8 + 3); };
  P.hideHint = function () { if (this.hint) this.hint.style.opacity = 0; };
  P.mapPan = function (e) {
    var r = this.map.getBoundingClientRect(), n = this.C.length; if (!n) return;
    var f = clamp((e.clientX - r.left) / r.width, 0, 1); this.tl = f * n - this.ts / 2; this.clampView(); this.fitY(); this.scrub = -1; this.kick();
  };
  P.fx = function (e) { var r = this.stage.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top, w: r.width }; };
  P.down = function (e) {
    var me = this; if (!me.C.length) return;
    try { me.stage.setPointerCapture(e.pointerId); } catch (x) { /* ok */ }
    var p = me.fx(e); me.ptrs[e.pointerId] = p; var ids = Object.keys(me.ptrs);
    if (ids.length === 2) { var a = me.ptrs[ids[0]], b = me.ptrs[ids[1]]; me.pin = { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, span: me.ts, mid: ((a.x + b.x) / 2) / p.w, idx: me.tl + (((a.x + b.x) / 2) / p.w) * me.ts }; me.scrub = -1; me.showTip(false); return; }
    var now = performance.now();
    if (me.lastTap && now - me.lastTap.t < 320 && Math.hypot(p.x - me.lastTap.x, p.y - me.lastTap.y) < 34) { me.lastTap = null; me.dbl(p.x / p.w); return; }
    me.lastTap = { t: now, x: p.x, y: p.y }; me.setScrub(p); me.hideHint();
  };
  P.move = function (e) {
    var me = this, id = e.pointerId, p = me.fx(e);
    if (!me.ptrs[id]) { if (e.pointerType === 'mouse' && me.C.length) me.setScrub(p); return; }
    me.ptrs[id] = p;
    var ids = Object.keys(me.ptrs);
    if (ids.length >= 2 && me.pin) {
      var a = me.ptrs[ids[0]], b = me.ptrs[ids[1]], d = Math.hypot(a.x - b.x, a.y - b.y) || 1, mid = ((a.x + b.x) / 2) / p.w;
      me.ts = clamp(me.pin.span * me.pin.d / d, Math.min(MINSPAN, me.C.length), me.C.length + 6); me.tl = me.pin.idx - mid * me.ts; me.clampView(); me.fitY(); me.kick(); return;
    }
    if (me.lastTap && Math.hypot(p.x - me.lastTap.x, p.y - me.lastTap.y) > 10) me.lastTap = null;
    me.setScrub(p);
  };
  P.up = function (e, cancel) {
    var me = this; delete me.ptrs[e.pointerId]; if (Object.keys(me.ptrs).length < 2) me.pin = null;
    if (!Object.keys(me.ptrs).length && (e.pointerType !== 'mouse' || cancel)) { me.scrub = -1; me.showTip(false); me.kick(); }
  };
  P.dbl = function (f) {
    var me = this, n = me.C.length, def = Math.min(n, 78), zoomed = me.ts < def * 0.7;
    if (zoomed || me.ts > def * 1.4) { me.ts = def; me.tl = n - def + 3; }        // double-tap again: back to the normal view
    else { var a = me.tl + f * me.ts; me.ts = Math.max(Math.min(MINSPAN, n), me.ts / 3); me.tl = a - f * me.ts; }
    me.clampView(); me.fitY(); me.hideHint(); me.scrub = -1; me.showTip(false); me.kick();
  };
  P.setScrub = function (p) {
    var me = this, i = Math.round(me.tl + me.unf(p.x, p.y) * me.ts - 0.5); me.scrub = clamp(i, 0, me.C.length - 1); me.kick();
  };
  /** screen x (and y, for the tilted plane) back to the 0..1 position along the time axis */
  P.unf = function (x, y) {
    var me = this, W = me.W, cs = me.cam(), best = 0.5;
    // invert on the plane's centre line is close enough; refine with the row the finger is on
    var lo = 0, hi = 1, k;
    for (k = 0; k < 14; k++) { var m = (lo + hi) / 2, q = me.proj(m, 0.5, 0, cs); if (q[0] < x) lo = m; else hi = m; }
    best = (lo + hi) / 2; void W; void y; return best;
  };

  // ---------------------------------------------------------------- projection
  P.cam = function () { var a = this.tilt; return { c: Math.cos(a), s: Math.sin(a), D: this.W * 1.5 }; };
  /** f 0..1 across, v 0..1 up the plane, z toward the viewer (px) -> [screen x, screen y, scale] */
  P.proj = function (f, v, z, cs) {
    var W = this.W, H = this.H, X = (f - 0.5) * W * 0.9, Y = (v - 0.5) * H * (0.78 + 0.1 * cs.s);
    var yy = Y * cs.c + z * cs.s, zz = Y * cs.s - z * cs.c, sc = cs.D / (cs.D + zz);   // z>0 comes toward the viewer
    return [W / 2 + X * sc, H * (0.5 + 0.02 * cs.s) - yy * sc, sc];
  };

  // ---------------------------------------------------------------- frame loop
  P.kick = function () { var me = this; me.dirty = true; if (!me.raf && me.visible && !document.hidden) { me.last = performance.now(); me.raf = requestAnimationFrame(function (t) { me.frame(t); }); } };
  P.frame = function (t) {
    var me = this; me.raf = 0; var dt = Math.min(0.05, (t - me.last) / 1000 || 0.016); me.last = t;
    var still = fxOff(), k = still ? 1 : 1 - Math.exp(-dt * 11), moving = false;
    function ap(a, b, kk) { var d = b - a; if (Math.abs(d) < 1e-3 * (Math.abs(b) + 1)) return b; moving = true; return a + d * kk; }
    if (me.intro) { me.intro = Math.max(0, me.intro - dt / 1.5); }
    var kv = me.intro ? 1 - Math.exp(-dt * 3.2) : k;
    me.left = ap(me.left, me.tl, kv); me.span = ap(me.span, me.ts, kv); me.y0 = ap(me.y0, me.ty0, k * 0.8); me.y1 = ap(me.y1, me.ty1, k * 0.8);
    me.tilt = ap(me.tilt, me.ttilt, still ? 1 : 1 - Math.exp(-dt * 5.5));
    me.draw();
    me.dirty = false; if (moving || me.intro) me.kick();
  };
  P.resize = function () {
    var me = this, r = me.stage.getBoundingClientRect(); if (!r.width) return;
    var d = Math.min(2, window.devicePixelRatio || 1); me.dpr = d; me.W = r.width; me.H = r.height;
    me.cv.width = Math.round(r.width * d); me.cv.height = Math.round(r.height * d);
    var mr = me.map.getBoundingClientRect(); me.mw = mr.width; me.mh = mr.height; me.map.width = Math.round(mr.width * d); me.map.height = Math.round(mr.height * d);
    me.kick();
  };

  // ---------------------------------------------------------------- drawing
  function poly(g, pts, fill, stroke) {
    g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (var i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]); g.closePath();
    if (fill) { g.fillStyle = fill; g.fill(); } if (stroke) { g.strokeStyle = stroke; g.stroke(); }
  }
  P.vy = function (price) { return 0.2 + 0.74 * (price - this.y0) / ((this.y1 - this.y0) || 1); };   // price -> v on the plane (the lower 20% is the column band)
  P.draw = function () {
    var me = this, g = me.g, W = me.W, H = me.H, C = me.C, n = C.length; if (!g || !W) return;
    var d = me.dpr; g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, W, H); if (!n) return;
    var cs = me.cam(), T = me.tilt / MAXTILT, span = me.span, left = me.left;
    var i0 = Math.max(0, Math.floor(left) - 1), i1 = Math.min(n - 1, Math.ceil(left + span) + 1), i, q, q2;
    function F(i) { return (i + 0.5 - left) / span; }
    var bw = 0.34 / span, full = span < 150;
    // the floor: plane glow, price grid, time grid
    var corners = [me.proj(0, 0, 0, cs), me.proj(1, 0, 0, cs), me.proj(1, 1, 0, cs), me.proj(0, 1, 0, cs)];
    var gr = g.createLinearGradient(0, corners[3][1], 0, corners[0][1]); gr.addColorStop(0, 'rgba(167,172,179,' + (0.04 + 0.04 * T) + ')'); gr.addColorStop(1, 'rgba(167,172,179,' + (0.14 + 0.12 * T) + ')');
    poly(g, corners, gr, null);
    g.lineWidth = 1; g.font = FONT; g.textBaseline = 'middle';
    var step = niceStep((me.y1 - me.y0) / 5), gp;
    for (gp = Math.ceil(me.y0 / step) * step; gp < me.y1; gp += step) {
      var v = me.vy(gp); if (v < 0.2 || v > 0.97) continue; q = me.proj(0, v, 0, cs); q2 = me.proj(1, v, 0, cs);
      g.strokeStyle = 'rgba(190,150,255,' + (0.1 + 0.06 * T).toFixed(3) + ')'; g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(q2[0], q2[1]); g.stroke();
      g.fillStyle = MUTE; g.textAlign = 'left'; g.fillText(fmt(gp, step < 1 ? 2 : 0), q[0] + 4, q[1] - 7);
    }
    var ts = niceTime(span);
    for (i = Math.ceil(i0 / ts) * ts; i <= i1; i += ts) {
      var f = F(i); if (f < 0 || f > 1) continue; q = me.proj(f, 0, 0, cs); q2 = me.proj(f, 1, 0, cs);
      g.strokeStyle = 'rgba(190,150,255,' + (0.07 + 0.06 * T).toFixed(3) + ')'; g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(q2[0], q2[1]); g.stroke();
      if (C[i]) { g.fillStyle = MUTE; g.textAlign = 'center'; g.fillText(hm(C[i].time), q[0], q[1] + 12 + 6 * T); }
    }
    // entry / stop / target walls (behind the bars)
    var wh = H * 0.1 * Math.min(1, T * 1.4);
    for (var li = 0; li < me.lines.length; li++) {
      var L = me.lines[li], col = L.kind === 'target' ? MINT : L.kind === 'stop' ? RED : GOLD, vv = me.vy(L.price); if (vv < 0.02 || vv > 1.05) continue;
      var a = me.proj(0, vv, 0, cs), b = me.proj(1, vv, 0, cs), a2 = me.proj(0, vv, wh, cs), b2 = me.proj(1, vv, wh, cs);
      if (wh > 2) { var wg = g.createLinearGradient(0, a2[1], 0, a[1]); wg.addColorStop(0, rgba(col, 0)); wg.addColorStop(1, rgba(col, 0.42)); poly(g, [a, b, b2, a2], wg, null); }
      g.save(); g.globalCompositeOperation = 'lighter'; g.strokeStyle = rgba(col, 0.28); g.lineWidth = 7; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke();
      g.strokeStyle = rgba(col, 0.95); g.lineWidth = 1.6; g.setLineDash(L.kind === 'entry' ? [6, 5] : []); g.stroke(); g.restore();
      var lab = (L.title || (L.kind === 'target' ? 'Target' : L.kind === 'stop' ? 'Stop' : 'Entry')) + ' ' + fmt(L.price, 2);
      g.textAlign = 'right'; var tw = g.measureText(lab).width + 12; g.fillStyle = 'rgba(4, 5, 7, .78)'; g.fillRect(b[0] - tw - 2, b[1] - 20, tw, 17);
      g.fillStyle = col; g.fillText(lab, b[0] - 8, b[1] - 11);
    }
    // columns (volume, or bar size when the feed has none): they rise toward the viewer as the plane tilts back
    var zmax = H * 0.13;
    for (i = i0; i <= i1; i++) {
      var c = C[i], f0 = F(i), up = c.close >= c.open, vf = ((me.vol ? (c.volume || 0) : (c.high - c.low)) / me.vmax), top = 0.02 + vf * 0.16;
      if (f0 < -0.05 || f0 > 1.05) continue;
      box(g, me, cs, f0 - bw, f0 + bw, 0.02, top, zmax * vf * T, up ? MINT : RED, 0.55, full);
    }
    // candles
    if (full) {
      for (i = i0; i <= i1; i++) {
        c = C[i]; f0 = F(i); if (f0 < -0.05 || f0 > 1.05) continue; up = c.close >= c.open; var col2 = up ? MINT : RED;
        var vo = me.vy(c.open), vc = me.vy(c.close), vh = me.vy(c.high), vl = me.vy(c.low), zt = 5 * T * Math.min(1, 40 / span + 0.4);
        q = me.proj(f0, vl, 0, cs); q2 = me.proj(f0, vh, 0, cs); g.strokeStyle = rgba(col2, 0.85); g.lineWidth = Math.max(1, 1.4 * q[2]);
        g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(q2[0], q2[1]); g.stroke();
        var lo = Math.min(vo, vc), hi = Math.max(vo, vc); if (hi - lo < 0.003) hi = lo + 0.003;
        box(g, me, cs, f0 - bw * 1.1, f0 + bw * 1.1, lo, hi, zt * 2, col2, 0.95, true);
      }
    }
    // glow trail on the closes: wide soft pass + bright core, plus a curtain below it in 3D
    g.save(); g.lineJoin = 'round'; g.lineCap = 'round';
    var pts = [], st = Math.max(1, Math.floor((i1 - i0) / 260));
    for (i = i0; i <= i1; i += st) pts.push(me.proj(F(i), me.vy(C[i].close), 0, cs));
    if (T > 0.02 && pts.length > 1) {
      var cp = []; for (i = i0; i <= i1; i += st) cp.push(me.proj(F(i), me.vy(C[i].close), zmax * 0.35 * T, cs));
      g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]); for (i = cp.length - 1; i >= 0; i--) g.lineTo(cp[i][0], cp[i][1]); g.closePath();
      var cg = g.createLinearGradient(0, cp[0][1] - 40, 0, pts[0][1] + 30); cg.addColorStop(0, 'rgba(122, 125, 129, 0)'); cg.addColorStop(1, 'rgba(167,172,179,' + (0.4 * T).toFixed(3) + ')'); g.fillStyle = cg; g.fill();
    }
    g.globalCompositeOperation = 'lighter';
    var tr = function (w, a) { g.beginPath(); for (var j = 0; j < pts.length; j++) { if (j) g.lineTo(pts[j][0], pts[j][1]); else g.moveTo(pts[j][0], pts[j][1]); } g.lineWidth = w; g.strokeStyle = a; g.stroke(); };
    tr(11, 'rgba(122, 125, 129, .16)'); tr(5, 'rgba(146, 149, 153, .32)'); tr(full ? 1.6 : 2.2, LAV);
    g.restore();
    // crosshair: a glowing plane slice at the scrubbed bar
    var s = me.scrub, ln = C[n - 1], tipOn = false;
    if (s >= 0 && s < n) {
      var fs = F(s), cc = C[s]; q = me.proj(fs, 0, 0, cs); q2 = me.proj(fs, 1, 0, cs); var pc = me.proj(fs, me.vy(cc.close), 0, cs);
      var cx = g.createLinearGradient(0, q2[1], 0, q[1]); cx.addColorStop(0, 'rgba(241,193,75,0)'); cx.addColorStop(.5, 'rgba(241,193,75,.85)'); cx.addColorStop(1, 'rgba(241,193,75,.15)');
      g.strokeStyle = cx; g.lineWidth = 1.5; g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(q2[0], q2[1]); g.stroke();
      var h0 = me.proj(0, me.vy(cc.close), 0, cs), h1 = me.proj(1, me.vy(cc.close), 0, cs); g.strokeStyle = 'rgba(241,193,75,.45)'; g.setLineDash([4, 4]); g.beginPath(); g.moveTo(h0[0], h0[1]); g.lineTo(h1[0], h1[1]); g.stroke(); g.setLineDash([]);
      g.save(); g.globalCompositeOperation = 'lighter'; var rg = g.createRadialGradient(pc[0], pc[1], 0, pc[0], pc[1], 26); rg.addColorStop(0, 'rgba(241,193,75,.7)'); rg.addColorStop(1, 'rgba(241,193,75,0)'); g.fillStyle = rg; g.beginPath(); g.arc(pc[0], pc[1], 26, 0, 6.3); g.fill(); g.restore();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(pc[0], pc[1], 3.5, 0, 6.3); g.fill();
      me.fillTip(cc, s > 0 ? C[s - 1] : null, pc); tipOn = true;
    }
    me.showTip(tipOn);
    // the live dot on the newest bar
    var ld = me.proj(F(n - 1), me.vy(ln.close), 0, cs), lf = F(n - 1);
    if (lf >= 0 && lf <= 1) { me.dot.style.display = ''; me.dot.style.transform = 'translate3d(' + ld[0].toFixed(1) + 'px,' + ld[1].toFixed(1) + 'px,0)'; me.dot.className = 'czm-dot' + (ln.close < ln.open ? ' dn' : ''); } else me.dot.style.display = 'none';
    me.drawMap();
  };
  function box(g, me, cs, fa, fb, va, vb, zh, col, al, full) {
    var a = me.proj(fa, va, 0, cs), b = me.proj(fb, va, 0, cs), c = me.proj(fb, vb, 0, cs), dd = me.proj(fa, vb, 0, cs);
    if (zh > 1.5) {
      var a2 = me.proj(fa, va, zh, cs), b2 = me.proj(fb, va, zh, cs), c2 = me.proj(fb, vb, zh, cs), d2 = me.proj(fa, vb, zh, cs);
      poly(g, [a, b, b2, a2], rgba(col, al * 0.35), null);                                  // the underside you see on a tilted floor
      poly(g, [d2, c2, c, dd], rgba(col, al * 0.3), null);                                   // the sunlit top edge
      var gg = g.createLinearGradient(0, d2[1], 0, a2[1]); gg.addColorStop(0, rgba(col, Math.min(1, al + 0.2))); gg.addColorStop(1, rgba(col, al * 0.55));
      poly(g, [a2, b2, c2, d2], gg, full ? rgba(LAV, 0.35) : null);
    } else poly(g, [a, b, c, dd], rgba(col, al), null);
  }
  function rgba(hex, a) { var n = parseInt(hex.slice(1), 16); return 'rgba(' + (n >> 16) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + a + ')'; }
  function niceStep(r) { var p = Math.pow(10, Math.floor(Math.log10(r || 1))), m = r / p; return (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p; }
  function niceTime(span) { return span < 30 ? 3 : span < 70 ? 6 : span < 150 ? 12 : span < 300 ? 24 : 48; }

  // ---------------------------------------------------------------- tooltip + minimap
  P.fillTip = function (c, prev, pc) {
    var me = this, t = me.tip, chg = c.close - (prev ? prev.close : c.open), up = chg >= 0;
    t.textContent = '';
    var tt = el('div', 't', dayLbl(c.time) + ' ET'), b = el('b', '', fmt(c.close));
    var r1 = el('div', 'r'), r2 = el('div', 'r'), r3 = el('div', up ? 'up' : 'dn', (up ? '+' : '-') + fmt(Math.abs(chg)) + ' pts  ' + (up ? '+$' : '-$') + fmt(Math.abs(chg) * PT, 0) + ' / NQ');
    [['O', c.open], ['H', c.high]].forEach(function (x) { var s = el('span'); s.appendChild(el('i', '', x[0])); s.appendChild(document.createTextNode(fmt(x[1]))); r1.appendChild(s); });
    [['L', c.low], ['C', c.close]].forEach(function (x) { var s = el('span'); s.appendChild(el('i', '', x[0])); s.appendChild(document.createTextNode(fmt(x[1]))); r2.appendChild(s); });
    t.appendChild(tt); t.appendChild(b); t.appendChild(r1); t.appendChild(r2); t.appendChild(r3);
    var w = t.offsetWidth || 160, h = t.offsetHeight || 96, x = clamp(pc[0] - w / 2, 6, me.W - w - 6), y = pc[1] - h - 30; if (y < 6) y = Math.min(pc[1] + 30, me.H - h - 6);
    t.style.transform = 'translate3d(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px,0)';
  };
  P.showTip = function (on) { this.tip.classList.toggle('on', !!on); };
  P.drawMap = function () {
    var me = this, g = me.mg, n = me.C.length, w = me.mw, h = me.mh; if (!g || !w || !n) return;
    var d = me.dpr; g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h);
    var lo = 1e12, hi = -1e12, i, C = me.C; for (i = 0; i < n; i++) { if (C[i].close < lo) lo = C[i].close; if (C[i].close > hi) hi = C[i].close; }
    var st = Math.max(1, Math.floor(n / 220)); g.beginPath();
    for (i = 0; i < n; i += st) { var x = i / (n - 1) * w, y = h - 6 - (C[i].close - lo) / ((hi - lo) || 1) * (h - 12); if (i) g.lineTo(x, y); else g.moveTo(x, y); }
    g.lineJoin = 'round'; g.strokeStyle = LAV; g.lineWidth = 1.5; g.stroke();
    var a = clamp(me.left / n, 0, 1) * w, b = clamp((me.left + me.span) / n, 0, 1) * w;
    g.fillStyle = 'rgba(122, 125, 129, .28)'; g.fillRect(a, 1, Math.max(8, b - a), h - 2); g.strokeStyle = '#acafb3'; g.lineWidth = 1.5; g.strokeRect(a + 0.5, 1.5, Math.max(8, b - a) - 1, h - 3);
  };

  // ---------------------------------------------------------------- mount
  function mount(root) {
    var list = (root || document).querySelectorAll('[data-chartzoom]');
    for (var i = 0; i < list.length; i++) if (!list[i].chartzoom) { try { list[i].chartzoom = new Chart(list[i]); } catch (e) { list[i].textContent = 'The zoom chart could not start.'; } }
  }
  window.CHARTZOOM = { mount: mount, Chart: Chart, version: 1 };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { mount(); }); else mount();
}());
