/* ADS SERVICE · the page. One brief on the left, six results on the right. Everything stays in this browser ('agency.ads.v1'); nothing is sent. */
import {clean, fromIntake, month, missing, listed, verdict, customers, usd, pct, tests, report, cleanWeeks, total, zip, readReport, waste, esc, LIMIT, MONTH} from './adscore.js?v=1';
import {TRADES, FACTS, SOURCES, trade, services} from './trades.js?v=1';
import {searchAds, negatives, callouts, socialAds, editorCsv, planText, SIZES} from './copy.js?v=1';
import {poster} from './art.js?v=1';
import {landing, landingName} from './landing.js?v=1';
import {proposal} from './proposal.js?v=1';
import {files, packName} from './pack.js?v=1';

const KEY = 'agency.ads.v1', $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const SAMPLE = {sample: true, business: 'Harbor Lane Painting', town: 'Frederick', state: 'MD', trade: 'painter', phone: '(555) 555-0100', site: 'https://example.com', facts: {quote: true, price: true}, money: {budget: 600}};
const TABS = [['plan', 'Budget'], ['search', 'Search ads'], ['social', 'Social ads'], ['pages', 'Pages'], ['tests', 'Test plan'], ['week', 'Report']];
let list = [], cur = 0, raw = SAMPLE, weeks = [], ui = {tab: 'plan', svc: '', size: 'tall', spin: 0}, photo = '';
try { const s = JSON.parse(localStorage.getItem(KEY)); if (s && Array.isArray(s.list)) list = s.list.filter(c => c && c.brief && typeof c.brief === 'object').map(c => ({brief: c.brief, weeks: cleanWeeks(c.weeks)})); cur = Math.max(0, Math.min(list.length - 1, +(s && s.cur) || 0)); } catch { /* a new phone, or storage is off */ }
if (list.length) ({brief: raw, weeks} = list[cur]);
/* another agency page can hand over a prospect: ads/index.html?name=..&trade=..&town=..&state=..&phone=..&site=..  It opens as a DRAFT (stamped on every picture and page) */
{ const q = new URLSearchParams(location.search), name = (q.get('name') || '').trim().slice(0, 60); if (name) {
  const k = list.findIndex(c => (c.brief.business || '').toLowerCase() === name.toLowerCase());
  if (k >= 0) cur = k; else { if (raw.sample) list.splice(cur, 1); list.push({brief: {...fromIntake({name, trade: q.get('trade'), town: q.get('town'), state: q.get('state'), phone: q.get('phone'), domain: q.get('site')}), services: undefined, own: undefined, draft: true, money: {budget: 600}}, weeks: []}); cur = list.length - 1; }
  ({brief: raw, weeks} = list[cur]); try { history.replaceState(null, '', location.pathname + location.hash); } catch { /* framed */ } } }
{ const h = location.hash.slice(1); if (TABS.some(t => t[0] === h)) ui.tab = h; }
const save = () => { try { list[cur] = {brief: raw, weeks}; localStorage.setItem(KEY, JSON.stringify({v: 2, cur, list})); } catch { say('This browser cannot keep the brief. Save it as a file.'); } };
let sayT; const say = t => { const e = $('#say'); e.textContent = t; e.classList.add('on'); clearTimeout(sayT); sayT = setTimeout(() => e.classList.remove('on'), 2600); };
const down = (name, data, type) => { const u = URL.createObjectURL(data instanceof Blob ? data : new Blob([data], {type})), a = document.createElement('a'); a.href = u; a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 4000); };
const tab = html => { const u = URL.createObjectURL(new Blob([html], {type: 'text/html;charset=utf-8'})); if (!open(u, '_blank')) say('The browser blocked the new tab'); setTimeout(() => URL.revokeObjectURL(u), 60000); };
const copy = async t => { try { await navigator.clipboard.writeText(t); say('Copied'); } catch { const a = document.createElement('textarea'); a.value = t; document.body.append(a); a.select(); const ok = document.execCommand('copy'); a.remove(); say(ok ? 'Copied' : 'Copy did not work here'); } };
const plural = (n, a, b = a + 's') => `${n} ${n === 1 ? a : b}`, about = n => n >= 10 ? Math.round(n) : n >= 1 ? Math.round(n * 2) / 2 : Math.round(n * 10) / 10;
const tagS = i => i.sample ? '<p class="smp"><span class="ag-sample">Sample business</span></p>' : i.draft ? '<p class="smp"><span class="ag-sample">Draft to show them</span></p>' : '', gap = i => { const m = missing(i); return m.length ? `<p class="gap"><b>Not ready to run.</b> The brief still needs ${listed(m)}.</p>` : ''; };

