// REACTOR (omega/reactor.html, 2026-12-08, BRAIN screens): the research engine. ES module, GET only, never changes anything.
// The schedules below are the scheduled tasks as set (checked 2026-12-08, New York time). Everything else is read from published files:
// "last output" = the time stamp inside the job's own file; completed / failed only where a file says so (cronos/status.json tasks,
// olympus/sla.json per-file status). The core's glow = Research Hub items dated in the last 14 days. No file -> "waiting for data".
import { boot, getJSON, esc, sheet, fresh, mode } from './kit.js';
import { loadHub, hubCounts, recentOf, when, ageText, etStamp, etParts, int } from './cortex.js?v=1';

const $ = (id) => document.getElementById(id);
boot({ art: 'bg-reactor', nav: 'intel', motes: 'gold', back: 'prometheus.html', backLabel: 'Brain', glows: [[50, 31, 230, 'v', 0], [50, 50, 160, 'g', 2.5]] });

const ALL = [0, 1, 2, 3, 4, 5, 6], WK = [1, 2, 3, 4, 5];
const hours = (hs, m, d) => hs.map((h) => [d, h, m]);
const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
// id, name, short dial label, ring (0 = outer: nightly; 1 = finder ring; 2 = hourly ring; -1 = list only), runs [[days, h, m]], words
const JOBS = [
  { id: 'learn', name: 'Nightly market learning', short: 'Learning', ring: 0, at: [[WK, 20, 47]], when: '20:47 ET · Mon–Fri', win: 90, sla: 72,
    does: ['Pulls the newest NQ futures bars', 'Writes the Brain journal, the idea mill and the forecaster', 'Checks each bot against its health band and the live-vs-backtest twin', 'Rebuilds the NQ site data, the Brain hub and the Research Hub'],
    writes: ['research/hub.json (Research Hub)', 'brain/learn.json (Brain learning)', 'nq/*.json site data'], proofs: ['hub', 'learn'],
    limits: ['Its own run log is not published: a run that crashed before shipping leaves only the old files.', 'Research only: it never changes what the live bot trades.'] },
  { id: 'harvest', name: 'Order-flow harvest', short: 'Harvest', ring: 0, at: [[ALL, 20, 7]], when: '20:07 ET · daily', win: 60, sla: 36, quiet: true,
    does: ['Collects the order-flow pages the PC sent (real trades, quote-rule sides)', 'Rebuilds the order-flow days, the newest footprint and the paper verdicts'],
    writes: ['nq/of_days.json', 'nq/of_strip.json', 'nq/of_room.json'], proofs: ['ofdays', 'ofroom'],
    limits: ['A night with no new pages writes nothing, so "last output" is the last night that had new pages.', 'Paper research only.'], link: ['poseidon.html', 'Poseidon · the order flow'] },
  { id: 'hubs', name: 'Market Brain hub keeper', short: 'Hub keeper', ring: 0, at: [[[0, 1, 2, 3, 4], 21, 41]], when: '21:41 ET · Sun–Thu', win: 60, sla: 72, quiet: true,
    does: ['Builds the Market Brain hubs (day plan, news, liquidity, twins, intermarket, order flow, edge)', 'Grades the previous day’s calls and adds them to the running score', 'Improves one hub, walk-forward only'],
    writes: ['nq/hubs/*.json', 'nq/hubs/scores.json'], proofs: ['scores'],
    limits: ['Its work lands on the site only after the lead merges it, so the newest graded day can lag.', 'Research only.'], link: ['../nq/market.html', 'NQ Market Brain'] },
  { id: 'cronos', name: 'CRONOS site refresh', short: 'CRONOS', ring: 0, at: [[WK, 23, 30]], when: '23:30 ET · Mon–Fri', win: 60, sla: 72,
    does: ['Rebuilds FATES, ODEON and PANTHEON (the website’s research reels and states)', 'Publishes its task log (cronos/status.json)'],
    writes: ['cronos/status.json', 'fates/fates.json', 'odeon/trades.json', 'pantheon/pantheon.json'], proofs: ['cronos'],
    limits: ['Website data only.', 'Set up on Dec 7: until its first published log, the page says "no job log published".'] },
  { id: 'weekly', name: 'Weekly market learning', short: 'Weekly', ring: 0, at: [[[0], 18, 41]], when: '18:41 ET · Sundays', win: 120, sla: 192,
    does: ['Adds the week’s trades to the learning files', 'Tests at most 2 pre-registered fixes per pillar on held-out data', 'Writes a Decide card only if a fix passes'],
    writes: ['research/hub.json', 'brain/learn.json'], proofs: ['hub', 'learn'],
    limits: ['Shares its output files with the nightly run, so the time stamp cannot tell the two apart.', 'No live rule changes without the owner’s yes.'] },
  { id: 'finder', name: 'Finder loop', short: 'Finder', ring: 1, at: [[ALL, 9, 30], [ALL, 12, 30], [ALL, 15, 30], [ALL, 18, 30], [ALL, 21, 30]], when: 'every 3 h · 09:30–21:30 ET', win: 60, sla: 0,
    does: ['Reads the board and the state file', 'Checks bot and money risk, the live site, data truth and red tests', 'Adds what it can prove to the findings ledger and fixes what is safe'],
    writes: ['research/findings/LEDGER.md (in the repo, not on the site)'], proofs: [],
    limits: ['It publishes no file of its own, so the page cannot prove when it last ran.'] },
  { id: 'health', name: 'Health watch', short: 'Health', ring: 2, at: hours(range(0, 23), 41, ALL), when: 'hourly at :41', win: 15, sla: 4, quiet: true,
    does: ['Checks the PC report, the accounts, the 7-day clocks and the published files', 'Pushes the health lines to nq/updates.json'],
    writes: ['nq/updates.json'], proofs: ['updates'],
    limits: ['It pushes only when a line changes or every 3 hours, so a quiet hour leaves no new time stamp.'] },
  { id: 'pcwatch', name: 'PC silent watch', short: 'PC watch', ring: -1, at: hours([...range(0, 15), ...range(18, 23)], 17, [0, 1, 2, 3, 4, 5]), when: 'hourly at :17 · market hours', win: 10, sla: 0,
    does: ['Checks that the PC and the bot server are still reporting', 'Sends one loud phone line only if they went silent'],
    writes: ['nothing on the site (a phone alert only when something is wrong)'], proofs: [],
    limits: ['It publishes no file, so the page cannot prove when it last ran.'] },
];
const byId = (id) => JOBS.find((j) => j.id === id);
const WD = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };

