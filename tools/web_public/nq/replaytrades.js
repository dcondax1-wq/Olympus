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
  $('tradeCard').classList.toggle('none', !S.sigs.length); $('tJump').hidden = !S.sigs.length;
  if (!S.sigs.length) {
    box.appendChild(h('p', 'rnone', S.why === 'offline' ? 'The PC has not sent its trades, so there is nothing to replay here yet.'
      : 'None in the PC\'s feed right now. The next real trade shows up here by itself.'));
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
  S.bars = bars; S.F = C.frame(g, bars); S.p = 0; V.base = Math.max(12, S.F.bars.length + 1); V.fit(); cross = null; hud(); EASE.lo = undefined;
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
function play() { if (!S.F.bars.length || S.playing) return; if (S.p >= S.F.bars.length - 1) S.p = 0; S.playing = true; S.last = performance.now(); $('tPlay').classList.add('on'); $('tPlay').setAttribute('aria-label', 'Pause'); loop(); }
function pause() { S.playing = false; cancelAnimationFrame(S.raf); const b = $('tPlay'); if (b) { b.classList.remove('on'); b.setAttribute('aria-label', 'Play the trade'); } }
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
  $('tScrub').value = String(i); fill($('tScrub'));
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
const V = window.RCHART.view(40, () => S.F.bars.length, 2), EASE = { on: false };
let cross = null;
const hm = (t) => (C.et(t) || {}).hm || '';
const fill = (sc) => sc.style.setProperty('--f', `${(100 * Number(sc.value) / Math.max(1, Number(sc.max))).toFixed(2)}%`);
const hud = () => $('tChart').parentNode.classList.toggle('xh', !!cross);
function draw() {
  const cv = $('tChart'); if (!cv || !cv.getContext) return;
  S.frames++;
  const g0 = S.sig, F = S.F, Bs = F.bars, n = Bs.length;
  cv.parentNode.hidden = !n;                                  // no bars for this trade: the words say it, no empty box
  if (!g0 || !n) return;
  const i = Math.floor(S.p), sig = g0;
  window.RCHART.paint(cv, { bars: Bs, upto: i, start: V.start === null ? 0 : V.start, n: V.n, levels: [sig.entry, sig.stop, sig.target].map(C.num), ease: EASE, cross, hm,
    under: ({ g, X, Y, P, px }) => {
      if (i < F.entryI) return;
      const x0 = X(F.entryI) - px / 2, x1 = X(n - 1) + px / 2, box = (v, col) => { if (C.num(v) === null) return; g.fillStyle = col; g.fillRect(x0, Math.min(Y(sig.entry), Y(v)), x1 - x0, Math.abs(Y(v) - Y(sig.entry))); };
      box(sig.target, P.winBg); box(sig.stop, P.lossBg);
    },
    over: (K) => {
      const { g, X, Y, P } = K, x0 = X(F.entryI) - K.px / 2, x1 = X(n - 1) + K.px / 2;
      // the plan from the entry on: entry, the bot's stop and target
      const line = (v, col, dash, label, under) => {
        if (C.num(v) === null) return;
        g.setLineDash(dash); g.strokeStyle = col; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x0, Y(v)); g.lineTo(x1, Y(v)); g.stroke(); g.setLineDash([]); g.lineWidth = 1;
        g.fillStyle = col; K.font(700, 13); g.textAlign = 'right'; g.fillText(label, Math.min(K.R, x1) - 4, Y(v) + (under && Y(v) < K.bot - 20 ? 11 : -10));
      };
      line(sig.entry, P.ice, [], 'entry'); line(sig.stop, P.loss, [5, 4], 'stop', sig.dir === 1); line(sig.target, P.win, [5, 4], 'target', sig.dir === -1);
      // a stop one account moved by hand (e.g. to breakeven): its own thin line
      for (const a of sig.accts) if (C.num(a.stop) !== null && a.stop !== sig.stop && C.num(sig.stop) !== null) { line(a.stop, P.text, [2, 3], `${a.name} stop moved`, a.stop === sig.entry || (a.stop - sig.entry) * sig.dir > 0); break; }
      const dot = (x, y, col) => { g.beginPath(); g.arc(x, y, 5.5, 0, Math.PI * 2); g.fillStyle = col; g.fill(); g.strokeStyle = P.bg; g.lineWidth = 2; g.stroke(); g.lineWidth = 1; };
      if (i >= F.entryI) dot(X(F.entryI), Y(sig.entry), P.ice);
      // each account's exit as it happens; the accounts that left on the same bar at the same price share one dot + one label
      const at = (t) => { const k = Bs.findIndex((b) => b[0] + C.TF >= t); return k < 0 ? n - 1 : k; }, marks = [];
      for (const a of sig.accts) {
        if (a.open || C.num(a.xt) === null) continue;
        const k = at(a.xt); if (k > i) continue;
        const lvl = { TARGET: a.target ?? sig.target, STOP: a.stop ?? sig.stop, BE: a.entry ?? sig.entry }[a.why];
        const px = C.num(a.exit) ?? C.num(lvl) ?? (C.num(a.usd) !== null && a.qty ? (a.entry ?? sig.entry) + a.usd / (a.qty * C.PT_USD) * sig.dir : null);
        if (px === null) continue;
        let m = marks.find((o) => o.k === k && Math.abs(o.px - px) <= 2); if (!m) marks.push(m = { k, px, names: [], usd: 0 });
        m.names.push(a.name.replace(' eval', '')); m.usd += C.num(a.usd) || 0;
      }
      for (const m of marks) {
        const col = m.usd > 0.5 ? P.win : m.usd < -0.5 ? P.loss : P.strong, x = X(m.k), y = Y(m.px), right = x > K.R / 2, below = y < K.top + 30 || (sig.dir === -1 && y < K.bot - 30);
        dot(x, y, col); K.font(600, 13); g.fillStyle = col; g.textAlign = right ? 'right' : 'left'; g.fillText(m.names.join(', '), x + (right ? -10 : 10), y + (below ? 15 : -14));
      }
    } });
}

