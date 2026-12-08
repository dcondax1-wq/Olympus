// TITAN: the NQ trading cockpit (night-omega-trade 2026-12-08, directive §38). Read only: GET only, nothing placed, nothing armed.
// Numbers: the PC's 15-minute post (price at its report, bots, NinjaTrader's rows per account, wide-day call) via ../pc_feed.js; home.json
// with that post laid over (olympus/truth.js) for the board cards; the PC's chart post (nq/nqbars.js) for the candles; nq/brief.json for
// the cloud brief. Each shows its source and time. A missing one says "waiting for data"; an old one is marked with its age.
import { boot, fmt, fresh, esc, sheet } from './kit.js';
import * as D from './tradedata.js';
import { candles } from './candles.js';

const $ = (id) => document.getElementById(id);
const B = D.B;
const STORE = 'omega.titan.tf';
const TFS = [{ k: '5m', s: 300, label: '5m' }, { k: '15m', s: 900, label: '15m' }, { k: '1h', s: 3600, label: '1h' }];
const QUOTE_FRESH = 20 * 60, BAR_FRESH = 20 * 60;
const S = { data: null, tf: '5m', chart: null, busy: false, at: 0 };
try { const v = localStorage.getItem(STORE); if (TFS.some((x) => x.k === v)) S.tf = v; } catch (e) { /* private mode */ }

boot({ art: 'bg-titan', nav: 'trading', glows: [[52, 34, 240, 'v'], [50, 44, 120, 'g', 2], [86, 30, 120, 'v', 4]], motes: 'gold' });

const now = () => Date.now() / 1000;
const ago = (t) => (t == null ? '' : fmt.ago(now() - t));
const money = (v, s) => fmt.usd(v, s);

// ------------------------------------------------------------------------------------------------ the quote (source + time, labelled)
function quoteOf(d) {
  const q = d && d.lite ? B.pcNow(d.lite) : null, bars = d && d.bars ? d.bars : null;
  const last = bars && bars.bars.length ? bars.bars[bars.bars.length - 1] : null;
  const lastEnd = last ? last[0] + bars.tf : null;
  return { q, last, lastEnd, bars };
}
function renderQuote() {
  const d = S.data, { q, last, lastEnd, bars } = quoteOf(d), el = $('qPx'), n = now();
  const sym = bars && bars.sym ? bars.sym : '';
  $('qSym').textContent = 'NQ futures' + (sym ? ' · ' + sym : '');
  if (!q && !last) {
    el.className = 't-q-px wait'; el.textContent = 'waiting for data';
    $('qSrc').textContent = d ? 'No price from the PC and no bars in reach yet.' : 'Loading the PC report…';
    $('qBar').textContent = ''; fresh($('qFresh'), null, QUOTE_FRESH, 'PC'); return;
  }
  const useQ = q && (!lastEnd || q.t >= lastEnd);
  const p = useQ ? q.px : last[4];
  const tP = useQ ? q.t : lastEnd, old = n - tP > 12 * 3600;
  el.className = 't-q-px o-num' + (old ? ' old' : '');
  const diff = useQ && last ? q.px - last[4] : null;
  el.innerHTML = esc(fmt.price(p)) + (diff != null && Math.abs(diff) >= 0.25 ? `<span class="chg ${diff > 0 ? 'up' : 'down'}" title="versus the last bar's close">${diff > 0 ? '+' : '−'}${esc(fmt.price(Math.abs(diff)))}</span>` : '');
  if (useQ) {
    $('qSrc').innerHTML = `Quote: <b>the PC's price at its ${esc(D.hmET(q.t, n))} report</b> (NinjaTrader)${diff != null && Math.abs(diff) >= 0.25 ? ' · change is versus the last bar' : ''}`;
    fresh($('qFresh'), q.t, QUOTE_FRESH, 'quote');
  } else {
    $('qSrc').innerHTML = `${old ? `<b class="t-old">OLD: ${esc(D.ageShort(n - lastEnd))} old, not the current price.</b> ` : ''}Price: <b>the last bar's close</b> (${esc(bars.srcText)})${q ? ` · the PC's last quote ${esc(fmt.price(q.px))} at ${esc(D.hmET(q.t, n))} is older` : ''}`;
    fresh($('qFresh'), lastEnd, BAR_FRESH, 'bar');
  }
  $('qBar').innerHTML = last ? `Last ${bars.tf / 60}-min bar <b>${esc(D.hmET(last[0], n).replace(' ET', ''))}–${esc(D.hmET(lastEnd, n))}</b> · close <b>${esc(fmt.price(last[4]))}</b> · ${esc(D.ageShort(n - lastEnd))} ago` : 'No chart bars in reach.';
  $('quote').setAttribute('aria-label', `NQ ${fmt.price(p)}, ${useQ ? 'PC quote at ' + D.hmET(q.t, n) : 'last bar close'}`);
}

