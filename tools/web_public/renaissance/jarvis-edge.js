/* AROUND THE REACTOR (owner 2026-12-30): the small things that make him feel alive, none of them in the way.
 *   his work       every jarvis:step by its name, the newest in the light, while he thinks; a computer keeps the list at the left side with the sources under it
 *   the shelf      holograms put aside stand as small signs beside the core; a tap brings one back. window.JHOLO.hear("show me that again" | "put that aside" | "side by side" | "turn it")
 *   notices        jarvis:notice { id, text, why, ask, level }: one line of light at the left edge with its words. It folds into the line by itself, a tap says it (and why), a swipe or
 *                  Dismiss = gone for good (jarvis:notice:gone { id }). Never two sets of words at once, never over an answer, never while he talks. level "bad" is red
 *   the talk       #jtalk is the slot of jarvis-talk.js: JTALK_SLOT.open(), words(you, he), note(text), eye(stream), shut(). It only shows; the talk itself is LIVE's
 *   big letters    the text size he set on his iPhone, up to half again, for the words he reads
 * Text goes in with textContent only. Test: tests/test_jarvis_holo.cjs */
import { sourcesOf } from './jarvis-figure.js?v=1';
const D = document, W = window, R = D.documentElement, $ = (id) => D.getElementById(id), el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const room = () => (W.JHOME ? W.JHOME.room : null), holo = () => { const r = room(); return r && r.holo ? r.holo : null; }, clean = (s, n = 200) => String(s == null ? '' : s).replace(/\s+/g, ' ').trim().slice(0, n);
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || R.dataset.fx === 'off'; } catch (e) { return false; } };

/* ------------------------------------------------------------------ what he does right now */
const work = $('jwork'), card = $('ans'); let steps = [];
function drawWork(from) {
  work.textContent = ''; steps.slice(-5).forEach((t, i, L) => { const li = el('li', i === L.length - 1 && card.dataset.busy === '1' ? 'now' : 'was', t); work.append(li); });
  (from || []).forEach((s) => { const li = el('li', 'src', s.n); if (s.a) li.append(el('small', '', s.a)); work.append(li); }); work.hidden = !work.children.length; dispatchEvent(new Event('jarvis:work'));
}
addEventListener('jarvis:ask', () => { steps = []; drawWork(); });
addEventListener('jarvis:step', (e) => { const t = clean(e.detail && e.detail.text, 90); if (!t || card.dataset.busy !== '1' || steps[steps.length - 1] === t) return; steps.push(t); drawWork(); });
addEventListener('jarvis:reply', (e) => setTimeout(() => drawWork(sourcesOf(e.detail && e.detail.from)), 0));

