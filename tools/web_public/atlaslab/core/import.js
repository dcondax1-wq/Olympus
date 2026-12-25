// ATLAS Research: his own CSV of 1-minute or 5-minute bars -> session rows, on this phone only (IndexedDB, never uploaded).
//   readCsv(text) -> { bars: [[t, o, h, l, c, v]], step, skipped }      t = UTC epoch seconds, start of the bar
//   toSessions(bars, step, cols, before) -> { rows, thin }              the columns it can make from bars alone; the rest stays null
//   merge(table, kept) -> table                                          his rows fill dates the published table does not have; it wins otherwise
// Same definitions as features.json (ATR = mean true range of the 14 sessions before, 18:00-17:00 ET).
const NY = typeof Intl === 'undefined' ? null : new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
const cache = new Map();
/** [date, minutes after midnight] in New York */
function ny(t) { const h = Math.floor(t / 3600); let off = cache.get(h); if (off === undefined) { const p = {}; for (const x of NY.formatToParts(new Date(h * 3600e3))) p[x.type] = x.value; off = (Date.UTC(+p.year, p.month - 1, +p.day, +p.hour, +p.minute) - h * 3600e3) / 1e3; cache.set(h, off); } const l = t + off; return [Math.floor(l / 86400), Math.floor((l % 86400) / 60)]; }
const iso = (d) => new Date(d * 864e5).toISOString().slice(0, 10);
/** wall-clock New York time -> UTC seconds */
function fromNy(ms) { const s = ms / 1e3; for (const o of [4, 5]) { const t = s + o * 3600, [d, m] = ny(t); if (d * 86400 + m * 60 === Math.floor(s / 60) * 60) return t; } return s + 5 * 3600; }

