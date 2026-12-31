/* THE RAMBLE: he talks for five minutes, he gets back one clean note, the tasks and the message drafts, and keeps or drops each one.
 *   sort(lines, o) -> { title, note: [line], tasks: [line], drafts: [{ to, text }], words, by: 'rules' }      plain rules, on the device, no key, nothing leaves
 *   fit(model, lines, o) -> the same shape from what the live voice sorted, minus everything he did not say; null = nothing usable, take sort()
 *   keeper() -> { keep(lines), last(), clear() }        the words while he talks, on this device only, so a locked phone loses nothing
 *   card(result, { save(kind, text) -> Promise<bool>, close(), resize() }) -> { el, hear(text) -> '' | what happened }
 *   wants(text) = he asks for it ("let me ramble")      ends(text) = he is finished
 * Nothing here sends, books or stores by itself: a line is kept only on his Keep.      Test: tests/test_ramble.mjs, the page: tests/test_ramble_page.cjs */
const str = (x) => String(x == null ? '' : x).replace(/[\u2018\u2019]/g, "'").replace(/\s+/g, ' ').trim(), arr = (x) => (Array.isArray(x) ? x : []);
const bare = (t) => str(t).toLowerCase().replace(/'/g, '').replace(/[^\p{L}\p{N} ]+/gu, ' ').replace(/\s+/g, ' ').trim();
const cap = (t) => (t ? t[0].toUpperCase() + t.slice(1) : ''), dot = (t) => (/[.?!]$/.test(t) ? t : t + '.');
export const wants = (t) => /^(?:(?:hey|ok|okay|so|jarvis|please|now) )*(?:(?:let me|i (?:just )?(?:want|need) to|i wanna|im going to|im gonna|can i|start a|its time to|time for a|take a|listen to me|listen while i) )?(?:just )?(?:ramble|brain ?dump|think out loud|talk it out)(?: (?:for|to|about|at|a) .{1,40}| now| please| jarvis)*$/.test(bare(t));
export const ends = (t) => /\b(?:stop|end|finish|done|enough)\b.{0,24}\b(?:notes?|writing|dictation|rambl\w*|brain ?dump)\b|^(?:(?:ok|okay|alright|and|so|jarvis) )*(?:thats all|that is all|im done|i am done|that is it|thats it|sort it(?: out)?|sort that(?: out)?)(?: (?:jarvis|thanks|thank you|now|for now))*$/.test(bare(t));

/* ------------------------------------------------------------------ the words made clean */
const FILL = /\b(?:u+m+|u+h+|e+r+m*|h+m+|you know what i mean|you know|i mean|sort of like|kind of like|or something like that|or whatever)\b,?/gi;
function clean(t) {
  let s = ` ${str(t)} `.replace(FILL, ' ').replace(/(^|[,.] ?|\band |\bbut |\bso )like,? /gi, '$1').replace(/\s+/g, ' ');
  s = s.replace(/\b(\w+(?:'\w+)?)(?:,? \1\b)+/gi, (x, w) => (/^(?:had|that|very|really|bye|no|\d+)$/i.test(w) ? x : w));          // "I I need", not "had had"
  s = s.replace(/\b((?:i|we|the|to|my) \w+)(?:,? \1\b)+/gi, '$1'); s = s.replace(/\s+([,.?!;])/g, '$1').replace(/^[\s,.;]+|[\s,;]+$/g, '').replace(/^(?:(?:so|ok|okay|alright|well|anyway|anyways|and|but|oh|yeah|right|now|then|jarvis)\b[, ]*)+/i, ''); return s.trim().replace(/\bi\b/g, 'I');
}
const LEAD = "(?:i|we)(?:'ve| really| also| still| probably| definitely)*(?:'ll)? (?:need to|have to|has to|got to|gotta|must|should(?: probably| really)?|had better|better)", ASK = "remind me (?:to|about)|do ?n'?t (?:let me )?forget(?: to| about)?|make sure (?:that )?(?:i|we|to)|be sure to|to ?do:?|note to self:?";
const CUT = new RegExp(`(?:,? (?:and|but|so|then|plus|also|oh))+,? (?=(?:${LEAD}|${ASK}|(?:text|email|message) ))`, 'gi'), NEXT = /,? (?:and then|and also|oh and|oh also|another thing(?: is)?|one more thing|next thing(?: is)?|on top of that|also),? /gi;
const BACK = /^(?:no,? )?(?:scratch that|never ?mind(?: that)?|forget (?:that|it|about that)|strike that|delete that|ignore that|not that)\b[,. ]*(.*)$/i;
/** his words -> separate thoughts, in order; "scratch that" takes the one before away */
export function thoughts(lines) {
  const out = []; for (const l of arr(lines).length ? lines : [lines]) for (const p of str(l).replace(/\b(No\.|Mr\.|Mrs\.|Ms\.|Dr\.|St\.)\s/g, (x) => x.replace('.', '\u0001')).replace(/(\d)\.(\d)/g, '$1\u0001$2').replace(/\?\s+/g, '?\n').split(/[.!;]+\s+|[!;.]+$|\n/).filter(Boolean)) {
    for (const q0 of p.replace(/\u0001/g, '.').replace(NEXT, '\n').replace(CUT, '\n').replace(/,? (?=(?:no,? )?(?:scratch|strike) that\b)/gi, '\n').split('\n')) { const raw = q0.trim(), b = BACK.exec(raw.replace(/^(?:(?:oh|wait|no|actually),? )+(?=scratch|never|forget|strike|delete|ignore)/i, '')); if (b) { out.pop(); const r = clean(b[1]); if (r) out.push(r); continue; } const c = clean(raw); if (c && !ends(c) && !wants(c)) out.push(c); }
  } return out;
}

/* ------------------------------------------------------------------ task, message or a thought */
const NOTASK = /^(?:know|say|admit|tell you|be honest|think|remember|laugh|have|be able|wonder|mention)\b/i, VERBS = /^(?:call|phone|ring|buy|pay|book|fix|order|cancel|pick up|drop off|finish|check|clean|schedule|renew|return|print|sign|file|submit|update|send|email|text|message|wash|get|build|post|reply|follow up|look up|look into|find|set up|move|write|prepare|reschedule|upload|download|back up|charge|water|measure|apply)\b (?!(?:is|was|are|were|it|me)\b)/i;
const STARTS = new RegExp(`^(?:${LEAD}|${ASK}) `, 'i');
function taskOf(t) { const had = STARTS.test(t), x = t.replace(STARTS, '').replace(/^(?:to|go and|go|remember to|try to) /i, '').trim(); if (/\?$/.test(t) || (had ? NOTASK.test(x) || /^(?:have|not)\b/i.test(x) : !VERBS.test(x))) return ''; return x.split(' ').length > 1 && x.split(' ').length < 28 ? cap(x.replace(/[,.]+$/, '')) : ''; }
const NOBODY = /^(?:me|it|that|this|them all|you|us|a|an|the|my|what|how|when|if|about|down|up|some|everyone|everybody|people|to|on|in|for|out|back|more|jarvis)$/i, PRON = /^(?:him|her|them)$/i;
const MSG = /^(?:(?:please|can you|could you|just|go) )*(?:(?:draft|write|send)(?: up)? (?:(?:a|an) )?(?:(?:quick|short|nice) )?(?:(?:text|message|email|note|line) )?to |(?:text|message|email|tell|ask|write|let) )((?:(?:my|the|our) [\w'-]+)|[\w'-]+) ?(.*)$/i;
function draftOf(t, who) {
  const s = t.replace(STARTS, '').replace(/^to /i, ''), call = /^(?:call|phone|ring) .+? and (?=(?:tell|ask) )/i.exec(s), m = MSG.exec(s); if (!m || call) return null; let to = m[1], b = m[2].trim(); const more = /^([A-Z][\w'-]+)(?: |$)/.exec(b); if (more && /^[A-Z]/.test(to) && !/^(?:I|I'\w+|That|If|About|Hi)$/.test(more[1])) { to += ' ' + more[1]; b = b.slice(more[1].length).trim(); } const ask = /^(?:\w+ )*?ask /i.test(s);
  if (/^let /i.test(s)) { if (!/^know\b/i.test(b)) return null; b = b.replace(/^know ?/i, ''); } if (PRON.test(to)) { if (!who) return null; to = who; } if (NOBODY.test(to)) return null;
  let q = ask; b = b.replace(/^(?:back )?(?:and )?(?:(tell|ask|say to|let) (?:him|her|them)(?: know)? |say(?:ing)? |to say |know )/i, (x, v) => { if (v && /ask/i.test(v)) q = true; return ''; }).replace(/^(?:that|and say) /i, ''); if (!b || b.split(' ').length < 2) return null;
  let body; if (q || /^(?:if|whether) /i.test(b)) { b = b.replace(/^(?:if|whether) /i, ''); const k = /^(?:he|she|they|it) (can|could|will|would|is|are|has|have|was|were|wants?|needs?)\b ?(.*)$/i.exec(b); body = k ? (/^(?:want|need)/i.test(k[1]) ? `Do you ${k[1].replace(/s$/i, '')} ${k[2]}` : `${cap(k[1].replace(/^is$/i, 'are').replace(/^has$/i, 'have').replace(/^was$/i, 'were'))} you ${k[2]}`) : /^(?:what|when|where|how|why|who|which)\b/i.test(b) ? `Can you tell me ${b.replace(/\b(?:he|she|they)\b/gi, 'you')}` : /^about /i.test(b) ? `I wanted to ask ${b}` : b.replace(/^to /i, 'Can you '); body = body.replace(/\b(?:his|her|their)\b/gi, 'your').replace(/\byou is\b/gi, 'you are').replace(/[.,]+$/, '') + (/^I wanted/.test(body) ? '.' : '?'); } else body = /^about /i.test(b) ? `I am writing ${b}` : b.replace(/^(?:he|she|they) (can|should|could)\b/i, 'you $1');
  to = /^(?:my|the|our) /i.test(to) ? to.toLowerCase() : cap(to); return { to, text: `Hi${/^(?:my|the|our) /.test(to) ? '' : ' ' + to.split(' ')[0]}, ${/^I\b/.test(body) || /^[A-Z][\w'-]* (?!you\b)/.test(b) ? body : body[0].toLowerCase() + body.slice(1)}`.replace(/([^.?!])$/, '$1.') };
}
const uniq = (l, f = (x) => x) => { const s = new Set(); return l.filter((x) => { const k = bare(f(x)); if (!k || s.has(k)) return false; s.add(k); return true; }); };
const headline = (ms) => `Ramble, ${new Date(ms).toLocaleString('en-US', { weekday: 'long', month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' })}`;
export function sort(lines, o = {}) {
  const T = thoughts(lines), note = [], tasks = [], drafts = [], no = o.order || (() => false); let who = ''; for (const t of T) {
    const n = /\b(?:[Cc]all|[Pp]hone|[Rr]ing|[Tt]ext|[Ee]mail|[Mm]essage|[Tt]ell|[Aa]sk|with|from|to) ([A-Z][\w'-]+(?: [A-Z][\w'-]+)?|(?:my|the) (?:mom|mother|dad|father|brother|sister|wife|boss|landlord|neighbor|roofer|barber|plumber|electrician|accountant|lawyer|doctor|dentist))\b/.exec(t); if (n && !NOBODY.test(n[1])) who = n[1]; if (no(t)) { note.push(dot(cap(t))); continue; }
    const d = draftOf(t, who); if (d) { drafts.push(d); who = d.to; continue; } const k = taskOf(t); if (k) tasks.push(k); else if (bare(t).split(' ').length > 1) note.push(dot(cap(t)));
  } return { title: headline(o.now || Date.now()), note: uniq(note), tasks: uniq(tasks), drafts: uniq(drafts, (d) => d.to + d.text), words: arr(lines).map(str).filter(Boolean).join('\n'), by: 'rules' };
}

/* ------------------------------------------------------------------ what the live voice sorted: only what he really said gets through */
const NUM = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, ninety: 90, hundred: 100 }, SMALL = new Set('a an the to for in on at of my me i it is are was and that this so be with about you your he she they we his her their our can will would could if hi hello hey thanks thank please just am im not do let know get have has from by or as up out'.split(' '));
const toks = (t) => bare(t).split(' ').map((w) => (NUM[w] != null ? String(NUM[w]) : w)).filter((w) => w && !SMALL.has(w));
/** share of the meaning words that are his; one number he never said = 0 */
export function his(text, words) { const s = new Set(toks(words)), l = [...s], w = toks(text); if (!w.length) return 0; let hit = 0; for (const x of w) { if (/\d/.test(x)) { if (!s.has(x)) return 0; hit++; } else if (s.has(x) || (x.length > 3 && l.some((y) => y.length > 3 && y.slice(0, 4) === x.slice(0, 4)))) hit++; } return hit / w.length; }
export function fit(m, lines, o = {}) {
  if (!m || typeof m !== 'object') return null; const words = arr(lines).map(str).join(' '), no = o.order || (() => false), ok = (t, min) => t && his(t, words) >= min, tidy = (t) => str(t).replace(/!+/g, '.').replace(/\s*[\u2014\u2013]\s*/g, ', ').slice(0, 400);
  const note = arr(m.note).map(tidy).filter((t) => ok(t, 0.5)).map((t) => dot(cap(t))), tasks = arr(m.tasks).map(tidy).filter((t) => ok(t, 0.6) && !no(t)).map((t) => cap(t.replace(/\.$/, ''))), drafts = arr(m.drafts).map((d) => ({ to: str(d && d.to).slice(0, 60), text: tidy(d && d.text) })).filter((d) => ok(d.to, 0.5) && ok(d.text, 0.5) && !no(d.text));
  return note.length + tasks.length + drafts.length ? { title: str(m.title) && his(m.title, words) >= 0.5 ? cap(tidy(m.title).slice(0, 70)) : headline(o.now || Date.now()), note: uniq(note), tasks: uniq(tasks), drafts: uniq(drafts, (d) => d.to + d.text), words: arr(lines).map(str).filter(Boolean).join('\n'), by: 'voice' } : null;
}
/** what he is told: headline first */
export function told(r) { const n = (k, w) => (k ? `${k} ${w}${k === 1 ? '' : 's'}` : ''), l = [r.note.length ? 'one note' : '', n(r.tasks.length, 'task'), n(r.drafts.length, 'message draft')].filter(Boolean); return l.length ? cap(l.length > 1 ? l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1] : l[0]) + '. Keep or drop each one.' : 'I did not catch anything to keep.'; }

/* ------------------------------------------------------------------ the words while he talks, on this device */
const KEY = 'jarvis.ramble';
export function keeper(store) { const S = () => store || localStorage; return {
  keep(lines) { try { S().setItem(KEY, JSON.stringify({ at: Date.now(), lines: arr(lines).slice(-2000) })); return true; } catch (e) { return false; } },
  last() { try { const x = JSON.parse(S().getItem(KEY) || 'null'); return x && arr(x.lines).length && Date.now() - x.at < 3 * 864e5 ? x : null; } catch (e) { return null; } }, clear() { try { S().removeItem(KEY); } catch (e) { /* nothing kept */ } } }; }

/** his Keep, through the page's own engine: 'note' | 'task' | 'draft'. true only when something here said it is done */
export async function keepIt(kind, text, W = window) {
  const q = (kind === 'task' ? 'add a task: ' : 'make a note: ') + text, O = W.OS, J = W.JARVIS_SMART;
  if (O) { let r = await O.say(q).catch(() => null); if (r && r.approval) r = await O.post('approve', { id: r.approval, yes: true }).catch(() => null); return !!r && r.ok !== false && !r.error && r.kind !== 'not_mine' && !r.approval; }
  if (!J) return false; let r = await J.ask(q, { exact: true }).catch(() => null); if (r && r.pending) r = await J.ask('yes', { exact: true }).catch(() => null); return !!r && !!r.text && !r.pending && !/^(?:cancel|refuse|no_answer|stopped|offline|missing)/.test(r.intent || '');
}

/* ------------------------------------------------------------------ the card: each thing with Keep and Drop */
const CSS = `.jrm{display:grid;gap:4px;max-height:min(56vh,520px);overflow:auto;overscroll-behavior:contain;padding:14px 18px;border-radius:24px;background:#160C2C;box-shadow:inset 0 0 0 1px rgba(169,92,255,.5);pointer-events:auto;color:#F1EDFB}.jrm h3{margin:10px 0 0;font:600 17px/1.3 var(--hs-font);color:#D9B3FF}.jrm h3:first-of-type{margin-top:0}.jrm p{margin:0;font:400 17px/1.4 var(--hs-font);color:#F1EDFB;overflow-wrap:anywhere;white-space:pre-line}.jrm p b{font-weight:600;color:#FFF}
.jrm .it{display:grid;gap:0;padding:8px 0;border-top:1px solid rgba(169,92,255,.16)}.jrm .it[data-d]{opacity:.55}.jrm .b{display:flex;flex-wrap:wrap;gap:4px 20px}[data-hs="jarvis"] .hs .jrm .b button,.jrm .b button{min-height:44px;min-width:44px;padding:0;background:none;border:0;color:#C58BFF;font:600 17px/1 var(--hs-font);text-align:left;cursor:pointer}.jrm .b button:focus-visible{outline:2px solid #C58BFF;outline-offset:2px;border-radius:8px}
.jrm .b.all{position:sticky;bottom:-14px;margin:0 -18px -14px;padding:4px 18px 10px;background:#160C2C;border-radius:0 0 24px 24px}
@media(max-width:899px){html:has(.jrm) :is(#jsay,#first,#pick,.jlt-in){display:none!important}}`;
export function card(r, H) {
  const D = document, el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }, btn = (x, f) => { const b = el('button', '', x); b.type = 'button'; b.addEventListener('click', f); return b; }; if (!D.getElementById('jrmcss')) { const s = el('style', '', CSS); s.id = 'jrmcss'; D.head.append(s); }
  const box = el('section', 'jrm'), say = el('p', '', told(r)), items = []; box.setAttribute('aria-label', 'What you said, sorted'); say.setAttribute('role', 'status'); box.append(say); const left = () => items.filter((x) => !x.done), size = () => { if (H.resize) H.resize(); };
  const over = () => { if (left().length || !items.length) return; const k = items.filter((x) => x.done === 'kept').length; say.textContent = k ? `Kept: ${k}. The rest is gone.` : 'Dropped. Nothing was kept.'; if (k === items.length) say.textContent = 'All kept.'; if (H.done) H.done(k); };
  function add(kind, name, text, node, extra) {
    const it = el('div', 'it'), b = el('div', 'b'), x = { kind, name, done: '', busy: false, async keep() { if (x.done || x.busy) return x.done === 'kept'; x.busy = true; const ok = await Promise.resolve(H.save(kind, text)).catch(() => false); x.busy = false; if (ok) { x.done = 'kept'; it.dataset.d = '1'; b.replaceChildren(el('p', '', 'Kept.')); } else say.textContent = 'That one was not saved. Copy it, or try once more.'; over(); size(); return ok; }, drop() { if (x.done || x.busy) return; x.done = 'dropped'; it.dataset.d = '1'; b.replaceChildren(el('p', '', 'Dropped.')); over(); size(); } };
    const k = btn('Keep', () => x.keep()), d = btn('Drop', () => x.drop()); k.setAttribute('aria-label', `Keep: ${name}`); d.setAttribute('aria-label', `Drop: ${name}`); b.append(k, d, ...(extra || [])); it.append(node, b); box.append(it); items.push(x);
  }
  const copy = (t) => btn('Copy', (e) => { const b = e.currentTarget; Promise.resolve().then(() => navigator.clipboard.writeText(t)).then(() => { b.textContent = 'Copied'; }, () => { b.textContent = 'Hold the text'; }); });
  if (r.note.length) { const t = r.note.join('\n'); box.append(el('h3', '', r.title)); add('note', 'the note', `${r.title}\n${t}`, el('p', '', t), [copy(t)]); }
  if (r.tasks.length) { box.append(el('h3', '', r.tasks.length === 1 ? 'Task' : 'Tasks')); r.tasks.forEach((t) => add('task', t, t, el('p', '', t))); }
  if (r.drafts.length) { box.append(el('h3', '', r.drafts.length === 1 ? 'Message, not sent' : 'Messages, not sent')); r.drafts.forEach((d) => { const p = el('p'); p.append(el('b', '', `To ${d.to}: `), d.text); add('draft', `message to ${d.to}`, `Message for ${d.to}, not sent: ${d.text}`, p, [copy(d.text)]); }); }
  const all = el('div', 'b all'); if (items.length > 1) all.append(btn('Keep all', () => every(true)), btn('Drop all', () => every(false))); if (r.words) { const w = btn('Every word', () => { p.hidden = !p.hidden; size(); }), p = el('p', '', r.words); p.hidden = true; all.append(w); box.append(p); } all.append(btn('Close', () => { box.remove(); H.close(left().length); size(); })); box.append(all);
  async function every(k) { const l = left(); for (const x of l) if (k) await x.keep(); else x.drop(); return l.length; }
  const NTH = { first: 0, one: 0, 1: 0, second: 1, two: 1, 2: 1, third: 2, three: 2, 3: 2, fourth: 3, four: 3, 4: 3, fifth: 4, five: 4, 5: 4, last: -1 };
  /** "keep all", "drop the second task", "keep the note", "drop the message to Rosa": his own words, never the model's. '' = not about this card */
  function hear(text) {
    const m = /^(?:(?:ok|okay|yes|please|and|jarvis) )*(keep|save|drop|delete|lose|toss)(?: (.*?))?(?: (?:please|jarvis|thanks))*$/.exec(bare(text)); if (!m || !left().length) return ''; const k = /keep|save/.test(m[1]), w = (m[2] || '').replace(/^(?:the|my|that) /, ''); if (!w || /^(?:it )?all(?: of (?:it|them))?$|^everything$|^them(?: all)?$|^it$/.test(w)) { if (!w && left().length > 1) return ''; every(k); return `he said to ${k ? 'keep' : 'drop'} everything`; }
    const kind = /\bnotes?\b/.test(w) ? 'note' : /\btasks?\b/.test(w) ? 'task' : /\b(?:message|draft|text|email)s?\b/.test(w) ? 'draft' : '', n = w.split(' ').map((x) => NTH[x]).find((x) => x != null), L = items.filter((x) => !kind || x.kind === kind); let hit = [];
    if (n != null) hit = [n < 0 ? L[L.length - 1] : L[n]]; else if (kind && /s$/.test(w.split(' ')[0]) || (kind && L.filter((x) => !x.done).length === 1)) hit = L; else { const t = toks(w).filter((x) => !/^(?:tasks?|messages?|drafts?|text|email|note)$/.test(x)); hit = t.length ? items.filter((x) => t.every((y) => toks(x.name).includes(y))) : []; if (hit.length > 1) hit = []; }
    hit = hit.filter((x) => x && !x.done); if (!hit.length) return ''; hit.forEach((x) => (k ? x.keep() : x.drop())); return `he said to ${k ? 'keep' : 'drop'} ${hit.length === 1 ? hit[0].kind === 'draft' ? 'a message draft' : 'one ' + hit[0].kind : hit.length + ' things'}`;
  }
  return { el: box, hear, get left() { return left().length; }, keepAll: () => every(true) };
}
