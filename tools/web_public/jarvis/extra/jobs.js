// JOBS: "research the ten best desks while I sleep", "every Monday make me a list of what I have to do", "when the Mac is on, tidy my downloads", "what did you do while I was gone", "show me the result", "cancel that job".
// The reading, the rules and the record are in the engine (core/jobs.py, core/tools_jobs.py); this is the page's half: it asks the engine, does the research pieces while the page is open (a phone page sleeps
// when it is closed, and the answer says so), carries the Mac's jobs over (os/remote.js) and keeps a copy of the list for the page os/jobs.html. Nothing here sends, posts, pays, trades or deletes, and an answer is only text.
// On this device:  olympus.jobs = { at, jobs } the copy      olympus.jobs.said = [{ uid, text, at }] a sentence the engine has not taken yet: said once, done once, also after the page was killed
// Tests: node tests/test_n0101_jobs_page.mjs
// olympus.jobs.who = this device's own name towards the engine: with the lock only one page works at a time, so a piece under that name whose page is gone goes on at once
import { beside, asksJob } from './thread.js';          // a job without a doubt
const COPY = 'olympus.jobs', SAID = 'olympus.jobs.said', PAGE = 'os/jobs.html', OPEN = ['waiting', 'running'];
const AWAY = /\b(?:while|when|as|once|before|until|till?|by the time|as soon as|next time|if|during) (?:the )?(?:i\b|i['’]?m\b|im\b|my\b|the\b|night\b|mac\b|pc\b|windows\b|computer\b|laptop\b|gone\b|away\b|asleep\b|sleep)|\bover ?night\b|\bin the background\b|\b(?:by|for|in) (?:the |tomorrow )?(?:morning|evening)\b|\b(?:tonight|tomorrow)\b|\b(?:get|come|report) back to me\b|\b(?:tell|show|ping) me (?:later|when (?:you|it))\b|\blet me know (?:later|when (?:you|it['’]?s (?:done|ready)))|\bno (?:rush|hurry)\b|\btake your time\b/i;
const TURN = /\b(?:every|each|daily|weekly|monthly|(?:mon|tues|wednes|thurs|fri|satur|sun)days)\b/i, WORK = /\b(?:research|look|find|compare|make|write|prepare|put together|figure|dig|investigate|study|page|report|list|summary|overview|rundown|give|get|tidy|clean|sort|check|see|buy|sell|send|e-?mail|text|post|pay|order|delete|empty|book|work on|collect|handle|do|run|free|check|scan|move|rename|copy|back up)\b/i, JOB = /\b(?:jobs?|mission)\b/i;
const AFTER = /\b(?:while i (?:was|slept)|last night|overnight|results?|page|report|research|comparison|findings|ready|done|finished|did you|have you|working on|waiting|running|again|redo)\b|^(?:please |ok |no,? )*(?:cancel|stop|drop|kill|forget|scrap|end|never ?mind|show|open|read|see|let|what)\b/i;
const BACK = /^(?:(?:please|ok|okay|no|so|and|jarvis)[ ,]+)*(?:cancel|stop|drop|kill|forget|scrap|end|never|show|open|read|what|did|have you|is|are|any|how)\b/i;          // about a job that is there: never said again by itself
const IT = /^(?:(?:ok|okay|yes|so|and|then|please|jarvis|can you|could you|just)[ ,]+)*(?:do|handle|research|look into|look up|work on|find out|figure out) (?:it|that|this|that one|this one)(?: for me)? (?=.*\b(?:while i|overnight|tonight|when i|before i|by (?:the )?morning|in the background)\b)/i;