/* ---- the brief ---- */
const field = (k, label, o = {}) => `<label class="f">${label}<input class="ag-field" name="${k}" ${o.num ? 'inputmode="decimal"' : ''} type="${o.type || 'text'}" value="${esc(get(k) ?? '')}" placeholder="${esc(o.ph ?? '')}" maxlength="${o.max || 80}">${o.hint ? `<small>${o.hint}</small>` : ''}</label>`;
function get(k) { return k.split('.').reduce((o, p) => o && o[p], raw); }
function put(k, v) { const p = k.split('.'), last = p.pop(); raw = structuredClone(raw); const o = p.reduce((a, q) => a[q] = a[q] && typeof a[q] === 'object' ? a[q] : {}, raw); if (v === '' || v === false || v == null) delete o[last]; else o[last] = v; }
function brief() {
  const i = clean(raw), t = trade(i.trade), b = month(i).bench;
  const many = list.length > 1 ? `<label class="f">Client<select class="ag-field" id="who">${list.map((c, k) => `<option value="${k}"${k === cur ? ' selected' : ''}>${esc(clean(c.brief).business || 'New client')}</option>`).join('')}</select></label>` : '';
  $('#form').innerHTML = `${many}${i.draft ? '<label class="tick"><input type="checkbox" data-draft checked>Still a draft, stamp it</label>' : ''}${field('business', 'Business name', {max: 60})}
<label class="f">Trade<select class="ag-field" name="trade">${TRADES.map(x => `<option value="${x.id}"${x.id === i.trade ? ' selected' : ''}>${x.name}</option>`).join('')}</select></label>
<div class="pair">${field('town', 'Town', {max: 40})}${field('state', 'State', {max: 20})}</div>
${field('phone', 'Phone', {type: 'tel', max: 24})}${field('email', 'Email', {type: 'email', max: 100})}${field('site', 'Website', {type: 'url', max: 200, ph: 'https://'})}${field('miles', 'Miles around the town', {num: 1, ph: '15'})}
<h3>What to advertise</h3><div>${services(i).filter(s => s.n !== 'Our Services').map(s => `<label class="tick"><input type="checkbox" data-svc="${s.id}"${i.services.includes(s.id) ? ' checked' : ''}>${esc(s.n)}</label>`).join('')}</div>
<label class="f">Add another service<input class="ag-field" id="own-n" maxlength="34" placeholder="20 letters or fewer fits best"></label><label class="f">What they do, one line<input class="ag-field" id="own-d" maxlength="88"></label><div class="files"><button class="ag-btn quiet" type="button" data-do="own">Add it</button>${i.own.some(o => raw.own) ? '<button class="ag-btn quiet" type="button" data-do="unown">Remove the added ones</button>' : ''}</div>
<h3>What is true</h3><p class="hint">Only what you tick is printed. Leave out anything they cannot show.</p><div>${FACTS.map(f => `<label class="tick"><input type="checkbox" data-fact="${f.id}"${i.facts[f.id] ? ' checked' : ''}>${f.q}</label>${f.x ? `<input class="ag-field" data-x="${f.id}" aria-label="${f.x}" placeholder="${f.x}" maxlength="24" value="${esc(i.facts[f.id] && i.facts[f.id] !== true ? i.facts[f.id] : '')}"${i.facts[f.id] ? '' : ' hidden'}>` : ''}`).join('')}</div>
${field('offer', 'An offer, if they have one', {max: 30, ph: 'Leave empty if not', hint: '30 characters or fewer'})}
<h3>Their numbers</h3><p class="hint">Grey numbers are examples. Ask the client and type over them.</p>
<div class="pair">${field('money.job', 'Average job $', {num: 1, ph: t.ex.job})}${field('money.margin', 'Kept after costs %', {num: 1, ph: t.ex.margin})}${field('money.close', 'Leads that become customers %', {num: 1, ph: t.ex.close})}${field('money.visits', 'Jobs per customer, first year', {num: 1, ph: t.ex.visits})}</div>
${field('money.fee', 'Your fee a month $', {num: 1, ph: '0', hint: 'Ads management has no price in the price book yet, so this starts at 0.'})}
<details class="more"><summary>Real ad prices, once they have run ads</summary><div class="pair">${field('money.cpc', 'A click costs $', {num: 1, ph: b.cpc})}${field('money.cvr', 'Clicks that become leads %', {num: 1, ph: (b.cvr * 100).toFixed(1)})}${field('money.scpl', 'A social lead costs $', {num: 1, ph: month({...i, money: {...i.money, scpl: 0}}).scpl || 'not known'})}</div></details>
<div class="files"><button class="ag-btn quiet" type="button" data-do="save">Save the brief</button><button class="ag-btn quiet" type="button" data-do="open">Open a brief</button><button class="ag-btn quiet" type="button" data-do="new">New client</button>${list.length > 1 ? '<button class="ag-btn quiet" type="button" data-do="gone">Delete this client</button>' : ''}<input type="file" id="openf" accept=".json,application/json" hidden></div>`;
}
const head = () => { const i = clean(raw); $('#b-name').textContent = i.business || 'New client'; $('#b-sub').textContent = [trade(i.trade).name, i.town].filter(Boolean).join(', '); };
let late; const changed = (now) => { save(); head(); clearTimeout(late); late = setTimeout(draw, now ? 0 : 180); };
$('#form').addEventListener('submit', e => e.preventDefault());
$('#form').addEventListener('input', e => {
  const el = e.target;
  if (el.id === 'who' || /^own-/.test(el.id) || el.type === 'file') return;
  if ('draft' in el.dataset) { put('draft', el.checked); return changed(1); }
  if (el.dataset.svc) { const on = $$('[data-svc]').filter(x => x.checked).map(x => x.dataset.svc); if (!on.length) { el.checked = true; return say('One service has to stay on'); } put('services', on); return changed(); }
  if (el.dataset.fact) { put('facts.' + el.dataset.fact, el.checked); const x = $(`[data-x="${el.dataset.fact}"]`); if (x) { x.hidden = !el.checked; if (el.checked) x.focus(); } return changed(); }
  if (el.dataset.x) { put('facts.' + el.dataset.x, el.value.trim() || true); return changed(); }
  if (el.name === 'trade') { put('trade', el.value); put('services', null); put('own', null); ui.svc = ''; brief(); return changed(1); }
  if (el.name === 'business' && raw.sample) { raw = {business: el.value, trade: clean(raw).trade, services: raw.services, own: raw.own, money: raw.money}; brief(); const b = $('[name=business]'); b.focus(); b.setSelectionRange(b.value.length, b.value.length); say('Sample facts cleared. This is a real client now.'); return changed(); }   // a sample's ticks and phone never end up in a real client's ads
  if (el.name) { put(el.name, el.value); changed(); }
});
$('#form').addEventListener('click', e => { const d = e.target.dataset.do; if (!d) return;
  if (d === 'save') down(packName(raw) + '-brief.json', JSON.stringify({...clean(raw), money: raw.money || {}, weeks}, null, 1), 'application/json');
  if (d === 'open') $('#openf').click();
  if (d === 'new') { if (!raw.sample) list[cur] = {brief: raw, weeks}; else list.splice(cur, 1); list.push({brief: {trade: clean(raw).trade, money: {budget: 600}}, weeks: []}); show(list.length - 1); $('[name=business]').focus(); }
  if (d === 'own') { const n = $('#own-n').value.trim(), i = clean(raw); if (!n) return say('Type the service first'); const id = clean({trade: i.trade, own: [{n}]}).own[0]?.id; if (!id || n.toLowerCase() === 'our services') return say('That name reads like a claim. Use the plain name of the service.'); if (i.own.length >= 6 && raw.own) return say('Six added services is the most');
    raw = {...raw, own: [...(raw.own || []), {n, does: $('#own-d').value.trim()}], services: [...i.services.filter(s => s !== 'own-our-services'), id]}; ui.svc = id; brief(); changed(1); say(`${n} added`); }
  if (d === 'unown') { raw = {...raw, own: undefined, services: clean(raw).services.filter(s => !s.startsWith('own-'))}; if (!raw.services.length) delete raw.services; brief(); changed(1); }
  if (d === 'gone' && confirm(`Delete ${clean(raw).business || 'this client'} and the weekly numbers? Save the brief first if you want to keep it.`)) { list.splice(cur, 1); show(Math.max(0, cur - 1)); say('Client deleted'); } });
