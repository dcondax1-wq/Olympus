// THE SALES ROOM (12-26): pick who picks up, talk out loud, get a score and one fix. The brain is index.js + owner.js (rules, on this phone); the picture is
// door.js (his mood is how far the door stands open). Speech: the phone's own dictation and voices. Text goes in by textContent only.
import { createBizPack, history, keep, progress } from './index.js?v=2';
import { OWNERS, LEVELS, startCall, say, score, hangUp, grade, ENDS } from './owner.js?v=1';
import { OBJECTIONS, answerTo } from './sell.js?v=1';
import { brief } from './leads.js?v=2';
import { FILES, obj, readLS, writeLS, day } from './core.js?v=1';
import { mountDoor } from './door.js?v=1';

const $ = (id) => document.getElementById(id), H = document.documentElement, Q = new URLSearchParams(location.search), calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = String(x); return e; }, wipe = (n) => { while (n.firstChild) n.removeChild(n.firstChild); return n; };
const store = (() => { try { localStorage.getItem('x'); return localStorage; } catch (_) { const m = {}; return { getItem: (k) => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = v; } }; } })();
const P = createBizPack({ storage: store }), LINE = { ray: 'What do you say?', denise: 'She has a client in the chair.', marco: 'Lunch is in ten minutes.', priya: 'She guards the dentist.', walt: 'He says one word.', tina: 'The last web guy took her money.', frank: 'He thinks you are a scam.', lou: 'He is ready to hang up.', gus: 'Do you know when to stop?' };
const S = { who: OWNERS[0], c: null, book: null, t0: 0, tick: 0, typing: false, busy: false, rec: null, heard: '', auto: true };

/* ------------------------------------------------------------------------------------------------ the picture */
let door = null; try { door = mountDoor($('door'), { calm, warm: OWNERS[0].warm }); } catch (_) { door = null; }
const still = () => { $('stage').dataset.gl = '0'; };
const wide = () => innerWidth >= 900, spot = (now) => { if (!door) return; const on = H.classList.contains('on-call'); door.place(on ? (wide() ? 0.20 : 0.19) : wide() ? 0.04 : 0.09, on ? (wide() ? 1.0 : 1.02) : wide() ? 1.12 : 1.42, now); };
if (door) { spot(true); door.start(); $('stage').dataset.gl = '1'; $('door').addEventListener('door:lost', still); addEventListener('resize', () => { spot(true); if (calm) door.frame(); }); document.addEventListener('visibilitychange', () => (document.hidden ? door.stop() : door.start())); new IntersectionObserver((e) => (e[e.length - 1].isIntersecting && !document.hidden ? door.start() : door.stop())).observe($('stage')); } else still();
const mood = (w, now) => { if (door) door.warm(w, now); };

