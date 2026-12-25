// THE DECISION PATH (lane t-bots 2026-12-24): one bot's decision as a row of glass gates. The light runs through every check that passed and
// rests at the one that stopped it; the same checks are written under it in plain words. Used by renaissance/bots.html and nq/brains.html.
//   path(key, lite, nowS, offDays) -> { tone, head, sub, at, gates[] }   pure (node-tested: tests/test_bots_path.py)
//   mount(host, { fold, text }) -> { update(model), destroy() }   fold false = every check open; text = the page's own words block (kept)
// Gates: { id, label, say, saw, state } state = pass | stop (the FIRST check that says no) | hold (a later one that says no too) |
// now (the rule the bot waits on) | wait (not reached). Sources: the PC's status post only (reporter, pc, ep, ar) + each strategy's own
// gates from ../nq/brainviewcore.js. A check the post does not cover says so; nothing is guessed. Read only: no control, no request.
// Motion: the light travels ONCE per app open (once.js), a tap glides to that gate, then the canvas sleeps. Reduced motion = the end state.
import { brain } from '../nq/brainviewcore.js?v=4';

const isObj = (v) => !!v && typeof v === 'object' && !Array.isArray(v);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const QUIET_S = 40 * 60;                                       // the same limit as the bot light: older than this = the PC is not talking
const LANE = { lit: 'lit', atlas: 'atlas', rapid: 'rapid' };
const NAME = { lit: 'Zlarior', atlas: 'ATLAS', rapid: 'the Rapid accounts', poseidon: 'POSEIDON' };

const PLAIN = {
  levels: ['Levels are marked', 'The day\'s highs and lows it watches'],
  sweep: ['Price runs past a level', 'Far enough to count as a sweep'],
  inducement: ['A trap comes first', 'A smaller swing is taken before the real move'],
  displacement: ['A strong move back', 'One candle with a big enough body'],
  cisd5: ['The 5-minute chart turns', 'A close back through the start of the run'],
  limit: ['The stop and target fit', 'Stop 8 to 80 points, target far enough away'],
  cisd1m: ['The 1-minute chart agrees', 'Its confirmation, within 20 candles'],
  entry: ['Entry', 'The next 1-minute open, stop 1 tick past the sweep'],
  trade: ['The trade', 'One target; flat by 3:55 PM ET'],
};
const ATLAS_PLAIN = [
  { id: 'window', label: 'One of its three setups is in its hours', say: 'London pullback, MACD at a sweep, New York reclaim' },
  { id: 'signal', label: 'That setup\'s own checks pass', say: 'Each setup has its own rules' },
  { id: 'armed', label: 'Entry, stop and target are known', say: 'All three before any order' },
  { id: 'trade', label: 'The trade', say: 'One far target' },
];
const RAPID_PLAIN = [
  { id: 'signal', label: 'A LIT or ATLAS signal', say: 'These accounts take the other two bots\' signals' },
  { id: 'trade', label: 'The trade', say: 'With the Rapid account\'s own limits' },
];

export function agoText(s) {
  if (num(s) === null) return 'time unknown';
  return s < 90 ? 'just now' : s < 5400 ? `${Math.round(s / 60)} min ago` : s < 172800 ? `${Math.round(s / 3600)} h ago` : `${Math.round(s / 86400)} days ago`;
}
export function etDay(t) {
  try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(t * 1000)); } catch (_) { return ''; }
}

