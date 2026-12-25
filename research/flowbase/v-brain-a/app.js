/* The page around the picture: tap a part, read its three best claims, watch one question walk through the brain.
 * Everything it says comes from brain.json (known.js is the same file for when the page is opened without a server). */
(async function () {
'use strict';
const $ = (id) => document.getElementById(id), esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])), show = (e, on) => { e.classList.toggle('on', on); e.classList.toggle('off', !on); }, qs = new URLSearchParams(location.search);
let data = window.KNOWN; if (location.protocol.startsWith('http')) try { const r = await fetch('brain.json', { cache: 'no-cache' }); if (r.ok) { const j = await r.json(); if (j.regions && j.regions.length) data = j; } } catch (e) { /* the copy is fine */ }
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches; let V = null; try { await unpackShape(); V = makeView($('c'), data, { still: calm, keep: qs.has('keep') }); } catch (e) { console.error(e); }
const R = {}; data.regions.forEach((r) => { R[r.id] = r; }); const WG = (data.words && data.words.grade) || {}, up = (s) => s.charAt(0).toUpperCase() + s.slice(1), WORD = { A: up(WG.A || 'proven'), B: up(WG.B || 'likely'), C: up(WG.C || 'idea'), D: up(WG.D || 'no edge') }, KINDS = [['kept', 'kept'], ['known', 'known elsewhere'], ['waiting', 'waiting for data'], ['rejected', 'tested, dropped']];
const total = data.regions.reduce((a, r) => a + r.count, 0), used = data.regions.reduce((a, r) => a + (r.status.kept || 0), 0); $('sum').textContent = `${total} things about the market, ${used} kept`;
if (!V) { $('c').remove(); $('tip').hidden = true; }
const g = (x) => `<span class="g g-${x}">${WORD[x] || ''}</span>${x === 'D' ? ':' : '.'}`;

/* ---- one part */
let at = 'rest', from = null;
function open(id, side) {
  const r = R[id]; if (!r) return; at = 'part'; from = document.activeElement; const n = KINDS.filter(([k]) => r.status[k]).map(([k, w]) => `<li><i class="dot d-${k}"></i><span><b>${r.status[k]}</b> ${w}</span></li>`).join('');
  $('part').innerHTML = `<h2>${esc(r.name)}</h2><p class="line">${esc(r.line)}</p><ul class="tally">${n}</ul><ul class="best">${r.best.slice(0, 3).map((b) => { const t = [b.claim, String(b.so_what || '')].map((x) => esc(x.replace(/\.$/, ''))); if (b.grade === 'A' && t[1]) t.reverse(); /* proven: what it means first, then the number */ return `<li><p class="c">${g(b.grade)} ${t[0]}</p><p class="s">${t[1]}</p></li>`; }).join('')}</ul>`; $('part').scrollTop = 0;
  for (const e of ['head', 'foot', 'tip', 'all']) show($(e), false); show($('veil'), false); show($('part'), true); show($('back'), true); if (V) { V.open(V.IDS.indexOf(id), side); wake(); } $('back').focus({ preventScroll: true });
}
function rest() { at = 'rest'; clearTimeout(tm); run++; for (const e of ['part', 'back', 'all', 'talk', 'veil']) show($(e), false); for (const e of ['head', 'foot', 'tip']) show($(e), true); if (V) { V.close(); V.S.wantThink = 0; V.S.wantAct.fill(0); V.S.go = [-9, -9, 0, 0]; wake(); } if (from && from.isConnected && from !== document.body) from.focus({ preventScroll: true }); from = null; }
$('back').onclick = rest; $('part').onclick = rest;

/* ---- the list */
const max = Math.max(...data.regions.map((r) => r.count));
$('all').innerHTML = `<header><h2>All 12 parts</h2><button id="shut">Close</button></header><ul>${data.regions.map((r) => `<li><button data-r="${esc(r.id)}"><span>${esc(r.name)}</span><span class="bar" aria-hidden="true"><i style="width:${Math.round(r.count / max * 100)}%"></i></span><span class="n" aria-label="${r.count} findings">${r.count}</span></button></li>`).join('')}</ul>`;
$('list').onclick = () => { at = 'list'; from = $('list'); show($('all'), true); show($('foot'), false); show($('tip'), false); $('shut').focus({ preventScroll: true }); };
$('all').onclick = (e) => { const b = e.target.closest('[data-r]'); if (b) open(b.dataset.r); else if (e.target.id === 'shut') rest(); };

