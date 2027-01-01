// WHAT HE MADE, ON THE GLASS (MAKE, 2027-01-01): every record of spec.js that is switched on stands on the October screen as a small panel, in the look of the other panels (make.css).
//   const D = createDraw({ store, feeds, frame, formula, say, answer, steps })      D.draw()      D.flash(id)      D.stop()
//     feeds    get(thing) -> Promise<{ big, small, rows: [{ t, s, href }], series: [numbers], up, at, from, why }>, peek(thing) -> the last kept one (feeds.js)
//     frame    mount(box, thing) -> { kill() }: the locked frame of kind 'page' (frame.js)          formula   run(formula, vars) -> number | null (formula.js)
//     say      one line to him          answer(thing, { quiet }) -> Promise<text>: kind 'ask' (quiet = nobody tapped, it was only too old)          steps(thing): kind 'steps' says its sentences
// A phone: one place, #octmade, before "Awaiting approval". A computer: (or where the page itself put #octmade: see homeR) #octmade under the to-do list (side 'l' and ''), #octmade-r above the add-ons (side 'r'); each scrolls inside itself.
// Nothing made = no place, no style sheet, no timer. Words go in with textContent only. A redraw touches only what changed: a running page is never loaded again,
// a field he types in keeps its words. Ticks: every second for a running timer, every minute for a clock or a countdown, only while he can see them.
// A timer's `left`: 0 or 1 while it runs (1 = this is the break), the ms that are left while it stands paused (ending in 1 = a paused break).          Test: node tests/test_p0101_make_draw.cjs
import { COLOURS, line, num, href } from './spec.js';

