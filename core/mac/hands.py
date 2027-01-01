"""The one place that reaches into other programs of the Mac: windows, displays, what he marked, the clipboard, the player, the sound, the battery, running programs.
Every tool asks `hands.H`; a test puts a pretend Mac there (tests/pretend_mac.py). Fixed scripts only: what changes goes in as an argument, never into the script's text.
macOS asks him once: Accessibility (windows, marked text) and Automation (the player). A no is said in one sentence with the place to change it."""
import base64, ctypes, datetime as dt, json, os, pathlib, plistlib, re, subprocess, time
from .. import store, tools_mac as m
from ..tools import Refused

ASK = "macOS does not let me press keys or move windows yet. Say: allow yourself to control my Mac, and I open the right page of Settings. It is Privacy & Security, Accessibility, and the switch is yours."
AUTO = "macOS does not let me speak to that app yet. System Settings, Privacy & Security, Automation: allow it for Python or Terminal, then say it again."
SE = "const S=Application('System Events');"
WINDOWS = SE + """function run(){const out=[];for(const p of S.applicationProcesses.whose({backgroundOnly:false})()){let W=[];try{W=p.windows()}catch(e){if(String(e).match(/1719|25211|assistive/))throw e}
const n=p.name(),f=p.frontmost();for(const w of W){try{const t=w.name()||'',a=w.position(),b=w.size();let k=false,d='';try{k=!!w.attributes.byName('AXMinimized').value()}catch(e){}try{d=String(w.attributes.byName('AXDocument').value()||'')}catch(e){}
out.push({app:n,title:t,x:a[0],y:a[1],w:b[0],h:b[1],min:k,doc:d,front:f})}catch(e){}}}return JSON.stringify(out)}"""
PLACE = SE + """function run(a){const R=[];for(const g of JSON.parse(a[0])){try{const p=S.applicationProcesses.byName(g.app),L=p.windows().filter(w=>(w.name()||'')===g.title),w=L[g.nth||0];if(!w){R.push(null);continue}
if(g.min!==undefined)w.attributes.byName('AXMinimized').value=!!g.min;if(g.w){w.position=[g.x,g.y];w.size=[g.w,g.h];w.position=[g.x,g.y]}
if(g.front){p.frontmost=true;w.actions.byName('AXRaise').perform()}const q=w.position(),s=w.size();R.push([q[0],q[1],s[0],s[1]])}catch(e){if(String(e).match(/1719|25211|assistive/))throw e;R.push(null)}}return JSON.stringify(R)}"""
SCREENS = "ObjC.import('AppKit');function run(){const S=$.NSScreen.screens,H=S.objectAtIndex(0).frame.size.height,out=[];for(let i=0;i<S.count;i++){const s=S.objectAtIndex(i),v=s.visibleFrame;out.push({name:ObjC.unwrap(s.localizedName),main:i===0,x:v.origin.x,y:H-v.origin.y-v.size.height,w:v.size.width,h:v.size.height})}return JSON.stringify(out)}"
OPENERS = "ObjC.import('AppKit');function run(a){const W=$.NSWorkspace.sharedWorkspace,u=$.NSURL.fileURLWithPath(a[0]),L=W.URLsForApplicationsToOpenURL(u),d=W.URLForApplicationToOpenURL(u),out=[];for(let i=0;i<L.count;i++)out.push(ObjC.unwrap(L.objectAtIndex(i).path));return JSON.stringify({all:out,first:d.isNil()?'':ObjC.unwrap(d.path)})}"
MARKED = SE + "function run(){const p=S.applicationProcesses.whose({frontmost:true})[0];let t='';try{t=p.attributes.byName('AXFocusedUIElement').value().attributes.byName('AXSelectedText').value()||''}catch(e){if(String(e).match(/1719|25211|assistive/))throw e}return JSON.stringify({app:p.name(),text:String(t)})}"
PARTS = SE + """function run(a){const g=JSON.parse(a[0]),W=S.applicationProcesses.byName(g.app).windows().filter(w=>!g.title||(w.name()||'')===g.title),w=W[0];if(!w)return 'null';const wp=w.position(),ws=w.size(),out=[],t0=Date.now();
for(const e of w.entireContents()){if(out.length>=300||Date.now()-t0>9000)break;try{const r=String(e.role());if(!/Button|TextField|TextArea|CheckBox|PopUp|Menu|Link|Tab|Slider|ComboBox|Radio/.test(r))continue;let id='';try{id=String(e.attributes.byName('AXIdentifier').value()||'')}catch(x){}
const n=String(e.name()||e.description()||e.title()||'');if(g.name!==undefined&&(n!==g.name||r!==g.role||id!==g.id))continue;const p=e.position(),s=e.size();out.push({role:r,name:n,id:id,x:p[0],y:p[1],w:s[0],h:s[1]})}catch(x){if(String(x).match(/1719|25211|assistive/))throw x}}
return JSON.stringify({window:{title:w.name()||'',x:wp[0],y:wp[1],w:ws[0],h:ws[1]},parts:out})}"""
# a frame round one control: a window that lets every click through, follows the place in the file, and is gone when the file is gone or after 12 seconds
LIGHT = """ObjC.import('AppKit');function run(a){const A=$.NSApplication.sharedApplication;A.setActivationPolicy(1);const H=$.NSScreen.screens.objectAtIndex(0).frame.size.height,read=()=>{const s=$.NSString.stringWithContentsOfFileEncodingError(a[0],4,null);return s.isNil()?null:JSON.parse(ObjC.unwrap(s))},
R=b=>$.NSMakeRect(b.x-5,H-b.y-b.h-5,b.w+10,b.h+10);let b=read();if(!b)return;const w=$.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer(R(b),0,2,false);w.opaque=false;w.backgroundColor=$.NSColor.clearColor;w.ignoresMouseEvents=true;w.level=25;w.collectionBehavior=1;const v=w.contentView;v.wantsLayer=true;
const l=v.layer;l.borderWidth=3;l.cornerRadius=9;l.borderColor=$.NSColor.colorWithSRGBRedGreenBlueAlpha(.72,.52,1,1).CGColor;w.orderFrontRegardless;const t0=Date.now();while(Date.now()-t0<12000){$.NSRunLoop.currentRunLoop.runUntilDate($.NSDate.dateWithTimeIntervalSinceNow(.12));const n=read();if(!n)break;w.setFrameDisplay(R(n),true)}w.close}"""
PLAYER = """function run(a){const out=[];for(const n of ['Music','Spotify']){const A=Application(n);if(!A.running())continue;const s=String(A.playerState());let t=null;try{const c=A.currentTrack;t={title:c.name(),artist:c.artist(),album:c.album(),long:n==='Spotify'?c.duration()/1000:c.duration()}}catch(e){}
if(a[0]&&(!a[1]||a[1]===n)){if(a[0]==='play')A.play();if(a[0]==='pause')A.pause();if(a[0]==='next')A.nextTrack();if(a[0]==='back')A.previousTrack()}out.push({app:n,state:a[0]?String(A.playerState()):s,was:s,track:t})}return JSON.stringify(out)}"""
FIND = """function run(a){const q=a[0].toLowerCase(),A=Application('Music');const N=A.playlists.name(),i=N.findIndex(n=>n.toLowerCase()===q),k=i<0?N.findIndex(n=>n.toLowerCase().includes(q)):i;
if(k>0){A.play(A.playlists[k]);return JSON.stringify('the playlist '+N[k])}const L=A.libraryPlaylists[0];let T=A.search(L,{for:a[0]});if(!T||!T.length)T=L.tracks.whose({genre:{_contains:a[0]}})();if(!T.length)return JSON.stringify('');
const t=T[Math.floor(Math.random()*Math.min(T.length,50))];A.play(t);return JSON.stringify(t.name()+' by '+t.artist())}"""
VOLUME = "function run(a){const C=Application.currentApplication();C.includeStandardAdditions=true;if(a[0]==='mute')C.setVolume(null,{outputMuted:a[1]==='1'});else if(a[0])C.setVolume(null,{outputVolume:Number(a[0])});const v=C.getVolumeSettings();return JSON.stringify({level:v.outputVolume,muted:v.outputMuted})}"
# his words, typed where the cursor stands: only into a text field, never into a password field, never into another program than the one he named, and no Return
TYPE = SE + """function run(a){const g=JSON.parse(a[0]),p=S.applicationProcesses.byName(g.app);p.frontmost=true;delay(0.4);let r='',s='';try{const e=p.attributes.byName('AXFocusedUIElement').value();r=String(e.attributes.byName('AXRole').value()||'');try{s=String(e.attributes.byName('AXSubrole').value()||'')}catch(x){}}catch(x){if(String(x).match(/1719|25211|assistive/))throw x}
if(s==='AXSecureTextField')return '"secure"';if(!/^AX(TextField|TextArea|ComboBox)$/.test(r))return '"nofield"';for(let i=0;i<g.text.length;i+=40){if(S.applicationProcesses.whose({frontmost:true})[0].name()!==g.app)return '"moved"';S.keystroke(g.text.slice(i,i+40))}return '"ok"'}"""
LOGINS = SE + "function run(){return JSON.stringify(S.loginItems().map(i=>({name:i.name(),path:i.path(),hidden:i.hidden()})))}"


