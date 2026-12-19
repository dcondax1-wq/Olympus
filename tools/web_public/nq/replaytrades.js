// NQ TRADE REPLAY (nq/replay.html, the "Your real trades" card; day-replay 2026-12-02). A REAL trade from the PC's feed played back on
// its candles: entry, the bot's stop and target, the price path to each account's exit, every account's $ ticking (50K, 25K #2, Rapid,
// ATLAS funded), and a "what if" line for each account that ended differently from the bot (12-02: ATLAS funded stopped at breakeven
// by hand, -$680 vs the bot). The rules live in replaycore.js (pure, node-tested); this file fetches and draws.
// Data (GET only, same as the NQ chart): ../status_feed.json, the PC's status post (../pc_feed.js fetchLatest: ext "at" + board.trades),
// the chart posts of the last 12 h (nqbars.js feedUrls, signed lines only when the feed pins a key) and, for an older day,
// replay/<day>.json (the theater's bars). Text only through textContent; no storage; nothing here trades. Hook: window.NQTRADES.
import * as L from './livecore.js?v=3e6';
import * as B from './nqbars.js?v=b4';
import * as C from './replaycore.js?v=1';

const $ = (id) => document.getElementById(id);
const h = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const clear = (el) => { while (el && el.firstChild) el.removeChild(el.firstChild); };
const REDUCE = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } })();
const nowS = () => Date.now() / 1000;
const S = { feed: null, lite: null, posts: [], feedBars: [], sigs: [], sig: null, F: { bars: [] }, p: 0, playing: false, speed: 3, last: 0, raf: 0, frames: 0, ready: false, why: '', dayBars: {} };

async function get(url, json) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, timer = ac ? setTimeout(() => ac.abort(), 9000) : 0;
  try { const r = await fetch(url, { cache: 'no-cache', ...(ac ? { signal: ac.signal } : {}) }); return r.ok ? await (json ? r.json() : r.text()) : null; } catch (_) { return null; } finally { clearTimeout(timer); }
}
async function getLite() {
  const F = window.PC_FEED;
  if (!F || !F.fetchLatest) return null;
  try { return await Promise.race([F.fetchLatest({ feedUrl: new URL('../status_feed.json', import.meta.url).href }), new Promise((r) => setTimeout(() => r(null), 15000))]); } catch (_) { return null; }
}
/** every chart post of the last 12 h (one per line; signed only when the feed pins a key): their bars merged, the newest kept whole */
async function getPosts() {
  const out = [];
  for (const u of B.feedUrls(S.feed)) {
    const t = await get(u, false);
    if (t == null) continue;
    for (const line of t.split('\n')) {
      if (!line.trim()) continue;
      try { const p = await B.parseVerified(line, S.feed, nowS()); if (p && !out.some((x) => x.rt === p.rt && x.t0 === p.t0)) out.push(p); } catch (_) { /* next line */ }
    }
  }
  return out.sort((a, b) => (+a.rt || +a.t || 0) - (+b.rt || +b.t || 0));
}
/** one bars-post-like object for livecore.trades: the newest post's open trades + every post's closed ones */
function joinPosts(posts) {
  if (!posts.length) return null;
  const last = posts[posts.length - 1], closed = [];
  for (const p of posts) for (const r of Array.isArray(p.closed) ? p.closed : []) if (r && !closed.some((x) => x.k === r.k && x.t === r.t)) closed.push(r);
  return { ...last, closed };
}
function rowsOf(lite, bars) {
  const rows = L.trades(lite, bars);
  // the board's bot / member tags (ATLAS MACD ...) next to the rows that lack them
  const bt = Array.isArray(lite && lite.board && lite.board.trades) ? lite.board.trades : [];
  for (const r of rows) {
    const m = bt.find((t) => t && Math.abs((+t.entry_t || 0) - r.t) <= 300 && (/short/i.test(t.side) ? -1 : 1) === r.dir);
    if (m) { if (!r.member && m.member) r.member = String(m.member).slice(0, 8); if (m.bot) r.bot = String(m.bot).slice(0, 12); }
  }
  return rows;
}