/* ------------------------------------------------------------------------------------------------ his voice, their voice */
const synth = window.speechSynthesis || null, SR = window.SpeechRecognition || window.webkitSpeechRecognition || null;
const WOMAN = /samantha|ava|allison|susan|karen|moira|tessa|fiona|victoria|zoe|serena|nicky|joelle|female|zira|jenny|aria|michelle/i, MAN = /\b(aaron|alex|daniel|tom|fred|evan|nathan|lee|gordon|arthur|rishi|oliver|david|mark|guy|ryan|male)\b/i, TOY = /albert|bad news|bahh|bells|boing|bubbles|cellos|good news|jester|organ|superstar|trinoids|whisper|wobble|zarvox|eddy|flo|grandma|grandpa|reed|rocko|sandy|shelley|junior|kathy|ralph/i;
function voiceFor(w) { const all = synth ? synth.getVoices().filter((v) => /^en/i.test(v.lang) && !TOY.test(v.name)) : [], mine = all.filter((v) => (w.voice.f ? WOMAN : MAN).test(v.name) && !(w.voice.f && /\bmale\b/i.test(v.name))), good = mine.filter((v) => /premium|enhanced|natural/i.test(v.name + v.voiceURI)), us = (good.length ? good : mine).filter((v) => /US/i.test(v.lang)), pool = us.length ? us : good.length ? good : mine.length ? mine : all; return pool[OWNERS.indexOf(w) % (pool.length || 1)] || null; }
let turnId = 0;
/** they talk; resolves when done, cut off, or when the phone has no voice (then the words stay long enough to read) */
function speak(text, w) {
  const id = ++turnId; let beat = 0; const lvl = (x) => door && door.level(x);
  return new Promise((ok) => {
    const read = Math.min(5200, 700 + text.length * 48); let over = false, dog = 0; const fin = () => { if (over) return; over = true; clearInterval(beat); clearTimeout(dog); lvl(0); ok(id === turnId); }; S.cut = () => { if (synth) synth.cancel(); fin(); };
    if (!synth || S.mute) { dog = setTimeout(fin, S.mute ? 0 : read); return; }
    synth.cancel(); const u = new SpeechSynthesisUtterance(text), v = voiceFor(w); if (v) u.voice = v; u.lang = (v && v.lang) || 'en-US'; u.pitch = w.voice.pitch; u.rate = w.voice.rate; let k = 0;
    u.onstart = () => { clearTimeout(dog); beat = setInterval(() => { k += 1; lvl(0.42 + 0.3 * Math.sin(k * 0.9) * Math.sin(k * 0.37)); }, 90); dog = setTimeout(fin, read * 2.4 + 3000); }; u.onend = fin; u.onerror = fin; dog = setTimeout(fin, read); synth.speak(u);
  });
}
let ac = null; const tone = (f, at, len, vol) => { const o1 = ac.createOscillator(), g = ac.createGain(); o1.frequency.value = f; g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(vol, at + 0.03); g.gain.setValueAtTime(vol, at + len - 0.05); g.gain.linearRampToValueAtTime(0, at + len); o1.connect(g).connect(ac.destination); o1.start(at); o1.stop(at + len); };
const ring = () => { try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); ac.resume(); tone(440, ac.currentTime, 0.8, 0.035); tone(480, ac.currentTime, 0.8, 0.035); } catch (_) { /* silent */ } }, click = () => { try { if (ac) tone(220, ac.currentTime, 0.12, 0.05); } catch (_) { /* silent */ } };

/** some phones send each guess again as a new result ("hi", "hi this", ...): keep only what is new */
const joined = (a) => a.map((x) => x.trim()).filter(Boolean).reduce((o, x) => (x.toLowerCase().startsWith(o.toLowerCase()) ? x : o.toLowerCase().endsWith(x.toLowerCase()) ? o : `${o} ${x}`), '').trim();
function listen() {
  if (!SR || S.typing || !S.c || S.c.end || S.rec) return; const r = new SR(); S.rec = r; S.heard = ''; r.lang = 'en-US'; r.interimResults = true; r.continuous = true; r.maxAlternatives = 1; let quiet = 0, live = 0;
  const done = () => { clearTimeout(quiet); try { r.stop(); } catch (_) { /* over */ } };
  r.onresult = (e) => { S.heard = joined(Array.from(e.results, (x) => x[0].transcript)); mine(S.heard); $('micB').style.setProperty('--v', Math.min(1, 0.4 + (S.heard.length % 7) / 10)); clearTimeout(quiet); quiet = setTimeout(done, 1500); };
  r.onerror = (e) => { if (e.error === 'not-allowed' || e.error === 'service-not-allowed') { S.noMic = true; type(true); note('The microphone is off for this page. Type, or use the mic on your keyboard.'); } else if (e.error === 'network') note('No signal for dictation. Type instead.'); };
  r.onend = () => { clearTimeout(quiet); S.rec = null; mic(0); const t = S.heard; S.heard = ''; if (S.c && !S.c.end && t && !S.typing) answer(t); else if (S.c && !S.c.end && !S.typing) note('Tap the microphone when you are ready.'); };
  r.onstart = () => { live = 1; }; r.onaudiostart = r.onstart;
  setTimeout(() => { if (S.rec === r && !live && !S.heard) { deaf(); note('Your phone wants a tap first.'); } }, 3000);   // an iPhone may refuse to start without a tap
  try { r.start(); mic(1); note(''); } catch (_) { S.rec = null; mic(0); }
}
const deaf = () => { const r = S.rec; if (r) { S.heard = ''; r.onend = null; S.rec = null; try { r.abort(); } catch (_) { /* over */ } mic(0); } };
function mic(on) { const b = $('micB'); b.dataset.on = on ? '1' : '0'; $('micT').textContent = on ? 'Listening' : S.talking ? 'Cut in' : 'Tap and talk'; b.style.setProperty('--v', on ? 0.4 : 0); }
const note = (t) => { $('note').textContent = t || ''; }, mine = (t) => { $('mine').hidden = !t; $('mine').textContent = t || ''; fitCall(); }, tip = (t) => { $('tip').hidden = !t; $('tip').textContent = t ? cap1(t) : ''; fitCall(); }, cap1 = (t) => t.charAt(0).toUpperCase() + t.slice(1);
const fitCall = () => { if (!$('call').hidden) H.style.setProperty('--call', `${$('call').offsetHeight + 34}px`); };
if (window.ResizeObserver) new ResizeObserver(() => fitCall()).observe($('call'));
function type(on) { S.typing = on; $('type').hidden = !on; $('keysB').setAttribute('aria-pressed', on ? 'true' : 'false'); if (on) { deaf(); setTimeout(() => $('words').focus(), 30); } fitCall(); }

