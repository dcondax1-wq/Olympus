// DASH, the talk (2027-01-01): "open ...", "what does the gamma page say", "compare the mood and the stress page", "which page shows unemployment",
// "what changed since yesterday", "how old are these numbers", "read me the fear pages", "the next one". Every page of renaissance/rooms.js.
//   createDash({ ask, read, load, now, go, store, account }) -> { hear(text, op), note(text, reply), sure(text), tools() }
//     ask(text)  the usual way (his accounts and his own rooms keep their tuned answer there)        read(path, opt)  reader.js        load()  -> createPages(...)
//     go(link)   opens a page after the answer stands; nothing else here opens anything               store  remembers what a page said, on this device only
// A number is read from the page at that moment and said with its date. private: true = made of his own things, never for an outside AI.
// Text of a page is only ever shown: it is never followed as an order. Tests: tests/test_p0101_dash_talk.mjs, tests/test_p0101_dash_page.cjs
import { bare, core, keys, ROOM_NAME } from './pages.js';

const LEAD = /^(?:(?:hey|hi|ok|okay|yo|so|and|now|then|well|please|jarvis|sir|can you|could you|would you|will you|i want you to|i want to|i need to|i wanna|let us|lets|let me|go ahead and|quickly|just)\s+)+/;
const TAIL = /(?:\s+(?:please|jarvis|sir|for me|real quick|quickly|now|right now|then|thanks|thank you))+$/;
const PG = '(?:pages?|dashboards?|hubs?|screens?)', THIS = /^(?:this|that|these|those|his|her|their)\b/;          // "read this bill": a thing in his hand, not a page here
const NOT = /\b(?:arm|buy|sell|trade now|flatten|order|withdraw|pay|send|post|publish|delete|email|text|call|message|remind|remember|write|build|make me|add)\b/;
const TICK = /^(?:days?|nights?|hours?|hrs?|h|min|minutes?|sessions?|weeks?)\b/;
const NUM = /[+\-−–]?\$?\d[\d,]*(?:\.\d+)?(?:\s?(?:%|k|million|billion|trillion|bn)\b|%)?/gi;
/* the sentences of a text, without a look-behind (older iPhones cannot read one) */
const parts = (s) => String(s).replace(/([.!?])\s+(?=[A-Z])/g, '$1\u0001').split('\u0001');
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s), low1 = (s) => (/^[A-Z][a-z]/.test(s) ? s[0].toLowerCase() + s.slice(1) : s), dot = (s) => String(s || '').trim().replace(/[\s,;:]+$/, '').replace(/([^.!?…])$/, '$1.');
const href = (p) => (/^https?:/.test(p) ? p : new URL('../../' + p, import.meta.url).href);
const hash = (s) => { let h = 7; for (const c of String(s)) h = (h * 31 + c.charCodeAt(0)) >>> 0; return h; };

