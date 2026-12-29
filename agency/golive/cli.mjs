// The computer's hands for the finished site and the change request (the same code his phone runs: tools/web_public/agency/live/).
//   node agency/golive/cli.mjs site <job.json>     {intake, photos, logo, live, today, out}  -> writes the site folder, prints {pages, missing, ...}
//   node agency/golive/cli.mjs change <job.json>   {intake, text, today}                      -> prints {done, left, need, next}
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'tools', 'web_public', 'agency');
const url = (f) => new URL('file://' + path.join(ROOT, f)).href, js = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const [what, file] = process.argv.slice(2);
try {
  const S = await import(url('live/sitecore.js')), C = await import(url('live/changecore.js')), I = await import(url('intake/intakecore.js')), job = js(file), it = I.toIntake(job.intake), words = js(path.join(ROOT, 'live/looks/words.json'));
  const L = S.lookOf(it, words), make = (x, o) => S.build(x, js(path.join(ROOT, `live/looks/${L.look}-${L.trade}.json`)), words, o);
  if (what === 'site') {
    if (!L) { console.log(JSON.stringify({ no_look: true })); process.exit(0); }
    const r = make(it, { live: job.live, photos: job.photos, logo: job.logo, today: job.today });
    const put = (f, b) => { const p = path.join(job.out, f); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, b); };
    for (const [f, t] of Object.entries(r.files)) put(f, t);
    for (const f of r.kit) { put(f, fs.readFileSync(path.join(ROOT, 'f/kit', f))); if (f.endsWith('.woff2')) { const o = f.replace('.woff2', '-OFL.txt'); if (fs.existsSync(path.join(ROOT, 'f/kit', o))) put(o, fs.readFileSync(path.join(ROOT, 'f/kit', o))); } }
    console.log(JSON.stringify({ look: r.look, trade: r.trade, pages: Object.keys(r.files).filter((f) => f.endsWith('.html')), missing: r.missing, nice: r.nice }));
  } else if (what === 'change') {
    const page = L ? Object.entries(make(it, {}).files).filter(([f]) => f.endsWith('.html')).map(([, t]) => t.replace(/<(script|style)[\s\S]*?<\/\1>/g, ' ').replace(/<[^>]+>/g, '\n').replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, '&')).join('\n') : '';
    console.log(JSON.stringify(C.read(job.text, it, { today: job.today, page })));
  } else throw new Error('say "site" or "change"');
} catch (e) { console.error(String((e && e.message) || e)); process.exit(1); }
