// The words of the Data home screen (h-data 2026-12-25), pure: files in, plain sentences out (node tests: tests/test_data_home.py). No fetch, no DOM.
// A file that is missing or has no number gives no sentence; nothing is ever made up. Every number is NQ points unless it says otherwise.
const num = (v) => (typeof v === 'number' && isFinite(v) ? v : null);
const n0 = (v) => Math.round(v).toLocaleString('en-US');
const WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const utc = (d) => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10));
const isDay = (d) => /^\d{4}-\d{2}-\d{2}/.test(d || '');
export const weekday = (d) => WD[new Date(utc(d)).getUTCDay()];
export const nice = (d) => `${weekday(d).slice(0, 3)} ${MO[+d.slice(5, 7) - 1]} ${+d.slice(8, 10)}`;
export const gap = (a, b) => Math.round((utc(b) - utc(a)) / 864e5);
const clock = (m) => `${Math.floor(m / 60) % 12 || 12}:${String(m % 60).padStart(2, '0')} ${m >= 720 ? 'PM' : 'AM'}`;
const hm = (s) => { const m = /^(\d{1,2}):(\d{2})/.exec(s || ''); return m ? clock(+m[1] * 60 + +m[2]) + ' ET' : ''; };
const pts = (v) => `${n0(v)} point${Math.round(v) === 1 ? '' : 's'}`;
const plain = (t) => String(t || '').replace(/\s*\(.*\)$/, '').replace(/^FOMC\b/, 'Fed').replace(/^Non-Farm Payrolls$/, 'Jobs report');

/** one session of threads.json as words: { k: the day, ago, line, sub } (k = how many sessions ago) */
export function dayWords(s, k) {
  const r = s.h - s.l, m = s.c - s.o, part = s.end < 1015, early = part && k > 0;
  return {
    k: `${weekday(s.d)}, ${nice(s.d).slice(4)}`,
    ago: k === 0 ? 'Newest on file' : k === 1 ? 'One session earlier' : `${k} sessions earlier`,
    // the result first (open to last price), the range second
    line: Math.round(m) === 0 ? 'NQ ended where it opened.' : `NQ ${m > 0 ? 'rose' : 'fell'} ${pts(Math.abs(m))}.`,
    sub: part && !early ? `From its open to ${clock(s.end)} ET, the last bar on file. High to low: ${pts(r)}.`
      : `${early ? `From its open to ${clock(s.end)} ET, when it stopped` : 'From open to close'}. High to low: ${pts(r)}, busiest at ${clock(s.top)} ET.`,
  };
}

/** the next big release that is still ahead, from news_week.json; now = { day, min } in ET */
export const nextRelease = (news, now) => releases(news, now)[0] || null;
function releases(news, now) {
  return ((news && news.events) || []).filter((e) => e && e.impact === 'high' && isDay(e.date) && (e.date > now.day || (e.date === now.day && (!e.time || +e.time.slice(0, 2) * 60 + +e.time.slice(3, 5) > now.min))))
    .sort((a, b) => (a.date + a.time < b.date + b.time ? -1 : 1));
}
const inDays = (n) => (n <= 0 ? 'today' : n === 1 ? 'tomorrow' : `in ${n} days`);

