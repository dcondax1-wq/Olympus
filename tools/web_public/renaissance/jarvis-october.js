/* THE OCTOBER SCREEN: JARVIS on a computer as it stood on his PC on October 7, 2026 (owner 2027-01-01: "try to bring back the exact old copy we had").
 * Every panel, button and word of that evening in its old place (measured on the picture: 1440 x 900, css in jarvis-october.css), and every one of them does something:
 *   SYSTEM CORE        the computer's own numbers (reactor-stats.js through 'rx:pc'); nobody answers = "--", the battery from the browser when it tells
 *   AWAITING APPROVAL  what the engine may not do without his Yes (tool decide_queue), Yes and No right here
 *   TO-DO              the Planner's one list on this device ('ren.planner.tasks', plancore.js): add, tick off
 *   FOREX FACTORY      nq/hubs/events.json + nq/news_week.json: this week's US news, what is next counts down
 *   ADD-ONS            a verse (King James, public domain) and a quote a day, from the lists below: nothing is asked of the internet
 *   the head           KALSHI box = the paper bot's own file (kalshi/cloud_paper.json), said as paper. Never a balance of his
 *   CHAT .. RESEARCH   what his question is read as: the words he typed go through read() first, he sees them as they were asked
 *   the command bar    the page's own ask box moved down here; CORE, FULL SCREEN, WAKE WORD, LOOK, VOICE, SEND, KILL, LOOK AT MY SCREEN, AI KEY, THEME, HOLD-TO-TALK, ALERTS
 * Only with html[data-oct] (the first lines of more.html): every wide screen since the owner's "I want this exact look for Jarvis" (2027-01-01), unless he picked the new one (localStorage 'jarvis.pc' = 'new', or ?pc=new for one visit).
 * The core, the globe and the floor are jarvis-reactor.js as ever; it reads data-oct for the old places. Words go in with textContent only. Nothing here trades.
 * window.JOCT = { read, mode, refresh }        Test: tests/test_jarvis_october.cjs */