function rules(key, lite, nowS) {
  if (key === 'rapid') return { list: RAPID_PLAIN.map((g) => ({ ...g, state: 'wait', saw: '' })), other: '' };
  const m = brain(key, { lite }, nowS);
  if (key === 'atlas') {
    const lobes = [...new Set(m.flow.map((f) => f.lobe).filter(Boolean))];
    if (!lobes.length) return { list: ATLAS_PLAIN.map((g) => ({ ...g, state: 'wait', saw: '' })), other: '' };
    const far = (l) => m.flow.filter((f) => f.lobe === l && f.state === 'pass').length;
    const lead = lobes.slice().sort((a, b) => far(b) - far(a))[0];
    return { list: m.flow.filter((f) => f.lobe === lead).map((f) => ({ id: f.key, label: f.label.replace(' · ', ': '), say: f.rule || '', state: f.state, saw: f.value || '' })),
      other: lobes.length > 1 ? `${lead} is the furthest along. ${lobes.length - 1} more setup${lobes.length === 2 ? '' : 's'} below.` : '' };
  }
  return { list: m.flow.map((f) => { const p = PLAIN[key === 'lit' ? f.key : ''] || [f.label, f.rule]; return { id: f.key, label: p[0], say: p[1], rule: f.rule, state: f.state, saw: f.value || '' }; }), other: '' };
}

/** the pause he decided, in dates (trading_state.json), for the hours the PC cannot say it itself: {until, label, ka} while it runs, else null */
export function pauseFrom(state, nowS) {
  const p = isObj(state) && isObj(state.pause) ? state.pause : {}, day = etDay(nowS), ymd = /^\d{4}-\d\d-\d\d$/;
  if (!ymd.test(String(p.until)) || (p.from && !ymd.test(String(p.from))) || day < String(p.from || '') || day >= p.until) return null;
  const d = new Date(p.until + 'T17:00:00Z');
  return { until: Date.parse(p.until + 'T05:00:00Z') / 1000, label: d.toLocaleDateString('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' }).replace(',', ''), ka: p.keepalive === true };
}

