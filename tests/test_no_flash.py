"""No black console flashes (night-noflash 2026-12-05, owner: the flashing window is git.exe). Pure text checks:
  * every python file outside engine/ that runs git imports engine (engine/__init__ installs engine/nowindow for background
    processes), so a pythonw / detached process's git never opens a console,
  * engine/__init__.py wires engine.nowindow; nowindow's auto() skips a visible console window,
  * tools/bat/NO_FLASH.bat + scripts/no_flash.ps1 + scripts/hidden_run.vbs: the one-shot repair knows every task name the repo
    registers, only changes the action, never touches the bot / NinjaTrader processes.
    python -X utf8 -m tests.test_no_flash
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

RES = []
SKIP_DIRS = {"tests", "research", ".git", "node_modules", "__pycache__", "data", "logs"}
GIT = re.compile(r"""["']git(?:\.exe)?["']|\bos\.popen\(\s*f?["']git |^\s*import git\b|^\s*from git import""", re.M)
IMPORTS_ENGINE = re.compile(r"^\s*(?:import engine\b|from engine\b|from \.+\S* import|from \. import)", re.M)


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def check_git_callers():
    bad = []
    for dp, dns, fs in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".")]
        rel = os.path.relpath(dp, ROOT).replace("\\", "/")
        if rel == "engine" or rel.startswith("engine/"):
            continue
        for fn in fs:
            if not fn.endswith(".py"):
                continue
            s = open(os.path.join(dp, fn), encoding="utf-8", errors="replace").read()
            if GIT.search(s) and not IMPORTS_ENGINE.search(s):
                bad.append(f"{rel}/{fn}")
    check("every .py outside engine/ that runs git imports engine (engine.nowindow covers its git children)", not bad, bad)


def check_engine_init():
    s = open(os.path.join(ROOT, "engine", "__init__.py"), encoding="utf-8").read()
    nw = open(os.path.join(ROOT, "engine", "nowindow.py"), encoding="utf-8").read()
    check("engine/__init__.py imports nowindow (guarded)", "from . import nowindow" in s and "except Exception" in s)
    check("nowindow: importing it runs auto(), which skips a visible console window (the owner's .bat menus)",
          nw.rstrip().endswith("auto()") and "IsWindowVisible" in nw and "GetConsoleWindow" in nw)
    from engine import nowindow as nw_mod
    check("nowindow.auto is a no-op off Windows", nw_mod.auto() is False or os.name == "nt")


def check_no_flash_kit():
    ps = open(os.path.join(ROOT, "scripts", "no_flash.ps1"), encoding="utf-8").read()
    names = set(re.findall(r"'([^']+)'", ps[ps.index("$Ours = @("):ps.index("$ConsoleExe")]))
    reg = set()
    for d in ("scripts", "tools"):
        for dp, _, fs in os.walk(os.path.join(ROOT, d)):
            for fn in fs:
                if not fn.endswith(".ps1"):
                    continue
                s = open(os.path.join(dp, fn), encoding="utf-8", errors="replace").read()
                if "Register-ScheduledTask" not in s:
                    continue
                reg |= set(re.findall(r"\$(?:TaskName|KeeperTask|CareTask|IdxPause|IdxResume)\s*=\s*'([^']+)'", s))
                m = re.search(r"\$WakeTask, \$SleepTask, \$BotTask = '([^']+)', '([^']+)', '([^']+)'", s)
                if m:
                    reg |= set(m.groups())
    for f in ("tools/bat/MONEY_INBOX.bat", "tools/bat/RUN_MONEY.bat"):
        reg |= set(re.findall(r'/TN "([^"]+)"', open(os.path.join(ROOT, f), encoding="ascii").read()))
    try:
        from tools import task_audit
        reg |= set(task_audit.OUR_TASKS)
    except Exception:  # noqa: BLE001
        pass
    check("no_flash.ps1 knows every task name the repo registers", reg and reg <= names, sorted(reg - names))
    check("no_flash.ps1 changes only the action (Set-ScheduledTask -TaskName -TaskPath -Action), never stops a process",
          "Set-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -Action $new" in ps
          and not re.search(r"Stop-Process|taskkill|Unregister-ScheduledTask|-Principal|-Trigger", ps), "")
    check("no_flash.ps1: python.exe -> pythonw.exe, the rest through wscript hidden_run.vbs; SYSTEM / S4U left alone",
          "pythonw.exe" in ps and "//B //Nologo" in ps and "hidden_run.vbs" in ps and "'S4U'" in ps and "SYSTEM" in ps)
    check("no_flash.ps1: lists running bot console programs and writes logs/no_flash.txt; names the admin step",
          "Win32_Process" in ps and "no_flash.txt" in ps and "Run as administrator" in ps)
    vbs = open(os.path.join(ROOT, "scripts", "hidden_run.vbs"), "rb").read()
    check("scripts/hidden_run.vbs runs window style 0 (hidden), CRLF", b"sh.Run Trim(cmd), 0, False" in vbs
          and vbs.count(b"\n") == vbs.count(b"\r\n"))
    bat = open(os.path.join(ROOT, "tools", "bat", "NO_FLASH.bat"), "rb").read()
    check("tools/bat/NO_FLASH.bat: ASCII, CRLF, runs scripts\\no_flash.ps1, pauses",
          all(c < 128 for c in bat) and bat.count(b"\n") == bat.count(b"\r\n") and b"scripts\\no_flash.ps1" in bat and b"pause" in bat)


if __name__ == "__main__":
    check_git_callers()
    check_engine_init()
    check_no_flash_kit()
    n = len(RES)
    print(f"no_flash: {sum(RES)}/{n} {'ALL PASS' if all(RES) else 'FAILED'}")
    raise SystemExit(0 if all(RES) else 1)
