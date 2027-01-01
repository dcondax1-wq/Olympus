"""The hands on the Windows PC: windows, keys, sound, the clipboard, one button in a program, which program has the microphone. Every call of Windows for that stands here; tests put a pretend one in H.now.

Straight calls of user32 and the sound part of Windows (no PowerShell: that costs 100 MB and a second each time, next to NinjaTrader). PowerShell 5.1 runs only for button(): a fixed script, what
changes goes in as a value. Three rules are kept HERE, whoever asks:
  1. a key or a letter goes only to the one window that was named, and only while that window is in front: looked at again before every few letters,
  2. never to, and nothing else done with, a window of NinjaTrader, the trading bot, Python or a console (leave()); never a letter into a trading or a sign-in page (shut()),
  3. nothing is closed by force: close() asks the window, as the X does, so a program still asks about unsaved work."""
import ctypes, os, re, subprocess, time
from ctypes import wintypes as T
from .. import tools_mac as M
from ..tools import Refused

LEAVE = re.compile(r"ninja\s*_?-?trader|nq[ _-]?liquidity|\bbots?\b|start_?bot|\btradovate\b|\brithmic\b", re.I)
PROGRAMS = re.compile(r"^(?:ninjatrader.*|pythonw?|py|cmd|powershell|pwsh|conhost|openconsole|windowsterminal|wt|regedit|mmc|taskmgr|consent|credentialuibroker|lockapp|logonui|securityhealth\w*|mintty|alacritty|wezterm(?:-gui)?|kitty|tabby|hyper|wsl|bash)$", re.I)
CONSOLE = ("consolewindowclass", "cascadia_hosting_window_class", "pseudoconsolewindow", "mintty")                                # a console carries the name of the program that runs in it: node, git, ssh
SHUT = re.compile(r"trading ?view|tradovate|rithmic|topstep|\bmffu\b|my ?funded|broker|\borders?\b.*\b(?:buy|sell)\b|pass ?words?|1password|bitwarden|keepass|lastpass|authenticator|credential|\bsign[ -]?in\b|\blog ?in\b|registry editor|command prompt|\bbank(?:ing)?\b|paypal|venmo|cash ?app|zelle|robinhood|coinbase|kraken|binance|webull|thinkorswim|schwab|fidelity|\bchase (?:online|bank|for business)\b|wells fargo|capital one|\blog ?on\b|check ?out|^\S+! [\d,]+\.\d|[\u25b2\u25bc]", re.I)
SHELL = ("progman", "workerw", "shell_traywnd", "shell_secondarytraywnd")
VK = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12, "enter": 0x0D, "esc": 0x1B, "tab": 0x09, "space": 0x20, "down": 0x28, "up": 0x26, "left": 0x25, "right": 0x27, "'": 0xDE, "[": 0xDB, "]": 0xDD, ";": 0xBA, "/": 0xBF, **{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"}}
MEDIA = {"toggle": 0xB3, "next": 0xB0, "back": 0xB1, "stop": 0xB2}
# one button of one window, by the name a screen reader says; the names are fixed words of this program, never words of his, of a page or of a model (his search words only have to be IN the name)
BUTTON = r"""$ErrorActionPreference = 'Stop'; Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes; $A = [Windows.Automation.AutomationElement]
$w = $A::FromHandle([IntPtr][int64]$env:OLY_W); $kind = New-Object Windows.Automation.PropertyCondition $A::ControlTypeProperty, ([Windows.Automation.ControlType]::Button); $end = (Get-Date).AddSeconds([int]$env:OLY_S); $bare = '^[\s\u2022\u25cf]*(?:\(\d+\+?\)\s*)?|[\u200b-\u200f\u202a-\u202e\u2066-\u2069]|\s+$'
do { foreach ($b in $w.FindAll('Descendants', $kind)) { $n = [string]$b.Current.Name; $hit = $false
foreach ($x in $env:OLY_N.Split('|')) { if ($x.EndsWith('*')) { if ($n.StartsWith($x.TrimEnd('*'), 'OrdinalIgnoreCase') -and $n.IndexOf($env:OLY_Q, [StringComparison]::OrdinalIgnoreCase) -ge 0) { $hit = $true } } elseif ($n -eq $x) { $hit = $true } }
if ($hit -and $b.Current.IsEnabled) { if ($env:OLY_T -and ([string]$w.Current.Name -replace $bare, '') -cne ($env:OLY_T -replace $bare, '')) { Write-Output 'moved'; exit 0 }; if (-not $env:OLY_L) { $b.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke() }; Write-Output 'ok'; exit 0 } }
Start-Sleep -Milliseconds 400 } while ((Get-Date) -lt $end); Write-Output 'none'"""
# where the cursor stands, told apart by what a screen reader sees: a search field, a text with or without words in it, or nothing to write in. Not one word of it is read out
FIELD = r"""$ErrorActionPreference = 'Stop'; Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes; $end = (Get-Date).AddSeconds([int]$env:OLY_S); $x = 'none'
do { try { $f = [Windows.Automation.AutomationElement]::FocusedElement; $c = $f.Current; $k = $c.ControlType.Id; $ro = $false; $own = $c.ClassName -match 'slate|markup|editor'; try { $ro = $f.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).Current.IsReadOnly } catch { }
if ($c.IsPassword -or $ro -or -not ($own -or $k -eq 50003 -or $k -eq 50004 -or $k -eq 50030)) { $x = 'none' } elseif (($k -eq 50003 -or $k -eq 50004) -and -not $own -and $c.Name -notmatch '[@#]') { $x = 'search' }
else { $t = ''; try { $t = $f.GetCurrentPattern([Windows.Automation.TextPattern]::Pattern).DocumentRange.GetText(20) } catch { }; if ($t -replace '[\s\uFEFF\u200B]', '') { $x = 'draft' } else { $x = 'text' } } } catch { $x = 'none' }
if ($x -eq $env:OLY_X -or (-not $env:OLY_X -and $x -ne 'none')) { break }; Start-Sleep -Milliseconds 200 } while ((Get-Date) -lt $end); Write-Output $x"""


def leave(w):
    """a window nobody but he touches: moved, put down, closed or typed into by him alone. Not sure whose it is = leave it"""
    exe = re.sub(r"\.exe$", "", w.get("exe") or "", flags=re.I); return not exe or (w.get("kind") or "").lower() in CONSOLE or bool(PROGRAMS.match(exe) or LEAVE.search(f"{exe} {w.get('title', '')}"))
def shut(w):
    """a window no letter is typed into"""
    return leave(w) or bool(SHUT.search(w.get("title", "")) or SHUT.search(re.sub(r"\.exe$", "", w.get("exe") or "", flags=re.I))) or w.get("kind") == "#32770"                              # a small question of Windows: Run, Save as, a password
def jarvis(w): return bool(re.search(r"\b(?:olympus|jarvis)\b", w.get("title", ""), re.I))                            # the page he talks to me in


class _KEY(ctypes.Structure): _fields_ = [("vk", T.WORD), ("scan", T.WORD), ("flags", T.DWORD), ("time", T.DWORD), ("extra", ctypes.c_size_t)]
class _MOUSE(ctypes.Structure): _fields_ = [("dx", T.LONG), ("dy", T.LONG), ("data", T.DWORD), ("flags", T.DWORD), ("time", T.DWORD), ("extra", ctypes.c_size_t)]
class _ANY(ctypes.Union): _fields_ = [("k", _KEY), ("m", _MOUSE)]
class _INPUT(ctypes.Structure): _fields_ = [("type", T.DWORD), ("u", _ANY)]
class _SCREEN(ctypes.Structure): _fields_ = [("size", T.DWORD), ("all", T.RECT), ("work", T.RECT), ("flags", T.DWORD)]
class _GUID(ctypes.Structure): _fields_ = [("b", ctypes.c_ubyte * 16)]
def guid(s): import uuid; return _GUID((ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(s).bytes_le))


class Hands:
    """the real ones"""
    _dll = None
    def _load(self):
        """own copies of the libraries with the right kinds for 64 bit, so nobody else's settings on ctypes.windll get in the way"""
        if self._dll: return self._dll
        u, k, d, o, P, V, B, I = *(ctypes.WinDLL(n, use_last_error=True) for n in ("user32", "kernel32", "dwmapi", "ole32")), ctypes.POINTER, ctypes.c_void_p, T.BOOL, ctypes.c_int
        def kind(lib, name, back, *args): f = getattr(lib, name); f.restype, f.argtypes = back, list(args); return f
        self.EACH, self.SCREENS = ctypes.WINFUNCTYPE(B, V, V), ctypes.WINFUNCTYPE(B, V, V, V, V)
        for n, r, *a in (("EnumWindows", B, self.EACH, V), ("IsWindowVisible", B, V), ("IsWindow", B, V), ("IsIconic", B, V), ("IsZoomed", B, V), ("GetForegroundWindow", V), ("GetWindow", V, V, T.UINT), ("GetWindowTextW", I, V, T.LPWSTR, I), ("GetClassNameW", I, V, T.LPWSTR, I),
                         ("GetWindowThreadProcessId", T.DWORD, V, P(T.DWORD)), ("GetWindowRect", B, V, P(T.RECT)), ("SetForegroundWindow", B, V), ("ShowWindowAsync", B, V, I), ("SetWindowPos", B, V, V, I, I, I, I, T.UINT), ("PostMessageW", B, V, T.UINT, V, V), ("SendInput", T.UINT, T.UINT, P(_INPUT), I),
                         ("GetAsyncKeyState", ctypes.c_short, I), ("MapVirtualKeyW", T.UINT, T.UINT, T.UINT), ("VkKeyScanW", ctypes.c_short, T.WCHAR), ("EnumDisplayMonitors", B, V, V, self.SCREENS, V), ("GetMonitorInfoW", B, V, P(_SCREEN)), ("LockWorkStation", B), ("OpenClipboard", B, V), ("EmptyClipboard", B), ("SetClipboardData", V, T.UINT, V), ("CloseClipboard", B)): kind(u, n, r, *a)
        kind(u, "GetWindowLongPtrW" if hasattr(u, "GetWindowLongPtrW") else "GetWindowLongW", ctypes.c_ssize_t, V, I)
        for n, r, *a in (("OpenProcess", V, T.DWORD, B, T.DWORD), ("CloseHandle", B, V), ("QueryFullProcessImageNameW", B, V, T.DWORD, T.LPWSTR, P(T.DWORD)), ("GlobalAlloc", V, T.UINT, ctypes.c_size_t), ("GlobalLock", V, V), ("GlobalUnlock", B, V), ("GlobalFree", V, V), ("GetProcessTimes", B, V, *[P(ctypes.c_uint64)] * 4), ("GetTickCount64", ctypes.c_uint64), ("K32EnumProcesses", B, P(T.DWORD), T.DWORD, P(T.DWORD))): kind(k, n, r, *a)
        kind(d, "DwmGetWindowAttribute", ctypes.c_long, V, T.DWORD, V, T.DWORD); kind(o, "CoCreateInstance", ctypes.c_long, V, V, T.DWORD, V, V); kind(o, "CoInitializeEx", ctypes.c_long, V, T.DWORD); kind(o, "CoUninitialize", None); self._dll = (u, k, d, o); return self._dll
    def _u(self):
        """user32, and this thread sees real points, not ones made bigger for an old program"""
        u = self._load()[0]
        try: f = u.SetThreadDpiAwarenessContext; f.argtypes, f.restype = [ctypes.c_void_p], ctypes.c_void_p; f(ctypes.c_void_p(-4))
        except AttributeError: pass
        return u

    # ---- windows
    def _exe(self, pid):
        k = self._load()[1]; h = k.OpenProcess(0x1000, False, pid)                                                       # only its name
        if not h: return ""
        try: b, n = ctypes.create_unicode_buffer(1024), T.DWORD(1024); return os.path.basename(b.value.replace("\\", "/")) if k.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(n)) else ""
        finally: k.CloseHandle(h)
    def _one(self, h, front=None):
        u, _, d, _ = self._load(); t, c, r, pid = ctypes.create_unicode_buffer(400), ctypes.create_unicode_buffer(120), T.RECT(), T.DWORD(); u.GetWindowTextW(h, t, 400); u.GetClassNameW(h, c, 120); u.GetWindowRect(h, ctypes.byref(r)); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        return {"id": int(h), "title": re.sub(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069]", "", t.value).strip(), "kind": c.value, "exe": self._exe(pid.value), "x": r.left, "y": r.top, "w": r.right - r.left, "h": r.bottom - r.top, "min": bool(u.IsIconic(h)), "max": bool(u.IsZoomed(h)), "front": h == (front or u.GetForegroundWindow())}
    def windows(self):
        """every window he can see or has put down, the one in front first"""
        u, _, d, _ = self._load(); self._u(); L, front, style = [], u.GetForegroundWindow(), getattr(u, "GetWindowLongPtrW", None) or u.GetWindowLongW
        def each(h, _):
            x, hid = style(h, -20), ctypes.c_int(0)
            if u.IsWindowVisible(h) and not x & 0x08000080 and (not u.GetWindow(h, 4) or x & 0x40000):                 # no tool window, none that takes no click, no small box of another window
                d.DwmGetWindowAttribute(h, 14, ctypes.byref(hid), 4); hid.value or L.append(h)                          # Windows keeps sleeping app windows "visible" but hidden
            return True
        u.EnumWindows(self.EACH(each), None); L.sort(key=lambda h: (h != front, bool(style(h, -20) & 8)))               # "always on top" says nothing about what he worked in
        return [w for w in (self._one(h, front) for h in L) if w["title"] and w["kind"].lower() not in SHELL]
    def front(self):
        """the window in front, whatever it is, or None"""
        u = self._u(); h = u.GetForegroundWindow(); return self._one(h, h) if h else None
    def there(self, w):
        """is this still the same window of the same program"""
        u = self._u(); return bool(u.IsWindow(w["id"])) and self._one(w["id"])["exe"] == w["exe"]
    def screens(self):
        """[{x, y, w, h, main}] the part of every screen without the task bar, left to right"""
        u, L = self._u(), []
        def each(m, *_):
            s = _SCREEN(size=ctypes.sizeof(_SCREEN))
            if u.GetMonitorInfoW(m, ctypes.byref(s)): r = s.work; L.append({"x": r.left, "y": r.top, "w": r.right - r.left, "h": r.bottom - r.top, "main": bool(s.flags & 1)})
            return True
        u.EnumDisplayMonitors(None, None, self.SCREENS(each), None); return sorted(L, key=lambda s: (s["x"], s["y"]))
    def place(self, w, x, y, wide, high, back=False):
        """move a window; the see-through edge Windows draws round it is counted in, so two halves really touch. back = the numbers were read from the window itself, edge and all"""
        if leave(w) or not self.there(w): return False
        u, _, d, _ = self._load(); self._u(); h = w["id"]
        if u.IsIconic(h) or u.IsZoomed(h): u.ShowWindowAsync(h, 9); time.sleep(.15)
        a, b = T.RECT(), T.RECT(); u.GetWindowRect(h, ctypes.byref(a)); e = (0, 0, 0, 0)
        if not back and not d.DwmGetWindowAttribute(h, 9, ctypes.byref(b), ctypes.sizeof(b)) and b.right > b.left: e = tuple(min(20, max(0, v)) for v in (b.left - a.left, b.top - a.top, a.right - b.right, a.bottom - b.bottom))
        return bool(u.SetWindowPos(h, None, x - e[0], y - e[1], wide + e[0] + e[2], high + e[1] + e[3], 0x4214))          # keep its place in the pile, do not wake it, do not wait for a program that hangs
    def show(self, w, how):
        """how: min | max | back"""
        if leave(w) or not self.there(w): return False
        self._u().ShowWindowAsync(w["id"], {"min": 6, "max": 3, "back": 9}[how]); return True
    def focus(self, w, wait=1.6):
        """bring it to the front -> is it really there? Windows lets only the program he used last do that; a mouse that moves by nothing makes it us"""
        if leave(w) or not self.there(w): return False
        u, h = self._u(), w["id"]
        if u.GetForegroundWindow() == h: return True
        if u.IsIconic(h): u.ShowWindowAsync(h, 9); time.sleep(.15)
        end = time.monotonic() + wait; n = 0
        while True:
            self._send([_INPUT(type=0, u=_ANY(m=_MOUSE()))]); u.SetForegroundWindow(h); time.sleep(.08)
            if u.GetForegroundWindow() == h: return True
            if time.monotonic() > end: return False
            if (n := n + 1) == 6 and not u.IsIconic(h): u.ShowWindowAsync(h, 6); time.sleep(.2); u.ShowWindowAsync(h, 9); time.sleep(.2)          # put down and up again: that always brings it
    def close(self, w):
        """as the X does: unsaved work is still asked about"""
        return not leave(w) and self.there(w) and bool(self._u().PostMessageW(w["id"], 0x0010, None, None))

    # ---- keys: only into the window that was named, while it is in front
    def _send(self, L): u = self._load()[0]; return u.SendInput(len(L), (_INPUT * len(L))(*L), ctypes.sizeof(_INPUT)) == len(L)
    def _key(self, vk, up=False, more=0): return _INPUT(type=1, u=_ANY(k=_KEY(vk=vk, scan=self._load()[0].MapVirtualKeyW(vk, 0) & 0xFF, flags=more | (2 if up else 0))))
    def _free(self):
        """he holds no Ctrl, Alt, Shift or Windows key himself: with ours they would become another command"""
        u = self._load()[0]
        for _ in range(15):
            if not any(u.GetAsyncKeyState(k) & 0x8000 for k in (0x10, 0x11, 0x12, 0x5B, 0x5C)): return True
            time.sleep(.1)
        return False
    def _mine(self, w): f = self.front(); return bool(f) and f["id"] == w["id"] and f["exe"] == w["exe"] and not leave(f)
    def press(self, w, keys):
        """one combination like "ctrl+k" -> True when Windows took it"""
        K = keys.lower().split("+"); u = self._u(); sign = K[-1]
        if not all(k in VK for k in K) or any(k not in ("ctrl", "shift", "alt") for k in K[:-1]) or {"alt"} & set(K[:-1]) or not self._free() or not self._mine(w): return False          # no Alt: that is the menus and Alt+F4
        code = [VK[k] for k in K]
        if len(sign) == 1 and not sign.isalnum() and (s := u.VkKeyScanW(sign)) != -1 and not s & 0xFF00: code[-1] = s & 0xFF          # where his keyboard has that sign
        return self._send([self._key(v) for v in code] + [self._key(v, True) for v in reversed(code)])
    def type(self, w, text):
        """his words, letter by letter, no Return -> "ok" | "moved" (another window came to the front, so it stopped) | "no" """
        if shut(w) or not self._free(): return "no"
        D = " ".join(text.split()).encode("utf-16-le"); U = [int.from_bytes(D[i:i + 2], "little") for i in range(0, len(D), 2)]
        for i in range(0, len(U), 16):
            f = self.front()
            if not f or f["id"] != w["id"] or shut(f): return "moved"
            if not self._send([_INPUT(type=1, u=_ANY(k=_KEY(scan=c, flags=4 | up))) for c in U[i:i + 16] for up in (0, 2)]): return "no"
            time.sleep(.02)
        return "ok"
    def media(self, what):
        """the play, next and back keys of a keyboard: Windows gives them to the player, whatever is in front"""
        self._u(); v = MEDIA[what]; return self._send([self._key(v, more=1), self._key(v, True, 1)])
    def button(self, w, names, words="", seconds=5, look=False, title=""):
        """press the one button that is called like that -> True when it was there. look = only see whether it is there. title = press only while the window still has this title"""
        if leave(w) or not self.there(w): return False
        return M.powershell(BUTTON, seconds + 12, OLY_W=str(w["id"]), OLY_N="|".join(names), OLY_Q=words, OLY_S=str(seconds), OLY_L="1" if look else "", OLY_T=title).strip().endswith("ok")
    def field(self, want="", seconds=2):
        """where the cursor is: "search" (a plain field) | "text" (an empty text) | "draft" (a text with words in it) | "none" | "?" (Windows did not say). want = wait for that one"""
        try: x = M.powershell(FIELD, seconds + 12, OLY_S=str(seconds), OLY_X=want).strip().split()
        except (Refused, OSError, subprocess.SubprocessError): return "?"
        return x[-1] if x and x[-1] in ("search", "text", "draft", "none") else "?"

    # ---- sound
    def volume(self, to=None, mute=None):
        """(how loud in percent, muted) of the speakers in use; to and mute change it. None = no speaker"""
        o = self._load()[3]; came = o.CoInitializeEx(None, 0); P, V, H = ctypes.POINTER, ctypes.c_void_p, []
        def ask(p, i, *kinds): return ctypes.WINFUNCTYPE(ctypes.c_long, V, *kinds)(ctypes.cast(ctypes.cast(p, P(V))[0], P(V))[i])
        try:
            a, d, v, f, m = V(), V(), V(), ctypes.c_float(), T.BOOL()
            if o.CoCreateInstance(ctypes.byref(guid("BCDE0395-E52F-467C-8E3D-C4579291692E")), None, 23, ctypes.byref(guid("A95664D2-9614-4F35-A746-DE8DB63617E6")), ctypes.byref(a)): return None
            H.append(a)
            if ask(a, 4, ctypes.c_int, ctypes.c_int, P(V))(a, 0, 1, ctypes.byref(d)): return None                        # what plays music
            H.append(d)
            if ask(d, 3, V, T.DWORD, V, P(V))(d, ctypes.cast(ctypes.byref(guid("5CDF2C82-841E-4546-9722-0CF74078229A")), V), 23, None, ctypes.byref(v)): return None
            H.append(v)
            if to is not None: ask(v, 7, ctypes.c_float, V)(v, max(0, min(100, to)) / 100, None)
            if mute is not None: ask(v, 14, T.BOOL, V)(v, bool(mute), None)
            ask(v, 9, P(ctypes.c_float))(v, ctypes.byref(f)); ask(v, 15, P(T.BOOL))(v, ctypes.byref(m)); return round(f.value * 100), bool(m.value)
        finally:
            for p in reversed(H): ask(p, 2)(p)
            if came in (0, 1): o.CoUninitialize()
    def mic(self, program):
        """does this program hold the microphone now? Windows writes that down for its own little microphone sign. None = nothing is written down about it"""
        import winreg
        seen = []; k = self._load()[1]; on = (time.time() - k.GetTickCount64() / 1000 + 11644473600) * 1e7                  # since when this PC runs, in the numbers of Windows: what a power cut left open is not a call
        for more in ("\\NonPackaged", ""):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone" + more) as h:
                    for i in range(winreg.QueryInfoKey(h)[0]):
                        n = winreg.EnumKey(h, i)
                        if program.lower() not in re.split(r"[#\\]", n.lower())[-1]: continue
                        try:
                            with winreg.OpenKey(h, n) as k: a, b = winreg.QueryValueEx(k, "LastUsedTimeStart")[0], winreg.QueryValueEx(k, "LastUsedTimeStop")[0]; seen.append((a, bool(a > on and not b)))          # an old version of the program leaves its own line: the newest one counts
                        except OSError: continue
            except OSError: continue
        return max(seen)[1] if seen else None

    # ---- the rest
    def copy(self, text):
        u, k, _, _ = self._load(); b = (text.replace("\r\n", "\n").replace("\n", "\r\n") + "\0").encode("utf-16-le")
        for _ in range(10):
            if u.OpenClipboard(None): break
            time.sleep(.05)
        else: return False
        try:
            h = k.GlobalAlloc(2, len(b)); p = h and k.GlobalLock(h)
            if not p: return False
            ctypes.memmove(p, b, len(b)); k.GlobalUnlock(h); u.EmptyClipboard()
            if u.SetClipboardData(13, h): return True                                                                    # Windows owns it now
            k.GlobalFree(h); return False
        finally: u.CloseClipboard()
    def lock(self): return bool(self._load()[0].LockWorkStation())
    def knows(self, kind):
        """is there a program for links like discord: or spotify: """
        import winreg
        try: winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, rf"{kind}\shell\open\command")); return True
        except OSError: return False
    def busiest(self, seconds=.8):
        """[(program, percent of the whole processor)] over a moment, biggest first; what I may not look at is left out"""
        k = self._load()[1]; cores = os.cpu_count() or 1
        def look():
            ids, got, out = (T.DWORD * 4096)(), T.DWORD(), {}; k.K32EnumProcesses(ids, ctypes.sizeof(ids), ctypes.byref(got))
            for p in ids[:got.value // 4]:
                h = p and k.OpenProcess(0x1000, False, p)
                if not h: continue
                t = [ctypes.c_uint64() for _ in range(4)]
                if k.GetProcessTimes(h, *map(ctypes.byref, t)): out[p] = t[2].value + t[3].value
                k.CloseHandle(h)
            return out
        a, t0 = look(), time.monotonic(); time.sleep(seconds); b, d = look(), (time.monotonic() - t0) * 1e7 * cores; C = {}
        for p, v in sorted(((p, v - a[p]) for p, v in b.items() if p in a and v > a[p]), key=lambda x: -x[1])[:25]: n = self._exe(p); n and C.__setitem__(n, C.get(n, 0) + 100 * v / d)
        return sorted(((n, round(v)) for n, v in C.items()), key=lambda x: -x[1])


now = Hands()
