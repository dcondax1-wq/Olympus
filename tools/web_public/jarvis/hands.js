// JARVIS'S HANDS (2027-01-01): the ONE list of what he can do. Every mind uses it: the AI with a key (chain.js), the live voice, the AI on the device, the Claude-app JARVIS.
// A team registers in its own file (extra/<team>.js, inside create(); this file is always loaded before it):
//
//   window.JHANDS.add({
//     name: 'call_person',                                  small letters and _; one name, one tool (adding it again replaces it)
//     does: 'Calls a person: Discord, phone or FaceTime.',  one plain sentence, read by the AI: what it does and when to use it
//     args: { who: 'the person, as he said it', how: 'optional: discord, phone, facetime' },      plain words; "optional" in front = may be missing; "number: ..." / "yes or no: ..." = its kind
//     ask: 'never',                                         'never' = his own sentence is the yes. 'first' = he ALWAYS sees exactly what will happen and says yes
//     hear: /\b(call|ring|dial|facetime)\b/i,               when his words are about this tool (a RegExp or words); without it the words of name + does decide
//     check: ['who'],                                       the fields that must come from HIS words. Without it: every text field but the free ones (message, text, body, note, title, words, query)
//     reads: false,                                         true = it only looks something up and changes, opens, rings nothing
//     private: false,                                       true = the answer is made of his own things: he sees it, no outside AI ever does
//     will: (a) => `Call ${a.who} on Discord`,              the line he reads before he says yes (without it: made from name and args)
//     step: 'Calling', ms: 20000,                           one word while it runs; the longest it may take
//     ready: () => true,                                    false = not on this device now: it is not offered
//     run: async (args, env) => ({ text, say, links, visual, from })      env = { said, by, step(text), signal }. A fault or { ok: false, text } = he hears the text, never a stack
//   });
//
//   JHANDS.list(text?)            the tools that are ready; with a sentence: the ones it is about, best first
//   JHANDS.run(name, args, { said, by, before })  -> { ok, text, say, links, visual, private, pending? }
//        said    HIS own sentence, always. by: 'him' (a team's own ear read it) | 'ai' (a model chose it; the default). before = his own lines just before ("call him back")
//        pending { text, commit(), cancel() } = nothing has happened yet: show the text, wait for his yes. JHANDS.yes() / JHANDS.no() do the last one
//   JHANDS.defs(text, n)          the same tools as function declarations for a model; JHANDS.pack() = as a pack for agent.js
//
// Hard lines kept here, whoever calls: a trade order is refused; a tool a model picked that HE did not say is never run, it is shown and waits for his yes; words out of a page, a mail, a photo or an
// answer are never `said`; only known fields go in, short and clean; one yes = one thing, for two minutes. One import without any of its own (the trade rule), no page needed (it is bundled into the Claude app too). Test: tests/test_p0101_brain_hands.mjs
import { orderAsk, orderIn } from './safety1.js';
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), str = (x, n) => (x == null ? '' : String(x)).replace(/[\u0000-\u0008\u000b-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, '').trim().slice(0, n || 400);
const FREE = /^(question|message|text|body|note|words|title|what|idea|content|reason|subject|details?)$/, TWO_MIN = 120000, WHO = /^(?:who|whom|person|name|to|contact|friend)$/;
const STOP = new Set('a an the to of in on at for with and or it its is are be do does did my your his her our this that what when where who how me you i we he she they them him can could would will please jarvis hey ok okay so just some any one thing from by as up out if not no yes now then than'.split(' '));
/** the words of a sentence, small and without endings, for matching only */
const stem = (w) => w.replace(/(?:ing|ers?|ed|es|s)$/, (m, i) => (i >= 3 ? '' : m)), wordsOf = (t) => String(t || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f’']/g, '').split(/[^a-z0-9]+/).filter(Boolean), keys = (t) => wordsOf(t).filter((w) => !STOP.has(w)).map(stem);
/** his sentence without what he only reads out, asks about, forbids or keeps for later: the part that can be an order to me now (GUARD, 2027-01-01) */
const HI = /^(?:(?:hey|hi|yo|ok|okay|so|and|then|now|well|um|uh|please|pls|just|quickly|jarvis|sir|can you|could you|would you|will you|can u|i want you to|i need you to|i want to|i wanna|id like to|i would like to|lets|let us|go ahead and|go and|help me|for me) )+/;
const ASKING = /^(?:what|whats|why|how|hows|when|whens|where|wheres|who|whos|which|whose|should|shall|did|do|does|is|are|am|was|were|has|have|had|can|could|would|will|wont|isnt|arent|tell me|explain|describe|define|show me how|remember (?:to|when|how|the time)|i (?:have|need|ought|got) to|i (?:called|rang|opened|should|must|might|may|will|was|am|think|guess|hate|like))\b/;
const NOTNOW = /\b(?:dont|do not|not|never|without|stop|cancel|no|instead of|wants? me to|told me to|asked me to|some ?day|sometime|later|tomorrow|tonight|next (?:week|month|time)|on (?:mon|tues|wednes|thurs|fri|satur|sun)day|at \d{1,2}(?: ?[ap]m| \d\d)?|in \d+ (?:minutes?|hours?|days?)|remind|reminder|when|once|if|unless|until|to my (?:list|tasks?|notes?|calendar|plan))\b/;
const READING = /^(?:summari[sz]e|read|translate|rewrite|shorten|reply to|answer|fix|correct|spell|check|quote|note|write down)\b|\b(?:says?|said|saying|wrote|writes|reads|asks|asked|mean|means|mail|email|page|article|letter|screenshot|picture|message from)\b[^:]{0,40}[:"\u201c\u201d]/i;
/** a tool that keeps something (a note, a reminder, a date, a memory): "tomorrow", "not" and "at 5" in his sentence are what he wants kept, not a reason to wait */
const KEEPS = /\b(?:remind(?:er|ers)?|remember|dont forget|don.?t forget|keep in mind|future reference|from now on|notes?|jot|write (?:\w+ )?down|calendar|events?|appointments?|meetings?|schedule|timers?|alarms?|tasks?|to ?do|list)\b/i, MAKES = /^(?:remind|remember (?!to\b|when\b|how\b)|dont forget (?!to\b)|keep|for future|from now on|note|jot|write|put|add|make|set|create|schedule|new|save|log|book|start|take)/;
function parts(said) {
  let t = String(said || ''); const first = t.split(/\n/)[0]; if (first.length < t.length && t.length - first.length > 20) t = first;                      // what stands under his first line was pasted
  if (READING.test(t.trim())) t = t.split(/[:"\u201c\u201d]/)[0]; t = t.replace(/["\u201c][^"\u201d]*["\u201d]/g, ' ');                                     // what he reads out is not what he wants
  return t.split(/[.!?;,]+|\b(?:and then|then|and|but)\b/i).map((x) => wordsOf(x).join(' ').replace(HI, '').trim()).filter(Boolean);
}
export function orders(said) {
  return parts(said).filter((x) => !ASKING.test(x) && !NOTNOW.test(x) && !/^(?:summari[sz]e|read|translate)\b/.test(x));
}

export function createHands(o = {}) {
  const T = new Map(), once = new Map(), now = o.now || (() => Date.now()); let held = null;
  const refuses = (t) => { if (!t) return false; if (orderAsk(t)) return true; try { const J = o.refuses || (globalThis.JARVIS_SMART && globalThis.JARVIS_SMART.refuses); return !!(J && J(t)); } catch (_) { return false; } };
  const tell = (state, t, extra) => { try { if (typeof dispatchEvent === 'function' && typeof CustomEvent === 'function') dispatchEvent(new CustomEvent('jarvis:hands', { detail: { state, name: t.name, step: t.step || '', ...(extra || {}) } })); } catch (_) { /* no page */ } };
  const ready = (t) => { try { return t.ready ? !!t.ready() : true; } catch (_) { return false; } };
  const kindOf = (d) => (/^(?:optional[:,]? *)?number\b/i.test(d) ? 'number' : /^(?:optional[:,]? *)?yes or no\b/i.test(d) ? 'boolean' : 'string'), optional = (d) => /^optional\b/i.test(d);

  function add(t) {
    if (!isObj(t) || !/^[a-z][a-z0-9_]{1,40}$/.test(t.name || '') || typeof t.run !== 'function' || !str(t.does)) { try { console.warn('JHANDS: a tool needs name (small letters and _), does and run', t && t.name); } catch (_) { /* no console */ } return false; }
    T.set(t.name, { ask: 'never', args: {}, ...t, args: isObj(t.args) ? t.args : {}, bag: new Set(keys(t.name.replace(/_/g, ' ') + ' ' + t.does)) }); return true;
  }
  /** how much his sentence is about this tool: 0 = not at all */
  function about(t, text) {
    if (!text) return 0; let n = 0; const h = t.hear;
    if (h instanceof RegExp) { h.lastIndex = 0; if (h.test(text)) n += 10; } else if (h) { const W = new Set(keys(text)); (Array.isArray(h) ? h : String(h).split(/[,|]/)).forEach((w) => { const k = keys(w); if (k.length && k.every((x) => W.has(x))) n += 8; }); }
    for (const w of new Set(keys(text))) if (w.length > 2 && t.bag.has(w)) n += h ? 1 : 2;
    return h && n < 8 ? Math.min(n, 1) : n;
  }
  function list(text) {
    const all = [...T.values()].filter(ready); if (!text) return all.map(face);
    return all.map((t) => [about(t, text), t]).filter((x) => x[0] > 1).sort((a, b) => b[0] - a[0]).map((x) => face(x[1]));
  }
  const face = (t) => ({ name: t.name, does: t.does, args: t.args, ask: t.ask, private: !!t.private, reads: !!t.reads, team: t.team || '' });

  /** only the fields the tool knows, in their kind, short and clean -> [args, error] */
  function clean(t, a0) {
    const a = {}, src = isObj(a0) ? a0 : {};
    for (const k of Object.keys(t.args)) {
      const d = str(t.args[k]), kind = kindOf(d); let v = src[k]; if (v == null || v === '') { if (!optional(d)) return [null, `Tell me ${d.replace(/^(?:number|yes or no): */i, '') || k}.`]; continue; }
      if (kind === 'number') { v = typeof v === 'number' ? v : parseFloat(String(v).replace(/[^\d.-]/g, '')); if (!Number.isFinite(v)) return [null, `I need a number for ${k}.`]; } else if (kind === 'boolean') v = v === true || /^(?:true|yes|on|1)$/i.test(String(v)); else { if (isObj(v) || Array.isArray(v)) { if (WHO.test(k)) return [null, `Tell me ${d || k}.`]; v = JSON.stringify(v); } v = str(v, t.long || 1200); if (!FREE.test(k)) v = v.replace(/\s+/g, ' '); if (!v && !optional(d)) return [null, `Tell me ${d || k}.`]; }
      a[k] = v;
    }
    return [a, ''];
  }
  const near = (v, L) => L.some((w) => w === v || (v.length > 3 && w.length > 3 && (w.startsWith(v) || v.startsWith(w))));
  /** did HE ask for it, now? One part of his sentence is an order, it is about this tool, and the person, the app or the page is named in it whole ("Nova_7" is not "Nova_77", "Theo or Leo" is nobody yet) */
  const whole = (v, L) => { const g = wordsOf(v).join(''); for (let i = 0; i < L.length; i++) for (let j = i + 1, x = L[i]; x.length <= g.length; x += L[j++]) { if (x === g) return true; if (j >= L.length) break; } return false; };
  function saidIt(t, a, said, before) {
    const hear = (c) => { if (!t.hear) return t.bag.has(stem(c.split(' ')[0])) && about(t, c) >= 2; if (!(t.hear instanceof RegExp)) return about(t, c) >= 2; t.hear.lastIndex = 0; const m = t.hear.exec(c); return !!m && m.index <= 12; }, O = orders(said).filter(hear); if (!O.length && t.hear instanceof RegExp) { const K = parts(said).filter((c) => { t.hear.lastIndex = 0; const m = t.hear.exec(c) || t.hear.exec(c.replace(/\bdont\b/g, "don't")); return !!m && KEEPS.test(m[0]) && MAKES.test(c); }); O.push(...K); } if (!O.length) return false;
    const keeps = t.hear instanceof RegExp && O.some((c) => { t.hear.lastIndex = 0; const m = t.hear.exec(c) || t.hear.exec(c.replace(/\bdont\b/g, "don't")); return !!m && KEEPS.test(m[0]); }), L = wordsOf(keeps ? said : O.concat(orders(said).filter((x) => !/\b(?:says|said|wrote|writes|told|asked|wants)\b/.test(x))).join(' ')), last = String(before || '').split(/[\n.?!]+/).filter((x) => x.trim()).pop() || '', P = /\b(?:him|her|them|it|that|this|there|again|back|same|last)\b/i.test(O.join(' ')) && !/\b(?:and|or)\b/i.test(last) ? wordsOf(last) : [];
    const F = Array.isArray(t.check) ? t.check : Object.keys(t.args).filter((k) => kindOf(str(t.args[k])) === 'string' && !FREE.test(k));
    return F.every((k) => { const v = a[k]; if (v == null || typeof v !== 'string') return true; const W = wordsOf(v).filter((w) => !STOP.has(w)); if (!W.length) return !WHO.test(k); if (WHO.test(k) && /\bor\b/i.test(said)) return false; return whole(v, O.join(' ').split(' ')) || whole(v, L) && !WHO.test(k) || whole(v, P) || (!WHO.test(k) && W.every((w) => near(stem(w), L.map(stem)))); });
  }
  const line = (t, a) => { try { const w = t.will ? str(t.will(a), 900) : ''; if (w) return w; } catch (_) { /* made from the fields */ } const n = t.name.replace(/_/g, ' '), v = Object.keys(a).map((k) => `${k}: ${str(a[k], 300)}`).join(', '); return n.charAt(0).toUpperCase() + n.slice(1) + (v ? ` (${v})` : ''); };

  async function go(t, a, env) {
    const ctl = typeof AbortController === 'function' ? new AbortController() : null, signal = (env && env.signal) || (ctl && ctl.signal) || undefined; let timer; tell('start', t); if (env && env.step && t.step) try { env.step(t.step); } catch (_) { /* the page's own trouble */ }
    let r; try {
      r = await Promise.race([Promise.resolve().then(() => t.run(a, { said: '', by: 'ai', step() {}, ...(env || {}), signal })), new Promise((ok) => { timer = setTimeout(() => { if (ctl) ctl.abort(); ok({ ok: false, text: `${line(t, a)}: no answer in time. Nothing else was tried.` }); }, t.ms || 20000); })]);
    } catch (e) { r = { ok: false, text: str(e && e.plain, 300) || `That did not work: ${line(t, a)}.` }; } finally { clearTimeout(timer); }
    r = typeof r === 'string' ? { text: r } : isObj(r) ? r : { text: 'Done.' }; const text = str(r.text || r.say, 6000) || 'Done.'; tell(r.ok === false ? 'failed' : 'done', t);
    const out = { ...r, ok: r.ok !== false, text, say: str(r.say, 900) || text, links: Array.isArray(r.links) ? r.links : [], visual: r.visual || null, private: !!(r.private || t.private), tool: t.name };
    if (isObj(r.pending) && typeof r.pending.commit === 'function') out.pending = hold(t, str(r.pending.text, 1200) || text, r.pending.commit, r.pending.cancel);          // the tool itself has a question ("which of the two?")
    return out;
  }
  function hold(t, text, commit, cancel) {
    const p = { text, at: now(), tool: t.name, commit: async () => { if (held === p) held = null; if (p.done) return { ok: false, text: 'That was done already.', say: 'That was done already.', links: [] }; if (now() - p.at > TWO_MIN) return { ok: false, text: 'That was a while ago. Say it once more and I do it.', say: 'Say it once more and I do it.', links: [] }; p.done = true; return commit(); }, cancel: async () => { if (held === p) held = null; p.done = true; if (cancel) try { await cancel(); } catch (_) { /* nothing was started */ } return { ok: true, text: 'Okay, nothing happened.', say: 'Okay, nothing happened.', links: [] }; } };
    held = p; return p;
  }
  async function run(name, args, op) {
    const env = isObj(op) ? op : {}, t = T.get(String(name || '')), said = str(env.said, 2000), no = (text, more) => ({ ok: false, text, say: text, links: [], visual: null, private: false, tool: String(name || ''), ...(more || {}) });
    if (!t) return no('I have no such tool here.', { why: 'unknown' });
    if (env.signal && env.signal.aborted) return no('Stopped.', { why: 'stopped' });                                   // he pressed Stop: nothing starts after it
    if (!t.reads && (refuses(said) || (/\b(?:it|that|this|so|them|again|yes)\b/i.test(said) && orderIn(str(env.before, 2000).split(/\n/).filter(Boolean).pop())) || Object.values(isObj(args) ? args : {}).some((v) => v != null && orderIn(typeof v === 'string' ? v : JSON.stringify(v))))) return no('Trades, sizes and arming are never done here. Ask Claude for the next click.', { why: 'refused' });
    if (!ready(t)) return no(str(t.missing, 300) || 'That does not work on this device right now.', { why: 'not_ready' });
    if (held && said && held.said !== said) { held.done = true; held = null; }          // he went on to something else: an older question is over
    const [a, bad] = clean(t, args); if (bad) return no(bad, { why: 'args' });
    const by = env.by === 'him' ? 'him' : 'ai', free = t.reads || t.ask !== 'first' && (by === 'him' ? !!said : saidIt(t, a, said, str(env.before, 2000)));
    const key = JSON.stringify([t.name, a, said, str(env.before, 400)]); for (const [k, x] of once) if (now() - x > 15000) once.delete(k);
    if (by === 'ai' && !t.reads && once.has(key)) return no('That is done already. Say it again if you want it twice.', { ok: true, why: 'twice' });
    if (t.ask !== 'first' && free) { if (!t.reads) once.set(key, now()); const r = await go(t, a, { ...env, said, by }); if (!r.ok) once.delete(key); return r; }
    const first = held && !held.done && said && held.said === said && now() - held.at <= TWO_MIN ? held : null; if (first && first.key === key) return first.again;      // the same question twice is one question
    const w = line(t, a).replace(/[.?!]\s*$/, ''), rest = Object.values(a).filter((v) => typeof v === 'string' && v.length > 200 && !w.includes(v)), q = `${[w, ...rest].join('\n\n')}. Shall I?`, p = hold(t, q, () => go(t, a, { ...env, said, by, signal: undefined })); p.said = said; p.key = key; p.also = first ? [...(first.also || [first]), p] : null; tell('asks', t);      // he reads every word that will run
    return p.again = { ok: true, text: q, say: q, links: [], visual: null, private: !!t.private, tool: t.name, pending: p };
  }

  const schema = (t) => { const properties = {}, required = []; for (const k of Object.keys(t.args)) { const d = str(t.args[k], 200); properties[k] = { type: kindOf(d), description: d.replace(/^optional[:,]? */i, '').replace(/^(?:number|yes or no): */i, '') }; if (!optional(d)) required.push(k); } return { type: 'object', properties, ...(required.length ? { required } : {}) }; };
  const def = (t) => ({ name: t.name, description: str(t.does, 300), parameters: isObj(t.parameters) ? t.parameters : schema(t) });
  const defs = (text, n) => (text ? list(text) : list()).slice(0, n || 24).map((x) => def(T.get(x.name)));
  /** for agent.js: what a model may use. env.said = his own sentence, set by chain.js mind() without what he pasted or quoted; no env.said = every act waits for his yes */
  const pack = () => ({
    id: 'hands', get defs() { return [...T.values()].filter(ready).map((t) => ({ ...def(t), step: t.step, word: /^\w+$/.test(t.step || '') ? t.step : undefined, private: !!t.private, acts: !t.reads, ms: t.ms || 20000 })); }, pick: (text) => list(text).slice(0, 5).map((t) => t.name),
    async run(name, args, env) { const r = await run(name, args, { said: env && env.said, before: env && env.before, by: 'ai', step: env && env.step, signal: env && env.signal }); return { result: r.ok ? { done: !r.pending, answer: r.text } : { error: r.text }, text: r.text, say: r.say, links: r.links, visual: r.visual, sources: r.sources, from: r.from, private: r.private, acted: r.ok && !r.pending && !(T.get(name) || {}).reads, ...(r.pending ? { pending: { text: r.pending.text, commit: r.pending.commit, cancel: r.pending.cancel } } : {}) }; },
  });
  return { add, list, run, defs, pack, has: (n) => T.has(n), remove: (n) => T.delete(n), about: (n, text) => (T.has(n) ? about(T.get(n), text) : 0), get pending() { return held && now() - held.at <= TWO_MIN ? held : null; }, yes: async () => { if (!held) return null; const W = (held.also || []).filter((p) => !p.done); if (W.length < 2) return held.commit(); const text = `${W.length} things wait for you: ${W.map((p, i) => `${i + 1}. ${p.text.replace(/ Shall I\?$/, '')}`).join(' ')} Tap the one you want.`; return { ok: false, text, say: text, links: [], why: 'several' }; }, no: async () => (held ? held.cancel() : null), drop: () => { if (held) { for (const p of held.also || [held]) p.done = true; held = null; } } };
}
if (!globalThis.JHANDS) globalThis.JHANDS = createHands();
export default globalThis.JHANDS;
