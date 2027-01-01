// JARVIS and Discord on a Mac. Fixed text: osascript -l JavaScript -e <this file> '<json>'. It opens one chat in his own Discord app, makes sure whose chat it is, and presses what he would press himself.
// in   { job: "call" | "video" | "open" | "hangup" | "answer" | "decline" | "mute" | "deafen", url, find, expect: [names], anyway, keys: { call, ... }, buttons: { call: [...], hangup: [...] }, wait: { ... } }
// out  { ok, state, why, title }    state: open | rings | pressed | over       why: address | app | permission | front | who | busy | nobutton
// No login, no password, no typed message: a key goes down only while Discord is in front and its title names the right person.
function run(a) {
  ObjC.import('AppKit');
  const g = JSON.parse(a[0]), S = Application('System Events'), C = Application.currentApplication(), W = Object.assign({ start: 25000, chat: 9000, still: 500, rings: 6000, look: 7000 }, g.wait || {}); C.includeStandardAdditions = true;
  const say = (o) => JSON.stringify(o), no = (why, more) => say(Object.assign({ ok: false, why: why }, more || {})), nap = (ms) => delay(ms / 1000), denied = (e) => /-1719|-25211|-1743|assistive|not authori[sz]ed/i.test(String(e));
  const IDS = ['com.hnc.Discord', 'com.hnc.DiscordPTB', 'com.hnc.DiscordCanary'], plain = (s) => String(s || '').normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
  const url = String(g.url || ''), find = String(g.find || ''); if (url && !/^discord:\/\/-\/channels\/@me\/\d{15,22}$/.test(url)) return no('address'); if (find && !/^[\w.# -]{2,40}$/.test(find)) return no('address');
  const want = (g.expect || []).map(plain).filter(Boolean), job = String(g.job || 'open'), chat = /^(?:call|video|open)$/.test(job); if (chat && !url && !find) return no('address');
  const proc = () => { for (const id of IDS) { const L = S.applicationProcesses.whose({ bundleIdentifier: id })(); if (L.length) return L[0]; } return null; };
  // "(3) @Nova_7 - Discord", "Discord | @Nova_7", "• Discord | Friends" -> Nova_7, Nova_7, Friends
  const bare = (t) => String(t || '').replace(/^[\s•*]*(?:\(\d+\+?\)\s*)?/, '').replace(/\s*[-|–]\s*Discord(?: PTB| Canary)?\s*$/i, '').replace(/^Discord(?: PTB| Canary)?\s*[|–-]\s*/i, '').replace(/^[\s•]*(?:\(\d+\+?\)\s*)?@?/, '').replace(/^Discord(?: PTB| Canary)?(?: Updater)?$/i, '').trim();
  const title = (p) => { const L = p.windows(); for (const w of L) { const t = w.name(); if (t && !/updater/i.test(t)) return String(t); } return ''; }, front = (p) => { try { return !!p.frontmost(); } catch (e) { if (denied(e)) throw e; return false; } };
  // does Discord use the sound or the microphone now? macOS lists it under "stay awake"; nothing is read from Discord itself
  const sound = () => { try { const pids = C.doShellScript("/usr/bin/pgrep -f '/Discord[^/]*\\.app/Contents/' || true").split(/\s+/).filter(Boolean), t = C.doShellScript('/usr/bin/pmset -g assertions'); return pids.reduce((n, p) => n + (t.match(new RegExp('(?:Created for PID: ' + p + '\\b|\\bpid ' + p + '\\(.*(?:audio|WebRTC|Electron))', 'gi')) || []).length, 0); } catch (e) { return -1; } };
  const press = (k) => { const m = String(k).toLowerCase().split('+'), key = m.pop(), using = m.map((x) => ({ cmd: 'command down', ctrl: 'control down', shift: 'shift down', alt: 'option down' })[x]).filter(Boolean); if (key === 'enter') S.keyCode(36, { using: using }); else if (key === 'esc') S.keyCode(53, { using: using }); else S.keystroke(key, { using: using }); };
  // a button by its name (Electron apps show their buttons after AXManualAccessibility; slow, so only for a few seconds)
  const button = (p, names) => { const N = (names || []).map(plain); if (!N.length) return null; try { p.attributes.byName('AXManualAccessibility').value = true; nap(400); } catch (e) { /* older macOS */ } const end = Date.now() + W.look; try { for (const w of p.windows()) for (const e of w.entireContents()) { if (Date.now() > end) return null; try { if (String(e.role()) === 'AXButton' && N.indexOf(plain(e.description() || e.title() || e.name())) >= 0) return e; } catch (x) { /* gone */ } } } catch (x) { if (denied(x)) throw x; } return null; };
  try {
    let p = proc(); const had = !!p;
    if (!p || url) {
      if (!chat) return no('app'); const ws = $.NSWorkspace.sharedWorkspace; if (!IDS.some((id) => !ws.URLForApplicationWithBundleIdentifier(id).isNil())) return no('app');
      ws.openURL($.NSURL.URLWithString(url || 'discord://-/channels/@me'));
    }
    const end = Date.now() + (had ? W.chat : W.start); let t = '', same = 0;
    if (!chat) { p.frontmost = true; nap(300); if (!front(p)) return no('front'); }
    else {
      while (Date.now() < end) { p = proc(); if (p) { if (!front(p)) p.frontmost = true; else if (title(p)) break; } nap(150); }
      if (!p || !front(p)) return no(p ? 'front' : 'app'); if (!had) nap(1500);
      if (!url) { press('cmd+k'); nap(350); if (!front(p)) return no('front'); S.keystroke('@' + find); nap(900); if (!front(p)) return no('front'); press('enter'); }
      // the title has to name him and stand still
      const until = Date.now() + (had ? W.chat : W.start) / 2; while (Date.now() < until) { const n = bare(title(p)); if (n && n === t) { same += 150; if (same >= W.still && (!want.length || want.indexOf(plain(n)) >= 0)) break; } else { t = n; same = 0; } nap(150); }
      if (job === 'open') return say({ ok: true, state: 'open', title: t }); if (want.indexOf(plain(t)) < 0 && !(g.anyway && url)) return no('who', { title: t });
    }
    const before = sound(); if (/^(?:call|video)$/.test(job) && before > 0) { nap(900); if (sound() > 0) return no('busy', { title: t }); }
    const now = () => bare(title(p)); if (!front(p)) return no('front'); if (chat && now() !== t) return no('who', { title: now() });          // the last look, right before the key
    const key = (g.keys || {})[job], B = (g.buttons || {})[job];
    if (!/^(?:call|video)$/.test(job)) { if (key) { press(key); return say({ ok: true, state: 'pressed' }); } const b = button(p, B); if (!b) return no('nobutton'); b.actions.byName('AXPress').perform(); nap(900); return say({ ok: true, state: 'over' }); }
    const rings = (ms) => { const z = Date.now() + ms; while (Date.now() < z) { if (sound() > Math.max(0, before)) return true; nap(400); } return false; };
    if (key) { press(key); if (rings(W.rings)) return say({ ok: true, state: 'rings', title: t }); }
    // nothing to hear: press the phone button itself, but only if it still says "start", so nobody is rung twice
    if (front(p) && now() === t) { const over = button(p, (g.buttons || {}).hangup); if (over) return say({ ok: true, state: 'rings', title: t }); const b = button(p, B); if (b && front(p) && now() === t && sound() <= Math.max(0, before)) { b.actions.byName('AXPress').perform(); return say({ ok: true, state: rings(W.rings) ? 'rings' : 'pressed', title: t }); } }
    return key ? say({ ok: true, state: 'pressed', title: t }) : no('nobutton', { title: t });
  } catch (e) { return no(denied(e) ? 'permission' : 'failed', { note: String(e).slice(0, 120) }); }
}
