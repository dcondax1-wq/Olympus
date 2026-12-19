/* Spider ideas preview (owner 2026-12-19: "Give me visuals of what all these would look like"). Ten live mockups, SAMPLE data only.
 * One canvas per idea; only the idea(s) on screen draw (one shared frame loop). Every mockup is a pure function of time t (plus the
 * taps it keeps), so prefers-reduced-motion simply shows one still frame and redraws on a tap. No dollars, no account names, no bot
 * names. Hearts live in localStorage 'spider.picks.v1' (try/catch); Copy gives "Spider picks: 1, 2, 8" to paste to Claude. */
(function () {
  'use strict';
  var NEON = '#A855F7', RED = '#FF4D6D', BLUE = '#4DA3FF', GREEN = '#3DFFA0', FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
  var MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
  var reduce = false; try { reduce = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
  var TAU = Math.PI * 2;

  /* ---------- small helpers ---------- */
  function hash(n) { n = Math.sin(n * 127.1 + 311.7) * 43758.5453; return n - Math.floor(n); }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function lerp(a, b, k) { return a + (b - a) * k; }
  function ease(k) { k = clamp(k, 0, 1); return k * k * (3 - 2 * k); }
  function rgba(hex, a) { var n = parseInt(hex.slice(1), 16); return 'rgba(' + (n >> 16) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + a + ')'; }
  function font(c, w, px, mono) { c.font = w + ' ' + px + 'px ' + (mono ? MONO : FONT); }
  function rr(c, x, y, w, h, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }
  var sprites = {};
  function sprite(col) {   // a soft round glow, drawn once per colour (cheap on phones: no shadowBlur per particle)
    if (sprites[col]) return sprites[col];
    var s = document.createElement('canvas'); s.width = s.height = 64; var g = s.getContext('2d');
    var gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.18, rgba(col, 0.95)); gr.addColorStop(0.5, rgba(col, 0.25)); gr.addColorStop(1, rgba(col, 0));
    g.fillStyle = gr; g.fillRect(0, 0, 64, 64); sprites[col] = s; return s;
  }
  function glow(c, x, y, r, col, a) { c.globalAlpha = a == null ? 1 : a; c.drawImage(sprite(col), x - r, y - r, r * 2, r * 2); c.globalAlpha = 1; }
  function label(c, text, x, y, col, size, align, weight) { font(c, weight || 600, size || 11, true); c.fillStyle = col; c.textAlign = align || 'left'; c.textBaseline = 'middle'; c.fillText(text, x, y); }
  /* the line-drawn spider (like Scout's): top-down, 8 legs walking while it moves */
  function spider(c, x, y, s, t, col, ang, walk) {
    c.save(); c.translate(x, y); c.rotate(ang || 0);
    c.lineCap = 'round'; c.lineJoin = 'round'; c.strokeStyle = col; c.lineWidth = Math.max(1.2, s * 0.09);
    var w = walk == null ? 1 : walk;
    for (var side = -1; side <= 1; side += 2) {
      for (var i = 0; i < 4; i++) {
        var a = (-62 + i * 38) * Math.PI / 180, ph = Math.sin(t * 11 + i * 1.9 + (side > 0 ? 0 : Math.PI)) * 0.22 * w;
        var ka = a + ph, fa = a + ph * 1.6 + (i < 2 ? -0.35 : 0.35);
        var kx = Math.cos(ka) * s * 1.05, ky = Math.sin(ka) * s * 1.05 - s * 0.5;
        var fx = kx + Math.cos(fa) * s * 0.95, fy = ky + Math.sin(fa) * s * 0.95 + s * 0.55;
        c.beginPath(); c.moveTo(side * s * 0.2, 0); c.lineTo(side * kx, ky); c.lineTo(side * fx, fy); c.stroke();
      }
    }
    c.fillStyle = '#05060A';
    c.beginPath(); c.ellipse(0, s * 0.78, s * 0.5, s * 0.62, 0, 0, TAU); c.fill(); c.stroke();
    c.beginPath(); c.arc(0, 0, s * 0.38, 0, TAU); c.fill(); c.stroke();
    c.fillStyle = col; c.beginPath(); c.arc(-s * 0.13, -s * 0.16, s * 0.07, 0, TAU); c.arc(s * 0.13, -s * 0.16, s * 0.07, 0, TAU); c.fill();
    c.strokeStyle = rgba(col, 0.5); c.lineWidth = 1; c.beginPath(); c.moveTo(0, s * 0.4); c.lineTo(0, s * 1.25); c.stroke();
    c.restore();
  }
  function sampleTag(c, R) { label(c, 'SAMPLE DATA', R.x1, R.y0 + 6, 'rgba(196,181,253,.75)', 9, 'right', 600); }

  /* ---------- 1 FED VOICE ---------- */
  var HAWK = { inflation: 1, restrictive: 1, higher: 1, tighten: 1, persistent: 1, hike: 1, vigilant: 1, sticky: 1 };
  var DOVE = { cooling: 1, cut: 1, easing: 1, patient: 1, softening: 1, slower: 1, balanced: 1, lower: 1 };
  var FEDCARDS = [
    ['Chair', 'Inflation remains persistent and policy must stay restrictive for longer'],
    ['Governor A', 'The labor market is cooling and we can be patient with easing'],
    ['NY Fed', 'Risks are balanced but sticky services prices keep us vigilant'],
    ['Vice Chair', 'Growth is softening and a slower path supports a cut next year'],
    ['Governor B', 'We may need to tighten again if inflation runs higher than expected'],
    ['Regional C', 'Lower rents and cooling wages point to easing price pressure'],
  ];
  var SPEAKERS = ['Chair', 'Vice Chair', 'Governor A', 'Governor B', 'NY Fed', 'Regional C'];
  function fedVoice() {
    var layout = null, CW = 230, CH = 104, S = 262, V = 46;
    function lay(c) {
      font(c, 500, 14); layout = FEDCARDS.map(function (fc) {
        var words = fc[1].split(' '), x = 0, y = 0, out = [];
        words.forEach(function (w) {
          var k = w.toLowerCase().replace(/[^a-z]/g, ''), ww = c.measureText(w).width;
          if (x + ww > CW - 24) { x = 0; y += 19; }
          out.push({ w: w, x: x, y: y, ww: ww, s: HAWK[k] ? 1 : DOVE[k] ? -1 : 0 }); x += ww + c.measureText(' ').width;
        });
        return out;
      });
    }
    return {
      acc: '#FF7A59', T0: 14, accL: '#C2410C',
      draw: function (c, R, t) {
        if (!layout) lay(c);
        var scanX = R.x0 + R.w * 0.42, laneY = R.y0 + R.h * 0.6, off = t * V + R.w * 0.75;
        var kmin = Math.ceil((off - R.w - CW) / S), kmax = Math.floor((off + scanX - R.x0) / S) + 1, mood = 0, live = -1;
        // the lane cards
        for (var k = kmin; k <= kmax; k++) {
          if (k < 0) continue;
          var cx = R.x0 + R.w + k * S - off, cy = laneY - CH / 2 + Math.sin(k * 1.7 + t * 0.8) * 6, card = layout[k % layout.length];
          if (cx > R.x1 || cx + CW < R.x0 - 4) { /* still count its words for the mood */ }
          var near = cx < scanX && cx + CW > scanX; if (near) live = k % FEDCARDS.length;
          if (cx < R.x1 && cx + CW > R.x0 - 4) {
            c.fillStyle = 'rgba(14,16,22,.92)'; rr(c, cx, cy, CW, CH, 12); c.fill();
            c.strokeStyle = near ? rgba('#FF7A59', 0.8) : 'rgba(255,255,255,.14)'; c.lineWidth = 1; c.stroke();
            label(c, FEDCARDS[k % FEDCARDS.length][0].toUpperCase() + ' · SPEECH', cx + 12, cy + 15, near ? '#FF7A59' : '#8A93A3', 9);
          }
          card.forEach(function (wd) {
            var wx = cx + 12 + wd.x, read = wx + wd.ww / 2 < scanX, passT = (R.x0 + R.w + k * S + 12 + wd.x + wd.ww / 2 - scanX) / V - R.w * 0.75 / V;
            if (read && wd.s) { var age = t - passT; if (age >= 0) mood += wd.s * Math.exp(-age / 5); }
            if (cx >= R.x1 || cx + CW <= R.x0 - 4) return;
            var wy = cy + 40 + wd.y;
            if (read && wd.s) { glow(c, wx + wd.ww / 2, wy, wd.ww * 0.75, wd.s > 0 ? RED : BLUE, 0.55); }
            font(c, read && wd.s ? 700 : 500, 14); c.textAlign = 'left'; c.textBaseline = 'middle';
            c.fillStyle = read ? (wd.s > 0 ? '#FF8FA3' : wd.s < 0 ? '#9CCBFF' : '#C9CED8') : '#5C6472'; c.fillText(wd.w, wx, wy);
          });
        }
        // the scan beam + the spider reading
        var g = c.createLinearGradient(0, laneY - CH, 0, laneY + CH);
        g.addColorStop(0, rgba(NEON, 0)); g.addColorStop(0.5, rgba(NEON, 0.35)); g.addColorStop(1, rgba(NEON, 0));
        c.fillStyle = g; c.fillRect(scanX - 1, laneY - CH * 0.8, 2, CH * 1.6);
        c.strokeStyle = rgba(NEON, 0.6); c.lineWidth = 1; c.beginPath(); c.moveTo(scanX, laneY - CH * 0.8 - 26); c.lineTo(scanX, laneY - CH * 0.8); c.stroke();
        spider(c, scanX, laneY - CH * 0.8 - 34, 11, t, '#FF7A59', Math.PI, 0.5);
        // the needle meter
        var m = Math.tanh(mood / 2.2), mx = R.x0 + R.w / 2, my = R.y0 + Math.min(104, R.h * 0.26), mr = Math.min(84, R.w * 0.25);
        c.lineWidth = 10; c.lineCap = 'butt';
        for (var i = 0; i < 40; i++) {
          var a0 = Math.PI + i / 40 * Math.PI, a1 = a0 + Math.PI / 40 - 0.012, f = i / 39;
          c.strokeStyle = f < 0.5 ? rgba(BLUE, 0.25 + (0.5 - f) * 1.2) : rgba(RED, 0.25 + (f - 0.5) * 1.2);
          c.beginPath(); c.arc(mx, my, mr, a0, a1); c.stroke();
        }
        var na = Math.PI * 1.5 + m * Math.PI * 0.46 + Math.sin(t * 3) * 0.015;
        c.strokeStyle = '#fff'; c.lineWidth = 2.5; c.lineCap = 'round'; c.beginPath(); c.moveTo(mx, my); c.lineTo(mx + Math.cos(na) * (mr - 4), my + Math.sin(na) * (mr - 4)); c.stroke();
        glow(c, mx + Math.cos(na) * (mr - 4), my + Math.sin(na) * (mr - 4), 12, m > 0 ? RED : BLUE);
        c.fillStyle = '#fff'; c.beginPath(); c.arc(mx, my, 5, 0, TAU); c.fill();
        label(c, 'DOVE', mx - mr - 6, my + 14, '#9CCBFF', 10, 'left'); label(c, 'HAWK', mx + mr + 6, my + 14, '#FF8FA3', 10, 'right');
        label(c, 'FED MOOD', mx, my + 18, '#C9CED8', 10, 'center');
        label(c, (m > 0.15 ? 'Leaning hawk' : m < -0.15 ? 'Leaning dove' : 'Balanced'), mx, my + 36, m > 0.15 ? '#FF8FA3' : m < -0.15 ? '#9CCBFF' : '#fff', 15, 'center', 700);
        // speaker list
        var sy = laneY + CH / 2 + 34, sx = R.x0, gap = 8;
        font(c, 600, 11, true); label(c, 'SPEAKERS THIS WEEK', R.x0, sy - 16, '#8A93A3', 9);
        SPEAKERS.forEach(function (sp) {
          var w = c.measureText(sp).width + 18; font(c, 600, 11, true);
          if (sx + w > R.x1) { sx = R.x0; sy += 30; }
          var on = live >= 0 && FEDCARDS[live][0] === sp;
          c.fillStyle = on ? rgba('#FF7A59', 0.22) : 'rgba(255,255,255,.05)'; rr(c, sx, sy - 11, w, 22, 11); c.fill();
          c.strokeStyle = on ? '#FF7A59' : 'rgba(255,255,255,.14)'; c.lineWidth = 1; c.stroke();
          label(c, sp, sx + w / 2, sy, on ? '#fff' : '#A3AAB6', 11, 'center'); font(c, 600, 11, true); sx += w + gap;
        });
        sampleTag(c, R);
      },
    };
  }

  /* ---------- 2 BIG MONEY (tug of war, contracts) ---------- */
  var LEV = [-38200, -41500, -44900, -47300, -45100, -49800, -53600, -51200, -55900, -58400, -54700, -61300];
  var AM = [71400, 69800, 66200, 64900, 67500, 63100, 60400, 62800, 58300, 55100, 57900, 52600];
  function bigMoney() {
    var self = {
      acc: '#00E5FF', T0: 6, accL: '#0E7490', week: -1, held: 0,
      ctl: function (box) {
        box.innerHTML = '<span>WEEK</span><input type="range" min="1" max="12" step="1" value="12" aria-label="Week, 1 to 12"><output>12 of 12</output>';
        var inp = box.querySelector('input'), out = box.querySelector('output');
        inp.addEventListener('input', function () { self.week = +inp.value - 1; self.held = now(); out.textContent = inp.value + ' of 12'; kick(); });
        self.sync = function (w) { if (+inp.value !== w + 1) { inp.value = w + 1; out.textContent = (w + 1) + ' of 12'; } };
      },
      draw: function (c, R, t) {
        var auto = self.week < 0 || now() - self.held > 7000, wf;
        if (auto) { wf = (t / 1.8) % 13; if (wf > 11) wf = 11; self.week = -1; } else wf = self.week;
        var w0 = Math.floor(wf), w1 = Math.min(11, w0 + 1), k = ease(wf - w0);
        if (self.sync) self.sync(Math.round(wf) > 11 ? 11 : Math.round(wf));
        var lev = lerp(LEV[w0], LEV[w1], k), am = lerp(AM[w0], AM[w1], k), diff = am + lev;   // >0: asset managers pull harder
        var cx = R.x0 + R.w / 2, ry = R.y0 + R.h * 0.42, half = Math.min(R.w * 0.46, 420);
        var knot = cx + clamp(diff / 40000, -1, 1) * half * 0.55;
        // centre line + zone
        c.strokeStyle = rgba(NEON, 0.7); c.lineWidth = 1.5; c.setLineDash([4, 5]); c.beginPath(); c.moveTo(cx, ry - 90); c.lineTo(cx, ry + 70); c.stroke(); c.setLineDash([]);
        glow(c, cx, ry - 92, 10, NEON, 0.8);
        label(c, 'MIDDLE', cx, ry - 104, '#C4B5FD', 9, 'center');
        // pullers
        function team(side, col, n, pull) {
          for (var i = 0; i < n; i++) {
            var px = cx + side * (half - 8 - i * 26), lean = side * (0.32 + pull * 0.2) + Math.sin(t * 4 + i) * 0.04, py = ry + 8;
            c.save(); c.translate(px, py); c.rotate(lean); c.strokeStyle = col; c.lineWidth = 2.4; c.lineCap = 'round';
            c.beginPath(); c.moveTo(0, -30); c.lineTo(0, 6); c.moveTo(0, 6); c.lineTo(-8, 26); c.moveTo(0, 6); c.lineTo(8, 26);
            c.moveTo(0, -18); c.lineTo(-side * 14, -10); c.stroke(); c.fillStyle = col; c.beginPath(); c.arc(0, -36, 5.5, 0, TAU); c.fill(); c.restore();
          }
        }
        team(-1, '#FF6B8B', 4, Math.abs(lev) / 60000); team(1, '#00E5FF', 4, am / 75000);
        // rope with a twist pattern
        c.lineCap = 'round';
        function ropeY(x) { return ry - 2 + Math.sin((x - knot) * 0.035 + t * 2) * 1.6; }
        c.strokeStyle = '#5B6270'; c.lineWidth = 7; c.beginPath();
        for (var x = cx - half; x <= cx + half; x += 6) { if (x === cx - half) c.moveTo(x, ropeY(x)); else c.lineTo(x, ropeY(x)); }
        c.stroke();
        c.strokeStyle = '#D7DCE4'; c.lineWidth = 1.4;
        for (x = cx - half; x < cx + half; x += 8) { c.beginPath(); c.moveTo(x, ropeY(x) - 3); c.lineTo(x + 5, ropeY(x) + 3); c.stroke(); }
        // the knot
        var kc = diff > 0 ? '#00E5FF' : '#FF6B8B';
        glow(c, knot, ry - 2, 34, kc, 0.9);
        c.fillStyle = '#fff'; c.beginPath(); c.arc(knot, ry - 2, 8, 0, TAU); c.fill();
        c.strokeStyle = kc; c.lineWidth = 2; c.beginPath(); c.arc(knot, ry - 2, 12, 0, TAU); c.stroke();
        // labels
        var ly = ry + 64;
        label(c, 'LEVERAGED FUNDS', cx - half, ly, '#FF6B8B', 10, 'left'); label(c, 'ASSET MANAGERS', cx + half, ly, '#00E5FF', 10, 'right');
        label(c, 'net short', cx - half, ly + 18, '#8A93A3', 10, 'left'); label(c, 'net long', cx + half, ly + 18, '#8A93A3', 10, 'right');
        label(c, Math.round(-lev).toLocaleString('en-US'), cx - half, ly + 40, '#fff', 20, 'left', 700); label(c, Math.round(am).toLocaleString('en-US'), cx + half, ly + 40, '#fff', 20, 'right', 700);
        label(c, 'contracts', cx - half, ly + 60, '#8A93A3', 10, 'left'); label(c, 'contracts', cx + half, ly + 60, '#8A93A3', 10, 'right');
        label(c, 'NQ · WEEK ' + (Math.round(wf) + 1) + ' OF 12', cx, R.y0 + 16, '#E6F7FF', 11, 'center');
        // 12-week knot history
        var by = Math.min(R.y1 - 14, ly + 110), bw = Math.min(22, (half * 2) / 14);
        label(c, 'WHERE THE KNOT SAT, 12 WEEKS', cx, by - 46, '#8A93A3', 9, 'center');
        for (var i = 0; i < 12; i++) {
          var d = (AM[i] + LEV[i]) / 40000, bx = cx + (i - 5.5) * (bw + 4), on = i === Math.round(wf);
          c.fillStyle = on ? (d > 0 ? '#00E5FF' : '#FF6B8B') : (d > 0 ? 'rgba(0,229,255,.35)' : 'rgba(255,107,139,.35)');
          var bh = Math.abs(d) * 30 + 2; c.fillRect(bx - bw / 2, d > 0 ? by - 14 - bh : by - 14, bw, bh);
        }
        c.strokeStyle = rgba(NEON, 0.6); c.lineWidth = 1; c.beginPath(); c.moveTo(cx - half * 0.6, by - 14); c.lineTo(cx + half * 0.6, by - 14); c.stroke();
        sampleTag(c, R);
      },
    };
    return self;
  }

  /* ---------- 3 INSIDER FIREFLIES ---------- */
  var NESTS = [['Apple', 0.2], ['Nvidia', 0.1], ['Microsoft', 0.25], ['Amazon', 0.15], ['Meta', 0.3], ['Alphabet', 0.2], ['Broadcom', 0.35], ['Tesla', 0.45]];
  var ROLES = ['Director', 'Chief Financial Officer', 'Chief Executive', 'Board member', 'General Counsel', 'Chief Operating Officer', 'Director', 'Chief Technology Officer'];
  function fireflies() {
    var self = { acc: '#9DFFB0', T0: 9, accL: '#15803D', sel: -1, selT: 0, rects: [] };
    self.draw = function (c, R, t) {
      var cols = R.w > 700 ? 4 : 2, rows = 8 / cols, cw = R.w / cols, chh = (R.h - 30) / rows;
      self.rects = [];
      label(c, 'TAP A NEST', R.x0, R.y0 + 6, '#9DFFB0', 10, 'left');
      NESTS.forEach(function (n, i) {
        var cx = R.x0 + cw * (i % cols + 0.5), cy = R.y0 + 30 + chh * (Math.floor(i / cols) + 0.5), on = self.sel === i;
        self.rects.push([cx, cy, cw, chh]);
        // fireflies rising from the nest
        var P = 0.55 + i * 0.07, j0 = Math.floor((t - 3.4) / P), j1 = Math.floor(t / P);
        c.globalCompositeOperation = 'lighter';
        for (var j = j0; j <= j1; j++) {
          var age = t - j * P - hash(j * 9 + i) * P; if (age < 0 || age > 3.4) continue;
          var buy = hash(j * 13.3 + i * 7.1) < n[1], col = buy ? GREEN : RED;
          var fx = cx + (hash(j + i * 3.1) - 0.5) * cw * 0.5 + Math.sin(age * 3 + j) * 9, fy = cy - 8 - age * chh * 0.24;
          var a = Math.min(1, age * 3) * (1 - age / 3.4) * (0.6 + 0.4 * Math.sin(t * 12 + j));
          glow(c, fx, fy, buy ? 11 : 8, col, a);
        }
        c.globalCompositeOperation = 'source-over';
        // the nest
        var pulse = 0.5 + 0.5 * Math.sin(t * 2 + i);
        glow(c, cx, cy, cw * 0.34, on ? '#9DFFB0' : NEON, on ? 0.55 : 0.18 + pulse * 0.1);
        c.strokeStyle = on ? '#9DFFB0' : rgba(NEON, 0.75); c.lineWidth = on ? 2 : 1.3;
        c.beginPath(); c.ellipse(cx, cy, cw * 0.26, 10, 0, 0, TAU); c.stroke();
        c.strokeStyle = 'rgba(255,255,255,.18)'; c.lineWidth = 1;
        for (var s = 0; s < 3; s++) { c.beginPath(); c.ellipse(cx, cy + 1, cw * (0.2 - s * 0.05), 6 - s * 1.5, 0, 0, TAU); c.stroke(); }
        label(c, n[0], cx, cy + 24, on ? '#fff' : '#D7DCE4', 13, 'center', 650);
        var buys = Math.round(n[1] * 12), sells = 12 - buys + (i % 3);
        label(c, buys + ' buy · ' + sells + ' sell', cx, cy + 41, '#8A93A3', 10, 'center');
      });
      // the sample filing card
      if (self.sel >= 0) {
        var k = reduce ? 1 : ease((now() - self.selT) / 260), n = NESTS[self.sel], cw2 = Math.min(R.w, 380), ch2 = 132;
        var x = R.x0 + (R.w - cw2) / 2, y = R.y1 - ch2 + (1 - k) * 30;
        c.globalAlpha = k; c.fillStyle = 'rgba(8,12,10,.96)'; rr(c, x, y, cw2, ch2, 14); c.fill(); c.strokeStyle = '#9DFFB0'; c.lineWidth = 1.2; c.stroke();
        var sold = hash(self.sel * 4.7) > n[1];
        label(c, 'SAMPLE FILING · FORM 4', x + 14, y + 18, '#9DFFB0', 9);
        label(c, n[0], x + 14, y + 44, '#fff', 18, 'left', 700);
        label(c, ROLES[self.sel], x + 14, y + 66, '#A3AAB6', 12, 'left', 500);
        label(c, (sold ? 'Sold ' : 'Bought ') + (8000 + Math.round(hash(self.sel) * 40) * 500).toLocaleString('en-US') + ' shares', x + 14, y + 92, sold ? '#FF8FA3' : '#7CFFB8', 15, 'left', 700);
        label(c, 'filed 2 days ago · tap again to close', x + 14, y + 114, '#8A93A3', 10, 'left', 500);
        c.globalAlpha = 1;
      }
      sampleTag(c, R);
    };
    self.tap = function (x, y) {
      var hit = -1;
      self.rects.forEach(function (r, i) { if (Math.abs(x - r[0]) < r[2] * 0.45 && y > r[1] - r[3] * 0.7 && y < r[1] + 50) hit = i; });
      self.sel = hit === self.sel ? -1 : hit; self.selT = now();
    };
    return self;
  }

  /* ---------- 4 PAPER SPIDER ---------- */
  var ABSTRACTS = [
    ['Overnight ranges and the opening drive', ['We study index futures from 2010 to 2024.', 'Breaks of the overnight high revert within', '45 minutes in 61% of sessions.*', 'Effects are stronger on high-volume days.']],
    ['Volatility regimes and stop placement', ['Fixed-tick stops underperform in high-vol', 'regimes; stops scaled to range improve', 'the win rate by 6 points.*', 'We discuss slippage and data limits.']],
    ['Liquidity sweeps in electronic markets', ['Order books thin near prior swing extremes.', 'Price runs those levels then reverses', 'more often than chance after 10 a.m.*', 'Sample: 1.2 million five-minute bars.']],
    ['Calendar effects in equity index futures', ['Pre-holiday sessions show positive drift', 'in 14 of 20 years tested.*', 'The effect fades after 2015 in mega-caps.', 'Robustness checks follow.']],
    ['Macro surprises and intraday trend', ['Jobs-report surprises set the day trend', 'by 10:30 in 58% of releases.*', 'Option dealer hedging amplifies moves.', 'Code and data are available.']],
  ];
  function paperSpider() {
    var lines = [];
    ABSTRACTS.forEach(function (a, ai) { lines.push({ s: a[0], title: 1, ai: ai }); a[1].forEach(function (l) { lines.push({ s: l.replace('*', ''), test: /\*$/.test(l), ai: ai }); }); lines.push({ s: '', gap: 1 }); });
    var LH = 22, V = 16;
    return {
      acc: '#F0ABFC', T0: 22, accL: '#A21CAF',
      draw: function (c, R, t) {
        var colW = Math.min(R.w - Math.min(84, R.w * 0.22) - 14, 560), x0 = R.x0, top = R.y0 + 24, bot = R.y1 - 8, readY = top + (bot - top) * 0.45;
        var total = lines.length * LH, scroll = t * V, base = top + 40;
        var jarW = Math.min(84, R.w * 0.22), jx = R.x1 - jarW, jy = bot - 150;
        label(c, 'RESEARCH FEED · arXiv (sample)', x0, R.y0 + 6, '#F0ABFC', 10);
        c.save(); c.beginPath(); c.rect(x0 - 4, top, colW + 8, bot - top); c.clip();
        var count = 37, flying = [];
        for (var rep = Math.floor(scroll / total) - 1; rep <= Math.floor(scroll / total) + 1; rep++) {
          lines.forEach(function (ln, li) {
            var y = base + rep * total + li * LH - scroll, passT = (base + rep * total + li * LH - readY) / V;
            if (ln.test && t > passT) {
              if (rep >= 0 && t > passT + 1.3) count++;
              if (t - passT < 1.3) flying.push([x0 + 40, y, (t - passT) / 1.3]);
            }
            if (y < top - LH || y > bot + LH || ln.gap) return;
            var lit = ln.test && t > passT;
            if (lit) { c.fillStyle = rgba('#F0ABFC', 0.2); font(c, 600, 12.5); rr(c, x0 - 4, y - 10, c.measureText(ln.s).width + 10, 20, 5); c.fill(); }
            font(c, ln.title ? 700 : lit ? 600 : 400, ln.title ? 13.5 : 12.5);
            c.fillStyle = ln.title ? '#fff' : lit ? '#FBE3FF' : (Math.abs(y - readY) < 12 ? '#E2E6EE' : '#6E7684');
            c.textAlign = 'left'; c.textBaseline = 'middle'; c.fillText(ln.s, x0, y);
          });
        }
        c.restore();
        // reading line + spider walking it
        c.strokeStyle = rgba(NEON, 0.55); c.lineWidth = 1; c.beginPath(); c.moveTo(x0 - 4, readY + 11); c.lineTo(x0 + colW, readY + 11); c.stroke();
        var sx = x0 + 10 + (0.5 - 0.5 * Math.cos(t * 0.9)) * (colW - 30), dir = Math.sin(t * 0.9) >= 0 ? 1 : -1;
        spider(c, sx, readY + 22, 9, t, '#F0ABFC', dir > 0 ? -Math.PI / 2 : Math.PI / 2, 1);
        // the jar
        c.strokeStyle = 'rgba(255,255,255,.55)'; c.lineWidth = 1.5; rr(c, jx, jy, jarW, 140, 16); c.stroke();
        c.fillStyle = 'rgba(240,171,252,.06)'; c.fill();
        c.fillStyle = 'rgba(255,255,255,.35)'; rr(c, jx + 8, jy - 10, jarW - 16, 12, 4); c.fill();
        var stack = Math.min(9, count % 10 + 3);
        for (var i = 0; i < stack; i++) { c.fillStyle = i % 2 ? rgba('#F0ABFC', 0.75) : rgba(NEON, 0.8); rr(c, jx + 10 + (i % 2) * 6, jy + 124 - i * 11, jarW - 26, 8, 3); c.fill(); }
        label(c, 'TO TEST', jx + jarW / 2, jy - 46, '#C9CED8', 10, 'center');
        label(c, String(count), jx + jarW / 2, jy - 26, '#F0ABFC', 24, 'center', 700);
        // ideas flying into the jar
        flying.forEach(function (f) {
          var k = ease(f[2]), fx = lerp(f[0], jx + jarW / 2, k), fy = lerp(f[1], jy + 20, k) - Math.sin(k * Math.PI) * 60;
          glow(c, fx, fy, 16, '#F0ABFC', 1 - k * 0.3); c.fillStyle = '#fff'; rr(c, fx - 10, fy - 4, 20, 8, 3); c.fill();
        });
        sampleTag(c, R);
      },
    };
  }

  /* ---------- 5 NIGHT SHIFT ---------- */
  function nightShift() {
    var N = 32, path = [], p = 0;
    for (var i = 0; i < N; i++) { p += (hash(i * 3.3) - 0.5) * 1.8 + (i > 14 && i < 19 ? -0.6 : 0) + (i > 24 ? 0.55 : 0); path.push(p); }
    var lo = Math.min.apply(null, path), hi = Math.max.apply(null, path), sweeps = [], runH = -1e9, runL = 1e9;
    path.forEach(function (v, i) { if (i > 3 && v > runH) sweeps.push([i, 1]); if (i > 3 && v < runL) sweeps.push([i, -1]); runH = Math.max(runH, v); runL = Math.min(runL, v); });
    var PER = 22;
    return {
      acc: '#9AB8FF', T0: 15.5, accL: '#3B5BDB',
      draw: function (c, R, t) {
        var ph = (t % PER) / PER, hr = 18 + ph * 15.75, clock = hr % 24;   // 18:00 -> 09:45 ET
        var gy = R.y1 - 20, skyH = gy - R.y0;
        // sky by session
        var dawn = clamp((hr - 26) / 7, 0, 1), sun = clamp((hr - 32.6) / 1.2, 0, 1);
        var g = c.createLinearGradient(0, R.y0, 0, gy);
        g.addColorStop(0, 'rgb(' + Math.round(lerp(3, 22, dawn)) + ',' + Math.round(lerp(6, 58, dawn)) + ',' + Math.round(lerp(18, 104, dawn)) + ')');   // night navy -> dawn blue (no purple sky)
        g.addColorStop(1, 'rgb(' + Math.round(lerp(10, 236, dawn * 0.8)) + ',' + Math.round(lerp(14, 128, dawn * 0.8)) + ',' + Math.round(lerp(40, 92, dawn * 0.8)) + ')');   // horizon -> coral
        c.fillStyle = g; c.fillRect(R.x0 - 20, R.y0, R.w + 40, skyH);
        // stars + moon (Asia)
        var night = 1 - dawn;
        for (var s = 0; s < 40; s++) glow(c, R.x0 + hash(s) * R.w, R.y0 + hash(s + 50) * skyH * 0.6, 3, '#FFFFFF', night * (0.4 + 0.4 * Math.sin(t * 2 + s)));
        var mk = clamp((hr - 18) / 10, 0, 1), mx = lerp(R.x0 + 30, R.x1 - 30, mk), my = R.y0 + 60 + Math.pow(mk - 0.5, 2) * 4 * skyH * 0.25;
        if (night > 0.05) { glow(c, mx, my, 40, '#C9D8FF', night * 0.6); c.fillStyle = rgba('#EEF3FF', night); c.beginPath(); c.arc(mx, my, 13, 0, TAU); c.fill();
          c.fillStyle = rgba('#0A1028', night); c.beginPath(); c.arc(mx + 6, my - 4, 11, 0, TAU); c.fill(); }
        if (sun > 0) { var sy = gy - sun * 70; glow(c, R.x0 + R.w * 0.7, sy, 90, '#FF9A7A', sun); c.fillStyle = '#FFF4EC'; c.beginPath(); c.arc(R.x0 + R.w * 0.7, sy, 18, 0, TAU); c.fill(); }
        // the skyline = the overnight NQ path
        var bw = R.w / N, shown = Math.floor(ph * N * 1.02);
        for (var i = 0; i < N; i++) {
          var h = 40 + (path[i] - lo) / (hi - lo) * (skyH * 0.55), x = R.x0 + i * bw, live = i <= shown;
          c.fillStyle = live ? '#070912' : 'rgba(7,9,18,.45)'; c.fillRect(x, gy - h, bw - 1, h);
          c.strokeStyle = live ? rgba('#9AB8FF', 0.35) : 'rgba(154,184,255,.08)'; c.lineWidth = 1; c.strokeRect(x + 0.5, gy - h + 0.5, bw - 2, h);
          if (live) for (var w = 0; w < h / 9 - 1; w++) if (hash(i * 31 + w) > 0.62) { c.fillStyle = rgba(hash(i + w) > 0.5 ? '#FFE9D6' : '#BFD3FF', 0.7 * (0.6 + 0.4 * night)); c.fillRect(x + 2 + (w % 2) * (bw / 2 - 1), gy - h + 5 + w * 9, Math.max(1.5, bw / 2 - 4), 3); }
        }
        // lightning on swept highs / lows
        sweeps.forEach(function (sw) {
          var i = sw[0], at = i / N, age = (ph - at) * PER; if (age < 0 || age > 1.1) return;
          var h = 40 + (path[i] - lo) / (hi - lo) * (skyH * 0.55), x = R.x0 + (i + 0.5) * bw, a = Math.max(0, 1 - age / 1.1) * (age < 0.15 ? 1 : 0.7 + 0.3 * Math.sin(age * 40));
          var col = sw[1] > 0 ? '#FF7EB6' : '#7EE7FF';
          c.strokeStyle = rgba(col, a); c.lineWidth = 2.2; c.beginPath(); var yy = R.y0 + 10, xx = x + 30 * (hash(i) - 0.5);
          c.moveTo(xx, yy); for (var z = 1; z <= 6; z++) { yy = lerp(R.y0 + 10, gy - h, z / 6); xx = lerp(xx, x, 0.5) + (hash(i * 7 + z) - 0.5) * 22 * (1 - z / 6); c.lineTo(xx, yy); } c.stroke();
          glow(c, x, gy - h, 30, col, a);
          label(c, sw[1] > 0 ? 'HIGH SWEPT' : 'LOW SWEPT', x, gy - h - 16, rgba(col, a), 9, 'center');
        });
        c.fillStyle = '#05060B'; c.fillRect(R.x0 - 20, gy, R.w + 40, R.y1 - gy + 20);
        // session ribbon
        var ses = hr < 26 ? 'ASIA' : hr < 33.5 ? 'LONDON' : 'NEW YORK OPEN';
        label(c, ses, R.x0, R.y0 + 8, ses === 'ASIA' ? '#C9D8FF' : ses === 'LONDON' ? '#FFB8C8' : '#FFFFFF', 12, 'left', 700);
        var hh = Math.floor(clock), mm = Math.floor((clock - hh) * 60);
        label(c, (hh < 10 ? '0' : '') + hh + ':' + (mm < 10 ? '0' : '') + mm + ' ET', R.x1, R.y0 + 24, '#fff', 18, 'right', 700);
        if (hr > 33.5) label(c, '9:30 SUNRISE', R.x0 + R.w * 0.7, gy - 100, '#FFF4EC', 11, 'center', 700);
        // timeline
        c.fillStyle = 'rgba(255,255,255,.12)'; c.fillRect(R.x0, R.y1 - 8, R.w, 3); c.fillStyle = '#9AB8FF'; c.fillRect(R.x0, R.y1 - 8, R.w * ph, 3);
        [['6P', 0], ['2A', 8 / 15.75], ['9:30', 15.5 / 15.75]].forEach(function (m) { label(c, m[0], R.x0 + R.w * m[1], R.y1 + 4, '#8A93A3', 9, m[1] > 0.9 ? 'right' : 'left'); });
        sampleTag(c, { x1: R.x1, y0: R.y0 + 34 });
      },
    };
  }

  /* ---------- 6 BOT'S EYES (R units only) ---------- */
  function botsEyes() {
    var bars = [], o = 100;
    for (var i = 0; i < 56; i++) {
      var drift = i < 20 ? -0.12 : i < 22 ? -0.45 : i === 22 ? 0 : i < 44 ? 0.32 : 0.05, cl;
      if (i === 22) { bars.push({ o: o, h: o + 0.2, l: 95.9, c: 97.2 }); o = 97.2; continue; }
      cl = o + drift + (hash(i * 5.1) - 0.5) * 0.9;
      if (i < 22) cl = Math.max(cl, 96.8);
      var b = { o: o, c: cl, h: Math.max(o, cl) + hash(i * 2.2) * 0.5, l: Math.min(o, cl) - hash(i * 3.7) * 0.5 };
      if (i < 22) b.l = Math.max(b.l, 96.6);
      bars.push(b); o = cl;
    }
    var ASIA = 96.5, LDN = 101.4, ENTRY = 97.4, STOP = 95.9 - 0.25, R1 = ENTRY - STOP, TGT = ENTRY + 3 * R1, SPD = 0.32;
    var hitT = 0; for (i = 24; i < 56; i++) if (bars[i].h >= TGT) { hitT = i; bars[i].h = TGT + 0.05; break; }
    return {
      acc: '#FF5EDB', T0: 15, accL: '#BE185D',
      draw: function (c, R, t) {
        var cyc = (bars.length + 10) * SPD, ph = t % cyc, n = Math.min(bars.length, Math.floor(ph / SPD) + 1), part = clamp(ph / SPD - (n - 1), 0, 1);
        var pl = Math.min(ASIA, STOP) - 0.8, phh = Math.max(LDN, TGT) + 0.6, ax = R.x1 - 52, top = R.y0 + 30, bot = R.y1 - 10;
        function Y(v) { return lerp(bot, top, (v - pl) / (phh - pl)); }
        var cw = (ax - R.x0 - 6) / bars.length;
        label(c, 'THE BOT SEES', R.x0, R.y0 + 6, '#FF5EDB', 10);
        // levels
        function lvl(v, col, txt, dash, from) { c.strokeStyle = col; c.lineWidth = 1.2; c.setLineDash(dash || []); c.beginPath(); c.moveTo(R.x0 + (from || 0) * cw, Y(v)); c.lineTo(ax, Y(v)); c.stroke(); c.setLineDash([]); label(c, txt, R.x0 + 4 + (from || 0) * cw, Y(v) - 8, col, 9); }
        lvl(ASIA, 'rgba(126,231,255,.7)', 'ASIA LOW', [5, 4]); lvl(LDN, 'rgba(255,184,200,.7)', 'LONDON HIGH', [5, 4]);
        var entered = n > 23;
        if (entered) {
          var k = ease((n - 24 + part) / 2);
          c.globalAlpha = k;
          c.fillStyle = 'rgba(61,255,160,.07)'; c.fillRect(R.x0 + 23 * cw, Y(TGT), ax - R.x0 - 23 * cw, Y(ENTRY) - Y(TGT));
          c.fillStyle = 'rgba(255,77,109,.09)'; c.fillRect(R.x0 + 23 * cw, Y(ENTRY), ax - R.x0 - 23 * cw, Y(STOP) - Y(ENTRY));
          lvl(TGT, GREEN, 'TARGET +3R', null, 23); lvl(ENTRY, '#FFFFFF', 'ENTRY', null, 23); lvl(STOP, RED, 'STOP · 1 tick past the sweep', null, 23);
          c.globalAlpha = 1;
        }
        // candles
        for (var i = 0; i < n; i++) {
          var b = bars[i], x = R.x0 + i * cw + cw / 2, last = i === n - 1, cl = last ? lerp(b.o, b.c, part) : b.c;
          var hh = last ? Math.max(b.o, cl, lerp(b.o, b.h, part)) : b.h, ll = last ? Math.min(b.o, cl, lerp(b.o, b.l, part)) : b.l;
          var up = cl >= b.o, col = up ? '#3DFFA0' : '#FF4D6D';
          c.strokeStyle = col; c.lineWidth = 1; c.beginPath(); c.moveTo(x, Y(hh)); c.lineTo(x, Y(ll)); c.stroke();
          c.fillStyle = up ? 'rgba(61,255,160,.85)' : 'rgba(255,77,109,.85)'; c.fillRect(x - cw * 0.32, Math.min(Y(b.o), Y(cl)), cw * 0.64, Math.max(1, Math.abs(Y(b.o) - Y(cl))));
        }
        // sweep marker
        if (n > 22) { var sx = R.x0 + 22.5 * cw, sy = Y(95.9) + 14, a = n === 23 ? part : 1; glow(c, sx, Y(95.9), 22, '#FF5EDB', a * 0.9);
          c.fillStyle = rgba('#FF5EDB', a); c.beginPath(); c.moveTo(sx, sy - 6); c.lineTo(sx - 6, sy + 4); c.lineTo(sx + 6, sy + 4); c.closePath(); c.fill(); label(c, 'SWEEP', sx, sy + 14, rgba('#FF5EDB', a), 10, 'center', 700); }
        // R ruler
        c.strokeStyle = 'rgba(255,255,255,.25)'; c.lineWidth = 1; c.beginPath(); c.moveTo(ax + 6, top); c.lineTo(ax + 6, bot); c.stroke();
        var price = n ? (n === bars.length ? bars[n - 1].c : lerp(bars[n - 1].o, bars[n - 1].c, part)) : 100;
        if (entered) {
          for (var r = -1; r <= 3; r++) { var yy = Y(ENTRY + r * R1); c.beginPath(); c.moveTo(ax + 2, yy); c.lineTo(ax + 10, yy); c.stroke(); label(c, (r > 0 ? '+' : '') + r + 'R', ax + 14, yy, r === 3 ? GREEN : r === -1 ? RED : '#A3AAB6', 10); }
          var done = hitT && n > hitT, rNow = done ? 3 : (price - ENTRY) / R1;
          label(c, (rNow >= 0 ? '+' : '') + rNow.toFixed(1) + 'R', R.x1, R.y0 + 6, rNow >= 0 ? GREEN : RED, 20, 'right', 700);
          if (done) { var fa = clamp((n - hitT) / 3, 0, 1); glow(c, R.x0 + (hitT + 0.5) * cw, Y(TGT), 40, GREEN, 1 - fa * 0.5); label(c, 'TARGET HIT', R.x0 + R.w * 0.45, Y(TGT) - 22, GREEN, 13, 'center', 700); }
        } else label(c, n > 21 ? 'watching the sweep' : 'waiting for a sweep', R.x1, R.y0 + 6, '#A3AAB6', 11, 'right');
        sampleTag(c, { x1: R.x1, y0: R.y0 + 26 });
      },
    };
  }

  /* ---------- 7 SEASONALITY SPIRAL ---------- */
  function seasonSpiral() {
    var dots = [];
    for (var y = 0; y < 6; y++) for (var d = 1; d <= 365; d++) {
      var wd = (d + y * 1) % 7; if (wd === 0 || wd === 6) continue;
      if (y === 5 && d > 353) continue;   // 2026 up to today (Dec 19)
      var season = Math.sin((d / 365) * TAU * 2 + 0.6) * 0.25 + (d > 345 ? 0.35 : 0) + (d > 250 && d < 290 ? -0.3 : 0);
      var mv = season + (hash(y * 400 + d) - 0.5) * 2.1;
      dots.push([y, d, mv]);
    }
    return {
      acc: '#C9F0FF', T0: 4, accL: '#0369A1',
      draw: function (c, R, t) {
        var cx = R.x0 + R.w / 2, cy = R.y0 + Math.min(R.h * 0.44, R.w * 0.5 + 20), maxR = Math.min(R.w * 0.47, R.h * 0.4), r0 = maxR * 0.2, ring = (maxR - r0) / 6;
        var sweep = (t * 0.25) % 1, weekA = -Math.PI / 2 + (351 / 365) * TAU;
        // this-week wedge
        var wg = c.createRadialGradient(cx, cy, r0 * 0.5, cx, cy, maxR + 10);
        wg.addColorStop(0, rgba(NEON, 0.05)); wg.addColorStop(1, rgba(NEON, 0.32));
        c.fillStyle = wg; c.beginPath(); c.moveTo(cx, cy); c.arc(cx, cy, maxR + 12, weekA - 0.09, weekA + 0.09); c.closePath(); c.fill();
        c.strokeStyle = NEON; c.lineWidth = 1.2; c.beginPath(); c.moveTo(cx, cy); c.lineTo(cx + Math.cos(weekA) * (maxR + 16), cy + Math.sin(weekA) * (maxR + 16)); c.stroke();
        // spiral guide
        c.strokeStyle = 'rgba(201,240,255,.1)'; c.lineWidth = 1; c.beginPath();
        for (var a = 0; a <= 6 * TAU; a += 0.05) { var rr0 = r0 + (a / TAU) * ring, xx = cx + Math.cos(a - Math.PI / 2) * rr0, yy = cy + Math.sin(a - Math.PI / 2) * rr0; if (a === 0) c.moveTo(xx, yy); else c.lineTo(xx, yy); }
        c.stroke();
        // dots
        var pulse = 0.5 + 0.5 * Math.sin(t * 4), revealed = reduce ? 1 : clamp(t / 3, 0, 1);
        dots.forEach(function (p, i) {
          if (i / dots.length > revealed) return;
          var f = p[1] / 365, ang = -Math.PI / 2 + f * TAU, rad = r0 + (p[0] + f) * ring, x = cx + Math.cos(ang) * rad, y = cy + Math.sin(ang) * rad;
          var wk = p[1] >= 349 && p[1] <= 355, up = p[2] > 0, mag = clamp(Math.abs(p[2]) / 1.2, 0.2, 1);
          c.fillStyle = up ? rgba('#3DFFA0', 0.25 + mag * 0.6) : rgba('#FF4D6D', 0.25 + mag * 0.6);
          var s = wk ? 3 + pulse : 1.6 + mag * 0.9; c.fillRect(x - s / 2, y - s / 2, s, s);
          if (wk) glow(c, x, y, 10 + pulse * 4, up ? '#3DFFA0' : '#FF4D6D', 0.7);
        });
        // sweep hand
        var sa = -Math.PI / 2 + sweep * TAU; c.strokeStyle = 'rgba(201,240,255,.35)'; c.lineWidth = 1; c.beginPath(); c.moveTo(cx, cy); c.lineTo(cx + Math.cos(sa) * maxR, cy + Math.sin(sa) * maxR); c.stroke();
        // year labels + months
        for (var y = 0; y < 6; y++) label(c, String(2021 + y), cx + 3, cy - (r0 + y * ring) - ring * 0.02 + 0, 'rgba(201,240,255,.55)', 8, 'left');
        ['JAN', 'APR', 'JUL', 'OCT'].forEach(function (m, i) { var a = -Math.PI / 2 + i * TAU / 4; label(c, m, cx + Math.cos(a) * (maxR + 14), cy + Math.sin(a) * (maxR + 14), '#8A93A3', 9, 'center'); });
        glow(c, cx, cy, 16, '#C9F0FF', 0.6); label(c, 'NQ', cx, cy, '#fff', 11, 'center', 700);
        var ty = cy + maxR + 34;
        label(c, 'THIS WEEK (DEC 15-19)', cx, ty, '#C4B5FD', 10, 'center');
        label(c, 'Usually up: 4 of 5 years', cx, ty + 22, '#fff', 16, 'center', 700);
        label(c, 'avg +0.9% · sample', cx, ty + 42, '#8A93A3', 11, 'center', 500);
        label(c, '● up day', R.x0, R.y0 + 6, '#3DFFA0', 10); label(c, '● down day', R.x0 + 74, R.y0 + 6, '#FF4D6D', 10);
        sampleTag(c, R);
      },
    };
  }

  /* ---------- 8 MISSION CONTROL ---------- */
  var HUBS = ['Rates', 'Volatility', 'Gamma', 'Liquidity', 'Calendar', 'Earnings', 'Terrain', 'Scout', 'Twins', 'Brain'];
  var HUBC = ['#8CC8FF', '#FF5A5F', '#C6FF5A', '#6CF2D2', '#FF9F7A', '#FF6FAE', '#4D8DFF', '#FF3D7F', '#7DEBFF', '#B9A6FF'];   // no gold, even as a hub colour
  var SPIDERS = ['Scout', 'Jumper', 'Weaver', 'Runner'];
  function mission() {
    var self = { acc: '#7FFFD4', T0: 8, accL: '#0F766E', zoom: -1, zT: 0, rects: [] };
    function mini(c, i, x, y, w, h, t, big) {
      if (w < 6 || h < 6) return;
      var col = HUBC[i], kind = i % 5, s = big ? 2 : 1;
      c.lineWidth = 1.5 * s; c.strokeStyle = col;
      if (kind === 0) { c.beginPath(); for (var k = 0; k <= 30; k++) { var xx = x + k / 30 * w, yy = y + h / 2 + Math.sin(k * 0.5 + t * 2 + i) * h * 0.22 + Math.sin(k * 1.3 + i) * h * 0.1; if (k) c.lineTo(xx, yy); else c.moveTo(xx, yy); } c.stroke(); glow(c, x + w, y + h / 2 + Math.sin(15 + t * 2 + i) * h * 0.22 + Math.sin(39 + i) * h * 0.1, 8 * s, col); }
      else if (kind === 1) { var r = Math.min(w, h * 2) * 0.42; c.beginPath(); c.arc(x + w / 2, y + h * 0.85, r, Math.PI, TAU); c.stroke(); var a = Math.PI * (1.5 + 0.4 * Math.sin(t * 1.3 + i)); c.strokeStyle = '#fff'; c.beginPath(); c.moveTo(x + w / 2, y + h * 0.85); c.lineTo(x + w / 2 + Math.cos(a) * r * 0.9, y + h * 0.85 + Math.sin(a) * r * 0.9); c.stroke(); }
      else if (kind === 2) { for (k = 0; k < 9; k++) { var bh = (0.3 + 0.6 * (0.5 + 0.5 * Math.sin(t * 2.2 + k * 0.8 + i))) * h; c.fillStyle = rgba(col, 0.75); c.fillRect(x + k * w / 9 + 1, y + h - bh, w / 9 - 3, bh); } }
      else if (kind === 3) { for (k = 0; k < 3; k++) { var rr2 = ((t * 0.5 + k / 3) % 1) * Math.min(w, h) * 0.5; c.strokeStyle = rgba(col, 1 - rr2 / (Math.min(w, h) * 0.5)); c.beginPath(); c.arc(x + w / 2, y + h / 2, rr2, 0, TAU); c.stroke(); } glow(c, x + w / 2, y + h / 2, 8 * s, col); }
      else { for (k = 0; k < 14; k++) glow(c, x + hash(k + i * 20) * w, y + ((hash(k * 3 + i) + t * 0.15 * (0.5 + hash(k))) % 1) * h, 5 * s, col, 0.8); }
    }
    self.draw = function (c, R, t) {
      // ticker
      var tk = 'NQ 21,480 ▲0.4%   ·   ES 6,112 ▲0.3%   ·   VIX 14.2 ▼   ·   10Y 4.12%   ·   GAMMA +   ·   NEXT: JOBLESS CLAIMS THU   ·   SCOUT READ 3 FILINGS   ·   ';
      font(c, 600, 11, true); var tw = c.measureText(tk).width, tx = R.x0 - ((t * 40) % tw);
      c.fillStyle = 'rgba(127,255,212,.06)'; c.fillRect(R.x0 - 20, R.y0 + 2, R.w + 40, 24);
      c.strokeStyle = rgba(NEON, 0.5); c.lineWidth = 1; c.beginPath(); c.moveTo(R.x0 - 20, R.y0 + 26); c.lineTo(R.x1 + 20, R.y0 + 26); c.stroke();
      c.save(); c.beginPath(); c.rect(R.x0, R.y0, R.w, 30); c.clip(); c.fillStyle = '#7FFFD4'; c.textBaseline = 'middle'; c.textAlign = 'left'; c.fillText(tk + tk, tx, R.y0 + 14); c.restore();
      // tiles
      var cols = R.w > 700 ? 5 : 2, rows = 10 / cols, gy0 = R.y0 + 38, spH = 66, gh = R.h - 38 - spH - 8, tw2 = (R.w - (cols - 1) * 8) / cols, th = (gh - (rows - 1) * 8) / rows;
      self.rects = [];
      var zk = self.zoom >= 0 ? (reduce ? 1 : ease((now() - self.zT) / 320)) : 0;
      HUBS.forEach(function (name, i) {
        var x = R.x0 + (i % cols) * (tw2 + 8), y = gy0 + Math.floor(i / cols) * (th + 8);
        self.rects.push([x, y, tw2, th]);
        if (self.zoom === i) return;
        c.globalAlpha = 1 - zk * 0.8;
        c.fillStyle = 'rgba(12,14,20,.9)'; rr(c, x, y, tw2, th, 10); c.fill(); c.strokeStyle = rgba(HUBC[i], 0.35); c.lineWidth = 1; c.stroke();
        label(c, String(i + 1).padStart(2, '0') + ' ' + name.toUpperCase(), x + 8, y + 12, HUBC[i], 9);
        c.save(); c.beginPath(); c.rect(x + 4, y + 20, tw2 - 8, th - 24); c.clip(); mini(c, i, x + 8, y + 22, tw2 - 16, th - 28, t, false); c.restore();
        c.globalAlpha = 1;
      });
      // spiders strip
      var sy = R.y1 - spH + 4, sw = (R.w - 24) / 4;
      label(c, 'SCOUT · 4 SPIDERS WORKING', R.x0, sy - 4, '#8A93A3', 9);
      SPIDERS.forEach(function (n, i) {
        var x = R.x0 + i * (sw + 8), prog = (t * (0.08 + i * 0.03) + i * 0.3) % 1;
        c.fillStyle = 'rgba(255,255,255,.08)'; c.fillRect(x, sy + 46, sw, 3); c.fillStyle = '#7FFFD4'; c.fillRect(x, sy + 46, sw * prog, 3);
        spider(c, x + 10 + prog * (sw - 20), sy + 28, 5, t * (1 + i * 0.3), i === 0 ? '#FF3D7F' : '#7FFFD4', -Math.PI / 2, 1);
        label(c, n, x, sy + 12, '#D7DCE4', 10, 'left', 600);
      });
      // the zoomed tile
      if (self.zoom >= 0) {
        var r = self.rects[self.zoom], zx = lerp(r[0], R.x0, zk), zy = lerp(r[1], gy0, zk), zw = lerp(r[2], R.w, zk), zh = lerp(r[3], gh, zk), i = self.zoom;
        c.fillStyle = 'rgba(10,12,18,.97)'; rr(c, zx, zy, zw, zh, 14); c.fill(); c.strokeStyle = HUBC[i]; c.lineWidth = 1.4; c.stroke();
        label(c, 'HUB ' + (i + 1) + ' · ' + HUBS[i].toUpperCase(), zx + 14, zy + 18, HUBC[i], 11 + zk * 3, 'left', 700);
        c.save(); c.beginPath(); c.rect(zx + 8, zy + 34, zw - 16, zh - 60); c.clip(); mini(c, i, zx + 20, zy + 44, zw - 40, zh - 84, t, true); c.restore();
        label(c, 'tap to go back', zx + zw / 2, zy + zh - 16, '#8A93A3', 10, 'center');
      }
      sampleTag(c, { x1: R.x1, y0: R.y1 - 66 - 10 });
    };
    self.tap = function (x, y) {
      if (self.zoom >= 0) { self.zoom = -1; return; }
      self.rects.forEach(function (r, i) { if (x > r[0] && x < r[0] + r[2] && y > r[1] && y < r[1] + r[3]) { self.zoom = i; self.zT = now(); } });
    };
    return self;
  }

  /* ---------- 9 RULES WATCH (sample text, not real rules) ---------- */
  var RULE_LINES = [
    'SAMPLE RULES — not any real firm',
    '1. Daily loss limit: 2% of starting balance.',
    '2. Trailing drawdown follows the end-of-day high.',
    '3. News trading allowed outside 2 minutes.',
    '4. Consistency: best day under 40% of profit.',
    '5. Payout after 5 winning days.',
    '6. Max contracts scale with the buffer.',
  ];
  var CHANGES = [[3, '3. News trading allowed outside 5 minutes.'], [4, '4. Consistency: best day under 30% of profit.'], [5, '5. Payout after 7 winning days.']];
  function rulesWatch() {
    var PER = 9, self = { acc: '#F5F5F5', T0: 6.2, accL: '#101318', ack: -1, rect: null };
    self.draw = function (c, R, t) {
      var cyc = Math.floor(t / PER), ph = (t % PER) / PER, ch = CHANGES[cyc % CHANGES.length], changed = ph > 0.3, k = ease((ph - 0.3) / 0.12);
      var dx = R.x0, dw = Math.min(R.w, 560), dy = R.y0 + 132, lh = 30;
      // radar
      var rx = R.x1 - 44, ry = R.y0 + 44, rr1 = 36, sa = t * 2.2;
      c.strokeStyle = 'rgba(245,245,245,.25)'; c.lineWidth = 1; [1, 0.66, 0.33].forEach(function (f) { c.beginPath(); c.arc(rx, ry, rr1 * f, 0, TAU); c.stroke(); });
      var sg = c.createConicGradient ? c.createConicGradient(sa - 0.9, rx, ry) : null;
      if (sg) { sg.addColorStop(0, rgba(NEON, 0)); sg.addColorStop(0.14, rgba(NEON, 0.55)); sg.addColorStop(0.15, rgba(NEON, 0)); c.fillStyle = sg; c.beginPath(); c.arc(rx, ry, rr1, 0, TAU); c.fill(); }
      c.strokeStyle = NEON; c.lineWidth = 1.5; c.beginPath(); c.moveTo(rx, ry); c.lineTo(rx + Math.cos(sa) * rr1, ry + Math.sin(sa) * rr1); c.stroke();
      if (changed) glow(c, rx + 14, ry - 10, 10, '#3DFFA0', 0.6 + 0.4 * Math.sin(t * 6));
      var since = Math.floor((t * 2.2 % TAU) / TAU * 60);
      label(c, 'LAST CHECKED', rx, ry + rr1 + 14, '#8A93A3', 9, 'center'); label(c, since + ' s ago', rx, ry + rr1 + 28, '#fff', 11, 'center', 700);
      // bell
      var bx = R.x0 + 22, by = R.y0 + 40, ring = changed && self.ack !== cyc ? Math.sin(t * 22) * Math.exp(-(ph - 0.3) * PER * 0.8) * 0.5 : 0;
      self.rect = [bx - 26, by - 30, 52, 60];
      c.save(); c.translate(bx, by - 18); c.rotate(ring); c.strokeStyle = '#F5F5F5'; c.lineWidth = 2; c.lineJoin = 'round';
      c.beginPath(); c.moveTo(-14, 26); c.lineTo(14, 26); c.quadraticCurveTo(10, 20, 10, 8); c.quadraticCurveTo(10, -4, 0, -6); c.quadraticCurveTo(-10, -4, -10, 8); c.quadraticCurveTo(-10, 20, -14, 26); c.stroke();
      c.beginPath(); c.arc(0, 30, 3.5, 0, TAU); c.fillStyle = '#F5F5F5'; c.fill(); c.restore();
      if (changed && self.ack !== cyc) { c.fillStyle = RED; c.beginPath(); c.arc(bx + 12, by - 26, 9, 0, TAU); c.fill(); label(c, '1', bx + 12, by - 26, '#fff', 10, 'center', 700);
        label(c, 'RULE CHANGED · tap the bell', bx + 34, by - 14, '#FF8FA3', 11, 'left', 700); }
      else label(c, changed ? 'Seen · watching' : 'No change · watching', bx + 34, by - 14, '#A3AAB6', 11, 'left', 600);
      // the document
      var dh = (RULE_LINES.length + 1) * lh + 24;
      c.fillStyle = 'rgba(240,242,246,.97)'; rr(c, dx, dy, dw, dh, 12); c.fill();
      var row = 0;
      RULE_LINES.forEach(function (ln, i) {
        var y = dy + 26 + row * lh;
        font(c, i === 0 ? 700 : 500, i === 0 ? 12 : 13, i === 0); c.textAlign = 'left'; c.textBaseline = 'middle';
        if (changed && i === ch[0]) {
          c.fillStyle = rgba('#FF4D6D', 0.14 * k); c.fillRect(dx + 8, y - 12, dw - 16, 24);
          c.fillStyle = '#A11B32'; c.fillText(ln, dx + 16, y); var lw = c.measureText(ln).width;
          c.strokeStyle = '#D61F45'; c.lineWidth = 1.8; c.beginPath(); c.moveTo(dx + 14, y); c.lineTo(dx + 16 + lw * k, y); c.stroke();
          row++; y = dy + 26 + row * lh;
          c.globalAlpha = k; c.fillStyle = 'rgba(21,160,90,.16)'; c.fillRect(dx + 8, y - 12, dw - 16, 24); c.fillStyle = '#0E7A43'; font(c, 650, 13); c.fillText(ch[1], dx + 16, y);
          c.fillStyle = '#0E7A43'; c.fillRect(dx + 8, y - 12, 3, 24); c.globalAlpha = 1;
        } else { c.fillStyle = i === 0 ? '#7E22CE' : '#2A2F38'; c.fillText(ln, dx + 16, y); }
        row++;
      });
      if (!changed) { c.globalAlpha = 0.6; label(c, ' ', dx, dy, '#000', 9); c.globalAlpha = 1; }
      label(c, '■ removed', dx, dy + dh + 18, '#FF8FA3', 10); label(c, '■ added', dx + 90, dy + dh + 18, '#7CFFB8', 10);
      sampleTag(c, { x1: R.x1, y0: dy + dh + 12 });
    };
    self.tap = function (x, y) { var r = self.rect; if (r && x > r[0] && x < r[0] + r[2] + 180 && y > r[1] && y < r[1] + r[3]) self.ack = Math.floor(clockT() / PER); };
    return self;
  }

  /* ---------- 10 ECONOMY PULSE ---------- */
  var CLAIMS = [212, 219, 224, 208, 231, 227, 239, 244, 236, 229, 241, 252, 238, 226, 219, 233];
  function econPulse() {
    var BEAT = 1.15;
    return {
      acc: '#39FF14', T0: 7, accL: '#15803D',
      draw: function (c, R, t) {
        var top = R.y0 + 64, h = Math.min(200, R.h * 0.42), mid = top + h * 0.6, V = 90;
        // ECG paper
        c.strokeStyle = 'rgba(57,255,20,.07)'; c.lineWidth = 1;
        for (var gx = R.x0; gx <= R.x1; gx += 20) { c.beginPath(); c.moveTo(gx, top); c.lineTo(gx, top + h); c.stroke(); }
        for (var gy = top; gy <= top + h; gy += 20) { c.beginPath(); c.moveTo(R.x0, gy); c.lineTo(R.x1, gy); c.stroke(); }
        function amp(k) { var v = CLAIMS[((k % CLAIMS.length) + CLAIMS.length) % CLAIMS.length]; return (v - 190) / 70; }
        function sig(x) {   // value at screen x (the head of the line is the right edge)
          var tt = t - (R.x1 - x) / V, k = Math.floor(tt / BEAT), p = tt / BEAT - k, a = amp(k);
          if (p > 0.3 && p < 0.34) return -0.12 * a;
          if (p >= 0.34 && p < 0.4) return (1 - Math.abs(p - 0.37) / 0.03) * a;
          if (p >= 0.4 && p < 0.45) return -0.25 * a * (1 - Math.abs(p - 0.425) / 0.025);
          if (p > 0.55 && p < 0.7) return 0.12 * Math.sin((p - 0.55) / 0.15 * Math.PI);
          return 0;
        }
        c.strokeStyle = '#39FF14'; c.lineWidth = 2; c.lineJoin = 'round'; c.beginPath();
        for (var x = R.x0; x <= R.x1; x += 2) { var y = mid - sig(x) * h * 0.55; if (x === R.x0) c.moveTo(x, y); else c.lineTo(x, y); }
        c.stroke();
        c.strokeStyle = 'rgba(57,255,20,.25)'; c.lineWidth = 6; c.stroke();
        glow(c, R.x1, mid - sig(R.x1) * h * 0.55, 18, '#39FF14');
        var kNow = Math.floor(t / BEAT), cur = CLAIMS[kNow % CLAIMS.length], prev = CLAIMS[(kNow + CLAIMS.length - 1) % CLAIMS.length];
        label(c, 'WEEKLY JOBLESS CLAIMS', R.x0, R.y0 + 8, '#8A93A3', 10);
        label(c, cur + 'k', R.x0, R.y0 + 36, '#fff', 30, 'left', 700);
        label(c, (cur >= prev ? '▲ +' : '▼ ') + (cur - prev) + 'k vs last week', R.x0 + 86, R.y0 + 38, cur > prev ? '#FF8FA3' : '#7CFFB8', 12, 'left', 600);
        label(c, 'taller beat = more people filing', R.x1, R.y0 + 8, '#8A93A3', 10, 'right', 500);
        // growth nowcast gauge
        var gx0 = R.x0 + R.w / 2, gy0 = top + h + Math.min(130, R.y1 - top - h - 20), gr = Math.min(110, R.w * 0.3, (gy0 - top - h) - 20), now2 = 2.4 + Math.sin(t * 0.7) * 0.08;
        c.lineCap = 'round';
        for (var i = 0; i < 28; i++) { var f = i / 27, a = Math.PI + f * Math.PI; c.strokeStyle = f < 2 / 7 ? rgba(RED, 0.75) : f < 3 / 7 ? 'rgba(255,255,255,.4)' : rgba('#39FF14', 0.3 + f * 0.6); c.lineWidth = 8; c.beginPath(); c.arc(gx0, gy0, gr, a, a + Math.PI / 30); c.stroke(); }
        var na = Math.PI + clamp((now2 + 2) / 7, 0, 1) * Math.PI;
        c.strokeStyle = '#fff'; c.lineWidth = 2.5; c.beginPath(); c.moveTo(gx0, gy0); c.lineTo(gx0 + Math.cos(na) * (gr - 12), gy0 + Math.sin(na) * (gr - 12)); c.stroke();
        c.fillStyle = '#fff'; c.beginPath(); c.arc(gx0, gy0, 5, 0, TAU); c.fill();
        label(c, '-2%', gx0 - gr, gy0 + 16, '#8A93A3', 9, 'center'); label(c, '+5%', gx0 + gr, gy0 + 16, '#8A93A3', 9, 'center');
        label(c, 'GROWTH NOWCAST', gx0, gy0 - gr - 18, '#8A93A3', 9, 'center');
        label(c, '+' + now2.toFixed(1) + '%', gx0, gy0 + 30, '#39FF14', 22, 'center', 700);
        sampleTag(c, { x1: R.x1, y0: R.y0 + 56 });
      },
    };
  }

  /* ---------- the ten ideas ---------- */
  var IDEAS = [
    { n: 'Fed Voice', line: 'Fed speeches drift in; the spider reads them, hawk words glow red, dove words blue, and the Fed-mood needle swings.', src: 'Source later: <b>federalreserve.gov speeches</b> · free', make: fedVoice },
    { n: 'Big Money', line: 'A tug of war on NQ between leveraged funds and asset managers. Drag the week slider: the knot moves.', src: 'Source later: <b>CFTC weekly report</b> · free · contracts only', make: bigMoney },
    { n: 'Insider Fireflies', line: 'Big tech names as glowing nests: green fireflies for insider buys, red for sells. Tap a nest for a filing card.', src: 'Source later: <b>SEC Form 4</b> · free', make: fireflies },
    { n: 'Paper Spider', line: 'A spider reads research abstracts, marks ideas we can test and drops them into the "To test" jar.', src: 'Source later: <b>arXiv</b> · free', make: paperSpider },
    { n: 'Night Shift', line: 'NQ overnight as a city skyline: Asia under the moon, London at dawn, swept highs and lows strike as lightning, 9:30 sunrise.', src: 'Data: <b>our NQ futures bars</b>', make: nightShift },
    { n: "Bot's Eyes", line: 'An NQ replay as the bot sees it: levels, the sweep, then entry, stop and target appear as they happen. R units only.', src: 'Data: <b>our NQ futures bars</b>', make: botsEyes },
    { n: 'Seasonality Spiral', line: 'Every NQ day since 2021 on a spiral clock, green up, red down. This week is lit, with what it usually does.', src: 'Data: <b>our NQ futures bars, 2021-2026</b>', make: seasonSpiral },
    { n: 'Mission Control', line: 'All 10 data hubs as live mini tiles plus the 4 Scout spiders, a ticker on top. Tap a tile to zoom in.', src: 'Data: <b>the 10 hubs + Scout</b>', make: mission },
    { n: 'Rules Watch', line: 'Watches the rules page: a radar checks it, changes show as a redline (red out, green in) and the bell rings. Tap the bell.', src: 'Sample text only · source later: <b>each firm\'s rules page</b>', make: rulesWatch },
    { n: 'Economy Pulse', line: 'A heartbeat line whose beats follow weekly jobless claims, plus a gauge for the economy\'s growth nowcast.', src: 'Source later: <b>Dept. of Labor + Atlanta Fed</b> · free', make: econPulse },
  ];

  /* ---------- page wiring ---------- */
  var T_START = performance.now();
  function now() { return performance.now(); }
  function clockT() { return reduce ? 0 : (now() - T_START) / 1000; }
  var track = document.getElementById('track'), dotsEl = document.getElementById('dots'), picksT = document.getElementById('picksT'), copyB = document.getElementById('copy');
  var KEY = 'spider.picks.v1', picks = [];
  try { var raw = JSON.parse(localStorage.getItem(KEY) || '[]'); if (Array.isArray(raw)) picks = raw.filter(function (v) { return v >= 1 && v <= 10; }); } catch (e) { picks = []; }
  function savePicks() { try { localStorage.setItem(KEY, JSON.stringify(picks)); } catch (e) { /* storage blocked: picks still work on this visit */ } }
  var HEART = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12 20s-7-4.4-9.2-8.6C1.2 8.2 3 4.8 6.4 4.8c2 0 3.3 1.1 4 2.3h3.2c.7-1.2 2-2.3 4-2.3 3.4 0 5.2 3.4 3.6 6.6C19 15.6 12 20 12 20z"/></svg>';
  var slides = IDEAS.map(function (idea, i) {
    var m = idea.make(), el = document.createElement('section');
    el.className = 'sp-slide'; el.setAttribute('aria-roledescription', 'slide'); el.setAttribute('aria-label', (i + 1) + ' of 10: ' + idea.n);
    el.style.setProperty('--acc', m.acc); el.style.setProperty('--acc-l', m.accL);
    el.innerHTML = '<div class="sp-stage"><canvas role="img" aria-label="' + idea.n + ' mockup: ' + idea.line.replace(/"/g, '') + '"></canvas></div>'
      + '<div class="sp-card"><div class="sp-head"><span class="sp-num">' + String(i + 1).padStart(2, '0') + '</span><h2 class="sp-name">' + idea.n + '</h2>'
      + '<button class="sp-heart" type="button" aria-pressed="false" aria-label="Heart idea ' + (i + 1) + ', ' + idea.n + '">' + HEART + '</button></div>'
      + '<p class="sp-line">' + idea.line + '</p><p class="sp-src">' + idea.src + '</p>' + (m.ctl ? '<div class="sp-ctl"></div>' : '') + '</div>';
    track.appendChild(el);
    if (m.ctl) m.ctl(el.querySelector('.sp-ctl'));
    var cv = el.querySelector('canvas'), S = { el: el, cv: cv, c: cv.getContext('2d'), m: m, w: 0, h: 0, R: null, dirty: true };
    cv.addEventListener('click', function (ev) {
      if (!m.tap) return; var b = cv.getBoundingClientRect(); m.tap(ev.clientX - b.left, ev.clientY - b.top); S.dirty = true; kick();
    });
    var hb = el.querySelector('.sp-heart');
    hb.addEventListener('click', function () {
      var n = i + 1, at = picks.indexOf(n); if (at >= 0) picks.splice(at, 1); else picks.push(n);
      picks.sort(function (a, b) { return a - b; }); savePicks(); paintPicks();
    });
    S.heart = hb;
    var d = document.createElement('button'); d.type = 'button'; d.setAttribute('aria-label', 'Idea ' + (i + 1) + ': ' + idea.n); d.innerHTML = '<i></i>';
    d.addEventListener('click', function () { go(i); }); dotsEl.appendChild(d); S.dot = d;
    return S;
  });
  function pickText() { return 'Spider picks: ' + (picks.length ? picks.join(', ') : 'none'); }
  function paintPicks() {
    picksT.innerHTML = 'Your picks: <b>' + (picks.length ? picks.join(', ') : 'none yet') + '</b>';
    slides.forEach(function (S, i) { var on = picks.indexOf(i + 1) >= 0; S.heart.setAttribute('aria-pressed', on ? 'true' : 'false'); S.dot.classList.toggle('is-hearted', on); });
  }
  paintPicks();
  copyB.addEventListener('click', function () {
    var txt = pickText();
    function done() { copyB.textContent = 'Copied'; copyB.classList.add('is-done'); setTimeout(function () { copyB.textContent = 'Copy'; copyB.classList.remove('is-done'); }, 1600); }
    function fallback() { try { var ta = document.createElement('textarea'); ta.value = txt; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove(); } catch (e) { /* */ } done(); }
    try { if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(done, fallback); else fallback(); } catch (e) { fallback(); }
    copyB.setAttribute('data-copied', txt);
  });

  var cur = 0;
  function width() { return track.clientWidth || 1; }
  function go(i) { i = clamp(i, 0, slides.length - 1); track.scrollTo({ left: i * width(), behavior: reduce ? 'auto' : 'smooth' }); }
  function onScroll() {
    var i = Math.round(track.scrollLeft / width());
    if (i !== cur || !slides[cur].dot.hasAttribute('aria-current')) {
      slides.forEach(function (S, k) { if (k === i) S.dot.setAttribute('aria-current', 'true'); else S.dot.removeAttribute('aria-current'); });
      cur = i;
    }
    slides.forEach(function (S) { S.dirty = true; }); kick();
  }
  track.addEventListener('scroll', onScroll, { passive: true });
  document.addEventListener('keydown', function (e) {
    if (e.target && /INPUT|TEXTAREA/.test(e.target.tagName)) return;
    if (e.key === 'ArrowRight') { e.preventDefault(); go(cur + 1); } else if (e.key === 'ArrowLeft') { e.preventDefault(); go(cur - 1); }
  });
  try { var h0 = /^#(\d+)$/.exec(location.hash); if (h0) setTimeout(function () { track.scrollLeft = (clamp(+h0[1], 1, 10) - 1) * width(); onScroll(); }, 0); } catch (e) { /* */ }

  function measure(S) {
    var b = S.cv.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1);
    var w = Math.max(1, Math.round(b.width)), h = Math.max(1, Math.round(b.height));
    if (w !== S.w || h !== S.h) { S.w = w; S.h = h; S.cv.width = Math.round(w * dpr); S.cv.height = Math.round(h * dpr); S.dpr = dpr; }
    var card = S.el.querySelector('.sp-card').getBoundingClientRect(), top = document.querySelector('.sp-top').getBoundingClientRect();
    var y0 = Math.max(10, top.bottom - b.top + 6), y1 = Math.min(h - 10, card.top - b.top - 12);
    var mw = Math.min(w - 32, 980), x0 = (w - mw) / 2;
    if (w >= 900) { y1 = Math.min(h - 10, card.top - b.top - 12); }
    if (y1 - y0 < 240) y1 = Math.min(h - 8, y0 + 240);
    S.R = { x0: x0, x1: x0 + mw, y0: y0, y1: y1, w: mw, h: y1 - y0 };
  }
  window.addEventListener('resize', function () { slides.forEach(function (S) { S.w = 0; S.dirty = true; }); kick(); });
  var mo = new MutationObserver(function () { slides.forEach(function (S) { S.w = 0; S.dirty = true; }); kick(); });
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

  function drawSlide(S, t) {
    measure(S);
    var c = S.c; c.setTransform(S.dpr, 0, 0, S.dpr, 0, 0); c.clearRect(0, 0, S.w, S.h);
    c.fillStyle = '#000'; c.fillRect(0, 0, S.w, S.h);
    var vg = c.createRadialGradient(S.w / 2, S.R.y0 + S.R.h * 0.45, 10, S.w / 2, S.R.y0 + S.R.h * 0.45, Math.max(S.w, S.h) * 0.7);
    vg.addColorStop(0, rgba(S.m.acc, 0.07)); vg.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = vg; c.fillRect(0, 0, S.w, S.h);
    try { S.m.draw(c, S.R, t); } catch (e) { if (window.console) console.error(e); }
    S.dirty = false;
  }
  var raf = 0, hidden = false;
  function visible() { var f = track.scrollLeft / width(), a = Math.floor(f), b = Math.ceil(f); return a === b ? [a] : [a, b]; }
  function frame() {
    raf = 0; if (hidden) return;
    var t = reduce ? 0 : clockT();
    visible().forEach(function (i) { var S = slides[i]; if (!S) return; if (!reduce || S.dirty) drawSlide(S, reduce ? S.m.T0 : t); });
    if (!reduce) raf = requestAnimationFrame(frame);
    else if (slides.some(function (S) { return S.m.zoom >= 0 && now() - S.m.zT < 400; })) raf = requestAnimationFrame(frame);
  }
  function kick() { if (!raf && !hidden) raf = requestAnimationFrame(frame); }
  document.addEventListener('visibilitychange', function () { hidden = document.hidden; if (!hidden) { slides.forEach(function (S) { S.dirty = true; }); kick(); } });
  window.SpiderIdeas = { go: go, picks: function () { return picks.slice(); }, text: pickText };
  onScroll();
})();
