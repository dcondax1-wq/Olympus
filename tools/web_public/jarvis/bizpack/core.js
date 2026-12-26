// JARVIS AGENCY BRAIN, the small shared parts (12-26). No DOM, no network of its own: get(path) is handed in. Plain ES2020 (Safari 16+), no lookbehind.
export const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
export const obj = (x) => (isObj(x) ? x : {});
export const arr = (x) => (Array.isArray(x) ? x : []);
export const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
export const str = (x, n) => String(x == null ? '' : x).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/[\u2019\u2018]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/\s+/g, ' ').trim().slice(0, n || 600);
export const usd = (v) => (num(v) == null ? '$?' : (v < 0 ? '-$' : '$') + String(Math.abs(Math.round(v))).replace(/\B(?=(\d{3})+(?!\d))/g, ','));
/** ' plain words ' with a space on both sides: "What's my price?" -> ' whats my price ' */
export const usd2 = (v) => (num(v) == null ? '$?' : Number.isInteger(v) ? usd(v) : `${usd(Math.trunc(v))}${(Math.round((Math.abs(v) % 1) * 100) / 100).toFixed(2).slice(1)}`);
export const N = (q) => ' ' + String(q || '').toLowerCase().replace(/[\u2019\u2018']/g, '').replace(/[^a-z0-9$%.,&/-]+/g, ' ').replace(/[.,]+(\s|$)/g, ' ').replace(/(\d),(\d)/g, '$1$2').replace(/\s+/g, ' ').trim() + ' ';
export const count = (t) => (String(t || '').match(/[a-z0-9$][\w'$.,-]*/gi) || []).length;
export const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
export const plural = (n, w, p) => `${n} ${n === 1 ? w : p || w + 's'}`;
export const list = (a) => (a.length < 2 ? a.join('') : a.length === 2 ? a.join(' and ') : `${a.slice(0, -1).join(', ')} and ${a[a.length - 1]}`);
export const day = (ymd) => { const d = new Date(`${String(ymd || '').slice(0, 10)}T12:00:00Z`); return isNaN(d) ? '' : d.toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric' }); };
export const readLS = (storage, key) => { try { return JSON.parse((storage || localStorage).getItem(key) || 'null'); } catch (_) { return null; } };
export const writeLS = (storage, key, v) => { try { (storage || localStorage).setItem(key, JSON.stringify(v)); return true; } catch (_) { return false; } };
/** The site's own files, read once per page; a file that failed is asked again next time. */
export function reader(get) {
  const kept = {};
  return (path) => (kept[path] = kept[path] || Promise.resolve().then(() => get(path)).catch(() => null).then((j) => { if (!j) delete kept[path]; return j || null; }));
}
export const FILES = { calls: 'jarvis/bizpack/calllist.json', offers: 'agency/offers/offers.json', price: 'agency/portal/price.json', rules: 'agency/callrules.json' };
