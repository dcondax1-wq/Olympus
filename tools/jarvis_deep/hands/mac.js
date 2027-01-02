/* His MacBook (APPHANDS): the fixed scripts and the jobs made of them. Values go in as arguments (run.js). JavaScript for Automation where it can be:
 * tests/test_p0101_apphands_mac.mjs runs these very texts against a pretend Mac. macOS asks him once for Automation (music, notes) and once for Accessibility (keys). */
import { Say, one } from './guard.js';
import { macStats } from './stats.js';
const KIT = `ObjC.import('AppKit');const W=()=>$.NSWorkspace.sharedWorkspace;const S=(x)=>{const v=ObjC.unwrap(x);return v==null?'':String(v)};`;
export const JS = {
  running: KIT + `function run(){const L=ObjC.unwrap(W().runningApplications).filter((a)=>Number(a.activationPolicy)===0).map((a)=>S(a.localizedName));const f=W().frontmostApplication;return JSON.stringify({apps:L,front:f.isNil()?'':S(f.localizedName)})}`,
  copy: KIT + `function run(a){const p=$.NSPasteboard.generalPasteboard;p.clearContents;return JSON.stringify({ok:!!p.setStringForType($(a[1]),$('public.utf8-plain-text'))})}`,
  trusted: `ObjC.import('ApplicationServices');ObjC.import('CoreGraphics');function run(){let s=null;try{s=!!$.CGPreflightScreenCaptureAccess()}catch(e){}return JSON.stringify({keys:!!$.AXIsProcessTrusted(),screen:s})}`,
  player: `function run(a){const A=Application(a[1]),w=a[2],on=A.running();if(!on&&w==='now')return JSON.stringify({on:false});
if(w==='toggle')A.playpause();if(w==='play')A.play();if(w==='pause'&&on)A.pause();if(w==='next')A.nextTrack();if(w==='previous'){A.previousTrack()}
delay(w==='now'?0:0.35);let t='',b='',s='';try{s=String(A.playerState());const c=A.currentTrack;t=c.name();b=c.artist()}catch(e){}return JSON.stringify({on:true,state:s,track:t,artist:b})}`,
  library: `function run(a){const M=Application('Music'),q=a[1].toLowerCase();const L=M.libraryPlaylists[0].tracks;let T=L.whose({artist:{_contains:a[1]}});if(!T.length)T=L.whose({name:{_contains:a[1]}});if(!T.length)return JSON.stringify({found:0});
const n=T.length;T[Math.floor(Math.random()*n)].play();delay(0.4);return JSON.stringify({found:n,track:M.currentTrack.name(),artist:M.currentTrack.artist()})}`,
  contacts: `function run(a){const C=Application('Contacts');const P=C.people.whose({name:{_contains:a[1]}})().slice(0,6);return JSON.stringify(P.map((p)=>({name:p.name(),phones:p.phones().map((x)=>x.value()),mails:p.emails().map((x)=>x.value())})))}`,
  reminder: `function run(a){const R=Application('Reminders'),p={name:a[1]};if(a[2]!=='0')p.remindMeDate=new Date(Number(a[2]));const r=R.Reminder(p);R.defaultList.reminders.push(r);return JSON.stringify({ok:true,list:R.defaultList.name()})}`,
  event: `function run(a){const C=Application('Calendar');const L=C.calendars.whose({writable:true})();if(!L.length)return JSON.stringify({ok:false});const c=L[0];const e=C.Event({summary:a[1],startDate:new Date(Number(a[2])),endDate:new Date(Number(a[3]))});c.events.push(e);return JSON.stringify({ok:true,list:c.name()})}`,
  lock: `ObjC.import('ApplicationServices');function run(){if(!$.AXIsProcessTrusted())return JSON.stringify({ok:false});Application('System Events').keyCode(12,{using:['command down','control down']});return JSON.stringify({ok:true})}`,
  /* a list of checked steps (steps.js). Before EVERY key it looks who is in front: the wrong window in front = nothing is pressed. */
  steps: `ObjC.import('AppKit');ObjC.import('ApplicationServices');
function run(a){const L=JSON.parse(a[1]),se=Application('System Events');let app='';const say=(ok,at)=>JSON.stringify({ok:ok,at:at,app:app});
const front=()=>{const f=se.applicationProcesses.whose({frontmost:true});return f.length?String(f[0].name()):''};
const till=(ms,f)=>{const end=Date.now()+ms;for(;;){if(f())return true;if(Date.now()>end)return false;delay(0.12)}};
const M={command:'command down',control:'control down',shift:'shift down',option:'option down'};
if(!$.AXIsProcessTrusted())return say(false,'accessibility');
for(const s of L){
if(s.do==='wait')delay(s.ms/1000);
else if(s.do==='here')app=s.app;
else if(s.do==='front'){app=s.app;if(!$.NSWorkspace.sharedWorkspace.launchApplication($(app)))return say(false,'app');if(!till(s.ms,()=>front()===app))return say(false,'front')}
else{if(front()!==app)return say(false,'front');
if(s.do==='type')se.keystroke(s.text);
else if(s.do==='key'){const o=s.mods.length?{using:s.mods.map((m)=>M[m])}:{};if(s.code!=null)se.keyCode(s.code,o);else se.keystroke(s.key,o)}}}
return say(true,'')}`,
  /* Safari runs from another folder than the one it stands in: the same file name counts too */
  /* windows (more.js): [{ path | id | pid, name, at: [x, y, w, h] as parts of the screen | x, y, w, h with abs, min, front }]. The app is found by its own file, never by a name that looks alike */
  place: `ObjC.import('AppKit');ObjC.import('ApplicationServices');
function run(a){const L=JSON.parse(a[1]),se=Application('System Events'),S=(x)=>{const v=ObjC.unwrap(x);return v==null?'':String(v)};const was=[],names=[];
const nap=(s)=>{$.NSRunLoop.currentRunLoop.runUntilDate($.NSDate.dateWithTimeIntervalSinceNow(s))};
const say=(ok,at,app)=>JSON.stringify({ok:ok,at:at,app:app||'',was:was,names:names});
if(!$.AXIsProcessTrusted())return say(false,'accessibility');
const f=$.NSScreen.screens.objectAtIndex(0).frame,v=$.NSScreen.mainScreen.visibleFrame,B={x:v.origin.x,y:f.size.height-v.origin.y-v.size.height,w:v.size.width,h:v.size.height};
const pid=(g)=>{if(g.pid)return g.pid;if(g.front){const p=$.NSWorkspace.sharedWorkspace.frontmostApplication;return p.isNil()?0:Number(p.processIdentifier)}const R=ObjC.unwrap($.NSWorkspace.sharedWorkspace.runningApplications);const last=(x)=>String(x||'').split('/').pop();for(const same of [(x)=>x===g.path,(x)=>!!g.path&&last(x)===last(g.path)])for(const p of R){if(g.id?S(p.bundleIdentifier)===g.id:same(S(p.bundleURL.path)))return Number(p.processIdentifier)}return 0};
for(const g of L){let w=null,p=null,n=0;const end=Date.now()+(g.front||g.abs?800:9000);
for(;;){n=pid(g);if(n){const P=se.applicationProcesses.whose({unixId:n});if(P.length){p=P[0];let W=[];try{W=p.windows()}catch(e){if(Date.now()>end)throw e}for(const x of W){let k='';try{k=String(x.subrole())}catch(e){}if(k==='AXStandardWindow'){w=x;break}}if(!w&&W.length)w=W[0]}}if(w||Date.now()>end)break;nap(0.2)}
if(!w)return say(false,g.front?'front':'window',g.name);const nm=String(p.name());if(g.front&&/^(Claude|JARVIS.*|Electron|Terminal|iTerm2?)$/i.test(nm))return say(false,'front',nm);
const q=w.position(),z=w.size();names.push(nm);was.push({pid:n,name:nm,x:q[0],y:q[1],w:z[0],h:z[1]});
if(g.min){w.attributes.byName('AXMinimized').value=true;continue}try{w.attributes.byName('AXMinimized').value=false}catch(e){}
const r=g.abs?g:{x:Math.round(B.x+B.w*g.at[0]),y:Math.round(B.y+B.h*g.at[1]),w:Math.round(B.w*g.at[2]),h:Math.round(B.h*g.at[3])};w.position=[r.x,r.y];w.size=[r.w,r.h];w.position=[r.x,r.y];p.frontmost=true}
return say(true,'')}`,
  /* the list of running apps changes only while the run loop turns (nap), a plain delay would look at the old one. Asked the normal way, like Command Q: an app with unsaved work shows its question and stays */
  close: KIT + `function run(a){const nap=(s)=>{$.NSRunLoop.currentRunLoop.runUntilDate($.NSDate.dateWithTimeIntervalSinceNow(s))};const L=()=>ObjC.unwrap(W().runningApplications).filter((x)=>Number(x.activationPolicy)===0&&S(x.localizedName)===a[1]);for(const x of L())x.terminate;const end=Date.now()+3000;while(L().length&&Date.now()<end)nap(0.15);return JSON.stringify({gone:!L().length})}`,
  hideAll: KIT + `function run(){for(const x of ObjC.unwrap(W().runningApplications))if(Number(x.activationPolicy)===0&&!/^(Claude|JARVIS.*|Electron)$/i.test(S(x.localizedName)))x.hide;return JSON.stringify({ok:true})}`,
  dark: `function run(a){Application('System Events').appearancePreferences.darkMode=a[1]==='1';return JSON.stringify({ok:true})}`,
};
export const AS = {
  note: 'on run a\ntell application "Notes"\nactivate\nmake new note with properties {body:(item 2 of a)}\nend tell\nreturn "ok"\nend run',
  volume: 'on run a\nset w to item 2 of a\nif w is "mute" then\nset volume with output muted\nelse if w is "unmute" then\nset volume without output muted\nelse if w is not "now" then\nset volume output volume (w as integer)\nset volume without output muted\nend if\nreturn (output volume of (get volume settings)) as text\nend run',
};
const html = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\n/g, '<br>');
/** the pages of System Settings (macOS 13 and later). A name a later macOS does not know opens Settings on its first page */
const PAGE = { wifi: 'com.apple.wifi-settings-extension', network: 'com.apple.Network-Settings.extension', bluetooth: 'com.apple.BluetoothSettings', sound: 'com.apple.Sound-Settings.extension', display: 'com.apple.Displays-Settings.extension', battery: 'com.apple.Battery-Settings.extension', notifications: 'com.apple.Notifications-Settings.extension', focus: 'com.apple.Focus-Settings.extension', wallpaper: 'com.apple.Wallpaper-Settings.extension', appearance: 'com.apple.Appearance-Settings.extension', keyboard: 'com.apple.Keyboard-Settings.extension', mouse: 'com.apple.Mouse-Settings.extension', trackpad: 'com.apple.Trackpad-Settings.extension', printers: 'com.apple.Print-Scan-Settings.extension', storage: 'com.apple.settings.Storage', update: 'com.apple.Software-Update-Settings.extension' };
const PANE = { accessibility: 'Privacy_Accessibility', screen: 'Privacy_ScreenCapture', automation: 'Privacy_Automation' };

