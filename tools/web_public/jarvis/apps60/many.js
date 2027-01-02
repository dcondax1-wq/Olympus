// SEVERAL THINGS AT ONCE, HIS ROUTINES, ANY PAGE, AND THE HONEST LINE, ON THE SITE (team HANDS, 2027-01-02). Used by phone.js. Reads with routine.js, knows pages from sites.js.
//   createMany({ R, doorOf, go, A, state, storage, now, desk, mac, helper, ask, shut }) -> { takes(raw), press(raw), hear(raw, op) -> reply | promise | null }
// A page may open one thing per tap. So: what happens here (a timer, a reminder) is done first, then the first app opens in his tap or stands there as a button, and the others are buttons beside it.
// Where his own Mac or PC does it (helper, or "... on my Mac"), every piece is said to it, one after the other. Nothing here sends, buys, deletes or trades: each piece goes through the same doors as if he had said it alone.
import { cut, strip, createRoutines } from './routine.js'; import { siteOf, searchOf } from './sites.js';
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s), and = (L) => (L.length < 2 ? L.join('') : `${L.slice(0, -1).join(', ')} and ${L[L.length - 1]}`);
/** what the page or its engine does itself, said as one piece of a longer sentence */
const HERE = /^(?:(?:set|start) (?:a |an |the |me a )?(?:\S+ ){0,3}?timer\b|(?:a |an )?\d+ ?(?:minute|min|second|hour)s? timer|remind me\b|(?:add|put) .{2,80} (?:to|on|in) (?:my |the )?(?:\w+ )?(?:list|calendar|planner|tasks|to-?dos?)\b|add (?:a )?(?:task|event|reminder)\b|(?:text|message|tell) (?!me\b|us\b)\S+|note(?: down)?\b|make a note\b|(?:what|who|why|how|when|where)(?:'s|s)? .{3,}|(?:tell|read|show|give) me (?!to\b).{3,}|(?:read|check) (?:me )?(?:my|the) .{2,})/i;
const WORDS = /^(?:text|message|tell (?!me\b)|note|make a note|remind|post|tweet|write|e-?mail)\b/i, OPEN = /^(?:(?:open|launch|start|pull up|bring up|fire up|load|go to|show me|take me to|get me to|get me on|visit)(?: up)?)\s+(?:the |my )?(.{2,40})$/i;
const SOUND = /^(?:volume|louder|quieter|mute|unmute|set (?:the )?volume|turn (?:it|the (?:volume|sound|music)) (?:up|down))\b/i, STOP = /^(?:pause|stop the music|resume|next song)\b/i;
/** names of his own pages: "open target" is the shop, "open money" is his */
const MINE = /^(?:home|money|trading|planner|plan|goals?|ideas?|websites?|accounts?|calendar|notes?|weather|news|leads?|tasks?|habits?|journal|settings|health|memory|jarvis|olympus|obsidian|today|stats|dashboards?|study|maps?|bot|charts?|personal|work|focus|gym|sleep|search|photos?|files?|music|messages?|mail)$/i;
/** his own pages, for a list ("open youtube, spotify and my planner"): always a button, never by themselves, because the page he is on would go away */
const PAGES = { planner: 'planner', today: 'today', money: 'money', trading: 'trading', home: 'home', personal: 'personal', memory: 'memory', websites: 'agency', agency: 'agency', portfolio: 'portfolio', accounts: 'mffu' };
/** what only an app on the computer can do */
const DESK = [[/^(?:put|place|move|snap) .{2,60}(?:left|right|side[- ]by[- ]side|next to each other|middle|windows? back)\b.*$|^(?:split(?: the| my)? ?screen|side by side)\b.*|^(?:maximi[sz]e|minimi[sz]e|full ?screen) .{2,40}$|^(?:hide everything|hide all windows|show (?:me )?(?:the |my )?desktop)$/i, 'move windows'], [/^(?:close|quit|exit) (?!the (?:panel|answer|chat)|(?:my |the )?(?:tasks?|lists?|trades?|positions?|deals?|tab|talk|panel|answer|chat|accounts?|card)\b|it\b|this\b|that\b)[\w .,&-]{2,40}$/i, 'close an app'], [/^(?:open|show(?: me)?) (?:my |the )?(?:latest|newest|last|most recent) (?:download|screen ?shot)s?$/i, 'see the files here']];
const FILE = /^(?:find|look for|where(?:'s| is)|search(?: for)?|open|pull up)(?: me)? (?:the |my |a )?(?:file|document|pdf|spreadsheet|folder) (?:called |named |about )?(.{2,60})$|^(?:find|look for|where(?:'s| is)) (?:the |my )?(.{2,40}?) (?:file|document|pdf|spreadsheet)$/i;
const WHAT = /^(?:so )?(?:what (?:all )?(?:can|could) (?:you|i) (?:do|open|say|control)(?: for me)?(?: (?:here|(?:on|with|in) (?:my|this|the) (?:phone|iphone|mac|macbook|pc|computer|laptop|device|browser|page)))|what (?:can|could) you open|(?:show me|tell me) what you can (?:open|do (?:here|on (?:my|this) (?:phone|iphone|mac|pc|computer|laptop))))(?: for me)?$/i;
const SCREEN = /^(?:(?:look at|see|read|check|watch|view) (?:what(?:'s|s| is) on )?(?:my|the|this) (?:screen|display)|what(?:'s|s| is) on my screen|(?:can you )?see my screen|what do you see(?: on my screen)?)\b/i;
const PANES = { wifi: ['Wi-Fi', 'com.apple.wifi-settings-extension', 'network-wifi'], 'wi-fi': ['Wi-Fi', 'com.apple.wifi-settings-extension', 'network-wifi'], network: ['Network', 'com.apple.Network-Settings.extension', 'network-status'], bluetooth: ['Bluetooth', 'com.apple.BluetoothSettings', 'bluetooth'], sound: ['Sound', 'com.apple.Sound-Settings.extension', 'sound'], display: ['Display', 'com.apple.Displays-Settings.extension', 'display'], battery: ['Battery', 'com.apple.Battery-Settings.extension', 'powersleep'], wallpaper: ['Wallpaper', 'com.apple.Wallpaper-Settings.extension', 'personalization-background'], printer: ['Printer', 'com.apple.Print-Scan-Settings.extension', 'printers'], keyboard: ['Keyboard', 'com.apple.Keyboard-Settings.extension', 'typing'] };

export function createMany(o) {
  const { R, doorOf, go, A, desk } = o, routines = createRoutines({ storage: o.storage, now: o.now }), helper = () => { try { return !!(o.helper && o.helper()); } catch (e) { return false; } }, no = (s) => { try { return !!o.shut(s); } catch (e) { return false; } };
  const made = (t) => { try { const M = o.make && o.make(); return !!(M && M.sure && M.sure(t)); } catch (e) { return false; } };
  const page = (n) => { const k = n.toLowerCase().replace(/ page$/, ''), f = Object.hasOwn(PAGES, k) && PAGES[k]; if (!f || !o.win) return null; return { id: 'page:' + k, name: 'your ' + k, web: new URL(`../../renaissance/${f}.html`, import.meta.url).href, app: '', first: 'web', here: true, label: `Open ${cap(k)}`, line: `${cap(k)}.`, say: `${cap(k)}.` }; };
  const site = (name, label) => ({ id: 'site:' + name.host, name: name.name, web: 'https://' + name.host + (name.host.includes('/') ? '' : '/'), app: '', first: 'web', label: label || `Open ${name.name}`, line: `${name.name}.`, say: `${name.name}.` });
  /** one piece -> a door this device can open, or null */
  function door(s) {
    const t = strip(s), st = o.state(); if (!t || t.length > 90 || no(t)) return null; let w = null; try { w = R.read(t, { use: st.use, places: st.places, last: null }); } catch (e) { w = null; }
    if (w && !w.app && w.star === 'music') w = { ...w, app: st.use.music || 'spotify' }; else if (w && !w.app && w.star) w = { ...w, app: { maps: 'applemaps', ride: 'uber', food: 'doordash', video: 'youtube' }[w.star] };
    const m = OPEN.exec(t), a0 = !w && m && R.find(m[1].replace(/ app$/i, '')); if (a0) w = { app: a0.id, act: 'open' };
    const a = w && R.byId.get(w.app), d = a && doorOf(a, w, { places: st.places }); if (d && !d.ask && !d.shortcut && (!desk || d.web)) return desk ? { ...d, app: '', first: 'web' } : d;
    if (m) { const g = page(m[1]); if (g) return g; if (/^calculator$/i.test(m[1])) return site({ name: 'Calculator', host: 'www.google.com/search?q=calculator' }); const n = siteOf(m[1]); if (n) return site(n); } return null;
  }
  const what = (s) => (door(s) ? 'door' : HERE.test(strip(s)) && !no(s) ? 'here' : SOUND.test(strip(s)) ? 'sound' : STOP.test(strip(s)) ? 'stop' : ''), ORDER = /^(?:open|launch|start|play|pause|close|quit|hide|volume|set|put|mute|show|pull up|bring up|go to|search|find|lock|dark mode|light mode|note|remind)\b/i;

  /** his sentence -> { act } | { steps, name, far } | null. No side effect */
  function plan(raw) {
    const whole = strip(raw); if (!whole || whole.length > 320 || no(whole) || /https?:|\n/.test(raw)) return null;
    const w = /^(?:when(?:ever)?|if|every time) i say\b/i.test(whole) ? null : routines.read(whole); if (w) { if (made(whole) || (w.do === 'run' && !w.own && o.own && o.own(whole, w.name))) return null; return w.do === 'run' ? (w.steps.length ? { steps: w.steps, name: w.name, own: w.own, far: w.where || '' } : null) : { act: w }; }
    const f = /[ ,]+on (?:my |the )(mac|macbook|laptop|pc|windows pc|computer)$/i.exec(whole), far = f ? (/pc/i.test(f[1]) ? 'pc' : /computer/i.test(f[1]) ? 'computer' : 'mac') : '', t = f ? whole.slice(0, f.index) : whole, mine = far || helper();
    const L = cut(t, { job: (s) => !!what(s) || (!!mine && ORDER.test(s)) || (!mine && !desk && /^open (?:the |my )?[a-z0-9][\w&+. -]{1,24} app$/i.test(s)), free: (s) => WORDS.test(s), after: (s) => /^(?:text|message|tell)\b/i.test(s) }); if (!L || made(whole)) return null;
    if (L.length === 2) { const a = door(L[0]), b = door(L[1]); if ((a && b && a.id === b.id) || (mine && /^(?:search|look up|look for|find|play|watch|put on)\b/i.test(L[1]) && OPEN.test(L[0]))) return null; }          // "open Spotify and play some jazz" is one wish: phone.js goes straight to the jazz
    // at least one thing to open: two questions, two tasks or a list of words are not for the hands
    if (!/^(?:text|message) /i.test(L[0]) && !L.some((s) => (mine ? ORDER.test(s) && !/^(?:set|put|note|remind|find|show)\b/i.test(s) : door(s)))) return null; return { steps: L, name: '', far };
  }

  function act(w) { const r = routines.act(w, { refuse: (x) => (no(x) ? 'I do not touch trades. That one is yours.' : '') }); return A(r.text, { say: r.say, follow: r.follow, private: true, intent: 'routine', ...(r.ok ? {} : { ok: false }) }); }
  const shown = (L) => L.filter((d) => d.web).map((d) => ({ href: d.web, label: d.label }));
  /** openings only: inside his tap the first one opens */
  function openAll(p, D0, op, before) {
    const D = [...D0.filter((d) => !d.here), ...D0.filter((d) => d.here)]; before = before || D[0].here;
    const dry = op && op.dry, how = dry || before ? '' : go.open(D[0], op), rest = how ? D.slice(1) : D, N = rest.map((d) => d.name); if (!dry) { const same = D.map((d, i) => ({ ...d, id: `${d.id}#${i}`.replace(/#0$/, '') })); go.show(same[0], same.slice(1)); }
    const line = how ? `${D[0].name} opens now. ${rest.length ? `${cap(and(N))}: ${N.length > 1 ? 'a button each' : 'the other button'}. ${desk ? 'A web page' : 'An iPhone'} opens one thing per tap.` : ''}` : D.length === 1 ? `${cap(D[0].name)}: tap the button.` : `${cap(and(N))}: a button each.`;
    return { line: line.trim(), how, x: { apps: shown(D), links: [], opened: how, door: D[0], more: D.slice(1) } };
  }
  const left = (p, L) => { const S = L.filter((s) => SOUND.test(strip(s))); return S.length ? ` The volume is yours: ${desk ? 'a page' : 'an iPhone page'} cannot set it.` : ''; };
  const head = (p) => (p.name ? `${cap(p.name)}. ` : ''), tail = (p) => (p.name && !p.own ? { follow: [`What is in ${p.name}`] } : {});
  async function steps(p, op) {
    const mine = p.far || helper(), ask = o.ask && o.ask(), signal = op && op.signal;
    if (mine && ask) {
      const end = p.far && !(desk && helper()) ? ` on my ${p.far === 'pc' ? 'pc' : p.far === 'computer' ? 'computer' : 'mac'}` : '', out = []; for (const s of p.steps) { if (signal && signal.aborted) break; const r = await ask(s + (/^(?:what|why|how|who|tell|remind|set|start a|text)\b/i.test(s) ? '' : end), {}).catch(() => null); out.push(r && r.text ? r : { text: `"${s}" did not work.` }); }
      const T = [...new Set(out.map((r) => r.text))]; return A(head(p) + T.join(' '), { say: T.length > 3 ? `${cap(p.name || 'all of it')}: ${T.length} things.` : T.join(' '), links: out.flatMap((r) => r.links || []), private: true, from: 'Your computer', ...tail(p) });
    }
    const D = [], H = []; for (const s of p.steps) { const d = door(s); if (d) D.push(d); else if (HERE.test(strip(s))) H.push(s); }
    const same = D.filter((d) => d.act === 'open' && D.some((x) => x !== d && x.id === d.id)); for (const d of same) D.splice(D.indexOf(d), 1);          // "open Spotify and play Drake": one button, the one that goes further
    const said = [], links = [], whom = (/^(?:text|message) ((?:my )?[a-z]+) /i.exec(H[0] || '') || [])[1]; let pending; for (const s0 of H) { const s = whom && s0 !== H[0] ? s0.replace(/\b(?:his|her|their) (?=birthday\b)/i, `${whom}'s `) : s0; if (signal && signal.aborted) break; const r = ask ? await ask(s, {}).catch(() => null) : null; said.push(r && r.text ? r.text : `"${s}" did not work.`); if (r && r.pending) pending = r.pending; if (r) links.push(...(r.links || []), ...(r.apps || [])); const b = r && r.did === 'text_tap' && /^Tap to open Messages[^"]*"(.+?)" You pick/.exec(r.text || ''); if (b) D.unshift({ id: 'sms', name: 'Messages', app: 'sms:&body=' + encodeURIComponent(b[1]), web: '', first: 'app', label: 'Open Messages' }); }          // his text, ready behind one tap: he picks who and presses send
    const lost = p.name ? '' : p.steps.filter((s) => !door(s) && !HERE.test(strip(s)) && !SOUND.test(strip(s)) && !STOP.test(strip(s))).map((s) => ` "${s}" I cannot do from here.`).join(''), r = D.length ? openAll(p, D, op, said.length > 0) : null;
    const text = `${head(p)}${said.join(' ')}${said.length && r ? ' ' : ''}${r ? r.line : ''}${left(p, p.steps)}${lost}`.trim(); return A(text, { ...(r ? r.x : {}), links, apps: [...(r ? r.x.apps : []), ...links], ...(pending ? { pending } : {}), say: `${said.length ? said.join(' ') + ' ' : head(p)}${D.length ? `Then tap ${and(D.map((d) => d.name))}.` : ''}`.trim(), private: true, ...tail(p) });
  }

  /** one page, a page of the settings, "what can you do here", "look at my screen": the small things nobody else answers */
  function single(raw, op) {
    const t = strip(raw).replace(/[?]+$/, ''), dry = op && op.dry, s = t.toLowerCase().replace(/[’‘]/g, "'"); let m;
    if (WHAT.test(s)) return can();
    if (!desk && SCREEN.test(s)) return A('Take a screenshot and add it here with the plus. An iPhone shows no page what is on your screen: side button and volume up makes the picture, then I read it and answer.', { say: 'An iPhone does not let me look. Take a screenshot and add it with the plus, then I read it.', follow: ['What can you do here'] });
    if (desk && !helper() && (m = /^(?:open|show|go to|change)(?: me)? (?:the |my )?([\w-]{3,14}) settings$/.exec(s)) && PANES[m[1]]) { const [n, a, b] = PANES[m[1]], d = { id: 'set:' + n, name: n + ' settings', web: '', app: o.mac ? 'x-apple.systempreferences:' + a : 'ms-settings:' + b, first: 'app', label: `Open ${n} settings` }, how = dry ? '' : go.open(d, op); if (!dry) go.show(d); return A(`${n} settings. Your browser asks once whether it may open them.`, { say: `${n} settings. Your browser asks you first.`, opened: how, door: d, apps: [] }); }
    if (desk && !helper() && /^(?:open|show(?: me)?) (?:my |the )?(?:downloads?|desktop|documents|pictures)(?: folder)?$/.test(s)) return A(`JARVIS Desk opens that, this web page cannot open a folder. It is my app for this computer: say the same sentence there.`, { follow: ['What can you do here'] });
    if (desk && !helper()) for (const [re, w] of DESK) if (re.test(t) && !no(t)) return A(`JARVIS Desk can do that, this web page cannot ${w}. It is my app for this computer: say the same sentence there.`, { follow: ['What can you do here'] });
    if ((m = FILE.exec(t)) && !no(t) && !helper()) { const q = (m[1] || m[2]).trim(); if (!/^(?:this|that|it|called|named)$/i.test(q)) { if (desk) { const x = searchOf('google drive', q), d = { id: 'find:drive', name: 'Google Drive', web: x.href, app: '', first: 'web', label: 'Search Google Drive' }; if (!dry) go.show(d); return A('Your Google Drive I can search from here. The files on this computer only JARVIS Desk sees, my app for it.', { say: 'A web page cannot see your files. Shall I search your Google Drive? The button does it.', apps: shown([d]), door: d }); } const f = door('open files'); if (f) { if (!dry) go.show(f); return A(`Open Files and search for "${q}" at the top. An iPhone shows no page your files.`, { say: `I cannot look into your files from here. Open Files and search for ${q}.`, apps: shown([f]), door: f }); } } }
    if (no(t)) return null;
    /* on a computer: an app's page in any wording ("can you get me to netflix") */
    if (desk && !helper() && !OPEN.test(t) || desk && !helper() && !MINE.test((OPEN.exec(t) || [])[1] || '')) { let w = null; try { w = R.read(t, { use: {}, places: {}, last: null }); } catch (e) { w = null; } const a = w && w.app && w.act === 'open' && R.byId.get(w.app), d = a && !a.own && doorOf(a, w, { places: {} }); if (d && d.web && !d.ask && !d.shortcut) return one({ ...d, app: '', first: 'web' }, op); }
    if ((m = OPEN.exec(t))) { const web = / (?:web ?site|web ?page|page|site|online)$|\.[a-z]{2,}$/i.test(m[1]), n = m[1].replace(/ (?:web ?site|web ?page|page|site|online)$/i, ''); if (!web && (MINE.test(n) || R.find(n))) return null; const x = siteOf(m[1]); if (x && !(MINE.test(n) && !/web ?site/i.test(m[1]))) return one(site(x), op); }
    if ((m = /^(?:search|look on|check) ([a-z][\w &+]{1,20}?) for (.{2,100})$/i.exec(t)) || (m = ((x) => x && [x[0], x[2], x[1]])(/^(?:search for|look up|look for|find(?: me)?) (.{2,100}) (?:on|at) ([a-z][\w &+]{1,20})$/i.exec(t)))) { const x = searchOf(m[1], m[2]); if (x) return one({ id: 'find:' + x.name, name: x.name, web: x.href, app: '', first: 'web', label: `${x.name}: ${m[2].slice(0, 30)}`, line: `${x.name}, ${m[2]}.`, say: `${x.name}, ${m[2]}.` }, op); }
    return null;
  }
  function one(d, op) { const dry = op && op.dry, how = dry ? '' : go.open(d, op); if (!dry) go.show(d); return A(d.line, { say: how ? d.say : `${d.say.replace(/\.$/, '')}. ${desk ? 'Press' : 'Tap'} the button.`, apps: shown([d]), opened: how, door: d }); }
  function can() {
    const H = helper(), L = desk ? [['open netflix, youtube and gmail', 'any page by its name, several at once'], ['search amazon for a desk lamp', 'forty places'], ['work mode', '"my routines" shows them, "my work mode is open Gmail and play jazz" makes it yours'], ['look at my screen', 'you pick the window, I read it'], ...(H ? [['open Spotify and my downloads', 'apps, folders and files on this computer'], ['what is slowing my computer', '']] : [])] : [['open Spotify, set a timer for 10 minutes and open Maps', 'apps and things at once'], ['play Drake', 'in your music app, you press play'], ['take me to the gym', 'directions'], ['search TikTok for ramen', 'right inside the app'], ['work mode', '"my routines" shows them, "my gym time is open Hevy and play rap" makes it yours'], ['text mom I am late', 'written, you press send'], ['lights off', 'through one shortcut made once']];
    const not = desk ? (H ? '' : '\nFolders, other apps and windows side by side need JARVIS Desk, the app on your computer.') : '\nAn iPhone page opens one app per tap, and it cannot see your screen, set the volume or close an app.';
    return A(`${L.length} kinds of things work on this ${desk ? 'computer' : 'phone'}:\n${L.map(([a, b]) => `- "${a}"${b ? ': ' + b : ''}`).join('\n')}${not}`, { say: 'Here is what I can do here. It is on the screen.', follow: ['Work mode', 'My routines'] });
  }

  return {
    plan, door, routines,
    takes(raw) { try { return !!(plan(raw) || single(raw, { dry: true })); } catch (e) { return false; } },
    /** in his tap: only what opens at once. Everything that has to wait for an answer first goes through hear */
    press(raw) { const p = plan(raw); if (!p) return single(raw, { tap: true }); if (p.act || p.far || helper()) return null; const k = p.steps.map(what); if (k.includes('here') || k.includes('') && !p.name) return null; const D = p.steps.map(door).filter(Boolean); if (!D.length) return null; const r = openAll(p, D, { tap: true }); return A(`${head(p)}${r.line}${left(p, p.steps)}`, { ...r.x, say: `${head(p)}${r.line}`.slice(0, 200), private: true, ...tail(p) }); },
    hear(raw, op) { const p = plan(raw); return p ? (p.act ? act(p.act) : steps(p, op || {})) : single(raw, op || {}); },
  };
}
