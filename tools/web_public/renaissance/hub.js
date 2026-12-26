// THE HUB SHELL (hub.html?id=<registry id>). Contract for a hub's own module: intel/README.md. Text only, never markup from data.
// Test hook: window.HUBPAGE (ready, id, own, error).
import core, { RANGES } from './intel/core.js?v=1';
const $ = (s) => document.getElementById(s), { h, icon, fmt } = core, q = new URLSearchParams(location.search), id = q.get('id') || q.get('h') || location.hash.slice(1) || 'olympus-overview';
const S = window.HUBPAGE = { ready: false, id, own: false, error: '' };
const STATE = { live: 'Live: it runs on real data now', partial: 'Partly live', needs: 'Waiting for data', planned: 'Planned' };
let hub = null, mod = null, compare = false, alive = 0;

const go = (to) => { if (/^[\w-]+$/.test(to)) core.hub(to).then((x) => { location.href = x ? core.hubHref(x) : core.url('renaissance/data.html'); }); else location.href = core.url(to); };
/** ask from anywhere in a hub: d-mind's ask bar when it is there, else JARVIS's own page with the question */
async function ask(text) {
  text = String(text || '').trim();
  try { const m = await import('./intel/ask.js'), f = m.default && (m.default.open || m.default.ask) || m.open || m.ask; if (f) { await f.call(m.default || m, { text, hub, core, range: core.range, go }); return; } } catch (e) { /* not there: the JARVIS page answers */ }
  location.href = `more.html${text ? '?q=' + encodeURIComponent(`${hub ? hub.name + ': ' : ''}${text}`) : ''}`;
}
const ctx = () => ({ core, hub, range: core.range, compare, ask, go, head, wide: (on) => $('hbMain').toggleAttribute('data-wide', on !== false) });
/** a module may replace the line under the name with today's own sentence, and the state line */
function head({ line, state, note } = {}) { if (line) $('hbLine').textContent = line; if (state) $('hbState').dataset.state = state; if (note) $('hbState').textContent = note; }

function accent(cat) {
  const paint = () => { const light = document.documentElement.dataset.scheme === 'light', c = light ? cat.cl : cat.c, s = document.documentElement.style; s.setProperty('--ix-acc', c); s.setProperty('--hs-acc', c); s.setProperty('--ix-on', light ? 'white' : 'black'); };
  paint(); new MutationObserver(paint).observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });
}

/* ------------------------------------------------------------------ range + compare */
function rangeBar() {
  const box = $('hbRange'), chips = h('div', { class: 'ix-chips', role: 'group', 'aria-label': 'Time range' }), a = h('input', { type: 'date', 'aria-label': 'From' }), b = h('input', { type: 'date', 'aria-label': 'To' }), dates = h('div', { class: 'hb-dates', hidden: true }, a, b);
  const mark = () => { for (const c of chips.children) c.setAttribute('aria-pressed', c.dataset.k === 'cmp' ? compare : c.dataset.k === core.range.key); };
  for (const [k, l] of RANGES) chips.append(h('button', { type: 'button', class: 'ix-chip', 'data-k': k, text: l, onclick: () => { if (k === 'custom') { dates.hidden = false; a.value = a.value || core.addDays(core.today(), -13); b.value = b.value || core.today(); core.setRange('custom', a.value, b.value); } else { dates.hidden = true; core.setRange(k); } mark(); draw(); } }));
  chips.append(h('button', { type: 'button', class: 'ix-chip', 'data-k': 'cmp', text: 'Compare', onclick: () => { compare = !compare; mark(); draw(); } }));
  for (const i of [a, b]) i.addEventListener('change', () => { if (a.value && b.value) { core.setRange('custom', a.value, b.value); draw(); } });
  if (core.range.key === 'custom') { dates.hidden = false; a.value = core.range.from; b.value = core.range.to; }
  box.replaceChildren(chips, dates); box.hidden = false; mark();
}

