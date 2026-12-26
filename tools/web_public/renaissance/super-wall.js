/* THE COMMAND CENTER (wave 12-26, renaissance/super.html): twelve live screens around JARVIS, all from the site's own files (super-data.js), painted by super-draw.js.
 *   the banks   two screens left, two right, picked by the hour; the one that goes with an answer comes forward
 *   one big     click a screen, a number key, or "show me gamma": the picture with its words, what it means and what it cannot tell
 *   all         every screen at once (key A, "show everything")
 *   the wall    runs by itself all day on a TV (key W, "wall mode", super.html?wall=1): the hour picks the screens, the files are read again every 10 minutes, the
 *               picture moves a few pixels so nothing burns in, the display stays awake, at night only a dim clock. Private answers are never put on the wall.
 *   ears        "JARVIS, ..." across the room, off until he switches it on (super-ears.js)
 * Nothing here can trade, buy, or send. window.SUPERWALL = { command, answered, open, close, all, wall, step, status }. */
import * as S from './super-data.js?v=1';
import { DRAW, LIVE } from './super-draw.js?v=1';
import { createEars, LINES } from './super-ears.js?v=1';
const $ = (id) => document.getElementById(id), B = document.body, HALL = window.HALL || {}, SUP = () => window.SUPER || {};
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, wide = () => matchMedia('(min-width:1021px)').matches;
const get = (k) => { try { return localStorage.getItem(k); } catch (_) { return null; } }, put = (k, v) => { try { localStorage.setItem(k, v); } catch (_) { /* not kept */ } };
const D = {}, drawn = new Set(); let at = 0, view = 'talk', cur = null, bank = [], list = [], wi = 0, held = false, lastT = 0, loaded = 0;
const LOOKUP = Object.fromEntries(S.SCREENS.map((s, i) => [s.id, { s, n: i + 1 }])), T0 = Date.now(), clockOff = Number(new URLSearchParams(location.search).get('at')) || 0;   // ?at=<ms> = look at another hour (tests)
const ORDER = S.SCREENS.map((s) => s.id);
const nowMs = () => (clockOff ? clockOff + (Date.now() - T0) : Date.now()), off = () => S.daysOff(D.vol), model = (id) => { try { return LOOKUP[id].s.model(D, nowMs()); } catch (_) { return { ok: false, big: '', line: 'This file could not be read.', mean: '', not: '', src: '', day: '', d: null }; } };

/* ------------------------------------------------------------------ the files, read again every 10 minutes */
async function load() {
  await Promise.all(Object.entries(S.FILES).map(async ([k, f]) => { try { const r = await fetch('../' + f, { cache: 'no-cache' }); if (r.ok) D[k] = await r.json(); } catch (_) { /* the last good copy stays, its date shows its age */ } })); await mine(); loaded = Date.now(); facts(); if (view === 'wall' && plan()) show(wi); fresh(); }
function facts() { const x = SUP().data ? SUP().data() : {}; D.M = x.M || null; D.five = x.five || []; }
/* his own planner, read where it lives (this device); only the desk shows it */
let PC = null; async function mine() { try { if (!PC) PC = await import('./plancore.js?v=7'); const T = PC.normTasks(JSON.parse(get(PC.TASKS_KEY) || '[]')), ST = PC.normState(JSON.parse(get(PC.KEY) || 'null')), s = PC.todaySummary(T, ST, nowMs()), marks = new Set(PC.DAY_MARKS.map((m) => m[0])); D.my = { events: s.events.filter((e) => !marks.has(e.title)), tasks: s.tasks, min: S.et(nowMs()).min }; } catch (_) { D.my = null; } }
addEventListener('ren:data', () => setTimeout(() => { facts(); fresh(); }, 60)); addEventListener('super:five', () => { facts(); fresh(); });

