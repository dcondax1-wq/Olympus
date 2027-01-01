/* The hands of the Claude-app JARVIS on his own computer (APPHANDS, 2027-01-01). Seam: ../SEAM.md and ./README.md.
 *   createHands(env) -> hands | null        env = { use(name), cfg, ui: { confirm, say, status, panels } }
 * Installed from the Claude desktop app this page may run programs: every program goes through run.js, every job through jobs.js, every "yes" is his own.
 * In a browser or on the phone there is only the install button (where the Claude app offers it) and nothing else. */
import { createRunner } from './run.js';
import { createMac } from './mac.js';
import { createWin } from './win.js';
import { createJobs, read } from './jobs.js';
import { createPeople, chatId } from './people.js';
import { createLater } from './later.js';
import { createShell } from './shell.js';
import { Say } from './guard.js';
export { PERMISSIONS } from './shell.js';
const PRE = 'jarvis.hands.';
const memory = () => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)) }; };
const box = () => { try { const s = globalThis.localStorage; s.getItem('x'); return s; } catch (e) { return memory(); } };
/* CALLS' data and BRAIN's list of tools: they are in the joined code; a copy without them still runs */
const callsData = () => import('../../web_public/jarvis/calls/steps.json').then((x) => x.default || x).catch(() => null);
const handsList = () => (globalThis.JHANDS ? Promise.resolve(globalThis.JHANDS) : import('../../web_public/jarvis/hands.js').then(() => globalThis.JHANDS).catch(() => null));
export const HELP = [['open Spotify', 'any app, folder or page'], ['call Nova on Discord', 'rings in Discord; FaceTime and phone on the Mac'], ['play Drake', 'pause, next, volume 30, what is playing'], ['look at my screen', 'I see it and answer'], ['find the file budget', 'then "open 1"'], ['note: milk and eggs', 'in Notes'], ['remind me tomorrow at 9 to call the bank', 'in Reminders'], ['put dentist on my calendar friday at 3', 'in Calendar'], ['text mom I am late', 'written and ready, you press send'], ['type: see you at five', 'into the window behind me'], ['set a timer for 10 minutes', ''], ['lock my computer', '']];