// ------------------------------------------------------------------------------------------------ the HUD over the painting
function renderHud() {
  const d = S.data, s = D.session(now()), bt = d ? D.bots(d.home, d.lite, chartModel(), now()) : null, el = $('hud');
  const pcAge = bt && bt.pc.age != null ? bt.pc.age : null, live = pcAge != null && pcAge <= 20 * 60 && bt.pc.running !== false;
  const lab = (x, y, cls, span, b, small) => `<div class="o-label ${cls}" style="left:${x}%;top:${y}%"><span>${span}</span><b>${b}</b>${small ? `<small>${small}</small>` : ''}</div>`;
  const pcB = !d ? 'loading' : pcAge == null ? 'no report yet' : live ? `<i class="pulse"></i>Live · ${esc(D.ageShort(pcAge))}${pcAge >= 90 ? ' ago' : ''}` : `${pcAge < 3600 ? 'Quiet' : 'Silent'} · ${esc(D.ageShort(pcAge))}`;
  const armed = bt ? bt.bots.filter((b) => b.armed).map((b) => b.name) : [];
  const botB = !bt || pcAge == null ? 'waiting' : bt.pc.running === false ? 'Stopped' : `${armed.length ? 'Armed' : 'Not armed'} · ${bt.flat ? 'flat' : 'in a trade'}`;
  const nextW = bt ? (bt.bots[0].windowOpen ? 'entry window open' : bt.bots[0].window.replace(/^next entry window\s*/i, 'next ')) : '';
  el.innerHTML = lab(50, 34, live ? 'on' : 'off', 'PC link', pcB, bt && bt.pc.verdict ? esc(bt.pc.verdict.label.toLowerCase()) : '')
    + lab(25, 92, s.open ? 'on' : 'off', 'Session', esc(s.name) + (s.sub ? ` <small style="display:inline">· ${esc(s.sub)}</small>` : ''), esc(s.next || ''))
    + lab(75, 92, bt && !bt.flat ? 'on' : '', armed.length > 1 ? 'Zlarior · ATLAS' : 'Bots', esc(botB), esc(nextW));
}

// ------------------------------------------------------------------------------------------------ the session ribbon
function renderSession() {
  const s = D.session(now()), el = $('sess'), pos = D.ribbonPos(s);
  const inTxt = s.inMin != null ? (s.inMin >= 60 ? `${Math.floor(s.inMin / 60)} h ${s.inMin % 60} min` : `${s.inMin} min`) : '';
  const segs = D.RIBBON.map((r) => `<i class="${r.k}${(s.k === r.k || (s.k === 'closed' && r.k === 'closed' && s.sub === 'daily halt')) ? ' cur' : ''}" style="width:${((r.to - r.from) / 1440 * 100).toFixed(3)}%"></i>`).join('');
  el.innerHTML = `<div class="t-sess-top"><div class="t-sess-name${s.open ? '' : ' closed'}">${esc(s.open ? s.name + ' session' : 'Market closed')}</div><div class="t-sess-clock">${esc(s.hm)} ET</div></div>
    <div class="t-sess-sub">${esc(s.open ? (s.sub ? s.sub.charAt(0).toUpperCase() + s.sub.slice(1) + ' · ' : '') + 'Globex open' : s.sub === 'weekend' ? 'Weekend' : 'Daily halt 17:00–18:00 ET')} · ${esc(s.next)}${inTxt ? ' in ' + esc(inTxt) : ''}</div>
    <div class="t-rib-wrap"><div class="t-rib" aria-hidden="true">${segs}</div>${pos != null ? `<div class="t-needle" style="left:${(pos * 100).toFixed(2)}%"></div>` : ''}</div>
    <div class="t-rib-lab" aria-hidden="true"><span style="left:0">18:00 Asia</span><span style="left:33.33%">02:00 London</span><span style="left:58.33%">08:00 NY</span><span style="left:95.83%">17:00</span></div>`;
  el.setAttribute('aria-label', `Market session: ${s.line}. ${s.next}.`);
}

