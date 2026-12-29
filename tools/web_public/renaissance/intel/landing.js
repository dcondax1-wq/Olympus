// THE DATA PAGE'S HALL (docs/projects/DATA.md): the briefing, search, seven ways to look at every hub, and his own headquarters.
// data.html holds the ten 3D hubs, the Data room and the graph as plain links; this file puts the other rooms around them from registry.json.
// Everything on screen is text from core.js metrics (source and age on each), never markup from data. Test hook: window.LANDING.
import core, { AREAS } from './core.js?v=2';
import { about } from './wall.js?v=3';
const { h, icon, fmt, prefs } = core, $ = (s) => document.getElementById(s);
const L = window.LANDING = { ready: false, view: '', hubs: 0, brief: 0, err: '' };
const VIEWS = [['gallery', 'Hubs'], ['mine', 'Mine'], ['executive', 'Executive'], ['compact', 'Compact'], ['activity', 'Activity'], ['map', 'Map'], ['arrange', 'Arrange']];
const PINLESS = ['olympus.changes', 'market.next', 'agency.drafts', 'nq.range', 'data.fresh', 'olympus.decisions'];
let REG = { categories: [], hubs: [] }, MODS = new Set(), KIT = new Set(), view = 'gallery', turn = 0;
const by = (id) => REG.hubs.find((x) => x.id === id), low = (s) => (/^(JARVIS|NQ|AI|VIX|VXN|ATLAS|Fed|The ATLAS|Zlarior|Kalshi)/.test(s) ? s : s ? s[0].toLowerCase() + s.slice(1) : s);
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : '');
const plus = (m) => [core.KINDS[m.kind], m.at ? fmt.ago(m.at) : ''].filter(Boolean).join(', ');
const paint = (el, c) => { el.style.setProperty('--c', c.c); el.style.setProperty('--cl', c.cl); return el; };

/* ---------------------------------------------------------------- his order: categories, hubs inside one, what is folded */
const inOrder = (list, order, key = (x) => x.id) => { const at = new Map((order || []).map((id, i) => [id, i])); return list.map((x, i) => [x, at.has(key(x)) ? at.get(key(x)) : 1e4 + i]).sort((a, b) => a[1] - b[1]).map((x) => x[0]); };
/** the data hubs first (the wall), then the other rooms; his own order wins (Arrange) */
const FIRST = ['market', 'knowledge'];
const cats = () => inOrder(inOrder(REG.categories, FIRST), prefs.get('cats'));
const hubsOf = (cat) => inOrder(REG.hubs.filter((x) => x.cat === cat), prefs.get('order')[cat]);
/** with more than a hundred hubs a room is one line until he opens it (12-26); the ones he opened stay open. The wall is never shut */
const openRooms = () => prefs.get('open') || [], shut = (id) => id !== 'market' && !openRooms().includes(id);
const move = (ids, id, by1) => { const a = ids.slice(), i = a.indexOf(id), j = i + by1; if (i < 0 || j < 0 || j >= a.length) return a; [a[i], a[j]] = [a[j], a[i]]; return a; };

/* ---------------------------------------------------------------- what a hub says about itself, in one number or one line */
/** its first number nobody in this category said yet; else what it waits for */
async function says(hub, used) {
  const ms = await core.metrics(hub.metrics), have = ms.filter((m) => m.value != null), m = have.find((x) => !used.has(x.id));
  if (m) { used.add(m.id); return { m }; }
  if (hub.state === 'needs' || (ms.length && !have.length)) { const n = hub.needs || (ms[0] && ms[0].need) || ''; return { need: /^nothing in/i.test(n) ? n : n ? `Needs ${low(n)}` : 'Waiting for data' }; }
  return { m: null };
}
const star = (id) => { const b = h('button', { type: 'button', class: 'ix-x lx-star', 'aria-pressed': prefs.isFav(id), 'aria-label': `Favorite: ${by(id).name}`, onclick: () => { b.setAttribute('aria-pressed', prefs.fav(id)); yours(); } }, icon('star')); return b; };
/** a hub's own live preview when its page brings one and it comes near the screen; the number from the registry holds the place until then */
const eye = 'IntersectionObserver' in window ? new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting) { eye.unobserve(e.target); e.target.lxShow && e.target.lxShow(); } }, { rootMargin: '300px' }) : null;
function live(box, hub, keep) {   // keep: the big number stays and the preview stands under it
  if (!MODS.has(hub.id)) return;
  box.lxShow = async () => { const mod = await core.module(hub); if (!mod || !mod.preview || !box.isConnected) return; const el = h('div', { class: 'lx-live' }); try { await mod.preview(el, core); if (!el.childNodes.length || !box.isConnected || /^\s*(nothing typed|no data)/i.test(el.textContent)) return; if (keep) { const s = box.querySelector('.ix-spark'); if (s) s.remove(); box.append(el); } else box.replaceChildren(el); } catch (e) { /* the number stays */ } };
  if (eye) eye.observe(box); else box.lxShow();
}