RUNNING = "ObjC.import('AppKit');function run(){const L=$.NSWorkspace.sharedWorkspace.runningApplications,out=[];for(let i=0;i<L.count;i++){const a=L.objectAtIndex(i);if(a.activationPolicy===0||Number(a.activationPolicy)===0)out.push(ObjC.unwrap(a.localizedName))}return JSON.stringify(out)}"
# asked the normal way (what Command Q does): an app with unsaved work shows its question and stays
QUIT = "ObjC.import('AppKit');function run(a){const L=$.NSWorkspace.sharedWorkspace.runningApplications;let n=0;for(let i=0;i<L.count;i++){const x=L.objectAtIndex(i);if(Number(x.activationPolicy)===0&&ObjC.unwrap(x.localizedName)===a[0]){x.terminate;n++}}return JSON.stringify(n)}"
# the app in front and the name of its window: what he would read at the top of it
TOP = SE + "function run(){const p=S.applicationProcesses.whose({frontmost:true})[0];let t='';try{t=String(p.windows[0].name()||'')}catch(e){if(String(e).match(/1719|25211|assistive/))throw e}return JSON.stringify({app:p.name(),title:t})}"
# a few fixed keys in one app: it has to be in front before every single one, else nothing more is pressed. Which keys: Mac.KEYS, never a sentence
PRESS = SE + """function run(a){const g=JSON.parse(a[0]),p=S.applicationProcesses.byName(g.app),F=()=>S.applicationProcesses.whose({frontmost:true})[0].name();if(g.front){p.frontmost=true;delay(0.4)}
for(const s of g.steps){if(s.wait){delay(s.wait);continue}if(F()!==g.app)return '"moved"';const o=s.mod&&{using:s.mod.map(m=>m+' down')};if(s.text!==undefined)S.keystroke(s.text);else if(s.code!==undefined)o?S.keyCode(s.code,o):S.keyCode(s.code);else S.keystroke(s.key,o)}return '"ok"'}"""
PEOPLE = """function run(a){const q=a[0],L=Application('Contacts').people.whose({_or:[{name:{_contains:q}},{nickname:{_contains:q}}]})();
return JSON.stringify(L.slice(0,12).map(p=>({name:String(p.name()||''),nick:String(p.nickname()||''),phones:p.phones().map(x=>[String(x.label()||''),String(x.value()||'')]),mails:p.emails().map(x=>String(x.value()||''))})))}"""
NOTE = "function run(a){const N=Application('Notes'),n=N.Note({body:a[0]});N.defaultAccount.defaultFolder.notes.push(n);return JSON.stringify(String(n.name()||'x'))}"
REMIND = "function run(a){const g=JSON.parse(a[0]),R=Application('Reminders'),o={name:g.title};if(g.day)o.alldayDueDate=new Date(g.at*1000);else if(g.at){o.dueDate=new Date(g.at*1000);o.remindMeDate=o.dueDate}const l=R.defaultList;l.reminders.push(R.Reminder(o));return JSON.stringify(String(l.name()))}"
EVENT = """function run(a){const g=JSON.parse(a[0]),C=Application('Calendar'),L=C.calendars.whose({writable:true})(),c=L.find(x=>/^(home|personal|calendar|work)$/i.test(x.name()))||L[0];if(!c)return '""';
c.events.push(C.Event({summary:g.title,startDate:new Date(g.at*1000),endDate:new Date(g.end*1000),alldayEvent:!!g.day}));return JSON.stringify(String(c.name()))}"""
# the only links that may leave through reach(): one person, one app, nothing else. The words in them are his own, and he presses send
_to = r"(?:\+?[0-9]{5,16}|[\w.+-]{1,64}@[\w-]+(?:\.[\w-]+){1,4})"; _b = r"[\w.~%*'()-]{0,6000}"
LINKS = {"Discord": r"discord://-/channels/@me(?:/\d{15,22})?", "FaceTime": rf"facetime(?:-audio)?://{_to}", "the phone": r"tel://\+?[0-9]{5,16}", "Messages": rf"sms:{_to}?(?:&body={_b})?", "WhatsApp": rf"whatsapp://send\?(?:phone=\d{{5,16}})?&?(?:text={_b})?", "Telegram": r"tg://resolve\?(?:domain=\w{4,32}|phone=\d{5,16})",
         "Signal": r"sgnl://signal\.me/#p/\+\d{5,16}", "Zoom": r"zoommtg://(?:[\w-]+\.)?zoom\.us/join\?confno=\d{9,12}(?:&pwd=[\w.-]{1,64})?", "Mail": rf"mailto:{_to}?\?(?:subject={_b}&)?body={_b}", "Spotify": rf"spotify:search:{_b}"}
