// P&L CALENDAR PAGE (h6-pnlcal 2026-12-02). Rules in pnlcore.js (pure, node-tested); this file fetches and draws.
// GET only: ./week_review.json + the PC's public status post (window.NQ_FEED). Text only through textContent. Sends nothing, stores nothing.
import * as C from './pnlcore.js?v=1e6';

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const AT = (() => { try { const q = new URLSearchParams(location.search).get('at'), t = q ? Date.parse(q) : NaN; return Number.isFinite(t) ? t / 1000 : null; } catch (_) { return null; } })();
const nowS = () => (AT != null ? AT : Date.now() / 1000);
const S = { wr: null, lite: null, wrOk: null, sel: 'all', ym: null, day: null, key: '' };
const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const md = (d) => `${MON[+d.slice(5, 7) - 1].slice(0, 3)} ${+d.slice(8)}`;
const ord = (d) => { const n = +d.slice(8), t = n % 100 >= 11 && n % 100 <= 13 ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' }[n % 10] || 'th'); return n + t; };
const tone = (v) => (v > 0 ? 'up' : v < 0 ? 'dn' : '');
const sign = (v) => (v > 0 ? '+' : '') + C.usd(v);

function chip(B) {
  const c = $('src');
  const have = B.accts.length > 0;
  c.textContent = B.ntDay ? 'Today from NinjaTrader' : have ? 'Bot record (estimate)' : (S.wrOk === false && !S.lite ? 'No data' : 'Waiting for the PC');
  c.dataset.level = B.ntDay ? 'ok' : have ? 'warn' : 'bad';
}

function render() {
  const B = C.build(S.wr, S.lite, nowS());
  chip(B);
  const cal = $('cal'), wk = $('wk');
  cal.textContent = ''; wk.textContent = '';
  if (!B.accts.length) {
    $('app').dataset.state = S.wrOk === null && !S.lite ? 'loading' : 'empty';
    cal.append(el('h2', 'pc-h', 'No closed trades yet'), el('p', 'pc-empty', S.wrOk === false && !S.lite ? 'Could not read the trade history and no PC post has arrived. Check back in a minute.' : 'The calendar fills in after the first real trade closes.'));
    wk.hidden = true;
    return;
  }
  $('app').dataset.state = 'ready'; wk.hidden = false;
  if (!B.accts.some((a) => a.id === S.sel)) S.sel = 'all';
  const D = C.days(B, S.sel);
  const newest = [...D.keys()].sort().pop() || C.cmeDay(nowS());
  if (!S.ym || !S.ymUser) S.ym = newest.slice(0, 7);          // follows the newest day until the owner flips months
  const [y, m] = S.ym.split('-').map(Number);
  const shift = (n) => { const d = new Date(Date.UTC(y, m - 1 + n, 1)); S.ym = d.toISOString().slice(0, 7); S.ymUser = true; S.day = null; render(); };

  const tabs = el('div', 'pc-tabs'); tabs.setAttribute('role', 'tablist'); tabs.setAttribute('aria-label', 'Pick an account');
  for (const p of [{ id: 'all', name: 'All accounts' }].concat(B.accts)) {
    const b = el('button', 'pc-tab' + (p.id === S.sel ? ' on' : ''), p.name); b.type = 'button'; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', String(p.id === S.sel));
    b.onclick = () => { S.sel = p.id; S.day = null; render(); }; tabs.append(b);
  }
  cal.append(tabs);

  const nav = el('div', 'pc-nav'), prev = el('button', 'pc-arrow', '‹'), next = el('button', 'pc-arrow', '›');
  prev.type = next.type = 'button'; prev.setAttribute('aria-label', 'Previous month'); next.setAttribute('aria-label', 'Next month'); prev.onclick = () => shift(-1); next.onclick = () => shift(1);
  nav.append(prev, el('b', 'pc-mon', `${MON[m - 1]} ${y}`), next); cal.append(nav);

  const st = C.month(S.ym, D);
  const hero = el('div', 'pl-hero ' + tone(st.total));
  hero.append(el('span', 'pl-k', st.est ? 'Month (≈ estimate)' : 'Month'), el('b', 'pl-big ' + tone(st.total), sign(st.total)));
  cal.append(hero);
  const box = el('div', 'pc-stats');
  const stat = (k, v, cls) => { const d = el('div', 'pc-st'); d.append(el('span', null, k), el('b', cls || '', v)); box.append(d); };
  stat('Win days', st.days ? `${st.win} of ${st.days}` : '–');
  stat('Best day', st.best ? `${C.usd(st.best.usd)} · ${ord(st.best.day)}` : '–', st.best && st.best.usd > 0 ? 'up' : '');
  stat('Worst day', st.worst ? `${C.usd(st.worst.usd)} · ${ord(st.worst.day)}` : '–', st.worst && st.worst.usd < 0 ? 'dn' : '');
  stat('Streak now', st.streak ? `${st.streak} ${st.kind === 'W' ? 'green' : 'red'}` : '–', st.kind === 'W' ? 'up' : st.kind === 'L' ? 'dn' : '');
  stat('Red days', st.days ? String(st.loss) : '–', st.loss ? 'dn' : '');
  stat('Avg day', st.days ? C.usd(st.total / st.days) : '–', tone(st.total));
  cal.append(box);

  const grid = el('div', 'pc-grid'); grid.setAttribute('role', 'grid');
  for (const w of ['M', 'T', 'W', 'T', 'F', 'S', 'S']) grid.append(el('div', 'pc-wd', w));
  for (const row of C.monthGrid(S.ym, D)) for (const c of row) {
    const v = c.v;
    const b = el('button', 'pc-day' + (c.inMonth ? '' : ' out') + (v ? ' ' + (tone(v.usd) || 'flat') : '') + (c.day === S.day ? ' sel' : '') + (v && v.by.some((a) => a.src === 'nt') ? ' nt' : ''));
    b.type = 'button'; b.disabled = !v; b.append(el('i', null, c.dom));
    if (v) {
      b.append(el('b', null, C.usd(v.usd)));
      b.setAttribute('aria-label', `${c.day}: ${C.usd(v.usd)}, ${v.n} trade${v.n === 1 ? '' : 's'}, ${v.src === 'nt' ? 'NinjaTrader' : 'estimate'}`);
      b.onclick = () => { S.day = S.day === c.day ? null : c.day; render(); };
    }
    grid.append(b);
  }
  cal.append(grid);

  const v = S.day && D.get(S.day);
  if (v) {
    const det = el('div', 'pc-detail'); det.id = 'dayDetail';
    det.append(el('h3', null, `${md(S.day)} · ${sign(v.usd)} · ${v.n} trade${v.n === 1 ? '' : 's'}`));
    for (const a of v.by) {
      const head = el('div', 'pl-acct ' + tone(a.usd));
      head.append(el('span', 'pl-an', a.name), el('span', 'pl-src' + (a.src === 'nt' ? ' nt' : ''), a.src === 'nt' ? 'NT' : '≈ est.'), el('b', tone(a.usd), sign(a.usd)));
      det.append(head);
      if (!a.trades.length) det.append(el('p', 'pc-x pl-none', 'NinjaTrader\'s day total; the single trades are not in the feed yet.'));
      for (const t of a.trades) {
        const r = el('div', 'pc-tr ' + (t.usd >= 0 ? 'up' : 'dn'));
        r.append(el('span', null, `${t.when ? t.when + ' ' : ''}${t.side} ×${t.qty}${t.bot ? ' · ' + t.bot : ''}`), el('span', 'pc-x', `${t.exit}${t.r != null ? ` · ${t.r > 0 ? '+' : ''}${t.r.toFixed(1)}R` : ''}`), el('b', null, C.usd(t.usd)));
        det.append(r);
      }
    }
    cal.append(det);
  }

  wk.append(el('h2', 'pc-h', 'Weeks'));
  for (const w of C.weeks(S.ym, D)) {
    const r = el('div', 'pl-wk');
    r.append(el('span', null, `${md(w.from)} – ${md(w.to)}`), el('span', 'pc-x', w.traded ? `${w.traded} day${w.traded === 1 ? '' : 's'} · ${w.n} trade${w.n === 1 ? '' : 's'}` : 'no trades'), el('b', tone(w.usd), w.traded ? sign(w.usd) : '–'));
    wk.append(r);
  }
}

function onPost(p) {
  if (!p || typeof p !== 'object') return;
  const key = JSON.stringify([p.t, p.at && p.at.t, p.nt && p.nt.t, p.mf && p.mf.t]);
  if (key === S.key) return;
  S.key = key; S.lite = p; render();
}

async function start() {
  render();
  setTimeout(() => { if (S.wrOk === null) { S.wrOk = false; render(); } }, 20000);
  try { const r = await fetch('week_review.json', { cache: 'no-cache' }); S.wr = r.ok ? await r.json() : null; S.wrOk = !!(r.ok && S.wr); } catch (_) { S.wrOk = false; }
  render();
  const F = window.NQ_FEED;
  try { if (F && F.on) F.on(onPost); if (F && F.latest) onPost(await F.latest()); } catch (_) { /* the history alone still draws */ }
}
start();
