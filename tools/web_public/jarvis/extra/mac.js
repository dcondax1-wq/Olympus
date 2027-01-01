// MAC: his MacBook does it, from his phone or on the Mac itself. Rules: ./index.js. The jobs and every guard are in core/tools_macjobs.py; this file only
//   1. knows a sentence for the Mac and hands it over (renaissance/os/phone.js carries it),
//   2. keeps the question: a yes opens a folder, the next yes moves the files. Only his own short yes counts, for two minutes, and it goes to the Mac that asked,
//   3. lets a long job run on: he gets a word at once, and a card when it is done. A sentence is sent once, never twice,
//   4. knows what "it" and "the second one" mean right after an answer of the Mac.
const HOLD = 120000, AFTER = 600000, SOON = 15000;
const MACW = '(?:mac(?:book)?(?: (?:pro|air))?)', ON = new RegExp(`\\b(?:on|from|of) (?:my|the|this) ${MACW}\\b`, 'i'), NAMED = new RegExp(`\\b(?:my|the|this|what|which) (?:\\w+ )?${MACW}(?:'s)?\\b`, 'i');
const PLACE = /\b(?:my|the|in|on|to) (?:downloads?|desktop|documents)(?: folder)?\b/i, FILE = /\b(?:files?|folders?|pdfs?|screen ?shots?|photos|pictures|videos|spreadsheets?|csvs?|zips?|dmgs?|installers?|downloaded)\b|\w\.(?:pdf|docx?|xlsx?|csv|txt|md|jpe?g|png|heic|zip|mov|mp[34]|pptx?|dmg|key|pages|numbers)\b/i;
const YES = /^\W*(?:(?:yes|yep|yeah|yup|sure|ok|okay|do it|go ahead|go for it|please do|sounds good)(?:[ ,]+(?:please|do it|go ahead|sir|jarvis|thanks))*)\W*$/i, NO = /^\W*(?:no|nope|nah|don'?t|do not|cancel|stop|leave it|never ?mind|not now)(?:[ ,]+(?:thanks|thank you|jarvis|don'?t|cancel|leave it|not now))*\W*$/i;
const ISON = new RegExp(`^(?:is )?(?:my|the) ${MACW} (?:on|online|awake|there|up|connected|reachable|answering)$|^(?:can you|do you) (?:reach|see|hear) (?:my|the) ${MACW}$`, 'i'), DONE = new RegExp(`^(?:is (?:it|that|the folder|(?:my|the) ${MACW}) (?:done|ready|finished)(?: yet)?|did (?:it|(?:my|the) ${MACW}) (?:finish|work|answer)|(?:what|anything) (?:did|from) (?:my|the) ${MACW}(?: say| answer| find)?)$`, 'i');
const IT = /^(?:(?:open|read|show|zip|convert|rename|move|put) (?:me )?(?:it|that|them|this|that one|the file)\b.*|(?:put|move|bring) (?:it|them|everything|those) back.*|undo(?: (?:it|that|this))?|take (?:it|that) back)$/i, WHICH = /^(?:the )?(?:(?:first|second|third|fourth|last|newest|latest|other|[1-5])(?: one)?|one|two|three|number (?:\w+))$/i;
const BACK = /^(?:put|move|bring) (?:it|them|everything|those|the files?) back(?: where (?:it|they) (?:was|were))?$/i;
const AND = /^(?:research|look up|collect|gather|find)(?: me)?(?: (?:research|info|information|articles|pages|everything|stuff))?(?: (?:about|on))? (.+?),? (?:and )?(?:then )?(?:put|save|drop|collect|store) (?:it|them|that|everything) (?:in|into|to) an? (?:new )?folder\b(.*)$/i;
const LEAD = /^(?:(?:hey|hi|ok|okay|please|jarvis|so|and|now|can you|could you|would you)\b[ ,]*)+/i, MINE = /^(?:(?:mac|files?|folder|clean|space)_\w+|computer_stats|app_open)$/;
const clean = (t) => String(t || '').replace(/’/g, "'").replace(/\s+/g, ' ').trim().replace(LEAD, '').replace(/[ .!?]+$/, '');
const clock = (t) => new Date(t * 1000).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
/** the engine's answer -> his reply (docs/JARVIS_FULL.md) */
const shape = (r, more) => ({ text: String((r && r.say) || 'Done.'), say: String((r && r.say) || 'Done.'), intent: 'mac', src: 'ear', did: (r && (r.did || r.tool)) || '', from: typeof (r && r.from) === 'string' && r.from ? r.from : 'Your Mac', private: true, links: [], visual: (r && r.visual) || undefined, ...more });

