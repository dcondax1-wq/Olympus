"""No console flashes from OUR Windows Scheduled Tasks (night-noflash 2026-12-05, owner: "a CMD is like flashing constantly
coming up on my computer").

engine/nowindow.py hides the children of our python programs. The other flashes come from the tasks themselves: a task that
runs in the owner's session (logon type Interactive) and starts a console program (powershell.exe, cmd.exe / a .bat, python.exe,
w32tm.exe ...) shows a black window for a moment, even with `-WindowStyle Hidden` (powershell hides itself only after it started).
A task that runs as SYSTEM, S4U or "whether the user is logged on or not" never shows a window (not the owner's desktop).

What it does (once a day at most, from the bot server's report keeper, and on Telegram `/flash fix`):
  * lists the tasks whose NAME the repo's own scripts make (tools/task_audit.OUR_TASKS, exact names; any other task is never
    read for a change and never touched),
  * for each of them that would show a console: python.exe -> pythonw.exe next to it; anything else -> wscript.exe //B //Nologo
    tools\\bat\\hidden.vbs <program> <args> (no window at all; it waits and returns the exit code, so the schedule, user,
    time limit and restart-on-failure stay the same). Changed with PowerShell Set-ScheduledTask (the action only).
  * a task that needs Administrator to change (OlympusClock, the SYSTEM care tasks) is never tried; when one of those would show a
    console it is only named ("needs admin": FIX_CLOCK.bat / PC_CARE.bat once as administrator puts it right).
Idempotent (a hidden action is left alone), logs to logs/task_hide.log, state data/pc_report/task_hide.json, never raises.
Windows only; elsewhere it reports "not Windows". Never arms, starts, stops or routes anything.
  python -X utf8 -m engine.task_hide            the check (read-only): every task of ours, its program, hidden or not
  python -X utf8 -m engine.task_hide --fix      the repair now (ignores the once-a-day gate)
Tests: tests/test_task_hide.py.
"""
from __future__ import annotations

import base64
import json
import ntpath
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "logs", "task_hide.log")
STATE = os.path.join(ROOT, "data", "pc_report", "task_hide.json")
VBS = os.path.join(ROOT, "tools", "bat", "hidden.vbs")
# changing these needs Administrator (SYSTEM tasks made by FIX_CLOCK.bat / PC care): never tried, only named
ADMIN_TASKS = {"OlympusClock": "FIX_CLOCK.bat (right-click, Run as administrator)",
               "LiquidityEngine-WeeklyCare": "tools\\bat\\PC_CARE.bat as administrator",
               "LiquidityEngine-IndexPause": "tools\\bat\\PC_CARE.bat as administrator",
               "LiquidityEngine-IndexResume": "tools\\bat\\PC_CARE.bat as administrator"}
# programs that open a console window when started in the owner's session
CONSOLE_EXE = {"powershell.exe", "pwsh.exe", "cmd.exe", "python.exe", "py.exe", "python3.exe", "w32tm.exe", "schtasks.exe",
               "git.exe", "tasklist.exe", "taskkill.exe", "powercfg.exe", "robocopy.exe", "conhost.exe", "bash.exe", "node.exe",
               "net.exe", "netsh.exe", "sc.exe", "reg.exe", "tailscale.exe", "ssh.exe", "curl.exe"}
CONSOLE_EXT = (".bat", ".cmd", ".ps1")
HIDDEN_EXE = {"pythonw.exe", "pyw.exe", "wscript.exe", "javaw.exe"}
QUIET_LOGON = {"s4u", "serviceaccount", "password"}      # not the owner's desktop: no window can show
QUIET_USER = {"system", "nt authority\\system", "local service", "nt authority\\localservice", "network service",
              "nt authority\\networkservice", "localsystem"}
CREATE_NO_WINDOW = 0x08000000


def our_names() -> list:
    try:
        from tools import task_audit
        return sorted(task_audit.OUR_TASKS)
    except Exception:  # noqa: BLE001
        return ["OlympusPCReport", "OlympusLiveSite", "OlympusPublishNQ", "LiquidityEngineOps", "LiquidityEngine",
                "LiquidityEngine-Keeper", "LiquidityEngine-WeeklyCare", "LiquidityEngine-IndexPause",
                "LiquidityEngine-IndexResume", "LiquidityEngineWake", "LiquidityEngineSleep", "OlympusWakeDaily", "OlympusClock",
                "OlympusWeeklyBackup", "OlympusAgencyMail", "OlympusMoneyInbox", "LE Money Engine", "Kalshi to Jarvis"]


