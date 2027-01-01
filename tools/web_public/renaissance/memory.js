// MY MEMORY (memory.html, 12-26): what JARVIS keeps, to see, search, edit and forget. All words come from ../jarvis/recall.js (this device); no request carries one, nothing is logged.
import { createRecall, HIDE } from '../jarvis/recall.js?v=4';
import { understand, dayOf, dayPlus, noDay } from '../jarvis/memstore.js';
import { keyOf } from '../jarvis/learn.js?v=2';
import { createNotice } from '../jarvis/notice.js?v=3';
import { pageAbout, levelOf } from '../jarvis/mem/about.js?v=1';
import { createSelf } from '../jarvis/mem/self.js?v=1';

const R = createRecall({}), AB = pageAbout({ recall: R, hide: HIDE }), SELF = createSelf({ items: () => R.all() }), $ = (id) => document.getElementById(id), W = window;
const el = (tag, cls, text) => { const x = document.createElement(tag); if (cls) x.className = cls; if (text != null) x.textContent = text; return x; };
const btn = (cls, text, go) => { const b = el('button', cls, text); b.type = 'button'; b.addEventListener('click', go); return b; };
const n1 = (n, w, p) => `${n} ${n === 1 ? w : p || w + 's'}`, cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : ''), today = () => dayOf(Date.now()), REDUCED = matchMedia('(prefers-reduced-motion: reduce)');
const KINDS = [['promise', 'Promise', 'Promises'], ['decision', 'Decision', 'Decisions'], ['person', 'Person', 'People'], ['fact', 'Fact', 'Facts'], ['pref', 'How I like it', 'How I like it'], ['note', 'Note', 'Notes']];
const FIRST = 40;
let kind = '', who = '', q = '', more = false, L = [], P = [], editing = null, pick = 'fact', undo = null, toastT = 0, noteDay = 0;

/* ------------------------------------------------------------------ what it says first */
function lead() {
  const T = today(), mine = R.promises({ dir: 'out' }), late = mine.filter((p) => p.due && p.due < T), now = mine.filter((p) => p.due === T), soon = mine.filter((p) => p.due && p.due > T), one = late[0] || now[0] || soon[0], fresh = L.filter((x) => x.via === 'talk' && dayOf(x.u || x.t) === T), line = $('mmLine'), sub = $('mmSub');
  if (!L.length) { line.textContent = 'Nothing kept yet'; sub.textContent = 'JARVIS remembers what you tell it, on this device only.'; return; }
  if (late.length) line.textContent = late.length === 1 ? 'One promise is late' : `${late.length} promises are late`;
  else if (now.length) line.textContent = now.length === 1 ? 'One promise is due today' : `${now.length} promises are due today`;
  else if (mine.length) line.textContent = `${n1(mine.length, 'open promise')}, none late`; else line.textContent = fresh.length ? `I learned ${n1(fresh.length, 'thing')} today` : `${n1(L.length, 'thing')} remembered`;
  sub.textContent = one ? `${noDay(one).replace(/[.]$/, '')}. ${cap(due(one))}.` : mine.length ? (mine.length === 1 ? 'It has no day yet. Tap it to give it one.' : 'None of them has a day yet. Tap one to give it a day.') : fresh.length ? `${fresh.length === 1 ? 'Is it' : 'Are they'} right? Tap one to correct or forget it.` : 'No open promises. You are square with everyone.';
}
const due = (p) => (p.due < today() ? `late, it was for ${R.dw(p.due)}` : `due ${R.dw(p.due)}`);

