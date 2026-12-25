/* THE NQ LINE (t-trading 2026-12-25): Trading's one hero. NQ's newest session as a filament of light over black glass, drawn from real
 * 5-minute closes only: the PC's own signed bars when it is posting (ren-live m.nq.bars), else the last published session
 * (nq/dataroom.json, tools/dataroom_build.py: futures bars). Which one is newer decides; a bar dated ahead of the clock is never used.
 *   marketOf(nowS)          -> { open, words }  CME hours with holidays ('Closed for Christmas. Reopens Sun 6:00 PM.')
 *   barsOf(m, file, nowS)   -> { bars: [[t, close, high, low, open]], t, last, live }  the newest session (from its 6 PM ET open), at least 6.5 h
 *   priceOf(m, file, nowS)  -> { px, t, live }  the newest price known, with its time
 *   offUntil(days, nowS)    -> 'Mon, Dec 28' : the first day after today that is not in pc_off.json ('' when today is not in it)
 *   pauseOf(m, state, nowS) -> { until, label, ka, lit } or null: the PC's own pause when it is talking, else trading_state.json
 * Motion: the line is uncovered left to right ONCE per app open (two counter-moving boxes: transform only). Market open and the bars fresh:
 * a slow light runs along the line. Market closed: nothing moves. Reduced motion: it is simply there. Touch the line to read any minute.
 * The pure parts run in node (tests/test_ren_trading.py). Text only (textContent). */
import { etParts } from './home8.js?v=7';

const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
const WD3 = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const addDays = (ymd, n) => { const [y, m, d] = String(ymd).split('-').map(Number); return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10); };
const wdOf = (ymd) => new Date(ymd + 'T12:00:00Z').getUTCDay();
/** 'Mon, Dec 28' */
export const dayWord = (ymd) => (/^\d{4}-\d{2}-\d{2}$/.test(String(ymd)) ? `${WD3[wdOf(ymd)]}, ${MO[+ymd.slice(5, 7) - 1]} ${+ymd.slice(8)}` : '');
export const clock = (min) => `${Math.floor(min / 60) % 12 || 12}:${String(min % 60).padStart(2, '0')} ${Math.floor(min / 60) % 24 >= 12 ? 'PM' : 'AM'}`;

/* CME days that stop early (minutes after midnight ET) or stay shut: the same table as trading/tradingcore.js (engine/cme_calendar.py) */
export const HALTS = { '2026-12-24': 795, '2027-01-18': 780, '2027-02-15': 780, '2027-03-26': 555, '2027-05-31': 780, '2027-06-18': 780, '2027-07-05': 780, '2027-09-06': 780, '2027-11-25': 780, '2027-11-26': 795 };
export const SHUT = ['2026-12-25', '2027-01-01', '2027-12-24'];
const NAMES = { '12-24': 'Christmas', '12-25': 'Christmas', '01-01': "New Year's Day" };
const OPEN = 1080, CLOSE = 1020;
const trades = (ymd) => { const w = wdOf(ymd); return w >= 1 && w <= 5 && !SHUT.includes(ymd); };
export function marketOf(nowS) {
  const e = etParts(num(nowS) || Date.now() / 1000), next = addDays(e.ymd, 1);
  if ((trades(e.ymd) && e.min < (HALTS[e.ymd] || CLOSE)) || (e.min >= OPEN && trades(next))) return { open: true, words: 'Market open' };
  let i = e.min < OPEN ? 0 : 1; while (i < 12 && !trades(addDays(e.ymd, i + 1))) i += 1;
  const eve = addDays(e.ymd, i), when = i === 0 ? 'at 6:00 PM' : `${WD3[wdOf(eve)]} 6:00 PM`;
  let hol = ''; for (let k = 0; k <= i + 1 && !hol; k += 1) { const d = addDays(e.ymd, k); if (SHUT.includes(d)) hol = NAMES[d.slice(5)] || 'the holiday'; }
  if (!hol && HALTS[e.ymd]) hol = 'the holiday';
  const why = hol ? `Closed for ${hol}` : i > 0 ? 'Closed for the weekend' : 'Closed for the daily break';
  return { open: false, words: `${why}. Reopens ${when}.` };
}

