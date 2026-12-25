// node harness of tests/test_chartdata.py: nq/chartdata.js on a made clock, with a made PC and the site's real recorded files.
const fs = require('fs'), path = require('path'), NQ = path.join(__dirname, '../tools/web_public/nq');
const C = require(path.join(NQ, 'chartdata.js'));
let fails = 0, n = 0;
const check = (name, ok, d) => { n++; if (!ok) fails++; console.log((ok ? '  ok  ' : '[FAIL] ') + name + (ok ? '' : '  -> ' + JSON.stringify(d === undefined ? null : d).slice(0, 400))); };
const ny = (s) => { let u = Date.parse(s + 'Z') / 1000; return u - C.wall(u) + u; };          // '2026-12-28T10:00:00' New York -> true unix s
const flush = () => new Promise((r) => setImmediate(r));

function world(at, o = {}) {
  const W = { t: at * 1000, q: [], id: 0, calls: [], pc: o.pc || null, store: {}, vis: 'visible', L: {}, slow: 0, skew: o.skew || 0 };
  W.setTimeout = (f, ms) => { W.q.push({ at: W.t + Math.max(0, ms), f, id: ++W.id }); return W.id; };
  W.clearTimeout = (id) => { W.q = W.q.filter((x) => x.id !== id); };
  W.run = async (s) => { const end = W.t + s * 1000; await settle(); for (;;) { W.q.sort((a, b) => a.at - b.at || a.id - b.id); const x = W.q[0]; if (!x || x.at > end) break; W.q.shift(); W.t = Math.max(W.t, x.at); x.f(); await settle(); } W.t = end; };
  const settle = async () => { for (let i = 0; i < 12; i++) await flush(); };
  W.fetch = async (u, opt) => {
    W.calls.push([u, opt || {}, W.t]);
    if (/ts\.net|^\/api/.test(u)) {
      const pc = W.pc; if (!pc || pc.down) { if (pc && pc.hang) return new Promise(() => {}); throw new TypeError('Load failed'); }
      if (pc.old) { if (opt.mode === 'no-cors') return { ok: false, status: 0 }; throw new TypeError('CORS'); }
      const j = pc.answer(u, W.t / 1000 + W.skew); return { ok: !j.status, status: j.status || 200, json: async () => JSON.parse(JSON.stringify(j)) };
    }
    if (/ntfy/.test(u)) return { ok: true, status: 200, text: async () => 'post' };
    const p = path.join(NQ, u); return fs.existsSync(p) && !o.nofiles ? { ok: true, status: 200, json: async () => JSON.parse(fs.readFileSync(p, 'utf8')) } : { ok: false, status: 404 };
  };
  W.storage = { getItem: (k) => (k in W.store ? W.store[k] : null), setItem: (k, v) => { W.store[k] = String(v); }, removeItem: (k) => { delete W.store[k]; } };
  const bus = () => ({ addEventListener: (k, f) => { (W.L[k] = W.L[k] || []).push(f); }, removeEventListener: (k, f) => { W.L[k] = (W.L[k] || []).filter((x) => x !== f); } });
  W.document = { get visibilityState() { return W.vis; }, ...bus() }; W.window = { location: { pathname: o.path || '/nq/terminal.html' }, ...bus() };
  W.fire = (k) => (W.L[k] || []).slice().forEach((f) => f());
  W.data = C.create({ fetch: W.fetch, storage: W.storage, now: () => W.t, setTimeout: W.setTimeout, clearTimeout: W.clearTimeout, document: W.document, window: W.window, ...(o.opts || {}) });
  W.seen = []; W.data.subscribe((s, why) => W.seen.push([why, s, W.t]));
  W.pcCalls = () => W.calls.filter((c) => /chartlink/.test(c[0]));
  return W;
}
// a made PC: a trade every 0.5 s since 18:00 the evening before; totals per 5-minute bar, cells touched since n (the contract of engine/chartlink.py)
function PC(from, o = {}) {
  const px = (i) => 21000 + Math.round(Math.sin(i / 400) * 160) * 0.25, P = { epoch: 'e1', sym: 'NQ 03-27', stop: Infinity, extra: 0 };
  P.bars = (upto, since, keep) => { const last = Math.floor((Math.min(upto, P.stop) - from) * 2), out = {}; const t0 = Math.floor((from + last / 2) / 300) * 300 - (keep - 1) * 300;
    for (let i = Math.max(0, Math.ceil((t0 - from) * 2)); i <= last; i++) { const t = Math.floor((from + i / 2) / 300) * 300, p = px(i), b = out[t] || (out[t] = [t, p, p, p, p, 0, 0, {}, {}]); b[2] = Math.max(b[2], p); b[3] = Math.min(b[3], p); b[4] = p; b[5] += 2; b[6] += i % 3 ? 2 : -2; const c = Math.floor(p / 2) * 2, x = b[7][c] || (b[7][c] = [c, 0, 0]); x[i % 3 ? 1 : 2] += 2; b[8][c] = i + 1; }
    return { last, rows: Object.values(out).sort((a, b) => a[0] - b[0]).map((b) => b.slice(0, 7).concat([Object.values(b[7]).filter((c) => b[8][c[0]] > since).sort((a, z) => a[0] - z[0])])) }; };
  P.answer = (u, t) => {
    if (P.status) return { status: P.status }; if (P.empty) return { ok: false, why: 'no NQ trade recorded yet' };
    const q = new URL(u, 'https://x.test').searchParams, head = { ok: true, v: 1, server_ms: t * 1000 };
    if (/bars$/.test(u)) { const b = P.bars(t, 0, 400).rows; return { ...head, building: false, bars: b.map((r) => r.slice(0, 5)), fp: { rows: b.slice(0, -1) } }; }
    const same = q.get('epoch') === P.epoch, r = P.bars(t, same ? +q.get('n') : 0, 3);
    return { ...head, epoch: P.epoch, n: r.last + 1, sym: P.sym, last: px(r.last), last_ms: (from + r.last / 2) * 1000, behind: false, bars: r.rows };
  };
  return Object.assign(P, o);
}
const same = (s, pc, t) => { const w = pc.bars(t, 0, 400).rows.filter((r) => C.sessionOf(C.wall(r[0])) === s.day); return JSON.stringify(s.bars.map((b) => [b.t, b.o, b.h, b.l, b.c, b.v, b.d, b.cells])) === JSON.stringify(w.map((r) => [C.wall(r[0]), ...r.slice(1)])); };
const KEYS = ['mode', 'asOf', 'words', 'day', 'tf', 'tick', 'bars', 'last', 'levels', 'vwap', 'profile', 'trades', 'mock'];
const URLPC = 'https://olympus-pc.tail1234.ts.net:8444', OPEN = ny('2026-12-28T10:02:00'), FROM = ny('2026-12-27T18:00:00');

