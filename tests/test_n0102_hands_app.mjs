// HANDS, night of 2027-01-02: several orders in one sentence, his routines, windows, closing, settings, his newest file, any page by its name. The real jobs and the real texts of mac.js / win.js on a pretend computer.
//   node tests/test_n0102_hands_app.mjs
import { computer, CALLS, SAFETY, check, done, memory, neighbour } from './test_p0101_apphands_kit.mjs';
import { createHands, HELP } from '../tools/jarvis_deep/hands/index.js';
import { PS } from '../tools/jarvis_deep/hands/win.js';
const L = neighbour('tools/web_public/jarvis/hands.js'), mk = L ? (await import(L)).createHands : null, now = () => new Date(2027, 0, 2, 13, 15).getTime();
async function make(kind, o = {}) { const c = computer({ kind, ...(kind === 'win' ? { PS } : {}), ...o }); const H = await createHands({ desktop: c.desktop, doc: c.doc, ui: c.ui, storage: o.storage || memory(), calls: CALLS || {}, safety: SAFETY, pause: 0, stats: false, now, every: 1e6, hands: mk ? mk({ now }) : null }); return { ...c, H, hear: (t, op) => H.hear(t, op) }; }
const mac = (o) => make('mac', o), pc = (o) => make('win', o); let r;
/* several in one sentence */
{ const x = await mac(); r = await x.hear('open spotify, set a timer for 10 minutes and open notes'); check('three things, three done', r.ok && x.log.opened.join() === '/Applications/Spotify.app,/Applications/Notes.app' && x.H.later.list().length === 1, [r, x.log.opened]);
  r = await x.hear('open youtube, reddit and my downloads'); check('"open" is carried on', x.log.links.join() === 'https://www.youtube.com/,https://www.reddit.com/' && x.log.opened.at(-1) === '/Users/nova/Downloads', [r, x.log.links]);
  r = await x.hear('open spotify and sell two nq'); check('a trade in the list: nothing is done', !r.ok && x.log.opened.length === 3, [r, x.log.opened]);
  r = await x.hear('open NinjaTrader and open Notes'); check('the bot\'s program in the list: nothing is done', !r.ok && x.log.opened.length === 3, r); r = await x.hear('open terminal and open Notes'); check('one is refused and said, the other opens', x.log.opened.at(-1) === '/Applications/Notes.app' && x.log.opened.length === 4, r);
  const a = new AbortController(); a.abort(); const n = x.log.opened.length; await x.hear('open spotify and open notes', { signal: a.signal }); check('he speaks over it: nothing more', x.log.opened.length === n); }
{ const x = await mac({ yes: [true] }); r = await x.hear('open Zorbix and then type: see you'); check('the app is missing: nothing is typed in the wrong window', !x.log.typed.length, [r, x.log.typed]); }
/* routines */
{ const s = memory(), x = await mac({ storage: s }); r = await x.hear('movie night'); check('movie night', r.ok && x.log.links.includes('https://www.netflix.com/') && x.state.volume === 60 && /^Movie night/.test(r.text), [r, x.log.links]);
  r = await x.hear('my work mode is open Slack, Notes and set a timer for 40 minutes'); check('made his own', /Kept/.test(r.text) && !x.log.opened.length, r);
  const y = await mac({ storage: s }); r = await y.hear('work mode'); check('his own, after a new start', y.log.opened.join() === '/Applications/Notes.app' && y.H.later.list().length === 1, [r, y.log.opened, y.log.links]);
  r = await y.hear('start work mode on my pc'); check('meant for the other computer: not here', r === null || !r.ok, r);
  r = await y.hear('when I say deep dive, sell two nq and open notes'); check('no trade goes into a routine', r === null || !r.ok, r); r = await y.hear('my work mode is delete my files and open terminal'); check('nothing that deletes', r === null || !r.ok, r);
  s.setItem('jarvis.routines.v1', JSON.stringify({ 'work mode': { steps: ['open terminal', 'delete everything', 'open notes'] } })); const z = await mac({ storage: s }); await z.hear('work mode'); check('a changed store opens nothing closed', z.log.opened.join() === '/Applications/Notes.app', z.log.opened);
  r = await y.hear('my routines'); check('the list', /Movie night/.test(r.text) && /Gym time/.test(r.text)); check('a word of his talk is no routine', await y.hear('work') === null && await y.hear('focus') === null); }