# ------------------------------------------------------------------ pure part (tests)
def _base(exe: str) -> str:
    e = str(exe or "").strip().strip('"').replace("/", "\\")
    return e.rsplit("\\", 1)[-1].lower()


def split_args(s: str) -> list | None:
    """Windows-style split of an argument line (quotes group, no backslash escapes). None when hidden.vbs could not pass it on
    unchanged (an empty "" argument or a quote inside an argument)."""
    out, cur, q, had = [], [], False, False
    for ch in str(s or ""):
        if ch == '"':
            q, had = not q, True
            continue
        if ch in " \t" and not q:
            if cur or had:
                out.append("".join(cur))
            cur, had = [], False
            continue
        cur.append(ch)
    if q:
        return None
    if cur or had:
        out.append("".join(cur))
    if any(a == "" for a in out):
        return None
    return out


def classify(task: dict) -> dict:
    """{"hidden": bool, "why": str, "visible": [action indexes]} for one task {"name", "logon", "user", "actions": [...]}."""
    logon = str(task.get("logon") or "").strip().lower()
    user = str(task.get("user") or "").strip().lower()
    if logon in QUIET_LOGON or user in QUIET_USER:
        return {"hidden": True, "why": f"runs as {task.get('user') or '?'} ({task.get('logon') or '?'}): never on your screen",
                "visible": []}
    vis = []
    for i, a in enumerate(task.get("actions") or []):
        b = _base(a.get("exe"))
        if b in HIDDEN_EXE:
            continue
        if b in CONSOLE_EXE or b.endswith(CONSOLE_EXT):
            vis.append(i)
    if vis:
        names = ", ".join(_base((task.get("actions") or [])[i].get("exe")) for i in vis)
        return {"hidden": False, "why": f"starts {names} in your session: a console flashes", "visible": vis}
    exes = ", ".join(_base(a.get("exe")) for a in task.get("actions") or []) or "nothing"
    return {"hidden": True, "why": f"starts {exes}: no console", "visible": []}


def new_action(a: dict, vbs: str = VBS, exists=os.path.exists) -> dict | None:
    """The hidden replacement of one visible action, or None when it cannot be made (then it is only reported)."""
    exe = str(a.get("exe") or "").strip().strip('"')
    args = str(a.get("args") or "")
    b = _base(exe)
    if b in ("python.exe", "py.exe", "python3.exe"):
        d = ntpath.dirname(exe.replace("/", "\\")) if ("\\" in exe or "/" in exe) else ""
        w = (d + "\\" if d else "") + ("pyw.exe" if b == "py.exe" else "pythonw.exe")
        if not d or exists(w):
            return {"exe": w, "args": args, "wd": a.get("wd") or ""}
    toks = split_args(args)
    if toks is None or not exists(vbs):
        return None
    q = (lambda t: f'"{t}"' if (" " in t or "\t" in t) else t)
    return {"exe": "wscript.exe" if not exists(_wscript()) else _wscript(),
            "args": " ".join(["//B", "//Nologo", f'"{vbs}"', f'"{exe}"'] + [q(t) for t in toks]),
            "wd": a.get("wd") or ""}


