// "KILL IT", "MAKE IT 20", "CANCEL THAT": WHICH ONE? (2027-01-02) Every ear keeps its own "it", and a task he added minutes ago was dropped by "there is a spider in my room" / "kill it" and moved to 8 PM by
// "what is 18% of 60" / "make it 20". Here stands the one gate in front of his tasks, whoever wants to touch one (renaissance/os/jarvis-plus.js puts it around the engine's run and say).
//   createWhich({ run, say, get, danger, now }) -> { run, say, get (the same three, with the gate), begin(text) -> ticket, end(ticket, reply) -> reply, yes(text) -> reply | { to } | null, fresh() }
// The rule: a sentence with only "it / that / this", or only an hour or a day, drops, finishes or moves a task at once only when the answer right before it was about that very task.
//   Otherwise a plain one ("cancel that", "move it to friday") asks and names the task, and only his yes does it. All the rest goes the usual way and touches nothing.
//   A sentence that names the task, "the second one", "that reminder" and "undo" are not its business. While danger is open nothing is touched and nothing is asked.
// It reads and holds back, it never changes a word of the usual way. Plain ES2020, no lookbehind. Tests: tests/test_p0101_which_task.cjs, tests/test_p0101_which.mjs
const low = (s) => String(s == null ? '' : s).toLowerCase().replace(/[\u2018\u2019`']/g, '').replace(/\b([ap])\.m\b\.?/g, '$1m').replace(/[^a-z0-9:%$ ]+/g, ' ').replace(/\s+/g, ' ').trim();
const LEAD = /^(?:(?:no|nah|nope|yes|ok|okay|actually|wait|and|so|oh|sorry|well|hey|jarvis|please|just|then|now|can you|could you|can we|will you|lets|go ahead and|i mean|i meant|i said|on second thought|scratch that) )+/, TAIL = /(?: (?:please|then|instead|rather|actually|thanks|thank you|sir|jarvis|for me|now))+$/;
const IT = '(?:it|that|this|that one|this one)', BARE = '(?:at )?(?:[1-9]|1[0-2])', HOUR = '(?:at )?(?:\\d{1,2}(?::\\d\\d)? ?[ap]m|\\d{1,2}:\\d\\d|noon|midday|midnight)', DAY = '(?:on )?(?:today|tonight|tomorrow|(?:next |this )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|next week|the \\d{1,2}(?:st|nd|rd|th)|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \\d{1,2}(?:st|nd|rd|th)?)(?: (?:morning|afternoon|evening|night))?';
const CLEAR = new RegExp(`^(?:${DAY}(?: (?:${HOUR}|at ${BARE}))?|${HOUR}(?: ${DAY})?|${BARE} ${DAY})$`), ALONE = new RegExp(`^${BARE}$`);
const DROP = new RegExp(`^(?:cancel|delete|remove) ${IT}(?: (?:from|off) (?:my |the )?(?:list|planner|calendar))?$`), MOVE = new RegExp(`^(?:(move|push|reschedule|postpone|shift|bump|change|switch) ${IT}(?: back| up)? (?:to|till|until|for)|make ${IT}(?: for)?|set ${IT} (?:to|for)) (.+)$`);
const POINTS = /\b(?:it|its|that|thats|this|them|theyre|those|these|one|ones)\b/, NTH = /\b(?:first|second|third|fourth|fifth|last|other|next|previous|\d(?:st|nd|rd|th)) (?:one|ones|two|three|task|reminder)\b/, KIND = /\b(?:that|this|the|my|those|these|both|all) (?:\w+ )?(?:tasks?|reminders?|appointments?|meetings?|events?|calls?|errands?|to ?dos?|alarms?|timers?|notes?|lists?)\b/, UNDO = /^(?:undo|redo)\b|^(?:take|put|bring) (?:it|that) back$/;
const EMPTY = new Set('a an the i im ive ill we you me my do did done does doing finish finished complete completed cancel cancelled delete remove drop kill stop end skip forget scratch clear never mind dont do not need want about all already now later soon today tonight tomorrow morning afternoon evening night noon midnight midday week next on at in by to for of and so ok okay no nah nope yes actually wait sorry oh well then please just instead rather move push make set put change am pm oclock monday tuesday wednesday thursday friday saturday sunday half quarter past'.split(' '));
const TAKES = /^(?:task_(?:set|drop|done|rank|merge)|that_task|put_that_away|put_off|change_last|done_already)$/, TASKISH = /^(?:task_|that_task|note_to_task|ring_me|remind_|put_off|put_that_away|change_last)/, NEWER = /^(?!task|that_task|tasks)(?:\w+_(?:add|set|put|write|keep|new|make|in|out|note|steps|drop)|remember|alarm|appointment)$/;
const COMMON = new Set('call text email mail buy get pay go make take send pick finish write check book clean wash feed walk print order tell ask bring do see meet fix sell read the a an my to for with at on in of and up out off back about from his her their our some new old'.split(' '));

/** is this sentence only about "it"? -> null = no, it names something; { plain: 'drop' | 'move' | '', to, weak } : plain = clear enough to ask him, weak = "and friday", "ok 5": talk, not a correction */
export function points(text) {
  const x = low(text), t = x.replace(TAIL, '').replace(LEAD, '').trim(); if (!x || UNDO.test(t)) return null;
  if (DROP.test(t)) return { plain: 'drop' }; const m = MOVE.exec(t); if (m && (CLEAR.test(m[2]) || m[1] && ALONE.test(m[2]))) return { plain: 'move', to: m[2] };
  const bare = x.split(' ').every((w) => EMPTY.has(w) || /^\d/.test(w)); if (!bare && !POINTS.test(x) || NTH.test(x) || KIND.test(x)) return null;
  return { plain: '', weak: bare && !POINTS.test(x) && /^(?:and|so|ok|okay|then|now) /.test(x) && !/\b(?:no|nah|nope|actually|wait|sorry|instead|rather)\b/.test(x) };
}
const YES = /^(?:(?:yes|yep|yeah|yup|sure|ok|okay|right|correct|exactly|please|do it|do that|go ahead|go on|i do|thats (?:it|right|the one)|that one|sir|jarvis)(?: |$))+$/, NO = /^(?:(?:no|nope|nah|not that(?: one)?|no thanks|cancel(?: it| that)?|stop|never ?mind|forget (?:it|that|about it)|leave it(?: alone| as it is)?|dont|keep it|i dont|sir|jarvis|please|thanks|thank you)(?: |$))+$/;

export function createWhich(o) {
  const now = o.now || Date.now, run0 = o.run, say0 = o.say, get0 = o.get, R = (text, x) => ({ text, say: text, intent: 'which', src: 'ear', from: 'This phone', links: [], private: true, ...x }), quiet = (p) => Promise.resolve().then(p).catch(() => null);
  let prev = { text: '' }, trail = [], open = [], asked = null, newer = false;
  const hasName = (text, title) => { const a = ` ${low(text)} `, b = low(title); return b.length > 1 && (a.includes(` ${b} `) || b.length > 40 && a.includes(` ${b.slice(0, 40)}`)); }, said = (text, title) => { const W = new Set(low(text).split(' ')); return low(title).split(' ').some((w) => w.length > 2 && !COMMON.has(w) && W.has(w)) || hasName(text, title); };
  const tasks = async () => { const r = await quiet(() => run0('task_list', {})); return ((r && r.items) || []).filter((t) => t && t.title); };
  /** the tasks an answer was about; a name inside a longer name is not a second one */
  const named = (text, L) => { const H = L.filter((t) => hasName(text, t.title)); return H.filter((t) => !H.some((y) => y !== t && low(y.title).length > low(t.title).length && low(y.title).includes(low(t.title)))); };
  const gate = () => { for (let i = open.length; i--;) if (open[i].p) return open[i]; return null; };
  /** may this sentence touch this task without a question? */
  async function may(g, t, L) {
    if (g.danger) return false; if (t && said(g.text, t.title)) return true; if (g.prev.slot && g.p.plain !== 'drop') return true; if (g.p.weak || !t) return false;          // slot: "What time in the morning, sir?" ... "10"
    const H = named(g.prev.text, L); return H.some((y) => y.id === t.id) && (H.length === 1 || /\b(?:them|those|these|all|both)\b/.test(low(g.text)));
  }
  const held = (g, h, say) => { g.hits.push(h); return { ok: false, route: 'none', kind: 'which', say: say || '', sources: [] }; }, ASK = 'Which one do you mean, sir? Say its name.';          // run: no words, so the next ear is asked; say: the words for a page that has nobody else to ask
  const find = (L, k) => L.find((t) => t.id === k) || L.find((t) => low(t.title) === low(k)) || null;
  /** "cancel that" as the engine's undo: what would it take back? The newest line of its log that changed something says it */
  async function back(g, go) {
    const r = await quiet(() => get0('log?limit=200')), l = ((r && r.items) || []).filter((x) => x && x.data && (x.data.undo || []).length).pop(), T = l ? l.data.undo.map((x) => String(x[0])).filter((x) => /^task_/.test(x)) : [], L = await tasks(), free = async (ids) => { for (const id of ids) if (!await may(g, find(L, id), L)) return false; return true; };
    if (!r || !await free(T)) return held(g, { t: find(L, T[0]) }); const a = await go(), W = ((a && a.items) || []).filter((x) => x && x.kind === 'task').map((x) => x.id);
    if (a && a.ok && a.undid && W.length && !await free(W)) { await quiet(() => run0('undo_last', {})); return held(g, { t: find(L, W[0]) }); } return a;          // it took a task after all: put back at once
  }
  async function run(tool, args) {
    const g = gate(); if (!g || !(TAKES.test(tool) || tool === 'undo_last')) return run0(tool, args); if (tool === 'undo_last') return back(g, () => run0(tool, args));
    const a = args || {}, L = await tasks(), t = find(L, a.task || a.what || a.id || ''); return await may(g, t, L) ? run0(tool, args) : held(g, { t: t || (a.what || a.task ? { title: String(a.what || a.task), lost: true } : null), run: [tool, a] });
  }
  async function say(text) {
    const g = gate(), p = g && points(text), x = low(text), un = UNDO.test(x.replace(LEAD, '')); if (!g) return say0(text); const L = await tasks();
    if (!p && !un) {          // another ear made a whole sentence of it ("cancel it" -> "delete the task call the dentist"): his own words count, not those
      const t = L.find((y) => said(text, y.title)); if (!t || await may(g, t, L)) return say0(text); const c = await quiet(() => get0('can?q=' + encodeURIComponent(text))); return !c || TAKES.test(c.tool || '') ? held(g, { t }, ASK) : say0(text);
    }
    const one = named(g.prev.text, L); if (!g.danger && (one.length === 1 && !g.p.weak || g.prev.slot && g.p.plain !== 'drop')) return say0(text);
    if (un) return back(g, () => say0(text)); const c = await quiet(() => get0('can?q=' + encodeURIComponent(text) + (g.prev.core ? '' : '&last=page'))); if (!c) return say0(text);
    if (c.tool === 'undo_last') return back(g, () => say0(text)); if (TAKES.test(c.tool || '')) return held(g, {}, ASK);
    return !c.tool && c.ask && !(g.prev.core && !TASKISH.test(g.prev.did || '')) ? held(g, {}, ASK) : say0(text);          // a correction of the last thing the engine did ("make it 20"), and that was not the answer he heard last
  }
  /** a reminder that rings is the last thing he heard too */
  const get = async (path) => { const r = await get0(path); if (/^news/.test(String(path)) && r && Array.isArray(r.items)) for (const m of r.items) if (m && /^Reminder: /.test(m.say || '') && Math.abs(now() / 1000 - m.at) < 120) { prev = { text: m.say, core: true }; trail.push(m.say); } return r; };

  const label = (t) => { const m = /^(\d{4})-(\d\d)-(\d\d)(?:T(\d\d):(\d\d))?/.exec(t.due || ''); if (!m) return ''; const d = new Date(+m[1], +m[2] - 1, +m[3], 12), z = new Date(now()); z.setHours(12, 0, 0, 0); const n = Math.round((d - z) / 864e5), day = n === 0 ? 'today' : n === 1 ? 'tomorrow' : n === -1 ? 'yesterday' : n > 1 && n < 7 ? d.toLocaleDateString('en-US', { weekday: 'long' }) : d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' }), h = +m[4]; return `, ${day}${m[4] && !(m[4] === '23' && m[5] === '59') ? ` at ${h % 12 || 12}${m[5] === '00' ? '' : ':' + m[5]} ${h < 12 ? 'AM' : 'PM'}` : ''}`; };
  /** the last task this talk was about, and only when nothing else was made since */
  async function mine() { if (newer) return null; const L = await tasks(); for (let i = trail.length; i--;) { const H = named(trail[i], L); if (H.length === 1) return H[0]; } return null; }
  const stands = (r) => !!(r && r.text && !/^(?:Nothing was taken back|I cannot find|Which one do you mean|There is nothing)/.test(r.text) && (r.did || r.pending || r.asks || /^(?:thread$|act_|call_|core_|refuse|which$|emergency)/.test(r.intent || '')));          // somebody had a real answer: "Dropped. Nothing was sent."

  async function begin(text) {
    const danger = !!(o.danger && o.danger(text)), p = points(text); if (p && !danger && open.length) await Promise.race([Promise.all(open.map((g) => g.over)), new Promise((ok) => setTimeout(ok, 4000))]);          // two quick sentences: "it" is known when the one before has its answer. Danger never waits: nothing is touched then anyway
    const g = { text, p: p || (danger ? { plain: '' } : null), danger, prev, hits: [] }; g.over = new Promise((ok) => { g.close = ok; }); open.push(g); return g;
  }
  async function end(g, r) {
    open = open.filter((x) => x !== g); g.close(); let out = r;
    if (g.hits.length && g.p.plain && !g.danger && !stands(r)) { const h = g.hits.find((x) => x.t && !x.t.lost) || g.hits[0], t = h.t && !h.t.lost && !newer ? h.t : await mine(); if (t) { const q = `Do you mean "${t.title}"${label(t)}? Yes or no.`; asked = { at: now(), t, p: g.p, run: h.t === t ? h.run : null }; out = R(q, { pending: { summary: q } }); } }
    const text = (out && out.text) || ''; prev = { text: out && out.intent === 'which' ? '' : text, core: !!out && out.src === 'core', did: (out && out.did) || '', slot: !!out && (out.intent === 'g_ask' || out.asks === true && /^g_/.test(out.intent || '')) };
    if (prev.text) trail = trail.concat(text).slice(-9); if (out && out.intent !== 'which') { if (out.intent === 'act_done' || NEWER.test(prev.did)) newer = true; else if (TASKISH.test(prev.did)) newer = false; } return out;
  }
  /** his answer to "Do you mean ...?" -> a reply, { to: a whole sentence that names it }, or null: something else, and the question is gone */
  async function yes(text) {
    const a = asked; asked = null; if (!a || now() - a.at > 180000) return null; const x = low(text); if (NO.test(x)) return R('All right, sir. Nothing was changed.'); if (!YES.test(x)) return null;
    if (a.p.plain === 'move' && !(a.run && a.run[0] === 'task_set')) return { to: `move ${a.t.title} to ${a.p.to}` };
    const go = a.p.plain === 'drop' ? ['task_drop', { what: a.t.id }] : a.run, r = await quiet(() => run0(...go)), s = String((r && r.say) || 'I could not do that, sir. Nothing was changed.'); return R(s, { intent: 'core_tool', src: 'core', did: r && r.ok !== false ? go[0] : '', ok: !!r && r.ok !== false });
  }
  const fresh = () => { prev = { text: '' }; trail = []; asked = null; newer = false; };
  return { run, say, get, begin, end, yes, fresh };
}
