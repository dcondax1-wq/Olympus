/* THE COMPUTER'S OWN NUMBERS for the reactor look (owner 2026-12-29: "the one that shows our pc stats and all").
 * GET /api/stats of the Olympus core, from the same address as the page (docs/os/CONTRACT.md): { name, cpu, ram, disk, battery, up }.
 * No answer = { on: false }, and every place that draws them says what the engine in this page does instead. A number that did not come is null, never a guess.
 *   watch(fn) -> { rest(bool), stop() }      fn(stats) at once with what is known and again on every change
 *   stats = { on, asked, name, cpu, ram, disk, battery, up }      cpu / ram / disk / battery: 0..100 or null; up: seconds or null
 * Asks every 2 s while the core answers, slower and slower while it does not, never while the page is hidden. */
const NONE = { on: false, name: '', cpu: null, ram: null, disk: null, battery: null, up: null };
const pct = (v) => (typeof v === 'number' && isFinite(v) && v >= 0 && v <= 100 ? v : null);
/** what the core sent, checked; null when it is not the core's answer (a web page, an error) */
export function read(j) {
  if (!j || typeof j !== 'object') return null; const s = { on: true, asked: true, name: String(j.name || '').slice(0, 40), cpu: pct(j.cpu), ram: pct(j.ram), disk: pct(j.disk), battery: pct(j.battery), up: typeof j.up === 'number' && isFinite(j.up) && j.up >= 0 ? j.up : null };
  return s.cpu === null && s.ram === null && s.disk === null ? null : s;
}
export function watch(fn, o = {}) {
  let now = { ...NONE, asked: false }, miss = 0, timer = 0, busy = false, rest = false, dead = false; const D = document, url = o.url || '/api/stats';
  const wait = () => (miss ? Math.min(60000, 2500 * 2 ** Math.min(miss, 5)) : 2000), next = (ms) => { clearTimeout(timer); if (!dead && !rest && !D.hidden) timer = setTimeout(ask, ms); };
  async function ask() {
    if (busy || dead) return; busy = true; let got = null; const c = new AbortController(), t = setTimeout(() => c.abort(), 4000);
    try { const r = await fetch(url, { cache: 'no-store', signal: c.signal, headers: { Accept: 'application/json' } }); if (r.ok) got = read(await r.json()); } catch (_) { /* no core at this address */ }
    clearTimeout(t); busy = false; if (dead) return;
    if (got) { miss = 0; now = got; fn(now); } else { miss += 1; if (!now.on || miss > 1) { const was = now; now = { ...NONE, asked: true }; if (was.on || !was.asked) fn(now); } }
    next(wait());
  }
  const vis = () => (D.hidden ? clearTimeout(timer) : (miss = Math.min(miss, 1), next(0))); D.addEventListener('visibilitychange', vis); fn(now); next(0);
  return { get now() { return now; }, rest(on) { if (rest === !!on) return; rest = !!on; if (rest) clearTimeout(timer); else next(0); }, stop() { dead = true; clearTimeout(timer); D.removeEventListener('visibilitychange', vis); } };
}
export const upFor = (s) => { if (s === null || s === undefined) return ''; const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60); return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m`; };
