// SEVERAL THINGS IN ONE SENTENCE, AND HIS ROUTINES (team HANDS, 2027-01-02). Pure: no page, no network. Used by the site (phone.js, ../extra/phone.js) and by the Claude-app JARVIS on his computer (tools/jarvis_deep/hands).
//   cut(text, { job, free }) -> ['open spotify', 'set a timer for 10 minutes', 'open maps'] | null
//        job(s)   is this piece an order of its own?      free(s)   does it carry his own words (a note, a message)? Then "and" belongs to the words, only "then" ends them
//        All or nothing: one piece nobody understands = null, and the sentence goes its usual way whole.
//   createRoutines({ storage, now }) -> { read(text), act(wish, { job, refuse }), steps(name), names() }
//        read     his sentence -> { do: 'run' | 'make' | 'add' | 'drop' | 'forget' | 'show' | 'list', name, steps?, step?, where? } | null        no side effect
//        act      everything but 'run' -> { text, say, follow }; what is saved are his own plain sentences, and each goes through the same gate again every time it runs
//   Kept on this device only ('jarvis.routines.v1'). A routine can hold nothing but openings, music, sound, windows and timers: never a task, a message, a trade, money or a delete.
export const KEY = 'jarvis.routines.v1';
const MAX = 8, one = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 400);
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s), low = (s) => one(s).toLowerCase().replace(/[’‘`]/g, "'").replace(/["“”]/g, '').replace(/[.!?,;:]+$/g, '').trim();
const HEAD = /^(?:(?:hey|ok|okay|yo|alright|all right|so|well|now|please|jarvis|sir|buddy|just|quickly|can you|could you|would you|will you|i want you to|i need you to|i'?d like you to|go ahead and|let'?s)\b[,.! ]*)+/i, TAIL = /(?:[ ,]+(?:for me|please|right now|real quick|jarvis|sir|thanks|thank you|ok|okay))+[.! ]*$/i;
export const strip = (t) => one(t, 600).replace(HEAD, '').replace(TAIL, '').replace(/[.! ]+$/, '').trim();

/* ------------------------------------------------------------------ one sentence, several orders */
const HARD = /\s*(?:;|\.\s(?=[a-z])|,?\s+(?:and )?(?:then|after that|afterwards)\b,?)\s*/i, SOFT = /\s*,\s*(?:and\s+|also\s+|plus\s+)?|\s+(?:and also|and|plus|as well as)\s+/i, OPENS = /^(open|launch|start|pull up|bring up|fire up|load|show me|close|quit)\s+(?:up\s+)?/i;
export function cut(text, o) {
  const t = strip(text), job = (s) => { try { return !!o.job(s); } catch (e) { return false; } }, free = o.free || (() => false); if (t.length < 6 || t.length > 320 || !(HARD.test(t) || SOFT.test(t))) return null;
  const out = []; for (const big of t.split(HARD).map((x) => one(x)).filter(Boolean)) { const L = pieces(big, job, free, out[out.length - 1], o.after); if (!L) return null; out.push(...L); }
  return out.length > 1 && out.length <= MAX ? out : null;
}
/** after his own words to somebody, these are plainly the next order and not part of the message */
const NEXT = /^(?:(?:put|add) .{2,80} (?:on|to|in) (?:my |the )?(?:calendar|planner|list|(?:\w+ )list|tasks)\b|remind me\b|set (?:a |an |the )?(?:\S+ ){0,3}?timer\b)/i;
function pieces(t, job, free, before, after) {
  const seps = []; let m, rest = t, at = 0; while ((m = SOFT.exec(rest))) { if (!m[0]) break; seps.push([at + m.index, at + m.index + m[0].length]); at += m.index + m[0].length; rest = t.slice(at); } const cuts = [0, ...seps.map((s) => s[1])], ends = [...seps.map((s) => s[0]), t.length], n = cuts.length; if (n > 9) return null;
  const verb = (s, prev) => { const v = OPENS.exec(prev || ''); return v && !OPENS.test(s) && !/^(?:tell|ask|give|make|let|help|explain|what|why|how|who|when|where|is|are|do|does|can|should|i|it|that|this|him|her|them|me|you|then|not|read|write|say|find|look|check|see|get|send|call|text|remind|add|go|try|be|stop|wait|play|pause|set|put|turn|start|mute|volume|search|note|type|lock|hide|switch|resume|next|cancel|create|build|write|schedule|book|message|email|facetime|minimi[sz]e|maximi[sz]e)\b/i.test(s) && /^(?:the |my )?[\w.&+' -]{1,34}$/.test(s) && s.split(' ').length <= 5 ? `${v[1].toLowerCase()} ${s}` : ''; };
  // from the left, the shortest piece that is an order and lets the rest be orders too: "play Simon and Garfunkel" stays one
  const go = (i, prev) => { if (i === n) return []; for (let j = i; j < n; j++) { const s = one(t.slice(cuts[i], ends[j])).replace(/^(?:and|also|then|plus)\s+/i, ''); if (!s) continue; const v = verb(s, prev), x = v && job(v) ? v : job(s) ? s : ''; if (!x || (free(x) && j < n - 1 && !(after && after(x) && NEXT.test(one(t.slice(cuts[j + 1])).replace(/^(?:and|also|then|plus)\s+/i, ''))))) continue; const r = go(j + 1, x); if (r) return [x, ...r]; } return null; };
  return go(0, before);
}

/* ------------------------------------------------------------------ routines */
/** ready-made ones. What a device cannot do is left out there and said. mac / win / phone / web: where a step is for */
const READY = {
  'work mode': { also: ['work time', 'work', 'work setup', 'lock in', 'lock in mode', 'deep work', 'get to work', 'grind mode', 'grind time', 'business mode', 'work day', 'office mode'], steps: ['open calendar', 'open gmail', 'open notes', 'volume 30', 'play lofi beats', 'set a timer for 50 minutes'] },
  'focus mode': { also: ['focus', 'focus time', 'deep focus', 'concentration mode'], steps: ['play lofi beats', 'volume 25', 'set a timer for 25 minutes'] },
  'movie night': { also: ['movie time', 'movie mode', 'film night', 'cinema mode', 'movies', 'netflix and chill', 'tv time', 'show time'], steps: ['pause the music', 'open netflix', 'volume 60'] },
  'morning routine': { also: ['morning mode', 'morning setup', 'start my day', 'my morning', 'day start'], steps: ['open calendar', 'open weather', 'open gmail', 'play morning coffee'] },
  'gym time': { also: ['gym mode', 'workout mode', 'workout time', 'gym', 'training mode'], steps: ['play workout mix', 'set a timer for 60 minutes'] },
  'study mode': { also: ['study time', 'study', 'homework mode', 'homework time', 'school mode'], steps: ['open notes', 'open google docs', 'play lofi beats', 'volume 25', 'set a timer for 45 minutes'] },
  'game night': { also: ['game mode', 'gaming mode', 'game time', 'gaming time'], steps: ['open discord', 'open twitch', 'volume 50'] },
  'party mode': { also: ['party time', 'party'], steps: ['play party hits', 'volume 80'] },
  'chill mode': { also: ['chill time', 'relax mode', 'relax', 'chill', 'wind down', 'wind down mode', 'evening mode', 'calm mode'], steps: ['play chill mix', 'volume 20'] },
  'cooking mode': { also: ['cooking time', 'dinner mode', 'kitchen mode'], steps: ['open youtube', 'play dinner jazz', 'set a timer for 30 minutes'] },
  'reading mode': { also: ['reading time', 'read mode'], steps: ['play soft piano', 'volume 15', 'set a timer for 30 minutes'] },
};
/** alone these are words of a talk ("work", "focus", "chill"): they need "mode", "start" or the like in front */
const LOOSE = new Set(['work', 'focus', 'study', 'gym', 'party', 'relax', 'chill', 'movies', 'my morning', 'lock in', 'get to work', 'start my day', 'work day', 'deep work']);
const GO = '(?:(?:start|run|do|begin|activate|enable|launch|open|set up|put on|turn on|switch on|go into|go to|switch to|enter|get into|engage|trigger|hit|kick off|time for|it\'?s(?: time for)?|it is(?: time for)?|i(?:\'?m| am) (?:in|going into)|put me in(?:to)?|set me up for|get me ready for|get ready for|give me|let\'?s (?:do|start|go))\\s+)';
const VERBS = '(?:open|launch|start|play|pause|put|set|turn|volume|mute|close|quit|hide|minimi[sz]e|show|pull up|bring up|go to|load|search|dim|lock|fire up)';
const NUM = { a: 1, an: 1, one: 1, two: 2, three: 3, five: 5, ten: 10, fifteen: 15, twenty: 20, 'twenty five': 25, thirty: 30, forty: 40, 'forty five': 45, fifty: 50, sixty: 60, ninety: 90 }, SPAN = `((?:\\d{1,3}|half an|${Object.keys(NUM).sort((a, b) => b.length - a.length).join('|')}))[ -]?(minute|min|hour|hr)s?`;
/** "25 minute" -> minutes, or 0 */
const mins = (n, u) => { const v = /^half/.test(n) ? 0.5 : /^\d/.test(n) ? +n : NUM[n.replace('-', ' ')] || 0, k = Math.round(/^h/.test(u) ? v * 60 : v); return k >= 1 && k <= 480 ? k : 0; };
/** a job of his ("the website job"): what belongs to it he says once */
const JOB = /\b(?:job|project|client|work|shoot|gig|class|course|show|podcast|stream|video)$/i;
const NAME = "[a-z0-9][a-z0-9 '&+-]{1,38}?", NO = /\b(?:tasks?|to-?dos?|lists?|reminders?|events?|habits?|goals?|trades?|trading|positions?|orders?|bots?|pass(?:word|code)|money|accounts?|e-?mails?|messages?)\b/i;
/** only these may stand in a routine: things that open, sound, arrange or count down. Nothing that keeps, changes, sends or deletes something of his */
const MAY = /^(?:open|launch|start|pull up|bring up|fire up|go to|load|play|put on|pause|stop the music|resume|next song|volume|turn (?:it|the (?:volume|sound|music)) (?:up|down)|louder|quieter|mute|unmute|close|quit|hide|minimi[sz]e|show (?:the |my )?desktop|put .{2,60} (?:on the )?(?:left|right|side by side|full ?screen)|set (?:a |me a |the )?timer|(?:\d+|an?|half an) .{0,20}timer|search|dim|lights?|turn (?:on|off) (?:the )?(?:lights?|do not disturb|dark mode)|do not disturb|dark mode|light mode|set (?:the )?volume|switch to|take me to)\b/i;
const SHUT = /\b(?:ninja ?trader|tradovate|rithmic|brokerage|buy|sell|short|flatten|arm|disarm|contracts?|nq|mnq|password|passcode|pay|send|post|text|message|call|e-?mail|delete|erase|trash|terminal|powershell|checkout|positions?|entries|go (?:long|short)|(?:long|short) (?:on|in)|orders?|live account|play the market|(?:start|resume|turn|load|launch|open|run|go|switch|take|fire|pull|bring|close|quit|pause|hide)\b.*\b(?:trades|bots?)|(?:start|resume|turn|load|launch|go|switch|fire)\b.*\b(?:trading|card)(?! ?view)|(?:start|launch|resume|open|close|quit|pause|fire up|switch to) (?:the |my )?(?:atlas|lit|b[l]itz|zlarior)|hide .*\bstop$|close (?:my |the )?(?:\w+ )?(?:accounts?|cards?)|unlock)\b/i;
/** "my class is open to everyone", "the show is open late": talk about a place, no order */
const STATE = /^(?:open|close|start|load|show|play)(?:$| (?:to|for|on|at|in|until|till|late|early|now|again|today|tonight|tomorrow|all|every|from|by|soon|with|this|next|and (?:running|ready|busy))\b)/i;
export const may = (s) => MAY.test(strip(s)) && !SHUT.test(s);

export function createRoutines(o = {}) {
  const store = o.storage || { getItem: () => null, setItem() {} }, now = o.now || Date.now;
  const load = () => { try { const x = JSON.parse(store.getItem(KEY) || '{}'), r = {}; if (x && typeof x === 'object' && !Array.isArray(x)) for (const k of Object.keys(x).slice(0, 60)) if (x[k] && Array.isArray(x[k].steps)) r[k] = { steps: x[k].steps.filter((s) => typeof s === 'string').map((s) => one(s, 160)).filter(may).slice(0, MAX) }; return r; } catch (e) { return {}; } };
  const save = (f) => { const x = load(); f(x); try { store.setItem(KEY, JSON.stringify(x)); return true; } catch (e) { return false; } };
  const key = (s) => low(s).replace(/^(?:my|the|our|a|an)\s+/, '').replace(/\s+routine$/, (m, i, all) => (/^(?:morning)$/.test(all.slice(0, i)) ? m : '')).trim();
  /** his word -> the name it is kept under, or '' */
  function known(said, own) { const k = key(said), mine = load(); for (const x of [k, k + ' mode', k.replace(/ (?:mode|time|night)$/, '')]) if (x && mine[x] && (x !== k.replace(/ (?:mode|time|night)$/, '') || x === k)) return x; for (const [n, r] of Object.entries(READY)) if (n === k || r.also.includes(k)) return n; return own && k.length < 40 ? k : ''; }
  /** the same job under a shorter or longer name: "website", "website job" */
  function job(said) { const k = key(said), b = k.replace(/ (?:job|project|client|work)$/, ''), mine = load(); return [k, b, b + ' job', b + ' project', b + ' client', b + ' work'].find((x) => mine[x]) || ''; }
  const steps = (n) => (load()[n] || READY[n] || { steps: [] }).steps.slice();
  const tell = (L) => L.map((s) => s.replace(/^open /i, '').replace(/^set a timer for /i, 'timer ')).join(', ');

  function read(text) {
    let t = strip(text), where = '', m; if (!t || t.length > 320) return null; const w = /[ ,]+on (?:my |the )?(mac|macbook|laptop|pc|computer|windows pc)$/i.exec(t); if (w) { where = /^pc|windows/i.test(w[1]) ? 'pc' : /computer/i.test(w[1]) ? 'computer' : 'mac'; t = t.slice(0, w.index); } const s = low(t), W = where ? { where } : {};
    if (/^(?:what|which|show(?: me)?|list)(?: are)? (?:all )?(?:of )?(?:my |the |your )?(?:routines|modes)(?: do i have| do you (?:have|know)| are there| can i (?:say|use|run))?$/.test(s) || /^my routines$/.test(s)) return { do: 'list' };
    // teaching: "my work mode is open Slack, Notes and play lofi", "when I say movie night, open Netflix and turn it up", "make a routine called deep work: ..."
    if ((m = new RegExp(`^(?:when(?:ever)? i say|if i say|every time i say) (${NAME})[, ]+(?:then |please |you |just )*(${VERBS}\\b.+)$`, 'i').exec(t)) || (m = new RegExp(`^(?:make|create|add|build|save|set up|new)(?: me)?(?: an?| the| my)?(?: new)? (?:routine|mode|setup) (?:called |named |for )?["“']?(${NAME})["”']?(?: that| which| to|:|,| -)+ *(${VERBS}\\b.+)$`, 'i').exec(t)) || (m = new RegExp(`^(?:for |my |the )?(${NAME}) (?:is|means|should be|should|will|does|=|:)\\s*:? ?(${VERBS}\\b.+)$`, 'i').exec(t)) && (/\S \b(?:mode|night|time|routine|setup)$/i.test(m[1]) || load()[key(m[1])]) || (m = new RegExp(`^(?:change|set|make) (?:my |the )?(${NAME}) to:? (${VERBS}\\b.+)$`, 'i').exec(t)) && known(m[1])) return STATE.test(m[2]) ? null : { do: 'make', name: known(m[1], true), words: m[2] };
    // "for the website job open Gmail and Notes", "the website job is open ...", "I need Figma and Notes for the website job"; after his "open everything I need for ..." also just "open Gmail and Notes"
    if (!NO.test((/\bfor (?:the |my )?([a-z0-9 '&+-]+)$/i.exec(t) || [])[1] || '')) {
      if (((m = new RegExp(`^for (?:the |my )?(${NAME}),? (?:please |you |always |i (?:need|want|use) (?:you to )?)*(${VERBS}\\b.+)$`, 'i').exec(t)) || (m = new RegExp(`^(?:the |my )?(${NAME}) (?:is|means|needs|=|:)\\s*:? ?(${VERBS}\\b.+)$`, 'i').exec(t))) && (/\S /.test(key(m[1])) && JOB.test(m[1]) || job(m[1])) && !NO.test(m[1]) && !STATE.test(m[2])) return { do: 'make', name: job(m[1]) || key(m[1]), words: m[2] };
      const I = new RegExp(`^i (?:need|use|want) (.{2,160}) for (?:the |my )?(${NAME})$`, 'i').exec(t), F = !I && new RegExp(`^for (?:the |my )?(${NAME}),? i (?:need|use|want) (.{2,160})$`, 'i').exec(t), n = I ? I[2] : F ? F[1] : '', list = I ? I[1] : F ? F[2] : '';
      if (n && (JOB.test(n) || job(n)) && !NO.test(n) && !NO.test(list) && !/^to\b|(?:^|,|\band) *(?:an?|some|more|new|better|help|time|people|\d+|one|two|three|four|five|six|ten)\b/i.test(list)) return { do: 'make', name: job(n) || key(n), words: 'open ' + list };
    }
    if (wait && now() - wait.at < 180000 && (m = /^(?:(?:it(?:'s| is)|i need|just|that(?:'s| is)|you) )?(?:open |launch )(.{2,200})$/i.exec(t)) && /,| and /.test(t)) return { do: 'make', name: wait.name, words: 'open ' + m[1], go: true }          /* go: kept AND opened now, it may have been a plain wish */;
    if ((m = new RegExp(`^(?:add|put|include) (.{2,60}?) (?:to|in|into) (?:my |the )?(${NAME})$`, 'i').exec(t)) && known(m[2]) && /\b(?:mode|night|time|routine|setup)$/i.test(m[2])) return { do: 'add', name: known(m[2]), step: m[1] };
    if ((m = new RegExp(`^(?:take|remove|drop|leave|cut|delete) (.{2,60}?) (?:out of|from|off|out from) (?:my |the )?(${NAME})$`, 'i').exec(t)) && known(m[2]) && /\b(?:mode|night|time|routine|setup)$/i.test(m[2])) return { do: 'drop', name: known(m[2]), step: m[1] };
    if ((m = new RegExp(`^(?:what(?:'?s| is) in|what does|what do(?:es)? you do (?:in|for|on)|what happens (?:in|on|at|when i say)|show me) (?:my |the )?(${NAME})(?: do| mean| open| have)?$`, 'i').exec(s)) && known(m[1]) && !LOOSE.has(key(m[1]))) return { do: 'show', name: known(m[1]) };
    if ((m = new RegExp(`^(forget|delete|remove|reset|get rid of) (?:my |the )?(${NAME})$`, 'i').exec(s)) && (known(m[2]) || job(m[2])) && /\b(?:mode|night|time|routine|setup|job|project|client)$/i.test(m[2])) return { do: 'forget', name: job(m[2]) || known(m[2]) };
    /* "start a 25 minute focus block", "pomodoro", "gym time for 45 minutes": the same routine with his own length */
    const B = `(?:focus|deep ?work|deep focus|concentration|pomodoro)(?: (?:block|session|sprint|time|timer|round|mode))?`; let f = null, n0 = '';
    if ((m = new RegExp(`^(?:${GO}|(?:block|set|i need|i want) )?(?:a |an |my |one )?(?:new )?(?:${SPAN} (?:of )?)?${B}$`).exec(s)) && (m[1] || /\b(?:block|session|sprint|round|pomodoro)\b/.test(s)) || (m = new RegExp(`^(?:${GO}|(?:set|i need|i want) )?(?:a |an |my )?${B} (?:for|of) ${SPAN}$`).exec(s))) { n0 = 'focus mode'; f = m[1] ? mins(m[1], m[2]) : 25; }
    else if ((m = new RegExp(`^(${GO})?(?:my |the )?(${NAME}) for ${SPAN}$`).exec(s)) && (n0 = known(m[2])) && (m[1] || !LOOSE.has(key(m[2])))) f = mins(m[3], m[4]);
    if (n0 && f) { const L = steps(n0).filter((x) => !/\btimer\b/i.test(x)); return { do: 'run', name: n0, steps: [...L.slice(0, MAX - 1), `set a timer for ${f} minute${f === 1 ? '' : 's'}`], own: !!load()[n0], ...W }; }
    /* "open everything I need for the website job": his own set of pages for a job. Unknown: he is asked once */
    if ((m = new RegExp(`^(?:open|get|pull up|bring up|launch|load|set up)(?: me)?(?: up)? (?:everything|all|whatever|all the (?:things|stuff|pages|apps)|the (?:things|stuff|pages|apps)|my (?:things|stuff|pages|apps))(?: that)?(?: i(?:'ll| will)? (?:need|use))? for (?:the |my |this )?(${NAME})$`).exec(s)) || (m = new RegExp(`^(?:set (?:me|everything|things) up|get (?:me |everything )?ready) (?:for|to work on) (?:the |my )?(${NAME})$`).exec(s)) && (JOB.test(m[1]) || job(m[1]))) {
      if (NO.test(m[1]) || SHUT.test(m[1])) return null; const k = job(m[1]) || known(m[1]); return k ? { do: 'run', name: k, steps: steps(k), own: !!load()[k], ...W } : { do: 'ask', name: key(m[1]) };
    }
    const g = new RegExp(`^${GO}(?:my |the |some )?(${NAME})(?: now| again| time)?$`, 'i').exec(s), n = known(g ? g[1] : s) || (g && known(g[1] + ' time')) || known(s); if (!n || s.split(' ').length > 9) return null;
    if (!g && LOOSE.has(key(s)) && !load()[key(s)]) return null; if (g && /^(?:open|give me|do|put on|go to|hit|i'?m in|it'?s)\b/.test(s) && LOOSE.has(key(g[1]))) return null; return { do: 'run', name: n, steps: steps(n), own: !!load()[n], ...W };
  }

  let wait = null; const A = (text, x) => ({ ok: true, text, say: text, links: [], private: true, intent: 'routine', ...x }), refuse = (w, x) => (x && x.refuse && x.refuse(w)) || '';
  /** make, add, drop, forget, show, list. x.job(s) = can this device do that piece? x.refuse(s) = the sentence that refuses, or '' */
  function act(w, x = {}) {
    const N = cap(w.name || ''), ok = (s) => may(s) && (!x.job || x.job(s)), no = (w.words && refuse(w.words, x)) || (w.step && refuse(w.step, x)); if (no) return A(no, { ok: false });
    wait = w.do === 'ask' ? { name: w.name, at: now() } : w.do === 'make' ? null : wait;
    if (w.do === 'ask') return A(`I do not know yet what belongs to the ${w.name}. Tell me once: "for the ${w.name} open Gmail, Notes and Google Drive". From then on your sentence opens it all.`, { ok: false, say: `What belongs to the ${w.name}? Say: open this, this and this. I keep it.` });
    if (w.do === 'list') { const L = [...new Set([...Object.keys(load()), ...Object.keys(READY)])]; return A(`${L.length} routines. Say the name and it happens:\n${L.slice(0, 14).map((n) => `- ${cap(n)}: ${tell(steps(n))}`).join('\n')}\nYours: "my work mode is open Notes, play jazz and set a timer for 40 minutes".`, { say: `${L.length} of them. They are on the screen.`, follow: L.slice(0, 3).map(cap) }); }
    if (w.do === 'show') return A(`${N}: ${tell(steps(w.name))}. Change it with "add Discord to ${w.name}" or "take ${tell(steps(w.name).slice(0, 1))} out of ${w.name}".`, { follow: [N] });
    if (w.do === 'forget') { const had = !!load()[w.name]; save((k) => { delete k[w.name]; }); return A(had ? (READY[w.name] ? `${N} is back to how I made it: ${tell(READY[w.name].steps)}.` : `Forgotten: ${w.name}.`) : `${N} is mine, not yours. Say "my ${w.name} is ..." and I use your version.`); }
    if (w.do === 'make') {
      const L = may(w.words) && !cut(w.words, { job: may }) ? [strip(w.words)] : cut(w.words, { job: ok }) || cut(w.words, { job: may }); if (!L) return A(`I could not read all of it. A routine opens things, plays music, sets the sound, places windows and starts a timer. Like: "my ${w.name} is open Notes, play jazz and set a timer for 40 minutes".`, { ok: false });
      return save((k) => { k[w.name] = { steps: L.slice(0, MAX), at: now() }; }) ? A(`Kept. "${N}": ${tell(L)}.`, { ...(w.go ? { go: L } : {}), say: `Kept. Say ${w.name} and I do it.`, follow: [N] }) : A('This device does not let me keep that.', { ok: false });
    }
    const L = steps(w.name), said = strip(w.step);
    if (w.do === 'add') { const s = [said, 'open ' + said.replace(/^(?:the|my) /i, '')].find(may); if (!s || NO.test(said)) return A(`"${said}" does not fit in a routine. I can open, play, set the sound, place windows and start a timer.`, { ok: false }); if (L.length >= MAX) return A(`${N} is full with ${MAX} steps. Take one out first.`, { ok: false }); if (!L.some((z) => low(z) === low(s))) L.push(s); save((k) => { k[w.name] = { steps: L, at: now() }; }); return A(`${N} has ${said} now: ${tell(L)}.`, { say: `${cap(said)} is in.`, follow: [N] }); }
    const q = low(said).replace(/^(?:the|my) /, ''), M = L.filter((z) => !low(z).includes(q)); if (M.length === L.length) return A(`${cap(said)} is not in ${w.name}. In it: ${tell(L)}.`, { ok: false }); if (!M.length) return A(`Then nothing would be left. Say "forget ${w.name}" for that.`, { ok: false }); save((k) => { k[w.name] = { steps: M, at: now() }; }); return A(`${N} without ${said}: ${tell(M)}.`, { say: `${cap(said)} is out.`, follow: [N] });
  }
  return { read, act, steps, names: () => [...new Set([...Object.keys(load()), ...Object.keys(READY)])], ready: READY };
}
