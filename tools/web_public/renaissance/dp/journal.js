// Learning Journal (dp-ingest 2026-12-14, docs/DATAPORT.md): what Olympus actually acquired, accepted, corrected, tested and left open,
// day by day, with sources and dates. Reads dp/data/journal.json (tools/dp/learn.py, from the permanent ledger
// research/dataport/ledger.jsonl). A day is the record's own date, else the commit that added its file. Indexing, not model training.
import { mountShell, load, esc, fmt, h } from './dpshell.js?v=1';
import { timeLabel } from './streamscore.js?v=1';

const { main } = mountShell({ id: 'journal' });
const doc = await load('journal');
const PAGE = 12;
const S = { kind: null, shown: PAGE };
window.DPJOURNAL = { ready: () => S.ready === true, state: S };
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const ROUTINE = new Set(['record', 'link']);
const ONE = { record: 'acquired record', link: 'accepted relationship', correction: 'correction', rejected: 'rejected hypothesis',
  discovery: 'discovery', question: 'open question' };

if (!doc || !Array.isArray(doc.days) || !doc.days.length) {
  main.append(h('div', { class: 'dp-empty' }, 'Nothing in the journal yet: <code>dp/data/journal.json</code> is missing or empty. '
    + 'It is written by <code>python tools/dp/learn.py</code> at every ship.'));
  S.ready = true;
} else {
  build();
}

function dayTitle(d) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d);
  if (!m) return d;
  const wd = WD[new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).getUTCDay()];
  return `${wd}, ${timeLabel(d)}`;
}

function kindsOf() { return doc.kinds || []; }
function label(k) { return (kindsOf().find((x) => x.id === k) || {}).label || k; }
function srcName(id) { return (doc.names && doc.names[id]) || id; }

function build() {
  const T = doc.totals || {};
  const knowledge = Object.entries(T).filter(([k]) => !ROUTINE.has(k)).reduce((a, [, n]) => a + n, 0);
  const intro = h('section', { class: 'dp-panel jr-intro', 'aria-label': 'Totals' });
  intro.innerHTML = `<p class="dp-kicker">Permanent ledger · ${fmt(doc.days.length)} days</p>
    <p class="jr-lead"><b class="dp-num">${fmt(T.record)}</b> records indexed, <b class="dp-num">${fmt(T.link)}</b> relationships accepted and
    <b class="dp-num">${fmt(knowledge)}</b> research events (tests, corrections, findings, open questions), from ${esc(timeLabel(doc.days[doc.days.length - 1].d))}
    to ${esc(timeLabel(doc.days[0].d))}.</p>`;
  const chips = h('div', { class: 'jr-kinds', role: 'group', 'aria-label': 'Show' });
  const all = h('button', { type: 'button', class: 'jr-kind', 'data-k': '', 'aria-pressed': 'true' }, `<span class="jr-kn dp-num">${fmt(doc.days.length)}</span><span class="jr-kl">All days</span>`);
  chips.append(all);
  kindsOf().forEach((k) => {
    const n = T[k.id] || 0;
    const b = h('button', { type: 'button', class: `jr-kind k-${esc(k.id)}`, 'data-k': k.id, 'aria-pressed': 'false', title: k.what, disabled: n ? null : true },
      `<span class="jr-kn dp-num">${fmt(n)}</span><span class="jr-kl">${esc(k.label)}</span>`);
    chips.append(b);
  });
  chips.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-k]');
    if (!b || b.disabled) return;
    S.kind = b.dataset.k || null;
    S.shown = PAGE;
    chips.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String((x.dataset.k || null) === S.kind)));
    renderDays();
  });
  intro.append(chips);
  intro.append(h('p', { class: 'jr-note' }, 'Learned means: Olympus counted, checked, classified, de-duplicated and linked these records from its authorized sources. It is indexing, not model training. A day is the record\'s own date, else the date its file entered the repo.'));
  main.append(intro);

  // the strip: events per day (newest 120 days of the ledger), knowledge events marked; tap a day to jump to it
  const strip = h('button', { type: 'button', class: 'jr-strip', 'aria-label': 'Events per day: tap a day to jump to it' });
  const cv = h('canvas', { 'aria-hidden': 'true' });
  strip.append(cv);
  const sl = h('p', { class: 'jr-strip-l' });
  main.append(h('section', { class: 'dp-panel jr-stripbox' }, '<h2>Day by day</h2>'));
  main.lastChild.append(strip, sl);
  strip.addEventListener('click', (e) => {
    const r = cv.getBoundingClientRect();
    const d = S.stripDays;
    if (!d || !d.length) return;
    const i = Math.max(0, Math.min(d.length - 1, Math.floor(((e.clientX - r.left) / r.width) * d.length)));
    jumpTo(d[i]);
  });
  S.strip = { cv, sl };

  const list = h('div', { class: 'jr-days' });
  const more = h('button', { type: 'button', class: 'dp-btn jr-more' });
  more.addEventListener('click', () => { S.shown += PAGE; renderDays(); });
  main.append(list, more);
  main.append(h('p', { class: 'dp-src' }, `Source: <code>dp/data/journal.json</code> from <code>tools/dp/learn.py</code>; the permanent history is <code>research/dataport/ledger.jsonl</code> with a report per day in <code>research/dataport/reports/</code> · as of ${esc(doc.asof || 'unknown')}`));
  S.list = list;
  S.more = more;
  drawStrip();
  if (typeof ResizeObserver === 'function') {
    let lw = 0;
    new ResizeObserver(() => { const w = Math.round(strip.clientWidth); if (w !== lw) { lw = w; drawStrip(); } }).observe(strip);
  }
  renderDays();
  const hash = decodeURIComponent((location.hash || '').slice(1));
  if (/^\d{4}-\d{2}-\d{2}$/.test(hash)) jumpTo(hash);
  S.ready = true;
}