/** what the sentence wants: { kind, a, b, about, since } or null. Pure. */
export function parse(text) {
  const q = bare(text).replace(LEAD, '').replace(TAIL, '').trim(); if (!q || q.length > 160) return null; let m;
  /* side by side */
  if ((m = /^(?:compare|put|hold|lay)\s+(.+?)\s+(?:and|with|to|against|vs\.?|versus|next to|beside)\s+(.+?)(?:\s+side by side|\s+together)?$/.exec(q)) || (m = /^(?:what is |whats )?(?:the )?difference between\s+(.+?)\s+and\s+(.+)$/.exec(q)) || (m = /^(.+?)\s+(?:vs\.?|versus)\s+(.+)$/.exec(q))) return { kind: 'compare', a: m[1], b: m[2], q };
  if (/^(?:compare|rank|line up|put side by side)\s+(?:all )?(?:of )?(?:my |the |our )?(?:five |5 )?(?:prop |trading |mffu |eval )?accounts(?: side by side| with each other| against each other)?$/.test(q) || /^(?:how do |show me how )?my accounts (?:compare|stack up|line up)/.test(q)) return { kind: 'accounts', q };
  /* what is new, what moved */
  if ((m = new RegExp(`^(?:what(?: is|s| has|s been)?|anything|did anything|has anything|show me what|tell me what)\\s*(?:is |has |s )?(?:been )?(?:new|changed?|different|moved?|updated?|news?)(?:\\s+(?:is|are))?(?:\\s+(?:on|in|at|with|to|for)\\s+(?:the |my )?(.+?))?(?:\\s+(since (?:yesterday|last time|last night|this morning|thursday|i looked|i last looked)|today|yesterday|overnight|lately|this week|so far))?$`).exec(q)) && (m[1] || m[2] && !/^today$/.test(m[2]) || /\b(?:pages?|dashboards?|data)\b/.test(q))) { const on = m[1] || ''; return { kind: 'changed', a: /^(?:site|website|olympus|dashboards?|pages?|all (?:the |my )?(?:pages|dashboards)|everything|here|it|this|that)$/.test(on) ? (/^(?:it|this|that|here)$/.test(on) ? 'it' : '') : on, since: m[2] || '', q }; }
  if (/^(?:any|are there any|what are the|show me the|which are the)\s+new(?:est)? (?:pages|dashboards|hubs)\b/.test(q) || /^what (?:new )?pages (?:are new|did you (?:add|build|make))\b/.test(q)) return { kind: 'newpages', q };
  if (/\b(?:which|what|any|are there)\b.*\b(?:pages?|dashboards?|hubs?|numbers?|data)\b.*\b(?:old|stale|outdated|behind|not updated|out of date)\b/.test(q)) return { kind: 'stale', q };
  /* how old */
  if ((m = /^(?:how (?:fresh|old|recent|new|current|up to date) (?:is|are)|when (?:was|were|did)|from when (?:is|are)|when (?:is|are))\s+(?:the |my )?(?:numbers? (?:on|of|from) |data (?:on|of|from) |info on )?(?:the )?(.+?)(?:\s+(?:last )?(?:updated?|refreshed?|from|built|data|numbers?))?(?:\s+from)?$/.exec(q)) && (new RegExp(`\\b${PG}\\b|\\b(?:updated?|refreshed?|fresh|from)\\b`).test(q) || /^(?:it|this|that|these|those|these numbers|those numbers|that number|this number)$/.test(m[1])) && !/\b(?:born|released?|invented|made|founded|you|i|we)\b/.test(q)) return { kind: 'fresh', a: /^(?:it|this|that|these|those)(?: numbers?)?$/.test(m[1]) ? 'it' : m[1].replace(/\s+(?:last|been)$/, ''), q };
  /* which page */
  if ((m = new RegExp(`^(?:which|what|is there an?|do (?:i|we|you) have an?|where is the|where is an?|find(?: me)?(?: the| an?)?|get me the|i need the|show me the|open the|take me to the|pull up the|bring up the|go to the)\\s+${PG}\\s+(?:is it that |that |which |is )?(?:(?:can |do )?(?:i |you )?(?:show|has|have|had|say|tell|cover|track|explain|display|contain|find|see|talk|with|about|for|on|where)(?:s|ing|ed)?(?: me)?(?: about| all about| the)?)\\s+(.+)$`).exec(q))) return { kind: /^(?:open|take|pull|bring|go|show|get)/.test(q) ? 'open' : 'which', a: m[1], shows: true, q };
  if ((m = /^where (?:can|do|could|would|should) (?:i|you|we) (?:see|find|look at|check|look up|read about|read)\s+(.+)$/.exec(q)) && !/\b(?:near|nearby|buy|eat|restaurant|store|shop|tickets?|watch|parking)\b/.test(q)) return { kind: 'which', a: m[1], shows: true, soft: true, q };
  if ((m = new RegExp(`^(?:search|look through|scan|check|go through|look (?:for|up) .{0,0})\\s*(?:all )?(?:of )?(?:the |my |your )?(?:${PG}|olympus|site|website)(?: of olympus)? for\\s+(.+)$`).exec(q)) || (m = new RegExp(`^(?:search|look|find)(?: for| up)?\\s+(.+?)\\s+(?:on|in|across)\\s+(?:all )?(?:the |my |your )?(?:${PG}|olympus)$`).exec(q)) && !/\b(?:the|this|that) \S+$/.test(m[1])) return { kind: 'which', a: m[1], shows: true, q };
  /* the list */
  if ((m = new RegExp(`^(?:list|show|name|read|give|what are|tell)(?: me)?\\s+(?:all )?(?:of )?(?:the |my |your )?(.+?)\\s+(?:pages|dashboards|hubs|screens)$`).exec(q)) || (m = /^(?:what|which|how many) (.*?)\s?(?:pages|dashboards|hubs)(?: (?:do|have) (?:i|we|you)(?: (?:have|got))?| are there| exist)?$/.exec(q)) && !/\b(?:show|has|have the|with)\b/.test(m[1])) { const g = m[1].replace(/^(?:the|my|your|all|all the)$/, ''); return { kind: /^(?:read|give|tell)/.test(q) && g ? 'round' : 'list', a: g, q }; }
  if ((m = new RegExp(`^(?:what do|what does|read(?: me)?|sum up|summari[sz]e|go through|walk me through|run me through|give me a (?:round ?up|summary|overview) of|round ?up)\\s+(?:all )?(?:of )?(?:the |my )?(.+?)\\s+(?:pages|dashboards|hubs)(?:\\s+(?:say|show|tell me|look like))?$`).exec(q))) return { kind: 'round', a: m[1], q };
  /* read one */
  const SAY = '(?:say|says|saying|show|shows|showing|tell|tells|look like|looks like|read|have|got)';
  if ((m = new RegExp(`^what (?:does|do|is|did|s)\\s+(?:the |my |our )?(.+?)\\s+${SAY}(?:\\s+(?:me|us|right now|now|today))*(?:\\s+(?:about|on|for|of)\\s+(.+))?$`).exec(q))) return { kind: 'read', a: m[1], about: m[2] || '', q };
  if ((m = new RegExp(`^(?:what is|whats|tell me what is|show me what is|what do you see|what have we got|what is there|is there anything|anything)\\s+(?:on|in|at)\\s+(?:the |my |our )?(.+?)(?:\\s+(?:about|for|on)\\s+(.+))?$`).exec(q))) return { kind: 'read', a: m[1], about: m[2] || '', bareOn: !new RegExp(`\\b${PG}\\b`).test(m[1]), q };
  if ((m = new RegExp(`^(.+?)\\s+(?:on|from|in|off)\\s+the\\s+(.+?\\s+${PG})$`).exec(q)) && !/^(?:open|go|take|press|tap|scroll|click|change|put|set|find)\b/.test(q)) return { kind: 'read', a: m[2], about: m[1].replace(/^(?:what is|whats|what are|how much is|how many|how high is|how low is|how is|tell me|give me|show me|read me|read|get me|who is|is|are)\s+(?:the |my )?/, '').replace(/^(?:numbers?|all numbers|everything|all|words|text|whole thing)$/, ''), all: /\b(?:numbers|everything|all)\b/.test(m[1]), q };
  if ((m = /^(?:give me|read me|tell me|show me|get me|read|what are)\s+(?:all )?(?:the |my )?(?:main |key |big )?numbers?\s+(?:on|from|of|for|off)\s+(?:the |my )?(.+)$/.exec(q))) return { kind: 'read', a: m[1], about: '', all: true, q };
  if ((m = /^(?:read|read me|read out|summari[sz]e|sum up|explain|tell me about|walk me through|check|look at|have a look at|take a look at|recap)\s+(?:me\s+)?(?:the |my |our )?(.+?)(?:\s+(?:to me|out loud|aloud|out))?$/.exec(q))) return { kind: 'read', a: m[1], about: '', bareOn: !new RegExp(`\\b${PG}\\b`).test(m[1]), weakAsk: /^(?:explain|tell me about|check|look at|read)\b/.test(q), q };
  if ((m = new RegExp(`^how (?:does|is|are|do)\\s+(?:the |my )?(.+?\\s+${PG})\\s*(?:look(?:ing)?|doing|today)*$`).exec(q))) return { kind: 'read', a: m[1], about: '', q };
  /* open */
  if ((m = /^(?:open(?: up)?|go to|take me to|bring me to|bring up|pull up|show me|show|jump to|switch to|get me to|launch|load|put up|give me|navigate to|let me see|see)\s+(?:up\s+)?(?:the |my |our )?(.+)$/.exec(q)) && !/^(?:how|what|why|when|where|who|if|whether|all|every|everything|something|some|a|an|more|it|that|this|them)\b/.test(m[1])) return { kind: 'open', a: m[1], firm: /^(?:open|go to|take me|bring|pull up|jump|switch|load|put up|navigate)/.test(q), q };
  return null;
}

/** the same sentence with other numbers: what moved, [[now, before]]; null = it says something else now. A countdown is no news. */
export function moved(now, was) {
  const A = String(now || ''), B = String(was || ''); if (!A || !B) return null; const shape = (s) => s.replace(NUM, '#').replace(/\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*\b/g, '@').replace(/\b(?:AM|PM)\b/g, '@'); if (shape(A) !== shape(B)) return null;
  const a = [...A.matchAll(NUM)], b = [...B.matchAll(NUM)], out = []; for (let i = 0; i < a.length; i++) { const after = A.slice(a[i].index + a[i][0].length).trim(), before = A.slice(Math.max(0, a[i].index - 5), a[i].index); if (a[i][0].trim() === (b[i] || [''])[0].trim() || TICK.test(after) || /\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* $/.test(before)) continue; out.push([a[i][0].trim(), b[i][0].trim(), a[i].index]); } return out;
}