// ------------------------------------------------------------------------------------------------ schedule math (New York clock)
/** the New York weekday + hour of a whole UTC hour (New York is a whole-hour offset, so its hours start with the UTC hours) */
const HC = new Map();
function etHour(H) { if (HC.has(H)) return HC.get(H); const p = etParts(H), v = p ? { dow: WD[p.wd], h: p.h } : null; if (HC.size > 4000) HC.clear(); HC.set(H, v); return v; }
/** scheduled run times in (a, b], seconds; capped at 45 days */
function runsIn(job, a, b) {
  const out = []; let H = Math.floor(Math.max(a, b - 45 * 86400) / 3600) * 3600;
  for (; H <= b; H += 3600) {
    const e = etHour(H); if (!e) continue;
    job.at.forEach(([d, h, m]) => { const t = H + m * 60; if (h === e.h && d.indexOf(e.dow) >= 0 && t > a && t <= b) out.push(t); });
  }
  return out;
}
function nextRun(job, now) {
  for (let H = Math.floor(now / 3600) * 3600, end = now + 8 * 86400; H <= end; H += 3600) {
    const e = etHour(H); if (!e) continue;
    let best = null;
    job.at.forEach(([d, h, m]) => { const t = H + m * 60; if (h === e.h && d.indexOf(e.dow) >= 0 && t > now && (best == null || t < best)) best = t; });
    if (best != null) return best;
  }
  return null;
}
const inWords = (s) => (s < 90 ? 'now' : s < 3600 ? Math.round(s / 60) + ' min' : s < 86400 ? Math.floor(s / 3600) + ' h ' + String(Math.round((s % 3600) / 60)).padStart(2, '0') + ' min' : Math.round(s / 86400) + ' d');
const dayW = (d) => { try { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }) + ' (date only)'; } catch (e) { return String(d); } };
const hm = (t) => { const p = etParts(t); return p ? p.hm : '—'; };