function visibleDays() {
  return doc.days.filter((d) => !S.kind || (d.n && d.n[S.kind]));
}

function drawStrip() {
  const { cv, sl } = S.strip;
  const W = Math.max(200, Math.round(cv.parentElement.clientWidth - 2));
  const H = 64;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  cv.width = W * dpr;
  cv.height = H * dpr;
  cv.style.width = `${W}px`;
  cv.style.height = `${H}px`;
  const ctx = cv.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);
  // newest 120 calendar days ending at the newest day: a day with no events is an empty slot (missing, never drawn as 0 height)
  const end = doc.days[0].d;
  const byD = new Map(doc.days.map((d) => [d.d, d]));
  const N = Math.min(120, Math.max(30, Math.floor(W / 3)));
  const days = [];
  const e = Date.UTC(+end.slice(0, 4), +end.slice(5, 7) - 1, +end.slice(8, 10));
  for (let i = N - 1; i >= 0; i--) days.push(new Date(e - i * 86400000).toISOString().slice(0, 10));
  S.stripDays = days;
  const tot = (d) => Object.values(d.n || {}).reduce((a, n) => a + n, 0);
  const max = Math.max(1, ...days.map((d) => (byD.has(d) ? tot(byD.get(d)) : 0)));
  const bw = W / N;
  ctx.strokeStyle = 'rgba(138,149,163,.18)';
  ctx.beginPath();
  ctx.moveTo(0, H - 10.5);
  ctx.lineTo(W, H - 10.5);
  ctx.stroke();
  days.forEach((d, i) => {
    const r = byD.get(d);
    const x = i * bw + bw / 2;
    if (!r) return;
    const hh = 4 + (H - 22) * Math.sqrt(tot(r) / max);
    const sel = S.kind ? (r.n[S.kind] || 0) : tot(r);
    ctx.strokeStyle = sel ? 'rgba(141,215,234,.75)' : 'rgba(141,215,234,.18)';
    ctx.lineWidth = Math.max(0.8, Math.min(2, bw * 0.5));
    ctx.beginPath();
    ctx.moveTo(x, H - 11);
    ctx.lineTo(x, H - 11 - hh);
    ctx.stroke();
    const kn = Object.entries(r.n || {}).filter(([k]) => !ROUTINE.has(k)).reduce((a, [, n]) => a + n, 0);
    if (kn && (!S.kind || r.n[S.kind])) {   // research events that day: a small bright node on top
      ctx.fillStyle = '#d8f8ff';
      ctx.beginPath();
      ctx.arc(x, H - 13 - hh, 1.5, 0, Math.PI * 2);
      ctx.fill();
    }
  });
  ctx.fillStyle = '#5d6773';
  ctx.font = '10px Inter, -apple-system, "Segoe UI", Roboto, sans-serif';
  ctx.textBaseline = 'bottom';
  ctx.fillText(timeLabel(days[0]), 0, H);
  const lt = timeLabel(days[days.length - 1]);
  ctx.fillText(lt, W - ctx.measureText(lt).width, H);
  const active = days.filter((d) => byD.has(d)).length;
  sl.textContent = `${active} of the last ${N} days have ledger events; a bright node marks a day with research events (tests, corrections, findings, questions). Empty slots: nothing was recorded that day.`;
}