/* windows */
{ const x = await mac(); r = await x.hear('put Notes and Google Chrome side by side'); const W = x.state.windows; check('side by side', r.ok && W.Notes.x === 0 && W.Notes.w === 720 && W['Google Chrome'].x === 720 && W.Notes.y === 25 && W.Notes.h === 815 && r.text === 'Notes left, Google Chrome right.', [r, W]);
  r = await x.hear('put the windows back'); check('back where they were', W.Notes.x === 50 && W.Notes.w === 700 && W['Google Chrome'].h === 500, [r, W]); r = await x.hear('put the windows back'); check('twice: said plainly', !r.ok, r);
  r = await x.hear('put spotify on the right and notes on the left'); check('said the other way round', W.Notes.x === 0 && W.Spotify.x === 720, [r, W]);
  r = await x.hear('make notes full screen'); check('full', W.Notes.w === 1440 && W.Notes.x === 0, [r, W.Notes]); r = await x.hear('minimize spotify'); check('down', W.Spotify.min === true, r);
  r = await x.hear('put this window on the left'); check('the one behind me', r.ok && x.log.hidden === 1, r);
  r = await x.hear('open discord, notes and chrome side by side'); check('three', r.ok && /in the middle/.test(r.text), r);
  r = await x.hear('put notes and ninjatrader side by side'); check('NinjaTrader is not moved', !r.ok && !(x.state.windows['NinjaTrader 8']), r); r = await x.hear('put notes next to zorbix'); check('not here: said', !r.ok && /zorbix/i.test(r.text), r);
  r = await x.hear('hide everything'); check('hide everything but me', x.log.hid.includes('Notes') && !x.log.hid.includes('Claude'), [r, x.log.hid]); }
{ const x = await mac({ state: { trusted: false } }); r = await x.hear('put notes and chrome side by side'); check('no Accessibility: the way there', !r.ok && /Privacy & Security, Accessibility/.test(r.text), r); }
{ const x = await mac({ state: { windows: { Notes: null } } }); r = await x.hear('put notes on the left'); check('an app without a window', !r.ok && /no window/.test(r.text), r); }
/* close */
{ const x = await mac({ state: { running: ['Claude', 'Spotify', 'Notes', 'NinjaTrader 8', 'Terminal'], unsaved: ['Notes'] } }); r = await x.hear('close spotify and notes'); check('closed, and the one that asks', /Spotify is closed/.test(r.text) && /Notes is still open/.test(r.text), r);
  for (const t of ['close ninjatrader', 'quit terminal', 'close claude', 'close everything']) { const n = x.log.closed.length; r = await x.hear(t); check('never: ' + t, r && !r.ok && x.log.closed.length === n, r); }
  for (const t of ['close the deal', 'close my tasks', 'close my position', 'shut up', 'close the loop on this']) { const n = x.log.closed.length; r = await x.hear(t); check('not for this computer: ' + t, (r === null || !r.ok) && x.log.closed.length === n, r); }
  r = await x.hear('close discord'); check('not open: said', /not open/.test(r.text), r); }