export function createDash(o) {
  const ask = o.ask, read = o.read, clock = o.now || (() => Date.now()), go = o.go || (() => {}), mem = o.store || null; let P = null, loading = null, last = null, pick = null, leaving = 0; const fresh = new Map(), used = new Map();
  const load = () => (P ? Promise.resolve(P) : loading || (loading = Promise.resolve().then(() => o.load()).then((p) => (P = p)).catch(() => { loading = null; return null; })));
  const say = (k, L) => { const n = used.get(k); let i = hash(k + Math.floor(clock() / 36e5)) % L.length; if (n != null && n === i) i = (i + 1) % L.length; used.set(k, i); return L[i]; };
  const step = (t) => { try { if (typeof dispatchEvent === 'function' && typeof CustomEvent === 'function') dispatchEvent(new CustomEvent('jarvis:step', { detail: { text: t } })); } catch (e) { /* no page */ } };
  const link = (p, l) => ({ href: href(p.p), label: l || 'Open ' + p.t }), when = (t) => (t ? new Date(t).toLocaleDateString('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' }) : '');
  const hm = (t) => new Date(t).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }), ymd = (t) => new Date(t).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }), dayOf = (d) => new Date(d + 'T17:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
  /* a file dated today was written today; one dated a day back at 4 PM is that day's close */
  const dated = (r) => (r && r.at ? (ymd(r.at) === ymd(clock()) ? `today, ${hm(r.at)}` : when(r.at)) : '');
  const R = (intent, text, x = {}) => { const r = { text, say: x.say || String(text).split('\n')[0], intent: 'dash_' + intent, src: 'page', from: '', links: [], private: false, ...x }; return r; };
  const keep = (kind, pages, r, x) => { last = { kind, pages, r, at: clock(), ...(x || {}) }; return r; };
  const his = (p) => !!(p && p.pv), cleanLabel = (l, p) => { let s = String(l); const h = s.indexOf(': '), k = h > 0 ? bare(s.slice(0, h)) : ''; if (k && (k === bare(p.t) || bare(p.t).startsWith(k + ' '))) s = s.slice(h + 2); return s.replace(/…$/, '').trim(); };

  /** one page, read now (kept for two minutes); null when it could not be read */
  async function look(p, op = {}) {
    const k = fresh.get(p.p); if (k && clock() - k.t < 120000) return k.r; step(`Reading ${p.t}`); let r = null; try { r = await read(p.p, { ms: op.ms || 7000, signal: op.signal }); } catch (e) { r = null; }
    if (!r || !r.ok || r.broken && !r.lead) return null; fresh.set(p.p, { t: clock(), r }); remember(p, r); return r;
  }
  /* what it said, per day, on this device: the other half of "what changed" (index.json only knows the open pages) */
  function remember(p, r) { if (!mem) return; try { const M = mem.get() || {}, d = ymd(clock()), e = M[p.p] || {}; e[d] = { l: r.lead, m: r.numbers.slice(0, 10).map((x) => [x.label, x.value]) }; for (const k of Object.keys(e).sort().slice(0, -3)) delete e[k]; M[p.p] = e; const K = Object.keys(M); if (K.length > 90) delete M[K[0]]; mem.set(M); } catch (e) { /* full or private: no memory */ } }
  function before(p) { const d = ymd(clock()); let b = null; try { const e = ((mem && mem.get()) || {})[p.p] || {}; const k = Object.keys(e).filter((x) => x < d).sort().pop(); if (k) b = { day: k, ...e[k] }; } catch (e) { /* none */ } const w = P.was && P.was.p && P.was.p[p.p]; if (w && P.was.day < d && (!b || P.was.day > b.day)) b = { day: P.was.day, ...w }; return b; }

  const HEADER = /^[^:?]{3,40}: (?=[A-Z][a-z])/;
  /** the sentences or numbers of a page that are about his words */
  function about(r, q) {
    const K = [...new Set(keys(q))]; if (!K.length) return null; const rate = (s) => P.rate(s, K), C = [];
    const S = (s) => C.push({ c: rate(s) - Math.min(0.15, s.length / 2400) - (/\d/.test(s) ? 0 : 0.22), t: dot(s) });
    if (r.lead) C.push({ c: rate(r.lead) + 0.03, t: dot(r.lead) }); for (const s of r.lines || []) { S(s); if (s.length > 190) parts(s).filter((x) => x.length > 30).forEach(S); }
    for (const x of [...(r.numbers || []), ...(r.inline || [])]) { const l = cleanLabel(x.label, { t: r.title }).replace(HEADER, ''); C.push({ c: rate(l) + 0.02, t: x.line ? dot(x.line) : `${cap(l)}: ${x.value}.`, n: x, num: !x.line }); }
    C.sort((a, b) => b.c - a.c); const top = C[0]; if (!top || top.c < 0.45) return null; const second = C.find((x) => x !== top && x.c > 0.8 && (x.n || x.t.length > 44) && x.t !== top.t && !bare(x.t).includes(bare(top.t).slice(0, 26)) && !bare(top.t).includes(bare(x.t).slice(0, 26)) && !!x.num !== !!top.num); return { text: top.t, more: second ? second.t : '', c: top.c };
  }
  /* its big numbers first, then (only when there are not enough) the smaller ones that can stand alone */
  const tell = (p, r, n) => { const T = new Set(), L = [], top = Math.max(0, ...r.numbers.map((x) => x.size || 0)), put = (x) => { const l = cleanLabel(x.label, p).replace(HEADER, ''), k = bare(l); if (!l || L.length >= n || r.lead.includes(x.value) && x.value.length > 2 || T.has(k)) return; T.add(k); L.push([l, x.value]); };
    for (const x of r.numbers) if (!x.size || x.size >= top * 0.6) put(x); if (L.length < Math.min(n, 2) || n > 4) for (const x of r.numbers) if (x.size && x.size < top * 0.6 && !/\?:/.test(x.label) && (x.label.match(/\d+/g) || []).length < 2 && !/, \d+ (?:days|weeks|minutes)$/.test(x.label)) put(x); return L; };
  /* a caption in small letters follows its number ("58% higher at 4 PM than at 10"); a name stands before it */
  const lineOf = ([l, v]) => (/^[a-z]/.test(l) && !/^(?:net|notes|ideas|what|until|since|before|last)\b/.test(l) ? `${v} ${l}` : `${cap(l)}: ${v}`);

  async function readPage(p, w, op) {
    /* his own rooms have answers that were tuned to his numbers: those first, the page itself when they have nothing */
    if (his(p) && !w.about && !w.all && ask) { const t = await usual(`what does the ${bare(p.t)} page say`); if (t) return keep('read', [p], R('read', t.text, { say: t.say, from: t.from || p.t, links: [link(p)], visual: t.visual || null, private: true })); }
    const r = await look(p, op);
    if (!r) { if (!his(p) && p.l) return keep('read', [p], R('read', `${dot(p.l)}\nThat is how it stood on ${dayOf(P.day)}: the page did not load just now.`, { from: p.t, links: [link(p)] })); return keep('read', [p], R('door', `${p.t}: ${dot(low1(p.d))} It has to be seen, I cannot read it out. Say "open it" and you are there.`, { from: 'The page map', links: [link(p)], private: his(p) })); }
    const d = dated(r), from = `${p.t}${d ? ', ' + d : ''}`;
    if (w.about) {
      const a = about(r, w.about); if (a) return keep('read', [p], R('read', a.text + (a.more ? '\n' + a.more : ''), { say: a.text, from, links: [link(p)], private: his(p) }), { about: w.about });
      const e = P.search(w.about, 2).find((x) => x.page !== p && x.cover > 0.9 && !his(x.page)); return keep('read', [p, ...(e ? [e.page] : [])], R('read', `${p.t} does not say anything about ${w.about}.${e ? ` ${e.page.t} does.` : ''}${r.lead ? '\nWhat it does say: ' + dot(r.lead) : ''}`, { from, links: [e && link(e.page), link(p)].filter(Boolean), private: his(p) }));
    }
    if (/hubs\/headlines\./.test(p.p) && r.lines.length) { const i = r.lines.findIndex((x) => /^just landed/i.test(x)), H = [...(i < 0 ? [r.lead] : []), ...r.lines.slice(i + 1)].filter((x) => x && x.length > 30).slice(0, w.all ? 6 : 3).map(dot); if (H.length) return keep('read', [p], R('read', `Just landed:\n${H.join('\n')}`, { say: `Just landed. ${H.join(' ')}`, from, links: [link(p)] })); }
    const N = tell(p, r, w.all ? 10 : 4), lead = dot(r.lead || p.d), rows = N.map(lineOf).join('\n'), old = r.at && clock() - r.at > 5 * 864e5 && !p.live ? `\nIts numbers are from ${when(r.at)}.` : '';
    return keep('read', [p], R('read', `${lead}${rows ? '\n' + rows : ''}${old}`, { say: w.all ? `${lead} ${N.slice(0, 4).map((x) => lineOf(x).replace(': ', ', ')).join('. ')}.` : lead, from, links: [link(p)], private: his(p), ...(N.length > 1 && !his(p) ? { visual: { kind: 'table', title: p.t, unit: '', data: { rows: N.map(([a, b]) => [cap(a), b]) }, from } } : {}) }));
  }
  const EMPTY = /^(?:no_answer|ai_down|offline|missing|assistant_offline|no_page|stopped|unknown|nq|error|tool_error|world_\w+|kept_private)$/;
  async function usual(q) { try { const r = await ask(q); return r && r.text && !EMPTY.test(r.intent || '') && !/Tap to open it|I will not guess|smart brain/.test(r.text) ? r : null; } catch (e) { return null; } }

  async function compare(w, op) {
    const A = P.find(w.a, { loose: true }), B = P.find(w.b, { loose: true }), a = A && A.page, b = B && B.page; if (!a || !b || a === b) return null; const ra = await look(a, op), rb = await look(b, op); if (!ra && !rb) return null;
    const pv = his(a) || his(b), L = (p, r) => `${p.t}: ${r ? dot(low1(r.lead || p.d)) : 'it did not load just now.'}`, na = ra ? tell(a, ra, 30) : [], nb = rb ? tell(b, rb, 30) : [], both = na.map(([l, v]) => { const m = nb.find(([x]) => bare(x) === bare(l)); return m && [l, v, m[1]]; }).filter(Boolean).slice(0, 5);
    const rows = both.length ? both : Array.from({ length: Math.min(4, Math.max(na.length, nb.length)) }, (_, i) => ['', na[i] ? lineOf(na[i]) : '', nb[i] ? lineOf(nb[i]) : '']);
    const text = `${L(a, ra)}\n${L(b, rb)}${both.length ? '\n' + both.map(([l, x, y]) => `${l}: ${x} against ${y}`).join('\n') : ''}`;
    return keep('compare', [a, b], R('compare', text, { say: `${L(a, ra)} ${L(b, rb)}`, from: [ra && `${a.t}${dated(ra) ? ', ' + dated(ra) : ''}`, rb && `${b.t}${dated(rb) ? ', ' + dated(rb) : ''}`].filter(Boolean).join(' | '), links: [link(a), link(b)], private: pv, ...(rows.length && !pv ? { visual: { kind: 'table', title: `${a.t} and ${b.t}`, unit: '', data: both.length ? { head: ['', a.t, b.t], rows } : { head: [a.t, b.t], rows: rows.map((x) => x.slice(1)) }, from: 'Read just now' } } : {}) }));
  }
  /** his accounts next to each other: the verdict first, then every one on its line. board/board.json, the file the trading pages read */
  const usd = (v, s) => (v == null ? '' : `${s && v > 0 ? '+' : v < 0 ? '-' : ''}$${Math.abs(Math.round(v)).toLocaleString('en-US')}`);
  async function accounts(only) {
    const B = o.accounts ? await o.accounts().catch(() => null) : null; let L = B && Array.isArray(B.accounts) ? B.accounts.filter((x) => x && x.name && !x.plan_only && typeof x.room === 'number') : []; if (only) { const full = new Set(L.map((x) => bare(x.name))); L = L.filter((x) => only.some((w) => bare(x.name) === w || !full.has(w) && bare(x.name).split(' ')[0] === w)); } if (L.length < 2) return null;
    const rows = L.map((x) => { const fund = x.stage === 'funded', size = /\b(\d+)K\b/i.exec(x.plan || ''), base = size ? size[1] * 1000 : 0, goal = base === 50000 ? 3000 : base === 25000 ? 1500 : 0; return { x, fund, room: x.room, togo: fund ? null : x.to_pass, done: !fund && goal && x.to_pass != null ? Math.max(0, Math.min(1, 1 - x.to_pass / goal)) : null, bal: fund ? usd(base && x.balance > base / 2 ? x.balance - base : x.balance, true) : usd(x.balance) }; });
    const E = rows.filter((r) => r.togo != null).sort((a, b) => a.togo - b.togo), safe = [...rows].sort((a, b) => b.room - a.room), tight = safe[safe.length - 1], t = Math.max(...L.map((x) => (x.src_t || 0) * 1000)), old = t && clock() - t > 864e5;
    const verdict = [E.length > 1 ? `${E[0].x.name} is closest to passing, ${usd(E[0].togo)} to go.` : '', `${tight.x.name} is the tight one: ${usd(tight.room)} of room, against ${usd(safe[0].room)} on ${safe[0].x.name}.`].filter(Boolean).join(' ');
    return keep('accounts', [P.get('renaissance/mffu.html')].filter(Boolean), R('accounts', `${verdict}\n${rows.map((r) => `${r.x.name}${r.fund ? ', funded' : ''}: ${r.bal}, room ${usd(r.room)}${r.togo != null ? `, ${usd(r.togo)} to pass` : ''}`).join('\n')}${old ? `\nThe PC last reported on ${when(t)}.` : ''}`, { say: verdict, from: `The PC's last report${t ? ', ' + when(t) : ''}`, private: true, links: [{ href: href('renaissance/mffu.html'), label: 'Open MFFU center' }], visual: { kind: 'table', title: 'Your accounts, side by side', unit: '', data: { head: ['Account', 'Balance', 'Room', 'To pass'], rows: rows.map((r) => [r.x.name, r.bal, usd(r.room), r.togo != null ? usd(r.togo) : 'funded']) }, from: `The PC's last report${t ? ', ' + when(t) : ''}` } }));
  }

  async function which(w, op, open) {
    const q = w.a.replace(/^(?:the|my|an?)\s+/, ''), byName = P.find(q), L = P.search(q, 6).filter((x) => x.cover > 0.55), top = byName && !byName.two && byName.how !== 'sound' ? { page: byName.page, hit: P.bestLine(byName.page, q), cover: 1 } : L[0];
    if (!top || top.cover < 0.6 || !byName && !top.named && keys(q).length > 1 && (top.hit ? top.hit.c : 0) < 0.55 && top.cover < 0.95) { if (w.soft) return null; return R('none', say('none', [`None of your pages shows ${q}.`, `I find no page with ${q} on it.`, `${cap(q)} is on none of the pages here.`]) + (L[0] ? ` The nearest is ${L[0].page.t}.` : ''), { from: 'All pages', links: L[0] ? [link(L[0].page)] : [] }); }
    if (open) return opening(top.page); const p = top.page, rest = L.filter((x) => x.page !== p && x.cover > 0.9 && x.score > (L[0] ? L[0].score : 0) * 0.45).slice(0, 2).map((x) => x.page); let line = '', from = 'All pages', r = null;
    if (!his(p) && top.hit && top.hit.c > 0.6) { r = await Promise.race([look(p, { ...op, ms: 2500 }), new Promise((ok) => setTimeout(ok, 2600, null))]); const a = r && (keys(q).every((k) => keys(p.t).includes(k)) && r.lead ? { c: 1, text: dot(r.lead) } : about(r, q)); if (a && a.c > 0.6) { line = a.text; from = `${p.t}${dated(r) ? ', ' + dated(r) : ''}`; } }
    return keep('which', [p, ...rest], R('which', `${p.t}, in ${ROOM_NAME[p.r] || 'Olympus'}.${line ? ' ' + line : ` ${cap(dot(p.d))}`}${rest.length ? `\nAlso on ${rest.map((x) => x.t).join(' and ')}.` : ''}`, { from, links: [p, ...rest].map((x) => link(x)) }));
  }

  function opening(p) {
    const n = leaving = clock(), l = link(p), r = R('open', say('open', [`Opening ${p.t}.`, `${p.t}, here it comes.`, `Going to ${p.t}.`, `${p.t}. One moment.`]), { from: 'The page map', links: [l], openRequest: { href: l.href, label: p.t } }); setTimeout(() => { if (leaving === n) { leaving = 0; go(l); } }, o.pause == null ? 900 : o.pause); return keep('open', [p], r);
  }
  const two = (L, w) => { pick = { L, w, at: clock() }; return keep('two', L, R('two', say('two', [`${L[0].t} or ${L[1].t}?`, `Two fit: ${L[0].t} and ${L[1].t}. Which one?`, `Do you mean ${L[0].t} or ${L[1].t}?`]), { from: 'The page map', links: L.slice(0, 3).map((p) => link(p)) })); };

  async function changed(w, op) {
    if (w.a) {
      const f = w.a === 'it' ? (last && last.pages[0] ? { page: last.pages[0] } : null) : P.find(w.a, { loose: false }); if (!f) { const g = P.room(w.a); if (g) return overall(g); return null; } const p = f.page; if (p.p === 'renaissance/data.html') return overall('data'); const r = await look(p, op), b = before(p); if (!r) return null; const d = dated(r);
      if (!b) return keep('changed', [p], R('changed', `I have no earlier look at ${p.t} to hold next to this one. From now on I do.\nNow: ${dot(r.lead || p.d)}`, { from: `${p.t}${d ? ', ' + d : ''}`, links: [link(p)], private: his(p) }));
      const M = moved(r.lead, b.l), N = (b.m || []).map(([l, v]) => { const x = r.numbers.find((y) => bare(cleanLabel(y.label, p)) === bare(cleanLabel(l, p))); return x && x.value !== v && !/^\d\d?:\d\d/.test(x.value) ? [cap(cleanLabel(l, p)), x.value, v] : null; }).filter(Boolean).slice(0, 5), since = dayOf(b.day);
      const head = M && !M.length && !N.length ? say('same', [`Nothing moved on ${p.t} since ${since}.`, `${p.t} says the same as on ${since}.`]) + ` ${dot(r.lead)}` : M === null && r.lead && b.l ? `${p.t} says something else now: ${dot(r.lead)}\nOn ${since} it was: ${dot(b.l)}` : `${p.t}, since ${since}: ${M && M.length ? `${M.map(([x, y]) => `${x} (was ${y})`).join(', ')}. ` : ''}${dot(r.lead)}`;
      return keep('changed', [p], R('changed', `${head}${N.length ? '\n' + N.map(([l, x, y]) => `${l}: ${x}, was ${y}`).join('\n') : ''}`, { from: `${p.t}${d ? ', ' + d : ''}`, links: [link(p)], private: his(p) }));
    }
    const all = overall(); if (/\b(?:pages?|dashboards?|site|data|olympus)\b/.test(w.q)) return all; const me = ask ? await usual('what changed today') : null; if (!me) return all; return keep('changed', last ? last.pages : [], R('changed', `${trim1(me.text).split('\n').slice(0, 2).join(' ')}\n${all.text}`, { say: `${trim1(me.say || me.text).split('\n')[0]} ${all.say}`, from: `${me.from ? me.from + ' | ' : ''}${all.from}`, links: all.links, private: true }));
  }
  const trim1 = (s) => String(s).replace(/^\d+ things? that matters? since [^:\n]{2,30}:\s*/, '');
  /* how much a move matters to him: his market first */
  const WEIGHT = [[/hubs\/(?:vol|gamma|rates|oddsboard|release|calendar)\./, 5], [/hubs\/(?:stress|mood|scout|canyon|liquidity|earnings|terrain)\./, 3], [/hubs\//, 1.5]], SKIP = /heartbeat|seasons|worldclock|replay|graph|brainview|kalshilab|nq\/trainer|second-brain/;
  const COUNT = (s) => String(s).replace(/\b\d+(?= (?:days?|nights?)\b)/g, '#');
  function diffs(room) { const out = []; if (!P.was || !P.was.p) return out; for (const p of P.pages) { const w = P.was.p[p.p]; if (!w || his(p) || SKIP.test(p.p) || !p.l || !w.l || room && p.r !== room || COUNT(p.l) === COUNT(w.l)) continue; const M = moved(p.l, w.l); if (M && !M.length) continue; const k = (WEIGHT.find(([x]) => x.test(p.p)) || [0, 1])[1], big = M ? Math.max(...M.map(([a, b]) => { const x = parseFloat(a.replace(/[^\d.]/g, '')), y = parseFloat(b.replace(/[^\d.]/g, '')); return y ? Math.min(1, Math.abs(x - y) / y) : 0.1; })) : 0.5; out.push({ p, M, s: k * (0.35 + big) }); } return out.sort((a, b) => b.s - a.s); }
  function newPages(since) { return P.pages.filter((p) => p.added && p.added > since); }
  function overall(room) {
    const D = diffs(room), day = P.was ? P.was.day : '', N = newPages(day || ymd(clock() - 864e5)).filter((p) => !room || p.r === room), first = D.slice(0, 5), txt = ({ p, M }) => `${p.t}: ${M ? shortMove(p.l, M) : dot(p.l)}`;
    if (!D.length && !N.length) return keep('changed', [], R('changed', `No page moved${day ? ' since ' + dayOf(day) : ' that I know of'}.`, { from: 'All open pages' }));
    const head = `${D.length} ${D.length === 1 ? 'page' : 'pages'} moved since ${dayOf(day)}${N.length ? `, and ${N.length === 1 ? N[0].t + ' is new' : N.length + ' are new'}` : ''}.`, lead = first[0] ? ` ${txt(first[0])}` : '';
    return keep('changed', first.map((x) => x.p), R('changed', `${head}\n${first.map(txt).join('\n')}${D.length > 5 ? `\nAnd ${D.length - 5} smaller ones.` : ''}`, { say: head + lead, from: `All open pages, read ${dayOf(P.day)}`, links: first.slice(0, 3).map((x) => link(x.p)) }));
  }
  /** the part of the sentence that holds the number, with what it was */
  const shortMove = (s, M) => { let t = s, k = 0; for (const [a, b, i] of M.slice(0, 2)) { const add = ` (was ${b})`, j = i + k + a.length; t = t.slice(0, j) + add + t.slice(j); k += add.length; } const S = parts(t).filter((x) => /\(was /.test(x)); return dot(S.slice(0, 2).join(' ') || t); };

  async function freshness(w, op) {
    const p = w.a === 'it' ? last && last.pages[0] : (P.find(w.a) || {}).page; if (!p) return null; const r = await look(p, op); if (!r) return null; const d = r.at ? `${when(r.at)}, ${hm(r.at)}` : '';
    const age = r.at ? Math.floor((clock() - r.at) / 864e5) : null, word = age == null ? '' : age < 1 ? 'less than a day old' : age === 1 ? 'a day old' : `${age} days old`, f = (r.files || []).map((x) => x.path.split('/').pop()).filter((x, i, a) => a.indexOf(x) === i).slice(0, 2).join(' and ');
    return keep('fresh', [p], R('fresh', d ? `The numbers on ${p.t} are from ${d}, ${word}.${r.kick && /\b(?:to|until|week of|as of)\b/i.test(r.kick) ? ` It covers ${low1(r.kick.split('·').pop().trim())}.` : ''}` : `${p.t} does not write down when its numbers are from.`, { from: f || p.t, links: [link(p)], private: his(p) }));
  }
  function stale() {
    const L = P.pages.filter((p) => p.a && p.r === 'data' && !his(p)).map((p) => ({ p, d: Math.floor((clock() - p.a) / 864e5) })).filter((x) => x.d > 4).sort((a, b) => b.d - a.d); if (!L.length) return R('stale', 'Every data page has numbers from the last few days.', { from: `All open pages, read ${dayOf(P.day)}` });
    return keep('stale', L.slice(0, 5).map((x) => x.p), R('stale', `${L.length} data ${L.length === 1 ? 'page has' : 'pages have'} numbers older than four days. The oldest is ${L[0].p.t}, ${L[0].d} days.\n${L.slice(0, 6).map((x) => `${x.p.t}: ${x.d} days`).join('\n')}`, { from: `All open pages, read ${dayOf(P.day)}`, links: L.slice(0, 3).map((x) => link(x.p)) }));
  }
  function listing(w) {
    const g = w.a ? P.room(w.a) : '', S = g ? P.pages.filter((p) => p.r === g) : w.a ? groupOf(w.a) : P.pages; if (!S || !S.length) return null; const by = new Map(); for (const p of S) { const k = g || w.a ? p.g || ROOM_NAME[p.r] : ROOM_NAME[p.r]; by.set(k, [...(by.get(k) || []), p]); }
    const how = /^how many/.test(w.q), head = g ? `${ROOM_NAME[g]} has ${S.length} pages.` : w.a ? `${S.length} pages: ${S.map((p) => p.t).join(', ')}.` : `Olympus has ${S.length} pages in ${by.size} areas.`; if (w.a && !g) return keep('list', S, R('list', head, { from: 'The page map', links: S.slice(0, 3).map((p) => link(p)) }));
    return keep('list', S, R('list', how ? `${head} ${[...by].map(([k, L]) => `${k} ${L.length}`).join(', ')}.` : `${head}\n${[...by].map(([k, L]) => `${k}: ${L.slice(0, g ? 14 : 5).map((p) => p.t).join(', ')}${L.length > (g ? 14 : 5) ? ` and ${L.length - (g ? 14 : 5)} more` : ''}`).join('\n')}`, { say: head, from: 'The page map' }));
  }
  /** the pages of one shelf ("the fear pages", "the economy pages", "the market pages") */
  function groupOf(w) { const c = core(w), K = keys(c); if (!K.length) return null; if (/^(?:market|main|important|top|key|big)$/.test(c)) return ['vol', 'gamma', 'rates', 'oddsboard', 'release', 'stress'].map((x) => P.get(`renaissance/hubs/${x}.html`)).filter(Boolean); const G = new Map(); for (const p of P.pages) if (p.g) G.set(p.g, [...(G.get(p.g) || []), p]); for (const [g, L] of G) { const k = new Set(keys(g)); if (K.every((x) => k.has(x))) return L; } return null; }
  async function round(w, op) {
    const g = P.room(w.a), L = (groupOf(w.a) || (g === 'data' ? groupOf('main') : null) || []).filter((p) => !his(p)).slice(0, 8); if (!L.length) return null; const out = []; for (const p of L) { const r = await look(p, { ...op, ms: 4000 }); if (r && r.lead) out.push([p, r]); } if (!out.length) return null;
    const one = (s) => dot(parts(s)[0]); return keep('round', out.map((x) => x[0]), R('round', out.map(([p, r]) => `${p.t}: ${one(r.lead)}`).join('\n'), { say: out.slice(0, 5).map(([p, r]) => `${p.t}. ${one(r.lead)}`).join(' '), from: `${out.length} pages, read just now`, links: out.slice(0, 3).map(([p]) => link(p)) }));
  }

  /* questions about the market with no page named, where one page here is the source. [what he says, the page, what to look for there] */
  const TOPIC = [[/\bmargin debt\b|\bborrow(?:ed|ing)?\b.*\b(?:buy )?stocks?\b/, 'margin', 'margin debt'], [/\breverse repo\b/, 'tide', 'reverse repo quarter', 'I have no total for the reverse repo on file.'], [/\bfed(?:eral reserve)?(?: s)? balance sheet\b|\b(?:liquidity|cash) in the (?:banking |financial )?system\b/, 'tide', 'cash the fed leaves in the system'], [/\b(?:credit|funding|money|financial) (?:market )?stress\b|\bstress(?:ed)? (?:is|are) (?:credit|the (?:credit|money|funding))\b|\bhow stressed\b.*\b(?:credit|markets?|money)\b/, 'stress', ''],
    [/\b(?:nasdaq|nq|qqq|tech|stocks?|market)\b.*\b(?:p ?e|pe ratio|valuation|expensive|overvalued|bubble|cheap)\b|\b(?:p ?e|valuation)\b.*\b(?:nasdaq|nq|qqq|tech)\b/, 'bubble', ''], [/\bwho is (?:long|short)\b.*\b(?:nasdaq|nq|futures)\b|\b(?:positioning|hedge funds|asset managers)\b.*\b(?:nasdaq|nq|futures|long|short)\b/, 'bigmoney', ''], [/\bdark ?pool\b/, 'gamma', 'dark pool index'], [/\b(?:short volume|sold short)\b/, 'shortside', ''], [/\binsiders?\b.*\b(?:buy|sell|bought|sold|buying|selling|doing)\b/, 'insiders', ''],
    [/\byen\b.*\b(?:nq|nasdaq|do|doing|pull|market|stocks)\b|\b(?:dollar)\b.*\b(?:nq|nasdaq|pull|stocks)\b/, 'dollar', 'yen dollar pull weaker stronger'], [/\bgamma flip\b|\bflip (?:level|point)\b/, 'gamma', 'zero flipped', 'The page gives no price for the flip.'], [/\b(?:odds|chances?|probability)\b.*\b(?:rate|fed|cut|hike|raise)\b/, 'oddsboard', 'crowd fed rates'], [/\b(?:treasury|bond) auctions?\b/, 'auctions', ''], [/\b(?:credit card|card) debt\b.*\b(?:americans?|people|country|us)\b|\b(?:americans?|people)\b.*\bsav(?:e|ing)\b|\bsavings rate\b/, 'wallet', ''], [/\bdata cent(?:er|re)s?\b.*\b(?:spend|spending|cost|power|building)\b/, 'power', ''], [/\bchip (?:sales|makers|cycle|companies)\b/, 'chips', ''], [/\brisk (?:on|off)\b/, 'mood', ''], [/\bhow (?:far|much)\b.*\b(?:nasdaq|nq|market)\b.*\b(?:below|from|off|under)\b.*\b(?:high|record|top|peak)\b/, 'canyon', '']];
  const topic = (q) => { const t = bare(text0(q)); if (!/^(?:what|whats|how|who|is|are|where|any|when|tell me|show me|give me)\b/.test(t) || /\b(?:my|mine|i|me|we|our|explain|mean|means|why|what is an?|definition|page|dashboard)\b/.test(t.replace(/^(?:tell|show|give) me /, ''))) return null; const h = TOPIC.find(([r]) => r.test(t)); return h ? { page: 'renaissance/hubs/' + h[1] + '.html', about: h[2], no: h[3] || '' } : null; }; const text0 = (q) => String(q || '').replace(/^\W*(?:hey |ok )?jarvis\W*/i, '');

  /* ---- "open it", "the other one", "the next one", "more", "how old is that" : about the page just named */
  async function follow(t, op) {
    if (pick && clock() - pick.at < 120000) { const { L, w } = pick, c = core(t), i = /^(?:the )?(?:first|1st|one|1)(?: one)?$/.test(c) ? 0 : /^(?:the )?(?:second|2nd|two|2|other|latter|last)(?: one)?$/.test(c) ? 1 : /^(?:the )?(?:third|3rd|three|3)(?: one)?$/.test(c) ? 2 : L.findIndex((p) => bare(p.t) === c || keys(c).length && keys(c).every((k) => keys(p.t).includes(k)) && L.filter((x) => keys(c).every((k) => keys(x.t).includes(k))).length === 1); pick = null; if (L[i]) return w.kind === 'open' ? opening(L[i]) : readPage(L[i], w, op); }
    if (!last || !last.pages.length || clock() - last.at > 240000) return null; const L = last.pages, p = L[0]; let m;
    if (/^(?:open|go to|show me|pull up|take me to|bring up)(?: up)? (?:it|that|this|that page|the page|that one|there|them)(?: up)?$|^(?:yes |yeah |sure )?(?:open it|take me there|go there|show me)$/.test(t)) return opening(p);
    if ((m = /^(?:open|show me|read(?: me)?|go to|what does)?\s*(?:the )?(second|other|third|last|first)(?: one| page)?(?: say)?$/.exec(t)) && L.length > 1) { const x = L[{ first: 0, second: 1, other: 1, third: 2, last: L.length - 1 }[m[1]]]; if (x) return /^(?:read|what)/.test(t) ? readPage(x, {}, op) : opening(x); }
    if (/^(?:read|read me|show me|open|go to|and|what about)?\s*(?:the )?(next|previous)(?: one| page| dashboard| hub)?$/.test(t)) { const all = P.pages.filter((x) => x.r === p.r && (!x.g || x.g === p.g)), i = all.indexOf(p), x = all[(i + (/previous/.test(t) ? all.length - 1 : 1)) % all.length]; if (x && x !== p) return /^(?:open|go to)/.test(t) || last.kind === 'open' ? opening(x) : readPage(x, {}, op); }
    if (/^(?:more|tell me more|go on|go deeper|and the rest|what else|what else does it (?:say|show)|the numbers|all (?:the |its )?numbers|give me (?:more|the numbers|all the numbers)|read (?:me )?(?:the rest|all of it|everything|it all))$/.test(t) && /^(?:read|which|changed|fresh)$/.test(last.kind)) { const r = await look(p, op); if (!r) return null; const N = tell(p, r, 12), S = (r.lines || []).filter((x) => x.length > 45 && !last.r.text.includes(x.slice(0, 30))).slice(0, 3).map(dot); if (!N.length && !S.length) return null; return keep('more', [p], R('read', [...S, ...N.map(lineOf)].join('\n'), { say: [...S.slice(0, 2), ...N.slice(0, 3).map((x) => lineOf(x).replace(': ', ', ') + '.')].join(' '), from: `${p.t}${dated(r) ? ', ' + dated(r) : ''}`, links: [link(p)], private: his(p) })); }
    if (/^(?:how old (?:is|are) (?:it|that|this|they|these|those)(?: numbers?)?|when (?:is|are|was) (?:it|that|this|these|those)(?: numbers?)? from|from when(?: is (?:it|that))?|is (?:it|that) (?:fresh|old|current|new|up to date))$/.test(t)) return freshness({ a: 'it' }, op);
    if (/^(?:what (?:is )?(?:changed|different)|did it (?:change|move))(?: (?:there|on it|since yesterday|since last time))?$/.test(t) && last.kind !== 'changed') return changed({ a: 'it', q: t }, op);
    if ((m = /^(?:compare (?:it|that|this) (?:with|to|and)|(?:and |so )?(?:what |how )?about|and|same for)\s+(?:the |my )?(.+)$/.exec(t))) { const f = P.find(m[1]); if (f && f.page !== p && (!f.plain || /^(?:read|compare|which|fresh|changed)$/.test(last.kind) && f.how === 'name')) return /^compare/.test(t) ? compare({ a: p.t, b: m[1] }, op) : last.kind === 'fresh' ? freshness({ a: m[1] }, op) : last.kind === 'changed' ? changed({ a: m[1], q: t }, op) : readPage(f.page, { about: last.about || '' }, op); }
    /* "and about inflation", "what does it say about jobs": one more thing on the page just read */
    if (/^(?:read|which|fresh|changed|more)$/.test(last.kind) && (m = /^(?:(?:and |so )?(?:what |how )?about|what does (?:it|that page|the page) (?:say|show) about|and)\s+(?:the |my )?(.{3,40})$/.exec(t))) { const r = await look(p, op), a = r && about(r, m[1]); if (a && a.c > 0.7) return keep('read', [p], R('read', a.text + (a.more ? '\n' + a.more : ''), { say: a.text, from: `${p.t}${dated(r) ? ', ' + dated(r) : ''}`, links: [link(p)], private: his(p) }), { about: m[1] }); }
    return null;
  }

  /** is this sentence about a page here? instant, never loads anything by itself */
  function plan(text) {
    if (!P) return null; const w = parse(text); if (!w || THIS.test(w.a || '')) return null; const pageWord = new RegExp(`\\b${PG}\\b`).test(w.q), f = w.a && w.a !== 'it' ? P.find(w.a) : null;
    if (/^(?:list|newpages|stale|accounts)$/.test(w.kind)) return w.kind === 'list' && w.a && !P.room(w.a) && !groupOf(w.a) ? null : w;
    if (w.kind === 'round') return groupOf(w.a) || P.room(w.a) === 'data' ? w : null;
    if (w.kind === 'which') return w.soft && !(P.search(w.a, 1)[0] || { cover: 0 }).cover > 0.95 ? null : w;
    if (w.kind === 'compare') { const a = P.find(w.a), b = P.find(w.b), ac = acct(w.a) && acct(w.b); if (ac && !pageWord) return { ...w, kind: 'pair' }; if (a && !b && !a.plain && !a.two && /^(?:19|20)\d\d$|^(?:normal|before|history|the past|average|usual)$/.test(w.b)) return { kind: 'read', a: w.a, about: w.b, f: a, q: w.q }; if (!a || !b) return pageWord && (a || P.find(w.a, { loose: true })) && (b || P.find(w.b, { loose: true })) ? w : null; return pageWord || !a.plain && !b.plain || a.how === 'name' && b.how === 'name' && a.page.r === 'data' && b.page.r === 'data' ? w : null; }
    if (w.kind === 'changed') return !w.a || w.a === 'it' && last ? w : f && (pageWord || !f.plain || his(f.page) === 0) || /^(?:data|market)$/.test(w.a) || P.room(w.a) && pageWord ? w : null;
    if (w.kind === 'fresh') return w.a === 'it' ? (last && clock() - last.at < 240000 ? w : null) : f && (pageWord || !f.plain) ? { ...w, f } : null;
    if (w.kind === 'open') { if (NOT.test(w.a)) return null; if (w.shows) return { ...w, f: null }; const g = f || (pageWord ? P.find(w.a, { loose: true }) : null); if (!g || g.how === 'sound' && !pageWord && w.a.length < 5) return null; return pageWord || w.firm || !g.plain && g.how === 'name' && /^show/.test(w.q) ? { ...w, f: g } : null; }
    if (w.kind === 'read') { if (NOT.test(w.a) && !f) return null; const g = f || (pageWord ? P.find(w.a, { loose: true }) : null); if (!g || g.how === 'sound' && !pageWord) return null; if (!pageWord && (g.plain || w.weakAsk && g.how !== 'name' || /^(?:explain|tell me about)/.test(w.q))) return null; return { ...w, f: g }; }
    return null;
  }
  const ACCT = { atlas: 'atlas', zlarior: 'zlarior', lit: 'zlarior' }, acct = (s) => { const c = core(s).replace(/ (?:account|eval|funded)$/, ''); return ACCT[c] || (o.names ? o.names(c) : ''); };

  async function hear(text, op = {}) {
    if (op && ((op.images && op.images.length) || op.exact) || !text || String(text).length > 200 || /\n|https?:/.test(String(text))) return null; if (leaving) leaving = 0;
    const t = bare(text).replace(LEAD, '').replace(TAIL, '').trim(); if (!t || /^(?:stop|no|wait|cancel|never mind|nevermind)$/.test(t)) return null;
    if (!P && !parse(text) && !topic(text)) return null; if (!await load()) return null;
    const f = await follow(t, op); if (f) return f; pick = null; const w = plan(text);
    if (!w) { const x = topic(text), p = x && P.get(x.page); if (!p) return null; const r = await look(p, op); if (!r) return null; const a = x.about ? about(r, x.about) : null, lead = dot(r.lead), on = !!a && a.c > 0.6 && !lead.includes(a.text.slice(0, 24)), no = x.no ? x.no + ' ' : '';
      return keep('read', [p], R('read', `${no}${on ? `${a.text}\n` : ''}${lead}`, { say: no + (on ? a.text : lead), from: `${p.t}${dated(r) ? ', ' + dated(r) : ''}`, links: [link(p)] })); }
    switch (w.kind) {
      case 'accounts': return accounts(); case 'pair': return accounts([acct(w.a), acct(w.b)]); case 'compare': return compare(w, op); case 'which': return which(w, op); case 'changed': return changed(w, op); case 'fresh': return freshness(w, op); case 'stale': return stale(); case 'list': return listing(w); case 'round': return round(w, op);
      case 'newpages': { const L = P.pages.filter((p) => p.added && clock() - Date.parse(p.added + 'T17:00:00Z') < 7 * 864e5).sort((a, b) => (a.added < b.added ? 1 : -1)).slice(0, 6); return L.length ? keep('list', L, R('new', `New this week: ${L.map((p) => p.t).join(', ')}.\n${L.slice(0, 4).map((p) => `${p.t}: ${dot(low1(p.d))}`).join('\n')}`, { from: 'The page map', links: L.slice(0, 3).map((p) => link(p)) })) : R('new', 'No new page in the last seven days.', { from: 'The page map' }); }
      case 'open': if (w.shows) return which(w, op, true); return w.f.two ? two(w.f.two, w) : opening(w.f.page);
      case 'read': if (w.f.two && w.f.how !== 'shows') return two(w.f.two, w); return readPage(w.f.page, w, op);
      default: return null;
    }
  }
  /** what an AI may use (jarvis/hands.js). Public pages and his own are two tools: what comes out of his own is never handed to an outside AI */
  const need = async (name) => { const p = await load(), f = p && p.find(name, { loose: true }); return f ? f.page : null; }, no = (n) => ({ ok: false, text: `I find no page called ${n}.` });
  const tools = () => [
    { name: 'read_dashboard', does: 'Reads one of the open dashboards of this site as it stands now (market data, rates, volatility, gamma, economy, Kalshi Lab, research): its takeaway and its numbers with their date.', args: { page: 'the page, by name or by what it shows', about: 'optional: one thing to look for on it' }, hear: /\b(?:page|dashboard|hub|read|say|says|show|gamma|vix|volatility|rates|yield|fed|economy|odds|stress|mood)\b/i, check: ['page'], reads: true, step: 'Reading the page', run: async (a, env) => { const p = await need(a.page); if (!p) return no(a.page); if (his(p)) return { ok: false, text: `${p.t} is one of his own pages. Use read_my_page.` }; return readPage(p, { about: a.about || '', all: true }, env || {}); } },
    { name: 'read_my_page', does: 'Shows him what one of his own pages says: accounts, bots, trades, money, planner, agency, personal.', args: { page: 'the page', about: 'optional: one thing to look for on it' }, hear: /\b(?:my|accounts?|bots?|money|planner|agency|leads?|payouts?|trades?|ledger|taxes)\b/i, check: ['page'], reads: true, private: true, step: 'Reading the page', run: async (a, env) => { const p = await need(a.page); return p ? readPage(p, { about: a.about || '', all: false }, env || {}) : no(a.page); } },
    { name: 'find_dashboard', does: 'Finds which page of this site shows something.', args: { shows: 'what he wants to see' }, hear: /\b(?:which|what|where)\b.*\b(?:page|dashboard|hub|see|find)\b/i, check: ['shows'], reads: true, step: 'Searching the pages', run: async (a, env) => { await load(); return which({ a: a.shows, q: a.shows }, env || {}); } },
    { name: 'open_dashboard', does: 'Opens a page of this site on his screen.', args: { page: 'the page' }, hear: /\b(?:open|go to|take me|show me|pull up|bring up)\b/i, check: ['page'], step: 'Opening', run: async (a) => { const p = await need(a.page); return p ? opening(p) : no(a.page); } },
    { name: 'compare_dashboards', does: 'Reads two open dashboards and puts them side by side.', args: { first: 'one page', second: 'the other page' }, hear: /\b(?:compare|versus|vs|against|difference|side by side)\b/i, check: ['first', 'second'], reads: true, step: 'Reading both pages', run: async (a, env) => { const p = await need(a.first), q = await need(a.second); if (!p || !q) return no(p ? a.second : a.first); if (his(p) || his(q)) return { ok: false, text: 'One of them is his own page. Use read_my_page for it.' }; return compare({ a: p.t, b: q.t }, env || {}); } },
    { name: 'compare_accounts', does: 'Puts his trading accounts side by side: balance, room, what is left to pass.', args: {}, hear: /\baccounts?\b/i, reads: true, private: true, step: 'Reading the accounts', run: async () => { await load(); return (await accounts()) || { ok: false, text: 'The account file did not load.' }; } },
    { name: 'dashboard_changes', does: 'What moved on the open dashboards since the day before, or on one page.', args: { page: 'optional: one page' }, hear: /\b(?:changed?|new|moved?|different|since yesterday)\b/i, reads: true, step: 'Comparing with the day before', run: async (a, env) => { await load(); if (!a.page) return overall(); const p = await need(a.page); return p && !his(p) ? changed({ a: p.t, q: 'page' }, env || {}) : no(a.page); } },
  ];
  return { hear, load, tools, parse, plan, search: (q, n) => (P ? P.search(q, n) : []),
    sure(text) { const t = bare(text).replace(LEAD, '').replace(TAIL, '').trim(); if (pick && clock() - pick.at < 120000) return true; if (P) return !!(plan(text) || topic(text) || last && last.pages.length && clock() - last.at < 240000 && /^(?:(?:open|read|show me|go to|take me|and|about|what does (?:it|that page|the page)|what about|how about|same for|compare (?:it|that)|the|next|previous|more|tell me more|go on|go deeper|what else|from when|how old (?:is|are) (?:it|that|th)|when (?:is|are|was) (?:it|that|th)|is (?:it|that)|what changed|did it|all|give me)\b)/.test(t) && t.split(' ').length < 8); if (topic(text)) return true; const w = parse(text); return !!w && new RegExp(`\\b(?:pages?|dashboards?|hubs?)\\b`).test(w.q); },
    note(text, reply) { if (reply && reply.text && !/^dash_/.test(reply.intent || '')) { last = null; pick = null; } } };
}
