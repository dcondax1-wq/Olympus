/* THE CARD FOR THE CALL HE IS ON (X18; core/tools_call.py). What to ask, the last offer, free times, their papers; a line to write down what they say; at the end the recap and the work, made only after his yes.
 * Nothing is recorded: the note is what he writes. jarvis-views.js loads this for call_start, call_line and call_end. */
const nice = (d) => new Date(d.slice(0, 10) + 'T12:00').toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' });
export async function card(r, C, K) {
  if (!r.card) { if (!r.call) return null; if (r.did === 'call_line') { const x = await C.OS.run('call_start', {}); return x.ok !== false && x.card ? card(x, C, K) : null; } return over(r, C, K); }
  const { el, act, pane, row, opener } = K, k = r.card, v = pane('');
  const part = (name, L) => { if (!L.length) return; const u = el('ul', 'v-cl v-call'); L.forEach((x) => u.append(el('li', '', x))); v.append(el('p', 'k', name), u); };
  part('Ask', k.ask);
  const notes = el('ul', 'v-cl v-call'), field = el('textarea'), draw = (L) => notes.replaceChildren(...L.map((t) => el('li', '', t))); field.rows = 2; field.maxLength = 2000; field.placeholder = 'What do they say?'; field.setAttribute('aria-label', 'What they say'); draw(k.lines);
  const put = act('Write it down', async () => { const t = field.value.trim(); if (!t) return { ok: false, say: 'Write what they said first.' }; const x = await C.OS.run('call_line', { text: t }); if (x.ok === false) return x; field.value = ''; draw(x.call.lines.map((y) => y.text)); field.focus({ preventScroll: true }); return { say: x.say }; }, 'pri');
  field.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); put.click(); } });
  const end = act('The call is over', async () => { const x = await C.OS.run('call_end', {}); if (x.ok === false) return x; await turn(v, x, C, K); return null; });
  v.append(el('p', 'k', 'Your notes'), notes, field, row(put, end), el('p', 'sm', 'Nothing is recorded. The note is what you write.'));
  if (k.offer) v.append(el('p', 'k', 'The last offer'), opener({ id: k.offer.id, title: k.offer.title + (k.offer.price ? `, $${Number(k.offer.price).toLocaleString('en-US')}` : ''), kind: 'file' }));
  part('You promised', k.promised); part(k.free.length ? 'Free for the next step' : 'Free times', k.free.length ? k.free : [k.calendar || 'No free half hour in the next seven days.']);
  if (k.papers.length) v.append(el('p', 'k', 'Papers'), C.things(k.papers));
  if (k.last_talk) v.append(el('p', 'k', 'Last time'), el('p', '', k.last_talk)); return v;
}
async function turn(v, x, C, K) { const n = await over(x, C, K); n.className = v.className; v.replaceWith(n); }
/** the end of the call: a day that can mean two days first, then the recap and the work for his yes */
async function over(r, C, K) {
  const { el, act, pane, row, opener } = K, v = pane(''), a = r.ask, list = (name, L) => { const u = el('ul', 'v-cl v-call'); u.append(...L); v.append(el('p', 'k', name), u); }; v.append(el('p', '', r.say.replace(/ ?Shall I [^?]*\?$/, '')));
  if (a && a.choices) { v.append(row(...a.choices.map((c) => act(c.title, async () => { const x = await C.OS.run('call_end', { ...a.args, day: c.id }); if (x.ok === false) return x; await turn(v, x, C, K); return null; }, 'pri')))); return v; }
  if (r.recap) v.append(el('p', 'k', 'The recap, a draft'), opener({ id: r.recap, title: 'Recap for them, not sent', kind: 'draft' }));
  if ((r.work || []).length) {
    list('Agreed on the call', r.work.map((w) => { const li = el('li'); li.append(el('b', '', w.title.replace(/\.$/, '')), el('small', '', `${w.due ? 'By ' + nice(w.due) : 'No day was said'}. ${w.why}`)); return li; }));
    const go = act((r.deferred || []).length ? 'Put it in my tasks' : 'Make the tasks, the brief and the quote', async () => { const x = await C.OS.run('call_work', { who: r.call.id }); if (x.ok !== false) { go.hidden = true; v.append(C.things(x.items || [])); } return x; }, 'pri'); v.append(row(go));
  }
  if ((r.thoughts || []).length) list('Only a thought, not in the work', r.thoughts.map((t) => el('li', '', t))); return v;
}
