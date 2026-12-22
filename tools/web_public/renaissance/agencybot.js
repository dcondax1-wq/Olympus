// The Agency tab (renaissance/agency.html): the nightly agency bot's REAL numbers from ./agency_bot.json (agency/bot.py writes it:
// counts, $ totals, offers, next steps, top leads by business name only). Text only: every value goes in through textContent, never
// as markup; a link is made only from an https address. The owner's Approve / Skip taps stay in this browser ('agency.bot.v1') until
// "Export my decisions" hands them to `python -m agency.bot import <file>` on the PC. No other network call, nothing is sent from here.
import * as C from './agencybotcore.js?v=1';

const $ = (id) => document.getElementById(id);
let MODEL = null;
const SHOW = { queue: 3, top: 3 };          // long lists start short (phone first; design wave 12-22: 3 each); 'Show all' opens them
const OPEN = { queue: false, top: false };

function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v;
    else if (k === 'text') e.textContent = v;
    else e.setAttribute(k, v === true ? '' : String(v));
  }
  for (const k of kids.flat()) {
    if (k == null || k === false) continue;
    e.append(k instanceof Node ? k : document.createTextNode(String(k)));
  }
  return e;
}
const setText = (id, t) => { const e = $(id); if (e) e.textContent = t; };

function readStore() {
  try { return C.parseStore(localStorage.getItem(C.STORE_KEY)); } catch (_) { return C.parseStore(null); }
}
function writeStore(st) {
  try { localStorage.setItem(C.STORE_KEY, JSON.stringify(st)); return true; } catch (_) { return false; }
}

async function load() {
  const ac = typeof AbortController === 'function' ? new AbortController() : null;
  const timer = ac ? setTimeout(() => ac.abort(), 12000) : 0;
  try {
    const r = await fetch('./agency_bot.json', { cache: 'no-cache', ...(ac ? { signal: ac.signal } : {}) });
    return r.ok ? await r.json() : null;
  } catch (_) {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

// ---------------------------------------------------------------------------------------------- sections
function renderStatus(m) {
  const main = $('ab-status-main'), sub = $('ab-status-sub'), box = $('ab-status');
  if (!m.ok) {
    box.className = 'ab-status empty';
    main.textContent = 'The agency bot has not published data yet.';
    sub.hidden = false;
    sub.textContent = 'It writes this page\'s numbers every night (python tools/agency_bot.py). Nothing here is a sample: until it runs, there is nothing to show.';
    return;
  }
  box.className = 'ab-status' + (m.status === 'stale' ? ' stale' : '');
  main.textContent = (m.status === 'stale' ? 'Last run: ' : 'Updated ') + m.madeText + ' (' + m.ageText + ') \u00b7 ' + m.area.label;
  sub.hidden = false;
  sub.textContent = m.status === 'stale'
    ? 'These numbers are more than ' + C.STALE_HOURS + ' hours old: the nightly run may have stopped.'
    : (m.area.about ? 'Area: ' + m.area.about + '.' : '');
  if (!sub.textContent) sub.hidden = true;
}

function renderKpis(m) {
  const mo = m.money, p = m.pipeline;
  setText('k-collected', C.money(mo.collected));
  setText('k-collected-cap', (mo.thisMonth != null ? C.money(mo.thisMonth) + ' this month' : 'this month unknown') + (m.goal ? ' \u00b7 goal ' + C.money(m.goal) + '/mo' : ''));
  setText('k-mrr', C.money(mo.mrr));
  setText('k-clients', String(mo.clients));
  setText('k-clients-cap', mo.clients ? 'paying clients' : (mo.source || 'no one signed yet'));
  setText('k-pipe', C.money(p.firstYear));
  setText('k-pipe-cap', 'first year, if all ' + p.open + ' open leads signed \u00b7 forecast ' + C.money(p.forecast) + ' (not money)');
  const pill = $('ab-pill');
  pill.textContent = mo.clients ? C.plural(mo.clients, 'client') : 'Pre-launch';
  pill.className = 'm-pill ' + (mo.clients ? 'live' : 'pre');
  setText('ab-sub', 'Websites for local businesses in the ' + m.area.label + '. The bot finds them every night; you approve and send.');
}

function renderPipeline(m) {
  const p = m.pipeline;
  setText('pipe-cap', C.plural(p.open, 'open lead') + ' \u00b7 ' + C.plural(p.waiting, 'draft') + ' waiting for your OK');
  const ol = $('ab-stages');
  ol.replaceChildren(...m.main.map((s) => h('li', { class: 'ab-stage' + (s.n ? '' : ' zero') },
    h('span', { class: 'ab-stage-name', text: s.label }),
    h('span', { class: 'ab-stage-bar', 'aria-hidden': 'true' }, h('i', { style: 'width:' + s.pct + '%' })),
    h('span', { class: 'ab-stage-n', text: String(s.n) }),
    h('span', { class: 'ab-stage-usd', text: s.usd ? C.money(s.usd) : '$0' }))));
  setText('pipe-other', 'Skipped ' + m.skipped + ' \u00b7 Do not contact ' + m.dnc + '. Dollar figures are the first year (setup + 12 months) of the package each lead fits.');
  setText('pipe-ias', C.money(p.firstYear) + ' in the first year (' + C.money(p.setup) + ' setup + ' + C.money(p.monthly) + '/mo)');
  setText('pipe-forecast', 'Forecast: ' + C.money(p.forecast) + '. ' + (p.note || 'A forecast, not money.'));
}

function renderSteps(m) {
  setText('steps-cap', m.stepsDone + ' of ' + m.steps.length + ' done');
  $('steps-bar').style.width = (m.steps.length ? Math.round((m.stepsDone / m.steps.length) * 100) : 0) + '%';
  $('ab-steps').replaceChildren(...m.steps.map((s, i) => h('li', { class: 'ab-step' + (s.done ? ' done' : '') + (s.now ? ' now' : '') },
    h('span', { class: 'ab-step-n', 'aria-hidden': 'true', text: s.done ? '\u2713' : String(i + 1) }),
    h('span', { class: 'ab-step-t' }, s.done ? h('span', { class: 'sr-only', text: 'Done: ' }) : null, s.now ? h('span', { class: 'sr-only', text: 'Now: ' }) : null, s.text),
    s.now ? h('span', { class: 'm-who you', text: 'Now' }) : h('span', { class: 'ab-step-pad', 'aria-hidden': 'true' }))));
}

function more(id, key, n, show, word) {
  const b = $(id);
  b.hidden = n <= show;
  b.textContent = OPEN[key] ? 'Show fewer' : 'Show all ' + n + ' ' + word;
  b.setAttribute('aria-expanded', OPEN[key] ? 'true' : 'false');
}

function siteChip(it) { return h('span', { class: 'ab-chip ' + it.siteTone, text: it.siteWord }); }

function renderQueue(m) {
  const st = readStore();
  const c = C.decisionCounts(st, m.queue);
  setText('queue-cap', m.queue.length ? (c.open + ' to decide \u00b7 ' + c.approve + ' approved \u00b7 ' + c.skip + ' skipped (on this device)') : 'Nothing waiting. The bot adds the best new leads every night.');
  setText('queue-sheet', (m.privateSheet || 'data/agency_bot/today.html').split(' (')[0]);
  const rdy = $('queue-ready');
  rdy.hidden = m.senderReady || !m.queue.length;
  rdy.textContent = 'Not ready to send yet: every email needs your name, agency name, email and postal address (agency/config.json on the PC). You can still approve and call.';
  const ul = $('ab-queue');
  const rows = OPEN.queue ? m.queue : m.queue.slice(0, SHOW.queue);
  ul.replaceChildren(...rows.map((q) => {
    const d = st.decisions[q.id];
    const meta = [q.town, q.trade].filter(Boolean).join(' \u00b7 ');
    const row = h('li', { class: 'ab-q' + (d ? ' decided ' + d.s : ''), 'data-id': q.id },
      h('div', { class: 'ab-q-main' },
        h('p', { class: 'ab-q-name', text: q.name }),
        h('p', { class: 'ab-q-meta', text: meta }),
        h('p', { class: 'ab-q-tags' }, siteChip(q), h('span', { class: 'ab-chip gray', text: q.channelWord }),
          q.package ? h('span', { class: 'ab-chip gray', text: q.package }) : null,
          q.ready ? h('span', { class: 'ab-chip green', text: 'Ready to send' }) : null),
        q.why.length ? h('ul', { class: 'ab-why' }, ...q.why.map((w) => h('li', { text: w }))) : null,
        q.domain ? h('p', { class: 'ab-lead-web' }, 'Website: ', q.href ? h('a', { class: 'ab-web', href: q.href, rel: 'noopener noreferrer', target: '_blank', text: q.domain }) : h('span', { class: 'ab-web plain', text: q.domain })) : null,
        h('p', { class: 'ab-q-next', text: d ? (d.s === 'approve' ? 'Approved on this device. Export, then send it from your own email or phone.' : 'Skipped on this device.') : q.next })),
      h('div', { class: 'ab-q-act' }, d
        ? [h('span', { class: 'ab-done ' + d.s, text: d.s === 'approve' ? 'Approved' : 'Skipped' }),
           h('button', { class: 'ab-btn ab-btn-3', type: 'button', 'data-act': 'undo', 'data-id': q.id, 'aria-label': 'Undo for ' + q.name, text: 'Undo' })]
        : [h('button', { class: 'ab-btn ab-btn-1', type: 'button', 'data-act': 'approve', 'data-id': q.id, 'aria-label': 'Approve ' + q.name, text: 'Approve' }),
           h('button', { class: 'ab-btn ab-btn-2', type: 'button', 'data-act': 'skip', 'data-id': q.id, 'aria-label': 'Skip ' + q.name, text: 'Skip' })]));
    return row;
  }));
  more('queue-more', 'queue', m.queue.length, SHOW.queue, 'drafts');
  const any = Object.keys(st.decisions).length;
  const ex = $('ab-export');
  ex.disabled = !any;
  ex.textContent = any ? 'Export my decisions (' + any + ')' : 'Export my decisions';
}

function renderTop(m) {
  setText('top-cap', m.top.length ? 'Ranked by what they are likely to pay and how much they need a site. Search the name on Google before you call.' : 'No leads yet.');
  more('top-more', 'top', m.top.length, SHOW.top, 'top leads');
  $('ab-top').replaceChildren(...(OPEN.top ? m.top : m.top.slice(0, SHOW.top)).map((t, i) => {
    const meta = [t.town, t.trade].filter(Boolean).join(' \u00b7 ');
    const web = t.domain ? (t.href ? h('a', { class: 'ab-web', href: t.href, rel: 'noopener noreferrer', target: '_blank', text: t.domain }) : h('span', { class: 'ab-web plain', text: t.domain })) : null;
    return h('li', { class: 'ab-lead' },
      h('div', { class: 'ab-lead-head' },
        h('span', { class: 'ab-rank', 'aria-hidden': 'true', text: String(i + 1) }),
        h('div', { class: 'ab-lead-title' }, h('p', { class: 'ab-lead-name', text: t.name }), h('p', { class: 'ab-lead-meta', text: meta })),
        h('span', { class: 'ab-score' }, h('b', { text: String(t.score) }), h('small', { text: 'score' }))),
      h('p', { class: 'ab-q-tags' }, siteChip(t), h('span', { class: 'ab-chip gray', text: t.stageWord }), h('span', { class: 'ab-chip gray', text: t.channelWord })),
      t.why.length ? h('ul', { class: 'ab-why' }, ...t.why.map((w) => h('li', { text: w }))) : null,
      h('p', { class: 'ab-lead-pkg' }, h('b', { text: t.package || 'Package' }), ' ' + (t.setup != null ? C.money(t.setup) : '') + (t.monthly != null ? ' + ' + C.money(t.monthly) + '/mo' : '')),
      web ? h('p', { class: 'ab-lead-web' }, 'Website: ', web) : null,
      t.next ? h('p', { class: 'ab-lead-next' }, h('b', { text: 'Next: ' }), t.next) : null);
  }));
}

function renderOffers(m) {
  $('ab-offers').replaceChildren(...m.offers.map((o) => h('article', { class: 'm-card m-offer' },
    h('h3', { class: 'm-offer-name', text: o.name }),
    h('div', { class: 'm-offer-price' }, h('span', { class: 'big', text: (o.from ? 'from ' : '') + C.money(o.setup) }), h('span', { class: 'unit', text: 'setup' })),
    h('div', { class: 'm-offer-care' }, '+ ' + C.money(o.monthly) + ' ', h('span', { text: '/ month' + (o.minMonths ? ' \u00b7 ' + o.minMonths + ' months minimum' : '') })),
    o.bestFor ? h('p', { class: 'ab-best', text: 'Best for: ' + o.bestFor }) : null,
    o.pitch ? h('p', { text: o.pitch }) : null)));
}

function renderSources(m) {
  const p = m.pool;
  setText('src-cap', 'Free, public map data. No paid lists, no logins, nobody contacted by the bot.');
  const funnel = [['Found', p.found], ['Different businesses', p.businesses], ['Can be contacted', p.eligible]];
  $('ab-funnel').replaceChildren(...funnel.map(([k, v]) => h('li', {}, h('span', { class: 'k', text: k }), h('span', { class: 'v', text: v.toLocaleString('en-US') }))),
    ...p.excluded.map((e) => h('li', { class: 'minor' }, h('span', { class: 'k', text: 'Left out: ' + e.why }), h('span', { class: 'v', text: e.n.toLocaleString('en-US') }))),
    h('li', { class: 'minor' }, h('span', { class: 'k', text: 'Websites checked tonight' }), h('span', { class: 'v', text: p.checked.tried.toLocaleString('en-US') })));
  const tot = Math.max(1, p.site.reduce((a, s) => a + s.n, 0));
  $('ab-sites').replaceChildren(...p.site.map((s) => h('li', {},
    h('span', { class: 'k', text: s.label }),
    h('span', { class: 'ab-site-bar', 'aria-hidden': 'true' }, h('i', { class: C.siteTone(s.id), style: 'width:' + (s.n ? Math.max(2, Math.round((s.n / tot) * 100)) : 0) + '%' })),
    h('span', { class: 'v', text: s.n.toLocaleString('en-US') }))));
  $('ab-sources').replaceChildren(...m.sources.map((s) => h('li', {},
    h('span', { class: 'k', text: s.label + (s.asOf ? ' (' + s.asOf + ')' : '') + (s.note ? ': ' + s.note : '') }),
    h('span', { class: 'v', text: s.rows.toLocaleString('en-US') }))));
  setText('ab-never', m.never);
  setText('ab-foot', (m.credit ? m.credit + '. ' : '') + 'Numbers from agency_bot.json (agency/bot.py), ' + m.madeText + '.');
}

function renderAll(m) {
  renderStatus(m);
  document.querySelectorAll('.ab-data').forEach((e) => { e.hidden = !m.ok; });
  if (!m.ok) return;
  renderKpis(m);
  renderPipeline(m);
  renderSteps(m);
  renderQueue(m);
  renderTop(m);
  renderOffers(m);
  renderSources(m);
}

// ---------------------------------------------------------------------------------------------- the owner's taps
function onQueueClick(e) {
  const b = e.target.closest('button[data-act]');
  if (!b || !MODEL) return;
  const id = b.getAttribute('data-id'), act = b.getAttribute('data-act');
  let st = readStore();
  st = act === 'undo' ? C.undo(st, id) : C.decide(st, id, act, new Date().toISOString());
  const saved = writeStore(st);
  const q = MODEL.queue.find((x) => x.id === id);
  renderQueue(MODEL);
  setText('ab-live', (q ? q.name + ': ' : '') + (act === 'undo' ? 'decision undone' : act === 'approve' ? 'approved' : 'skipped') + (saved ? '' : ' (this browser cannot save it)'));
  const again = document.querySelector('#ab-queue li[data-id="' + CSS.escape(id) + '"] button');
  if (again) again.focus();
}

function onExport() {
  const st = readStore();
  if (!Object.keys(st.decisions).length) return;
  const doc = C.exportDoc(st, new Date());
  const blob = new Blob([JSON.stringify(doc, null, 1) + '\n'], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = h('a', { href: url, download: C.exportName(MODEL && MODEL.day) });
  a.hidden = true;
  document.body.append(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 1000);
  setText('ab-live', 'Exported ' + C.plural(Object.keys(doc.decisions).length, 'decision'));
}

async function start() {
  $('ab-queue').addEventListener('click', onQueueClick);
  $('ab-export').addEventListener('click', onExport);
  $('queue-more').addEventListener('click', () => { OPEN.queue = !OPEN.queue; if (MODEL) renderQueue(MODEL); });
  $('top-more').addEventListener('click', () => { OPEN.top = !OPEN.top; if (MODEL) renderTop(MODEL); });
  const doc = await load();
  MODEL = C.buildModel(doc, new Date());
  renderAll(MODEL);
  window.AGENCYBOT = { ready: () => true, model: () => MODEL };
}

start().catch(() => {
  MODEL = C.buildModel(null);
  renderAll(MODEL);
  window.AGENCYBOT = { ready: () => true, model: () => MODEL };
});
