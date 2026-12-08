// WALL OF SCREENS: the global command center (night-omega-trade 2026-12-08, directive §47). Read only: GET only, nothing changed.
// A curved wall of screens the owner can choose and reorder (kept in this phone's localStorage). Each screen shows one published feed with
// its time: NQ (the PC's quote + its chart bars), indices (VIX / VXN from nq/brief.json; ES has no feed yet), the market (session clock,
// the PC's day call, the cloud brief), the econ calendar (nq/econ_calendar.json), system health (nq/updates.json + olympus/sla.json),
// research (research/hub.json), the bots and the five real accounts (the PC post, omega/tradedata.js), the edge lights (edge.json).
// A screen with no feed stays visibly EMPTY ("no feed for this yet"), never filled with decoration.
import { boot, fmt, fresh, esc, sheet } from './kit.js';
import * as D from './tradedata.js';

const $ = (id) => document.getElementById(id);
const B = D.B;
const KEY = 'omega.wall.v1';
boot({ art: 'sq-wall', nav: 'more', glows: [[50, 26, 260, 'c'], [20, 40, 140, 'c', 3], [82, 38, 140, 'v', 5]], motes: 'blue', scan: true });
const now = () => Date.now() / 1000;
const S = { d: null, x: {}, busy: false, at: 0 };