/* ---------------- the trade list ---------------- */
function drawList() {
  const box = $('tList'); clear(box);
  if (!S.sigs.length) {
    box.appendChild(h('p', 'rnone', S.why === 'offline' ? 'Could not reach the PC\'s feed right now: try again in a minute.'
      : 'No real trade in the PC\'s feed right now (it carries the last few). The days below replay the bots\' backtest twins.'));
    return;
  }
  for (const g of S.sigs.slice(0, 20)) {
    const p = C.et(g.t), b = h('button', 'rday tpick ' + (g.open ? 'open' : g.total > 0.5 ? 'win' : g.total < -0.5 ? 'loss' : ''));
    b.type = 'button'; b.dataset.id = g.id; b.setAttribute('aria-pressed', String(S.sig && S.sig.id === g.id));
    b.appendChild(h('span', '', p ? `${p.wd} ${p.md} ${p.hm}` : '-'));
    b.appendChild(h('small', '', `${g.bot === 'ATLAS' ? `ATLAS${g.member ? ' ' + g.member : ''}` : g.bot || 'Bot'} ${g.side} · ${g.open ? 'open' : C.usd(g.total, true)}`));
    b.setAttribute('aria-label', `${C.title(g)}, ${g.accts.length} account${g.accts.length === 1 ? '' : 's'}, ${g.open ? 'still open' : C.usd(g.total, true) + ' in all'}`);
    b.addEventListener('click', () => openTrade(g.id));
    box.appendChild(b);
  }
}

async function openTrade(id) {
  pause();
  const g = S.sigs.find((x) => x.id === id) || S.sigs[0]; if (!g) return;
  S.sig = g;
  for (const b of document.querySelectorAll('.tpick')) b.setAttribute('aria-pressed', String(b.dataset.id === g.id));
  try { const u = new URL(location.href); u.searchParams.set('trade', g.id); history.replaceState(null, '', u.pathname + u.search + '#tradeCard'); } catch (_) { /* file:// */ }
  // the bars: the chart posts first; the theater's day file when they do not reach back to this trade
  let bars = S.feedBars;
  if (!C.frame(g, bars).bars.length) {
    if (!(g.day in S.dayBars)) { const D = await get(`replay/${g.day}.json`, true); S.dayBars[g.day] = D && Array.isArray(D.bars) ? D.bars : []; }
    bars = C.mergeBars(S.dayBars[g.day], S.feedBars);
  }
  S.bars = bars; S.F = C.frame(g, bars); S.p = 0;
  $('tView').hidden = false;
  $('tTitle').textContent = C.title(g);
  const sc = $('tScrub'); sc.max = String(Math.max(0, S.F.bars.length - 1)); sc.value = '0';
  const R = C.results(g, bars, null);
  S.end = R;
  if (!S.F.bars.length) { S.p = 0; $('tNow').textContent = 'No 5-minute bars reach this trade (the PC sends today\'s; older days come from the nightly replay files). The results below are the real ones.'; }
  else $('tNow').textContent = `${g.accts.length} account${g.accts.length === 1 ? '' : 's'} in this trade. Press play to watch it.`;
  drawWhat(R);
  update();
  if (S.F.bars.length) { if (REDUCE) seek(S.F.bars.length - 1); else play(); }
}

/* ---------------- playback ---------------- */
function play() { if (!S.F.bars.length || S.playing) return; if (S.p >= S.F.bars.length - 1) S.p = 0; S.playing = true; S.last = performance.now(); $('tPlay').textContent = '❚❚'; $('tPlay').setAttribute('aria-label', 'Pause'); loop(); }
function pause() { S.playing = false; cancelAnimationFrame(S.raf); const b = $('tPlay'); if (b) { b.textContent = '▶'; b.setAttribute('aria-label', 'Play the trade'); } }
function loop() {
  if (!S.playing) return;
  const now = performance.now(), dt = Math.min(0.25, (now - S.last) / 1000); S.last = now;
  S.p = Math.min(S.F.bars.length - 1, S.p + dt * S.speed);
  update();
  if (S.p >= S.F.bars.length - 1) { pause(); return; }
  S.raf = requestAnimationFrame(loop);
}
function seek(p) { S.p = Math.max(0, Math.min(Math.max(0, S.F.bars.length - 1), p)); update(); }

