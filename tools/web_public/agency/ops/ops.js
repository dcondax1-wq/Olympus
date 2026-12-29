/* RUN THE AGENCY, the page. One thing on top: the next step for the client who needs him first. Everything else folds away. */
import * as O from './opscore.js?v=1';
import * as Desk from '../portal/deskstore.js?v=2';
const $ = i => document.getElementById(i), KEY = 'agency.ops.v1';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const usd = n => '$' + Number(n).toLocaleString('en-US');
const PK = { starter: 'Starter site', callengine: 'Call engine', signature3d: '3D Signature' }, WHO = { client: 'they do it', tool: 'the tool does it' };
let S = [], price = {}, db = { clients: [], sel: '' }, ticks = {}, canSave = true;
const now = () => new Date();
try { const v = JSON.parse(localStorage.getItem(KEY) || 'null'); if (v && Array.isArray(v.clients)) db = { sel: v.sel || '', clients: v.clients.filter(c => c && c.id && c.name && PK[c.pkg]).map(c => ({ extras: [], done: {}, ...c })) }; } catch (e) { /* unreadable: start clean, the old text stays until the next save */ }
function save() { try { localStorage.setItem(KEY, JSON.stringify({ v: 1, ...db })); } catch (e) { if (canSave) toast('This phone is not saving. Private mode?'); canSave = false; } }
let book = null, deskBad = false;
/** The client desk is the list; this page only keeps its own small ticks. */
function sync() { if (!book) return; try { db.clients = O.fromDesk(db.clients, Desk.read(), p => Desk.K.tracker(p, book).liveDue); deskBad = false; } catch (e) { deskBad = true; } }
/** A step the desk shows too is ticked there, once. */
function deskTick(c, key, on) { const step = O.deskStep(c, key); if (!step) return; try { const l = Desk.read(), p = l.find(x => x.id === c.id); if (!p) return; if (!!p.done[step] === !!on) return; Desk.K.setStep(p, step, on); Desk.write(l); } catch (e) { toast('The client desk could not be saved.'); } sync(); }
const deskUrl = c => '../portal/desk.html' + (c ? '#' + c.id : '');
const cur = () => db.clients.find(c => c.id === db.sel) || O.first(S, db.clients, now());

let tt;
function toast(t, undo) {
  const el = $('toast'); el.innerHTML = `<span>${esc(t)}</span>` + (undo ? '<button type="button">Undo</button>' : '<span style="width:12px"></span>'); el.hidden = false;
  if (undo) el.querySelector('button').onclick = () => { undo(); el.hidden = true; };
  clearTimeout(tt); tt = setTimeout(() => { el.hidden = true; }, 6000);
}

function draw() { chips(); hero(); list(); }

function chips() {
  const el = $('chips'), c = cur(); el.hidden = !db.clients.length;
  el.innerHTML = db.clients.map(x => `<button type="button" role="tab" aria-selected="${x === c}" data-sel="${x.id}"><span>${esc(x.name)}</span></button>`).join('') + '<button type="button" data-add>+ Client</button>';
}

