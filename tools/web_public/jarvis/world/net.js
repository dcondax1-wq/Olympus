// WORLD: the one way out (2027-01-01). Only the hosts below, only a GET, only the thing he asked about, never his sentence when it holds something of his.
//   N.json(url) -> JSON; throws Error('offline' | 'slow' | 'busy' | 'refused' | 'broken')        N.wiki(site, params)   N.sent = every address, for the tests
// Terms (read 2026-12-31): Wikimedia (CC BY-SA text, CC0 data; waits when told to), api.frankfurter.dev (no key, no quota), api.tvmaze.com (CC BY-SA with a link).
export const HOSTS = ['https://en.wikipedia.org', 'https://simple.wikipedia.org', 'https://www.wikidata.org', 'https://en.wikibooks.org', 'https://en.wikivoyage.org', 'https://api.frankfurter.dev', 'https://api.tvmaze.com', 'https://api.dictionaryapi.dev',
  // the special services of ../web/sources (terms and limits stand at the top of each file there; the same list is HOSTS in ../web/sources/index.js, a test compares them)
  'https://api.stackexchange.com', 'https://api.worldbank.org', 'https://openlibrary.org', 'https://ll.thespacedevs.com', 'https://api.wheretheiss.at', 'https://earthquake.usgs.gov', 'https://nagerholidays.com', 'https://en.wiktionary.org', 'https://hn.algolia.com',
  'https://geocoding-api.open-meteo.com', 'https://air-quality-api.open-meteo.com', 'https://api.open-meteo.com', 'https://api.tidesandcurrents.noaa.gov', 'https://api.weather.gov', 'https://api.fda.gov', 'https://api.fiscaldata.treasury.gov', 'https://api.nobelprize.org'];
