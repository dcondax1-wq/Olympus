/* THE BIGGER ANSWERS, EACH WITH A SCREEN OF ITS OWN (core/tools_big.py, core/tools_journey.py). jarvis-views.js loads this when one of them is asked for.
 *   queue(r)    everything that waits for his decision: exactly what, where to, from where, what it costs; yes, no, or yes to a few like it
 *   road(r)     one client from the first word to the money: the stages lit as they happened, the cash that came, what it cost
 *   bench(r)    trading ideas on the same days: before and after costs on one scale, the verdict and its reason
 *   desk(r)     the papers of a project: who wrote which part last; a part goes back to its writer with his words
 *   judge(r)    his own criteria against a paper: met with the line that shows it, not met, disputed; claims without proof apart
 *   visit(r)    a made-up customer on a finished page, picture by picture
 *   money(r)    one currency in another · word(r)   an English word
 * Motion: transform and opacity. Tests: tests/catalog/test_big.cjs */
const usd = (c) => `${c < 0 ? '-' : ''}$${Math.abs(c).toLocaleString('en-US', { minimumFractionDigits: c % 1 ? 2 : 0, maximumFractionDigits: 2 })}`, WHO = { owner: 'you', jarvis: 'JARVIS', friday: 'FRIDAY', edith: 'EDITH' }, base = (p) => String(p).split(/[\\/]/).pop();
const ask = (q) => { if (window.JPAGE) window.JPAGE.show(q, null, false); };          // the next question, as if he had typed it
const facts = (K, L) => { const d = K.el('dl', 'vb-f'); L.filter(([, v]) => v).forEach(([k, v]) => { const x = K.el('div'); x.append(K.el('dt', '', k), K.el('dd', '', v)); d.append(x); }); return d; };

export function queue(r, C, K) {
  if (!(r.approvals || []).length && !(r.questions || []).length) return null; const v = K.pane(''), again = async () => { const n = await C.OS.run('decide_queue', {}); if (n.ok === false) return; const q = queue(n, C, K) || K.pane('', K.el('p', '', n.say)); q.className = v.className; v.replaceWith(q); };
  (r.approvals || []).forEach((a) => {
    const c = K.el('article', 'vb-q'), go = (yes) => async () => { const x = await C.OS.post('approve', { id: a.id, yes }); if (x.ok !== false) setTimeout(again, 900); return x.ok === false ? x : { ok: true, say: x.say || (yes ? 'Yes. It goes on.' : 'No. It stays undone.') }; };
    c.append(K.el('h3', '', a.do)); if (a.text) c.append(K.el('p', 'vb-x', a.text)); c.append(facts(K, [['To', a.to], ['From', a.account], ['Cost', a.cost], ['Files', a.files.map((f) => base(f.path)).join(', ')], ['For', a.for]]), K.el('p', 'sm', 'Your yes is for exactly this. If anything in it changes, I ask again.'));
    const y = K.act('Yes', go(true), 'pri'); y.dataset.yes = '1'; c.append(K.row(y, K.act('No', go(false)), a.like && K.act('Yes, and 2 more like it tonight', async () => { const x = await C.OS.run('approve_like', { most: '2', until: 'tonight', id: a.id }); if (x.ok !== false) setTimeout(again, 1600); return x; }))); v.append(c);
  });
  (r.questions || []).forEach((q) => { const c = K.el('article', 'vb-q'); c.append(K.el('h3', '', q.ask), K.el('p', 'sm', `For ${q.for}`)); if (q.choices.length) c.append(K.row(...q.choices.slice(0, 5).map((x) => K.act(x.title, async () => { const a = await C.OS.run('mission_answer', { mission: q.id, step: q.step, pick: x.id }); if (a.ok !== false) setTimeout(again, 900); return a; })))); v.append(c); });
  return v;
}

export function road(r, C, K) {
  const v = K.pane(''), S = r.stages || [], last = S.map((s) => !!s.id).lastIndexOf(true), o = K.el('ol', 'vb-r'); o.setAttribute('aria-label', 'From the first word to the money');
  S.forEach((s, i) => { const li = K.el('li'), t = K.el('div'); li.dataset.on = s.id ? '1' : i < last ? 'gap' : ''; t.append(K.el('small', '', s.id ? K.dayOf(s.day) : i < last ? 'nothing on record' : 'not yet')); if (s.id) t.append(K.opener({ id: s.id, kind: s.stage, title: s.stage[0].toUpperCase() + s.stage.slice(1) })); else t.append(K.el('b', '', s.stage[0].toUpperCase() + s.stage.slice(1))); li.append(K.el('i'), t); o.append(li); });
  const c = K.el('div', 'vb-n'); c.append(K.el('small', '', 'Cash that really came'), K.el('b', '', usd(r.cash / 100))); const all = Math.max(r.billed, r.cash, 1), bar = K.el('div', 'vb-b'); bar.setAttribute('role', 'img'); bar.setAttribute('aria-label', `${usd(r.cash / 100)} of ${usd(r.billed / 100)} came`);
  const seg = (k, n) => { if (n > 0) { const i = K.el('i'); i.dataset.k = k; i.style.width = `${n / all * 100}%`; bar.append(i); } }; seg('in', r.cash); seg('back', r.back); seg('open', r.open); v.append(o, c, bar);
  v.append(facts(K, [['Still open', usd(r.open / 100)], ['Given back', r.back ? usd(r.back / 100) : ''], ['It cost', usd(r.cost / 100)], ['Left of the cash', usd((r.cash - r.cost) / 100)]]));
  if (r.maybe) { const m = K.el('p', 'vb-m', `Only hoped for, not in any number above: ${usd(r.maybe / 100)} in invoices that are not sent`); v.append(m); }
  if ((r.cancelled || []).length) v.append(K.el('p', 'sm', `Cancelled, not counted: ${r.cancelled.map((x) => `${x.title} ${usd(x.cents / 100)}`).join(', ')}`));
  if ((r.work || []).length) { const u = K.el('ul', 'v-hits'); r.work.slice(0, 8).forEach((t) => { const li = K.el('li'); li.append(K.opener({ ...t, kind: 'task' }), K.el('small', '', t.due ? `due ${K.dayOf(t.due)}` : 'no date')); u.append(li); }); v.append(K.el('p', 'k', 'Work left'), u); }
  return v;
}

