// WORK AND MONEY, TOGETHER WITH HIM (owner 2026-12-30: "How can it be a real life Jarvis like the one in Iron Man?"). The page's thin side of core/tools_earn.py: the engine decides and writes, this file
// asks it first, runs the clock of a work block, looks in once in the middle, keeps his journal and his lists, and hands night work to Claude (jarvis/jobs.js).
//   createWork({ ask, page, OS, smart, jobs, storage, now, emit, line, sync }) -> { hear(text) -> Promise<reply | null>, note(text, reply), block(), close() }
//     ask(text)  the whole JARVIS      page(text)  the page's own part (rules and the mind)      OS  the engine: get, run, say, phone      smart()  true = a key is on
//     reply null = not about work: the usual way answers
// With a key the mind writes, plays a part and explains (MIND below) and the engine is the fallback; the block, the prices, the money list and "while I sleep" never go to an AI.
// Nothing here sends, signs up, applies, pays, posts or trades. Test: node tests/test_jarvis_work.mjs
import { createJobs } from './jobs.js?v=1';

const KEY = 'jarvis.work', MIND = /^(?:write|draft|reply|play|ideas|list|topic|explain|two|weekend|prop|proposal)$/;
const flat = (s) => String(s == null ? '' : s).replace(/[’‘]/g, "'").replace(/\s+/g, ' ').trim(), min = (n) => `${n} minute${n === 1 ? '' : 's'}`;
const YES = /^(?:yes|yep|yeah|ok(?:ay)?|sure|do it|go ahead)(?:[, ]+(?:please|do it|go ahead|cancel it|take it back|drop it))*[.!]*$/i, WEAK = /^(?:no_answer|ai_down|assistant_offline|search|unknown|cant|empty|fallback|tool_error|no_page)$/;

export function createWork(o = {}) {
  const W = globalThis, LS = o.storage || W.localStorage, now = o.now || Date.now, D = o.OS, jobs = o.jobs === null ? null : o.jobs || createJobs({ storage: LS }), smart = o.smart || (() => { try { return !!((W.JARVIS_SMART.status() || {}).smart || {}).active; } catch (e) { return false; } });
  const emit = o.emit || ((d) => W.dispatchEvent(new CustomEvent('jarvis:notice', { detail: d }))), line = o.line || ((t) => { try { if (W.OlyJournal && W.OlyJournal.line) W.OlyJournal.line('JARVIS', t); } catch (e) { /* the journal waits */ } });
  let handed = '', by = '', ticks = [];
  const read = () => { try { return JSON.parse(LS.getItem(KEY)) || null; } catch (e) { return null; } }, save = (b) => { try { if (b) LS.setItem(KEY, JSON.stringify(b)); else LS.removeItem(KEY); } catch (e) { /* no room: the block still runs */ } };

  /* ---- the clock: one look in the middle, one word at the end; both quiet, both only while the page is open */
  const clear = () => { ticks.forEach(clearTimeout); ticks = []; };
  function watch() {
    clear(); const b = read(); if (!b) return; if (now() > b.end + 54e5) return save(null);
    const at = (t, f) => { const d = t - now(); if (d > 0) ticks.push(setTimeout(f, d)); };
    at(b.check, () => emit({ id: 'work-mid', key: 'work-mid', kind: 'work', level: 'tip', text: `${min(Math.max(1, Math.round((b.end - now()) / 6e4)))} left. Still on it?`, why: b.title, do: [{ label: 'Done', ask: 'done' }, { label: 'Stuck', ask: 'stuck' }], ask: 'stuck', private: true }));
    at(b.end, () => emit({ id: 'work-end', key: 'work-end', kind: 'work', level: 'soon', text: 'Time is up. Say stop and I write down what came out, or ten more minutes.', why: b.title, do: [{ label: 'Stop', ask: 'stop' }, { label: 'Ten more', ask: 'ten more minutes' }], ask: 'stop', private: true }));
  }
  function clock(r) {
    const t = r.timer; if (!t) return; if (t.stop) { save(null); return clear(); }
    const b = read() || {}, n = now(); save({ title: (r.block || {}).title || b.title || '', end: n + t.minutes * 6e4, check: t.check ? n + t.check * 6e4 : 0 }); watch();
  }
  const LABEL = (s) => String(s.title || s.url).slice(0, 60);
  function shape(r) {
    clock(r); if (r.journal && D.phone) line(r.journal); if (r.sync && o.sync) o.sync();
    const S = (r.sources || []).filter((s) => s && /^https:/.test(s.url || '')), text = r.detail || r.say;
    return { text, say: r.say, intent: 'work', src: 'core', from: D.phone ? 'This phone' : 'This computer', private: true, links: S.map((s) => ({ href: s.url, label: LABEL(s) })), apps: (r.apps || []).filter((a) => /^(?:sms|mailto):/.test(a.href || '')), copy: r.copy || undefined, follow: (r.follow || []).slice(0, 3), block: r.block || undefined };
  }
  async function local(t) {
    const r = await D.say(t).catch(() => null); if (!r || !r.say || (r.did || r.tool) !== 'work_say') return r && r.say && r.did ? shape(r) : null;
    if (r.job && jobs) { const j = await jobs.ask(`have Claude ${r.job}`); handed = 'new'; if (j) return { ...j, follow: ['What is Claude working on?', 'Cancel that job'] }; }
    return shape(r);
  }

  async function hear(text) {
    const t = flat(text), was = handed; handed = ''; if (!t || t.length > 4000) return null;
    if (jobs) {
      if (was === 'new' && YES.test(t)) { handed = was; return { text: 'It is already with him. You do not have to do anything.', say: 'It is already with him. You do not have to do anything.', intent: 'jobs', src: 'jobs', links: [], private: true }; }
      if (was === 'drop' && YES.test(t)) return { text: 'Already taken back. Claude will not start it.', say: 'Already taken back. Claude will not start it.', intent: 'jobs', src: 'jobs', links: [], private: true };
      const m = jobs.match(t); if (m) { const j = await jobs.ask(t); if (j) { handed = m === 'list' ? '' : m; return j; } }
    }
    if (!D || !D.get) return null;
    const c = await D.get('can?q=' + encodeURIComponent(t) + (by === 'page' ? '&last=page' : '')).catch(() => null); if (!c || c.tool !== 'work_say') return null;
    if (smart() && MIND.test(c.part || '') && o.page) { const r = await o.page(t).catch(() => null); if (r && r.text && !WEAK.test(r.intent || '') && !/^Closest I have/.test(r.text)) return r; }
    return local(t);
  }
  /** what somebody else answered: "shorter" is about that now */
  const note = (text, r) => { by = r && r.src !== 'core' && r.src !== 'jobs' ? 'page' : 'core'; };
  watch(); return { hear, note, block: read, close: clear };
}
