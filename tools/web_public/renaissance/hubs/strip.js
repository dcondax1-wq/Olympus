/* The shared strip on all 10 Data hubs (day-1220-hubs-rates, owner 12-20: "What else can you do to all the data hubs to make each one
 * look better with more information?"). Injected by hubs.js (boot) on the nine 3D hubs and by itself on the Scout (a 2D page without
 * the hub runtime), so no hub page has its own copy. Three parts, all plain words:
 *   1. freshness   a dot + words from the hub's data file date: up to date / a day behind / out of date / market closed (calm grey on
 *                  weekends and CME holidays: not a warning). CME full closures mirror engine/cme_calendar.py (New Year's Day and
 *                  Christmas, Sunday -> Monday, Christmas on a Saturday -> Friday) plus Good Friday (no session most years).
 *   2. how right   for the hubs whose calls are graded every night (nq/hubs/scores.json + today_grade.json): 'Right 7 of 12 · last
 *                  6 days'; a tap lists the last graded session's calls. Ungraded hubs show none.
 *   3. means       the hub data file's "headline" (one sentence the builder writes: what it means today); nothing when missing.
 * Every value from a data file goes in as text (textContent), never markup; a text with an account word, a $ amount or a bot name is
 * dropped (the hubs never show those). No URL text here: relative fetches only. */
const DOC = typeof document !== 'undefined' ? document : null, W = typeof window !== 'undefined' ? window : {};
const ROOT = '../../';
/* each hub: its data files (the first one that loads with a date gives the freshness; the first "headline" is the 'means' line) and,
   for a graded hub, the grade id in scores.json plus what its calls are, in plain words */
export const STRIP_HUBS = {
  btcclock: { files: ['nq/hubs/btcclock.json'] }, metals: { files: ['nq/hubs/metals.json'] }, cash: { files: ['nq/hubs/cash.json'] }, smallacct: { files: ['nq/hubs/smallacct.json'] },
  terrain: { files: ['nq/dataroom.json'], grade: 'dayplan', calls: 'day-plan calls' },
  vol: { files: ['nq/markets_daily.json'], grade: 'intermarket', calls: 'range calls' },
  calendar: { files: ['nq/news_week.json'], grade: 'news', calls: 'release calls' },
  brain: { files: ['nq/hubs/brain_summary.json', 'renaissance/kgraph.json'] },
  liquidity: { files: ['nq/hubs/liquidity.json'], grade: 'liquidity', calls: 'level calls' },
  gamma: { files: ['nq/hubs/gamma.json'] },
  twins: { files: ['nq/hubs/twin_days.json'], grade: 'twins', calls: 'twin-day calls' },
  scout: { files: ['nq/hubs/crawler.json', 'nq/hubs/brain_summary.json'] },
  earnings: { files: ['nq/hubs/earnings.json'] },
  rates: { files: ['nq/hubs/rates.json'] },
  // wave 12-26 (quiet: the hub says its own finding, the strip shows only how fresh the file is)
  heartbeat: { files: ['nq/hubs/nqbeat.json'], quiet: true },
  daydna: { files: ['nq/hubs/daydna.json'], quiet: true },
  canyon: { files: ['nq/hubs/canyon.json'], quiet: true },
  seasons: { files: ['nq/hubs/seasons.json'], quiet: true },
  engine: { files: ['nq/hubs/engine.json'], quiet: true },
  headlines: { files: ['nq/hubs/headlines.json'], quiet: true },
  oddsboard: { files: ['nq/hubs/oddsboard.json'], quiet: true },
  river: { files: ['nq/hubs/river.json'], quiet: true },
  opening: { files: ['nq/hubs/opening.json'], quiet: true },
  web: { files: ['nq/hubs/web.json'], quiet: true },
  mood: { files: ['nq/hubs/mood.json'], quiet: true },
  worldclock: { files: ['nq/hubs/worldclock.json'], quiet: true },
  overnight: { files: ['nq/hubs/overnight.json'], quiet: true },
};
/* the hubs drawn from NQ bars: those come from the trading PC, so an old day there means the PC is off, not that something broke */
const PC = new Set(['terrain', 'liquidity', 'twins', 'heartbeat', 'daydna', 'seasons', 'engine', 'headlines', 'river', 'opening', 'web', 'mood', 'worldclock', 'overnight', 'magnets', 'skyline', 'cryptopulse', 'roundnum', 'expiry']);
const DATE_KEYS = ['data_day', 'asof_et', 'asof', 'built', 'asof_t', 'bars_to', 'day', 'to'];
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const DUE_MIN = 20 * 60 + 30;          // a session's files are due once the nightly build has run (it starts 19:25 ET)

