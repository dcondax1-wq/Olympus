// THE CLOSING ROOM, the page (wave 12-26, a-sales): Talk > Offer > Papers > Follow up, and Practice. Text only through textContent. It sends nothing.
import * as C from './closecore.js?v=1';
import * as Desk from '../portal/deskstore.js?v=2';
import * as V from '../../jarvis/say.js';

const KEY = 'agency.close.v1', $ = (id) => document.getElementById(id), today = () => C.ymd(new Date());
const el = (tag, at, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(at || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'text') e.textContent = v; else if (k === 'class') e.className = v; else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...kids.flat().filter((x) => x != null && x !== false));
  return e;
};
let S = { v: 1, deals: [], cur: '', me: {}, hist: [] }, D = null, tab = 'talk', q = 0, paper = 'proposal.html', dr = null, tpl = null, blocked = false;
try { const s = JSON.parse(localStorage.getItem(KEY) || 'null'); if (s && Array.isArray(s.deals)) S = Object.assign(S, s); } catch (e) { /* a broken copy starts fresh */ }
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); localStorage.setItem('agency.close.summary', JSON.stringify(C.summary(S.deals, D && D.words.followups, today(), Date.now()))); } catch (e) { if (!blocked) { blocked = true; toast('This phone is not saving. Download the client file before you leave.'); } } };
let tt = 0;
function toast(t) { const b = $('toast'); b.textContent = t; b.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => b.classList.remove('on'), 2600); }

// ---------------------------------------------------------------- the client in the room
const deal = () => S.deals.find((d) => d.id === S.cur) || null;
function newDeal(data) { const d = { id: 'd' + Date.now().toString(36) + S.deals.length, data: data || { package: 'starter' }, done: {}, sent: '', status: '' }; S.deals.unshift(d); S.cur = d.id; save(); return d; }
const need = () => deal() || newDeal();
const intake = () => C.toIntake((deal() || { data: {} }).data);
const read = (k) => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } };
const me = () => C.mine(S.me, read('agency.calls.v1'), read('agency.outreach.v1'));
const brand = () => { const b = Object.assign({}, D.brand), x = me(); for (const k of Object.keys(x)) if (x[k]) b[k] = x[k]; return b; };
const words = () => C.slots(intake(), D.book, brand(), D.words, today()).v;
const named = () => !!intake().name;
const answered = (t) => { const d = (deal() || { data: {} }).data; return t.pick ? !!d.need : t.fields.some(([k]) => String(d[k] || '').trim()); };
const m = () => C.model(intake(), D.book, brand(), D.words, (deal() || {}).sent || today());

function dealBar() {
  const d = deal();
  if (!d && !S.deals.length) return null;
  const others = el('div', { class: 'todo', hidden: true, id: 'others' },
    el('ul', {}, S.deals.map((x) => el('li', {}, el('span', { text: (x.data.name || 'No name yet') + (x.data.sample ? ' (sample)' : '') + (x.status === 'yes' ? ', said yes' : x.status === 'no' ? ', said no' : '') }),
      el('button', { class: 'link', type: 'button', text: x.id === S.cur ? 'Open now' : 'Open', disabled: x.id === S.cur, onclick: () => { S.cur = x.id; q = 0; save(); draw(); } })))),
    el('div', { class: 'acts' }, el('button', { class: 'btn', type: 'button', text: 'New client', onclick: () => { newDeal(); q = 0; go('talk'); } }), fileBtn(),
      d && el('button', { class: 'btn', type: 'button', text: 'Remove this client', onclick: remove })));
  const b = el('button', { class: 'link', type: 'button', text: 'Clients', 'aria-expanded': 'false', 'aria-controls': 'others', onclick: () => { others.hidden = !others.hidden; b.setAttribute('aria-expanded', String(!others.hidden)); } });
  return el('div', {}, el('div', { class: 'deal' }, el('div', {}, el('b', { text: (d && d.data.name) || 'New client' }), d && d.data.sample ? el('span', { text: 'Sample, made up' }) : null), b), others);
}
let gone = null;
function remove(ev) {   // two taps, no pop-up
  const b = ev.currentTarget;
  if (gone !== b) { gone = b; b.textContent = 'Tap again to remove'; setTimeout(() => { gone = null; if (b.isConnected) b.textContent = 'Remove this client'; }, 4000); return; }
  gone = null; S.deals = S.deals.filter((x) => x.id !== S.cur); S.cur = S.deals.length ? S.deals[0].id : ''; save(); q = 0; go('talk'); toast('Removed');
}
function fileBtn() {
  return el('label', { class: 'btn file' }, 'Open a client file', el('input', { type: 'file', accept: '.json,application/json', onchange: async (e) => {
    try {
      const j = JSON.parse(await e.target.files[0].text());
      if (!j || typeof j !== 'object' || Array.isArray(j) || !j.name) throw 0;
      if (!C.findPackage(D.book, j.package)) j.package = 'starter';
      j.package = C.findPackage(D.book, j.package).id;
      newDeal(C.fromIntake(j)); q = 0; go('talk'); toast('Opened ' + j.name);
    } catch (x) { toast('That is not a client file.'); }
  } }));
}