function jumpTo(d) {
  const vis = visibleDays();
  let i = vis.findIndex((x) => x.d === d);
  if (i < 0) {   // the nearest older day that has events under the current filter
    i = vis.findIndex((x) => x.d < d);
    if (i < 0) return;
  }
  if (i >= S.shown) { S.shown = Math.ceil((i + 1) / PAGE) * PAGE; renderDays(); }
  const el = document.getElementById(`d-${vis[i].d}`);
  if (el) {
    el.scrollIntoView({ behavior: document.documentElement.dataset.dpMotion === 'full' ? 'smooth' : 'auto', block: 'start' });
    el.classList.add('jr-hit');
    setTimeout(() => el.classList.remove('jr-hit'), 1200);
  }
}

function countsLine(n) {
  return kindsOf().filter((k) => n[k.id]).map((k) => `${fmt(n[k.id])} ${esc(n[k.id] === 1 && ONE[k.id] ? ONE[k.id] : label(k.id).toLowerCase())}`).join(' · ');
}

function renderDays() {
  const vis = visibleDays();
  S.list.textContent = '';
  vis.slice(0, S.shown).forEach((d) => S.list.append(dayCard(d)));
  if (!vis.length) S.list.append(h('div', { class: 'dp-empty', text: 'No day has this kind of event yet.' }));
  const left = vis.length - S.shown;
  S.more.hidden = left <= 0;
  S.more.textContent = left > 0 ? `Show ${Math.min(PAGE, left)} more days (${fmt(left)} older)` : '';
  if (S.strip) drawStrip();
}

function dayCard(d) {
  const art = h('article', { class: 'dp-panel jr-day', id: `d-${d.d}` });
  const srcs = Object.entries(d.by_src || {}).sort((a, b) => b[1] - a[1]).map(([s, n]) => `${esc(srcName(s))} ${fmt(n)}`).join(' · ');
  art.innerHTML = `<header class="jr-dh"><h2>${esc(dayTitle(d.d))}</h2><p>${countsLine(d.n || {})}</p></header>
    <p class="jr-srcs">Sources: ${srcs || '—'}</p>`;
  const items = d.items;
  if (!items) {
    art.append(h('p', { class: 'jr-old' }, `Older day: counts only here. The full list is in <code>${esc(d.report)}</code>.`));
    return art;
  }
  const order = S.kind ? [S.kind] : kindsOf().map((k) => k.id);
  order.forEach((k) => {
    const rows = items[k];
    if (!rows || !rows.length) return;
    const n = (d.n || {})[k] || rows.length;
    const sec = h('section', { class: `jr-sec k-${k}` });
    let head = `<h3><i class="jr-dot"></i>${esc(label(k))} <span class="dp-num">${fmt(n)}</span></h3>`;
    if (k === 'record' && d.more && d.more.record_by_class) {
      head += `<p class="jr-cls">${Object.entries(d.more.record_by_class).map(([c, m]) => `${fmt(m)} ${esc(c)}`).join(' · ')}</p>`;
    }
    sec.innerHTML = head;
    const ul = h('ul', { class: 'jr-items' });
    rows.forEach((r) => {
      const li = h('li');
      const title = k === 'link' ? `${esc(r.title || r.id)} <span class="jr-arrow">↔</span> ${esc(r.bt || r.b)}` : esc(r.title || r.id);
      const meta = [srcName(r.s), r.t && r.t.length > 10 ? timeLabel(r.t) : null, r.c && k === 'record' ? r.c : null].filter(Boolean).map(esc).join(' · ');
      li.innerHTML = `<span class="jr-t">${title}</span>${r.o ? `<span class="jr-o">${esc(r.o)}</span>` : ''}<span class="jr-m">${meta} · <code>${esc(r.id)}</code></span>`;
      ul.append(li);
    });
    sec.append(ul);
    const extra = d.more && d.more[k];
    if (extra) sec.append(h('p', { class: 'jr-moreline' }, `… and ${fmt(extra)} more in <code>${esc(d.report)}</code>`));
    art.append(sec);
  });
  return art;
}
