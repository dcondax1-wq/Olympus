/* Historical Memory: the sessions most like a chosen one, found only from what was known at the chosen time and only among EARLIER sessions.
 * Everything is worked out on this device from data/sessions.json. */
import { h, fill, s, page, load, sessions, seg, empty, src, stat, hist, quant, wilson, num, signed, pct, day, hmm, isNum, kind, human, words, stamp } from './_kit.js';

export const CUTS = { '09:30': { out: 'ret_atr', from: 'the open' }, '10:00': { out: 'rest1000_atr', from: '10:00' }, '10:30': { out: 'rest1030_atr', from: '10:30' }, '12:00': { out: 'pm_ret_atr', from: 'noon' } };
/** the points of a session we really hold, as [minute of day, move from the open in ATR] */
export function path(S, r) {
  const g = id => S.get(r, id), p = [[570, 0], [575, g('or5_ret_atr')], [585, g('or15_ret_atr')], [600, g('or30_ret_atr')], [630, g('ib_ret_atr')], [720, g('am_ret_atr')]];
  const c = g('ret_atr'), l = g('last_hr_atr'); if (isNum(c) && isNum(l)) p.push([900, c - l]); p.push([960, c]);
  for (const [m, v] of [['hi_min', 'mfe_up_atr'], ['lo_min', 'mfe_dn_atr']]) if (isNum(g(m)) && isNum(g(v))) p.push([570 + g(m), m === 'hi_min' ? Math.abs(g(v)) : -Math.abs(g(v)), 1]);
  return p.filter(x => isNum(x[1])).sort((a, b) => a[0] - b[0]);
}
/** features that may be used at a cut: known by then, not calendar flags alone, enough history */
export function usable(S, cut) { const m = hmm(cut); return S.feats.filter(f => f.id !== 'px_open' && f.id !== 'atr14_pts' && f.id !== 'month' && S.has(f.id) && isNum(hmm(f.knownAt)) && hmm(f.knownAt) <= m && f.unit !== 'points').map(f => f.id); }
/** nearest earlier sessions. Scale (mean, sd) comes from the earlier sessions only, so nothing leaks back. */
export function nearest(S, i, cut, k = 25, ids = usable(S, cut), minHist = 120) {
  if (i < minHist) return null; const me = S.rows[i], grp = {}, use = [];
  for (const id of ids) { const c = S.ix[id], v = me[c]; if (!isNum(v)) continue; let n = 0, a = 0, b = 0; for (let j = 0; j < i; j++) { const x = S.rows[j][c]; if (isNum(x)) { n++; a += x; b += x * x; } } if (n < minHist * .6) continue; const mu = a / n, sd = Math.sqrt(Math.max(0, b / n - mu * mu)); if (sd < 1e-9) continue; const g = (S.by[id] && S.by[id].group) || 'other'; grp[g] = (grp[g] || 0) + 1; use.push({ id, c, sd, z: (v - mu) / sd, mu, g }); }
  const W = use.map(u => 1 / Math.sqrt(grp[u.g])), out = [], hd = S.ix.half_day;
  for (let j = 0; j < i; j++) { const r = S.rows[j]; if (r[hd]) continue; let d = 0, w = 0, n = 0; for (let q = 0; q < use.length; q++) { const x = r[use[q].c]; if (!isNum(x)) continue; let e = Math.abs(x - use[q].mu - use[q].z * use[q].sd) / use[q].sd; if (e > 3) e = 3; d += W[q] * e * e; w += W[q]; n++; } if (n < use.length * .7 || !w) continue; out.push({ j, d: Math.sqrt(d / w), n }); }
  out.sort((a, b) => a.d - b.d); return { list: out.slice(0, k), all: out, use };
}
/** does looking like the past help? walk forward: majority side of the neighbours against what happened */
export function proof(S, cut, days = 250, k = 25) {
  const ids = usable(S, cut), o = CUTS[cut].out; let hit = 0, n = 0, up = 0;
  for (let i = Math.max(200, S.n - days); i < S.n; i++) { const y = S.get(i, o); if (!isNum(y) || !y || S.get(i, 'half_day')) continue; const r = nearest(S, i, cut, k, ids); if (!r) continue; const v = r.list.map(x => S.get(x.j, o)).filter(isNum); if (v.length < k * .6) continue; const side = v.filter(x => x > 0).length / v.length - .5; if (!side) continue; n++; if (side > 0 === y > 0) hit++; if (y > 0) up++; }
  return { hit, n, up };
}

