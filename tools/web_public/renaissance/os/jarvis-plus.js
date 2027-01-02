/* What JARVIS can do more of when the core runs on this computer (core/server.py; os.js mounts it on more.html). docs/os/MIND.md
 *   any question     what the page cannot answer goes to the core (core/brain.py); open questions go there first, his own numbers stay with the page
 *   the talk         the thread, small talk, his day and his home are the page's own (jarvis/human.js: J.mine); the page hears what the engine said (J.heard), so "that" is always the last thing said;
 *                    "do it" is the thing just offered (J.human.offered), whoever does it. With a free key on, the page's mind goes first and the engine only does what it knows for certain (docs/os/brief/MIND_FIRST.md)
 *   my screen        "look at my screen": his Yes, the browser's own chooser, ONE still picture, the sharing ends at once, then Claude reads it
 *   two claps        one switch. The computer's own listener where it can (core/tools_mac.py: claps_on, claps_off), then this page never opens the microphone for it;
 *                    else this page listens while it is open. Off until he turns it on; the sound is measured here and never kept or sent
 *   simulations      the core works them out, the page's own glass draws them; a second picture (risks, months) is one tap away
 * mount(room, OS) -> { ask, look, claps }     OS = window.OS (os.js): run(tool, args), post(path, body)     Tests: tests/test_core_mind.cjs */
const D = globalThis.document, $ = (id) => D.getElementById(id), KEY = 'jarvis.claps';

/* ------------------------------------------------------------------ two claps. A clap = a sudden, bright, short burst; speech, music and a door are none of those together */
export const CLAP = { frame: 0.02, peak: 0.16, over: 7, bright: 0.24, gone: 0.09, left: 0.32, min: 0.12, max: 0.75, quiet: 0.45, rest: 2 };
/** feed(samples, seconds) for every frame of about 20 ms -> true when the second clap has rung out. The numbers above: loudest sample; times louder than the room;
 *  share of fast change (bright); after `gone` seconds at most `left` of it is there; between `min` and `max` seconds apart; then `quiet` seconds of silence (a third clap = applause) */
export function claps(C = CLAP) {
  let floor = 0.004, last = 0, hit = null, one = 0, two = 0, off = 0;
  return function feed(x, t) {
    let e = 0, d = 0, peak = 0; for (let i = 0; i < x.length; i++) { const v = x[i]; e += v * v; if (i) d += (v - x[i - 1]) ** 2; const a = Math.abs(v); if (a > peak) peak = a; }
    const rms = Math.sqrt(e / x.length), bright = e ? Math.sqrt(d / e) : 0, sudden = last < peak * 0.25; let woke = false;
    if (hit && t - hit.t >= C.gone) { if (rms < hit.rms * C.left) { if (two || !one || hit.t - one > C.max) { one = hit.t; two = 0; } else if (hit.t - one >= C.min) two = hit.t; } else { one = two = 0; off = t + 0.3; } hit = null; }
    if (!hit && t > off && peak > C.peak && peak > floor * C.over && sudden) { if (two) { one = two = 0; off = t + C.rest; } else if (bright > C.bright) hit = { t, rms }; else { one = 0; off = t + 0.3; } }
    if (two && !hit && t - two > C.quiet) { woke = true; one = two = 0; off = t + C.rest; }
    if (!hit) floor += (rms - floor) * (rms > floor ? 0.02 : 0.2); last = rms; return woke;
  };
}
async function clapEar(onWake, busy) {
  const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: false, autoGainControl: false } }), A = new (window.AudioContext || window.webkitAudioContext)(), n = A.createAnalyser(); await A.resume().catch(() => {});
  n.fftSize = 2 ** Math.round(Math.log2(A.sampleRate * CLAP.frame)); const x = new Float32Array(n.fftSize), feed = claps(); A.createMediaStreamSource(s).connect(n);
  const tick = setInterval(() => { n.getFloatTimeDomainData(x); if (feed(x, A.currentTime) && !busy()) onWake(); }, CLAP.frame * 1000);
  return () => { clearInterval(tick); s.getTracks().forEach((t) => t.stop()); A.close(); };
}

/* ------------------------------------------------------------------ one still picture of the screen he picks */
export async function still(media = navigator.mediaDevices) {
  const s = await media.getDisplayMedia({ video: { frameRate: 5 }, audio: false }), v = D.createElement('video'); v.muted = true; v.playsInline = true; v.srcObject = s;
  try { await v.play(); await new Promise((ok) => setTimeout(ok, 350)); const c = D.createElement('canvas'); c.width = v.videoWidth; c.height = v.videoHeight; c.getContext('2d').drawImage(v, 0, 0); return await new Promise((ok) => c.toBlob(ok, 'image/png')); } finally { s.getTracks().forEach((t) => t.stop()); v.srcObject = null; }
}

