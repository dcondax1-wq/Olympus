// node states.cjs <w> <h> <touch 0|1> <out prefix> : switch through all tabs with real taps, play, open a clue, and photograph
const { chromium } = require('playwright');
(async () => {
  const [w, h, t, out] = [+process.argv[2], +process.argv[3], process.argv[4] === '1', process.argv[5]];
  const b = await chromium.launch(); const c = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, isMobile: t, hasTouch: t, timezoneId: 'America/New_York' });
  const p = await c.newPage(); const errs = []; p.on('pageerror', (e) => errs.push('ERR ' + e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push('CON ' + m.text()); });
  await p.goto('http://127.0.0.1:8795/site/index.html'); await p.waitForTimeout(2500);
  const tap = async (sel) => { const e = p.locator(sel).first(); if (t) await e.tap({ timeout: 3000 }); else await e.click({ timeout: 3000 }); };
  const names = ['next', 'detect', 'coach', 'teach', 'desk'], info = [];
  for (let round = 0; round < 2; round++) for (const n of names) {
    const t0 = Date.now(); await tap(`#tabs button[data-id="${n}"]`); await p.waitForTimeout(round ? 500 : 1500);
    const r = await p.evaluate(() => ({ hash: location.hash, sw: document.documentElement.scrollWidth, cls: document.getElementById('panel').className, line: document.getElementById('line').innerText.replace(/\s+/g, ' ').slice(0, 70), nodes: document.querySelectorAll('*').length }));
    info.push(`${round} ${n} ${Date.now() - t0}ms ${JSON.stringify(r)}`); if (round === 0) await p.screenshot({ path: `${out}_${n}.jpg`, quality: 80, type: 'jpeg' });
  }
  // play on each for two seconds, then back
  for (const n of names) { await tap(`#tabs button[data-id="${n}"]`); await p.waitForTimeout(300); await tap('#play'); await p.waitForTimeout(1800); await p.screenshot({ path: `${out}_${n}_play.jpg`, quality: 80, type: 'jpeg' }); }
  console.log(info.join('\n')); console.log(errs.length ? errs.join('\n') : 'no errors'); await b.close();
})();