function hero() {
  const c = cur(), el = $('now');
  if (deskBad && !c) { el.innerHTML = `<div class="now"><h1>The client list could not be read.</h1><p class="meta">Open the client desk and bring back a backup.</p><div class="acts"><a class="btn p" href="${deskUrl()}">Open the client desk</a></div></div>`; return; }
  if (!c) {
    const w = O.worth(S, 'starter', price.starter);
    el.innerHTML = `<div class="now"><h1>No client in the works yet.</h1><p class="meta">${w.setup ? `A Starter site brings ${usd(w.setup)} and takes about ${O.hm(w.first)} of steps to launch (estimate).` : `A Starter site takes about ${O.hm(w.first)} of steps to launch (estimate).`} Add the client when they say yes, and this page tells you what to do next.</p>
      <div class="acts"><button class="p" type="button" data-add>Add a client</button></div></div>`; return;
  }
  const st = O.status(S, c, now()), t = st.next, d = st.live || c.liveOn ? null : O.due(c, (price[c.pkg] || {}).days, now());
  const when = d ? (d.left > 1 ? `Live in ${d.left} days` : d.left === 1 ? 'Live tomorrow' : d.left === 0 ? 'Live today' : `${-d.left} day${d.left === -1 ? '' : 's'} late`) : st.live || c.liveOn ? 'Live' : c.desk && !c.start ? 'Not paid yet' : 'Launch date agreed in writing';
  let h = `<div class="now"><p class="who">${esc(c.name)}, ${PK[c.pkg]}${c.sample ? ' (sample)' : ''}</p>`;
  if (!t) h += `<h1>Nothing left ${st.live ? 'this month' : ''}.</h1><p class="meta">${esc(c.name)} is live and this month's work is done.</p>`;
  else {
    h += `<h1>${esc(t.t)}</h1>`;
    if (t.kind === 'gate') {
      const k = c.id + t.key; ticks[k] = ticks[k] || {};
      h += `<div class="gate">${t.lines.map((x, i) => `<label class="ck"><input type="checkbox" data-gate="${i}" ${ticks[k][i] ? 'checked' : ''}><span>${esc(x)}</span></label>`).join('')}</div><div class="acts"><button class="p" type="button" data-done="${t.key}" ${t.lines.every((_, i) => ticks[k][i]) ? '' : 'disabled style="opacity:.5"'}>All true, go on</button></div>`;
    } else h += `<p class="meta">${esc(t.svc.title)}, about ${t.min} min${WHO[t.who] ? ', ' + WHO[t.who] : ''}</p><div class="acts"><button class="p" type="button" data-done="${t.key}">Done</button>${t.who === 'tool' ? '<button type="button" data-claude>Copy the request for Claude</button>' : ''}</div>`;
  }
  const li = O.lights(S, c, now());
  h += `</div><ul class="track" aria-label="Progress by service">${li.map(x => `<li><button type="button" data-open="${x.s.id}" aria-label="${esc(x.s.title)}: ${Math.round(x.part * 100)} percent done"><i style="--p:${x.part}"></i></button></li>`).join('')}</ul>
    <div class="tl num"><span>${st.done} of ${st.of} ${st.live ? 'this month' : 'to launch'}, ${st.left ? 'about ' + O.hm(st.left) + ' left' : 'no time left to spend'}</span><span>${when}</span></div>` + (c.desk ? `<p style="margin-top:8px"><a class="btn q" style="padding:0" href="${deskUrl(c)}">Dates, messages and reports on the client desk</a></p>` : '');
  el.innerHTML = h;
}

function list() {
  const c = cur(), el = $('all'); el.hidden = !c;
  if (c) {
    const st = O.status(S, c, now()), by = {};
    st.list.forEach(t => (by[t.svc.id] = by[t.svc.id] || []).push(t));
    el.innerHTML = `<div class="hd"><h2>${st.live ? 'This month' : 'The whole job'}</h2><button class="q" type="button" data-edit>Change client</button></div>` + Object.values(by).map(l => {
      const s = l[0].svc, left = l.filter(t => !c.done[t.key]);
      return `<details data-k="j${s.id}"><summary class="w"><b>${esc(s.title)}</b><span class="m num">${left.length ? O.hm(left.reduce((a, t) => a + t.min, 0)) : '<span style="color:var(--ok)">&#10003; done</span>'}</span></summary><div class="in" style="padding-left:0">${l.map(t => `<label class="ck"><input type="checkbox" data-task="${t.key}" ${c.done[t.key] ? 'checked' : ''}><span>${esc(t.t)} ${t.min ? `<span class="mut">${t.min} min</span>` : ''}</span></label>`).join('')}</div></details>`;
    }).join('');
  }
  if (!$('lib').innerHTML) $('lib').innerHTML = `<div class="hd"><h2>What each package takes</h2></div><table class="pk"><tr><th>Package</th><th>To launch</th><th>Each month</th></tr>${Object.keys(PK).map(p => { const w = O.worth(S, p, price[p]); return `<tr><td>${PK[p]}</td><td>${w.setup ? usd(w.setup) : ''}<small>${O.hm(w.first)}</small></td><td>${w.fee ? usd(w.fee) : ''}<small>${O.hm(w.monthly)}</small></td></tr>`; }).join('')}</table><p class="mut" style="margin-top:8px;font-size:.9375rem">Times are estimates until your own jobs replace them. Calls and waiting are not in them.</p>
    <div class="hd" style="margin-top:48px"><h2>The 12 services</h2></div>` + S.map((s, i) => `<details data-k="l${s.id}"><summary><span class="n num">${i + 1}</span><b>${esc(s.title)}</b><span class="m num">${O.hm(s.first)}</span><span class="l">${esc(s.line)}</span></summary><div class="in"><h3 style="margin-top:0">Steps</h3><ol>${s.steps.map(x => `<li>${esc(x.t)} <span class="mut">${x.min} min${x.every ? ', each ' + x.every : ''}${WHO[x.who] ? ', ' + WHO[x.who] : ''}</span></li>`).join('')}</ol><h3>Checklist</h3><ul>${s.check.map(x => `<li>${esc(x)}</li>`).join('')}</ul><h3>They do not see it before</h3><ul>${s.gate.map(x => `<li>${esc(x)}</li>`).join('')}</ul><h3>Tools</h3><p>${s.tools.map(esc).join(', ')}</p><p class="mut" style="margin-top:12px">${s.in.length ? 'In: ' + s.in.map(p => PK[p]).join(', ') + '.' : 'Extra. No price in the price book yet.'}</p></div></details>`).join('');
}

