// Memory Timeline (dp-strategy 2026-12-14, Data Port Infinity §8). dp/data/timeline.json (tools/dp/timeline_build.py): every dated
// record of how Olympus' knowledge changed (git history of the key files, landings, research verdicts, decisions asked / answered,
// lessons, money records, trading weeks per bot). Lanes = density strips per kind; zoom = the bucket (day / week / month / year);
// the slider picks a date X and the page shows what Olympus knew on X (= only records dated on or before X).
import { mountShell, load, esc, fmt, usd, icon, h, sourceLine } from './dpshell.js?v=1';

const { main } = mountShell({ id: 'timeline' });
const SVGNS = 'http://www.w3.org/2000/svg';
const D = await load('timeline');
const DAY = 864e5;
const ms = (d) => Date.parse(d + 'T00:00:00Z');
const iso = (t) => new Date(t).toISOString().slice(0, 10);
const nice = (d, y) => new Date(ms(d)).toLocaleDateString('en-US', { month: 'short', day: 'numeric', ...(y ? { year: 'numeric' } : {}), timeZone: 'UTC' });
const monday = (d) => { const t = ms(d), wd = (new Date(t).getUTCDay() + 6) % 7; return iso(t - wd * DAY); };
const ZOOMS = {
  day: { label: 'Day', key: (d) => d, span: 56, step: (k) => iso(ms(k) + DAY) },
  week: { label: 'Week', key: monday, span: 26 * 7, step: (k) => iso(ms(k) + 7 * DAY) },
  month: { label: 'Month', key: (d) => d.slice(0, 7), span: 0, step: (k) => { const [y, m] = k.split('-').map(Number); return m === 12 ? `${y + 1}-01` : `${y}-${String(m + 1).padStart(2, '0')}`; } },
  year: { label: 'Year', key: (d) => d.slice(0, 4), span: 0, step: (k) => String(+k + 1) },
};
const isHash = (r) => /^[0-9a-f]{7,40}$/.test(String(r || ''));

if (!D || !Array.isArray(D.events) || !D.events.length) {
  main.append(h('div', { class: 'dp-empty' }, 'The timeline file (dp/data/timeline.json) is not on the site yet. It is built by <code>tools/dp/timeline_build.py</code> from the git history, the vault and the decision cards.'));
  window.DP_TIMELINE = { ready: () => true };
} else {
  start();
}

function el(tag, attrs, parent) {
  const e = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v != null) e.setAttribute(k, v);
  if (parent) parent.append(e);
  return e;
}
function txt(parent, x, y, s, cls, anchor) {
  const t = el('text', { x: +x.toFixed(1), y: +y.toFixed(1), class: cls, 'text-anchor': anchor || 'start' }, parent);
  t.textContent = s;
  return t;
}