let dead = false;
function overlay(S, i, near, cut, sel, reveal) {
  const W = 720, H = innerWidth < 700 ? 620 : 400, m0 = 570, m1 = 960, cm = hmm(cut), P = near.map(x => path(S, x.j)), me = path(S, i), shown = me.filter(p => reveal || p[0] <= cm);
  const ys = P.flat().map(p => p[1]).concat(shown.map(p => p[1])), hi = Math.max(.5, quant(ys, .985)), lo = Math.min(-.5, quant(ys, .015)), X = m => (m - m0) / (m1 - m0) * W, Y = v => 10 + (hi - Math.max(lo, Math.min(hi, v))) / (hi - lo) * (H - 34), D = p => p.map((q, a) => (a ? 'L' : 'M') + X(q[0]).toFixed(1) + ' ' + Y(q[1]).toFixed(1)).join('');
  const way = [570, 575, 585, 600, 630, 720, 900, 960], band = q => way.map(m => { const v = P.map(p => { const e = p.find(z => z[0] === m && !z[2]); return e && e[1]; }).filter(isNum); return v.length > 4 ? [m, quant(v, q)] : null; }).filter(Boolean), a = band(.25), b = band(.75), md = band(.5);
  return s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'mem-svg', role: 'img', 'aria-label': `${near.length} similar sessions laid over each other, moves from the open in ATR` },
    (innerWidth < 700 ? [630, 720, 900] : [600, 630, 720, 900]).map(m => [s('line', { x1: X(m), x2: X(m), y1: 0, y2: H - 22, class: 'gr' }), s('text', { x: X(m), y: H - 6, 'text-anchor': 'middle' }, m === 600 ? '10:00' : m === 630 ? '10:30' : m === 720 ? '12:00' : '15:00')]),
    s('text', { x: 2, y: H - 6 }, '9:30'), s('text', { x: W - 2, y: H - 6, 'text-anchor': 'end' }, '16:00'), s('rect', { x: X(cm), y: 0, width: W - X(cm), height: H - 22, class: 'fut' }), s('line', { x1: 0, x2: W, y1: Y(0), y2: Y(0), class: 'zero' }),
    s('path', { d: D(a) + D([...b].reverse()).replace('M', 'L') + 'Z', class: 'band' }), P.map((p, q) => s('path', { d: D(p), class: 'an' + (near[q].j === sel ? ' on' : '') })), s('path', { d: D(md), class: 'med' }),
    s('path', { d: D(shown), class: 'me' }), shown.length ? s('circle', { cx: X(shown[shown.length - 1][0]), cy: Y(shown[shown.length - 1][1]), r: 5, class: 'medot' }) : null,
    s('text', { x: 4, y: 20 }, `+${num(hi, 1)} ATR`), s('text', { x: 4, y: H - 30 }, `${num(lo, 1)} ATR`));
}
export default {
  id: 'memory', title: 'Historical Memory',
  async mount(el, ctx) {
    dead = false; const root = page('memory', 'Historical Memory', 'Pick a session. See the earlier ones that looked most like it, and what came next.'); el.append(root);
    const [S, R, M] = await Promise.all([sessions(ctx), load('../../nq/replay/index', { store: null }), load('similar', ctx)]); if (dead) return;
    if (!S) { root.append(empty('No session table yet', 'This page needs data/sessions.json: one row a trading session.')); return; }
    const bars = new Set(((R && R.days) || []).map(d => d.day)), q = new URLSearchParams((location.hash.split('?')[1] || ''));
    const st = { i: S.find(q.get('d')) > 0 ? S.find(q.get('d')) : S.n - 1, cut: '09:30', sel: null, reveal: false, vs: '' };
    while (st.i > 0 && !isNum(S.get(st.i, 'on_rng_atr')) && !isNum(S.get(st.i, 'gap_atr'))) st.i--;
    const di = h('input', { type: 'date', 'aria-label': 'Session', min: S.date(130), max: S.date(S.n - 1), onchange: () => go(di.value) });
    const go = d => { let i = S.find(d); if (i < 0) i = S.rows.findLastIndex(r => S.date(r) <= d); if (i >= 130) { st.i = i; st.sel = null; st.reveal = false; draw(); } };
    const mv = n => { const i = st.i + n; if (i >= 130 && i < S.n) { st.i = i; st.sel = null; st.reveal = false; draw(); } };
    root.append(h('div.ap-bar', h('div.mem-date', h('button.ap-btn', { type: 'button', 'aria-label': 'Earlier session', onclick: () => mv(-1) }, '‹'), di, h('button.ap-btn', { type: 'button', 'aria-label': 'Later session', onclick: () => mv(1) }, '›')), seg(Object.keys(CUTS).map(c => [c, c]), st.cut, v => { st.cut = v; st.sel = null; st.reveal = false; draw(); }, 'Known up to')));
    const out = h('div.mem-out'); root.append(out);
    function draw() {
      di.value = S.date(st.i); const N = nearest(S, st.i, st.cut), o = CUTS[st.cut]; if (!N || N.list.length < 5) { fill(out, empty('Not enough history before this day', 'Pick a later session.')); return; }
      const L = N.list, val = L.map(x => S.get(x.j, o.out)).filter(isNum), base = S.rows.slice(0, st.i).filter(r => !S.get(r, 'half_day')).map(r => S.get(r, o.out)).filter(isNum), up = val.filter(v => v > 0).length, ci = wilson(up, val.length), bu = base.filter(v => v > 0).length / base.length, atr = S.get(st.i, 'atr14_pts'), inPts = v => isNum(atr) ? `${signed(v * atr, 0)} pts` : '';
      const apart = ci[0] > bu || ci[1] < bu, sel = st.sel != null ? st.sel : L[0].j, SR = S.rows[sel], me = S.rows[st.i], act = S.get(st.i, o.out);
      const contrib = N.use.filter(u => !/0\/1|-1\/|1-5/.test((S.by[u.id] || {}).unit || '')).map(u => { const x = SR[u.c]; return isNum(x) ? { u, d: Math.abs(x - me[u.c]) / u.sd, x, y: me[u.c] } : null; }).filter(Boolean).sort((a, b) => a.d - b.d);
      const med = id => quant(L.map(x => S.get(x.j, id)), .5), tm = v => isNum(v) ? `${Math.floor((570 + v) / 60)}:${String(Math.round(570 + v) % 60).padStart(2, '0')}` : '–';
      const rank = d => { const j = S.find(d); const p = N.all.findIndex(x => x.j === j); return p < 0 ? null : p; };
      const vsOut = h('p.mem-vs'), vs = h('input', { type: 'date', 'aria-label': 'Compare with another day', min: S.date(0), max: S.date(st.i - 1), value: st.vs, onchange: () => { st.vs = vs.value; const p = rank(vs.value); if (p == null) vsOut.textContent = 'That day is not in the earlier sessions we can compare.'; else { vsOut.textContent = `${day(vs.value)} is number ${p + 1} of ${N.all.length} in likeness: closer than ${pct(1 - p / N.all.length)} of earlier days.`; st.sel = N.all[p].j; if (p < L.length) draw(); } } });
      const told = M && M.checks && M.checks[st.cut]; const pf = h('div.mem-proof', h('button.ap-btn', { type: 'button', onclick: e => { e.target.disabled = true; e.target.textContent = 'Testing…'; setTimeout(() => { const r = proof(S, st.cut); const c = wilson(r.hit, r.n), b = Math.max(r.up, r.n - r.up) / r.n; fill(pf, h('p', h('b', `${r.hit} of ${r.n} right (${pct(r.hit / r.n)})`), `, likely between ${pct(c[0])} and ${pct(c[1])}. Always guessing the more common side would have scored ${pct(b)}. `, c[0] > b ? 'Likeness has helped here.' : 'So likeness alone has not been a direction signal. Use this page for range and context.'), src(kind('tested'), ' walk forward, each day compared only with days before it')); }, 40); } }, 'Test it on the last 250 sessions'));
      fill(out, 
        h('div.mem-main',
          h('figure.mem-fig', h('figcaption', h('b', day(S.date(st.i), 1)), h('span', `the ${L.length} most alike of ${num(N.all.length)} earlier sessions, on ${N.use.length} facts known by ${st.cut}`)), overlay(S, st.i, L, st.cut, sel, st.reveal),
            h('div.ap-key', h('span.k-me', 'this session'), h('span.k-med', 'middle of the lookalikes'), h('span.k-band', 'middle half'), h('span.k-sel', day(S.date(sel))), isNum(act) && h('button.ap-btn.sm', { type: 'button', 'aria-pressed': String(st.reveal), onclick: () => { st.reveal = !st.reveal; draw(); } }, st.reveal ? 'Hide what happened' : 'Show what happened')),
            st.reveal && isNum(act) && h('p.mem-act', `It moved ${signed(act)} ATR, ${inPts(act)}, from ${o.from} to the close: ${act > quant(val, .9) || act < quant(val, .1) ? 'outside' : 'inside'} the range eight in ten lookalikes stayed in.`), h('h2.mem-q', 'Does looking alike predict anything?'), told && h('p', words(told.line)), told && src(kind('tested'), M.at ? ` ${stamp(M.at)}, each day judged only on days before it` : ' each day judged only on days before it'), pf),
          h('div.mem-next', h('h2', `From ${o.from} to the close`),
            h('div.ap-stats', stat('Finished higher', `${up} of ${val.length}`, `${pct(ci[0])} to ${pct(ci[1])} likely; ${pct(bu)} on any day`), stat('Middle move', signed(quant(val, .5)) + ' ATR', inPts(quant(val, .5)).trim()), stat('Eight in ten between', `${signed(quant(val, .1), 1)} and ${signed(quant(val, .9), 1)}`, 'ATR'), stat('Usual day range', num(med('rth_rng_atr')) + ' ATR', inPts(med('rth_rng_atr')).replace('+', ''))),
            h('p.ap-say', apart ? `These lookalikes lean ${up / val.length > bu ? 'higher' : 'lower'} more than a normal day does. One lean among many days you could pick, so treat it as a question, not an edge.` : 'No real lean: the share that finished higher is within luck of a normal day.'),
            hist(val, { label: 'Move to the close, ATR', bins: 13, fmt: v => signed(v, 1), marks: st.reveal ? [{ v: act }] : [] }),
            h('div.ap-stats.three', stat('Best above the open', num(Math.abs(med('mfe_up_atr'))) + ' ATR', 'middle day'), stat('Worst below the open', num(Math.abs(med('mfe_dn_atr'))) + ' ATR', 'middle day'), stat('High / low made at', `${tm(med('hi_min'))} / ${tm(med('lo_min'))}`, 'middle day')))),
        h('div.mem-low',
          h('div', h('h2', 'The lookalikes'), h('ol.mem-list', L.map((x, a) => h('li', h('button', { type: 'button', 'aria-pressed': String(x.j === sel), onclick: () => { st.sel = x.j; draw(); } }, h('span.r', a + 1), h('b', day(S.date(x.j))), h('i', { style: { '--w': pct(Math.max(.04, 1 - x.d / 2)) } }), h('span.v', { 'data-tone': S.get(x.j, o.out) > 0 ? 'good' : 'bad' }, signed(S.get(x.j, o.out)) + ' ATR')))))),
          h('div', h('h2', `Against ${day(S.date(sel))}`), h('table.ap-table', h('thead', h('tr', h('th', 'Most alike'), h('th', 'then'), h('th', 'now'))), h('tbody', contrib.slice(0, 6).map(c => h('tr', h('td', S.label(c.u.id)), h('td', num(c.x)), h('td', num(c.y)))), h('tr.sep', h('th', { colspan: 3 }, 'Least alike')), contrib.slice(-5).reverse().map(c => h('tr', h('td', S.label(c.u.id)), h('td', num(c.x)), h('td', num(c.y)))))),
            bars.has(S.date(sel)) && h('button.ap-btn', { type: 'button', onclick: () => ctx.go('#/replay?d=' + S.date(sel)) }, 'Replay that day'), h('h2', 'Compare with any day'), h('div.ap-bar', vs), vsOut)),
        src(kind('recorded'), ` ${num(S.n)} sessions from ${day(S.date(0))} to ${day(S.date(S.n - 1))}. 1 ATR = the average daily range of the 14 sessions before. Lines join the recorded points (9:35, 9:45, 10:00, 10:30, 12:00, 15:00, close, high, low); between them the path is not known.`));
    }
    draw();
  },
  unmount() { dead = true; }
};
