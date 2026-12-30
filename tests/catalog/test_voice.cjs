// Voice on the real JARVIS page with the real core (J161-J164, J167-J169, J603-J605): holding the microphone, gray and white words, dictation, slower, cutting in, headphones, the meter.
// Pretended here: the phone's dictation (window.__rec), the microphone's sound (window.__loud), the devices (window.__devs) and the voice, which hums (fixtures/humming_voice.js).
// So this proves what the page does with them, not how the voice sounds or how well a phone hears.   node tests/catalog/test_voice.cjs [J161,J604]
const { start, test, done, wait } = require('./screen_kit.cjs'), { hum } = require('../fixtures/humming_voice.js');
const LONG = 'The harbour is quiet this morning. The second ship arrives at noon with the paper. The third thing is the garden page, and it is ready. The fourth thing can wait until Friday. The fifth and last thing is the weather.';
const pretend = () => {
  try { sessionStorage.setItem('oly.intro', '1'); } catch (e) { /* none */ }
  class SR { start() { window.__recs = (window.__recs || 0) + 1; window.__rec = this; } stop() { if (this.over) return; this.over = 1; setTimeout(() => this.onend && this.onend(), 30); } abort() { this.cut = 1; this.stop(); }
    hear(sure, maybe) { const one = (t, f) => Object.assign([{ transcript: t }], { isFinal: f }), r = []; if (sure) r.push(one(sure, true)); if (maybe) r.push(one(maybe, false)); this.onresult({ results: r, resultIndex: 0 }); } }
  window.SpeechRecognition = window.webkitSpeechRecognition = SR; window.__asked = []; addEventListener('jarvis:ask', (e) => window.__asked.push(e.detail));
  window.__devs = [{ kind: 'audioinput', deviceId: 'mic0', label: 'Desk microphone' }, { kind: 'audiooutput', deviceId: 'out0', label: 'Desk speakers' }, { kind: 'audioinput', deviceId: 'hs', label: 'Sample Headset' }, { kind: 'audiooutput', deviceId: 'hsout', label: 'Sample Headphones' }];
  window.__opened = []; window.__loud = 0; const md = navigator.mediaDevices, no = () => Object.assign(new Error('not here'), { name: 'OverconstrainedError' });
  md.enumerateDevices = async () => window.__devs;
  md.getUserMedia = async (c) => { const id = c.audio && c.audio.deviceId && c.audio.deviceId.exact, d = id ? window.__devs.find((x) => x.deviceId === id) : window.__devs.find((x) => x.kind === 'audioinput'); if (!d) throw no(); window.__opened.push(d.label);
    const a = new AudioContext(), o = a.createOscillator(), g = a.createGain(), s = a.createMediaStreamDestination(); g.gain.value = 0; o.connect(g); g.connect(s); o.start(); setInterval(() => { g.gain.value = window.__loud; }, 20); const t = s.stream.getAudioTracks()[0]; Object.defineProperty(t, 'label', { value: d.label }); window.__track = t; return s.stream; };
  AudioContext.prototype.setSinkId = async function (id) { if (id && !window.__devs.some((d) => d.deviceId === id)) throw no(); window.__sink = id; };
};
const room = (s, o = {}) => s.open({ desk: true, calm: true, ...o, init: pretend, before: async (c) => { await c.grantPermissions(['microphone']); await hum(c, { pace: 0.05, ...o.hum }); } }).then(async (p) => {
  await p.waitForFunction(() => window.JVOICE && window.JARVIS_SMART.status().brain !== 'loading', null, { timeout: 30000 }); p.V = (f, a) => p.evaluate(f, a);
  p.hear = (sure, maybe = '') => p.evaluate(([a, b]) => window.__rec.hear(a, b), [sure, maybe]);
  p.talk = async (t) => { const n = await p.evaluate(() => window.__recs || 0); await p.click('#mic'); await p.waitForFunction((x) => (window.__recs || 0) > x, n); await p.hear(t); };
  p.note = () => p.evaluate(() => { const e = document.getElementById('vhint'); return e.hidden ? '' : e.textContent; }); p.asked = () => p.evaluate(() => window.__asked.map((x) => (typeof x === 'string' ? x : x && (x.q || x.text) || JSON.stringify(x))));
  p.at = () => p.evaluate(() => window.S0.current() ? window.S0.current().at() : -1); await p.evaluate(async () => { window.S0 = await import('../jarvis/say.js'); });
  p.long = async (n = 1) => { await p.talk('Explain the harbour'); return p.till((k) => window.S0.current() && window.S0.current().at() >= k, n, 20000); }; return p;
});
const want = (o) => { const bad = Object.entries(o).filter(([, v]) => v !== true); return bad.length ? 'not so: ' + bad.map(([k, v]) => k + ' (' + JSON.stringify(v) + ')').join('; ') : true; };

