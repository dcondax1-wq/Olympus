// WHERE THE LIVE PANELS GET THEIR NUMBERS (MAKE, 2027-01-01): a 'feed' record (spec.js) in, one small answer out. Open sources only, no key, no login, and only the hosts below: ask() opens nothing else.
//   const F = createFeeds({ fetch, storage, now, base });   F.get(thing) -> Promise<answer>   F.peek(thing) -> the kept answer, or null, at once
//   answer = { big, small, rows: [{ t, s, href }], series: [numbers], up: true | false | undefined, at, from, why }      why = '' or one plain sentence; big = '' when there is nothing to show
// get() never throws. What came last is kept in localStorage 'olympus.made.feeds' and stands again when a source is away or asks to wait, with its age in `why`. The same thing is asked again after: weather 15 minutes,
// coin 2, rate 60, news 30, stories 15; two panels that want the same share one request; 8 seconds are enough for any of them.
// What leaves this device: the town (or its place on the map to 1 km), the coin, the two currencies. Nothing else, and no cookie.
// Tests: node tests/test_p0101_make_feeds.mjs
import { COINS, href, isObj, line } from './spec.js';
import { placeish } from './towns.js';
export const HOSTS = Object.freeze(['https://api.open-meteo.com', 'https://geocoding-api.open-meteo.com', 'https://api.coingecko.com', 'https://api.frankfurter.dev', 'https://hn.algolia.com']);
export const KEY = 'olympus.made.feeds', OWN = ['nq/hubs/events.json', 'nq/news_week.json'];
const MIN = 60000, LATE = 8000, CAP = 60000, ENTRIES = 30, CITY = 'Tell me the city once: "make the weather panel Boston".';
const SKY = { 0: 'clear', 1: 'mostly clear', 2: 'partly cloudy', 3: 'cloudy', 45: 'foggy', 48: 'foggy', 51: 'light drizzle', 53: 'drizzle', 55: 'heavy drizzle', 56: 'freezing drizzle', 57: 'freezing drizzle', 61: 'light rain', 63: 'rain', 65: 'heavy rain', 66: 'freezing rain', 67: 'freezing rain', 71: 'light snow', 73: 'snow', 75: 'heavy snow', 77: 'snow grains', 80: 'rain showers', 81: 'rain showers', 82: 'heavy showers', 85: 'snow showers', 86: 'heavy snow showers', 95: 'thunderstorms', 96: 'thunderstorms with hail', 99: 'thunderstorms with hail' };
const COIN = { ripple: 'XRP', 'avalanche-2': 'Avalanche', binancecoin: 'BNB', 'shiba-inu': 'Shiba Inu' }, MONEY = { USD: 'US dollars', EUR: 'euros', GBP: 'pounds', JPY: 'yen', CHF: 'Swiss francs', CAD: 'Canadian dollars', AUD: 'Australian dollars', MXN: 'Mexican pesos', CNY: 'yuan', INR: 'rupees' };
const arr = (x) => (Array.isArray(x) ? x : []), fin = (x) => (typeof x === 'number' && Number.isFinite(x) ? x : null), cap = (s) => s.charAt(0).toUpperCase() + s.slice(1), sky = (c) => SKY[c] || 'mixed';
const say = (why, more) => Object.assign(new Error(why), { say: why }, more), fix = (v, d) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const dollars = (v) => '$' + (v >= 1000 ? fix(v, 0) : v >= 1 ? fix(v, 2) : v > 0 ? String(+v.toPrecision(3)).includes('e') ? v.toFixed(Math.min(12, 2 - Math.floor(Math.log10(v)))) : String(+v.toPrecision(3)) : '0');
const thin = (a, n) => (a.length <= n ? a : Array.from({ length: n }, (_, i) => a[Math.round(i * (a.length - 1) / (n - 1))]));
const ago = (ms) => { const m = Math.max(1, Math.round(ms / MIN)); return m < 60 ? `${m} minute${m > 1 ? 's' : ''}` : m < 1440 ? `${Math.round(m / 60)} hour${Math.round(m / 60) > 1 ? 's' : ''}` : `${Math.round(m / 1440)} day${Math.round(m / 1440) > 1 ? 's' : ''}`; };
const dayIn = (zone, t) => { try { return new Intl.DateTimeFormat('en-CA', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' }).format(t); } catch (e) { return new Date(t).toISOString().slice(0, 10); } };
const dayWord = (d, o) => new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', ...o }).format(Date.parse(d + 'T12:00:00Z')), isDay = (d) => typeof d === 'string' && /^\d{4}-\d\d-\d\d$/.test(d) && !Number.isNaN(Date.parse(d + 'T12:00:00Z'));
const clock12 = (hm) => `${+hm.slice(0, 2) % 12 || 12}:${hm.slice(3)} ${+hm.slice(0, 2) < 12 ? 'AM' : 'PM'}`;
/** a New York wall time in ms, right on both sides of a clock change */
const nyMs = (d, hm) => { const g = Date.parse(`${d}T${hm}:00Z`); for (const h of [4, 5]) { const t = g + h * 36e5; if (new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(t) === hm) return t; } return g + 5 * 36e5; };
/** the names of the speakers and a lone line of an event, as on the week's list (renaissance/jarvis-october.js week()) */
const named = (t) => { const s = String(t || ''), m = /^(?:panel |opening |closing |fireside )?(?:speech|speaks|discussion|remarks|testimony|conversation|lecture|interview)[^:]*:\s*(.+)$/i.exec(s); if (!m) return s; const w = m[1].replace(/,.*$/, '').trim().split(/\s+/); return w.length > 1 ? `FOMC Member ${w[w.length - 1]} Speaks` : m[1]; };

/* ------------------------------------------------------------------ the five sources: key = what is shared and kept, ask() -> small plain data, show(data, now) -> the answer */
function plan(t, home) {
  const show = /^(?:chart|list)$/.test(t.show) ? t.show : 'tile';
  if (t.src === 'weather') {
    const town = line(t.of, 60); if (!town && !home) throw say(CITY);
    return { key: 'weather|' + (town ? town.toLowerCase() : `${home.lat.toFixed(2)},${home.lon.toFixed(2)}`), every: 15 * MIN, from: 'Open-Meteo', async ask(get, places) {
      const L = town ? await places(town) : home, j = await get(`https://api.open-meteo.com/v1/forecast?latitude=${L.lat.toFixed(2)}&longitude=${L.lon.toFixed(2)}&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=auto&forecast_days=7`);
      const c = isObj(j.current) ? j.current : {}, D = isObj(j.daily) ? j.daily : {}, w = (k) => arr(D[k]), days = w('time').map((d, i) => [d, fin(w('temperature_2m_min')[i]), fin(w('temperature_2m_max')[i]), fin(w('precipitation_probability_max')[i]), fin(w('weather_code')[i])]).filter((d) => isDay(d[0]) && d[1] !== null && d[2] !== null).slice(0, 7);
      return { name: line(L.name, 40), zone: line(j.timezone, 48), now: [fin(c.temperature_2m), fin(c.apparent_temperature), fin(c.weather_code), fin(c.wind_speed_10m)], days };
    }, show(d, now) {
      const [f, feel, code, wind] = d.now; if (f === null) return null; const today = dayIn(d.zone, now), days = d.days.filter((x) => x[0] >= today), a = days[0] && days[0][0] === today ? days[0] : null, wet = (x) => (x[3] !== null && x[3] >= 20 ? `, ${Math.round(x[3])}% chance of ${/snow/.test(sky(x[4])) ? 'snow' : 'rain'}` : '');
      return { big: `${Math.round(f)}\u00b0`, small: [cap(sky(code)) + (feel !== null && Math.abs(feel - f) >= 3 ? `, feels like ${Math.round(feel)}\u00b0` : ''), a && `${Math.round(a[1])} to ${Math.round(a[2])}\u00b0 today${wet(a)}`, wind !== null && wind >= 15 && `wind ${Math.round(wind)} mph`].filter(Boolean).join(' \u00b7 '),
        rows: days.slice(0, 7).map((x) => ({ t: x[0] === today ? 'Today' : dayWord(x[0], { weekday: 'long' }), s: `${Math.round(x[1])} to ${Math.round(x[2])}\u00b0, ${sky(x[4])}${wet(x)}`, href: '' })), series: days.map((x) => Math.round(x[2])), place: d.name };
    } };
  }
  if (t.src === 'coin') {
    const id = Object.values(COINS).includes(t.of) ? t.of : ''; if (!id) throw say('I do not know that coin.'); const name = COIN[id] || cap(id), chart = show === 'chart', root = 'https://api.coingecko.com/api/v3/';
    return { key: `coin|${id}${chart ? '|week' : ''}`, every: (chart ? 5 : 2) * MIN, from: 'CoinGecko', async ask(get) {
      if (!chart) { const j = await get(`${root}simple/price?ids=${id}&vs_currencies=usd&include_24hr_change=true`), c = isObj(j[id]) ? j[id] : {}; return { p: fin(c.usd), ch: fin(c.usd_24h_change), s: [] }; }
      const j = await get(`${root}coins/${id}/market_chart?vs_currency=usd&days=7`), P = arr(j.prices).filter((x) => Array.isArray(x) && fin(x[0]) !== null && fin(x[1]) > 0), z = P[P.length - 1]; if (!z) return { p: null, ch: null, s: [] };
      const was = P.reduce((a, b) => (Math.abs(b[0] - z[0] + 864e5) < Math.abs(a[0] - z[0] + 864e5) ? b : a)); return { p: z[1], ch: Math.abs(was[0] - z[0] + 864e5) < 6 * 36e5 ? (z[1] / was[1] - 1) * 100 : null, s: thin(P.map((x) => +x[1].toPrecision(6)), 84) };
    }, show: (d) => (d.p === null || d.p <= 0 ? null : { big: dollars(d.p), small: d.ch === null ? name : Math.abs(d.ch) < .05 ? 'Flat in 24 hours' : `${d.ch < 0 ? '\u2212' : '+'}${Math.abs(d.ch).toFixed(1)}% in 24 hours`, rows: [], series: d.s, up: d.ch === null || Math.abs(d.ch) < .05 ? undefined : d.ch > 0 }) };
  }
  if (t.src === 'rate') {
    const m = /^([A-Z]{3})\/([A-Z]{3})$/.exec(t.of || ''); if (!m) throw say('A rate needs two currencies.'); const [, a, b] = m, chart = show === 'chart'; if (a === b) throw say('Those two are the same currency.');
    return { key: `rate|${a}/${b}${chart ? '|month' : ''}`, every: 60 * MIN, from: 'Frankfurter, bank rates', gone: 'The banks publish no rate for that currency.', async ask(get, places, now) {
      const j = await get(`https://api.frankfurter.dev/v1/${chart ? new Date(now - 30 * 864e5).toISOString().slice(0, 10) + '..' : 'latest'}?base=${a}&symbols=${b}`), R = isObj(j.rates) ? j.rates : {}; if (!chart) return { r: [[j.date, fin(R[b])]] };
      return { r: Object.entries(R).sort((x, y) => (x[0] < y[0] ? -1 : 1)).map(([d, o]) => [d, fin(o && o[b])]).slice(-40) };
    }, show(d) { const r = d.r.filter((x) => isDay(x[0]) && x[1] > 0), z = r[r.length - 1], y = r[r.length - 2]; if (!z) return null; return { big: z[1] >= 100 ? fix(z[1], 2) : z[1] >= .01 ? fix(z[1], 4) : String(+z[1].toPrecision(3)), small: `${MONEY[b] || b} for 1 ${a} \u00b7 bank rate of ${dayWord(z[0], { month: 'short', day: 'numeric' })}`, rows: [], series: r.length > 1 ? r.map((x) => x[1]) : [], up: y && y[1] !== z[1] ? z[1] > y[1] : undefined }; } };
  }
  if (t.src === 'news') return { key: 'news', every: 30 * MIN, from: 'Our own calendar', async ask(get, places, now) {
    const both = await Promise.all(OWN.map((p) => get(p).catch(() => null))); if (!both.some(Boolean)) throw say('Our news calendar does not open right now.'); const L = [];
    for (const e of both.flatMap((x) => arr(x && x.events))) { if (!e || !isDay(e.date) || !/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(e.time) || !/^(?:high|medium)$/.test(e.impact)) continue; const x = arr(e.lines)[0] || {}, n = line(named(x.t && arr(e.lines).length === 1 ? x.t : e.title), 80), at = nyMs(e.date, e.time); if (!n || at < now - 36e5 || L.some((y) => y[0] === at && (y[3] === n || (y[4] && e.impact === 'high')))) continue; L.push([at, e.date, e.time, n, e.impact === 'high' ? 1 : 0]); }
    return { l: L.sort((a, b) => a[0] - b[0]).slice(0, 20) };
  }, show(d, now) {
    const L = d.l.filter((e) => e[0] > now).slice(0, 6), today = dayIn('America/New_York', now), tom = dayIn('America/New_York', now + 864e5), day = (e, w) => (e[1] === today ? 'Today' : e[1] === tom ? 'Tomorrow' : dayWord(e[1], { weekday: w, month: 'short', day: 'numeric' }).replace(',', '')); if (!L.length) return { big: 'No US news', small: 'Nothing on the calendar for the next days', rows: [], series: [] };
    return { big: L[0][3], small: `${day(L[0], 'long')}, ${clock12(L[0][2])} New York`, rows: L.map((e) => ({ t: e[3], s: `${day(e, 'short')}, ${clock12(e[2])}${e[4] ? ' \u00b7 big one' : ''}`, href: '' })), series: [] };
  } };
  if (t.src === 'stories') return { key: 'stories', every: 15 * MIN, from: 'Hacker News', async ask(get) {
    return { l: arr((await get('https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=20')).hits).filter(isObj).map((h) => { const n = line(h && h.title, 140), own = /^\d{1,12}$/.test(h && h.objectID) ? `https://news.ycombinator.com/item?id=${h.objectID}` : '', u = typeof h.url === 'string' && /^https:\/\//i.test(h.url) ? href(h.url) : ''; return [n, u || own, fin(h.points) || 0]; }).filter((x) => x[0] && x[1]).sort((a, b) => b[2] - a[2]).slice(0, 12) };
  }, show: (d) => { const L = d.l.filter((x) => /^https:\/\//.test(href(x[1]))); return L.length ? { big: L[0][0], small: `${L[0][2]} points`, rows: L.map((x) => ({ t: x[0], s: `${x[2]} points \u00b7 ${new URL(x[1]).hostname.replace(/^www\./, '')}`, href: href(x[1]) })), series: [] } : null; } };
  throw say('I have no open source for that.');
}

export function createFeeds(o = {}) {
  const ls = o.storage || (() => { try { return globalThis.localStorage; } catch (e) { return null; } })(), now = o.now || (() => Date.now()), base = o.base || new URL('../../', import.meta.url).href, busy = new Map(), held = new Map(), wait = new Map(); let here = null;
  const read = (k) => { try { return JSON.parse(ls.getItem(k)); } catch (e) { return null; } };
  const book = () => { const b = read(KEY) || here; return isObj(b) && isObj(b.f) && isObj(b.p) ? b : { f: {}, p: {} }; };
  function keep(fn) { const b = book(); fn(b); const old = Object.keys(b.f).sort((x, y) => (b.f[x].at || 0) - (b.f[y].at || 0)); while (old.length > 1 && (old.length > ENTRIES || JSON.stringify(b).length > CAP)) delete b.f[old.shift()]; for (const k of Object.keys(b.p).slice(0, -12)) delete b.p[k]; here = b; try { ls.setItem(KEY, JSON.stringify(b)); } catch (e) { /* no room or a private tab: kept for this visit */ } }
  const home = () => { const b = read('jarvis.tools'), l = b && b.last; return isObj(l) && fin(+l.lat) !== null && fin(+l.lon) !== null && Math.abs(+l.lat) <= 90 && Math.abs(+l.lon) <= 180 && l.lat !== null && l.lon !== null ? { name: line(l.name, 40), lat: +l.lat, lon: +l.lon } : null; };

  /** the only door out: our two own files, or a host of HOSTS; JSON or a plain sentence */
  async function ask(u, from) {
    const own = OWN.includes(u), url = new URL(own ? u : String(u), own ? base : undefined); if (!own && !HOSTS.includes(url.origin)) throw say('That address is not on my list.');
    const f = o.fetch || globalThis.fetch, until = wait.get(url.origin) || 0; if (!own && until > now()) throw say(`${from} asks me to wait a little.`, { until }); const ac = new AbortController(); let t;
    try {
      const r = await Promise.race([(async () => { const a = await f(url.href, { credentials: 'omit', referrerPolicy: 'no-referrer', redirect: 'error', cache: own ? 'no-cache' : 'default', signal: ac.signal }); return a && a.ok ? { j: await a.json() } : { s: (a && a.status) || 0, ra: a && a.headers && a.headers.get && +a.headers.get('retry-after') }; })(), new Promise((_, no) => { t = setTimeout(() => { ac.abort(); no(say(`${from} did not answer in time.`)); }, o.late || LATE); })]);
      if (r.s === 429 || r.s === 503) { const until1 = now() + Math.min(30 * MIN, Math.max(2 * MIN, (r.ra || 0) * 1000)); wait.set(url.origin, until1); throw say(`${from} asks me to wait a little.`, { until: until1 }); }
      if ('s' in r) throw say(`${from} does not answer right now.`, { status: r.s }); if (!isObj(r.j)) throw say(`${from} sent something I could not read.`); return r.j;
    } catch (e) { if (e && e.say) throw e; throw say(e instanceof SyntaxError ? `${from} sent something I could not read.` : globalThis.navigator && navigator.onLine === false ? 'This device is offline.' : `${from} does not answer right now.`); } finally { clearTimeout(t); }
  }
  /** a town by name; "Boston Massachusetts" is tried as it stands, then as Boston with the rest as its state or country */
  async function places(town) {
    if (!placeish(town)) throw say('That does not sound like a town to me. Say "make it Boston".', { stay: 60 * MIN });          // the last gate: a sentence never leaves as a "city", whoever wrote it
    const k = town.toLowerCase(), was = book().p[k]; if (isObj(was) && fin(was.lat) !== null && fin(was.lon) !== null) return was;
    const look = async (n, c) => arr((await ask(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(n)}&count=${c}&language=en&format=json`, 'Open-Meteo')).results).filter((g) => isObj(g) && fin(g.latitude) !== null && fin(g.longitude) !== null);
    let g = (await look(town, 1))[0]; const w = town.split(/[\s,]+/); for (let i = w.length - 1; !g && i > 0 && i > w.length - 3; i--) { const rest = w.slice(i).join(' ').toLowerCase(); g = (await look(w.slice(0, i).join(' '), 10)).find((x) => [x.admin1, x.country, x.country_code].some((y) => String(y || '').toLowerCase() === rest)); }
    if (!g) throw say(`I could not find a place called ${town}.`, { stay: 60 * MIN }); const L = { name: line(g.name, 40), lat: +g.latitude.toFixed(2), lon: +g.longitude.toFixed(2) }; keep((b) => { b.p[k] = L; }); return L;
  }

  const none = (why, from) => ({ big: '', small: '', rows: [], series: [], up: undefined, at: 0, from: from || '', why });
  const stood = (q) => { const k = book().f[q.key]; if (!isObj(k) || !(fin(k.at) > 0) || !isObj(k.d)) return null; try { const s = q.show(k.d, now()); return s && { rows: [], series: [], up: undefined, ...s, at: k.at, from: q.from, why: '' }; } catch (e) { return null; } };          // something odd in the store is the same as nothing
  const old = (q, why) => { const k = stood(q); return k ? { ...k, why: `${why} This is from ${ago(now() - k.at)} ago.` } : none(why, q.from); };
  async function fetchIt(q) {
    try { const d = await q.ask((u) => ask(u, q.from), places, now()), s = q.show(d, now()); if (!s) throw say(`${q.from} sent something I could not read.`); held.delete(q.key); keep((b) => { b.f[q.key] = { at: now(), d }; }); return stood(q) || none(`${q.from} sent something I could not read.`, q.from); } catch (e) {
      const why = (q.gone && e && (e.status === 404 || e.status === 422) && q.gone) || (e && e.say) || `${q.from} does not answer right now.`; held.set(q.key, { until: (e && e.until) || now() + ((e && e.stay) || MIN), why }); return old(q, why);
    }
  }
  const plans = (t) => { if (!isObj(t)) throw say('I have no open source for that.'); return plan(t, home()); };
  return {
    peek(t) { try { return stood(plans(t)); } catch (e) { return null; } },
    async get(t) {
      try {
        const q = plans(t), k = stood(q), T = now(); if (k && T - k.at < q.every && T >= k.at - MIN) return k; const h = held.get(q.key); if (h && h.until > T) return old(q, h.why);
        if (!busy.has(q.key)) busy.set(q.key, fetchIt(q).finally(() => busy.delete(q.key))); return await busy.get(q.key);
      } catch (e) { return none((e && e.say) || 'That source does not answer right now.'); }
    },
  };
}