/* ------------------------------------------------------------------ holograms: aside, back, side by side */
const show = $('jshow'), shelf = $('jshelf'), say = $('jshowW'), again = $('again'), unfold = $('unfold');
const SIGN = { path: 'M4 18l5-3 4-5 7-4M20 6v4M20 6h-4', line: 'M4 17l4-6 4 3 4-8 4 3', bars: 'M6 19v-6M12 19V6M18 19v-9', week: 'M5 19v-6M9.500 19V8M14 19v-4M18.500 19V6', day: 'M12 4a8 8 0 1 0 .01 0M12 8v4l3 2', compare: 'M4 7h13M4 12h9M4 17h15', split: 'M12 4a8 8 0 1 0 8 8h-8zM15 4.600A8 8 0 0 1 19.400 9H15z', gauge: 'M4.500 16a8 8 0 1 1 15 0M12 14l3-5', steps: 'M5 7h.01M5 12h.01M5 17h.01M9 7h11M9 12h11M9 17h11', card: 'M12 11a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7M5 20c1-4 3.500-6 7-6s6 2 7 6', photo: 'M4 6h16v12H4zM4 15l5-4 4 3 3-2 4 3' }; SIGN.person = SIGN.client = SIGN.card; SIGN.map = SIGN.daymap = SIGN.day;
let told = '';
function draw() {
  const h = holo(); if (!h) return; const up = h.cards.length, on = up && /^(show|answer)$/.test(R.dataset.jm || ''), v = h.front; show.hidden = !(on || (h.shelf.length && R.dataset.jm === 'answer')); shelf.hidden = !on; $('jshowA').hidden = !on; again.hidden = !h.shelf.length || !!up;
  const key = h.shelf.map((c) => c.id).join(); if (shelf.dataset.k !== key) { shelf.dataset.k = key; shelf.textContent = ''; h.shelf.slice(-2).forEach((c) => { const b = el('button'); b.type = 'button'; const s = D.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = D.createElementNS('http://www.w3.org/2000/svg', 'path'); for (const [k, x] of [['viewBox', '0 0 24 24'], ['width', 22], ['height', 22], ['fill', 'none'], ['stroke', 'currentColor'], ['stroke-width', 1.7], ['stroke-linecap', 'round'], ['stroke-linejoin', 'round'], ['aria-hidden', 'true']]) s.setAttribute(k, x); p.setAttribute('d', SIGN[c.v.kind] || SIGN.bars); s.append(p); b.append(s); b.setAttribute('aria-label', `Bring back: ${clean(c.v.title, 60)}`); b.addEventListener('click', () => back(c.id)); shelf.append(b); }); }
  const r = h.rect; if (on && r) { show.style.setProperty('--hx', Math.round(r.x + r.w) + 'px'); show.style.setProperty('--hy', Math.round(r.y) + 'px'); }
  const w = on && v && room().words ? room().words(v) : '', c = on ? h.cards[h.cards.length - 1] : null, t = c && c.pick >= 0 && c.m && c.m.hits[c.pick] ? c.m.hits[c.pick].text : w; if (t !== told) { told = t; say.textContent = t; }
}
function back(id) { const h = holo(); if (!h) return false; const c = id === undefined ? h.shelf[h.shelf.length - 1] : h.shelf.find((x) => x.id === id); if (!c) { if (!h.cards.length) return false; h.turn(); return true; } return W.JHOME.onScreen(c.v); }
$('jshowA').addEventListener('click', () => { const h = holo(); if (h) h.aside(); }); again.addEventListener('click', () => back());
const twice = () => { const r = room(), up = !!(r && r.holo && r.holo.cards.length); for (const b of document.querySelectorAll('.jacts button')) if (b.textContent === 'See it big') b.hidden = up; };      // the hologram IS the big picture: the button is only there without one
for (const k of ['rx:holo', 'jarvis:reply', 'resize', 'jarvis:work']) addEventListener(k, () => setTimeout(() => { draw(); twice(); }, 0)); new MutationObserver(draw).observe(R, { attributes: true, attributeFilter: ['data-jm'] });
const face = () => { const r = room(); if (r) { unfold.setAttribute('aria-pressed', r.open ? 'true' : 'false'); unfold.firstElementChild.textContent = r.open ? 'Just JARVIS' : 'My numbers'; } }; unfold.addEventListener('click', () => { const r = room(); if (r && r.unfold) r.unfold(!r.open); }); addEventListener('rx:open', face); addEventListener('rx:holo', face);
const HE = String.raw`^(?:hey |ok |okay )?(?:jarvis[, ]+)?(?:please |can you |could you |now )?`, END = String.raw`(?:[, ]+(?:please|jarvis|sir))?[.!?]?$`, WHAT = '(?:that|it|this|that one|the last one|the last (?:picture|hologram|chart)|the (?:picture|hologram|chart))', rx = (s) => new RegExp(HE + s + END, 'i');
const SAY = [[rx(`(?:show (?:me )?${WHAT} again|bring ${WHAT} back|bring back ${WHAT})`), () => back() && 'There it is.'], [rx(`(?:put|move|take|set) ${WHAT} (?:aside|away|to the side)|${HE.slice(1)}clear the screen`), () => { const h = holo(); if (!h || !h.cards.length) return false; if (/clear/.test(SAY.q)) while (h.cards.length) h.aside(); else h.aside(); return 'Aside.'; }],
  [rx('(?:(?:show|put) (?:me )?(?:them|both|those|those two|the two|these) (?:side by side|next to each other|together)|side by side)'), () => { const h = holo(); if (!h || h.cards.length > 1 || h.cards.length + h.shelf.length < 2) return false; if (!h.cards.length) W.JHOME.onScreen(h.shelf[h.shelf.length - 1].v); return h.beside() && 'Side by side.'; }], [rx(`(?:turn|spin|rotate) ${WHAT}(?: around| round)?`), () => { const h = holo(); return !!h && h.cards.length > 0 && h.turn() && 'Turning.'; }]];