(async () => {
  // a. the recorded session
  let W = world(ny('2026-12-25T15:30:00')); W.data.start(); await W.run(1);
  let s = W.data.state();
  check('a. no PC on this phone: the last recorded session, the brief\'s shape', KEYS.every((k) => k in s) && s.mode === 'last' && s.day === '2026-12-23' && s.words === "Closed. Wednesday's session." && s.tf === 5 && s.tick === 0.25, s && s.words);
  const strip = JSON.parse(fs.readFileSync(path.join(NQ, 'of_strip.json'))), room = JSON.parse(fs.readFileSync(path.join(NQ, 'of_room.json')));
  if (strip.day === s.day) check('a. every recorded bar with its volume and cells, exactly as in the file', strip.bars.every((b) => { const m = s.bars.find((x) => new Date(x.t * 1000).toISOString().slice(11, 16) === b.t && x.cells); return m && m.o === b.o && m.h === b.h && m.l === b.l && m.c === b.c && m.v === b.v && m.d === b.d && JSON.stringify(m.cells) === JSON.stringify(b.cells); }));
  check('a. hours without order flow say null, not 0', s.bars.filter((b) => !b.cells).every((b) => b.v === null && b.d === null && b.cells === null) && s.bars.some((b) => !b.cells));
  if (room.day === s.day) check('a. levels = the order flow room\'s (within a point: two contracts sizes of the same index)', room.levels.every((l) => { const id = { pdh: 'pdh', pdl: 'pdl', onh: 'onh', onl: 'onl', orh: 'orh', orl: 'orl' }[l.name], m = s.levels.find((x) => x.id === id); return m && Math.abs(m.px - l.px) <= 1; }), s.levels);
  check('a. a taken level names the first bar beyond it', s.levels.filter((l) => l.taken).every((l) => { const b = s.bars.find((x) => x.t === l.taken); return l.side === 'above' ? b.h > l.px : b.l < l.px; }));
  check('a. trades are marked as the rules\' test, no $ and no account', s.trades.length && s.trades.every((t) => t.src === 'test' && !/usd|acct|qty/.test(Object.keys(t).join())), s.trades);
  check('a. it never asked a PC or the public price feed', !W.pcCalls().length && !W.calls.some((c) => /ntfy|status_feed/.test(c[0])));
  W.t = ny('2026-12-28T10:00:00') * 1000; await W.run(1.2); check('a. the market opens, still no live source: says so', W.data.state().words === "Not live. Wednesday's session.", W.data.state().words);
  await W.data.open('2026-12-22'); await W.run(1); check('a. open(day): another recorded session', W.data.state().day === '2026-12-22' && W.data.state().bars.length > 200, W.data.state().day);
  W.data.setMock([{ id: 'm' }]); check('a. setMock: shown on that day', W.data.state().mock.length === 1);
  W.data.open(null); await W.run(1); check('a. ... and back; the mock of the other day is gone', W.data.state().day === '2026-12-23' && W.data.state().mock.length === 0);

  // b. live
  const live = async (o) => { const w = world(OPEN, { pc: PC(FROM), ...o }); w.store[C.KEY] = JSON.stringify({ url: URLPC }); w.data.start(); await w.run(3); return w; };
  W = await live(); s = W.data.state();
  check('b. paired: his PC\'s bars, live, the age in words', s.mode === 'live' && /^Live, \d s ago$/.test(s.words) && s.day === '2026-12-28' && s.sym === 'NQ 03-27' && s.link === 'ok', s.words);
  check('b. one switch from the recorded day to live, whole, never half a picture', W.seen.filter((x) => x[0] === 'reset').length <= 2 && W.seen.every((x) => x[1].bars.length > 150));
  const before = s.bars; await W.run(1); const af = W.data.state().bars;
  check('b. a second later: the forming bar is a new object, every other bar the same object', af.slice(0, -1).every((b, i) => b === before[i]) && af[af.length - 1] !== before[before.length - 1]);
  await W.run(600); s = W.data.state();
  check('b. ten minutes on: every bar and cell = the PC\'s own totals', same(s, W.pc, W.pcCalls().slice(-1)[0][2] / 1000), s.bars.length);
  const k0 = W.pcCalls().length; await W.run(60); const per = (W.pcCalls().length - k0) / 60;
  check('b. about one light question a second, the whole session asked only once', per > 0.8 && per < 1.2 && W.pcCalls().filter((c) => /bars$/.test(c[0])).length === 1, per);
  check('b. no cookie, no referrer, no store, nothing but GET', W.pcCalls().every((c) => c[1].credentials === 'omit' && c[1].referrerPolicy === 'no-referrer' && c[1].cache === 'no-store' && !c[1].method));
  check('b. words tell the age every second', new Set(W.seen.slice(-40).map((x) => x[1].words)).size >= 1 && W.seen.slice(-40).every((x) => x[2] / 1000 - x[1].asOf < 4));
  // quiet, then the PC goes
  W.pc.stop = W.t / 1000; await W.run(30); check('b. nobody trades: live but quiet, the age grows', /^Live but quiet, last trade (29|30|31) s ago$/.test(W.data.state().words), W.data.state().words);
  await W.run(60); check('b. ... after a minute it is no longer called live', W.data.state().mode === 'delayed', W.data.state().words);
  W.pc.stop = Infinity; await W.run(3); check('b. ... and back', W.data.state().mode === 'live');
  W.pc.down = true; const bars = W.data.state().bars; await W.run(4); check('b. four seconds of no answer: the age only', W.data.state().mode === 'live', W.data.state().words);
  await W.run(6); s = W.data.state(); check('b. the PC stops answering: not live, says since when, the picture stays', s.mode === 'delayed' && /^No answer from your PC\. Last price \d+ s ago$/.test(s.words) && s.bars.length >= bars.length && s.src === 'link', s.words);
  const k1 = W.pcCalls().length; await W.run(600); check('b. ... it asks less and less (at most twice in 30 s)', W.pcCalls().length - k1 < 75, W.pcCalls().length - k1);
  W.pc.down = false; W.pc.epoch = 'e2'; await W.run(32); s = W.data.state(); check('b. it is back (restarted): live again, the missed bars filled', s.mode === 'live' && same(s, W.pc, W.pcCalls().slice(-1)[0][2] / 1000), s.words);
  // sleep
  W.vis = 'hidden'; W.fire('visibilitychange'); const k2 = W.calls.length; await W.run(3000); check('b. hidden: not one request, no timer left', W.calls.length === k2 && W.q.length === 0, W.q.length);
  const e0 = W.seen.length; W.vis = 'visible'; W.fire('visibilitychange'); check('b. woken after 50 minutes: the true age at once, before any answer', W.seen.length > e0 && !/^Live/.test(W.seen[e0][1].words), W.seen[e0] && W.seen[e0][1].words);
  await W.run(2); s = W.data.state(); check('b. ... then live, no hole in the bars', s.mode === 'live' && same(s, W.pc, W.pcCalls().slice(-1)[0][2] / 1000) && s.bars.every((b, i) => !i || b.t - s.bars[i - 1].t === 300));
  W.fire('pageshow'); W.fire('online'); W.fire('pageshow'); await W.run(20); const k3 = W.pcCalls().length; await W.run(20); check('b. three wake-ups at once never start two askers', W.pcCalls().length - k3 <= 22, W.pcCalls().length - k3);
  W.pc.down = true; W.pc.hang = true; await W.run(12); check('b. a PC that hangs is a PC that does not answer', /^No answer/.test(W.data.state().words)); W.pc.hang = W.pc.down = false; await W.run(35); check('b. ... and back', W.data.state().mode === 'live');
  W.pc.epoch = 'r'; W.pc.sym = 'NQ 06-27'; await W.run(3); check('b. the contract rolls: a new picture', W.seen.slice(-6).some((x) => x[0] === 'reset') && W.data.state().sym === 'NQ 06-27');
  W.data.stop(); await W.run(0.1); const k4 = W.calls.length; await W.run(60); check('b. stop(): silent, no timer, no listener', W.calls.length === k4 && !W.q.length && Object.values(W.L).every((x) => !x.length));

  // c. clocks, sessions, trouble
  W = await live({ skew: -47 }); check('c. the PC\'s clock 47 s behind: the age is still right', /^Live, \d s ago$/.test(W.data.state().words), W.data.state().words);
  W = await live({ skew: 300 }); check('c. ... 5 minutes ahead', /^Live, \d s ago$/.test(W.data.state().words), W.data.state().words);
  W = world(ny('2026-12-28T16:59:30'), { pc: PC(FROM, { stop: ny('2026-12-28T17:00:00') }) }); W.store[C.KEY] = JSON.stringify({ url: URLPC }); W.data.start(); await W.run(180);
  check('c. 17:00: closed, today\'s session stays', W.data.state().words === "Closed. Monday's session." && W.data.state().day === '2026-12-28', W.data.state().words);
  // red team 12-25: a slow PC clock, a dead feed, a short gap, a roll in the middle of a bar
  const slow = PC(FROM), slowA = slow.answer; slow.answer = (u, t) => { const j = slowA(u, t); j.server_ms -= 300000; return j; };      // prices timed by the exchange, the PC's own clock 5 min slow
  W = await live({ pc: slow }); check('c. the PC\'s clock 5 min slow: never called live, the reason in plain words', W.data.state().src === 'link' && W.data.state().mode !== 'live' && /clock is slow/.test(W.data.state().words), W.data.state().words);
  W.pc.stop = W.t / 1000; W.seen.length = 0; await W.run(420); check('c. ... and the feed dies: a frozen price never says Live, for 7 minutes', W.seen.length > 50 && W.seen.every((x) => x[1].mode !== 'live' && !/^Live/.test(x[1].words)), W.seen.filter((x) => /^Live/.test(x[1].words)).length);
  const drift = PC(FROM), driftA = drift.answer; let lag = 0; drift.answer = (u, t) => { const j = driftA(u, t); j.server_ms -= lag * 1000; return j; };
  W = await live({ pc: drift }); W.pc.stop = W.t / 1000; for (let i = 0; i < 90; i++) { lag++; await W.run(1); }          // the PC's clock stands still with the price
  check('c. the price freezes and so does the PC\'s clock: the phone\'s own watch ends "Live"', W.data.state().mode !== 'live', W.data.state().words);
  { const w = world(OPEN, { pc: PC(FROM) }); let m = 0; w.store[C.KEY] = JSON.stringify({ url: URLPC }); const t0 = w.t; let back = 0;
    const d = C.create({ fetch: w.fetch, storage: w.storage, now: () => w.t - back, mono: () => w.t - t0, setTimeout: w.setTimeout, clearTimeout: w.clearTimeout, document: w.document, window: w.window }); d.start(); await w.run(3); w.pc.down = true; back = 3600000; await w.run(20);
    check('c. the PC is gone and the phone\'s clock jumps back an hour: still "No answer"', /^No answer/.test(d.state().words) && d.state().mode !== 'live', d.state().words); d.stop(); void m; }
  W = await live(); W.pc.old = true; W.seen.length = 0; await W.run(13); W.pc.old = false; const gap0 = W.t; let up = 0; for (let i = 0; i < 30 && !up; i++) { await W.run(0.5); if (W.data.state().mode === 'live') up = W.t - gap0; }
  check('c. a 13 s gap: live again within 5 s, never "older version"', up && up <= 5000 && W.seen.every((x) => x[1].link !== 'old' && !/older/.test(x[1].linkWhy)), [up, W.data.state().link]);
  W = await live({ pc: PC(FROM, { old: true }) }); const o0 = W.pcCalls().length; await W.run(50); check('c. a PC that never answered and is older: asked once a minute', W.data.state().link === 'old' && W.pcCalls().length - o0 <= 2, W.pcCalls().length - o0);
  const roll = PC(FROM), rollA = roll.answer; let rolled = 0; roll.answer = (u, t) => { const j = rollA(u, t); if (rolled && /bars$/.test(u)) j.fp.rows = roll.bars(rolled, 0, 400).rows;      /* the day file still holds the old contract's forming bar */ if (rolled && /now/.test(u)) { const b = j.bars[j.bars.length - 1], k = 230; j.sym = 'NQ 06-27'; j.epoch = 'r2'; j.last += k; j.bars = [[b[0], j.last, j.last, j.last, j.last, 2 + Math.floor(t - rolled), 1, []]]; } return j; };
  W = await live({ pc: roll }); const p0 = W.data.state().last; rolled = W.t / 1000; await W.run(3); const got = []; for (let i = 0; i < 40; i++) { await W.run(1); const want = roll.answer('/now?epoch=r2&n=0', W.pcCalls().slice(-1)[0][2] / 1000).last; got.push([W.data.state().last, want]); }
  check('c. the contract rolls in the middle of a bar: the price moves on with the new contract', got[0][0] > p0 + 150 && got.every((x) => x[0] === x[1]) && new Set(got.map((x) => x[0])).size > 3, got.slice(-3));
  check('c. ... and the listeners hear it', W.seen.slice(-20).some((x) => x[0] === 'tick'));
  for (const [name, pc, link, re] of [['nothing there', { down: true }, 'lost', /Tailscale/], ['an older version', { old: true }, 'old', /older/], ['switched off', { status: 503 }, 'off', /LIVE_LINK/], ['no NinjaTrader', { empty: true }, 'nodata', /NinjaTrader/]]) {
    W = await live({ pc: Object.assign(PC(FROM), pc) }); s = W.data.state(); check(`c. ${name}: the recorded day stays, the reason in plain words`, s.src === 'file' && s.mode === 'last' && s.link === link && re.test(s.linkWhy), [s.link, s.linkWhy]);
    if (name === 'nothing there') { W.pc.down = false; await W.run(35); check('c. ... he turns the PC on: live by itself', W.data.state().mode === 'live'); }
  }
  W = await live({ path: '/site/nq/terminal.html' }); check('c. the page served by the PC itself needs no pairing', W.pcCalls().every((c) => c[0].startsWith('/api/')) && W.data.state().mode === 'live');
  W = world(OPEN, { nofiles: true }); W.data.start(); await W.run(5); check('c. no file and no PC: null, never an invented bar', W.data.state() === null && !W.seen.length);
  const junk = PC(FROM), good = junk.answer; junk.answer = (u, t) => { const j = good(u, t); if (/now/.test(u)) { j.bars.push([j.bars[2][0], 'x', null, 5, 6], null, [j.bars[2][0], 10, 5, 20, 7, 1e9, 0, []]); } return j; };
  W = await live({ pc: junk }); await W.run(20); check('c. junk rows from the PC never reach the chart', W.data.state().mode === 'live' && W.data.state().bars.every((b) => b.h >= b.l && b.l > 1000 && b.h >= b.c), W.data.state().bars.slice(-1));

  // d. the public candles stay off until he decides
  const nqbars = { feedUrls: () => ['https://ntfy.sh/x'], parseVerified: async () => ({}), unpack: () => { const t = Math.floor(OPEN / 300) * 300, r = []; for (let i = 40; i >= 0; i--) r.push([t - i * 300, 21000, 21002, 20999, 21001]); return r; } };
  W = world(OPEN, { opts: { nqbars } }); W.data.start(); await W.run(5); check('d. public candles: off by default, not even asked for', W.data.state().src === 'file' && !W.calls.some((c) => /ntfy|status_feed/.test(c[0])));
  W = world(OPEN, { opts: { nqbars, publicPrices: 'delayed' } }); W.data.start(); await W.run(5); s = W.data.state();
  check('d. if he says yes: never newer than 10 minutes, marked delayed with its time', s.mode === 'delayed' && OPEN - s.asOf >= 600 && s.bars[s.bars.length - 1].t + 300 <= C.wall(OPEN) - 595 && /^Delayed\. Prices as of 9:50 AM ET/.test(s.words), s.words);

  // e. pairing
  const ok = ['https://olympus-pc.tail1234.ts.net', 'https://olympus-pc.tail1234.ts.net:8444/', 'OLYMPUS-PC.tail1234.ts.net:8444', ' https://dcondax1-wq.github.io/nq/pair.html#pc=https%3A%2F%2Folympus-pc.tail1234.ts.net%3A8444'];
  check('e. the code, the link, a typed address', ok.map(C.parsePair).join(' ') === ['https://olympus-pc.tail1234.ts.net', URLPC, URLPC, URLPC].join(' '), ok.map(C.parsePair));
  const bad = ['http://olympus-pc.tail1234.ts.net', 'https://evil.example', 'https://a.b.ts.net.evil.example', 'https://evil.example/#pc=https://evil.example', 'https://x@a.b.ts.net', 'https://a.b.c.ts.net', 'javascript:alert(1)', '', null, 'https://ts.net', '#pc=%zz', 'https://192.168.1.2:8766'];
  check('e. anything else is refused', bad.every((x) => C.parsePair(x) === null), bad.filter((x) => C.parsePair(x)));
  W = world(OPEN); check('e. saved, read, forgotten; a blocked storage is not an error', C.savePair(ok[1], W.storage) === URLPC && C.readPair(W.storage) === URLPC && C.clearPair(W.storage) && C.readPair(W.storage) === null && C.savePair(ok[0], { setItem() { throw 1; } }) === null);
  // f. winter / summer time, market hours
  check('f. New York time across the clock change', [['2026-03-08T06:59:59Z', '01:59:59'], ['2026-03-08T07:00:00Z', '03:00:00'], ['2026-11-01T05:59:59Z', '01:59:59'], ['2026-11-01T06:00:00Z', '01:00:00']].every(([u, w]) => new Date(C.wall(Date.parse(u) / 1000) * 1000).toISOString().slice(11, 19) === w));
  check('f. market hours: the break, the weekend, Christmas', [['2026-12-28T10:00:00', 1], ['2026-12-28T17:30:00', 0], ['2026-12-28T18:00:00', 1], ['2026-12-25T10:00:00', 0], ['2026-12-24T18:30:00', 0], ['2026-12-27T17:59:00', 0], ['2026-12-27T18:00:00', 1], ['2027-01-02T12:00:00', 0]].every(([t, o]) => C.marketOpen(Date.parse(t + 'Z') / 1000) === !!o));
  console.log(`\n${n - fails}/${n} passed`); process.exit(fails ? 1 : 0);
})().catch((e) => { console.log('[FAIL] harness', e); process.exit(1); });
