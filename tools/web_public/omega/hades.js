// HADES · the arena · stress lab (night-omega-trade2 2026-12-08; directive §22, §26, §27).
// Do the two live bots survive bad conditions? Everything is read from omega/data/nemesis.json (research/atomic/nemesis.py,
// write-up research/atomic/ROUND2.md). Backtest research at the backtest's own size: never money, never a live setting.
// Immersive = the particle mountain behind glass, one period of clean bars at a time; Terminal = every period in one heat table.
import { boot, fresh, esc, sheet, getJSON, tsec } from './kit.js';
import * as H from './hadesdata.js';

boot({ art: 'sq-terrain', nav: 'trading', glows: [[52, 26, 240, 'c'], [24, 62, 170, 'v', 2], [80, 58, 150, 'c', 4]], motes: 'blue', back: 'titan.html', backLabel: 'Titan' });

const $ = (id) => document.getElementById(id);
const S = { d: null, per: '2026H2', missN: null };
try { const p = localStorage.getItem('omega.hades.per'); if (H.PERIODS.some((x) => x.k === p)) S.per = p; } catch (e) { /* private mode */ }
const SLA = 14 * 86400;   // research: rebuilt by hand; two weeks is still current

function sizeText(d) {
  const bots = (d && Array.isArray(d.bots) ? d.bots : []).map((b) => String(b.bot || ''));
  const own = d && (d.size || d.size_note);
  if (own) return `$ at the backtest size: ${esc(own)}.`;
  return `${bots.map((b) => `<b>${esc(b)}</b> at ${esc(H.SIZE_NOTE[b] || 'its own backtest size')}`).join('; ')} (research/atomic/ROUND2.md). Not your eval size: read the $ as proportions.`;
}

// ---------------------------------------------------------------------------------------------------------------- the lead
function renderHeads() {
  const el = $('heads'), d = S.d;
  if (!d || !Array.isArray(d.bots) || !d.bots.length) { el.innerHTML = `<div class="o-glass o-empty">waiting for data: omega/data/nemesis.json did not answer</div>`; return; }
  el.innerHTML = d.bots.map((b) => {
    const f = H.facts(b), k = String(b.bot);
    const [who, ...rest] = f.head.split(': ');
    return `<a class="h-head o-glass" href="#bot-${esc(k)}"><span class="h-head-k">${esc(who)}</span><span class="h-head-t">${esc(rest.join(': '))}</span></a>`;
  }).join('');
}

function renderPer() {
  $('per').innerHTML = H.PERIODS.map((p) => `<button type="button" role="tab" data-p="${p.k}" aria-selected="${p.k === S.per}"><b>${esc(p.short)}</b><small>${esc(p.k === '2021-25' ? 'reference' : p.k === '2026H2' ? 'check half' : 'pick half')}</small></button>`).join('');
  $('per').querySelectorAll('button').forEach((b) => { b.onclick = () => { S.per = b.dataset.p; try { localStorage.setItem('omega.hades.per', S.per); } catch (e) { /* */ } renderPer(); renderBots(); }; });
}