/* every client keeps an own brief and own weeks; a photo and an opened file never carry over to the next one */
function show(k) { cur = k; ({brief: raw, weeks} = list[k]); rep = null; photo = ''; example = false; ui.svc = ''; brief(); changed(1); }
$('#form').addEventListener('change', async e => { if (e.target.id === 'who') { list[cur] = {brief: raw, weeks}; show(+e.target.value); return; } if (e.target.id !== 'openf') return; const f = e.target.files[0]; if (!f) return; try { const j = JSON.parse(await f.text()); if (!j || typeof j !== 'object' || Array.isArray(j)) throw 0; let b = j.brief || j; if (b.name && !('business' in b)) b = fromIntake(b); clean(b); if (raw.sample) list.splice(cur, 1); else list[cur] = {brief: raw, weeks}; list.push({brief: b, weeks: cleanWeeks(j.weeks || b.weeks)}); show(list.length - 1); say('Brief opened'); } catch { say('That file is not a brief'); } e.target.value = ''; });

/* ---- 1. the budget ---- */
function dots(x) {
  const n = x.clicks, k = Math.max(1, Math.ceil(n / 360)), all = Math.round(n / k), W = 920, cols = Math.max(8, Math.min(innerWidth < 700 ? 24 : 40, Math.ceil(Math.sqrt(all * (innerWidth < 700 ? 2.6 : 7))))), st = W / cols, rows = Math.ceil(all / cols) || 1, lead = Math.round(x.searchLeads / k), job = Math.round(x.searchLeads * clean(raw).money.close / 100 / k);
  let g = ''; for (let i = 0; i < all; i++) g += `<circle cx="${((i % cols) + .5) * st}" cy="${(Math.floor(i / cols) + .5) * st}" r="${st * (i < lead ? .4 : .26)}"${i < job ? ' class="j"' : i < lead ? ' class="l"' : ''}/>`;
  return {svg: `<svg class="dots" viewBox="0 0 ${W} ${rows * st}" role="img" aria-label="${all * k} clicks, ${lead * k} leads, ${job * k} new customers">${g}</svg>`, k};
}
function even(x) {
  const W = innerWidth < 700 ? 350 : 460, hi = Math.max(x.luckJobs.hi, x.need, 2) + 1, X = v => 16 + v / hi * (W - 32), step = Math.max(1, Math.ceil(hi / 8)); let t = ''; for (let v = 0; v <= hi; v += step) t += `<text x="${X(v)}" y="112" text-anchor="middle">${v}</text>`;
  const nx = X(x.need), end = nx > W * .62, w = x.luckJobs, lo = X(w.lo), wd = Math.max(16, X(w.hi) - lo);
  return `<svg class="even" viewBox="0 0 ${W} 120" role="img" aria-label="Break-even is ${plural(x.need, 'new customer')}. 8 months in 10 bring ${w.lo} to ${w.hi}."><rect x="16" y="66" width="${W - 32}" height="20" rx="10" fill="var(--ag-sunk)"/><rect x="${lo - (w.lo === 0 ? 0 : 8)}" y="66" width="${wd + 8}" height="20" rx="10" fill="var(--ag-line-strong)"/><circle cx="${X(x.jobs)}" cy="76" r="12" fill="var(--ag-ink)" stroke="var(--ag-bg)" stroke-width="3"/><path d="M${nx} 34v60" stroke="var(--ag-accent)" stroke-width="4" stroke-linecap="round"/><text class="k" x="${end ? nx + 2 : nx - 2}" y="22" text-anchor="${end ? 'end' : 'start'}">Break-even: ${plural(x.need, 'new customer')}</text>${t}</svg>`;
}
const at = (v, a, b) => Math.min(100, Math.max(0, (v - a) / (b - a) * 100)).toFixed(1) + '%';
const srcs = keys => `<details class="more"><summary>Where the numbers come from</summary><ul>${keys.map(k => `<li><a href="${SOURCES[k].u}" target="_blank" rel="noopener">${esc(SOURCES[k].t)}</a></li>`).join('')}<li>Real ads in one town can cost far more or less than these averages. Real numbers replace them after the first month.</li></ul></details>`;
function plan(i) {
  const x = month(i), v = verdict(x), d = dots(x), m = raw.money || {}, left = ['job', 'margin', 'close'].filter(k => !m[k]).length, lj = x.luckJobs;
  return `<div class="sec">${tagS(i)}<h2 class="big" id="p-big">${planHead(x)}</h2><p class="lead" id="p-lead">${v.t}</p>
<label class="slide"><span>Ad budget a month<output id="p-out">${usd(i.money.budget)}</output></span><input type="range" id="p-bud" min="150" max="5000" step="50" value="${Math.min(5000, Math.max(150, i.money.budget))}" style="--at:${at(i.money.budget, 150, 5000)}" aria-valuetext="${usd(i.money.budget)}"></label>
<div id="p-dots">${dotsBlock(x, d)}</div></div>
<div class="cols" id="p-cols">${planCols(i, x, lj, left)}</div>
<div class="sec noprint"><h2>Show it to the client</h2><p class="q">One sheet with the cost, the odds and what they get. The bad months are on it too.</p><div class="acts" style="margin-top:16px"><button class="ag-btn" type="button" data-do="sheet">Open the client's page</button></div></div>
<div class="sec">${srcs([x.bench.src, 'social', 'budget'])}</div>`;
}
const planHead = x => x.cost <= 0 ? 'No budget set.' : !customers(x) ? `${usd(x.cost)} a month is too little to bring a customer.` : `${usd(x.cost)} brings <em>${customers(x)}</em>.`;
const dotsBlock = (x, d) => x.clicks < 1 ? '<p class="empty">No search clicks at this split.</p>' : `${d.svg}<dl class="key"><div><dt>search clicks${d.k > 1 ? `, a dot is ${d.k}` : ''}</dt><dd>${Math.round(x.clicks)}</dd></div><div class="l"><dt>calls and forms</dt><dd>${about(x.searchLeads)}</dd></div><div class="j"><dt>customers</dt><dd>${about(x.searchLeads * clean(raw).money.close / 100)}</dd></div></dl>`;
function planCols(i, x, lj, left) {
  return `<section class="sec"><h2>Luck is part of it</h2><p class="q">The dot is the average month. 8 months in 10 bring ${lj.lo === lj.hi ? lj.lo : `${lj.lo} to ${lj.hi}`} new customers${x.jobs < 5 ? `, and ${Math.max(1, Math.round(lj.none * 100))} in 100 bring none` : ''}.</p>${even(x)}
<dl class="rows"><div${x.profit < 0 ? ' class="bad"' : ''}><dt>Left after ads and costs, average month</dt><dd>${usd(x.profit)}</dd></div><div><dt>A new customer costs</dt><dd>${x.jobs ? usd(x.jobCost) : 'none yet'}</dd></div><div><dt>A new customer is worth, first year</dt><dd>${usd(x.keep)}</dd></div></dl>${left && !i.sample ? `<p class="hint" style="margin-top:12px">${plural(left, 'number')} in the brief ${left === 1 ? 'is still an example' : 'are still examples'}. The answer is only as good as those.</p>` : ''}</section>
<section class="sec"><h2>The limits to stay under</h2><p class="q">Above these prices the ads cost more than they bring.</p><dl class="rows"><div${x.leadCost > x.leadMax ? ' class="bad"' : ''}><dt>A lead</dt><dd>${usd(x.leadCost)} now, ${usd(x.leadMax)} at most</dd></div><div${x.cpc > x.clickMax ? ' class="bad"' : ''}><dt>A search click</dt><dd>${usd(x.cpc, true)} now, ${usd(x.clickMax, true)} at most</dd></div><div><dt>Sales needed per ad dollar</dt><dd>${usd(x.perDollar, true)}</dd></div><div><dt>Daily budget</dt><dd>${usd(x.day, true)}, some days up to ${usd(x.dayMax, true)}</dd></div></dl>
<label class="slide"><span>Search or social<output id="p-sp">${i.money.split}% search</output></span><input type="range" id="p-split" min="0" max="100" step="10" value="${i.money.split}" style="--at:${i.money.split}%"></label>${x.unknownSocial ? '<p class="hint">No price for social leads is published for this trade, so that share counts as zero. Type their own number in the brief.</p>' : i.money.split < 100 ? '<p class="hint">People on social were not looking for this, so fewer of them usually buy. The page counts both kinds the same, which flatters social.</p>' : ''}</section>`;
}
function planLive() { const i = clean(raw), x = month(i); $('#p-big').innerHTML = planHead(x); $('#p-lead').textContent = verdict(x).t; $('#p-out').textContent = usd(i.money.budget); $('#p-dots').innerHTML = dotsBlock(x, dots(x)); }