function start() {
  const EV = D.events.slice().sort((a, b) => (a.t < b.t ? -1 : a.t > b.t ? 1 : 0));
  const kinds = (D.kinds || []).filter((k) => EV.some((e) => e.k === k.id));
  const kindOf = new Map(kinds.map((k) => [k.id, k]));
  const first = EV[0].t, last = D.asof && D.asof > EV[EV.length - 1].t ? D.asof : EV[EV.length - 1].t;
  const gitFirst = EV.find((e) => isHash(e.r));
  const nDays = Math.round((ms(last) - ms(first)) / DAY);
  let zoom = 'week', X = last;
  try { const z = localStorage.getItem('dp.timeline.zoom'); if (ZOOMS[z]) zoom = z; } catch (e) { /* private mode */ }
  const qd = new URLSearchParams(location.search).get('at');
  if (qd && /^\d{4}-\d{2}-\d{2}$/.test(qd) && qd >= first && qd <= last) X = qd;

  main.append(h('div', { class: 'tl-stats', role: 'list' }, [
    [fmt(EV.length), 'dated records'], [kinds.length, 'kinds of record'], [new Date(ms(first)).toLocaleDateString('en-US', { month: 'short', year: 'numeric', timeZone: 'UTC' }), 'first record'], [nice(last), `as of (${last.slice(0, 4)})`],
  ].map(([v, l], i) => `<div role="listitem"><b${i > 1 ? ' class="d"' : ''}>${esc(v)}</b><span>${esc(l)}</span></div>`).join('')));

  const grid = h('div', { class: 'tl-grid' });
  const colA = h('div'), colB = h('div');
  grid.append(colA, colB);
  main.append(grid);

  // ---- lanes ----
  const chartP = h('section', { class: 'dp-panel tl-panel', 'aria-label': 'Records over time' });
  chartP.append(h('h2', {}, `${icon('timeline')}Records over time`));
  chartP.append(h('p', { class: 'tl-sub' }, `Each strip is one kind of record; a bar = how many in that ${'bucket'}. Bars after the chosen date are faint. Trading: net $ a week per bot, up = made, down = lost.`));
  const zoomBox = h('div', { class: 'tl-zoom', role: 'group', 'aria-label': 'Zoom' });
  for (const [id, z] of Object.entries(ZOOMS)) {
    const b = h('button', { type: 'button', class: 'dp-chip', 'aria-pressed': String(id === zoom), text: z.label });
    b.addEventListener('click', () => {
      zoom = id;
      try { localStorage.setItem('dp.timeline.zoom', id); } catch (e) { /* private mode */ }
      zoomBox.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      lastW = 0; draw();
    });
    zoomBox.append(b);
  }
  const svgWrap = h('div');
  chartP.append(zoomBox, svgWrap);

  // ---- slider ----
  const sl = h('div', { class: 'tl-slider' });
  sl.innerHTML = `<label for="tl-at"><span>What Olympus knew on</span><b id="tl-atv"></b></label>
    <input id="tl-at" type="range" min="0" max="${nDays}" step="1" value="${Math.round((ms(X) - ms(first)) / DAY)}" aria-describedby="tl-atv">
    <div class="tl-steps"><button type="button" class="dp-btn" data-s="-7" aria-label="Back one week">−7 d</button><button type="button" class="dp-btn" data-s="-1" aria-label="Back one day">−1 d</button><button type="button" class="dp-btn" data-s="1" aria-label="Forward one day">+1 d</button><button type="button" class="dp-btn" data-s="now">Today</button></div>`;
  chartP.append(sl);
  colA.append(chartP);
  const range = sl.querySelector('input'), atv = sl.querySelector('#tl-atv');
  const setX = (d, quiet) => {
    X = d < first ? first : d > last ? last : d;
    range.value = String(Math.round((ms(X) - ms(first)) / DAY));
    atv.textContent = nice(X, true);
    if (!quiet) { lastW = 0; draw(); know(); list(true); }
    try { history.replaceState(null, '', X === last ? location.pathname : `?at=${X}`); } catch (e) { /* file:// */ }
  };
  let pend = 0;
  range.addEventListener('input', () => {
    const d = iso(ms(first) + Number(range.value) * DAY);
    atv.textContent = nice(d, true);
    cancelAnimationFrame(pend);
    pend = requestAnimationFrame(() => setX(d));
  });
  sl.querySelectorAll('[data-s]').forEach((b) => b.addEventListener('click', () => setX(b.dataset.s === 'now' ? last : iso(ms(X) + Number(b.dataset.s) * DAY))));

  let lastW = 0;
  function window_() {
    const Z = ZOOMS[zoom];
    if (!Z.span) return [Z.key(first), Z.key(last)];
    const lead = Math.round(Z.span * 0.2);
    let end = iso(Math.min(ms(last), ms(X) + lead * DAY));
    let begin = iso(ms(end) - (Z.span - 1) * DAY);
    if (begin < first) { begin = first; end = iso(Math.min(ms(last), ms(first) + (Z.span - 1) * DAY)); }
    return [Z.key(begin), Z.key(end)];
  }
  function draw() {
    const W = Math.round(svgWrap.clientWidth);
    if (!W || W === lastW) return;
    lastW = W;
    const Z = ZOOMS[zoom];
    const [k0, k1] = window_();
    const keys = [];
    for (let k = k0; k <= k1 && keys.length < 400; k = Z.step(k)) keys.push(k);
    const idx = new Map(keys.map((k, i) => [k, i]));
    const xk = Z.key(X);
    const L = 2, R = W - 2, bw = (R - L) / keys.length;
    const LH = 34, TH = 48;
    const lanes = kinds.map((k) => ({ k, n: new Array(keys.length).fill(0), usd: new Array(keys.length).fill(0), lnd: new Array(keys.length).fill(0), all: 0 }));
    const byK = new Map(lanes.map((l) => [l.k.id, l]));
    for (const e of EV) {
      const l = byK.get(e.k);
      if (!l) continue;
      l.all++;
      const i = idx.get(Z.key(e.t));
      if (i == null) continue;
      l.n[i]++;
      if (e.k === 'trading') l.usd[i] += (e.rows || []).reduce((s, r) => s + (Number(r.usd) || 0), 0);
      if (e.l) l.lnd[i]++;
    }
    const H = lanes.reduce((s, l) => s + (l.k.id === 'trading' ? TH : LH), 0) + 22;
    const s = el('svg', { class: 'tl-svg', viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img', 'aria-label': `Records by ${Z.label.toLowerCase()}, ${keys[0]} to ${keys[keys.length - 1]}` });
    const gB = el('g', {}, s);
    // before the git history in this checkout: only vault notes exist (shown, not hidden)
    if (gitFirst && Z.key(gitFirst.t) > keys[0]) {
      const gi = idx.get(Z.key(gitFirst.t));
      if (gi != null && gi > 0) {
        el('rect', { x: L, y: 12, width: (gi * bw).toFixed(1), height: H - 34, class: 'nogit' }, gB);
        if (gi * bw > 90) txt(gB, L + 4, H - 26, 'before git history here', 'nogitl');
      }
    }
    let y = 0;
    for (const l of lanes) {
      const tr = l.k.id === 'trading', lh = tr ? TH : LH;
      const inWin = l.n.reduce((a, b) => a + b, 0);
      txt(s, 0, y + 9, l.k.title.toUpperCase(), 'ln');
      txt(s, W, y + 9, tr ? `${inWin} week note${inWin === 1 ? '' : 's'} in view` : inWin === l.all ? `${fmt(l.all)}` : `${fmt(inWin)} of ${fmt(l.all)} in view`, 'lc', 'end');
      if (tr) {
        const mid = y + 15 + (lh - 17) / 2, mx = Math.max(1, ...l.usd.map(Math.abs));
        el('line', { x1: L, x2: R, y1: mid, y2: mid, class: 'base' }, s);
        l.usd.forEach((v, i) => {
          if (!l.n[i]) return;
          const hh = Math.max(1.2, Math.sqrt(Math.abs(v) / mx) * ((lh - 19) / 2));
          el('rect', { x: (L + i * bw + 0.3).toFixed(1), y: (v >= 0 ? mid - hh : mid).toFixed(1), width: Math.max(1, bw - 0.8).toFixed(1), height: hh.toFixed(1), class: `b${v < 0 ? ' neg' : ''}${keys[i] > xk ? ' fut' : ''}` }, s);
        });
      } else {
        const base = y + lh - 3, mx = Math.max(1, ...l.n), hmax = lh - 17;
        el('line', { x1: L, x2: R, y1: base + 0.5, y2: base + 0.5, class: 'base' }, s);
        l.n.forEach((c, i) => {
          if (!c) return;
          const hh = Math.max(1.5, Math.sqrt(c / mx) * hmax);
          el('rect', { x: (L + i * bw + 0.3).toFixed(1), y: (base - hh).toFixed(1), width: Math.max(1, bw - 0.8).toFixed(1), height: hh.toFixed(1), class: `b${keys[i] > xk ? ' fut' : ''}` }, s);
          if (l.lnd[i] && l.k.id !== 'landing') el('line', { x1: L + (i + 0.5) * bw, x2: L + (i + 0.5) * bw, y1: base + 1.5, y2: base + 3.5, class: 'lnd' }, s);
        });
      }
      y += lh;
    }
    // ticks
    const fmtK = (k) => (zoom === 'year' ? k : zoom === 'month' ? new Date(ms(k + '-01')).toLocaleDateString('en-US', { month: 'short', ...(k.endsWith('-01') ? { year: '2-digit' } : {}), timeZone: 'UTC' }) : nice(k));
    const every = Math.max(1, Math.ceil(46 / bw));
    const tickAt = (i) => (zoom === 'day' ? new Date(ms(keys[i])).getUTCDay() === 1 && (Math.round((ms(keys[i]) - ms(keys[0])) / DAY / 7) % Math.max(1, Math.ceil(every / 7)) === 0) : i % every === 0);
    for (let i = 0; i < keys.length; i++) {
      if (!tickAt(i)) continue;
      const x = L + (i + 0.5) * bw;
      el('line', { x1: x, x2: x, y1: 12, y2: H - 20, class: 'gr' }, gB);
      if (x > 14 && x < W - 14) txt(s, x, H - 6, fmtK(keys[i]), 'tk', 'middle');
    }
    // the chosen date
    const ci = idx.get(xk);
    if (ci != null) {
      const x = L + (ci + 0.5) * bw;
      el('rect', { x: x + bw / 2, y: 12, width: Math.max(0, R - x - bw / 2), height: H - 32, class: 'shade' }, s);
      el('line', { x1: x, x2: x, y1: 10, y2: H - 18, class: 'cur' }, s);
    }
    svgWrap.replaceChildren(s);
  }

  // ---- what Olympus knew on X ----
  const knowP = h('section', { class: 'dp-panel tl-panel tl-know', 'aria-label': 'What Olympus knew', 'aria-live': 'polite' });
  colA.append(knowP);
  function know() {
    const upto = EV.filter((e) => e.t <= X);
    const c = (k) => upto.filter((e) => e.k === k).length;
    const lastOf = (k) => { for (let i = upto.length - 1; i >= 0; i--) if (upto[i].k === k) return upto[i]; return null; };
    let html = `<h2>${icon('journal')}What Olympus knew on ${esc(nice(X, true))}</h2>
      <p class="tl-sub">${fmt(upto.length)} of ${fmt(EV.length)} records are dated on or before this day. Nothing after it is counted below.</p>
      <div class="tl-kgrid">${kinds.map((k) => { const all = EV.filter((e) => e.k === k.id).length, n = c(k.id); return `<div><b>${fmt(n)}${n < all ? `<i> / ${fmt(all)}</i>` : ''}</b><span>${esc(k.title)}</span></div>`; }).join('')}</div>`;
    const st = lastOf('state');
    html += `<div class="tl-ksec"><h4>Latest state update</h4>${st ? `<p>${esc(st.s)} <small>${esc(nice(st.t))}</small></p>` : '<p class="dp-muted">No STATE.md update recorded by then.</p>'}</div>`;
    const ds = (D.decisions || []).map((d) => ({ ...d, now: !d.added || d.added > X ? 'not asked yet' : d.answered && d.answered <= X ? d.status : 'open' }));
    const asked = ds.filter((d) => d.now !== 'not asked yet');
    if (D.decisions && D.decisions.length) {
      const cnt = {};
      for (const d of asked) cnt[d.now] = (cnt[d.now] || 0) + 1;
      const open = asked.filter((d) => d.now === 'open').sort((a, b) => (a.added < b.added ? 1 : -1));
      html += `<div class="tl-ksec"><h4>Decide cards on that day</h4><div class="tl-dstate">${asked.length ? Object.entries(cnt).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<span><b>${v}</b>${esc(k)}</span>`).join('') : '<span>none asked yet</span>'}<span><b>${ds.length - asked.length}</b>not asked yet</span></div>
        ${open.slice(0, 4).map((d) => `<p>Open: ${esc(d.q)} <small>asked ${esc(nice(d.added))}</small></p>`).join('')}${open.length > 4 ? `<p class="dp-muted">+ ${open.length - 4} more open</p>` : ''}</div>`;
    }
    const rs = upto.filter((e) => e.k === 'research');
    if (rs.length) {
      const v = {};
      for (const e of rs) { const k = e.v || 'no verdict'; v[k] = (v[k] || 0) + 1; }
      const lr = rs[rs.length - 1];
      html += `<div class="tl-ksec"><h4>Research verdicts by then</h4><div class="tl-dstate">${Object.entries(v).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([k, n]) => `<span><b>${n}</b>${esc(k)}</span>`).join('')}</div><p>Latest: ${esc(lr.s)} <small>${esc(nice(lr.t))}</small></p></div>`;
    }
    const tw = lastOf('trading');
    if (tw) html += `<div class="tl-ksec"><h4>Last trading week on record</h4><p>Market week of ${esc(nice(tw.t, true))}: ${(tw.rows || []).map((r) => `${esc(r.bot)} ${esc(r.src)} ${esc(r.n)} trade${r.n === 1 ? '' : 's'}, ${esc(r.usd == null ? '—' : (r.usd < 0 ? '-' : '+') + usd(Math.abs(r.usd)))}`).join(' · ')}</p></div>`;
    const ls = lastOf('lesson');
    if (ls) html += `<div class="tl-ksec"><h4>Latest lesson</h4><p>${esc(ls.s)} <small>${esc(nice(ls.t))}</small></p></div>`;
    const my = upto.filter((e) => e.k === 'money' && e.usd != null && e.st !== 'payout');
    const po = upto.filter((e) => e.k === 'money' && e.st === 'payout');
    const conf = my.filter((e) => e.st === 'confirmed');
    if (my.length || po.length) html += `<div class="tl-ksec"><h4>Money records by then</h4><p>${my.length} purchase record${my.length === 1 ? '' : 's'} (${conf.length} confirmed, $${conf.reduce((s, e) => s + e.usd, 0).toFixed(2)} spent; the rest are drafts the owner has not confirmed). ${po.length ? `${po.length} payout record${po.length === 1 ? '' : 's'}.` : 'No payout recorded by then.'}</p></div>`;
    knowP.innerHTML = html;
  }

  // ---- the records themselves ----
  const listP = h('section', { class: 'dp-panel tl-panel', 'aria-label': 'Records' });
  listP.append(h('h2', {}, `${icon('evidence')}Records up to the chosen day`));
  const chips = h('div', { class: 'tl-kinds', role: 'group', 'aria-label': 'Kinds shown' });
  const on = new Set(kinds.map((k) => k.id));
  for (const k of kinds) {
    const b = h('button', { type: 'button', class: 'dp-chip', 'aria-pressed': 'true', text: k.title });
    b.addEventListener('click', () => { if (on.has(k.id)) on.delete(k.id); else on.add(k.id); b.setAttribute('aria-pressed', String(on.has(k.id))); list(true); });
    chips.append(b);
  }
  const box = h('div'), more = h('button', { type: 'button', class: 'dp-btn tl-more' });
  listP.append(chips, box, more);
  colB.append(listP);
  let shown = 0;
  const PAGE = 40;
  function row(e) {
    const ref = isHash(e.r) ? e.r.slice(0, 9) : String(e.r || '').replace(/^vault\/ZEUS Brain\//, 'vault/');
    let s = esc(e.s);
    if (e.k === 'trading') s = `<span class="tag">${esc((e.rows || []).map((r) => r.src).filter((v, i, a) => a.indexOf(v) === i).join(' + ').toUpperCase())}</span>Market week of ${esc(nice(e.t, true))}: ${(e.rows || []).map((r) => `${esc(r.bot)} ${esc(r.n)} trades, ${esc((r.usd < 0 ? '-' : '+') + usd(Math.abs(r.usd)))}`).join(' · ')}`;
    else if (e.k === 'money' && e.st) s = `<span class="tag">${esc(e.st.toUpperCase())}</span>${s}`;
    else if (e.k === 'research' && e.v) s = `<span class="tag">${esc(String(e.v).toUpperCase())}</span>${s}`;
    else if (e.l) s = `<span class="tag">LANDED</span>${s}`;
    return `<div class="tl-ev"><div class="m"><span>${esc(nice(e.t, true))}</span><span class="k">${esc((kindOf.get(e.k) || {}).title || e.k)}</span><code>${esc(ref)}</code></div><div class="s">${s}</div></div>`;
  }
  function list(reset) {
    const pool = EV.filter((e) => e.t <= X && on.has(e.k));
    if (reset) { shown = 0; box.innerHTML = ''; }
    const next = pool.slice(pool.length - shown - PAGE, pool.length - shown).reverse();
    box.insertAdjacentHTML('beforeend', next.map(row).join('') || (shown ? '' : '<p class="dp-muted">No records of these kinds by this day.</p>'));
    shown += next.length;
    more.hidden = shown >= pool.length;
    more.textContent = `Show ${Math.min(PAGE, pool.length - shown)} older (${fmt(pool.length - shown)} left)`;
  }
  more.addEventListener('click', () => list(false));

  colA.insertAdjacentHTML('beforeend', `<p class="tl-sub" style="margin-top:10px">${esc(D.rule || '')}${gitFirst ? ` Git history in this copy starts ${esc(nice(gitFirst.t, true))}; earlier records come from the vault notes only.` : ''}</p>` + sourceLine(D.src || [], D.asof));
  setX(X, true);
  draw(); know(); list(true);
  if (typeof ResizeObserver === 'function') new ResizeObserver(() => draw()).observe(svgWrap);
  window.DP_TIMELINE = { ready: () => !!document.querySelector('.tl-svg'), setX };
}