/* ---------------------------------------------------------------- the gallery: every category is its own kind of room */
async function lead(hub, used) {
  const s = await says(hub, used), m = s.m, body = h('div', { class: 'lx-lead-b' }), cut = m ? core.inRange(m.series, core.makeRange('90d')) : [];
  body.append(...[m ? h('b', { class: 'lx-big', text: m.text }) : h('b', { class: 'lx-big lx-wait', text: s.need ? 'Waiting' : hub.name }), h('span', { class: 'lx-what', text: m ? m.label + (m.note && m.note.length < 60 ? `. ${cap(m.note)}` : '') : s.need || hub.line }), m ? h('small', { text: plus(m) }) : null, cut.length > 4 ? core.spark(cut, { h: 80, zero: cut.some((p) => p[1] < 0), label: `${m.label}, last 90 days` }) : null].filter(Boolean));
  live(body, hub, true);
  return h('a', { class: 'lx-lead', href: core.hubHref(hub), 'data-hub': hub.id }, h('span', { class: 'lx-lead-n' }, h('b', { text: hub.name }), icon('go')), body);
}
async function item(hub, used, form) {
  const s = await says(hub, used), m = s.m, name = h('b', { class: 'lx-n', text: hub.name }), v = m ? h('span', { class: `lx-v${m.tone ? ' ix-' + m.tone : ''}`, text: m.text }) : null, cut = m ? core.inRange(m.series, core.makeRange('90d')) : [];
  const sub = h('small', { text: m ? m.label : s.need || hub.line }), a = h('a', { class: `lx-item lx-${form}`, href: core.hubHref(hub), 'data-hub': hub.id, 'data-state': hub.state, 'data-wait': !m && (hub.state === 'needs' || !!s.need) });
  if (form === 'glide') { const b = h('div', { class: 'lx-rail-b' }, v || h('span', { class: 'lx-v lx-dim', text: hub.state === 'needs' || s.need ? 'Waiting' : 'Open' }), sub, cut.length > 4 ? core.spark(cut, { h: 40 }) : null); live(b, hub); a.append(name, b); }
  else a.append(name, h('small', { text: m || !s.need ? hub.line : s.need }), h('span', { class: 'lx-r' }, v ? [v, h('small', { text: m.label })] : icon('go')));
  return a;
}
async function room(cat) {
  const list = hubsOf(cat.id), used = new Set(), sec = $(`cat-${cat.id}`), box = sec.querySelector('.lx-body'); if (!box || !list.length) return;
  const deck = cat.layout === 'deck', top = /^(journal|ledger|lab)$/.test(cat.layout) ? null : await lead(list[0], used), rest = top ? list.slice(1) : list;
  // desk and report rooms: up to four windows with a hub's own live preview, then rows. Hubs that still wait for data share one quiet fold
  const win = new Set((deck ? rest : cat.layout === 'journal' ? [] : rest.filter((x) => MODS.has(x.id) && x.state !== 'needs').slice(0, 4)).map((x) => x.id)), glide = [], rows = [], wait = [];
  for (const x of rest) { let g = win.has(x.id), el = await item(x, used, g ? 'glide' : 'row'); if (g && !deck && el.dataset.wait != null) { g = false; el = await item(x, new Set(used), 'row'); } (g ? glide : el.dataset.wait != null ? wait : rows).push(el); }   // in order: a number is said once a room, by the first hub that owns it
  if (wait.length < 3 || !(rows.length + glide.length + (top ? 1 : 0))) rows.push(...wait.splice(0));
  const names = wait.map((x) => x.querySelector('.lx-n').textContent);
  box.replaceChildren(...[top, glide.length ? h('div', { class: 'lx-rail', tabindex: 0, role: 'group', 'aria-label': `${cat.name}: hubs, scroll sideways` }, glide) : null, h('div', { class: 'lx-rest' }, rows.length ? h('div', { class: 'lx-list' }, rows) : null,
    wait.length ? h('details', { class: 'hs-fold lx-wait-f' }, h('summary', {}, h('span', { text: `${wait.length} wait for data` }), h('small', { text: `${names.slice(0, 2).join(', ')}` })), h('div', { class: 'lx-list' }, wait)) : null)].filter(Boolean));
}
function head(cat) {
  const n = REG.hubs.filter((x) => x.cat === cat.id).length, b = h('button', { type: 'button', class: 'lx-head', 'aria-expanded': String(!shut(cat.id)), 'aria-controls': `cat-${cat.id}-b` }, h('span', {}, h('h2', { text: cat.name }), h('small', { text: cat.line })), h('em', { text: String(n), 'aria-label': `${n} hubs` }), icon('go'));
  b.addEventListener('click', () => { const s = openRooms(), off = s.includes(cat.id); prefs.set('open', off ? s.filter((x) => x !== cat.id) : s.concat(cat.id)); $(`cat-${cat.id}`).toggleAttribute('data-shut', off); b.setAttribute('aria-expanded', String(!off)); if (!off && !$(`cat-${cat.id}`).querySelector('.lx-lead, .lx-row, .lx-rail')) fill(cat); });
  return b;
}
/** a shut room says one number at its right, read only when it comes near the screen; its hubs are plain links already */
async function peekRoom(cat, sec) {
  const box = sec.querySelector('.lx-body'); if (!box.childNodes.length) box.append(h('div', { class: 'lx-list' }, hubsOf(cat.id).map((x) => h('a', { class: 'hs-row', href: core.hubHref(x) }, h('b', { text: x.name })))));
  const at = sec.querySelector('.lx-head em'), go = async () => { const s = await says(hubsOf(cat.id)[0], new Set()); if (s.m && at.isConnected) { at.textContent = s.m.text; at.setAttribute('aria-label', `${s.m.label}: ${s.m.text}`); at.title = s.m.label; } };
  sec.lxShow = () => go().catch(() => {}); if (eye) eye.observe(sec); else sec.lxShow();
}
const fill = (cat) => room(cat).catch((e) => { L.err = L.err || String(e); });
/** rooms in his order around the ones that are already on the page (the 3D hubs, the graph) */
async function gallery() {
  const hall = $('lxHall');
  for (const cat of cats()) {
    let sec = $(`cat-${cat.id}`);
    if (!sec) sec = h('section', { class: 'lx-cat hs-sec', id: `cat-${cat.id}` }, h('div', { class: 'ix lx-body', id: `cat-${cat.id}-b` }));
    if (!sec.querySelector('.lx-head')) { const old = sec.querySelector('[data-old-head]'); if (old) old.remove(); sec.prepend(head(cat)); sec.dataset.layout = cat.layout; paint(sec, cat); }
    sec.removeAttribute('aria-labelledby'); sec.setAttribute('aria-label', cat.name); sec.toggleAttribute('data-shut', shut(cat.id)); hall.append(sec); if (cat.id === 'market') { const r = $('lxRooms') || h('div', { class: 'ix lx-rooms', id: 'lxRooms' }, h('h2', { text: 'Your own numbers' }), h('p', { text: 'The bots, the business and the site itself' })); hall.append(r); }
  }
  films();
  for (const cat of cats()) if (cat.id !== 'market') { if (shut(cat.id)) await peekRoom(cat, $(`cat-${cat.id}`)); else await fill(cat); }
}
/** the ten picture tiles in his order: the first four stay out, the rest in the fold */
function films() { const o = prefs.get('order').market; if (!o) return; const uls = [...document.querySelectorAll('#cat-market .hs-tiles')], li = uls.flatMap((u) => [...u.children]), id = (x) => x.querySelector('a').getAttribute('href').replace(/^hubs\/|\.html$/g, ''), s = inOrder(li, o, id); uls[0].append(...s.slice(0, 4)); uls[1].append(...s.slice(4)); }