export function create({ OS, ask, W = globalThis, look, remote, leads, claude, start = 4000, every = 20000 } = {}) {
  const ls = W.localStorage, D = W.document, read = (k, or) => { try { const v = JSON.parse(ls.getItem(k)); return v == null ? or : v; } catch (e) { return or; } }, put = (k, v) => { try { ls.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } };
  const phone = () => !!OS.phone, me = Math.random().toString(36).slice(2) + Date.now().toString(36), who = (() => { if (!(W.navigator && W.navigator.locks)) return me; const k = read(COPY + '.who', '') || me; put(COPY + '.who', k); return k; })(), uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
  let lk = null; const brain = () => lk || (lk = look ? Promise.resolve(look) : import('./jobs-brain.js').then((m) => m.createLook()).catch(() => null)), far = () => (remote ? Promise.resolve(remote) : import('../../renaissance/os/remote.js?v=2').catch(() => null));
  let near = false, last = '', busy = false, polled = 0;
  async function can() { const B = await brain(), R = phone() ? await far() : null, s = R ? R.state() : {}; return phone() ? { key: !!(B && B.ready()), mac: s.paired ? s.mac || 'Mac' : '', vault: !!s.vault } : { key: true }; }

  // ---- the copy of the list: the page reads it, and what is new since the last one is told
  const copy = () => read(COPY, { at: 0, jobs: [] });
  async function refresh(tell = true) {
    const r = await OS.run('job_list', { full: true }).catch(() => null); if (!r || r.ok === false || !Array.isArray(r.jobs)) return copy().jobs;
    const was = Object.fromEntries((copy().jobs || []).map((j) => [j.id, j])); let L = r.jobs; if (!put(COPY, { at: Date.now(), jobs: L })) { L = L.map((j, i) => (i < 8 ? j : { ...j, result: null })); put(COPY, { at: Date.now(), jobs: L }); }
    if (tell) for (const j of r.jobs) { const b = was[j.id]; if (j.seen || !(b ? OPEN.includes(b.state) : j.of) || !['done', 'failed'].includes(j.state)) continue; near = true; W.dispatchEvent(new W.CustomEvent('jarvis:notice', { detail: { id: 'job-' + j.id, level: 'info', private: true, text: j.state === 'done' ? `${j.title} is ready.` : `${j.title}: that did not work.`, why: j.state === 'done' ? j.say || '' : j.why || '', ask: j.state === 'done' ? 'show me the result' : 'show my jobs' } })); }
    return r.jobs;
  }

  // ---- what he says
  const his = (t) => { const c = copy().jobs || [], any = c.length > 0 || read(SAID, []).length > 0; if (/[?]\s*$/.test(t) && !any && !JOB.test(t) && !/\b(?:can|could|would|will) you\b/i.test(t)) return ''; if (AWAY.test(t) && WORK.test(t) || TURN.test(t) && WORK.test(t) || /^\W*(?:\w+ ){0,3}(?:job|mission)(?: for you)?\s*[:,-]|\b(?:do|handle) this\b/i.test(t)) return 'new'; return JOB.test(t) || (any || near) && AFTER.test(t) || near && t.split(/\s+/).length < 6 ? 'after' : ''; };
  const shape = (r) => {
    const page = r.page != null ? r.page : r.job && ['done', 'every'].includes(r.job.state) ? r.job.id : null, L = []; if (page) L.push({ href: `${PAGE}?j=${encodeURIComponent(page)}`, label: 'Open the page' }); else if (r.jobs && r.jobs.length || r.job && !r.bad) L.push({ href: PAGE, label: 'All jobs' });
    return { text: r.say, say: r.short || r.say, links: L, visual: r.visual || undefined, intent: 'jobs', from: r.sources && r.sources.length ? 'Web pages, linked on the page' : phone() ? 'On this phone' : 'On this computer', private: r.private !== false, sources: r.sources || undefined };
  };
  const withClaude = async (r, t) => {                                                                                       // what he gave Claude stands in the same list
    if (!r.jobs || !/\bjobs?\b|working on|waiting/i.test(t)) return r; const C = await Promise.race([Promise.resolve().then(async () => { const c = claude || (await import('../jobs.js?v=3')).createJobs(); return (await c.jobs()).list.filter((j) => j.state !== 'done').slice(-4); }).catch(() => []), new Promise((ok) => setTimeout(ok, 2500, []))]);
    if (!C.length) return r; if (!r.jobs.length) return null; return { ...r, say: `${r.say}\nWith Claude: ${C.map((j) => String(j.words).slice(0, 90)).join('; ')}.` };
  };
  async function hear(text) {
    let t = String(text || '').replace(/\s+/g, ' ').trim(); if (t.length < 2 || t.length > 6000) return null; const it = IT.exec(t); if (it && last) t = `do this while i am gone: ${last.replace(/[?.!]+$/, '')}`;
    if (asksJob(t, ls)) { near = true; if (!/^\W*(?:show|open|read|give)\b/i.test(t)) t = 'show me the result'; }          // "did you finish", "what did you find": the page when it is there, and how far it is when not
    const k = his(t); if (!k) return null; const id = uid(), keep = k === 'new' && !BACK.test(t); if (keep) put(SAID, [...read(SAID, []), { uid: id, text: t, at: Date.now() }].slice(-20));
    let r = await OS.run('job_hear', { text: t, uid: id, can: await can(), near }).catch(() => null); if (r && r.off) r = null; if (!r) return null;                                     // no engine right now: the sentence stays and is taken next time
    if (keep) put(SAID, read(SAID, []).filter((x) => x.uid !== id)); if (!r.mine || !r.say) return null; r = await withClaude(r, t); if (!r) return null;
    near = true; await refresh(false); if (r.far && r.far.length) far().then((R) => R && r.far.forEach((u) => R.hand('job_open', { id: u, what: 'cancel' }, 'Stop that job'))).catch(() => {}); if (r.job && OPEN.includes(r.job.state)) setTimeout(round, 400); return shape(r);
  }

  // ---- doing them: one page at a time, one piece at a time
  async function one() {
    const B = await brain(), K = B && B.ready(), x = await OS.run('job_next', { who, can: [...(K ? ['look'] : []), 'leads'] }).catch(() => null); if (!x || !x.job) return false;
    let g; if (x.do === 'leads') { const m = leads || (await import('./leads.js').catch(() => null)), T = m && m.create({ OS, ask }), r = T && await Promise.race([Promise.resolve().then(() => T.hear(x.q, {})).catch(() => null), new Promise((ok) => setTimeout(ok, 90000, null))]); g = r && r.text ? { text: r.text, sources: r.sources || [], by: r.from || '' } : { why: 'The search for businesses did not answer.' }; }
    else g = await B.look(x.q).catch(() => ({ why: 'The answer broke off.' }));
    await OS.run('job_got', { job: x.job, who, piece: x.piece, text: g.text || '', sources: g.sources || [], by: g.by || '', why: g.why || '', wait: g.wait || 0 }).catch(() => null); await refresh(); return true;
  }
  async function mac() {                                                                                                      // the Mac's jobs: over once, then ask how they are, every five minutes at most
    const L = (copy().jobs || []).filter((j) => OPEN.includes(j.state) && j.where !== 'here'); if (!L.length) return; const R = await far(); if (!R) return; const s = R.state(); if (!s.paired) return; const pc = /pc|windows/i.test(s.mac || ''), M = L.filter((j) => (j.where === 'pc') === pc); if (!M.length) return;
    const item = (j) => s.items.find((i) => i.body && i.body.tool === 'job_take' && i.body.args && i.body.args.uid === j.uid), fresh = M.filter((j) => !j.sent && !item(j)); for (const j of fresh) R.hand('job_take', { uid: j.uid, words: j.words, title: j.title }, j.words); if (fresh.length || M.some((j) => !j.sent && item(j))) await OS.run('job_back', { sent: M.filter((j) => !j.sent).map((j) => j.uid) });
    const lost = M.map((j) => [j, item(j)]).filter(([, i]) => i && (i.state === 'expired' || i.state === 'failed' || i.out && i.out.state === 'failed')); if (lost.length) await OS.run('job_back', { lost: lost.map(([j, i]) => ({ uid: j.uid, why: i.state === 'expired' ? '' : (i.out || {}).say || '' })) });
    const there = M.filter((j) => { const i = item(j); return j.sent && (!i || i.state === 'done') && !lost.some(([x]) => x === j); }); if (there.length && Date.now() - polled > 300000) { polled = Date.now(); const far_ = await R.remote(); if (far_) { const r = await far_.run('job_far', { uids: there.map((j) => j.uid) }); if (r && Array.isArray(r.jobs)) await OS.run('job_back', { jobs: r.jobs }); else polled = 0; } }
    await refresh();
  }
  async function round() {
    if (busy || D && D.hidden) return; busy = true; let wake = null;
    const go = async () => {
      for (const x of read(SAID, [])) { const r = Date.now() - x.at > 2 * 864e5 ? { ok: true } : await OS.run('job_hear', { text: x.text, uid: x.uid, can: await can(), near: false }).catch(() => null); if (!r || r.off) return; put(SAID, read(SAID, []).filter((y) => y.uid !== x.uid)); await refresh(false); }
      let L = copy().jobs || []; const due = L.some((j) => ['every', 'set'].includes(j.state) && j.next && j.next * 1000 <= Date.now()); if (!L.some((j) => OPEN.includes(j.state)) && !due) return;
      if (phone()) { if (L.some((j) => OPEN.includes(j.state) && j.where === 'here') && W.navigator.wakeLock) wake = await W.navigator.wakeLock.request('screen').catch(() => null); for (let i = 0; i < 40 && await one(); i++); }          // the screen stays on for these two minutes: a phone that locks stops the page
      await refresh(); if (phone()) await mac();
    };
    try { const K = W.navigator && W.navigator.locks; if (K) await K.request('olympus.jobs', { ifAvailable: true }, (l) => (l ? go() : null)); else await go(); } catch (e) { /* the next round */ } finally { if (wake) wake.release().catch(() => {}); busy = false; }
  }
  if (D && start >= 0) { setTimeout(round, start); setInterval(round, every); D.addEventListener('visibilitychange', () => { if (!D.hidden) setTimeout(round, 600); }); W.addEventListener('online', () => setTimeout(round, 600)); }
  return { hear, sure: (t) => beside(t) || asksJob(t, ls), note(text, reply) { near = !!(reply && reply.team === 'jobs'); if (!near && text && String(text).length > 7) last = String(text); }, round, refresh };
}
