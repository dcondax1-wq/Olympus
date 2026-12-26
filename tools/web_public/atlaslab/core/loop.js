// ATLAS Research: the phone's own research loop. It really runs tests, one at a time, while the page is open, and keeps every one.
// Used by exp.worker.js (normal) and by research.js on the page when a phone has no module workers. node tests it directly.
//   createLoop({ T, mem, post, budget }) -> { step(), ask(text, data), runSpec(spec), add(items), state(), ready }
// How it picks: his own follow-ups first, then follow-ups of its finds, then features where earlier tests found something (and, one time in
// four, one it hardly looked at). The same test never runs twice (hash). Stops at the budget: more tests also mean more lucky ones.
// Every test uses sessions to June 2026. A find that holds up gets ONE look at the months after that, written down as `held`.
import { run, hash } from './exp.js?v=1';
import * as A from './analyst.js?v=1';

const OUTS = [['rth_rng_atr', 'mean'], ['ret_atr', 'mean'], ['trend_day', 'prob', '==', 1], ['mom30_atr', 'mean'], ['rest1000_atr', 'mean'], ['brk_ok', 'prob', '==', 1], ['gap_filled', 'prob', '==', 1], ['reversal_day', 'prob', '==', 1], ['last_hr_atr', 'mean'], ['follow_atr', 'mean'], ['big_day', 'prob', '==', 1]];
export const BUDGET = 600;