/** 18:00 ET sessions: the trading date a bar belongs to */
const SESS = new Map();                // one answer per bar: barsOf runs four times per draw
const sessOf = (t) => { let s = SESS.get(t); if (!s) { const e = etParts(t); s = e.min >= OPEN ? addDays(e.ymd, 1) : e.ymd; SESS.set(t, s); } return s; };
const openOf = (bars) => num(bars[0][4]) ?? bars[0][1];
export const FRESH_S = 80 * 60;       // the PC sends its bars about hourly (nqbars.js FRESH_S)
export function barsOf(m, file, nowS) {
  const now = num(nowS) || Date.now() / 1000, ok = (b) => num(b[0]) && num(b[1]) != null && b[0] <= now + 600;
  const pc = arr(obj(obj(m).nq).bars).filter(Array.isArray).map((b) => [b[0], b[4], b[2], b[3], b[1]]).filter(ok);
  const q = obj(obj(file).nq5), pub = arr(q.t).map((t, i) => [t, arr(q.c)[i], arr(q.h)[i], arr(q.l)[i], arr(q.o)[i]]).filter(ok);
  const a = pc.length > 1 && (!pub.length || pc[pc.length - 1][0] >= pub[pub.length - 1][0]) ? pc : pub, live = a === pc && pc.length > 1;
  if (a.length < 2) return { bars: [], t: null, last: null, live: false };
  const s = sessOf(a[a.length - 1][0]); let i = a.length - 1; while (i > 0 && sessOf(a[i - 1][0]) === s) i -= 1;
  const bars = a.slice(Math.min(i, Math.max(0, a.length - 78))), z = bars[bars.length - 1];
  return { bars, t: z[0] + 300, last: z[1], live: live && now - z[0] < FRESH_S };
}
export function priceOf(m, file, nowS) {
  const now = num(nowS) || Date.now() / 1000, b = barsOf(m, file, now), nq = obj(obj(m).nq), p = num(nq.price), pc = obj(obj(m).pc);
  const pt = p == null ? null : num(nq.lastT) && !num(pc.t) ? nq.lastT + 300 : num(pc.t);
  if (p != null && (b.last == null || (pt != null && pt >= b.t))) return { px: p, t: pt, live: pt != null && now - pt < 1800 };
  return b.last == null ? { px: p, t: pt, live: false } : { px: b.last, t: b.t, live: b.live };
}
export function offUntil(days, nowS) {
  const L = arr(days).map(String); let d = etParts(num(nowS) || Date.now() / 1000).ymd;
  if (!L.includes(d)) return '';
  while (L.includes(d)) d = addDays(d, 1);
  return dayWord(d);
}
export function pauseOf(m, state, nowS) {
  const today = etParts(num(nowS) || Date.now() / 1000).ymd, pc = obj(obj(m).pc), a = obj(obj(obj(m).ops).armed), s = obj(state), p = obj(s.pause);
  const lit = obj(s.lit).paused === true && today >= String(obj(s.lit).from);
  if (a.paused) return { label: String(a.paused).replace(/^(\w{3}) /, '$1, '), ka: a.ka === true, lit };
  if (pc.state === 'flat' || pc.state === 'trade') return null;            // the PC is talking and names no pause: it knows better
  return p.until && today >= p.from && today < p.until ? { label: dayWord(p.until), ka: p.keepalive === true, lit } : null;
}

