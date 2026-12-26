/* FILM STUDIO (agency/kit/film). What you see is what is saved: the words are drawn by the same function as the file. */
import { createFilm, createPainter, loadScene, SCENES } from './film.js?v=1';
import { TRADES } from './trades.js?v=1';
import { SHAPES, REEL, clip, reel, reelClip, still, hand, drawWords, canClip } from './export.js?v=1';
import { pack, snippet } from './pack.js?v=1';
const $ = id => document.getElementById(id), KEY = 'olympus.agency.film', el = (t, p = {}, ...k) => { const e = Object.assign(document.createElement(t), p); e.append(...k); return e; };
let S = { trade: 'plumber', cut: 0, shape: 'reel', kind: 'loop', reach: '', color: '', name: '', head: null, line: null, bare: false }; try { S = { ...S, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; } catch (e) { /* first visit */ }
const ask = new URLSearchParams(location.search); if (TRADES[ask.get('trade')]) S = { ...S, trade: ask.get('trade'), cut: 0, head: null, line: null }; if (!TRADES[S.trade]) S.trade = 'plumber'; if (!SHAPES[S.shape]) S.shape = 'reel'; if (!(S.cut >= 0 && S.cut < 8)) S.cut = 0;
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* storage blocked: still works */ } };
const T = () => TRADES[S.trade], own = c => ({ ...c, color: S.color || null }), C = () => own(T().cuts[S.cut]), words = () => S.bare ? null : { name: S.name, head: S.head ?? T().head[0], line: S.line ?? T().line };
const say = (t, bad) => { $('say').textContent = t; $('say').classList.toggle('bad', !!bad); };
let film = null, busy = null, typing = 0;