const D = document, W = window, R = D.documentElement, $ = (id) => D.getElementById(id), HERE = new URL('.', import.meta.url).href;
const el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const keep = { get(k) { try { return localStorage.getItem(k); } catch (_) { return null; } }, set(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (_) { /* this visit only */ } } };
const json = (p) => fetch(new URL(p, HERE), { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null), arr = (x) => (Array.isArray(x) ? x : []);
const ET = (o, t) => new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', ...o }).format(t || new Date()), dayOf = (t) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(t || new Date());

export const VERSES = [['And he shall be like a tree planted by the rivers of water, that bringeth forth his fruit in his season; his leaf also shall not wither; and whatsoever he doeth shall prosper.', 'Psalms 1:3'],
  ['Commit thy works unto the LORD, and thy thoughts shall be established.', 'Proverbs 16:3'], ['I can do all things through Christ which strengtheneth me.', 'Philippians 4:13'],
  ['Have not I commanded thee? Be strong and of a good courage; be not afraid, neither be thou dismayed: for the LORD thy God is with thee whithersoever thou goest.', 'Joshua 1:9'],
  ['Trust in the LORD with all thine heart; and lean not unto thine own understanding. In all thy ways acknowledge him, and he shall direct thy paths.', 'Proverbs 3:5-6'],
  ['But they that wait upon the LORD shall renew their strength; they shall mount up with wings as eagles; they shall run, and not be weary; and they shall walk, and not faint.', 'Isaiah 40:31'],
  ['The LORD is my shepherd; I shall not want.', 'Psalms 23:1'], ['And let us not be weary in well doing: for in due season we shall reap, if we faint not.', 'Galatians 6:9'],
  ['Wealth gotten by vanity shall be diminished: but he that gathereth by labour shall increase.', 'Proverbs 13:11'], ['The thoughts of the diligent tend only to plenteousness; but of every one that is hasty only to want.', 'Proverbs 21:5'],
  ['He becometh poor that dealeth with a slack hand: but the hand of the diligent maketh rich.', 'Proverbs 10:4'], ['Seest thou a man diligent in his business? he shall stand before kings; he shall not stand before mean men.', 'Proverbs 22:29'],
  ['But seek ye first the kingdom of God, and his righteousness; and all these things shall be added unto you.', 'Matthew 6:33'], ['Ask, and it shall be given you; seek, and ye shall find; knock, and it shall be opened unto you.', 'Matthew 7:7'],
  ['What shall we then say to these things? If God be for us, who can be against us?', 'Romans 8:31'], ['God is our refuge and strength, a very present help in trouble.', 'Psalms 46:1'],
  ['The LORD is my light and my salvation; whom shall I fear? the LORD is the strength of my life; of whom shall I be afraid?', 'Psalms 27:1'], ['This is the day which the LORD hath made; we will rejoice and be glad in it.', 'Psalms 118:24'],
  ['Commit thy way unto the LORD; trust also in him; and he shall bring it to pass.', 'Psalms 37:5'], ['For God hath not given us the spirit of fear; but of power, and of love, and of a sound mind.', '2 Timothy 1:7'],
  ['And whatsoever ye do, do it heartily, as to the Lord, and not unto men.', 'Colossians 3:23'], ['If any of you lack wisdom, let him ask of God, that giveth to all men liberally, and upbraideth not; and it shall be given him.', 'James 1:5'],
  ['Iron sharpeneth iron; so a man sharpeneth the countenance of his friend.', 'Proverbs 27:17'], ['So teach us to number our days, that we may apply our hearts unto wisdom.', 'Psalms 90:12'],
  ['For a just man falleth seven times, and riseth up again: but the wicked shall fall into mischief.', 'Proverbs 24:16'], ['Watch ye, stand fast in the faith, quit you like men, be strong.', '1 Corinthians 16:13'], ['Keep thy heart with all diligence; for out of it are the issues of life.', 'Proverbs 4:23']];
export const QUOTES = [['Be happy now, without reason - or you never will be at all.', 'Dan Millman'], ['Little strokes fell great oaks.', 'Benjamin Franklin'], ['Nothing great was ever achieved without enthusiasm.', 'Ralph Waldo Emerson'], ['If there is no struggle, there is no progress.', 'Frederick Douglass'],
  ['Well done is better than well said.', 'Benjamin Franklin'], ['Our life is frittered away by detail. Simplify, simplify.', 'Henry David Thoreau'], ['To strive, to seek, to find, and not to yield.', 'Alfred, Lord Tennyson'], ['Always bear in mind that your own resolution to succeed is more important than any other one thing.', 'Abraham Lincoln'],
  ['Better three hours too soon than a minute too late.', 'William Shakespeare'], ['He that can have patience can have what he will.', 'Benjamin Franklin'], ['Do the thing, and you shall have the power.', 'Ralph Waldo Emerson'], ['Our doubts are traitors, and make us lose the good we oft might win, by fearing to attempt.', 'William Shakespeare'],
  ['Diligence is the mother of good luck.', 'Benjamin Franklin'], ['The journey of a thousand li commenced with a single step.', 'Lao Tzu'], ['They can conquer who believe they can.', 'Virgil'], ['Beware of little expenses; a small leak will sink a great ship.', 'Benjamin Franklin'],
  ['Things do not change; we change.', 'Henry David Thoreau'], ['Learning without thought is labour lost; thought without learning is perilous.', 'Confucius'], ['Lost time is never found again.', 'Benjamin Franklin'], ['No pessimist ever discovered the secret of the stars.', 'Helen Keller'], ['Do every act of thy life as if it were the last.', 'Marcus Aurelius'], ['No gains without pains.', 'Benjamin Franklin']];

/* ------------------------------------------------------------------ what his question is read as */
const MODES = [['CHAT', '#a855f7', 'everyday conversation, quick answers'], ['CODE', '#38a8f0', 'pages, apps and scripts, written for you'], ['TRADE', '#34d07f', 'your accounts, the bots and the market, read only'], ['RESEARCH', '#e08f24', 'looked up, with where it came from']];
let mode = 0; const TRADING = /\b(?:nq|es|mnq|trad\w*|accounts?|atlas|zlarior|bots?|pay ?outs?|stops?|market|news|draw ?down|floor|room|lit|loss\w*|wins?|won|lost|p ?& ?l|risk|futures|fed|cpi|kalshi|evals?)\b/i;
const DONE = /^\W*(?:yes|yep|yeah|no|nope|ok(?:ay)?|stop|cancel|undo|next|more|thanks?|thank you|hey|hi|hello|mute|unmute|never ?mind)\b|^.{0,3}$/i;
/** the words as they are asked: in CHAT as he typed them; never touched when they already say it, or when they are a yes, a no or a command */
export function read(text, m = mode) {
  const t = String(text || '').trim(); if (!m || !t || DONE.test(t) || /^(?:brief me|say that again|what can you do)/i.test(t)) return t;
  if (m === 1) return /\b(?:code|script|program|function|page|website|site|app|bug|html|css|python|javascript|sql|build|regex)\b/i.test(t) ? t : `Write the code for this: ${t}`;
  if (m === 2) return TRADING.test(t) ? t : `${t.replace(/[?.!\s]+$/, '')} in my trading${/\?$/.test(t) ? '?' : ''}`;
  return /\b(?:research|look (?:it |this |that )?up|search|find (?:out|me)|sources?)\b/i.test(t) ? t : `Research ${/^(?:what|who|how|why|when|where|is|are|does|do|can|which)\b/i.test(t) ? 'this: ' : ''}${t}`;
}

/* ------------------------------------------------------------------ this week's news */
const SPEECH = /^(?:panel |opening |closing |fireside )?(?:speech|speaks|discussion|remarks|testimony|conversation|lecture|interview)[^:]*:\s*(.+)$/i;
export const named = (t) => { const m = SPEECH.exec(String(t || '')); if (!m) return String(t || ''); const who = m[1].replace(/,.*$/, '').trim().split(/\s+/); return who.length > 1 ? `FOMC Member ${who[who.length - 1]} Speaks` : m[1]; };
/** high and medium of this week and the next days, in order: [{ date, time, title, impact, f, p }] */
export function week(E, A, today) {
  const t0 = new Date(today + 'T12:00:00Z'), mon = new Date(t0.getTime() - ((t0.getUTCDay() + 6) % 7) * 864e5).toISOString().slice(0, 10), end = new Date(t0.getTime() + 8 * 864e5).toISOString().slice(0, 10), L = [];
  for (const e of [...arr(E && E.events), ...arr(A && A.events)]) { if (!e || !/^\d{4}-\d\d-\d\d$/.test(e.date) || !/^\d\d:\d\d$/.test(e.time) || !/^(high|medium)$/.test(e.impact) || e.date < mon || e.date > end) continue; const x = arr(e.lines)[0] || {}, title = named(x.t && arr(e.lines).length === 1 ? x.t : e.title); if (L.some((y) => y.date === e.date && y.time === e.time && (y.title === title || y.impact === 'high' && e.impact === 'high'))) continue; L.push({ date: e.date, time: e.time, title, impact: e.impact, f: x.f || '', p: x.p || '' }); }
  return L.sort((a, b) => (a.date + a.time < b.date + b.time ? -1 : 1)).slice(0, 24);
}
const clock12 = (hm) => { const h = +hm.slice(0, 2); return `${h % 12 || 12}:${hm.slice(3)} ${h < 12 ? 'AM' : 'PM'}`; };
/** minutes from now to a New York wall time (both read as wall time: right to the minute except in the one night the clocks change) */
const until = (e) => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date()).map((x) => [x.type, x.value])); return (Date.parse(`${e.date}T${e.time}:00Z`) - Date.parse(`${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}:00Z`)) / 6e4; };
export const left = (m) => { m = Math.max(0, Math.round(m)); const d = Math.floor(m / 1440), h = Math.floor(m % 1440 / 60); return d ? `T-${d}D ${h}H` : h ? `T-${h}H ${m % 60}M` : `T-${m}M`; };