/* ------------------------------------------------------------------ his people as lights. Real counts only; drawn once, then still */
const SLOT = [[.2, .16], [.8, .14], [.8, .86], [.19, .88], [.5, .08], [.5, .93], [.88, .5], [.12, .52]];
let sky = null;
// the first name; with an initial when two share it; the whole name is in the list and for a screen reader
const short = (n, l) => { const w = cap(n).split(' '), two = l.filter((p) => p.name.toLowerCase().split(' ')[0] === n.toLowerCase().split(' ')[0]).length > 1 && w[1]; const s = w[0].length > 12 ? w[0].slice(0, 11) + '…' : w[0]; return two ? `${s} ${w[1][0]}.` : s; };
function people() {
  const S = $('mmSky'), first = (p) => Math.min(...p.items.map((x) => x.t || 0)), l = P.slice(0, SLOT.length).sort((a, b) => first(a) - first(b));      // a place of his own for everyone: nobody jumps when a promise is kept
  S.hidden = $('mmKey').hidden = l.length < 3; if (l.length < 3) { sky = null; return; }       // one or two people are a list, not a picture
  const box = $('mmP'), had = box.contains(document.activeElement) ? document.activeElement.dataset.p : null; box.textContent = '';
  const w = S.clientWidth, h = S.clientHeight, you = { x: w / 2, y: h * .5 }; $('mmYou').style.left = you.x + 'px'; $('mmYou').style.top = you.y + 'px';
  sky = { you, w, h, pts: l.map((p, i) => { const x = w * SLOT[i][0], y = h * SLOT[i][1], b = btn('', short(p.name, l), () => { who = who === p.name ? '' : p.name; kind = ''; draw(); }); b.dataset.p = p.name; b.style.left = x + 'px'; b.style.top = y + 'px'; b.setAttribute('aria-pressed', String(who === p.name)); b.setAttribute('aria-label', `${cap(p.name)}: ${n1(p.items.length, 'thing')}${p.open ? `, ${n1(p.open, 'open promise')}` : ''}`); box.append(b); if (had === p.name) b.focus(); return { x, y, n: p.items.length, open: p.open, age: (Date.now() - p.last) / 864e5, on: who === p.name, i, tw: b.offsetWidth }; }) };
  const go = !(W.OlyOnce && W.OlyOnce.seen('memory.sky')) && !REDUCED.matches; if (!go) { paint(1); return; } if (W.OlyOnce) W.OlyOnce.mark('memory.sky'); const t0 = performance.now(); (function f(t) { const k = Math.min(1, Math.max(0, (t - t0) / 760)); paint(1 - (1 - k) ** 3); if (k < 1) requestAnimationFrame(f); })(t0);
}
function paint(k) {
  if (!sky) return; const c = $('mmC'), d = Math.min(3, W.devicePixelRatio || 1), css = getComputedStyle(document.documentElement), acc = css.getPropertyValue('--hs-acc').trim() || '#C79BFF', warn = css.getPropertyValue('--hs-warn').trim() || '#FFB15C', light = document.documentElement.getAttribute('data-scheme') === 'light';
  c.width = Math.round(sky.w * d); c.height = Math.round(sky.h * d); const g = c.getContext('2d'); g.scale(d, d); const dot = (x, y, r, col, glow) => { if (glow && !light) { const q0 = g.createRadialGradient(x, y, 0, x, y, r * 4.5); q0.addColorStop(0, col); q0.addColorStop(1, 'transparent'); g.globalAlpha *= .38; g.fillStyle = q0; g.beginPath(); g.arc(x, y, r * 4.5, 0, 7); g.fill(); g.globalAlpha /= .38; } g.fillStyle = col; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
  for (const p of sky.pts) {
    const a = who && !p.on ? .28 : Math.max(.5, 1 - p.age / 120), dx = p.x - sky.you.x, dy = p.y - sky.you.y, len = Math.hypot(dx, dy), ux = dx / len, uy = dy / len, s0 = 26, s1 = len - Math.min((p.tw / 2 + 2) / Math.max(.001, Math.abs(ux)), 18 / Math.max(.001, Math.abs(uy))) , e = s0 + (s1 - s0) * k; if (s1 <= s0 + 8) continue;
    g.globalAlpha = a * (light ? .75 : .6); g.strokeStyle = acc; g.lineWidth = p.on ? 2 : 1.25; g.beginPath(); g.moveTo(sky.you.x + ux * s0, sky.you.y + uy * s0); g.lineTo(sky.you.x + ux * e, sky.you.y + uy * e); g.stroke();
    // one light per thing he told, 9 at most on a line; the amber ones are promises still open
    const n = Math.min(9, p.n), gap = Math.min(15, (s1 - s0 - 8) / Math.max(1, n)); for (let i = 0; i < n; i++) { const at = s1 - 5 - i * gap; if (at > e) continue; g.globalAlpha = a; dot(sky.you.x + ux * at, sky.you.y + uy * at, i < p.open ? 4 : 3, i < p.open ? warn : acc, true); }
  }
  g.globalAlpha = 1;
}

/* ------------------------------------------------------------------ the list */
function group(x) { const T = today(), d = dayOf(x.t || 0); if (!x.t) return 'Earlier'; if (d === T) return 'Today'; if (d === dayPlus(T, -1)) return 'Yesterday'; if (d > dayPlus(T, -7)) return 'The last 7 days'; const m = new Date(x.t); return m.toLocaleDateString('en-US', { month: 'long', ...(m.getFullYear() !== new Date().getFullYear() ? { year: 'numeric' } : {}) }); }
/* where a line came from, in a few words: his own sentence when it was not the same one */
const plainWords = (t) => String(t || '').toLowerCase().replace(/[^a-z0-9 ]+/g, '').trim();
function source(x) {
  const d = x.t ? R.dw(dayOf(x.via && x.u ? x.u : x.t)) : ''; if (x.src === 'planner') return 'From a note in your Planner'; const how = x.via === 'talk' ? 'You said' : x.via === 'yes' ? 'You said yes to this' : 'You told me';
  if (x.said && plainWords(x.said) !== plainWords(x.text) && x.via !== 'yes') return `You said ${d}: "${x.said.length > 90 ? x.said.slice(0, 88).replace(/\s+\S*$/, '') + '\u2026' : x.said}"`; return d ? `${how} ${d}` : '';
}
/* ------------------------------------------------------------------ what it knows about him: one line each, where it came from, what it is used for */
const ABOUT = [['name', 'Name', 'I greet you with it.'], ['style', 'Answers', 'Every brief follows it.'], ['work.hours', 'Work', 'I keep those hours free of tasks.'], ['work.place', 'Where you work', ''], ['work.off', 'Days off', ''], ['payday', 'Payday', 'I check your bills against it.'], ['home', 'Home', ''], ['goal', 'Goal', 'One push a day comes from it.'], ['project', 'Working on', 'I bring it in when it fits.'], ['habit', 'Routine', ''], ['diet', 'How you eat', 'What to cook or order follows it.'], ['trip', 'Trip', ''], ['learn', 'Learning', ''], ['job', 'Your job', ''], ['age', 'Age', ''], ['origin', 'From', ''], ['speak', 'Languages', ''], ['fav', 'Favorite', ''], ['size', 'Size', ''], ['height', 'Height', '']], MANY = /^(?:goal|habit|project|trip|learn|fav|size)$/, TOP = 8;
const known = () => { const out = []; for (const x of L) { if (x.src !== 'memory' || x.done || x.kind === 'promise' || x.kind === 'decision' || x.kind === 'person') continue; const k = keyOf(x.text), a = k && ABOUT.find((y) => y[0] === k || y[0] === k.split(':')[0]); if (a && (MANY.test(a[0]) || !out.some((y) => y.a === a))) out.push({ x, a }); } return out.sort((p, q0) => ABOUT.indexOf(p.a) - ABOUT.indexOf(q0.a)).slice(0, TOP); };
const value = (x, k) => { const t = x.text.replace(/[.]$/, ''), v = k === 'name' ? t.replace(/^(?:call me|my name is) /i, '') : k === 'style' ? t.replace(/^i prefer /i, '') : k === 'work.hours' ? t.replace(/^(?:i work|my shifts? (?:is|are)|my (?:work|usual) (?:hours|days|schedule) (?:are|is)) /i, '') : k === 'work.place' ? t.replace(/^i(?:'m| am)? work(?:ing)? (?:at|for|in) /i, '') : k === 'home' ? t.replace(/^i(?:'m| am)? (?:live|based) (?:in|near|at) /i, '') : k === 'payday' ? t.replace(/^(?:i(?:'m| am)? (?:get|getting) paid|(?:my )?(?:next )?pay ?(?:day|check)(?: (?:is|comes|lands|falls))?) ?/i, '') : k === 'goal' ? t.replace(/^my (?:big |main |next )?goal is (?:to )?/i, '') : k === 'fav' ? t.replace(/^my (?:all[- ]time )?favou?rite .{3,30}? (?:is|are|has to be|is probably) /i, '') : t.replace(/^(?:my [\w ]{2,20} (?:is|are) |i(?:'m| am|'ve| have)?(?: (?:currently|now|still|also|working on|building|writing|developing|designing|learning(?: how)?|studying|speak|wear|going to|flying to|travell?ing to|heading to|from))* )/i, ''); return cap(v || t); }, label = (x, a) => { const m = a[0] === 'fav' && /^my (?:all[- ]time )?favou?rite ([\w ]{3,30}?) (?:is|are|has)\b/i.exec(x.text); return m ? `Favorite ${m[1].toLowerCase()}` : a[1]; };
function about() {
  const box = $('mmAbout'), l = known(), wide = matchMedia('(min-width: 1021px)').matches, home = wide ? document.querySelector('.mm-lead') : $('mmList').parentNode; if (box.parentNode !== home) { if (wide) home.append(box); else home.insertBefore(box, $('mmList')); } box.textContent = ''; box.hidden = !l.length || !!(q.trim() || who || kind); if (box.hidden) return; box.append(el('h2', '', 'What I know about you')); const u = el('ul');
  for (const { x, a } of l) { const li = el('li'), b = btn('mm-k', null, () => open(x)); b.append(el('span', 'mm-kl', label(x, a)), el('b', '', value(x, a[0]))); const s = [source(x) + '.', a[2]].filter((y) => y && y !== '.').join(' '); b.append(el('small', '', s.replace('".', '."'))); if (x.prev && x.prev[0]) b.append(el('small', 'mm-was', `Before: ${x.prev[0].text}`)); li.append(b); u.append(li); } box.append(u);
}
/* what an outside AI may read: his choice, and the exact lines it means. The same choice as the sentences "use what you know about me" and "keep what you know here" (../jarvis/mem/about.js) */
const LV = [['none', 'Nothing', 'I still use all of it here, on this device.'], ['style', 'How I like my answers', 'Short, plain, direct.'], ['plain', 'What I like and work on', 'Likes, routines, goals and projects, when a question needs them.'], ['people', 'The people I know too', 'Names, who they are to you, and your town.']], LSHORT = { none: 'Nothing', style: 'Answer style', plain: 'Likes and work', people: 'People too' };
function reads() {
  const lv = levelOf(), box = $('mmLv'), at = box.contains(document.activeElement); box.textContent = ''; $('mmAiN').textContent = LSHORT[lv];
  const set = (l, focus) => { const was = lv; if (l === was) return; if (!AB.setLevel(l)) { toast(WHY.full); return; } reads(); if (focus) { const f = $('mmLv').querySelector('[aria-checked="true"]'); if (f) f.focus(); } toast(l === 'none' ? 'Closed. Nothing goes' : `Now: ${LSHORT[l].toLowerCase()}`, () => AB.setLevel(was)); };
  LV.forEach(([k, name, more0], i) => { const b = btn('mm-lo', null, () => set(k)); b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', String(k === lv)); b.tabIndex = k === lv ? 0 : -1; b.append(el('b', '', name), el('small', '', more0)); b.addEventListener('keydown', (e) => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); set(LV[(i + d + LV.length) % LV.length][0], true); } }); box.append(b); if (at && k === lv) b.focus(); });
  const go = $('mmGo'), l = AB.open(lv); go.textContent = ''; if (l.length) { go.append(el('h3', 'mm-gh', `${n1(l.length, 'line')} may be read`)); for (const x of l.slice(0, 40)) { const p = el('div', 'mm-hr'); p.append(el('span', '', x.text)); if (x.src === 'memory') { const b = btn('hs-btn', 'Keep here', () => { const r = R.mem.update(x.id, { hush: true }); if (!r.ok) { toast(WHY[r.reason] || 'That could not be saved.'); return; } draw(); toast('Between us', () => R.mem.restore([r.before])); }); b.setAttribute('aria-label', `Keep here: ${x.text}`); p.append(b); } go.append(p); } if (l.length > 40) go.append(el('p', 'mm-p', `And ${l.length - 40} more.`)); } else if (lv !== 'none') go.append(el('p', 'mm-p', 'No line of yours is open to it yet.'));
  $('mmFoot').textContent = lv === 'none' ? 'Kept on this device. None of it is sent to an AI.' : lv === 'style' ? 'Kept on this device. An AI brain you connect hears how you like your answers, nothing else.' : lv === 'plain' ? 'Kept on this device. An AI brain you connect may read what you like and work on, when a question needs it.' : 'Kept on this device. An AI brain you connect may read what you like, what you work on and who you know, when a question needs it.';
}
/* learning on or off; "stop remembering" and "off the record" write the same mark */
const OFF = 'jarvis.learn.off', offNow = () => { let v = null; try { v = localStorage.getItem(OFF); } catch (_) { /* no store */ } return v === '1' ? 1 : +v > Date.now() ? +v : 0; };
function learning() {
  const o = offNow(); $('mmLearnN').textContent = o ? 'Off' : 'On'; $('mmLearnB').textContent = o ? 'Learn again' : 'Stop learning';
  $('mmLearnT').textContent = o === 1 ? 'I keep nothing new until you turn it on. What I know stays.' : o ? `Off the record until ${new Date(o).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}. Then I learn again.` : 'When you tell me something about yourself, I keep it without asking. Money, health and the like only after your yes.';
}
$('mmLearnB').addEventListener('click', () => { let was = null; const put = (v) => { try { if (v == null) localStorage.removeItem(OFF); else localStorage.setItem(OFF, v); } catch (_) { /* no store */ } }; try { was = localStorage.getItem(OFF); } catch (_) { /* no store */ } const o = offNow(); put(o ? null : '1'); learning(); toast(o ? 'I learn again' : 'I keep nothing new', () => put(was)); });
/* what he told me to be quiet about, and the way back */
function hushed() {
  const box = $('mmHush'), N = createNotice({}), g = N.settings(); box.hidden = !g.muted.length; const l = $('mmHushL'); l.textContent = ''; $('mmHushN').textContent = String(g.muted.length || ''); for (const m of g.muted) { const p = el('div', 'mm-hr'); p.append(el('span', '', cap(m.name)), btn('hs-btn', 'Tell me again', () => { N.unmute(m.kind); hushed(); toast(`Back on: ${m.name}`, () => { N.mute(m.kind); hushed(); }); })); l.append(p); }
}
function meta(x) { const l = []; if (x.kind === 'promise') { if (x.done) l.push(`Kept ${R.dw(dayOf(x.done))}`); else if (x.due) l.push([x.due <= today(), cap(due(x))]); else l.push('No day yet'); if (x.dir === 'in' && x.done) l.push('Promised to you'); } else l.push((KINDS.find((k) => k[0] === x.kind) || KINDS[3])[1]); if (x.who && !new RegExp('\\b' + x.who.split(' ')[0].replace(/[^\w\u00c0-\u024f -]/g, '') + '\\b', 'i').test(x.text)) l.push(cap(x.who)); const f = source(x); if (f) l.push(f); return l; }
function row(x) {
  const li = el('li', 'mm-r'), t = btn('mm-t', null, () => open(x)), b = el('b', '', noDay(x)), s = el('small'); if (x.done) li.dataset.done = '1';
  meta(x).forEach((m, i) => { if (i) s.append(' · '); if (Array.isArray(m)) s.append(m[0] ? el('i', '', m[1]) : m[1]); else s.append(m); }); t.append(b, s);
  if (x.kind === 'promise' && x.src !== 'planner') { const c = btn('mm-c', null, () => tick(x)); c.setAttribute('role', 'checkbox'); c.setAttribute('aria-checked', String(!!x.done)); c.setAttribute('aria-label', `Kept: ${x.text}`); const o = el('span'); o.innerHTML = '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>'; c.append(o); li.append(c); }
  li.append(t); return li;
}
function chips() {
  const C = $('mmChips'); C.textContent = ''; C.hidden = !L.length; const add = (label, on, go) => { const b = btn('hs-btn', label, go); b.setAttribute('aria-pressed', String(on)); C.append(b); };
  if (who) { add(cap(who), true, () => { who = ''; draw(); }); add('Everyone', false, () => { who = ''; draw(); }); return; }
  add(`All ${L.length}`, !kind, () => { kind = ''; draw(); }); for (const [k, , many] of KINDS) { const n = L.filter((x) => x.kind === k && !(k === 'promise' && x.done)).length; if (n || kind === k) add(`${many} ${n}`, kind === k, () => { kind = kind === k ? '' : k; draw(); }); }
}
function draw() {
  L = R.all(); P = R.people(); lead(); people(); chips(); about(); hushed(); reads(); learning(); const box = $('mmList'); box.textContent = ''; $('mmEmpty').hidden = L.length > 0; document.querySelector('.mm-find').hidden = false;
  let l = L; if (who) { const p = R.person(who); l = p ? p.items : []; } if (kind) l = l.filter((x) => x.kind === kind); const find = q.trim(); if (find.length > 1) { const keys = R.find(find.replace(/^(?:what did i (?:say|tell you) about|about)\s+/i, ''), 60).map((h) => h.item.key), low = find.toLowerCase(), hit = l.filter((x) => keys.includes(x.key) || x.text.toLowerCase().includes(low)); l = hit.sort((a, b) => (keys.indexOf(a.key) + 1 || 99) - (keys.indexOf(b.key) + 1 || 99)); }
  if (!l.length && L.length) { box.append(el('p', 'mm-none', find ? `Nothing about "${find}". You have not told me yet.` : 'Nothing here.')); }
  const put = (h, rows) => { if (!rows.length) return; const g = el('section', 'mm-g'), u = el('ul'); g.append(el('h2', '', h)); rows.forEach((x) => u.append(row(x))); g.append(u); box.append(g); };
  if (find.length > 1) put(n1(l.length, 'match', 'matches'), l.slice(0, 60)); else {
    if (!$('mmAbout').hidden) { const up = known().map((y) => y.x.key); l = l.filter((x) => !up.includes(x.key)); }      // it stands above already
    const open1 = l.filter((x) => x.kind === 'promise' && !x.done).sort((a, b) => (a.due || '9999').localeCompare(b.due || '9999')), rest = l.filter((x) => !open1.includes(x)).sort((a, b) => b.t - a.t); put('You promised', open1.filter((x) => x.dir !== 'in')); put('Promised to you', open1.filter((x) => x.dir === 'in'));
    const cut = more ? rest : rest.slice(0, FIRST), M = new Map(); for (const x of cut) { const g = group(x); if (!M.has(g)) M.set(g, []); M.get(g).push(x); } M.forEach((v, k) => put(k, v)); if (cut.length < rest.length) box.append(btn('hs-btn mm-showall', `Show ${rest.length - cut.length} more`, () => { more = true; draw(); }));
  }
  if (!who && !kind) taught(find);
  day();
}
/* the words he taught JARVIS (jarvis/meaning-wish.js keeps them on this device only): what he said, what he meant, and one tap to forget it */
const TAUGHT = 'jarvis.taught.v1', learned = () => { try { const t = JSON.parse(localStorage.getItem(TAUGHT) || '[]'); return Array.isArray(t) ? t.filter((e) => e && e.said && e.to) : []; } catch (_) { return []; } }, keepWords = (t) => { try { localStorage.setItem(TAUGHT, JSON.stringify(t)); return true; } catch (_) { return false; } };
function taught(find) {
  const T = learned().filter((e) => find.length < 2 || `${e.said} ${e.to}`.toLowerCase().includes(find.toLowerCase())); if (!T.length) return; const g = el('section', 'mm-g'), u = el('ul'); g.id = 'mmTaught'; g.append(el('h2', '', 'Words you taught me'), u); $('mmList').append(g);
  for (const e of T) { const li = el('li', 'mm-taught'); li.append(el('span', '', `"${e.said}" means "${e.to}"`), btn('hs-btn', 'Forget', () => { const was = learned(); if (!keepWords(was.filter((x) => x.said !== e.said || x.to !== e.to))) { toast(WHY.full); return; } draw(); toast('Forgotten', () => { keepWords(was); draw(); }); })); u.append(li); }
}

/* ------------------------------------------------------------------ change, forget, take back */
const WHY = { secret: 'I do not keep passwords, keys or card numbers.', full: 'This phone has no room left. Nothing was changed.', empty: 'Write a few words first.', gone: 'That line is no longer here.' };
function toast(text, back) { undo = back || null; $('mmToastT').textContent = text; $('mmUndo').hidden = !undo; $('mmToast').hidden = false; clearTimeout(toastT); toastT = setTimeout(() => { $('mmToast').hidden = true; undo = null; }, 7000); }
$('mmUndo').addEventListener('click', () => { const f = undo; $('mmToast').hidden = true; undo = null; if (f) { f(); draw(); } });
function tick(x) { const r = R.edit(x.key, { done: x.done ? null : Date.now() }); if (!r.ok) { toast(WHY[r.reason] || 'That could not be saved.'); return; } draw(); toast(x.done ? 'Open again' : 'Kept', () => R.back(r.before)); }
function fields() { document.querySelectorAll('#mmK button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.k === pick))); $('mmDueF').hidden = pick !== 'promise'; $('mmWhyF').hidden = pick !== 'decision'; $('mmWhoF').hidden = pick === 'pref' || pick === 'note'; }
KINDS.forEach(([k, name]) => { const b = btn('', name, () => { pick = k; b.dataset.hand = '1'; picked = true; fields(); }); b.dataset.k = k; $('mmK').append(b); });
let picked = false;
function open(x) {
  if (x && x.src === 'planner') { location.href = 'planner.html'; return; }
  editing = x || null; picked = !!x; pick = x ? x.kind : 'fact'; $('mmDlgH').textContent = x ? 'Edit' : 'Keep something'; $('mmT').value = x ? x.text : ''; $('mmW').value = x && x.who ? cap(x.who) : ''; $('mmD').value = x && x.due ? x.due : ''; $('mmY').value = x && x.why ? x.why : ''; $('mmH').checked = !!(x && x.hush); $('mmErr').textContent = ''; $('mmDel').hidden = !x; $('mmSave').textContent = x ? 'Save' : 'Keep it';
  const v = $('mmPrev'); v.textContent = ''; if (x) { if (x.prev) x.prev.slice(0, 3).forEach((p) => v.append(el('p', '', `Before: ${p.text}${p.t ? ` (${R.dw(dayOf(p.t))})` : ''}`))); const f = source(x); if (f) v.append(el('p', '', /"$/.test(f) ? f : f + '.')); }
  fields(); $('mmDlg').showModal(); if (!x) $('mmT').focus();
}
// a new line: what it is, who and when are read from his words until he picks by hand
$('mmT').addEventListener('input', () => { if (editing || picked) return; const u = understand($('mmT').value, Date.now()); pick = u.kind; if (u.who) $('mmW').value = cap(u.who); if (u.due) $('mmD').value = u.due; if (u.why) $('mmY').value = u.why; fields(); });
const shut = () => $('mmDlg').close(); $('mmX').addEventListener('click', shut); $('mmDlg').addEventListener('click', (e) => { if (e.target === $('mmDlg')) shut(); });
$('mmForm').addEventListener('submit', (e) => {
  e.preventDefault(); const text = $('mmT').value.trim(), w = $('mmW').value.trim(), patch = { text, kind: pick, who: $('mmWhoF').hidden || !w ? null : w, due: pick === 'promise' && $('mmD').value ? $('mmD').value : null, why: pick === 'decision' && $('mmY').value.trim() ? $('mmY').value.trim() : null, ...($('mmH').checked ? { hush: true } : editing && editing.hush ? { hush: null } : {}) }, no = (r) => { $('mmErr').textContent = WHY[r] || 'That could not be saved.'; };
  if (!text) { no('empty'); return; } if (editing) { const r = R.edit(editing.key, patch); if (!r.ok) { no(r.reason); return; } shut(); draw(); toast('Saved', () => R.back(r.before)); return; }
  const u = understand(text, Date.now()), was = R.mem.list(), r = R.mem.remember(text, { ...patch, ...(u.dir ? { dir: u.dir } : {}) }); if (!r.ok) { no(r.reason); return; } const old = was.find((x) => x.id === r.item.id); shut(); q = ''; $('mmQ').value = ''; kind = ''; who = ''; draw(); toast(old ? 'Updated' : 'Kept', () => (old ? R.mem.restore([old]) : R.mem.forget(r.item.id)));
});
$('mmDel').addEventListener('click', () => { const x = editing; if (!x) return; const r = R.drop(x.key); if (!r.ok) { $('mmErr').textContent = WHY[r.reason] || 'That could not be deleted.'; return; } shut(); unsay([x]); draw(); toast('Forgotten', () => R.back(r.before)); });
/* the sentence it came from goes too: "what were we talking about" must not bring it back */
const unsay = (l) => { const w = l.flatMap((x) => [x.text, x.said || '']).map(plainWords).filter((s) => s.length > 5); SELF.dropTurns((s0) => { const s = plainWords(s0); return w.some((y) => s.includes(y) || (s.length > 5 && y.includes(s))); }); };
$('mmAdd').addEventListener('click', () => open(null)); let qt = 0; $('mmQ').addEventListener('input', () => { clearTimeout(qt); qt = setTimeout(() => { q = $('mmQ').value; draw(); }, 90); });

/* ------------------------------------------------------------------ the daily note, the backup, the end */
function day() {
  const d = dayPlus(today(), noteDay), text = R.note(d), box = $('mmNote'); box.textContent = ''; document.querySelectorAll('[data-day]').forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.day === noteDay))); $('mmDayN').textContent = noteDay || !text ? '' : n1((text.match(/^- /gm) || []).length, 'line');
  if (!text) box.append(el('p', 'mm-p', noteDay ? 'Nothing from yesterday.' : 'It writes itself from what you decide, promise and finish today.')); else text.split('\n').forEach((l) => { if (l) box.append(/^- /.test(l) ? el('p', '', l.slice(2)) : el('h3', '', l)); }); $('mmCopy').disabled = $('mmObs').disabled = !text; $('mmCopy').parentNode.hidden = !text;
}
document.querySelectorAll('[data-day]').forEach((b) => b.addEventListener('click', () => { noteDay = +b.dataset.day; day(); }));
const md = () => { const d = dayPlus(today(), noteDay); return { d, text: R.note(d).replace(/^(?!- )(\S.*)$/gm, '### $1') }; };
$('mmCopy').addEventListener('click', async () => { const x = md(); try { await navigator.clipboard.writeText(`# ${x.d}\n\n${x.text}`); toast('Copied'); } catch (_) { toast('This browser did not allow the copy.'); } });
$('mmObs').addEventListener('click', async () => {
  const x = md(), b = $('mmObs'); b.disabled = true; let r = null; try { const V = await import('../jarvis/vault-link.js?v=8'), v = V.createVaultLink({}); await v.ready; r = await v.save({ title: 'Daily note', text: x.text }); } catch (_) { r = null; } b.disabled = false;
  if (r && r.ok) { toast(`Saved: ${r.path}`); return; } if (r && r.uri) { toast('Opening your Obsidian app'); location.href = r.uri; return; } toast('That did not save. Copy it instead.');
});
$('mmOut').addEventListener('click', () => { const a = el('a'), u = URL.createObjectURL(new Blob([R.mem.exportJson()], { type: 'application/json' })); a.href = u; a.download = `jarvis-memory-${today()}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(u), 4000); toast('Your copy is in Downloads'); });
$('mmIn').addEventListener('change', async (e) => { const f = e.target.files && e.target.files[0]; e.target.value = ''; if (!f) return; if (f.size > 3e6) { toast('That file is too big to be a memory.'); return; } const was = R.mem.list(), r = R.mem.importJson(await f.text()); draw(); toast(r.ok ? `${n1(r.added, 'line')} added${r.skipped ? `, ${r.skipped} already here` : ''}` : r.reason, r.ok && r.added ? () => { R.mem.clear(); R.mem.restore(was); } : null); });
let sure = 0; $('mmWipe').addEventListener('click', () => { const b = $('mmWipe'), l = R.all().filter((x) => x.src !== 'planner'), T0 = learned(), all = l.length + T0.length; if (!all) { toast('There is nothing to forget.'); return; } if (Date.now() - sure > 6000) { sure = Date.now(); b.textContent = `Yes, forget all ${all}`; setTimeout(() => { b.textContent = 'Forget everything'; }, 6000); return; } sure = 0; b.textContent = 'Forget everything'; const backs = l.map((x) => R.drop(x.key)).filter((r) => r.ok).map((r) => r.before); if (T0.length) keepWords([]); SELF.dropTurns(() => true); draw(); toast(`Forgot ${n1(backs.length + T0.length, 'thing')}`, () => { if (T0.length) keepWords(T0); R.mem.restore(backs.filter((x) => x.key.startsWith('mem:')).map((x) => x.item)); backs.filter((x) => !x.key.startsWith('mem:')).forEach((x) => R.back(x)); }); });

const u0 = new URLSearchParams(location.hash.slice(1));   // after the #: a browser never sends that part
 if (u0.get('who')) who = u0.get('who').slice(0, 60); if (u0.get('q')) { q = u0.get('q').slice(0, 100); $('mmQ').value = q; } if (who && !R.person(who)) who = '';
draw(); let rz = 0; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { people(); about(); }, 120); }); addEventListener('storage', () => { if (!$('mmDlg').open) draw(); }); addEventListener('pageshow', (e) => { if (e.persisted) draw(); }); new MutationObserver(() => paint(1)).observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });
