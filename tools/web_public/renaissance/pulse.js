/* RIGHT NOW, the money line (night-d-intro 2026-12-10, owner: "the intro and Home must really stand out").
 * One block on the opener and on Home, first thing under the greeting: today's $ (all accounts, MFFU sim / eval, never cash), the bots
 * (live / flat / in a trade / down, when the PC was last heard), the next payout (ATLAS to MFFU's minimum first payout: $250 at $1,350,
 * its balance counted from $0), and the Ops pill (bot running / bars fresh / armed, from the PC's own live report; tap = Ops page).
 * Reads only the live model from ren-live.js ('ren:data'). The last real numbers are kept on this phone ('ren.pulse.v1', < 12 h) so a launch
 * shows them at once, marked "last seen <time>, updating", until the fresh report lands. Nothing is invented: no report = "waiting".
 * Text only (textContent); fixed-size slots, so nothing on the page jumps when the numbers arrive. */
const KEY = 'ren.pulse.v1', KEEP_S = 12 * 3600, ATLAS_FIRST = 1350;
const $ = (id) => document.getElementById(id);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
function usd(x, sign) {
  const v = num(x); if (v == null) return '—';
  const a = Math.round(Math.abs(v));
  return (v < 0 && a > 0 ? '−' : sign && v > 0 && a > 0 ? '+' : '') + '$' + a.toLocaleString('en-US');
}
function ago(s) {
  const v = num(s); if (v == null) return '';
  return v < 90 ? 'just now' : v < 3600 ? `${Math.round(v / 60)} min ago` : v < 86400 ? `${Math.round(v / 3600)} h ago` : `${Math.round(v / 86400)} d ago`;
}
function clock(t) {
  try { return new Date(t * 1000).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }) + ' ET'; } catch (e) { return ''; }
}
/** the ET time, with the day in front when it was not today: '3:11 PM ET', 'Wed 3:11 PM ET' (older than 6 days: 'Dec 12, 3:11 PM ET') */
function when(t, now) {
  try {
    const f = (x, o) => new Date(x * 1000).toLocaleDateString('en-US', { timeZone: 'America/New_York', ...o }), d = { year: 'numeric', month: 'numeric', day: 'numeric' };
    return (f(t, d) === f(now, d) ? '' : now - t < 6 * 86400 ? f(t, { weekday: 'short' }) + ' ' : f(t, { month: 'short', day: 'numeric' }) + ', ') + clock(t);
  } catch (e) { return clock(t); }
}

/** the live model -> the few plain values the block shows (pure; also what is kept on this phone) */
export function derive(m, nowS) {
  const now = num(nowS) || Date.now() / 1000, pc = (m && m.pc) || {}, at = m && m.atlas, ops = (m && m.ops) || null;
  const accts = Array.isArray(m && m.accounts) ? m.accounts.length : 0;
  const pay = at && num(at.profit) != null
    ? { has: true, toGo: Math.max(0, Math.round(num(at.toGo) != null ? at.toGo : ATLAS_FIRST - at.profit)), pct: Math.max(0, Math.min(100, Math.round(at.profit / (at.goal || ATLAS_FIRST) * 100))), bal: Math.round(at.profit) }
    : { has: false };
  return {
    t: now, heardT: num(pc.heardT),
    /* today: NinjaTrader's own realized + open $ over every account it reports; else the bot's record from the same report */
    today: m && m.nt && num(m.nt.today) != null ? { v: m.nt.today + (num(m.nt.open) || 0), open: num(m.nt.open) || 0, n: m.nt.n, src: 'nt' }
      : { v: m && m.today ? num(m.today.v) : null, open: 0, n: accts, src: 'bot' }, accts,
    /* the PC off on purpose (the same planned state that writes the label): 'off' = calm grey, never the red 'down'; the why goes in the small line */
    bots: pc.planned ? { state: 'off', label: 'PC off', why: 'your choice' } : { state: String(pc.state || 'none'), label: String(pc.label || 'No PC report yet').replace(/ on the PC$/, '').replace(/^No PC report yet$/, 'No report yet') },
    pay,
    ops: ops ? { has: !!ops.has, level: String(ops.level || 'wait'), text: String(ops.text || '') } : { has: false, level: 'wait', text: '' },
  };
}

