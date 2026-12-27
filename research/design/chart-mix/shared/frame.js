/* The frame (window.Mix): one page, one chart, five modes. Owns tabs, day, clock, play, scrub bar, the spoken line and light. See CORE_READY.md. */
(function (root) {
  'use strict';
  const M = root.FrontModel, { clamp, mix, f2, hm } = M, $ = (i) => document.getElementById(i);
  const TABS = [['desk', 'Desk'], ['next', 'Next'], ['detect', 'Detective'], ['coach', 'Coach'], ['teach', 'Teacher']], TFS = [[1, '1 min'], [5, '5 min'], [15, '15 min'], [60, '1 hour']], SPEEDS = [[60, 'Slow'], [240, 'Normal'], [900, 'Fast']];
  const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], LIFT = { '2026-11-20': 276.75, '2026-11-25': 276.75 };   // LIFT: the futures contract changed in December, older prices are moved up by this step to match (data/NQ_rolls.json)
  const Mix = root.Mix = root.Mix || {}; Mix.modes = Mix.modes || {}; const esc = Mix.esc = (x) => String(x).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const app = Mix.app = { day: null, dayId: null, T: 0, ch: null, P: null, brain: null, panel: null, speed: 240, phone: true, playing: false, M, esc };
  let cur = null, curId = null, raf = 0, last = 0, line = '', headKey = '', mini = null, ready = false; const cache = {};

  /** one day, built once. Where the NQ contract's own trades were recorded the candle shows them (shared/build_nq.js says why); a recorded candle that ran past its 5 minutes keeps no bought / sold */
  const dayOf = Mix.dayOf = (id) => { if (cache[id]) return cache[id]; const D = cache[id] = new M.Day(root.FRONT_DATA[id], app.P), Q = root.MIX_NQ; if (Q) { for (const [s, o, h, l, c] of Q.bars[id] || []) { const b = D.bars[D.slot[s]]; if (b) { b.o = o; b.h = h; b.l = l; b.c = c; } } for (const s of Q.bad[id] || []) { const b = D.bars[D.slot[s]]; if (b) { b.v = b.micro; b.f = b.b = b.s = b.d = null; b.bad = true; } } } return D; };

  // ---- hash: #desk&d=2026-12-23&t=0940
  const parse = () => { const h = decodeURIComponent(location.hash.slice(1)), p = h.split('&'), o = { id: p[0] || 'desk' }; for (const q of p.slice(1)) { const [k, v] = q.split('='); o[k] = v == null ? '1' : v; } return o; };
  const clockT = (day, t) => { t = String(t).replace(':', '').padStart(4, '0'); const h = +t.slice(0, 2), m = +t.slice(2, 4), s = +(t.slice(4, 6) || 0); return day.d0 + (h >= 18 ? h - 24 : h) * 3600 + m * 60 + s; };
  const writeHash = () => { if (Mix.noHash) return; const m = Math.floor(app.T / 60) % 1440, s = `#${curId}&d=${app.dayId}&t=${String(Math.floor(m / 60)).padStart(2, '0')}${String(m % 60).padStart(2, '0')}`; if (location.hash !== s) try { history.replaceState(null, '', s); } catch (e) { } };

  // ---- what a mode may call
  app.say = (t) => { t = t || ''; if (t === line) return; line = t; const e = $('line'); e.textContent = t; e.className = ''; if (e.scrollHeight > e.clientHeight + 2) e.className = 'long'; };
  app.play = () => { if (app.T >= app.day.t1 - 1) app.T = startT(); app.playing = true; last = 0; marks(); need(); };
  app.pause = () => { app.playing = false; marks(); writeHash(); need(); };
  app.seek = (T) => { app.T = clamp(T, app.day.t0 + 300, app.day.t1); app.ch.setT(app.T); need(); clearTimeout(app._h); app._h = setTimeout(writeHash, 250); };
  app.setDay = (id, T) => { if (!root.FRONT_DATA[id]) return; const D = dayOf(id); app.day = D; app.dayId = id; app.T = clamp(T == null ? startT() : T, D.t0 + 300, D.t1); if (app.ch) { app.ch.setDay(D, app.T); } $('dayb').firstChild.textContent = M.date(id); if (cur && cur.day) guard(cur, 'day'); app.dirty = true; writeHash(); need(); };
  app.setTf = (tf) => { app.tf = tf; if (app.ch) app.ch.setTf(tf); marks(); app.dirty = true; need(); };
  app.setSpeed = (s) => { app.speed = s; marks(); };
  app.need = () => { app.dirty = true; need(); };
  app.days = () => Object.keys(root.FRONT_DATA).sort();
  app.go = (id) => Mix.open(id);
  const startT = () => { const own = cur && cur.start ? guard(cur, 'start') : null; if (own != null) return own; const D = app.day, f = app.P ? D.plans(D.t1).filter((p) => p.on != null).map((p) => p.on - 2400) : []; return Math.min(D.open + 300, ...f); };
  const guard = (m, f, ...a) => { try { return m[f] && m[f](app, ...a); } catch (e) { const k = '_e' + f; if (!m[k]) { m[k] = 1; console.error('mode ' + m.id + '.' + f, e); } } };

  Mix.open = (id) => {
    const m = Mix.modes[id]; if (id === curId && cur) return; if (cur) guard(cur, 'unmount'); if (curId === 'teach' && app.wasAt && app.wasAt.d === app.dayId) { cur = null; app.pause(); app.setDay(app.wasAt.d, app.wasAt.T); } if (id === 'teach') app.wasAt = { d: app.dayId, T: app.T };   // the film runs to the close: the other four come back to where you were
    const ch = app.ch; for (const l of ch.layers.slice()) ch.removeLayer(l.id); for (const l of ch.gls.slice()) ch.removeGL(l.id); ch.ev = {}; ch.mark(null); ch.keep = null; ch.span = null; ch.at = .72; ch.pitch = null; ch.rayDim = 1; ch.heatDim = 1; ch.glowAt = ch.candleAt = null; ch.setStrip(0); Object.assign(ch.opts, { heat: true, candles: true, grid: true, axis: true, glow: true, rays: true, now: true, sessions: true, cross: false }); ch.cross = null; if (!ch.follows) ch.follow(true);
    document.body.className = 'on-' + id + (app.phone ? ' phone' : ' desk'); lows(); app.panel.innerHTML = ''; app.panel.className = 'm-' + id; app.panel.scrollTop = 0; app.pace = null; curId = id; cur = m || null; app.mode = id; tabs(); if (m) { app.say(m.line || ''); guard(m, 'mount'); } else { app.say('This part is still being built.'); } app.dirty = true; writeHash(); need();
  };

  // ---- the loop: runs only while something moves
  function need() { if (!raf && ready) raf = requestAnimationFrame(tick); }
  function tick(ms) {
    raf = 0; const D = app.day; let dt = last ? Math.min(.05, (ms - last) / 1000) : 0; last = ms; let moved = app.dirty;
    if (app.playing) { const k = app.pace ? clamp(app.pace(app.T) || 1, .05, 4) : 1; app.T = Math.min(D.t1, app.T + app.speed * k * dt); moved = true; if (app.T >= D.t1) app.pause(); }
    if (moved) { app.dirty = false; app.ch.setT(app.T); head(); drawMini(); if (cur) guard(cur, 'update', app.T); app.ch.render(ms); }
    if (app.playing || app.dirty) need(); else last = 0;
  }
  function head() { const px = Math.round(app.day.at(app.T).last * 4) / 4, k = px + '|' + Math.floor(app.T / 60) + app.dayId; if (k === headKey) return; headKey = k; $('px').textContent = f2(px); const c0 = app.day.close, e = $('chg'); if (c0) { const d = Math.round(px - c0.px); e.textContent = `${d < 0 ? '−' : '+'}${Math.abs(d).toLocaleString('en-US')} today`; e.className = d < 0 ? 'dn' : ''; e.title = `Points since ${c0.name}'s close at ${f2(c0.px)}`; } else e.textContent = ''; $('when').textContent = `NQ, ${WD[new Date(app.T * 1000).getUTCDay()]} ${hm(app.T)} New York`; $('scrub').setAttribute('aria-valuetext', hm(app.T)); }
  function marks() { $('play').className = app.playing ? 'on' : ''; $('play').setAttribute('aria-label', app.playing ? 'Pause' : 'Play the day'); $('speed').textContent = (SPEEDS.find((s) => s[0] === app.speed) || [0, 'Normal'])[1]; if (app.ch) $('tf').textContent = TFS.find((t) => t[0] === app.ch.tf)[1]; }
  function tabs() { for (const b of $('tabs').children) { const on = b.dataset.id === curId; b.className = on ? 'on' : ''; b.setAttribute('aria-selected', on); } }

  // ---- the scrub bar: the day so far, nothing ahead of time
  function drawMini() {
    const c = $('mini'), W = c.clientWidth, H = c.clientHeight, d = Math.min(3, devicePixelRatio || 1); if (!W) return; if (c.width !== Math.round(W * d) || c.height !== Math.round(H * d)) { c.width = Math.round(W * d); c.height = Math.round(H * d); mini = c.getContext('2d'); } const g = mini, D = app.day, a = 9, b = W - 9, X = (t) => a + (t - D.t0) / (D.t1 - D.t0) * (b - a), n = D.at(app.T).n; g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, W, H);
    let lo = 1e9, hi = -1e9; for (let i = 0; i < n; i++) { lo = Math.min(lo, D.bars[i].c); hi = Math.max(hi, D.bars[i].c); } const px = D.at(app.T).last; lo = Math.min(lo, px); hi = Math.max(hi, px); const r = Math.max(hi - lo, 60), m = (hi + lo) / 2, Y = (p) => H / 2 - (p - m) / r * (H - 20); const x = X(app.T);
    g.fillStyle = 'rgba(150,190,230,.20)'; g.fillRect(x, H - 6, b - x, 1.5); g.fillStyle = 'rgba(166,225,255,.75)'; g.fillRect(a, H - 6, x - a, 1.5); for (const h of [2, 9.5]) { g.fillStyle = 'rgba(200,225,250,.45)'; g.fillRect(X(D.d0 + h * 3600), H - 10, 1, 6); }
    g.beginPath(); for (let i = 0; i < n; i++) { const q = D.bars[i]; i ? g.lineTo(X(q.t + 300), Y(q.c)) : g.moveTo(X(q.t + 300), Y(q.c)); } g.lineTo(x, Y(px)); g.strokeStyle = 'rgba(166,225,255,.85)'; g.lineWidth = 1.4; g.lineJoin = 'round'; g.stroke(); g.fillStyle = '#fff'; g.beginPath(); g.roundRect(x - 1.5, 4, 3, H - 8, 1.5); g.fill();
  }

  function menu(on) { const m = $('menu'); m.hidden = !on; $('dayb').setAttribute('aria-expanded', !!on); if (!on) return; m.innerHTML = app.days().reverse().map((d) => { const D = dayOf(d); return `<button data-d="${d}" class="${d === app.dayId ? 'on' : ''}"><b>${M.date(d)}</b><small>${D.flow0 === D.t0 ? 'Bought and sold are recorded all day.' : 'Bought and sold are recorded from 9:30 AM.'}${LIFT[d] ? ` Prices are moved up ${LIFT[d]} points to match today's contract.` : ''}</small></button>`; }).join(''); }

  /** body.low / low2 / low3: less than 780 / 750 / 690 px free between the clock on top and the home bar */
  let probe = null; function lows() { if (!probe) { probe = document.createElement('i'); probe.style.cssText = 'position:fixed;visibility:hidden;pointer-events:none;padding:env(safe-area-inset-top) 0 env(safe-area-inset-bottom)'; document.body.appendChild(probe); } const c = getComputedStyle(probe), h = innerHeight - (parseFloat(c.paddingTop) || 0) - (parseFloat(c.paddingBottom) || 0), L = document.body.classList; const side = app.side = app.phone && innerWidth > innerHeight && innerHeight < 560; L.toggle('side', side); const pw = Math.round(Math.min(354, innerWidth * .45)); document.body.style.setProperty('--pw', pw + 'px'); document.body.style.setProperty('--pz', (pw / 402).toFixed(4));   // a phone held sideways: the panel stands beside the chart, so it is never short
    app.free = side ? 800 : h; L.toggle('low', app.phone && !side && h < 780); L.toggle('low2', app.phone && !side && h < 750); L.toggle('low3', app.phone && !side && h < 690); }
  function layout() { app.phone = innerWidth < 900; document.body.classList.toggle('phone', app.phone); document.body.classList.toggle('desk', !app.phone); lows(); if (app.ch) app.ch.resize(); if (cur && cur.resize) guard(cur, 'resize'); app.dirty = true; const t = line; line = ''; app.say(t); need(); }

  Mix.start = () => {
    app.P = root.PLANNER.open(root.FRONT_PLANS.doc, root.FRONT_PLANS.state); app.panel = $('panel'); app.brain = root.CandleReader || null; const h = parse(); app.phone = innerWidth < 900; Mix.noHash = false;
    $('tabs').innerHTML = TABS.map(([id, n]) => `<button role="tab" data-id="${id}">${n}</button>`).join(''); $('tabs').onclick = (e) => { const b = e.target.closest('button'); if (b) Mix.open(b.dataset.id); };
    const d = root.FRONT_DATA[h.d] ? h.d : '2026-12-23'; app.setDay(d, h.t ? clockT(dayOf(d), h.t) : dayOf(d).d0 + 9.75 * 3600);
    app.ch = new root.MixChart($('chart'), { day: app.day, T: app.T, tf: +h.tf || 5, still: !!h.still }); app.tf = app.ch.tf; if (h.sp) app.speed = +h.sp; ready = true;
    $('play').onclick = () => app.playing ? app.pause() : app.play(); $('speed').onclick = () => app.setSpeed(SPEEDS[(SPEEDS.findIndex((s) => s[0] === app.speed) + 1) % SPEEDS.length][0]); $('tf').onclick = () => app.setTf(TFS[(TFS.findIndex((t) => t[0] === app.ch.tf) + 1) % TFS.length][0]);
    $('dayb').onclick = () => menu($('menu').hidden); $('menu').onclick = (e) => { const b = e.target.closest('button'); if (b) { menu(false); app.pause(); app.setDay(b.dataset.d); } }; document.addEventListener('pointerdown', (e) => { if (!e.target.closest('#menu,#dayb')) menu(false); });
    const s = $('scrub'); let sd = false, was = false; const at = (e) => { const r = s.getBoundingClientRect(); app.seek(app.day.t0 + clamp((e.clientX - r.left - 9) / (r.width - 18), 0, 1) * (app.day.t1 - app.day.t0)); };
    s.addEventListener('pointerdown', (e) => { s.setPointerCapture(e.pointerId); sd = true; was = app.playing; app.pause(); if (!app.ch.follows) app.ch.follow(true); at(e); app.dirty = true; need(); }); s.addEventListener('pointermove', (e) => { if (sd) { at(e); app.dirty = true; need(); } }); for (const n of ['pointerup', 'pointercancel']) s.addEventListener(n, () => { if (sd && was) app.play(); sd = false; });
    addEventListener('keydown', (e) => { if (e.target.closest('input,textarea')) return; const k = { ArrowRight: 300, ArrowLeft: -300, PageUp: 3600, PageDown: -3600 }[e.key]; if (k) { e.preventDefault(); app.pause(); app.seek((Math.round(app.T / 300)) * 300 + k); app.dirty = true; need(); } else if (e.key === ' ' && !e.target.closest('button')) { e.preventDefault(); app.playing ? app.pause() : app.play(); } });
    addEventListener('resize', layout); addEventListener('orientationchange', () => setTimeout(layout, 200)); addEventListener('hashchange', () => { const q = parse(); if (q.d && q.d !== app.dayId) app.setDay(q.d, q.t ? clockT(dayOf(q.d), q.t) : null); else if (q.t) app.seek(clockT(app.day, q.t)); if (q.id !== curId) Mix.open(q.id); app.dirty = true; need(); }); document.addEventListener('visibilitychange', () => { last = 0; if (!document.hidden) { app.dirty = true; need(); } });
    marks(); Mix.open(TABS.some((t) => t[0] === h.id) ? h.id : 'desk'); layout(); if (h.play) app.play();
  };
})(window);
