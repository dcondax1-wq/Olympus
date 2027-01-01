/* The named jobs on his own computer (APPHANDS, 2027-01-01). One list, registered in window.JHANDS (jarvis/hands.js, BRAIN): whoever calls, his own sentence is the yes.
 * A model can only name a job and fill its fields; every field is checked here and again in guard.js / steps.js; there is no field that is a command, a script or a key.
 * machine = mac.js or win.js. Nothing is sent, bought, deleted, closed or traded by any job. */
import { Say, one, body, fold, closed, closedText, grounded, verb, noTyping, appOk, url, pathOk, query, phone, mail, int } from './guard.js';
import { check, spotifySteps, pasteSteps } from './steps.js';
import { when, span, sayTime } from './when.js';
import { best, far } from './people.js';
const SITES = { youtube: 'www.youtube.com', google: 'www.google.com', gmail: 'mail.google.com', maps: 'maps.google.com', twitter: 'x.com', x: 'x.com', reddit: 'www.reddit.com', instagram: 'www.instagram.com', tiktok: 'www.tiktok.com', netflix: 'www.netflix.com', twitch: 'www.twitch.tv', amazon: 'www.amazon.com', github: 'github.com', tradingview: 'www.tradingview.com', notion: 'www.notion.so', claude: 'claude.ai', chatgpt: 'chatgpt.com', kalshi: 'kalshi.com', espn: 'www.espn.com', wikipedia: 'en.wikipedia.org', linkedin: 'www.linkedin.com', facebook: 'www.facebook.com', whatsapp: 'web.whatsapp.com', discord: 'discord.com/app', spotify: 'open.spotify.com', hulu: 'www.hulu.com', 'google drive': 'drive.google.com', 'google docs': 'docs.google.com', 'google calendar': 'calendar.google.com', outlook: 'outlook.live.com', weather: 'weather.com' };
const FIND = { youtube: 'https://www.youtube.com/results?search_query=', google: 'https://www.google.com/search?q=', amazon: 'https://www.amazon.com/s?k=', reddit: 'https://www.reddit.com/search/?q=', maps: 'https://www.google.com/maps/search/', wikipedia: 'https://en.wikipedia.org/w/index.php?search=' };
const FOLDERS = { downloads: 'Downloads', download: 'Downloads', desktop: 'Desktop', documents: 'Documents', pictures: 'Pictures', photos: 'Pictures', music: 'Music', movies: 'Movies', videos: 'Movies' };
const ALIAS = { chrome: 'Google Chrome', 'vs code': 'Visual Studio Code', vscode: 'Visual Studio Code', code: 'Visual Studio Code', word: 'Microsoft Word', excel: 'Microsoft Excel', powerpoint: 'Microsoft PowerPoint', outlook: 'Microsoft Outlook', teams: 'Microsoft Teams', edge: 'Microsoft Edge', settings: 'System Settings', 'system preferences': 'System Settings', explorer: 'File Explorer', zoom: 'zoom.us' };
const WIN = { 'system settings': 'Settings', 'zoom.us': 'Zoom', calendar: 'Calendar' };
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
/** the same job twice never sounds the same */
const turn = {}; const say = (k, ...L) => { turn[k] = ((turn[k] ?? Math.floor(Math.random() * L.length)) + 1) % L.length; return L[turn[k]]; };