/** state = trading_state.json (optional). A pause nobody can confirm is "not known", never passed. */
export function path(key, lite, nowS, offDays, state) {
  const planned = Array.isArray(offDays) && offDays.map(String).includes(etDay(nowS));
  const L = isObj(lite) ? lite : planned ? {} : null, paper = key === 'poseidon';
  const strat = rules(key, L || {}, nowS);
  if (!L) {
    const p = paper ? null : pauseFrom(state, nowS);
    return { tone: 'none', at: -1, head: 'No report from the PC yet', sub: p ? `No new trades until ${p.label}, your call.` : 'The checks fill in when the PC posts.',
      gates: [{ id: 'pc', label: 'The PC is on', say: 'Nothing heard on this phone yet', state: 'wait', saw: '' }, ...strat.list.map((g) => ({ ...g, state: 'wait', saw: '' }))] };
  }
  const rep = isObj(L.reporter) ? L.reporter : {}, pc = isObj(L.pc) ? L.pc : {};
  const t = num(rep.t) ?? num(L.t), age = t === null ? null : Math.max(0, nowS - t);
  const off = planned;
  const pcOk = age !== null && age <= QUIET_S;
  const run = isObj(L.pc_verdict) && L.pc_verdict.code === 'DOWN' ? false : typeof pc.running === 'boolean' ? pc.running : null;   // the PC's own verdict first
  const ep = isObj(L.ep) && num(L.ep.until) !== null && nowS < L.ep.until ? L.ep : pcOk || paper ? null : pauseFrom(state, nowS);   // a talking PC knows better
  const until = ep ? String(ep.label || 'the date you set').slice(0, 30) : '';
  const lane = Array.isArray((isObj(L.ar) ? L.ar : {})[LANE[key]]) ? L.ar[LANE[key]] : null;
  const g = [];
  g.push({ id: 'pc', label: 'The PC is on', ok: pcOk, saw: age === null ? '' : agoText(age),
    say: pcOk ? 'It is reporting' : off ? 'Off today, your choice' : age === null ? 'The report has no time on it' : 'It has gone quiet' });
  g.push({ id: 'bot', label: 'The bot is running', ok: !pcOk ? null : run, saw: '',
    say: !pcOk ? 'Known again when the PC is on' : run === null ? 'The PC did not say' : run ? 'Running' : off ? 'Off today, your choice' : 'Stopped' });
  if (!paper) {
    g.push({ id: 'pause', label: 'New trades are allowed', ok: ep ? false : pcOk ? true : null, saw: '', say: ep ? `Paused until ${until}, your call` : pcOk ? 'No pause is set' : 'Not known until the PC is on' });
    g.push({ id: 'lane', label: `${NAME[key][0].toUpperCase()}${NAME[key].slice(1)} switched on`, ok: !pcOk || !lane ? null : !!(lane[0] && lane[1]), saw: '',
      say: !pcOk ? 'Known again when the PC is on' : !lane ? 'The PC did not say' : lane[0] && lane[1] ? 'On' : 'Off' });
  }
  let stopped = false;
  const gates = g.map(({ ok, ...x }) => { const state = ok === true ? 'pass' : ok === false ? (stopped ? 'hold' : 'stop') : 'wait'; if (ok === false) stopped = true; return { ...x, state }; });
  // the strategy's rules only count when the bot is really checking them; otherwise they are listed, not judged
  const blind = stopped || gates.some((x) => x.state === 'wait' && (x.id === 'pc' || x.id === 'bot'));
  for (const r of strat.list) {
    let state = blind ? 'wait' : r.state === 'fail' ? (stopped ? 'hold' : 'stop') : r.state === 'off' ? 'wait' : r.state;
    if (stopped && state !== 'hold') state = 'wait';
    if (state === 'stop') stopped = true;
    gates.push({ id: r.id, label: r.label, say: r.say, state, saw: blind ? '' : r.saw, rule: r.rule });
  }
  let at = gates.findIndex((x) => x.state === 'stop');
  if (at < 0) at = gates.findIndex((x) => x.state === 'now');
  const s = at >= 0 ? gates[at] : null, passed = gates.filter((x) => x.state === 'pass').length;
  const pauseLine = ep ? `No new trades until ${until}, your call.${ep.ka === true ? ' The 7-day keep-alive (1 MNQ) is still allowed.' : ''}` : '';
  let head = 'Not enough in the report to say', sub = 'The checks the PC did not send are left open.', tone = 'none';
  if (s && s.state === 'stop') {
    const plan = off && (s.id === 'pc' || s.id === 'bot');
    tone = plan || s.id === 'pause' ? 'rest' : s.id === 'pc' || s.id === 'bot' ? 'bad' : 'wait';
    if (s.id === 'pc') { head = plan ? 'Off today, your choice' : 'The PC went quiet'; sub = pauseLine || (plan ? 'It starts checking again when the PC is on.' : `Last heard ${agoText(age)}.`); }
    else if (s.id === 'bot') { head = plan ? 'Off today, your choice' : 'The bot is stopped'; sub = pauseLine || 'The PC is on, the bot is not running.'; }
    else if (s.id === 'pause') { head = `Paused until ${until}`; sub = `Your call.${ep.ka === true ? ' The 7-day keep-alive (1 MNQ) is still allowed.' : ''}`; }
    else if (s.id === 'lane') { head = 'Switched off'; sub = 'The PC says this bot is not placing trades.'; }
    else { head = `Stopped at: ${s.label}`; sub = s.saw ? `It saw ${s.saw}. ${s.say}.` : `${s.say}.`; }
  } else if (s) {
    tone = 'live'; head = s.id === 'trade' ? 'In a trade' : `Waiting for: ${s.label}`; sub = s.saw ? `So far ${s.saw}. ${s.say}.` : `${s.say}.`;
  } else if (!blind && key === 'rapid') { tone = 'live'; head = 'Waiting for a signal'; sub = 'It takes the LIT and ATLAS signals.'; }
  return { tone, at, head, sub, passed, gates, other: blind ? '' : strat.other, age };
}