/* ---------------------------------------------------------------- favorites and the last places, one quiet line */
function yours() {
  const box = $('lxYours'), fav = prefs.get('fav').map(by).filter((x) => x && !about(x.id)), rec = prefs.get('recent').map((r) => by(r.id)).filter((x) => x && !fav.includes(x) && !about(x.id)).slice(0, 5);   // the hubs of the wall have their own strip at the top (wall.js)
  box.hidden = !(fav.length + rec.length) || (view !== 'gallery' && view !== 'mine');
  box.replaceChildren(h('div', { class: 'ix-chips' }, fav.map((x) => h('a', { class: 'ix-chip lx-fav', href: core.hubHref(x) }, icon('star'), x.name)), rec.map((x) => h('a', { class: 'ix-chip', href: core.hubHref(x), text: x.name }))));
}

/* ---------------------------------------------------------------- the briefing: five questions, answered from the files */
/** how far the newest value is from its own usual: { z, more } over the last n points */
export function odd(series, n = 60) { const v = series.slice(-n - 1, -1).map((p) => p[1]), x = series.length && series[series.length - 1][1]; if (v.length < 15) return null; const m = v.reduce((a, b) => a + b, 0) / v.length, sd = Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / v.length); return sd ? { z: (x - m) / sd, mean: m, x, n: v.length, over: v.filter((y) => y < x).length } : null; }
export async function briefing(now = core.io.now()) {
  const old = prefs.get('look'), M = Object.fromEntries((await core.metrics(['olympus.decisions', 'plan.late', 'agency.callbacks', 'agency.drafts', 'data.fresh', 'research.testing', 'nq.range', 'nq.move', 'market.vxn', 'market.gamma', 'olympus.changes', 'research.kept', 'bots.state', 'plan.today'])).map((m) => [m.id, m]));
  const since = old && Date.parse(old) ? old : new Date(now - 864e5).toISOString(), ev = (await core.events({ from: core.dayOf(since) })).filter((e) => (e.t.length > 10 ? e.t > since : e.t > core.dayOf(since))), out = [], add = (q, title, text, href, m) => out.push({ q, title, text, href, metric: m && m.id, why: m ? `${plus(m)}. ${m.source ? m.source.name : ''}` : '' });
  const d = M['olympus.decisions'], n = (m) => (m.value == null ? 0 : +m.value || 0);
  if (n(M['plan.late'])) add('Needs you', `${fmt.plural(n(M['plan.late']), 'task')} overdue`, 'Do it, move it or drop it.', 'renaissance/planner.html', M['plan.late']);
  if (n(M['agency.callbacks'])) add('Needs you', `${fmt.plural(n(M['agency.callbacks']), 'call-back')} due`, 'A lead asked to hear from you.', 'agency/', M['agency.callbacks']);
  if (n(d)) { const t = String(d.note || '').split(' / ').filter(Boolean); add('Needs you', t[0] || `${n(d)} answers`, t.length > 1 ? `Then ${fmt.plural(t.length - 1, 'more thing')} on your list.` : 'The only thing on your list.', 'renaissance/hub.html?id=priorities', d); }
  const big = ev.filter((e) => e.kind !== 'upcoming' && !/^(data)$/.test(e.kind)).sort((a, b) => (a.src === 'Project history') - (b.src === 'Project history') || (b.w || 1) - (a.w || 1) || (a.t < b.t ? 1 : -1))[0], areas = {}; for (const e of ev) areas[e.area] = (areas[e.area] || 0) + 1;
  const top = Object.entries(areas).sort((a, b) => b[1] - a[1]).slice(0, 2).map(([k]) => AREAS[k] || k);
  if (ev.length) add('Moving', `${fmt.plural(ev.length, 'thing')} happened, most in ${top.join(' and ')}`, big ? big.title : '', 'renaissance/data.html?view=activity'); else if (n(M['research.testing'])) add('Moving', `${n(M['research.testing'])} research ideas in testing`, 'Nothing new was written since your last look.', 'renaissance/hub.html?id=quant-research', M['research.testing']);
  const odds = [['nq.range', 'NQ moved high to low'], ['market.vxn', 'VXN is at']].map(([id, w]) => ({ m: M[id], w, o: odd(M[id].series) })).filter((x) => x.o).sort((a, b) => Math.abs(b.o.z) - Math.abs(a.o.z)), o = odds[0];
  if (o) { const far = Math.abs(o.o.z) >= 1.5, pc = Math.round((o.o.x / o.o.mean - 1) * 100); add('Out of the ordinary', far ? `${o.w} ${o.m.text}, ${Math.abs(pc)}% ${pc > 0 ? 'above' : 'below'} usual` : 'Nothing: the market is inside its usual range', far ? `Usual is about ${fmt.num(Math.round(o.o.mean))} over the ${o.o.n} sessions before.` : `${o.m.label} ${o.m.text}, usual about ${fmt.num(o.m.id === 'market.vxn' ? Math.round(o.o.mean * 10) / 10 : Math.round(o.o.mean))} over ${o.o.n} sessions.`, `renaissance/hub.html?id=${far ? 'anomalies' : 'nq-market'}`, o.m); }
  const f = M['agency.drafts']; if (n(f)) add('Worth a look', `${n(f)} messages to local businesses are written`, 'They wait for your OK. One yes can be the first paying client.', 'renaissance/hub.html?id=business-opportunities', f);
  const need = out.filter((x) => x.q === 'Needs you').length;
  return { items: out, need, since: old ? since : '', events: ev.length };
}
/** the five questions above; the whole morning / evening read (briefs.js) is one row under them when that file is there */
async function whole() {
  if (!KIT.has('briefs')) return; try { const m = (await import('./briefs.js')).default, x = await m.make('now', core); if (x && x.title) $('lxBrief').querySelector('.lx-brief').append(h('a', { class: 'hs-row lx-whole', href: x.href || core.url('renaissance/hub.html?id=briefings') }, h('b', { text: x.title }), h('small', { text: x.lead || '' }), h('em', { text: x.minutes ? `${x.minutes} min` : '' }))); } catch (e) { /* the five questions stand alone */ }
}
async function brief() {
  const b = await briefing(), fold = $('lxBrief').querySelector('.lx-brief'); let own = null; fold.addEventListener('toggle', () => whole(), { once: true });   // the long read costs ten more files: only when he opens it
  const box = $('lxBriefL'); L.brief = b.items.length; $('lxBriefT').textContent = b.since ? `Since ${fmt.ago(b.since)}` : 'The last 24 hours'; $('lxBriefS').textContent = b.items.length ? b.items[0].title : '';
  let q = ''; const groups = [];
  for (const it of b.items) { if (it.q !== q) { q = it.q; own = h('div', { class: 'lx-q', 'data-q': q.split(' ')[0].toLowerCase() }, h('h3', { text: q })); groups.push(own); } own.append(h('a', { class: 'lx-a', href: core.url(it.href) }, h('b', { text: it.title }), it.text ? h('span', { text: it.text }) : null, it.why ? h('small', { text: it.why }) : null)); }
  box.replaceChildren(...groups); if (!groups.length) box.replaceChildren(h('p', { class: 'ix-quiet', text: 'The files did not load. Pull down to try again.' }));
  const was = Date.parse(prefs.get('look') || 0), now = core.io.now(); let stay = 0; try { stay = +sessionStorage.getItem('intel.look') || 0; } catch (e) { /* */ }
  if (!stay || now - was > 36e5) { try { sessionStorage.setItem('intel.look', String(now)); } catch (e) { /* */ } addEventListener('pagehide', () => prefs.set('look', new Date().toISOString()), { once: true }); }   // this look counts when he leaves, so going back and forth keeps the same news
}