/* ------------------------------------------------------------------ the screen */
function screen() {
  const host = $('jhud'), form = $('ask'), field = $('q'); if (!host || !form || $('oct')) return null; const box = el('div'); box.id = 'oct'; box.setAttribute('role', 'region'); box.setAttribute('aria-label', 'JARVIS');
  box.innerHTML = `<i class="fr"></i><i class="fr"></i><i class="fr"></i><i class="fr"></i>
<header class="hd"><span class="on"><i></i>SYSTEM ONLINE</span><svg class="ecg" viewBox="0 0 56 18" aria-hidden="true"><path d="M0 14h24l3-2 2 2 2-12 2 15 2-3 4-4 4 4h13v-3"/></svg><a class="nm" href="home.html" title="Back to Olympus Home">J.A.R.V.I.S.</a>
<button type="button" class="pl s" data-do="key">Change key</button><a class="pl" href="index.html">Modules</a><a class="pl" href="../kalshi/">Kalshi</a><a class="pl" href="trading.html">Futures</a><a class="pl" href="https://www.instagram.com/" target="_blank" rel="noopener noreferrer">Instagram</a>
<a class="kx" href="../kalshi/"><span>Kalshi paper</span><b>--</b><small></small></a><a class="pl br" href="second-brain.html" aria-label="Your second brain"><svg viewBox="0 0 24 21" aria-hidden="true"><path d="M11 2.500C9 .8 6 1.300 5.200 3.400 2.900 3.600 1.600 5.700 2.300 7.700.7 8.900.7 11.400 2.200 12.600c-.4 2.200 1.400 4.200 3.600 4 .8 2 3.600 2.700 5.200 1.200zM13 2.500C15 .8 18 1.300 18.800 3.400c2.300.2 3.600 2.300 2.900 4.300 1.600 1.200 1.600 3.700.1 4.900.4 2.200-1.400 4.200-3.600 4-.8 2-3.600 2.700-5.200 1.200z"/><path fill="none" d="M5.400 7.200c1.400-.5 2.500 0 3 1.100M6 12.700c.6-1.300 1.800-1.800 3-1.400M18.600 7.200c-1.400-.5-2.500 0-3 1.100M18 12.700c-.6-1.300-1.800-1.800-3-1.400"/></svg></a><time class="ck"></time></header>
<nav class="md" aria-label="What you ask for"></nav><p class="ms" role="status"></p>
<div class="co l"><canvas class="sky" aria-hidden="true"></canvas><section class="pn sc" aria-label="The computer JARVIS runs on"><h2>System core</h2></section><section class="pn ap" aria-label="Awaiting approval"><h2>Awaiting approval</h2><div class="al" role="status"></div></section>
<section class="pn td" aria-label="To-do"><h2>To-do</h2><ul></ul><form><input name="t" type="text" placeholder="Add a task..." aria-label="Add a task" autocomplete="off" maxlength="200"><div class="tr"><input name="d" type="datetime-local" aria-label="Due"><input name="m" type="number" min="1" max="1440" placeholder="min" aria-label="Minutes it takes"><select name="p" aria-label="Priority"><option value="2">high</option><option value="3" selected>med</option><option value="0">low</option></select></div><button class="pl">Add task</button></form></section></div>
<div class="co r"><section class="pn fx" aria-label="US news this week"><h2>Forex factory · USD<small></small></h2><p class="lg"><i></i><span>High</span><i></i><span>Medium</span></p><div class="fl"></div></section><section class="pn ad" aria-label="Add-ons"><h2>Add-ons</h2><h3>Verse of the day</h3><blockquote class="v"></blockquote><p class="ref"></p><h3>Quote of the day</h3><blockquote class="q"></blockquote></section></div>
<p class="st"></p><i class="sb"></i><div class="cm"><span class="cw">COMMAND</span></div>`;
  const q = (s) => box.querySelector(s); for (const p of box.querySelectorAll('.pn')) p.append(el('i', 'k1'), el('i', 'k2'), el('i', 'k3'));
  const bar = q('.cm'); bar.append(form); host.append(box);
  const asks = () => { if (field.placeholder !== 'Ask Jarvis') field.placeholder = 'Ask Jarvis'; }; asks(); new MutationObserver(asks).observe(field, { attributes: true, attributeFilter: ['placeholder'] });
  const say = (t) => { const l = $('jline'); if (l) l.textContent = t; };

  /* the one size */
  const size = () => { const w = innerWidth, h = innerHeight, k = Math.min(1.6, w / 1440, Math.max(h / 900, .8)); R.style.setProperty('--ok', k.toFixed(4)); R.style.setProperty('--oh', (h / k / 900).toFixed(4)); }; size(); addEventListener('resize', size);

  /* the clock, the word under the core */
  const ck = q('.ck'), st = q('.st'), WORD = { idle: 'STANDBY', listening: 'LISTENING', thinking: 'THINKING', speaking: 'SPEAKING', alert: 'ALERT' }, word = () => { const s = host.dataset.state || 'idle'; st.textContent = WORD[s] || 'STANDBY'; st.dataset.s = s; };
  const tick = () => { if (!D.hidden) ck.textContent = ET({ hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }); }; tick(); setInterval(tick, 1000); word(); new MutationObserver(word).observe(host, { attributes: true, attributeFilter: ['data-state'] });
  const net = () => { const o = q('.on'); o.dataset.off = navigator.onLine === false ? '1' : '0'; o.lastChild.textContent = navigator.onLine === false ? 'OFFLINE' : 'SYSTEM ONLINE'; }; net(); addEventListener('online', net); addEventListener('offline', net);

  /* chat, code, trade, research */
  const md = q('.md'), ms = q('.ms'), setMode = (i) => { mode = i; [...md.children].forEach((b, j) => b.setAttribute('aria-pressed', j === i ? 'true' : 'false')); ms.textContent = `${MODES[i][0]} · ${MODES[i][2]}`; };
  MODES.forEach(([n, c], i) => { const b = el('button', 'dia', n); b.type = 'button'; b.style.setProperty('--d', c); b.addEventListener('click', () => { setMode(i); field.focus(); }); md.append(b); }); setMode(0);
  form.addEventListener('submit', () => { const t = read(field.value); if (t !== field.value.trim()) field.value = t; }, true);

  /* system core */
  const sc = q('.sc'), rows = {}; for (const [n, k] of [['CPU', 'cpu'], ['RAM', 'ram'], ['DISK', 'disk'], ['POWER', 'battery']]) { const r = el('div', 'ba no'), i = el('i'); r.setAttribute('role', 'img'); i.append(el('b')); r.append(el('span', '', n), i, el('strong', '', '--')); sc.insertBefore(r, sc.querySelector('.k1')); rows[k] = r; }
  let cell = null, pc = null; const stats = () => { for (const k in rows) { let v = pc && pc.on ? pc[k] : null; if (k === 'battery' && v == null) v = cell; const r = rows[k], n = v == null ? null : Math.round(v); r.classList.toggle('no', n === null); r.dataset.h = n === null ? '' : k === 'battery' ? (n <= 15 ? '2' : n <= 30 ? '1' : '') : n >= 90 ? '2' : n >= 70 ? '1' : ''; r.querySelector('b').style.setProperty('--v', n || 0); r.lastChild.textContent = n === null ? '--' : n + '%'; r.setAttribute('aria-label', `${r.firstChild.textContent}: ${n === null ? 'no number' : n + ' percent'}`); } sc.title = pc && pc.on ? (pc.name || 'This computer') : 'These fill in when Olympus runs on this computer'; };
  addEventListener('rx:pc', (e) => { pc = e.detail; stats(); }); pc = W.JHOME && W.JHOME.room && W.JHOME.room.pc; stats(); if (navigator.getBattery) navigator.getBattery().then((b) => { const f = () => { if (b.charging && b.level === 1 && b.chargingTime === 0 && b.dischargingTime === Infinity) return; cell = b.level * 100; stats(); }; f(); b.addEventListener('levelchange', f); }).catch(() => {});      // a computer without a battery says "full and charging": that is not a number

  /* awaiting approval */
  const al = q('.al'); let asked = ''; async function yes() {
    const OS = W.OS; let L = []; if (OS && OS.run) { try { const r = await OS.run('decide_queue', {}); L = arr(r && (r.approvals || (r.data && r.data.approvals))).filter((a) => a && a.id && a.do); } catch (_) { L = []; } } const k = JSON.stringify(L.map((a) => a.id)); if (k === asked) return; asked = k; al.textContent = ''; if (!L.length) { al.append(el('p', '', 'No actions pending.')); return; }
    for (const a of L.slice(0, 2)) { const r = el('div', 'rq'), put = (t, v, c) => { const b = el('button', 'pl ' + c, t); b.type = 'button'; b.addEventListener('click', async () => { b.disabled = true; try { const x = await OS.post('approve', { id: a.id, yes: v }); say((x && x.say) || (v ? 'Done.' : 'Left alone.')); } catch (_) { say('That did not go through. Ask me again.'); } asked = ''; yes(); }); return b; }; r.append(el('span', '', `${a.do}${a.to ? `, to ${a.to}` : ''}`), put('Yes', true, 'g'), put('No', false, 'r')); al.append(r); } if (L.length > 2) al.append(el('p', '', `and ${L.length - 2} more: ask "what waits for my yes"`));
  } al.append(el('p', '', 'No actions pending.')); yes(); for (const n of ['olympus:os', 'jarvis:reply', 'olympus:news']) addEventListener(n, () => setTimeout(yes, 400)); setInterval(() => D.hidden || yes(), 60000);

  /* to-do: the Planner's list on this device */
  const td = q('.td ul'), add = q('.td form'), KEY = 'ren.planner.tasks'; let P = null; const load = () => { let v = []; try { v = JSON.parse(keep.get(KEY) || '[]'); } catch (_) { v = []; } return P ? P.normTasks(arr(v)) : []; }, save = (L) => { keep.set(KEY, JSON.stringify(L)); list(); if (W.JHOME) W.JHOME.refresh(); };
  function list() {
    const today = dayOf(), L = load().filter((t) => !t.done && t.status !== 'someday').sort((a, b) => (a.due || '9') < (b.due || '9') ? -1 : (a.due || '9') > (b.due || '9') ? 1 : (a.time || '99') < (b.time || '99') ? -1 : (a.time || '99') > (b.time || '99') ? 1 : (a.prio || 4) - (b.prio || 4)); td.textContent = '';
    if (!L.length) { const e = el('li', 'mt', 'Nothing to do. Add a task, or tell Jarvis "add finish the report by 5pm, takes an hour".'); e.style.display = 'block'; e.style.border = 0; td.append(e); return; }
    for (const t of L.slice(0, 60)) { const r = el('li'), b = el('button'), d = t.due ? (t.due === today ? 'today' : ET({ month: 'short', day: 'numeric' }, new Date(t.due + 'T16:00:00Z'))) : ''; b.type = 'button'; b.setAttribute('aria-label', `Done: ${t.text}`); b.addEventListener('click', () => { const A = load(); P.complete(A, t.id, Date.now(), today); save(A); }); r.dataset.p = t.prio; r.dataset.late = t.due && t.due < today ? '1' : '0'; r.append(b, el('span', '', t.text), el('small', '', [d, t.time && clock12(t.time), t.est && `${t.est} min`].filter(Boolean).join(' · '))); td.append(r); }
  }
  add.addEventListener('submit', (e) => { e.preventDefault(); const f = new FormData(add), t = String(f.get('t') || '').trim(), w = String(f.get('d') || ''); if (!t || !P) { add.querySelector('[name=t]').focus(); return; } const A = load(), x = P.makeTask({ text: t, due: w.slice(0, 10), time: w.slice(11, 16), est: +f.get('m') || null, prio: +f.get('p') || 0, ...(w ? {} : { status: 'today' }) }, Date.now()); if (x) { A.push(x); save(A); add.reset(); } });
  import('./plancore.js?v=7').then((m) => { P = m; list(); }).catch(() => {}); addEventListener('storage', (e) => { if (e.key === KEY) list(); }); addEventListener('jarvis:reply', () => setTimeout(list, 600));

  /* the news */
  const fl = q('.fl'); q('.fx h2 small').textContent = (new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', timeZoneName: 'short' }).formatToParts(new Date()).find((x) => x.type === 'timeZoneName') || {}).value || 'ET'; let NEWS = null, dayK = '';
  function news() {
    if (!NEWS) return; const today = dayOf(); if (dayK && dayK !== today) { get(); } dayK = today; const top = fl.scrollTop, fresh = !fl.childNodes.length; fl.textContent = ''; let was = '', now = null; if (!NEWS.length) { fl.append(el('p', 'lg', 'No big US news on the calendar.')); return; }
    for (const e of NEWS) { if (e.date !== was) { was = e.date; fl.append(el('h3', '', `${e.date === today ? 'Today · ' : ''}${ET({ weekday: 'long', month: 'short', day: 'numeric' }, new Date(e.date + 'T16:00:00Z'))}`)); } const m = until(e), r = el('div', 'ev' + (m < 0 ? ' old' : '')), s = el('span'), u = el('u', '', e.title); u.title = e.title; r.dataset.i = e.impact; s.append(u); if (m >= 0 && !now) { now = r; r.classList.add('now'); s.append(el('em', '', left(m))); } r.append(el('i'), s, el('small', '', [clock12(e.time), e.f && `f ${e.f}`, e.p && `p ${e.p}`].filter(Boolean).join(' · '))); fl.append(r); }
    if (fresh && now && now.offsetTop + 90 > fl.clientHeight + fl.offsetTop) fl.scrollTop = now.offsetTop - fl.offsetTop - 120; else fl.scrollTop = top;
  }
  const get = () => Promise.all([json('../nq/hubs/events.json'), json('../nq/news_week.json')]).then(([E, A]) => { NEWS = week(E, A, dayOf()); news(); }); get(); setInterval(() => D.hidden || news(), 30000);

  /* a verse, a quote */
  const n = Number.isInteger(W.OCT_DAY) ? W.OCT_DAY : Math.floor(Date.parse(dayOf() + 'T12:00:00Z') / 864e5), put = (b, t) => { b.append(el('span', 'dc', `\u201C${t[0]}`), t.slice(1) + '\u201D'); }, v = VERSES[n % VERSES.length], c = QUOTES[n % QUOTES.length]; put(q('.v'), v[0]); q('.ref').textContent = `${v[1]} · KJV`; put(q('.q'), c[0]); q('.q').title = c[1]; q('.ad').append(Object.assign(el('p', 'ref', c[1])));

  /* Kalshi: the paper bot, said as paper; the glass columns behind the to-do list are its days */
  json('../kalshi/cloud_paper.json').then((K) => {
    const kx = q('.kx'), L = arr(K && K.rows).filter((r) => r && typeof r.pnl === 'number'), A = K && K.live_legs; if (!A || typeof A.net_usd !== 'number') { kx.querySelector('small').textContent = 'no file yet'; return; } const today = dayOf(), T = L.filter((r) => r.day === today && r.live_leg), sum = (X, k) => X.reduce((a, r) => a + (+r[k] || 0), 0), usd = (x) => `${x < 0 ? '-' : '+'}$${Math.abs(x).toFixed(2)}`, net = T.length ? sum(T, 'pnl') : A.net_usd, on = T.length ? sum(T, 'risk') : A.risked_usd, p = on ? net / on * 100 : 0;
    kx.firstChild.textContent = T.length ? 'Kalshi today' : 'Kalshi paper'; kx.querySelector('b').textContent = `${p < 0 ? '-' : '+'}${Math.abs(p).toFixed(2)}%`; kx.querySelector('small').textContent = `${usd(net)} · ${T.length || A.bets} bets`; kx.dataset.t = net < 0 ? 'bad' : 'ok'; kx.title = 'Practice money: the paper bot' + (T.length ? ', today' : ', since it started');
    const by = new Map(); for (const r of L) by.set(r.day, (by.get(r.day) || 0) + r.pnl); const S = [...by.values()].slice(-12), cv = q('.sky'), g = cv.getContext('2d'); if (!S.length || !g) return; cv.width = 364; cv.height = 170; const top = Math.max(...S.map(Math.abs), 1), w = 364 / S.length; S.forEach((x, i) => { const h = Math.max(7, Math.abs(x) / top * 74), y = x < 0 ? 84 : 84 - h, G = g.createLinearGradient(0, y, 0, y + h), C = x < 0 ? '214,62,104' : '60,190,122'; G.addColorStop(0, `rgba(${C},${x < 0 ? .7 : .35})`); G.addColorStop(1, `rgba(${C},${x < 0 ? .25 : .85})`); g.fillStyle = G; g.fillRect(i * w + w * .1, y, w * .8, h); });
  });

  /* the command bar */
  const V = () => W.JVOICE, P0 = () => W.JPAGE, loud = () => keep.get('jarvis.speak') !== 'off', desk = (id) => { const s = $('setBox'); if (s) s.open = true; const t = $(id); if (t) t.scrollIntoView({ block: 'center' }); };
  const key = () => { desk('bpill'); const b = $('bcard'); if (b && b.hidden) $('bpill').click(); setTimeout(() => { const k = $('bkey'); if (k) { k.scrollIntoView({ block: 'center' }); k.focus({ preventScroll: true }); } }, 60); };
  const btn = {}, mk = (id, text, cls, fn) => { const b = el('button', 'pl ' + (cls || ''), text); b.type = 'button'; b.dataset.do = id; b.addEventListener('click', fn); bar.append(b); return (btn[id] = b); }, paint = () => { const w = keep.get('jarvis.wake') === 'word', v = loud(), h = keep.get('jarvis.hold') !== 'off'; btn.wake.textContent = `Wake word: ${w ? 'on' : 'off'}`; btn.wake.className = 'pl' + (w ? ' g' : ''); btn.voice.textContent = `Voice: ${v ? 'on' : 'off'}`; btn.voice.className = 'pl ' + (v ? 'g' : 'r'); btn.hold.textContent = `Hold-to-talk: ${h ? 'auto' : 'off'}`; btn.full.textContent = D.fullscreenElement ? 'Exit full' : 'Full screen'; };
  mk('core', 'Core', '', () => { const on = R.toggleAttribute('data-ocore'); btn.core.className = 'pl' + (on ? ' g' : ''); dispatchEvent(new Event('resize')); });
  mk('full', 'Full screen', '', () => { const p = D.fullscreenElement ? D.exitFullscreen() : R.requestFullscreen ? R.requestFullscreen() : null; if (p && p.catch) p.catch(() => say('This browser keeps its own frame. Press F11.')); });
  const ear = el('button', 'ct'); ear.type = 'button'; ear.title = 'Click to talk. Or hold the space bar.'; ear.setAttribute('aria-label', 'Talk to JARVIS'); box.append(ear);      // the core itself: a click and he listens (the same as the microphone in the field)
  ear.addEventListener('click', () => { const m = $('mic'); if (!m) return; for (const t of ['pointerdown', 'pointerup']) m.dispatchEvent(new PointerEvent(t, { bubbles: true, button: 0 })); m.click(); });
  mk('wake', 'Wake word: off', '', () => { const on = keep.get('jarvis.wake') === 'word'; if (V()) V().command(on ? 'hey jarvis off' : 'listen for hey jarvis'); setTimeout(paint, 300); setTimeout(paint, 2500); });
  const look = el('div', 'lk'); look.hidden = true; for (const [t, x] of [['October 7', 'october'], ['The new one', '']]) { const b = el('button', 'pl' + (x ? ' g' : ''), t); b.type = 'button'; b.addEventListener('click', () => { keep.set('jarvis.pc', x || 'new'); if (x) { look.hidden = true; return; } const u = new URL(location.href); u.searchParams.delete('pc'); location.replace(u); }); look.append(b); }
  mk('look', '\u2699 Look', '', () => { look.hidden = !look.hidden; look.style.left = btn.look.offsetLeft + 19 + 'px'; }); box.append(look);
  mk('voice', 'Voice: on', '', () => { const on = loud(); keep.set('jarvis.speak', on ? 'off' : 'on'); if (on && P0()) P0().hush(); paint(); say(on ? 'I stay quiet now. Everything I say is on the screen.' : 'My voice is on.'); if (!on && P0()) P0().prime(); });
  mk('send', 'Send', 'kp', () => { if (field.value.trim()) form.requestSubmit(); else field.focus(); });
  mk('kill', 'Kill', 'r kp', async () => { const J = W.JARVIS_SMART, T = W.JLIVE_TALK; try { if (T && T.on) T.stop(); if (V()) V().deaf(); if (P0()) P0().hush(); if (J && J.stop) J.stop(); } catch (_) { /* the rest still stops */ } const x = $('ansX'); if ($('ans').dataset.empty !== '1' && x) x.click(); if (W.JHOME) W.JHOME.stop(); say('Stopped. I am not talking, listening or working on anything.'); });
  mk('see', 'Look at my screen', '', () => { field.value = 'look at my screen'; form.requestSubmit(); });
  mk('ai', 'AI key', '', key); mk('theme', 'Theme', '', () => { const T = W.OlyTheme; if (!T) return; T.toggle(); say(`The other pages are ${T.get()} now. This one stays dark.`); });
  mk('hold', 'Hold-to-talk: auto', '', () => { keep.set('jarvis.hold', keep.get('jarvis.hold') === 'off' ? null : 'off'); paint(); say(keep.get('jarvis.hold') === 'off' ? 'The space bar types again.' : 'Hold the space bar and talk. Let go, and I answer.'); });
  mk('alerts', 'Alerts', '', () => desk('alerts')); q('[data-do="key"]').addEventListener('click', key); paint(); addEventListener('fullscreenchange', paint); addEventListener('jarvis:speaker', paint); addEventListener('jarvis:reply', () => setTimeout(paint, 300));
  const typing = () => bar.classList.toggle('ty', !!field.value.trim()); field.addEventListener('input', typing); form.addEventListener('submit', () => setTimeout(typing, 60)); addEventListener('jarvis:reply', typing);
  /* the space bar: held = he talks, let go = it is asked */
  let held = null, holdT = 0; const free = () => { const a = D.activeElement; return keep.get('jarvis.hold') !== 'off' && !(a && /^(INPUT|TEXTAREA|SELECT|BUTTON|A|SUMMARY)$/.test(a.tagName)); };
  addEventListener('keydown', (e) => { if (e.code !== 'Space' || !free() || e.ctrlKey || e.metaKey || e.altKey) return; e.preventDefault(); if (e.repeat || held || holdT) return; holdT = setTimeout(() => { holdT = 0; if (V()) held = V().listen({ held: true }); }, 220); }); addEventListener('keyup', (e) => { if (e.code !== 'Space') return; clearTimeout(holdT); holdT = 0; if (held) { const h = held; held = null; if (h.finish) h.finish(); } });

  /* a picture beside an answer needs the right side */
  const side = () => { const r = W.JHOME && W.JHOME.room; R.toggleAttribute('data-oh', !!(r && r.holo && r.holo.cards.length && R.dataset.jm !== 'home' && R.dataset.jm !== 'think')); }; addEventListener('rx:holo', side); new MutationObserver(side).observe(R, { attributes: true, attributeFilter: ['data-jm'] });
  /* a slow computer: the glass and the running lights go, the picture stays smooth */
  setTimeout(() => { let n = 0, t0 = 0; const f = (t) => { if (D.hidden) return; if (!n++) t0 = t; if (n < 61) { requestAnimationFrame(f); return; } if ((t - t0) / 60 > 30) R.setAttribute('data-ol', ''); }; requestAnimationFrame(f); }, 5000);
  /* a window made small is a phone's screen again */
  addEventListener('resize', () => { if (innerWidth < 1021 || innerWidth <= innerHeight) location.reload(); }); dispatchEvent(new Event('resize'));
  return { read, get mode() { return MODES[mode][0]; }, setMode, refresh() { get(); list(); yes(); } };
}
if (typeof document !== 'undefined' && R.dataset.oct === '1') W.JOCT = screen();
