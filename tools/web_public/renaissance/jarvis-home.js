/* THE JARVIS PAGE (more.html; one look since 2026-12-29, the violet reactor; docs/JARVIS_ROOM.md): what is alive beside the ask box
 * (which stays the page's own script) and jarvis-ask.js (what an answer carries).
 *   the reactor     jarvis-reactor.js (window.ROOM), behind everything. window.__jhud = the page's old handle on it: setState, setLevel, hear, word, heard
 *   four places     home (his line and the first questions), think (the monitors light as he reads), answer (one monitor in front, the words UNDER it),
 *                   mon (a monitor he tapped: its numbers in one sentence, "Open", never a jump by itself), mission (jarvis-live.js: a job and its steps),
 *                   show (jarvis:show with no answer open: the hologram has the screen). Steps, notices, the shelf and the talk slot: jarvis-edge.js
 *   back            the back swipe closes what is open; coming back to the page brings the answer back
 *   the keyboard    the field rides on it, the words move up, the room steps into the dark: nothing he needs is ever covered
 *   "Brief me"      about 20 seconds out loud with captions: the words light up as he says them, one light bar per line; a second tap stops
 *                   it. Voice off or refused = the same captions at reading speed. The whole brief stays as a card to read again.
 *   the questions   up to five: the most pressing one from his files, then what fits this hour (jarvis-log.js hourly)
 *   the talk        jarvis-thread.js: earlier turns under the answer, "Your talks", suggestions while he types, Listen and Copy
 *   the room rests  nobody touched it for 75 seconds = it stands still (battery); a touch, a word or a new state wakes it       the desk   every monitor as a list, the numbers, tools, settings (#settings #alerts #tools open it)
 * No 3D on this phone, or it was lost: the core's flat drawing stays. Reduce Motion: one picture per state.
 * window.JHOME = { refresh, brief, stop, front(reply, question), room }. Tests: tests/test_jarvis_page.cjs, test_jarvis_brief.mjs, test_jarvis_core_live.cjs. */
