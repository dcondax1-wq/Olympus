// ATHENA, the knowledge archive (Omega, helper VAULT, 2026-12-08; directive §44). Read only.
// Organizes what the site already publishes, nothing new is claimed:
//   clio/hub.json   (tools/research_hub.py) works = live strategies, leads, decide = money decisions waiting, rejected, writeups
//   archive/index.json  the experiment library: runs (verdict adopted / rejected / open, 2026 + 2021-25 metrics), rejected ideas
// Search (every word must match), filters by kind and verdict, a family x kind matrix (the relationship view) that filters on tap,
// and a sheet per record with its evidence: the site page (Clio / Archive link) and the repo path as text. The hidden paper bot's name is
// replaced before anything reaches the page.
import { boot, getJSON, fmt, fresh, esc, sheet } from './kit.js';
import { etTime, waiting, onTap, hud, clean, WAIT } from './vlib.js';

const $ = (s) => document.querySelector(s);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const PAGE = 40;

boot({ art: 'bg-athena', nav: 'intel', back: 'gateway.html', backLabel: 'More', motes: 'gold',
  glows: [[50, 9, 210, 'v'], [50, 50, 150, 'v', 2], [50, 58, 120, 'g', 3.5]] });

const S = { all: [], kind: 'all', verdict: 'all', fam: '', q: '', shown: PAGE };
const KINDS = [['all', 'All'], ['live', 'Live'], ['lead', 'Leads'], ['decide', 'To decide'], ['rejected', 'Rejected'], ['writeup', 'Write-ups'], ['run', 'Experiments']];
const VERD = [['all', 'Any verdict'], ['adopted', 'Kept'], ['open', 'Open'], ['rejected', 'Rejected']];
const KLABEL = { live: 'live', lead: 'lead', decide: 'to decide', rejected: 'rejected', writeup: 'write-up', run: 'experiment' };

