/* THE CONVERSATION ON THE JARVIS PAGE (wave 12-26; the logic is jarvis-log.js, the look is in jarvis-home.css):
 *   the thread   under an answer: what he asked before in this talk, one line each, a tap opens it in full
 *   Your talks   the clock button: every question and answer of the last 60 days by day, search, ask again, delete one or all (with Undo), a switch to keep none
 *   suggestions  a tap on the field shows what fits right now; while he types, his own questions and the ones JARVIS can answer
 *   Listen, Copy under every answer
 * Everything stays on this phone; a private answer is never kept (more.html show()). Text goes in with textContent only.
 * window.JTALKS = { add(x), recent(), open(), shut(), at(id), idOf(question), picks(list) }. Tests: tests/test_w26_j-room.mjs (logic), tests/test_w26_j-room_page.cjs (the page). */
import { createLog, timeOf, match } from './jarvis-log.js?v=1';
const D = document, R = D.documentElement, $ = (id) => D.getElementById(id), box = $('ans'), field = $('q');
const el = (tag, cls, text) => { const e = D.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const btn = (cls, text, fn) => { const b = el('button', cls, text); b.type = 'button'; if (fn) b.addEventListener('click', fn); return b; };
let store = null; try { store = localStorage; } catch (e) { /* a locked browser: this visit only */ }
const log = createLog({ storage: store }), ask = (q) => { if (window.JPAGE) window.JPAGE.show(q, null, false); };
const lead = (a) => { const t = String(a).replace(/\s+/g, ' ').trim(), m = /^.{24,}?[.!?](?=\s+[A-Z0-9$+])/.exec(t); return m ? m[0] : t; };

/* one talk: the question and its answer in a line; open = all of it, where it came from, ask again */
function entry(x, o) {
  const li = el('li', 'tk'), b = btn('tk-h'), q = el('b', '', x.q), a = el('span', 'tk-a', lead(x.a)), more = el('div', 'tk-m'); b.append(q, el('time', '', timeOf(x.t)), a); b.setAttribute('aria-expanded', 'false'); more.hidden = true; li.append(b, more);
  b.addEventListener('click', () => {
    const open = more.hidden; b.setAttribute('aria-expanded', open ? 'true' : 'false'); li.classList.toggle('open', open); more.hidden = !open; if (!open || more.firstChild) return;
    more.append(el('p', 'tk-f', x.a)); if (x.f) more.append(el('p', 'tk-s', `From: ${x.f}`));
    const row = el('div', 'bbtns'); row.append(btn('', 'Ask again', () => { if (o.close) o.close(); ask(x.q); }));
    (x.l || []).slice(0, 1).forEach((l) => { let u = null; try { u = new URL(l.href, location.href); } catch (e) { return; } if (u.origin !== location.origin) return; const g = el('a', 'tk-o', `Open ${l.label.replace(/^open /i, '')}`); g.href = u.href; row.append(g); });
    if (o.del) row.append(btn('tk-d', 'Delete', () => o.del(x))); more.append(row);
  });
  return li;
}

/* ------------------------------------------------------------------ the thread under the answer */
const th = el('section', 'jthread'), ol = el('ol', 'tks'); th.hidden = true; th.setAttribute('aria-label', 'Earlier in this talk'); th.setAttribute('aria-live', 'off'); th.append(el('h2', '', 'Earlier in this talk'), ol, btn('tk-all', 'All your talks', () => open())); box.append(th);
function thread() {
  const now = $('ansq').textContent.trim().toLowerCase(), l = log.talk().filter((x) => x.q.toLowerCase() !== now).slice(0, 4); ol.textContent = ''; l.forEach((x) => ol.append(entry(x, {}))); th.hidden = !l.length;
  const n = log.list().length, h = $('logHint'); if (h) h.textContent = !log.on ? 'Not kept' : n ? `${n}, on this phone only` : 'On this phone only';
}

/* ------------------------------------------------------------------ Your talks */
let sheet = null, find = null, body = null, bar = null, undo = null, barT = 0;
function build() {
  sheet = el('dialog', 'talks'); sheet.setAttribute('aria-labelledby', 'talksH'); const top = el('header'), h = el('h2', '', 'Your talks'), x = btn('rm-ic', '', shut); h.id = 'talksH'; h.tabIndex = -1; x.setAttribute('aria-label', 'Close');
  x.append($('ansX').querySelector('svg').cloneNode(true)); top.append(h, x);
  find = el('input', 'talks-q'); find.type = 'search'; find.placeholder = 'Search your talks'; find.setAttribute('aria-label', 'Search your talks'); find.autocomplete = 'off'; find.enterKeyHint = 'search'; find.addEventListener('input', fill);
  body = el('div', 'talks-b'); bar = el('div', 'talks-u'); bar.hidden = true; bar.setAttribute('role', 'status'); sheet.append(top, find, body, bar); D.body.append(sheet);
  sheet.addEventListener('close', () => { R.classList.remove('talks-on'); thread(); dispatchEvent(new Event('jarvis:talks')); }); sheet.addEventListener('cancel', (e) => { if (find.value) { e.preventDefault(); find.value = ''; fill(); } });
}
function gone(text, back) { undo = back; bar.textContent = ''; bar.append(el('span', '', text), btn('', 'Undo', () => { if (undo) undo(); undo = null; bar.hidden = true; fill(); })); bar.hidden = false; clearTimeout(barT); barT = setTimeout(() => { bar.hidden = true; undo = null; }, 7000); }
function fill() {
  const all = log.list(), l = find.value.trim() ? log.find(find.value) : all; find.hidden = !all.length; body.textContent = '';
  if (!l.length) body.append(el('p', 'talks-0', all.length ? `Nothing about "${find.value.trim().slice(0, 40)}".` : log.on ? 'Nothing yet. What you ask shows here, by day.' : 'Your talks are not kept.'));
  log.days(l).forEach((g) => { const s = el('section'), o = el('ol', 'tks'); s.append(el('h3', '', g.day), o); g.items.forEach((x) => o.append(entry(x, { close: shut, del: (y) => { const back = log.remove(y.i); fill(); gone('Deleted.', back); } }))); body.append(s); });
  const f = el('footer'), lab = el('label', 'jsw'), c = el('input'); c.type = 'checkbox'; c.checked = log.on; c.addEventListener('change', () => { log.keep(c.checked); if (!all.length) fill(); }); lab.append(c, el('span', '', 'Keep my talks for 60 days. On this phone only. Notes, bills and Google answers are never kept.')); f.append(lab);
  if (all.length) f.append(btn('talks-x', 'Delete all talks', () => { const n = all.length, back = log.clear(); find.value = ''; fill(); gone(n === 1 ? '1 talk deleted.' : `${n} talks deleted.`, back); })); body.append(f);
}
function open() { if (!sheet) build(); if (window.JPAGE) window.JPAGE.hush(); if (window.JHOME) window.JHOME.stop(); find.value = ''; fill(); bar.hidden = true; R.classList.add('talks-on'); if (!sheet.open) sheet.showModal(); body.scrollTop = 0; dispatchEvent(new Event('jarvis:talks')); $('talksH').focus({ preventScroll: true }); }
function shut() { if (sheet && sheet.open) sheet.close(); }
$('toLog').addEventListener('click', open); if ($('deskLog')) $('deskLog').addEventListener('click', open);

/* ------------------------------------------------------------------ suggestions over the field */
const pick = $('pick'); let base = [], shown = '', off = 0;
function picks() {
  const v = field.value.trim(), on = D.activeElement === field && !(window.JASK && window.JASK.pics.length), home = R.dataset.jm === 'home' && window.__jhud && window.__jhud.state !== 'listening';
  const tall = window.visualViewport ? visualViewport.height : innerHeight, room = Math.max(1, Math.min(4, Math.floor((tall - 170) / 70)));   // as many as fit over the keyboard, under the top
  const l = !on ? [] : v ? match(v, log.list(), base).slice(0, Math.min(room, home ? 4 : 3)) : home ? base.slice(0, room) : [], key = JSON.stringify(l); pick.dataset.typed = v ? '1' : '0';
  if (key !== shown) { shown = key; pick.textContent = ''; l.forEach((x) => { const b = btn('', '', () => { field.value = ''; field.blur(); ask(x.q); }); b.append(el('b', '', x.q)); if (x.why) b.append(el('small', '', x.why)); pick.append(b); }); }
  if (pick.hidden !== !l.length) { pick.hidden = !l.length; R.classList.toggle('picking', !!l.length); }
}
const soon = () => { clearTimeout(off); off = setTimeout(picks, 90); };
pick.addEventListener('pointerdown', (e) => { if (e.pointerType === 'mouse') e.preventDefault(); clearTimeout(off); }); field.addEventListener('focus', picks); field.addEventListener('input', picks); if (window.visualViewport) visualViewport.addEventListener('resize', picks); field.addEventListener('blur', () => { clearTimeout(off); off = setTimeout(picks, 220); });
field.addEventListener('keydown', (e) => { if (e.key === 'Escape') { field.value = ''; field.blur(); } else if (e.key === 'ArrowUp' && !pick.hidden) { e.preventDefault(); pick.lastElementChild.focus(); } });
pick.addEventListener('keydown', (e) => { const a = D.activeElement, n = e.key === 'ArrowUp' ? a.previousElementSibling : e.key === 'ArrowDown' ? a.nextElementSibling || field : null; if (n) { e.preventDefault(); clearTimeout(off); n.focus(); } });
pick.addEventListener('focusin', () => clearTimeout(off)); pick.addEventListener('focusout', (e) => { if (e.relatedTarget !== field && !pick.contains(e.relatedTarget)) soon(); });

/* ------------------------------------------------------------------ Listen, Copy */
let said = '', talkT = 0, aloud = false; const sayB = $('aSay'), copyB = $('aCopy'), face = (on) => { sayB.setAttribute('aria-pressed', on ? 'true' : 'false'); sayB.querySelector('span').textContent = on ? 'Stop' : 'Listen'; }; sayB.hidden = !window.speechSynthesis;
const flash = (b, t, was) => { const s = b.querySelector('span'); s.textContent = t; setTimeout(() => { s.textContent = was; }, 1600); };
sayB.addEventListener('click', () => {
  const P = window.JPAGE, H = window.__jhud; if (!P) return; if (sayB.getAttribute('aria-pressed') === 'true') { P.hush(); face(false); if (H) H.setState('idle'); return; }
  if (!P.speakOn()) { flash(sayB, 'Voice is off. Say "unmute"', 'Listen'); return; } P.prime(); if (P.say(said || $('ansa').textContent)) { face(true); clearTimeout(talkT); talkT = setTimeout(() => { if (!aloud) face(false); }, 5000); }
});
addEventListener('jarvis:voice', (e) => { aloud = !!(e.detail && e.detail.on); face(aloud); });
copyB.addEventListener('click', () => { const t = said || $('ansa').innerText; (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject(new Error('no clipboard'))).then(() => flash(copyB, 'Copied', 'Copy'), () => flash(copyB, 'Hold the text to copy', 'Copy')); });

addEventListener('jarvis:ask', () => { said = ''; field.blur(); picks(); }); addEventListener('jarvis:reply', (e) => { said = (e.detail && e.detail.text) || ''; setTimeout(thread, 0); });
window.JTALKS = { add: (x) => { const r = log.add(x); setTimeout(thread, 0); return r; }, recent: () => log.list().filter((x) => Date.now() - x.t < 3 * 36e5).map((x) => x.q), open, shut, at: (id) => log.list().find((x) => x.i === id) || null, idOf: (q) => { const x = log.list()[0]; return x && x.q === String(q).trim() ? x.i : null; }, picks: (l) => { base = l || []; if (D.activeElement === field) picks(); } };
if (window.JPAGE && window.JPAGE.early) window.JPAGE.early().forEach((x) => log.add(x));
thread();
