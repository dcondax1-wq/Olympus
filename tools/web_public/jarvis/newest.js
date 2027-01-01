// "MAKE IT NOON", "MOVE IT TO SUNDAY", "CANCEL THAT" = THE NEWEST THING HE MADE IN THIS TALK (2027-01-01), on whatever list it stands. Asked before every other ear (renaissance/os/jarvis-plus.js).
// Every ear keeps its own "it", and none of them knew a calendar entry: "add lunch with Dana at 1 ... cancel that" took the dentist, an older task, off his list. Here is the one answer to "what is the newest".
//   createNewest({ act, run, now }) -> { hear(text, last) -> Promise<reply | { pass, to, otherwise } | null>, note(text, reply), settle(), wrote(tool, result), shut(tool, args), open(), fresh(), get it }
//     act(id, text)    his calendar (act.js onIt): that one entry, with its undo; id '' = the question it asked him, letGo() = no entry is "it" there any more       run(tool, args)   the engine; undo_last { record } takes back that one thing and nothing else
//     last             the answer before this one: a question that waits for him stays his to answer                      wrote(...)        every result of the engine, so what it wrote is known whoever asked for it
//     pass = the usual way may know it ("make it 5" after a goal), but while it looks nothing may touch a task: shut() is asked before every call of the engine, and `otherwise` is the answer when it tried
//     null = a task, a reminder, an alarm or a timer is the newest (act-thread.js, gist.js and ear.js do those), or the sentence is not about "it"
// It never falls back to the thing before: what cannot be moved is said, and nothing is changed. Plain ES2020, no lookbehind. Tests: tests/test_p0101_newest_thing.cjs
import { when } from './gist.js?v=3';

