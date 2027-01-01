// LOCAL: an AI that lives in this browser, no key, nothing leaves the device. Rules: ./index.js. The brain is ../local/index.js (window.JLOCAL); this file only knows his sentences:
//   1. the brain itself: "turn on the brain on this device", "is it ready", "stop the download", "use the best one", "turn it off", "remove the brain from this device"
//   2. "ask the brain on this device ...", "between us: ..." = answered here and nowhere else, key or no key
//   3. without a key: the open questions nobody before it knew (ideas, words to write, advice, explain, why) and what follows them ("shorter", "why", "make it funnier")
// Not his: his own numbers, pages and orders, and whatever changes by the day (news, prices, weather, scores): a brain without the internet cannot know those, so it does not guess.
import { start } from '../local/index.js?v=1';
import { byId, size } from '../local/models.js?v=1';
const LEAD = /^(?:(?:hey|hi|ok|okay|please|jarvis|so|and|now|can you|could you|would you|will you)\b[ ,]*)+/i, clean = (t) => String(t || '').replace(/[’‘]/g, "'").replace(/\s+/g, ' ').trim().replace(LEAD, '').replace(/[ .!?]+$/, '');
const HERE = "(?:this|the|my) (?:device|phone|iphone|mac|macbook|computer|laptop|pc|browser)", BRAIN = `(?:(?:the |your |my |a |that )?(?:(?:offline|local|on-?device|built-?in|private|second) (?:brain|ai|mind|model)|(?:brain|ai|mind|model) (?:on|for|in|from|off) ${HERE})|${HERE}'s (?:own )?(?:brain|ai))`;
const rx = (s) => new RegExp(`^(?:${s})(?: (?:now|please|again|then|jarvis|sir))*$`, 'i');
const ON = rx(`(?:turn|switch) on ${BRAIN}|(?:turn|switch) ${BRAIN} on|(?:download|install|get|start|load|set up|put|wake up|wake) ${BRAIN}|(?:put|install|download) (?:a|the|your) (?:brain|ai|mind|model) (?:on|onto|in|for) ${HERE}`);
const OFF = rx(`(?:turn|switch) off ${BRAIN}|(?:turn|switch) ${BRAIN} off|(?:stop using|disable|unload) ${BRAIN}`), GONE = rx(`(?:remove|delete|uninstall|erase|get rid of|throw away) ${BRAIN}(?: from ${HERE})?|(?:remove|delete|take) (?:the|your) (?:brain|ai|model) (?:off|from) ${HERE}`);
const HOW = rx(`(?:is|are) ${BRAIN} (?:on|ready|there|working|done|installed|loaded|awake|running)(?: yet)?|(?:how is|how's|what about|how far is|where is) ${BRAIN}(?: download)?|(?:do you|can you) (?:work|think|answer)(?: me)? (?:offline|without (?:the )?internet|without a key)|how big is ${BRAIN}|what is ${BRAIN}`), HALT = rx(`(?:stop|cancel|pause) (?:the |that |this )?(?:brain |ai |model )?download(?:ing)?(?: ${BRAIN})?`), SIZE = /^(?:use|take|switch to|get|download|install) the (quick|small|smart|middle|medium|best|big|biggest|smallest) (?:one|brain|model)$/i;
const ASKIT = new RegExp(`^(?:ask|use) ${BRAIN}(?: to| about|,|:)? (.{3,})$`, 'i'), SECRET = /^(?:(?:just )?between us|(?:this is )?(?:private|confidential|off the record)|answer (?:this |me )?(?:privately|offline|on this (?:device|phone|computer|mac)))\s*[,:.-]+ ?(.{3,})$/i;
const YES = /^(?:yes|yep|yeah|yup|sure|ok|okay|do it|go ahead|go for it|please do|download it|get it)(?:[ ,]+(?:please|do it|go ahead|sir|jarvis|thanks))*$/i, NO = /^(?:no|nope|nah|don't|cancel|stop|leave it|never ?mind|not now|later)(?:[ ,]+(?:thanks|thank you|jarvis))*$/i;
// what a brain without the internet cannot know, and what is a hard fact a small one gets wrong
const FRESH = /\b(?:today'?s?|tonight|yesterday|tomorrow|right now|latest|newest|current|currently|these days|news|headlines?|weather|forecast|temperature|scores?|standings?|who won|who is winning|price|prices|cost of|stocks?|bitcoin|crypto|exchange rate|interest rates?|near me|nearby|open now|showtimes?|traffic|president|prime minister|ceo|20(?:2[5-9]|[3-9]\d)|this (?:week|weekend|month|season|year)|last (?:night|week|weekend|month)|next (?:game|match|season))\b/i;
const FACT = /^(?:who|when|where|whose|which (?:country|city|year|team|president|king|player|actor)|how (?:many|much|tall|old|far|long|big|deep|high|heavy|fast|hot|cold)|what (?:year|day|date|time|country|city|language|currency|is the (?:capital|population|distance|height|weight|speed|name|number|date|boiling|melting|atomic|largest|biggest|tallest|longest|smallest)))\b/i;
const MAKE = /^(?:write|draft|compose|rewrite|reword|rephrase|proofread|translate|summari[sz]e|sum up|brainstorm|come up with|think of|invent|imagine|explain|describe|teach me|help me (?:write|understand|decide|think|word|say|phrase|come up)|give me (?:\w+ ){0,3}?(?:ideas?|tips|advice|reasons?|ways|examples?|names?|titles?|lines?|pep talk|arguments?)|tell me (?:a story|a joke|a riddle|about|why|how|what you think)|convince me|argue|debate|pretend|play (?:the )?devil's advocate|make up|what do you think|what would you|what if|why (?:do|does|did|are|is|was|were|don't|can't|would|should)|how (?:do|does|did|would|should|can|could) (?:you|i|we|one|people|a|an|the|it)|is it (?:better|worth|smart|wise|normal|bad|good|ok|okay|rude|true|weird)|should (?:i|people|you)|pros and cons|compare|what(?:'s| is| are) (?:a|an|the (?:difference|point|best way|meaning|purpose|idea))|what does .{2,60} mean)\b/i;
/** never from memory: a trade or a bet to take, people and firms to contact, addresses and numbers: a small brain would make them up */
const NEVER = /\b(?:trad(?:e|es|ing)|futures?|contracts?|positions?|entry|entries|stop ?loss|long or short|go (?:long|short)|options? (?:play|trade)|invest(?:ing|ment|ments)?|bets?|parlays?|leads|prospects|companies to|businesses to|phone numbers?|email address(?:es)?|address of|websites? (?:for|to|of))\b/i;
/** something to DO: this brain has no hands here, so it may not sound as if it did it */
const DOES = /^(?:please |can you |could you |will you |ok |now |and )*(?:open|close|call|dial|text|message|send|e-?mail|post|publish|buy|sell|order|pay|book|reserve|delete|remove|add|put|set|start|stop|pause|resume|cancel|turn|switch|play|remind|schedule|move|rename|save|log|track|update|install|download|upload|search|look up|google|find|check|show|read|scan|click|type|run|arm)\b/i;
const FUN = /^(?:roast me|(?:give|tell|ask) me (?:a|another|one|some|something)(?: \w+){0,2} ?(?:riddles?|jokes?|puns?|trivia(?: question)?|fun facts?|poems?|stor(?:y|ies)|brain teasers?|limericks?|compliment|challenge|topic)|make (?:me )?(?:a|an|some|up) (?:\w+ )?(?:haiku|poem|limerick|rap|song|story|joke|speech|toast|caption|slogan|recipe)\b.*|plan (?:me )?(?:a|an|the|my) (?:\w+ )?(?:weekend|trip|day out|date|party|vacation|holiday|evening|road trip|picnic|dinner|itinerary)\b.*|what (?:movie|film|show|book|song|game|gift|sport|hobby|language|instrument|podcast)s? should i\b.*|what should i (?:say|write|cook|wear|watch|read|bring|name|get (?:my|him|her|them|a))\b.*|what would happen if\b.*|what(?:'s| is) your (?:opinion|take|view) (?:on|of)\b.*|(?:is|are) .{2,40} (?:bad|good|safe|healthy|dangerous|worth it|overrated|harmful)(?: for (?:you|me|kids|dogs|cats|people|your \w+))?|can (?:dogs|cats|you|people|humans|i) (?:eat|drink|mix|freeze|reheat|use|wash)\b.*|recommend .+|suggest .+|pros and cons\b.*|difference between\b.*)$/i;
const MORE = /^(?:(?:make (?:it|that) |a (?:bit|little) |much |even )*(?:shorter|longer|funnier|simpler|nicer|warmer|ruder|politer|more \w+|less \w+|better)(?: please)?|(?:but )?why(?: (?:is that|not|so))?|how so|go on|continue|keep going|and then|tell me more|more|more detail|(?:another|one more)(?: one)?|again|try again|(?:say|put|write) (?:it|that) (?:again|differently|another way|in .{2,30})|(?:explain|simplify) (?:it|that)(?: .{2,40})?|(?:in|now in) (?:one sentence|plain words|plain english|spanish|english|two lines)|give me (?:an example|another|more|two more|three more)|what do you mean(?: by that)?|like what|for example|are you sure|really|what else|turn (?:it|that) into .{3,40}|make (?:it|that) .{3,50}|add .{3,60} to it|rewrite (?:it|that)(?: .{2,40})?|which (?:one )?(?:would you (?:pick|choose|take)|is (?:best|better)))$/i;
const HIS = /\b(?:my (?:accounts?|bots?|trades?|trading|balance|payouts?|planner|list|tasks?|calendar|reminders?|bills?|notes?|files?|email|mail|inbox|leads?|clients?|week|day|schedule|goals?|numbers|dashboards?|pages?)|atlas|zlarior|lit|mffu|kalshi|olympus|ninjatrader|keep-?alive|nq|mnq|payouts?|drawdown|agency|jarvis)\b/i;

export function create({ OS, W = typeof window === 'undefined' ? null : window, brain = null, now = Date.now } = {}) {
  let L = brain; if (!L && W && W.document) try { L = start(W); } catch (e) { L = null; } if (!L) return { hear: async () => null, note() {} };
  let held = null, asked = -1e9; const J = () => (W && W.JARVIS_SMART) || null, smart = () => { try { return !!(J().status().smart || {}).active; } catch (e) { return false; } }, refused = (t) => { try { return !!J().refuses(t); } catch (e) { return false; } };
  const word = (text, x) => ({ text, say: text, intent: 'local_brain', src: 'ear', from: 'This device', private: true, links: [], ...(x || {}) }), fire = (n, detail) => { try { W.dispatchEvent(new W.CustomEvent(n, { detail })); } catch (e) { /* no page */ } };
  const tell = (text, why) => fire('jarvis:notice', { key: `brain-${now()}`, text, why, ask: '' });
  if (W && W.document) import('../local/panel.js?v=1').then((m) => m.mount(L, W)).catch(() => { /* the card in Settings is missing; his words still work */ });
  try { if (W && W.JHANDS) W.JHANDS.add({ name: 'think_on_this_device', team: 'local', does: 'Answers a private question with the AI on this device, so that nothing leaves it.', args: { question: 'his question, in full' }, ask: 'never', hear: /\b(between us|privately|private|offline|on this device)\b/i, reads: true, private: true, ms: 60000, step: 'Thinking on this device', ready: () => L.state === 'ready', run: async (a) => (await L.reply(a.question, {})) || { ok: false, text: 'The brain on this device did not answer.' } }); } catch (e) { /* the list is not there */ }

  const how = () => {
    const s = L.status(), o = s.own, b = s.browser, kept = o.kept.map(byId).filter(Boolean)[0];
    if (o.state === 'loading') return o.phase === 'load' ? 'It is here and waking up now.' : `It is on its way: ${Math.round(o.p * 100)} percent of ${size(o.mb)}.`; if (b.state === 'loading') return `${b.name} is fetching it: ${Math.round(b.p * 100)} percent.`;
    if (o.state === 'ready' || b.state === 'ready') return `Yes. ${o.state === 'ready' ? `The brain I keep here is on (${o.name}, ${size(o.mb)})` : `${b.name}'s own brain is on`}. It works without a key and without the internet, and nothing you say leaves this device. What it does not have is today's news, prices or your numbers.`;
    if (o.state === 'failed') return o.why; if (s.state === 'none') return `Not on this device. ${o.why}`; return `It is off. Say "turn on the offline brain": ${kept ? 'its files are already here.' : `one download of ${size(best().mb)}, and then I can talk without a key and without the internet.`}`;
  }, best = () => { const O = L.own.offers(); return O.find((x) => x.best) || O[0]; };
  /** his yes came: it starts, he can go on talking, and hears when it is there */
  function fetchIt(id) { const m = byId(id); L.own.turnOn(id).then((ok) => (ok ? tell('The brain on this device is ready.', 'It answers without a key now, and nothing you say leaves this device.') : L.own.why && tell('The brain on this device did not start.', L.own.why))); return word(`It is coming, ${size(m.mb)}. Keep this page open; you can go on talking, and I tell you when it is ready.`); }
  async function on(id) {
    await L.ready; const s = L.status(); if (L.state === 'loading') return word(how()); if (!id && L.state === 'ready') return word(how());
    if (!id && s.browser.state === 'off' && s.kind !== 'iphone') { const b = L.browser.turnOn().catch(() => false), ok = await Promise.race([b, new Promise((f) => setTimeout(f, 4000, 'later'))]); if (ok === true) return word(`Done. ${s.browser.name}'s own brain answers now, and nothing you say leaves this device.`);
      if (ok === 'later') { b.then((y) => (y ? tell('The brain on this device is ready.', 'It answers without a key now, and nothing you say leaves this device.') : tell('The brain on this device did not start.', 'The download stopped. Say "turn on the brain on this device" to go on.'))); return word(`${s.browser.name} is fetching its own brain now. Keep this page open; you can go on talking, and I tell you when it is ready.`); } }          // the browser has one already: no download of ours
    if (L.own.state === 'none') return word(L.own.why); const O = L.own.offers(), m = id ? O.find((x) => x.id === id) : byId(s.own.model) && O.find((x) => x.id === s.own.model) || best(); if (!m) return word(`That one is too big for this device. The one that fits is "${best().name}", ${size(best().mb)}.`);
    if (await L.own.has(m.id)) return fetchIt(m.id); held = { id: m.id, at: now() }; const q = `Shall I get it, one download of ${size(m.mb)}? It stays on this device${/iphone|ipad|android/.test(s.kind) ? ', comes best over Wi-Fi,' : ''} and you can remove it any time.${m.note ? ' ' + m.note : ''}`; return word(q, { intent: 'local_ask', pending: { summary: q, label: `Get it, ${size(m.mb)}` } });
  }
  /** his sentences about the brain itself: they are done at once, with every kind of brain */
  async function about(t) {
    if (held && now() - held.at > 120000) held = null; if (held && YES.test(t)) { const id = held.id; held = null; return fetchIt(id); } if (held && NO.test(t)) { held = null; return word('Left as it is.'); }
    const z = SIZE.exec(t); if (z && sizeIsMine(t)) return on(/quick|small/i.test(z[1]) ? 'small' : /best|big/i.test(z[1]) ? 'big' : 'mid');
    if (ON.test(t)) { asked = now(); return on(); } if (HALT.test(t) && L.own.state === 'loading') { L.own.stop(); return word('Stopped. What already came is kept, so it goes on from there next time.'); }
    if (OFF.test(t)) { L.own.turnOff(); if (L.browser.state === 'ready') L.browser.turnOff(); return word('It is off. Its files stay here for next time.'); }
    if (GONE.test(t)) { const mb = L.own.kept.map(byId).filter(Boolean).reduce((n, m) => n + m.mb, 0), n = await L.own.remove(); return word(n ? `Removed. ${size(mb || L.own.mb || 0)} are free again.` : 'There is nothing of it on this device.'); }
    if (HOW.test(t)) { await L.ready; return word(how()); } return null;
  }
  const stream = (op) => (text, done) => { const d = { text, done: !!done }; if (op && typeof op.onWords === 'function') try { op.onWords(d); } catch (e) { /* the page's fault */ } fire('jarvis:words', d); };
  /** the question to the brain, the words while they come, never longer than the one who asks will wait */
  const told = (q) => { try { return W.JABOUT ? W.JABOUT.about(q) : null; } catch (e) { return null; } };
  async function think(q, op, x = {}) {
    await L.ready; if (L.state !== 'ready') return null; fire('jarvis:step', { text: L.own.state === 'ready' && !L.own.awake && L.browser.state !== 'ready' ? 'Waking the brain on this device' : 'Thinking on this device' });
    const A = told(q);          // what he told JARVIS about himself (extra/memory.js): here even the lines that never leave may be read
    const out = stream(op), r = await L.reply(q, { onWords: (t) => out(t), signal: op && op.signal, facts: (!x.out && A && A.stays) || [], known: (A && A.mayGo) || [], within: (op && op.late) || 18500 }); if (r) out(r.text, true); return r && x.secret ? { ...r, private: true } : r;
  }
  /** what he says to the brain here and to nobody else */
  async function aside(t, op) {
    const m = ASKIT.exec(t) || SECRET.exec(t); if (!m || refused(m[1])) return null; await L.ready;
    const r = await think(m[1], op, { secret: true }); if (r) sec = now(); return r || word(L.state === 'ready' ? 'The brain on this device did not manage that one. Ask it once more.' : `I keep that here, and the brain on this device is not on, so nobody has read it. ${L.state === 'none' ? L.own.why : 'Say "turn on the offline brain".'}`);
  }
  /** a dead end ("that takes the smart brain", kept private, a source that is down): the last word before he hears it. Called by the page (jarvis-plus.js), never for an errand, his numbers, the news or a hard fact a small brain gets wrong */
  let fell = { q: '', at: 0 };
  async function rescue(text, op, was, out = false) {
    if (!plainAsk(op) || refused(text)) return null; const t = clean(text); if (t.length < 3 || t.length > 4000 || DOES.test(t) || NEVER.test(t) || FRESH.test(t) || (fell.q === t && now() - fell.at < 90000)) return null;
    await L.ready; if (L.state !== 'ready' || (FACT.test(t) && L.grade < 2)) return null; if (HIS.test(t)) { const A = told(text); if (!A || !((out ? [] : A.stays || []).length + (A.mayGo || []).length)) return null; }          // about his own things only with his own lines in front of it
    return think(text, { ...(op || {}), late: 43000 }, { secret: !!was && was.intent === 'kept_private', out });
  }
  /** the page's short way in (jarvis/front.js near): a bare question gets the same door as rescue, and the page's kind of words. He who brings his own instructions (a system message) or raw asks the brain itself */
  const ask0 = L.ask; if (ask0) L.ask = (M, o = {}) => { const z = Array.isArray(M) && M.length ? M[M.length - 1] : null; if (!z || z.role !== 'user' || o.raw || o.max || M.some((m) => m && m.role === 'system')) return ask0(M, o); return rescue(z.content, { onWords: o.onWords, signal: o.signal }, null, true); };          // out: its answer may be read elsewhere later, so nothing that never leaves goes in
  L.rescue = rescue;
  const tried = async (t, text, op) => { const r = await think(text, op); if (!r) fell = { q: t, at: now() }; return r; };          // it had its chance: not the same wait twice
  /** what belongs to this brain alone: his word about it, "between us: ...", a "yes" to its own question, "make it shorter" about a secret. The page asks this BEFORE any AI with a key hears him (jarvis-plus.js J.ask), or the secret would go out */
  const sizeIsMine = (t) => /(?:brain|model)$/i.test(t) || !!held || now() - asked < 180000;          // "the best one" is about this brain only while he talks about it
  let sec = 0; const secretLast = (t) => sec && now() - sec < 600000 && !!(L.last && L.last.local) && MORE.test(t);
  L.mine = (text) => { const t = clean(text); return !!t && ([ON, OFF, GONE, HOW, HALT, ASKIT, SECRET].some((x) => x.test(t)) || (SIZE.test(t) && sizeIsMine(t)) || (!!held && now() - held.at < 120000 && (YES.test(t) || NO.test(t))) || secretLast(t)); };
  const plainAsk = (op) => !(op && (op.exact || (op.images && op.images.length)));
  return {
    late: 60000,
    /** before anything else hears it: his word about the brain, and what stays between the two of them */
    async first(text, op) { if (!plainAsk(op) || refused(text)) return null; const t = clean(text); if (!t || t.length > 2000) return null; return (await about(t)) || (await aside(t, op)) || (secretLast(t) ? think(text, op, { secret: true }) : null); },
    async hear(text, op) {
      if (!plainAsk(op)) return null; const t = clean(text); if (!t || t.length > 4000) return null; const a = (await about(t)) || (await aside(t, op)); if (a) return a;
      await L.ready; if (L.state !== 'ready' || smart() || refused(text)) return null;          // with a key the mind with the key answers; BRAIN asks JLOCAL itself when that one is silent
      const z = L.last, follows = z && z.local && now() - z.at < 600000 && MORE.test(t); if (follows) return tried(t, text, op);
      const H = (J() || {}).human || null, asks = MAKE.test(t) || FUN.test(t) || !!(H && ((H.minds && H.minds(t)) || (H.world && H.world(t)))); if (!asks || HIS.test(t) || NEVER.test(t) || (FRESH.test(t) && !/^(?:write|draft|compose|rewrite|translate|proofread|summari[sz]e)\b/i.test(t)) || (FACT.test(t) && L.grade < 2)) return null;
      return tried(t, text, op);
    },
    note(text, r) { if (held && !(r && r.intent === 'local_ask')) held = null; L.note(text, r); },          // he went on to something else: a later "yes" is not a yes to the download
  };
}
