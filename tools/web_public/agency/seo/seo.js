/* SEO SERVICE, the page (a-seo 2026-12-26). Five steps: Check, Searches, Pages, Profile, Report. Everything stays on this device (seostore.js); nothing is sent. */
import * as C from './seocore.js?v=1';
import { reportHtml, NUMBERS } from './seoreport.js?v=1';
import { load, save, cur, look, putPage, today } from './seostore.js?v=1';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], e = C.esc, panel = $('#panel'), dlg = $('#dlg'), toast = $('#toast');
let tab = 'check', side = 'before', pick = 'home', at = -1, L = null, tt = 0;
const say = (s) => { toast.textContent = s; toast.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => toast.classList.remove('on'), 2000); };
const keep = () => { if (!save()) say('This phone is not saving. Check storage.'); };
const file = (name, text, type = 'text/plain') => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: type + ';charset=utf-8' })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); };
async function copy(s) { try { await navigator.clipboard.writeText(s); say('Copied'); } catch (x) { const t = document.createElement('textarea'); t.value = s; (dlg.open ? dlg : document.body).appendChild(t); t.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (y) { /* */ } t.remove(); say(ok ? 'Copied' : 'Could not copy. Press and hold the text.'); } }
const words = []; const cp = (label, text, cls = '') => { words.push(text); return `<button type="button" class="copy ${cls}" data-copy="${words.length - 1}"><small>${e(label)}</small><span>${e(text)}</span><em>Copy</em></button>`; };
const base = () => C.slug(cur().biz.name) || 'client';
const mark = (ok) => ok === 1 ? '<svg viewBox="0 0 20 20" role="img" aria-label="Good"><circle cx="10" cy="10" r="9" fill="var(--ok)"/><path d="M6 10.4 8.8 13 14 7.4" fill="none" stroke="var(--bg)" stroke-width="2"/></svg>' : ok ? '<svg viewBox="0 0 20 20" role="img" aria-label="Half"><circle cx="10" cy="10" r="8" fill="none" stroke="var(--mut)" stroke-width="2"/><path d="M10 2a8 8 0 0 0 0 16z" fill="var(--mut)"/></svg>' : '<svg viewBox="0 0 20 20" role="img" aria-label="Missing"><circle cx="10" cy="10" r="8" fill="none" stroke="var(--bad)" stroke-width="2"/><path d="M7 7l6 6M13 7l-6 6" stroke="var(--bad)" stroke-width="2"/></svg>';

function head() { const b = C.biz(cur().biz); $('#wname').textContent = b.name; $('#wline').textContent = (b.sample ? 'Made-up sample: ' + b.T.label.toLowerCase() : b.T.label) + (b.town ? ' in ' + b.town : ''); }
async function draw() {
  head(); $$('.tabs button').forEach((t) => { const on = t.dataset.t === tab; t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; }); panel.setAttribute('aria-labelledby', 't-' + tab);
  const want = tab, id = load().cur; if (!L || L.id !== id) { const l = await look(id); L = { ...l, id }; if (tab !== want || load().cur !== id) return draw(); }
  words.length = 0; panel.innerHTML = VIEW[tab](); wire();
}
const again = () => { L = null; return draw(); };