const go = (k) => () => { setKind(k); const r = $('#resH'); if (r) r.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
const HUD = hud({ w: 860, h: 1859, spacer: $('.at-band'), bottom: 1010, labels: [
  { x: 300, y: 640, html: '<span>Write-ups</span><b>…</b>', tap: go('writeup') },
  { x: 560, y: 870, html: '<span>Experiments</span><b>…</b>', tap: go('run') },
] });

// ------------------------------------------------------------------ normalize the records
const famOf = (s) => {
  const x = String(s || '').toLowerCase().trim();
  if (!x) return 'other';
  if (/\blit\b|zlarior/.test(x)) return 'lit';
  if (/atlas/.test(x)) return 'atlas';
  return x.split(/[\s/]+/)[0];
};
const dayOf = (s) => { const x = String(s || ''); return /^\d{4}-\d{2}-\d{2}/.test(x) ? x.slice(0, 10) : /^\d{2}-\d{2}-\d{2}$/.test(x) ? '20' + x : ''; };
const verdictOfText = (s) => { const x = String(s || '').toLowerCase(); return /reject|^no\b|failed|dead/.test(x) ? 'rejected' : /candidate|promising|watch/.test(x) ? 'open' : /adopt|\blive\b|kept|shipped/.test(x) ? 'adopted' : 'open'; };
const clioRead = (slug) => (slug ? `../clio/?read=${encodeURIComponent(slug)}` : '');
const clioItem = (id) => (id ? `../clio/?item=${encodeURIComponent(id)}` : '');

function build(C, A) {
  const out = [], seen = new Set();
  const add = (r) => { const k = r.kind + '|' + r.title.toLowerCase().slice(0, 80); if (seen.has(k)) return; seen.add(k); r.hay = [r.title, r.line, r.fam, r.slug, r.id, r.status].join(' ').toLowerCase(); out.push(r); };
  if (C) {
    arr(C.works).forEach((i) => add({ kind: 'live', verdict: 'adopted', title: clean(i.title), line: clean(i.line), text: clean(i.text), date: dayOf(i.since), fam: famOf(i.family || i.bot), slug: i.slug || '', id: i.id || '',
      usd: num(i.usd_month), real: num(i.real_usd) != null ? `${fmt.usd(i.real_usd, true)} real on ${i.real_n} trade${i.real_n === 1 ? '' : 's'} since ${i.since}` : '', file: 'clio/hub.json works', href: clioItem(i.id) || clioRead(i.slug) }));
    arr(C.decide).forEach((i) => add({ kind: 'decide', verdict: 'open', title: clean(i.title), line: clean(i.line), text: clean(i.text), date: dayOf(i.added), fam: famOf(i.family), slug: i.slug || '', id: i.id || '',
      usd: num(i.usd_month), status: clean([i.recommend && 'recommend: ' + i.recommend, i.status].filter(Boolean).join(' · ')), file: 'clio/hub.json decide', href: clioItem(i.id) }));
    arr(C.leads).forEach((i) => add({ kind: 'lead', verdict: 'open', title: clean(i.title), line: clean(i.line), text: clean(i.text), date: dayOf(i.date), fam: famOf(i.family), slug: i.slug || '', id: i.id || '',
      usd: num(i.usd_month), file: 'clio/hub.json leads', href: clioItem(i.id) || clioRead(i.slug) }));
    arr(C.rejected).forEach((i) => add({ kind: 'rejected', verdict: 'rejected', title: clean(i.title), line: clean(i.line), text: clean(i.text), date: dayOf(i.date), fam: famOf(i.family), slug: i.slug || '', id: i.id || '',
      usd: num(i.usd_month), file: 'clio/hub.json rejected', href: clioRead(i.slug) || clioItem(i.id) }));
    arr(C.writeups).forEach((i) => add({ kind: 'writeup', verdict: verdictOfText(i.status), title: clean(i.title), line: clean(i.summary), text: clean(i.summary), date: dayOf(i.date), fam: famOf(i.family), slug: i.slug || '',
      status: clean(i.status), usd: num(i.usd_month), file: 'clio/hub.json writeups', href: clioRead(i.slug) }));
  }
  if (A) {
    const cols = arr(A.cols), mc = arr(A.metric_cols), ix = (n) => cols.indexOf(n), V = arr(A.verdicts);
    const met = (m) => { if (!Array.isArray(m)) return null; const o = {}; mc.forEach((k, j) => { o[k] = m[j]; }); return o; };
    arr(A.runs).forEach((r) => {
      if (!Array.isArray(r)) return;
      const g = (n) => r[ix(n)], m26 = met(g('m26')), mold = met(g('mold')), id = String(g('id') || '');
      const mline = (m, lab) => (m && num(m.n) != null ? `${lab}: ${m.n} trades, PF ${num(m.pf) != null ? m.pf : '?'}, ${fmt.usd(m.per_month, true)}/mo` : '');
      add({ kind: 'run', verdict: V[g('verdict')] || 'open', title: clean(g('title')), line: clean([mline(m26, '2026'), mline(mold, '2021-25')].filter(Boolean).join(' · ')), text: clean(g('note')),
        date: dayOf(g('built')), fam: famOf(g('family')), slug: String(g('writeup') || ''), id, status: clean(g('status')), m26, mold,
        file: 'archive/index.json runs', href: `../archive/?q=${encodeURIComponent(id)}` });
    });
    arr(A.rejected).forEach((i) => add({ kind: 'rejected', verdict: 'rejected', title: clean(i.title), line: clean(String(i.text || '').slice(0, 220)), text: clean(i.text), date: dayOf((/\b(\d{4}-\d{2}-\d{2})\b/.exec(String(i.text || '')) || [])[1]),
      fam: famOf(i.title), slug: arr(i.writeups)[0] ? String(arr(i.writeups)[0]).replace(/\.md$/, '') : '', file: 'archive/index.json rejected', src: i.src, href: arr(i.writeups)[0] ? clioRead(String(arr(i.writeups)[0]).replace(/\.md$/, '')) : '../archive/' }));
  }
  // a write-up that is already a hub row (same slug) shows once in "All"; the Write-ups filter still lists it
  const hubSlugs = new Set(out.filter((r) => r.kind !== 'writeup' && r.kind !== 'run' && r.slug).map((r) => r.slug));
  out.forEach((r) => { if (r.kind === 'writeup' && hubSlugs.has(r.slug)) r.dup = true; });
  out.sort((a, b) => String(b.date).localeCompare(String(a.date)));
  return out;
}

// ------------------------------------------------------------------ filters + list
function match(r) {
  if (S.kind !== 'all' && r.kind !== S.kind) return false;
  if (S.kind === 'all' && r.dup) return false;
  if (S.verdict !== 'all' && r.verdict !== S.verdict) return false;
  if (S.fam && r.fam !== S.fam) return false;
  if (S.q) for (const w of S.q.split(/\s+/)) if (w && r.hay.indexOf(w) < 0) return false;
  return true;
}
function chips() {
  const cnt = (k) => S.all.filter((r) => (k === 'all' ? !r.dup : r.kind === k)).length;
  $('#kinds').innerHTML = KINDS.map(([k, l]) => `<button type="button" class="at-chip${S.kind === k ? ' on' : ''}" data-k="${k}" aria-pressed="${S.kind === k}">${esc(l)} <small>${fmt.int(cnt(k))}</small></button>`).join('');
  $('#verdicts').innerHTML = VERD.map(([k, l]) => `<button type="button" class="at-chip v${S.verdict === k ? ' on' : ''}" data-v="${k}" aria-pressed="${S.verdict === k}">${esc(l)}</button>`).join('') +
    (S.fam ? `<button type="button" class="at-chip f on" data-f="">${esc(S.fam)} ×</button>` : '');
  $('#kinds').querySelectorAll('button').forEach((b) => { b.onclick = () => setKind(b.dataset.k); });
  $('#verdicts').querySelectorAll('button[data-v]').forEach((b) => { b.onclick = () => { S.verdict = b.dataset.v; S.shown = PAGE; chips(); list(); }; });
  const f = $('#verdicts').querySelector('button[data-f]'); if (f) f.onclick = () => { S.fam = ''; S.shown = PAGE; chips(); list(); rel(); };
}
function setKind(k) { S.kind = k; S.shown = PAGE; chips(); list(); }

function list() {
  const box = $('#res'), hit = S.all.filter(match);
  $('#resT').textContent = S.kind === 'all' ? 'Records' : (KINDS.find((x) => x[0] === S.kind) || [0, 'Records'])[1];
  $('#resN').textContent = `${fmt.int(hit.length)} of ${fmt.int(S.all.filter((r) => !r.dup).length)}` + (S.kind === 'run' && S.runsAll > S.runsHere ? ` · the newest ${fmt.int(S.runsHere)} of ${fmt.int(S.runsAll)} runs (all in Archive)` : '');
  if (!S.all.length) return;
  if (!hit.length) { box.innerHTML = '<div class="o-empty">Nothing matches. Try fewer words or another kind.</div>'; $('#more').hidden = true; return; }
  box.innerHTML = hit.slice(0, S.shown).map((r, k) => `<div class="o-row at-row" data-k="${k}"><div class="t">
      <div class="at-t">${esc(r.title)}</div>
      <small><span class="at-kind ${r.kind}">${esc(KLABEL[r.kind] || r.kind)}</span>${r.verdict && (r.kind === 'writeup' || r.kind === 'run') ? `<span class="at-vd ${r.verdict}">${esc(r.verdict === 'adopted' ? 'kept' : r.verdict)}</span>` : ''} ${esc([r.date ? etTime(r.date) : '', r.fam].filter(Boolean).join(' · '))}</small>
      ${r.line ? `<small class="at-l">${esc(r.line.slice(0, 160))}${r.line.length > 160 ? '…' : ''}</small>` : ''}</div></div>`).join('');
  box.querySelectorAll('.at-row').forEach((el) => onTap(el, () => open(hit[+el.dataset.k])));
  $('#more').hidden = hit.length <= S.shown;
}
$('#more').onclick = () => { S.shown += PAGE; list(); };
let qt = 0;
$('#q').addEventListener('input', (e) => { clearTimeout(qt); qt = setTimeout(() => { S.q = String(e.target.value || '').toLowerCase().trim(); S.shown = PAGE; list(); }, 120); });

// the record's sheet: what it says, the numbers it states, its evidence, and its relations (same write-up / same family)
function open(r) {
  const linked = r.slug ? S.all.filter((x) => x !== r && x.slug === r.slug).slice(0, 6) : [];
  const famN = S.all.filter((x) => x.fam === r.fam).length;
  const kv = [['Kind', KLABEL[r.kind] || r.kind], ['Verdict', r.verdict === 'adopted' ? 'kept' : r.verdict], ['Date', r.date ? etTime(r.date, { year: 1 }) : ''], ['Family', r.fam], ['Status', r.status],
    ['Backtest $/month', r.usd != null ? fmt.usd(r.usd) + ' (past trades, not a promise)' : ''], ['Real so far', r.real],
    ['2026', r.m26 ? `${r.m26.n} trades · ${r.m26.tpw}/wk · PF ${r.m26.pf} · net ${fmt.usd(r.m26.net, true)} · ${fmt.usd(r.m26.per_month, true)}/mo` : ''],
    ['2021-25', r.mold ? `${r.mold.n} trades · ${r.mold.tpw}/wk · PF ${r.mold.pf} · net ${fmt.usd(r.mold.net, true)} · ${fmt.usd(r.mold.per_month, true)}/mo` : '']]
    .filter((x) => x[1] != null && x[1] !== '').map((x) => `<dt>${esc(x[0])}</dt><dd>${esc(x[1])}</dd>`).join('');
  const repo = r.slug ? `research/writeups/${r.slug}.md` : r.src ? String(r.src) : '';
  sheet({ title: r.title.length > 90 ? r.title.slice(0, 88) + '…' : r.title, html:
    `<dl class="o-kv v-kv">${kv}</dl>${r.text && r.text !== r.title ? `<p class="at-text">${esc(r.text.slice(0, 1400))}${r.text.length > 1400 ? '…' : ''}</p>` : ''}
    <h3 class="at-sh">Evidence</h3><div class="at-ev">${r.href ? `<a class="o-btn v" href="${esc(r.href)}">Open on the site</a>` : ''}
      <div class="v-src">Published in ${esc(r.file)}${repo ? ` · repo: <span class="v-code">${esc(repo)}</span>` : ''}${r.id ? ` · id <span class="v-code">${esc(r.id)}</span>` : ''}</div></div>
    <h3 class="at-sh">Related</h3><div class="at-relx">${linked.length ? linked.map((x) => `<div class="at-ln"><span class="at-kind ${x.kind}">${esc(KLABEL[x.kind])}</span> ${esc(x.title.slice(0, 90))}</div>`).join('') : '<div class="dim">No other record shares its write-up.</div>'}
      <button type="button" class="o-btn at-fam" data-f="${esc(r.fam)}">All ${fmt.int(famN)} in “${esc(r.fam)}”</button></div>` });
  const b = document.querySelector('.o-sheet .at-fam');
  if (b) b.onclick = () => { S.fam = r.fam; S.kind = 'all'; S.shown = PAGE; chips(); list(); rel(); document.querySelector('.o-sheet .x').click(); setTimeout(() => $('#resH').scrollIntoView({ behavior: 'smooth' }), 320); };
}

// ------------------------------------------------------------------ relationship view: family x kind
const COLS = [['live', 'Live'], ['lead', 'Leads'], ['decide', 'Decide'], ['rejected', 'Rej.'], ['writeup', 'Docs'], ['run', 'Runs']];
function rel() {
  const box = $('#rel');
  if (!S.all.length) return;
  const fams = {};
  S.all.forEach((r) => { const f = fams[r.fam] || (fams[r.fam] = { n: 0 }); f.n++; f[r.kind] = (f[r.kind] || 0) + 1; });
  const top = Object.entries(fams).sort((a, b) => b[1].n - a[1].n).slice(0, 9);
  const mx = Math.max(1, ...top.flatMap(([, f]) => COLS.map(([k]) => f[k] || 0)));
  box.innerHTML = `<div class="at-grid" style="--cols:${COLS.length}"><span></span>${COLS.map(([, l]) => `<span class="at-gh">${esc(l)}</span>`).join('')}` +
    top.map(([name, f], i) => { const x = i >= 3 ? ' at-xr' : ''; return `<button type="button" class="at-gf${S.fam === name ? ' on' : ''}${x}" data-f="${esc(name)}">${esc(name)}</button>` +
      COLS.map(([k]) => { const v = f[k] || 0; return v ? `<button type="button" class="at-gc${x}" data-f="${esc(name)}" data-k="${k}" style="--a:${(0.12 + 0.6 * Math.sqrt(v / mx)).toFixed(2)}" aria-label="${esc(`${v} ${k} in ${name}`)}">${fmt.int(v)}</button>` : `<span class="at-g0${x}">·</span>`; }).join(''); }).join('') + '</div>' +
    (top.length > 3 ? `<button type="button" class="at-tog" id="relTog" aria-expanded="${box.classList.contains('open')}">${box.classList.contains('open') ? 'Fewer programs' : `All ${top.length} programs`}</button>` : '') +
    '<p class="o-note">Each row is a program (family); each number is how many records of that kind it has (Rej. = rejected, Docs = write-ups, Runs = stored experiments). Tap to see them.</p>';
  const tg = box.querySelector('#relTog'); if (tg) tg.onclick = () => { box.classList.toggle('open'); rel(); };
  box.querySelectorAll('button[data-f]').forEach((b) => { b.onclick = () => { S.fam = S.fam === b.dataset.f && !b.dataset.k ? '' : b.dataset.f; S.kind = b.dataset.k || 'all'; S.shown = PAGE; chips(); list(); rel(); $('#resH').scrollIntoView({ behavior: 'smooth', block: 'start' }); }; });
}

(async () => {
  const [C, A] = await Promise.all([getJSON('clio/hub.json', 9000), getJSON('archive/index.json', 9000)]);
  const ages = $('#ages');
  const chip = (t, lab, sla) => { const c = document.createElement('span'); ages.appendChild(c); fresh(c, t, sla, lab); if (!t) c.textContent = lab + ': ' + WAIT; };
  chip(C && C.built ? C.built + 'T23:59:00-05:00' : null, 'Clio hub', 72 * 3600);
  chip(A && A.built ? A.built + 'T23:59:00-05:00' : null, 'Archive', 7 * 86400);
  if (!C && !A) { waiting($('#res'), 'clio/hub.json and archive/index.json did not load'); waiting($('#rel'), 'no research file loaded'); chips(); HUD.set(0, `<span>Write-ups</span><b>${WAIT}</b>`); HUD.set(1, `<span>Experiments</span><b>${WAIT}</b>`); return; }
  S.all = build(C, A);
  S.runsHere = S.all.filter((r) => r.kind === 'run').length; S.runsAll = A && A.counts && num(A.counts.runs) != null ? A.counts.runs : S.runsHere;
  HUD.set(0, `<span>Write-ups</span><b>${fmt.int(S.all.filter((r) => r.kind === 'writeup').length)}</b>`);
  HUD.set(1, `<span>Experiments</span><b>${A && A.counts && num(A.counts.runs) != null ? fmt.int(A.counts.runs) + ' runs' : fmt.int(S.all.filter((r) => r.kind === 'run').length)}</b>`);
  try { const q = new URLSearchParams(location.search).get('q'); if (q) { $('#q').value = q; S.q = q.toLowerCase(); } } catch (e) { /* none */ }
  chips(); list(); rel();
  if (!C) $('#resN').textContent += ' · clio/hub.json: ' + WAIT;
  if (!A) $('#resN').textContent += ' · archive/index.json: ' + WAIT;
})();