/* ---------------- the accounts at the playhead ---------------- */
function update() {
  const g = S.sig; if (!g) return;
  const F = S.F, i = Math.floor(S.p), bar = F.bars[i], atEnd = !F.bars.length || i >= F.bars.length - 1;
  const pt = atEnd ? null : bar[0] + C.TF;
  const R = C.results(g, S.bars, pt);
  $('tScrub').value = String(i);
  const p = C.et(bar ? bar[0] + C.TF : g.xt || g.t);
  $('tClock').textContent = p ? `${p.hm} ET` : '';
  $('tPrice').textContent = bar ? bar[4].toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '-';
  const ol = $('tAccts'); clear(ol);
  for (const r of R.rows) {
    const li = h('li', r.done ? 'done' : r.live ? 'live' : '');
    const top = h('div', 'trow');
    top.appendChild(h('b', '', r.name));
    top.appendChild(h('span', 'tusd ' + (r.usd > 0.5 ? 'pos' : r.usd < -0.5 ? 'neg' : ''), r.usd === null ? 'not reported' : `${C.usd(r.usd, true)}${r.r !== null ? ' · ' + C.rTxt(r.r) : ''}`));
    li.appendChild(top);
    const words = r.done ? `${r.qty != null ? r.qty + ' MNQ · ' : ''}${C.whyTxt(r.why)}${r.xt ? ' at ' + (C.et(r.xt) || {}).hm + ' ET' : ''}`
      : r.open && atEnd ? `${r.qty != null ? r.qty + ' MNQ · ' : ''}still open in the bot's record`
        : r.live ? `${r.qty != null ? r.qty + ' MNQ · ' : ''}in the trade (marked to this bar)` : 'not in yet';
    li.appendChild(h('small', '', words));
    ol.appendChild(li);
  }
  const tot = h('li', 'ttot'); const tr = h('div', 'trow');
  tr.appendChild(h('b', '', atEnd ? 'All accounts' : 'All accounts so far')); tr.appendChild(h('span', 'tusd ' + (R.total > 0.5 ? 'pos' : R.total < -0.5 ? 'neg' : ''), C.usd(R.total, true)));
  tot.appendChild(tr); ol.appendChild(tot);
  if (F.bars.length && atEnd && !S.playing) $('tNow').textContent = endLine(g, R);
  else if (F.bars.length && S.playing) $('tNow').textContent = playLine(g, R, i);
  draw(R);
}
function playLine(g, R, i) {
  const F = S.F;
  if (i < F.entryI) return `Before the entry: ${(C.et(g.t) || {}).hm || ''} ET is coming.`;
  const done = R.rows.filter((r) => r.done), live = R.rows.filter((r) => r.live);
  if (live.length) return `In the trade: ${live.map((r) => `${r.name} ${C.usd(r.usd, true)}`).join(' · ')}`;
  if (done.length) return `Out: ${done.map((r) => `${r.name} ${C.usd(r.usd, true)}`).join(' · ')}`;
  return 'Watching the price.';
}
function endLine(g, R) {
  const P = R.plan, base = `${C.title(g)}: ${C.usd(R.total, true)} across ${R.rows.length} account${R.rows.length === 1 ? '' : 's'}.`;
  if (R.what.length) return `${base} One or more accounts ended differently from the bot: ${C.usd(R.missed, true)} vs the bot's plan.`;
  if (P.r !== null) return `${base} Every account followed the bot (${C.rTxt(P.r)}).`;
  return base;
}
function drawWhat(R) {
  const box = $('tWhat'); clear(box);
  const g = S.sig, P = R.plan;
  box.appendChild(h('h3', '', 'What if'));
  const ul = h('ul', 'twhat');
  if (P.r === null) ul.appendChild(h('li', 'rnone', g.open ? 'Still open: the bot\'s result is not known yet.' : 'Not enough to say what the bot would have made here (no exits with $ and no bars).'));
  else {
    ul.appendChild(h('li', '', P.src === 'accounts' ? `The bot's own exit: ${C.whyTxt(P.why)}, ${C.rTxt(P.r)} (what ${P.n} account${P.n === 1 ? '' : 's'} got).`
      : `The bot's plan on the bars: ${C.whyTxt(P.why)} at ${C.rTxt(P.r)} (${(C.et(P.t) || {}).hm || ''} ET).`));
    if (!R.what.length) ul.appendChild(h('li', '', 'Every account matched the bot: nothing left on the table.'));
    for (const w of R.what) ul.appendChild(h('li', w.diff < 0 ? 'neg' : 'pos', w.text));
    if (R.what.length && R.botTotal !== null) ul.appendChild(h('li', 'sum', `All accounts the bot's way: about ${C.usd(R.botTotal, true)}, against ${C.usd(R.total, true)} real.`));
  }
  const stuck = R.rows.filter((r) => r.open);
  if (stuck.length && !g.accts.every((a) => a.open)) ul.appendChild(h('li', 'rnone', `${stuck.map((r) => r.name).join(', ')}: still open in the bot's record while the others closed. If it was closed by hand, the record catches up from NinjaTrader.`));
  box.appendChild(ul);
}

