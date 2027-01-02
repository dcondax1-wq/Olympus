// THE LINE TO THE AI (STUDIOAI, 2027-01-02): one question, streamed, to the first free model that answers. His own keys only, in a header, only to their own provider; the paid kind is never asked.
//   createWire({ key, storage, fetch, now, sleep, times }) -> { ready(), rows(job), why(), ask({ job, system, user, out, think, json, signal, onText, onWait, skip, small }) }
//   ask -> { text, cut, broken, id, provider, small } | { text: '', why, need }          cut = the model ran out of room; broken = the line fell in the middle: what came so far is given back, never thrown away
// Limits: what agent.js learned ('jarvis.limits') and what the panel maker learned ('olympus.jobs.rest') is read, a refusal is written to the first, so all three keep off a resting model. The provider's own words are never shown.
// Plain ES2020, no DOM. Test: node tests/test_studio_ai.mjs
import { PROVIDERS, MODELS, readRefusal, sseReader, collector, keyOwner, cleanKey, tokens } from '../../agent.js?v=20';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), FREE = ['gemini', 'openrouter', 'groq'], LIMITS = 'jarvis.limits', JOBS = 'olympus.jobs.rest';
// one more free one that writes good pages (openrouter.ai/api/v1/models, read 2027-01-02: 1M context, 943K out)
const ROWS = { ...MODELS, glm: { p: 'openrouter', id: 'z-ai/glm-5.3:free', rpm: 20 } };
// plan and small repairs go to the one with 500 free calls a day first, the long writing to the best; Groq holds 8,000 tokens a minute, so there the page is written in pieces (small)
export const JOB = { read: ['lite', 'flash'], words: ['flash', 'hydrogen', 'helium', 'lite', 'glm', 'nemotron', 'g120', 'qwen', 'g20', 'gemma'], plan: ['lite', 'flash', 'hydrogen', 'helium', 'glm', 'nemotron', 'g120', 'qwen', 'g20', 'gemma'], write: ['helium', 'hydrogen', 'flash', 'glm', 'nemotron', 'lite', 'gemma', 'g120', 'qwen', 'g20'], fix: ['flash', 'hydrogen', 'helium', 'lite', 'glm', 'nemotron', 'g120', 'qwen', 'g20', 'gemma'] };
const TIMES = { first: 60000, idle: 30000, total: 270000 };

