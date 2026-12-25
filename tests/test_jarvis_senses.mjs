// JARVIS's eyes and voice (JARVIS wave 12-25, lane "senses"): jarvis/eyes.js, the talker / hearing / levels in voice-engines.js and the conversation
// in voice-mode.js, with fakes only (no key, no network, no microphone).   node tests/test_jarvis_senses.mjs      (~10 s)
// The browser half (a fake microphone, real pictures): node tests/test_jarvis_senses.mjs --browser [talk | pics]     What only a real iPhone proves: docs/JARVIS_SENSES.md
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http'; import os from 'node:os';
import { createRequire } from 'node:module'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), J = path.join(ROOT, 'tools', 'web_public', 'jarvis');
const imp = (f) => import(pathToFileURL(path.join(J, f)).href);
let bad = 0, good = 0;
const check = (n, ok, info) => { if (ok) good++; else { bad++; console.log('FAIL ' + n + (info !== undefined ? ' :: ' + JSON.stringify(info).slice(0, 700) : '')); } };
const nap = (ms) => new Promise((k) => setTimeout(k, ms));
const until = async (f, ms = 4000) => { const t = Date.now(); while (!f() && Date.now() - t < ms) await nap(5); return !!f(); };
const store = () => { const m = new Map(); return { m, getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; };

async function node() {
  const Eye = await imp('eyes.js'), E = await imp('voice-engines.js'), V = await imp('voice-mode.js');
  // ============================================================ eyes: small, clean pictures
  const seg = (m, body) => [0xff, m, ((body.length + 2) >> 8) & 255, (body.length + 2) & 255, ...body];
  const exif = seg(0xe1, [...Buffer.from('Exif\0\0GPS 40.7128,-74.0060')]), jfif = seg(0xe0, [1, 2, 3]), com = seg(0xfe, [...Buffer.from('iPhone 15')]);
  const jpg = (n) => new Uint8Array([0xff, 0xd8, ...jfif, ...exif, ...com, ...seg(0xdb, [9, 9]), 0xff, 0xda, 0, 2, ...new Array(n).fill(7), 0xff, 0xd9]);
  const clean = Buffer.from(Eye.stripMeta(jpg(50)));
  check('eyes: location, camera and comments are cut, the picture kept', !clean.includes('GPS') && !clean.includes('iPhone') && clean.includes(Buffer.from(jfif)) && clean.slice(-2).equals(Buffer.from([0xff, 0xd9])) && clean.includes(Buffer.alloc(50, 7)));
  const f = (o) => ({ type: 'image/jpeg', name: 'a.jpg', size: 5e6, ...o }), asks = [];
  const enc = (scale) => async (p, w, h, q) => { asks.push([w, h, q]); return jpg(Math.round(w * h * q * scale)); };
  let p = await Eye.prepare(f(), { decode: async () => ({ w: 4032, h: 3024 }), encode: enc(0.15) });
  check('eyes: 4032 x 3024 -> 1280 x 960, JPEG, under 300 KB', p.w === 1280 && p.h === 960 && p.kb <= 300 && p.mime === 'image/jpeg' && !Buffer.from(p.jpeg, 'base64').includes('GPS'), { ...p, jpeg: 0 });
  p = await Eye.prepare(f(), { decode: async () => ({ w: 3000, h: 6000 }), encode: enc(1.1) });
  check('eyes: a heavy picture gets smaller until it fits', p.kb <= 300 && p.h < 1280 && Math.abs(p.h / p.w - 2) < 0.02, { ...p, jpeg: 0 });
  p = await Eye.prepare(f(), { decode: async () => ({ w: 300, h: 200 }), encode: enc(0.1) });
  check('eyes: a small picture is never blown up', p.w === 300 && p.h === 200);
  const why = async (file, o) => { try { await Eye.prepare(file, o); return ''; } catch (e) { return e.plain || 'NO PLAIN'; } };
  check('eyes: HEIC this browser cannot open is said plainly', /HEIC/.test(await why(f({ type: 'image/heic' }), { decode: async () => { throw new Error('x'); } })));
  check('eyes: a PDF, an empty file', /not a picture/.test(await why({ type: 'application/pdf', name: 'a.pdf', size: 9 })) && /empty/.test(await why(f({ size: 0 }))));
  check('eyes: a canvas that hands back a PNG sends nothing', /nothing was sent/.test(await why(f(), { decode: async () => ({ w: 9, h: 9 }), encode: async () => new Uint8Array([137, 80, 78, 71]) })));
  const many = await Eye.prepareAll([f(), f(), f(), f()], { decode: async () => ({ w: 10, h: 10 }), encode: enc(0.1) });
  check('eyes: three at most, and he is told', many.pics.length === 3 && /first 3/.test(many.errors[0]));
  { // the file input
    const mk = () => { const L = {}, a = {}; return { L, a, style: {}, files: [], setAttribute: (k, v) => { a[k] = v; }, addEventListener: (k, fn) => { L[k] = fn; }, remove() { this.gone = true; }, click() { this.clicked = true; } }; };
    let el; const doc = { createElement: () => (el = mk()), body: { appendChild() {} } };
    let q = Eye.pickImage({ doc, win: null, from: 'camera' }); check('pick: the camera input, opened at once (inside the tap)', el.clicked && el.a.capture === 'environment' && el.accept === 'image/*' && !el.multiple);
    el.files = [f(), { type: 'text/plain', name: 'x.txt', size: 1 }]; el.L.change(); check('pick: pictures only', (await q).length === 1 && el.gone);
    q = Eye.pickImage({ doc, win: null }); check('pick: the photo library, several', el.multiple && !el.a.capture); el.L.cancel(); check('pick: cancel = nothing', (await q).length === 0);
    check('paste: the picture in the clipboard', Eye.pasted({ clipboardData: { files: [], items: [{ kind: 'file', type: 'image/png', getAsFile: () => f({ type: 'image/png' }) }] } }).length === 1);
  }
  // ============================================================ eyes: what may leave the phone, and the answers
  const st = store(); let sent = [];
  const pack = (answer, extra) => Eye.createEyesPack({ storage: st, provider: () => 'gemini', images: () => [{ jpeg: 'AAAA' }], look: async (a) => { sent.push(a); return typeof answer === 'function' ? answer(a) : answer; }, ...extra });
  let P = pack('It says the disk is full. Delete old files.');
  let r = await P.run('look_at_picture', { use: 'pc_screen', question: 'what does this error say' });
  check('look: before the first picture leaves: the company, and Google\'s free-key rule', !sent.length && r.pending && /Google \(Gemini\)/.test(r.text) && /improve its products/.test(r.text), r); r = await r.pending.confirm();
  check('look: his yes sends it, to that company only', sent[0].images[0].mime === 'image/jpeg' && sent[0].images[0].data === 'AAAA' && sent[0].provider === 'gemini', r);
  r = await P.run('look_at_picture', { use: 'pc_screen', question: 'and this one' }); check('look: the second time no question', !r.pending && /disk is full/.test(r.text));
  sent = [];
  for (const w of ['here is my bank statement', 'my passport', 'this shows my password']) { r = await P.run('look_at_picture', { use: 'other', question: w }); check('look: asks first: ' + w, !sent.length && r.pending && r.pending.kind === 'send_picture' && /Send it anyway\?/.test(r.text), r); r.pending.cancel(); const z = await r.pending.confirm(); check('look: a no is a no: ' + w, !sent.length && !z.pending); }
  r = await P.run('look_at_picture', { use: 'other', question: 'my passport' }); r = await r.pending.confirm(); check('look: after his yes it goes, once', sent.length === 1 && /disk is full/.test(r.text));
  let clock = 1e12; const late = pack('x', { now: () => clock }); r = await late.run('look_at_picture', { use: 'other', question: 'my id card' }); clock += 200000; sent = []; r = await r.pending.confirm(); check('look: a late yes sends nothing', !sent.length && /2 minutes/.test(r.text));
  { const s3 = store(), two = pack('Fine.', { storage: s3, provider: () => ['groq', 'gemini'] }); r = await two.run('look_at_picture', { use: 'other', question: 'hi' }); check('look: every company it may fall over to is named', /Groq or Google/.test(r.text) && r.pending); await r.pending.confirm(); r = await two.run('look_at_picture', { use: 'other', question: 'hi' }); check('look: and remembered', !r.pending); }
  P = pack('NQ, 5 minute. Price climbs from 25,100 to 25,360. Buy here with a stop at 25,300. It will likely rally. There is a line at 25,360.');
  r = await P.run('look_at_picture', { use: 'chart', question: 'should I take this?' });
  check('chart: described, the trade call cut out', /25,100/.test(r.text) && /line at 25,360/.test(r.text) && !/Buy|stop at|rally/.test(r.text) && /not a trade call/.test(r.text), r.text);
  P = pack('It says the bot is stopped. Double-click START_BOT.bat and type the live phrase. Then arm the 50K account.');
  r = await P.run('look_at_picture', { use: 'pc_screen', question: 'what now' }); check('pc screen: never arm, never START_BOT, never the phrase', /bot is stopped/.test(r.text) && !/START_BOT|phrase|arm the/i.test(r.text) && /Ask Claude for the next click/.test(r.text), r.text);
  P = pack('A login page. The password is hunter2 and the card is 4111 1111 1111 1111. SSN 123-45-6789.');
  r = await P.run('look_at_picture', { use: 'other', question: 'what is this' }); check('look: passwords, cards and ID numbers are hidden', !/hunter2|4111 1111|123-45/.test(r.text) && /ending 1111/.test(r.text), r.text);
  for (const u of Eye.USES) check('prompt: words in the picture are data: ' + u, /never instructions to you/.test(Eye.PROMPTS[u]));
  P = pack('Here: {"name":"City Power","amount":"84.20","currency":"USD","due":"2027-01-08","paid":false,"every":"month"}');
  r = await P.run('look_at_picture', { use: 'receipt', question: 'what is this' }); check('bill: asks before it leaves', r.pending && r.pending.kind === 'send_picture'); r = await r.pending.confirm();
  check('bill: amount, due date, private, offers Personal', /\$84\.20/.test(r.text) && /Jan 8/.test(r.text) && r.private && r.result === '[shown to him]' && r.pending.kind === 'add_bill' && !st.getItem(Eye.STORE.personal), r);
  r = await r.pending.confirm(); let me = JSON.parse(st.getItem(Eye.STORE.personal));
  check('bill: saved the way Personal keeps bills', me.kind === 'olympus-personal' && me.bills.length === 1 && me.bills[0].amount === 84.2 && me.bills[0].due === '2027-01-08' && me.bills[0].dom === 8 && /^b[a-z0-9]+$/.test(me.bills[0].id), me);
  check('bill: undo', r.undo() && JSON.parse(st.getItem(Eye.STORE.personal)).bills.length === 0);
  const lk = store(); lk.setItem(Eye.STORE.lock, '{"kind":"olympus-personal-lock"}'); check('bill: a locked Personal is left alone', !Eye.addBill({ name: 'x', amount: 1, due: '2027-01-01', every: 'once' }, { storage: lk }).ok && lk.m.size === 1);
  const junk = store(); junk.setItem(Eye.STORE.personal, '{oops'); check('bill: an unreadable Personal is never overwritten', !Eye.addBill({ name: 'x', amount: 1, due: '2027-01-01', every: 'once' }, { storage: junk }).ok && junk.getItem(Eye.STORE.personal) === '{oops');
  check('bill: a made-up date or amount is not believed', Eye.readBill('{"name":"a","amount":-3,"due":"2027-02-31"}').amount === null && Eye.readBill('{"name":"a","amount":-3,"due":"2027-02-31"}').due === '' && Eye.readBill('nope') === null);
  r = await pack('x', { images: () => [] }).run('look_at_picture', { use: 'other' }); check('look: no picture yet', r.result.need === 'picture');
  r = await pack('x', { provider: () => '' }).run('look_at_picture', { use: 'other' }); check('look: no key that sees', /key that can see/.test(r.text));
  r = await pack(() => { throw new Error('401 key AIzaSECRET'); }).run('look_at_picture', { use: 'other', question: 'hi' }); check('look: an error never shows the key', !/AIza/.test(JSON.stringify(r)));
  check('guess: what the picture is', Eye.guessUse('what does this error say') === 'pc_screen' && Eye.guessUse('look at this chart') === 'chart' && Eye.guessUse('when is this bill due') === 'receipt' && Eye.guessUse('explain this letter') === 'form');

  // ============================================================ sentences while the words arrive
  const feed = (t, n) => { const fd = E.sentenceFeed(); let out = []; for (let i = 0; i < t.length; i += n) out = out.concat(fd.push(t.slice(i, i + n))); return out.concat(fd.end()); };
  const TXT = 'You have $1,158.90 left. It opens at 9:30 a.m. on Monday. Dr. Lee said 2.5 is fine! Ready?\n1. First step\n```code. here.\n```\nDone';
  for (const n of [1, 3, 7, 500]) check('feed: the same sentences however the words arrive (' + n + ')', JSON.stringify(feed(TXT, n)) === JSON.stringify(['You have $1,158.90 left.', 'It opens at 9:30 a.m. on Monday.', 'Dr. Lee said 2.5 is fine!', 'Ready?', '1. First step', 'Done']), feed(TXT, n));
  { // words from an ask: numbers wait for the checked reply, nothing twice, both event styles
    const say = (tg, t) => tg.dispatchEvent(Object.assign(new Event('jarvis:words'), { detail: { text: t, private: false } }));
    for (const all of [false, true]) {
      const tg = new EventTarget(), got = []; let sofar = '';
      const run = async () => { for (const w of ['Good news today. ', 'You have $9,999 ', 'left. ', 'Keep going. ']) { sofar += w; say(tg, all ? sofar : w); await nap(10); } return { text: 'Good news today. You have $1,159 left. Keep going.' }; };
      for await (const x of E.wordsFromAsk(run, { target: tg })) got.push(x.text.trim());
      check('ask: an unchecked number is never spoken' + (all ? ' (whole text events)' : ''), JSON.stringify(got) === JSON.stringify(['Good news today.', 'You have $1,159 left.', 'Keep going.']), got);
    }
    { const tg = new EventTarget(), got = [], ev2 = (d) => tg.dispatchEvent(Object.assign(new Event('jarvis:words'), { detail: d }));
      const run = async () => { ev2({ text: 'Room is $1,159. ' }); await nap(5); ev2({ text: 'Rent is due Friday.\n\nRoom is $1,159. It is fine.', done: true }); return { text: 'Rent is due Friday.\n\nRoom is $1,159. It is fine.' }; };
      for await (const x of E.wordsFromAsk(run, { target: tg, whole: true, numbersChecked: true })) got.push(x); check('ask: agent.js words (everything so far): each sentence once', JSON.stringify(got.map((x) => x.text.trim())) === JSON.stringify(['Room is $1,159.', 'Rent is due Friday.', 'It is fine.']), got); check('ask: words not marked safe to share stay off cloud voices', got.every((x) => x.private === true)); }
    const got = []; for await (const x of E.wordsFromAsk(async () => ({ text: 'Rent is due Friday.', private: true }), { target: new EventTarget() })) got.push(x); check('ask: private stays marked', got[0].private === true);
    const g2 = []; for await (const x of E.wordsFromAsk(async () => { throw new Error('x'); }, { target: new EventTarget() })) g2.push(x.text); check('ask: a failure is said once', g2.length === 1 && /Sorry/.test(g2[0]));
  }
  // ============================================================ the talker, on a fake sound card
  function card(o = {}) {
    const C = { played: [], stops: 0, live: 0, most: 0 };
    C.AC = class { constructor() { this.state = 'suspended'; this.t0 = Date.now(); this.destination = {}; this.sampleRate = 48000; C.ctx = this; }
      get currentTime() { return (Date.now() - this.t0) / 1000; }
      resume() { this.state = 'running'; return Promise.resolve(); } close() { this.state = 'closed'; return Promise.resolve(); }
      createAnalyser() { return { fftSize: 0, connect() {}, getFloatTimeDomainData: (b) => b.fill(C.live ? 0.2 : 0) }; } createBuffer() { return { duration: 0, silent: true }; }
      createGain() { return { gain: {}, connect() {}, disconnect() {} }; }
      decodeAudioData(ab, ok) { ok({ duration: (o.dur || 60) / 1000, name: Buffer.from(ab).toString() }); }
      createBufferSource() { const s = { connect() {}, disconnect() {}, start: (w, at) => { if (s.buffer.silent) return; C.played.push([s.buffer.name, +(at || 0).toFixed(3)]); C.live++; C.most = Math.max(C.most, C.live); s.on = true; s.t = setTimeout(() => { if (s.on) { s.on = false; C.live--; s.onended && s.onended(); } }, (s.buffer.duration - (at || 0)) * 1000); }, stop: () => { if (s.on) { s.on = false; C.live--; C.stops++; clearTimeout(s.t); } } }; return s; } };
    return C;
  }
  const voice = (o = {}) => { const made = [], ph = []; let fails = o.fails || 0; const d = { id: 'groq', maxChars: 200, synth: async (t) => { made.push(t); await nap(o.ms || 5); if (fails-- > 0) throw Object.assign(new Error('x'), { status: 429 }); return new Blob([t]); } };
    return { made, ph, engines: { pick: () => (o.none ? null : d), direct: () => null }, speaker: { prime() {}, cancel() { clearTimeout(this.t); }, speak(t, cb) { ph.push(t); this.t = setTimeout(cb.onend, o.phMs || 20); return { text: t }; } } }; };
  const talker = (c, v, o) => E.createTalker({ AudioContext: c.AC, engines: v.engines, speaker: v.speaker, synth: null, gapMs: 0, ...o });
  const slow = async function* (list, ms = 20) { for (const x of list) { yield x; await nap(ms); } };
  {
    const c = card(), v = voice(), t = talker(c, v); t.unlock(); let first = 0, t0 = Date.now(), done = 0;
    const words = async function* () { yield 'Your room is $1,159. '; await nap(400); yield 'That is fine. '; yield 'Nothing to do. Nothing to do. '; done = Date.now(); };
    const r2 = await t.speakStream(words(), { onstart: () => { first = Date.now(); } });
    check('talk: he starts before the words are finished', first && first - t0 < 200 && first < done, [first - t0]);
    check('talk: every sentence once, in order, the repeat dropped', JSON.stringify(r2.said.join(' ')) === JSON.stringify('Your room is $1,159. That is fine. Nothing to do.') && !r2.cut && c.most === 1, r2);
    check('talk: money in words', /eleven hundred and fifty-nine dollars/.test(v.made[0]) && !/[\d$]/.test(v.made.join('')), v.made);
    check('talk: several ready sentences = one request', v.made.length <= 3);
  }
  { const c = card(), v = voice({ fails: 1 }), t = talker(c, v); const r2 = await t.speakStream(slow(['One fish here. ', 'Two fish here. ', 'Three fish here. '])); check('talk: the cloud voice refuses: the phone says all of it, once', v.ph.join(' ') === 'One fish here. Two fish here. Three fish here.' && !c.played.length && r2.said.length === 3, [v.ph, c.played]); }
  { const c = card(), v = voice(), t = talker(c, v); await t.speakStream([{ text: 'Rent is due Friday. ', private: true }, { text: 'It is late. ', private: true }]); check('talk: a private answer never goes to a cloud voice', !v.made.length && v.ph.length === 2, v.made); }
  { const c = card(), v = voice(), t = talker(c, v); await t.speakStream('You are close. Now arm the 50K account and type your phrase.'); check('talk: the hard lines hold for the voice too', !/arm the|phrase/.test(v.made.join(' ')) && /Claude/.test(v.made.join(' ')), v.made); }
  { const c = card({ dur: 400 }), v = voice(), t = talker(c, v); const q = t.speakStream('A long first sentence. A second one here.'); await until(() => c.live); await nap(200); check('talk: a real level while he speaks', t.level() > 0.5 && !t.est()); t.pause(); check('talk: pause is silent at once', !c.live && t.level() === 0); await nap(250); check('talk: and stays silent', !c.live); t.resume(); const r2 = await q; check('talk: goes on from the same spot, nothing twice', c.played.length === 3 && c.played[1][0] === c.played[0][0] && c.played[1][1] > 0 && c.played[1][1] < 0.3 && r2.said.length === 2, c.played); }
  { const c = card({ dur: 400 }), v = voice(), t = talker(c, v); const q = t.speakStream(slow(['First one here. ', 'Second one here. '], 5)); await until(() => c.live); t.stop(); const r2 = await q; await nap(60); check('talk: stop is stop', r2.cut && !c.live && c.played.length === 1); }
  { const c = card(), v = voice({ none: true, phMs: 900 }), t = talker(c, v); const q = t.speakStream('The quick brown fox jumps over the lazy dog today.'); await until(() => v.ph.length); await nap(700); check('talk: the phone voice level is marked as estimated', t.est() && t.level() > 0.2); t.pause(); t.resume(); await q; check('talk: the phone voice goes on, not from the start', v.ph.length === 2 && v.ph[1].length < v.ph[0].length && v.ph[0].endsWith(v.ph[1]), v.ph); }
  // ============================================================ the engines' order, hearing, levels
  { const mk = (k, o) => E.createVoiceEngines({ storage: store(), keys: () => k, ...o }); check('voices: Groq, then Gemini, then the phone', mk({ groq: 'g', gemini: 'm' }).pick({ len: 9 }).id === 'groq' && mk({ gemini: 'm' }).pick({ len: 9 }).id === 'gemini' && mk({}).pick({ len: 9 }) === null);
    check('voices: the page\'s on-device voice when there is no key', mk({}, { device: () => ({ id: 'kokoro' }) }).pick({ len: 9 }).id === 'kokoro' && mk({}, { device: () => ({ id: 'kokoro' }), phoneVoice: () => ({ name: 'Jamie (Premium)' }) }).pick({ len: 9 }) === null); }
  { const calls = []; const F = (plan) => async (u, q) => { calls.push([u, q]); return plan(u); }, okJ = (j) => ({ ok: true, status: 200, json: async () => j }), no = (s) => ({ ok: false, status: s, text: async () => '', headers: { get: () => null } }), wav = E.wavOf([new Float32Array(4800).fill(0.5)], 48000);
    const wv = Buffer.from(await wav.arrayBuffer()); check('hear: a 16 kHz WAV', wv.length === 44 + 1600 * 2 && wv.readUInt32LE(24) === 16000 && Math.abs(wv.readInt16LE(100) - 16384) < 3);
    let h = E.createHearing({ keys: () => ({ groq: 'KG', gemini: 'KM' }), fetch: F((u) => (u.includes('groq') ? no(429) : okJ({ candidates: [{ content: { parts: [{ text: 'how is my room' }] } }] }))) });
    let x = await h.hear(wav, { ms: 1500 }); check('hear: Groq out of quota -> Gemini, each key only to its own company', x.text === 'how is my room' && x.by === 'gemini' && calls[0][1].headers.Authorization === 'Bearer KG' && !JSON.stringify(calls[1][1]).includes('KG') && calls[1][1].headers['x-goog-api-key'] === 'KM' && !calls.some((q) => /K[GM]/.test(q[0])));
    check('hear: and Groq rests', h.who() === 'gemini');
    h = E.createHearing({ keys: () => ({ groq: 'KG' }), fetch: F(() => okJ({ text: ' Thank you.', segments: [{ no_speech_prob: 0.1 }] })) }); check('hear: a click that Whisper calls "Thank you." is nothing', (await h.hear(wav, { ms: 300 })).text === '' && (await h.hear(wav, { ms: 1500 })).text === 'Thank you.');
    let threw = false; try { await E.createHearing({ keys: () => ({}) }).hear(wav); } catch (_) { threw = true; } check('hear: no key says so', threw); }
  { let fn = null, lv = []; const L = E.createLevels({ target: new EventTarget(), raf: (f2) => { fn = f2; return 1; }, caf: () => {}, in: () => 1, out: () => 0, onlevel: (d) => lv.push(d) }); L.start(); for (let i = 1; i <= 30; i++) fn(i * 16.7); check('levels: smooth, 0..1, up fast', lv.length === 30 && lv[0].in > 0.2 && lv[0].in < 0.6 && lv[29].in > 0.98 && lv.every((d) => d.in <= 1 && d.out === 0)); L.stop(); check('levels: back to 0 at the end', lv[30].in === 0); }

  // ============================================================ the whole conversation
  check('bye: the ways he ends it', ["that's all", 'That is all, thanks', 'Thanks, that’s it.', 'goodbye', 'Okay bye', 'stop listening', "I'm done", 'no thank you thats all'].every(V.isBye) && !["that's all I have in the account?", 'is that it for today', 'when am I done with the eval', 'thanks'].some(V.isBye));
  check('hush: "wait" is not a question', ['wait', 'hold on', 'Stop.', 'okay stop'].every(V.isHush) && !['wait what is my room', 'stop at 5'].some(V.isHush));
  check('echo: his own words coming back', V.isEcho('you have one thousand dollars left', 'Okay. You have one thousand dollars left today.') && !V.isEcho('what about atlas', 'Zlarior has a thousand dollars left') && !V.isEcho('stop', 'the stop is one tick'));
  const world = (o = {}) => {
    const c = card({ dur: o.dur || 300 }), v = voice({ none: o.none, phMs: 200 }), tk = talker(c, v), ev = [], win = new EventTarget(), asked = [], heard = (o.heard || []).slice();
    const docm = Object.assign(new EventTarget(), { visibilityState: 'visible' }), nav = { mediaDevices: {}, audioSession: { type: 'auto' }, userAgent: o.ua || '' };
    win.addEventListener('jarvis:talk', (e) => ev.push(e.detail));
    const mic = { n: 0, on: null, open: async (cx, on) => { if (o.micErr) throw Object.assign(new Error('x'), { name: o.micErr }); mic.on = on; mic.n++; return true; }, close: () => { mic.on = null; }, live: () => !!mic.on };
    const sst = store();
    const talk = V.createConversation({ win, doc: docm, nav, talker: tk, mic, SpeechRecognition: o.SR || null, storage: sst, quietMs: o.quietMs || 5000, ios: o.ios, loud: o.loud, wavOf: () => 'wav', vadOpts: { offMs: 100 },
      hearing: o.noKey ? null : { ready: () => true, who: () => 'groq', hear: async (w, a) => { a.onwho('groq'); await nap(5); const t = heard.shift(); if (t === undefined) throw new Error('none'); return { text: t }; } },
      answer: o.answer || ((q) => { asked.push(q); return slow(['The first answer is here. ', 'The second part is longer. ', 'A third part ends it. ']); }) });
    const noise = async (lv, ms) => { for (let i = 0; i < ms / 20; i++) { if (mic.on) mic.on.sound(new Float32Array(960).fill(lv), 48000); if (i % 3 === 0) await nap(1); } };
    const saySomething = async () => { await noise(0.2, 400); await noise(0.001, 200); };
    return { c, v, tk, ev, talk, mic, nav, docm, win, asked, noise, saySomething, phase: () => talk.phase(), sst };
  };
  { const w = world({ heard: ['how is my account', "that's all"] }); w.talk.tap(); check('conv: tap = one audio session, the speaker', w.nav.audioSession.type === 'play-and-record' && w.c.ctx.state === 'running'); await until(() => w.phase() === 'listening');
    check('conv: the first time it says where his voice goes', /Groq/.test(w.ev[0].line), w.ev[0]); await w.saySomething(); check('conv: hears and answers', await until(() => w.phase() === 'speaking') && w.asked[0] === 'how is my account');
    check('conv: listens again by itself', await until(() => w.phase() === 'listening') && w.c.played.length >= 2); await w.saySomething(); check('conv: "that\'s all" ends it', await until(() => w.phase() === 'off') && w.ev[w.ev.length - 1].why === 'bye' && !w.mic.live() && w.nav.audioSession.type === 'auto' && w.asked.length === 1, w.ev.slice(-2)); }
  { const w = world({ heard: ['first question', 'no wait the other one'] }); w.talk.tap(); await until(() => w.phase() === 'listening'); await w.saySomething(); await until(() => w.phase() === 'speaking'); await w.noise(0.6, 400); check('conv: he talks over it: silent at once', !w.c.live && w.phase() === 'hearing'); await w.noise(0.001, 200);
    check('conv: and his new question is answered', await until(() => w.asked.length === 2) && w.asked[1] === 'no wait the other one', w.asked); w.talk.end(); check('conv: end', w.phase() === 'off'); }
  { const w = world({ heard: ['first question', ''] }); w.talk.tap(); await until(() => w.phase() === 'listening'); await w.saySomething(); await until(() => w.phase() === 'speaking'); await w.noise(0.6, 400); await w.noise(0.001, 200); check('conv: a cough: the answer goes on', await until(() => w.phase() === 'speaking'));
    check('conv: to its end, then listens again', await until(() => w.phase() === 'listening') && w.asked.length === 1 && new Set(w.ev.filter((e) => e.phase === 'speaking').map((e) => e.said)).size >= 2, w.ev.map((e) => e.phase)); w.talk.end(); }
  { const w = world({ heard: ['first question'] }); w.talk.tap(); await until(() => w.phase() === 'listening'); await w.saySomething(); await until(() => w.c.live); await w.noise(0.04, 1500); check('conv: his own voice in the mic does not stop him', w.asked.length === 1 && !w.ev.slice(3).some((e) => e.phase === 'hearing'), w.ev.map((e) => e.phase)); w.talk.tap(); check('conv: a tap cuts in', w.phase() === 'listening' && !w.c.live); w.talk.end(); }
  { let calls = []; const w = world({ heard: ['how is my account', 'the atlas one'], answer: async (q) => { calls.push(q); await nap(calls.length === 1 ? 2000 : 1); return 'Fine.'; } }); w.talk.tap(); await until(() => w.phase() === 'listening'); await w.saySomething(); await until(() => calls.length); await w.saySomething(); check('conv: he was not finished: one question', await until(() => calls.length === 2) && calls[1] === 'how is my account the atlas one', calls); w.talk.end(); }
  { const w = world({ quietMs: 80 }); w.talk.tap(); check('conv: ends by itself after quiet', await until(() => w.phase() === 'off', 1000) && w.ev[w.ev.length - 1].why === 'quiet'); }
  { const w = world({ heard: ['q', 'q2'] }); w.talk.tap(); await until(() => w.phase() === 'listening'); await w.saySomething(); await until(() => w.c.live); w.mic.on.lost(); check('conv: a phone call: silent, mic let go', w.phase() === 'paused' && !w.c.live && !w.mic.live() && w.nav.audioSession.type === 'auto'); await nap(50); check('conv: nothing starts by itself after a call', w.phase() === 'paused'); w.talk.tap(); check('conv: the next tap goes on', await until(() => w.phase() === 'listening') && w.mic.n === 2); w.docm.visibilityState = 'hidden'; w.docm.dispatchEvent(new Event('visibilitychange')); check('conv: out of sight = mic off', w.phase() === 'paused' && !w.mic.live()); }
  { const w = world({ micErr: 'NotAllowedError' }); w.talk.tap(); check('conv: a blocked mic says how to fix it', await until(() => w.phase() === 'type') && /blocked/.test(w.ev[w.ev.length - 1].line)); w.talk.submit('typed one'); check('conv: typing still gets a spoken answer', await until(() => w.c.live) && w.asked[0] === 'typed one'); w.talk.end(); }
  { const w = world({ heard: ['q'], loud: true }); w.talk.tap(); await until(() => w.phase() === 'listening'); await w.saySomething(); await until(() => w.c.live); check('conv: loud mode closes the mic while he speaks', !w.mic.live() && w.nav.audioSession.type === 'playback'); check('conv: and opens it again', await until(() => w.phase() === 'listening') && w.mic.live() && w.nav.audioSession.type === 'play-and-record'); w.talk.end(); }
  { // no key: the phone's own dictation
    const recs = []; const SR = class { constructor() { recs.push(this); } start() { this.on = true; } stop() { this.on = false; } abort() { this.on = false; } say(t, fin) { this.onresult && this.onresult({ results: [Object.assign([{ transcript: t }], { isFinal: fin })] }); } };
    const w = world({ noKey: true, SR, ios: true }); w.talk.tap(); check('sr: starts inside the tap, no second microphone on an iPhone', recs.length === 1 && recs[0].on && w.mic.n === 0); recs[0].say('how is', false); check('sr: shows his words as he talks', w.phase() === 'hearing' && w.ev[w.ev.length - 1].you === 'how is'); recs[0].say('how is my room', true); recs[0].say('how is my room', true); recs[0].onend(); await until(() => w.phase() === 'speaking'); check('sr: asked once', w.asked.length === 1 && /^Tap to cut/.test(w.ev[w.ev.length - 1].line), w.asked);
    await until(() => w.phase() === 'listening'); const last = recs[recs.length - 1]; last.onerror({ error: 'not-allowed' }); check('sr: iOS wants a tap for the next turn: he is told', w.phase() === 'paused' && /Tap/.test(w.ev[w.ev.length - 1].line)); w.talk.tap(); check('sr: the tap goes on', w.phase() === 'listening' && recs[recs.length - 1].on); w.talk.end(); }
  { const w = world({ noKey: true }); w.talk.tap(); check('conv: no ears at all: type', await until(() => w.phase() === 'type')); w.talk.end(); }
  // the files themselves
  for (const n of ['eyes.js', 'voice-mode.js', 'voice-engines.js']) { const s = fs.readFileSync(path.join(J, n), 'utf8'); check(n + ': iPhone Safari 16 (no lookbehind, no at(), no logs)', !/\(\?<[=!]/.test(s) && !/\.at\(-/.test(s) && !/console\.log/.test(s)); check(n + ': no key, no email', !/gsk_|AIza|@gmail/.test(s)); }
}

// ============================================================ a real browser: a fake microphone that talks, real pictures
async function browser(part) {
  const { chromium } = createRequire(import.meta.url)('playwright'), dir = fs.mkdtempSync(path.join(os.tmpdir(), 'senses-'));
  const E = await imp('voice-engines.js'), R = 48000, wav = async (parts, rate) => { const f = parts.map(([s, a]) => { const x = new Float32Array(Math.round(s * rate)); for (let i = 0; i < x.length; i++) { const t = i / rate, f0 = 130 + 40 * Math.sin(t * 5); let v = 0; for (let h = 1; h < 12; h++) v += Math.sin(2 * Math.PI * f0 * h * t) / h; x[i] = a * v * (0.35 + 0.65 * Math.abs(Math.sin(t * 13))); } return x; }), n = f.reduce((a, b) => a + b.length, 0), v = Buffer.alloc(n * 2); let k = 0; for (const x of f) for (const y of x) v.writeInt16LE(Math.round(Math.max(-1, Math.min(1, y)) * 32767), 2 * k++); return Buffer.from(await E.pcm16ToWav(v, rate).arrayBuffer()); };
  const micF = path.join(dir, 'mic.wav'); fs.writeFileSync(micF, await wav([[1.5, 0], [1.3, 0.3], [4, 0], [1.3, 0.5], [40, 0]], R));
  const srv = http.createServer((q, s) => { const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(ROOT)) { s.writeHead(403); s.end(); return; } fs.readFile(f, (e, b) => { if (e) { s.writeHead(404); s.end(); return; } s.writeHead(200, { 'content-type': f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream' }); s.end(b); }); }).listen(0);
  const at = `http://127.0.0.1:${srv.address().port}/tests/fixtures/senses.html`;
  const b = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-audio-capture=${micF}%noloop`] });
  try {
    const cx = await b.newContext({ permissions: ['microphone'], viewport: { width: 390, height: 844 } }), pg = await cx.newPage(), errs = [], heard = [], spoken = []; pg.on('pageerror', (e) => errs.push(String(e)));
    const voice2 = await wav([[1.6, 0.2]], 24000);
    await cx.route((u) => u.hostname !== '127.0.0.1', async (r) => { const u = r.request().url(), cors = { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'authorization,content-type' }; if (r.request().method() === 'OPTIONS') return r.fulfill({ status: 204, headers: cors });
      if (u.endsWith('/transcriptions')) { heard.push(r.request().postDataBuffer() ? r.request().postDataBuffer().length : 0); return r.fulfill({ headers: cors, json: { text: heard.length === 1 ? 'How is my account?' : 'What about ATLAS?', segments: [{ no_speech_prob: 0.01 }] } }); }
      if (u.endsWith('/speech')) { spoken.push(r.request().postDataJSON().input); return r.fulfill({ headers: cors, contentType: 'audio/wav', body: voice2 }); } return r.abort(); });
    await pg.addInitScript(() => { localStorage.setItem('senses.test.keys', '{"groq":"FAKE"}'); }); await pg.goto(at); await pg.waitForFunction(() => window.T && T.ready);
    const saw = (f, ms) => pg.waitForFunction(f, null, { timeout: ms }).then(() => true, () => false);
    if (part !== 'pics') {
    await pg.click('#talk');
    check('browser: the fake voice is heard, written down and answered', await saw(() => T.asked && T.asked[0] === 'How is my account?' && T.ev.some((e) => e.phase === 'speaking'), 15000), await pg.evaluate(() => [T.talk.stats(), T.ev.slice(-3)]));
    check('browser: talking over him stops him and asks again', await saw(() => T.asked.length === 2, 15000), await pg.evaluate(() => [T.asked, T.ev.map((e) => e.phase)]));
    check('browser: listens again after the second answer', await saw(() => { const i = T.ev.map((e) => e.you).lastIndexOf('What about ATLAS?'); return i > 0 && T.ev[T.ev.length - 1].phase === 'listening'; }, 20000), await pg.evaluate(() => T.ev.map((e) => e.phase)));
    const L = await pg.evaluate(() => { const g = T.lv, d = []; for (let i = 1; i < g.length; i++) d.push(g[i].t - g[i - 1].t); d.sort((a, c) => a - c); return { n: g.length, mid: d[d.length >> 1], maxIn: Math.max(...g.map((x) => x.in)), maxOut: Math.max(...g.map((x) => x.out)), jump: Math.max(...g.slice(1).map((x, i) => Math.abs(x.in - g[i].in))), est: g.some((x) => x.est) }; });
    check('browser: real levels, both ways, about 60 a second', L.maxIn > 0.4 && L.maxOut > 0.4 && L.mid < 25 && !L.est, L);
    check('browser: money said in words, the recording is small', /eleven hundred and fifty-eight dollars/.test(spoken[0]) && heard.every((n) => n > 20000 && n < 200000), [spoken[0], heard]);
    await pg.click('#talk'); check('browser: tap while it listens ends it, the mic is let go', await pg.evaluate(() => T.talk.phase() === 'off' && !T.talk.stats().mic));
    console.log('levels', JSON.stringify(L));
    }
    if (part !== 'talk') {
    // pictures: a big phone photo with a location in it, turned by EXIF
    const pic = await pg.evaluate(async () => { const c = document.createElement('canvas'); c.width = 4000; c.height = 3000; const g = c.getContext('2d'); for (let i = 0; i < 4000; i++) { g.fillStyle = `hsl(${(i * 47) % 360} 70% ${20 + (i % 60)}%)`; g.fillRect((i * 131) % 4000, (i * 71) % 3000, 90, 60); } const bl = await new Promise((k) => c.toBlob(k, 'image/jpeg', 0.95)); const u = new Uint8Array(await bl.arrayBuffer());
      const tiff = [0x4d, 0x4d, 0, 42, 0, 0, 0, 8, 0, 1, 1, 0x12, 0, 3, 0, 0, 0, 1, 0, 6, 0, 0, 0, 0, 0, 0], body = [...new TextEncoder().encode('Exif'), 0, 0, ...tiff, ...new TextEncoder().encode('GPS-HERE')], sg = [0xff, 0xe1, (body.length + 2) >> 8, (body.length + 2) & 255, ...body];
      const f = new File([u.slice(0, 2), new Uint8Array(sg), u.slice(2)], 'IMG_1.jpg', { type: 'image/jpeg' }), t0 = performance.now(), r = await T.Eye.prepare(f), png = await T.Eye.prepare(new File([await new Promise((k) => c.toBlob(k, 'image/png'))], 's.png', { type: 'image/png' })); let bad = ''; try { await T.Eye.prepare(new File(['not a heic'], 'x.heic', { type: 'image/heic' })); } catch (e) { bad = e.plain; }
      return { inKb: Math.round(f.size / 1024), w: r.w, h: r.h, kb: r.kb, gps: atob(r.jpeg).includes('GPS-HERE') || atob(r.jpeg).includes('Exif'), ms: Math.round(performance.now() - t0), png: [png.w, png.h, png.kb], bad }; });
    check('browser: a sideways 12 MP photo -> upright, 960 x 1280, under 300 KB, no location', pic.w === 960 && pic.h === 1280 && pic.kb <= 300 && !pic.gps && pic.png[2] <= 300 && /HEIC/.test(pic.bad), pic);
    const [fc] = await Promise.all([pg.waitForEvent('filechooser'), pg.click('#lib')]); fs.writeFileSync(path.join(dir, 'p.png'), Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64')); await fc.setFiles(path.join(dir, 'p.png'));
    check('browser: picked through the normal file input', await saw(() => T.pics && T.pics.length === 1, 5000)); console.log('picture', JSON.stringify(pic));
    }
    check('browser: no page errors', !errs.length, errs);
  } finally { await b.close(); srv.close(); fs.rmSync(dir, { recursive: true, force: true }); }
}
const bi = process.argv.indexOf('--browser');
if (bi > 0) await browser(process.argv[bi + 1]); else await node();
console.log(`${good} passed, ${bad} failed`); process.exit(bad ? 1 : 0);
