// Screenshots (and optional walkthrough video) of one design direction at iPhone size.
// Usage (from the repo root):  node research/design/1217/tools/shoot.js d1 [--video] [--long] [--only=home,trading]
// Output: research/design/1217/shots/<dir>-NN-<name>.png (390x844 CSS px, deviceScaleFactor 2)
//         shots/<dir>-switch.png and <dir>-open.png = 4-frame strips of the move (animations slowed 10x to catch them)
//         --long: shots/long/<dir>-<view>.png (whole screen scrolled out, scale 1, for review)
//         --video: shots/<dir>-walkthrough.mp4 (about 14 s)
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const { execFileSync } = require('child_process');

const dir = process.argv[2];
if (!dir) { console.error('usage: shoot.js d1 [--video] [--long] [--only=home,trading]'); process.exit(2); }
const args = process.argv.slice(3);
const VIDEO = args.includes('--video');
const LONG = args.includes('--long');
const onlyArg = (args.find(a => a.startsWith('--only=')) || '').slice(7);
const ONLY = onlyArg ? onlyArg.split(',') : null;
const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'shots');
fs.mkdirSync(OUT, { recursive: true });
const file = path.join(ROOT, dir + '.html');
const url = (q) => 'file://' + file + '?shot=1' + (q ? '&' + q : '');

const VIEWS = [
  ['01-home', 'view=home'],
  ['02-home-alerts', 'view=home&alerts=1'],
  ['04-trading', 'view=trading'],
  ['05-money', 'view=money'],
  ['06-agency', 'view=agency'],
  ['07-planner', 'view=planner'],
  ['08-jarvis', 'view=jarvis'],
  ['09-home-dark', 'view=home&theme=dark'],
  ['10-trading-alerts', 'view=trading&alerts=1'],
];

async function ready(page) {
  await page.waitForLoadState('load');
  await page.evaluate(() => document.fonts && document.fonts.ready);
  await page.waitForTimeout(450);
}

