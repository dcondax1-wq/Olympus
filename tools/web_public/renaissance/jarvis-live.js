/* A MISSION ON THE JARVIS PAGE (owner 2026-12-29: everything he asks for has a real, visible answer around the reactor; docs/os/CONTRACT.md "Live view").
 *   the words     he asks, the core answers with a mission: his sentence settles into the mission's name, with Stop beside it
 *   the plan      one row for each step, from the core's own record: what waits for what is drawn from `need`, steps without a path between them stand side by side,
 *                 and light runs only along the steps that work right now. No percentage that is not steps done of all, no guessed time left
 *   a step        a tap opens what it was, what came out and the records it read or made; the exact failed step says why and what can be done
 *   his part      Yes / No for what waits on him, one question back with its choices
 *   hand over     to EDITH or FRIDAY and back, shown moving       rewind   the mission at any earlier moment, and a private try from there (nothing real happens in it)
 *   the receipt   a finished mission folds: what was made, how long it took, what is still open; open, continue, repeat, undo. Still there after a reload
 *   a phone       reactor on top, plan under it, result under the plan       a computer   the plan left of the reactor, what came out right of it, the name and Stop below
 * All of it comes through window.OS (the Mac's core or the one inside this page); a missing OS arrives with the window event 'olympus:os'. Text goes in with textContent only.
 * window.JLIVE = { follow(id), show(), fold(), data, el }       Tests: tests/catalog/test_screen.cjs */
const D = document, R = D.documentElement, W = window, $ = (id) => D.getElementById(id);
const el = (tag, cls, text) => { const e = D.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const btn = (text, fn, cls = '') => { const b = el('button', cls, text); b.type = 'button'; b.addEventListener('click', fn); return b; };
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || R.dataset.fx === 'off'; } catch (e) { return false; } };
const wide = () => innerWidth > 1020 && innerWidth > innerHeight;
const SAY = { preview: 'A plan. Nothing has started', queued: 'Starting', running: 'Working', waiting: 'Waiting for you', paused: 'Paused', done: 'Done', partly: 'Done, with gaps', failed: 'Did not work', cancelled: 'Stopped' };
const STEP = { todo: 'Not started', running: 'Working', waiting: 'Waits for you', done: 'Done', failed: 'Did not work', skipped: 'Skipped', cancelled: 'Stopped' };
const NAME = { jarvis: 'JARVIS', edith: 'EDITH', friday: 'FRIDAY' }, FOR = { edith: 'the agency', friday: 'trading', jarvis: 'everything' };
const OVER = (s) => /^(done|partly|failed|cancelled)$/.test(s), KEY = 'jarvis.live';
const took = (s) => { s = Math.max(0, s); return s < 1 ? 'under a second' : s < 60 ? `${Math.round(s)} s` : s < 3600 ? `${Math.floor(s / 60)} min ${String(Math.round(s % 60)).padStart(2, '0')} s` : `${Math.floor(s / 3600)} h ${Math.round((s % 3600) / 60)} min`; };
const clock = (t, sec) => new Date(t * 1000).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', ...(sec ? { second: '2-digit' } : {}) });
const keep = (v) => { try { if (v === undefined) return JSON.parse(localStorage.getItem(KEY) || 'null'); if (v) localStorage.setItem(KEY, JSON.stringify(v)); else localStorage.removeItem(KEY); } catch (e) { /* this visit only */ } return null; };

let OS = null, V = null, cur = null, id = null, on = false, sel = null, at = null, timer = 0, busy = false, again = false, asked = '', last = null;

/* ------------------------------------------------------------------ the furniture, once */
const box = el('section', 'mi'); box.id = 'mis'; box.hidden = true; box.setAttribute('aria-labelledby', 'miT');
const head = el('header', 'mi-h'), kick = el('p', 'mi-k'), who = el('span', 'mi-who'), state = el('span', 'mi-st'), tm = el('time', 'mi-tm'), title = el('h2', 'mi-t'), why = el('p', 'mi-w'), bar = el('div', 'mi-bar'), acts = el('div', 'mi-do');
title.id = 'miT'; title.tabIndex = -1; kick.append(who, state, tm); bar.setAttribute('role', 'progressbar'); bar.setAttribute('aria-label', 'Steps done'); head.append(kick, title, why, bar, acts);
const plan = el('div', 'mi-plan'), wires = D.createElementNS('http://www.w3.org/2000/svg', 'svg'), rows = el('div', 'mi-rows'); wires.setAttribute('class', 'mi-wires'); wires.setAttribute('aria-hidden', 'true'); rows.setAttribute('role', 'group'); rows.setAttribute('aria-label', 'The plan'); plan.append(wires, rows); const left = el('div', 'mi-left'), top = btn('', () => { box.dataset.steps = box.dataset.steps === '1' ? '0' : '1'; draw(); wiresSoon(); }, 'mi-top'); top.append(el('b', '', 'The plan'), el('span'));
const need = el('div', 'mi-need'), out = el('div', 'mi-out'), insp = el('div', 'mi-ev'), rew = el('div', 'mi-rew'), log = el('details', 'mi-log'), told = el('p', 'sr'); need.hidden = out.hidden = insp.hidden = rew.hidden = true; insp.setAttribute('role', 'region'); insp.tabIndex = -1; told.setAttribute('role', 'status'); told.id = 'miSay';
const right = el('div', 'mi-side'); right.append(need, insp, out); left.append(top, plan, rew, log); box.append(head, left, right, told); $('stage').append(box);
const tab = btn('', () => show(), 'mi-tab'); tab.id = 'miTab'; tab.hidden = true; { const i = el('i', 'mk'), b = el('b'), s = el('span'); tab.append(i, b, s); } $('first').before(tab);
const card = $('ans'), hall = el('details', 'hs-fold'); hall.id = 'misBox'; hall.hidden = true; { const s = el('summary', '', 'Your missions'); s.append(el('small')); hall.append(s, el('ul', 'mi-all')); } $('toolsBox').before(hall);

