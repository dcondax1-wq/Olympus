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
const nowMs = () => (clockOff ? clockOff + (Date.now() - T0) : Date.now()), off = () => S.daysOff(D.vol), model = (id) => { try { return LOOKUP[id].s.model(D, nowMs()); } catch (_) { return { ok: false, big: '', line: 'This file could not be read.', mean: '', not: '', src: '', day: '', d: null }; } };

/* ------------------------------------------------------------------ the files, read again every 10 minutes */
async function load() {
  await Promise.all(Object.entries(S.FILES).map(async ([k, f]) => { try { const r = await fetch('../' + f, { cache: 'no-cache' }); if (r.ok) D[k] = await r.json(); } catch (_) { /* the last good copy stays, its date shows its age */ } })); loaded = Date.now(); facts(); fresh(); }
function facts() { const x = SUP().data ? SUP().data() : {}; D.M = x.M || null; D.five = x.five || []; }
addEventListener('ren:data', () => setTimeout(() => { facts(); fresh(); }, 60)); addEventListener('super:five', () => { facts(); fresh(); });

/* ------------------------------------------------------------------ one screen on the glass */
const tiles = new Set();
function paint(cv, id, m, big) {
  const w = cv.clientWidth, h = cv.clientHeight; if (!w || !h) return; const r = Math.min(devicePixelRatio || 1, 3), W = Math.round(w * r), H = Math.round(h * r), g = cv.getContext('2d'); if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
  const key = id + (big ? '+' : ''), first = !calm && !drawn.has(key), t0 = performance.now(), my = (cv._n = (cv._n || 0) + 1), fs = big ? Math.max(13, Math.min(34, w / (B.dataset.view === 'wall' ? 46 : 66))) : Math.max(13, Math.min(20, w / 22)); drawn.add(key);
  const one = (p) => { g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h); g.shadowBlur = 0; if (m.ok && m.d) { try { DRAW[id](g, w, h, m.d, { big, p, fs }); cv.dataset.ok = '1'; } catch (e) { cv.dataset.ok = '0'; console.error('screen ' + id, e); } } };
  if (!first) { one(1); return; } (function f() { if (cv._n !== my) return; const p = Math.min(1, (performance.now() - t0) / 900); one(p); if (p < 1) requestAnimationFrame(f); })();
}
function tile(id, words) {
  const b = el('button', 'tile'); b.type = 'button'; b.dataset.id = id; const top = el('span', 'th'), n = el('span', 'tn', LOOKUP[id].s.title), v = el('b', 'tv'), c = el('canvas'), l = el('span', 'tl'); c.setAttribute('aria-hidden', 'true'); top.append(n, v); b.append(top, c); if (words) b.append(l);
  b.addEventListener('click', () => { if (view === 'wall') { wall(false); } open(id, b); }); const x = { id, b, v, c, l, fill() { const m = model(id); v.textContent = m.big || 'No data'; l.textContent = m.line; b.setAttribute('aria-label', `${LOOKUP[id].s.title}: ${m.big}. ${m.line} Open it.`); b.classList.toggle('none', !m.ok); paint(c, id, m, false); } }; tiles.add(x); b._x = x; return b;
}
const drop = (box) => { [...box.querySelectorAll('.tile')].forEach((b) => tiles.delete(b._x)); box.textContent = ''; };
const shown = (x) => x.b.isConnected && x.b.offsetParent !== null;
function fresh() { if (B.classList.contains('off')) return; if (!bank.length) banks(); tiles.forEach((x) => { if (shown(x)) x.fill(); }); if (cur) stage(cur); }