// ------------------------------------------------------------------------------------------------ the proof files
const src = { hub: null, learn: null, edge: null, upd: null, sla: null, ofd: null, ofr: null, sc: null, cr: null, loaded: false };
function proof(k) {
  if (k === 'hub' && src.hub && src.hub.t) { const d = /^\d{4}-\d{2}-\d{2}$/.test(String(src.hub.built)); return { t: src.hub.t, file: src.hub.src, what: 'Research Hub built', exact: d ? dayW(src.hub.built) : src.hub.built, dateOnly: d }; }
  if (k === 'learn' && src.learn && src.learn.built_from) return { t: when(String(src.learn.built_from)), file: 'brain/learn.json', what: 'Brain learning built', exact: String(src.learn.built_from) };
  if (k === 'ofdays' && src.ofd && src.ofd.made) return { t: Number(src.ofd.made), file: 'nq/of_days.json', what: 'Order-flow days made' };
  if (k === 'ofroom' && src.ofr && src.ofr.verdict && src.ofr.verdict.made) return { t: when(src.ofr.verdict.made), file: 'nq/of_room.json', what: 'Order-flow verdict made' };
  if (k === 'scores' && src.sc && Array.isArray(src.sc.days) && src.sc.days.length) { const d = src.sc.days[src.sc.days.length - 1].day; return { t: when(String(d)), file: 'nq/hubs/scores.json', what: 'Newest graded day', exact: dayW(String(d)), dateOnly: true }; }
  if (k === 'cronos' && src.cr && src.cr.published && src.cr.t) return { t: Number(src.cr.t), file: 'cronos/status.json', what: 'CRONOS log published', exact: src.cr.built };
  if (k === 'updates' && src.upd && src.upd.t) return { t: Number(src.upd.t), file: 'nq/updates.json', what: 'Health lines pushed' };
  if (k === 'edge' && src.edge && src.edge.built) return { t: when(src.edge.built), file: 'edge.json', what: 'Edge lights built (tools/edge_health.py)' };
  if (k === 'sla' && src.sla && src.sla.built) return { t: when(src.sla.built), file: 'olympus/sla.json', what: 'Site published (freshness file built)' };
  return null;
}
/** a job's newest proof + how its output compares with its schedule */
function jobState(job, now) {
  const ps = job.proofs.map(proof).filter((p) => p && p.t), last = ps.sort((a, b) => b.t - a.t)[0] || null;
  if (!job.proofs.length) return { job, kind: 'none', last: null, ps, since: 0 };
  if (!last) return { job, kind: job.id === 'cronos' && src.cr && src.cr.published === false ? 'nolog' : 'wait', last: null, ps, since: 0 };
  const age = now - last.t, since = job.quiet ? 0 : runsIn(job, last.t, now - job.win * 60).length;
  const kind = age <= job.sla * 3600 ? 'ok' : age <= job.sla * 3 * 3600 ? 'aging' : 'stale';
  return { job, kind, last, ps, since };
}
const KIND = { ok: 'on time', aging: 'late', stale: 'old', wait: 'waiting for data', nolog: 'no log published yet', none: 'no published file' };

