// OLYMPUS HQ CITY (day-art 2026-12-07): the painted city. world/hq.html shows the owner's painting; this file writes every number on it
// and opens the rooms. The ONLY sources: world/worlddata.js (model + load: home.json with the PC post laid over it, research/hub.json; the same
// model as the 3D city) and olympus/moneytruth.js (money/truth.json). A missing source = "waiting for data". Never an invented number, never a
// made-up bot thought, never an account id, never a hidden bot (worlddata drops it; the research file is published scrubbed).
//   tap a building or its label -> (full) the camera glides in -> its room opens (olympus/art/room_*.webp) with that place's real numbers ->
//   its door opens the real page (the same targets as the 3D city). Back / Escape / the City button = out of the room (#hash, so the
//   phone's back gesture works). Motion (Ken Burns, light, parallax, glide) only on OlyPerf 'full'; lite / off = the still painting.
// Text only through textContent; no storage; no requestAnimationFrame of its own (OlyPerf.frame).
import { model, load, PLACES, MORE } from './worlddata.js?v=2';

const d = document, w = window, root = d.documentElement, $ = (id) => d.getElementById(id);
const Q = new URLSearchParams(w.location.search || '');
const DEMO = Q.get('demo') === '1';
const WAIT = 'waiting for data';
const ART = '../olympus/art/';

