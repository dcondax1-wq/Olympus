/* JARVIS Deep, the page (rebuilt 2027-01-01: "the exact October 7 look with all its moving effects, voice and hands-free talk, on phone and computer").
 * This file only joins the parts (tools/jarvis_deep/SEAM.md is the agreement between them):
 *   face/room.js     the reactor behind everything, where the words stand          face/answer.js   the answer: words as they come, sources, pictures
 *   face/voice.js    talking and listening in every place he opens it              face/sheet.js    talks, apps, memory, settings, the question before anything leaves
 *   face/workshop.js what he asked for, growing in a closed frame (make/view.js), and everything he made; making.js (made by face/build.py) = make/index.js and the build scene
 *   face/panels.js   what the October panels ask for                               renaissance/jarvis-october.js = the panels and the command bar, the site's own
 *   parts.js (made by face/build.py)  createMind = mind/index.js or face/mind-now.js, createHands = hands/index.js when it is there
 * The page has no network but its own files and claude.use(...). Never trades, arms, sizes, spends, sends or deletes. Words of others are set as text, never as markup. */
import { feedPanels } from './face/panels.js';
import { createRoom } from './face/room.js';
import { createAnswer } from './face/answer.js';
import { createVoice } from './face/voice.js';
import { createSheets } from './face/sheet.js';
import { door, siteIndex } from './face/site.js';
import { createMind, createHands } from './parts.js';
import { createMaker, mountBuild } from './making.js';
import { measure } from './make/view.js';
import { createWorkshop } from './face/workshop.js';
import { createChimes } from './face/chimes.js';
import { shrinkPhoto } from './extras.js';
import { urgent, dark, going } from '../jarvis/plain.js';

