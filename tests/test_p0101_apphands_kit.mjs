// A pretend computer for the APPHANDS tests: the `desktop` of an installed artifact (desktop.d.ts), a Mac whose osascript really runs the JavaScript texts of mac.js
// against pretend apps, and a PC that answers each PowerShell text by its name. It writes down every program that was started, every key and every dialog.
import vm from 'node:vm';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
export const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
/** a neighbour's file: from the joined tree, else from a copy of their branch in the folder P0101_NB, else null */
export const neighbour = (rel) => [path.join(ROOT, rel), path.join(process.env.P0101_NB || '/nowhere', rel)].find((f) => fs.existsSync(f)) || null;
/** CALLS' book, sentences and steps (jarvis/calls), or null while that branch is not here: then nobody is called and those checks are left out */
const at = ['index.js', 'steps.json'].map((f) => neighbour('tools/web_public/jarvis/calls/' + f));
export const CALLS = at[0] && at[1] ? { mod: await import(at[0]), steps: JSON.parse(fs.readFileSync(at[1], 'utf8')) } : null;
if (!CALLS) console.log('note: jarvis/calls (CALLS) is not here, its checks are left out');
/** the site's check for a trade order in any dress, and GUARD's list of them */
export const SAFETY = neighbour('tools/web_public/jarvis/safety.js') ? await import(neighbour('tools/web_public/jarvis/safety.js')) : null;
export const TRADES = neighbour('tests/fixtures/guard/trades.mjs') ? await import(neighbour('tests/fixtures/guard/trades.mjs')) : null;
const STEPS = CALLS ? CALLS.steps : { discord: { mac: { script: ' ' }, win: { script: ' ' } } };
export const memory = (o = {}) => { const m = new Map(Object.entries(o)); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), map: m }; };
const HOME = { mac: '/Users/nova', win: 'C:\\Users\\nova' };

