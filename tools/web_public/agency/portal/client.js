// THE CLIENT'S PAGE. The whole project sits behind the # of their private link (never sent to a server). Read only; answers go out through
// their own mail or message app. #p=<project> = a client, #sample = the made-up one, nothing = how to get in.
import { $, esc, getJSON, brand, themeButton, copy, download, toast, sitePhone, bars } from './kit.js?v=1';
import * as K from './clientcore.js?v=1';
import { cleanPhone } from '../intake/intakecore.js?v=1';
import { sample } from './sample.js?v=1';

const app = $('#app'), OK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>';
let P = null, B = null, ME = { name: '', phone: '', email: '' }, tab = '', month = '', metric = 'calls', said = '';
themeButton($('#theme'));
const day = K.today();

function answer(subject, main) {   // one way to answer, whatever the agency has filled in
  if (ME.email) return `<a class="btn ${main ? 'main' : ''}" href="mailto:${encodeURIComponent(ME.email)}?subject=${encodeURIComponent(`${subject}: ${P.intake.name}`)}">Answer by email</a>`;
  if (ME.phone) return `<a class="btn ${main ? 'main' : ''}" href="sms:+1${ME.phone}">Answer by text</a>`;
  return '';
}
// what they write back: their words, sent from their own phone
const ASKS = { changes: ['What should we change?', 'Say what and where, one thing per line.', 'Looks good, go on', 'the site looks good. Please go on.'], asks: ['Your review request', 'Tell us how you want it to sound.', 'The wording is fine', 'the review request is fine. You may use it.'], domain: ['Where did you buy your web address?', 'For example GoDaddy or Squarespace. Never send a password.', '', ''], photos: ['Anything we should know about the photos?', 'Which one goes on top, for example.', '', ''] };
function reply(t) {
  const a = !t.live && t.now && ASKS[t.now.id]; if (!a) return '';
  return `<div class="ask"><label for="say"><h2>${a[0]}</h2><span class="soft">${a[1]}</span></label><textarea id="say" maxlength="2000">${esc(said)}</textarea><div class="row"><button class="btn${P.links.draft || (t.waiting === 'you' && (ME.email || ME.phone)) ? '' : ' main'}" id="saysend" type="button">Send my answer</button>${a[2] ? `<button class="btn" id="sayok" type="button">${a[2]}</button>` : ''}</div></div>`;
}
async function sendBack(text) {
  const msg = `${P.intake.name}: ${text}`;
  if (ME.email) location.href = `mailto:${encodeURIComponent(ME.email)}?subject=${encodeURIComponent('Website: ' + P.intake.name)}&body=${encodeURIComponent(msg)}`;
  else if (ME.phone) location.href = `sms:+1${ME.phone}?&body=${encodeURIComponent(msg)}`;
  else if (navigator.share && matchMedia('(pointer:coarse)').matches) { try { await navigator.share({ text: msg }); } catch { /* closed again */ } } else copy(msg, 'Copied. Paste it into a message to us.');
}
function project(t) {
  return `<section class="pane split"><div class="col">${reply(t)}<h2>Steps</h2>${t.shiftLine ? `<p class="soft">${esc(t.shiftLine)}</p>` : ''}
<ol class="list">${t.rows.map((r) => `<li class="${r.done ? 'done' : t.now && r.id === t.now.id ? 'now' : ''}"><span class="dot">${r.done ? OK : ''}</span><div><h3>${esc(r.title)}</h3>${r.done ? '' : `<p>${esc(r.line)}</p>${r.who === 'you' ? '<span class="tag">From you</span>' : ''}`}</div>
<span class="when">${r.done ? 'Done ' + K.niceDay(r.done) : r.due ? K.weekDay(r.due) : ''}</span></li>`).join('')}</ol></div>
<div class="col"><h2>How we work together</h2><ul class="plain"><li>You see every page on a private link before anyone else does.</li><li>${B.revision_rounds} rounds of changes are included. Anything bigger gets a price first, in writing.</li><li>Your words, photos, logo and web address belong to you, always.</li></ul></div></section>`;
}
function files() {
  const row = (f) => `<li><div><h3>${esc(f.name)}</h3><p class="small soft">${f.from === 'you' ? 'From you' : 'From us'}${f.d ? ', ' + K.niceDay(f.d) : ''}</p></div>${f.url ? `<a class="btn sm" href="${esc(f.url)}" target="_blank" rel="noopener noreferrer">Open</a>`
    : `<span class="tag ${f.state === 'need' ? 'need' : f.state === 'in' || f.state === 'ok' ? 'good' : ''}">${K.FILE_STATES[f.state]}</span>`}</li>`;
  const need = P.files.filter((f) => f.state === 'need'), rest = P.files.filter((f) => f.state !== 'need');
  const links = [P.links.site && ['Your website', P.links.site], P.links.draft && ['First draft', P.links.draft]].filter(Boolean).map(([n, u]) => ({ name: n, url: u, from: 'us', state: 'ready', d: '' }));
  return `<section class="pane split"><div class="col"><h2>${need.length ? 'What we still need' : 'Nothing missing from you'}</h2>${need.length ? `<ul class="files">${need.map(row).join('')}</ul><p class="soft small">Send them the way you usually write to us. Only photos you took or may use.</p>${answer('Files')}` : '<p class="soft">We have everything we asked for.</p>'}</div>
<div class="col"><h2>In the folder</h2>${rest.length + links.length ? `<ul class="files">${[...links, ...rest].map(row).join('')}</ul>` : '<p class="soft">Files show up here as they come in.</p>'}</div></section>`;
}
function reportPane() {
  const r = K.report(P, B, month);
  if (r.empty) return `<section class="pane"><h2>No report yet</h2><p class="soft">${esc(r.line)}</p><p class="soft">It will show calls, messages, directions, website visits and reviews: real numbers only, copied from your Google profile and your website.</p></section>`;
  const have = K.METRICS.filter((k) => r.series[k.id].some((x) => x.v !== null)); if (!have.some((k) => k.id === metric)) metric = (have[0] || K.METRICS[0]).id;
  const k = K.METRICS.find((x) => x.id === metric);
  return `<section class="pane rep">${r.months.length > 1 ? `<div class="chips" role="group" aria-label="Month">${r.months.slice(-6).map((m) => `<button class="chip" data-m="${m}" aria-pressed="${m === r.m}">${K.niceMonth(m, true)}${m.slice(0, 4) === r.m.slice(0, 4) ? '' : ' ' + m.slice(0, 4)}</button>`).join('')}</div>` : ''}
<div><p class="soft">${esc(P.intake.name)}, ${esc(r.title)}</p><h2 class="big">${esc(r.head)}</h2><p class="soft" style="margin-top:8px">${esc(r.line)}</p></div>
<dl class="facts">${r.rows.map((x) => `<div><dt>${esc(x.label)}</dt><dd><b class="num${x.v === null ? ' none' : ''}">${x.v === null ? 'Not entered' : x.v.toLocaleString('en-US')}</b><span>${x.v === null ? '' : esc(x.words)}${x.id === 'reviews' && r.rating !== null ? `<br>${r.rating.toFixed(1)} out of 5` : ''}</span></dd></div>`).join('')}</dl>
<div><h2>${esc(k.label)}, month by month</h2>${have.length > 1 ? `<div class="chips" style="margin-top:16px" role="group" aria-label="Chart">${have.map((x) => `<button class="chip" data-k="${x.id}" aria-pressed="${x.id === metric}">${esc(x.label)}</button>`).join('')}</div>` : ''}<div class="chart" id="chart"></div>
<details><summary>See the numbers as a table</summary><table><thead><tr><th scope="col">Month</th>${have.map((x) => `<th scope="col">${esc(x.label.replace('Google r', 'R').replace('Website v', 'V'))}</th>`).join('')}</tr></thead><tbody>${r.series.calls.map((x, i) => `<tr><td>${K.niceMonth(x.m, true)}</td>${have.map((y) => { const v = r.series[y.id][i].v; return `<td>${v === null ? '-' : v.toLocaleString('en-US')}</td>`; }).join('')}</tr>`).join('')}</tbody></table></details></div>
${r.did.length || r.next.length ? `<div class="duo2">${[['What we did', r.did], ['Next month', r.next]].filter((x) => x[1].length).map(([h, l]) => `<div><h2>${h}</h2><ul class="plain">${l.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>`).join('')}</div>` : ''}
<p class="soft small">${r.cost ? `${K.usd(r.cost.per)} for each call or message this month (${esc(r.cost.line)}). ` : ''}The numbers were copied by hand from your Google profile and your website. A call here is a tap on the call button. We cannot see which calls became customers: you can.</p>
${r.soFar ? `<p class="note">${esc(r.soFar.line)}</p>` : ''}
<div class="row"><button class="btn" id="print" type="button">Save as PDF or print</button></div></section>`;
}
function planPane() {
  const w = K.planWords(P, B), rs = K.renewals(P, B, day).filter((r) => r.days >= 0);
  return `<section class="pane split"><div class="col"><h2>${esc(w.name)}</h2><p>${esc(w.pay)}</p><ul class="plain">${w.includes.map((x) => `<li>${esc(x)}</li>`).join('')}</ul><p class="soft">${esc(w.own)}</p></div>
<div class="col"><h2>Dates to know</h2>${rs.length ? `<ul class="files">${rs.map((r) => `<li><div><h3>${esc(r.title)}</h3><p class="small soft">${esc(r.line)}</p></div><span class="small soft" style="white-space:nowrap">${K.niceDay(r.date, true)}</span></li>`).join('')}</ul><button class="btn" id="ics" type="button">Add to my calendar</button>` : '<p class="soft">Renewal dates start on launch day and show up here.</p>'}</div></section>`;
}

