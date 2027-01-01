// THE LITTLE SUMS OF A CALCULATOR PANEL (MAKE, 2027-01-01): "bill * tip / 100" is read sign by sign and worked out here; nothing is ever handed to eval or Function.
//   run('bill * (1 + tip / 100)', { bill: 80, tip: 20 }) -> 96        anything it cannot read, or a result that is no number -> null
// + - * / ^ ( ) and brackets as on paper; ^ goes from the right (2^3^2 = 512) and before a minus in front (-2^2 = -4); 20% = 0.2; 1,000 = 1000; min max round(x, places) abs sqrt floor ceil pi.
// Tests: node tests/test_p0101_make_feeds.mjs
const LONG = 400, DEEP = 40, WORK = 400;
const places = (x, n) => { if (!Number.isInteger(n) || n < 0 || n > 10) return NaN; const k = 10 ** n, s = x < 0 ? -1 : 1; return s * Math.round(Math.abs(x) * k * (1 + Number.EPSILON)) / k; };          // half goes up, as he was taught: 1.005 -> 1.01
const DO = { min: [1, 20, (...a) => Math.min(...a)], max: [1, 20, (...a) => Math.max(...a)], round: [1, 2, (x, n = 0) => places(x, n)], abs: [1, 1, Math.abs], sqrt: [1, 1, Math.sqrt], floor: [1, 1, Math.floor], ceil: [1, 1, Math.ceil] };
const SIGN = { '\u00d7': '*', '\u00b7': '*', '\u00f7': '/', '\u2212': '-', '[': '(', ']': ')' };

/** the formula as signs: numbers, names, and + - * / ^ ( ) % , ; null = something in it is not ours */
function cut(s) {
  const T = [], re = /\s*(?:(\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![\d,])|\d+(?:\.\d*)?(?:e[+-]?\d{1,3}(?![\w.]))?|\.\d+)|([a-z_]\w*)|([-+*/^()%,\u00d7\u00b7\u00f7\u2212[\]]))/iy; let i = 0, open = 0, call = [];
  while (i < s.length) {
    if (!s.slice(i).trim()) break; re.lastIndex = i; let m = re.exec(s); if (!m) return null;
    if (m[1] && m[1].includes(',') && call.some(Boolean)) { re.lastIndex = i; m = /\s*(\d+)/y.exec(s.slice(i)); if (!m) return null; T.push({ n: +m[1] }); i += m[0].length; continue; }          // inside max(1,200) a comma stands between two numbers
    i = re.lastIndex; if (m[1]) T.push({ n: +m[1].replace(/,/g, '') }); else if (m[2]) T.push({ w: m[2].toLowerCase() });
    else { const c = SIGN[m[3]] || m[3]; if (c === '(') { const w = T[T.length - 1]; call.push(!!(w && w.w && Object.hasOwn(DO, w.w))); open++; } if (c === ')') { call.pop(); if (--open < 0) return null; } T.push({ c }); }
    if (T.length > WORK) return null;
  }
  return open ? null : T;
}

export function run(formula, vars) {
  const s = typeof formula === 'string' ? formula.trim() : ''; if (!s || s.length > LONG) return null; const T = cut(s); if (!T || !T.length) return null;
  const V = vars && typeof vars === 'object' ? vars : {}; let i = 0, deep = 0; const at = (c) => i < T.length && T[i].c === c, take = (c) => at(c) && !!++i, no = () => { throw 0; };
  const inside = (f) => { if (++deep > DEEP) no(); const v = f(); deep--; return v; };
  function one() {
    const t = T[i++]; if (!t) no(); if ('n' in t) return t.n; if (t.c === '(') { const v = inside(sum); if (!take(')')) no(); return v; } if (!t.w) no();
    if (Object.hasOwn(DO, t.w) && at('(')) { const [lo, hi, f] = DO[t.w], a = []; i++; if (!at(')')) do a.push(inside(sum)); while (take(',')); if (!take(')') || a.length < lo || a.length > hi) no(); return f(...a); }
    if (t.w === 'pi' && !Object.hasOwn(V, 'pi')) return Math.PI; if (!Object.hasOwn(V, t.w)) no(); const v = typeof V[t.w] === 'number' ? V[t.w] : no(); return Number.isFinite(v) ? v : no();
  }
  const starts = () => i < T.length && ('n' in T[i] || 'w' in T[i] || T[i].c === '(');
  function post() { let v = one(); while (at('%')) { i++; if (starts()) no(); v /= 100; } return v; }
  function power() { const v = post(); return take('^') ? v ** inside(sign) : v; }
  function sign() { let k = 1; while (at('-') || at('+')) if (T[i++].c === '-') k = -k; const v = power(); return k < 0 ? -v : v; }
  function part() { let v = sign(); for (;;) { if (take('*')) v *= sign(); else if (take('/')) { const d = sign(); if (d === 0) no(); v /= d; } else return v; } }
  function sum() { let v = part(); for (;;) { if (take('+')) v += part(); else if (take('-')) v -= part(); else return v; } }
  try { const v = sum(); return i === T.length && Number.isFinite(v) ? (v === 0 ? 0 : v) : null; } catch (e) { return null; }
}
