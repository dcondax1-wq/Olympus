/* WITH A KEY IN: what he says "between us", and his words about the brain on this device, never reach an AI outside. BRAIN's rig logs every AI request.
   NODE_PATH=$(npm root -g) node tests/test_p0101_local_key.cjs */
const fs = require('fs'), path = require('path'), RIG = path.join(__dirname, 'p0101_brain_rig.cjs'); if (!fs.existsSync(RIG)) { console.log('[NOT YET] tests/p0101_brain_rig.cjs (BRAIN) is not here'); process.exit(0); }
let n = 0, bad = 0; const ok = (name, c, x) => { n++; if (!c) bad++; console.log(`[${c ? 'PASS' : 'FAIL'}] ${name}${c ? '' : '  -> ' + JSON.stringify(x === undefined ? '' : x).slice(0, 500)}`); };
(async () => {
  const R = await require(RIG).rig({}), sent = (re) => R.log.filter((a) => re.test(JSON.stringify(a.body))).length;
  const up = async (f, w) => { await R.c.addInitScript(f); await R.p.reload(); await R.p.waitForFunction((w) => window.JARVIS_SMART && window.JARVIS_SMART.plus && window.JLOCAL && (!w || window.JLOCAL.state === w), w, { timeout: 60000, polling: 200 }); };
  await up(() => Object.defineProperty(Navigator.prototype, 'gpu', { configurable: true, get: () => ({ requestAdapter: async () => ({ features: new Set(['shader-f16']), limits: {}, info: {} }) }) }), 'off');
  let r = await R.say('tell me something about octopuses'); ok('a question of the world goes to the AI with the key', r.asked.length > 0, r);
  r = await R.say('between us: I am scared of zebrafinches'); ok('"between us", no brain on: nobody reads it, and it says so', !sent(/zebrafinch/i) && /nobody has read it/.test(r.text), [sent(/zebrafinch/i), r.text]);
  r = await R.say('turn on the offline brain'); ok('"turn on the offline brain": the size first', /\d (?:MB|GB)/.test(r.text) && !/copy the key/.test(r.text), r.text); r = await R.say('no'); ok('   "no" is about that', /Left as it is/.test(r.text) && !r.asked.length, r.text);
  r = await R.say('turn on the brain on this device'); ok('"turn on the brain on this device": the size, not the key window', /\d (?:MB|GB)/.test(r.text) && !/copy the key/.test(r.text), r.text); r = await R.say('no'); ok('   "no" is about that', /Left as it is/.test(r.text) && !r.asked.length, r.text);
  await up(() => { window.LanguageModel = { availability: async () => 'available', create: async () => ({ append: async () => {}, clone: undefined, destroy() {}, promptStreaming: () => new ReadableStream({ start(c) { c.enqueue('A small true answer from this device.'); c.close(); } }) }) }; }, 'ready');
  r = await R.say('between us: I am scared of zebrafinches'); ok('"between us", the brain on: answered here only', /true answer from this device/.test(r.text) && !sent(/zebrafinch/i), [sent(/zebrafinch/i), r.text]);
  for (const q of ['between us: is it normal to dislike parties', 'between us, what do people regret most', 'ask the offline brain why cats purr']) { r = await R.say(q); ok(`   "${q}"`, !r.asked.length && /from this device/.test(r.text), [r.asked.length, r.text]); }
  r = await R.say('make it shorter'); ok('   "make it shorter" after it stays here too', !r.asked.length && /from this device/.test(r.text), r.text);
  r = await R.say('tell me something about lighthouses'); ok('the next question is the AI\'s again', r.asked.length > 0, r.text); ok('   and the secret is not in the talk it is sent', !sent(/zebrafinch/i) && !sent(/small true answer/i), sent(/zebrafinch/i)); ok('no fault on the page', !R.errs.length, R.errs);
  console.log(`${n - bad}/${n}`); await R.close(); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', String(e).slice(0, 600)); process.exit(1); });
