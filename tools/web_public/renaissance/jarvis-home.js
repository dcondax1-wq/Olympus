/* THE JARVIS HOME SCREEN (home wave 12-25): what is alive on more.html beside the ask box (which stays the page's own script).
 *   the rings       jarvis-rings.js (window.__jhud), fed by the page's live model
 *   the sentence    one line over the rings from today's files (jarvis-brief.js headOf); the live greeting while the PC talks
 *   "Brief me"      about 20 seconds out loud with captions: the words light up as he says them, one light bar per line; a second tap stops
 *                   it. Voice off or refused = the same captions at reading speed. The whole brief stays as a card to read again.
 *   the questions   three, from what is true right now, each with its reason
 *   the folds       a link to #settings / #alerts / #tools opens its fold
 * window.JHOME = { refresh, brief, stop }. Test: tests/test_jarvis_brief.mjs, tests/test_jarvis_core_live.cjs. */
import { mountRings } from './jarvis-rings.js?v=1';
import { briefOf, headOf, questionsOf, words, WPS } from './jarvis-brief.js?v=1';
const $ = (id) => document.getElementById(id), host = $('jhud');
let H = null; try { H = mountRings(host, { view: $('jview'), facts: $('jfacts') }); } catch (e) { /* the still and the ask box stay */ }
if (H) window.__jhud = H;
const state = (s) => { if (H) H.setState(s); };

/* ------------------------------------------------------------------ today's files (now.js of the page's one JARVIS, asked once a minute) */
let W = null, N = null, at = 0, busy = null;
const model = () => (window.REN && window.REN.last ? window.REN.last.m : null);
function read(force) {
  if (busy) return busy; if (!force && W && Date.now() - at < 60e3) return Promise.resolve();
  busy = (async () => {
    const J = window.JARVIS_SMART; if (!J) return; await J.ready; if (!J.now) return;
    const r = await Promise.all([J.now.world(), J.now.night()]); W = r[0]; N = r[1]; at = Date.now();
  })().catch(() => {}).then(() => { busy = null; });
  return busy;
}
function planner() {                                                // today's open tasks: this phone only, never sent anywhere
  try { const l = JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), d = W && W.today; return Array.isArray(l) && d ? l.filter((x) => x && x.text && !x.done && x.due && x.due <= d).map((x) => String(x.text).slice(0, 60)) : []; } catch (e) { return []; }
}
function draw() {
  let h = null, qs = []; try { h = headOf(W, N, model()); qs = questionsOf(W, N, window.JPAGE ? window.JPAGE.asked() : []); } catch (e) { /* the page's own three stay */ }
  const line = $('jline'), sub = host.querySelector('.jcore-b');
  if (h) { host.dataset.said = '1'; line.textContent = h.line; sub.textContent = h.sub; }
  else { delete host.dataset.said; const b = H && H.data ? H.data.boot : '', i = b.indexOf('. '); line.textContent = i > 0 ? b.slice(0, i + 1) : 'Ask me anything.'; sub.textContent = b || 'Your accounts, the bots, payouts, dates and your day.'; }
  if (qs.length === 3 && W) {
    const S = $('sugg'), key = JSON.stringify(qs); if (S.dataset.k !== key) {
      S.dataset.k = key; S.textContent = '';
      qs.forEach((x) => { const b = document.createElement('button'), t = document.createElement('b'), w = document.createElement('small'); b.type = 'button'; b.className = 'hs-row'; b.dataset.q = x.q; t.textContent = x.q; w.textContent = x.why; b.append(t, w); S.append(b); });
    }
  }
  const f = $('factsHint'); if (f && N) f.textContent = N.fresh ? 'live' : N.asOf ? 'as of ' + N.asOf.replace(/,.*$/, '') : '';
}
const refresh = () => read().then(draw);

/* an answer on the page: the rings step back and the hero gets short, so he reads it while they still react */
const card = $('ans'), page = document.querySelector('.jv');
function mode() { const a = card.dataset.empty !== '1' && $('jcap').hidden; page.dataset.mode = a ? 'answer' : 'home'; if (H) H.setSmall(a); }
new MutationObserver(mode).observe(card, { attributes: true, attributeFilter: ['data-empty'] });
$('ansX').addEventListener('click', () => { if (window.JPAGE) window.JPAGE.hush(); state('idle'); card.dataset.empty = '1'; draw(); });

