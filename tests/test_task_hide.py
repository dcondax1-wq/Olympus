"""No console flashes from our scheduled tasks (night-noflash 2026-12-05, engine/task_hide.py). Pure Python: a fake task list
and a fake PowerShell runner (no real Task Scheduler), plus static checks of every task definition in the repo.

    python -X utf8 -m tests.test_task_hide        (~1 s)
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import task_hide as TH, tg_cmd as TG  # noqa: E402
from tools import task_audit as TA  # noqa: E402

RES = []
VBS = r"C:\Users\Owner\Olympus\tools\bat\hidden.vbs"
PY = r"C:\Python313\python.exe"
PS = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"), flush=True)


def exists(p):
    return p in (VBS, r"C:\Python313\pythonw.exe") or p.lower().endswith("wscript.exe")


def T(name, exe, args="", logon="Interactive", user="PC\\Owner", wd=r"C:\Users\Owner\Olympus"):
    return {"name": name, "path": "\\", "logon": logon, "user": user, "actions": [{"exe": exe, "args": args, "wd": wd}]}


FAKE = [
    T("LiquidityEngine", PS, r'-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "C:\Users\Owner\Olympus\scripts\run_bot.ps1" -Port 8766 -Python "C:\Python313\python.exe"'),
    T("LiquidityEngine-Keeper", PS, "-NoProfile -File x.ps1", logon="S4U"),
    T("OlympusClock", r"C:\Windows\System32\w32tm.exe", "/resync /force", logon="ServiceAccount", user="SYSTEM"),
    T("OlympusPCReport", r"C:\Python313\pythonw.exe", '-X utf8 "C:\\o\\tools\\pc_report.py" --quiet --by task'),
    T("LE Money Engine", r"C:\Users\Owner\Olympus\tools\bat\RUN_MONEY.bat", "auto"),
    T("OlympusWakeDaily", "cmd.exe", "/c exit"),
    T("LiquidityEngineOps", PY, '-X utf8 "C:\\o\\scripts\\ops_tick.py"'),
    T("OlympusAgencyMail", PS, '-Command ""'),                          # an empty argument: cannot be wrapped
    T("Some Other App", "cmd.exe", "/c whatever"),                       # NOT ours: never listed, never changed
    T("GoogleUpdateTaskMachine", PS, "-File x.ps1"),
]


def check_pure():
    c = TH.classify(FAKE[0])
    check("classify: powershell in your session flashes; S4U / SYSTEM / pythonw do not",
          not c["hidden"] and TH.classify(FAKE[1])["hidden"] and TH.classify(FAKE[2])["hidden"] and TH.classify(FAKE[3])["hidden"], c)
    p = TH.plan(FAKE, VBS, exists, TA.OUR_TASKS)
    names = [r["name"] for r in p["rows"]]
    fixed = {f["name"]: f for f in p["fix"]}
    check("plan: tasks that are not ours by exact name are dropped (never listed, never changed)",
          "Some Other App" not in names and "GoogleUpdateTaskMachine" not in names and len(names) == 8, names)
    check("plan: fixes LiquidityEngine, LE Money Engine, OlympusWakeDaily, LiquidityEngineOps; not the hidden ones",
          set(fixed) == {"LiquidityEngine", "LE Money Engine", "OlympusWakeDaily", "LiquidityEngineOps"}, sorted(fixed))
    le = fixed["LiquidityEngine"]["actions"][0]
    toks = TH.split_args(le["args"])
    check("plan: powershell goes through wscript //B //Nologo hidden.vbs with the same program, arguments and folder",
          le["exe"].lower().endswith("wscript.exe") and toks[:4] == ["//B", "//Nologo", VBS, PS]
          and toks[4:] == TH.split_args(FAKE[0]["actions"][0]["args"]) and le["wd"] == FAKE[0]["actions"][0]["wd"], le)
    ops = fixed["LiquidityEngineOps"]["actions"][0]
    check("plan: python.exe becomes pythonw.exe next to it (same arguments)",
          ops["exe"] == r"C:\Python313\pythonw.exe" and ops["args"] == FAKE[6]["actions"][0]["args"], ops)
    bat = fixed["LE Money Engine"]["actions"][0]
    check("plan: a .bat runs through hidden.vbs", TH.split_args(bat["args"])[2:] == [VBS, FAKE[4]["actions"][0]["exe"], "auto"], bat)
    check("plan: arguments hidden.vbs cannot pass on unchanged are left alone and named",
          p["stuck"] == ["OlympusAgencyMail"] and "OlympusAgencyMail" not in fixed, p["stuck"])
    adm = TH.plan([T("OlympusClock", r"C:\Windows\System32\w32tm.exe", "/resync /force")], VBS, exists, TA.OUR_TASKS)
    check("plan: OlympusClock in your session is never changed (needs admin), only named with FIX_CLOCK.bat",
          not adm["fix"] and adm["admin"] and "FIX_CLOCK" in adm["admin"][0]["how"], adm)
    after = [dict(t, actions=fixed[t["name"]]["actions"]) if t["name"] in fixed else t for t in FAKE]
    p2 = TH.plan(after, VBS, exists, TA.OUR_TASKS)
    check("plan: idempotent (the fixed list again: nothing more to fix)", not p2["fix"], p2["fix"])
    nov = TH.plan(FAKE, VBS, lambda p: False, TA.OUR_TASKS)
    check("plan: no hidden.vbs on disk -> nothing wrapped (python.exe with no pythonw.exe stays too)", not nov["fix"], nov["fix"])
    s = TH.set_script({"name": "LE Money Engine", "path": "\\", "actions": [{"exe": "wscript.exe", "args": "a 'b'", "wd": "C:\\it's"}]})
    check("set_script: single quotes doubled, only the action is changed (Set-ScheduledTask -Action)",
          "'a ''b'''" in s and "'C:\\it''s'" in s and "Set-ScheduledTask -TaskName 'LE Money Engine' -TaskPath '\\' -Action $a" in s
          and "Principal" not in s and "Trigger" not in s, s)
    check("split_args: quotes group, an empty or unbalanced one refuses",
          TH.split_args('a "b c" d') == ["a", "b c", "d"] and TH.split_args('a ""') is None and TH.split_args('a "b') is None)
    one = TH.parse_list(json.dumps({"name": "X", "path": "\\", "logon": "Interactive", "user": "u",
                                    "actions": {"exe": "cmd.exe", "args": "/c", "wd": ""}}))
    check("parse_list: one task / one action (PowerShell's single-object JSON) and junk",
          one and one[0]["actions"][0]["exe"] == "cmd.exe" and TH.parse_list("junk") == [] and TH.parse_list("") == [], one)


def check_repair():
    calls = []

    def run(script, timeout):
        calls.append(script)
        if "Get-ScheduledTask" in script and "Set-ScheduledTask" not in script:
            return 0, json.dumps(FAKE)
        if "'LiquidityEngineOps'" in script:
            return 1, "Access is denied. (0x80070005)"
        return 0, ""

    with tempfile.TemporaryDirectory() as d:
        lg, st = os.path.join(d, "logs", "task_hide.log"), os.path.join(d, "state.json")
        r = TH.repair(run, True, VBS, exists, lg, st, today="2026-12-05")
        sets = [c for c in calls if "Set-ScheduledTask" in c]
        check("repair: Set-ScheduledTask only for our visible tasks (never a foreign name, never OlympusClock)",
              len(sets) == 4 and not any(n in c for c in sets for n in ("Some Other App", "GoogleUpdate", "OlympusClock")), sets)
        check("repair: a refused change is reported as needs admin, the rest are fixed",
              r["ok"] and sorted(r["fixed"]) == ["LE Money Engine", "LiquidityEngine", "OlympusWakeDaily"]
              and r["failed"] == [{"name": "LiquidityEngineOps", "why": "needs admin"}], r)
        log = open(lg, encoding="utf-8").read()
        check("repair: logs/ says what changed", "now runs hidden" in log and "could NOT be changed" in log, log)
        n = len(calls)
        r2 = TH.repair(run, True, VBS, exists, lg, st, today="2026-12-05")
        check("repair: at most once a day (second run the same day does nothing)", len(calls) == n and r2.get("skipped"), r2)
        TH.repair(run, True, VBS, exists, lg, st, today="2026-12-06")
        check("repair: the next day it looks again", len(calls) > n)
        check("repair: off Windows nothing runs", TH.repair(run, False, VBS, exists, lg, st, force=True)["ok"] is False)
        bad = TH.repair(lambda s, t: (_ for _ in ()).throw(RuntimeError("x")), True, VBS, exists, lg, st, force=True)
        check("repair: never raises", bad["ok"] is False, bad)
        txt = TH.text(r)
        check("text: one line per task of ours, FLASH marked", "FLASH" in txt and "LiquidityEngine" in txt and "Some Other" not in txt, txt)


def check_telegram():
    c, msg = TG.parse_text("/flash")
    c2, _ = TG.parse_text("/flash fix")
    _, bad = TG.parse_text("/flash now")
    check("telegram: /flash = the check, /flash fix = the repair, anything else refused",
          c == {"cmd": "flash", "arg": "check"} and c2 == {"cmd": "flash", "arg": "fix"} and bad and "/flash" in TG.HELP, (c, c2, bad))
    off = TG.nocmd_reply({"cmd": "flash", "arg": "check"}, {}, 1)
    check("telegram: answers off Windows without error", "Flash check" in off, off)


def _ps1_files():
    for d in ("scripts", "tools"):
        for dp, _, fs in os.walk(os.path.join(ROOT, d)):
            for fn in fs:
                if fn.endswith(".ps1"):
                    yield os.path.join(dp, fn)


def check_repo_tasks():
    """Every New-ScheduledTaskAction in the repo: pythonw / wscript, or a console program only under SYSTEM / S4U, or the
    fallback branch right after a hidden.vbs launch."""
    bad = []
    for p in _ps1_files():
        lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
        for i, line in enumerate(lines):
            m = re.search(r"New-ScheduledTaskAction\s+-Execute\s+(\S+)", line)
            if not m:
                continue
            exe = m.group(1).lower()
            if "pyw" in exe or "wscript" in exe:
                continue
            j = next((k for k in range(i, min(i + 25, len(lines))) if "Register-ScheduledTask" in lines[k]), i)
            block = "\n".join(lines[i:j + 1])
            if "'SYSTEM'" in block or "S4U" in block:
                continue
            if any("HiddenVbs" in lines[k] or "hidden.vbs" in lines[k] for k in range(max(0, i - 6), i)):
                continue
            bad.append(f"{os.path.relpath(p, ROOT)}:{i + 1} {m.group(1)}")
    check("repo: no task action starts powershell / cmd / w32tm / python.exe visibly in your session", not bad, bad)
    for f in ("tools/bat/MONEY_INBOX.bat", "tools/bat/RUN_MONEY.bat"):
        txt = open(os.path.join(ROOT, f), encoding="ascii").read()
        trs = re.findall(r"/TR\s+(\"[^\r\n]*)", txt)
        check(f"repo: {f}'s task line runs through wscript hidden.vbs", trs and all("wscript.exe" in t or "MI_TR" in t for t in trs)
              and "wscript.exe //B //Nologo" in txt, trs)
    pao = open(os.path.join(ROOT, "tools", "pc_always_on.py"), encoding="utf-8").read()
    check("repo: OlympusWakeDaily's do-nothing action is wscript hidden.vbs, not cmd.exe /c exit",
          "-Execute 'cmd.exe'" not in pao and "-Execute 'wscript.exe'" in pao)
    vbs = open(os.path.join(ROOT, "tools", "bat", "hidden.vbs"), "rb").read()
    check("repo: hidden.vbs runs window style 0, waits and returns the exit code; CRLF",
          b"sh.Run(Trim(cmd), 0, True)" in vbs and b"WScript.Quit" in vbs and vbs.count(b"\n") == vbs.count(b"\r\n"))
    names = set()
    for p in _ps1_files():
        s = open(p, encoding="utf-8", errors="replace").read()
        if "Register-ScheduledTask" not in s:
            continue
        names |= set(re.findall(r"\$(?:TaskName|KeeperTask|CareTask|IdxPause|IdxResume)\s*=\s*'([^']+)'", s))
        m = re.search(r"\$WakeTask, \$SleepTask, \$BotTask = '([^']+)', '([^']+)', '([^']+)'", s)
        if m:
            names |= set(m.groups())
    check("repo: every task name the scripts register is in OUR_TASKS (so the repair can reach it)",
          names and names <= set(TA.OUR_TASKS), sorted(names - set(TA.OUR_TASKS)))
    rk = open(os.path.join(ROOT, "engine", "report_keeper.py"), encoding="utf-8").read()
    check("hook: the report keeper runs task_hide.repair once per server start (real runner only)",
          "task_hide.repair()" in rk and "self.run is not default_run" in rk)


if __name__ == "__main__":
    check_pure()
    check_repair()
    check_telegram()
    check_repo_tasks()
    n = len(RES)
    print(f"task_hide: {sum(RES)}/{n} {'ALL PASS' if all(RES) else 'FAILED'}")
    raise SystemExit(0 if all(RES) else 1)
