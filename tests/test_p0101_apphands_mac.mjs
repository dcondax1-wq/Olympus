// The Claude-app JARVIS installed on his Mac: his own sentences, the real jobs, the real osascript texts, a pretend Mac.   node tests/test_p0101_apphands_mac.mjs
import { computer, CALLS, check, done, memory, neighbour } from './test_p0101_apphands_kit.mjs';
import { createHands } from '../tools/jarvis_deep/hands/index.js';
const L = neighbour('tools/web_public/jarvis/hands.js'); let mk = null; if (L) { mk = (await import(L)).createHands; } else console.log('note: jarvis/hands.js (BRAIN) is not here, the jobs run without it');
const now = () => new Date(2027, 0, 1, 13, 15).getTime();
async function mac(o = {}) { const c = computer({ kind: 'mac', ...o }), storage = o.storage || memory(); const H = await createHands({ desktop: c.desktop, doc: c.doc, ui: c.ui, storage, calls: CALLS || {}, pause: 0, stats: !!o.stats, now, every: 1e6, hands: mk ? mk() : null, cfg: { site: 'https://example.org' } }); await H.started; return { ...c, H, storage, hear: (t, x) => H.hear(t, x) }; }
let m = await mac(), r;
/* open */
r = await m.hear('hey jarvis, can you open Spotify for me'); check('open an app', r.ok && m.log.opened.at(-1) === '/Applications/Spotify.app', [r, m.log.opened]);
r = await m.hear('open chrome'); check('open by its short name', m.log.opened.at(-1) === '/Applications/Google Chrome.app', r);
r = await m.hear('open trading view'); check('two words, one app', m.log.opened.at(-1) === '/Applications/TradingView.app', r);
r = await m.hear('open my downloads folder'); check('a folder', m.log.opened.at(-1) === '/Users/nova/Downloads', r);
r = await m.hear('open youtube'); check('a page', m.log.links.at(-1) === 'https://www.youtube.com/', r);
r = await m.hear('open espn.com'); check('an address he says', m.log.links.at(-1) === 'https://www.espn.com/', r);
check('his Olympus pages are not for this computer', await m.hear('open trading') === null && await m.hear('open home') === null && await m.hear('open the planner') === null);
check('what is not here is somebody else\'s', await m.hear('open the pod bay doors') === null);
let n = m.log.opened.length; r = await m.hear('open NinjaTrader'); check('NinjaTrader stays shut', r && !r.ok && m.log.opened.length === n, r);
r = await m.hear('open terminal'); check('a terminal stays shut', r && !r.ok && m.log.opened.length === n, r);
/* music and sound */
r = await m.hear('play Drake'); check('play an artist: search box, play, looked at', /Passionfruit by Drake/.test(r.text) && m.log.keys.some((k) => k[1] === 'type Drake') && m.log.keys.every((k) => k[0] === 'Spotify'), [r, m.log.keys]);
r = await m.hear('pause'); check('pause', r.ok && m.state.player.state === 'paused', r);
r = await m.hear('next song'); check('next', /Next Song/.test(r.text), r);
r = await m.hear("what's playing"); check('what is playing', /Next Song by Somebody/.test(r.text), r);
r = await m.hear('play something nobody has'); check('no hit: the search is open and he is told', /one tap on play/.test(r.text) && /^spotify:search:/.test(m.log.links.at(-1)), r);
r = await m.hear('volume 30'); check('volume', m.state.volume === 30 && /30/.test(r.text), r);
await m.hear('turn it up'); check('louder', m.state.volume === 42); await m.hear('mute'); check('mute', m.state.muted);
r = await m.hear("how's my battery"); check('the computer\'s own numbers', r.text === 'Battery 82%, processor 14%, memory 62% in use, disk 33% full on this Mac.', r);
/* see, find */
r = await m.hear('look at my screen and tell me what this error means'); check('screen', r.images.length === 1 && r.images[0].size === 5000 && /what this error means/.test(r.then) && r.private, r);
check('the window went away and came back, the picture is gone from the disk', m.log.hidden === 1 && m.log.shown === 1 && Object.keys(m.log.files).length === 0);
m.state.files = ['/Users/nova/Documents/budget 2027.xlsx', '/Users/nova/.ssh/budget', '/Users/nova/Library/budget.db', '/Users/nova/Downloads/budget.app', '/Users/nova/Documents/passwords budget.txt'];
r = await m.hear('find the file called budget'); check('find: hidden and secret places are left out', /1\. budget 2027\.xlsx \(Documents\)/.test(r.text) && !/ssh|Library|passw/.test(r.text) && r.private, r);
r = await m.hear('open 1'); check('open a hit', m.log.opened.at(-1) === '/Users/nova/Documents/budget 2027.xlsx', r); r = await m.hear('open 2'); check('a program is not opened as a file', !r.ok && /program/.test(r.text), r);
/* write down */
r = await m.hear('note: milk & <b>eggs</b>'); check('note, as text', m.log.notes[0] === 'milk &amp; &lt;b&gt;eggs&lt;/b&gt;', m.log.notes);
r = await m.hear('remind me tomorrow at 9 to call the bank'); check('reminder', m.log.reminders[0].name === 'Call the bank' && +m.log.reminders[0].remindMeDate === +new Date(2027, 0, 2, 9) && /tomorrow at 9 AM/.test(r.text), [r, m.log.reminders]);
r = await m.hear('remind me to stretch at 5'); check('time at the end', m.log.reminders[1].name === 'Stretch' && new Date(m.log.reminders[1].remindMeDate).getHours() === 17, m.log.reminders[1]);
r = await m.hear('put dentist on my calendar tuesday at 3'); check('event', m.log.events[0].summary === 'Dentist' && +m.log.events[0].startDate === +new Date(2027, 0, 5, 15) && m.log.events[0].endDate - m.log.events[0].startDate === 3600000, [r, m.log.events]);
r = await m.hear('set a timer for 10 minutes'); check('timer', /10 minutes/.test(r.text) && m.H.later.list().length === 1, r);
/* the window behind */
{ const x = await mac({ yes: ['Yes'] }); r = await x.hear('type: see you at five'); check('type: he sees it first, then it is pasted, never sent', /see you at five/i.test(x.ui.confirms[0]) && x.log.typed[0][0] === 'Notes' && x.log.typed[0][1] === 'see you at five' && !x.log.keys.some((k) => /36/.test(k[1])), [r, x.log.typed, x.log.keys]); }
{ const x = await mac({ yes: [false] }); r = await x.hear('type: hello there'); check('no = nothing typed', !x.log.typed.length && !x.log.copied, r); }
{ const x = await mac({ yes: ['Yes'], state: { behind: 'Terminal' } }); r = await x.hear('type: ls -la'); check('never into a terminal', !x.log.typed.length && !r.ok && /Terminal/.test(r.text), r); }
/* calls: CALLS' sentences and book, this Mac as its helper */
if (CALLS) {
  const LINK = 'https://discord.com/channels/@me/123456789012345678', URL = 'discord://-/channels/@me/123456789012345678', rings = (title) => ({ discord: (g) => ({ ok: true, state: g.job === 'open' ? 'open' : g.job === 'hangup' ? 'over' : 'rings', title }) });
  { const x = await mac({ yes: [true, 'Yes'], state: rings('K1 TRX9') }); r = await x.hear('call K1 TRX9'); check('somebody new: where, one question', /\?$/.test(r.text) && r.follow.includes('Discord') && !x.log.discord.length, r);
    r = await x.hear('Discord'); check('then the link, once', /Paste the link/.test(r.text), r); r = await x.hear(LINK); const g = x.log.discord[0];
    check('saved, his yes to call, his one choice about the button, then it rings', x.ui.confirms.length === 2 && /Call/.test(x.ui.confirms[0]) && /call button/.test(x.ui.confirms[1]) && /rules/.test(x.ui.confirms[1]) && g.job === 'call' && g.url === URL && g.find === '' && g.expect.includes('K1 TRX9') && /Ringing K1 TRX9/.test(r.text), [r, x.ui.confirms, g]);
    r = await x.hear('call k one t r x nine'); check('the microphone\'s spelling finds the same person, no more questions', x.ui.confirms.length === 2 && x.log.discord[1].url === URL && /Ringing K1 TRX9/.test(r.text), [r, x.log.discord[1]]);
    r = await x.hear('hang up'); check('hang up', x.log.discord[2].job === 'hangup' && /Hung up/.test(r.text), r); await x.hear('call him back'); check('the last one again', x.log.discord[3].url === URL && x.log.discord[3].job === 'call', x.log.discord[3]);
    await x.hear('mute me'); check('his microphone in Discord, while that call is the last one', x.log.discord[4].job === 'mute', x.log.discord[4]); r = await x.hear('open K1 TRX9 on Discord'); check('only the chat', x.log.discord[5].job === 'open' && /open/.test(r.text), r); r = await x.hear('text K1 TRX9 on Discord: gg'); check('words for Discord: chat open, words on the clipboard, nothing sent', x.log.links.at(-1) === URL && x.log.copied === 'Gg' && /send/.test(r.text) && !x.log.keys.length, [r, x.log.links]); }
  { const x = await mac({ yes: [false], state: rings('Nova_7') }); await x.hear('Nova_7 is on Discord ' + LINK); r = await x.hear('call Nova_7'); check('he only wants the chat', x.log.discord.length === 1 && x.log.discord[0].job === 'open' && /Press the phone/.test(r.text), [r, x.log.discord]); await x.hear('call Nova_7'); check('and it stays so', x.log.discord[1].job === 'open' && x.ui.confirms.length === 1); }
  { let k = 0; const x = await mac({ yes: [true, false], state: { discord: () => (k++, { ok: false, why: 'who', title: 'Nova_77' }) } }); await x.hear('Nova_7 is on Discord ' + LINK); r = await x.hear('call Nova_7'); check('another chat opened: nobody is rung, he is asked', k === 1 && /Nova_77/.test(x.ui.confirms[1]) && /nobody was rung/i.test(r.text), [r, x.ui.confirms]); }
  { const x = await mac({ yes: [true], state: { discord: () => { throw new Error('execution error: Error: osascript is not allowed assistive access. (-25211)'); } } }); await x.hear('Nova_7 is on Discord ' + LINK); r = await x.hear('call Nova_7'); check('no Accessibility: one line, the way there', /Accessibility/.test(r.text) && !/Ringing/.test(r.text), r); }
  { const x = await mac({ state: { contacts: [{ name: 'Mom', phones: ['(555) 010-0199'] }, { name: 'Alex Stone', phones: ['+15550100101'] }, { name: 'Alex Hill', phones: ['+15550100102'] }] } });
    r = await x.hear('facetime mom'); check('FaceTime from Contacts, opened, the number is not in the answer', x.log.links.at(-1) === 'facetime:+15550100199' && !/555/.test(r.text) && r.private && /Mom on FaceTime.*press call/i.test(r.text), [r, x.log.links]);
    r = await x.hear('call mom'); check('the phone line', x.log.links.at(-1) === 'tel:+15550100199' && /press call/i.test(r.text), [r, x.log.links.at(-1)]);
    n = x.log.links.length; r = await x.hear('facetime alex'); check('two with that name: asked', /Alex Stone or Alex Hill/.test(r.text) && x.log.links.length === n, r); await x.hear('call Alex Hill'); check('and the one he names', x.log.links.at(-1) === 'tel:+15550100102', x.log.links.at(-1));
    r = await x.hear("text mom I'm late & sorry"); check('a text, ready and not sent', x.log.links.at(-1) === "sms:+15550100199&body=I'm%20late%20%26%20sorry" && /press send yourself/i.test(r.text), [r, x.log.links.at(-1)]); }
  { const x = await mac({ yes: ['Yes', 'Yes'], state: rings('Nova_7') }); await x.hear('Nova is on Discord ' + LINK); r = await x.hear('pause'); check('a plain job is never taken as an answer', r.text && x.state.player.state === 'paused' && !x.ui.confirms.length, r);
    if (mk) { const J = x.H.list, q = await J.run('call_person', { who: 'Nova' }, { said: 'maybe give Nova a ring', by: 'ai' }); check('a model that wants to call waits for his yes', !!q.pending && /Call Nova/.test(q.text) && !x.log.discord.length, q); r = await x.H.settle(q); check('and his yes rings', x.log.discord[0].url === URL && /Ringing/.test(r.text), [r, x.ui.confirms]); } }
  { const x = await mac({ permissions: { 'full-access': 'denied' } }); await x.hear('Nova is on Discord ' + LINK); x.H.line.book.opt('press', true); r = await x.hear('call nova'); check('not allowed to use the computer: he hears that', /told me not/.test(r.text) && !x.log.ran.length, r); }
}
/* what is missing is one line */
{ const x = await mac({ state: { trusted: false } }); r = await x.hear('play Drake'); check('no Accessibility: the search opens, one line why', /Accessibility/.test(r.text) && !x.log.keys.length, r); await x.hear('open that setting'); check('and the way there', /Privacy_Accessibility$/.test(x.log.links.at(-1))); }
{ const x = await mac({ state: { screen: false } }); r = await x.hear('take a screenshot'); check('no screen recording: no wallpaper as an answer', !r.ok && /Screen/.test(r.text) && !r.images, r); }
{ const x = await mac({ permissions: { 'full-access': 'prompt', shortcuts: 'prompt', 'menu-bar': 'prompt', notifications: 'prompt', overlay: 'prompt' } }); check('nothing is asked when the page loads', !x.log.asked.length && /On this computer/.test(x.H.note)); r = await x.hear('open spotify'); check('the first job asks, then does it', x.log.asked[0] === 'full-access' && r.ok && x.log.opened.length === 1, r); }
{ const x = await mac({ permissions: { 'full-access': 'denied' } }); r = await x.hear('volume 20'); check('a no stays a no', !r.ok && !x.log.ran.length && /told me not/.test(r.text), r); await x.H.allow(); check('the way back is the switches', x.log.asked.includes('manage')); }
/* the app itself */
m = await mac(); check('the keys, two modifiers', Object.keys(m.log.chords)[0] === 'Alt+Shift+Space' && m.H.keys === 'Option + Shift + Space', m.H.keys); let up = 0; m.H.onSummon(() => up++); await m.log.chords['Alt+Shift+Space'](); await new Promise((k) => setTimeout(k, 5)); check('they bring him up', up === 1 && m.log.shown === 1);
check('the menu bar item', m.log.tray.menu[0].label === 'Talk to JARVIS' && m.log.tray.menu.at(-1).submenu.every((x) => /^https:/.test(x.href)), m.log.tray.menu.length);
{ const x = await mac({ taken: ['Alt+Shift+Space'] }); check('keys taken by another app: the next pair', x.H.keys === 'Option + Shift + J', x.H.keys); }
{ const s = memory(); for (let i = 0; i < 6; i++) await mac({ reloads: true, storage: s }); const x = await mac({ reloads: true, storage: s }); check('no endless rebuild of the window', x.log.options.length === 0, x.log.options.length); }
{ const s = memory({ 'jarvis.hands.later.v1': JSON.stringify([{ id: 'a', at: now() - 3600000, text: 'Stretch', kind: 'reminder' }]) }), x = await mac({ storage: s }); check('what came due while he was closed is said once', x.log.notices.length === 1 && /While I was closed: Stretch/.test(x.log.notices[0]), x.log.notices); }
/* one door for the page: his computer, else the mind */
{ const asked = [], mind = { ask: async (t, x) => (asked.push([t, x]), { text: 'Claude: ' + t }) }; r = await m.H.around('open spotify', {}, mind); check('his computer first', !asked.length && r.ok && Array.isArray(r.sources), r); r = await m.H.around('what is the capital of Peru', { voice: true }, mind); check('then the mind, with all it was given', /^Claude: what is the capital/.test(r.text) && asked[0][1].voice === true);
  r = await m.H.around('look at my screen and tell me what is wrong', {}, mind); check('a look goes to the mind with the picture and is kept private', asked[1][1].images.length === 1 && /what is wrong/.test(asked[1][0]) && r.private, asked[1]); await m.H.around('what is this', { images: [1] }, mind); check('a photo he added is the mind\'s', asked.length === 3);
  const c = computer({ browser: 'available' }), H = await createHands({ desktop: c.desktop, doc: c.doc, ui: c.ui }); r = await H.around('play Drake', {}, mind); check('in a browser he is told how', /Put me on this computer/.test(r.text) && asked.length === 3, r); await H.around('hello', {}, mind); check('and the rest is the mind\'s', asked.length === 4); }
{ let got = null; globalThis.JSTATS = (s) => { got = s; }; const x = await mac({ stats: true }); for (let i = 0; i < 40 && !got; i++) await new Promise((k) => setTimeout(k, 5)); check('the SYSTEM CORE panel gets real numbers', got && got.on && got.cpu === 14 && got.ram === 62 && got.disk === 33 && got.battery === 82, got); got = null; const y = await mac({ stats: true, permissions: { 'full-access': 'prompt' } }); await new Promise((k) => setTimeout(k, 30)); check('and nothing before his Allow', !got && !y.log.ran.length && !y.log.asked.length); delete globalThis.JSTATS; }
/* everyday sentences that are not for this computer */
for (const t of ['what is the capital of Peru', 'call me boss', 'play a game with me', 'text me the plan later', 'how do I lock in a mortgage rate', 'what is a call option', 'remember that I like tea', 'note the irony', 'should I call it a day', 'next', 'what time is it', 'open question for you: is fate real', 'find me a good restaurant', 'start a business with me', 'call it a night']) { const k = m.log.ran.length, x = await m.hear(t); check('not mine: ' + t, x === null && m.log.ran.slice(k).every((p) => !/open$/.test(p.file)), x); }
check('only known programs, always with an argument list', m.log.ran.every((p) => /^\/(?:usr\/)?s?bin\/(?:osascript|open|mdfind|screencapture|pmset|top|vm_stat|df)$/.test(p.file)));
/* a browser, a phone */
{ const c = computer({ browser: 'available' }), H = await createHands({ desktop: c.desktop, doc: c.doc, ui: c.ui }); check('the install button only where it can', H.state === 'can-install' && !!H.button && await H.hear('open spotify') === null && /Put me on this computer/.test(H.missing('open spotify')), H.state); check('install', await H.install() === 'installed' && H.state === 'none'); }
{ const c = computer({ browser: 'unavailable' }), H = await createHands({ desktop: c.desktop, doc: c.doc, ui: c.ui }); check('no button on a phone', H.state === 'none' && !H.button && !H.missing('open spotify')); } check('no desktop at all', await createHands({ use: async () => null }) === null);
done('apphands mac');
