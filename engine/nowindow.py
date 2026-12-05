"""No console flashes on Windows (owner 2026-12-03 "black CMDs constantly pop up on my screen").

Importing anything from engine runs auto() (engine/__init__.py): every BACKGROUND python process (pythonw, a detached child,
a task, a hidden console) is covered; a visible console window (the owner's .bat menus) is left alone. Entry points outside
engine/ (server.py, tools/*.py that run git) import engine.nowindow at the top.
On Windows it wraps subprocess.Popen so a child started with no window flags (git, schtasks, tasklist, netsh,
powershell, python ...) gets CREATE_NO_WINDOW: from a pythonw / hidden parent each such child otherwise opens its
own black console for a moment. A call that asks for CREATE_NEW_CONSOLE (0x10) or DETACHED_PROCESS (0x8) is left
alone (a window the owner is meant to see). Not for the owner's .bat consoles (go.py menus): their children print
into his window. No-op off Windows; idempotent; never raises. Trading behaviour is untouched."""
import os
import subprocess

CREATE_NO_WINDOW = 0x08000000
_KEEP = 0x00000010 | 0x00000008          # CREATE_NEW_CONSOLE | DETACHED_PROCESS
_CREATIONFLAGS_POS = 12                   # index of creationflags in Popen(args, bufsize, ..., creationflags)


def _is_nt() -> bool:
    return os.name == "nt"


def flags_for(flags) -> int:
    """The creationflags a background child gets: CREATE_NO_WINDOW OR'ed in unless a visible console is asked for."""
    try:
        f = int(flags or 0)
    except Exception:
        return flags
    return f if f & _KEEP else f | CREATE_NO_WINDOW


def install() -> bool:
    """Wrap subprocess.Popen.__init__ once (Windows only). True when the wrapper is in place."""
    try:
        if not _is_nt():
            return False
        cur = subprocess.Popen.__init__
        if getattr(cur, "_nowindow", False):
            return True
        orig = cur

        def __init__(self, *args, **kw):
            try:
                if len(args) <= _CREATIONFLAGS_POS:          # never fight a positional creationflags
                    kw["creationflags"] = flags_for(kw.get("creationflags", 0))
            except Exception:
                pass
            return orig(self, *args, **kw)

        __init__._nowindow = True
        __init__._orig = orig
        subprocess.Popen.__init__ = __init__
        return True
    except Exception:
        return False


def _console_visible() -> bool:
    """True only when this process sits in a console window the owner can SEE (a .bat / go.py menu window): its children
    print there and never flash. No console (pythonw, DETACHED_PROCESS children, Task Scheduler) or a hidden one -> False."""
    try:
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        return bool(hwnd) and bool(ctypes.windll.user32.IsWindowVisible(hwnd))
    except Exception:
        return False


def auto() -> bool:
    """night-noflash 2026-12-05 (owner: the flashing window is git.exe): install() for every BACKGROUND python process that
    imports anything from engine (engine/__init__.py calls this), so a detached / pythonw process's git, schtasks, tasklist ...
    never opens a console. Left off in a visible console window (the owner's .bat menus), where children print into it."""
    try:
        if not _is_nt() or _console_visible():
            return False
        return install()
    except Exception:
        return False


def uninstall() -> None:
    """Undo install() (tests)."""
    try:
        cur = subprocess.Popen.__init__
        if getattr(cur, "_nowindow", False):
            subprocess.Popen.__init__ = cur._orig
    except Exception:
        pass


auto()