/* ------------------------------------------------------------------ what a screen reader hears: the turns of the mission, once each */
let line = '', lineT = 0, heard = new Set();
function tell(key, text) { if (at != null || heard.has(key)) return; heard.add(key); line = line ? `${line} ${text}` : text; clearTimeout(lineT); lineT = setTimeout(() => { told.textContent = line; line = ''; }, 350); }

/* ------------------------------------------------------------------ the core's record, asked for as little as it takes */
async function pull() {
  if (!OS || !id) return; if (busy) { again = true; return; } busy = true; const mine = id;
  try {
    const d = await OS.get(`live?id=${encodeURIComponent(mine)}${cur && cur.id === mine ? '&rev=' + cur.rev : ''}`);
    if (mine !== id) return; if (d && d.off) { why.textContent = d.say; why.hidden = false; } else if (d && d.steps && !(cur && cur.id === mine && d.rev < cur.rev)) { const was = cur && cur.id === mine ? cur : null; cur = d; changed(was); }
    else if (d && d.ok === false && !cur) drop();
  } finally { busy = false; if (again) { again = false; pull(); } else next(); }
}
function next() { clearTimeout(timer); if (!id || D.hidden || (cur && OVER(cur.status))) return; const st = cur && cur.status, quick = !cur || /^(queued|running)$/.test(st); timer = setTimeout(pull, quick ? (OS && OS.phone ? 1500 : 700) : 3000); }
let clk = 0; function ticking() { clearInterval(clk); if (cur && on && !D.hidden && !OVER(cur.status)) clk = setInterval(() => { if (at == null) time(cur); }, 1000); }
D.addEventListener('visibilitychange', () => { if (!D.hidden) pull(); next(); ticking(); box.classList.toggle('rest', D.hidden); });

/** what is new since the last look: said once, drawn, and the way to the receipt */
function changed(was) {
  const d = cur, S = d.steps; d.got = Date.now() / 1000;
  if (!was) tell('start' + d.id, OVER(d.status) ? `${d.title}. ${SAY[d.status]}.` : `Mission: ${d.title}. ${S.length} steps.`);
  for (const s of S) { const o = was && was.steps.find((x) => x.id === s.id); if (was && o && o.status !== s.status) { if (s.status === 'failed') tell(`f${d.id}${s.id}${s.tries}`, `${s.words}: did not work. ${s.why}`); if (s.status === 'waiting') tell(`w${d.id}${s.id}`, s.waits && s.waits.say || `${s.words} waits for you.`); } if (!was && s.status === 'waiting') tell(`w${d.id}${s.id}`, s.waits && s.waits.say || `${s.words} waits for you.`); }
  if (was && was.agent !== d.agent) { tell(`h${d.id}${d.rev}`, `${NAME[was.agent]} handed it to ${NAME[d.agent]}.`); hand(was.agent, d.agent); }
  if (was && !OVER(was.status) && OVER(d.status)) { tell('end' + d.id + d.rev, `${SAY[d.status]}. ${d.result.aloud || d.result.say || d.why}`); if (sel && !S.find((s) => s.id === sel && s.status === 'failed')) sel = null; list(); }
  if (V && was) V.moved(); if (sel && !S.some((s) => s.id === sel)) sel = null; draw(); ticking(); if (W.JHOME && W.JHOME.work) W.JHOME.work(!OVER(d.status) && /^(queued|running)$/.test(d.status));
}

/* ------------------------------------------------------------------ the mission at an earlier moment: only from its own times, nothing is asked or done again */
export function moment(d, t) {
  const S = d.steps.map((s) => { const st = !s.since || s.since > t ? 'todo' : s.ended && s.ended <= t ? s.status : 'running'; return { ...s, status: st, say: st === s.status ? s.say : '', why: st === s.status ? s.why : '', links: st === 'done' ? s.links : [], waits: null, seconds: st === 'running' ? t - s.since : s.seconds }; });
  const done = S.filter((s) => s.status === 'done').length, over = d.ended && d.ended <= t;
  return { ...d, steps: S, status: over ? d.status : S.some((s) => s.status === 'running') ? 'running' : 'queued', count: { done, all: S.length }, why: '', waiting: [], can: [], ended: over ? d.ended : null, result: over ? d.result : { say: '', items: d.result.items.filter((x) => S.find((s) => s.id === x.step && s.status === 'done')) }, events: d.events.filter((e) => e.at <= t), then: t };
}
const seen = () => (at == null || !cur ? cur : moment(cur, at));

/* ------------------------------------------------------------------ drawing it */
const put = (e, t) => { t = t == null ? '' : String(t); if (e.textContent !== t) e.textContent = t; };
function time(d) { const end = d.then || d.ended || Date.now() / 1000; put(tm, took(end - d.made)); }
export function layers(S) { const depth = {}, by = Object.fromEntries(S.map((s) => [s.id, s])), of = (i) => (depth[i] != null ? depth[i] : (depth[i] = 0, depth[i] = Math.max(-1, ...(by[i].need || []).filter((n) => by[n]).map(of)) + 1)), L = []; S.forEach((s) => { const k = of(s.id); (L[k] = L[k] || []).push(s); }); return L; }