/** his words about what stands in light -> what he hears, or null (then it is a question like any other) */
W.JHOLO = { hear(t) { SAY.q = clean(t, 120); const m = SAY.find((x) => x[0].test(SAY.q)); return (m && m[1]()) || null; }, show: (v, beside) => W.JHOME.onScreen(v, beside), back, get up() { const h = holo(); return h ? h.cards.map((c) => c.v) : []; } };

/* ------------------------------------------------------------------ he speaks up */
const edge = $('jedge'), GONE = 'jarvis.notice.gone', L = new Map(); let words = null, foldT = 0;
const goneList = () => { try { const x = JSON.parse(localStorage.getItem(GONE) || '[]'); return Array.isArray(x) ? x : []; } catch (e) { return []; } }, forget = (id) => { try { localStorage.setItem(GONE, JSON.stringify([id, ...goneList().filter((x) => x !== id)].slice(0, 200))); } catch (e) { /* this visit only */ } };
const still = () => { const h = W.__jhud; return R.dataset.jm === 'home' && !D.hidden && !(h && (h.state !== 'idle' && h.state !== 'alert')) && !R.classList.contains('kb') && !R.classList.contains('desk') && $('jcap').hidden && !R.hasAttribute('data-talk'); };
const fold = () => { clearTimeout(foldT); if (words) { words.b.dataset.on = '0'; words.b.dataset.more = '0'; words.t.setAttribute('aria-expanded', 'false'); } words = null; };
function open(n, more) { if (words && words !== n) fold(); words = n; n.seen = true; n.b.dataset.on = '1'; if (more) n.b.dataset.more = '1'; n.t.setAttribute('aria-expanded', 'true'); clearTimeout(foldT); if (!more) foldT = setTimeout(fold, 9000); }
const next = () => { if (words || !still()) return; const n = [...L.values()].find((x) => !x.seen); if (n) open(n); };
function drop(n, dir = -1) { forget(n.id); L.delete(n.id); if (words === n) fold(); n.b.dataset.on = '0'; n.b.style.transition = ''; n.b.style.transform = `translateX(${dir * 110}%)`; n.b.style.opacity = '0'; setTimeout(() => { n.b.remove(); next(); }, calm() ? 0 : 240); dispatchEvent(new CustomEvent('jarvis:notice:gone', { detail: { id: n.id } })); }
addEventListener('jarvis:notice', (e) => {
  const d = e.detail || {}, text = clean(d.text, 160), id = clean(d.key || d.id || text, 120); if (!text || goneList().includes(id)) return; const was = L.get(id); if (was) { was.w.textContent = text; was.why.textContent = clean([d.why, d.do].filter(Boolean).join(' '), 240); return; } if (L.size >= 3) { const o = L.values().next().value; L.delete(o.id); if (words === o) fold(); o.b.remove(); }
  const b = el('div', 'jn'), t = el('button', 'jn-t'), w = el('b', '', text), why = el('small', '', clean([d.why, d.do].filter(Boolean).join(' '), 240)), a = el('div', 'jn-a'), n = { id, b, t, w, why, seen: false }; t.type = 'button'; t.append(w, why); b.dataset.level = /^(bad|alert|high|urgent|must)$/i.test(d.level) ? 'bad' : 'ice'; b.append(el('i'), t, a);
  const ask = clean(d.ask, 200), mk = (x, f) => { const k = el('button', '', x); k.type = 'button'; k.addEventListener('click', f); a.append(k); }; if (ask) mk('Ask', () => { fold(); if (W.JPAGE) W.JPAGE.show(ask); }); mk('Dismiss', () => drop(n));
  t.addEventListener('click', () => { if (b.dataset.moved === '1') return; const P = W.JPAGE; open(n, true); if (P) { P.prime(); P.say([w.textContent, why.textContent].filter(Boolean).join(/[.!?]$/.test(w.textContent) ? ' ' : '. ')); } dispatchEvent(new CustomEvent('jarvis:notice:heard', { detail: { id } })); });
  let x0 = 0, y0 = 0, on = false, dx = 0; b.addEventListener('pointerdown', (p) => { x0 = p.clientX; y0 = p.clientY; dx = 0; on = true; b.dataset.moved = '0'; }); b.addEventListener('pointermove', (p) => { if (!on) return; dx = p.clientX - x0; if (Math.abs(dx) < 8 || Math.abs(dx) < Math.abs(p.clientY - y0)) return; if (b.dataset.moved !== '1') { b.dataset.moved = '1'; try { b.setPointerCapture(p.pointerId); } catch (_) { /* fine */ } } b.style.transition = 'none'; b.style.transform = `translateX(${dx}px)`; b.style.opacity = String(Math.max(.15, 1 - Math.abs(dx) / 260)); });
  const end = () => { if (!on) return; on = false; b.style.transition = ''; if (Math.abs(dx) > 90) drop(n, Math.sign(dx)); else { b.style.transform = b.style.opacity = ''; } }; b.addEventListener('pointerup', end); b.addEventListener('pointercancel', end);
  L.set(id, n); edge.append(b); if (b.dataset.level === 'bad' && W.__jhud && W.__jhud.state === 'idle') { W.__jhud.setState('alert'); setTimeout(() => { if (W.__jhud.state === 'alert' && !D.querySelector('.jbell:not([hidden])')) W.__jhud.setState('idle'); }, 5000); } setTimeout(next, 60);
});
addEventListener('jarvis:ask', fold); new MutationObserver(() => { if (!still()) fold(); else setTimeout(next, 500); }).observe(R, { attributes: true, attributeFilter: ['data-jm', 'class'] });
W.JNOTICE = { get list() { return [...L.keys()]; }, open: (id) => { const n = L.get(id); if (n) open(n, true); }, drop: (id) => { const n = L.get(id); if (n) drop(n); } };

