"""Ears, eyes and the wake-up: the microphone while he wants it, one picture of the screen when he asks, the hello, and the network packet that wakes the PC."""
import ctypes, datetime as dt, hashlib, json, os, pathlib, plistlib, re, secrets, shutil, socket, struct, subprocess, threading, time
from .. import store, tools_mac as m
from ..tools import Refused
from .clap import Ears

SOURCE, BUNDLE = pathlib.Path(__file__).with_name("helper.swift"), "io.github.dcondax1-wq.olympus-helper"
NO_TOOLS = "Apple's free command line tools are missing. In Terminal type: xcode-select --install   Then run the Olympus line again."
WHERE = {"microphone": "Microphone", "screen": "Screen & System Audio Recording"}


# --- the Mac helper app: built once, on the Mac, and built again only when its source changes (a new build has to be allowed again) --------------------------
CLAPS = {"source": SOURCE, "bundle": BUNDLE, "name": "Olympus Helper", "resets": ("Microphone", "ScreenCapture"), "why": {
    "NSMicrophoneUsageDescription": "To hear two claps and wake JARVIS. The sound stays on this Mac and is never stored.", "NSScreenCaptureUsageDescription": "To look at your screen once, when you ask JARVIS to."}}          # the other one: core/mac/word.py
def app(part=CLAPS): return store.home() / f"{part['name']}.app"
def built(part=CLAPS): f = app(part) / "Contents/Resources/source"; return f.is_file() and f.read_text() == hashlib.sha256(part["source"].read_bytes()).hexdigest() and (app(part) / "Contents/MacOS/helper").is_file()
def build(part=CLAPS):
    if built(part): return app(part)
    if not m.run(["/usr/bin/xcode-select", "-p"]).strip() or not m.run(["/usr/bin/xcrun", "--find", "swiftc"]).strip(): raise Refused(NO_TOOLS, "not_ready")
    new = store.home() / f"{part['name']}.new"; shutil.rmtree(new, True); c = new / "Contents"
    for d in ("MacOS", "Resources"): (c / d).mkdir(parents=True)
    c.joinpath("Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": part["bundle"], "CFBundleName": part["name"], "CFBundleExecutable": "helper", "CFBundlePackageType": "APPL", "CFBundleShortVersionString": "1", "CFBundleVersion": "1", "LSUIElement": True, "LSMinimumSystemVersion": "12.0", **part["why"]}))
    r = subprocess.run(["/usr/bin/xcrun", "--sdk", "macosx", "swiftc", "-O", "-swift-version", "5", "-o", str(c / "MacOS/helper"), str(part["source"])], capture_output=True, text=True, timeout=240)
    if r.returncode: store.log("jarvis", "The Mac helper did not build", level="error", why=r.stderr[-1500:]); raise Refused("The small Mac helper did not build. " + next((l.split("error:", 1)[1].strip() for l in r.stderr.splitlines() if "error:" in l), "The reason is in the activity log.")[:200])
    c.joinpath("Resources/source").write_text(hashlib.sha256(part["source"].read_bytes()).hexdigest()); subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(new)], capture_output=True, timeout=60, check=True)
    shutil.rmtree(app(part), True); new.rename(app(part))
    for w in part["resets"]: m.run(["/usr/bin/tccutil", "reset", w, part["bundle"]])                              # an answer given to an older build no longer counts: ask again
    return app(part)
def ready():
    if m.MAC and not built() and not m.run(["/usr/bin/xcode-select", "-p"]).strip(): return NO_TOOLS
    return m.here()


# --- the microphone --------------------------------------------------------------------------------------------------------------------------------------------
class Off(Exception): "he turned it off in the menu bar"
def mac_sound(stop, part=CLAPS):
    """pieces of sound from the helper app (from the word app: sentences), over a private line on this Mac"""
    build(part); key = secrets.token_hex(16); s = socket.create_server(("127.0.0.1", 0)); s.settimeout(20)
    with s:
        subprocess.run(["/usr/bin/open", "-g", "-n", "-a", str(app(part)), "--args", "listen", str(s.getsockname()[1]), key], capture_output=True, timeout=30, check=True); yield from pieces(s, key, stop)


def pieces(server, key, stop):
    """what the helper says: K key first, then A sound, E problem, Q turned off"""
    def take(c, n):
        b = b""
        while len(b) < n:
            try: x = c.recv(n - len(b))
            except TimeoutError:
                if stop.is_set(): return None
                continue
            if not x: raise ConnectionError("the helper app closed")
            b += x
        return b
    while not stop.is_set():
        c, _ = server.accept(); c.settimeout(1)
        with c:
            first = True
            while (h := take(c, 4)) is not None:
                n = struct.unpack("<I", h)[0]
                if not 1 <= n <= 1_000_000 or (b := take(c, n)) is None: break
                if first:
                    if b != b"K" + key.encode(): break                                                                     # not the helper: wait for the real one
                    first = False
                elif b[:1] == b"A": yield b[1:]
                elif b[:1] == b"Q": raise Off
                elif b[:1] == b"E": raise Refused(b[1:].decode(errors="replace"))
        if not first: return