function draw() {
  const d = seen(); if (!d) return; box.dataset.st = d.status; box.dataset.then = at == null ? '0' : '1'; box.dataset.over = OVER(d.status) ? '1' : '0';
  put(who, (NAME[d.agent] || d.agent) + (far.has(d.id) ? ' on your Mac' : '')); who.dataset.a = d.agent; put(state, at != null ? `At ${clock(at, true)}` : SAY[d.status] || d.status); time(d); put(title, d.title); title.dataset.long = d.title.length > 46 ? '1' : '0'; const fold1 = OVER(d.status) && at == null && !sel && !wide(); top.disabled = !fold1; top.setAttribute('aria-expanded', fold1 && box.dataset.steps !== '1' ? 'false' : 'true'); put(top.lastChild, `${d.count.done} of ${d.count.all}`);
  const now = d.steps.filter((s) => s.status === 'running'), rest = d.status === 'paused' && (now[0] || layers(d.steps).flat().find((s) => /^(todo|waiting)$/.test(s.status))), w = rest ? `Goes on with: ${rest.words}` : d.status === 'waiting' && d.waiting.length ? '' : OVER(d.status) ? '' : now.length ? now.map((s) => s.words).join(' · ') : d.why; put(why, w); why.hidden = !w;
  meter(d); board(d); ask(d); buttons(d); result(d); inspect(); rewind(); events(d); pill();
}
function meter(d) {
  const n = d.count.all, k = d.count.done; if (bar.childElementCount !== n) { bar.textContent = ''; d.steps.forEach(() => bar.append(el('i'))); } d.steps.forEach((s, i) => { if (bar.children[i].dataset.st !== s.status) bar.children[i].dataset.st = s.status; });
  bar.setAttribute('aria-valuemin', 0); bar.setAttribute('aria-valuemax', 100); bar.setAttribute('aria-valuenow', n ? Math.round(100 * k / n) : 0); bar.setAttribute('aria-valuetext', `${k} of ${n} done`); bar.dataset.n = `${k} of ${n}`;
}
/** the plan: rows are kept between looks, so a step changes its light and nothing jumps */
let shape = '';
function board(d) {
  const L = layers(d.steps), sig = d.id + '|' + L.map((r) => r.map((s) => s.id).join(',')).join('|');
  if (sig !== shape) {
    shape = sig; rows.textContent = '';
    L.forEach((r, i) => { const g = el('ul', 'mi-row'); g.dataset.n = Math.min(r.length, 3); if (r.length > 1) g.setAttribute('aria-label', `${r.length} steps side by side`); r.forEach((s, j) => { const li = el('li', 'mi-s'), b = btn('', () => pick(s.id), 'mi-b'), m = el('i', 'mk'), t = el('span', 'tx'), c = el('b'), k = el('small'), o = el('span', 'o'); li.dataset.id = s.id; li.style.setProperty('--i', i + j * .5); m.setAttribute('aria-hidden', 'true'); t.append(c, k, o); b.append(m, t); b.setAttribute('aria-expanded', 'false'); li.append(b); g.append(li); }); rows.append(g); });
  }
  for (const s of d.steps) {
    const li = rows.querySelector(`[data-id="${CSS.escape(s.id)}"]`); if (!li) continue; const b = li.firstChild, [c, k, o] = b.lastChild.children; if (li.dataset.st !== s.status) li.dataset.st = s.status;
    const by = s.who !== d.agent || d.steps.some((x) => x.who !== d.agent) ? NAME[s.who] || '' : '';
    put(c, s.words); put(k, [by, s.status === 'done' ? (s.seconds >= 1 ? took(s.seconds) : '') : STEP[s.status], s.status === 'failed' && s.tries > 1 ? `${s.tries} tries` : '', s.optional && s.status !== 'done' ? 'can be left out' : ''].filter(Boolean).join(' · ')); k.hidden = !k.textContent;
    put(o, s.status === 'done' ? s.say : /^(failed|skipped)$/.test(s.status) || (s.status === 'todo' && s.why) ? s.why : ''); o.hidden = !o.textContent; b.setAttribute('aria-expanded', sel === s.id ? 'true' : 'false'); li.classList.toggle('sel', sel === s.id);
  }
  wiresSoon();
}
let wT = 0; const wiresSoon = () => { cancelAnimationFrame(wT); wT = requestAnimationFrame(link); };
/** the lines come from `need`, the light on them only from a step that works now (one dot, moved by the compositor) */
function link() {
  const d = seen(); if (!d || !on || box.hidden) return; const P = rows.getBoundingClientRect(); if (!P.height) return; wires.setAttribute('viewBox', `0 0 ${P.width} ${P.height}`); wires.style.width = P.width + 'px'; wires.style.height = P.height + 'px'; wires.textContent = ''; rows.querySelectorAll('.mi-f').forEach((x) => x.remove());
  const m = {}; rows.querySelectorAll('.mi-s').forEach((li) => { const r = li.querySelector('.mk').getBoundingClientRect(); m[li.dataset.id] = { x: r.left - P.left + r.width / 2, y: r.top - P.top + r.height / 2, h: r.height / 2 + 3 }; });
  const by = Object.fromEntries(d.steps.map((s) => [s.id, s])), up = (i, seen2 = new Set()) => { for (const n of (by[i] && by[i].need) || []) if (!seen2.has(n)) { seen2.add(n); up(n, seen2); } return seen2; };
  for (const s of d.steps) for (const n of s.need || []) {
    const a = m[n], b = m[s.id]; if (!a || !b || s.need.some((o) => o !== n && up(o).has(n))) continue;      // a line that another line already says is left out
    const y1 = a.y + a.h, y2 = b.y - b.h, g = y2 - 10, r = Math.min(8, Math.abs(b.x - a.x) / 2) * Math.sign(b.x - a.x), p = D.createElementNS('http://www.w3.org/2000/svg', 'path'); p.dataset.st = s.status; p.dataset.from = n; p.dataset.to = s.id; wires.append(p);
    p.setAttribute('d', Math.abs(a.x - b.x) < 2 ? `M${a.x} ${y1}V${y2}` : `M${a.x} ${y1}V${g - 8}Q${a.x} ${g} ${a.x + r} ${g}H${b.x - r}Q${b.x} ${g} ${b.x} ${g + 8}V${y2}`);                       // down its own side, across in the gap: never over a word
    if (s.status === 'running' && !calm()) { const f = el('i', 'mi-f'), flat = Math.abs(a.x - b.x) > 2; f.style.cssText = `--mx1:${a.x}px;--my1:${flat ? g : y1}px;--mx2:${b.x}px;--my2:${flat ? g : y2}px`; rows.append(f); }
  }
}
if (W.ResizeObserver) new ResizeObserver(wiresSoon).observe(rows);