// ------------------------------------------------------------------------------------------------ the screens
const PANELS = [
  { id: 'nq', title: 'NQ futures' },
  { id: 'market', title: 'Market' },
  { id: 'indices', title: 'ES · VIX · VXN' },
  { id: 'econ', title: 'Next events' },
  { id: 'bots', title: 'Bots' },
  { id: 'accounts', title: 'Accounts' },
  { id: 'health', title: 'System health' },
  { id: 'research', title: 'Research' },
  { id: 'edge', title: 'Edge lights' },
];
function prefs() {
  let p = null;
  try { p = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { p = null; }
  const ids = PANELS.map((x) => x.id);
  const order = Array.isArray(p && p.order) ? p.order.filter((x) => ids.includes(x)) : [];
  for (const id of ids) if (!order.includes(id)) order.push(id);
  const hide = Array.isArray(p && p.hide) ? p.hide.filter((x) => ids.includes(x)) : [];
  return { order, hide };
}
function savePrefs(p) { try { localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) { /* private mode: this visit only */ } }

const empty = (why) => ({ empty: true, html: `<div class="w-empty"><b>No feed for this yet</b><span>${esc(why)}</span></div>` });
const num = D.num;
const ageTxt = (t) => (t == null ? '' : D.ageShort(now() - t) + (now() - t >= 90 ? ' ago' : ''));

function spark(bars, quote) {
  const L = bars.slice(-72), W = 268, H = 92, P = 4;
  if (L.length < 2) return '';
  let lo = Math.min(...L.map((b) => b[3])), hi = Math.max(...L.map((b) => b[2]));
  if (quote) { lo = Math.min(lo, quote.px); hi = Math.max(hi, quote.px); }
  const xw = (W - 34) / (L.length - 1), y = (p) => P + (1 - (p - lo) / (hi - lo || 1)) * (H - 2 * P);
  const d = L.map((b, i) => (i ? 'L' : 'M') + (i * xw).toFixed(1) + ' ' + y(b[4]).toFixed(1)).join(' ');
  const lx = (L.length - 1) * xw, ly = y(L[L.length - 1][4]);
  let q = '';
  if (quote) {
    const qy = y(quote.px), qx = W - 8;
    q = `<line x1="${lx + 4}" y1="2" x2="${lx + 4}" y2="${H - 2}" stroke="rgba(200,220,255,.35)" stroke-dasharray="2 3"/><rect x="${lx + 4}" y="0" width="${W - lx - 4}" height="${H}" fill="rgba(160,170,190,.08)"/>
      <path d="M${qx} ${qy - 5} L${qx + 5} ${qy} L${qx} ${qy + 5} L${qx - 5} ${qy} Z" fill="rgba(120,220,255,.2)" stroke="#78DCFF" stroke-width="1.4"/>`;
  }
  return `<svg class="w-spark" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="wsg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="rgba(120,220,255,.28)"/><stop offset="1" stop-color="rgba(120,220,255,0)"/></linearGradient></defs>
    <path d="${d} L${lx.toFixed(1)} ${H} L0 ${H} Z" fill="url(#wsg)"/><path d="${d}" fill="none" stroke="#9FE6FF" stroke-width="1.5" stroke-linejoin="round"/><circle cx="${lx.toFixed(1)}" cy="${ly.toFixed(1)}" r="2.6" fill="#fff"/>${q}</svg>`;
}

const R = {
  nq() {
    const d = S.d; if (!d) return null;
    const q = d.lite ? B.pcNow(d.lite) : null, bars = d.bars;
    const last = bars && bars.bars.length ? bars.bars[bars.bars.length - 1] : null, lastEnd = last ? last[0] + bars.tf : null;
    if (!q && !last) return empty('No PC price and no chart bars in reach.');
    const useQ = q && (!lastEnd || q.t >= lastEnd), p = useQ ? q.px : last[4];
    const quote = useQ && lastEnd && q.t >= lastEnd + 600 ? q : null;
    return { t: useQ ? q.t : lastEnd, sla: 20 * 60, src: useQ ? "PC quote (NinjaTrader)" : bars.srcText,
      html: `<div class="w-big o-num">${esc(fmt.price(p))}</div><div class="w-sub">${useQ ? `PC price at ${esc(D.hmET(q.t, now()))}` : `last bar close ${esc(D.hmET(lastEnd, now()))}`}${bars && bars.sym ? ' · ' + esc(bars.sym) : ''}</div>
        ${last ? spark(bars.bars, quote) + `<div class="w-sub dim">Bars to ${esc(D.hmET(lastEnd, now()))} (${esc(ageTxt(lastEnd))})${quote ? ' · ◇ = the newer PC price, no bars between' : ''}</div>` : '<div class="w-sub dim">No chart bars in reach.</div>'}` };
  },
  market() {
    const d = S.d, s = D.session(now()), rows = [];
    rows.push(['Session', `${s.open ? s.name + (s.sub ? ' · ' + s.sub : '') : s.sub === 'weekend' ? 'Closed · weekend' : 'Closed · daily halt'}`, `${s.hm} ET · ${s.next}`]);
    const wb = d && d.lite && d.lite.wb ? d.lite.wb : null;
    if (wb && wb.h) rows.push(["PC's day call", String(wb.h).replace('->', '→'), num(wb.t) ? D.hmET(num(wb.t), now()) : '']);
    const br = d && d.brief;
    if (br && br.headline) {
      const bt = Date.parse(String(br.built_at || '')) / 1000, st = br.data && Array.isArray(br.data.stale) && br.data.stale.length;
      rows.push(['Cloud brief', String(br.headline), (Number.isFinite(bt) ? 'built ' + D.hmET(bt, now()) : '') + (st ? ' · its NQ bars are old' : '')]);
    }
    const bt0 = br && Date.parse(String(br.built_at || '')) / 1000, tt = [wb && num(wb.t), Number.isFinite(bt0) ? bt0 : null].filter((x) => x != null);
    return { t: tt.length ? Math.max(...tt) : null, sla: 20 * 3600, src: 'clock (ET) · PC post · nq/brief.json', html: `<div class="w-rows">${rows.map((r) => `<div><span>${esc(r[0])}</span><b>${esc(r[1])}</b>${r[2] ? `<small>${esc(r[2])}</small>` : ''}</div>`).join('')}</div>` };
  },
  indices() {
    const br = S.d && S.d.brief, mk = br && br.market ? br.market : {};
    const one = (name, x) => (x && num(x.value) != null ? `<div class="w-idx"><span>${name}</span><b class="o-num">${esc(num(x.value).toFixed(2))}</b><small>${esc(String(x.band || ''))}${x.date ? ' · ' + esc(String(x.date)) : ''}${num(x.day_move_pts) != null ? ' · ~' + esc(fmt.int(num(x.day_move_pts))) + ' NQ pts a day' : ''}</small></div>` : `<div class="w-idx none"><span>${name}</span><b>—</b><small>no feed for this yet</small></div>`);
    if (!mk.vix && !mk.vxn) return empty('nq/brief.json has no VIX / VXN and no ES price is published.');
    return { t: Date.parse(String(br.built_at || '')) / 1000 || null, sla: 36 * 3600, src: 'nq/brief.json (closes, by date)',
      html: `<div class="w-idxs"><div class="w-idx none"><span>ES</span><b>—</b><small>no feed for this yet: no ES price is published</small></div>${one('VIX', mk.vix)}${one('VXN', mk.vxn)}</div>` };
  },
  econ() {
    const e = S.x.econ;
    if (!e || !Array.isArray(e.events)) return empty('nq/econ_calendar.json did not answer.');
    const n = now(), toT = (day, hm) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(day || '')), h = /^(\d{1,2}):(\d{2})$/.exec(String(hm || '')); if (!m) return null; const wall = Date.UTC(+m[1], +m[2] - 1, +m[3], h ? +h[1] : 0, h ? +h[2] : 0) / 1000; const p = B.et(wall + 5 * 3600); return wall - (p ? p.off : -18000); };
    const up = e.events.map((x) => ({ ...x, t: toT(x.date, x.time) })).filter((x) => x.t != null && x.t >= n - 1800).sort((a, b) => a.t - b.t).slice(0, 5);
    if (!up.length) return empty(`The calendar runs to ${e.to || '?'}: nothing ahead in it.`);
    const built = Date.parse(String(e.built || '').replace(' ET', '').replace(' ', 'T') + '-05:00') / 1000;
    return { t: Number.isFinite(built) ? built : null, sla: 8 * 86400, src: `nq/econ_calendar.json (to ${e.to || '?'})`,
      html: `<div class="w-ev">${up.map((x) => `<div class="${x.impact === 'high' ? 'hi' : ''}"><span class="o-num">${esc(dayWord(x.date))} ${esc(x.time || '')}</span><b>${esc(x.title)}</b>${x.impact === 'high' ? '<i>high</i>' : ''}</div>`).join('')}</div>` };
  },
  bots() {
    const d = S.d; if (!d) return null;
    const bt = D.bots(d.home, d.lite, null, now());
    if (bt.pc.t == null) return empty('No report from the PC yet.');
    return { t: bt.pc.t, sla: 20 * 60, src: 'PC status post',
      html: `<div class="w-rows">${bt.bots.map((b) => `<div><span>${esc(b.name)}</span><b>${b.running === false ? 'Stopped' : b.armed ? 'Armed · live' : 'Not armed'} · ${bt.flat ? 'flat' : 'in a trade'}</b><small>${esc(b.state ? b.state.charAt(0).toUpperCase() + b.state.slice(1) : '')}</small></div>`).join('')}
        <div><span>NinjaTrader</span><b>${bt.ntN ? (bt.ntFlat ? `all ${bt.ntN} accounts flat` : `${bt.ntOpen.length} open`) : 'not in the report'}</b>${bt.ntT ? `<small>${esc(D.hmET(bt.ntT, now()))}</small>` : ''}</div></div>` };
  },
  accounts() {
    const d = S.d; if (!d) return null;
    const A = D.accounts(d.home, d.lite, d.money, now());
    if (!A.some((a) => a.has)) return empty('No account numbers from the PC yet.');
    const t = Math.max(...A.filter((a) => a.t).map((a) => a.t));
    return { t: Number.isFinite(t) ? t : null, sla: 20 * 60, src: A.every((a) => !a.has || a.src === 'money') ? "money/truth.json (the PC's last balances, 5 real accounts)" : 'PC status post (5 real accounts)', href: 'capital.html',
      html: `<div class="w-acc">${A.map((a) => `<a href="capital.html#${esc(a.key)}"><span>${esc(a.name)}</span><b class="o-num">${a.room == null ? '—' : (a.roomSrc === 'estimate' ? '≈' : '') + esc(fmt.usd(a.room))}<small> room</small></b><b class="o-num g">${a.goal ? Math.round(a.goal.frac * 100) + '%' : '—'}<small> ${a.goal && a.goal.kind === 'payout' ? 'payout' : 'pass'}</small></b></a>`).join('')}</div>` };
  },
  health() {
    const u = S.x.updates, sla = S.x.sla, d = S.d;
    if (!u && !sla && !(d && d.lite)) return empty('nq/updates.json and olympus/sla.json did not answer.');
    const bad = /rapid ?3|rapid eod 50k|#3\b|bl[i]tz/i;
    const items = (u && Array.isArray(u.items) ? u.items : []).filter((x) => x && x.txt && !/^acct:|^slot:|^k7$|^pc$/.test(String(x.k || '')) && !bad.test(String(x.txt) + ' ' + String(x.k || '')))
      .sort((a, b) => (/^fixed/.test(String(a.k)) - /^fixed/.test(String(b.k))) || (b.t || 0) - (a.t || 0)).slice(0, 4);
    const pcT = d && d.lite && typeof d.lite.t === 'number' ? d.lite.t : null;
    const rows = [];
    rows.push(`<div class="${pcT == null ? 'bad' : now() - pcT <= 20 * 60 ? 'ok' : now() - pcT <= 3600 ? 'warn' : 'bad'}"><b>PC report ${pcT == null ? 'not in reach' : esc(ageTxt(pcT))}</b></div>`);
    if (sla && num(sla.breaches) != null) rows.push(`<div class="${num(sla.breaches) ? 'warn' : 'ok'}"><b>${esc(String(sla.breaches))} site file${num(sla.breaches) === 1 ? '' : 's'} past their freshness limit</b></div>`);
    for (const x of items) rows.push(`<div class="${x.lvl === 'ok' ? 'ok' : x.lvl === 'bad' || x.lvl === 'err' ? 'bad' : x.lvl === 'warn' ? 'warn' : 'info'}"><b>${esc(String(x.txt).replace(/^Fixed: /, 'Fixed: '))}</b></div>`);
    return { t: u && num(u.t) ? num(u.t) : pcT, sla: 6 * 3600, src: 'nq/updates.json · olympus/sla.json · PC post', html: `<div class="w-health">${rows.join('')}</div>` };
  },
  research() {
    const h = S.x.hub;
    if (!h || !h.counts) return empty('research/hub.json is not published on the site yet.');
    const c = h.counts, total = ['live', 'decide', 'lead', 'rejected'].reduce((s, k) => s + (num(c[k]) || 0), 0);
    const from = now() - 14 * 86400;
    const recent = (Array.isArray(h.items) ? h.items : []).filter((x) => x && !D.hidden(String(x.title || '') + ' ' + String(x.id || '') + ' ' + String(x.family || '')) && /^\d{4}-\d{2}-\d{2}$/.test(String(x.date || '')) && Date.parse(x.date + 'T12:00:00Z') / 1000 >= from).sort((a, b) => (a.date < b.date ? 1 : -1)).slice(0, 3);
    const built = Date.parse(String(h.built || '') + 'T12:00:00Z') / 1000;
    return { t: Number.isFinite(built) ? built : null, sla: 7 * 86400, src: 'research/hub.json',
      html: `<div class="w-res"><div><b class="o-num">${esc(fmt.int(total))}</b><span>ideas on file</span></div><div><b class="o-num g">${esc(fmt.int(num(c.live) || 0))}</b><span>live</span></div><div><b class="o-num">${esc(fmt.int(num(c.decide) || 0))}</b><span>to decide</span></div><div><b class="o-num">${esc(fmt.int(num(c.rejected) || 0))}</b><span>rejected</span></div></div>
        <div class="w-rows">${recent.length ? recent.map((x) => `<div><span>${esc(x.date)}</span><b>${esc(x.title)}</b></div>`).join('') : '<div><b class="dim">Nothing new dated in the last 14 days.</b></div>'}</div>` };
  },
  edge() {
    const e = S.x.edge;
    if (!e || !e.bots) return empty('edge.json did not answer.');
    const L = ['lit', 'atlas'].map((k) => e.bots[k]).filter(Boolean);
    if (!L.length) return empty('edge.json has no bot rows.');
    const built = Date.parse(String(e.built || '')) / 1000;
    return { t: Number.isFinite(built) ? built : null, sla: 36 * 3600, src: 'edge.json (backtests)',
      html: `<div class="w-rows">${L.map((b) => `<div><span>${esc(b.name)} <i class="w-light ${esc(String(b.light || '').toLowerCase())}">${esc(String(b.light || ''))}</i></span><b>PF ${esc(String(b.pf))} · ${esc(String(b.tpw))} trades/wk · ${esc(fmt.usd(b.usd_month))}/mo <i class="o-badge est">Estimate</i></b><small>${esc(b.basis || '')} · ${esc(String(b.sessions || ''))} sessions to ${esc(String(b.to || ''))}</small></div>`).join('')}</div>` };
  },
};
function dayWord(day) { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(day || '')); if (!m) return ''; const today = D.dayET(now()); if (day === today) return 'Today'; const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], 12)); return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getUTCDay()] + ' ' + (+m[2]) + '/' + (+m[3]); }