const BAD = /\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount/i;
const BOTS = /\b(LIT|ATLAS|Zlarior|Rapid|EMA)\b/;   // the hidden bot is never named here: the public build already scrubs it from the data
/** a text the strip may show (null when it carries an account word, a $ amount or a bot name) */
/** a nightly headline in plain words (q-charts 12-26): no ISO dates, no 'in 33 days' counted the night before (the live clock counts), no lean on a 1-point gap */
export function sayHead(s) {
  if (!s) return null;
  const m = /^Dealers lean \w+: ([\d,.]+) \(([^)]*)\) is the most likely visit at (\d+)%, ([\d,.]+) the other way at (\d+)%\. /.exec(s);
  if (m && Math.abs(m[3] - m[5]) < 5) s = 'No side stands out: ' + m[3] + '% to reach ' + m[1] + ' (' + m[2] + '), ' + m[5] + '% to reach ' + m[4] + '. ' + s.slice(m[0].length);
  return s.replace(/\(in \d+ days?, /, '(').replace(/\b\d{4}-(\d\d)-(\d\d)\b/g, (_, mo, d) => MON[+mo - 1] + ' ' + +d).replace(/FOMC minutes (\w+ \d+) (\d\d:\d\d) ET/, 'Fed minutes, $1, $2 ET').replace(/ for it in the repo\b/, ' on file');
}
export function stripSafe(s) { s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); return !s || BAD.test(s) || BOTS.test(s) ? null : s; }

/* ------------------------------------------------------------------ dates (ET wall clock; days as 'YYYY-MM-DD') */
const iso = (y, m, d) => y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0');
const parts = (dt) => {
  const o = {};
  for (const p of new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(dt)) o[p.type] = p.value;
  return { day: o.year + '-' + o.month + '-' + o.day, min: (+o.hour % 24) * 60 + (+o.minute) };
};
const ymd = (s) => [+s.slice(0, 4), +s.slice(5, 7), +s.slice(8, 10)];
const wday = (s) => { const [y, m, d] = ymd(s); return new Date(Date.UTC(y, m - 1, d)).getUTCDay(); };
export function addDays(s, k) { const [y, m, d] = ymd(s), t = new Date(Date.UTC(y, m - 1, d + k)); return iso(t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate()); }
function easter(y) {
  const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3);
  const h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
  const mo = Math.floor((h + l - 7 * m + 114) / 31), dd = ((h + l - 7 * m + 114) % 31) + 1;
  return iso(y, mo, dd);
}
/** CME has no session for this trading date (engine/cme_calendar.full_closure + Good Friday) */
export function cmeClosed(s) {
  const y = +s.slice(0, 4);
  for (const [m, d] of [[1, 1], [12, 25]]) {
    let h = iso(y, m, d); const w = wday(h);
    if (w === 0) h = addDays(h, 1); else if (w === 6 && m === 12) h = addDays(h, -1);
    if (s === h) return true;
  }
  return s === addDays(easter(y), -2);
}
export const tradingDay = (s) => { const w = wday(s); return w > 0 && w < 6 && !cmeClosed(s); };

/** a data file's date -> 'YYYY-MM-DD' in ET (a UTC / offset time is moved to ET; an ET or plain date is taken as it is) */
export function dataDay(v) {
  if (typeof v === 'number' && isFinite(v)) return parts(new Date(v > 1e12 ? v : v * 1000)).day;
  const m = /^(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?)?\s*(Z|UTC|[+-]\d{2}:?\d{2}|ET)?/.exec(String(v || '').trim());
  if (!m) return null;
  if (m[2] && m[5] && m[5] !== 'ET') {
    const z = m[5] === 'Z' || m[5] === 'UTC' ? 'Z' : (m[5].length === 5 ? m[5].slice(0, 3) + ':' + m[5].slice(3) : m[5]);
    const t = Date.parse(m[1] + 'T' + m[2] + ':' + m[3] + ':' + (m[4] || '00') + z);
    if (isFinite(t)) return parts(new Date(t)).day;
  }
  return m[1];
}
export function fileDay(j) {
  if (!j || typeof j !== 'object') return null;
  for (const k of DATE_KEYS) { const d = j[k] != null ? dataDay(j[k]) : null; if (d) return d; }
  return null;
}