/* ------------------------------------------------------------------ the picture */
const $ = (id) => document.getElementById(id);
const say = (e, s) => { if (e && e.textContent !== s) e.textContent = s; };
const fmt = (v, d) => v.toLocaleString('en-US', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
let geo = null, drawn = '';
/* top 30 px = the high's label; the glass edge at 80%; below it the reflection */
function layout(bars, W, H) {
  const lo = Math.min(...bars.map((b) => b[1])), hi = Math.max(...bars.map((b) => b[1])), T = 34, FLOOR = Math.round(H * 0.8), B = FLOOR - 34;
  const R = W - 22, n = bars.length - 1, x = (i) => i / n * R, y = (v) => T + (hi - v) / (hi - lo || 1) * (B - T);
  const top = Math.max(...bars.map((b) => num(b[2]) ?? b[1])), low = Math.min(...bars.map((b) => num(b[3]) ?? b[1]));   // the labels say the session's true high and low
  return { W, H, FLOOR, lo: low, hi: top, iHi: bars.findIndex((b) => (num(b[2]) ?? b[1]) === top), iLo: bars.findIndex((b) => (num(b[3]) ?? b[1]) === low), pts: bars.map((b, i) => [x(i), y(b[1])]), bars, R };
}
function trace(c, p) { c.beginPath(); p.forEach((q, i) => (i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1]))); }
function light(c, g, k) {
  const { pts, W, R } = g, h = pts[pts.length - 1];
  const along = (rgb, a0, a1) => { const l = c.createLinearGradient(0, 0, R, 0); l.addColorStop(0, `rgba(${rgb},${a0})`); l.addColorStop(0.55, `rgba(${rgb},${(a0 + a1) / 2})`); l.addColorStop(1, `rgba(${rgb},${a1})`); return l; };
  c.lineJoin = 'round'; c.lineCap = 'round';
  c.globalCompositeOperation = k.day ? 'source-over' : 'lighter';
  for (const [w, a, blur] of k.day ? [[5, 0.1, 14], [2, 0.3, 6]] : [[7, 0.07, 34], [3, 0.24, 16], [1.8, 0.5, 6]]) {
    c.save(); c.shadowColor = `rgba(${k.ice},${k.day ? 0.45 : 0.9})`; c.shadowBlur = blur * k.dpr; c.strokeStyle = along(k.ice, a * 0.35, a); c.lineWidth = w; trace(c, pts); c.stroke(); c.restore();
  }
  c.strokeStyle = along(k.core, k.day ? 0.55 : 0.4, 1); c.lineWidth = k.day ? 1.8 : 1.4; trace(c, pts); c.stroke();
  const r = c.createRadialGradient(h[0], h[1], 0, h[0], h[1], k.open ? 40 : 26);                   // where the light is now
  r.addColorStop(0, `rgba(${k.ice},${k.day ? 0.4 : k.open ? 0.75 : 0.5})`); r.addColorStop(1, `rgba(${k.ice},0)`);
  c.fillStyle = r; c.fillRect(h[0] - 40, h[1] - 40, Math.min(80, W - h[0] + 40), 80);
  c.fillStyle = `rgb(${k.core})`; c.beginPath(); c.arc(h[0], h[1], 3.2, 0, 7); c.fill();
  c.globalCompositeOperation = 'source-over';
}
function paint(cv, g, k) {
  const c = cv.getContext('2d'), { W, H, FLOOR, pts, R } = g;
  cv.width = Math.round(W * k.dpr); cv.height = Math.round(H * k.dpr); c.setTransform(k.dpr, 0, 0, k.dpr, 0, 0);
  /* the light falling from the line to the glass */
  const f = c.createLinearGradient(0, Math.min(...pts.map((p) => p[1])), 0, FLOOR);
  f.addColorStop(0, `rgba(${k.ice},${k.day ? 0.2 : 0.26})`); f.addColorStop(1, `rgba(${k.ice},0)`);
  trace(c, pts); c.lineTo(W, pts[pts.length - 1][1]); c.lineTo(W, FLOOR); c.lineTo(0, FLOOR); c.closePath(); c.fillStyle = f; c.fill();
  c.save(); c.globalCompositeOperation = 'destination-out'; const z = c.createLinearGradient(R - 6, 0, W, 0); z.addColorStop(0, 'rgba(0,0,0,0)'); z.addColorStop(1, 'rgba(0,0,0,1)'); c.fillStyle = z; c.fillRect(R - 6, 0, W - R + 6, H); c.restore();
  /* the reflection: the same light, upside down and pressed flat in the glass, fading away from the edge */
  const off = document.createElement('canvas'); off.width = Math.round(W); off.height = Math.round(H);   // the reflection is blurred anyway: 1x is enough, 9x less to blur
  const o = off.getContext('2d'); light(o, g, { ...k, dpr: 1, open: false });
  const D = H - FLOOR; c.save(); c.beginPath(); c.rect(0, FLOOR, W, D); c.clip(); c.globalAlpha = k.day ? 0.4 : 0.62;
  c.translate(0, FLOOR); c.scale(1, -D / FLOOR); c.translate(0, -FLOOR); c.drawImage(off, 0, 0, W, H); c.restore();
  c.save(); c.globalCompositeOperation = 'destination-out'; const m = c.createLinearGradient(0, FLOOR, 0, H); m.addColorStop(0, 'rgba(0,0,0,0)'); m.addColorStop(1, 'rgba(0,0,0,1)'); c.fillStyle = m; c.fillRect(0, FLOOR, W, D); c.restore();
  const e = c.createLinearGradient(0, 0, W, 0); e.addColorStop(0, `rgba(${k.ice},0)`); e.addColorStop(0.8, `rgba(${k.ice},${k.day ? 0.4 : 0.34})`); e.addColorStop(1, `rgba(${k.ice},0)`);
  c.fillStyle = e; c.fillRect(0, FLOOR, W, 1);
  light(c, g, k);
}
/* live only: a slow light that runs along the line (a moving box under the line's own shape: transform only) */
function flow(box, g, k) {
  const old = box.querySelector('.nl-flow'); if (old) old.remove();
  if (!k.open || k.still) return;
  const cv = document.createElement('canvas'), c = cv.getContext('2d'); cv.width = g.W * 2; cv.height = g.H * 2; c.scale(2, 2);
  c.lineWidth = 2.4; c.lineJoin = 'round'; c.strokeStyle = '#fff'; trace(c, g.pts); c.stroke();
  const d = document.createElement('i'), u = `url(${cv.toDataURL()})`; d.className = 'nl-flow'; d.setAttribute('aria-hidden', 'true');
  d.style.webkitMaskImage = u; d.style.maskImage = u; d.appendChild(document.createElement('b')); box.appendChild(d);
}
const axis = (b) => { const e = etParts(b[0]); return clock(e.min); };
function labels(g) {
  const at = (id, i, word, v, below) => { const e = $(id); if (!e) return; say(e, `${word} ${fmt(v)}`); const w = e.offsetWidth || 84, p = g.pts[i];
    e.style.transform = `translate(${Math.round(Math.max(16, Math.min(g.W - w - 16, p[0] - w / 2)))}px, ${Math.round(below ? p[1] + 9 : p[1] - 27)}px)`; };
  at('nlHi', g.iHi, 'High', g.hi, false); at('nlLo', g.iLo, 'Low', g.lo, true);
  const ny = g.bars.findIndex((b) => etParts(b[0]).min === 570), n = $('nlNy'); say($('nlA'), axis(g.bars[0])); say($('nlB'), axis([g.bars[g.bars.length - 1][0] + 300]));
  if (n) { const x = ny > 0 ? g.pts[ny][0] : -1, show = x > 96 && x < g.W - 130; n.hidden = !show; if (show) { say(n, '9:30 AM'); n.style.transform = `translateX(${Math.round(x - 26)}px)`; } }
}
/** draw the hero from the live model + the published file. Nothing to draw = the box says so, no fake line */
export function drawLine(m, file, nowS) {
  const box = $('nqLine'); if (!box) return;
  const S = barsOf(m, file, nowS), mk = marketOf(nowS), day = document.documentElement.getAttribute('data-scheme') === 'light';
  box.classList.toggle('is-empty', S.bars.length < 2);                    // before measuring: the empty box is only a strip
  const W = box.clientWidth, H = box.clientHeight;
  if (S.bars.length < 2 || !W) return;
  const open = mk.open && S.live, sig = [S.t, S.bars.length, S.last, W, H, day, open].join();
  if (sig === drawn) return; drawn = sig;
  let still = false; try { still = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
  const k = { day, open, still, dpr: Math.min(3, window.devicePixelRatio || 1), ice: day ? '0,118,178' : '75,175,241', core: day ? '0,83,138' : '226,245,255' };
  geo = layout(S.bars, W, H); paint($('twNq'), geo, k); labels(geo); flow(box, geo, k);
  const ch = S.last - openOf(S.bars);
  box.setAttribute('aria-label', `NQ from ${axis(S.bars[0])} to ${axis([S.t])}, ${dayWord(etParts(S.t - 300).ymd)}: ${fmt(S.last)}, ${ch < 0 ? 'down' : 'up'} ${fmt(Math.abs(ch))} points. High ${fmt(geo.hi)}, low ${fmt(geo.lo)}.`);
  if (!box.classList.contains('is-on')) {
    const O = window.OlyOnce, go = () => { if (!still && !(O && O.instant)) box.classList.add('is-drawing'); box.classList.add('is-on'); };
    (function wait(n) { if (n && document.documentElement.classList.contains('oly-intro-on')) setTimeout(() => wait(n - 1), 120); else go(); })(80);   // the tab's film first
  }
}
/** the words under the price: closed -> why and until when + the last bar's time; open -> the move and how old it is */
export function wordsOf(m, file, nowS) {
  const now = num(nowS) || Date.now() / 1000, mk = marketOf(now), S = barsOf(m, file, now), P = priceOf(m, file, now);
  if (P.px == null) return { main: mk.words, sub: 'No price yet', dir: '' };
  const e = P.t ? etParts(P.t) : null, base = S.bars.length ? openOf(S.bars) : null, ch = base == null || S.last == null ? null : P.px - base;
  const stamp = e ? `${e.ymd === etParts(now).ymd ? '' : dayWord(e.ymd) + ', '}${clock(e.min)}` : '';
  const mv = ch == null ? '' : `${ch < 0 ? '−' : '+'}${fmt(Math.abs(ch))} points`;
  return { main: mk.open && !P.live ? 'Market open. The PC is not sending prices.' : mk.words, sub: [mv ? mv + ' that session.' : '', stamp ? (mv ? stamp : `Last price ${stamp}`) : ''].filter(Boolean).join(' '), stamp, mv, dir: ch == null ? '' : ch < 0 ? 'dn' : 'up' };
}
/** touch or drag along the line: the price at that minute (the page still scrolls up and down) */
export function wireScrub() {
  const box = $('nqLine'), pin = $('nlPin'), out = $('nlRead'); if (!box || !pin || !out) return;
  const show = (i) => { const p = geo.pts[i], b = geo.bars[i], e = etParts(b[0]);
    pin.style.transform = `translateX(${p[0].toFixed(1)}px)`; pin.firstElementChild.style.transform = `translateY(${p[1].toFixed(1)}px)`;
    say(out, `${fmt(b[1], 2)} at ${clock(e.min)}`); const w = out.offsetWidth || 150; out.style.transform = `translateX(${Math.round(Math.max(16, Math.min(geo.W - w - 16, p[0] - w / 2)))}px)`; box.classList.add('is-read'); box._i = i; };
  const at = (ev) => { if (!geo) return; const r = box.getBoundingClientRect(); show(Math.max(0, Math.min(geo.pts.length - 1, Math.round((ev.clientX - r.left) / geo.R * (geo.pts.length - 1))))); };
  const end = () => box.classList.remove('is-read');
  box.addEventListener('pointerdown', at); box.addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse' || ev.buttons || ev.pressure) at(ev); });
  for (const n of ['pointerup', 'pointercancel', 'pointerleave', 'blur']) box.addEventListener(n, end);
  box.addEventListener('keydown', (ev) => { if (!geo || !/^Arrow(Left|Right)$/.test(ev.key)) return; ev.preventDefault(); const n = geo.pts.length - 1; show(Math.max(0, Math.min(n, (box._i == null ? n : box._i) + (ev.key === 'ArrowLeft' ? -1 : 1)))); });
}