/* ---------------------------------------------------------------- the other ways to look */
const DRAW = {
  async compact(box) {
    for (const cat of cats()) { const used = new Set(), rows = []; for (const x of hubsOf(cat.id)) { const s = await says(x, used); rows.push(h('a', { class: 'lx-c', href: core.hubHref(x) }, h('i', { 'data-state': x.state }), h('b', { text: x.name }), h('span', { class: s.m ? '' : 'lx-dim', text: s.m ? s.m.text : x.state === 'needs' || s.need ? 'Waiting' : 'Open' }))); } box.append(paint(h('section', { class: 'lx-cc' }, h('h3', { text: cat.name }), rows), cat)); }
    box.classList.add('lx-cols');
  },
  async executive(box) {
    const pick = { olympus: ['olympus.changes', 'data.fresh', 'olympus.decisions'], trading: ['bots.state', 'bots.edge.lit', 'bots.edge.atlas'], market: ['nq.close', 'market.vxn', 'market.next'], agency: ['agency.clients', 'agency.drafts', 'agency.pool'], planner: ['plan.today', 'plan.late', 'plan.done'], money: ['money.in', 'money.out', 'olympus.invested'], knowledge: ['research.kept', 'research.testing', 'brain.new7'], jarvis: ['jarvis.index', 'jarvis.facts', 'jarvis.todos'] };
    for (const cat of cats()) { if (!pick[cat.id]) continue; const ms = await core.metrics(pick[cat.id]), ok = ms.filter((m) => m.value != null), row = h('section', { class: 'lx-ex' }, h('h3', { text: cat.name }), ok.length ? h('div', { class: 'lx-ex-n' }, ok.map((m) => core.stat(m.id, { spark: false }))) : h('p', { class: 'ix-quiet', text: `${ms[0].need}.` })); box.append(paint(row, cat)); }
  },
  async activity(box) {
    const p = await core.pulse(), feed = h('div', {}), chips = h('div', { class: 'ix-chips', role: 'group', 'aria-label': 'Which part' }), more = h('button', { type: 'button', class: 'ix-btn', text: 'Earlier' }); let area = '', n = 40;
    const list = async () => { const ev = await core.events({ ...(area ? { area } : {}), limit: n + 1 }); let day = '', ul = null; feed.replaceChildren(); for (const e of ev.slice(0, n)) { const d = core.dayOf(e.t); if (d !== day) { day = d; ul = h('ul', { class: 'ix-feed' }); feed.append(h('h3', { class: 'ix-day', text: d === core.today() ? 'Today' : fmt.day(d) }), ul); } const t = [h('b', { text: e.title }), h('small', { text: [fmt.time(e.t), AREAS[e.area], e.src, e.private ? 'only on this phone' : ''].filter(Boolean).join('. ') })]; ul.append(h('li', { 'data-w': e.w || 1 }, e.href ? h('a', { href: core.url(e.href) }, t) : t)); } if (!ev.length) feed.append(h('p', { class: 'ix-quiet lx-pad', text: 'Nothing written down here yet.' })); more.hidden = ev.length <= n; };
    for (const [k, l] of [['', 'Everything'], ...Object.entries(AREAS)]) chips.append(h('button', { type: 'button', class: 'ix-chip', 'aria-pressed': k === area, text: l, onclick: (e) => { area = k; n = 40; for (const c of chips.children) c.setAttribute('aria-pressed', c === e.currentTarget); list(); } }));
    more.addEventListener('click', () => { n += 60; list(); });
    const last = p.days.slice(-60), max = Math.max(1, ...last.map((d) => d[1])); box.append(h('div', { class: 'lx-pulse', role: 'img', 'aria-label': `Changes a day, last ${last.length} days, most ${max}` }, last.map((d) => { const i = h('i', {}); i.style.setProperty('--v', d[1] / max); return i; })), h('p', { class: 'ix-quiet lx-axis' }, h('span', { text: last.length ? fmt.day(last[0][0]) : '' }), h('span', { text: `Changes to Olympus a day, most ${fmt.num(max)}` })), chips, feed, more); await list();
  },
  async map(box) { ecosystem(box); },
  async mine(box) { workspace(box); },
  async arrange(box) {
    const all = () => cats().map((c) => c.id), btn = (l, i, fn, off) => h('button', { type: 'button', class: `ix-x${i === 'down' ? ' lx-down' : ''}`, 'aria-label': l, disabled: off, onclick: fn }, icon('up'));
    const again = (sel) => { box.replaceChildren(); DRAW.arrange(box).then(() => { const f = box.querySelector(`[aria-label="${CSS.escape(sel)}"]`); if (f && !f.disabled) f.focus({ preventScroll: true }); }); dirty = true; };
    box.append(h('p', { class: 'ix-quiet lx-pad', text: 'Move rooms and hubs, star the ones you use. It is kept on this phone.' }), h('div', { class: 'ix-row-btns' }, h('button', { type: 'button', class: 'ix-btn', text: 'Back to the first order', onclick: () => { prefs.set('cats', []); prefs.set('order', {}); prefs.set('open', []); again(''); } })));
    cats().forEach((cat, i, a) => { const l = hubsOf(cat.id), up = `Move ${cat.name} up`, dn = `Move ${cat.name} down`; box.append(paint(h('section', { class: 'lx-ar' }, h('div', { class: 'lx-ar-h' }, h('h3', { text: cat.name }), btn(up, 'up', () => { prefs.set('cats', move(all(), cat.id, -1)); again(up); }, !i), btn(dn, 'down', () => { prefs.set('cats', move(all(), cat.id, 1)); again(dn); }, i === a.length - 1)),
      l.map((x, j) => { const u = `Move ${x.name} up`, d = `Move ${x.name} down`, go = (k, s) => { prefs.set('order', { ...prefs.get('order'), [cat.id]: move(l.map((y) => y.id), x.id, k) }); again(s); }; return h('div', { class: 'lx-ar-r' }, star(x.id), h('b', { text: x.name }), btn(u, 'up', () => go(-1, u), !j), btn(d, 'down', () => go(1, d), j === l.length - 1)); })), cat)); });
  },
};
let dirty = false;

