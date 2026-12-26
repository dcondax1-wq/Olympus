// NQ REPLAY (nq/replay.html; night 2026-11-27, chart by touch 2026-12-25: replaychart.js). A recent trading day played back: whole 5-minute bars
// (1x / 5x / 15x / 60x = bars a second, a scrub bar, jump to the next event), LIT's steps light up as they happened, the bots' entries / stops /
// targets are drawn, R and $ tick, one narration line per event. Data: replay/index.json + replay/<day>.json (tools/build_replay.py: the
// bots' backtest twins on the PC's own bars). Honest: a day with no bot event says so. Text only through textContent; no storage; GET only.
// Reduced motion: no autoplay and no easing (the controls still work). Deep link: ?day=YYYY-MM-DD. window.NQREPLAY = the test hook.
const $ = (id) => document.getElementById(id);
const h = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const clear = (el) => { while (el && el.firstChild) el.removeChild(el.firstChild); };
const REDUCE = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } })();
const S = { idx: null, day: null, D: null, p: 0, playing: false, speed: 15, last: 0, raf: 0, shown: 0, ready: false, frames: 0, trades: [] };
const MD = (s) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || ''); return m ? new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])) : null; };
const dayLabel = (s, long) => { const d = MD(s); return d ? d.toLocaleDateString('en-US', long ? { weekday: 'long', month: 'short', day: 'numeric', timeZone: 'UTC' } : { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }) : s; };
const ET = (() => { try { return new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: 'America/New_York' }); } catch (_) { return null; } })();
const hm = (t) => (ET ? ET.format(new Date(t * 1000)) : '--:--');
const V = window.RCHART.view(54, () => (S.D ? S.D.bars.length : 0), 7), EASE = { on: false };
let cross = null;
const money = (v) => `${v < 0 ? '-' : '+'}$${Math.abs(Math.round(v)).toLocaleString('en-US')}`;
const fmtR = (v) => `${v > 0 ? '+' : ''}${v.toFixed(2)}R`;
/* ---------------- the day files' shorthand in plain words (pure; tested) ---------------- */
const WHY = { 'outside hours': 'it came outside LIT\'s hours', 'never filled': 'price never came back to the entry', 'no inducement': 'there was no small trap before it',
  'displacement too small': 'the turn candle was too small', 'sweep too shallow': 'price barely went past the level', 'blocked by a day rule': 'a rule for that day said no', 'limit not armed': 'the order was not ready yet' };