export function createJobs(c) {
  const { machine: m, people, later, store } = c; let found = [], last = null;
  const act = async (L) => { const r = await m.steps(check(L, m.kind)); if (r.ok) return r; throw new Say({ accessibility: 'I need Accessibility for that: System Settings, Privacy & Security, Accessibility, turn on JARVIS (or Claude). Say "open that setting" and I take you there.', app: `${r.app} is not on this computer.`, front: 'Another window jumped in front, so I pressed nothing. Say it once more.' }[r.at] || 'That did not work on this computer.', { need: r.at }); };
  const app = async (said) => {
    let w = fold(said).replace(/^(?:the|my) | (?:app|application|program)$/g, '').trim(); w = fold(ALIAS[w] || w); if (m.kind === 'win' && WIN[w]) w = fold(WIN[w]); if (w.length < 2) return null;
    const L = await m.apps(), t = w.replace(/ /g, ''); return L.find((a) => fold(a.name) === w) || L.find((a) => fold(a.name).replace(/ /g, '') === t) || (() => { const S = L.filter((a) => fold(a.name).split(' ').includes(w) || fold(a.name).startsWith(w + ' ')); return S.length === 1 ? S[0] : null; })() || (t.length > 4 ? best(w, L).hit : null) || null;
  };
  const named = (e) => e instanceof Say;

  /* ------------------------------------------------------------ open */
  async function open({ what }, env) {
    const t = one(what, 300), f = fold(t), no = closed(t); if (no) throw new Say(no);
    const n = /^(?:number |file |the )?(?:(\d{1,2})|(first|second|third|fourth|fifth)(?: one)?|it|that(?: one| file)?)$/.exec(f);
    if (n && found.length) { const i = n[1] ? +n[1] : { first: 1, second: 2, third: 3, fourth: 4, fifth: 5 }[n[2]] || 1, p = found[i - 1]; if (!p) throw new Say(`I only have ${found.length} of them.`); return file(p); }
    const folder = FOLDERS[f.replace(/^(?:the|my) | folder$/g, '').replace(/^(?:the|my) | folder$/g, '')]; if (folder && (/folder/.test(f) || !/^(?:music|photos)$/.test(f))) { const d = m.kind === 'win' && folder === 'Movies' ? 'Videos' : folder; await m.openFolder(c.home + (m.kind === 'win' ? '\\' : '/') + d); return { text: `${d} is open.` }; }
    const site = f.replace(/^(?:the|my) /, '').replace(/ (?:web ?site|web ?page|page|dot com|com)$/, ''), web = /\b(?:website|web site|web page|webpage|dot com|in (?:the|my) browser)\b|[a-z0-9-]\.[a-z]{2,}(?:\/|$)|^https?:/i.test(t);
    if (!web) { const a = await app(t); if (a) { appOk(a.name); await m.openApp(a); return { text: say('open', `${a.name} is coming up.`, `Opening ${a.name}.`, `${a.name}, here it is.`) }; } }
    const u = SITES[site] ? url(SITES[site]) : web ? url(t.replace(/\s+dot\s+/gi, '.').replace(/\s+/g, '').replace(/^(?:the|my)/i, '')) : null;
    if (u) {
      const host = u.hostname.replace(/^www\./, ''), brand = host.split('.').slice(-2)[0], plainly = Object.values(SITES).some((s) => s.split('/')[0] === u.hostname), go = async () => { await m.link(u.href); return { text: `${host} is open in your browser.`, links: [{ href: u.href, label: host }] }; };
      /* an address he did not say himself, or one that carries a long tail (that is how things leak out): he sees the whole of it first */
      if ((grounded(env.said, brand) || grounded(env.said, host) || (plainly && grounded(env.said, site))) && (u.search + u.hash).length < 120) return go();
      const text = `Open ${host}${u.pathname.length > 1 || u.search ? ' (' + (u.pathname + u.search).slice(0, 300) + ')' : ''}?`; return { text, pending: { text, commit: go } };
    }
    throw new Say(`I do not see ${t} on this ${m.word}.`);
  }
  async function file(p) { if (!pathOk(p, c.home)) throw new Say('That file stays closed here.'); try { await c.desktop.shell.openPath(p); } catch (e) { throw new Say(/^EPERM/.test(e.message) ? 'That one is a program, not a document. Open it yourself if you trust it.' : /^ENOENT/.test(e.message) ? 'That file has moved.' : 'That file did not open.'); } return { text: `${p.split(/[\\/]/).pop()} is open.`, private: true }; }
  async function search({ where, query: q }, env) {
    const s = fold(where), base = FIND[s]; if (!base) throw new Say('I can search YouTube, Google, Amazon, Reddit, Maps and Wikipedia here.'); const t = one(q, 100); if (!t) throw new Say('For what?');
    const go = async () => { await m.link(base + encodeURIComponent(t)); return { text: `${cap(s)}, ${t}.`, links: [{ href: base + encodeURIComponent(t), label: cap(s) }] }; };
    if (grounded(env.said, t)) return go(); const text = `Search ${cap(s)} for "${t}"?`; return { text, pending: { text, commit: go } };
  }

  /* ------------------------------------------------------------ music and sound */
  async function player(want) { const w = fold(want || ''); if (/apple|^music$/.test(w)) return 'Music'; if (/spotify/.test(w)) return 'Spotify'; if (m.kind === 'win') return 'Spotify'; const L = (await m.running()).apps; if (L.includes('Spotify')) return 'Spotify'; if (L.includes('Music')) return 'Music'; return (await m.apps()).some((a) => a.name === 'Spotify') ? 'Spotify' : 'Music'; }
  const song = (r) => (r.track ? `${r.track}${r.artist ? ' by ' + r.artist : ''}` : '');
  async function music({ do: d0, what, app: a0 }) {
    const d = { stop: 'pause', resume: 'play', skip: 'next', back: 'previous', last: 'previous' }[fold(d0)] || fold(d0), q = one(what, 80).replace(/\s+(?:on|in|with) (?:spotify|apple music)$/i, ''), P = await player(a0 || what); if (closed(q)) throw new Say(closed(q));
    if (q && /^(?:play|search)$/.test(d)) {
      if (P === 'Music') { const r = await m.library(q); if (r.found) return { text: `${song(r)}, from your library.` }; await m.link('https://music.apple.com/us/search?term=' + encodeURIComponent(q)); return { text: `${q} is not in your library. I opened it in Apple Music: pick the one you want.` }; }
      const was = await m.player('Spotify', 'now').catch(() => ({})); let why = '';
      try { await act(spotifySteps(q)); const r = await m.player('Spotify', 'now'); if (r.state === 'playing' && r.track && (song(r) !== song(was) || was.state !== 'playing' || grounded(song(r), q))) return { text: say('play', `${song(r)}.`, `Playing ${song(r)}.`) }; } catch (e) { if (!named(e) || e.need === 'app') throw e; why = e.need === 'accessibility' ? ' With Accessibility on I could press play myself.' : ''; }
      await m.link('spotify:search:' + encodeURIComponent(q)); return { text: `${cap(q)} is up in Spotify, one tap on play.${why}` };
    }
    if (!/^(?:play|pause|next|previous|now|toggle)$/.test(d)) throw new Say('I can play, pause, skip and go back.');
    const r = await m.player(P, d); if (!r.on) return { text: d === 'now' ? 'Nothing is playing.' : `${P} is not open.` };
    if (d === 'pause') return { text: say('pause', 'Paused.', 'Quiet.', 'Stopped there.') }; if (d === 'now' && r.state !== 'playing') return { text: song(r) ? `Paused on ${song(r)}.` : 'Nothing is playing.' };
    return { text: song(r) ? `${song(r)}.` : d === 'next' ? 'Next one.' : d === 'previous' ? 'One back.' : 'Playing.' };
  }
  async function volume({ level }) {
    const t = fold(level); let v; if (/^(?:mute|silence|off)$/.test(t)) v = 'mute'; else if (/^(?:unmute|on)$/.test(t)) v = 'unmute'; else if (/^(?:up|louder|down|quieter|softer|lower)$/.test(t)) v = /up|louder/.test(t) ? 'up' : 'down'; else v = int(/max|full/.test(t) ? 100 : /half/.test(t) ? 50 : String(level).replace(/[^\d.]/g, ''), 0, 100, 'How loud, 0 to 100?');
    if ((v === 'up' || v === 'down') && m.kind === 'mac') v = Math.max(0, Math.min(100, (await m.volume('now')) + (v === 'up' ? 12 : -12))); const n = await m.volume(v);
    return { text: v === 'mute' ? 'Muted.' : v === 'unmute' ? 'Sound is back.' : Number.isFinite(n) ? `Volume ${n}.` : v === 'up' ? 'Louder.' : 'Softer.' };
  }

  /* ------------------------------------------------------------ see and find */
  async function shot({ question }) {
    const f = `${(await c.desktop.os.tmpdir()).replace(/[\\/]$/, '')}${m.kind === 'win' ? '\\' : '/'}jarvis-look-${Date.now()}.jpg`; await c.hide();
    try {
      await new Promise((ok) => setTimeout(ok, c.pause ?? 450)); await m.shot(f); const b = await c.desktop.fs.readFile(f); if (!b || b.length < 800) throw new Say('The picture came out empty.');
      return { text: 'I have your screen.', images: [new Blob([b], { type: 'image/jpeg' })], then: one(question, 400) || 'What is on my screen? Tell me what matters.', private: true };
    } finally { await c.desktop.fs.rm(f, { force: true }).catch(() => {}); await c.show(); }
  }
  async function find({ name }) {
    const q = query(name), L = (await m.find(q)).filter((p) => pathOk(p, c.home)); found = [...new Set(L)].slice(0, 8); if (!found.length) return { text: `No file called ${q} on this ${m.word}.`, private: true };
    const I = found.map((p) => { const x = p.split(/[\\/]/); return [x.pop(), x.pop() || '']; }); return { text: (found.length === 1 ? `One: ${I[0][0]}, in ${I[0][1]}. Say "open it".` : I.map(([n, d], i) => `${i + 1}. ${n} (${d})`).join('\n') + '\nSay "open 1".'), say: found.length === 1 ? `One: ${I[0][0]}. Shall I open it?` : `${found.length} of them. Which number?`, private: true };
  }
  const running = async () => { const L = (await m.running()).apps.filter((a) => a && !/^(?:Claude|JARVIS.*)$/i.test(a)); return { text: L.length ? `Open now: ${L.slice(0, 14).join(', ')}.` : 'Nothing else is open.' }; };

  /* ------------------------------------------------------------ write things down */
  async function note({ text }) { const t = body(text); if (!t) throw new Say('What shall I write down?'); const where = await m.note(t); return { text: `Noted, in ${where}: ${t.length > 120 ? t.slice(0, 117) + '...' : t}`, say: say('note', 'Noted.', 'Written down.', 'It is in your notes.') }; }
  const at = (text, w, now) => { const a = when(w || text, now); return { at: a.at, rest: w ? one(text, 200) : a.rest, clock: a.clock }; };
  async function remind({ text, when: w }) {
    const now = c.now(), r = at(text, w, now), t = cap(one(r.rest, 200).replace(/^(?:to|that|about)\s+/i, '')); if (!t) throw new Say('Of what?'); if (w && !r.at) throw new Say('When exactly?'); const ms = r.at && r.at <= now ? 0 : r.at;
    if (m.remind) { const where = await m.remind(t, ms); return { text: ms ? `${t}, ${sayTime(ms, now)}. It is in ${where}, so your iPhone has it too if Reminders is in iCloud.` : `${t}. It is in ${where}.`, say: ms ? `I will remind you ${sayTime(ms, now)}.` : 'On your list.' }; }
    if (!ms) throw new Say('When shall I remind you?'); later.add(t, ms, 'reminder'); return { text: `${t}, ${sayTime(ms, now)}. I keep that one here, so leave me running on the PC.`, say: `I will remind you ${sayTime(ms, now)}.` };
  }
  async function event({ title, when: w, minutes }) {
    const now = c.now(), r = at(title, w, now), t = cap(one(r.rest, 160)); if (!t) throw new Say('What is it called?'); if (!r.at) throw new Say('When is it?'); const end = r.at + int(minutes || 60, 5, 1440) * 60000;
    if (m.event) { const where = await m.event(t, r.at, end); return { text: `${t}, ${sayTime(r.at, now)}. It is in ${where}.` }; }
    const z = (x) => new Date(x).toISOString().replace(/[-:]|\.\d+/g, ''), e = (s) => s.replace(/([\\,;])/g, '\\$1'), f = `${(await c.desktop.os.tmpdir()).replace(/[\\/]$/, '')}\\jarvis-event.ics`;
    await c.desktop.fs.writeFile(f, ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//JARVIS//EN', 'BEGIN:VEVENT', `UID:${r.at}-${now}@jarvis`, `DTSTAMP:${z(now)}`, `DTSTART:${z(r.at)}`, `DTEND:${z(end)}`, `SUMMARY:${e(t)}`, 'END:VEVENT', 'END:VCALENDAR', ''].join('\r\n'), 'utf8');
    await c.desktop.shell.openPath(f); return { text: `${t}, ${sayTime(r.at, now)}. Your calendar has it open: press save.` };
  }
  function timer({ minutes, label }) { const ms = Math.round(Number(minutes) * 60000); if (!(ms >= 1000 && ms <= 86400000)) throw new Say('How long?'); later.add(one(label, 80) || 'Your timer', c.now() + ms, 'timer'); const w = ms < 60000 ? `${Math.round(ms / 1000)} seconds` : ms % 3600000 === 0 ? `${ms / 3600000} hour${ms > 3600000 ? 's' : ''}` : `${Math.round(ms / 6000) / 10} minute${ms === 60000 ? '' : 's'}`; return { text: `${cap(w)}, from now.` }; }
  const timers = () => { const L = later.list(); return { text: L.length ? L.slice(0, 8).map((r) => `- ${r.text}, ${sayTime(r.at, c.now())}`).join('\n') : 'No timer and no reminder is running here.', private: true }; };
  const cancel = ({ which }) => { const n = later.drop(/reminder/.test(fold(which)) ? 'reminder' : /all|every/.test(fold(which)) ? '' : 'timer'); return { text: n ? (n === 1 ? 'Off.' : `${n} of them are off.`) : 'There was none running.' }; };

  /* ------------------------------------------------------------ the window behind him */
  async function copy({ text }) { const t = body(text, 20000); if (!t) throw new Say('Copy what?'); await m.copy(t); return { text: 'On your clipboard.' }; }
  async function type({ text }) {
    const t = body(text, 4000); if (!t) throw new Say('Type what?'); const no = closedText(t); if (no) throw new Say(no); await m.copy(t); await c.hide(); await new Promise((ok) => setTimeout(ok, c.pause ?? 700));
    const f = one((await m.running()).front, 80);
    try { if (!f || /^(?:Claude|JARVIS.*|electron)$/i.test(f)) throw new Say('No other window is behind me. It is on your clipboard: paste it where you want it.'); if (noTyping(f)) throw new Say(`I do not put text into ${f}. It is on your clipboard.`); await act(pasteSteps(f)); } catch (e) { await c.show(); throw e; }
    return { text: `It is in ${f}. Nothing was sent.` };
  }
  async function lock() { const sure = await m.lock(); return { text: sure ? 'Locked.' : 'Screen is off. It asks for your password if your Mac is set to do that.' }; }

  /* ------------------------------------------------------------ people */
  const fill = (k, o) => String(((c.steps || {}).says || {})[k] || k).replace(/\{(\w+)\}/g, (x, w) => o[w] ?? '');
  /** CALLS' rule: the first time he chooses, press it for me or only open the chat */
  async function discord(who, job, more = {}) {
    const CALLS = c.steps; if (!CALLS || !CALLS.says) throw new Say('The Discord steps are not in this copy.');
    const S = CALLS.discord, p = more.person || people.find(who).hit || null, name = p ? p.name : who, rings = /^(?:call|video)$/.test(job), mode = store.get('discord');
    if (rings && !mode && !more.sure) { const text = `Shall I press the call button in Discord for you, now and from now on? It is one press for one call you ask for. Discord does not like automation, so it is your choice. Yes: I ring ${name}. No: I only open the chat.`; return { text, say: `Shall I press call in Discord for you, from now on?`, pending: { text, commit: () => { store.set('discord', 'press'); return discord(who, job, { ...more, sure: true }); }, cancel: () => { store.set('discord', 'open'); return discord(who, 'open', more).catch(() => null); } } }; }
    const real = rings && mode === 'open' && !more.sure ? 'open' : job, find = (p && p.discord) || name, clean = one(find, 40).replace(/[^\w.# -]+/g, '').trim(), id = p && p.chat;
    if (!id && clean.length < 2) throw new Say(`I need the link of your Discord chat with ${name} once. Copy it in the browser and say "${name} is on Discord" with the link.`);
    const expect = [...new Set([p && p.title, p && p.discord, name, ...((p && p.also) || [])].filter(Boolean))], r = await m.discord(S, { job: real, url: id ? 'discord://-/channels/@me/' + id : '', find: id ? '' : clean, expect, ...(more.anyway && id ? { anyway: true } : {}) });
    if (r.ok) { if (/^(?:call|video|open)$/.test(real)) { last = { name, how: 'discord' }; store.set('last', last); } if (real !== 'open' && r.title) { const q = people.set(name, { title: one(r.title, 60) }); if (p && who) people.also(q, who); } const key = r.state === 'rings' ? 'rings' : r.state === 'open' ? 'open' : r.state === 'over' ? 'over' : 'pressed'; return { ok: true, text: fill(key, { name, title: r.title }) + (rings && real === 'open' ? ' Press the phone button there.' : '') }; }
    if (r.why === 'who') {
      const title = one(r.title, 60); if (!title) throw new Say(fill('who_blank', { name }));
      const text = `Discord shows ${title}, and you said ${name}. I rang nobody. Is ${title} the right one?`; return { text, pending: { text, commit: () => { const q = people.set(name, { title, ...(id ? {} : /^[\w.# -]{2,40}$/.test(title) ? { discord: title } : {}) }); return discord(name, job, { ...more, person: q, sure: true }); } } };
    }
    throw new Say(fill(r.why || 'failed', { name, title: r.title }), { need: r.why === 'permission' ? 'accessibility' : '' });
  }
  /** his own book first, then the Mac's Contacts. Two that are close = he is asked */
  async function reach(who, kind) {
    const t = one(who, 60), num = phone(t) || mail(t); if (num) return { name: t, to: num }; const r = people.find(t); if (r.hit && (r.hit.phone || r.hit.mail)) return { name: r.hit.name, to: r.hit.phone || r.hit.mail };
    const L = (await m.contacts(t)).map((p) => ({ name: one(p.name, 60), phone: (p.phones || []).map(phone).find(Boolean), mail: (p.mails || []).map(mail).find(Boolean) })).filter((p) => p.phone || (kind === 'facetime' && p.mail));
    const same = L.filter((p) => far(t, p.name) <= 0.05); if (L.length > 1 && same.length !== 1) throw new Say(`Which one: ${L.slice(0, 2).map((p) => p.name).join(' or ')}?`); const p = same[0] || L[0];
    if (!p) throw new Say(`I have no number for ${t}. Say "${t}'s number is ..." once and I keep it on this ${m.word}.`); return { name: p.name, to: p.phone || p.mail };
  }
  async function call({ who, how }, env) {
    let w = one(who, 60).replace(/^(?:my friend|up) /i, ''), h = fold(how || ''); if (/^(?:him|her|them|back|again|last|the last one)$/i.test(w)) { const l = last || store.get('last'); if (!l) throw new Say('Who?'); w = l.name; h = h || l.how; }
    const video = /video/.test(h) || verb(env.said, /\bvideo\b/), ft = /face ?time/.test(h), p = people.find(w);
    if (p.two) throw new Say(`Which one: ${p.two.map((x) => x.name).join(' or ')}?`);
    if (!ft && (/discord/.test(h) || (!/phone|cell|number/.test(h) && ((p.hit && (p.hit.chat || p.hit.discord || p.hit.title)) || !(p.hit && p.hit.phone) && (/[\d_]/.test(w) || m.kind === 'win'))))) return discord(w, video ? 'video' : 'call');
    if (ft || video || /phone|cell/.test(h) || (p.hit && p.hit.phone) || phone(w)) { const r = await reach(w, ft || video ? 'facetime' : 'phone'); last = { name: r.name, how: ft || video ? 'facetime' : 'phone' }; store.set('last', last); if (ft || video) { await m.facetime(r.to, video || !/audio/.test(h)); return { text: `FaceTime has ${r.name}. If it asks, press call.`, private: true }; } await m.tel(r.to); return { text: `Your phone line has ${r.name}. Press call when it asks.`, private: true }; }
    try { const r = await reach(w, 'phone'); await m.tel(r.to); last = { name: r.name, how: 'phone' }; store.set('last', last); return { text: `Your phone line has ${r.name}. Press call when it asks.`, private: true }; } catch (e) { if (!named(e) || /^Which one/.test(e.say)) throw e; return discord(w, 'call'); }
  }
  async function message({ who, text, how }) {
    const t = body(text, 2000), h = fold(how || ''), p = people.find(who); if (p.two) throw new Say(`Which one: ${p.two.map((x) => x.name).join(' or ')}?`);
    if (/discord/.test(h) || (p.hit && !p.hit.phone && (p.hit.chat || p.hit.discord))) { const r = await discord(who, 'open'); if (r.pending) return r; if (t) await m.copy(t); return { text: t ? `${r.text} Your words are on the clipboard: paste and send.` : r.text, private: true }; }
    const r = await reach(who, 'phone'); await m.message(r.to, t); return { text: t ? `Ready in Messages for ${r.name}. You press send.` : `Messages is open on ${r.name}.`, private: true };
  }
  const line = ({ what }) => { const f = fold(what), job = /answer|pick|accept/.test(f) ? 'answer' : /decline|reject|ignore/.test(f) ? 'decline' : /deaf/.test(f) ? 'deafen' : /mute/.test(f) ? 'mute' : 'hangup'; return discord('them', job).then((r) => (job === 'hangup' ? r : { ...r, text: { answer: 'Answered.', decline: 'Declined.', mute: 'Your microphone in Discord is switched.', deafen: 'Discord sound is switched.' }[job] })); };
  /** "Nova is on Discord https://discord.com/channels/@me/..." : only from his own sentence */
  function person({ who, where }, env) {
    const w = one(who, 60), t = String(where || ''), id = c.chatId(t) || c.chatId(env.said), num = phone((/\+?[\d(][\d\s().-]{6,}\d/.exec(t) || [''])[0]), ml = mail(t.trim()); const more = id ? { chat: id, discord: undefined, title: '' } : num ? { phone: num } : ml ? { mail: ml } : /discord/i.test(t) ? { discord: one(t.replace(/^.*discord(?: as| under| name(?: is)?|:)?\s*/i, ''), 40).replace(/[^\w.# -]+/g, '') || w } : null;
    if (!w || !more) throw new Say('Say it like this: "Nova is on Discord as nova_7", or "Nova\'s number is ...".'); const p = people.set(w, more); return { text: `${p.name}: ${id ? 'your Discord chat' : num ? 'that number' : ml ? 'that address' : 'Discord, ' + more.discord}. I keep it on this ${m.word} only.`, private: true };
  }
  async function pane({ which }) { const w = /screen/.test(fold(which)) ? 'screen' : /auto/.test(fold(which)) ? 'automation' : 'accessibility'; await m.pane(w); return { text: m.kind === 'win' ? 'Settings is open.' : 'That page is open. Switch on JARVIS (or Claude), then say it again.' }; }
  const discordMode = ({ mode }) => { const o = /only|open|not|stop|don/.test(fold(mode)); store.set('discord', o ? 'open' : 'press'); return { text: o ? 'In Discord I only open the chat from now on.' : 'In Discord I press call for you from now on.' }; };

  const J = (name, does, args, run, more) => ({ name, does, args, run, ask: 'never', team: 'apphands', ms: 90000, step: 'On your ' + m.word, ...more }), C = m.word;
  /** does this word open something here? For his bare "open X": what this computer does not know belongs to somebody else */
  const OWN = /^(?:the |my )?(?:home|news|today|personal|data|trading|money|accounts?|planner|agency|jarvis|brief|research|videos?)(?: page| room| hub| dashboard)?$/;
  async function knows(what) { const t = one(what, 200), f = fold(t); if (OWN.test(f) && !/\bapp\b/.test(f)) return false; if (closed(t)) return true; if (found.length && /^(?:number |file |the )?(?:\d{1,2}|first|second|third|fourth|fifth|it|that)\b/.test(f)) return true; if (FOLDERS[f.replace(/^(?:the|my) | folder$/g, '')] || SITES[f.replace(/^(?:the|my) | (?:website|page)$/g, '')] || /^(?:https?:\/\/)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|org|net|io|ai|co|tv|gov|edu|app|dev|gg|me|news)(?:\/\S*)?$/i.test(t)) return true; try { return !!(await app(t)); } catch (e) { return false; } }
  const list = [
    J('computer_open', `Opens an app, a folder, a web page or a file from the last search on his ${C}.`, { what: 'the app, folder, page or file number, as he said it' }, open, { hear: /\b(?:open|launch|start|pull up|bring up|go to|show me)\b/i, check: ['what'], step: 'Opening', will: (a) => `Open ${a.what} on your ${C}` }),
    J('computer_search', `Opens a search page in his browser on his ${C}: youtube, google, amazon, reddit, maps, wikipedia. Only when he wants the page itself.`, { where: 'youtube, google, amazon, reddit, maps or wikipedia', query: 'what to look for' }, search, { hear: /\b(?:search|look up|find)\b.{0,60}\b(?:on|in) (?:youtube|google|amazon|reddit|maps|wikipedia)\b|\b(?:youtube|google|amazon|reddit)\b.{0,10}\b(?:search|for)\b/i, check: ['where'], step: 'Opening' }),
    J('computer_music', `Music on his ${C}: play a song or an artist, pause, next, previous, what is playing.`, { do: 'play, pause, next, previous or now', what: 'optional: the song, artist or playlist', app: 'optional: spotify or apple music' }, music, { hear: /\b(?:play|pause|resume|skip|next (?:song|track|one)|previous|music|song|track|spotify|what(?:'?s| is) playing)\b/i, check: ['what'], step: 'Music', will: (a) => (a.what ? `Play ${a.what}` : `Music: ${a.do}`) }),
    J('computer_volume', `Sets the sound of his ${C}.`, { level: '0 to 100, up, down, mute or unmute' }, volume, { hear: /\b(?:volume|louder|quieter|softer|mute|unmute|turn (?:it|that|the (?:sound|music)) (?:up|down|off))\b/i, check: [], step: 'Sound' }),
    J('computer_look', `Takes a picture of his screen and looks at it, when he asks about what is on it.`, { question: 'optional: what he wants to know about it' }, shot, { hear: /\b(?:screen ?shot|(?:on|at|see|look at) (?:my|the|this) screen|what am i looking at)\b/i, check: [], step: 'Looking', private: true, will: () => 'Look at your screen' }),
    J('computer_find', `Finds files by name on his ${C}.`, { name: 'words of the file name' }, find, { hear: /\b(?:find|where(?:'?s| is)|look for|search for)\b.{0,40}\b(?:file|folder|document|pdf|picture|photo|video|spreadsheet|screenshot|download)s?\b/i, reads: true, private: true, step: 'Searching' }),
    J('computer_apps', `Says which apps are open on his ${C}.`, {}, running, { hear: /\bwhat(?:'?s| is| apps are| programs are) (?:open|running)\b/i, reads: true, step: 'Looking' }),
    J('computer_note', `Writes a note on his ${C}.`, { text: 'the note' }, note, { hear: /\b(?:note|write (?:this |that |it )?down|jot)\b/i, step: 'Writing' }),
    J('computer_remind', `Makes a reminder on his ${C}.`, { text: 'of what', when: 'optional: when, in his words or as 2027-01-31T09:00' }, remind, { hear: /\bremind(?:er|ers)?\b/i, check: [], step: 'Reminder' }),
    J('computer_event', `Puts an event into the calendar of his ${C}.`, { title: 'what it is', when: 'when, in his words or as 2027-01-31T15:00', minutes: 'optional: number: how long in minutes' }, event, { hear: /\b(?:calendar|event|appointment|schedule|meeting)\b/i, check: [], step: 'Calendar' }),
    J('computer_timer', `Starts a timer.`, { minutes: 'number: how many minutes', label: 'optional: what for' }, timer, { hear: /\btimer\b/i, check: [], step: 'Timer' }),
    J('computer_timers', `Says which timers and reminders JARVIS keeps himself.`, {}, timers, { hear: /\b(?:timers|what reminders|how (?:long|much time) (?:is )?left)\b/i, reads: true, private: true }),
    J('computer_timer_off', `Stops a timer.`, { which: 'optional: timer, reminder or all' }, cancel, { hear: /\b(?:stop|cancel|turn off|kill) (?:the |my |all )?(?:timers?|reminders?)\b/i, check: [] }),
    J('computer_copy', `Puts a text on his clipboard.`, { text: 'the text' }, copy, { hear: /\b(?:copy|clipboard)\b/i }),
    J('computer_type', `Puts a text into the window behind JARVIS, as if he pasted it. Never sends it.`, { text: 'the exact text' }, type, { ask: 'first', hear: /\b(?:type|paste|dictate|put (?:this|that|it) in(?:to)?)\b/i, will: (a) => `Paste this into the window behind me: "${a.text}"`, step: 'Typing' }),
    J('computer_lock', `Locks his ${C}.`, {}, lock, { hear: /\block\b.{0,20}\b(?:mac|macbook|pc|computer|laptop|screen|it)\b/i }),
    J('computer_call', `Calls a person from his ${C}: Discord, FaceTime or phone.`, { who: 'the person, as he said it', how: 'optional: discord, facetime, video or phone' }, call, { hear: /\b(?:call|ring|dial|face ?time|phone)\b/i, check: ['who'], step: 'Calling', ms: 120000, will: (a) => `Call ${a.who}${a.how ? ' on ' + a.how : ''}` }),
    J('computer_message', `Opens a message to a person, written and ready. He sends it.`, { who: 'the person', text: 'optional: the words', how: 'optional: messages or discord' }, message, { hear: /\b(?:text|message|imessage|dm)\b/i, check: ['who'], step: 'Writing', will: (a) => `Open a message to ${a.who}` }),
    J('computer_call_line', `The Discord call that is on: hang up, answer, decline, mute, deafen.`, { what: 'hang up, answer, decline, mute or deafen' }, line, { hear: /\b(?:hang up|end (?:the |this )?call|answer|pick up|decline|deafen|mute (?:me|my mic|myself))\b/i, check: [] }),
    J('computer_person', `Remembers how to reach a person: a Discord name or chat link, a number.`, { who: 'the person', where: 'Discord name or link, or the number, as he said it' }, person, { hear: /\bis on discord\b|(?:'s|s) (?:number|discord|phone)\b/i, check: ['who', 'where'], private: true }),
    J('computer_allow', `Opens the page of the system settings where he switches on what JARVIS needs.`, { which: 'optional: accessibility, screen or automation' }, pane, { hear: /\b(?:open (?:that|the) setting|accessibility|screen recording)\b/i, check: [], ready: () => true }),
    J('computer_discord_mode', `Whether JARVIS presses the call button in Discord or only opens the chat.`, { mode: 'press or only open' }, discordMode, { ask: 'first', hear: /\b(?:press|only open)\b.{0,40}\bdiscord\b|\bdiscord\b.{0,40}\b(?:press|only open)\b/i, will: (a) => (/only|open/.test(a.mode) ? 'In Discord: only open the chat' : 'In Discord: press call for you') }),
  ].map((j) => ({ ...j, run: async (a, env) => {
    const e = { said: '', ...env };
    try { await c.ready(e); if (e.signal && e.signal.aborted) return { ok: false, text: 'Stopped.' }; const r = await j.run(a, e); return deep(r); } catch (x) { return fail(x); }
  } }));
  const deep = (r) => (r && r.pending ? { ...r, pending: { ...r.pending, commit: wrap(r.pending.commit) } } : r);
  function fail(x) { return { ok: false, text: named(x) ? x.say : 'That did not work on this computer.', need: x && x.need, ...(named(x) ? {} : { note: String((x && x.message) || x).slice(0, 160) }) }; }
  function wrap(f) { return async () => { try { return deep(await f()); } catch (x) { return fail(x); } }; }
  return { list, knows };
}

/* ------------------------------------------------------------ his own exact words -> the job, without any AI */
const W = '(?:mac|macbook|pc|computer|laptop)';
export const strip = (t) => one(t, 600).replace(/^(?:(?:hey|ok|okay|yo|alright|so|well|please|jarvis|sir|buddy)\b[,.! ]*)+/i, '').replace(/^(?:can|could|would|will) you (?:please |just )?|^(?:i want you to|i need you to|i(?:'d| would) like you to|go ahead and|just|please) /i, '').replace(/[ ,]*(?:for me|please|right now|real quick|jarvis|sir|thanks|thank you|on (?:my|the) (?:mac|macbook|pc|computer|laptop))[.! ]*$/i, '').replace(/[.! ]+$/, '').trim();
export function read(text) {
  const t = strip(strip(text)), s = t.toLowerCase(); let m; const j = (name, args) => ({ name, args: args || {} }); if (!t || t.length > 400) return null;
  if (/^(?:take (?:a )?|grab (?:a )?)?screen ?shot(?: (?:this|that|it))?$/.test(s)) return j('computer_look', {});
  if ((m = /^(?:take a screenshot and|(?:take a )?look at (?:my|the|this) screen(?: and|,)?)\s*(.*)$/i.exec(t))) return j('computer_look', { question: m[1] });
  if (/^(?:what(?:'?s| is) (?:this |that )?on my screen|what am i looking at|can you see my screen)\??$/.test(s)) return j('computer_look', { question: 'What is on my screen?' });
  if ((m = /^(?:turn |set )?(?:the |my )?volume (?:to |at )?(\d{1,3})(?: ?%| percent)?$/.exec(s))) return j('computer_volume', { level: m[1] });
  if ((m = /^(?:turn |crank )?(?:it|that|the (?:volume|sound|music)|volume) (up|down)(?: a (?:bit|little))?$/.exec(s)) || (m = /^turn (up|down) (?:the )?(?:volume|sound|music)$/.exec(s)) || (m = /^(louder|quieter|softer|mute|unmute)$/.exec(s)) || (m = /^(mute|unmute) (?:the )?(?:sound|volume|computer|mac|pc|it)$/.exec(s))) return j('computer_volume', { level: m[1] });
  if (/^(?:pause|stop)(?: (?:the )?(?:music|song|spotify|it|playing))?$/.test(s) && s !== 'stop' && s !== 'stop it') return j('computer_music', { do: 'pause' });
  if (/^(?:resume|play|unpause|continue)(?: (?:the )?(?:music|song|spotify|playing|playback))?$/.test(s) && s !== 'continue') return j('computer_music', { do: 'play' });
  if (/^(?:next|skip)(?: (?:the |this )?(?:song|track|one))?$/.test(s) && s !== 'next') return j('computer_music', { do: 'next' });
  if (/^(?:(?:go )?back a song|previous (?:song|track)|last song|play the (?:last|previous) (?:song|one))$/.test(s)) return j('computer_music', { do: 'previous' });
  if (/^(?:what(?:'?s| is) (?:this song|playing)|what song is this|who sings this)\??$/.test(s)) return j('computer_music', { do: 'now' });
  if ((m = /^(?:play|put on|throw on)(?: me)?(?: some)? (.{2,80})$/i.exec(t)) && !/\b(?:game|video|movie|film|chess|trivia|youtube|netflix|a song for|it again)\b/i.test(m[1])) { const a = / (?:on|in|with) (spotify|apple music)$/i.exec(m[1]); return j('computer_music', { do: 'play', what: a ? m[1].slice(0, a.index) : m[1], ...(a ? { app: a[1] } : {}) }); }
  if (new RegExp(`^lock (?:(?:my|the|this) )?(?:${W}|screen)$`).test(s)) return j('computer_lock');
  if (/^what(?:'?s| is| apps are| programs are) (?:open|running)(?: (?:right )?now)?\??$/.test(s)) return j('computer_apps');
  if ((m = /^(?:(?:make|take|add|create|write|new)\s+(?:me )?(?:an? )?(?:quick |new )?note(?: that| saying| to self)?[:, ]+|(?:quick )?note(?: to self|(?: that)?[:,]| that)[:, ]*)(.{2,})$/i.exec(t)) || (m = /^(?:write|note|jot) (?:this |that )?down[:, ]+(.{2,})$/i.exec(t))) return j('computer_note', { text: m[1] });
  if ((m = /^(?:set (?:me )?a |make a |new )?reminder[:, ]+(?:to |for )?(.{3,})$/i.exec(t)) || (m = /^remind me (.{3,})$/i.exec(t))) return j('computer_remind', { text: m[1].replace(/^(?:to|that|about) /i, '') });
  if (/\btimer\b/.test(s) && /^(?:set|start|make|give me|timer|put|an?|\d)/.test(s)) { const ms = span(s); if (ms) { const l = /\bfor (?:the |my )?((?!\d|an? |half|one|two|three|four|five|six|seven|eight|nine|ten)[a-z ]{3,40})$/.exec(s); return j('computer_timer', { minutes: ms / 60000, ...(l ? { label: l[1] } : {}) }); } }
  if ((m = /^(?:stop|cancel|turn off|kill) (?:the |my )?(all )?(timers?|reminders?)$/.exec(s))) return j('computer_timer_off', { which: (m[1] || '') + m[2] });
  if ((m = /^(?:put|add|schedule|book)\s+(.{3,160})$/i.exec(t)) && (/\b(?:calendar|schedule)\b/i.test(s) || /^schedule/.test(s))) { const x = when(m[1].replace(/\b(?:to|on|in|into) (?:my |the )?(?:calendar|schedule)\b/i, ' ')); if (x.at) { const ti = x.rest.replace(/^(?:an? )?(?:event|appointment|meeting)(?: called| named)? (?=\S)/i, (y) => (/called|named/i.test(y) ? '' : y)); return j('computer_event', { title: ti.replace(/^an? /i, ''), when: iso(x.at) }); } }
  if ((m = /^(?:find|where(?:'?s| is)|look for|search for)(?: me)? (?:my |the |a |that )?(?:file|document|pdf|folder|spreadsheet|picture|photo|video)s?(?: (?:called|named|with|about))? (.{2,80}?)\??$/i.exec(t)) || (m = /^(?:find|where(?:'?s| is)) (?:my |the )?(.{1,70}\.[a-z0-9]{2,5})\??$/i.exec(t)) || (m = /^(?:find|where(?:'?s| is)) (?:my |the )?(.{2,60}?) (?:file|document|pdf|spreadsheet)\??$/i.exec(t))) return j('computer_find', { name: m[1] });
  if (/^(?:hang up|end (?:the |this )?call|hang up (?:the|this) call|(?:answer|pick up|decline)(?: (?:it|the call|discord))?|mute (?:me|myself|my mic)|deafen(?: me)?)$/.test(s)) return j('computer_call_line', { what: s });
  if ((m = /^(.{2,40}?)(?:'s|s)? (?:is on|discord is|is) discord(?: as| under|:)?\s*(.*)$/i.exec(t)) && !/^(?:what|who|where|how|why)\b/i.test(m[1])) return j('computer_person', { who: m[1], where: 'discord ' + m[2] });
  if ((m = /^(.{2,40}?)['’]s (?:phone |cell )?number is (.{7,24})$/i.exec(t))) return j('computer_person', { who: m[1], where: m[2] });
  if ((m = /^(?:face ?time)(?: (audio|video))? (.{2,50})$/i.exec(t))) return j('computer_call', { who: m[2], how: 'facetime ' + (m[1] || '') });
  if (/^(?:call|ring) (?:(?:him|her|them|the last one)(?: back| again)?|back|again)$/.test(s)) return j('computer_call', { who: 'the last one' });
  if ((m = /^(video )?(?:call|ring|dial|phone)(?: up)? (.{2,50}?)(?: (?:on|over|with|via|through) (discord|face ?time|(?:the |my )?(?:phone|cell)))?$/i.exec(t)) && !/^(?:me|it|the (?:option|bank on)|a\b|you|your|this|that|my)\b/i.test(m[2]) && !/\b(?:later|tomorrow|options?|at \d)\b/i.test(m[2])) return j('computer_call', { who: m[2].replace(/['’]s (?:cell|phone|number)$/i, ''), how: [m[1] ? 'video' : '', m[3] || ''].join(' ').trim() });
  if ((m = /^(?:text|message|imessage|dm) (?:my )?(.{2,1600})$/i.exec(t))) {
    /* the name is one word, or two when both are written as a name ("Alex Stone", "D1 FPC3"); what follows are his words */
    const a = /^([\w.'-]+)(?: (?!I\b|I['’])([A-Z0-9][\w.'-]*))?(?: (?:on|in) (discord))?(?:,| that| saying|:)?(?: +([\s\S]{1,1500}))?$/.exec(m[1]), b = /^([\w.'-]+)(?: (?:on|in) (discord))?(?:,| that| saying|:)?(?: +([\s\S]{1,1500}))?$/i.exec(m[1]), two = a && a[2] && /[A-Z0-9]/.test(a[1]) && !/^(?:mom|dad|mum|ma|pa|bro|sis)$/i.test(a[1]), x = two ? [a[1] + ' ' + a[2], a[3], a[4]] : b ? [b[1], b[2], b[3]] : null;
    if (x && x[2] && !/^(?:me|it|this|that|us|you|back|from|messages?|the|a|an|him|her|them)$/i.test(x[0].split(' ')[0])) return j('computer_message', { who: x[0], text: cap(x[2].trim()), ...(x[1] ? { how: 'discord' } : {}) });
  }
  if ((m = /^(?:search|look up) (?:(youtube|google|amazon|reddit|maps|wikipedia) for (.{2,100})|(.{2,100}) on (youtube|google|amazon|reddit|maps|wikipedia))$/i.exec(t))) return j('computer_search', { where: m[1] || m[4], query: m[2] || m[3] });
  if (/^open (?:that|the) settings?(?: page)?$/.test(s)) return j('computer_allow', { which: 'accessibility' });
  if ((m = /^(?:type|paste)(?: (?:this|that|out))?[:, ]+(.{2,})$/i.exec(t))) return j('computer_type', { text: m[1] });
  if ((m = /^(?:open|launch|start|fire up|pull up|bring up)(?: up)? (.{1,120})$/i.exec(t))) return { ...j('computer_open', { what: m[1].replace(/^(?:the|my|up) (?=\S+ (?:app|folder|website)$)/i, '') }), soft: true };
  return null;
}
const iso = (ms) => { const d = new Date(ms), p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`; };