/* ---- the stage ---- */
const CLAIM = /\b(best|no\.? ?1|guarante\w*|licen[sc]ed|insured|certified|award\w*|cheapest|lowest|free|same.day|24\/7|\d+ ?(%|percent|years?|stars?|minutes?|hours?))|#1|\$\d/i;   /* a promise the shop has to be able to keep */
function claims() { const w = words() || {}, m = CLAIM.exec([w.name, w.head, w.line].join(' ')); $('claim').hidden = !m; if (m) $('claim').textContent = `"${m[0]}" is a promise. Use it only if the shop can show it is true.`; }
function paintWords() { const c = $('words'), r = c.getBoundingClientRect(), d = Math.min(3, devicePixelRatio || 1); c.width = Math.round(r.width * d); c.height = Math.round(r.height * d); const x = c.getContext('2d'); x.clearRect(0, 0, c.width, c.height); drawWords(x, c.width, c.height, words()); }
const opts = () => { const c = C(), w = words(); return { scene: c.scene, look: c.look, zoom: c.zoom, x: c.x, y: c.y, color: c.color, calm: !!(w && (w.head || w.name)) }; };
/* the reel: this cut and the next two that look different, one headline each */
const trio = () => { const t = T().cuts, out = [S.cut]; for (let k = 1; out.length < 3 && k < 8; k++) { const i = (S.cut + k) % 8; if (!out.some(o => t[o].scene === t[i].scene)) out.push(i); } return out.map(i => own(t[i])); };
const heads = () => { const h = S.head ?? T().head[0]; return [h, ...T().head.filter(x => x !== h)].slice(0, 3); }, card = () => ({ name: S.name, cta: T().cta, reach: S.reach });
const RM = matchMedia('(prefers-reduced-motion: reduce)'); let R = null, rt = 0, rl = 0, rr = 0, rgen = 0, rwant = true, rlow = 1;
function reelOff() { rgen++; cancelAnimationFrame(rr); rr = 0; if (R) R.end(); R = null; }
async function reelOn(keepTime) {
  reelOff(); const me = rgen, cv = $('reel'), b = cv.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1) * rlow; cv.width = Math.round(b.width * d); cv.height = Math.round(b.height * d); const cx = cv.getContext('2d', { alpha: false }), r = await reel(trio(), heads(), card(), cv.width, cv.height); if (me !== rgen) return r.end(); R = r; if (!keepTime) rt = 0; rl = 0; if (RM.matches) rt = 1.8; r.draw(cx, rt); let slow = 0;
  const tick = now => { if (me !== rgen) return; const dt = rl ? Math.min(100, now - rl) : 0; rl = now; if (rwant && !busy && !document.hidden) { rt = (rt + dt / 1000) % REEL; r.draw(cx, rt); slow = dt > 24 ? slow + 1 : Math.max(0, slow - .3); if (slow > 14 && rlow > .4) { rlow *= .75; reelOn(true); return; } } rr = requestAnimationFrame(tick); }; if (!RM.matches) rr = requestAnimationFrame(tick);
}
async function show() {
  const sh = SHAPES[S.shape]; $('stage').style.setProperty('--r', sh.w / sh.h); $('stage').style.setProperty('--mh', S.shape === 'reel' ? '64svh' : '56svh');
  const c = C(), s = await loadScene(c.scene); $('cutname').textContent = c.title; $('cutinfo').textContent = `${s.loop} second loop`; $('colornote').textContent = s.tint ? 'Shown on the film above.' : 'This film keeps its own color. Others in the row use it.'; $('film').setAttribute('aria-label', c.title);
  paintWords(); claims(); [...$('strip').children].forEach((b, i) => b.setAttribute('aria-selected', i === S.cut));
  const isReel = S.kind === 'reel'; $('reel').hidden = !isReel; $('film').hidden = $('words').hidden = isReel; $('desk').dataset.kind = S.kind; document.querySelector(`#kind [value=${isReel ? 'reel' : 'loop'}]`).checked = true;
  if (isReel) { $('cutname').textContent = 'Three shots and a last card'; $('cutinfo').textContent = '15 seconds'; if (film) film.pause(); $('stage').classList.add('ready'); keep(); try { await reelOn(); } catch (e) { say(e.message, true); } links(); return; } reelOff();
  if (film) await film.set(opts()); else { film = await createFilm($('film'), opts()); if (!film) { $('off').hidden = false; $('off').textContent = 'This browser cannot draw films. Open this page in Safari or Chrome.'; $('save').disabled = $('stillb').disabled = true; $('play').hidden = true; return; } film.ready.then(() => $('stage').classList.add('ready')); window.__film = film; }
  if (!$('stage').classList.contains('paused')) film.play(); links();
}
function links() { const c = C(); const q = new URLSearchParams({ trade: S.trade, cut: S.cut }); if (S.name) q.set('name', S.name); if (S.color) q.set('color', S.color); if (S.head) q.set('head', S.head); if (S.line) q.set('line', S.line); $('show').href = 'hero.html?' + q;
  $('packinfo').textContent = `The film for ${c.title.toLowerCase()} is film-${c.scene}.js.`; keep();
}