// ------------------------------------------------------------------------------------------------ the dial over the painted core
const ART_W = 860, ART_H = 1863, CORE = { x: 432, y: 568, r: 168 };   // measured on bg-reactor-860.webp
function painted() {
  const bw = window.innerWidth || 393, bh = (window.innerHeight || 852) * 1.18, s = Math.max(bw / ART_W, bh / ART_H);
  const ox = (bw - ART_W * s) / 2, X = ox + CORE.x * s, Y = CORE.y * s;
  return { cx: bw / 2 + (X - bw / 2) * 1.02, cy: bh / 2 + (Y - bh / 2) * 1.02, r: CORE.r * s * 1.02 };
}
const ang = (h, m) => ((((h + m / 60) - 12) / 24) * 360) * Math.PI / 180;        // noon at the top, midnight at the bottom, clockwise
const pt = (cx, cy, r, a) => [cx + r * Math.sin(a), cy - r * Math.cos(a)];
const f1 = (v) => v.toFixed(1);
let states = [], hub = null, n14 = null;
function dial() {
  const svg = $('dial'), stage = $('stage'); if (!svg || !stage) return;
  const p = painted(), rect = stage.getBoundingClientRect(), top = rect.top + (window.scrollY || 0), left = rect.left;
  if (rect.width < 100 || mode() === 'terminal') return;                  // hidden in Terminal: nothing to draw
  const cx = p.cx - left, cy = p.cy - top, R = Math.min(p.r * 1.3, (rect.width / 2) - 58), W = rect.width;
  const H = Math.round(cy + R + 64); stage.style.setProperty('--rx-h', H + 'px');
  svg.setAttribute('viewBox', `0 0 ${f1(W)} ${H}`); svg.setAttribute('width', f1(W)); svg.setAttribute('height', String(H));
  const now = Date.now() / 1000, np = etParts(now), k = n14 == null ? 0 : Math.min(1, n14 / 12);
  const st = (id) => states.find((s) => s.job.id === id) || { kind: 'wait' };
  let h = `<defs><radialGradient id="rxCore"><stop offset="0" stop-color="#f3e6ff" stop-opacity="${(0.25 + 0.55 * k).toFixed(2)}"/><stop offset=".35" stop-color="#b57cff" stop-opacity="${(0.18 + 0.4 * k).toFixed(2)}"/><stop offset="1" stop-color="#7a3cff" stop-opacity="0"/></radialGradient></defs>`;
  h += `<circle class="rx-core" cx="${f1(cx)}" cy="${f1(cy)}" r="${f1(p.r * 1.05)}" fill="url(#rxCore)" style="--k:${k.toFixed(2)}"/>`;
  h += `<circle cx="${f1(cx)}" cy="${f1(cy)}" r="${f1(R)}" class="rx-ring"/>`;
  for (let i = 0; i < 24; i++) { const a = ang(i, 0), [x1, y1] = pt(cx, cy, R - 3, a), [x2, y2] = pt(cx, cy, R + (i % 6 ? 3 : 6), a); h += `<line x1="${f1(x1)}" y1="${f1(y1)}" x2="${f1(x2)}" y2="${f1(y2)}" class="rx-tick${i % 6 ? '' : ' big'}"/>`; }
  [[12, 'noon', R - 40], [18, '6 pm', R + 10], [0, 'midnight', R - 40], [6, '6 am', R + 10]].forEach(([hh, t, r]) => { const [x, y] = pt(cx, cy, r, ang(hh, 0)); h += `<text x="${f1(x)}" y="${f1(y + 3.5)}" text-anchor="${hh === 18 ? 'start' : hh === 6 ? 'end' : 'middle'}" class="rx-hl">${t}</text>`; });
  // inner rings: the finder (5 a day) and the hourly health watch
  const rF = R - 15, rH = R - 27;
  h += `<circle cx="${f1(cx)}" cy="${f1(cy)}" r="${f1(rF)}" class="rx-ring in"/><circle cx="${f1(cx)}" cy="${f1(cy)}" r="${f1(rH)}" class="rx-ring in"/>`;
  JOBS.filter((j) => j.ring === 1 || j.ring === 2).forEach((j) => {
    const r = j.ring === 1 ? rF : rH, s = st(j.id).kind;
    j.at.filter((a, i, arr) => arr.findIndex((b) => b[1] === a[1] && b[2] === a[2]) === i).forEach(([, hh, mm]) => {
      const [x, y] = pt(cx, cy, r, ang(hh, mm));
      h += `<g class="rx-n ${s} r${j.ring}" data-id="${j.id}"><circle cx="${f1(x)}" cy="${f1(y)}" r="${j.ring === 1 ? 12 : 9}" class="hit"/><circle cx="${f1(x)}" cy="${f1(y)}" r="${j.ring === 1 ? 3.4 : 2}" class="dot"/></g>`;
    });
  });
  // the nightly jobs on the outer ring, labelled outside
  const nxt = JOBS.map((j) => ({ j, t: nextRun(j, now) })).filter((x) => x.t && x.j.ring === 0).sort((a, b) => a.t - b.t)[0];
  JOBS.filter((j) => j.ring === 0).forEach((j) => {
    const [, hh, mm] = j.at[0], a = ang(hh, mm), [x, y] = pt(cx, cy, R, a), [lx, ly] = pt(cx, cy, R + 13, a), s = st(j.id).kind;
    const right = Math.sin(a) >= 0;
    h += `<g class="rx-n ${s} r0${nxt && nxt.j === j ? ' next' : ''}" data-id="${j.id}"><circle cx="${f1(x)}" cy="${f1(y)}" r="20" class="hit"/>`
      + `<circle cx="${f1(x)}" cy="${f1(y)}" r="9" class="halo"/><circle cx="${f1(x)}" cy="${f1(y)}" r="5" class="dot"/>`
      + `<text x="${f1(lx + (right ? 3 : -3))}" y="${f1(ly + 4)}" text-anchor="${right ? 'start' : 'end'}" class="rx-lab">${esc(j.short)}</text></g>`;
  });
  // now: the gold hand
  if (np) {
    const a = ang(np.h, np.m), [x1, y1] = pt(cx, cy, p.r * 0.55, a), [x2, y2] = pt(cx, cy, R + 5, a);
    h += `<line x1="${f1(x1)}" y1="${f1(y1)}" x2="${f1(x2)}" y2="${f1(y2)}" class="rx-hand"/><circle cx="${f1(x2)}" cy="${f1(y2)}" r="3.5" class="rx-hand-d"/>`;
  }
  svg.innerHTML = h;
  svg.querySelectorAll('.rx-n').forEach((g) => { g.addEventListener('click', () => open(g.dataset.id)); });
  const nw = $('now');
  nw.style.top = (cy + R + 26) + 'px';
  nw.innerHTML = np ? `<b>Now ${esc(np.hm)} ET</b>` + (nxt ? ` · next nightly job: ${esc(nxt.j.short)} ${esc(hm(nxt.t))} (in ${esc(inWords(nxt.t - now))})` : '') : '';
}

