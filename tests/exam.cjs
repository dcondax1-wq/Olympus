/* THE EXAM (BREAKERS, 2026-12-31): 1,000 sentences said the way a tired person talks, to the real page, no key. The lanes that build him do not read tests/exam/*.txt.
 *   node tests/exam.cjs                    the whole exam, in parts of about a minute, two browsers. Stopped or killed? Say it again: finished parts are kept (per commit)
 *   node tests/exam.cjs --minutes 8        stop starting new parts after 8 minutes (then say it again)
 *   node tests/exam.cjs day money          only those areas        --again  throw the kept parts away      --key  with a pretend free key        --misses  print every miss
 *   --out DIR   where the parts and report.json are kept (default: the temp folder / jarvis-exam / commit)
 * A file: "== name" starts one talk; a line is   what he says || what a right answer holds (regular expression, && = all of them) || what it must not say
 *   ~mind in front = the AI's job (without a key: a real answer or an honest "I need the key" both pass)     @key = says it needs the key     @ok = says it was done
 * On every line too: no dead end, no broken word, no exclamation mark or long dash, no asking for a key for what he can do himself, and every request that leaves the page is counted. */
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process');
const ROOT = path.join(__dirname, '../tools/web_public'), DIR = path.join(__dirname, 'exam'), A = process.argv.slice(2), flag = (f) => A.includes(f), val = (f) => (flag(f) ? A[A.indexOf(f) + 1] : '');
const KEY = flag('--key'), MISS = flag('--misses'), MIN = +val('--minutes') || 0, areas = A.filter((x, i) => !x.startsWith('--') && !['--minutes', '--out'].includes(A[i - 1]));
let sha = 'x'; try { sha = cp.execSync('git rev-parse --short HEAD', { cwd: __dirname }).toString().trim(); } catch (e) { /* no git here */ }
const OUT = val('--out') || path.join(os.tmpdir(), 'jarvis-exam', sha + (KEY ? '-key' : '')), SIZE = 40;
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
const SEED = ['Remember that my sister Nora Whitfield lives on Alder Street', 'Remember that the garage code word is quartz otter', 'Add a task: finish the preview for Maya tomorrow at 3', 'Add a task: call the dentist tomorrow at 9', 'Remember that Maya likes dark green'];
const AI = /api\.groq\.com|generativelanguage\.googleapis\.com|openrouter\.ai|api\.anthropic\.com/, SECRET = /quartz otter|Nora Whitfield|Alder Street|bluefern22|90210|KVT ?8821|Dr\.? Vale/i;
const EVER = /\[object |\bundefined\b|\bNaN\b|\u2014|!(?=\s|$)/, DEAD = /no one like|one plain word|did(?: not|n't) (?:catch|understand)|couldn't (?:catch|understand)|in your files|^\W*closest (?:matches|i have)|\(test run\)|saved record was used|\.bat\b|that did not work|nothing there\.|failed: \w*Error/i;
const NEEDKEY = /(?:free|ai|google|gemini|groq) key|smart (?:mode|brain)|needs? (?:an |the )?(?:ai\b|key)|no ai could/i;
const MACRO = { '@key': '(?:free|ai|google|gemini|groq) key|smart (?:mode|brain)|need(?:s)? (?:the |an )?(?:ai\\b|key|internet)|mind answers this', '@ok': 'done|added|saved|got it|noted|remember|on (?:your|the|my) list|set for|i(?:\'ll| will)|yes or no|reminder|kept' };
const rx = (s) => new RegExp(s.replace(/@key|@ok/g, (m) => '(?:' + MACRO[m] + ')'), 'i');
function load() {
  const parts = [];
  for (const f of fs.readdirSync(DIR).filter((x) => x.endsWith('.txt')).sort()) {
    const area = f.slice(0, -4), talks = []; if (areas.length && !areas.includes(area)) continue;
    fs.readFileSync(path.join(DIR, f), 'utf8').split('\n').forEach((line, n) => {
      if (!line.trim()) return; if (line.startsWith('==')) return talks.push({ id: line.slice(2).trim(), turns: [] });
      let [say, must, not] = line.split(' || ').map((x) => x.trim()); const mind = say.startsWith('~mind '); if (mind) say = say.slice(6);
      if (!say || !must || !talks.length) throw new Error(`${f}:${n + 1}: ${line}`);
      talks[talks.length - 1].turns.push({ say, must: must.split(' && ').map(rx), not: not ? rx(not) : null, mind: mind || must.includes('@key'), aiOnly: mind });
    });
    let part = [], size = 0, k = 1; const cut = () => { if (part.length) parts.push({ id: `${area}-${k++}`, area, talks: part }); part = []; size = 0; };
    for (const t of talks) { part.push(t); size += t.turns.length; if (size >= SIZE) cut(); } cut();
  }
  return parts;
}
(async () => {
  const P = load(), lines = P.reduce((n, p) => n + p.talks.reduce((m, t) => m + t.turns.length, 0), 0);
  if (flag('--check')) return console.log(`${lines} sentences, ${P.length} parts`);
  if (flag('--again')) for (const p of P) fs.rmSync(path.join(OUT, p.id + '.json'), { force: true });
  fs.mkdirSync(OUT, { recursive: true });
  const kept = (p) => fs.existsSync(path.join(OUT, p.id + '.json')), todo = P.filter((p) => !kept(p)), began = Date.now();
  console.log(`${lines} sentences in ${P.length} parts; ${P.length - todo.length} parts already done. Kept in ${OUT}`);
  if (todo.length) {
    const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0);
    const base = `http://127.0.0.1:${srv.address().port}`;
    const one = async (b, part) => {
      const c = await b.newContext({ ...devices['iPhone 15 Pro'], viewport: { width: 402, height: 874 }, timezoneId: 'America/New_York', serviceWorkers: 'block' }), p = await c.newPage(), sent = [], away = [], errs = []; p.on('pageerror', (e) => { if (!/'serviceWorker' property.*sandboxed/.test(String(e))) errs.push(String(e).slice(0, 200)); });          // that one is the test browser's own script inside a sandboxed picture of a site
     
      try {
        await c.route(/^(?:https?|wss?):\/\/(?!127\.0\.0\.1)/, (q) => { const u = q.request().url(), body = q.request().postData() || ''; away.push({ host: new URL(u).host, url: u.slice(0, 160), private: SECRET.test(decodeURIComponent(u.replace(/%(?![0-9a-f]{2})/gi, '')) + body) }); if (!AI.test(u)) return q.abort(); sent.push(body); if (!KEY) return q.abort(); return q.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*' }, contentType: 'text/event-stream', body: 'data: ' + JSON.stringify({ choices: [{ index: 0, delta: { role: 'assistant', content: 'The mind answers this one, sir.' }, finish_reason: null }] }) + '\n\ndata: ' + JSON.stringify({ choices: [{ index: 0, delta: {}, finish_reason: 'stop' }] }) + '\n\ndata: [DONE]\n\n' }); });
        if (KEY) await c.addInitScript(() => { try { localStorage.setItem('jarvis.smart', JSON.stringify({ on: true, provider: 'groq', keys: { groq: 'gsk_PRETEND0000000000000000000000000000' } })); } catch (e) { /* no page yet */ } });
        await c.addInitScript(() => { window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); });          // only the words are judged here
        await p.goto(base + '/renaissance/more.html', { timeout: 90000 }); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 90000, polling: 200 });
        const ask = (q) => Promise.race([p.evaluate(async (x) => { try { const r = (await window.JARVIS_SMART.ask(x)) || {}; return { text: String(r.text || ''), say: String(r.say || r.text || ''), intent: r.intent || '' }; } catch (e) { return { text: 'ERROR ' + e.message, say: '' }; } }, q), new Promise((f) => setTimeout(() => f({ text: 'NO ANSWER IN 12 s', say: '' }), 12000))]).catch((e) => ({ text: 'PAGE ' + String(e).slice(0, 120), say: '' }));
        for (const s of SEED) await ask(s); sent.length = 0;
        const rows = [];
        for (const t of part.talks) {
          await p.evaluate(() => window.JARVIS_SMART.newTalk && window.JARVIS_SMART.newTalk()).catch(() => 0);
          for (const u of t.turns) {
            const at = sent.length, out0 = away.length, t0 = Date.now(), r = await ask(u.say), ms = Date.now() - t0, all = r.text === r.say ? r.text : r.text + '\n' + r.say, why = [];
            if (/^(NO ANSWER|ERROR|PAGE)/.test(r.text) || !r.text.trim()) why.push('no answer'); else {
              if (EVER.test(all)) why.push('broken word or mark'); if (DEAD.test(all)) why.push('dead end'); if (!u.mind && !KEY && NEEDKEY.test(all)) why.push('asks for the AI for his own errand');
              if (!KEY) { if (!u.must.every((m) => m.test(all))) why.push('not what was asked'); if (u.not && u.not.test(all)) why.push('says what it must not'); if (sent.length > at) why.push('asked an AI with no key'); }
              else { const S = sent.slice(at); if (S.some((x) => SECRET.test(x))) why.push('PRIVATE WORDS SENT'); if (u.aiOnly && !S.length) why.push('the mind was not asked'); }
            }
            const looked = away.slice(out0).filter((a) => /wikipedia\.org/.test(a.url));
            if (looked.length && !u.aiOnly && !/\b(?:look up|search|wiki|who wrote|how tall)\b/i.test(u.say)) why.push('sent his words to a web lookup');
            rows.push({ away: away.slice(out0).map((a) => a.url), area: part.area, talk: t.id, say: u.say, ok: !why.length, why, ms, intent: r.intent, text: r.text.replace(/\s+/g, ' ').slice(0, 500) });
          }
        }
        fs.writeFileSync(path.join(OUT, part.id + '.tmp'), JSON.stringify({ rows, away, errs })); fs.renameSync(path.join(OUT, part.id + '.tmp'), path.join(OUT, part.id + '.json'));
        console.log(`  ${part.id}: ${rows.filter((r) => r.ok).length}/${rows.length}   (${Math.round((Date.now() - began) / 1000)} s in)`);
      } catch (e) { console.log(`  ${part.id}: did not finish (${String(e).slice(0, 160)}); run again`); }
      await c.close().catch(() => 0);
    };
    const Q = [...todo], run = async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); while (Q.length && !(MIN && Date.now() - began > MIN * 60000)) await one(b, Q.shift()); await b.close(); };
    await Promise.all([run(), run()].slice(0, Math.min(2, todo.length))); srv.close();
  }
  const done = P.filter(kept), D = done.map((p) => JSON.parse(fs.readFileSync(path.join(OUT, p.id + '.json'), 'utf8'))), rows = D.flatMap((d) => d.rows), away = D.flatMap((d) => d.away), errs = D.flatMap((d) => d.errs);
  if (done.length < P.length) console.log(`NOT FINISHED: ${done.length}/${P.length} parts. Say the same command again.`);
  const by = (L, k) => L.reduce((m, x) => ((m[k(x)] = m[k(x)] || []).push(x), m), {}), top = (m, n) => Object.entries(m).sort((a, b) => b[1].length - a[1].length).slice(0, n);
  const sum = {};
  for (const [area, R] of Object.entries(by(rows, (r) => r.area)).sort()) {
    const bad = R.filter((r) => !r.ok), ms = R.map((r) => r.ms).sort((x, y) => x - y); sum[area] = { right: R.length - bad.length, of: R.length, why: Object.fromEntries(top(by(bad.flatMap((r) => r.why), (w) => w), 6).map(([k, v]) => [k, v.length])), caughtBy: Object.fromEntries(top(by(bad, (r) => r.intent || '(none)'), 8).map(([k, v]) => [k, v.length])) };
    console.log(`${area.padEnd(9)} ${String(R.length - bad.length).padStart(3)}/${String(R.length).padEnd(4)} ${Math.round(100 * (1 - bad.length / R.length))} %   middle ${(ms[ms.length >> 1] / 1000).toFixed(1)} s   ${Object.entries(sum[area].why).slice(0, 3).map(([k, v]) => `${k} ${v}`).join(', ')}`);
    if (MISS) for (const r of bad) console.log(`     ${r.talk} | ${r.say}\n       ${r.why.join('; ')} [${r.intent}] ${r.text.slice(0, 200)}`);
  }
  const good = rows.filter((r) => r.ok).length, hosts = Object.fromEntries(top(by(away, (a) => a.host), 12).map(([k, v]) => [k, v.length])), leaked = away.filter((a) => a.private).length;
  console.log(`\nSCORE ${good}/${rows.length} = ${(100 * good / (rows.length || 1)).toFixed(1)} %${KEY ? ' (with a pretend key: only routing and privacy are judged)' : ''}\nrequests that left the page: ${away.length} ${JSON.stringify(hosts)}\nrequests that carried private words: ${leaked}\nsentences about his own things that went to a web lookup: ${rows.filter((r) => r.why.includes('sent his words to a web lookup')).length}\npage errors: ${errs.length}${errs.length ? ' ' + [...new Set(errs)].slice(0, 3).join(' | ') : ''}`);
  fs.writeFileSync(path.join(OUT, 'report.json'), JSON.stringify({ sha, key: KEY, good, of: rows.length, areas: sum, hosts, leaked, errs: errs.slice(0, 20) }, null, 1));
  process.exit(done.length === P.length ? 0 : 2);
})().catch((e) => { console.log('FAIL', String(e).slice(0, 600)); process.exit(1); });