// ---------------------------------------------------------------- 1. talk
function sketch(changed) {
  const i = intake(), color = C.clientColor(i, D.words), bar = (w) => el('span', { class: 'bar', style: 'width:' + w });
  const line = i.tagline || (i.services.length && i.town ? i.services[0][0] + ' in ' + i.town : ''), n = (k) => (changed && changed.has(k) ? 'new' : null);
  return el('figure', { class: 'sk', id: 'sketch' }, el('div', { class: 'phone', style: '--client:' + color, role: 'img', 'aria-label': 'A sketch of the first screen of their site' }, el('div', { class: 'scr' },
    el('div', { class: 's1' }, i.name ? el('small', { text: i.name, class: n('name') }) : el('small', {}, bar('60%')), line ? el('b', { text: line, class: n('tagline') || n('services') || n('town') }) : el('b', {}, bar('92%'), bar('58%')),
      el('i', { text: i.phone ? 'Call ' + i.phone : 'Call now', class: n('phone') })),
    el('ul', { class: 's2' }, i.services.length ? i.services.slice(0, 4).map(([a, b]) => el('li', { class: n('services') }, a, b && el('span', { text: b }))) : ['70%', '48%', '62%'].map((w) => el('li', {}, bar(w)))),
    el('p', { class: 's3' + (n('areas') ? ' new' : ''), text: i.areas.length ? 'Serving ' + i.areas.slice(0, 4).join(', ') : '' }))),
  el('figcaption', { class: 'cap', text: i.name ? 'Their first screen, from their own words' : 'It fills in as they answer' }));
}
function talk() {
  if (!deal()) return el('div', { class: 'room' }, el('div', {}, el('h2', { text: 'Ask ten questions. The proposal writes itself.' }), el('p', { class: 'sub', text: 'Have this open while you talk. Everything stays on this phone.' }),
    el('div', { class: 'acts' }, el('button', { class: 'btn main', type: 'button', text: 'Start a client', onclick: () => { newDeal(); draw(); } }), el('button', { class: 'btn', type: 'button', text: 'Try the sample', onclick: () => { newDeal(C.fromIntake(D.sample)); draw(); } }), fileBtn())), sketch());
  const T = D.words.talk, t = T[q], d = deal().data;
  const input = ([k, label, kind]) => {
    const at = { id: 'f-' + k, name: k, autocomplete: 'off', oninput: (e) => { d[k] = e.target.value; save(); live(k); } };
    const box = kind === 'area' ? el('textarea', at) : el('input', Object.assign(at, { type: kind === 'money' ? 'text' : kind, inputmode: kind === 'money' ? 'decimal' : null, autocapitalize: kind === 'email' ? 'none' : null, maxlength: k === 'state' ? 20 : 160 }));
    box.value = d[k] || '';
    return el('label', { class: 'fld' + (['name', 'email', 'trade'].includes(k) ? ' wide' : ''), for: 'f-' + k }, label, box);
  };
  const last = q === T.length - 1;
  return el('div', { class: 'room' }, el('div', {},
    el('div', { class: 'dots', role: 'group', 'aria-label': 'Questions' }, T.map((x, i) => el('button', { type: 'button', 'aria-label': 'Question ' + (i + 1) + ': ' + x.ask, class: answered(x) ? 'has' : '', 'aria-current': i === q ? 'step' : null, onclick: () => { q = i; draw(); } }))),
    el('h2', { id: 'ask', text: t.ask }),
    t.pick ? el('div', { class: 'picks' }, t.pick.map(([v, label]) => el('button', { type: 'button', class: 'pick', 'aria-pressed': String(d.need === v), text: label, onclick: () => { d.need = v; d.package = C.suggest(v)[0]; save(); draw(); } })))
      : el('div', { class: t.fields.length > 3 ? 'two' : '' }, t.fields.map(input)),
    t.pick && d.need && el('p', { class: 'tip', role: 'status' }, el('b', { text: C.findPackage(D.book, C.suggest(d.need)[0]).name + '. ' }), C.suggest(d.need)[1]),
    el('p', { class: 'tip' }, el('b', { text: 'Listen for: ' }), t.listen), el('p', { class: 'tip', style: 'margin-top:4px' }, el('b', { text: 'Why ask: ' }), t.why),
    el('div', { class: 'acts' }, el('button', { class: 'btn main', type: 'button', text: last ? 'See the offer' : 'Next question', onclick: () => { if (last) go('offer'); else { q++; draw(); window.scrollTo(0, 0); } } }),
      q > 0 && el('button', { class: 'btn', type: 'button', text: 'Back', onclick: () => { q--; draw(); window.scrollTo(0, 0); } }))), sketch());
}
let seen = '';
function live(k) {   // only the piece he just filled moves, once, when it first appears
  const has = String(deal().data[k] || '').length, first = has === 1 && seen !== k; seen = has ? k : '';
  $('sketch').replaceWith(sketch(first ? new Set([k]) : null));
}