/* ---- 2. search ads ---- */
const svcPick = (i) => { const on = services(i).filter(s => i.services.includes(s.id)); if (!on.some(s => s.id === ui.svc)) ui.svc = on[0].id; return `<div class="pick" role="group" aria-label="Service">${on.map(s => `<button type="button" data-svcp="${s.id}" aria-pressed="${s.id === ui.svc}">${esc(s.n)}</button>`).join('')}</div>`; };
function serp(i, a) {
  const h = a.headlines, r = ui.spin, trio = [h[0], h[1 + r % (h.length - 1)], h[1 + (r * 3 + 4) % (h.length - 1)]].filter((v, k, l) => l.indexOf(v) === k), d = a.descriptions, host = (i.site || 'https://example.com').replace(/^https?:\/\/(www\.)?/, '').split('/')[0], c = callouts(i).slice(0, 3);
  return `<div class="serp"><span class="a">Sponsored</span><span class="u">${esc([host, ...a.paths].join(' › '))}</span><span class="t">${trio.map(esc).join(' - ')}</span><span class="d">${esc(d[r % d.length])}${c.length ? ' ' + c.map(esc).join(' · ') : ''}</span>${i.phone ? `<span class="cl">Call ${esc(i.phone)}</span>` : ''}</div>`;
}
const lineList = (l, k) => `<ol class="lines">${l.map(s => `<li><b>${esc(s)}</b><span aria-label="${[...s].length} of ${LIMIT[k]} characters">${[...s].length}/${LIMIT[k]}</span></li>`).join('')}</ol>`;
function search(i) {
  const hole = gap(i), pick = svcPick(i), ads = searchAds(i), a = ads.find(q => q.id === ui.svc), x = month(i), per = x.clicks / ads.length;
  return `<div class="sec">${tagS(i)}<h2 class="big">${plural(ads.length, 'search ad')}, ${ads.length * a.keywords.length} search terms.</h2><p class="lead">Each service gets its own words, its own ad and its own page.${per < 25 ? ` At this budget each one sees about ${Math.round(per)} clicks a month. Fewer services would learn faster.` : ''}</p>${hole}</div>
<div class="sec">${pick}<div id="serp" style="margin-top:24px">${serp(i, a)}</div><div class="acts" style="margin-top:16px"><button class="ag-btn" type="button" data-do="csv">Download for Google Ads Editor</button><button class="ag-btn quiet" type="button" data-do="spin">Show another mix</button></div><p class="hint" style="margin-top:12px">Google mixes the lines itself. Everything in the file arrives paused.</p></div>
<div class="cols"><section class="sec"><h2>Headlines</h2>${lineList(a.headlines, 'headline')}</section><section class="sec"><h2>Descriptions</h2>${lineList(a.descriptions, 'description')}<h2 style="margin-top:40px">People search for</h2><ul class="words">${a.keywords.map(k => `<li>${esc(k)}</li>`).join('')}</ul><details class="more" style="margin-top:24px"><summary>${negatives(i).length} words that must not trigger the ad</summary><ul class="words">${negatives(i).map(k => `<li>${esc(k)}</li>`).join('')}</ul></details></section></div>`;
}

