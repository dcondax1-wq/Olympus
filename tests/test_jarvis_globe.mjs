// The Jarvis market globe (night-globe 2026-12-06): node tests for jarvis/globe-core.js (the session clock, the caption, the sun),
// jarvis/globe-land.js (the baked land) and the wiring in jarvis/index.html / globe.js.
//   node tests/test_jarvis_globe.mjs          (run by tests/test_node_suites.py, group apps)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const JV = path.join(ROOT, 'tools', 'web_public', 'jarvis');
const G = await import(pathToFileURL(path.join(JV, 'globe-core.js')).href);
const L = await import(pathToFileURL(path.join(JV, 'globe-land.js')).href);
let bad = 0;
const check = (name, ok, info) => { if (!ok) bad++; console.log((ok ? '[PASS] ' : '[FAIL] ') + name + (ok ? '' : '  -> ' + JSON.stringify(info))); };
const at = (iso) => new Date(iso);

// the ET clock (winter = UTC-5, summer = UTC-4)
const et = G.etParts(at('2026-12-07T14:30:00Z'));
check('a. ET clock: 14:30Z on Mon Dec 7 is Mon 9:30 ET', et.dow === 1 && et.min === 570, et);
check('a. ET clock: summer offset (13:30Z Jul 7 = 9:30 ET)', G.etParts(at('2026-07-07T13:30:00Z')).min === 570);

// the sessions, edge by edge
const open = (id, iso) => G.isOpen(id, G.etParts(at(iso)));
check('b. CME: closed Sun 17:59 ET, open Sun 18:00 ET', !open('cme', '2026-12-06T22:59:00Z') && open('cme', '2026-12-06T23:00:00Z'));
check('b. CME: the daily break Mon 17:00-18:00 ET', open('cme', '2026-12-07T21:59:00Z') && !open('cme', '2026-12-07T22:00:00Z') && !open('cme', '2026-12-07T22:59:00Z') && open('cme', '2026-12-07T23:00:00Z'));
check('b. CME: shut Fri 17:00 ET, closed all Saturday', open('cme', '2026-12-11T21:59:00Z') && !open('cme', '2026-12-11T22:00:00Z') && !open('cme', '2026-12-12T17:00:00Z'));
check('b. London 03:00-11:30 ET weekdays', !open('london', '2026-12-07T07:59:00Z') && open('london', '2026-12-07T08:00:00Z') && open('london', '2026-12-07T16:29:00Z') && !open('london', '2026-12-07T16:30:00Z') && !open('london', '2026-12-06T10:00:00Z'));
check('b. NY cash 09:30-16:00 ET weekdays', !open('ny', '2026-12-07T14:29:00Z') && open('ny', '2026-12-07T14:30:00Z') && open('ny', '2026-12-07T20:59:00Z') && !open('ny', '2026-12-07T21:00:00Z'));
check('b. Asia 19:00-04:00 ET: from Sunday evening, none on Friday evening', open('asia', '2026-12-07T00:00:00Z') && open('asia', '2026-12-07T08:59:00Z') && !open('asia', '2026-12-07T09:00:00Z') && !open('asia', '2026-12-12T00:30:00Z'));

// the caption: honest, computed
const cap = (iso) => G.caption(at(iso));
check('c. Mon 9:20 ET: "London open · NY opens in 10m"', cap('2026-12-07T14:20:00Z') === 'London open · NY opens in 10m', cap('2026-12-07T14:20:00Z'));
check('c. Mon 7:20 ET: "London open · NY opens in 2h 10m"', cap('2026-12-07T12:20:00Z') === 'London open · NY opens in 2h 10m', cap('2026-12-07T12:20:00Z'));
check('c. Sunday morning: weekend, Globex opens in ...', cap('2026-12-06T13:00:00Z') === 'Weekend · Globex opens in 10h', cap('2026-12-06T13:00:00Z'));
check('c. Mon 17:30 ET: the daily break, Globex reopens in 30m', cap('2026-12-07T22:30:00Z') === 'Globex daily break · Globex reopens in 30m', cap('2026-12-07T22:30:00Z'));
check('c. Mon 11:00 ET: London + NY open', cap('2026-12-07T16:00:00Z').indexOf('London + NY open') === 0, cap('2026-12-07T16:00:00Z'));
const pins = G.pins(at('2026-12-07T14:20:00Z'));
check('c. pins: four cities, London open with time left, NY opens in 10m', pins.length === 4 && pins[1].open && /left$/.test(pins[1].label) && pins[2].label === 'opens in 10m', pins);