const CFG = window.JARVIS_DEEP_CFG || {}, W = window, D = document, R = D.documentElement, $ = (id) => D.getElementById(id), PC = R.dataset.oct === '1', field = $('q'), form = $('ask');
const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* this visit only */ } } };
const use = async (name) => { const c = W.claude; if (!c || typeof c.use !== 'function') return null; try { return await c.use(name); } catch (e) { return null; } };
const getJSON = (p) => fetch(p, { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
let mind = null, hands = null, panels = null, ctl = null, run = 0, photos = [], noteT = 0, homeLine = $('jline').textContent, made = 0, maker = null, work = null;      // made = the question that became a making; work = the workshop

/* ------------------------------------------------------------------ what he says at home, and the one quiet line above the field */
const say = (t) => { homeLine = t; $('jline').textContent = t; };
function note(t, ms) { clearTimeout(noteT); const n = $('note'); n.textContent = t || ''; n.hidden = !t; room.put(); if (t) noteT = setTimeout(() => note(''), ms || 7000); }
const fire = (n, d) => dispatchEvent(d ? new CustomEvent(n, { detail: d }) : new Event(n));

/** the frame of the Claude app may close the clipboard to a page: then the old way, from the same tap. false = it did not copy */
async function copy(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* the old way */ }
  const a = D.createElement('textarea'); a.value = text; a.readOnly = true; a.style.cssText = 'position:fixed;left:0;top:0;opacity:0;font-size:17px'; D.body.append(a); a.select(); a.setSelectionRange(0, text.length); let ok = false; try { ok = D.execCommand('copy'); } catch (e) { /* no */ } a.remove(); if (!ok) note('I could not copy it here. Hold the words and choose Copy.'); return ok;
}
const room = createRoom({ field, onTap: () => voice.tap() });
const answer = createAnswer($('ans'), { onAsk: (q) => ask(q, { chip: true }), onCopy: copy, onOpen: () => {}, calm: R.dataset.motion === 'still' });

/* ------------------------------------------------------------------ his ears and his voice */
const BUSY = () => !!ctl; let vstate = 'idle';
const voice = createVoice({
  use, field, store, now: () => Date.now(), win: W,
  onState(s) { vstate = s; $('mic').setAttribute('aria-pressed', s === 'listening' ? 'true' : 'false'); if (s !== 'listening') heard(''); mood(); },
  onHeard(t, last) { if (room.place !== 'home' && t && !BUSY()) closeAnswer(true); heard(t); if (last) heard(t); },
  onAsk(t) { heard(''); field.value = ''; typed(); ask(W.JOCT ? W.JOCT.read(t) : t, { voice: true }); },
  onLevel: (v) => room.level(v), onNote: (t) => note(t), onCaps: () => caps(), onSending(v) { let b = D.querySelector('.f-send'); if (!v) { if (b) b.remove(); return; } if (!b) { b = D.createElement('div'); b.className = 'f-send'; b.append(D.createElement('i')); D.body.append(b); } b.firstChild.style.setProperty('--v', v); },
  onSaid: (i, t) => answer.spoken(i, t),
});
function mood() { room.state1(vstate === 'listening' ? 'listening' : vstate === 'speaking' ? 'speaking' : (BUSY() && !streaming) || (work && work.busy) ? 'thinking' : 'idle'); }
function heard(t) { R.toggleAttribute('data-heard', !!t); $('jline').textContent = t || homeLine; }
function caps() {
  const c = voice.caps || {}; R.dataset.talk1 = c.talk || 'none'; const b = (id) => D.querySelector(`[data-do="${id}"]`);
  for (const [id, on] of [['wake', !!c.handsFree], ['voice', !!c.say], ['hold', c.talk === 'speech' || c.talk === 'dictation']]) { const x = b(id); if (x) x.style.display = on ? '' : 'none'; }
  const s = $('sound'); if (c.soundButton && !s.dataset.on && voice.attach) { s.dataset.on = '1'; s.hidden = false; voice.attach(s); } else if (!c.soundButton) s.hidden = true; labels();
}

/* ------------------------------------------------------------------ one question */
let streaming = false, chip = false;
/** an emergency, or words while one is going on: it waits for nothing, not for a photo either (GUARD) */
const alarm = (t) => { try { const q = String(t || ''); return !!(going() || dark(q) || urgent(q)); } catch (e) { return true; } };
const HALT = /^(?:jarvis,? )?(?:please )?(?:stop|cancel|quit|enough|never ?mind|forget it)(?: (?:it|that|now|please|talking))*[.!]*$/i;
async function ask(text, o = {}) {
  if (adding && !o.images && !alarm(text) && !HALT.test(String(text || '').trim())) { stopAsk(); const mine = run; note('One moment, your photo.'); await Promise.race([adding, new Promise((k) => setTimeout(k, 8000))]); if (run !== mine) return; }      // he stopped, asked anew or needs help now: the one that waited never comes back over it
  const q = String(text || '').trim(); if (!q && !photos.length) return; if (sheets.on) sheets.close(); if (screen(q, o)) return; stopAsk(); const me = ++run, c = (ctl = new AbortController()), pics = o.images || photos; streaming = false; setPhotos([]); note('');
  if (!o.voice) voice.hush(); const asked = q || 'What is in this picture?'; bare(); made = 0; const told = work && !pics.length ? work.wrap(asked) : asked; answer.start(asked, { photos: pics.map((p) => p.src) }); room.go('think'); voice.begin({ q: asked, voice: !!o.voice }); mood(); fire('jarvis:ask', { q: asked });
  const on = () => me === run && !c.signal.aborted, words = (w) => { if (!on() || !w || made === me) return; if (!streaming) { streaming = true; room.go('answer'); } answer.words(w); voice.words(w); room.fit(big(w)); mood(); };
  let r; try {
    const st = (s) => { if (!on()) return; answer.step(s); room.step(s.text || s.word, s.page); }; await Promise.race([handsIn, wait(2500)]); if (!on()) return;
    const m = await ready; if (!on()) return; chip = !!o.chip;                       // the mind gives his exact words to his own computer first (env.hands). A next question Claude wrote is not his own sentence: it never goes there
    const j = !m.maker && maker && !pics.length ? await maker.hear(told, { open: work.current }) : null; if (!on()) return; r = j ? { text: j.said || j.text, from: 'Workshop', job: j } : await m.ask(told, { voice: !!o.voice, images: pics.map((p) => p.blob), hard: !!o.hard, signal: c.signal, onWords: words, onStep: st });
  } catch (e) { r = { error: { code: e && e.name === 'AbortError' ? 'stopped' : 'failed', text: 'That did not work. Ask me again.' } }; }
  if (me !== run) return; ctl = null; streaming = false; if (c.signal.aborted) return; if ((made === me && !(r && r.many)) || (r && r.job)) { inWork(asked, r || {}); return; } room.go('answer'); r = r || { error: { code: 'empty', text: 'I got no answer. Ask me again.' } };
  if (r.error && r.error.code === 'cancelled') { closeAnswer(true); return; }
  if (r.error) { answer.error(r.error.text || r.text, { retry: () => ask(asked, { ...o, images: pics }) }); voice.end({ say: r.error.text }); room.state1('alert'); setTimeout(mood, 2400); }
  else { answer.done(r); voice.end(r); mood(); room.fit(!!(r.visual || (r.pictures && r.pictures.length))); last = { q: asked, a: r.text, r }; if (!o.chip && hands && hands.button && hands.missing && hands.missing(asked)) putHands(hands.button); else if (r.text) { if (!o.hard && /^(?:Claude|Web|Your data)$/.test(r.from || '') && !pics.length) harder(asked, o); if (!m0()) talks.add({ q: asked, a: r.private ? '' : r.text, from: r.from, private: !!r.private }); } }
  setTimeout(() => room.fit(), 60); fire('jarvis:reply', { q: asked, a: r.text || '' }); if (panels) panels.refresh();
}
/** a long one is seen early, so it takes its wide place while it is still short: a table, code, a list with more than two points, or many words */
const big = (w) => w.length > (PC ? 420 : 260) || /^\s*\|.+\|/m.test(w) || /```/.test(w) || (w.match(/^\s*(?:[-*]|\d+[.)])\s+\S/gm) || []).length > 2 || (/^#{1,3}\s/m.test(w) && w.length > 160);
let last = null;
const m0 = () => !!(mind && mind.history);      // a mind that keeps the talks itself
const bare = () => { for (const b of answer.tools.querySelectorAll('[data-extra]')) b.remove(); };
/** the install button under "that one needs me on your computer": straight from his click */
function putHands(words) { const b = D.createElement('button'); b.type = 'button'; b.className = 'fb on'; b.dataset.extra = '1'; b.textContent = words; b.addEventListener('click', () => hands.install().then(() => note(hands.note || 'Done.')).catch(() => {})); answer.tools.append(b); }
/** the same question once more, with more thought */
function harder(q, o) { const b = D.createElement('button'); b.type = 'button'; b.className = 'fa-tool'; b.dataset.extra = '1'; b.textContent = 'Think harder'; b.addEventListener('click', () => ask(q, { ...o, voice: false, hard: true })); answer.tools.append(b); }
/* his talks on this device (the mind may keep its own). What came out of his mail, notes or calendar is never written down: only his question is */
const talks = { list() { try { return JSON.parse(store.get('jdeep.talks') || '[]'); } catch (e) { return []; } }, add(x) { const L = talks.list().filter((y) => y.q !== x.q).slice(0, 39); L.unshift({ ...x, a: String(x.a || '').slice(0, 6000), t: Date.now() }); store.set('jdeep.talks', JSON.stringify(L)); }, forget() { store.set('jdeep.talks', null); } };
/* a making was heard: its line stands in the workshop (or, for a word about the shelf, above the field), never as an answer over the thing */
function toWork(j, text) { if (ctl) { made = run; answer.clear(); room.go('home'); mood(); } work.job(j, text); }
function inWork(q, r) { const t = r.text || (r.error && r.error.text) || ''; answer.clear(); room.go('home'); if (t) { if (work && work.isOpen && !work.busy) work.note(t); else if (!work || !work.isOpen) note(t, 9000); voice.end({ say: r.say || t }); } else voice.end({ say: '' }); mood(); if (!m0()) talks.add({ q, a: t, from: 'Workshop' }); fire('jarvis:reply', { q, a: t }); }
/** the screen's own words: full screen, phone view, close it, everything I made */
function screen(q, o) { const w = work && !photos.length && !(o.images && o.images.length) ? work.own(q) : ''; if (!w) return false; stopAsk(); if (room.place !== 'home') closeAnswer(true); voice.begin({ q, voice: !!o.voice }); voice.end({ say: w.trim() }); mood(); fire('jarvis:reply', { q, a: w.trim() }); return true; }
/** the maker is the mind's own (mind.maker); a mind without one gets it from here. Every job passes by, so the screen follows whoever started it */
async function joinMaker(m) {
  maker = m.maker || (createMaker ? createMaker(Object.defineProperties({ order: m.orders || null, now: () => Date.now(), web: !CFG.computer, measure }, Object.fromEntries([['sample', 'sample'], ['db', 'db'], ['uid', 'user'], ['downloads', 'downloads']].map(([k, n]) => { let v = null; use(n).then(async (x) => { v = n === 'user' && x ? await Promise.resolve(x.id()).catch(() => null) : x; }); return [k, { enumerable: true, get: () => v }]; })))) : null);
  if (!maker || !maker.on) { maker = null; return; }
  /* which thing stands open, in his own corner: one small document beside the shelf */
  const spot = async () => { const d = await use('db'), u = await use('user'), id = u && await Promise.resolve(u.id()).catch(() => null); return d && id ? d.doc(`data/users/${id}/_made`) : null; }; let open1 = null; const recall = { async get() { const d = await spot(); if (!d) return null; const s = await d.get(); open1 = (s && s.exists && s.data() && s.data().open) || {}; return open1; }, async set(x) { const d = await spot(); if (!d) return; if (!open1) await recall.get(); open1 = { ...open1, ...x }; await d.set({ open: open1 }); } };
  work = createWorkshop({ recall, maker, room, voice, ask, note, copy, store, busy: BUSY, mount: mountBuild, confirm: (x) => sheets.confirm(x), chime: (n, p) => chimes.play(n, p) }); W.JWORK = work; work.shelf = () => sheets.open('made'); maker.on((e) => { try { work.on(e); } catch (x) { console.error(x); } mood(); });
  for (const k of ['hear', 'change', 'resume', 'online']) { const f = maker[k]; if (typeof f !== 'function') continue; maker[k] = (...a) => { const j = f.apply(maker, a), see = (x) => { if (x && x.do) toWork(x, a[0]); return x; }; return j && typeof j.then === 'function' ? j.then(see) : see(j); }; }
  labels(); work.back().catch(() => {});
}
const chimes = createChimes(() => (store.get('jarvis.speak') === 'off' || voice.state === 'listening' ? 0 : voice.state === 'speaking' ? .33 : 1));
function stopAsk() { if (ctl) { try { ctl.abort(); } catch (e) { /* done */ } ctl = null; } run++; streaming = false; }
function closeAnswer(quiet) { stopAsk(); if (!quiet) voice.hush(); answer.clear(); room.go('home'); mood(); }
function show(t) { stopAsk(); voice.hush(); bare(); answer.start(t.q, {}); room.go('answer'); answer.done({ text: t.a || '', say: '', sources: t.sources || [], links: t.links || [], follow: [], from: t.from || '', ...t.r }); last = { q: t.q, a: t.a, r: t.r }; room.fit(); setTimeout(() => room.fit(), 60); mood(); }

/* ------------------------------------------------------------------ the sheets, and what the October buttons mean here */
const sheets = createSheets({ mind: () => mind, voice, hands: () => hands, talks, work: () => work, onAsk: (x) => (x.fresh ? (closeAnswer(), last = null) : x.show ? (x.show.private && !x.show.a ? ask(x.show.q) : show(x.show)) : ask(x.q)), onOpen: (on) => { if (on) voice.hush(); room.run(); labels(); }, onChange: () => labels() });
W.JPAGE = { prime: () => voice.prime(), hush: () => voice.hush(), ask }; W.JARVIS_SMART = { stop: stopAsk };
let holdOn = false; W.JVOICE = { command() {}, deaf: () => voice.stop(), listen: () => null }; W.JHOME = { refresh: () => panels && panels.push(), stop: () => closeAnswer(), get room() { return room.room; } };
W.JREFLOW = () => { if (W.JREFLOW.t) return; W.JREFLOW.t = setTimeout(() => { W.JREFLOW.t = 0; const wide = innerWidth >= 1021 && innerWidth > innerHeight; if (wide === PC) return; if (BUSY() || (work && work.busy) || voice.state !== 'idle' || sheets.on) { W.JREFLOW(); return; } try { sessionStorage.setItem('jdeep.back', JSON.stringify({ q: field.value, last: room.place === 'answer' ? last : null, t: Date.now() })); } catch (e) { /* plain */ } location.reload(); }, 900); };
const DO = { look: () => sheets.open('made'), key: () => sheets.open('settings'), set: () => sheets.open('settings'), ai: () => sheets.open('apps'), theme: () => sheets.open(PC ? 'talks' : 'memory'), alerts: () => sheets.open(PC ? 'memory' : 'settings'), talks: () => sheets.open('talks'), see: () => $('file').click(), cam: () => $('file').click(), brief: () => ask('Brief me'), nums: () => ask('How are my accounts?'),
  wake: () => { voice.handsFree(!voice.handsFree()); labels(); say(voice.handsFree() ? 'Hands-free is on. Tap the core once, then just talk.' : 'Hands-free is off. Tap the core each time.'); } };
/** the words on the buttons say what they do in this place; the places, the sizes and the light are October's */
function labels() {
  const t = (id, x, c) => { const b = D.querySelector(`[data-do="${id}"]`); if (b) { if (b.textContent !== x) b.textContent = x; if (c != null) b.classList.toggle('g', c); } };
  t('key', 'Settings'); t('look', 'Things I made'); t('ai', 'My apps'); t('theme', PC ? 'My talks' : 'Memory'); t('alerts', 'Memory'); t('see', 'Add a photo'); t('cam', 'Add a photo'); const h = !!(voice.handsFree && voice.handsFree()); t('wake', `Hands-free: ${h ? 'on' : 'off'}`, h);
  for (const [id, on] of [['look', !!work], ['alerts', PC]]) { const b = D.querySelector(`[data-do="${id}"]`); if (b) b.style.display = on ? '' : 'none'; } if (voice.on) { const v = !!voice.on(), b = D.querySelector('[data-do="voice"]'); if (b) { b.textContent = `Voice: ${v ? 'on' : 'off'}`; b.classList.toggle('g', v); b.classList.toggle('r', !v); } }
}
D.addEventListener('click', (e) => {
  const b = e.target.closest && e.target.closest('[data-do]'); if (b && b.dataset.do in DO) { e.stopPropagation(); e.preventDefault(); const f = DO[b.dataset.do]; const mo = D.querySelector('.mo'); if (mo && !mo.hidden && mo.contains(b)) { const m = D.querySelector('[data-do="more"]'); if (m) m.click(); } if (f) f(); return; }
  if (b && b.dataset.do === 'voice') setTimeout(() => { voice.on(store.get('jarvis.speak') !== 'off'); labels(); }, 0);
}, true);

/* ------------------------------------------------------------------ typing, tapping, holding */
form.addEventListener('submit', (e) => { e.preventDefault(); const t = field.value.trim(); if (!t && !photos.length) { field.focus(); return; } field.value = ''; typed(); voice.prime(); ask(t); if (!PC) field.blur(); });
const typed = () => field.dispatchEvent(new Event('input', { bubbles: true }));
$('mic').addEventListener('click', () => voice.tap()); $('ansX').addEventListener('click', () => closeAnswer()); $('toBack').addEventListener('click', () => closeAnswer()); $('toLog').addEventListener('click', () => sheets.open('talks')); $('toDesk').addEventListener('click', () => sheets.open('settings')); $('cam').addEventListener('click', () => $('file').click());
/* the space bar: the microphone of the Claude app opens only in the very moment of the key, so nothing waits here. Held = let go and it is asked; a short press = it stays open until he stops */
let spaceAt = 0; const free = () => { const a = D.activeElement; return !sheets.on && store.get('jarvis.hold') !== 'off' && !(a && /^(INPUT|TEXTAREA|SELECT|BUTTON|A|SUMMARY)$/.test(a.tagName)); };
addEventListener('keydown', (e) => { if (e.code === 'Escape' && !sheets.on) { if (voice.state !== 'idle') { voice.stop(); mood(); } else if (room.place !== 'home') closeAnswer(); else if (work && work.isOpen) work.close(); return; } if (e.code !== 'Space' || e.ctrlKey || e.metaKey || e.altKey || !free()) return; e.preventDefault(); e.stopImmediatePropagation(); if (e.repeat || spaceAt) return; spaceAt = Date.now(); voice.tap(); }, true);
addEventListener('keyup', (e) => { if (e.code !== 'Space' || !spaceAt) return; e.stopImmediatePropagation(); const held = Date.now() - spaceAt; spaceAt = 0; if (held > 420 && voice.state === 'listening') voice.tap(); }, true);

/* photos: chosen, pasted or dropped; small copies go to Claude with the question and are not kept */
/** one after the other, and a question sent meanwhile waits for them: a photo is never left behind without a word */
let adding = null; function addPhotos(files) { const j = (adding || Promise.resolve()).then(() => takePhotos(files)).catch(() => {}).then(() => { if (adding === j) adding = null; }); adding = j; return j; }
async function takePhotos(files) { let bad = 0; const L = [...photos]; for (const f of files) { if (L.length >= 3) break; try { const blob = await shrinkPhoto(f), src = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(blob); }); L.push({ blob, src }); } catch (e) { bad++; } } setPhotos(L); note(bad ? 'A photo did not open. Try a screenshot.' : 'The photo goes with your next question.'); }
function setPhotos(L) { photos = L; const t = $('tray'); t.textContent = ''; t.hidden = !L.length; L.forEach((p, i) => { const b = D.createElement('button'); b.type = 'button'; b.setAttribute('aria-label', `Remove photo ${i + 1}`); b.style.backgroundImage = `url("${p.src}")`; b.addEventListener('click', () => setPhotos(photos.filter((x) => x !== p))); t.append(b); }); room.put(); }
const pics = (dt) => [...((dt && dt.files) || [])].filter((f) => /^image\//.test(f.type));
$('file').addEventListener('change', (e) => { const f = [...e.target.files]; e.target.value = ''; if (f.length) addPhotos(f); }); addEventListener('paste', (e) => { const f = pics(e.clipboardData); if (f.length) { e.preventDefault(); addPhotos(f); } }); addEventListener('dragover', (e) => e.preventDefault()); addEventListener('drop', (e) => { e.preventDefault(); const f = pics(e.dataTransfer); if (f.length) addPhotos(f); });

/* ------------------------------------------------------------------ open: the screen first, then the mind, then the hands */
store.set('jarvis.speak', voice.on && voice.on() === false ? 'off' : null); store.set('jarvis.pc', null);
const oct = import('../renaissance/jarvis-october.js').then(() => { for (const a of D.querySelectorAll('#oct a, .mo a')) { const u = door(a.getAttribute('href'), CFG.site || 'https://dcondax1-wq.github.io'); if (u) { a.href = u; a.target = '_blank'; a.rel = 'noopener noreferrer'; } } room.put(); caps(); labels(); const k = D.querySelector('[data-do="wake"]'); if (k) new MutationObserver(() => { if (/^Wake/.test(k.textContent)) labels(); }).observe(k, { childList: true }); }).catch(() => { R.removeAttribute('data-oct'); });
/** his one line at home: the greeting, then what the records say matters now (they arrive a moment after the screen) */
const hello = homeLine.replace(/\.$/, ''); let lined = '';
function line() { let p = {}; try { p = (mind && mind.panels()) || {}; } catch (e) { /* not yet */ } const t = String(p.line || '').trim(); if (!t || t === lined || (homeLine !== `${hello}.` && homeLine !== `${hello}. ${lined}`)) return; lined = t; homeLine = `${hello}. ${t}`; if (voice.state !== 'listening') $('jline').textContent = homeLine; }
if (PC) Promise.all([import('../renaissance/live-screens.js'), fetch('../nq/hubs/vol.json').then((r) => (r.ok ? r.json() : null)).catch(() => null)]).then(([m, v]) => { const off = m.daysOff(v), f = () => { const w = `NQ ${m.session(Date.now(), off).open ? 'OPEN' : 'CLOSED'} \u00B7 ${new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' }).format(new Date()).replace(',', '').toUpperCase()}`, at = (W.JOCT_AT = W.JOCT_AT || {}); if (w !== at.word) { at.word = w; fire('olympus:load'); } }; f(); setInterval(f, 60000); }).catch(() => { /* the ring keeps its clock */ });
const env = { use, openThing: () => (work ? work.current : ''), measure: (...a) => measure(...a), cfg: CFG, getJSON, hands: () => (chip ? null : hands), ui: { confirm: (x) => sheets.confirm(x), status: () => {}, panels: () => { if (panels) panels.refresh(); line(); }, say: (t) => say(t), thing: () => (work ? work.current : '') } };
const ready = createMind(env).then(async (m) => {
  mind = m; await Promise.race([oct, wait(1500)]); panels = feedPanels(m, say, () => hands); line(); await joinMaker(m).catch((e) => console.error(e)); labels(); return m;
});
ready.catch(() => say('My records did not load. Close me and open me again.'));
/* only in the build for his computer (tools/jarvis_deep.py --computer): the one for phone and browser has the web search instead and never offers an install.
 * env.hands is the mind's way to them; to createHands the same name would mean a list of jobs, so it does not get it */
const { hands: _ask, ...own } = env, handsIn = createHands && CFG.computer ? createHands(own).then((h) => { hands = h; if (!h) return; R.dataset.hands = h.state; if (panels) panels.refresh(); if (h.onSummon) h.onSummon((x) => { voice.hush(); W.focus(); if (x && x.text) ask(x.text); else if (voice.caps.talk === 'keyboard') field.focus(); else if (voice.state !== 'listening') voice.tap(); }); }).catch(() => { /* no hands here */ }) : Promise.resolve();

/* typed words and an open answer survive a new version of the page and a window made smaller */
const hot = W.claude && W.claude.hot; if (hot && hot.snapshot) hot.snapshot(() => ({ q: field.value, last: room.place === 'answer' && !BUSY() ? last : null }));
const back = (d) => { if (!d) return; if (typeof d.q === 'string' && d.q && !field.value) { field.value = d.q; typed(); } if (d.last && d.last.q && room.place === 'home') show({ q: d.last.q, a: d.last.a, r: d.last.r }); };
if (hot && hot.ready) try { hot.ready(back); } catch (e) { /* first visit */ } try { const d = JSON.parse(sessionStorage.getItem('jdeep.back') || 'null'); sessionStorage.removeItem('jdeep.back'); if (d && Date.now() - d.t < 6e4) oct.then(() => back(d)); } catch (e) { /* none */ }
W.JFACE = { get work() { return work; }, get maker() { return maker; }, room, voice, answer, sheets, ask, show, close: closeAnswer, get mind() { return mind; }, get hands() { return hands; }, siteIndex };      // for the tests
