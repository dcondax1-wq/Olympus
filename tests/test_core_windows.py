"""The PC runs Windows: the core must start there even though parts are made for the Mac. Simulated: the modules and calls Windows does not have are taken away first.
   python3 -m unittest tests.test_core_windows"""
import os, pathlib, re, subprocess, sys, tempfile, unittest
PC = """
import sys, os, ssl, zoneinfo, sysconfig, asyncio, ctypes, multiprocessing, sqlite3, http.server, urllib.request, webbrowser, shutil
sysconfig.get_config_vars(); zoneinfo.TZPATH
for m in ("fcntl", "termios", "pwd", "grp", "resource"): sys.modules[m] = None
ssl.enum_certificates = lambda store: []; sys.platform = "win32"; [delattr(os, n) for n in ("getuid", "killpg", "getpgid", "setsid") if hasattr(os, n)]
from core import tools, server
tools.load(); assert not tools.BROKEN, tools.BROKEN
for n in ("today", "morning_brief", "task_list", "find_all"):
    r = tools.call(n, {"text": "x"} if n == "find_all" else {}); assert r["say"], n
r = tools.call("clean_preview"); assert r["kind"] == "not_ready" and "Mac" in r["say"], r
assert server.status()["broken"] == {}; print("fine")
"""


class Windows(unittest.TestCase):
    def test_the_core_starts_and_the_mac_parts_refuse_politely(self):
        r = subprocess.run([sys.executable, "-c", PC], capture_output=True, text=True, timeout=60, cwd=pathlib.Path(__file__).parent.parent, env={**os.environ, "OLYMPUS_HOME": tempfile.mkdtemp()}); self.assertEqual("fine", r.stdout.strip()[-4:], r.stderr[-1500:])

    def test_no_date_format_windows_refuses(self):
        root = pathlib.Path(__file__).parent.parent; bad = [str(f.relative_to(root)) for d in ("core", "connector", "friday", "agency/os") for f in (root / d).rglob("*.py") if ".venv" not in f.parts and re.search(r"%-[a-zA-Z]", re.sub(r"%-d is not used.*", "", f.read_text("utf-8")))]
        self.assertEqual([], bad, "use store.nice(x, '%b %d'): %-d fails on Windows")


if __name__ == "__main__": unittest.main()
