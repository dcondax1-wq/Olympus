/* HOME'S TOP LINE, PRESS AND PLACE (t-home 12-25; looks: home9.css). Runs after wallet.js, which still draws and opens the cards.
 *   nowLine(m, tasks)  the ONE thing that matters now, from the live model the page already has (ren-live.js 'ren:data') and the
 *                      planner's tasks on this phone. Pure: tests/test_home_now.py runs it in node. It never says to arm, start or
 *                      place anything. Nothing waiting = it says so and names the next thing.
 *   the light          the card that line is about is the lit one (.is-lit).
 *   the press          pointer down answers in the same frame (iOS :active waits), with the light at the finger.
 *   the place          Home remembers the open card's scroll, the search and the Everything list; Back returns to exactly that.
 *   warm pages         an opened card's main page is fetched ahead, so 'Open ...' is instant.
 * Text goes in as text only. */

const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const $0 = (v) => '$' + Math.round(v).toLocaleString('en-US');
const n1 = (n, one) => `${n} ${one}${n === 1 ? '' : 's'}`;

/** -> { t: the line, s: the detail, href, area: the card it belongs to, tone: '' | 'bad' | 'calm' } */
export function nowLine(m, tasks, bot) {
  const T = Array.isArray(tasks) ? tasks : [], B = bot || 'Zlarior';
  const task = () => { const x = T[0]; return { t: String(x.text), s: T.length > 1 ? `First of ${T.length} tasks for today` : 'Your task for today', href: 'planner.html#daily', area: 'planner', tone: '' }; };
  if (!m || !m.pc) return T.length ? task() : null;
  const pc = m.pc, a = (m.ops && m.ops.armed) || {}, at = m.atlas, k7 = m.k7;
  if (pc.state === 'trade') {
    const o = (Array.isArray(m.trades) ? m.trades : []).find((x) => x && x.open);
    const who = o ? `${o.bot === 'lit' ? B : o.who || 'A bot'} is ${o.side ? o.side + ' now' : 'in a trade'}` : 'A bot is in a trade';
    return { t: who, s: 'See the entry, stop and target', href: '../nq/live.html', area: 'trading', tone: '' };
  }
  if (pc.state === 'down' && !pc.planned) return { t: pc.label || 'PC silent', s: pc.sub || 'No word from the PC', href: '../nq/pchealth.html', area: 'trading', tone: 'bad' };
  if (at && num(at.toGo) != null && at.toGo <= 0) return { t: 'ATLAS can ask for its first payout', s: 'See the payout line', href: '../nq/payouts.html', area: 'money', tone: '' };
  if (k7 && k7.hard) {
    const days = Math.round((Date.parse(k7.hard + 'T12:00:00Z') - (num(m.now) || Date.now() / 1000) * 1000) / 864e5);
    if (days <= 4) {
      const day = new Date(k7.hard + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'long', month: 'short', day: 'numeric' }), c = k7.due || k7.n;
      return { t: `${n1(c, 'account')} need${c === 1 ? 's' : ''} a trade by ${day}`, s: k7.on ? 'Keep-alive is on: it trades 1 micro while the PC is on' : 'MFFU 7-day rule · keep-alive is off', href: 'mffu.html', area: 'trading', tone: '' };
    }
  }
  if (T.length) return task();
  const dr = m.money && m.money.drafts, dec = m.decisions && Array.isArray(m.decisions.top) ? m.decisions.top[0] : null;
  if (dec) return { t: m.decisions.n > 1 ? `${m.decisions.n} decisions wait for your yes or no` : 'One decision waits for your yes or no', s: dec.q, href: '../business/plan.html#decide', area: 'planner', tone: '' };
  if (dr && dr.n) return { t: `${n1(dr.n, 'expense')} to confirm`, s: num(dr.total) != null ? `${$0(dr.total)}, not counted until you say yes` : 'Not counted until you say yes', href: '../ledger/', area: 'money', tone: '' };
  const e = Array.isArray(m.events) ? m.events.find((x) => x.kind === 'news') : null;
  if (e && e.dayWord === 'Today') return { t: `${String(e.title).replace(/\s*\(.*\)$/, '')} today${e.at ? ' at ' + e.at : ''}`, s: 'High-impact news · New York time', href: 'hubs/calendar.html', area: 'data', tone: '' };
  const next = a.paused ? `Trading is paused until ${a.paused}` : at && num(at.toGo) != null ? `ATLAS is ${$0(at.toGo)} from its first payout` : e ? `Next: ${String(e.title).replace(/\s*\(.*\)$/, '')} ${e.dayLc}` : pc.planned ? 'The PC is off today, your choice' : 'No report from the PC yet';
  return { t: 'Nothing needs you right now', s: next, href: a.paused ? 'trading.html' : at ? 'mffu.html' : 'planner.html#daily', area: '', tone: 'calm' };
}

