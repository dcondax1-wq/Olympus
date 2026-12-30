// The desk: which page is open, the inbox, the search. Agents stay loaded once opened, so unfinished work is still there when he comes back.
import { gem, line, missionRow, wait } from './parts.js?v=1';
const $ = (id) => document.getElementById(id), OS = window.OS, el = OS.el;
const R = '/renaissance/', AGENTS = { jarvis: ['JARVIS', R + 'more.html?nointro=1', 'j'], friday: ['FRIDAY', R + 'os/agent.html?a=friday', 'f'], edith: ['EDITH', R + 'os/agent.html?a=edith', 'e'] };
const ROOMS = [['home', 'Home', 'home.html', 'M4 11 12 4l8 7v9h-5v-6H9v6H4z'], ['trading', 'Trading', 'trading.html', 'M4 17l5-6 4 3 7-9M15 5h5v5'], ['agency', 'Agency', 'agency.html', 'M4 8h16v11H4zM9 8V5h6v3M4 13h16'], ['planner', 'Planner', 'planner.html', 'M5 6h14v14H5zM5 10h14M9 3v4M15 3v4'], ['data', 'Data', 'data.html', 'M5 20V11M12 20V4M19 20v-6'],
  ['money', 'Money', 'money.html', 'M12 3v18M16.5 7.5C15.5 6 14 5.5 12 5.5c-2.500 0-4.500 1-4.500 3.200 0 4.600 9.500 2 9.500 6.600 0 2.200-2 3.200-5 3.200-2.200 0-4-.7-5-2.300'], ['mffu', 'Accounts', 'mffu.html', 'M4 7h16v12H4zM4 11h16M8 15h3'], ['personal', 'Personal', 'personal.html', 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM5 20c1-4 4-5 7-5s6 1 7 5'],
  ['today', 'Today', 'os/page.html?p=today', 'M4 12.5 9 17.500 20 6.500'], ['connections', 'Connect', 'os/page.html?p=connections', 'M9 15l6-6M10.500 6.500l2-2a4.200 4.200 0 0 1 6 6l-2 2M13.500 17.500l-2 2a4.200 4.200 0 0 1-6-6l2-2'], ['videos', 'Videos', 'os/page.html?p=videos', 'M4 6h16v12H4zM10 9l5 3-5 3z'], ['obsidian', 'Obsidian', 'os/page.html?p=obsidian', 'M12 3l6 5-2 12-8 1-3-9zM12 3l-2 8 6 9M5 12l5-1'], ['remote', 'Phone', 'os/page.html?p=remote', 'M8 3h8v18H8zM11 18h2'], ['clean', 'Clean up', 'os/page.html?p=clean', 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13']];
const frames = new Map(); let at = '';

function url(id) { return AGENTS[id] ? AGENTS[id][1] : R + (ROOMS.find((r) => r[0] === id) || ROOMS[0])[2]; }
function open(id, push = true) {
  if (!AGENTS[id] && !ROOMS.some((r) => r[0] === id)) id = 'home';
  let f = frames.get(id);
  if (!f) { f = el('iframe'); f.title = AGENTS[id] ? AGENTS[id][0] : ROOMS.find((r) => r[0] === id)[1]; f.allow = 'microphone; display-capture; autoplay; clipboard-write; fullscreen'; f.src = url(id); f.dataset.id = id; $('stage').append(f); frames.set(id, f); }
  else if (at === id && !AGENTS[id]) f.contentWindow.location.replace(url(id));                         // a tap on the room he is in = its first page
  frames.delete(id); frames.set(id, f);                                                                 // newest last; of the rooms only three stay loaded
  const rooms = [...frames.keys()].filter((k) => !AGENTS[k]); while (rooms.length > 3) { const k = rooms.shift(); frames.get(k).remove(); frames.delete(k); }
  at = id; for (const [k, x] of frames) { x.classList.toggle('on', k === id); x.inert = k !== id; try { x.contentWindow.OS?.seen?.(k === id); } catch (e) { /* not loaded yet */ } }
  mark(); if (push && location.hash !== '#' + id) history.pushState(null, '', '#' + id); document.title = f.title + ' · Olympus'; sheet(false);
}
function mark() { for (const b of document.querySelectorAll('[data-go]')) b.dataset.go === at ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'); }
function follow(w) {                                                                                      // a link inside a page went to another room: the marks go with it
  const f = [...frames.values()].find((x) => x.contentWindow === w); if (!f) return;
  const p = w.location.pathname, q = new URLSearchParams(w.location.search), to = /\/(more|super)\.html$/.test(p) ? 'jarvis' : /os\/agent\.html$/.test(p) ? q.get('a') : /os\/page\.html$/.test(p) ? q.get('p') : (ROOMS.find((r) => p === R + r[2]) || [])[0];
  if (to && to !== f.dataset.id) { const old = f.dataset.id; if (AGENTS[to] || AGENTS[old]) { open(to); f.contentWindow.location.replace(url(old)); } else { frames.delete(old); frames.get(to)?.remove(); f.dataset.id = to; frames.set(to, f); at = to; mark(); history.replaceState(null, '', '#' + to); } }
}

const btn = (id, html, name) => { const b = el('button'); b.type = 'button'; b.dataset.go = id; b.innerHTML = html; b.append(name); b.onclick = () => open(id); return b; };
for (const [id, [name, , c]] of Object.entries(AGENTS)) { const b = btn(id, gem(id), name); b.classList.add(c); $('agents').append(b); }
for (const [id, name, , d] of ROOMS) $('rail').append(btn(id, `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`, name));

// what needs him, what runs, what happened
let S = null; const sheet = (on = !$('sheet').classList.contains('on')) => { $('sheet').classList.toggle('on', on); $('toInbox').setAttribute('aria-expanded', on); if (on) draw(); };
async function draw() {
  const [m, l] = await Promise.all([OS.get('missions'), OS.get('log')]), box = document.createDocumentFragment(), part = (t, rows, none) => { box.append(el('h2', '', t)); rows.length ? box.append(...rows) : box.append(el('p', 'none', none)); };
  part('Needs you', (S?.waiting || []).map((a) => wait(a, refresh)), 'Nothing. All clear.');
  part('Missions', (m.items || []).slice(0, 12).map((x) => missionRow(x, refresh)), 'None yet. Tell JARVIS what you want done.');
  part('What happened', (l.items || []).slice(-25).reverse().map((x) => line(x.what, `${x.agent.toUpperCase()}, ${OS.ago(x.at)}`)), 'Nothing yet.'); $('sheet').replaceChildren(box);
}
async function refresh() {
  S = await OS.get('status'); if (S.off) return; const n = S.waiting.length; $('count').hidden = !n; $('count').textContent = n; $('halt').hidden = !S.stopped; $('desk').classList.toggle('stopped', S.stopped);
  for (const b of $('agents').children) b.classList.toggle('busy', S.agents[b.dataset.go].open > 0 && !S.stopped); if ($('sheet').classList.contains('on')) draw();
}
$('toInbox').onclick = () => sheet(); $('toStop').onclick = async () => { await OS.post('stop', { on: true }); refresh(); }; $('go').onclick = async () => { await OS.post('stop', { on: false }); refresh(); };

// search: rooms, tools, everything saved; what matches nothing is a sentence for the agent that is open
let H = [], sel = 0, n = 0; const box = $('find');
const search = (on = true) => { box.hidden = !on; if (on) { $('q').value = ''; look(); $('q').focus(); } };
const pick = (i) => { const h = H[i]; if (h) { search(false); h.go(); } };
async function look() {
  const q = $('q').value.trim(), my = ++n, w = q.toLowerCase(); const go = [...Object.entries(AGENTS).map(([id, a]) => [id, a[0]]), ...ROOMS].filter((r) => r[1].toLowerCase().includes(w)).map((r) => ({ t: r[1], s: AGENTS[r[0]] ? 'Agent' : 'Room', go: () => open(r[0]) }));
  const who = AGENTS[at] ? at : 'jarvis', tell = { t: q, s: 'Tell ' + who.toUpperCase(), go: async () => { open(who); const r = await OS.post('say', { text: q, agent: who }); refresh(); const f = frames.get(who).contentWindow; f.OSAGENT ? f.OSAGENT.show(q, r) : say(r.say); } };
  let more = []; if (q) { const [t, f] = await Promise.all([OS.get('tools?q=' + encodeURIComponent(q)), OS.get('find?q=' + encodeURIComponent(q))]); if (my !== n) return;
    more = [...(f.items || []).filter((r) => !['chat', 'mission', 'schedule', 'approval'].includes(r.kind)).slice(0, 8).map((r) => ({ t: r.title || r.name || r.text || r.subject || r.kind, s: r.kind + (r.scope === 'real' ? '' : ', sample'), go: () => { sheet(true); show(r.id); } })), ...(t.items || []).slice(0, 8).map((x) => ({ t: x.say, s: x.state === 'ready' ? 'Tool' : 'Needs setup', go: () => (x.need.length || x.state !== 'ready' ? say(x.why || 'Say it in a sentence, with ' + x.need.join(' and ') + '.') : OS.post('run', { tool: x.name, args: {}, agent: who }).then((r) => { say(r.say); refresh(); })) }))]; }
  H = [...go, ...more, ...(q ? [tell] : [])]; if (q && !go.length && !more.length) H = [tell]; sel = 0; paint();
}
function paint() { $('hits').replaceChildren(...H.map((h, i) => { const li = el('li', '', h.t); li.append(el('small', '', h.s)); li.setAttribute('role', 'option'); li.setAttribute('aria-selected', i === sel); li.onclick = () => pick(i); return li; })); $('hits').children[sel]?.scrollIntoView({ block: 'nearest' }); }
$('toFind').onclick = () => search(); $('q').oninput = look; box.onclick = (e) => { if (e.target === box) search(false); };
async function show(id) { const r = await OS.get('record/' + id), b = document.createDocumentFragment(); b.append(el('h2', '', r.title || r.name || r.kind)); for (const [k, v] of Object.entries(r)) if (typeof v !== 'object' && v !== '' && !['id', 'made', 'rev', 'key', 'kind', 'by'].includes(k)) b.append(line(String(k === 'at' ? OS.ago(v) : v), k === 'at' ? 'last change' : k)); (r.links || []).forEach((x) => b.append(line(x.title || x.name || x.kind, 'linked ' + x.kind))); $('sheet').replaceChildren(b); }
function say(text) { sheet(true); setTimeout(() => $('sheet').prepend(line(text, 'just now')), 60); }
addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); return search(box.hidden); }
  if (e.key === 'Escape') { if (!box.hidden) search(false); else sheet(false); return; }
  if (!box.hidden && ['ArrowDown', 'ArrowUp', 'Enter'].includes(e.key)) { e.preventDefault(); if (e.key === 'Enter') return pick(sel); sel = (sel + (e.key === 'ArrowDown' ? 1 : H.length - 1)) % H.length; paint(); }
});
addEventListener('popstate', () => open(location.hash.slice(1) || 'home', false));
window.DESK = { open, follow, search, refresh, sheet };
// what this window looks at: an account is read again while somebody looks, once for all windows; a closed window is forgotten (core/views.py)
const VIEW = 'desk' + Math.random().toString(36).slice(2, 10), PART = { home: 'calendar', planner: 'calendar', money: 'money' }; const looking = () => OS.get('watch?view=' + VIEW + '&what=' + (PART[at] || '')); addEventListener('pagehide', () => { try { fetch('/api/watch?view=' + VIEW + '&close=1', { keepalive: true }); } catch (e) { /* it is forgotten after 90 seconds anyway */ } });
// what JARVIS says by himself: the card is here, over every room; his voice comes from his own page when it is open
const his = () => { try { return frames.get('jarvis')?.contentWindow; } catch (e) { return null; } };
import('./news.js?v=1').then((m) => m.start(OS, { page: () => his() || window, open: (k, id) => { open('jarvis'); const go = (n) => { const w = his(); if (w && w.JLIVE) w.JLIVE.follow(id); else if (n) setTimeout(() => go(n - 1), 300); }; go(40); } })).catch(() => {});
open(location.hash.slice(1) || 'home', false); refresh(); looking(); setInterval(() => document.hidden || refresh(), 3000); setInterval(() => document.hidden || looking(), 30000);
