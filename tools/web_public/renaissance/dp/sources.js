// SOURCE HEALTH (day-dp-a 2026-12-14, docs/DATAPORT.md): every data source the site publishes. ../databrain.json
// (tools/data_brain_build.py); dp/data/sources.json (dp-ingest) only when databrain is missing. Per source: real counts, observed (newest data in it), processed
// (when it was built), synced (when it reached the site: shown only where a file records it), the schedule from the site's own
// freshness limits and the state now (dp/sourcecore.js). A freshness chart draws each source's age against its limit, in real time.
// No markup from data: text goes in with textContent. Test hook: window.SRCPAGE.
import { mountShell, load, fmt, ICONS } from './dpshell.js?v=1';
import { rows, judge, summary, healthLine, STATE_WORD, ageWords, parseTime, ageHours } from './sourcecore.js?v=1';

const NS = 'http://www.w3.org/2000/svg';
const S = { ready: false, from: '', rows: [], vault: null };
window.SRCPAGE = { ready: () => S.ready, from: () => S.from, rows: () => S.rows.map(({ id, state, age, n }) => ({ id, state, age, n })), vault: () => S.vault };

function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v; else e.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(String(k)));
  return e;
}
function sv(tag, attrs) { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v); return e; }
function ic(name, cls = 'dp-ic') { const s = sv('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true', class: cls }); s.append(sv('path', { d: ICONS[name] || ICONS.sources })); return s; }
// the old Data tab's card icons (databrain.json "icon"), drawn with the Data Port's own set
const ICON_OF = { candles: 'market', layers: 'timeline', search: 'search', flask: 'genome', wave: 'streams', brain: 'universe', spark: 'journal',
  city: 'matrix', book: 'evidence', check: 'decision', table: 'matrix' };

const UTC = (t) => { if (t == null) return ''; const d = new Date(t); return d.toISOString().slice(0, 16).replace('T', ' ') + ' UTC'; };
const showTime = (v) => { if (!v) return ''; const s = String(v); return /^\d{4}-\d{2}-\d{2}$/.test(s) ? s : (parseTime(s) != null ? UTC(parseTime(s)) : s); };
const limitWords = (r) => (r.maxH == null ? 'none: changes when the work changes' : `${r.sched || ''} · stale after ${r.maxH} ${r.weekday ? 'weekday ' : ''}hours`.replace(/^ · /, ''));

// ------------------------------------------------------------------------------------------------ summary
function summaryPanel(list, s, newestDay) {
  const order = ['current', 'stale', 'fault', 'unscheduled', 'undated'];
  return el('section', { class: 'dp-panel src-sum', 'aria-labelledby': 'srcSumH' },
    el('div', { class: 'src-sum-top' },
      el('div', {}, el('h2', { id: 'srcSumH', class: 'src-big' }, el('b', { class: 'dp-num', text: fmt(s.n) }), ' sources'),
        el('p', { class: 'src-line', text: healthLine(s).split(' · ').slice(1).concat(newestDay ? [`newest data ${newestDay}`] : []).join(' · ') }))),
    el('ul', { class: 'src-legend', 'aria-label': 'Sources by state' }, order.map((k) => el('li', { 'data-s': k },
      el('i', { class: 'src-led', 'data-s': k, 'aria-hidden': 'true' }), el('b', { class: 'dp-num', text: String(s[k] || 0) }), ' ' + STATE_WORD[k]))),
    el('p', { class: 'src-how', text: 'Current / Stale: within / past the site’s own freshness limit for that file (tools/freshness.py; nightly jobs count weekday hours only). '
      + 'On change: no fixed schedule, it changes when the work changes, so it is never called stale. Fault: the source itself reports a problem.' }));
}

