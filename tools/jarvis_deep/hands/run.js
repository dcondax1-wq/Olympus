/* The one door to his computer's programs (APPHANDS). Nothing else in this folder holds `desktop.childProcess`.
 * Only the programs of PROGRAMS, each with an argument LIST (never a shell, never `exec`, never a terminal). Scripts are fixed texts from mac.js / win.js:
 * a value never becomes part of a script. Mac: it is an argument of osascript. Windows: one base64 word (letters, digits, + / =) that the fixed script opens. */
import { Say } from './guard.js';
const PROGRAMS = { osascript: '/usr/bin/osascript', open: '/usr/bin/open', mdfind: '/usr/bin/mdfind', screencapture: '/usr/sbin/screencapture', pmset: '/usr/bin/pmset', top: '/usr/bin/top', vm: '/usr/bin/vm_stat', df: '/bin/df', powershell: 'powershell.exe', lock: 'rundll32.exe' };
const MAX = 400000;
export const b64 = (o) => { const u = new TextEncoder().encode(JSON.stringify(o)); let s = ''; for (const c of u) s += String.fromCharCode(c); return btoa(s); };
/** what the system said -> one plain line */
export function whyNot(text, app) {
  const t = String(text || '');
  if (/-1743|not authori[sz]ed to send apple events/i.test(t)) return new Say(`Your Mac has not let me control ${app || 'that app'} yet: System Settings, Privacy & Security, Automation.`, { need: 'automation' });
  if (/\b1002\b|-25211|-1719|not allowed (?:to send keystrokes|assistive access)/i.test(t)) return new Say('I need Accessibility for that: System Settings, Privacy & Security, Accessibility, turn on JARVIS (or Claude).', { need: 'accessibility' });
  if (/-600|-1728.*application|can.t get application|Application can.t be found|-2700.*not (?:running|found)/i.test(t)) return new Say(`I cannot find ${app || 'that app'} on this computer.`, { need: 'app' });
  if (/^EPERM/.test(t)) return new Say('You have not let me use this computer yet. Tap "On this computer" and allow it.', { need: 'full-access' });
  if (/^ENOTSUP/.test(t)) return new Say('Open my window first, then say it again.', { need: 'window' });
  if (/^(?:ENOSYS|ENOENT)/.test(t)) return new Say('This computer does not let me do that.', { need: 'system' });
  if (/^EAGAIN/.test(t)) return new Say('I have too much running at once. Try again in a moment.');
  return new Say('That did not work on this computer.', { detail: t.slice(0, 200) });
}
export function createRunner(desktop, o = {}) {
  const log = o.log || (() => {});
  function program(name, args, opt = {}) {
    const file = Object.hasOwn(PROGRAMS, name) && PROGRAMS[name]; if (!file) return Promise.reject(new Say('That program is not one of mine.'));
    const A = (args || []).map(String); if (A.some((x) => x.includes('\u0000'))) return Promise.reject(new Say('That did not work on this computer.'));
    return new Promise((ok, no) => {
      let out = '', err = '', done = false, p = null; const end = (f, v) => { if (done) return; done = true; clearTimeout(t); f(v); };
      const t = setTimeout(() => { try { if (p) p.kill().catch(() => {}); } catch (e) { /* gone */ } end(no, new Say(opt.slow || 'This computer took too long.', { late: true })); }, opt.wait || 15000);
      try { p = desktop.childProcess.spawn(file, A, opt.cwd ? { cwd: opt.cwd } : {}); } catch (e) { return end(no, whyNot(e && e.message, opt.app)); }
      p.stdout.on('data', (c) => { if (out.length < MAX) out += c; }); p.stderr.on('data', (c) => { if (err.length < 8000) err += c; });
      p.on('error', (e) => end(no, whyNot(e && e.message, opt.app)));
      p.on('close', (code) => { log(name, code); if (code === 0 || (opt.ok || []).includes(code)) end(ok, out); else end(no, whyNot(err || out, opt.app)); });
      try { Promise.resolve(p.stdin.end()).catch(() => {}); } catch (e) { /* no stdin */ }
    });
  }
  /** a fixed AppleScript, or a fixed JavaScript for Automation with js: true. 'go' stands first, so a value that starts with a dash is never an option (bare: CALLS' script, its one value is JSON and starts with a brace). */
  const osa = (script, values, opt = {}) => program('osascript', [...(opt.js ? ['-l', 'JavaScript'] : []), '-e', script, ...(opt.bare ? [] : ['go']), ...(values || []).map(String)], opt).then((s) => s.replace(/\n$/, ''));
  const json = async (p) => { const s = await p; try { return JSON.parse(s.slice(s.search(/[[{]/))); } catch (e) { throw new Say('This computer gave no clear answer.', { detail: String(s).slice(0, 200) }); } };
  const ps = (script, data, opt = {}) => program('powershell', ['-NoLogo', '-NoProfile', '-NonInteractive', '-InputFormat', 'None', '-WindowStyle', 'Hidden', '-Command', "$b='" + b64(data || {}) + "'\n" + script], { wait: 25000, ...opt });
  return { program, osa, jxa: (s, v, opt) => json(osa(s, v, { ...opt, js: true })), ps: (s, d, opt) => json(ps(s, d, opt)) };
}
