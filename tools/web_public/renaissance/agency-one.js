// THE AGENCY TAB (renaissance/agency.html): who to call next, what to say, what happened. The thinking is in agency-onecore.js, the trade in
// agency_one.json, the thermostat in agency-dial.js. Everything he logs stays on this phone. The page never calls, texts, emails or sends:
// a phone link only opens his own dialler, a search only opens in his own browser. Text goes in with textContent, never as markup.
import * as C from './agency-onecore.js?v=1';
import { mount } from './agency-dial.js?v=1';
const D = document, H = D.documentElement, $ = (id) => D.getElementById(id), STEP = 14 * Math.PI / 180;
const calm = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } })();
const get = (k) => { try { return localStorage.getItem(k); } catch (_) { return null; } };
const put = (k, v) => { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); return true; } catch (_) { return false; } };
const el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const file = (u) => fetch(u).then((r) => (r.ok ? r.json() : null)).catch(() => null);
const MARKS = 'agency.leads.status.v1', SKY = 'agency.one.sky.v1', KIT = { rules: null, top: null, call: null };
const S = { cfg: null, bot: null, shops: [], own: false, state: C.parseLog(get(C.KEY)), wx: { line: '', say: '', snow: 0, rain: 0 }, due: [], all: [], i: 0, open: null, undo: null };
let dial = null, base = 0;                      // base = the ring angle that belongs to shop 0

const marks = () => { try { return JSON.parse(get(MARKS) || '{}') || {}; } catch (_) { return {}; } };
const now = () => Date.now(), today = () => C.local(now()).day;
const tick = (() => {                           // a soft click under the finger where the phone can give one: Android vibrates, an iPhone's own switch clicks
  let lab = null; return () => { try { if (navigator.vibrate) { navigator.vibrate(6); return; } if (!lab) { lab = el('label'); lab.hidden = true; const i = el('input'); i.type = 'checkbox'; i.setAttribute('switch', ''); lab.append(i); D.body.append(lab); } lab.click(); } catch (_) { /* no click, nothing lost */ } };
})();

