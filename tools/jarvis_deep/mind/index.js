/* JARVIS in the Claude app: the mind behind the face (2027-01-01). The contract with the screen is ../SEAM.md: createMind(env) -> mind. This file joins the parts:
 *   character.js who he is · route.js what kind of question · core.js the answer · polish.js house style, voice · thread.js the talk · memory.js what he knows of him
 *   jobs.js several jobs in one sentence, todo.js his list, week.js his days, write.js Notion, calendar and drafts after his yes, think.js plan / draft / colder reader and research, when.js days and hours
 *   order.js "add a feature" · first.js danger, trade orders, one plain command · ../desk.js every dashboard · ../apps.js Gmail, Notion, calendar
 * The page has no network: the numbers are the copy taken when it was built. It never trades, sends, pays or deletes. */
import '../../renaissance/ren-live.js';                                                  // window.REN: the same model every Olympus screen uses
import { answer, packet } from '../../jarvis/deep-brain.js';
import { createNow } from '../../jarvis/now.js';
import { createDesk } from '../desk.js';
import { createApps } from '../apps.js';
import { memoryOrder } from '../extras.js';
import { createCore } from './core.js';
import { createThread } from './thread.js';
import { createKnown } from './memory.js';
import { createOrders } from './order.js';
import { first, picker, calm, still911 } from './first.js';
import { route, norm, ours } from './route.js';
import { createMaker } from '../make/index.js';
import { split as jobsOf, list as listOf, look as lookOf, write as writeOf, week as weekOf } from './jobs.js';
import { createTodo } from './todo.js';
import { createWrites, words } from './write.js';
import { when, local, plus, nice, isTime, mins, span, h12 } from './when.js';
import * as WK from './week.js';
import { clock } from './character.js';
const arr = (x) => (Array.isArray(x) ? x : []), cut = (s, n) => { s = String(s == null ? '' : s); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };
const NAMES = { bot: 'Zlarior', agency: 'Mercury' }, LATE = (p, ms, x) => Promise.race([p, new Promise((ok) => setTimeout(() => ok(x), ms))]);
const SAY = {
  not_granted: 'You have not let me use Claude on this page yet. Ask once more and choose Allow; until then I only have your records.', sampling_disabled: 'Claude is switched off for this account, so I only have your records.', not_declared: 'This copy of me was published without Claude. It has to be published again.',
  rate_limited: 'Too many questions at once. Give it a minute and ask again.', usage_limit: 'Your Claude plan is used up for now. Ask again when it refills.', session_expired: 'Claude wants you to sign in again. Then ask once more.', refused: 'Claude would not take that one. Put it another way.',
  empty_completion: 'Nothing came back. Ask it a little smaller.', prompt_too_large: 'That is more than fits in one go. Send me the part that matters.', image_rejected: 'I could not open that picture. A JPEG or a screenshot works.', images_unavailable: 'Pictures do not work in this view.', upstream_error: 'The line to Claude dropped. Ask again.', cancelled: '',
};

