"""Sign-in keys live in the computer's own safe place and nowhere else: macOS Keychain, Windows Credential Manager. Never a file, never a log.
On a computer with neither, nothing is saved and the sign-in is refused."""
import ctypes, json, subprocess, sys
from ..tools import Refused

NAME = "olympus-core"


def _mac(cmd):                                            # through stdin: a key on the command line would show in the process list
    return subprocess.run(["/usr/bin/security", "-i"], input=cmd + "\n", capture_output=True, text=True, timeout=30)


class _Cred(ctypes.Structure):
    _fields_ = [("Flags", ctypes.c_uint32), ("Type", ctypes.c_uint32), ("TargetName", ctypes.c_wchar_p), ("Comment", ctypes.c_wchar_p), ("LastWritten", ctypes.c_uint64), ("BlobSize", ctypes.c_uint32),
                ("Blob", ctypes.c_void_p), ("Persist", ctypes.c_uint32), ("AttributeCount", ctypes.c_uint32), ("Attributes", ctypes.c_void_p), ("TargetAlias", ctypes.c_wchar_p), ("UserName", ctypes.c_wchar_p)]


def usable(): return sys.platform in ("darwin", "win32")


def put(name, value):
    blob = json.dumps(value).encode(); ok = False
    if len(blob) > 1900: raise Refused("That sign-in is too long to store safely.")
    if sys.platform == "darwin": ok = _mac(f'add-generic-password -U -s "{NAME}" -a "{name}" -X {blob.hex()}').returncode == 0 and get(name) == value
    elif sys.platform == "win32":
        buf = ctypes.create_string_buffer(blob, len(blob)); c = _Cred(Type=1, TargetName=f"{NAME}/{name}", BlobSize=len(blob), Blob=ctypes.cast(buf, ctypes.c_void_p), Persist=2, UserName=name)
        ok = bool(ctypes.windll.advapi32.CredWriteW(ctypes.byref(c), 0))
    if not ok: raise Refused("This computer has no safe place for a sign-in (Mac Keychain or Windows Credential Manager), so I did not keep it.", "not_ready")


def get(name):
    if sys.platform == "darwin":
        r = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", NAME, "-a", name, "-w"], capture_output=True, text=True, timeout=30)
        return json.loads(r.stdout) if r.returncode == 0 and r.stdout.startswith("{") else None
    if sys.platform == "win32":
        p, w = ctypes.POINTER(_Cred)(), ctypes.windll.advapi32
        if not w.CredReadW(f"{NAME}/{name}", 1, 0, ctypes.byref(p)): return None
        try: return json.loads(ctypes.string_at(p.contents.Blob, p.contents.BlobSize))
        finally: w.CredFree(p)


def drop(name):
    if sys.platform == "darwin": _mac(f'delete-generic-password -s "{NAME}" -a "{name}"')
    elif sys.platform == "win32": ctypes.windll.advapi32.CredDeleteW(f"{NAME}/{name}", 1, 0)
