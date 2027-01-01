// WORK AND MONEY, TOGETHER WITH HIM (owner 2026-12-30: "How can it be a real life Jarvis like the one in Iron Man?"). The page's thin side of core/tools_earn.py: the engine decides and writes, this file
// asks it first, runs the clock of a work block, looks in once in the middle, keeps his journal and his lists, and hands night work to Claude (jarvis/jobs.js).
//   createWork({ ask, page, OS, mind, smart, hides, jobs, storage, now, emit, line, sync }) -> { hear(text) -> Promise<reply | null>, note(text, reply), block(), close() }
//     ask(text)  the whole JARVIS      page(text)  the page's own part (rules and the mind)      mind(text, opt)  the AI alone (agent.ask)      OS  the engine: get, run, say, phone      smart()  true = a key is on
//     reply null = not about work: the usual way answers
// With a key the mind writes, plays a part and explains (MIND below): it gets his sentence, this talk and the engine's own first version, so the facts and prices stay true; it fails = that first version is
// the answer. What looks private (brain.js looksPrivate), the block, his week, his list and "while I sleep" never go to an AI, and his name is taken out before and put back after.
// Nothing here sends, signs up, applies, pays, posts or trades. Test: node tests/test_jarvis_work.mjs
import { createJobs } from './jobs.js?v=1';

const SITES = (may) => import('./site60/index.js?v=2').then((m) => m.createSite60({ may })).catch(() => null);          // "build a site for Mike's Barber Shop": made on this device, never online
const ROLE = 'jarvis.practice', OVER = 'practice over';          // a customer is on the line: kept, so that opening JARVIS again (a new talk) lets him go
const KEY = 'jarvis.work', MIND = /^(?:write|draft|reply|play|ideas|list|topic|explain|two|weekend|prop|proposal|cash|drop)$/, TEXT = /^(?:write|draft|reply|prop|proposal)$/, OPEN = /^(?:remote|money0?|fast|out|charge)$/;
const HOW = { text: 'Answer with the finished text only, ready to copy: no title, no comment, no quotes. His plain voice: short, everyday words, no flattery.', play: 'Stay in the role of the owner of that business and answer with their next line only, one or two short sentences, not easy to win over. If he says stop, leave the role and give two honest tips about what he said.', say: 'Answer out loud in at most four short sentences, or a short list when he asked for several things.' };
const flat = (s) => String(s == null ? '' : s).replace(/[’‘]/g, "'").replace(/\s+/g, ' ').trim(), min = (n) => `${n} minute${n === 1 ? '' : 's'}`;
const YES = /^(?:yes|yep|yeah|ok(?:ay)?|sure|do it|go ahead)(?:[, ]+(?:please|do it|go ahead|cancel it|take it back|drop it))*[.!]*$/i, WEAK = /^(?:no_answer|ai_down|assistant_offline|search|unknown|cant|empty|fallback|tool_error|no_page)$/;

/** a sum that goes on: "40 times 3", then "and with 4 of them?", "plus 90", "split that over 5 months" */
const OPS = { plus: '+', add: '+', minus: '-', less: '-', times: '*', x: '*', '*': '*', '+': '+', '-': '-', 'multiplied by': '*', 'divided by': '/', over: '/', by: '/', '/': '/' }, NUM = '\\$?(\\d[\\d,]*(?:\\.\\d+)?)';
const FULL = new RegExp(`^(?:what(?:'s| is) |how much is |and )?${NUM} ?(plus|minus|times|x|\\*|\\+|-|\\/|multiplied by|divided by) ?${NUM}\\??$`, 'i'), ON = new RegExp(`^(?:and |then |ok |now )*(plus|add|minus|less|times|divided by) ${NUM}(?: (?:more|to (?:it|that)|dollars|bucks))?\\??$`, 'i'), WITH = new RegExp(`^(?:and |but |what )*(?:if (?:it(?:'s| is) )?|with |for )${NUM}(?: of (?:them|those|these))?\\??$`, 'i'), SPLIT = new RegExp(`^(?:and |then |ok |now )*(?:split|divide|spread) (?:that|it|this)? ?(?:over|by|into|in|across|between) ${NUM} ?([a-z]+)?\\??$`, 'i');
const num = (x) => Number(String(x).replace(/,/g, '')), sum = (a, op, b) => (op === '+' ? a + b : op === '-' ? a - b : op === '*' ? a * b : b ? a / b : NaN), show = (n) => (Math.round(n * 100) / 100).toLocaleString('en-US');
/** -> { v, say, a, op, b } or null; last = what the sum before gave */
export function goOn(text, last) {
  const t = flat(text); let m = FULL.exec(t); const make = (a, op, b, unit) => { const v = sum(a, op, b); return Number.isFinite(v) ? { a, op, b, v, say: `${show(v)}${unit ? ` ${unit}` : ''}.` } : null; };
  if (m) return make(num(m[1]), OPS[m[2].toLowerCase()], num(m[3])); if (!last) return null;
  if ((m = ON.exec(t))) return make(last.v, OPS[m[1].toLowerCase()], num(m[2])); if ((m = WITH.exec(t))) return make(last.a, last.op, num(m[1]));
  if ((m = SPLIT.exec(t))) { const w = (m[2] || '').replace(/s$/, ''); return make(last.v, '/', num(m[1]), w === 'people' || w === 'way' ? 'each' : w ? `a ${w}` : ''); } return null;
}