/** every hub as a light on nine arcs, its real links as lines. Tap one: its name, what it says, its neighbours lit */
function ecosystem(box) {
  const W = 1000, H = 1000, mid = 500, pos = new Map(), list = cats(), svg = h('svg', { class: 'lx-map', viewBox: `0 0 ${W} ${H}`, role: 'group', 'aria-label': 'Every hub and what it is connected to' }), lines = h('g', {}), dots = h('g', {}), say = h('div', { class: 'lx-map-say', 'aria-live': 'polite' });
  const size = list.map((c) => Math.max(5, REG.hubs.filter((x) => x.cat === c.id).length)), whole = size.reduce((a, b) => a + b, 0); let turnAt = -Math.PI / 2 - Math.PI * size[0] / whole;   // a room's arc is as wide as its hubs need
  list.forEach((cat, i) => { const arc = Math.PI * 2 * size[i] / whole, a0 = turnAt + arc / 2, l = REG.hubs.filter((x) => x.cat === cat.id), w = arc * 0.86; turnAt += arc; l.forEach((x, j) => { const ring = j % 3, a = a0 + ((j + .5) / l.length - .5) * w, r = 285 + ring * 72; pos.set(x.id, [mid + Math.cos(a) * r, mid + Math.sin(a) * r, cat]); });
    const g = paint(h('g', { class: 'lx-m-cat' }), cat), t = h('text', { x: mid + Math.cos(a0) * 178, y: mid + Math.sin(a0) * 178 + 9, 'text-anchor': 'middle', text: cat.name.split(' ')[0] === 'The' ? 'Market' : cat.name.split(' ')[0] }); g.append(t); dots.append(g); });
  const seen = new Set(), near = new Map(); const tie = (a, b) => { const k = [a, b].sort().join('|'); if (seen.has(k) || !pos.has(a) || !pos.has(b)) return; seen.add(k); const [x1, y1, c] = pos.get(a), [x2, y2] = pos.get(b), p = paint(h('path', { d: `M${x1.toFixed(0)} ${y1.toFixed(0)}Q${mid} ${mid} ${x2.toFixed(0)} ${y2.toFixed(0)}`, class: 'lx-m-l' }), c); lines.append(p); for (const [u, v] of [[a, b], [b, a]]) near.set(u, (near.get(u) || []).concat([[v, p]])); };
  for (const x of REG.hubs) for (const y of x.links || []) tie(x.id, y);
  const nodes = new Map(), show = async (x) => {
    for (const p of lines.children) p.removeAttribute('data-on'); for (const n of nodes.values()) { n.removeAttribute('data-on'); n.removeAttribute('data-near'); }
    nodes.get(x.id).setAttribute('data-on', ''); const nb = near.get(x.id) || []; for (const [v, p] of nb) { p.setAttribute('data-on', ''); nodes.get(v).setAttribute('data-near', ''); }
    const s = await says(x, new Set()); say.replaceChildren(h('a', { class: 'lx-map-a', href: core.hubHref(x) }, h('b', { text: x.name }), h('span', { text: s.m ? `${s.m.label}: ${s.m.text}` : s.need || x.line }), icon('go')), h('p', { class: 'ix-quiet', text: nb.length ? `Connected to ${nb.map(([v]) => by(v).name).join(', ')}` : 'Stands on its own' }));
  };
  for (const x of REG.hubs) { const [cx, cy, c] = pos.get(x.id), n = near.get(x.id) || [], g = paint(h('g', { class: 'lx-m-n', 'data-state': x.state, 'data-hub': x.id, tabindex: 0, role: 'button', 'aria-label': x.name, onkeydown: (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); show(x); } } }), c); g.append(h('circle', { cx, cy, r: 34, class: 'lx-m-hit' }), h('circle', { cx, cy, r: 9 + Math.min(10, n.length * 1.4) })); nodes.set(x.id, g); dots.append(g); }
  svg.addEventListener('click', (e) => {   // small lights, a big thumb: the nearest one answers
    const b = svg.getBoundingClientRect(), x = (e.clientX - b.left) / b.width * W, y = (e.clientY - b.top) / b.height * H; let best = null, d = 90;
    for (const [id, [cx, cy]] of pos) { const k = Math.hypot(cx - x, cy - y); if (k < d) { d = k; best = id; } } if (best) show(by(best));
  });
  svg.append(lines, dots); box.append(h('div', { class: 'lx-map-w' }, svg, say), h('p', { class: 'ix-quiet lx-pad', text: 'A solid light has data now, a ring still waits for some. Lines are real connections between hubs. A bigger light has more of them.' }), h('div', { class: 'ix-row-btns' }, h('a', { class: 'ix-btn', href: core.url('renaissance/observatory.html') }, 'Open the Observatory')));
  show(by('olympus-overview') || REG.hubs[0]);
}

