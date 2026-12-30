/* "BRIEF ME" and the three questions of the JARVIS home screen (home wave 12-25). No DOM: the words only, from the SAME read of the site's
 * files JARVIS answers from (jarvis/now.js world() + night(): the accounts' last report, the plan by date, the news, the decisions) and the
 * page's live model (ren-live.js) while the PC talks. Every number has a file behind it; no file = the line is left out, never guessed.
 *   briefOf(W, night, M, tasks) -> { lines: [{ k, cap, say }], secs, from }   about 20 seconds out loud: LIMIT words at most, the first lines matter most
 *   headOf(W, night, M) -> { line, sub } | null      the one sentence over the rings (null = the live greeting stays)
 *   questionsOf(W, night, asked) -> [{ q, why }]     three, the most pressing first; one he already asked makes room for the next
 * He is never told to arm, start the bot, change a size or place an order: every line goes through now.js safe(). Test: tests/test_jarvis_brief.mjs. */
import { safe, dayName, needs, botStart } from '../jarvis/now.js?v=10';
export const WPS = 2.75, LIMIT = 56;                                   // words a second at JARVIS's pace; 56 words = 20 seconds
const arr = (x) => (Array.isArray(x) ? x : []), num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const usd = (v) => (num(v) == null ? '' : '$' + Math.round(Math.abs(v)).toLocaleString('en-US'));
const DAYS = { Sun: 'Sunday', Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday', Sat: 'Saturday' };
const MON = { Jan: 'January', Feb: 'February', Mar: 'March', Apr: 'April', Jun: 'June', Jul: 'July', Aug: 'August', Sep: 'September', Oct: 'October', Nov: 'November', Dec: 'December' };
/** the caption -> what is said: "Mon Dec 28" in full, "#2" as "number 2", no "ET" */
export const aloud = (t) => String(t || '').replace(/\b(Sun|Mon|Tue|Wed|Thu|Fri|Sat) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d)/g, (_, d, m, n) => `${DAYS[d]}, ${MON[m] || m} ${n}`)
  .replace(/#(\d)/g, 'number $1').replace(/\b([AP])M ET\b/g, '$1M').replace(/:00 ([AP]M)/g, ' $1');
export const words = (t) => String(t || '').split(/\s+/).filter(Boolean).length;
const hm = (s) => { const m = /^(\d{1,2}):(\d{2})$/.exec(String(s || '')); return m ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? 'AM' : 'PM'} ET` : ''; };
const gap = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
const cut = (t, n) => { t = String(t || '').trim(); if (t.length <= n) return t; const s = t.slice(0, n), i = s.lastIndexOf(' '); return (i > n * 0.6 ? s.slice(0, i) : s).replace(/[,;:.\s]+$/, '') + '…'; };
const news = (t) => String(t || '').replace(/\s*\(.*\)\s*$/, '').replace(/^FOMC minutes/, 'Fed minutes');
export const tight = (W) => arr(W && W.rows).filter((r) => num(r.room) != null && r.max).sort((a, b) => a.room / a.max - b.room / b.max)[0] || null;
const atlas = (W) => arr(W && W.rows).find((r) => r.key === 'atlas') || null;
const hmOf = (t) => { const m = /(\d{1,2}):(\d\d) ([AP])M/.exec(String(t || '')); return m ? `${String(+m[1] % 12 + (m[3] === 'P' ? 12 : 0)).padStart(2, '0')}:${m[2]}` : ''; };
const etHm = (ms) => (num(ms) == null ? '' : new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(ms)));
/** the next dated thing that is HIS (goals.json week without "auto", then the 7-day clocks): { date, day, t } in the words now.js allows.
 *  12-26: a deadline whose hour has passed is not "next" any more ("Needs the bot on before 3:15 PM" stood there all Monday evening); then the next clock is */
/** a clock without a date (the plan's own words "Last day Tue Dec 29: ...") gets it from its day */
const dated = (W, c) => { if (c.date) return c; let d = W.today; for (let i = 0; i < 14; i++, d = dayAfter(d)) if (dayName(d) === c.day) return { ...c, date: d }; return c; };
export function nextHis(W, night) {
  if (!W) return null;
  const clocks = arr(W.clock).map((c) => dated(W, c)), now = etHm(W.t), over = (date, cut) => date === W.today && !!now && now >= cut, cutOf = (w) => (/\bbefore (\d{1,2}:\d\d [AP]M ET)/.exec(String(w.what)) || [])[1] || '';
  const w = arr(W && W.week).find((x) => !x.auto && x.date >= W.today && !over(x.date, hmOf(cutOf(x)) || '99')), k = clocks.find((c) => c.date && !over(c.date, '16:00') && !(w && w.date <= c.date) && !arr(W.week).some((x) => x.date === c.date && over(x.date, hmOf(cutOf(x)) || '99')));
  if (k) return { date: k.date, day: k.day, t: '', clock: k, by: '', ms: W.t, keep: true };
  if (!w) return null;
  const day = dayName(w.date), d = arr(night && night.dates).find((x) => x.day === day), c = clocks.find((x) => x.date === w.date);
  return { date: w.date, day, t: d ? d.t : '', clock: c || null, by: cutOf(w), ms: W.t, keep: /7 days|keep-alive/i.test(`${w.what} ${w.why}`) };
}
/** his Planner tasks due on that day (this phone only); a page can hand them in as W.tomorrow */
function dueOn(day) { try { const l = JSON.parse((typeof localStorage !== 'undefined' && localStorage.getItem('ren.planner.tasks')) || '[]'); return arr(l).filter((x) => x && x.text && !x.done && x.due === day).map((x) => String(x.text).slice(0, 80)); } catch (_) { return []; } }
const dayAfter = (d) => { const x = new Date(d + 'T12:00:00Z'); x.setUTCDate(x.getUTCDate() + 1); return x.toISOString().slice(0, 10); };

/** the wave's shared words: the BOT has to be on by then (the keep-alive itself trades later) */
const botOn = (n) => (n.by ? botStart(n.by, n.date, n.ms).line : 'Needs the bot on.'), due = (n) => `${needs(n.clock)} ${botOn(n)}`;

export function briefOf(W, night, M, tasks) {
  if (!W || (!arr(W.rows).length && !arr(W.week).length)) return null;
  const L = [], add = (k, cap, say) => { const c = safe(cap).trim(); if (c) L.push({ k, cap: c, say: aloud(say ? safe(say) : c) }); };
  if (W.acct) {
    const open = arr(M && M.trades).filter((t) => t && t.open).length, today = M && M.today && M.today.text && M.today.text !== '-' ? M.today.text : '';
    add('Right now', `${open ? `${open} trade${open > 1 ? 's' : ''} open.` : 'No open trade.'}${today ? ` Today so far: ${today}.` : ''}${W.paused ? ` Trading is paused until ${W.pause.label}.` : ''}`);
  } else if (W.isOff || W.paused) add('Right now', `${W.isOff ? 'The bots are off, by your choice.' : ''}${W.paused ? ` Trading is paused until ${W.pause.label}.` : ''}`);
  else if (night && night.asOf) add('Right now', `The PC is quiet. Its last report is from ${night.asOf}.`);
  const n = nextHis(W, night), a = atlas(W), t = tight(W), tk = arr(tasks).filter(Boolean);
  if (n && n.clock) add(n.date === W.today ? 'Today' : 'Next for you', due(n));
  else if (n && n.t) add(n.date === W.today ? 'Today' : 'Next for you', `${n.date === W.today ? '' : n.day + ', '}${n.date === W.today ? n.t : n.t.charAt(0).toLowerCase() + n.t.slice(1)}.`.replace(/([.?])\.$/, '$1'));
  if (etHm(W.t) >= '18:00') { const tm = arr(W.tomorrow).length ? arr(W.tomorrow) : dueOn(dayAfter(W.today)); if (tm.length) add('Tomorrow', `First: ${cut(tm[0], 60)}.${tm.length > 1 ? ` Then ${tm.length - 1} more.` : ''}`); }      // in the evening the next day matters more than the rest of this one
  if (a && num(a.go) != null) add('First payout', a.go > 0 ? `ATLAS is ${usd(a.go)} away from it.` : 'ATLAS is there: you can ask for it now.', a.go > 0 ? `ATLAS is ${usd(a.go)} away from its first payout.` : '');
  if (t) add('Tightest account', `${t.name}: ${usd(t.room)} of room left.`);
  if (tk.length) add('Your planner', `${tk.length === 1 ? 'One thing' : tk.length + ' things'} today: ${cut(tk.slice(0, 2).join(', '), 60)}.`);
  const e = arr(W.news).find((x) => x.date >= W.today); if (e) add('Next big news', `${news(e.title)}, ${e.date === W.today ? 'today' : dayName(e.date)}, ${hm(e.time)}.`);
  let sum = 0; const lines = L.filter((x) => { const c = words(x.say); if (sum + c > LIMIT) return false; sum += c; return true; });   // the short version when there is a lot
  return lines.length ? { lines, secs: Math.round(sum / WPS + lines.length * 0.35), from: W.acct ? 'The PC, live' : [night && night.goalsOf, night && night.asOf && arr(W.rows).length ? `the PC's last report, ${night.asOf}` : ''].filter(Boolean).join(' · ') } : null;
}

