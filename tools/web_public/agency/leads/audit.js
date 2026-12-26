// ONE-PAGE AUDIT: what we saw (dated), what it means, the offer, and one next move. Everything personal is typed or kept on this phone.
import * as C from './top100core.js?v=1';
import { h, link, json, notes, ctxFor, contactOf, get, obj, saveMark, money, pointsBar, offline, nowMs, PTS } from './top100io.js?v=1';
const doc = document.getElementById('doc'), lead = document.getElementById('lead');
const S = { r: null, d: null, rules: null, con: null };
const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);
const btn = (cls, text, fn) => { const b = h('button', cls, text); b.type = 'button'; b.onclick = fn; return b; };
const sec = (title, cls, ...kids) => { const s = h('section', 'sec ' + (cls || '')); s.append(h('h2', '', title), ...kids); return s; };
const STAGES = [['', 'Not contacted yet'], ['contacted', 'Contacted'], ['replied', 'Replied'], ['booked', 'Call booked'], ['won', 'Won'], ['lost', 'Lost']];

function phone(r) {                                   // a drawing of what a customer meets, made from the checked facts
  const box = h('div', 'phonebox'), p = h('div', 'phone'), s = h('div', 'scr'), pane = h('div', 'pane'); p.setAttribute('aria-hidden', 'true'); p.append(s);
  const bars = (n, el) => { for (let i = 0; i < n; i++) { const b = h('div', 'bar2'); b.style.width = [100, 92, 97, 64][i % 4] + '%'; el.append(b); } };
  s.append(h('div', 'url', r.url || 'search'), pane);
  if (r.kind === 'dead') { pane.classList.add('mid'); pane.append(h('strong', '', "This site can't be reached"), h('span', '', r.url + ' did not open.')); }
  else if (r.kind === 'cert') { pane.classList.add('mid'); pane.append(h('strong', 'warn', 'Your connection is not private'), h('span', '', 'The certificate has expired.')); }
  else if (r.kind === 'weak') { if (r.codes.includes('secure')) s.firstChild.textContent = 'Not secure  ' + r.url; if (r.codes.includes('phone')) { pane.classList.add('tiny'); bars(56, pane); } else { pane.append(h('strong', '', r.name)); bars(12, pane); } }
  else { const m = h('div', 'hit'); m.append(h('strong', '', r.name), h('div', '', 'Map pin, no website')); pane.append(m); for (let i = 0; i < 3; i++) { const x = h('div', 'hit'); x.append(h('div', '', 'Another ' + ({ 'remodeling / trades': 'contractor', 'home services': 'local service' }[r.trade] || 'local business'))); bars(3, x); pane.append(x); } }
  box.append(p, h('p', 'cap', 'A drawing of what a customer meets, not a screenshot.')); return box;
}
function render() {
  const { r, d } = S, N = notes(), c = S.con || {}, m = C.nextMove(r, ctxFor(r, N, S.rules, S.con)), listed = C.blocked(r, c, N.dnc), stop = m.go === 'stop' && (N.dnc.broken.length || listed || (S.con === null && N.dnc.phones.size));
  document.title = `${r.name} · audit`; doc.replaceChildren(); lead.hidden = true;
  doc.append(h('h1', '', r.name), h('p', 'a-sub', `${C.tradeWord(r.trade)} in ${r.town}, Maryland`), h('p', 'tag mine', `Number ${r.rank} of ${d.leads.length}. Your copy: do not hand this one over.`));
  const g = h('div', 'a-grid'), L = h('div', 'l'), R = h('div', 'r'); g.append(L, R); doc.append(g);

  // 1. the move
  const mv = h('section', 'move mine'), acts = h('div', 'acts'); mv.append(h('p', 'tag', 'Next move'), h('h2', '', m.label), h('p', 'when', m.when ? cap(m.when) : ''), h('p', '', m.why));
  if (!stop && m.go !== 'stop' && m.go !== 'wait') {
    const q = encodeURIComponent(`${r.name} ${r.town} MD`);
    acts.append(r.url ? link('btn p', 'Open ' + r.url, 'https://' + r.url, true) : link('btn p', 'Search their name', 'https://www.google.com/search?q=' + q, true));
    if (c.phone) acts.append(btn('btn', 'Open the call page', () => {
      localStorage.setItem('agency.calls.handoff.v1', JSON.stringify({ leads: [{ id: r.id, name: r.name, phone: c.phone, city: r.town, state: 'MD', trade: C.tradeKey(r.trade), category: c.category || '', address: c.address || '', ...(r.kind === 'dead' && r.url ? { issue: `I typed in ${r.url} and it did not open for me` } : {}), notes: r.facts[0].t + ' (' + C.dayWords(r.facts[0].d) + ')' }] }));
      location.href = '../call.html?handoff=1&tab=script&lead=' + encodeURIComponent(r.id); }));
    acts.append(link('btn', 'Draft their ads', '../ads/index.html?' + new URLSearchParams({ name: r.name, trade: C.tradeWord(r.trade), town: r.town, state: 'MD', phone: c.phone || '', site: r.url || '' })));
    if (c.email) acts.append(link('btn', 'Write the email', 'mailto:' + c.email + '?subject=' + encodeURIComponent(r.url ? 'Your website ' + r.url : 'A website for ' + r.name) + '&body=' + encodeURIComponent(C.emailText(r))));
  }
  mv.append(acts); L.append(mv);

  // 2. what we saw
  const ul = h('ul', 'facts');
  r.facts.forEach((f, i) => { const li = h('li'), mean = C.meaning(r.codes[i] || ''); li.append(h('b', '', f.t)); if (mean) li.append(h('p', '', mean)); li.append(h('p', 'src', `${C.dayWords(f.d)}, ${f.s}`)); if (!r.codes[i]) li.classList.add('mine'); ul.append(li); });
  if (r.kind === 'none') [...ul.children].forEach((li) => li.classList.remove('mine'));
  L.append(sec('What we saw', '', ul));
  const age = C.ageDays(d.checked, nowMs()); if (age > 14) ul.prepend(Object.assign(h('li', 'mine'), { textContent: `Checked ${age} days ago. Look again before you mention it.` }));

  // 3. the words
  const say = h('p', 'say', C.opener(r)), cp = btn('btn', 'Copy the words', async () => { try { await navigator.clipboard.writeText(C.opener(r)); cp.textContent = 'Copied'; } catch (_) { getSelection().selectAllChildren(say); cp.textContent = 'Selected: copy it'; } });
  if (!stop) L.append(sec('What to say first', 'mine', say, cp));

  // 4. the offer
  const pk = r.pkg, price = h('p', 'price', money(pk.setup)); price.append(h('small', '', ` once, then ${money(pk.monthly)} a month`));
  const nu = d.no_upfront || {}, off = sec('The offer', '', price, h('p', 'a-sub', `${pk.name}: up to 5 pages, built for phones, tap to call.` + (nu.monthly ? ` Or ${money(nu.monthly)} a month for ${nu.months} months with nothing upfront.` : '')));
  const job = h('div', 'job mine'), lb = h('label', '', 'What is one job worth to them, in $? Ask them.'), inp = h('input'), res = h('output'); inp.type = 'number'; inp.inputMode = 'numeric'; inp.min = '1'; inp.placeholder = 'Their number'; lb.append(inp); job.append(lb, res); off.append(job);
  const jobs = obj(C.JOB_KEY), calc = () => { const b = C.breakEven(pk, inp.value); res.textContent = b ? `The first year costs ${money(b.year)}. That is ${b.jobs} ${b.jobs === 1 ? 'job' : 'jobs'} for them.` : ''; };
  inp.value = jobs[r.trade] || ''; inp.oninput = () => { calc(); try { localStorage.setItem(C.JOB_KEY, JSON.stringify({ ...obj(C.JOB_KEY), [r.trade]: +inp.value || 0 })); } catch (_) { /* this visit only */ } }; calc(); L.append(off);

  // right column
  R.append(phone(r));
  if (!stop) {
    const ck = h('ul', 'checks'), one = (t, a) => { const li = h('li'); li.append(h('span', '', t)); if (a) li.append(a); ck.append(li); };
    if (r.kind === 'none') one('Search their name. If they have a website, skip them.'); else one('Open the site yourself. If it looks fine now, do not say it is not.');
    if (c.phone) one('Check the number first. A listed number is never called.', link('', 'Do Not Call list (National Registry)', 'https://telemarketing.donotcall.gov/', true));
    if (c.phone) one(`On the map: ${c.phone}`); if (c.address) one(`${c.address}`, link('', 'Show on the map', 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(r.name + ' ' + c.address), true));
    if (c.hours) one('Hours on the map: ' + c.hours.replace(/\s*\|\|\s*/g, ', ')); if (S.con === null) one('Phone and address could not load. Try again with a signal.');
    R.append(sec('Before you contact them', 'mine', ck));
  }
  const wp = sec('Why they rank here', 'mine', pointsBar(r)), dl = h('dl', 'kv'); dl.style.marginTop = '12px'; for (const [k, t, n] of PTS) dl.append(h('dt', '', t), h('dd', '', `${r.p[k]} of ${n}`)); wp.append(dl); R.append(wp);

  const st = h('div', 'stage'), lab = h('label', 'tag', 'Where it stands'), sel = h('select'), cur = (N.marks[r.id] || {}).s || '';
  for (const [v, t] of STAGES) { const o = h('option', '', t); o.value = v; o.selected = v === cur || (v === 'contacted' && ['called', 'voicemail', 'emailed'].includes(cur)) || (v === 'replied' && cur === 'interested'); sel.append(o); }
  sel.disabled = !!stop; sel.onchange = () => { if (!saveMark(r.id, sel.value, r.name)) alert('This phone does not allow saving.'); render(); }; lab.append(sel); st.append(lab);
  const dn = btn('btn stop', listed ? 'On your do-not-contact list' : 'Do not contact', () => {
    if (dn.dataset.sure !== '1') { dn.dataset.sure = '1'; dn.textContent = 'Tap again: never contact them'; return; }
    try { for (const [k, v] of Object.entries(C.dncWrites(get, r, c, Date.now()))) localStorage.setItem(k, v); } catch (_) { alert('Not saved: this phone does not allow saving. Write it down.'); return; } render(); scrollTo(0, 0); });
  dn.disabled = listed; st.append(dn); R.append(sec('Your notes', 'mine', st));

  const pr = h('div', 'print'), go = (them) => { document.body.classList.toggle('for-them', them); print(); }; pr.append(btn('btn', 'Print for you', () => go(false)));
  if (!stop) pr.append(btn('btn', 'Print for them', () => go(true)));
  R.append(sec('On paper', 'mine', pr)); const me = obj(C.TOUCH_KEY).me || {}, by = [me.your_name, me.your_business, me.your_phone, me.your_email].filter((x) => typeof x === 'string' && x.trim() && !x.trim().startsWith('[')).join(', ');
  doc.append(h('p', 'they sign', 'From: ' + (by || '______________________________________________')), h('p', 'they small', `Checked ${C.dayWords(d.checked)} from the public web. ${d.credit}`));
}
async function boot() {
  const id = new URLSearchParams(location.search).get('id'), [j, rules] = await Promise.all([json('./top100.json'), json('../callrules.json')]);
  S.d = C.cleanDoc(j); S.rules = rules;
  if (!S.d) { lead.textContent = offline() || 'The list has not been built yet.'; return; }
  S.r = S.d.leads.find((x) => x.id === id);
  if (!S.r) { lead.textContent = 'This business is not in the top 100 now. Go back and choose another one.'; return; }
  S.con = await contactOf(S.r); render();                         // the phone first: a do-not-contact match by number must be known before anything is drawn
}
window.AUDIT = S;
window.addEventListener('pageshow', (e) => { if (e.persisted && S.r) render(); });
boot().catch(() => { lead.textContent = 'The audit could not open. Go back and try again.'; }).finally(() => { document.documentElement.dataset.ready = '1'; });