// the governor (perf.js sets html[data-oly-tier]); a page without it gets the same rule: forced > reduced motion = off > full
const Perf = w.OlyPerf || null;
if (!root.getAttribute('data-oly-tier')) {
  const forced = (/[?&]oly-tier=(full|lite|off)\b/.exec(w.location.search || '') || [])[1];
  let reduced = false; try { reduced = w.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { reduced = false; }
  root.setAttribute('data-oly-tier', forced || (reduced ? 'off' : 'full'));
}
const tier = () => (Perf && Perf.tier) || root.getAttribute('data-oly-tier') || 'full';
const reduced = () => { try { return w.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const moving = () => tier() === 'full' && !reduced();

/** the 6 buildings: the label name, the room (picture + title), where the camera glides to (% of the painting), the unit after the number */
const ROOMS = {
  prometheus: { name: 'Brain', room: 'brain', title: 'The Brain', at: [52, 12], unit: ' thoughts', py: 55, fx: [50, 22, 62], w: 720, h: 1556 },
  aegis: { name: 'Vault', room: 'vault', title: 'The Vault', at: [19, 22.5], unit: ' left', py: 57, fx: [62, 30, 48], w: 720, h: 1556 },
  reactor: { name: 'Reactor', room: 'reactor', title: 'The Reactor', at: [86, 26], unit: ' new', py: 57, fx: [50, 33, 56], w: 720, h: 1560 },
  athena: { name: 'Archive', room: 'archive', title: 'The Archive', at: [18, 41], unit: ' ideas', py: 56, fx: [31, 40, 40], w: 720, h: 1556 },
  titan: { name: 'Wall', room: 'screens', title: 'Wall of screens', at: [83, 43], unit: ' today', py: 50, fx: [68, 41, 30], w: 720, h: 1556 },
  gateway: { name: 'Portal', room: 'portal', title: 'The Portal', at: [50.5, 63.5], unit: ' places', py: 58, fx: [50, 35, 64], w: 720, h: 1556 },
};
const BY_ROOM = {}; Object.keys(ROOMS).forEach((k) => { BY_ROOM[ROOMS[k].room] = k; });
const placeOf = (id) => PLACES.find((p) => p.id === id) || { id, name: id, job: '', href: '../gate/', what: '' };

/** the 8 painted screens of the Wall (centre x / y and width in % of the room picture; they lean with the curved wall) */
const SCREENS = [[32.5, 29.4, 14], [49.7, 28.4, 15], [68.3, 27.0, 16], [88.5, 24.9, 17], [32.5, 35.3, 14], [49.7, 34.7, 15], [68.3, 33.8, 16], [88.5, 32.5, 17]];
const ACCT_SLOTS = [0, 1, 2, 4, 5, 6];   // the six left screens hold the real accounts; the two big right ones: the bots + the NQ market

/** the doors in the Portal: the cities first, then the ways to every place (real pages only) */
const DOORS = [
  ['Cities', '../cities/', 'Athens and the city islands of the research'],
  ['The world city', '../cities/world/index.html', 'Every idea tested, as a 3D city'],
  ['HQ in 3D', 'index.html?intro=0', 'This city as a 3D night city'],
  ['Where is everything', '../hub/map.html', 'The map of every group'],
  ['War Room', '../warroom/', 'Every bot, every step'],
  ['Home', '../gate/', 'Every dashboard, one tap away'],
];

const S = { M: null, src: null, T: null, tHave: false, open: '', pushed: false, busy: false, at: 0, sig: '' };
const API = w.OlyHQ = { state: S, rooms: ROOMS, market, ready: false };

// ------------------------------------------------------------------------------------------------ small helpers
function el(tag, cls, text) { const e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function clear(n) { while (n && n.firstChild) n.removeChild(n.firstChild); }
function setVal(node, v, opts) {   // a number (with its tone) or the words for "no number"
  const o = opts || {};
  node.textContent = v;
  if (o.wait) node.setAttribute('data-wait', ''); else node.removeAttribute('data-wait');
  if (o.tone) node.setAttribute('data-tone', o.tone); else node.removeAttribute('data-tone');
}

/** the NQ futures clock in New York (CME Globex: Sun 18:00 to Fri 17:00 ET, daily pause 17:00-18:00; holidays not known here) */
export function market(at) {
  const p = {};
  try {
    new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', weekday: 'short', hour: '2-digit', minute: '2-digit' })
      .formatToParts(at || new Date()).forEach((x) => { p[x.type] = x.value; });
  } catch (e) { return { open: null, word: WAIT }; }
  const m = (parseInt(p.hour, 10) % 24) * 60 + parseInt(p.minute, 10), wd = p.weekday;
  if (!Number.isFinite(m) || !wd) return { open: null, word: WAIT };
  const shut = wd === 'Sat' || (wd === 'Sun' && m < 18 * 60) || (wd === 'Fri' && m >= 17 * 60) || (m >= 17 * 60 && m < 18 * 60);
  return { open: !shut, word: shut ? 'Closed' : 'Open' };
}

/** one place as { text, unit, wait, tone, line } from the model */
function view(k) {
  if (!S.at) return { text: '…', unit: '', wait: false, tone: '', line: '' };   // still reading: no verdict yet
  const P = S.M && S.M.places ? S.M.places[k] : null;
  if (!P || P.wait) return { text: (P && P.s) || WAIT, unit: '', wait: true, tone: '', line: (P && P.s) || WAIT };
  return { text: String(P.v), unit: ROOMS[k].unit, wait: false, tone: P.tone || '', line: P.s || '' };
}

// ------------------------------------------------------------------------------------------------ the city: labels, dock, status
function drawCity() {
  d.querySelectorAll('.hq-tag').forEach((b) => {
    const k = b.getAttribute('data-place'), R = ROOMS[k], P = placeOf(k), V = view(k), v = b.querySelector('.hq-v');
    if (!v) return;
    clear(v);
    v.appendChild(d.createTextNode(V.text));
    if (V.unit) v.appendChild(el('small', 'hq-u', V.unit));
    setValAttrs(v, V);
    b.setAttribute('aria-label', R.name + ': ' + (!S.at ? 'reading' : V.wait ? V.text : V.text + V.unit + ', ' + V.line) + '. ' + P.job + '. Step inside.');
  });
  const stat = (k) => d.querySelector('.hq-stat[data-k="' + k + '"] b');
  const t = view('titan'), a = view('aegis'), mk = market();
  if (stat('titan')) setVal(stat('titan'), t.wait ? WAIT : t.text, { wait: t.wait, tone: t.tone });
  if (stat('aegis')) setVal(stat('aegis'), a.wait ? WAIT : a.text, { wait: a.wait, tone: a.tone === 'up' ? '' : a.tone });
  if (stat('market')) setVal(stat('market'), mk.word, { wait: mk.open == null, tone: mk.open ? 'up' : '' });
  const st = $('hqStatus');
  if (st) st.textContent = S.M ? S.M.status : 'Reading the city…';
}
function setValAttrs(node, V) {
  if (V.wait) node.setAttribute('data-wait', ''); else node.removeAttribute('data-wait');
  if (V.tone) node.setAttribute('data-tone', V.tone); else node.removeAttribute('data-tone');
}

function drawList() {
  const ul = $('hqPlaces'), more = $('hqMore');
  if (!ul || !more) return;
  clear(ul); clear(more);
  PLACES.forEach((p) => {
    const R = ROOMS[p.id]; if (!R) return;
    const V = view(p.id), li = el('li'), b = el('button', 'hq-row');
    b.type = 'button'; b.setAttribute('data-place', p.id);
    const tx = el('div'); tx.appendChild(el('b', '', R.title)); tx.appendChild(el('small', '', p.job + ' · ' + p.what));
    b.appendChild(tx); b.appendChild(el('span', '', V.wait ? '…' : V.text + V.unit));
    b.addEventListener('click', () => { closeList(); go(p.id); });
    li.appendChild(b); ul.appendChild(li);
  });
  MORE.forEach((m) => {
    const li = el('li'), a = el('a', 'hq-row'); a.href = m.href;
    const tx = el('div'); tx.appendChild(el('b', '', m.name)); tx.appendChild(el('small', '', m.job));
    a.appendChild(tx); a.appendChild(el('span', '', '›')); li.appendChild(a); more.appendChild(li);
  });
}
function openList() { const L = $('hqList'), b = $('hqListBtn'); if (!L) return; drawList(); L.hidden = false; if (b) b.setAttribute('aria-expanded', 'true'); const x = $('hqListX'); if (x) x.focus(); }
function closeList() { const L = $('hqList'), b = $('hqListBtn'); if (!L || L.hidden) return; L.hidden = true; if (b) { b.setAttribute('aria-expanded', 'false'); b.focus(); } }

// ------------------------------------------------------------------------------------------------ the rooms
function card(title) { const c = el('section', 'hq-card'); if (title) c.appendChild(el('h3', '', title)); return c; }
function big(c, V, unit) { const b = el('b', 'hq-big'); setVal(b, V.wait ? V.text : V.text + (unit || ''), { wait: V.wait, tone: V.tone }); c.appendChild(b); return b; }
function line(c, text) { if (text) c.appendChild(el('p', 'hq-line', text)); }
function cells(c, list) {
  const g = el('div', 'hq-cells'); g.style.setProperty('--n', String(list.length));
  list.forEach((x) => { const s = el('div', 'hq-cell'); s.appendChild(el('small', '', x[0])); const b = el('b'); setVal(b, x[1], { wait: x[2], tone: x[3] }); s.appendChild(b); g.appendChild(s); });
  c.appendChild(g); return g;
}
function enter(href, text, alt) { const a = el('a', 'hq-enter' + (alt ? ' hq-alt' : ''), text + ' ›'); a.href = href; return a; }
function stage(k) { const P = placeOf(k), box = el('div', 'hq-enters'); box.appendChild(enter(P.href, 'Open the ' + P.job)); return box; }

const BUILD = {
  // THE WALL OF SCREENS (Titan, the trading floor): each real account's $ today on its own screen, the bots and the market on the big ones
  titan(lay, panel) {
    const A = (S.M && S.M.accounts) || [], bots = S.M && S.M.bots, mk = market();
    const LEVEL_WORD = { trade: 'In a trade', scan: 'Scanning', idle: 'Flat', quiet: 'Quiet', silent: 'Silent', off: 'Stopped', unknown: 'No report' };
    SCREENS.forEach((p, i) => {
      const s = el('div', 'hq-scr'); s.style.setProperty('--x', p[0]); s.style.setProperty('--y', p[1]); s.style.setProperty('--w', p[2]); s.style.setProperty('--k', '-7deg');
      const small = el('small'), b = el('b'), slot = ACCT_SLOTS.indexOf(i);
      if (slot >= 0) {
        const a = A[slot];
        if (a) { small.textContent = a.name; setVal(b, a.today, { tone: a.tone }); }
        else if (!A.length && slot === 0) { small.textContent = 'Accounts'; setVal(b, WAIT, { wait: true }); }
        else { small.textContent = ''; b.textContent = '—'; s.setAttribute('data-empty', ''); }
      } else if (i === 3) { small.textContent = 'Bots'; if (bots && bots.has) setVal(b, LEVEL_WORD[bots.level] || 'No report', { tone: bots.level === 'trade' || bots.level === 'scan' ? 'up' : bots.level === 'off' || bots.level === 'silent' ? 'down' : '' }); else setVal(b, WAIT, { wait: true }); }
      else { small.textContent = 'NQ market'; setVal(b, mk.word, { wait: mk.open == null, tone: mk.open ? 'up' : '' }); }
      s.appendChild(small); s.appendChild(b); lay.appendChild(s);
    });
    const c = card('Today, the real accounts'), V = view('titan');
    big(c, V); line(c, V.wait ? '' : V.line);
    if (A.length) {
      const ul = el('ul', 'hq-feed');
      A.forEach((a) => { const li = el('li'); li.appendChild(el('span', 'hq-k', a.today)); const p = el('p'); p.appendChild(el('b', '', a.name)); if (a.room) p.appendChild(d.createTextNode(' · ' + a.room + ' room left')); li.appendChild(p); ul.appendChild(li); });
      c.appendChild(ul);
    }
    panel.appendChild(c); panel.appendChild(stage('titan'));
  },
  // THE BRAIN (Prometheus): the bots' own thoughts from the PC's last report, newest first (nothing when there is none: never made up)
  prometheus(lay, panel) {
    const P = S.M && S.M.places && S.M.places.prometheus, V = view('prometheus'), c = card('What the bots are thinking');
    big(c, V, V.wait ? '' : ' thoughts'); line(c, V.wait ? 'Thoughts show here when the PC posts them (its last 2 hours).' : V.line);
    const th = (P && P.thoughts) || [];
    if (th.length) {
      const ul = el('ul', 'hq-feed');
      th.slice(0, 5).forEach((x) => { const li = el('li'); li.appendChild(el('time', '', x.at || '')); const p = el('p'); p.appendChild(el('b', '', x.bot)); p.appendChild(d.createTextNode(' ' + x.text)); li.appendChild(p); ul.appendChild(li); });
      c.appendChild(ul);
    }
    panel.appendChild(c); panel.appendChild(stage('prometheus'));
  },
  // THE VAULT (Aegis): the real money (paid / spent / net from money/truth.json, open sim apart) + the drawdown room left
  aegis(lay, panel) {
    const c = card('Real money'), MT = w.OlyMoneyTruth;
    let L = null; try { L = MT && S.tHave ? MT.line(S.T) : null; } catch (e) { L = null; }
    const cell = (k, label) => { const x = L && L.cells.find((y) => y.k === k); return x ? [label, x.wait ? WAIT : x.text, x.wait, k === 'spent' ? 'gold' : x.tone] : [label, WAIT, true, '']; };
    cells(c, [cell('paid', 'Paid'), cell('spent', 'Spent'), cell('net', 'Net')]);
    const op = cell('open', 'Open (sim, not money)');
    line(c, L ? (op[2] ? '' : 'Open in the sim accounts (not money): ' + op[1]) + (L.foot ? (op[2] ? '' : ' · ') + L.foot : '') : 'Waiting for data: the money file is not read yet.');
    if (L && L.stale) c.classList.add('hq-stale');
    const r = card('Room left before the floor'), V = view('aegis');
    big(r, V); line(r, V.wait ? '' : V.line);
    panel.appendChild(c); panel.appendChild(r);
    const box = stage('aegis'); box.appendChild(enter('../business/truth.html', 'Money Truth', true)); panel.appendChild(box);
  },
  // THE ARCHIVE (Athena): everything ever tested, by verdict (research/hub.json)
  athena(lay, panel) {
    const V = view('athena'), c = card('Everything we ever tested'), hub = S.src && S.src.hub, cn = hub && hub.counts;
    big(c, V, V.wait ? '' : ' ideas');
    const n = (k) => (cn && Number.isFinite(cn[k]) ? cn[k].toLocaleString('en-US') : null);
    cells(c, [['Live', n('live') || WAIT, !n('live'), 'up'], ['Deciding', n('decide') || WAIT, !n('decide'), 'gold'], ['Leads', n('lead') || WAIT, !n('lead'), ''], ['Rejected', n('rejected') || WAIT, !n('rejected'), 'sim']]);
    line(c, hub && hub.built ? 'Research file built ' + hub.built : '');
    panel.appendChild(c); panel.appendChild(stage('athena'));
  },
  // THE REACTOR (research engine): what was studied lately (dated research items, newest first)
  reactor(lay, panel) {
    const V = view('reactor'), c = card('Research activity'), hub = S.src && S.src.hub;
    big(c, V, V.wait ? '' : ' new in 14 days'); line(c, V.wait ? '' : (hub && hub.built ? 'Research file built ' + hub.built : ''));
    const items = (hub && Array.isArray(hub.items) ? hub.items : [])
      .filter((it) => it && /^\d{4}-\d{2}-\d{2}$/.test(String(it.date || '')) && it.title)
      .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0)).slice(0, 5);
    if (items.length) {
      const ul = el('ul', 'hq-feed'), WORD = { live: 'live', decide: 'to decide', lead: 'lead', rejected: 'rejected' };
      items.forEach((it) => { const li = el('li'); li.appendChild(el('time', '', String(it.date).slice(5).replace('-', '/'))); const p = el('p'); p.appendChild(el('b', '', String(it.title).slice(0, 80))); p.appendChild(el('span', 'hq-s', ' · ' + (WORD[it.status] || String(it.status || '')))); li.appendChild(p); ul.appendChild(li); });
      c.appendChild(ul);
    }
    panel.appendChild(c); panel.appendChild(stage('reactor'));
  },
  // THE PORTAL (Gateway): the way into the cities and to every place
  gateway(lay, panel) {
    const c = card('The way into the cities'), g = el('div', 'hq-doors');
    DOORS.forEach((x) => { const a = el('a', 'hq-door'); a.href = x[1]; a.appendChild(el('b', '', x[0])); a.appendChild(el('small', '', x[2])); g.appendChild(a); });
    c.appendChild(g); panel.appendChild(c);
    const box = el('div', 'hq-enters'); box.appendChild(enter('../gate/', 'Every place on Home')); panel.appendChild(box);
  },
};

function drawRoom(k) {
  const R = ROOMS[k], P = placeOf(k), lay = $('hqRLay'), panel = $('hqRPanel'), img = $('hqRImg'), st = $('hqRStage');
  if (!R || !lay || !panel) return;
  clear(lay); clear(panel);
  if (img) {
    const src = ART + 'room_' + R.room + '.webp';
    if (img.getAttribute('src') !== src) { img.setAttribute('width', String(R.w)); img.setAttribute('height', String(R.h)); img.src = src; }
  }
  if (st) { st.style.aspectRatio = R.w + ' / ' + R.h; st.style.setProperty('--fx', R.fx[0] + '%'); st.style.setProperty('--fy', R.fx[1] + '%'); st.style.setProperty('--fw', R.fx[2] + '%'); }
  panel.style.setProperty('--py', R.py + '%');
  $('hqRoomH').textContent = R.title;
  $('hqRoomJob').textContent = P.job;
  try { BUILD[k](lay, panel); } catch (e) { panel.appendChild(el('p', 'hq-line', WAIT)); }
}

function setInert(on) {
  ['hqScene', 'hqList'].forEach((id) => { const n = $(id); if (n) { if (on) n.setAttribute('inert', ''); else n.removeAttribute('inert'); } });
  d.querySelectorAll('.hq-top, .hq-dock').forEach((n) => { if (on) n.setAttribute('inert', ''); else n.removeAttribute('inert'); });
}
function showRoom(k, push) {
  const room = $('hqRoom'); if (!room || !ROOMS[k]) return;
  S.open = k;
  drawRoom(k);
  room.hidden = false; room.scrollTop = 0;
  setInert(true);
  if (push) { try { w.history.pushState({ hqRoom: k }, '', '#' + ROOMS[k].room); S.pushed = true; } catch (e) { S.pushed = false; } }
  const back = $('hqBack'); if (back) back.focus({ preventScroll: true });
  d.title = ROOMS[k].title + ' · Olympus HQ';
}
function hideRoom() {
  const room = $('hqRoom'); if (!room || room.hidden) return;
  const k = S.open; S.open = '';
  room.hidden = true; setInert(false);
  d.title = 'Olympus HQ City';
  const tag = k && d.querySelector('.hq-tag[data-place="' + k + '"]'); if (tag) tag.focus({ preventScroll: true });
}
function leaveRoom() {
  if (S.pushed && w.history.state && w.history.state.hqRoom) { w.history.back(); return; }   // popstate closes it
  hideRoom();
  try { w.history.replaceState(null, '', w.location.pathname + w.location.search); } catch (e) { /* file:// */ }
}

/** a tap on a building: the camera glides in (full), then its room */
function go(k) {
  if (!ROOMS[k] || S.busy) return;
  const hq = $('hq'), at = ROOMS[k].at;
  hq.style.setProperty('--ox', at[0] + '%'); hq.style.setProperty('--oy', at[1] + '%');
  if (!moving()) { showRoom(k, true); return; }
  S.busy = true; hq.classList.add('hq-gliding');
  w.setTimeout(() => { showRoom(k, true); hq.classList.remove('hq-gliding'); S.busy = false; }, 720);
}

// ------------------------------------------------------------------------------------------------ the light motion: the finger leans the city (full only)
let leaning = false;
function lean() {
  if (leaning || !moving()) return;
  leaning = true;
  const hq = $('hq'), scene = $('hqScene');
  let px = 0, py = 0, pend = false;
  const apply = () => { pend = false; if (!moving()) { hq.style.removeProperty('--hq-px'); hq.style.removeProperty('--hq-py'); return; } hq.style.setProperty('--hq-px', px.toFixed(1) + 'px'); hq.style.setProperty('--hq-py', py.toFixed(1) + 'px'); };
  const ask = () => { if (pend) return; pend = true; if (Perf && Perf.frame) Perf.frame(apply, scene); else w.setTimeout(apply, 16); };
  const to = (x, y) => { px = Math.max(-1, Math.min(1, x)) * -8; py = Math.max(-1, Math.min(1, y)) * -6; ask(); };
  scene.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' || e.buttons || e.pointerType === 'touch') to(e.clientX / w.innerWidth * 2 - 1, e.clientY / w.innerHeight * 2 - 1); }, { passive: true });
  scene.addEventListener('pointerleave', () => to(0, 0), { passive: true });
  scene.addEventListener('touchend', () => to(0, 0), { passive: true });
}

// ------------------------------------------------------------------------------------------------ data
async function refresh() {
  if (d.hidden) return;
  let src = null;
  try { src = await load({ demo: DEMO }); } catch (e) { src = null; }
  if (DEMO && src) {   // the sample has placeholder research titles: the real research file is published, use it
    try { const r = await fetch('../research/hub.json?t=' + Date.now(), { cache: 'no-store' }); const j = r.ok ? await r.json() : null; if (j && j.counts) src.hub = j; } catch (e) { /* the sample's */ }
  }
  S.src = src || { home: null, hub: null };
  try { S.M = model(S.src); } catch (e) { S.M = null; }
  const MT = w.OlyMoneyTruth;
  if (MT && MT.load && !DEMO) { try { S.T = await MT.load(); S.tHave = true; } catch (e) { S.T = null; S.tHave = true; } }
  else if (MT && DEMO) { S.T = null; S.tHave = true; }
  S.at = Date.now();
  drawCity();
  // an open room is drawn again only when its numbers changed (no replayed entrance, no jump while reading)
  let sig = ''; try { sig = JSON.stringify([S.M && S.M.places, S.M && S.M.accounts, S.T && S.T.built, S.src && S.src.hub && S.src.hub.built]); } catch (e) { sig = String(Date.now()); }
  if (S.open && sig !== S.sig) drawRoom(S.open);
  S.sig = sig;
  const sm = $('hqSample'); if (sm) sm.hidden = !DEMO;
  API.ready = true;
}

function boot() {
  root.classList.remove('hq-boot');
  drawCity();
  d.querySelectorAll('.hq-tag, .hq-hit').forEach((n) => n.addEventListener('click', () => go(n.getAttribute('data-place'))));
  const lb = $('hqListBtn'); if (lb) lb.addEventListener('click', () => { const L = $('hqList'); if (L && L.hidden) openList(); else closeList(); });
  const lx = $('hqListX'); if (lx) lx.addEventListener('click', closeList);
  const bk = $('hqBack'); if (bk) bk.addEventListener('click', leaveRoom);
  d.addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (S.open) leaveRoom(); else closeList(); } });
  w.addEventListener('popstate', () => { const k = BY_ROOM[(w.location.hash || '').slice(1)]; if (k) showRoom(k, false); else hideRoom(); });
  const k0 = BY_ROOM[(w.location.hash || '').slice(1)];
  if (k0) showRoom(k0, false);
  refresh();
  w.setInterval(() => { if (!d.hidden && Date.now() - S.at > 55000) refresh(); }, 15000);
  d.addEventListener('visibilitychange', () => { if (!d.hidden && Date.now() - S.at > 55000) refresh(); });
  if (Perf && Perf.on) { try { Perf.on(() => lean(), true); } catch (e) { lean(); } } else lean();
}
if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', boot); else boot();