JOIN = "ObjC.import('Quartz');function run(a){const u=p=>$.NSURL.fileURLWithPath(p),out=$.PDFDocument.alloc.init;for(const p of a.slice(1)){const d=$.PDFDocument.alloc.initWithURL(u(p));if(d.isNil()||d.isLocked)return 'false';for(let i=0;i<d.pageCount;i++)out.insertPageAtIndex(d.pageAtIndex(i),out.pageCount)}return JSON.stringify(!!out.writeToURL(u(a[0])))}"


class Mac:
    """the real one"""
    @property
    def on(self): return m.MAC
    def _js(self, script, *args, wait=20):
        try: r = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", script, *(" " + a if a.startswith("-") else a for a in map(str, args))], capture_output=True, text=True, timeout=wait, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired): raise Refused("The Mac did not answer in time. Try once more.", "failed") from None
        if r.returncode:
            if re.search(r"-1719|-25211|assistive", r.stderr): raise Refused(ASK, "not_ready")
            if re.search(r"-1743|not authori[sz]ed", r.stderr, re.I): raise Refused(AUTO, "not_ready")
            raise Refused("The Mac refused that: " + store.clean(r.stderr.strip()[-140:]), "failed")
        return json.loads(r.stdout or "null")
    # ---- windows and displays: x and y from the top left corner of the main display
    def windows(self): return self._js(WINDOWS)
    def place(self, L): return self._js(PLACE, json.dumps(L), wait=40)
    def displays(self): return self._js(SCREENS)
    # ---- files and apps
    def openers(self, path): return self._js(OPENERS, path)
    def open(self, path, app=""):
        r = subprocess.run(["/usr/bin/open", *(["-a", app] if app else []), str(path)], capture_output=True, text=True, timeout=30)
        if r.returncode: raise Refused(f"{pathlib.Path(path).name} did not open.", "failed")
    def lock(self): subprocess.run(["/usr/bin/pmset", "displaysleepnow"], capture_output=True, timeout=20)
    def sleep(self): subprocess.run(["/usr/bin/pmset", "sleepnow"], capture_output=True, timeout=20)
    def running(self):
        """the names of the apps with a window or a place in the Dock"""
        return sorted(set(self._js(RUNNING) or []))
    def quit(self, app):
        """Command Q; waits up to six seconds for it to go"""
        self._js(QUIT, app); t = time.time() + 6
        while time.time() < t and app in self.running(): time.sleep(.4)
    def picture(self, a, b, to):
        """a picture as another kind, at the new place b (nothing stands there); sips is the Mac's own"""
        r = subprocess.run(["/usr/bin/sips", "-s", "format", {"jpg": "jpeg"}.get(to, to), str(a), "--out", str(b)], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        if r.returncode or not b.is_file(): raise Refused(f"{a.name} did not turn into a {to.upper()}", "failed")
    def join(self, L, to): return self._js(JOIN, str(to), *map(str, L), wait=60) is True
    def about(self):
        """{model, chip, memory, system}; no serial number, nothing that names him"""
        try: h = json.loads(m.run(["/usr/sbin/system_profiler", "-json", "-detailLevel", "mini", "SPHardwareDataType"], 30) or "{}")["SPHardwareDataType"][0]
        except (ValueError, KeyError, IndexError): h = {}
        return {"model": h.get("machine_name", ""), "chip": h.get("chip_type") or h.get("cpu_type", ""), "memory": h.get("physical_memory", ""), "system": m.run(["/usr/bin/sw_vers", "-productVersion"]).strip()}
    def launch(self, app):
        if subprocess.run(["/usr/bin/open", "-a", app], capture_output=True, timeout=30).returncode: raise Refused(f"{pathlib.Path(app).stem} did not open.", "failed")
    def apps(self): return m.apps()
    # ---- the parts of a window, and a light round one of them
    def parts(self, app, title="", like=None):
        """{"window": {title, x, y, w, h}, "parts": [{role, name, id, x, y, w, h}]} or None when the window is gone; like = only this one part again"""
        return self._js(PARTS, json.dumps({"app": app, "title": title, **({k: like[k] for k in ("role", "name", "id")} if like else {})}))
    def light(self, box):
        """a frame round this place, or None = off"""
        f = store.home() / "light.json"; new = not f.exists()
        if not box: f.unlink(missing_ok=True); return
        t = f.with_suffix(".new"); t.write_text(json.dumps({k: box[k] for k in "xywh"}), encoding="utf-8"); t.replace(f)
        if new: subprocess.Popen(["/usr/bin/osascript", "-l", "JavaScript", "-e", LIGHT, str(f)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # ---- what he marked or copied
    def marked(self): return self._js(MARKED)
    def clipboard(self):
        """{"text"} or {"image": png bytes} or {}"""
        t = m.run(["/usr/bin/pbpaste"], 5)
        if t.strip(): return {"text": t}
        f = store.home() / "pasted.png"; m.run(["/usr/bin/osascript", "-e", "on run a", "-e", "set d to (the clipboard as «class PNGf»)", "-e", "set f to open for access (POSIX file (item 1 of a)) with write permission", "-e", "write d to f", "-e", "close access f", "-e", "end run", str(f)], 10)
        try: b = f.read_bytes(); f.unlink(); return {"image": b} if b else {}
        except OSError: return {}
    # ---- sound
    def players(self, do="", app=""): return self._js(PLAYER, do, app)
    def volume(self, to=None, mute=None): return self._js(VOLUME, *(["mute", "1" if mute else "0"] if mute is not None else [to] if to is not None else [""]))
    def outputs(self, to=None): return coreaudio(to)
    def play(self, what):
        """a playlist, else an artist, song, album or kind of music: from his own library, or in Spotify when he says so or uses it -> what plays, or "" """
        q, n = re.subn(r"\s+(?:on|in|with|from) (?:my |the )?spotify$", "", what.strip(), flags=re.I); A = self.apps(); q = re.sub(r"\s+(?:on|in|with|from) (?:my |the )?(?:apple music|music app|itunes)$", "", q, flags=re.I)
        if "Spotify" in A and (n or q == what.strip() and "Spotify" in self.running() and "Music" not in self.running()): return self.spotify(q, A["Spotify"])
        r = "" if n else self._js(FIND, q, wait=40) or ""; return r or (self.spotify(q, A["Spotify"]) if "Spotify" in A and q == what.strip() else "")
    def spotify(self, q, path):
        """Spotify's own quick search: Command K, the words, Shift Return plays the first hit. What plays is read from Spotify afterwards, never guessed"""
        if not re.fullmatch(r"[\w &'.,!?()/+-]{1,100}", q): raise Refused("Say the song or the artist in plain words.", "bad_input")
        now = lambda: next((p for p in self.players("", "Spotify") if p["app"] == "Spotify"), {}); self.launch(path); t = time.time() + 12
        while time.time() < t and self.top()["app"] != "Spotify": time.sleep(.4)
        was = now().get("track"); r = self.press("Spotify", "switch", .7, "all", ("type", q), 1.8, "play", front=True); t = time.time() + 6
        while r == "ok" and time.time() < t:
            time.sleep(.5); p = now()
            if p.get("state") == "playing" and p.get("track") and p["track"] != was: return f"{p['track']['title']} by {p['track']['artist']} in Spotify"
        self.press("Spotify", "escape"); import urllib.parse; self.reach("spotify:search:" + urllib.parse.quote(q, safe="")); raise Refused(f"Spotify shows {q}. Press play on the one you want; I could not start it from here.", "failed")
    def wifi(self, on):
        """-> on or off as the Mac says it afterwards; None = no Wi-Fi here"""
        run = lambda *a: subprocess.run(["/usr/sbin/networksetup", *a], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL).stdout
        d = re.search(r"Hardware Port: Wi-Fi\s+Device: (en\d+)", run("-listallhardwareports"))
        if not d: return None
        run("-setairportpower", d[1], "on" if on else "off"); time.sleep(1); return run("-getairportpower", d[1]).strip().endswith("On")
    def brightness(self, to=None, by=None):
        """the brightness keys: 16 steps, down to nothing first when he wants a fixed level"""
        L = [145] * 16 + [144] * to if to is not None else [144 if by > 0 else 145] * abs(by); self._js(SE + "function run(a){for(const c of JSON.parse(a[0])){S.keyCode(c);delay(0.02)}return 'true'}", json.dumps(L), wait=40)
    # ---- power, programs, start, backup
    def battery(self):
        """{"percent", "charging", "left" minutes or None} or None on a Mac without one"""
        t = m.run(["/usr/bin/pmset", "-g", "batt"]); p = re.search(r"(\d+)%;\s*([\w ]+);\s*(?:(\d+):(\d\d) remaining)?", t); return p and {"percent": int(p[1]), "charging": "AC Power" in t, "left": int(p[3]) * 60 + int(p[4]) if p[3] and (p[3], p[4]) != ("0", "00") else None}
    def energy(self):
        """[{name, power}] now, the hungriest first: what macOS shows as Energy Impact. [] when it gives none"""
        t = m.run(["/usr/bin/top", "-l", "2", "-n", "12", "-o", "power", "-stats", "pid,power,command"], 20).rsplit("PID", 1)[-1]; return [{"name": n.strip(), "power": float(p)} for p, n in re.findall(r"^\s*\d+\s+([\d.]+)\s+(.+)$", t, re.M) if float(p) > 0]
    def programs(self):
        """[{pid, cpu, mb, since seconds, name}]"""
        out = []
        for l in m.run(["/bin/ps", "-axo", "pid=,pcpu=,rss=,etime=,comm="]).splitlines():
            if x := re.match(r"\s*(\d+)\s+([\d.]+)\s+(\d+)\s+(?:(?:(\d+)-)?(\d+):)?(\d+):(\d+)\s+(.+)$", l): out.append({"pid": int(x[1]), "cpu": float(x[2]), "mb": int(x[3]) // 1024, "since": int(x[4] or 0) * 86400 + int(x[5] or 0) * 3600 + int(x[6]) * 60 + int(x[7]), "name": x[8].rsplit("/", 1)[-1], "path": x[8]})
        return out
    def answers(self, app):
        """does the program still react? It is asked for its windows and has three seconds"""
        try: return subprocess.run(["/usr/bin/osascript", "-e", "on run a", "-e", "with timeout of 3 seconds", "-e", 'tell application "System Events" to count windows of (first process whose name is (item 1 of a))', "-e", "end timeout", "-e", "end run", app], capture_output=True, timeout=8).returncode == 0
        except subprocess.TimeoutExpired: return False
    def reports(self, name):
        """[(file name, when, first words)] what macOS wrote down when it hung or crashed"""
        out = []
        for d in (pathlib.Path.home() / "Library/Logs/DiagnosticReports", pathlib.Path("/Library/Logs/DiagnosticReports")):
            for f in d.glob("*") if d.is_dir() else ():
                if f.suffix in (".ips", ".hang", ".spin", ".crash") and f.name.lower().startswith(name.lower()):
                    try: t = f.read_text(errors="replace")[:20000]; s = f.stat().st_mtime
                    except OSError: continue
                    out.append((f.name, s, next((f"{k}: {x[1]}" for k in ("termination", "exception", "Event", "Reason") if (x := re.search(rf'"?{k}"?\s*:\s*"?([^\n"]{{4,120}})', t))), "")))
        return sorted(out, key=lambda x: -x[1])[:5]
    def logins(self):
        """what starts with the Mac: [{name, path, kind, maker, on}]; maker "" = nobody signed it"""
        L = [{**x, "kind": "app"} for x in self._js(LOGINS)]
        for d in (pathlib.Path.home() / "Library/LaunchAgents", pathlib.Path("/Library/LaunchAgents")):
            for f in sorted(d.glob("*.plist")) if d.is_dir() else ():
                try: p = plistlib.loads(f.read_bytes()); L.append({"name": p.get("Label", f.stem), "path": p.get("Program") or (p.get("ProgramArguments") or [""])[0], "kind": "helper", "off": bool(p.get("Disabled")), "always": bool(p.get("KeepAlive"))})
                except Exception: continue
        run_ = m.run(["/bin/launchctl", "list"]); P = {x["path"] for x in self.programs()}
        for x in L:
            r = subprocess.run(["/usr/bin/codesign", "-dvv", x["path"]], capture_output=True, text=True, timeout=10) if x["path"] else None; a = re.findall(r"^Authority=(.+)$", r.stderr, re.M) if r else []
            x["maker"] = "Apple" if a and a[0] in ("Software Signing", "Apple Mac OS Application Signing") else re.sub(r"^Developer ID Application: | \(\w+\)$", "", a[0]) if a else ""; x["on"] = bool(re.search(rf"^\d+\s.*\s{re.escape(x['name'])}$", run_, re.M)) if x["kind"] == "helper" else any(p.startswith(x["path"].rstrip("/") + "/") for p in P)
        return L
    def backup(self):
        """Time Machine: {"name", "online", "at" seconds or None, "running"} or None when none is set up"""
        t = m.run(["/usr/bin/tmutil", "destinationinfo"])
        if not (n := re.search(r"^Name\s*:\s*(.+)$", t, re.M)): return None
        q = m.run(["/usr/bin/tmutil", "latestbackup"], 30); at = re.search(r"(\d{4})-(\d\d)-(\d\d)-(\d\d)(\d\d)(\d\d)", q); return {"name": n[1].strip(), "online": "Mount Point" in t, "at": dt.datetime(*map(int, at.groups())).timestamp() if at else None, "running": "Running = 1" in m.run(["/usr/bin/tmutil", "status"])}
    # ---- "Do not disturb": macOS lets only a shortcut of his own switch it
    def shortcut(self, name, text=""):
        """True = it ran to its end; False = there is none, or it failed. text = its input"""
        if name not in m.run(["/usr/bin/shortcuts", "list"]).splitlines(): return False
        f = store.home() / "shortcut.txt"; text and f.write_text(str(text), encoding="utf-8")
        try: return subprocess.run(["/usr/bin/shortcuts", "run", name, *(["--input-path", str(f)] if text else [])], capture_output=True, timeout=30, stdin=subprocess.DEVNULL).returncode == 0
        except subprocess.TimeoutExpired: return False
        finally: f.unlink(missing_ok=True)
    def has(self, name): return name in m.run(["/usr/bin/shortcuts", "list"]).splitlines()
    def link(self, url): m.browse(url)
    def type(self, app, text):
        """-> ok | secure (a password field) | nofield | moved (another program came to the front)"""
        return self._js(TYPE, json.dumps({"app": app, "text": text}), wait=40)
    # ---- keys, links and the small apps of the Mac (core/tools_machands.py says when)
    KEYS = {"switch": [{"key": "k", "mod": ["command"]}], "enter": [{"code": 36}], "play": [{"code": 36, "mod": ["shift"]}], "escape": [{"code": 53}], "all": [{"key": "a", "mod": ["command"]}],
            "new tab": [{"key": "t", "mod": ["command"]}], "close tab": [{"key": "w", "mod": ["command"]}], "last tab": [{"key": "t", "mod": ["command", "shift"]}],
            "reload": [{"key": "r", "mod": ["command"]}], "back": [{"key": "[", "mod": ["command"]}], "forward": [{"key": "]", "mod": ["command"]}], "next tab": [{"code": 48, "mod": ["control"]}], "down": [{"code": 121}], "up": [{"code": 116}], "top": [{"code": 126, "mod": ["command"]}], "bottom": [{"code": 125, "mod": ["command"]}]}
    def top(self): return self._js(TOP)
    def press(self, app, *L, front=False):
        """L = names out of KEYS, a number = wait so many seconds, ("type", words) = words. -> ok | moved (another app came to the front: nothing more was pressed)"""
        S = [x for s in L for x in (self.KEYS[s] if isinstance(s, str) else [{"text": str(s[1])[:1000]}] if isinstance(s, tuple) else [{"wait": min(5, max(.05, float(s)))}])]; return self._js(PRESS, json.dumps({"app": app, "steps": S, "front": front}), wait=60)
    def reach(self, url):
        """one of the links above, opened in its app -> True | False (no app here takes it)"""
        if not any(re.fullmatch(r, url) for r in LINKS.values()): raise Refused("That is no link I know how to open.", "denied")
        return subprocess.run(["/usr/bin/open", url], capture_output=True, timeout=30, stdin=subprocess.DEVNULL).returncode == 0
    def discord(self, script, ask): return self._js(script, json.dumps(ask), wait=75)
    def sounding(self, app):
        """does this app play or hear sound right now? macOS keeps the Mac awake for it and writes down for whom. None = it does not say"""
        t = m.run(["/usr/bin/pmset", "-g", "assertions"]); P = {str(p["pid"]) for p in self.programs() if f"/{app}.app/" in p["path"]}
        return None if not t or not P else bool(P & set(re.findall(r"com\.apple\.audio\.[^\n]*(?:\n(?![ \t]*pid )[^\n]*?)*?Created for PID: (\d+)", t)))
    def people(self, name, wait=40): return self._js(PEOPLE, name, wait=wait) or []
    def note(self, html): return self._js(NOTE, html, wait=40)
    def remind(self, title, at=None, day=False): return self._js(REMIND, json.dumps({"title": title, "at": at, "day": day}), wait=40)
    def event(self, title, at, end, day=False): return self._js(EVENT, json.dumps({"title": title, "at": at, "end": end, "day": day}), wait=40)
    def dark(self, on): self._js(SE + "function run(a){S.appearancePreferences.darkMode=a[0]==='1';return 'true'}", "1" if on else "0")
    def copy(self, text): subprocess.run(["/usr/bin/pbcopy"], input=text, text=True, encoding="utf-8", env={**os.environ, "LC_CTYPE": "UTF-8"}, timeout=10)
    def shot(self, to, box=None):
        """a picture of the screen, or of one place on it, at the new place `to`"""
        r = subprocess.run(["/usr/sbin/screencapture", "-t", "png", *(["-R", ",".join(str(int(v)) for v in box)] if box else ["-m"]), str(to)], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
        if r.returncode or not pathlib.Path(to).is_file(): raise Refused("macOS did not let me take the picture. System Settings, Privacy & Security, Screen & System Audio Recording: turn it on for Python, then say it again.", "not_ready")
    def placeholder(self, path):
        """only in the cloud, not on this disk (the dataless mark of macOS)"""
        try: return bool(os.lstat(path).st_flags & 0x40000000)
        except (OSError, AttributeError): return False


def coreaudio(to=None):
    """[{id, name, on}] the places sound can come out of; to = the id to switch to. Apple's CoreAudio, called directly"""
    A, F = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio"), ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"); u = ctypes.c_uint32; four = lambda s: int.from_bytes(s.encode(), "big")
    F.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, u]
    def adr(sel, scope="glob"): return (u * 3)(four(sel), four(scope), 0)
    def size(o, a): n = u(0); return 0 if A.AudioObjectGetPropertyDataSize(u(o), a, 0, None, ctypes.byref(n)) else n.value
    def get(o, a, box): n = u(ctypes.sizeof(box)); return None if A.AudioObjectGetPropertyData(u(o), a, 0, None, ctypes.byref(n), ctypes.byref(box)) else box
    a = adr("dev#"); ids = get(1, a, (u * (size(1, a) // 4))()) or []; now = get(1, adr("dOut"), u(0)); out = []
    for i in ids:
        if not size(i, adr("stm#", "outp")): continue
        s = get(i, adr("lnam"), ctypes.c_void_p()); b = ctypes.create_string_buffer(256); F.CFStringGetCString(s, b, 256, 0x08000100) if s else None; out.append({"id": i, "name": b.value.decode("utf-8", "replace"), "on": bool(now) and i == now.value})
    if to is not None:
        if A.AudioObjectSetPropertyData(u(1), adr("dOut"), 0, None, u(4), ctypes.byref(u(to))): raise Refused("The Mac did not switch the sound.", "failed")
        time.sleep(.2); return coreaudio()
    return out


H = Mac()
def ready(): return True if H.on else f"This works on your Mac, not on this {'phone' if os.environ.get('OLYMPUS_PHONE') else 'computer'}."
def frame(w): return (w["x"], w["y"], w["w"], w["h"])
def png(b): return base64.b64encode(b).decode()
