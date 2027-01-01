/* Who is who on this computer (APPHANDS): a name as he says it -> a Discord chat, a number, a mail. Learned from his own words or after his yes. Kept on this computer only.
 * A gamer name through a microphone is never clean ("d one f p c three"): names are compared by their sound-letters, and two that are close are asked about, never guessed. */
const KEY = 'jarvis.hands.people.v1';
const WORD = { zero: 0, oh: 0, one: 1, won: 1, two: 2, to: 2, too: 2, three: 3, four: 4, for: 4, five: 5, six: 6, seven: 7, eight: 8, ate: 8, nine: 9, ten: 10, see: 'c', sea: 'c', bee: 'b', be: 'b', dee: 'd', eff: 'f', gee: 'g', jay: 'j', kay: 'k', okay: 'ok', el: 'l', em: 'm', en: 'n', pee: 'p', pea: 'p', queue: 'q', cue: 'q', are: 'r', ess: 's', tea: 't', tee: 't', you: 'u', vee: 'v', ex: 'x', why: 'y', zee: 'z', underscore: '', dot: '', dash: '' };
const words = (s) => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f'’]/g, '').split(/[^\p{L}\p{N}]+/u).filter(Boolean);
export const plain = (s) => words(s).join('');
/** "D one F P C three" and "D1 FPC3" -> d1fpc3 */
export const sound = (s) => words(s).map((w) => (w in WORD ? WORD[w] : w)).join('');
export function apart(a, b) { const n = b.length; let p = Array.from({ length: n + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const q = [i]; for (let j = 1; j <= n; j++) q[j] = Math.min(q[j - 1] + 1, p[j] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); p = q; } return p[n]; }
/** 0 = the same name, 1 = nothing in common */
export function far(said, name) { const a = plain(said), b = plain(name); if (!a || !b) return 1; if (a === b) return 0; const x = sound(said), y = sound(name); if (x === y) return 0.02; return Math.min(apart(a, b) / Math.max(a.length, b.length), apart(x, y) / Math.max(x.length, y.length) + 0.02); }
/** the best of a list by name; { hit } sure, { two } ask, {} nobody */
export function best(said, list, names = (p) => [p.name, ...(p.also || [])]) {
  const S = list.map((p) => [Math.min(...names(p).filter(Boolean).map((n) => far(said, n))), p]).filter((x) => x[0] <= 0.34).sort((a, b) => a[0] - b[0]);
  if (!S.length) return {}; if (S[0][0] <= 0.05 && (!S[1] || S[1][0] > 0.05)) return { hit: S[0][1] };
  if (S[0][0] <= 0.2 && (!S[1] || S[1][0] - S[0][0] >= 0.2)) return { hit: S[0][1], near: true }; return { two: S.slice(0, 2).map((x) => x[1]) };
}
export const chatId = (t) => { const m = /(?:discord(?:app)?\.com|-)\/channels\/@me\/(\d{15,22})(?!\d)/.exec(String(t || '')); return m ? m[1] : ''; };
export function createPeople(storage) {
  let L = []; try { const x = JSON.parse(storage.getItem(KEY) || '[]'); if (Array.isArray(x)) L = x.filter((p) => p && typeof p.name === 'string'); } catch (e) { /* fresh */ }
  const save = () => { try { storage.setItem(KEY, JSON.stringify(L.slice(0, 300))); } catch (e) { /* this visit only */ } };
  return {
    list: () => L.slice(), find: (said) => best(said, L),
    set(name, more) { const r = best(name, L); let p = r.hit && !r.near ? r.hit : null; if (!p) { p = { name: String(name).slice(0, 60) }; L.unshift(p); } for (const [k, v] of Object.entries(more || {})) if (v === '') delete p[k]; else if (v != null) p[k] = v; save(); return p; },
    also(p, name) { if (far(name, p.name) > 0.02 && !(p.also || []).includes(name)) { p.also = [...(p.also || []), String(name).slice(0, 60)].slice(-5); save(); } },
    drop(name) { const r = best(name, L); if (!r.hit) return false; L = L.filter((p) => p !== r.hit); save(); return true; },
  };
}