const TABS = [['project', 'Project', () => project(K.tracker(P, B, day))], ['files', 'Files', files], ['report', 'Report', reportPane], ['plan', 'Plan', planPane]];
function draw(keep) {
  const t = K.tracker(P, B, day), it = P.intake, y = scrollY;
  if (!tab) tab = t.live && K.monthsOf(P).length ? 'report' : 'project';
  document.title = `${it.name}: website project`;
  const mine = !t.live && t.waiting === 'you', open = t.live && P.links.site ? ['Open your site', P.links.site] : !t.live && P.links.draft ? ['Open the draft', P.links.draft] : null;
  app.innerHTML = `${P.sample ? '<p class="sample">Sample: a made-up business with made-up numbers, so you can see how your page will look.</p>' : ''}<section class="top${t.live ? ' live' : ''}"><div class="say"><p class="soft">${esc(it.name)}</p><h1>${esc(t.head)}</h1><p class="line">${esc(t.line)}</p>
<div class="steps" role="img" aria-label="${t.n} of ${t.total} steps done">${t.rows.map((r) => `<i class="${r.done ? 'on' : t.now && r.id === t.now.id ? 'now' : ''}"></i>`).join('')}</div><p class="count">${t.n} of ${t.total} steps done${P.asof ? `, as of ${K.niceDay(P.asof)}` : ''}</p>${P.msg ? `<p class="note">${esc(P.msg)}</p>` : ''}
<div class="btnrow">${open ? `<a class="btn main" href="${esc(open[1])}" target="_blank" rel="noopener noreferrer">${open[0]}</a>` : ''}${mine ? answer(t.now.title, !open) : ''}</div></div>
<div class="stage">${sitePhone(it, t.build, { real: true })}</div></section>
<div class="tabs" role="tablist" aria-label="Your project">${TABS.map(([id, n]) => `<button role="tab" type="button" id="t-${id}" aria-controls="pane" aria-selected="${id === tab}" tabindex="${id === tab ? 0 : -1}" data-t="${id}">${n}</button>`).join('')}</div>
<div id="pane" role="tabpanel" aria-labelledby="t-${tab}">${TABS.find((x) => x[0] === tab)[2]()}</div>
<footer class="foot"><p>${ME.name ? esc(ME.name) + '. ' : ''}This page is private: anyone who has the link can open it. We send a new link when something changes.</p>${ME.phone ? `<a class="btn quiet sm" href="tel:+1${ME.phone}">Call ${cleanPhone(ME.phone)}</a>` : ''}${ME.email ? `<a class="btn quiet sm" href="mailto:${esc(ME.email)}">${esc(ME.email)}</a>` : ''}</footer>`;
  if (tab === 'report') { const r = K.report(P, B, month), c = $('#chart'); if (c) bars(c, r.series[metric], K.METRICS.find((k) => k.id === metric).label); }
  if (keep) scrollTo(0, y);
}
app.addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  const again = (sel) => { draw(true); const x = $(sel); if (x) x.focus({ preventScroll: true }); };
  if (b.dataset.t) { tab = b.dataset.t; again('#t-' + tab); } else if (b.dataset.m) { month = b.dataset.m; again(`[data-m="${month}"]`); } else if (b.dataset.k) { metric = b.dataset.k; again(`[data-k="${metric}"]`); } else if (b.id === 'print') print(); else if (b.id === 'sayok') { const t = K.tracker(P, B, day); if (t.now && ASKS[t.now.id]) sendBack(ASKS[t.now.id][3]); } else if (b.id === 'saysend') { if (said.trim()) sendBack('\n' + said.trim()); else { toast('Write your answer first'); $('#say').focus(); } }
  else if (b.id === 'ics') download('website-dates.ics', K.ics(P, B, day), 'text/calendar'); else if (b.id === 'sample') location.hash = 'sample';
});
app.addEventListener('input', (e) => { if (e.target.id === 'say') said = e.target.value; });
app.addEventListener('keydown', (e) => {
  if (e.target.getAttribute('role') !== 'tab' || !['ArrowLeft', 'ArrowRight'].includes(e.key)) return;
  const i = TABS.findIndex((x) => x[0] === tab), n = (i + (e.key === 'ArrowRight' ? 1 : TABS.length - 1)) % TABS.length; tab = TABS[n][0]; draw(true); $('#t-' + tab).focus({ preventScroll: true });
});
const door = (h, p) => { document.title = 'Your website project'; app.innerHTML = `<section class="open"><h1>${h}</h1><p class="soft">${p}</p><button class="btn" id="sample" type="button">See a sample page</button></section>`; };
async function open() {
  tab = ''; month = ''; const h = location.hash.slice(1), m = /(?:^|&)p=([^&]+)/.exec(h);
  if (h === 'sample' || h.startsWith('sample-')) P = sample(B, day, h.slice(7));
  else if (m) P = await K.decode(m[1]); else { P = null; return door('Open the link we sent you', 'Your project page is inside your private link. Tap it again in the message we sent, and this page fills in.'); }
  if (!P) return door('This link is not complete', 'Part of it got lost on the way. Tap it in the original message instead of typing it, or ask us to send it again.');
  draw();
}
(async () => {
  try { [B, ME] = await Promise.all([getJSON('book.json'), brand()]); } catch { app.innerHTML = '<section class="open"><h1>No connection</h1><p class="soft">Check your signal, then open the link again.</p></section>'; return; }
  if (ME.name) $('#who').textContent = ME.name;
  await open(); addEventListener('hashchange', open);
})();
