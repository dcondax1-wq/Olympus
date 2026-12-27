// Command Center: the first screen. Chart, market read, what was found since the last visit on this phone, what is really running, what changed, the briefing.
import * as N from '../core/norm.js';
import { TFS } from '../core/chart.js';
import { quote } from '../core/feed.js';

let offs = [], chart = null;
const isNum = (x) => typeof x === 'number' && Number.isFinite(x);
const txt = (x) => (x == null ? '' : typeof x === 'string' ? x : x.text || x.title || x.name || x.q || '');
const list = (j, ...k) => { if (Array.isArray(j)) return j; for (const n of k) if (j && Array.isArray(j[n])) return j[n]; return []; };

const KIND = { holdout: 'sealed test', skeptic: 'the skeptic', failed: 'failed' };

export default {
  id: 'command', title: 'Command Center',
  async mount(el, ctx) {
    const { ui, store, feed, go } = ctx, { h, fill, fmt, panel, tag, icon } = ui; offs = []; const off = (f) => { offs.push(f); return f; };
    // ---------------------------------------------------------------- the frame first, so nothing jumps when the numbers arrive
    const box = h('div.cc-chart'), when = h('span.panel-n', 'Loading bars'), tfs = h('div.tfs', { role: 'group', 'aria-label': 'Timeframe' });
    const saved = store.get('tf', 5), lvOn = store.get('levels', true), gh = h('button.tg', { type: 'button', hidden: true, 'aria-pressed': 'false' }, 'Similar day'), lv = h('button.tg', { type: 'button', 'aria-pressed': String(lvOn) }, 'Levels');
    TFS.forEach(([m, n]) => tfs.append(h('button', { type: 'button', 'data-tf': m, 'aria-pressed': String(m === saved), onclick: () => chart && chart.setTf(m) }, n)));
    const full = h('button.sq', { type: 'button', 'aria-label': 'Chart full screen', title: 'Full screen  (f)', onclick: () => chart && chart.full() }, icon('expand'));
    const chartP = h('section.panel.flush.cc-nq', { 'aria-label': 'NQ chart' }, h('header.panel-h', h('h2', 'NQ futures'), when, h('div.cc-tools', gh, lv, tfs, full)), box);
    const rail = h('section.panel.flush.cc-rail', { 'aria-label': 'Market read' }, h('header.panel-h', h('h2', 'Market read'), h('span.panel-n'), h('a.panel-m', { href: '#/market' }, 'Open', icon('right', 14))), h('div.rail-b', h('div.sk')));
    const split = h('div.split', { role: 'separator', tabindex: 0, 'aria-valuenow': 50, 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-orientation': 'vertical', 'aria-label': 'Drag to resize the chart', title: 'Drag to resize, double-click to reset' });
    const topRow = h('div.cc-top', chartP, split, rail);
    const sec = (id, title, o) => { const b = h('div.panel-b', h('div.sk')), n = h('span.panel-n'); const s = h('section.panel.flush.cc-' + id, { 'aria-label': title }, h('header.panel-h', h('h2', title), n, o ? h('a.panel-m', { href: o[1] }, o[0], icon('right', 14)) : null), b); return { s, b, n }; };
    const found = sec('found', 'Overnight Discoveries', ['Journal', '#/journal']), brief = sec('brief', 'Intelligence Briefing'), act = sec('act', 'Research Activity', ['Lab', '#/lab']), chg = sec('chg', 'What Changed', ['Library', '#/library']);
    fill(el, topRow, h('div.cc-low', found.s, brief.s, act.s, chg.s));

    // ---------------------------------------------------------------- resizable
    const w0 = store.get('rail', null); if (w0) topRow.style.setProperty('--rail', w0 + 'px');
    const size = (w) => { const v = Math.max(280, Math.min(620, w)); topRow.style.setProperty('--rail', v + 'px'); store.set('rail', v); };
    split.addEventListener('pointerdown', (e) => { split.setPointerCapture(e.pointerId); const r = topRow.getBoundingClientRect().right, mv = (q) => size(r - q.clientX), up = () => { split.removeEventListener('pointermove', mv); split.removeEventListener('pointerup', up); }; split.addEventListener('pointermove', mv); split.addEventListener('pointerup', up); });
    split.addEventListener('dblclick', () => { topRow.style.removeProperty('--rail'); store.del('rail'); }); split.addEventListener('keydown', (e) => { const d = e.key === 'ArrowLeft' ? 20 : e.key === 'ArrowRight' ? -20 : 0; if (d) { e.preventDefault(); size(rail.offsetWidth + d); } });

    // ---------------------------------------------------------------- the chart
    const mark = (m) => tfs.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.tf === m)));
    ctx.chart.nq(box, { feed, tf: saved, onTf: (m) => { store.set('tf', m); mark(m); } }).then((c) => { if (!offs) { c.destroy(); return; } chart = c; c.levels(lvOn); }).catch(() => fill(box, ui.waiting('The chart did not load', 'The chart file is missing or this browser is too old for it.')));
    lv.onclick = () => { const on = lv.getAttribute('aria-pressed') !== 'true'; lv.setAttribute('aria-pressed', String(on)); store.set('levels', on); if (chart) chart.levels(on); };
    off(feed.subscribe((s) => { const b = quote(s); when.textContent = b ? b.words : 'No bars recorded yet'; }));
    off(store.on('key', (e) => { if (e.key === 'f') full.click(); else if (/^[1-5]$/.test(e.key) && chart) chart.setTf(TFS[e.key - 1][0]); }));

    // ---------------------------------------------------------------- everything else, each on its own file
    const load = async () => {
      const [T, reg, sim, ev, st, X, S, J, Q, B, U, K] = await Promise.all([store.table(), store.data('regimes'), store.data('similar'), events(), store.data('status'), store.data('experiments'), store.data('strategies'), store.data('journal'), store.data('queue'), store.data('briefing'), store.data('unknown'), store.data('skeptic')]), own = await ctx.research().then((r) => r && r.list(400)).catch(() => null);
      if (!offs) return; const c = { ...ctx, T, own: ((own && own.exps) || []).filter((x) => x.result && x.result.verdict === 'holds up' && !(x.held && x.held.same === false)).map((x) => N.exp({ ...x, id: x.hash })), reg, sim, ev, st, X: list(X, 'items').map(N.exp).filter(Boolean), Xtotal: X && X.total, S: list(S, 'items'), J: list(J, 'items'), Q: list(Q, 'items', 'queue'), B, U, K, Stotal: S && S.total, Sst: S && S.statuses };
      market(rail, c, gh); discoveries(found, c); briefing(brief, c); activity(act, c); changed(chg, c); if (act.again) act.again();
    };
    await load();
    let tm = 0; ['status', 'experiments', 'strategies', 'journal', 'briefing', 'regimes', 'similar', 'queue'].forEach((n) => off(store.on('data:' + n, () => { clearTimeout(tm); tm = setTimeout(load, 120); }))); const R = await ctx.research(); if (!offs) return; if (R) { const show = () => { if (act.phone) act.phone(R.status()); }; show(); addEventListener('deepfield:research', show); off(() => removeEventListener('deepfield:research', show)); act.again = show; }
  },
  unmount() { (offs || []).forEach((f) => f()); offs = null; if (chart) chart.destroy(); chart = null; },
};

