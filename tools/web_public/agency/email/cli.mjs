/* The same pack from the command line, for `python -m agency.deliver` or by hand. Writes files only, sends nothing.
     node tools/web_public/agency/email/cli.mjs client.json out_folder [--platform mailchimp|klaviyo|brevo|plain] [--flows welcome,quote]
   client.json: {trade, name, phone, email, address, city|town, link|domain, review, signer, line, color, consent, offer, asks}.
   A missing field is a placeholder and every file then says SAMPLE. The pictures are drawn by the Chrome or Edge on this machine. */
import { readFileSync, writeFileSync, mkdirSync, mkdtempSync, existsSync, rmSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { tmpdir } from 'node:os';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import * as M from './mailcore.js';
import { art } from './art.js';

const WORDS = [['dentist', /dent|orthodon/], ['hvac', /hvac|heat|furnace|plumb|air_?con/], ['barber', /barber/], ['auto', /auto|mechanic|car_repair|garage/], ['landscaping', /landscap|lawn|garden/], ['cafe', /cafe|coffee/], ['grooming', /groom/], ['medspa', /med_?spa|aesthetic/], ['gym', /gym|fitness|crossfit/], ['law', /law|attorney|legal/], ['contractor', /contract|build|roof|paint|remodel|carpent/], ['bakery', /baker|bakes|cake/]];
export function toShop(j) {
  const t = String(j.trade || j.category || '').toLowerCase().trim().replace(/[\s-]+/g, '_'), trade = M.LOOKS[t] ? t : (WORDS.find(([, re]) => re.test(t)) || [])[0];
  if (!trade) throw new Error(`trade "${t}" has no campaigns. Use one of: ${M.TRADES.join(', ')}`);
  const one = (...k) => { for (const x of k) if (j[x]) return j[x]; return ''; };
  const town = one('city', 'town'), place = [town, [j.state, j.zip].filter(Boolean).join(' ')].filter(Boolean).join(', '), street = one('address', 'postal_address');
  return { trade, name: one('name', 'business'), phone: one('phone'), email: one('email'), address: street && j.zip && !street.includes(j.zip) ? street + ', ' + place : street, city: town, link: one('link', 'booking_url', 'domain', 'site_url'), review: one('review', 'review_link'), signer: one('signer', 'owner'), line: one('line', 'tagline'), color: /^#[0-9a-f]{6}$/i.test(one('color', 'brand_color')) ? one('color', 'brand_color') : '', consent: !!j.consent, offer: j.offer || {}, asks: j.asks || {}, edits: j.edits || {} };
}
const browser = () => [process.env.CHROME, '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find((p) => p && existsSync(p));
function pic(trade, flow, accent) {
  const b = browser(); if (!b) throw new Error('No Chrome or Edge found to draw the pictures. Set CHROME to its path.');
  const d = mkdtempSync(join(tmpdir(), 'mailart-'));
  try {
    writeFileSync(join(d, 'a.html'), `<!doctype html><style>*{margin:0}svg{display:block;width:1200px;height:900px}</style>${art(trade, { flow, accent })}`);
    execFileSync(b, ['--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--window-size=1200,900', `--user-data-dir=${join(d, 'p')}`, `--screenshot=${join(d, 'a.png')}`, pathToFileURL(join(d, 'a.html')).href], { stdio: 'ignore', timeout: 60000 });
    return { data: new Uint8Array(readFileSync(join(d, 'a.png'))), ext: 'png', type: 'image/png' };
  } finally { rmSync(d, { recursive: true, force: true }); }
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const a = process.argv.slice(2), opt = (n, d) => { const i = a.indexOf(n); return i < 0 ? d : a.splice(i, 2)[1]; }, platform = opt('--platform', 'mailchimp'), ids = opt('--flows', M.FLOWS.map((f) => f.id).join(',')).split(',');
  if (a.length < 2 || !M.PLATFORMS[platform]) { console.error('node cli.mjs client.json out_folder [--platform mailchimp|klaviyo|brevo|plain] [--flows welcome,quote]'); process.exit(2); }
  try {
    const shop = toShop(JSON.parse(readFileSync(a[0], 'utf8').replace(/^\uFEFF/, ''))), open = M.planFor(shop, ids).flatMap((p) => M.check(shop, p.id, p.msgs).filter((c) => c.level === 'stop').map((c) => c.t));
    const files = await M.pack(shop, ids, { platform, pic, sample: open.length > 0 });
    for (const f of files) { const p = join(a[1], f.name); mkdirSync(dirname(p), { recursive: true }); writeFileSync(p, f.data); }
    console.log(JSON.stringify({ files: files.length, folder: join(a[1], files[0].name.split('/')[0]), open: [...new Set(open)] }, null, 1));
  } catch (e) { console.error(e.message); process.exit(1); }
}