// ---------------------------------------------------------------------------------------------- what is on the dial
function think(keep) {
  const id = keep || (S.due[S.i] && S.due[S.i].id), p = C.plan(S.shops, S.state, marks(), now());
  S.nocheck = !KIT.top;
  if (KIT.top) { const no = KIT.top.doNotContact(get); S.broken = no.broken.length > 0; for (const s of p.all) if (KIT.top.blocked(s, { phone: s.phone }, no) && s.st.do !== 'client') s.st = { do: 'stop', word: 'Do not call' }; }
  S.due = S.broken || S.nocheck ? [] : p.due.filter((s) => s.st.do !== 'stop'); S.all = p.all;
  const at = S.due.findIndex((s) => s.id === id); S.i = Math.max(0, Math.min(at >= 0 ? at : S.i, S.due.length - 1));
}
const cur = () => S.due[S.i] || null;
function paintShop(from) {
  const s = cur(), n = S.due.length, face = $('a1-dial'), name = $('a1-name');
  if (from) for (const x of [name, $('a1-why')]) if (!calm && x.animate) x.animate([{ opacity: .15, transform: `translateX(${from * 10}px)` }, { opacity: 1, transform: 'none' }], { duration: 170, easing: 'cubic-bezier(.22,.8,.24,1)' });
  $('a1-prev').disabled = S.i <= 0; $('a1-next').disabled = S.i >= n - 1;
  face.setAttribute('aria-valuemax', Math.max(1, n)); face.setAttribute('aria-valuenow', S.i + 1);
  if (!s) {
    const empty = !S.shops.length;
    if (S.nocheck) { $('a1-k').textContent = 'Stopped'; $('a1-fact').textContent = ''; name.textContent = 'Open it again'; name.dataset.len = 'm'; $('a1-why').textContent = 'The do-not-call check did not load, so nobody is shown.'; $('a1-go').textContent = 'Try again'; face.setAttribute('aria-valuetext', 'Stopped'); return; }
    $('a1-k').textContent = S.broken ? 'Stopped' : empty ? 'No shops yet' : 'Nobody is due'; $('a1-fact').textContent = '';
    name.textContent = S.broken ? 'Check your do-not-call list' : empty ? 'Add your list' : 'You called everyone'; name.dataset.len = 'm';
    $('a1-why').textContent = S.broken ? 'A saved list on this phone cannot be read, so nobody is shown until it is fixed.' : empty ? 'Paste the shops you want to call. They stay on this phone.' : 'The next ones come back on their own when a call is due.';
    $('a1-go').textContent = empty ? 'Add your list' : 'See the list'; face.setAttribute('aria-valuetext', name.textContent); return;
  }
  const W = { show: 'Show them', ask: 'Ask for the yes', back: 'Call back', again: 'Second try' };
  $('a1-k').textContent = s.st.do === 'show' ? W.show : W[s.st.stage] || (S.i === 0 ? 'Call first' : `${S.i + 1} of ${n}`);
  name.textContent = s.name; name.dataset.len = s.name.length > 34 ? 'l' : s.name.length > 22 ? 'm' : 's';
  $('a1-fact').textContent = C.siteWord(s, S.cfg);
  $('a1-why').textContent = C.why(s, s.st, S.wx, S.cfg, today());
  $('a1-go').textContent = s.st.do === 'show' ? 'Show them' : 'Call';
  face.setAttribute('aria-valuetext', [s.name, s.town, C.siteWord(s, S.cfg)].filter(Boolean).join(', '));
}
function turnTo(i, o = {}) {
  const n = S.due.length; if (!n) return; const j = Math.max(0, Math.min(n - 1, i)), d = Math.sign(j - S.i);
  if (dial && !o.held) dial.set({ turn: base + j * STEP });
  if (d) { S.i = j; paintShop(d); tick(); }
}
function warm() { const n = C.numbers(S.state, now(), paid()); if (dial) dial.set({ heat: Math.min(1, n.today / S.cfg.day_goal) }); return n; }
const paid = () => Number(S.bot && S.bot.money && S.bot.money.clients) || 0;

