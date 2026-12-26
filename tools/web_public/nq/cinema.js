/* CINEMA (owner 2026-12-06: "I honestly like the look of A"): the NQ home's first screen as one 3D film set.
   Today's NQ closes = a glowing ribbon running into violet fog; an open trade = gold TARGET / violet ENTRY / red STOP light planes; each account =
   a glass tower filled to its way to pass (or to payout). Tap a tower or an account card: the camera flies to it and its sheet slides up.
   "Zoom in" flies the camera to the price itself. Every number is real HTML on top of the scene (textContent only).
   Data (never invented, never a 2nd feed read): window.NQ_DECK = { hero, goals, pay, bots } (nq.js, event 'nq:deck'),
   bars = window.NQ_HOME.bars (event 'nq-home') else NQCHART.S.model.candles (event 'nq-bars'). A missing value is a dash or a plain line.
   3D: the repo's three r160 (../jarvis/three.module.min.js), loaded only when the screen is near, never on LITE / 3D Off (2D canvas instead);
   reduced motion = one still frame. Runs only while on screen and the tab is visible. Hook: window.NQ_CINE = { state(), open(i), close(), zoom(on) }. */
(function () {
  'use strict';
  var box = document.getElementById('cine');
  if (!box || box.__cine) return; box.__cine = 1;
  var SRC = (document.currentScript && document.currentScript.src) || location.href;
  var THREE_URL = new URL('../jarvis/three.module.min.js', SRC).href;
  var q = function (s) { return box.querySelector(s); };
  var still = false; try { still = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* motion ok */ }
  var O = window.OLYMPUS, flat = false, PF = window.OlyPerf;   // OlyPerf (olympus/perf.js): shared loop, DPR cap, tier
  // the frame loop rides OlyPerf's ONE shared loop (no frame while hidden or while the film set is off screen); plain rAF without it
  var RAF = PF && PF.frame ? function (f) { return PF.frame(f, box); } : function (f) { return requestAnimationFrame(f); };
  try { if (O && O.fx && O.fx() === 'off') flat = true; if (O && O.lite && O.lite()) flat = true; } catch (e) { /* kit missing */ }
  try { if (localStorage.getItem('jfx') === 'off') flat = true; } catch (e) { /* private mode */ }
  var QS = ''; try { QS = new URLSearchParams(location.search).get('cine') || ''; } catch (e) { /* old */ }
  if (QS === '2d') flat = true;
  var BOT_ACCT = { lit: 'zlarior', atlas: 'atlas' };
  var S = { M: null, shown: null, sig: '', dsig: '', focus: -1, zoom: false, mode: 'wait', accts: [], trade: null, bars: 0, frames: 0, fps: 0, onScreen: true };

  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function usd(v, sign) {
    var n = num(v); if (n === null) return '-';
    var a = Math.round(Math.abs(n)).toLocaleString('en-US');
    return (n < -0.5 ? '-$' : sign && n > 0.5 ? '+$' : '$') + a;
  }
  function px(v) { var n = num(v); return n === null ? '-' : n.toLocaleString('en-US', { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 }); }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function clear(n) { while (n && n.firstChild) n.removeChild(n.firstChild); }

  // ---------------------------------------------------------------------------------------------------------------- data
  function readBars() {
    var b = null;
    try { var H = window.NQ_HOME; if (H && H.bars && H.bars.length > 3) b = H.bars; } catch (e) { /* none */ }
    if (!b) { try { var m = window.NQCHART.S.model; if (m && m.candles && m.candles.length > 3) b = m.candles.map(function (c) { return [c.time, c.open, c.high, c.low, c.close]; }); } catch (e) { /* no chart */ } }
    if (!b) return null;
    S.lastT = b === (window.NQ_HOME || {}).bars ? num(b[b.length - 1][0]) : null;   // ascend: the last price + its bar time
    var c = b.map(function (x) { return num(x && x[4]); }).filter(function (v) { return v !== null; });
    if (c.length < 4) return null;
    if (c.length > 260) { var g = c.length / 260, out = []; for (var i = 0; i < 260; i++) out.push(c[Math.min(c.length - 1, Math.round(i * g))]); out[259] = c[c.length - 1]; c = out; }
    return c;
  }
  function readTrade(M) {
    var bots = M && Array.isArray(M.bots) ? M.bots : [];
    var accts = M && M.hero && Array.isArray(M.hero.accts) ? M.hero.accts : [];
    for (var i = 0; i < bots.length; i++) {
      var b = bots[i], t = b && b.inTrade; if (!t) continue;
      var a = null; for (var j = 0; j < accts.length; j++) if (accts[j] && accts[j].key === BOT_ACCT[b.id]) a = accts[j];
      if (a && a.nt && a.nt.fresh && a.nt.inTrade === false) continue;          // NinjaTrader (fresh) says flat: no open trade
      var now = a && a.nt && a.nt.fresh && num(a.nt.openUsd) !== null ? a.nt.openUsd : num(t.now);
      var risk = num(t.risk), locked = num(t.locked), tgt = num(t.target_usd);
      return { bot: b.name || String(b.id || '').toUpperCase(), side: String(t.side || '').toUpperCase(), now: now,
        entry: num(t.entry), stop: num(t.stop), target: num(t.target),
        stopUsd: locked !== null && t.stopMoved ? locked : risk !== null ? -Math.abs(risk) : null, tgtUsd: tgt !== null ? Math.abs(tgt) : null, key: a ? a.key : '' };
    }
    return null;
  }
  function accList(M) {
    var H = M && M.hero; return H && Array.isArray(H.accts) ? H.accts.filter(function (a) { return a && a.dot !== 'plan'; }) : [];
  }
  function funded(a) { return a.goalKind === 'payout' || /funded/i.test(String(a.stage || '')); }

  // ---------------------------------------------------------------------------------------------------------------- the HTML on top
  function countTo(node, to, text) {
    var from = S.shown; S.shown = to;
    if (still || to === null || from === to || typeof requestAnimationFrame !== 'function') { node.textContent = text; return; }
    var a = from === null ? 0 : from, t0 = performance.now(), D = from === null ? 1200 : 700;
    (function step(now) {
      var k = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - k, 4);
      node.textContent = k < 1 ? usd(a + (to - a) * e, true) : text;
      if (k < 1 && S.shown === to) requestAnimationFrame(step);
    })(t0);
  }
  function drawTop(H) {
    var p = q('#cinePc'), lv = H.demo ? 'warn' : H.level === 'ok' ? 'ok' : H.level === 'warn' ? 'warn' : 'bad';
    var t = H.demo ? 'DEMO · example numbers' : H.ageS === null || H.ageS === undefined ? 'PC off · no report yet'
      : H.rest && H.rest.pc ? H.rest.pc : lv === 'ok' ? 'PC live · ' + H.ageText : lv === 'warn' ? 'PC slow · ' + H.ageText : 'PC off · ' + H.ageText;
    if (!H.demo && lv === 'bad' && window.NQ_REAL && window.NQ_REAL.on) t = 'PC on · bot stopped';
    p.setAttribute('data-lv', lv); clear(p); p.appendChild(el('i')); p.appendChild(document.createTextNode(t));
    box.setAttribute('data-tone', H.tone || 'none');
    var big = q('#cineBig');
    var real = !H.demo && lv === 'bad' && window.NQ_REAL && window.NQ_REAL.last, off = H.rest && /Bots paused/.test(H.rest.line || '');   // nqreal.js: balances from the last real report carry no day result
    if (real) { S.shown = null; big.className = 'cine-big none'; big.textContent = off ? 'Bots paused' : 'PC off'; }
    else if (H.today === null || H.today === undefined) { S.shown = null; big.className = 'cine-big none'; big.textContent = 'No report yet'; }
    else { big.className = 'cine-big'; countTo(big, H.today, H.todayText); }
    var sub = q('#cineSub'); clear(sub);
    var parts = [];
    if (real) parts.push('Balances from the last report, ' + window.NQ_REAL.date(real));
    else if (H.today !== null && H.today !== undefined) parts.push(lv === 'bad' && !H.demo ? 'closed $ at the last report' + (H.rest && H.rest.ago ? ', ' + H.rest.ago : '') : 'closed today');
    if (H.nAcc && !real) parts.push('across ' + H.nAcc + ' account' + (H.nAcc === 1 ? '' : 's'));
    sub.appendChild(document.createTextNode(parts.join(' ')));
    if (num(H.openUsd) !== null) {
      sub.appendChild(document.createTextNode(parts.length ? ' · ' : ''));
      sub.appendChild(el('b', H.openUsd < -0.5 ? 'neg' : '', usd(H.openUsd, true)));
      sub.appendChild(document.createTextNode(' open now'));
    }
    var nx = (H.phase && H.phase.label ? H.phase.label : '') + (H.nextText ? (H.phase && H.phase.label ? ' · next: ' : 'Next: ') + H.nextText : '');
    if (nx) { sub.appendChild(el('br')); sub.appendChild(document.createTextNode(nx)); }
  }
  function drawTrade(M) {
    var box2 = q('#cineTrade'); clear(box2);
    var T = S.trade;
    if (T) {
      box2.setAttribute('data-mode', 'trade');
      var r1 = el('div', 'cine-tr1'), tn = el('span', 'cine-tn');
      tn.appendChild(el('b', null, T.bot)); tn.appendChild(document.createTextNode(' · '));
      tn.appendChild(el('span', /SHORT|SELL/.test(T.side) ? 'short' : 'long', T.side || 'OPEN')); tn.appendChild(document.createTextNode(' NQ'));
      var past = M.hero && M.hero.rest ? ' at the last report, ' + M.hero.rest.ago : '';   // nqrest.js: an old trade is dated, never shown as running now
      if (past) tn.appendChild(el('span', null, past));
      r1.appendChild(tn); r1.appendChild(el('b', 'cine-tp' + (num(T.now) !== null && T.now < -0.5 ? ' neg' : ''), usd(T.now, true)));
      box2.appendChild(r1);
      var rail = el('div', 'cine-rail'), dot = el('i', num(T.now) !== null && T.now < -0.5 ? 'neg' : '');
      var lo = num(T.stopUsd), hi = num(T.tgtUsd);
      if (lo !== null && hi !== null && hi > lo) {
        var span = hi - lo, ef = Math.max(0.02, Math.min(0.98, (0 - lo) / span)), nf = num(T.now) === null ? ef : Math.max(0.02, Math.min(0.98, (T.now - lo) / span));
        rail.style.setProperty('--e', (ef * 100).toFixed(1) + '%'); dot.style.setProperty('--n', (nf * 100).toFixed(1) + '%');
      }
      rail.appendChild(dot); rail.setAttribute('aria-hidden', 'true'); box2.appendChild(rail);
      var lv = el('div', 'cine-lv');
      var a = el('span', null, 'Stop ' + px(T.stop)); a.appendChild(el('b', 'r', usd(T.stopUsd, true))); lv.appendChild(a);
      var b = el('span', null, 'Entry ' + px(T.entry)); b.appendChild(el('b', null, (past ? 'then ' : 'now ') + usd(T.now, true))); lv.appendChild(b);
      var c = el('span', null, 'Target ' + px(T.target)); c.appendChild(el('b', 'g', usd(T.tgtUsd, true))); lv.appendChild(c);
      box2.appendChild(lv);
      box2.setAttribute('aria-label', T.bot + ' in a ' + (T.side || '') + ' trade' + past + ': ' + usd(T.now, true) + (past ? ' then, ' : ' now, ') + usd(T.stopUsd, true) + ' at the stop, ' + usd(T.tgtUsd, true) + ' at the target');
      return;
    }
    box2.setAttribute('data-mode', 'bots');
    var bots = M && M.hero && Array.isArray(M.hero.bots) ? M.hero.bots : [];
    var w = el('div', 'cine-bots');
    bots.slice(0, 3).forEach(function (bt) {
      var r = el('div', 'cine-bot'), w1 = el('b', null, (bt.name || bt.id || '').toString().toUpperCase() + ' · ' + (bt.word || '-'));
      w1.setAttribute('data-tone', bt.tone || 'off'); r.appendChild(w1); r.appendChild(el('span', null, bt.line || '')); w.appendChild(r);
    });
    if (!bots.length) w.appendChild(el('div', 'cine-bot', "No word from the PC's bots yet."));
    box2.appendChild(w);
    box2.removeAttribute('aria-label');
  }
  function drawAccs() {
    var rail = q('#cineAccs'); clear(rail);
    S.accts.forEach(function (a, i) {
      var c = el('button', 'cine-acc' + (funded(a) ? ' f' : '') + (S.trade && S.trade.key === a.key ? ' in' : '')); c.type = 'button';
      c.appendChild(el('span', 'nm', a.name || 'Account'));
      if (a.has) {
        c.appendChild(el('span', 'bal', (a.old ? '~' : '') + (a.balText || usd(a.balance))));
        var bar = el('span', 'bar'), f = num(a.frac); bar.appendChild(el('i')); bar.firstChild.style.setProperty('--v', (f === null ? 0 : Math.max(3, Math.min(100, f * 100))).toFixed(1) + '%'); c.appendChild(bar);
        var tp = el('span', 'tp'), gt = a.goalText || '', m = /^(\$[\d,]+)\s+(.*)$/.exec(gt);
        if (m) { tp.appendChild(el('b', null, m[1])); tp.appendChild(document.createTextNode(' ' + m[2])); } else tp.textContent = gt || 'no goal in the report';
        c.appendChild(tp);
        var rf = num(a.room) !== null && num(a.mll) ? a.room / a.mll : num(a.roomFrac);
        if (num(a.room) !== null) c.appendChild(el('span', 'room' + (rf !== null && rf < 0.3 ? ' bad' : ''), usd(a.room) + ' room'));
      } else c.appendChild(el('span', 'tp', 'No PC numbers yet'));
      c.setAttribute('aria-label', (a.name || 'Account') + ': ' + (a.has ? (a.old ? 'last known ' : '') + (a.balText || '-') + ', ' + (a.goalText || 'no goal') + (num(a.room) !== null ? ', ' + usd(a.room) + ' room to the floor' : '') : 'no PC numbers yet') + '. Tap to fly to it.');
      c.addEventListener('click', function () { open(i); });
      rail.appendChild(c);
    });
    if (!S.accts.length) rail.appendChild(el('span', 'cine-acc', "The PC report has no account lines yet."));
  }
  function open(i) {
    var a = S.accts[i]; if (!a) return;
    S.focus = i; S.zoom = false; box.classList.remove('fly'); q('#cineFly').setAttribute('aria-pressed', 'false'); q('#cineFly').textContent = 'ZOOM IN';
    q('#cineSn').textContent = a.name || 'Account';
    q('#cineSt').textContent = (funded(a) ? 'Funded' : 'Eval') + (a.stage ? ' · ' + a.stage : '');
    q('#cineSb').textContent = a.has ? (a.balText || usd(a.balance)) : '-';
    var note = a.has ? ((a.old ? 'Last known: the PC has not reported lately. ' : '') + (a.goalHint || '') + (a.srcText ? ' · from ' + a.srcText : '')) : 'No numbers from the PC for this account yet.';
    if (S.trade && S.trade.key === a.key) note = 'In a ' + (S.trade.side || '') + ' trade: ' + usd(S.trade.now, true) + ' now. ' + note;
    q('#cineSnote').textContent = note.trim();
    var f = num(a.frac), mp = q('#cineMp'), mr = q('#cineMr');
    q('#cineMpL').textContent = funded(a) ? 'To payout' : 'To pass'; q('#cineMpR').textContent = a.goalText || '-';
    var rf = num(a.room) !== null && num(a.mll) ? a.room / a.mll : num(a.roomFrac);
    mr.hidden = num(a.room) === null; mr.classList.toggle('bad', rf !== null && rf < 0.3);
    q('#cineMrR').textContent = usd(a.room) + (num(a.mll) ? ' of ' + usd(a.mll) : '');
    var pi = mp.querySelector('i'), ri = mr.querySelector('i'); pi.style.width = '0'; ri.style.width = '0';
    box.classList.add('zoom'); q('#cineSheet').setAttribute('aria-hidden', 'false'); q('#cineSheet').inert = false;
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      pi.style.width = (f === null ? 0 : Math.max(2, Math.min(100, f * 100))) + '%';
      if (rf !== null) ri.style.width = Math.max(0, Math.min(100, rf * 100)) + '%';
    }); });
    if (GL) GL.fly(i); kick();
    setTimeout(function () { try { q('#cineBack').focus({ preventScroll: true }); } catch (e) { /* old */ } }, 50);
  }
  function close() {
    S.focus = -1; box.classList.remove('zoom'); q('#cineSheet').setAttribute('aria-hidden', 'true'); q('#cineSheet').inert = true; q('#cineSheet').style.transform = '';
    if (GL) GL.fly(S.zoom ? -2 : -1); kick();
  }
  function zoom(on) {
    if (S.focus >= 0) close();
    S.zoom = on === undefined ? !S.zoom : !!on;
    var b = q('#cineFly'); b.setAttribute('aria-pressed', String(S.zoom)); box.classList.toggle('fly', S.zoom); b.textContent = S.zoom ? 'ZOOM OUT' : 'ZOOM IN';
    if (GL) GL.fly(S.zoom ? -2 : -1); kick();
  }

  function draw(M) {
    if (!M || !M.hero) return;
    S.M = M; box.setAttribute('data-state', 'ready');
    S.trade = readTrade(M);
    var accs = accList(M);
    drawTop(M.hero);
    var sig = JSON.stringify([accs.map(function (a) { return [a.key, a.has, a.balText, a.goalText, a.frac, a.room, a.mll, a.old]; }), S.trade && [S.trade.key, S.trade.now, S.trade.side]]);
    S.accts = accs;
    drawTrade(M);
    if (sig !== S.sig) { S.sig = sig; drawAccs(); if (S.focus >= S.accts.length) close(); }
    scene();
  }

  // ---------------------------------------------------------------------------------------------------------------- the 3D (or 2D) scene
  var GL = null, FB = null, raf = 0;
  function dataSig(c) { return JSON.stringify([c ? [c.length, c[0], c[c.length - 1]] : 0, S.trade && [S.trade.entry, S.trade.stop, S.trade.target, Math.round(S.trade.now || 0)],
    S.accts.map(function (a) { return [a.key, a.frac, funded(a), a.balText, a.goalText]; })]); }
  function scene() {
    var c = readBars(); S.bars = c ? c.length : 0;
    var H = S.M && S.M.hero || {}, back = H.rest && H.rest.pc, no = [c ? '' : 'prices', H.honest ? 'account numbers' : ''].filter(Boolean).join(' or ');   // one waiting line, not two
    q('#cineMsg').textContent = !no || back ? '' : 'No ' + no + ' from the PC yet.';
    var ds = dataSig(c); if (ds === S.dsig && (GL || FB)) return; S.dsig = ds;
    if (GL) { GL.data(c); kick(); return; }
    if (FB) { FB.data(c); return; }
  }
  function kick() { if (GL && !raf && S.onScreen && !document.hidden) raf = RAF(GL.frame); }

  function start() {
    if (start.done) return; start.done = 1;
    var webgl = false;
    try { var tc = document.createElement('canvas'), tg = tc.getContext('webgl2') || tc.getContext('webgl'); webgl = !!tg; var lx = tg && tg.getExtension('WEBGL_lose_context'); if (lx) lx.loseContext(); } catch (e) { webgl = false; }
    if (flat || !webgl) { fallback(flat ? 'flat' : 'nowebgl'); return; }
    import(THREE_URL).then(function (T) { try { GL = build(T); S.mode = '3d'; GL.data(readBars()); S.dsig = dataSig(readBars()); kick(); } catch (e) { S.err = String(e && e.message); fallback('build'); } },
      function () { fallback('import'); });
  }

  function fallback(why) {
    S.mode = '2d:' + why; q('#cineFly').hidden = true; var cv = q('#cineFb'); cv.hidden = false; q('#cineGl').hidden = true;
    var data = null;
    function paint() {
      var W = cv.clientWidth, H = cv.clientHeight, d = Math.min(window.devicePixelRatio || 1, 2); if (!W || !H) return;
      cv.width = W * d; cv.height = H * d; var x = cv.getContext('2d'); x.setTransform(d, 0, 0, d, 0, 0); x.clearRect(0, 0, W, H);
      var g0 = x.createRadialGradient(W * 0.4, H * 0.55, 0, W * 0.4, H * 0.55, W); g0.addColorStop(0, 'rgba(122, 125, 129, .22)'); g0.addColorStop(1, 'rgba(3, 4, 6, 0)'); x.fillStyle = g0; x.fillRect(0, 0, W, H);
      if (!data) return;
      var T = S.trade, vals = data.slice(); if (T) [T.entry, T.stop, T.target].forEach(function (v) { if (num(v) !== null) vals.push(v); });
      var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals), top = H * 0.3, bot = H * 0.6, L = 16, R = W - 70;
      var yy = function (p) { return bot - (p - lo) / ((hi - lo) || 1) * (bot - top); }, xx = function (i) { return L + i / (data.length - 1) * (R - L); };
      if (T) [[T.target, '#4baff1'], [T.entry, '#7a7d81'], [T.stop, '#ff5d6c']].forEach(function (l) { if (num(l[0]) === null) return; x.strokeStyle = l[1]; x.globalAlpha = 0.7; x.setLineDash([3, 4]); x.beginPath(); x.moveTo(L, yy(l[0])); x.lineTo(W - 16, yy(l[0])); x.stroke(); x.setLineDash([]); x.globalAlpha = 1; });
      var g = x.createLinearGradient(0, top, 0, bot); g.addColorStop(0, 'rgba(122, 125, 129, .45)'); g.addColorStop(1, 'rgba(122, 125, 129, 0)');
      x.beginPath(); x.moveTo(xx(0), bot); data.forEach(function (p, i) { x.lineTo(xx(i), yy(p)); }); x.lineTo(xx(data.length - 1), bot); x.fillStyle = g; x.fill();
      x.beginPath(); data.forEach(function (p, i) { if (i) x.lineTo(xx(i), yy(p)); else x.moveTo(xx(i), yy(p)); });
      x.strokeStyle = '#b4b7bb'; x.lineWidth = 2; x.shadowColor = '#7a7d81'; x.shadowBlur = 14; x.stroke(); x.shadowBlur = 0;
      x.fillStyle = '#77db89'; x.beginPath(); x.arc(xx(data.length - 1), yy(data[data.length - 1]), 5, 0, 7); x.fill();
    }
    FB = { data: function (c) { data = c; paint(); } };
    FB.data(readBars());
    if (window.ResizeObserver) new ResizeObserver(paint).observe(cv);
  }

  function build(T) {
    try { T.ColorManagement.enabled = false; } catch (e) { /* older three */ }
    var cv = q('#cineGl'), W = 1, H = 1, DPR = PF ? PF.dpr() : Math.min(window.devicePixelRatio || 1, 2);
    var r = new T.WebGLRenderer({ canvas: cv, antialias: !PF || PF.tier === 'full', alpha: false, powerPreference: 'high-performance' });
    try { r.outputColorSpace = T.LinearSRGBColorSpace; } catch (e) { /* older three */ }
    r.setClearColor(0x030406);
    var scene3 = new T.Scene(); scene3.fog = new T.FogExp2(0x050608, 0.085);
    var cam = new T.PerspectiveCamera(56, 1, 0.05, 80);
    var ROT = -0.65, LEN = 3.8;
    var spr = (function () { var c = document.createElement('canvas'); c.width = c.height = 128; var x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
      g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.2, 'rgba(255,255,255,.55)'); g.addColorStop(0.5, 'rgba(255,255,255,.12)'); g.addColorStop(1, 'rgba(255,255,255,0)');
      x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new T.CanvasTexture(c); })();
    // the floor grid (never rebuilt)
    var floorM = new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: 0 } },
      vertexShader: 'varying vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',
      fragmentShader: 'varying vec3 w;uniform float t;float g(vec2 p,float s){vec2 q=abs(fract(p/s-.5)-.5)/fwidth(p/s);return 1.-min(min(q.x,q.y),1.);}' +
        'void main(){float d=length(w.xz);float f=exp(-d*.12);float a=g(w.xz,.5)*.45+g(w.xz,2.5)*.5;float glow=exp(-pow(length(w.xz-vec2(-.4,0.)),2.)*.18)*.2;' +
        'vec3 c=mix(vec3(0.29,0.30,0.32),vec3(0.48,0.49,0.51),f);gl_FragColor=vec4(c*(a+glow),(a*.9+glow)*f);}' });
    var floor = new T.Mesh(new T.PlaneGeometry(60, 60), floorM); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.02; scene3.add(floor);
    var dust; (function () { var n = 420, a = new Float32Array(n * 3), s = 3, R = function () { return (s = (s * 16807) % 2147483647) / 2147483647; };
      for (var i = 0; i < n; i++) { a[i * 3] = -7 + R() * 13; a[i * 3 + 1] = R() * 3.5; a[i * 3 + 2] = -5 + R() * 7; }
      var g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(a, 3));
      dust = new T.Points(g, new T.PointsMaterial({ map: spr, size: 0.035, color: 0x9fa2a6, transparent: true, opacity: 0.6, blending: T.AdditiveBlending, depthWrite: false })); scene3.add(dust); })();
    var G = null, towers = [], tags = [], planes = [], curtain = null, ring = null, orb = null, head = new T.Vector3(-0.5, 0.6, 0), t0 = performance.now();
    // camera: home, an account, or the price close-up (-2)
    var home = { pos: new T.Vector3(1.0, 1.25, 3.9), look: new T.Vector3(-1.0, 0.5, -1.2) };
    var camPos = home.pos.clone(), camLook = home.look.clone(), tgtPos = home.pos.clone(), tgtLook = home.look.clone(), yaw = 0, tyaw = 0;
    function aim() {
      var W = box.clientWidth || 390;
      // wide screens: pull back a little so the towers fit beside the ribbon
      var wide = Math.max(0, Math.min(1, (W - 500) / 700));
      home.pos.set(1.0 - wide * 0.2, 1.25 - wide * 0.1, 3.9 - wide * 1.0); home.look.set(-1.0 + wide * 0.6, 0.5 + wide * 0.45, -1.2);
    }
    function fly(i) {
      aim();
      if (i === -2 && G) { var hw = head.clone().applyMatrix4(G.matrixWorld); tgtLook = hw.clone().add(new T.Vector3(-0.25, -0.05, 0)); tgtPos = hw.clone().add(new T.Vector3(0.75, 0.4, 1.9)); }
      else if (i >= 0 && towers[i]) { var t = towers[i]; tgtLook = new T.Vector3(t.x + 0.28, 0.12, t.z); tgtPos = new T.Vector3(t.x + 0.8, 0.95, t.z + 2.75); }
      else { tgtPos = home.pos.clone(); tgtLook = home.look.clone(); }
    }
    var tagBox = q('#cineTags');
    function dispose(o) { o.traverse(function (m) { if (m.geometry) m.geometry.dispose(); if (m.material) { if (m.material.map && m.material.map !== spr) m.material.map.dispose(); m.material.dispose(); } }); }
    function tag(cls, k, txt) { var t = el('div', 'cine-tag ' + cls); if (k) t.appendChild(el('small', null, k)); t.appendChild(document.createTextNode(txt)); tagBox.appendChild(t); return t; }
    function setData(c) {
      if (G) { scene3.remove(G); dispose(G); } towers.forEach(function (tw) { scene3.remove(tw.gr); dispose(tw.gr); });
      towers = []; tags = []; planes = []; curtain = null; ring = null; orb = null; clear(tagBox);
      G = new T.Group(); G.rotation.y = ROT; scene3.add(G); G.updateMatrixWorld();
      var W2 = function (p) { return p.clone().applyMatrix4(G.matrixWorld); };
      var Tr = S.trade;
      if (c && c.length > 3) {
        var vals = c.slice(); if (Tr) [Tr.entry, Tr.stop, Tr.target].forEach(function (v) { if (num(v) !== null) vals.push(v); });
        var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals), rng = (hi - lo) || 1, n = c.length - 1;
        var X = function (i) { return -LEN * (1 - i / n); }, Y = function (p) { return 0.3 + (p - lo) / rng * 1.15; };
        head = new T.Vector3(X(n), Y(c[n]), 0);
        var pts = c.map(function (p, i) { return new T.Vector3(X(i), Y(p), 0); });
        var curve = new T.CatmullRomCurve3(pts), up = c[n] >= c[0];
        var endCol = new T.Color(up ? 0x77db89 : 0xff5d6c);
        var colAt = function (u) { return new T.Color(0x7a7d81).lerp(endCol, Math.max(0, (u - 0.6) / 0.4)); };
        var SEG = Math.min(600, n * 3);
        var tube = function (rad, op, add) {
          var g = new T.TubeGeometry(curve, SEG, rad, 8, false), cols = [], pos = g.attributes.position;
          for (var i = 0; i < pos.count; i++) { var cc = colAt(Math.floor(i / 9) / SEG); cols.push(cc.r, cc.g, cc.b); }
          g.setAttribute('color', new T.Float32BufferAttribute(cols, 3));
          return new T.Mesh(g, new T.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: op, blending: add ? T.AdditiveBlending : T.NormalBlending, depthWrite: false }));
        };
        var core = tube(0.01, 1, false); core.material.color = new T.Color(1.6, 1.6, 1.6); G.add(core); G.add(tube(0.03, 0.28, true)); G.add(tube(0.08, 0.08, true));
        // the curtain under the line
        var pos = [], al = [], uu = [], idx = [];
        for (var m = 0; m <= n; m++) { var x = X(m), y = Y(c[m]); pos.push(x, y, 0, x, 0, 0); al.push(1, 0); uu.push(m / n, m / n); }
        for (m = 0; m < n; m++) { var a2 = m * 2; idx.push(a2, a2 + 1, a2 + 2, a2 + 1, a2 + 3, a2 + 2); }
        var cg = new T.BufferGeometry(); cg.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); cg.setAttribute('al', new T.Float32BufferAttribute(al, 1)); cg.setAttribute('u', new T.Float32BufferAttribute(uu, 1)); cg.setIndex(idx);
        curtain = new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending, uniforms: { t: { value: 0 }, e: { value: endCol } },
          vertexShader: 'attribute float al;attribute float u;varying float a;varying float uv2;varying float yy;void main(){a=al;uv2=u;yy=position.y;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
          fragmentShader: 'varying float a;varying float uv2;varying float yy;uniform float t;uniform vec3 e;void main(){vec3 c=mix(vec3(0.48,0.49,0.51),e,smoothstep(.6,1.,uv2));' +
            'float scan=.5+.5*sin(yy*90.-t*2.);float k=pow(a,2.6)*.32+pow(a,12.)*.5;gl_FragColor=vec4(c*(k*(.82+.18*scan)),1.);}' });
        G.add(new T.Mesh(cg, curtain));
        // the open trade's light planes
        if (Tr && num(Tr.entry) !== null) {
          var x0 = X(Math.round(n * 0.55)), x1 = X(n) + 0.5;
          [[Tr.target, 0x4baff1, 0.32], [Tr.entry, 0x7a7d81, 0.2], [Tr.stop, 0xff5d6c, 0.24]].forEach(function (L) {
            if (num(L[0]) === null) return; var y = Y(L[0]);
            var mat = new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending, uniforms: { c: { value: new T.Color(L[1]) }, o: { value: L[2] }, t: { value: 0 } },
              vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
              fragmentShader: 'varying vec2 v;uniform vec3 c;uniform float o;uniform float t;void main(){float fx=smoothstep(0.,.12,v.x)*smoothstep(1.,.6,v.x);float fz=1.-abs(v.y-.5)*2.;' +
                'float edge=smoothstep(.06,.0,abs(v.y-.5))*1.6;float sw=smoothstep(.04,0.,abs(fract(v.x*.6-t*.08)-.5))*.5;gl_FragColor=vec4(c*(o*fz*(1.+sw)+edge*o*1.4)*fx,1.);}' });
            var pl = new T.Mesh(new T.PlaneGeometry(x1 - x0, 1.6), mat); pl.rotation.x = -Math.PI / 2; pl.position.set((x0 + x1) / 2, y, 0); G.add(pl); planes.push(mat);
            G.add(new T.Line(new T.BufferGeometry().setFromPoints([new T.Vector3(x0, y, 0), new T.Vector3(x1, y, 0)]), new T.LineBasicMaterial({ color: L[1], transparent: true, opacity: 0.85 })));
          });
          var hx = head.x + 0.35;
          if (num(Tr.target) !== null) tags.push({ el: tag('lv t', 'TARGET', px(Tr.target) + ' · ' + usd(Tr.tgtUsd, true)), p: W2(new T.Vector3(hx, Y(Tr.target), 0)), ox: 8, oy: -28 });
          tags.push({ el: tag('lv e', 'ENTRY', px(Tr.entry)), p: W2(new T.Vector3(X(Math.round(n * 0.62)), Y(Tr.entry), 0)), ox: -40, oy: -34 });
          if (num(Tr.stop) !== null) tags.push({ el: tag('lv s', 'STOP', px(Tr.stop) + ' · ' + usd(Tr.stopUsd, true)), p: W2(new T.Vector3(hx, Y(Tr.stop), 0)), ox: 8, oy: 8 });
        }
        // the head: the last price
        orb = new T.Sprite(new T.SpriteMaterial({ map: spr, color: up ? 0x77db89 : 0xff5d6c, blending: T.AdditiveBlending, depthWrite: false, transparent: true })); orb.position.copy(head); orb.scale.setScalar(0.5); G.add(orb);
        var oc = new T.Mesh(new T.SphereGeometry(0.04, 20, 20), new T.MeshBasicMaterial({ color: up ? 0xeafff0 : 0xffe3e6 })); oc.position.copy(head); G.add(oc);
        ring = new T.Mesh(new T.RingGeometry(0.09, 0.1, 64), new T.MeshBasicMaterial({ color: up ? 0x77db89 : 0xff5d6c, transparent: true, side: T.DoubleSide, blending: T.AdditiveBlending })); ring.position.copy(head); G.add(ring);
        var dl = new T.Line(new T.BufferGeometry().setFromPoints([head.clone(), new T.Vector3(head.x, 0, 0)]), new T.LineDashedMaterial({ color: up ? 0x77db89 : 0xff5d6c, dashSize: 0.03, gapSize: 0.03, transparent: true, opacity: 0.5 })); dl.computeLineDistances(); G.add(dl);
        var lhm = ''; try { lhm = S.lastT > 1e9 ? ' · ' + new Date((S.lastT + 300) * 1e3).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }) + ' ET' : ''; } catch (e) { /* none */ }
        var nowTxt = 'NQ ' + px(c[n]) + lhm + (Tr && num(Tr.now) !== null ? ' · ' + usd(Tr.now, true) : '');
        tags.push({ el: tag('lv n' + (Tr && num(Tr.now) !== null && Tr.now < -0.5 ? ' neg' : ''), '', nowTxt), p: W2(head), ox: 14, oy: -34 });
      }
      // the account towers
      aim();
      var cp = home.pos, dh = new T.Vector3(home.look.x - cp.x, 0, home.look.z - cp.z).normalize(), rh = new T.Vector3(-dh.z, 0, dh.x);
      var NA = Math.min(6, S.accts.length), half = Math.tan(28 * Math.PI / 180) * Math.max(0.45, Math.min(1.6, (W || 390) / (H || 780)));
      S.accts.slice(0, 6).forEach(function (a, i) {
        var f0 = 5.0 + (i % 2) * 0.8, fr = NA < 2 ? 0.5 : i / (NA - 1), rr = f0 * half * (0.08 + fr * 0.8);
        var xz = [cp.x + dh.x * f0 + rh.x * rr, cp.z + dh.z * f0 + rh.z * rr], full = 1.1, f = num(a.frac), h = 0.06 + (full - 0.06) * Math.max(0.02, Math.min(1, f === null ? 0.02 : f));
        var col = funded(a) ? 0x77db89 : i === 0 ? 0x4baff1 : 0x7a7d81;
        var gr = new T.Group(); gr.position.set(xz[0], 0, xz[1]);
        var glass = new T.Mesh(new T.CylinderGeometry(0.075, 0.075, full, 40, 1, true), new T.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.04, side: T.DoubleSide, depthWrite: false })); glass.position.y = full / 2; gr.add(glass);
        var fm = new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { c: { value: new T.Color(col) }, t: { value: 0 } },
          vertexShader: 'varying vec2 v;varying vec3 nn;void main(){v=uv;nn=normalMatrix*normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
          fragmentShader: 'varying vec2 v;varying vec3 nn;uniform vec3 c;uniform float t;void main(){float rim=pow(1.-abs(normalize(nn).z),2.);float s=.6+.4*sin(v.y*40.-t*3.);gl_FragColor=vec4(c*(.18+rim*.9)*(.75+.25*s)*(.35+.65*v.y),1.);}' });
        var fill = new T.Mesh(new T.CylinderGeometry(0.06, 0.06, 1, 40, 1, false), fm); fill.scale.y = 0.001; gr.add(fill);
        var cap = new T.Mesh(new T.RingGeometry(0.08, 0.1, 48), new T.MeshBasicMaterial({ color: 0x4baff1, transparent: true, opacity: 0.9, side: T.DoubleSide, blending: T.AdditiveBlending })); cap.rotation.x = -Math.PI / 2; cap.position.y = full; gr.add(cap);
        var base = new T.Mesh(new T.RingGeometry(0.1, 0.24, 48), new T.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.18, side: T.DoubleSide, blending: T.AdditiveBlending, depthWrite: false })); base.rotation.x = -Math.PI / 2; base.position.y = 0.005; gr.add(base);
        var top = new T.Sprite(new T.SpriteMaterial({ map: spr, color: col, blending: T.AdditiveBlending, transparent: true, depthWrite: false })); top.scale.setScalar(0.28); gr.add(top);
        var hit = new T.Mesh(new T.CylinderGeometry(0.3, 0.3, full + 0.3, 8), new T.MeshBasicMaterial({ visible: false })); hit.position.y = full / 2; hit.userData.i = i; gr.add(hit);
        scene3.add(gr);
        var tw = { gr: gr, fill: fill, fm: fm, top: top, h: h, full: full, x: xz[0], z: xz[1], hit: hit };
        tw.name = tag('a', '', a.name || 'Account'); tw.bal = tag('n', '', a.has ? (a.balText || usd(a.balance)) : '-');
        tw.goal = tag('a p', funded(a) ? 'PAYOUT' : 'PASS', a.goalText || '-');
        towers.push(tw);
      });
    }
    aim(); camPos.copy(home.pos); camLook.copy(home.look);
    function size() {
      W = box.clientWidth; H = box.clientHeight; if (!W || !H) return;
      r.setPixelRatio(DPR); r.setSize(W, H, false); cam.aspect = W / H; cam.fov = W / H > 1.2 ? 46 : 56; cam.updateProjectionMatrix(); aim(); if (S.focus < 0 && !S.zoom) fly(-1);
      tags.forEach(function (o) { o.el._w = o.el._h = 0; }); tBox = null; fBox = null; towers.forEach(function (o) { o.name._w = o.bal._w = o.goal._w = 0; });
      kick();
    }
    size(); if (window.ResizeObserver) new ResizeObserver(size).observe(box); else addEventListener('resize', size);
    // touch: sideways drag turns the set; a tap on a tower flies to it
    var ray = new T.Raycaster(), pv = new T.Vector2(), dn = null;
    cv.addEventListener('pointerdown', function (e) { dn = { x: e.clientX, y: e.clientY, yaw: tyaw, moved: false }; });
    addEventListener('pointermove', function (e) {
      if (!dn) return; var dx = e.clientX - dn.x; if (Math.abs(dx) > 6) dn.moved = true;
      tyaw = Math.max(-0.7, Math.min(0.7, dn.yaw + dx / (W || 390) * 1.6)); kick();
    });
    addEventListener('pointerup', function (e) {
      if (!dn) return; var d = dn; dn = null; if (d.moved) return;
      var rc = cv.getBoundingClientRect(); pv.set((e.clientX - rc.left) / rc.width * 2 - 1, -((e.clientY - rc.top) / rc.height) * 2 + 1);
      ray.setFromCamera(pv, cam); var hits = ray.intersectObjects(towers.map(function (t) { return t.hit; }));
      if (hits.length) open(hits[0].object.userData.i); else if (S.focus >= 0) close();
    });
    addEventListener('pointercancel', function () { dn = null; });
    var v = new T.Vector3();
    // olyfx 2026-12-07 (owner-visible bug): a price chip (TARGET / ENTRY / STOP / NQ now) never sits on the trade card's numbers: where it
    // would, it flips up above the card's top edge. The card's box is read once per size / card change (no layout read per frame).
    var tCard = q('#cineTrade'), tBox = null;
    if (tCard && window.ResizeObserver) new ResizeObserver(function () { tBox = null; kick(); }).observe(tCard);
    function cardBox() {
      if (tBox === null) tBox = tCard && tCard.offsetHeight && tCard.offsetParent ? { l: tCard.offsetLeft, r: tCard.offsetLeft + tCard.offsetWidth, t: tCard.offsetTop - 6 } : false;
      return S.zoom ? false : tBox;
    }
    // f-qa 12-22 (iPhone 390 px): the ENTRY chip sat on the ZOOM IN button. The button's box (in the tag layer's frame) is read once per
    // size; a chip that would cover it moves right of it, or below it when there is no room on the right.
    var flyBtn = q('#cineFly'), fBox = null;
    function flyBox() {
      if (fBox === null) {
        var r = flyBtn && flyBtn.getBoundingClientRect(), o = tagBox && tagBox.getBoundingClientRect();
        fBox = r && o && r.width ? { l: r.left - o.left, r: r.right - o.left, t: r.top - o.top, b: r.bottom - o.top } : false;
      }
      return S.zoom ? false : fBox;
    }
    function place(e, p, ox, oy, chip) {
      v.copy(p).project(cam);
      if (v.z > 1 || v.x < -1.3 || v.x > 1.3) { e.style.transform = 'translate(-9999px,0)'; return; }
      var x = (v.x * 0.5 + 0.5) * W + ox, y = (-v.y * 0.5 + 0.5) * H + oy, w = e._w || (e._w = e.offsetWidth);
      x = Math.max(10, Math.min(W - 10 - w, x));
      if (chip) { var cb = cardBox(), h = e._h || (e._h = e.offsetHeight); if (cb && x < cb.r && x + w > cb.l && y + h > cb.t) y = cb.t - h; return { e: e, x: x, y: y, w: w, h: h }; }
      e.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
    }
    function chips() {   // olyfx: the price chips never cover each other either: bottom one first, a chip that would overlap the one below steps up
      var cs = [];
      tags.forEach(function (o) { var c = place(o.el, o.p, o.ox, o.oy, 1); if (c) cs.push(c); });
      cs.sort(function (a, b) { return b.y - a.y; });
      for (var n = 0; n < 2; n++) for (var i = 1; i < cs.length; i++) for (var j = 0; j < i; j++) {
        var a = cs[i], b = cs[j]; if (a.x < b.x + b.w && a.x + a.w > b.x && a.y + a.h > b.y - 3 && a.y < b.y + b.h) a.y = b.y - 3 - a.h;
      }
      var fb = flyBox();
      if (fb) cs.forEach(function (c) {
        if (c.x < fb.r + 4 && c.x + c.w > fb.l - 4 && c.y < fb.b + 4 && c.y + c.h > fb.t - 4) {
          if (fb.r + 6 + c.w <= W - 10) c.x = fb.r + 6; else c.y = fb.b + 6;
        }
      });
      cs.forEach(function (c) { c.e.style.transform = 'translate(' + c.x.toFixed(1) + 'px,' + c.y.toFixed(1) + 'px)'; });
    }
    var last = performance.now(), fpsN = 0, fpsT = last, settle = 0, orbit = new T.Vector3(), lastDraw = 0, calm = false;
    // day-olyperf: once the intro is over and nothing flies, the ambient drift draws at 30 fps (same look, half the GPU work)
    if (PF) PF.on(function () { var d = PF.dpr(); if (d !== DPR) { DPR = d; size(); } else kick(); });
    function frame(now) {
      raf = 0;
      if (calm && now - lastDraw < 32 && S.onScreen && !document.hidden) { raf = RAF(frame); return; }
      lastDraw = now;
      var t = (now - t0) / 1000, dt = Math.min(0.05, (now - last) / 1000); last = now;
      fpsN++; if (now - fpsT > 1000) { S.fps = Math.round(fpsN * 1000 / (now - fpsT)); fpsN = 0; fpsT = now; if (S.fps < (calm ? 18 : 28) && DPR > 1) { DPR = 1; size(); } }
      var k = still ? 1 : 1 - Math.pow(0.0009, dt);
      camPos.lerp(tgtPos, k * 0.9); camLook.lerp(tgtLook, k * 0.9); yaw += (tyaw - yaw) * (still ? 1 : 0.08);
      var intro = still ? 0 : Math.max(0, 1 - t / 2.4), ie = intro * intro * (3 - 2 * intro);
      var drift = still ? new T.Vector3() : new T.Vector3(Math.sin(t * 0.13) * 0.16, Math.sin(t * 0.17) * 0.05, Math.cos(t * 0.11) * 0.1);
      orbit.copy(camPos).sub(camLook).applyAxisAngle(new T.Vector3(0, 1, 0), yaw);
      cam.position.copy(camLook).add(orbit).add(drift).add(new T.Vector3(-ie * 1.6, ie * 0.7, ie * 2.2));
      cam.lookAt(camLook.clone().add(new T.Vector3(-ie * 0.8, 0, 0)));
      floorM.uniforms.t.value = t; if (curtain) curtain.uniforms.t.value = t; planes.forEach(function (m) { m.uniforms.t.value = t; });
      if (ring) { var pul = (t * 0.8) % 1; ring.scale.setScalar(1 + pul * 2.6); ring.material.opacity = (1 - pul) * 0.8; ring.lookAt(cam.position); }
      if (orb) orb.scale.setScalar(0.42 + Math.sin(t * 3) * 0.04);
      dust.rotation.y = t * 0.01;
      towers.forEach(function (tw, i) {
        var g = still ? 1 : Math.min(1, Math.max(0, (t - 0.5 - i * 0.12) / 1.4)), e = 1 - Math.pow(1 - g, 3), hh = tw.h * e;
        tw.fill.scale.y = Math.max(0.001, hh); tw.fill.position.y = hh / 2; tw.top.position.y = hh; tw.fm.uniforms.t.value = t;
        tw.top.material.opacity = S.focus === i ? 1 : S.focus < 0 ? 0.85 : 0.3;
      });
      r.render(scene3, cam);
      chips();
      var hv = new T.Vector3();
      towers.forEach(function (tw, i) {
        var on = S.focus === i;
        place(tw.name, hv.set(tw.x, 0, tw.z), -20, 10); tw.name.style.opacity = S.focus < 0 && !S.zoom && W >= 700 ? '0.85' : '0';
        place(tw.bal, hv.set(tw.x, tw.fill.scale.y, tw.z), 22, -13); tw.bal.style.opacity = on ? '1' : '0';
        place(tw.goal, hv.set(tw.x, tw.full, tw.z), 22, -12); tw.goal.style.opacity = on ? '1' : '0';
      });
      S.frames++;
      // keep running while anything moves; a still scene stops after it settles (reduced motion: a few frames only)
      var moving = camPos.distanceTo(tgtPos) > 0.002 || Math.abs(tyaw - yaw) > 0.001 || (!still && t < 3);
      settle = moving ? 0 : settle + 1; calm = !moving && S.focus < 0;
      // lite (this phone could not hold 45 fps): once the camera rests the film set holds still (a tap, a zoom or new data wakes it)
      var rest = still || (PF && PF.tier !== 'full' && calm && t > 3);
      if (S.onScreen && !document.hidden && (!rest || settle < 3)) raf = RAF(frame);
    }
    return { frame: frame, fly: fly, data: function (c) { setData(c); if (S.focus >= 0) fly(S.focus); else fly(S.zoom ? -2 : -1); }, renderer: r };
  }

  // ---------------------------------------------------------------------------------------------------------------- wiring
  q('#cineBack').addEventListener('click', close);
  q('#cineFly').addEventListener('click', function () { zoom(); });
  addEventListener('keydown', function (e) { if (e.key === 'Escape' && S.focus >= 0) close(); });
  (function () {   // pull the sheet down to zoom out
    var sh = q('#cineSheet'), y0 = null, dy = 0;
    sh.addEventListener('pointerdown', function (e) { if (e.target.closest('button')) return; y0 = e.clientY; sh.style.transition = 'none'; });
    addEventListener('pointermove', function (e) { if (y0 === null) return; dy = Math.max(0, e.clientY - y0); sh.style.transform = 'translateY(' + dy + 'px)'; });
    addEventListener('pointerup', function () { if (y0 === null) return; sh.style.transition = ''; y0 = null; if (dy > 70) close(); else sh.style.transform = ''; dy = 0; });
  })();
  if (window.IntersectionObserver) {
    new IntersectionObserver(function (es) { S.onScreen = es[0].isIntersecting; if (S.onScreen) { start(); kick(); } }, { rootMargin: '200px' }).observe(box);
  } else start();
  document.addEventListener('visibilitychange', function () { if (!document.hidden) kick(); });
  addEventListener('nq:deck', function () { draw(window.NQ_DECK); });
  addEventListener('nq-home', function () { if (S.M) scene(); });
  addEventListener('nq-bars', function () { if (S.M) scene(); });
  if (window.NQ_DECK) draw(window.NQ_DECK);
  window.NQ_CINE = { open: open, close: close, zoom: zoom,
    state: function () { return { mode: S.mode, frames: S.frames, fps: S.fps, bars: S.bars, accts: S.accts.length, trade: !!S.trade, focus: S.focus, zoom: S.zoom, err: S.err || null }; } };
})();