// ---------------------------------------------------------------- 2. offer
function offer() {
  const d = (deal() || { data: { package: 'starter' } }).data, cur = C.findPackage(D.book, d.package || 'starter'), P = D.book.packages, how = C.payOf(d, cur.id), $m = C.money(D.book, cur.id, how), dep = (p) => C.usd(p.setup * D.book.deposit_pct / 100);
  const row = (label, f, cls) => [el('tr', { class: 'lab' }, el('th', { colspan: 3, scope: 'colgroup', text: label })), el('tr', {}, P.map((p) => el('td', { class: [cls, p === cur ? 'on' : ''].join(' ').trim(), text: f(p) })))];
  const fit = { starter: 'No site, or a broken one', callengine: 'Has a site, needs more from the map', signature3d: 'A place or products worth showing' }, term = (p) => (p.min_months ? p.min_months + ' months' : D.book.care_plan.term_months + ' months');
  const avg = C.avgJob(d), jobs = avg ? Math.ceil(cur.setup / avg) : 0;
  const pays = [['both', 'Show both'], ['once', 'Pay once'], ['none', 'Nothing upfront']];
  return el('div', {}, el('h2', { text: 'Pick one with them' }), d.need && el('p', { class: 'sub', text: 'They said what matters most. ' + C.suggest(d.need)[1] }),
    el('table', { class: 'cmp' }, el('caption', { class: 'cap', style: 'display:none', text: 'The three packages side by side' }),
      el('thead', {}, el('tr', {}, P.map((p) => el('th', { scope: 'col' }, el('button', { type: 'button', class: 'pk', 'aria-pressed': String(p === cur), onclick: () => { need().data.package = p.id; save(); draw(); } }, p.name, el('span', { text: p === cur ? 'Chosen' : 'Choose' })))))),
      el('tbody', {}, row(P.some((p) => p.id === 'signature3d') ? 'To build, once' : 'To build', (p) => C.usd(p.setup), 'n'), row('Then, a month', (p) => C.usd(p.monthly), 'n'), row('To start today', dep), row('Monthly plan runs at least', term), row('Best for', (p) => fit[p.id] || ''))),
    cur.id === 'starter' && el('div', { class: 'sec' }, el('h3', { text: 'How they pay' }), el('div', { class: 'seg', role: 'group', 'aria-label': 'How they pay' }, pays.map(([v, t]) => el('button', { type: 'button', 'aria-pressed': String(how === v), text: t, onclick: () => { need().data.pay = v; save(); draw(); } }))),
      how !== 'once' && el('p', { class: 'sub', text: `Nothing upfront is ${C.usd(D.book.no_upfront.monthly)} a month for ${D.book.no_upfront.months} months, care plan included.` })),
    el('div', { class: 'acts' }, el('button', { class: 'btn main', type: 'button', text: 'Make the papers', onclick: () => go('papers') })),
    el('details', { class: 'own' }, el('summary', { text: 'For you only' }), el('p', { class: 'they', text: 'What this deal pays you in 12 months' }), el('p', { class: 'big', text: how === 'both' ? `${C.usd($m.none)} or ${C.usd($m.once)}` : C.usd($m.chosen) }),
      el('p', { class: 'sub', text: how === 'both' ? `That is what you are paid if they stay and pay: nothing upfront, or pay once. Nothing upfront brings you ${C.usd($m.gap)} less, so name pay once first.` : how === 'none' ? `If they stay and pay. That is ${C.usd($m.gap)} less than if they pay once.` : 'If they stay and pay. Before your own costs and tax.' }),
      jobs ? el('p', { class: 'sub', text: `Their average job is ${C.usd(avg)}. The setup fee equals ${jobs === 1 ? 'one job or less' : jobs + ' jobs'}. Arithmetic, not a promise.` }) : null));
}