/* ------------------------------------------------------------------ his part */
const nice = (v) => (Array.isArray(v) ? v.map(nice).join(', ') : v && typeof v === 'object' ? Object.entries(v).map(([k, x]) => `${k}: ${nice(x)}`).join(', ') : v === true ? 'yes' : v === false ? 'no' : String(v));
export function facts(o, skip = /^(id|agent|yes|key)$/) { const dl = el('dl', 'mi-dl'); for (const [k, v] of Object.entries(o || {})) if (!skip.test(k) && v != null && v !== '' && !(typeof v === 'string' && /^\$\w/.test(v))) dl.append(el('dt', '', k.replace(/_/g, ' ')), el('dd', '', nice(v).slice(0, 400))); return dl; }
let needKey = '';
function ask(d) {
  const k = JSON.stringify([d.id, at, d.waiting, OVER(d.status)]); if (k === needKey) return; needKey = k; const had = need.contains(D.activeElement); need.textContent = ''; need.hidden = !d.waiting.length; if (need.hidden) { if (had) title.focus({ preventScroll: true }); return; }
  for (const w of d.waiting.slice(0, 3)) {
    const a = el('article', 'mi-ask'), s = d.steps.find((x) => x.id === w.step) || {}; a.append(el('p', 'k', w.ask ? 'One question' : w.account ? 'Sign in again' : 'Your yes is needed'), el('h3', '', w.ask ? w.say : s.words || w.say));
    if (!w.ask) { const why2 = String(w.say || '').replace(/^Waiting for your OK: /, ''); if (why2 && why2 !== s.words) a.append(el('p', '', why2.replace(/[.]?$/, '.'))); const f = facts(w.args); if (f.childElementCount && !w.account) a.append(f); }
    const b = el('div', 'bbtns'), go = async (e, fn) => { b.querySelectorAll('button').forEach((x) => { x.disabled = true; }); e.currentTarget.dataset.on = '1'; const r = await fn(); if (r && r.ok === false) { a.append(el('p', 'bad', r.say)); b.querySelectorAll('button').forEach((x) => { x.disabled = false; }); } pull(); };
    if (w.ask) w.ask.forEach((c) => b.append(btn(c.title || c.name || c.say, (e) => go(e, () => OS.run('mission_answer', { mission: d.id, step: w.step, pick: c.id })))));
    else if (w.approval) { const y = btn('Yes', (e) => go(e, () => OS.post('approve', { id: w.approval, yes: true })), 'pri'); y.dataset.yes = '1'; b.append(y, btn('No', (e) => go(e, () => OS.post('approve', { id: w.approval, yes: false })))); }
    else if (w.account) { const l = el('a', 'jgo', 'Open connections'); l.href = 'os/page.html?p=connections'; b.append(l); a.append(el('p', 'sm', 'It goes on by itself once you are signed in. Everything else keeps working.')); }
    a.append(b); need.append(a);
  }
}
const post = (what, more) => async () => { const r = await OS.post('mission/' + id, { do: what, ...more }); if (r && r.ok === false) note(r.say); await pull(); };
function note(t) { put(why, t); why.hidden = !t; told.textContent = t; }
let actKey = '';
function buttons(d) {
  const has = (x) => d.can.includes(x), live = !OVER(d.status) && d.status !== 'preview', k = JSON.stringify([d.id, d.can, d.agent, at == null, hands]); if (k === actKey) return; actKey = k; const f = acts.contains(D.activeElement) ? D.activeElement.dataset.k : null, B = [], add = (key, text, fn, cls) => { const b = btn(text, fn, cls); b.dataset.k = key; B.push(b); return b; };
  if (at != null) { add('now', 'Back to now', () => { at = null; draw(); }, 'pri'); add('try', 'Try it differently from here', branch); }
  else if (hands) { for (const a of ['edith', 'friday', 'jarvis']) if (a !== d.agent) { const b = add('to' + a, `${NAME[a]}`, async () => { hands = false; actKey = ''; await post('handoff', { to: a })(); }); b.append(el('small', '', FOR[a])); } add('no', 'Keep it here', () => { hands = false; draw(); acts.querySelector('[data-k="hand"]').focus(); }); }
  else {
    if (has('go')) add('go', 'Start it', async () => { const r = await OS.run('plan_go', { mission: d.id }); if (!r.ok) note(r.say); await pull(); }, 'pri');
    if (has('cancel')) add('stop', 'Stop', post('cancel'), 'stop'); if (has('pause')) add('pause', 'Pause', post('pause')); if (has('resume')) add('resume', 'Go on', post('resume'), 'pri');
    if (live) add('hand', 'Hand over', () => { hands = true; draw(); acts.querySelector('button').focus(); });
    if (has('retry')) add('retry', 'Try again', post('retry'), 'pri');
    if (OVER(d.status)) { add('more', d.status === 'done' ? 'Continue' : 'Change it', () => draft(`Go on with "${d.title}": `), has('retry') ? '' : 'pri'); add('rep', 'Repeat', repeat); if (has('undo') && d.result.items.some((x) => x.made)) add('undo', 'Undo', undo); }
  }
  acts.textContent = ''; acts.append(...B); if (f) (acts.querySelector(`[data-k="${f}"]`) || acts.firstChild || title).focus({ preventScroll: true });
}
let hands = false;
export function draft(t) { const q = $('q'); fold(true); q.value = t; q.focus(); try { q.setSelectionRange(t.length, t.length); } catch (e) { /* no cursor here */ } q.dispatchEvent(new Event('input', { bubbles: true })); }
async function repeat() { const r = await OS.run('mission_repeat', { mission: id }), m = r.mission && (r.mission.id || r.mission); if (r.ok && m) follow(m); else note(r.say); }
async function undo() { const r = await OS.run('undo_last', { mission: id }); note(r.say); cur.rev = -1; await pull(); note(r.say); }
/** the token goes from one name to the other: the hand-over is seen, not announced */
function hand(a, b) { hands = false; if (calm()) return; const t = el('span', 'mi-tok'), g = (x) => { const s = el('span', '', NAME[x]); s.dataset.a = x; return s; }; t.append(g(a), el('i'), g(b)); kick.append(t); setTimeout(() => t.remove(), 1500); }