/* ------------------------------------------------------------------ one screen on the glass */
const tiles = new Set();
function paint(cv, id, m, big) {
  const w = cv.clientWidth, h = cv.clientHeight; if (!w || !h) return; const r = Math.min((devicePixelRatio || 1) * (cv.currentCSSZoom || 1), 3), W = Math.round(w * r), H = Math.round(h * r), g = cv.getContext('2d'); if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
  const key = id + (big ? '+' : ''), first = !calm && !drawn.has(key), t0 = performance.now(), my = (cv._n = (cv._n || 0) + 1), tv = B.dataset.view === 'wall', fs = big ? Math.max(13, tv ? w / 46 : Math.min(26, w / 66)) : Math.max(13, tv ? w / 24 : Math.min(20, w / 22)); drawn.add(key);
  const one = (p) => { g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h); g.shadowBlur = 0; if (m.ok && m.d) { try { DRAW[id](g, w, h, m.d, { big, p, fs }); cv.dataset.ok = '1'; } catch (e) { cv.dataset.ok = '0'; console.error('screen ' + id, e); } } };
  if (!first) { one(1); return; } (function f() { if (cv._n !== my) return; const p = Math.min(1, (performance.now() - t0) / 900); one(p); if (p < 1) requestAnimationFrame(f); })();
}
function tile(id, words, big) {
  const b = el('button', 'tile'); b.type = 'button'; b.dataset.id = id; const top = el('span', 'th'), n = el('span', 'tn', LOOKUP[id].s.title), v = el('b', 'tv'), c = el('canvas'), l = el('span', 'tl'); c.setAttribute('aria-hidden', 'true'); top.append(n, v); b.append(top, c); if (words) b.append(l);
  b.addEventListener('click', () => { if (view === 'wall') { wall(false); } open(id, b); }); const x = { id, b, v, c, l, fill() { const m = model(id); v.textContent = m.big || 'No data'; l.textContent = m.line; b.setAttribute('aria-label', `${LOOKUP[id].s.title}: ${m.big}. ${m.line} Open it.`); b.classList.toggle('none', !m.ok); paint(c, id, m, !!big); } }; tiles.add(x); b._x = x; return b;
}
const drop = (box) => { [...box.querySelectorAll('.tile')].forEach((b) => tiles.delete(b._x)); box.textContent = ''; };
const shown = (x) => x.b.isConnected && x.b.offsetParent !== null;
function fresh() { if (B.classList.contains('off')) return; if (!bank.length) banks(); tiles.forEach((x) => { if (shown(x)) x.fill(); }); if (cur) stage(cur); }

/* his own picks stay on the desk and on the wall, whatever the hour (this device only) */
const pins = () => { try { return JSON.parse(get('super.pins') || '[]').filter((x) => LOOKUP[x]).slice(0, 4); } catch (_) { return []; } };
function pin(id, on) { const L = pins().filter((x) => x !== id); if (on) L.push(id); put('super.pins', JSON.stringify(L.slice(-4))); bank = []; banks(); if (cur) stage(cur); }

/* ------------------------------------------------------------------ the banks: which screens, by the hour; the accounts and the notes have their own panel */
function banks(front) {
  const room = innerHeight / ($('app').currentCSSZoom || 1) >= 1000 ? 3 : 2, want = pins().concat(S.programme(nowMs(), off()).list,'move', 'levels', 'news', 'gamma', 'nq', 'flow', 'rates', 'grade').filter((x, i, L) => x !== 'accounts' && x !== 'research' && L.indexOf(x) === i); if (!want.includes('clock')) want.splice(Math.max(1, pins().length), 0, 'clock'); if (front && front !== 'accounts') { const i = want.indexOf(front); if (i >= 0) want.splice(i, 1); want.splice(room, 0, front); }
  const L = want.slice(0, room * 2); if (L.join() === bank.join()) return; bank = L; const a = $('tl'), b = $('tr'); drop(a); drop(b); L.forEach((id, i) => (i < room ? a : b).append(tile(id))); requestAnimationFrame(() => tiles.forEach((x) => { if (shown(x)) x.fill(); }));
}
function light(id) { if (view !== 'talk') return; if (id && id !== 'accounts' && !bank.includes(id)) banks(id); $('sys').classList.toggle('lit', id === 'accounts'); tiles.forEach((x) => x.b.classList.toggle('lit', x.id === id)); }