// ---------------------------------------------------------------- 3. papers
async function templates() {
  if (tpl) return tpl;
  const get = async (f) => { const r = await fetch('paper/' + f); if (!r.ok) throw new Error(f); return r.text(); };
  const [fonts, css, proposal, agreement, full] = await Promise.all(['fonts.css?v=1', 'paper.css?v=1', 'proposal.html', 'agreement.html', 'agreement-full.html'].map(get));
  return (tpl = { css: fonts + css, proposal, agreement, full });
}
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'client';
function download(name, text, type) { const u = URL.createObjectURL(new Blob([text], { type })), a = el('a', { href: u, download: name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 4000); }
async function copy(t) { try { await navigator.clipboard.writeText(t); toast('Copied'); } catch (e) { toast('This phone did not allow copying. Press and hold the text.'); } }
function meForm() {
  const b = brand(), x = me(), fresh = (k) => x[k];
  const f = (k, label, at) => el('label', { class: 'fld' }, label, el('input', Object.assign({ name: k, value: fresh(k), maxlength: 120 }, at)));
  return el('form', { onsubmit: (e) => { e.preventDefault(); for (const [k, v] of new FormData(e.target)) S.me[k] = String(v).trim(); save(); draw(); toast(C.brandMissing(brand()) ? 'Still missing a real name, phone or email' : 'Saved on this phone'); } },
    f('name', 'Your agency name', { autocomplete: 'organization' }), f('phone', 'Phone', { type: 'tel', autocomplete: 'tel' }), f('email', 'Email', { type: 'email', autocomplete: 'email' }), f('postal', 'Postal address (the law asks for it in sales emails)', { autocomplete: 'street-address' }),
    el('div', { class: 'acts' }, el('button', { class: 'btn' + (C.brandMissing(b) ? ' main' : ''), type: 'submit', text: 'Save my details' })));
}
function papers() {
  if (!named()) return el('div', { class: 'empty' }, el('h2', { text: 'Whose proposal is this?' }), el('p', { class: 'sub', text: 'Give the business a name and the papers appear here.' }),
    el('div', { class: 'acts' }, el('button', { class: 'btn main', type: 'button', text: 'Add their name', onclick: () => { need(); q = 0; go('talk'); } })));
  const x = m(), miss = C.brandMissing(brand()), names = [['proposal.html', 'Proposal'], ['agreement.html', 'One page']].concat(x.has_full ? [['agreement-full.html', 'Full terms']] : []);
  if (!names.some((n) => n[0] === paper)) paper = 'proposal.html';
  const view = el('iframe', { class: 'view', title: 'The paper as the client sees it', sandbox: 'allow-same-origin allow-scripts allow-modals' });
  const mode = document.documentElement.getAttribute('data-scheme') || 'light';
  let made = null;
  const buttons = el('div', { class: 'acts' });
  const files = () => Object.entries(made).map(([n, t]) => new File([t], slug(x.biz) + '-' + n, { type: 'text/html' }));
  const share = async () => {
    const list = files();
    try {
      if (navigator.canShare && navigator.canShare({ files: list })) { await navigator.share({ files: list, title: x.title_tag }); } else { for (const f of list) download(f.name, await f.text(), 'text/html'); toast('Saved. Attach them to your email.'); }
    } catch (e) { if (e.name !== 'AbortError') toast('Could not open the share sheet. Try Save as PDF.'); }
  };
  const print = () => { const w = view.contentWindow; if (w) { w.focus(); w.print(); } };
  templates().then((t) => { made = C.papers(x, t); view.srcdoc = made[paper].replace('<html lang="en">', `<html lang="en" data-mode="${mode}">`); buttons.querySelectorAll('button').forEach((b) => { b.disabled = false; }); })
    .catch(() => { view.replaceWith(el('p', { class: 'sub', text: 'The paper did not load. Check your signal, then open this tab again.' })); });
  buttons.append(el('button', { class: 'btn' + (miss || x.mark.length ? '' : ' main'), type: 'button', disabled: true, text: 'Share the files', onclick: share }), el('button', { class: 'btn', type: 'button', disabled: true, text: 'Save as PDF', onclick: print }));
  const d = deal();
  return el('div', { class: 'side' }, el('div', {}, el('h2', { text: miss ? 'One thing before you send' : d.data.sample ? 'This is the sample' : d.sent ? 'Sent ' + C.shortDay(d.sent) : 'Ready to send' }),
    el('p', { class: 'sub', text: miss ? 'Your name, phone and email go on every paper. They stay on this phone.' : x.package_name + ', prices hold until ' + x.valid + '.' }),
    miss ? meForm() : el('details', {}, el('summary', { text: 'Change my details' }), meForm()),
    !x.has_full && el('p', { class: 'sub', text: 'The full agreement is written for the Starter site. Get one made for this package before they sign or pay.' }),
    buttons,
    el('div', { class: 'acts', style: 'margin-top:12px' }, el('button', { class: 'link', type: 'button', text: 'Download the client file', onclick: () => download(slug(x.biz) + '.json', JSON.stringify(intake(), null, 1), 'application/json') })),
    !d.data.sample && !d.sent && !miss && el('div', { class: 'acts' }, el('button', { class: 'btn', type: 'button', text: 'I sent it', onclick: () => { d.sent = today(); d.done.send = 1; save(); go('follow'); } }))),
  el('div', {}, el('div', { class: 'seg', role: 'group', 'aria-label': 'Which paper', style: 'margin:0 0 12px' }, names.map(([n, t]) => el('button', { type: 'button', 'aria-pressed': String(paper === n), text: t, onclick: () => { paper = n; draw(); } }))), view));
}

// ---------------------------------------------------------------- 4. follow up
/** A yes puts the client on the client desk, with everything typed here. Never twice, never over what is already there. */
async function toDesk(d) {
  try { const how = C.payOf(d.data, C.findPackage(D.book, d.data.package).id), r = await Desk.put({ ...C.toIntake(d.data), pay: how === 'none' ? 'none' : 'once' }); d.desk = r.p.id; d.deskErr = false; toast(r.isNew ? 'On the client desk now' : 'Already on the client desk, kept in step'); } catch (e) { d.deskErr = true; }
}
function deskCard(d) {
  let on = null; try { on = Desk.read().find((p) => p.id === d.desk); } catch (e) { d.deskErr = true; }
  if (!on) return el('div', { class: 'sec' }, el('p', { class: 'sub', text: d.deskErr ? 'The client desk could not be opened on this phone. Your notes here are safe.' : 'Not on your client desk yet.' }), el('div', { class: 'acts' }, el('button', { class: 'btn main', type: 'button', text: 'Put them on the client desk', onclick: async () => { await toDesk(d); save(); draw(); } })));
  const M = Desk.K.money(on, D.book), both = on.pkg === 'starter' && C.payOf(d.data, 'starter') === 'both' && !on.done.deposit;
  const pick = (v) => async () => { d.data.pay = v; await toDesk(d); save(); draw(); };
  return el('div', { class: 'sec' }, both && el('h3', { text: 'Which way do they pay?' }), both && el('div', { class: 'seg', role: 'group', 'aria-label': 'Which way do they pay' }, el('button', { type: 'button', 'aria-pressed': 'false', text: 'Pay once', onclick: pick('once') }), el('button', { type: 'button', 'aria-pressed': 'false', text: 'Nothing upfront', onclick: pick('none') })),
    !both && el('p', { class: 'sub', text: `On your client desk. Next: the first payment, ${C.usd(M.first)}.` }),
    el('div', { class: 'acts' }, el('a', { class: both ? 'btn' : 'btn main', href: '../portal/desk.html#' + d.desk, text: 'Open the client desk' })));
}
function follow() {
  if (!named()) return el('div', { class: 'empty' }, el('h2', { text: 'No client yet' }), el('p', { class: 'sub', text: 'Start with a talk. The follow-ups write themselves from it.' }), el('div', { class: 'acts' }, el('button', { class: 'btn main', type: 'button', text: 'Start a client', onclick: () => { need(); q = 0; go('talk'); } })));
  const d = deal(), rows = C.plan(d, m().followups, today()), next = rows.find((r) => r.state !== 'done'), mail = d.data.email;
  const b = brand(), hole = !d.data.sample && d.status !== 'no' && (C.brandMissing(b) || !b.postal);   // a made-up phone or an empty address must never reach a client
  const say = { today: 'Today', late: 'Due since ', done: 'Done', wait: 'After you send', later: '' };
  const head = d.status === 'yes' ? 'They said yes' : d.status === 'no' ? 'They said no. Stop here.' : !d.sent ? 'Send it, then mark it sent' : next && next.state !== 'later' ? 'One to send today' : next ? 'Next one: ' + C.shortDay(next.when) : 'All follow-ups done';
  const set = (s) => async () => {
    const was = d.status; d.status = was === s ? '' : s;
    if (d.status === 'yes') await toDesk(d); else if (was === 'yes' && d.desk) { let off = false; try { off = Desk.drop(d.desk); } catch (e) { /* unreadable list: leave it alone */ } if (off) delete d.desk; else toast('Work has started there, so they stay on the client desk'); }
    save(); draw(); window.scrollTo(0, 0);
  };
  const body = (f) => el('div', {}, el('div', { class: 'mail' }, el('b', { text: f.subject }), f.body),
    el('div', { class: 'acts' }, hole ? null : C.validMail(mail) && !d.data.sample && !d.data.no_email ? el('a', { class: 'btn' + (f === next && f.state !== 'later' ? ' main' : ''), href: 'mailto:' + encodeURIComponent(mail) + '?subject=' + encodeURIComponent(f.subject) + '&body=' + encodeURIComponent(f.body), text: 'Open in my mail' }) : null,
      hole ? null : el('button', { class: 'btn', type: 'button', text: 'Copy', onclick: () => copy(f.subject + '\n\n' + f.body) }),
      el('button', { class: 'btn', type: 'button', text: f.state === 'done' ? 'Not sent after all' : 'I sent it', onclick: () => { if (f.state === 'done') { delete d.done[f.id]; if (f.id === 'send') d.sent = ''; } else { d.done[f.id] = 1; if (f.id === 'send') d.sent = today(); } save(); draw(); } })));
  return el('div', {}, el('h2', { text: head }), d.status === 'yes' && deskCard(d), el('p', { class: 'sub', text: d.status === 'no' ? 'One thank you, then never again unless they write to you.' : d.data.no_email ? 'They asked for no more emails. Call them, or hand the papers over in person.' : 'You send every message yourself. Email only: a text needs their yes first. A no ends it.' }),
    hole && el('div', { class: 'sec' }, el('h3', { text: 'One thing before you send' }), el('p', { class: 'sub', text: 'Your name, phone, email and postal address go at the end of every message. They stay on this phone.' }), meForm()),
    el('ol', { class: 'plan' }, rows.map((f) => el('li', {}, el('div', { class: 'h' }, el('b', { text: f.label }), el('span', { class: 'when ' + f.state, text: f.state === 'late' ? say.late + C.shortDay(f.when) : say[f.state] || C.shortDay(f.when) })),
      f === next ? body(f) : el('details', {}, el('summary', { text: 'Read it' }), body(f))))),
    el('div', { class: 'acts' }, el('button', { class: 'btn', type: 'button', 'aria-pressed': String(d.status === 'yes'), text: d.status === 'yes' ? 'Undo the yes' : 'They said yes', onclick: set('yes') }), el('button', { class: 'btn', type: 'button', 'aria-pressed': String(d.status === 'no'), text: d.status === 'no' ? 'Undo the no' : 'They said no', onclick: set('no') })));
}

// ---------------------------------------------------------------- 5. practice
function practice() {
  const v = words(), list = D.words.objections.map((o) => C.drill(o, v));
  if (!dr) dr = { id: C.nextDrill(list, S.hist).id, text: '', res: null };
  const o = list.find((x) => x.id === dr.id), last = (id) => S.hist.filter((h) => h.id === id).slice(-1)[0];
  const pick = (id) => { dr = { id, text: '', res: null }; draw(); window.scrollTo(0, 0); };
  const ans = el('textarea', { class: 'ans', id: 'ans', 'aria-label': 'What you say back', placeholder: 'What you say back. Tap the microphone on your keyboard to speak it.', oninput: (e) => { dr.text = e.target.value; } });
  ans.value = dr.text;
  const mark = (good) => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('width', 20); s.setAttribute('height', 20); s.setAttribute('class', good ? 'y' : 'x'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', good ? 'Yes' : 'Not yet'); p.setAttribute('d', good ? 'M4 12.5l5 5L20 6.5' : 'M6 6l12 12M18 6L6 18'); p.setAttribute('fill', 'none'); p.setAttribute('stroke', 'currentColor'); p.setAttribute('stroke-width', 2.6); p.setAttribute('stroke-linecap', 'round'); s.append(p); return s; };
  const r = dr.res, tried = new Set(S.hist.map((h) => h.id)), avg = tried.size ? Math.round([...tried].reduce((a, id) => a + last(id).n, 0) / tried.size) : 0;
  const best = () => el('div', { class: 'better' }, el('span', { class: 'they', text: 'One good way to say it' }), el('p', { text: o.best }), el('small', { text: o.why }));
  return el('div', { class: 'prac' }, el('div', {}, el('p', { class: 'they', text: 'They say' }), el('h2', { class: 'said', text: o.say }),
    el('button', { class: 'link', type: 'button', text: 'Hear it', onclick: () => { V.unlock(); V.say(o.say, { force: true, lights: false, voice: 'ray' }); } }),            // the customer's voice, not JARVIS's
    el('div', { style: 'margin-top:12px' }, ans),
    r && el('div', { id: 'res', role: 'status' }, el('p', { class: 'sc' }, el('b', { text: r.total }), el('span', { text: C.verdict(r.total) })), el('ul', { class: 'chk' }, r.checks.map((c) => el('li', {}, mark(c.ok), el('span', {}, c.t, !c.ok && el('small', { text: c.tip })), el('em', { text: (c.ok ? c.pts : 0) + ' of ' + c.pts }))))),
    r && best(),
    el('div', { class: 'acts' }, el('button', { class: 'btn' + (r && r.total >= 85 ? '' : ' main'), type: 'button', text: r ? 'Check it again' : 'Check my answer', onclick: () => {
      const s = C.score(o, dr.text);
      if (!s.words) { toast('Write or say your answer first.'); ans.focus(); return; }
      dr.res = s; S.hist.push({ id: o.id, n: s.total, t: Date.now() }); S.hist = S.hist.slice(-400); save(); draw(); $('res').scrollIntoView({ block: 'nearest' });
    } }), el('button', { class: 'btn' + (r && r.total >= 85 ? ' main' : ''), type: 'button', text: 'Next one', onclick: () => pick(C.nextDrill(list, S.hist, o.id).id) })),
    !r && el('details', {}, el('summary', { text: 'Show me a good answer' }), best())),
  el('section', { class: 'sec', 'aria-label': 'All twelve' }, el('h3', { text: tried.size ? `${tried.size} of ${list.length} tried, average ${avg}` : 'Twelve things they say' }),
    el('div', { class: 'grid12' }, list.map((x) => { const h = last(x.id); return el('button', { type: 'button', onclick: () => pick(x.id) }, x.say, el(h ? 'i' : 's', { 'aria-hidden': 'true', style: '--n:' + (h ? h.n / 100 : 0) }), el('em', { text: h ? h.n : '', 'aria-label': h ? 'last score ' + h.n : 'not tried' })); })),
    el('p', { class: 'cap', text: D.words.scoring_note })));
}

// ---------------------------------------------------------------- the frame
const PANES = { talk, offer, papers, follow, practice };
function draw() {
  const a = document.activeElement && document.activeElement.id, keep = a && a.startsWith('t-');
  $('main').replaceChildren(...[tab === 'practice' ? null : dealBar(), PANES[tab]()].filter(Boolean));
  $('main').setAttribute('aria-labelledby', 't-' + tab);
  for (const b of $('tabs').children) { const on = b.dataset.t === tab; b.setAttribute('aria-selected', String(on)); b.tabIndex = on ? 0 : -1; if (on && keep) b.focus(); }
}
function go(t) { if (!PANES[t]) t = 'talk'; tab = t; try { history.replaceState(null, '', '#' + t); } catch (e) { /* a framed page */ } draw(); window.scrollTo(0, 0); }
$('tabs').addEventListener('click', (e) => { const b = e.target.closest('[data-t]'); if (b) go(b.dataset.t); });
$('tabs').addEventListener('keydown', (e) => { const k = Object.keys(PANES), i = k.indexOf(tab), n = { ArrowRight: i + 1, ArrowLeft: i - 1 + k.length, Home: 0, End: k.length - 1 }[e.key]; if (n == null) return; e.preventDefault(); go(k[n % k.length]); $('t-' + tab).focus(); });
window.addEventListener('hashchange', () => { if (D && /^#(from|open)=/.test(location.hash)) { handoff(); go(location.hash.slice(1)); return; } const t = location.hash.slice(1); if (PANES[t] && t !== tab) go(t); });
// from the call copilot: close.html#from=<one business>. The same business opens again, never twice; the address is cleaned at once
function handoff() {
  if (location.hash.startsWith('#open=')) { let id = ''; try { id = decodeURIComponent(location.hash.slice(6)); } catch (e) { /* */ } const d = S.deals.find((x) => x.id === id); if (d) { S.cur = d.id; save(); } try { history.replaceState(null, '', d && d.sent ? '#follow' : '#talk'); } catch (e) { /* */ } return; }
  if (!location.hash.startsWith('#from=')) return;
  let h = null; try { h = JSON.parse(decodeURIComponent(location.hash.slice(6))); } catch (e) { /* a cut link opens the page as usual */ }
  try { history.replaceState(null, '', '#talk'); } catch (e) { /* */ }
  if (!h || typeof h !== 'object' || !h.name) return;
  const old = S.deals.find((x) => C.sameBiz(x.data, h));
  if (old) { S.cur = old.id; if (h.noEmail) old.data.no_email = true; save(); } else { const k = C.findPackage(D.book, h.package), x = newDeal(C.fromCall(h)); if (k) { x.data.package = k.id; save(); } }
}
const ready = (async () => {
  try {
    const get = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(u); return r.json(); };
    const [w, book, b, sample] = await Promise.all(['closing.json?v=1', 'book.json?v=1', '../showcase/brand.json', 'sample.json?v=1'].map(get));
    D = { words: w, book, brand: b, sample };
    handoff();
    go(location.hash.slice(1) || 'talk');
  } catch (e) {
    $('main').replaceChildren(el('h2', { text: 'It did not open' }), el('p', { class: 'sub', text: 'Your clients are safe on this phone. Check your signal and try again.' }), el('div', { class: 'acts' }, el('button', { class: 'btn main', type: 'button', text: 'Try again', onclick: () => location.reload() })));
  }
})();
/* one client, every tool (../oneclient.js, agency captain 12-26) */
import { offer as oneClient } from '../oneclient.js?v=1';
ready.then(() => D && oneClient('close', (j) => { const old = S.deals.find((d) => d.data && d.data.name === j.name); if (old) { S.cur = old.id; save(); } else { const p = C.findPackage(D.book, j.package) || C.findPackage(D.book, 'starter'); newDeal(C.fromIntake({ ...j, package: p.id })); } q = 0; go('talk'); }, 'main'));