/* ------------------------------------------------------------------ one step opened */
function pick(s) { const same = sel === s; sel = same ? null : s; draw(); if (!same) { insp.scrollIntoView({ block: 'nearest', behavior: calm() ? 'auto' : 'smooth' }); insp.focus({ preventScroll: true }); } }
const shut = (back) => { const s = sel; sel = null; draw(); const b = s && rows.querySelector(`[data-id="${CSS.escape(s)}"] .mi-b`); if (back && b) b.focus({ preventScroll: true }); };
let inKey = '';
function inspect() {
  const d = seen(), s = sel && d.steps.find((x) => x.id === sel), k = s ? JSON.stringify([s, at, wide()]) : ''; insp.hidden = !s; if (!s) { inKey = ''; return; }
  if (!wide()) { const row = rows.querySelector(`[data-id="${CSS.escape(s.id)}"]`).parentElement; if (row.nextElementSibling !== insp) row.after(insp); } else if (insp.parentElement !== right) need.after(insp);
  if (k === inKey) return; inKey = k; const had = insp.contains(D.activeElement); insp.textContent = ''; insp.dataset.st = s.status; insp.setAttribute('aria-label', s.words);
  const x = btn('', () => shut(true), 'mi-x'); x.setAttribute('aria-label', 'Close this step'); insp.append(x, el('p', 'k', [STEP[s.status], s.seconds != null && s.status !== 'running' ? took(s.seconds) : '', s.since ? clock(s.since) : '', NAME[s.who]].filter(Boolean).join(' · ')), el('h3', '', s.words)); if (s.say) insp.append(el('p', '', s.say)); if (s.why) insp.append(el('p', s.status === 'failed' ? 'bad' : '', s.why));
  if (s.links.length) insp.append(things(s.links, s.level === 'read' ? 'What it read' : 'What it made'));
  if (at == null && s.status === 'failed') { const b = el('div', 'bbtns'); if (d.can.includes('retry')) b.append(btn('Try it again', post('retry'), 'pri')); b.append(btn('I will do it myself', async () => { const r = await OS.run('step_mine', { mission: d.id, step: s.id }); note(r.say); pull(); })); if (/connect|sign in|not linked|needs setup|permission/i.test(s.why)) { const a = el('a', 'jgo', 'Open connections'); a.href = 'os/page.html?p=connections'; b.append(a); } insp.append(b); }
  if (had) insp.focus({ preventScroll: true });
}
/** records and files as rows he can open */
export function things(L, name) {
  const w = el('div', 'mi-th'); if (name) w.append(el('p', 'k', name)); const u = el('ul'); w.append(u);
  L.slice(0, 12).forEach((x) => { const li = el('li'), b = btn('', () => openThing(x, li, b), 'mi-l'); b.append(el('span', 'kd', String(x.kind || '').replace(/_/g, ' ')), el('b', '', x.title || 'Untitled')); b.setAttribute('aria-expanded', 'false'); li.append(b); u.append(li); }); return w;
}
async function openThing(x, li, b) {
  const was = li.querySelector('.mi-ob'); if (was) { was.remove(); b.setAttribute('aria-expanded', 'false'); return; } b.setAttribute('aria-expanded', 'true'); const h = el('div', 'mi-ob'); h.append(el('p', 'k', 'Opening')); li.append(h);
  const r = x.path ? await OS.run('file_read', { path: x.path }) : await OS.get('record/' + x.id); h.textContent = ''; const v = await views(); h.append(r && r.ok !== false ? v.record(x.path ? { kind: 'file', title: x.title, path: x.path, text: r.text || r.say } : r, ctx) : el('p', 'bad', (r && r.say) || 'That is not here any more.'));
}
const views = () => (V ? Promise.resolve(V) : import('./jarvis-views.js?v=5').then((m) => (V = m)));
const ctx = { get OS() { return OS; }, el, btn, things, facts, note, draft, calm, follow, go, get mission() { return cur; }, get asked() { return asked; } };

/* ------------------------------------------------------------------ what came out */
let outKey = '';
function result(d) {
  const over = OVER(d.status), made = d.result.items.filter((x) => x.made), read = d.result.items.filter((x) => !x.made), k = JSON.stringify([d.id, over, d.result, d.count, at, d.sure]); if (k === outKey) return; outKey = k; out.textContent = ''; out.hidden = !over && !made.length; if (out.hidden) return;
  if (over) {
    const bad = d.steps.filter((s) => s.status === 'failed'), open = d.steps.filter((s) => /^(skipped|cancelled)$/.test(s.status)), c = el('article', 'mi-rc'); c.append(el('p', 'k', [SAY[d.status], took((d.ended || d.made) - d.made), `${d.count.done} of ${d.count.all} steps`, d.sure === 'checked' ? 'checked' : ''].filter(Boolean).join(' · '))); if (d.result.say) c.append(el('p', 'lead', d.result.say));
    for (const s of bad) { const b = btn('', () => pick(s.id), 'mi-l bad'); b.append(el('span', 'kd', 'did not work'), el('b', '', s.words), el('small', '', s.why)); c.append(b); } if (open.length) c.append(el('p', 'sm', `Left out: ${open.map((s) => s.words).join(', ')}.`)); out.append(c);
  }
  if (made.length) out.append(things(made, 'Made for you')); if (over && read.length) { const f = el('details', 'mi-more'); f.append(el('summary', '', `Read ${read.length} record${read.length > 1 ? 's' : ''}`), things(read)); out.append(f); }
}

