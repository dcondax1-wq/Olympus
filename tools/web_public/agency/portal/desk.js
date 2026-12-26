// The client desk. One list in localStorage; every change saves at once and can be undone once. Messages are copied, never sent.
import { $, $$, esc, getJSON, brand, themeButton, toast, copy, download, bars } from './kit.js?v=1';
import * as K from './clientcore.js?v=1';
import * as C from '../intake/intakecore.js?v=1';
import { sample } from './sample.js?v=1';
import { find, merge, setPlan } from './deskstore.js?v=1';

const KEY = 'agency.clients.v1', app = $('#app'), day = K.today();
let tools = [], form = '', B = null, ME = { name: '' }, L = [], cur = '', tab = 'steps', mon = K.prevMonth(day.slice(0, 7)), undo = null, broken = false, link = '';   // link = the open client's private link, made ahead: Safari only copies inside the tap itself
themeButton($('#theme'));
function load() { try { const raw = localStorage.getItem(KEY); if (!raw) return; const o = JSON.parse(raw); L = (Array.isArray(o.list) ? o.list : []).map(K.clean).filter(Boolean); } catch { broken = true; } }
function save(note) { if (P()) relink(P()); try { localStorage.setItem(KEY, JSON.stringify({ v: 1, t: Date.now(), list: L })); if (note) toast(note); return true; } catch { toast('This phone could not save it'); return false; } }
const P = () => L.find((p) => p.id === cur);
const linkOf = async (p) => new URL('client.html#p=' + await K.encode(K.forClient(p, day)), location.href).href;

const formOf = async (p) => new URL('../intake/#f=' + await K.encodeIntake(p.intake), location.href).href;

// ---- the list
function listView() {
  const T = K.totals(L, B, day), rows = L.map((p) => ({ p, t: K.tracker(p, B, day), m: K.nextMove(p, B, day) })).sort((a, b) => a.m.rank - b.m.rank || a.p.intake.name.localeCompare(b.p.intake.name));
  document.title = 'Clients';
  if (!L.length) { app.innerHTML = `<section class="open"><h1>No clients yet</h1><p class="soft">Send a new client the form. When their answers come back, paste them here: you get their steps, their private page, the monthly report and every renewal date.</p><div class="ways"><button class="btn main" data-do="form" type="button">Copy the form link</button><button class="btn" data-do="add" type="button">Add a client</button><button class="btn quiet" data-do="sample" type="button">Try it with a made-up client</button><label class="btn quiet filebtn">Bring back a backup<input type="file" id="restore" accept=".json,application/json"></label></div>${broken ? '<p class="err">The saved list on this phone could not be read. Bring back a backup if you have one.</p>' : ''}</section>`; return; }
  const top = rows.find((r) => r.m.rank < 9);
  app.innerHTML = `<section class="head"><h1>${top ? esc(top.m.title) : 'Nothing due today'}</h1><p class="soft">${top ? `${esc(top.p.intake.name)}. ${esc(top.m.why)}` : 'Every client is up to date.'}</p>
${T.clients ? `<div class="sumline"><div><b class="num">${K.usd(T.monthly)}</b><span>a month from live clients</span></div><div><b class="num">${K.usd(T.open)}</b><span>setup money still to come</span></div><div><b class="num">${T.building}</b><span>being built</span></div><div><b class="num">${T.live}</b><span>live</span></div></div>` : '<p class="soft small">Samples are never counted. Add a real client and the money shows up here.</p>'}</section>
<section class="pane"><ul class="cl">${rows.map(({ p, t, m }) => `<li class="${m.rank < 4 ? 'hot' : ''}"><button type="button" data-open="${p.id}"><h3>${esc(p.intake.name)}${p.sample ? ' <span class="tag">Sample</span>' : ''}</h3><span class="pc">${t.live ? 'Live' : `${t.n} of ${t.total}`}</span><span class="mv">${esc(m.title)}${m.rank < 9 ? `. ${esc(m.why)}` : ''}</span>${t.live ? '' : `<span class="steps" aria-hidden="true">${t.rows.map((r) => `<i class="${r.done ? 'on' : t.now === r ? 'now' : ''}"></i>`).join('')}</span>`}</button></li>`).join('')}</ul>
<div class="row"><button class="btn main" data-do="add" type="button">Add a client</button><button class="btn" data-do="form" type="button">Copy the form link</button><button class="btn quiet" data-do="backup" type="button">Save a backup</button><label class="btn quiet filebtn">Bring back a backup<input type="file" id="restore" accept=".json,application/json"></label></div>
<p class="soft small">Everything here is saved in this browser only. Save a backup file now and then. Cleared payments you tick are your own notes, not bank data.</p></section>`;
}

