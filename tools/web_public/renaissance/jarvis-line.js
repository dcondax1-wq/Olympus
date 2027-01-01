/* THE LINE HE TYPES INTO (owner 2026-12-29: everything alive around the reactor). What is there before anything runs:
 *   the preview     what his words would do and the records they point at (command_preview in the core: it only looks). It follows every change of a name; an old answer never lands on newer words
 *   earlier words   the up arrow in the empty line brings back what he asked, newest first, as a draft: nothing runs until he sends it
 *   his draft       what stands in the line, with the cursor, is still there when he comes back from EDITH, another room or another tab. A save that is older than the newest one is dropped
 *   the microphone  while it is open there is a sign with Stop over the field, whatever he looks at, and the core knows it too ("is the microphone on")
 *   focus           a running focus session counts beside the mission, to the end the core saved
 * window.JLINE = { look, keep, back }        Tests: tests/catalog/test_screen.cjs */
import { hide } from './jarvis-log.js?v=4';
const D = document, W = window, $ = (id) => D.getElementById(id), q = $('q'), el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
let OS = W.OS || null; const got = (e) => { OS = (e && e.detail) || W.OS; }; addEventListener('olympus:os', (e) => { got(e); look(); clock(); }); const relay = () => dispatchEvent(new Event('resize'));

/* ------------------------------------------------------------------ what these words would do */
const pre = el('div', 'jpre'), will = el('p', 'jpre-w'), hits = el('div', 'jpre-h'), sr = el('p', 'sr'); pre.hidden = true; pre.id = 'jpre'; pre.setAttribute('role', 'group'); pre.setAttribute('aria-label', 'What these words point at'); sr.setAttribute('role', 'status'); pre.append(will, hits, sr); $('ask').before(pre);
const NAME = { people: 'Person', projects: 'Project', meetings: 'Meeting', tasks: 'Task', files: 'File' }; let n = 0, T = 0, srT = 0, shown = '';
const show = (on) => { if (pre.hidden === !on) return; pre.hidden = !on; D.documentElement.toggleAttribute('data-pre', on); relay(); };
function look() { clearTimeout(T); const t = q.value.trim(); if (!OS || t.length < 4 || D.documentElement.dataset.jm === 'think') { n++; shown = ''; show(false); return; } T = setTimeout(() => ask(t), 170); }
async function ask(t) {
  const k = ++n, r = await OS.run('command_preview', { text: t }).catch(() => null); if (k !== n || q.value.trim() !== t) return;            // he typed on: this answer is about older words
  const L = r && r.ok !== false ? Object.entries(r.about || {}).flatMap(([g, X]) => X.slice(0, 3).map((x) => [g, x])).slice(0, 7) : [], d = r && r.does; if (!L.length && !d) { shown = ''; show(false); return; }
  shown = t; will.textContent = ''; if (d) { will.append(el('span', '', d.level === 'ask' ? 'Asks you first: ' : d.level === 'write' ? 'Will: ' : 'Shows: '), d.say); will.dataset.level = d.level; } will.hidden = !d;
  hits.textContent = ''; const twins = r.which ? L.filter(([g]) => g === 'people') : []; for (const [g, x] of L) { const b = el(twins.some(([, y]) => y === x) ? 'button' : 'span', 'jpre-c'); b.dataset.g = g; b.dataset.id = x.id || x.path || ''; b.append(el('small', '', twins.length && g === 'people' ? 'This one?' : NAME[g]), el('b', '', x.title), x.more ? el('small', 'mo', x.more) : ''); if (b.tagName === 'BUTTON') { b.type = 'button'; b.addEventListener('click', () => { const f = x.title.split(' ')[0]; q.value = q.value.replace(new RegExp(`\\b${f}\\b(?! ${x.title.split(' ').slice(1).join(' ')})`, 'i'), x.title); q.focus(); q.dispatchEvent(new Event('input', { bubbles: true })); }); } hits.append(b); }
  show(true); clearTimeout(srT); srT = setTimeout(() => { if (k === n) sr.textContent = [d && d.say, L.length && `${L.length} matches: ${L.slice(0, 3).map(([, x]) => x.title).join(', ')}`].filter(Boolean).join('. '); }, 900);
}
q.addEventListener('input', () => { look(); typed(); }); addEventListener('jarvis:ask', () => { n++; show(false); q.removeAttribute('data-old'); forget(); });

/* ------------------------------------------------------------------ what he asked before, as drafts */
let old = [], i = -1, was = '';
q.addEventListener('keydown', async (e) => {
  if ((e.key !== 'ArrowUp' && e.key !== 'ArrowDown') || e.altKey || e.metaKey || e.ctrlKey || !OS) return; const mine = i >= 0 && old[i] && q.value === old[i].text; if (!mine && (q.value || e.key === 'ArrowDown')) return; e.preventDefault(); e.stopPropagation();
  if (!mine) { const r = await OS.run('command_history', { count: 30 }).catch(() => null); old = (r && r.commands) || []; i = -1; } i = Math.max(-1, Math.min(old.length - 1, i + (e.key === 'ArrowUp' ? 1 : -1))); q.value = i < 0 ? '' : old[i].text; q.setSelectionRange(q.value.length, q.value.length); q.dispatchEvent(new Event('input', { bubbles: true })); const h = $('vhint'); if (h) { h.textContent = i < 0 ? '' : `Asked ${new Date(old[i].at * 1000).toLocaleString('en-US', { weekday: 'short', hour: 'numeric', minute: '2-digit' })}. Change it, or send it again.`; h.hidden = i < 0; relay(); }
});

