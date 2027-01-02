// THE AGENCY TAB (renaissance/agency.html): the emails that wait for him first (he does not dial strangers, 12-30); behind the quiet row, or agency.html#calls,
// who to call next, what to say, what happened. The thinking is in agency-onecore.js, the trade in
// agency_one.json, the roof in agency-roof.js. Everything he logs stays on this phone. The page never calls, texts, emails or sends:
// a phone link only opens his own dialler, a search only opens in his own browser. Text goes in with textContent, never as markup.
import * as C from './agency-onecore.js?v=3';
import { mount, FULL } from './agency-roof.js?v=3';
const D = document, H = D.documentElement, $ = (id) => D.getElementById(id);
const calm = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } })();
const get = (k) => { try { return localStorage.getItem(k); } catch (_) { return null; } };
const put = (k, v) => { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); return true; } catch (_) { return false; } };
const el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const file = (u) => fetch(u).then((r) => (r.ok ? r.json() : null)).catch(() => null);
const MARKS = 'agency.leads.status.v1', SKY = 'agency.one.sky.v2', KIT = { rules: null, top: null, call: null };
const S = { cfg: null, bot: null, shops: [], own: false, state: C.parseLog(get(C.KEY)), wx: { line: '', snow: 0, rain: 0 }, away: 0, due: [], all: [], play: [], i: 0, open: null, undo: null };
let roof = null;

const marks = () => { try { return JSON.parse(get(MARKS) || '{}') || {}; } catch (_) { return {}; } };
const now = () => Date.now(), today = () => C.local(now()).day;
const tick = (() => {                           // a soft click under the finger where the phone can give one: Android vibrates, an iPhone's own switch clicks
  let lab = null; return (ms = 6) => { try { if (navigator.vibrate) { navigator.vibrate(ms); return; } if (!lab) { lab = el('label'); lab.hidden = true; const i = el('input'); i.type = 'checkbox'; i.setAttribute('switch', ''); lab.append(i); D.body.append(lab); } lab.click(); } catch (_) { /* no click, nothing lost */ } };
})();

// ---------------------------------------------------------------------------------------------- the emails (the first screen) or the calls
const NUM = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten'], ROOT = D.querySelector('main.a1');
/** JARVIS with this sentence in the line, not sent: no referrer, so more.html waits for his own tap */
function ask(a, words) { a.href = 'more.html?ask=' + encodeURIComponent(words); a.rel = 'noreferrer'; a.referrerPolicy = 'no-referrer'; return a; }
const mailing = () => ROOT.dataset.mode === 'mail';
function mode(m) { ROOT.dataset.mode = m; for (const id of ['a1-who', 'a1-roof']) $(id).style.cursor = m === 'mail' ? 'default' : ''; }
function paintMail() {
  const m = S.cfg.mail || {}, n = Math.max(0, Math.floor(Number(m.written) || 0));
  $('a1-k').textContent = n ? 'Waiting for you' : 'Emails'; const name = $('a1-name'); name.dataset.len = 's'; name.textContent = n ? `${NUM[n] || n} email${n === 1 ? ' is' : 's are'} written` : 'No email is written yet';
  $('a1-fact').hidden = true; $('a1-why').textContent = n === 1 ? String(m.line).replace(/^They need/, 'It needs') : String(m.line || ''); $('a1-mh').textContent = n === 1 ? 'What it waits for' : 'What they wait for';
  if (m.start) ask($('a1-mail-go'), m.start.ask).textContent = m.start.go;
  $('a1-needs').replaceChildren(...(m.needs || []).map((x) => { const a = ask(el('a', 'hs-row'), x.ask); a.append(el('b', '', x.need), el('small', '', x.why)); return a; }));
  $('a1-steps').replaceChildren(...(m.how || []).map((t) => el('li', '', t)));
}
/** calls: the first screen is the next roofer (or his call sheet); mail: the emails again. The address says which, so a reload stays */
function turn(m) { mode(m); history.replaceState(history.state, '', location.pathname + location.search + (m === 'calls' ? '#calls' : '')); paint(); scrollTo({ top: 0, behavior: 'auto' }); const f = $('a1-name'); f.tabIndex = -1; f.focus({ preventScroll: true }); }