export async function createMind(env) {
  const now = () => Date.now(), ui = env.ui || {}, cfg = env.cfg || {}, use = (n) => Promise.resolve(env.use(n)).catch(() => null), panels = () => { try { if (ui.panels) ui.panels(); } catch (e) { /* the face's own trouble */ } };
  let sample = null, mcp = null, db = null, uid = null, known = null, apps = null, SNAP = null, M = null, INDEX = null, FIND = null, KNOW = [], nowQ = null, desk = null, core = null, state = 'off', draft = null, kept = [], todo = [], NEWS = [], KAL = null, DEC = null, BOARD = null, busy = null, WEEK = null, pend = null;
  const pick = picker(Math.floor(now() / 6e4)), R = () => globalThis.REN, et = (t) => { try { const e = R().et(t); return `${e.md} ${e.hm} ET`; } catch (e) { return ''; } };
  const doc = (id) => (db && uid ? db.doc(`data/users/${uid}/${id}`) : null), thread = createThread({ now, save: async (d) => { const x = doc('_thread'); if (x) await x.set(d); } });
  /* one write at a time per list */
  const keeper = (id, get) => { let w = Promise.resolve(); return () => { w = w.then(async () => { const x = doc(id); if (x) await x.set({ t: now(), items: get() }); }).catch(() => {}); return w; }; };
  const saveOrders = keeper('_orders', () => kept), saveTodo = keeper('_todo', () => todo);

  /* ------------------------------------------------------------------ the data beside the page */
  const got = new Map(), file = (rel) => { const m = INDEX && INDEX.files && INDEX.files[rel]; if (!m) return Promise.resolve(null); if (!got.has(rel)) got.set(rel, Promise.resolve(env.getJSON(m.src)).catch(() => null).then((j) => { if (j == null) got.delete(rel); return j; })); return got.get(rel); };
  const rows = async () => { if (!FIND) FIND = Promise.resolve(env.getJSON('data/find.json')).catch(() => null).then((j) => { if (!Array.isArray(j)) { FIND = null; return []; } return j; }); return FIND; };
  const ageH = () => (SNAP && SNAP.t ? (now() / 1000 - SNAP.t) / 3600 : null), age = () => { const h = ageH(); return h == null ? 'age unknown' : `taken ${et(SNAP.t)}, ${h < 1 ? 'under an hour ago' : h < 48 ? Math.round(h) + ' hours ago' : Math.round(h / 24) + ' days ago'}; not live`; };
  const path = (p) => String(p || '').replace(/^\.?\/+/, '').replace(/\?.*$/, '').replace(/^(\.\.\/)+/, '');
  /** the packet of the model, plus what it leaves out: is trading on, how old the balances are, the accounts beside the first two */
  const records = async () => { await LATE(data, 9000); if (!M) return ''; if (BOARD == null) BOARD = await beside().catch(() => ''); return [packet(M, R(), NAMES), BOARD, WEEK && WEEK.days[WEEK.days.length - 1].date >= local(now()).date ? `THE PLAN FOR HIS DAYS, made with you:\n${WK.draw(WEEK)}` : ''].filter(Boolean).join('\n'); };
  async function beside() {
    const r = R(), L = [], B = await file('board/board.json'), A = arr(B && B.accounts).filter((a) => a && a.name && typeof a.balance === 'number' && a.src_t && !a.plan_only), p = nowQ ? await nowQ.ask('is trading paused').catch(() => null) : null;
    if (p && /paused until/.test(p.text || '')) L.push(`Trading now: ${p.text.replace(/\n/g, ' ')} (his own order; a line that says what a bot does on a day describes its rule, not today).`);
    if (A.length) L.push(`The balances are from the PC's last report, ${et(Math.max(...A.map((a) => a.src_t)))}.`);
    for (const a of A) { if (['zlarior', 'atlas'].includes(a.key) && arr(M.accounts).some((x) => x.id === (a.key === 'atlas' ? 'atlas' : 'lit'))) continue; L.push(`Account ${a.name} (${a.stage || 'eval'}${a.status && a.status !== 'live' ? ', ' + a.status : ''}): balance ${r.usd0(a.balance)}${typeof a.to_pass === 'number' ? `, ${r.usd0(a.to_pass)} to pass` : ''}${typeof a.room === 'number' ? `, drawdown room ${r.usd0(a.room)}` : ''}.`); }
    return L.join('\n');
  }
  /** the page's own exact answer, as material for Claude and as the answer when Claude is not there */
  async function ready(q) {
    await LATE(data, 9000); try { const r = nowQ ? await nowQ.ask(q) : null; if (r && r.text) return r.text; } catch (e) { /* next */ } try { const a = M ? answer(q, M, R(), NAMES) : null; if (a && a.text) return a.text; } catch (e) { /* none */ } return '';
  }
  const data = (async () => {
    const [snap, ix] = await Promise.all([env.getJSON('snapshot.json'), env.getJSON('data/index.json')]).catch(() => [null, null]); INDEX = ix; SNAP = snap && snap.raw ? snap : null;
    if (SNAP) { try { M = R().model(SNAP.raw, SNAP.t); M.now = now() / 1000; } catch (e) { M = null; } }
    desk = createDesk({ index: INDEX || { t: SNAP ? SNAP.t : 0, dashboards: [], files: {} }, get: file, find: rows, know: () => KNOW, live: async () => (M ? packet(M, R(), NAMES) : '') });
    try { nowQ = createNow({ get: (p) => file(path(p)), live: async () => M, storage: null }); } catch (e) { nowQ = null; }
    panels(); const [E, A, K, D, k] = await Promise.all([file('nq/hubs/events.json'), file('nq/news_week.json'), file('kalshi/cloud_paper.json'), file('business/decisions.json'), env.getJSON('know.json')].map((p) => Promise.resolve(p).catch(() => null)));
    NEWS = news(E, A); KAL = K; DEC = D; KNOW = arr(k); panels();
  })().catch(() => {});

  /* ------------------------------------------------------------------ Claude, his apps, his corner of the database: each may be missing */
  const hands = globalThis.JHANDS ? Promise.resolve() : import('../../jarvis/hands.js').catch(() => null);          // the one list of jobs (BRAIN); the jobs themselves come from ../hands/
  const SAMPLE = use('sample'), DB = use('db'), UID = Promise.all([DB, use('user')]).then(([d, u]) => (d && u ? LATE(Promise.resolve(u.id()).catch(() => null), 12000, null) : null)).catch(() => null)
  const claude = SAMPLE.then(async (s) => {
    if (!s) return; await Promise.all([LATE(data, 12000), LATE(hands, 3000)]); sample = s; state = 'claude';
    core = createCore({ sample: s, get desk() { return desk && desk.pages.length ? desk : null; }, thread, get memory() { return known; }, keep: (x) => (maker && maker.keep ? maker.keep({ kind: 'doc', title: x.title, text: x.text, sources: x.sources }) : null), records, ready, age, can, extra, hands: () => (calm('') ? null : globalThis.JHANDS || null), confirm, now, nestMs: 70000, web: !cfg.computer, webLink: /^https:\/\/claude\.ai\/[\w\/-]+$/.test(String(cfg.webLink || '')) ? cfg.webLink : '' });
    core.limits(); panels();
  });
  const people = Promise.all([DB, UID]).then(async ([d, id]) => {
    db = d; uid = id; known = createKnown({ db: uid ? d : null, uid, now }); if (!uid) return;
    const read = async (id) => { const s = await LATE(Promise.resolve(doc(id).get()).catch(() => null), 10000, null); return s && s.exists ? s.data() : null; };
    const [, t, o, l, w] = await Promise.all([known.load().catch(() => {}), read('_thread'), read('_orders'), read('_todo'), read('_week')]); if (!WEEK && w && arr(w.days).length && typeof w.line === 'string') WEEK = w; thread.load(t); kept = arr(o && o.items).concat(kept).slice(-20); todo = arr(l && l.items).concat(todo).slice(-200); panels();
  }).catch(() => { known = known || createKnown({ db: null, uid: null }); });
  const connectors = use('mcp').then((m) => { mcp = m; if (!m) return null; let st = null; try { st = globalThis.localStorage; } catch (e) { /* none */ } apps = createApps({ mcp: m, storage: st || { getItem: () => null, setItem() {} }, onChange: panels, onDraft: (d) => { draft = d; } }); return apps.look(); }).catch(() => null);
  let waits = 0, saver = null; use('downloads').then((d) => { saver = d; }); /* only a real yes is one, and a yes to something he has stopped meanwhile (or asked past) is none: it would be written without a word */
  const confirm = async (x) => { if (!ui.confirm) return false; const c = busy, old = c && c.signal.aborted; waits++; try { const y = await ui.confirm(x); return (c && c.signal.aborted && !old) || !(y === true || (typeof y === 'string' && y.trim())) ? false : y; } catch (e) { return false; } finally { waits--; } };

  /* ------------------------------------------------------------------ what he can do here, truly, for "what can you do" */
  function can() {
    const J = globalThis.JHANDS, jobs = J ? arr(J.list()) : [], A = apps ? apps.list() : [];
    return [cfg.computer ? 'Answer anything about the world from what you know; explain, write, translate, calculate, code, argue, plan. No web search in this window: the platform shuts it where you may use his computer. His JARVIS on the phone or in the browser has it, and here you can open a search page on his screen.' : 'Answer anything about the world, with a web search when it can have changed; explain, write, translate, calculate, code, argue, plan.', 'Look at pictures he adds (up to 4).', `Read his ${desk ? desk.pages.length : ''} Olympus pages from a copy ${age()}, compare their numbers and draw them.`,
      A.length ? `Read ${A.map((a) => a.name).join(', ')} when he switched them on here (${A.filter((a) => a.on).map((a) => a.name).join(', ') || 'none is on yet'}); write a Gmail draft he sends himself.` : '', maker ? 'Make finished things that grow in front of him: a website, a deck, a plan with numbers, a flyer, a letter, a game, a tracker. "Build me a website for a bakery." Then he changes it by talking.' : '', cfg.computer ? '' : 'Deep research: several searches, then a report with numbered sources, kept on his shelf. "Research electric bikes deeply."', 'Plan his days from his list, his calendar and his records: "plan my week"; then "make Tuesday lighter", "put it on my list". Keep his list: "add call the printer to my list", "tick off milk". Several jobs in one sentence.', 'After he has read it and said yes: a new Notion page ("save this to Notion"), a new event in his calendar ("put the dentist on my calendar Friday at 3"). Never a change or a deletion there.', known && known.ok ? 'Remember what he tells you, for the next talks; he can see and delete all of it.' : '', 'Write an order for a new feature or a fix and, on his yes, send it to his builder.',
      jobs.length ? `On this device: ${jobs.slice(0, 24).map((j) => j.name.replace(/_/g, ' ')).join(', ')}.` : 'NOT here: calling people, opening other apps, alarms, or anything on the phone itself. That works in the JARVIS he installs on his Mac or PC and on his Olympus site.', 'Never: trade, arm a bot, send, post, buy or pay.'].filter(Boolean);
  }
  /* his list, as a tool and as a panel */
  const addTodo = (text, x) => { const t = { id: 't' + now().toString(36) + todo.length, text: cut(text, 200), due: (x && x.due) || '', ...(x && isTime(x.time) ? { time: x.time } : {}), pri: (x && x.pri) || 0, done: false }; todo.push(t); saveTodo(); panels(); return t; };
  const listTool = { name: 'my_list', label: 'Your list', private: false, description: 'His to-do list on this page. do: "show", "add" (text, optional due YYYY-MM-DD) or "done" (text of the item). Use add / done only when he asked for it in this message.', schema: { type: 'object', properties: { do: { type: 'string', enum: ['show', 'add', 'done'] }, text: { type: 'string' }, due: { type: 'string' } }, required: ['do'] },
    async run(i) { const open = () => todo.filter((t) => !t.done).map((t) => `${t.text}${t.due ? ` (due ${t.due})` : ''}`); if (i.do === 'add' && i.text) { addTodo(i.text, { due: /^\d{4}-\d\d-\d\d$/.test(i.due || '') ? i.due : '' }); return { result: { added: i.text, open: open() }, step: 'Put it on your list', kind: 'do' }; } if (i.do === 'done' && i.text) { const t = todo.find((x) => !x.done && norm(x.text).includes(norm(i.text))); if (!t) throw new Error(`Not on the list. On it: ${open().join('; ') || 'nothing'}`); t.done = true; saveTodo(); panels(); return { result: { done: t.text, open: open() }, step: 'Ticked it off', kind: 'do' }; } return { result: { open: open(), site: arr(DEC && DEC.todo).map((x) => x.what).filter(Boolean) }, step: 'Looked at your list' }; } };
  const extra = (q) => (/\b(?:list|to.?do|todo|tasks?|remind|done|finished|plan|today|tomorrow|priorit\w+)\b/i.test(q) ? [listTool] : []);

  /* ------------------------------------------------------------------ orders for the builder */
  const orders = createOrders({ cfg, confirm, mcp: async () => { await LATE(connectors, 4000); return mcp; }, when: () => et(now() / 1000), keep: { list: () => kept, add: async (x) => { kept = kept.filter((y) => y.id !== x.id).concat([{ id: x.id, title: x.title, size: x.size, text: x.text, q: x.q, t: now() }]).slice(-20); saveOrders(); panels(); }, drop: async (id) => { kept = kept.filter((y) => y.id !== id); saveOrders(); panels(); } },
    json: (p, op) => sample.json(p, { cache: false, modelTier: 'complex', signal: op && op.signal }), context: async (q) => { await LATE(data, 9000); let hits = ''; try { const r = desk ? await desk.defs.search.run({ query: q }, { known: () => false }) : null; hits = r && typeof r.result === 'object' ? arr(r.result.docs).slice(0, 3).map((x) => `${x.doc}, ${x.heading}: ${cut(x.text, 400)}`).join('\n') : ''; } catch (e) { /* without */ } return `THE PAGES (id: name):\n${desk ? desk.list().map((l) => cut(l, 120)).join('\n') : ''}${hits ? '\n\nFROM THE DOCS:\n' + hits : ''}\n\nTHE TALK SO FAR:\n${thread.turns('own').slice(-4).map((t) => `${t.role === 'user' ? 'HIM' : 'JARVIS'}: ${cut(t.content, 500)}`).join('\n')}`; } });
  let asked = null;                                                                       // an order that waits for one answer of his
  async function order(q, opt, step) {
    step({ text: 'Writing the order', kind: 'think' }); const r = await orders.make(asked ? `${asked}\nHe adds: ${q}` : q, opt);
    if (r.question && !asked) { asked = q; return { text: r.question, from: 'Order', follow: [] }; } asked = null; if (opt.onWords) opt.onWords(r.x.text.split('\n\n').slice(0, 1).join('') + '.'); const s = await orders.offer(r.x); return { text: s.sent ? s.text : `${s.text}\n\n${r.x.text}`, say: s.text.replace(/\*\*/g, ''), from: 'Order', follow: [] };
  }

  /* ------------------------------------------------------------------ the maker (../make/SEAM.md): "build me ..." starts at once and goes on beside the talk */
  let maker = null; try { maker = createMaker({ pics: true, get sample() { return sample || SAMPLE; }, get db() { return db; }, get uid() { return uid; }, get downloads() { return saver; }, /* read when needed: on a real page they come after the maker */ order: orders, now, web: !cfg.computer, measure: env.measure || null }); } catch (e) { maker = null; }
  const openThing = (opt) => { let id = (opt && opt.open) || ''; try { id = id || (env.openThing && env.openThing()) || (ui.thing && ui.thing()) || ''; } catch (e) { /* none */ } if (id) return String(id.id || id); const l = thread.last; return l && l.lane === 'make' && l.thing ? l.thing : ''; };
  const idOf = (t) => (typeof t === 'string' ? t : (t && t.id) || '');
  /** his sentence to the maker first. A job = he gets its one line now; the work has its own stop and no question ends it. null = not for the maker */
  async function workshop(q, opt) {
    if (!maker || !sample) return null; const open = openThing(opt); if (ours(q, !!open)) return null; if (asked && !/^(?:please |now |ok |okay )*(?:make|build|create|design|write)\b/i.test(q)) return null;
    let job = null; try { const k = known && known.ok ? known.about(q) : { near: [], more: [] }; job = maker.hear(q, { open, about: [...k.near, ...k.more].slice(0, 12), images: arr(opt && opt.images) }); if (job && typeof job.then === 'function') job = await LATE(job, 20000, null);          /* after a reload it fetches the open thing first */ } catch (e) { return null; } if (!job) return null; asked = null;
    const line = String(job.text || job.said || 'On it.'), key = 'm' + (job.id || now().toString(36)); thread.add({ q, a: line, lane: 'make', open: false, key, thing: idOf(job.thing) || open || '' });
    Promise.resolve(job.done).then(async (d0) => { const d = await job.reply || (d0 && !d0.sections ? d0 : {}) || {}, T = (d0 && (d0.sections ? d0 : d0.thing)) || (typeof job.thing === 'object' ? job.thing : null); if (!d0 && !job.reply) return; thread.patch(key, { thing: idOf(T) || idOf(job.thing) || open || '', a: cut([d.text || line, T ? about(T) : ''].filter(Boolean).join('\n'), 3000) }); panels(); return quiet().then(() => { if (d.say && ui.say && !ui.thing /* the workshop says it itself */ && d.error !== 'cancelled' && job.state !== 'stopped') ui.say(d.say); }); }).catch(() => {});
    return full({ text: line, from: 'Workshop', job, private: false });
  }
  /** a made thing in a few lines, so that "why did you add that" and "what is missing in it" have something to stand on */
  const about = (t) => { const p = (t && t.plan) || {}; return [`[${t.kind || 'thing'}: "${cut(t.title, 90)}", version ${t.v || 1}]`, arr(p.parts).length ? `Parts: ${arr(p.parts).map((x) => x.label).join(', ')}.` : '', arr(p.extras).length ? `Added without being asked: ${arr(p.extras).map((x) => `${x.what} (${x.why})`).join('; ')}.` : '', p.assumed ? `Assumed: ${p.assumed}` : '', arr(p.blanks).length ? `Still blank, his to fill: ${arr(p.blanks).map((x) => x.label || x).join(', ')}.` : ''].filter(Boolean).join('\n'); };
  const quiet = async () => { for (let i = 0; i < 600 && busy; i++) await new Promise((k) => setTimeout(k, 500)); };          // he is in the middle of something else: the news waits

  /* ------------------------------------------------------------------ memory he speaks about */
  async function remember(o) {
    if (!known || !known.ok) return 'I can only keep things when you open me in the Claude app, signed in. Here it is gone when you close the page.';
    if (o.add) { const x = await known.add(o.add.replace(/^i(?=['’ ])/, 'I').replace(/^[a-z]/, (c) => c.toUpperCase())); return pick('mem', [`Kept: ${x.text}`, `I have it: ${x.text}`, `That stays with me: ${x.text}`]).replace(/([^.!?])$/, '$1.'); }
    if (o.show) return known.list().length ? known.list().slice(0, 40).map((x) => '- ' + x.text).join('\n') : 'Nothing yet. Tell me things as they come up; I keep what matters, and you can delete any of it.';
    if (o.all) { const y = await confirm({ title: 'Forget everything?', text: `${known.list().length} things you told me. They are gone for good.`, yes: 'Forget all', no: 'Keep them' }); if (y === false) return 'Nothing was deleted.'; await known.clear(); panels(); return 'All gone. We start fresh.'; }
    const F = known.match(o.drop); if (F.length === 1) { await known.remove(F[0].id); return `Forgotten: ${F[0].text}`; } return F.length ? `Which one?\n${F.slice(0, 6).map((x) => '- ' + x.text).join('\n')}` : 'I have nothing about that.';
  }
  /* "I live in ..." style lines are caught by Claude (@@note); "remember that ..." needs no model */

  /* ------------------------------------------------------------------ his list, his days, what he wants written somewhere. `said` = the last turn that said something (not "On your list: ...") */
  const said = () => thread.all().reverse().find((t) => t.kind !== 'do' && t.lane !== 'make') || null, upcoming = () => (WEEK ? WK.blocks(WEEK).filter((b) => b.date >= local(now()).date) : []);
  const weekMeant = (q) => { const l = said(); return WEEK && upcoming().length && ((l && l.kind === 'week') || /\b(?:week|days?|plan)\b/i.test(q)) ? upcoming() : null; };
  let curQ = ''; const lists = createTodo({ items: () => todo, add: (t, x) => addTodo(t, x), save: () => { saveTodo(); panels(); }, site: () => arr(DEC && DEC.todo).filter((x) => x && !(x.until && String(x.until) < new Date().toISOString().slice(0, 10))), last: said, week: () => weekMeant(curQ), now });
  /** the made thing on the screen, as words; the last answer wins when it came after it */
  async function thingText(opt, q) { const id = openThing(opt), l = said(); if (!id || !maker || !maker.open || (l && thread.last && thread.last.lane !== 'make' && !/\b(?:page|web ?site|site|deck|slides|flyer|document|doc|letter|resume|invoice|trip|itinerary|business plan)\b/i.test(q))) return null; const t = await Promise.resolve().then(() => maker.open(id)).catch(() => null), T = t && (t.sections ? t : t.thing); return T && arr(T.sections).length ? { id, title: T.title, text: cut(arr(T.sections).map((x) => words(String(x.html || '').replace(/<(nav|button|select)\b[\s\S]*?<\/\1>/gi, ' ').replace(/<\/(?:a|label|td|th|span)>/gi, '$& '))).filter(Boolean).join('\n\n'), 60000), about: about(T) } : null; }
  const done = (q, r, x) => { thread.add({ q, a: r.text, lane: 'own', open: false, kind: 'do', ...(r.private ? { priv: true } : {}), ...x }); return full({ from: 'Done here', ...r }); };
  async function doList(q, x) { await LATE(people, 9000); curQ = q; const r = lists.do(x); if (x.do === 'add' && r && /^On your list/.test(r.text) && !(known && known.ok)) r.text += ' Only while this page is open: open me in the Claude app, signed in, and it stays.'; return done(q, { ...r, from: 'Your list' }); }
  async function doWrite(q, W, o, step) {
    if (W.do === 'never') return done(q, { text: W.what === 'calendar' ? 'I do not delete, move or change anything in your calendar. Do that one there yourself; a new event I can put in for you.' : 'I do not change or delete anything in your Notion. I can write you a new page with what you want in it.', from: 'Your rule' });
    await Promise.all([LATE(connectors, 6000), LATE(people, 4000)]); curQ = q; let calls = 0, first0 = null;
    const w = createWrites({ apps: () => apps, confirm, now, step, last: said, week: () => weekMeant(q), thing: () => thingText(o, q), json: async (p) => { await LATE(claude, sample ? 0 : 12000); if (!sample) throw { code: 'sampling_disabled' }; calls++; return sample.json(p, { cache: false, signal: o.signal }); } });
    if (W.do === 'page' && W.ask) { await LATE(claude, sample ? 0 : 12000); if (!core) return E('sampling_disabled'); talking(true); first0 = await core.ask(W.ask, { ...o, hard: false }); if (o.signal.aborted) return E('cancelled', { text: '' }); }
    const r = W.do === 'event' ? await w.event(q, W) : W.do === 'page' ? await w.page(W.ask ? { title: W.title } : W) : await w.draft(); if (o.signal.aborted) return E('cancelled', { text: '' }); pend = r.ask ? { q, t: now() } : null;
    const out = done(q, { ...r, from: W.do === 'draft' ? 'Gmail' : W.do === 'page' ? 'Notion' : 'Calendar', calls }); return first0 ? { ...first0, text: `${first0.text}\n\n${r.text}`, say: `${first0.say} ${r.say || r.text}`, links: arr(r.links).concat(first0.links).slice(0, 3) } : out;
  }
  /** his calendar read out by the page: no call. null = it could not be read for certain, then Claude looks with the tools */
  async function doLook(q, x, step) {
    if (!apps || !apps.list().some((a) => a.id === 'notion' && a.on)) return null; const L = local(now()), g = x.week || x.weekend ? WK.range({ days: 7, weekend: x.weekend, next: x.next }, now()) : { from: x.date || L.date, n: x.do === 'next' || (x.do === 'day' && !x.date) ? 7 : 1 }; if (x.week && !x.next) g.from = L.date; step({ text: 'Looking at your calendar', kind: 'read' });
    const c = await apps.events(g.from, plus(g.from, x.do === 'next' ? 60 : g.n)); if (c.no) return done(q, { text: c.no, from: 'Calendar' }); if (c.unread) return null; const S = c.events.filter((e) => e.date >= g.from).sort((a, b) => (a.date + a.time < b.date + b.time ? -1 : 1)), one = (e) => `${e.time ? (e.end && e.end !== '23:59' ? span(e.time, e.end) : h12(e.time)) : 'All day'}: ${e.title}`, later = S.filter((e) => e.date > L.date || !e.time || mins(e.end || e.time) > mins(L.time)), R = (text) => { thread.add({ q, a: text, lane: 'mail', open: false, priv: true }); return full({ text, from: 'Calendar', private: true, calls: 0 }); };
    if (x.do === 'next') return R(later.length ? `${later[0].title}, ${nice(later[0].date)}, ${later[0].time ? h12(later[0].time) : 'all day'}.` : 'Nothing ahead in the next 60 days.');
    if (x.do === 'free' && x.time && g.n === 1) { const a = mins(x.time), z = x.end ? mins(x.end) : a + 60, H = S.filter((e) => e.date === g.from && (!e.time || (mins(e.time) < z && mins(e.end || '23:59') > a))); return R(H.some((e) => e.time) ? `No: ${H.filter((e) => e.time).map((e) => `${e.title}, ${span(e.time, e.end)}`).join('; ')}.` : `Yes, ${nice(g.from)} at ${h12(x.time)} is free.${H.length ? ` All day it says: ${H.map((e) => e.title).join(', ')}.` : ''}`); }
    if (!S.length) return R(g.n === 1 ? `Nothing in your calendar ${g.from === L.date ? 'today' : g.from === plus(L.date, 1) ? 'tomorrow' : `on ${nice(g.from)}`}. The day is yours.` : 'Nothing in your calendar on those days.'); const D = [...new Set(S.map((e) => e.date))]; return R(D.map((d) => `### ${nice(d)}\n${S.filter((e) => e.date === d).map((e) => '- ' + one(e)).join('\n')}`).join('\n\n'));
  }
  async function doWeek(q, x, o, step) {
    await Promise.all([LATE(data, 9000), LATE(people, 9000)]); if (x.do === 'show') { if (!WEEK) return full({ text: 'There is no plan yet. Say "plan my week" and I make one from your list and what I know.', from: 'Your days', follow: ['plan my week'] }); const t = WK.draw(WEEK); thread.add({ q, a: t, lane: 'own', open: false, kind: 'week', ...(WEEK.priv ? { priv: true } : {}) }); return full({ text: t, say: WK.say(WEEK), from: 'Your days', private: !!WEEK.priv, visual: picture(WEEK), follow: ['put it on my list', 'put it in my calendar'], calls: 0 }); }
    await Promise.all([LATE(claude, sample ? 0 : 12000), LATE(connectors, 4000)]); if (!sample) return E('sampling_disabled', { text: 'To plan your days I need Claude, and Claude is not open in this view. Open me in the Claude app, signed in.' });
    const old = x.do === 'edit' ? WEEK : null, days = old ? old.days.map((d) => d.date).filter((d) => d >= local(now()).date) : ((g) => Array.from({ length: g.n }, (_, i) => plus(g.from, i)))(WK.range(x, now())); if (!days.length) return doWeek(q, { do: 'plan', days: 7 }, o, step);
    let cal = { events: [] }, on = !!(apps && apps.list().some((a) => a.id === 'notion' && a.on)); if (on) { step({ text: 'Looking at your calendar', kind: 'read' }); cal = await apps.events(days[0], plus(days[days.length - 1], 1)); }
    step({ text: old ? 'Changing the plan' : 'Going through your list and your days', kind: 'think' }); const open = todo.filter((t) => !t.done), k = known && known.ok ? known.about(q) : { near: [], more: [] }, rec = await records().catch(() => ''), last = thread.all().filter((t) => !t.priv && t.kind !== 'do' && t.kind !== 'week' && t.lane !== 'make').slice(-2).map((t) => `HIM: ${cut(t.q, 900)}\nJARVIS: ${cut(t.a, 900)}`).join('\n');
    talking(true); const P = WK.check(await sample.json(WK.PROMPT(q, { days, clock: clock(now()), talk: old ? '' : last, old: old ? JSON.stringify({ line: old.line, first: old.first, days: old.days.map((d) => ({ date: d.date, focus: d.focus, blocks: d.blocks })) }) : '', fixed: cal.events.map((e) => `${e.date} ${e.time ? `${e.time}-${e.end}` : 'all day'} ${cut(e.title, 90)}`).join('\n') || (on && !cal.no && !cal.unread ? '(nothing in it on these days)' : ''), list: open.slice(0, 40).map((t) => `- ${t.text}${t.due ? ` (by ${t.due}${t.time ? ' ' + t.time : ''})` : ''}`).join('\n'), site: arr(DEC && DEC.todo).slice(0, 10).map((t) => t && t.what && `- ${cut(t.what, 140)}${t.due ? ` (by ${t.due})` : ''}`).filter(Boolean).join('\n'), news: NEWS.filter((n) => days.includes(n.date) && /high|red|3/i.test(n.impact)).slice(0, 8).map((n) => `${n.date} ${n.time} ${n.title}`).join('\n'), records: cut(rec.replace(/THE PLAN FOR HIS DAYS[\s\S]*$/, ''), 3500), about: [...k.near, ...k.more].slice(0, 24).join('\n') }), { modelTier: 'complex', cache: false, signal: o.signal }), { days, events: cal.events, now: now() });
    if (!P) throw { code: 'invalid_json' }; WEEK = { ...P, t: now(), ...(cal.events.length ? { priv: true } : {}) }; const d = doc('_week'); if (d && !WEEK.priv) Promise.resolve(d.set(WEEK)).catch(() => {});      // what came from his calendar stays in this visit
    const text = [WK.draw(WEEK), cal.unread ? 'I could not read your calendar just now, so check it against that.' : ''].filter(Boolean).join('\n\n'); thread.add({ q, a: text, lane: 'own', open: false, kind: 'week', ...(WEEK.priv ? { priv: true } : {}) }); panels();
    return full({ text, say: WK.say(WEEK), from: 'Your days', private: !!WEEK.priv, visual: picture(WEEK), follow: ['put it on my list', 'put it in my calendar'], calls: 1 });
  }
  const picture = (P) => ({ kind: 'week', title: P.days.length === 1 ? nice(P.days[0].date) : `${nice(P.days[0].date)} to ${nice(P.days[P.days.length - 1].date)}`, unit: '', data: { days: P.days }, from: '' });
  /** several jobs, one after the other, each with its own answer; one that fails says so and the others go on */
  async function several(P, o) {
    const T = [], out = { text: '', say: '', sources: [], links: [], steps: [], follow: [], visual: null, private: false, calls: 0, from: '', many: P.length, jobs: [] }, W = o.onWords;
    for (const p of P) {
      const head = T.join('\n\n'); let r; try { r = await one(p.q, { ...o, ...(W ? { onWords: (w) => { if (w) W(head ? `${head}\n\n${w}` : w); } } : {}) }); } catch (e) { r = E((e && e.code) || 'upstream_error'); } if (o.signal.aborted) return E('cancelled', { text: '' });
      const t = r.error ? `"${cut(p.q, 80)}" did not work: ${r.error.text}` : r.text, shift = out.sources.length, cites = /(^|[^\w\]])\[\d{1,2}\]/.test(t) && arr(r.sources).length; T.push(cites && shift ? t.replace(/\[(\d{1,2})\]/g, (m, k) => (+k <= r.sources.length ? `[${+k + shift}]` : m)) : t); out.say += `${out.say ? ' ' : ''}${r.error ? t : r.say || t}`; out.sources.push(...arr(r.sources)); out.links.push(...arr(r.links)); out.steps.push(...arr(r.steps)); out.visual = out.visual || r.visual || null; if (r.private) out.private = true; out.calls += r.calls || 0; if (arr(r.follow).length) out.follow = r.follow; if (r.job) out.jobs.push(r.job); if (r.research) out.research = r.research; if (r.urgent) return r;
      if (W) W(T.join('\n\n'));
    }
    return full({ ...out, text: T.join('\n\n'), links: out.links.slice(0, 3), sources: out.sources.slice(0, 24), from: 'Several things' });
  }

  /* ------------------------------------------------------------------ ask */
  const myHands = () => { try { return (env.hands ? env.hands() : (globalThis.JFACE || {}).hands) || null; } catch (e) { return null; } };
  const E = (code, x) => ({ text: SAY[code] || SAY.upstream_error, sources: [], links: [], pictures: [], follow: [], from: '', private: true, error: { code, text: SAY[code] || SAY.upstream_error }, ...(x || {}) });
  const full = (r) => ({ say: r.text, sources: [], links: [], pictures: [], visual: null, follow: [], from: 'Claude', private: false, ...r });
  async function ask(text, opt) {
    opt = opt || {}; const was = calm(text); if (!was) return ask0(text, opt); let came = was.hands;          // a call to a person may take its time: he is choosing
    const W = opt.onWords, go = ask0(text, { ...opt, onOpen: () => { if (W && !came) W(was.line); }, ...(W ? { onWords: (w) => { if (w) { came = true; W(`${was.line}\n\n${w}`); } } } : {}) });
    const r = await Promise.race([go, new Promise((k) => setTimeout(() => { if (!came && !waits) k('late'); }, 8000))]);          // Claude may never come: then the rule speaks again, with its button
    if (r === 'late') { const gone = opt.signal && opt.signal.aborted; if (!gone && busy) busy.abort(); return gone ? E('cancelled', { text: '' }) : full(still911(text)); }
    if (!r || r.urgent || !calm('') || (r.error && r.error.code === 'cancelled')) return r; const t = (r.error && r.error.text) || r.text;
    return { ...(r.error ? full({ from: 'Now' }) : r), text: `${was.line}\n\n${t}`, say: `${was.line} ${(!r.error && r.say) || t}`, urgent: true, links: was.links.concat(arr(r.links)), follow: ['I am safe', ...arr(r.follow)].slice(0, 2) };
  }
  const talking = (on) => { try { if (maker) maker.talking(on); } catch (e) { /* the maker's own trouble */ } };
  async function ask0(text, opt) {
    opt = opt || {}; const q = String(text || '').trim(); if (!q && !arr(opt.images).length) return E('empty_completion'); if (busy) busy.abort(); const ctl = (busy = new AbortController()); if (opt.signal) { if (opt.signal.aborted) ctl.abort(); else opt.signal.addEventListener('abort', () => ctl.abort()); }
    const o = { ...opt, signal: ctl.signal }, step = (x) => { try { if (opt.onStep) opt.onStep(x); if (ui.status) ui.status(x.text); } catch (e) { /* the face */ } }; o.onStep = step;
    try {
      const P = !q || arr(opt.images).length || calm(q) || asked ? null : jobsOf(q, now()); if (P && !first(q, pick)) { if (opt.onOpen) opt.onOpen(); return await several(P, o); }
      return await one(q, o);
    } finally { if (busy === ctl) busy = null; if (maker && !busy) talking(false); }
  }
  /** one thing he wants */
  async function one(q, opt) {
    const o = { ...opt }, step = o.onStep, ctl = { signal: o.signal }; let Q = q || 'What is in this picture, and what should I know about it?'; const quick = first(Q, pick); if (quick) { if (!quick.urgent) thread.add({ q: Q, a: quick.text, lane: 'own', open: false }); return full(quick); } if (opt.onOpen) opt.onOpen();
    try {
      const bare = !arr(opt.images).length && !calm(Q); let L = null, W = null;
      if (bare) {
        if (pend && now() - pend.t < 6e5) { const a = when(Q, now()); if ((a.date || a.time) && Q.split(/\s+/).length < 9 && !/\?$/.test(Q)) Q = `${pend.q} ${Q}`; } pend = null;      // "friday at 3" after "Which day?"
        const open = openThing(o), mine = !open || /\b(?:(?:my|the) (?:(?:grocery|groceries|shopping|task|check) )?(?:to.?do|list|tasks?)\b(?! (?:section|part|page|of))|calendar|notion|gmail|drafts?)\b|^(?:remind|tick|mark)\b/i.test(Q); L = mine ? listOf(Q, now()) : null; W = mine && !L ? writeOf(Q, now()) : null;
        if (L && !L.remind) { asked = null; return await doList(Q, L); }
        if (lists.can && thread.last && thread.last.kind === 'do' && /^(?:undo(?: (?:that|it))?|take (?:that|it) back|put (?:it|that|them) back|no,? undo(?: that)?)[.!]?$/i.test(Q)) return done(Q, { ...lists.undo(), from: 'Your list' });
        if (W && W.do !== 'event') { asked = null; return await doWrite(Q, W, o, step); }
        if (!L && !W) { const w = await workshop(Q, o); if (w) return w; }
      } else if (q && arr(opt.images).length && !calm(Q)) { const w = await workshop(Q, o); if (w) return w; }      // with photos: a thing made from them, or a photo for the thing on the screen
      /* "open Spotify", "look at my screen": his own computer reads his exact words first (../hands/, only in the installed app); null = not for it */
      const C = calm(Q), H = C && !C.hands ? null : myHands(); if (H && H.hear && !arr(opt.images).length && !asked) {
        const last = thread.last, h = await Promise.resolve(H.hear(Q, { before: last ? last.q : '', signal: ctl.signal, onStep: step })).catch(() => null); if (ctl.signal.aborted) return E('cancelled', { text: '' });
        if (h && arr(h.images).length && sample) { await LATE(claude, 0); return full(await core.ask(h.then || Q, { ...o, images: h.images, private: true, direct: false })); }
        if (h) { thread.add({ q: Q, a: h.text, lane: 'own', open: false, ...(h.private ? { priv: true } : {}) }); return full({ ...h, images: undefined, private: !!h.private }); } o.direct = false;
      }
      const only = H && H.missing ? H.missing(Q) : ''; if (only && !arr(opt.images).length) return full({ text: only, from: 'This device' });
      if (L) return await doList(Q, L); if (W) { asked = null; return await doWrite(Q, W, o, step); }
      const K = bare && !openThing(o) ? weekOf(Q) || (WEEK && thread.last && (thread.last.kind === 'week' || (thread.last.kind === 'do' && (said() || {}).kind === 'week')) && WK.EDIT.test(Q) && Q.length < 300 ? { do: 'edit' } : null) : null; if (K) { asked = null; return await doWeek(Q, K, o, step); }
      const mo = memoryOrder(Q); if (mo) { await LATE(people, 9000); const t = await remember(mo); panels(); return full({ text: t, from: 'Memory', private: true }); }
      if (/^(?:jarvis,? )?(?:send (?:it|the order)|yes,? send it)\W*$/i.test(Q) && kept.length) { const s = await orders.offer(kept[kept.length - 1]); return full({ text: s.text, from: 'Order' }); }
      await LATE(claude, sample ? 0 : 12000); if (!sample || !core) { const t = await ready(Q); return t ? full({ text: t, from: 'Records' }) : E('sampling_disabled', { text: 'For this one I need Claude, and Claude is not open in this view. Open me in the Claude app, signed in.' }); }
      if (bare) { const w = await workshop(Q, o); if (w) return w; }                              // Claude came only now
      const r0 = route(Q, { last: thread.last, pictures: arr(opt.images).length }); if (asked && r0.lane !== 'order' && (/\?\s*$/.test(Q) || /^(?:what|who|how|why|when|where|which|is|are|do|does|did|can|tell me|show me)\b/i.test(Q))) asked = null;      // he went on to something else
      if ((r0.lane === 'order' || asked) && !arr(opt.images).length) { if (asked && /^(?:never ?mind|forget it|stop|cancel|no)\b/i.test(Q)) asked = null; else if (r0.lane === 'order' || asked) { const r = await order(Q, o, step); thread.add({ q: Q, a: r.text, lane: 'own', open: false }); return full(r); } }
      if (r0.lane === 'mail') o.mail = await mail(Q, step); else await LATE(people, thread.size ? 0 : 1500);
      if (o.mail && o.mail.no) { thread.add({ q: Q, a: o.mail.no, lane: 'own', open: false }); return full({ text: o.mail.no, from: 'Your apps', private: true }); }
      if (r0.lane === 'mail' && bare) { const k = lookOf(Q, now()), a = k ? await doLook(Q, k, step) : null; if (a) return a; }
      draft = null; o.onNote = (t) => { step({ text: `Kept in mind: ${cut(t, 80)}`, kind: 'do' }); panels(); };
      if ((r0.back && (!r0.fresh || /\b(?:it|this|that|these|those|them)\b/i.test(Q))) || /\b(?:page|site|website|deck|slides?|flyer|document|doc|letter|headline|section)\b/i.test(Q)) { const t = bare ? await thingText(o, Q) : null; if (t) o.thing = `${t.about}\n${cut(t.text, 5000)}`; }
      talking(true); const r = await core.ask(Q, o); if (!draft && /^(?:(?:please|can you|could you|jarvis|help me)[, ]+)*(?:write|draft|compose|reword|answer|reply)\b.*\b(?:e-?mail|mail|reply)\b/i.test(Q) && r.text.length > 60 && apps && apps.list().some((x) => x.id === 'gmail')) r.follow = ['save it as a gmail draft', ...arr(r.follow)].slice(0, 2); if (draft) { const d = draft, body = `To: ${d.to || '(you fill it in)'}\nSubject: ${d.subject}\n\n${d.body}`; draft = null; const y = await confirm({ title: 'Save this as a Gmail draft?', text: body, yes: 'Save draft', no: 'No', edit: true }); if (y !== false) { const e = /^To: (.*)\nSubject: (.*)\n\n([\s\S]*)$/.exec(typeof y === 'string' ? y : body), s = await apps.saveDraft(e ? { to: e[1], subject: e[2], body: e[3], reply: d.reply } : d); r.text += `\n\n${s.msg}`; r.say = s.msg; } }
      return r;
    } catch (e) {
      const code = ctl.signal.aborted ? 'cancelled' : (e && e.code) || 'upstream_error'; if (['not_granted', 'sampling_disabled', 'not_declared', 'capability_removed', 'capability_disabled'].includes(code)) { state = 'records'; panels(); }
      if (code === 'cancelled') return E('cancelled', { text: '' }); const why = code === 'rate_limited' && e.reason === 'usage_limit' ? 'usage_limit' : code, t = ['refused', 'image_rejected', 'prompt_too_large', 'invalid_json'].includes(code) ? '' : await ready(Q).catch(() => '');
      if (t) return full({ text: t, from: 'Records', follow: [], why: SAY[why] || '' });                         // Claude is away: the page's own exact answer, when there is one
      return E(code, { error: { code, text: SAY[why] || SAY.upstream_error }, text: SAY[why] || SAY.upstream_error });
    }
  }
  /** his mail, notes, calendar: the app is switched on with one tap in the middle of the question, then the answer goes on */
  async function mail(q, step) {
    await LATE(connectors, 6000); const L = apps ? apps.list() : [], about = (a) => (a.id === 'gmail' ? /\b(?:e-?mails?|gmail|inbox|mail|unread|wrote to me|sent me)\b/i : /\b(?:notion|calendar|schedule|agenda|appointments?|meetings?|free|busy|notes?)\b/i).test(q), want = L.filter(about);
    if (!want.length) return { no: 'I cannot see that here: no mail or calendar is connected to this page. In Claude: Settings, Connectors, add Gmail, Notion or Google Calendar, then ask again.' };
    if (!want.some((a) => a.on)) { const a = want[0], y = await confirm({ title: `Let me look in your ${a.name}?`, text: `${a.what} What I read there is used for your question only and never kept.`, yes: 'Allow', no: 'Not now' }); if (y === false) return { no: `Then I leave your ${a.name} alone.` }; step({ text: `Opening ${a.name}`, kind: 'read' }); if (!(await apps.allow(a.id))) { const m = (apps.list().find((z) => z.id === a.id) || {}).msg; return { no: m || `${a.name} did not open. Try again in a minute.` }; } }
    const T = await apps.tools(q + ' ' + want.map((a) => a.name).join(' ')); return T.length ? T : { no: 'The app is on, but it gave me nothing to read with. Try again in a minute.' };
  }

  /* ------------------------------------------------------------------ the panels */
  function news(E0, A0) {
    const day = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date()), end = new Date(Date.parse(day + 'T12:00:00Z') + 9 * 864e5).toISOString().slice(0, 10), L = [], put = (e) => { const d = String(e.date || e.day || '').slice(0, 10), title = e.title || e.t || e.name || e.event; if (!title || d < day || d > end) return; if (!L.some((x) => x.date === d && x.time === (e.time || '') && (x.title === title || x.impact === (e.impact || '')))) { const l = arr(e.lines)[0] || {}; L.push({ date: d, time: String(e.time || ''), title: String(title), impact: String(e.impact || ''), f: e.f || e.forecast || l.f || '', p: e.p || e.previous || l.p || '' }); } };
    for (const e of arr(E0 && (E0.events || E0.rows || E0.week))) if (e && typeof e === 'object') put(e); for (const e of arr(A0 && A0.events)) put(e); return L.sort((a, b) => (a.date + a.time < b.date + b.time ? -1 : 1)).slice(0, 30);
  }
  function kalshi() {
    const A = KAL && KAL.live_legs; if (!A || typeof A.net_usd !== 'number') return null; const p = A.risked_usd ? (A.net_usd / A.risked_usd) * 100 : 0; return { label: 'Kalshi paper', value: `${p < 0 ? '-' : '+'}${Math.abs(p).toFixed(2)}%`, note: `${A.net_usd < 0 ? '-' : '+'}$${Math.abs(A.net_usd).toFixed(2)} · ${A.bets} bets, practice money`, tone: A.net_usd < 0 ? 'bad' : 'ok' };
  }
  function view() {
    const r = R(), h = ageH(), fresh = h == null ? 0 : Math.max(4, Math.round(100 * Math.max(0, 1 - h / 48)));
    return {
      asof: SNAP ? `Data from ${et(SNAP.t)}` : '', core: [{ k: 'DATA', v: fresh, t: h == null ? 'none' : h < 1 ? 'fresh' : `${Math.round(h)} h` }, { k: 'CLAUDE', v: state === 'claude' ? 100 : 0, t: state === 'claude' ? 'on' : 'off' }, ...(known && known.ok ? [{ k: 'MEMORY', v: Math.max(3, Math.min(100, known.list().length / 2)), t: String(known.list().length) }] : []), { k: 'PAGES', v: INDEX ? 100 : 0, t: INDEX ? String(arr(INDEX.dashboards).length) : '--' }],
      approvals: [...kept.slice().reverse().map((x) => ({ id: x.id, text: `Send to your builder: ${x.title}`, yes: () => orders.offer(x).then((s) => { if (ui.say) ui.say(s.text.replace(/\*\*/g, '')); return s; }), no: () => orders.drop(x.id) }))].slice(0, 6),
      todo: [...todo.filter((t) => !t.done || now() - (t.at || 0) < 6e4).map((t) => ({ ...t, set: (v) => { t.done = !!v; t.at = now(); saveTodo(); panels(); } })), ...arr(DEC && DEC.todo).filter((x) => x && x.what && !(x.until && String(x.until) < new Date().toISOString().slice(0, 10))).map((x, i) => ({ id: 'd' + i, text: cut(x.what, 120), due: x.due || '', pri: 2, done: false }))].slice(0, 30), addTodo,
      news: NEWS, kalshi: kalshi(), accounts: M ? arr(M.accounts).map((a) => ({ name: a.bot === 'lit' ? String(a.name).replace(/^Zlarior/, NAMES.bot) : String(a.name), balance: r.usd0(a.balance), room: a.room != null ? r.usd0(a.room) : '', goal: a.toGo != null ? `${r.usd0(a.toGo)} ${a.goalWord || ''}`.trim() : '' })) : [], line: M ? cut(M.headline || '', 140) : '',
    };
  }
  return {
    maker, ask, newTopic() { asked = null; thread.clear(); panels(); }, get ready() { return state === 'claude' ? 'claude' : SNAP ? 'records' : 'off'; }, panels: view,
    apps: () => (apps ? apps.list().map((a) => ({ ...a, toggle: () => (a.on ? (apps.off(a.id), Promise.resolve(false)) : apps.allow(a.id)) })) : []),
    memory: { get ok() { return !!(known && known.ok); }, list: () => (known ? known.list() : []), add: (t) => known.add(t).then((x) => { panels(); return x; }), remove: (id) => known.remove(id).then(panels), clear: () => known.clear().then(panels) },
    loaded: Promise.all([data, claude, people, connectors]),
  };
}
