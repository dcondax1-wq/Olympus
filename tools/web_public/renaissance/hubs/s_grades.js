/* The spiders' report card (night-1221-spiders, owner 12-21: "everything the spyders learn ... we need to learn").
 * Reads nq/hubs/spider_signals.json (tools/hubs/spider_calls.py, nightly): every spider's graded calls (n, hit rate, weight = the
 * record pulled toward a coin flip while it has fewer than 20), "What the spiders learned this week" (up to 3 plain lessons) and the
 * calls still open. Text only (textContent, never markup), relative fetch, no account file, nothing here trades. */
const D = document, $ = (id) => D.getElementById(id);
const NAMES = { scout: 'Scout', jumper: 'Jumper', weaver: 'Weaver', runner: 'Runner', hunter: 'Hunter', diver: 'Diver', sentinel: 'Sentinel',
  courier: 'Courier', tracker: 'Tracker', mole: 'Mole', spinner: 'Spinner', watcher: 'Watcher' };
const READS = { scout: 'company filings', jumper: 'the Fed statement', weaver: 'Treasury yields', runner: 'the NQ futures week',
  hunter: 'jobs and inflation', diver: 'earnings releases', sentinel: 'Fed speeches', courier: 'Treasury auctions',
  tracker: 'futures positioning (CFTC)', mole: 'insider buying (Form 4)', spinner: 'the risk gauge', watcher: 'put/call ratios' };
let J = null, from = null;

function el(tag, cls, text) {
  const e = D.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = String(text);
  return e;
}
function ageDays(iso) {
  const t = Date.parse(iso || '');
  return Number.isFinite(t) ? (Date.now() - t) / 864e5 : 99;
}
function verdict(g) {
  if (!g || !g.n) return ['none', 'no graded calls yet'];
  if (g.n < 20) return ['few', `only ${g.n} graded: weight held near a coin flip`];
  if (g.edge != null && g.edge >= 3) return ['good', `${Math.round(g.edge)} pts better than the drift`];
  if (g.edge != null && g.edge <= -3) return ['bad', `${Math.round(-g.edge)} pts worse than the drift`];
  return ['flat', 'no better than the drift yet'];
}

function fill() {
  if (!J) return;
  const L = $('crGrLess');
  L.textContent = '';
  for (const s of (J.lessons || []).slice(0, 3)) L.appendChild(el('li', '', s));
  const c = J.counts || {};
  $('crGrSub').textContent = `${c.graded || 0} calls graded, ${c.pending || 0} waiting for their end` +
    (c.ungraded ? `, ${c.ungraded} single-stock calls not gradable yet` : '') + `. Updated ${String(J.asof || '').slice(0, 10)}.`;
  const K = $('crGrThink');
  K.textContent = '';
  for (const t of J.thinks || []) {
    const li = el('li', `gr-th sp-${t.spider}`), top = el('div', 'gr-st');
    top.appendChild(el('b', '', t.name || NAMES[t.spider] || t.spider));
    top.appendChild(el('span', '', t.n ? `${t.n} graded \u00b7 ${Math.round(t.hit_rate)}% right` : 'no graded calls yet'));
    li.appendChild(top);
    if (t.read) li.appendChild(el('p', 'gr-read', t.read));
    const meta = [];
    if (t.figure) meta.push(`figure ${t.figure}`);
    if (t.read_date) meta.push(t.read_date);
    if (t.source) meta.push(t.source);
    if (meta.length) li.appendChild(el('p', 'gr-meta', meta.join(' \u00b7 ')));
    const c = t.call;
    if (c) {
      const arrow = c.direction === 'up' ? '\u2191' : c.direction === 'down' ? '\u2193' : '\u2192';
      const fmt = (v) => (typeof v === 'number' && !Number.isInteger(v) ? String(Math.round(v * 100) / 100) : String(v));
      const num = c.value != null && c.value !== '' ? `${fmt(c.value)} ${c.unit || ''}`.trim() : '';
      const end = c.status === 'graded' ? `${c.hit ? 'right' : 'wrong'} (NQ ${c.ret > 0 ? '+' : ''}${Math.round(c.ret * 10) / 10}%)`
        : c.status === 'ungraded' ? (c.note || 'waiting for a price source') : 'open';
      li.appendChild(el('p', `gr-call gr-${c.direction}`, `Last call ${c.date}: ${c.asset} ${arrow} ${c.horizon_days} days` +
        (num ? ` \u00b7 ${num}` : '') + (c.ref ? ` \u00b7 ${c.ref}` : '') + ` \u00b7 ${end}`));
    }
    K.appendChild(li);
  }
  const T = $('crGrTab');
  T.textContent = '';
  const rows = Object.keys(NAMES).map((k) => [k, (J.grades || {})[k] || { n: 0 }]);
  const tier = (g) => (g.n >= 20 ? 2 : g.n ? 1 : 0);             // a full record first, then the few, then the not-yet-graded
  rows.sort((a, b) => tier(b[1]) - tier(a[1]) || (b[1].weight || 0) - (a[1].weight || 0));
  for (const [k, g] of rows) {
    const [cls, why] = verdict(g), li = el('li', `gr-row gr-${cls} sp-${k}`);
    const nm = el('div', 'gr-nm');
    nm.appendChild(el('b', '', NAMES[k]));
    nm.appendChild(el('span', '', READS[k]));
    const hr = el('div', 'gr-hr');
    hr.appendChild(el('b', '', g.n ? `${Math.round(g.hit_rate)}%` : '\u2014'));
    hr.appendChild(el('span', '', g.n ? `${g.hits} of ${g.n} right` : 'n 0'));
    const bar = el('div', 'gr-bar');
    const fillEl = el('i');
    fillEl.style.width = `${Math.max(0, Math.min(100, g.weight || 50))}%`;
    bar.appendChild(fillEl);
    bar.appendChild(el('em', '', `weight ${Math.round(g.weight || 50)}`));
    li.append(nm, hr, bar, el('p', 'gr-why', why));
    T.appendChild(li);
  }
  const O = $('crGrOpen');
  O.textContent = '';
  const sig = (J.signals || []).slice(0, 8);
  $('crGrOpenH').hidden = !sig.length;
  for (const s of sig) {
    const li = el('li', `gr-sig gr-${s.direction} sp-${s.spider}`);
    const top = el('div', 'gr-st');
    top.appendChild(el('b', '', `${s.asset} ${s.direction === 'up' ? '\u2191' : s.direction === 'down' ? '\u2193' : '\u2192'} ${s.horizon_days} days`));
    top.appendChild(el('span', '', `${NAMES[s.spider] || s.spider} \u00b7 strength ${s.strength}` + (s.weight != null ? ` \u00b7 trust ${Math.round(s.weight)}` : '')));
    li.append(top, el('p', '', s.why));
    O.appendChild(li);
  }
  const n = (J.lessons || []).length;
  $('crGrN').textContent = c.graded ? String(c.graded) : '0';
  $('crGrB').hidden = false;
  $('crGrB').classList.toggle('is-old', ageDays(J.asof) > 3);
  $('crGrB').setAttribute('aria-label', `What each spider thinks now: ${c.graded || 0} graded calls, ${n} lessons`);
}