// ------------------------------------------------------------------------------------------------ the lists
const chip = (s) => {
  if (s.kind === 'none') return '<span class="o-fresh rx-none">no published file</span>';
  if (s.kind === 'wait') return '<span class="o-fresh">waiting for data</span>';
  if (s.kind === 'nolog') return '<span class="o-fresh rx-none">no log yet</span>';
  return `<span class="o-fresh ${s.kind === 'ok' ? 'ok' : s.kind}">output ${esc(ageText(s.last.t))}${s.kind === 'stale' ? ' · old' : ''}</span>`;
};
function render() {
  const now = Date.now() / 1000;
  states = JOBS.map((j) => jobState(j, now));
  const proven = states.filter((s) => s.kind !== 'none'), ok = proven.filter((s) => s.kind === 'ok');
  $('sJobs').textContent = String(JOBS.length); $('sJobsI').textContent = proven.length + ' publish a file';
  if (src.loaded) { $('sOk').textContent = ok.length + ' of ' + proven.length; $('sOkI').textContent = 'newest output within its limit'; }
  $('jobs').innerHTML = states.map((s) => {
    const nx = nextRun(s.job, now);
    return `<button class="o-row rx-job" data-id="${s.job.id}"><i class="rx-dot ${s.kind}"></i><div class="t"><div>${esc(s.job.name)}</div><small>${esc(s.job.when)}${nx ? ' · next in ' + esc(inWords(nx - now)) : ''}</small></div>${chip(s)}</button>`;
  }).join('');
  $('jobs').querySelectorAll('.rx-job').forEach((b) => { b.onclick = () => open(b.dataset.id); });
  $('jobsT').innerHTML = '<thead><tr><th>Job</th><th>When (ET)</th><th>Next</th><th>Last output</th><th>File</th><th>State</th></tr></thead><tbody>'
    + states.map((s) => { const nx = nextRun(s.job, now); return `<tr data-id="${s.job.id}"><td>${esc(s.job.name)}</td><td>${esc(s.job.when)}</td><td class="n">${nx ? esc(inWords(nx - now)) : '—'}</td><td class="n">${s.last ? esc(s.last.dateOnly ? s.last.exact : etStamp(s.last.t)) : '—'}</td><td class="f">${s.last ? esc(s.last.file) : s.kind === 'none' ? 'none published' : s.kind === 'nolog' ? 'cronos/status.json' : 'waiting'}</td><td class="k ${s.kind}">${esc(KIND[s.kind])}${s.since ? ' · ' + s.since + ' runs, no new output' : ''}</td></tr>`; }).join('') + '</tbody>';
  $('jobsT').querySelectorAll('tbody tr').forEach((r) => { r.onclick = () => open(r.dataset.id); });
  outputs(); cronos(); slaView(); flow(); core(); dial();
}
function outputs() {
  const ks = ['sla', 'updates', 'edge', 'cronos', 'ofroom', 'ofdays', 'scores', 'hub', 'learn'];
  const SLA = { sla: 36, updates: 4, edge: 36, cronos: 72, ofroom: 72, ofdays: 36, scores: 72, hub: 72, learn: 72 };
  const ps = ks.map((k) => ({ k, p: proof(k) })).filter((x) => x.p).sort((a, b) => b.p.t - a.p.t);
  const missing = ks.filter((k) => !proof(k));
  $('outs').innerHTML = (ps.map(({ k, p }) => `<div class="o-row"><div class="t"><div>${esc(p.what)}</div><small>${esc(p.file)} · ${esc(p.dateOnly ? p.exact : etStamp(p.t))}</small></div><span class="o-fresh" data-k="${k}"></span></div>`).join('')
    + (missing.length ? `<div class="o-row"><div class="t"><div class="dim">Not published (yet)</div><small class="wrap">${esc(missing.map((k) => ({ sla: 'olympus/sla.json', updates: 'nq/updates.json', edge: 'edge.json', cronos: 'cronos/status.json (published: false)', ofroom: 'nq/of_room.json', ofdays: 'nq/of_days.json', scores: 'nq/hubs/scores.json', hub: 'research/hub.json', learn: 'brain/learn.json' }[k])).join(' · '))}</small></div></div>` : ''))
    || '<div class="o-row"><div class="t"><div>Waiting for data</div><small>no job file could be read</small></div></div>';
  $('outs').querySelectorAll('[data-k]').forEach((el) => { const p = proof(el.dataset.k); fresh(el, p.t, SLA[el.dataset.k] * 3600); });
}
function cronos() {
  const c = src.cr, T = c && c.published && c.tasks && typeof c.tasks === 'object' ? Object.values(c.tasks) : null;
  if (!c) { $('cronosNote').textContent = ''; $('cronos').innerHTML = '<div class="o-row"><div class="t"><div>Waiting for data</div><small>cronos/status.json could not be read</small></div></div>'; return; }
  if (!T || !T.length) {
    $('cronosNote').textContent = 'no job log published';
    $('cronos').innerHTML = `<div class="o-row"><div class="t"><div>No job log published yet</div><small class="wrap">cronos/status.json says published: false${c.note ? ' (' + esc(String(c.note)) + ')' : ''}. The nightly run was set up on Dec 7; its first log should appear after 23:30 ET on a weeknight.</small></div></div>`;
    return;
  }
  $('cronosNote').textContent = 'log ' + ageText(Number(c.t));
  $('cronos').innerHTML = T.sort((a, b) => String(a.task).localeCompare(String(b.task))).map((x) => {
    const okk = x.ok === true, bad = x.ok === false;
    return `<div class="o-row"><i class="rx-dot ${okk ? 'ok' : bad ? 'stale' : 'wait'}"></i><div class="t"><div>${esc(String(x.task || x.app || 'task'))} <span class="dim">· ${esc(String(x.cadence || ''))}</span></div><small class="wrap">${okk ? 'completed' : bad ? 'failed: ' + esc(String(x.error || 'no reason given')) : 'no result stated'}${x.last_run_t ? ' · ran ' + esc(etStamp(Number(x.last_run_t))) : ''}${x.seconds != null ? ' · ' + esc(String(x.seconds)) + ' s' : ''}${x.note ? ' · ' + esc(String(x.note)) : ''}</small></div></div>`;
  }).join('');
}
let slaAll = false;
function slaView() {
  const s = src.sla, F = s && s.files && typeof s.files === 'object' ? Object.entries(s.files) : null;
  if (!F) { $('slaBar').innerHTML = ''; $('slaK').textContent = 'Waiting for data: olympus/sla.json is not here yet.'; $('slaRows').innerHTML = ''; $('slaMore').hidden = true; return; }
  const c = { fresh: 0, stale: 0, nodate: 0, sample: 0, other: 0 }; F.forEach(([, v]) => { c[c[v.status] != null ? v.status : 'other']++; });
  const n = F.length;
  $('slaNote').textContent = 'built ' + ageText(when(s.built));
  $('slaBar').innerHTML = ['fresh', 'stale', 'nodate', 'sample', 'other'].filter((k) => c[k]).map((k) => `<i class="${k}" style="flex:${c[k]}"></i>`).join('');
  $('slaK').innerHTML = `<span><i class="fresh"></i>${c.fresh} fresh</span><span><i class="stale"></i>${c.stale} past their limit</span><span><i class="nodate"></i>${c.nodate} no date inside</span>${c.sample ? `<span><i class="sample"></i>${c.sample} sample</span>` : ''}<span class="dim">of ${n} watched files</span>`;
  const rows = F.map(([f, v]) => ({ f, ...v, over: v.age_h != null && v.max_h ? v.age_h / v.max_h : v.status === 'nodate' ? 0.5 : 0 }))
    .sort((a, b) => (a.status === 'fresh') - (b.status === 'fresh') || b.over - a.over);
  const show = slaAll || mode() === 'terminal' ? rows : rows.filter((r) => r.status !== 'fresh').slice(0, 8);
  $('slaRows').innerHTML = show.map((r) => `<div class="o-row"><i class="rx-dot ${r.status === 'fresh' ? 'ok' : r.status === 'stale' ? 'stale' : 'wait'}"></i><div class="t"><div>${esc(String(r.label || r.f))}</div><small>${esc(r.f)}</small></div><div class="rx-age"><b>${r.age_h != null ? esc(ageText(when(s.built) - r.age_h * 3600).replace(' ago', '')) : 'no date'}</b><small>limit ${r.max_h != null ? (r.max_h >= 48 ? Math.round(r.max_h / 24) + ' d' : r.max_h + ' h') : '—'}</small></div></div>`).join('');
  $('slaMore').hidden = slaAll || mode() === 'terminal' || show.length >= rows.length;
}
$('slaMore').onclick = () => { slaAll = true; slaView(); };
function flow() {
  const c = hubCounts(hub);
  if (!c) { $('flow').innerHTML = '<p class="dim">Waiting for data: the Research Hub is not published here yet.</p>'; $('flowNote').textContent = ''; return; }
  $('flowNote').textContent = (hub.src || '') + ' · built ' + ageText(hub.t);
  const step = (k, label, sub) => `<div class="rx-step ${k}"><b>${int(c[k])}</b><span>${label}</span><small>${sub}</small></div>`;
  $('flow').innerHTML = `<div class="rx-steps">${step('lead', 'Leads', 'worth a closer look')}<i class="rx-arrow"></i>${step('decide', 'Decide', 'waiting on the owner')}<i class="rx-arrow"></i>${step('live', 'Live', 'in a real bot')}</div>`
    + `<p class="rx-flow-k"><b>${int(c.rejected)}</b> rejected · <b>${int(c.total)}</b> experiments shown${c.left ? ' · ' + int(c.left) + ' private item' + (c.left === 1 ? '' : 's') + ' left out' : ''} · <b>${n14 == null ? '—' : n14}</b> dated in the last 14 days</p>`
    + '<a class="rx-open" href="genesis.html">Open them in Genesis</a>';
}
function core() {
  if (!hub) { $('sNew').textContent = '—'; $('sNewI').textContent = 'waiting for data'; $('coreNote').textContent = 'Core glow: waiting for the Research Hub (no file, so the core stays dim).'; return; }
  $('sNew').textContent = String(n14); $('sNewI').textContent = 'items dated';
  const built = hub.t ? ageText(hub.t) : 'no build time';
  $('coreNote').textContent = `Core glow = ${n14} Research Hub item${n14 === 1 ? '' : 's'} dated in the last 14 days (full glow at 12). The hub file was built ${built}${hub.t && Date.now() / 1000 - hub.t > 3 * 86400 ? ', so newer research may not be counted yet' : ''}.`;
  document.documentElement.style.setProperty('--rx-k', String(Math.min(1, n14 / 12)));
}