// ---- one client
const TABS = [['steps', 'Steps'], ['files', 'Files'], ['months', 'Report'], ['plan', 'Plan'], ['words', 'Messages'], ['info', 'Details']];
function oneView(p) {
  const t = K.tracker(p, B, day), m = K.nextMove(p, B, day); document.title = p.intake.name;
  const D = { remind: 'Copy a reminder', deposit: 'Copy the payment note', renew: 'Copy a note to them' };
  app.innerHTML = `<section class="head"><p class="soft">${esc([K.pkgOf(B, p.pkg).name, p.intake.town].filter(Boolean).join(', '))}${p.sample ? ' <span class="tag">Sample</span>' : ''}</p><h1>${esc(p.intake.name)}</h1><p class="soft">${esc(t.live ? `Live since ${K.niceDay(t.live, true)}.` : t.line)}${t.shiftLine ? ` Late so far: ${[t.by.you && `${t.by.you} on their side`, t.by.us && `${t.by.us} on ours`].filter(Boolean).join(', ')} (days).` : ''}</p>
<div class="move"><h2>${esc(m.title)}</h2><p class="soft">${esc(m.why)}</p><div class="row">${m.draft ? `<button class="btn main" data-draft="${m.draft}" type="button">${D[m.draft]}</button>` : m.tab !== 'steps' && m.tab !== tab ? `<button class="btn main" data-t="${m.tab}" type="button">Open it</button>` : t.now && t.now.who === 'us' && !t.live ? `<button class="btn main" data-tick="${t.now.id}" type="button">Mark as done</button>` : ''}<button class="btn" data-do="link" type="button">Copy their link</button><button class="btn quiet" data-do="see" type="button">See their page</button></div></div></section>
<div class="tabs" role="tablist" aria-label="Client" style="margin-top:32px">${TABS.map(([id, n]) => `<button role="tab" type="button" id="t-${id}" aria-controls="pane" aria-selected="${id === tab}" tabindex="${id === tab ? 0 : -1}" data-t="${id}">${n}</button>`).join('')}</div>
<section class="pane" id="pane" role="tabpanel" aria-labelledby="t-${tab}">${{ steps, files, months, plan, words, info }[tab](p, t)}</section>${tools.length ? `<section class="mk"><h2>Make their work</h2><p class="soft">Each one opens with ${esc(p.intake.name)} filled in.</p><ul>${tools.map((x) => `<li><a href="../${x.href}?client=${p.id}"><b>${esc(x.title)}</b><small>${esc(x.line)}</small></a></li>`).join('')}</ul></section>` : ''}`;
  if (tab === 'months') chart(p);
  const sel = $('#t-' + tab); sel.parentElement.scrollLeft = sel.offsetLeft - 120;
}
const field = (id, label, v, o = {}) => `<div class="f"><label for="${id}">${label}${o.hint ? `<span class="hint">${o.hint}</span>` : ''}</label>${o.area ? `<textarea id="${id}" ${o.attr || ''}>${esc(v)}</textarea>` : `<input id="${id}" type="${o.type || 'text'}" value="${esc(v)}" ${o.attr || ''}>`}</div>`;
function steps(p, t) {
  return `<ol class="stp">${t.rows.map((r) => `<li><label class="tick"><input type="checkbox" data-step="${r.id}" ${r.done ? 'checked' : ''}><span><b>${esc(r.title.replace(/^Your ./, (x) => x.slice(5).toUpperCase()).replace(/ your /g, ' their '))}</b><small>${r.who === 'you' ? 'From the client' : 'Ours'}</small></span></label>${r.done ? `<input type="date" data-when="${r.id}" value="${r.done}" max="${day}" aria-label="Day ${esc(r.title)} was done">` : `<span class="when ${r.late ? 'badt' : ''}">${r.due ? (r.late ? 'Late, ' : '') + K.weekDay(r.due) : ''}</span>`}</li>`).join('')}</ol>
<div>${field('draftu', 'Link to the draft', p.links.draft, { attr: 'data-link="draft" inputmode="url" autocapitalize="off" placeholder="https://"' })}${field('siteu', 'Link to the live site', p.links.site, { attr: 'data-link="site" inputmode="url" autocapitalize="off" placeholder="https://"' })}${field('msg', 'A line on top of their page', p.msg, { hint: 'They see it when you send the link again.', attr: 'data-p="msg" maxlength="300"' })}${field('note', 'Your own note', p.note, { area: 1, hint: 'Only here. Never in their link.', attr: 'data-p="note" maxlength="2000"' })}</div>`;
}
function files(p) {
  return `<p class="soft">A list, not a storage: keep the files in your own drive and paste the link here if they should open it.</p><ul class="fl">${p.files.map((f, i) => `<li><input aria-label="File name" data-fi="${i}" data-k="name" value="${esc(f.name)}" maxlength="120"><button class="icon" type="button" data-fdel="${i}" aria-label="Remove ${esc(f.name)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button><div class="duo"><select aria-label="State" data-fi="${i}" data-k="state">${Object.entries(K.FILE_STATES).map(([k, n]) => `<option value="${k}" ${k === f.state ? 'selected' : ''}>${n}</option>`).join('')}</select><select aria-label="Who brings it" data-fi="${i}" data-k="from"><option value="you" ${f.from === 'you' ? 'selected' : ''}>From them</option><option value="us" ${f.from === 'us' ? 'selected' : ''}>From us</option></select></div><input class="wide" aria-label="Link" data-fi="${i}" data-k="url" value="${esc(f.url)}" placeholder="Link, if there is one" inputmode="url" autocapitalize="off"></li>`).join('')}</ul><div><button class="btn" data-do="addf" type="button">Add a file</button></div>`;
}
function months(p) {
  const r = p.months[mon] || {}, all = K.monthsOf(p), rep = K.report(p, B);
  const opts = [...new Set([...Array.from({ length: 12 }, (_, i) => K.prevMonth(day.slice(0, 7), i)), ...all])].sort().reverse();
  return `<div class="f" style="margin-top:0"><label for="mon">Month</label><select id="mon">${opts.map((m) => `<option value="${m}" ${m === mon ? 'selected' : ''}>${K.niceMonth(m)}${p.months[m] ? ', entered' : ''}</option>`).join('')}</select></div>
<div class="nums">${K.METRICS.map((k) => field('m-' + k.id, k.label, r[k.id] === undefined ? '' : r[k.id], { hint: k.hint, attr: `data-m="${k.id}" inputmode="numeric"` })).join('')}${field('m-rating', 'Star rating', r.rating === undefined ? '' : r.rating, { hint: 'Google profile, for example 4.8.', attr: 'data-m="rating" inputmode="decimal"' })}</div>
${field('m-did', 'What we did', (r.did || []).join('\n'), { area: 1, hint: 'One thing per line.', attr: 'data-m="did"' })}${field('m-next', 'What comes next month', (r.next || []).join('\n'), { area: 1, hint: 'One thing per line.', attr: 'data-m="next"' })}
<p class="soft small">Leave a field empty when you don\u2019t have the number. Empty shows as "Not entered", never as zero.</p>
<div id="rep">${repHtml(rep)}</div>
<details><summary>Paste a table instead</summary><p class="soft small">First line: month, calls, messages, directions, visits, reviews, rating. Then one line per month, like 2027-01, 12, 3.</p><textarea id="table" style="margin-top:12px" aria-label="Table to paste"></textarea><button class="btn sm" type="button" data-do="table" style="margin-top:12px">Put it in</button></details>`;
}
const repHtml = (rep) => (rep.empty ? '<p class="soft">No numbers yet. The report and its chart start with the first month you enter.</p>' : `<h2>${esc(rep.head)}</h2><p class="soft">${esc(rep.title)}. ${esc(rep.line)}</p><h3 id="cname" style="margin-top:24px"></h3><div class="chart" id="chart"></div>`);
function chart(p) { const r = K.report(p, B, p.months[mon] ? mon : ''); $('#rep').innerHTML = repHtml(r); if (r.empty) return; const k = K.METRICS.find((x) => r.series[x.id].some((y) => y.v !== null)) || K.METRICS[0]; bars($('#chart'), r.series[k.id], k.label); $('#cname').textContent = `${k.label}, month by month`; }
function plan(p) {
  const w = K.planWords(p, B), M = K.money(p, B), rs = K.renewals(p, B, day).filter((r) => r.days >= -30);
  return `<div class="two"><div class="f" style="margin-top:0"><label for="pkg">Package</label><select id="pkg">${B.packages.map((k) => `<option value="${k.id}|standard" ${p.pkg === k.id && p.pay === 'standard' ? 'selected' : ''}>${esc(k.name)}</option>${k.id === 'starter' ? `<option value="starter|no_upfront" ${p.pay === 'no_upfront' ? 'selected' : ''}>${esc(k.name)}, nothing upfront</option>` : ''}`).join('')}</select></div>${field('drenew', 'Their web address renews on', p.domain_renews, { type: 'date', attr: 'data-p="domain_renews"' }).replace('class="f"', 'class="f dr"')}</div>
<p>${esc(w.pay)}</p>${rs.length ? `<ul class="files">${rs.map((r) => `<li><div><h3>${esc(r.title)}</h3><p class="small soft">${esc(r.line)}</p></div><span class="small ${r.state === 'soon' ? '' : 'soft'}" style="white-space:nowrap">${K.niceDay(r.date, true)}${r.days >= 0 && r.days <= 60 ? `<br><b>in ${r.days} ${r.days === 1 ? 'day' : 'days'}</b>` : ''}</span></li>`).join('')}</ul><div><button class="btn" data-do="ics" type="button">Add the dates to my calendar</button></div>` : `<p class="soft">Renewal dates start when you tick "Live". From then on this client is worth ${K.usd(M.monthly)} a month.</p>`}`;
}
function words(p) {
  const kinds = [['welcome', 'Send them their page'], ['deposit', 'Ask for the first payment'], ['remind', 'Remind them'], ['draft', 'The draft is ready'], ['live', 'The site is live'], ['report', 'The monthly report'], ['renew', 'A date is coming up']];
  return `<p class="soft">Copy, read it once, send it yourself. Their private link goes in by itself.</p><ul class="msgs">${kinds.map(([k, n]) => `<li><details><summary>${n}</summary><pre>${esc(K.draft(k, p, B, '[their private link]', ME.name, day).body)}</pre><div class="row"><button class="btn sm" data-draft="${k}" type="button">Copy</button></div></details></li>`).join('')}</ul>`;
}
function info(p) {
  const i = p.intake, bad = C.check(i, B.packages.map((k) => k.id)), miss = C.missing(i), row = (a, b) => (b ? `<div><dt class="small soft">${a}</dt><dd>${b}</dd></div>` : '');
  return `${bad.length ? `<div class="note"><h3>Still missing for the build</h3><ul class="plain">${bad.map((b) => `<li>${esc(b.msg)}</li>`).join('')}</ul></div>` : ''}<div><button class="btn" data-do="fill" type="button">Copy the form with these details filled in</button><p class="soft small" style="margin-top:8px">For the client to finish or correct. Paste their answer in "Add a client": it updates this one.</p></div>${miss.length ? `<p class="soft">Nice to have: ${esc(miss.join(', '))}.</p>` : ''}
<dl style="display:grid;gap:12px">${row('Person', esc(i.contact))}${row('Phone', i.phone && `<a href="tel:${esc(C.phoneDigits(i.phone))}">${esc(i.phone)}</a>`)}${row('Email', i.email && `<a href="mailto:${esc(i.email)}">${esc(i.email)}</a>`)}${row('Address', esc([i.address, i.town, [i.state, i.zip].filter(Boolean).join(' ')].filter(Boolean).join(', ')))}${row('Web address', esc(i.domain || (i.needdomain ? 'None yet, help them register one' : '')))}${row('Hours', esc(C.hoursNice(i.hours)))}${row('Line', esc(i.tagline))}${row('About', esc(i.about))}${row('Services', esc(i.services.map((x) => x.join(': ').replace(/: $/, '')).join('; ')))}${row('Towns', esc(i.areas.join(', ')))}${row('Goal', esc(i.goals))}${row('Online', C.LINKS.filter((k) => i[k]).map((k) => `<a href="${esc(i[k])}" target="_blank" rel="noopener noreferrer" style="margin-right:16px">${{ google_url: 'Google page', google_review_url: 'Review link', facebook: 'Facebook', instagram: 'Instagram' }[k]}</a>`).join(''))}${row('Check before it goes online', esc(i.proof))}${row('Likes this site', esc(i.like))}</dl>
<div class="row"><button class="btn" data-do="ifile" type="button">Download client file</button><button class="btn" data-do="icopy" type="button">Copy client file</button></div><p class="soft small">The build tools read this file: <b>python -m agency.deliver ${esc(C.fileName(i))}</b></p>
<details><summary>Change the details</summary><p class="soft small">Edit the text between the quotes, then save.</p><textarea id="raw" style="min-height:280px;margin-top:12px" spellcheck="false" autocapitalize="off" aria-label="Client file">${esc(C.toFile(i))}</textarea><p class="err" id="rawerr" hidden></p><button class="btn sm" type="button" data-do="raw" style="margin-top:12px">Save details</button></details>
<div><button class="btn quiet danger" data-do="del" type="button">Remove this client</button></div>`;
}

