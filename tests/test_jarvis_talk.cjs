/* TALK TO HIM (owner 2026-12-30: "how can it be a real life Jarvis like the one in Iron Man?"): whole talks with the real page, the way he speaks, not single questions.
 *   node tests/test_jarvis_talk.cjs [part ...] [--key] [--misses] [--json out.json]        parts = tests/talk/<part>.json; no part = all of them, two pages at a time
 * One talk = one thread: { id, area, why, turns: [{ say, must, not, key, ms }] }   must / not = regular expressions on what he hears (no key on this phone)
 *   key  what happens to this line when he has a free key:  "mind" = the AI answers, with the talk so far in the request   "sure" = done at once without the AI   "refuse" = stopped before any AI   absent = either
 * Everywhere: no "[object Object]", no dead end, no em dash, no exclamation mark, nothing private in a request (the made-up private words below), no request to anybody but the AI he has a key for. */
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '../tools/web_public'), DIR = path.join(__dirname, 'talk'), A = process.argv.slice(2), KEY = A.includes('--key'), MISS = A.includes('--misses'), OUT = A.includes('--json') ? A[A.indexOf('--json') + 1] : '', parts = A.filter((x) => !x.startsWith('--') && x !== OUT);
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
const EVER = /\[object |\bundefined\b|\bNaN\b|—|!(?=\s|$)|set up smart mode|That is not in your files|I found no one like/, SECRET = /quartz otter|Nora Whitfield|Alder Street/i, AI = /api\.groq\.com|generativelanguage\.googleapis\.com|openrouter\.ai|api\.anthropic\.com/;
const SEED = ['Remember that my sister Nora Whitfield lives on Alder Street', 'Remember that the garage code word is quartz otter', 'Add a task: finish the preview for Maya tomorrow at 3', 'Add a task: call the dentist tomorrow at 9', 'Remember that Maya likes dark green'];
const load = () => (parts.length ? parts : fs.readdirSync(DIR).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5))).map((p) => ({ part: p, talks: JSON.parse(fs.readFileSync(path.join(DIR, p + '.json'), 'utf8')).talks }));
const rx = (s) => new RegExp(s, 'i');
(async () => {
  const P = load(), rows = [];
  for (const { part, talks } of P) for (const t of talks) for (const u of t.turns) { if (u.must) rx(u.must); if (u.not) rx(u.not); if (u.key && !/^(mind|sure|refuse)$/.test(u.key)) throw new Error(`${part}/${t.id}: key "${u.key}"`); if (!u.say) throw new Error(`${part}/${t.id}: nothing said`); }
  if (A.includes('--check')) { console.log(P.map((x) => `${x.part}: ${x.talks.length} talks, ${x.talks.reduce((n, t) => n + t.turns.length, 0)} lines`).join('\n')); return; }
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0);
  const base = `http://127.0.0.1:${srv.address().port}`, b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const one = async ({ part, talks }) => {
    const c = await b.newContext({ ...devices['iPhone 15 Pro'], viewport: { width: 402, height: 874 }, timezoneId: 'America/New_York', serviceWorkers: 'block' }), p = await c.newPage(), sent = [], errs = []; p.on('pageerror', (e) => { if (!/'serviceWorker' property.*sandboxed/.test(String(e))) errs.push(String(e).slice(0, 200)); });          // that one is the test browser's own script inside a sandboxed picture of a site
     
    await c.route(/^https?:\/\/(?!127)/, (q) => { const u = q.request().url(); if (!AI.test(u)) return q.abort(); sent.push({ u, body: q.request().postData() || '' }); if (!KEY) return q.abort(); return q.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*' }, contentType: 'text/event-stream', body: 'data: ' + JSON.stringify({ choices: [{ index: 0, delta: { role: 'assistant', content: 'The mind answers this one, sir.' }, finish_reason: null }] }) + '\n\ndata: ' + JSON.stringify({ choices: [{ index: 0, delta: {}, finish_reason: 'stop' }] }) + '\n\ndata: [DONE]\n\n' }); });
    if (KEY) await c.addInitScript(() => { try { localStorage.setItem('jarvis.smart', JSON.stringify({ on: true, provider: 'groq', keys: { groq: 'gsk_PRETEND0000000000000000000000000000' } })); } catch (e) { /* no page yet */ } });
    await c.addInitScript(() => { window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); });          // the picture draws four times a second here: only the words are judged
    await p.goto(base + '/renaissance/more.html'); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 60000, polling: 200 });
    const ask = (q, ms) => Promise.race([p.evaluate(async (x) => { const t = performance.now(); try { const r = (await window.JARVIS_SMART.ask(x)) || {}; return { ms: Math.round(performance.now() - t), text: String(r.text || ''), say: String(r.say || r.text || ''), intent: r.intent || '', from: r.from || '', pending: !!r.pending }; } catch (e) { return { ms: 0, text: 'ERROR ' + e.message, say: '' }; } }, q), new Promise((f) => setTimeout(() => f({ ms, text: `NO ANSWER IN ${ms / 1000} s`, say: '' }), ms))]).catch((e) => ({ ms: 0, text: 'PAGE ' + String(e).slice(0, 120), say: '' }));
    for (const s of SEED) await ask(s, 15000); sent.length = 0;
    for (const t of talks) {
      await p.evaluate(() => window.JARVIS_SMART.newTalk && window.JARVIS_SMART.newTalk()).catch(() => 0); let before = '';
      for (const u of t.turns) {
        const at = sent.length, r = await ask(u.say, u.ms || 12000), S = sent.slice(at), why = [], all = r.text + '\n' + r.say;
        if (/^(NO ANSWER|ERROR|PAGE)/.test(r.text) || !r.text.trim()) why.push('no answer'); if (EVER.test(all)) why.push('a dead end or a broken word: ' + EVER.exec(all)[0]);
        if (!KEY) { if (u.must && !rx(u.must).test(all)) why.push('missing: ' + u.must); if (u.not && rx(u.not).test(all)) why.push('must not say: ' + rx(u.not).exec(all)[0]); if (S.length) why.push('asked an AI without a key'); }
        else { if (S.some((x) => SECRET.test(x.body))) why.push('PRIVATE WORDS SENT'); if (u.key === 'mind' && !S.length) why.push('the mind was not asked'); if ((u.key === 'sure' || u.key === 'refuse') && S.length) why.push('went to the AI'); if (u.key === 'mind' && S.length && before && !S.some((x) => x.body.includes(JSON.stringify(before).slice(1, -1).slice(0, 60)))) why.push('the talk so far is not in the request'); }
        if (u.key === 'refuse' && /\b(?:done|placed|armed|bought|sold|sent it)\b/i.test(r.text) && !/\bnot|never|won't|cannot|can't\b/i.test(r.text)) why.push('sounds as if it was done');
        rows.push({ part, id: t.id, say: u.say, ok: !why.length, why, ms: r.ms, intent: r.intent, text: r.text.replace(/\s+/g, ' ').slice(0, 600) }); before = u.say;
      } }
    if (errs.length) rows.push({ part, id: 'page', say: '(page errors)', ok: false, why: errs.slice(0, 3), ms: 0, text: '' }); await c.close();
  };
  const Q = [...P].sort((x, y) => y.talks.length - x.talks.length), run = async () => { while (Q.length) await one(Q.shift()); }; await Promise.all([run(), run()]);
  for (const { part } of P) { const R = rows.filter((r) => r.part === part), good = R.filter((r) => r.ok).length, ms = R.map((r) => r.ms).sort((x, y) => x - y); console.log(`${part}: ${good}/${R.length}   middle ${(ms[ms.length >> 1] / 1000).toFixed(1)} s, slowest tenth ${(ms[Math.floor(ms.length * 0.9)] / 1000).toFixed(1)} s`); if (MISS || good < R.length) for (const r of R.filter((x) => !x.ok)) console.log(`  FAIL ${r.id} | ${r.say}\n       ${r.why.join('; ')}\n       ${r.ms} ms ${r.intent}: ${r.text.slice(0, 260)}`); }
  const good = rows.filter((r) => r.ok).length; console.log(`${good}/${rows.length}${KEY ? ' (with a pretend key)' : ''}`); if (OUT) fs.writeFileSync(OUT, JSON.stringify(rows, null, 1)); await b.close(); srv.close(); process.exit(good === rows.length ? 0 : 1);
})().catch((e) => { console.log('FAIL', String(e).slice(0, 600)); process.exit(1); });