/* ------------------------------------------------------------------ the banks: which screens, by the hour; the accounts and the notes have their own panel */
function banks(front) {
  const room = innerHeight >= 1000 ? 3 : 2, want = S.programme(nowMs(), off()).list.concat('move', 'levels', 'news', 'gamma', 'nq', 'flow', 'rates', 'grade').filter((x, i, L) => x !== 'accounts' && x !== 'research' && L.indexOf(x) === i); if (!want.includes('clock')) want.splice(1, 0, 'clock'); if (front && front !== 'accounts') { const i = want.indexOf(front); if (i >= 0) want.splice(i, 1); want.splice(room, 0, front); }
  const L = want.slice(0, room * 2); if (L.join() === bank.join()) return; bank = L; const a = $('tl'), b = $('tr'); drop(a); drop(b); L.forEach((id, i) => (i < room ? a : b).append(tile(id))); requestAnimationFrame(() => tiles.forEach((x) => { if (shown(x)) x.fill(); }));
}
function light(id) { if (view !== 'talk') return; if (id && id !== 'accounts' && !bank.includes(id)) banks(id); $('sys').classList.toggle('lit', id === 'accounts'); tiles.forEach((x) => x.b.classList.toggle('lit', x.id === id)); }

/* ------------------------------------------------------------------ one big screen */
function stage(id) {
  const m = model(id), s = LOOKUP[id].s; $('sgT').textContent = s.title; $('sgB').textContent = m.big; $('sgL').textContent = m.line; $('sgM').textContent = m.mean; $('sgN').textContent = m.not; $('sgS').textContent = S.stamp(m, nowMs()); $('sgWhy').hidden = !m.mean;
  $('sgGo').href = s.href; $('sgAsk').hidden = !m.ok; $('stage').classList.toggle('none', !m.ok); paint($('sgC'), id, m, true);
}
function lockEsc(on) { try { const k = navigator.keyboard; if (k && document.fullscreenElement) { if (on) k.lock(['Escape']).catch(() => {}); else k.unlock(); } } catch (_) { /* Esc leaves full screen then */ } }
let from = null;
function open(id, src) {
  if (!LOOKUP[id]) return; const was = cur; cur = id; if (view !== 'wall') { if (!was) from = src || document.activeElement; lockEsc(true); } $('stage').hidden = false; B.classList.add('staged'); if (HALL.kick) HALL.kick(); stage(id);
  if (!calm && !was && src && src.getBoundingClientRect) { const a = src.getBoundingClientRect(), b = $('stage').getBoundingClientRect(); if (a.width && b.width) $('stage').animate([{ transformOrigin: '0 0', transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width},${a.height / b.height})`, opacity: .3 }, { transformOrigin: '0 0', transform: 'none', opacity: 1 }], { duration: 260, easing: 'cubic-bezier(.2,.8,.2,1)' }); }
  if (view !== 'wall' && src) $('sgX').focus({ preventScroll: true });
}
function close() { if (!cur) return false; cur = null; $('stage').hidden = true; B.classList.remove('staged'); if (view !== 'deck') lockEsc(false); if (from && from.isConnected && from.focus) from.focus({ preventScroll: true }); from = null; return true; }
function step(by) { const L = view === 'wall' ? list : S.SCREENS.map((s) => s.id); if (view === 'wall') { show(wi + by); return LOOKUP[list[wi]].s; } const i = cur ? (L.indexOf(cur) + by + L.length) % L.length : by > 0 ? 0 : L.length - 1; open(L[i]); return LOOKUP[L[i]].s; }

/* ------------------------------------------------------------------ every screen at once */
function all(on) {
  if (on === false) { if (view !== 'deck') return; view = 'talk'; B.dataset.view = view; drop($('deck')); $('deck').hidden = true; lockEsc(false); $('bAll').setAttribute('aria-expanded', 'false'); fresh(); return; }
  if (view === 'wall') wall(false); close(); view = 'deck'; B.dataset.view = view; const k = $('deck'); drop(k); k.hidden = false; S.SCREENS.forEach((s) => k.append(tile(s.id, true))); lockEsc(true); $('bAll').setAttribute('aria-expanded', 'true'); requestAnimationFrame(fresh); k.scrollTop = 0;
}

/* ------------------------------------------------------------------ the wall */
const HOLD = 24000; let lock = null, wt = 0, ansT = 0;
async function awake(on) { try { if (on && !lock && navigator.wakeLock && !document.hidden) { lock = await navigator.wakeLock.request('screen'); lock.addEventListener('release', () => { lock = null; }); } else if (!on && lock) { const l = lock; lock = null; await l.release(); } } catch (_) { lock = null; } }
document.addEventListener('visibilitychange', () => { if (!document.hidden && view === 'wall') awake(true); });
function wall(on) {
  if (on === false) { if (view !== 'wall') return; view = 'talk'; B.dataset.view = view; clearTimeout(wt); awake(false); $('wall').hidden = true; drop($('wS')); B.classList.remove('night', 'answer'); B.style.translate = ''; if (HALL.rest) HALL.rest(0); cur = null; $('stage').hidden = true; B.classList.remove('staged'); history.replaceState(null, '', location.pathname); banks(); fresh(); return; }
  all(false); close(); view = 'wall'; B.dataset.view = view; list = []; wi = -1; held = false; $('wall').hidden = false; $('out').hidden = true; if (HALL.lift) HALL.lift(0); if (HALL.rest) HALL.rest(24); awake(true); if (document.activeElement) document.activeElement.blur(); plan(); show(0); tick(); wakeUp();
}
function plan() { const p = S.programme(nowMs(), off()), k = p.list.filter((id) => model(id).ok), L = k.length ? k : ['clock']; B.classList.toggle('night', !!p.dim); $('wP').textContent = p.word; if (L.join() !== list.join()) { list = L; wi = Math.min(Math.max(0, wi), L.length - 1); return true; } return false; }
function show(i) {
  clearTimeout(wt); plan(); const n = list.length; wi = ((i % n) + n) % n; const id = list[wi], next = []; for (let k = 1; k < n && next.length < 3; k++) next.push(list[(wi + k) % n]); const box = $('wS'), had = [...box.children].map((b) => b.dataset.id);
  if (had.join() !== next.join()) { drop(box); next.forEach((x) => box.append(tile(x))); requestAnimationFrame(() => tiles.forEach((x) => { if (shown(x)) x.fill(); })); }
  open(id); const st = $('stage'); if (!calm && n > 1) st.animate([{ opacity: 0, transform: 'translateX(24px)' }, { opacity: 1, transform: 'none' }], { duration: 380, easing: 'cubic-bezier(.2,.8,.2,1)' }); wt = setTimeout(() => { if (!held && !B.classList.contains('answer')) show(wi + 1); else wt = setTimeout(() => show(held ? wi : wi + 1), HOLD); }, HOLD);
}
function tick() {
  const s = S.session(nowMs(), off()), e = S.et(nowMs()); if (view === 'wall') { const h = Math.floor(s.min / 60); $('wT').textContent = `${h % 12 || 12}:${String(s.min % 60).padStart(2, '0')}`; $('wD').textContent = `${h < 12 ? 'AM' : 'PM'} New York, ${S.dayName(e.ymd)}`; $('wM').textContent = s.line;
    if (e.sec === 0) { const k = Math.floor(e.min / 2) % 9; B.style.translate = `${(k % 3 - 1) * 5}px ${(Math.floor(k / 3) - 1) * 4}px`; }                                        // nothing stands still long enough to burn in
    if (e.min === 245 && e.sec < 2 && Date.now() - T0 > 36e5) location.replace(location.pathname + '?wall=1'); }                                                                                   // 4:05 AM: the page starts fresh, so a new version arrives by itself
  tiles.forEach((x) => { if (LIVE.has(x.id) && shown(x)) x.fill(); }); if (cur && (LIVE.has(cur) || e.sec === 0)) stage(cur); if (e.sec === 0 && view === 'talk' && e.min % 5 === 0 && !B.classList.contains('asked')) banks();
}
setInterval(() => { if (document.hidden || B.classList.contains('off')) return; tick(); if (Date.now() - loaded > 6e5) { loaded = Date.now(); load(); } }, 1000);
let idleT = 0; function wakeUp() { if (view !== 'wall') return; B.classList.add('hand'); clearTimeout(idleT); idleT = setTimeout(() => B.classList.remove('hand'), 3500); } addEventListener('pointermove', wakeUp, { passive: true }); $('wX').addEventListener('click', () => wall(false));

/* ------------------------------------------------------------------ what he says or types about the screens; everything else is the brain's */
function command(q) {
  const c = S.command(q); if (!c) return null; const say = (t) => ({ text: t, say: t });
  if (c.do === 'open') { const m = model(c.id); if (view === 'wall') { const i = list.indexOf(c.id); if (i < 0) { list.splice(wi + 1, 0, c.id); show(wi + 1); } else show(i); held = false; } else open(c.id); return say(m.line); }
  if (c.do === 'wall') { if (!c.on) { if (view !== 'wall') return say('The wall is not running.'); wall(false); return say('Back at the desk.'); } if (!wide()) return say('The wall needs a computer or a TV. All screens are under Screens here.'); wall(true); return say('The wall is running. Say my name and ask.'); }
  if (c.do === 'step') { const s = step(c.by); return say(s.title + '. ' + model(s.id).line); }
  if (c.do === 'close') { if (!close()) all(false); return say('Closed.'); }
  if (c.do === 'all') { all(); return say(`${S.SCREENS.length} screens. Say show me, and the name of one.`); }
  if (c.do === 'hold') { held = true; return say('I stay on this one.'); } if (c.do === 'go') { held = false; if (view === 'wall') show(wi + 1); return say('Going on.'); }
  if (c.do === 'ears') { ears.stop(); put('super.ears', 'off'); return say(LINES.off); } if (c.do === 'keys') { keys(true); return say('Here are the keys.'); } return null;
}
/** the answer is on the glass: the screen that goes with it comes forward; on the wall it takes the big place, then the wall goes on */
function answered(q, r) {
  const id = S.screenFor(q); if (view === 'deck') all(false); if (view === 'talk') { close(); light(id); return; }
  if (view === 'wall') { B.classList.add('answer'); clearTimeout(ansT); const n = String((r && r.text) || '').length; ansT = setTimeout(() => { B.classList.remove('answer'); $('out').hidden = true; const i = list.indexOf(id); show(i >= 0 ? i : wi + 1); }, Math.min(45000, 12000 + n * 55)); }
}

/* ------------------------------------------------------------------ ears across the room */
const ears = createEars({ busy: () => B.dataset.state === 'speaking' || B.dataset.state === 'thinking', onask: (t) => { if (SUP().ask) SUP().ask(t, { voice: true }); }, onstop: () => { if (SUP().quiet) SUP().quiet(); },
  onstate: (s) => { const b = $('bEars'); b.setAttribute('aria-pressed', String(s.on)); $('earsT').textContent = s.on ? 'Hears "JARVIS"' : 'Hear me across the room'; B.classList.toggle('ears', s.on); B.classList.toggle('heard', s.phase === 'heard'); $('wE').textContent = s.on ? s.line : 'Press H to let me hear "JARVIS" across the room'; if (view !== 'wall') $('hint').textContent = s.line; if (HALL.set && B.dataset.state === 'idle') HALL.set(s.phase === 'heard' ? 'listening' : 'idle'); } });
$('bEars').hidden = !ears.can; const hear = () => { if (ears.on()) { ears.stop(); put('super.ears', 'off'); } else { if (SUP().wake) SUP().wake(); ears.start().then((ok) => { if (ok) put('super.ears', 'on'); }); } }; $('bEars').addEventListener('click', hear);
let earsWere = false; addEventListener('jarvis:talk', (e) => { const live = (e.detail || {}).phase !== 'off'; if (live && ears.on()) { earsWere = true; ears.stop('Talk is on: I hear you without my name.'); } else if (!live && earsWere) { earsWere = false; ears.start(); } });   // one microphone, one listener

/* ------------------------------------------------------------------ the keys */
function keys(on) { const k = $('keys'); if (on && !k.open) { k.showModal(); } else if (!on && k.open) k.close(); }
$('keysX').addEventListener('click', () => keys(false)); $('keys').addEventListener('click', (e) => { if (e.target === $('keys')) keys(false); });
addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || B.classList.contains('off') || $('keys').open) return; const inp = e.target.closest && e.target.closest('input'), typing = inp && (inp.id !== 'q' || inp.value), k = e.key, done = () => { e.preventDefault(); e.stopImmediatePropagation(); };
  if (k === 'Escape' || (k === 'Backspace' && !inp)) { if (cur && view !== 'wall') { close(); done(); } else if (view === 'deck') { all(false); done(); } else if (view === 'wall') { wall(false); done(); } else if (inp) { inp.blur(); done(); } return; }
  if (typing) return; if (k === 'ArrowRight' || k === 'ArrowLeft') { if (view === 'deck' && !cur) { const L = [...$('deck').children], i = L.indexOf(document.activeElement); L[(i + (k === 'ArrowRight' ? 1 : -1) + L.length) % L.length].focus(); } else step(k === 'ArrowRight' ? 1 : -1); done(); return; }
  if ((k === 'ArrowUp' || k === 'ArrowDown') && view === 'deck' && !cur) { const L = [...$('deck').children], i = Math.max(0, L.indexOf(document.activeElement)), c = Math.max(1, Math.round($('deck').clientWidth / L[0].offsetWidth)); L[Math.min(L.length - 1, Math.max(0, i + (k === 'ArrowDown' ? c : -c)))].focus(); done(); return; }
  if (k === '?') { keys(true); done(); return; } if (inp) return;
  if (/^[1-9]$/.test(k) && S.SCREENS[k - 1]) { if (view === 'wall') wall(false); open(S.SCREENS[k - 1].id); done(); return; } const K = k.toLowerCase();
  if (K === 'a') { if (view === 'deck') all(false); else all(); done(); } else if (K === 'w') { if (wide()) wall(view !== 'wall'); done(); } else if (K === 'h' && ears.can) { hear(); done(); } else if (K === 'v') { $('voice').click(); done(); } else if (k === '/') { if (view === 'wall') wall(false); $('q').focus(); done(); } else if (k === ' ' && view === 'wall') { held = !held; $('wP').textContent = held ? 'Held on this screen' : S.programme(nowMs(), off()).word; done(); }
}, true);
$('bAll').addEventListener('click', () => (view === 'deck' ? all(false) : all())); $('bWall').addEventListener('click', () => wall(true)); $('bKeys').addEventListener('click', () => keys(true)); $('sgX').addEventListener('click', () => close()); $('sgP').addEventListener('click', () => step(-1)); $('sgF').addEventListener('click', () => step(1));
$('sgAsk').addEventListener('click', () => { const q = LOOKUP[cur].s.ask; close(); all(false); if (SUP().wake) SUP().wake(); if (SUP().ask) SUP().ask(q); });
let rz = 0; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (view === 'wall' && !wide()) wall(false); bank = []; banks(); fresh(); }, 160); });
let sx = null; $('stage').addEventListener('touchstart', (e) => { sx = e.touches[0].clientX; }, { passive: true }); $('stage').addEventListener('touchend', (e) => { if (sx == null) return; const d = e.changedTouches[0].clientX - sx; sx = null; if (Math.abs(d) > 60) step(d < 0 ? 1 : -1); }, { passive: true });

window.SUPERWALL = { command, answered, open, close, all, wall, step, light, load, hear: ears.hear, status: () => ({ view, cur, bank: bank.slice(), list: list.slice(), held, loaded: !!loaded, night: B.classList.contains('night'), ears: ears.on(), awake: !!lock }) };
const go = () => { if (B.classList.contains('off')) { setTimeout(go, 120); return; } load(); facts(); fresh(); const P = new URLSearchParams(location.search); if (P.get('wall') === '1' && wide()) { wall(true); if (get('super.ears') === 'on' && ears.can && navigator.permissions) navigator.permissions.query({ name: 'microphone' }).then((p) => { if (p.state === 'granted') ears.start(); }).catch(() => {}); } if (P.get('screen')) open(P.get('screen')); }; go();
