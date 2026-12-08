// MIDAS, the private vault (Omega, helper VAULT, 2026-12-08; directive §31 §45). Read only.
// Sources: money/truth.json (tools/money/truth_build.py; the same file + rules as olympus/moneytruth.js and business/truth.html):
//   I realized (paid to you) · II spent (confirmed; drafts listed apart as "waiting for your OK") · III net (the file's own net.usd,
//   never recomputed) · IV open (sim / eval profit: NOT money) · V projections (ESTIMATE). Never summed across.
// home.json hub.biz.payouts: the published first-payout rule per plan (buffer, minimum request, need_min) for the funded accounts.
// The Rapid EOD 50K #3 slot was not bought (owner 12-07 21:50 ET): never shown.
import { boot, getJSON, fmt, fresh, esc, tsec } from './kit.js';
import { etTime, evidence, waiting, hiddenSlot, onTap, clean, cents, WAIT } from './vlib.js';

const $ = (s) => document.querySelector(s);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const ok = (b) => !!(b && b.state === 'ok');
const base = (p) => String(p || '').split(/[/\\]/).pop();
const MONEY = 'money/truth.json';

boot({ art: 'bg-midas', nav: 'more', back: 'gateway.html', backLabel: 'More', motes: 'gold',
  glows: [[50, 9, 230, 'g'], [42, 43, 150, 'g', 2], [5, 42, 120, 'v', 1], [95, 42, 120, 'v', 3.5]] });

// ------------------------------------------------------------------ the HUD label glued to the vault opening (Immersive only)
const ART_W = 860, ART_H = 1859, OPENING = [363, 600], DOOR_BOTTOM = 948;
function artScale() { const W = innerWidth, H = innerHeight; return { s: Math.max(W / ART_W, (H * 1.18) / ART_H), W }; }
let hud = null;
function placeHud() {
  const { s, W } = artScale();
  const sp = $('.mv-door');
  if (sp) { const top = sp.getBoundingClientRect().top + scrollY; sp.style.height = Math.max(110, Math.round(DOOR_BOTTOM * s - top - 26)) + 'px'; }
  if (!hud) return;
  const x = (W - ART_W * s) / 2 + OPENING[0] * s, y = OPENING[1] * s;
  hud.style.left = Math.max(70, Math.min(W - 70, x)) + 'px'; hud.style.top = y + 'px';
}
function mountHud(text) {
  if (!hud) {
    const layer = document.createElement('div'); layer.className = 'mv-hud o-imm'; layer.setAttribute('aria-hidden', 'true');
    hud = document.createElement('div'); hud.className = 'o-label mv-hudl'; layer.appendChild(hud);
    const sc = document.querySelector('.o-scene'); (sc && sc.nextSibling ? document.body.insertBefore(layer, sc.nextSibling) : document.body.prepend(layer));
    let tick = false;
    addEventListener('scroll', () => { if (tick) return; tick = true; requestAnimationFrame(() => { tick = false; layer.style.transform = `translate3d(0,${-Math.min(260, scrollY * 0.28)}px,0)`; }); }, { passive: true });
  }
  hud.innerHTML = `<span>Paid to you</span><b>${esc(text)}</b>`;
  placeHud();
}
addEventListener('resize', placeHud);
placeHud();

// ------------------------------------------------------------------ render
function setVal(el, v, opt) {
  const o = opt || {};
  el.textContent = v == null ? WAIT : o.round ? fmt.usd(v, o.signed) : cents(v, o.signed);
  el.classList.toggle('v-waitv', v == null);
  el.classList.remove('up', 'down');
  if (v != null && o.tone) { if (v > 0) el.classList.add('up'); else if (v < 0) el.classList.add('down'); }
}