// the sun
const s1 = G.sun(at('2026-06-21T12:00:00Z')), s2 = G.sun(at('2026-12-21T17:00:00Z'));
check('d. sun: June solstice noon UTC near 23.4N, 0E', Math.abs(s1.lat - 23.44) < 0.3 && Math.abs(s1.lon) < 2, s1);
check('d. sun: Dec solstice 17:00 UTC near 23.4S, 75W', Math.abs(s2.lat + 23.44) < 0.3 && Math.abs(s2.lon + 75) < 2, s2);

// the land: every row decodes to W cells, about 29-33% land on the map (Antarctica's rows inflate it), the poles right
const rows = L.LAND.split('|'); let land = 0, okW = rows.length === L.H; const cell = (lat, lon) => { const y = Math.floor((90 - lat) / 180 * L.H), x = Math.floor((lon + 180) / 360 * L.W); let c = 0, v = 0; for (const ch of rows[y]) { const r = L.AL.indexOf(ch); if (x < c + r) return v; c += r; v ^= 1; } return -1; };
rows.forEach((r) => { let w = 0, v = 0; for (const ch of r) { const n = L.AL.indexOf(ch); if (v) land += n; w += n; v ^= 1; } if (w !== L.W) okW = false; });
check('e. land: ' + L.H + ' rows of ' + L.W + ' cells', okW);
check('e. land: share of the map plausible', land / (L.W * L.H) > 0.25 && land / (L.W * L.H) < 0.35, land / (L.W * L.H));
check('e. land: Kansas, Sahara, Siberia land; mid-Atlantic, mid-Pacific sea', cell(38.5, -98) === 1 && cell(23, 10) === 1 && cell(62, 100) === 1 && cell(30, -40) === 0 && cell(0, -150) === 0);
check('e. land: small (< 40 KB)', fs.statSync(path.join(JV, 'globe-land.js')).size < 40000);

// the wiring
const html = fs.readFileSync(path.join(JV, 'index.html'), 'utf8'), js = fs.readFileSync(path.join(JV, 'globe.js'), 'utf8');
check('f. index.html: the card under the hero, its room held inline, globe.js imported in an idle slice after load (not eager), globe.css non-blocking',
  /id="mktGlobe"/.test(html) && /\.mg-stage \{ position: relative; height: clamp\(/.test(html) && /import\('\.\/globe\.js\?v=[^']+'\)/.test(html) && !/<script[^>]+src="\.\/globe\.js/.test(html) && /href="\.\/globe\.css\?v=[^"]+" media="print"/.test(html));
check('f. globe.js: text by textContent only, three.js by a dynamic import of the vendored module, DPR capped at 2, no textures',
  !/innerHTML|insertAdjacentHTML|document\.write/.test(js) && /import\('\.\/three\.module\.min\.js'\)/.test(js) && /Math\.min\(2, window\.devicePixelRatio/.test(js) && !/Texture\(/.test(js));
check('f. globe.js: pauses (IntersectionObserver, visibilitychange, the home hidden), reduced motion, a 2D fallback',
  /IntersectionObserver/.test(js) && /visibilitychange/.test(js) && /homeEl\.hidden/.test(js) && /prefers-reduced-motion/.test(js) && /function build2D/.test(js));
check('f. the payload of the globe files stays under 120 KB', ['globe.js', 'globe-core.js', 'globe-land.js', 'globe.css'].reduce((a, f) => a + fs.statSync(path.join(JV, f)).size, 0) < 120000);

console.log(bad ? `\n${bad} FAILED` : '\nall passed');
process.exit(bad ? 1 : 0);