// ---------------------------------------------------------------------------------------------- who is up
function think(keep) {
  const id = keep || (S.due[S.i] && S.due[S.i].id), p = C.plan(S.shops, S.state, marks(), now(), S.cfg.try_days);
  S.nocheck = !KIT.top;
  if (KIT.top) { const no = KIT.top.doNotContact(get); S.broken = no.broken.length > 0; for (const s of p.all) if (KIT.top.blocked(s, { phone: s.phone }, no) && s.st.do !== 'client') s.st = { do: 'stop', word: 'Do not call' }; }
  S.due = S.broken || S.nocheck ? [] : p.due.filter((s) => s.st.do !== 'stop'); S.all = p.all; S.play = S.broken || S.nocheck ? [] : p.play.filter((s) => s.st.do !== 'stop');
  const at = S.due.findIndex((s) => s.id === id); S.i = Math.max(0, Math.min(at >= 0 ? at : S.i, S.due.length - 1));
}
const cur = () => S.due[S.i] || null;
function paintShop(from) {
  if (mailing()) return paintMail();
  const s = cur(), n = S.due.length, name = $('a1-name'), put4 = (k, who, why, go) => { $('a1-k').textContent = k; $('a1-fact').textContent = ''; $('a1-fact').hidden = true; name.textContent = who; name.dataset.len = 's'; $('a1-why').textContent = why; $('a1-go').textContent = go; };
  const sheetless = !s && (S.away || S.own) && !S.nocheck && !S.broken; for (const [id, off] of [['a1-file', !sheetless], ['a1-get', !sheetless], ['a1-how', !sheetless], ['a1-go', sheetless], ['a1-prev', !s], ['a1-next', !s]]) $(id).hidden = off;
  if (from && !calm) for (const x of [name, $('a1-fact'), $('a1-why')]) if (x.animate) x.animate([{ opacity: .1, transform: `translateX(${from * 14}px)` }, { opacity: 1, transform: 'none' }], { duration: 190, easing: 'cubic-bezier(.22,.8,.24,1)' });
  $('a1-prev').disabled = S.i <= 0; $('a1-next').disabled = S.i >= n - 1;
  if (S.nocheck) return put4('Stopped', 'Open it again', 'The do-not-call check did not load, so nobody is shown.', 'Try again');
  if (S.broken) return put4('Stopped', 'Check your do-not-call list', 'A saved list on this phone cannot be read, so nobody is shown until it is fixed.', 'See the list');
  if (!s && S.own) return put4('This sheet is done', 'Open the next call sheet', 'You called everyone on it. Visits and call-backs stay.', 'See the list');
  if (!s && S.away) return put4('Names stay private', 'Open your call sheet', `The next ${S.cfg.shops} are ready.`, 'See the list');
  if (!s && S.shops.length) return put4('Nobody is due', 'You called everyone', 'The next ones come back on their own when a call is due.', 'See the list');
  if (!s) return put4('No list yet', 'Add your list', `Open the bot's call sheet or paste the ${S.cfg.shops} you want to call. They stay on this phone.`, 'Add your list');
  const K = { book: 'Wants to see it', visit: 'Show them today', ask: 'Ask for the yes', back: 'Call back', again: s.st.word };
  $('a1-k').textContent = K[s.st.stage] || (S.i === 0 ? 'Call first' : `${S.i + 1} of ${n}`);
  name.textContent = s.name; name.dataset.len = s.name.length > 34 ? 'l' : s.name.length > 22 ? 'm' : 's';
  $('a1-fact').textContent = C.where(s); $('a1-fact').hidden = !C.where(s);
  $('a1-why').textContent = C.why(s, s.st, S.wx, S.cfg, today());
  $('a1-go').textContent = s.st.stage === 'book' ? 'Pick the day' : s.st.do === 'show' ? 'Show them' : 'Call';
}
function turnTo(i) { const n = S.due.length; if (!n || mailing()) return; const j = Math.max(0, Math.min(n - 1, i)), d = Math.sign(j - S.i); if (d) { S.i = j; if (S.undo) { S.undo = null; say(''); } paintShop(d); tick(); if (roof) roof.nudge(d); } }
const paid = () => Number(S.bot && S.bot.money && S.bot.money.clients) || 0;

// ---------------------------------------------------------------------------------------------- the roof: his calls, one shingle each
/** what lies there: { n, n0, goal }. The ridge is reached = every course is full */
function laid() { const r = C.roof(S.state, now(), S.cfg.calls_per_client), kinds = []; for (const i of r.lit) kinds[i] = 1; return { n: r.full ? FULL : r.n, n0: r.full ? FULL : r.n0, goal: r.full ? 0 : S.cfg.day_goal, full: r.full, home: r.home, calls: r.n, kinds }; }
function paintRoof(how) {
  const r = laid(), n = C.numbers(S.state, now(), paid()), left = S.cfg.calls_per_client - n.calls, box = $('a1-roof');
  box.setAttribute('aria-label', r.full ? 'The roof is finished.' : `The roof: ${r.calls} of ${S.cfg.calls_per_client} shingles, one for every call. ${n.today} of ${S.cfg.day_goal} today.`);
  const mark = { 50: 'A quarter of the roof', 100: 'Half the roof', 150: 'Three quarters of the roof' }[r.calls]; $('a1-hero').dataset.at = r.home ? 'home' : 'bare';
  $('a1-ridge').textContent = r.home ? 'Roof on, lights on' : r.full ? 'You reached the ridge' : mark ? `${mark} is on` : n.calls ? `Goal: first client in ${C.plural(left, 'call')}` : 'Every call lays one shingle'; $('a1-ridge').hidden = !mark && !r.full && n.calls > 0 && (left <= 0 || n.clients > 0);
  if (!roof) return; const all = { n0: r.n0, goal: r.goal, kinds: r.kinds, home: r.home };
  if (how === 'lay' && !r.full) { roof.set(all); roof.lay(r.n, (nail) => tick(nail ? 6 : 18), { big: n.today === S.cfg.day_goal, mark: mark ? r.calls : 0 }); } else if (how) { tick(18); roof.finish(r.home ? 1900 : 1200, () => { roof.set({ n0: FULL, goal: 0 }); tick(24); }, r.home); } else roof.set({ ...all, n: r.n });
}