const cap = (s) => s.replace(/^./, (c) => c.toUpperCase());
export function sayEvent(text) {
  const m = /^(long|short) setup \([^)]*\) stopped: ([^;]+)(?:; it would have made ([+-][\d.]+R))?$/.exec(text || '');
  if (m) return `A ${m[1]} setup stopped short: ${WHY[m[2]] || m[2]}.${m[3] ? ` It would have made ${m[3]}.` : ''}`;
  return String(text || '').replace(/ \(LIT steps? [\d-]+\)$/, '').replace(/^inducement: (\d+) swings? taken before the sweep$/, (_, n) => `the small trap: ${n} earlier swing${n === '1' ? '' : 's'} taken before the sweep`)
    .replace(/^displacement \+ the 5m CISD closed back through: the setup is on$/, 'a strong candle closed back through the level: the setup is on').replace(/\bout: be\b/, 'out: stop moved to the entry').replace(/\bout: cut t\d+\b/, 'out: closed on time').replace(/(\d) pts\)/, '$1 points)');
}
const GAP = { MISSED: 'The real account missed it.', SLIPPED: 'The real price was worse.', SIZE: 'The size was different.', ONE_POSITION: 'The account was already in another trade.', UNSEEN: 'No record of why.', COMBO: 'It was one of ATLAS\'s trades.' };
export function sayNote(text) {
  const m = /^Live (.+?): (\d+) trades? \(([+-]\$[\d,]+)\) vs the twin's (\d+)(?:; gap (\w+))?$/.exec(text || '');
  if (!m) return String(text || '');
  const n = +m[2], t = +m[4];
  return `${m[1]}, real account: ${n ? `${n} trade${n === 1 ? '' : 's'}, ${m[3].replace('+$0', '$0')}` : 'no trade'}. The replayed rules ${t ? `took ${t}` : 'took none'}.${m[5] ? ` ${GAP[m[5]] || ''}`.trimEnd() : ''}`;
}
/** open the day where something happens: a little before the first bot step, with candles already on screen */
function startAt() { const e = S.events.find((x) => x.kind !== 'setup') || S.events[0]; return e ? Math.max(0, e.i - 10) : Math.min(40, S.D.bars.length - 1); }
async function getJSON(u) { try { const r = await fetch(u, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (_) { return null; } }

/* ---------------- days ---------------- */
function drawDays() {
  const box = $('rDays'); clear(box);
  const D = (S.idx && S.idx.days) || [];
  $('dayRange').textContent = D.length ? `${dayLabel(S.idx.from)} - ${dayLabel(S.idx.to)}` : 'no days';
  if (!D.length) { box.appendChild(h('p', 'rnone', 'No replay days yet.')); return; }
  for (const d of D) {
    const b = h('button', 'rday' + (d.trades ? ' has' : '')); b.type = 'button'; b.dataset.day = d.day; b.setAttribute('aria-pressed', String(d.day === S.day));
    b.appendChild(h('span', '', dayLabel(d.day))); b.appendChild(h('small', '', d.trades ? `${d.trades} trade${d.trades === 1 ? '' : 's'}` : 'no trade'));
    b.setAttribute('aria-label', `${dayLabel(d.day, true)}: ${d.trades} bot trade${d.trades === 1 ? '' : 's'}, ${d.setups} LIT setups`);
    b.addEventListener('click', () => openDay(d.day));
    box.appendChild(b);
  }
}
async function openDay(day) {
  pause();
  const D = await getJSON(`replay/${day}.json`);
  S.day = day; S.D = D; S.p = 0; S.shown = -1; V.fit(); follow(); cross = null; hud(); EASE.lo = undefined;
  for (const b of document.querySelectorAll('.rday')) b.setAttribute('aria-pressed', String(b.dataset.day === day));
  try { const u = new URL(location.href); u.searchParams.set('day', day); history.replaceState(null, '', u.pathname + u.search + u.hash); } catch (_) { /* file:// */ }
  $('thH').textContent = dayLabel(day, true);
  if (!D || !(D.bars || []).length) { $('rNow').textContent = 'This day could not be loaded.'; draw(); return; }
  const tix = D.bars.map((b) => b[0]);
  S.events = (D.events || []).map((e) => ({ ...e, i: Math.max(0, tix.findIndex((t) => t + 300 > e.t)) })).map((e) => ({ ...e, i: e.i < 0 ? D.bars.length - 1 : e.i }));
  // the trades: entry + its exit (same id)
  const by = {};
  for (const e of S.events) if (e.id && (e.kind === 'entry' || e.kind === 'exit')) (by[e.id] = by[e.id] || {})[e.kind] = e;
  S.trades = Object.values(by).filter((x) => x.entry);
  const sc = $('rScrub'); sc.max = String(D.bars.length - 1); sc.value = '0'; S.p = startAt();
  const ev = S.events.filter((e) => e.kind !== 'setup').length, st = S.events.filter((e) => e.kind === 'setup').length;
  $('rNow').textContent = S.events.length ? `${ev ? `${S.trades.length} bot trade${S.trades.length === 1 ? '' : 's'}` : 'No bot trade'}${st ? ` and ${st} LIT setup${st === 1 ? '' : 's'} that stopped short` : ''} on this day. Press play.`
    : 'No bot event on this day: the candles only.';
  drawNotes(); update(true);
  if (!REDUCE) play();
}

/* ---------------- playback ---------------- */
function play() { if (!S.D || S.playing) return; if (S.p >= S.D.bars.length - 1) S.p = 0; S.playing = true; S.last = performance.now(); EASE.on = true; $('rPlay').classList.add('on'); $('rPlay').setAttribute('aria-label', 'Pause'); loop(); }
function pause() { S.playing = false; EASE.on = false; cancelAnimationFrame(S.raf); const b = $('rPlay'); if (b) { b.classList.remove('on'); b.setAttribute('aria-label', 'Play'); } }
function loop() {
  if (!S.playing) return;
  const now = performance.now(), dt = Math.min(0.25, (now - S.last) / 1000); S.last = now;
  S.p = Math.min(S.D.bars.length - 1, S.p + dt * S.speed);
  update(false);
  if (S.p >= S.D.bars.length - 1) { pause(); draw(); return; }
  S.raf = requestAnimationFrame(loop);
}
function seek(p) { if (!S.D) return; S.p = Math.max(0, Math.min(S.D.bars.length - 1, p)); update(true); }
function nextEvent() {
  if (!S.D) return;
  const cur = Math.floor(S.p);
  const e = S.events.find((x) => x.i > cur && x.kind !== 'setup') || S.events.find((x) => x.i > cur);
  if (e) seek(e.i); else seek(S.D.bars.length - 1);
}

/** the part of the scrub bar already played (a CSS variable: the track is drawn in replay.css) */
function fill(sc) { sc.style.setProperty('--f', `${(100 * Number(sc.value) / Math.max(1, Number(sc.max))).toFixed(2)}%`); }
/** "Back to now" shows only while a finger has moved the chart away from the play head */
function follow() { $('rFit').hidden = V.start === null && V.n === V.base; }
function hud() { $('rStage').classList.toggle('xh', !!cross); }

/* ---------------- state at the playhead ---------------- */
function update(force) {
  const D = S.D; if (!D) return;
  const i = Math.floor(S.p), bar = D.bars[i];
  if (!force && i === S.at) { draw(); return; }                 // the same bar: only the chart slides
  S.at = i;
  $('rScrub').value = String(i); fill($('rScrub'));
  const t = hm(bar[0] + 300);                                     // the session opens the evening before: say which evening
  $('rClock').textContent = `${t >= '17:00' ? `${new Date(bar[0] * 1000).toLocaleDateString('en-US', { weekday: 'short', timeZone: 'America/New_York' })} ` : ''}${t} ET`;
  const seen = S.events.filter((e) => e.i <= i);
  if (seen.length !== S.shown || force) { drawStory(seen); S.shown = seen.length; }
  // LIT's steps for the newest LIT setup at the playhead
  const lit = seen.filter((e) => e.bot === 'LIT' && e.id);
  const cur = lit.length ? lit[lit.length - 1].id : null, mine = lit.filter((e) => e.id === cur);
  const exit = mine.find((e) => e.kind === 'exit');
  for (const li of document.querySelectorAll('#rSteps li')) {
    const s = li.dataset.s, got = s === 'x' ? !!exit : mine.some((e) => e.kind !== 'exit' && String(e.step) === s);
    li.className = got ? (s === 'x' ? (exit.r >= 0 ? 'win' : 'loss') : 'on') : '';
  }
  const lastLit = mine.length ? mine[mine.length - 1] : null;
  if (lastLit && !exit) { const li = document.querySelector(`#rSteps li[data-s="${lastLit.step}"]`); if (li) li.className = 'hot'; }
  // R and $: closed + open (marked to the playhead's close)
  const close = bar[4];
  let litR = 0, litU = 0, atlR = 0, atlU = 0, open = [];
  for (const T of S.trades) {
    const e = T.entry, x = T.exit;
    if (e.i > i) continue;
    const d = e.side === 'long' ? 1 : -1, risk = Math.abs(e.px - e.stop) || 1;
    let r, u;
    if (x && x.i <= i) { r = x.r; u = x.usd; } else {
      r = (close - e.px) * d / risk; u = e.bot === 'LIT' ? (close - e.px) * d * 2 * (e.qty || 1) : r * 250;
      open.push({ bot: e.bot, member: e.member, side: e.side, r, u });
    }
    if (e.bot === 'LIT') { litR += r; litU += u; } else { atlR += r; atlU += u; }
  }
  $('rPrice').textContent = close.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const o = $('rOpen'); o.textContent = open.length ? open.map((x) => `${x.bot === 'LIT' ? 'LIT' : 'ATLAS ' + (x.member || '')} ${x.side} ${fmtR(x.r)}`).join(' · ') : ''; o.className = open.length ? (open[0].r >= 0 ? 'pos' : 'neg') : '';
  const tot = $('rTot'); clear(tot);
  const cell = (k, r, u, note) => { const c = h('div'); c.appendChild(h('small', '', k)); c.appendChild(h('b', u > 0.5 ? 'pos' : u < -0.5 ? 'neg' : '', `${fmtR(r)} ${money(u)}`)); if (note) c.appendChild(h('small', '', note)); return c; };
  tot.appendChild(cell('LIT so far', litR, litU, 'its real size')); tot.appendChild(cell('ATLAS so far', atlR, atlU, 'at $250 risk'));
  draw();
}
function drawStory(seen) {
  const ol = $('rStory'); clear(ol);
  if (!seen.length) { ol.appendChild(h('li', 'rnone', S.events.length ? 'Nothing yet at this point of the day.' : 'No bot event on this day: the candles only.')); return; }
  const last = seen[seen.length - 1];
  const now = $('rNow'); clear(now); now.appendChild(h('b', '', last.hm)); now.appendChild(document.createTextNode(cap(sayEvent(last.text))));
  seen.slice().reverse().forEach((e, k) => { const li = h('li', e.bot + (k === 0 ? ' fresh' : '')); li.appendChild(h('b', '', e.hm)); li.appendChild(h('small', '', e.bot === 'ATLAS' ? `ATLAS ${e.member || ''}` : 'LIT')); li.appendChild(document.createTextNode(cap(sayEvent(e.text)))); ol.appendChild(li); });
}
function drawNotes() {
  const ul = $('rNotes'); clear(ul);
  const N = (S.D && S.D.notes) || [];
  if (!N.length) { ul.appendChild(h('li', 'rnone', 'Nothing else on file for this day.')); return; }
  for (const n of N) ul.appendChild(h('li', '', sayNote(n.text)));
}

/* ---------------- the chart ---------------- */
function draw() {
  const cv = $('rChart'); if (!cv || !cv.getContext) return;
  S.frames++;
  const D = S.D; if (!D || !(D.bars || []).length) { cv.width = cv.width; return; }
  const i = Math.floor(S.p), start = V.at(REDUCE ? i : S.p);
  const live = S.trades.filter((T) => T.entry.i <= i && T.entry.i <= start + V.n && (!T.exit || T.exit.i > i || T.exit.i >= start));
  const near = (e) => e.target && Math.abs(e.target - e.px) <= 3 * Math.abs(e.px - e.stop);     // a far target (7R+) would squash the candles
  const levels = []; for (const T of live) levels.push(T.entry.px, T.entry.stop, near(T.entry) ? T.entry.target : 0);
  window.RCHART.paint(cv, { bars: D.bars, upto: i, start, n: V.n, levels, ease: EASE, cross, hm,
    under: (C) => {
      const { g, X, Y, P } = C;
      for (const T of live) {
        const e = T.entry, x0 = X(e.i) - C.px / 2, x1 = X(T.exit && T.exit.i <= i ? T.exit.i : i) + C.px / 2;
        if (e.target) { const tv = near(e) ? e.target : e.target > e.px ? C.hi : C.lo; g.fillStyle = P.winBg; g.fillRect(x0, Math.min(Y(e.px), Y(tv)), x1 - x0, Math.abs(Y(tv) - Y(e.px))); }
        g.fillStyle = P.lossBg; g.fillRect(x0, Math.min(Y(e.px), Y(e.stop)), x1 - x0, Math.abs(Y(e.stop) - Y(e.px)));
        const line = (v, col, dash) => { g.setLineDash(dash); g.strokeStyle = col; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x0, Y(v)); g.lineTo(x1, Y(v)); g.stroke(); g.setLineDash([]); g.lineWidth = 1; };
        line(e.px, P.ice, []); line(e.stop, P.loss, [5, 4]); if (near(e)) line(e.target, P.win, [5, 4]);
      }
    },
    over: (C) => {
      const { g, X, Y, P } = C;
      // one dot per event: blue = in, green / red = out, small grey = a setup that stopped short
      for (const e of S.events) {
        if (e.i < C.a || e.i > i) continue;
        const b = D.bars[e.i], y = e.kind === 'exit' ? Y(b[4]) : e.side === 'long' ? Y(b[3]) + 12 : Y(b[2]) - 12;
        g.beginPath(); g.arc(X(e.i), y, e.kind === 'setup' ? 3 : 5.5, 0, Math.PI * 2);
        g.fillStyle = e.kind === 'exit' ? ((e.r || 0) >= 0 ? P.win : P.loss) : e.kind === 'setup' ? P.text : P.ice; g.fill();
        if (e.kind !== 'setup') { g.strokeStyle = P.bg; g.lineWidth = 2; g.stroke(); g.lineWidth = 1; }
      }
      const tag = (t, x, y, col) => { C.font(700, 13); const w = g.measureText(t).width + 12, l = Math.max(4, Math.min(C.R - w - 4, x)); g.fillStyle = P.bg; g.globalAlpha = .85; g.fillRect(l, y - 10, w, 20); g.globalAlpha = 1; g.fillStyle = col; g.textAlign = 'left'; g.fillText(t, l + 6, y + .5); };
      for (const T of live) {
        const e = T.entry, long = e.side === 'long';
        tag(`${e.bot === 'LIT' ? 'LIT' : `ATLAS ${e.member || ''}`.trim()} ${e.side}`, X(e.i) - 4, Y(e.px) + (long ? -13 : 13), P.ice);
        if (e.target && !near(e) && (!T.exit || T.exit.i > i)) tag(`${long ? '↑' : '↓'} target ${window.RCHART.num(e.target)}`, C.R, long ? C.top + 10 : C.bot - 12, P.win);
      }
    } });
}

/* ---------------- boot ---------------- */
async function boot() {
  $('rPlay').addEventListener('click', () => (S.playing ? pause() : play()));
  $('rNext').addEventListener('click', () => { pause(); nextEvent(); });
  $('rScrub').addEventListener('input', (e) => { pause(); seek(Number(e.target.value)); });
  for (const b of document.querySelectorAll('.rspeed .btn')) b.addEventListener('click', () => {
    S.speed = Number(b.dataset.x); for (const o of document.querySelectorAll('.rspeed .btn')) o.setAttribute('aria-pressed', String(o === b));
  });
  window.RCHART.touch($('rChart'), { min: 16, max: 276,
    get: () => ({ start: V.at(REDUCE ? Math.floor(S.p) : S.p), n: V.n, px: ($('rChart').clientWidth - 60) / V.n }),
    set: (a, n) => { V.set(a, n, Math.floor(S.p)); follow(); draw(); }, fit: () => { V.fit(); follow(); draw(); },
    cross: (p) => { cross = p; hud(); draw(); } });
  $('rFit').addEventListener('click', () => { V.fit(); follow(); draw(); });
  addEventListener('resize', () => draw());
  new MutationObserver(() => requestAnimationFrame(draw)).observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme', 'data-oly-scheme'] });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  S.idx = await getJSON('replay/index.json');
  const want = new URLSearchParams(location.search).get('day');
  const days = (S.idx && S.idx.days) || [];
  S.day = days.some((d) => d.day === want) ? want : (days.find((d) => d.trades) || days[0] || {}).day || null;
  drawDays();
  if (S.day) await openDay(S.day); else $('rNow').textContent = 'No replay days built yet.';
  S.ready = true; document.documentElement.dataset.replay = 'ready';
  try { const O = window.OLYMPUS; if (O && O.ready) O.ready(); } catch (_) { /* nothing */ }
  const on = document.querySelector(`.rday[data-day="${S.day}"]`); if (on) try { on.scrollIntoView({ block: 'nearest', inline: 'center' }); } catch (_) { /* old */ }
}
window.NQREPLAY = { S, sayEvent, sayNote, ready: () => S.ready, play, pause, seek, nextEvent, openDay };
boot();