/* ---------------- boot ---------------- */
async function boot() {
  $('tPlay').addEventListener('click', () => (S.playing ? pause() : play()));
  $('tEnd').addEventListener('click', () => { pause(); seek(S.F.bars.length - 1); });
  $('tScrub').addEventListener('input', (e) => { pause(); seek(Number(e.target.value)); });
  window.RCHART.touch($('tChart'), { min: 12, max: 200, get: () => ({ start: V.start === null ? 0 : V.start, n: V.n, px: ($('tChart').clientWidth - 60) / V.n }),
    set: (a, n) => { V.set(a, n, S.F.bars.length); draw(); }, fit: () => { V.fit(); draw(); }, cross: (p) => { cross = p; hud(); draw(); } });
  addEventListener('resize', () => draw());
  new MutationObserver(() => requestAnimationFrame(draw)).observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme', 'data-oly-scheme'] });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  S.feed = await get('../status_feed.json', true);
  const [lite, posts] = await Promise.all([getLite(), getPosts()]);
  S.lite = lite; S.posts = posts;
  S.feedBars = C.mergeBars(...posts.map((p) => B.unpack(p)));
  S.sigs = C.group(rowsOf(lite, joinPosts(posts)));
  S.why = !lite && !posts.length ? 'offline' : '';
  const t = lite && +lite.t ? +lite.t : null;
  $('tAge').textContent = t ? `From the PC ${L.ago(nowS() - t)}` : 'PC is quiet';
  const want = new URLSearchParams(location.search).get('trade');
  S.sig = S.sigs.find((x) => x.id === want) || S.sigs[0] || null;
  drawList();
  if (S.sig) await openTrade(S.sig.id);
  S.ready = true; document.documentElement.dataset.trades = 'ready';
}
window.NQTRADES = { S, ready: () => S.ready, play, pause, seek, openTrade, C };
boot();