// ------------------------------------------------------------------------------------------------ the freshness chart (real ages vs limits)
function limitStart(r, now) {            // the calendar time at which this source would turn stale (weekday limits skip weekends)
  if (r.maxH == null) return null;
  if (!r.weekday) return now - r.maxH * 3600e3;
  let lo = now - 90 * 864e5, hi = now;
  for (let k = 0; k < 40; k++) { const mid = (lo + hi) / 2; if (ageHours(mid, now, true) > r.maxH) lo = mid; else hi = mid; }
  return hi;
}
function lanes(list, now, width) {
  const times = list.flatMap((r) => [r.when, parseTime(r.observed)]).filter((t) => t != null);
  const oldest = times.length ? Math.min(...times) : now - 30 * 864e5;
  const span = Math.min(Math.max(now - oldest + 3 * 864e5, 14 * 864e5), 75 * 864e5), t0 = now - span;
  const LW = width < 420 ? 104 : 168, RW = 10, CW = Math.max(120, width - LW - RW), RH = 26, TOP = 8, H = TOP + list.length * RH + 26;
  const X = (t) => LW + Math.max(0, Math.min(1, (t - t0) / span)) * CW;
  const s = sv('svg', { viewBox: `0 0 ${width} ${H}`, width: String(width), height: String(H), class: 'src-lanes', role: 'img',
    'aria-label': 'Each source: when it was built (dot), the newest data in it (ring) and its freshness limit (band), on a time line ending now' });
  // weekly grid; a date under every k-th Monday, k so that labels stay >= 46 px apart
  const day = 864e5, first = Math.ceil(t0 / day) * day, wk = Math.max(1, Math.ceil(46 / (CW * 7 * day / span)));
  let nMon = 0;
  for (let t = first; t <= now; t += day) {
    const d = new Date(t), mon = d.getUTCDay() === 1;
    if (!mon) continue;
    const x = X(t);
    if (nMon++ % wk) { s.append(sv('line', { x1: x, x2: x, y1: TOP - 4, y2: H - 22, class: 'src-grid' })); continue; }
    if (X(now) - x < 34) continue;
    s.append(sv('line', { x1: x, x2: x, y1: TOP - 4, y2: H - 22, class: 'src-grid' }));
    const tx = sv('text', { x, y: H - 8, class: 'src-tick', 'text-anchor': 'middle' }); tx.textContent = `${d.getUTCMonth() + 1}/${d.getUTCDate()}`; s.append(tx);
  }
  s.append(sv('line', { x1: X(now), x2: X(now), y1: TOP - 6, y2: H - 22, class: 'src-now' }));
  const nt = sv('text', { x: X(now), y: H - 8, class: 'src-tick now', 'text-anchor': 'end' }); nt.textContent = 'now'; s.append(nt);
  list.forEach((r, i) => {
    const y = TOP + i * RH + RH / 2;
    const lab = sv('text', { x: 0, y: y + 4, class: 'src-lab' }); lab.textContent = r.title.length > (LW < 120 ? 17 : 28) ? r.title.slice(0, LW < 120 ? 16 : 27) + '…' : r.title; s.append(lab);
    s.append(sv('line', { x1: LW, x2: LW + CW, y1: y, y2: y, class: 'src-rail' }));
    const ls = limitStart(r, now);
    if (ls != null) s.append(sv('rect', { x: X(ls), y: y - 6, width: Math.max(1, X(now) - X(ls)), height: 12, rx: 3, class: 'src-band' }));
    if (r.when != null) {
      s.append(sv('line', { x1: X(r.when), x2: X(now), y1: y, y2: y, class: `src-age s-${r.state}` }));
      if (r.when < t0) s.append(sv('path', { d: `M${LW + 5} ${y - 4}l-5 4 5 4`, class: `src-older s-${r.state}` }));
      else s.append(sv('circle', { cx: X(r.when), cy: y, r: 3.6, class: `src-dot s-${r.state}` }));
    } else {
      const t = sv('text', { x: LW + 4, y: y + 4, class: 'src-nodate' }); t.textContent = 'no date in the file'; s.append(t);
    }
    const ob = parseTime(r.observed);
    if (ob != null && ob >= t0) s.append(sv('circle', { cx: X(ob), cy: y, r: 3.2, class: 'src-obs' }));
  });
  return s;
}

// ------------------------------------------------------------------------------------------------ one card per source
function timeRow(k, v, note) {
  return el('div', {}, el('dt', { text: k }), el('dd', { class: v ? 'dp-num' : 'src-missing', text: v || note || 'not recorded' }));
}
function card(r) {
  const head = el('div', { class: 'src-card-head' },
    el('span', { class: 'src-ic' }, ic(ICON_OF[r.icon] || r.icon || 'sources')),
    el('span', { class: 'src-card-t' }, el('strong', { text: r.title }), r.what ? el('span', { text: r.what }) : null),
    el('span', { class: `dp-badge src-st s-${r.state}`, text: STATE_WORD[r.state] || r.state }));
  const big = el('p', { class: 'src-count' }, el('b', { class: 'dp-num', text: r.n != null ? fmt(r.n) : '—' }), ' ', el('span', { text: r.n != null ? r.unit : 'count missing' }));
  const stats = r.stats.length ? el('dl', { class: 'src-stats' }, r.stats.map(([k, v]) => el('div', {}, el('dt', { text: k }), el('dd', { class: 'dp-num', text: String(v) })))) : null;
  const ageTxt = r.age == null ? '' : `${ageWords(r.age)}${r.weekday ? ' (weekday hours)' : ''}${r.maxH != null ? ` of ${ageWords(r.maxH)} allowed` : ''}`;
  const times = el('dl', { class: 'src-times' },
    timeRow('Observed', r.observed ? `data to ${showTime(r.observed)}` : '', 'no data date in the file'),
    timeRow('Processed', showTime(r.processed) || (r.asof ? `${r.asofKind || 'as of'} ${r.asof}` : ''), 'the file states no build time'),
    timeRow('Synced', showTime(r.synced), 'not recorded (published with the site)'),
    timeRow('Schedule', limitWords(r)),
    timeRow('Age now', ageTxt, 'unknown: no date'));
  const foot = el('span', { class: 'src-foot' }, el('code', { text: r.src.join(' + ') || 'source file unknown' }),
    r.href ? el('span', { class: 'src-open' }, 'Open page', ic('chevron', 'src-chev')) : null);
  const kids = [head, big, stats, r.line ? el('p', { class: 'src-say', text: r.line }) : null, times, foot];
  return r.href ? el('a', { class: `src-card s-${r.state}`, href: r.href, 'data-id': r.id }, kids) : el('article', { class: `src-card s-${r.state}`, 'data-id': r.id }, kids);
}