export async function createHands(env) {
  const o = env || {}, ui = o.ui || {}, desktop = o.desktop || (o.use ? await o.use('desktop') : null), doc = o.doc || globalThis.document, summoned = []; if (!desktop || !desktop.install) return null;
  const inst = async () => { try { return await desktop.install.state(); } catch (e) { return 'unavailable'; } }, base = { note: '', keys: '', hear: async () => null, settle: async (r) => r, onSummon: (f) => { summoned.push(f); }, help: () => HELP, allow: async () => false, read };
  if (!desktop.fs) {
    const s = await inst(), open = s === 'installed' && !!desktop.install.open;
    const H = { ...base, state: s === 'available' ? 'can-install' : open ? 'can-open' : 'none', button: s === 'available' ? 'Put me on this computer' : open ? 'Open me on this computer' : '',
      /** straight from his click. 'installed' | 'opened' | 'cancelled' | 'unavailable' | 'failed' */
      async install() { let r; try { r = await (open ? desktop.install.open() : desktop.install.request()); } catch (e) { r = 'failed'; } H.note = { installed: 'I am on my way to your apps. Open me there.', opened: '', cancelled: '', unavailable: 'This works in the Claude app on your computer.', failed: 'That did not work. In the Claude app: the menu of this page, Install as app.' }[r] ?? ''; if (r === 'installed') { H.state = 'none'; H.button = ''; } if (ui.panels) ui.panels(); return r; },
      /** he asked for something only the computer can do */
      missing: (t) => (read(t) && H.state !== 'none' ? (open ? 'That one I do in my own window on this computer: tap Open.' : 'That one needs me on your computer: tap "Put me on this computer".') : '') };
    return H;
  }
  const kind = (await desktop.os.platform().catch(() => 'darwin')) === 'win32' ? 'win' : 'mac', storage = o.storage || box();
  const store = { get(k) { try { return JSON.parse(storage.getItem(PRE + k) || 'null'); } catch (e) { return null; } }, set(k, v) { try { storage.setItem(PRE + k, JSON.stringify(v)); } catch (e) { /* this visit only */ } } };
  let home = '', machine = null, jobs = null, list = null, calls = o.calls || null; const R = createRunner(desktop), now = o.now || Date.now, people = createPeople(storage), say = (t) => { try { if (ui.say) ui.say(t); } catch (e) { /* the face's own trouble */ } };
  const M = new Proxy({}, { get: (_, k) => { if (k === 'kind') return kind; if (k === 'word') return kind === 'win' ? 'PC' : 'Mac'; if (k === 'remind' || k === 'event') return kind === 'win' ? null : machine && machine[k]; return machine ? machine[k] : undefined; } });
  const shell = createShell({ desktop, kind, doc, store, site: (o.cfg || {}).site, say, now, onSummon: (x) => { for (const f of summoned) try { f(x); } catch (e) { /* the face's own trouble */ } }, run: (w) => hear(w === 'computer_music' ? 'toggle' : w, { quiet: true }) });
  const later = createLater({ storage, now, every: o.every, ring: (r) => shell.notice(r.kind === 'timer' ? `Time. ${r.text === 'Your timer' ? 'Your timer is done.' : r.text + '.'}` : (r.late ? 'While I was closed: ' : 'You asked me to remind you: ') + r.text + '.') });
  /** may I? asked once, from something he did; the answer waits for him and starts no clock */
  async function ready() {
    const s = await desktop.permissions.state('full-access').catch(() => 'unavailable'); let g = s;
    if (s === 'prompt') g = ((await desktop.permissions.request(['full-access']).catch((e) => { throw new Say(/^ENOTSUP/.test(e && e.message) ? 'Open my window first, then say it again.' : 'This computer did not ask you. Try again.'); })) || {})['full-access'];
    if (g !== 'granted') throw new Say(g === 'denied' ? 'You told me not to use this computer. Tap "On this computer" to change that.' : 'This window may not use the computer yet. Close me, open me again and say it once more.', { need: 'full-access' });
    if (!machine) { home = await desktop.os.homedir(); machine = (kind === 'win' ? createWin : createMac)(R, desktop, home); ctx.home = home; }
    if (s === 'prompt') shell.after(); if (!calls) { calls = await callsData(); ctx.steps = calls; }
  }
  const ctx = { machine: M, desktop, people, later, store, steps: calls, home, now, ready, chatId, pause: o.pause, show: shell.show, hide: shell.hide };
  jobs = createJobs(ctx);
  jobs.list.push({ name: 'computer_float', does: 'Keeps the JARVIS window small and on top of the other windows, or puts it back.', args: { on: 'yes or no: float' }, ask: 'never', team: 'apphands', check: [], step: 'Window', ms: 90000, hear: /\b(?:float|floating|stay on top|on top of)\b/i, run: (a) => shell.float(!!a.on) });
  const byName = new Map(jobs.list.map((j) => [j.name, j]));
  list = o.hands || await handsList(); if (list) for (const j of jobs.list) list.add(j);
  /** a question of a job goes to him, word for word; only his own yes goes on */
  async function settle(r) {
    for (let i = 0; i < 4 && r && r.pending && r.pending.commit; i++) { if (!ui.confirm) return r; const y = await ui.confirm({ title: 'On this computer', text: r.pending.text, yes: 'Yes', no: 'No' }); const p = r.pending; if (y === false || y == null) { const n = p.cancel ? await p.cancel() : null; return n && n.text ? n : { ok: true, text: 'Left alone.', say: 'Left alone.' }; } r = await p.commit(); } return r;
  }
  const tidy = (r) => (r ? { ok: r.ok !== false, links: [], from: 'This ' + (kind === 'win' ? 'PC' : 'Mac'), ...r, say: r.say || r.text } : r);
  /** his own sentence, before any AI. null = not for this computer */
  async function hear(text, op = {}) {
    if (text === 'toggle' && op.quiet) return tidy(await byName.get('computer_music').run({ do: 'toggle' }, { said: 'play or pause the music' })); const s = String(text || '').trim();
    if (/^(?:hey |ok )?(?:jarvis,? )?(?:what can you do (?:on|with) (?:my|this) (?:mac|pc|computer|laptop)|what can your hands do)\??$/i.test(s)) return tidy({ text: 'On this computer you can say:\n' + HELP.map(([a, b]) => `- "${a}"${b ? ': ' + b : ''}`).join('\n'), say: 'Here is what I can do on this computer.' });
    let j = null; const f = /^(?:jarvis,? )?(?:(float|stay on top|float over (?:my|the) windows)|(?:stop floating|normal window|don'?t stay on top))$/i.exec(s); if (f) j = { name: 'computer_float', args: { on: !!f[1] } }; if (!j) j = read(s); if (!j) return null;
    if (j.soft) { try { await ready(); } catch (e) { return tidy({ ok: false, text: e.say || 'That did not work on this computer.' }); } if (!await jobs.knows(j.args.what)) return null; }
    const e = { said: s, before: op.before || '', by: 'him', signal: op.signal, step: op.onStep ? (w) => op.onStep({ text: w, kind: 'do' }) : undefined }, job = byName.get(j.name);
    let r; if (list) r = await list.run(j.name, j.args, e); else if (job.ask === 'first') { const t = job.will(j.args) + '. Shall I?'; r = { text: t, pending: { text: t, commit: () => job.run(j.args, e) } }; } else r = await job.run(j.args, e);
    return tidy(await settle(r));
  }
  const H = { ...base, state: 'installed', button: '', kind, hear, settle, install: async () => 'installed', missing: () => '', jobs: jobs.list, people, later, shell,
    onSummon: (fn) => { summoned.push(fn); }, get keys() { return shell.keys; },
    /** his click on "On this computer": ask for what is open, or show the switches when he said no before */
    async allow() { const before = await desktop.permissions.state().catch(() => ({})); let p = before; if (Object.values(before).includes('prompt')) p = await desktop.permissions.request().catch(() => before); else if (Object.values(before).includes('denied')) { await desktop.permissions.manage().catch(() => {}); p = await desktop.permissions.state().catch(() => before); } await shell.after(); await note(); if (ui.panels) ui.panels(); return p['full-access'] === 'granted'; } };
  async function note() { const p = await desktop.permissions.state().catch(() => ({})); H.allowed = p['full-access'] === 'granted'; H.note = H.allowed ? '' : p['full-access'] === 'denied' ? 'You told me not to use this computer. Tap "On this computer" to change that.' : 'Tap "On this computer" once and I can open, call, play and write things here.'; return H.note; }
  await note(); H.started = shell.start().then(() => later.look()).catch(() => {}); return H;
}
