/* JARVIS in the Claude app: what he knows of him (2027-01-01). Lines in his own corner of the page's database (data/users/<id>/...; nobody else can read them), said by him
 * ("remember that ...") or noticed in what HE wrote (by: 'learned'). A new line about the same thing takes the old one's place. Nothing here ever goes into a web call. */
import { createMemory } from '../extras.js';
const low = (s) => String(s || '').toLowerCase(), STOP = new Set('the a an and or to of in on at is are was were be am i im ive my me mine he his him you your it its that this with for from as so just now very really have has had do does did not no yes will would can could should about what when where who how which if then than some any all one'.split(' '));
const ROOTS = [['eat', 'food', 'cook', 'dinner', 'lunch', 'breakfast', 'restaurant', 'recipe', 'meal', 'allerg', 'vegan', 'vegetarian', 'spicy', 'diet'], ['watch', 'movie', 'film', 'show', 'series', 'anime', 'netflix'], ['music', 'song', 'listen', 'artist', 'band', 'playlist', 'rap'], ['train', 'gym', 'workout', 'run', 'lift', 'fitness', 'weight'], ['live', 'town', 'city', 'weather', 'near', 'nearby', 'home', 'rain', 'snow', 'forecast', 'local'], ['sister', 'brother', 'mom', 'dad', 'mother', 'father', 'family', 'wife', 'girlfriend', 'boyfriend', 'husband', 'friend', 'gift', 'birthday', 'present'], ['read', 'book'], ['car', 'drive'], ['wear', 'clothes', 'style', 'shoes'], ['game', 'gaming', 'xbox', 'playstation'], ['travel', 'trip', 'vacation', 'flight']];
const stem = (w) => w.replace(/(?:ing|ed|es|s)$/, (m, i) => (i >= 3 ? '' : m)), words = (s) => [...new Set((low(s).match(/[a-z0-9$]{2,}/g) || []).filter((w) => !STOP.has(w)).map(stem))];
const roots = (W) => ROOTS.map((R, i) => (R.some((r) => W.some((w) => w === r || (r.length > 3 && w.startsWith(r)))) ? i : -1)).filter((i) => i >= 0);
const ALWAYS = /\b(?:call me|name is|i live|i am from|i'm from|answer me|talk to me|speak|explain things|years old|my goal|i want to)\b/i;
export function createKnown({ db, uid, now }) {
  const M = createMemory({ db, uid }), T = now || (() => Date.now());
  /** the lines this question is about (near), and what a friend would have in mind anyway (more) */
  function about(q) {
    const Q = words(q), G = roots(Q), near = [], more = []; for (const x of M.list()) { const W = words(x.text), hit = Q.some((w) => w.length > 2 && W.includes(w)), g = roots(W).some((i) => G.includes(i)); (hit || g ? near : more).push(x); }
    return { near: near.slice(0, 10).map((x) => x.text), more: more.sort((a, b) => ALWAYS.test(b.text) - ALWAYS.test(a.text) || b.t - a.t).slice(0, 14).map((x) => x.text) };
  }
  async function add(text, by) {
    const t = String(text || '').replace(/\s+/g, ' ').trim(), W = words(t); if (by === 'learned' && (W.length < 1 || t.length > 260)) return null;
    for (const x of M.list().slice()) { const V = words(x.text), n = W.filter((w) => V.includes(w)).length, same = n / Math.max(1, Math.min(W.length, V.length)); if (low(x.text) === low(t) || (same >= 0.8 && V.length >= W.length && by === 'learned')) return x; if (same >= 0.6 && /\b(?:live|moved|favorite|favourite|birthday|goal|call me|weigh|job|car)\b/i.test(t) && /\b(?:live|moved|favorite|favourite|birthday|goal|call me|weigh|job|car)\b/i.test(x.text)) await M.remove(x.id); }
    return M.add(t);
  }
  return { ok: M.ok, load: M.load, list: M.list, match: M.match, remove: M.remove, add, about, now: T, async clear() { for (const x of M.list().slice()) await M.remove(x.id); } };
}