/* ------------------------------------------------------------------ rewind: a slider over what really happened */
const sl = el('input'), slT = el('p', 'k'); sl.type = 'range'; sl.id = 'miAt'; sl.min = 0; sl.step = 1; sl.setAttribute('aria-label', 'Go back in this mission'); rew.append(slT, sl); let stops = [];
sl.addEventListener('input', () => { const i = +sl.value; at = i >= stops.length - 1 ? null : stops[i].t; draw(); });
function rewind() {
  const d = cur; stops = [{ t: d.made, w: 'It started' }]; d.steps.forEach((s) => { if (s.since) stops.push({ t: s.since, w: `Before "${s.words}"`, before: s.id }); if (s.ended) stops.push({ t: s.ended, w: `${s.words}: ${STEP[s.status].toLowerCase()}` }); }); stops.sort((a, b) => a.t - b.t); stops.push({ t: Infinity, w: 'Now' }); rew.hidden = stops.length < 4;
  sl.max = stops.length - 1; if (at == null) sl.value = stops.length - 1; const s = stops[+sl.value] || stops[0]; put(slT, at == null ? 'Rewind' : `${clock(at, true)} · ${s.w}`); sl.setAttribute('aria-valuetext', at == null ? 'Now' : s.w);
}
async function branch() { const v = await views(), s = stops.slice(0, +sl.value + 1).reverse().find((x) => x.before); insp.hidden = false; v.branch({ ...ctx, host: right, after: need, mission: cur, step: s ? s.before : null, at }); }

/* ------------------------------------------------------------------ everything that happened: only the rows he can see exist */
const H = 46, logS = el('summary', '', 'Everything that happened'), logB = el('div', 'mi-lv'), logI = el('div', 'mi-li'), fresh = btn('', () => { logB.scrollTop = 0; paintLog(); }, 'mi-new'); logS.append(el('small')); fresh.hidden = true; logB.append(logI); logB.tabIndex = 0; logB.setAttribute('role', 'log'); logB.setAttribute('aria-live', 'off'); logB.setAttribute('aria-label', 'Everything that happened'); log.append(logS, fresh, logB); let E = [];
function events(d) {
  put(logS.lastChild, (d.logged || d.events.length).toLocaleString('en-US')); if (!log.open) { E = d.events.slice().reverse(); return; }
  const topN = E[0] ? E[0].n : 0, L = d.events.filter((e) => e.n > topN).reverse(); if (E.length + L.length < (d.logged || 0)) { whole(d.id); return; } E = L.concat(E); const add = L.length;
  if (add > 0 && logB.scrollTop > 4) { logB.scrollTop += add * H; const n = (+fresh.dataset.n || 0) + add; fresh.dataset.n = n; put(fresh, `${n} new`); fresh.hidden = false; } paintLog();
}
/** the live view brings the last forty; the whole record comes when he opens it, and what happened since then goes on top without moving the lines he reads */
let asks = false;
async function whole(m) {
  if (asks || !OS) return; asks = true; const topN = E[0] ? E[0].n : 0, r = await OS.get(`log?ref=${m}&limit=20000`).catch(() => null); asks = false; if (!r || !r.items || !cur || cur.id !== m) return;
  E = r.items.map((l) => ({ n: l.n, at: l.at, who: l.agent, what: l.what, level: l.level })).reverse(); const add = topN ? E.findIndex((e) => e.n === topN) : 0;
  if (add > 0 && logB.scrollTop > 4) { logB.scrollTop += add * H; logI.style.height = E.length * H + 'px'; logB.scrollTop = logB.scrollTop; const n = (+fresh.dataset.n || 0) + add; fresh.dataset.n = n; put(fresh, `${n} new`); fresh.hidden = false; } paintLog();
}
function paintLog() {
  if (logB.scrollTop < 4) { fresh.hidden = true; fresh.dataset.n = 0; } logI.style.height = E.length * H + 'px'; const a = Math.max(0, Math.floor(logB.scrollTop / H) - 4), z = Math.min(E.length, a + Math.ceil((logB.clientHeight || 280) / H) + 8); logI.textContent = '';
  for (let i = a; i < z; i++) { const e = E[i], r = el('p', 'mi-le'); r.dataset.l = e.level; r.style.transform = `translateY(${i * H}px)`; r.append(el('time', '', clock(e.at, true)), el('span', '', e.what)); logI.append(r); }
}
logB.addEventListener('scroll', () => requestAnimationFrame(paintLog), { passive: true }); log.addEventListener('toggle', () => { if (!log.open) return; paintLog(); if (cur && E.length < (cur.logged || 0)) whole(cur.id); });