/* ---------- 1. the check */
const shown = () => (side === 'before' ? L.A : L.end), line = (a) => a.checks.filter((c) => c.ok !== null);
function sayAt() { const c = line(shown())[at]; return c ? `<b>${e(c.name)}.</b> ${e(c.ok === 1 ? c.saw || 'Good.' : c.saw + (/[.!?”"]$/.test(c.saw) ? ' ' : '. ') + c.fix)}` : ''; }
function result(a) { const b = C.biz(cur().biz); return `<small>${e(b.domain || 'their-domain.com')}</small><b>${e(a.title ? (a.title.length > 62 ? a.title.slice(0, 60) + '…' : a.title) : 'Untitled page')}</b><p>${e(a.desc ? (a.desc.length > 158 ? a.desc.slice(0, 156) + '…' : a.desc) : 'No description. Google picks a line from the page by itself.')}</p>`; }
const VIEW = {
  check() {
    const b = C.biz(cur().biz);
    if (!L.before) return `<div class="empty"><h2>Check ${e(b.name)}’s home page</h2><p class="sub">You get a score, what a searcher sees, what is wrong, and a corrected copy.</p><div class="row"><button type="button" class="btn p" data-do="add">Add their page</button></div></div>`;
    if (at < 0) at = Math.max(0, line(L.A).indexOf(C.worst(L.A, 1)[0])); const a = shown(), after = L.kind === 'live' ? 'Now' : 'With the fixes', w = C.worst(a, 5), fixed = new Set(C.compare(L.A, L.copy).fixed.map((c) => c.id));
    const warn = a.empty ? 'This page has no words in it. It may draw itself with scripts: open it, wait, save it again.' : a.foreign ? 'This page does not look English. The checks only know English words, so read the score with care.' : ''; return `${warn ? `<p class="warn">${warn}</p>` : ''}<div class="hero"><div class="l"><div class="score"><span class="n" id="n">${a.score}</span><p><b id="nl">${side === 'before' ? 'of 100 today' : L.kind === 'live' ? 'of 100 now' : 'of 100, ready on a copy'}</b><span id="nl2">${a.pass} of ${a.of} checks passed</span></p></div>
<div class="seg" role="group" aria-label="Which version"><button type="button" data-side="before" aria-pressed="${side === 'before'}">Before</button><button type="button" data-side="after" aria-pressed="${side !== 'before'}">${after}</button></div>
<div class="res" id="res" aria-label="What a searcher sees">${result(a)}</div></div>
<div class="r"><div class="sky" id="sky">${line(a).map((c, i) => `<i class="${i === at ? 'on' : ''}" style="--h:${28 + c.w * 7.2}%;--v:${c.ok}"></i>`).join('')}<input type="range" min="0" max="${line(a).length - 1}" value="${at}" aria-label="Walk through the checks" aria-valuetext="${e(line(a)[at]?.name || '')}"></div><p class="say" id="say">${sayAt()}</p>
<div class="row" style="margin:0">${b.sample ? '<button type="button" class="btn p" data-do="new">Check a real business</button>' : '<button type="button" class="btn p" data-go="report">Make the report</button>'}${b.sample ? '' : '<button type="button" class="btn" data-do="add">Check it again</button>'}<button type="button" class="btn" data-do="fixed">Get the corrected copy</button></div></div></div>
<div class="cols"><div><h2 class="gap">${side === 'before' ? 'Fix these first' : 'Still to do'}</h2><ul class="list">${w.map((c) => `<li><b>${e(c.name)}${a.blocked || !c.gain ? '' : `<i class="gain">+${c.gain}</i>`}</b><p>${e(c.saw)}</p><p class="fix">${e(c.fix)}</p>${side === 'before' && fixed.has(c.id) ? '<span class="tag">Done in the copy</span>' : ''}</li>`).join('') || '<li><b>Nothing left on this page</b></li>'}</ul></div>
<div>${L.all && side === 'before' ? `<h2 class="gap">All ${L.all.rows.length} pages together</h2><ul class="list">${L.all.issues.map((c) => `<li><b>${e(c.name)}</b><p>${e(c.saw)}</p><p class="fix">${e(c.fix)}</p></li>`).join('') || '<li><b>No clashes between their pages</b></li>'}</ul>` : ''}<h2 class="gap" style="margin-bottom:8px">Every check</h2>${a.groups.map((g) => `<details><summary><span>${e(g.name)}</span><span>${g.score == null ? 'none' : g.score + ' of 100'}</span></summary><div class="in">${a.checks.filter((c) => c.g === g.id && c.ok !== null).map((c) => `<div class="chk">${mark(c.ok)}<div><b>${e(c.name)}</b><p>${e(c.saw)}</p></div></div>`).join('')}</div></details>`).join('')}
<p class="sub" style="margin-top:16px;font-size:.9375rem">Our own score, not Google’s. It reads the page file, not the speed.</p><a class="lnk" href="../audit/">See the speed checks</a></div></div>`;
  },
  /* ---------- 2. the searches: main street */
  searches() {
    const c = cur(), P = C.pagePlan(c.biz), S = C.searches(c.biz, c.console), built = c.built || {}, my = (id) => S.filter((s) => s.page === id); if (!P.some((p) => p.id === pick)) pick = 'home';
    const top = 90 - Math.max(...P.map((x) => { const n = my(x.id).length; return 14 + Math.max(1, Math.ceil(n / (n > 8 ? 3 : 2))) * 11 + (x.kind === 'town' ? 13 : 4); })), p = P.find((x) => x.id === pick), list = my(pick), lit = P.filter((x) => built[x.id]), W = { 5: 'needs it now', 4: 'ready to call', 3: 'comparing', 2: 'asking' }, real = (c.console || []).length;
    return `<h2>${lit.length ? `${lit.reduce((n, x) => n + my(x.id).length, 0)} of ${S.length} searches have a page` : `${S.length} searches, ${P.length} pages to answer them`}</h2><p class="sub">Each building is a page. Each window is a search it answers. Mark a page as live and its lights go on.</p>
<div class="street" style="--c:${P.length > 7 ? Math.min(7, Math.ceil(P.length / 2)) : P.length};--d:${Math.min(12, P.length)}">${P.map((x, i) => building(top, x, my(x.id).length, i + 1, built[x.id])).join('')}</div>
<div class="pick"><div><h2>${e(p.name)}</h2><p class="sub" style="margin:0">${p.kind === 'town' ? 'Only with a real job there to show.' : p.first ? 'Build this one first.' : 'Build this one later.'}</p></div><button type="button" class="btn" data-built="${e(p.id)}" aria-pressed="${!!built[p.id]}">${built[p.id] ? 'Live' : 'Mark as live'}</button></div>
<ul class="qs">${list.map((s) => `<li><b>${e(s.q)}</b><span>${s.seen != null ? `seen ${Number(s.seen).toLocaleString('en-US')}${s.pos ? ', place ' + Math.round(s.pos) : ''}` : s.kind === 'by name' ? 'by name' : W[s.rank]}</span></li>`).join('') || '<li><b>People reach this page from the others</b></li>'}</ul>
<div class="row"><label class="btn file">${real ? 'Update the real numbers' : 'Add real numbers'}<input type="file" id="gsc" accept=".csv,.tsv,.txt,text/csv"></label><button type="button" class="btn" data-do="csv">Download the list</button></div>
<p class="sub" style="margin-top:16px;font-size:.9375rem">${real ? `${real} searches from their Search Console.` : 'No search volumes are shown because we do not have them. The client’s Search Console has the real ones: Performance, Export, Queries.csv.'}</p>`;
  },
  /* ---------- 3. the pages */
  pages() {
    const c = cur(), P = C.pagePlan(c.biz), first = P.filter((p) => p.first), later = P.filter((p) => !p.first), miss = C.schemaMissing(c.biz);
    const one = (p) => `<details><summary><span>${e(p.name)}</span><span>${p.searches.length ? p.searches.length + ' searches' : e(p.path)}</span></summary><div class="in">${cp('Title, ' + p.title.length + ' letters', p.title)}${cp('Description, ' + p.desc.length + ' letters', p.desc)}${cp('Headline', p.h1)}${cp('Parts of the page', p.parts.join('\n'))}${p.ask.length ? cp(`Questions people ask${p.ask.some(C.answerFor) ? ', draft answers for them to check' : ''}`, C.askText(p.ask)) : ''}<p class="sub" style="margin:8px 0 0">Address ${e(p.path)}. You need: ${e(p.needs.join('. '))}.</p></div></details>`;
    return `<h2>Build these ${first.length} first</h2><p class="sub">Titles and words are ready. Tap a page, then tap to copy.</p>${first.map(one).join('')}${later.length ? `<h2 class="gap" style="margin-bottom:8px">Later</h2>${later.map(one).join('')}` : ''}
<h2 class="gap">Facts for Google</h2><p class="sub">${miss.length ? 'Still missing: ' + e(miss.join(', ')) + '. Add them under Change.' : 'Complete. It goes in the head of every page.'} Show the same facts on the page itself.</p>${cp('Paste before </head>', C.schemaTag(c.biz), 'code')}
<div class="row"><button type="button" class="btn" data-do="sitemap">Sitemap file</button><button type="button" class="btn" data-do="robots">Robots file</button><button type="button" class="btn" data-do="plan">Whole plan</button></div>`;
  },
  /* ---------- 4. the Google profile */
  profile() {
    const c = cur(), t = c.ticks || {}, d = C.profileDone(t), T = C.profileText(c.biz);
    return `<h2>${d.n} of ${d.of} steps done</h2><div class="meter" role="img" aria-label="${d.pct} percent"><i style="--v:${d.pct / 100}"></i></div>${d.next ? `<div class="next"><small>Next, ${d.next[4]} min${d.next[3] === 'client' ? ', the client does this' : ''}</small><b>${e(d.next[1])}</b><p>${e(d.next[2])}</p></div>` : '<div class="next"><b>The profile is complete</b><p>Come back on the first of the month: photos, a post, replies.</p></div>'}
${C.PROFILE.map((g) => `<h2 class="gap" style="margin-bottom:8px">${e(g.g)}</h2>${g.items.map(([id, name, why, who, min, key]) => `<div class="tick ${t[id] ? 'done' : ''}"><label><input type="checkbox" data-tick="${id}" ${t[id] ? 'checked' : ''} aria-label="${e(name)}"></label><div><h3>${e(name)}</h3><p>${e(why)}${who === 'client' ? ' The client does this.' : ''}</p>${key && T[key] ? cp('Ready to paste', T[key]) : ''}</div></div>`).join('')}`).join('')}`;
  },
  /* ---------- 5. the report */
  report() {
    const s = load(), c = cur(), n = c.numbers || {}; if (!L.before) return VIEW.check(); const R = C.roadmap(c.biz, L.end, c), hrs = (m) => (m < 60 ? m + ' min' : 'about ' + Math.round(m / 30) / 2 + ' hours');
    return `<h2>${L.A.score} to ${L.end.score}, ready to show</h2><p class="sub">${L.kind === 'live' ? 'Measured on the page you saved after the work.' : 'The second number is a corrected copy. When the new page is live, save it and add it here for the real one.'}</p>
<div class="row" style="margin:0 0 32px"><a class="btn p" href="report.html">Open the report</a><button type="button" class="btn" data-do="report">Download it</button><button type="button" class="btn" data-do="after">${L.kind === 'live' ? 'Replace the new page' : 'Add the new page'}</button></div>
<div class="cols t"><div><div class="f"><label>Your agency name on the report<input id="ag" maxlength="60" autocomplete="off" value="${e(s.agency || '')}"></label><label>Date of the first check<input id="bw" type="date" max="${today()}" value="${e(c.beforeWhen || today())}"></label></div></div>
<div><h2 class="gap" style="margin-bottom:12px">Their real numbers</h2><table class="nums"><thead><tr><th>A month</th><th>Before</th><th>Now</th></tr></thead><tbody>${NUMBERS.map(([k, name]) => `<tr><td>${e(name)}</td>${[0, 1].map((i) => `<td><input type="number" inputmode="numeric" min="0" data-num="${k}${i}" value="${e(n[k + i] ?? '')}" aria-label="${e(name)}, ${i ? 'now' : 'before'}"></td>`).join('')}</tr>`).join('')}</tbody></table><p class="sub" style="margin-top:12px;font-size:.9375rem">From the Performance tab of their Google profile. A row left empty stays out of the report.</p></div></div>
<div class="cols"><div><h2 class="gap">Three months of work</h2><p class="sub">All of it takes ${hrs(R.reduce((n, m) => n + m.min, 0))}, our estimate. The report shows the steps, not the hours.</p>${R.map((m) => `<details><summary><span>${m.name}</span><span>${hrs(m.min)}</span></summary><div class="in"><ul class="qs" style="margin:0">${m.items.map((i) => `<li><b>${e(i.t)}</b><span>${i.min} min</span></li>`).join('')}</ul></div></details>`).join('')}</div>
<div><h2 class="gap">A note to go with it</h2><p class="sub">For someone who asked for the check. You send it.</p>${cp('Message', C.note(c.biz, L.A, s.agency))}<a class="btn" style="width:100%;margin-top:16px" href="offer.html">Open the “what you get” sheet</a></div></div>`;
  }
};
/* a building: windows = searches, 2 or 3 across; home has an awning, towns have a pitched roof */
function building(top, p, n, i, lit) {
  const c = n > 8 ? 3 : 2, rows = Math.max(1, Math.ceil(n / c)), fw = 30, gx = (fw - 4) / c, h = 14 + rows * 11, y = 92 - h, s = 8; let w = '';
  for (let k = 0; k < n && k < 24; k++) w += `<rect class="w" x="${(4 + (k % c) * gx + 1).toFixed(1)}" y="${y + 5 + Math.floor(k / c) * 11}" width="${(gx - 3).toFixed(1)}" height="7" rx="1"/>`;
  const roof = p.kind === 'town' ? `<path class="rf" d="M2 ${y}L17 ${y - 11}L32 ${y}Z"/><path class="sd" d="M32 ${y}L17 ${y - 11}L${17 + s} ${y - 11 - s / 2}L${32 + s} ${y - s / 2}Z"/>` : `<path class="rf" d="M2 ${y}l${s} -${s / 2}h${fw}l-${s} ${s / 2}z"/>`;
  return `<button type="button" class="bld ${lit ? 'lit' : ''}" data-pick="${e(p.id)}" aria-pressed="${p.id === pick}" aria-label="${e(p.name)}, ${n} searches${lit ? ', live' : ''}"><svg viewBox="0 ${top} 44 ${94 - top}" aria-hidden="true"><path class="sd" d="M32 ${y}l${s} -${s / 2}v${h - s / 2 + 4}l-${s} ${s / 2 - 4}z"/><rect class="fr" x="2" y="${y}" width="${fw}" height="${h}"/>${roof}${w}<rect class="dr" x="14" y="85" width="6" height="7"/><path class="gr" d="M0 92.5H44"/></svg><span>${i}</span></button>`;
}

