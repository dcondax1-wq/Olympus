// AEGIS research renderer (ES module): one generic renderer for every lane file (researchcore.normalize). Text only through textContent; a file link is
// shown as the repo path (never a fetch, never markup). A missing / broken file = a calm "not run yet" card, never a blank or an error.
import * as R from './researchcore.js';
// NQ Summit look (2026-12-15): the lane files still carry the old Greek lane names; the page shows plain words (display only, data untouched)
const PLAIN = [[/ATHENA market state/g, 'Market state'], [/CHRONOS data coverage/g, 'Data archive coverage'], [/AEGIS night summary/g, 'Night summary'],
  [/\s*\((?:AEGIS|ARGUS|CHRONOS|ATHENA)\)/g, ''], [/\s*\/\s*(?:CHRONOS|ARGUS|ATHENA)\b/g, ''], [/\b(?:AEGIS|Aegis)\b/g, 'audit'],
  [/\b(?:ARGUS|Argus)\b/g, 'the health watch'], [/\b(?:CHRONOS|Chronos)\b/g, 'the data archive'], [/\b(?:ATHENA|Athena)\b/g, 'the market-state lane']];
export function plain(s) { let t = String(s); for (const [re, w] of PLAIN) t = t.replace(re, w); return t; }
function h(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = plain(text); return e; }
const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); };

export async function loadLane(lane, fixture, ms) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, timer = ac ? setTimeout(() => ac.abort(), ms || 6000) : 0;
  try { const r = await fetch(R.dataUrl(lane, fixture), { cache: 'no-cache', ...(ac ? { signal: ac.signal } : {}) }); return r.ok ? R.normalize(await r.json(), lane) : null; }
  catch (_) { return null; } finally { clearTimeout(timer); }
}

export function chip(text, cls) { return h('span', 'rs-chip ' + (cls || ''), text); }

function section(title) { const s = h('section', 'rs-sec'); if (title) s.appendChild(h('h3', '', title)); return s; }

function renderTable(t) {
  const box = h('div', 'rs-tbl'); if (t.title) box.appendChild(h('h4', '', t.title));
  const scroll = h('div', 'rs-scroll'); scroll.tabIndex = 0; scroll.setAttribute('role', 'region'); scroll.setAttribute('aria-label', (t.title || 'Table') + ' (scrolls sideways inside the card)');
  const tb = h('table'); const hd = h('tr');
  for (const c of t.columns) { const th = h('th', '', c); th.scope = 'col'; hd.appendChild(th); }
  const thead = h('thead'); thead.appendChild(hd); tb.appendChild(thead);
  const body = h('tbody');
  for (const r of t.rows) { const tr = h('tr'); for (let i = 0; i < Math.max(r.length, t.columns.length); i++) tr.appendChild(h('td', '', r[i] == null ? '' : r[i])); body.appendChild(tr); }
  tb.appendChild(body); scroll.appendChild(tb); box.appendChild(scroll);
  if (!t.rows.length) box.appendChild(h('p', 'rs-note', 'No rows.'));
  return box;
}

// not run yet: calm, says where the file will appear
export function renderMissing(el, info) {
  clear(el); el.classList.add('rs-lane'); el.dataset.state = 'missing';
  const c = h('div', 'rs-empty');
  c.appendChild(h('h3', '', (info && info.name) || 'Not run yet'));
  c.appendChild(chip('Not run yet', 'info'));
  c.appendChild(h('p', '', 'This check has not produced a report yet. Nothing is shown rather than anything made up. It appears here by itself once the night run publishes its file.'));
  if (info && info.file) c.appendChild(h('p', 'rs-file', info.file));
  el.appendChild(c);
}

// el = the lane's container; env = R.normalize() result or null; opts = { name, file, fixture, now }
export function renderLane(el, env, opts) {
  opts = opts || {};
  if (!env) { renderMissing(el, { name: opts.name, file: opts.file }); return false; }
  clear(el); el.classList.add('rs-lane'); el.dataset.state = env.status; if (opts.fixture) el.dataset.fixture = '1';
  const head = h('div', 'rs-head');
  const tl = h('div', 'rs-titleline'); tl.appendChild(h('h2', '', env.title));
  const chips = h('div', 'rs-chips');
  if (opts.fixture) chips.appendChild(chip('FIXTURE, not real', 'bad'));
  if (env.verdict) chips.appendChild(chip(env.verdict, R.verdictLevel(env.verdict)));
  chips.appendChild(chip(R.STATUS_WORDS[env.status], env.status === 'done' ? 'ok' : 'warn'));
  tl.appendChild(chips); head.appendChild(tl);
  if (env.headline) head.appendChild(h('p', 'rs-headline', env.headline));
  const old = R.isOld(env.generatedMs, opts.now);
  head.appendChild(h('p', 'rs-note' + (old ? ' rs-old' : ''), (env.generated ? 'Generated ' + env.generated.replace('T', ' ').replace(/:\d\d(\.\d+)?Z?$/, ' UTC') + ' (' + R.ageText(env.generatedMs, opts.now) + ')' : 'Generated: time not given') + (old ? '. This report is more than 3 days old.' : '')));
  el.appendChild(head);

  if (env.cards.length) {
    const s = section(''); const g = h('div', 'rs-cards');
    for (const c of env.cards) { const d = h('div', 'rs-card ' + c.level); d.appendChild(h('small', '', c.label)); d.appendChild(h('b', '', c.value)); if (c.note) d.appendChild(h('span', '', c.note)); g.appendChild(d); }
    s.appendChild(g); el.appendChild(s);
  }
  for (const t of env.tables) { const s = section(''); s.appendChild(renderTable(t)); el.appendChild(s); }
  if (env.findings.length) {
    const s = section('Findings'); const cn = R.kindCounts(env.findings), sum = h('p', 'rs-note', R.KINDS.filter((k) => cn[k]).map((k) => cn[k] + ' ' + R.KIND_WORDS[k].toLowerCase()).join(' · '));
    s.appendChild(sum);
    const ul = h('ul', 'rs-finds');
    for (const f of env.findings) { const li = h('li', 'rs-find ' + f.kind); li.dataset.kind = f.kind; li.appendChild(chip(R.KIND_WORDS[f.kind], 'k-' + f.kind)); li.appendChild(h('span', '', f.text)); ul.appendChild(li); }
    s.appendChild(ul); el.appendChild(s);
  }
  if (env.next.length) { const s = section('Next steps'); const ol = h('ol', 'rs-next'); for (const n of env.next) ol.appendChild(h('li', '', n)); s.appendChild(ol); el.appendChild(s); }
  if (env.files.length) { const s = section('Full write-up'); const ul = h('ul', 'rs-files'); for (const f of env.files) ul.appendChild(h('li', '', f)); s.appendChild(ul); el.appendChild(s); }
  return true;
}
