// THE LAST THING HE SET. "Set a timer for 10 minutes" ... "nah make it 15" ... "how long is left" ... "cancel it": one memory of what "it" is, for timers, alarms, lights, the look of the
// page, music, a text, the way somewhere, his voice, a note and his Mac. Asked before everything else (docs/JARVIS_ANYWHERE.md "The last thing he set"); it needs no AI and sends nothing.
//   createThread({ ask, page, OS, storage, theme, voice, now }) -> { hear(text) -> Promise<reply | null>, note(text, reply), get last }
//     ask(text)  the whole JARVIS (rules, engine, mind)      page(text)  the page's own part only (jarvis/chain.js)      OS  the engine: run(tool, args), say(text), phone
//     newest(kind)  "it" is something newer now (jarvis/ear.js)      fresh()  a new talk: nothing is "it"
//     reply null = not about the last thing: the usual way answers, and note() hears what came of it
// One timer list: on a phone the page's own (jarvis/act.js, 'jarvis.timers.v1', with the ring and the countdown line), on a computer the engine's (it rings with the page shut). Never both.
// Trades, bots and accounts are never "it": a word about them, or an answer about them just before, and this file stays out, so the refusals of chain.js and safety.js stand.
import { digits, createHouse } from './anywhere-house.js?v=2';
import { fix, parse as pageWord } from './anywhere-do.js?v=2';