/* ------------------------------------------------------------------ Brief me */
let run = 0, talk = null, tick = 0;
const btn = $('brief');
function face(on, line, of) { btn.setAttribute('aria-pressed', on ? 'true' : 'false'); $('briefb').textContent = on ? 'Stop' : 'Brief me'; $('briefs').textContent = on ? (of ? `Line ${line} of ${of}` : 'Reading your files') : 'Your day in 20 seconds, out loud'; }
function caption(l, i, n) {
  $('jsay').hidden = true; $('jcap').hidden = false; mode(); $('capk').textContent = l.k; const t = $('capt'); t.textContent = ''; t.dataset.long = l.cap.length > 62 ? '1' : '0';
  const ws = l.cap.split(' ').map((w, k) => { const s = document.createElement('span'); s.textContent = w; if (k) t.append(' '); t.append(s); return s; });
  const b = $('capbar'); if (b.children.length !== n) { b.textContent = ''; for (let k = 0; k < n; k++) b.append(document.createElement('i')); }
  [...b.children].forEach((x, k) => { x.style.setProperty('--p', k < i ? 1 : 0); });
  return (f) => { const u = Math.max(0, Math.min(1, f)); ws.forEach((s, k) => s.classList.toggle('on', k < Math.ceil(u * ws.length))); b.children[i].style.setProperty('--p', u.toFixed(3)); };
}
const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
/** one line: said by his voice (its word events move the captions and the rings) or, with no voice, shown at reading speed -> did the voice work */
function sayLine(l, i, n, sp, mine) {
  const lit = caption(l, i, n), est = words(l.say) / WPS * 1000 + 250;
  return new Promise((ok) => {
    let t0 = performance.now(), begun = !sp, last = 0, over = false, f = 0;
    const end = (v) => { if (over) return; over = true; cancelAnimationFrame(tick); if (mine === run) lit(1); ok(v); };
    const quiet = () => { sp = null; begun = true; t0 = performance.now(); try { if (talk) talk.cancel(); } catch (e) { /* silent */ } talk = null; };
    const step = (now) => {
      if (over) return; if (mine !== run) { end(false); return; }
      if (!begun && now - t0 > 4000) quiet();                       // no voice came: the captions go on by themselves
      if (begun) { f = Math.max(f, Math.min(sp ? 0.96 : 1, (now - t0) / est)); lit(f); if (!sp && H && now - last > 330) { last = now; H.word(); } if (!sp && now - t0 > est + 250) { end(false); return; } if (sp && now - t0 > est * 2.4 + 4000) { quiet(); end(false); return; } }
      tick = requestAnimationFrame(step);
    };
    if (sp) {
      try {
        talk = sp.speak(l.say, { onstart: () => { if (!begun) { begun = true; t0 = performance.now(); } }, onend: () => end(true), onstall: quiet,
          onboundary: (c) => { if (!begun) { begun = true; t0 = performance.now(); } if (H) H.word(); if (typeof c === 'number' && talk && talk.text) f = Math.max(f, Math.min(1, (c + 4) / talk.text.length)); } });
      } catch (e) { quiet(); }
    }
    tick = requestAnimationFrame(step);
  });
}
function rest() { cancelAnimationFrame(tick); try { if (talk) talk.cancel(); } catch (e) { /* done */ } talk = null; $('jcap').hidden = true; $('jsay').hidden = false; face(false); mode(); }
function stop() { if (btn.getAttribute('aria-pressed') !== 'true') return; run++; rest(); state('idle'); }
async function brief() {
  const P = window.JPAGE; if (!P) return; stop(); P.hush(); const mine = ++run, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (P.speakOn()) P.prime();                                       // inside the tap: the iPhone's word for "this page may talk"
  face(true); state('thinking'); card.dataset.empty = '1'; scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' });
  await Promise.race([read(), wait(9000)]); if (mine !== run) return;
  let b = null; try { b = briefOf(W, N, model(), planner()); } catch (e) { b = null; }
  if (!b) { rest(); state('idle'); P.card('Brief me', "I can't read your files right now. Check the signal and tap Brief me again.", ''); return; }
  let sp = P.speakOn() && window.speechSynthesis ? await P.speaker() : null; if (mine !== run) return;
  state('speaking');
  for (let i = 0; i < b.lines.length; i++) { face(true, i + 1, b.lines.length); const v = await sayLine(b.lines[i], i, b.lines.length, sp, mine); if (mine !== run) return; if (sp && !v) sp = null; await wait(sp ? 160 : 260); if (mine !== run) return; }
  await wait(500); if (mine !== run) return;
  rest(); state('idle'); P.card('Brief me', b.lines.map((l) => `${l.k}: ${l.cap}`).join('\n'), b.from); draw();
}
btn.addEventListener('click', () => { if (btn.getAttribute('aria-pressed') === 'true') { window.JPAGE.hush(); stop(); } else brief(); });
window.JHOME = { refresh, brief, stop };

/* ------------------------------------------------------------------ the folds, the feeds */
function toHash() { const id = location.hash.slice(1), box = { settings: 'setBox', alerts: 'setBox', tools: 'toolsBox' }[id]; if (!box) return; $(box).open = true; setTimeout(() => { try { $(id === 'tools' ? 'toolsBox' : id).scrollIntoView({ block: 'start' }); scrollBy(0, -16); } catch (e) { /* stays */ } }, 60); }
addEventListener('hashchange', toHash); toHash();
let t = 0; const later = () => { clearTimeout(t); t = setTimeout(() => { if (Date.now() - at > 60e3) refresh(); else draw(); }, 200); };
addEventListener('ren:data', later); addEventListener('pageshow', later); document.addEventListener('visibilitychange', () => { if (document.hidden) { if (btn.getAttribute('aria-pressed') === 'true') { window.JPAGE.hush(); stop(); } } else later(); });
addEventListener('jarvis:smart', refresh); draw(); if (window.JARVIS_SMART) refresh();
