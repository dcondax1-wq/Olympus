// The fresh-eyes check of the supercomputer, the holograms, the coach and the sales room (12-26). Fast, no network.
import { readFileSync, existsSync } from 'node:fs';
import { hear, startCall, say, score } from '../tools/web_public/jarvis/bizpack/owner.js';
let n = 0, bad = 0; const ok = (x, m) => { n++; if (!x) { bad++; console.log('FAIL', m); } };
const W = new URL('../tools/web_public/', import.meta.url), rd = (f) => readFileSync(new URL(f, W), 'utf8');

// the sales room: a next step with a day counts, a question about their day does not
for (const t of ['Would Tuesday at 10 work to see a free demo?', 'How about Thursday morning?', 'Does Friday work for you?', 'Are you free tomorrow at 2?']) { const h = hear(t, null); ok(h.close && h.time, 'next step: ' + t); }
for (const t of ['Are you open Saturday?', 'How do people find you?', 'What about your website, is it old?', 'Is Monday your busy day?']) ok(!hear(t, null).close, 'not a next step: ' + t);
const c = startCall('ray', {}); say(c, 'Hi Ray, this is a sales call, I build websites for roofers, can I have 30 seconds?');
const r = say(c, 'How do people find you when they search roofer near me?');
ok(/neighbors|yard|one minute/i.test(r.text) && r.text.length > 40, 'Ray answers the question he was asked'); ok(!/ask how people find/i.test(r.tip), 'the tip is not the question he just asked');
say(c, 'Would Tuesday at 10 work to see a free demo?'); ok(score(c).parts.find((p) => p.id === 'close').got === 10, 'the score sees the next step');
ok(/door:lost/.test(rd('jarvis/bizpack/door.js').split('const tick')[1].split('cv.addEventListener')[0]), 'a computer too slow for the 3D door keeps the still picture');

// one tap away, and Back goes to a page that is still in use
const more = rd('renaissance/more.html'), box = more.slice(more.indexOf('id="toolsBox"')), list = box.slice(0, box.indexOf('</details>'));
ok(list.includes('href="../jarvis/coach/index.html"') && list.includes('href="../jarvis/bizpack/room.html"'), 'the coach and the sales room are in Tools');
ok(+/<small>(\d+)<\/small>/.exec(list)[1] === (list.match(/<a href=/g) || []).length, 'the count beside Tools is the number of rows');
for (const f of ['jarvis/coach/index.html', 'jarvis/bizpack/room.html']) ok(existsSync(new URL(f, W)), f);
ok(rd('jarvis/coach/index.html').includes('../../renaissance/more.html'), 'the coach goes back to JARVIS'); ok(!/on this phone only/.test(rd('jarvis/coach/page.js')), 'the coach is right on a computer too');

ok(/\[data-hs="jarvis"\]\[data-scheme\] body nav:is/.test(rd('renaissance/jarvis-home.css')), 'light mode keeps the bottom bar of the dark room dark');

// words a picture may not say
const data = rd('renaissance/super-data.js'), vis = rd('jarvis/visuals.js');
ok(!/calm moves down/.test(data) && !/words:[^,]*regime\)\.say\}/.test(vis), 'gamma is not said to push price down'); ok(/that day is over/.test(data) && /\(over\)/.test(vis), 'a past map says it is over');
ok(/popstate/.test(rd('renaissance/super-wall.js')), 'the phone Back closes the open screen');
console.log(`v-super: ${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