export function computer(o = {}) {
  const kind = o.kind || 'mac', home = HOME[kind], log = { ran: [], keys: [], links: [], opened: [], asked: [], notices: [], shown: 0, hidden: 0, copied: '', options: [], chords: {}, tray: null, files: {}, notes: [], reminders: [], events: [], discord: [], typed: [] };
  const S = { apps: ['Spotify', 'Notes', 'TradingView', 'Google Chrome', 'Visual Studio Code', 'Terminal', 'NinjaTrader 8', 'Discord', 'Messages'], running: ['Claude', 'Spotify', 'Notes'], front: 'Claude', behind: 'Notes', trusted: true, screen: true, volume: 40, muted: false, player: { state: 'paused', track: 'Old Song', artist: 'Nobody' }, search: { drake: { track: 'Passionfruit', artist: 'Drake' } }, library: [], contacts: [], files: [], discord: () => ({ ok: true, state: 'rings', title: '' }), visible: true, ...o.state };
  /** what is written in his pretend files: every word must be in one */
  const inside = (q) => Object.entries(S.inside || {}).filter(([, t]) => q.toLowerCase().split(' ').every((w) => t.includes(w))).map(([f]) => f);
  const P = { 'full-access': 'granted', overlay: 'granted', shortcuts: 'granted', notifications: 'granted', 'menu-bar': 'granted', ...o.permissions }; let clock = 1000, typed = '';
  const need = (p) => { if (P[p] !== 'granted') throw new Error('EPERM: ' + p); };
  const hit = (text) => { const f = S.front; if (f === 'Spotify' && S.search[String(text).toLowerCase()]) S.player = { state: 'playing', ...S.search[String(text).toLowerCase()] }; };
  /* ---- the Mac's own JavaScript */
  const key = (k, using) => { log.keys.push([S.front, using.map((u) => u.split(' ')[0]).concat(k).join('+')]); if (k === 36 && using.includes('shift down')) hit(typed); if (k === 'v') log.typed.push([S.front, log.copied]); };
  const coll = (L) => Object.assign(Object.defineProperty(() => L, 'length', { value: L.length, writable: true, enumerable: true }), L, { whose: (q) => coll(L.filter((x) => Object.entries(q).every(([f, v]) => { const w = typeof x[f] === 'function' ? x[f]() : x[f]; return v && typeof v === 'object' ? String(w).toLowerCase().includes(String(v._contains).toLowerCase()) : w === v; }))), push: (x) => L.push(x) });
  /* ---- windows, for more.js: every running app has one, unless S.windows[name] is null */
  const pid = (n) => 100 + [...new Set([...S.apps, ...S.running])].indexOf(n), prop = (o, k, get, set) => Object.defineProperty(o, k, { get: () => get, set, enumerable: true }), win = (n) => { if (S.windows && S.windows[n] === null) return null; S.windows = S.windows || {}; return S.windows[n] || (S.windows[n] = { x: 50, y: 60, w: 700, h: 500, min: false }); };
  const windowOf = (n) => { const g = win(n); if (!g) return []; const w = { subrole: () => 'AXStandardWindow', attributes: { byName: () => prop({}, 'value', () => g.min, (v) => { g.min = v; }) } }; prop(w, 'position', () => [g.x, g.y], ([x, y]) => { g.x = x; g.y = y; }); prop(w, 'size', () => [g.w, g.h], ([a, b]) => { g.w = a; g.h = b; }); return [w]; };
  const processes = () => [...new Set([S.front, ...S.running])].map((n) => { const q = { name: () => n, unixId: () => pid(n), windows: () => windowOf(n) }; return prop(q, 'frontmost', () => S.front === n, () => { S.front = n; }); });
  const APP = {
    'System Events': () => ({ appearancePreferences: { set darkMode(v) { S.dark = v; } }, applicationProcesses: coll(processes()), keystroke: (t, u) => { const U = [].concat((u || {}).using || []); if (U.length) key(t, U); else { typed = t; log.keys.push([S.front, 'type ' + t]); } }, keyCode: (c, u) => key(c, [].concat((u || {}).using || [])) }),
    Spotify: () => ({ running: () => S.running.includes('Spotify'), playpause: () => { S.player.state = S.player.state === 'playing' ? 'paused' : 'playing'; }, play: () => { S.player.state = 'playing'; }, pause: () => { S.player.state = 'paused'; }, nextTrack: () => { S.player = { state: 'playing', track: 'Next Song', artist: 'Somebody' }; }, previousTrack() {}, playerState: () => S.player.state, currentTrack: { name: () => S.player.track, artist: () => S.player.artist } }),
    Music: () => { const T = S.library.map((t) => ({ name: () => t.track, artist: () => t.artist, play: () => { S.player = { state: 'playing', ...t }; } })); return { running: () => S.running.includes('Music'), libraryPlaylists: [{ tracks: coll(T) }], currentTrack: { name: () => S.player.track, artist: () => S.player.artist }, playerState: () => S.player.state, playpause() {}, play() {}, pause() {} }; },
    Contacts: () => ({ people: coll(S.contacts.map((c) => ({ name: () => c.name, phones: () => (c.phones || []).map((v) => ({ value: () => v })), emails: () => (c.mails || []).map((v) => ({ value: () => v })) }))) }),
    Reminders: () => ({ Reminder: (p) => p, defaultList: { name: () => 'To do', reminders: { push: (r) => log.reminders.push(r) } } }),
    Calendar: () => ({ calendars: coll([{ writable: () => false, name: () => 'Holidays', events: { push() { throw new Error('read only'); } } }, { writable: () => true, name: () => 'Home', events: { push: (e) => log.events.push(e) } }]), Event: (p) => p }),
  };
  function osascript(args) {
    const js = args[0] === '-l', script = args[js ? 3 : 1], argv = args.slice(js ? 4 : 2);
    if (script === STEPS.discord.mac.script) { const g = JSON.parse(argv[0]); log.discord.push(g); const r = S.discord(g); if (r.keys) log.keys.push(['Discord', r.keys]); return JSON.stringify(r); }
    if (!js) { if (/Notes/.test(script)) { log.notes.push(argv[1]); return 'ok'; } if (/output volume/.test(script)) { const w = argv[1]; if (w === 'mute') S.muted = true; else if (w === 'unmute') S.muted = false; else if (w !== 'now') { S.volume = Number(w); S.muted = false; } return String(S.volume); } throw new Error('unknown AppleScript'); }
    const ws = { get runningApplications() { return S.running.map((n) => ({ activationPolicy: 0, localizedName: n, processIdentifier: pid(n), bundleIdentifier: '', bundleURL: { path: '/Applications/' + n + '.app' }, get terminate() { if (!(S.unsaved || []).includes(n)) S.running = S.running.filter((x) => x !== n); log.closed = [...(log.closed || []), n]; return 1; }, get hide() { log.hid = [...(log.hid || []), n]; return 1; } })); }, get frontmostApplication() { return { localizedName: S.front, processIdentifier: pid(S.front), isNil: () => false }; }, launchApplication: (n) => { if (!S.apps.includes(n)) return false; if (S.jump) S.front = S.jump; else S.front = n; return true; } };
    const $ = Object.assign((x) => x, { NSWorkspace: { sharedWorkspace: ws }, AXIsProcessTrusted: () => S.trusted, NSRunLoop: { currentRunLoop: { runUntilDate: (s) => { clock += s * 1000; } } }, NSDate: { dateWithTimeIntervalSinceNow: (s) => s }, NSScreen: { screens: { objectAtIndex: () => ({ frame: { size: { height: 900 } } }) }, mainScreen: { visibleFrame: { origin: { x: 0, y: 60 }, size: { width: 1440, height: 815 } } } }, CGPreflightScreenCaptureAccess: () => S.screen, NSPasteboard: { generalPasteboard: { clearContents: 1, setStringForType: (t) => { log.copied = t; return true; } } } });
    class D extends Date { static now() { return clock; } }
    const box = vm.createContext({ $, ObjC: { import() {}, unwrap: (x) => x }, delay: (s) => { clock += s * 1000; }, Date: D, Application: (n) => { if (!APP[n]) throw new Error("Application can't be found."); return APP[n](); }, JSON, Math, Number, String });
    return String(vm.runInContext('(' + script.slice(script.indexOf('function run')) + ')', Object.assign(box, head(script, box)))(argv));
  }
  const head = (script, box) => { const pre = script.slice(0, script.indexOf('function run')); if (pre.trim()) vm.runInContext(pre.replace(/\bconst\b/g, 'var'), box); return {}; };
  /* ---- the PC: every text by its name */
  function powershell(args, PS) {
    const cmd = args[args.indexOf('-Command') + 1], m = /^\$b='([A-Za-z0-9+/=]*)'\n/.exec(cmd); if (!m) throw new Error('no data word'); const d = JSON.parse(Buffer.from(m[1], 'base64').toString('utf8')), body = cmd.slice(m[0].length);
    if (body.endsWith(STEPS.discord.win.script)) { log.discord.push(d); return JSON.stringify(S.discord(d)); } const name = Object.keys(PS).find((k) => PS[k] === body); if (!name) throw new Error('unknown PowerShell text'); log.ran[log.ran.length - 1].ps = name; log.ran[log.ran.length - 1].data = d;
    const title = () => (S.player.state === 'playing' ? `${S.player.artist} - ${S.player.track}` : 'Spotify Premium');
    const placed = () => { const was = [], names = []; for (const g of d.list) { const n = g.front ? S.front : g.hwnd ? S.apps.concat(S.running).find((x) => String(pid(x)) === g.hwnd) : S.running.find((x) => x === g.name); if (g.front && n === 'Claude') return { ok: false, at: 'front', app: '', was, names }; const w = n && win(n); if (!w) return { ok: false, at: 'window', app: g.name, was, names }; names.push(n); was.push({ hwnd: String(pid(n)), name: n, x: w.x, y: w.y, w: w.w, h: w.h }); if (g.min) w.min = true; else Object.assign(w, g.abs ? { x: g.x, y: g.y, w: g.w, h: g.h } : { x: 1440 * g.at[0], y: 860 * g.at[1], w: 1440 * g.at[2], h: 860 * g.at[3] }, { min: false }); } return { ok: true, at: '', app: '', was, names }; };
    const DO = { place: placed, close: () => { log.closed = [...(log.closed || []), d.name]; if ((S.unsaved || []).includes(d.name)) return { gone: false }; S.running = S.running.filter((x) => x !== d.name); return { gone: true }; }, hideAll: () => { log.hid = S.running.slice(); return { ok: true }; }, dark: () => { S.dark = d.on; return { ok: true }; }, apps: () => S.apps.map((n) => ({ name: n, id: n.replace(/\W/g, '') + '!App' })), openApp: () => { log.opened.push(d.id); const a = S.apps.find((n) => n.replace(/\W/g, '') + '!App' === d.id); if (a && !S.running.includes(a)) S.running = [...S.running, a]; return { ok: true }; }, link: () => { log.links.push(d.url); return { ok: true }; }, folder: () => { log.opened.push(d.path); return { ok: true }; }, running: () => ({ apps: S.running, front: S.front }), keys: () => { if (d.keys[0] === 0xB3) S.player.state = S.player.state === 'playing' ? 'paused' : 'playing'; if (d.keys[0] === 0xB0) S.player = { state: 'playing', track: 'Next Song', artist: 'Somebody' }; return { ok: true }; }, volume: () => { S.volume = d.to; return { ok: true }; },
      stats: () => ({ cpu: 7, ram: 61.4, disk: 40.2, battery: null }), player: () => ({ on: S.running.includes('Spotify'), title: S.running.includes('Spotify') ? title() : '' }), shot: () => { log.files[d.file] = Buffer.alloc(5000, 7); return { ok: true }; }, about: () => inside(d.q), find: () => S.files.filter((f) => f.toLowerCase().includes(d.q.toLowerCase())), copy: () => { log.copied = d.text; return { ok: true }; },
      steps: () => { let app = ''; for (const s of d.steps) { if (s.do === 'front') { app = s.app; S.front = S.jump || app; } else if (s.do === 'here') app = s.app; if (/key|type/.test(s.do)) { if (S.front !== app) return { ok: false, at: 'front', app }; log.keys.push([S.front, s.text ? 'type ' + s.text : (s.mods || []).concat(s.send).join('+')]); if (s.text) typed = s.text; if (s.key === 'return') hit(typed); if (s.key === 'v') log.typed.push([S.front, log.copied]); } } return { ok: true, at: '', app }; } };
    return JSON.stringify(DO[name]());
  }
  function spawn(file, args, opt) {
    const H = { data: [], err: [], close: [], error: [] }, on = (k) => ({ on: (e, f) => { H[k].push(f); } }); log.ran.push({ file, args });
    queueMicrotask(async () => {
      let out = '', code = 0, err = ''; await null;
      try {
        need('full-access'); const b = path.basename(file); if (S.slow) return;
        if (b === 'osascript') out = osascript(args); else if (b === 'powershell.exe') out = powershell(args, o.PS); else if (b === 'open') { const a = args[args.length - 1]; if (args[0] === '-a' || args[0] === '-b') { const url = /^https?:/.test(a); (url ? log.links : log.opened).push(a); const app = url ? args[1] : a; S.front = path.basename(app, '.app'); if (!S.running.includes(S.front)) S.running = [...S.running, S.front]; if (url) log.browser = S.front; } else if (/^[a-z][a-z.-]*:/.test(a)) log.links.push(a); else log.opened.push(a); } else if (b === 'top') out = 'CPU usage: 50.0% user, 20.0% sys, 30.0% idle \nCPU usage: 9.1% user, 4.9% sys, 86.0% idle \n'; else if (b === 'vm_stat') out = 'Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages free:                  100000.\nPages active:   1.\nPages inactive:              300000.\n'; else if (b === 'df') out = 'Filesystem 1024-blocks Used Available Capacity iused ifree %iused Mounted on\n/dev/disk3s5 971350180 300000000 600000000 34% 1 2 0% /System/Volumes/Data\n'; else if (b === 'pmset' && args[0] === '-g') out = "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t82%; discharging; 5:10 remaining present: true\n"; else if (b === 'mdfind') out = (args[2] === '-name' ? S.files.filter((f) => f.toLowerCase().includes(args[3].toLowerCase())) : inside(args[2])).join('\n'); else if (b === 'screencapture') log.files[args[args.length - 1]] = Buffer.alloc(5000, 7); else if (b === 'pmset' || b === 'rundll32.exe') log.keys.push(['system', b + ' ' + args.join(' ')]); else throw new Error('ENOENT: no such program');
      } catch (e) { if (/^(EPERM|ENOENT)/.test(e.message)) return H.error.forEach((f) => f(e)); code = 1; err = String(e.message); }
      if (out) H.data.forEach((f) => f(out)); if (err) H.err.forEach((f) => f(err)); H.close.forEach((f) => f(code, null));
    });
    return { pid: Promise.resolve(1), stdout: on('data'), stderr: on('err'), stdin: { write: async () => {}, end: async () => {} }, on: (e, f) => { (H[e] || (H[e] = [])).push(f); }, kill: async () => { log.killed = (log.killed || 0) + 1; } };
  }
  const desktop = o.browser ? { install: { state: async () => o.browser, request: async () => 'installed', open: async () => 'opened' } } : {
    install: { state: async () => 'installed' },
    permissions: { state: async (n) => (n ? P[n] : { ...P }), request: async (L) => { for (const n of L || Object.keys(P)) if (P[n] === 'prompt') { log.asked.push(n); P[n] = o.answer || 'granted'; } return { ...P }; }, manage: async () => { log.asked.push('manage'); } },
    window: { setOptions: async (x) => { log.options.push(x); return { applied: 'now', reloading: !!o.reloads, options: x }; }, place: async () => ({ width: 1, height: 1 }), show: async () => { log.shown++; S.front = 'Claude'; S.visible = true; }, hide: async () => { log.hidden++; S.front = S.behind; S.visible = false; }, setVisibleOnAllWorkspaces: async () => {} },
    app: { dock: { setIcon: async () => ({ written: true }) } },
    fs: { stat: async (f) => { for (const [d, L] of Object.entries(S.dirs || {})) for (const [n, at] of Object.entries(L)) if (d + (kind === 'win' ? '\\' : '/') + n === f) return { mtimeMs: at }; throw new Error('ENOENT'); }, readdir: async (d) => ((S.dirs || {})[d] ? Object.keys(S.dirs[d]).map((n) => ({ name: n })) : d === '/Applications' ? S.apps.map((n) => ({ name: n + '.app', isDirectory: true })) : (() => { throw new Error('ENOENT: ' + d); })()), readFile: async (f) => { if (!log.files[f]) throw new Error('ENOENT'); return new Uint8Array(log.files[f]); }, writeFile: async (f, t) => { log.files[f] = t; }, appendFile: async (f, t) => { log.files[f] = (log.files[f] || '') + t; }, mkdir: async () => {}, rm: async (f) => { delete log.files[f]; } },
    childProcess: { spawn, exec: () => { throw new Error('exec is never used'); } }, pty: { spawn: () => { throw new Error('a terminal is never used'); } },
    os: { totalmem: async () => 17179869184, platform: async () => (kind === 'win' ? 'win32' : 'darwin'), homedir: async () => home, tmpdir: async () => (kind === 'win' ? 'C:\\Temp' : '/tmp/t') },
    shell: { openPath: async (p) => { if (/\.(?:exe|app|command|bat)$/.test(p)) throw new Error('EPERM: a program'); log.opened.push(p); }, trashItem: async () => { throw new Error('nothing is deleted'); } },
    globalShortcut: { register: async (k, f) => { if (k.split('+').length < 3) throw new Error('EINVAL: two modifiers'); if ((o.taken || []).includes(k)) return false; log.chords[k] = f; return true; } },
    notification: { show: async ({ body }) => { log.notices.push(body); } }, tray: { set: async (x) => { log.tray = x; return true; } },
  };
  const doc = { visibilityState: 'visible', hasFocus: () => false, documentElement: { dataset: {} }, createElement: () => ({ getContext: () => new Proxy({}, { get: (t, k) => (k === 'createRadialGradient' ? () => ({ addColorStop() {} }) : t[k] ?? (() => {})), set: (t, k, v) => { t[k] = v; return true; } }), toDataURL: () => 'data:image/png;base64,AAAA' }) };
  const ui = { confirms: [], said: [], confirm: async (x) => { ui.confirms.push(x.text); const a = (o.yes || []).shift(); return a === undefined ? false : a; }, say: (t) => ui.said.push(t), panels() {} };
  return { desktop, doc, ui, log, state: S, permissions: P, home, kind };
}
let n = 0, bad = 0;
export function check(name, ok, more) { n++; if (!ok) { bad++; console.log('FAIL ' + name + (more !== undefined ? '  ' + JSON.stringify(more).slice(0, 400) : '')); } else if (process.env.V) console.log('ok   ' + name); }
export function done(title) { console.log(`${title}: ${n - bad}/${n} ok`); process.exit(bad ? 1 : 0); }
if (process.argv[1] === fileURLToPath(import.meta.url)) { check('kit loads', typeof computer().desktop.fs.readFile === 'function'); done('apphands kit'); }