/* ------------------------------------------------------------------ in and out */
function pill() {
  const d = cur, off = !d || on; tab.hidden = off; if (off) return; const live = !OVER(d.status); tab.dataset.st = d.status; put(tab.children[1], d.title); put(tab.children[2], d.status === 'waiting' && d.waiting.length ? 'Needs you' : live ? `${d.count.done} of ${d.count.all}` : SAY[d.status]); tab.setAttribute('aria-label', `${d.title}. ${SAY[d.status]}, ${d.count.done} of ${d.count.all} steps done. Open it`);
}
export function follow(x, opt = {}) {
  if (!x) return; if (id !== x) { id = x; cur = null; sel = null; at = null; hands = false; shape = needKey = outKey = actKey = inKey = ''; E = []; heard.clear(); rows.textContent = wires.textContent = ''; put(title, opt.title || 'Getting the plan'); put(state, 'Starting'); put(tm, ''); [need, out, insp, rew].forEach((e) => { e.hidden = true; }); acts.textContent = bar.textContent = ''; }
  if (opt.quiet) { on = on && false; } else show(opt.from); keep({ id: x, on, ...(opt.sel ? { sel: opt.sel, y: opt.y } : {}) }); return pull();
}
function show(from) {
  if (!id) return; on = true; box.hidden = false; card.dataset.empty = '1'; if (W.JHOME) W.JHOME.mission(true); keep({ id, on: true }); tab.hidden = true; draw(); ticking(); scrollTo({ top: 0 }); if (from && !calm()) settle(from); else if (!from) title.focus({ preventScroll: true });
}
/** his words settle into the mission's name: from where he read them to where they stay (one move, transform only) */
function settle(r) { const b = title.getBoundingClientRect(); if (!b.width || !r) return; const a = title.animate([{ transform: `translate(${r.left - b.left}px, ${r.top - b.top}px) scale(.72)`, opacity: .35, transformOrigin: '0 0' }, { transform: 'none', opacity: 1, transformOrigin: '0 0' }], { duration: 420, easing: 'cubic-bezier(.645,.045,.355,1)' }); a.id = 'settle'; }
/** into a room with this very record in his hand (carry.js marks it there); the way back brings the same mission, step and scroll */
const place = () => { if (id && on) keep({ id, on, sel, y: Math.round(scrollY), left: left.querySelector('.mi-plan').scrollTop }); };
export async function go(room, x) {
  place(); const rec = { ...(x || {}) }; let hash = ''; if (room === 'planner' && rec.id && OS) { try { await (await import('./os/today.js?v=3')).sync(OS); } catch (e) { /* the list stays as it is */ } const d = rec.due ? new Date(rec.due) : null; if (!d || d > new Date(new Date().setHours(23, 59, 59))) hash = '#tasks'; }
  if (rec.id && OS) { const f = await OS.get('record/' + rec.id).catch(() => null); if (f && f.pid) rec.id = f.pid; }      // the Planner knows a task by its own id
  try { sessionStorage.setItem('olympus.carry', JSON.stringify({ room, id: String(rec.id || '').replace(/[^\w-]/g, '').slice(0, 40), kind: rec.kind, title: rec.title || rec.name || (cur && cur.title) || '', why: cur && on ? `From the mission "${cur.title}"` : 'From JARVIS', back: 1, hash, at: Date.now() })); } catch (e) { /* the room opens without the mark */ } let desk = null; try { desk = parent !== W && parent.DESK; } catch (e) { /* another site's frame */ } if (desk) desk.open(room); else location.href = room + '.html';
}
addEventListener('pagehide', place);
/** back to the reactor: the mission goes on and stays one tap away; keepIt = he is writing about it */
export function fold(quiet) { if (!on) return; on = false; box.hidden = true; at = null; hands = false; actKey = ''; if (W.JHOME) W.JHOME.mission(false); keep({ id, on: false }); pill(); clearInterval(clk); if (!quiet) tab.focus({ preventScroll: true }); }
function drop() { id = null; cur = null; keep(null); fold(true); tab.hidden = true; }
addEventListener('jarvis:ask', () => { if (on) fold(true); });