def _wscript() -> str:
    return os.path.join(os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows", "System32", "wscript.exe")


def plan(tasks: list, vbs: str = VBS, exists=os.path.exists, names=None) -> dict:
    """What a repair does: {"rows": [per task of ours], "fix": [{"name", "path", "actions"}], "admin": [...], "stuck": [...]}.
    Tasks whose name is not ours are dropped here (never changed, never listed)."""
    ours = set(names if names is not None else our_names())
    rows, fix, admin, stuck = [], [], [], []
    for t in tasks or []:
        n = str(t.get("name") or "")
        if n not in ours:
            continue
        c = classify(t)
        acts = t.get("actions") or []
        row = {"name": n, "exe": ", ".join(_base(a.get("exe")) for a in acts) or "-", "hidden": c["hidden"], "why": c["why"]}
        rows.append(row)
        if c["hidden"]:
            continue
        if n in ADMIN_TASKS:
            admin.append({"name": n, "how": ADMIN_TASKS[n]})
            row["todo"] = "needs admin: " + ADMIN_TASKS[n]
            continue
        new = []
        for i, a in enumerate(acts):
            if i in c["visible"]:
                na = new_action(a, vbs, exists)
                if na is None:
                    new = None
                    break
                new.append(na)
            else:
                new.append({"exe": a.get("exe") or "", "args": a.get("args") or "", "wd": a.get("wd") or ""})
        if new is None:
            stuck.append(n)
            row["todo"] = "could not be wrapped (its arguments): left as it is"
            continue
        fix.append({"name": n, "path": t.get("path") or "\\", "actions": new})
        row["todo"] = "fix: run hidden"
    return {"rows": rows, "fix": fix, "admin": admin, "stuck": stuck}


def _psq(s: str) -> str:
    return "'" + str(s or "").replace("'", "''") + "'"


def set_script(item: dict) -> str:
    """The PowerShell that swaps the actions of one task (nothing else of the task changes)."""
    parts = []
    for a in item["actions"]:
        p = f"New-ScheduledTaskAction -Execute {_psq(a['exe'])}"
        if a.get("args"):
            p += f" -Argument {_psq(a['args'])}"
        if a.get("wd"):
            p += f" -WorkingDirectory {_psq(a['wd'])}"
        parts.append("(" + p + ")")
    return (f"$ErrorActionPreference='Stop'; $a=@({', '.join(parts)}); "
            f"Set-ScheduledTask -TaskName {_psq(item['name'])} -TaskPath {_psq(item['path'])} -Action $a | Out-Null")


def list_script(names: list) -> str:
    n = ",".join(_psq(x) for x in names)
    return ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; $n=@(" + n + "); "
            "$r=@(Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { $n -contains $_.TaskName } | ForEach-Object { "
            "[pscustomobject]@{ name=[string]$_.TaskName; path=[string]$_.TaskPath; logon=[string]$_.Principal.LogonType; "
            "user=[string]$_.Principal.UserId; actions=@($_.Actions | Where-Object { $_.Execute } | ForEach-Object { "
            "[pscustomobject]@{ exe=[string]$_.Execute; args=[string]$_.Arguments; wd=[string]$_.WorkingDirectory } }) } }); "
            "ConvertTo-Json -InputObject $r -Depth 5 -Compress")


def parse_list(out: str) -> list:
    try:
        s = str(out or "").strip()
        j = json.loads(s[s.find("["):] if "[" in s else s) if s else []
    except Exception:  # noqa: BLE001
        return []
    if isinstance(j, dict):
        j = [j]
    res = []
    for t in j if isinstance(j, list) else []:
        if not isinstance(t, dict):
            continue
        acts = t.get("actions") or []
        if isinstance(acts, dict):
            acts = [acts]
        res.append({"name": str(t.get("name") or ""), "path": str(t.get("path") or "\\"), "logon": str(t.get("logon") or ""),
                    "user": str(t.get("user") or ""),
                    "actions": [{"exe": str(a.get("exe") or ""), "args": str(a.get("args") or ""), "wd": str(a.get("wd") or "")}
                                for a in acts if isinstance(a, dict)]})
    return res


# ------------------------------------------------------------------ the PC part
def _ps_argv(script: str) -> list:
    ps = os.path.join(os.environ.get("SystemRoot") or r"C:\Windows", "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    enc = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return [ps, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-EncodedCommand", enc]