/* the same list wallet.js counts: open, on for today or late; late first, then priority */
export function todayTasks(raw, day) {
  if (!Array.isArray(raw)) return [];
  return raw.filter((x) => x && x.text && !x.done && x.status !== 'someday' && x.status !== 'waiting' && x.status !== 'inbox' && (x.due ? x.due <= day : x.status == null || x.status === 'today' || x.top === day))
    .sort((a, b) => ((b.due && b.due < day ? 1 : 0) - (a.due && a.due < day ? 1 : 0)) || ((a.prio || 4) - (b.prio || 4)));
}

function page() {
  const W = window, D = document, $ = (s, r) => (r || D).querySelector(s);
  const el = (tag, cls, text) => { const n = D.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const chev = () => { const s = D.createElementNS('http://www.w3.org/2000/svg', 'svg'), u = D.createElementNS('http://www.w3.org/2000/svg', 'use'); s.setAttribute('class', 'ico'); s.setAttribute('aria-hidden', 'true'); u.setAttribute('href', '#i-chev-right'); s.appendChild(u); return s; };
  const put = (e, s) => { if (e && e.textContent !== s) e.textContent = s; };
  let M = null, slow = false;

  /* ---- the line, the lit card, Money's $ on its strip */
  function draw() {
    let raw = null; try { raw = JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'); } catch (e) { /* none */ }
    const d = new Date(), day = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    const x = nowLine(M, todayTasks(raw, day), (W.OLYMPUS_NAMES || {}).bot) || { t: slow ? 'No data yet' : 'Checking your day', s: slow ? 'It fills in when the phone is online' : 'Reading the latest report', href: 'trading.html', area: '', tone: 'calm' };
    const a = $('#h9now'); if (!a) return;
    a.setAttribute('href', x.href); a.dataset.area = x.area; a.dataset.tone = x.tone;
    put($('.h9-t', a), x.t); put($('.h9-s', a), x.s);
    D.querySelectorAll('.w-card').forEach((c) => c.classList.toggle('is-lit', !!x.area && c.dataset.id === x.area));
    const quiet = !!(M && M.pc.state === 'down');   // nothing is live while the PC is off: the 'Live' tags step aside
    D.querySelectorAll('.w-plist .w-tag').forEach((t) => { if (t.textContent === 'Live') t.hidden = quiet; });
    const n = $('#card-money .h9-n'), b = W.WALLET && W.WALLET.card('money');
    if (n && b) put(n, b.live === 'to the first payout' ? b.n : '');
  }
  D.querySelectorAll('.w-face').forEach((f) => { f.insertBefore(el('i', 'h9-glint'), f.firstChild); });
  const ml = $('#card-money .w-live'); if (ml) ml.parentNode.insertBefore(el('span', 'h9-n'), ml);
  const take = (m) => { if (m && m.pc) { M = m; draw(); } };
  W.addEventListener('ren:data', (e) => take(e.detail));
  W.addEventListener('storage', (e) => { if (e.key === 'ren.planner.tasks') draw(); });
  D.addEventListener('visibilitychange', () => { if (!D.hidden) draw(); });
  draw(); take(W.REN && W.REN.last && W.REN.last.m);
  setTimeout(() => { slow = true; if (!M) draw(); }, 12000);

  /* ---- the press */
  let on = null;
  const off = () => { if (on) { on.classList.remove('is-press'); on = null; } };
  D.addEventListener('pointerdown', (e) => {
    off();
    const t = e.target.closest && e.target.closest('.w-face, .w-go, .w-chart, .pfc, .h9-now, .h9-allb, .w-plist a, .w-res a, .h9-all a'); if (!t) return;
    if (t.classList.contains('w-face')) { const r = t.getBoundingClientRect(), g = $('.h9-glint', t); if (g) { g.style.setProperty('--gx', (e.clientX - r.left) + 'px'); g.style.setProperty('--gy', (e.clientY - r.top) + 'px'); } }
    on = t; t.classList.add('is-press');
    if (t.tagName === 'A') warm(t.getAttribute('href'));
  }, { passive: true });
  ['pointerup', 'pointercancel', 'pagehide', 'pageshow', 'blur'].forEach((k) => W.addEventListener(k, off, { passive: true }));

  /* ---- warm pages */
  const got = new Set();
  function warm(href) {
    const u = String(href || '').split('#')[0]; if (!u || got.has(u) || (navigator.connection && navigator.connection.saveData)) return;
    got.add(u); try { fetch(u, { priority: 'low' }).catch(() => { got.delete(u); }); } catch (e) { /* it loads on the tap */ }
  }
  const stack = $('#wstack');
  if (stack && W.MutationObserver) new MutationObserver(() => { const id = W.WALLET && W.WALLET.state(); if (id) warm(W.WALLET.card(id).href); }).observe(stack, { attributes: true, attributeFilter: ['class'] });

  /* ---- Everything: every page of rooms.js, by area */
  const btn = $('#h9allb'), box = $('#h9all');
  function everything(open) {
    if (!btn || !box) return;
    if (open && !box.firstChild) ((W.OLY_ROOMS && W.OLY_ROOMS.rooms) || []).forEach((r) => {
      const s = el('section'), h = el('h2', '', r.name), ul = el('ul'); s.dataset.id = r.id; h.insertBefore(el('i'), h.firstChild);
      r.items.forEach((it) => { const li = el('li'), a = el('a'), tx = el('span'); a.href = it.href; tx.appendChild(el('b', '', it.t)); tx.appendChild(el('small', '', it.d)); a.appendChild(tx); a.appendChild(chev()); li.appendChild(a); ul.appendChild(li); });
      s.appendChild(h); s.appendChild(ul); box.appendChild(s);
    });
    box.hidden = !open; btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    put($('#h9alln'), open ? 'Close' : n1(((W.OLY_ROOMS && W.OLY_ROOMS.flat()) || []).length, 'page'));
  }
  if (btn) btn.addEventListener('click', () => { const o = box.hidden; everything(o); if (o) btn.scrollIntoView({ block: 'start', behavior: W.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); });
  everything(false);

  /* ---- the place */
  const KEY = 'oly.home.place', q = $('#wfind'), det = () => { const id = W.WALLET && W.WALLET.state(); return id ? $('#wd-' + id) : null; };
  W.addEventListener('pagehide', () => {
    const d = det(); try { sessionStorage.setItem(KEY, JSON.stringify({ card: W.WALLET && W.WALLET.state(), det: d ? d.scrollTop : 0, y: W.scrollY, q: q ? q.value : '', all: !!(box && !box.hidden) })); } catch (e) { /* private mode */ }
  });
  let back = false; try { back = performance.getEntriesByType('navigation')[0].type === 'back_forward'; } catch (e) { /* old */ }
  if (back) try {
    const p = JSON.parse(sessionStorage.getItem(KEY) || 'null');
    if (p) {
      if (p.q && q) { q.value = p.q; q.dispatchEvent(new Event('input')); }
      if (p.all) everything(true);
      requestAnimationFrame(() => { const d = det(); if (d && p.card === W.WALLET.state()) d.scrollTop = p.det || 0; else if (!d && p.y) W.scrollTo(0, p.y); });
    }
  } catch (e) { /* opens at the top */ }
}
if (typeof document !== 'undefined') page();
