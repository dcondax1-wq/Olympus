// 10 JARVIS activity: his log book on this phone. What was asked in this visit, what he saved, bot news he told you, requests he sent.
// Honest about its edge: finished chats are not kept anywhere, so they cannot be shown.
import { h, hub, phone, T, ago, clock, dLong, dDay, plain, dayET, today, pl, n0, src, sec, lead, chips, search, find, peek, ops, range } from './ops-kit.js';
const arr = (x) => (Array.isArray(x) ? x : []);
const N = { asked: 'Asked', saved: 'Remembered', news: 'Bot news', sent: 'Sent for you', reminder: 'Reminders', brain: 'AI calls' };
export function log() {
  const out = [], put = (t, k, x, more, src) => { const m = T(t); if (m && x) out.push({ t: m, k, x: String(x), more, src }); };
  const a = phone('jarvis.assistant.v1', {}) || {};
  for (const f of arr(a.facts)) put(f.u || f.t, 'saved', f.text, f.how === 'heard' ? 'He worked this out from a chat' : 'You told him', 'JARVIS memory');
  for (const f of arr(a.notes)) put(f.t, 'saved', f.text, 'A note', 'JARVIS notes'); for (const f of arr(a.todos)) put(f.t, 'saved', f.text, f.done ? 'To-do, done' : 'To-do, open', 'JARVIS to-dos');
  for (const f of arr(a.reminders || a.rem)) put(f.t || f.at, 'reminder', f.text, f.fired || f.done ? 'He reminded you' : 'Still to come', 'JARVIS reminders');
  for (const f of arr((phone('jarvis.memory.v1', {}) || {}).items)) put(f.u || f.t, 'saved', f.text, { pref: 'A preference', note: 'A note' }[f.kind] || 'A fact', 'JARVIS memory');
  for (const f of arr(phone('jarvis.vault.learned', []))) put(f.t, 'saved', f.text, f.note ? 'Also in your notes' : null, 'Notes link');
  for (const e of arr(phone('jarvis.bots.log.v1', []))) put(e.t, 'news', e.text || e.title || e.x, null, 'Bot watch');
  for (const e of arr(phone('jarvis.req.log', []))) put(e.t, 'sent', 'A fix request to the build team', 'Only the time is kept, not the words', 'Fix requests');
  try { const c = JSON.parse(sessionStorage.getItem('jarvis.chat.v1') || '[]'); for (const m of arr(Array.isArray(c) ? c : c.turns || c.items || c.msgs)) if (m && (m.role === 'user' || m.q || m.me)) put(m.t || Date.now(), 'asked', m.q || m.text || m.content || m.me, m.a ? String(m.a).slice(0, 300) : null, 'This visit'); } catch (_) { /* no chat in this visit */ }
  const lim = (phone('jarvis.limits', {}) || {}).m || {}; for (const [k, v] of Object.entries(lim)) if (v && v.day && v.n) put(v.day, 'brain', `${pl(v.n, 'question')} to ${k.split('|')[0]}`, k.split('|')[1] || null, 'AI use');
  return out.sort((x, y) => y.t - x.t);
}
export default hub('jarvis-activity', 'JARVIS activity', 'jarvis', 'log', async (el, ctx) => {
  const all = log(), R = range(ctx), use = all.filter((e) => R.has(dayET(e.t))), J = await ops('jarvis'), st = { k: 'all', q: '' }, list = h('div.ox-tl');
  const newest = all[0];
  el.append(lead(newest ? `Last: ${newest.x.slice(0, 90)}` : 'His log book on this phone is empty', newest ? `${N[newest.k]}, ${ago(newest.t)}` : 'Ask him to remember something, set a reminder or add a to-do. It appears here at once.'));
  const draw = () => { const f = find(use.filter((e) => st.k === 'all' || e.k === st.k), st.q, (e) => [e.x, e.more || '']).sort((a, b) => b.t - a.t).slice(0, 200); let day = ''; list.replaceChildren();
    for (const e of f) { const d = dayET(e.t); if (d !== day) { day = d; list.append(h('h3', d === today() ? 'Today' : dLong(d))); } list.append(h('div.ox-say', { data: { k: e.k } }, h('time', clock(e.t)), h('p', e.x, h('small', [N[e.k], e.more, e.src].filter(Boolean).join('. '))))); }
    if (!f.length) list.append(h('p.ox-none', use.length ? 'Nothing matches.' : 'Nothing in this time range.')); };
  if (all.length) { el.append(search('Search his log', (v) => { st.q = v; draw(); }), chips([['all', 'All', use.length], ...Object.keys(N).map((k) => [k, N[k], use.filter((e) => e.k === k).length]).filter((x) => x[2])], 'all', (v) => { st.k = v; draw(); }), list); draw(); }
  el.append(src('live', 'this phone only', Date.now(), 'Nothing here is sent anywhere.'));
  el.append(sec('What is not kept', null, h('p.ox-p', 'A chat is forgotten when you close the app, on purpose. How long he took and which skill he used are not written down either, so this page cannot show them.')));
  const w = J.log.filter((x) => R.has(x.d)).slice(0, 8);
  el.append(sec('Work on JARVIS himself', null, h('div.ox-rows', (w.length ? w : J.log.slice(0, 8)).map((x) => h('p.ox-row', h('time', dDay(x.d)), h('span', plain(x.t, 110))))), src('recorded', 'the repository\'s history', J.at)));
}, async (el) => { const a = log(), t = a.filter((e) => dayET(e.t) === today()).length; peek(el, 'jarvis', a.length ? `${pl(t, 'entry', 'entries')} today` : 'Log is empty', a[0] ? a[0].x.slice(0, 80) : 'On this phone'); }, true);
