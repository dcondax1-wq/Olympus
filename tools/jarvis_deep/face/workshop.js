/* THE WORKSHOP (Claude-app JARVIS, 2027-01-02): what he asked for, standing on the screen while it is made, and everything he made before.
 *   const work = createWorkshop({ maker, room, voice, ask(text), note(text), confirm, copy, busy(), store, mount })       mount = the build scene (face/scene.js or the site's own)
 *   work.job(job, text)    a job of the maker began (make/SEAM.md): the screen follows it by itself      work.on(event)    one event of maker.on
 *   work.open(thing | id)  work.close()  work.tiles(box)  = the shelf inside a sheet       work.own(text) -> true when the words were meant for this screen ("full screen", "phone view", "close it")
 *   work.wrap(text)        his next words, with the part he pointed at in front             work.current / work.busy
 * Every line here comes from a real event; nothing counts by a clock. Words of Claude and of a made thing go in as text. The thing itself lives in the closed frame of ../make/view.js. */
import { createView, measure } from '../make/view.js';

const D = document, W = window, R = D.documentElement, arr = (x) => (Array.isArray(x) ? x : []), PC = () => R.dataset.oct === '1';
const el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const btn = (x, c, f, label) => { const b = el('button', c, x); b.type = 'button'; if (label) b.setAttribute('aria-label', label); b.addEventListener('click', f); return b; };
const ico = (b, d) => { const N = 'http://www.w3.org/2000/svg', s = D.createElementNS(N, 'svg'), p = D.createElementNS(N, 'path'); for (const [k, v] of [['viewBox', '0 0 24 24'], ['width', 22], ['height', 22], ['fill', 'none'], ['stroke', 'currentColor'], ['stroke-width', 1.8], ['stroke-linecap', 'round'], ['stroke-linejoin', 'round'], ['aria-hidden', 'true']]) s.setAttribute(k, v); p.setAttribute('d', d); s.append(p); b.prepend(s); return b; };
const I = { back: 'm15 5-7 7 7 7', phone: 'M8 3h8a1.500 1.500 0 0 1 1.500 1.500v15A1.500 1.500 0 0 1 16 21H8a1.500 1.500 0 0 1-1.500-1.500v-15A1.500 1.500 0 0 1 8 3zM11 18h2', computer: 'M4 5h16v11H4zM9 20h6M12 16v4', full: 'M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5', less: 'M4 9h5V4M20 9h-5V4M4 15h5v5M20 15h-5v5', shut: 'm6 6 12 12M18 6 6 18' };
export const NAMES = { site: 'website', deck: 'deck', plan: 'plan', doc: 'document', trip: 'trip', game: 'game', tool: 'app', logo: 'logo', flyer: 'flyer', sheet: 'table' };
const when = (t) => { const d = new Date(t), n = new Date(); try { return d.toDateString() === n.toDateString() ? d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }) : d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); } catch (e) { return ''; } };
const colour = (c) => (/^(?:#[0-9a-f]{3,8}|(?:rgb|hsl|oklch|color|lab|lch)a?\([^()]{3,60}\))$/i.test(String(c || '')) ? c : ''), one = (s, n) => String(s == null ? '' : s).replace(/\s+/g, ' ').trim().slice(0, n);

export function createWorkshop({ maker, room, voice, ask, note, confirm, copy, busy, store, mount, chime }) {
  let T = null, job = null, V = null, scene = null, phase = '', open = false, full = false, size = '', panel = '', spot = null, line = '', follow = [], stepT = '', got = new Set(), of = 0, parts = [], waitDone = null, stamp = 0, old = null, pend = new Map(), growT = 0, fresh = false, told = false;
  const dev = () => (PC() ? 'computer' : 'phone'), paged = () => !T || !['doc', 'plan', 'trip', 'sheet'].includes(T.kind);
  /* ------------------------------------------------------------------ the furniture, once */
  const box = el('section', 'wk'), head = el('header', 'wk-h'), name = el('b', 'wk-n'), sub = el('small', 'wk-u'), seg = el('div', 'wk-seg'), stage = el('div', 'wk-v'), hold = el('div', 'wk-p'), air = el('div', 'wk-a'), side = el('div', 'wk-l'), foot = el('div', 'wk-f'), now = el('div', 'wk-s'), card = el('div', 'wk-card'), pill = btn('', 'wk-pill', () => show());
  box.id = 'work'; box.hidden = true; box.setAttribute('aria-label', 'Workshop'); now.setAttribute('role', 'status'); pill.hidden = true;
  const bBack = ico(btn('', 'wk-i', () => close(), 'Back to JARVIS'), I.back), bPhone = ico(btn('', 'wk-i', () => look('phone'), 'As on a phone'), I.phone), bWide = ico(btn('', 'wk-i', () => look('computer'), 'As on a computer'), I.computer), bFull = ico(btn('', 'wk-i', () => big(true), 'Full screen'), I.full), bLess = ico(btn('', 'wk-i wk-x', () => big(false), 'Leave full screen'), I.less);
  const ttl = el('div', 'wk-t'); ttl.append(name, sub); seg.append(bPhone, bWide); head.append(bBack, ttl, seg, bFull); stage.append(hold, air, bLess); box.append(head, side, stage, now, foot, card); D.body.append(box, pill); { const st = D.getElementById('stand'); if (st) D.body.append(st); }      // the answer stands in front of the thing, so it lives beside it

  /* ------------------------------------------------------------------ small helps */
  const list = () => { try { return arr(maker.list()); } catch (e) { return []; } }, entry = () => T && list().find((x) => x.id === T.id);
  const running = () => !!(job && (job.state === 'run' || job.state === 'wait')), word = (t) => NAMES[(t || T || job || {}).kind] || 'thing';
  const core = () => { const r = stage.getBoundingClientRect(), s = room.spot ? room.spot() : null; return s ? { x: s.x - r.left, y: s.y - r.top, d: s.d } : { x: r.width / 2, y: r.height * .3, d: 120 }; };
  const say = (t) => { const x = one(t, 400); if (x && voice && voice.state === 'idle' && !busy() && voice.say) try { voice.say(x); } catch (e) { /* quiet here */ } };
  const quiet = () => R.dataset.motion === 'still';
  const go = (p) => { phase = p; box.dataset.phase = p; room.work(open ? (full ? 'full' : p) : ''); if (V) V.fit(); };
  function build() { if (V) return; V = createView(hold, { still: quiet(), onTap: pointed, onEsc: () => (full ? big(false) : null), onDead: (t) => { hold.dataset.dead = t ? '1' : ''; if (t) note(t, 9000); } }); look(size || (paged() ? dev() : 'fit')); }
  function look(s) { size = s; const real = s === 'fit' ? 'fit' : s === dev() && !PC() ? 'fit' : s; stage.dataset.size = s; bPhone.setAttribute('aria-pressed', s === 'phone' ? 'true' : 'false'); bWide.setAttribute('aria-pressed', s === 'computer' ? 'true' : 'false'); if (V) { V.size(real); requestAnimationFrame(() => V && V.fit()); } }
  function big(on) { if (!T || full === !!on) return; full = !!on; R.toggleAttribute('data-wfull', full); if (full) { panel = ''; point(false); } go(phase); paint(); if (V) { V.fit(); if (full) V.focus(); } }

  /* ------------------------------------------------------------------ what stands beside or under the thing */
  function paint() {
    const run = running(), e = entry(), n = got.size, all = of || parts.length; name.textContent = one((T && T.title) || (job && job.title) || `Your ${word()}`, 80); box.dataset.run = run ? '1' : '';
    sub.textContent = run ? (job.state === 'wait' ? 'Waiting for its turn' : job.do === 'change' ? 'Changing it' : all ? `${Math.min(n, all)} of ${all} parts` : 'Planning') : T ? [word()[0].toUpperCase() + word().slice(1), `version ${(T && T.v) || 1}`, T.state === 'part' ? 'not finished' : ''].filter(Boolean).join(' \u00B7 ') : '';
    now.replaceChildren(); now.hidden = !run; if (run) { const t = el('span', 'wk-step', stepT || 'Starting'), c = job.calls ? el('span', 'wk-c', job.max ? `${job.calls} of at most ${job.max} calls` : `${job.calls} calls`) : ''; const bar = el('i', 'wk-bar'); bar.style.setProperty('--n', all && job.do !== 'change' ? (Math.min(n, all) / all).toFixed(3) : 0); now.append(bar, t, c, btn('Stop', 'wk-b r', stop)); }
    sides(); tools(run, e); cards(run); const p = !open && (run || fresh); pill.hidden = !p; if (p) { pill.textContent = run ? `Making your ${word()}${all && job.do !== 'change' ? ` \u00B7 ${Math.min(n, all)} of ${all}` : ''}` : `Your ${word()} is ready`; pill.dataset.run = run ? '1' : ''; } seg.hidden = !T || !paged(); bFull.hidden = !T || !(phase === 'show');
  }
  function tools(run, e) {
    foot.replaceChildren(); const B = (x, f, c, l) => { const b = btn(x, 'wk-b ' + (c || ''), f, l); foot.append(b); return b; }, tog = (id, x) => { const b = B(x, () => { panel = panel === id ? '' : id; paint(); }, panel === id ? 'on' : ''); b.setAttribute('aria-expanded', panel === id ? 'true' : 'false'); };
    if (!T) { foot.hidden = true; return; } foot.hidden = false; const blanks = arr(T.plan && T.plan.blanks);
    if (!run) { B('Save', save, 'g'); if (blanks.length) tog('blanks', `Fill in ${blanks.length}`); } if (!PC()) tog('in', 'What is in it'); if (!run) { if (V && parts.length > 1) { const b = B('Point at a part', () => point(!spot), spot ? 'on' : ''); b.setAttribute('aria-pressed', spot ? 'true' : 'false'); } if (((e && arr(e.vs).length) || T.v || 1) > 1) { B('Undo', undo); tog('vs', 'Versions'); } if (T.state === 'part' && maker.resume) B('Finish it', () => maker.resume(T.id), 'on'); B('Put online', online); }
  }
  /** on a phone there is no column: what was assumed, then the one open question, stand on a card over the foot of the thing until he taps it away */
  function cards(run) {
    card.replaceChildren(); const a = !run && old && T && old.id === T.id ? old.ask : null, t = line; card.hidden = PC() || full || !!panel || told || !(t || (a && a.q)) || (run && phase === 'show'); if (card.hidden) return;
    if (!run) card.append(btn('\u00D7', 'wk-sx', () => { told = true; paint(); }, 'Close')); if (t) card.append(el('p', 'wk-line', one(t, 260))); if (run) return; const q = el('div', 'wk-q'); askRow(a, q, card, 2); if (q.childNodes.length) card.append(q);
  }
  const sec = (x) => el('h3', 'wk-k', x);
  function row(p, i) { const on = got.has(p.id), b = btn('', 'wk-r', () => { if (V) { V.go(p.id); V.mark(p.id); } if (!PC()) { panel = ''; paint(); } }); b.dataset.on = on ? '1' : ''; b.disabled = !on; b.append(el('i', '', on ? '\u2713' : String(i + 1)), el('span', '', one(p.label || p.id, 60))); if (p.id === stamp && running()) b.dataset.now = '1'; return b; }
  function sides() {
    const y = side.scrollTop, was = side.dataset.p, p = PC() ? panel : panel; side.replaceChildren(); side.dataset.p = p; side.hidden = !PC() && !p; if (side.hidden) return;
    if (!PC()) side.append(btn('\u00D7', 'wk-sx', () => { panel = ''; paint(); }, 'Close'));
    if (p === 'blanks') blanksForm(); else if (p === 'vs') versions(); else if (p === 'save') saves(); else {
      if (line) side.append(el('p', 'wk-line', line)); asks(); if (parts.length) { const g = el('div', 'wk-rows'); parts.forEach((x, i) => g.append(row(x, i))); side.append(sec(running() ? 'The parts' : 'What is in it'), g); }
      const ex = arr(T && T.plan && T.plan.extras); if (ex.length) { side.append(sec('Added without you asking')); for (const x of ex) { const q = el('p', 'wk-e'); q.append(el('b', '', one(x.what || x, 90)), x.why ? el('span', '', one(x.why, 200)) : ''); side.append(q); } }
      const cr = arr(T && T.credits).map((c) => one(typeof c === 'string' ? c : c && (c.text || c.title || c.url), 160)).filter(Boolean); if (cr.length) { side.append(sec('Sources')); for (const c of cr.slice(0, 12)) side.append(el('p', 'wk-e', c)); }
    }
    if (was === p) side.scrollTop = y;
  }
  /** the one open question with its own pick, and what he could say next: a tap says it */
  function asks() { if (running() || !T) return; const a = old && old.id === T.id ? old.ask : null, q = el('div', 'wk-q'); askRow(a, q, side, 3); if (q.childNodes.length) side.append(q); }
  function askRow(a, q, host, n) { if (a && a.q) { host.append(el('p', 'wk-line', one(a.q, 160))); for (const x of [a.pick, ...arr(a.options)].map((z) => one(z && z.label || z, 50)).filter((z, i, L) => z && L.indexOf(z) === i).slice(0, 4)) q.append(btn(x, 'wk-b' + (x === one(a.pick, 50) ? ' on' : ''), () => tell(x))); } for (const x of follow.slice(0, n)) q.append(btn(one(x, 60), 'wk-b', () => tell(x))); }
  const tell = (x) => { panel = ''; if (old) old.ask = null; follow = []; paint(); ask(x); };
  function blanksForm() {
    const f = el('form', 'wk-form'), L = arr(T.plan && T.plan.blanks); side.append(sec('Only you know these'), el('p', 'wk-e', 'I never invent a phone number, a price or a review. Leave empty what you do not have yet.'));
    for (const b of L) { const lab = one(b.label || b.id || b, 60), l = el('label', '', lab), i = el('input'); i.type = 'text'; i.maxLength = 200; i.dataset.k = lab; i.autocomplete = 'off'; l.append(i); f.append(l); } const s = btn('Put them in', 'wk-b g', () => {}); s.type = 'submit'; f.append(s); side.append(f);
    f.addEventListener('submit', (e) => { e.preventDefault(); const t = [...f.querySelectorAll('input')].filter((i) => i.value.trim()).map((i) => `${i.dataset.k}: ${i.value.trim()}`); if (t.length) tell(`Fill in ${t.join('; ')}`); });
  }
  async function versions() {
    const e = entry(), L = arr(e && e.vs).slice().sort((a, b) => b.v - a.v); side.append(sec('Versions'));
    for (const x of L.length ? L : [{ v: (T && T.v) || 1 }]) { const b = btn('', 'wk-r', async () => { const t = await Promise.resolve(maker.open(T.id, x.v)).catch(() => null); if (!t) { note('That version did not open.'); return; } T = { ...t, v: x.v }; load(T); note(`Version ${x.v}. What you say next changes this one.`); if (!PC()) panel = ''; paint(); }); b.dataset.on = x.v === (T && T.v) ? '1' : ''; b.append(el('i', '', String(x.v)), el('span', '', one(x.what || x.note || (x.v === 1 ? 'The first one' : 'Changed'), 70)), el('small', '', x.at ? when(x.at) : '')); side.append(b); }
  }
  async function undo() { const t = await Promise.resolve(maker.undo(T.id)).catch(() => null); const x = t && (t.thing || t); if (!x || !x.sections) { note('There is nothing before this one.'); return; } T = x; load(T); note(`Back to version ${T.v || 1}.`); paint(); }
  const files = () => { try { return arr(maker.files && maker.files(T)); } catch (e) { return []; } };
  function save() { const F = files(); if (F.length === 1) { saveAs(F[0]); return; } panel = panel === 'save' ? '' : 'save'; paint(); }
  async function saveAs(f) { let r = null; try { r = await maker.save(T.id, f && f.id); } catch (e) { /* said below */ } const t = one(r && r.text, 200); note(t || (r && r.ok !== false ? 'Saved.' : 'It did not save here. Tap Save again and choose Copy the code.'), 8000); if (r && r.copy) copy(String(r.copy)); if (panel === 'save') { panel = ''; paint(); } }
  function saves() { side.append(sec('Save it as')); const q = el('div', 'wk-q'); for (const f of files()) q.append(btn(one(f.label || f.id, 40), 'wk-b g', () => saveAs(f))); q.append(btn('Copy the code', 'wk-b', async () => { if (await copy(asPage(T))) note('The whole page is copied.'); })); side.append(q); }
  async function online() { if (!maker.online) { note('That part is not here yet.'); return; } note('One moment, I am putting the order together.'); const r = await Promise.resolve(maker.online(T.id)).catch(() => null); note(one(r && r.text, 300) || 'It was not sent.', 9000); }
  function stop() { const j = job; if (j && j.stop) try { j.stop(); } catch (e) { /* it ended */ } stepT = 'Stopping'; paint(); }

  /* ------------------------------------------------------------------ pointing: "this part here" */
  function point(on) { if (!on) { spot = null; if (V) V.pick(false); chip(); paint(); return; } spot = { id: '', label: '' }; if (V) V.pick(true); panel = ''; note('Tap the part you mean, then say what should change.'); paint(); }
  function pointed(id) { const p = parts.find((x) => x.id === id); if (!p || !spot) return; spot = { id, label: one(p.label || id, 40) }; V.pick(false); V.mark(id); chip(); paint(); }
  function chip() { let c = D.getElementById('wkchip'); if (!spot || !spot.id) { if (c) c.remove(); return; } if (!c) { c = btn('', 'wk-chip', () => point(false)); c.id = 'wkchip'; box.append(c); } c.textContent = `About "${spot.label}"  \u00D7`; c.setAttribute('aria-label', `Only about ${spot.label}. Tap to let go`); }

  /* ------------------------------------------------------------------ the thing on the stage */
  function load(t) { build(); parts = t.plan && arr(t.plan.parts).length ? arr(t.plan.parts).filter((p) => arr(t.sections).some((s) => s.id === p.id)) : arr(t.sections).map((s) => ({ id: s.id, label: s.label })); got = new Set(arr(t.sections).filter((s) => s.html).map((s) => s.id)); of = parts.length; V.start(t); hold.dataset.dead = ''; }
  function show() { if (!T && !job) return false; fresh = false; open = true; box.hidden = false; go(phase || (T && got.size ? 'show' : 'scene')); paint(); if (V) V.fit(); return true; }
  function close() { if (!open) return; big(false); point(false); open = false; panel = ''; box.hidden = true; room.work(''); paint(); if (!running() && V) { V.kill(); V = null; T = null; if (scene) { scene.destroy(); scene = null; } phase = ''; paint(); } remember(); }
  const remember = () => { try { if (open && T) sessionStorage.setItem('jwork.open', JSON.stringify({ id: T.id, t: Date.now() })); else sessionStorage.removeItem('jwork.open'); } catch (e) { /* this visit only */ } };
  async function openIt(x) { let t = x && typeof x === 'object' ? x : null; if (!t) t = await Promise.resolve(maker.open(x)).catch(() => null); if (!t || !arr(t.sections).length) { note('That one did not open.'); return false; } if (job && !running()) job = null; if (job && job.thing && job.thing.id !== t.id) job = null; if (scene) { scene.destroy(); scene = null; } T = t; line = one(t.plan && t.plan.assumed, 400); old = null; follow = []; panel = ''; spot = null; size = ''; phase = 'show'; if (V) { V.kill(); V = null; } load(t); show(); remember(); cover(t); return true; }
  function start(j, text) {                                                 // a new thing: the core in the middle, the plan comes out of it
    if (V) { V.kill(); V = null; } T = null; job = j; line = one(j.said, 400); told = false; follow = []; old = null; got = new Set(); parts = []; of = 0; stepT = ''; stamp = ''; size = ''; panel = ''; spot = null; phase = 'scene'; chip(); void text; if (scene) scene.destroy(); scene = mount(air, { sound: chime, from: core, still: quiet() }); show(); scene.start({ title: one(j.title, 60), kind: j.kind, parts: [] });
  }
  function reveal(css) {                                                    // the first words are there: the plates lie down and the page stands in their place
    if (phase === 'show') return; build(); V.start(null); if (css) V.css(css); V.order(parts.map((p) => p.id)); go('show'); const s = scene; if (s && s.on) { const r = hold.getBoundingClientRect(); hold.style.opacity = '0'; Promise.resolve(s.done(r.width ? hold : null)).catch(() => {}).then(() => { hold.style.opacity = ''; }); setTimeout(() => { hold.style.opacity = ''; }, 1600); } scene = null;
  }
  function fly(label) {                                                     // a finished part leaves the core and lands in the page
    if (!open || full || phase !== 'show' || quiet() || D.hidden) return; const a = core(), r = stage.getBoundingClientRect(), e = el('div', 'wk-fly', label); air.append(e); const w = e.offsetWidth, x1 = r.width / 2 - w / 2, y1 = r.height * .62; e.animate([{ transform: `translate3d(${a.x - w / 2}px,${a.y - 20}px,0) scale(.3)`, opacity: 0 }, { opacity: 1, offset: .25 }, { transform: `translate3d(${x1}px,${y1}px,0) scale(1)`, opacity: 1, offset: .8 }, { transform: `translate3d(${x1}px,${y1 + 14}px,0) scale(1.06)`, opacity: 0 }], { duration: 760, easing: 'cubic-bezier(.3,.7,.2,1)' }).finished.then(() => e.remove(), () => e.remove()); setTimeout(() => e.remove(), 1500);
  }
  /* the small cover on the shelf: the page's own colours and its headline, read from the real page */
  const covers = () => { try { return JSON.parse(store.get('jwork.covers') || '{}'); } catch (e) { return {}; } };
  async function cover(t) { const C = covers(), k = t.v || 1; if (C[t.id] && C[t.id].v === k) return C[t.id]; const r = (await measure(t, [390]))[0]; if (!r) return null; const x = { v: k, bg: colour(r.look.bg), ink: colour(r.look.headInk), head: one(r.look.head, 60), face: r.look.face.replace(/[^\w ,"'-]/g, '').slice(0, 100), accent: colour(r.look.accent), at: Date.now() }, N = covers(); N[t.id] = x; const keep = Object.entries(N).sort((a, b) => (b[1].at || 0) - (a[1].at || 0)).slice(0, 60); store.set('jwork.covers', JSON.stringify(Object.fromEntries(keep))); return x; }
  function dress(c, x, e) { if (!x || !x.bg) return; c.style.background = x.bg; c.replaceChildren(); const h = el('b', '', x.head || e.title); h.style.color = x.ink || ''; h.style.fontFamily = x.face || ''; const i = el('i'); i.style.background = x.accent || x.ink || ''; c.append(h, i); }

  /* ------------------------------------------------------------------ the maker speaks */
  const mine = (e) => !!(e.job && job && e.job.id === job.id);
  function on(e) {
    if (!e || !e.type) return; if (e.type === 'start' && e.job && e.job.do === 'make' && (!job || job.id !== e.job.id) && !running()) { start(e.job); return; } if (e.type === 'shelf') { paint(); return; } if (!mine(e)) return; const t = e.thing && arr(e.thing.sections) ? e.thing : null;
    if (e.type === 'step') { stepT = one(e.text, 160); if (scene && scene.on) scene.step(stepT); room.step(stepT); paint(); return; }
    if (e.type === 'check') { stepT = one(e.text, 160) || (arr(e.fixed).length ? one(`Repaired: ${e.fixed[0]}`, 160) : arr(e.found).length ? one(`Found: ${e.found[0]}`, 160) : 'Looking at it on a phone and a computer'); paint(); return; }
    if (e.type === 'plan' && t) { const change = job.do === 'change' && V; T = t; parts = arr(t.plan && t.plan.parts); of = parts.length; if (!line) line = one(t.plan && t.plan.assumed, 400); if (scene && scene.on) { scene.start({ title: one(t.title, 60), kind: t.kind, parts: parts.map((p) => ({ id: p.id, label: one(p.label || p.id, 40) })) }); } if (change) { if (t.css) V.css(t.css); V.order(parts.map((p) => p.id)); } paint(); return; }
    if (e.type === 'grow') { const h = raw(e.text); if (!h) return; if (stamp !== e.id) { stamp = e.id; paint(); } pend.set(e.id, h); if (!growT) growT = setTimeout(() => { growT = 0; for (const [id, x] of pend) { const again = got.has(id); if (again) continue; if (phase !== 'show') { const cut = x.replace(/<[^>]*>/g, '').trim(); if (cut.length < 24) continue; reveal(T && T.css); } V.part({ id, html: x }, { live: true }); } pend.clear(); }, 140); return; }
    if (e.type === 'part') {
      if (t) { T = t; if (!parts.length) parts = arr(t.plan && t.plan.parts); } if (e.of) of = e.of; const id = e.id, again = got.has(id), label = one(e.label || (parts.find((p) => p.id === id) || {}).label || id, 40); pend.delete(id); if (!parts.some((p) => p.id === id)) parts.push({ id, label });
      if (scene && scene.on) scene.part(id, { label }); const html = e.html != null ? e.html : (arr(t && t.sections).find((s) => s.id === id) || {}).html; if (html) { if (phase !== 'show') reveal((e.css || (t && t.css)) || ''); else { if (e.css || (t && t.css)) V.css(e.css || t.css); if (!again) fly(label); } V.part({ id, html }, { again }); if (again || job.do === 'change') V.mark(id); } got.add(id); stamp = id; paint(); return;
    }
    if (e.type === 'done') { end(t, e.result || {}); return; }
    if (e.type === 'fail') { if (t) T = t; const words = one(e.text, 300) || 'That did not work. Say it again.', c = e.code === 'cancelled' || e.code === 'stopped'; after(); if (T && got.size) { line = c ? 'Stopped. What is there stays on your shelf.' : words; if (phase !== 'show') { reveal(T.css); load(T); } else if (V) V.settle(T); } else { note(c ? 'Stopped.' : words, 9000); close(); T = null; job = null; } paint(); if (!c) say(words); }
  }
  const after = () => { if (job && job.state === 'run') { const j = job; job = { id: j.id, do: j.do, kind: j.kind, title: j.title, state: 'done', calls: j.calls, max: j.max }; } stepT = ''; clearTimeout(growT); growT = 0; pend.clear(); };
  function end(t, r) {
    after(); if (t && arr(t.sections).length) { T = t; parts = arr(t.plan && t.plan.parts).length ? t.plan.parts : parts; got = new Set(arr(t.sections).filter((s) => s.html).map((s) => s.id)); of = parts.length; if (phase !== 'show') { reveal(t.css); load(t); } else { build(); V.settle(t, job && job.do !== 'change'); } cover(t); }
    line = one(r.text || (job && job.said) || line, 500); follow = arr(r.follow).filter((x) => !/^undo\b/i.test(x)); old = T ? { id: T.id, ask: r.ask || (job && job.do !== 'change' && T.plan && T.plan.ask) || null } : null; if (!open) fresh = true; stamp = ''; told = false; panel = ''; if (chime) chime('done'); paint(); remember(); say(r.say || '');
  }
  /** the letters of a part while it is written. A writer may answer in JSON: then the page is the string behind "html" */
  function raw(x) { let t = String(x || ''); const j = /"html"\s*:\s*"/.exec(t); if (j) { t = t.slice(j.index + j[0].length); const z = /(?:^|[^\\])"/.exec(t); if (z) t = t.slice(0, z.index + 1); t = t.replace(/\\u([0-9a-f]{4})/gi, (_, h) => String.fromCharCode(parseInt(h, 16))).replace(/\\n/g, '\n').replace(/\\t/g, ' ').replace(/\\(["\\/])/g, '$1').replace(/\\$/, ''); } const a = t.search(/<[a-z]/i); return a < 0 ? '' : t.slice(a).replace(/\n?```[\s\S]*$/, ''); }

  async function take(j, text) {                                             // every job of the maker, whoever started it
    if (!j || typeof j !== 'object' || !j.do) return; const d = j.do;
    if (d === 'make') { if (!job || job.id !== j.id) { if (running()) note(`I make that one after your ${word()}.`); else start(j, text); } waitFor(j); return; }
    if (d === 'change' || d === 'redo' || d === 'undo') { const id = (j.thing && j.thing.id) || (T && T.id); if (!T || (id && T.id !== id)) { const t = j.thing || (id && await Promise.resolve(maker.open(id)).catch(() => null)); if (t) await openIt(t); } job = j; stamp = ''; if (j.said) line = one(j.said, 400); if (!open) show(); panel = PC() ? '' : panel; if (spot) { point(false); } paint(); waitFor(j); return; }
    if (d === 'shelf') { shelf(); return; } if (d === 'save') { const t = j.thing; if (t && (!T || T.id !== t.id)) await openIt(t); if (T) { show(); panel = 'save'; paint(); } return; }
    if (d === 'open') { const r = j.thing ? { thing: j.thing } : await Promise.resolve(j.done).catch(() => null); if (r && r.thing) openIt(r.thing); return; }
    if (d === 'stop') { stepT = 'Stopping'; paint(); }
  }
  function waitFor(j) { Promise.resolve(j.done).then((r) => { if (!r || !job || job.id !== j.id) return; if (running() || (r.thing && T && r.thing !== T && (r.thing.v || 0) !== (T.v || 0))) end(r.thing, r); else paint(); }, () => {}); }
  let shelf = () => {};

  /* ------------------------------------------------------------------ words meant for the screen */
  function own(text) {
    const t = String(text || '').toLowerCase().replace(/^(?:hey |ok |okay )?jarvis,? /, '').replace(/[.!?]+$/, '').replace(/\bplease\b/g, '').replace(/\s+/g, ' ').trim(); if (/^(?:(?:show|open|see)(?: me)? )?(?:my shelf|the shelf|(?:all |everything |the things |things |what )(?:the things |things )?(?:that )?(?:i|you|we)(?: have|'ve)? (?:made|built|created)(?: so far| for me)?|my (?:made things|creations))$/.test(t)) { shelf(); return 'Here is everything you made.'; }
    if (!open) return ''; if (/^(?:(?:go|make it|put it|show it|open it|show me|show)(?: (?:in|on|to|it))? )?(?:the )?full ?screen$/.test(t) && T && phase === 'show') { big(true); return ' '; } if (/^(?:(?:leave|exit|close|end|stop|no|out of)(?: the)? full ?screen|smaller window|make it small again)$/.test(t)) { big(false); return ' '; }
    const v = /^(?:(?:show|see|view|look at|open)?(?: me)?(?: it| that| this)?(?: how it looks)?(?: in| on| as)?(?: a| the| my)? ?)?(phone|mobile|iphone|computer|desktop|laptop)(?: view| version| size| screen| mode)?$/.exec(t); if (v && T && paged()) { look(/phone|mobile/.test(v[1]) ? 'phone' : 'computer'); return ' '; }
    if (/^(?:close|hide|put away|leave|exit)(?: it| this| that| the (?:workshop|page|site|website|preview|window|document|deck|game))?$|^(?:go )?back(?: to (?:jarvis|you|home))?$|^go home$/.test(t)) { if (full) big(false); close(); return ' '; } if (/^(?:show (?:me )?)?(?:the |all |my )?versions$/.test(t) && T) { panel = 'vs'; paint(); return ' '; }
    if (/^(?:scroll |go )?(?:to the )?(?:top|start|beginning)(?: of (?:the page|it))?$/.test(t) && V) { V.go('\u0000'); return ' '; } const g = /^(?:go to|scroll to|show me|show|jump to|where is) (?:the )?(.{3,40}?)(?: part| section)?$/.exec(t); if (g && V && T) { const p = parts.find((x) => one(x.label, 60).toLowerCase() === g[1] || x.id === g[1]); if (p && got.has(p.id)) { V.go(p.id); V.mark(p.id); return ' '; } }
    if (/^(?:stop|stop it|stop that|cancel|cancel it|stop making (?:it|that|this))$/.test(t) && running()) { stop(); return 'Stopping. What is there stays.'; } return '';
  }
  const wrapText = (t) => { if (!open || !spot || !spot.id) return t; const l = spot.label; point(false); return `In the "${l}" part: ${t}`; };

  /* ------------------------------------------------------------------ everything he made, inside the sheet "Made" */
  function tiles(b, shut) {
    const L = list(), C = covers(); if (!L.length) { b.append(el('p', '', 'Nothing yet. Say "make me a website for a bakery", "write a business plan for a coffee cart" or "build me a game", and it stands here, on every device.')); const q = el('div', 'fw'); for (const x of ['Make me a website for a bakery', 'Write a business plan for a coffee cart', 'Build me a game']) q.append(btn(x, 'fb', () => { shut(); ask(x); })); b.append(q); return; }
    const G = el('div', 'wk-g'); b.append(G); const late = [];
    for (const e of L) { const t = el('div', 'wk-tile'), a = btn('', 'wk-o', async () => { shut(); openIt(e.id); }, `Open ${one(e.title, 60)}`), c = el('span', 'wk-cov', word(e)); dress(c, C[e.id], e); if (!C[e.id] || C[e.id].v !== (e.v || 1)) late.push([e, c]); const w = el('span', 'wk-w'); w.append(el('b', '', one(e.title, 60) || word(e)), el('small', '', [word(e), (e.v || 1) > 1 ? `version ${e.v}` : '', e.at ? when(e.at) : '', e.state === 'part' ? 'not finished' : ''].filter(Boolean).join(' \u00B7 '))); a.append(c, w); t.append(a); if (maker.remove) t.append(btn('Delete', 'wk-del', async () => { const y = await confirm({ title: 'Delete this?', text: `${one(e.title, 80)}\n\nAll its versions go too.`, yes: 'Delete', no: 'Keep it' }); if (y !== false) { await maker.remove(e.id); if (T && T.id === e.id) { close(); T = null; } } shelf(); }, `Delete ${one(e.title, 60)}`)); G.append(t); }
    (async () => { for (const [e, c] of late.slice(0, 8)) { if (!c.isConnected) return; const t = await Promise.resolve(maker.open(e.id)).catch(() => null); if (t && c.isConnected) { const x = await cover(t); if (c.isConnected) dress(c, x, e); } } })();
  }
  addEventListener('keydown', (e) => { if (e.key !== 'Escape' || !open || R.hasAttribute('data-sheet')) return; if (full) { e.stopImmediatePropagation(); big(false); } else if (panel) { e.stopImmediatePropagation(); panel = ''; paint(); } else if (spot) { e.stopImmediatePropagation(); point(false); } }, true);
  addEventListener('resize', () => { if (V) V.fit(); });
  return {
    job: take, on, open: openIt, close, show, tiles, own, wrap: wrapText, big, look, note: (t) => { line = one(t, 500); paint(); }, set shelf(f) { shelf = f; }, get shelf() { return shelf; },
    get current() { return open && T ? T.id : ''; }, get isOpen() { return open; }, get busy() { return running(); }, get thing() { return T; }, get view() { return V; }, get phase() { return phase; }, get full() { return full; },
    async back() { let d = null; try { d = JSON.parse(sessionStorage.getItem('jwork.open') || 'null'); } catch (e) { /* none */ } if (d && d.id && Date.now() - d.t < 36e5 && !open && !job) { if (maker.ready) await maker.ready; if (list().some((x) => x.id === d.id) && !open && !job) openIt(d.id); } },
  };
}
/** the whole page as one text, as he would save it */
export function asPage(t) { const e = (s) => String(s || '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); return `<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>${e(t.title)}</title>\n<style>\n*,::before,::after{box-sizing:border-box}body{margin:0}img,svg,video,canvas{max-width:100%}button,input,select,textarea{font:inherit}\n${t.css || ''}\n</style>\n</head>\n<body>\n${arr(t.sections).map((s) => s.html || '').join('\n')}\n</body>\n</html>\n`; }
