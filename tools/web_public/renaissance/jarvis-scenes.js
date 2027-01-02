/* THE SCENES (owner 2026-12-31, "the best JARVIS"): what the room does beside answering. Everything here is his word or his tap, and his word ends it.
 *   suit up      the reactor builds itself (jarvis-suit.js): once when a call begins, and on "suit up". A tap, Escape or his first word hurries it. "Stop suiting up" = no more by itself
 *   war room     a wide screen: six parts of his business as holograms in a half circle round the core. A tap brings one to the front. "Leave the war room"
 *   calm view    an iPad on a stand, a phone on its side: the reactor, the hour, the next thing on his list. The screen stays on, dark from 11 PM to 6 AM. No money on it. A tap leaves it
 *   the mood     the core's light answers to today's real result, the hour and an open warning: colour depth and speed, eased over seconds, never a beat (room.mood). jarvis:money { usd } sets it too
 *   his sounds   ../jarvis/voice-sounds.js, quiet, made in code. "Silent" turns them off, "sounds on" back. Never while the microphone is open
 * window.JSCENES = { hear(text) -> what he hears or null, suit(), war(on), calm(on), mood(), sound(name) }. Text goes in with textContent only. Test: tests/test_jarvis_look.cjs */
import { createSounds } from '../jarvis/voice-sounds.js';
import { settings, set } from '../jarvis/say.js';
const D = document, W = window, R = D.documentElement, $ = (id) => D.getElementById(id), el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const room = () => (W.JHOME ? W.JHOME.room : null), keep = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* this visit only */ } return null; };
const still = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || R.dataset.fx === 'off'; } catch (e) { return false; } }, home = () => (R.dataset.jm || 'home') === 'home';

/* ------------------------------------------------------------------ his sounds */
let phase = 'off', live = false; const S = createSounds(), open = () => (live && (!W.JLIVE_TALK || W.JLIVE_TALK.state !== 'opening')) || phase === 'listening' || phase === 'hearing' || (W.__jhud && W.__jhud.state === 'listening');
const sound = (n, pan) => !open() && S.play(n, false, pan); let lockAt = 0, upN = 0;
addEventListener('rx:pull', (e) => sound(e.detail === 'in' ? 'apart' : 'back')); addEventListener('jarvis:notice', () => { if (home() && !R.dataset.calm) sound('notice'); });
addEventListener('rx:holo', () => { const h = room() && room().holo, n = h ? h.cards.length : 0; if (n > upN) sound(upN ? 'show' : 'open3d'); else if (n < upN && h.shelf.length) sound('aside'); upN = n; });

/* ------------------------------------------------------------------ suit up */
let run = null, eat = 0, off = false; const skip = () => { const s = room() && room().suit; if (s) s.hurry(); else if (run) off = true; };
async function suit(asked, up) {                             // up = "wake up": a longer rise, and the panels come on one by one when his light is on
  const r = room(); if (!r || !r.suitUp || run || still() || D.hidden || R.classList.contains('kb')) return false; if (R.dataset.calm) calm(false); if (!asked && !home()) return false;
  if (asked && !home()) { if ($('ans').dataset.empty === '0') $('ansX').click(); else if (!$('mon').hidden) $('monX').click(); else if (r.dark) r.dark(); } scrollTo(0, 0); run = asked ? 'asked' : 'self'; off = false; let ok = false;
  try { const p = r.suitUp({ wait: asked ? 8000 : 2500, off: () => off, onStart() { R.dataset.suit = 'on'; sound(up ? 'wake' : 'suit'); }, onLock(i, n) { const t = performance.now(); if (t - lockAt > 70 && i < n) { lockAt = t; sound('lock'); } }, onLight() { if (!up) R.dataset.suit = 'out'; sound('light'); } }); ok = await p; } catch (e) { ok = false; }
  if (R.dataset.suit) { R.dataset.suit = 'out'; if (up && ok) { delete R.dataset.suit; online(); const j = $('jline'), was = j && j.textContent; if (j && typeof up === 'string') { j.textContent = up; setTimeout(() => { if (j.textContent === up) j.textContent = was; }, 5200); } } else setTimeout(() => { if (!run) delete R.dataset.suit; }, ok ? 450 : 0); } run = null; return ok;
}
/* ONLINE (after "wake up"): the head, the tabs, every panel and the bar come on one after the other, each with one small tone from its own side. Only opacity and place move, nothing stays behind;
   a tap, Escape or a question puts all of it there at once */