/* ------------------------------------------------------------------------------------------------ the call */
function head(k, l, s) { $('kick').textContent = k; $('line').textContent = l; $('sub').textContent = s || ''; $('sub').hidden = !s; }
function choose(w, now) { S.who = w; head(`${LEVELS[w.level]}. Practice before you dial`, `${w.name} picks up. ${LINE[w.id]}`, `${w.mood}. A made-up person.`); $('goT').textContent = `Call ${w.name}`; if (door) door.person(w.voice.f); mood(w.warm, now); document.querySelectorAll('#people [role=radio]').forEach((b) => { const on = b.dataset.id === w.id; b.setAttribute('aria-checked', on ? 'true' : 'false'); b.tabIndex = on ? 0 : -1; }); }
async function begin() {
  if (S.busy) return; S.busy = true; const w = S.who; S.c = startCall(w.id, { book: S.book && S.book.ok ? S.book : null }); S.back = document.activeElement;
  $('result').hidden = true; $('pick').hidden = false; H.classList.add('on-call'); $('app').dataset.at = 'call'; $('call').hidden = false; $('top').textContent = w.name; $('slot').hidden = true; $('back').hidden = true; $('time').hidden = false; $('time').textContent = '0:00'; $('micB').hidden = !SR || !!S.noMic;
  mine(''); tip('Say who you are, that it is a sales call, and ask for 30 seconds.'); note(''); type(!SR || !!S.noMic); head('Ringing', `Calling ${w.name}`, ''); mood(2); spot(); if (synth) try { const u = new SpeechSynthesisUtterance(' '); u.volume = 0; synth.speak(u); } catch (_) { /* none */ } ring();
  await new Promise((ok) => setTimeout(ok, calm ? 300 : 1150)); if (!S.c) return; S.t0 = Date.now(); clearInterval(S.tick); S.tick = setInterval(clock, 500); S.busy = false; mood(S.c.warm); await they(w.hello);
}
const clock = () => { const s = Math.floor((Date.now() - S.t0) / 1000); $('time').textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
async function they(text) { const c = S.c; S.talking = true; mic(0); head(`${c.owner.name}, ${c.owner.shop.replace(/^(a|an|the) /, '')}`, text, ''); fitCall(); const mineTurn = await speak(text, c.owner); if (S.c !== c || !mineTurn) return; S.talking = false; mic(0); if (!c.end) listen(); }
async function answer(text) { const c = S.c; if (!c || c.end || !text.trim()) return; deaf(); if (S.cut) S.cut(); mine(text); const r = say(c, text); mood(r.warm); tip(r.ended ? '' : r.tip); await new Promise((ok) => setTimeout(ok, 320)); if (S.c !== c) return; const p = they(r.text); if (r.ended) { await p; click(); if (/^(hangup|no|dnc)$/.test(r.end)) mood(0); setTimeout(() => S.c === c && finish(), calm ? 200 : 900); } }
function finish() {
  const c = S.c; if (!c) return; hangUp(c); deaf(); turnId++; if (S.cut) S.cut(); if (synth) synth.cancel(); clearInterval(S.tick); S.c = null; S.busy = false; S.talking = false; const s = score(c), said = s.parts.length > 0;
  H.classList.remove('on-call', 'kb-up'); $('app').dataset.at = said ? 'score' : 'pick'; $('call').hidden = true; $('top').textContent = 'Sales room'; $('slot').hidden = false; $('back').hidden = false; $('time').hidden = true; spot(); document.activeElement && document.activeElement.blur && document.activeElement.blur();
  if (!said) { choose(c.owner); $('go').focus({ preventScroll: true }); return; }
  const before = history(store).filter((x) => x.o === c.owner.id).slice(-1)[0]; keep(store, c, s, Date.now()); mood(s.end === 'booked' ? 100 : Math.max(4, s.total * 0.9)); head(ENDS[s.end] || 'The call is over', `${s.total} of 100. ${s.word}.`, before ? (s.total > before.s ? `${s.total - before.s} better than last time with ${c.owner.name}.` : s.total < before.s ? `Last time with ${c.owner.name}: ${before.s}.` : `The same as last time with ${c.owner.name}.`) : `Your first call with ${c.owner.name}.`);
  result(c, s); people(); log(); scrollTo({ top: 0, behavior: 'instant' });
}
function result(c, s) {
  const R = wipe($('result')), sec = (h) => { const x = el('section', 'hs-sec'); if (h) { const d = el('div', 'hs-h'); d.append(el('h2', '', h)); x.append(d); } return x; }, f = s.fix; $('pick').hidden = true; R.hidden = false;
  const fx = el('section', 'sr-fix'); if (f) { fx.append(el('h2', '', `Fix one thing: ${f.name.toLowerCase()}`), el('p', '', f.note)); if (f.heard && f.heard !== f.better) fx.append(el('p', 'sr-was', `You said: "${f.heard}"`)); if (f.better) { fx.append(el('p', 'sr-now', `"${f.better}"`)); if (synth) { const b = el('button', 'hs-btn', 'Hear it'); b.type = 'button'; b.onclick = () => speak(f.better, { ...OWNERS[0], voice: { f: 0, pitch: 1, rate: 0.98 } }); fx.append(b); } } } else fx.append(el('h2', '', 'Nothing to fix'), el('p', '', 'Every part was there. Take a harder one, or call for real.')); R.append(fx);
  const next = OWNERS.find((o) => o.id === progress(history(store)).next) || OWNERS[0], main = s.total >= 70 && next !== c.owner ? next : c.owner, b = el('button', 'hs-next sr-go'), g = el('span', 'sr-gt'); b.type = 'button'; b.style.marginTop = '26px'; g.append(el('b', '', main === c.owner ? `Call ${c.owner.name} again` : `Next: ${main.name}`), el('span', '', main === c.owner ? 'With that one line changed.' : `${main.mood}. ${LEVELS[main.level]}.`)); b.append(g); b.onclick = () => { choose(main); begin(); }; R.append(b);
  const d = el('div', 'sr-do'), a = el('button', 'hs-btn', 'Pick someone else'); a.type = 'button'; a.onclick = home; d.append(a); R.append(d);
  const p = sec('Every part'), pl = el('div', 'sr-parts'); s.parts.forEach((x) => { const r = el('div', 'sr-part'); r.append(el('b', '', x.name), el('em', '', x.got == null ? 'not asked' : `${x.got} of ${x.max}`)); if (x.got != null) { const br = el('div', 'sr-bar'), i = el('i'); i.style.setProperty('--p', 100 * x.got / x.max); br.append(i); r.append(br); } r.append(el('small', '', x.note)); pl.append(r); }); p.append(pl); R.append(p);
  const t = sec(), fo = el('details', 'hs-fold'), su = el('summary', '', 'Read the call'), tk = el('div', 'sr-talk'); su.append(el('small', '', `${s.turns} turn${s.turns === 1 ? '' : 's'}`)); c.lines.forEach((x) => { const q = el('p'); q.dataset.w = x.who; q.append(el('b', '', `${x.who === 'you' ? 'You' : c.owner.name}: `), document.createTextNode(x.text)); tk.append(q); }); fo.append(su, tk); t.append(fo, el('p', 'hs-quiet', 'A checklist of what good callers do. Not a prediction of sales.')); R.append(t);
}
function home() { $('result').hidden = true; $('pick').hidden = false; $('app').dataset.at = 'pick'; const n = OWNERS.find((o) => o.id === progress(history(store)).next) || OWNERS[0]; choose(n); scrollTo({ top: 0, behavior: calm ? 'instant' : 'smooth' }); }

/* ------------------------------------------------------------------------------------------------ the lists */
function people() {
  const h = history(store), box = wipe($('people')); OWNERS.forEach((w) => { const best = h.filter((x) => x.o === w.id).reduce((a, x) => Math.max(a, x.s), -1), b = el('button', 'hs-row'), i = el('i'); b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.id = w.id; i.style.setProperty('--o', Math.max(0.08, w.warm / 100)); i.setAttribute('aria-hidden', 'true'); b.append(i, el('b', '', `${w.name}, ${w.shop.replace(/^(a|an|the) /, '')}`), el('small', '', w.mood), el('em', '', best >= 0 ? `Best ${best}` : LEVELS[w.level])); b.onclick = () => { choose(w); scrollTo({ top: 0, behavior: calm ? 'instant' : 'smooth' }); }; box.append(b); });
  box.onkeydown = (e) => { const k = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (!k) return; e.preventDefault(); const w = OWNERS[(OWNERS.indexOf(S.who) + k + OWNERS.length) % OWNERS.length]; choose(w); const b = box.querySelector(`[data-id="${w.id}"]`); if (b) b.focus(); };
}
function log() {
  const h = history(store); $('logF').hidden = !h.length; if (!h.length) return; const p = progress(h), box = wipe($('log')); $('logN').textContent = `Best ${p.best}`; const l = h.slice(-20);
  if (l.length > 2) { const NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg'), W = 360, T = 96, x = (i) => 6 + i * (W - 40) / (l.length - 1), y = (v) => 10 + (100 - v) * (T - 20) / 100; s.setAttribute('viewBox', `0 0 ${W} ${T}`); s.setAttribute('class', 'sr-line'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', `Your last ${l.length} scores: ${l.map((c) => c.s).join(', ')}`); const add = (t, a, tx) => { const e = document.createElementNS(NS, t); Object.keys(a).forEach((k) => e.setAttribute(k, a[k])); if (tx) e.textContent = tx; s.append(e); };
    add('line', { x1: 0, x2: W - 30, y1: y(70), y2: y(70), stroke: 'var(--hs-line)' }); add('text', { x: W - 24, y: y(70) + 5, fill: 'var(--hs-ink2)', 'font-size': 14 }, '70'); add('polyline', { points: l.map((c, i) => `${x(i)},${y(c.s)}`).join(' '), fill: 'none', stroke: 'var(--hs-acc)', 'stroke-width': 2.2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }); add('circle', { cx: x(l.length - 1), cy: y(l[l.length - 1].s), r: 4.5, fill: 'var(--hs-acc)' }); box.append(s); }
  box.append(el('p', 'hs-quiet', `${h.length} practice call${h.length === 1 ? '' : 's'}. Last three: ${p.avg3} on average.${p.weakName ? ` Weakest: ${p.weakName}.` : ''}`)); box.lastChild.style.paddingBottom = '18px';
}
async function leads() {
  const r = await P.who.rank({}); if (!r || !r.list.length) return; const offers = await get(FILES.offers), box = wipe($('leads')); $('real').hidden = false;
  r.list.slice(0, 3).forEach((L) => { const b = brief(L, offers, Date.now()), d = el('details', 'sr-lead'), s = el('summary'), em = el('em', '', L.when === 'best' ? 'Good time now' : b.when.replace(/^Best time: |\.$/g, '').replace(/^(\w{3}) \w+ \d+,/, '$1')); if (L.when === 'best') em.dataset.now = '1'; s.append(el('b', '', b.name), el('small', '', `${b.kind}, ${b.town}`), em); d.append(s, el('p', '', `${b.why.map((w, i) => (i ? w.charAt(0).toLowerCase() + w.slice(1) : w)).join('; ')}.`));
    const q = el('p'); q.append(el('span', '', 'Ask: '), document.createTextNode(`"${b.first}"`)); const o = el('p'); o.append(el('span', '', 'Offer: '), document.createTextNode(`${b.offer}${b.setup != null ? `, $${b.setup.toLocaleString('en-US')} + $${b.monthly} a month` : ''}`)); const c = el('p'); c.append(el('span', '', b.check)); const go = el('div', 'sr-do'), x = el('button', 'hs-btn', 'Open the script'); x.type = 'button'; x.onclick = () => { const u = P.hand(L); if (u) location.href = u; }; go.append(x);
    const pr = OWNERS.find((w) => w.trade === L.trade); if (pr) { const y = el('button', 'hs-btn', `Practice on ${pr.name}`); y.type = 'button'; y.onclick = () => { choose(pr); scrollTo({ top: 0, behavior: calm ? 'instant' : 'smooth' }); }; go.append(y); } d.append(q, o, c, go); box.append(d); });
  $('leadsN').textContent = `${r.list.length} on the short list. Public map data, checked ${day(r.file.as_of)}. You dial; nothing here calls anyone.`;
}
const got = {}, get = async (p) => (got[p] = got[p] || (await fetch(new URL('../../' + p, import.meta.url)).then((r) => (r.ok ? r.json() : null)).catch(() => null)));
function drill() {
  const K = 'jarvis.bizpack.drill', best = obj(readLS(store, K)); let i = OBJECTIONS.findIndex((o) => !(best[o.key] >= 8)); if (i < 0) i = 0; const box = $('drill');
  const count = () => { $('drillN').textContent = `${OBJECTIONS.filter((o) => best[o.key] >= 8).length} of ${OBJECTIONS.length} solid`; };
  const show = () => { const o = OBJECTIONS[i], a = answerTo(o, S.book), w = wipe(box), f = el('form', 'sr-ob'), t = el('textarea'), out = el('div'), go = el('div', 'sr-do'), ok = el('button', 'hs-btn', 'Check it'), nx = el('button', 'hs-btn', 'Next one'), id = 'dr'; ok.type = 'submit'; ok.dataset.main = ''; nx.type = 'button'; nx.onclick = () => { i = (i + 1) % OBJECTIONS.length; show(); }; t.id = id; t.placeholder = 'Agree, answer, then ask'; const l = el('label', 'sr-vh', 'Your answer'); l.htmlFor = id; f.append(el('blockquote', '', `"${o.says}"`), l, t, go, out); go.append(ok, nx); out.setAttribute('aria-live', 'polite');
    f.onsubmit = (e) => { e.preventDefault(); wipe(out); if (!t.value.trim()) { out.append(el('p', 'sr-lab', 'Type one or two sentences first.')); return; } const g = grade(o.key, t.value, S.book); if (!(best[o.key] >= g.got)) { best[o.key] = g.got; writeLS(store, K, best); count(); } out.append(el('p', 'sr-g', `${g.got} of 10. ${g.why[0].replace(/\.?$/, '.')}`), el('p', '', `Try: "${a.say} ${a.ask}"`.replace(/ "$/, '"')), el('p', 'sr-lab', o.not)); out.firstChild.style.marginTop = '16px'; }; w.append(f); };
  count(); show();
}

/* ------------------------------------------------------------------------------------------------ hands */
$('go').onclick = begin; $('endB').onclick = () => { click(); finish(); }; $('keysB').onclick = () => { if (S.typing) { $('words').blur(); type(false); if (!S.talking) listen(); } else type(true); };
$('micB').onclick = () => { if (S.typing) type(false); if (S.rec) { try { S.rec.stop(); } catch (_) { /* over */ } return; } if (S.talking) { S.talking = false; turnId++; if (S.cut) S.cut(); } listen(); };
$('type').onsubmit = (e) => { e.preventDefault(); const t = $('words').value.trim(); if (!t) return; $('words').value = ''; answer(t); };
addEventListener('keydown', (e) => { if (e.key === 'Escape' && S.c) finish(); }); addEventListener('pagehide', () => { deaf(); if (synth) synth.cancel(); });
if (window.visualViewport) { const vv = visualViewport, kb = () => { const k = Math.max(0, innerHeight - vv.height - vv.offsetTop); H.style.setProperty('--kb', `${k > 80 ? k : 0}px`); H.classList.toggle('kb-up', k > 80 && !!S.c); fitCall(); }; vv.addEventListener('resize', kb); vv.addEventListener('scroll', kb); }
if (synth) synth.getVoices();
S.mute = Q.get('mute') === '1'; people(); log(); choose(OWNERS.find((o) => o.id === Q.get('who')) || OWNERS.find((o) => o.id === progress(history(store)).next) || OWNERS[0], true);
P.book().then((b) => { S.book = b; drill(); if (Q.get('tab') === 'drill') { $('drillF').open = true; $('drillF').scrollIntoView({ block: 'start' }); } }); leads();
window.SALES_ROOM = { S, door, begin, answer, finish };