import { dataOf } from '../jarvis/hud.js?v=11';
import { hourly, hourOf, timeOf } from './jarvis-log.js?v=4';
import './jarvis-thread.js?v=7';
import './jarvis-scenes.js?v=5';
import { choose, part, first, why } from './jarvis-picture.js?v=5';
import { briefOf, headOf, questionsOf, words, WPS } from './jarvis-brief.js?v=12';
const D = document, R = D.documentElement, $ = (id) => D.getElementById(id), host = $('jhud'), view = $('jview'), cv = $('room'), card = $('ans');
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || R.dataset.fx === 'off'; } catch (e) { return false; } };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), el = (tag, cls, text) => { const e = D.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

/* ------------------------------------------------------------------ the room, and the handle the rest of the page holds it by */
const WORDS = { idle: 'Standing by', listening: 'Listening', thinking: 'Thinking', speaking: 'Speaking', alert: 'For you, now' };
const TO = { listening: 'listen', thinking: 'think', speaking: 'speak', alert: 'alert' };
let room = null, front = null, list = [], misOn = false, working = false, place = 'home', raf = 0, lastT = 0, drawn = 0, heardT = 0;
const alive = () => !!room && view.dataset.on === '1';   // with no 3D the engine paints the same room, still, by itself
const H = { state: 'idle', level: 0, data: null, motion: calm() ? 'off' : 'on', talk: false, get frames() { try { const t = room && room.stats, x = t ? (typeof t === 'function' ? room.stats() : t).frames : NaN; return Number.isFinite(x) && x > 0 ? x : drawn; } catch (e) { return drawn; } }, get gl() { return alive(); },
  setState(s) { const was = H.state; H.state = WORDS[s] ? s : 'idle'; host.dataset.state = H.state; if (H.state === 'idle') { H.level = 0; send(0); } if (H.state === 'listening' && was !== 'listening') { heardT = 0; host.dataset.heard = '0'; $('jline').textContent = 'Go ahead.'; host.querySelector('.jcore-b').textContent = ''; } else if (was === 'listening') { host.dataset.heard = '0'; draw(); } said(); awake(); mode(); },
  setLevel(v) { H.level = clamp(+v || 0, 0, 1); decay(); }, hear() { if (H.state === 'listening') { H.level = Math.min(0.85, 0.45 + H.level * 0.5); decay(); } },
  word() { H.level = Math.min(1, 0.5 + 0.4 * Math.abs(Math.sin(performance.now() * 0.013))); decay(); }, heard(t) { if (H.state === 'listening' && t) { heardT = 1; host.dataset.heard = '1'; $('jline').textContent = t; mode(); } }, setData, setSmall() {} };
window.__jhud = H;
function send(v) { if (room) { try { room.level(v); } catch (e) { /* the picture stays */ } } }
/** the last word's light fades by itself (a real microphone sends 'jarvis:level' every frame and simply keeps it up) */
function decay() { if (H.motion === 'off') { send(H.level); return; } if (!raf) { lastT = 0; raf = requestAnimationFrame(fade); } }
function fade(t) { const dt = lastT ? Math.min(0.1, (t - lastT) / 1000) : 0.016; lastT = t; send(H.level); H.level *= Math.exp(-dt * 4); if (H.level < 0.012) { H.level = 0; send(0); raf = 0; return; } raf = requestAnimationFrame(fade); }
addEventListener('jarvis:level', (e) => { const d = e.detail || {}; H.level = Math.max(H.level * 0.9, +d.in || 0, +d.out || 0); decay(); });
function said() { const off = navigator.onLine === false; host.dataset.net = off ? '0' : '1'; host.querySelector('.jcore-s').textContent = off && H.state === 'idle' ? 'No signal. I answer from what is saved here.' : H.state === 'idle' ? hourOf(Date.now()).words : WORDS[H.state]; }
addEventListener('online', said); addEventListener('offline', said);

/* the numbers in "Right now" (the page's live model, ren-live.js) */
const P = {}; { const fh = $('jfacts'); for (const k of ['z', 'a', 'b', 'n', 'p']) { const p = el('div', 'jhud-p'), l = el('span', 'jhud-pl'), v = el('b', 'jhud-pv'), s = el('span', 'jhud-ps'); p.dataset.k = k; p.append(l, v, s); if (k === 'p') p.hidden = true; fh.append(p); P[k] = { p, l, v, s }; } }
/** his own pause is no accident: a silent PC or a stopped bot reads PAUSED, calm. Red stays for a keep-alive trade that comes due while the PC says nothing */
let rested = null; const calmed = (d) => { const b = rested && rested.paused && d.arcs.find((x) => x.k === 'b'); if (!b || !/^(DOWN|NT CLOSED|PC OFF|—)$/.test(b.big)) return d; const due = b.tone === 'bad' && rested.due !== null && rested.due <= 1; return { ...d, arcs: d.arcs.map((x) => (x !== b ? x : due ? { ...b, big: 'TRADE DUE', sub: `${rested.day}, PC silent`, tone: 'bad' } : { ...b, big: 'PAUSED', sub: `until ${rested.until}`, tone: 'off' })) }; };
const askPause = () => import('./jarvis-screens.js?v=17').then((m) => m.pause()).then((p) => { rested = p; if (raw0) { setData(raw0); dispatchEvent(new Event('jarvis:numbers')); } }).catch(() => { /* the plain words stay */ }); let raw0 = null;
function setData(d) {
  if (!d || !Array.isArray(d.arcs)) return; raw0 = d; d = calmed(d); H.data = d; let rest = 0;
  for (const a of d.arcs) { const p = P[a.k]; if (p) { p.l.textContent = a.label; p.v.textContent = a.big; p.s.textContent = a.sub; p.p.dataset.tone = a.tone; } if (a.k === 'b') rest = a.tone === 'off' || /PAUSED|OFF|CLOSED/.test(a.big) ? 1 : 0; }
  P.p.p.hidden = !d.price || d.price === '—'; P.p.l.textContent = 'NQ'; P.p.v.textContent = d.price; P.p.s.textContent = 'last price from the PC'; P.p.p.dataset.tone = 'ice';
  if (!host.dataset.said && H.state !== 'listening') host.querySelector('.jcore-b').textContent = d.boot; host.dataset.level = d.level; host.dataset.live = d.has ? '1' : '0'; host.dataset.rest = String(rest);
}
const onData = (e) => { try { setData(dataOf(e.detail)); } catch (err) { /* the last numbers stay */ } };
addEventListener('ren:data', onData); if (window.REN && window.REN.last) onData({ detail: window.REN.last.m }); setTimeout(askPause, 0); setInterval(askPause, 9e5);
host.dataset.motion = H.motion;

/* ------------------------------------------------------------------ what hangs on the walls */
let scr = null, scrAt = 0, scrT = 0;
async function walls() {
  if (Date.now() - scrAt < 4000) { clearTimeout(scrT); scrT = setTimeout(walls, 4200); return; } scrAt = Date.now();
  if (!scr) scr = await import('./jarvis-screens.js?v=17').catch(() => null); if (!scr) return;
  try { list = (await scr.screens()) || []; } catch (e) { return; } window.JPICTURE.screens = list;
  if (room) { try { room.screens(list); } catch (e) { /* bare glass */ } } const U = $('mons'), open = $('mon'); U.textContent = '';
  list.forEach((s) => { const li = el('li'), b = el('button'); b.type = 'button'; b.append(el('b', '', s.name)); if (s.say) b.append(el('span', '', s.say)); b.addEventListener('click', () => tapped(s.id)); li.append(b); U.append(li); });
  if (!open.hidden && open.dataset.id) fill(open.dataset.id);
}
addEventListener('ren:data', walls); addEventListener('jarvis:smart', walls); addEventListener('olympus:list', () => { scrAt = 0; walls(); });      // his list changed: the Planner panel shows it

const ASK = { trading: 'How did my last trades go?', accounts: 'How are my accounts?', payout: 'How close is ATLAS to payout?', planner: 'What is on my planner?', data: 'What does the gamma hub say?', agency: 'How many hot leads do I have?', bots: 'Is the bot running?', news: "What's on this week?" };
function fill(id) {
  const s = list.find((x) => x.id === id); if (!s) return false; $('mon').dataset.id = id; $('monN').textContent = s.name; $('monS').textContent = s.say || 'Nothing on file for this one right now.';
  const o = $('monO'); o.hidden = !s.href; if (s.href) o.href = s.href; o.textContent = `Open ${s.name === 'News and events' ? 'the news' : s.name.replace(/^The /, 'the ')}`; $('monQ').hidden = !ASK[id]; return true;
}
/** a tap on a monitor (or on its line in the desk): it comes to him, with its numbers and one Open button */
function tapped(id) {
  if (!id || (place === 'mon' && $('mon').dataset.id === id)) { if (place === 'mon') back(); return; } if (place === 'answer' && front === id) return;
  if (window.JPAGE) window.JPAGE.hush(); stop(); if (!fill(id)) return; card.dataset.empty = '1'; $('mon').hidden = false; H.setState('idle'); fly(id, part(list.find((x) => x.id === id))); toTop();
}
function back() { $('mon').hidden = true; fly(null); H.setState('idle'); draw(); }
$('monX').addEventListener('click', back); $('monQ').addEventListener('click', () => { const q = ASK[$('mon').dataset.id]; if (q && window.JPAGE) window.JPAGE.show(q, null, false); });
addEventListener('jarvis:ask', () => { $('mon').hidden = true; showOn = false; early2 = null; fly(null); if (room && room.dark) room.dark(); });

/* which monitor an answer belongs to: his question first, then the pages it links to, then the file it came from */
const KNOW = [['planner', /\bplanner\b|\btasks?\b|to-?do|remind|my (day|list|calendar)|calendar\/|what should i do/i], ['payout', /payout|pay ?out|first \$?250|my cut|mffu\.html/i], ['news', /\bnews\b|\bcpi\b|\bnfp\b|\bfed\b|\bfomc\b|earnings|on this week|economic/i],
  ['agency', /\bleads?\b|agency|clients?\b|call first|web ?sites?|proposal/i], ['data', /gamma|\bgex\b|vix|vxn|volatil|liquidity|\bdix\b|dark ?pool|regime|curve|\blevels?\b|hubs\//i],
  ['accounts', /accounts?\b|balance|\broom\b|danger|draw ?down|to pass|\b(25|50)k\b|rapid|atlas|zlarior|\bodds\b/i], ['bots', /\bbots?\b|\bpc\b|paused?|trading come back|keep-?alive|armed|bots\.html/i], ['trading', /\btrades?\b|\bnq\b|session|candle|journal|strategy|chart|trading\.html/i], ['personal', /personal\.html/i]];
export function wallOf(r, q) {
  const v = (r && r.visual) || {}, tries = [q, v.title, ((r && r.links) || []).map((l) => l && l.href).join(' '), r && r.from];
  for (const t of tries) { if (!t) continue; const k = KNOW.find((x) => x[1].test(String(t).replace(/focus session/gi, ''))); if (k) return k[0]; } return v.data && v.data.holo ? 'data' : null;      // a shape with no wall of its own (notes, a timeline) is drawn on the data monitor
}
/** an answer is here: the picture that answers THIS question (jarvis-picture.js) grows out of the core -> true when the room has it (with 3D the page never draws a second one under the words). No picture = the core and the words */
function show(r, q) { const id = wallOf(r, q), v = choose(r, q, list); $('mon').hidden = true; if (!alive()) { fly(null); return false; } if (!v) { fly(id && list.some((s) => s.id === id) ? id : null, null); return true; } front = null; lastV = undefined; try { room.focus(null); } catch (e) { /* the core stays */ } if (!(room.light && room.light(v))) early2 = v; mode(); lay(); return true; }
let lastV, showOn = false, early2 = null;
/** put this on the screen (jarvis:show): over the words when an answer is open, else it has the screen to itself. beside = next to the one that is there */
function onScreen(v, beside) { if (!v || !room || !room.light) return false; if (!alive()) return false; if (place === 'home' || place === 'mon' || place === 'mission') { $('mon').hidden = true; if (front) fly(null); showOn = true; mode(); } if (front) { front = null; room.focus(null); } if (!room.light(v, beside)) { showOn = !!(room.holo && room.holo.cards.length); mode(); return false; } mode(); toTop(); later1(); return true; }
let early = null; addEventListener('jarvis:show', (e) => { const v = e.detail; if (onScreen(v, v && v.beside)) { if (e.cancelable) e.preventDefault(); } else if (!(room && room.holo)) early = v; });
addEventListener('rx:holo', () => { if (early2 && room && room.holo) { const v = early2; early2 = null; if (place === 'answer') room.light(v); lay(); return; } if (early && room && room.holo) { const v = early; early = null; onScreen(v); return; } if (!room || !room.holo || room.holo.cards.length) return; if (showOn) { showOn = false; mode(); later1(); } else if (front && lastV && room.holo.can(lastV) && room.front) { front = null; lastV = undefined; room.focus(null); lay(); } else if (place === 'answer') lay(); });
function fly(id, visual) { front = id; lastV = visual || undefined; if (room) { try { room.focus(id, visual === undefined ? undefined : visual || null); } catch (e) { front = null; } } mode(); lay(); }

/* ------------------------------------------------------------------ where things are */
const vh = () => innerHeight;
function mode() {
  const has = card.dataset.empty !== '1', busy = card.dataset.busy === '1' && $('ansa').dataset.wait === '1', was = place;
  place = showOn && !has && $('jcap').hidden ? 'show' : (H.state === 'listening' && !(H.talk && has && !heardT)) || !$('jcap').hidden ? 'home' : has ? (busy ? 'think' : 'answer') : !$('mon').hidden ? 'mon' : misOn ? 'mission' : 'home';
  host.dataset.mode = place; R.dataset.jm = place; if (was !== place && !(window.JASK && window.JASK.pics.length)) $('q').placeholder = R.dataset.jt ? 'Or type it' : place === 'answer' ? 'Ask a follow-up' : place === 'mission' ? 'Change it, or ask' : 'Ask anything';
  if (room) { try { room.set(TO[H.state] || (place === 'answer' || place === 'mon' || place === 'show' ? 'answer' : working ? 'think' : 'idle')); if (H.state === 'listening' && front && place === 'home') room.focus(null); else if (was === 'home' && front && place !== 'home') room.focus(front, lastV || null); drawn++; } catch (e) { /* the still */ } }
  if (was !== place) lay(); holdSoon();
}
/* the iPhone's back swipe closes what is open (an answer, a monitor, Your talks) instead of leaving the page; back from a page an answer opened = that answer is still here */
let held = false, mine = 0, holdT = 0; const talksOn = () => R.classList.contains('talks-on'), holdSoon = () => { clearTimeout(holdT); holdT = setTimeout(hold, 250); };
function hold() {
  const open = place !== 'home' || talksOn() || (H.state === 'listening' && card.dataset.empty !== '1'); try {
    if (open && !held) { held = true; history.pushState({ jr: 1 }, ''); } else if (!open && held) { held = false; if (history.state && history.state.jr) { mine++; history.back(); } return; }
    if (held && history.state && history.state.jr) { const id = place === 'answer' && window.JTALKS ? window.JTALKS.idOf($('ansq').textContent) : null; if ((history.state.id || null) !== id) history.replaceState({ jr: 1, id }, ''); }
  } catch (e) { /* no history here */ }
}
addEventListener('popstate', () => { if (mine) { mine--; return; } if (!held) return; held = false; if (talksOn()) { window.JTALKS.shut(); if (place !== 'home') holdSoon(); } else if (place === 'mon') back(); else if (place === 'mission') window.JLIVE.fold(); else if (place === 'show') room.dark(); else $('ansX').click(); });
addEventListener('jarvis:reply', holdSoon); addEventListener('jarvis:talks', holdSoon);
function again() {
  let s = null; try { s = history.state; } catch (e) { /* none */ } if (!s || !s.jr) return; held = true; const x = s.id && window.JTALKS && window.JTALKS.at(s.id);
  if (!x || !window.JPAGE || card.dataset.empty !== '1' || Date.now() - x.t > 12 * 36e5) { holdSoon(); return; } window.JPAGE.card(x.q, x.a, [x.f, `asked ${timeOf(x.t)}`].filter(Boolean).join(' \u00b7 '), x.l, true); show({ links: x.l }, x.q);
}
const holoUp = () => !!(room && room.holo && room.holo.cards.length);
/** one short line and nothing else (jarvis-few.js): the reactor keeps the screen and the words stand at the bottom, above the field -> how high they are, or 0 */
function low() {
  const line = card.dataset.rich === 'line'; if ((R.dataset.few !== '1' && !line) || !alive() || innerHeight < 560 || R.dataset.big || !(place === 'think' || (place === 'answer' && (card.dataset.few === '1' || line) && card.dataset.open !== '1' && !(front && lastV) && !holoUp()))) return 0;
  const t = card.getBoundingClientRect().top; let b = 0; for (const e of card.children) if (e.id !== 'ansX' && e.offsetHeight) b = Math.max(b, e.getBoundingClientRect().bottom - t); return b && b < innerHeight * .34 ? b : 0;
}
/** the words start where the front monitor ends */
function lay() {
  const head = $('toDesk').getBoundingClientRect().bottom + 6, h = vh(), band = clamp(h * 0.37, 200, 350), dockTop = R.hasAttribute('data-talk') ? Math.min($('jtalk').getBoundingClientRect().top, h * .68) : $('dock').getBoundingClientRect().top + kb();
  const few = low(); R.toggleAttribute('data-plain', !!few); let top = place === 'think' ? h * 0.6 : head + band; if (few) top = Math.max(h * .5, dockTop - Math.max(few, 96) - 26);
  R.style.setProperty('--shade', Math.round(clamp(h - dockTop, 200, h * 0.6)) + 'px');
  if (room) { try { room.space({ top: Math.round(head), full: !!few, bottom: Math.round(few ? h - top : place === 'home' || place === 'think' || place === 'show' ? Math.max(120, h - dockTop) : place === 'mission' && innerWidth > 1020 && innerWidth > h ? h - Math.min(dockTop, document.querySelector('.mi-h').getBoundingClientRect().top || dockTop) : h - head - band) }); if (!few && (front || holoUp()) && alive() && place !== 'think') { const r = room.rect(); if (r && r.h > 40) top = clamp(r.y + r.h + (lastV ? 22 : 0), 180, h * (h < 500 ? 0.3 : 0.58)); if (h <= 500 && innerWidth > innerHeight && innerWidth < 1021 && holoUp()) top = head - 8; } } catch (e) { /* the band */ } }
  if (!few && place !== 'think' && !((front || holoUp()) && alive())) top = h * (place === 'mission' ? 0.36 : alive() ? 0.47 : 0.4);
  R.style.setProperty('--top', Math.round(top + 8) + 'px'); const f = ([...$('dock').children].find((e) => !e.hidden && !/^(jsay|first|miTab)$/.test(e.id) && !/mi-foh/.test(e.className) && e.offsetHeight > 0) || $('ask')).getBoundingClientRect(); R.style.setProperty('--dock', Math.round(h - f.top - kb() + 8) + 'px'); if (deskIn && scrollY < 40) dim();      // measured once while the page was still being put together: the desk is not on the screen
}
const later1 = () => { lay(); setTimeout(lay, 420); setTimeout(lay, 1100); };
addEventListener('jarvis:step', () => setTimeout(lay, 60));      // the step line and Stop push the words up: never under the bar
function dim() { const y = Math.max(0, scrollY), h = vh(); R.style.setProperty('--dim', clamp((y - (place === 'home' ? 0 : 6)) / (h * (place === 'home' ? 0.34 : 0.2)), 0, 1).toFixed(3)); const d = $('desk').getBoundingClientRect().top < h * 0.55; if (d !== deskIn) { deskIn = d; $('toDesk').setAttribute('aria-label', d ? 'Back to the room' : 'Monitors, tools and settings'); R.classList.toggle('desk', d); run1(); } }
let deskIn = false; addEventListener('scroll', dim, { passive: true });
const toTop = () => scrollTo({ top: 0, behavior: calm() ? 'auto' : 'smooth' });
$('toDesk').addEventListener('click', () => { if (deskIn) { toTop(); return; } $('desk').scrollIntoView({ block: 'start', behavior: calm() ? 'auto' : 'smooth' }); $('deskH').focus({ preventScroll: true }); });

/* the keyboard: iPhone keeps the page's size and slides it, so the field is lifted by what the keyboard covers */
let kbd = 0; const kb = () => kbd;
function keys() {
  const v = window.visualViewport, on = !!v && v.scale < 1.05 && innerHeight - v.height > 120, mine = D.activeElement === $('q');
  kbd = on && mine ? Math.max(0, Math.round(innerHeight - v.height - v.offsetTop)) : 0; R.classList.toggle('kb', on && mine); R.classList.toggle('kbo', on && !mine);
  R.style.setProperty('--kb', kbd + 'px'); R.style.setProperty('--vt', (on && mine ? Math.round(v.offsetTop) : 0) + 'px');
}
if (window.visualViewport) { visualViewport.addEventListener('resize', keys); visualViewport.addEventListener('scroll', keys); } $('q').addEventListener('focus', () => { if ($('q').value && $('q').value.trim() === $('ansq').textContent.trim()) $('q').value = ''; setTimeout(keys, 60); });   /* his spoken question is above the answer: a tap starts a new one */ $('q').addEventListener('blur', () => setTimeout(keys, 60));
addEventListener('resize', later1); if (window.ResizeObserver) new ResizeObserver(() => lay()).observe($('dock'));

/* ------------------------------------------------------------------ the engine: after the film, asleep when nobody sees it */
const film = () => R.classList.contains('oly-intro-on') || R.classList.contains('forge-on');
function run1() { if (!room) return; try { if (D.hidden || film() || nap || R.classList.contains('talks-on') || (deskIn && H.state === 'idle')) room.stop(); else room.start(); } catch (e) { /* its own business */ } }
/* nobody touched it for a while: the room stands still, the phone stays cool */
let nap = false, napT = 0; const REST = 75e3;
function awake() { clearTimeout(napT); napT = setTimeout(() => { if (H.state !== 'idle' || H.talk || working || (R.dataset.calm && R.dataset.calm !== 'night')) { awake(); return; } nap = true; run1(); }, REST); if (nap) { nap = false; run1(); } }
for (const k of ['pointerdown', 'keydown', 'scroll', 'jarvis:ask']) addEventListener(k, awake, { passive: true }); awake();
function lost(x) { view.dataset.on = x ? '0' : '1'; host.dataset.gl = x ? '0' : '1'; lay(); }
function mount() {
  if (room || film() || !window.ROOM) return;
  try { room = window.ROOM.mount(cv, { still: calm(), onTap: tapped, onReady: () => { lost(false); later1(); } }); } catch (e) { room = null; }
  if (!room) { lost(true); return; } cv.addEventListener('room:lost', later1); cv.addEventListener('room:back', () => { lost(false); if (front) fly(front, lastV || null); });
  try { if (list.length) room.screens(list); } catch (e) { /* bare glass */ } mode(); later1(); run1();
}
new MutationObserver(() => { mount(); run1(); }).observe(R, { attributes: true, attributeFilter: ['class'] }); D.addEventListener('visibilitychange', run1);

/* ------------------------------------------------------------------ today's files (now.js of the page's one JARVIS, asked once a minute) */
let SAY = null, W = null, N = null, at = 0, busy = null;
const model = () => (window.REN && window.REN.last ? window.REN.last.m : null);
let hearing = false;      // the watch: ready a moment after the page (its pack loads later), so he waits for it here and draws again
async function hearWatch(J) { if (hearing) return; hearing = true; try { for (let i = 0; i < 40 && !J.watch; i++) await new Promise((r) => setTimeout(r, 250)); if (J.watch && !SAY) { const x = await J.watch.speak(); J.watch.visit(); if (x) { SAY = { ...x, day: W && W.today }; draw(); } } } catch (e) { /* the plain line stays */ } hearing = false; }
function read(force) {
  if (busy) return busy; if (!force && W && Date.now() - at < 60e3) return Promise.resolve();
  busy = (async () => {
    const J = window.JARVIS_SMART; if (!J) return; await J.ready; if (!J.now) return;
    const r = await Promise.all([J.now.world(), J.now.night()]); W = r[0]; N = r[1]; at = Date.now(); if (SAY && SAY.day !== W.today) SAY = null; if (!SAY) hearWatch(J);
  })().catch(() => {}).then(() => { busy = null; });
  return busy;
}
function planner() {                                                // today's open tasks: this phone only, never sent anywhere
  try { const l = JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), d = W && W.today; return Array.isArray(l) && d ? l.filter((x) => x && x.text && !x.done && x.due && x.due <= d).map((x) => String(x.text).slice(0, 60)) : []; } catch (e) { return []; }
}
function draw() {
  let h = null, qs = []; try { h = headOf(W, N, model()); qs = questionsOf(W, N, window.JPAGE ? window.JPAGE.asked() : []); } catch (e) { /* the page's own three stay */ }
  const G = window.JHELLO; if (G) h = { line: G.line, sub: [h && /^(Today keeps|One thing is due today)/.test(h.line) ? `${h.line} ${h.sub || ''}`.trim() : '', G.sub].filter(Boolean).join(' ') };      // the morning's own sentence (jarvis-hello.js); what trading needs today stays under it
  const F = first(); told = null; if (F && h && (!G || /\b(things?|one) (is|are) due\b/i.test(h.line)) && !(W && W.today && /^Today keeps/.test(h.line) && F.day !== 'today')) { told = F; h = { line: F.line.replace(/(\d) ([AP]M)\b/g, '$1\u00a0$2'), sub: whyOn === F.line ? why(F) : F.rest ? `${F.rest} more ${F.rest === 1 ? 'thing' : 'things'} ${F.day}.${/paused/i.test(h.sub || '') ? ' ' + h.sub : ''}` : h.sub }; }      // the thing itself, not that there is one
  if (SAY && !(told && whyOn === told.line)) { told = { line: SAY.line, say: SAY.why }; h = { line: SAY.line, sub: SAY.why }; qs = [{ q: SAY.ask, why: '' }].concat(qs.filter((x) => x.q !== SAY.ask)).slice(0, 3); if (!D.hidden) window.JARVIS_SMART.watch.shown(SAY.key); }      // the watch speaks first when it matters, but never over a reason he just opened
  if (H.state === 'listening') return; const line = $('jline'), sub = host.querySelector('.jcore-b');
  host.dataset.why = told && whyOn === told.line ? '1' : '0'; if (told) { line.tabIndex = 0; line.setAttribute('role', 'button'); line.setAttribute('aria-expanded', host.dataset.why === '1'); } else for (const k of ['role', 'tabindex', 'aria-expanded']) line.removeAttribute(k);
  if (h) { host.dataset.said = '1'; line.textContent = h.line; sub.textContent = h.sub; }
  else { delete host.dataset.said; const b = H.data ? H.data.boot : '', i = b.indexOf('. '); line.textContent = i > 0 ? b.slice(0, i + 1) : 'Ask me anything.'; sub.textContent = b || 'Your accounts, the bots, payouts, dates and your day.'; }
  if (qs.length && W) {
    qs = hourly(qs, Date.now(), window.JPAGE ? window.JPAGE.asked() : []); if (window.JTALKS) window.JTALKS.picks(qs);
    const S = $('sugg'), key = JSON.stringify(qs); if (S.dataset.k !== key) {
      S.dataset.k = key; S.textContent = '';
      qs.forEach((x) => { const b = document.createElement('button'), t = document.createElement('b'), w = document.createElement('small'); b.type = 'button'; b.className = 'rm-chip'; b.dataset.q = x.q; t.textContent = x.q; w.textContent = x.why; b.append(t, w); S.append(b); });
    }
  }
  const f = $('factsHint'); if (f && N) f.textContent = N.fresh ? 'live' : N.asOf ? 'as of ' + N.asOf.replace(/,.*$/, '') : '';
}
let told = null, whyOn = ''; { const l = $('jline'), tap = () => { if (H.state === 'listening' || place !== 'home' || !told) return; whyOn = whyOn === told.line ? '' : told.line; const w = told.say || why(told); draw(); if (whyOn && window.JPAGE) { window.JPAGE.prime(); window.JPAGE.say(w); } }; l.addEventListener('click', tap); l.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); tap(); } }); }
addEventListener('jarvis:tasks', () => draw());
const refresh = () => read().then(draw);
import('./jarvis-edge.js?v=3').catch(() => { /* the page works without them */ }); addEventListener('jarvis:hello', () => draw()); import('./jarvis-hello.js?v=3').catch(() => { /* the plain line stays */ });

