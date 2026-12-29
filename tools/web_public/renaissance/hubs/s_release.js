/* Release days (night-1228, lane looks-a). Every inflation report, jobs report and Fed decision since NQ's 5-minute bars start, as ONE mixing desk:
 * a fader is one release, its cap stands where NQ was against the price just before (up the slot = higher), the slider is the time since the news.
 * Three banks by report, oldest to newest inside a bank. With Inflation or Jobs picked, the desk comes closer, the faders line up by surprise and the
 * colour changes meaning: coral = the figure came in hotter / stronger than the crowd expected, blue = cooler.
 * Data: nq/hubs/release.json (official dates + NQ futures bars; tools/hubs/release_build.py). Between two bars the cap moves in a straight line. */
import { boot, json, put, oneLine, H, THREE } from './hubs.js?v=12';
import { studio, Grade, backdrop } from './film.js?v=1';
import { sun, hook, NOISE3, RoundedBox } from './look_kit.js?v=2';

const DOC = document, SVGNS = ['http', '://www.w3.org/2000/svg'].join('');
const KEYS = ['cpi', 'jobs', 'fed'], NAME = { cpi: 'Inflation', jobs: 'Jobs', fed: 'Fed' }, LONG = { cpi: 'Inflation report', jobs: 'Jobs report', fed: 'Fed decision' }, TIME = { cpi: '8:30 AM', jobs: '8:30 AM', fed: '2:00 PM' };
const UP = 0x3fc8ff, DN = 0xff5a48, CUP = '#7CE9FF', CDN = '#FF9A8F';
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const p2 = (v, d = 2) => (v == null ? 'closed early' : (Math.abs(v) < 0.005 ? '' : v > 0 ? '+' : '−') + Math.abs(v).toFixed(d) + '%');
const luck = (p) => (p < 0.001 ? '<0.001' : p.toFixed(p < 0.01 ? 3 : 2));
const table = (head, rows) => { const t = el('table', 'mc-t'), h = el('tr'); head.forEach((x) => h.append(el('th', '', x))); t.append(h);
  for (const r of rows) { const tr = el('tr'); r.forEach((x) => { const td = el('td'); if (Array.isArray(x)) { td.append(DOC.createTextNode(x[0])); if (x[1]) td.append(el('small', '', x[1])); if (x[2]) td.className = x[2]; } else td.textContent = x; tr.append(td); }); t.append(tr); } return t; };
const said = (k, c) => (!c || !c.k ? null : k === 'cpi' ? 'Inflation ' + c.v.toFixed(1) + '%, ' + (c.k === 'same' ? 'unchanged' : c.k + ' (from ' + c.p.toFixed(1) + '%)') : k === 'jobs' ? 'Unemployment ' + c.v.toFixed(1) + '%, ' + (c.k === 'same' ? 'unchanged' : c.k + ' (from ' + c.p.toFixed(1) + '%)') : c.k === 'held' ? 'Held the rate' : (c.k === 'cut' ? 'Cut' : 'Raised') + ' by ' + (Math.abs(c.c) / 100).toFixed(2) + ' points');
const dname = (d) => ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][new Date(d + 'T12:00Z').getUTCDay()];
/** the next release that has not happened yet, by New York time */
export function nextRelease(L, now = new Date()) {
  const day = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(now), hm = new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit' }).format(now);
  return (L || []).find(([d, k]) => d > day || (d === day && hm < (k === 'fed' ? '14:00' : '08:30'))) || null;
}
function calmChart(box, k, a) {
  const W = 360, Hh = 150, B = 24, T = 24, n = a.length, bw = W / n, m = Math.max(...a), y = (v) => T + (1 - v / m) * (Hh - T - B), s = DOC.createElementNS(SVGNS, 'svg');
  const add = (t, at, x) => { const e = DOC.createElementNS(SVGNS, t); for (const q in at) e.setAttribute(q, at[q]); if (x != null) e.textContent = x; s.append(e); };
  s.setAttribute('viewBox', '0 0 ' + W + ' ' + Hh); s.setAttribute('class', 'mc-c'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', NAME[k] + ': size of each 5 minutes against a usual day, ' + a.map((v, i) => (i * 5) + ' minutes ' + v + ' times').join(', '));
  a.forEach((v, i) => add('rect', { class: v >= 2 ? 'hot' : '', x: (i * bw + 1.5).toFixed(1), width: (bw - 3).toFixed(1), y: y(v).toFixed(1), height: (Hh - B - y(v)).toFixed(1), rx: 2 }));
  add('line', { x1: 0, x2: W, y1: y(1), y2: y(1) }); add('text', { class: 'hot', x: 0, y: y(a[0]) - 7 }, a[0].toFixed(1) + '×'); add('text', { x: W, y: y(1) - 8, 'text-anchor': 'end' }, a[n - 1] > 1.6 ? '' : '1× = usual');
  add('text', { x: 0, y: Hh - 6 }, TIME[k].replace(/ .M/, '')); add('text', { x: W / 2, y: Hh - 6, 'text-anchor': 'middle' }, '1 hour later'); add('text', { x: W, y: Hh - 6, 'text-anchor': 'end' }, '2 hours'); box.append(s);
}

/** what the crowd's prices add up to for a release that is still ahead, or '' */
const ahead = (r, d, k) => { const q = (r.crowd_next || {})[k]; return !q || q.day !== d ? '' : k === 'jobs' ? (q.exp < 0 ? '−' : '+') + Math.abs(q.exp) + 'k jobs' : (q.exp < 0 ? '−' : '+') + Math.abs(q.exp).toFixed(2) + '% on the month'; };
const S0 = { k: 'all', subs: [] };
const hub = {
  id: 'release', still: 12, clear: 0x000000,
  bloom: { strength: 0.4, radius: 0.5, threshold: 0.62 },
  orbit: { yaw: 0.1, pitch: 1.0, dist: 44, minPitch: 0.3, maxPitch: 1.45, drift: 0.06 },
  oneK: 'Next',
  one({ r }) {
    const n = nextRelease(r.next); if (!n) { hub.oneK = 'Usual'; if (window.HUB) window.HUB.oneK = 'Usual'; return r.headline; }
    const y = r.study[n[1]].years.slice(-1)[0], pts = Math.round(y[2] / 100 * r.level / 5) * 5, ex = ahead(r, n[0], n[1]);
    return LONG[n[1]] + ', ' + dname(n[0]) + ' ' + H.md(n[0]) + ' at ' + TIME[n[1]] + ' ET.' + (ex ? ' The crowd expects ' + ex + '.' : '') + ' In ' + y[0] + ' NQ usually stood about ' + pts + ' points from the news price after 5 minutes.';
  },
  async data() { const r = await json('../../nq/hubs/release.json').catch(() => { throw new Error('the release days did not load. Check the signal and open this page again.'); }); return { r, E: r.events.map((e) => ({ k: e[0], d: e[1], m5: e[2], h1: e[3], day: e[4], c: e[5], path: e[6], s: e[7], sc: e[8] })) }; },
  text({ r, E }) {
    const st = r.study, $ = (i) => DOC.getElementById(i), c = st.cpi, two = c.m5.n + ' inflation reports, ' + st.jobs.m5.n + ' jobs reports and ' + st.fed.m5.n + ' Fed decisions';
    put('span', 'to ' + H.md(r.asof) + ', ' + r.asof.slice(0, 4)); put('big', String(E.length)); put('bigK', 'releases measured');
    put('cap', 'Every fader is one release. Its cap stands where NQ was against the price just before the news: up is higher, down is lower. The fine lines are 1%, 3% and 7%, closer together further out. Oldest to newest, left to right; the last one in each bank is the newest. The slider is the time since the news. Pick Inflation or Jobs and the faders line up by surprise, from cooler to hotter.');
    const pts = (v) => '≈' + (Math.round(v / 100 * r.level / 5) * 5) + ' pts';
    const seg = el('div', 'mc-seg'); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Which releases');
    for (const [k, nm] of [['all', 'All'], ...KEYS.map((k) => [k, NAME[k]])]) { const b = el('button', '', nm); b.type = 'button'; b.dataset.k = k; b.setAttribute('aria-pressed', String(k === 'all')); b.addEventListener('click', () => { S0.k = k; seg.querySelectorAll('button').forEach((q) => q.setAttribute('aria-pressed', String(q === b))); S0.subs.forEach((f) => f(k)); }); seg.append(b); }
    $('rlSeg').append(seg); const leg = el('p', 'mc-leg'); $('rlSeg').append(leg);
    const legend = (k) => { const L = k === 'cpi' ? [['Hotter than expected', CDN], ['Cooler', CUP], ['As expected', '#8C969E']] : k === 'jobs' ? [['Stronger than expected', CDN], ['Weaker', CUP], ['As expected', '#8C969E']] : [['Above the price before', CUP], ['Below', CDN]]; leg.replaceChildren(...L.map(([t, c]) => { const q = el('span', 'mc-nm'), d = el('span', 'mc-k'); d.style.setProperty('--k', c); q.append(d, DOC.createTextNode(t)); return q; })); }; legend('all'); S0.subs.push(legend);
    $('rlMove').append(table(['Usual move', 'First 5 min', 'First hour', 'To 4 PM'], KEYS.map((k) => { const q = st[k], f = (s) => [q[s].size.toFixed(2) + '%', (q[s].size / q[s].size0).toFixed(1) + '× usual']; return [[NAME[k], q.n + ' times'], f('m5'), f('h1'), f('day')]; })));
    put('moveN', 'The middle move, up or down, from the price just before. “× usual” compares with ' + H.int(c.m5.n0) + ' other weekdays at the same clock time. 0.40% is about ' + pts(0.4).slice(1) + ' at the last close on file. For all three the first 5 minutes and the first hour are bigger by far more than luck; on inflation and jobs days the whole day is not clearly bigger.');
    /* the sentence follows the button: All = what comes next, a report = what it did to NQ */
    const times = (z) => Math.round(z.up5 * z.n / 100) + ' of ' + z.n, SQ = r.surprise || {}, has = (q) => q && q.hot && q.hot.nd && q.cool.nd;
    S0.subs.push((k) => { const q = SQ[k]; let w = 'Found', x;
      if (k === 'all') { x = hub.one({ r, E }); w = hub.oneK; }
      else if (k === 'fed') x = 'Two loud moments: the decision at 2:00 and the press conference at 2:30, each near ' + Math.round(st.fed.calm[0]) + ' times normal. Up or down is even.';
      else if (has(q)) x = k === 'cpi' ? 'Cooler than expected: NQ was up after 5 minutes ' + times(q.cool) + ' times. Hotter: ' + times(q.hot) + '. ' : 'Weaker than expected: NQ was up after 5 minutes ' + times(q.cool) + ' times. Stronger: ' + times(q.hot) + '. A much looser link than inflation.';
      else x = LONG[k] + ': the first 5 minutes are ' + (st[k].m5.size / st[k].m5.size0).toFixed(0) + ' times normal.';
      if (window.HUB) window.HUB.oneK = w; oneLine(x); });
    const calm = () => { const k = S0.k === 'all' ? 'cpi' : S0.k, a = st[k].calm, box = $('rlCalm'); box.replaceChildren(); calmChart(box, k, a); const over = a.reduce((m, v, i) => (v >= 2 ? i : m), 0), m1 = r.m1[k];
      put('calmN', NAME[k] + ' days, ' + st[k].n + ' of them. Each bar is 5 minutes, against the same 5 minutes on other days; bright = at least twice the usual. ' + (k === 'fed' ? 'The second wave starts at 2:30, when the press conference does. ' : 'After ' + (over + 1) * 5 + ' minutes it is under twice the usual. ') + (m1 ? 'In 2026 the first minute alone was ' + m1.m1.toFixed(2) + '%, the first five ' + m1.m5.toFixed(2) + '% (' + m1.n + ' releases): ' + (m1.m1 > m1.m5 * 0.85 ? 'the jump is over before a five-minute candle closes.' : 'it keeps building after the first minute.') : '')); };
    calm(); S0.subs.push(calm);
    const n = r.looks[0], h = st.cpi.h1, hv = st.cpi.halves;
    put('way', 'Not from the first candle, not in a way to rely on. After the first 5 minutes NQ went on the same way to 4 PM on ' + st.cpi.on_day.yes + '% of inflation days, ' + st.jobs.on_day.yes + '% of jobs days and ' + st.fed.on_day.yes + '% of Fed days. A coin gives 50%.');
    $('rlWay').append(table(['NQ higher', '5 min', '1 hour', '4 PM', 'Goes on'], [...KEYS.map((k) => { const q = st[k], f = (s) => [q[s].up + '%', 'usual ' + q[s].up0]; return [[NAME[k], q.n + ' times'], f('m5'), f('h1'), f('day'), [q.on_day.yes + '%', 'usual ' + q.on_day.yes0]]; })]));
    const SU = r.surprise || {}, sc = SU.cpi || {}, sj = SU.jobs || {}, okS = (q) => q.hot && q.hot.nd && q.cool.nd, sbox = $('rlSur');
    if (okS(sc) && okS(sj)) {
      const rows = (q, nm) => [['hot', nm[0]], ['in', nm[1]], ['cool', nm[2]]].map(([k, w]) => { const z = q[k]; return z.nd ? [[w, z.n + ' times'], [z.up5 + '%', p2(z.avg5)], [z.rest + '%', p2(z.avgRest)]] : [[w, z.n + ' times'], 'too few', 'too few']; });
      put('sur', 'This decides the first move. When inflation came in cooler than the crowd expected, NQ was up after 5 minutes ' + Math.round(sc.cool.up5 * sc.cool.n / 100) + ' times out of ' + sc.cool.n + '. When it came in hotter, ' + Math.round(sc.hot.up5 * sc.hot.n / 100) + ' out of ' + sc.hot.n + '. On other days NQ is up in those 5 minutes ' + st.cpi.m5.up0 + '% of the time.');
      const H5 = (q) => q.halves.map((h) => h[0] + ': cooler ' + h[2][0] + ' of ' + h[2][1] + ', hotter ' + h[1][0] + ' of ' + h[1][1]).join('; '), co = SU.core, bk = okS(co || {}) ? co.back : null;
      sbox.append(table(['Inflation, on the month', '5 min up', 'Then to 4 PM up'], rows(sc, ['Hotter than expected', 'About as expected', 'Cooler than expected'])));
      if (bk) sbox.append(table(['Without food and energy', '5 min up', 'Then to 4 PM up'], rows(co, ['Hotter than expected', 'About as expected', 'Cooler than expected'])));
      sbox.append(table(['Jobs added', '5 min up', 'Then to 4 PM up'], rows(sj, ['Stronger than expected', 'About as expected', 'Weaker than expected'])));
      const ob = bk && co.old && co.old.back, held = ob && ob.n >= 5 && ob.yes * 2 > ob.n && ob.avg > 0;
      put('lead', !bk ? '' : !ob || ob.n < 5 ? '' : held ? 'A lead to watch: after a surprise in core inflation the day leaned back against the first jump on ' + bk.yes + ' of ' + bk.n + ' days since 2023, and on ' + ob.yes + ' of ' + ob.n + ' older ones.'
        : 'Do not trade the pullback. Since 2023 the day leaned back against the first jump after ' + bk.yes + ' of ' + bk.n + ' core surprises, which looked like a rule. We wrote the test down, then fetched the 2022 reports: ' + ob.yes + ' of ' + ob.n + ', no better than a coin. The first move held up in the same older reports: cooler ' + sc.old.cool[0] + ' of ' + sc.old.cool[1] + ' up, hotter ' + sc.old.hot[0] + ' of ' + sc.old.hot[1] + '.');
      const since = (k) => { const e = E.find((x) => x.k === k && x.s); return e ? H.md(e.d).split(' ')[0] + ' ' + e.d.slice(0, 4) : '2023'; };
      put('surN', 'Expected = what the last Kalshi prices before the report added up to; the figure = as first printed. ' + sc.n + ' inflation reports since ' + since('cpi') + ' and ' + sj.n + ' jobs reports since ' + since('jobs') + '. Hotter / cooler from 0.05 points, stronger / weaker from 30 thousand jobs. Up after 5 minutes, ' + H5(sc) + '. Luck that surprise and first move line up like this: inflation ' + luck(sc.r5.p) + ', jobs ' + luck(sj.r5.p) + '. For the rest of the day: inflation ' + luck(sc.rRest.p) + (bk ? ', core ' + luck(co.rRest.p) + (bk ? ' (the lean back since 2023 ' + luck(bk.p) + ')' : '') : '') + ', jobs ' + luck(sj.rRest.p) + '; six looks and three at the lean back, so one near 0.02 can be chance. The small number is the average move. Pick Inflation or Jobs at the top to see it on the desk.');
    } else { put('sur', 'The crowd’s forecasts are not on file yet.'); put('surN', ''); put('lead', ''); }
    put('wayN', 'One number stands out: an hour after inflation reports NQ was higher ' + h.up + '% of the time against ' + h.up0 + '% on other days (luck ' + luck(h.pUp) + ', and it holds in both halves: ' + hv[0][2][1] + '% in ' + hv[0][0] + ', ' + hv[1][2][1] + '% in ' + hv[1][0] + '). But ' + n + ' things were looked at here, and with that many the luck of the best one is about ' + Math.min(1, h.pUp * n).toFixed(2) + '. And the average move was ' + p2(h.avg) + ': the drops were rarer but bigger, so buying it made nothing.');
    const what = () => { const box = $('rlWhat'); box.replaceChildren(); const ks = S0.k === 'all' ? KEYS : [S0.k], W = { cpi: ['Inflation ', { lower: 'lower', same: 'the same', higher: 'higher' }], jobs: ['Unemployment ', { lower: 'lower', same: 'the same', higher: 'higher' }], fed: ['Fed ', { raised: 'raised', held: 'held', cut: 'cut' }] };
      box.append(table(['', '5 min up', '4 PM up', 'To 4 PM'], ks.flatMap((k) => Object.entries(st[k].what).map(([w, q]) => [[W[k][0] + W[k][1][w], q.n + ' times'], q.up5 == null ? 'too few' : [q.up5 + '%', 'luck ' + luck(q.p5)], q.up == null ? 'too few' : [q.up + '%', 'luck ' + luck(q.p)], q.avg == null ? '—' : [p2(q.avg), '', q.avg > 0 ? 'up' : 'dn']])))); };
    what(); S0.subs.push(what);
    put('whatN', 'Against the month before, by today’s official tables. Usual: up ' + c.m5.up0 + '% at 5 minutes and ' + c.day.up0 + '% at 4 PM (Fed days ' + st.fed.m5.up0 + '% and ' + st.fed.day.up0 + '%). ' + (st.cpi.what.lower.p5 < 0.05 ? 'Lower inflation leans up in the first 5 minutes, but with ' + n + ' looks one or two land under 0.05 by luck alone (here: ' + r.looks[1] + ').' : 'None of these is clearly beyond luck.'));
    const yrs = [...new Set(KEYS.flatMap((k) => st[k].years.map((y) => y[0])))].sort();
    $('rlYear').append(table(['First 5 minutes', ...KEYS.map((k) => NAME[k])], yrs.map((y) => [y === 2021 ? '2021 (from Oct)' : String(y), ...KEYS.map((k) => { const q = st[k].years.find((x) => x[0] === y); return q ? [q[2].toFixed(2) + '%', q[1] + ' times'] : '—'; })])));
    const td = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()), nl = r.next.filter((q) => q[0] >= td);
    const nb = $('rlNext'); if (nl.length) nb.append(table(['', '', 'Time ET'], nl.slice(0, 6).map(([d, k]) => [[H.md(d), dname(d)], [LONG[k], ahead(r, d, k) && 'crowd: ' + ahead(r, d, k)], TIME[k]]))); else nb.append(el('p', 'mc-p', 'No dates on file yet.'));
    const cn = Object.values(r.crowd_next || {}).find((q) => q.day >= td); if (cn) nb.append(el('p', 'mc-n', 'Crowd = what Kalshi’s prices added up to on ' + H.md(cn.asof) + '. It moves until the report.'));
    put('means', 'Know the time. Before 8:30 there is no direction to know; after it, the surprise sets the first move and the first minute takes most of it. In 2022 an inflation report moved NQ ' + c.years.find((y) => y[0] === 2022)[2].toFixed(1) + '% in 5 minutes; this year ' + c.years.slice(-1)[0][2].toFixed(2) + '%. So a stop near the price can go before you react. The Fed has two loud moments: the decision at 2:00 and the press conference at 2:30, which moves NQ about as much against a usual day.');
    put('cannot', 'The forecasts here are a betting crowd’s, not the bank survey the news quotes, and they start in December 2022. A report has many lines (core, revisions, wages) and only the headline one is compared. With ' + two + ' since late 2021, only big differences could show. One stretch of years, mostly rising: other times can differ.');
    put('src', 'Source: ' + r.src + ' (bars from ' + H.md(st.jobs.from) + ' 2021 to ' + H.md(r.bars_to) + ', roll gaps removed). Good Friday and half days have no 4 PM figure.');
  },
  build(ctx, { r, E }) {
    const { lite, still } = ctx, scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(18, 1, 0.5, 400), phone = innerWidth < 900;
    let calm = still; try { calm = calm || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (x) { /* */ }
    const seen = (() => { try { return !!(window.OlyOnce && !OlyOnce.first('hub-release')); } catch (x) { return false; } })();
    backdrop(scene, 0x05080d, 0x000000); scene.environment = studio(ctx.renderer, { keyK: 3, rim: 0xc4dcff, rimK: 8, fill: 0x5f7a94, fillK: 0.35, room: 0x04060a });
    /* the desk: three banks of two rows. y up, the far edge is the top of the picture */
    const W = phone ? 9.6 : 13, TR = 0.86, ROW = 2.02, HEAD = 0.86, BANK = 2 * ROW + HEAD, LEN = 3 * BANK + 0.35, D = LEN + 0.7, per = { cpi: 0, jobs: 0, fed: 0 }, idx = {};
    const key = sun(ctx.renderer, scene, { from: [-9, 17, -7], size: 9.5, k: 1.5, map: lite ? 1024 : 2048, soft: 3, nb: 0.02, bias: -0.0004 });
    E.forEach((e) => { e.i = idx[e.k] = (idx[e.k] ?? -1) + 1; }); KEYS.forEach((k) => { per[k] = Math.ceil((idx[k] + 1) / 2); });
    const zRow = (b, q) => -LEN / 2 + 0.2 + b * BANK + HEAD + ROW * (q + 0.5), spot = (k, i) => { const b = KEYS.indexOf(k), n = per[k], q = i < n ? 0 : 1; return [((i - q * n + 0.5) / n - 0.5) * (W - 0.5), zRow(b, q)]; };
    /* where a fader goes when its report is picked: known surprises from the coolest to the hottest, the ones without a forecast after them */
    const STEP = { cpi: 0.05, jobs: 30 }, last = {}; KEYS.forEach((k) => { const L = E.filter((e) => e.k === k), a = L.filter((e) => e.s).sort((x, y) => x.s[2] - y.s[2]), rest = L.filter((e) => !e.s); a.concat(rest).forEach((e, i) => { e.j = i; }); last[k] = a.length - 1; e0(L); });
    function e0(L) { L.forEach((e) => { e.q = !e.s ? 0 : e.s[2] >= STEP[e.k] ? 1 : e.s[2] <= -STEP[e.k] ? -1 : 0.25; e.new = e.i === L.length - 1; }); }
    const TOP = Math.max(7, ...E.flatMap((e) => e.path.filter((v) => v != null).map(Math.abs))), up = (v) => Math.sign(v) * Math.sqrt(Math.min(1, Math.abs(v) / TOP)) * TR;      // closer together further out, like the marks on a real desk
    /* NQ at a moment of the slider: the first fifth is the first 5 minutes, then the first hour, then the rest of the day */
    const mAt = (q, k) => (q <= 0.2 ? q / 0.2 * 5 : q <= 0.62 ? 5 + 55 * Math.pow((q - 0.2) / 0.42, 1.25) : 60 + (Math.min(1, q) - 0.62) / 0.38 * ((k === 'fed' ? 120 : 450) - 60));
    const val = (e, q) => { const g = e.k === 'fed' ? r.grid.fed : r.grid.am, m = mAt(q, e.k); let a = 0, av = 0; for (let j = 0; j < g.length; j++) { const v = e.path[j]; if (v == null) break; if (g[j] >= m) return av + (v - av) * (m - a) / (g[j] - a); a = g[j]; av = v; } return av; };

    /* the case: a slab of black anodised aluminium, bevelled, brushed; slots, marks and seams are cut into its face */
    const lin = (v) => (Math.sqrt(v / TOP) * TR).toFixed(4), U = { uD: { value: new THREE.Vector3(1, 1, 1) } };
    const face = hook(new THREE.MeshStandardMaterial({ color: 0x07090b, roughness: 0.46, metalness: 0.7, envMapIntensity: 0.5 }), { u: U, vHead: 'varying vec3 vQ; varying float vU;', vMain: 'vQ = position; vU = normal.z;',
      fHead: `varying vec3 vQ; varying float vU; uniform vec3 uD; float gCut; float gMk; ${NOISE3}`,
      fColor: `gCut = 0.; gMk = 0.; if (vU > .5) { vec2 p = vec2(vQ.x, -vQ.y); float z = p.y + ${(LEN / 2 - 0.2).toFixed(4)}, b = floor(z / ${BANK.toFixed(4)}), y = z - b * ${BANK.toFixed(4)} - ${HEAD.toFixed(4)}, dim = b < .5 ? uD.x : b < 1.5 ? uD.y : uD.z; vec2 w = fwidth(p) * .9;
          float in0 = step(0., b) * step(b, 2.) * step(abs(p.x), ${((W - 0.5) / 2).toFixed(4)});
          if (y > 0. && in0 > .5) { float q = floor(y / ${ROW.toFixed(4)}), t = (q + .5) * ${ROW.toFixed(4)} - y, n = b < .5 ? ${per.cpi}. : b < 1.5 ? ${per.jobs}. : ${per.fed}., cw = ${(W - 0.5).toFixed(4)} / n, cx = (fract((p.x + ${((W - 0.5) / 2).toFixed(4)}) / cw) - .5) * cw;
            gCut = smoothstep(.026 + w.x, .026 - w.x, abs(cx)) * smoothstep(${(TR + 0.06).toFixed(3)} + w.y, ${(TR + 0.06).toFixed(3)} - w.y, abs(t));
            float a = abs(t); gMk = smoothstep(.012 + w.y, 0., a) * .85 + (smoothstep(.007 + w.y, 0., abs(a - ${lin(1)})) + smoothstep(.007 + w.y, 0., abs(a - ${lin(3)})) + smoothstep(.007 + w.y, 0., abs(a - ${lin(7)}))) * .26; gMk *= dim * (1. - gCut); }
          else if (in0 > .5) { gMk = smoothstep(.008 + w.y, 0., abs(y + .06)) * .22 * dim; }
          float br = k3(vec3(p.x * 3., p.y * 160., 1.)); diffuseColor.rgb *= .75 + .5 * br; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.0015), gCut); }`,
      fRough: 'roughnessFactor = mix(roughnessFactor, 1., gCut);', fGlow: 'totalEmissiveRadiance += vec3(.42, .52, .62) * gMk * .55;' });
    const slab = new THREE.Mesh(new RoundedBox(W + 0.7, D, 0.62, 0.16, 4), face); slab.rotation.x = -Math.PI / 2; slab.position.y = -0.31; slab.castShadow = slab.receiveShadow = true; scene.add(slab);
    const steel = new THREE.MeshStandardMaterial({ color: 0x6b7682, roughness: 0.3, metalness: 1 }), cheek = new RoundedBox(0.3, D + 0.3, 0.95, 0.1, 3);
    for (const s of [-1, 1]) { const m = new THREE.Mesh(cheek, steel); m.rotation.x = -Math.PI / 2; m.position.set(s * (W / 2 + 0.5), -0.3, 0); m.castShadow = m.receiveShadow = true; scene.add(m); }
    { const sc = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.075, 0.085, 0.05, 20), steel, 4), m = new THREE.Matrix4(); [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([a, b], i) => sc.setMatrixAt(i, m.makeTranslation(a * (W / 2 + 0.02), 0.02, b * (D / 2 - 0.26)))); scene.add(sc); }
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(90, 90).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x010202, roughness: 0.6, metalness: 0.1, envMapIntensity: 0.05 })); floor.position.y = -0.78; floor.receiveShadow = true; scene.add(floor);

    /* the faders: a turned cap with one white line, and the light in the slot from the middle to the cap */
    const N = E.length, cw = { cpi: (W - 0.5) / per.cpi, jobs: (W - 0.5) / per.jobs, fed: (W - 0.5) / per.fed }, col = (i) => new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3);
    const capG = new RoundedBox(1, 0.42, 0.24, 0.07, 3).rotateX(-Math.PI / 2), capM = hook(new THREE.MeshStandardMaterial({ color: 0x2a3036, roughness: 0.34, metalness: 0.9 }), { vHead: 'attribute vec3 aC; varying vec3 vC; varying vec3 vQ;', vMain: 'vC = aC; vQ = position;', fHead: 'varying vec3 vC; varying vec3 vQ;',
      fColor: 'float gz = abs(vQ.z), wz = fwidth(vQ.z); float li = smoothstep(.034 + wz, .034 - wz, gz) * step(.02, vQ.y); float gr = .5 + .5 * cos(vQ.z * 130.); diffuseColor.rgb *= 1. - .5 * gr * step(.06, gz) * smoothstep(.03, .008, wz); diffuseColor.rgb *= min(1., .25 + dot(vC, vec3(.6)));', fGlow: 'totalEmissiveRadiance += (vC * 1.5 + vec3(.3) * dot(vC, vec3(.4))) * li;' });
    capG.setAttribute('aC', col()); const caps = new THREE.InstancedMesh(capG, capM, N); caps.castShadow = caps.receiveShadow = true; caps.frustumCulled = false; scene.add(caps);
    const ledG = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2); ledG.setAttribute('aC', col());
    const led = new THREE.InstancedMesh(ledG, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'attribute vec3 aC; varying vec3 vC; varying vec2 vU; void main(){ vC = aC; vU = uv; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }',
      fragmentShader: 'varying vec3 vC; varying vec2 vU; void main(){ float x = abs(vU.x - .5) * 2.; gl_FragColor = vec4(vC * (smoothstep(.30, .12, x) * 1.9 + exp(-x * x * 7.) * .30), 1.); }' }), N); led.frustumCulled = false; led.renderOrder = 2; scene.add(led);

    const mk = (b, i, c, p, small) => { const e = ctx.tag('<span class="mc-tag' + (small ? ' is-s' : '') + '"><b></b><i></i></span>', c, ''); e.querySelector('b').textContent = b; if (i) e.querySelector('i').textContent = i; else e.querySelector('i').remove(); return { el: e, key: true, hide: true, p, small }; };
    const tags = KEYS.map((k, b) => Object.assign(mk(NAME[k], (idx[k] + 1) + ' times', '#C9D6DF', new THREE.Vector3(-W / 2 + 0.35, 0.02, zRow(b, 0) - ROW / 2 - HEAD / 2 + 0.1)), { k }));
    tags.push(Object.assign(mk('Price before the news', '', '#C9D6DF', new THREE.Vector3(W / 2 - 0.2, 0.02, zRow(1, 0)), true), { k: 'x' }));
    for (const [k, w] of [['cpi', ['Cooler', 'Hotter']], ['jobs', ['Weaker', 'Stronger']]]) [0, 1].forEach((u) => { const [x, z] = spot(k, u ? last[k] : 0); tags.push(Object.assign(mk(w[u], 'than expected', u ? CDN : CUP, new THREE.Vector3(x, 0.02, z + (u ? 1 : -1) * (TR + 0.12))), { only: k })); });

    const steps = 60, cutOf = (i) => (i >= steps ? 1 : 0.02 + 0.98 * i / steps), mins = (i) => { const q = cutOf(i); if (q >= 1) return '4 PM'; return q > 0.62 ? 'after 1 h' : Math.max(1, Math.round(mAt(q, 'cpi'))) + ' min'; };
    let hand = false, cut = 1, want = 1, sel = -1, mode = 0, stir = true; const F = [1, 1, 1];
    const bar = ctx.scrub({ label: 'Walk: time since the news', walk: true, n: steps + 1, value: steps, fmt: mins, on: (i) => { hand = true; want = cutOf(i); if (still) { cut = want; if (ctx.redraw) ctx.redraw(); } } });
    const kEl = DOC.querySelector('.hub-scrub-k'); if (kEl) kEl.textContent = 'Time since the news';
    const one = DOC.querySelector('.hub-card > .hub-one'), sl = DOC.querySelector('.hub-card > .hub-scrub'), sg = DOC.getElementById('rlSeg'); if (one && sl) { one.after(sl); if (sg) sl.after(sg); }
    const all = { x: 0, z: 0.1, w: W / 2 + (phone ? 1.95 : 0.72), h: D / 2 * 0.9 + (phone ? 0.1 : 0.35) }, to = { ...all }, target = new THREE.Vector3(0, 0, 0.1), frame = { w: all.w, h: all.h };
    S0.subs.push((k) => { sel = -1; const b = KEYS.indexOf(k); Object.assign(to, b < 0 ? all : { x: 0, z: zRow(b, 0) + ROW / 2 - 0.35, w: W / 2 + 0.35, h: 3 }); hand = true; want = k === 'cpi' || k === 'jobs' ? cutOf(11) : 1; if (bar) bar.value(want === 1 ? steps : 11);      /* the sentence speaks of the first 5 minutes: the desk shows them */
      if (still) { snap = true; cut = want; } if (ctx.redraw) ctx.redraw(); });
    let snap = true; const px = new Float32Array(N), pz = new Float32Array(N), pv = new Float32Array(N), cu = new THREE.Color(UP), cd = new THREE.Color(DN), grey = new THREE.Color(0x56616b), c = new THREE.Color(), M = new THREE.Matrix4();
    const home = (e) => spot(e.k, S0.k === e.k && e.k !== 'fed' ? e.j : e.i);
    const picks = () => E.flatMap((e, i) => (S0.k !== 'all' && S0.k !== e.k ? [] : [new THREE.Vector3(px[i], 0.15, pz[i] - pv[i]), new THREE.Vector3(px[i], 0.02, pz[i])].map((p) => ({ i, p, kick: dname(e.d) + ' ' + H.md(e.d) + ', ' + e.d.slice(0, 4) + ', ' + TIME[e.k], title: LONG[e.k], color: (e.day ?? e.h1 ?? e.m5) >= 0 ? CUP : CDN,
      rows: [['The report', said(e.k, e.c) || 'no 12-month figure (October 2025 was never published)'], ...(e.s ? [['Crowd expected', e.k === 'cpi' ? e.s[0].toFixed(2) + '% on the month' : H.int(e.s[0]) + ' thousand jobs'], ['First printed', e.k === 'cpi' ? e.s[1].toFixed(1) + '%' : H.int(e.s[1]) + ' thousand']] : []), ...(e.sc ? [['Core, expected / printed', e.sc[0].toFixed(2) + '% / ' + e.sc[1].toFixed(1) + '%']] : []), ['First 5 minutes', p2(e.m5)], ['First hour', p2(e.h1)], ['To 4 PM', p2(e.day)]], note: e.k === 'jobs' && e.c.jobs != null ? 'Jobs that month: ' + (e.c.jobs >= 0 ? '+' : '−') + H.int(Math.abs(e.c.jobs)) + ' thousand, as revised since.' : '' }))));
    return {
      scene, camera, target, tags, picks, passes: [new Grade({ exposure: 1.15 })], frame,
      onPick: (it) => { sel = it ? it.i : -1; stir = true; },
      update(t, dt) {
        const go = snap || !dt, k = (s) => (go ? 1 : 1 - Math.exp(-dt * s)); snap = false;
        if (!hand && !calm && !seen) { const q = H.clamp((t - 0.1) / 1.6, 0, 1); cut = q >= 1 ? 1 : 0.02 + 0.98 * q * q * (3 - 2 * q); if (bar && t < 2.4) { let i = 0; while (i < steps && cutOf(i) < cut) i++; bar.value(i); } } else { cut += (want - cut) * k(12); if (Math.abs(want - cut) < 1e-4) cut = want; }
        target.x += (to.x - target.x) * k(4); target.z += (to.z - target.z) * k(4); frame.w += (to.w - frame.w) * k(4); frame.h += (to.h - frame.h) * k(4);
        mode += ((S0.k === 'cpi' || S0.k === 'jobs' ? 1 : 0) - mode) * k(8); KEYS.forEach((q, i) => { F[i] += ((S0.k === 'all' || S0.k === q ? 1 : 0.1) - F[i]) * k(8); }); U.uD.value.set(F[0], F[1], F[2]);
        const cc = capG.attributes.aC, lc = ledG.attributes.aC, br = calm ? 1 : 1 + 0.55 * Math.sin(t * 2.1); let move = false;
        E.forEach((e, i) => {
          const [x, z] = home(e), v = up(val(e, cut)), a = px[i] + (x - px[i]) * k(6), b = pz[i] + (z - pz[i]) * k(6), y = go ? v : pv[i] + (v - pv[i]) * k(16); if (Math.abs(a - px[i]) + Math.abs(b - pz[i]) + Math.abs(y - pv[i]) > 2e-4) move = true; px[i] = a; pz[i] = b; pv[i] = y;
          const w = cw[e.k] * 0.7, hop = Math.min(0.5, Math.hypot(x - a, z - b) * 0.25), lift = sel === i ? 0.1 : 0; M.makeScale(w, 1, 1).setPosition(a, 0.15 + hop + lift, b - y); caps.setMatrixAt(i, M);
          const l = Math.max(0.0001, Math.abs(y) - 0.12); M.makeScale(cw[e.k] * 0.9, 1, l).setPosition(a, 0.012, b - Math.sign(y) * l / 2); led.setMatrixAt(i, M);
          c.copy(y >= 0 ? cu : cd); if (mode > 0.01) { const q = e.q > 0.9 ? cd : e.q < -0.9 ? cu : grey; c.lerp(q, mode); if (e.q === 0) c.multiplyScalar(1 - 0.6 * mode); }
          const f = F[KEYS.indexOf(e.k)] * (sel < 0 ? (e.new ? 1.25 * br : 0.85) : sel === i ? 1.9 : 0.22); cc.setXYZ(i, c.r * f, c.g * f, c.b * f); lc.setXYZ(i, c.r * f * 1.5, c.g * f * 1.5, c.b * f * 1.5);
        });
        cc.needsUpdate = lc.needsUpdate = true; caps.instanceMatrix.needsUpdate = led.instanceMatrix.needsUpdate = true; if (move || stir) key.call(); stir = move;
        for (const q of tags) q.hide = (!calm && t < 0.8) || (q.k && S0.k !== 'all') || (q.only && q.only !== S0.k);
      },
    };
  },
};
boot(hub);