export function create({ OS, far = () => import('../../renaissance/os/remote.js?v=2'), now = Date.now, soon = SOON, tell = (d) => dispatchEvent(new CustomEvent('jarvis:notice', { detail: d })) } = {}) {
  if (!OS) return null;
  let held = null, last = null, late = null, moved = -Infinity, n = 0;
  const NOPAIR = 'No Mac is paired with this phone yet. On the Mac, say: pair my phone.'; let alone = -Infinity;          // he asked for his Mac, and there is none: "why not" is about that
  const phone = () => !!OS.phone, word = (text) => shape({ say: text });
  const paired = async () => { try { return !!(await far()).state().paired; } catch (e) { return false; } };
  /** every answer comes through here: a question is held, and what "it" means is kept */
  const took = (r, job) => {
    if (r && /\bback if that was wrong/.test(r.say || '')) moved = now(); const ask = r && r.approval; if (ask) held = { id: ask, at: now() };
    last = { at: now(), which: !!(r && (r.kind === 'which' || r.choices)), job }; if (!ask) return shape(r);
    // the page shows the first sentence, big, over the Yes button: it has to be the question itself
    const q = String(r.say || '').replace(/^Waiting for your OK: /, '').replace(/[.]$/, ''), m = /^([^:;]+)[:;] (.)(.*)$/.exec(q), say = /\?/.test(r.say || '') ? r.say : m ? `${m[1]}? ${m[2].toUpperCase()}${m[3]}.` : `${q}?`; return shape(r, { text: say, say, intent: 'mac_ask', pending: { summary: say } });
  };
  /** one order, sent once. Too slow for a talk: a word now, the answer as a card */
  async function send(go, job) {
    const me = ++n, p = Promise.resolve().then(go).catch(() => ({ ok: false, say: 'Your Mac did not answer.' })); let t; const quick = await Promise.race([p, new Promise((ok) => { t = setTimeout(ok, soon, null); })]); clearTimeout(t);
    if (quick) return took(quick, job);
    late = { me, job, r: null }; p.then((r) => { const text = String((r && r.say) || 'Done.'); if (late && late.me === me) late.r = r; try { tell({ key: `mac-${now()}`, text, why: 'From your Mac.', ask: r && r.approval ? 'is my mac done' : '' }); } catch (e) { /* no page */ } });
    return shape({ say: 'Your Mac is on it. I tell you when it is done.' }, { quiet: '' });
  }
  async function hear(text, op = {}) {
    if (op.exact || op.images && op.images.length) return null; const t = clean(text); if (!t || t.length > 1500) return null;
    if (held && now() - held.at > HOLD) held = null;
    if (held && (YES.test(t) || NO.test(t))) { const id = held.id, yes = YES.test(t); held = null; return send(async () => { const r = await OS.post('approve', { id, yes }); return yes ? r : { ...r, say: r && r.ok === false ? r.say : 'Left as it is.' }; }, 'yes'); }
    if (late && DONE.test(t)) { if (!late.r) return word('Not yet. Your Mac is still on it.'); const r = late.r, job = late.job; late = null; return took(r, job); }
    if (ISON.test(t)) return ison();
    if (now() - alone < 120000) { if (/^(?:why(?: not)?|how come|how(?: do i do (?:that|it))?)$/i.test(t)) return word('This phone has never been linked to your Mac. On the Mac, open Olympus and say: pair my phone.'); if (/^(?:then )?(?:put|turn|shut|restart|lock|wake|open|close|start|quit)\b.*\b(?:it|there)\b/i.test(t)) return word('I cannot reach your Mac until it is paired. On the Mac, say: pair my phone.'); alone = -Infinity; }
    const fresh = last && now() - last.at < AFTER, here = phone(), named = ON.test(t) || NAMED.test(t);
    if (fresh && here && !named && (IT.test(t) || last.which && (WHICH.test(t) || /^[\w .()&'-]{2,80}\.\w{2,5}$/.test(t)))) return send(() => OS.say(`${t} on my mac`), 'it');
    if (here && !named && BACK.test(t) && now() - moved < 3600000) { moved = -Infinity; return send(() => OS.say('put them back on my mac'), 'back'); }          // the files he just had moved, even when he asked something else in between
    if (!named && (/\bmy (?:pc|windows)\b/i.test(t) || !PLACE.test(t) && !FILE.test(t))) return null;          // "to my pc as a text file" is for the PC
    // the phone's engine is asked which job it is: nothing is done by that. A sentence without "my Mac" in it goes over only when a Mac is paired
    if (here && !named && !(await paired())) return null;
    const q = t.replace(ON, 'on this computer'), which = async (s) => { const c = await OS.get('can?q=' + encodeURIComponent(s)).catch(() => null); return (c && c.ok !== false && c.tool) || ''; };
    let say = q, job = await which(q); if (!MINE.test(job) && here && !named) { say = `${q} on this computer`; job = await which(say); } if (!MINE.test(job)) return null;
    if (here && named && job === 'app_open' && !(await paired())) { alone = now(); return word(NOPAIR); }
    if (job === 'mac_research') say = say.replace(AND, 'fill a folder with research about $1$2');          // "... and save it in a folder" alone reads as two jobs over there
    return send(() => OS.say(say), job);
  }
  async function ison() {
    if (!phone()) return word('Yes. You are on it.'); let R; try { R = await far(); } catch (e) { return null; }
    const s = R.state(), name = s.mac && s.mac !== 'Mac' ? s.mac : 'Mac'; if (!s.paired) { alone = now(); return word(NOPAIR); }
    const M = await R.remote(12000).catch(() => null); last = null; return word(M ? `Yes, your ${name} is on.` : `Your ${name} is not answering.${s.heard ? ` I last heard it at ${clock(s.heard)}.` : ''} It has to be awake, with Olympus open.`);
  }
  /** anybody else answered in between: "it" is theirs now, and a yes after that is not for the Mac any more */
  function note(text, r) { if (!r || r.team === 'mac') return; last = held = null; }
  return { hear, note };
}
