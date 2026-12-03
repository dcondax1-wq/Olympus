/* DASH v6 brain lane: the Command overview's "Brain pulse" tile, on its own (motion 12-03: the 54 KB x-brain.js stays on the Brain tab).
   NQX.brainMini.mini(el, ctx) -> { destroy() }. ~160x120: the two particle brains on a 2D canvas (LIT violet, ATLAS gold), the state's neuron lit,
   at most 4 words, the post's age (design's age() when present; DEMO on ctx.demo). Reads the PC post itself (NQ_FEED); ?demo = x-brain-demo.json.
   Registered as NQX.brainMini (never NQX.brain: the frame loads x-brain.js when NQX.brain is missing). Classic ES5, textContent only, no WebGL. */
(function () {
  'use strict';
  var W = window, D = document;
  var NQX = W.NQX = W.NQX || {};
  if (NQX.brainMini) return;
  var CSS = '.xbm{position:relative;height:120px;min-width:140px;border-radius:16px;overflow:hidden;background:radial-gradient(90% 80% at 50% 40%,rgba(157,89,238,.22),rgba(0,0,0,0) 70%)}' +
    '.xbm canvas{position:absolute;left:0;top:2px;display:block}.xbm-f{position:absolute;left:6px;right:6px;bottom:5px;display:flex;align-items:center;justify-content:space-between;gap:6px}' +
    '.xbm-w{font:700 12px/1.2 var(--x-font,system-ui,sans-serif);color:var(--x-text,#f2eefb);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.xbm-w.v{color:var(--x-violet,#9d59ee)}.xbm-w.g{color:var(--x-gold,#f1c14b)}' +
    '.xbm-a{font:600 12px/1 ui-monospace,Menlo,monospace;padding:3px 6px;border-radius:999px;border:1px solid var(--x-line-2,#4d2e76);color:var(--x-muted,#a99cc0);white-space:nowrap}' +
    '.xbm-a.d{color:#000;background:var(--x-gold,#f1c14b);border-color:var(--x-gold,#f1c14b)}.xbm-a.s{color:var(--x-dn,#ff6b81);border-color:var(--x-dn-line,#ff4d6a)}' +
    '@media (prefers-reduced-motion:no-preference){.xbm .on{animation:xbm-p 1.6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}@keyframes xbm-p{50%{transform:scale(1.4);opacity:.7}}';
  // the neurons' spots, in the 200x96 tile (left lobe = LIT, right = ATLAS); the same names as x-brain.js REGIONS
  var SPOT = { armed: [0.30, 0.16], sweep: [0.62, 0.22], cisd: [0.84, 0.42], entry: [0.55, 0.46], be: [0.26, 0.44], target: [0.70, 0.70], stop: [0.40, 0.74], done: [0.16, 0.70], news: [0.88, 0.72] };
  var STATE = { done: 'done', news: 'news hold', entry: 'in trade', cisd: 'confirming', sweep: 'sweep' };

  function el(t, c, x) { var e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = String(x); return e; }
  function isObj(v) { return !!v && typeof v === 'object' && !(v instanceof Array); }
  function num(v) { var n = typeof v === 'number' ? v : parseFloat(v); return isFinite(n) ? n : null; }
  function css() { if (D.getElementById('xbm-css')) return; var s = el('style'); s.id = 'xbm-css'; s.textContent = CSS; (D.head || D.documentElement).appendChild(s); }

  /** each bot's state now: the PC's own state line, the LIT stage (n/10), ATLAS's lobes; null = nothing live */
  function nowOf(L, id) {
    var ms = String((isObj(L.pc) && L.pc.model_state) || L.model_state || ''), name = id === 'lit' ? /^LIT\b/i : /^ATLAS\b/i;
    if (name.test(ms)) {
      if (/done for (the day|today)|one trade a day/i.test(ms)) return 'done';
      if (/\bnews\b/i.test(ms)) return 'news';
    }
    var g = isObj(L.pc) && isObj(L.pc.glance) ? L.pc.glance : null, bots = g && g.bots instanceof Array ? g.bots : [], b = null;
    for (var i = 0; i < bots.length; i++) if (isObj(bots[i]) && bots[i].id === id) b = bots[i];
    if (b && /\bnews\b/i.test(String(b.wait || ''))) return 'news';
    if (id === 'lit') {
      var m = /\((\d{1,2})\/10\)/.exec(String(b && b.stage || '')), n = m ? +m[1] : null;
      return n === null ? null : n >= 10 ? 'done' : n >= 8 ? 'entry' : n >= 5 ? 'cisd' : n >= 2 ? 'sweep' : null;
    }
    var lobes = isObj(L.bx) && isObj(L.bx.atlas) && L.bx.atlas.l instanceof Array ? L.bx.atlas.l : [], best = null, R = ['window', 'signal', 'armed', 'trade', 'done'];
    for (var j = 0; j < lobes.length; j++) if (lobes[j] instanceof Array && (best === null || R.indexOf(String(lobes[j][1])) > R.indexOf(String(best)))) best = String(lobes[j][1]);
    return { signal: 'sweep', armed: 'cisd', trade: 'entry', done: 'done' }[best] || null;
  }
  function armedOf(L, id) { var a = isObj(L.ar) && L.ar[id] instanceof Array ? L.ar[id] : null; return a ? !!a[1] : null; }

  /* the two particle brains on a 2D canvas (no WebGL): ~380 soft dots a lobe on a folded oval, the state's neuron bright */
  function brains(box, L, has, stale) {
    var w = Math.max(120, Math.round(box.clientWidth || 160)), hh = 92, dpr = Math.min(2, W.devicePixelRatio || 1), cv = el('canvas'), lead = null;
    cv.width = w * dpr; cv.height = hh * dpr; cv.style.width = w + 'px'; cv.style.height = hh + 'px'; cv.setAttribute('aria-hidden', 'true');
    var x = cv.getContext('2d'); if (!x) return null;
    x.scale(dpr, dpr); x.globalCompositeOperation = 'lighter';
    var bots = [['lit', 'LIT', [157, 89, 238]], ['atlas', 'ATLAS', [241, 193, 75]]], seed = 7, rnd = function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    for (var i = 0; i < 2; i++) {
      var B = bots[i], k = has ? nowOf(L, B[0]) : null, arm = has ? armedOf(L, B[0]) : null, c = B[2], cx = w * (i ? 0.72 : 0.28), cy = hh / 2, rx = w * 0.2, ry = hh * 0.45;
      var lit = k && !stale, a0 = lit ? 0.5 : has ? 0.34 : 0.16;
      if (k && (!lead || (lead.k === 'done' && k !== 'done'))) lead = { name: B[1], k: k, tone: i ? 'g' : 'v' };
      for (var n = 0; n < 380; n++) {
        var th = rnd() * 6.2832, r = n % 5 < 3 ? Math.sqrt(rnd()) * 0.95 : 1 + 0.07 * Math.sin(th * 7 + i) - rnd() * 0.1;
        var px = cx + Math.cos(th) * rx * r * ((i ? Math.cos(th) < 0 : Math.cos(th) > 0) ? 0.7 : 1), py = cy + Math.sin(th) * ry * r;
        x.fillStyle = 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + (a0 * (0.5 + rnd() * 0.5)).toFixed(2) + ')';
        x.beginPath(); x.arc(px, py, 0.7 + rnd() * 0.8, 0, 6.2832); x.fill();
      }
      // v8 r2 (critic): the lobe's outline at 60% + every node dot, so it reads as a brain even when silent
      x.strokeStyle = 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',.6)'; x.lineWidth = 1.2; x.beginPath();
      for (var q = 0; q <= 64; q++) { var tq = q / 64 * 6.2832, rq = 1.02 + 0.05 * Math.sin(tq * 7 + i), ox = cx + Math.cos(tq) * rx * rq * ((i ? Math.cos(tq) < 0 : Math.cos(tq) > 0) ? 0.7 : 1), oy = cy + Math.sin(tq) * ry * rq; if (q) x.lineTo(ox, oy); else x.moveTo(ox, oy); }
      x.closePath(); x.stroke();
      for (var s3 in SPOT) if (Object.prototype.hasOwnProperty.call(SPOT, s3)) {
        x.fillStyle = 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',.85)'; x.beginPath();
        x.arc(cx + (i ? 1 : -1) * (SPOT[s3][0] - 0.45) * rx * 1.6, cy + (SPOT[s3][1] - 0.45) * ry * 1.7, 1.8, 0, 6.2832); x.fill();
      }
      for (var s2 in SPOT) if (Object.prototype.hasOwnProperty.call(SPOT, s2)) {
        var hot = (s2 === k && !stale) ? 1 : (s2 === 'armed' && arm) ? 0.5 : 0; if (!hot) continue;
        var sx = cx + (i ? 1 : -1) * (SPOT[s2][0] - 0.45) * rx * 1.6, sy = cy + (SPOT[s2][1] - 0.45) * ry * 1.7, g = x.createRadialGradient(sx, sy, 0, sx, sy, 3 + hot * 6);
        g.addColorStop(0, 'rgba(255,255,255,' + (0.5 + hot * 0.5) + ')'); g.addColorStop(1, 'rgba(255,255,255,0)');
        x.fillStyle = g; x.beginPath(); x.arc(sx, sy, 3 + hot * 6, 0, 6.2832); x.fill();
      }
    }
    box.appendChild(cv);
    return lead;
  }

  function paint(host, L, demo, nowS) {
    while (host.firstChild) host.removeChild(host.firstChild);
    var box = el('div', 'xbm'), has = isObj(L), stale = !has || !(num(L.t) !== null && nowS - num(L.t) < 3600);
    host.appendChild(box);
    var lead = brains(box, L, has, stale);

    var words = !has ? 'No report' : lead ? lead.name + ' ' + STATE[lead.k] : 'Watching';
    var f = el('div', 'xbm-f'); f.appendChild(el('span', 'xbm-w' + (lead ? ' ' + lead.tone : ''), words));
    var Dz = NQX.design, t = has ? num(L.t) : null, chip = null;
    if (Dz && typeof Dz.age === 'function') { try { chip = Dz.age(t, { demo: demo, now: demo ? nowS : undefined, fresh: 120, stale: 3600 }).el; } catch (e) { chip = null; } }
    if (!chip) {
      var a = t === null ? null : Math.max(0, nowS - t);
      chip = el('span', 'xbm-a' + (demo ? ' d' : a === null || a > 3600 ? ' s' : ''), demo ? 'DEMO' : a === null ? '—' : a < 120 ? 'LIVE' : a < 3600 ? Math.round(a / 60) + ' min' : 'STALE');
    }
    if (has) f.appendChild(chip); box.appendChild(f);
    box.setAttribute('role', 'img'); box.setAttribute('aria-label', 'Brain: ' + words);
  }

  function mini(host, ctx) {
    css();
    var C = isObj(ctx) ? ctx : {}, demo = !!C.demo, L = null, dead = false, unsub = null;
    var now = function () { return demo && L && num(L.t) !== null ? num(L.t) + 120 : Date.now() / 1000; };
    var draw = function () { if (!dead) paint(host, L, demo, now()); };
    if (demo) {
      var u; try { u = new W.URL('x-brain-demo.json', C.base || D.baseURI).href; } catch (e) { u = 'x-brain-demo.json'; }
      var get = C.feed && typeof C.feed.json === 'function' ? Promise.resolve(C.feed.json('x-brain-demo.json')) : W.fetch ? W.fetch(u).then(function (r) { return r.ok ? r.json() : null; }) : Promise.resolve(null);
      get.then(function (d) { L = d && isObj(d.lite) ? d.lite : null; draw(); }, function () { draw(); });
    } else {
      var F = W.NQ_FEED;
      if (F && typeof F.on === 'function') unsub = F.on(function (p) { L = p; draw(); });
      else if (F && typeof F.cached === 'function') L = F.cached();
    }
    draw();
    var timer = setInterval(function () { if (D.visibilityState !== 'hidden') draw(); }, 60000);
    return { destroy: function () { dead = true; clearInterval(timer); if (unsub) unsub(); while (host.firstChild) host.removeChild(host.firstChild); } };
  }
  NQX.brainMini = { mini: mini, nowOf: nowOf };
})();