let onA = [], onT = [];
function online() {
  ready1(); const wd = innerWidth > innerHeight, seen = (e) => { const b = e.getBoundingClientRect(); return b.width > 20 && b.height > 8 && b.top < innerHeight && b.bottom > 0 ? b : null; }, S1 = ['#oct .hd', '#oct .md', '#oct .co.l > .pn', '#oct .co.l > .sky', '#oct .st', '#oct .sb', '#oct .co.r > .pn', '#oct > .pn', '#oct .cm', '.rm-dock'], seenE = new Set(), L = [];
  for (const q of S1) for (const e of D.querySelectorAll(q)) { const b = !seenE.has(e) && seen(e); if (b && e.animate) { seenE.add(e); L.push([e, b]); } }
  L.forEach(([e, b], i) => { const side = (b.left + b.width / 2) / innerWidth * 2 - 1, at = i * (L.length > 9 ? 80 : 105), dx = wd && Math.abs(side) > .3 ? Math.sign(side) * 46 : 0, dy = dx ? 0 : b.top < innerHeight * .4 ? -22 : 22, was = getComputedStyle(e).translate, rest = was && was !== 'none' ? was : '0px 0px', [x, y = '0px'] = rest.split(' ');
    onA.push(e.animate([{ opacity: 0, translate: `calc(${x} + ${dx}px) calc(${y} + ${dy}px)` }, { opacity: 1, offset: .55 }, { opacity: 1, translate: `${x} ${y}` }], { duration: 430, delay: at, easing: 'cubic-bezier(.16, .84, .3, 1)', fill: 'backwards' })); onT.push(setTimeout(() => sound('online', side * .8), at + 40)); });
  onT.push(setTimeout(() => { onA = []; onT = []; }, L.length * 105 + 600)); return L.length;
}
function ready1() { onT.forEach(clearTimeout); onA.forEach((a) => a.cancel()); onA = []; onT = []; }
for (const k of ['jarvis:ask', 'jarvis:show']) addEventListener(k, ready1); addEventListener('pointerdown', () => { if (onA.length) ready1(); }, true); addEventListener('keydown', () => { if (onA.length) ready1(); }, true);
/** his one line when he is woken: the hour, and only what is true */
export function wakeLine(h, net) { return `Good ${h >= 5 && h < 12 ? 'morning' : h >= 12 && h < 18 ? 'afternoon' : 'evening'}, sir. ${net ? 'Online and ready.' : 'I am up. No internet here, so only what is on this device.'}`; }
/* a tap anywhere but on the talk's own buttons only hurries it: nothing under his finger is pressed by it */
const mine = (e) => !!(e.target && e.target.closest && e.target.closest('.jlt, .jtalk'));
addEventListener('pointerdown', (e) => { if (!run || !room().suit || mine(e)) return; eat = performance.now(); e.stopPropagation(); skip(); }, true); addEventListener('click', (e) => { if (!eat || performance.now() - eat > 700 || mine(e)) { eat = 0; return; } eat = 0; e.preventDefault(); e.stopPropagation(); }, true);
addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (run) skip(); else if (R.dataset.calm) calm(false); else if (R.dataset.war && home()) war(false); } });
for (const k of ['jarvis:ask', 'jarvis:show']) addEventListener(k, () => { skip(); calm(false); }); addEventListener('jarvis:words', (e) => { const d = e.detail || {}; if (!d.text) return; const you = /^(you|user|me)$/i.test(d.who || ''); if (you || run === 'self') skip(); if (you && d.done && live) hear(d.text); });      // in a live talk the page itself does what he says about the screen
const auto = () => { if (keep('jarvis.suit') !== 'off') suit(false); };
addEventListener('jarvis:talk', (e) => {
  const d = e.detail || {}; if ('live' in d) { const was = live; live = !!d.live; if (live && !was) { calm(false); auto(); } return; }
  if (!d.phase) return; const was = phase; phase = d.phase; if (phase === 'hearing' || (phase === 'speaking' && run === 'self')) skip(); if (phase === 'starting' && was === 'off') { calm(false); let first = true; try { first = !sessionStorage.getItem('jarvis.suited'); sessionStorage.setItem('jarvis.suited', '1'); } catch (x) { /* private mode */ } if (first) auto(); }
});