// ---------------------------------------------------------------------------------------------------------------- the bars (Immersive)
function bars(rs, per) {
  const vals = [];
  rs.forEach((r) => { const x = r.v[per]; if (!x) return; if (r.kind === 'one') vals.push(x.net); else { ['p5', 'p50', 'p95'].forEach((q) => x[q] && vals.push(x[q].net)); if (x.live != null) vals.push(x.live); } });
  const v = vals.filter((x) => typeof x === 'number');
  if (!v.length) return '<p class="o-note">This period is not in the file.</p>';
  const lo = Math.min(0, ...v), hi = Math.max(0, ...v), span = hi - lo || 1, X = (x) => ((x - lo) / span) * 100, z = X(0);
  return `<div class="h-bars" style="--z:${z.toFixed(2)}%">${rs.map((r) => {
    const x = r.v[per]; if (!x) return '';
    const t = H.tone(rs, r, per);
    if (r.kind === 'one') {
      const a = Math.min(X(0), X(x.net)), w = Math.abs(X(x.net) - X(0));
      return `<div class="h-bar ${t}"><div class="h-bl"><span>${esc(r.label)}</span><b class="o-num">${esc(H.usd(x.net))}</b></div>
        <div class="h-track"><i class="fill" style="left:${a.toFixed(2)}%;width:${Math.max(0.6, w).toFixed(2)}%"></i></div>
        ${/base/.test(r.key) ? `<div class="h-meta">PF ${x.pf != null ? x.pf.toFixed(2) : '—'} · drawdown ${esc(H.usd(x.dd))} · ${esc(H.usd(x.pm))}/month · ${x.tw != null ? x.tw.toFixed(1) : '—'} trades/wk</div>` : ''}</div>`;
    }
    const p5 = x.p5 && x.p5.net, p50 = x.p50 && x.p50.net, p95 = x.p95 && x.p95.net;
    const a = X(Math.min(p5, p95)), w = Math.abs(X(p95) - X(p5));
    const live = r.kind === 'cloud' && x.live != null ? `<i class="live" style="left:${X(x.live).toFixed(2)}%" title="live setting"></i>` : '';
    const meta = r.kind === 'cloud'
      ? `${H.pct(x.share)} made money · live setting ${esc(H.usd(x.live))} (beats ${x.livePct != null ? Math.round(x.livePct * 10) / 10 + '%' : '—'})`
      : `${S.missN || 'the'} random runs · worst 5% ${esc(H.usd(p5))} · best 5% ${esc(H.usd(p95))}`;
    return `<div class="h-bar band ${t}"><div class="h-bl"><span>${esc(r.label)}</span><b class="o-num">${esc(H.usd(p50))}<small> median</small></b></div>
      <div class="h-track"><i class="band" style="left:${a.toFixed(2)}%;width:${Math.max(0.6, w).toFixed(2)}%"></i><i class="dot" style="left:${X(p50).toFixed(2)}%"></i>${live}</div>
      <div class="h-meta">${meta}</div></div>`;
  }).join('')}<div class="h-axis"><span class="o-num">${esc(H.usdK(lo))}</span>${z > 9 && z < 91 ? `<span class="o-num zero" style="left:${z.toFixed(2)}%">$0</span>` : ''}<span class="o-num r">${esc(H.usdK(hi))}</span></div></div>`;
}

// ---------------------------------------------------------------------------------------------------------------- the heat table (Terminal)
function table(rs) {
  const cell = (r, p) => {
    const x = r.v[p.k]; if (!x) return '<td class="n none">—</td>';
    const t = H.tone(rs, r, p.k);
    if (r.kind === 'one') return `<td class="n ${t}"><b>${esc(H.usd(x.net))}</b><small>PF ${x.pf != null ? x.pf.toFixed(2) : '—'}</small></td>`;
    const s = r.kind === 'cloud' ? `${H.pct(x.share)} win` : `${esc(H.usdK(x.p5 && x.p5.net))}–${esc(H.usdK(x.p95 && x.p95.net))}`;
    return `<td class="n ${t}"><b>${esc(H.usd(x.p50 && x.p50.net))}</b><small>${s}</small></td>`;
  };
  return `<div class="h-tw"><table class="h-tab"><thead><tr><th>Scenario</th>${H.PERIODS.map((p) => `<th class="n">${esc(p.short)}</th>`).join('')}</tr></thead>
    <tbody>${rs.map((r) => `<tr><th scope="row">${esc(r.label)}${r.kind !== 'one' ? `<small>${r.kind === 'cloud' ? 'median · share that made money' : 'median · 5–95%'}</small>` : ''}</th>${H.PERIODS.map((p) => cell(r, p)).join('')}</tr>`).join('')}</tbody></table></div>`;
}

