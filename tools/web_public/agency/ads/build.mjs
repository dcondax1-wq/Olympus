/* One intake file in, the whole ads pack out (no network, nothing sent):
     node tools/web_public/agency/ads/build.mjs intake.json out-folder
   The page's "Save the brief" button writes the intake file. Pictures come out as SVG here; the page makes the PNGs. */
import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {join, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {files, packName} from './pack.js?v=1';
import {clean} from './adscore.js?v=1';
import {socialAds, SIZES} from './copy.js?v=1';
import {poster} from './art.js?v=1';

const [src, out] = process.argv.slice(2);
if (!src) { console.error('usage: node build.mjs intake.json [out-folder]'); process.exit(2); }
const i = clean(JSON.parse(readFileSync(src, 'utf8'))), dir = out || packName(i), put = (n, d) => { const f = join(dir, n); mkdirSync(dirname(f), {recursive: true}); writeFileSync(f, d); };
let face = ''; try { face = `@font-face{font-family:Bricolage;font-weight:200 800;src:url(data:font/woff2;base64,${readFileSync(join(dirname(fileURLToPath(import.meta.url)), '../launch/fonts/bricolage.woff2')).toString('base64')})}`; } catch { /* the system face */ }
const list = files(i); for (const f of list) put(f.name, f.data);
let n = 0; for (const a of socialAds(i)) for (const size of Object.keys(SIZES)) { put(`social/${a.id}-${size}.svg`, poster(i, a, {size, face})); n++; }
console.log(`${dir}: ${list.length} files, ${i.services.length} landing pages, ${n} pictures. Nothing is live and nothing was sent.`);
