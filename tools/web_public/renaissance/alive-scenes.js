/* A PAGE THAT STOOD STILL GETS ITS OWN QUIET LIFE (owner 2027-01-01: "Nothing really moves unless I make it move ... have like moving parts", "I love your current layout", "Move every page").
 * One canvas BEHIND the content, no layout change, no text moved, no number touched. alive.js only starts it: this file comes in after the page has loaded, with the page's own words on its tag, and not at all when he says
 * "hold still" (OlyMotion.still). tools/alive_tag.py says which page gets which scene and writes the line:
 *   <script src="../renaissance/alive.js?v=1" data-scene="price" data-tone="ice" defer></script>
 * scene (what flows behind):  price  threads of price that drift by, a light runs along each        runway  a floor of light lines towards the horizon, lights come slowly nearer
 *                             silk   a ribbon of fine threads that turns over itself                sky     stars that wheel round a pole over a dawn line
 *                             routes the lines of a page being drawn, a light follows each          surface a slow swell of fine points
 *                             arcs   fine rings with ticks, each turning its own way                motes   dust in light, near soft and far sharp
 *                             lattice a net of points turning in space, lights along its threads   air     only fine points of light that sink through a picture
 * tone: ice (trading), neon (home, money), dawn (planner), coral (agency), cyan (JARVIS and settings), page (the page's own --hub-acc), or data-acc="#rrggbb".
 * data-over="#id": where the page shows a dark picture of its own on top (Home's mountain), the scene runs in front of that one element, never over its words. data-mode="edges": only edges.
 * inside (what is there already): a light travels along the edge of the cards, along progress bars and drawn chart lines; one slow sheen on the card with the main number.
 * Where a page fills the window with a colour of its own, the canvas goes right above that colour, below everything else; where no background shows at all it only runs along the panel edges.
 * 30 pictures a second, sharp up to 2x; sleeps in a hidden tab; draws less by itself on a slow machine (slower()).
 * Whatever goes wrong here ends this file, never the page. window.OlyAlive = { scene, mode, cards, ms, stop() } for the test (tests/test_p0101_move_b.cjs). */