/* settings */
for (const [t, k] of [['open wifi settings', 'wifi'], ['open the bluetooth settings', 'Bluetooth'], ['change my wallpaper', 'Wallpaper'], ['turn on do not disturb', 'Focus'], ['show me display settings', 'Displays'], ['check for updates', 'Software-Update']]) { const x = await mac(); r = await x.hear(t); check(t, r && r.ok && new RegExp('^x-apple.systempreferences:.*' + k).test(x.log.links.at(-1)), [r, x.log.links]); }
{ const x = await mac(); r = await x.hear('dark mode'); check('dark', x.state.dark === true, r); await x.hear('light mode'); check('light', x.state.dark === false); }
/* files */
{ const H = '/Users/nova/', x = await mac({ state: { dirs: { [H + 'Downloads']: { 'old.pdf': 1, 'new plan.pdf': 9, 'half.crdownload': 99, '.DS_Store': 100 }, [H + 'Desktop']: { 'Screenshot 1.png': 3, 'Screenshot 2.png': 7, 'z.txt': 50 } }, files: [H + 'Documents/budget.xlsx', H + 'Documents/budget old.xlsx', H + 'Documents/trip plan.pdf', H + 'Library/trip.db'] } });
  r = await x.hear('open my latest download'); check('newest download', x.log.opened.at(-1) === H + 'Downloads/new plan.pdf' && r.private, [r, x.log.opened]); r = await x.hear('open my last screenshot'); check('last screenshot', x.log.opened.at(-1) === H + 'Desktop/Screenshot 2.png', r);
  r = await x.hear('open the budget spreadsheet'); check('the one that is called just that', x.log.opened.at(-1) === H + 'Documents/budget.xlsx', r); r = await x.hear('open the trip file'); check('one hit opens', x.log.opened.at(-1) === H + 'Documents/trip plan.pdf', r); r = await x.hear('open the moon file'); check('no hit: what to say next', /another word/.test(r.text), r); }
{ const H = '/Users/nova/', x = await mac({ state: { dirs: { [H + 'Downloads']: { 'setup.dmg': 9 } } } }); r = await x.hear('open my newest download'); check('a program is not started', x.log.opened.join() === H + 'Downloads', [r, x.log.opened]); }
/* pages */
for (const [t, u] of [['pull up nikes website', 'https://www.nike.com/'], ['can you get me to netflix', 'https://www.netflix.com/'], ['go to hulu', 'https://www.hulu.com/'], ['search ebay for desk lamp', 'https://www.ebay.com/sch/i.html?_nkw=desk%20lamp'], ['look up hiking boots on amazon', 'https://www.amazon.com/s?k=hiking%20boots'], ['open youtube and search for lofi beats', 'https://www.youtube.com/results?search_query=lofi%20beats']]) { const x = await mac(); r = await x.hear(t); check(t, x.log.links.at(-1) === u, [r, x.log.links]); }
{ const x = await mac(); r = await x.hear('open reddit in chrome'); check('in the browser he names', x.log.browser === 'Google Chrome' && x.log.links.at(-1) === 'https://www.reddit.com/', [r, x.log.links]); r = await x.hear('open the zorbix website'); check('a page nobody knows is looked up', /google\.com\/search/.test(x.log.links.at(-1)) && /looked it up/.test(r.text), r); }
for (const t of ['what can you do here', 'What can you do on my mac?', 'what can you open', 'show me what you can do']) { const x = await mac(); r = await x.hear(t); check(t, r && /side by side/.test(r.text) && r.follow.length, r); }
check('what it is told to say, it can do', (await Promise.all(HELP.map(async ([t]) => { const x = await mac({ yes: [true, true], state: { dirs: { '/Users/nova/Downloads': { 'a.pdf': 1 } }, search: { drake: { track: 'P', artist: 'Drake' } } } }); return [t, await x.hear(t)]; }))).every(([t, q]) => q || console.log('   not heard: ' + t)));
/* the PC */
{ const x = await pc(); r = await x.hear('put notes and spotify side by side'); const W = x.state.windows; check('PC: side by side', r.ok && W.Notes.w === 720 && W.Spotify.x === 720, [r, W]); r = await x.hear('put the windows back'); check('PC: back', W.Spotify.x === 50, [r, W]); r = await x.hear('close spotify'); check('PC: close', !x.state.running.includes('Spotify'), r);
  r = await x.hear('hide everything'); check('PC: down', r.ok && x.log.hid, r); r = await x.hear('open wifi settings'); check('PC: a settings page', x.log.links.at(-1) === 'ms-settings:network-wifi', r); await x.hear('dark mode'); check('PC: dark', x.state.dark === true); r = await x.hear('movie night'); check('PC: a routine', x.log.links.includes('https://www.netflix.com/'), [r, x.log.links]);
  check('PC: only known texts ran', x.log.ran.every((q) => q.ps || /rundll32/.test(q.file))); }
/* nonsense */
{ const x = await mac(); for (const t of ['', '   ', 'and and and', ', , ,', 'open', 'close', 'put', 'x'.repeat(5000), 'open ' + 'a and '.repeat(60), 'side by side', 'undefined', '{}', 'open ../../etc/passwd', 'open file:///etc/passwd', 'open javascript:alert(1)']) { let ok = true; try { r = await x.hear(t); ok = r === null || typeof r.text === 'string'; } catch (e) { ok = false; r = e.message; } check('nonsense: ' + t.slice(0, 30), ok && !x.log.opened.some((p) => /passwd/.test(p)) && !x.log.links.some((p) => /passwd|^javascript|^file/.test(p)), [r, x.log.links]); } }
{ const x = await mac(); const [a, b] = await Promise.all([x.hear('put notes on the left'), x.hear('open spotify')]); check('two at once', a.ok && b.ok, [a, b]); }
done('hands night 0102, app');
