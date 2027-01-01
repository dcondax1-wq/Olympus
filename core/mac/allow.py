"""May this program press keys and move windows, and may it see the screen? macOS decides per program; only he can flip the switch. This file looks, lets macOS ask him, and opens the right place in System Settings.
Nothing here can switch anything on. None = not a Mac, or macOS gave no answer.
AXIsProcessTrusted, AXIsProcessTrustedWithOptions + kAXTrustedCheckOptionPrompt (the dialog; it answers at once, not after his click): developer.apple.com/documentation/applicationservices/1459186-axisprocesstrustedwithoptions
CGPreflightScreenCaptureAccess (looks, never asks): developer.apple.com/documentation/coregraphics/cgpreflightscreencaptureaccess(). It speaks for this program only; the pictures are taken by "Olympus Helper" (core/mac/ears.py), which macOS asks about by itself.
The list had three names: Accessibility up to macOS 26, Device Control and Data Access in 27.0, System & App Protection Override since 27.3, where he picks the program with the plus: developer.apple.com/news?id=oqng0zjk, support.apple.com/149699."""
import os, pathlib, re, subprocess, sys
from ..tools import Refused

MAC = sys.platform == "darwin"
LINK = "x-apple.systempreferences:com.apple.preference.security?"                     # the address of Privacy & Security; since macOS 27.3 the old one stops at the top of it, the new one still opens the lists (developer.apple.com/forums/thread/858112)
LINK27 = "x-apple.systempreferences:com.apple.settings.PrivacySecurity.extension?"
PANES = {"keys": "Privacy_Accessibility", "apps": "Privacy_Automation", "screen": "Privacy_ScreenCapture"}


def lib(name):
    """one of Apple's own frameworks"""
    import ctypes
    return ctypes.CDLL(f"/System/Library/Frameworks/{name}.framework/{name}")
def look(name, fn):
    """a question without input -> True, False or None"""
    if not MAC: return None
    try: import ctypes; f = getattr(lib(name), fn); f.argtypes, f.restype = [], ctypes.c_ubyte; return bool(f())
    except Exception: return None                                                    # an old macOS without this question, or a fault: not known
def program():
    """the name macOS shows in its list"""
    try: p = os.path.realpath(sys.executable or "")
    except OSError: p = ""
    return "Python" if "/Python.framework/" in p else pathlib.Path(p).name or "python3"          # the Python of python.org runs as Python.app
def state(): return {"keys": look("ApplicationServices", "AXIsProcessTrusted"), "screen": look("CoreGraphics", "CGPreflightScreenCaptureAccess"), "program": program()}


def ask():
    """macOS's own dialog, with its button to System Settings -> allowed already? None = it could not be asked"""
    if not MAC: return None
    try:
        import ctypes; P = ctypes.c_void_p; A, F = lib("ApplicationServices"), lib("CoreFoundation"); at = lambda n: ctypes.addressof(ctypes.c_char.in_dll(F, n))
        F.CFDictionaryCreate.argtypes, F.CFDictionaryCreate.restype = [P, P, P, ctypes.c_long, P, P], P; F.CFRelease.argtypes, F.CFRelease.restype = [P], None; A.AXIsProcessTrustedWithOptions.argtypes, A.AXIsProcessTrustedWithOptions.restype = [P], ctypes.c_ubyte
        k, v = (P * 1)(P.in_dll(A, "kAXTrustedCheckOptionPrompt").value), (P * 1)(P.in_dll(F, "kCFBooleanTrue").value)
        d = F.CFDictionaryCreate(None, k, v, 1, at("kCFTypeDictionaryKeyCallBacks"), at("kCFTypeDictionaryValueCallBacks"))
        if not d: return None
        try: return bool(A.AXIsProcessTrustedWithOptions(d))
        finally: F.CFRelease(d)
    except Exception: return None


_mac = []
def version():
    """(27, 3); () = not a Mac. Asked once, from sw_vers: a program built for an older macOS is told an older number"""
    if MAC and not _mac:
        try: _mac.append(tuple(map(int, re.findall(r"\d+", subprocess.run(["/usr/bin/sw_vers", "-productVersion"], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL).stdout)[:2])))
        except (OSError, subprocess.TimeoutExpired): return ()
    return _mac[0] if _mac else ()
def place():
    """what the list is called on this macOS"""
    v = version(); return "Accessibility" if v < (27,) else "Device Control and Data Access" if v < (27, 3) else "System & App Protection Override"
def pane(which):
    """one of three pages of System Settings, never another address -> did it open?"""
    if which not in PANES: raise Refused("I open only three pages of Settings: keys, apps and screen.", "bad_input")
    if not MAC: return False
    try: return subprocess.run(["/usr/bin/open", (LINK if version() < (27,) else LINK27) + PANES[which]], capture_output=True, timeout=20, stdin=subprocess.DEVNULL).returncode == 0
    except (OSError, subprocess.TimeoutExpired): return False