/* ------------------------------------------------------------------ the draft: text, cursor and when he typed it; the newest wins whoever saves last */
const KEY = 'jarvis.draft', tab = Math.random().toString(36).slice(2); let mine = 0, sT = 0; const read = () => { try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { return null; } };
export function keep(d) { if (d.text && hide(d.text) !== d.text) d = { ...d, text: '' }; const s = read(); if (s && s.at > d.at) return false; try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { return false; } return true; }
const now = () => ({ text: q.value, a: q.selectionStart, b: q.selectionEnd, at: mine, tab });
function typed() { mine = Date.now(); clearTimeout(sT); sT = setTimeout(() => keep(now()), 220); } function forget() { mine = Date.now(); clearTimeout(sT); keep({ text: '', a: 0, b: 0, at: mine, tab }); }
const leave = () => { if (mine && D.activeElement === q) mine = Math.max(mine, Date.now() - 1); if (mine) keep(now()); }; addEventListener('pagehide', leave); D.addEventListener('visibilitychange', () => { if (D.hidden) leave(); else back(); }); q.addEventListener('blur', () => { if (mine) keep(now()); });
export function back() { const s = read(); if (!s || !s.text || s.at <= mine || Date.now() - s.at > 864e5 || q.value === s.text) return; q.value = s.text; mine = s.at; try { q.setSelectionRange(s.a, s.b); } catch (e) { /* no cursor here */ } look(); }
if (!/[?&](q|ask)=/.test(location.search)) back(); addEventListener('storage', (e) => { if (e.key === KEY && D.activeElement !== q) back(); });

/* ------------------------------------------------------------------ focus beside the mission */
const f = el('span', 'mi-fo'), kick = D.querySelector('.mi-k'), pill = $('miTab'), fh = el('p', 'mi-foh'); f.hidden = fh.hidden = true; f.setAttribute('role', 'timer'); fh.setAttribute('role', 'timer'); if (kick) kick.append(f); (pill || $('first')).before(fh); let ends = 0, fT = 0, asked = 0;
function tick() { clearTimeout(fT); const s = Math.round(ends - Date.now() / 1000), on = ends && s > 0; if (f.hidden === !!on) { f.hidden = fh.hidden = !on; relay(); } if (!on) { ends = 0; return; } const t = `Focus ${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; f.textContent = fh.textContent = t; if (!D.hidden) fT = setTimeout(tick, 1000 - Date.now() % 1000); }
export async function clock() { if (!OS || D.hidden) return; asked = Date.now(); const r = await OS.run('focus_status').catch(() => null); ends = (r && r.focus && r.focus.status === 'running' && r.focus.ends) || 0; tick(); }
D.addEventListener('visibilitychange', () => { if (!D.hidden) { tick(); if (Date.now() - asked > 5000) clock(); } }); addEventListener('jarvis:reply', () => setTimeout(clock, 60)); setInterval(() => { if (!D.hidden) clock(); }, 60000);

/* ------------------------------------------------------------------ the microphone: open means a sign and a way to close it, everywhere on this page */
const sign = el('div', 'jrec'), secs = el('span'), shutMic = el('button', '', 'Stop'); sign.hidden = true; sign.setAttribute('role', 'status'); shutMic.type = 'button'; sign.append(el('i'), secs, shutMic); $('ask').before(sign);
let ear = false, beat = 0, perm = null; const mic = $('mic'), open = () => (!!mic && mic.getAttribute('aria-pressed') === 'true') || !!(W.JVOICE && W.JVOICE.hearing) || !!(W.JASK && W.JASK.open && W.JASK.open()), tellMic = (on, why2) => { if (OS) OS.run('mic_state', { on, where: OS.phone ? 'this phone' : 'the JARVIS page', ...(why2 ? { why: why2 } : {}) }).catch(() => 0); };
export function micNow(why2) { const on = open(); if (on === ear) return; ear = on; clearInterval(beat); sign.hidden = !on; D.documentElement.toggleAttribute('data-mic', on); dispatchEvent(new Event('resize')); if (on) { secs.textContent = `Microphone on since ${new Date().toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}`; beat = setInterval(() => (open() ? tellMic(true) : micNow()), 45000); } tellMic(on, why2); }
function closeMic(why2) { if (W.JASK && W.JASK.open && W.JASK.open() && W.JASK.end) W.JASK.end(); if (W.JVOICE && W.JVOICE.deaf) W.JVOICE.deaf(); if (W.JPAGE && W.JPAGE.unhand) W.JPAGE.unhand(); if (open() && mic) mic.click(); micNow(why2); }
shutMic.addEventListener('click', () => closeMic('You closed it')); if (mic) new MutationObserver(() => micNow()).observe(mic, { attributes: true, attributeFilter: ['aria-pressed'] }); const hud = $('jhud'); if (hud) new MutationObserver(() => micNow()).observe(hud, { attributes: true, attributeFilter: ['data-state'] });
if (navigator.permissions && navigator.permissions.query) navigator.permissions.query({ name: 'microphone' }).then((x) => { perm = x; x.onchange = () => { if (x.state !== 'granted' && ear) { const n = 'The permission for the microphone was taken away'; closeMic(n); const h = $('vhint'); if (h) { h.textContent = n + '. I heard nothing after that.'; h.hidden = false; } } }; }).catch(() => 0);
addEventListener('pagehide', () => { if (ear) tellMic(false, 'The page was closed'); });

W.JLINE = { look, keep, back, clock, micNow, get perm() { return perm; }, get shown() { return shown; } }; if (OS) { look(); clock(); }
