// node tests/test_core_mind.cjs [shots folder]   JARVIS with the core and a pretend `claude` (tests/test_core_mind.py fake): questions, a simulation on the glass, one picture of the screen, two claps, cards, phone and computer size
const { chromium } = require('playwright'), { spawn } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path'), url = require('url');
const PORT = 5900 + (process.pid % 900), U = `http://127.0.0.1:${PORT}`, H = fs.mkdtempSync(path.join(os.tmpdir(), 'mind-')), ROOT = path.join(__dirname, '..'), shots = process.argv[2];
fs.mkdirSync(H + '/bin'); fs.writeFileSync(H + '/bin/claude', `#!/bin/sh\nexec python3 "${__dirname}/test_core_mind.py" fake "$@"\n`, { mode: 0o755 });
const core = spawn('python3', ['-W', 'ignore', '-m', 'core'], { cwd: ROOT, env: { ...process.env, PATH: `${H}/bin:${process.env.PATH}`, OLYMPUS_HOME: H, OLYMPUS_PORT: PORT, OLYMPUS_NO_BROWSER: '1' }, stdio: 'ignore' });
setTimeout(() => { console.log('too slow'); core.kill(); process.exit(1); }, 110000).unref();
let bad = 0; const ok = (n, v) => { if (!v) bad++; console.log(v ? 'ok  ' : 'BAD ', n); }, wait = (ms) => new Promise((r) => setTimeout(r, ms));
const asked = () => { try { return fs.readFileSync(H + '/fake.log', 'utf8').trim().split('\n').map((l) => JSON.parse(l)); } catch (e) { return []; } };

/* the clap detector on made-up sound: 48 kHz, a noisy room, bursts */
function claps(feedOf) {
  const R = 48000, N = 1024; let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 1073741824 - 1;
  const clap = (t, a = 0.7) => (s) => (s >= t && s < t + 0.12 ? a * rnd() * Math.exp(-(s - t) / 0.012) : 0);
  const thud = (t) => (s) => (s >= t && s < t + 0.3 ? 0.8 * Math.sin(2 * Math.PI * 90 * (s - t)) * Math.exp(-(s - t) / 0.05) : 0);
  const talk = (s) => 0.35 * Math.max(0, Math.sin(2 * Math.PI * 3.3 * s)) * (Math.sin(2 * Math.PI * 140 * s) + 0.5 * Math.sin(2 * Math.PI * 720 * s) + 0.12 * rnd());
  const music = (s) => { const b = s % 0.5; return 0.25 * Math.sin(2 * Math.PI * 220 * s) + 0.5 * Math.sin(2 * Math.PI * 60 * b) * Math.exp(-b / 0.08); };
  const run = (parts, sec = 4, room = 0.004) => { const feed = feedOf(), x = new Float32Array(N); let n = 0; for (let i = 0; i + N < sec * R; i += N) { for (let j = 0; j < N; j++) { const s = (i + j) / R; let v = room * rnd(); for (const p of parts) v += p(s); x[j] = Math.max(-1, Math.min(1, v)); } if (feed(x, i / R)) n++; } return n; };
  for (const gap of [0.2, 0.3, 0.45, 0.6]) for (const at of [1, 1.007, 1.013]) ok(`two claps ${gap}s apart wake him once (${at})`, run([clap(at), clap(at + gap)]) === 1);
  ok('soft claps in a quiet room', run([clap(1, 0.4), clap(1.35, 0.45)]) === 1); ok('claps in a louder room', run([clap(1), clap(1.35)], 4, 0.03) === 1);
  ok('one clap: no', run([clap(1)]) === 0); ok('too far apart: no', run([clap(1), clap(2.4)]) === 0); ok('applause: no', run([1, 1.25, 1.5, 1.75, 2, 2.25].map((t) => clap(t))) === 0); ok('a door, twice: no', run([thud(1), thud(1.4)]) === 0);
  ok('talking: no', run([talk], 20) === 0); ok('music: no', run([music], 20) === 0); ok('two pairs, two wakes', run([clap(1), clap(1.3), clap(5), clap(5.3)], 8) === 2);
}