/** freshness of a file dated `day`, at `now` (a Date): { state: fresh | aging | stale | closed | none, behind, label, words } */
export function freshness(day, now = new Date(), pc = false) {
  const p = parts(now);
  const tradeDate = p.min >= 17 * 60 ? addDays(p.day, 1) : p.day;            // CME's trading date starts at 18:00 ET the evening before
  const closedNow = !tradingDay(tradeDate);
  if (!day) return { state: 'none', behind: null, label: 'No data file yet', words: 'This hub has no dated data file yet.' };
  let due = tradingDay(p.day) && p.min >= DUE_MIN ? p.day : addDays(p.day, -1);
  for (let k = 0; k < 15 && !tradingDay(due); k++) due = addDays(due, -1);
  let behind = 0;
  for (let d = due, k = 0; d > day && k < 400; d = addDays(d, -1), k++) if (tradingDay(d)) behind++;
  const md = (s) => WD[wday(s)] + ' ' + MON[+s.slice(5, 7) - 1] + ' ' + (+s.slice(8, 10));
  if (behind === 0 && closedNow) return { state: 'closed', behind, label: 'Market closed · ' + md(day), words: 'The futures market is closed right now; this is the latest data.' };
  if (behind === 0) return { state: 'fresh', behind, label: 'Up to date · ' + md(day), words: 'The data is from the latest session.' };
  if (behind === 1) return { state: 'aging', behind, label: (pc ? 'Bars to ' : 'Data to ') + md(day).slice(4), words: 'One session newer than this data has finished; the nightly update brings it.' };
  return { state: 'stale', behind, label: (pc ? 'Bars to ' : 'Data to ') + md(day).slice(4) + (pc ? ', waiting for the PC' : ''), words: 'The newest day in this data is ' + md(day) + ', ' + behind + ' sessions back.' + (pc ? ' The bars come from the trading PC; they catch up when it is on again.' : '') };
}

/** 'how right it has been' for one graded hub: totals over the graded days in scores.json, the last graded session from today_grade */
export function score(scores, today, gid) {
  let right = 0, calls = 0, days = 0;
  for (const d of (scores && scores.days) || []) {
    const v = d && d.hubs && d.hubs[gid];
    if (Array.isArray(v) && v[1] > 0) { right += +v[0] || 0; calls += +v[1] || 0; days++; }
  }
  if (!calls) return null;
  const tg = today && Array.isArray(today.hubs) ? today.hubs.find((h) => h && h.id === gid && h.calls > 0) : null;
  return { right, calls, days, last: tg ? { day: today.day, right: tg.right, calls: tg.calls, items: (tg.items || []).slice(0, 6) } : null };
}