/* the keys: arrows walk the plan, Escape goes one step out, letters only when he is not writing */
D.addEventListener('keydown', (e) => {
  const t = e.target; if (!on || e.defaultPrevented || !(box.contains(t) || t === D.body || (t.id === 'q' && !t.value && e.key === 'Escape'))) return;
  if (e.key === 'Escape') { e.stopPropagation(); e.preventDefault(); if (sel) shut(true); else if (hands) { hands = false; draw(); acts.querySelector('[data-k="hand"]').focus(); } else if (at != null) { at = null; draw(); } else fold(); return; }
  if (e.metaKey || e.ctrlKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return; const B = [...rows.querySelectorAll('.mi-b')], i = B.indexOf(t), go = (b) => { if (b) { e.preventDefault(); b.focus(); } };
  if (e.key === 'ArrowDown') return i < 0 ? go(B[0]) : go(B[i + 1]); if (e.key === 'ArrowUp') return go(B[i - 1]); const k = e.key.toLowerCase(), hit = { p: '[data-k="pause"],[data-k="resume"]', h: '[data-k="hand"]', y: '[data-yes]' }[k];
  if (hit) { const b = box.querySelector(hit); if (b) { e.preventDefault(); if (k === 'y') b.focus(); else b.click(); } } else if (k === 'r' && !rew.hidden) go(sl); else if (k === '/') go($('q'));
});

/* ------------------------------------------------------------------ his missions, in the desk */
async function list() {
  if (!OS) return; const r = await OS.get('missions').catch(() => null), L = ((r && r.items) || []).filter((m) => m.scope !== 'test').slice(0, 12), U = hall.querySelector('ul'); hall.hidden = !L.length; put(hall.querySelector('small'), L.length ? String(L.length) : ''); U.textContent = '';
  L.forEach((m) => { const li = el('li'), b = btn('', () => { follow(m.id); }), n = (m.steps || []).filter((s) => s.status === 'done').length; b.append(el('b', '', m.title), el('span', '', `${SAY[m.status] || m.status} · ${n} of ${(m.steps || []).length} · ${OS.ago(m.ended || m.made)}`)); li.dataset.st = m.status; li.append(b); U.append(li); }); return L;
}
hall.addEventListener('toggle', () => { if (hall.open) list(); }); setInterval(() => { if (!D.hidden && !hall.contains(D.activeElement)) list(); }, 60000);      // a mission that ran by itself turns up too
/** an open calendar, mail or list keeps up with what changes behind it: one small question every few seconds, a new picture only when something moved */
let lastAt = 0; setInterval(async () => { if (D.hidden || !OS || !V || !V.alive()) { lastAt = 0; return; } const r = await OS.get('stamp').catch(() => null), n = r && r.at; if (!n) return; if (n !== lastAt) V.moved(); lastAt = n; }, 2500);

/* ------------------------------------------------------------------ the core arrives; what he asks there comes here */
const far = new Set();      // missions that run on his Mac while he looks at them from the phone
/** a task or a date he just made, moved or finished: his Planner monitor shows that one first, from the engine's own records */
function just(r) {
  const x = r.task || r.event, w = { task_done: 'Done', task_set: 'Changed', event_moved: 'Moved' }[r.did] || 'New'; if (r.ok === false || r.approval || !x || r.far) return; const t = x.title || (/^[A-Z][a-z ]+: (.+?)\.?$/.exec(r.say || '') || [])[1] || ''; if (!t) return;
  W.JUST = { title: t, when: '', word: w, at: Date.now() }; if (W.JHOME && W.JHOME.renew) W.JHOME.renew();
}
function meet(os) {
  if (OS || !os) return; OS = os; const say = os.say, run = os.run, asking = () => card.dataset.busy === '1', hear = (r) => { if (r && typeof r === 'object' && asking()) { last = { r, at: Date.now() }; just(r); } return r; };
  os.say = async (t) => hear(await say(t)); os.run = async (tool, a) => { const live = asking(), r = await run(tool, a); return live ? hear(r && { did: tool, ...r }) : r; };
  if (os.on) { let t = 0; os.on((m) => { if (m.ev === 'moved') { clearTimeout(t); t = setTimeout(() => { pull(); if (V) V.moved(); }, 60); } }); }
  const k = keep(); (k && k.id ? follow(k.id, { quiet: !k.on || R.dataset.jm !== 'home', sel: k.sel, y: k.y }).then(() => { if (!k.on || !cur) return; if (k.sel && cur.steps.some((s) => s.id === k.sel)) { sel = k.sel; draw(); } if (k.y || k.left) requestAnimationFrame(() => { scrollTo(0, k.y || 0); plan.scrollTop = k.left || 0; }); }) : Promise.resolve()).then(() => list()).then((L) => { if (!id && L) { const m = L.find((x) => /^(running|waiting|queued)$/.test(x.status) && x.source !== 'schedule'); if (m) follow(m.id, { quiet: true }); } });
}
addEventListener('jarvis:ask', (e) => { last = null; asked = String(typeof e.detail === 'string' ? e.detail : (e.detail && (e.detail.text || e.detail.q)) || $('ansq').textContent || ''); }); addEventListener('jarvis:reply', async () => {
  const r = last && Date.now() - last.at < 120000 ? last.r : null; last = null; card.querySelectorAll('.jobj, .jfar').forEach((x) => x.remove()); if (!r) return; if (r.far) { $('ansa').before(el('p', 'jfar', `On ${String(r.from || 'your Mac').replace(/^Your/, 'your')}`)); const f = r.mission && (r.mission.id || r.mission); if (f) far.add(f); } const m = r.mission && (r.mission.id || r.mission); let made = null;
  if (typeof m === 'string' && r.did !== 'mission_list') { const q = $('ansq').getBoundingClientRect(), d = await OS.get('live?id=' + encodeURIComponent(m)); if (d && d.steps && !(OVER(d.status) && r.say && (d.count.all < 3 || (d.result && d.result.items || []).some((x) => x.kind === 'brief' && x.made)))) { follow(m, { title: d.title, from: q }); return; } made = d && d.result && d.result.items; }
  try { const v = await views(), o = await v.answer(r, ctx, made); if (o && card.dataset.empty !== '1') { o.classList.add('jobj'); $('ansa').after(o); } } catch (e) { console.error(e); }
});
addEventListener('olympus:os', (e) => meet(e.detail || W.OS)); if (W.OS) meet(W.OS);

/* what a screen reader says: the finished answer, once; the steps on the way to it at most one every six seconds. Words that arrive one by one and the views under them are read when he goes there, never called out */
const ear = el('p', 'sr'); ear.id = 'ansSay'; ear.setAttribute('role', 'status'); card.after(ear); card.setAttribute('aria-live', 'off'); const still = () => { const s = card.querySelector('.jstep'); if (s && s.hasAttribute('role')) { s.removeAttribute('role'); s.setAttribute('aria-live', 'off'); } }; still(); let earAt = 0, earT = 0, earNext = '';
const call = (t) => { clearTimeout(earT); earNext = ''; earAt = Date.now(); if (ear.textContent !== t) ear.textContent = t; };
addEventListener('jarvis:ask', () => { still(); clearTimeout(earT); earNext = ''; earAt = Date.now() - 4500; });
addEventListener('jarvis:step', (e) => { const t = e.detail && e.detail.text; if (!t || card.dataset.busy !== '1') return; earNext = String(t).slice(0, 90); if (Date.now() - earAt >= 6000) { call(earNext); return; } clearTimeout(earT); earT = setTimeout(() => { if (earNext && card.dataset.busy === '1') call(earNext); }, 6000 - (Date.now() - earAt)); });
addEventListener('jarvis:reply', (e) => { const t = String((e.detail && e.detail.text) || '').trim(); if (t) setTimeout(() => call(t.length > 420 ? `${t.slice(0, 400).replace(/\s+\S*$/, '')} ... The whole answer stands on the page.` : t), 60); });

/* the engine inside this page wakes up: one thin line, gone when it is up */
const wake = el('p', 'mi-wake'); wake.hidden = true; wake.setAttribute('role', 'status'); wake.append(el('span', '', 'Waking the engine'), el('i')); $('dock').prepend(wake);
const load = () => { const d = W.OS_LOAD; if (!d) return; const go = !d.up && !d.off; if (wake.hidden === go) { wake.hidden = !go; dispatchEvent(new Event('resize')); } if (go) wake.lastChild.style.setProperty('--p', Math.max(.04, +d.part || 0)); };
addEventListener('olympus:load', load); load();

W.JLIVE = { follow, show, fold, draft, go, list, get data() { return cur; }, get on() { return on; }, get at() { return at; }, el: box };