/** his own dashboards: pinned numbers, hubs, charts and notes; several can be kept by name */
async function workspace(box) {
  const pins = prefs.get('pins'), again = () => { box.replaceChildren(); workspace(box); }, unpin = (p) => h('button', { type: 'button', class: 'ix-x', 'aria-label': `Unpin ${p.title || p.id}`, onclick: () => { prefs.pin(p, false); again(); } }, icon('x'));
  const grid = h('div', { class: 'lx-pins' });
  pins.forEach((p, i) => {
    const up = i ? h('button', { type: 'button', class: 'ix-x', 'aria-label': `Move ${p.title || p.id} up`, onclick: () => { const a = pins.slice(); [a[i - 1], a[i]] = [a[i], a[i - 1]]; prefs.set('pins', a); again(); } }, icon('up')) : null, hub = p.type === 'hub' ? by(p.id) : null; let body = null;
    if (p.type === 'metric') body = core.stat(p.id);
    else if (hub) { body = h('a', { class: 'lx-pin-h', href: core.hubHref(hub) }, h('span', { class: 'ix-stat-k', text: 'Hub' }), h('b', { class: 'ix-stat-v', text: hub.name }), h('small', { class: 'ix-stat-s', text: hub.line })); } else if (p.type === 'chart') { body = h('div', { class: 'lx-pin-c' }, h('span', { class: 'ix-stat-k', text: p.title || 'Chart' })); const [id, name] = String(p.id).split('/'), x = by(id); if (x) core.module(x).then((m) => { const el = h('div', {}); body.append(el); if (m && m.chart) m.chart(name, el, { core, hub: x, range: core.range }); else el.append(h('a', { class: 'ix-btn', href: core.hubHref(x), text: `Open ${x.name}` })); }).catch(() => {}); } else body = h('div', { class: 'lx-pin-c' }, h('span', { class: 'ix-stat-k', text: p.type === 'event' ? 'Event' : 'Note' }), h('p', { text: p.title || p.note || p.id }));
    grid.append(h('div', { class: 'lx-pin', 'data-wide': p.type === 'chart' }, body, h('div', { class: 'lx-pin-x' }, up, unpin(p))));
  });
  if (!pins.length) box.append(h('div', { class: 'ix-needs' }, h('b', { text: 'Build your own page' }), h('p', { text: 'Pin a number here, or tap any number in a hub and pin it from its card. Nothing leaves this phone.' })), h('div', { class: 'lx-sugg' }, PINLESS.map((id) => h('button', { type: 'button', class: 'ix-chip', text: `+ ${core.def(id).label}`, onclick: () => { prefs.pin({ type: 'metric', id }, true); again(); } }))));
  else {
    const name = h('input', { type: 'text', placeholder: 'Name this page', 'aria-label': 'Name this page', maxlength: 60 });
    box.append(grid, h('div', { class: 'lx-save' }, h('button', { type: 'button', class: 'ix-btn', text: 'Add a number', onclick: () => add(again) }), name, h('button', { type: 'button', class: 'ix-btn', 'data-main': true, text: 'Keep', onclick: () => { prefs.space({ name: name.value.trim() || `My page ${prefs.get('spaces').length + 1}`, items: prefs.get('pins') }); again(); } })));
  }
  const sp = prefs.get('spaces'); if (sp.length) box.append(h('section', { class: 'ix-sec' }, h('h3', { class: 'ix-h', text: 'Pages you kept' }), h('div', { class: 'ix-rows' }, sp.map((s) => h('div', { class: 'lx-sp' }, h('button', { type: 'button', class: 'ix-row', onclick: () => { prefs.set('pins', s.items.slice()); again(); } }, h('b', { text: s.name }), h('small', { text: `${fmt.plural(s.items.length, 'pin')}, kept ${fmt.ago(s.made)}` })), h('button', { type: 'button', class: 'ix-x', 'aria-label': `Delete ${s.name}`, onclick: () => { prefs.dropSpace(s.id); again(); } }, icon('x')))))));
}
function add(done) { const l = h('div', { class: 'ix-rows' }), close = core.sheet('Add a number', l); for (const d of core.defs()) if (!prefs.isPinned('metric', d.id)) l.append(h('button', { type: 'button', class: 'ix-row', onclick: () => { prefs.pin({ type: 'metric', id: d.id }, true); close(); done(); } }, h('b', { text: d.label }), h('small', { text: AREAS[d.area] || '' }))); }

