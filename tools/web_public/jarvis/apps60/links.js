// FROM WHAT HE WANTS TO THE DOOR (team PHONE, 2027-01-01). Pure, runs in node: no page, no storage.
//   door(app, want, { places }) -> { id, name, app?, web?, first, label, line, say, limit?, private?, ask? }
//     app / web   the maker's own address with his words in it (apps60/PHONE.md says where each form is proven)          first: 'web' = the https link opens the app by itself
//     ask         one thing is missing ("home" without an address): nothing is opened
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s), one = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 280);
/** only these may ever leave as an app's address. javascript:, data:, file: and the rest never */
export const SAFE = (h) => typeof h === 'string' && h.length < 2000 && !/[\s<>"]/.test(h) && /^[a-z][a-z0-9+.-]{1,40}:/i.test(h) && !/^(?:javascript|data|vbscript|file|blob|about|view-source|http|ninjatrader|itms-services|intent|prefs|app-prefs-root)[:.]/i.test(h);
const fit = (q, how) => { const s = one(q); if (how === 'handle') return encodeURIComponent(s.replace(/^@/, '').replace(/\s+/g, '')); const e = encodeURIComponent(how === 'dash' ? s.replace(/\s+/g, '-') : s); return how === 'plus' ? e.replace(/%20/g, '+') : e; };
export function fill(t, q, how, mode) { if (!t) return ''; const h = t.replace(/\{q\}/g, () => fit(q, how)).replace(/\{mode\}/g, () => mode || ''); return SAFE(h) ? h : ''; }
/** the maker's own association file covers this path: the https link opens the app, and iOS asks nothing */
const proven = (a, act) => (a.proof || []).some((p) => p.how === 'aasa' && new RegExp(`\\b${act === 'place' ? 'places?' : act}\\b`).test(p.for || ''));
const HOME = /^(?:my )?(home|work|office|gym|school)$/;
/** the words on his screen: what stands open, and the one thing that stays his tap */
function words(a, w, q) {
  const n = a.name, on = `on ${n}`, Q = cap(q);
  switch (w.act) {
    case 'search': return [`${n}: ${q}.`, `${Q}, ${on}.`]; case 'play': return [`${Q}, ${on}.`, `${Q}, ${on}.`]; case 'near': return [`${Q} near you, in ${n}.`, `${Q} near you.`];
    case 'route': return [`The way ${/^home$/.test(q) ? 'home' : 'to ' + q}, in ${n}${w.mode ? { walk: ', on foot', drive: ', by car', transit: ', by transit', bike: ', by bike' }[w.mode] : ''}.`, `The way ${/^home$/.test(q) ? 'home' : 'to ' + q}.`];
    case 'ride': return [q ? `${n}, ${/^home$/.test(q) ? 'home' : 'to ' + q}. You look at the price and confirm.` : `${n}. You pick the place and confirm.`, q ? `${n}, ${/^home$/.test(q) ? 'home' : 'to ' + q}. You confirm.` : `${n}.`];
    case 'compose': return [q ? (a.kind === 'ai' ? `For ${n}: "${q}"` : `Written for ${n}, not posted: "${q}"`) : `A new one in ${n}. Nothing is posted until you press it.`, a.kind === 'ai' ? `Your question is in ${n}.` : `It is written. You press post.`];
    case 'profile': return [`${Q} ${on}.`, `${Q}, ${on}.`]; case 'new': return [`A new one in ${n}.`, `A new one in ${n}.`]; case 'place': return [`${cap(w.place || q)}, in ${n}.`, `${cap(w.place || q)}.`]; default: return [`${n}.`, `${n}.`];
  }
}
export function door(a, w, ctx) {
  const C = ctx || {}, P = C.places || {}; let act = w.act, q = one(w.q), v = null, priv = false, limit = '', real = q, fell = '';
  if (act === 'place') v = (a.places || []).find((p) => p.name === w.place) || null; else if (act === 'open') v = a.open; else v = a[act] || null;
  // the closest thing this app really takes from a link, said honestly
  let said = act; if (!v && /^(?:play|near|profile)$/.test(act) && a.search) { v = a.search; if (act === 'near') real = `${q} near me`; said = act === 'play' ? 'play' : 'search'; act = 'search'; } else if (!v && act === 'search' && a.play) { v = a.play; said = act = 'play'; } else if (!v && act === 'new' && a.compose) { v = a.compose; said = act = 'compose'; }
  if (!v) { v = a.open; if (act !== 'open') fell = act; act = 'open'; } if (!v) return null;
  if (/^(?:route|ride)$/.test(act) && q) { const m = HOME.exec(q.toLowerCase()); if (m) { const k = m[1] === 'office' ? 'work' : m[1], at = P[k]; const fav = (a.places || []).find((p) => p.name.toLowerCase() === k); if (at) { real = at; priv = true; } else if (fav) v = fav; else if (/^(?:home|work|school)$/.test(k)) return { id: a.id, name: a.name, ask: k }; } }
  if (act === 'compose' && !q && !/\{q\}/.test(v.app || v.web || '')) q = '';
  const M = v.modes || {}, mode = w.mode ? M[w.mode] : M.drive, modeA = (v.modesApp || M)[w.mode || 'drive'], A = (v.q_empty && !q) ? v.q_empty : v;
  const app = fill(A.app, real, v.q, modeA || mode), web = fill(A.web, real, v.q, mode); if (!app && !web) return v.shortcut ? { id: a.id, name: a.name, shortcut: v.shortcut } : null;
  const x = words(a, { ...w, act: fell ? 'open' : said }, q); if (fell) { limit = fell === 'compose' ? `${a.name} takes no words from a link, so you type them there.` : fell === 'place' ? `There is no link to that screen, so you tap ${q ? `"${q}"` : 'it'} there.` : fell === 'new' ? `You tap the button for a new one there.` : fell === 'ride' ? `${a.name} takes no address from a link, so you type ${q ? `"${q}"` : 'it'} there.` : `${a.name} takes no ${fell === 'play' ? 'title' : 'search'} from a link, so you type ${q ? `"${q}"` : 'it'} there.`; x[0] = `${a.name}. ${limit}`; x[1] = `${a.name}. You ${/^(?:place|new)$/.test(fell) ? 'tap' : 'type'} it there.`; }
  return { id: a.id, name: a.name, act, app, web, first: !app ? 'web' : !web ? 'app' : proven(a, act) ? 'web' : v.first || a.first || 'web', label: `Open ${a.name}`, line: x[0], say: x[1], limit: limit || (/^(?:play|compose|ride)$/.test(said) && a.tap) || (said === 'play' && a.kind === 'music' ? 'You press play.' : ''), fell: !!fell, real, private: priv, copy: fell && q ? (priv ? real : q) : '' };
}
/** the sentence when he asks for home and no address is there yet */
export const askPlace = (k) => `Where is ${{ home: 'home', work: 'work', school: 'school' }[k] || k}? Say "${k} is" and the address, once. It stays on this phone.`;
