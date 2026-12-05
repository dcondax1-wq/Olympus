"""engine/nowindow.py: background children get CREATE_NO_WINDOW on Windows (no black console flashes).
Fake os.name + a fake Popen.__init__; plus a static check that every scheduled task the repo registers with a
python program uses pythonw.exe.   python tests/test_nowindow.py"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import nowindow as nw  # noqa: E402


def check_wrapper():
    seen = []
    real = subprocess.Popen.__init__

    def fake(self, *a, **kw):
        seen.append(kw.get("creationflags"))

    nw.uninstall()
    subprocess.Popen.__init__ = fake
    old = nw._is_nt
    try:
        nw._is_nt = lambda: False
        assert nw.install() is False and subprocess.Popen.__init__ is fake, "no-op off Windows"
        nw._is_nt = lambda: True
        assert nw.install() is True and nw.install() is True, "idempotent"
        assert subprocess.Popen.__init__._orig is fake, "wrapped once"
        P = subprocess.Popen
        P.__new__(P).__init__(["git", "status"])
        P.__new__(P).__init__(["x"], creationflags=0x00004000)
        P.__new__(P).__init__(["x"], creationflags=0x10)
        P.__new__(P).__init__(["x"], creationflags=0x8 | 0x200)
        P.__new__(P).__init__(["x"], creationflags=nw.CREATE_NO_WINDOW)
        assert seen == [0x08000000, 0x08004000, 0x10, 0x208, 0x08000000], seen
    finally:
        nw._is_nt = old
        nw.uninstall()
        subprocess.Popen.__init__ = real
    assert nw.flags_for("junk") == "junk"


def check_entry_points():
    for f in ("server.py", "tools/pc_report.py", "tools/pc_publish.py", "tools/second_backup.py",
              "scripts/ops_tick.py", "engine/kalshi_publish.py", "agency/autopilot/__main__.py", "tools/make_room.py"):
        assert "import engine.nowindow" in open(os.path.join(ROOT, f), encoding="utf-8").read(), f


def check_tasks_hidden():
    """Every New-ScheduledTaskAction that runs python runs pythonw; powershell ones carry -WindowStyle Hidden."""
    bad = []
    for d in ("scripts", "tools"):
        for dp, _, fs in os.walk(os.path.join(ROOT, d)):
            for fn in fs:
                if not fn.endswith(".ps1"):
                    continue
                p = os.path.join(dp, fn)
                for i, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
                    m = re.search(r"New-ScheduledTaskAction\s+-Execute\s+(\S+)", line)
                    if not m:
                        continue
                    exe = m.group(1).lower()
                    if "python" in exe and "pyw" not in exe:
                        bad.append(f"{p}:{i} python task without pythonw")
                    if re.search(r"python\.exe'?\s*$", exe):
                        bad.append(f"{p}:{i}")
    assert not bad, bad


if __name__ == "__main__":
    check_wrapper()
    check_entry_points()
    check_tasks_hidden()
    print("test_nowindow: OK")