// ---------------------------------------------------------------------------------------------- the rest of the page: the same facts, in words
function paintRest() {
  const c = S.cfg, o = c.offer, n = C.numbers(S.state, now(), paid()), g = C.goal(c, n, S.bot && S.bot.money), v = blanks();
  $('a1-day').textContent = n.today >= c.day_goal ? `${n.today} calls today. That's the day.` : `${n.today} of ${c.day_goal} calls today`;
  $('a1-offer').textContent = o.line; $('a1-more').textContent = o.more; $('a1-price').textContent = `${v.setup} to start, then ${v.monthly} a month. ${['', 'One month', 'Two months', 'Three months'][o.min_months] || o.min_months + ' months'} minimum, so ${v.cost} to try.`; $('a1-cost').textContent = C.fill(o.why, v); $('a1-never').textContent = o.never;
  $('a1-sh').textContent = c.sample.title; $('a1-sl').textContent = c.sample.line;
  const at = cur(), my = v.me, words = C.opener(at || { site: 'none' }, { stage: 'new' }, c, v);
  $('a1-open-words').replaceChildren(...words.map((t) => { const p = el('p'), i = t.indexOf(my + ' '); if (i < 0) { p.textContent = t; return p; } const b = el('button', '', my); b.type = 'button'; b.setAttribute('aria-label', 'Change your name'); b.onclick = () => { $('a1-me').hidden = false; $('a1-me-t').value = me(); $('a1-me-t').focus(); }; p.append(t.slice(0, i), b, t.slice(i + my.length)); return p; }));
  const quiet = mailing() && !n.calls && !n.clients; $('a1-run').hidden = $('a1-odds').hidden = quiet;      // no calls and none planned: four zeros and a promise about 200 calls say nothing
  $('a1-run').replaceChildren(...[['Called', n.calls], ['Talked', n.talked], ['Want to see it', n.show], ['Clients', n.clients]].map(([k, x]) => { const d = el('div'); d.append(el('dt', '', k), el('dd', '', x.toLocaleString('en-US'))); if (!x) d.dataset.zero = ''; return d; }));
  $('a1-play').hidden = !S.play.length; $('a1-play').replaceChildren(...S.play.slice(0, 6).map((s) => { const b = el('button', 'hs-row'); b.type = 'button'; b.append(el('b', '', s.name), el('small', '', C.where(s)), el('em', '', s.st.word)); b.onclick = () => sheet(s); return b; }));
  const left = Math.max(0, c.calls_per_client - n.calls), days = C.plural(Math.ceil(left / c.day_goal), 'working day');
  $('a1-odds').textContent = n.clients ? `It took you ${C.plural(n.calls, 'call')} to get here.` : !left ? `That is more than the ${c.calls_per_client} calls the plan counted on. Change the first line you say, then keep going.` : n.calls ? `${C.plural(left, 'call')} to go: ${days} at ${c.day_goal} a day. About ${c.calls_per_client} calls to a first client is our estimate, not a promise.` : `About ${c.calls_per_client} calls: ${days} at ${c.day_goal} a day. This is our estimate, not a promise.`;
  const road = $('a1-road'), nd = Math.max(1, Math.ceil(c.calls_per_client / c.day_goal)); road.hidden = !!n.clients || !left || quiet;
  if (!road.hidden) { road.firstElementChild.replaceChildren(...Array.from({ length: nd }, (_, i) => { const d = el('i'); d.style.setProperty('--f', Math.max(0, Math.min(1, (n.calls - i * c.day_goal) / Math.min(c.day_goal, c.calls_per_client - i * c.day_goal))).toFixed(3)); return d; })); $('a1-road-a').textContent = `${C.plural(n.calls, 'call')} made`; $('a1-road-b').textContent = 'your first client'; }
  $('a1-mrr').textContent = C.usd(g.mrr); $('a1-of').textContent = `a month, of ${C.usd(g.of)}`; $('a1-bar').style.width = g.pct + '%';
  $('a1-math').textContent = `One client is ${v.setup} now, then ${v.monthly} a month: ${v.year} in the first year.`;
  $('a1-grow').replaceChildren(...[...[5, 15].filter((k) => k > n.clients).map((k) => [`${k} clients`, `${C.usd(k * o.monthly)} a month`]), g.more ? [`${n.clients + g.more} clients`, `your ${C.usd(g.of)} goal`] : ['You are there', `${C.usd(g.mrr)} a month`]].map(([k, x]) => { const d = el('div'); d.append(el('dt', '', k), el('dd', '', x)); return d; }));
  $('a1-list-s').textContent = S.shops.length ? `${S.due.length} to call now, ${S.all.length} on ${S.own ? 'your own list, only on this phone' : 'the list'}` : S.away ? 'The names are on your private sheet' : `Empty. Add the ${S.cfg.shops} you want to call`;
  const m = S.own ? '' : S.bot && Date.parse(S.bot.made); $('a1-fresh').textContent = m ? `The bot last looked for ${S.cfg.shops} ${C.dayWord(C.local(m).day, today())}.` : '';
  const melt = new URLSearchParams({ t: c.sample.melt }); if (at) { melt.set('n', at.name); if (at.town) melt.set('w', at.town); melt.set('b', at.site === 'none' ? 'none' : 'old'); } $('a1-melt').href = '../agency/melt.html#' + melt;
  hours();
}
const blanks = (fact) => C.blanks(S.cfg, me(), today(), fact);
/** the hours: closed (not allowed now), ok (allowed, not the best), best. The rules and the good hours are the call app's own (callrules.json) */
function hours() {
  const w = KIT.rules ? KIT.call.windowStatus({ name: 'x', state: 'MD', trade: S.cfg.hours }, now(), KIT.rules, { defaultState: 'MD' }) : null, short = (t) => t.replace(':00', '').replace(/^today /, '');
  const next = w && w.next ? KIT.call.whenWords(w.code === 'closed' ? opens() : w.next.start, C.TZ, now()) : '';
  S.time = w && { ok: w.legal, best: w.code === 'best', next: short(next) };
  $('a1-open').textContent = !w ? '' : w.code === 'best' ? 'Good time to call' : w.legal ? (next ? `Best from ${S.time.next}` : 'Fine to call now') : next ? 'Calls open ' + S.time.next : 'No calls right now';
}
/** the next minute a call is allowed at all (looked up in steps of half an hour, two weeks at most) */
function opens() { let t = Math.ceil(now() / 18e5) * 18e5; for (let i = 0; i < 700; i++, t += 18e5) if (KIT.call.windowStatus({ name: 'x', state: 'MD', trade: S.cfg.hours }, t, KIT.rules, { defaultState: 'MD' }).legal) return t; return t; }
function paint(from) { think(); paintShop(from); paintRest(); paintRoof(); }