// ------------------------------------------------------------------------------------------------ the wall
function render() {
  const p = prefs(), wall = $('wall'), shown = p.order.filter((id) => !p.hide.includes(id));
  wall.innerHTML = shown.map((id) => {
    const P = PANELS.find((x) => x.id === id);
    let r = null;
    try { r = !S.at && id !== 'market' ? null : R[id](); } catch (e) { r = empty('This screen could not read its feed.'); }
    const loading = r == null;
    return `<article class="w-panel${r && r.empty ? ' is-empty' : ''}" id="w-${id}" data-id="${id}" aria-label="${esc(P.title)}">
      <header><h2>${esc(P.title)}</h2>${loading ? '<span class="o-fresh">loading</span>' : r.empty ? '<span class="w-nf">no feed</span>' : `<span class="o-fresh" data-t="${r.t == null ? '' : r.t}" data-sla="${r.sla || 1200}"></span>`}</header>
      <div class="w-body">${loading ? '<div class="w-empty"><span>waiting for data</span></div>' : r.html}</div>
      ${r && !r.empty && r.src ? `<footer>${esc(r.src)}</footer>` : ''}</article>`;
  }).join('') || '<div class="o-glass o-empty">Every screen is hidden. Tap Customize to show some.</div>';
  wall.querySelectorAll('.o-fresh[data-t]').forEach((x) => fresh(x, x.dataset.t ? +x.dataset.t : null, +x.dataset.sla));
  S.active = null;
  $('jump').innerHTML = shown.map((id, i) => `<button type="button" role="tab" data-id="${id}" aria-selected="${i === 0}">${esc(PANELS.find((x) => x.id === id).title)}</button>`).join('');
  $('jump').querySelectorAll('button').forEach((b) => { b.onclick = () => { const el = $('w-' + b.dataset.id); if (el) el.scrollIntoView({ behavior: tier() === 'full' ? 'smooth' : 'auto', inline: 'center', block: 'nearest' }); }; });
  $('hint').textContent = `${shown.length} screen${shown.length === 1 ? '' : 's'} · swipe sideways · Customize chooses and orders them (kept on this phone).`;
  curve();
}
function tier() { const P = window.OlyPerf; try { if (P && P.tier) return typeof P.tier === 'function' ? P.tier() : P.tier; } catch (e) { /* */ } return document.documentElement.classList.contains('oly-off') ? 'off' : 'full'; }
let curving = false;
function curve() {
  if (curving) return; curving = true;
  requestAnimationFrame(() => {
    curving = false;
    const wall = $('wall'), term = document.documentElement.getAttribute('data-mode') === 'terminal';
    const flat = term || (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches);
    const r = wall.getBoundingClientRect(), cx = r.left + r.width / 2;
    let best = null, bestD = 1e9;
    wall.querySelectorAll('.w-panel').forEach((el) => {
      if (flat) { el.style.transform = ''; el.style.opacity = ''; return; }
      const b = el.getBoundingClientRect(), dx = (b.left + b.width / 2 - cx) / b.width, d = Math.max(-2, Math.min(2, dx));
      el.style.transform = `rotateY(${(-d * 26).toFixed(2)}deg) translateZ(${(-Math.abs(d) * 46).toFixed(1)}px)`;
      el.style.opacity = String(Math.max(0.45, 1 - Math.abs(d) * 0.3).toFixed(2));
      if (Math.abs(dx) < bestD) { bestD = Math.abs(dx); best = el.dataset.id; }
    });
    if (best && best !== S.active) {
      S.active = best;
      $('jump').querySelectorAll('button').forEach((x) => { x.setAttribute('aria-selected', String(x.dataset.id === best)); if (x.dataset.id === best && !flat) { const j = $('jump'), l = x.offsetLeft - j.clientWidth / 2 + x.clientWidth / 2; j.scrollTo({ left: Math.max(0, l), behavior: 'auto' }); } });
    }
  });
}
$('wall').addEventListener('scroll', curve, { passive: true });
addEventListener('resize', curve);
addEventListener('omega:mode', () => { render(); });

