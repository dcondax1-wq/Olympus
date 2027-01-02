// The second brain answers (owner 2027-01-02: his Obsidian as a living brain). What is asked, which notes know it, and the way from one to the next along his real links.
// Pure but for one thing: words(D) brings JARVIS's own reader of his notes (jarvis/vault-link.js), only with his key. No note is ever sent anywhere.
const HIDE = /\bblitz\b/i, LITTLE = new Set('a an and are as at be but by for from has have i in is it its me my of on or our so that the this to was we what when where which who why will with you your about did do does not no how all any can just than then them they there these those were been into over very more most also if say said says tell know show find give much many called thing things stuff please jarvis note notes mean means got get'.split(' '));
/** the words that matter in what he typed */
export const wordsOf = (q) => { const L = String(q || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').split(/[^a-z0-9]+/).filter((w) => w.length > 1), K = L.filter((w) => !LITTLE.has(w)); return [...new Set(K.length ? K : L)]; };
export const isQuestion = (q) => /\?\s*$/.test(q) || /^\s*(?:what|whats|what's|who|when|where|which|why|how|did|do|does|is|are|was|were|have|has|can|should|tell me|ask|explain|summari[sz]e)\b\s+\S/i.test(q);
const plain = (t) => String(t || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, ''), low = new WeakMap();
/** by title and line, at once: -> [{ i, s }] best first. loose (a whole question): half of its words is enough, rare words count more than common ones */
export function near(D, q, most = 60, loose = false) {
  let T = low.get(D); if (!T || T.length !== D.N) { T = D.title.map((t, i) => [plain(t), plain(D.line[i]), plain(D.folders[D.folder[i]][0])]); low.set(D, T); } const W = wordsOf(q), all = plain(q).trim(), R = []; if (!W.length) return R; const rare = W.map((w) => { if (!loose) return 1; let n = 0; for (const x of T) if (x[0].includes(w) || x[1].includes(w)) n++; return n ? Math.log(1 + D.N / n) : 0; }), sum = rare.reduce((a, b) => a + b, 0) || 1;
  for (let i = 0; i < D.N; i++) { const [t, l, f] = T[i]; if (HIDE.test(t)) continue; let s = 0, miss = 0; for (let k = 0; k < W.length; k++) { const w = W[k], at = t.indexOf(w); if (at >= 0) s += (at === 0 || !/[a-z0-9]/.test(t[at - 1]) ? 3 : 2) * rare[k]; else if (l.includes(w)) s += 1.1 * rare[k]; else if (f.includes(w)) s += .6 * rare[k]; else if (loose) miss += rare[k] || .8; else { s = 0; break; } } if (!s || miss > sum * .72) continue; if (loose) s *= (1 - miss / sum) * (miss > sum * .5 ? .6 : 1); if (t === all) s += 9; else if (t.startsWith(all)) s += 4; else if (all.length > 3 && t.includes(all)) s += 2; R.push({ i, s: s / W.length + Math.min(.9, Math.log(1 + D.links[i]) * .13) }); }
  return R.sort((a, b) => b.s - a.s || a.i - b.i).slice(0, most);
}
/** the shortest way along his links from one of the notes `from` to note b -> [[note, link], ...] without the first; null = not joined within `deep` steps. Busy hubs cost more, so the way goes through what belongs together */
export function way(D, from, b, deep = 4) {
  const cost = new Map(), back = new Map(); let Q = []; for (const a of from) { if (a === b) return []; cost.set(a, 0); Q.push([0, a, 0]); }
  for (let n = 0; Q.length && n < 4000; n++) { let m = 0; for (let k = 1; k < Q.length; k++) if (Q[k][0] < Q[m][0]) m = k; const [c, a, d] = Q[m]; Q[m] = Q[Q.length - 1]; Q.pop(); if (c > cost.get(a)) continue; if (a === b) { const P = []; for (let x = b; back.has(x); x = back.get(x)[0]) P.push([x, back.get(x)[1]]); return P.reverse(); } if (d >= deep) continue;
    const N = D.near(a), W = D.wires(a); if (N.length > 400 && d > 0) { const k = N.indexOf(b); if (k >= 0 && c + 2 < (cost.get(b) ?? 1e9)) { cost.set(b, c + 2); back.set(b, [a, W[k]]); Q.push([c + 2, b, d + 1]); } continue; }
    for (let k = 0; k < N.length; k++) { const x = N[k], e = c + 1 + Math.min(1, D.links[x] / 400); if (e < (cost.get(x) ?? 1e9)) { cost.set(x, e); back.set(x, [a, W[k]]); Q.push([e, x, d + 1]); } } }
  return null;
}
/** the path through the notes that know it, best first: [{ i, link: the link that leads there or -1, hit: its number among the answers or 0 }] */
export function path(D, hits) {
  const out = []; for (const [k, i] of hits.entries()) { const had = out.find((x) => x.i === i); if (had) { had.hit = k + 1; continue; } const w = out.length ? way(D, out.map((x) => x.i), i) : []; if (w) for (const [x, link] of w) if (x !== i && !out.some((y) => y.i === x)) out.push({ i: x, link, hit: 0 }); out.push({ i, link: w && w.length ? w[w.length - 1][1] : -1, hit: k + 1 }); } return out;
}
let link = null, asked = 0;
/** JARVIS's reader of his notes, once: every word of every note. null without his key */
export function words(D) { if (!D.mine) return Promise.resolve(null); return link || (link = import('../../jarvis/vault-link.js?v=9').then(async (m) => { const V = m.createVaultLink({ store: { get: async () => null, set: async () => {}, del: async () => {} } }); await V.ready; return V; }).catch(() => { link = null; return null; })); }
const place = (D) => { let M = low.get(D.path); if (!M || M.size0 !== D.N) { M = new Map(D.path.map((p, i) => [p, i])); M.size0 = D.N; low.set(D.path, M); } return M; };
/** what his notes say: { hits: [{ i, line, name }], answer, all: every note was looked at } . quick: while he types (nothing is fetched) */
export async function know(D, q, { quick = false, most = quick ? 40 : 6 } = {}) {
  const mine = near(D, q, most, !quick), W = wordsOf(q), V = await words(D); let L = [], all = true; if (V && W.length) { L = await Promise.race([V.search(W.join(' '), most, { quick }).catch(() => null), new Promise((ok) => setTimeout(ok, quick ? 2500 : 8000, null))]); const s = V.status(); all = !!L && !s.busy && !(s.total > s.notes); L = L || []; if (!s.busy && s.total > s.notes && Date.now() - asked > 1500) { asked = Date.now(); V.refresh().catch(() => {}); } }
  const M = place(D), got = new Map(), sure = L.filter((x) => x.cover >= (quick ? .99 : .5) && M.has(x.path)); if (!quick && sure.length) { const top = sure[0]; for (const x of sure) if (x.cover >= Math.min(.85, top.cover) && x.score > top.score * .25) got.set(M.get(x.path), { line: (x.lines.length > x.skip ? x.lines.slice(x.skip) : x.lines).slice(0, 3).join(' ').slice(0, 420) }); }
  for (const x of mine) if ((quick || got.size < most && (!got.size || x.s > mine[0].s * (got.size < 3 ? .08 : .7))) && !got.has(x.i)) got.set(x.i, { line: D.line[x.i], title: true }); if (quick) for (const x of sure) { const i = M.get(x.path); if (!got.has(i)) got.set(i, { line: x.snippet }); else if (!got.get(i).line) got.get(i).line = x.snippet; }
  const hits = [...got].slice(0, most).map(([i, x]) => ({ i, line: x.line || D.line[i] || '', name: D.title[i] })); return { hits, all };
}