/* ------------------------------------------------------------------ the war room */
const wide = () => innerWidth >= 1021 && innerWidth > innerHeight, ORDER = ['accounts', 'payout', 'trading', 'planner', 'agency', 'news', 'bots', 'data']; let wall = null, H1 = null, exit = null;
function hang() {
  const P = W.JPICTURE, L = P && P.have && P.have.screens ? P.have.screens : (room() && room().parts) || []; if (!wall || !P) return 0; const w = innerWidth, h = innerHeight, edge = (q, k) => { const e = R.dataset.oct === '1' && D.querySelector(q); return e ? e.getBoundingClientRect()[k] : 0; }, hd = edge('#oct .hd', 'bottom'), cm = edge('#oct .cm', 'top'), top = hd ? hd + 8 : 84, bot = cm ? cm - 6 : h - 40, cw = Math.min(420, (w - Math.min(w * .4, 600)) / 2 - 44), gap = 14, ch = (bot - top - gap * 2) / 3;
  const got = []; for (const id of ORDER) { if (got.length === 6) break; const s = L.find((x) => x && x.id === id), v = s && P.part(s); if (v && H1.build(v, cw, ch)) got.push(v); }
  const n = got.length, left = Math.ceil(n / 2), rows = Math.max(left, n - left), hh = Math.min(300, (bot - top - gap * (rows - 1)) / Math.max(1, rows)), y0 = top + (bot - top - rows * hh - (rows - 1) * gap) / 2;
  return wall.wall(got.map((v, i) => { const s = i < left ? -1 : 1, j = i < left ? i : i - left, out = rows === 3 && j !== 1 ? 18 : 0; return { v, box: { x: s < 0 ? 26 + (18 - out) : w - 26 - cw - (18 - out), y: y0 + j * (hh + gap), w: cw, h: hh }, turn: s < 0 ? .34 : -.34 }; }));
}
let warN = 0;
async function war(on) {
  let tries = 0; if (!on) warN += 1;
  if (!on) { if (!R.dataset.war) return false; delete R.dataset.war; if (wall) { wall.destroy(); wall = null; } return true; }
  if (!wide() || !room()) return false; if (!H1) H1 = await import('./jarvis-holo.js?v=5').catch(() => null); if (!H1) return false; if (R.dataset.calm) calm(false);
  if (!wall) { const view = $('jview'); wall = H1.mountHolo(view, { still: still(), onTap(c) { sound('show'); W.JHOME.onScreen(c.v); return true; } }); wall.el.classList.add('rx-war'); }
  if (!exit) { exit = el('button', '', 'Leave the war room'); exit.type = 'button'; exit.id = 'jwarX'; exit.addEventListener('click', () => war(false)); $('jhud').append(exit); }
  let n = 0; const my = ++warN; while (!(n = hang()) && my === warN && wall && !D.hidden && ++tries < 16) await new Promise((k) => setTimeout(k, 500)); if (my !== warN) return false; if (!n) { if (wall) wall.destroy(); wall = null; return false; } R.dataset.war = '1'; sound('show'); return true;
}
let warT = 0; const again = () => { if (!R.dataset.war) return; clearTimeout(warT); warT = setTimeout(() => { if (!wide() || !hang()) war(false); }, 120); }; for (const k of ['resize', 'jarvis:next', 'ren:data', 'jarvis:tasks']) addEventListener(k, again);