function render(T) {
  const have = !!(T && T.kind === 'olympus-money-truth');
  const fr = $('#fresh');
  if (!have) {
    fr.textContent = 'money file: ' + WAIT; fr.className = 'o-fresh';
    ['#netV', '#paid .mv-val', '#spent .mv-val'].forEach((s) => setVal($(s), null));
    $('#netEq').textContent = 'money/truth.json did not load (or is not built yet).';
    ['#open', '#est', '#ledger', '#payout'].forEach((s) => waiting($(s), 'money/truth.json did not load'));
    mountHud(WAIT);
    return;
  }
  const built = num(T.built) || tsec(T.asof), limH = num(T.stale_after_h) || 36;
  fresh(fr, built, (limH / 3) * 3600, 'Money file');
  const stale = built != null && Date.now() / 1000 - built > limH * 3600;
  if (stale) document.getElementById('app').setAttribute('data-stale', '1');

  const R = T.realized || {}, S = T.spent || {}, O = T.open || {}, N = T.net || {};
  const paid = ok(R) ? num(R.total) : null, spent = ok(S) ? num(S.confirmed_total) : null, net = ok(N) ? num(N.usd) : null;

  // III net (dominant): the file's net, never recomputed here
  setVal($('#netV'), net, { tone: true });
  $('#netEq').innerHTML = net == null ? esc('the file has no net yet') :
    `= paid to you <b class="o-num">${esc(cents(paid))}</b> − confirmed spent <b class="o-num">${esc(cents(spent))}</b>`;
  $('#netSrc').textContent = `${MONEY} · net · as of ${etTime(T.asof || built)}${stale ? ' · OLD' : ''}`;
  onTap($('#net'), () => evidence('Realized net cash', [
    ['Net (file)', net == null ? WAIT : cents(net)], ['Paid to you', cents(paid)], ['Spent, confirmed', cents(spent)],
    ['Rule', N.label], ['File', MONEY], ['Built', etTime(built)], ['Old after', limH + ' h'],
  ], 'Open sim profit and estimates are never part of the net. Drafts count only after you confirm them.'));
  mountHud(paid == null ? WAIT : cents(paid));

  // I paid to you
  const pv = $('#paid .mv-val'); setVal(pv, paid);
  if (paid) pv.classList.add('up');
  $('#paid .mv-what').textContent = ok(R) ? (R.n ? `${R.n} payout${R.n > 1 ? 's' : ''} reached your bank` : 'No payout has reached your bank yet') : WAIT;
  $('#paid .mv-src').textContent = `${base(R.source) || MONEY} · as of ${etTime(R.asof) || '?'}`;
  onTap($('#paid'), () => evidence('I · Paid to you', [
    ['Total', paid == null ? WAIT : cents(paid)], ['Payouts', ok(R) ? String(R.n || 0) : WAIT],
    ...(R.items || []).map((i) => [`${i.date || '?'} ${clean(i.firm || 'Payout')}`, cents(i.received) + (i.requested != null ? ` (asked ${cents(i.requested)})` : '')]),
    ['Source', R.source], ['As of', etTime(R.asof)], ['Via', MONEY],
  ], R.label));

  // II spent (confirmed) + drafts waiting for the owner's OK (never in the total)
  setVal($('#spent .mv-val'), spent);
  $('#spent .mv-what').textContent = ok(S) ? `${S.n || 0} confirmed purchase${S.n === 1 ? '' : 's'}` : WAIT;
  $('#spent .mv-src').textContent = `${base(S.source) || MONEY} · as of ${etTime(S.asof) || '?'}`;
  const drafts = (S.drafts || []).filter((d) => !hiddenSlot(d.what));
  const dHidden = (S.drafts || []).filter((d) => hiddenSlot(d.what)).reduce((a, d) => a + (num(d.usd) || 0), 0);
  const dTotal = num(S.draft_total) != null ? Math.round((S.draft_total - dHidden) * 100) / 100 : null;
  onTap($('#spent'), () => evidence('II · Spent', [
    ['Confirmed total', spent == null ? WAIT : cents(spent)],
    ...(S.items || []).map((i) => [`${i.date || '?'} ${clean(i.what)}`, cents(i.usd) + ' · confirmed']),
    ['Waiting for your OK', drafts.length ? `${drafts.length} · ${cents(dTotal)} (not in the total)` : 'none'],
    ['Source', S.source], ['Drafts file', S.draft_source], ['As of', etTime(S.asof)],
  ], S.note));
  const db = $('#drafts');
  if (drafts.length) {
    db.hidden = false;
    db.innerHTML = `<span class="mv-dk">Waiting for your OK</span><span class="mv-dv"><b class="o-num">${esc(cents(dTotal))}</b> · ${drafts.length} purchase${drafts.length > 1 ? 's' : ''}</span><small>Not in Spent until you confirm · tap to see them</small>`;
    db.onclick = () => evidence('Waiting for your OK', [
      ...drafts.map((d) => [`${d.date || 'date ?'} · ${clean(d.what)}`, `${cents(d.usd)} · ${clean(d.status || 'draft')}`]),
      ['Total waiting', cents(dTotal)], ['File', S.draft_source || S.source],
    ], 'These are drafts: they join Spent (and the net) only after you confirm them. Notes: ' + drafts.map((d) => clean(d.note || '')).filter(Boolean).join(' | '));
  }

  // IV open sim / eval profit: NOT money
  const items = (O.items || []).filter((i) => !hiddenSlot(i.name));
  const hidP = (O.items || []).filter((i) => hiddenSlot(i.name)).reduce((a, i) => a + (num(i.profit) || 0), 0);
  const oTot = ok(O) && num(O.total) != null ? Math.round(O.total - hidP) : null;
  fresh($('#openAge'), O.asof, 6 * 3600, 'PC');
  if (!ok(O) || !items.length) waiting($('#open'), 'the PC report has no account rows');
  else {
    $('#open').innerHTML = `<div class="mv-otot"><span>Open profit on sim / eval accounts <span class="o-badge red">not money</span></span><b class="o-num">${esc(fmt.usd(oTot, true))}</b><small>Not money until a payout reaches your bank. A lost account turns it into $0.</small></div>` +
      items.map((i, k) => `<div class="o-row mv-orow" data-k="${k}"><div class="t"><div>${esc(clean(i.name))}</div><small>${esc([i.plan, i.plan && String(i.plan).toLowerCase().includes(String(i.stage || '').toLowerCase()) ? '' : i.stage, 'balance ' + fmt.usd(i.balance)].filter(Boolean).map(clean).join(' · '))}</small></div><b class="o-num vio">${esc(fmt.usd(i.profit, true))}</b></div>`).join('') +
      `<div class="mv-osrc">${esc(clean(O.source || ''))} · as of ${esc(etTime(O.asof))}</div>`;
    $('#open').querySelectorAll('.mv-orow').forEach((r) => onTap(r, () => {
      const i = items[+r.dataset.k];
      evidence(clean(i.name), [['Plan', clean(i.plan || '?')], ['Stage', i.stage], ['Start', fmt.usd(i.start)], ['Balance', fmt.usd(i.balance)],
        ['Open profit (sim)', fmt.usd(i.profit, true)], ['As of', etTime(i.asof)], ['Source', clean(O.source)], ['Via', MONEY]], O.note);
    }));
  }
  return { items, built };
}