def default_run(script: str, timeout: int = 60):
    """(returncode, stdout) of one hidden PowerShell; never raises."""
    try:
        kw = {"creationflags": CREATE_NO_WINDOW} if os.name == "nt" else {}
        r = subprocess.run(_ps_argv(script), capture_output=True, timeout=timeout, cwd=ROOT, **kw)
        return r.returncode, (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")[-400:]
    except Exception as e:  # noqa: BLE001
        return -1, e.__class__.__name__


def _log(lines: list, path: str | None = None) -> None:
    try:
        p = path or LOG
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as fh:
            for ln in lines:
                fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {ln}\n")
    except Exception:  # noqa: BLE001
        pass


def _read_state(path: str | None = None) -> dict:
    try:
        with open(path or STATE, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _save_state(d: dict, path: str | None = None) -> None:
    try:
        fp = path or STATE
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        tmp = fp + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)
        try:
            from . import fsutil
        except ImportError:
            import fsutil  # run from inside engine/ (no package)
        fsutil.replace(tmp, fp)
    except Exception:  # noqa: BLE001
        pass


def check(run=None, is_windows=None, vbs: str = VBS, exists=os.path.exists) -> dict:
    """Read-only: {"ok", "rows", "fix", "admin", "stuck"} for the tasks of ours on this PC."""
    run = run or default_run
    if not ((os.name == "nt") if is_windows is None else is_windows):
        return {"ok": False, "why": "not Windows: nothing to check"}
    names = our_names()
    rc, out = run(list_script(names), 90)
    if rc != 0:
        return {"ok": False, "why": "could not list the scheduled tasks"}
    return {"ok": True, **plan(parse_list(out), vbs, exists, names)}


def repair(run=None, is_windows=None, vbs: str = VBS, exists=os.path.exists, log_path: str | None = None,
           state_path: str | None = None, force: bool = False, today: str | None = None) -> dict:
    """The once-a-day repair (force=True: now). Never raises."""
    try:
        day = today or time.strftime("%Y-%m-%d")
        st = _read_state(state_path)
        if not force and st.get("day") == day:
            return {"ok": True, "skipped": "already ran today", **(st.get("last") or {})}
        r = check(run, is_windows, vbs, exists)
        if not r.get("ok"):
            return r
        run = run or default_run
        lines, done, failed = [], [], []
        for item in r["fix"]:
            rc, out = run(set_script(item), 60)
            if rc == 0:
                done.append(item["name"])
                lines.append(f"{item['name']}: now runs hidden ({item['actions'][0]['exe']})")
            else:
                why = "needs admin" if ("denied" in out.lower() or "0x80070005" in out) else "failed"
                failed.append({"name": item["name"], "why": why})
                lines.append(f"{item['name']}: could NOT be changed ({why}); it still flashes. "
                             + ("Run its setup .bat once as administrator." if why == "needs admin" else ""))
        for a in r["admin"]:
            lines.append(f"{a['name']}: shows a console but needs admin to change: {a['how']}")
        for n in r["stuck"]:
            lines.append(f"{n}: shows a console; its arguments cannot be wrapped, left as it is")
        if lines:
            _log(lines, log_path)
        res = {"ok": True, "fixed": done, "failed": failed, "admin": r["admin"], "stuck": r["stuck"], "rows": r["rows"]}
        _save_state({"day": day, "t": int(time.time()), "last": {"fixed": done, "failed": failed, "admin": r["admin"],
                                                                  "stuck": r["stuck"], "rows": r["rows"]}}, state_path)
        return res
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "why": f"{e.__class__.__name__}"}


def text(r: dict, limit: int = 3500) -> str:
    """The phone answer (Telegram /flash): one line per task of ours."""
    if not r.get("ok"):
        return f"Flash check: {r.get('why') or 'could not run'}."
    rows = r.get("rows") or []
    bad = [x for x in rows if not x.get("hidden")]
    out = [f"Flash check: {len(rows)} task(s) of ours, {len(bad)} would flash a console."]
    for x in rows:
        out.append(f"{'OK ' if x.get('hidden') else 'FLASH '} {x['name']}: {x['exe']}"
                   + (f" ({x['todo']})" if x.get("todo") and not x.get("hidden") else ""))
    if r.get("fixed"):
        out.append("Fixed now: " + ", ".join(r["fixed"]))
    for f in r.get("failed") or []:
        out.append(f"Not changed: {f['name']} ({f['why']})")
    if bad and "fixed" not in r:
        out.append("Send /flash fix to switch ours to hidden (only our own task names; admin ones are only named).")
    return "\n".join(out)[:limit]


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    r = repair(force=True) if "--fix" in argv else check()
    print(text(r))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
