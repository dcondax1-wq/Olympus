// NEVER THE SAME LINE TWICE (WIT, 2027-01-01): what JARVIS said, sentence by sentence, kept on this device only, so the next answer can be another one.
//   const P = createPicker({ storage, now, rand })
//   P.pick(id, pool, c)   -> { text, more, a, entry } | null    words of this pool he has not heard; when all were used, the ones he heard longest ago
//   P.used(pool)          true = he has heard all of it
//   P.heard(text)         -> how many days ago a sentence of this text was said (Infinity = never)
//   P.note(text)          everything he was told, by anybody: a line of the AI counts too
//   P.plain(text)         "sir" stays in about one answer of six; the rest of them lose it
//   P.openers()           the first words of his last answers, for an AI that must not open the same way again
// Kept: short marks of sentences (never the sentences), 5,200 at most (about 100 KB), localStorage 'jarvis.wit.v1'. Nothing is sent anywhere. Plain ES2020, no lookbehind.
const KEY = 'jarvis.wit.v1', MOST = 5200, DAY = 864e5;
export const sentences = (t) => String(t || '').replace(/\s+/g, ' ').split(/([.?!:]["')]?\s+)/).reduce((l, x, i) => (i % 2 ? (l[l.length - 1] += x, l) : (l.push(x), l)), []).map((x) => x.trim()).filter(Boolean);
const norm = (s) => String(s || '').toLowerCase().replace(/,? sir\b/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
export const mark = (s) => { let h = 2166136261; const t = norm(s); for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); };
/** which part of the day an entry is for: morning 5-11, day 11-17, evening 17-22, night 22-5, late 0-5 */
export const fits = (when, c) => { if (!when) return true; const L = Array.isArray(when) ? when : [when], h = c.h, P = { morning: h >= 5 && h < 11, day: h >= 11 && h < 17, evening: h >= 17 && h < 22, night: h >= 22 || h < 5, late: h < 5, weekend: !!c.weekend, workday: !c.weekend }; return L.some((w) => P[w]); };
export const clock = (ms) => { const d = new Date(ms), h = d.getHours(), dow = d.getDay(); return { ms, h, dow, weekend: dow === 0 || dow === 6, part: h < 5 ? 'late' : h < 11 ? 'morning' : h < 17 ? 'day' : h < 22 ? 'evening' : 'night' }; };

export function createPicker(o = {}) {
  const now = o.now || (() => Date.now()), rand = o.rand || Math.random; let mem = null;
  const box = () => { try { return o.storage || globalThis.localStorage || null; } catch (e) { return null; } };
  const load = () => { if (mem) return mem; try { const j = JSON.parse(box().getItem(KEY) || 'null'); mem = j && j.s && typeof j.s === 'object' ? j : null; } catch (e) { mem = null; } mem = mem || { s: {}, sir: 9, op: [] }; mem.op = Array.isArray(mem.op) ? mem.op : []; return mem; };
  let wait = null; const write = () => { wait = null; try { box().setItem(KEY, JSON.stringify(mem)); } catch (e) { /* this talk still knows */ } };
  const save = () => { const k = Object.keys(mem.s); if (k.length > MOST) for (const x of k.sort((a, b) => mem.s[a] - mem.s[b]).slice(0, k.length - MOST + 200)) delete mem.s[x]; if (!wait) { wait = true; Promise.resolve().then(write); } };
  const min = () => Math.round(now() / 6e4);
  const last = (s) => load().s[mark(s)] || 0;
  /** when any sentence of it was said last; short ones ("Fair enough.") do not count */
  const lastOf = (t) => Math.max(0, last(t), ...sentences(t).filter((x) => norm(x).split(' ').length > 2).map(last));
  const choose = (L, at) => { let best = Infinity, out = []; for (const x of L) { const v = at(x); if (v < best) { best = v; out = [x]; } else if (v === best) out.push(x); } return out[Math.floor(rand() * out.length) % out.length]; };
  function pick(id, pool, c = clock(now())) {
    const all = (pool || []).map((e) => (typeof e === 'string' ? { t: e } : e)).filter((e) => e && e.t); if (!all.length) return null; let L = all.filter((e) => fits(e.when, c)); if (!L.length) L = all.filter((e) => !e.when); if (!L.length) L = all;
    const timed = L.filter((e) => e.when && lastOf(Array.isArray(e.t) ? String(e.t[0][0]) : e.t) === 0); if (timed.length && rand() < 0.45) L = timed;          // words made for this hour come first, half of the time
    const e = choose(L, (x) => (Array.isArray(x.t) ? Math.min(...x.t[x.t.length > 1 ? 1 : 0].map(last)) : lastOf(x.t)));
    const text = Array.isArray(e.t) ? e.t.map((part) => choose(part, (x) => (x ? last(x) : min() - 1440 * 3))).filter(Boolean).join(' ') : e.t;
    if (Array.isArray(e.t)) { const m = load(); for (const part of e.t) for (const x of part) if (x && text.includes(x)) m.s[mark(x)] = min(); }
    note(text); return { text, more: e.more || '', a: e.a, entry: e };
  }
  /** every line of this pool was said at some time: the same words again would be a repeat */
  const used = (pool) => { const L = (pool || []).map((e) => (typeof e === 'string' ? e : e && e.t)).filter((x) => typeof x === 'string'); return L.length > 0 && L.every((x) => lastOf(x) > 0); };
  function note(text) { const m = load(), t = min(); if (!text) return; m.s[mark(text)] = t; for (const s of sentences(text)) if (norm(s).split(' ').length > 2) m.s[mark(s)] = t; save(); }
  /** the same question brought the very same answer before (more than two minutes ago) */
  function same(q, text) { const m = load(), a = mark(q), b = mark(text); m.q = m.q || {}; const w = m.q[a], t = min(), yes = !!w && w[0] === b && t - w[1] >= 2; m.q[a] = [b, t]; const k = Object.keys(m.q); if (k.length > 300) for (const x of k.sort((x, y) => m.q[x][1] - m.q[y][1]).slice(0, 60)) delete m.q[x]; save(); return yes; }
  function opened(text) { const m = load(), w = String(text || '').split(/\s+/).slice(0, 4).join(' ').slice(0, 40); if (w) { m.op = [w, ...m.op.filter((x) => x !== w)].slice(0, 14); save(); } }
  const strip = (t) => String(t || '').replace(/^Sir, ([a-z])/, (_, a) => a.toUpperCase()).replace(/,? [Ss]ir(?=\s*(?:[,.:;?!)]|\n|$))/g, '').replace(/,? sir, /g, ', ');
  /** -> the same words with "sir" only now and then. one = false: only look, keep no count */
  function plain(text) { const m = load(); if (!/\bsir\b/i.test(text)) { m.sir = (m.sir || 0) + 1; return text; } if ((m.sir || 0) >= 5) { m.sir = 0; let n = 0; return String(text).replace(/,? sir(?=\s*(?:[,.:;?!)]|\n|$))/gi, (x) => (n++ ? '' : x)); } m.sir = (m.sir || 0) + 1; return strip(text); }
  return { pick, used, note, same, opened, plain, strip, heard: (t) => { const l = lastOf(t); return l ? (min() - l) * 6e4 / DAY : Infinity; }, openers: () => load().op.slice(0, 10), reload: () => { mem = null; } };
}