async function events() {
  try { const j = await (await fetch(new URL('../../nq/econ_calendar.json', import.meta.url), { cache: 'no-cache' })).json(), now = Date.now(); return (j.events || []).map((e) => ({ ...e, ms: Date.parse(e.date + 'T' + (e.time || '12:00') + ':00-05:00') })).filter((e) => e.ms > now - 36e5).slice(0, 4); } catch (e) { return []; }
}

/** where today's number sits among every session since 2021: a tick on a line, 0 % left, 100 % right */
function scale(ui, name, value, p, say) {
  return ui.h('div.sc', { title: p == null ? '' : `Higher than ${Math.round(p * 100)}% of sessions` }, ui.h('span.sc-k', name), ui.h('span.sc-v.num', value), p == null ? null : ui.h('span.sc-t', { role: 'img', 'aria-label': `higher than ${Math.round(p * 100)} percent of sessions` }, ui.h('i', { style: { left: (p * 100).toFixed(1) + '%' } })), ui.h('span.sc-s', say || ''));
}
function market(el, c, gh) {
  const { ui, T } = c, { h, fill, fmt, tag } = ui, body = el.querySelector('.rail-b'), note = el.querySelector('.panel-n'), out = [];
  if (T) {
    const r = T.rows[T.rows.length - 1], g = (k) => T.get(r, k), pk = (k) => N.pctRank(T.col(k), g(k)), day = r[0]; note.textContent = fmt.date(day);
    const line = (k, name, d, lo, hi) => { if (g(k) == null) return null; const p = pk(k); return scale(ui, name, N.num(T, k, g(k), d), p, p == null ? '' : p > 0.8 ? hi : p < 0.2 ? lo : 'normal'); };
    out.push(h('div.rail-s', h('div.sc-h', h('span', `Against ${fmt.num(T.rows.length)} sessions since ${String(T.rows[0][0]).slice(0, 4)}`), h('span', 'low \u2013 high')), line('vxn_prev', 'Volatility (VXN)', 1, 'calm', 'high'), line('atr14_pct', 'Average daily range', 2, 'small', 'large'), line('on_rng_atr', 'Overnight range', 2, 'quiet', 'wide'), line('gap_atr', 'Opening gap', 2, 'down', 'up'), line('ret5', '5-session move', 1, 'weak', 'strong'), line('gex_prev', 'Dealer gamma', 1, 'low', 'high')));
  }
  // regime
  const now = c.reg && c.reg.current, R = now && list(c.reg, 'states').find((x) => x.id === now.state);
  if (now && now.name) { const p = (now.odds || [])[now.state]; out.push(h('a.rail-s.rowx', { href: '#/market' }, h('div.row-m', 'Market environment', isNum(p) ? h('span', fmt.pct(p) + ' sure') : null), h('strong.rail-t', now.name), h('p.row-s', txt(R && R.line)), h('p.row-m', now.after ? `Judged after the ${fmt.date(now.after)} close.` : ''))); }
  // similar days: the file when it is there, else worked out here from the same table (only sessions before that day)
  if (T) {
    const last = T.rows[T.rows.length - 1][0], sq = list(c.sim, 'queries').filter((x) => x.date === last).pop(), sj = list(sq, 'days').map((x) => ({ day: x.day || x.date || x.d, sim: x })).filter((x) => x.day && T.row(x.day)), src = sj.length >= 3, days = (src ? sj.map((x) => ({ ...x, row: T.row(x.day) })) : N.near(T, last, 12)).filter((x) => T.get(x.row, 'ret_atr') != null);
    if (days.length >= 3) {
      const ret = days.map((x) => T.get(x.row, 'ret_atr')), up = ret.filter((x) => x > 0).length, rg = days.map((x) => T.get(x.row, 'rth_rng_atr')).filter(isNum).sort((a, b) => a - b), all = N.measure(T, { f: 'up', stat: 'prob' }, T.rows);
      out.push(h('div.rail-s', h('div.row-m', 'Most similar days', h('a', { href: '#/memory' }, 'overlay and compare')), h('p.row-s', h('b.num', `${up} of ${days.length}`), ` closed above the open (${fmt.pct(all.val)} on any day). `, rg.length ? `Middle range ${fmt.num(rg[rg.length >> 1], 2)} ATR.` : ''),
        h('div.sim', days.slice(0, 5).map((x) => { const v = T.get(x.row, 'ret_atr'); return h('a.rowx', { href: '#/memory/' + x.day }, h('span', fmt.date(x.day, true)), h('b.num.t-' + (v >= 0 ? 'up' : 'down'), fmt.signed(v, 2) + ' ATR')); })), h('p.row-m', src ? `The engine\u2019s closest older days, judged ${sq.when || 'at the open'}. ` : 'Worked out on this device. ', `${days.length} days is a small sample.`)));
    }
  }
  if (c.ev.length) out.push(h('div.rail-s', h('div.row-m', 'Next events, New York time'), h('div.sim', c.ev.map((e) => h('div', h('span', { title: e.src || '' }, e.title), h('b.num', { style: { color: 'var(--mute)' } }, fmt.date(e.date).replace(/^\w+, /, '') + ' ' + (e.time || '')))))));
  fill(body, out.length ? out : ui.waiting('No market read yet', 'It needs the session table (data/sessions.json) from the market engine.'));
  ghost(c, gh);
}
/** the most similar recorded day drawn over the current session: same clock, moved so both start at the same open */
async function ghost(c, btn) {
  const { feed, T } = c; if (!T) return; const s = feed.now(), have = await feed.days(); if (!s || !offs || !s.bars.length) return;
  const last = T.row(s.day) ? s.day : null, cand = last ? N.near(T, last, 400).find((x) => have.includes(x.day)) : null; if (!cand) return;
  const g = await feed.session(cand.day); if (!g.length || !offs) return; const o9 = (b) => { const d = Math.floor((b[b.length - 1].t) / 86400) * 86400 + 570 * 60; return b.find((x) => x.t >= d) || b[0]; }, a = o9(s.bars), z = o9(g), dt = a.t - z.t, dp = a.o - z.o;
  btn.hidden = false; c.ui.fill(btn, c.ui.fmt.date(cand.day).replace(/^\w+, /, ''), c.ui.h('span.wide', ' overlay')); btn.title = `${cand.day}: the most similar of the ${have.length} days with recorded bars, moved to today's open`;
  btn.onclick = () => { const on = btn.getAttribute('aria-pressed') !== 'true'; btn.setAttribute('aria-pressed', String(on)); if (!chart) return; if (on) { if (chart.tf !== 5) chart.setTf(5); chart.overlay('similar', g.map((b) => ({ t: b.t + dt, v: b.c + dp })), { tone: 'ai', dash: false }); } else chart.clear('similar'); };
}