function keepOpen(fn) { const o = [...document.querySelectorAll('details[open]')].map(d => d.dataset.k); fn(); o.forEach(k => { const d = document.querySelector(`details[data-k="${k}"]`); if (d) d.open = true; }); }
function setDone(c, key, on, say) {
  const was = !!c.done[key], live0 = O.status(S, c, now()).live;
  const put = v => { const x = db.clients.find(y => y.id === c.id) || c; if (v) x.done[key] = 1; else delete x.done[key]; deskTick(x, key, v); };
  put(on); c = db.clients.find(y => y.id === c.id) || c;
  save(); keepOpen(draw);
  const live1 = O.status(S, c, now()).live;
  if (say) toast(!live0 && live1 ? `${c.name} is ready to live. Now the monthly work.` : 'Done.', () => { put(was); save(); keepOpen(draw); });
}

function form(c) {
  const d = $('dlg'), linked = !!(c && c.desk), x = c || { name: '', pkg: 'starter', start: O.iso(now()), extras: [] };
  d.innerHTML = `<form method="dialog"><h2 id="dlgh">${c ? 'Change client' : 'Add a client'}</h2>${linked ? `<p style="margin-top:12px">The name, the package and the dates are kept on the client desk. <a href="${deskUrl(c)}" style="color:inherit;font-weight:600">Change them there</a>.</p>` : ''}<div ${linked ? 'hidden' : ''}><label class="f" for="cn">Business name</label><input id="cn" maxlength="80" value="${esc(x.name)}" autocomplete="off">
    <label class="f" for="cp">Package</label><select id="cp">${Object.entries(PK).map(([k, v]) => `<option value="${k}" ${k === x.pkg ? 'selected' : ''}>${v}${price[k] ? `, ${usd(price[k].price)} + ${usd(price[k].monthly)}/month` : ''}</option>`).join('')}</select>
    <div ${c ? '' : 'hidden'}><label class="f" for="cs">They said yes on</label><input id="cs" type="date" value="${esc(x.start)}"></div></div><div id="ex"></div><p class="err" role="alert"></p>
    <div class="row"><button class="p" type="submit">${c ? 'Save' : 'Add'}</button>${linked ? '' : c ? '<button type="button" data-del>Remove</button>' : '<button type="button" data-file>From an intake file</button>'}<button class="q" type="button" data-x>Close</button></div><input type="file" id="cf" accept=".json,application/json" hidden></form>`;
  const extras = () => { const p = $('cp').value; $('ex').innerHTML = '<p style="font-weight:600;margin:16px 0 4px">Also sold</p>' + S.filter(s => !s.in.includes(p)).map(s => `<label class="ck"><input type="checkbox" value="${s.id}" ${(x.extras || []).includes(s.id) ? 'checked' : ''}><span>${esc(s.title)}</span></label>`).join(''); };
  extras(); $('cp').onchange = extras;
  const err = t => { d.querySelector('.err').textContent = t; };
  let file = null;
  d.querySelector('form').onsubmit = e => {
    if (linked) { c.extras = [...d.querySelectorAll('#ex input:checked')].map(i => i.value); save(); draw(); return; }
    const name = $('cn').value.trim(); if (!name) { e.preventDefault(); err('Write the business name.'); $('cn').focus(); return; }
    const v = { name, pkg: $('cp').value, start: $('cs').value || O.iso(now()), extras: [...d.querySelectorAll('#ex input:checked')].map(i => i.value) };
    if (c) Object.assign(c, v); else {   // a new client goes on the client desk, once
      try { const l = Desk.read(), r = Desk.putIn(l, { ...(file || {}), name, package: v.pkg }, book); Desk.write(l); sync(); db.sel = r.p.id; const n = cur(); if (n) n.extras = v.extras; }
      catch (x2) { const n = Object.assign(O.make(name, v.pkg, v.start), v); db.clients.push(n); db.sel = n.id; }
    }
    save(); draw(); scrollTo(0, 0);
  };
  d.querySelector('[data-x]').onclick = () => d.close();
  const del = d.querySelector('[data-del]'), fb = d.querySelector('[data-file]');
  if (del) del.onclick = () => { const i = db.clients.indexOf(c); db.clients.splice(i, 1); db.sel = ''; save(); d.close(); draw(); toast(`${c.name} removed.`, () => { db.clients.splice(i, 0, c); db.sel = c.id; save(); draw(); }); };
  if (fb) fb.onclick = () => $('cf').click();
  $('cf').onchange = async e => { const f = e.target.files[0]; if (!f) return; try { const text = await f.text(), n = O.fromFile(text, now()); file = JSON.parse(text); $('cn').value = n.name; $('cp').value = n.pkg; $('cs').value = n.start; extras(); err('Read. Check it, then tap Add.'); } catch (x2) { err(x2.message); } e.target.value = ''; };
  d.showModal(); if (!c) $('cn').focus();
}