(async () => {
  const s = await start({ args: ['--autoplay-policy=no-user-gesture-required'] }); await s.py(`_ = setattr(__import__("core.brain", fromlist=["x"]), "ask", lambda q, agent="jarvis", context=None, **k: {"say": ${JSON.stringify(LONG)} if "harbour" in q else "The answer to: " + q, "route": "claude", "sources": []})`);
  let p = await room(s);
  await test('J161', 'normal', async () => {
    const b = await p.locator('#mic').boundingBox(); await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2); const before = await p.V(() => !!window.__rec); await p.mouse.down(); await p.till(() => window.__rec); await p.hear('', 'what is on'); const mid = await p.asked(); await p.hear('what is on today', ''); await wait(500); const still = await p.asked();
    await p.mouse.up(); await p.hear('what is on today', 'for me'); await p.till(() => window.__asked.length, null, 4000); await wait(300); const a = await p.asked(); await p.V(() => window.__rec.onresult && window.__rec.hear('something said after he let go', '')); await wait(300);
    return want({ 'nothing before he holds': !before, 'nothing is asked while he holds': !mid.length && !still.length, 'the last word is in': a.length === 1 && a[0] === 'what is on today for me' || a, 'the words stand on the screen': (await p.textContent('#ansq')) === 'what is on today for me' || await p.textContent('#ansq'), 'later words are not taken': (await p.asked()).length === 1, 'the mic is off': !(await p.V(() => window.JVOICE.hearing)) });
  });
  await test('J161', 'edge', async () => {
    await p.V(() => { window.JVOICE.hush(); window.__rec = null; document.activeElement.blur(); }); await p.focus('#q'); await p.fill('#q', ''); await p.keyboard.type('two words'); const inField = await p.V(() => [document.getElementById('q').value, !!window.__rec]); await p.fill('#q', '');
    await p.V(() => document.activeElement.blur()); for (const k of ['Control+Space', 'Alt+Space', 'Meta+Space']) await p.keyboard.press(k); const other = await p.V(() => !!window.__rec);
    await p.V(() => { const b = document.createElement('button'); b.id = 'tb'; b.textContent = 'x'; b.onclick = () => { window.__tb = 1; }; document.body.append(b); b.focus(); }); await p.keyboard.press('Space'); const button = await p.V(() => [window.__tb, !!window.__rec]); await p.V(() => { document.getElementById('tb').remove(); });
    await p.keyboard.down('Space'); const on = await p.till(() => window.__rec, null, 2000); await p.keyboard.up('Space'); await wait(1700);
    return want({ 'a space is a space in the field': inField[0] === 'two words' && !inField[1] || inField, 'the system\'s own shortcuts stay free': !other, 'a button keeps its space': button[0] === 1 && !button[1] || button, 'with nothing in the way the bar is the mic': on, 'letting go ends it': !(await p.V(() => window.JVOICE.hearing)) });
  });
  await test('J162', 'normal', async () => {
    await p.ask('Use my headset for this conversation.'); await p.till(() => /Sample Headset/.test(document.getElementById('vhint').textContent)); const n = await p.note(); await p.V(() => { window.__opened = []; window.__loud = 0.5; }); await p.click('#mic'); await p.till(() => window.__opened.length); const open = await p.V(() => window.__opened);
    const moved = await p.till(() => +(/scaleX\(([\d.]+)/.exec(document.querySelector('.vmeter').style.transform) || [])[1] > 0.3, null, 4000); await p.V(() => window.JVOICE.deaf());
    return want({ 'he is told which one': n === 'Using Sample Headset.' || n, 'that one is opened': open.join() === 'Sample Headset' || open, 'it is heard to work': moved });
  });
  await test('J162', 'edge', async () => {
    await p.V(() => { window.__opened = []; window.__loud = 0.4; }); await p.click('#mic'); await p.till(() => window.__opened.length && window.__track.onended); await p.V(() => { window.__devs = window.__devs.filter((d) => !/Sample/.test(d.label)); window.__track.onended(); });      // unplugged while he talks
    await p.till(() => window.__opened.length > 1); await p.till(() => /not here/.test(document.getElementById('vhint').textContent), null, 3000); const n = await p.note(), open = await p.V(() => window.__opened); await p.hear('what is new', ''); await p.till(() => window.__asked.includes('what is new') || window.__asked.some((x) => /what is new/.test(JSON.stringify(x))), null, 4000); const a = await p.asked();
    await p.V(() => window.JVOICE.hush()); await p.ask('Use my headset for this conversation.'); await p.till(() => /don't see a headset/.test(document.getElementById('vhint').textContent), null, 3000);
    return want({ 'the desk microphone takes over': open.join() === 'Sample Headset,Desk microphone' || open, 'he is told': /Your headset is not here\. I am using Desk microphone\./.test(n) || n, 'his question still arrives': a.includes('what is new') || a, 'asked again: an honest no': /I don't see a headset here/.test(await p.note()) || await p.note() });
  });
  await p.context().close(); p = await room(s);
  await test('J163', 'normal', async () => {
    await p.click('#mic'); await p.till(() => window.__rec); await p.hear('', 'how much is the'); await p.hear('stop listening', ''); await wait(400); const r = await p.V(() => [window.JVOICE.hearing, document.getElementById('q').value, !!window.__rec.cut || !!window.__rec.over, document.querySelector('.vmeter').hidden]), spoken = [await p.asked(), await p.note()];
    await p.click('#mic'); await p.waitForTimeout(100); await p.hear('', 'how much is the'); await p.keyboard.press('Escape'); await wait(1700); const key = await p.V(() => [window.JVOICE.hearing, document.getElementById('q').value]);
    return want({ 'the mic is closed at once': !r[0] && r[2] && r[3] || r, 'what was half heard is gone': r[1] === '' || r[1], 'nothing is asked': !spoken[0].length || spoken[0], 'he is told': spoken[1] === 'The microphone is off.' || spoken[1], 'Escape does the same': !key[0] && key[1] === '' && !(await p.asked()).length || key });
  });
  await test('J163', 'edge', async () => {
    await p.click('#mic'); await p.waitForTimeout(100); await p.V(() => { window.__late = window.__rec; }); await p.hear('', 'send the'); await p.V(() => window.JVOICE.command('Stop listening.')); await p.V(() => { window.__late.hear('send the money now', ''); }); await wait(1700); const one = [await p.asked(), await p.inputValue('#q')];
    await p.click('#mic'); await p.waitForTimeout(100); await p.V(() => { window.__late.hear('send the money now', ''); }); const two = await p.inputValue('#q'); await p.V(() => window.JVOICE.deaf());
    return want({ 'a late transcript asks nothing': !one[0].length && one[1] === '' || one, 'and does not slip into the next question': two === '' || two });
  });
  await test('J164', 'normal', async () => {
    await p.ask('Dictate a client update.'); await p.till(() => document.getElementById('vdict')); await p.waitForTimeout(100); await p.hear('', 'the new page'); const gray = await p.V(() => [document.getElementById('vdict').value, document.querySelector('.vdict i').textContent]); await p.hear('the new page is ready', 'and the'); const white = await p.V(() => document.getElementById('vdict').value);
    await p.V(() => { const t = document.getElementById('vdict'); t.value = 'The new booking page is ready'; t.dispatchEvent(new Event('input')); }); await p.hear('the new page is ready and the photos follow Friday', ''); const both = await p.inputValue('#vdict'), before = await s.py('len([n for n in store.find("note") if "photos follow" in str(n)])');
    await p.getByRole('button', { name: 'Save', exact: true }).click(); await p.till(() => window.__asked.length); await wait(900); const kept = await s.py('[str(n.get("text") or "") + "|" + str(n.get("title") or "") for n in store.find("note") if "photos follow" in str(n)]');
    return want({ 'words come one by one': gray[0] === '' && gray[1] === 'the new page' || gray, 'sure ones are written': white === 'The new page is ready' || white, 'his correction stays': both === 'The new booking page is ready and the photos follow Friday' || both, 'nothing is kept before Save': before === 0 || before, 'then it is a note, word for word': kept.join() === 'The new booking page is ready and the photos follow Friday|Client update' || kept, 'the box is gone': !(await p.$('#vdict')) });
  });
  await test('J164', 'edge', async () => {
    await p.V(() => { window.JVOICE.hush(); }); await p.ask('Dictate a client update.'); await p.till(() => document.getElementById('vdict')); await p.waitForTimeout(100); const n = await p.V(() => window.__recs); await p.hear('the shop opens on', ''); await p.V(() => window.__rec.onend()); const again = await p.till((k) => window.__recs > k, n, 3000); await p.hear('Monday at nine', ''); await p.V(() => window.__rec.onend()); await p.till((k) => window.__recs > k + 1, n, 3000); await p.hear('', 'and');
    const v = await p.V(() => [document.getElementById('vdict').value, window.__asked.length]); await p.getByRole('button', { name: 'Close', exact: true }).click(); await wait(200); return want({ 'he goes on listening': again, 'one sentence, whole': v[0] === 'The shop opens on Monday at nine' || v[0], 'nothing was sent': v[1] === 1 || v[1], 'closing stops the mic': !(await p.V(() => window.JVOICE.hearing)) });
  });
  await p.context().close(); p = await room(s);
  await test('J167', 'normal', async () => {
    if (!await p.long(2)) return 'the long answer was not read'; const a = await p.at(), t0 = await p.V(() => window.__said.length); await p.ask('Read the briefing more slowly.'); await wait(250); const b = await p.at(), r = await p.V(() => [window.S0.settings().speed, window.S0.speaking()]), n = await p.note(); await p.till(() => !window.S0.current(), null, 30000); const all = await p.V(() => window.__said);
    return want({ 'slower': r[0] === 0.88 || r, 'he goes on in the same place': (b === a || b === a + 1) && r[1] || [a, b, r], 'he says so': n === 'Slower it is.' || n, 'nothing is read twice': new Set(all).size === all.length || all, 'it is read to the end': /weather/.test(all[all.length - 1]) || all, 'nobody was asked a question for it': (await p.asked()).length === 1, t0: t0 > 0 });
  });
  await test('J167', 'edge', async () => {      // a finished recording has no speed of its own, and neither has the voice engine: the page slows the sound itself
    const d = await p.V(async () => { const S = window.S0, len = async (v) => { S.set({ speed: v }); const t = performance.now(); let a = 0; await S.say('This sentence is only here to be measured, one time at each speed.', { onstart() { a = performance.now(); } }).done; return performance.now() - (a || t); }; const one = await len(1), slow = await len(0.8); S.set({ speed: 0.8 }); return [one, slow]; });
    await p.V(() => window.JVOICE.say('A last line to read slowly.')); for (let i = 0; i < 5; i++) await p.ask('Slower.'); await wait(200); const n = await p.note(), v = await p.V(() => window.S0.settings().speed); await p.V(() => { window.JVOICE.hush(); window.S0.set({ speed: 1 }); });
    return want({ 'the same sound takes longer': Math.abs(d[1] / d[0] - 1.25) < 0.12 || d, 'at the end of the scale he says so': n === 'That is as slow as I go.' || n, 'and stays there': v >= 0.7 && v <= 0.8 || v });
  });
  await test('J168', 'normal', async () => {
    if (!await p.long(1)) return 'the long answer was not read'; await p.V(() => { window.__asked = []; }); await p.ask('Stop reading and answer my question.'); const quiet = await p.V(() => [window.S0.busy(), window.S0.level()]), ear = await p.till(() => window.JVOICE.hearing, null, 2000); await p.hear('why is the sky blue', ''); await p.till(() => window.__asked.length); const ok = await p.till(() => /The answer to: why is the sky blue/.test(document.getElementById('ansa').textContent), null, 8000), said = await p.till(() => window.__said.some((x) => /sky blue/.test(x)), null, 8000);
    return want({ 'silent at once': !quiet[0] && quiet[1] === 0 || quiet, 'he listens': ear, 'the new question is answered': ok, 'and read out': said });
  });
  await test('J168', 'edge', async () => {      // the first answer is still being thought of while he already asks the next
    await p.V(() => { window.JVOICE.hush(); window.__said.length = 0; }); const r = await p.V(async () => { const S = window.S0; async function* slow() { yield 'Old answer, part one.'; await new Promise((k) => setTimeout(k, 900)); yield 'Old answer, part two.'; yield 'Old answer, part three.'; }
      const h = S.say(slow()); await new Promise((k) => setTimeout(k, 500)); const a = S.say('The new answer.'), e = await h.done; await a.done; await new Promise((k) => setTimeout(k, 1200)); return { old: e.why, said: window.__said.slice(), busy: S.busy(), level: S.level() }; });
    return want({ 'the old one ends': r.old === 'stop' || r.old, 'its late words are never spoken': !r.said.some((x) => /part (two|three)/.test(x)) || r.said, 'the new one is': r.said.includes('The new answer.') || r.said, 'then silence': !r.busy && r.level === 0 });
  });
  await test('J169', 'normal', async () => {
    if (!await p.long(1)) return 'the long answer was not read'; await p.ask('Read this through my headphones.'); await p.till(() => window.__sink === 'hsout', null, 3000); const r = await p.V(() => [window.__sink, window.S0.settings().out, window.S0.speaking()]), n = await p.note();
    return want({ 'the chosen ones': r[0] === 'hsout' && r[1] === 'hsout' || r, 'he goes on reading there': r[2], 'he says so': n === 'Reading through Sample Headphones.' || n, 'the words stand on the screen too': /harbour is quiet/.test(await p.textContent('#ansa')) });
  });
  await test('J169', 'edge', async () => {
    if (await p.at() < 0 && !await p.long(1)) return 'nothing was being read'; await p.V(() => { window.__all = window.__devs; window.__devs = window.__devs.filter((d) => !/Headphones/.test(d.label)); navigator.mediaDevices.dispatchEvent(new Event('devicechange')); }); await p.till(() => /went away/.test(document.getElementById('vhint').textContent), null, 3000); const a = await p.V(() => [window.S0.speaking(), window.S0.current() && window.S0.current().paused(), window.S0.current() && window.S0.current().at()]), n = await p.note();
    await p.V(() => { window.__devs = window.__all; navigator.mediaDevices.dispatchEvent(new Event('devicechange')); }); await wait(300); await p.ask('Go on.'); await wait(500); const b = await p.V(() => [window.S0.speaking(), window.S0.current() && window.S0.current().at(), window.__sink]); await p.V(() => { window.JVOICE.hush(); window.S0.set({ out: '' }); });
    return want({ 'he stops instead of reading into the room': !a[0] && a[1] || a, 'he says why, the words stay': /Your headphones went away, so I stopped reading\. The words are on the screen\./.test(n) || n, 'back on his head, he goes on where he was': b[0] && b[1] === a[2] && b[2] === 'hsout' || [a, b] });
  });
  await p.context().close(); p = await room(s, { desk: false });
  await test('J603', 'normal', async () => {
    await p.click('#mic'); await p.till(() => window.__rec); await p.hear('call', 'mayor cold'); const c = await p.V(() => { const l = document.getElementById('jline'), m = l.querySelector('.mid'), s = l.querySelector('span'); return [getComputedStyle(m).color, m.textContent, getComputedStyle(s).color, s.firstChild.textContent.trim(), !!l.getClientRects().length]; }); await p.shot('J603-gray'); await p.hear('call mayor cold', 'about'); const d = await p.V(() => [document.querySelector('#jline .mid').textContent, document.querySelector('#jline span').firstChild.textContent.trim()]);
    const rgb = (x) => (/\d+, \d+, \d+/.exec(x) || [''])[0].split(', ').map(Number); return want({ 'not sure yet: gray': rgb(c[0]).join() === '142,147,168' && c[1] === 'mayor cold' || c, 'sure: white': Math.min(...rgb(c[2])) > 235 && c[3] === 'call' || c, 'it is on the screen': c[4], 'gray turns white word by word': d.join('|') === 'about|call mayor cold' || d });
  });
  await test('J603', 'edge', async () => {
    if (!await p.V(() => window.JVOICE.hearing)) { await p.click('#mic'); await wait(150); await p.hear('call mayor cold', 'about'); } await p.V(() => { window.__late = window.__rec; }); await p.click('#jline'); await wait(150); const f = await p.V(() => [document.getElementById('q').value, document.activeElement.id, window.JVOICE.hearing]); await p.fill('#q', 'call Maya Cole about the photos'); await p.V(() => window.__late.onresult && window.__late.hear('call mayor cold about it', '')); await p.press('#q', 'Enter'); await p.till(() => window.__asked.length); await wait(1700);
    const a = await p.asked(); return want({ 'touching the words puts them in the field': f[0] === 'call mayor cold about' && f[1] === 'q' && !f[2] || f, 'only the corrected text is asked, once': a.length === 1 && a[0] === 'call Maya Cole about the photos' || a });
  });
  await test('J604', 'normal', async () => {
    await p.V(() => { window.JVOICE.hush(); window.__loud = 0; }); await p.click('#mic'); await p.till(() => !document.querySelector('.vmeter').hidden, null, 4000); const lv = () => p.V(() => +(/scaleX\(([\d.]+)/.exec(document.querySelector('.vmeter').style.transform) || [0, 0])[1]); await wait(700); const none = await lv(); await p.V(() => { window.__loud = 0.05; }); await wait(700); const low = await lv(); await p.V(() => { window.__loud = 0.6; }); await wait(700); const high = await lv(); await p.shot('J604-meter');
    const look = await p.V(() => { const m = document.querySelector('.vmeter'), c = getComputedStyle(m); return [m.offsetHeight, c.backgroundImage]; }); return want({ 'silence is flat': none < 0.05 || none, 'it follows the sound': low > none + 0.1 && high > low + 0.1 || [none, low, high], 'slim and silver': look[0] <= 3 && /143, 150, 168/.test(look[1]) || look });
  });
  await test('J604', 'edge', async () => {
    if (!await p.V(() => window.JVOICE.hearing)) return 'the mic was not open'; await p.V(() => { window.__loud = 0.6; }); const r = await p.V(() => { window.JVOICE.command('Mute the microphone.'); const m = document.querySelector('.vmeter'); return [m.hidden, m.style.transform, window.__track.readyState]; }); await wait(500); const l = await p.V(() => { const m = document.querySelector('.vmeter'); return [m.hidden, m.style.transform]; });
    return want({ 'gone in the same moment': r[0] && r[1] === 'scaleX(0)' || r[1] === 'scaleX(0.000)' && r[0] || r, 'the microphone is really closed': r[2] === 'ended' || r[2], 'and stays quiet': l[0] && /scaleX\(0(\.0+)?\)/.test(l[1]) || l });
  });
  await p.context().close(); p = await room(s, { desk: false });
  const lit = () => p.V(() => { const h = window.CSS && CSS.highlights && CSS.highlights.get('jarvis-now'); return h ? [...h].map((r) => r.toString()).join('') : ''; });
  await test('J605', 'normal', async () => {
    if (!await p.long(0)) return 'the long answer was not read'; const one = await lit(), bar = await p.V(() => [...document.querySelectorAll('.jvo button')].map((x) => [x.textContent, x.getClientRects().length && x.offsetHeight >= 44])); await p.shot('J605-reading'); await p.getByRole('button', { name: 'Next', exact: true }).click(); await wait(400); const two = await lit(), at = await p.at(); const back = await p.V(() => { const c = getComputedStyle(document.getElementById('ansa')); return c.color; });
    return want({ 'the sentence being read is lit': one === 'The harbour is quiet this morning.' || one, 'the rest steps back': /142, 147, 168/.test(back) || back, 'pause and skip are there': bar.map((x) => x[0]).join() === 'Pause,Back,Next' && bar.every((x) => x[1]) || bar, 'skip goes to the next one': at === 1 && two === 'The second ship arrives at noon with the paper.' || [at, two] });
  });
  await test('J605', 'edge', async () => {
    await wait(600); await p.getByRole('button', { name: 'Pause', exact: true }).click(); await wait(200); const a = [await p.at(), await lit(), await p.V(() => [window.S0.speaking(), window.S0.level()])]; await wait(1200); const b = [await p.at(), await lit()], n = await p.V(() => window.__said.length); await p.getByRole('button', { name: 'Go on', exact: true }).click(); await wait(300); const c = [await p.at(), await lit(), await p.V(() => window.S0.speaking())]; await p.till(() => !window.S0.current(), null, 40000); const all = await p.V(() => window.__said);
    return want({ 'silent at once': !a[2][0] && a[2][1] === 0 || a, 'it waits on the sentence': a[0] === b[0] && b[0] === c[0] && a[1] === c[1] && c[1] !== '' || [a, b, c], 'and goes on from there': c[2], 'then to the end': /weather/.test(all[all.length - 1]) || all, 'the light goes out, the bar too': (await lit()) === '' && await p.V(() => document.querySelector('.jvo').hidden), n: n > 0 });
  });
  await done(s);
})().catch((e) => { console.log('FAIL the test itself: ' + (e && e.stack || e)); process.exit(1); });
