// MAC: his MacBook does it, from his phone or on the Mac itself. Rules: ./index.js. The jobs and every guard are in core/tools_macjobs.py; this file only
//   1. knows a sentence for the Mac and hands it over (renaissance/os/phone.js carries it),
//   2. keeps the question: a yes opens a folder, the next yes moves the files. Only his own short yes counts, for two minutes, and it goes to the Mac that asked,
//   3. lets a long job run on: he gets a word at once, and a card when it is done. A sentence is sent once, never twice,
//   4. knows what "it" and "the second one" mean right after an answer of the Mac,
//   5. tells every mind what the Mac can do (window.JHANDS), and gives the other teams one way to it:
//        window.JMAC.near() -> true when a Mac does it now     window.JMAC.run('mac_discord', { do: 'call', who, id, handle }) -> reply     the Mac's question and his answer are kept here
const HOLD = 120000, AFTER = 600000, SOON = 15000;
const MACW = '(?:mac(?:book)?(?: (?:pro|air))?)', ON = new RegExp(`\\b(?:on|from|of) (?:my|the|this) ${MACW}\\b`, 'i'), NAMED = new RegExp(`\\b(?:my|the|this|what|which) (?:\\w+ )?${MACW}(?:'s)?\\b`, 'i');
const PLACE = /\b(?:my|the|in|on|to) (?:downloads?|desktop|documents)(?: folder)?\b/i, FILE = /\b(?:files?|folders?|pdfs?|screen ?shots?|photos|pictures|videos|spreadsheets?|csvs?|zips?|dmgs?|installers?|downloaded)\b|\w\.(?:pdf|docx?|xlsx?|csv|txt|md|jpe?g|png|heic|zip|mov|mp[34]|pptx?|dmg|key|pages|numbers)\b/i;
const YES = /^\W*(?:(?:yes|yep|yeah|yup|sure|ok|okay|do it|go ahead|go for it|please do|sounds good)(?:[ ,]+(?:please|do it|go ahead|sir|jarvis|thanks))*)\W*$/i, NO = /^\W*(?:no|nope|nah|don'?t|do not|cancel|stop|leave it|never ?mind|not now)(?:[ ,]+(?:thanks|thank you|jarvis|don'?t|cancel|leave it|not now))*\W*$/i;
const ISON = new RegExp(`^(?:is )?(?:my|the) ${MACW} (?:on|online|awake|there|up|connected|reachable|answering)$|^(?:can you|do you) (?:reach|see|hear) (?:my|the) ${MACW}$`, 'i'), DONE = new RegExp(`^(?:is (?:it|that|the folder|(?:my|the) ${MACW}) (?:done|ready|finished)(?: yet)?|did (?:it|(?:my|the) ${MACW}) (?:finish|work|answer)|(?:what|anything) (?:did|from) (?:my|the) ${MACW}(?: say| answer| find)?)$`, 'i');
const IT = /^(?:(?:open|read|show|zip|convert|rename|move|put) (?:me )?(?:it|that|them|this|that one|the file)\b.*|(?:put|move|bring) (?:it|them|everything|those) back.*|undo(?: (?:it|that|this))?|take (?:it|that) back)$/i, WHICH = /^(?:the )?(?:(?:first|second|third|fourth|last|newest|latest|other|[1-5])(?: one)?|one|two|three|number (?:\w+))$/i;
const OWN = /^mac_(?:reach|discord|note|copy)$/, ORDER = /^(?:what|who|when|where|why|how|which|did|do|does|is|are|was|can|could|should|will|show|open|play|call|text|tell|find|search|read|add|make|set|turn|stop|start|hang up|thanks?|thank you|hello|good (?:morning|afternoon|evening|night))\b/i;
const BACK = /^(?:put|move|bring) (?:it|them|everything|those|the files?) back(?: where (?:it|they) (?:was|were))?$/i;
const AND = /^(?:research|look up|collect|gather|find)(?: me)?(?: (?:research|info|information|articles|pages|everything|stuff))?(?: (?:about|on))? (.+?),? (?:and )?(?:then )?(?:put|save|drop|collect|store) (?:it|them|that|everything) (?:in|into|to) an? (?:new )?folder\b(.*)$/i;
const LEAD = /^(?:(?:hey|hi|ok|okay|please|jarvis|so|and|now|can you|could you|would you)\b[ ,]*)+/i, MINE = /^(?:(?:mac|files?|folder|clean|space)_\w+|computer_stats|app_open)$/;
const clean = (t) => String(t || '').replace(/’/g, "'").replace(/\s+/g, ' ').trim().replace(LEAD, '').replace(/[ .!?]+$/, '');
const raw = (t) => String(t || '').replace(/’/g, "'").replace(/\s+/g, ' ').trim();
const plain = (s) => String(s || '').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
const clock = (t) => new Date(t * 1000).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
/** the engine's answer -> his reply (docs/JARVIS_FULL.md) */
const shape = (r, more) => ({ text: String((r && r.say) || 'Done.'), say: String((r && r.say) || 'Done.'), intent: 'mac', src: 'ear', did: (r && (r.did || r.tool)) || '', from: typeof (r && r.from) === 'string' && r.from ? r.from : 'Your Mac', private: true, hands: 'mac', links: [], visual: (r && r.visual) || undefined, ...more });