// ---------------------------------------------------------------------------------------------------------------- overfitting
function gauge(x) {
  const v = typeof x.v === 'number' ? Math.max(0, Math.min(1, x.v)) : null;
  return `<div class="h-g"><div class="h-gl"><span>${esc(x.k)}</span><b class="o-num">${v == null ? '—' : x.v >= 0.99 && x.v < 1 ? x.v.toFixed(3) : x.v.toFixed(2)}</b></div>
    <div class="h-gt"><i class="mid"></i>${v == null ? '' : `<i class="v" style="left:${(v * 100).toFixed(1)}%"></i>`}</div><small>${esc(x.say)}</small></div>`;
}
function overfitHtml(b) {
  const o = H.overfit(b);
  return `<div class="h-of">
    <div><h4>PBO <small>chance the best-looking setting fails on new data · lower is better, above 0.50 = more likely luck</small></h4>${o.pbo.map(gauge).join('')}</div>
    <div><h4>Deflated Sharpe <small>chance the edge is real after counting every setting tried · near 1 = real, below 0.50 = doubtful</small></h4>${o.dsr.map(gauge).join('')}</div></div>`;
}

function renderBots() {
  const el = $('bots'), d = S.d;
  if (!d || !Array.isArray(d.bots)) { el.innerHTML = ''; return; }
  el.innerHTML = d.bots.map((b) => {
    const k = String(b.bot), info = H.BOT_INFO[k] || { title: k, who: '' }, f = H.facts(b), rs = H.rows(b);
    return `<article class="h-bot o-glass" id="bot-${esc(k)}">
      <header><div><h3>${esc(info.title)}</h3><small>${esc(info.who)}</small></div><span class="h-tag ${/fragile/i.test(H.firstSentence(b.verdict)) ? 'warn' : 'ok'}">${/fragile/i.test(H.firstSentence(b.verdict)) ? 'robust, with weak spots' : 'robust'}</span></header>
      <p class="h-verdict">${esc(H.firstSentence(b.verdict))}</p>
      <ul class="h-facts o-term">${f.lines.map((l) => `<li>${esc(l)}</li>`).join('')}</ul>
      <div class="o-imm"><h4 class="h-sub">Net $ in ${esc((H.PERIODS.find((p) => p.k === S.per) || {}).name || S.per)} <small>bar = one run · band = 5–95% of random runs · dot = median${rs.some((r) => r.kind === 'cloud') ? ' · ◆ = live setting' : ''}</small></h4>${bars(rs, S.per)}</div>
      <div class="o-term"><h4 class="h-sub">Net $ by period <small>shade = vs the base: same, cut by over 25%, or below $0</small></h4>${table(rs)}</div>
      <h4 class="h-sub">Is it overfit?</h4>${overfitHtml(b)}
      <button type="button" class="o-btn h-more" data-bot="${esc(k)}">The numbers, verdict, plateau and every setting ›</button>
    </article>`;
  }).join('');
  el.querySelectorAll('.h-more').forEach((btn) => { btn.onclick = () => openBot(btn.dataset.bot); });
}