// ---------------------------------------------------------------------------------------------- one call
const me = () => C.str(get('agency.one.me'), 30);
const phone = (p) => `(${p.slice(0, 3)}) ${p.slice(3, 6)}-${p.slice(6)}`;
const maps = (s) => 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(`${s.name} ${s.town || S.cfg.area.town} MD`);
const samplePage = () => new URL(`../agency/demos/${S.cfg.sample.id}/`, location.href).href;
function link(text, href, o = {}) { const a = el('a', 'hs-btn', text); a.href = href; if (o.main) a.dataset.main = ''; if (o.out) { a.target = '_blank'; a.rel = 'noopener noreferrer'; } return a; }
function sheet(s, practice) {
  const c = S.cfg, st = s.st, show = st.do === 'show' || st.stage === 'visit', book = st.stage === 'book', first = !show && (!st.stage || st.stage === 'new' || st.stage === 'again'), live = !practice && !!(S.time && S.time.ok), box = $('a1-call'); let fact = '';
  S.open = s; $('ac-name').textContent = practice ? 'Practice' : s.name; $('ac-sub').textContent = practice ? 'Read it out loud three times' : [C.where(s), C.siteWord(s, c).toLowerCase()].filter(Boolean).join(', ');
  const w = $('ac-when'); w.hidden = live || show || !!practice; w.textContent = !S.time ? 'Read it out loud before you call.' : `Calls open ${S.time.next}. Until then, read it out loud.`;
  const read = () => { const v = blanks(fact), P = C.opener(s, st, c, v).map((t) => el('p', '', t)); if (first) P.push(el('p', 'a1-cue', c.say.then)); $('ac-read').replaceChildren(...P);
    const back = $('ac-back'); back.hidden = show && !book; back.replaceChildren(el('h3', '', 'If they say')); for (const b of c.back_at) { const d = el('details', 'hs-fold'); d.name = 'a1-back'; d.append(el('summary', '', b.they), el('p', '', C.fill(b.you, v))); back.append(d); } };
  // the one true thing he saw on a weak website, or the day he stops by
  const chips = $('ac-chips'), chip = (t, on) => { const b = el('button', 'hs-btn', t); b.type = 'button'; b.onclick = () => on(b); return b; }; chips.replaceChildren(); chips.hidden = !(book || (first && s.site === 'weak'));
  if (book) { chips.append(el('span', '', 'When do you stop by?')); let d = today(); const row = [d]; for (let i = 0; i < 4; i++) row.push(d = C.plusWork(d, 1)); for (const x of row) { const t = C.dayWord(x, today()); chips.append(chip(t.charAt(0).toUpperCase() + t.slice(1), () => log(s, 'visit', 'Visit ' + t, x))); } }
  else if (!chips.hidden) { chips.append(el('span', '', 'Look at their website. What did you see?')); for (const f of c.facts) { const b = chip(f.tap, () => { fact = fact === f.say ? '' : f.say; for (const x of chips.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b && !!fact)); read(); }); b.setAttribute('aria-pressed', 'false'); chips.append(b); } }
  read(); const k = $('ac-check'); k.hidden = !first; k.replaceChildren(el('b', '', 'Look before you call'), el('span', '', c.look), ...(c.check[s.site] ? [el('span', '', c.check[s.site])] : []));
  const acts = $('ac-do'); acts.replaceChildren(); acts.toggleAttribute('data-tel', !show && !practice && !!s.phone);
  if (show) { const cp = el('button', 'hs-btn', 'Copy the link'); cp.type = 'button'; cp.onclick = async () => { try { await navigator.clipboard.writeText(samplePage()); cp.textContent = 'Copied'; } catch (_) { cp.textContent = 'Could not copy'; } }; acts.append(link('Open the sample', samplePage(), { main: true, out: true }), cp); }
  else if (practice) { const b = el('button', 'hs-btn', 'Done'); b.type = 'button'; b.dataset.main = ''; b.onclick = () => box.close(); acts.append(b); }
  else if (s.phone) acts.append(link('Look them up', maps(s), { out: true }), live ? link('Call ' + phone(s.phone), 'tel:+1' + s.phone, { main: true }) : el('span', 'a1-num', phone(s.phone)));
  else acts.append(link('Find their number', maps(s), { main: live, out: true }));
  if (first && !practice && s.web) acts.insertBefore(link('Their website', s.web, { out: true }), acts.lastChild);
  const R = show ? [['sent', 'I showed them'], ['yes', 'They signed'], ['later', 'Call back later'], ['no', 'Not interested']] : st.stage === 'ask' ? [['yes', 'They signed'], ['later', 'Call back later'], ['none', 'No answer'], ['no', 'Not interested']] : [['none', 'No answer'], ['later', 'Call back later'], ['show', 'Wants to see it'], ['no', 'Not interested']];
  const quiet = !live && !show, late = $('ac-late'); late.hidden = !quiet || !!practice; late.onclick = () => { late.hidden = true; $('ac-res').hidden = $('ac-never').hidden = false; };
  $('ac-res').hidden = $('ac-never').hidden = quiet || !!practice;
  $('ac-res').replaceChildren(...R.map(([k, t]) => { const b = el('button', 'hs-btn', t); b.type = 'button'; b.dataset.k = k; b.onclick = () => log(s, k, t); return b; }));
  box.showModal(); box.querySelector('.a1-body').scrollTop = 0;
}
/** they asked for another day: which one? The call is saved already; no answer here = the next working day */
function when(s) {
  const box = $('a1-call'), t = today(), next = C.plusWork(t, 1), cap = (x) => x.charAt(0).toUpperCase() + x.slice(1); let mar = C.plusWork(`${+t.slice(0, 4) + (+t.slice(5, 7) > 2 ? 1 : 0)}-02-28`, 1); if (mar.slice(5, 7) === '02') mar = C.plusWork(mar, 1);
  const days = [1, 2, 3, 5].map((n) => [cap(C.dayWord(C.plusWork(t, n), t)), C.plusWork(t, n)]); if (Date.parse(mar) - Date.parse(t) > 21 * 864e5) days.push(['In March', mar]);
  S.open = s; $('ac-name').textContent = s.name; $('ac-sub').textContent = 'Call back'; for (const id of ['ac-when', 'ac-check', 'ac-back', 'ac-res', 'ac-never', 'ac-late']) $(id).hidden = true;
  const chips = $('ac-chips'); chips.hidden = false; chips.replaceChildren(el('span', '', 'When do they want the call?'), ...days.map(([w, d]) => { const b = el('button', 'hs-btn', w); b.type = 'button'; b.onclick = () => { S.state = C.setDay(S.state, s.id, 'later', d); const ok = put(C.KEY, JSON.stringify(S.state)); box.close(); think(); paintShop(); paintRest(); fall(); say(ok ? `Saved: call back ${w === 'In March' ? 'in March' : C.dayWord(d, t)}` : 'This phone did not save it. Private browsing is on.', ok ? '' : 'bad'); }; return b; }));
  $('ac-read').replaceChildren(el('p', 'a1-cue', `Thank them and hang up. Until that day they stay off your screen.`));
  const b = el('button', 'hs-btn', `${cap(C.dayWord(next, t))} is fine`); b.type = 'button'; b.dataset.main = ''; b.onclick = () => { box.close(); fall(); }; $('ac-do').toggleAttribute('data-tel', false); $('ac-do').replaceChildren(b); box.showModal();
}
const MARK = { none: 'called', later: 'called', show: 'interested', visit: 'interested', sent: 'interested', no: 'no', yes: 'won' };
function log(s, k, word, day) {
  const before = { [C.KEY]: get(C.KEY), [MARKS]: get(MARKS) }, t = now(), was = C.numbers(S.state, t).calls;
  S.state = C.add(S.state, s, k, t, day); const m = marks(); m[s.id] = { ...(m[s.id] || {}), s: MARK[k], t, n: s.name, ...(s.phone ? { p: '+1' + s.phone } : {}) };
  const ok = put(C.KEY, JSON.stringify(S.state)) && put(MARKS, JSON.stringify(m));
  after(s, before, ok ? (k === 'yes' ? 'Your client. Take the deposit next.' : `Saved: ${word.toLowerCase()}`) : 'This phone did not save it. Private browsing is on.', k, was);
}
function never(s) {
  const before = { [MARKS]: get(MARKS), 'agency.calls.v1': get('agency.calls.v1') }; let ok = true;
  const W = KIT.top ? KIT.top.dncWrites(get, s, { phone: s.phone }, now()) : { [MARKS]: JSON.stringify({ ...marks(), [s.id]: { s: 'dnc', t: now(), n: s.name } }) };
  for (const [k, v] of Object.entries(W)) ok = put(k, v) && ok;
  after(s, before, ok ? `${s.name} is never shown again.` : 'This phone did not save it. Private browsing is on.');
}
/** the roof shows the answer once the call window is shut. Every tap that shuts it calls this itself; the window's own close event (Escape) comes only with the next drawn frame, late on a busy phone */
function fall() { if (S.owed == null || $('a1-call').open) return; const how = S.owed; S.owed = null; paintRoof(how); }
function after(s, before, words, k, was) {
  $('a1-call').close(); const i = S.i, bad = /did not save/.test(words);
  S.i = i; think('none-of-them'); S.i = Math.min(i, Math.max(0, S.due.length - 1)); if (k !== 'show') scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' });
  const how = k === 'yes' ? 'finish' : k && C.numbers(S.state, now()).calls > was ? 'lay' : ''; paintShop(1); paintRest();
  S.owed = how || S.owed || ''; if (k !== 'show' && k !== 'later') fall();      // else one more question comes first: the shingle falls when he sees the roof again
  S.undo = () => { for (const [key, v] of Object.entries(before)) put(key, v); S.state = C.parseLog(get(C.KEY)); S.undo = S.owed = null; say(''); think(s.id); paintShop(); paintRest(); paintRoof(); };
  say(words, bad ? 'bad' : k === 'yes' ? 'won' : '');
  if (k === 'show') { const at = S.due.findIndex((d) => d.id === s.id); if (at >= 0) { S.i = at; paintShop(); sheet(S.due[at]); return; } }      // they said yes to a look: pick the day while they are on the phone
  if (k === 'later') return when(s);
  $('a1-go').focus({ preventScroll: true });
}
function say(t, kind) {
  const n = $('a1-note'); n.replaceChildren(); n.hidden = !t; $('a1-open').hidden = !!t; $('a1-day').hidden = !!t && !!kind; delete n.dataset.quiet; if (!t) return; if (!kind) n.dataset.quiet = ''; n.append(el('span', '', t));
  if (kind === 'won') { const a = el('a', '', 'Open the closing room'); a.href = '../agency/offers/close.html'; n.replaceChildren(el('b', '', 'Your client.'), a); }
  if (!S.undo) return; const b = el('button', '', 'Undo'); b.type = 'button'; b.onclick = () => S.undo && S.undo(); n.append(b);
}