/* ---------------- the chart ---------------- */
function draw() {
  const cv = $('tChart'); if (!cv || !cv.getContext) return;
  const W = Math.max(260, cv.clientWidth), H = cv.clientHeight || 260, dpr = Math.min(2, window.devicePixelRatio || 1);
  if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
  const gx = cv.getContext('2d'); gx.setTransform(dpr, 0, 0, dpr, 0, 0); gx.clearRect(0, 0, W, H);
  S.frames++;
  const g = S.sig, F = S.F, Bs = F.bars;
  if (!g || !Bs.length) { gx.fillStyle = 'rgba(207, 210, 214, .75)'; gx.font = '14px system-ui, sans-serif'; gx.textAlign = 'center'; gx.fillText('No bars for this trade', W / 2, H / 2); return; }
  const i = Math.floor(S.p), frac = REDUCE ? 1 : S.p - i, n = Bs.length;
  let lo = Infinity, hi = -Infinity;
  for (const b of Bs) { lo = Math.min(lo, b[3]); hi = Math.max(hi, b[2]); }
  for (const v of [g.entry, g.stop, g.target]) if (C.num(v) !== null) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  const pad = (hi - lo) * 0.07 || 5; lo -= pad; hi += pad;
  const top = 30, bot = H - 24, Lx = 8, Rx = W - 62;
  const x = (k) => Lx + (Rx - Lx) * ((k + 0.5) / n), y = (v) => bot - (bot - top) * ((v - lo) / (hi - lo));
  gx.fillStyle = 'rgba(207, 210, 214, .75)'; gx.font = '12px system-ui, sans-serif'; gx.textAlign = 'left';
  for (let k = 0; k <= 4; k++) { const v = lo + (hi - lo) * k / 4; gx.fillText(Math.round(v).toLocaleString('en-US'), Rx + 6, y(v) + 4); }
  // the plan: entry, the bot's stop and target (from the entry bar on)
  const x0 = x(F.entryI) - 4, x1 = x(n - 1) + 4;
  if (i >= F.entryI) {
    if (C.num(g.target) !== null) { gx.fillStyle = 'rgba(119,219,137,.08)'; gx.fillRect(x0, Math.min(y(g.entry), y(g.target)), x1 - x0, Math.abs(y(g.target) - y(g.entry))); }
    if (C.num(g.stop) !== null) { gx.fillStyle = 'rgba(239,68,68,.08)'; gx.fillRect(x0, Math.min(y(g.entry), y(g.stop)), x1 - x0, Math.abs(y(g.stop) - y(g.entry))); }
  }
  const line = (v, col, dash, label, under) => {
    if (C.num(v) === null) return;
    gx.setLineDash(dash); gx.strokeStyle = col; gx.lineWidth = 1.4; gx.beginPath(); gx.moveTo(x0, y(v)); gx.lineTo(x1, y(v)); gx.stroke(); gx.setLineDash([]);
    gx.fillStyle = col; gx.font = '700 11px system-ui, sans-serif'; gx.textAlign = 'right'; gx.fillText(label, Rx - 2, y(v) + (under ? 13 : -4));
  };
  line(g.entry, '#4baff1', [], 'entry'); line(g.stop, '#ef4444', [5, 4], 'stop'); line(g.target, '#77db89', [5, 4], 'target');
  // a stop one account moved by hand (e.g. to breakeven): its own thin line
  for (const a of g.accts) if (C.num(a.stop) !== null && a.stop !== g.stop && C.num(g.stop) !== null) { line(a.stop, '#7a7d81', [2, 3], `${a.name} stop moved`, a.stop === g.entry || (a.stop - g.entry) * g.dir > 0); break; }
  // candles (the last one grows while the playhead moves through it)
  const cw = Math.max(2, (Rx - Lx) / n * 0.62);
  for (let k = 0; k <= i && k < n; k++) {
    const b = Bs[k], grow = k === i ? frac : 1, o = b[1], c = o + (b[4] - o) * grow, hh = o + (b[2] - o) * Math.min(1, grow * 1.4), ll = o + (b[3] - o) * Math.min(1, grow * 1.4);
    const up = c >= o, col = up ? '#77db89' : '#7a7d81';
    gx.strokeStyle = col; gx.lineWidth = 1; gx.beginPath(); gx.moveTo(x(k), y(hh)); gx.lineTo(x(k), y(ll)); gx.stroke();
    gx.fillStyle = up ? 'rgba(119,219,137,.85)' : 'rgba(122, 125, 129, .85)';
    if (k === i) { gx.shadowColor = col; gx.shadowBlur = 12; }
    gx.fillRect(x(k) - cw / 2, y(Math.max(o, c)), cw, Math.max(1, Math.abs(y(o) - y(c))));
    gx.shadowBlur = 0;
  }
  // the entry and each account's exit, as they happen
  const at = (t) => { let k = Bs.findIndex((b) => b[0] + C.TF >= t); return k < 0 ? n - 1 : k; };
  if (i >= F.entryI) { gx.beginPath(); gx.arc(x(F.entryI), y(g.entry), 5, 0, Math.PI * 2); gx.fillStyle = '#4baff1'; gx.shadowColor = '#4baff1'; gx.shadowBlur = 10; gx.fill(); gx.shadowBlur = 0; }
  const marks = new Map();                            // the accounts that left on the same bar at the same price share one dot + one label
  for (const a of g.accts) {
    if (a.open || C.num(a.xt) === null) continue;
    const k = at(a.xt); if (k > i) continue;
    const lvl = { TARGET: a.target ?? g.target, STOP: a.stop ?? g.stop, BE: a.entry ?? g.entry }[a.why];
    const px = C.num(a.exit) ?? C.num(lvl) ?? (C.num(a.usd) !== null && a.qty ? (a.entry ?? g.entry) + a.usd / (a.qty * C.PT_USD) * g.dir : null);
    if (px === null) continue;
    const m = [...marks.values()].find((o) => o.k === k && Math.abs(o.px - px) <= 2) || { k, px, names: [], usd: 0 };
    m.names.push(a.name.replace(' eval', '')); m.usd += C.num(a.usd) || 0; marks.set(`${m.k}:${m.px}`, m);
  }
  for (const m of marks.values()) {
    const col = m.usd > 0.5 ? '#77db89' : m.usd < -0.5 ? '#ef4444' : '#cfd2d6', right = x(m.k) > W / 2;
    gx.beginPath(); gx.arc(x(m.k), y(m.px), 5, 0, Math.PI * 2); gx.fillStyle = col; gx.shadowColor = col; gx.shadowBlur = 10; gx.fill(); gx.shadowBlur = 0;
    gx.font = '600 11px system-ui, sans-serif'; gx.textAlign = right ? 'right' : 'left';
    const below = y(m.px) < top + 30 || (g.dir === -1 && y(m.px) < bot - 30);
    gx.fillText(m.names.join(', '), x(m.k) + (right ? -9 : 9), y(m.px) + (below ? 16 : -9));
  }
  gx.strokeStyle = 'rgba(75,175,241,.6)'; gx.lineWidth = 1; gx.beginPath(); gx.moveTo(x(i) + cw / 2 + 2, top - 6); gx.lineTo(x(i) + cw / 2 + 2, bot + 6); gx.stroke();
  gx.fillStyle = 'rgba(207, 210, 214, .8)'; gx.font = '12px system-ui, sans-serif'; gx.textAlign = 'center';
  for (let k = 0; k < n; k += Math.max(4, Math.round(n / 5))) if (x(k) > 22 && x(k) < Rx - 16) gx.fillText((C.et(Bs[k][0]) || {}).hm || '', x(k), H - 7);
}

