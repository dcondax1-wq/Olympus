// THE PEOPLE BOOK: who is who, and where each one can be reached. It stays on this device (localStorage 'jarvis.calls') and goes to no AI.
//   const B = createBook({ storage, now })
//   B.find('D1 F P C three')  -> { sure: person } | { ask: [person, person] } | {}        sure = nobody else sounds like it
//   B.set('D1 FPC3', 'discord', { dm: '...' })   B.nick(person, 'Dee')   B.drop(person)   B.people()   B.last()   B.called(person, way, job)   B.opt(key, value)   B.wait(x)
// person = { id, name, nick: [], heard: [], main, ways: { discord: { dm, user, title }, phone: { num }, whatsapp: { num }, telegram: { user }, ... } }
const KEY = 'jarvis.calls';
const NUM = { zero: '0', one: '1', won: '1', two: '2', too: '2', three: '3', tree: '3', free: '3', four: '4', five: '5', six: '6', seven: '7', eight: '8', ate: '8', nine: '9', ten: '10', eleven: '11', twelve: '12', thirteen: '13', fourteen: '14', fifteen: '15', sixteen: '16', seventeen: '17', eighteen: '18', nineteen: '19' };
const TENS = { twenty: 2, thirty: 3, forty: 4, fifty: 5, sixty: 6, seventy: 7, eighty: 8, ninety: 9 }, MARK = /^(?:underscore|dash|hyphen|dot|point|space|hashtag|hash)$/;
const LETTER = { ay: 'a', bee: 'b', be: 'b', see: 'c', sea: 'c', cee: 'c', dee: 'd', ee: 'e', eff: 'f', ef: 'f', gee: 'g', aitch: 'h', eye: 'i', jay: 'j', kay: 'k', okay: 'ok', el: 'l', ell: 'l', em: 'm', en: 'n', oh: 'o', pee: 'p', pea: 'p', cue: 'q', queue: 'q', are: 'r', ar: 'r', ess: 's', tee: 't', tea: 't', you: 'u', vee: 'v', ex: 'x', why: 'y', wye: 'y', zee: 'z', zed: 'z', to: '2', for: '4' };
const LIKE = ['bcdegptvz3', 'fsx', 'mn', 'ahjk8', 'iy59', 'quw2', 'o0', 'il1'];          // what a microphone mixes up when letters are spelled out
const low = (s) => String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[’']s\b/g, 's').replace(/[’']/g, '');
/** the ways a name can be written down by ear: "D1 F P C three", "dee one FPC 3", "the one fpc3" -> d1fpc3 */
export function forms(name) {
  const W = low(name).replace(/\bdouble ?(?:you|u)\b/g, 'w').split(/[^\p{L}\p{N}]+/u).filter((w) => w && !MARK.test(w)), out = new Set([W.join('')]), num = [];
  for (let i = 0; i < W.length; i++) { const d = TENS[W[i]], n = NUM[W[i + 1]] || (/^[1-9]$/.test(W[i + 1] || '') ? W[i + 1] : ''); if (d && /^[1-9]$/.test(n)) { num.push(d + n); i++; } else num.push(d ? d + '0' : NUM[W[i]] || W[i]); }
  out.add(num.join('')); const say = num.map((w, i) => (w === 'the' && i === 0 && /^\d/.test(num[1] || '') ? 'd' : num.length > 1 && LETTER[w] || w)).join(''); out.add(say);
  for (const f of [...out]) { const t = f.replace(/\d/g, (c, i) => (/[a-z]/.test(f[i - 1] || '') && /[a-z]/.test(f[i + 1] || '') ? { 0: 'o', 1: 'i', 3: 'e', 4: 'a', 5: 's', 7: 't' }[c] || c : c)); out.add(t); } return [...out].filter(Boolean);
}
/** a new name the way it is written, out of what the microphone made of it: "D1 F P C three" -> "D1 FPC3" */
export function neat(name) {
  const W = String(name || '').trim().split(/\s+/), out = []; let run = ''; const one = (w, i) => (/^[a-z]$/i.test(w) ? w.toUpperCase() : /^\d$/.test(w) ? w : run && NUM[w.toLowerCase()] && (i === W.length - 1 || /^[a-z\d]$/i.test(W[i + 1])) ? NUM[w.toLowerCase()] : '');
  W.forEach((w, i) => { const c = one(w, i); if (c) run += c; else { if (run) out.push(run); run = ''; out.push(w); } }); if (run) out.push(run); return out.join(' ');
}
const cost = (a, b) => (a === b ? 0 : LIKE.some((g) => g.includes(a) && g.includes(b)) ? 0.35 : 1);
function far(a, b) { let p = Array.from({ length: b.length + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const r = [i]; for (let j = 1; j <= b.length; j++) r[j] = Math.min(p[j] + 1, r[j - 1] + 1, p[j - 1] + cost(a[i - 1], b[j - 1])); p = r; } return p[b.length]; }
/** 1 = the same by ear, 0 = nothing alike */
export function alike(said, name) {
  let best = 0; for (const a of forms(said)) for (const b of forms(name)) { if (a === b) return 1; const n = Math.max(a.length, b.length), s = n < 5 && far(a, b) > 0.5 ? 0 : 1 - far(a, b) / n; if (s > best) best = s; }
  const A = low(said).split(/[^\p{L}\p{N}]+/u).filter(Boolean), N = low(name).split(/[^\p{L}\p{N}]+/u).filter(Boolean); if (A.length < N.length && A.every((w) => w.length > 2 && N.includes(w))) best = Math.max(best, 0.9); return Math.min(best, 0.99);          // "nova" for "Nova Seven"
}
export function createBook({ storage, now = Date.now } = {}) {
  const ls = () => { if (storage) return storage; try { return localStorage; } catch (e) { return null; } }; let mem = null;
  const read = () => { try { const v = JSON.parse((ls() && ls().getItem(KEY)) || 'null'); if (v && v.v === 1 && Array.isArray(v.people)) return { set: {}, ...v, people: v.people.filter((p) => p && p.id && p.name) }; } catch (e) { /* unreadable: an empty book, and the old one is only written over by a new person */ } return mem || { v: 1, people: [], last: null, set: {}, wait: null }; };
  const save = (d) => { mem = d; try { if (ls()) ls().setItem(KEY, JSON.stringify(d)); return true; } catch (e) { return false; } };
  const names = (p) => [p.name, ...(p.nick || []), ...(p.heard || [])], clean = (s) => String(s || '').replace(/[\u0000-\u001f<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, 60);
  /** every one who sounds like it, best first */
  function near(said) { return read().people.map((p) => ({ p, s: Math.max(0, ...names(p).map((n) => alike(said, n))) })).filter((x) => x.s >= 0.55).sort((a, b) => b.s - a.s); }
  function find(said) { const L = near(clean(said)); if (!L.length) return {}; const [a, b] = L; if (a.s === 1 && !(b && b.s === 1)) return { sure: a.p, exact: true }; if (a.s >= 0.85 && a.s < 1 && (!b || a.s - b.s >= 0.12)) return { sure: a.p }; return { ask: L.slice(0, 2).map((x) => x.p), only: a.s < 0.7 }; }
  const same = (name) => read().people.find((p) => names(p).some((n) => low(clean(n)) === low(clean(name))));
  function set(name, way, d) {
    const D = read(), was = same(name), p = was ? D.people.find((x) => x.id === was.id) : { id: `p${now().toString(36)}${D.people.length}`, name: clean(name), nick: [], heard: [], ways: {} }; if (!p.name) return null; if (!was) D.people.push(p);
    if (way) { p.ways[way] = { ...(p.ways[way] || {}), ...d }; if (!p.main) p.main = way; } save(D); return p;
  }
  const edit = (id, fn) => { const D = read(), p = D.people.find((x) => x.id === (id.id || id)); if (!p) return null; fn(p, D); save(D); return p; };
  return {
    find, near, set, same, people: () => read().people, get: (id) => read().people.find((p) => p.id === id) || null, last: () => read().last || null,
    nick: (p, n) => edit(p, (x) => { n = clean(n); if (n && !names(x).some((y) => low(y) === low(n))) x.nick = [...(x.nick || []), n].slice(-8); }),
    heard: (p, n) => edit(p, (x) => { n = clean(n); if (n && !names(x).some((y) => low(y) === low(n))) x.heard = [...(x.heard || []), n].slice(-6); }),
    main: (p, way) => edit(p, (x) => { if (x.ways[way]) x.main = way; }), title: (p, t) => edit(p, (x) => { x.ways.discord = { ...(x.ways.discord || {}), title: clean(t) }; }),
    drop: (p) => { const D = read(); D.people = D.people.filter((x) => x.id !== (p.id || p)); if (D.last && D.last.id === (p.id || p)) D.last = null; save(D); },
    called: (p, way, job) => { const D = read(); D.last = { id: p.id || '', name: p.name, num: p.id ? '' : p.num || '', way, job, at: now() }; save(D); },
    opt: (k, v) => { const D = read(); if (v === undefined) return D.set[k]; D.set[k] = v; save(D); return v; },
    wait: (x) => { const D = read(); if (x === undefined) return D.wait && now() - D.wait.at < 900000 ? D.wait : null; D.wait = x ? { ...x, at: now() } : null; save(D); return D.wait; },
  };
}