// ---------------------------------------------------------------------------------------------- the rest of the page: the same facts, in words
function paintRest() {
  const c = S.cfg, o = c.offer, n = warm(), g = C.goal(c, n, S.bot && S.bot.money);
  $('a1-day').textContent = n.today >= c.day_goal ? `${n.today} calls today. That's the day.` : `${n.today} of ${c.day_goal} calls today`;
  $('a1-offer').textContent = o.line; $('a1-more').textContent = o.more; $('a1-price').textContent = `${C.usd(o.setup)} once, then ${C.usd(o.monthly)} a month`;
  $('a1-sh').textContent = c.sample.title; $('a1-sl').textContent = c.sample.line;
  const at = cur(), who = at || { name: 'their shop', site: 'none', town: '' }, words = C.opener({ ...who, site: who.site || 'none' }, { stage: 'new' }, S.wx, c, me());
  $('a1-open-words').replaceChildren(...words.slice(0, 2).map((t) => { const p = el('p'), my = me() || '[your name]', at = t.indexOf(my + '.'); if (at < 0) { p.textContent = t; return p; } const b = el('button', '', my); b.type = 'button'; b.setAttribute('aria-label', 'Change your name'); b.onclick = () => { $('a1-me').hidden = false; $('a1-me-t').value = me(); $('a1-me-t').focus(); }; p.append(t.slice(0, at), b, t.slice(at + my.length)); return p; }));
  $('a1-run').replaceChildren(...[['Called', n.calls], ['Talked', n.talked], ['Want to see it', n.show], ['Clients', n.clients]].map(([k, v]) => { const d = el('div'); d.append(el('dt', '', k), el('dd', '', v.toLocaleString('en-US'))); if (!v) d.dataset.zero = ''; return d; }));
  const left = Math.max(0, c.calls_per_client - n.calls);
  $('a1-odds').textContent = n.clients ? `It took you ${C.plural(n.calls, 'call')} to get here.` : n.calls >= c.calls_per_client ? `That is more than the ${c.calls_per_client} calls the plan counted on. Change the first line you say, then keep going.` : `The plan counts on about ${c.calls_per_client} calls for the first client. ${n.calls ? left + ' to go.' : 'It starts with one.'}`;
  $('a1-mrr').textContent = C.usd(g.mrr); $('a1-of').textContent = `a month, of ${C.usd(g.of)}`; $('a1-bar').style.width = g.pct + '%';
  $('a1-math').textContent = g.more ? `One client is ${C.usd(o.setup)} now and ${C.usd(o.monthly)} every month. ${C.usd(g.of)} a month is ${C.plural(g.more, n.clients ? 'more client' : 'client', n.clients ? 'more clients' : 'clients')}.` : 'You are there.';
  $('a1-list-s').textContent = S.shops.length ? `${S.due.length} to call now, ${S.all.length} on ${S.own ? 'your own list, only on this phone' : 'the list'}` : 'Empty. Add the shops you want to call';
  const m = S.own ? '' : S.bot && Date.parse(S.bot.made); $('a1-fresh').textContent = m ? `The bot last looked for shops ${C.dayWord(C.local(m).day, today())}.` : '';
  const melt = new URLSearchParams({ t: c.sample.melt }); if (at) { melt.set('n', at.name); if (at.town) melt.set('w', at.town); melt.set('b', at.site === 'none' ? 'none' : 'old'); } $('a1-melt').href = '../agency/melt.html#' + melt;
  hours();
}
/** the hours: closed (not allowed now), ok (allowed, not the best), best. The rules and the good hours are the call app's own (callrules.json) */
function hours() {
  const w = KIT.rules ? KIT.call.windowStatus({ name: 'x', state: 'MD', trade: S.cfg.hours }, now(), KIT.rules, { defaultState: 'MD' }) : null, short = (t) => t.replace(':00', '').replace(/^today /, '');
  const next = w && w.next ? KIT.call.whenWords(w.code === 'closed' ? opens() : w.next.start, C.TZ, now()) : '';
  S.time = w && { ok: w.legal, best: w.code === 'best', next: short(next) };
  $('a1-open').textContent = !w ? '' : w.code === 'best' ? 'Good time to call' : w.legal ? (next ? `Best from ${S.time.next}` : 'Fine to call now') : next ? 'Calls open ' + S.time.next : 'No calls right now';
}
/** the next minute a call is allowed at all (looked up in steps of half an hour, two weeks at most) */
function opens() { let t = Math.ceil(now() / 18e5) * 18e5; for (let i = 0; i < 700; i++, t += 18e5) if (KIT.call.windowStatus({ name: 'x', state: 'MD', trade: S.cfg.hours }, t, KIT.rules, { defaultState: 'MD' }).legal) return t; return t; }
function paint(from) { think(); paintShop(from); paintRest(); }