const KEEP = 10 * 60e3, MOST = 60;
export function createNet(o = {}) {
  const call = o.fetch || ((...a) => fetch(...a)), now = o.now || (() => Date.now()), wait = o.wait || ((ms) => new Promise((f) => setTimeout(f, ms))), kept = new Map(), sent = [];
  async function once(url) {
    const c = typeof AbortController === 'function' ? new AbortController() : null, t = setTimeout(() => c && c.abort(), o.late || 9000);
    try { return await call(url, { method: 'GET', credentials: 'omit', referrerPolicy: 'no-referrer', ...(c ? { signal: c.signal } : {}) }); }
    catch (e) { throw new Error(typeof navigator !== 'undefined' && navigator.onLine === false ? 'offline' : e && e.name === 'AbortError' ? 'slow' : 'offline'); } finally { clearTimeout(t); }
  }
  async function load(url) {
    for (let i = 0; ; i++) {
      sent.push(url); if (sent.length > 400) sent.shift(); let r; try { r = await once(url); } catch (e) { if (e.message !== 'offline' || i >= 1 || typeof navigator !== 'undefined' && navigator.onLine === false) throw typeof navigator !== 'undefined' && navigator.onLine === true && e.message === 'offline' ? new Error('busy') : e; await wait(1300); continue; }          // "too many" from Wikipedia carries no CORS header: a page sees it as no signal, so once more, then "busy"
      if (r.status === 429 || r.status === 503) { if (i >= 2) throw new Error('busy'); const s = Number(r.headers && r.headers.get && r.headers.get('retry-after')) || 0; if (s > 5) throw new Error('busy'); await wait(Math.max(s * 1000, 900 * (i + 1))); continue; }
      if (r.status === 404) return null; if (!r.ok) throw new Error('refused');
      try { return await r.json(); } catch (e) { throw new Error('broken'); }
    }
  }
  function json(url) {
    let host = ''; try { host = new URL(url).origin; } catch (e) { /* not an address */ } if (!HOSTS.includes(host)) return Promise.reject(new Error('refused'));
    const k = kept.get(url); if (k && now() - k.at < KEEP) return k.p;
    const p = load(url); kept.set(url, { at: now(), p }); p.catch(() => kept.delete(url)); if (kept.size > MOST) kept.delete(kept.keys().next().value); return p;
  }
  const wiki = (site, q) => json(`https://${site}/w/api.php?` + new URLSearchParams({ format: 'json', formatversion: '2', origin: '*', ...q }).toString());
  return { json, wiki, sent };
}
// ------------------------------------------------------------------ words, dates, numbers the readers share
export const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'], DAY = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
export const n0 = (v) => Math.round(v).toLocaleString('en-US');
export const big = (v) => (v >= 1e9 ? `${(v / 1e9).toFixed(2).replace(/0$/, '')} billion` : v >= 1e6 ? `${(v / 1e6).toFixed(1).replace(/\.0$/, '')} million` : n0(v));
export const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
export const ymd = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export const dayOf = (d, y) => `${MON[d.getMonth()]} ${d.getDate()}${y === false ? '' : ', ' + d.getFullYear()}`;
const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', nbsp: ' ', ndash: '–', mdash: '–', apos: "'" };
export const clean = (h) => String(h || '').replace(/<style[\s\S]*?<\/style>|<sup[^>]*class="[^"]*reference[\s\S]*?<\/sup>|<span[^>]*display:\s*none[^>]*>[\s\S]*?<\/span>/g, '').replace(/<br\s*\/?>/g, ' ').replace(/<[^>]+>/g, '').replace(/&#(\d+);/g, (m, d) => String.fromCodePoint(+d)).replace(/&#x([0-9a-f]+);/gi, (m, d) => String.fromCodePoint(parseInt(d, 16))).replace(/&(\w+);/g, (m, w) => ENT[w] || ' ').replace(/[\u200b\u2060\ufeff]/g, '').replace(/\s+/g, ' ').trim();
/** a text in sentences; "U.S. 1", "Dr. Bell", "8,848.86 m" and initials are no end. Brackets with sounds and old names go */
export function sentences(t) {
  let s = String(t || '').replace(/\s+/g, ' ').replace(/—/g, ', ').replace(/ , /g, ', '); for (let i = 0; i < 3; i++) s = s.replace(/ ?\(([^()]*)\)/g, (m, x) => (/\b(?:born|died)\b.*\d{4}|^(?:c\. )?\d{3,4}(?: ?[–-] ?\d{2,4})?$|^[A-Z]{2,6}$|\b(?:km|mi|ft|m|lb|kg|°F|°C|million|acres|sq mi)\b/.test(x) ? m.replace('(', '\u0001').replace(')', '\u0002') : ''));
  s = s.replace(/\u0001/g, '(').replace(/\u0002/g, ')').replace(/ ([,.;])/g, '$1'); const out = []; let a = 0;
  const rx = /[.?!]["”’)]* (?=["“(]?[A-Z0-9])/g; let m; while ((m = rx.exec(s))) { if (/(?:\b(?:[A-Z]|St|Dr|Mr|Mrs|Ms|Jr|Sr|vs|No|Mt|Ft|c|ca|approx|e\.g|i\.e)|\.[A-Z])$/.test(s.slice(a, m.index))) continue; out.push(s.slice(a, m.index + m[0].length).trim()); a = m.index + m[0].length; }
  out.push(s.slice(a).trim()); return out.filter((x) => x.length > 12);
}
/** one sentence he can hear: cut at a comma when it runs on */
export function short(s, max = 230) { if (s.length <= max) return s; const c = s.slice(0, max), i = Math.max(c.lastIndexOf('; '), c.lastIndexOf(', ')); return (i > 70 ? c.slice(0, i) : c.replace(/\s+\S*$/, '')).replace(/[,;: ]+$/, '') + '.'; }
export const link = (title, host = 'en.wikipedia.org') => `https://${host}/wiki/${encodeURIComponent(String(title).replace(/ /g, '_')).replace(/%2C/g, ',').replace(/%3A/g, ':')}`;
