// The market globe's clock (2026-12-06, night-globe): pure functions, no DOM, run in node (tests/test_jarvis_globe.mjs).
//   sessions   which futures sessions are open now, by the New York (ET) clock (holidays are not known here: a CME holiday reads as a
//              normal day; the caption never claims a holiday):
//                CME Globex  Sun 18:00 ET - Fri 17:00 ET, with the daily 17:00-18:00 break (Mon-Thu)
//                Asia        19:00 - 04:00 ET (the Tokyo morning), Sun evening to Fri morning
//                London      03:00 - 11:30 ET, Mon-Fri
//                New York    09:30 - 16:00 ET (the cash session), Mon-Fri
//   caption    "London open · New York opens in 2h 10m", honest and computed (search in 30 min steps: every edge is on :00 or :30 ET)
//   sun        the subsolar point for a UTC time (declination + equation of time), for the day / night terminator
// iPhone Safari 16: plain ES2020.

export const CITIES = [
  { id: 'asia', name: 'Tokyo', sess: 'Asia', lat: 35.68, lon: 139.69 },
  { id: 'london', name: 'London', sess: 'London', lat: 51.51, lon: -0.13 },
  { id: 'ny', name: 'New York', sess: 'New York', lat: 40.71, lon: -74.01 },
  { id: 'cme', name: 'Chicago', sess: 'CME Globex', lat: 41.88, lon: -87.63 },
];

const DOW = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };
let fmt = null;
// ET wall clock for a Date: { dow 0=Sun, min minutes since ET midnight }
export function etParts(d) {
  if (!fmt) fmt = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  const p = {}; fmt.formatToParts(d).forEach((x) => { p[x.type] = x.value; });
  return { dow: DOW[p.weekday], min: (+p.hour % 24) * 60 + (+p.minute) };
}

const H = (h, m) => h * 60 + (m || 0);
// is a session open at this ET wall time
export function isOpen(id, et) {
  const d = et.dow, m = et.min;
  if (id === 'cme') {
    if (d === 6) return false;
    if (d === 0) return m >= H(18);
    if (d === 5) return m < H(17);
    return m < H(17) || m >= H(18);
  }
  if (id === 'asia') {      // the evening start Sun-Thu, the morning tail Mon-Fri
    if (m >= H(19)) return d >= 0 && d <= 4;
    if (m < H(4)) return d >= 1 && d <= 5;
    return false;
  }
  if (d === 0 || d === 6) return false;
  if (id === 'london') return m >= H(3) && m < H(11, 30);
  if (id === 'ny') return m >= H(9, 30) && m < H(16);
  return false;
}

export function sessionsAt(d) {
  const et = etParts(d); const out = {};
  CITIES.forEach((c) => { out[c.id] = isOpen(c.id, et); });
  return out;
}

// minutes until a session flips (opens if closed, closes if open), searched on the :00 / :30 ET grid; null past 8 days
export function nextFlip(id, d) {
  const now = +d, open = isOpen(id, etParts(d));
  const s = new Date(now); s.setUTCSeconds(0, 0);
  let t = +s + (30 - (s.getUTCMinutes() % 30)) * 60000;      // the next :00 / :30 (ET is a whole-hour offset of UTC)
  for (let i = 0; i < 8 * 48; i++, t += 1800000) if (isOpen(id, etParts(new Date(t))) !== open) return Math.max(1, Math.round((t - now) / 60000));
  return null;
}

export function dur(min) {
  if (min == null) return '';
  if (min < 60) return min + 'm';
  const h = Math.floor(min / 60), m = min % 60;
  if (h >= 24) return Math.floor(h / 24) + 'd' + (h % 24 ? ' ' + (h % 24) + 'h' : '');
  return m ? h + 'h ' + m + 'm' : h + 'h';
}

const SHORT = { asia: 'Asia', london: 'London', ny: 'NY', cme: 'Globex' };
// one honest line: what is open, then the next thing that opens
export function caption(d) {
  const st = sessionsAt(d), et = etParts(d);
  const open = ['asia', 'london', 'ny'].filter((k) => st[k]).map((k) => SHORT[k]);
  let head;
  if (open.length) head = open.join(' + ') + ' open';
  else if (st.cme) head = 'Globex open';
  else if (et.dow === 6 || (et.dow === 0 && et.min < H(18)) || (et.dow === 5 && et.min >= H(17))) head = 'Weekend';
  else head = 'Globex daily break';
  // the soonest closed session to open (Globex first when it is the one closed)
  let best = null;
  ['cme', 'asia', 'london', 'ny'].forEach((k) => {
    if (st[k]) return; const m = nextFlip(k, d);
    if (m != null && (!best || m < best.m)) best = { k, m };
  });
  const tail = best ? (SHORT[best.k] + (best.k === 'cme' && head === 'Globex daily break' ? ' reopens in ' : ' opens in ') + dur(best.m)) : '';
  if (!best && st.ny) return head + ' · NY cash closes in ' + dur(nextFlip('ny', d));
  return tail ? head + ' · ' + tail : head;
}

// per city: { open, label } for the pin chips: "open · 2h 10m left" / "opens in 5h"
export function pins(d) {
  return CITIES.map((c) => {
    const open = isOpen(c.id, etParts(d)); const m = nextFlip(c.id, d);
    return { id: c.id, name: c.name, sess: c.sess, lat: c.lat, lon: c.lon, open, mins: m,
      label: open ? ('open · ' + dur(m) + ' left') : (m != null ? 'opens in ' + dur(m) : 'closed') };
  });
}

// the subsolar point (degrees) for a UTC time: NOAA's low-precision formulas, good to ~0.1 degree
export function sun(d) {
  const t = +d, jd = t / 86400000 + 2440587.5, n = jd - 2451545.0;
  const L = (280.46 + 0.9856474 * n) % 360, g = ((357.528 + 0.9856003 * n) % 360) * Math.PI / 180;
  const lam = (L + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * Math.PI / 180, eps = (23.439 - 0.0000004 * n) * Math.PI / 180;
  const dec = Math.asin(Math.sin(eps) * Math.sin(lam));
  const ra = Math.atan2(Math.cos(eps) * Math.sin(lam), Math.cos(lam));
  let eot = (L * Math.PI / 180 - ra); eot = Math.atan2(Math.sin(eot), Math.cos(eot)) * 4 * 180 / Math.PI;   // minutes
  const utcMin = ((t % 86400000) + 86400000) % 86400000 / 60000;
  let lon = -(utcMin + eot - 720) / 4; lon = ((lon + 540) % 360) - 180;
  return { lat: dec * 180 / Math.PI, lon };
}

// lat/lon (degrees) to a unit vector in the globe's frame (y up, lon 0 facing +z)
export function vec(lat, lon) {
  const a = lat * Math.PI / 180, b = lon * Math.PI / 180;
  return [Math.cos(a) * Math.sin(b), Math.sin(a), Math.cos(a) * Math.cos(b)];
}