// ---- moving around
function draw(top) { const p = P(); const ut = $('#up-t'); if (ut) ut.textContent = p ? 'Clients' : 'Agency'; const tt = $('.plainb'); if (tt) tt.style.visibility = p ? 'hidden' : ''; if (p) { oneView(p); relink(p); } else { cur = ''; listView(); } if (top) scrollTo(0, 0); }
const relink = (p) => { link = ''; linkOf(p).then((u) => { if (cur === p.id) link = u; }); formOf(p).then((u) => { if (cur === p.id) form = u; }); };
function route() { const [id, t] = location.hash.slice(1).split('/'); cur = L.some((p) => p.id === id) ? id : ''; tab = TABS.some((x) => x[0] === t) ? t : 'steps'; draw(true); }
function snap(text) { undo = JSON.stringify(L); const e = $('#undo') || document.createElement('button'); e.id = 'undo'; e.type = 'button'; e.className = 'btn sm'; e.textContent = 'Undo: ' + text; e.style.cssText = 'position:fixed;z-index:50;left:16px;bottom:calc(16px + env(safe-area-inset-bottom));background:var(--panel)'; document.body.append(e); clearTimeout(snap.t); snap.t = setTimeout(() => e.remove(), 7000); }
function add(it) {
  if (!it) { $('#adderr').textContent = 'No client details found in there. Paste the whole message, down to the last line.'; $('#adderr').hidden = false; return; }
  const old = it.sample ? null : find(L, it);
  snap(old ? 'new details' : 'new client');
  if (old) { const said = it.package; old.intake = merge(it, old.intake); setPlan(old, old.pkg, old.pay); it = { ...it, package: said }; cur = old.id; } else { const p = K.newProject(it, B, day); L.push(p); cur = p.id; }
  save(!old ? 'Client added' : it.package !== old.pkg ? `Details updated. Their form says ${K.pkgOf(B, it.package).name}: change it under Plan if you agreed that` : 'Details updated'); $('#add').close(); $('#paste').value = ''; tab = 'steps'; location.hash = cur; draw(true);
}
document.addEventListener('click', async (e) => {
  const b = e.target.closest('button'); if (!b) return; const d = b.dataset, p = P();
  if (b.id === 'undo') { L = JSON.parse(undo).map(K.clean).filter(Boolean); b.remove(); save('Undone'); draw(); return; }
  if (b.id === 'addgo') return add(C.fromText($('#paste').value)); if (b.id === 'addx') return $('#add').close();
  if (d.open) { location.hash = d.open; return; }
  if (d.t) { tab = d.t; history.replaceState(null, '', `#${cur}/${tab}`); const y = scrollY; draw(); scrollTo(0, y); $('#t-' + tab).focus({ preventScroll: true }); return; }
  if (d.tick && p) { snap('step'); K.setStep(p, d.tick, true, day); save('Done'); draw(); return; }
  if (d.fdel && p) { snap('file removed'); p.files.splice(+d.fdel, 1); save(); draw(); return; }
  if (d.draft && p) { const m = K.draft(d.draft, p, B, link || await linkOf(p), ME.name, day); copy(m.body, 'Copied. Read it once, then send it.'); return; }
  switch (d.do) {
    case 'add': $('#adderr').hidden = true; $('#add').showModal(); break;
    case 'form': copy(new URL('../intake/', location.href).href, 'Form link copied'); break;
    case 'sample': L.push(sample(B, day)); L.push({ ...sample(B, day, 'build'), id: 'sample2' }); L[L.length - 1].intake.name = 'Sample Ridge Electric'; L[L.length - 1].intake.trade = 'electrician'; save(); draw(true); break;
    case 'link': copy(link || await linkOf(p), 'Private link copied'); break;
    case 'fill': copy(form || await formOf(p), 'Form link copied'); break;
    case 'see': location.href = link || await linkOf(p); break;
    case 'addf': p.files.push({ id: 'f' + Date.now().toString(36), name: 'New file', kind: 'doc', from: 'us', state: 'ready', url: '', d: day }); save(); draw(); { const x = $$('[data-k="name"]').pop(); x.focus(); x.select(); } break;
    case 'table': { snap('table'); const n = K.pasteMonths(p, $('#table').value); if (n) { mon = K.monthsOf(p).pop(); save(`${n} ${n === 1 ? 'month' : 'months'} put in`); draw(); } else toast('No months found. The first line needs the word month.'); break; }
    case 'ics': download(C.slug(p.intake.name) + '-dates.ics', K.ics(p, B, day), 'text/calendar'); break;
    case 'ifile': download(C.fileName(p.intake), C.toFile(p.intake)); toast('Client file saved'); break;
    case 'icopy': copy(C.toFile(p.intake), 'Client file copied'); break;
    case 'raw': { const it = C.fromText($('#raw').value); if (!it) { $('#rawerr').textContent = 'That text is not complete: a quote, comma or bracket is missing.'; $('#rawerr').hidden = false; break; } snap('details'); p.intake = it; setPlan(p, B.packages.some((k) => k.id === it.package) ? it.package : p.pkg, it.package === p.pkg && it.pay !== 'none' ? p.pay : it.pay === 'none' ? 'no_upfront' : 'standard'); save('Details saved'); draw(); break; }
    case 'del': snap(`${p.intake.name} removed`); L = L.filter((x) => x !== p); cur = ''; save(); location.hash = ''; draw(true); break;
    case 'backup': download(`clients-backup-${day}.json`, JSON.stringify({ v: 1, kind: 'agency-clients', day, list: L }, null, 1)); toast('Backup saved'); break;
    default:
  }
});
document.addEventListener('change', async (e) => {
  const t = e.target, d = t.dataset, p = P();
  if (t.id === 'addfile' || t.id === 'restore') {
    const f = t.files[0]; t.value = ''; if (!f || f.size > 5e6) return; const text = await f.text();
    if (t.id === 'addfile') return add(C.fromText(text));
    try { const j = JSON.parse(text), got = (j.list || []).map(K.clean).filter(Boolean); if (!got.length) throw new Error('empty'); snap('backup'); for (const x of got) { const i = L.findIndex((y) => y.id === x.id); if (i < 0) L.push(x); else L[i] = x; } broken = false; save(`${got.length} ${got.length === 1 ? 'client' : 'clients'} back`); draw(); } catch { toast('That is not a client backup'); } return;
  }
  if (!p) return;
  const y = scrollY, re = (sel) => { draw(); scrollTo(0, y); const x = sel && $(sel); if (x) x.focus({ preventScroll: true }); };
  if (d.step) { snap('step'); K.setStep(p, d.step, t.checked, day); save(); re(`[data-step="${d.step}"]`); } else if (d.when) { if (K.isDay(t.value)) { p.done[d.when] = t.value; if (d.when === 'deposit') p.start = t.value; save('Date saved'); re(); } } else if (d.link) { const u = K.safeUrl(t.value); if (t.value && !u) toast('That link does not look right'); else { p.links[d.link] = u; t.value = u; save('Link saved'); } } else if (d.fi) { const f = p.files[+d.fi]; if (d.k === 'url') { const u = K.safeUrl(t.value); if (t.value && !u) { toast('That link does not look right'); return; } f.url = u; t.value = u; } else f[d.k] = t.value; f.d = day; save('Saved'); } else if (d.p) { if (d.p === 'domain_renews') { p.domain_renews = K.isDay(t.value) ? t.value : ''; save('Date saved'); re(); } else { p[d.p] = t.value.trim(); save('Saved'); } } else if (d.m) {
    const v = {}; $$('[data-m]').forEach((x) => { v[x.dataset.m] = x.value; });
    if (K.METRICS.some((k) => k.id === d.m) || d.m === 'rating') { if (t.value.trim() && (K.num(t.value) === null || (d.m === 'rating' && (K.num(t.value) < 1 || K.num(t.value) > 5)))) toast(d.m === 'rating' ? 'A rating is between 1 and 5' : 'Only numbers here'); }
    K.setMonth(p, mon, v); save(); chart(p); } else if (t.id === 'mon') { mon = t.value; re('#mon'); } else if (t.id === 'pkg') { snap('package'); const [a, c] = t.value.split('|'); setPlan(p, a, c); save('Package changed'); re('#pkg'); }
});
app.addEventListener('keydown', (e) => { if (e.target.getAttribute('role') !== 'tab' || !['ArrowLeft', 'ArrowRight'].includes(e.key)) return; const i = TABS.findIndex((x) => x[0] === tab); tab = TABS[(i + (e.key === 'ArrowRight' ? 1 : TABS.length - 1)) % TABS.length][0]; draw(); $('#t-' + tab).focus({ preventScroll: true }); });
$('#up').addEventListener('click', (e) => { if (cur) { e.preventDefault(); location.hash = ''; } });
addEventListener('hashchange', route);
addEventListener('storage', (e) => { if (e.key === KEY) { L = []; load(); draw(); } });
(async () => {
  try { [B, ME] = await Promise.all([getJSON('book.json'), brand()]); } catch { app.innerHTML = '<section class="open"><h1>No connection</h1><p class="soft">Your clients are safe on this phone. Check your signal and open this page again.</p></section>'; return; }
  try { const S = (await getJSON('../sections.json')).sections; tools = ['close', 'offers', 'make', 'seo', 'ads', 'reviews', 'email', 'social', 'ops'].map((k) => S[k]).filter((x) => x && x.live); } catch { tools = []; }   // the same switches as Agency HQ
  if (!ME.name) try { const n = String((JSON.parse(localStorage.getItem('agency.close.v1') || '{}').me || {}).name || '').trim(); if (n) ME = { ...ME, name: n.slice(0, 80) }; } catch { /* the closing room has no name yet */ }   // typed there once, used here too
  load(); route();
})();