def win_sound(stop):
    """pieces of sound from Windows' own recorder (winmm), no extra program; the taskbar shows its microphone sign meanwhile"""
    P, D = ctypes.c_void_p, ctypes.c_uint32
    class Head(ctypes.Structure): _fields_ = [("data", P), ("size", D), ("got", D), ("user", P), ("flags", D), ("loops", D), ("next", P), ("res", P)]
    mm = ctypes.WinDLL("winmm"); n = ctypes.sizeof(Head); h = P(); fmt = ctypes.create_string_buffer(struct.pack("<HHIIHHH", 1, 1, 16000, 32000, 2, 16, 0))
    mm.waveInOpen.argtypes = [P, D, P, P, P, D]
    for f in (mm.waveInPrepareHeader, mm.waveInUnprepareHeader, mm.waveInAddBuffer): f.argtypes = [P, P, D]
    for f in (mm.waveInStart, mm.waveInReset, mm.waveInClose): f.argtypes = [P]
    if e := mm.waveInOpen(ctypes.byref(h), 0xFFFFFFFF, fmt, None, None, 0): raise Refused("permission" if e == 1 else "microphone")
    B = [ctypes.create_string_buffer(3200) for _ in range(8)]; H = [Head(ctypes.cast(b, P), 3200) for b in B]
    try:
        for x in H: mm.waveInPrepareHeader(h, ctypes.byref(x), n); mm.waveInAddBuffer(h, ctypes.byref(x), n)
        mm.waveInStart(h); i, last = 0, time.monotonic()
        while not stop.is_set():
            if H[i].flags & 1:                                                                                              # this 0.1 s is full
                yield B[i].raw[:H[i].got]; H[i].flags &= ~1; H[i].got = 0; last = time.monotonic()
                if mm.waveInAddBuffer(h, ctypes.byref(H[i]), n): raise Refused("microphone")
                i = (i + 1) % len(H)
            elif time.monotonic() - last > 5: raise Refused("microphone")                                                   # unplugged
            else: stop.wait(.02)
    finally: mm.waveInReset(h); [mm.waveInUnprepareHeader(h, ctypes.byref(x), n) for x in H]; mm.waveInClose(h)


STATE = {"on": False, "why": "", "heard": 0, "silent": 0.0}
_stop, _thread, _guard = threading.Event(), None, threading.Lock()
def said(why):
    if why in ("permission", "microphone"): return ("Allow the microphone: System Settings, Privacy & Security, Microphone, Olympus Helper." if m.MAC else "Allow the microphone: Settings, Privacy & security, Microphone, Let desktop apps access your microphone.") if why == "permission" else "I found no working microphone. Trying again every minute."
    return why


def listen(sound, stop):
    """runs until stopped; every pair of claps wakes JARVIS, at most once in 10 seconds"""
    e, last, quiet = Ears(), -99, 0
    for b in sound(stop):
        if stop.is_set(): return
        STATE.update(on=True, why=""); quiet = 0 if any(b) else quiet + len(b) / 32000; STATE["silent"] = quiet
        if e.feed(b) and time.monotonic() - last > 10: last = time.monotonic(); STATE["heard"] += 1; threading.Thread(target=wake, daemon=True).start()


def loop(stop):
    while not stop.is_set():
        wait = 60
        try: listen(mac_sound if m.MAC else win_sound, stop); wait = 3
        except Off: store.meta("claps", None); store.log("jarvis", "You turned the clap listener off."); return
        except Refused as e: STATE["why"] = said(str(e))
        except Exception as e: STATE["why"] = "The listener stopped. Trying again in a minute."; store.log("jarvis", f"The clap listener stopped: {type(e).__name__}: {e}", level="warn")
        finally: STATE["on"] = False
        stop.wait(wait)


def tend():
    """once a second, from tools_mac.start(): the microphone is open exactly while he wants it and nothing is stopped"""
    global _thread
    with _guard:
        want = bool(m.OS and store.meta("claps") and not store.meta("stop"))
        if want and not (_thread and _thread.is_alive()): _stop.clear(); _thread = threading.Thread(target=loop, args=(_stop,), daemon=True); _thread.start()
        elif not want and _thread and _thread.is_alive(): _stop.set(); _thread.join(5)
def close(): _stop.set(); _thread and _thread.join(3)


# --- the hello -------------------------------------------------------------------------------------------------------------------------------------------------
def browser():
    """a browser that can open one page full screen by itself: Chrome, Edge or Brave"""
    if m.MAC: return next((str(p) for n in ("Google Chrome", "Microsoft Edge", "Brave Browser") for d in ("/Applications", pathlib.Path.home() / "Applications") if (p := pathlib.Path(d) / f"{n}.app").is_dir()), None)
    return next((str(p) for d in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") for t in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe") if os.environ.get(d) and (p := pathlib.Path(os.environ[d]) / t).is_file()), None)