/* ------------------------------------------------------------------ who answers what */
const SCREEN = /\b(look at|see|read|check|what(?:'s| is) on|show you)\b.{0,16}\b(my|this|the) (screen|monitor|display)\b/i;
const CORE = /\bsimulat|\bclaps?\b|\b(my|quiz|flash) ?cards?\b|\bcards (about|on)\b|\b\d{1,2} ?(%|percent) sure\b|\bmy guess(es)?\b|\bpoke holes\b|\bargue against\b|\bcall(ing)? worth\b|\bread this\b.*:|\bask (claude|gpt|chat ?gpt)\b|\b(odds|chances?|probability) (of|that)\b.*\b(heads|tails|coins?|flips?|dice|rolls?|six|in a row|streak)\b|\bthink (hard|deep\w*)\b/i;
const OPEN = /^(why|how (do|does|did|is|are|can|could|would|to|many|much|long|old|far|big|tall)|who|what (is|are|was|were|does|did|if|happens|causes)|what's|where|when (did|was|were|is)|explain|write|draft|compare|translate|summari[sz]e|teach me|tell me (about|how|why)|give me|help me|is it|is there|can (a|you)|could|should|which|define)\b/i;
const HIS = /\b(my|mine|our|i|we|me|us|accounts?|atlas|zlarior|lit|rapids?|evals?|payouts?|mffu|bots?|trad(e|es|ing)|nq|mnq|vix|gamma|cpi|fomc|fed|nfp|levels?|session|leads?|clients?|agency|planner|tasks?|reminders?|calendar|today|tonight|tomorrow|time|date|weather|page|olympus|jarvis|friday|edith|kalshi|stop|yes|no|send it)\b/i;
const DO = /^(please |jarvis,? |hey )*(add (a )?task|(start|stop|end|pause|resume|cancel|retry|new|create)\b.*\b(mission|focus|project)\b|focus (on|for|session)\b|\d+[ -]?min\w* (of )?focus|launch \w|(clean|tidy|organi[sz]e)( up)? my\b|(run|check) .* (connection|in|on) \w|(draft|write|prepare)\b.*\bproposal\b|(find|look for|search for)\b.*\b(paid work|online work|freelance|gigs)\b|take a (screenshot|picture of my screen))/i;      // an action: the core has the tools for it
const PAGE = /^(please |jarvis,? |hey )*(open|go to|take me to|show me the page)\b|\b(weather|forecast|temperature|rain|balances?|payouts?|room to|drawdown|levels?|vix|gamma|premarket|session|bitcoin|btc|eth|kalshi|price of|(?<!world )news|cpi|fomc|nfp)\b|\b(how|what|where) (is|are|did|do) (my |the )?(accounts?|bots?|atlas|zlarior|lit|rapids?|evals?|50k|25k|trading)\b/i;
// with a key on: what the engine does at once (a timer, a task, a list, music), and what an AI that follows the talk does better than a rule for one sentence
const SURE = /^(task_|timer_|alarm|ring_|snooze|stopwatch|music|volume|brightness|list_|shopping_|undo_last|stop_|hold_|focus_|habit_|note_(write|to_task)|event_|appointment|forget|remember|person_add|birthday_set|bill_|money_(in|out)|goal_(set|count)|remind|routine_|talk_back|silent|quiet_|claps|pc_|mac_|bar_|guess_|cards?_|track_|watch_(on|end|for|site)|income_(search|mission)|claps_)/;
/** his day in one go: on a phone the page's own brief (recall.js, watch.js, human.js) says it, never the engine's report of missing connections */
const BRIEFS = /^\W*(?:(?:hey|hi|ok|okay|jarvis|and|so|now|please|alright)[, ]+)*(?:(?:please )?brief me|(?:give me |do |read me )?(?:my |the |a )?(?:(?:morning|evening|daily|night) )?(?:brief|briefing|rundown)|good ?(?:morning|night|evening)|run me through (?:my |the |this |next )?(?:day|today|tomorrow|week|morning|evening)|what did i miss|catch me up|what happened while i was \w+)\b[^,;:]{0,24}$/i;
const FIRST = /^\W*(?:(?:ok|okay|now|and|so|please|jarvis|hey|then)[, ]+)*(?:call|dial|ring|directions|navigate|the way|stop talking|be quiet|shut up|undo|play|pause|resume)\b/i, TALLY = /^(answer_rate|mission_\w+)$/;          // done at once, by the engine: never a question for an AI. TALLY = tools that take a bare "good" or "how did I do" for theirs
const SOFT = /_compare$|^(plain_word|word_meaning|short_word|computer_stats|answer_rate|review_changes|practice_call|pitch_\w+|openers|mail_rewrite|mail_write|message_write|letter_make|text_tap|mission_(stop|attach|add)|first_what|one_thing|next_up|our_prices|estimate_work|say_\w+|critique|recipe|wear|feeling|hurry|risk_check|opinion_check|poke_holes|quote_make|proposal_draft|file_under|ask_anything|web_ask)$/;
const LEANS = /^\W*(\w+\W+){0,6}\w*\W*$/, POINTS = /\b(it|its|that|this|those|these|them|they|ones?|same|again|instead|why|first|second|too)\b/i;
export const LOST = (r) => !r || !r.text || r.src !== 'human' && /^(no_answer|ai_down|assistant_offline|search|unknown|cant|empty|fallback|tool_error|no_page)$/.test(r.intent || '') || r.src !== 'human' && /^Closest I have/.test(r.text);
/** the page gave up on it in its own words, and it is not about his live numbers: the engine may still know */
/** the engine knows the sentence and has nothing written down for it: on a phone the page may still know (his Planner, the lead list, his notes live there) */
export const BARE = (/^(0 |No (?!AI)[\w ]{2,30} (yet|here|on file)|No (calendar|mailbox|payment|lead|note|task)|There is no |Nobody |From here I cannot see|Your list is empty|Nothing (is |on |saved |that matters )|I have no )/);
/** the clock, his bots, his accounts, his trades, "stop": whole sentences only, so "what time is it in Tokyo" or "how are my accounts compared to last year" still goes its own way */
export const ONHAND = new RegExp('^(?:(?:hey|ok|okay|so|and|yo|jarvis|please|tell me|show me|give me|check) )*(?:' + [
  '(?:whats|what is) the time(?: is it)?|what time (?:is it|it is)|time', 'stop(?: it| that| talking)?|enough|thats enough|shut up', '(?:is|are) (?:my |the |our |all )*(?:bots?|it) (?:on|off|running|up|working|live|alive|armed|ok|okay|connected|awake)',
  '(?:how|whats|what|how much) (?:are|is|s|about|do)? ?(?:my |the |our |all |all my )*(?:accounts?|balances?|evals?)(?: doing| looking| at| balances?)?', '(?:my |the )?(?:accounts?|balances?)', '(?:whats|what is|hows|how is|how much is(?: in)?) (?:my |the )?(?:balance (?:on|of|in) )?(?:my |the )?(?:atlas|zlarior|rapid|25k|50k|builder)(?: (?:account|funded|balance|at|doing|now))*',
  'how much room (?:do i have|is there|have i got|is)(?: left)?(?: (?:on|in) (?:my |the )?(?:atlas|zlarior|rapid|25k|50k|builder)(?: account| funded)?)?', '(?:did|have) (?:i|we|the bots?) (?:trade|traded|take a trade|taken a trade|make a trade|take any trades?)(?: anything)?', 'any trades', '(?:when is|whens|when are|whats|how far (?:is|am i from)) (?:my |the )?(?:next |first )?(?:payouts?|payday)',
].join('|') + ')(?: (?:right now|now|today|tonight|still|yet|at the moment))*(?: (?:jarvis|sir|please))*$');
export const GAVE_UP = (q, r) => LOST(r) || (!PAGE.test(q) && /\bI will not guess\b|I cannot see your Planner/.test(r.text));
const firstWords = (t, n = 420) => { const s = String(t || ''); if (s.length <= n) return s; const c = s.slice(0, n), i = Math.max(c.lastIndexOf('. '), c.lastIndexOf('.\n')); return i > 80 ? c.slice(0, i + 1) : c; };

export function mount(room, OS) {
  const J = window.JARVIS_SMART; if (!J) { return new Promise((ok) => addEventListener('jarvis:smart', () => ok(mount(room, OS)), { once: true })); } if (J.plus) return J.plus;
  const here = OS.phone ? 'phone' : 'computer', page = (J.page || J.ask).bind(J), halt = J.stop.bind(J), step = (text) => dispatchEvent(new CustomEvent('jarvis:step', { detail: { text } }));
  let noAi = 0; const aiOn = () => !noAi && !!((J.status() || {}).smart || {}).active;          // noAi: the mind could not take this sentence, so the ears do it as if there were no key
  let by = 'core', held = null, extra = null, stopNow = null, ear = null, soon = 0;
  // WHICH ONE? (jarvis/which.js, 2027-01-02): "kill it" about a spider dropped his dentist. Whoever wants to drop, finish or move a task for a sentence with only "it" passes this gate first; danger stays before it
  let hisNow = '', alone = null;          // his own sentence that is being answered, and what was answered while the gate's file was not there
  /** no gate yet (a slow or broken line): "cancel that", "move it to 5" only right after an answer about a thing of his. Otherwise by name */
  const noGate = (t) => { const x = String(t || '').toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/^(?:(?:please|ok|okay|no|nah|so|and|just|jarvis|sir|can you|could you|actually)[, ]+)+/, '').replace(/[\s.!?]+$/, ''); if (!alone || alone.did || alone.pending || /^(?:studio|thread|act|hands)$/.test(alone.src || '') || !/^(?:(?:cancel|delete|remove|drop|kill|scrap|scratch|erase|get rid of|lose|finish|complete) (?:it|that|this|them|those|that one|this one)(?: please| now)?|(?:move|push|reschedule|shift|postpone|change|make|put|bump) (?:it|that|this|them) (?:back |up |to |for |on |till |until |at )*(?:\d|noon|midnight|today|tonight|tomorrow|next|(?:an?|half an) (?:hour|day|week)|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b.*)$/.test(x)) return null; const q = 'Which one do you mean, sir? Say its name, and I do that one only.'; return { text: q, say: q, intent: 'which', src: 'ear', from: 'This phone', links: [], private: true }; };
  const which = Promise.all([import('../../jarvis/which.js'), import('../../jarvis/plain.js?v=8')]).then(([m, P]) => { const X = m.createWhich({ run: OS.run, say: OS.say, get: OS.get, act: () => J.act, danger: (t) => !!(P.dark(t) || P.urgent(t)), going: () => P.going() }); OS.run = X.run; OS.say = async (t) => { const r = /^undo\b/i.test(String(t || '')) && hisNow && !/\b(?:undo|redo|back)\b/i.test(hisNow) ? await X.run('undo_last', {}).then((z) => (z && z.ok ? { did: 'undo_last', ...z } : z)) : await X.say(t);          /* "cancel that" after a joke became "undo the last thing" and took his dentist back, past the gate (BRAIN, 2027-01-02): an undo he did not say himself passes as the tool, and the gate looks at it */ if (r && r.ok && /task|remind|ring_me|undo|put_|snooze|idea_keep/.test(r.did || '')) lists(400); return r; }; OS.get = X.get;          /* the live voice asks the engine by itself: his Planner hears of that too */ return X; }).catch(() => null), harm = import('../../jarvis/plain.js?v=8').then((P) => { harm.now = (t) => !!(P.dark(t) || P.urgent(t)); return harm.now; }).catch(() => null); let whichX = null; const whichSoon = Promise.race([which.then((X) => (whichX = X)), new Promise((ok) => setTimeout(ok, 6000, null))]);          // one wait for all, from the start: a slow line holds him up once at most
  /** his Planner and the engine keep ONE list: joined when JARVIS starts and after every answer of the engine (today.js: sync) */
  let due = false, going = null, fresh = false; const join = () => { clearTimeout(soon); due = false; const p = import('./today.js?v=4').then((m) => m.sync(OS)).then((r) => { if (r && r.ok && (r.change.length || r.remove.length)) dispatchEvent(new Event('olympus:list')); return r; }).catch(() => { /* the next answer joins them */ }).then((r) => { if (going === p) { going = null; if (!due) fresh = false; } return r; }); return (going = p); };
  const lists = (ms, first) => { clearTimeout(soon); due = true; if (!first) fresh = true; soon = setTimeout(join, ms); };
  lists(300, true); if (OS.phone) setTimeout(() => import('./paper.js?v=2').catch(() => {}), 9000);          // the paper's page is here too when there is no signal later
  /** the core's answer in the page's own shape (docs/JARVIS_FULL.md "A reply") */
  const words = (x) => (typeof x === 'string' ? x : x && typeof x === 'object' ? [x.source || x.name || x.text || x.title, x.age || x.as_of].filter((y) => typeof y === 'string' && y).join(', ') : '');          // where it came from can be an object
  /** "I have 1 thing about passport" is a count; he asked for the thing */
  const told = (r) => { const L = /newest first\.$/.test(r.say || '') && (r.did || r.tool) === 'recall' ? (r.items || []).filter((x) => x && x.kind !== 'memory').slice(0, 3).map((x) => String(x.text || x.title || x.say || x.what || '').trim()).filter(Boolean) : []; return L.length ? L.map((x) => x.replace(/[.]?$/, '.')).join(' ') : ''; };
  const all = (r) => told(r) || (r.paper && r.detail ? r.detail.split('\n\n')[0] : r.aloud && r.detail) || r.say, shape = (r) => { const own = r.opinion && r.opinion.answer, text = own || all(r) || 'Done.'; extra = r; return { text, say: r.read === true ? text : firstWords(own || told(r) || r.say || text), intent: 'core_' + (r.route || 'tool'), src: 'core', did: r.did || r.tool || '', from: words(r.from) || words(r.source) || `This ${here}`, private: r.private || !r.route, links: [], visual: r.visual || undefined, quiet: r.quiet || '', lang: r.lang || '' }; };
  /** "Taken back: Alarm, Alarm." is the engine's log; he asked to cancel something */
  const once = (r) => { const m = /^Taken back: (.+?)[.]?$/.exec((r && r.text) || ''), L = m ? m[1].split(/, /) : [], x = L.length > new Set(L).size ? `Taken back: ${[...new Set(L)].join(', ')}.` : ''; return x ? { ...r, text: x, say: x } : r; };          // two steps of one thing are said once
  const tidy = (r) => { const m = /^Taken back: (.+?)[.]?$/.exec(r.text || ''), l = m && /^(shopping|groceries|grocery|packing|ideas|gifts|to-?do)$/i.exec(m[1]), x = l ? `Put back, sir: your ${l[1].toLowerCase()} list is as it was before.` : m ? `Cancelled, sir: ${[...new Set(m[1].split(/, /))].join(', ')}.` : ''; return x ? { ...r, text: x, say: x } : r; };
  const plain = (text, intent = 'core') => ({ text, say: text, intent, src: 'core', links: [], private: true });
  const hold = (text, yes, said) => { held = { yes, at: Date.now() }; const p = plain(text, 'core_ask'); if (said) p.say = said; p.pending = { summary: text }; return p; };
  const run = (tool, args, text) => { step(text || (OS.phone ? 'Working on it' : 'Asking the brain on this computer')); const slow = setTimeout(() => step('Still working on it'), 12000); return Promise.race([tool ? OS.run(tool, args) : OS.say(args), new Promise((ok) => { stopNow = () => ok({ ok: false, kind: 'stopped', say: 'Stopped.' }); })]).finally(() => { clearTimeout(slow); stopNow = null; }); };

  /** one sentence to the core: a tool, a mission or the brain (/api/say). After his yes to a private one, the brain is asked again with it */
  async function core(q, send, open) {
    const has = aiOn(), r = send || open ? await run('ask_anything', { question: q, page_key: has, ...(send ? { send: true } : {}) }) : await run(null, q); r.tool = r.tool || r.did;
    if (r.can_send) return hold(r.say, () => core(q, true));
    if (/^I found no task like\b/.test(r.say || '')) return { miss: r.say };          // not a task of the engine: his Planner holds the events ("move the haircut to 4")
    if (r.ok) lists(400);
    if (r.approval) return hold(`${all(r)} OK?`, async () => shape(await OS.post('approve', { id: r.approval, yes: true })), `${r.say} OK?`);
    if (r.off || r.route === 'none' || r.route === 'page') return { miss: r.say || `The brain on this ${here} is not answering.`, asked: !!(r.tried || []).length, taps: r.route === 'none' && (r.sources || []).length ? r : null };
    return shape(r);
  }
  async function send(pics, q) {
    const E = await import('../../jarvis/eyes.js'), p = await E.prepare(pics, { maxKb: 135, edge: 1600 });              // the core takes 200 KB at most
    return shape(await run('look_at_picture', { picture: p.jpeg, question: q }, 'Claude is looking at the picture'));
  }
  function look(q = 'What is on this screen, and what should I know about it?') {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) return plain('This device cannot show me its screen. On a phone, take a screenshot and tap the camera.');
    return hold('You pick a window or a screen. I take one still picture, stop looking, and send it to Claude on your own plan. Close anything private first. Ready?', async () => {
      let png; try { png = await still(); } catch (e) { return plain(/NotAllowed|Abort/.test(e && e.name) ? 'You did not share anything, so I saw nothing.' : 'The browser did not give me a picture of the screen. Try once more.'); }
      return send(new File([png], 'screen.png', { type: 'image/png' }), q);
    });
  }
  const can0 = (q) => OS.get('can?q=' + encodeURIComponent(q) + (by === 'page' ? '&last=page' : '')).catch(() => null);
  async function ask(text, op = {}) {
    if (op.exact) return page(text, op);          // the live voice (jarvis/live/ask.js) asks for the page's own words; the engine is asked by it directly
    let q = String(text || '').trim(); const was = held, H = J.human || null; held = null; extra = null; if (H && H.ears && H.ears(q) !== q) text = q = H.ears(q);          // "at last account" = the ATLAS account
    if (was && Date.now() - was.at < 120000) { if (/^(yes|yep|yeah|ok|okay|sure|send it|ready|go|do it)([,. ]+(yes|please|then|now|do it|go|go ahead|send it|sir|jarvis|confirm|that|cancel it|sure))*\W*$/i.test(q)) return was.yes(); if (/^(no|nope|cancel|stop|never ?mind)\b/i.test(q)) return plain('OK. Nothing was sent.'); }
    const pics = !!(op.images && op.images.length); if (!pics && J.refuses && J.refuses(q)) return page(text, op);          // an order, a payment, a private thing for a stranger: no, in the page's words, before any engine or AI
    const up = !pics && /^\W*(?:please |jarvis,? |hey |ok |can you |could you )*(?:look up|wiki(?:pedia)?)(?: on wikipedia| for)? (?!my\b|our\b|online\b|the web\b)(.{2,120}?)[\s?.!]*$/i.exec(q);          // "look up ..." is his own order: Wikipedia, now (it was never sent before 12-31)
    if (up && !aiOn()) { const r = await OS.run('world_fact', { question: up[1] }).catch(() => null); if (r && r.say) return shape(r); }
    const offer = !pics && H ? H.offered(q) : ''; if (offer) text = q = offer;          // "do it" = the thing he just offered, on the page or in the engine
    if ((due || going) && /\b(lists?|tasks?|to-?dos?|planner|do|due|today|tonight|tomorrow|week|weekend|first|next|have|when|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b/i.test(q)) await Promise.race([due ? join() : going, new Promise((ok) => setTimeout(ok, fresh ? 6000 : 1500))]);          // what he said a moment ago is on the list he asks about, also when the join is already on its way ("gym at noon" was left out of tomorrow, 01-01)
    const smart = aiOn(), phone = !!OS.phone;
    if (pics && !smart) { const f = op.images[0]; return hold('This picture goes to Claude on your own plan to be read. Send it?', async () => shape(await run('look_at_picture', { picture: f.data, question: q || 'What is this?' }, 'Claude is looking at the picture'))); }
    if (pics) return page(text, op);
    // what this phone knows to the dollar and the minute is answered here, key or no key: faster, free, and his balances go to nobody
    if (smart && ONHAND.test(q.toLowerCase().replace(/[’']/g, '').replace(/[?!.,]+/g, ' ').replace(/\s+/g, ' ').trim())) { const p = await page(text, { ...op, exact: true }); if (p && p.text && !LOST(p) && !nobody(p) && !/^(?:smart|ai_down|kept_private|no_answer)$/.test(p.intent || '')) return p; }
    const E = H && H.edit ? H.edit(q) : null;          // "make it 5", "cancel it", "read it back": about the thing the engine did last
    if (E && E.text) return plain(E.text, 'core_edit'); if (E && E.run) { let r = null; for (const s of E.run) { r = await core(s); if (r.miss || held) { held = null; r = { miss: 'not the engine' }; break; } } if (r && !r.miss) return { ...tidy(r), asked: E.run[E.run.length - 1] }; }
    if (/^(stop|cancel|abort)( (it|that|this|now|please))*\W*$/i.test(q)) { halt(); const p = await page(text, op); if (p && p.intent === 'act_cancel') return p; const r = await OS.say(q).catch(() => null); return r && r.ok && /^(Stopped|Taken back|OK, I leave)/.test(r.say || '') ? { ...p, text: r.say, say: r.say } : p; }          // the voice at once, then the job that runs
    if (/^\W*(?:please |ok |okay |and |also |so |jarvis,? )*remember(?: that|:|,)? (?!when\b|what\b|me\b|how\b|who\b|if\b|where\b|why\b|the (?:time|day) (?:when|we)\b)\S/i.test(q)) { const c = await can0(q); if (c && c.tool === 'remember') { const r = await core(q); if (!r.miss) return { ...r, private: true }; } }          // his own order, done here at once whatever key is on: "remember that I want to move in the summer" was held back as private, or taken for a question about his pages (2027-01-02)
    if (SCREEN.test(q)) return look(/^(please |jarvis,? |hey )*(look at|see|read|check) (my|this|the) (screen|monitor|display)\W*$/i.test(q) ? undefined : q);
    if (/^\W*(?:please |can you |ok |and |jarvis,? )*(?:text|message|whatsapp|e-?mail)\b/i.test(q) && !/^\W*(?:please )?send it\b/i.test(q)) { if (J.mine && J.mine(q)) { const p = await page(text, op); if (p && p.intent === 'act_draft') return p; } const c = await OS.get('can?q=' + encodeURIComponent(q)).catch(() => null); if (c && c.tool && !c.weak && !c.ask && !c.plan) { const r = await core(q); if (!r.miss) return { ...r, private: true }; } }          // "text Nora that I am late" right after a question nobody knew: an errand, not talk about being late. His draft writer goes first: it turns "her preview" into "your preview"
    if (J.mine && J.mine(q)) { const p = await page(text, op); if (p && p.sources && p.sources.length) extra = { sources: p.sources }; if (p && p.via && GAVE_UP(q, p) && p.intent !== 'tool_error') { const r = await core(p.via); if (!r.miss) return { ...r, asked: p.via }; } if (p && (/^(human|jobs)$/.test(p.src) || p.intent === 'tool_error' || !GAVE_UP(q, p))) { if (phone || smart || p.intent !== 'no_answer') return p; const r = await core(q); return r.miss ? p : r; } }
    if (phone && BRIEFS.test(q)) { const p = await page(text, op); if (!LOST(p)) return p; }
    const own = H && H.recall ? H.recall(q) || (H.about ? H.about(q) : '') : ''; if (own) { const r = await core(`what do you know about ${own}`); if (!r.miss && !/^(Nothing saved|I (have|know) nothing)/.test(r.text)) return { ...r, private: true }; }          // what he told JARVIS himself, before any page is searched
    const wide = !!(H && H.minds && H.minds(q)), far = wide || !!(H && H.world(q)), can = () => OS.get('can?q=' + encodeURIComponent(q) + (by === 'page' ? '&last=page' : '')).catch(() => null);
    if (smart) {          // the mind goes first; the engine does what it knows for certain, and hears what the mind could not answer
      const c = PAGE.test(q) || far ? null : await can(), sure = c && (FIRST.test(q) && (c.tool || c.ask) || c.plan || c.agent && !/^\W*(hey |ok )?jarvis\b/i.test(q) || c.ask || c.tool && !c.weak && (SURE.test(c.tool) || !SOFT.test(c.tool) && !(LEANS.test(q) && POINTS.test(q))));
      if (sure || CORE.test(q)) { const r = await core(q); if (!r.miss) return r; }
      const p = await page(text, op); if (p && p.intent === 'kept_private' && c && c.tool && !c.weak && /^\W*(?:please |can you |ok |and )*(?:text|message|call|remind|add|put|set|note|write down)\b/i.test(q)) { const r = await core(q); if (!r.miss) return { ...r, private: true }; }          // an errand he may not send to an AI is still done here
      if ((p && (p.private || p.smart)) || !GAVE_UP(q, p)) return p;
      if (p && p.intent === 'ai_down' && !(c && c.tool && !c.weak)) return p;          // its keys rest for a minute: said so, never a guess of the engine in its place
      const r = await core(q); if (r.taps) extra = r.taps; return r.miss ? p : r;
    }
    if (far) {          // a question about the world: the brain on this computer, else the page's own words. Never a tool for his own records
      const p = phone ? await page(text, op) : null; if (p && (!LOST(p) || wide)) return p; const c = phone ? null : await can(), r = await core(q, false, phone || !!(c && c.tool && !c.weak)); if (!r.miss) return r; if (r.taps) extra = r.taps; return p || page(text, op);
    }
    // what the engine has a tool, a plan or an open question for goes to it; the page keeps its own live numbers and pages
    const opens = /^(please |jarvis,? |hey )*(open|show me the page)\b/i.test(q);          // "open the workbench" is the engine's when it has a tool for exactly that; an app or a room stays with the page
    if (!PAGE.test(q) || opens) { const c0 = await can(), c = c0 && TALLY.test(c0.tool || '') && !c0.ask && !/\bmission\b/i.test(q) ? null : c0, his = !opens || (c && c.tool && !c.weak && !/^(app_open|room_open|thing_open|recall|find_all|search|file_search|open_file)$/.test(c.tool)); if (c && his && (c.ask || c.plan || c.agent || (c.tool && !c.weak) || c.tool === 'remember')) { const r = await core(q); if (!r.miss) { const p = phone && BARE.test(r.text) && !/\?\s*$|wrote nothing down/.test(r.text) ? await page(text, op).catch(() => null) : null; return p && !GAVE_UP(q, p) && !BARE.test(p.text) ? p : r; } } else if (c && /^(recall|find_all|search|file_search)$/.test(c.tool)) { const r = await OS.say(q); r.tool = r.did; if (r.ok && (r.items || []).length) return shape(r); } }
    if (CORE.test(q) || DO.test(q) || (OPEN.test(q) && !HIS.test(q))) { const r = await core(q); if (!r.miss) return r; const p = await page(text, op); if (LOST(p) && r.taps) extra = r.taps; return LOST(p) ? phone && p ? p : { ...plain(r.miss, 'ai_down'), links: (p && p.links) || [], private: !r.asked } : p; }
    const p = await page(text, op), app = /^(?:please )?open (?:up )?([^/\\]{2,60}?)[.!]?$/i.exec(q);
    if (app && !(p && (p.openRequest || (p.apps || []).length))) { const r = await OS.run('app_open', { app: app[1] }); if (r.ok) return shape(r); const s = await OS.run('site_link', { site: app[1] }).catch(() => null); return s && s.ok ? shape(s) : p; }          // not one of his pages: an app on this computer (core/tools_mac.py)
    if ((p && p.private) || !GAVE_UP(q, p)) return p;
    const r = await core(q); if (r.taps) extra = r.taps; return r.miss ? p : r;                              // nobody here knows: the page says so, and the search waits behind a tap
  }
  const thread = import('../../jarvis/act-thread.js?v=4').then((m) => m.createThread({ ask, page, OS })).catch(() => null);          // "make it 15", "cancel it": the thing he set last
  const work = import('../../jarvis/work-block.js?v=5').then((m) => m.createWork({ ask, page, OS, sync: () => lists(400) })).catch(() => null);          // a work block with a clock, money answers, words for people (core/tools_earn.py decides)
  const ideas = import('../../jarvis/ideas.js?v=3').then((m) => m.createIdeas({ OS })).catch(() => null);          // ideas, bills, goals and the one money move of the day (core/tools_ideas.py decides)
  // THE EAR (jarvis/ear.js): one register of the last thing, whoever did it. It hears every line and every answer; "that takes the smart brain" is only said when nobody else had an answer
  const teams = import('../../jarvis/extra/index.js?v=4').then((m) => m.createExtra({ OS, ask: (t, op) => ask(t, op || {}) })).catch(() => null);          // what the teams add, one file each (jarvis/extra)
  const usual = async (t, op) => { const T = await thread, K = await work, X = await ideas, M = await teams, no = !!(J.refuses && J.refuses(t)), h = (M && !no ? await M.hear(t, op).catch(() => null) : null) || (X && !no ? await X.hear(t).catch(() => null) : null) || (T ? await T.hear(t).catch(() => null) : null) || (K && !no ? await K.hear(t).catch(() => null) : null), r = h || (await ask(t, op)); if (T) T.note(t, r); if (X) X.note(t, r); if (M) M.note(t, r); return r; };
  const hearing = import('../../jarvis/ear.js?v=4').then((m) => m.createEar({ ask: (t) => usual(t), embed: () => window.JARVIS_EMBED || null, warm: () => { if (J.warmModel) J.warmModel(); }, run: async (tool, args) => shape(await OS.run(tool, args)), smart: () => aiOn() })).catch(() => null);
  const firstEar = import('../../jarvis/first.js?v=5').then((m) => m.createFirst({ smart: () => aiOn() })).catch(() => null);          // loose talk put into the plain sentence he already knows; slang orders and secret numbers stop here
  // THE READER (jarvis/meaning-wish.js): loose wording -> the plain sentence he already knows; several jobs in one line, done in his order; "no, I meant ..." is kept on this device
  const reader = import('../../jarvis/meaning-wish.js?v=6').then(async (m) => { const S = m.createWish({ smart: () => aiOn(), embed: () => window.JARVIS_EMBED || null, can: (q) => OS.get('can?q=' + encodeURIComponent(q)) }); return (await S.load()) ? S : null; }).catch(() => null);
  // what may not wait (danger, orders out of a page) and what needs no guessing (sums, "half of that", "the other one"): jarvis/plain.js
  const plainly = import('../../jarvis/plain.js?v=8').then((m) => m.createPlain({ smart: () => aiOn() })).catch(() => null);
  // everyday wording that has a tool but never reached it ("i did 30 pushups", "make it 5" after a goal, "pause the timer", "yeah" to his own offer, "mute"): jarvis/loose.js
  const loosely = import('../../jarvis/loose.js?v=2').then((m) => m.createLoose()).catch(() => null); let lastR = null;
  let rest = null; const nobody = (r) => LOST(r) || !!(emptyEar && emptyEar(r)); let emptyEar = null; import('../../jarvis/ear.js?v=4').then((m) => { emptyEar = m.EMPTY; }).catch(() => {});
  const heardBy = async (t, r) => { const T = await thread, E = await hearing, F = await firstEar, K = await work; if (T) T.note(t, r); if (E) E.note(t, r); if (K) K.note(t, r); if (F) F.note(t, r); if (J.heard) J.heard(t, r, ''); return r; };
  /** jobs one after another; a "yes or no?" holds the rest until he answered it */
  async function jobs(L, op, done = []) {
    for (let i = 0; i < L.length; i++) { const r = await line(L[i].say, op, L[i]); done.push({ say: L[i].say, r }); if (r && (r.pending || /_confirm$|core_ask/.test(r.intent || '')) && i + 1 < L.length) { rest = { L: L.slice(i + 1), at: Date.now() }; break; } }
    const one = (x) => { const s = String((x.r && x.r.text) || 'No answer.').split('\n').filter(Boolean); return nobody(x.r) ? `I could not do "${x.say}".` : s.slice(0, 2).join(' '); }, text = done.map(one).join('\n'), z = done[done.length - 1].r || {}, wait = rest ? `\nThen the rest: ${rest.L.map((x) => x.say).join(', ')}.` : '';
    return { ...z, text: text + wait, say: text.split('\n').map((s) => firstWords(s, 160)).join(' ') + (rest ? ' Then the rest.' : ''), intent: rest ? z.intent : 'w_jobs', src: z.src || 'ear', did: done.map((x) => (x.r && (x.r.did || x.r.intent)) || '').join(' + '), wishes: done.map((x) => x.say), links: done.flatMap((x) => (x.r && x.r.links) || []).slice(0, 4) };
  }
  /** one job: the plain sentence when the reader is sure, his own words first when it is not, and the reader's guess when nobody knew */
  async function line(t, op, g) {
    let r = null; if (g && g.to && g.how !== 'guess' && !(J.refuses && J.refuses(t))) { const X = await ideas, M = await teams, own = g.wish !== 'taught' && g.wish !== 'fix', j = M && own && /\bjobs?\b|\bwhile i was\b/i.test(t) ? await M.hear(t, op).catch(() => null) : null; if (j) { M.note(t, j); return j; } const h = X && own ? await X.hear(t).catch(() => null) : null; if (h) { X.note(t, h); return h; }          // ideas, bills and goals: the engine that judges them understands his own words, a rewrite only blurs them (12-31)
      r = await one(g.to, op); if (nobody(r) && g.to !== t) { const b = await one(t, op); if (!nobody(b)) r = b; } else if (r) r = { ...r, asked: r.asked || g.to, wish: g.wish, ...(g.lead ? { text: g.lead + r.text, say: g.lead + (r.say || r.text) } : {}) }; return r; }
    r = await one(t, op); return r;
  }
  const MONEYED = /(?=.*\d)\b(?:deposit\w*|bonus(?:es)?|dollars?|bucks|paid|earned|made|spent|owes?|owed|lent|borrowed|sold|charged|opened an? (?:\w+ )?account)\b|(?=.*\b(?:deposit\w*|bonus)\b)\d|\$ ?\d/i;          // money he tells is written down; small talk is not in its way ("I deposited 400 for the bonus" got a joke and no entry, 2027-01-01)
  const WEEKLY = (t) => /\b(?:every|each) (?:\w+ )?(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day|day|week|month|morning|evening|night)\b/i.test(t) && /\b(?:summary|report|overview|rundown|recap|list|research|find|compare|write|prepare|look up)\b/i.test(t) && !/\b(?:remind|alarm|timer|wake|tasks?|calendar)\b/i.test(t);          // work that comes back ("every sunday at 6 give me a summary of my week") is the jobs team's before the reader makes a reminder of it (2027-01-02)
  const ears = async (t0, op) => {
    if (!(op && op.exact) && WEEKLY(t0)) { const M = await teams, j = M ? await M.hear(t0, op).catch(() => null) : null; if (j && j.intent === 'jobs') { M.note(t0, j); await heardBy(t0, j); lastR = j; return j; } }
    let t = t0; const L0 = (op && ((op.images && op.images.length) || op.exact)) || (J.ownJob && J.ownJob(t)) || (window.JMAKE && window.JMAKE.sure && window.JMAKE.sure(t)) || (window.JPHONE && window.JPHONE.many && window.JPHONE.many.takes(t)) ? null : await loosely, l1 = L0 && !(J.refuses && J.refuses(t)) ? L0.hear(t, lastR) : null, coin = l1 && /^wit_said_/.test(l1.intent || '') && MONEYED.test(t) ? l1 : null, l0 = coin ? null : l1, kept = (r) => { lastR = r; if (L0 && !(r && r.did && MONEYED.test(t))) L0.note(t, r); return r; };
    if (l0 && l0.to) t = l0.to;
    else if (l0) { const r = l0.run ? await OS.run(l0.run[0], l0.run[1]).then(shape).catch(() => null) : { src: 'ear', from: 'This phone', links: [], private: true, ...l0 }; if (r && !nobody(r)) { if (typeof l0.words === 'boolean') { try { localStorage.setItem(WORDS, l0.words ? '1' : '0'); } catch (e) { r.text = r.say = 'This phone does not let me keep that choice, sir. Say "send it" each time.'; } } rest = null; const P = await plainly, S = await reader; await heardBy(t, r); if (P) P.note(t, r); if (S) S.note(t, r); by = r.src === 'core' ? 'core' : 'page'; return kept(r); } }
    let r1 = await answer(t, op); if (coin && nobody(r1)) return kept({ src: 'ear', from: 'This phone', links: [], private: true, ...coin });
    if (r1 && r1.intent === 'kept_private' && mayRead() && !(op && op.exact)) { const s = once(await page('send it', op)); if (s && !nobody(s) && !/^(?:ai_down|kept_private)$/.test(s.intent || '')) { await heardBy(t, s); r1 = s; } }          // he said "always send it" once: the same way as his "send it", with codes, passwords and numbers cut out
    return kept(r1);
  };
  /** "are you sure": the same question to the other source. The packs are checked in the encyclopedia, the encyclopedia in the packs (only a question about the world that was looked up before) */
  const second = async (q, L) => { if (!L || L.src !== 'world' || L.private) return null; if (/wikipedia/i.test(L.from || '')) { const r = window.JWEB ? await window.JWEB.ask(q).catch(() => null) : null; return r && r.found !== false && !/wikipedia/i.test(r.from || '') ? { text: r.text, links: [] } : null; }
    const [N, V, K, S] = await Promise.all([import('../../jarvis/world/net.js'), import('../../jarvis/web/live.js'), import('../../jarvis/world/knowhow.js'), import('../../jarvis/web/shape.js')]), net = N.createNet({ late: 6000 }), r = await Promise.race([V.createLive({ net, now: () => new Date() }).ask(S.plain(K.bare(q))), new Promise((ok) => setTimeout(ok, 8000, null))]).catch(() => null); return r && r.text ? { text: r.text, links: r.links || [] } : null; };
  // WITH A KEY THE MIND GOES FIRST (jarvis/front.js, 2027-01-01): his commands and his own things stay with the ears, everything else is the AI's; without a key, or when no AI answers, the ears are asked and then the model on this device
  const tidyUrl = (t) => String(t || '').toLowerCase().replace(/[\u2019']/g, '').replace(/[?!.,]+/g, ' ').replace(/\s+/g, ' ').trim();
  let TROUBLE = null; import('../../jarvis/extra/words.js?v=2').then((m) => { TROUBLE = m.TROUBLE; }).catch(() => {});          // a bad day he tells: an answer, never only "Kept."
  const front = import('../../jarvis/front.js').then((m) => m.createFront({ J, nobody: (r) => nobody(r), refuses: (t) => !!(J.refuses && J.refuses(t)), onhand: (t) => ONHAND.test(tidyUrl(t)) || !!(window.JPHONE && window.JPHONE.owns && window.JPHONE.owns(t)) || !!(window.JMAKE && window.JMAKE.sure && window.JMAKE.sure(t)), waits: () => !!held || !!rest || !!(J.waits && J.waits()), local: () => window.JLOCAL || null, run: (a, b) => OS.run(a, b), live: second,
    old: async (t, op) => { if (!(op && op.noai)) return ears(t, op); noAi++; try { return await ears(t, op); } finally { noAi--; } } })).catch(() => null);
  const keyUp = import('../../jarvis/key-setup.js').then((m) => m.createKeySetup({ J })).catch(() => null); J.setupKey = (o) => keyUp.then((K) => !!(K && K.open(o)));          // "set up smart mode": open the page, paste, it tests itself and says hello
  keyUp.then((K) => K && K.borrow()).then((b) => { if (b && window.JPAGE && window.JPAGE.card) window.JPAGE.card('Your AI key', b.text, 'Your videos page', [], true); }).catch(() => {});
  /** the page opens with little; what this sentence could need is here before anybody reads it (jarvis/extra/index.js, jarvis/wit/door.js). An AI gets everybody's tools, 1.5 s at most */
  const gather = async (t) => { const M = await teams, q = String(t || ''); await Promise.race([Promise.all([M && M.wake ? M.wake(q) : 0, window.JWITUP ? window.JWITUP(q) : 0]).catch(() => 0), new Promise((ok) => setTimeout(ok, 6000))]); if (M && M.wake && aiOn()) await Promise.race([M.wake(q, true), new Promise((ok) => setTimeout(ok, 1500))]); };
  J.ask = async (t, op) => {
    await loosely; await gather(t); const Z = op && (op.exact || (op.images && op.images.length)) ? null : window.JLOCAL; if (Z && Z.mine && Z.mine(t)) return ears(t, op);          // "between us: ..." and his words about the brain on this device: before the key window, before any AI outside
    const K = op && op.exact ? null : await keyUp; if (K) { const d = await K.drop(t); if (d) return d; if (K.wants(t)) { K.open({ text: t }); const s = 'Three steps, sir: open the page, copy the key, paste it. I do the rest.'; return { text: s, say: s, intent: 'key_setup', src: 'rules', links: [], private: true }; } }
    if (op && op.exact && !op.look) { const V = await front, v = V && V.voiced ? await V.voiced(t, op).catch(() => null) : null; if (v) return v; }          // said to the live voice: "build me a website"
    const F = op && (op.exact || (op.images && op.images.length)) ? null : await front; if (!F || !/\S/.test(String(t || ''))) return ears(t, op);
    const H = window.JHANDS, p = H && H.pending; if (p && /^\W*(?:yes|yep|yeah|yup|sure|ok|okay|do it|go ahead|no|nope|nah|cancel|never ?mind|stop)\b[\w ,.]{0,20}$/i.test(t)) { const r = await (/^\W*(?:no|nope|nah|cancel|never ?mind|stop)\b/i.test(t) ? H.no() : H.yes()); if (J.agent && J.agent.drop) J.agent.drop(); if (r) return { links: [], from: '', intent: 'hands_done', src: 'hands', private: false, ...r, say: r.say || r.text, pending: r.pending ? { summary: r.text } : undefined }; } else if (p && H.drop) { H.drop(); if (J.agent && J.agent.drop) J.agent.drop(); }
    await Promise.race([teams, new Promise((ok) => setTimeout(ok, 400))]);          // the first sentence after the page opened: the teams' tools are there for the mind
    const r = await F.ask(t, op); if (r && (r.smart || /^(?:studio|thread)$/.test(r.src || '')) && !r.pending) { rest = null; held = null; await Promise.race([heardMind(t, r), new Promise((ok) => setTimeout(ok, 60))]); } return r;
  };
  { const ask0 = J.ask, clock = import('../../jarvis/later.js').catch(() => null); J.ask = async (t, op) => { const C = await clock; if (C) C.running(1); try { return await ask0(t, op); } finally { if (C) C.running(-1); } }; }          // what waits for a quiet page waits while he is answered
  { const ask0 = J.ask; J.ask = async (t, op) => {          // the outermost: his "yes" to "Do you mean ...?", and which answer stood right before this sentence
    if (op && op.images && op.images.length) { if (whichX) whichX.aside(); const r = await ask0(t, op); if (whichX) whichX.aside(t, r); return r; }          // a picture is another road: an open question is gone
    if (!whichX && !harm.now) await Promise.race([harm, whichSoon]); const X = whichX || (harm.now && harm.now(t) ? null : await whichSoon) || whichX; if (!X) { const no = harm.now && harm.now(t) ? null : noGate(t); if (no) return no; const r = await ask0(t, op); alone = r || null; return r; }          // the 988 line never waits for the gate
    const y = await X.yes(t); if (y && y.did) lists(400); if (y && y.text) { await heardMind(t, y); return y; }
    const q = y ? y.to : t, g = await X.begin(q); let r = null; hisNow = String(t || ''); try { r = await X.first(g); if (r && r.text) { if (r.did) lists(400); await heardMind(q, r); } else r = await ask0(r && r.to ? r.to : q, op); } finally { hisNow = ''; r = await X.end(g, r).catch(() => r); } if (r && r.intent === 'which') extra = null; return r; }; }
  { const P = window.JPAGE, b = document.getElementById('brief'); if (b) b.addEventListener('click', () => { if (whichX) whichX.aside(); }); if (P && P.card) { const card0 = P.card; P.card = (q, text, ...x) => { if (whichX && q === 'Brief me') whichX.aside(q, { text, intent: 'k_brief' }); return card0(q, text, ...x); }; } }          // the Brief me button answers without a question to the page: what it read out is what he heard last
  const heardMind = async (t, r) => { const [T, E, F, K, S, P, M] = await Promise.all([thread, hearing, firstEar, work, reader, plainly, teams]); for (const X of [T, E, F, K, S, P, M]) try { if (X && X.note) X.note(t, r); } catch (e) { /* one ear's fault is its own */ } if (window.JWIT) window.JWIT.note(t, r); by = 'page'; lastR = r; }; J.told = heardMind;          // a sum the front answered itself: "save that to my pc" means it
  const WORDS = 'jarvis.words2ai', mayRead = () => { try { return localStorage.getItem(WORDS) === '1'; } catch (e) { return false; } };
  const answer = async (t, op) => {
    const P0 = op && op.images && op.images.length ? null : await plainly, p0 = P0 && P0.first(t);
    if (p0 && p0.urgent) { rest = null; held = null; return { ...shape({ ...p0, sources: [], private: true }), links: p0.sources.map((s) => ({ href: s.url, label: s.title })) }; }          // at once: nothing is loaded, asked or looked up first
    const free = !(op && op.exact) && !(J.refuses && J.refuses(t)), M0 = op && op.exact ? null : await teams;
    if (M0 && M0.first) { const r = await M0.first(t, op).catch(() => null); if (r) { M0.note(t, r); return heardBy(t, r); } }          // a picture he shows, and what he says about the last one (jarvis/extra/eyes.js)
    if (P0 && free) { const X = await ideas, h = X && X.first ? await X.first(t).catch(() => null) : null; if (h) { const r = await heardBy(t, h); X.note(t, r); P0.note(t, r); reader.then((S) => S && S.note(t, r)); return r; } }          // a deal or a practice call that is open right now: "they said yes" is about it
    if (P0 && free && M0 && M0.sure && !(aiOn() && J.whole && J.whole(t)) && M0.sure(t)) { const r = await M0.hear(t, op).catch(() => null); if (r) { M0.note(t, r); P0.note(t, r); reader.then((S) => S && S.note(t, r)); return heardBy(t, r); } }          // a question about the world, not about him
    if (p0 && p0.text && !(op && op.exact)) { const r = await heardBy(t, { say: p0.text, src: 'ear', from: 'This phone', links: [], private: true, ...p0 }); P0.note(t, r); reader.then((S) => S && S.note(t, r)); return r; }
    // "test my key", "google ...", "find three, compare them and put the best in my notes": one wish for the mind, never cut into jobs or reworded on the way
    if (P0 && !(op && op.exact) && J.whole && J.whole(t) && !(J.refuses && J.refuses(t))) { rest = null; held = null; const r = once(await page(t, op)); if (r && !nobody(r) && r.intent !== 'ai_down') { const [T, E, F, K, S] = await Promise.all([thread, hearing, firstEar, work, reader]); for (const X of [T, E, F, K, S, P0]) if (X && X.note) X.note(t, r); by = 'page'; return r; } }
    let r0 = await asked(p0 && p0.to && !(op && op.exact) ? p0.to : t, op); const site = r0 && r0.intent === 'open' && /^(.{2,40}?) is not one of your dashboards here/.exec(String(r0.text || '')); if (site) { const l = await OS.run('site_link', { site: site[1].toLowerCase() }).catch(() => null); r0 = l && l.ok ? shape(l) : { ...r0, text: `I have no door to ${site[1]} from here, sir. Say "open" and its address, like open example.com, and I give you the link.`, say: `I have no door to ${site[1]} from here.` }; } if (P0 && nobody(r0) && !(J.refuses && J.refuses(t))) { const x = P0.after(t); if (x && x.text) { const r = await heardBy(t, { say: x.text, src: 'ear', from: 'This phone', links: [], private: true, ...x }); P0.note(t, r); return r; } if (x && x.to) { const r = await asked(x.to, op); P0.note(t, r); return r; } }
    if (free && window.JWEB && nobody(r0)) { const w = await window.JWEB.ask(t).catch(() => null); if (w && w.found !== false) { if (P0) P0.note(t, w); return heardBy(t, w); } }          // nobody knew: the open sources (jarvis/extra/web.js)
    if (free && window.JLOCAL && window.JLOCAL.rescue && (nobody(r0) || /^(?:kept_private|ai_down|world_down)$/.test(r0.intent || ''))) { const r = await window.JLOCAL.rescue(t, op, r0).catch(() => null); if (r) { if (P0) P0.note(t, r); return heardBy(t, r); } }          // nobody knew: the brain on his own device has the last word (jarvis/extra/local.js)
    if (r0 && (/task|list|remind|event|appoint|undo|snooze|idea_keep|put_/.test(String(r0.did || '')) || /^Taken back: /.test(r0.text || ''))) lists(400);          // what an ear wrote down is on his Planner before the next question about it
    if (P0) P0.note(t, r0); return r0;
  };
  const asked = async (t, op) => {
    const kn = (await teams, window.JKNOWS) && !(op && ((op.images && op.images.length) || op.exact)) && !(J.refuses && J.refuses(t)) ? await window.JKNOWS.first(t, op).catch(() => null) : null; if (kn) { rest = null; const sad = kn.intent === 'k_kept' && TROUBLE && TROUBLE.test(t) && window.JWIT ? window.JWIT.hear(t, { smart: false }) : null; if (sad && sad.text) Object.assign(kn, { text: sad.text, say: sad.say || sad.text, md: undefined, private: true }); const r = await heardBy(t, { src: 'ear', ...kn }); reader.then((S) => S && S.note(t, r)); return r; }          // what he tells about people, and what he told (jarvis/knows.js): before anybody rewrites his words
    const S = op && ((op.images && op.images.length) || op.exact) ? null : await reader; if (!S) return one(t, op);
    if (rest && Date.now() - rest.at < 180000) { const w = rest; rest = null; const r = await one(t, op); if (/^\W*(?:yes|yep|yeah|sure|ok|okay|no|nope|do it|go ahead|skip)\b/i.test(t) && !(r && r.pending)) { const x = await jobs(w.L, op, [{ say: t, r }]); S.note(t, x); return x; } S.note(t, r); return r; } rest = null;
    const g = await S.hear(t).catch(() => null); let r = null;
    if (g && g.text) r = await heardBy(t, g);
    else if (g && g.jobs) r = await jobs(g.jobs, op);
    else if (g && g.fix) { if (g.undo) await one('undo that', op).catch(() => null); const h = await S.hear(g.to, { free: true }).catch(() => null); r = await line(g.to, op, h && h.to ? h : null); if (r && !nobody(r) && !(J.refuses && J.refuses(g.to))) { const e = S.teach(g.fix.said, g.to); if (e && g.loud) r = { ...r, text: `${r.text}\nKept: "${e.said}" means that from now on.`, taught: e.said }; } }
    else {
      r = await line(t, op, g); const x = g && (g.how === 'guess' || g.how === 'missing') && nobody(r) && !(J.refuses && J.refuses(t)) && !/^(?:(?:so|and|but|yeah|man|ugh|today|yesterday|last night)[, ]+)*(?:i|we|he|she|they)(?:'ve| have| had)? (?:just |already |really )?(?:ate|eaten|had|drank|drunk|cooked|burned|burnt|love|loved|like|liked|hate|hated|dropped|spilled|tried)\b/i.test(t) ? S.guess(t, g) : null;          // "i ate too much pasta" is a talk about dinner, no shopping list
      if (x && x.text) r = await heardBy(t, x); else if (x && x.to) { const b = await one(x.to, op); if (b && !nobody(b)) r = { ...b, text: x.lead + b.text, say: x.lead + (b.say || b.text), asked: b.asked || x.to, wish: g.wish }; }
    }
    S.note(t, r); return r;
  };
  const one = async (t, op) => {
    const T = await thread, F = await firstEar, E = await hearing, plainWords = !(op && ((op.images && op.images.length) || op.exact)); let r = null, t1 = t;
    const said = t; let f = plainWords && F ? await F.hear(t).catch(() => null) : null; if (f && f.undoFirst) { const X = await which, u = X && !await X.near(f.to) ? null : await page('undo', op).catch(() => null); if (!u || u.intent !== 'act_done') { f = null; if (J.act && J.act.cancel) J.act.cancel(); } } if (f && f.to) t = t1 = f.to;          // the old one could not be taken back: then no second one is written, and his own words go on
    if (!plainWords) r = await ask(t, op);
    else if (f && f.core) { r = await core(t); if (r.miss) r = await usual(t, op); else r = { ...tidy(r), private: true }; if (T) T.note(t, r); if (E) E.note(t, r); }
    else if (f && f.page) { r = await page(t, op); if (T) T.note(t, r); if (E) E.note(t, r); }          // what the page wrote down, the page takes back
    else if (f && f.text) { r = f; if (f.drop && OS.post) OS.post('fresh', {}).catch(() => {}); if (T) T.note(t, r); if (E) { E.note(t, r); if (T && T.newest) T.newest(E.kind); } }
    else {
      const no = !!(J.refuses && J.refuses(t)), e = E && !(f && f.plain) ? await E.hear(t).catch(() => null) : null, mine = e && (!no || /^add .* to my shopping list$/.test(e.to || '')) ? e : null;          // an order stays refused, whatever else it could mean; bread and milk are no payment
      if (mine && mine.to) { t1 = mine.to; r = await usual(t1, op); if (r) r = { ...r, asked: r.asked || t1 }; } else if (mine) { r = mine; if (T) T.note(t, r); } else r = await usual(t, op);
      if (F && F.yes(r)) { const d = await usual('yes', op).catch(() => null); if (d && /^act_done$/.test(d.intent || '')) r = d; }          // small, his own words, and undo takes it back: no "yes or no?"
      if (E && !mine && !(f && f.plain)) r = await E.after(t, r).catch(() => r); if (E) { E.note(t, r); if (T && T.newest) T.newest(E.kind); }
    }
    r = once(r);
    if (plainWords) { const K = await work; if (K) K.note(t, r); if (F) F.note(said, r); if (r && f && f.to) r = { ...r, asked: r.asked || f.to }; }
    by = r && r.src !== 'core' ? 'page' : 'core'; if (r && /^(?:core|ear)$/.test(r.src || '') && J.heard) J.heard(r.asked || t, r, r.did); else if (r && r.intent === 'world_rule' && J.human && J.human.told) J.human.told(t, r);          // a sum is "it" for the next line ("no thats wrong", "times 2"), whoever worked it out
    return r;
  };
  J.stop = () => { if (stopNow) stopNow(); halt(); };
  const newTalk = J.newTalk; J.newTalk = () => { held = null; extra = null; if (newTalk) newTalk(); thread.then((T) => T && T.fresh && T.fresh()); which.then((X) => X && X.fresh()); hearing.then((E) => E && E.fresh()); firstEar.then((F) => F && F.fresh()); rest = null; front.then((F) => F && F.fresh()); reader.then((S) => S && S.fresh()); plainly.then((P) => P && P.fresh()); if (OS.post) OS.post('fresh', {}).catch(() => {}); };          // a new talk: nothing is "it" any more, in none of the three memories

  /* what one answer can still do: the pages it used, the other picture, the quiz card */
  const btn = (text, fn) => { const b = OS.el('button', '', text); b.type = 'button'; b.addEventListener('click', fn); return b; };
  const again = (t) => { const f = window.JPAGE; if (f) f.show(t, null, false); };
  /** a file JARVIS wrote for him (an appointment, a table): one tap opens or saves it here, nothing is sent */
  const TYPE = { ics: 'text/calendar', csv: 'text/csv', md: 'text/markdown', html: 'text/html' }, keep = (f) => { const end = String(f.name).split('.').pop().toLowerCase(), one = new File([f.text], f.name, { type: TYPE[end] || 'text/plain' }), b = btn(end === 'ics' ? 'Add to my calendar' : `Save ${f.name}`, async () => {
    if (end !== 'ics' && matchMedia('(pointer: coarse)').matches && navigator.canShare && navigator.canShare({ files: [one] })) { try { await navigator.share({ files: [one] }); return; } catch (e) { if (e && e.name === 'AbortError') return; } }
    const u = URL.createObjectURL(one), a = OS.el('a'); a.href = u; a.download = one.name; D.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); b.textContent = end === 'ics' ? 'Opened for your calendar' : 'Saved'; }); return b; };
  addEventListener('jarvis:reply', () => {
    const r = extra, box = D.querySelector('#ans .jacts'), f = $('ansFrom'); extra = null; D.querySelectorAll('.jpap').forEach((n) => n.remove()); if (r && r.paper && box) import('./paper.js?v=2').then((m) => m.show(r.paper, box, OS, again)).catch(() => {}); if (f) { f.textContent = f.textContent.replace(/( · )?Stayed on this phone/, r && (/^(claude|gpt|facts)$/.test(r.route) || (r.route !== 'none' && (r.sources || []).some((s) => /^https:/.test(s.url || '')))) ? '' : '$1Stayed on this ' + here); f.hidden = !f.textContent; } if (!r || !box) return; const add = [];
    (r.sources || []).slice(0, 4).forEach((s) => { const web = /^https:\/\//.test(s.url || ''); if (!web && !/^(sms|tel|mailto):/.test(s.url || '')) return; const a = OS.el('a', 'jsrc', String(s.title || s.url).slice(0, 60)); a.href = s.url; if (web) { a.target = '_blank'; a.rel = 'noopener noreferrer'; } add.push(a); });
    for (const [k, t] of [['by_risk', 'By risk a trade'], ['over_time', 'Month by month']]) if (r[k]) add.push(btn(t, () => import('../../jarvis/viz/stage.js?v=2').then((m) => m.show(r[k], {})).catch(() => {})));
    (r.files || []).filter((f) => f && f.name && typeof f.text === 'string').slice(0, 4).forEach((f) => add.push(keep(f)));
    if (r.tool === 'card_next' && r.id) { const turn = btn('Show the answer', () => { turn.replaceWith(OS.el('b', '', r.back), ...[['I knew it', true], ['Not yet', false]].map(([t, knew]) => btn(t, async () => { await OS.run('card_done', { id: r.id, knew }); again('next card'); }))); }); add.push(turn); }
    if (r.tool === 'guess_check') (r.due || []).slice(0, 1).forEach((g) => add.push(...[['It came true', true], ['It did not', false]].map(([t, came_true]) => btn(t, async () => { await OS.run('guess_close', { id: g.id, came_true }); again('check my guesses'); }))));
    if (add.length) { box.append(...add); box.hidden = false; }
  });

  /* two claps: wake, then talk back and forth with what the page already has ("Keep talking"), else the plain mic */
  const say = (t) => { const h = $('vhint'); h.textContent = t; h.hidden = !t; };
  const busy = () => D.hidden || (window.__jhud && window.__jhud.state !== 'idle' && window.__jhud.state !== 'alert') || !!window.JASK && window.JASK.open();
  async function wake() {
    dispatchEvent(new CustomEvent('jarvis:clap')); say('Two claps. I am listening.'); const mic = $('mic'); mic.dispatchEvent(new Event('pointerdown'));
    for (let i = 0; i < 12 && window.JASK && !window.JASK.open(); i++) { await new Promise((ok) => setTimeout(ok, 200)); const k = D.querySelector('.jline2 button'); if (k) k.click(); }
    if (!window.JASK || !window.JASK.open()) mic.click();
  }
  const row = OS.el('div', 'jplus'), css = OS.el('style', '', '.jplus{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:0 0 8px}.jplus button{min-height:44px;padding:8px 14px;font-size:15px}:root:not([data-jm=home]) .jplus{display:none}.jacts .jsrc{display:inline-flex;align-items:center;min-height:44px;padding:0 6px 0 0;color:rgb(var(--x6));font:600 16px/1.25 var(--rx-fb,inherit);text-decoration:underline;text-decoration-color:rgba(var(--x1),.65);text-underline-offset:4px}');
  const see = btn('Look at my screen', () => again('look at my screen')), clap = btn('', () => (mine ? claps3(!mine.on) : claps2(!ear))); let mine = null; see.className = clap.className = 'rm-chip';
  const mark = () => { const on = mine ? mine.on : !!ear; clap.textContent = on ? 'Two claps wake me: on' : 'Wake me with two claps'; clap.setAttribute('aria-pressed', on ? 'true' : 'false'); };
  const same = async () => { const c = ((await OS.get('stats')) || {}).claps; mine = c && c.available ? c : null; if (mine && ear) await claps2(false); mark(); return mine; };          // the computer's own listener, when it has one
  async function claps3(on) { if (on) again('listen for two claps'); else { say((await OS.run('claps_off')).say); await same(); } }          // on = his Yes, in the answer box like every other
  async function claps2(on) {
    if (!on) { if (ear) ear(); ear = null; try { localStorage.removeItem(KEY); } catch (e) { /* not kept */ } mark(); return false; }
    try { ear = await clapEar(wake, busy); try { localStorage.setItem(KEY, '1'); } catch (e) { /* this time only */ } say('Clap twice while this page is open. The sound stays on this computer.'); } catch (e) { ear = null; say('The microphone is blocked for this page, so I cannot hear claps.'); }
    mark(); return !!ear;
  }
  mark(); if (here === 'phone') row.append(...[['Three things today', 'make me the best I can be'], ['What can you do?', 'what can you do']].map(([t, q]) => { const b = btn(t, () => again(q)); b.className = 'rm-chip'; return b; }));          // a phone shows no screen to itself and sleeps in a pocket: there the two sentences that help most
  else { if (navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia) row.append(see); row.append(clap); } D.head.append(css); const hint = $('vhint'); if (hint) hint.before(row);
  same().then((c) => { try { if (!c && localStorage.getItem(KEY) === '1') claps2(true); } catch (e) { /* off */ } }); addEventListener('jarvis:reply', () => same());
  let top = null; try { top = parent !== window && parent.DESK; } catch (e) { /* another site's frame */ } if (!top) import('./news.js?v=1').then((m) => m.start(OS)).catch(() => {});          // what he says by himself; inside the desk, the desk does it
  return (J.plus = { ask, look, claps: claps2, wake, all: () => teams.then((M) => M && M.wake && M.wake('', true)) });          // all: every team is here (the tests of a team's page ask for it)
}