export function bench(r, C, K) {
  const R = Object.entries(r.rows || {}); if (!R.length) return null; const v = K.pane(''), X = R.flatMap(([, x]) => [x.gross, x.net, 0]), lo = Math.min(...X), hi = Math.max(...X), at = (n) => `${(n - lo) / (hi - lo || 1) * 100}%`, g = K.el('div', 'vb-c');
  R.forEach(([n, x]) => {
    const V = (r.verdicts || {})[n], d = K.el('div', 'vb-l'), t = K.el('div', 'tr'), l = K.el('i', 'ln'), a = K.el('i', 'a'), b = K.el('i', 'b'), z = K.el('i', 'z'), p = Math.min(x.gross, x.net); z.style.left = at(0); l.style.left = at(p); l.style.width = `${Math.abs(x.gross - x.net) / (hi - lo || 1) * 100}%`; a.style.left = at(x.gross); b.style.left = at(x.net); if (x.net < 0) b.dataset.bad = '1';
    t.append(z, l, a, b); t.setAttribute('role', 'img'); t.setAttribute('aria-label', `${n}: ${usd(x.gross)} before costs, ${usd(x.net)} after`); const h = K.el('div', 'hd'); h.append(K.el('b', '', n)); const s = K.el('span', 'vb-v', !V ? 'what we run' : V.ok ? 'worth a longer look' : V.ok === false ? 'rejected' : 'not decided'); s.dataset.ok = !V ? '' : V.ok === null ? '?' : V.ok ? '1' : '0'; h.append(s);
    d.append(h, t, facts(K, [['Before costs', usd(x.gross)], ['After costs', usd(x.net)], ['Deepest fall', usd(-x.down)], ['On later days', usd(x.later)], ['Trades', String(x.trades)]])); if (V) d.append(K.el('p', '', V.why[0].toUpperCase() + V.why.slice(1) + '.')); g.append(d);
  });
  v.append(g, K.el('p', 'sm', `The same days and ${usd(r.cost)} a contract for all. No limit and no account was touched.`)); return v;
}

export function desk(r, C, K) {
  const v = K.pane('');
  (r.papers || []).forEach((p) => {
    const a = K.el('article', 'vb-p'), h = K.el('div', 'hd'); h.append(K.opener({ id: p.id, kind: 'doc', title: p.title }), K.el('small', '', `version ${p.rev}`)); a.append(h); const u = K.el('ul');
    p.parts.forEach((x) => { const back = (r.back || []).find((b) => b.doc === p.id && b.part === x.part), li = K.el('li'), w = K.el('span', 'vb-w', WHO[x.by] || x.by); w.dataset.by = x.by; li.append(w, K.el('b', '', x.head || x.part), K.el('small', '', K.when(x.at)));
      if (back) li.append(K.el('p', 'vb-k', `Sent back: ${back.text}`)); else { const b = K.btn('Send back', () => { b.hidden = true; const f = K.el('form', 'vb-s'), i = K.el('input'); i.placeholder = 'What should change?'; i.setAttribute('aria-label', `What should change in ${x.head || x.part}?`); i.maxLength = 400; const go = K.act('Send', async () => { if (!i.value.trim()) { i.focus(); return { ok: false, say: 'Write what should change first.' }; } const q = await C.OS.run('change_back', { what: x.head || p.title, text: i.value.trim() }); if (q.ok !== false) f.replaceWith(K.el('p', 'vb-k', `Sent back: ${i.value.trim()}`)); return q; }, 'pri'); f.addEventListener('submit', (e) => { e.preventDefault(); go.click(); }); f.append(i, go); li.append(f); i.focus(); }, 'v-go'); li.append(b); }
      u.append(li); }); a.append(u); v.append(a);
  });
  if ((r.blocked || []).length) { v.append(K.el('p', 'k', 'Blocked')); const u = K.el('ul', 'v-hits'); r.blocked.forEach((b) => { const li = K.el('li'); li.dataset.hard = '1'; li.append(K.el('b', '', b.what), K.el('small', '', b.why)); u.append(li); }); v.append(u); }
  return v.childElementCount ? v : null;
}