/* ------------------------------------------------------------------ the calm view */
let box = null, tick = 0, lock = null, warn = ''; const T = {}, f = (o) => new Intl.DateTimeFormat('en-US', o).format(new Date());
async function hold() { if (lock || !R.dataset.calm || D.hidden || !navigator.wakeLock) return; try { const k = await navigator.wakeLock.request('screen'); if (!R.dataset.calm) { k.release(); return; } lock = k; k.addEventListener('release', () => { if (lock === k) lock = null; }); } catch (e) { lock = null; } }
const free = () => { if (lock) { const k = lock; lock = null; k.release().catch(() => 0); } };
/** the next thing still ahead of him; only when nothing is, the one he is late with. L = JPICTURE.next, f1 = JPICTURE.first. Pure */
export function aheadOf(L, f1, now) { const p = (n) => String(n).padStart(2, '0'), d = `${now.getFullYear()}-${p(now.getMonth() + 1)}-${p(now.getDate())}`, t = `${p(now.getHours())}:${p(now.getMinutes())}`, x = (Array.isArray(L) ? L : []).find((q) => q && (q.d > d || (q.d === d && (!q.time || q.time >= t)))); return x ? `${x.t}, ${x.when.replace(/^Today/, 'today')}` : f1 && f1.late && f1.task ? `late: ${String(f1.task.title).replace(/[.\s]+$/, '')}` : ''; }
const night = (h) => h >= 23 || h < 6;
function minute() {
  clearTimeout(tick); if (!R.dataset.calm) return; const n = new Date(), dark = night(n.getHours()), was = R.dataset.calm; R.dataset.calm = dark ? 'night' : 'day'; T.t.textContent = f({ hour: 'numeric', minute: '2-digit' }).replace(/\s?[AP]M$/i, ''); T.d.textContent = f({ weekday: 'long', month: 'long', day: 'numeric' });
  const P = W.JPICTURE, T0 = P ? aheadOf(P.next(12), P.first(), n) : ''; T.l.textContent = warn || T0; T.l.dataset.warn = warn ? '1' : '0';
  const m = n.getMinutes() % 4; T.t.parentElement.style.translate = `${[0, 5, 0, -5][m]}px ${[-4, 0, 4, 0][m]}px`;      // one small step a minute, so a screen that is always on wears evenly
  if (dark !== (was === 'night') || dark) { const r = room(); if (r) { if (dark) r.stop(); else r.start(); } } hold(); tick = setTimeout(minute, 60050 - (n.getSeconds() * 1000 + n.getMilliseconds()));
}
function calm(on) {
  const r = room(); if (!on) { if (!R.dataset.calm) return false; delete R.dataset.calm; clearTimeout(tick); free(); box.hidden = true; if (r) { r.calm(false); r.start(); } dispatchEvent(new Event('resize')); return true; }
  if (!r || !r.calm) return false; if (!home()) { if ($('ans').dataset.empty === '0') $('ansX').click(); else if (!$('mon').hidden) $('monX').click(); else if (r.dark) r.dark(); }
  if (!box) { box = el('button', 'jcalm'); box.type = 'button'; box.setAttribute('aria-label', 'Calm view. Tap to leave it'); T.t = el('span', 'jc-t'); T.d = el('span', 'jc-d'); T.l = el('span', 'jc-l'); box.append(T.t, T.d, T.l); box.addEventListener('click', () => calm(false)); D.body.append(box); }
  scrollTo(0, 0); box.hidden = false; R.dataset.calm = 'day'; r.calm(true); r.start(); sound('calm'); minute(); return true;
}
D.addEventListener('visibilitychange', () => { if (!D.hidden && R.dataset.calm) { if (lock) free(); minute(); } }); for (const k of ['jarvis:next', 'jarvis:tasks']) addEventListener(k, () => { if (R.dataset.calm) minute(); });

/* ------------------------------------------------------------------ the core's mood */
let usd = null; const W1 = new Map(), day = (d) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(d);
/** money of today, the hour, a warning -> what the light does. Pure */
export function moodOf(money, hour, warned) { const m = Math.max(-1, Math.min(1, (money || 0) / 500)), late = hour >= 22 || hour < 6, dusk = hour >= 19 || hour < 8; return { depth: Math.max(-1, Math.min(1, m * .9 + (late ? -.35 : dusk ? -.15 : 0))), speed: Math.max(.4, Math.min(1.6, (late ? .6 : dusk ? .85 : 1) + .45 * Math.max(0, m) - .25 * Math.max(0, -m) + (warned ? .15 : 0))), warn: warned ? 1 : 0 }; }
function mood() { const r = room(); if (!r || !r.mood) return null; const t = day(new Date()), have = W.JPICTURE && W.JPICTURE.have, L = have && Array.isArray(have.trades) ? have.trades.filter((x) => x && x.day === t && Number.isFinite(x.usd)) : []; return r.mood(moodOf(usd !== null ? usd : L.reduce((a, x) => a + x.usd, 0), new Date().getHours(), W1.size > 0)); }
addEventListener('jarvis:money', (e) => { const v = e.detail && e.detail.usd; usd = Number.isFinite(v) ? v : null; mood(); });
addEventListener('jarvis:notice', (e) => { const d = e.detail || {}, id = String(d.key || d.id || d.text || ''); if (!/^(bad|alert|high|urgent|must)$/i.test(d.level) || !d.text) return; W1.set(id, String(d.text).slice(0, 160)); warn = W1.get(id); mood(); if (R.dataset.calm) minute(); });
for (const k of ['jarvis:notice:gone', 'jarvis:notice:heard']) addEventListener(k, (e) => { W1.delete(String((e.detail || {}).id)); warn = [...W1.values()].pop() || ''; mood(); if (R.dataset.calm) minute(); }); setInterval(mood, 6e5); { let n = 0; const w = setInterval(() => { n += 1; if (room()) mood(); if (n > 5) clearInterval(w); }, 2500); }