export function createLoop(o) {
  const T = o.T, mem = o.mem, post = o.post || (() => {}), left = { n: o.budget || BUDGET, of: o.budget || BUDGET };
  let exps = [], queue = [], C = [], S = { k: 'state', tries: 0, holds: 0, weak: 0, none: 0, few: 0, first: 0, last: 0 }, last = null; const seen = new Set();
  const perOut = {}; const score = {};                                    // feature -> [tests, finds]
  const learn = (e) => { for (const f of (e.spec.where || []).map((c) => c.f).concat(e.spec.by || [])) { const s = score[f] || (score[f] = [0, 0]); s[0]++; if (e.result.verdict === 'holds up') s[1]++; } perOut[e.spec.outcome.f] = (perOut[e.spec.outcome.f] || 0) + 1; };
  const ready = (async () => {
    exps = (await mem.all('exps')).filter((e) => e && e.spec && e.result); queue = (await mem.all('queue')).filter((e) => e && e.q); S = (await mem.get('kv', 'state')) || S;
    exps.forEach((e) => { seen.add(e.hash); learn(e); }); C = A.conditions(T, '09:30').concat(A.conditions(T, '10:00').filter((c) => A.knownAt(T, c.f) === '10:00'));
    sort();
  })();
  const sort = () => queue.sort((a, b) => (b.prio || 0) - (a.prio || 0) || a.at - b.at);
  const state = () => ({ ...S, left: left.n, visit: left.of - left.n, queue: queue.length, kept: exps.length, saved: mem.kept !== false });
  function pickNew() {
    let best = null;
    for (let i = 0; i < 60; i++) {
      const c = C[Math.floor(Math.random() * C.length)], t = OUTS[Math.floor(Math.random() * OUTS.length)]; if (!c || T.cols.indexOf(t[0]) < 0 || A.knownAt(T, c.f) > A.startOf(t[0])) continue;
      const spec = A.std(T, { id: null, where: [c], outcome: t[2] ? { f: t[0], stat: t[1], op: t[2], v: t[3] } : { f: t[0], stat: t[1] } }), h = hash(spec); if (seen.has(h)) continue;
      const k = score[c.f] || [0, 0], v = i % 4 === 0 ? 1 / (1 + k[0]) + 0.3 : (k[1] + 1) / (k[0] + 4) + Math.random() * 0.2, crowd = 0.6 * (perOut[t[0]] || 0) / (exps.length + 5);          // that everything moves the range is old news: spread over the outcomes
      if (!best || v - crowd > best.v) best = { v: v - crowd, spec, why: k[1] ? `${k[1]} of ${k[0]} tests with this held up` : k[0] ? 'more on a feature it knows little about' : 'never looked at before' };
    }
    if (best) return best;
    const s = A.novel(T, seen, Math.floor(Math.random() * 1e9)); return s && { spec: A.std(T, s), why: 'every single condition is done, now pairs' };
  }
  async function keep(spec, result, more) {
    const h = hash(spec), old = exps.find((e) => e.hash === h), e = { hash: h, q: A.sayQ(T, spec), spec: { ...spec, notes: undefined }, result, at: Date.now(), src: 'loop', depth: 0, ...more };
    if (old) { Object.assign(old, { at: e.at, result, ...(more.src === 'you' ? { src: 'you' } : {}) }); await mem.put('exps', old); return old; }
    exps.push(e); seen.add(h); learn(e);
    S.tries++; S.first = S.first || e.at; S.last = e.at; S[{ 'holds up': 'holds', weak: 'weak', 'too few': 'few' }[result.verdict] || 'none']++;
    await mem.put('exps', e); await mem.put('kv', S); return e;
  }
  async function add(items) {
    let n = 0;
    for (const x of items) { const spec = x.spec ? A.std(T, x.spec) : null, h = spec ? hash(spec) : 'needs:' + String(x.q).slice(0, 160); if ((spec && seen.has(h)) || queue.some((k) => k.hash === h)) continue; const r = { hash: h, q: x.q, spec, needs: x.needs || null, prio: x.prio || 1, why: x.why || '', depth: x.depth || 0, parent: x.parent || null, at: Date.now() }; queue.push(r); await mem.put('queue', r); n++; }
    // no runaway list: the least promising ones go
    sort(); while (queue.length > 200) { const d = queue.pop(); await mem.del('queue', d.hash); }
    return n;
  }
  /** one real test. null = nothing left to do */
  async function step() {
    await ready; if (left.n <= 0) return null;
    let job = null; const i = queue.findIndex((k) => k.spec);
    if (i >= 0) { job = queue.splice(i, 1)[0]; await mem.del('queue', job.hash); } else job = pickNew();
    if (!job || !job.spec) return null;
    left.n--;
    post({ type: 'start', q: A.sayQ(T, job.spec), why: job.why });
    let r; try { r = run(T, job.spec); } catch (_) { return { skipped: true }; }
    let held;
    if (r.verdict === 'holds up' && (job.spec.where || []).length) {
      r = run(T, job.spec, { draws: 20000 });          // a finer look at how lucky it would have to be
      if (r.verdict === 'holds up' && job.spec.to === A.TEST_TO) { const h = run(T, { ...job.spec, from: A.HOLD_FROM, to: undefined }, { draws: 400 }); held = { n: h.n, val: h.val, base: h.base.val, same: h.n >= 10 ? h.diff * r.diff > 0 : null }; }
    }
    const e = await keep(job.spec, r, { src: job.src || 'loop', why: job.why, parent: job.parent || null, depth: job.depth || 0, ...(held ? { held } : {}) });
    if (e.depth < 3 && r.verdict === 'holds up') { const p = Math.max(r.p || 0, r.pShift || 0, r.pBy || 0); await add(A.followUps(T, job.spec, r, seen).slice(0, 3).map((f) => ({ ...f, prio: 2 - e.depth * 0.5 - p - (perOut[job.spec.outcome.f] || 0) / (exps.length + 5), why: 'follow-up of a test that held up', depth: e.depth + 1, parent: e.hash }))); }
    post({ type: 'done', exp: e, state: state() });
    return e;
  }
  const ctx = (data) => ({ T, data: data || {}, mem: exps, hashes: seen, tries: S.tries, queue, last });
  async function finish(r, text) {
    if (r.spec && r.result && r.kind !== 'scan') { const e = await keep(r.spec, r.result, { src: 'you', why: 'you asked' }); r.hash = e.hash; }
    if (r.tries) { S.tries += r.tries; await mem.put('kv', S); }
    if (r.spec) last = { spec: r.spec };
    const id = Date.now(); await mem.put('asks', { id, q: text, title: r.title, kind: r.kind, spec: r.spec || null, hash: r.hash || null, at: id });
    r.queued = await add(r.follow.filter((f) => f.spec || f.needs).map((f) => ({ ...f, prio: f.needs ? 0 : 3, why: 'follow-up of your question' }))); r.id = id; r.state = state();
    return r;
  }
  return { ready, step, state, add, budget: (k, fresh) => { left.n = fresh ? k : Math.max(0, k - (left.of - left.n)); left.of = k; }, exps: () => exps, queue: () => queue,
    ask: async (text, data) => { await ready; return finish(A.answer(text, ctx(data)), text); },
    runSpec: async (spec0, data) => { await ready; const spec = A.vet(T, spec0); if (!spec) throw new Error('That test uses something the table does not have.'); return finish(A.answer(spec.q, { ...ctx(data), spec }), spec.q || A.sayQ(T, spec)); } };
}