async function show(v, jump) {
  const me = ++turn, box = $('lxView'); if (!VIEWS.some((x) => x[0] === v)) v = 'gallery'; view = v; L.view = '';
  for (const b of $('lxViews').children) b.setAttribute('aria-pressed', b.dataset.v === v);
  $('lxHall').hidden = v !== 'gallery'; box.hidden = v === 'gallery'; box.className = 'ix lx-view'; box.dataset.v = v; yours();
  if (v === 'gallery') { box.replaceChildren(); if (dirty) { dirty = false; for (const s of document.querySelectorAll('.lx-head')) s.remove(); await gallery(); } } else { const b = h('div', { class: 'lx-in' }); await DRAW[v](b); if (me !== turn) return; box.replaceChildren(b); }
  if (me !== turn) return;
  const row = $('lxViews'), chip = row.querySelector('[aria-pressed="true"]'); if (chip) row.scrollLeft += chip.getBoundingClientRect().left - row.getBoundingClientRect().left - 60;
  if (v === 'gallery') $('lxHall').after($('lxWays')); else box.before($('lxWays'));                                                                  // looking another way: the row stands over it, so the way back is in sight
  if (jump) scrollTo({ top: 0, behavior: 'instant' });
  L.view = v;
}

/* ---------------------------------------------------------------- search: every hub, number, event and source */
let sTurn = 0;
async function find(q) {
  const box = $('lxFound'), me = ++sTurn; q = q.trim(); if (!q) { box.hidden = true; box.replaceChildren(); document.body.removeAttribute('data-find'); return; }
  const r = await core.search(q, 40); if (me !== sTurn) return; const T = { hub: 'Hubs', metric: 'Numbers', source: 'Sources', event: 'What happened' }, out = [];   // what happened stands last: three at most, a note of the project only when it has the whole word
  const word = new RegExp(`\\b${q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`, 'i');
  for (const [t, l] of Object.entries(T)) { const x = r.filter((y) => y.type === t && !(t === 'event' && /Project history/.test(y.sub || '') && !word.test(y.title))).slice(0, t === 'hub' ? 8 : t === 'event' ? 3 : 6); if (x.length) out.push(h('h3', { class: 'ix-day', text: l }), h('div', { class: 'ix-rows' }, x.map((y) => { const w = t === 'hub' ? about(y.id) : null, kids = [h('b', { text: y.title }), h('small', { text: w ? w.say : y.sub }), h('em', {}, icon('go'))]; if (w && w.img) return h('a', { class: 'ix-row lx-hit', href: y.href, onclick: w.open }, h('img', { src: w.img, alt: '', width: 56, height: 62 }), kids); return t === 'metric' ? h('button', { type: 'button', class: 'ix-row', onclick: () => core.source(y.id) }, kids) : y.href ? h('a', { class: 'ix-row', href: y.href }, kids) : h('div', { class: 'ix-row' }, kids.slice(0, 2)); }))); }
  if (!out.length) out.push(h('div', { class: 'ix-needs' }, h('b', { text: 'Nothing by that name' }), h('p', { text: 'Try one word, like risk, leads or yields.' })));
  out.push(h('div', { class: 'ix-row-btns' }, h('a', { class: 'ix-btn', href: `more.html?q=${encodeURIComponent(q)}`, text: 'Ask JARVIS instead' }))); box.replaceChildren(...out); box.hidden = false; document.body.setAttribute('data-find', '');
}