async function copy(t) { try { await navigator.clipboard.writeText(t); toast('Copied. Paste it to Claude and attach the intake file.'); } catch (e) { const a = document.createElement('textarea'); a.value = t; document.body.append(a); a.select(); document.execCommand('copy'); a.remove(); toast('Copied. Paste it to Claude and attach the intake file.'); } }

document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; const c = cur(), x = b.dataset;
  if (x.sel) { db.sel = x.sel; save(); draw(); }
  else if ('add' in x) form(null);
  else if ('edit' in x) form(c);
  else if (x.done && !b.disabled) setDone(c, x.done, true, true);
  else if ('claude' in x) copy('Make all the deliverables for this client from the intake file I attach: python -m agency.deliver client.json. Then show me the table and send me the zip for the client. Send nothing to anyone.');
  else if (x.open) { const d = document.querySelector(`details[data-k="j${x.open}"]`); if (d) { d.open = true; d.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); } }
});
document.addEventListener('change', e => {
  const i = e.target, c = cur();
  if (i.dataset.task) setDone(c, i.dataset.task, i.checked);
  else if (i.dataset.gate) { const t = O.status(S, c, now()).next, k = c.id + t.key; ticks[k][i.dataset.gate] = i.checked; const b = document.querySelector('[data-done]'), ok = t.lines.every((_, n) => ticks[k][n]); b.disabled = !ok; b.style.opacity = ok ? '' : '.5'; }
});
addEventListener('storage', e => { if (e.key === KEY && e.newValue) { try { db = JSON.parse(e.newValue); sync(); draw(); } catch (x) { /* */ } } else if (e.key === Desk.KEY) { sync(); keepOpen(draw); } });
addEventListener('pageshow', e => { if (e.persisted) { sync(); keepOpen(draw); } });

(async () => {
  try {
    const [a, b] = await Promise.all([fetch('services.json?v=1').then(r => { if (!r.ok) throw 0; return r.json(); }), fetch('../offers/offers.json').then(r => r.ok ? r.json() : null).catch(() => null)]);
    S = a.services; (b && b.packages || []).forEach(p => { price[p.id] = { price: p.price, monthly: p.monthly, days: p.days || { starter: 7 }[p.id] }; });
    book = await Desk.book().catch(() => null); sync(); const want = new URLSearchParams(location.search).get('client'); if (want && db.clients.some(c => c.id === want)) { db.sel = want; history.replaceState(null, '', location.pathname); } draw();
  } catch (e) { $('now').innerHTML = '<div class="now"><h1>The list did not load.</h1><p class="meta">No signal, or the page is updating. Your clients are safe on this phone.</p><div class="acts"><button class="p" type="button" onclick="location.reload()">Try again</button></div></div>'; }
})();
/* its clients ARE the client desk's list (sync above), so there is nothing to pick up through ../oneclient.js here */