export function judge(r, C, K) {
  if (!(r.criteria || []).length || typeof r.criteria[0] !== 'object') return null; const v = K.pane(''), u = K.el('ul', 'vb-j');
  r.criteria.forEach((g) => { const li = K.el('li'); li.dataset.st = g.state; const t = K.el('div'); t.append(K.el('b', '', g.criterion), K.el('small', '', g.state)); if (g.line) t.append(K.el('blockquote', '', g.line)); if (g.said) t.append(K.el('p', '', `GPT: ${g.said.replace(/^C\d+[.:]? ?/, '')}`)); li.append(K.el('i'), t); u.append(li); }); v.append(u);
  const list = (name, L, f) => { if (!L.length) return; v.append(K.el('p', 'k', name)); const o = K.el('ul', 'v-hits'); L.forEach((x) => { const li = K.el('li'); li.append(...f(x)); o.append(li); }); v.append(o); }; const w = (x) => x.what.replace(/^C\d+[.:]? ?/, '');
  list('Holds against your papers', r.verified || [], (x) => [K.el('b', '', w(x)), x.fix && K.el('small', '', x.fix)].filter(Boolean)); list('Set aside', r.rejected || [], (x) => [K.el('b', '', w(x)), K.el('small', '', x.why)]); return v;
}

export function visit(r, C, K) {
  const S = r.steps || []; if (!S.length) return null; const NAME = { land: 'The page opens', service: 'The service is found', form: 'The form is filled in', send: 'The answer after sending', inbox: 'In the inbox', task: 'The follow-up task' }, v = K.pane(''), o = K.el('ol', 'vb-t'); o.tabIndex = 0; o.setAttribute('aria-label', 'The visit, step by step');
  S.forEach((x, i) => { const li = K.el('li'); li.dataset.ok = x.ok ? '1' : '0'; if (x.shot) { const im = K.el('img'); im.alt = `${NAME[x.k]}: what the customer saw`; im.decoding = 'async'; im.src = `/api/picture?id=${encodeURIComponent(x.shot)}&full=1`; im.addEventListener('error', () => im.remove()); li.append(im); } const h = K.el('div'); h.append(K.el('i'), K.el('b', '', `${i + 1}. ${NAME[x.k]}`)); li.append(h, K.el('p', '', x.t)); if (x.id) li.append(K.opener({ id: x.id, kind: x.k === 'inbox' ? 'inquiry' : 'task', title: 'Open it' })); o.append(li); });
  v.append(o); const bad = o.querySelector('[data-ok="0"]'); if (bad) requestAnimationFrame(() => { o.scrollLeft = bad.offsetLeft - o.offsetLeft - 12; }); if (r.site) v.append(K.row(K.act('Send the customer again', async () => { const n = await C.OS.run('site_visit', { site: r.site, want: r.want || '' }); if (n.ok === false) return n; const q = visit(n, C, K); q.className = v.className; q.append(K.el('p', 'v-say', n.say)); v.replaceWith(q); return null; }, 'pri'))); return v;
}

/* core/tools_world.py: money(r) = what it is in the other currency, and the other way round; word(r) = one English word, its meanings, other words to tap */
export function money(r, C, K) {
  const v = K.pane(''), n = K.el('div', 'vb-n'), [a, b] = r.say.replace(/\.$/, '').split(' is '); n.append(K.el('small', '', a), K.el('b', '', b)); v.append(n, facts(K, [[`One ${r.a}`, `${r.rate.toLocaleString('en-US', { maximumFractionDigits: 4 })} ${r.b}`], ['The rate is from', K.dayOf(r.date)]]), K.row(K.btn('The other way round', () => ask(`convert ${r.result} ${r.b} to ${r.a}`)))); return v;
}
export function word(r, C, K) {
  const v = K.pane(''), h = K.el('h3', '', r.word), o = K.el('ol', 'vb-w'); if (r.how) h.append(K.el('small', '', ` ${r.how}`)); r.meanings.forEach((m) => { const li = K.el('li'); li.append(K.el('small', '', m.kind), K.el('p', '', m.text)); if (m.example) li.append(K.el('p', 'vb-x', m.example)); o.append(li); });
  v.append(h, o); if (r.synonyms.length) v.append(K.row(...r.synonyms.slice(0, 6).map((s) => K.btn(s, () => ask(`define ${s}`))))); return v;
}
/** the day in the world: topic, the line, and the paper to open */
export function news(r, C, K) {
  const v = K.pane(''), u = K.el('ul', 'vb-w'); r.news.forEach((x) => { const li = K.el('li'), a = K.el('a', 'v-lk', x.paper || 'Open'); if (/^https?:/.test(x.url)) { a.href = x.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; } li.append(K.el('small', '', x.topic), K.el('p', '', x.text), a); u.append(li); }); v.append(u); return v;
}
