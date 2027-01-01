/* A name as he said it against a list of names (apps): typing slips and two words for one are fine, two that are close are not guessed. People are CALLS' book (jarvis/calls/book.js). */
const flat = (s) => String(s || '').toLowerCase().normalize('NFKD').replace(/[^\p{L}\p{N}]+/gu, '');
function apart(a, b) { const n = b.length; let p = Array.from({ length: n + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const q = [i]; for (let j = 1; j <= n; j++) q[j] = Math.min(q[j - 1] + 1, p[j] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); p = q; } return p[n]; }
/** { hit } when one is clearly meant, else {} */
export function best(said, list) {
  const a = flat(said), S = list.map((p) => { const b = flat(p.name); return [a && b ? apart(a, b) / Math.max(a.length, b.length) : 1, p]; }).sort((x, y) => x[0] - y[0]);
  return S.length && S[0][0] <= 0.2 && (!S[1] || S[1][0] - S[0][0] >= 0.15) ? { hit: S[0][1] } : {};
}