async function strip(page, ctx, from, to, name) {
  // films the real move at full speed with Chrome's screencast, then keeps 4 frames: before, early, middle, settled
  await page.goto(url('view=' + from));
  await ready(page);
  const cdp = await ctx.newCDPSession(page);
  const frames = [];
  cdp.on('Page.screencastFrame', async f => {
    frames.push({ data: f.data, t: f.metadata.timestamp });
    try { await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }); } catch (e) {}
  });
  await page.evaluate(() => { const d = document.createElement('div'); d.id = 'tick'; d.style.cssText = 'position:fixed;left:0;top:0;width:1px;height:1px;opacity:.01;z-index:9999;pointer-events:none'; document.body.appendChild(d); let k = 0; window.__tick = setInterval(() => { d.style.background = (k++ % 2) ? '#000' : '#fff'; }, 8); });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 95, maxWidth: 780, maxHeight: 1688, everyNthFrame: 1 });
  await page.waitForTimeout(300);
  const t0 = await page.evaluate((v) => { window.oly.go(v); return Date.now() / 1000; }, to);
  await page.waitForTimeout(900);
  await cdp.send('Page.stopScreencast');
  await page.evaluate(() => { clearInterval(window.__tick); const d = document.getElementById('tick'); if (d) d.remove(); });
  const pick = (dt) => frames.reduce((best, f) => Math.abs(f.t - (t0 + dt)) < Math.abs(best.t - (t0 + dt)) ? f : best, frames[0]);
  const chosen = [pick(-0.05), pick(0.09), pick(0.17), pick(0.8)];
  const files = chosen.map((f, i) => { const fn = path.join(OUT, `.${dir}-${name}-${i}.jpg`); fs.writeFileSync(fn, Buffer.from(f.data, 'base64')); return fn; });
  const outFile = path.join(OUT, `${dir}-${name}.png`);
  execFileSync('python3', ['-c', `
import sys
from PIL import Image
fs=sys.argv[2:]; out=sys.argv[1]
ims=[Image.open(f).convert('RGB') for f in fs]
w,h=ims[0].size; s=0.5; W=int(w*s); H=int(h*s); g=24
c=Image.new('RGB',(W*len(ims)+g*(len(ims)+1),H+2*g),(231,232,234))
for i,im in enumerate(ims):
    c.paste(im.resize((W,H),Image.LANCZOS),(g+i*(W+g),g))
c.save(out)
`, outFile, ...files]);
  files.forEach(f => fs.unlinkSync(f));
  console.log('strip', outFile, frames.length + ' frames');
}

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });

  if (VIDEO) {
    // crisp 2x video from Chrome's own screencast frames (Playwright's recorder draws at 1x)
    await page.goto(url('view=home'));
    await ready(page);
    const cdp = await ctx.newCDPSession(page);
    const frames = [];
    cdp.on('Page.screencastFrame', async f => {
      frames.push({ data: f.data, t: f.metadata.timestamp });
      try { await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }); } catch (e) {}
    });
    await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: 780, maxHeight: 1688, everyNthFrame: 1 });
    // keep frames flowing while nothing moves: a 1px invisible ticker
    await page.evaluate(() => { const d = document.createElement('div'); d.style.cssText = 'position:fixed;left:0;top:0;width:1px;height:1px;opacity:.01;z-index:9999;pointer-events:none'; document.body.appendChild(d); let k = 0; setInterval(() => { d.style.background = (k++ % 2) ? '#000' : '#fff'; }, 33); });
    await page.waitForTimeout(1400);
    const seq = [['trading', 1900], ['money', 1700], ['agency', 1700], ['planner', 1700], ['jarvis', 1600], ['home', 1500]];
    for (const [v, ms] of seq) {
      await page.evaluate((v) => v === 'home' ? (window.oly.home ? window.oly.home() : window.oly.go('home')) : window.oly.go(v), v);
      await page.waitForTimeout(ms);
    }
    await page.evaluate(() => window.oly.alerts && window.oly.alerts(true));
    await page.waitForTimeout(2200);
    if (await page.evaluate(() => !!(window.oly && window.oly.smart))) {
      // the deck (d5): smart start deals the card for this hour, then a real finger swipe flips it
      await page.evaluate(() => window.oly.alerts(false));
      await page.waitForTimeout(700);
      await page.evaluate(() => window.oly.smart('session'));
      await page.waitForTimeout(2300);
      const y = 430;
      await page.mouse.move(330, y); await page.mouse.down();
      for (let k = 1; k <= 16; k++) { await page.mouse.move(330 - k * 14, y + k * 0.6); await page.waitForTimeout(16); }
      await page.mouse.up();
      await page.waitForTimeout(1900);
    }
    await cdp.send('Page.stopScreencast');
    const vdir = path.join(OUT, '.video'); fs.rmSync(vdir, { recursive: true, force: true }); fs.mkdirSync(vdir, { recursive: true });
    let list = 'ffconcat version 1.0\n';
    frames.forEach((f, i) => {
      const fn = path.join(vdir, String(i).padStart(5, '0') + '.jpg');
      fs.writeFileSync(fn, Buffer.from(f.data, 'base64'));
      const dur = i < frames.length - 1 ? Math.max(0.001, frames[i + 1].t - f.t) : 0.8;
      list += `file '${fn}'\nduration ${dur.toFixed(4)}\n`;
    });
    list += `file '${path.join(vdir, String(frames.length - 1).padStart(5, '0') + '.jpg')}'\n`;
    fs.writeFileSync(path.join(vdir, 'list.txt'), list);
    const mp4 = path.join(OUT, `${dir}-walkthrough.mp4`);
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(vdir, 'list.txt'), '-vf', 'fps=30,scale=780:-2:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-crf', '22', '-preset', 'medium', '-movflags', '+faststart', mp4]);
    fs.rmSync(vdir, { recursive: true, force: true });
    console.log('video', mp4, frames.length + ' frames');
    await browser.close();
    if (errors.length) console.log('ERRORS:\n' + errors.join('\n'));
    return;
  }

  for (const [name, q] of VIEWS) {
    if (ONLY && !ONLY.some(o => name.includes(o))) continue;
    await page.goto(url(q));
    await ready(page);
    const f = path.join(OUT, `${dir}-${name}.png`);
    await page.screenshot({ path: f });
    console.log('shot', f);
  }
  if (!ONLY || ONLY.includes('strip')) {
    await strip(page, ctx, 'home', 'trading', '03a-open');
    await strip(page, ctx, 'trading', 'money', '03b-switch');
  }
  if (LONG) {
    fs.mkdirSync(path.join(OUT, 'long'), { recursive: true });
    for (const v of ['home', 'trading', 'money', 'agency', 'planner', 'jarvis']) {
      await page.goto(url('view=' + v));
      await ready(page);
      // measure the tallest scrolled screen and grow the viewport to show all of it
      const h = await page.evaluate(() => {
        let m = 844;
        document.querySelectorAll('body *').forEach(s => {
          const cs = getComputedStyle(s);
          if (!/(auto|scroll)/.test(cs.overflowY) || s.scrollHeight <= s.clientHeight + 4) return;
          const r = s.getBoundingClientRect();
          if (r.width > 200 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && !s.closest('[inert],[aria-hidden="true"]')) m = Math.max(m, s.scrollHeight + r.top + (innerHeight - r.bottom));
        });
        return Math.min(m, 6000);
      });
      const p2 = await ctx.newPage();
      await p2.setViewportSize({ width: 390, height: Math.ceil(h) });
      await p2.goto(url('view=' + v));
      await ready(p2);
      await p2.screenshot({ path: path.join(OUT, 'long', `${dir}-${v}.png`), scale: 'css' });
      await p2.close();
    }
  }
  // automatic checks: horizontal overflow, tiny text, small tap targets on the current (last) page
  const checks = [];
  for (const v of ['home', 'trading', 'money', 'agency', 'planner', 'jarvis']) {
    await page.goto(url('view=' + v));
    await ready(page);
    const r = await page.evaluate(() => {
      const out = { overflowX: document.documentElement.scrollWidth > innerWidth + 1, small: [], targets: [] };
      const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && r.bottom > 0 && r.top < innerHeight && r.left < innerWidth && r.right > 0; };
      document.querySelectorAll('body *').forEach(el => {
        if (!vis(el)) return;
        const own = Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim());
        if (own) { const fs = parseFloat(getComputedStyle(el).fontSize); if (fs < 12) out.small.push((el.className || el.tagName) + ' ' + fs + 'px "' + el.textContent.trim().slice(0, 30) + '"'); }
      });
      document.querySelectorAll('a[href],button,[role=button],[role=tab],input,select,[tabindex="0"]').forEach(el => {
        if (!vis(el) || el.closest('.statusbar,.about,[inert],[aria-hidden="true"]')) return;
        const r = el.getBoundingClientRect();
        if (r.width < 44 - 0.5 || r.height < 44 - 0.5) out.targets.push((el.getAttribute('aria-label') || el.textContent.trim().slice(0, 24) || el.className) + ` ${Math.round(r.width)}x${Math.round(r.height)}`);
      });
      out.small = out.small.slice(0, 12); out.targets = out.targets.slice(0, 12);
      return out;
    });
    checks.push(v + ': overflowX=' + r.overflowX + (r.small.length ? '\n   text<12px: ' + r.small.join(' | ') : '') + (r.targets.length ? '\n   targets<44: ' + r.targets.join(' | ') : ''));
  }
  console.log('CHECKS\n' + checks.join('\n'));
  if (errors.length) console.log('ERRORS:\n' + [...new Set(errors)].join('\n'));
  await browser.close();
})();
