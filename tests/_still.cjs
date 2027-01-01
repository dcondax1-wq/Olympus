// Playwright for the pages that follow HIS word about motion (tools/web_public/renaissance/motion.js): a context opened with reducedMotion: 'reduce' also says 'oly.motion' = 'still',
// so a suite gets the standing picture it was written for. Without it those pages move, whatever the system says (owner 2027-01-01).      const { chromium } = require('./_still.cjs')
const pw = require('playwright');
const wrap = (b) => new Proxy(b, { get(t, k) { if (k !== 'newContext' && k !== 'newPage') { const v = Reflect.get(t, k); return typeof v === 'function' ? v.bind(t) : v; } return async (o = {}) => { const r = await t[k](o); if (o.reducedMotion === 'reduce') await r.addInitScript(() => { try { localStorage.setItem('oly.motion', 'still'); } catch (e) { /* no storage here */ } }); return r; }; } });
module.exports = { ...pw, chromium: { launch: async (o) => wrap(await pw.chromium.launch(o)), connect: (...a) => pw.chromium.connect(...a), executablePath: () => pw.chromium.executablePath() } };