// ------------------------------------------------------------------------------------------------ the dossier
function open(id) {
  const j = byId(id); if (!j) return;
  const now = Date.now() / 1000, s = states.find((x) => x.job.id === id) || jobState(j, now), nx = nextRun(j, now);
  const prev = runsIn(j, now - 8 * 86400, now).pop();
  const li = (a) => '<ul class="rx-ul">' + a.map((x) => `<li>${esc(x)}</li>`).join('') + '</ul>';
  let proofH = '';
  if (s.kind === 'none') proofH = '<p class="rx-p">This job publishes no file of its own, so the page cannot prove when it last ran.</p>';
  else if (!s.ps.length) proofH = '<p class="rx-p">Waiting for data: its file could not be read.</p>';
  else proofH = s.ps.map((p) => `<div class="rx-kv"><span>${esc(p.what)}</span><b>${esc(p.dateOnly ? p.exact : etStamp(p.t))}</b><small>${esc(p.file)} · ${esc(ageText(p.t))}</small></div>`).join('')
    + (s.since ? `<p class="rx-p warn">${s.since} scheduled run${s.since === 1 ? '' : 's'} since this output left no new file (no published log says why).</p>` : '')
    + (j.quiet ? '<p class="rx-p dim">A run with nothing new writes nothing, so an old time stamp alone does not mean it failed.</p>' : '');
  let statusH = '<p class="rx-p dim">No run log is published for this job: completed or failed cannot be shown.</p>';
  if (id === 'cronos') {
    const T = src.cr && src.cr.published && src.cr.tasks ? Object.values(src.cr.tasks) : null;
    statusH = T && T.length ? '<ul class="rx-ul">' + T.map((x) => `<li>${esc(String(x.task))}: ${x.ok === true ? 'completed' : x.ok === false ? 'failed: ' + esc(String(x.error || '')) : 'no result stated'}${x.last_run_t ? ', ' + esc(etStamp(Number(x.last_run_t))) : ''}</li>`).join('') + '</ul>'
      : '<p class="rx-p">cronos/status.json says published: false, so no task log exists yet.</p>';
  }
  const html = `<div class="rx-sh">
    <div class="rx-sh-top">${chip(s)}<span class="dim">${esc(j.when)}</span></div>
    <div class="rx-kv"><span>Next run</span><b>${nx ? esc(etStamp(nx)) : '—'}</b><small>${nx ? 'in ' + esc(inWords(nx - now)) : ''}</small></div>
    <div class="rx-kv"><span>Last scheduled run</span><b>${prev ? esc(etStamp(prev)) : '—'}</b><small>the plan, not proof it ran</small></div>
    <h3>What it does</h3>${li(j.does)}
    <h3>What it writes</h3>${li(j.writes)}
    <h3>Proof it ran</h3>${proofH}
    <h3>Completed or failed</h3>${statusH}
    <h3>Limits</h3>${li(j.limits)}
    ${j.link ? `<a class="rx-open" href="${esc(j.link[0])}">${esc(j.link[1])}</a>` : ''}
  </div>`;
  sheet({ title: j.name, html });
}

// ------------------------------------------------------------------------------------------------ load
async function load() {
  const [h, learn, edge, upd, sla, ofd, ofr, sc, cr] = await Promise.all([loadHub(), getJSON('brain/learn.json'), getJSON('edge.json'), getJSON('nq/updates.json'),
    getJSON('olympus/sla.json'), getJSON('nq/of_days.json'), getJSON('nq/of_room.json'), getJSON('nq/hubs/scores.json'), getJSON('cronos/status.json')]);
  hub = h || null; n14 = hub ? recentOf(hub, 14) : null;
  Object.assign(src, { hub, learn, edge, upd, sla, ofd, ofr, sc, cr, loaded: true });
  render();
}
render();
load();
setInterval(render, 60 * 1000);                          // the clock hand and the "next in" counts
setInterval(load, 5 * 60 * 1000);
let rz = 0; addEventListener('resize', () => { cancelAnimationFrame(rz); rz = requestAnimationFrame(dial); });
addEventListener('omega:mode', () => { slaView(); setTimeout(dial, 30); });