export function create({ OS, far = () => import('../../renaissance/os/remote.js?v=2'), door = () => import('../mac/door.js'), now = Date.now, soon = SOON, tell = (d) => dispatchEvent(new CustomEvent('jarvis:notice', { detail: d })) } = {}) {
  if (!OS) return null;
  let near = false, held = null, last = null, late = null, moved = -Infinity, n = 0;
  const NOPAIR = 'No Mac is paired with this phone yet. On the Mac, say: pair my phone.'; let alone = -Infinity;          // he asked for his Mac, and there is none: "why not" is about that
  const phone = () => !!OS.phone, word = (text) => shape({ say: text });
  const paired = async () => { if (await direct()) return true; try { near = !!(await far()).state().paired; } catch (e) { near = false; } return near; };
  const onMac = () => { try { return /^Mac/.test(navigator.platform) && !(navigator.maxTouchPoints > 1); } catch (e) { return false; } };
  // his Mac's own browser shows the public site. Paired once ("pair this browser"), it asks the helper here directly (../mac/door.js); else the helper's own address is shown, never with a job in it
  const gate = async () => { if (!phone() || !onMac()) return null; try { return await door(); } catch (e) { return null; } };
  const direct = async () => { const D = await gate(), M = D && await D.OS().catch(() => null); if (M) near = true; return M && { ...M, near: true }; }, on = (X, s) => X.say(phone() && !X.near ? `${s} on my mac` : s);          // a letter from the phone says where it is for; on the Mac itself nothing is added, and nothing of his is cut off
  const CODE = /^(?:pair|link|connect|the code is|code|my code is)\b.*?\b([a-z0-9]{4})[- ]?([a-z0-9]{4})[- ]?([a-z0-9]{4})$/i, PAIR = /^(?:pair|link|connect) (?:this|the|my) (?:browser|page|site|website)(?: (?:with|to) (?:my|this|the) mac(?:book)?)?$/i;
  async function pairing(t) {
    const m = CODE.exec(t); if (!m && !PAIR.test(t) || !onMac() || !phone()) return null; const D = await gate(), s = D && D.state(); if (!s) return null; if (!s.can) return word(s.why);
    if (m) { const r = await D.pair(m.slice(1).join('')); if (r.ok) near = true; return word(r.say); }
    return shape({ say: s.paired ? 'This browser is paired with your Mac already.' : 'Open Olympus on this Mac and say: pair this browser. It shows a code. Then type here: pair, and the code.' }, { links: s.paired ? [] : [{ text: 'Open Olympus on this Mac', url: 'http://127.0.0.1:4870/jarvis/' }] });
  }
  const nopair = () => (onMac() ? shape({ say: 'This page cannot touch your Mac. Open Olympus on this Mac and say it there.' }, { links: [{ text: 'Open Olympus on this Mac', url: 'http://127.0.0.1:4870/jarvis/' }] }) : word(NOPAIR));
  /** every answer comes through here: a question is held, and what "it" means is kept */
  const took = (r, job) => {
    if (r && /\bback if that was wrong/.test(r.say || '')) moved = now(); const ask = r && r.approval; if (ask) held = { id: ask, at: now() };
    last = { at: now(), which: !!(r && (r.kind === 'which' || r.choices)), yes: !!(r && r.yes), free: (r && r.kind === 'which' && r.want) || '', titles: ((r && r.kind === 'which' && r.choices) || []).map((c) => plain(c.title)).filter(Boolean), job }; if (!ask) return shape(r, r && r.ok === false ? { ok: false } : {});
    // the page shows the first sentence, big, over the Yes button: it has to be the question itself
    const q = String(r.say || '').replace(/^Waiting for your OK: /, '').replace(/[.]$/, ''), m = /^([^:;]+)[:;] (.)(.*)$/.exec(q), say = /\?/.test(r.say || '') ? r.say : m ? `${m[1]}? ${m[2].toUpperCase()}${m[3]}.` : `${q}?`; return shape(r, { text: say, say, intent: 'mac_ask', pending: { summary: say } });
  };
  /** one order, sent once. Too slow for a talk: a word now, the answer as a card */
  async function send(go, job) {
    const me = ++n, p = Promise.resolve().then(async () => go(await direct() || OS)).catch(() => ({ ok: false, say: 'Your Mac did not answer.' })); let t; const quick = await Promise.race([p, new Promise((ok) => { t = setTimeout(ok, soon, null); })]); clearTimeout(t);
    if (quick) return took(quick, job);
    late = { me, job, r: null }; p.then((r) => { const text = String((r && r.say) || 'Done.'); if (late && late.me === me) late.r = r; try { tell({ key: `mac-${now()}`, text, why: 'From your Mac.', ask: r && r.approval ? 'is my mac done' : '' }); } catch (e) { /* no page */ } });
    return shape({ say: 'Your Mac is on it. I tell you when it is done.' }, { quiet: '' });
  }
  async function hear(text, op = {}) {
    if (op.exact || op.images && op.images.length) return null; const t = clean(text); if (!t || t.length > 1500) return null;
    if (held && now() - held.at > HOLD) held = null;
    if (held && (YES.test(t) || NO.test(t))) { const id = held.id, yes = YES.test(t); held = null; return send(async (X) => { const r = await X.post('approve', { id, yes }); return yes ? r : { ...r, say: r && r.ok === false ? r.say : 'Left as it is.' }; }, 'yes'); }
    if (last && last.which && now() - last.at < HOLD) {          // the Mac asked "which one", "is that Nova_7" or "shall I press it": his answer goes there
      const p = plain(t), pick = last.titles.some((x) => x === p || p.length > 2 && ` ${x} `.includes(` ${p} `)), no = NO.test(t) && (last.yes || last.titles.length);
      const free = last.free && t.split(' ').length < (last.free === 'words' ? 60 : 12) && (last.free === 'words' || !/\?$/.test(text) && !ORDER.test(t) && !(await order(t)));          // asked for the words of a message, anything is the answer; asked when or who, "show me my tasks" is none
      if (pick || last.yes && YES.test(t) || free || no) { const job = last.job, asked = last.free, own = raw(text); last = null; return no ? send((X) => on(X, 'no').then(() => ({ ok: true, say: 'Left as it is.' })), job) : send((X) => (free && !pick && asked === 'words' ? X.say(own) : on(X, t)), job); }
    }
    if (late && DONE.test(t)) { if (!late.r) return word('Not yet. Your Mac is still on it.'); const r = late.r, job = late.job; late = null; return took(r, job); }
    if (ISON.test(t)) return ison(); { const p = await pairing(t); if (p) return p; }
    if (now() - alone < 120000) { if (/^(?:why(?: not)?|how come|how(?: do i do (?:that|it))?)$/i.test(t)) return word('This phone has never been linked to your Mac. On the Mac, open Olympus and say: pair my phone.'); if (/^(?:then )?(?:put|turn|shut|restart|lock|wake|open|close|start|quit)\b.*\b(?:it|there)\b/i.test(t)) return word('I cannot reach your Mac until it is paired. On the Mac, say: pair my phone.'); alone = -Infinity; }
    const fresh = last && now() - last.at < AFTER, here = phone(), named = ON.test(t) || NAMED.test(t);
    if (fresh && here && !named && (IT.test(t) || last.which && (WHICH.test(t) || /^[\w .()&'-]{2,80}\.\w{2,5}$/.test(t)))) return send((X) => on(X, t), 'it');
    if (here && !named && BACK.test(t) && now() - moved < 3600000) { moved = -Infinity; return send((X) => on(X, 'put them back'), 'back'); }          // the files he just had moved, even when he asked something else in between
    if (!named && (/\bmy (?:pc|windows)\b/i.test(t) || !PLACE.test(t) && !FILE.test(t))) return null;          // "to my pc as a text file" is for the PC
    // the phone's engine is asked which job it is: nothing is done by that. A sentence without "my Mac" in it goes over only when a Mac is paired
    if (here && !named && !(await paired())) return null;
    const q = t.replace(ON, 'on this computer'), which = async (s) => { const c = await OS.get('can?q=' + encodeURIComponent(s)).catch(() => null); return (c && c.ok !== false && c.tool) || ''; };
    let say = q, job = await which(q); if (!MINE.test(job) && here && !named) { say = `${q} on this computer`; job = await which(say); } if (!MINE.test(job)) return null;
    if (here && named && !(await paired())) { alone = now(); return nopair(); }
    if (job === 'mac_research') say = say.replace(AND, 'fill a folder with research about $1$2');          // "... and save it in a folder" alone reads as two jobs over there
    if (OWN.test(job) && (named || !here)) say = raw(text);          // his own words in a text or a note: with their question mark, and "the photos are on my Mac" stays whole
    return send((X) => X.say(say), job);
  }
  /** is that sentence a command of its own? The engine is asked, nothing is done by that */
  async function order(t) { const c = await OS.get('can?q=' + encodeURIComponent(t)).catch(() => null); return !!(c && c.ok !== false && c.tool && !c.weak); }
  async function ison() {
    if (!phone()) return word('Yes. You are on it.'); if (await direct()) return word('Yes. This browser reaches it directly.'); let R; try { R = await far(); } catch (e) { return null; }
    const s = R.state(), name = s.mac && s.mac !== 'Mac' ? s.mac : 'Mac'; if (!s.paired) { alone = now(); return word(NOPAIR); }
    const M = await R.remote(12000).catch(() => null); last = null; return word(M ? `Yes, your ${name} is on.` : `Your ${name} is not answering.${s.heard ? ` I last heard it at ${clock(s.heard)}.` : ''} It has to be awake, with Olympus open.`);
  }
  /** anybody else answered in between: "it" is theirs now, and a yes after that is not for the Mac any more */
  function note(text, r) { if (!r || r.team === 'mac' || r.hands === 'mac') return; last = held = null; }
  const can = () => (phone() ? near : onMac()), run = (tool, args) => send((X) => X.run(tool, args), tool);
  /** every mind may ask for these. What goes over is his own sentence or a name out of it; the Mac checks it again */
  function hands(H) {
    const add = (t) => H.add({ team: 'mac', ready: can, missing: NOPAIR, private: true, ms: 80000, step: 'On your Mac', ...t, run: async (a, env) => { const r = await t.run(a, env); return r.pending ? { ...r, pending: { text: r.text, commit: () => hear('yes'), cancel: () => hear('no') } } : r; } });
    add({ name: 'mac_do', does: 'Does a thing on his Mac in his own words: music and volume, windows side by side, screenshot, notes, reminders, calendar, files and folders, tabs, lock, sleep, Discord, FaceTime, a text ready to send.', args: { what: 'the order, in his own words' }, check: ['what'], hear: /\b(?:mac(?:book)?|screen ?shot|windows?|volume|playlist|apple (?:notes|music|reminders|calendar)|clipboard|downloads|desktop|facetime|spotify)\b/i, will: (a) => `On your Mac: ${a.what}`, run: (a, env) => { const s = clean(env && env.said); return run('mac_do', { text: !s || ` ${plain(s)} `.includes(` ${plain(a.what)} `) ? a.what : s.slice(0, 1000) }); } });          // a mind may cut a piece out of his sentence, never write its own
    add({ name: 'mac_open_app', does: 'Opens an app on his Mac, or brings it to the front.', args: { app: 'the name of the app, as he said it' }, check: ['app'], hear: /\b(?:open|launch|start|focus|switch to)\b.*\b(?:app|mac(?:book)?)\b/i, will: (a) => `Open ${a.app} on your Mac`, step: 'Opening', run: (a) => run('app_open', { app: a.app }) });
    add({ name: 'mac_slow', does: 'Says what slows his Mac down now and what helps.', reads: true, hear: /\b(?:slow|slowing|laggy|hot|loud|memory|ram|cpu)\b.*\bmac(?:book)?\b|\bmac(?:book)?\b.*\b(?:slow|slowing|laggy|hot|loud|memory|ram|cpu)\b/i, run: () => run('mac_slow', {}) });
    add({ name: 'mac_windows', does: 'Says which windows and apps are open on his Mac.', reads: true, hear: /\b(?:what|which)\b.*\b(?:open|running)\b.*\bmac(?:book)?\b/i, run: () => run('windows_list', {}) });
  }
  try { const g = globalThis; g.JMAC = { near: can, run, hear }; if (g.JHANDS && g.JHANDS.add) hands(g.JHANDS); } catch (e) { /* the page works without it */ }
  if (phone()) paired();
  return { hear, note, hands };
}
