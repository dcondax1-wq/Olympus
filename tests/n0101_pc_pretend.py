"""The engine on a pretend Windows PC for tests/test_n0101_pc_page.cjs:   python3 tests/n0101_pc_pretend.py <port> <home folder>      prints "up"; what was opened goes to <home>/opened.txt"""
import os, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); h = pathlib.Path(sys.argv[2]).resolve(); os.environ.update(HOME=str(h), OLYMPUS_HOME=str(h / ".olympus"), OLYMPUS_TEST="1", OLYMPUS_NO_BROWSER="1", OLYMPUS_PORT=sys.argv[1])
from core import server, tools, tools_mac as M          # noqa: E402
tools.load(); from core.win import box, hands; from tests.test_n0101_pc_jobs import JPG, Pretend; from tests.test_p0101_pchands_kit import Fake          # noqa: E402
b = Pretend(h); note = lambda x: open(h / "opened.txt", "a").write(str(x) + "\n")
b.open = lambda p: note(pathlib.Path(p).name); b.show = lambda p: note(pathlib.Path(p).name); box.now = b; hands.now = Fake(("chrome.exe", "JARVIS - Google Chrome"), ("notepad.exe", "letter.txt - Notepad"), ("Spotify.exe", "Song A - K1"), ("NinjaTrader.exe", "Control Center")); b.link = hands.now.link
M.WIN, M.MAC, M.OS = True, False, "win"; M.memory = lambda: (61 * 80_000_000, 8_000_000_000); M.up = lambda: 260_000; M.cpu = lambda: 12; M.apps = lambda: {"Google Chrome": "Chrome"}; M.browse = note; M.app_open = lambda ctx, app, role="": (note(app), {"say": f"Opening {app}.", "app": app})[1]
for d in ("Downloads", "Desktop", "Documents", "Pictures"): (h / d).mkdir(exist_ok=True)
for n, t, days in (("roof invoice.txt", b"Invoice for the roof, due June 3", 40), ("holiday.jpg", JPG, 40), ("fresh.txt", b"new", 0)): p = h / "Downloads" / n; p.write_bytes(t); os.utime(p, (time.time() - days * 86400,) * 2)
s = server.serve(int(sys.argv[1])); print("up", flush=True); s.serve_forever()