export function headOf(W, night, M) {
  if (!W || !(W.isOff || W.paused) || arr(M && M.trades).some((t) => t && t.open)) return null;
  const n = nextHis(W, night), sub = [W.paused ? `Trading is paused until ${W.pause.label}.` : '', W.isOff ? 'The bots are off, by your choice.' : ''].filter(Boolean).join(' ');
  if (!n) return arr(W.week).length ? { line: 'Nothing is due this week.', sub } : null;
  const d = gap(W.today, n.date);
  if (d === 0) return { line: n.keep ? 'Today keeps your accounts alive.' : 'One thing is due today.', sub: n.clock ? due(n) : safe(n.t ? n.t + '.' : sub) };
  return { line: d === 1 ? 'One thing is due tomorrow.' : `Nothing is due until ${d < 7 ? DAYS[n.day.slice(0, 3)] : n.day}.`, sub: n.clock ? due(n) : sub };
}

export function questionsOf(W, night, asked) {
  const Q = [], add = (w, q, why) => { if (why) Q.push({ w, q, why: safe(why) }); }, done = arr(asked).map((x) => String(x).toLowerCase());
  if (W) {
    const n = nextHis(W, night), t = tight(W), a = atlas(W), e = arr(W.news).find((x) => x.date >= W.today), dc = night && night.dec;
    if (n && n.keep) { const d = gap(W.today, n.date); add(d <= 1 ? 100 : d <= 4 ? 80 : 40, n.clock ? d === 0 ? 'Which accounts need their keep-alive today?' : `Which accounts need a trade ${d < 7 ? 'by ' + DAYS[n.day.slice(0, 3)] : 'by ' + n.day}?` : 'When is the next keep-alive?', n.clock ? botOn(n) : `${d === 0 ? 'Today' : d === 1 ? 'Tomorrow' : n.day} is the last day for some of them`); }
    if (t) { const f = t.room / t.max; add(f < 0.15 ? 95 : f < 0.35 ? 70 : 25, `Is ${t.name} in danger?`, `${usd(t.room)} of its ${usd(t.max)} room is left`); }
    if (dc && dc.q) add(60, 'What is waiting on me?', dc.n > 1 ? `${dc.n} yes-or-no decisions` : 'One yes-or-no decision');
    if (W.paused) add(50, 'When does trading come back?', `Paused until ${W.pause.label}`);
    if (e && gap(W.today, e.date) <= 1) add(75, "What's on this week?", `${news(e.title)}, ${e.date === W.today ? 'today' : 'tomorrow'}, ${hm(e.time)}`);
    if (a && num(a.go) != null) add(a.go <= 0 ? 98 : a.go < 300 ? 72 : 45, 'How close is ATLAS to payout?', a.go > 0 ? `${usd(a.go)} to go` : 'It is there');
    const h = +etHm(W.t).slice(0, 2), wd = new Date(W.today + 'T12:00:00Z').getUTCDay();
    if (h >= 18) add(58, 'Wrap up my day', 'What got done, and what is first tomorrow'); if (wd === 0 || (wd === 6 && h >= 12)) add(56, 'How was my week?', 'The result and what is coming');
    if (arr(W.rows).length) add(20, 'How are my accounts?', `${W.rows.length} accounts${night && night.asOf && !W.acct ? `, last report ${night.asOf}` : ''}`);
    if (e) add(10, "What's on this week?", `${news(e.title)}, ${dayName(e.date)}`);
  }
  add(5, 'What should I do today?', 'From your plan and your planner'); add(4, 'Is the PC OK?', 'The bot light, checked now'); add(3, 'How are my accounts?', 'Balance, room and what is left to pass');
  Q.sort((x, y) => y.w - x.w); const seen = {}, all = Q.filter((x) => !seen[x.q] && (seen[x.q] = 1));
  const fresh = all.filter((x) => !done.includes(x.q.toLowerCase())); return fresh.concat(all.filter((x) => !fresh.includes(x))).slice(0, 3).map(({ q, why }) => ({ q, why }));
}
