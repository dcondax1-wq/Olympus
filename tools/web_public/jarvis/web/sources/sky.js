// AIR, SUNRISE, SUNSET, UV for a named place (2027-01-01). Leaves the phone: the place's name, then (air, UV) its point on the map; the sun's times are worked out here. Without a place: null, his own place is the page's business.
// Terms https://open-meteo.com/en/terms : free for non-commercial use, under 10,000 calls a day, no key, CC BY 4.0 with a link (the page's weather already comes from there); https://open-meteo.com/en/docs/air-quality-api asks to name CAMS ENSEMBLE for the air.
import { placeish } from '../../make/towns.js';
import { tidy, at, clock, MON } from './kit.js';
const US = 'alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|georgia|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|nebraska|nevada|new hampshire|new jersey|new mexico|new york|north carolina|north dakota|ohio|oklahoma|oregon|pennsylvania|rhode island|south carolina|south dakota|tennessee|texas|utah|vermont|virginia|washington|west virginia|wisconsin|wyoming';
const T = '(?: (today|tonight|tomorrow|right now|now|this evening|this morning))?', NOPLACE = /^(?:here|town|the (?:city|house|office|room|morning|evening)|home|this|that|my|an hour|a\b|\d)/;
const RX_AIR = new RegExp(`^(?:what is |how is |how bad is |is |check |tell me )?(?:the )?(?:current )?(?:air quality|aqi|air quality index|air pollution|air)(?: (?:like|index|good|bad|safe|clean|healthy))? (?:in|for|at) (.+?)${T}$`), RX_SUN = new RegExp(`^(?:what time is |when is |what time does |when does |when will |tell me )?(?:the )?(sunset|sunrise|sun set|sun rise|sun go down|sun come up|sundown)(?: be)?(?: (today|tomorrow|tonight))? (?:in|for|at) (.+?)${T}$`), RX_UV = new RegExp(`^(?:what is |how high is )?(?:the )?uv(?: index)? (?:in|for|at) (.+?)${T}$`);
/** sunrise and sunset in milliseconds for a day and a point (NOAA's solar equations, good to about a minute); null where the sun does not rise or set that day */
export function sunTimes(y, m, d, la, lo) {
  const r = Math.PI / 180, J = Date.UTC(y, m, d, 12) - lo / 360 * 864e5, T = (J / 864e5 + 2440587.5 - 2451545) / 36525, L = (280.46646 + T * 36000.76983) % 360, A = 357.52911 + T * 35999.05029, e = 0.016708634 - T * 0.000042037, C = Math.sin(A * r) * (1.914602 - T * 0.004817) + Math.sin(2 * A * r) * 0.019993 + Math.sin(3 * A * r) * 0.000289, O = 125.04 - 1934.136 * T, S = L + C - 0.00569 - 0.00478 * Math.sin(O * r), E = 23.439291 - 0.0130042 * T + 0.00256 * Math.cos(O * r), D = Math.asin(Math.sin(E * r) * Math.sin(S * r)), Y = Math.tan(E / 2 * r) ** 2;
  const q = 4 / r * (Y * Math.sin(2 * L * r) - 2 * e * Math.sin(A * r) + 4 * e * Y * Math.sin(A * r) * Math.cos(2 * L * r) - 0.5 * Y * Y * Math.sin(4 * L * r) - 1.25 * e * e * Math.sin(2 * A * r)), c = Math.cos(90.833 * r) / (Math.cos(la * r) * Math.cos(D)) - Math.tan(la * r) * Math.tan(D); if (Math.abs(c) > 1) return null; const H = Math.acos(c) / r, z = Date.UTC(y, m, d); return { rise: z + (720 - 4 * (lo + H) - q) * 6e4, set: z + (720 - 4 * (lo - H) - q) * 6e4 };
}
export function createSky({ net, now = () => new Date() }) {
  async function spot(s0) {
    let s = s0.replace(/^the /, '').replace(/^nyc$/, 'new york').replace(/^la$/, 'los angeles').replace(/^new york city$/, 'new york').replace(/^washington d ?c$/, 'washington'), st = ''; const m = new RegExp(`^(.+?) (${US})$`).exec(s); if (m) { s = m[1]; st = m[2]; }
    if (!placeish(s)) return null;          // a sentence of his never leaves as a town
    const d = await net.json(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(s)}&count=${st ? 10 : 1}&language=en&format=json`), g = ((d && d.results) || []).find((x) => !st || (x.admin1 || '').toLowerCase() === st); return g && Number.isFinite(g.latitude) && g.name.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f.']/g, '') === s.replace(/['.]/g, '') ? { q: `latitude=${g.latitude.toFixed(2)}&longitude=${g.longitude.toFixed(2)}`, name: g.country_code === 'US' ? [g.name, g.admin1].filter((x, i, A) => x && A.indexOf(x) === i).join(', ') : [g.name, g.country].filter((x, i, A) => x && A.indexOf(x) === i).join(', '), pt: [g.latitude, g.longitude], z: g.timezone } : null;
  }
  const links = (p) => [{ href: 'https://open-meteo.com/', label: 'Weather data by Open-Meteo.com' }], clk = (s) => { const [h, m] = s.slice(11, 16).split(':').map(Number); return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`; };
  async function air(s) {
    const p = await spot(s); if (!p) return null; const d = await net.json(`https://air-quality-api.open-meteo.com/v1/air-quality?${p.q}&current=us_aqi,pm2_5&timezone=auto`), c = d && d.current, v = c && c.us_aqi; if (typeof v !== 'number') return null; const k = v <= 50 ? ['Good', 'fine for everyone'] : v <= 100 ? ['Moderate', 'fine for most people'] : v <= 150 ? ['Unhealthy for sensitive groups', 'people with asthma, children and older people should take it easy outside'] : v <= 200 ? ['Unhealthy', 'better to keep hard exercise indoors'] : v <= 300 ? ['Very unhealthy', 'better to stay indoors'] : ['Hazardous', 'stay indoors'];
    const t = `${k[0]}: the air quality index in ${tidy(p.name, 60).replace(/\.$/, '')} is ${Math.round(v)}, ${k[1]}.`; return { text: t, say: t, from: `Open-Meteo with CAMS ENSEMBLE data, ${clk(c.time)} there`, links: links(p) };
  }
  async function uv(s, tom) {
    const p = await spot(s); if (!p) return null; const d = await net.json(`https://api.open-meteo.com/v1/forecast?${p.q}&daily=uv_index_max&timezone=auto&forecast_days=2`), D = d && d.daily, v = D && D.uv_index_max && D.uv_index_max[tom ? 1 : 0]; if (typeof v !== 'number') return null;
    const r = Math.round(v), t = `${r}: that is the highest UV index in ${tidy(p.name, 60).replace(/\.$/, '')} ${tom ? 'tomorrow' : 'today'}, ${r <= 2 ? 'low' : r <= 5 ? 'moderate, sunscreen helps' : r <= 7 ? 'high, wear sunscreen' : r <= 10 ? 'very high, wear sunscreen and a hat' : 'extreme, keep out of the midday sun'}.`; return { text: t, say: t, from: 'Open-Meteo, forecast of today', links: links(p) };
  }
  /** one look-up for the place, the rest is worked out here in the place's own time */
  async function sun(s, kind, tom) {
    const p = await spot(s); if (!p || !p.z) return null; const P = (ms) => { const o = {}; for (const x of new Intl.DateTimeFormat('en-US', { timeZone: p.z, year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(new Date(ms))) o[x.type] = +x.value; return o; }, t0 = at(now).getTime(), d = P(t0 + (tom ? 864e5 : 0)), S = sunTimes(d.year, d.month - 1, d.day, p.pt[0], p.pt[1]); if (!S) return null;
    const c = (ms) => { const o = P(ms + 3e4); return clock(new Date(2000, 0, 1, o.hour % 24, o.minute)); }, n = tidy(p.name, 60).replace(/\.$/, ''), set = kind === 'set', o = set ? S.rise : S.set, t = `${c(S[kind])}: that is ${set ? 'sunset' : 'sunrise'} in ${n} ${tom ? 'tomorrow' : 'today'}. The sun ${set ? (o < t0 ? 'rose' : 'rises') : (o < t0 ? 'set' : 'sets')} at ${c(o)}.`; return { text: t, say: t, from: `Worked out from the sun's path for ${MON[d.month - 1]} ${d.day}, ${d.year}, time of the place`, links: links(p) };
  }
  const ok = (s) => s && !NOPLACE.test(s) && s.split(' ').length <= 4;
  function match(q) {
    let m; if ((m = RX_AIR.exec(q)) && ok(m[1]) && /quality|aqi|pollution|air (?:like|good|bad|safe|clean|healthy)/.test(q)) return { id: 'air', subject: `air quality in ${m[1]}`, run: () => air(m[1]) };
    if ((m = RX_SUN.exec(q)) && ok(m[3])) { const k = /set|down/.test(m[1]) ? 'set' : 'rise', s = m[3], tom = (m[2] || m[4]) === 'tomorrow'; return { id: 'sun', subject: `${k === 'set' ? 'sunset' : 'sunrise'} in ${s}`, run: () => sun(s, k, tom) }; }
    if ((m = RX_UV.exec(q)) && ok(m[1])) { const s = m[1], tom = m[2] === 'tomorrow'; return { id: 'uv', subject: `UV index in ${s}`, run: () => uv(s, tom) }; } return null;
  }
  return { match };
}