/* ---- one question, from data to decision. Each part answers with its own best claim; the end is counted, never made up */
const Q = 'NQ just broke yesterday’s low. Buy it?', ASK = { data: 'What do we see?', tape: 'Who is hitting whom?', book: 'Who is waiting?', levels: 'Whose stops were there?', cross: 'Do the others agree?', options: 'Who is forced to trade?', clock: 'Is this the hour?', news: 'Is something due?', memory: 'Have we tried this?', mind: 'How sure are we?', risk: 'What may we lose?', fills: 'What does it cost?' };
const W = data.walk || {}; let tm = 0, run = 0; const ORDER = V ? V.ORDER : Object.keys(ASK); $('q').textContent = Q; $('bar').innerHTML = ORDER.map(() => '<li></li>').join('');
const say = (h, a) => { const n = $('now'), put = () => { n.firstElementChild.innerHTML = `<h2>${esc(h)}</h2><p class="a">${a}</p>`; n.classList.remove('sw'); }; if (calm || !n.firstElementChild.innerHTML) put(); else { n.classList.add('sw'); setTimeout(put, 240); } };
function think() {
  at = 'think'; from = $('think'); const me = ++run; for (const e of ['head', 'foot', 'tip']) show($(e), false); show($('talk'), true); show($('veil'), true); $('stop').textContent = 'Stop'; $('now').firstElementChild.innerHTML = ''; [...$('bar').children].forEach((x) => x.classList.remove('y')); $('stop').focus({ preventScroll: true });
  if (V) { V.S.wantThink = 1; V.S.wantYaw = -.62; V.S.wantPitch = .04; V.S.idle = 0; wake(); }
  const step = (i) => { if (me !== run) return;
    if (i === ORDER.length) { const A = data.regions.reduce((a, r) => a + (r.grades.A || 0), 0), k = W.levels, sure = k && k.grade === 'A'; if (V) { V.S.wantThink = 0; V.S.wantAct.fill(.30); V.S.go = [-9, -9, 0, 0]; }
      say('Pass', sure ? `${esc(k.so_what)} ${A} of the ${total} things we know are proven, and a broken low is not a reason to buy.` : `${A} of the ${total} things we know are proven. Without one of them behind this trade, it passes.`); $('stop').textContent = 'Done'; return; }
    const id = ORDER[i], r = R[id], b = W[id] || (r && r.best[0]), k = V ? V.IDS.indexOf(id) : 0; $('bar').children[i].classList.add('y'); if (V) { V.S.wantAct.fill(0); if (i) V.S.wantAct[V.IDS.indexOf(ORDER[i - 1])] = .35; V.S.wantAct[k] = 1; V.S.go = i ? [V.IDS.indexOf(ORDER[i - 1]), k, 0, 1] : [-9, -9, 0, 0]; if (id === 'data' || id === 'memory' || id === 'clock') V.S.wantYaw = -1.05; else if (id === 'mind' || id === 'risk') V.S.wantYaw = -.42; else V.S.wantYaw = -.80; V.S.idle = 0; wake(); }
    say(ASK[id], b ? `${g(b.grade)} ${esc(b.claim.replace(/\.$/, ''))}.` : 'Nothing yet.'); tm = setTimeout(() => step(i + 1), calm ? 4200 : 3400); };
  tm = setTimeout(() => step(0), calm ? 0 : 500);
}
$('think').onclick = think; $('stop').onclick = rest; addEventListener('keydown', (e) => { if (e.key === 'Escape' && at !== 'rest') rest(); });

/* ---- the picture's life */
if (!V) return; window.V = V; V.app = { open, rest, think, get at() { return at; } };
let last = 0, need = 3, slow = 0, seen = 0, sum = 0, ok = true; const FR = V.fr = { ms: [], js: [] };
function wake() { need = 3; }
function frame(t) {
  if (!ok) return; requestAnimationFrame(frame); if (window.HOLD || document.hidden) { last = t; return; } if (calm && need-- <= 0) return;
  const d = last ? t - last : 16; last = t; const j0 = performance.now(); V.step(Math.min(.05, d / 1000)); if (V.S.go[0] >= 0) V.S.go[2] = Math.min(1, V.S.go[2] + d / 1500); V.draw(); FR.js.push(performance.now() - j0); FR.ms.push(d); if (FR.ms.length > 600) { FR.ms.shift(); FR.js.shift(); }
  /* keeps 60 a second: when a whole second runs slow, draw fewer pixels, then fewer points */
  if (d < 200) { sum += d; if (++seen === 60) { const a = sum / 60; seen = sum = 0; if (a > 19.5 && ++slow >= 2 && !qs.has('fix')) { slow = 0; if (V.scale > .62) V.setScale(V.scale * .84); else V.S.low = 1; } else if (a <= 19.5) slow = 0; } }
}
V.size(); addEventListener('resize', () => { V.size(); wake(); }); $('c').addEventListener('webglcontextlost', (e) => { e.preventDefault(); ok = false; }); $('c').addEventListener('webglcontextrestored', () => location.reload());
/* the finger: the eyes go first, the head follows; a short touch opens a part; one touch closes it */
const c = $('c'); let dn = null; const S = V.S;
const aim = (e) => { const w = innerWidth, h = innerHeight, x = (e.clientX / w - .5) * 2, y = (e.clientY / h - .42) * 2; S.wantYaw = Math.max(-1.3, Math.min(1.3, x * 1.35)); S.wantPitch = Math.max(-.16, Math.min(.20, y * .22)); S.idle = 0; wake(); };
c.addEventListener('pointerdown', (e) => { dn = { x: e.clientX, y: e.clientY, t: performance.now(), far: false }; try { c.setPointerCapture(e.pointerId); } catch (x) { /* fine */ } });
c.addEventListener('pointermove', (e) => { if (dn && Math.hypot(e.clientX - dn.x, e.clientY - dn.y) > 9) dn.far = true; if (at === 'part' || at === 'list') return; if (dn ? dn.far : e.pointerType === 'mouse') { if (!dn && at === 'rest') { S.wantYaw = (e.clientX / innerWidth - .5) * 1.5; S.wantPitch = (e.clientY / innerHeight - .42) * .3; S.idle = 0; } else aim(e); } });
c.addEventListener('pointerup', (e) => { const d = dn; dn = null; if (!d || d.far || performance.now() - d.t > 600) return; if (at === 'part' || at === 'list') return rest(); if (at !== 'rest') return; const b = c.getBoundingClientRect(), k = V.pick(e.clientX - b.left, e.clientY - b.top); if (k >= 0) open(V.IDS[k], V.side); });
c.addEventListener('pointercancel', () => { dn = null; });
requestAnimationFrame(frame);
})();