function text(id, s) { const e = $(id); if (e && e.textContent !== s) e.textContent = s; }
function paint(P, cached, why) {
  const root = $('pulse'); if (!root || !P) return;
  const now = Date.now() / 1000, C = root.classList.contains('compact');   /* the opener's 3-cell strip: shorter words */
  root.setAttribute('data-state', cached ? 'cached' : 'live');
  /* today */
  const tv = P.today.v;
  const rest = tv == null && P.bots.state === 'off';   /* his own PC-off day: nothing is being waited for */
  root.toggleAttribute('data-rest', rest);
  text('pzToday', rest ? 'No trades' : tv == null ? '—' : usd(tv, true));
  const tm = $('pzTodayMk'); if (tm) tm.className = 'pmk' + (tv == null ? '' : tv > 0.5 ? ' up' : tv < -0.5 ? ' dn' : ' flat');
  const n = P.today.n != null ? P.today.n : P.accts, nw = `${n} account${n === 1 ? '' : 's'}`, op = num(P.today.open) || 0;
  text('pzTodayS', rest ? (C ? 'PC off' : 'the PC is off today') : tv == null ? (C ? 'waiting' : 'waiting for the PC report') : C ? (Math.round(op) ? `${usd(op, true)} open` : nw)
    : Math.round(op) ? `incl. ${usd(op, true)} open · ${nw} · MFFU sim` : `${nw}${P.today.src === 'nt' ? ' in NinjaTrader' : ''} · MFFU sim, not cash`);
  /* bots */
  const st = P.bots.state;
  root.setAttribute('data-bots', st);
  text('pzBots', P.bots.label);
  text('pzBotsS', P.bots.why ? P.bots.why : P.heardT ? `${C ? '' : 'heard '}${ago(now - P.heardT)}` : 'not heard yet');
  /* next payout */
  const p = P.pay;
  text('pzPay', !p.has ? '—' : p.toGo > 0 ? `${usd(p.toGo)} to go` : 'Ready to ask');
  text('pzPayS', !p.has ? (C ? 'waiting' : 'waiting for ATLAS') : C ? 'ATLAS · $250' : p.toGo > 0 ? `ATLAS ${usd(p.bal)} of ${usd(ATLAS_FIRST)}` : 'ATLAS · MFFU minimum $250');
  const bar = $('pzPayBar'); if (bar) { bar.style.transform = `scaleX(${p.has ? p.pct / 100 : 0})`; bar.parentNode.setAttribute('aria-label', p.has ? `ATLAS first payout ${p.pct}% of the way` : 'ATLAS first payout: waiting'); }
  root.toggleAttribute('data-ready', !!(p.has && p.toGo <= 0));
  /* ops */
  const o = $('ops');
  if (o) {
    o.setAttribute('data-lvl', P.ops.has ? P.ops.level : 'wait');
    text('opsT', P.ops.has ? P.ops.text : P.bots.state === 'off' ? 'resting, the PC is off today' : 'waiting for the PC report');
    o.setAttribute('aria-label', `Ops health: ${P.ops.has ? P.ops.text : 'waiting for the PC report'}. Open Bots HQ.`);
  }
  /* the source line */
  text('pzNote', cached ? `Last seen ${when(P.t, now)} · ${why || 'updating…'}` : P.heardT ? (st === 'flat' || st === 'trade' ? `Live from your PC · ${clock(P.heardT)}` : `Last heard ${when(P.heardT, now)}`) : 'Waiting for the PC report');
}

function load() {
  try { const s = JSON.parse(localStorage.getItem(KEY) || 'null'); if (s && num(s.t) && Date.now() / 1000 - s.t < KEEP_S && s.today && s.bots && s.pay && s.ops) return s; } catch (e) { /* private mode */ }
  return null;
}
function save(P) { try { localStorage.setItem(KEY, JSON.stringify(P)); } catch (e) { /* private mode: nothing kept */ } }

let fresh = false;
function onModel(m) {
  if (!m) return;
  if (!m.has) { const s = load(); if (s) { paint(s, true, 'the PC report did not load'); return; } }   /* offline: the last real numbers, with their time */
  const P = derive(m, m.now);
  fresh = true; paint(P, false);
  if (m.has) save(P);
}
if (typeof window !== 'undefined' && typeof document !== 'undefined') {
  addEventListener('ren:data', (e) => onModel(e.detail));
  const lastM = () => { const R = window.REN; return R && R.last ? R.last.m : null; };
  if (lastM()) onModel(lastM());
  else { const s = load(); if (s && !fresh) paint(s, true); }
  /* the "heard N min ago" line ages while the page stays open */
  setInterval(() => { const m = lastM(); if (!document.hidden && m) onModel(m); }, 30000);
  window.REN_PULSE = { derive, paint };
}