function discoveries(p, c) {
  const { ui, store, U } = c, { h, fill, fmt, tag } = ui, since = store.visit.last, rank = { 'holds up': 3, supported: 3, weak: 1.2, 'no edge': 0.2, 'too few': 0 };
  const X = c.X.concat(c.own).filter((x) => !N.isStrat(x)).map((x) => ({ at: ui.toMs(x.at), score: (rank[String(x.res.verdict).toLowerCase()] || 0) * (1 + Math.min(1, Math.abs(x.res.diff || 0))) * (isNum(x.res.pAdj) && x.res.pAdj > 0.05 ? 0.6 : 1), x })).filter((o) => o.score >= 1), un = list(U, 'items', 'anomalies').filter((u) => !u.why && /confirmed/.test(u.status || '') && !/^un/.test(u.status)).map((u) => ({ at: ui.toMs(u.at || U.at), score: 1.5 + (isNum(u.score) ? Math.min(1, u.score) : 0), u }));
  const all = [...X, ...un].sort((a, b) => b.score - a.score), fresh = since ? all.filter((o) => o.at > since) : [], seen = new Set(), show = (fresh.length ? fresh : all).filter((o) => { const k = o.x ? N.finding(o.x, c.T).key : o; if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 5);   // one line a finding, not five versions of it
  p.n.textContent = !since ? 'Your first visit: the strongest so far' : fresh.length ? `${fresh.length} since ${fmt.when(since)}` : `Nothing new since ${fmt.when(since)}. The strongest so far:`;
  if (!show.length) { const n = c.Xtotal || c.X.length; fill(p.b, ui.waiting(n ? 'Nothing has held up yet' : 'No discoveries yet', n ? `${fmt.num(n)} experiments are done and none beat chance after counting every try. That is a real answer.` : 'Findings appear here once the research engine has run.', h('a.btn.sm', { href: '#/lab' }, 'Ask a question in the lab'))); return; }
  fill(p.b, h('div.rows', show.map((o) => {
    if (o.u) return h('a.rowx', { href: '#/unknown' + (o.u.id ? '/' + encodeURIComponent(o.u.id) : '') }, h('span.row-t', txt(o.u)), o.u.why || o.u.line ? h('span.row-s', txt(o.u.why || o.u.line)) : null, h('span.row-m', tag('unexplained', 'ai'), isNum(o.at) ? fmt.ago(o.at) : null));
    const x = o.x, r = x.res; return h('a.rowx', { href: '#/lab/' + encodeURIComponent(x.id) }, h('span.row-t', N.finding(x, c.T).t), h('span.row-s', N.finding(x, c.T).s, ' ', x.reason), h('span.row-m', ui.verdict(r.verdict), c.own.includes(x) ? tag('this device', 'ai') : null, isNum(r.n) ? h('span.num', fmt.num(r.n) + ' days') : null, isNum(r.p) ? h('span.num', 'p ' + fmt.p(r.p)) : null, isNum(o.at) ? h('span', fmt.ago(o.at)) : null));
  })));
}

const FIRST = ['range', 'season', 'similar', 'ahead'];       // the lines that change a plan; the rest is one tap away
function briefing(p, c) {
  const { ui, B, T } = c, { h, fill, fmt, tag } = ui, Ls = list(B, 'lines');
  if (B && (Ls.length || B.headline)) {
    const line = (l) => h('div.brief-l', h('div.row-m', h('b', l.label || ''), l.kind ? tag(l.kind, l.kind === 'tested' ? 'accent' : 'mute') : null), h('p.brief-p', txt(l)), l.source ? h('p.row-m', l.source + (l.at ? ', ' + l.at : '')) : null);
    const top = FIRST.map((id) => Ls.find((l) => l.id === id)).filter(Boolean), a = top.length ? top : Ls.slice(0, 4), rest = Ls.filter((l) => !a.includes(l)), gaps = list(B, 'gaps').map(txt).filter(Boolean);
    p.n.textContent = (B.session ? 'For ' + fmt.date(B.session) + ', ' : '') + (B.at ? 'written ' + fmt.when(B.at) : '');
    fill(p.b, h('div.brief', B.headline ? h('p.lede', txt(B.headline)) : null, a.map(line), rest.length ? h('details', h('summary', h('span', `${rest.length} more facts`)), rest.map(line)) : null,
      B.research ? h('details', h('summary', h('span', 'What the research stands on')), h('p.brief-p', txt(B.research))) : null, gaps.length ? h('details', h('summary', h('span', 'What is missing')), h('ul', gaps.map((g) => h('li', g)))) : null)); return;
  }
  if (!T) { fill(p.b, ui.waiting('No briefing yet', 'It is written from the session table each trading morning.')); return; }
  const r = T.rows[T.rows.length - 1], g = (k) => T.get(r, k), q = (k) => N.pctRank(T.col(k), g(k)), w = (x) => Math.round(x * 100) + '%', L = [];           // plain sentences from the table, nothing guessed
  if (g('vxn_prev') != null) L.push(`Options priced VXN at ${fmt.num(g('vxn_prev'), 1)}, higher than ${w(q('vxn_prev'))} of sessions since ${String(T.rows[0][0]).slice(0, 4)}.`);
  if (g('on_rng_atr') != null) L.push(`Overnight NQ covered ${fmt.num(g('on_rng_atr'), 2)} of an average day${g('atr14_pts') ? ` (about ${fmt.num(g('on_rng_atr') * g('atr14_pts'))} points)` : ''}, wider than ${w(q('on_rng_atr'))} of nights.`);
  if (g('gap_atr') != null) L.push(`It opened ${Math.abs(g('gap_atr')) < 0.05 ? 'almost flat' : fmt.num(Math.abs(g('gap_atr')), 2) + ' ATR ' + (g('gap_atr') > 0 ? 'higher' : 'lower')} against the last close.`);
  if (g('ret5') != null) L.push(`Over five sessions NQ moved ${fmt.signed(g('ret5'), 1)}%, over twenty ${fmt.signed(g('ret20'), 1)}%.`);
  p.n.textContent = fmt.date(r[0]) + ', from the session table'; fill(p.b, h('div.brief', L.map((l) => h('p.brief-p', l)), h('p.row-m', 'The written morning briefing appears here once the market engine has run.')));
}

function activity(p, c) {
  const { ui, st, T } = c, { h, fill, fmt, tag, dot } = ui, S = (st && st.state || '').toLowerCase(), live = st && /run|work/.test(S) && Date.now() - ui.toMs(st.at) < 9e5;
  const ph = h('div.act-ph'); p.phone = (x) => { fill(ph, !x ? null : h('div.act-r', dot(x.state === 'running' ? 'ai' : 'mute'), h('span', h('b', x.state === 'running' ? 'Testing on this device: ' : 'This device '), x.state === 'running' ? txt(x.now) || 'choosing the next question' : x.state === 'error' ? 'could not start its tests. ' + x.why : 'is resting. ' + (x.why || '')), h('small.num', x.s && isNum(x.s.tries) ? fmt.num(x.s.tries) + ' done' : ''))); };
  const total = (st && st.counts && (st.counts.experiments || st.counts.total)) || c.Xtotal || c.X.length, an = st && st.counts && st.counts.answers, ups = an ? an['holds up'] || 0 : c.X.filter((x) => /holds up|supported/i.test(x.res.verdict)).length, asked = (st && st.counts && st.counts.relations) || c.X.length;
  p.n.textContent = st ? (live ? 'Running now' : 'Idle. Last run ' + fmt.ago((st.lastRun && (st.lastRun.end || st.lastRun.at)) || st.at)) : 'Engine not connected';
  const now = live ? list(st, 'running') : [], next = (list(st, 'next').length ? list(st, 'next') : c.Q).slice(0, 3), done = c.X.slice().sort((a, b) => (ui.toMs(b.at) || 0) - (ui.toMs(a.at) || 0)).slice(0, 5);
  if (!now.length && !next.length && !done.length) { fill(p.b, ph, ui.waiting('Nothing has run yet', 'Only real work is listed here: experiments running, waiting and finished.')); return; }
  fill(p.b, ph, now.map((x) => h('div.act-r', dot('up'), h('span', h('b', 'Running: '), txt(x)))),
    total ? h('div.act-n', h('span', h('b.num', fmt.num(total)), ' experiments done'), h('span', h('b.num', ups), ` of ${fmt.num(asked)} questions held up`)) : null,
    done.map((x) => h('a.act-r.rowx', { href: (N.isStrat(x) ? '#/library/' : '#/lab/') + encodeURIComponent(x.id) }, dot(ui.TONE[String(x.res.verdict).toLowerCase()]), h('span', x.q), h('small', x.res.verdict || ''))),
    next.length ? h('p.act-h', 'Next in the queue') : null, next.map((x) => h('a.act-r.rowx', { href: '#/lab?tab=queue' }, dot('mute'), h('span', txt(x)), h('small', ''))));
}

function changed(p, c) {
  const { ui, J, S } = c, { h, fill, fmt, tag } = ui, W = /status|strateg|promot|downgrad|reject|improv|degrad|skeptic|support|change|holdout|failed/i, rows = J.filter((j) => W.test(j.kind || '')).sort((a, b) => ui.toMs(b.at) - ui.toMs(a.at)).slice(0, 5), st = S.map(N.strat), n = {};
  st.forEach((x) => { n[x.status] = (n[x.status] || 0) + 1; }); p.n.textContent = st.length ? `${fmt.num(c.Stotal || st.length)} strategies tested` : '';
  const mix = Object.entries(c.Sst || n).sort((a, b) => b[1] - a[1]);
  if (!rows.length && !st.length) { fill(p.b, ui.waiting('No changes yet', 'When a strategy gains or loses support, or is rejected, it says so here with the reason.')); return; }
  const recent = rows.length ? rows.map((j) => ({ t: j.title || txt(j), s: j.title ? j.text : '', k: j.kind, at: j.at, go: j.ref && j.ref.id ? j.ref.id : typeof j.ref === 'string' ? j.ref : '' })) : st.slice(0, 5).map((x) => ({ t: x.name, s: txt(x.why), k: x.status, at: x.at, go: x.id }));
  const href = (g) => (!g ? '#/journal' : /[#/]/.test(g) ? '#/' + String(g).replace(/^#?\/?/, '') : (st.some((x) => x.id === g) ? '#/library/' : c.X.some((x) => x.id === g) ? '#/lab/' : '#/journal/') + encodeURIComponent(g));
  fill(p.b, ui.funnel(c.K && c.K.funnel) || (mix.length ? h('div.mix', { role: 'img', 'aria-label': mix.map((m) => m[1] + ' ' + m[0]).join(', ') }, h('div.mix-b', mix.map(([k, v]) => h('i.b-' + (ui.TONE[k.toLowerCase()] || 'mute'), { style: { flex: v } }))), h('div.row-m', mix.slice(0, 5).map(([k, v]) => h('span', ui.dot(ui.TONE[k.toLowerCase()] || 'mute'), ' ', h('b.num', v), ' ' + k.toLowerCase())))) : null),
    h('div.rows', recent.map((x) => h('a.rowx', { href: href(x.go) }, h('span.row-t', x.t), x.s ? h('span.row-s.clip', x.s) : null, h('span.row-m', tag(KIND[x.k] || x.k, ui.TONE[String(x.k).toLowerCase()] || (x.k === 'failed' ? 'down' : x.k === 'skeptic' ? 'ai' : 'mute')), x.at ? fmt.ago(x.at) : null)))));
}
