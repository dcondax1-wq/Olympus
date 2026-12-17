// node emblem_render.js <out.png> <size> [scale] [json opts] : draws emblem.html's canvas and saves it (make_emblem.py runs it)
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const [, , out, size = '2048', scale = '1'] = process.argv;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
  await p.goto('file://' + path.join(__dirname, 'emblem.html'));
  const url = await p.evaluate(([s, k, o]) => { draw(+s, Object.assign({ scale: +k }, o)); return document.getElementById('c').toDataURL('image/png'); }, [size, scale, JSON.parse(process.argv[5] || '{}')]);
  fs.writeFileSync(out, Buffer.from(url.split(',')[1], 'base64'));
  if (errs.length) console.error(errs); await b.close();
})();
