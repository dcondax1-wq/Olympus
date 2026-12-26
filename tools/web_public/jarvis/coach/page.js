// THE COACH's page (wave 12-26, lane j-coach): draws what coach.js knows. The lesson of the day (or #<lesson id>), a real setup from the backtest step by
// step on its own candles, the quiz, his progress and the list of all lessons. No numbers and no rules live here.
import { createCoachPack } from './coach.js?v=1';
import { LESSONS, TRACKS } from './lessons.js?v=1';

const root = document.getElementById('co'), pack = createCoachPack({}), A = pack.api, NS = 'http://www.w3.org/2000/svg';
const byId = Object.fromEntries(LESSONS.map((l) => [l.id, l])), arr = (x) => (Array.isArray(x) ? x : []);
function h(tag, at, ...kids) { const e = document.createElement(tag); Object.entries(at || {}).forEach(([k, v]) => { if (v == null || v === false) return; if (k === 'on') e.addEventListener('click', v); else if (k === 'text') e.textContent = v; else e.setAttribute(k, v === true ? '' : v); }); kids.flat().forEach((k) => { if (k) e.append(k); }); return e; }
const sv = (tag, at, txt) => { const e = document.createElementNS(NS, tag); Object.entries(at).forEach(([k, v]) => e.setAttribute(k, v)); if (txt != null) e.textContent = txt; return e; };
const px = (v) => v.toLocaleString('en-US', { maximumFractionDigits: 2 }), hm12 = (s) => { const [a, b] = s.split(':').map(Number); return `${a % 12 || 12}:${String(b).padStart(2, '0')} ${a < 12 ? 'AM' : 'PM'}`; };
const show = (...k) => { root.replaceChildren(...k.flat().filter(Boolean)); window.scrollTo(0, 0); };
let token = 0;