// the road to a payout: funded accounts only, the published rule from home.json hub.biz.payouts
function renderPayout(T, H, items) {
  const box = $('#payout');
  if (!T) { waiting(box, 'money/truth.json did not load'); return; }
  const funded = (items || []).filter((i) => /funded/i.test(String(i.stage || '')));
  if (!funded.length) { box.innerHTML = '<div class="o-empty">No funded account in the money file yet: payouts start once an eval is funded.</div>'; return; }
  const P = H && H.hub && H.hub.biz && H.hub.biz.payouts, rows = P && Array.isArray(P.rows) ? P.rows : null;
  const hb = H && H.built;
  box.innerHTML = funded.map((a, k) => {
    const rule = rows && rows.find((r) => num(r.size) === num(a.start));
    const head = `<div class="mv-pn"><b>${esc(clean(a.name))}</b><small>${esc(clean(a.plan || ''))}</small></div>`;
    if (!rule || num(rule.need_min) == null) return `<div class="mv-pay">${head}<div class="o-empty v-wait">${esc(WAIT)}<small>the first-payout rule for this plan is not published (home.json hub.biz.payouts)</small></div></div>`;
    const p = num(a.profit), need = num(rule.need_min), ru = rule.rules || {}, tx = ru.text || {};
    const frac = p == null ? 0 : Math.max(0, Math.min(1, p / need)), togo = p == null ? null : Math.max(0, need - p);
    return `<div class="mv-pay" data-k="${k}">${head}
      <div class="mv-bar" role="img" aria-label="${esc(`Profit ${fmt.usd(p)} of ${fmt.usd(need)} needed for the first request`)}"><i style="width:${(frac * 100).toFixed(1)}%"></i></div>
      <div class="mv-pl"><span><b class="o-num">${esc(fmt.usd(p))}</b> of <b class="o-num">${esc(fmt.usd(need))}</b> for the first request</span>
      <span class="${togo === 0 ? 'up' : 'gold'}">${togo == null ? esc(WAIT) : togo === 0 ? 'rule met · check MFFU' : esc(fmt.usd(togo)) + ' to go'}</span></div>
      <small class="mv-psrc">${esc(`Rule: buffer ${fmt.usd(ru.buffer)} + minimum ${fmt.usd(ru.pay_min)} · home.json hub.biz.payouts (${rule.plan || ''}) · built ${etTime(hb) || '?'}`)}</small></div>`;
  }).join('') + '<p class="o-note">Only the profit line is checked here; tap for the full rule.</p>';
  box.querySelectorAll('.mv-pay[data-k]').forEach((el) => onTap(el, () => {
    const a = funded[+el.dataset.k], rule = rows.find((r) => num(r.size) === num(a.start)), ru = rule.rules || {}, tx = ru.text || {};
    evidence('Road to a payout · ' + clean(a.name), [
      ['Open profit (sim)', fmt.usd(a.profit, true) + ' · ' + etTime(a.asof)], ['First request at', fmt.usd(rule.need_min) + ' profit'],
      ['Your habit: ask at', rule.need_habit != null ? fmt.usd(rule.need_habit) + ' profit' : ''], ['Buffer', tx.buffer || fmt.usd(ru.buffer)],
      ['Request size', tx.min_max], ['Your share', tx.split], ['Cycle', tx.frequency], ['Consistency', tx.consistency], ['Count', tx.count],
      ['Rule source', 'home.json hub.biz.payouts · ' + (rule.plan || '')], ['Rule built', etTime(hb)], ['Profit source', MONEY + ' open'],
    ], 'The cycle, consistency and waiting-day rules are not checked here. ' + (P.how || ''));
  }));
}