/** the one next thing: { href, b, s, soon }; soon = today or tomorrow. The usual first hour only where events.json has one for that release */
export function nextThing(f, now) {
  const e = nextRelease(f.news, now);
  if (e) {
    const n = gap(now.day, e.date), ev = ((f.events && f.events.events) || []).find((x) => x.date === e.date && x.time === e.time && x.react && x.impact === 'high'), m = ev && num(((f.events.reactions || {})[ev.react] || {}).m60);
    return { href: 'hubs/calendar.html', soon: n <= 1, b: `${plain(e.title)} ${inDays(n)}`, s: `${nice(e.date)}${e.time ? ', ' + hm(e.time) : ''}${m ? `. NQ's usual first hour: ${pts(m)}, $${n0(m * 2)} on one micro` : ''}` };
  }
  return { href: 'hubs/terrain.html', soon: false, b: 'Walk the newest NQ sessions', s: 'The last days as a 3D landscape, with the range to expect next.' };
}

/** the ONE live fact of each hub: { terrain: 'text', ... }; a hub without a number is left out and its tile keeps its plain line */
export function hubFacts(f, now) {
  const o = {}, put = (k, fn) => { try { const t = fn(); if (t) o[k] = t; } catch (e) { /* the tile keeps its line */ } };
  put('terrain', () => { const l = f.terrain.latest; return num(l.range) && `${weekday(l.d)} moved ${pts(l.range)}`; });
  put('vol', () => { const v = f.vol.latest.vxn; return num(v[1]) && `VXN ${v[1].toFixed(1)}, ${f.vol.level.word}, ${nice(v[0])}`; });
  put('calendar', () => { const e = releases(f.news, now)[1]; return e && `Then ${plain(e.title)}, ${nice(e.date).slice(4)}`; });   // the first one has its own row on the page
  put('brain', () => { const c = f.research.counts; return num(c.kept) != null && `${n0(c.kept)} ideas kept, ${n0(c.rejected)} rejected`; });
  put('liquidity', () => { const d = f.liquidity.today.find((x) => x.k === 'Draw').v, m = /to ([\d,.]+).*?(\d+)%/.exec(d); return m && `${n0(+m[1].replace(/,/g, ''))} is the likeliest visit, ${m[2]}%`; });
  put('gamma', () => { const g = f.gamma.last; return num(g.gex) != null && `${g.gex >= 0 ? 'Positive' : 'Negative'}, ${f.gamma.streak.days} day${f.gamma.streak.days === 1 ? '' : 's'} in a row`; });
  put('twins', () => { const v = f.twins.verdict; return num(v.n) && `${v.up} of ${v.n} look-alike days rose next`; });
  put('scout', () => { const s = Object.values(f.crawler.sources), ok = s.filter((x) => /^ok/.test(x)).length; return s.length && `${ok} of ${s.length} sources read, ${nice(f.crawler.asof)}`; });
  put('earnings', () => { const n = f.earnings.summary.next; return isDay(n.d) && `${n.tick} next, ${n.label === 'expected' ? 'around ' : ''}${nice(n.d).slice(4)}`; });
  put('rates', () => { const s = f.rates.summary; return num(s.y10) && `10-year at ${s.y10.toFixed(2)}%, ${nice(s.d)}`; });
  return o;
}

/** what this phone remembers of a visit (small, plain values, never an account number) */
export function snapshot(f, now) {
  const s = {}, put = (k, fn) => { try { const v = fn(); if (v != null) s[k] = v; } catch (e) { /* left out */ } };
  put('nq', () => { const l = f.threads.days[f.threads.days.length - 1]; return { d: l.d, c: l.c, end: l.end }; });
  put('exp', () => num(f.terrain.expected.pts));
  put('gex', () => num(f.gamma.last.gex));
  put('rel', () => { const e = nextRelease(f.news, now); return e && `${e.date} ${e.title}`; });
  put('seen', () => f.crawler.memory.map((m) => m.first).filter(isDay).sort().pop());
  put('notes', () => num(f.brain.graph.notes));
  return s;
}
/** first look on this phone: the same facts as they stood one session earlier, all from the files */
export function sessionBefore(f) {
  const s = {}, put = (k, fn) => { try { const v = fn(); if (v != null) s[k] = v; } catch (e) { /* left out */ } };
  put('nq', () => { const l = f.threads.days[f.threads.days.length - 2]; return { d: l.d, c: l.c, end: l.end }; });
  put('exp', () => num(f.terrain.band[f.terrain.band.length - 1].pts));
  put('gex', () => { const r = f.gamma.rows; return num(r[r.length - 2][1]); });
  return s;
}
/** at most three lines, the most useful first: [{ id, href, b, s, em, tone }] */
export function changes(was, f, now) {
  const is = snapshot(f, now), out = [];
  if (was.nq && is.nq && (is.nq.d > was.nq.d || (is.nq.d === was.nq.d && is.nq.end > was.nq.end))) {
    // from the first new session's own open (6 PM the evening before) to the last price: the same number the Trading page gives for that session
    const add = f.threads.days.filter((x) => x.d > was.nq.d), n = add.length, from = n ? add[0].o : was.nq.c, m = is.nq.c - from;
    out.push({ id: 'nq', href: 'hubs/terrain.html', b: n > 1 ? `${n} new NQ sessions` : n === 1 ? `${weekday(is.nq.d)}'s NQ session is in` : 'New bars for the same session', s: `From ${n0(from)} to ${n0(is.nq.c)}`, em: `${m > 0 ? '+' : m < 0 ? '\u2212' : ''}${n0(Math.abs(m))} pts`, tone: m > 0 ? 'good' : m < 0 ? 'bad' : '' });
  }
  if (num(was.gex) != null && num(is.gex) != null && (was.gex < 0) !== (is.gex < 0)) out.push({ id: 'gex', href: 'hubs/gamma.html', b: `Dealer gamma turned ${is.gex < 0 ? 'negative' : 'positive'}`, s: is.gex < 0 ? 'Dealers now push moves further' : 'Dealers now calm the moves', em: '' });
  if (num(was.exp) && num(is.exp) && Math.abs(is.exp / was.exp - 1) >= .05) out.push({ id: 'exp', href: 'hubs/vol.html', b: `NQ's expected day ${is.exp < was.exp ? 'shrank' : 'grew'}`, s: `Options price ±${n0(is.exp)} points, it was ±${n0(was.exp)}`, em: `${is.exp > was.exp ? '+' : '\u2212'}${Math.abs(Math.round((is.exp / was.exp - 1) * 100))}%` });
  if (was.rel && is.rel && is.rel !== was.rel) out.push({ id: 'rel', href: 'hubs/calendar.html', b: `Next up: ${plain(is.rel.slice(11))}`, s: `${nice(is.rel)}. ${plain(was.rel.slice(11))} is behind us`, em: '' });
  if (was.seen && is.seen && is.seen > was.seen) { const m = f.crawler.memory.filter((x) => x.first > was.seen); out.push({ id: 'seen', href: 'hubs/scout.html', b: `Scout found ${m.length} new thing${m.length === 1 ? '' : 's'}`, s: String(m[0].t), em: '' }); }
  if (num(was.notes) && num(is.notes) && is.notes > was.notes) out.push({ id: 'notes', href: 'graph.html', b: `${n0(is.notes - was.notes)} new note${is.notes - was.notes === 1 ? '' : 's'} in the brain`, s: `${n0(is.notes)} in all, linked`, em: '' });
  return out.slice(0, 3);
}

/** NQ in numbers: marketday.js facts as rows { k, v, s } (the release is the page's own row), then how the last day's forecasts did */
export function numberRows(facts, grade) {
  const out = facts.filter((x) => !/^[A-Z][a-z]{2} \d{1,2}$/.test(x.v)).map((x) => {
    if (!/per MNQ$/.test(x.k)) return { k: x.k, v: x.v, s: x.when };
    const [what, ...rest] = String(x.when).split(', '); return { k: what === 'one-day move' ? 'Expected one-day move' : what, v: x.v, s: [x.k, ...rest].join(', ') };
  });
  if (grade && num(grade.right) != null && num(grade.calls) && isDay(grade.day)) out.push({ k: 'Day forecasts right', v: `${grade.right} of ${grade.calls}`, s: `${nice(grade.day)}. Up or down is never forecast` });
  return out;
}