// ------------------------------------------------------------------------------------------------ the picture
const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const WORD = { pass: 'Passed', stop: 'Stopped here', hold: 'Also no', now: 'Waiting here', wait: 'Not checked' };
const still = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } };
const INK = {
  dark: { on: [126, 205, 255], stop: [236, 244, 252], bad: [255, 122, 122], off: [120, 134, 150], floor: 'rgba(130,165,200,.16)' },
  light: { on: [6, 104, 178], stop: [22, 34, 48], bad: [180, 35, 24], off: [120, 132, 146], floor: 'rgba(30,60,90,.16)' },
};
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${Math.max(0, Math.min(1, a)).toFixed(3)})`;
const SP = 1.55, bend = (z) => Math.sin(z * 0.42) * 0.62;       // the road curves a little: the gates behind stay in sight

function scene(cv) {
  const c = cv.getContext('2d');
  let W = 0, H = 0, m = null, cam = 0, light = 0, raf = 0;
  const size = () => {
    const d = Math.min(3, window.devicePixelRatio || 1), w = cv.clientWidth, h = cv.clientHeight;
    if (!w || !h) return false;
    if (cv.width !== Math.round(w * d) || cv.height !== Math.round(h * d)) { cv.width = Math.round(w * d); cv.height = Math.round(h * d); }
    c.setTransform(d, 0, 0, d, 0, 0); W = w; H = h; return true;
  };
  const P = (x, y, z) => { const s = (H * 1.18) / (z - cam + 2.35); return [W / 2 + (x - bend(cam) * 0.8 + 0.42) * s, H * 0.3 + (1.02 - y) * s, s]; };
  const quad = (z, w, h, y0, r) => {                              // an upright rounded frame standing on the road
    const a = P(bend(z) - w, h, z), b = P(bend(z) + w, y0, z), rr = Math.min(r * a[2], (b[0] - a[0]) / 2);
    c.beginPath(); if (c.roundRect) c.roundRect(a[0], a[1], b[0] - a[0], b[1] - a[1], [rr, rr, rr * 0.25, rr * 0.25]); else c.rect(a[0], a[1], b[0] - a[0], b[1] - a[1]);
    return [a, b];
  };
  function glow(x, y, r, col, a) { const g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, rgba(col, a)); g.addColorStop(0.4, rgba(col, a * 0.32)); g.addColorStop(1, rgba(col, 0)); c.fillStyle = g; c.fillRect(x - r, y - r, r * 2, r * 2); }
  function gate(i, K) {
    const g = m.gates[i], z = i * SP, dz = z - cam + 2.35;
    if (dz < 0.75) return;
    const near = Math.max(0, Math.min(1, (dz - 1.2) / 1.1)), fog = near * Math.max(0.34, 1 - (dz - 2) / 13);
    const lit = Math.max(0, Math.min(1, (light - z) / 0.35 + 1));  // 0 = the light is not here yet
    const stop = i === m.at, col = g.state === 'pass' ? K.on : stop ? (m.tone === 'bad' ? K.bad : g.state === 'now' ? K.on : K.stop) : K.off;
    const on = (g.state === 'pass' || stop) ? lit : 0;
    const [a, b] = quad(z, 0.78, 1.62, 0, 0.2), w = b[0] - a[0], h = b[1] - a[1], cx = (a[0] + b[0]) / 2;
    if (on) glow(cx, b[1] - h * 0.42, h * (stop ? 0.95 : 0.7), col, (stop ? 0.26 : 0.17) * on * fog);
    if (on) { c.save(); c.translate(cx, b[1]); c.scale(1, 0.2); glow(0, 0, w * 0.95, col, 0.34 * on * fog); c.restore(); }   // its light on the road
    quad(z + 0.13, 0.78, 1.62, 0, 0.2); c.strokeStyle = rgba(col, (0.14 + 0.2 * on) * fog); c.lineWidth = Math.max(0.6, 0.016 * a[2]); c.stroke();   // the back edge: the glass has thickness
    quad(z, 0.78, 1.62, 0, 0.2);
    const pane = c.createLinearGradient(a[0], a[1], b[0], b[1]);
    const shut = stop && g.state === 'stop' ? on : 0;              // a gate that said no is a closed pane; one that passed is open
    pane.addColorStop(0, rgba(col, (0.05 + 0.27 * shut) * fog)); pane.addColorStop(0.46, rgba(col, (0.015 + 0.09 * shut) * fog));
    pane.addColorStop(0.5, rgba(col, (0.04 + 0.2 * shut) * fog)); pane.addColorStop(1, rgba(col, (0.02 + 0.1 * shut) * fog));
    c.fillStyle = pane; c.fill();
    const edge = c.createLinearGradient(a[0], a[1], b[0], b[1]);
    edge.addColorStop(0, rgba(col, (0.34 + 0.66 * on) * fog)); edge.addColorStop(0.55, rgba(col, (0.16 + 0.42 * on) * fog)); edge.addColorStop(1, rgba(col, (0.26 + 0.6 * on) * fog));
    c.strokeStyle = edge; c.lineWidth = Math.max(0.8, (0.022 + 0.014 * on) * a[2]); c.stroke();
  }
  function draw() {
    if (!m || !size()) return;
    const K = document.documentElement.dataset.scheme === 'light' ? INK.light : INK.dark, end = (m.gates.length - 1) * SP + 2;
    c.clearRect(0, 0, W, H);
    const z0 = cam - 1.2;
    for (const x of [-0.78, 0.78]) {                                // the road's two edges
      c.beginPath(); for (let z = z0; z <= end; z += 0.25) { const p = P(bend(z) + x, 0, z); if (z === z0) c.moveTo(p[0], p[1]); else c.lineTo(p[0], p[1]); }
      c.strokeStyle = K.floor; c.lineWidth = 1; c.stroke();
    }
    const col = m.tone === 'bad' ? K.bad : K.on, tip = Math.min(light, Math.max(0, m.at < 0 ? 0 : m.at) * SP - 0.12);
    for (let k = 0; k < 2; k++) {                                   // the light on the road, up to where the decision stands
      c.beginPath(); let first = true;
      for (let z = z0; z < tip + 0.12; z += 0.12) { const p = P(bend(z), 0, Math.min(z, tip)); if (first) { c.moveTo(p[0], p[1]); first = false; } else c.lineTo(p[0], p[1]); }
      const p0 = P(bend(z0), 0, z0), p1 = P(bend(tip), 0, tip), g = c.createLinearGradient(0, Math.min(H, p0[1]), 0, p1[1] - 0.01);
      g.addColorStop(0, rgba(col, 0)); g.addColorStop(1, rgba(col, k ? 0.95 : 0.2)); c.strokeStyle = g; c.lineWidth = k ? 1.8 : 9; c.lineCap = 'round'; if (tip > z0) c.stroke();
    }
    let done = false;
    for (let i = m.gates.length - 1; i >= 0; i--) {
      gate(i, K);
      if (!done && i * SP <= tip + SP) { const p = P(bend(tip), 0, tip); if (tip > z0 && i * SP <= tip + 0.2) { glow(p[0], p[1], Math.max(10, p[2] * 0.22), col, 0.85); done = true; } }
    }
  }
  const eyeOf = (i) => Math.max(0, i) * SP - 0.35;
  function run(camTo, lightTo, ms) {
    cancelAnimationFrame(raf);
    const c0 = cam, l0 = light, t0 = performance.now(), ease = (x) => 1 - Math.pow(1 - x, 3);
    if (still() || !ms) { cam = camTo; light = lightTo; draw(); return; }
    const step = (now) => { const x = Math.min(1, Math.max(0, (now - t0) / ms)), e = ease(x); cam = c0 + (camTo - c0) * e; light = l0 + (lightTo - l0) * e; draw(); if (x < 1) raf = requestAnimationFrame(step); };
    raf = requestAnimationFrame(step);
  }
  return {
    set(model, play) { m = model; const i = Math.max(0, m.at), ms = 900 + i * 170; if (play && !still()) { cam = -1.9; light = -2.4; run(eyeOf(i), i * SP, ms); } else run(eyeOf(i), i * SP, 0); return play && !still() ? ms : 0; },
    look(i) { run(eyeOf(i), light, 420); }, draw, stop() { cancelAnimationFrame(raf); },
  };
}

export function mount(host, opts) {
  const o = opts || {}; let sig = '', played = false, tm = [], open = null;
  host.classList.add('dp');
  const cv = mk('canvas', 'dp-cv'); cv.setAttribute('aria-hidden', 'true');
  const tx = o.text || mk('div', 'dp-t'), head = mk('h2', 'dp-h'), sub = mk('p', 'dp-s'), list = mk('ol', 'dp-l'), more = mk('details', 'dp-more'), sum = mk('summary', '', ''), list2 = mk('ol', 'dp-l'), other = mk('p', 'dp-o');
  if (!o.text) tx.append(head, sub); more.append(sum, list2, other); host.append(cv, tx, list, more);
  const view = scene(cv);
  function row(g, i) {
    const li = mk('li', `dp-r is-${g.state}`), b = mk('button', 'dp-b'); b.type = 'button'; li.dataset.gate = g.id;
    const n = mk('span', 'dp-n', g.state === 'pass' ? '✓' : i + 1); n.setAttribute('aria-hidden', 'true');
    const w = mk('span', 'dp-w'); w.append(mk('b', '', g.label), mk('span', '', [g.say, g.saw].filter(Boolean).join(' · ')));
    b.append(n, w); if (g.state !== 'wait') b.append(mk('span', 'dp-st', WORD[g.state]));
    b.setAttribute('aria-label', `Check ${i + 1}, ${g.label}: ${WORD[g.state]}. ${[g.say, g.saw].filter(Boolean).join('. ')}`);
    b.addEventListener('click', () => { host.querySelectorAll('.dp-r.is-look').forEach((x) => x.classList.remove('is-look')); li.classList.add('is-look'); view.look(i); });
    li.appendChild(b); return li;
  }
  function update(model) {
    const k = JSON.stringify([model.tone, model.head, model.sub, model.gates.map((g) => [g.id, g.state, g.say, g.saw])]);
    if (k === sig) return;
    sig = k; tm.forEach(clearTimeout); tm = [];
    host.dataset.tone = model.tone; head.textContent = model.head; sub.textContent = model.sub;
    list.textContent = ''; list2.textContent = '';
    const known = model.gates.reduce((n, g, i) => (g.state !== 'wait' ? i + 1 : n), 0), cut = o.fold === false ? model.gates.length : Math.max(known, 1);
    model.gates.forEach((g, i) => (i < cut ? list : list2).appendChild(row(g, i)));
    more.hidden = cut >= model.gates.length; other.textContent = model.other || ''; other.hidden = !model.other;
    sum.textContent = `Then ${model.gates.length - cut} more check${model.gates.length - cut === 1 ? '' : 's'}, in order`;
    if (open !== null) more.open = open;
    const once = window.OlyOnce, play = !played && model.at >= 0 && !(once && (once.instant || !once.first(`path:${location.pathname}`))); if (model.at >= 0) played = true;   // the trip waits for a real answer
    const ms = view.set(model, play), rows = [...list.children];
    rows.forEach((li, i) => { if (!ms) { li.classList.add('is-lit'); return; } tm.push(setTimeout(() => li.classList.add('is-lit'), ms * (0.3 + 0.6 * (i / Math.max(1, rows.length))))); });
  }
  more.addEventListener('toggle', () => { open = more.open; });
  const ro = window.ResizeObserver ? new ResizeObserver(() => view.draw()) : null; if (ro) ro.observe(cv);
  const mo = new MutationObserver(() => view.draw()); mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });
  return { update, destroy() { view.stop(); tm.forEach(clearTimeout); if (ro) ro.disconnect(); mo.disconnect(); host.textContent = ''; } };
}

/** trading_state.json, or null when it cannot be read */
export async function tradingState() {
  try { const r = await fetch(new URL('trading_state.json', import.meta.url).href, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (_) { return null; }
}
/** the owner's planned PC-off days (pc_off.json); none when it cannot be read */
export async function offDays() {
  try { const r = await fetch(new URL('../pc_off.json', import.meta.url).href + '?t=' + Math.floor(Date.now() / 60000), { cache: 'no-store' }); const j = r.ok ? await r.json() : null; return j && Array.isArray(j.days) ? j.days : []; } catch (_) { return []; }
}
if (typeof window !== 'undefined') { window.BOTS_PATH = { path, mount, offDays, pauseFrom, tradingState }; try { window.dispatchEvent(new Event('bots-path')); } catch (_) { /* */ } }
