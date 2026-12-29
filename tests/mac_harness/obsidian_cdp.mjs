// clicks the vault-trust button in the real Obsidian window and keeps pictures of it (made-up notes only)
import fs from 'node:fs';
const out = process.argv[2], wait = (ms) => new Promise((r) => setTimeout(r, ms));
let t = null; for (let i = 0; i < 15 && !t; i++) { try { t = (await (await fetch('http://127.0.0.1:9222/json')).json()).find((x) => x.type === 'page' && /index\.html/.test(x.url)); } catch {} if (!t) await wait(2000); }
if (!t) { console.log('no window found'); process.exit(1); }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; }); let n = 0; const p = new Map();
ws.onmessage = (m) => { const j = JSON.parse(m.data); if (p.has(j.id)) { p.get(j.id)(j.result); p.delete(j.id); } };
const send = (method, params = {}) => new Promise((r) => { p.set(++n, r); ws.send(JSON.stringify({ id: n, method, params })); });
const ev = async (e) => (await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }))?.result?.value;
const shot = async (f) => { const r = await send('Page.captureScreenshot', { format: 'png' }); if (r?.data) fs.writeFileSync(`${out}/${f}`, Buffer.from(r.data, 'base64')); };
await wait(3000); await shot('2_trust.png');
console.log('dialog:', JSON.stringify(await ev(`[...document.querySelectorAll('.modal')].map(m => m.innerText).join(' || ').slice(0, 700)`)));
console.log('buttons:', JSON.stringify(await ev(`[...document.querySelectorAll('.modal button')].map(b => b.innerText)`)));
const did = await ev(`(() => { const b = [...document.querySelectorAll('.modal button')].find(b => /trust/i.test(b.innerText)); if (!b) return ''; b.click(); return b.innerText; })()`);
if (did) fs.writeFileSync(`${out}/trusted`, did); await wait(6000); await shot('3_after.png');
console.log('plugins on:', JSON.stringify(await ev(`[...(window.app?.plugins?.enabledPlugins || [])]`)), 'open modals:', JSON.stringify(await ev(`[...document.querySelectorAll('.modal')].map(m => m.innerText.slice(0, 160))`)));
await ev(`document.querySelectorAll('.modal-close-button').forEach(b => b.click())`); await wait(1500); await shot('4_notes.png');
console.log('notices:', JSON.stringify(await ev(`[...document.querySelectorAll('.notice')].map(m => m.innerText.slice(0, 200))`)), 'status:', JSON.stringify(await ev(`document.querySelector('.status-bar')?.innerText`)));
process.exit(0);