// ---------------------------------------------------------------------------------------------- the list
function listSheet() {
  const rows = S.all.map((s) => { const at = S.due.findIndex((d) => d.id === s.id), b = el(at >= 0 || S.play.includes(s) ? 'button' : 'div', 'hs-row'); if (at < 0 && S.play.includes(s)) { b.type = 'button'; b.onclick = () => { $('a1-list').close(); sheet(s); }; } if (at >= 0) { b.type = 'button'; if (s.st.rank < 3) b.dataset.on = ''; b.onclick = () => { $('a1-list').close(); S.i = at; paintShop(); paintRest(); scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' }); }; } b.append(el('b', '', s.name), el('small', '', [C.where(s), C.siteWord(s, S.cfg).toLowerCase()].filter(Boolean).join(', ')), el('em', '', s.st.word)); return b; });
  $('al-rows').replaceChildren(...rows); $('al-sub').textContent = S.all.length ? `${S.due.length} to call now, ${S.all.length} in all` : S.away ? 'The names are on your private sheet' : 'Nobody on it yet';
  $('al-public').hidden = !S.own; $('al-file').parentElement.toggleAttribute('data-main', !S.shops.length); $('al-use').toggleAttribute('data-main', !!S.shops.length); $('al-err').textContent = ''; $('a1-list').showModal();
}
function useShops() { const own = C.cleanList(get(C.LIST_KEY)); S.own = own.length > 0; const all = S.own ? own : C.fromBot(S.bot, S.cfg); const seen = all.filter((s) => !C.hidden(s)); S.away = all.length - seen.length; S.shops = C.carry(seen, S.state, marks(), now(), S.cfg.try_days); }

// ---------------------------------------------------------------------------------------------- the finger: a tap on the name or the roof calls, a slide picks the next one
function hand() {
  let on = null, last = null; const boxes = [$('a1-who'), $('a1-roof')];
  for (const f of boxes) {
    f.addEventListener('pointerdown', (e) => { if (!e.button) { on = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false }; last = null; } });
    f.addEventListener('pointermove', (e) => { if (!on || e.pointerId !== on.id) return; const dx = e.clientX - on.x, dy = e.clientY - on.y; if (!on.moved && Math.abs(dx) > 26 && Math.abs(dx) > 1.4 * Math.abs(dy)) { on.moved = true; turnTo(S.i + (dx < 0 ? 1 : -1)); } else if (Math.hypot(dx, dy) > 12) on.slid = true; });
    const up = (e) => { if (on && e.pointerId === on.id) { last = on; on = null; } }; f.addEventListener('pointerup', up); f.addEventListener('pointercancel', () => { on = last = null; });
    // on the click, not on the finger lifting: a slow press counts, and the click cannot fall on the sheet that just opened
    f.addEventListener('click', () => { const o = last; last = null; if (!o || !(o.moved || o.slid)) go(); });
  }
  addEventListener('keydown', (e) => { if (e.target.closest('input, textarea, dialog') || D.querySelector('dialog[open]') || e.metaKey || e.ctrlKey || e.altKey) return; const k = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (k) { e.preventDefault(); turnTo(S.i + k); } });
}
function go() { if (mailing()) return; if (S.nocheck) return location.reload(); const s = cur(); if (s) sheet(s); else listSheet(); }

// ---------------------------------------------------------------------------------------------- the light on the roof: the real hour, the real sky
/** the camera leans a little with the mouse on a computer; never when he says "hold still". Nothing moves on scroll (his rule, 2027-01-01) */
function lean() { if (!matchMedia('(hover: hover)').matches) return; let x = 0, on = 0; const f = () => { on = 0; if (roof) roof.lean(0, x); }; $('a1-hero').addEventListener('pointermove', (e) => { x = e.clientX / innerWidth * 2 - 1; if (!on) on = requestAnimationFrame(f); }); }
const hour = () => Math.max(0, Math.min(1, (C.local(now()).min - 420) / 660));
function light() { if (roof) roof.set({ day: H.dataset.scheme === 'light' ? 1 : 0, hour: hour(), snow: S.wx.snow, rain: S.wx.rain }); }
async function sky() {
  const P = S.cfg.area; let j = null; try { const k = JSON.parse(get(SKY) || 'null'); if (k && now() - k.t < 2 * 36e5) j = k.j; } catch (_) { /* */ }
  if (!j) { try { const r = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${P.lat}&longitude=${P.lon}&current=weather_code&daily=wind_gusts_10m_max,precipitation_sum,snowfall_sum&wind_speed_unit=mph&precipitation_unit=inch&timezone=America%2FNew_York&past_days=2&forecast_days=5`, { signal: AbortSignal.timeout(6000) }); if (r.ok) { j = await r.json(); put(SKY, JSON.stringify({ t: now(), j })); } } catch (_) { /* no weather: the page simply does not mention it */ } }
  if (!j) return; S.wx = C.weather(j, S.cfg, now()); light(); paintShop(); paintRest();
}

// ---------------------------------------------------------------------------------------------- start
async function start() {
  mode(location.hash === '#calls' ? 'calls' : 'mail');
  const call = import('../agency/callcore.js').catch(() => null), rules = file('../agency/callrules.json');
  [S.cfg, S.bot, KIT.top] = await Promise.all([file('agency_one.json'), file('agency_bot.json'), import('../agency/leads/top100core.js').catch(() => null)]);   // no name before the do-not-call check is there
  if (!S.cfg) { mode('calls'); $('a1-k').textContent = 'No connection'; $('a1-name').textContent = 'Open it again'; $('a1-name').dataset.len = 'm'; $('a1-why').textContent = 'The page could not load its own files. Your calls are safe on this phone.'; $('a1-go').textContent = 'Try again'; $('a1-go').onclick = () => location.reload(); return; }
  useShops(); think(); paintShop(); paintRest(); paintRoof(); hand();               // the words and the buttons first, the drawing last
  $('a1-prev').onclick = () => turnTo(S.i - 1); $('a1-next').onclick = () => turnTo(S.i + 1); $('a1-go').onclick = go;
  $('a1-practice').onclick = () => sheet({ ...(cur() || { id: 'practice', name: '', town: '', site: 'none', phone: '' }), st: { do: 'call', stage: 'new' } }, true);
  $('a1-me').addEventListener('submit', (e) => { e.preventDefault(); put('agency.one.me', C.str($('a1-me-t').value, 30) || null); $('a1-me').hidden = true; paintRest(); });
  $('a1-list-btn').onclick = listSheet; $('a1-calls').onclick = () => turn('calls'); $('a1-mails').onclick = () => turn('mail'); addEventListener('hashchange', () => { if (location.hash === '#calls' && mailing()) turn('calls'); }); $('ac-never').onclick = () => S.open && never(S.open);
  for (const d of D.querySelectorAll('dialog.a1-sheet')) { d.addEventListener('click', (e) => { if (e.target === d || e.target.closest('[data-close]')) { d.close(); fall(); } }); d.addEventListener('close', () => { fall(); if (roof) roof.go(); }); }
  const use = (text, none) => { const shops = C.parseList(text); if (!shops.length) { $('al-err').textContent = none; return; } if (!put(C.LIST_KEY, JSON.stringify({ v: 1, t: now(), shops }))) { $('al-err').textContent = 'This phone did not save it. Private browsing is on.'; return; } $('al-text').value = ''; if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {}); again(); S.undo = null;
    const t = cur() ? `${C.plural(S.due.length, S.cfg.shop)} to call, only on this phone` : 'You already called everyone on that one'; say(t, cur() ? 'in' : 'bad'); setTimeout(() => { if (!S.undo && $('a1-note').textContent === t) say(''); }, 7000); };
  $('al-form').addEventListener('submit', (e) => { e.preventDefault(); use($('al-text').value, 'No name found in that text. Start each line with the name.'); });
  const pick = async (e) => { const f = e.target.files[0], hero = e.target.id === 'a1-file-in', no = 'No names and numbers in that file. Pick the one Claude sent you: today.txt or today.html.'; e.target.value = ''; if (!f) return; use(f.size < 4e6 ? await f.text().catch(() => '') : '', no); if (hero && !S.shops.length) say(no, 'bad'); };
  for (const id of ['al-file', 'a1-file-in']) $(id).addEventListener('change', pick); 
  // one tap: what he copied in the chat. The phone asks once if it may; a no, or something else on the clipboard, opens the box to paste into
  $('a1-get').onclick = async () => { let t = ''; try { t = await navigator.clipboard.readText(); } catch (_) { /* he said no, or this browser cannot */ } if (C.parseList(t).some((s) => s.phone)) return use(t, ''); listSheet(); $('al-err').textContent = t ? 'What you copied has no names and numbers in it. Copy the list in the chat, then try again.' : 'Press and hold in the box, then tap Paste.'; $('al-text').focus(); };
  $('al-line').onclick = async () => { const b = $('al-line'); try { await navigator.clipboard.writeText(S.cfg.sheet_line); b.textContent = 'Copied. Paste it to Claude'; } catch (_) { b.textContent = 'Could not copy'; } };
  $('al-public').onclick = () => { put(C.LIST_KEY, null); again(); };
  new MutationObserver(light).observe(H, { attributes: true, attributeFilter: ['data-scheme', 'class'] });
  D.addEventListener('visibilitychange', () => { if (!D.hidden) { S.state = C.parseLog(get(C.KEY)); paint(); light(); } }); setInterval(() => { if (!D.hidden) { hours(); light(); } }, 60000);
  Promise.all([call, rules]).then(([c, r]) => { KIT.call = c; KIT.rules = c && r && r.trades && r.trades[S.cfg.hours] ? { ...r, trades: { ...r.trades, [S.cfg.hours]: { ...r.trades[S.cfg.hours], win: S.cfg.best || r.trades[S.cfg.hours].win } } } : null; hours(); sky(); });      // the law from the call app, the best hours from the trade's own file
  await new Promise((k) => { requestAnimationFrame(() => setTimeout(k, 0)); setTimeout(k, 120); });      // the browser shows the words before it draws
  raise(); lean();
}
/** the drawing goes up; a phone that cannot draw it (or took it away) gets a still of the same house, and the words count the calls */
function raise() {
  const still = (on) => { $('a1-hero').toggleAttribute('data-still', on); };
  roof = mount($('a1-cv'), $('a1-roof'), { calm, held: () => D.hidden, quiet: () => H.classList.contains('oly-intro-on') || (innerWidth < 700 && !!D.querySelector('dialog[open]')), lost: () => { roof = null; still(true); }, back: raise, drawn: () => still(false) }); if (!roof) still(true);
  if (roof) { const r = laid(); roof.to({ n0: r.n0, goal: r.goal, kinds: r.kinds, home: r.home, n: r.n, day: H.dataset.scheme === 'light' ? 1 : 0, hour: hour() }); roof.size(); light(); }
}
function again() { useShops(); S.i = 0; think('none-of-them'); S.i = 0; paintShop(); paintRest(); $('a1-list').close(); scrollTo({ top: 0 }); }
start();