/* ---- 3. social ads ---- */
function social(i) {
  const pick = svcPick(i), list = socialAds(i).filter(a => a.sid === ui.svc);
  return `<div class="sec">${tagS(i)}<h2 class="big">Three angles, one picture each.</h2><p class="lead">The problem, the answer, and the ${i.offer ? 'offer' : 'neighbor'}. Run all three and keep the one people act on.</p>${gap(i)}</div>
<div class="sec" style="display:grid;gap:16px">${pick}<div class="acts"><div class="pick" role="group" aria-label="Shape">${Object.entries(SIZES).map(([k, v]) => `<button type="button" data-size="${k}" aria-pressed="${k === ui.size}">${v[2]}</button>`).join('')}</div><button class="ag-btn quiet" type="button" data-do="photo">${photo ? 'Take the photo out' : 'Use the client\'s photo'}</button><input type="file" id="photof" accept="image/*" hidden></div></div>
<div class="set ${ui.size === 'story' ? 'story' : ''}">${list.map(a => `<article class="ad"><p class="who">${esc(i.business || 'Your business')}<span>${a.angle}</span></p><p class="txt">${esc(a.text)}</p><div class="pic">${poster(i, a, {size: ui.size, photo})}</div><div class="bot"><span>${esc(a.head)}</span><button class="mini" type="button" data-png="${a.id}">Save picture</button><button class="mini" type="button" data-cap="${a.id}">Copy the words</button></div></article>`).join('')}</div>
<p class="hint">A real photo of their own work usually says more than a drawing. Ask for three from their phone. The photo stays in this browser.</p>`;
}

/* ---- 4. pages ---- */
function pages(i) {
  const pick = svcPick(i), a = searchAds(i).find(q => q.id === ui.svc);
  return `<div class="sec">${tagS(i)}<h2 class="big">The page says what the ad said.</h2><p class="lead">Someone who clicks "${esc(a.pin)}" lands on exactly that, with one thing to do: call.</p>${gap(i)}</div>
<div class="sec">${pick}<div class="acts" style="margin-top:16px"><button class="ag-btn" type="button" data-do="page">Download this page</button><button class="ag-btn quiet" type="button" data-do="openpage">Open it full size</button></div></div>
<div class="stage"><div class="phone"><iframe title="The page on a phone" sandbox="allow-forms" loading="lazy"></iframe></div><div class="wide"><iframe title="The page on a computer" sandbox="allow-forms" loading="lazy"></iframe></div></div>`;
}
function frames() { const h = landing(raw, ui.svc); $$('.stage iframe').forEach(f => { f.srcdoc = h; }); const w = $('.wide'); if (w && w.clientWidth) { const k = w.clientWidth / 1280; $('iframe', w).style.transform = `scale(${k})`; w.style.height = 900 * k + 'px'; } }

/* ---- 5. the test plan ---- */
function testPlan(i) {
  const l = tests(i), ok = l.filter(t => t.ok), wk = t => !Number.isFinite(t.weeks) ? 'Not possible' : t.weeks > 104 ? 'Over 2 years' : plural(t.weeks, 'week');
  const cal = [['Before', 'Press the call button on a real phone. Send the form once. Turn on call counting.'], ['Week 1', 'Change nothing. Read the search terms list and add words to leave out.'], ['Week 2', ok[0] ? `Start test 1: ${ok[0].t.toLowerCase()}.` : 'Nothing to test yet. Keep adding words to leave out.'], ['Week 4', 'First honest look: cost per lead against the limit on the budget page.'], ['Month 3', 'Keep, change or stop. This is the first point where the number of customers says something.']];
  return `<div class="sec">${tagS(i)}<h2 class="big">${ok.length ? `${plural(ok.length, 'test')} this budget can answer.` : 'This budget is too small to test on.'}</h2><p class="lead">A test needs enough people on both sides. Stopping early picks the lucky one, not the better one.</p></div>
<ol class="plan">${l.map(t => `<li class="${t.ok ? '' : 'no'}"><h3>${t.t}</h3><p>${t.what}</p><p class="q s">${t.why}</p><div class="side"><p class="wk">${wk(t)}</p><p class="q s">${Number.isFinite(t.n) ? `${t.n.toLocaleString('en-US')} ${t.unit} a side to see ${pct(t.base)} become ${pct(Math.min(.95, t.base * t.lift))}` : 'No clicks to test with'}</p></div></li>`).join('')}</ol>
<div class="sec"><h2>The first three months</h2><ol class="cal" style="margin-top:16px">${cal.map(c => `<li><b>${c[0]}</b><span>${c[1]}</span></li>`).join('')}</ol><p class="hint" style="margin-top:16px">Counts allow a 1 in 10 false alarm and catch a real change 8 times in 10. One test at a time.</p></div>`;
}