// ------------------------------------------------------------------------------------------------ customize: choose + reorder (this phone only)
$('edit').onclick = () => {
  const draw = () => {
    const p = prefs();
    return `<p class="o-note">Show or hide a screen and move it along the wall. Saved on this phone only.</p><ol class="w-cust">${p.order.map((id, i) => {
      const P = PANELS.find((x) => x.id === id), on = !p.hide.includes(id);
      return `<li><label><input type="checkbox" data-id="${id}"${on ? ' checked' : ''}><span>${esc(P.title)}</span></label><button type="button" data-up="${id}" aria-label="Move ${esc(P.title)} left"${i === 0 ? ' disabled' : ''}>↑</button><button type="button" data-down="${id}" aria-label="Move ${esc(P.title)} right"${i === p.order.length - 1 ? ' disabled' : ''}>↓</button></li>`;
    }).join('')}</ol><button type="button" class="o-btn v" data-reset="1">Reset to the default wall</button>`;
  };
  sheet({ title: 'Customize the wall', html: `<div id="custBox">${draw()}</div>` });
  const box = document.getElementById('custBox');
  box.addEventListener('click', (e) => {
    const t = e.target.closest('button'); if (!t) return;
    const p = prefs();
    if (t.dataset.reset) { savePrefs({ order: PANELS.map((x) => x.id), hide: [] }); }
    const id = t.dataset.up || t.dataset.down;
    if (id) { const i = p.order.indexOf(id), j = t.dataset.up ? i - 1 : i + 1; if (j >= 0 && j < p.order.length) { [p.order[i], p.order[j]] = [p.order[j], p.order[i]]; savePrefs(p); } }
    box.innerHTML = draw(); render();
  });
  box.addEventListener('change', (e) => {
    const c = e.target; if (!c || !c.dataset || !c.dataset.id) return;
    const p = prefs(); p.hide = c.checked ? p.hide.filter((x) => x !== c.dataset.id) : [...new Set([...p.hide, c.dataset.id])]; savePrefs(p); render();
  });
};

async function refresh() {
  if (S.busy) return; S.busy = true;
  try {
    const [d, econ, updates, hub, edge, sla] = await Promise.all([D.load({ bars: true, brief: true }), D.getJSON('nq/econ_calendar.json'), D.getJSON('nq/updates.json'), D.getJSON('research/hub.json'), D.getJSON('edge.json'), D.getJSON('olympus/sla.json')]);
    S.d = d; S.x = { econ, updates, hub, edge, sla }; S.at = Date.now();
    render();
  } finally { S.busy = false; }
}
render();
refresh();
setInterval(() => { if (!document.hidden) refresh(); }, 180e3);
setInterval(() => { if (!document.hidden) document.querySelectorAll('#wall .o-fresh[data-t]').forEach((x) => fresh(x, x.dataset.t ? +x.dataset.t : null, +x.dataset.sla)); }, 30000);