export function readCsv(text) {
  const lines = String(text).replace(/^\ufeff/, '').split(/\r?\n/).filter((l) => l.trim()); if (lines.length < 3) throw new Error('That file has no bars in it.');
  const sep = [',', ';', '\t'].sort((a, b) => lines[0].split(b).length - lines[0].split(a).length)[0], head = lines[0].split(sep).map((h) => h.trim().toLowerCase().replace(/["<>]/g, '')), named = head.some((h) => /open|close|time|date/.test(h));
  const at = (rx) => head.findIndex((h) => rx.test(h)); let I = { t: at(/^(time|timestamp|datetime|date|ts_event|date.?time)$/), o: at(/^(open|o)$/), h: at(/^(high|h)$/), l: at(/^(low|l)$/), c: at(/^(close|last|c)$/), v: at(/^(volume|vol|v)$/) };
  let clock = named && /^date$/.test(head[I.t] || '') ? at(/^time$/) : -1;
  if (named && /^time$/.test(head[I.t] || '') && at(/^date$/) >= 0) { clock = I.t; I.t = at(/^date$/); }
  if (!named) I = { t: 0, o: 1, h: 2, l: 3, c: 4, v: 5 };
  if ([I.t, I.o, I.h, I.l, I.c].some((i) => i < 0)) throw new Error('I need columns named time, open, high, low and close.');
  const bars = []; let skipped = 0, local = false;
  const time = (s, c) => { s = s.replace(/"/g, '').trim(); if (/^\d{9,11}$/.test(s)) return +s; if (/^\d{12,14}$/.test(s) && !/^20\d{12}$/.test(s)) return Math.floor(+s / 1e3); let m = /^(\d{4})(\d\d)(\d\d) (\d\d)(\d\d)(\d\d)?$/.exec(s); if (m) { local = true; return fromNy(Date.UTC(+m[1], m[2] - 1, +m[3], +m[4], +m[5])); }
    if (c) s += ' ' + c.replace(/"/g, '').trim(); if (/(z|[+-]\d\d:?\d\d)$/i.test(s) && /\d:\d/.test(s)) { const p = Date.parse(s.replace(' ', 'T')); return isFinite(p) ? p / 1e3 : NaN; }
    m = /^(\d{4})-(\d\d?)-(\d\d?)[ T](\d\d?):(\d\d)/.exec(s); const u = m ? null : /^(\d\d?)\/(\d\d?)\/(\d{4})[ T](\d\d?):(\d\d)(?::\d\d)? ?(am|pm)?/i.exec(s); if (u) m = [0, u[3], u[1], u[2], (+u[4] % (u[6] ? 12 : 24)) + (/pm/i.test(u[6] || '') ? 12 : 0), u[5]]; if (!m) return NaN; local = true; return fromNy(Date.UTC(+m[1], m[2] - 1, +m[3], +m[4], +m[5])); };
  for (let i = named ? 1 : 0; i < lines.length; i++) { const p = lines[i].split(sep), t = time(p[I.t] || '', clock >= 0 ? p[clock] : ''), k = [I.o, I.h, I.l, I.c].map((j) => parseFloat((p[j] || '').replace(/"/g, ''))); if (!isFinite(t) || k.some((x) => !(x > 0)) || k[1] < Math.max(k[0], k[3]) || k[2] > Math.min(k[0], k[3])) { skipped++; continue; } bars.push([t, ...k, I.v >= 0 ? parseFloat(p[I.v]) || 0 : 0]); }
  if (bars.length < 50) throw new Error(`Only ${bars.length} readable bars. ${skipped} lines could not be read.`);
  bars.sort((a, b) => a[0] - b[0]); const b2 = bars.filter((b, i) => !i || b[0] !== bars[i - 1][0]), gaps = {}; for (let i = 1; i < b2.length; i++) { const g = b2[i][0] - b2[i - 1][0]; gaps[g] = (gaps[g] || 0) + 1; }
  const step = +Object.keys(gaps).sort((a, b) => gaps[b] - gaps[a])[0]; if (step > 300) throw new Error('These bars are longer than 5 minutes. I need 1-minute or 5-minute bars.');
  return { bars: b2, step, skipped: skipped + (bars.length - b2.length), local };
}

const r4 = (x) => (x == null || !isFinite(x) ? null : Math.round(x * 1e4) / 1e4), mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
export function toSessions(bars, step, cols, before) {
  const days = new Map();
  for (const b of bars) { const [d0, m] = ny(b[0]), d = m >= 1080 ? d0 + 1 : d0, wd = (d + 4) % 7; if (wd === 0 || wd === 6 || (m >= 1020 && m < 1080)) continue; let s = days.get(d); if (!s) days.set(d, (s = [])); s.push([m >= 1080 ? m - 1440 : m, b[1], b[2], b[3], b[4], b[5]]); }
  const out = [], hist = []; let thin = 0; const cut = (s, a, b) => s.filter((k) => k[0] >= a && k[0] < b), hi = (s) => Math.max(...s.map((k) => k[2])), lo = (s) => Math.min(...s.map((k) => k[3])), end = (s) => s[s.length - 1][4];
  for (const [d, s] of [...days].sort((a, b) => a[0] - b[0])) {
    let rth = cut(s, 570, 960); const M = +iso(d).slice(5, 7), D = +iso(d).slice(8), half = ((M === 11 && D > 22 && (d + 4) % 7 === 5) || (M === 12 && D === 24) || (M === 7 && D === 3)) && cut(rth, 800, 960).length < 60 / (step / 60);   // 13:00 close
    if (half) rth = cut(rth, 570, 780);
    if (!rth.length || rth.length < ((half ? 210 : 390) / (step / 60)) * 0.95 || rth[0][0] !== 570) { thin++; continue; }
    const P = hist[hist.length - 1], fresh = P && d - P.d <= 5 ? P : null, H = { d, hi: hi(s), lo: lo(s), c: end(s), rh: hi(rth), rl: lo(rth), ro: rth[0][1], rc: end(rth) }; H.tr = P ? Math.max(H.hi, P.c) - Math.min(H.lo, P.c) : H.hi - H.lo;
    const a = hist.length >= 14 ? mean(hist.slice(-14).map((k) => k.tr)) : null, r = { date: iso(d), dow: (d + 4) % 7, month: M, half_day: half ? 1 : 0 };
    if (a) {
      const o = H.ro, on = cut(s, -360, 570), or5 = cut(rth, 570, 575), or15 = cut(rth, 570, 585), or30 = cut(rth, 570, 600), ib = cut(rth, 570, 630), am = cut(rth, 570, 720), rng = H.rh - H.rl, ret = H.rc - o, x = (v) => v / a;
      Object.assign(r, { atr14_pts: a, or5_ret_atr: x(end(or5) - o), or15_ret_atr: x(end(or15) - o), or15_rng_atr: x(hi(or15) - lo(or15)), or30_ret_atr: x(end(or30) - o), or30_rng_atr: x(hi(or30) - lo(or30)), or30_eff: Math.abs(end(or30) - o) / (hi(or30) - lo(or30)), ib_ret_atr: x(end(ib) - o), ib_rng_atr: x(hi(ib) - lo(ib)), ib_close_loc: (end(ib) - lo(ib)) / (hi(ib) - lo(ib)), am_ret_atr: x(end(am) - o), am_rng_atr: x(hi(am) - lo(am)), am_eff: Math.abs(end(am) - o) / (hi(am) - lo(am)),
        ret_atr: x(ret), ret_pts: ret, ret_pct: ret / o * 100, abs_ret_atr: x(Math.abs(ret)), up: ret > 0 ? 1 : 0, rth_rng_atr: x(rng), rth_rng_pts: rng, rth_eff: Math.abs(ret) / rng, close_loc: (H.rc - H.rl) / rng, big_day: Math.abs(ret) >= 0.8 * a ? 1 : 0, mfe_up_atr: x(H.rh - o), mfe_dn_atr: x(o - H.rl), rest1000_atr: x(H.rc - end(or30)), rest1030_atr: x(H.rc - end(ib)), pm_ret_atr: half ? null : x(H.rc - cut(rth, 720, 960)[0][1]), last_hr_atr: half ? null : x(H.rc - cut(rth, 900, 960)[0][1]), hi_min: Math.floor((rth.find((k) => k[2] === H.rh)[0] - 570) / 5) * 5, lo_min: Math.floor((rth.find((k) => k[3] === H.rl)[0] - 570) / 5) * 5, px_open: o,
        reversal_day: Math.abs(end(ib) - o) >= 0.15 * a && (end(ib) - o) * ret < 0 ? 1 : 0 });
      if (on.length > 100 / (step / 60)) { const oh = hi(on), ol = lo(on); Object.assign(r, { on_rng_atr: x(oh - ol), on_ret_atr: x(end(on) - on[0][1]), on_eff: Math.abs(end(on) - on[0][1]) / (oh - ol), open_loc: Math.min(1, Math.max(0, (o - ol) / (oh - ol))), or30_took_onh: hi(or30) > oh ? 1 : 0, or30_took_onl: lo(or30) < ol ? 1 : 0 }); if (fresh) Object.assign(r, { on_took_pdh: oh > fresh.rh ? 1 : 0, on_took_pdl: ol < fresh.rl ? 1 : 0 }); }
      if (hist.length >= 20) r.trend_day = r.rth_eff >= 0.6 && rng >= hist.slice(-20).map((k) => k.rh - k.rl).sort((p, q) => p - q).slice(9, 11).reduce((p, q) => p + q, 0) / 2 ? 1 : 0;
      if (fresh) { const g = o - fresh.rc; Object.assign(r, { gap_atr: x(g), gap_pct: g / fresh.rc * 100, cc_ret_pct: (H.rc / fresh.rc - 1) * 100, open_vs_prev: o > fresh.rh ? 1 : o < fresh.rl ? -1 : 0, took_pdh: H.rh >= fresh.rh ? 1 : 0, took_pdl: H.rl <= fresh.rl ? 1 : 0, prev_close_loc: (fresh.rc - fresh.rl) / (fresh.rh - fresh.rl), prev_eff: Math.abs(fresh.rc - fresh.ro) / (fresh.rh - fresh.rl) }); if (Math.abs(g) >= 0.05 * a) r.gap_filled = H.rl <= fresh.rc && H.rh >= fresh.rc ? 1 : 0; if (P.a) Object.assign(r, { prev_rng_atr: (fresh.rh - fresh.rl) / P.a, prev_rth_ret_atr: (fresh.rc - fresh.ro) / P.a }); const pp = hist[hist.length - 2]; if (pp) { r.prev_ret_pct = (fresh.rc / pp.rc - 1) * 100; r.prev_inside = fresh.rh <= pp.rh && fresh.rl >= pp.rl ? 1 : 0; } }
      const at = rth.filter((k) => k[0] >= 600), oh = hi(or30), ol = lo(or30), k = at.find((z) => z[2] > oh || z[3] < ol); r.brk_dir = k ? (k[2] > oh && k[3] < ol ? 0 : k[2] > oh ? 1 : -1) : 0; if (r.brk_dir) { r.brk_min = Math.floor((k[0] - 570) / 5) * 5; r.brk_ok = r.brk_dir > 0 ? (H.rc > oh ? 1 : 0) : H.rc < ol ? 1 : 0; }
      out.push(cols.map((c) => (c === 'date' ? r.date : typeof r[c] === 'number' ? r4(r[c]) : null)));
    } else thin++;
    H.a = a; hist.push(H);
  }
  return { rows: before ? out.filter((r) => r[0] < before) : out, thin };
}

export function merge(table, kept) {
  if (!kept || !kept.length) return table;
  const have = new Set(table.rows.map((r) => r[0])), add = kept.filter((k) => k && !have.has(k.date) && k.cols && k.row).map((k) => table.cols.map((c) => { const i = k.cols.indexOf(c); return i < 0 || k.row[i] === undefined ? null : k.row[i]; }));
  return add.length ? { ...table, rows: table.rows.concat(add).sort((a, b) => (a[0] < b[0] ? -1 : 1)), own: add.length } : table;
}
/** file text -> kept on the phone. returns what happened, in plain numbers */
export async function keepCsv(text, cols, mem) {
  const { bars, step, skipped, local } = readCsv(text), { rows, thin } = toSessions(bars, step, cols); if (!rows.length) throw new Error('No full session came out. I need at least 15 sessions with bars from 09:30 to 16:00 New York time.');
  await mem.put('bars', rows.map((row) => ({ date: row[0], cols, row })));
  return { bars: bars.length, step: step / 60, skipped, sessions: rows.length, thin, first: rows[0][0], last: rows[rows.length - 1][0], local };
}