/* ------------------------------------------------------------------ something is being built: the takeover (jarvis-build.js + .css, loaded the first time) */
/* window.JBUILD = { start({ title, kind, parts, page }), part(id, { label, box }), step(text), done(rect | el, { on }) -> Promise, stop() -> Promise, hide(), on, state }. Called only with real progress; before the file is in, the calls wait in their order.
 * The panels slide out, the core stands aside, the model grows in the free place; the bar stays his. Hide, Escape or a new question brings the room back and the work goes on by itself; a tap on the model hurries it */
const jbw = { B: null, load: null, box: null, x: null, up: false, mine: 0 };
const jbTop = () => { const e = D.querySelector('#jh, .rm-top'); return e ? Math.max(8, Math.min(70, e.getBoundingClientRect().top)) : 16; };
/** where the model stands: on a computer right of the core, on a phone between the core and the bar */
function jbStage() {
  const w = innerWidth, h = innerHeight, wd = w > h, bar = (D.querySelector('#oct .cm') || $('dock')), b = bar && bar.getBoundingClientRect(), low = b && b.height && b.top > h * .5 && b.top < h ? b.top : h - 70, low2 = W.visualViewport ? Math.min(low, W.visualViewport.height - 8) : low;
  if (wd) { const top = Math.max(28, h * .09), H = Math.max(160, low2 - top - 176), W1 = Math.min(w * .40, 560); return { x: w * .505 + (w * .47 - W1) / 2, y: top, w: W1, h: H }; }
  const cd = Math.max(104, Math.min(210, h * .205)), top = jbTop() + cd * 1.12 + 34, W1 = Math.min(w * .78, 420); return { x: (w - W1) / 2, y: top, w: W1, h: Math.max(150, low2 - top - 142) };
}
function jbOpen(on) {
  if (on && R.dataset.jb === 'land') { R.dataset.jb = '1'; jbw.x.hidden = false; } if (jbw.up === on) return; jbw.up = on; const r = room(); if (on) { if (R.dataset.calm) calm(false); if (R.dataset.war) war(false); if (r && r.dark) r.dark(); R.dataset.jb = '1'; } else delete R.dataset.jb; if (r && r.build) r.build(on ? { top: jbTop() } : null); if (jbw.x) jbw.x.hidden = !on; dispatchEvent(new CustomEvent('jarvis:build', { detail: { on } })); clearInterval(jbw.hum); if (on) { const hum = () => S.hum(!open() && !D.hidden); hum(); jbw.hum = setInterval(hum, 400); } else S.hum(false);
}
function jbMount() {
  return jbw.load || (jbw.load = Promise.all([import('./jarvis-build.js?v=1'), new Promise((ok) => { const l = el('link'); l.rel = 'stylesheet'; l.href = new URL('./jarvis-build.css?v=1', import.meta.url).href; l.onload = l.onerror = ok; D.head.append(l); setTimeout(ok, 1500); })]).then(([m]) => {
    jbw.box = el('div'); jbw.box.id = 'jbuild'; D.body.append(jbw.box); jbw.x = el('button', 'jb-x', 'Hide'); jbw.x.type = 'button'; jbw.x.hidden = true; jbw.x.setAttribute('aria-label', 'Hide the building scene. The work goes on'); jbw.x.addEventListener('click', jbHide); D.body.append(jbw.x);
    jbw.B = m.mountBuild(jbw.box, { still: still(), gl: R.hasAttribute('data-ol') ? false : undefined, sound: (n, p) => sound(n, p), stage: jbStage, from: () => { const r = room(); return r && r.at ? r.at() : null; }, onLand: () => { if (jbw.up) { R.dataset.jb = 'land'; jbw.x.hidden = true; } }, onEnd: () => { if (!jbw.next) jbOpen(false); } }); return jbw.B;
  }).catch(() => { jbw.load = null; return null; }));
}
function jbHide() { jbw.mine = -1; if (jbw.B && jbw.B.on) jbw.B.stop(); jbOpen(false); return true; }
const jbDo = (k) => (...a) => { const n = jbw.mine; if (jbw.B) return jbw.B[k](...a); return jbMount().then((b) => (b && n === jbw.mine ? b[k](...a) : false)); };
W.JBUILD = {
  start(d) { const n = ++jbw.mine <= 0 ? (jbw.mine = 1) : jbw.mine, go = (b) => { if (!b || n !== jbw.mine || D.hidden) return false; jbOpen(true); jbw.next = true; let ok = false; try { ok = b.start(d); } finally { jbw.next = false; } if (!ok) jbOpen(false); return ok; }; return jbw.B ? go(jbw.B) : jbMount().then(go); },
  part: jbDo('part'), step: jbDo('step'), done: jbDo('done'), stop: jbDo('stop'), hide: jbHide, get on() { return !!(jbw.B && jbw.B.on); }, get state() { return jbw.B ? jbw.B.state : null; }, get stats() { return jbw.B ? jbw.B.stats : null; },
};
addEventListener('jarvis:step', (e) => { const t = (e.detail || {}).text; if (t && jbw.B && jbw.B.on) jbw.B.step(t); });
/* THE STEPS UNDER THE RING (a computer; a phone has its own list, jarvis-edge.js): only what was really said with jarvis:step, the newest three */
const joL = D.createElement('ol'); joL.className = 'jo-steps'; joL.setAttribute('aria-hidden', 'true'); (D.body || R).append(joL); let joT = ''; const joClear = () => { joT = ''; joL.textContent = ''; };
addEventListener('jarvis:step', (e) => { const t = String((e.detail || {}).text || '').replace(/\s+/g, ' ').trim().slice(0, 90), a = $('ans'); if (!t || t === joT || !a || a.dataset.busy !== '1') return; joT = t; const li = D.createElement('li'); li.textContent = t; joL.prepend(li); while (joL.children.length > 3) joL.lastChild.remove(); });
for (const k of ['jarvis:ask', 'jarvis:reply']) addEventListener(k, joClear);
addEventListener('pointerdown', (e) => { if (!jbw.up || !jbw.B || !jbw.B.on || (e.target.closest && e.target.closest('button, a, input, textarea, form, [role="dialog"]'))) return; const s = jbw.B.rect(); if (e.clientX > s.x && e.clientX < s.x + s.w && e.clientY > s.y && e.clientY < s.y + s.h) jbw.B.hurry(); }, { passive: true });
addEventListener('keydown', (e) => { if (e.key === 'Escape' && jbw.up && !e.defaultPrevented) jbHide(); }); addEventListener('jarvis:ask', () => { if (jbw.up) jbHide(); });