// ---------------------------------------------------------------------------------------------- one call
const me = () => C.str(get('agency.one.me'), 30);
const phone = (p) => `(${p.slice(0, 3)}) ${p.slice(3, 6)}-${p.slice(6)}`;
const samplePage = () => new URL(`../agency/demos/${S.cfg.sample.id}/`, location.href).href;
function link(text, href, o = {}) { const a = el('a', 'hs-btn', text); a.href = href; if (o.main) a.dataset.main = ''; if (o.out) { a.target = '_blank'; a.rel = 'noopener noreferrer'; } return a; }
function sheet(s, practice) {
  const show = s.st.do === 'show', live = !practice && !!(S.time && S.time.ok), box = $('a1-call'), c = S.cfg;
  S.open = s; $('ac-name').textContent = s.name; $('ac-sub').textContent = [s.town, C.siteWord(s, c) !== s.town ? C.siteWord(s, c) : ''].filter(Boolean).join(', ');
  const w = $('ac-when'); w.hidden = live || show; w.textContent = practice || !S.time ? 'Practice: read it out loud three times.' : `Calls open ${S.time.next}. Until then, read it out loud.`;
  const words = C.opener(s, s.st, S.wx, c, me());
  $('ac-read').replaceChildren(...words.map((t) => el('p', '', t)));
  const back = $('ac-back'); back.replaceChildren(el('h3', '', 'If they say')); for (const b of c.back_at) { const d = el('details', 'hs-fold'); d.name = 'a1-back'; d.append(el('summary', '', b.they), el('p', '', b.you)); back.append(d); }
  const acts = $('ac-do'); acts.replaceChildren();
  if (show) { const cp = el('button', 'hs-btn', 'Copy the link'); cp.type = 'button'; cp.onclick = async () => { try { await navigator.clipboard.writeText(samplePage()); cp.textContent = 'Copied'; } catch (_) { cp.textContent = 'Could not copy'; } }; acts.append(link('Open the sample', samplePage(), { main: true, out: true }), cp); }
  else if (s.phone && live) acts.append(link('Call ' + phone(s.phone), 'tel:+1' + s.phone, { main: true }));
  else if (!practice) acts.append(link(s.phone ? 'Their number: ' + phone(s.phone) : 'Find their number', 'https://www.google.com/search?q=' + encodeURIComponent(`${s.name} ${s.town || c.home} phone number`), { main: live, out: true }));
  if (practice && !acts.childElementCount) { const b = el('button', 'hs-btn', 'Done'); b.type = 'button'; b.dataset.main = ''; b.onclick = () => box.close(); acts.append(b); }
  const R = show ? [['sent', 'I showed them'], ['yes', 'They signed'], ['later', 'Call back later'], ['no', 'Not interested']] : s.st.stage === 'ask' ? [['yes', 'They signed'], ['later', 'Call back later'], ['none', 'No answer'], ['no', 'Not interested']] : [['none', 'No answer'], ['later', 'Call back later'], ['show', 'Wants to see it'], ['no', 'Not interested']];
  const quiet = !live && !show, late = $('ac-late'); late.hidden = !quiet || practice; late.onclick = () => { late.hidden = true; $('ac-res').hidden = $('ac-never').hidden = false; };
  $('ac-res').hidden = $('ac-never').hidden = quiet || !!practice;
  $('ac-res').replaceChildren(...R.map(([k, t]) => { const b = el('button', 'hs-btn', t); b.type = 'button'; b.dataset.k = k; b.onclick = () => log(s, k, t); return b; }));
  box.querySelector('.a1-body').scrollTop = 0; box.showModal();
}
const MARK = { none: 'called', later: 'called', show: 'interested', sent: 'interested', no: 'no', yes: 'won' };
function log(s, k, word) {
  const before = { [C.KEY]: get(C.KEY), [MARKS]: get(MARKS) }, t = now();
  S.state = C.add(S.state, s, k, t); const m = marks(); m[s.id] = { ...(m[s.id] || {}), s: MARK[k], t, n: s.name, ...(s.phone ? { p: '+1' + s.phone } : {}) };
  const ok = put(C.KEY, JSON.stringify(S.state)) && put(MARKS, JSON.stringify(m));
  after(s, before, ok ? (k === 'yes' ? 'Your client. Take the deposit next.' : `Saved: ${word.toLowerCase()}`) : 'This phone did not save it. Private browsing is on.', k);
}
function never(s) {
  const before = { [MARKS]: get(MARKS), 'agency.calls.v1': get('agency.calls.v1') }; let ok = true;
  const W = KIT.top ? KIT.top.dncWrites(get, s, { phone: s.phone }, now()) : { [MARKS]: JSON.stringify({ ...marks(), [s.id]: { s: 'dnc', t: now(), n: s.name } }) };
  for (const [k, v] of Object.entries(W)) ok = put(k, v) && ok;
  after(s, before, ok ? `${s.name} is never shown again.` : 'This phone did not save it. Private browsing is on.');
}
function after(s, before, words, k) {
  $('a1-call').close(); const i = S.i; S.undo = () => { for (const [key, v] of Object.entries(before)) put(key, v); S.state = C.parseLog(get(C.KEY)); S.undo = null; say(''); think(s.id); if (dial) dial.set({ turn: base + S.i * STEP }); paintShop(); paintRest(); };
  S.i = i; think('none-of-them'); S.i = Math.min(i, Math.max(0, S.due.length - 1)); base = dial ? dial.get('turn') + STEP - S.i * STEP : 0;      // the ring moves on one shop, the list closes up behind it
  if (dial) dial.set({ turn: base + S.i * STEP, wake: 1 }); paintShop(1); paintRest(); say(words, k === 'yes');
  if (k === 'show') { const at = S.due.findIndex((d) => d.id === s.id); if (at >= 0) { turnTo(at); sheet(S.due[at]); return; } }      // they said yes to a look: the sample is one tap away, while they are on the phone
  $('a1-go').focus({ preventScroll: true });
}
function say(t, won) {
  const n = $('a1-note'); n.replaceChildren(); n.hidden = !t; if (!t) return; n.append(el('span', '', t));
  if (won) { const a = el('a', '', 'Open the closing room'); a.href = '../agency/offers/close.html'; a.style.color = 'var(--hs-acc)'; n.append(a); }
  const b = el('button', '', 'Undo'); b.type = 'button'; b.onclick = () => S.undo && S.undo(); n.append(b);
}