/* ---------------- boot ---------------- */
async function boot() {
  $('tPlay').addEventListener('click', () => (S.playing ? pause() : play()));
  $('tEnd').addEventListener('click', () => { pause(); seek(S.F.bars.length - 1); });
  $('tScrub').addEventListener('input', (e) => { pause(); seek(Number(e.target.value)); });
  addEventListener('resize', () => draw());
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  S.feed = await get('../status_feed.json', true);
  const [lite, posts] = await Promise.all([getLite(), getPosts()]);
  S.lite = lite; S.posts = posts;
  S.feedBars = C.mergeBars(...posts.map((p) => B.unpack(p)));
  S.sigs = C.group(rowsOf(lite, joinPosts(posts)));
  S.why = !lite && !posts.length ? 'offline' : '';
  const t = lite && +lite.t ? +lite.t : null;
  $('tAge').textContent = t ? `PC feed ${L.ago(nowS() - t)}` : 'PC feed: none';
  const want = new URLSearchParams(location.search).get('trade');
  S.sig = S.sigs.find((x) => x.id === want) || S.sigs[0] || null;
  drawList();
  if (S.sig) await openTrade(S.sig.id);
  S.ready = true; document.documentElement.dataset.trades = 'ready';
}
window.NQTRADES = { S, ready: () => S.ready, play, pause, seek, openTrade, C };
boot();