/* ------------------------------------------------------------------ one big screen */
function stage(id) {
  const m = model(id), s = LOOKUP[id].s; $('sgT').textContent = s.title; $('sgB').textContent = m.big; $('sgL').textContent = m.line; $('sgM').textContent = m.mean; $('sgN').textContent = m.not; $('sgS').textContent = S.stamp(m, nowMs()); $('sgWhy').hidden = !m.mean;
  const pd = pins().includes(id); $('sgPin').setAttribute('aria-pressed', String(pd)); $('sgPin').textContent = pd ? 'Pinned to the desk' : 'Pin to the desk'; $('sgGo').href = s.href; $('sgAsk').hidden = !m.ok; $('stage').classList.toggle('none', !m.ok); paint($('sgC'), id, m, true);
}
function lockEsc(on) { try { const k = navigator.keyboard; if (k && document.fullscreenElement) { if (on) k.lock(['Escape']).catch(() => {}); else k.unlock(); } } catch (_) { /* Esc leaves full screen then */ } }
let from = null;
function open(id, src) {
  if (!LOOKUP[id]) return; const was = cur; cur = id; if (view !== 'wall') { if (!was) from = src || document.activeElement; lockEsc(true); } $('stage').hidden = false; B.classList.add('staged'); if (HALL.kick) HALL.kick(); stage(id);
  if (!calm && !was && src && src.getBoundingClientRect) { const a = src.getBoundingClientRect(), b = $('stage').getBoundingClientRect(); if (a.width && b.width) $('stage').animate([{ transformOrigin: '0 0', transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width},${a.height / b.height})`, opacity: .3 }, { transformOrigin: '0 0', transform: 'none', opacity: 1 }], { duration: 260, easing: 'cubic-bezier(.2,.8,.2,1)' }); }
  if (view !== 'wall' && src) $('sgX').focus({ preventScroll: true });
}
function close() { if (!cur) return false; cur = null; $('stage').hidden = true; B.classList.remove('staged'); if (view !== 'deck') lockEsc(false); if (from && from.isConnected && from.focus) from.focus({ preventScroll: true }); from = null; return true; }
function step(by) { const L = view === 'wall' ? list : ORDER; if (view === 'wall') { show(wi + by); return LOOKUP[list[wi]].s; } const i = cur ? (L.indexOf(cur) + by + L.length) % L.length : by > 0 ? 0 : L.length - 1; open(L[i]); return LOOKUP[L[i]].s; }

/* ------------------------------------------------------------------ every screen at once */
function all(on) {
  const some = Array.isArray(on) ? on : null;
  if (on === false) { if (view !== 'deck') return; view = 'talk'; B.dataset.view = view; drop($('deck')); $('deck').hidden = true; lockEsc(false); $('bAll').setAttribute('aria-expanded', 'false'); fresh(); return; }
  if (view === 'wall') wall(false); close(); view = 'deck'; B.dataset.view = view; const k = $('deck'); drop(k); k.hidden = false; k.dataset.n = some ? some.length : 'all'; (some || ORDER).forEach((id) => k.append(tile(id, true, !!some))); lockEsc(true); $('bAll').setAttribute('aria-expanded', 'true'); requestAnimationFrame(fresh); k.scrollTop = 0;
}

/* ------------------------------------------------------------------ the wall */
const HOLD = 24000; let extra = null,   // a screen he asked for that this hour does not show by itself
  lock = null, wt = 0, ansT = 0;
async function awake(on) { try { if (on && !lock && navigator.wakeLock && !document.hidden) { lock = await navigator.wakeLock.request('screen'); lock.addEventListener('release', () => { lock = null; }); } else if (!on && lock) { const l = lock; lock = null; await l.release(); } } catch (_) { lock = null; } }
document.addEventListener('visibilitychange', () => { if (!document.hidden && view === 'wall') awake(true); });
function wall(on) {
  if (on === false) { if (view !== 'wall') return; view = 'talk'; B.dataset.view = view; clearTimeout(wt); awake(false); $('wall').hidden = true; drop($('wS')); B.classList.remove('night', 'answer'); B.style.translate = ''; if (HALL.rest) HALL.rest(0); cur = null; $('stage').hidden = true; B.classList.remove('staged'); history.replaceState(null, '', location.pathname); banks(); fresh(); return; }
  all(false); close(); view = 'wall'; B.dataset.view = view; list = []; wi = -1; held = false; $('wall').hidden = false; $('out').hidden = true; if (HALL.lift) HALL.lift(0); if (HALL.rest) HALL.rest(24); awake(true); if (document.activeElement) document.activeElement.blur(); plan(); show(0); tick(); wakeUp();
}
function plan() { const p = S.programme(nowMs(), off()), k = [...new Set((p.dim ? [] : pins()).concat(p.list))].filter((id) => !LOOKUP[id].s.private && model(id).ok), L = k.length ? k : ['clock']; if (extra && !L.includes(extra)) L.push(extra); B.classList.toggle('night', !!p.dim); $('wP').textContent = p.word; if (L.join() !== list.join()) { list = L; wi = Math.min(Math.max(0, wi), L.length - 1); return true; } return false; }
function show(i) {
  clearTimeout(wt); plan(); const n = list.length; wi = ((i % n) + n) % n; const id = list[wi], next = []; for (let k = 1; k < n && next.length < 3; k++) next.push(list[(wi + k) % n]); const box = $('wS'), had = [...box.children].map((b) => b.dataset.id);
  if (had.join() !== next.join()) { drop(box); next.forEach((x) => box.append(tile(x))); requestAnimationFrame(() => tiles.forEach((x) => { if (shown(x)) x.fill(); })); }
  open(id); const st = $('stage'); if (!calm && n > 1) st.animate([{ opacity: 0, transform: 'translateX(24px)' }, { opacity: 1, transform: 'none' }], { duration: 380, easing: 'cubic-bezier(.2,.8,.2,1)' }); wt = setTimeout(() => { if (!held && !B.classList.contains('answer')) show(wi + 1); else wt = setTimeout(() => show(held ? wi : wi + 1), HOLD); }, HOLD);
}
/* a reload leaves full screen, so only when the page itself has changed since it was opened */
const self0 = fetch(location.pathname, { cache: 'no-cache' }).then((r) => (r.ok ? r.text() : null)).catch(() => null);
async function renew() { try { const a = await self0, r = await fetch(location.pathname, { cache: 'no-store' }), b = r.ok ? await r.text() : null; if (a && b && a !== b) location.replace(location.pathname + '?wall=1'); } catch (_) { /* tomorrow */ } }
function tick() {
  if (HALL.flow) HALL.flow(S.session(nowMs(), off()).open ? .11 : 0);   // light runs along the floor only while the futures market is open
  const s = S.session(nowMs(), off()), e = S.et(nowMs()); if (view === 'wall') { const h = Math.floor(s.min / 60); $('wT').textContent = `${h % 12 || 12}:${String(s.min % 60).padStart(2, '0')}`; $('wD').textContent = `${h < 12 ? 'AM' : 'PM'} New York, ${S.dayName(e.ymd)}`; $('wM').textContent = s.line;
    if (e.sec === 0) { const k = Math.floor(e.min / 2) % 9; B.style.translate = `${(k % 3 - 1) * 5}px ${(Math.floor(k / 3) - 1) * 4}px`; }                                        // nothing stands still long enough to burn in
    if (e.min === 245 && e.sec < 2 && Date.now() - T0 > 36e5) renew(); }                                                                                   // 4:05 AM: a new version, if there is one
  tiles.forEach((x) => { if (LIVE.has(x.id) && shown(x)) x.fill(); }); if (cur && (LIVE.has(cur) || e.sec === 0)) stage(cur); if (e.sec === 0 && view === 'talk' && e.min % 5 === 0 && !B.classList.contains('asked')) banks();
}
setInterval(() => { if (document.hidden || B.classList.contains('off')) return; tick(); if (Date.now() - loaded > 6e5) { loaded = Date.now(); load(); } }, 1000);
let idleT = 0; function wakeUp() { if (view !== 'wall') return; B.classList.add('hand'); clearTimeout(idleT); idleT = setTimeout(() => B.classList.remove('hand'), 3500); } addEventListener('pointermove', wakeUp, { passive: true }); $('wX').addEventListener('click', (e) => { e.stopPropagation(); wall(false); }); $('wall').addEventListener('click', (e) => { if (e.target.closest('button')) return; if (SUP().wake) SUP().wake(); if (SUP().full && !document.fullscreenElement) SUP().full(true); });

/* ------------------------------------------------------------------ the walk: he goes from screen to screen and says each one; any key, tap or question stops it */
let walk = 0, walking = false;
async function tour() {
  const my = ++walk, P = S.programme(nowMs(), off()), L = [...new Set(pins().concat(P.dim ? [] : P.list, ['accounts', 'news', 'move', 'weeks']))].filter((id) => (view !== 'wall' || !LOOKUP[id].s.private) && model(id).ok).slice(0, 6); if (view === 'deck') all(false); held = walking = true; B.classList.remove('answer');
  for (const id of L) { if (view === 'wall') { if (!list.includes(id)) { extra = id; plan(); } show(list.indexOf(id)); } else open(id); const done = await (SUP().speak ? SUP().speak(`${LOOKUP[id].s.title}. ${model(id).line}`) : false); if (my !== walk) return; if (!done) { held = walking = false; return; } await new Promise((r) => setTimeout(r, 500)); if (my !== walk) return; }
  walk++; held = walking = false; if (view === 'wall') show(0); else close();
}
const halt = () => { if (!walking) return; walk++; held = walking = false; if (SUP().quiet) SUP().quiet(); }; addEventListener('pointerdown', halt, true);

/* ------------------------------------------------------------------ what he says or types about the screens; everything else is the brain's */
function command(q) {
  halt(); const c = S.command(q); if (!c) return null; const say = (t) => ({ text: t, say: t });
  if (c.do === 'cast') { if (Date.now() - wallAt > 12000) return say('No wall is open. Say: open the wall on the other screen.'); post({ t: 'cmd', q: c.q }); return say('On the wall.'); }
  if (c.do === 'wall2') { second(); return say('The wall opens in its own window. Drag it to the TV.'); }
  if (c.do === 'open') { const m = model(c.id); if (view === 'wall') { if (LOOKUP[c.id].s.private) return say('That one is private, so it stays off the wall.'); const i = list.indexOf(c.id); if (i < 0) { extra = c.id; plan(); } show(list.indexOf(c.id)); held = false; } else open(c.id); return say(m.line); }
  if (c.do === 'wall') { if (!c.on) { if (view !== 'wall') return say('The wall is not running.'); wall(false); return say('Back at the desk.'); } if (!wide()) return say('The wall needs a computer or a TV. All screens are under Screens here.'); wall(true); return say('The wall is running. Say my name and ask.'); }
  if (c.do === 'some') { const ids = c.ids.filter((x) => view !== 'wall' || !LOOKUP[x].s.private); if (view === 'wall') { ids.forEach((x) => { extra = x; plan(); }); show(list.indexOf(ids[0])); return say(model(ids[0]).line); } all(ids); return say(ids.map((x) => `${LOOKUP[x].s.title}: ${model(x).big}`).join('. ') + '.'); }
  if (c.do === 'pin') { pin(c.id, c.on); return say(c.on ? `${LOOKUP[c.id].s.title} stays on your desk.` : `${LOOKUP[c.id].s.title} is off your desk.`); }
  if (c.do === 'tour') { setTimeout(tour, 0); return { text: 'Here we go.', say: '', own: true }; }
  if (c.do === 'step') { const s = step(c.by); return say(s.title + '. ' + model(s.id).line); }
  if (c.do === 'close') { if (!close()) all(false); return say('Closed.'); }
  if (c.do === 'all') { all(); return say(`${S.SCREENS.length} screens. Say show me, and the name of one.`); }
  if (c.do === 'hold') { held = true; return say('I stay on this one.'); } if (c.do === 'go') { held = false; if (view === 'wall') show(wi + 1); return say('Going on.'); }
  if (c.do === 'ears') { ears.stop(); put('super.ears', 'off'); return say(LINES.off); } if (c.do === 'keys') { keys(true); return say('Here are the keys.'); } return null;
}
/** the answer is on the glass: the screen that goes with it comes forward; on the wall it takes the big place, then the wall goes on */
function answered(q, r, op) {
  const id = S.screenFor(q); if (view !== 'wall' && !op) { const t = S.forWall(r, D.my); if (t && S.screenFor(q) !== 'day') post({ t: 'answer', q, text: t }); }
  if (view === 'deck') all(false); if (view === 'talk') { close(); light(id); return; }
  if (view === 'wall') { B.classList.add('answer'); clearTimeout(ansT); const n = String((r && r.text) || '').length; ansT = setTimeout(() => { B.classList.remove('answer'); $('out').hidden = true; const i = list.indexOf(id); show(i >= 0 ? i : wi + 1); }, Math.min(45000, 12000 + n * 55)); }
}

/* ------------------------------------------------------------------ two windows on one computer: the desk talks to the wall on the other screen (this browser only, nothing leaves it) */
const bc = 'BroadcastChannel' in window ? new BroadcastChannel('olympus.super') : null; let wallAt = 0; const post = (m) => { if (bc) bc.postMessage(m); };
if (bc) bc.onmessage = (e) => { const m = e.data || {}; if (m.t === 'wall') { wallAt = Date.now(); return; } if (view !== 'wall') return; if (m.t === 'cmd') command(String(m.q || '')); else if (m.t === 'answer' && SUP().show) SUP().show(String(m.q || ''), String(m.text || '')); };
setInterval(() => { if (view === 'wall') post({ t: 'wall' }); }, 5000);
async function second() { let f = 'popup,width=1280,height=720'; const u = location.pathname + '?wall=1', w = window.open(u, 'olympusWall', f); if (!w) { $('hint').textContent = 'The browser blocked the new window. Allow pop-ups for this page.'; return; } try { if (window.screen.isExtended && window.getScreenDetails) { const d = await window.getScreenDetails(), o = d.screens.find((x) => x !== d.currentScreen); if (o) { w.moveTo(o.availLeft, o.availTop); w.resizeTo(o.availWidth, o.availHeight); } } } catch (_) { /* he drags it there */ } }

/* a soft two-note tone when it hears his name: he is across the room and cannot see the light */
let AC = null; function tone() { try { if (!AC) return; const t = AC.currentTime; [[660, 0], [990, .09]].forEach(([hz, d]) => { const o = AC.createOscillator(), g = AC.createGain(); o.frequency.value = hz; o.connect(g); g.connect(AC.destination); g.gain.setValueAtTime(0, t + d); g.gain.linearRampToValueAtTime(.06, t + d + .015); g.gain.exponentialRampToValueAtTime(.0004, t + d + .22); o.start(t + d); o.stop(t + d + .25); }); } catch (_) { /* silent */ } }

/* ------------------------------------------------------------------ ears across the room */
const ears = createEars({ busy: () => B.dataset.state === 'speaking' || B.dataset.state === 'thinking', onask: (t) => { if (SUP().ask) SUP().ask(t, { voice: true }); }, onstop: () => { if (SUP().quiet) SUP().quiet(); },
  onstate: (s) => { if (s.phase === 'heard') tone(); const b = $('bEars'); b.setAttribute('aria-pressed', String(s.on)); $('earsT').textContent = s.on ? 'Hearing you' : 'Hear me'; B.classList.toggle('ears', s.on); B.classList.toggle('heard', s.phase === 'heard'); $('wE').textContent = s.on ? s.line : 'Press H to let me hear "JARVIS" across the room'; if (view !== 'wall') $('hint').textContent = s.line; if (HALL.set && B.dataset.state === 'idle') HALL.set(s.phase === 'heard' ? 'listening' : 'idle'); } });
$('bEars').hidden = !ears.can; const hear = () => { if (ears.on()) { ears.stop(); put('super.ears', 'off'); } else { if (SUP().wake) SUP().wake(); try { AC = AC || new (window.AudioContext || window.webkitAudioContext)(); AC.resume(); } catch (_) { AC = null; } ears.start().then((ok) => { if (ok) put('super.ears', 'on'); }); } }; $('bEars').addEventListener('click', hear);
let earsWere = false; addEventListener('jarvis:talk', (e) => { const live = (e.detail || {}).phase !== 'off'; if (live && ears.on()) { earsWere = true; ears.stop('Talk is on: I hear you without my name.'); } else if (!live && earsWere) { earsWere = false; ears.start(); } });   // one microphone, one listener

/* ------------------------------------------------------------------ the keys */
function keys(on) { const k = $('keys'); if (on && !k.open) { k.showModal(); } else if (!on && k.open) k.close(); }
$('keysX').addEventListener('click', () => keys(false)); $('keys').addEventListener('click', (e) => { if (e.target === $('keys')) keys(false); });
addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || B.classList.contains('off') || $('keys').open) return; const inp = e.target.closest && e.target.closest('input'), typing = inp && (inp.id !== 'q' || inp.value), k = e.key; halt(); const done = () => { e.preventDefault(); e.stopImmediatePropagation(); };
  if (k === 'Escape' || (k === 'Backspace' && !inp)) { if (cur && view !== 'wall') { close(); done(); } else if (view === 'deck') { all(false); done(); } else if (view === 'wall') { wall(false); done(); } else if (inp) { inp.blur(); done(); } return; }
  if (typing) return; if (k === 'ArrowRight' || k === 'ArrowLeft') { if (view === 'deck' && !cur) { const L = [...$('deck').children], i = L.indexOf(document.activeElement); L[(i + (k === 'ArrowRight' ? 1 : -1) + L.length) % L.length].focus(); } else step(k === 'ArrowRight' ? 1 : -1); done(); return; }
  if ((k === 'ArrowUp' || k === 'ArrowDown') && view === 'deck' && !cur) { const L = [...$('deck').children], i = Math.max(0, L.indexOf(document.activeElement)), c = Math.max(1, Math.round($('deck').clientWidth / L[0].offsetWidth)); L[Math.min(L.length - 1, Math.max(0, i + (k === 'ArrowDown' ? c : -c)))].focus(); done(); return; }
  if (k === '?') { keys(true); done(); return; } if (inp) return;
  if (/^[1-9]$/.test(k) && S.SCREENS[k - 1]) { if (view === 'wall') wall(false); open(S.SCREENS[k - 1].id); done(); return; } const K = k.toLowerCase();
  if (K === 'a') { if (view === 'deck') all(false); else all(); done(); } else if (k === 'W' && e.shiftKey) { second(); done(); } else if (K === 'w') { if (wide()) wall(view !== 'wall'); done(); } else if (K === 'h' && ears.can) { hear(); done(); } else if (K === 't') { tour(); done(); } else if (K === 'v') { $('voice').click(); done(); } else if (k === '/') { if (view === 'wall') wall(false); $('q').focus(); done(); } else if (k === ' ' && view === 'wall') { held = !held; $('wP').textContent = held ? 'Held on this screen' : S.programme(nowMs(), off()).word; done(); }
}, true);
$('bAll').addEventListener('click', () => (view === 'deck' ? all(false) : all())); $('bWall').addEventListener('click', () => wall(true)); $('bKeys').addEventListener('click', () => keys(true)); $('sgX').addEventListener('click', () => close()); $('sgP').addEventListener('click', () => step(-1)); $('sgF').addEventListener('click', () => step(1));
$('sgPin').addEventListener('click', () => pin(cur, !pins().includes(cur)));
$('sgAsk').addEventListener('click', () => { const q = LOOKUP[cur].s.ask; close(); all(false); if (SUP().wake) SUP().wake(); if (SUP().ask) SUP().ask(q); });
let rz = 0; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (view === 'wall' && !wide()) wall(false); bank = []; banks(); fresh(); }, 160); });
let sx = null; $('stage').addEventListener('touchstart', (e) => { sx = e.touches[0].clientX; }, { passive: true }); $('stage').addEventListener('touchend', (e) => { if (sx == null) return; const d = e.changedTouches[0].clientX - sx; sx = null; if (Math.abs(d) > 60) step(d < 0 ? 1 : -1); }, { passive: true });

/* ------------------------------------------------------------------ on a phone the back swipe closes the open screen first, then the list, then leaves */
let held2 = false, skip = false; const marked = () => !!(history.state && history.state.sup);
new MutationObserver(() => { if (wide()) return; const on = !!cur || view === 'deck'; if (on && !held2) { held2 = true; if (!marked()) history.pushState({ sup: 1 }, ''); } else if (!on && held2) { held2 = false; if (marked()) { skip = true; history.back(); } } }).observe(B, { attributes: true, attributeFilter: ['class', 'data-view'] });
addEventListener('popstate', () => { if (skip) { skip = false; return; } if (wide()) return; if (cur && view === 'deck') { close(); history.pushState({ sup: 1 }, ''); } else { held2 = false; if (cur) close(); all(false); } });

window.SUPERWALL = { forWall: (r) => S.forWall(r, D.my), rescue: (q, t) => S.rescue(q, t, D, nowMs()), command, answered, open, close, all, wall, step, light, load, hear: ears.hear, status: () => ({ view, cur, bank: bank.slice(), list: list.slice(), held, loaded: !!loaded, night: B.classList.contains('night'), ears: ears.on(), awake: !!lock }) };
const go = () => { if (B.classList.contains('off')) { setTimeout(go, 120); return; } load(); facts(); fresh(); const P = new URLSearchParams(location.search); if (P.get('wall') === '1' && wide()) { wall(true); if (get('super.ears') === 'on' && ears.can && navigator.permissions) navigator.permissions.query({ name: 'microphone' }).then((p) => { if (p.state === 'granted') ears.start(); }).catch(() => {}); } if (P.get('screen')) open(P.get('screen')); }; go();
