// 11 JARVIS memory: everything he holds about you on this phone, as a constellation and a list. Tap one to read it, put it right or remove
// it; the last removal can be undone. "You told him" and "he worked it out" are never mixed. Edits go into JARVIS's own two stores.
import { h, s, hub, phone, T, ago, n0, pl, src, sec, lead, chips, search, find, peek, ops, words } from './ops-kit.js';
const AK = 'jarvis.assistant.v1', MK = 'jarvis.memory.v1', arr = (x) => (Array.isArray(x) ? x : []);
const SECRET = /\b(password|passcode|pin code|api key|secret key|private key|seed phrase|recovery phrase|ssn|social security)\b|\b(gsk_|sk-|AIza|AQ\.|ghp_|github_pat_)[\w-]{6,}|\b(?:\d[ -]?){13,19}\b/i;
const TOPICS = [['people', 'People', /\b(mom|dad|brother|sister|friend|girlfriend|boyfriend|cousin|uncle|aunt|birthday|wife|son|daughter)\b/i], ['work', 'Work and money', /\b(client|agency|website|sell|invoice|job|work|shift|pay|owe|business|money|\$)\b/i], ['trading', 'Trading', /\b(trade|trading|nq|mffu|eval|payout|zlarior|atlas|futures|chart)\b/i], ['goals', 'Goals', /\b(goal|want to|plan to|by (january|february|march|april|may|june|july|august|september|october|november|december)|target|aim)\b/i], ['prefs', 'How you like things', /\b(prefer|like|love|hate|always|never|short|long|call me|don'?t)\b/i], ['other', 'Everything else', /./]];
export function items() {
  const a = phone(AK, {}) || {}, out = [], top = (t) => TOPICS.find((x) => x[2].test(t))[0];
  arr(a.facts).forEach((f, i) => f && f.text && out.push({ key: 'a:' + (f.id || i), store: AK, list: 'facts', id: f.id, i, text: f.text, t: f.u || f.t, how: f.how === 'heard' ? 'worked' : 'told', kind: 'fact', top: top(f.text) }));
  arr((phone(MK, {}) || {}).items).forEach((f, i) => f && f.text && out.push({ key: 'm:' + (f.id || i), store: MK, list: 'items', id: f.id, i, text: f.text, t: f.u || f.t, how: f.src === 'ai' ? 'worked' : 'told', kind: f.kind || 'fact', top: f.kind === 'pref' ? 'prefs' : top(f.text) }));
  arr(a.notes).forEach((f, i) => f && f.text && out.push({ key: 'n:' + (f.id || i), store: AK, list: 'notes', id: f.id, i, text: f.text, t: f.t, how: 'told', kind: 'note', top: top(f.text) }));
  return out;
}
// one write path: read the store fresh, find the very same row (id and words), change that row only, read it back
function change(it, text) {
  const d = phone(it.store, null); if (!d || !Array.isArray(d[it.list])) return { ok: false };
  const l = d[it.list], i = l.findIndex((f) => f && f.text === it.text && (it.id == null || f.id === it.id)); if (i < 0) return { ok: false };
  const was = JSON.parse(JSON.stringify(l[i])); if (text == null) l.splice(i, 1); else { l[i].text = text; if ('u' in l[i] || it.store === MK) l[i].u = Date.now(); if (Array.isArray(l[i].tags)) l[i].tags = words(text).slice(0, 8); }
  try { localStorage.setItem(it.store, JSON.stringify(d)); } catch (_) { return { ok: false }; }
  return { ok: JSON.stringify(phone(it.store, {})) === JSON.stringify(d), undo() { const n = phone(it.store, null); if (!n || !Array.isArray(n[it.list])) return false; const j = n[it.list].findIndex((f) => f && f.text === text && (it.id == null || f.id === it.id)); if (text != null && j >= 0) n[it.list][j] = was; else n[it.list].splice(Math.min(i, n[it.list].length), 0, was); localStorage.setItem(it.store, JSON.stringify(n)); return true; } };
}
function sky(list, pick) {
  const W = 360, H = 300, cx = W / 2, cy = H / 2, svg = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'ox-sky', role: 'img', 'aria-label': `${list.length} memories by topic` });
  const tp = TOPICS.map((t) => [t[0], t[1], list.filter((x) => x.top === t[0])]).filter((t) => t[2].length);
  tp.forEach(([id, name, l], ti) => { const ang = (ti / tp.length) * Math.PI * 2 - Math.PI / 2, hx = cx + Math.cos(ang) * 78, hy = cy + Math.sin(ang) * 66; svg.append(s('line', { x1: cx, y1: cy, x2: hx, y2: hy }));
    l.slice(0, 24).forEach((x, i) => { const a = ang + (l.length > 1 ? (i / (Math.min(24, l.length) - 1) - 0.5) * (Math.PI * 1.7) / tp.length : 0), r = 52 + (i % 3) * 13, px = hx + Math.cos(a) * r, py = hy + Math.sin(a) * r * 0.85; svg.append(s('line', { x1: hx, y1: hy, x2: px, y2: py })); const c = s('circle', { cx: px, cy: py, r: 4.5, class: x.how, tabindex: 0, role: 'button' }, s('title', {}, x.text)); c.addEventListener('click', () => pick(x)); c.addEventListener('keydown', (e) => { if (e.key === 'Enter') pick(x); }); svg.append(c); });
    svg.append(s('circle', { cx: hx, cy: hy, r: 8, class: 'hub' }), s('text', { x: hx, y: hy - 14, 'text-anchor': 'middle' }, name)); });
  svg.append(s('circle', { cx, cy, r: 13, class: 'you' }), s('text', { x: cx, y: cy + 28, 'text-anchor': 'middle' }, 'You')); return svg;
}
export default hub('jarvis-memory', 'JARVIS memory', 'jarvis', 'memory', async (el, ctx) => {
  const st = { q: '', how: 'all', open: null }, top = h('div'), box = h('div.ox-mem'), bar = h('div.ox-toast', { role: 'status', hidden: true });
  const toast = (t, undo) => { bar.hidden = false; bar.replaceChildren(h('span', t), undo ? h('button.ox-btn', { type: 'button', onclick: () => { undo(); bar.hidden = true; draw(); } }, 'Undo') : ''); };
  const card = (x) => {
    const ta = h('textarea', { rows: 3, maxlength: 400, 'aria-label': 'What JARVIS remembers' }); ta.value = x.text;
    const save = () => { const t = ta.value.replace(/[<>]/g, ' ').replace(/\s+/g, ' ').trim(); if (!t || t === x.text) { st.open = null; return draw(); } if (SECRET.test(t)) return toast('That looks like a password or key. He never keeps those.'); const r = change(x, t); st.open = null; toast(r.ok ? 'Corrected. He uses the new words from now on.' : 'It could not be saved. Nothing was changed.', r.ok ? r.undo : null); draw(); };
    return h('div.ox-memo', { data: { how: x.how } }, h('button', { type: 'button', 'aria-expanded': String(st.open === x.key), onclick: () => { st.open = st.open === x.key ? null : x.key; draw(); } }, h('span', x.text), h('small', `${x.how === 'told' ? 'You told him' : 'He worked it out'}, ${x.t ? ago(x.t) : 'no date'}`)),
      st.open === x.key ? h('div.ox-edit', ta, h('div', h('button.ox-btn.is-main', { type: 'button', onclick: save }, 'Save'), h('button.ox-btn.is-bad', { type: 'button', onclick: () => { const r = change(x, null); st.open = null; toast(r.ok ? 'Removed. He no longer knows this.' : 'It could not be removed. Nothing was changed.', r.ok ? r.undo : null); draw(); } }, 'Forget this'))) : null);
  };
  const draw = () => {
    const all = items(), told = all.filter((x) => x.how === 'told').length, l = find(all.filter((x) => st.how === 'all' || x.how === st.how), st.q, (x) => [x.text, '']);
    top.replaceChildren(lead(all.length ? `He holds ${pl(all.length, 'memory', 'memories')} of you` : 'He knows nothing about you yet', all.length ? `${told} you told him, ${all.length - told} he worked out himself.` : 'Say or type "remember that I train at 6 PM", or write it below. It stays on this phone.'),
      all.length ? sky(all, (x) => { st.open = x.key; st.q = ''; st.how = 'all'; draw(); const n = box.querySelector('.ox-edit'); if (n) n.scrollIntoView({ block: 'center' }); }) : '');
    box.replaceChildren(...TOPICS.map(([id, n]) => { const g = l.filter((x) => x.top === id); return g.length ? h('section', h('h3', n, h('small', String(g.length))), g.map(card)) : null; }).filter(Boolean)); if (!l.length && all.length) box.append(h('p.ox-none', 'Nothing matches.'));
    filt.hidden = !all.length;
  };
  const inp = h('input', { type: 'text', placeholder: 'Teach him something', 'aria-label': 'Teach JARVIS something', maxlength: 300 });
  const form = h('form.ox-form.is-row', { onsubmit: async (e) => { e.preventDefault(); const t = inp.value.trim(); if (!t) return; const m = (await import(new URL('../../../jarvis/memstore.js', import.meta.url).href)).createMemStore({}).remember(t); inp.value = ''; toast(m.ok ? (m.replaced ? 'He already knew that. Refreshed.' : 'Kept. You told him this.') : m.reason === 'secret' ? 'That looks like a password or key. He never keeps those.' : 'It could not be kept.'); draw(); } }, inp, h('button.ox-btn.is-main', 'Keep'));
  const filt = h('div', search('Search his memory', (v) => { st.q = v; draw(); }), chips([['all', 'All'], ['told', 'You told him'], ['worked', 'He worked it out']], 'all', (v) => { st.how = v; draw(); }));
  draw(); el.append(top, form, bar, filt, box, src('yours', 'JARVIS\'s own memory', Date.now(), 'It is not in any file of the site and is not sent to an AI company.'));
  const V = await ops('vault'), n = Object.values(V.counts).reduce((a, b) => a + b, 0); el.append(sec('What he can also look up', null, h('p.ox-p', `${n0(n)} studies, rules, decisions and guides, in the Knowledge vault. Those are facts about the work, not about you.`), h('button.ox-btn', { type: 'button', onclick: () => ctx.go && ctx.go('knowledge-vault') }, 'Open the vault'), src('recorded', 'research and docs', V.at)));
}, async (el) => { const a = items(), t = a.filter((x) => x.how === 'told').length; peek(el, 'jarvis', a.length ? pl(a.length, 'memory', 'memories') : 'Nothing kept yet', a.length ? `${t} from you, ${a.length - t} worked out` : 'Tell him something'); });
