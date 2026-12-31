/* jarvis/ready.js: his data is in memory before he asks, one fetch per file, no question waits long, and what must be live never comes from an old copy. node tests/test_jarvis_ready.mjs (2 s) */
import fs from 'node:fs'; import vm from 'node:vm'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), SITE = path.join(HERE, '../tools/web_public'), SRC = fs.readFileSync(path.join(SITE, 'jarvis/ready.js'), 'utf8');
let n = 0, bad = 0; const is = (name, ok, more) => { n++; if (!ok) bad++; console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ' | ' + JSON.stringify(more)}`); }, wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
/** a page: net(url, opts) answers instead of the network; saved = what this phone kept; skip(ms) = time passes */
function page({ net, saved = {} }) {
  const calls = [], T = new EventTarget(), clock = { add: 0 }; class D2 extends Date { static now() { return Date.now() + clock.add; } }
  const w = { location: { href: 'https://site.test/x/renaissance/more.html', origin: 'https://site.test' }, Response, URL, Event, DOMException, Date: D2, setTimeout, clearTimeout, Promise, Object, navigator: { onLine: true }, console,
    addEventListener: T.addEventListener.bind(T), dispatchEvent: T.dispatchEvent.bind(T), document: { hidden: false, currentScript: { src: 'https://site.test/x/jarvis/ready.js?v=1' }, addEventListener: T.addEventListener.bind(T) },
    caches: { match: async (u) => (saved[String(u).replace('https://site.test/x/', '')] !== undefined ? new Response(saved[String(u).replace('https://site.test/x/', '')]) : undefined), keys: async () => [], open: async () => null },
    fetch: (u, o) => { calls.push(String(u)); return net(String(u), o || {}); } };
  w.window = w; vm.runInNewContext(SRC, w); return { w, calls, skip: (ms) => { clock.add += ms; } };
}
const hang = () => new Promise(() => {}), text = async (p) => (await p).text(), timed = async (f) => { const t = Date.now(); let r, e; try { r = await f(); } catch (x) { e = x; } return { r, e, ms: Date.now() - t }; };
const asks = (w, f) => { w.JARVIS_SMART = { ask: f }; return w.JARVIS_SMART.ask('q'); };

{ const P = page({ net: async (u) => { await wait(5); return new Response(u.includes('home') ? 'A' : 'B'); } });
  const r = await Promise.all(['../home.json', '../home.json?t=1', '../home.json?t=2', 'https://site.test/x/home.json'].map((u) => text(P.w.fetch(u, { cache: 'no-store' })))); is('four readers of one file at once = at most two requests, the same words for all', P.calls.length <= 2 && r.every((x) => x === 'A'), P.calls);
  P.calls.length = 0; await text(P.w.fetch('../home.json?t=3')); is('again within 15 seconds: from memory', P.calls.length === 0, P.calls);
  P.skip(20000); await text(P.w.fetch('../home.json?t=4')); is('no question running, 20 seconds later: a fresh one, as before', P.calls.length === 1, P.calls); }

{ let up = true; const P = page({ net: async () => { if (!up) return hang(); return new Response('A'); } }); await P.w.fetch('../board/board.json'); up = false; P.skip(5 * 60e3); P.calls.length = 0;
  const x = await timed(() => asks(P.w, () => text(P.w.fetch('../board/board.json?t=9')))); is('in a question a five minute old file answers at once and is asked for again behind it', x.r === 'A' && x.ms < 50 && P.calls.length === 1, x);
  const y = await timed(() => P.w.JARVIS_SMART.ask()); is('the next question too', y.r === 'A' && y.ms < 50, y); }

{ const P = page({ net: hang, saved: { 'kalshi.json': 'OLD', 'status_feed.json': 'OLD' } }); const x = await timed(() => asks(P.w, () => text(P.w.fetch('../kalshi.json')))); is('no signal: the last good copy on this phone, within a second', x.r === 'OLD' && x.ms < 1100, x);
  let done = false; asks(P.w, () => text(P.w.fetch('../status_feed.json')).then(() => { done = true; })); await wait(1000); is('the PC\'s live report never comes from an old copy', !done); }

{ const P = page({ net: hang }), U = 'https://ntfy.sh/some-topic/json?poll=1&since=70m', G = 'https://api.github.com/repos/a/b/contents/live.json?ref=live'; const x = await timed(() => asks(P.w, () => P.w.fetch(U))); is('an outside address that does not answer: the question goes on after 0.7 s', x.e && x.ms < 900, x);
  P.calls.length = 0; const y = await timed(() => P.w.JARVIS_SMART.ask()); is('and is not waited for again in the next one', y.e && y.ms < 50 && !P.calls.length, y);
  const z = await timed(() => asks(P.w, () => P.w.fetch(G, { headers: { Accept: 'x' } }))); is('GitHub\'s copy of the live report has the same limit', z.e && z.ms < 900, z); }

{ const P = page({ net: hang }); const p = P.w.fetch('https://ntfy.sh/t/json?poll=1').catch((e) => e); await wait(50); let told = 0; P.w.addEventListener('jarvis:asking', () => told++); const x = await timed(() => asks(P.w, () => p)); is('asked before the question began: the question still waits 0.7 s at most, and the page hears that he asks', x.ms < 900 && told === 1, [x, told]); }

{ const seen = []; const P = page({ net: async (u, o) => { seen.push([u, o]); return new Response('A'); } }), H = { headers: { Authorization: 'Bearer x', Accept: 'y' } };
  await P.w.fetch('https://api.github.com/repos/a/b/contents/live.json', H); await P.w.fetch('https://api.github.com/repos/a/b/contents/live.json', H); await P.w.fetch('../home.json', { method: 'POST', body: '1' }); await P.w.fetch('https://api.example.com/v1', { method: 'POST', body: '1', headers: { a: '1' } });
  is('a request with a key, or with a body, goes through untouched every time', seen.length === 4 && seen[0][1] === H && seen[1][1] === H, seen.length); }

{ const P = page({ net: async () => new Response('A') }); P.w.JARVIS_SMART = { ask: async () => 1 }; P.w.dispatchEvent(new Event('jarvis:smart')); await P.w.JREADY.ready; const c = P.calls.slice(), site = c.map((u) => path.join(SITE, u.replace(/^\/x\//, '')));
  is('all files behind his usual questions are fetched once before he asks', c.length > 50 && new Set(c).size === c.length && P.w.JREADY.files() === c.length, [c.length, P.w.JREADY.files()]); const gone = site.filter((f) => !fs.existsSync(f) && !/\/web_public\/(?:home|kalshi|money\/truth|money\/index)\.json$/.test(f)); is('each of them is really on the site (four are made when it is published)', gone.length === 0, gone);
  const kb = Math.round(site.filter((f) => fs.existsSync(f)).reduce((a, f) => a + fs.statSync(f).size, 0) / 1024); is('and together they stay small (under 2.5 MB before packing)', kb < 2500, kb); console.log('  ', c.length, 'files,', kb, 'KB');
  P.calls.length = 0; P.w.document.hidden = true; P.skip(3e5); await P.w.JREADY.warm(); is('a page nobody looks at fetches nothing', P.calls.length === 0, P.calls); }

{ const P = page({ net: async () => new Response('A') }), c = new AbortController(); c.abort(); const x = await timed(() => P.w.fetch('../home.json', { signal: c.signal })); is('a reader that gave up is told so', x.e && x.e.name === 'AbortError', x); }
console.log(`${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
