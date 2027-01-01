// HE BUILDS FEATURES FOR HIMSELF (MAKE, 2027-01-01; owner: "access any dashboard, add features"). "Add a panel with the weather", "make a counter for my pushups", "when I say good night, read me tomorrow and open the
// alarm page", "make it red", "move it to the top", "undo that". read.js says what he means, spec.js checks it, store.js keeps it, draw.js puts it on the screen at once. Nothing anybody writes is run on our page.
//   createMake({ OS, ask, W, mind, stored }) -> { hear(text, op) -> reply | null, sure(text), note(text, reply), store }
//     sure  true = this sentence is his panel, his command or the answer to my question: nobody else needs to guess        ask  the usual way; the steps of a command go through the page's whole door (JARVIS_SMART.ask)
// Not here, whatever he or an AI says: trades, arming, money, sending. A button or a command only says sentences to JARVIS, and every refusal there stays.
// An AI gets in only for what read.js cannot place (mind.js), and through window.JHANDS: make_panel, change_screen, made_list.
// Tests: node tests/test_p0101_make_read.mjs, node tests/test_p0101_make_page.cjs
import { read, spoken, bare, stepsOf, many, find, title } from './read.js';
import { check, checkCommand, line, plainWhen, trades, HIS, COLOURS } from './spec.js';
import { boot } from './boot.js';
import { dayOf, zoneOf } from './when.js';
import { wear } from './look.js';

