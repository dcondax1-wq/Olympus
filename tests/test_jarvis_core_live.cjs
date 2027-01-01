// JARVIS's core, the answer card, the Night report and Glance in a real browser (team wave 12-25):  node tests/test_jarvis_core_live.cjs  (~40 s)
//   a. the PC off (frozen Dec 24 files, the clock on that night): the core draws, rests, listens (hear), thinks, speaks (the loudness of his voice moves it), ends idle
//   b. an answer: lead line, source line, one card, no sideways scroll, every tap 44 px; ?ask= asked at once and the address cleaned
//   c. reduced motion: one still picture (no new frames), the states still show
//   d. the PC live (tests/fixtures/truth/pc_post.json): the numbers in "Right now" are the PC's
//   e. the Night report and Glance: 5 accounts from the last report, the next dates, no click that is Claude's to give, no signal = says so
// No network: only the local port; everything else is refused. Needs the preinstalled Playwright (SKIP without it).
'use strict';
const { hum } = require('./fixtures/humming_voice.js'), http = require('http'), fs = require('fs'), path = require('path');
let pw; try { pw = require('./_still.cjs'); } catch (e) { console.log('SKIP: no playwright for node here'); process.exit(0); }
const HERE = __dirname, ROOT = path.join(HERE, '..', 'tools', 'web_public');
const MT = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', png: 'image/png', woff2: 'font/woff2', webmanifest: 'application/manifest+json' };
const DEC = JSON.parse(fs.readFileSync(path.join(HERE, 'fixtures', 'jarvis30', 'dec24.json'), 'utf8')), NIGHT = new Date('2026-12-25T01:00:00Z');
const POST = JSON.parse(fs.readFileSync(path.join(HERE, 'fixtures', 'truth', 'pc_post.json'), 'utf8')), LIVE = (POST.brd.t + 120) * 1000;
let ok = 0, bad = 0; const check = (n, c, info) => { c ? ok++ : bad++; console.log(`${c ? 'PASS' : 'FAIL'} ${n}${c ? '' : '  -> ' + JSON.stringify(info).slice(0, 500)}`); };
const HANDS = /\bphrase\b|START_BOT|\bby hand\b|\barm (it|the|your)\b|place (a|1|one) /i;