export function createMac(R, desktop, home) {
  const open = (...a) => R.program('open', a);
  const link = (u) => open(u);
  let list = null;
  async function apps() {
    if (list) return list; const seen = new Map();
    for (const d of ['/Applications', home + '/Applications', '/System/Applications', '/System/Applications/Utilities', '/Applications/Utilities']) for (const e of await desktop.fs.readdir(d).catch(() => [])) if (/\.app$/.test(e.name)) { const n = e.name.slice(0, -4); if (!seen.has(n)) seen.set(n, { name: n, path: d + '/' + e.name }); }
    for (const [n, id] of [['Safari', 'com.apple.Safari'], ['Finder', 'com.apple.finder']]) if (!seen.has(n)) seen.set(n, { name: n, id });
    list = [...seen.values()]; setTimeout(() => { list = null; }, 600000).unref?.(); return list;
  }
  const vol = async (w) => Number(await R.osa(AS.volume, [w]));
  return {
    kind: 'mac', word: 'Mac', apps, link,
    openApp: (a) => (a.id ? open('-b', a.id) : open('-a', a.path)),
    openFolder: (p) => open(p),
    /** a page in the browser he named */
    linkIn: (u, a) => open(...(a.id ? ['-b', a.id] : ['-a', a.path]), u),
    place: (L) => R.jxa(JS.place, [JSON.stringify(L.map(({ path, id, pid, name, at, x, y, w, h, abs, min, front }) => ({ path, id, pid, name, at, x, y, w, h, abs, min, front })))], { wait: 45000, app: 'System Events' }),
    close: (name) => R.jxa(JS.close, [name]),
    hideAll: () => R.jxa(JS.hideAll, []),
    dark: (on) => R.jxa(JS.dark, [on ? '1' : '0'], { app: 'System Events' }),
    settings: (k) => open('x-apple.systempreferences:' + PAGE[k]),
    running: () => R.jxa(JS.running, []),
    volume: vol,
    player: (app, what) => R.jxa(JS.player, [app, what], { app }),
    /** his own library first; Spotify has no door for a search, so its own search box is used (jobs.js) */
    library: (q) => R.jxa(JS.library, [q], { app: 'Music', wait: 20000 }),
    async shot(file) { const t = await R.jxa(JS.trusted, []).catch(() => ({ screen: null })); await R.program('screencapture', ['-x', '-m', '-t', 'jpg', file]); if (t.screen === false) throw new Say('Your Mac only shows me the wallpaper: System Settings, Privacy & Security, Screen & System Audio Recording, turn on JARVIS (or Claude).', { need: 'screen' }); },
    /* inside the files too: Spotlight's own index, his words as one plain argument (guard.js query: letters, numbers, space, dot, line) */
    async about(q) { return (await R.program('mdfind', ['-onlyin', home, q], { wait: 15000 })).split('\n').filter(Boolean).slice(0, 400); },
    async find(q) { return (await R.program('mdfind', ['-onlyin', home, '-name', q], { wait: 12000 })).split('\n').filter(Boolean).slice(0, 400); },
    note: (t) => R.osa(AS.note, [html(t)], { app: 'Notes' }).then(() => 'Notes'),
    remind: (t, ms) => R.jxa(JS.reminder, [t, ms || 0], { app: 'Reminders' }).then((r) => `Reminders${r.list ? ', ' + one(r.list, 40) : ''}`),
    async event(t, a, b) { const r = await R.jxa(JS.event, [t, a, b], { app: 'Calendar' }); if (!r.ok) throw new Say('Calendar has no calendar I may write in.'); return `Calendar${r.list ? ', ' + one(r.list, 40) : ''}`; },
    async lock() { const r = await R.jxa(JS.lock, []).catch(() => ({ ok: false })); if (!r.ok) await R.program('pmset', ['displaysleepnow']); return r.ok; },
    copy: (t) => R.jxa(JS.copy, [t]),
    contacts: (q) => R.jxa(JS.contacts, [q], { app: 'Contacts' }),
    steps: (L, wait) => R.jxa(JS.steps, [JSON.stringify(L)], { wait: wait || 40000, app: 'that app' }),
    /** CALLS' own script, its own words; the question goes in as one argument */
    discord: (S, ask) => R.jxa(S.mac.script, [JSON.stringify({ keys: S.mac.keys, buttons: S.mac.buttons, wait: S.mac.wait, ...ask })], { bare: true, wait: S.mac.limit_ms, app: 'Discord' }),
    trusted: () => R.jxa(JS.trusted, []),
    async stats() { const q = (p) => p.catch(() => ''); const [top, vm, df, batt, total] = await Promise.all([q(R.program('top', ['-l', '2', '-n', '0', '-s', '1'])), q(R.program('vm', [])), q(R.program('df', ['-k', '/System/Volumes/Data'])), q(R.program('pmset', ['-g', 'batt'])), desktop.os.totalmem().catch(() => NaN)]); return macStats({ top, vm, df, batt, total }); },
    pane: (w) => open('x-apple.systempreferences:com.apple.preference.security?' + (PANE[w] || PANE.accessibility)),
    facetime: (to, video) => link((video ? 'facetime://' : 'facetime-audio://') + encodeURIComponent(to).replace(/%2B/g, '+').replace(/%40/g, '@')),
    message: (to, text) => link('sms:' + to + '&body=' + encodeURIComponent(text)),
    tel: (to) => link('tel:' + to),
  };
}