const NO = /^(?:no|nope|nah|never ?mind|cancel|forget (?:it|that)|leave it|stop|don'?t|nothing|skip it)\b/i, TALK = /^(?:what|how|who|why|where|when|which|is|are|do|does|did|can|could|would|will|open|call|text|play|tell|show|remind|set a|stop|thanks|hey|hi|hello)\b/i;
const TRADE = /\b(?:buy|sell|short|long|scalp|close|flatten|exit|enter|arm|double)\b.{0,24}\b(?:nq|mnq|es|mes|nasdaq|futures|contracts?|micros?|minis?|positions?|trades?|bots?|atlas|zlarior|lit)\b|\bninja ?trader\b|\b(?:pay|send|wire|transfer|venmo|zelle|cash ?app)\b.{0,30}(?:\$ ?\d|\b\d+ ?(?:dollars|bucks)\b|\bmoney\b)/i;
const HINT = { counter: 'Tap it to count, or say a number and its name.', list: 'Say "add" and a thing to put it on there.', chart: 'Give me a number any day, like "log it", and the line grows.', steps: 'One tap runs it.', timer: 'Tap it, or say start.', calc: 'Type your numbers, the rest follows.', page: 'It lives in its own box, cut off from everything else.', pick: 'Tap it, or say "spin it".', ask: 'Tap it for a fresh answer.' };
const clockWords = (t) => { const [h, m] = t.split(':').map(Number); return `${h % 12 || 12}${m ? ':' + String(m).padStart(2, '0') : ''} ${h < 12 ? 'AM' : 'PM'}`; }, and = (L) => (L.length < 2 ? L.join('') : L.slice(0, -1).join(', ') + ' and ' + L[L.length - 1]), nn = (x) => (+x).toLocaleString('en-US', { maximumFractionDigits: 2 }), is = (w) => (/ and |[^sui]s$/i.test(w) ? 'are' : 'is'), proper = (s) => s.replace(/(^| )(?!(?:of|the|a|an|in|on|for|to|and|or|at|by)\b)([a-z])/g, (m, a, c) => a + c.toUpperCase());

export function createMake({ OS = {}, ask, W = globalThis, mind: mindAsk, stored } = {}) {
  const S = boot(W, stored), store = S.store, page = !!(W.document && W.document.createElement), here = OS.phone ? 'On this phone' : 'On this computer', J = () => W.JARVIS_SMART; let last = null, mine = false, pend = null, running = 0, rest = null, turn = 0, heardAt = null, ordered1 = null; const own = new Set();          // own: the questions of his tiles that are being asked right now; they are not his words
  const ls = { get(k) { try { return W.localStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { W.localStorage.setItem(k, v); } catch (e) { /* this visit only */ } } };
  const reply = (text, x = {}) => ({ text, say: text, links: [], intent: 'make', src: 'make', from: here, private: true, ...x }), vary = (...L) => L[turn++ % L.length];
  const asking = /^(?:what|how|when|who|where|which|why|is|are|do|does|did|tell me|show|open|read)\b/i, refuses = (t) => { try { return TRADE.test(t) || !asking.test(t) && trades([t]) || !!(J() && J().refuses && J().refuses(t)); } catch (e) { return TRADE.test(t); } }, no = () => reply(vary('Not on a button either. Trades, sizes and money stay in your own hands.', 'That one stays with you. I build nothing that trades or pays.'), { intent: 'refused' });
  const state = () => ({ doc: store.doc(), last, mine, rooms: W.OLY_ROOMS || null });
  const { feeds, show, screen } = S, parts = () => import('./draw.js');

  /** the answer that stands on a tile */
  async function tile(t) { const r = await asks(t.q), s = good(r) ? String(r.text || '') : ''; if (s && store.doc().things.some((x) => x.id === t.id)) store.change('', (d) => { const x = d.things.find((y) => y.id === t.id); x.last = s.slice(0, 900); x.lastAt = Date.now(); }, { small: true }); return s; }
  /** a question of a tile: the inner way first, then the page's whole door (the other teams, the world); what comes back is never taken for his own words */
  async function asks(q, ms = 20000) { if (own.has(q) || refuses(q)) return null; own.add(q); const wait = (p) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((ok) => setTimeout(ok, ms, null))]); try { const a = ask ? await wait(ask(q, {})) : null; if (good(a)) return a; return J() && J().ask ? await wait(J().ask(q, {})) : a; } finally { own.delete(q); } }
  const good = (r) => !!(r && r.text && !/^(?:no_answer|ai_down|missing|tool_error|kept_private|unknown|n_clarify|act_ask|act_confirm|core_ask)$/.test(r.intent || '') && !/smart brain|free AI key|I would only be guessing|I did not (?:catch|get)|not in your files|no answer|^I have no door to/i.test(r.text));
  /** a tap on his button: said in the page's own field, so he sees what was asked and the answer */
  function press(t) { if (!S.field(t.steps.length === 1 ? t.steps[0] : `press the ${t.title} button`)) return run(t.steps); return Promise.resolve(); }
  S.hooks.ask = tile; S.hooks.press = press;

  // ---------------------------------------------------------------- what a command or a button says for him
  async function run(steps, name) {
    if (running) return null; running++; const done = []; try {
      for (let i = 0; i < steps.length; i++) { const s = steps[i]; if (refuses(s)) { done.push({ s, no: true }); continue; } const go = J() && J().ask ? J().ask : ask, r = await Promise.race([Promise.resolve(go(s, {})).catch(() => null), new Promise((ok) => setTimeout(ok, 25000, null))]); done.push({ s, r }); if (r && (r.pending || /_confirm$|core_ask|act_ask/.test(r.intent || '')) && i + 1 < steps.length) { rest = { steps: steps.slice(i + 1), at: Date.now() }; break; } }
    } finally { running--; }
    if (done.length === 1 && done[0].r && !rest) return { ...done[0].r, private: done[0].r.private !== false };
    const one = (x) => (!(x.r && good(x.r)) && /\balarm\b/i.test(x.s) ? 'For the alarm, give me the time: "set an alarm for 6:30".' : x.no ? `Not "${x.s}": that stays with you.` : good(x.r) || x.r && x.r.pending ? String(x.r.text).split('\n').filter(Boolean).slice(0, 3).join(' ') : `I could not do "${x.s}".`), L = done.map(one);
    return reply(L.join('\n') + (rest ? `\nThen: ${rest.steps.join(', ')}. Say "go on" when that is settled.` : ''), { intent: 'make_run', links: done.flatMap((x) => (x.r && x.r.links) || []).slice(0, 5), visual: (done.find((x) => x.r && x.r.visual) || { r: {} }).r.visual, say: done.map((x) => (x.r && good(x.r) ? String(x.r.say || x.r.text).split('\n')[0] : one(x))).join(' '), ran: name || '' });
  }

  // ---------------------------------------------------------------- putting something up
  const named = (t) => ({ weather: t.of ? `The weather in ${t.of}` : 'The weather', news: 'This week\'s US news', stories: 'The tech stories' }[t.src]) || (t.kind === 'link' && t.links.length === 1 ? `The ${t.title} button` : t.kind === 'steps' ? `The ${t.title} button` : t.kind === 'note' ? 'Your note' : t.kind === 'clock' ? `The clock for ${t.place}` : t.kind === 'countdown' ? `The days to ${t.title}` : t.title);
  async function put(list, o = {}) {
    const good1 = [], bad = []; for (const x of list) { const r = check(x); if (!r.ok) { if (r.why === HIS) return no(); bad.push(r.why); continue; } if (r.thing.kind === 'steps' && r.thing.steps.some(refuses) || r.thing.kind === 'ask' && refuses(r.thing.q)) return no(); good1.push(r.thing); }
    if (!good1.length) return reply(bad[0] || 'I could not read that one.', { intent: 'make_ask' });
    const d = store.doc(), twin = good1.length === 1 && d.things.find((t) => t.kind === good1[0].kind && t.title.toLowerCase() === good1[0].title.toLowerCase() && (t.of || '') === (good1[0].of || '') && !/^(?:note|steps|page)$/.test(t.kind));
    if (twin) { last = { id: twin.id, at: Date.now() }; if (!twin.on) store.change(`Put ${twin.title} back`, (x) => { x.things.find((t) => t.id === twin.id).on = true; }); show(twin.id); return reply(twin.on ? `You have ${twin.title} up there already. Tell me what to change on it.` : `${twin.title} ${is(twin.title)} back, with everything that was in it.`); }
    const r = store.change(`Added ${and(good1.map((t) => t.title))}`, (x) => { x.things.unshift(...good1); }); if (!r.ok) return reply(r.why, { intent: 'make_full' });
    const t = good1[0]; last = { id: t.id, at: Date.now() }; show(t.id); let s = good1.length > 1 ? `${and(good1.map((x) => x.title))} are on your screen.` : vary(`${named(t)} ${is(named(t))} on your screen.`, `Done. ${named(t)} ${is(named(t))} up.`, `${named(t)}: up there now.`);
    if (t.kind === 'feed' && good1.length === 1) { const F = await feeds(), v = F && await Promise.race([F.get(t).catch(() => null), new Promise((ok) => setTimeout(ok, 2600, null))]); if (v && v.big) s += ` ${v.big}${v.small ? `, ${v.small}` : ''}.`.replace(/\.\.$/, '.'); else if (t.src === 'weather' && !t.of && v && v.why) { pend = { need: 'place', id: t.id, at: Date.now() }; return reply(`${s} For which city?`, { intent: 'make_ask' }); } }
    if (t.kind === 'countdown') { const n = Math.round((Date.parse(t.day) - Date.parse(new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date()))) / 864e5); s = n > 0 ? `${t.title}: ${n} ${n === 1 ? 'day' : 'days'} to go${t.time ? `, ${clockWords(t.time)}` : ''}. It counts down on your screen.` : `${t.title} is on your screen.`; }
    if (t.kind === 'ask' && !t.last) tile(t).then(() => screen()).catch(() => {});
    if (o.lead) s = `${o.lead} ${s}`; const told = (ls.get('olympus.made.told') || '').split(','); if (HINT[t.kind] && !told.includes(t.kind)) { ls.set('olympus.made.told', [...told.filter(Boolean), t.kind].join(',')); s += ' ' + (t.kind === 'counter' ? (t.goal === 1 ? 'Tap it when it is done.' : `Tap it to count, or say "add 20 ${t.title.toLowerCase()}".`) : HINT[t.kind]); }
    if (r.kept === false) s += ' This browser keeps nothing, so it is gone when you close the page.'; return reply(s);
  }
  async function write(x, op) {
    const say = (s) => { try { if (op && op.onStep) op.onStep({ text: s, word: s.split(' ')[0] }); } catch (e) { /* the page's own trouble */ } }, w = `${x.as || ''} ${x.wish}`, look = (t) => ({ ...t, title: (x.t && x.t.title) || t.title, colour: (x.t && x.t.colour) || '', wide: (x.t && x.t.wide) || !!t.wide, side: (x.t && x.t.side) || '' });
    const [P, C] = await Promise.all([import('./pages.js').then((m) => m.PAGES).catch(() => []), import('./calcs.js').then((m) => m.CALCS).catch(() => [])]);
    const p = P.find((q) => q.hear.test(w)); if (p) return put([look({ kind: 'page', title: p.title, about: p.about, html: p.html, wide: true })]); const c = C.find((q) => q.hear.test(w)); if (c) return put([look({ kind: 'calc', title: c.title, fields: c.fields, out: c.out, wide: true })]);
    const M = await mind(); if (M && M.ready()) {
      say('Building it'); const job = M.write(x.wish, { doc: store.doc(), signal: op && op.signal }).catch(() => null), r = await Promise.race([job, new Promise((ok) => setTimeout(ok, 15000, 'late'))]);
      if (r === 'late') { job.then((y) => (y && y.ok ? made(y) : null)).catch(() => {}); return reply('This one is bigger. I am still building it, and it comes up on your screen by itself. If nothing is there in a minute, tell me again.', { intent: 'make_wait' }); }
      if (r && r.ok) return made(r); if (r && r.order) return order(x.wish, r.why); if (r && r.why && !x.as) return reply(r.why, { intent: 'make_ask' });
    }
    // no AI, or it had nothing: a tile that answers a question is still a feature
    const q = question(x.as || ''); if (q) { const r = await asks(q.q, 7000); if (good(r)) return put([look({ kind: 'ask', title: q.title, q: q.q, hours: q.hours, last: r.text, lastAt: Date.now(), wide: true })]); }
    return order(x.wish, '');
  }
  function question(as) {
    const s = bare(as).replace(/^(?:a |an |the )/i, ''), m = /^(?:tells?|shows?|reads?|gives?) (?:me )?(.+?)(?: (?:every time i open (?:you|it|this)|every ?(?:day|morning|hour|evening|night)|each (?:day|morning)|when i open you))?$/i.exec(s), x = m ? m[1] : s;
    if (!x || x.split(' ').length > 9 || /\b(?:game|picture|photo|image|drawing|button|animation|video|chat|talk|log ?in|sign|upload|connect|sync|send|record|scan|track|lets?|allow|so i|where i|when i|i can|clients|customers|team|users?|people|who|convert\w*|calculat\w*|generat\w*)\b/i.test(x)) return null;
    if (!m && !/\b(?:quote|joke|fact|word|verse|tip|idea|score|price|date|day|capital|population|time|sunset|sunrise|moon|record|standings|schedule|holiday|meaning|who|what|when|where|how)\b/i.test(x)) return null;
    const q = /^(?:what|who|when|where|how|which|why|is|are)\b/i.test(x) ? x : /^(?:a|an|some|one|random)\b|\b(?:quote|joke|fact|word|verse|tip|idea)\b/i.test(x) ? `tell me ${/^(?:a|an|some|one|the)\b/i.test(x) ? x : `a ${x}`}` : `what is ${/^(?:the|my)\b/i.test(x) ? x : `the ${x}`}`; return { q, title: proper(title(x)), hours: /hour|time i open/i.test(s) ? 1 : 12 };
  }
  const mind = () => (mind.p = mind.p || import('./mind.js').then((m) => m.createMind(mindAsk ? { ask: mindAsk } : {})).catch(() => null));
  /** what the AI built, through the same gate as his own words */
  async function made(r) {
    const out = []; if (r.make && r.make.length) out.push(await put(r.make));
    if (r.change && r.change.length) { const names = [], c = store.change('Changed by your words', (d) => { for (const x of r.change) { const t = d.things.find((y) => y.id === x.id); if (!t) continue; const k = check({ ...t, ...x.set, id: t.id, kind: t.kind }); if (!k.ok) return k.why; if (k.thing.kind === 'steps' && k.thing.steps.some(refuses)) return 'That stays with you.'; Object.assign(t, k.thing); names.push(t.title); } return names.length ? undefined : 'I did not find that panel.'; }); if (c.ok) { last = { id: r.change[0].id, at: Date.now() }; show(last.id); } out.push(reply(c.ok ? `${and(names)}: changed.` : c.why, c.ok ? {} : { intent: 'make_ask' })); }
    if (r.command) out.push(await command(r.command)); if (r.look && Object.keys(r.look).length) out.push(look(r.look)); const L = out.filter(Boolean); if (!L.length) return reply('I read it, but there was nothing in it I can build. Say it another way.', { intent: 'make_ask' });
    const t = L.map((x) => x.text).join(' ') + (r.left && r.left.length ? ` ${line(r.left[0], 160)}` : ''); return { ...L[0], text: t, say: t };
  }
  async function order(wish, why) {
    const m = await import('./order.js').catch(() => null), O = m && m.orderOf(wish, { rooms: W.OLY_ROOMS || undefined }); if (!O) return null; let jobs = null; try { jobs = (await import('../jobs.js?v=1')).createJobs(); } catch (e) { return null; }
    const r = await m.hand(O, { jobs, OS }).catch(() => null); if (r && r.intent === 'make_order') ordered1 = { title: O.title, at: Date.now() }; if (!r) return null; const short = r.intent === 'make_order' && O.done && O.done[0] && /\nYou see/.test(r.text) ? `${r.text.split('\n')[0]}\nYou see it is done when: ${O.done[0]} The rest stands on the order.` : r.text; return reply(short, { ...r, text: short, private: true, src: 'make' });
  }

  /** "undo that" straight after an order: it comes off Claude's list */
  async function unorder() { const o = ordered1; ordered1 = null; try { const r = await (await import('../jobs.js?v=1')).createJobs().ask(`cancel the ${o.title} job`); if (OS.run) await Promise.race([Promise.resolve(OS.run('make_order_drop', { order: o.title })).catch(() => null), new Promise((ok) => setTimeout(ok, 3000))]); return reply(r && r.text ? `Off Claude's list: ${o.title}.` : 'I could not find that order any more.', { intent: 'make_undo' }); } catch (e) { return reply('I could not take that order back. Say "cancel that job".'); } }

  // ---------------------------------------------------------------- changing what is there
  const SAID = { off: (t) => `${t.title} ${is(t.title)} off the screen and kept. Say "show ${t.title}" to have it back.`, on: (t) => `${t.title} ${is(t.title)} back.`, size: (t) => (t.show === 'chart' ? `${t.title} is a chart now.` : t.wide ? `${t.title} takes the whole row now.` : `${t.title} is small again.`), colour: (t) => (t.colour ? `${t.title} is ${t.colour} now.` : `${t.title} has the house colour again.`), name: (t) => `It is called ${t.title} now.`, goal: (t) => `${t.title}: the goal is ${nn(t.goal)} now.`, text: () => 'The note says that now.' };
  async function set(x) {
    const t0 = store.doc().things.find((t) => t.id === x.id); if (!t0) return null; const k = check({ ...t0, ...x.set }); if (!k.ok) return reply(k.why, { intent: 'make_ask' }); const r = store.change(`Changed ${t0.title}`, (d) => { Object.assign(d.things.find((t) => t.id === x.id), k.thing); }); if (!r.ok) return reply(r.why); last = { id: x.id, at: Date.now() }; show(x.set.on === false ? '' : x.id);
    if (r.same) return reply(x.say === 'on' ? `${t0.title} is on your screen already.` : `${t0.title} is like that already.`); let s = (SAID[x.say] || ((t) => `${t.title}: changed.`))(k.thing);
    if (x.say === 'of') { s = k.thing.kind === 'countdown' ? `${k.thing.title}: counting to ${new Date(k.thing.day + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' })} now.` : k.thing.kind === 'timer' ? `${k.thing.title} runs ${nn(k.thing.mins)} minutes now.` : `It shows ${k.thing.title} now.`; if (k.thing.kind === 'feed') { const F = await feeds(), v = F && await Promise.race([F.get(k.thing).catch(() => null), new Promise((ok) => setTimeout(ok, 2600, null))]); if (v && v.big) s += ` ${v.big}${v.small ? `, ${v.small}` : ''}.`; else if (v && v.why) s += ` ${v.why}`; } }
    return reply(s);
  }
  function place(x) {
    const t = store.doc().things.find((y) => y.id === x.id); if (!t) return null; const r = store.change(`Moved ${t.title}`, (d) => { const i = d.things.findIndex((y) => y.id === x.id), [m] = d.things.splice(i, 1); let at = i; if (x.to === 'top') at = 0; else if (x.to === 'bottom') at = d.things.length; else if (x.to === 'up') at = Math.max(0, i - 1); else if (x.to === 'down') at = i + 1; else if (x.to === 'left' || x.to === 'right' || x.to === 'other side') m.side = x.to === 'other side' ? (m.side === 'r' ? 'l' : 'r') : x.to[0]; else { const j = d.things.findIndex((y) => y.id === x.of); at = x.to === 'before' ? j : j + 1; if (j >= 0) m.side = d.things[j].side; } d.things.splice(at, 0, m); });
    if (!r.ok) return reply(r.why); last = { id: x.id, at: Date.now() }; show(x.id); if (r.same) return reply(`${t.title} stands there already.`); return reply(/left|right|other/.test(x.to) && OS.phone ? `${t.title} stands on the ${r.doc.things.find((y) => y.id === x.id).side === 'r' ? 'right' : 'left'} on your computer. The phone has one column.` : vary(`Moved ${t.title}.`, `${t.title} has a new place.`));
  }
  function remove(x) {
    const d0 = store.doc(), gone = x.all ? d0.things : d0.things.filter((t) => t.id === x.id); if (!gone.length) return reply('There is nothing of yours on the screen.'); const r = store.change(x.all ? 'Cleared the screen' : `Took off ${gone[0].title}`, (d) => { d.things = d.things.filter((t) => !gone.some((g) => g.id === t.id)); }); if (!r.ok) return reply(r.why); show('');
    return reply(x.all && gone.length > 1 ? `All ${gone.length} are off your screen. Say "undo that" and they are back.` : vary(`${gone[0].title} ${is(gone[0].title)} gone. Say "undo that" if you miss it.`, `Took ${gone[0].title} off. "Undo that" brings it back.`));
  }
  async function value(x) {
    const P = await parts(), t = store.doc().things.find((y) => y.id === x.id); if (!t) return null; last = { id: x.id, at: Date.now() }; const day = P.dayNY();
    if (x.read) { show(x.id); return reply(await readOut(t, P)); }
    const r = store.change(`${t.title}`, (d) => { const y = d.things.find((z) => z.id === x.id); if (x.point != null) { y.points = [...y.points.filter((p) => p[0] !== day), [day, x.point]]; return; } if (x.reset) P.countAdd(y, -P.countNow(y)); else if (x.to != null) P.countAdd(y, x.to - P.countNow(y)); else P.countAdd(y, x.by); }, { small: !x.reset }); if (!r.ok) return reply(r.why); show(x.id); const y = r.doc.things.find((z) => z.id === x.id);
    if (x.point != null) { const p = y.points, a = p[p.length - 2], diff = a ? x.point - a[1] : 0; return reply(`${y.title}: ${nn(x.point)}${y.unit ? ' ' + y.unit : ''}.${a ? diff ? ` ${nn(Math.abs(diff))} ${diff > 0 ? 'up' : 'down'} on last time.` : ' Same as last time.' : ' The first one on the line.'}`); }
    const n = P.countNow(y), g = y.goal; return reply(x.reset ? `${y.title} is back to zero.` : g && n >= g && n - (x.by || 0) < g ? `${nn(n)} ${y.title.toLowerCase()}. That is the goal.` : `${nn(n)} ${y.title.toLowerCase()}${y.every === 'day' ? ' today' : y.every === 'week' ? ' this week' : ''}${g && n < g ? `, ${nn(g - n)} to go` : ''}.`);
  }
  async function readOut(t, P) {
    if (t.kind === 'counter') { const n = P.countNow(t), k = t.every === 'day' ? P.streak(t) : 0; return `${nn(n)}${t.goal ? ` of ${nn(t.goal)}` : ''} ${t.title.toLowerCase()}${t.every === 'day' ? ' today' : t.every === 'week' ? ' this week' : ''}.${k > 1 ? ` ${k} days in a row.` : ''}`; }
    if (t.kind === 'list') { const o = t.items.filter((i) => !i.done); return o.length ? `On ${t.title}: ${and(o.map((i) => i.t))}.${o.length < t.items.length ? ` ${t.items.length - o.length} done.` : ''}` : t.items.length ? `Everything on ${t.title} is done.` : `${t.title} is empty.`; }
    if (t.kind === 'chart') { const p = t.points; if (!p.length) return `Nothing on the ${t.title} line yet. Give me today's number.`; const a = p[0], z = p[p.length - 1]; return `${t.title}: ${nn(z[1])}${t.unit ? ' ' + t.unit : ''}${p.length > 1 ? `, from ${nn(a[1])} on ${new Date(a[0] + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' })}` : ''}.`; }
    if (t.kind === 'feed') { const F = await feeds(), v = F && await F.get(t).catch(() => null); return v && v.big ? `${t.title}: ${v.big}${v.small ? `, ${v.small}` : ''}.` : v && v.rows && v.rows.length ? `${t.title}: ${v.rows.slice(0, 3).map((r) => r.t).join('. ')}.` : (v && v.why) || `${t.title} has no number right now.`; }
    if (t.kind === 'countdown') { const n = Math.round((Date.parse(t.day) - Date.parse(P.dayNY())) / 864e5); return n > 0 ? `${n} ${n === 1 ? 'day' : 'days'} to ${t.title}.` : n ? `${t.title} was ${-n} days ago.` : `${t.title} is today.`; }
    if (t.kind === 'timer') { const a = P.timerAt(t); return a.s === 'off' ? `${t.title} is not running. ${nn(t.mins)} minutes on it.` : `${Math.max(1, Math.round(a.ms / 6e4))} minutes left on ${t.title}${a.s === 'pause' ? ', paused' : ''}.`; }
    if (t.kind === 'clock') return `${new Date().toLocaleTimeString('en-US', { timeZone: t.zone, hour: 'numeric', minute: '2-digit' })} in ${t.place}.`; if (t.kind === 'note') return t.text; if (t.kind === 'pick') return t.last ? `Last time: ${t.last}.` : `Between ${and(t.options)}.`; if (t.kind === 'ask') return (await tile(t)) || t.last || 'No answer to that right now.'; return `${t.title} is on your screen.`;
  }
  const same = (a, b) => a.toLowerCase().replace(/[^a-z0-9]/g, '') === b.toLowerCase().replace(/[^a-z0-9]/g, '');
  function item(x) {
    let hit = null, n = 0; const r = store.change('', (d) => { const t = d.things.find((y) => y.id === x.id); if (!t) return false; if (x.add) { for (const a of x.add) if (!t.items.some((i) => same(i.t, a) && !i.done)) { t.items.push({ t: a, done: false }); n++; } } else if (x.clear) t.items = []; else { const w = (x.tick || x.drop).replace(/^the /i, ''), i = t.items.findIndex((y) => same(y.t, w)) >= 0 ? t.items.findIndex((y) => same(y.t, w)) : t.items.findIndex((y) => y.t.toLowerCase().includes(w.toLowerCase())); if (i < 0) return `I do not see ${w} on it.`; hit = t.items[i].t; if (x.tick) t.items[i].done = true; else t.items.splice(i, 1); } }, { small: !x.clear });
    if (!r.ok) return reply(r.why); last = { id: x.id, at: Date.now() }; show(x.id); const t = r.doc.things.find((y) => y.id === x.id), left = t.items.filter((i) => !i.done).length; return reply(x.clear ? `${t.title} is empty now.` : x.add ? (n ? `${and(x.add)} ${x.add.length > 1 ? 'are' : 'is'} on ${t.title}. ${left} open.` : `That is on ${t.title} already.`) : x.tick ? `${hit}: done. ${left ? `${left} left.` : 'That was the last one.'}` : `${hit} is off ${t.title}.`);
  }
  async function timer(x) { const P = await parts(), r = store.change('', (d) => { const t = d.things.find((y) => y.id === x.id); if (!t) return false; if (x.go === 'again') { P.timerDo(t, 'reset'); P.timerDo(t, 'start'); } else P.timerDo(t, x.go); }, { small: true }); if (!r.ok) return null; last = { id: x.id, at: Date.now() }; show(x.id); const t = r.doc.things.find((y) => y.id === x.id), a = P.timerAt(t); return reply(a.s === 'run' ? `${t.title} is running: ${nn(Math.round(a.ms / 6e3) / 10)} minutes.` : a.s === 'pause' ? `${t.title} is paused with ${Math.max(1, Math.round(a.ms / 6e4))} minutes left.` : `${t.title} is back at the start.`); }
  function pick(x) { const t = store.doc().things.find((y) => y.id === x.id); if (!t) return null; const L = t.options.length > 2 ? t.options.filter((o) => o !== t.last) : t.options, o = L[Math.floor(Math.random() * L.length)]; store.change('', (d) => { d.things.find((y) => y.id === x.id).last = o; }, { small: true }); last = { id: x.id, at: Date.now() }; show(x.id); return reply(vary(`${o}.`, `It says ${o}.`, `${o}. No arguing with the wheel.`)); }

  // ---------------------------------------------------------------- commands, his look, the list
  async function command(x) {
    if (x.steps.some(refuses) || refuses(x.when)) return no(); const r = checkCommand(x); if (!r.ok) return reply(r.why, { intent: 'make_ask' }); const c = r.command, was = store.doc().cmds.find((y) => y.when === c.when); if (/^(?:yes|yeah|yep|sure|no|nope|stop|wait|cancel|undo|undo that|help|jarvis|hey jarvis|ok|okay|go on|go|do it|send|send it|hi|hey|thanks|what|why|how|more|next|back|done|again|now|call|text|open|play)$|^(?:call|text|message|facetime|dm) \S+$/.test(c.when)) return reply(`I need "${c.when}" for other things. Pick another phrase.`, { intent: 'make_ask' });
    const k = store.change(`The command "${c.when}"`, (d) => { d.cmds = d.cmds.filter((y) => y.when !== c.when); d.cmds.unshift(was ? { ...c, id: was.id } : c); }); if (!k.ok) return reply(k.why); return reply(`${was ? 'Changed. ' : ''}Say "${c.when}" and I ${and(c.steps.map((s) => s.replace(/\bmy\b/gi, 'your').replace(/\bme\b/gi, 'you').replace(/^what do I have (\w+)$/i, 'read you $1').replace(/^(?:what|how|when|where|who)\b.*$/i, (q) => `answer "${q}"`)))}.`, { intent: 'make_command' });
  }
  function commands(x) { const d = store.doc(); if (x.when) { const c = d.cmds.find((y) => y.when === x.when); return c ? reply(`"${c.when}": ${c.steps.map((s, i) => `${i + 1}. ${s}`).join('  ')}`) : null; } return d.cmds.length ? reply(`Your own ${d.cmds.length === 1 ? 'command' : 'commands'}:\n${d.cmds.map((c) => `"${c.when}": ${c.steps.join(', then ')}`).join('\n')}`, { say: `You have ${d.cmds.length}: ${and(d.cmds.slice(0, 6).map((c) => c.when))}.` }) : reply('You have none yet. Say "when I say", your phrase, and what I should do.'); }
  function look(x) {
    if (x.gold) return reply('Gold is off this house by your own word. Orange is as close as I go: say "turn orange".', { intent: 'make_ask' });
    const r = store.change(x.colour ? 'The colour' : 'The name at the top', (d) => { if (x.colour != null) d.look.colour = x.colour === 'violet' ? '' : x.colour; if (x.name != null) d.look.name = /^j\.?a\.?r\.?v\.?i\.?s\.?$/i.test(x.name) ? '' : x.name; }); if (!r.ok) return reply(r.why); wear(r.doc.look, W); last = null; const c = r.doc.look.colour;
    return reply(x.name != null ? `The top says ${(r.doc.look.name || 'J.A.R.V.I.S.').toUpperCase()} now.` : r.same ? 'I am wearing that one already.' : c ? vary(`${title(c)} it is.`, `There. ${title(c)}.`, `${title(c)}, all the way to the core.`) : 'Back in my own violet.', { private: false });
  }
  function list() { const d = store.doc(), on = d.things.filter((t) => t.on), off = d.things.filter((t) => !t.on), c = d.cmds; if (!d.things.length && !c.length) return reply('Nothing of your own yet. Try "add a counter for my pushups" or "put bitcoin on my screen".'); return reply([on.length ? `On your screen: ${and(on.map((t) => t.title))}.` : '', off.length ? `Switched off: ${and(off.map((t) => t.title))}.` : '', c.length ? `Your words: ${and(c.map((x) => `"${x.when}"`))}.` : ''].filter(Boolean).join('\n')); }
  function back(x) {
    const n = x.op === 'undo' ? store.undo() : store.redo(); if (!n) return reply(x.op === 'undo' ? 'Nothing of yours to take back.' : 'Nothing to bring back.'); last = null; wear(store.doc().look, W); show(''); if (x.op === 'redo') return reply(`Done again: ${low(n)}.`, { intent: 'make_undo' });
    const m = /^(Added|Took off|Changed|Moved|Put|Dropped|Cleared|The command|The colour|The name) ?(.*?)(?: back)?$/.exec(n) || [], w = m[2], s = { Added: `${w} ${is(w)} off again.`, 'Took off': `${w} ${is(w)} back.`, Changed: w === 'by your words' ? 'That change is taken back.' : `${w} is as it was.`, Moved: `${w} ${is(w)} back in the old place.`, Put: `${w} ${is(w)} off again.`, Dropped: `${w} works again.`, Cleared: 'Everything is back.', 'The command': `${w} is as it was before.`, 'The colour': 'The old colour is back.', 'The name': 'The old name is back at the top.' }[m[1]];
    return reply(s || 'Taken back.', { intent: 'make_undo' });
  }
  const low = (s) => s.charAt(0).toLowerCase() + s.slice(1);

  // ---------------------------------------------------------------- my question, his answer
  function meant(text) {
    const p = pend, t = bare(text); if (!p || Date.now() - p.at > 18e4) { pend = null; return null; } if (NO.test(t)) return { op: 'drop' }; const t1 = p.t || {};
    if (p.need === 'which') { const d = store.doc(), h = find({ ...d, things: d.things.filter((x) => p.ids.includes(x.id)) }, t.replace(/^the /i, ''), null) || (/\b(?:first|second|third)\b/i.test(t) ? { id: p.ids[/first/i.test(t) ? 0 : /second/i.test(t) ? 1 : 2] } : null); if (!h || !h.id) return null; return read(p.text, { ...state(), doc: { ...d, things: d.things.filter((x) => x.id === h.id) } }); }
    if (read(text, state())) return null; if (p.need === 'day') { const d = dayOf(t); return d && d.day ? { op: 'make', t: { ...t1, title: t1.title || d.name || title(d.label), day: d.day, time: d.time || '' } } : null; } if (TALK.test(t) && p.need !== 'steps' && p.need !== 'wish' || t.split(' ').length > 30) return null;
    if (p.need === 'place') return t.split(' ').length < 6 ? { op: 'set', id: p.id, set: { of: title(t.replace(/^(?:in|for|it'?s|make it) /i, '')), title: `${title(t.replace(/^(?:in|for|it'?s|make it) /i, ''))} weather` }, say: 'of' } : null;
    if (p.need === 'zone') { const z = zoneOf(t); return z ? { op: 'make', t: { ...t1, title: z.place, ...z } } : null; } if (p.need === 'options') { const L = many(t); return L.length > 1 ? { op: 'make', t: { ...t1, options: L } } : null; }
    if (p.need === 'title') return t.split(' ').length < 7 ? { op: 'make', t: { ...t1, title: title(t) } } : null; if (p.need === 'text') return { op: 'make', t: { ...t1, text: t.charAt(0).toUpperCase() + t.slice(1) } }; if (p.need === 'steps') return read(`add a button that ${t.replace(/^(?:it (?:should|can) |to )/i, '')}`, state()); if (p.need === 'wish') return read(`add a panel with ${t}`, state()) || { op: 'write', wish: `add ${t}`, as: t };
    return null;
  }
  const STEP = /^(?:set|place|value|item|timer|pick|look|make|list)$/, JOIN = /^(.{6,}?),? (?:and(?: then)?|then) ((?:call|open|play|tell|show|start|stop|text|read|remind|set|turn|make|add|put|change|what|how)\b.+)$/i;
  const ready = (text) => {
    const t = String(text || ''); if (t.length > 900 || own.has(t)) return null; if (running) { const y = read(t, { ...state(), mine: false }); return y && STEP.test(y.op) ? y : null; }          // a step of a command may start his timer or turn the colour, never another command
    const c = spoken(t, store.doc()); if (c) return { op: 'say', c }; if (rest && Date.now() - rest.at < 6e5 && /^(?:go on|continue|carry on|and the rest|the rest)$/i.test(bare(t))) return { op: 'rest' }; const x = meant(t) || read(t, state()); if (x) return x;
    const j = JOIN.exec(bare(t)), a = j && read(j[1], state()); return a && STEP.test(a.op) ? { op: 'both', a: j[1], b: j[2] } : null;          // "change your colour to blue and call me boss"
  };

  /** "what did I order", "is the login done": his orders to Claude (order.js, the list of jobs.js) */
  async function ordered(text) { if (running || !/\border(?:ed|s)?\b|\b(?:done|ready|finished|built|live)\b/i.test(text) || (ls.get('jarvis.jobs') || '[]') === '[]') return null; try { if (!JSON.parse(ls.get('jarvis.jobs')).some((j) => j && !j.off)) return /^(?:what (?:did|have) i order(?:ed)?|(?:what are |show (?:me )?)?my orders|what(?:'s| is) on claude'?s list)(?: (?:from|with) claude| so far)?$/i.test(bare(text)) ? reply('Nothing is waiting with Claude.') : null; const [m, j] = await Promise.all([import('./order.js'), import('../jobs.js?v=1')]), r = await m.orders(text, { jobs: j.createJobs() }); return r && r.text ? reply(r.text, { ...r, private: true, src: 'make' }) : null; } catch (e) { return null; } }

  async function hear(text, op) {
    const x = ready(text); if (!x) return ordered(String(text || '')); if (W.JMADE === S) heardAt = { t: bare(text), at: Date.now() }; if (!/^(?:say|rest|both)$/.test(x.op) && refuses(text)) return x.op === 'make' || x.op === 'command' || x.op === 'write' || x.op === 'order' ? no() : null; if (x.op !== 'say') pend = null;
    switch (x.op) {
      case 'both': { const a = await hear(x.a, op), go = J() && J().ask ? J().ask : ask; if (!a) return null; running++; const b = await Promise.resolve(go(x.b, {})).catch(() => null).finally(() => { running--; }), s = good(b) || b && b.pending ? String(b.text) : `I could not do "${x.b}".`; return { ...(b && b.pending ? b : a), text: `${a.text} ${s}`, say: `${a.say || a.text} ${(b && (b.say || b.text)) || s}`, links: [...(a.links || []), ...((b && b.links) || [])].slice(0, 5) }; }
      case 'say': return run(x.c.steps, x.c.when); case 'rest': { const s = rest.steps; rest = null; return run(s); } case 'drop': return reply(vary('Left alone.', 'Fine, nothing added.'));
      case 'make': if (x.gold) x.t.colour = ''; return put([x.t, ...(x.more || [])]); case 'ask': pend = { need: x.need, t: x.t, at: Date.now() }; return reply(x.q, { intent: 'make_ask', private: false });
      case 'which': { const L = store.doc().things.filter((t) => x.ids.includes(t.id)).map((t) => t.title); pend = { need: 'which', ids: x.ids, text: x.text, at: Date.now() }; return reply(new Set(L).size > 1 ? `Which one: ${L.slice(0, 4).join(', ').replace(/, ([^,]*)$/, ' or $1')}?` : 'There are two with that name. The first or the second?', { intent: 'make_ask' }); }
      case 'write': return write(x, op); case 'order': return order(x.wish); case 'set': return set(x); case 'place': return place(x); case 'remove': return remove(x); case 'value': return value(x); case 'item': return item(x); case 'timer': return timer(x); case 'pick': return pick(x);
      case 'run': { const t = store.doc().things.find((y) => y.id === x.id); last = { id: x.id, at: Date.now() }; return t.kind === 'link' ? reply(`${t.title}: one tap and it opens.`, { links: t.links.map((l) => ({ href: l.href, label: l.label })) }) : run(t.steps, t.title); }
      case 'undo': case 'redo': if (x.op === 'undo' && ordered1 && mine && Date.now() - ordered1.at < 3e5) return unorder(); return back(x); case 'list': return list(); case 'look': return look(x); case 'command': return command(x); case 'cmd_show': return commands(x);
      case 'cmd_drop': { const r = store.change(`Dropped "${x.when}"`, (d) => { d.cmds = d.cmds.filter((c) => c.when !== x.when); }); return reply(r.ok ? `Forgotten. "${x.when}" is just words again.` : r.why); } case 'cmd_add': { const c = store.doc().cmds.find((y) => y.when === x.when); return command({ when: x.when, steps: [...c.steps, ...x.steps] }); }
    } return null;
  }
  const sure = (text) => { try { const x = ready(text); return !!x && !(x.op !== 'say' && x.op !== 'rest' && refuses(text) && !/^(?:make|command|write|order)$/.test(x.op)); } catch (e) { return false; } };
  /** after every answer, whoever gave it */
  function note(text, r) { if (running || own.has(String(text || ''))) return; if (r && r.intent !== 'make_order') ordered1 = null; mine = !!(r && (r.team === 'make' || r.src === 'make')); if (r && r.intent === 'assistant_name') { const m = /^(.{2,18}?) it is\b/.exec(String(r.text || '')); if (m) { store.change('', (d) => { d.look.name = /^jarvis$/i.test(m[1]) ? '' : m[1]; }, { small: true }); wear(store.doc().look, W); } } }

  // ---------------------------------------------------------------- for the minds: the same gate, his own sentence is the yes (hands.js)
  function hands() {
    const H = W.JHANDS; if (!H || !H.add || H.has && H.has('make_panel')) return !!H; const gate = async (o, said) => { const m = await import('./mind.js'), r = m.readAnswer(JSON.stringify(o), { wish: said, doc: store.doc() }); return r.ok ? made(r) : { ok: false, text: r.why || 'I could not read that one.' }; }, obj = (s) => { try { const x = typeof s === 'string' ? JSON.parse(s) : s; return x && typeof x === 'object' && !Array.isArray(x) ? x : {}; } catch (e) { return {}; } };
    H.add({ name: 'make_panel', team: 'make', does: 'Adds a panel, button, counter, list, chart, timer, countdown, clock, note, live number (weather, coin, currency rate, news) or small calculator to his own JARVIS screen. It is there at once and stays.', args: { kind: 'one of: counter, list, note, timer, countdown, clock, chart, link, feed, ask, calc, pick, steps', title: 'short name for it', details: 'optional: a JSON object with the fields of that kind, like {"goal":100,"every":"day"} or {"src":"coin","of":"bitcoin"} or {"q":"the question a tile answers"} or {"steps":["open spotify"]} or {"items":["milk"]} or {"day":"2027-06-05"}' }, check: [], hear: /\b(?:add|put|make|create|build|pin|want|need|give me)\b.*\b(?:panel|tile|widget|button|counter|tracker|countdown|chart|graph|clock|screen|calculator|wheel|list|feature|timer|note)\b/i, step: 'Building', long: 6000, run: (a, env) => gate({ make: [{ ...obj(a.details), kind: a.kind, title: a.title }] }, env.said) });
    H.add({ name: 'change_screen', team: 'make', does: 'Changes, moves, hides, renames or takes off a panel he made, undoes the last change, changes the colour of JARVIS, or makes a voice command of his own. Takes his own plain sentence.', args: { words: 'the plain sentence, like "make the bitcoin panel red", "move pushups to the top", "undo the last panel", "when I say lock in, open spotify"' }, check: [], hear: /\b(?:panel|tile|widget|button|counter|screen|colou?r|undo|when i say|command|move|hide|rename|bigger|smaller)\b/i, step: 'Changing it', run: async (a, env) => {
      const s0 = mine, own = bare(env && env.said || ''); mine = true; try {          // a model may put his wish into plainer words, but it never starts his buttons and commands, and the steps of a new command are his own words
        const x = ready(a.words), k = x && x.op; if (!x || /^(?:say|rest|run)$/.test(k)) return { ok: false, text: x ? 'Say it to me yourself and I do it.' : 'I did not find that panel.' }; if (/^(?:command|cmd_add)$/.test(k) || k === 'make' && x.t.kind === 'steps') { const y = ready(own); if (!y || y.op !== k) return { ok: false, text: 'Say it in your own words: "when I say", your phrase, and what I should do.' }; return hear(own, {}); }
        return (await hear(a.words, {})) || { ok: false, text: 'I did not find that panel.' };
      } finally { mine = s0; } } });
    H.add({ name: 'made_list', team: 'make', does: 'Lists the panels, buttons and voice commands he made on his JARVIS screen.', args: {}, reads: true, private: true, hear: /\b(?:what|which|list|show)\b.*\b(?:panels?|widgets?|tiles?|commands?|did i (?:add|make))\b/i, run: async () => list() }); return true;
  }

  // ---------------------------------------------------------------- at the start: boot.js has drawn what he made; a browser that was cleared gets it back from the engine
  if (!hands() && page) setTimeout(hands, 3000);
  if (page) {
    let t = 0; const has = (d) => !!(d && Array.isArray(d.things) && (d.things.length || (d.cmds || []).length));
    W.addEventListener('olympus:made', () => { clearTimeout(t); t = setTimeout(() => { const doc = store.doc(); if (OS.run) Promise.resolve(OS.run('make_keep', { doc, gone: !has(doc) })).catch(() => {}); }, 4000); });
    if (ls.get('olympus.made') === null && OS.run) Promise.resolve(OS.run('make_read', {})).then((r) => { const d = r && (r.doc || (r.data && r.data.doc)); if (has(d) && ls.get('olympus.made') === null) { store.replace(d); screen(); } }).catch(() => {});
    // "I did 20 pushups" is written into his log by another ear before it comes here: his own counter counts it too
    let said = ''; W.addEventListener('jarvis:ask', (e) => { const d = e.detail; said = bare(String(typeof d === 'string' ? d : (d && (d.text || d.q)) || '')); }); W.addEventListener('jarvis:reply', (e) => { const q = said; said = ''; if (!q || heardAt && heardAt.t === q && Date.now() - heardAt.at < 6e4 || !/^Kept: /.test(String((e.detail && e.detail.text) || ''))) return; const x = read(q, { ...state(), mine: false }); if (x && x.op === 'value' && x.by) value(x).catch(() => {}); });
  }
  return { hear, sure, note, store, hands, run, get last() { return last; } };
}
export { COLOURS, plainWhen, stepsOf };