(async () => {
  const srv = http.createServer((q, r) => { let f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MT[f.split('.').pop()] || 'application/octet-stream' }); r.end(b); }); });
  await new Promise((g) => srv.listen(0, '127.0.0.1', g)); const O = 'http://127.0.0.1:' + srv.address().port, br = await pw.chromium.launch();
  async function open(pg, o = {}) {
    const c = await br.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, reducedMotion: o.rm ? 'reduce' : 'no-preference', serviceWorkers: 'block' });
    await c.route('**/*', (r) => { const u = r.request().url();
      if (o.live && u.startsWith('https://ntfy.sh/')) { const t = LIVE / 1000 - 120, d = JSON.parse(JSON.stringify(POST)); for (const b of [d, d.reporter, d.pc_verdict, d.pc]) if (b) b.t = t; return r.fulfill({ contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: JSON.stringify({ id: 'x', time: t, event: 'message', topic: 't', message: JSON.stringify(d) }) + '\n' }); }
      if (!u.startsWith(O)) return r.abort(); const k = new URL(u).pathname.slice(1); if (o.live && k === 'home.json') return r.fulfill({ contentType: 'application/json', body: fs.readFileSync(path.join(HERE, 'fixtures', 'truth', 'site', 'home.json'), 'utf8') }); if (o.live && k === 'status_feed.json') return r.fulfill({ contentType: 'application/json', body: '{"ntfy":"https://ntfy.sh","topic":"t"}' });
      if (o.none && k.endsWith('.json')) return r.abort(); if (!o.live && k in DEC) return DEC[k] ? r.fulfill({ contentType: 'application/json', body: JSON.stringify(DEC[k]) }) : r.fulfill({ status: 404 }); return r.continue(); });
    await c.addInitScript(() => { try { sessionStorage.setItem('oly.intro.off', '1'); } catch (e) { /* */ }
      class SR { start() { window.__rec = this; setTimeout(() => this.onspeechstart && this.onspeechstart(), 60); } stop() { this.onend && this.onend(); } abort() {} hear(t, f) { const x = [{ transcript: t }]; x.isFinal = f; this.onresult && this.onresult({ results: [x], resultIndex: 0 }); } }
      window.SpeechRecognition = window.webkitSpeechRecognition = SR; });
    await hum(c, { pace: 0.05 });
    const p = await c.newPage(); p.errs = []; p.on('pageerror', (e) => p.errs.push(String(e)));
    if (o.clock) { await p.clock.install({ time: o.clock }); } await p.goto(O + '/' + pg); return p;
  }
  const ready = (p) => p.waitForFunction(() => document.getElementById('ans').dataset.ready === '1' && window.JARVIS_SMART && window.JARVIS_SMART.status().brain === 'brain', null, { timeout: 60000 });
  const state = (p) => p.evaluate(() => ({ s: document.querySelector('#jhud').dataset.state, w: document.querySelector('.jcore-s').textContent, f: window.__jhud.frames, m: window.__jhud.motion, rest: document.querySelector('#jhud').dataset.rest, lv: window.__jhud.level }));
  const fits = (p) => p.evaluate(() => ({ w: document.documentElement.scrollWidth, small: [...document.querySelectorAll('.jv a,.jv button,.jv summary,.jv input')].filter((e) => e.checkVisibility()).filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 43.5; }).map((e) => e.id || e.textContent.slice(0, 20)) }));
  const count = (p) => p.evaluate(() => +(document.getElementById('ans').dataset.n || 0));

  const A = async () => {
    const p = await open('renaissance/more.html', { clock: NIGHT }); await ready(p); await p.waitForFunction(() => document.querySelector('#jhud').dataset.rest === '1', null, { timeout: 20000 }).catch(() => {}); await p.waitForTimeout(1500);
    const a = await state(p); await p.waitForFunction((f) => window.__jhud.frames > f, a.f, { timeout: 6000 }).catch(() => {}); const b = await state(p);          // a loaded machine draws slowly; a core that stands still is red all the same
    check('a. the core draws (frames grow), the day and hour, at rest while the PC is off', b.f > a.f && a.s === 'idle' && a.w === 'Thursday evening' && a.rest === '1', [a, b]);
    await p.evaluate(() => { window.__st = []; const h = document.querySelector('#jhud'); new MutationObserver(() => window.__st.push(h.dataset.state)).observe(h, { attributes: true, attributeFilter: ['data-state'] }); const J = window.__jhud; window.__n = { hear: 0, sound: [], core: [] }; const f = J.hear; J.hear = (...x) => { window.__n.hear++; return f(...x); }; const R = window.JHOME && window.JHOME.room, g = R && R.level; let drawn = 0; if (g) R.level = (v) => { drawn = v; return g.call(R, v); };
      addEventListener('jarvis:level', (e) => { if (h.dataset.state === 'speaking' && e.detail.out && !e.detail.est) { window.__n.sound.push(e.detail.out); window.__n.core.push(+drawn.toFixed(3)); } }); });      // the loudness measured in the sound itself, and the last one the picture of the core was given
    await p.click('#mic'); await p.waitForTimeout(150); const l = await state(p);
    await p.evaluate(() => { window.__rec.hear('how much', false); }); const n0 = await count(p);
    check('a. the mic: Listening, and a heard word moves the core', l.s === 'listening' && l.w === 'Listening' && await p.evaluate(() => window.__n.hear > 0 && window.__jhud.level > 0), l);
    await p.evaluate(() => { const r = window.__rec; r.hear('how much room does ATLAS have', true); r.onend && r.onend(); });
    await p.waitForFunction((n) => +(document.getElementById('ans').dataset.n || 0) > n, n0, { timeout: 15000 }); await p.waitForFunction(() => window.__n.sound.length > 20, null, { timeout: 8000 }).catch(() => {});
    await p.waitForFunction(() => document.querySelector('#jhud').dataset.state === 'idle', null, { timeout: 20000 }).catch(() => {});
    const z = await p.evaluate(() => ({ st: window.__st, n: window.__n, said: window.__said.join(' '), a: document.getElementById('ansa').textContent, lead: (document.querySelector('#ansa .lead') || {}).textContent, from: document.getElementById('ansFrom').textContent, s: document.querySelector('#jhud').dataset.state })); const { sound, core } = z.n; z.n = { hear: z.n.hear, sound: sound.length, loud: Math.max(...sound), core: [Math.min(...core), Math.max(...core)], steps: new Set(core).size };
    check('a. listening -> thinking -> speaking -> idle; the core moves with the real loudness of his voice; the answer is read aloud', ['listening', 'thinking', 'speaking'].every((x) => z.st.includes(x)) && z.st.indexOf('thinking') < z.st.lastIndexOf('speaking') && sound.length > 20 && z.n.loud > 0.3 && z.n.core[1] > 0.3 && z.n.core[1] - z.n.core[0] > 0.2 && z.n.steps > 10 && /546|five hundred and forty-six/i.test(z.said) && z.s === 'idle', z);
    check('b. the answer: the number leads, its source under it', /\$546/.test(z.lead || '') && /last report/i.test(z.from), z);
    for (const t of await p.$$eval('#sugg button', (x) => x.map((b) => b.textContent))) { const n = await count(p); await p.evaluate((q) => [...document.querySelectorAll('#sugg button')].find((b) => b.textContent === q).click(), t); await p.waitForFunction((k) => +(document.getElementById('ans').dataset.n || 0) > k, n, { timeout: 15000 });
      const r = await p.evaluate(() => [document.getElementById('ansa').textContent, document.getElementById('ansFrom').textContent, document.getElementById('ansFrom').hidden]); check(`b. chip "${t}": answered with a source, no click that is Claude's`, r[0].length > 15 && !r[2] && r[1] && !HANDS.test(r[0]), r); }
    await p.evaluate(() => document.querySelectorAll('.jfold').forEach((d) => { d.open = true; })); const f = await fits(p);
    check('b. 390 wide, every tap 44 px, 0 page errors', f.w === 390 && !f.small.length && !p.errs.length, [f, p.errs]); await p.context().close();
  };
  const B = async () => {
    const p = await open('renaissance/more.html?ask=' + encodeURIComponent('when does trading come back'), { clock: NIGHT, rm: true }); await p.waitForFunction(() => +(document.getElementById('ans').dataset.n || 0) >= 1, null, { timeout: 60000 });
    const r = await p.evaluate(() => [document.getElementById('ansq').textContent, document.getElementById('ansa').textContent, location.search]); check('b. ?ask=: asked at once, right, the address cleaned', r[0] === 'when does trading come back' && /Jan 5/.test(r[1]) && r[2] === '', r);
    // he reads the whole answer aloud, once, and is quiet right after: as long as its words take (the stand-in hums 15 letters a second), never a fixed number of seconds
    const long = (await p.evaluate(() => document.getElementById('ansa').textContent.length)) / 15 * 1000, t0 = Date.now(); await p.waitForTimeout(2500); await p.waitForFunction(() => document.querySelector('#jhud').dataset.state === 'idle', null, { timeout: long * 1.25 + 6000 }).catch(() => {});
    const said = await p.evaluate(() => window.__said), took = Date.now() - t0; check('b. he reads the answer once and stops with its last word', new Set(said).size === said.length && said.length > 1 && took < long * 1.25 + 6000 && (await state(p)).s === 'idle', [said, took, long]); await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(400);
    let a = await state(p), b = a; for (let i = 0; i < 6; i++) { a = await state(p); await p.waitForTimeout(900); b = await state(p); if (b.f === a.f) break; }      // the last word, the question about his full voice: each is one new picture, then it stands still
    await p.evaluate(() => window.__jhud.setState('listening')); await p.waitForFunction((f) => window.__jhud.frames > f, b.f, { timeout: 5000 }).catch(() => {}); await p.waitForTimeout(900); const c = await state(p); /* the one new picture comes with the next frame of the browser; then nothing more */
    check('c. reduced motion: a still picture (no new frames), a new state = one new picture', a.m === 'off' && b.f === a.f && c.f === b.f + 1 && c.w === 'Listening', [a, b, c]); check('c. 0 page errors', !p.errs.length, p.errs); await p.context().close();
  };
  const D = async () => {
    const p = await open('renaissance/more.html', { clock: LIVE, live: true }); await p.waitForFunction(() => /\$\d/.test((document.querySelector('#jfacts [data-k=z] .jhud-pv') || {}).textContent || ''), null, { timeout: 15000 }).catch(() => {});
    const r = await p.evaluate(() => [...document.querySelectorAll('#jfacts .jhud-p')].map((e) => [...e.children].map((c) => c.textContent).join(' ')).join(' | ')); check('d. the PC live: "Right now" = the PC\'s numbers ($49,19x, $3,807 to pass, ATLAS +$401)', /\$49,19\d/.test(r) && /\$3,807 to pass/.test(r) && /\+\$401/.test(r), r);
    await ready(p); const n = await count(p); await p.fill('#q', 'how far is ATLAS from its first payout'); await p.press('#q', 'Enter'); await p.waitForFunction((k) => +(document.getElementById('ans').dataset.n || 0) > k, n, { timeout: 15000 });
    const t = await p.evaluate(() => [document.getElementById('ansa').textContent, [...document.querySelectorAll('#ansLinks a')].map((a) => a.href)]); check('d. the PC live: the answer is the PC\'s ($949), with its page', /\$949/.test(t[0]) && t[1].some((h) => /mffu\.html/.test(h)), t); check('d. 0 page errors', !p.errs.length, p.errs); await p.context().close();
  };
  const E = async () => {
    const p = await open('renaissance/night.html', { clock: NIGHT }); await p.waitForFunction(() => document.documentElement.dataset.ready === '1', null, { timeout: 20000 });
    const r = await p.evaluate(() => ({ t: [...document.querySelectorAll('main > :not(#old)')].map((e) => e.innerText).join('\n'), n: document.querySelectorAll('#rows .acc').length, bars: document.querySelectorAll('#rows .room').length, open: document.getElementById('old').open, w: document.documentElement.scrollWidth }));
    check('e. Night report: tonight first, 5 accounts with room bars, the next dates, the Dec 14 report folded', /The bots are off/.test(r.t) && r.n === 5 && r.bars === 5 && /\$51,238/.test(r.t) && /\+\$429/.test(r.t) && /Mon Dec 28/.test(r.t) && /Tue Jan 5/.test(r.t) && !r.open && r.w === 390, r);
    check('e. Night report: no click that is Claude\'s to give, 0 page errors', !HANDS.test(r.t.replace(/the bot only places[^.]*\./, '')) && !p.errs.length, [HANDS.exec(r.t), p.errs]); await p.context().close();
    const g = await open('widget/glance.html', { clock: NIGHT }); await g.waitForFunction(() => document.querySelectorAll('.acct').length === 5, null, { timeout: 30000 }).catch(() => {}); const x = await g.evaluate(() => [document.getElementById('src').textContent, document.getElementById('accts').innerText, document.getElementById('pcLabel').textContent, document.getElementById('today').textContent]);
    check('e. Glance: the last report, named as that, when the PC is off (5 accounts, never "OFFLINE")', x[0] === 'LAST REPORT' && /\$51,238/.test(x[1]) && /\$921/.test(x[1]) && /your choice/.test(x[2]) && x[3] === 'No trades' && !g.errs.length, [x, g.errs]); await g.context().close();
    const n = await open('renaissance/night.html', { clock: NIGHT, none: true }); await n.waitForFunction(() => document.documentElement.dataset.ready === '1' || /No signal/.test(document.getElementById('head').textContent), null, { timeout: 20000 });
    const h = await n.evaluate(() => document.getElementById('head').textContent + ' ' + document.getElementById('rows').innerText); check('e. Night report with no files: says so, no numbers', /No signal/.test(h) && !/\$\d/.test(h), h); await n.context().close();
  };
  const run = (f) => f().catch((e) => check(f.name + ' ran to the end', false, String(e).slice(0, 400))); await Promise.all([run(A), run(D)]); await Promise.all([run(B), run(E)]);
  await br.close(); srv.close(); console.log(`\n${ok}/${ok + bad} passed`); process.exit(bad ? 1 : 0);
})();