/* ------------------------------------------------------------------ the body: the hub's own page, else its registry row */
async function draw() {
  const me = ++alive, box = $('hbBody');
  if (mod) {
    try { if (mod.update && S.own) { await mod.update(ctx()); return; } if (S.own && mod.unmount) mod.unmount(); box.replaceChildren(); S.own = true; await mod.mount(box, ctx()); return; } catch (e) { S.error = String(e && e.stack || e); S.own = false; try { if (mod.unmount) mod.unmount(); } catch (x) { /* */ } mod = null; box.replaceChildren(); }
  }
  const frag = await fromRegistry(); if (me === alive) box.replaceChildren(...frag);
}
/** 'was 412 the 30 days before (+8%)' */
function deltaWords(m) { const c = core.compare(m); if (!c) return ''; const u = (v) => fmt.value(Math.abs(v) >= 100 ? Math.round(v) : Math.round(v * 100) / 100, m.unit); return `${core.range.label}: ${c.what} ${u(c.now)}, before that ${u(c.was)}${c.pct != null && Math.abs(c.pct) < 1000 ? ` (${fmt.signed(Math.round(c.pct))}%)` : ''}`; }
async function fromRegistry() {
  const out = [], ms = await core.metrics(hub.metrics), have = ms.filter((m) => m.value != null), rest = ms.filter((m) => m.value == null), cut = (m) => { const s = core.inRange(m.series); return s.length > 2 ? s : []; };
  const lead = have.find((m) => cut(m).length) || have[0];
  if (hub.state === 'needs' || !have.length) out.push(needs());
  const nums = h('div', {});
  if (lead) {
    const s = cut(lead), d = compare ? deltaWords(lead) : '';
    nums.append(h('div', { class: 'hb-lead' }, h('button', { type: 'button', onclick: () => core.source(lead.id), 'aria-label': `${lead.label}: ${lead.text}. Where it comes from` }, h('span', { class: 'ix-k', text: lead.label }), h('b', { class: `ix-big${lead.tone ? ' ix-' + lead.tone : ''}`, text: lead.text }), h('small', { text: [core.KINDS[lead.kind], lead.at ? fmt.ago(lead.at) : '', lead.note && lead.note[0].toUpperCase() + lead.note.slice(1)].filter(Boolean).join('. ') }), d ? h('small', { text: d }) : null),
      s.length ? core.spark(s, { h: 90, zero: s.some((p) => p[1] < 0), label: `${lead.label}, ${core.range.label}` }) : null, s.length ? h('p', { class: 'hb-axis' }, h('span', { text: fmt.day(s[0][0]) }), h('span', { text: fmt.day(s[s.length - 1][0]) })) : lead.series.length > 2 ? h('small', { text: `No points in ${core.range.label.toLowerCase()}. The history runs ${fmt.day(lead.series[0][0])} to ${fmt.day(lead.series[lead.series.length - 1][0])}.` }) : null));
    const more = have.filter((m) => m !== lead); if (more.length) nums.append(h('div', { class: 'ix-stats' }, more.map((m) => { const el = core.stat(m.id), w = compare ? deltaWords(m) : ''; if (w) el.append(h('small', { class: 'ix-stat-s', text: w })); return el; })));
  }
  const feed = h('div', {}), areas = hub.areas.length ? hub.areas : null, all = await core.events({ from: core.range.from, to: core.range.to, area: areas, limit: 200 }), own = /^(olympus|jarvis)$/.test(hub.cat) ? all : all.filter((e) => e.src !== 'Project history'), ev = own.slice(0, 9);   // a market or money hub shows its own news, not how the site was built
  if (ev.length) feed.append(h('section', { class: 'ix-sec' }, h('h2', { class: 'ix-h', text: 'What happened' }), h('ul', { class: 'ix-feed' }, ev.map((e) => { const t = [h('b', { text: e.title }), h('small', { text: `${fmt.when(e.t)}. ${e.src}${e.note ? '. ' + e.note : ''}` })]; return h('li', { 'data-w': e.w || 1 }, e.href ? h('a', { href: core.url(e.href) }, t) : t); }))));
  out.push(h('div', { class: lead && ev.length ? 'hb-two' : '' }, nums, feed));
  if (rest.length && have.length) out.push(h('section', { class: 'ix-sec' }, h('h2', { class: 'ix-h', text: 'Not there yet' }), h('div', { class: 'ix-rows' }, rest.map((m) => h('button', { type: 'button', class: 'ix-row', onclick: () => core.source(m.id) }, h('b', { text: m.label }), h('small', { text: m.need }))))));
  return out;
}
function needs() { return h('div', { class: 'ix-needs' }, h('b', { text: hub.needs ? 'Waiting for data' : 'Nothing to show yet' }), h('p', { text: hub.needs ? `Needs: ${hub.needs[0].toLowerCase() + hub.needs.slice(1)}. Once that is there, this page shows: ${hub.line[0].toLowerCase() + hub.line.slice(1)}.` : 'Its files did not load. Try again when you are online.' })); }

