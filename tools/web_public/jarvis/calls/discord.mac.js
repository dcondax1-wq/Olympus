// JARVIS and Discord on a Mac. Fixed text: osascript -l JavaScript -e <this file> '<json>'. It opens one chat in his own Discord app, makes sure whose chat it is, and presses what he would press himself.
// in   { job: "call" | "video" | "open" | "hangup" | "answer" | "decline" | "mute" | "deafen", url, find, expect: [names], anyway, keys: { call, ... }, buttons: { call: [...], hangup: [...] }, wait: { ... } }
// out  { ok, state, why, title }    state: open | rings | pressed | over       why: address | app | permission | front | who | busy | nobutton | search | draft | failed
// No login, no password, no typed message: a key goes down only while Discord is in front and its title names the right person.
function run(a) {
  ObjC.import('AppKit');
  const g = JSON.parse(a[0]), S = Application('System Events'), C = Application.currentApplication(), W = Object.assign({ start: 25000, chat: 9000, still: 500, rings: 6000, look: 7000 }, g.wait || {}); C.includeStandardAdditions = true;
  const say = (o) => JSON.stringify(o), no = (why, more) => say(Object.assign({ ok: false, why: why }, more || {})), nap = (ms) => delay(ms / 1000), denied = (e) => /-1719|-25211|-1743|assistive|not authori[sz]ed|not allowed to send keystrokes/i.test(String(e)) || [-25211, -1743, 1002].indexOf(e && e.errorNumber) >= 0;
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
  // Electron shows its fields and buttons only after somebody asks for AXManualAccessibility: once the way macOS has for it, once the short way
  const wake = (p) => { try { ObjC.bindFunction('AXUIElementCreateApplication', ['id', ['unsigned int']]); ObjC.bindFunction('AXUIElementSetAttributeValue', ['int', ['id', 'id', 'id']]); $.AXUIElementSetAttributeValue($.AXUIElementCreateApplication(p.unixId()), $('AXManualAccessibility'), $.NSNumber.numberWithBool(true)); } catch (e) { /* the short way */ } try { p.attributes.byName('AXManualAccessibility').value = true; } catch (e) { /* refused there */ } };
  const focus = (p) => { try { return p.attributes.byName('AXFocusedUIElement').value(); } catch (e) { if (denied(e)) throw e; return null; } };
  // Discord's search is a one-line field; the place for a message is an AXTextArea. Without this a name and Enter could land in the open chat
  const search = (p, ms) => { const z = Date.now() + ms; do { let r = ''; try { r = String(focus(p).role()); } catch (e) { if (denied(e)) throw e; } if (/^AX(?:TextField|ComboBox)$/.test(r)) return true; nap(150); } while (Date.now() < z); return false; };
  const draft = (p) => { try { const f = focus(p); return String(f.role()) === 'AXTextArea' && !!String(f.value() || '').replace(/[\s\uFEFF\u200B]/g, ''); } catch (e) { if (denied(e)) throw e; return false; } };
  // a button by its name: the button, null = Discord shows its buttons and this one is not there, undefined = ran out of time, so nobody knows
  const button = (p, names) => {
    const N = (names || []).map(plain), z = Date.now() + W.look; if (!N.length) return null; wake(p);
    while (Date.now() < z) {
      let seen = 0; const Q = []; for (const w of p.windows()) Q.push(w);
      while (Q.length) {
        if (Date.now() > z) return undefined; let U, R, D, H; try { U = Q.shift().uiElements; R = U.role(); D = U.description(); H = U.title(); } catch (x) { if (denied(x)) throw x; continue; }
        for (let k = 0; k < R.length; k++) if (R[k] === 'AXButton') { seen++; if (N.indexOf(plain(D[k])) >= 0 || N.indexOf(plain(H[k])) >= 0) return U[k]; } else if (!/^AX(?:StaticText|Image)$/.test(R[k])) Q.push(U[k]);
      }
      if (seen > 5) return null; nap(400);
    }
    return undefined;
  };
  let sent = false, t = '';
  try {
    let p = proc(); const had = !!p, was = had && chat ? bare(title(p)) : '';
    if (!p || url) {
      if (!chat) return no('app'); const ws = $.NSWorkspace.sharedWorkspace; if (!IDS.some((id) => !ws.URLForApplicationWithBundleIdentifier(id).isNil())) return no('app');
      ws.openURL($.NSURL.URLWithString(url || 'discord://-/channels/@me'));
    }
    const end = Date.now() + (had ? W.chat : W.start); let same = 0;
    if (!chat) { p.frontmost = true; nap(300); if (!front(p)) return no('front'); }
    else {
      while (Date.now() < end) { p = proc(); if (p) { if (!front(p)) p.frontmost = true; else if (title(p)) break; } nap(150); }
      if (!p || !front(p)) return no(p ? 'front' : 'app'); if (!had) nap(1500);
      if (!url) { wake(p); press('cmd+k'); const open = search(p, 2000); if (!front(p)) return no('front'); if (!open) return no('search'); S.keystroke('@' + find); nap(900); const still = search(p, 1); if (!front(p)) return no('front'); if (!still) return no('search'); press('enter'); }
      if (had && want.indexOf(plain(was)) >= 0) nap(W.still * 6);          // somebody with the same name was open before: give the right chat time to come
      // the title has to name him and stand still
      const until = Date.now() + (had ? W.chat : W.start) / 2; while (Date.now() < until) { const n = bare(title(p)); if (n && n === t) { same += 150; if (same >= W.still && (!want.length || want.indexOf(plain(n)) >= 0)) break; } else { t = n; same = 0; } nap(150); }
      if (job === 'open') return say({ ok: true, state: 'open', title: t }); if (want.indexOf(plain(t)) < 0 && !(g.anyway && url && !t)) return no('who', { title: t });
    }
    const before = sound(); if (/^(?:call|video)$/.test(job) && before > 0) { nap(900); if (sound() > 0) return no('busy', { title: t }); }
    const now = () => bare(title(p)); if (/^(?:answer|decline)$/.test(job) && draft(p)) return no('draft'); if (chat && now() !== t) return no('who', { title: now() }); if (!front(p)) return no('front');          // the last look, right before the key
    const key = (g.keys || {})[job], B = (g.buttons || {})[job];
    if (!/^(?:call|video)$/.test(job)) { if (key) { press(key); return say({ ok: true, state: 'pressed' }); } const b = button(p, B); if (!b) return no('nobutton'); b.actions.byName('AXPress').perform(); nap(900); return say({ ok: true, state: 'over' }); }
    const rings = (ms) => { const z = Date.now() + ms; while (Date.now() < z) { if (sound() > Math.max(0, before)) return true; nap(400); } return false; };
    if (key) { sent = true; press(key); if (rings(W.rings)) return say({ ok: true, state: 'rings', title: t }); }
    // nothing to hear: press the phone button itself, but only if it still says "start", so nobody is rung twice
    if (now() === t && front(p)) { const over = button(p, (g.buttons || {}).hangup); if (over) return say({ ok: true, state: 'rings', title: t }); const b = button(p, B); if (b && (over === null || !key) && sound() <= Math.max(0, before) && now() === t && front(p)) { sent = true; b.actions.byName('AXPress').perform(); return say({ ok: true, state: rings(W.rings) ? 'rings' : 'pressed', title: t }); } }
    return key ? say({ ok: true, state: 'pressed', title: t }) : no('nobutton', { title: t });
  } catch (e) { if (sent) return say({ ok: true, state: 'pressed', title: t }); return no(denied(e) ? 'permission' : 'failed', { note: String(e).slice(0, 120) }); }
}