/* ---------- taps */
function wire() {
  const r = $('#sky input'); if (r) r.oninput = () => { at = +r.value; $$('#sky i').forEach((x, i) => x.classList.toggle('on', i === at)); $('#say').innerHTML = sayAt(); r.setAttribute('aria-valuetext', line(shown())[at].name); };
  $$('[data-num]').forEach((x) => { x.onchange = () => { const c = cur(); c.numbers = c.numbers || {}; const v = x.value.trim(); if (v === '' || !(+v >= 0)) { delete c.numbers[x.dataset.num]; x.value = ''; } else c.numbers[x.dataset.num] = +v; keep(); }; });
  if ($('#ag')) { $('#ag').onchange = (x) => { load().agency = x.target.value.trim(); keep(); }; $('#bw').onchange = (x) => { cur().beforeWhen = x.target.value || today(); keep(); }; }
  if ($('#gsc')) $('#gsc').onchange = async (x) => { const f = x.target.files[0]; if (!f) return; const rows = C.readConsole(await f.text()); if (!rows.length) return say('No searches found. Use Queries.csv from the export.'); cur().console = rows.sort((a, b) => b.seen - a.seen).slice(0, 300); keep(); draw(); say(rows.length + ' searches added'); };
}
function flip(to) {   /* before / after without redrawing the bars, so they move */
  side = to; const a = shown(), l = line(a), n = $('#n'), from = +n.textContent, t0 = performance.now(), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const bars = $$('#sky i'); if (bars.length !== l.length) return draw(); bars.forEach((x, i) => x.style.setProperty('--v', l[i].ok));
  const step = (t) => { if (!n.isConnected) return; const k = still ? 1 : Math.min(1, (t - t0) / 350); n.textContent = Math.round(from + (a.score - from) * (1 - (1 - k) ** 3)); if (k < 1) requestAnimationFrame(step); else { const y = scrollY; draw().then(() => { scrollTo(0, y); $(`[data-side="${side}"]`)?.focus({ preventScroll: true }); }); } }; requestAnimationFrame(step);
  $$('[data-side]').forEach((x) => x.setAttribute('aria-pressed', x.dataset.side === to)); $('#res').innerHTML = result(a); $('#say').innerHTML = sayAt();
}
document.addEventListener('click', async (ev) => {
  const b = ev.target.closest('button,[data-do]'); if (!b) return; const d = b.dataset;
  if (d.t) return go(d.t); if (d.go) return go(d.go); if (d.side && d.side !== side) return flip(d.side); if (d.copy != null) return copy(words[+d.copy]);
  if (d.pick) { pick = d.pick; await draw(); return $(`[data-pick="${CSS.escape(pick)}"]`)?.focus({ preventScroll: true }); }
  if (d.built) { const c = cur(); c.built = c.built || {}; c.built[d.built] ? delete c.built[d.built] : (c.built[d.built] = today()); keep(); await draw(); return $('[data-built]')?.focus({ preventScroll: true }); }
  if (b.id === 'who') return clients();
  if (d.client) { load().cur = d.client; keep(); reset(); dlg.close(); return; }
  const biz = cur().biz; switch (d.do) {
    case 'close': return dlg.close();
    case 'new': return form(null);
    case 'edit': return form(load().cur);
    case 'add': return adder('before');
    case 'after': return adder('after');
    case 'del': return drop(b);
    case 'export': { const { biz: f, ...rest } = cur(); return file(base() + '-intake.json', JSON.stringify({ ...f, _seo: rest }, null, 1), 'application/json'); }
    case 'fixed': if (!L.fx.done.length) return say('Nothing to correct by itself'); file(base() + '-corrected.html', L.fx.html, 'text/html'); return say(L.fx.done.length + ' fixes in the copy');
    case 'csv': return file(base() + '-searches.csv', C.searchesCsv(biz, cur().console), 'text/csv');
    case 'sitemap': return file('sitemap.xml', C.sitemap(biz, true), 'application/xml');
    case 'robots': return file('robots.txt', C.robots(biz));
    case 'plan': return file(base() + '-page-plan.txt', C.pagePlan(biz).map((p) => `${p.name}  ${p.path}${p.first ? '  (first)' : ''}\nTitle: ${p.title}\nDescription: ${p.desc}\nHeadline: ${p.h1}\nParts: ${p.parts.join('; ')}\n${p.ask.length ? 'Questions (drafts, the client checks each one):\n' + C.askText(p.ask) + '\n' : ''}Needs: ${p.needs.join('; ')}\nSearches: ${p.searches.map((s) => s.q).join('; ')}\n`).join('\n'));
    case 'report': { const c = cur(); return file(base() + '-report.html', reportHtml({ biz, before: L.A, after: L.end, afterKind: L.kind, beforeWhen: (c.beforeWhen || today()) + 'T12:00:00', afterWhen: (L.kind === 'live' ? c.afterWhen || today() : today()) + 'T12:00:00', agency: load().agency, numbers: c.numbers, ticks: c.ticks, built: c.built, history: c.history, all: L.kind === 'copy' ? L.all : null }), 'text/html'); }
  }
});
document.addEventListener('change', (ev) => { const id = ev.target.dataset && ev.target.dataset.tick; if (!id) return; const c = cur(); c.ticks = c.ticks || {}; ev.target.checked ? (c.ticks[id] = today()) : delete c.ticks[id]; keep(); draw().then(() => $(`[data-tick="${id}"]`)?.focus({ preventScroll: true })); });
$('.tabs').addEventListener('keydown', (ev) => { const k = { ArrowRight: 1, ArrowLeft: -1 }[ev.key]; if (!k) return; const t = $$('.tabs button'), i = (t.findIndex((x) => x.dataset.t === tab) + k + t.length) % t.length; ev.preventDefault(); go(t[i].dataset.t); t[i].focus(); });
dlg.addEventListener('click', (ev) => { if (ev.target === dlg) dlg.close(); });
function go(t) { if (!VIEW[t]) t = 'check'; const moved = t !== tab; tab = t; history.replaceState(null, '', '#' + t); draw(); const y = $('.tabs').offsetTop; if (moved && scrollY > y) scrollTo(0, y); }
function reset() { side = 'before'; at = -1; pick = 'home'; again(); }

