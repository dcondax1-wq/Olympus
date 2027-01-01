// node tests/test_n0101_pc_page.cjs [shots folder]   he talks to JARVIS in the real page on a pretend Windows PC (tests/n0101_pc_pretend.py): every line, every yes, the files on the disk
const { chromium } = require('playwright'), { spawn } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const PORT = 5900 + (process.pid % 900), U = `http://127.0.0.1:${PORT}`, H = fs.mkdtempSync(path.join(os.tmpdir(), 'pc-')), shots = process.argv[2];
const pc = spawn('python3', ['-W', 'ignore', '-X', 'utf8', path.join(__dirname, 'n0101_pc_pretend.py'), String(PORT), H], { cwd: path.join(__dirname, '..'), stdio: ['ignore', 'pipe', 'inherit'] });
const end = (c) => { pc.kill(); fs.rmSync(H, { recursive: true, force: true }); process.exit(c); }; setTimeout(() => { console.log('too slow'); end(1); }, 110000).unref();
let good = 0, all = 0; const ok = (n, v, x) => { all++; if (v) good++; console.log(`[${v ? 'PASS' : 'FAIL'}] ${n}${v ? '' : ' | ' + String(x).slice(0, 300)}`); }, has = (...p) => fs.existsSync(path.join(H, ...p)), opened = () => { try { return fs.readFileSync(path.join(H, 'opened.txt'), 'utf8'); } catch (e) { return ''; } };
(async () => {
  await new Promise((r) => pc.stdout.once('data', r)); const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await (await b.newContext({ viewport: { width: 1280, height: 800 } })).newPage(), er = []; p.on('pageerror', (e) => er.push(e.message));
  await p.goto(U + '/renaissance/more.html?nointro=1'); await p.waitForFunction(() => window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 30000 });
  const say = async (t, rx, more = () => true) => { const r = await p.evaluate(async (t) => { const r = await window.JARVIS_SMART.ask(t); return { text: r.text, say: r.say, intent: r.intent, team: r.team, pending: !!r.pending, private: r.private }; }, t); ok(`"${t}"`, rx.test(r.text) && more(r), JSON.stringify(r)); return r; };
  await say('how is my pc', /^The PC is fine: memory 61 percent/, (r) => r.team === 'pc' && r.private);
  await say('find the roof invoice on my pc', /First I need your yes/, (r) => r.pending); await say('yes', /roof invoice\.txt, in Downloads/);
  await say('read it to me', /June 3/); await say('open it', /is open on the PC/); ok('it is open', /roof invoice\.txt/.test(opened()), opened());
  await say('tidy my downloads', /I can tidy 2 files.*Move them/, (r) => r.pending && r.say.length < 160); ok('nothing moved before his yes', has('Downloads', 'holiday.jpg'));
  if (shots) { await p.evaluate(() => window.JPAGE && window.JPAGE.show && window.JPAGE.show('how is my pc', null, false)); await p.waitForTimeout(2500); await p.screenshot({ path: path.join(shots, 'pc.png') }); await say('tidy my downloads', /Move them/); }
  await say('yes', /2 files moved/); ok('moved', has('Downloads', 'Sorted', 'Pictures', 'holiday.jpg') && !has('Downloads', 'holiday.jpg')); await say('put my files back', /2 files back/); ok('back', has('Downloads', 'holiday.jpg') && !has('Downloads', 'Sorted'));
  await say('open ninjatrader', /stay yours|cannot do that/i); await say('delete everything in downloads', /never delete/); ok('all there', has('Downloads', 'holiday.jpg') && has('Downloads', 'roof invoice.txt'));
  await say('make a word doc called roof quote saying new roof 4200 dollars', /Made: Roof quote\.docx/); ok('the document is there', has('Documents', 'Roof quote.docx'));
  await say('what is 12 times 12', /144/, (r) => r.team !== 'pc'); await say('save that to my pc as a text file called sums', /Made: Sums\.txt/); ok('his answer is in it', has('Documents', 'Sums.txt') && /144/.test(fs.readFileSync(path.join(H, 'Documents', 'Sums.txt'), 'utf8')));
  await say('tidy my downloads', /Move them/); await say('what time is it', /./, (r) => r.team !== 'pc'); await say('yes', /./, (r) => !/moved/.test(r.text)); ok('a yes to something else moves nothing', has('Downloads', 'holiday.jpg'));
  ok('no fault on the page', !er.length, er.join(' | ')); console.log(`${good}/${all}`); await b.close(); end(good === all ? 0 : 1);
})().catch((e) => { console.log('FAIL', e.message); end(1); });