(async () => {
  claps((await import(url.pathToFileURL(ROOT + '/tools/web_public/renaissance/os/jarvis-plus.js'))).claps);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required'] });
  for (let i = 0; i < 40; i++) { try { if ((await fetch(U + '/api/status')).ok) break; } catch (e) { await wait(200); } }
  for (const [w, h] of [[1440, 900], [402, 874]].filter((s) => !process.env.SIZE || +process.env.SIZE === s[0])) {
    const c = await b.newContext({ viewport: { width: w, height: h } }), p = await c.newPage(), er = [], phone = w < 500; p.on('pageerror', (e) => er.push(e.message));
    await p.addInitScript(() => { const c = document.createElement('canvas'); c.width = 1600; c.height = 1000; window.shared = 0; navigator.mediaDevices.getDisplayMedia = async () => { window.shared++; const x = c.getContext('2d'); setInterval(() => { x.fillStyle = '#2244aa'; x.fillRect(0, 0, 1600, 1000); x.fillStyle = '#fff'; x.font = '60px sans-serif'; x.fillText('Quote ' + Date.now(), 90, 200); }, 50); window.cast = c.captureStream(20); return window.cast; }; });
    await p.goto(U + '/renaissance/more.html?look=reactor&nointro=1'); await p.waitForFunction(() => window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 20000 });
    const ask = async (t) => { await p.evaluate((t) => window.JPAGE.show(t, null, false), t); await p.waitForFunction(() => document.querySelector('#ans').dataset.busy === '1', null, { timeout: 3000 }).catch(() => {}); await p.waitForFunction(() => document.querySelector('#ans').dataset.busy !== '1', null, { timeout: 15000 }); await wait(300); return p.evaluate(() => document.querySelector('#ans').innerText); };
    const has = (t) => p.evaluate((t) => [...document.querySelectorAll('#ans .jacts > *')].some((e) => e.textContent.includes(t)), t), tap = (t) => p.evaluate((t) => [...document.querySelectorAll('#ans .jacts button')].find((e) => e.textContent.trim() === t).click(), t), shot = (n) => shots && p.screenshot({ path: `${shots}/${n}-${w}.png` });
    let n = asked().length, t = await ask('Why do cats purr?'); ok(`${w}: an open question goes to Claude and says so`, /Pretend answer to: Why do cats purr/.test(t) && /your own plan/.test(t) && !/Stayed on/.test(t) && asked().length === n + 1); await shot('claude');
    t = await ask('What is the current rate in Freedonia?'); ok(`${w}: only the real page is linked`, await has('Real page') && !(await has('invented')) && !/invented\.example/.test(t));
    n = asked().length; t = await ask('simulate the 50k eval with 45% wins'); ok(`${w}: a simulation, nothing sent`, /a model, not a promise/.test(t) && await has('By risk a trade') && await has('See it big') && asked().length === n); await wait(700); await shot('sim'); await tap('By risk a trade'); await wait(1800); await shot('risk'); await p.keyboard.press('Escape'); await wait(400);
    t = await ask('how are my accounts'); ok(`${w}: his accounts stay with the page`, asked().length === n && /accounts: 1 funded/.test(t));
    t = await ask('is my rent too high for my salary, simulate nothing, just explain why'); ok(`${w}: a private question never goes unasked`, asked().length === n);
    t = await ask('look at my screen'); ok(`${w}: the screen waits for his yes`, /one still picture/.test(t) && await p.evaluate(() => window.shared) === 0 && await has('Yes')); await shot('screen');
    t = await ask('no'); ok(`${w}: no means no`, /Nothing was sent/.test(t) && asked().length === n); await ask('look at my screen'); t = await ask('yes');
    ok(`${w}: one picture, then the sharing ends`, /A window with a chart/.test(t) && !/Stayed on/.test(t) && await p.evaluate(() => window.shared === 1 && window.cast.getTracks().every((x) => x.readyState === 'ended')) && asked().length === n + 1 && asked().at(-1).picture);
    await ask('make me cards about interest'); t = await ask('quiz me on my cards'); if (!phone) { ok('a quiz card', /What is interest/.test(t) && await has('Show the answer')); await tap('Show the answer'); ok('its answer', await has('Money paid') && await has('Not yet')); await tap('I knew it'); await wait(1500); ok('it is gone until tomorrow', /No card is due/.test(await p.evaluate(() => document.querySelector('#ans').innerText))); }
    const B = p.locator('.jplus button', { hasText: 'two claps' }); ok(`${w}: claps are off until he turns them on`, (await B.getAttribute('aria-pressed')) === 'false'); await p.evaluate(() => document.querySelector('.jplus button:last-child').click()); await wait(700); ok(`${w}: on, and kept`, (await B.getAttribute('aria-pressed')) === 'true' && await p.evaluate(() => localStorage.getItem('jarvis.claps') === '1'));
    ok(`${w}: buttons are big enough and nothing is wider than the screen`, await p.evaluate(() => [...document.querySelectorAll('.jplus button')].every((e) => !e.offsetParent || (e.offsetHeight >= 44 && parseFloat(getComputedStyle(e).fontSize) >= 15)) && document.documentElement.scrollWidth <= innerWidth)); await shot('buttons'); await p.evaluate(() => document.querySelector('.jplus button:last-child').click());
    const talks = await p.evaluate(async () => { let n = 0; addEventListener('jarvis:clap', () => n++); await window.JARVIS_SMART.plus.wake(); await new Promise((r) => setTimeout(r, 800)); return [n, window.JASK.open() || document.querySelector('#mic').getAttribute('aria-pressed') === 'true' || (document.querySelector('#vhint').textContent || '')]; }); ok(`${w}: waking opens the talk (${talks[1]})`, talks[0] === 1 && talks[1]); await shot('awake');
    ok(`${w}: no script errors ${[...new Set(er)].join(' | ').slice(0, 300)}`, !er.length); await c.close();
  }
  await b.close(); core.kill(); fs.rmSync(H, { recursive: true, force: true }); console.log(bad ? bad + ' BAD' : 'all good'); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log(e.message); core.kill(); process.exit(1); });
