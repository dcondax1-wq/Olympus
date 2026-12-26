// "THE THREE THAT MATTER TODAY" (lane d-wall 12-26): which data hubs deserve him now, and why. Pure: no DOM, no fetch, so node can test it.
// In: nq/hubs/wall.json (tools/hubs/wall_build.py writes the signals), the New York clock, what this phone opened today.
// A reason is one of three things: something with a time that is coming, something out of its usual range, or the hour of the week a hub is for.
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const num = (d) => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)) / 864e5, mins = (t) => +t.slice(0, 2) * 60 + +t.slice(3, 5);
export const nice = (d) => `${MON[+d.slice(5, 7) - 1]} ${+d.slice(8, 10)}`;
export const clock = (t) => { const h = +t.slice(0, 2), m = t.slice(3, 5); return `${h % 12 || 12}${m === '00' ? '' : ':' + m} ${h < 12 ? 'AM' : 'PM'}`; };
/** the New York day, minute and weekday (0 = Monday) of a moment */
export function etNow(ms = Date.now()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(ms).map((x) => [x.type, x.value]));
  const day = `${p.year}-${p.month}-${p.day}`; return { day, min: +p.hour * 60 + +p.minute, wd: (new Date(day + 'T12:00:00Z').getUTCDay() + 6) % 7 };
}
/** "at 2 PM today", "tomorrow", "in 4 days", "on Jan 27" */
export function inWords(at, now) {
  const n = num(at) - num(now.day), t = clock(at.slice(11, 16));
  if (n === 0) { const m = mins(at.slice(11, 16)) - now.min; return m <= 90 ? `in ${m} minute${m === 1 ? '' : 's'}` : `today at ${t}`; }
  return n === 1 ? `tomorrow at ${t}` : n <= 9 ? `in ${n} days` : `on ${nice(at)}`;
}
/** what a signal is worth now, in words, or null when it is over */
export function read(sig, now) {
  if (sig.at) {
    const n = num(sig.at) - num(now.day); if (n < 0 || (n === 0 && mins(sig.at.slice(11, 16)) < now.min)) return null;
    const s = sig.base - (sig.k || 8) * n; return s > 0 ? { s, kind: 'soon', why: sig.t.replace('{in}', inWords(sig.at, now)) } : null;
  }
  if (sig.wd) return sig.wd.includes(now.wd) && now.min >= mins(sig.a) && now.min <= mins(sig.b) ? { s: sig.s, kind: 'hour', why: sig.t } : null;
  if (!sig.t) return null;
  const age = sig.d ? Math.max(0, num(now.day) - num(sig.d) - 1) : 0, s = sig.s - 6 * age; return s > 0 ? { s, kind: sig.s >= 60 ? 'odd' : 'data', why: sig.t, d: sig.d } : null;
}
export const isNew = (h, now, days = 7) => !!h.added && num(now.day) - num(h.added) < days;
/** the best reason a hub has now; a hub with none still says its fact, last in line */
export function reason(h, now) {
  const r = (h.sig || []).map((x) => read(x, now)).filter(Boolean).sort((a, b) => b.s - a.s)[0];
  if (r && r.s >= 20) return r;
  if (isNew(h, now, 3)) return { s: 44, kind: 'new', why: h.fact || h.line };
  return { s: h.fact ? 12 : 6, kind: 'fact', why: h.fact || h.line, d: h.d };
}
/** three hubs, never two from the same shelf; one he opened today steps back. seen = { hubId: 'YYYY-MM-DD' } */
export function three(wall, now, seen = {}) {
  const all = wall.hubs.map((h, i) => { const r = reason(h, now); return { hub: h, ...r, s: r.s - (seen[h.id] === now.day ? 25 : 0), i }; }).sort((a, b) => b.s - a.s || a.i - b.i), out = [];
  for (const x of all) if (out.length < 3 && !out.some((y) => y.hub.shelf === x.hub.shelf)) out.push(x);
  return out;
}
/** what is still ahead, by day: [{ day: '2026-12-28', word: 'Mon, Dec 28', list }]; today and tomorrow are called that */
export function ahead(soon, now, days = 21) {
  const out = [];
  for (const x of soon || []) {
    const day = x.at.slice(0, 10), n = num(day) - num(now.day); if (n < 0 || n > days || (n === 0 && !x.all && mins(x.at.slice(11, 16)) < now.min)) continue;
    let g = out[out.length - 1]; if (!g || g.day !== day) out.push(g = { day, word: n === 0 ? 'Today' : n === 1 ? 'Tomorrow' : `${DAYS[new Date(day + 'T12:00:00Z').getUTCDay()].slice(0, 3)}, ${nice(day)}`, list: [] });
    g.list.push(x);
  }
  return out;
}
/** the next dated thing of a hub, for its tile: "Fed minutes, Wed Dec 30" */
export function nextUp(h, now) {
  const x = (h.sig || []).filter((s) => s.at && read({ ...s, k: 0 }, now)).sort((a, b) => (a.at < b.at ? -1 : 1))[0];
  return x ? `${x.t.replace(/\s*\{in\}.*/, '')}, ${DAYS[new Date(x.at.slice(0, 10) + 'T12:00:00Z').getUTCDay()].slice(0, 3)} ${nice(x.at)}` : '';
}
