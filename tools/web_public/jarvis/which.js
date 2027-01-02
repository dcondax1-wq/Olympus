// "KILL IT", "MAKE IT 20", "CANCEL THAT": WHICH ONE? (2027-01-02) Every ear keeps its own "it", and a task he added minutes ago was dropped by "there is a spider in my room" / "kill it" and moved to 8 PM by
// "what is 18% of 60" / "make it 20". Here stands the one gate in front of his tasks and his calendar, at the write, whoever wants to touch one: renaissance/os/jarvis-plus.js puts it around the engine's run
// and say, jarvis/act.js asks page() before it saves.
//   createWhich({ run, say, get, act, danger, going, now }) -> { run, say, get (the same three, with the gate), page(items, titles) -> may it be saved?, begin(text) -> ticket, first(ticket) -> reply | { to } | null,
//     end(ticket, reply) -> reply, yes(text) -> reply | { to } | null, near(text), aside(reply), acts(text), fresh() }
// The rule: a sentence that names the thing goes ahead. A sentence with only "it / that / this", or only an hour or a day, touches a thing at once only when the answer right before, or what he said right before, was
//   about that very one. Otherwise a plain one ("cancel that", "move it to friday", "done") asks and names it, and only his yes does it; all the rest goes the usual way and touches nothing.
//   Putting back what he just lost always passes. A dark or urgent sentence touches nothing and is asked nothing; while such a talk is still open nothing is asked.
// Plain ES2020, no lookbehind. Tests: tests/test_p0101_which_task.cjs (the real page), tests/test_p0101_which.mjs
const low = (s) => String(s == null ? '' : s).toLowerCase().replace(/[\u2018\u2019`']/g, '').replace(/\b([ap])\.m\b\.?/g, '$1m').replace(/[^a-z0-9:%$ ]+/g, ' ').replace(/:(?!\d)/g, ' ').replace(/\s+/g, ' ').trim();
const LEAD = /^(?:(?:no|nah|nope|yes|ok|okay|actually|wait|and|so|oh|sorry|well|hey|jarvis|please|just|then|now|can you|could you|can we|will you|lets|go ahead and|i mean|i meant|i said|on second thought|scratch that) )+/, TAIL = /(?: (?:please|then|instead|rather|actually|thanks|thank you|sir|jarvis|for me|now))+$/;
const IT = '(?:it|that|this|that one|this one)', BARE = '(?:at )?(?:[1-9]|1[0-2])', HOUR = '(?:at )?(?:\\d{1,2}(?::\\d\\d)? ?[ap]m|\\d{1,2}:\\d\\d|noon|midday|midnight)', DAY = '(?:on )?(?:today|tonight|tomorrow|(?:next |this )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|next week|the \\d{1,2}(?:st|nd|rd|th)|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \\d{1,2}(?:st|nd|rd|th)?)(?: (?:morning|afternoon|evening|night))?';
const CLEAR = new RegExp(`^(?:${DAY}(?: (?:${HOUR}|at ${BARE}))?|${HOUR}(?: ${DAY})?|${BARE} ${DAY})$`), ALONE = new RegExp(`^${BARE}$`);
const DROP = new RegExp(`^(?:cancel|delete|remove) ${IT}(?: (?:from|off) (?:my |the )?(?:list|planner|calendar))?$`), MOVE = new RegExp(`^(?:(move|push|reschedule|postpone|shift|bump|change|switch) ${IT}(?: back| up)? (?:to|till|until|for)|make ${IT}(?: for)?|set ${IT} (?:to|for)) (.+)$`), DAYED = new RegExp(`^(?:do|put|have|leave) ${IT} (?:(?:on|for|at|to|till|until) )?(.+)$`);
const DONE = /^(?:all |im |i am )?(?:done|finished)$/, DID = /^(?:(?:its|it is|thats|that is|that one is) (?:done|finished)|i(?:ve| have)? (?:just )?(?:did|done|finished) (?:it|that)|did it)$/, NAMED2 = new RegExp(`^(?:make|move|push|change|set|put) ${IT} (?:(?:to|for|on|at) )?(.+?) and (?:call|name|rename) (?:it|that) .+$`);
const HALF = new RegExp(`^(?:move|reschedule|push|postpone|shift|change|switch) (?:${IT}|the (?:time|day|date|hour))(?: back| up)?$`), BACK = /^(?:undo(?: (?:it|that))?|(?:that|it) was (?:a mistake|wrong|an accident)|i (?:want|need) (?:it|that) back|i (?:didnt|did not) mean (?:it|that|to)|reverse (?:it|that)|(?:bring|put|take|give me) (?:it|that) back|my mistake)$/;          // half a wish ("move it" ... "friday"), and wanting back what just went
const POINTS = /\b(?:it|its|that|thats|this|them|theyre|those|these|one|ones|both)\b/, NTH = /\b(?:first|second|third|fourth|fifth|last|other|next|previous|\d(?:st|nd|rd|th)) (?:one|ones|two|three|task|reminder)\b/, KIND = /\b(?:that|this|the|my|those|these|both|all) (?:\w+ )?(?:tasks?|reminders?|appointments?|meetings?|events?|calls?|errands?|to ?dos?|alarms?|timers?|notes?|lists?)\b|\bmy (?:whole |entire )?(?:[a-z]+day|tomorrow|day|week|morning|afternoon|evening|night|calendar|schedule)\b/, UNDO = /^(?:undo|redo)\b|^(?:take|put|bring) (?:it|that) back$/, THEM = /\b(?:them|those|these|all|both)\b/;
const EMPTY = new Set('a an the i im ive ill we you me my do did done does doing finish finished complete completed cancel cancelled delete remove drop kill stop end skip forget scratch clear never mind dont do not need want mean meant about all already now later soon today tonight tomorrow morning afternoon evening night noon midnight midday week next on at in by to for of and so ok okay no nah nope yes actually wait sorry oh well then please just instead rather move push make set put change am pm oclock monday tuesday wednesday thursday friday saturday sunday half quarter past'.split(' '));
const TAKES = /^(?:task_(?:set|drop|done|rank|merge)|that_task|put_that_away|put_off|change_last|done_already|snooze)$/, FINDS = /^(?:idea_keep|remind_that)$/, TASKISH = /^(?:task_|that_task|note_to_task|ring_me|remind_|put_off|put_that_away|change_last|snooze|idea_keep)/, NEWER = /^(?!task|that_task|tasks)(?:\w+_(?:add|set|put|write|keep|new|make|in|out|note|steps|drop)|remember|alarm|appointment)$/;
const COMMON = new Set('call text email mail buy get pay go make take send pick finish write check book clean wash feed walk print order tell ask bring do see meet fix sell read the a an my to for with at on in of and up out off back about from his her their our some new old'.split(' '));
/** small words between two sentences about the same thing: the answer before them still counts */
const SMALL = /^(?:(?:ok|okay|k|thanks|thank you|thx|cheers|hold on|hang on|wait|sorry|one sec(?:ond)?|a sec(?:ond)?|hmm+|um+|uh+|right|cool|great|nice|good|perfect|sure|alright|all right|got it|i see|ah|oh|sir|jarvis|so much|a lot|a (?:minute|moment)|one moment|please|very|well)(?: |$))+$/;
/** an answer that says nothing happened: nobody had a real answer yet */
const NOTHING = /^(?:Nothing (?:was taken back|to (?:undo|redo|forget))|I cannot find|Which (?:one do you mean|task)|There is nothing|What (?:should|shall) I (?:move|cancel|delete))|I made no change in the last day/;

/** is this sentence only about "it"? -> null = no, it names something; { plain: 'drop' | 'move' | 'done' | '', to, do, weak } : plain = clear enough to ask him, weak = "and friday", "ok 5": talk, not a correction */
export function points(text) {
  const x = low(text), t = x.replace(TAIL, '').replace(LEAD, '').trim(); let m; if (!x || UNDO.test(t)) return null;
  if (DROP.test(t)) return { plain: 'drop' }; if (DONE.test(t)) return { plain: 'done', do: 'done' }; if (DID.test(t)) return { plain: '', do: 'done' };
  if ((m = MOVE.exec(t))) { if (CLEAR.test(m[2]) || m[1] && ALONE.test(m[2])) return { plain: 'move', to: m[2] }; if (ALONE.test(m[2])) return { plain: '', to: m[2] }; } if ((m = DAYED.exec(t)) && CLEAR.test(m[1])) return { plain: '', to: m[1] };
  const bare = x.split(' ').every((w) => EMPTY.has(w) || /^\d/.test(w)); if (!bare && !POINTS.test(x) || NTH.test(x) || KIND.test(x)) return null;
  return { plain: '', ...(CLEAR.test(t) || ALONE.test(t) ? { to: t, bare: true } : {}), weak: bare && !POINTS.test(x) && /^(?:and|so|ok|okay|then|now) /.test(x) && !/\b(?:no|nah|nope|actually|wait|sorry|instead|rather)\b/.test(x) };
}
const YES1 = '(?:yes|yea|yeah|ya|yah|yep|yup|sure|of course|absolutely|definitely|certainly|correct|exactly|right|ok|okay|please|do it|do that|go ahead|go on|i do|thats (?:it|right|the one)|that one)', YES = new RegExp(`^${YES1}(?: (?:${YES1}|do|now|sir|jarvis|thanks|thank you))*$`), YESAND = new RegExp(`^${YES1}(?: (?:${YES1}|i mean|i meant|sir|jarvis|just))* (.+)$`);
const NO = /^(?:(?:no|nope|nah|not that(?: one)?|no thanks|cancel(?: it| that)?|stop|never ?mind|forget (?:it|that|about it)|leave it(?: alone| as it is)?|dont|keep it|i dont|sir|jarvis|please|thanks|thank you)(?: |$))+$/, NOBUT = /^(?:(?:no|nope|nah|not that(?: one)?|i mean|i meant|it was|sir|jarvis) )+(.+)$/;

export function createWhich(o) {
  const now = o.now || Date.now, run0 = o.run, say0 = o.say, get0 = o.get, R = (text, x) => ({ text, say: text, intent: 'which', src: 'ear', from: 'This phone', links: [], private: true, ...x }), quiet = (p) => Promise.resolve().then(p).catch(() => null), none = () => ({ text: '', q: '', at: 0 });
  const dark = (t) => !!(o.danger && o.danger(t)), going = () => !!(o.going && o.going());
  let prev = none(), trail = [], open = [], asked = null, newer = false, turns = 0;

  /* ---- what stands on his lists, and which of it an answer or a sentence is about */
  const tasks = async () => { const r = await quiet(() => run0('task_list', {})); return ((r && r.items) || []).filter((t) => t && t.title); };
  const entries = async () => { const A = o.act && o.act(); return (A && A.entries && await quiet(() => A.entries())) || []; };
  const hasName = (text, title) => { const a = ` ${low(text)} `, b = low(title); return b.length > 1 && (a.includes(` ${b} `) || b.length > 40 && a.includes(` ${b.slice(0, 40)}`)); }, single = (t) => !low(t.title).includes(' ');
  const said = (text, title) => { const W = new Set(low(text).split(' ')); return low(title).split(' ').some((w) => w.length > 2 && !COMMON.has(w) && W.has(w)) || hasName(text, title); };
  /** the things an answer was about; a name inside a longer name is not a second one, and a title of one word ("water") in free talk is no name at all */
  const named = (a, L) => { const H = L.filter((t) => hasName(a.text, t.title) && (a.list || !single(t))); return H.filter((t) => !H.some((y) => y !== t && low(y.title).length > low(t.title).length && low(y.title).includes(low(t.title)))); };
  /** ... or, for a clear sentence, what he said himself right before: "the dentist is closed tomorrow" / "push it to friday" */
  const about = (g, L) => { const H = named(g.prev, L); return H.length || !g.p || g.p.bare || !(g.p.plain || g.p.to || g.p.do) ? H : L.filter((t) => (!single(t) || !/^(?:how|what|why|where|who|which|when)\b/.test(low(g.prev.q)) && ` ${low(g.prev.q)} `.match(new RegExp(` (?:the|my) ${low(t.title)} `))) && said(g.prev.q, t.title)); };
  const find = (L, k) => L.find((t) => t.id === k) || L.find((t) => low(t.title) === low(k)) || null;

  /* ---- the gate */
  const gate = () => { for (let i = open.length; i--;) if (open[i].p) return open[i]; return null; };
  /** the live voice hands a sentence straight to the engine, outside of any question to the page: its own words count there, and only a fresh answer before it */
  const loose = (text) => { const p = points(text); return p ? { text, p, danger: dark(text), prev: now() - prev.at < 120000 ? prev : none(), hits: [] } : null; };
  /** "What time in the morning, sir?" ... "10": a bare answer to his own question; "move it to friday" is no answer */
  const fills = (g) => !!g.prev.slot && !g.p.plain && !POINTS.test(low(g.text));
  /** may this sentence touch this thing without a question? */
  function may(g, t, L) {
    if (g.danger) return false; if (t && said(g.text, t.title)) return true; if (fills(g)) return true; if (g.p.weak || !t) return false;
    const H = about(g, L); return H.some((y) => (t.id ? y.id === t.id : low(y.title) === low(t.title))) && (H.length === 1 || THEM.test(low(g.text)));
  }
  const held = (g, h, say) => { g.hits.push(h); return { ok: false, route: 'none', kind: 'which', say: say || '', sources: [] }; }, ASK = 'Which one do you mean, sir? Say its name.';          // run: no words, so the next ear is asked; say: the words for a page that has nobody else to ask
  /** the tasks the engine's last change touched, by its own log (null = it cannot say) */
  const changed = async () => { const r = await quiet(() => get0('log?limit=200')), l = ((r && r.items) || []).filter((x) => x && x.data && (x.data.undo || []).length).pop(); return r ? (l ? l.data.undo.map((x) => String(x[0])).filter((x) => /^task_/.test(x)) : []) : null; };
  const wrong = (g, ids, L) => ids.map((id) => find(L, id)).find((t) => t && !may(g, t, L)) || null;          // only what stands open on his list can be lost: what an undo brings back is never held
  /** the engine finds "it" by itself: when that was another one than he meant, it is put back at once */
  async function after(g, L, go) { const a = await go(); if (!a || a.ok === false || !(TAKES.test(a.did || '') || FINDS.test(a.did || '') || a.task)) return a; const t = wrong(g, await changed() || [], L); if (!t) return a; await quiet(() => run0('undo_last', {})); return held(g, { t }, ASK); }
  /** "cancel that" as the engine's undo: what would it take back? */
  async function back(g, go) {
    const ids = await changed(), L = await tasks(), t = ids && wrong(g, ids, L); if (!ids || t) return held(g, { t });
    const a = await go(), x = a && a.ok && a.undid ? wrong(g, (a.items || []).filter((y) => y && y.kind === 'task').map((y) => y.id), L) : null; if (!x) return a; await quiet(() => run0('undo_last', {})); return held(g, { t: x });          // it took a task after all: put back at once
  }
  async function run(tool, args) {
    const g = gate(); if (!g || !(TAKES.test(tool) || FINDS.test(tool) || tool === 'undo_last')) return run0(tool, args); if (tool === 'undo_last') return back(g, () => run0(tool, args));
    const a = args || {}, L = await tasks(); if (FINDS.test(tool)) return after(g, L, () => run0(tool, args)); const t = find(L, a.task || a.what || a.id || ''); return may(g, t, L) ? run0(tool, args) : held(g, { t: t || (a.what || a.task ? { title: String(a.what || a.task), lost: true } : null), run: [tool, a] });
  }
  async function say(text) {
    const g = gate() || (open.some((x) => ` ${low(x.text)} `.includes(` ${low(text)} `)) ? null : loose(text)); if (!g) return say0(text);          // "good. back to that reminder make it 9" reaches the engine as "make it 9": a part of a sentence that names the thing
    if (UNDO.test(low(text).replace(LEAD, ''))) return back(g, () => say0(text));
    const L = await tasks(), can = (x) => quiet(() => get0('can?q=' + encodeURIComponent(text) + x)); if (!g.danger && L.some((t) => said(g.text, t.title))) return say0(text);          // "move the dentist to friday, i cant make it": he names it
    if (!points(text)) {          // another ear made a whole sentence of it ("cancel it" -> "delete the task call the dentist"): his own words count, not those
      const t = L.find((y) => said(text, y.title)); if (!t || may(g, t, L)) return say0(text); const c = await can(''); return !c || TAKES.test(c.tool || '') ? held(g, { t }, ASK) : say0(text);
    }
    if (!g.danger && (about(g, L).length === 1 && !g.p.weak || fills(g))) return after(g, L, () => say0(text));
    const c = await can(g.prev.core ? '' : '&last=page'); if (!c) return held(g, {}, ASK); if (c.tool === 'undo_last') return back(g, () => say0(text)); if (TAKES.test(c.tool || '')) return held(g, {}, ASK); if (FINDS.test(c.tool || '')) return after(g, L, () => say0(text));
    return !c.tool && c.ask && !(g.prev.core && !TASKISH.test(g.prev.did || '')) ? held(g, {}, ASK) : say0(text);          // a correction of the last thing the engine did ("make it 20"), and that was not the answer he heard last
  }
  /** the Planner page asks before it changes something that exists (act.js: confirm) and before it takes "it" for an entry (act.js: find). all: every title that stands there */
  function page(items, all) {
    const g = gate(); if (!g || g.free || !items.length) return true; const A = [...new Set(all || [])].map((title) => ({ title })), t = items.find((y) => !may(g, { title: y.title }, A)); if (!t) return true; g.hits.push({ t }); return false;
  }
  /** a reminder that rings is the last thing he heard too */
  const get = async (path) => { const r = await get0(path); if (/^news/.test(String(path)) && r && Array.isArray(r.items)) for (const m of r.items) if (m && /^Reminder: /.test(m.say || '') && Math.abs(now() / 1000 - m.at) < 120) { prev = { text: m.say, q: '', core: true, list: true, at: now() }; trail.push(prev); newer = false; } return r; };

  /* ---- the question by name, and doing it */
  const label = (t) => { const m = /^(\d{4})-(\d\d)-(\d\d)(?:T(\d\d):(\d\d))?/.exec(t.due || ''), one = t.every ? ', only that one time' : ''; if (!m) return one; const d = new Date(+m[1], +m[2] - 1, +m[3], 12), z = new Date(now()); z.setHours(12, 0, 0, 0); const n = Math.round((d - z) / 864e5), day = n === 0 ? 'today' : n === 1 ? 'tomorrow' : n === -1 ? 'yesterday' : n > 1 && n < 7 ? d.toLocaleDateString('en-US', { weekday: 'long' }) : d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' }), h = +m[4]; return `, ${day}${m[4] && !(m[4] === '23' && m[5] === '59') ? ` at ${h % 12 || 12}${m[5] === '00' ? '' : ':' + m[5]} ${h < 12 ? 'AM' : 'PM'}` : ''}${one}`; };
  const ask = (t, p, go) => { const q = `Do you mean "${t.title}"${label(t)}? Yes or no.`, A = o.act && o.act(); if (A && A.cancel) A.cancel(); asked = { at: now(), t, p, run: go || null }; return R(q, { pending: { summary: q } }); };
  /** the last thing this talk was about, and only when nothing else was made since */
  const mine = (L) => { if (!newer) for (let i = trail.length; i--;) { const H = named(trail[i], L); if (H.length === 1) return H[0]; } return null; };
  /** that one, by its id. One day of a series: the others stay, and he hears it */
  async function does(t, p, go, words) {
    if (t.kind === 'event') { const text = words || (p.to ? `move it to ${p.to}` : 'delete it'), r = await quiet(() => o.act().onIt(t.id, text)); if (!r) return R('I could not do that, sir. Nothing was changed.'); const one = t.every && r.intent === 'act_done' && text !== 'undo'; return { ...r, text: one ? `${r.text}\nOnly that one time, the others stay.` : r.text, say: one ? `${r.say} Only that one time.` : r.say, src: 'act', from: 'Your own notes', links: r.links || [], private: true }; }
    if (p.plain === 'move' && !(go && go[0] === 'task_set')) return { to: `move ${t.title} to ${p.to}` };
    const G = p.do === 'done' ? ['task_done', { task: t.id }] : p.plain === 'drop' ? ['task_drop', { what: t.id }] : go, r = await quiet(() => run0(...G)), ok = !!r && r.ok !== false; return R(String((r && r.say) || 'I could not do that, sir. Nothing was changed.'), { intent: 'core_tool', src: 'core', did: ok ? G[0] : '', ok });
  }
  const stands = (r) => !!(r && r.text && !NOTHING.test(r.text) && (r.did || r.pending || r.asks || /^(?:thread$|act_|call_|core_|refuse|which$|emergency)/.test(r.intent || '')));          // somebody had a real answer: "Dropped. Nothing was sent."

  /* ---- one sentence of his */
  /** could it drop, finish or move something? Only such a one waits for the answer before it */
  const acts = (text) => { const p = points(text); return !!p && (!!(p.plain || p.to || p.do) || POINTS.test(low(text)) || /\d|day\b|noon|night|tomorrow/.test(low(text))); };
  async function begin(text) {
    const A = o.act && o.act(); if (A && A.hook) A.hook(page); const danger = dark(text), p = points(text), n = ++turns; if (p && !danger && open.length && acts(text)) await Promise.race([Promise.all(open.map((g) => g.over)), new Promise((ok) => setTimeout(ok, 4000))]);          // two quick sentences: "it" is known when the one before has its answer. Danger never waits
    const g = { text, n, p: p || (danger ? { plain: '' } : null), danger, calm: danger || going(), prev, hits: [] }; g.over = new Promise((ok) => { g.close = ok; }); open.push(g); return g;
  }
  /** before anybody guesses: the very one he just heard of, by its id -> a reply, { to: a sentence that names it }, or null = the usual way */
  async function first(g) {
    const t0 = low(g.text).replace(TAIL, '').replace(LEAD, '').replace(/^oops /, ''); if (!g.danger && g.prev.undone && BACK.test(t0) && o.act && o.act()) { const r = await quiet(() => o.act().onIt('', 'redo')); return r && r.intent === 'act_done' ? { ...r, src: 'act', from: 'Your own notes', links: r.links || [], private: true } : null; }
    { const m = g.danger ? null : /^(.*?\b(?:move|push|reschedule|postpone|shift|bump|change)\b .+? (?:to|till|until|for) ([^,]+)), +\S.*$/i.exec(g.text); if (m && CLEAR.test(low(m[2]).replace(TAIL, '')) && !points(m[1])) return { to: m[1] }; }          // "move the dentist to friday, i cant make it": the reason is no part of the order
    if (!g.danger && HALF.test(t0)) { const H = about({ prev: g.prev, p: g.p }, (await entries()).concat(await tasks())); return H.length === 1 && g.prev.text ? R(`To when, sir? "${H[0].title}" is${label({ ...H[0], every: false }).slice(1) || ' on your list'} now.`, { intent: 'which_when' }) : null; }
    if (!g.p || g.danger || !(g.p.plain || g.p.to || g.p.do)) { const m = g.p && !g.danger && NAMED2.exec(low(g.text).replace(LEAD, '')); return m && (CLEAR.test(m[1]) || ALONE.test(m[1])) ? R('One at a time, sir: first the new time, then the new name. Nothing was changed.') : null; }
    if (g.prev.pend && g.p.plain === 'drop' || !(g.prev.text || g.prev.q)) return null; const E = g.p.do ? [] : await entries(), L = E.concat(await tasks()), H = about(g, L), t = H[0], own = !named(g.prev, L).length; if (H.length !== 1) return null;
    if (t.kind === 'event') { if (g.p.weak || !g.p.plain && !g.prev.wrote && !g.prev.half && !own || t.every && g.p.to && g.prev.wrote) return null; g.free = true; return does(t, g.p, null, !g.p.to && g.prev.wrote && !/\b(?:delete|remove)\b/.test(low(g.text)) ? 'undo' : ''); }          // a series he made just now moves as a whole: the usual way writes it anew
    if (g.p.to) return own || g.prev.half && !g.p.weak ? { to: `move ${t.title} to ${g.p.to}` } : null; return g.prev.core && TASKISH.test(g.prev.did || '') ? null : does(t, g.p);          // right after the engine wrote it, the engine's own "it" is this one
  }
  /** another ear wants to take an entry back and write it anew ("add event lunch ... at 15"): only when he heard of that entry, as just written, a moment ago */
  const near = async (text) => { const g = gate(); return !g || !g.danger && g.prev.wrote && (await entries()).some((t) => hasName(text, t.title) && hasName(g.prev.text, t.title)); };
  async function end(g, r) {
    open = open.filter((x) => x !== g); g.close(); let out = r; const E = await entries(), plain = g.p && g.p.plain && !g.calm && !g.free, h = g.hits.find((x) => x.t && !x.t.lost) || g.hits[0], last = g.n === turns;          // last: he said nothing newer meanwhile, so a question is still about this one
    if (plain && last && !stands(r) && (g.hits.length || !g.prev.pend) && !(g.p.plain === 'done' && /^(?:i|we|my)\b/.test(low(g.prev.q)))) {
      const T = await tasks(), L = g.p.do ? T : E.concat(T), H = about(g, L), t = H.length === 1 ? H[0] : mine(L) || (h && h.t && !h.t.lost && !newer && !(g.p.do && h.t.kind === 'event') ? h.t : null); if (t) out = ask(t, g.p, h && h.t && h.t.id === t.id ? h.run : null);
    }
    if (out && last && !g.p && !g.calm && /^I found no meeting like/.test(out.text || '')) { const H = E.filter((t) => said(g.text, t.title)); if (H.length === 1) out = ask(H[0], { plain: 'drop' }); }          // "cancel the lunch": the engine looks in his big calendar only, the entry stands on the page
    if (out === r && r && r.intent === 'h_gone' && !g.calm) { const t = mine(E.concat(await tasks())); if (t) out = { ...r, text: `Very well, sir, I leave it. "${t.title}" stays on your list.`, say: 'Very well, sir, I leave it.' }; }          // "forget it": "It is dropped" is said of a talk, never while a thing of his was the last one and stays
    if (out === r && r && g.hits.length && NOTHING.test(r.text || '')) out = R('All right, sir. Your list stays as it is.');          // "forget it" after a joke: no word about changes
    if (g.n >= (prev.n || 0)) heard(g.text, out, E, g); return out;
  }
  /** what he heard last */
  function heard(q, out, E, g) {
    const text = (out && out.text) || '', it = (out && out.intent) || '', did = (out && out.did) || '', core = !!out && out.src === 'core', before = (g && g.prev) || prev, pend = !!out && !!(out.pending || /\?\s*$/.test(text)), asks = !!out && (/^(?:g_ask|act_ask|act_confirm)$/.test(it) || out.asks === true && /^g_/.test(it)), n = g ? g.n : turns;
    if (SMALL.test(low(q)) && !did && !(out && out.pending) && !/^act_/.test(it)) { prev = { ...before, n }; return; }          // "ok", "thanks", "hold on"
    const keep = pend && (core || asks || out.asks) && g && g.p && !g.hits.length && !g.prev.pend && g.prev.text;          // "move it" / "To when?" / "friday": still about the same one
    prev = { n, at: now(), q, text: it === 'which' ? '' : keep ? `${before.text}\n${text}` : text, pend, half: it === 'which_when', wrote: it === 'act_done', undone: it === 'act_done' && /^Undone/.test(text), core, did, list: asks || core && /task|today|tomorrow|agenda|remind|ring|plan|calendar|event|list|when|next/.test(did) || /^(?:act_|k_cal|which_when)/.test(it), slot: asks };
    if (prev.text) trail = trail.concat(prev).slice(-9); if (out && it !== 'which') { if (it === 'act_done') newer = !named(prev, E || []).length; else if (/^(?:act_timer|k_kept)$/.test(it) || NEWER.test(did)) newer = true; else if (TASKISH.test(did)) newer = false; }
  }
  /** his answer to "Do you mean ...?" -> a reply, { to: a whole sentence that names it }, or null: something else, and the question is gone */
  async function yes(text) {
    const a = asked; asked = null; if (!a || now() - a.at > 180000 || dark(text) || going()) return null; const x = low(text); if (NO.test(x)) return R('All right, sir. Nothing was changed.'); if (YES.test(x)) return does(a.t, a.p, a.run);
    const only = (rest, t) => { const W = new Set(low(t.title).split(' ')); return said(rest, t.title) && rest.split(' ').every((w) => W.has(w) || EMPTY.has(w) || w === 'one' || w === 'that'); }; let m;
    if ((m = YESAND.exec(x))) { const p = points(m[1]); if (only(m[1], a.t)) return does(a.t, a.p, a.run); if (p && p.plain && p.plain === a.p.plain) return does(a.t, p, p.to === a.p.to ? a.run : null); if (p && a.p.plain === 'drop' && /\b(?:get rid of|kill|drop|scratch|lose) (?:it|that)\b/.test(m[1])) return does(a.t, a.p, a.run); }
    if ((m = NOBUT.exec(x))) { const H = (a.p.do ? [] : await entries()).concat(await tasks()).filter((t) => t.id !== a.t.id && only(m[1], t)); if (H.length === 1) return does(H[0], a.p); }          // "no, the plumber"
    return null;
  }
  /** an answer that came by another road (a picture, the Brief me button): the open question is gone, and this is what he heard last */
  const aside = (q, r) => { asked = null; turns++; if (r) heard(q || '', r, [], null); };
  const fresh = () => { prev = none(); trail = []; asked = null; newer = false; };
  return { run, say, get, page, begin, first, near, end, yes, aside, fresh };
}