/* ---- 6. the weekly report ---- */
const EX = [[148, 212, 11, 1, 0, 0, 0], [151, 230, 11, 1, 1, 1, 2900], [139, 198, 10, 0, 1, 0, 0], [150, 246, 13, 2, 0, 1, 3400]];
const day = d => new Date(d + 'T12:00:00').toLocaleDateString('en-US', {month: 'short', day: 'numeric'});
const monday = () => { const d = new Date(); d.setDate(d.getDate() - (d.getDay() + 6) % 7 - 7); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
let example = false, rep = null;
function terms(i) {
  if (!rep) return `<div class="drop" id="drop"><p>In Google Ads open Insights and reports, Search terms, then Download, CSV.</p><button class="ag-btn quiet" type="button" data-do="csvin">Open the file</button><input type="file" id="csvf" accept=".csv,.tsv,.txt,text/csv" hidden></div>`;
  const w = waste(rep, i, negatives(i)), shown = w.rows.slice(0, 20), add = [...new Set(w.rows.map(r => r.add))];
  return `<p class="lead" style="margin-top:12px">${w.rows.length ? `${usd(w.cost)} of ${usd(w.spent)} went to searches that look wrong.` : `Nothing stands out in ${plural(rep.list.length, 'search term')}.`}</p><p class="q s" style="margin-top:8px">${rep.hasConv ? `A term needs about ${w.need} clicks without a lead before that means anything.` : 'The file has no conversions column, so only words on the leave-out list are checked.'}</p>
${shown.length ? `<ul class="waste">${shown.map(r => `<li><b>${esc(r.name)}</b><b class="n">${usd(r.cost, true)}</b><span>${esc(r.why)}</span></li>`).join('')}</ul>` : ''}<div class="acts" style="margin-top:16px">${add.length ? '<button class="ag-btn quiet" type="button" data-do="addneg">Copy the words to leave out</button>' : ''}<button class="ag-btn quiet" type="button" data-do="csvout">Close the file</button></div>`;
}
async function openCsv(f) {
  if (!f) return; let r = null; try { const buf = new Uint8Array(await f.arrayBuffer()); r = readReport(new TextDecoder(buf[0] === 0xFF && buf[1] === 0xFE ? 'utf-16le' : 'utf-8').decode(buf)); } catch { /* said below */ }
  if (!r || !r.list.length) return say('No Clicks and Cost columns in that file');
  if (r.kind === 'terms') { rep = r; draw(); $('#terms').scrollIntoView({block: 'start'}); return; }
  const F = $('#wkf'); F.spend.value = r.sum.cost.toFixed(2); F.views.value = r.sum.views; F.clicks.value = r.sum.clicks; F.spend.focus(); say('Spend, views and clicks filled in. Add the calls and jobs.');
}
function exWeeks() { const s = new Date(monday() + 'T12:00:00'); return EX.map((r, k) => { const d = new Date(s); d.setDate(d.getDate() - 7 * (EX.length - 1 - k)); return {week: d.toISOString().slice(0, 10), spend: r[0], views: r[1], clicks: r[2], calls: r[3], forms: r[4], jobs: r[5], sales: r[6]}; }); }
function bars(ws) {
  const l = ws.slice(innerWidth < 700 ? -6 : -12), W = innerWidth < 700 ? 320 : 440, H = 200, st = Math.min(80, W / l.length), mx = Math.max(1, ...l.map(w => w.calls + w.forms)), bw = Math.min(56, st * .62);
  return `<svg class="bars" viewBox="0 0 ${W} ${H}" role="img" aria-label="Calls and forms each week: ${l.map(w => day(w.week) + ' ' + (w.calls + w.forms)).join(', ')}">${l.map((w, k) => { const v = w.calls + w.forms, h = v / mx * 134, x = k * st; return `<rect x="${x}" y="${168 - Math.max(2, h)}" width="${bw}" height="${Math.max(2, h)}" rx="4"${k === l.length - 1 ? ' class="now"' : ''}/><text class="v" x="${x + bw / 2}" y="${160 - Math.max(2, h)}" text-anchor="middle">${v}</text><text x="${x + bw / 2}" y="190" text-anchor="middle">${l.length > 6 && (l.length - 1 - k) % 2 ? '' : day(w.week)}</text>`; }).join('')}</svg>`;
}
function week(i) {
  const ws = example ? exWeeks() : weeks, r = report(i, ws), a = r.all, F = [['spend', 'Spent $'], ['views', 'Times shown'], ['clicks', 'Clicks'], ['calls', 'Calls'], ['forms', 'Forms'], ['jobs', 'Jobs won'], ['sales', 'Worth $']], lab = {fix: 'Fix', good: 'Good', wait: 'Wait'};
  const sheet = !ws.length ? '' : `<article class="sheet" id="sheet"><div class="hd"><div><p class="q s">${esc(i.business || 'Client')}, ${day(ws[0].week)} to ${day(new Date(Date.parse(ws[ws.length - 1].week + 'T12:00:00Z') + 6 * 864e5).toISOString().slice(0, 10))}</p></div>${example || i.sample ? '<span class="ag-sample">Example numbers</span>' : ''}</div>
<h2>${esc(r.head)}</h2>
<div class="cols"><section class="sec"><h3 class="q">Calls and forms each week</h3><div style="margin-top:16px">${bars(ws)}</div></section>
<dl class="rows" style="margin:0"><div><dt>A lead cost</dt><dd>${a.leads ? usd(a.leadCost) : 'no lead yet'}</dd></div><div><dt>It may cost at most</dt><dd>${usd(r.leadMax)}</dd></div><div><dt>A click cost</dt><dd>${a.clicks ? usd(a.cpc, true) : 'no click yet'}</dd></div><div><dt>People who saw it and clicked</dt><dd>${a.views ? pct(a.ctr) : 'not entered'}</dd></div><div${r.profit < 0 ? ' class="bad"' : ''}><dt>Left after ads and costs so far</dt><dd>${usd(r.profit)}</dd></div></dl></div>
${r.say.length ? `<section class="sec"><h3>What it means</h3><ul class="do" style="margin-top:12px">${r.say.map(s => `<li class="${s.k}"><b>${lab[s.k]}</b><span>${esc(s.t)}</span></li>`).join('')}</ul></section>` : ''}${ws.at(-1).note ? `<section class="sec"><h3>Done this week</h3><p style="margin-top:8px">${esc(ws.at(-1).note)}</p></section>` : ''}
<p class="q s">Counted from the numbers entered by hand. "Left" uses ${pct(i.money.margin / 100)} kept after costs${i.money.fee ? ` and the ${usd(i.money.fee)} monthly fee` : ''}.</p></article>`;
  return `<div class="sec noprint">${tagS(i)}<h2 class="big">${ws.length ? 'The report, one page.' : 'Seven numbers, one page.'}</h2><p class="lead">Copy last week from the ad account and the client. The page writes what it means.</p>${ws.length ? '' : '<div class="acts" style="margin-top:20px"><button class="ag-btn quiet" type="button" data-do="example">See it with example numbers</button></div>'}</div>
${sheet}${sheet ? `<div class="acts">${example ? '<button class="ag-btn quiet" type="button" data-do="noexample">Take the example away</button>' : ''}<button class="ag-btn" type="button" data-do="print">Print or save as PDF</button></div>` : ''}
<section class="sec noprint"><h2>${example ? 'Enter a real week' : ws.length ? 'Add a week' : 'Last week'}</h2><form class="wkf" id="wkf"><label class="f w2">Week starting Monday<input class="ag-field" type="date" name="week" value="${monday()}" required></label>${F.map(([k, t]) => `<label class="f">${t}<input class="ag-field" name="${k}" inputmode="decimal" maxlength="12"></label>`).join('')}<label class="f w2">What was done this week<input class="ag-field" name="note" maxlength="240"></label><div class="acts w2"><button class="ag-btn ${sheet ? 'quiet' : ''}">Save the week</button><button class="ag-btn quiet" type="button" data-do="csvin">Fill from a Google file</button></div></form>
${weeks.length && !example ? `<ul class="weeks" style="margin-top:24px">${weeks.slice().reverse().map(w => `<li><span>${day(w.week)}: ${usd(w.spend)}, ${plural(w.calls + w.forms, 'lead')}</span><button class="mini" type="button" data-del="${w.week}">Delete</button></li>`).join('')}</ul>` : ''}</section>
<section class="sec noprint" id="terms"><h2>Find the wasted clicks</h2><p class="q">What people really typed before they clicked. The file is read here and goes nowhere.</p>${terms(i)}</section>`;
}

/* ---- the frame ---- */
$('.tabs').innerHTML = TABS.map(([k, t]) => `<button type="button" role="tab" id="t-${k}" data-tab="${k}" aria-controls="view">${t}</button>`).join('');
const VIEW = {plan, search, social, pages, tests: testPlan, week};
function draw() {
  const i = clean(raw); $$('.tabs button').forEach(b => { const on = b.dataset.tab === ui.tab; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; });
  $('#view').setAttribute('aria-labelledby', 't-' + ui.tab);
  $('#view').innerHTML = VIEW[ui.tab](i) + (ui.tab === 'week' ? '' : `<div class="sec noprint"><div class="acts"><button class="ag-btn quiet" type="button" data-do="pack">Download the whole pack</button><button class="ag-btn quiet" type="button" data-do="text">Copy the plan as text</button>${ui.tab === 'plan' || ui.tab === 'tests' ? '<button class="ag-btn quiet" type="button" data-do="print">Print this page</button>' : ''}</div><p class="hint" style="margin-top:12px">Google file, landing pages, pictures, captions and the steps to go live. Nothing is live until the client says yes.</p></div>`);
  if (ui.tab === 'pages') frames();
}
const go = (t, focus) => { ui.tab = t; try { history.replaceState(null, '', '#' + t); } catch { /* framed */ } draw(); if (focus) $('#t-' + t).focus(); };
$('.tabs').addEventListener('click', e => { const b = e.target.closest('[data-tab]'); if (b) { go(b.dataset.tab); const y = $('.tabs').getBoundingClientRect().top + scrollY - 8; if (scrollY > y) scrollTo(0, y); } });
$('.tabs').addEventListener('keydown', e => { const k = TABS.findIndex(t => t[0] === ui.tab), n = {ArrowRight: k + 1, ArrowLeft: k - 1, Home: 0, End: TABS.length - 1}[e.key]; if (n == null) return; e.preventDefault(); go(TABS[(n + TABS.length) % TABS.length][0], true); });

let FACE; const face = async () => FACE ??= await fetch('../launch/fonts/bricolage.woff2').then(r => { if (!r.ok) throw 0; return r.arrayBuffer(); }).then(b => { let s = ''; for (const c of new Uint8Array(b)) s += String.fromCharCode(c); return `@font-face{font-family:Bricolage;font-weight:200 800;src:url(data:font/woff2;base64,${btoa(s)})}`; }).catch(() => '');
async function png(ad, size) {
  const svg = poster(raw, ad, {size, photo, face: await face()}), [w, h] = SIZES[size], u = URL.createObjectURL(new Blob([svg], {type: 'image/svg+xml'}));
  try { const im = new Image(); im.src = u; await im.decode(); const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.drawImage(im, 0, 0); /* Safari paints the embedded font on the second pass */ await new Promise(r => setTimeout(r, 60)); g.drawImage(im, 0, 0, w, h); return await new Promise((ok, no) => c.toBlob(b => b ? ok(b) : no(new Error('no picture')), 'image/png')); } finally { URL.revokeObjectURL(u); }
}
async function shrink(file) { const b = await createImageBitmap(file, {imageOrientation: 'from-image'}), k = Math.min(1, 1600 / Math.max(b.width, b.height)), c = document.createElement('canvas'); c.width = Math.round(b.width * k); c.height = Math.round(b.height * k); c.getContext('2d').drawImage(b, 0, 0, c.width, c.height); return c.toDataURL('image/jpeg', .86); }
async function pack(btn) {
  btn.disabled = true; const was = btn.textContent;
  try { const list = files(raw), ads = socialAds(raw), sizes = Object.keys(SIZES); let n = 0;
    for (const a of ads) for (const s of sizes) { btn.textContent = `Drawing ${++n} of ${ads.length * sizes.length}`; list.push({name: `social/${a.id}-${s}.png`, data: new Uint8Array(await (await png(a, s)).arrayBuffer())}); }
    down(packName(raw) + '.zip', new Blob([zip(list)], {type: 'application/zip'})); say(`${list.length} files saved`);
  } catch { say('The pack could not be made. Try the single downloads.'); } finally { btn.disabled = false; btn.textContent = was; }
}
$('#view').addEventListener('click', async e => {
  const b = e.target.closest('button'); if (!b) return; const d = b.dataset, i = clean(raw), keep = (sel) => { const y = scrollY; draw(); scrollTo(0, y); $(sel)?.focus({preventScroll: true}); };
  if (d.svcp) { ui.svc = d.svcp; ui.spin = 0; return keep(`[data-svcp="${d.svcp}"]`); }
  if (d.size) { ui.size = d.size; return keep(`[data-size="${d.size}"]`); }
  if (d.png) { b.disabled = true; try { down(`${packName(raw)}-${d.png}-${ui.size}.png`, await png(socialAds(raw).find(a => a.id === d.png), ui.size)); say('Picture saved'); } catch { say('The picture could not be made'); } b.disabled = false; return; }
  if (d.cap) { const a = socialAds(raw).find(q => q.id === d.cap); return copy(`${a.text}\n\n${a.head}`); }
  if (d.del) { const w = weeks.find(q => q.week === d.del); if (w && confirm(`Delete the week of ${day(w.week)}?`)) { weeks = weeks.filter(q => q !== w); save(); draw(); } return; }
  const f = {csv: () => { const m = missing(i); if (m.length) return say(`First fill in ${listed(m)}`); down(packName(raw) + '-google.csv', editorCsv(raw), 'text/csv'); say('Saved. Everything in it is paused.'); }, spin: () => { ui.spin++; $('#serp').innerHTML = serp(i, searchAds(i).find(q => q.id === ui.svc)); },
    photo: () => { if (photo) { photo = ''; draw(); } else $('#photof').click(); }, page: () => down(landingName(i, ui.svc), landing(raw, ui.svc), 'text/html'), sheet: () => tab(proposal(raw)), openpage: () => tab(landing(raw, ui.svc)),
    example: () => { example = true; draw(); }, noexample: () => { example = false; draw(); }, print: () => print(), csvin: () => $('#csvf') ? $('#csvf').click() : (rep = null, draw(), $('#csvf').click()), csvout: () => { rep = null; draw(); $('#terms').scrollIntoView(); }, addneg: () => copy([...new Set(waste(rep, i, negatives(i)).rows.map(r => r.add))].join('\n')), pack: () => pack(b), text: () => copy(planText(raw))}[d.do]; if (f) f();
});
$('#view').addEventListener('change', async e => { if (e.target.id === 'csvf') { await openCsv(e.target.files[0]); return; } if (e.target.id === 'photof') { const f = e.target.files[0]; if (!f) return; try { photo = await shrink(f); draw(); } catch { say('That file is not a picture this browser can read'); } } if (e.target.id === 'p-bud' || e.target.id === 'p-split') { const id = e.target.id; draw(); $('#' + id).focus({preventScroll: true}); } });
$('#view').addEventListener('input', e => { if (e.target.type === 'range') e.target.style.setProperty('--at', at(+e.target.value, +e.target.min, +e.target.max)); if (e.target.id === 'p-bud') { put('money.budget', +e.target.value); e.target.setAttribute('aria-valuetext', usd(+e.target.value)); save(); planLive(); } if (e.target.id === 'p-split') { put('money.split', +e.target.value || '0'); $('#p-sp').textContent = e.target.value + '% search'; save(); planLive(); } });
$('#view').addEventListener('submit', e => { e.preventDefault(); const w = Object.fromEntries(new FormData(e.target)); if (![w.spend, w.clicks, w.calls, w.forms].some(v => v.trim())) return say('Type at least what was spent'); weeks = cleanWeeks([...weeks.filter(q => q.week !== w.week), w]); example = false; save(); draw(); say('Week saved'); scrollTo(0, 0); });
for (const t of ['dragover', 'dragleave', 'drop']) $('#view').addEventListener(t, e => { const d = e.target.closest?.('#drop'); if (!d) return; e.preventDefault(); d.classList.toggle('over', t === 'dragover'); if (t === 'drop') openCsv(e.dataTransfer.files[0]); });
addEventListener('resize', () => { if (ui.tab === 'pages') { const w = $('.wide'); if (w && w.clientWidth) { const k = w.clientWidth / 1280; $('iframe', w).style.transform = `scale(${k})`; w.style.height = 900 * k + 'px'; } } });
const mq = matchMedia('(min-width:1000px)'), fold = () => { $('#brief').open = mq.matches; }; mq.addEventListener('change', fold); fold();
if (raw.draft) save();
brief(); head(); draw();
/* one client, every tool (../oneclient.js, agency captain 12-26) */
import { offer } from '../oneclient.js?v=1';
offer('ads', (j) => { const now = clean(raw); if (!raw.sample && now.business && now.business !== j.name && !confirm('Open ' + j.name + ' here? Save the brief that is open first if you want to keep it.')) return false; clean(j); raw = j; weeks = []; photo = ''; brief(); changed(1); }, 'main');
