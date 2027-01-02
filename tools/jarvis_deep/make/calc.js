/* Sums written as words ("price*units-fixed"), worked out without eval (APPMAKE, 2027-01-02). The same function runs here (so a saved page and a Word file show the right numbers) and, as
 * text, inside the closed frame (so the tables count when he changes a number). It stands alone: nothing outside of it may be used in it. Pure.
 *   calc(expr, get)   get(name) -> number; sum(prefix_) adds every name that begins so: get('prefix_*') -> [numbers] */
export function calc(expr, get) {
  const T = String(expr).match(/\d+(?:\.\d+)?|[A-Za-z_][\w]*\*?(?=\s*\))|[A-Za-z_]\w*|<=|>=|==|[-+*/%^(),<>]/g) || []; let i = 0, n = 0;
  const F = { min: Math.min, max: Math.max, ceil: Math.ceil, floor: Math.floor, abs: Math.abs, round: (x, d) => { const k = 10 ** (d || 0); return Math.round(x * k) / k; }, if: (c, a, b) => (c ? a : b), nearest: (x, k) => Math.round(x / k) * k };
  const atom = () => {
    if (++n > 4000) return 0; const t = T[i++]; if (t === undefined) return 0; if (t === '(') { const v = cmp(); if (T[i] === ')') i++; return v; } if (t === '-') return -pow(); if (t === '+') return pow(); if (/^\d/.test(t)) return +t;
    if (T[i] === '(' && /^[A-Za-z]/.test(t)) { i++; if (t === 'sum') { const p = T[i++]; if (T[i] === ')') i++; const L = get(String(p).replace(/\*$/, '') + '*'); return (Array.isArray(L) ? L : []).reduce((a, b) => a + (+b || 0), 0); } const A = []; while (i < T.length && T[i] !== ')') { A.push(cmp()); if (T[i] === ',') i++; else if (T[i] !== ')') i++; } i++; return F[t] ? F[t](...A) : 0; }
    if (/^[A-Za-z_]/.test(t)) { const v = +get(t); return Number.isFinite(v) ? v : 0; } return 0;
  };
  const pow = () => { const a = atom(); return T[i] === '^' ? (i++, a ** pow()) : a; }, mul = () => { let a = pow(); while (T[i] === '*' || T[i] === '/' || T[i] === '%') { const o = T[i++], b = pow(); a = o === '*' ? a * b : b === 0 ? 0 : o === '/' ? a / b : a % b; } return a; }, add = () => { let a = mul(); while (T[i] === '+' || T[i] === '-') a = T[i++] === '+' ? a + mul() : a - mul(); return a; };
  const cmp = () => { const a = add(), o = T[i]; if (!/^(?:<=?|>=?|==)$/.test(o || '')) return a; i++; const b = add(); return +(o === '<' ? a < b : o === '>' ? a > b : o === '<=' ? a <= b : o === '>=' ? a >= b : a === b); }; const v = cmp(); return Number.isFinite(v) ? v : 0;
}
/** a number as he reads it */
export function show(v, fmt, cur) {
  cur = cur || '$'; v = +(+v).toPrecision(14); const a = Math.abs(v), g = (x, d) => x.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }), s = v < 0 && a >= 0.005 ? '-' : '';
  if (fmt === 'money') return s + cur + g(a, a < 100 && Math.abs(a - Math.round(a)) > 0.004 ? 2 : 0); if (fmt === 'whole') return (Math.round(a) ? s : '') + cur + g(Math.round(a), 0); if (fmt === 'cents') return s + cur + g(a, 2); if (fmt === 'pct') return s + g(a * 100, a < 0.1 && a > 0 ? 1 : 0) + '%'; if (fmt === 'months') return v <= 0 || v > 600 ? 'not at these numbers' : a < 1.5 ? 'about a month' : a > 30 ? g(a / 12, 1) + ' years' : g(a, a < 10 && Math.abs(a - Math.round(a)) > 0.05 ? 1 : 0) + ' months'; if (fmt === 'units') return v <= 0 ? 'no number of sales is enough' : g(Math.ceil(a - 1e-9), 0); if (fmt === 'int') return s + g(Math.round(a), 0); return s + (a < 1e4 && Math.abs(a * 100 - Math.round(a * 100)) < 1e-6 ? a.toLocaleString('en-US', { maximumFractionDigits: 2 }) : g(a, Math.abs(a - Math.round(a)) < 0.004 ? 0 : a < 10 ? 1 : 0));
}
/** names -> values, with named sums on top (each may use the others). calc is handed in: the minifier gives it another name, and as text in the frame this must still find it */
export function book(values, defs, calc) {
  const busy = {}, get = (k) => { if (k.endsWith('*')) { const p = k.slice(0, -1); return Object.keys(values).filter((x) => x.startsWith(p)).map((x) => values[x]); } if (Object.prototype.hasOwnProperty.call(values, k)) return values[k]; if (!defs || !Object.prototype.hasOwnProperty.call(defs, k) || busy[k]) return 0; busy[k] = 1; const v = calc(defs[k], get); busy[k] = 0; return v; };
  return get;
}