function renderEst(T) {
  const box = $('#est');
  if (!T) { waiting(box, 'money/truth.json did not load'); return; }
  const P = Array.isArray(T.projections) ? T.projections : [];
  if (!P.length) { box.innerHTML = '<div class="o-empty">No estimate in the money file.</div>'; return; }
  box.innerHTML = P.map((p, k) => {
    const rg = p.range || {}, span = rg.bad_market != null || rg.good_market != null ? `bad market ${fmt.usd(rg.bad_market)} · good ${fmt.usd(rg.good_market)}` : '';
    return `<div class="o-row mv-erow" data-k="${k}"><div class="t"><div>${esc(clean(String(p.label || '').replace(/^ESTIMATE:\s*/i, '')))}</div><small>${esc([span, base(p.source) + ' · ' + etTime(p.asof)].filter(Boolean).join(' · '))}</small></div><b class="o-num gold">${esc(fmt.usd(p.usd))}</b></div>`;
  }).join('');
  box.querySelectorAll('.mv-erow').forEach((r) => onTap(r, () => {
    const p = P[+r.dataset.k], rg = p.range || {};
    evidence('ESTIMATE', [['What', clean(p.label)], ['Middle', fmt.usd(p.usd)], ['Bad market', rg.bad_market != null ? fmt.usd(rg.bad_market) : ''],
      ['Good market', rg.good_market != null ? fmt.usd(rg.good_market) : ''], ['How', clean(p.basis)], ['Source', p.source], ['As of', etTime(p.asof)]],
    'An estimate is not money and is never added to the boxes above.');
  }));
}

function renderLedger(T) {
  const box = $('#ledger');
  if (!T) { waiting(box, 'money/truth.json did not load'); return; }
  const R = T.realized || {}, S = T.spent || {}, L = [];
  (R.items || []).forEach((i) => L.push({ d: i.date, what: i.firm || 'Payout', kind: 'Payout received', usd: num(i.received), sign: 1, src: R.source, cls: 'up' }));
  (S.items || []).forEach((i) => L.push({ d: i.date, what: i.what, kind: (i.type || 'Purchase') + ' · confirmed', usd: num(i.usd), sign: -1, src: S.source, cls: '' }));
  (S.drafts || []).filter((i) => !hiddenSlot(i.what)).forEach((i) => L.push({ d: i.date, what: i.what, kind: 'waiting for your OK', usd: num(i.usd), sign: -1, src: S.draft_source || S.source, cls: 'dim', draft: 1 }));
  if (!L.length) { box.innerHTML = '<div class="o-empty">No dated money entry yet.</div>'; return; }
  L.sort((a, b) => String(b.d || '').localeCompare(String(a.d || '')));
  box.innerHTML = L.map((e) => `<div class="o-row mv-lrow${e.draft ? ' draft' : ''}"><div class="mv-ld"><b>${esc(e.d ? etTime(e.d) : '?')}</b><small>${esc(e.d ? e.d.slice(0, 4) : '')}</small></div><div class="t"><div>${esc(clean(e.what))}</div><small>${esc(e.kind + ' · ' + base(e.src))}</small></div><b class="o-num ${e.cls}">${esc(e.usd == null ? WAIT : (e.sign < 0 ? '−' : '+') + cents(e.usd))}</b></div>`).join('');
}

(async () => {
  const pT = getJSON(MONEY), pH = getJSON('home.json');
  const T0 = await pT, T = T0 && T0.kind === 'olympus-money-truth' ? T0 : null;
  const r = render(T) || {};
  renderEst(T); renderLedger(T);
  $('#rule').textContent = T && T.rule ? 'The rule: ' + T.rule : '';
  const H = await pH;
  renderPayout(T, H, r.items);
  placeHud();
})();