function openBot(k) {
  const b = (S.d && S.d.bots || []).find((x) => String(x.bot) === k); if (!b) return;
  const nb = (Array.isArray(b.neighbourhood) ? b.neighbourhood : []).filter((x) => x && typeof x === 'object');
  const live = nb.find((x) => /^(live|replica base)$/.test(String(x.variant)));
  const sorted = nb.slice().sort((a, c) => (a['2026H2'] ?? -1e12) - (c['2026H2'] ?? -1e12));
  const c = b.cloud || {};
  const f = H.facts(b);
  sheet({ title: `${k}: the full picture`, html: `
    <h3 class="h-ds-h">In plain numbers</h3><ul class="h-facts">${f.lines.map((l) => `<li>${esc(l)}</li>`).join('')}</ul>
    <h3 class="h-ds-h">Verdict</h3><p class="h-ds-p">${esc(b.verdict || 'not in the file')}</p>
    <h3 class="h-ds-h">Plateau (the settings around the live one)</h3><p class="h-ds-p">${esc(b.plateau || 'not in the file')}</p>
    <h3 class="h-ds-h">${esc(String(H.cloudN(b) || ''))} random joint changes</h3>
    <div class="h-tw"><table class="h-tab sm"><thead><tr><th></th>${H.PERIODS.map((p) => `<th class="n">${esc(p.short)}</th>`).join('')}</tr></thead><tbody>
      ${[['Made money', (x) => H.pct(x.share_profitable)], ['Worst 5%', (x) => H.usd(x.p5)], ['Median', (x) => H.usd(x.p50)], ['Best 5%', (x) => H.usd(x.p95)], ['Live setting', (x) => H.usd(x.live)], ['Live beats', (x) => (typeof x.live_pct === 'number' ? Math.round(x.live_pct * 10) / 10 + '%' : '—')]]
        .map(([n, fn]) => `<tr><th scope="row">${n}</th>${H.PERIODS.map((p) => `<td class="n">${c[p.k] ? esc(fn(c[p.k])) : '—'}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
    <h3 class="h-ds-h">Every setting tried one at a time <small>(${nb.length}, weakest Jul-Dec first)</small></h3>
    <div class="h-tw"><table class="h-tab sm"><thead><tr><th>Setting</th>${H.PERIODS.map((p) => `<th class="n">${esc(p.short)}</th>`).join('')}</tr></thead><tbody>
      ${sorted.map((x) => `<tr class="${x === live ? 'live' : ''}"><th scope="row">${esc(x.variant)}${x === live ? ' <i class="o-badge gold">live</i>' : ''}</th>${H.PERIODS.map((p) => `<td class="n${typeof x[p.k] === 'number' && x[p.k] < 0 ? ' neg' : ''}">${esc(H.usd(x[p.k]))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
    <p class="h-ds-p dim">Backtest research at the backtest's size, not money. Source: omega/data/nemesis.json · research/atomic/ROUND2.md.</p>` });
}

// ---------------------------------------------------------------------------------------------------------------- regimes + oracle + source
function renderReg() {
  const el = $('reg'), d = S.d;
  const R = d ? H.regimes(d) : null;
  if (!R || !R.n) { el.innerHTML = '<p class="o-note">waiting for data: no regime results in the file</p>'; return; }
  const sgn = (v) => (v == null ? '—' : (v > 0 ? '+' : '') + H.usd(v));
  const rng = (r) => (r ? `${Math.round(r[0] * 100)}-${Math.round(r[1] * 100)}%` : '—');
  el.innerHTML = `<p class="h-lead">${esc(R.head)}</p>
    <p class="o-note">Does a market type change the results? Each line: how much more (+) or less (−) a trade made inside the regime than outside it. q = chance it is noise after testing many ideas; VALIDATED needs a small q in every period.</p>
    <div class="h-tw"><table class="h-tab sm h-rgt"><thead><tr><th>$ a trade, in vs out</th>${H.PERIODS.map((p) => `<th class="n">${esc(p.short)}</th>`).join('')}</tr></thead><tbody>
      ${R.rows.map((r) => `<tr><th scope="row"><b>${esc(r.bot)}</b> ${esc(r.what)}<small>${esc(r.verdict.toLowerCase())}</small></th>${r.v.map((x) => `<td class="n ${x.d == null ? '' : x.d < 0 ? 'neg' : 'pos'}">${esc(sgn(x.d))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
    <button type="button" class="o-btn h-more" id="regMore">Trade counts and q for each test ›</button>
    <p class="o-note">How steady the labels are: the volatility third keeps the same label next day on ${esc(rng(R.stay.vol))} of days; the ${R.stay.states || 2}-state HMM on ${esc(rng(R.stay.hmm))}.</p>`;
  $('regMore').onclick = () => sheet({ title: 'Every regime test', html: `<p class="h-ds-p dim" style="margin-top:0">Per period: $ a trade more (+) or less (−) inside the regime than outside, the trade counts inside / outside, and q (the chance it is noise after testing many ideas). "Too few" = not enough trades to test.</p>
    ${R.rows.map((r) => `<h3 class="h-ds-h">${esc(r.bot)} · ${esc(r.what)} <small>${esc(r.verdict.toLowerCase())}</small></h3><div class="h-rg-v">${r.v.map((x) => `<div><small>${esc(x.p.short)}</small><b class="o-num ${x.d == null ? '' : x.d < 0 ? 'neg' : 'pos'}">${esc(sgn(x.d))}</b><small>${x.nIn != null ? `${x.nIn} in · ${x.nOut} out` : ''}</small><small>${x.q == null ? 'too few to test' : 'q ' + x.q.toFixed(2)}</small></div>`).join('')}</div>`).join('')}` });
}

function renderOra() {
  const el = $('ora'), d = S.d, o = d ? H.oracle(d) : null;
  if (!o) { el.innerHTML = '<p class="o-note">waiting for data: no forecast result in the file</p>'; return; }
  el.innerHTML = `<p class="h-lead ${o.usable ? '' : 'no'}">${esc(o.head)}</p>
    <p class="o-note">The question: will a setup reach its target before its stop? The plain base rate is ${o.base != null ? Math.round(o.base * 1000) / 10 + '%' : '—'}. The model kept one feature (${esc(o.features.join(', ') || 'none')}), fitted on 2026 Jan-Jun.</p>
    <div class="h-tw"><table class="h-tab sm"><thead><tr><th></th>${o.per.map((x) => `<th class="n">${esc(x.p.short)}</th>`).join('')}</tr></thead><tbody>
      <tr><th scope="row">Setups</th>${o.per.map((x) => `<td class="n">${x.n == null ? '—' : x.n}</td>`).join('')}</tr>
      <tr><th scope="row">Skill vs the base rate<small>Brier; above 0 = better</small></th>${o.per.map((x) => `<td class="n ${x.skill != null && x.skill < 0 ? 'neg' : ''}">${x.skill == null ? '—' : (x.skill > 0 ? '+' : '') + (x.skill * 100).toFixed(1) + '%'}</td>`).join('')}</tr>
      <tr><th scope="row">Log loss, model / base<small>lower is better</small></th>${o.per.map((x) => `<td class="n ${x.llm != null && x.llb != null && x.llm > x.llb ? 'neg' : ''}">${x.llm == null ? '—' : x.llm.toFixed(3) + ' / ' + x.llb.toFixed(3)}</td>`).join('')}</tr>
    </tbody></table></div>`;
}

function renderSrc() {
  const el = $('src'), d = S.d;
  if (!d) { el.innerHTML = '<p class="o-note">waiting for data: omega/data/nemesis.json did not answer</p>'; return; }
  el.innerHTML = `<div class="h-srow"><span>omega/data/nemesis.json</span><span id="srcAge"></span></div>
    <p class="o-note">${esc(d.rule || '')}</p>
    <p class="o-note">Write-up: research/atomic/ROUND2.md (NEMESIS stress tests, MORPHEUS regimes, ORACLE forecast). Nothing here changes a live bot.</p>`;
  fresh($('srcAge'), d.built, SLA, 'built');
}

function render() {
  const d = S.d;
  $('sizeNote').innerHTML = d ? sizeText(d) : 'waiting for data: omega/data/nemesis.json did not answer';
  if (d) fresh($('built'), d.built, SLA, 'built'); else $('built').textContent = '';
  renderHeads(); renderPer(); renderBots(); renderReg(); renderOra(); renderSrc();
  const t = d ? tsec(d.built) : null;
  if (t != null) fresh($('regAge'), t, SLA, '');
}

(async () => {
  render();
  const d = await getJSON('omega/data/nemesis.json');
  S.d = d && Array.isArray(d.bots) ? d : null;
  const m = S.d && /(\d+) seeded random drops/.exec(String(S.d.rule || '')); S.missN = m ? +m[1] : null;
  render();
  if (location.hash && /^#bot-/.test(location.hash)) { const t = document.getElementById(location.hash.slice(1)); if (t) t.scrollIntoView(); }
})();