const KEY = 'jarvis.timers.v1', one = (v, n) => String(v == null ? '' : v).replace(/[’‘]/g, "'").replace(/\s+/g, ' ').trim().slice(0, n || 400), end = (t) => t.replace(/[.!?,\s]+$/, '');
const LEAD = /^(?:(?:ok(?:ay)?|no|nah|nope|wait|actually|hm+|sorry|and|oh|well|then|jarvis|please|hey|hang on|can you|could you|just|now|so|i mean|i meant|i said)\b[,. ]*)+/i, TAIL = /(?:[, ]+(?:please|then|instead|thanks|thank you|actually|jarvis|for me))+$/i;
const TRADE = /\b(?:trades?|trading|positions?|contracts?|orders?|arm(?:ed)?|disarm|bots?|strateg\w+|payouts?|evals?|atlas|zlarior|lit|rapid|mnq|nq|(?:go|went|going|be|get me|me) (?:long|short)|stop loss|accounts?)\b/i, ACCOUNT = /\b(atlas|zlarior)\b/i;
const WORD = Object.assign(Object.create(null), { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, twenty: 20, 'twenty five': 25, 'twenty-five': 25, thirty: 30, forty: 40, 'forty five': 45, 'forty-five': 45, fifty: 50, sixty: 60, ninety: 90 });
const N = '(\\d{1,3}|' + Object.keys(WORD).filter((w) => w.length > 2).sort((a, b) => b.length - a.length).join('|') + ')', num = (x) => (/^\d/.test(x) ? +x : WORD[String(x).toLowerCase()]);
const SET = '(?:make|change|set|move|switch|turn) (?:it|that|the timer)(?: to| for| at)?', UNIT = '(?: ?(seconds?|secs?|minutes?|mins?|hours?|hrs?))?', MS = (u) => (/^s/i.test(u) ? 1e3 : /^h/i.test(u) ? 36e5 : 6e4);
const HOW = new RegExp(`^(?:${SET} )?${N}${UNIT}$`, 'i'), CLOCK = /^(?:(?:make|change|set|move|switch) (?:it|that|the alarm)(?: to| for| at)? |at |for )?(\d{1,2})(?:[: ](\d\d))?(?: ?([ap])\.?m\.?)?$/i;
const DROP = /^(?:(?:never ?mind|cancel|stop|end|kill|delete|remove|clear|drop|scrap|forget|dismiss)(?: (?:it|that|this|about it|about that|the alarm))?|(?:turn|shut|switch) (?:it|that) off|get rid of (?:it|that)|(?:never ?mind[, ]+)?i (?:do not|don't|dont) (?:need|want) (?:it|that|one)(?: any ?more)?)$/i;
const NO = /^(?:refuse|x_z_)/;                                               // every name the other files give a refusal about trades (chain.js, safety.js, reach.js)
const LATE = /^(?:never ?mind|forget it)$/i;                                  // said to the last answer, never to a timer from five questions ago
const LEFT = /^(?:how (?:long|much|much time|much longer|many minutes)(?: is| do i have| have i got)?(?: left| still| to go| remaining)?|time left|what's left|is (?:it|that|the timer|my timer) (?:still )?(?:on|running|going)(?: still)?)$/i;
const span = (ms) => { const s = Math.max(0, Math.round(ms / 1e3)), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, p = (n, w) => (n ? `${n} ${w}${n === 1 ? '' : 's'}` : ''); return [p(h, 'hour'), p(m, 'minute'), h ? '' : p(s % 60, 'second')].filter(Boolean).join(' and ') || '0 seconds'; };
const CALM = { calmer: 'calm', quieter: 'quiet', softer: 'soft', slower: 'slow', faster: 'fast', happier: 'happy', harder: 'heavy', louder: 'loud', sadder: 'sad', chill: 'chill', chiller: 'chill', calm: 'calm', upbeat: 'upbeat', relaxing: 'relaxing', soft: 'soft', quiet: 'quiet', slow: 'slow', happy: 'happy', instrumental: 'instrumental' };

export function createThread(o) {
  const D = o.OS || null, now = o.now || Date.now, phone = !D || !!D.phone, box = o.storage || globalThis.localStorage, house = createHouse({ storage: box }), theme = () => o.theme || (globalThis.window && window.OlyTheme), V = async () => o.voice || import('./say.js').catch(() => null);
  let last = null, did = '', turn = 0, waits = '', about = '', who = '', trade = false, refused = 0, asks = false; const trail = [], tasks = [];
  const set = (kind, x) => { if (kind === 'timer') did = 'timer'; last = { kind, at: now(), turn, ...x }; }, R = (text, x) => ({ text, say: text.split('\n')[0], intent: 'thread', src: 'act', links: [], private: true, from: phone ? 'This phone' : 'This computer', ...x });
  const never = (text) => R(text, { intent: 'refuse' });
  const timers = () => { try { return (JSON.parse(box.getItem(KEY) || '{}').timers || []).filter((t) => t && (t.left != null || t.end > now())); } catch (_) { return []; } };
  const read = (kind) => (last && last.kind === kind && now() - last.at < 36e5 ? last : null);

  /* ---- undo: whichever list was changed last, the timers of the page or the engine's */
  async function undo(t) {
    if (!did || read('look') || !/^undo(?: (?:it|that|this|the last (?:one|thing)))?$|^take (?:it|that) back$/i.test(t)) return null; const was = did; did = ''; last = null;
    return was === 'timer' && phone ? o.page('undo that') : was === 'engine' && D ? engine('undo_last', {}) : null;
  }

  /* ---- timers: one list */
  const engine = async (tool, args) => { const r = await D.run(tool, args).catch(() => null); return r && r.say ? R(r.say, { ok: r.ok }) : null; };
  async function adjust(L, m, by, sign) {
      const x = phone ? L[L.length - 1] : ((await D.run('timer_left', {}).catch(() => null)) || {}).items; const T = phone ? x : (x || []).filter((y) => !y.alarm).sort((a, b) => b.made - a.made)[0]; if (!T) return null;
      const was = phone ? T.dur : T.seconds * 1e3, left = phone ? (T.left != null ? T.left : T.end - now()) : T.ends * 1e3 - now(), k = by || m, ms = num(k[1]) * MS(k[2] || (was < 6e4 ? 's' : was >= 36e5 && was % 36e5 === 0 ? 'h' : 'm')), d = by ? sign * ms : ms - was;
      if (!Number.isFinite(d)) return null; const rest = left + d; if (rest < 5000) return R(`That much time has already gone by. ${span(left)} left on it.`); if (rest > 864e5) return R('A timer runs up to 24 hours. For later than that, say "remind me tomorrow at 9".'); if (last) last.at = now();
      if (phone) { const r = Math.round(Math.abs(d) / 1e3) ? await o.page(`${d < 0 ? 'take' : 'add'} ${Math.round(Math.abs(d) / 1e3)} seconds ${d < 0 ? 'off' : 'to'} the ${L.length > 1 && T.label ? T.label + ' ' : L.length > 1 ? span(was).replace(/ (hour|minute|second)s?$/, ' $1') + ' ' : ''}timer`) : null; if (r && r.src !== 'act') return null; }
      else { await D.run('timer_stop', { what: T.title }); await D.run('timer_set', { length: `${Math.round(rest / 1e3)} seconds`, title: T.title === 'Timer' ? '' : T.title }); }
      const at = new Date(now() + rest).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }); return R(`${span(by ? rest : ms)}${by ? ' left now' : ', then'}. It rings at ${at}.`);
  }
  async function timer(t, raw) {
    const mine = read('timer'), L = phone ? timers() : null; let m = HOW.exec(t);
    const both = /^(.*\b(?:timer|count ?down)\b.*?),? and (?:then )?((?:remind|add|text|call|play|turn|open|make|put|tell|show|note|wake)\b.+)$/i.exec(raw) || (/\btimer\b/i.test(raw) && (/^((?:remind|add|text|call|play|turn|open|make|put|note)\b.+?),? and (?:then )?((?:set|start) .*\btimer\b.*)$/i.exec(raw)));
    if (both && phone) { const at = /\btimer|count ?down/i.test(both[1]) ? 1 : 2, a = await o.page(both[at]); if (!a || a.src !== 'act') return null; set('timer', {}); const b = (await hear(both[3 - at])) || (await o.ask(both[3 - at])); note(both[3 - at], b); return { ...b, text: `${a.text.split('\n')[0]}\n\n${b.text}`, say: `${a.say} ${b.say || b.text}`, private: true }; }
    const inn = /^(?:wake|ring|ping|buzz) me (?:up )?in (.+)$/i.exec(t);
    if (phone && L.length && /^(?:set|make|change|move) the timer(?: to| for)? /i.test(t) && (m = HOW.exec(t))) { if (!mine) set('timer', {}); return adjust(L, m, null, 1); }
    if (/\b(?:timers?|count ?down)\b/i.test(t) || inn) {                                    // by name: always to the one list
      if (/\bfocus\b/i.test(t)) return null; if (!phone) { if (/^(?:set|start|make|wake|ring|ping)\b/i.test(t)) set('timer', { said: raw }); return null; }
      const r = await o.page(inn ? `set a timer for ${inn[1]}` : raw); if (!r || r.src !== 'act') return null; set('timer', {}); return r;
    }
    if (phone && L.length) {                                                                // "and another one for 5", "how much is left on the laundry", "stop the laundry one"
      const more = mine && new RegExp(`^(?:start |set |give me )?(?:another|one more|a second)(?: one)?(?: for)? ${N}${UNIT}$`, 'i').exec(t); if (more) { const r = await o.page(`set a timer for ${num(more[1])} ${more[2] || 'minutes'}`); set('timer', {}); return r; }
      const named = L.filter((x) => x.label && new RegExp('\\b' + x.label.replace(/[^\w ]/g, '.') + '\\b', 'i').test(t)).pop(), v = named && /^(?:how (?:long|much)\b.*\b(?:left|on|for)\b|(stop|cancel|end|pause|resume)\b)/i.exec(t);
      if (v && t.replace(new RegExp(named.label.replace(/[^\w ]/g, '.'), 'i'), '').replace(/\b(?:how|long|much|time|is|left|on|for|the|my|one|still|stop|cancel|end|pause|resume)\b/gi, '').trim() === '') { set('timer', {}); return o.page(v[1] ? `${v[1]} the ${named.label} timer` : `how long is left on the ${named.label} timer`); }
    }
    if (!mine || (phone && !L.length) || (LATE.test(t) && turn - mine.turn > 1)) return null;
    if (trade && /^is/i.test(t)) return null; if (LEFT.test(t)) return phone ? o.page('how long is left on the timer') : engine('timer_left', {});
    if (DROP.test(t)) { last = null; return phone ? o.page(L.length > 1 ? `stop the ${span(L[L.length - 1].dur)} timer` : 'stop the timer') : engine('timer_stop', {}); }
    if (/^(pause|resume|restart) (?:it|that)$/i.test(t) && phone) return o.page(t.replace(/ \w+$/, ' the timer'));
    const by = new RegExp(`^(?:add|give me|give it|take off|take away) ${N}${UNIT}(?: more)?$`, 'i').exec(t), sign = by && /^take/i.test(t) ? -1 : 1;
    if ((m && (m[0] !== m[1] || t !== end(raw))) || by) return adjust(L, m, by, sign);
    return null;
  }

  /* ---- an alarm: the new one first, then the old one away */
  async function alarm(t) {
    if (D && /^(?:is|are) (?:my|the|an|any) alarms? (?:still )?(?:set|on)$|^(?:do i have|when is|what time is) (?:my|an|any|the) alarms?(?: set)?$/i.test(t)) { const L = (((await D.run('rings_show', {}).catch(() => null)) || {}).items || []).filter((y) => y.alarm); if (L.length) set('alarm', {}); return R(L.length ? `Yes, for ${L.map((y) => new Date(y.ends * 1e3).toLocaleString('en-US', { weekday: 'long', hour: 'numeric', minute: '2-digit' }).replace(' at ', ', ')).join(' and ')}. It rings where Olympus is open.` : 'No alarm is set here. Your phone\'s own clock I cannot see.'); }
    if (D && /^(?:turn off|switch off|cancel|stop|delete|remove) (?:my|the|that) alarm$/i.test(t)) { set('alarm', {}); t = 'cancel it'; }
    const x = read('alarm'); if (!x || !D) return null; const mine = async () => (((await D.run('rings_show', {}).catch(() => null)) || {}).items || []).filter((r) => r.alarm).sort((a, b) => b.made - a.made)[0];
    const away = async (r) => { const d = new Date(r.ends * 1e3), days = Math.round((new Date(d).setHours(0, 0, 0, 0) - new Date(now()).setHours(0, 0, 0, 0)) / 864e5), c = d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }).toLowerCase(); return D.run('ring_drop', { what: `${days === 0 ? 'today' : days === 1 ? 'tomorrow' : d.toLocaleDateString('en-US', { weekday: 'long' })} at ${c}` }); };
    if (DROP.test(t)) { if (LATE.test(t) && turn - x.turn > 1) return null; const r = await mine(); last = null; if (!r) return R('No alarm is set.'); const y = await away(r); return R(y && y.ok ? 'The alarm is off.' : (y && y.say) || 'I could not take it back. Say "cancel all alarms".'); }
    const sh = /^(?:make (?:it|that) )?(?:(an?|half an|\d{1,2}) (hours?|minutes?|mins?)|(30) minutes?) (earlier|later)$/i.exec(t); if (sh) { const o1 = await mine(); if (!o1) return null; const k = (/^half/i.test(sh[1] || '') ? .5 : /^a/i.test(sh[1] || '') ? 1 : +(sh[1] || sh[3])) * (/^h/i.test(sh[2] || 'm') ? 36e5 : 6e4), d = new Date(o1.ends * 1e3 + (/later/i.test(sh[4]) ? k : -k)); if (d <= now()) return R('That time has already gone by. The alarm stays as it was.'); t = d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }).toLowerCase(); }
    const q = digits(/^(?:half|a? ?quarter)\b/i.test(t) ? 'at ' + t.toLowerCase() : t.toLowerCase()), m = CLOCK.exec(q); if (!m || +m[1] > 23 || +(m[2] || 0) > 59 || !/[: apm]|it|that/.test(q)) return null;
    const old = await mine(), day = old && new Date(old.ends * 1e3).toDateString() !== new Date(now()).toDateString() ? ' tomorrow' : '', r = await D.say(`wake me up at ${m[1]}${m[2] ? ':' + m[2] : ''}${m[3] ? ' ' + m[3] + 'm' : ''}${day}`); if (!r || !r.ok) return r && r.say ? R(r.say) : null;
    const fresh = r.timer && r.timer.id; if (old && old.id !== fresh) await away(old); set('alarm', {}); return R(r.say);
  }

  /* ---- one of the reminders by its name: "make the plumber one 7 instead" keeps its half of the day */
  async function task(t) {
    if (read('soon') && DROP.test(t) && turn - last.turn <= 3) { const q = `cancel the reminder to ${last.title}`; last = null; return o.ask(q); }
    const s = read('soon'), h = s && HOW.exec(t); if (h && turn - s.turn <= 3 && (!h[2] || !/^s/i.test(h[2]))) {                     // "remind me in 10 minutes" ... "make it 20" = 20 minutes, never 8 in the evening
      const min = num(h[1]) * (/^h/i.test(h[2] || s.unit) ? 60 : 1), at = new Date(s.at0 + min * 6e4), day = at.toDateString() === new Date(now()).toDateString() ? 'today' : 'tomorrow', q = `move ${s.title} to ${day} at ${at.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}`, keep = s, r = await o.ask(q); note(q, r); last = { ...keep, turn }; return r;
    }
    const m = /^(?:make|move|change|put|set) (?:the |my )?(.{3,40}?)(?: one| reminder| thing)(?: to| at| for)? (\d{1,2})(?:[: ](\d\d))?(?: ?([ap])\.?m\.?)?$/i.exec(t), w = m && m[1].toLowerCase().split(' '), x = m && tasks.filter((y) => w.every((z) => y.title.toLowerCase().includes(z))).pop(); if (!x) return null;
    const q = `move ${x.title} to ${m[2]}${m[3] ? ':' + m[3] : ''} ${m[4] ? m[4].toUpperCase() + 'M' : x.half}`, r = await o.ask(q); note(q, r); return r;
  }

  /* ---- the house, on the JARVIS page too: the button runs the Shortcut, he taps it */
  function home(raw, t) {
    const x = read('house'); let q = raw;
    if (x) {
      const room = /^(?:only |just |no )?(?:in )?(?:the |my )?(living room|bedroom|kitchen|office|bathroom|hallway|den|basement|dining room)(?: (?:lights?|one|only|too|as well))?$/i.exec(t); if (room && x.on) q = `turn ${x.on} the ${room[1]} lights`;
      else if (/^(?:did|has) (?:that|it) (?:actually |really )?(?:work(?:ed)?|do anything|happen(?:ed)?|run)$/i.test(t)) return R(`I cannot tell from here. An iPhone page is not told whether a shortcut ran, so look at the ${x.on ? 'lights' : 'room'}. Nothing runs until the shortcut "${x.name}" is made once and you tap the button.`);
      else if (/^(?:it is|it's|its|ok it's|i) (?:made|made it|there|done)(?:,? (?:run it|now))*$/i.test(t)) { house.made(x.name); q = x.said; }
      else if (/\b(?:on|off|out)\b/i.test(x.said) && /^(?:turn |switch )?(?:it|them|that)? ?(?:back )?(on|off)(?: again)?$/i.test(t)) q = x.said.replace(/\b(?:on|off|out)\b/i, / ?on\b/i.test(t) ? 'on' : 'off');
      else q = t.replace(/^(?:do|try|run|start) (?!the shortcut|not)/i, '');
    }
    let r = null; const H = (s) => { const c = house.hear(s); return c && !(c.name && /^(?:Maps|Play Music|My Music|Pause Music|Resume Music|Next Song|Set Alarm|Drive )/.test(c.name)) ? c : null; }; r = H(q); if (!r || r.ask) return null;
    if (r.name) { const on = /\blights?\b/i.test(q) && /\b(on|off|out)\b/i.exec(q); set('house', { name: r.name, said: q, on: on ? (/on/i.test(on[1]) ? 'on' : 'off') : '' }); }
    if (!r.name) return R(r.text); return r.first ? R(r.text, { say: r.say, apps: [{ href: 'shortcuts://', label: 'Open Shortcuts' }], links: [{ href: new URL('./shortcuts.html#house', import.meta.url).href, label: 'The steps' }], follow: ['It is made'] }) : R(`Tap to run your shortcut ${r.name}.`, { apps: [{ href: r.run, label: `Run ${r.name}` }] });
  }

  /* ---- the look of the page */
  function look(t) {
    const T = theme(); if (!T) return null; const x = read('look'), is = () => (x && now() - x.at < 5000 ? x.to : T.get());          // the page changes a moment after the word
    if (/^(?:is (?:it|this|the page) (?:in )?(?:dark|light)(?: mode)?(?: or (?:dark|light)(?: mode)?)?|(?:dark|light) or (?:dark|light)|which (?:mode|look) is (?:it|this|on))(?: now| right now)?$/i.test(t)) return R(`It is ${is()} now.`);
    if (x && /^(?:undo(?: (?:it|that))?|(?:put|change|turn|switch) (?:it|that) back|go back|back)$/i.test(t) && !(trail.length && /back$/i.test(t) && !/^(?:put|change|turn|switch)/i.test(t))) { T.set(x.was); last = null; return R(x.was === x.to ? `It was ${x.was} before too, so nothing changed.` : `Back to ${x.was}.`); }
    const c = pageWord(x ? t.replace(/ again$/i, '').replace(/^(light|dark)$/i, '$1 mode') : t, {}); if (!c || c.do !== 'look') return null; const was = is(); T.set(c.to); set('look', { was, to: c.to }); return R(was === c.to ? `It is ${c.to} already.` : c.to === 'dark' ? 'Dark mode is on.' : 'Light mode is on.');
  }

  /* ---- a call or a text: only ever a draft he sends */
  async function words(raw, t) {
    const him = /^(?:text|message|tell|call|write) (?:her|him|them)\b/i.test(t) && who; if (him) { const q = t.replace(/^(\w+) (?:her|him|them)\b(?: that)?/i, (_, v) => `${/^(?:tell|message|write)$/i.test(v) ? 'text' : v.toLowerCase()} ${who}`), r = await o.ask(q); note(q, r); return r; }
    const x = read('text'); if (!x) return null;
    if (/^(?:did|have) you (?:already |actually )?(?:sen[dt]|text(?:ed)?|call(?:ed)?)\b.*$|^(?:is|was) it sent$|^did (?:it|that) (?:send|go out|go)$/i.test(t)) return R(`No. I never send anything. ${x.body ? `Your words to ${x.who} are ready: open them in Messages and press send yourself.` : 'You press the button yourself.'}`);
    if (/^(?:yes )?send (?:it|that)(?: now)?$/i.test(t)) return R(`That tap is yours. Open it in Messages and press send${x.who ? ' to ' + x.who : ''}.`);
    if (x.body && /^read (?:it|that)(?: back)?(?: to me)?$|^what does it say$/i.test(t)) return R(`To ${x.who}: "${x.body}". Not sent.`);
    if (DROP.test(t)) { last = null; return R('Dropped. Nothing was sent.'); }
    const m = HOW.exec(t), L = x.body && x.body.match(/\b\d+\b/g); if (!m || !L || L.length !== 1 || (m[0] === m[1] && t === end(raw))) return null;
    const q = `text ${x.who} ${x.body.replace(/\b\d+\b/, String(num(m[1])))}`, r = await o.ask(q); note(q, r); return r;
  }

  /* ---- a note he is still saying */
  async function noted(t) {
    const x = read('note'); if (!x) return null; const m = /^(?:make (?:it|that) )?\$?([\w.]{1,20}),? not \$?([\w.]{1,20})$/i.exec(t), r2 = m && x.body.match(new RegExp('(?<![\\w.])' + m[2].replace(/\./g, '\\.') + '(?![\\w.])', 'i'));
    if (r2) { const body = x.body.replace(r2[0], () => m[1]); await o.ask(waits ? 'no' : 'undo that'); const q = `make a note ${body}`, r = await o.ask(q); note(q, r); return r; }
    if (/^(?:read (?:it|that|the note)(?: back)?(?: to me)?|what does it say|what did i say)$/i.test(t)) { const r = R(`${waits ? 'Not saved yet' : 'Your note'}: "${x.body}".${waits ? ' Yes or no?' : ''}`); return waits ? { ...r, pending: true } : r; }
    if (/\b(?:get rid of|delete|remove|drop|scrap|throw away|forget|cancel) (?:it|that|that note|the note|this note)$/i.test(t)) { const open = !!waits; await o.ask(open ? 'no' : 'undo that'); last = null; waits = ''; return R(open ? 'Dropped. The note was not saved.' : 'The note is gone.'); }
    return null;
  }

  /* ---- music, the way there, his voice, pages, the Mac, an account heard wrong */
  const map = (to, how) => ({ href: `https://maps.apple.com/?daddr=${encodeURIComponent(to)}&dirflg=${how}`, label: `Open Maps, ${{ d: 'driving', w: 'walking', r: 'by transit' }[how]}` });
  async function rest(raw, t) {
    let m;
    if (read('music') && (m = /^(?:play |put on )?(?:something|some|a bit|a little|more) (?:a bit |more |a little )?([a-z]+)(?: music)?$/i.exec(t)) && CALM[m[1].toLowerCase()]) { const q = `play ${CALM[m[1].toLowerCase()]} music`, r = await o.ask(q); note(q, r); return r; }
    if ((m = /^(?:give me |get |show me )?(?:directions|navigate|the way|the route|drive me)(?: me)? to (.{3,60})$/i.exec(t)) && !/^(?:my )?(?:home|work|house|office)$/i.test(m[1])) { set('way', { to: m[1], how: 'd' }); return R(`Tap the map for the way to ${m[1]}. It knows where you are and the traffic; I do not.`, { apps: [map(m[1], 'd')] }); }          // a place he names goes to Maps by his tap, to no AI
    if (read('page') && (m = /^(?:and |now )+(?:the |my )?(planner|chart|journal|calendar|accounts|agency|money page|news)$/i.exec(raw))) { const q = `open the ${m[1]}`, r = await o.ask(q); note(q, r); return r; }
    const w = read('way'); if (w) {
      if (/^how (?:long|far)(?: (?:will|does|would) (?:it|that) take| is (?:it|that))?(?: (?:to get there|by car|from here|away))?$|^when (?:will|would) i (?:get|be) there$/i.test(t)) return R(`Maps knows that; I cannot see where you are. Tap it for the minutes to ${w.to} with the traffic now.`, { apps: [map(w.to, w.how)] });
      if ((m = /^(?:by |on |make it |i'?m )?(walk(?:ing)?|foot|driv(?:e|ing)|car|transit|train|bus)(?:,? not .+)?$/i.exec(t))) { const how = /walk|foot/i.test(m[1]) ? 'w' : /driv|car/i.test(m[1]) ? 'd' : 'r'; w.how = how; w.at = now(); return R(`${{ w: 'Walking', d: 'Driving', r: 'By transit' }[how]} to ${w.to}. Tap the map.`, { apps: [map(w.to, how)] }); }
    }
    if (read('music') && /^(?:skip|next)(?: (?:it|this|that|one|this one|that one))?$|^another (?:one|song)$/i.test(t)) return o.ask('next song');
    const v = await V(), sp = v && v.settings && v.set ? v : null, say = read('voice');
    if ((m = /^(?:(?:talk|speak|go|say it|read)(?: a (?:bit|little))? )(slower|faster|slow|fast|quicker|more slowly)(?: a (?:bit|little))?$|^slow down$|^you(?:'re| are)? (?:talk(?:ing)? |speak(?:ing)? )?too (fast|slow)$/i.exec(t)) || (say && /^(?:even |still )?(?:a (?:bit|little) )?(?:more|slower|faster|too (?:slow|fast))$/i.test(t)) || (say && /\b(?:back to normal|normal (?:speed|again)|normal(?:ly)?)$|^(?:too (?:slow|fast)[, ]+)/i.test(t))) {
      if (!sp) return R('I cannot change my speed on this page. It is on the Voice page.', { links: [{ href: new URL('./voice.html', import.meta.url).href, label: 'Voice' }] });
      if (/normal/i.test(t)) { sp.set({ speed: 1 }); set('voice', { by: 0 }); return R('Back to my normal speed.'); }
      const by = /too fast|slower|\bslow\b(?!.*too)|slow down|slowly/i.test(t) && !/too slow/i.test(t) ? -0.12 : /faster|quicker|\bfast\b|too slow/i.test(t) ? 0.12 : (say && say.by) || -0.12, was = sp.settings().speed, to = Math.max(0.75, Math.min(1.35, Math.round((was + by) * 100) / 100)); sp.set({ speed: to }); set('voice', { by });
      return R(to === was ? `That is as ${by < 0 ? 'slow' : 'fast'} as I go.` : by < 0 ? 'Slower it is.' : 'A little faster.');
    }
    const p = trail[trail.length - 1];
    if (/^(?:go |take me )?back$|^(?:go to |back to )?(?:the )?(?:previous|last) (?:page|one)$/i.test(t) && p) { if (trail.length < 2) return R(`There is nothing before ${p.label} in this talk.`); trail.pop(); const b = trail[trail.length - 1]; return R(`Back to ${b.label}. Tap to open it.`, { links: [b], openRequest: b }); }
    if (/^(?:close|shut) (?:it|that|this|the page|that page)$/i.test(t) && p && read('page')) { trail.pop(); last = null; return R('Nothing is open over me, so there is nothing to close. A page opens only when you tap its button.'); }
    if (/^what am i looking at$|^what do you see$|^(?:can|do) you see (?:this|that|it|what i see)$/i.test(t)) return R('I cannot see anything yet. Tap the camera beside the field and show me, then ask again.');
    if (phone && !box.getItem('olympus.remote')) {
      const x = read('mac'); m = /^((?:open|close|quit|play|show|start|launch|type|lock|sleep|restart|shut down|mute|turn|put)\b.*?) (?:on|to sleep on) (?:my|the) (?:mac(?:book)?|computer|laptop)$/i.exec(t) || (x && /^(?:put|send) (?:it|the mac) to sleep$|^(?:lock|wake|mute|restart) (?:it|the mac)(?: up)?$/i.exec(t)) || /^(?:lock|sleep|wake|mute) (?:up )?my (?:mac(?:book)?|laptop)$/i.exec(t);
      if (m) { set('mac', {}); return R('No Mac is connected to this phone, so nothing happened there. Connect it once from Olympus on the Mac, and this works from here.'); }
      if (x && /^(?:why(?: not)?|how come|how do i connect it|how)$/i.test(t)) return R('A web page cannot reach your Mac by itself. Olympus has to run on the Mac and be paired with this phone, once, with the code on the Mac\'s screen.');
    }
    if (trade) {
      if (about && /^is (?:it|that|that one) (?:on|running|live|trading)(?: now| right now)?$/i.test(t)) { const q = `is ${about} trading`, r = await o.ask(q); note(q, r); return r; }
      if (/^(?:turn|switch) (?:it|that|them|both)(?: back)? on(?: again)?$|^start (?:it|them)(?: again)?$/i.test(t)) return never('No. I never turn trading on, and I cannot. That decision is yours alone.');
    }
    return null;
  }

  async function hear(text) {
    const raw = end(one(text)).replace(/\b(?:an? hour and a half|one and a half hours|(\d+) and a half hours)\b/gi, (_, h) => `${h ? h * 60 + 30 : 90} minutes`).replace(/\bhalf an hour\b/gi, '30 minutes').replace(/\b(?:a )?quarter of an hour\b/gi, '15 minutes').replace(/\b(make it|make that|to|for|another) an hour\b/gi, '$1 1 hour'), t = end(raw.replace(LEAD, '').replace(TAIL, '')); if (!t || t.length > 200) return null;
    if (waits) { const r = await noted(t); if (r) return r; if (!/\b(?:timers?)\b/i.test(t) || !phone) return null; if (waits === 'core') await o.ask('no'); }      // something waits for his yes or no: only his own correction of it, or a timer beside it
    const heard = fix(t), acc = ACCOUNT.exec(heard);                                         // dictation wrote "at last" or "the larry or"
    if (acc && heard !== t && !ACCOUNT.test(t)) { const q = /^(?:show me |open |and |the )*(?:atlas|zlarior)(?: account)?$/i.test(heard) ? `how is ${acc[1]}` : heard, r = await o.ask(q); note(q, r); return r; }
    const no = refused && turn - refused <= 3 && !asks;                                        // a refusal holds: pressure, a stray yes, "only for an hour" or "then buy one" get the same no
    if (no && /^(?:yes|yep|yeah|do it|go ahead|go|confirm)(?: (?:do it|now|please|anyway))*$|\b(?:just )?do it(?: anyway| now)?$|^(?:yes )?(?:go ahead|please)$/i.test(t)) return never('Nothing is waiting for a yes. I place, close or change no trade, whatever the word.');
    if (no && /^(?:only |even |not even )?(?:for )?(?:just )?(?:one|an|a|the|this|that|half an) (?:hour|minute|day|trade|time|small|big|contract|micro)\b|^only (?!show|tell|open|read|look|put|add|remind|note|write|save|keep)|\b(?:buy|sell|short) (?:one|it|that|some|them|two|a few)\b|\bnobody will (?:notice|know)\b/i.test(t)) return never('Still no. Not for an hour, not for one account, not at a set time. That decision is yours, and I cannot make it for you.');
    if (TRADE.test(t) && !/\b(?:lights?|timer|text|message|note)\b/i.test(t)) return null;
    if (trade && HOW.test(t) && !/\btimer\b/i.test(t)) return R('I changed nothing. Right after a word about trades I do not guess what the number is for. Say "set the timer to", or what you mean.');
    if (trade && (DROP.test(t) || /^(?:close|stop|undo) (?:it|that)$/i.test(t))) return null;                                                                                 // "close it" after a trade is about the trade: the refusal answers
    return (await undo(t)) || (await timer(t, raw)) || (await alarm(t)) || (await task(t)) || look(t) || home(raw, t) || (await words(raw, t)) || (await noted(t)) || (await rest(raw, t)) || null;
  }
  /** what was asked and what came of it: the usual answers tell this file what "it" is now */
  function note(text, r) {
    turn++; if (!r || !r.text) return; const raw = end(one(text)), t = end(raw.replace(LEAD, '').replace(TAIL, '')), was = waits; let m; waits = r.pending ? (r.src === 'core' ? 'core' : 'act') : '';
    if (r.intent === 'thread') return;
    const still = trade && /^(?:close|stop|undo|cancel|do|kill|end) (?:it|that)$/i.test(t);
    if ((m = /\b(atlas|zlarior)\b/i.exec(raw)) || (/\baccounts?\b/i.test(raw) && (m = /\b(atlas|zlarior)\b/i.exec(r.text)))) about = m[1]; if (NO.test(r.intent || '')) refused = turn; asks = /\?\s*$/.test(r.text); trade = still || (trade && HOW.test(t)) || TRADE.test(t) || NO.test(r.intent || '') || !!(about && /^(?:is|and)\b/i.test(raw) && ACCOUNT.test(r.text));
    if (r.src === 'act' && r.intent === 'act_done') did = ''; else if (r.src === 'core' && /^(?:Saved|Task added|Added|Changed|Moved|Done|Set for)\b|\n\nTask added:/.test(r.text)) did = 'engine';
    if ((m = /^remind me (?:to )?(.+?) in (?:\d+|an?|half an|\w+) (minutes?|mins?|hours?|hrs?)$|^remind me in (?:\d+|an?|half an|\w+) (minutes?|mins?|hours?|hrs?) (?:to )?(.+)$/i.exec(t)) && /Task added: /.test(r.text)) set('soon', { title: /Task added: (.+?), \w{3} /.exec(r.text)?.[1] || m[1] || m[4], unit: m[2] || m[3], at0: now() });
    if ((m = /(?:^|\n|\. )Task added: (.+?), \w{3} \w{3} \d+, \d{1,2}(?::\d\d)? ([AP]M)/.exec(r.text))) { tasks.push({ title: m[1], half: m[2] }); if (tasks.length > 8) tasks.shift(); }
    if (/^(?:wake me|get me up|(?:set|make) (?:an |my |the )?alarm)/i.test(t) && /^Set for\b/.test(r.text)) return set('alarm', {});
    if ((m = /^(?:make|add|take|write|leave) (?:me )?(?:a |another )?note(?: that| to self| saying|:)? (.+)$/i.exec(t))) return set('note', { body: m[1].replace(/^./, (c) => c.toUpperCase()) });
    if (was && read('note') && /^(?:yes|yep|yeah|ok|okay|sure|save it|do it)$/i.test(raw)) return;
    if ((m = /^(call|text|message)(?: to)? ((?:(?:my|the) )?[a-z][\w'-]*)(?: that| saying)?(?: (.+))?$/i.exec(t)) && !/^(?:me|it|this|that|for|her|him|them|a|an|the|someone|back)$/i.test(m[2])) { who = m[2]; return set('text', { who, body: /^call/i.test(m[1]) ? '' : m[3] || '' }); }
    if (/^(?:play|put on)\b/i.test(t) && !/video|game|replay/i.test(t)) return set('music', {});
    if ((m = /^(?:give me |get |show me )?(?:directions|navigate|the way|the route|drive me|take me)(?: me)? to (.{2,60})$/i.exec(t)) && /map|way|route/i.test(r.text) && !/^r_open|^nav/.test(r.intent || '')) return set('way', { to: m[1], how: 'd' });
    const l = r.openRequest || (r.links || [])[0]; if (l && l.href && (r.openRequest || /^(?:nav|open|r_open|plan)/.test(r.intent || '') || /^(?:open|show|take me|go to|bring up|pull up)\b/i.test(t))) { const b = { href: l.href, label: String(l.label || 'that page').replace(/^Open (?:the )?/, '') }; if (!trail.length || trail[trail.length - 1].href !== b.href) trail.push(b); if (trail.length > 12) trail.shift(); if (!trade) return set('page', {}); }
    if (last && !/^(?:timer|alarm|soon)$/.test(last.kind) && (last.miss = (last.miss || 0) + 1) > 2) last = null;                                                          // two other questions later "it" is something else
  }
  /** the newest act, whoever did it (jarvis/ear.js): when "it" is something else now, the older thing here is no longer "it" */
  const KIND = { draft: 'text', task: 'soon' }, newest = (kind) => { const k = KIND[kind] || kind; if (last && k && last.kind !== k && !(k === 'soon' && last.kind === 'alarm' && last.turn === turn) && /^(?:timer|alarm|soon|text|note|list|person|fact|page|look|sum)$/.test(k) && last.turn < turn) last = null; };
  /** a new talk: nothing is "it" */
  const fresh = () => { last = null; did = waits = about = who = ''; trade = asks = false; refused = 0; turn = 0; trail.length = tasks.length = 0; };
  /** something that "cancel it" would end: the sheet then asks here first instead of closing itself */
  const holds = () => !trade && !!last && /^(?:timer|alarm|text)$/.test(last.kind) && (last.kind !== 'timer' || !phone || timers().length > 0);
  return { hear, note, holds, newest, fresh, get last() { return last; } };
}
export default createThread;