def aloud(text):
    """in his own voice, from the ready-made lines of the site (jarvis/voices/, tools/voice_lines.py). A sentence that is not among them stays silent: the computer's robot voice is never used"""
    from .. import server
    try: L = json.loads(server.page("jarvis/voices/lines.json")[2])["edwin"]; b = server.page(f"jarvis/voices/{L['file']}")[2]
    except (ValueError, KeyError): return ""
    said = [(s, L["lines"][k]) for s in re.split(r"(?<=[.!?])\s+", text) if (k := re.sub(r"[^a-z0-9']+", " ", s.lower()).strip()) in L["lines"]]; f = store.home() / "hello.mp3"
    if not said: return ""
    f.write_bytes(b"".join(b[a:a + n] for _, (a, n) in said)); long = sum(n for _, (_, n) in said) // 6000 + 2
    m.run(["/usr/bin/afplay", str(f)]) if m.MAC else m.powershell("Add-Type -AssemblyName PresentationCore; $p = New-Object System.Windows.Media.MediaPlayer; $p.Open([uri]$env:OLY_A); $p.Play(); Start-Sleep -Seconds ([int]$env:OLY_B)", OLY_A=str(f), OLY_B=str(long)); return " ".join(s for s, _ in said)


def wake():
    """JARVIS on the whole screen, a spoken hello, and the PC too when its address is known"""
    url, b, h = m.BASE + "/renaissance/os/index.html?wake=1#jarvis", browser(), dt.datetime.now().hour; flags = [f"--app={url}", "--start-fullscreen"]
    if m.MAC: subprocess.Popen(["/usr/bin/caffeinate", "-u", "-t", "10"]); m.run(["/usr/bin/open", "-n", "-a", b, "--args", *flags] if b else ["/usr/bin/open", url])           # caffeinate -u lights the screen
    elif b: subprocess.Popen([b, *flags])
    else: m.browse(url)
    pc = store.meta("pc"); text = f"Good {'morning' if 4 <= h < 12 else 'afternoon' if 12 <= h < 18 else 'evening'}, sir. JARVIS is online."
    if pc:
        try: packet(pc); text += " I am waking the PC."
        except OSError as e: store.log("jarvis", f"The PC wake-up did not go out: {e}", level="warn")
    store.log("jarvis", "JARVIS woke up."); aloud(text); return text


def address(text):
    x = re.sub(r"[^0-9a-f]", "", text.lower())
    if not re.fullmatch(r"\s*[0-9a-f]{2}(?:[:. -]?[0-9a-f]{2}){5}\s*", text, re.I) or x in ("0" * 12, "f" * 12): raise Refused("A network address looks like 1A-2B-3C-4D-5E-6F.", "bad_input")
    return "-".join(re.findall("..", x)).upper()


def packet(pc, to=("255.255.255.255", 9), times=3):
    """Wake-on-LAN: six FF bytes, then the address 16 times, to everyone on this network"""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1); b = b"\xff" * 6 + bytes.fromhex(pc.replace("-", "")) * 16
        for _ in range(times): s.sendto(b, to); time.sleep(.1)


# --- one picture of the screen ---------------------------------------------------------------------------------------------------------------------------------
KEEP = 120
def shots(): p = store.home() / "screen"; p.mkdir(exist_ok=True, mode=0o700); return p
def tidy():
    """a picture that was not saved is gone after two minutes, also after a crash"""
    if (store.home() / "screen").is_dir():
        for f in shots().glob("look-*"):
            try:
                if time.time() - f.stat().st_mtime > KEEP: f.unlink()
            except OSError: pass


def shoot(save=False):
    f = shots() / f"{'saved' if save else 'look'}-{dt.datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(2)}.jpg"; why = f.with_name(f.name + ".why")
    if m.MAC: build(); m.run(["/usr/bin/open", "-W", "-g", "-n", "-a", str(app()), "--args", "shot", str(f)], 30)
    else: m.powershell("""Add-Type -AssemblyName System.Windows.Forms, System.Drawing; Add-Type 'using System.Runtime.InteropServices; public class D { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }'; [void][D]::SetProcessDPIAware()
$r = [Windows.Forms.Screen]::PrimaryScreen.Bounds; $b = New-Object Drawing.Bitmap $r.Width, $r.Height; [Drawing.Graphics]::FromImage($b).CopyFromScreen($r.Location, [Drawing.Point]::Empty, $r.Size); $b.Save($env:OLY_A, [Drawing.Imaging.ImageFormat]::Jpeg)""", 30, OLY_A=str(f))
    if why.exists(): why.unlink(); raise Refused("macOS has not allowed it yet. System Settings, Privacy & Security, Screen & System Audio Recording: turn on Olympus Helper, then ask me again.", "not_ready")
    if not f.is_file() or not f.stat().st_size: raise Refused("I could not take the picture. Is the screen locked?")
    f.chmod(0o600); return f
