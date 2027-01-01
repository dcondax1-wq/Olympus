"""The PC itself: every call that only Windows has stands here, and nowhere else. Tests put a pretend one in B.now.

No call takes a command, a script or words of a model: fixed programs of Windows, and what changes goes in as a value. Light on memory: one short tasklist instead of PowerShell
where that is enough; PowerShell 5.1 runs only to turn a picture into another kind, for a few seconds."""
import csv, ctypes, io, os, pathlib, re, subprocess, uuid
from .. import tools_mac as M

GUID = {"downloads": "374DE290-123F-4565-9164-39C4925E467B", "desktop": "B4BFCC3A-DB2C-424C-B029-7FE99A87C641", "documents": "FDD39AD0-238F-46AF-ADB4-6C85480369C7", "pictures": "33E28130-4E1E-4676-835A-98395C3BC3BB", "videos": "18989B1D-99B5-455B-841C-AB7C74E4DDFC", "music": "4BD8D571-6D19-48D3-BE97-422220080E43"}
# WPF reads every kind of picture Windows itself can show (HEIC too, when Microsoft's free HEIF extension is there) and turns it the way the camera was held
PICTURE = r"""$ErrorActionPreference = 'Stop'; Add-Type -AssemblyName PresentationCore, WindowsBase
$in = [IO.File]::OpenRead($env:OLY_A); try {
$d = [Windows.Media.Imaging.BitmapDecoder]::Create($in, 'IgnoreColorProfile', 'OnLoad'); $f = $d.Frames[0]; $turn = 0
try { switch ([int]$f.Metadata.GetQuery('System.Photo.Orientation')) { 3 { $turn = 180 } 6 { $turn = 90 } 8 { $turn = 270 } } } catch { }
$p = $f; if ($turn) { $p = New-Object Windows.Media.Imaging.TransformedBitmap $f, (New-Object Windows.Media.RotateTransform $turn) }
if ($env:OLY_K -eq 'png') { $e = New-Object Windows.Media.Imaging.PngBitmapEncoder } else { $e = New-Object Windows.Media.Imaging.JpegBitmapEncoder; $e.QualityLevel = 92 }
$e.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create([Windows.Media.Imaging.BitmapSource]$p)); $out = [IO.File]::Open($env:OLY_B, 'CreateNew'); try { $e.Save($out) } finally { $out.Close() }
} finally { $in.Close() }
Write-Output 'ok'"""


class Box:
    """the real one"""
    @property
    def on(self): return M.WIN
    def place(self, name):
        """where Windows really keeps his Downloads, Desktop ... (OneDrive moves some of them)"""
        try:
            g, out = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(GUID[name]).bytes_le), ctypes.c_wchar_p(); ask = ctypes.windll.shell32.SHGetKnownFolderPath; ask.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]
            bad = ask(ctypes.byref(g), 0, None, ctypes.byref(out)); p = None if bad else pathlib.Path(out.value)
            free = ctypes.windll.ole32.CoTaskMemFree; free.argtypes = [ctypes.c_void_p]; free.restype = None; free(out)
            if p: return p
        except (AttributeError, OSError, TypeError): pass
        return pathlib.Path.home() / name.title()
    def running(self):
        """[(program, bytes)] of every process, only looked at"""
        out = []
        for r in csv.reader(io.StringIO(M.run(["tasklist.exe", "/fo", "csv", "/nh"], 20))):
            if len(r) >= 5 and (n := re.sub(r"\D", "", r[4])): out.append((r[0], int(n) * 1024))                       # "12,345 K", "12.345 K": the same number in every language
        return out
    def disks(self):
        import shutil
        out = []
        for d in (os.listdrives() if hasattr(os, "listdrives") else ["C:\\"]):
            try:
                if ctypes.windll.kernel32.GetDriveTypeW(d) != 3: continue                                                 # 3 = a disk inside the PC: no stick, no network, no sleeping DVD
                u = shutil.disk_usage(d); out.append((d.rstrip("\\"), u.free, u.total))
            except (OSError, AttributeError): continue
        return out
    def restart_due(self):
        """Windows waits for a restart to finish an update"""
        import winreg
        for k in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending"):
            try: winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, k, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY)); return True
            except OSError: continue
        return False
    def starters(self):
        """[name] of what starts at sign-in; only names, never a command line (one can hold a password)"""
        import winreg
        out = []
        for root, k in ((winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"), (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run")):
            try:
                with winreg.OpenKey(root, k) as h:
                    for i in range(200): out.append(winreg.EnumValue(h, i)[0])
            except OSError: continue
        for base in ("APPDATA", "PROGRAMDATA"):
            d = pathlib.Path(os.environ.get(base) or "C:\\none") / r"Microsoft\Windows\Start Menu\Programs\Startup"
            try: out += [p.stem for p in d.iterdir() if p.name.lower() != "desktop.ini"]
            except OSError: continue
        return list(dict.fromkeys(out))
    def open(self, path): os.startfile(str(path))
    def link(self, url):
        """a link one program owns: a chat in Discord, words to search in Spotify. Nothing else goes through here"""
        if not re.fullmatch(r"discord://-/channels/@me(?:/\d{5,22})?|spotify:|spotify:search:(?:[\w.~-]|%[0-9A-F]{2}){1,300}", str(url)): raise M.Refused("That is not a link I open.", "denied")
        os.startfile(str(url))
    def show(self, folder): subprocess.Popen(["explorer.exe", str(folder)])
    def busy(self, path):
        """does a program have this file open now? Asked by opening it for nobody else, for an instant; not sure = yes"""
        k = ctypes.windll.kernel32; k.CreateFileW.restype = ctypes.c_void_p; k.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]; k.CloseHandle.argtypes = [ctypes.c_void_p]
        h = k.CreateFileW(str(path), 0x80000000, 0, None, 3, 0x80, None)                                                   # read, share with nobody, only if it is there
        if h in (None, ctypes.c_void_p(-1).value): return True
        k.CloseHandle(h); return False
    def rename(self, a, b): os.rename(a, b)                                                                            # on Windows this fails when b is there, and never copies to another disk
    def lock(self, f):
        import msvcrt
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)                                                                  # gone with the process, also after a power cut
    def picture(self, a, b, kind): return M.powershell(PICTURE, 60, OLY_A=str(a), OLY_B=str(b), OLY_K=kind).strip() == "ok"


now = Box()