// ------------------------------------------------------------------------------------------------ the chart
let modelCache = null;
function chartModel() {
  const d = S.data;
  if (!d || !d.bars || !d.bars.post) return null;
  if (modelCache && modelCache.post === d.bars.post && now() - modelCache.at < 30) return modelCache.m;
  let m = null; try { m = B.model(d.bars.post, 'all', now(), d.lite); } catch (e) { m = null; }
  if (m) m.open = []; // filled below from the post's own open list (with names)
  if (m && Array.isArray(d.bars.post.open)) {
    const names = { z50k: 'Zlarior 50K', z25k2: 'Zlarior 25K #2', atlas25f: 'ATLAS 25K', rapid25: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2' };
    m.open = d.bars.post.open.filter((r) => r && typeof r === 'object' && names[r.k] && Number.isFinite(+r.e)).map((r) => ({ k: r.k, name: names[r.k], s: +r.s === -1 ? -1 : 1, q: r.q, e: +r.e, sl: r.sl == null ? null : +r.sl, tp: r.tp == null ? null : +r.tp, be: !!r.be, t: +r.t }));
  }
  modelCache = { post: d.bars.post, at: now(), m };
  return m;
}
function renderTf() {
  const d = S.data, have = d && d.bars && d.bars.bars.length;
  $('tf').innerHTML = TFS.map((x) => `<button type="button" data-tf="${x.k}" aria-pressed="${x.k === S.tf}"${have ? '' : ' disabled'}><span>${x.label}</span></button>`).join('');
  $('tf').querySelectorAll('button').forEach((b) => { b.onclick = () => { S.tf = b.dataset.tf; try { localStorage.setItem(STORE, S.tf); } catch (e) { /* fine */ } renderTf(); renderChart(true); }; });
}
function renderChart(resetView) {
  const d = S.data, cv = $('cv'), n = now();
  if (!S.chart) S.chart = candles(cv, {});
  if (!d || !d.bars || !d.bars.bars.length) {
    S.chart && S.chart.set({ bars: [], tf: 300 }); $('stale').hidden = true;
    $('chartAsOf').textContent = d ? 'no bars in reach' : 'loading';
    $('chartNote').innerHTML = d ? 'No chart bars: the PC\'s chart post and the site\'s NQ bars file did not answer. Nothing is drawn rather than a guess.' : 'Loading bars…';
    return;
  }
  const tf = TFS.find((x) => x.k === S.tf) || TFS[0], base = d.bars;
  const bars = tf.s > base.tf ? D.aggregate(base.bars, base.tf, tf.s) : base.bars;
  const { q, lastEnd } = quoteOf(d);
  const quote = q && lastEnd && q.t >= lastEnd + 600 ? { px: q.px, t: q.t, tag: 'PC ' + D.hmET(q.t, n).replace(' ET', '') } : null;
  const m = chartModel(), bt = D.bots(d.home, d.lite, m, n);
  let lines = [];
  if (bt.open.length) {
    const L = new Map();
    for (const o of bt.open) for (const [kind, p, w] of [['entry', o.entry, 'Entry'], ['stop', o.stop, o.be ? 'Stop BE' : 'Stop'], ['target', o.target, 'Target']]) {
      if (typeof p !== 'number' || !Number.isFinite(p)) continue;
      const key = kind + ':' + p; if (!L.has(key)) L.set(key, { kind, price: p, title: w });
    }
    lines = [...L.values()];
  }
  const lastBarEnd = bars[bars.length - 1][0] + tf.s;
  S.chart.set({ bars, tf: tf.s, quote, lines, now: n, staleS: Math.max(BAR_FRESH, tf.s * 2),
    label: `NQ ${tf.label} candlestick chart, ${bars.length} bars to ${D.hmET(lastBarEnd, n)}, last close ${fmt.price(bars[bars.length - 1][4])}${quote ? `; the PC's newer price ${fmt.price(quote.px)} at ${D.hmET(quote.t, n)} is marked at the right edge, not joined` : ''}${lines.length ? '; open position lines drawn' : ''}.` });
  if (resetView) S.chart.reset();
  if (R3.on) feed3d();
  const age = n - lastBarEnd, stale = age > BAR_FRESH, sb = $('stale');
  sb.hidden = !stale;
  if (stale) sb.innerHTML = `<span>Last bar <b>${esc(D.hmET(lastBarEnd, n))}</b> · <b>${esc(D.ageShort(age))} old</b>${quote ? ` · newer PC price ${esc(fmt.price(quote.px))} at ${esc(D.hmET(quote.t, n))} (◇, not joined)` : ''}</span>`;
  $('chartAsOf').textContent = `${tf.label}${tf.s > base.tf ? ' (built from 5-min)' : ''} · ${base.src === 'pc' ? 'PC NinjaTrader' : 'site file'}`;
  const parts = [];
  parts.push(`Source: <b>${esc(base.srcText)}</b>${base.sym ? ' (' + esc(base.sym) + ')' : ''}.`);
  if (stale && base.src === 'pc') parts.push('The PC sends bars about hourly while the bots trade (01:50–16:10 ET) and right after each entry or exit.');
  if (!lines.length) parts.push('No open position, so no entry / stop / target lines.');
  parts.push('<br>Tap: crosshair · drag: pan · pinch: zoom · double-tap: reset.');
  $('chartNote').innerHTML = parts.join(' ');
}

// ------------------------------------------------------------------------------------------------ bots, position, risk, thinking, sources
function chip(cls, txt) { return `<span class="o-badge ${cls}">${esc(txt)}</span>`; }
function renderBots() {
  const d = S.data, el = $('bots');
  if (!d) return;
  const bt = D.bots(d.home, d.lite, chartModel(), now());
  fresh($('botsAge'), bt.pc.t, 20 * 60, 'PC');
  if (bt.pc.t == null) { el.innerHTML = '<div class="o-glass o-empty">waiting for data: no report from the PC yet</div>'; return; }
  const stale = bt.pc.age > 20 * 60;
  el.innerHTML = bt.bots.map((b) => {
    const run = b.running === true ? chip('mint', 'Running') : b.running === false ? chip('red', 'Stopped') : chip('', 'Unknown');
    const arm = b.armed === true ? chip('gold', 'Armed · live') : b.armed === false ? chip('', 'Not armed') : '';
    const win = b.windowOpen ? 'Entry window open now' : b.window ? b.window.charAt(0).toUpperCase() + b.window.slice(1) : '';
    const tt = b.tradesToday != null && b.maxDay != null ? ` · ${b.tradesToday} of ${b.maxDay} trade${b.maxDay === 1 ? '' : 's'} today` : '';
    const st = b.state ? b.state.charAt(0).toUpperCase() + b.state.slice(1) : 'No state line in the PC report.';
    const extra = '';
    return `<article class="t-bot o-glass"><div class="t-bot-top"><div class="t-bot-name">${esc(b.name)}<small>${esc(b.method)}${stale ? ' · as of ' + esc(D.hmET(bt.pc.t, now())) : ''}</small></div><div class="t-chips">${run}${arm}</div></div>
      <div class="t-state">${esc(st)}${extra}<small>${esc(win)}${esc(tt)}</small></div></article>`;
  }).join('');
}
function renderPos() {
  const d = S.data, el = $('pos'), n = now();
  if (!d) return;
  const bt = D.bots(d.home, d.lite, chartModel(), n);
  if (bt.pc.t == null && !bt.open.length) { el.innerHTML = '<div class="o-empty">waiting for data: no report from the PC yet</div>'; return; }
  const price = d.lite ? B.pcNow(d.lite) : null;
  if (bt.open.length || bt.ntOpen.length) {
    const rows = bt.open.length ? bt.open : bt.ntOpen.map((x) => ({ name: x.name, side: x.side, qty: x.qty, entry: null, stop: null, target: null }));
    el.innerHTML = rows.map((o) => {
      const nt = bt.ntOpen.find((x) => x.name === o.name);
      const pnl = nt && nt.open != null ? nt.open : o.usd != null ? o.usd : null;
      return `<div class="t-trade"><div class="t-trade-top"><b>${esc(o.name)} · ${esc(o.side)}${o.qty ? ' ' + esc(o.qty) + ' micro' + (o.qty === 1 ? '' : 's') : ''}</b>${o.t ? `<small class="dim">since ${esc(D.hmET(o.t, n))}</small>` : ''}</div>
        <div class="o-stats c4"><div class="o-stat"><span>Entry</span><b>${esc(fmt.price(o.entry))}</b></div><div class="o-stat"><span>Stop${o.be ? ' (BE)' : ''}</span><b class="down">${esc(fmt.price(o.stop))}</b></div>
        <div class="o-stat"><span>Target</span><b class="up">${esc(fmt.price(o.target))}</b></div><div class="o-stat"><span>Open P&amp;L</span><b class="${pnl > 0 ? 'up' : pnl < 0 ? 'down' : ''}">${pnl == null ? '—' : esc(money(pnl, true))}</b></div></div>
        <p class="o-note">Open P&amp;L is NinjaTrader's open number${nt && nt.t ? ' at ' + esc(D.hmET(nt.t, n)) : ''}: not money until the trade closes.${price ? ' PC price ' + esc(fmt.price(price.px)) + ' at ' + esc(D.hmET(price.t, n)) + '.' : ''}</p></div>`;
    }).join('');
    return;
  }
  const lit = bt.bots[0], wait = lit && lit.state ? lit.state.charAt(0).toLowerCase() + lit.state.slice(1) : '';
  const ntLine = bt.ntN ? `NinjaTrader: ${bt.ntFlat ? `all ${bt.ntN} accounts flat` : 'positions not all reported'} at ${esc(D.hmET(bt.ntT, n))}` : `PC report ${esc(D.hmET(bt.pc.t, n))}: no open trade`;
  el.innerHTML = `<div class="t-flat"><span class="ring" aria-hidden="true"></span><div><b>Flat</b><p>${wait ? 'Waiting for ' + esc(wait.replace(/^waiting for\s*/i, '')) : 'No open trade.'}</p><p class="src">${ntLine}.</p></div></div>`;
}
function renderRisk() {
  const d = S.data, el = $('risk');
  if (!d) return;
  const A = D.accounts(d.home, d.lite, d.money, now());
  if (!A.some((a) => a.has)) { el.innerHTML = '<div class="o-row"><div class="t">waiting for data: no account numbers from the PC yet</div></div>'; return; }
  el.innerHTML = A.map((a) => {
    const h = D.health(a), pct = a.roomFrac != null ? Math.round(a.roomFrac * 100) : null;
    const meta = !a.has ? 'waiting for data' : `${a.stage === 'funded' ? 'Funded' : 'Eval'} · ${a.roomSrc === 'estimate' ? 'ESTIMATE' : a.roomSrc === 'pc' ? 'PC' : 'room: waiting for data'}${a.t ? ' · ' + D.ageShort(now() - a.t) + (now() - a.t >= 90 ? ' ago' : '') : ''}`;
    return `<a class="o-row t-risk-row" href="capital.html#${esc(a.key)}"><div class="t"><div>${esc(a.name)}</div><small>${esc(meta)}</small>
      <div class="t-meter ${h.k}" aria-hidden="true"><i style="width:${pct == null ? 0 : pct}%"></i></div></div>
      <div class="r"><b class="${a.room == null ? 'dim' : ''}">${a.room == null ? '—' : (a.roomSrc === 'estimate' ? '≈' : '') + esc(money(a.room))}</b><small>of ${esc(money(a.mll))} max loss</small></div></a>`;
  }).join('');
}
function renderThink() {
  const d = S.data, el = $('think');
  if (!d) return;
  const T = D.thoughts(d.home, d.lite, d.brief, now());
  const bt = D.bots(d.home, d.lite, chartModel(), now());
  const rows = [];
  for (const b of bt.bots) if (b.waiting) rows.push({ who: b.name, at: bt.pc.t ? D.hmET(bt.pc.t, now()) : '', text: b.waiting + (b.cut ? '' : ''), src: `${b.name}'s board card in the PC report${b.cut ? ' (cut short by the post)' : ''}` });
  for (const t of T) rows.push(t);
  if (!rows.length) { el.innerHTML = '<div class="o-row"><div class="t">waiting for data: no bot thoughts in the PC report yet</div></div>'; return; }
  el.innerHTML = rows.map((r) => `<div class="o-row"><div class="who">${esc(r.who)}<small>${esc(String(r.at || '').replace(' ET', ''))}</small></div><div class="txt">${esc(r.text)}<small>${esc(r.src)}</small>${r.warn ? `<small class="warn">${esc(r.warn)}</small>` : ''}</div></div>`).join('');
}
function renderSources() {
  const d = S.data, el = $('srcs');
  if (!d) { el.textContent = 'loading'; return; }
  const n = now(), L = d.lite || {}, rows = [];
  const add = (label, t, sla) => { rows.push(`<div><span>${esc(label)}</span><span class="o-fresh" data-t="${t == null ? '' : t}" data-sla="${sla}"></span></div>`); };
  add("PC status report (bots, price, accounts)", typeof L.t === 'number' ? L.t : null, 20 * 60);
  add("NinjaTrader rows (positions, cash)", L.nt && typeof L.nt.t === 'number' ? L.nt.t : null, 20 * 60);
  add(d.bars ? `Chart bars (${d.bars.src === 'pc' ? "PC's NinjaTrader" : 'site file'})` : 'Chart bars', d.bars ? d.bars.t : null, 80 * 60);
  const built = d.home && d.home.built ? Date.parse(d.home.built) / 1000 : null;
  add('Cloud copy (home.json)', Number.isFinite(built) ? built : null, 36 * 3600);
  const bb = d.brief && d.brief.built_at ? Date.parse(d.brief.built_at) / 1000 : null;
  add('Cloud brief (nq/brief.json)', Number.isFinite(bb) ? bb : null, 36 * 3600);
  el.innerHTML = rows.join('') + '<div class="note"><span class="dim">Session times are CME Globex in New York time; exchange holidays are not shown here.</span></div>';
  el.querySelectorAll('.o-fresh').forEach((x) => fresh(x, x.dataset.t ? +x.dataset.t : null, +x.dataset.sla));
  void n;
}

function renderAll(resetView) {
  try { renderQuote(); } catch (e) { /* keep the rest */ }
  try { renderHud(); } catch (e) { /* */ }
  try { renderSession(); } catch (e) { /* */ }
  try { renderTf(); renderChart(resetView); } catch (e) { /* */ }
  try { renderBots(); } catch (e) { /* */ }
  try { renderPos(); } catch (e) { /* */ }
  try { renderRisk(); } catch (e) { /* */ }
  try { renderThink(); } catch (e) { /* */ }
  try { renderSources(); } catch (e) { /* */ }
}
async function refresh(first) {
  if (S.busy) return; S.busy = true;
  try {
    const d = await D.load({ bars: true, brief: true });
    S.data = d; S.at = Date.now(); modelCache = null;
    renderAll(first);
  } finally { S.busy = false; }
}
// ------------------------------------------------------------------------------------------------ the optional 3D ribbon (§38)
// Off by default, never remembered; offered only on OlyPerf tier 'full' in Immersive; the module loads only when turned on.
// The same bars as the flat chart's current view. Any failure (no WebGL, a lost context, the tier dropping) -> back to the 2D chart.
const R3 = { on: false, r: null, tier: 'full', failed: '' };
function tierOK() { return R3.tier === 'full' && !R3.failed; }
function render3dButton() {
  const b = $('b3d'); b.hidden = !tierOK();
  b.setAttribute('aria-pressed', String(R3.on)); b.setAttribute('aria-label', R3.on ? 'Back to the flat chart' : 'Show the bars in 3D');
}
function feed3d() {
  const d = S.data; if (!R3.r || !d || !d.bars || !d.bars.bars.length) return;
  const tf = TFS.find((x) => x.k === S.tf) || TFS[0], base = d.bars;
  const bars = tf.s > base.tf ? D.aggregate(base.bars, base.tf, tf.s) : base.bars;
  const st = S.chart && S.chart.state ? S.chart.state() : null;
  const from = st ? Math.max(0, Math.floor(st.from)) : Math.max(0, bars.length - 60), n = st ? Math.ceil(st.n) : 60;
  const win = bars.slice(from, Math.min(bars.length, from + n));
  R3.r.set({ bars: win });
  const n2 = now(), a = win[0], z = win[win.length - 1];
  const hi = Math.max(...win.map((b) => b[2])), lo = Math.min(...win.map((b) => b[3]));
  $('cap3d').innerHTML = win.length ? `<b>3D</b> · ${esc(tf.label)} · ${win.length} bars ${esc(D.hmET(a[0], n2))}–${esc(D.hmET(z[0] + tf.s, n2))} · high ${esc(fmt.price(hi))} · low ${esc(fmt.price(lo))}<br><span>The same bars as the flat chart, for the look: read exact prices on the flat chart. Drag sideways to turn · double-tap resets.</span>` : 'No bars to draw.';
}
function off3d(why) {
  R3.on = false; $('w3d').hidden = true; document.querySelector('.t-chart').classList.remove('is3d');
  if (R3.r) { try { R3.r.destroy(); } catch (e) { /* gone */ } R3.r = null; }
  if (why) { R3.failed = why; $('chartNote').innerHTML = `3D is off: ${esc(why)}. The flat chart shows the same bars.`; }
  render3dButton();
}
async function on3d() {
  let mod = null;
  try { mod = await import('./ribbon3d.js'); } catch (e) { mod = null; }
  const cv = $('cv3d');
  $('w3d').hidden = false; document.querySelector('.t-chart').classList.add('is3d');
  const r = mod && mod.ribbon ? mod.ribbon(cv, { onLost: () => off3d('the phone took the 3D graphics back') }) : null;
  if (!r) { off3d('this phone did not give the page 3D graphics'); return; }
  R3.r = r; R3.on = true; render3dButton(); feed3d();
}
$('b3d').onclick = () => { if (R3.on) off3d(''); else on3d(); };
try { if (window.OlyPerf && window.OlyPerf.on) window.OlyPerf.on((t) => { R3.tier = t; if (t !== 'full' && R3.on) off3d('the phone moved to the lighter effects'); render3dButton(); }, true); else render3dButton(); } catch (e) { render3dButton(); }

renderSession(); renderHud(); renderTf(); renderChart(false);
refresh(true);
setInterval(() => { if (!document.hidden) { renderSession(); renderHud(); renderQuote(); renderSources(); } }, 30000);
setInterval(() => { if (!document.hidden) refresh(false); }, 180e3);
document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - S.at > 120e3) refresh(false); });
$('reset').onclick = () => { if (S.chart) S.chart.reset(); if (R3.on && R3.r) { feed3d(); R3.r.reset(); } };
$('reset').innerHTML = '<span>Reset</span>';
// the quote's own dossier: where each number comes from
$('quote').addEventListener('click', () => {
  const d = S.data; if (!d) return;
  const { q, last, lastEnd, bars } = quoteOf(d), n = now();
  sheet({ title: 'NQ price · sources', html: `<dl class="o-kv">
    <dt>PC quote</dt><dd>${q ? esc(fmt.price(q.px)) : '—'}</dd><dt>Quote time</dt><dd>${q ? esc(D.hmET(q.t, n)) + ' · ' + esc(ago(q.t)) : 'none'}</dd>
    <dt>Last bar close</dt><dd>${last ? esc(fmt.price(last[4])) : '—'}</dd><dt>Last bar</dt><dd>${last ? esc(D.hmET(last[0], n)) + '–' + esc(D.hmET(lastEnd, n)) : 'none'}</dd>
    <dt>Bars from</dt><dd>${bars ? esc(bars.srcText) : '—'}</dd><dt>Contract</dt><dd>${bars && bars.sym ? esc(bars.sym) : '—'}</dd></dl>
    <p class="o-note">A quote's time is when the PC read the price; a bar's time is when that 5-minute candle opened and closed. The chart never draws a line between the last bar and a newer quote.</p>` });
});