/* ------------------------------------------------------------------ his words */
const HE = String.raw`^(?:hey |ok |okay )?(?:jarvis[, ]+)?(?:please |can you |could you |now )?`, END = String.raw`(?:[, ]+(?:please|jarvis|sir|now))?[.!?]?$`, rx = (s) => new RegExp(HE + '(?:' + s + ')' + END, 'i');
/* A JOB THAT RUNS ON ITS OWN (jarvis-live.js): every step it has truly finished lights a part of the ring. "Take over the screen" shows the whole plan as a tower of glass floors, each one lit when
   that step is done. It never comes by itself (his Stop and his Yes live on that screen) and goes at once when the job waits for him, stops, breaks or is done */
const mz = { t: 0, film: '', was: false }, mzJob = () => { const L = W.JLIVE, d = L && L.on && !L.at && L.data; return d && Array.isArray(d.steps) ? d : null; };
function mzTick() {
  const d = mzJob(), r = room(), runs = d && d.status === 'running'; if (r && r.mission) r.mission(runs ? d.steps.filter((s) => s.status === 'done').length : 0);
  if (mz.film) { const J = W.JBUILD; if (!J.on) { if (mz.was) mz.film = ''; } else { mz.was = true; if (!d || d.id !== mz.film || !/^(running|queued|done)$/.test(d.status)) { mz.film = ''; J.stop(); } else { for (const s of d.steps) if (s.status === 'done') J.part(s.id); const now = d.steps.find((s) => s.status === 'running'); if (now) J.step(now.words); if (d.status === 'done') { mz.film = ''; J.done(); } } } }
  if (!mz.film && R.dataset.jm !== 'mission') { clearInterval(mz.t); mz.t = 0; }
}
function mzOn() { if (!mz.t) { mz.t = setInterval(mzTick, 300); mzTick(); } }
new MutationObserver(() => { if (R.dataset.jm === 'mission') mzOn(); }).observe(R, { attributes: true, attributeFilter: ['data-jm'] });
function mzTake() {
  const d = mzJob(); if (!d || !/^(running|queued)$/.test(d.status)) return 'Nothing is running right now.'; if (d.steps.length < 2) return 'It is a single step. You see it right here.';
  mz.film = d.id; mz.was = false; W.JBUILD.start({ title: d.title, kind: 'mission', parts: d.steps.map((s) => ({ id: s.id, label: s.words })) }); mzOn(); return 'On screen.';
}
const SAY = [
  [rx("take over(?: the| my)?(?: whole)?(?: screen)?|(?:show me |put )the (?:whole )?(?:job|plan|mission) (?:on the (?:big|whole|full) screen|in glass|as a tower)|(?:let me )?watch (?:it|the job|the mission) work"), mzTake],
  [rx("(?:(?:it'?s )?time to )?wake up(?: now)?|(?:rise and shine|wakey wakey)|(?:boot|start) (?:yourself |everything |all systems )?(?:back )?up|come (?:back )?online|(?:bring )?(?:all )?systems online"), () => { const line = wakeLine(new Date().getHours(), navigator.onLine !== false); if (!still()) suit(true, line); return line; }],
  [rx("suit (?:me )?up|put (?:the|my|your) suit on|suit on|power (?:me |yourself |the reactor )?up|(?:wake up,? )?(?:daddy'?s|i'?m) home"), () => { if (still()) return 'Reduce Motion is on, so I stay as I am.'; suit(true); return 'Suiting up.'; }],
  [rx("(?:no more|stop|don'?t|do not|never)(?: do(?:ing)?)?(?: the)? suit(?:ing)?(?: |-)?up(?: anymore| any more| again)?"), () => { keep('jarvis.suit', 'off'); skip(); return 'No suit up when we talk. Say suit up when you want it.'; }],
  [rx('(?:always )?suit up (?:when we talk|every (?:time|call)|again when we talk)|start with the suit up'), () => { keep('jarvis.suit', null); return 'I suit up when a call begins.'; }],
  [rx('(?:open |show (?:me )?|go to |start )?(?:the |my )?war room(?: mode| view)?'), () => { if (!wide()) return 'The war room needs a wide screen: your computer, or the iPad on its side.'; war(true); return 'War room.'; }],
  [rx('(?:leave|close|exit|end|stop|out of)(?: the)? war room'), () => (R.dataset.war ? (war(false), 'Closed.') : null)],
  [rx('(?:open |show (?:me )?|go to |start )?(?:the )?(?:calm|stand|clock|always[- ]on)(?: view| mode| screen)|stand by|go calm'), () => (calm(true) ? 'Standing by.' : null)],
  [rx('(?:leave|close|exit|end|stop)(?: the)? (?:calm|stand|clock)(?: view| mode| screen)'), () => (calm(false) ? 'Here.' : null)],
  [rx('silent|(?:turn |switch )?(?:the |your |all )?(?:small )?sounds? (?:effects )?off|(?:turn|switch) off (?:the |your )?(?:small )?sounds?(?: effects)?|no (?:more )?sounds?(?: effects)?'), () => { set({ sounds: false }); return 'Sounds off. My voice stays.'; }],
  [rx('sounds|(?:turn |switch )?(?:the |your )?(?:small )?sounds? (?:effects )?(?:back )?on|(?:turn|switch) on (?:the |your )?(?:small )?sounds?(?: effects)?'), () => { set({ sounds: true }); sound('show'); return 'Sounds on.'; }],
];
const hear = (t) => { const q = String(t || '').replace(/\u2019/g, "'").replace(/\s+/g, ' ').trim(), m = q.length < 90 && SAY.find((x) => x[0].test(q)); const a = (m && m[1]()) || null; if (a) setTimeout(() => { if (W.JLINE) W.JLINE.look(); }, 60); return a; };      /* the preview of his words goes with them */
W.JSCENES = { hear, suit: () => suit(true), war, calm, mood, sound, get on() { return { suit: !!run, war: !!R.dataset.war, calm: R.dataset.calm || '', sounds: settings().sounds }; } };
