// FIND SHOPS, the list: OpenStreetMap, the public map that allows this (ODbL: say where it is from). No key, no sign-up. Only the trade and the town he said go out, never a place he did not say.
//   town   nominatim.openstreetmap.org     one question per new town, kept on this device afterwards (operations.osmfoundation.org/policies/nominatim). Never used to list shops: they forbid it
//   shops  the Overpass servers below      one question at a time, kept for a week; the next server only when the first is silent (wiki.openstreetmap.org/wiki/Overpass_API)
import { tradeOfTags } from './trades.js?v=1';
export const FROM = 'OpenStreetMap contributors';
const NA = 'https://ovp.dresel.systems/api-na/interpreter', WORLD = 'https://ovp.dresel.systems/api/interpreter', NEXT = 'https://overpass.private.coffee/api/interpreter', KEY = 'jarvis.leads.map', WEEK = 7 * 864e5;
const STATES = 'AL Alabama,AK Alaska,AZ Arizona,AR Arkansas,CA California,CO Colorado,CT Connecticut,DE Delaware,FL Florida,GA Georgia,HI Hawaii,ID Idaho,IL Illinois,IN Indiana,IA Iowa,KS Kansas,KY Kentucky,LA Louisiana,ME Maine,MD Maryland,MA Massachusetts,MI Michigan,MN Minnesota,MS Mississippi,MO Missouri,MT Montana,NE Nebraska,NV Nevada,NH New Hampshire,NJ New Jersey,NM New Mexico,NY New York,NC North Carolina,ND North Dakota,OH Ohio,OK Oklahoma,OR Oregon,PA Pennsylvania,RI Rhode Island,SC South Carolina,SD South Dakota,TN Tennessee,TX Texas,UT Utah,VT Vermont,VA Virginia,WA Washington,WV West Virginia,WI Wisconsin,WY Wyoming,DC District of Columbia'.split(',').map((x) => [x.slice(0, 2), x.slice(3)]);
export const stateName = (s) => { const q = String(s || '').trim().toLowerCase(), m = STATES.find(([a, b]) => a.toLowerCase() === q || b.toLowerCase() === q); return m ? m[1] : ''; };
export const phone = (s) => { let d = String(s || '').split(/[;,/]/)[0].replace(/(?:ext|x)\.? ?\d+$/i, '').replace(/\D/g, ''); if (d.length === 11 && d[0] === '1') d = d.slice(1); return d.length === 10 && /^[2-9]/.test(d) ? `(${d.slice(0, 3)}) ${d.slice(3, 6)}-${d.slice(6)}` : ''; };
export const hostOf = (u) => { try { return new URL(/^https?:/i.test(u) ? u : `http://${u}`).hostname.toLowerCase().replace(/^www\./, ''); } catch (e) { return ''; } };
const DAY = { Mo: 'Monday', Tu: 'Tuesday', We: 'Wednesday', Th: 'Thursday', Fr: 'Friday', Sa: 'Saturday', Su: 'Sunday' }, clock = (h, m) => `${((+h + 11) % 12) + 1}${m === '00' ? '' : `:${m}`} ${+h % 24 < 12 ? 'am' : 'pm'}`;
/** "Mo-Fr 08:00-17:00" -> "Monday to Friday, 8 am to 5 pm"; anything harder than that stays a blank */
export function hours(s) {
  const out = []; for (const p of String(s || '').split(';').map((x) => x.trim()).filter(Boolean)) { if (/^24\/7$/.test(p)) return 'Day and night'; if (/\boff\b|closed/i.test(p)) continue; if (/^Mo-Su (?:00:00-(?:24:00|23:59)|0:00-24:00)$/.test(p)) return 'Day and night'; const m = /^((?:Mo|Tu|We|Th|Fr|Sa|Su)(?:[-,](?:Mo|Tu|We|Th|Fr|Sa|Su))*) (\d{1,2}):(\d\d) ?- ?(\d{1,2}):(\d\d)$/.exec(p); if (!m) return ''; out.push(`${m[1].replace(/Mo|Tu|We|Th|Fr|Sa|Su/g, (d) => DAY[d]).replace(/-/g, ' to ').replace(/,/g, ', ')}, ${clock(m[2], m[3])} to ${clock(m[4], m[5])}`); }
  return out.length && out.length < 4 ? out.join('. ').slice(0, 90) : '';
}
export function createPlaces({ storage, fetch: get, now = Date.now, wait = (ms) => new Promise((ok) => setTimeout(ok, ms)) }) {
  const load = () => { try { return JSON.parse(storage.getItem(KEY)) || {}; } catch (e) { return {}; } }, keep = (k, v) => { const s = load(), o = Object.entries({ ...s, [k]: { at: now(), v } }).filter(([, x]) => now() - x.at < 4 * WEEK).sort((a, b) => b[1].at - a[1].at).slice(0, 30); try { storage.setItem(KEY, JSON.stringify(Object.fromEntries(o))); } catch (e) { /* full: asked again next time */ } return v; };
  const held = (k, age) => { const x = load()[k]; return x && now() - x.at < age ? x.v : null; };
  const json = async (u, o, ms) => { const c = new AbortController(), t = setTimeout(() => c.abort(), ms); try { const r = await get(u, { ...o, signal: c.signal, credentials: 'omit', referrerPolicy: 'strict-origin' }); if (!r.ok) throw new Error(`answered ${r.status}`); return await r.json(); } finally { clearTimeout(t); } };
  /** "portland" -> { name, state, label, lat, lon, km, other: "Portland, Maine" }, or null when there is no such town */
  async function town(said) {
    const q = said.toLowerCase().replace(/\s+/g, ' ').trim(), k = `t:${q}`, h = held(k, 4 * WEEK); if (h) return h; let m = /^(.+?),? ([a-z]{2}|[a-z]+(?: [a-z]+)?)$/.exec(q), st = m && stateName(m[2]); if (!st && (m = /^(.+?),? ([a-z]+)$/.exec(q))) st = stateName(m[2]);
    const u = `https://nominatim.openstreetmap.org/search?format=jsonv2&addressdetails=1&limit=6&accept-language=en&q=${encodeURIComponent(st ? `${m[1]}, ${st}, USA` : q)}`, L = (await json(u, {}, 6000)).filter((x) => /^(?:city|town|village|hamlet|suburb|borough|municipality|neighbourhood|county|postcode|administrative)$/.test(x.addresstype || x.type || '')); if (!L.length) return null;
    const us = L.filter((x) => (x.address || {}).country_code === 'us'), a = us[0] || L[0], nm = (x) => x.address.city || x.address.town || x.address.village || x.address.hamlet || x.address.suburb || x.address.county || x.name, b = us.find((x) => x !== a && !st && nm(x) === nm(a) && x.address.state !== a.address.state && x.importance > 0.5), B = (a.boundingbox || []).map(Number);
    const half = B.length === 4 ? Math.max((B[1] - B[0]) * 55.5, (B[3] - B[2]) * 55.5 * Math.cos((+a.lat * Math.PI) / 180)) : 0, where = a.address.state || a.address.country || ''; return keep(k, { name: nm(a), state: where, label: where && where !== nm(a) ? `${nm(a)}, ${where}` : nm(a), cc: a.address.country_code, lat: +(+a.lat).toFixed(4), lon: +(+a.lon).toFixed(4), km: Math.round(Math.min(25, Math.max(10, half))), other: b ? `${nm(b)}, ${b.address.state}` : '' });
  }
  // a box and exact words: 2 seconds. A circle or a pattern: 10 to 23 on the same server (measured 12-31)
  const line = (T, p, km) => { const a = km / 111, b = a / Math.cos((p.lat * Math.PI) / 180), f = (x) => x.toFixed(3); return `[out:json][timeout:20][bbox:${f(p.lat - a)},${f(p.lon - b)},${f(p.lat + a)},${f(p.lon + b)}];(${T.osm.flatMap(([k, v]) => v.split('|').map((x) => `nwr[${k}=${x}][name];`)).join('')});out center tags 500;`; };
  async function ask(q, cc, ms) {
    const E = [/^(?:us|ca|mx|pr)$/.test(cc) ? NA : WORLD, NEXT], one = (u) => json(u, { method: 'POST', body: new URLSearchParams({ data: q }) }, ms).then((d) => { if (!Array.isArray(d.elements) || /error|timed out/i.test(d.remark || '')) throw new Error('no list'); return d.elements; });
    const first = one(E[0]), second = Promise.race([first.then(() => 1, () => 0), wait(5500).then(() => 0)]).then((done) => (done ? first : one(E[1]))); return Promise.any([first, second]).catch(() => { throw new Error('The map did not answer.'); });
  }
  const shape = (e, T, p) => {
    const g = e.tags || {}, name = String(g.name || '').replace(/\s+/g, ' ').trim().slice(0, 60), web = String(g.website || g['contact:website'] || g.url || '').split(';')[0].trim(), t = T.id === 'any' ? tradeOfTags(g, name) : T, lat = e.lat || (e.center || {}).lat, lon = e.lon || (e.center || {}).lon; if (!name || !t || g.disused || g.abandoned || Object.keys(g).some((k) => /^(?:disused|abandoned|was|demolished):/.test(k))) return null;
    if (g.brand || g['brand:wikidata'] || g['operator:wikidata']) return null; if ((t.only && !t.only.test(name)) || (t.not && t.not.test(name))) return null;          // a chain does not buy a site from us
    const street = [g['addr:housenumber'], g['addr:street']].filter(Boolean).join(' '), km = Math.hypot((lat - p.lat) * 111, (lon - p.lon) * 111 * Math.cos((p.lat * Math.PI) / 180));
    return { id: `${e.type[0]}${e.id}`, name, trade: t.id, look: t.look, web: /^[^\s"'<>]+\.[^\s"'<>]+$/.test(web) ? web : '', host: web ? hostOf(web) : '', phone: phone(g.phone || g['contact:phone'] || g['contact:mobile']), mail: String(g.email || g['contact:email'] || '').slice(0, 80), address: g['addr:housenumber'] && g['addr:street'] ? [street, g['addr:city']].filter(Boolean).join(', ') : '', town: g['addr:city'] || '', hours: hours(g.opening_hours), km: Math.round(km * 10) / 10 };
  };
  /** every shop of this trade around the town, each once, chains out. -> { shops, km } */
  async function shops(T, p, want = 5) {
    let near = { shops: [], km: p.km }; for (const km of want < 3 ? [p.km] : [p.km, 40]) { const k = `s:${T.id}:${p.lat},${p.lon}:${km}`; let L = held(k, WEEK); if (!L) { const E = await ask(line(T, p, km), p.cc, km > p.km ? 7000 : 11000).catch((e) => { if (km > p.km) return null; throw e; }); if (!E) return near; const seen = new Set(); L = E.map((e) => shape(e, T, p)).filter((s) => { if (!s) return false; const a = s.host && !SHARED.test(s.host) && !BOOKING.test(s.host) ? s.host : `${s.name.toLowerCase()}|${s.phone}`; return !seen.has(a) && seen.add(a); }); if (L.length < 260) keep(k, L); } if (L.filter((s) => s.web).length >= want * 2 || km === 40) return { shops: L, km }; near = { shops: L, km }; }
    return near;
  }
  return { town, shops };
}
/** a booking page at somebody else's, and pages that are not their own house */
export const BOOKING = /(?:^|\.)(?:booksy\.com|vagaro\.com|styleseat\.com|schedulicity\.com|setmore\.com|fresha\.com|squareup\.com|square\.site|glossgenius\.com|getsquire\.com|thecut\.co|genbook\.com|mindbodyonline\.com|toasttab\.com|doordash\.com|grubhub\.com|ubereats\.com|opentable\.com)$/i;
export const SHARED = /(?:^|\.)(?:facebook\.com|fb\.com|fb\.me|instagram\.com|linktr\.ee|yelp\.com|linkedin\.com|twitter\.com|x\.com|tiktok\.com|youtube\.com|google\.com|goo\.gl|g\.page|yellowpages\.com|angi\.com|thumbtack\.com|nextdoor\.com|bbb\.org|mapquest\.com)$/i;