/* what the answer card says about itself moves the page */
new MutationObserver(mode).observe(card, { attributes: true, attributeFilter: ['data-empty', 'data-busy'] }); new MutationObserver(mode).observe($('ansa'), { attributes: true, attributeFilter: ['data-wait'] });
$('ansX').addEventListener('click', () => { if (window.JPAGE) window.JPAGE.hush(); card.dataset.empty = '1'; showOn = false; fly(null); if (room && room.dark) room.dark(); H.setState('idle'); draw(); toTop(); });

/* ------------------------------------------------------------------ Brief me */
let run = 0, tick = 0;
const btn = $('brief');
function face(on, line, of) { btn.setAttribute('aria-pressed', on ? 'true' : 'false'); $('briefb').textContent = on ? 'Stop' : 'Brief me'; $('briefs').textContent = on ? (of ? `Line ${line} of ${of}` : 'Reading your files') : '20 seconds'; }
/* while he reads it out, the monitor each line comes from is the one that is lit */
const LINE = { 'Right now': 'bots', Today: 'planner', 'Next for you': 'planner', 'First payout': 'payout', 'Tightest account': 'accounts', 'Your planner': 'planner', 'Next big news': 'news' };
function look(id) { if (room && room.read) { try { room.read(id || null); } catch (e) { /* no light */ } } }
function caption(l, i, n) {
  $('jsay').hidden = true; $('jcap').hidden = false; mode(); look(LINE[l.k]); $('capk').textContent = l.k; const t = $('capt'); t.textContent = ''; t.dataset.long = l.cap.length > 62 ? '1' : '0';
  const ws = l.cap.split(' ').map((w, k) => { const s = document.createElement('span'); s.textContent = w; if (k) t.append(' '); t.append(s); return s; });
  const b = $('capbar'); if (b.children.length !== n) { b.textContent = ''; for (let k = 0; k < n; k++) b.append(document.createElement('i')); }
  [...b.children].forEach((x, k) => { x.style.setProperty('--p', k < i ? 1 : 0); });
  return (f) => { const u = Math.max(0, Math.min(1, f)); ws.forEach((s, k) => s.classList.toggle('on', k < Math.ceil(u * ws.length))); b.children[i].style.setProperty('--p', u.toFixed(3)); };
}
const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
/** no voice: the same captions at reading speed */
const readable = (l, lit, mine) => new Promise((ok) => { const est = words(l.say) / WPS * 1000 + 250, t0 = performance.now(); let last = 0; const step = (now) => { if (mine !== run) { ok(); return; } lit(Math.min(1, (now - t0) / est)); if (now - last > 330) { last = now; H.word(); } if (now - t0 > est + 400) ok(); else tick = requestAnimationFrame(step); }; tick = requestAnimationFrame(step); });
function rest() { cancelAnimationFrame(tick); look(null); $('jcap').hidden = true; $('jsay').hidden = false; face(false); mode(); }
function stop() { if (btn.getAttribute('aria-pressed') !== 'true') return; run++; rest(); H.setState('idle'); }
async function brief() {
  const P = window.JPAGE; if (!P) return; stop(); P.hush(); const mine = ++run;
  P.prime();                                                        // inside the tap: the iPhone's word for "this page may talk"
  face(true); H.setState('thinking'); card.dataset.empty = '1'; $('mon').hidden = true; fly(null); toTop();
  await Promise.race([read(), wait(9000)]); if (mine !== run) return;
  let b = null; try { b = briefOf(W, N, model(), planner()); } catch (e) { b = null; }
  if (!b) { rest(); H.setState('idle'); P.card('Brief me', "I can't read your files right now. Check the signal and tap Brief me again.", ''); return; }
  H.setState('speaking'); const n = b.lines.length, V = P.speakOn() ? window.JVOICE : null; let at = -1, lit = null, r = null;
  const line = (i) => { if (i === at || mine !== run) return; if (lit) lit(1); at = i; face(true, i + 1, n); lit = caption(b.lines[i], i, n); };
  line(0); if (V) { r = await V.say(b.lines.map((l) => l.say), { quiet: true, onsentence: (_, k, i) => line(i), onword: (w, k, of, i) => { line(i); if (lit && mine === run) lit((k + 1) / of); } }).done; if (mine !== run) return; if (r.why === 'stop') { stop(); return; } }
  if (!r || r.why !== 'end') { H.setState('speaking'); for (let i = Math.max(0, at); i < n; i++) { at = -1; line(i); await readable(b.lines[i], lit, mine); if (mine !== run) return; } }
  lit(1);
  await wait(500); if (mine !== run) return;
  rest(); H.setState('idle'); P.card('Brief me', b.lines.map((l) => `${l.k}: ${l.cap}`).join('\n'), b.from); draw();
}
btn.addEventListener('click', () => { if (btn.getAttribute('aria-pressed') === 'true') { window.JPAGE.hush(); stop(); } else brief(); });
window.JHOME = { refresh, brief, stop, mission(v) { misOn = !!v; if (v) { $('mon').hidden = true; fly(null); } mode(); later1(); }, work(v) { if (working === !!v) return; working = !!v; awake(); mode(); }, front: show, onScreen, tap: tapped, renew: () => { scrAt = 0; return walls(); }, get room() { return room; }, get place() { return place; } };

/* ------------------------------------------------------------------ the folds, the feeds */
function toHash() { const id = location.hash.slice(1), box = { settings: 'setBox', alerts: 'setBox', tools: 'toolsBox' }[id]; if (!box) return; $(box).open = true; setTimeout(() => { try { $(id === 'tools' ? 'toolsBox' : id).scrollIntoView({ block: 'start' }); scrollBy(0, -16); } catch (e) { /* stays */ } }, 60); }
addEventListener('hashchange', toHash); toHash();
let t = 0; const later = () => { clearTimeout(t); t = setTimeout(() => { if (Date.now() - at > 60e3) refresh(); else draw(); }, 200); };
addEventListener('ren:data', later); addEventListener('pageshow', later); document.addEventListener('visibilitychange', () => { if (document.hidden) { if (btn.getAttribute('aria-pressed') === 'true') { window.JPAGE.hush(); stop(); } } else { awake(); said(); later(); } });
addEventListener('jarvis:smart', refresh); draw(); if (window.JARVIS_SMART) refresh();
mount(); mode(); said(); walls().then(again); dim();