/* ------------------------------------------------------------------ sources, notes, pins */
async function more() {
  const ms = await core.metrics(hub.metrics), ta = h('textarea', { rows: 3, placeholder: 'Write a note. It stays on this phone.', 'aria-label': 'A note on this hub' }), pinned = () => core.prefs.isPinned('hub', hub.id);
  const pinB = h('button', { type: 'button', class: 'ix-btn', text: pinned() ? 'Unpin this hub' : 'Pin to my workspace', onclick: () => { core.prefs.pin({ type: 'hub', id: hub.id }); pinB.textContent = pinned() ? 'Unpin this hub' : 'Pin to my workspace'; } });
  const close = core.sheet(hub.name, h('div', { class: 'ix-row-btns' }, pinB, h('button', { type: 'button', class: 'ix-btn', text: 'Save its numbers', onclick: () => save(ms) })),
    h('div', { class: 'ix-row-btns' }, ta, h('button', { type: 'button', class: 'ix-btn', 'data-main': true, text: 'Save note', onclick: () => { if (core.prefs.note(hub.id, ta.value)) { close(); notes(); } } })),
    h('h3', { class: 'ix-day', text: 'Where the numbers come from' }), h('div', { class: 'ix-rows' }, ms.map((m) => h('button', { type: 'button', class: 'ix-row', onclick: () => core.source(m.id) }, h('b', { text: m.label }), h('small', { text: [m.source && m.source.name, m.value == null ? m.need : core.KINDS[m.kind]].filter(Boolean).join('. ') }), h('em', { text: m.at ? fmt.ago(m.at) : '' })))),
    h('p', { class: 'ix-quiet', style: { 'padding-top': '14px' }, text: hub.perm === 'phone' ? 'This hub also reads what is on this phone. That part never leaves it.' : 'Everything here comes from public files of the site.' }));
}
/** his numbers as a file: only what this phone may show, private ones marked */
function save(ms) {
  const cell = (v) => `"${String(v ?? '').replace(/"/g, '""').replace(/^([=+@-])/, "'$1")}"`, rows = [['number', 'value', 'kind', 'updated', 'source', 'private']].concat(ms.map((m) => [m.label, m.value == null ? '' : m.text, core.KINDS[m.kind], m.at, m.source && m.source.name, m.private ? 'yes' : 'no']));
  const a = h('a', { href: URL.createObjectURL(new Blob([rows.map((r) => r.map(cell).join(',')).join('\n')], { type: 'text/csv' })), download: `${hub.id}-${core.today()}.csv` }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
function notes() {
  const l = core.prefs.notes(hub.id); $('hbNotes').hidden = !l.length;
  $('hbNotesL').replaceChildren(...l.map((n) => h('li', {}, h('div', {}, h('p', { text: n.text }), h('small', { text: fmt.when(n.t) })), h('button', { type: 'button', class: 'ix-x', 'aria-label': 'Delete this note', onclick: () => { core.prefs.dropNote(hub.id, n.id); notes(); } }, icon('x')))));
}

async function start() {
  hub = await core.hub(id); const reg = await core.registry();
  if (!hub) { $('hbName').textContent = 'No such hub'; $('hbLine').textContent = 'Open Data and pick one from there.'; S.ready = true; return; }
  if (hub.href) { location.replace(core.hubHref(hub)); return; }
  const cat = reg.categories.find((c) => c.id === hub.cat); accent(cat);
  document.title = `${hub.name} · Olympus`; $('hbName').textContent = hub.name; $('hbLine').textContent = hub.line; $('hbCrumb').textContent = cat.name;
  $('hbState').dataset.state = hub.state; $('hbState').textContent = STATE[hub.state] + (hub.needs && hub.state !== 'live' ? `. Still needs: ${hub.needs[0].toLowerCase() + hub.needs.slice(1)}` : '');
  $('hbQ').placeholder = `Ask about ${/^(JARVIS|NQ|AI|The )/.test(hub.name) ? hub.name : hub.name.toLowerCase()}`;
  const fav = () => { const on = core.prefs.isFav(id); $('hbFav').setAttribute('aria-pressed', on); $('hbFav').setAttribute('aria-label', on ? 'Remove from favorites' : 'Add to favorites'); };
  $('hbFav').addEventListener('click', () => { core.prefs.fav(id); fav(); }); fav();
  $('hbMore').addEventListener('click', more); $('hbAsk').addEventListener('submit', (e) => { e.preventDefault(); ask($('hbQ').value); });
  if (history.length > 1 && /\/renaissance\/(data|hub|observatory)\.html/.test(document.referrer)) $('hbBack').addEventListener('click', (e) => { e.preventDefault(); history.back(); });
  if (q.get('range')) core.range = core.makeRange(q.get('range'), q.get('from'), q.get('to'));
  core.prefs.visit(id); mod = await core.module(hub); if (!mod || mod.range !== false) rangeBar();
  await draw(); notes();
  const links = reg.hubs.filter((x) => hub.links.includes(x.id) || (x.links.includes(id) && x.cat !== hub.cat)).slice(0, 6); $('hbLinks').hidden = !links.length;
  $('hbLinksL').replaceChildren(...links.map((x) => h('a', { class: 'ix-row', href: core.hubHref(x) }, h('b', { text: x.name }), h('small', { text: x.line }), h('em', {}, icon('go')))));
  S.ready = true;
}
start().catch((e) => { S.error = String(e && e.stack || e); S.ready = true; $('hbName').textContent = 'This hub did not open'; $('hbLine').textContent = 'Its files did not load. Try again in a moment.'; });