// ------------------------------------------------------------------------------------------------ start
const { main } = mountShell({ id: 'sources', title: 'Source Health', sub: 'Every data source the site publishes' });
// databrain.json first, always: it judges the site's own data files against tools/freshness.py (the same list and states as the Data
// home's Source Health card). dp/data/sources.json is a different list (the learning pipeline's 14 inputs, shown on Neural Streams); it
// is only a fallback here, so a merge can never turn a stale or faulty price file into "none overdue" (lead fix 2026-12-14).
const [db, sj] = await Promise.all([load('../databrain.json'), load('sources')]);
const fromIngest = !(rows(db, '../').length > 0) && rows(sj, '../').length > 0;
const doc = fromIngest ? sj : db;
S.from = fromIngest ? 'dp/data/sources.json' : (db ? 'databrain.json' : '');
const now = Date.now();
const list = rows(doc, '../').map((r) => judge(r, now));
S.rows = list;
if (!list.length) {
  main.append(el('p', { class: 'dp-empty', text: 'No source list is published yet (neither dp/data/sources.json nor databrain.json loaded). Pull down to try again.' }));
} else {
  const s = summary(list);
  const newestDay = list.map((r) => String(r.asof || '').slice(0, 10)).filter(Boolean).sort().pop() || '';
  main.append(summaryPanel(list, s, newestDay));
  const chart = el('section', { class: 'dp-panel src-chart', 'aria-labelledby': 'srcChH' },
    el('h2', { id: 'srcChH' }, ic('clock'), 'Freshness'),
    el('p', { class: 'src-how', text: 'Line = age now. Dot = built. Ring = newest data inside. Band = how old it may get before it counts as stale.' }));
  const holder = el('div', { class: 'src-chart-box' });
  chart.append(holder);
  main.append(chart);
  const draw = () => { const w = Math.round(holder.clientWidth); if (w && w !== +holder.dataset.w) { holder.dataset.w = w; holder.replaceChildren(lanes(list, now, w)); } };
  draw();
  if (typeof ResizeObserver === 'function') { let tm = 0; new ResizeObserver(() => { clearTimeout(tm); tm = setTimeout(draw, 120); }).observe(holder); }
  const cards = el('section', { class: 'src-cards', 'aria-label': 'Every source' }, list.map(card));
  main.append(cards);
}
// the knowledge base itself (the vault behind the Knowledge Universe): not one of the site's sources, shown apart
const g = db && db.graph;
if (g) {
  S.vault = { notes: g.notes, links: g.links, asof: g.asof };
  main.append(el('section', { class: 'dp-panel src-vault', 'aria-labelledby': 'srcVH' },
    el('h2', { id: 'srcVH' }, ic('knowledge'), 'Knowledge base'),
    el('a', { class: 'dp-row', href: '../graph.html' },
      el('span', { class: 'dp-grow' }, el('span', { class: 'dp-t', text: `ZEUS Brain vault: ${fmt(g.notes)} notes, ${fmt(g.links)} links, ${fmt(g.groups)} kinds` }),
        el('span', { class: 'dp-s', text: g.asof ? `data to ${g.asof} · renaissance/kgraph.json` : 'date missing · renaissance/kgraph.json' })),
      ic('chevron'))));
}
if (db && Array.isArray(db.missing) && db.missing.length) {
  main.append(el('section', { class: 'dp-panel' }, el('h2', { text: 'Not published here' }),
    el('ul', { class: 'src-miss' }, db.missing.map((m) => el('li', { text: String(m) })))));
}
const asof = (doc && doc.asof) || '';
main.append(el('p', { class: 'dp-src' }, 'Source: ', el('code', { text: fromIngest ? 'renaissance/dp/data/sources.json' : 'renaissance/databrain.json' }),
  fromIngest ? '' : ' (tools/data_brain_build.py)', asof ? ` · as of ${asof}` : ''));
S.ready = true;
