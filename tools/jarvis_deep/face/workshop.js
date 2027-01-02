/* THE WORKSHOP (Claude-app JARVIS, 2027-01-02): what he asked for, standing on the screen while it is made, and everything he made before.
 *   const work = createWorkshop({ maker, room, voice, ask(text), note(text), confirm, copy, busy(), store, mount })       mount = the build scene (face/scene.js or the site's own)
 *   work.job(job, text)    a job of the maker began (make/SEAM.md): the screen follows it by itself      work.on(event)    one event of maker.on
 *   work.open(thing | id)  work.close()  work.tiles(box)  = the shelf inside a sheet       work.own(text) -> true when the words were meant for this screen ("full screen", "phone view", "close it")
 *   work.wrap(text)        his next words, with the part he pointed at in front             work.current / work.busy
 * Every line here comes from a real event; nothing counts by a clock. Words of Claude and of a made thing go in as text. The thing itself lives in the closed frame of ../make/view.js. */
import { POLICY } from '../make/page.js';
import { createView, measure } from '../make/view.js';

const D = document, W = window, R = D.documentElement, arr = (x) => (Array.isArray(x) ? x : []), PC = () => R.dataset.oct === '1';
const el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const btn = (x, c, f, label) => { const b = el('button', c, x); b.type = 'button'; if (label) b.setAttribute('aria-label', label); b.addEventListener('click', f); return b; };
const ico = (b, d) => { const N = 'http://www.w3.org/2000/svg', s = D.createElementNS(N, 'svg'), p = D.createElementNS(N, 'path'); for (const [k, v] of [['viewBox', '0 0 24 24'], ['width', 22], ['height', 22], ['fill', 'none'], ['stroke', 'currentColor'], ['stroke-width', 1.8], ['stroke-linecap', 'round'], ['stroke-linejoin', 'round'], ['aria-hidden', 'true']]) s.setAttribute(k, v); p.setAttribute('d', d); s.append(p); b.prepend(s); return b; };
const I = { back: 'm15 5-7 7 7 7', phone: 'M8 3h8a1.500 1.500 0 0 1 1.500 1.500v15A1.500 1.500 0 0 1 16 21H8a1.500 1.500 0 0 1-1.500-1.500v-15A1.500 1.500 0 0 1 8 3zM11 18h2', computer: 'M4 5h16v11H4zM9 20h6M12 16v4', full: 'M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5', less: 'M4 9h5V4M20 9h-5V4M4 15h5v5M20 15h-5v5', shut: 'm6 6 12 12M18 6 6 18' };
export const NAMES = { site: 'website', deck: 'deck', plan: 'plan', doc: 'document', trip: 'trip', game: 'game', tool: 'app', logo: 'logo', flyer: 'flyer', sheet: 'sheet', days: 'plan', quiz: 'quiz' };
const when = (t) => { const d = new Date(t), n = new Date(); try { return d.toDateString() === n.toDateString() ? d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }) : d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); } catch (e) { return ''; } };
const colour = (c) => (/^(?:#[0-9a-f]{3,8}|(?:rgb|hsl|oklch|color|lab|lch)a?\([^()]{3,60}\))$/i.test(String(c || '')) ? c : ''), one = (s, n) => String(s == null ? '' : s).replace(/\s+/g, ' ').trim().slice(0, n);

export function createWorkshop({ maker, room, voice, ask, note, confirm, copy, busy, store, mount, chime }) {
  let T = null, job = null, V = null, scene = null, phase = '', open = false, full = false, size = '', panel = '', spot = null, line = '', follow = [], stepT = '', got = new Set(), of = 0, parts = [], waitDone = null, stamp = 0, old = null, pend = new Map(), growT = 0, fresh = false, told = false;
  const DOC = ['doc', 'plan', 'trip', 'sheet', 'days', 'quiz'], kindOf = () => (T || job || {}).kind || '', dev = () => (PC() ? (DOC.includes(kindOf()) ? 'fit' : 'computer') : 'phone'), paged = () => !!T && T.kind !== 'logo'; let slide = null, shelfAt = 0, L0 = [], laying = null, layT = 0; const high = new Map();
  /* ------------------------------------------------------------------ the furniture, once */
  const box = el('section', 'wk'), head = el('header', 'wk-h'), name = el('b', 'wk-n'), sub = el('small', 'wk-u'), seg = el('div', 'wk-seg'), stage = el('div', 'wk-v'), hold = el('div', 'wk-p'), air = el('div', 'wk-a'), side = el('div', 'wk-l'), foot = el('div', 'wk-f'), now = el('div', 'wk-s'), card = el('div', 'wk-card'), pill = btn('', 'wk-pill', () => show());
  box.id = 'work'; box.hidden = true; box.setAttribute('aria-label', 'Workshop'); now.setAttribute('role', 'status'); pill.hidden = true;
  const bBack = ico(btn('', 'wk-i', () => close(), 'Back to JARVIS'), I.back), bPhone = ico(btn('', 'wk-i', () => look('phone'), 'As on a phone'), I.phone), bWide = ico(btn('', 'wk-i', () => look('computer'), 'As on a computer'), I.computer), bFull = ico(btn('', 'wk-i', () => big(true), 'Full screen'), I.full), bLess = ico(btn('', 'wk-i wk-x', () => big(false), 'Leave full screen'), I.less);
  const ttl = el('div', 'wk-t'); ttl.append(name, sub); seg.append(bPhone, bWide); head.append(bBack, ttl, seg, bFull); stage.append(hold, air, bLess); box.append(head, side, stage, now, foot, card); D.body.append(box, pill); { const st = D.getElementById('stand'); if (st) D.body.append(st); }      // the answer stands in front of the thing, so it lives beside it

  const nBar = el('i', 'wk-bar'), nStep = el('span', 'wk-step'), nCall = el('span', 'wk-c'), set = (e, t) => { if (e.textContent !== t) e.textContent = t; }; now.append(nBar, nStep, nCall, btn('Stop', 'wk-b r', () => stop()));      // one Stop button that stays: a redrawn one would slip away under his finger

  /* ------------------------------------------------------------------ small helps */
  const list = () => L0, refresh = async () => { try { L0 = arr(await maker.list()); } catch (e) { /* as it was */ } return L0; }, entry = () => T && list().find((x) => x.id === T.id);
  /* what we know of a job, whatever shape its maker gives it: { id, do, kind, title, said, run, wait, calls, max, raw } */
  const known = (j, e = {}) => ({ id: j.id, do: j.do || (e.change ? 'change' : 'make'), kind: j.kind || e.kind || '', title: j.title || e.title || '', said: one(j.said || j.text || e.text, 500), run: true, wait: j.state === 'wait', calls: 0, max: 0, raw: j }), count = () => { const q = (job && job.raw) || {}; return { calls: job.calls || q.calls || 0, max: job.max || q.max || 0 }; };
  const running = () => !!(job && job.run), word = (t) => NAMES[(t || T || job || {}).kind] || 'thing';
  const core = () => { const r = stage.getBoundingClientRect(), s = room.spot ? room.spot() : null; return s ? { x: s.x - r.left, y: s.y - r.top, d: s.d } : { x: r.width / 2, y: r.height * .3, d: 120 }; };
  const say = (t) => { const x = one(t, 400); if (x && voice && voice.state === 'idle' && !busy() && voice.say) try { voice.say(x); } catch (e) { /* quiet here */ } };
  const quiet = () => R.dataset.motion === 'still';
  const go = (p) => { phase = p; box.dataset.phase = p; room.work(open ? (full ? 'full' : p) : ''); if (V) V.fit(); };
  function build() { if (V) return; V = createView(hold, { still: quiet(), onTap: pointed, onEsc: () => (full ? big(false) : null), onSlide: (x) => { const of = slide && slide.of; slide = x; if (!full) { if (of !== x.of || !PC()) paint(); else { sides(); tools(running(), entry()); } } }, onInputs: (v) => { if (T && maker.tune) Promise.resolve(maker.tune(T.id, v)).catch(() => {}); }, onDead: (t) => { hold.dataset.dead = t ? '1' : ''; if (t) note(t, 9000); } }); look(size || (paged() || !T ? dev() : 'fit')); }
  function look(s) { size = s; const real = s === 'fit' || (s === dev() && !PC()) || (s === 'computer' && PC() && DOC.includes(kindOf())) ? 'fit' : s; stage.dataset.size = s; bPhone.setAttribute('aria-pressed', s === 'phone' ? 'true' : 'false'); bWide.setAttribute('aria-pressed', s === 'computer' || (s === 'fit' && PC()) ? 'true' : 'false'); if (V) { V.size(real); requestAnimationFrame(() => V && V.fit()); } }
  function big(on) { if (!T || full === !!on) return; full = !!on; R.toggleAttribute('data-wfull', full); if (full) { panel = ''; point(false); } go(phase); paint(); if (V) { V.fit(); if (full) V.focus(); } }

  /* ------------------------------------------------------------------ what stands beside or under the thing */
  function paint() {
    const run = running(), e = entry(), n = got.size, all = of || parts.length; name.textContent = one((T && T.title) || (job && job.title) || `Your ${word()}`, 80); box.dataset.run = run ? '1' : '';
    sub.textContent = run ? (job.wait ? 'Waiting for its turn' : job.do === 'change' ? 'Changing it' : all ? `${Math.min(n, all)} of ${all} parts` : 'Planning') : T ? [word()[0].toUpperCase() + word().slice(1), `version ${(T && T.v) || 1}`, T.state === 'part' ? 'not finished' : ''].filter(Boolean).join(' \u00B7 ') : '';
    now.hidden = !run; if (run) { const k = count(); set(nStep, stepT || 'Starting'); set(nCall, k.calls ? (k.max ? `call ${k.calls} of ${Math.max(k.calls, k.max)}` : `call ${k.calls}`) : ''); nBar.style.setProperty('--n', all && job.do !== 'change' ? (Math.min(n, all) / all).toFixed(3) : 0); }
    sides(); tools(run, e); cards(run); const p = !open && (run || fresh); pill.hidden = !p; if (p) { pill.textContent = run ? `Making your ${word()}${all && job.do !== 'change' ? ` \u00B7 ${Math.min(n, all)} of ${all}` : ''}` : `Your ${word()} is ready`; pill.dataset.run = run ? '1' : ''; } seg.hidden = !paged() || phase !== 'show'; bFull.hidden = !T || !(phase === 'show');
  }
  function tools(run, e) {
    const F = el('div'); const B = (x, f, c, l) => { const b = btn(x, 'wk-b ' + (c || ''), f, l); F.append(b); return b; }, tog = (id, x) => { const b = B(x, () => { panel = panel === id ? '' : id; paint(); }, panel === id ? 'on' : ''); b.setAttribute('aria-expanded', panel === id ? 'true' : 'false'); };
    if (!T) { foot.hidden = true; return; } foot.hidden = false; const blanks = arr(T.plan && T.plan.blanks);
    if (slide && slide.of > 1) { F.append(btn('\u2039', 'wk-b', () => V && V.slide(-1), 'Slide before'), el('span', 'wk-no', `${slide.n + 1} of ${slide.of}`), btn('\u203A', 'wk-b', () => V && V.slide(1), 'Next slide')); if (!run) B('Present', () => big(true), 'on'); }
    if (!run) { B('Save', save, 'g'); if (blanks.length) tog('blanks', `Fill in ${blanks.length}`); } if (!PC()) tog('in', 'What is in it'); if (!run) { if (V && parts.length > 1) { const b = B('Point at a part', () => point(!spot), spot ? 'on' : ''); b.setAttribute('aria-pressed', spot ? 'true' : 'false'); } if (!run && maker.looks && T.kind !== 'game') tog('looks', 'Other looks'); const top = Math.max((e && e.v) || 1, T.v || 1, high.get(T.id) || 1); high.set(T.id, top); if ((T.v || 1) > 1) B('Undo', undo); if (top > 1) tog('vs', 'Versions'); if (T.state === 'part' && maker.resume) B('Finish it', () => maker.resume(T.id), 'on'); B('Put online', online); }
    if (F.innerHTML !== foot.innerHTML) foot.replaceChildren(...F.childNodes);
  }
  /** on a phone there is no column: what was assumed, then the one open question, stand on a card over the foot of the thing until he taps it away */
  function cards(run) {
    card.replaceChildren(); const a = !run && old && T && old.id === T.id ? old.ask : null, t = line; card.hidden = PC() || full || !!panel || told || !(t || (a && a.q)) || (run && phase === 'show'); if (card.hidden) return;
    if (!run) card.append(btn('\u00D7', 'wk-sx', () => { told = true; paint(); }, 'Close')); if (t) card.append(el('p', 'wk-line', one(t, 260))); if (run) return; const q = el('div', 'wk-q'); askRow(a, q, card, 2); if (q.childNodes.length) card.append(q);
  }
  const sec = (x) => el('h3', 'wk-k', x);
  function row(p, i) { const on = got.has(p.id), b = btn('', 'wk-r', () => { if (V) { V.go(p.id); V.mark(p.id); } if (!PC()) { panel = ''; paint(); } }); b.dataset.on = on ? '1' : ''; b.disabled = !on; b.append(el('i', '', on ? '\u2713' : String(i + 1)), el('span', '', one(p.label || p.id, 60))); if (p.id === stamp && running()) b.dataset.now = '1'; return b; }
  function sides() {
    const y = side.scrollTop, was = side.dataset.p, p = panel, key = T ? `${T.id} ${T.v} ${arr(T.plan && T.plan.blanks).length}` : ''; if (p === 'blanks' && was === p && side.dataset.k === key && side.querySelector('form')) return; side.dataset.k = key; side.replaceChildren(); side.dataset.p = p; side.hidden = !PC() && !p; if (side.hidden) return;
    if (!PC()) side.append(btn('\u00D7', 'wk-sx', () => { panel = ''; paint(); }, 'Close'));
    if (p === 'looks') looks(); else if (p === 'blanks') blanksForm(); else if (p === 'vs') versions(); else if (p === 'save') saves(); else {
      if (line) side.append(el('p', 'wk-line', line)); asks(); if (slide && slide.notes) side.append(sec('What to say here'), el('p', 'wk-e', slide.notes)); if (parts.length) { const g = el('div', 'wk-rows'); parts.forEach((x, i) => g.append(row(x, i))); side.append(sec(running() ? 'The parts' : 'What is in it'), g); }
      const ex = arr(T && T.plan && T.plan.extras); if (ex.length) { side.append(sec('Added without you asking')); for (const x of ex) { const q = el('p', 'wk-e'); q.append(el('b', '', one(x.what || x, 90)), x.why ? el('span', '', one(x.why, 200)) : ''); side.append(q); } }
      const bad = running() ? [] : arr(T && T.found).map((x) => one(x, 220)).filter(Boolean).slice(0, 6); if (bad.length) { side.append(sec('Still not right')); for (const x of bad) side.append(el('p', 'wk-e', x)); const q = el('div', 'wk-q'); q.append(btn(bad.length === 1 ? 'Fix it' : 'Fix them', 'wk-b on', () => { panel = ''; pick(`Fix this: ${bad.join('; ')}`); })); side.append(q); }
      const cr = arr(T && T.credits).map((c) => one(typeof c === 'string' ? c : c && (c.text || c.title || c.url), 160)).filter(Boolean); if (cr.length) { side.append(sec('Sources')); for (const c of cr.slice(0, 12)) side.append(el('p', 'wk-e', c)); }
    }
    if (was === p) side.scrollTop = y;
  }
  /** the one open question with its own pick, and what he could say next: a tap says it */
  function asks() { if (running() || !T) return; const a = old && old.id === T.id ? old.ask : null, q = el('div', 'wk-q'); askRow(a, q, side, 3); if (q.childNodes.length) side.append(q); }
  function askRow(a, q, host, n) {
    const had = new Set(), low = (x) => x.toLowerCase(); if (a && a.q) { host.append(el('p', 'wk-line', one(a.q, 160))); const mine = one(a.pick, 50); for (const x of [a.pick, ...arr(a.options)].map((z) => one(z && z.label || z, 50)).filter((z, k, L) => z && L.indexOf(z) === k).slice(0, 4)) { had.add(low(x)); q.append(btn(x, 'wk-b' + (x === mine ? ' on' : ''), () => (x === mine ? settled() : pick(x)))); } }
    for (const x of follow.map((z) => one(z, 60)).filter((z) => z && !had.has(low(z))).slice(0, n)) q.append(btn(x, 'wk-b', () => tell(x)));
  }
  /** he taps what stands there already: the question is answered, and that costs nothing */
  const settled = () => { old = null; told = true; paint(); };
  const pick = (x) => { const id = T && T.id; old = null; told = true; paint(); if (id && maker.change) Promise.resolve(maker.change(id, x)).catch(() => note('That did not work. Say it in your own words.')); };
  const tell = (x) => { panel = ''; if (old) old.ask = null; follow = []; paint(); ask(x); };
  function blanksForm() {
    const f = el('form', 'wk-form'), L = arr(T.plan && T.plan.blanks); side.append(sec('Only you know these'), el('p', 'wk-e', 'I never invent a phone number, a price or a review. Leave empty what you do not have yet.'));
    for (const b of L) { const lab = one(b.label || b.id || b, 60), l = el('label', '', lab), i = el('input'); i.type = 'text'; i.maxLength = 200; i.dataset.k = lab; i.dataset.id = one(b.id || lab, 60); i.autocomplete = 'off'; l.append(i); f.append(l); } const s = btn('Put them in', 'wk-b g', () => {}); s.type = 'submit'; f.append(s); side.append(f);
    f.addEventListener('submit', (e) => { e.preventDefault(); const t = [...f.querySelectorAll('input')].filter((i) => i.value.trim()).map((i) => `${i.dataset.k}: ${i.value.trim()}`); if (t.length) fill([...f.querySelectorAll('input')].filter((i) => i.value.trim()).map((i) => [i.dataset.id, i.dataset.k, i.value.trim()])); });
  }
  /** what he typed goes in by our own code, without a call; a maker that cannot do that hears it as his sentence */
  async function fill(L) { let t = null; if (maker.set) for (const [id, , value] of L) { const x = await Promise.resolve(maker.set(T.id, { blank: id, value })).catch(() => null), y = x && (x.thing && x.thing.sections ? x.thing : x); if (y && y.sections) t = y; } if (t) { panel = ''; swapTo(t, L.length === 1 ? 'It is in.' : 'They are in.'); } else tell(`Fill in ${L.map(([, k, v]) => `${k}: ${v}`).join('; ')}`); }
  /** two other dresses of the same page, without a call: a tap puts one on, and it is a version like any other */
  async function looks() {
    side.append(sec('Other looks'), el('p', 'wk-e', 'The same words in another dress. Undo brings this one back.')); const id = T.id, L = arr(await Promise.resolve(maker.looks(id)).catch(() => [])); if (panel !== 'looks' || !T || T.id !== id) return; if (!L.length) side.append(el('p', 'wk-e', 'There is only this one.'));
    L.slice(0, 6).forEach((x, i) => { const b = btn('', 'wk-r', async () => { const t = maker.wear ? await Promise.resolve(maker.wear(id, x.n != null ? x.n : i)).catch(() => null) : null, y = t && (t.thing || t); if (!y || !y.sections) { note('That look did not fit. I left it as it was.'); return; } swapTo(y, `${one(x.name, 40)}. Say "undo" for the one before.`); }); const c = el('i', 'wk-sw'); const m = /--accent\s*:\s*([^;}]+)/.exec(x.css || ''), g = /--bg\s*:\s*([^;}]+)/.exec(x.css || ''); c.style.background = colour((g && g[1].trim()) || ''); c.style.borderColor = colour((m && m[1].trim()) || ''); b.dataset.on = ''; b.append(c, el('span', '', one(x.name || `Look ${i + 1}`, 50))); side.append(b); });
  }
  function swapTo(t, words) { if (V && T && T.id === t.id && T.v === t.v && T.css === t.css && JSON.stringify(T.sections) === JSON.stringify(t.sections)) { T = t; if (!PC()) panel = ''; if (words) note(words); paint(); return; }      // it stands there already
    T = t; parts = arr(t.plan && t.plan.parts).length ? t.plan.parts : parts; build(); V.settle(t); refresh().then(paint); cover(t); line = ''; old = null; follow = []; if (!PC()) panel = ''; if (words) note(words); paint(); }
  async function versions() {
    side.append(sec('Versions')); const e = entry(), id = T.id, L = (maker.versions ? arr(await Promise.resolve(maker.versions(id)).catch(() => [])) : arr(e && e.vs)).slice().sort((a, b) => b.v - a.v); if (panel !== 'vs' || !T || T.id !== id) return;
    for (const x of L.length ? L : [{ v: (T && T.v) || 1 }]) { const b = btn('', 'wk-r', async () => { const t = await Promise.resolve(maker.open(T.id, x.v)).catch(() => null); if (!t) { note('That version did not open.'); return; } swapTo({ ...t, v: x.v }, `Version ${x.v}. What you say next changes this one.`); }); b.dataset.on = x.v === (T && T.v) ? '1' : ''; b.append(el('i', '', String(x.v)), el('span', '', one(x.note || x.what || (x.v === 1 ? 'The first one' : 'Changed'), 70)), el('small', '', x.at ? when(x.at) : '')); side.append(b); }
  }
  async function undo() { const t = await Promise.resolve(maker.undo(T.id)).catch(() => null); const x = t && (t.thing || t); if (!x || !x.sections) { note('There is nothing before this one.'); return; } swapTo(x, `Back to version ${x.v || 1}.`); }
  const files = () => { try { return arr(maker.formats ? maker.formats(T) : maker.files && maker.files(T)); } catch (e) { return []; } };
  function save() { const F = files(); if (F.length === 1) { saveAs(F[0]); return; } panel = panel === 'save' ? '' : 'save'; paint(); }
  async function saveAs(f) { let r = null; try { r = await maker.save(T.id, f && f.id); } catch (e) { /* said below */ } const t = one((r && r.text) || '', 200), good = r === true || !!(r && r.ok), cp = r && typeof r.copy === 'string' ? await copy(r.copy) : false; note(t || (cp ? 'This app gives a page no file, so I copied it. Paste it where you need it.' : good ? 'Saved.' : 'It did not save here. Tap Save again and choose Copy the code.'), 8000); if (panel === 'save') { panel = ''; paint(); } }
  function saves() { side.append(sec('Save it as')); const q = el('div', 'wk-q'); for (const f of files()) q.append(btn(one(f.label || f.id, 40), 'wk-b g', () => saveAs(f))); q.append(btn('Copy the code', 'wk-b', async () => { if (await copy(asPage(T))) note('The whole page is copied.'); })); side.append(q); }
  async function online() { if (!maker.online) { note('That part is not here yet.'); return; } const r = await Promise.resolve(maker.online(T.id)).catch(() => null); note(one(r && r.text, 300) || 'It was not sent.', 9000); }
  function stop() { const j = job && job.raw; if (j) try { if (j.stop) j.stop(); else maker.stop(job.id); } catch (e) { /* it ended */ } stepT = 'Stopping'; paint(); }

  /* ------------------------------------------------------------------ pointing: "this part here" */
  function point(on) { if (!on) { spot = null; if (V) V.pick(false); chip(); paint(); return; } spot = { id: '', label: '' }; if (V) V.pick(true); panel = ''; note('Tap the part you mean, then say what should change.'); paint(); }
  function pointed(id) { const p = parts.find((x) => x.id === id); if (!p || !spot) return; spot = { id, label: one(p.label || id, 40) }; V.pick(false); V.mark(id); chip(); paint(); }
  function chip() { let c = D.getElementById('wkchip'); if (!spot || !spot.id) { if (c) c.remove(); return; } if (!c) { c = btn('', 'wk-chip', () => point(false)); c.id = 'wkchip'; box.append(c); } c.textContent = `About "${spot.label}"  \u00D7`; c.setAttribute('aria-label', `Only about ${spot.label}. Tap to let go`); }

  /* ------------------------------------------------------------------ the thing on the stage */
  function load(t) { bare(); build(); parts = t.plan && arr(t.plan.parts).length ? arr(t.plan.parts).filter((p) => arr(t.sections).some((s) => s.id === p.id)) : arr(t.sections).map((s) => ({ id: s.id, label: s.label })); got = new Set(arr(t.sections).filter((s) => s.html).map((s) => s.id)); of = parts.length; V.start(t); hold.dataset.dead = ''; }
  function show() { if (!T && !job) return false; fresh = false; open = true; box.hidden = false; go(phase || (T && got.size ? 'show' : 'scene')); paint(); if (V) V.fit(); return true; }
  function close() { if (!open) return; bare(); big(false); point(false); open = false; panel = ''; box.hidden = true; room.work(''); paint(); if (!running() && V) { V.kill(); V = null; T = null; slide = null; if (scene) { scene.destroy(); scene = null; } phase = ''; paint(); } remember(); }
  const remember = () => { try { if (open && T) sessionStorage.setItem('jwork.open', JSON.stringify({ id: T.id, t: Date.now() })); else sessionStorage.removeItem('jwork.open'); } catch (e) { /* this visit only */ } };
  async function openIt(x) { let t = x && typeof x === 'object' ? x : null; if (!t) t = await Promise.resolve(maker.open(x)).catch(() => null); if (!t || !arr(t.sections).length) { note('That one did not open.'); return false; } if (running()) { if (T && T.id === t.id) { show(); return true; } note(`First let me finish your ${word()}, or tap Stop.`); show(); return false; } job = null; slide = null; if (scene) { scene.destroy(); scene = null; } T = t; line = one(t.plan && t.plan.assumed, 400); old = null; follow = []; panel = ''; spot = null; size = ''; phase = 'show'; if (V) { V.kill(); V = null; } load(t); show(); remember(); cover(t); return true; }
  function start(j, text) {                                                 // a new thing: the core in the middle, the plan comes out of it
    bare(); if (V) { V.kill(); V = null; } T = null; slide = null; job = j; line = one(j.said, 400); told = false; shelfAt = 0; follow = []; old = null; got = new Set(); parts = []; of = 0; stepT = ''; stamp = ''; size = ''; panel = ''; spot = null; phase = 'scene'; chip(); void text; show(); stand([]);
  }
  /** the build scene with what is planned so far. Always a fresh one: the light of the one before may still be letting go of the screen, and that would end this one too */
  function stand(L) { if (scene) scene.destroy(); scene = mount(air, { sound: chime, from: core, still: quiet(), gl: !quiet(), caption: false, stage: () => { const w = air.clientWidth, h = air.clientHeight, mw = PC() ? Math.min(w * .5, 560) : Math.min(w * .84, 420), mh = h * .8; return { x: (w - mw) / 2, y: h * (PC() ? .07 : .03), w: mw, h: mh }; } }); scene.start({ title: one((T && T.title) || (job && job.title), 60), kind: kindOf(), parts: L.map((p) => ({ id: p.id, label: one(p.label || p.id, 40) })) }); if (stepT) scene.step(stepT); }
  function reveal(css) {                                                    // the first words are there: the plates lie down and the page stands in their place
    if (phase === 'show') return; build(); V.start({ kind: (T && T.kind) || job.kind, title: T && T.title, sections: [] }); if (css) V.css(css); V.order(parts.map((p) => p.id)); go('show'); const s = scene; if (s) { if (s.on && open && parts.length) { s.part((parts.find((p) => pend.has(p.id) || got.has(p.id)) || parts[0]).id, {}); bare(); laying = s; layT = setTimeout(bare, 3000); Promise.resolve(s.done(hold)).catch(() => {}).then(() => { if (laying === s) bare(); }); } else s.destroy(); } scene = null;
  }
  /** the page stands uncovered, whatever the scene was doing: a slow machine or a second order never leaves him a black window */
  function bare() { clearTimeout(layT); const s = laying; laying = null; if (s) s.destroy(); hold.style.clipPath = ''; hold.style.opacity = ''; }
  function fly(label) {
    if (laying) return;                                                     // a finished part leaves the core and lands in the page
    if (!open || full || phase !== 'show' || quiet() || D.hidden) return; const a = core(), r = stage.getBoundingClientRect(), e = el('div', 'wk-fly', label); air.append(e); const w = e.offsetWidth, x1 = r.width / 2 - w / 2, y1 = r.height * .62; e.animate([{ transform: `translate3d(${a.x - w / 2}px,${a.y - 20}px,0) scale(.3)`, opacity: 0 }, { opacity: 1, offset: .25 }, { transform: `translate3d(${x1}px,${y1}px,0) scale(1)`, opacity: 1, offset: .8 }, { transform: `translate3d(${x1}px,${y1 + 14}px,0) scale(1.06)`, opacity: 0 }], { duration: 760, easing: 'cubic-bezier(.3,.7,.2,1)' }).finished.then(() => e.remove(), () => e.remove()); setTimeout(() => e.remove(), 1500);
  }
  /* the small cover on the shelf: the page's own colours and its headline, read from the real page */
  const covers = () => { try { return JSON.parse(store.get('jwork.covers') || '{}'); } catch (e) { return {}; } };
  async function cover(t) { const C = covers(), k = t.v || 1; if (C[t.id] && C[t.id].v === k) return C[t.id]; const r = (await measure(t, [390]))[0]; if (!r) return null; const x = { v: k, bg: colour(r.look.bg), ink: colour(r.look.headInk), head: one(r.look.head, 60), face: r.look.face.replace(/[^\w ,"'-]/g, '').slice(0, 100), accent: colour(r.look.accent), at: Date.now() }, N = covers(); N[t.id] = x; const keep = Object.entries(N).sort((a, b) => (b[1].at || 0) - (a[1].at || 0)).slice(0, 60); store.set('jwork.covers', JSON.stringify(Object.fromEntries(keep))); return x; }
  function dress(c, x, e) { if (!x || !x.bg) return; c.style.background = x.bg; c.replaceChildren(); const h = el('b', '', x.head || e.title); h.style.color = x.ink || ''; h.style.fontFamily = x.face || ''; const i = el('i'); i.style.background = x.accent || x.ink || ''; c.append(h, i); }

  /* ------------------------------------------------------------------ the maker speaks */
  const jid = (e) => (e.job && typeof e.job === 'object' ? e.job.id : e.job), mine = (e) => !!(job && jid(e) === job.id), jobs = new Map();
  /* how it stood before this order: a stopped or broken change goes back to exactly that */
  let before = null; const on1 = () => { before = T && arr(T.sections).length ? JSON.parse(JSON.stringify(T)) : null; stamp = ''; line = job.said; told = false; old = null; follow = []; };
  function on(e) {
    if (!e || !e.type) return; const J = e.job && typeof e.job === 'object' ? e.job : jobs.get(e.job) || { id: e.job }, type = e.type;
    if (type === 'shelf') { refresh().then(paint); if (!e.quiet) shelf1(e); return; } if (type === 'show') { if (e.thing) openIt(e.thing); return; } if (type === 'save') { saving(); return; } if (type === 'looks') { if (T && T.id === e.id) { show(); big(false); panel = 'looks'; paint(); } return; } if (type === 'wait') { if (e.text) note(one(e.text, 200)); return; }
    if (type === 'start' && !running() && T && (e.id || J.thing) === T.id && arr(T.sections).length && !(e.change || J.do === 'change')) { job = known(J, e); on1(); paint(); return; }      // the rest of a thing that stands here already
    if (type === 'start') { const change = !!e.change || J.do === 'change'; if (!change && !running() && !(job && job.id === J.id)) start(known(J, e)); else if (mine(e)) { job.wait = false; job.run = true; if (e.text && !line) line = one(e.text, 400); } else if (change && T && (!running() || (job.do !== 'make' && e.id === T.id))) { job = known(J, { ...e, change: true }); on1(); } paint(); return; }
    if (!mine(e)) return; if (e.calls) job.calls = e.calls; if (e.max) job.max = e.max; const S = e.thing && arr(e.thing.sections).length ? e.thing : null, t = S || (type === 'plan' && e.plan ? { id: e.id, kind: job.kind, title: e.title || job.title, v: 1, credits: [], ...(job.do === 'change' ? T : {}), plan: e.plan, css: e.css || (T && T.css) || '', sections: arr(e.plan.parts).map((p) => ({ id: p.id, label: p.label, html: (arr(T && T.id === e.id && T.sections).find((x) => x.id === p.id) || {}).html || '' })) } : null);
    if (type === 'step') { stepT = one(e.text, 160); if (scene && scene.on) scene.step(stepT); room.step(stepT); paint(); return; }
    if (type === 'check') { const F = arr(e.faults || e.found); stepT = one(e.text, 160) || (arr(e.fixed).length ? one(`Repaired: ${e.fixed[0]}`, 160) : F.length ? one(`Found: ${F[0]}`, 160) : 'Looking at it on a phone and a computer'); paint(); return; }
    if (type === 'plan' && t) { const change = job.do === 'change' && V; T = t; parts = arr(t.plan && t.plan.parts); of = parts.length; if (!line) line = one(t.plan && t.plan.assumed, 400); if (phase === 'scene') stand(parts); if (change || (phase === 'show' && V)) { if (t.css) V.css(t.css); V.order(parts.map((p) => p.id)); } paint(); return; }
    const part = e.part || { id: type === 'grow' ? e.id : e.id, label: e.label, html: e.html };
    if (type === 'grow' || (type === 'part' && e.live)) { const id = part.id, h = raw(e.text != null && type === 'grow' ? e.text : part.html); if (!h) return; if (stamp !== id) { stamp = id; paint(); } pend.set(id, h); if (!growT) growT = setTimeout(() => { growT = 0; for (const [k, x] of pend) { if (got.has(k)) continue; if (phase !== 'show') { if (x.replace(/<[^>]*>/g, '').trim().length < 24) continue; reveal(T && T.css); } V.part({ id: k, html: x }, { live: true, follow: !laying }); } pend.clear(); }, 140); return; }
    if (type === 'part') {
      if (S) T = S; const id = part.id, css = e.css || (S && S.css) || '', again = got.has(id), label = one(part.label || (parts.find((p) => p.id === id) || {}).label || id, 40), html = part.html != null ? part.html : (arr(S && S.sections).find((x) => x.id === id) || {}).html; if (id == null) return; pend.delete(id); if (!parts.length && T) parts = arr(T.plan && T.plan.parts); if (!parts.some((p) => p.id === id)) parts = parts.concat({ id, label }); if (e.of) of = e.of;
      if (T && !S && html) { T.sections = arr(T.sections); const x = T.sections.find((y) => y.id === id); if (x) x.html = html; else T.sections.push({ id, label, html }); if (css) T.css = css; }
      if (scene && scene.on) scene.part(id, { label }); if (html) { if (phase !== 'show') reveal(css || (T && T.css)); else { if (css) V.css(css); if (!again) fly(label); } V.part({ id, html }, { again, follow: !laying }); if (again || job.do === 'change') V.mark(id); } got.add(id); stamp = id; paint(); return;
    }
    if (type === 'done') { end(S || T, e.result || { text: e.text, credits: e.credits }); return; }
    if (type === 'fail') {
      if (S) T = S; else if (job.do === 'change' && before && T && before.id === T.id) { T = before; parts = arr(T.plan && T.plan.parts).length ? T.plan.parts : parts; got = new Set(arr(T.sections).filter((x) => x.html).map((x) => x.id)); } const code = e.code || (e.error && e.error.code), words = one(e.text || (e.error && e.error.text), 300) || 'That did not work. Say it again.', c = code === 'cancelled' || code === 'stopped', change = job.do === 'change'; after(); refresh();
      if (T && got.size) { line = c ? (change ? 'Stopped. It is as it was.' : 'Stopped. What is there stays on your shelf.') : words; told = false; if (phase !== 'show') { reveal(T.css); load(T); } else if (V) V.settle(T); } else { note(c ? 'Stopped.' : words, 9000); if (scene) { scene.stop(); scene = null; } T = null; job = null; close(); phase = ''; } paint(); if (!c) say(words);
    }
  }
  const after = () => { if (job) { job.run = job.wait = false; } stepT = ''; clearTimeout(growT); growT = 0; pend.clear(); };
  function end(t, r) {
    const change = job && job.do !== 'make', id = job && job.id; after(); if (t && arr(t.sections).length) { T = t; parts = arr(t.plan && t.plan.parts).length ? t.plan.parts : parts; got = new Set(arr(t.sections).filter((s) => s.html).map((s) => s.id)); of = parts.length; if (phase !== 'show') { reveal(t.css); load(t); } else { build(); V.settle(t, !change); } cover(t); }
    line = one(r.text || (change ? '' : (job && job.said) || line), 500); follow = arr(r.follow).filter((x) => !/^undo\b/i.test(x)); old = T ? { id: T.id, ask: r.ask || (!change && T.plan && T.plan.ask) || null } : null; if (!open) fresh = true; stamp = ''; told = false; panel = ''; chime('done'); refresh().then(paint); paint(); remember(); if (r.say) say(r.say); else if (id) last(id);
  }
  /** the maker's closing words: what it made, what he can say next */
  const spoke = new Set();
  async function last(id) { const j = jobs.get(id); if (!j || spoke.has(id)) return; spoke.add(id); const r = await Promise.race([Promise.resolve(j.reply || j.done).catch(() => null), new Promise((k) => setTimeout(() => k(null), 4000))]); if (!r || r.sections || !(r.text || r.say)) return; if (job && job.id === id) { if (r.text) line = one(r.text, 500); follow = arr(r.follow).filter((x) => !/^undo\b/i.test(x)); if (r.ask && T) old = { id: T.id, ask: r.ask }; paint(); } say(r.say || r.text); }
  /** the letters of a part while it is written. A writer may answer in JSON: then the page is the string behind "html" */
  function raw(x) { let t = String(x || ''); const j = /"html"\s*:\s*"/.exec(t); if (j) { t = t.slice(j.index + j[0].length); const z = /(?:^|[^\\])"/.exec(t); if (z) t = t.slice(0, z.index + 1); t = t.replace(/\\u([0-9a-f]{4})/gi, (_, h) => String.fromCharCode(parseInt(h, 16))).replace(/\\n/g, '\n').replace(/\\t/g, ' ').replace(/\\(["\\/])/g, '$1').replace(/\\$/, ''); } const a = t.search(/<[a-z]/i); return a < 0 ? '' : t.slice(a).replace(/\n?```[\s\S]*$/, ''); }

  async function take(j, text) {                                             // every job of the maker, whoever started it. His line comes back at once, the events tell the rest
    if (!j || typeof j !== 'object') return; const d = !j.do || j.do === 'resume' ? 'make' : j.do; if (j.id != null) jobs.set(j.id, j); void text;
    Promise.resolve(j.done).catch(() => {}).then(() => setTimeout(() => { if (job && job.id === j.id && job.run) { after(); paint(); } }, 60));      // over without a word of its own: never "changing it" for ever
    if (d === 'make') { if (job && job.id === j.id) { job.raw = j; if (!line) line = one(j.said || j.text, 400); paint(); } else if (!running() && !(T && T.id === j.thing && arr(T.sections).length)) start(known(j)); return; }
    if (d === 'change' && j.over) return;                                   // it was done at once, the events told it
    if (d === 'change') { const id = j.thing && typeof j.thing === 'object' ? j.thing.id : j.thing || (T && T.id); if (running() && job.id !== j.id) return; if (!T || (id && T.id !== id)) { const t = j.thing && j.thing.sections ? j.thing : id ? await Promise.resolve(maker.open(id)).catch(() => null) : null; if (t) { await openIt(t); } } if (!T) return; if (job && job.id === j.id) { job.raw = j; job.said = job.said || one(j.said || j.text, 500); } else { job = known(j); on1(); } if (spot) point(false); show(); paint(); return; }
    if (d === 'shelf') { shelf1(); return; } if (d === 'save') { saving(j); return; }
    if (d === 'undo' || d === 'redo' || d === 'show' || d === 'open') { const r = await Promise.resolve(j.done).catch(() => null), t = r && (r.sections ? r : r.thing); if (!t || !t.sections) return; if (T && T.id === t.id && V) { swapTo(t); show(); } else openIt(t); }
  }
  async function saving(j) { const t = j && j.thing; if (t && t.sections && (!T || T.id !== t.id)) await openIt(t); if (!T) return; show(); big(false); panel = 'save'; paint(); }
  function shelf1() { if (Date.now() - shelfAt < 1200) return; shelfAt = Date.now(); shelf(); }
  let shelf = () => {};

  /* ------------------------------------------------------------------ words meant for the screen */
  function own(text) {
    const t = String(text || '').toLowerCase().replace(/^(?:hey |ok |okay )?jarvis,? /, '').replace(/[.!?]+$/, '').replace(/\bplease\b/g, '').replace(/\s+/g, ' ').trim(); if (/^(?:(?:show|open|see)(?: me)? )?(?:my shelf|the shelf|(?:all |everything |the things |things |what )(?:the things |things )?(?:that )?(?:i|you|we)(?: have|'ve)? (?:made|built|created)(?: so far| for me)?|my (?:made things|creations))$/.test(t)) { shelf1(); return 'Here is everything you made.'; }
    if (!open) return ''; if (/^(?:(?:go|make it|put it|show it|open it|show me|show)(?: (?:in|on|to|it))? )?(?:the )?full ?screen$/.test(t) && T && phase === 'show') { big(true); return ' '; } if (/^(?:(?:leave|exit|close|end|stop|no|out of)(?: the)? full ?screen|smaller window|make it small again)$/.test(t)) { big(false); return ' '; }
    const v = /^(?:(?:show|see|view|look at|open)?(?: me)?(?: it| that| this)?(?: how it looks)?(?: in| on| as)?(?: a| the| my)? ?)?(phone|mobile|iphone|computer|desktop|laptop)(?: view| version| size| screen| mode)?$/.exec(t); if (v && T && paged()) { look(/phone|mobile/.test(v[1]) ? 'phone' : 'computer'); return ' '; }
    if (/^(?:close|hide|put away|leave|exit)(?: it| this| that| the (?:workshop|page|site|website|preview|window|document|deck|game))?$|^(?:go )?back(?: to (?:jarvis|you|home))?$|^go home$/.test(t)) { if (full) big(false); close(); return ' '; } if (/^(?:show (?:me )?)?(?:the |all |my )?versions$/.test(t) && T) { panel = 'vs'; paint(); return ' '; }
    if (/^(?:scroll |go )?(?:to the )?(?:top|start|beginning)(?: of (?:the page|it))?$/.test(t) && V) { V.go('\u0000'); return ' '; } const g = /^(?:go to|scroll to|show me|show|jump to|where is) (?:the )?(.{3,40}?)(?: part| section)?$/.exec(t); if (g && V && T) { const p = parts.find((x) => one(x.label, 60).toLowerCase() === g[1] || x.id === g[1]); if (p && got.has(p.id)) { V.go(p.id); V.mark(p.id); return ' '; } }
    if (/^(?:stop|stop it|stop that|cancel|cancel it|stop making (?:it|that|this))$/.test(t) && running()) { stop(); return 'Stopping. What is there stays.'; } return '';
  }
  const wrapText = (t) => { if (!open || !spot || !spot.id) return t; const l = spot.label; point(false); return `In the "${l}" part: ${t}`; };

  /* ------------------------------------------------------------------ everything he made, inside the sheet "Made" */
  async function tiles(b, shut) {
    const L = await refresh(),  C = covers(); if (!L.length) { b.append(el('p', '', 'Nothing yet. Say "make me a website for a bakery", "write a business plan for a coffee cart" or "build me a game", and it stands here, on every device.')); const q = el('div', 'fw'); for (const x of ['Make me a website for a bakery', 'Write a business plan for a coffee cart', 'Build me a game']) q.append(btn(x, 'fb', () => { shut(); ask(x); })); b.append(q); return; }
    const G = el('div', 'wk-g'); b.append(G); const late = [];
    for (const e of L) { const t = el('div', 'wk-tile'), a = btn('', 'wk-o', async () => { shut(); openIt(e.id); }, `Open ${one(e.title, 60)}`), c = el('span', 'wk-cov', word(e)); dress(c, C[e.id], e); if (!C[e.id] || C[e.id].v !== (e.v || 1)) late.push([e, c]); const w = el('span', 'wk-w'); w.append(el('b', '', one(e.title, 60) || word(e)), el('small', '', [word(e), (e.v || 1) > 1 ? `version ${e.v}` : '', e.at ? when(e.at) : '', e.state === 'part' ? 'not finished' : ''].filter(Boolean).join(' \u00B7 '))); a.append(c, w); t.append(a); if (maker.remove) t.append(btn('Delete', 'wk-del', async () => { const y = await confirm({ title: 'Delete this?', text: `${one(e.title, 80)}\n\nAll its versions go too.`, yes: 'Delete', no: 'Keep it' }); if (y !== false) { await maker.remove(e.id); if (T && T.id === e.id) { close(); T = null; } await refresh(); } shelf(); }, `Delete ${one(e.title, 60)}`)); G.append(t); }
    (async () => { for (const [e, c] of late.slice(0, 8)) { if (!c.isConnected) return; const t = await Promise.resolve(maker.open(e.id)).catch(() => null); if (t && c.isConnected) { const x = await cover(t); if (c.isConnected) dress(c, x, e); } } })();
  }
  addEventListener('keydown', (e) => { if (e.key !== 'Escape' || !open || R.hasAttribute('data-sheet')) return; if (full) { e.stopImmediatePropagation(); big(false); } else if (panel) { e.stopImmediatePropagation(); panel = ''; paint(); } else if (spot) { e.stopImmediatePropagation(); point(false); } }, true);
  addEventListener('resize', () => { if (V) V.fit(); });
  return {
    job: take, on, open: openIt, close, show, tiles, own, wrap: wrapText, big, look, note: (t) => { line = one(t, 500); told = false; paint(); }, set shelf(f) { shelf = f; }, get shelf() { return shelf; },
    get current() { return open && T ? T.id : ''; }, get isOpen() { return open; }, get busy() { return running(); }, get thing() { return T; }, get view() { return V; }, get phase() { return phase; }, get full() { return full; },
    async back() { let d = null; try { d = JSON.parse(sessionStorage.getItem('jwork.open') || 'null'); } catch (e) { /* none */ } if (d && d.id && Date.now() - d.t < 36e5 && !open && !job) { if (maker.ready) await maker.ready; await refresh(); if (list().some((x) => x.id === d.id) && !open && !job) openIt(d.id); } },
  };
}
/** the whole page as one text, as he would save it */
export function asPage(t) { const e = (s) => String(s || '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); return `<!doctype html>\n<html lang="en">\n<head>\n${POLICY}\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>${e(t.title)}</title>\n<style>\n*,::before,::after{box-sizing:border-box}body{margin:0}img,svg,video,canvas{max-width:100%}button,input,select,textarea{font:inherit}\n${t.css || ''}\n</style>\n</head>\n<body>\n${arr(t.sections).map((s) => s.html || '').join('\n')}\n</body>\n</html>\n`; }