/* team-1225: one plain sentence for the page: which way the spiders' open NQ calls lean, and what the best record among them says */
function oneSentence() {
  const p = $('crOne');
  if (!p || !J) return;
  const today = new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' });
  const ends = (s) => { const d = new Date(s.date + 'T12:00:00Z'); for (let k = Number(s.horizon_days) || 0; k > 0;) { d.setUTCDate(d.getUTCDate() + 1); if (d.getUTCDay() % 6) k--; } return d.toISOString().slice(0, 10); };
  const live = (J.signals || []).filter((s) => s.asset === 'NQ' && (s.direction === 'up' || s.direction === 'down') && ends(s) >= today);
  let txt = 'No spider has a call open on NQ right now. The next ones come with the next read.';
  if (live.length) {
    const up = live.filter((s) => s.direction === 'up').length, dn = live.length - up, n = live.length;
    const best = live.map((s) => ({ s, g: (J.grades || {})[s.spider] || {} })).filter((x) => x.g.n >= 10).sort((a, b) => b.g.hit_rate - a.g.hit_rate)[0];
    txt = n === 1 ? `One spider call is open on NQ, and it says ${up ? 'up' : 'down'}. One call says little.`
      : up === dn ? `The spiders are split: ${up} of ${n} open calls say up, ${dn} say down.`
      : `The spiders lean ${dn > up ? 'down' : 'up'}: ${Math.max(up, dn)} of ${n} open calls.`;
    if (best) txt += ` The best record among them, ${NAMES[best.s.spider]} (right ${best.g.hits} of ${best.g.n}), says ${best.s.direction}.`;
  }
  p.textContent = '';
  p.append(el('b', '', 'For NQ'), D.createTextNode(' ' + txt));
  p.hidden = false;
}

function open() {
  from = D.activeElement;
  $('crGr').hidden = false;
  $('crGrB').setAttribute('aria-expanded', 'true');
  try { $('crGrX').focus({ preventScroll: true }); } catch (x) { /* fine */ }
}
function close() {
  $('crGr').hidden = true;
  $('crGrB').setAttribute('aria-expanded', 'false');
  try { (from || $('crGrB')).focus({ preventScroll: true }); } catch (x) { /* fine */ }
}

async function load() {
  try {
    const r = await fetch('../../nq/hubs/spider_signals.json', { cache: 'no-cache' });
    if (!r.ok) return;
    const j = await r.json();
    if (!j || j.id !== 'spider_signals') return;
    J = j;
    fill();
    oneSentence();
  } catch (e) { /* no file yet: the button stays hidden */ }
}

$('crGrB').addEventListener('click', open);
$('crGrX').addEventListener('click', close);
$('crGr').addEventListener('click', (e) => { if (e.target === $('crGr')) close(); });
D.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('crGr').hidden) close(); });
window.SPIDER_GRADES = { get: () => J, open, close };
load();
