/* DASH v6 lane "ports": the Data Ports VIEW (dash-ports 2026-12-03), loaded by x-ports.js only when the section mounts (motion budget:
   the Command screen needs only the model + health()). DOM, the SVG patch-bay, the 3D scene via NQX.gl.view, the port cards.
   textContent only. Needs x-ports.js first (NQX.ports._i). */
(function () {
  'use strict';
  var W = window, D = document, SVGNS = 'http://www.w3.org/2000/svg';
  var NQX = W.NQX = W.NQX || {};
  var I = NQX.ports && NQX.ports._i;
  if (!I) return;
  var RANK = I.RANK, LABEL = I.LABEL, PORTS = I.PORTS, evaluate = I.evaluate, score = I.score, loadShared = I.loadShared, streamsShared = I.streamsShared,
    ago = I.ago, clock = I.clock, etMs = I.etMs, sparkFor = I.sparkFor, demoRaw = I.demoRaw;
  // what each port feeds + why it matters (shown on tap; kept here so the Command screen never downloads it)
  var WHY = {
    pc: ['Command, Accounts, System: live money, armed state, the bot\'s verdict.', 'If it goes quiet, nothing on the phone is live: the PC may be off or asleep.'],
    bars: ['Trade chart + cockpit: the last NQ 5-min bars and open trades.', 'Without them the chart is frozen at the last post.'],
    nt: ['The bot\'s orders: every live trade goes through it.', 'Closed or disconnected = no trades, whatever the signals say.'],
    ticks: ['Order-flow research: the tick days behind the order-flow studies.', 'Missed days leave holes no one can record later.'],
    home: ['The first paint of every tab: accounts, board, goals.', 'An old build means first-paint numbers are old until the PC post lands.'],
    brief: ['Command + Market: the day\'s levels, news and headline.', 'Old levels point at yesterday\'s market.'],
    econ: ['Market + the news-day guard: CPI, jobs, FOMC days.', 'A missed news day can put a trade into a 500-pt candle.'],
    week: ['Market + Journal: the week\'s plan and reminders.', 'Last week\'s plan reads as this week\'s.'],
    liq: ['Brain + Market: where dealers want price, the likely draw.', 'Old levels = wrong draw targets.'],
    vol: ['Brain + Market: VIX band (sets the target), the LIT regime, the day bias.', 'The VIX band picks the take-profit: an old band can mean the wrong target.'],
    trades: ['Journal + Perf: every real trade per account.', 'Missing days = the record and $ per month undercount.'],
    review: ['Journal + Perf: the weekly scorecards.', 'An old review misses this week\'s trades.'],
    health: ['System + research: are the NQ / ES / VIX bar files complete?', 'Gaps in the bars make every backtest number wrong.'],
    roll: ['Chart + bot: which NQ contract month the bars and orders use.', 'Around the roll the old month thins out: wrong month = bad fills.'],
    site: ['Every page: the app version the phone runs.', 'An old version can hide a fix that already shipped.']
  };

  // ------------------------------------------------------------------ DOM helpers
  function el(tag, cls, text, attrs) {
    var n = D.createElement(tag); if (cls) n.className = cls; if (text != null && text !== '') n.textContent = String(text);
    if (attrs) Object.keys(attrs).forEach(function (k) { if (attrs[k] != null) n.setAttribute(k, String(attrs[k])); });
    return n;
  }
  function sv(tag, attrs) { var n = D.createElementNS(SVGNS, tag); if (attrs) Object.keys(attrs).forEach(function (k) { n.setAttribute(k, String(attrs[k])); }); return n; }
  function reduced() { try { return W.matchMedia('(prefers-reduced-motion: reduce)').matches || D.documentElement.classList.contains('x-calm'); } catch (e) { return false; } }
  // motion lane's low-power switch (NQX.motion.low() / html.x-lowpower): no loops, a still 3D frame
  function low() { try { return reduced() || D.documentElement.classList.contains('x-lowpower') || !!(NQX.motion && typeof NQX.motion.low === 'function' && NQX.motion.low()); } catch (e) { return false; } }

  function spark(buckets, state) {
    var w = 96, h = 22, s = sv('svg', { viewBox: '0 0 ' + w + ' ' + h, width: w, height: h, 'class': 'xp-spark', 'aria-hidden': 'true' });
    var mx = Math.max.apply(null, buckets.concat([1])), bw = w / buckets.length;
    buckets.forEach(function (v, i) {
      var bh = v ? Math.max(3, (v / mx) * (h - 2)) : 1.5;
      s.appendChild(sv('rect', { x: (i * bw + 0.6).toFixed(1), y: (h - bh).toFixed(1), width: (bw - 1.2).toFixed(1), height: bh.toFixed(1), rx: 1, 'class': v ? 'on' : 'off' }));
    });
    return s;
  }

  // ------------------------------------------------------------------ the patch-bay poster (SVG; the 3D scene sits on top when x-gl is there)
  // v7 FIBER: how a feed's light behaves comes from its REAL age (never decoration): live = fast bright mint pulses (faster the fresher),
  // late / check = slow dim gold, stale = a dark red flicker with no traffic, down = dark, paused / no date = a slow grey breath.
  var CAD = { pc: 900, bars: 900, nt: 900 };   // the stream feeds' cadence (s); the daily ones count by trading days (their state)
  function fiber(p) {
    var f = { mode: 'dark', color: '#2a1d3d', css: 'dark', speed: 0, bright: 0, n: 0 };
    if (p.state === 'live') {
      var fresh = p.age != null && CAD[p.id] ? Math.max(0, Math.min(1, 1 - p.age / (CAD[p.id] * 2.4))) : 0.7;
      f = { mode: 'pulse', color: '#77db89', css: 'live', speed: 0.3 + 0.7 * fresh, bright: 0.6 + 0.4 * fresh, n: fresh > 0.5 ? 3 : 2 };
    } else if (p.state === 'late' || p.state === 'warn') f = { mode: 'pulse', color: '#f1c14b', css: 'late', speed: 0.14, bright: 0.5, n: 1 };
    else if (p.state === 'stale') f = { mode: 'flicker', color: '#ff4d6a', css: 'stale', speed: 0, bright: 0.45, n: 0 };
    else if (p.state === 'paused' || p.state === 'unknown') f = { mode: 'breath', color: '#8a8499', css: 'idle', speed: 0, bright: 0.3, n: 0 };
    return f;
  }

  // v8: a one-shot packet along an SVG fiber (the poster's version of a fetch arriving)
  function svgFire(bayEl, id, bad) {
    if (low()) return;
    var svg = bayEl && bayEl.querySelector('.xp-bay-svg'), path = svg && svg.querySelector('[data-fiber="' + id + '"]'); if (!path) return;
    var dot = sv('circle', { r: 3.4, 'class': 'xp-packet' + (bad ? ' is-bad' : ''), filter: 'url(#xpGlow)' });
    var mo = sv('animateMotion', { dur: '0.9s', begin: 'indefinite', fill: 'freeze', path: path.getAttribute('d') });
    dot.appendChild(mo); path.parentNode.appendChild(dot);
    try { mo.beginElement(); } catch (e) { /* no SMIL */ }
    setTimeout(function () { if (dot.parentNode) dot.parentNode.removeChild(dot); }, 1000);
  }

  // the SVG poster (3D off / before it draws): the same fibers, the same age-driven light
  function bay(list) {
    var W0 = 360, H0 = 300, cx = W0 / 2, cy = H0 / 2, R = 108, n = list.length, calm = low();
    var s = sv('svg', { viewBox: '0 0 ' + W0 + ' ' + H0, 'class': 'xp-bay-svg', role: 'img', 'aria-label': 'Fiber bay: ' + list.filter(function (p) { return p.state === 'live'; }).length + ' of ' + n + ' feeds live' });
    var defs = sv('defs');
    var g = sv('radialGradient', { id: 'xpCore', cx: '50%', cy: '50%', r: '50%' });
    g.appendChild(sv('stop', { offset: '0%', 'stop-color': '#f6f1ff', 'stop-opacity': '1' }));
    g.appendChild(sv('stop', { offset: '30%', 'stop-color': '#f1c14b', 'stop-opacity': '.8' }));
    g.appendChild(sv('stop', { offset: '60%', 'stop-color': '#9d59ee', 'stop-opacity': '.45' }));
    g.appendChild(sv('stop', { offset: '100%', 'stop-color': '#9d59ee', 'stop-opacity': '0' }));
    defs.appendChild(g);
    var bl = sv('filter', { id: 'xpGlow', x: '-50%', y: '-50%', width: '200%', height: '200%' });
    bl.appendChild(sv('feGaussianBlur', { stdDeviation: '2.2', result: 'b' }));
    var mg = sv('feMerge'); mg.appendChild(sv('feMergeNode', { 'in': 'b' })); mg.appendChild(sv('feMergeNode', { 'in': 'SourceGraphic' })); bl.appendChild(mg);
    defs.appendChild(bl); s.appendChild(defs);
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: R, 'class': 'xp-rail' }));
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: R - 30, 'class': 'xp-rail2' }));
    var cables = sv('g', { 'class': 'xp-cables' }), ports = sv('g', { 'class': 'xp-ports' });
    list.forEach(function (p, i) {
      var F = fiber(p), a = -Math.PI / 2 + (2 * Math.PI * i) / n, ca = Math.cos(a), sa = Math.sin(a), x = cx + R * ca, y = cy + R * sa;
      var tw = a + 0.55, mx = cx + R * 0.55 * Math.cos(tw), my = cy + R * 0.55 * Math.sin(tw);
      var d = 'M' + x.toFixed(1) + ' ' + y.toFixed(1) + ' Q' + mx.toFixed(1) + ' ' + my.toFixed(1) + ' ' + cx + ' ' + cy;
      cables.appendChild(sv('path', { d: d, 'class': 'xp-fiber is-' + F.css, 'data-fiber': p.id }));
      if (F.mode === 'pulse' && !calm) {
        var dur = (2.6 / F.speed).toFixed(2);
        for (var k = 0; k < F.n; k++) {
          var dot = sv('circle', { r: (1.6 + 1.6 * F.bright).toFixed(1), 'class': 'xp-pulse is-' + F.css, filter: 'url(#xpGlow)', opacity: F.bright.toFixed(2) });
          dot.appendChild(sv('animateMotion', { dur: dur + 's', repeatCount: 'indefinite', begin: (-(k / F.n) * dur - i * 0.29).toFixed(2) + 's', path: d }));
          cables.appendChild(dot);
        }
      }
      var jack = sv('g', { 'class': 'xp-jack is-' + p.state + ' fx-' + F.css, transform: 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ')', 'data-port': p.id, role: 'button', tabindex: '0', 'aria-label': p.name + ': ' + p.label });
      jack.appendChild(sv('circle', { r: 18, 'class': 'xp-jack-hit' }));   // a 36 px target (+ the label) for the tap
      jack.appendChild(sv('circle', { r: 9.5, 'class': 'xp-jack-ring' }));
      jack.appendChild(sv('circle', { r: 4.4, 'class': 'xp-jack-led' }));
      var t = sv('text', { x: (ca * 22).toFixed(1), y: (sa * 20 + 3).toFixed(1), 'text-anchor': Math.abs(ca) < 0.3 ? 'middle' : ca < 0 ? 'end' : 'start', 'class': 'xp-jack-t' });
      t.textContent = p.short; jack.appendChild(t);
      ports.appendChild(jack);
    });
    s.appendChild(cables);
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: 46, fill: 'url(#xpCore)', 'class': 'xp-core-glow' }));
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: 24, 'class': 'xp-core' }));
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: 32, 'class': 'xp-core-ring' }));
    var sc = score(list), ct = sv('text', { x: cx, y: cy + 5, 'text-anchor': 'middle', 'class': 'xp-core-t' }); ct.textContent = sc.live + '/' + sc.total;
    s.appendChild(ct);
    s.appendChild(ports);
    return s;
  }

  // the 3D fiber bay through the ONE shared engine (x-gl): fibers into a plasma-ish core, light trains whose speed + brightness = the feed's
  // real age, stale fibers flicker dark red. Tap targets are HTML buttons placed at each node's projected screen spot (44 px), so a tap opens
  // the holo detail; the SVG bay stays the poster until the 3D has really drawn.
  function gl3d(host, cardEl, list, changed, onPick) {
    var G = NQX.gl;
    if (!G || typeof G.view !== 'function') return null;
    var box = el('div', 'xp-gl', null, { 'aria-hidden': 'true' }), hot = el('div', 'xp-hot');
    host.appendChild(box); host.appendChild(hot);
    var calm = low(), picked = null, fireFn = null;
    try {
      var v = G.view(box, function (c) {
        var T = c.THREE, h = c.h, root = new T.Group(), n = list.length, R = 1.55, trains = [], flick = [], nodes = [];
        root.rotation.x = -0.55; root.position.y = -0.02; root.scale.setScalar(0.94); c.scene.add(root);
        var core = h.glowSprite('gold', 0.9), coreHalo = h.glowSprite('violet', 2.4);
        var shell = new T.Mesh(new T.IcosahedronGeometry(0.26, 1), h.glowMat('gold', { power: 2.6, intensity: 0.7 }));
        root.add(coreHalo); root.add(core); root.add(shell);
        root.add(h.ribbon(Array.apply(null, Array(73)).map(function (_, i) { var a = i / 72 * Math.PI * 2; return [Math.cos(a) * R, Math.sin(a) * R, 0]; }), { width: 0.09, color: 'violetMid', opacity: 0.9 }));
        list.forEach(function (p, i) {
          var F = fiber(p), a = Math.PI / 2 - (2 * Math.PI * i) / n, x = Math.cos(a) * R, y = Math.sin(a) * R;
          var tw = a - 0.55, mid = new T.Vector3(Math.cos(tw) * R * 0.55, Math.sin(tw) * R * 0.55, 0.18);
          var curve = new T.QuadraticBezierCurve3(new T.Vector3(x, y, 0), mid, new T.Vector3(0, 0, 0));
          var lit = F.mode === 'pulse', cable;
          if (h.fiber) {   // gl v7: a real fiber-optic tube; its pulses = the feed's real age (count, speed, colour from fiber())
            cable = h.fiber(curve.getPoints(10), { radius: lit ? 0.024 : 0.016, color: F.mode === 'flicker' ? '#3a0e1a' : lit ? 'violetDeep' : '#1c1428',
              trail: lit ? 0.05 : 0.08, head: 0.08, pulseColor: F.mode === 'flicker' ? '#ff4d6a' : F.color, speed: calm ? 0 : lit ? F.speed * 0.35 : F.mode === 'flicker' ? 0.035 : 0 });
            cable.setPulses(lit ? Array.apply(null, Array(F.n)).map(function (_, k, A) { return (k / A.length + i * 0.071) % 1; }) : F.mode === 'flicker' ? [(i * 0.13) % 1] : []);
          } else cable = h.ribbon(curve.getPoints(28), { width: lit ? 0.05 : 0.03, color: F.mode === 'flicker' ? '#5a1626' : lit ? 'violet' : 'violetDeep', opacity: lit ? 0.9 : 0.45 });
          root.add(cable);
          var node = h.glowSprite(F.mode === 'dark' ? '#3a1020' : F.color, F.mode === 'flicker' ? 0.7 : 0.62), pip = h.glowSprite(F.color, 0.22);
          node.position.set(x, y, 0.02); pip.position.set(x, y, 0.03); root.add(node); root.add(pip);
          var lab = h.textSprite(p.short, { height: 0.16, color: F.mode === 'flicker' || F.mode === 'dark' ? '#ff5a6e' : '#ebe9f1', weight: 700, glow: F.mode === 'pulse' });
          lab.position.set(x * 1.24, y * 1.24, 0.02); root.add(lab);
          nodes.push({ id: p.id, obj: node, cable: cable, F: F });
          if (F.mode === 'pulse' && !calm && !h.fiber) for (var k = 0; k < F.n; k++) {
            var dot = h.glowSprite(F.color, 0.12 + 0.2 * F.bright); dot.material.opacity = F.bright;
            root.add(dot); trains.push({ dot: dot, curve: curve, off: k / F.n + i * 0.071, sp: F.speed * 0.5 });
          }
          if (F.mode === 'flicker') flick.push({ node: node, cable: cable, seed: i * 1.7 });
          if (F.mode === 'breath') flick.push({ node: node, breath: true, seed: i });
        });
        changed.forEach(function (id) { var nd = nodes.filter(function (x) { return x.id === id; })[0]; if (nd) c.invalidate(h.burst(root, { at: [nd.obj.position.x, nd.obj.position.y, 0.05], color: nd.F.color, count: 40, size: 0.1 }) || 0); });
        // v8: one bright PACKET per real fetch (fiber -> core, ~0.9 s) and a spark burst at the core when it lands; red if the data it brought is stale
        var packets = [], curves = {};
        nodes.forEach(function (nd, i) { var a = Math.PI / 2 - (2 * Math.PI * i) / n, x = Math.cos(a) * R, y = Math.sin(a) * R, tw = a - 0.55;
          curves[nd.id] = new T.QuadraticBezierCurve3(new T.Vector3(x, y, 0), new T.Vector3(Math.cos(tw) * R * 0.55, Math.sin(tw) * R * 0.55, 0.18), new T.Vector3(0, 0, 0)); });
        // gl v8: sparks fly out of the port when its feed really updates (one emitter for the bay; counts scaled by the device tier)
        var em = null;
        if (h.emitter && !calm) { try { em = h.emitter({ preset: 'orders', max: 600, size: 0.09, life: 0.9, speed: 1.1, shape: 'point' }); root.add(em); } catch (e) { em = null; } }
        var nSpark = { high: 40, mid: 24, low: 12 }[(G && G.tier) || 'mid'] || 24;
        fireFn = function (id, bad) {
          var cv = curves[id]; if (!cv || calm) return;
          if (em) { var o0 = cv.getPoint(0); try { c.invalidate(em.burst(nSpark, { color: bad ? '#ff4d6a' : 'mint', at: [o0.x, o0.y, o0.z + 0.05] }) || 0); } catch (e) { /* older engine */ } }
          var col = bad ? '#ff4d6a' : '#c9ffd5', sp = h.glowSprite(col, 0.34); root.add(sp);
          packets.push({ sp: sp, cv: cv, t0: -1, col: col });
          c.invalidate(1400);
        };
        var v3 = new T.Vector3();
        function place(w, hh) {   // HTML tap targets at each node's projected spot
          root.updateMatrixWorld(true);
          nodes.forEach(function (nd, i) {
            v3.setFromMatrixPosition(nd.obj.matrixWorld).project(c.camera);
            var b = hot.children[i]; if (!b) return;
            b.style.left = ((v3.x + 1) / 2 * 100).toFixed(2) + '%'; b.style.top = ((1 - v3.y) / 2 * 100).toFixed(2) + '%';
          });
        }
        list.forEach(function (p) {
          var b = el('button', 'xp-hotspot', null, { type: 'button', 'aria-label': p.name + ': ' + p.label, 'data-port': p.id });
          b.addEventListener('click', function (e) { e.stopPropagation(); onPick(p.id); });
          hot.appendChild(b);
        });
        place();
        return {
          still: calm,
          update: function (dt, t) {
            var s = (t || 0) / 1000;
            for (var pk = packets.length - 1; pk >= 0; pk--) {
              var P = packets[pk]; if (P.t0 < 0) P.t0 = s;
              var u = Math.min(1, (s - P.t0) / 0.9), e = 1 - Math.pow(1 - u, 3);
              P.sp.position.copy(P.cv.getPoint(e)); P.sp.material.opacity = 1 - u * 0.3;
              if (u >= 1) { root.remove(P.sp); if (P.sp.material) P.sp.material.dispose(); packets.splice(pk, 1); h.burst(root, { at: [0, 0, 0.05], color: P.col, count: 22, size: 0.08, speed: 1.1, life: 0.6 }); }
            }
            shell.rotation.y = s * 0.5; shell.rotation.x = s * 0.2;
            coreHalo.scale.setScalar(2.4 + Math.sin(s * 1.4) * 0.14);
            for (var i = 0; i < trains.length; i++) { var q = trains[i]; q.dot.position.copy(q.curve.getPoint((s * q.sp + q.off) % 1)); }
            for (var j = 0; j < flick.length; j++) {
              var f = flick[j];
              if (f.breath) { f.node.material.opacity = 0.35 + 0.25 * Math.sin(s * 0.8 + f.seed); continue; }
              var on = Math.sin(s * 23 + f.seed) * Math.sin(s * 7.3 + f.seed * 3) > 0.2;   // an irregular dark-red flicker
              f.node.material.opacity = on ? 0.85 : 0.25;
            }
            if (picked) for (var k = 0; k < nodes.length; k++) nodes[k].obj.scale.setScalar(nodes[k].id === picked ? 0.95 + Math.sin(s * 6) * 0.08 : (nodes[k].F.mode === 'flicker' ? 0.7 : 0.62));
          },
          resize: function () { place(); },
          dispose: function () {}
        };
      }, {
        host: cardEl, still: calm, fx: { bloom: 0.55, threshold: 0.72 },
        poster: function () { host.classList.remove('is-3d'); return function () { check(0); }; }
      });
      var check = function (n) {
        n = n || 0;
        if (!box.isConnected) return;
        var drawn = !!(v && v.frames > 0) || box.classList.contains('nqgl-drawn');
        if (drawn && v.quality !== 'off') host.classList.add('is-3d'); else { host.classList.remove('is-3d'); if (n < 8) setTimeout(function () { check(n + 1); }, 700); }
      };
      if (G.ready && G.ready.then) G.ready.then(function (r) { if (r && r.quality && r.quality !== 'off') check(0); });
      box.addEventListener('nqx-gl-drawn', function () { check(0); });
      return {
        pick: function (id) { picked = id; try { v.invalidate(1500); } catch (e) { /* still */ } },
        fire: function (id, bad) { if (fireFn) fireFn(id, bad); },
        dispose: function () { try { v.remove(); } catch (e) { /* gone */ } [box, hot].forEach(function (x) { if (x.parentNode) x.parentNode.removeChild(x); }); }
      };
    } catch (e) { [box, hot].forEach(function (x) { if (x.parentNode) x.parentNode.removeChild(x); }); return null; }
  }

  // the HOLO detail: a floating glass panel over the bay (HUD corners, an edge light sweep, mono micro-labels); one at a time
  function holo(host, p, now, state, onClose) {
    var old = host.querySelector('.xp-holo'); if (old) old.parentNode.removeChild(old);
    var F = fiber(p), wy = WHY[p.id] || ['', ''];
    var panel = el('div', 'xp-holo fx-' + F.css, null, { role: 'dialog', 'aria-label': p.name + ' detail' });
    var DK = DZ();
    if (!(DK && DK.holo)) {
      ['tl', 'tr', 'bl', 'br'].forEach(function (k) { panel.appendChild(el('i', 'xp-hud xp-hud--' + k, null, { 'aria-hidden': 'true' })); });
      panel.appendChild(el('i', 'xp-sweep', null, { 'aria-hidden': 'true' }));
    }
    var top = el('div', 'xp-holo-top');
    top.appendChild(el('span', 'xp-mono', 'PORT ' + p.short));
    top.appendChild(pillOf(p));
    var x = el('button', 'xp-holo-x', '×', { type: 'button', 'aria-label': 'Close' });
    x.addEventListener('click', function (e) { e.stopPropagation(); panel.parentNode && panel.parentNode.removeChild(panel); onClose(); });
    top.appendChild(x);
    panel.appendChild(top);
    panel.appendChild(el('div', 'xp-holo-name', p.name));
    var row = el('div', 'xp-holo-row'); row.appendChild(ageChip(p, now, state.demo)); row.appendChild(el('span', 'xp-holo-cad', p.cadence)); panel.appendChild(row);
    panel.appendChild(el('p', 'xp-holo-val', p.value || '—'));
    var kv = function (k, v) { if (!v) return; var r = el('div', 'xp-holo-kv'); r.appendChild(el('span', 'xp-mono', k)); r.appendChild(el('span', '', v)); panel.appendChild(r); };
    kv('FEEDS', wy[0]); kv('WHY', wy[1]);
    if (p.parts) kv('PARTS', p.parts.map(function (q) { return q.k + ' ' + (q.date || '—') + ' ' + LABEL[q.state]; }).join(' · '));
    if (p.notes && p.notes[0] && (p.value || '').indexOf(p.notes[0].slice(0, 30)) < 0 && !(p.state === 'paused')) kv('NOTE', p.notes[0]);
    var light = F.mode === 'pulse' ? (F.css === 'live' ? 'mint pulses, ' + Math.round(F.speed * 100) + '% speed (fresher = faster)' : 'slow gold pulse: one beat behind') :
      F.mode === 'flicker' ? 'dark red flicker: no traffic since ' + (p.date || 'its last date') : F.mode === 'breath' ? 'grey breath: ' + (p.state === 'paused' ? 'paused on purpose' : 'no date on it') : 'dark: nothing arrives';
    kv('LIGHT', light);
    kv('SOURCE', p.src);
    host.appendChild(panel);
    if (DK && DK.holo) { try { DK.holo(panel, { z: 3 }); panel.classList.add('xp-holo--kit'); if (DK.scan) DK.scan(panel); } catch (e) { /* ours stays */ } }
    return panel;
  }

  // ------------------------------------------------------------------ the section
  // x-design v6 (NQX.design) when the page has it; the lane's own look otherwise (never blank)
  function DZ() { return NQX.design && NQX.design.card ? NQX.design : null; }
  var ICON = { pc: 'cpu', bars: 'trendUp', nt: 'link', ticks: 'bolt', home: 'layers', brief: 'news', econ: 'calendar', week: 'calendar', liq: 'target',
    vol: 'flame', trades: 'wallet', review: 'grid', health: 'shield', roll: 'refresh', site: 'wifi' };
  var PILLS = { live: 'go', late: 'wait', warn: 'wait', stale: 'halt', down: 'halt', unknown: 'off', paused: 'off' };
  function icon(name) { var d = DZ(); return d && d.icon ? d.icon(name) : null; }
  // the ONE age chip (design's), forced to this port's own verdict so chip and pill never disagree
  function ageChip(p, now, demo) {
    var d = DZ(), ms = p.age != null ? now - p.age * 1000 : null;
    if (demo) return d && d.age ? d.age(ms, { demo: true }).el : el('span', 'xp-age', 'DEMO');
    if (ms == null && p.day) ms = etMs(p.day, 16, 0);
    if (!d || !d.age) return el('span', 'xp-age', p.age != null ? ago(p.age) + ' old' : p.date || 'age —');
    if (p.state === 'down' || p.state === 'unknown') return d.age(null, { now: now }).el;
    var o = p.state === 'live' ? { fresh: 1e12, stale: 1e12 } : p.state === 'stale' ? { fresh: 0, stale: 0 } : { fresh: 0, stale: 1e12 };
    o.now = now;
    if (p.date) o.label = function (lvl) { return p.state === 'paused' ? 'since ' + p.date : lvl === 'stale' ? 'STALE ' + p.date : lvl === 'live' ? 'LIVE' : p.age != null ? ago(p.age) : p.date; };   // words follow the level the chip shows
    var a = d.age(ms, o);
    // an older x-design without {label}: put the same words on it ourselves (level + colour stay the helper's)
    if (o.label && a.el && typeof o.label === 'function') { var want = o.label(a.level || a.el.getAttribute('data-age'), ms, now); if (want && a.el.textContent !== want) a.el.textContent = want; }
    return a.el;
  }
  function pillOf(p) { var d = DZ(); return d && d.pill ? stamp(d.pill(PILLS[p.state] || 'off', LABEL[p.state], { sm: true }), p.state) : el('span', 'xp-tag is-' + p.state, p.label); }

  function frame(f) { return W.requestAnimationFrame ? W.requestAnimationFrame(f) : setTimeout(f, 16); }
  function stamp(n, st) { n.classList.add('xp-pill', 'is-' + st); return n; }

  function render(host, list, state) {
    var sc = score(list), now = state.now(), d = DZ();
    // a REDRAW builds off screen and swaps in one go when complete (motion: no layout shift); the first paint builds in place
    var redraw = host.childNodes.length > 0 && !host.querySelector('[aria-busy="true"], .is-loading'), root = redraw ? el('div') : host;
    if (!redraw) host.textContent = '';
    var sub = sc.live + ' of ' + sc.total + ' feeds live';
    if (d && d.sechead && state.sechead) root.appendChild(d.sechead({ icon: 'ports', title: 'Data Ports', sub: sub }));   // the page's panel has its own title
    // the health score
    var big = el('div', 'xp-score');
    var n = el('span', 'xp-score-n x-num is-' + (sc.live === sc.total ? 'live' : sc.worst));
    if (d && d.decode) d.decode(n, String(sc.live)); else if (d && d.odometer) d.odometer(n, String(sc.live));
    if (n.textContent !== String(sc.live)) n.textContent = String(sc.live);   // an odometer that leaves 0-9 strips in the text: plain number instead
    n.setAttribute('data-n', String(sc.live)); n.setAttribute('aria-label', sc.live + ' of ' + sc.total + ' feeds live');
    big.appendChild(n); big.appendChild(el('span', 'xp-score-of', 'of ' + sc.total));
    big.appendChild(el('span', 'xp-score-t', 'feeds live'));
    var chips = el('div', 'xp-chips');
    ['late', 'warn', 'stale', 'down', 'unknown', 'paused'].forEach(function (k) {
      if (!sc.counts[k]) return;
      var t = sc.counts[k] + ' ' + LABEL[k].toLowerCase();
      chips.appendChild(d && d.pill ? stamp(d.pill(PILLS[k], t, { sm: true }), k) : el('span', 'xp-chip is-' + k, t));
    });
    if (!chips.childNodes.length) chips.appendChild(d && d.pill ? d.pill('go', 'every feed on time', { sm: true }) : el('span', 'xp-chip is-live', 'every feed on time'));
    var asof = el('div', 'xp-asof', state.demo ? 'DEMO data: made-up feeds to show every state' : 'Checked ' + clock(now) + ' · each feed judged by its own date');
    var head;
    if (d) {
      var hc = d.card({ title: 'Feed health', icon: 'ports', tilt: true, z: 3, live: true, micro: list.length + ' FEEDS', cls: 'xp-head', demo: !!state.demo, body: [big, chips, asof] });
      head = hc.el; state.headCard = hc;
    }
    else { head = el('div', 'xp-head x-card'); head.appendChild(el('div', 'x-k xp-k', state.demo ? 'Data ports · DEMO' : 'Data ports')); head.appendChild(big); head.appendChild(chips); head.appendChild(asof); }
    root.appendChild(head);
    // the patch-bay
    var bayEl = el('div', 'xp-bay', null, { 'data-xp-bay': '1' }); state.bayEl = bayEl;   // fixed height: the SVG lands a frame later with no layout jump
    var bayCard = d ? d.card({ title: 'Fiber bay', icon: 'link', z: 2, tilt: true, cls: 'xp-bay-card', body: [bayEl] }).el : (function () { bayEl.classList.add('x-card'); return bayEl; })();
    root.appendChild(bayCard);
    if (d && d.parallax) { try { d.parallax(bayCard, 0.04); } catch (e) { /* v6 kit */ } }
    var oldView = state.view;
    var dropOld = function () { if (oldView && oldView.dispose) { try { oldView.dispose(); } catch (e) { /* gone */ } } oldView = null; };
    if (!redraw) dropOld();
    var prev = state.prevStates || {}, changed = list.filter(function (p) { return prev[p.id] && (prev[p.id] !== p.state + p.value); }).map(function (p) { return p.id; });
    state.prevStates = {}; list.forEach(function (p) { state.prevStates[p.id] = p.state + p.value; });
    if (changed.length && d && d.scan) { try { d.scan(head); d.scan(bayCard); } catch (e) { /* v6 kit */ } }   // a refresh with news: one scan line + edge sweep
    state.view = null;
    var pick = function (id) {   // a fiber / jack tap = the holo detail over the bay
      var p = list.filter(function (x) { return x.id === id; })[0]; if (!p) return;
      state.picked = id; holo(bayEl, p, now, state, function () { state.picked = null; if (state.view && state.view.pick) state.view.pick(null); });
      if (state.view && state.view.pick) state.view.pick(id);
    };
    bayEl.addEventListener('click', function (e) {
      var j = e.target && e.target.closest ? e.target.closest('[data-port]') : null; if (j) pick(j.getAttribute('data-port'));
    });
    bayEl.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' && e.key !== ' ') return; var j = e.target && e.target.closest ? e.target.closest('[data-port]') : null; if (j) { e.preventDefault(); pick(j.getAttribute('data-port')); }
    });
    // the ports, worst first
    // motion round 2: the cards + bay first; the port rows over the next frames (one group per frame), never one long task
    // motion round 6: frame 1 = the cards; then the SVG bay alone; then rows, at most 4 per frame; the 3D view when the page is idle
    var gen = state.gen = (state.gen || 0) + 1, tasks = [];
    tasks.push(function () { bayEl.appendChild(bay(list)); if (state.picked) pick(state.picked); });
    var GROUPS = [['down', 'Down'], ['stale', 'Stale'], ['late', 'Late or check'], ['unknown', 'No date'], ['paused', 'Paused on purpose'], ['live', 'Live']];
    GROUPS.forEach(function (g) {
      var ps = list.filter(function (p) { return g[0] === 'late' ? p.state === 'late' || p.state === 'warn' : p.state === g[0]; });
      if (!ps.length) return;
      var grid = null;
      for (var i = 0; i < ps.length; i += 4) (function (chunk, first) {
        tasks.push(function () {
          if (first) {
            var sec = el('div', 'xp-group is-' + g[0]);
            sec.appendChild(el('div', 'xp-group-h', g[1] + ' · ' + ps.length));
            grid = el('div', 'xp-list', null, { role: 'list', 'aria-label': g[1] });
            sec.appendChild(grid); root.appendChild(sec);
          }
          chunk.forEach(function (p) { grid.appendChild(portCard(p, now, state)); });
        });
      })(ps.slice(i, i + 4), i === 0);
    });
    // motion (CLS): the footer goes in LAST, after every row (nothing below the rows ever moves); a redraw holds the old height until it is full
    tasks.push(function () {
      root.appendChild(el('p', 'xp-foot', 'LIVE on cadence · LATE one beat behind · STALE older, with its date · DOWN did not load.'));
      if (redraw) { dropOld(); host.textContent = ''; while (root.firstChild) host.appendChild(root.firstChild); }
    });
    tasks.push(function () {
      var go = function () { if (state.gen === gen && bayEl.isConnected) state.view = gl3d(bayEl, bayCard, list, changed, pick); if (state.picked && state.view) state.view.pick(state.picked); };
      if (W.requestIdleCallback) W.requestIdleCallback(go, { timeout: 1200 }); else setTimeout(go, 200);
    });
    frame(function next() { if (state.gen !== gen || !tasks.length) return; tasks.shift()(); if (tasks.length) frame(next); });
  }

  // one 52 px row per port: icon · name (+ cadence) · the age chip · the state pill; the last value + why behind a tap
  function portCard(p, now, state) {
    var c = el('div', 'xp-port is-' + p.state, null, { role: 'listitem', 'data-port': p.id, 'data-state': p.state });
    var btn = el('button', 'xp-port-btn', null, { type: 'button', 'aria-expanded': state.open[p.id] ? 'true' : 'false' });
    var ic = icon(ICON[p.id] || 'ports');
    if (ic) { var iw = el('span', 'xp-ico is-' + p.state, null, { 'aria-hidden': 'true' }); iw.appendChild(ic); btn.appendChild(iw); }
    else btn.appendChild(el('span', 'xp-led is-' + p.state, null, { 'aria-hidden': 'true' }));
    var nm = el('span', 'xp-port-nm');
    nm.appendChild(el('span', 'xp-port-name', p.name));
    nm.appendChild(el('span', 'xp-cad', p.cadence));
    btn.appendChild(nm);
    if (state.demo || (p.state !== 'down' && p.state !== 'unknown')) btn.appendChild(ageChip(p, now, state.demo));   // DOWN / NO DATE: the pill alone (one mark)
    // the chip already says LIVE / STALE <date>; a pill only where it adds the state word (LATE, CHECK, DOWN, NO DATE): no doubled badges
    if (p.state !== 'live' && p.state !== 'stale') btn.appendChild(pillOf(p));
    c.appendChild(btn);
    var more = el('div', 'xp-more'); more.hidden = !state.open[p.id];
    more.appendChild(el('p', 'xp-val', p.value || '—'));
    if (p.arrivals && p.arrivals.length) { var sp = el('div', 'xp-sp'); sp.appendChild(spark(sparkFor(p.arrivals, now), p.state)); sp.appendChild(el('span', '', p.arrivals.length + ' posts in 70 min')); more.appendChild(sp); }
    var wy = WHY[p.id] || ['', ''];
    more.appendChild(rowKV('Feeds', wy[0]));
    more.appendChild(rowKV('Why', wy[1]));
    if (p.parts) more.appendChild(rowKV('Parts', p.parts.map(function (x) { return x.k + ' ' + (x.date || '—') + ' ' + LABEL[x.state]; }).join(' · ')));
    p.notes.forEach(function (t) { more.appendChild(rowKV('Note', t)); });
    more.appendChild(rowKV('Source', p.src + (p.unknownCadence ? ' · cadence not written down' : '')));
    c.appendChild(more);
    btn.addEventListener('click', function () {
      state.open[p.id] = !state.open[p.id]; more.hidden = !state.open[p.id]; btn.setAttribute('aria-expanded', state.open[p.id] ? 'true' : 'false');
    });
    return c;
  }
  function rowKV(k, v) { var r = el('div', 'xp-kv'); r.appendChild(el('span', 'xp-kv-k', k)); r.appendChild(el('span', 'xp-kv-v', v)); return r; }

  function skeleton(root) {
    root.textContent = '';
    var d = DZ();
    if (d && d.card) { root.appendChild(d.card({ title: 'Feed health', icon: 'ports', busy: true, skel: ['big', 'line'] }).el); root.appendChild(d.card({ title: 'Fiber bay', icon: 'link', busy: true, skel: ['big', 'big'] }).el); return; }
    var h = el('div', 'xp-head x-card is-loading'); h.appendChild(el('div', 'x-k xp-k', 'Data ports')); h.appendChild(el('div', 'xp-score', '…')); h.appendChild(el('div', 'xp-asof', 'Reading ' + PORTS.length + ' feeds'));
    root.appendChild(h);
    root.appendChild(el('div', 'xp-bay x-card is-loading'));
  }

  function mount(el0, ctx) {
    if (!el0) return null;
    ctx = ctx || {};
    var root = el('div', 'x-root xp-root' + (DZ() ? '' : ' xp-nokit')); el0.textContent = ''; el0.appendChild(root);
    var state = { open: {}, view: null, raw: null, sechead: !!ctx.sechead, now: function () { return ctx.now ? +ctx.now : Date.now(); } };
    // redraw only when a port's state / value / day changed (the minute tick must not rebuild the bay or the 3D view for nothing)
    var draw = function (force) {
      var list = evaluate(state.raw, state.now()), sig = list.map(function (p) { return p.id + p.state + p.label + p.value + (p.arrivals ? p.arrivals.length : ''); }).join('|');
      if (!force && sig === state.sig) return;
      state.sig = sig; render(root, list, state); pushUpdates(list);
    };
    // v8: every real fetch that brings a feed sends one packet down its fiber (red if what it brought is stale / down / paused)
    var KEY2PORT = { home: ['home'], brief: ['brief'], econ: ['econ'], week: ['week'], liq: ['liq'], vol: ['vol'], regime: ['vol'], bias: ['vol'], trades: ['trades'],
      review: ['review'], health: ['health'], dec: ['roll'], site: ['site'], lite: ['pc', 'nt', 'ticks'], bars: ['bars'] };
    var fire = function (keys, delay) {
      var ids = []; keys.forEach(function (k) { (KEY2PORT[k] || []).forEach(function (id) { if (ids.indexOf(id) < 0) ids.push(id); }); });
      if (!ids.length || low()) return;
      var byId = {}; evaluate(state.raw, state.now()).forEach(function (p) { byId[p.id] = p; });
      setTimeout(function () {
        ids.forEach(function (id, i) { setTimeout(function () {
          var p = byId[id], bad = !p || p.state === 'stale' || p.state === 'down' || p.state === 'paused';
          if (state.view && state.view.fire && state.bayEl && state.bayEl.classList.contains('is-3d')) state.view.fire(id, bad); else svgFire(state.bayEl, id, bad);
        }, i * 90); });
      }, delay || 0);
    };
    // v8: the Updates spot (system lane, NQX.updates.push) gets ONE plain item per stale / down port (paused = info); we never draw our own banner
    var pushed = {};
    var pushUpdates = function (list) {
      var U = NQX.updates; if (!U || typeof U.push !== 'function' || state.demo) return;
      list.forEach(function (p) {
        var k = 'ports:' + p.id, bad = p.state === 'stale' || p.state === 'down', info = p.state === 'paused';
        if (!bad && !info) { if (pushed[k]) { delete pushed[k]; if (typeof U.clear === 'function') { try { U.clear(k); } catch (e) { /* older API */ } } } return; }
        var txt = p.name + (p.state === 'down' ? ' is down: ' + (p.value || 'it did not load.') : p.state === 'paused' ? ' paused since ' + (p.date || '—') + ' (on purpose)' : ' stale since ' + (p.date || '—'));
        if (pushed[k] === txt) return;
        pushed[k] = txt;
        var t = p.age != null ? Math.round(state.now() / 1000 - p.age) : Math.round(state.now() / 1000);
        try { U.push({ t: t, lvl: bad ? 'bad' : 'info', k: k, src: 'ports', txt: txt.length > 120 ? txt.slice(0, 119) + '…' : txt }); } catch (e) { /* the spot is not ready */ }
      });
    };
    W.addEventListener('nqx-updates-ready', function () { pushed = {}; if (state.raw) pushUpdates(evaluate(state.raw, state.now())); });
    if (ctx.demo) { state.demo = true; state.raw = demoRaw(state.now()); draw(); return api(); }   // DEMO: no fetch at all
    if (ctx.raw) { state.raw = ctx.raw; draw(); return api(); }
    skeleton(root);
    loadShared(ctx).then(function (raw0) {
      var raw = {}; Object.keys(raw0).forEach(function (k) { raw[k] = raw0[k]; });
      state.raw = raw; frame(function () { draw(); });   // its own frame, not inside the fetch callback (motion round 6)
      fire(Object.keys(raw).filter(function (k) { return raw[k] != null; }), 1600);
      var go = function () {
        streamsShared(ctx).then(function (s) {
          if (s.bars) state.raw.bars = s.bars; else if (state.raw.bars === undefined) state.raw.bars = null;
          state.raw.arrivals = s.arrivals || {}; draw(); if (s.bars) fire(['bars'], 400);
        });
      };
      if (ctx.noStreams) { if (state.raw.bars === undefined) state.raw.bars = null; draw(); return; }
      if (W.requestIdleCallback) W.requestIdleCallback(go, { timeout: 1500 }); else setTimeout(go, 300);
    });
    // a newer PC post (NQ_FEED) refreshes the PC + NT ports in place
    var F = ctx.feed && ctx.feed.pc || W.NQ_FEED;
    if (F && typeof F.on === 'function') { try { F.on(function (l) { if (l && state.raw) { var nw = !state.raw.lite || l.t !== state.raw.lite.t; state.raw.lite = l; draw(); if (nw) fire(['lite'], 200); } }); } catch (e) { /* no events */ } }
    // v8: re-read the files every 5 min while the section is on screen (the 60 s shared cache keeps it to one fetch per file); each answer = a packet
    var refetch = setInterval(function () {
      if (D.hidden || !state.raw || ctx.raw || ctx.demo || !root.isConnected) return;
      loadShared(ctx).then(function (raw0) {
        var got = []; Object.keys(raw0).forEach(function (k) { if (k === 'lite' && state.raw.lite) return; if (raw0[k] != null) { state.raw[k] = raw0[k]; got.push(k); } });
        draw(); fire(got, 300);
      });
    }, 300000);
    var timer = setInterval(function () { if (!D.hidden && state.raw) draw(); }, 60000);
    W.addEventListener('nqx:motion', function () { if (state.raw && root.isConnected) draw(true); });
    function api() { return { refresh: function () { draw(true); }, stop: function () { clearInterval(timer); clearInterval(refetch); if (state.view && state.view.dispose) state.view.dispose(); }, ports: function () { return evaluate(state.raw, state.now()); }, fire: function (keys) { fire(keys, 0); } }; }
    return api();
  }


  NQX.ports._view = { mount: mount, fiber: fiber };
})();