/* ---------- the sheets */
const sheet = (h, body) => { dlg.innerHTML = `<button type="button" class="x" data-do="close">Close</button><h2 id="dlgh">${h}</h2>${body}`; if (!dlg.open) dlg.showModal(); dlg.scrollTop = 0; };
function clients() {
  const s = load(), one = s.cur !== 'sample'; sheet('Clients', `<p class="sub">Kept on this device only.</p>${Object.entries(s.clients).map(([id, c]) => { const b = C.biz(c.biz); return `<button type="button" class="cl" data-client="${e(id)}" ${id === s.cur ? 'aria-current="true"' : ''}><b>${e(b.name)}</b><small>${b.sample ? 'Sample, made up. ' : ''}${e(b.T.label)}${b.town ? ' in ' + e(b.town) : ''}</small></button>`; }).join('')}
<div class="row"><button type="button" class="btn p" data-do="new">New client</button><label class="btn file">Open an intake file<input type="file" id="intake" accept=".json,application/json"></label>${one ? `<button type="button" class="btn" data-do="edit">Change the facts</button><button type="button" class="btn" data-do="export">Save as intake file</button><button type="button" class="btn" data-do="del">Remove ${e(C.biz(s.clients[s.cur].biz).name)}</button>` : ''}</div>`);
  $('#intake').onchange = async (x) => { const f = x.target.files[0]; if (!f) return; try { const j = JSON.parse(await f.text()); if (!j || typeof j !== 'object' || !j.name) throw 0; form(null, j); } catch (y) { say('That is not an intake file'); } };
}
function drop(b) { if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = 'Tap again to remove for good'; return; } const s = load(), id = s.cur; delete s.clients[id]; s.cur = 'sample'; keep(); for (const w of ['before', 'after', 'more']) putPage(id, w, null); dlg.close(); reset(); say('Removed'); }
function form(id, given) {
  const x = given || (id ? load().clients[id].biz : {}), b = C.biz(x), v = (k) => e(x[k] == null ? '' : k === 'town' ? b.town : k === 'state' ? b.state : b[k] ?? x[k]);
  const svc = (Array.isArray(x.services) ? x.services : []).map((s) => (Array.isArray(s) ? s.filter(Boolean).join(': ') : s.name || s)).join('\n');
  sheet(id ? 'Change the facts' : 'New client', `<p class="sub">Only what is true. An empty line stays empty in everything made from it.</p><form class="f" id="cf" novalidate><label>Business name<input name="name" required maxlength="80" autocomplete="off" value="${id || given ? v('name') : ''}"></label>
<label>What they do<select name="trade">${Object.entries(C.TRADES).sort((p, q) => p[1].label.localeCompare(q[1].label)).map(([k, t]) => `<option value="${k}" ${k === b.trade ? 'selected' : ''}>${e(t.label)}</option>`).join('')}</select></label>
<div class="duo"><label>Town<input name="town" required maxlength="60" autocomplete="off" value="${v('town')}"></label><label>State<input name="state" maxlength="2" autocapitalize="characters" autocomplete="off" value="${v('state')}"></label></div>
<label>Phone<input name="phone" type="tel" maxlength="24" autocomplete="off" value="${v('phone')}"></label><label>Web address<input name="domain" inputmode="url" autocapitalize="off" maxlength="80" autocomplete="off" value="${v('domain')}"></label>
<label>Services, one on each line<textarea name="services" maxlength="1200">${e(svc)}</textarea><span class="h">Empty: the usual list for the trade.</span></label><label>Other towns they really work in<input name="areas" maxlength="200" autocomplete="off" value="${e(b.areas.join(', '))}"></label>
<div class="duo"><label>Street address<input name="address" maxlength="120" autocomplete="off" value="${v('address')}"></label><label>Zip<input name="zip" inputmode="numeric" maxlength="10" autocomplete="off" value="${v('zip')}"></label></div>
<label>Opening hours<input name="hours" maxlength="160" autocomplete="off" value="${v('hours')}"><span class="h">Like this: Mo-Fr 07:00-17:00; Sa 08:00-12:00</span></label><label>One true line about them<input name="tagline" maxlength="120" autocomplete="off" value="${v('tagline')}"></label><label>About, in their words<textarea name="about" maxlength="700">${v('about')}</textarea></label><button class="btn p">Save</button></form>`);
  $('#cf').onsubmit = (ev) => {
    ev.preventDefault(); const o = Object.fromEntries([...new FormData(ev.target)].map(([k, z]) => [k, String(z).trim()])); if (!o.name || !o.town) { $(`[name=${o.name ? 'town' : 'name'}]`, dlg).focus(); return say(o.name ? 'Which town?' : 'What is the business called?'); }
    const hb = C.hoursOf(o.hours).bad; if (hb.length) { $('[name=hours]', dlg).focus(); return say('Hours like Mo-Fr 07:00-17:00'); }
    o.services = o.services.split('\n').map((s) => s.trim()).filter(Boolean).map((s) => { const m = /^([^:]+):\s*(.+)$/.exec(s); return m ? [m[1].trim(), m[2]] : s; }); o.areas = o.areas.split(/[,;]/).map((s) => s.trim()).filter(Boolean); if (x.sample) o.sample = true;
    const s = load(); let k = id; if (!k) { k = C.slug(o.name) || 'client'; while (s.clients[k]) k += '-2'; } const { _seo, ...facts } = x; s.clients[k] = { ...(id ? s.clients[k] : C.cleanState(_seo)), biz: { ...facts, ...o } }; s.cur = k; keep(); dlg.close(); reset(); say('Saved');
  };
}
function adder(which) {
  if (which === 'before' && load().cur === 'sample') return form(null);
  sheet(which === 'after' ? 'Add the new page' : 'Add their page', `<p class="sub">On a computer: open their home page, press Ctrl and S, save it as “HTML only”, then choose that file here.${which === 'before' ? ' Choose their other pages with it to find clashes.' : ''}</p><div class="f"><label class="btn p file">${which === 'before' ? 'Choose the saved pages' : 'Choose the saved page'}<input type="file" id="pf" ${which === 'before' ? 'multiple' : ''} accept=".html,.htm,.txt,text/html"></label><label>Or paste the page code<textarea id="pt" spellcheck="false" autocapitalize="off"></textarea></label><button type="button" class="btn" id="pg">Check the pasted code</button></div><p class="sub" style="margin-top:16px;font-size:.9375rem">On the phone, ask Claude to “run the SEO service for” the business and its web address. The report comes back ready.</p>`);
  const take = async (h, more) => { if (!/<[a-z][^>]*>/i.test(h)) return say('That is not a web page'); if (h.length > 3e6) return say('That file is too big. Save it as HTML only.'); const id = load().cur; await putPage(id, which, h); if (which === 'before') { cur().beforeWhen = today(); await putPage(id, 'after', null); await putPage(id, 'more', more && more.length ? JSON.stringify(more) : null); } else cur().afterWhen = today(); const sc = C.audit(h, cur().biz).score, c1 = cur(); c1.history = which === 'before' ? [{ d: today(), s: sc }] : [...(c1.history || []).filter((z) => z.d !== today()), { d: today(), s: sc }].slice(-24); keep(); dlg.close(); side = which === 'after' ? 'after' : 'before'; at = -1; tab = which === 'after' ? 'report' : 'check'; history.replaceState(null, '', '#' + tab); await again(); say('Checked: ' + (which === 'after' ? L.end : L.A).score + ' of 100'); };
  $('#pf').onchange = async (x) => { const l = [...x.target.files].slice(0, 40); if (!l.length) return; const h = Math.max(0, l.findIndex((f) => /^(index|home|default)\b/i.test(f.name))), read = await Promise.all(l.map(async (f) => ({ name: f.name.replace(/\.html?$/i, ''), html: await f.text() }))); take(read[h].html, read.filter((f, i) => i !== h)); }; $('#pg').onclick = () => take($('#pt').value);
}
addEventListener('hashchange', () => { const t = location.hash.slice(1); if (VIEW[t] && t !== tab) go(t); });
tab = VIEW[location.hash.slice(1)] ? location.hash.slice(1) : 'check';
draw().catch(() => { panel.innerHTML = '<div class="empty"><h2>This page did not load</h2><p class="sub">Close it and open it again. Your clients are safe on this device.</p></div>'; });
/* one client, every tool (../oneclient.js, agency captain 12-26) */
import { offer } from '../oneclient.js?v=1';
offer('seo', (j) => { form(null, j); });