export function createWire(o = {}) {
  const ls = o.storage || (() => { try { return globalThis.localStorage; } catch (e) { return null; } })(), go = o.fetch || ((...a) => globalThis.fetch(...a)), now = o.now || (() => Date.now()), nap = o.sleep || ((ms, s) => new Promise((ok) => { const t = setTimeout(ok, ms); if (s) s.addEventListener('abort', () => { clearTimeout(t); ok(); }, { once: true }); })), T = { ...TIMES, ...(o.times || {}) };
  const read = (k) => { try { const v = JSON.parse((ls && ls.getItem(k)) || 'null'); return isObj(v) ? v : {}; } catch (e) { return {}; } };
  function keys() {
    let k = typeof o.key === 'function' ? o.key() : o.key; if (k === undefined || k === null) { const c = read('jarvis.smart'); if (c.on === false) return {}; k = c.keys; } if (typeof k === 'string') { const c = cleanKey(k), p = keyOwner(c); k = p ? { [p]: c } : {}; } if (isObj(k) && isObj(k.keys)) k = k.on === false ? {} : k.keys;
    const out = {}; for (const p of FREE) if (isObj(k) && typeof k[p] === 'string' && k[p].trim()) out[p] = k[p].trim(); return out;
  }
  const offline = () => !!(globalThis.navigator && globalThis.navigator.onLine === false), spent = {};
  const restOf = (id) => { const r = ROWS[id], L = read(LIMITS).m || {}, B = read(JOBS), t = now(), g = (x, k) => (isObj(x) ? +x[k] || 0 : 0); return Math.max(0, g(L[r.p], 'rest') - t, g(L[`${r.p}|${r.id}`], 'rest') - t, g(B[r.p], 'until') - t, g(B[id], 'until') - t); };
  /** why it rests, in our own words */
  const whyRest = (id) => { const r = ROWS[id], m = read(LIMITS).m || {}, B = read(JOBS), t = now(), x = [m[r.p], m[`${r.p}|${r.id}`]].find((y) => isObj(y) && y.rest > t) || [B[r.p], B[id]].find((y) => isObj(y) && y.until > t); return x && typeof x.why === 'string' && x.why ? `${x.why.replace(/\.$/, '')}.` : ''; };
  function rest(id, f) { const r = ROWS[id], k = f.scope === 'provider' ? r.p : `${r.p}|${r.id}`; try { const v = read(LIMITS), m = isObj(v.m) ? v.m : {}, w = isObj(m[k]) ? m[k] : {}; m[k] = { ...w, rest: Math.max(f.until, now() + 4000), why: f.why, kind: f.kind }; if (f.tpm) m[`${r.p}|${r.id}`] = { ...(isObj(m[`${r.p}|${r.id}`]) ? m[`${r.p}|${r.id}`] : {}), tpm: f.tpm }; ls.setItem(LIMITS, JSON.stringify({ v: 1, m })); } catch (e) { spent[id] = Math.max(f.until, now() + 4000); } }
  const small = (id) => ROWS[id].p === 'groq';
  /** Groq counts question and answer of the last minute together: ms until so many tokens fit, Infinity = never */
  const used = {}; const fits = (id, need) => { const r = ROWS[id], t = now(), tpm = ((read(LIMITS).m || {})[`${r.p}|${r.id}`] || {}).tpm || r.tpm || 0, U = (used[id] = (used[id] || []).filter((x) => t - x[0] < 61000)); if (r.rpm && U.length >= r.rpm) return U[0][0] + 61000 - t; if (!tpm || !small(id)) return 0; if (need > tpm) return Infinity; let s = U.reduce((a, x) => a + x[1], 0), w = 0; for (const x of U) { if (s + need <= tpm) break; s -= x[1]; w = x[0] + 61000 - t; } return Math.max(0, w); };
  const rows = (job) => { const K = keys(); return (JOB[job] || JOB.write).filter((id) => K[ROWS[id].p]); }, ready = () => !offline() && rows('write').some((id) => !restOf(id) && !((spent[id] || 0) > now()));

  /** bare = the plainest request there is: the second try when a provider did not know one of our fields. Groq gets no JSON switch at all: with it nothing may be streamed there, and a cut answer is an error instead of half an answer */
  function request(id, { system, tools, user, out, think, json, bare }) {
    const r = ROWS[id], K = keys()[r.p], msg = [{ role: 'system', content: system }, { role: 'user', content: user }];
    if (r.p === 'gemini') return { url: `${PROVIDERS.gemini.url}${encodeURIComponent(r.id)}:streamGenerateContent?alt=sse`, headers: { 'x-goog-api-key': K }, body: { systemInstruction: { parts: [{ text: system }] }, contents: [{ role: 'user', parts: [{ text: user }] }], ...(tools ? { tools } : {}), generationConfig: { maxOutputTokens: out, ...(bare ? {} : { temperature: json ? 0.9 : 1 }), ...(json && !bare ? { responseMimeType: 'application/json' } : {}), ...(r.effort && !bare ? { thinkingConfig: { thinkingLevel: think || 'medium' } } : {}) } } };
    return { url: PROVIDERS[r.p].url, headers: { authorization: `Bearer ${K}` }, body: { model: r.id, messages: msg, stream: true, ...(r.p === 'groq' ? { max_completion_tokens: out, ...(r.effort && !bare ? { reasoning_effort: r.effort.quick } : {}), ...(r.hideThinking && !bare ? { reasoning_format: 'hidden' } : {}) } : { max_tokens: out, ...(bare ? {} : { reasoning: { exclude: true } }) }) } };
  }
  async function call(id, q, { signal, onText, until }) {
    const c = new AbortController(), off = () => c.abort(); let timer, late = false, text = ''; const arm = (ms) => { clearTimeout(timer); timer = setTimeout(() => { late = true; c.abort(); }, Math.max(50, Math.min(ms, until - now()))); }, gate = (p0) => new Promise((ok, no) => { const p = Promise.resolve(p0); p.catch(() => {}); const x = () => no(Object.assign(new Error('gone'), { gone: true })); if (c.signal.aborted) return x(); c.signal.addEventListener('abort', x, { once: true }); p.then(ok, no); });
    if (signal) { if (signal.aborted) return { stop: true, text }; signal.addEventListener('abort', off, { once: true }); } const r = ROWS[id], R = request(id, q); (used[id] = used[id] || []).push([now(), tokens(q.system) + tokens(q.user) + q.out]);
    try {
      arm(T.first); const res = await gate(go(R.url, { method: 'POST', headers: { 'content-type': 'application/json', ...R.headers }, body: JSON.stringify(R.body), signal: c.signal, referrerPolicy: 'no-referrer', credentials: 'omit' }));
      if (!res.ok) { const b = await gate(res.text()).catch(() => ''); return { refused: readRefusal(r.p, res.status, res.headers, b, now()), text }; }
      const col = collector(r.p); let bad = null, any = false; const see = (d) => { if (d === '[DONE]' || bad) return; let j; try { j = JSON.parse(d); } catch (e) { return; } any = true; try { const add = col.push(j); if (add) { text += add; if (onText) onText(add, text); } } catch (e) { bad = e; } }, rd = sseReader(see);
      if (res.body && res.body.getReader) { const g = res.body.getReader(), dec = new TextDecoder(); let raw = ''; for (;;) { const { done, value } = await gate(g.read()); if (done) break; arm(text ? T.idle : T.first); const s = dec.decode(value, { stream: true }); if (!any && raw.length < 3e5) raw += s; rd.push(s); } rd.push(dec.decode()); rd.end(); if (!any && raw.trim().startsWith('{')) see(raw); } else { const s = await gate(res.text()); rd.push(s); rd.end(); if (!any) see(s); }
      if (bad) return { text, broken: true, kind: bad.kind }; let e = null; try { e = col.end(); } catch (x) { return { text, broken: true, kind: x.kind }; } return { text, cut: !!e.cut };
    } catch (e) { return signal && signal.aborted ? { stop: true, text } : { text, broken: true, late, kind: late ? 'slow' : 'net' }; } finally { clearTimeout(timer); if (signal) signal.removeEventListener('abort', off); }
  }
  /** asks down the list; a model that refuses is left alone until its own time, the next one is asked. When all rest for less than patience ms, it waits and says so */
  async function ask(q0) {
    const until = now() + (q0.ms || T.total), patience = q0.patience === undefined ? 75000 : q0.patience, lost = new Set(q0.skip || []), plain = new Set(), tried = {}; let why = '', hops = 0; if (offline()) return { text: '', why: 'There is no internet right now.' }; const all = rows(q0.job); if (!all.length) return { text: '', why: 'That needs a key. His free Google key is enough.'.replace('His', 'Your'), need: 'key' };
    for (; now() < until - 500 && hops < 14; hops++) {
      if (q0.signal && q0.signal.aborted) return { text: '', stop: true, why: 'Stopped.' }; let best = null;
      for (const id of all) { if (lost.has(id) || lost.has(ROWS[id].p) || (tried[id] || 0) > 2) continue; if (q0.small === false && small(id)) continue; const q = q0.shape ? q0.shape(small(id), id) : q0, w = Math.max(restOf(id), (spent[id] || 0) - now(), fits(id, tokens(q.system) + tokens(q.user) + q.out)); if (!Number.isFinite(w)) continue; if (w <= 0) { best = { id, q, w: 0 }; break; } if (!best || w < best.w) best = { id, q, w }; }
      if (!best) break; if (best.w > 0) { if (best.w > patience || best.w > until - now()) { why = why || whyRest(best.id) || 'Your free AI calls are used up for now.'; break; } if (q0.onWait) q0.onWait(best.w, PROVIDERS[ROWS[best.id].p].name); await nap(best.w + 250, q0.signal); continue; }
      const { id, q } = best, p = ROWS[id].p; tried[id] = (tried[id] || 0) + 1; if (q0.onModel) q0.onModel(id, small(id)); const r = await call(id, plain.has(id) ? { ...q, bare: true } : q, { signal: q0.signal, onText: q0.onText, until });
      if (r.stop) return { text: r.text, stop: true, why: 'Stopped.' }; const info = { id, provider: PROVIDERS[p].name, small: small(id) };
      if (r.refused) { const f = r.refused; why = `${f.why}.`; if (f.kind === 'big') { if (f.tpm) rest(id, { ...f, until: 0 }); lost.add(id); continue; } if (f.kind === 'field' || f.kind === 'badtool' || f.kind === 'other') { if (!plain.has(id) && !q.tools) plain.add(id); else lost.add(id); continue; } rest(id, f); if (f.scope === 'provider' && f.until - now() > patience) lost.add(p); continue; }
      if (r.text && (r.broken || r.cut || r.text.trim())) return { text: r.text, cut: !!r.cut, broken: !!r.broken, ...info };
      why = r.kind === 'declined' ? `${info.provider} did not want to write that.` : r.late ? 'The answer took too long.' : r.broken ? `I could not reach ${info.provider}.` : 'The answer came back empty.'; if (r.kind === 'net' && tried[id] < 2) { await nap(1200, q0.signal); continue; } lost.add(r.kind === 'net' ? p : id);
    }
    return { text: '', why: why || 'The AI did not answer.' };
  }
  return { ready, rows, ask, keys, offline, small, restOf };
}
export { tokens };