async function get(url) { try { const r = await fetch(url, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (e) { return null; } }
const el = (tag, cls, text) => { const e = DOC.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

/** build the strip for hub `id`; on a hub with the plain-words card it sits at the top of the card, on the Scout it floats */
export async function strip(id) {
  const cfg = STRIP_HUBS[id];
  if (!cfg || W.HUB_STRIP) return null;
  W.HUB_STRIP = { id, ready: false };
  const files = await Promise.all(cfg.files.map((f) => get(ROOT + f)));
  const [scores, today] = cfg.grade ? await Promise.all([get(ROOT + 'nq/hubs/scores.json'), get(ROOT + 'nq/hubs/today_grade.json')]) : [null, null];
  let day = null, head = null;
  for (const j of files) { if (!day) day = fileDay(j); if (!head && j && typeof j.headline === 'string') head = sayHead(stripSafe(j.headline)); }
  const one = W.HUB && W.HUB.one;
  if (head && one && head.replace(/\W/g, '') === String(one).replace(/\W/g, '')) head = null;      // the same words are already under the title
  if (cfg.quiet) head = null;
  const fr = freshness(day, new Date(), PC.has(id));
  const sc = cfg.grade ? score(scores, today, cfg.grade) : null;

  const box = el('div', 'hub-strip'); box.setAttribute('role', 'group'); box.setAttribute('aria-label', 'About this data');
  const row = el('div', 'hub-strip-row');
  const f = el('span', 'hub-fresh is-' + fr.state); f.title = fr.words;
  f.append(el('i'), el('span', '', fr.label)); f.querySelector('i').setAttribute('aria-hidden', 'true');
  row.appendChild(f);
  let list = null;
  if (sc) {
    const b = el('button', 'hub-right'); b.type = 'button';
    b.append(el('b', '', 'Right ' + sc.right + ' of ' + sc.calls), el('span', '', ' · last ' + sc.days + (sc.days === 1 ? ' day' : ' days')));
    b.setAttribute('aria-label', 'How right it has been: ' + sc.right + ' of ' + sc.calls + ' ' + cfg.calls + ' right over the last ' + sc.days + ' graded days. Tap for the last session.');
    b.setAttribute('aria-expanded', 'false');
    list = el('div', 'hub-right-list'); list.hidden = true; list.id = 'hubRightList'; b.setAttribute('aria-controls', list.id);
    list.appendChild(el('p', 'hub-right-k', 'How right it has been: ' + Math.round(sc.right / sc.calls * 100) + '% of ' + cfg.calls + ' (only calls that beat a plain guess are graded)'));
    if (sc.last) {
      const ld = sc.last.day ? fileDayLabel(sc.last.day) : 'the last session';
      list.appendChild(el('p', 'hub-right-h', 'Last graded session, ' + ld + ': ' + sc.last.right + ' of ' + sc.last.calls + ' right'));
      const ul = el('ul');
      for (const it of sc.last.items) {
        const nm = stripSafe(it && it.name); if (!nm) continue;
        const li = el('li', it.hit ? 'is-hit' : 'is-miss');
        li.append(el('b', '', it.hit ? 'Right' : 'Missed'), el('span', '', nm));
        const c = stripSafe(it.call), g = stripSafe(it.got);
        if (c || g) li.appendChild(el('em', '', (c ? 'called ' + c : '') + (c && g ? ', ' : '') + (g ? 'got ' + g : '')));
        ul.appendChild(li);
      }
      if (ul.childNodes.length) list.appendChild(ul);
    }
    b.addEventListener('click', () => { const on = list.hidden; list.hidden = !on; b.setAttribute('aria-expanded', String(on)); box.classList.toggle('is-open', on); });
    row.appendChild(b);
  }
  box.appendChild(row);
  if (list) box.appendChild(list);
  let mean = null;
  if (head) {
    mean = el('p', 'hub-means'); mean.append(el('b', '', 'What it means'), DOC.createTextNode(' ' + head));
    mean.addEventListener('click', () => mean.classList.toggle('is-open'));
    box.appendChild(mean);
  }
  const card = DOC.querySelector('.hub-card'), where = DOC.querySelector('.hub-top .hub-where');
  if (card) {
    card.insertBefore(box, card.firstChild);
    const after = card.querySelector('.hub-one') || card.querySelector('.hub-row');      // team-1225: the title keeps its place when the sheet opens
    if (mean && after) after.after(mean);
  }
  else if (where) {                                                   // the Scout: a slim line in the top bar; the dot opens 'what it means'
    box.classList.add('is-head'); where.appendChild(box);
    if (mean) {
      box.classList.add('has-means'); f.setAttribute('role', 'button'); f.tabIndex = 0; f.setAttribute('aria-expanded', 'false');
      const tog = () => { const on = !box.classList.contains('is-means'); box.classList.toggle('is-means', on); f.setAttribute('aria-expanded', String(on)); };
      f.addEventListener('click', tog); f.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); tog(); } });
      mean.addEventListener('click', () => { box.classList.remove('is-means'); f.setAttribute('aria-expanded', 'false'); });
    }
  } else DOC.body.appendChild(box);
  DOC.body.classList.add('has-strip');
  if (card && where && W.innerWidth < 900 && (fr.state === 'stale' || fr.state === 'aging')) { where.textContent = fr.label; where.title = fr.words; }      // n2-looks-b: said once, calmly, in the top line; the sheet keeps it under More
  W.HUB_STRIP = { id, ready: true, fresh: fr.state, behind: fr.behind, day, label: fr.label, right: sc ? { right: sc.right, calls: sc.calls, days: sc.days } : null, means: head };
  /* a page left open overnight: re-read the dot when it comes back to the front (no timer) */
  DOC.addEventListener('visibilitychange', () => {
    if (DOC.hidden) return;
    const n = freshness(day, new Date(), PC.has(id)); if (n.state === W.HUB_STRIP.fresh) return;
    f.className = 'hub-fresh is-' + n.state; f.title = n.words; f.lastChild.textContent = n.label; W.HUB_STRIP.fresh = n.state;
  });
  return W.HUB_STRIP;
}
function fileDayLabel(s) { const d = dataDay(s); return d ? WD[wday(d)] + ' ' + MON[+d.slice(5, 7) - 1] + ' ' + (+d.slice(8, 10)) : 'the last session'; }

/* the Scout (no hub runtime, no #hubGl): the strip starts by itself */
if (DOC && !DOC.getElementById('hubGl') && /\/scout\.html$/.test(location.pathname)) strip('scout');