(function () {
  'use strict';
  var W = window, D = document, R = D.documentElement, me = D.currentScript, opt = (me && me.dataset) || {};
  if (W.OlyAlive) return;
  W.OlyAlive = { scene: opt.scene || 'motes', mode: 'wait', cards: 0, ms: 0, stop: function () { dead = true; } };
  var dead = false, TAU = Math.PI * 2, TONES = {   // [line, light] on a dark page, [line, light] on a light one
    ice: ['88,172,236', '214,238,255', '36,116,186', '14,92,164'], neon: ['150,88,255', '222,202,255', '124,70,232', '96,40,214'], dawn: ['104,156,236', '206,226,255', '70,124,214', '40,92,190'],
    coral: ['255,124,100', '255,206,192', '224,92,72', '196,64,50'], cyan: ['84,200,228', '208,246,255', '20,128,156', '8,104,134'] };

  /* ---- small tools ---- */
  function seeded(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return function () { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; }; }
  function rgb(s) { var m = /rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+))?/.exec(s || ''); return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null; }
  function hex(s) { var m = /^\s*#([0-9a-f]{6})\s*$/i.exec(s || ''), n = m && parseInt(m[1], 16); return m ? [n >> 16, (n >> 8) & 255, n & 255] : null; }
  function mix(c, d, k) { return c.map(function (v, i) { return Math.round(v + (d[i] - v) * k); }).join(','); }
  function soft(x) { x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); }
  function sheet(w, h, k) { var c = D.createElement('canvas'); c.width = Math.max(1, Math.round(w * k)); c.height = Math.max(1, Math.round(h * k)); var x = c.getContext('2d'); x.scale(k, k); return [c, x]; }

  /* ---- where the canvas goes ---- */
  var cv = D.createElement('canvas'), g = cv.getContext('2d'), S = null, draw = null, cards = [], words = [], over = false, lit = false;
  if (!g) return;
  cv.id = 'oly-alive'; cv.setAttribute('aria-hidden', 'true');
  function solid(cs) { var c = rgb(cs.backgroundColor), i = cs.backgroundImage; return !!(c && c[3] > .9) || (/gradient|url/.test(i) && !/rgba\([^)]*,\s*0(?:\.\d+)?\)|transparent/.test(i)); }
  /** what fills the whole window with something of its own, outermost first */
  function covers() {
    var out = [], w = innerWidth, h = innerHeight, pg = rgb(getComputedStyle(D.body).backgroundColor), same = pg && pg[3] > .9 ? pg.join() : '';
    (function down(el, deep) {
      for (var c = el.firstElementChild; c; c = c.nextElementSibling) {
        if (c === cv || /^(SCRIPT|STYLE|LINK|TEMPLATE|DIALOG|NOSCRIPT)$/.test(c.tagName)) continue;
        var r = c.getBoundingClientRect(), cs = getComputedStyle(c);
        if (cs.display === 'contents') { down(c, deep); continue; }
        if (cs.visibility === 'hidden' || +cs.opacity < .5) continue;
        if (r.width < w * .94 || r.height < h * .9 || r.top > 4 || r.left > w * .04) {      // a column in the page's own colour is page, not a card: the canvas goes inside it
          var col = rgb(cs.backgroundColor); if (same && col && col.join() === same && r.width > w * .4 && r.height > h * .7 && !parseFloat(cs.borderTopWidth) && cs.boxShadow === 'none') out.push({ el: c, media: false, cs: cs, words: true });
          continue;
        }
        var media = /^(CANVAS|VIDEO|IMG)$/.test(c.tagName);
        if (media || solid(cs)) out.push({ el: c, media: media, cs: cs, words: !media && (c.textContent || '').trim().length > 60 });
        if (deep < 5) down(c, deep + 1);
      }
    })(D.body, 0);
    return out;
  }
  var css = 'position:fixed;left:0;top:0;width:100vw;height:100vh;height:100lvh;max-width:none;max-height:none;margin:0;padding:0;border:0;pointer-events:none;display:block;background:none;box-shadow:none;border-radius:0;transform:none;';
  function place() {
    var L = covers(), host = D.body, after = null, dark = true, k;
    for (k = 0; k < L.length; k++) { if (L[k].words) { host = L[k].el; after = null; } else after = L[k]; }
    var base = after && !after.media ? after.cs : getComputedStyle(host), c = after && after.media ? null : rgb(base.backgroundColor);
    if (c && c[3] < .5) c = rgb(getComputedStyle(D.body).backgroundColor); if (c && c[3] < .5) c = rgb(getComputedStyle(R).backgroundColor);
    if (c && c[3] > .5) dark = (c[0] * .3 + c[1] * .59 + c[2] * .11) < 128;
    var neg = /invert\(1\)/.test(getComputedStyle(R).filter);      // the page shown as its negative (renaissance/chrome.css): a canvas is turned back there
    lit = neg ? dark : !dark; S0.neg = neg; S0.dark = dark;
    if (after) { cv.style.cssText = css + 'z-index:' + (after.cs.zIndex === 'auto' ? 0 : after.cs.zIndex); if (cv.previousElementSibling !== after.el) after.el.after(cv); }
    else { host.style.isolation = 'isolate'; cv.style.cssText = css + 'z-index:-1'; if (cv.parentNode !== host) host.appendChild(cv); }
    // does any of it show? where the page's own panels cover everything, only their edges are lit, from above
    var seen = 0, all = 0; cv.style.pointerEvents = 'auto';
    for (var y = 1; y < 12; y++) for (var x = 1; x < 12; x++) {
      all++; var st = D.elementsFromPoint(innerWidth * x / 12, innerHeight * y / 12), ok = true;
      for (k = 0; k < st.length && st[k] !== cv; k++) { if (/^(CANVAS|VIDEO|IMG|IFRAME)$/.test(st[k].tagName) || solid(getComputedStyle(st[k]))) { ok = false; break; } }
      if (ok && k < st.length) seen++;
    }
    cv.style.pointerEvents = 'none'; over = seen / all < .1 || opt.mode === 'edges';
    if (over) { cv.style.zIndex = '40'; if (cv.parentNode !== D.body) D.body.appendChild(cv); }
    W.OlyAlive.mode = R.dataset.alive = over ? 'edges' : 'field'; W.OlyAlive.share = +(seen / all).toFixed(2);
  }
  var S0 = { neg: false, dark: true };

  /* ---- light ---- */
  function glowing(c, pale) {
    var G = sheet(64, 64, 1), q = G[1].createRadialGradient(32, 32, 0, 32, 32, 32);
    q.addColorStop(0, 'rgba(' + c[1] + ',' + (pale ? .5 : .95) + ')'); q.addColorStop(.12, 'rgba(' + c[0] + ',' + (pale ? .26 : .5) + ')'); q.addColorStop(.45, 'rgba(' + c[0] + ',.1)'); q.addColorStop(1, 'rgba(' + c[0] + ',0)');
    G[1].fillStyle = q; G[1].fillRect(0, 0, 64, 64); return G[0];
  }
  function tone() {
    var t = TONES[opt.tone] || TONES.ice, own = hex(opt.acc) || (opt.tone === 'page' && (hex(getComputedStyle(D.body).getPropertyValue(lit ? '--hub-acc-l' : '--hub-acc')) || hex(getComputedStyle(D.body).getPropertyValue('--hub-acc'))));
    if (own) return lit ? [mix(own, [20, 24, 40], .18), mix(own, [10, 14, 30], .4)] : [mix(own, [255, 255, 255], .1), mix(own, [255, 255, 255], .76)];
    return lit ? [t[2], t[3]] : [t[0], t[1]];
  }
  function setup() {
    var w = cv.clientWidth || innerWidth, h = cv.clientHeight || innerHeight, k = Math.min(W.devicePixelRatio || 1, cap); if (w * h * k * k > 5e6) k = Math.max(1, Math.sqrt(5e6 / (w * h)));
    var c = tone(), was = lit, front; lit = false; front = tone(); lit = was;
    var Q = sheet(64, 64, 1), e = Q[1].createImageData(64, 64), o = function (v) { return soft((Math.min(v, 63 - v) + .5) / 15); };      // a soft box: wiped out of the picture behind bare words, so they read as before
    for (var iy = 0; iy < 64; iy++) for (var ix = 0; ix < 64; ix++) e.data[(iy * 64 + ix) * 4 + 3] = 255 * .84 * o(ix) * o(iy); Q[1].putImageData(e, 0, 0);
    cv.width = Math.round(w * k); cv.height = Math.round(h * k);
    S = { w: w, h: h, k: k, small: w < 700, line: c[0], light: c[1], glow: glowing(c, lit), veil: Q[0], own: [c, glowing(c, lit), lit], front: [front, glowing(front, false), false], rnd: seeded(location.pathname + location.search.replace(/[?&](theme|intro|motion)=[^&]*/g, '')), few: few, lit: lit };
    if (over && opt.over) side(S.front);
    S.A = S.lit ? 1.25 : 1;                                            // ink on white needs a little more than light on black
    draw = over && !opt.over ? null : (SCENES[opt.scene] || SCENES.motes)(S); S0.w = innerWidth; S0.h = innerHeight; if (over && opt.over) side(S.own); paint();
  }
  /** the picture in front of which the scene runs is dark on a light page too: its own colours there, the page's everywhere else */
  function side(o) { S.line = o[0][0]; S.light = o[0][1]; S.glow = o[1]; S.lit = o[2]; }
  function ink(a, light) { return 'rgba(' + (light ? S.light : S.line) + ',' + (a > 1 ? 1 : a < 0 ? 0 : a).toFixed(3) + ')'; }
  function spot(x, y, r, a) { if (a <= .01) return; g.globalAlpha = a > 1 ? 1 : a; g.drawImage(S.glow, x - r, y - r, r * 2, r * 2); g.globalAlpha = 1; }
  function dot(x, y, r, a, light) { g.fillStyle = ink(a, light); g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); }
  /** a light with a tail: at(u) gives the place u pixels along the way */
  function comet(at, head, len, a, w, r) {
    var n = 9, p = at(head - len), q, i; if (a <= .01) return; g.lineCap = 'butt'; g.lineWidth = w;
    for (i = 1; i <= n; i++) { q = at(head - len + len * i / n); if (p && q) { g.strokeStyle = ink(a * (i / n) * (i / n), i > 5); g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.stroke(); } p = q; }
    if (p) { spot(p[0], p[1], r, a * .8); dot(p[0], p[1], w * .8, a, true); }
  }
  /** fine dust drifting one way, near faster than far */
  function dust(n, vx, vy) {
    var P = [], i; for (i = 0; i < n; i++) { var z = .25 + .75 * S.rnd(); P.push([S.rnd() * S.w, S.rnd() * S.h, z]); } P.sort(function (a, b) { return a[2] - b[2]; });
    return function (t) { for (i = 0; i < n; i++) { var p = P[i], z = p[2], x = (((p[0] + vx * z * t) % S.w) + S.w) % S.w, y = (((p[1] + vy * z * t) % S.h) + S.h) % S.h, e = Math.min(1, Math.min(x, S.w - x, y, S.h - y) / 40), s = z > .8 ? 1.5 : 1; if (i % 8 === 0 || !i) g.fillStyle = ink((.1 + .42 * z * z) * S.A * (i < 8 ? .8 : 1), z > .7); if (e > .5) g.fillRect(x, y, s, s); } };
  }
  function wave(p) { return function (x, t) { return .52 * Math.sin(x + p[0] + t * .07) + .3 * Math.sin(x * 2.17 + p[1] - t * .05) + .18 * Math.sin(x * 4.3 + p[2] + t * .09); }; }
  function phases() { return [S.rnd() * TAU, S.rnd() * TAU, S.rnd() * TAU]; }

  /* ---- the scenes: each gets S ready and gives back draw(t), t in seconds ---- */
  var SCENES = {
    price: function () {
      var n = Math.round((S.small ? 6 : 9) * S.few), st = S.small ? 9 : 12, L = [], i, fine = dust(Math.round((S.small ? 46 : 96) * S.few), -9, 0);
      for (i = 0; i < n; i++) { var z = .3 + .7 * ((i * 5) % n) / n, hop = []; for (var k = 0; k < 256; k++) hop.push((S.rnd() - .5) * 2);
        L.push({ y: S.h * (.08 + .88 * (i + .25 + .5 * S.rnd()) / n), amp: (S.small ? 16 : 24) + 34 * z, f: .05 + .04 * S.rnd(), v: 10 + 17 * z, n: wave(phases()), hop: hop, a: (.1 + .2 * z) * S.A, w: z > .7 ? 1.1 : .8, run: S.rnd(), rv: (.034 + .034 * S.rnd()) * (S.small ? 1.5 : 1), z: z }); }
      return function (t) {
        fine(t);
        for (i = 0; i < n; i++) {
          var l = L[i], off = t * l.v, k0 = Math.floor(off / st) - 1, m = Math.ceil(S.w / st) + 3, at = function (k) { return l.y + l.amp * l.n(k * l.f, 0) + l.hop[k & 255] * 5 * l.z; };
          g.lineJoin = 'round'; g.lineWidth = l.w; g.strokeStyle = ink(l.a); g.beginPath();
          for (var k = 0; k <= m; k++) { var x = (k0 + k) * st - off; if (k) g.lineTo(x, at(k0 + k)); else g.moveTo(x, at(k0)); } g.stroke();
          var X = (((t * l.rv + l.run) % 1) * 1.5 - .2) * S.w;      // the light runs with the day, left to right
          comet(function (u) { var q = (u + off) / st, a = Math.floor(q), e = q - a; return u < -20 || u > S.w + 20 ? null : [u, at(a) * (1 - e) + at(a + 1) * e]; }, X, 110 + 90 * l.z, (.4 + .5 * l.z), l.w + .5, 9 + 9 * l.z);
        }
      };
    },
    runway: function () {
      var cx = S.w * (.5 + (S.rnd() - .5) * .3), cy = S.h * (.12 + .1 * S.rnd()), n = Math.round((S.small ? 16 : 30) * S.few), B = sheet(S.w, S.h, S.k), b = B[1], i, P = [], fine = dust(Math.round((S.small ? 26 : 54) * S.few), 0, -5), low = S.h * 1.06;
      for (i = 0; i <= n; i++) { var ex = cx + (i / n - .5) * S.w * (S.small ? 5.2 : 3.4), q = b.createLinearGradient(0, cy, 0, low); q.addColorStop(0, ink(0)); q.addColorStop(.18, ink(.1 * S.A)); q.addColorStop(1, ink(.3 * S.A)); b.strokeStyle = q; b.lineWidth = .9; b.beginPath(); b.moveTo(cx + (ex - cx) * .02, cy + (low - cy) * .02); b.lineTo(ex, low); b.stroke(); P.push({ x: ex, o: S.rnd(), v: .04 + .04 * S.rnd() }); }
      return function (t) {
        g.drawImage(B[0], 0, 0, S.w, S.h); fine(t);
        for (i = 0; i < 15; i++) { var s = ((i / 15 + t * .02) % 1), d = s * s * s, y = cy + (low - cy) * d; g.strokeStyle = ink((.05 + .3 * s * s) * S.A); g.lineWidth = .9; g.beginPath(); g.moveTo(0, y); g.lineTo(S.w, y); g.stroke(); }
        for (i = 0; i <= n; i++) if (i % 2 === (S.small ? 0 : 1) || n < 20) { var p = P[i], u = (t * p.v + p.o) % 1, far = function (v) { v = v < 0 ? 0 : v; var e = v * v * v * 1.15; return [cx + (p.x - cx) * e, cy + (low - cy) * e]; }; comet(far, u, .09, Math.min(1, u * 1.6) * .85, .7 + 1.1 * u, 5 + 13 * u); }
      };
    },
    silk: function () {
      var n = Math.round((S.small ? 20 : 30) * S.few), m = S.small ? 44 : 84, B = [], i, fine = dust(Math.round((S.small ? 40 : 84) * S.few), 3, -5), two = S.h > 560 ? 2 : 1;
      for (i = 0; i < two; i++) B.push({ y: S.h * (two === 1 ? .5 : i ? .8 : .26) + (S.rnd() - .5) * S.h * .08, p: phases(), q: phases(), up: (i ? -1 : 1) * (S.small ? .12 : .16) * S.h, k: (S.small ? 3.6 : 5.2) / S.w * (1 + .3 * S.rnd()), wd: S.h * (S.small ? .1 : .17), a: i ? .8 : 1 });
      function y(b, o, x, t) { return b.y + (x / S.w - .5) * b.up + S.h * .055 * Math.sin(x * b.k + b.p[0] + t * .1) + S.h * .025 * Math.sin(x * b.k * 2.3 + b.p[1] - t * .13) + o * b.wd * Math.cos(x * b.k * .8 + b.p[2] + t * .085) + o * o * b.wd * .5 * Math.sin(x * b.k * 1.4 + b.q[0] - t * .07); }
      return function (t) {
        fine(t); g.lineWidth = .8;
        B.forEach(function (b, r) {
          for (i = 0; i < n; i++) { var o = i / (n - 1) * 2 - 1, edge = Math.abs(o); g.strokeStyle = ink((.07 + .15 * edge * edge * edge + (i % 7 === 0 ? .06 : 0)) * b.a * S.A, edge > .93); g.beginPath(); for (var k = 0; k <= m; k++) { var x = S.w * (k / m * 1.04 - .02); if (k) g.lineTo(x, y(b, o, x, t)); else g.moveTo(x, y(b, o, x, t)); } g.stroke(); }
          for (i = 0; i < 4; i++) { var oo = [-1, 1, -.43, .57][i], X = (((t * (.03 + .009 * i) + i * .29 + r * .4) % 1) * 1.5 - .25) * S.w; comet(function (u) { return [u, y(b, oo, u, t)]; }, X, S.small ? 120 : 210, .85 * b.a, 1.2, 15); }
        });
      };
    },
    sky: function () {
      var cx = S.w * (.3 + .4 * S.rnd()), cy = S.h * 1.12, far = Math.hypot(Math.max(cx, S.w - cx), cy) * 1.02, n = Math.round((S.small ? 130 : 280) * S.few), L = [[], [], []], B = sheet(S.w, S.h, 1), b = B[1], i, q = b.createRadialGradient(cx, S.h * 1.25, 0, cx, S.h * 1.25, S.h * .85);
      q.addColorStop(0, ink(lit ? .16 : .3)); q.addColorStop(.6, ink(lit ? .04 : .08)); q.addColorStop(1, ink(0)); b.fillStyle = q; b.fillRect(0, 0, S.w, S.h);
      for (i = 0; i < n; i++) { var r = S.h * .22 + (far - S.h * .22) * Math.sqrt(S.rnd()); L[i % 3].push([r, S.rnd() * TAU, (26 + 90 * S.rnd()) / r]); }
      return function (t) {
        g.drawImage(B[0], 0, 0, S.w, S.h);
        for (var j = 0; j < 3; j++) { var w = .022 + .005 * j, T = t * w; g.lineWidth = .9 + .25 * j; g.strokeStyle = ink([.2, .32, .5][j] * S.A, j === 2); g.beginPath(); for (i = 0; i < L[j].length; i++) { var s = L[j][i], a = s[1] + T; g.moveTo(cx + s[0] * Math.cos(a), cy + s[0] * Math.sin(a)); g.arc(cx, cy, s[0], a, a + s[2]); } g.stroke(); }
        for (i = 0; i < L[2].length; i++) { var p = L[2][i], e = p[1] + t * .032 + p[2], x = cx + p[0] * Math.cos(e), y = cy + p[0] * Math.sin(e); if (y > -9 && y < S.h && x > -9 && x < S.w + 9) { dot(x, y, 1.15, .9, true); if (i % 2 === 0) spot(x, y, 10, .55); } }
      };
    },
    routes: function () {
      var u = S.small ? 34 : 44, nx = Math.ceil(S.w / u) + 1, ny = Math.ceil(S.h / u) + 1, n = Math.round((S.small ? 8 : 15) * S.few), B = sheet(S.w, S.h, S.k), b = B[1], P = [], i, ox = (S.w % u) / 2, oy = (S.h % u) / 2, fine = dust(Math.round((S.small ? 20 : 44) * S.few), 4, 0), Q = [];
      b.lineJoin = 'round'; b.fillStyle = ink(.24 * S.A); for (var gx = 0; gx < nx; gx++) for (var gy = 0; gy < ny; gy++) if ((gx * 7 + gy * 3) % 4 === 0) b.fillRect(ox + gx * u - .5, oy + gy * u - .5, 1.2, 1.2);
      for (i = 0; i < n; i++) {
        var side = i % 2, x = side ? nx : -1, y = 1 + Math.floor(S.rnd() * (ny - 2)), d = side ? -1 : 1, pts = [[x, y]];
        while (x >= -1 && x <= nx && pts.length < 40) { x += d * (2 + Math.floor(S.rnd() * 5)); pts.push([x, y]); var v = (S.rnd() < .5 ? -1 : 1) * (1 + Math.floor(S.rnd() * 3)); if (y + v < 0 || y + v >= ny) v = -v; y += v; pts.push([x, y]); }
        pts = pts.map(function (p) { return [ox + p[0] * u, oy + p[1] * u]; });
        var W2 = [], total = 0, k; b.strokeStyle = ink(.2 * S.A); b.lineWidth = .9; b.beginPath(); b.moveTo(pts[0][0], pts[0][1]);      // round corners, and the same way measured for the light
        for (k = 1; k < pts.length - 1; k++) b.arcTo(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], 9); b.stroke();
        for (k = 1; k < pts.length; k++) { var len = Math.abs(pts[k][0] - pts[k - 1][0]) + Math.abs(pts[k][1] - pts[k - 1][1]); W2.push([total, len, pts[k - 1], pts[k]]); total += len; if (k % 4 === 1) { b.strokeStyle = ink(.34 * S.A); b.strokeRect(pts[k][0] - 2.5, pts[k][1] - 2.5, 5, 5); b.strokeStyle = ink(.2 * S.A); } }
        P.push({ s: W2, n: total, o: S.rnd(), v: 62 + 44 * S.rnd() });
      }
      function on(p) { return function (s) { if (s < 0 || s > p.n) return null; for (var k = 0; k < p.s.length; k++) { var e = p.s[k]; if (s <= e[0] + e[1]) { var f = (s - e[0]) / (e[1] || 1); return [e[2][0] + (e[3][0] - e[2][0]) * f, e[2][1] + (e[3][1] - e[2][1]) * f]; } } return null; }; }
      for (i = 0; i < (S.small ? 2 : 4); i++) Q.push({ o: i / 4 + S.rnd() * .1, i: -1 });
      return function (t) {
        g.drawImage(B[0], 0, 0, S.w, S.h); fine(t);
        for (i = 0; i < P.length; i++) { var p = P[i], tail = 130, h = (t * p.v + p.o * p.n) % (p.n + tail); comet(on(p), h, tail, 1, 1.5, 14); }
        for (i = 0; i < Q.length; i++) {                              // a block of a page draws itself, stays, goes: twenty seconds
          var q = Q[i], c = t / 20 + q.o, turn = Math.floor(c), f = c - turn; if (q.i !== turn) { q.i = turn; q.w = u * (3 + Math.floor(S.rnd() * 5)); q.h = u * (2 + Math.floor(S.rnd() * 3)); q.x = ox + u * Math.floor(S.rnd() * Math.max(1, nx - q.w / u)); q.y = oy + u * Math.floor(S.rnd() * Math.max(1, ny - q.h / u)); }
          var per = 2 * (q.w + q.h), al = soft(f * 5) * soft((1 - f) * 4) * .5 * S.A; g.setLineDash([per * soft(f / .5), per]); g.strokeStyle = ink(al); g.lineWidth = 1; g.strokeRect(q.x, q.y, q.w, q.h);
          g.setLineDash([q.w * .8 * soft((f - .25) / .4), per]); g.beginPath(); g.moveTo(q.x + q.w * .1, q.y + u * .55); g.lineTo(q.x + q.w * .9, q.y + u * .55); g.moveTo(q.x + q.w * .1, q.y + u * .95); g.lineTo(q.x + q.w * .65, q.y + u * .95); g.stroke(); g.setLineDash([]);
        }
      };
    },
    surface: function () {
      var nx = Math.round((S.small ? 30 : 66) * Math.sqrt(S.few)), nz = S.small ? 24 : 26, a = wave(phases()), b = wave(phases()), top = S.h * (S.small ? .1 : .16), fine = dust(Math.round((S.small ? 20 : 46) * S.few), 3, -3), i, j;
      return function (t) {
        fine(t);
        for (j = 0; j < nz; j++) {
          var z = (j + 1) / nz, d = z * z, y0 = top + (S.h * 1.04 - top) * (.12 * z + .88 * d), wide = S.w * (.9 + 1.5 * d), amp = (10 + 64 * d) * (S.small ? .8 : 1), s = .9 + 1.1 * d, hi = [], x, y, v; g.fillStyle = ink((.14 + .4 * z) * S.A); g.strokeStyle = ink((.03 + .11 * z) * S.A); g.lineWidth = .7; g.beginPath();
          for (i = 0; i < nx; i++) { x = S.w / 2 + (i / (nx - 1) - .5) * wide; if (x < -12 || x > S.w + 12) continue; v = a(i * .17 * 66 / nx * .5 + t * .16, t * 2) * .6 + b(j * .34 - t * .22 + i * .05, t) * .6; y = y0 - v * amp; g.lineTo(x, y); if (v > .42) hi.push(x, y, v); else g.fillRect(x - s / 2, y - s / 2, s, s); }
          g.stroke(); g.fillStyle = ink(.34 + .6 * z, true); for (i = 0; i < hi.length; i += 3) g.fillRect(hi[i] - s * .7, hi[i + 1] - s * .7, s * 1.4, s * 1.4);
          for (i = 0; i < hi.length; i += 3) if (hi[i + 2] > .86 && z > .4) spot(hi[i], hi[i + 1], 6 + 7 * d, .3);
        }
      };
    },
    arcs: function () {
      var cx = S.w * (S.small ? .5 + .4 * (S.rnd() - .5) : .2 + .6 * S.rnd()), cy = S.h * (.3 + .4 * S.rnd()), far = Math.max(S.w, S.h) * (S.small ? .78 : .7), n = Math.round((S.small ? 11 : 15) * S.few), L = [], i, k, fine = dust(Math.round((S.small ? 30 : 66) * S.few), 2, -3);
      for (i = 0; i < n; i++) L.push({ r: far * (.14 + .86 * (i + .3 * S.rnd()) / n), w: (i % 2 ? 1 : -1) * (.035 + .065 * S.rnd()) * (1.3 - i / n * .7), o: S.rnd() * TAU, kind: i % 4, gap: .5 + 1.4 * S.rnd(), a: .16 + .18 * S.rnd() });
      return function (t) {
        fine(t);
        for (i = 0; i < n; i++) {
          var l = L[i], o = l.o + t * l.w; g.strokeStyle = ink(l.a * S.A); g.lineWidth = .9; g.beginPath();
          if (l.kind === 1) { var m = Math.round(l.r / 3.4); for (k = 0; k < m; k++) { var e = o + k / m * TAU, r2 = l.r + (k % 6 ? 4 : 9), c = Math.cos(e), s = Math.sin(e), x = cx + l.r * c, y = cy + l.r * s; if (x < -9 || y < -9 || x > S.w + 9 || y > S.h + 9) continue; g.moveTo(x, y); g.lineTo(cx + r2 * c, cy + r2 * s); } }
          else { g.arc(cx, cy, l.r, o, o + TAU - l.gap); if (l.kind === 3) { g.moveTo(cx + (l.r + 5) * Math.cos(o), cy + (l.r + 5) * Math.sin(o)); g.arc(cx, cy, l.r + 5, o, o + .8 * l.gap); } }
          g.stroke();
          if (l.kind !== 1) { var dir = l.w > 0 ? 1 : -1, h = o + (dir > 0 ? TAU - l.gap : 0) + dir * 0; comet(function (u) { var e = h + dir * (u - 0) / l.r; return [cx + l.r * Math.cos(e), cy + l.r * Math.sin(e)]; }, 0, Math.min(240, l.r * .9), 1, 1.5, 14); }
        }
      };
    },
    motes: function () {
      var n = Math.round((S.small ? 18 : 34) * S.few), M = [], T = [], i, fine = dust(Math.round((S.small ? 70 : 150) * S.few), 4, -8), d = S.rnd() < .5 ? -1 : 1;
      for (i = 0; i < n; i++) { var z = S.rnd(); M.push({ x: S.rnd(), y: S.rnd(), z: z, r: 7 + 26 * z * z, v: (.009 + .02 * z), s: .2 + .5 * S.rnd(), p: S.rnd() * TAU, a: .18 + .5 * (1 - z) }); }
      for (i = 0; i < (S.small ? 5 : 9); i++) T.push({ x: S.rnd() * 1.2 - .1, p: phases(), a: .09 + .14 * S.rnd(), o: S.rnd(), v: .036 + .026 * S.rnd() });
      function bend(l, y, t) { return S.w * (l.x + .07 * d * (y / S.h) + .05 * Math.sin(y / S.h * 2.4 + l.p[0] + t * .09) + .02 * Math.sin(y / S.h * 5.7 + l.p[1] - t * .12)); }
      return function (t) {
        g.lineWidth = .8; for (i = 0; i < T.length; i++) { var l = T[i]; g.strokeStyle = ink(l.a * S.A); g.beginPath(); for (var y = -10; y <= S.h + 20; y += 22) g.lineTo(bend(l, y, t), y); g.stroke(); comet(function (u) { return [bend(l, S.h - u, t), S.h - u]; }, (((t * l.v + l.o) % 1) * 1.4 - .1) * S.h, 130, .8, 1.1, 12); }
        fine(t);
        for (i = 0; i < n; i++) { var m = M[i], yy = ((m.y - t * m.v) % 1 + 1) % 1, xx = m.x + .03 * Math.sin(t * m.s * .25 + m.p); spot(xx * S.w, (yy * 1.16 - .08) * S.h, m.r, m.a * (S.lit ? .55 : .5)); if (m.z < .55) dot(xx * S.w, (yy * 1.16 - .08) * S.h, 1.1, .8, true); }
      };
    },
    air: function () {
      var a = dust(Math.round((S.small ? 90 : 190) * S.few), -7, 9), b = dust(Math.round((S.small ? 26 : 54) * S.few), -12, 15), M = [], i, n = Math.round((S.small ? 9 : 18) * S.few); for (i = 0; i < n; i++) M.push([S.rnd(), S.rnd(), .3 + .7 * S.rnd(), S.rnd() * TAU]);
      return function (t) { a(t); b(t + 400); for (i = 0; i < n; i++) { var m = M[i], x = ((m[0] - t * .006 * m[2]) % 1 + 1) % 1, y = (m[1] + t * .011 * m[2]) % 1, e = soft(Math.min(x, 1 - x, y, 1 - y) * 9); x = x * S.w + 14 * Math.sin(t * .2 + m[3]); spot(x, y * S.h, 5 + 9 * m[2], .5 * e); dot(x, y * S.h, .8 + .5 * m[2], .75 * e, true); } };
    },
    lattice: function () {
      var n = Math.round((S.small ? 44 : 84) * S.few), N = [], E = [], i, j, rx = S.small ? S.w * .78 : S.w * .56, ry = S.h * .52, fine = dust(Math.round((S.small ? 24 : 50) * S.few), 3, 2), tilt = .25 + .25 * S.rnd();
      for (i = 0; i < n; i++) { var u = S.rnd() * 2 - 1, a = S.rnd() * TAU, r = Math.sqrt(1 - u * u), d = .62 + .38 * S.rnd(); N.push([r * Math.cos(a) * d, u * d, r * Math.sin(a) * d, 0, 0, 0]); }
      for (i = 0; i < n; i++) { var near = N.map(function (p, k) { return [Math.hypot(p[0] - N[i][0], p[1] - N[i][1], p[2] - N[i][2]), k]; }).sort(function (p, q) { return p[0] - q[0]; }); for (j = 1; j < 4; j++) if (i < near[j][1] || j < 3) E.push([i, near[j][1], S.rnd(), .05 + .07 * S.rnd()]); }
      return function (t) {
        fine(t); var c = Math.cos(t * .075), s = Math.sin(t * .075), ct = Math.cos(tilt), sn = Math.sin(tilt);
        for (i = 0; i < n; i++) { var p = N[i], x = p[0] * c - p[2] * s, z = p[0] * s + p[2] * c, y = p[1] * ct - z * sn, zz = p[1] * sn + z * ct, k = 1 / (1.9 - zz * .8); p[3] = S.w / 2 + x * rx * k * 1.5; p[4] = S.h / 2 + y * ry * k * 1.5; p[5] = (zz + 1) / 2; }
        g.lineWidth = .8; for (j = 0; j < 3; j++) { g.strokeStyle = ink([.09, .17, .28][j] * S.A); g.beginPath(); for (i = 0; i < E.length; i++) { var a = N[E[i][0]], b = N[E[i][1]]; if (Math.min(2, Math.floor((a[5] + b[5]) * 1.5)) === j) { g.moveTo(a[3], a[4]); g.lineTo(b[3], b[4]); } } g.stroke(); }
        for (i = 0; i < n; i++) dot(N[i][3], N[i][4], .7 + 1.2 * N[i][5], (.25 + .6 * N[i][5]) * S.A, N[i][5] > .5);
        for (i = 0; i < E.length; i += 5) { var q = E[i], A = N[q[0]], B = N[q[1]], L = Math.hypot(B[3] - A[3], B[4] - A[4]) || 1, f = ((t * q[3] + q[2]) % 1) * 1.5; comet(function (v) { v /= L; return v < 0 || v > 1 ? null : [A[3] + (B[3] - A[3]) * v, A[4] + (B[4] - A[4]) * v]; }, f * L, L * .5, .35 + .6 * (A[5] + B[5]) / 2, 1.2, 10); }
      };
    },
  };

  /* ---- what is there already: card edges, the main number, progress bars, drawn lines ---- */
  var EDGE = { price: 'lap', runway: 'lap', silk: 'pair', sky: 'top', routes: 'top', surface: 'rise', arcs: 'corner', motes: 'foot', lattice: 'rise', air: 'pair' }, few = 1, cap = 2, lastScroll = -9e9, dirty = true;
  function round(r, q) {                                            // the way round a card, from its top left corner, clockwise; u in pixels
    var x = r.left - .5, y = r.top - .5, w = r.width + 1, h = r.height + 1, c = Math.min(q, w / 2, h / 2), arc = c * Math.PI / 2, a = w - 2 * c, b = h - 2 * c, n = 2 * (a + b) + 4 * arc;
    return { n: n, a: a, b: b, arc: arc, at: function (u) {
      u = ((u % n) + n) % n; var e;
      if (u < a) return [x + c + u, y]; u -= a; if (u < arc) { e = u / arc * Math.PI / 2; return [x + w - c + c * Math.sin(e), y + c - c * Math.cos(e)]; } u -= arc;
      if (u < b) return [x + w, y + c + u]; u -= b; if (u < arc) { e = u / arc * Math.PI / 2; return [x + w - c + c * Math.cos(e), y + h - c + c * Math.sin(e)]; } u -= arc;
      if (u < a) return [x + w - c - u, y + h]; u -= a; if (u < arc) { e = u / arc * Math.PI / 2; return [x + c - c * Math.sin(e), y + h - c + c * Math.cos(e)]; } u -= arc;
      if (u < b) return [x, y + h - c - u]; u -= b; e = (arc ? u / arc : 0) * Math.PI / 2; return [x + c - c * Math.cos(e), y + c - c * Math.sin(e)];
    } };
  }
  function clear() {
    g.globalCompositeOperation = 'destination-out';
    for (var i = 0, n = 0; i < words.length && n < 40; i++) { var q = words[i]; if (!q.on) continue; var r = q.el.getBoundingClientRect(); if (r.bottom < 0 || r.top > S.h || !r.width) continue; n++; g.drawImage(S.veil, r.left + q.x - 26, r.top + q.y - 13, q.w + 52, q.h + 26); }
    g.globalCompositeOperation = lit ? 'source-over' : 'lighter';
  }
  function edges(t) {
    var fade = soft((performance.now() - lastScroll - 90) / 380), k = EDGE[opt.scene] || 'lap', n = 0; if (fade <= .01) return;
    for (var i = 0; i < cards.length && n < 9; i++) {
      var c = cards[i]; if (!c.on) continue; var r = c.el.getBoundingClientRect(); if (r.width < 60 || r.bottom < 0 || r.top > S.h || !r.height) continue; n++;
      var w = round(r, c.q), T = c.T, f = (t / T + c.o) % 1, go = f / .84, a = soft(go * 7) * soft((1 - go) * 7) * fade * .95, s = soft(go) * .35 + go * .65, L = Math.min(130, w.n * .2); if (go >= 1) continue;
      if (k === 'lap') comet(w.at, w.a * .1 + s * w.n, L, a, 1.5, 16);
      else if (k === 'pair') { comet(w.at, s * w.n / 2, L, a, 1.5, 15); comet(function (u) { return w.at(-u); }, s * w.n / 2, L, a, 1.5, 15); }
      else if (k === 'top') comet(w.at, s * (w.a + w.arc), Math.min(w.a * .55, 240), a, 1.6, 12);
      else if (k === 'rise') comet(w.at, -w.arc - w.b + s * (w.b + w.arc + w.a), L * 1.2, a, 1.5, 15);
      else if (k === 'foot') comet(function (u) { return w.at(w.a + 2 * w.arc + w.b + w.a - u); }, s * w.a, Math.min(w.a * .5, 200), a, 1.5, 13);
      else { var h = Math.floor(f * 4), ff = f * 4 - h, m = [0, w.a + w.arc, w.a + w.b + 2 * w.arc, 2 * w.a + w.b + 3 * w.arc, w.n], z = soft(ff * 1.25); comet(w.at, m[h] + (m[h + 1] - m[h]) * z, 46, fade * .85, 1.6, 13); }
    }
  }
  var io = W.IntersectionObserver && new IntersectionObserver(function (L) { L.forEach(function (e) { for (var i = 0, A = cards.concat(words); i < A.length; i++) if (A[i].el === e.target) A[i].on = e.isIntersecting; }); }, { rootMargin: '20px' });
  function free(el, which) { var c = getComputedStyle(el, which).content; return c === 'none' || c === 'normal'; }
  function wear(el, kind) { if (/\balv-/.test(el.className)) return true; var s = free(el, '::after') ? 'a' : free(el, '::before') ? 'b' : ''; if (!s) return false; el.classList.add('alv-' + kind, 'alv-' + s); if (kind === 'sheen') slant(el); return true; }
  /** the band leans as far as it can without touching the sides of its own box: a wide card more, a tall one hardly */
  function slant(el) { var w = el.offsetWidth, h = el.offsetHeight || 1, d = Math.min(18 * Math.PI / 180, Math.atan(.17 * w / h)); el.style.setProperty('--alv-d', (90 + d * 180 / Math.PI).toFixed(1) + 'deg'); el.style.setProperty('--alv-w', (.14 * w * Math.cos(d)).toFixed(1) + 'px'); }
  function rail(el) { var n = el.closest('nav'); return !!n && (n.offsetHeight < 200 || /fixed|sticky/.test(getComputedStyle(n).position)); }      // the bar you tap is not a card, a long list of links is
  function look() {                                                 // find them; runs once the page stands, again after the page drew something new (3 s apart at most)
    var all = D.body.getElementsByTagName('*'), got = [], say = [], big = null, size = 0, bars = 0, i, W1 = innerWidth, lim = Math.min(all.length, 2600), H1 = innerHeight;
    for (i = 0; i < lim; i++) {
      var el = all[i], tag = el.tagName; if (el === cv || tag === 'SCRIPT' || tag === 'STYLE' || el.ownerSVGElement || /^(OPTION|BR|PATH|SVG)$/.test(tag)) continue;
      var r = el.getBoundingClientRect(), cs; if (!r.width || !r.height) continue;
      if (r.height <= 14 && r.height >= 3 && r.width >= 14 && bars < 8 && el.parentElement && !el.childElementCount) {      // a bar: a filled strip inside a longer strip
        var pr = el.parentElement.getBoundingClientRect(); if (pr.height <= 18 && pr.width >= 60 && pr.width <= W1 && r.width <= pr.width + 2) { cs = getComputedStyle(el); var fill = rgb(cs.backgroundColor); if (((fill && fill[3] > .4) || /gradient/.test(cs.backgroundImage)) && !/^(a|button|input)$/i.test(tag) && !el.textContent.trim()) { if (cs.position === 'static') el.style.position = 'relative'; if (wear(el, 'bar')) bars++; } }
      }
      var full = r.width > W1 - 6;
      if (r.width >= 130 && r.height >= 52 && (!full || (over && r.width < W1 + 4 && r.height < H1 * .9)) && r.height <= H1 * 1.7 && got.length < 60) {
        cs = getComputedStyle(el); var bw = parseFloat(cs.borderTopWidth) || 0, q = parseFloat(cs.borderTopLeftRadius) || 0, bg = rgb(cs.backgroundColor), own = (bg && bg[3] > .03) || cs.backgroundImage !== 'none' || cs.boxShadow !== 'none';
        var chart = tag === 'CANVAS' && r.width >= 200 && r.height >= 110, seam = over && (parseFloat(cs.borderRightWidth) || parseFloat(cs.borderBottomWidth) || parseFloat(cs.borderLeftWidth) || own);      // a chart counts as a card; where panels lie edge to edge, their seams do
        if ((chart || (full ? bw > 0 || parseFloat(cs.borderBottomWidth) > 0 : over ? bw > 0 || seam : q >= 5 && (bw > 0 || own))) && cs.position !== 'fixed' && cs.position !== 'sticky' && cs.visibility !== 'hidden' && +cs.opacity > .3 && !el.closest('dialog,[aria-hidden="true"]') && !rail(el)) {
          var inside = got.some(function (c) { return c.solid && c.el.contains(el); }); if (!inside || over) got.push({ el: el, q: q, solid: solid(cs), bw: bw });
        }
      }
      var own1 = ''; for (var c1 = el.firstChild; c1; c1 = c1.nextSibling) if (c1.nodeType === 3) own1 += c1.data;
      if ((!over || opt.over) && say.length < 140 && own1.trim().length > 1 && !/^(BUTTON|SELECT|TEXTAREA)$/.test(tag) && !got.some(function (c) { return c.solid && c.el.contains(el); })) { var range = D.createRange(); range.selectNodeContents(el); var rr = range.getBoundingClientRect(); if (rr.width > 8 && rr.height < H1) say.push({ el: el, x: rr.left - r.left, y: rr.top - r.top, w: rr.width, h: rr.height, on: true }); }
      if (r.width && r.top < H1 * 1.4 && el.childElementCount <= 3) { if (/\d/.test(own1) && own1.trim().length < 16) { var fs = parseFloat(getComputedStyle(el).fontSize); if (fs > size) { size = fs; big = el; } } }
    }
    if (io) { words.forEach(function (q) { io.unobserve(q.el); }); say.forEach(function (q) { io.observe(q.el); }); } words = say;
    if (over) got.sort(function (a, b) { return b.el.offsetWidth * b.el.offsetHeight - a.el.offsetWidth * a.el.offsetHeight; }).splice(24);
    cards = got.map(function (c, k) { var old = null; cards.forEach(function (o) { if (o.el === c.el) old = o; }); if (old) { old.q = c.q; return old; } var n = { el: c.el, q: c.q, on: !io, T: 7 + S.rnd() * 5, o: (k * .37 + S.rnd() * .5) % 1 }; if (io) io.observe(c.el); return n; }); W.OlyAlive.cards = cards.length;
    var worn = D.querySelector('.alv-sheen'); if (worn) slant(worn);
    if (big && size >= 22 && !worn) { var card = null; for (i = 0; i < got.length; i++) if (got[i].el.contains(big)) card = got[i].el; if (card) { var pos = getComputedStyle(card); if (pos.position !== 'static' && pos.overflow !== 'scroll' && pos.overflowY !== 'auto') wear(card, 'sheen'); } }
    lines();
  }
  function lines() {                                                // a light along a drawn chart line: a copy of the line, only a short piece of it seen
    var L = D.querySelectorAll('svg'), n = D.querySelectorAll('.alv-line').length;
    for (var i = 0; i < L.length && n < 3; i++) {
      var s = L[i], b = s.getBoundingClientRect(); if (b.width < 90 || b.height < 18 || s.querySelector('.alv-line')) continue;
      var best = null, far = 80, P = s.querySelectorAll('path,polyline'); if (P.length > 400) continue;
      for (var k = 0; k < P.length; k++) { var p = P[k], cs = getComputedStyle(p), r = p.getBoundingClientRect(); if (cs.fill !== 'none' || cs.stroke === 'none' || r.width < 80 || r.height < 3 || cs.strokeDasharray !== 'none' || !p.getTotalLength) continue; if (r.width > far) { far = r.width; best = p; } }
      if (!best) continue;
      var c = best.cloneNode(false), len = best.getTotalLength(), st = getComputedStyle(best); if (!(len > 0)) continue;
      if (st.vectorEffect === 'non-scaling-stroke') { var m = best.getScreenCTM(), a = null, sum = 0; for (k = 0; k <= 40; k++) { var q = best.getPointAtLength(len * k / 40), X = m.a * q.x + m.c * q.y, Y = m.b * q.x + m.d * q.y; if (a) sum += Math.hypot(X - a[0], Y - a[1]); a = [X, Y]; } len = sum; }
      c.removeAttribute('id'); c.removeAttribute('style'); c.setAttribute('class', 'alv-line'); c.setAttribute('aria-hidden', 'true'); var sw = parseFloat(st.strokeWidth) || 1.5, piece = Math.max(len * .09, 8);
      c.style.cssText = 'fill:none;stroke:rgb(' + part(1) + ');stroke-width:' + (sw * 1.25) + ';stroke-dasharray:' + piece + ' ' + (len + piece) + ';stroke-linecap:round;vector-effect:' + st.vectorEffect + ';pointer-events:none;opacity:.9'; best.after(c); n++;
      if (c.animate) c.animate([{ strokeDashoffset: piece }, { strokeDashoffset: -len, offset: .8 }, { strokeDashoffset: -len }], { duration: 8200 + 1300 * (n % 3), iterations: Infinity, easing: 'steps(' + Math.round((8.2 + 1.3 * (n % 3)) * 30) + ')', delay: n * 700, fill: 'backwards' });
    }
  }
  /** the colour for what the page draws itself: on a page shown as its negative the whole page is turned, so give the page's own side */
  function part(light) { var was = lit, c; lit = !S0.dark; c = tone()[light]; lit = was; return c; }
  function paint() { R.style.setProperty('--alv', part(0)); R.style.setProperty('--alv-hi', part(1)); }
  function dress() {
    var s = D.createElement('style'); s.id = 'oly-alive-css';
    s.textContent = ':is(.alv-a)::after,:is(.alv-b)::before{content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;background-repeat:no-repeat}'
      // both move by transform and opacity alone (the phone's graphics chip does it, nothing is painted again), and never leave their card, so nothing has to be cut off
      + '.alv-sheen.alv-a::after,.alv-sheen.alv-b::before{right:auto;width:45%;opacity:0;background-image:linear-gradient(var(--alv-d,90deg),rgba(var(--alv),0) calc(50% - var(--alv-w,40px)),rgba(var(--alv),.045) calc(50% - var(--alv-w,40px)*.42),rgba(var(--alv-hi),.085) 50%,rgba(var(--alv),.045) calc(50% + var(--alv-w,40px)*.42),rgba(var(--alv),0) calc(50% + var(--alv-w,40px)));animation:alv-sheen 11s linear 1s infinite both}'
      + '.alv-bar.alv-a::after,.alv-bar.alv-b::before{right:auto;width:30%;opacity:0;background-image:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,255,.75),rgba(255,255,255,0));animation:alv-bar 5.4s linear infinite both}'
      + '@keyframes alv-sheen{0%{transform:translate3d(0,0,0);opacity:0}14%{opacity:1}54%{opacity:1}68%,100%{transform:translate3d(122%,0,0);opacity:0}}@keyframes alv-bar{0%{transform:translate3d(0,0,0);opacity:0}18%{opacity:1}52%{opacity:1}70%,100%{transform:translate3d(233%,0,0);opacity:0}}'
      + '@media print{#oly-alive,.alv-line{display:none!important}}';
    D.head.appendChild(s);
  }

  /* ---- the clock: 30 pictures a second, none in a hidden tab, fewer things on a slow machine ---- */
  var T = 40 + Math.random() * 60, last = 0, sum = 0, cnt = 0, fps = 30, raf = 0, beat = 0, beats = 0, gaps = 0, step = 0;
  /** the page comes before its picture: under 25 pictures a second (or over 9 ms for one drawing) it gives up sharpness, then lines, then half its pictures, then everything but the edges.
   *  30 a second is the iPhone's own low power pace, not a slow machine. */
  function slower() { W.OlyAlive.step = ++step; if (step === 1) { cap = 1.25; few = .75; swap(); } else if (step === 2) { cap = 1; few = .5; fps = 20; swap(); } else if (step === 3) fps = 12; else if (step === 4) draw = null; }
  function swap() { cv.style.opacity = '0'; setTimeout(safe(function () { setup(); cv.style.opacity = '1'; }), 900); }      // never a jump in the picture
  function tick(now) {
    if (dead) return end(); raf = requestAnimationFrame(tick); gaps += Math.min(now - beat, 250); beat = now; if (++beats === 90) { if (gaps / 90 > 40) slower(); gaps = beats = 0; }
    var d = now - last; if (d < 1000 / fps - 5) return; last = now; T += Math.min(d, 70) / 1000;
    try {
      var a = performance.now(); g.setTransform(S.k, 0, 0, S.k, 0, 0); g.clearRect(0, 0, S.w, S.h); g.globalCompositeOperation = lit ? 'source-over' : 'lighter';
      if (draw) {
        var box = over && opt.over && D.querySelector(opt.over), b = box && box.getBoundingClientRect();
        if (!over) { draw(T); clear(); } else if (b && b.bottom > 0 && b.top < S.h) { g.save(); g.beginPath(); g.rect(b.left, b.top, b.width, b.height); g.clip(); side(S.front); g.globalCompositeOperation = 'lighter'; draw(T); clear(); side(S.own); g.restore(); }
      }
      edges(T); sum += performance.now() - a;
      if (++cnt === 45) { var ms = sum / cnt; W.OlyAlive.ms = +ms.toFixed(2); sum = cnt = 0; if (ms > 9) slower(); }
    } catch (e) { end(e); }
  }
  function end(e) { dead = true; cancelAnimationFrame(raf); cv.remove(); W.OlyAlive.mode = R.dataset.alive = 'off'; if (e) W.OlyAlive.why = String(e); }
  function safe(f) { return function () { if (dead) return; try { f(); } catch (e) { end(e); } }; }
  function sleep() { cancelAnimationFrame(raf); if (!D.hidden && !dead) { last = beat = performance.now(); gaps = beats = 0; raf = requestAnimationFrame(tick); } }
  function again() { place(); setup(); }
  function start() {
    if (!D.body || innerWidth < 260 || innerHeight < 200) { W.OlyAlive.mode = R.dataset.alive = 'small'; return; }      // a little picture of a page inside another one
    place(); cv.style.opacity = '0'; dress(); setup(); search(); requestAnimationFrame(function () { cv.style.transition = 'opacity 1.6s ease'; cv.style.opacity = '1'; }); sleep();
    D.addEventListener('visibilitychange', sleep); addEventListener('scroll', function () { lastScroll = performance.now(); }, { passive: true, capture: true });
    var wait = 0; addEventListener('resize', function () { clearTimeout(wait); wait = setTimeout(safe(function () { if (innerWidth !== S0.w || Math.abs(innerHeight - S0.h) > 160) { again(); dirty = true; } }), 220); });
    new MutationObserver(function () { clearTimeout(wait); wait = setTimeout(safe(again), 160); }).observe(R, { attributes: true, attributeFilter: ['data-scheme', 'data-theme'] });
    mo = new MutationObserver(function () { dirty = true; }); mo.observe(D.body, { childList: true, subtree: true });
    var n = 0; setInterval(safe(function () { if (D.hidden) return; if (++n === 1 || !cv.isConnected) { var was = over; place(); if (over !== was || !draw) setup(); cv.style.opacity = '1'; } if (dirty && performance.now() > next) search(); }), 3000);
  }
  /** a page that keeps writing itself (a live price) is not searched every time: three times early, then the rarer the longer a search takes (20 ms: every 20 s) */
  var mo = null, next = 0, tries = 0;
  function search() { var a = performance.now(); look(); var d = performance.now() - a; W.OlyAlive.look = Math.round(d); dirty = false; if (mo) mo.takeRecords(); next = ++tries < 4 ? 0 : a + Math.max(6000, d * 1000); }
  function soon() { (W.requestIdleCallback || setTimeout)(safe(start), W.requestIdleCallback ? { timeout: 900 } : 60); }
  soon();
})();