/* ------------------------------------------------------------------ days, numbers, words (the same sums for a tap and for his voice) */
const NY = 'America/New_York', fmtr = new Map(), F = (o, zone = NY, loc = 'en-US') => { const k = loc + zone + JSON.stringify(o); if (!fmtr.has(k)) fmtr.set(k, new Intl.DateTimeFormat(loc, { timeZone: zone, ...o })); return fmtr.get(k); };
export const dayNY = (t = Date.now()) => F({}, NY, 'en-CA').format(t);
const wall = (t) => { const p = {}; for (const x of F({ hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' }).formatToParts(t)) p[x.type] = +x.value; return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second); };
const nyMs = (day, time) => { const want = Date.parse(`${day}T${time || '00:00'}:00Z`); let t = want; for (let i = 0; i < 2; i++) t = want - (wall(t) - Math.floor(t / 1000) * 1000); return t; };
const shift = (day, n) => new Date(Date.parse(day + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10), dow = (day) => new Date(day + 'T12:00:00Z').getUTCDay();
const short = (day) => F({ month: 'short', day: 'numeric' }, 'UTC').format(new Date(day + 'T12:00:00Z'));
const clean = (n) => Math.round(n * 1e6) / 1e6, fmt = (n) => (Math.abs(n) >= 1e9 ? n.toExponential(2) : n.toLocaleString('en-US', { maximumFractionDigits: Math.abs(n) < 1 ? 4 : 2 }));
const unitOf = (n, u) => (/^[$\u20ac\u00a3\u00a5]$/.test(u) ? `${n < 0 ? '-' : ''}${u}${Number.isInteger(n) ? fmt(Math.abs(n)) : Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : u === '%' ? fmt(n) + '%' : fmt(n) + (u ? ' ' + u : ''));
const ago = (t, now = Date.now()) => { const m = Math.round((now - t) / 6e4); return m < 1 ? 'just now' : m < 60 ? `${m} min ago` : m < 2880 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`; };
/** what a counter shows now: today's, this week's (from Monday), or all of it */
export function countNow(t, today = dayNY()) { if (t.every === 'day') return t.days[today] || 0; if (t.every !== 'week') return t.n; let s = 0; for (let i = (dow(today) + 6) % 7; i >= 0; i--) s += t.days[shift(today, -i)] || 0; return clean(s); }
/** adds to a counter in place (a minus takes away, never under zero) */
export function countAdd(t, by, today = dayNY()) {
  if (!t.every) { t.n = clean(Math.max(Math.min(0, t.n), t.n + by)); return t; }
  let left = clean((t.days[today] || 0) + by); t.days[today] = Math.max(0, left); if (t.every === 'week') for (let i = 1; left < 0 && i <= (dow(today) + 6) % 7; i++) { const d = shift(today, -i); left = clean((t.days[d] || 0) + left); t.days[d] = Math.max(0, left); }
  t.n = countNow(t, today); return t;
}
/** days in a row it was done (the goal, or anything at all without one); today counts once it is done */
export function streak(t, today = dayNY()) { const done = (d) => (t.days[d] || 0) >= (t.goal || 1e-9); let n = done(today) ? 1 : 0, d = shift(today, -1); while (done(d)) { n++; d = shift(d, -1); } return n; }
/** where a timer stands: { s: 'run' | 'pause' | 'off', ms, of, rest } */
export function timerAt(t, now = Date.now()) { const s = t.ends ? 'run' : t.left >= 1000 ? 'pause' : 'off', rest = s !== 'off' && t.left % 1000 === 1, of = (rest ? t.rest || 1 : t.mins) * 6e4; return { s, rest, of, ms: s === 'run' ? Math.max(0, t.ends - now) : s === 'pause' ? t.left - (rest ? 1 : 0) : of }; }
/** 'start' (also goes on after a pause), 'pause', 'reset', in place */
export function timerDo(t, what, now = Date.now()) { const a = timerAt(t, now); if (what === 'start' && a.s !== 'run') { t.ends = now + a.ms; t.left = a.rest ? 1 : 0; } if (what === 'pause' && a.s === 'run') { t.left = Math.max(1, Math.round(a.ms / 1000)) * 1000 + (a.rest ? 1 : 0); t.ends = 0; } if (what === 'reset') t.ends = t.left = 0; return t; }
const mmss = (ms) => { const s = Math.ceil(ms / 1000), h = Math.floor(s / 3600), p = (x) => String(x).padStart(2, '0'); return h ? `${h}:${p(Math.floor(s % 3600 / 60))}:${p(s % 60)}` : `${Math.floor(s / 60)}:${p(s % 60)}`; };

export function createDraw({ store, feeds, frame, formula, say, answer, steps, W = window }) {
  const D = W.document, R = D.documentElement, $ = (id) => D.getElementById(id), phone = () => R.dataset.oct === 'p', tell = (t) => { if (say && t) say(t); }, calm = () => (W.OlyMotion ? !!W.OlyMotion.still : W.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }, svg = (t, a) => { const e = D.createElementNS('http://www.w3.org/2000/svg', t); for (const k in a) e.setAttribute(k, a[k]); return e; };
  const put = (e, x) => { x = x == null ? '' : String(x); if (e.textContent !== x) e.textContent = x; return e; }, mine = (e, x) => { put(e, x); e.toggleAttribute('data-usd', false); if (/\$\s?-?\d/.test(e.textContent)) e.dataset.usd = '1'; return e; };          // his own money: hidden with the rest of it
  const show = (e, v) => { if (e.hidden === !!v) e.hidden = !v; return e; }, big = (e, x, own) => { (own ? mine : put)(e, x); const n = e.textContent.length; e.style.setProperty('--n', Math.max(3, n)); e.toggleAttribute('data-w', n > 9 && /[a-z]{3}/i.test(e.textContent)); return e; };
  const btn = (c, x, fn, name) => { const b = el('button', c); b.type = 'button'; b.append(el('span', '', x)); if (name) b.setAttribute('aria-label', name); b.addEventListener('click', fn); return b; }, word = (b, x) => put(b.firstChild, x);
  const V = new Map(), made = new Set(), seen = new Set(); let booted = false, ready = false, over = false, openV = null, ac = null, tickT = 0, ringT = 0, slowT = 0;

  /** one change to one panel; small = a tap (kept, never in the way of "undo that") */
  function edit(id, what, fn, small) { const r = store.change(what, (d) => { const t = d.things.find((x) => x.id === id); return t ? fn(t, d) : 'That panel is gone.'; }, small ? { small: true } : {}); if (r && !r.ok && !small) tell(r.why); return r; }

  /* ------------------------------------------------------------------ a small picture of numbers: one line or bars; the last one stands big, the highest and the lowest are named in it */
  function plot(own) {
    const box = el('div', 'mk-plot'), head = el('p', 'mk-hero'), val = el('b', 'mk-big'), when = el('small'), ar = el('div', 'mk-ar'), s = svg('svg', { viewBox: '0 0 100 100', preserveAspectRatio: 'none', 'aria-hidden': 'true' }), cur = el('i', 'mk-cur'), dot = el('i', 'mk-dot'), hi = el('small', 'mk-hi'), lo = el('small', 'mk-lo'), foot = el('p', 'mk-ft'), a = el('small'), z = el('small');
    head.append(val, when); ar.append(s, cur, dot, hi, lo); foot.append(a, z); box.append(head, ar, foot); cur.hidden = true; ar.setAttribute('role', 'img'); let P = [], X = [], Y = [], U = '';
    const tip = (i) => { const on = i >= 0 && i < P.length, p = P[on ? i : P.length - 1]; if (!p) return; big(val, unitOf(p[1], U), own); put(when, p[0] ? (p[0] === dayNY() ? 'today' : short(p[0])) : ''); show(cur, on); const k = on ? i : P.length - 1; cur.style.left = dot.style.left = X[k] + '%'; dot.style.top = Y[k] + '%'; };
    const near = (e) => { const r = ar.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 100; let b = 0; X.forEach((v, i) => { if (Math.abs(v - x) < Math.abs(X[b] - x)) b = i; }); tip(b); };
    ar.addEventListener('pointermove', near); ar.addEventListener('pointerdown', near); for (const n of ['pointerleave', 'pointercancel']) ar.addEventListener(n, () => tip(-1));
    return { box, head, set(points, style, unit) {
      P = style === 'bar' ? points.slice(-31) : points; U = unit || ''; show(box, P.length); if (!P.length) return; const v = P.map((p) => p[1]), bar = style === 'bar', top0 = Math.max(...v), low0 = Math.min(...v), T = bar ? Math.max(0, top0) : top0, B = bar ? Math.min(0, low0) : low0, span = T - B || 1, n = P.length;
      X = v.map((_, i) => (bar ? (i + .5) / n * 100 : n === 1 ? 50 : i / (n - 1) * 100)); Y = v.map((y) => (T === B ? 50 : 100 - (y - B) / span * 100)); s.textContent = ''; box.dataset.style = bar ? 'bar' : 'line';
      if (bar) { const z0 = 100 - (0 - B) / span * 100, w = 100 / n * .76; X.forEach((x, i) => s.append(svg('rect', { x: x - w / 2, width: w, y: Math.min(z0, Y[i]), height: Math.max(1.5, Math.abs(z0 - Y[i])), class: i === n - 1 ? 'mk-on' : '' }))); } else { const d = X.map((x, i) => `${i ? 'L' : 'M'}${x.toFixed(2)} ${Y[i].toFixed(2)}`).join(''); s.append(svg('path', { d: `${d}L${X[n - 1]} 112L${X[0]} 112Z`, class: 'mk-fill' }), svg('path', { d, class: 'mk-ln', 'vector-effect': 'non-scaling-stroke' })); }
      const at = (e, i, t) => { (own ? mine : put)(e, t); e.style.left = X[i] + '%'; e.style.top = Y[i] + '%'; e.dataset.a = X[i] < 20 ? 'l' : X[i] > 80 ? 'r' : ''; }, iH = v.indexOf(top0), iL = v.indexOf(low0); at(hi, iH, fmt(top0)); at(lo, iL, fmt(low0)); show(hi, top0 !== low0); show(lo, top0 !== low0); show(dot, !bar);
      const dates = !!P[0][0]; show(foot, dates && n > 1); if (dates) { (own ? mine : put)(a, `${short(P[0][0])}: ${unitOf(v[0], /^.?$/.test(U) ? U : '')}`); put(z, short(P[n - 1][0])); } tip(-1);
      ar.setAttribute('aria-label', `${n} numbers. First ${unitOf(v[0], U)}, last ${unitOf(v[n - 1], U)}, lowest ${unitOf(low0, U)}, highest ${unitOf(top0, U)}.`);
    } };
  }
  const field = (c, name, more) => { const i = el('input', c); i.type = 'text'; i.autocomplete = 'off'; i.setAttribute('aria-label', name); Object.assign(i, more || {}); return i; };
  const row = (input, text, go) => { const f = el('form', 'mk-add'), b = el('button', 'pl'); b.append(el('span', '', text)); f.noValidate = true; f.append(input, b); f.addEventListener('submit', (e) => { e.preventDefault(); go(input.value.trim()); }); return f; };

  /* ------------------------------------------------------------------ the kinds: each fills v.body once, set(thing) writes what changed, tick() the time; live = ms to the next tick it needs (0 = none) */
  const KIND = {
    counter(v) {
      const tap = btn('mk-tap', '', () => add(1)), b = el('b', 'mk-big'), u = el('small'), less = btn('pl mk-k', '\u2212', () => add(-1)), more = btn('pl mk-k mk-p', '+', () => add(1)), goal = el('div', 'mk-goal'), fill = el('i'), days = el('div', 'mk-days'), run = el('p', 'mk-s'); tap.textContent = ''; tap.append(b, u); goal.append(fill); goal.setAttribute('role', 'progressbar'); goal.setAttribute('aria-valuemin', '0'); days.setAttribute('role', 'img');
      const bars = []; for (let i = 0; i < 7; i++) { const s = el('span'), f = el('i'), n = el('em'); s.append(f, n); days.append(s); bars.push([s, f, n]); } const c = el('div', 'mk-cn'); c.append(tap, less, more); v.body.append(c, goal, days, run);
      const add = (way) => edit(v.t.id, `Counted in ${v.t.title}`, (t) => { countAdd(t, way * t.step); }, true);
      return { set(t) {
        const today = dayNY(), n = countNow(t, today), cash = /^[$\u20ac\u00a3]$/.test(t.unit); big(b, cash ? unitOf(n, t.unit) : fmt(n), true); put(u, [t.goal ? `/ ${cash ? unitOf(t.goal, t.unit) : fmt(t.goal)}` : '', cash ? '' : t.unit].filter(Boolean).join(' ') || (t.every === 'day' ? 'today' : t.every === 'week' ? 'this week' : '')); if (cash && t.goal) u.dataset.usd = '1';
        word(more, t.step === 1 ? '+' : `+${fmt(t.step)}`); tap.setAttribute('aria-label', `${t.title}: ${b.textContent} ${u.textContent}. Add ${fmt(t.step)}`); less.setAttribute('aria-label', `Take ${fmt(t.step)} away`); more.setAttribute('aria-label', `Add ${fmt(t.step)}`);
        show(goal, t.goal); if (t.goal) { fill.style.width = Math.min(100, Math.max(0, n / t.goal * 100)) + '%'; goal.dataset.ok = n >= t.goal ? '1' : '0'; goal.setAttribute('aria-valuemax', t.goal); goal.setAttribute('aria-valuenow', n); goal.setAttribute('aria-label', `${t.title}, the goal`); }
        show(days, t.every === 'day'); show(run, t.every === 'day'); if (t.every !== 'day') return; const L = bars.map((_, i) => shift(today, i - 6)), N = L.map((d) => t.days[d] || 0), top = Math.max(t.goal, ...N, 1e-9);
        bars.forEach(([s, f, e], i) => { f.style.setProperty('--h', N[i] / top); s.dataset.ok = N[i] > 0 && N[i] >= t.goal ? '1' : '0'; s.dataset.now = i === 6 ? '1' : '0'; put(e, 'SMTWTFS'[dow(L[i])]); }); days.setAttribute('aria-label', `The last 7 days: ${N.map(fmt).join(', ')}`); const k = streak(t, today); put(run, k ? `${k} ${k === 1 ? 'day' : 'days'} in a row` : 'No streak yet');
      } };
    },
    list(v) {
      const ul = el('ul', 'mk-ul'), none = el('p', 'mk-s', 'Nothing on it yet.'), inp = field('', 'Add to the list', { placeholder: 'Add...', maxLength: 140, enterKeyHint: 'done' }), clr = btn('pl mk-clr', 'Clear done', () => edit(v.t.id, `Cleared what was done in ${v.t.title}`, (t) => { t.items = t.items.filter((x) => !x.done); }));
      const f = row(inp, 'Add', (x) => { const w = line(x, 140); if (!w) { inp.focus(); return; } const r = edit(v.t.id, `Added ${w} to ${v.t.title}`, (t) => { if (t.items.length >= 60) return 'That list is full. Clear what is done first.'; t.items.push({ t: w, done: false }); }); if (r.ok) { inp.value = ''; ul.scrollTop = ul.scrollHeight; } }); v.body.append(none, ul, f, clr);
      return { set(t) {
        const at = [...ul.children].findIndex((li) => li.contains(D.activeElement)); show(none, !t.items.length); show(ul, t.items.length); show(clr, t.items.some((x) => x.done)); while (ul.children.length > t.items.length) ul.lastChild.remove();
        t.items.forEach((x, i) => { let li = ul.children[i]; if (!li) { li = el('li'); const b = btn('mk-it', '', () => tick(+li.dataset.i)); b.prepend(el('i')); b.setAttribute('role', 'checkbox'); li.append(b); ul.append(li); } li.dataset.i = i; const b = li.firstChild; mine(b.lastChild, x.t); b.setAttribute('aria-checked', x.done ? 'true' : 'false'); }); if (at >= 0 && ul.children[at]) ul.children[at].firstChild.focus({ preventScroll: true });
      } };
      function tick(i) { const x = v.t.items[i]; if (x) edit(v.t.id, `Ticked ${x.t}`, (t) => { const y = t.items[i] && t.items[i].t === x.t ? t.items[i] : t.items.find((z) => z.t === x.t); if (!y) return false; y.done = !x.done; }, true); }
    },
    note(v) { const p = el('p', 'mk-note'); v.body.append(p); return { set(t) { mine(p, t.text); } }; },
    timer(v) {
      const C = 2 * Math.PI * 44, dial = el('div', 'mk-dial'), s = svg('svg', { viewBox: '0 0 100 100', 'aria-hidden': 'true' }), ring = svg('circle', { cx: 50, cy: 50, r: 44, class: 'mk-on', 'stroke-dasharray': C.toFixed(2) }), b = el('b'), w = el('small'), act = el('div', 'mk-act'), go = btn('pl mk-go', 'Start', () => { prime(); edit(v.t.id, `${v.t.title}`, (t) => { timerDo(t, timerAt(t).s === 'run' ? 'pause' : 'start'); }, true); }), no = btn('pl', 'Reset', () => edit(v.t.id, `Reset ${v.t.title}`, (t) => { timerDo(t, 'reset'); }, true));
      s.append(svg('circle', { cx: 50, cy: 50, r: 44 }), ring); dial.append(s, b, w); dial.setAttribute('role', 'timer'); act.append(go, no); v.body.append(dial, act);
      const tick = () => { const a = timerAt(v.t); put(b, mmss(a.ms)); b.dataset.l = b.textContent.length > 5 ? '1' : '0'; ring.setAttribute('stroke-dashoffset', (C * (1 - Math.min(1, a.ms / a.of))).toFixed(1)); };
      return { tick, live: () => (v.t.ends ? 1000 : 0), set(t) { const a = timerAt(t); v.node.dataset.s = a.s; v.node.dataset.rest = a.rest ? '1' : '0'; put(w, a.rest ? 'break' : a.s === 'pause' ? 'paused' : t.rest && a.s === 'off' ? `+${fmt(t.rest)} rest` : ''); show(w, w.textContent); word(go, a.s === 'run' ? 'Pause' : a.s === 'pause' ? 'Go on' : 'Start'); show(no, a.s !== 'off'); tick(); } };
    },
    countdown(v) {
      const c = el('div', 'mk-cells'), one = el('b', 'mk-big'), p = el('p', 'mk-s'), K = ['days', 'hours', 'min'].map((n) => { const s = el('span'), b = el('b'), e = el('small', '', n); s.append(b, e); c.append(s); return [s, b, e]; }); v.body.append(c, one, p);
      const cells = (d, h, m) => { show(c, true); show(one, false); [d, h, m].forEach((x, i) => { show(K[i][0], x != null); if (x != null) { put(K[i][1], fmt(x)); put(K[i][2], x === 1 ? ['day', 'hour', 'min'][i] : ['days', 'hours', 'min'][i]); } }); }, text = (x) => { show(c, false); show(one, true); big(one, x); };
      const tick = () => { const t = v.t, off = Math.round((Date.parse(t.day) - Date.parse(dayNY())) / 864e5), ms = t.time ? nyMs(t.day, t.time) - Date.now() : 0; v.node.dataset.s = off < 0 || (t.time && ms <= 0) ? 'past' : ''; if (off < 0) text(off === -1 ? 'Yesterday' : `${fmt(-off)} days ago`); else if (!t.time) { if (off) cells(off); else text('Today'); } else if (ms <= 0) text('Now'); else { const m = Math.ceil(ms / 6e4), d = Math.floor(m / 1440); cells(d || null, Math.floor(m % 1440 / 60), m % 60); } };
      return { tick, live: () => (v.t.time && v.t.day >= dayNY() ? 60000 : 0), set(t) { const d = new Date(t.day + 'T12:00:00Z'), y = t.day.slice(0, 4) !== dayNY().slice(0, 4); put(p, F({ weekday: 'short', month: 'short', day: 'numeric', ...(y ? { year: 'numeric' } : {}) }, 'UTC').format(d) + (t.time ? `, ${+t.time.slice(0, 2) % 12 || 12}:${t.time.slice(3)} ${+t.time.slice(0, 2) < 12 ? 'AM' : 'PM'}` : '')); tick(); } };
    },
    clock(v) {
      const b = el('b', 'mk-big'), p = el('p', 'mk-s'); v.body.append(b, p); const tick = () => { const now = Date.now(); big(b, F({ hour: 'numeric', minute: '2-digit' }, v.t.zone).format(now)); put(p, `${v.t.place === v.t.title ? '' : v.t.place + ', '}${F({ weekday: 'long', month: 'short', day: 'numeric' }, v.t.zone).format(now)}`); };
      return { tick, live: () => 60000, set: tick };
    },
    chart(v) {
      const P = plot(true), none = el('p', 'mk-s', 'Nothing logged yet.'), inp = field('', "Today's number", { placeholder: 'Today...', inputMode: 'decimal', maxLength: 16, enterKeyHint: 'done' });
      const f = row(inp, 'Log', (x) => { const n = num(x.replace(/^[$\u20ac\u00a3]/, ''), NaN); if (!Number.isFinite(n)) { if (x) tell('I need a number there.'); inp.focus(); return; } const r = edit(v.t.id, `Logged ${fmt(n)} in ${v.t.title}`, (t) => { const d = dayNY(), p = t.points.find((q) => q[0] === d); if (p) p[1] = n; else t.points.push([d, n]); }); if (r.ok) { inp.value = ''; inp.blur(); } }); v.body.append(none, P.box, f);
      return { set(t) { show(none, !t.points.length); P.set(t.points, t.style, t.unit); } };
    },
    link(v) {
      const c = el('div', 'mk-act mk-links'); v.body.append(c); return { set(t) { c.textContent = ''; for (const l of t.links) { const h = href(l.href); if (!h) continue; const a = el('a', 'pl'); a.append(el('span', '', l.label)); a.href = h; if (/^https:/i.test(h)) { a.target = '_blank'; a.rel = 'noopener noreferrer'; } c.append(a); } } };
    },
    feed(v) {
      const b = el('b', 'mk-big'), p = el('p', 'mk-s'), P = plot(false), ul = el('ul', 'mk-rows'), why = el('p', 'mk-s mk-why'), from = el('small', 'mk-from'); v.body.append(b, p, P.box, ul, why, from); let last = null, asked = 0, key = '', turn = 0;
      const paint = () => {
        const x = last || {}, sh = v.t.show, L = sh === 'list' && Array.isArray(x.rows) ? x.rows.slice(0, 12) : [], S = sh === 'chart' && Array.isArray(x.series) ? x.series.filter(Number.isFinite) : [], empty = !x.big && !L.length && !S.length; show(b, x.big && !L.length); big(b, x.big); v.node.dataset.up = x.up === true ? '1' : x.up === false ? '0' : ''; show(p, x.small && !L.length); put(p, x.small);
        P.set(S.map((n) => ['', n]), 'line', ''); show(P.head, false); show(ul, L.length); ul.textContent = ''; for (const r of L) { const h = r && /^https:/i.test(r.href || '') ? href(r.href) : '', a = el(h ? 'a' : 'span', 'mk-r'); if (h) { a.href = h; a.target = '_blank'; a.rel = 'noopener noreferrer'; } a.append(el('u', '', line(r && r.t, 200))); if (r && r.s) a.append(el('small', '', line(r.s, 80))); const li = el('li'); li.append(a); ul.append(li); }
        const old = x.at && Date.now() - x.at > 18e5 && !/ ago\b/.test(x.why || ''); show(why, x.why || (empty && asked)); put(why, x.why || (asked === 1 ? 'Looking it up...' : 'Nothing came back. I try again by myself.')); show(from, !empty && (x.from || old)); put(from, [x.from, old ? ago(x.at) : ''].filter(Boolean).join(', '));
      };
      const fetchNow = async (force) => { if (!feeds || (!force && Date.now() - asked < 3e5)) return; const me = ++turn; asked = last ? Date.now() : 1; paint(); let r = null; try { r = await feeds.get(v.t); } catch (e) { r = null; } if (me !== turn || over) return; asked = Date.now(); if (r && (r.big || (r.rows && r.rows.length) || (r.series && r.series.length))) last = r; else if (last) last = { ...last, why: (r && r.why) || '' }; else last = r || null; paint(); edge(); };
      return { slow: () => { paint(); fetchNow(); }, set(t) { const k = `${t.src}|${t.of}`; if (k !== key) { key = k; last = null; asked = 0; try { last = (feeds && feeds.peek && feeds.peek(t)) || null; } catch (e) { last = null; } fetchNow(true); } else fetchNow(); paint(); } };
    },
    ask(v) {
      const q = el('p', 'mk-q'), a = el('div', 'mk-note mk-said'), foot = el('div', 'mk-af'), age = el('small'), go = btn('pl', 'Ask', () => ask()); foot.append(age, go); v.body.append(q, a, foot); let busy = false, tried = 0; a.addEventListener('click', () => ask());
      const paint = () => { const t = v.t, own = !t.q.toLowerCase().startsWith(t.title.toLowerCase()); show(q, own); put(q, t.q); if (!own) put(v.name, t.q);          // no name of its own: the whole question stands at the top
        mine(a, t.last || (busy ? '' : 'Not asked yet.')); a.toggleAttribute('data-none', !t.last); put(age, busy ? 'Asking...' : t.lastAt && t.last ? ago(t.lastAt) : ''); go.setAttribute('aria-label', `Ask: ${t.q}`); go.disabled = busy || !answer; };
      async function ask(quiet) { if (busy || !answer) return; busy = true; tried = Date.now(); paint(); let r = ''; try { r = await answer(v.t, { quiet: !!quiet }); } catch (e) { r = ''; } busy = false; if (over) return; const w = typeof r === 'string' ? r.trim() : ''; if (w) edit(v.t.id, `Asked ${v.t.title}`, (t) => { t.last = w; t.lastAt = Date.now(); }, true); else if (!quiet) tell('I have no answer to that right now. What stood there stays.'); paint(); edge(); }
      const stale = () => { paint(); if ((v.t.lastAt || Date.now() - v.t.at > 6e4) && Date.now() - v.t.lastAt > v.t.hours * 36e5 && Date.now() - tried > 36e5 && !D.hidden) ask(true); };          // one made a moment ago is asked by whoever made it
      return { slow: stale, set: stale };
    },
    calc(v) {
      const c = el('div', 'mk-calc'), o = el('dl', 'mk-out'); v.body.append(c, o); let key = '', I = [], O = []; const sum = () => { const x = {}; for (const [id, i] of I) x[id] = num(i.value.replace(/^[$\u20ac\u00a3]|%$/g, ''), i.value.trim() ? NaN : 0); v.t.out.forEach((r, k) => { let n = null; try { n = formula ? formula.run(r.formula, x) : null; } catch (e) { n = null; } const ok = typeof n === 'number' && Number.isFinite(n); mine(O[k], ok ? unitOf(n, r.unit) : '--'); }); };
      const keep = () => edit(v.t.id, `Numbers in ${v.t.title}`, (t) => { for (const [id, i] of I) { const f = t.fields.find((z) => z.id === id), n = num(i.value.replace(/^[$\u20ac\u00a3]|%$/g, ''), NaN); if (f && Number.isFinite(n)) f.value = n; } }, true);
      return { set(t) {
        const k = JSON.stringify([t.fields.map((f) => [f.id, f.label]), t.out]); if (k !== key) { key = k; c.textContent = o.textContent = ''; I = t.fields.map((f) => { const l = el('label'), i = field('', f.label, { inputMode: 'decimal', maxLength: 16 }); l.append(el('span', '', f.label), i); i.addEventListener('input', sum); i.addEventListener('change', keep); i.addEventListener('keydown', (e) => { if (e.key === 'Enter') i.blur(); }); c.append(l); return [f.id, i]; }); O = t.out.map((r) => { const d = el('div'), x = el('dd'); d.append(el('dt', '', r.label || 'Result'), x); o.append(d); return x; }); }
        t.fields.forEach((f, n) => { const i = I[n][1]; if (D.activeElement !== i) i.value = String(f.value); }); sum();
      } };
    },
    pick(v) {
      const b = el('b', 'mk-big mk-pk'), p = el('p', 'mk-s'), act = el('div', 'mk-act'), go = btn('pl mk-go', 'Pick', () => roll()); b.setAttribute('role', 'status'); act.append(go); v.body.append(b, p, act); let T = 0;
      function roll() { if (T) return; const O = v.t.options, win = O[Math.floor(Math.random() * O.length)], done = () => { T = 0; edit(v.t.id, `Picked ${win}`, (t) => { t.last = win; }, true); put(b, win); go.disabled = false; }; if (calm()) { done(); return; } let n = 0; go.disabled = true; b.setAttribute('aria-live', 'off'); const step = () => { if (++n > 9) { b.removeAttribute('aria-live'); done(); return; } put(b, O[(O.indexOf(win) + 9 - n + O.length * 9) % O.length]); T = W.setTimeout(step, 50 + n * 9); }; T = W.setTimeout(step, 0); }
      return { kill: () => W.clearTimeout(T), set(t) { if (!T) put(b, t.last || ''); show(b, t.last || T); word(go, t.last ? 'Pick again' : 'Pick'); put(p, `one of ${t.options.length}`); if (!t.last) put(p, t.options.join(', ')); } };
    },
    steps(v) { const act = el('div', 'mk-act'), go = btn('pl mk-go', 'Go', () => { if (!steps) return; go.disabled = true; W.setTimeout(() => { go.disabled = false; }, 1200); try { steps(v.t); } catch (e) { tell('That did not start. Say it to me instead.'); } }), ol = el('ol', 'mk-s mk-ol'); act.append(go); v.body.append(ol, act); return { set(t) { ol.textContent = ''; for (const s of t.steps) ol.append(el('li', '', s)); go.setAttribute('aria-label', `Go: ${t.title}`); } }; },
    page(v) {
      const box = el('div', 'mk-box'), bar = el('div', 'mk-bar'), name = el('span'), hold = el('div', 'mk-hold'), full = btn('pl', 'Full screen', () => { if (big1) small(); else large(); }); let html = null, run = null, big1 = false; bar.append(name, full); box.append(hold, bar); v.body.append(box);
      const esc = (e) => { if (e.key === 'Escape') small(); }, large = () => { big1 = true; box.classList.add('mk-full'); try { box.popover = 'manual'; box.showPopover(); } catch (e) { box.removeAttribute('popover'); R.setAttribute('data-mkfull', ''); } word(full, 'Close'); addEventListener('keydown', esc); full.focus({ preventScroll: true }); }, small = () => { if (!big1) return; big1 = false; box.classList.remove('mk-full'); R.removeAttribute('data-mkfull'); try { if (box.popover) box.hidePopover(); } catch (e) { /* it was not open */ } box.removeAttribute('popover'); word(full, 'Full screen'); removeEventListener('keydown', esc); };
      const kill = () => { try { if (run && run.kill) run.kill(); } catch (e) { /* gone already */ } run = null; hold.textContent = ''; };
      const start = () => { kill(); try { run = frame.mount(hold, v.t); } catch (e) { run = null; hold.append(el('p', 'mk-s', 'This page did not start.')); } };
      return { kill() { small(); kill(); }, again: start, set(t) { put(name, t.about || t.title); if (t.html !== html) { html = t.html; start(); } } };
    },
  };

  /* ------------------------------------------------------------------ one panel: its frame, its name, the three dots */
  const mix = (hex, k) => { const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)); return c.map((x) => Math.round(k < 0 ? x * (1 + k) : x + (255 - x) * k)); }, hx = (c) => '#' + c.map((x) => x.toString(16).padStart(2, '0')).join('');
  function paintColour(n, name) { const h = name && COLOURS[name]; if (n.dataset.colour === (name || '')) return; n.dataset.colour = name || ''; const set = { '--c': h, '--cr': h && mix(h, 0).join(', '), '--c2': h && hx(mix(h, -.25)), '--c3': h && hx(mix(h, .3)), '--ct': h && hx(mix(h, .25)), '--bd': h && `rgba(${mix(h, -.2).join(', ')}, .62)`, '--ln': h && hx(mix(h, -.55)) }; for (const k in set) if (h) n.style.setProperty(k, set[k]); else n.style.removeProperty(k); }
  function make(t) {
    const node = el('section', 'pn mkp'), h = el('h2'), name = el('span'), dots = el('button', 'mk-dots'), body = el('div', 'mk-b'); node.dataset.kind = t.kind; node.dataset.id = t.id; h.append(name); dots.type = 'button'; dots.append(el('i')); node.append(h, dots, body, Object.assign(el('i', 'k2'), { ariaHidden: 'true' }));
    const v = { node, body, name, dots, kind: t.kind, t, sig: '', menu: null }; v.part = KIND[t.kind](v); dots.addEventListener('click', () => (v.menu ? shut() : openMenu(v))); dots.setAttribute('aria-expanded', 'false'); node.addEventListener('animationend', (e) => { if (e.target === node) node.classList.remove('mk-new', 'mk-lit'); }); return v;
  }
  const gone = (v) => { if (openV === v) shut(); try { if (v.part.kill) v.part.kill(); } catch (e) { /* gone */ } v.node.remove(); };
  // the page may bring #octmade itself, in its right column (SCREEN, 01-01): then that is his right side and where a new panel goes, and the left gets a place of its own
  const homeR = () => { const h = $('octmade'); return !phone() && !!h && !!h.closest('.co.r'); }, idOf = (side) => (phone() || (side === 'r') === homeR() ? 'octmade' : side === 'r' ? 'octmade-r' : 'octmade-l'), HOSTS = () => ['octmade', 'octmade-l', 'octmade-r'].map($).filter(Boolean);
  const place = (t) => (phone() ? 'l' : t.side === 'r' || t.side === 'l' ? t.side : homeR() ? 'r' : 'l'), always = (t) => t.kind === 'page' || (t.kind === 'feed' && t.show === 'list') || (phone() && /^(?:list|chart|calc)$/.test(t.kind)) || (t.kind === 'note' && t.text.length > 90) || (t.kind === 'ask' && (t.last || '').length > 90) || (t.kind === 'link' && t.links.length > 3 && phone());
  function shut(back) { const v = openV; if (!v) return; openV = null; v.menu.remove(); v.menu = null; v.node.classList.remove('mk-open'); v.dots.setAttribute('aria-expanded', 'false'); if (back) v.dots.focus({ preventScroll: true }); edge(); }
  function openMenu(v) {
    shut(); const t = v.t, L = store.doc().things.filter((x) => x.on && place(x) === place(t)), i = L.findIndex((x) => x.id === t.id), m = el('div', 'mk-menu'), say1 = `Say "undo that" and it is back.`; openV = v; v.menu = m; v.node.classList.add('mk-open'); v.dots.setAttribute('aria-expanded', 'true'); m.setAttribute('role', 'group'); m.setAttribute('aria-label', `${t.title}: change this panel`);
    const go = (text, what, fn, after) => m.append(btn('mk-mi', text, () => { shut(true); const r = edit(t.id, what, fn); if (r && r.ok && after) tell(after); }));
    const move = (by) => (x, d) => { const P = d.things.filter((y) => y.on && place(y) === place(x)), o = P[P.indexOf(x) + by]; if (!o) return 'It stands at the end already.'; const a = d.things.indexOf(x), b = d.things.indexOf(o); d.things[a] = o; d.things[b] = x; };
    if (i > 0) go('Move up', `Moved ${t.title}`, move(-1)); if (i >= 0 && i < L.length - 1) go('Move down', `Moved ${t.title}`, move(1)); if (!always(t) && (t.wide || !v.node.hasAttribute('data-row'))) go(t.wide ? 'Narrower' : 'Wider', `Made ${t.title} ${t.wide ? 'narrower' : 'wider'}`, (x) => { x.wide = !t.wide; });
    if (!phone()) go('Other side', `Moved ${t.title} to the other side`, (x) => { x.side = place(x) === 'r' ? 'l' : 'r'; }); go('Hide', `Hid ${t.title}`, (x) => { x.on = false; }, `${t.title} is hidden. ${say1}`); go('Remove', `Removed ${t.title}`, (x, d) => { d.things.splice(d.things.indexOf(x), 1); }, `${t.title} is gone. ${say1}`); m.lastChild.classList.add('r');
    v.body.before(m); m.firstChild.focus({ preventScroll: true }); if (!phone()) v.node.scrollIntoView({ block: 'nearest' }); edge();
  }

  /* ------------------------------------------------------------------ the places */
  let css = false; function style() { if (css) return; css = true; const l = el('link'); l.rel = 'stylesheet'; l.href = new URL('./make.css?v=1', import.meta.url).href; const on = () => { ready = true; if (over) return; for (const h of HOSTS()) if (panels(h).length) { h.hidden = false; news(h); }; edge(); }; l.addEventListener('load', on); l.addEventListener('error', on); D.head.append(l); }
  const eye = W.IntersectionObserver ? new W.IntersectionObserver((E) => { for (const e of E) if (e.isIntersecting) seen.add(e.target); else seen.delete(e.target); beat(true); }) : null;
  const room = W.ResizeObserver ? new W.ResizeObserver(edge) : null;
  function host(side) {
    const id = idOf(side); let h = $(id); const oct = $('oct'); if (!h) { const at = oct && oct.querySelector(phone() ? '.ap' : side === 'r' ? '.co.r > .ad' : '.co.l'); if (!at) return null; h = el('div'); h.id = id; h.setAttribute('role', 'region'); h.setAttribute('aria-label', side === 'r' ? 'Your own panels, right side' : 'Your own panels'); h.hidden = true; made.add(h); if (at.matches('.co')) at.append(h); else at.before(h); }
    if (!h.classList.contains('mkh')) { h.classList.add('mkh'); h.addEventListener('scroll', edge, { passive: true }); if (room) room.observe(h); if (eye) eye.observe(h); else seen.add(h); } if (h.parentNode.classList.contains('co')) h.parentNode.classList.add('mk-has'); return h;
  }
  function news(h) { const f = !phone() && h.closest('.co.r') && $('oct').querySelector('.fl'), n = f && f.querySelector('.now'); if (n && n.offsetTop + n.offsetHeight > f.scrollTop + f.clientHeight + f.offsetTop) f.scrollTop = n.offsetTop - f.offsetTop - 34; }          // the news panel gave room: what is next stays in sight
  function empty(side) { const h = phone() && side === 'r' ? null : $(idOf(side)); if (!h) return;          // a phone has one place: its left is all of it
    h.parentNode.classList.remove('mk-has'); h.hidden = true; if (room) room.unobserve(h); if (eye) eye.unobserve(h); seen.delete(h); h.classList.remove('mkh'); if (nextOf.has(h)) { nextOf.get(h).remove(); nextOf.delete(h); } h.removeEventListener('scroll', edge); if (made.delete(h)) h.remove(); }
  /** a full place on a computer says how many panels stand further down; a click goes there */
  let edgeF = 0; const nextOf = new Map(); function edge() { if (edgeF) return; edgeF = W.requestAnimationFrame(() => { edgeF = 0; for (const h of HOSTS()) { if (!h.classList.contains('mkh')) continue; let b = nextOf.get(h); const end = h.getBoundingClientRect(), low = phone() || h.hidden ? 0 : panels(h).filter((n) => n.getBoundingClientRect().bottom > end.bottom + 14).length; if (!low) { if (b) b.hidden = true; continue; } if (!b) { b = btn('pl mk-next', '', () => h.scrollBy({ top: h.clientHeight * .8, behavior: calm() ? 'auto' : 'smooth' })); h.after(b); nextOf.set(h, b); } b.hidden = false; b.style.top = `${h.offsetTop + h.offsetHeight - 23}px`; word(b, `${low} more below`); } }); }
  const panels = (h) => [...h.children].filter((x) => x.classList.contains('mkp'));

  function draw() {
    if (over) return; const L = store.doc().things.filter((t) => t.on && KIND[t.kind]), ids = new Set(L.map((t) => t.id)), today = dayNY(); for (const [id, v] of V) if (!ids.has(id)) { gone(v); V.delete(id); }
    for (const side of ['l', 'r']) {
      const M = L.filter((t) => place(t) === side); if (!M.length) { empty(side); continue; } const h = host(side); if (!h) continue; style(); const slim = M.filter((t) => !t.wide && !always(t)), lone = slim.length % 2 ? slim[slim.length - 1] : null;          // one narrow panel left over takes the whole row: no hole
      M.forEach((t, i) => {
        let v = V.get(t.id), fresh = false; if (v && v.kind !== t.kind) { gone(v); V.delete(t.id); v = null; } if (!v) { v = make(t); V.set(t.id, v); fresh = true; } const n = v.node; if (n.parentNode !== h) { h.append(n); if (!fresh && v.part.again) v.part.again(); }
        n.style.order = i; n.style.setProperty('--i', i); n.toggleAttribute('data-row', t.wide || always(t) || t === lone); const sig = JSON.stringify(t) + (/counter|countdown|chart/.test(t.kind) ? today : ''); v.t = t; if (sig !== v.sig) { v.sig = sig; put(v.name, t.title); n.setAttribute('aria-label', t.title); v.dots.setAttribute('aria-label', `Change ${t.title}`); paintColour(n, t.colour); v.part.set(t); } if (fresh && booted && !calm()) n.classList.add('mk-new');
      });
      // a page that runs is never moved in the document (that would load it again): the others go round it, its place on the screen comes from `order`
      const now = panels(h), pages = now.filter((x) => x.dataset.kind === 'page'), all = M.map((t) => V.get(t.id).node), before = (x) => all.slice(all.indexOf(x)).find((y) => pages.includes(y)) || null, rest = all.filter((x) => !pages.includes(x)), want = [...pages, null].flatMap((g) => [...rest.filter((x) => before(x) === g), ...(g ? [g] : [])]);
      if (now.some((x, i) => x !== want[i])) { const f = h.contains(D.activeElement) ? D.activeElement : null; for (const x of rest) h.insertBefore(x, before(x)); if (f && f !== D.activeElement) f.focus({ preventScroll: true }); }
      if (ready && h.hidden) { h.hidden = false; news(h); }
    }
    booted = true; edge(); alarm(); beat(); slow();
  }
  /** lights the frame of one panel once; gives its element back */
  function flash(id) { const v = V.get(id); if (!v) return null; if (!phone()) v.node.scrollIntoView({ block: 'nearest' }); if (!calm() && !v.node.classList.contains('mk-new')) { v.node.classList.remove('mk-lit'); void v.node.offsetWidth; v.node.classList.add('mk-lit'); } return v.node; }

  /* ------------------------------------------------------------------ time: the ticks, a timer that rings, what is asked again */
  function beat(now) { W.clearTimeout(tickT); tickT = 0; if (over || D.hidden || !seen.size) return; let ms = 0; for (const v of V.values()) { const n = v.part.live ? v.part.live() : 0; if (n) { if (now) v.part.tick(); ms = ms ? Math.min(ms, n) : n; } } if (ms) { const t = [...V.values()].find((v) => v.kind === 'timer' && v.t.ends), at = ms === 1000 && t ? (t.t.ends - Date.now()) % 1000 : ms - Date.now() % ms; tickT = W.setTimeout(() => beat(true), Math.max(40, at > 0 ? at + 8 : ms)); } }
  const prime = () => { try { ac = ac || new (W.AudioContext || W.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume(); } catch (e) { ac = null; } };          // his tap on Start opens the sound: a phone lets nothing ring without one
  function tone() { prime(); if (!ac) return; try { [523.25, 659.25, 783.99].forEach((f, i) => { const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + .05 + i * .22; o.frequency.value = f; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.16, t + .03); g.gain.exponentialRampToValueAtTime(.0006, t + 1.3); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + 1.4); }); } catch (e) { /* no sound here: the words still come */ } }
  function alarm() { W.clearTimeout(ringT); ringT = 0; const E = [...V.values()].filter((v) => v.kind === 'timer' && v.t.ends).map((v) => v.t.ends); if (E.length) ringT = W.setTimeout(ring, Math.min(2e9, Math.max(0, Math.min(...E) - Date.now()))); }
  function ring() {
    for (const t of store.doc().things.filter((x) => x.on && x.kind === 'timer' && x.ends && x.ends <= Date.now())) { const brk = t.left === 1, r = edit(t.id, `${t.title} rang`, (x) => { if (x.ends !== t.ends) return false; x.left = 0; x.ends = 0; if (!brk && x.rest) { x.left = 1; x.ends = Date.now() + x.rest * 6e4; } }, true); if (!r || !r.ok) continue; tone(); flash(t.id); W.dispatchEvent(new W.CustomEvent('jarvis:notice', { detail: { id: t.id, level: 'info', text: brk ? `${t.title}: the break is over.` : `${t.title} is done.` } })); } alarm();
  }
  function slow() { W.clearTimeout(slowT); slowT = 0; if (over || D.hidden || ![...V.values()].some((v) => v.part.slow || v.t.every || /countdown|chart/.test(v.kind))) return; const s = new Date(wall(Date.now())), toNext = 864e5 - (s.getUTCHours() * 36e5 + s.getUTCMinutes() * 6e4 + s.getUTCSeconds() * 1000); slowT = W.setTimeout(() => { for (const v of V.values()) if (v.part.slow) v.part.slow(); draw(); }, Math.min(6e5, toNext + 1000)); }          // ten minutes, or the new day

  const onKey = (e) => { if (!e.key || e.key === 'olympus.made') draw(); }, onSee = () => { if (D.hidden) { W.clearTimeout(tickT); W.clearTimeout(slowT); return; } draw(); beat(true); for (const v of V.values()) if (v.part.slow) v.part.slow(); }, onMade = () => draw(), onOut = (e) => { if (openV && !openV.node.contains(e.target)) shut(); }, onEsc = (e) => { if (e.key === 'Escape' && openV) shut(true); };
  const ears = [[W, 'olympus:made', onMade], [W, 'storage', onKey], [D, 'visibilitychange', onSee], [W, 'pageshow', onSee], [W, 'resize', edge], [D, 'pointerdown', onOut], [D, 'keydown', onEsc]]; for (const [w, n, f] of ears) w.addEventListener(n, f);
  function stop() { over = true; for (const [w, n, f] of ears) w.removeEventListener(n, f); for (const t of [tickT, ringT, slowT]) W.clearTimeout(t); for (const v of V.values()) gone(v); V.clear(); empty('l'); empty('r'); if (eye) eye.disconnect(); if (room) room.disconnect(); if (ac && ac.close) try { ac.close(); } catch (e) { /* closed */ } }
  return { draw, flash, stop, node: (id) => (V.get(id) || {}).node || null };
}