const low = (t) => String(t == null ? '' : t).toLowerCase().replace(/[\u2018\u2019`']/g, '').replace(/\b([ap])\.m\b\.?/g, '$1m').replace(/[?!,;]+|\.(?!\d)/g, ' ').replace(/\s+/g, ' ').trim();
const LEAD = /^(?:(?:no|nah|nope|actually|wait|ok|okay|so|and|oh|sorry|hm+|um+|well|hey|jarvis|please|just|then|now|i mean|i meant|i said|lets|can you|could you|can we|will you|go ahead and|on second thought|scratch that|never ?mind|forget it)(?= |$) ?)+/, TAIL = /(?: (?:please|then|instead|rather|actually|thanks|thank you|sir|jarvis|for me))+$/;
const IT = '(?:it|that one|this one|that|this)', DAYS = /\b(?:today|tonight|tomorrow|weekend|week|month|(?:mon|tues|wednes|thurs|fri|satur|sun)day|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|\d(?:st|nd|rd|th)\b/, NUMS = ['', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
const MOVE = new RegExp(`^(make|move|push|change|switch|set|put|bump|shift|reschedule|postpone|delay|bring|slide|have) ${IT}(?: (back|up|out|over|forward|ahead|off))?(?: (?:to|till|until|for))?(?: (.+))?$`), SPAN = /^(?:by )?(\d+|an?|half an|one|two|three|thirty|fifteen) (minutes?|mins?|hours?|hrs?|days?|weeks?)(?: (later|earlier|sooner|back|forward|up|out))?$/;
const DROP = new RegExp(`^(?:(?:cancel|delete|remove|drop|scrap|scratch|kill|erase|forget|get rid of)(?: about)? ${IT}(?: (?:off|out|too|again))?(?: (?:from|off) (?:my |the )?(?:list|calendar|planner|schedule))?|take ${IT} (?:off|out|away)(?: (?:of )?(?:my |the )?(?:list|calendar|planner|schedule))?|i (?:dont|do not) (?:need|want) ${IT}(?: any ?more)?)$`);
const DONE = new RegExp(`^(?:(?:mark|tick|check|cross) ${IT} (?:as )?(?:done|off|finished)|(?:im |i am )?done with ${IT}|finish ${IT}|i (?:did|finished) ${IT})$`), OFF = /^(?:never ?mind|forget it|scratch that)$/;
/** { do: 'move', to, bare, loose, span } | { do: 'drop' } | { do: 'done' } | null: is this sentence about "it" and nothing else? */
export function about(text, now = Date.now, asked = false) {          // asked: a question waits, so a bare "Sunday" is its answer
  const t0 = low(text), x = t0.replace(TAIL, ''), t = x.replace(LEAD, '').trim(); let m; if (!t0 || t0.length > 90) return null;
  if (!t) return OFF.test(x.replace(/^(?:(?:no|nah|ok|okay|oh|wait|actually|sorry) )+/, '')) ? { do: 'drop', loose: true } : null; if (DROP.test(t)) return { do: 'drop' }; if (DONE.test(t)) return { do: 'done' };
  const time = (y) => { let z = String(y).trim(); const k = NUMS.indexOf(z.replace(/^at /, '')); if (k > 0) z = `at ${k}`; if (/^(?:at )?\d{1,2}(?::\d\d)?$/.test(z)) { const [h, mi] = z.replace(/^at /, '').split(':').map(Number); return h >= 1 && h < 24 && !(mi > 59) ? { to: z.replace(/^at /, ''), bare: mi == null } : null; } if (/^(?:at )?(?:half|quarter) (?:past|to) (?:\d{1,2}|[a-z]+)$/.test(z)) return { to: z }; const w = when(z, now()); return (w.date || w.time != null) && !w.rest ? { to: z } : null; };
  if ((m = MOVE.exec(t))) {
    const [, v, way, rest] = m, s = SPAN.exec(rest || ''), back = /^(?:back|off)$/.test(way || ''); if (/^(?:put|bring|set|change|switch|have)$/.test(v) && back && !rest) return null;          // "put it back" is undo, not a new hour
    if (s) { const up = /earlier|sooner|up/.test(s[3] || '') || /^(?:up|forward)$/.test(way || '') || v === 'bring' && !/later|back/.test(rest + (way || '')); return s[3] || way || !/^(?:make|set|change|have|put)$/.test(v) ? { do: 'move', to: `${s[1]} ${s[2]}`, span: up ? 'up' : 'back' } : null; }
    if (!rest || /^(?:later|earlier)$/.test(rest)) return /^(?:move|push|bump|shift|reschedule|postpone|delay)$/.test(v) || rest ? { do: 'move', to: '' } : null; const y = time(rest); return y && { do: 'move', ...y };
  }
  if (!asked && t === x && !/ (?:instead|rather|actually)$/.test(t0) || /\?\s*$/.test(String(text))) return null; const y = time(t); return y && { do: 'move', loose: true, ...y };          // "no, 8 pm", "friday instead"
}

const WHAT = { note: 'is a note', list: 'is a list', payment: 'is money I wrote down', goal: 'is a goal', memory: 'is something I remember', schedule: 'runs by itself', draft: 'is a draft', idea: 'is an idea', site: 'is a page I made', tile: 'is a tile', bill: 'is a bill', fact: 'is something I remember' };
const ACK = /^(?:Noted(?:, sir)?|Got it|Good to know|Kept|Written down|Good|Okay|PARK|BUILD|DROP|I will remember that)[.:] /, WRITES = /^(?:bill_(?:day|note)|work_say|idea_(?:judge|keep)|debt_note|paid_by|earned|gift_note)$/, TASKS = /^(?:task_(?:set|drop|done)|that_task|done_already|put_that_away|change_last|ring_\w+|event_\w+)$/, OLD = /^(?:task|alarm|timer|ring|reminder|rem|event_core)$/, OLDTOOL = /^(?:task_(?:add|set|done)|ring_me|alarm|timer_\w+|appointment|event_\w+)$/, READS = /^(?:tasks_sync|undo_last|undo_can|record_undo|job_hear|sync\w*)$|_(?:show|read|look|list|all|left|find|open)$/;
export function createNewest(o = {}) {
  const now = o.now || Date.now, R = (text, x) => ({ text, say: text, intent: 'newest', src: 'ear', from: 'This phone', links: [], private: true, ...x }), cap = (s) => String(s || '').replace(/^./, (c) => c.toUpperCase()), cut = (s) => { const x = String(s || '').split('\n')[0].trim(); return x.length > 60 ? `${x.slice(0, 57).trim()}...` : x; };
  let it = null, turn = 0, at = 0, rec = null, guard = null, hit = false;
  const put = (x) => { it = { edits: 0, turn, ...x }; }, name = () => `"${cut(it.name)}"`, stays = (why) => R(`${name()} ${why} Nothing was changed.`);
  const fresh = () => { it = null; rec = null; turn = 0; }, open = () => { rec = null; };          // open: a new sentence starts, what the engine wrote before it is not its work
  /** what the engine wrote just now: a record with a time that is this moment. What it only showed him has an older one */
  function wrote(tool, r) {
    if (!r || !r.ok || READS.test(tool = String(r.did || tool || ''))) return; const z = Object.values(r).find((v) => v && typeof v === 'object' && !Array.isArray(v) && v.id && v.kind && v.at && Math.abs(now() / 1000 - v.at) < 8);
    const i = ['id', 'draft', 'idea', 'bill'].map((k) => r[k]).find((v) => typeof v === 'string' && /^[a-z]+_\w{12,}$/.test(v));
    if (z) rec = { id: z.id, kind: String(z.kind), tool, name: z.title || z.text || '' }; else if (i) rec = { id: i, kind: i.split('_')[0], tool, name: '' }; else if (WRITES.test(tool)) rec = { id: '', kind: tool.split('_')[0].replace('work', 'draft'), tool, name: '' }; else if (/_drop$|^ring_/.test(tool)) rec = { id: '', kind: 'gone', tool, name: '' };
  }
  function note(text, r) { const was = it; hears(text, r); if (it !== was && it && it.k !== 'event' && !(r && r.made) && o.letGo) o.letGo(); }          // something newer stands somewhere else: his calendar lets go of its own "it"
  function hears(text, r) {
    turn++; at = now(); const w = rec; rec = null; if (!r || !r.text) return; const x = String(r.text), i = String(r.intent || ''), m = r.made; let z;
    if (m && m.k === 'undo' || /^(?:Taken back|Cancelled, sir|Put back, sir|Undone):/.test(x)) { if (it && it.k === 'gone') { if (it.back && (it.by === 'drop' || m && m.redo)) it = it.back; } else if (it && it.edits > 0) it.edits--; else if (it) put({ k: 'gone', by: 'undo', name: it.name, kind: it.kind, back: it }); return; }
    if (/^(?:The alarm is off|Stopped the|Off your list: )/.test(x) || w && w.kind === 'gone' || m && m.k === 'cut') { const n = m ? m.title : (z = /^Off your list: (.+?)\.(?: |$)/.exec(x)) ? z[1] : /alarm/i.test(x) ? 'The alarm' : /timer/i.test(x) ? 'The timer' : 'That'; put({ k: 'gone', by: 'drop', kind: 'task', name: n, back: m && m.was === 'event' ? { k: 'event', id: m.id, name: n, edits: 1, turn } : { k: 'old', kind: 'task', name: n, edits: 0, turn } }); return; }
    if (m && m.k === 'event') { const same = it && it.k === 'event' && (it.id === m.id || m.op === 'swap' && it.name === m.title); put({ k: 'event', id: m.id, name: m.title, edits: same ? it.edits + 1 : m.op === 'put' ? 0 : 1 }); return; }
    if (m) { put({ k: /^(?:task|rem)$/.test(m.k) ? 'old' : 'other', kind: m.k, name: m.title || 'That' }); return; }
    if (i === 'act_timer') return put({ k: 'old', kind: 'timer', name: 'The timer' });
    if (w) { const old = OLD.test(w.kind) || OLDTOOL.test(w.tool), n = w.name || x.replace(ACK, '').replace(/, today(?=\.)/, '').split(/\.(?: |$)|\n/)[0]; put(old ? { k: 'old', kind: w.kind, name: n, edits: it && it.k === 'old' && it.id === w.id ? it.edits + 1 : 0, id: w.id } : { k: 'other', kind: w.kind, name: n, id: w.id, tool: w.tool }); return; }
    if (i === 'phone_app' && /^(?:Alarm|Timer|Reminder)\b/.test(x)) return put({ k: 'old', kind: 'alarm', name: 'The alarm' });
    if (/^k_(?:kept|known)$/.test(i)) return put({ k: 'other', kind: 'fact', name: x.replace(/^I know, you told me[^\n]*\n/, '').replace(ACK, '').split(/[.\n]/)[0], asks: /\bBy when\?/.test(x) });
    if (r.did === 'remember' || i === 'k_about' && /^\W*(?:(?:jarvis|please|ok|hey)\W+)*remember (?:that|my|the)\b/i.test(text)) return put({ k: 'other', kind: 'fact', name: String(text).replace(/^.*?\bremember (?:that )?/i, '') });          // he told me that one before: nothing new was written
    if (i === 'site60' && (z = /^(.+?) has a page\b/.exec(x))) return put({ k: 'other', kind: 'site', name: z[1] });
  }
  /** some kinds come without their number: asked once, right after, when it is still the last thing the engine did */
  async function settle() { const x = it; if (!x || x.k !== 'other' || x.id || !x.tool || x.settled) return; x.settled = true; const u = await o.run('undo_can', {}).catch(() => null); const id = u && u.can && u.tool === x.tool && (u.records || [])[0]; if (id && Math.abs(now() - parseInt(id.split('_').pop().slice(0, -6), 16)) < 30000) x.id = id; }          // its number starts with its hour: an older one is not the thing he just said

  /** his own words, this one entry, and undo takes it back: no "yes or no?", as with a task */
  async function sure(r) { if (it && it.k === 'event' && r.intent === 'act_confirm' && String(r.text).startsWith(`Move "${it.name}"`) && !/Not saved/.test(r.text)) { const d = await o.act('', 'yes').catch(() => null); if (d && d.intent === 'act_done') return d; } return r; }
  async function hear(text, last) {
    if (at && now() - at > 900000) fresh();
    if (last && /^act_(?:confirm|ask)$/.test(last.intent || '')) { if (!about(text, now, true)) return null; const r = await o.act('', text).catch(() => null); return r ? sure(r) : R('That still waits for your answer, sir. Nothing was changed.'); }          // a question waits: "make it 5" is about that, and about nothing else
    if (!it || it.k === 'old' || last && (last.pending || last.intent === 'core_ask')) return null; const q = about(text, now); if (!q) return null;
    const gap = turn - it.turn; if (q.loose && (gap > 0 || last && /\?\s*$/.test(last.text || '') && !it.asks)) return null;
    if (gap > 0 && q.bare && last && /^(?:[-$\d]|Your goal)/.test(last.text || '')) return null;          // "what is 15% of 80 ... make it 20": the sum he sees
    if (it.k === 'gone') return stays(it.by === 'drop' ? 'is off already, sir, so there is nothing to move or cancel.' : 'is taken back already, sir, so there is nothing to move or cancel.');
    return it.k === 'event' ? entry(q) : other(q);
  }
  /** a calendar entry, by its id */
  async function entry(q) {
    if (q.do === 'done') return stays('is in your calendar, sir, not on your list, so there is nothing to tick off. Say "cancel that" and it goes.');
    const mine = it, own = (r) => r && /^act_/.test(r.intent || '') && !/^act_(?:cancel|late|gone)$/.test(r.intent);
    if (q.do === 'drop') { const r = await o.act(mine.id, mine.edits ? 'delete it' : 'undo').catch(() => null); return own(r) ? r : stays('stays in your calendar, sir: I could not take it out.'); }          // just made: one step back, and "redo" brings it again. Changed since: his calendar asks first, as it does for everything it deletes
    const r = await o.act(mine.id, q.span ? `move it ${q.span} ${q.to}` : q.to ? `move it to ${q.to}` : 'move it').catch(() => null); if (!own(r)) return stays('stays where it is, sir: I could not read the new time.');
    return sure(r);
  }
  async function other(q) {
    const mine = it, why = WHAT[mine.kind] || 'has no hour', pass = (otherwise, to) => ({ pass: true, to: to || '', otherwise });
    if (q.do === 'drop') {
      if (mine.id) { const r = await o.run('undo_last', { record: mine.id }).catch(() => null); return r && r.ok && (r.items || []).length ? R(`Cancelled, sir: ${cut(mine.name)}.`, { did: 'undo_last', src: 'core' }) : stays('stays, sir: I could not take it back.'); }
      return pass(stays(`${why}, sir, and it stays: I cannot take it away from here.`), mine.kind === 'fact' ? 'forget that' : '');
    }
    if (q.do === 'done') return pass(stays(`${why}, sir, so there is nothing to tick off.`));
    const no = stays(mine.kind === 'schedule' ? 'runs by itself, sir, and I cannot move its hour. Say "cancel that", then tell me the new one.' : `${why}, sir, so it has no hour I can move.`);
    if (mine.asks && q.to && DAYS.test(q.to)) return pass(no, q.to); return (q.bare || mine.kind === 'draft' && /\d/.test(q.to || '')) && mine.kind !== 'note' && mine.kind !== 'schedule' ? pass(no) : no;          // "make it 5" after a goal, a sum or a bill is the number
  }
  /** while the usual way looks at a sentence about `it`: no task is touched, and an undo takes back that one thing. -> null = go ahead, { args } = with these, { r } = this is the answer */
  function shut(tool, args) {
    if (!guard) return null; const no = () => { hit = true; return { r: { ok: false, kind: 'newest', say: '' } }; }, back = () => (guard.id ? { tool: 'undo_last', args: { record: guard.id } } : no());
    if (tool !== 'say') return tool === 'undo_last' ? back() : TASKS.test(tool) ? no() : null; return /^undo\b/i.test(String(args)) ? back() : about(args, now) ? no() : null;
  }
  async function under(go) { guard = it; hit = false; try { const r = await go(); return hit ? null : r; } finally { guard = null; } }
  return { hear, note, settle, wrote, shut, under, open, fresh, get it() { return it; }, get turn() { return turn; } };
}
