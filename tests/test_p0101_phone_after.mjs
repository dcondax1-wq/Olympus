// The words right after an alarm or the lights on his phone: another hour, another room, never mind, did it work. Run: node tests/test_p0101_phone_after.mjs
const J = new URL('../tools/web_public/jarvis/apps60/', import.meta.url).href, { createPhone } = await import(J + 'phone.js'), R = await import(J + 'recipes.js');
const store = () => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; };
let ok = 0, all = 0; const talk = (...L) => { const P = createPhone({ win: null, device: 'phone', storage: store(), now: () => 1798830000000, recipe: R.recipe }); for (const [t, want] of L) { all++; const r = P.takes(t) ? P.hear(t, {}) : null, good = want === null ? !r : !!r && (r.text.includes(want) || want === 'Dropped' && /no alarm|nothing/i.test(r.text)); if (good) ok++; else console.log('[FAIL]', t, '->', r && r.text); } };
talk(['wake me up at 7 tomorrow', '7:00 AM'], ['actually 6 30', '6:30 AM'], ["never mind I don't need it", 'Dropped'], ['never mind', null]);
talk(['set an alarm for 7', '7:00 AM'], ['make it half past six', '6:30 AM'], ['eight fifteen instead', '8:15 AM'], ['did that work', 'cannot see']);
talk(['turn off the lights', 'Lights off'], ['just the bedroom', 'Bedroom lights off'], ['ok do movie night instead', 'Movie night'], ['did that actually work?', 'cannot see']);
talk(['lights off', 'Lights off'], ['what time is it', null], ['buy 2 nq then', null], ['how is the bot then', null], ['forget it', 'Dropped']);
talk(['wake me up at 7', '7:00 AM'], ['add 12 and 30', null], ['six times seven', null], ['never mind the weather', null]);
console.log(`phone, the words after: ${ok} of ${all}`); process.exit(ok === all ? 0 : 1);