/* ---- the strip: every cut drawn once, one at a time, so the live film never waits ---- */
let thumbP = null, run = 0; const TW = 152, TH = 192, shots = new Map();
async function strip() {
  const me = ++run, box = $('strip'); box.replaceChildren(...T().cuts.map((c, i) => { const cv = el('canvas', { width: TW, height: TH }), b = el('button', { type: 'button', onclick: () => { S.cut = i; show(); b.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' }); } }, cv); b.setAttribute('role', 'option'); b.setAttribute('aria-label', c.title); b.title = c.title; return b; })); if (box.dataset.t !== S.trade) box.scrollLeft = 0; box.dataset.t = S.trade; [...box.children].forEach((b, i) => b.setAttribute('aria-selected', i === S.cut));
  for (const [i, c] of T().cuts.entries()) { const s = await loadScene(c.scene); const k = [c.scene, c.look, c.zoom, c.x, c.y, s.tint ? S.color : ''].join(); if (!shots.has(k)) { if (!thumbP) { const g = el('canvas', { width: TW, height: TH }); thumbP = createPainter(g); if (!thumbP) return; } await new Promise(r => setTimeout(r, 24)); if (me !== run) return; thumbP.draw(s, s.looks[c.look], s.still, { samples: 4, zoom: c.zoom, x: c.x, y: c.y, color: S.color }); const o = el('canvas', { width: TW, height: TH }); o.getContext('2d').drawImage(thumbP.canvas, 0, 0); shots.set(k, o); }
    if (me !== run) return; box.children[i].firstChild.getContext('2d').drawImage(shots.get(k), 0, 0); }
}

/* ---- trade, shape, words ---- */
$('trades').append(...Object.entries(TRADES).map(([id, t]) => el('button', { type: 'button', textContent: t.name, id: 't-' + id, onclick: () => pickTrade(id) })));
function pickTrade(id, first) { if (!first) S = { ...S, trade: id, cut: 0, head: null, line: null }; for (const b of $('trades').children) b.setAttribute('aria-current', b.id === 't-' + id); $('t-' + id).scrollIntoView({ block: 'nearest', inline: 'center', behavior: first ? 'auto' : 'smooth' }); form(); show(); strip(); say(''); }
function form() { $('name').value = S.name; $('head').value = S.head ?? T().head[0]; $('line').value = S.line ?? T().line; $('reach').value = S.reach; $('color').value = S.color || '#1f5fae'; $('nocolor').hidden = !S.color; $('nowords').textContent = S.bare ? 'Put the words back' : 'No words, just the film'; $('ideas').replaceChildren(...T().head.filter(h => h !== (S.head ?? T().head[0])).map(h => el('button', { type: 'button', textContent: h, onclick: () => { S.head = h; S.bare = false; form(); show(); } }))); }
for (const k of ['name', 'head', 'line', 'reach']) $(k).addEventListener('input', () => { S[k] = $(k).value; S.bare = false; $('nowords').textContent = 'No words, just the film'; clearTimeout(typing); typing = setTimeout(show, S.kind === 'reel' ? 450 : 0); });
$('color').addEventListener('input', () => { S.color = $('color').value; $('nocolor').hidden = false; clearTimeout(typing); typing = setTimeout(() => { show(); strip(); }, 60); }); $('nocolor').onclick = () => { S.color = ''; form(); show(); strip(); };
$('nowords').onclick = () => { S.bare = !S.bare; form(); show(); };
$('shapes').append(...Object.entries(SHAPES).map(([id, s]) => { const k = 26 / Math.max(s.w, s.h), i = el('i'); i.style.cssText = `width:${Math.round(s.w * k)}px;height:${Math.round(s.h * k)}px`; const r = el('input', { type: 'radio', name: 'shape', value: id, checked: id === S.shape, onchange: () => { S.shape = id; show(); } }); return el('label', {}, r, i, { reel: 'Reel', post: 'Post', square: 'Square', wide: 'Wide' }[id]); }));
for (const i of document.querySelectorAll('#kind input')) i.onchange = () => { S.kind = i.value; if (S.kind === 'reel') S.bare = false; $('stage').classList.remove('paused'); rwant = true; if (film && S.kind === 'loop') film.play(); ready = null; label(); form(); show(); };
$('play').onclick = () => { if (S.kind === 'reel') { rwant = !rwant; $('stage').classList.toggle('paused', !rwant); $('play').setAttribute('aria-label', rwant ? 'Pause the film' : 'Play the film'); return; } if (!film) return; film.playing ? film.pause() : film.play(); const p = !film.playing; $('stage').classList.toggle('paused', p); $('play').setAttribute('aria-label', p ? 'Play the film' : 'Pause the film'); };
if (matchMedia('(prefers-reduced-motion: reduce)').matches) $('play').hidden = true;

/* ---- save ---- */
const slug = () => (S.name || S.trade).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'film', file = ext => `${slug()}-${S.kind === 'reel' && ext !== 'webp' && ext !== 'jpg' ? '15s' : C().scene}-${S.shape}.${ext}`, mb = b => b.size > 1e6 ? (b.size / 1e6).toFixed(1) + ' MB' : Math.round(b.size / 1000) + ' KB';
async function work(btn, fn) { if (busy) { busy.abort(); return; } busy = new AbortController(); const was = film && film.playing && S.kind !== 'reel'; if (film) film.pause(); document.querySelectorAll('.act button, #packb').forEach(b => { if (b !== btn) b.disabled = b.tagName === 'BUTTON'; }); try { await fn(busy.signal); } catch (e) { e.name === 'AbortError' ? say('Stopped. Nothing was saved.') : say(e.message || 'That did not work. Try a smaller shape.', true); } finally { busy = null; document.querySelectorAll('.act button, #packb').forEach(b => { b.disabled = false; }); if (was) film.play(); } }
let ready = null;   /* a finished clip waits here: iPhone only opens its share sheet from a fresh tap */
const label = () => { $('save').textContent = ready ? `Save ${ready.files.length > 1 ? 'all 8 ' : ''}to Photos or Files (${mb({ size: ready.files.reduce((a, f) => a + f[0].size, 0) })})` : S.kind === 'reel' ? 'Save the reel' : 'Save the clip'; };
const stale = () => { ready = null; label(); }; for (const id of ['kind', 'strip', 'trades', 'shapes', 'wfold']) { $(id).addEventListener('click', stale); $(id).addEventListener('input', stale); }
const done = r => r === 'closed' ? 'Not saved. The file is still ready.' : r === 'shared' ? 'Sent to where you picked.' : 'Saved to your downloads.';
$('save').onclick = async () => {
  if (ready) { const r = await hand(...ready.files); say(done(r)); if (r !== 'closed') stale(); return; }
  await work($('save'), async signal => { say('Drawing every frame. Keep this page open.'); $('save').textContent = 'Stop'; $('bar').hidden = false; try {
    const go = { signal, onStep: p => { $('fill').style.transform = `scaleX(${p})`; } }, o = S.kind === 'reel' ? await reelClip(trio(), heads(), card(), SHAPES[S.shape], go) : await clip(C(), SHAPES[S.shape], words(), go); ready = { files: [[o.blob, file(o.ext)]] }; say(`Ready: ${o.seconds} seconds${S.kind === 'reel' ? '' : ', loops without a seam'}${o.ext === 'mp4' ? '' : ' (webm: some apps want mp4, save it from an iPhone for that)'}.`); } finally { $('bar').hidden = true; $('fill').style.transform = 'scaleX(0)'; label(); } });
};
$('stillb').onclick = () => work($('stillb'), async () => { const b = await still(C(), SHAPES[S.shape], words()); say(`${done(await hand([b, file(b.type.includes('webp') ? 'webp' : 'jpg')]))} ${mb(b)}.`); });
/* a week of posts: every cut of this trade in the chosen shape, the three headlines in turn */
$('allb').onclick = () => work($('allb'), async signal => { $('bar').hidden = false; const files = [], w = words(), hs = heads(); try { for (const [i, c] of T().cuts.entries()) { if (signal.aborted) throw new DOMException('stopped', 'AbortError'); say(`Picture ${i + 1} of 8.`); $('fill').style.transform = `scaleX(${i / 8})`; const b = await still(own(c), SHAPES[S.shape], w && { ...w, head: hs[i % 3] }); files.push([b, `${slug()}-${S.shape}-${i + 1}.${b.type.includes('webp') ? 'webp' : 'jpg'}`]); await new Promise(r => setTimeout(r, 0)); } ready = { files }; say('Ready: 8 pictures, your headlines in turn.'); } finally { $('bar').hidden = true; $('fill').style.transform = 'scaleX(0)'; label(); } });
$('packb').onclick = () => work($('packb'), async () => { const id = C().scene, g = u => fetch(u).then(r => { if (!r.ok) throw new Error('No signal. Try again when you are online.'); return r.text(); }); const t = pack(await g('film.js?v=1'), await g(`scenes/${id}.js?v=1`), id); const b = new Blob([t], { type: 'text/javascript' }); $('packinfo').textContent = `${done(await hand([b, `film-${id}.js`]))} film-${id}.js, ${mb(b)}. Put it next to the page.`; });
$('copyb').onclick = async () => { const w = words() || {}; try { await navigator.clipboard.writeText(snippet(C().scene, C().look, w, S.color)); $('packinfo').textContent = 'Copied. Paste it where the top of the page goes.'; } catch (e) { $('packinfo').textContent = 'Copying is blocked in this browser.'; } };
if (!canClip()) { $('save').disabled = true; say('This browser cannot save video. A picture still works.'); }
if (matchMedia('(min-width: 960px)').matches) $('wfold').open = true;
new ResizeObserver(() => { paintWords(); if (S.kind === 'reel') reelOn(true).catch(() => {}); }).observe($('stage')); pickTrade(S.trade, true); label();
window.__studio = { S, SCENES, TRADES };