// ---------------------------------------------------------------------------------------------- the list
function listSheet() {
  const rows = S.all.map((s) => { const at = S.due.findIndex((d) => d.id === s.id), b = el(at >= 0 ? 'button' : 'div', 'hs-row'); if (at >= 0) { b.type = 'button'; if (s.st.rank < 3) b.dataset.on = ''; b.onclick = () => { $('a1-list').close(); turnTo(at); scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' }); }; } b.append(el('b', '', s.name), el('small', '', [s.town, C.siteWord(s, S.cfg)].filter((x, i, a) => x && a.indexOf(x) === i).join(', ')), el('em', '', s.st.word)); return b; });
  $('al-rows').replaceChildren(...rows); $('al-sub').textContent = S.all.length ? `${S.due.length} to call now, ${S.all.length} in all` : 'Nobody on it yet';
  $('al-public').hidden = !S.own; $('al-err').textContent = ''; $('a1-list').showModal();
}
function useShops() { const own = C.cleanList(get(C.LIST_KEY)); S.own = own.length > 0; S.shops = S.own ? own : C.fromBot(S.bot, S.cfg); }

// ---------------------------------------------------------------------------------------------- the hand on the ring
function hand() {
  const f = $('a1-dial'), g = $('a1-glass'); let on = null, last = null;
  const ang = (e) => { const r = f.getBoundingClientRect(); return Math.atan2(e.clientY - r.top - r.height / 2, e.clientX - r.left - r.width / 2); };
  f.addEventListener('pointerdown', (e) => { if (e.button) return; const glass = g.contains(e.target); on = { id: e.pointerId, glass, x: e.clientX, y: e.clientY, a: ang(e), sum: 0, from: S.i, moved: false }; if (!glass) { try { f.setPointerCapture(e.pointerId); } catch (_) { /* */ } f.classList.add('drag'); } if (dial) dial.set({ press: 1 }); });
  f.addEventListener('pointermove', (e) => {
    if (!on || e.pointerId !== on.id) { if (e.pointerType === 'mouse' && dial && !calm) { const r = f.getBoundingClientRect(); dial.set({ tx: .22 * ((e.clientX - r.left) / r.width - .5), ty: -.22 * ((e.clientY - r.top) / r.height - .5) }); } return; }
    if (on.glass) { if (Math.abs(e.clientX - on.x) > 26 && Math.abs(e.clientX - on.x) > 1.4 * Math.abs(e.clientY - on.y) && !on.moved) { on.moved = true; turnTo(S.i + (e.clientX < on.x ? 1 : -1)); } else if (Math.hypot(e.clientX - on.x, e.clientY - on.y) > 12) on.slid = true; return; }
    let d = ang(e) - on.a; if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; on.a = ang(e); on.sum += d; if (Math.abs(on.sum) > .03) on.moved = true;
    const n = S.due.length, raw = on.from * STEP + on.sum, max = Math.max(0, n - 1) * STEP, soft = raw < 0 ? -.35 * Math.tanh(-raw / .7) : raw > max ? max + .35 * Math.tanh((raw - max) / .7) : raw;
    if (dial) dial.set({ turn: base + soft }); turnTo(Math.round(Math.max(0, Math.min(max, raw)) / STEP), { held: true });
  });
  const up = (e) => { if (!on || e.pointerId !== on.id) return; const o = on; on = null; f.classList.remove('drag'); if (dial) dial.set({ press: 0, turn: base + S.i * STEP }); last = e.type === 'pointerup' ? o : null; };
  f.addEventListener('pointerup', up); f.addEventListener('pointercancel', up);
  // on the click, not on the finger lifting: a slow press counts, and the click cannot fall on the sheet that just opened (it could have pressed "No answer" there)
  g.addEventListener('click', () => { const o = last; last = null; if (!o || !(o.moved || o.slid)) go(); });
  f.addEventListener('keydown', (e) => { const k = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (k) { e.preventDefault(); turnTo(S.i + k); } else if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); turnTo(e.key === 'Home' ? 0 : S.due.length - 1); } else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
}
function go() { if (S.nocheck) return location.reload(); const s = cur(); if (s) sheet(s); else listSheet(); }

// ---------------------------------------------------------------------------------------------- the light on the wall: the real hour, the real sky
const hour = () => Math.max(0, Math.min(1, (C.local(now()).min - 420) / 660));
function light() { if (dial) dial.set({ day: H.dataset.scheme === 'light' ? 1 : 0, hour: hour(), snow: S.wx.snow, rain: S.wx.rain }); }
async function sky() {
  const P = S.cfg.place; let j = null; try { const k = JSON.parse(get(SKY) || 'null'); if (k && now() - k.t < 2 * 36e5) j = k.j; } catch (_) { /* */ }
  if (!j) { try { const r = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${P.lat}&longitude=${P.lon}&current=temperature_2m,weather_code&daily=temperature_2m_min,temperature_2m_max&temperature_unit=fahrenheit&timezone=America%2FNew_York&forecast_days=5`, { signal: AbortSignal.timeout(6000) }); if (r.ok) { j = await r.json(); put(SKY, JSON.stringify({ t: now(), j })); } } catch (_) { /* no weather: the page simply does not mention it */ } }
  if (!j) return; S.wx = C.weather(j, S.cfg, now()); light(); paintShop(); paintRest();
}

// ---------------------------------------------------------------------------------------------- start
/** The intro draws the same dial over this page. Two at once would make it stutter, so this one waits for the intro's last, still picture (it calls ready()) or its end. */
let still = false;
const filmFirst = () => new Promise((k) => { const t0 = performance.now(), look = () => { if (still || !D.querySelector('.oly-intro') || performance.now() - t0 > 9000) k(); else setTimeout(look, 30); }; look(); });
async function start() {
  const call = import('../agency/callcore.js').catch(() => null), rules = file('../agency/callrules.json');
  [S.cfg, S.bot, KIT.top] = await Promise.all([file('agency_one.json'), file('agency_bot.json'), import('../agency/leads/top100core.js').catch(() => null)]);   // no name before the do-not-call check is there
  if (!S.cfg) { $('a1-k').textContent = 'No connection'; $('a1-name').textContent = 'Open it again'; $('a1-name').dataset.len = 'm'; $('a1-why').textContent = 'The page could not load its own files. Your calls are safe on this phone.'; $('a1-go').textContent = 'Try again'; $('a1-go').onclick = () => location.reload(); return; }
  useShops(); think(); paintShop(); paintRest(); hand();               // the words and the buttons first, the drawing last
  $('a1-prev').onclick = () => turnTo(S.i - 1); $('a1-next').onclick = () => turnTo(S.i + 1); $('a1-go').onclick = go;
  $('a1-practice').onclick = () => sheet(cur() || { id: 'practice', name: 'their shop', town: '', site: 'none', phone: '', note: '', st: { do: 'call', stage: 'new' } }, true);
  $('a1-me').addEventListener('submit', (e) => { e.preventDefault(); put('agency.one.me', C.str($('a1-me-t').value, 30) || null); $('a1-me').hidden = true; paintRest(); });
  $('a1-list-btn').onclick = listSheet; $('ac-never').onclick = () => S.open && never(S.open);
  for (const d of D.querySelectorAll('dialog.a1-sheet')) { d.addEventListener('click', (e) => { if (e.target === d || e.target.closest('[data-close]')) d.close(); }); }
  $('al-form').addEventListener('submit', (e) => { e.preventDefault(); const shops = C.parseList($('al-text').value); if (!shops.length) { $('al-err').textContent = 'No shop found in that text. Start each line with the name.'; return; } if (!put(C.LIST_KEY, JSON.stringify({ v: 1, t: now(), shops }))) { $('al-err').textContent = 'This phone did not save it. Private browsing is on.'; return; } $('al-text').value = ''; again(); });
  $('al-public').onclick = () => { put(C.LIST_KEY, null); again(); };
  new MutationObserver(light).observe(H, { attributes: true, attributeFilter: ['data-scheme', 'class'] });
  D.addEventListener('visibilitychange', () => { if (!D.hidden) { S.state = C.parseLog(get(C.KEY)); paint(); light(); } }); setInterval(() => { if (!D.hidden) { hours(); light(); } }, 60000);
  Promise.all([call, rules]).then(([c, r]) => { KIT.call = c; KIT.rules = c && r; hours(); sky(); });
  await new Promise((k) => { requestAnimationFrame(() => setTimeout(k, 0)); setTimeout(k, 120); });      // the browser shows the words before it draws
  await filmFirst();
  const n0 = C.numbers(S.state, now(), paid());
  dial = mount($('a1-cv'), $('a1-dial'), { calm, held: () => D.hidden || H.classList.contains('oly-intro-on') });
  const film = H.classList.contains('oly-intro-on');                    // the intro ends on this very picture, so it has to stand there already
  if (dial) { dial.to({ day: H.dataset.scheme === 'light' ? 1 : 0, heat: calm || film ? Math.min(1, n0.today / S.cfg.day_goal) : 0, turn: base + S.i * STEP, ...(film ? { hour: hour() } : {}) }); dial.size(); light(); warm(); }
}
function again() { useShops(); S.i = 0; think('none-of-them'); S.i = 0; base = 0; if (dial) dial.set({ turn: 0 }); paintShop(); paintRest(); $('a1-list').close(); }
window.AGENCY1 = { heat: () => (S.cfg ? Math.min(1, C.numbers(S.state, now(), 0).today / S.cfg.day_goal) : 0), hour, ready: () => { still = true; } };      // for the intro: how warm the dial stands, where the light falls
start();