/* ------------------------------------------------------------------ the slot of a live talk */
const talk = $('jtalk'), eye = $('jtEye'), cam = $('jtCam'), relay = () => dispatchEvent(new Event('resize'));
W.JTALK_SLOT = { el: talk, get on() { return !talk.hidden; }, open() { talk.hidden = false; R.toggleAttribute('data-talk', true); fold(); relay(); }, shut() { talk.hidden = true; R.toggleAttribute('data-talk', false); this.eye(null); for (const k of ['jtYou', 'jtHe', 'jtNote']) $(k).textContent = ''; relay(); },
  words(you, he) { if (you != null) { $('jtYou').textContent = clean(you, 400); talk.dataset.turn = 'you'; } if (he != null) { $('jtHe').textContent = clean(he, 1200); if (he) talk.dataset.turn = 'he'; } const w = $('jtHe').parentElement; w.scrollTop = w.scrollHeight; }, note(t) { $('jtNote').textContent = clean(t, 160); },
  eye(s) { eye.hidden = !s; if (cam.srcObject !== (s || null)) cam.srcObject = s || null; $('jtSee').setAttribute('aria-pressed', s ? 'true' : 'false'); if (s && cam.play) cam.play().catch(() => 0); relay(); }, mute(on) { $('jtMute').setAttribute('aria-pressed', on ? 'true' : 'false'); $('jtMute').lastElementChild.textContent = on ? 'Muted' : 'Mute'; } };

/* ------------------------------------------------------------------ his own text size (Settings, Display, Text Size): -apple-system-body follows it, everything else on the page is in px */
function letters() { let k = 1; try { if (CSS.supports('font', '-apple-system-body')) { const p = el('span', '', 'x'); p.style.cssText = 'font:-apple-system-body;position:absolute;visibility:hidden'; D.body.append(p); k = parseFloat(getComputedStyle(p).fontSize) / 17 || 1; p.remove(); } } catch (e) { k = 1; } k = Math.max(1, Math.min(1.5, k)); R.style.setProperty('--big', k.toFixed(3)); R.toggleAttribute('data-big', k > 1.02); }
letters(); D.addEventListener('visibilitychange', () => { if (!D.hidden) letters(); }); draw(); face();