export function createWork(o = {}) {
  const W = globalThis, LS = o.storage || W.localStorage, now = o.now || Date.now, D = o.OS, jobs = o.jobs === null ? null : o.jobs || createJobs({ storage: LS }), smart = o.smart || (() => { try { return !!((W.JARVIS_SMART.status() || {}).smart || {}).active; } catch (e) { return false; } });
  const emit = o.emit || ((d) => W.dispatchEvent(new CustomEvent('jarvis:notice', { detail: d }))), line = o.line || ((t) => { try { if (W.OlyJournal && W.OlyJournal.line) W.OlyJournal.line('JARVIS', t); } catch (e) { /* the journal waits */ } });
  const mind = o.mind || ((t, x) => { try { const A = W.JARVIS_SMART.agent; return A ? A.ask(t, x) : null; } catch (e) { return null; } }), hides = o.hides || (async (t) => { try { const m = await import('./brain.js'); return !!m.looksPrivate(t); } catch (e) { return true; } });
  const mayI = async (r) => { if (!D || !D.run) return ''; const a = await Promise.race([D.run('shop_may', { name: r.name, site: '', phone: r.facts.phone || '', email: '' }), new Promise((ok) => setTimeout(() => ok(null), 1500))]); return a && a.may === false ? a.why : ''; };          // who said never again gets no page either
  let made0 = null; const sites = () => (o.sites !== undefined ? o.sites : typeof document === 'undefined' ? null : made0 || (made0 = SITES(mayI))); if (typeof document !== 'undefined') setTimeout(sites, 6000);          // seven files: with his first sentence, or once the page is quiet
  let handed = '', by = '', ticks = [], talk = [], thought = false, wait = null, calc = null;
  const heard = (part, q, a) => { const open = MIND.test(part) || OPEN.test(part); if (!open) return; talk = talk.concat([{ role: 'user', text: q }, { role: 'assistant', text: flat(a).slice(0, 1200) }]).slice(-10); };
  const read = () => { try { return JSON.parse(LS.getItem(KEY)) || null; } catch (e) { return null; } }, save = (b) => { try { if (b) LS.setItem(KEY, JSON.stringify(b)); else LS.removeItem(KEY); } catch (e) { /* no room: the block still runs */ } };

  /* ---- the practice customer (core/earn_play.py): he leaves with "stop", after ten quiet minutes, on a new talk, or when another part of JARVIS answered */
  const flag = (on) => { try { if (on) LS.setItem(ROLE, '1'); else LS.removeItem(ROLE); } catch (e) { /* only for this page then */ } roleOn = !!on; return roleOn; };
  let planned = 0, roleOn = false; const role = () => roleOn, hangUp = async () => { if (!roleOn) return; flag(false); talk = []; if (D && D.run) await D.run('work_say', { text: OVER }).catch(() => null); };
  try { roleOn = LS.getItem(ROLE) === '1'; } catch (e) { /* no storage */ } hangUp();
  try { addEventListener('jarvis-practice', (e) => flag(e.detail)); } catch (e) { /* no window */ }          // jarvis/ideas.js heard him start or stop it
  const others = () => { try { dispatchEvent(new Event('jarvis-practice-over')); } catch (e) { /* no window */ } };          // the older practice calls (bizpack/index.js) hang up with the same word
  if (D && D.post) { const post = D.post; D.post = async (path, ...x) => { if (path === 'fresh') { others(); await hangUp(); } return post.call(D, path, ...x); }; }

  /* ---- the clock: one look in the middle, one word at the end; both quiet, both only while the page is open */
  const clear = () => { ticks.forEach(clearTimeout); ticks = []; };
  function watch() {
    clear(); const b = read(); if (!b) return; if (now() > b.end + 54e5) return save(null);
    const at = (t, f) => { const d = t - now(); if (d > 0) ticks.push(setTimeout(f, d)); };
    at(b.check, () => emit({ id: 'work-mid', key: `work-mid|${b.end}`, kind: 'work', level: 'tip', text: `${min(Math.max(1, Math.round((b.end - now()) / 6e4)))} left. Still on it?`, why: b.title, do: 'Say done, stuck or something else.', ask: 'what is my step', private: true }));
    at(b.end, () => emit({ id: 'work-end', key: `work-end|${b.end}`, kind: 'work', level: 'soon', text: 'Time is up. Say stop and I write down what came out, or ten more minutes.', why: b.title, do: '', ask: 'how long left', private: true }));
  }
  function clock(r) {
    const t = r.timer; if (!t) return; if (t.stop) { save(null); return clear(); }
    const b = read() || {}, n = now(); save({ title: (r.block || {}).title || b.title || '', end: n + t.minutes * 6e4, check: t.check ? n + t.check * 6e4 : 0 }); watch();
  }
  const LABEL = (s) => String(s.title || s.url).slice(0, 60);
  function shape(r) {
    if (r.draft && (r.apps || []).every((x) => /^sms:/.test(x.href || ''))) delete r.draft;          // the page opens its email editor for a draft with an id: not for a text or a post
    clock(r); if (r.journal && D.phone) line(r.journal); if (r.sync && o.sync) o.sync();
    const S = (r.sources || []).filter((s) => s && /^https:/.test(s.url || '')), text = r.detail || r.say;
    return { text, say: r.say, intent: 'work', src: 'core', from: D.phone ? 'This phone' : 'This computer', private: true, links: S.map((s) => ({ href: s.url, label: LABEL(s) })), apps: (r.apps || []).filter((a) => /^(?:sms|mailto):/.test(a.href || '')), copy: r.copy || undefined, follow: (r.follow || []).slice(0, 3), block: r.block || undefined, me: r.me || undefined };
  }
  async function local(t) {
    const r = await D.say(t).catch(() => null); if (r && (r.scene || roleOn)) flag(r.scene); if (!r || !r.say || (r.did || r.tool) !== 'work_say') return r && r.say && r.did ? shape(r) : null;
    if (r.job && jobs) { const j = await jobs.ask(`have Claude ${r.job}`); handed = 'new'; if (j) return { ...j, follow: ['What is Claude working on?', 'Cancel that job'] }; }
    return shape(r);
  }

  async function hear(text0) {
    let text = text0; const Z = await sites(), full = Z && Z.named ? Z.named(text) : ''; if (full) text = full;          // "write the proposal" while a shop's page is up: it is for that shop
    const t = flat(text), was = handed; handed = ''; if (!t || t.length > 4000) return null;
    const S = await sites(), made = S ? await S.hear(t).catch(() => null) : null; if (made) { thought = false; await hangUp(); return made; }
    if (roleOn && /^(?:(?:hey|ok(?:ay)?|so|wait)[, ]+)*jarvis\b[, ]*(?!stop\b|end\b|cut\b|enough|(?:how|what) (?:did|was)|that'?s enough)\S/i.test(t)) await hangUp();
    if (planned) { const at = planned; planned = 0; if (Date.now() - at < 300e3 && /^(?:yes|yep|yeah|ok(?:ay)?|sure|do it|go ahead|write them|no|nope|not now|the (?:starter|3-?d|call engine).{0,12})(?:[,. ]+(?:please|sir|jarvis|do it|write them|go ahead))*\W*$/i.test(t)) { const r = await local(t); if (r) { if (/\?\s*$/.test((r.text || '').split('\n')[0])) planned = Date.now(); return r; } } }
    if (jobs) {
      if (was === 'new' && YES.test(t)) { handed = was; return { text: 'Claude has it already. You do not have to do anything.', say: 'Claude has it already. You do not have to do anything.', intent: 'jobs', src: 'jobs', links: [], private: true }; }
      if (was === 'drop' && YES.test(t)) return { text: 'Already taken back. Claude will not start it.', say: 'Already taken back. Claude will not start it.', intent: 'jobs', src: 'jobs', links: [], private: true };
      const m = jobs.match(t); if (m) { const j = await jobs.ask(t); if (j) { handed = m === 'list' ? '' : m; return j; } }
    }
    if (calc) { const n = FULL.test(t) ? null : goOn(t, calc); if (n) { calc = n; return { text: n.say, say: n.say, intent: 'work', src: 'core', from: 'Worked out here', private: true, links: [] }; } }
    if (!D || !D.get) return null;
    const c = await D.get('can?q=' + encodeURIComponent(t) + (by === 'page' ? '&last=page' : '')).catch(() => null); if (c && !c.weak && /^(?:agreement|invoice|quote)_make$/.test(c.tool || '')) return local(t);          // an agreement, an invoice: the engine writes it here, whatever the page would say
    if (c && !c.weak && c.tool === 'yes_plan') { const r = await local(t); planned = r && /\?/.test(r.text || '') ? Date.now() : 0; return r; }          // "they said yes": the plan, and the next yes is for it
    if (!c || c.tool !== 'work_say') return null;
    const part = c.part || '', on = smart(), think = on && !(part === 'draft' && read()) && (MIND.test(part) || (thought && /^(?:yes|no)$/.test(part)));
    const own = await local(t); if (!own) return null;
    const hidden = on && (await hides(t.replace(/\bshould i work on\b/i, 'what about').replace(/\blook(?:ing)? for remote (?:work|jobs?)\b/i, 'do that').replace(/\bask (?:someone|somebody|them|a client|people) for (?:a|the) deposit\b/i, 'ask about it')));          // a private line answers here and is not in the talk that goes along either
    if (!think || own.src === 'jobs' || hidden) { thought = false; if (on && !hidden) heard(part, t, own.text); return own; }
    await wait; const me = own.me || '', bare = (x) => (me ? String(x).split(me).join('[my name]') : String(x)), kind = TEXT.test(part) ? 'text' : part === 'play' ? 'play' : 'say';
    const a = await Promise.race([Promise.resolve(mind(`${t}\n\n(${HOW[kind]} Invent no client, number, price, review or result; nothing is sent. My own first version, keep its facts: "${bare(kind === 'text' && own.copy ? own.copy : own.text).slice(0, 1800)}")`, { history: talk.map((x) => ({ ...x, text: bare(x.text) })) })).catch(() => null), new Promise((ok) => setTimeout(() => ok(null), 25e3))]);
    const say = a && a.ok && a.text ? (me ? String(a.text).split('[my name]').join(me) : String(a.text)).trim() : ''; thought = !!say; heard(part, t, say || own.text); if (!say) return own;
    const body = encodeURIComponent(say), apps = own.apps.map((x) => ({ ...x, href: x.href.replace(/([?&]body=)[^&]*/, (_, b) => b + body) }));
    return { ...own, text: kind === 'text' ? `${say}\n\nNot sent. You press send.` : say, say: kind === 'text' ? say : a.say || say, src: 'agent', from: a.from || 'Your AI, with my own facts', private: false, copy: kind === 'text' ? say : undefined, apps: kind === 'text' ? apps : [], follow: own.follow };
  }
  /** what somebody else answered: "shorter" is about that now */
  const note = (text, r) => { if (r && !/^bz_/.test(r.intent || '')) others(); if (roleOn && r && r.intent !== 'work') hangUp(); const n = goOn(text, null); if (n) calc = n; else if (r && r.from !== 'Worked out here') calc = null; if (!r || (r.intent !== 'work' && r.intent !== 'jobs')) { thought = false; talk = []; const q = flat(text), a = r && !r.private && r.text ? flat(r.text).slice(0, 600) : ''; if (q && smart()) wait = hides(q).then((h) => { if (!h) talk = [{ role: 'user', text: q }, ...(a ? [{ role: 'assistant', text: a }] : [])]; }).catch(() => {}); } by = r && r.src !== 'core' && r.intent !== 'work' && r.intent !== 'jobs' ? 'page' : 'core'; };
  watch(); return { hear, note, role, block: read, close: clear };
}