async function start() {
  const bar = $('lxViews'); REG = await core.registry(); const src = await core.json('renaissance/intel/sources.json'); MODS = new Set((src && src.mods) || []); KIT = new Set((src && src.kit) || []); L.hubs = REG.hubs.length;
  if (!REG.hubs.length) { $('lxBar').hidden = true; await brief(); L.ready = true; return; }                                         // no registry: the page as it was
  bar.append(...VIEWS.map(([v, l]) => h('button', { type: 'button', class: 'ix-chip', 'data-v': v, 'aria-pressed': false, text: l, onclick: () => { prefs.set('view', v === 'arrange' ? 'gallery' : v); $('lxQ').value = ''; find(''); show(v, true); } })));
  let t = 0; $('lxQ').placeholder = 'Search every hub and page'; $('lxQ').addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => find($('lxQ').value), 120); }); $('lxFind').addEventListener('submit', (e) => { e.preventDefault(); find($('lxQ').value); $('lxQ').blur(); });
  document.addEventListener('wall:choose', () => { $('lxQ').value = ''; find(''); if (view !== 'gallery') { prefs.set('view', 'gallery'); show('gallery'); } });
  const want = new URLSearchParams(location.search).get('view'), read = brief();
  await gallery(); await read; await show(want || prefs.get('view'), !!want); L.ready = true;
}
start().catch((e) => { L.err = String(e && e.stack || e); L.ready = true; });