/* ------------------------------------------------------------------------------------------------ a real setup, step by step */
const EX = { breakeven: 'BE', target: 'TARGET', check15: 'CUT_T15' };
async function setup(l) {
  const m0 = A.today().slice(0, 7), months = [0, 1, 2, 3].map((i) => { const d = new Date(m0 + '-15T12:00:00Z'); d.setUTCMonth(d.getUTCMonth() - i); return d.toISOString().slice(0, 7); });
  for (const m of months) {
    const j = await A.get(`nq/trainer/${m}.json`), S = (j && j.sessions) || {}, ds = Object.keys(S).sort().reverse();
    for (const d of ds) for (const t of arr(S[d].lit)) if ((!EX[l.id] || t.exit === EX[l.id]) && arr(t.why).length >= 3 && t.s > 20) return { d, t, s: S[d], tick: j.tick || 0.25 };
  }
  return null;
}
function chart(x) {
  const { d, t, s, tick } = x, P = (v) => s.b + v * tick, up = t.side === 'L', n = s.o.length, mins = (q) => { const [a, b] = q.split(':').map(Number); return a * 60 + b; };
  const slot = (q) => { const k = Math.floor(mins(q) / 5); let i = 0; while (i < n - 1 && s.i[i + 1] !== undefined && s.i[i] < k) i++; return i; };
  const idx = arr(s.i).length === n ? s.i : s.o.map((_, i) => i); s.i = idx;
  const en = slot(t.hm), exi = Math.max(en, slot(t.xhm || t.hm)); let sw = en; for (let i = en; i > Math.max(0, en - 30); i--) if (up ? P(s.l[i]) < P(s.l[sw]) : P(s.h[i]) > P(s.h[sw])) sw = i;
  let big = sw; for (let i = sw; i <= en; i++) if (Math.abs(s.c[i] - s.o[i]) > Math.abs(s.c[big] - s.o[big])) big = i;
  const a = Math.max(0, sw - 22), b = Math.min(n - 1, Math.max(en + 10, Math.min(exi + 3, a + 130))), W = 402, H = 280, R = 74, top = 24, bot = 24;
  let lo = 0, hi = 1, w = 1;
  const far = Math.max(...s.h.slice(a, b + 1).map(P)) - Math.min(...s.l.slice(a, b + 1).map(P)), mid = t.entry, showT = t.exit === 'TARGET' || Math.abs(t.target - mid) <= far * 1.1;
  const y = (v) => top + (hi - v) / (hi - lo || 1) * (H - top - bot), X = (i) => 20 + (i - a + 0.5) * w;
  const g = sv('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'xMidYMid meet', role: 'img', 'aria-label': `Candles of a real LIT ${up ? 'long' : 'short'} setup on ${A.dn(d)}, from the backtest` }), cs = sv('g', {}), ov = sv('g', {}); g.append(cs, ov);
  // each step fits the candles known by then: nothing about the future shows
  function draw(to, withLines) {
    lo = Infinity; hi = -Infinity; for (let i = a; i <= to; i++) { lo = Math.min(lo, P(s.l[i])); hi = Math.max(hi, P(s.h[i])); } if (withLines) { const L = [t.stop, t.entry].concat(showT ? [t.target] : []); lo = Math.min(lo, ...L); hi = Math.max(hi, ...L); }
    w = (W - R - 20) / Math.max(to - a + 3, 28); cs.replaceChildren();
    for (let i = a; i <= to; i++) { const c = s.c[i] >= s.o[i] ? 'var(--up)' : 'var(--dn)'; cs.append(sv('line', { x1: X(i), x2: X(i), y1: y(P(s.h[i])), y2: y(P(s.l[i])), stroke: c, 'stroke-width': 1.25 }), sv('rect', { x: X(i) - w * 0.34, width: w * 0.68, y: y(P(Math.max(s.o[i], s.c[i]))), height: Math.max(1, Math.abs(y(P(s.o[i])) - y(P(s.c[i])))), fill: c })); }
  }
  const lab = [], line = (v, name, col, dash) => { let ty = y(v) + 4; lab.forEach((q) => { if (Math.abs(q - ty) < 15) ty = q + (ty >= q ? 15 : -15); }); lab.push(ty); ov.append(sv('line', { x1: 20, x2: W - R, y1: y(v), y2: y(v), stroke: col, 'stroke-width': 1.25, ...(dash ? { 'stroke-dasharray': '3 4' } : {}) }), sv('text', { x: W - R + 6, y: ty, style: `fill:${col}` }, name)); };
  const ring = (i, v, r) => ov.append(sv('circle', { cx: X(i), cy: y(v), r: r || 9, fill: 'none', stroke: 'var(--ice)', 'stroke-width': 2 }));
  const w0 = /^Swept (.*?) \(extreme ([\d,.]+), ([\d.]+) ATR/.exec(t.why[0].replace(/ \(build-up\)/g, '')) || [], sideW = up ? 'low' : 'high', dist = Math.abs(t.entry - t.stop), sn = /(\d+) swing/.exec(t.why[1] || ''), bd = /body ([\d.]+) ATR/.exec(t.why[2] || '');
  const END = { STOP: 'It came back to the stop', BE: 'It came back to breakeven', TARGET: 'It reached the target', CUT_T15: 'The 15-minute check closed it' }[t.exit] || 'It was closed';
  const ST = [
    { to: sw, say: `1. The sweep. Price pokes through ${w0[1] || 'an obvious level'} to ${w0[2] || px(t.sweep)} and triggers the stops there. ${w0[3] ? `${w0[3]} ATR past it: deep enough.` : ''}`, f: () => ring(sw, up ? P(s.l[sw]) : P(s.h[sw])) },
    { to: sw, say: `2. The trap. On the way there, price also ran ${sn ? `${sn[1]} smaller ${sideW}${+sn[1] === 1 ? '' : 's'}` : `a smaller ${sideW}`} just before the level. That caught the early traders.`, f: () => ring(sw, up ? P(s.l[sw]) : P(s.h[sw]), 5) },
    { to: big, say: `3. The turn. One strong candle the other way${bd ? `: its body is ${bd[1]} ATR, and 0.8 is enough` : ''}. Somebody big is in a hurry.`, f: () => ring(big, P((s.o[big] + s.c[big]) / 2)) },
    { to: en, say: `4. The entry. In at ${px(t.entry)} at ${hm12(t.hm)}. The stop sits 1 tick past the sweep: ${px(t.stop)}, ${px(dist)} points of risk. The target is ${t.rr} times that${showT ? '' : `, at ${px(t.target)}, off this chart`}.`, f: () => { line(t.entry, 'Entry', 'var(--ice)'); line(t.stop, 'Stop', 'var(--bad)', 1); if (showT) line(t.target, 'Target', 'var(--good)', 1); } },
    { to: b, say: `5. What happened. It went ${t.best} at best. ${END} at ${hm12(t.xhm)}: ${t.r > 0 ? '+' : ''}${t.r}R. ${t.r < -0.5 ? 'A good setup can still lose.' : ''} This is a backtest, not money made.`, f: () => { line(t.entry, 'Entry', 'var(--ice)'); line(t.stop, 'Stop', 'var(--bad)', 1); if (showT) line(t.target, 'Target', 'var(--good)', 1); if (exi <= b) ring(exi, t.exit_price != null ? t.exit_price : P(s.c[exi]), 6); } },
  ];
  const say = h('p', { class: 'say', 'aria-live': 'polite' }), pips = h('span', { class: 'pips', 'aria-hidden': 'true' }, ST.map(() => h('i'))), back = h('button', { type: 'button', text: 'Back', on: () => go(k - 1) }), next = h('button', { type: 'button', text: 'Next', on: () => go(k + 1) }); let k = 0;
  function go(q) { k = Math.max(0, Math.min(ST.length - 1, q)); const z = ST[k]; ov.replaceChildren(); lab.length = 0; draw(z.to, k > 2); z.f(); say.textContent = z.say.replace(/\s+/g, ' ').trim(); [...pips.children].forEach((p, i) => p.classList.toggle('on', i <= k)); back.disabled = k === 0; next.disabled = k === ST.length - 1; }
  go({ inducement: 1, displacement: 2, cisd: 2, entry: 3, stop: 3, target: 4, breakeven: 4, check15: 4 }[x.id] || 0);
  return h('figure', { class: 'co-fig' }, h('div', { class: 'cap' }, h('p', { class: 'when', text: `Real setup, ${A.dn(d)}. LIT backtest, 5-min candles.` })), g, h('div', { class: 'cap' }, say, h('div', { class: 'co-steps' }, pips, back, next)));
}
function bars(v) {
  const D = v.data || {}, it = v.kind === 'compare' ? arr(D.items).map((x) => [x.name, x.value, x.max]) : arr(D.items), max = v.unit === '%' ? 100 : Math.max(...it.map((x) => Math.abs(x[1])), 1), f = (n) => (v.unit === '$' ? (n < 0 ? '-$' : '$') + Math.abs(n).toLocaleString('en-US') : n.toLocaleString('en-US') + (v.unit === '%' ? '%' : ''));
  return h('figure', { class: 'co-fig' }, h('div', { class: 'cap' }, h('p', { class: 'when', text: v.title }), h('div', { class: 'co-bars' }, it.map(([a, b, m]) => h('div', { class: b < 0 ? 'neg' : '' }, h('span', { text: a }), h('b', { text: f(b) }), h('i', { style: `--w:${Math.max(1, Math.min(100, Math.abs(b) / (m || max) * 100))}%` })))), h('p', { class: 'co-note', text: v.from })));
}
function lineOf(v) {
  const p = arr(v.data.points), ys = p.map((x) => x[1]), lo = Math.min(0, ...ys), hi = Math.max(0, ...ys), W = 402, H = 220, X = (i) => 20 + i / (p.length - 1) * (W - 40), y = (q) => 16 + (hi - q) / (hi - lo || 1) * (H - 48), g = sv('svg', { viewBox: `0 0 ${W} ${H}`, class: 'low', role: 'img', 'aria-label': v.title });
  g.append(sv('line', { x1: 20, x2: W - 20, y1: y(0), y2: y(0), stroke: 'var(--hair)', 'stroke-width': 1 }), sv('path', { d: 'M' + p.map((q, i) => `${X(i).toFixed(1)} ${y(q[1]).toFixed(1)}`).join('L'), fill: 'none', stroke: 'var(--ice)', 'stroke-width': 2, 'stroke-linejoin': 'round' }), sv('circle', { cx: X(p.length - 1), cy: y(ys[ys.length - 1]), r: 4, fill: 'var(--ice)' }), sv('text', { x: 20, y: H - 8 }, p[0][0]), sv('text', { x: W - 20, y: H - 8, 'text-anchor': 'end' }, `${p[p.length - 1][0]}: ${ys[ys.length - 1]} ${v.unit}`), sv('text', { x: 20, y: y(0) - 6 }, '0'));
  return h('figure', { class: 'co-fig' }, h('div', { class: 'cap' }, h('p', { class: 'when', text: v.title })), g, h('div', { class: 'cap' }, h('p', { class: 'co-note', text: v.from })));
}

/* ------------------------------------------------------------------------------------------------ the lesson */
async function lesson(id) {
  const my = ++token, today = A.todays(), l = byId[id] || today, [v, d] = await Promise.all([A.live(l), l.ok && l.ok.ref ? A.when(l.ok.ref) : '']), x = l.tr === 'bot' ? await setup(l) : null; if (my !== token) return;
  const part = (t, p, s, vd) => h('section', { class: 'co-part' }, h('h3', { text: t }), vd ? h('p', { class: 'co-verdict', 'data-v': vd, text: { yes: 'Yes, in our tests.', no: 'Not in our tests.', context: 'As background, not as a signal.' }[vd] }) : null, h('p', { text: p }), s ? h('small', { text: s }) : null);
  let fig = null; try { fig = x ? chart({ ...x, id: l.id }) : v && v.v && v.v.kind === 'line' ? lineOf(v.v) : v && v.v && /bars|compare/.test(v.v.kind) ? bars(v.v) : null; } catch (_) { fig = null; }
  const mid = A.open() ? h('button', { type: 'button', class: 'co-quiet', text: 'Continue your open quiz', on: () => quiz() }) : null;
  show(h('article', { class: fig ? 'co-two' : '' },
    h('div', {}, h('p', { class: 'co-kick', text: l.id === today.id ? 'Today\'s lesson, about 3 minutes' : TRACKS[l.tr] }), h('h1', { text: l.t }), h('p', { class: 'co-lead', text: l.d }), h('p', { class: 'co-p', text: l.b.join(' ') })),
    fig ? h('div', {}, fig) : null,
    h('div', {}, l.bot ? part('Your bots', l.bot) : null, v ? part('Real numbers', v.t, v.f) : null, l.ok ? part(l.ok.v === 'rule' ? 'The rule' : 'Does it work?', l.ok.s, d ? 'Tested ' + A.dn(d) : '', l.ok.v === 'rule' ? null : l.ok.v) : null,
      h('button', { type: 'button', class: 'co-go', text: 'Quiz me on this', on: () => { A.done(l.id); quiz({ l }); } }), mid)), below());
}

/* ------------------------------------------------------------------------------------------------ the quiz */
async function quiz(j) {
  token++; if (j) await A.start(j); const s = A.load(), q = s.quiz; if (!q) return lesson();
  const it = q.items[q.k], why = h('p', { class: 'co-why', 'aria-live': 'polite' }), go = h('button', { type: 'button', class: 'co-go', text: q.k + 1 >= q.items.length ? 'See your score' : 'Next question', disabled: true }), O = it.o.map((t, i) => h('button', { type: 'button', on: () => pick(i) }, h('span', { text: 'ABCD'[i] }), document.createTextNode(t)));
  function pick(i) { const ok = it.o[i] === it.a, r = A.answer(i); O.forEach((b, k) => { b.disabled = true; if (it.o[k] === it.a) b.classList.add('right'); else if (k === i) b.classList.add('wrong'); }); why.replaceChildren(h('b', { class: ok ? 'ok' : 'no', text: ok ? 'Right. ' : 'Not quite. ' }), document.createTextNode(it.x)); go.disabled = false; go.addEventListener('click', () => (r.score ? score(r) : quiz())); go.focus({ preventScroll: true }); }
  show(h('section', { class: 'co-q' }, h('p', { class: 'n', text: `Question ${q.k + 1} of ${q.items.length}` }), h('h1', { text: it.q }), h('div', { class: 'co-o' }, O), why, go, h('button', { type: 'button', class: 'co-quiet', text: 'Stop here', on: () => { A.finish(); lesson(); } })));
}
function score(r) {
  const rest = r.text.split('\n').slice(1).filter((x) => !/ right\.$/.test(x)).join(' ');
  show(h('section', { class: 'co-q' }, h('p', { class: 'n', text: 'Done' }), h('p', { class: 'co-score', text: `${r.score.right} of ${r.score.n}` }), h('p', { class: 'co-lead', text: rest || 'Good work.' }), h('button', { type: 'button', class: 'co-go', text: 'Next lesson', on: () => { const s = A.load(), id = A.course.find((x) => !s.done[x]); open(id || A.todays().id); } }), h('button', { type: 'button', class: 'co-quiet', text: 'Another quiz', on: () => quiz({}) })), below());
}

/* ------------------------------------------------------------------------------------------------ progress + all lessons */
function below() {
  const s = A.load(), due = A.due().length, done = LESSONS.filter((l) => s.done[l.id]).length, st = A.streak();
  const list = h('div', { class: 'co-list' }, h('h2', { text: 'All lessons' }), Object.keys(TRACKS).map((k) => { const L = LESSONS.filter((l) => l.tr === k); return h('details', {}, h('summary', {}, document.createTextNode(TRACKS[k]), h('span', { text: `${L.filter((l) => s.done[l.id]).length} of ${L.length}` })), h('ul', {}, L.map((l) => h('li', {}, h('button', { type: 'button', on: () => open(l.id) }, document.createTextNode(l.t), s.done[l.id] ? h('em', { text: 'done' }) : null))))); }));
  let sure = false; const reset = h('button', { type: 'button', class: 'co-quiet', text: 'Start over', on: () => { if (!sure) { sure = true; reset.textContent = 'Erase my progress? Tap again'; setTimeout(() => { sure = false; reset.textContent = 'Start over'; }, 5000); return; } A.reset(); open(''); } });
  return h('div', { class: 'co-below co-two' }, h('section', {}, h('h2', { text: 'Your progress' }), h('ul', { class: 'co-stats' }, [[`${done}`, `of ${LESSONS.length} lessons`], [`${st}`, st === 1 ? 'day in a row' : 'days in a row'], [`${due}`, due === 1 ? 'card due' : 'cards due']].map(([a, b]) => h('li', {}, h('b', { text: a }), h('span', { text: b })))),
    h('div', { class: 'co-row' }, h('button', { type: 'button', class: 'co-quiet', text: due ? 'Review what is due' : 'Mixed quiz', on: () => quiz({}) }), h('button', { type: 'button', class: 'co-quiet', text: 'Real setups', on: () => quiz({ on: 'setups' }) }), done || due ? reset : null),
    h('p', { class: 'co-note', text: 'Saved on this device only. The coach explains; he never tells you to trade.' })), list);
}
function open(id) { const t = '#' + (id || ''); if (location.hash === t || (!id && !location.hash)) lesson(id); else location.hash = t; }
const route = () => { const k = location.hash.slice(1); if (k === 'quiz') quiz(A.open() ? null : {}); else lesson(k); };
window.addEventListener('hashchange', route); route();
