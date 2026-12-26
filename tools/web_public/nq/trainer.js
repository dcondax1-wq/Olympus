// REPLAY TRAINER page (night-1221-replay). Reads nq/trainer/index.json + nq/trainer/<month>.json (tools/replay_build.py), plays a past
// session bar by bar, takes Long / Short / Skip calls with a dragged stop + target, grades them (trainercore.js) and keeps the scorecard
// in localStorage (try/catch: the page works without it). Text set with textContent only; the chart is one canvas.
(function () {
  'use strict';
  var RT = window.RT, $ = function (id) { return document.getElementById(id); };
  var KEY = 'rt.calls.v1', PREF = 'rt.pref.v1', BASE_MS = 800;
  var app = $('app'), cv = $('cv'), ctx = cv.getContext('2d');
  var index = [], months = {}, S = null, day = '', k = 0, speed = 1, timer = null, playing = false;
  var quiz = false, asked = {}, plan = null, live = null, litShown = null, drag = null, rr = 2, view = { lo: 0, hi: 1, x0: 0, bw: 8, top: 0, bot: 0, w: 0 };
  var calls = load(KEY, []), pref = load(PREF, {}), cross = null, NY = 114;
  var V = window.RCHART.view(46, function () { return S ? S.bars.length : 0; }, 6);     // the bars on screen: follows the newest bar until a finger moves the chart

  function load(key, dflt) { try { var v = JSON.parse(localStorage.getItem(key)); return v == null ? dflt : v; } catch (e) { return dflt; } }
  function save(key, v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) { /* private mode: keep it in memory */ } }
  function fmt(p) { if (p == null || !isFinite(p)) return '–'; var s = (+p).toFixed(2), i = s.indexOf('.'); return s.slice(0, i).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + s.slice(i); }
  function usd(v) { if (v == null || !isFinite(v)) return '–'; var a = Math.abs(v); return (v < 0 ? '−$' : '$') + (a >= 1000 ? Math.round(a).toLocaleString('en-US') : a.toFixed(2)); }
  function rs(v) { return v == null ? '–' : (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(2) + 'R'; }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function kv(box, rows) {
    box.replaceChildren();
    rows.forEach(function (r) { box.appendChild(el('dt', null, r[0])); box.appendChild(el('dd', r[2] || null, r[1])); });
  }
  function pal() {
    var cs = getComputedStyle(document.documentElement), g = function (n) { return cs.getPropertyValue(n).trim(); };
    return { bg: g('--bg'), grid: g('--grid'), line: g('--line2'), text: g('--text'), dim: g('--dim'), ice: g('--ice'), up: g('--up'), down: g('--down'),
      upbg: g('--upbg'), downbg: g('--downbg'), lvl: g('--lvl'), vwap: g('--vwap'), panel: g('--panel'), font: g('--sans') || 'sans-serif' };
  }
  function setState(s) { app.setAttribute('data-state', s); window.__rt.state = s; requestAnimationFrame(draw); }     // the chart gives room to the plan: draw it at its new size

  // ------------------------------------------------------------------ data
  function fetchJson(url) { return fetch(url, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  function fillDays() {
    var sel = $('day'), keep = day;
    sel.replaceChildren();
    var known = index.reduce(function (m, x) { return x.lit > 0 && x.d > m ? x.d : m; }, '');      // newer days: prices are on file, LIT's trades are not yet
    index.filter(function (x) { return !quiz || x.lit > 0; }).slice().reverse().forEach(function (x) {
      var o = el('option', null, dayWords(x.d) + (x.d > known ? '\u2003\u2003· prices only' : x.lit ? '\u2003\u2003· LIT traded' + (x.lit > 1 ? ' ×' + x.lit : '') : ''));
      o.value = x.d; sel.appendChild(o);
    });
    if (keep) sel.value = keep;
    ends();
  }
  /** the first and the newest session: the arrow that leads nowhere is off */
  function ends() { var ds = days(), i = ds.indexOf(day); if (i < 0) i = ds.length - 1; $('prevDay').disabled = i <= 0; $('nextDay').disabled = i >= ds.length - 1; }
  var DAY_FMT = null;   // 256 days in the list: one formatter for all
  function dayWords(x) { return (DAY_FMT = DAY_FMT || new Intl.DateTimeFormat('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' })).format(new Date(x + 'T12:00:00Z')); }
  function days() { return index.filter(function (x) { return !quiz || x.lit > 0; }).map(function (x) { return x.d; }); }
  function open(d) {
    var m = d.slice(0, 7);
    stop(); plan = null; live = null; litShown = null; asked = {};
    note('Loading ' + d + '…');
    var p = months[m] ? Promise.resolve(months[m]) : fetchJson('trainer/' + m + '.json').then(function (j) { months[m] = j; return j; });
    return p.then(function (j) {
      var s = RT.decode(j.sessions && j.sessions[d], d);
      if (!s || !s.bars.length) throw new Error('empty');
      S = s; day = d; $('day').value = d; ends();
      pref.day = d; save(PREF, pref);
      var first = S.lit[0];
      k = quiz && first ? Math.max(Math.min(12, first.k - 1), first.k - 30) : openBar();
      V.fit(); cross = null;
      note(null); idle(); draw();
    }).catch(function () { note('This session could not load. Pick another day.'); });
  }
  /** 09:25 ET: the overnight is on the chart, the NY open is next (the button next to the speeds goes back to the night) */
  function openBar() { var j = S.bars.findIndex(function (b) { return b.s >= NY; }); return j > 0 ? j : Math.min(24, S.bars.length); }
  function note(t) { var n = $('note'); n.hidden = !t; n.textContent = t || ''; }

  // ------------------------------------------------------------------ playback
  function stop() { playing = false; clearTimeout(timer); $('pp').classList.remove('on'); $('pp').setAttribute('aria-label', 'Play'); }
  function play() {
    if (!S || plan || (app.getAttribute('data-state') === 'quiz') || app.getAttribute('data-state') === 'result') return;
    if (k >= S.bars.length) return;
    playing = true; $('pp').classList.add('on'); $('pp').setAttribute('aria-label', 'Pause');
    tick();
  }
  function tick() { clearTimeout(timer); if (!playing) return; timer = setTimeout(function () { step(); if (playing) tick(); }, BASE_MS / speed); }
  function step() {
    if (!S || plan) return;
    var st = app.getAttribute('data-state');
    if (st === 'quiz' || st === 'result') return;
    if (quiz && !live) {
      var q = S.lit.filter(function (x) { return x.k === k && !asked[x.k]; })[0];
      if (q) { asked[q.k] = true; stop(); askQuiz(q); draw(); return; }
    }
    if (k >= S.bars.length) { stop(); endOfDay(); return; }
    k++;
    if (live && k > live.g.j) { stop(); showResult(); }
    draw();
  }
  function endOfDay() {
    if (live) return;
    $('ask').textContent = 'Session over (16:00 ET). Pick the next day or a random one.';
  }
  function idle() {
    setState(live ? 'live' : 'play');
    $('btns').hidden = !!live; $('plan').hidden = true; $('result').hidden = true;
    $('ask').textContent = live ? 'Call placed. Let it play: it is graded at the stop, the target or 15:55 ET.'
      : quiz ? 'Quiz: it pauses where LIT took a real trade. Press play.' : 'Watch it play. Call it whenever you see a setup.';
  }

  // ------------------------------------------------------------------ calls
  function askQuiz(q) {
    setState('quiz');
    $('ask').textContent = 'What would you do? (' + RT.hm(q.s) + ' ET)';
    $('btns').hidden = false; $('plan').hidden = true; $('result').hidden = true;
    window.__rt.quizAt = q.k;
  }
  function currentQuiz() { return S && S.lit.filter(function (x) { return x.k === k && asked[x.k]; })[0] || null; }
  function call(side) {
    var st0 = app.getAttribute('data-state');
    if (!S || live || plan || st0 === 'result' || k < 2 || k >= S.bars.length) return;
    var q = app.getAttribute('data-state') === 'quiz' ? currentQuiz() : null;
    stop();
    if (side === 'X') {
      record({ side: 'X', q: q });
      if (q) { revealLit(q, null); } else { $('ask').textContent = 'Skipped. Keep watching.'; }
      return;
    }
    var est = S.bars[k - 1].c + (side === 'L' ? RT.TICK : -RT.TICK), ds = RT.defaultStop(S.bars, k, side);
    plan = { side: side, est: est, stop: ds.px, why: ds.why, target: RT.targetFor(est, ds.px, rr), q: q };
    setState('plan'); V.fit(); cross = null;
    $('btns').hidden = true; $('plan').hidden = false; $('result').hidden = true;
    $('ask').textContent = (side === 'L' ? 'Long' : 'Short') + ': set your stop and target.';
    planText(); draw();
  }
  function planText() {
    var risk = Math.abs(plan.est - plan.stop), rew = Math.abs(plan.target - plan.est);
    kv($('planKv'), [['Entry ≈', fmt(plan.est) + ' (next open +1 tick)'], ['Stop', fmt(plan.stop) + '  ' + risk.toFixed(2) + ' pts', 'd'],
      ['Target', fmt(plan.target) + '  ' + (rew / risk).toFixed(1) + 'R', 'u'],
      ['Risk 1 MNQ / 1 NQ', usd(risk * 2 + 1.9) + ' / ' + usd(risk * 20 + 4.5)], ['Stop from', plan.why]]);
  }
  function setRR(x) {
    rr = x;
    [].forEach.call(document.querySelectorAll('[data-rr]'), function (b) { b.setAttribute('aria-pressed', String(+b.getAttribute('data-rr') === x)); });
    if (plan) { plan.target = RT.targetFor(plan.est, plan.stop, x); planText(); draw(); }
  }
  function place() {
    if (!plan) return;
    var g = RT.grade(S.bars, k, { side: plan.side, stop: plan.stop, target: plan.target });
    var p = plan; plan = null;
    if (!g) { idle(); $('ask').textContent = 'The next bar opened past your stop: no fill. Call again.'; draw(); return; }
    live = { g: g, q: p.q, vw: S.bars[k - 1].w == null ? 0 : (S.bars[k - 1].c > S.bars[k - 1].w ? 1 : -1) };
    idle(); draw(); play();
  }
  function cancel() { plan = null; idle(); if (app.getAttribute('data-state') !== 'quiz' && currentQuiz()) askQuiz(currentQuiz()); draw(); }

  function showResult() {
    var g = live.g, q = live.q;
    record({ side: g.side, g: g, q: q, vw: live.vw });
    setState('result');
    $('btns').hidden = true; $('plan').hidden = true; $('result').hidden = false;
    var v = $('verdict');
    v.textContent = (g.how === 'target' ? 'Target hit' : g.how === 'stop' ? 'Stopped out' : 'Time out (15:55 ET)') + ' · ' + rs(g.r);
    v.setAttribute('data-tone', g.r > 0 ? 'up' : g.r < 0 ? 'down' : 'ice');
    kv($('resKv'), [['Side', g.side === 'L' ? 'Long' : 'Short', g.side === 'L' ? 'u' : 'd'], ['Fill', fmt(g.entry) + ' at ' + S.bars[g.k].hm],
      ['Exit', fmt(g.exit) + ' at ' + g.hm + ' (' + g.bars + (g.bars === 1 ? ' bar)' : ' bars)')], ['Points', (g.pts >= 0 ? '+' : '') + g.pts.toFixed(2)],
      ['1 MNQ (net)', usd(g.mnq), g.mnq >= 0 ? 'u' : 'd'], ['1 NQ (net)', usd(g.nq), g.nq >= 0 ? 'u' : 'd'],
      ['Best / worst', '+' + g.mfeR.toFixed(2) + 'R / −' + g.maeR.toFixed(2) + 'R']]);
    if (q) revealLit(q, g); else $('litBox').hidden = true;
    $('ask').textContent = 'Graded.';
    renderScore();
  }
  function revealLit(q, g) {
    litShown = q; live = live && g ? live : null;
    setState('result');
    $('btns').hidden = true; $('plan').hidden = true; $('result').hidden = false;
    if (!g) {
      var v = $('verdict');
      v.textContent = 'Skipped' + (q.r > 0.5 ? ' · LIT won this one' : q.r < -0.5 ? ' · good skip, LIT lost' : '');
      v.setAttribute('data-tone', q.r > 0.5 ? 'down' : q.r < -0.5 ? 'up' : 'ice');
      kv($('resKv'), []);
    }
    if (!g) $('ask').textContent = 'Here is what LIT did.';
    var box = $('litBox'); box.hidden = false;
    $('litHead').textContent = (q.side === 'L' ? 'LONG' : 'SHORT') + ' at ' + q.hm + ' ET · entry ' + fmt(q.entry) + ', stop ' + fmt(q.stop) + ', target ' + fmt(q.target) + ' (' + (q.rr || '–') + 'R plan)';
    var ul = $('litWhy'); ul.replaceChildren();
    (q.why || []).forEach(function (w) { ul.appendChild(el('li', null, w)); });
    $('litEnd').textContent = 'Ended: ' + (q.result || q.exit) + (q.best ? ' · best point ' + q.best : '') + '. LIT enters on the 1-minute chart, so its fill can differ from this 5-minute replay.';
    draw();
  }
  function next() {
    live = null; litShown = null; idle(); draw();
    if (k < S.bars.length) play();
  }
  function record(x) {
    var b = S.bars[k - 1] || S.bars[0];
    var c = { day: day, side: x.side, slot: b.s, ts: Date.now(), quiz: !!x.q, litSide: x.q ? x.q.side : null, litR: x.q ? x.q.r : null };
    if (x.g) { c.r = x.g.r; c.mnq = x.g.mnq; c.nq = x.g.nq; c.how = x.g.how; c.vwapSide = x.vw; }
    calls.push(c); if (calls.length > 600) calls = calls.slice(-600);
    save(KEY, calls); renderScore();
  }

  // ------------------------------------------------------------------ scorecard
  function renderScore() {
    var sc = RT.score(calls), box = $('stats');
    box.replaceChildren();
    [['Calls', String(sc.calls) + (sc.skips ? ' +' + sc.skips + ' skip' : '')], ['Win rate', sc.winRate == null ? '–' : sc.winRate + '%'],
      ['Avg R', rs(sc.avgR), sc.avgR > 0 ? 'up' : sc.avgR < 0 ? 'down' : ''], ['$ / call', usd(sc.perCall), sc.perCall > 0 ? 'up' : sc.perCall < 0 ? 'down' : ''],
      ['Total 1 MNQ', usd(sc.calls ? sc.totalMnq : null), sc.totalMnq > 0 ? 'up' : sc.totalMnq < 0 ? 'down' : ''],
      ['Streak', sc.streak.n ? sc.streak.n + ' ' + sc.streak.kind + (sc.streak.n > 1 ? (sc.streak.kind === 'loss' ? 'es' : 's') : '') : '–', sc.streak.kind === 'win' ? 'up' : sc.streak.kind === 'loss' ? 'down' : '']
    ].forEach(function (r) {
      var d = el('div', 'rt-stat'); d.appendChild(el('small', null, r[0]));
      var b = el('b', null, r[1]); if (r[2]) b.setAttribute('data-tone', r[2]); d.appendChild(b); box.appendChild(d);
    });
    $('habit').textContent = sc.habit ? 'Weakest habit: ' + sc.habit.text : sc.calls >= 3 ? 'No bad habit stands out yet. Keep the sample growing.' : sc.calls ? '' : 'Make a few calls: your scorecard builds here.';
    var ul = $('setups'); ul.replaceChildren();
    sc.setups.forEach(function (s) { var li = el('li'); li.appendChild(el('span', null, 'Best: ' + s.k)); li.appendChild(el('span', null, rs(s.avg) + ' · ' + s.wr + '% · ' + s.n)); ul.appendChild(li); });
    if (sc.worst && sc.worst.avg < 0) { var li = el('li'); li.appendChild(el('span', null, 'Weakest: ' + sc.worst.k)); li.appendChild(el('span', null, rs(sc.worst.avg) + ' · ' + sc.worst.n)); ul.appendChild(li); }
    if (sc.quiz) { var lq = el('li'); lq.appendChild(el('span', null, 'Quiz: same call as LIT')); lq.appendChild(el('span', null, sc.quiz.agree + '% of ' + sc.quiz.n)); ul.appendChild(lq); }
    drawCurve(sc.curve);
    window.__rt.score = sc;
  }
  function sizeCanvas(c) {
    var r = c.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 3);
    var w = Math.max(1, Math.round(r.width * dpr)), h = Math.max(1, Math.round(r.height * dpr));
    if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    return { w: r.width, h: r.height, dpr: dpr };
  }
  function drawCurve(curve) {
    var c = $('curve'), z = sizeCanvas(c), g = c.getContext('2d'), P = pal();
    g.setTransform(z.dpr, 0, 0, z.dpr, 0, 0); g.clearRect(0, 0, z.w, z.h);
    if (curve.length < 2) { g.fillStyle = P.dim; g.font = '13px ' + P.font; g.fillText('R curve: your calls, oldest to newest', 4, z.h / 2 + 4); return; }
    var lo = Math.min.apply(null, curve.concat([0])), hi = Math.max.apply(null, curve.concat([0])), pad = 6;
    if (hi - lo < 1) { hi += .5; lo -= .5; }
    var X = function (i) { return pad + i / (curve.length - 1) * (z.w - pad * 2); }, Y = function (v) { return pad + (hi - v) / (hi - lo) * (z.h - pad * 2); };
    g.strokeStyle = P.line; g.setLineDash([3, 3]); g.beginPath(); g.moveTo(pad, Y(0)); g.lineTo(z.w - pad, Y(0)); g.stroke(); g.setLineDash([]);
    g.strokeStyle = curve[curve.length - 1] >= 0 ? P.up : P.down; g.lineWidth = 1.8; g.beginPath();
    curve.forEach(function (v, i) { if (i) g.lineTo(X(i), Y(v)); else g.moveTo(X(i), Y(v)); }); g.stroke();
    g.fillStyle = P.dim; g.font = '600 13px ' + P.font; g.fillText(rs(curve[curve.length - 1]), z.w - 60, 12);
  }

  // ------------------------------------------------------------------ chart
  function draw() {
    if (!S) return;
    var z = sizeCanvas(cv), P = pal(), W = z.w, H = z.h;
    ctx.setTransform(z.dpr, 0, 0, z.dpr, 0, 0);
    ctx.fillStyle = P.bg; ctx.fillRect(0, 0, W, H);
    var axis = 72, bot = 24, volH = Math.min(46, H * .12), plotW = W - axis, plotH = H - bot;
    if (!V.sized) { V.sized = true; V.n = V.base = W < 600 ? 46 : Math.round(Math.max(60, Math.min(120, plotW / 11))); }
    var slots = V.n, bw = plotW / slots, right = 6, start = V.at(k - 1), first = Math.max(0, Math.floor(start)), end = Math.min(k, Math.ceil(start + slots) + 1);
    var shown = S.bars.slice(0, k), vis = shown.slice(first, end);
    var lo = Infinity, hi = -Infinity;
    vis.forEach(function (b) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); if (b.w != null) { lo = Math.min(lo, b.w); hi = Math.max(hi, b.w); } });
    var extra = [];
    if (plan) extra.push(plan.stop, plan.target, plan.est);
    if (live) extra.push(live.g.stop, live.g.target);
    if (litShown) extra.push(litShown.stop, litShown.entry);
    extra.forEach(function (p) { lo = Math.min(lo, p); hi = Math.max(hi, p); });
    if (!isFinite(lo)) { lo = S.bars[0].l; hi = S.bars[0].h; }
    var span = Math.max(hi - lo, 8); lo -= span * .07; hi += span * .07;
    var top = W < 600 ? 62 : 34, yb = plotH - volH - 6;
    var Y = function (p) { return top + (hi - p) / (hi - lo) * (yb - top); }, X = function (i) { return (i - start) * bw + bw / 2; };
    view = { lo: lo, hi: hi, top: top, bot: yb, w: plotW, Y: Y };

    // grid + price axis
    var stepP = niceStep((hi - lo) / Math.max(3, Math.floor((yb - top) / 60)));
    ctx.font = '500 13px ' + P.font; ctx.textBaseline = 'middle';
    for (var p = Math.ceil(lo / stepP) * stepP; p <= hi; p += stepP) {
      var y = Math.round(Y(p)) + .5; ctx.strokeStyle = P.grid; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(plotW, y); ctx.stroke();
      if (Math.abs(y - Y(S.bars[k].c)) > 19) { ctx.fillStyle = P.dim; ctx.fillText(fmt(p).replace(/\.00$/, ''), plotW + 7, y); }     // never under the price tag
    }
    // time axis
    ctx.textBaseline = 'alphabetic';
    var per = [6, 12, 24, 48, 96].find(function (m) { return m * bw >= 70; }) || 96;
    ctx.textAlign = 'center';
    for (var i = first; i < start + slots && i < S.bars.length; i++) {
      var bb = S.bars[i]; if (bb.s % per !== 0) continue;
      var x = Math.round(X(i)) + .5; if (x < 0 || x > plotW) continue;
      ctx.strokeStyle = P.grid; ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, plotH); ctx.stroke();
      if (x > 20 && x < plotW - 18) { ctx.fillStyle = P.dim; ctx.fillText(bb.hm, x, H - 7); }
    }
    ctx.textAlign = 'left';
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, plotW, plotH); ctx.clip();
    // levels
    var L = RT.levelsAt(S, k);
    var names = [];
    L.list.forEach(function (lv) {
      if (lv.px < lo || lv.px > hi) return;
      var y = Math.round(Y(lv.px)) + .5;
      ctx.strokeStyle = P.lvl; ctx.setLineDash([5, 4]); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(plotW, y); ctx.stroke(); ctx.setLineDash([]);
      names.push({ k: lv.k, y: y });
    });
    // volume
    var vmax = 1; vis.forEach(function (b) { vmax = Math.max(vmax, b.v); });
    vis.forEach(function (b, j) {
      var h = b.v / vmax * volH, x = X(first + j);
      ctx.fillStyle = b.c >= b.o ? P.upbg : P.downbg; ctx.fillRect(x - bw * .35, plotH - h, bw * .7, h);
    });
    // VWAP
    ctx.strokeStyle = P.vwap; ctx.lineWidth = 1.4; ctx.beginPath(); var mv = false;
    vis.forEach(function (b, j) { if (b.w == null) return; var x = X(first + j), y = Y(b.w); if (mv) ctx.lineTo(x, y); else { ctx.moveTo(x, y); mv = true; } });
    ctx.stroke();
    // candles
    vis.forEach(function (b, j) {
      var x = Math.round(X(first + j)), up = b.c >= b.o, col = up ? P.up : P.down;
      ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x + .5, Y(b.h)); ctx.lineTo(x + .5, Y(b.l)); ctx.stroke();
      var y1 = Y(Math.max(b.o, b.c)), y2 = Y(Math.min(b.o, b.c)), bwid = Math.max(1, Math.round(bw * .66));
      ctx.fillRect(x - Math.floor(bwid / 2) + .5, y1, bwid, Math.max(1, y2 - y1));
    });
    // the level names: two levels close together share one line, so no name covers another
    ctx.font = '600 13px ' + P.font; names.sort(function (p, q) { return p.y - q.y; });
    names.reduce(function (rows, n) { var l = rows[rows.length - 1]; if (l && n.y - l.y < 17) l.k += ' · ' + n.k; else rows.push(n); return rows; }, []).forEach(function (n) {
      var w = ctx.measureText(n.k).width; ctx.globalAlpha = .8; ctx.fillStyle = P.bg; ctx.fillRect(3, n.y - 18, w + 8, 16); ctx.globalAlpha = 1; ctx.fillStyle = P.dim; ctx.fillText(n.k, 7, n.y - 5);
    });
    // a quiz pause: mark the bar about to come
    if (app.getAttribute('data-state') === 'quiz') {
      var qx = X(k); ctx.fillStyle = P.ice; ctx.globalAlpha = .12; ctx.fillRect(qx - bw / 2, top, bw, yb - top); ctx.globalAlpha = 1;
    }
    // LIT's real trade (after the reveal)
    if (litShown) tradeLines(P, X(litShown.k), plotW, Y, litShown.entry, litShown.stop, litShown.target, 'LIT', true);
    // the plan being set
    if (plan) tradeLines(P, X(k), plotW, Y, plan.est, plan.stop, plan.target, plan.side === 'L' ? 'LONG' : 'SHORT', false, true);
    // the placed call
    if (live) {
      var g = live.g, endI = k > g.j ? g.j : k - 1;
      tradeLines(P, X(g.k), Math.max(X(endI) + bw, X(g.k) + bw * 3), Y, g.entry, g.stop, g.target, g.side === 'L' ? 'LONG' : 'SHORT', false, false);
      mark(P, X(g.k), Y(g.entry), g.side === 'L' ? P.up : P.down, g.side === 'L' ? 1 : -1);
      if (k > g.j) { ctx.strokeStyle = P.text; ctx.lineWidth = 2; var ex = X(g.j), ey = Y(g.exit); ctx.beginPath(); ctx.moveTo(ex - 4, ey - 4); ctx.lineTo(ex + 4, ey + 4); ctx.moveTo(ex + 4, ey - 4); ctx.lineTo(ex - 4, ey + 4); ctx.stroke(); }
    }
    ctx.restore();
    // last price tag
    var last = shown[shown.length - 1];
    if (last) {
      var ly = Y(last.c); ctx.fillStyle = last.c >= last.o ? P.up : P.down; ctx.fillRect(plotW + 1, ly - 11, axis, 22);
      ctx.fillStyle = P.bg; ctx.font = '700 13px ' + P.font; ctx.textBaseline = 'middle'; ctx.fillText(fmt(last.c), plotW + 4, ly + .5); ctx.textBaseline = 'alphabetic';
    }
    var seen = last;
    if (cross && last) {
      var ci = Math.max(0, Math.min(k - 1, Math.floor(start + cross.x / bw))), cy = Math.max(top, Math.min(yb, cross.y)), cx = X(ci), cp = hi - (cy - top) / (yb - top) * (hi - lo);
      seen = S.bars[ci];
      ctx.strokeStyle = P.text; ctx.globalAlpha = .6; ctx.lineWidth = 1; ctx.setLineDash([4, 4]); ctx.beginPath(); ctx.moveTo(cx, top); ctx.lineTo(cx, plotH); ctx.moveTo(0, cy); ctx.lineTo(plotW, cy); ctx.stroke(); ctx.setLineDash([]); ctx.globalAlpha = 1;
      ctx.font = '600 13px ' + P.font; ctx.textBaseline = 'middle'; ctx.fillStyle = P.line; ctx.fillRect(plotW + 1, cy - 11, axis, 22); ctx.fillStyle = P.text; ctx.fillText(fmt(RT.rnd(cp)), plotW + 4, cy + .5);
      var bx = Math.max(0, Math.min(plotW - 52, cx - 26)); ctx.fillStyle = P.line; ctx.fillRect(bx, plotH + 1, 52, 22); ctx.fillStyle = P.text; ctx.textAlign = 'center'; ctx.fillText(seen.hm, bx + 26, plotH + 12.5); ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
    }
    $('fit').hidden = V.start === null && V.n === V.base;
    var nyj = openBar(); $('ny').textContent = k < nyj ? 'NY open' : 'Night';
    legend(seen, L);
    $('clock').textContent = last ? RT.hm(last.s + 1) + ' ET' : '–';
    window.__rt.k = k;
  }
  function tradeLines(P, x0, x1, Y, entry, stop, target, label, dashed, handles) {
    var W = view.w, y0 = Y(entry), ys = Y(stop), yt = Y(target), xe = handles ? W : x1;
    ctx.fillStyle = P.downbg; ctx.fillRect(x0, Math.min(y0, ys), xe - x0, Math.abs(ys - y0));
    ctx.fillStyle = P.upbg; ctx.fillRect(x0, Math.min(y0, yt), xe - x0, Math.abs(yt - y0));
    if (dashed) ctx.setLineDash([6, 4]);
    [[y0, P.ice, label + ' ' + fmt(entry)], [ys, P.down, 'STOP ' + fmt(stop)], [yt, P.up, 'TARGET ' + fmt(target)]].forEach(function (r) {
      ctx.strokeStyle = r[1]; ctx.lineWidth = handles ? 2 : 1.4; ctx.beginPath(); ctx.moveTo(x0, r[0]); ctx.lineTo(xe, r[0]); ctx.stroke();
      ctx.fillStyle = r[1]; ctx.font = '600 13px ' + P.font; var lw = ctx.measureText(r[2]).width, lx = Math.max(4, Math.min(x0 + 4, W - lw - 44));
      ctx.fillStyle = P.bg; ctx.globalAlpha = .82; ctx.fillRect(lx - 4, r[0] - 21, lw + 8, 18); ctx.globalAlpha = 1; ctx.fillStyle = r[1]; ctx.fillText(r[2], lx, r[0] - 7);
    });
    ctx.setLineDash([]);
    if (handles) [[ys, P.down], [yt, P.up]].forEach(function (r) {
      ctx.fillStyle = r[1]; ctx.beginPath(); ctx.arc(W - 22, r[0], 12, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = P.bg; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(W - 26, r[0] - 2); ctx.lineTo(W - 18, r[0] - 2); ctx.moveTo(W - 26, r[0] + 2); ctx.lineTo(W - 18, r[0] + 2); ctx.stroke();
    });
  }
  function mark(P, x, y, col, dir) { ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(x, y + dir * 3); ctx.lineTo(x - 6, y + dir * 13); ctx.lineTo(x + 6, y + dir * 13); ctx.closePath(); ctx.fill(); }
  function niceStep(raw) { var m = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / m; return (f < 1.5 ? 1 : f < 3.5 ? 2.5 : f < 7.5 ? 5 : 10) * m; }
  function legend(last, L) {
    var box = $('legend'); box.replaceChildren();
    if (!last) return;
    var add = function (t, cls) { box.appendChild(el('span', cls || null, t)); };
    add(dayWords(day) + ', ' + day.slice(0, 4), 'day');
    var s = el('span'); s.appendChild(document.createTextNode('O ')); s.appendChild(el('b', null, fmt(last.o))); s.appendChild(document.createTextNode(' H ')); s.appendChild(el('b', null, fmt(last.h)));
    s.appendChild(document.createTextNode(' L ')); s.appendChild(el('b', null, fmt(last.l))); s.appendChild(document.createTextNode(' C ')); s.appendChild(el('b', last.c >= last.o ? 'u' : 'd', fmt(last.c))); box.appendChild(s);
    if (last.w != null) add('VWAP ' + fmt(last.w), 'v');
    if (S.lit.length) add(quiz ? 'Quiz: ' + S.lit.length + ' LIT trade' + (S.lit.length > 1 ? 's' : '') : 'LIT traded today', 'i');
  }

  // ------------------------------------------------------------------ dragging the stop / target
  function priceAt(clientY) { var r = cv.getBoundingClientRect(), y = clientY - r.top; return RT.rnd(view.hi - (y - view.top) / (view.bot - view.top) * (view.hi - view.lo)); }
  function clampPlan(which, p) {
    var L = plan.side === 'L', e = plan.est;
    if (which === 'stop') plan.stop = L ? Math.min(p, e - 1) : Math.max(p, e + 1);
    else plan.target = L ? Math.max(p, e + 1) : Math.min(p, e - 1);
    [].forEach.call(document.querySelectorAll('[data-rr]'), function (b) { b.setAttribute('aria-pressed', 'false'); });
    planText(); draw();
  }
  /** while a call is being set, a finger on a line (or the mouse anywhere) moves the stop / target; elsewhere the chart still slides and zooms */
  function grabs(e) {
    if (!plan) return false;
    if (e.pointerType !== 'touch') return true;
    var y = e.clientY - cv.getBoundingClientRect().top; return drag !== null || Math.min(Math.abs(y - view.Y(plan.stop)), Math.abs(y - view.Y(plan.target))) <= 30;
  }
  window.RCHART.touch(cv, { min: 14, max: 200, skip: grabs, get: function () { return { start: V.at(k - 1), n: V.n, px: view.w / V.n }; },
    set: function (a, n) { V.set(a, n, k - 1); draw(); }, fit: function () { V.fit(); draw(); }, cross: function (p) { cross = p; draw(); } });
  $('fit').addEventListener('click', function () { V.fit(); draw(); });
  cv.addEventListener('pointerdown', function (e) {
    if (!grabs(e)) return;
    var r = cv.getBoundingClientRect(), y = e.clientY - r.top, ys = view.Y(plan.stop), yt = view.Y(plan.target), ye = view.Y(plan.est);
    var tol = e.pointerType === 'touch' ? 30 : 14, which;
    cross = null; V.fit();
    if (Math.abs(y - ys) <= tol && Math.abs(y - ys) <= Math.abs(y - yt)) which = 'stop';
    else if (Math.abs(y - yt) <= tol) which = 'target';
    else which = (plan.side === 'L') === (y > ye) ? 'stop' : 'target';     // a tap on the stop side moves the stop there
    drag = which; cv.setPointerCapture(e.pointerId); clampPlan(which, priceAt(e.clientY)); e.preventDefault();
  });
  cv.addEventListener('pointermove', function (e) { if (drag && plan) { clampPlan(drag, priceAt(e.clientY)); e.preventDefault(); } });
  ['pointerup', 'pointercancel'].forEach(function (t) { cv.addEventListener(t, function () { drag = null; }); });

  // ------------------------------------------------------------------ wiring
  $('pp').addEventListener('click', function () { if (playing) stop(); else play(); });
  $('step').addEventListener('click', function () { stop(); step(); });
  [].forEach.call(document.querySelectorAll('[data-spd]'), function (b) {
    b.addEventListener('click', function () {
      speed = +b.getAttribute('data-spd');
      [].forEach.call(document.querySelectorAll('[data-spd]'), function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      if (playing) tick();
    });
  });
  $('ny').addEventListener('click', function () {
    if (!S || live || plan) return;
    stop(); var j = openBar(); k = k < j ? j : Math.min(24, S.bars.length); V.fit(); idle(); draw();
  });
  [].forEach.call(document.querySelectorAll('[data-call]'), function (b) { b.addEventListener('click', function () { call(b.getAttribute('data-call')); }); });
  [].forEach.call(document.querySelectorAll('[data-rr]'), function (b) { b.addEventListener('click', function () { setRR(+b.getAttribute('data-rr')); }); });
  $('go').addEventListener('click', place);
  $('cancel').addEventListener('click', cancel);
  $('next').addEventListener('click', next);
  $('day').addEventListener('change', function () { open($('day').value); });
  function shift(n) { var ds = days(), i = ds.indexOf(day); if (i < 0) i = ds.length - 1; var j = Math.max(0, Math.min(ds.length - 1, i + n)); if (ds[j] && ds[j] !== day) open(ds[j]); }
  $('prevDay').addEventListener('click', function () { shift(-1); });
  $('nextDay').addEventListener('click', function () { shift(1); });
  $('rand').addEventListener('click', function () { var ds = days().filter(function (d) { return d !== day; }); if (ds.length) open(ds[Math.floor(Math.random() * ds.length)]); });
  $('quiz').addEventListener('change', function () {
    quiz = $('quiz').checked; pref.quiz = quiz; save(PREF, pref); fillDays();
    var ds = days(); open(ds.indexOf(day) >= 0 ? day : ds[ds.length - 1]);
  });
  $('reset').addEventListener('click', function () { if (window.confirm('Clear your scorecard on this device?')) { calls = []; save(KEY, calls); renderScore(); } });
  document.addEventListener('keydown', function (e) {
    if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    var key = e.key.toLowerCase();
    if (key === ' ') { e.preventDefault(); if (playing) stop(); else play(); }
    else if (key === 'arrowright') { stop(); step(); }
    else if (key === 'l' || key === 's' || key === 'x') { if (!plan) call(key === 'x' ? 'X' : key.toUpperCase()); }
    else if (key === 'enter' && plan) place();
    else if (key === 'escape' && plan) cancel();
  });
  var rz; window.addEventListener('resize', function () { clearTimeout(rz); rz = setTimeout(function () { V.sized = V.start !== null; draw(); renderScore(); }, 80); });
  new MutationObserver(function () { draw(); renderScore(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });
  document.addEventListener('visibilitychange', function () { if (document.hidden) stop(); });

  window.__rt = { state: 'loading', k: 0, open: open, call: call, place: place, next: next, step: step, setSpeed: function (x) { speed = x; },
    get S() { return S; }, get plan() { return plan; }, get live() { return live; } };

  // ------------------------------------------------------------------ start
  var qs = new URLSearchParams(location.search);
  quiz = qs.has('quiz') ? qs.get('quiz') === '1' : !!pref.quiz;
  $('quiz').checked = quiz;
  renderScore();
  fetchJson('trainer/index.json').then(function (j) {
    index = (j && j.sessions || []).filter(function (x) { return x && /^\d{4}-\d{2}-\d{2}$/.test(x.d); });
    if (!index.length) throw new Error('no sessions');
    fillDays();
    var ds = days(), want = qs.get('day') || pref.day;
    open(ds.indexOf(want) >= 0 ? want : ds[ds.length - 1]);
  }).catch(function () { note('The replay sessions could not load. Check the connection and reload.'); });
})();
