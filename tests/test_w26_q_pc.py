"""Wave 12-26, lane q-pc: the double-click files read as a Windows user runs them. Static only: nothing is started.

  python -X utf8 -m tests.test_w26_q_pc
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES: list = []


def check(name, cond, detail=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(detail)[:400]})" if detail and not cond else ""))


def raw(rel):
    with open(os.path.join(ROOT, rel), "rb") as fh:
        return fh.read()


def text(rel):
    return raw(rel).decode("utf-8-sig").replace("\r\n", "\n")


def code(rel):
    """A .ps1 without its help block and whole-line comments."""
    t = re.sub(r"<#.*?#>", "", text(rel), flags=re.S)
    return "\n".join(ln for ln in t.split("\n") if not ln.lstrip().startswith("#"))


def rels(*pats):
    out = []
    for p in pats:
        out += [os.path.relpath(f, ROOT).replace("\\", "/") for f in glob.glob(os.path.join(ROOT, p))]
    return sorted(set(out))


BATS = rels("*.bat", "tools/bat/*.bat", "agency/content/*.bat", "tools/web_public/pc/*.bat")
PS1 = rels("scripts/*.ps1", "scripts/desk/*.ps1", "tools/kalshi_kit/*.ps1", "tools/web_public/pc/*.ps1")


def main() -> int:
    # ---- every .bat
    bad = [b for b in BATS if raw(b).count(b"\n") != raw(b).count(b"\r\n") or not raw(b).endswith(b"\r\n")]
    check("bat: CRLF everywhere, also the last line", not bad, bad)
    bad = []
    for b in BATS:
        ls = [ln.strip() for ln in text(b).split("\n") if ln.strip() and not re.match(r"(?i)\s*(rem\b|echo\b|::)", ln)]
        run = [i for i, ln in enumerate(ls) if re.search(r'(?i)(^|[\s(&])("%PY%"|python)\s+-(X|m)\s', ln)]
        ver = [i for i, ln in enumerate(ls) if re.search(r'(?i)("%PY%"|python) --version', ln)]
        if run and (not ver or ver[0] > run[0]):
            bad.append(b)
    check("bat: Python is asked for its version before the first use (a new PC's empty Store 'python' does not count)", not bad, bad)
    check("bat: 'where python' alone is not trusted anywhere", not [b for b in BATS if re.search(r"(?im)^\s*where python\s", text(b))])
    bad = []
    for b in BATS:
        t = text(b)
        labels = {m.lower() for m in re.findall(r"(?m)^:(\w+)", t)}
        gone = {m.lower() for m in re.findall(r"(?i)\b(?:goto|call)\s+:(\w+)", t)} - labels - {"eof"}
        if gone:
            bad.append((b, sorted(gone)))
    check("bat: every goto / call has its label", not bad, bad)
    for f in ("tools/bat/PC_SETUP.bat", "tools/bat/UNDO_PC_SETUP.bat"):
        t = text(f)
        check(f"{f}: the Administrator restart keeps --undo and survives an apostrophe in the path",
              'set "LE_ARGS=%*"' in t and "$env:LE_ARGS" in t and "'%~f0'" not in t)
    t = text("agency/content/CLIENT_REPORT.bat")
    check("CLIENT_REPORT: a dragged CSV with spaces keeps one pair of quotes", 'set "LEADS=%LEADS:"=%"' in t and '--leads "%LEADS%"' in t)
    t = text("STOP_BOT.bat")
    check("STOP_BOT: says stopped only when it is", t.index("if errorlevel 1 goto :notstopped") < t.index("[OK]"))
    check("no .bat waits with timeout before a retry (it stops at once without a keyboard)", "timeout /t" not in text("START_DASHBOARD.bat"))

    # ---- every .ps1
    old = [p for p in PS1 + BATS if p != "tools/kalshi_kit/install_windows.ps1" and "demetrades2000-coder" in text(p)]
    check("no PC script points at the retired GitHub account", not old, old)
    bad = [(p, ln.strip()[:120]) for p in PS1 for ln in code(p).split("\n") if "Register-ScheduledTask -" in ln and "-ErrorAction Stop" not in ln]
    check("ps1: a refused task is an error, not an [OK] (Register-ScheduledTask -ErrorAction Stop)", not bad, bad)
    bad = [p for p in PS1 if re.search(r"-File'?,\s*\(Join-Path", code(p)) and "Start-Process" in code(p)
           and re.search(r"Start-Process[^\n]*(\n[^\n]*)?-File',\s*\(Join-Path", code(p))]
    check("ps1: Start-Process never gets an unquoted script path (a folder with a space)", not bad, bad)
    bad = [p for p in PS1 if not raw(p).startswith(b"\xef\xbb\xbf") and any(c > 127 for c in raw(p))]
    check("ps1: ASCII, or UTF-8 with its mark (PowerShell 5.1 misreads the rest)", not bad, bad)

    # ---- the new-PC way
    src = json.loads(text("update_source.json"))
    m = text("scripts/move_bot.ps1")
    who = re.search(r"^\$RepoUser = '([\w-]+)'", m, re.M).group(1)
    repo = re.search(r'^\$Repo = "([^"]+)"', m, re.M).group(1).replace("${RepoUser}", who)
    from tools.site_privacy import scan_text
    check("move_bot: this copy goes on the public site: nothing in it reads as an e-mail address there",
          not scan_text(m, "pc/move_bot.ps1"), [str(f)[:80] for f in scan_text(m, "pc/move_bot.ps1")])
    check("move_bot: gets the bot from the one home, as the auto-update expects it",
          repo == src["url"] and f"$RepoBranch = '{src['branch']}'" in m and f"-o {src['remote']} " in m
          and "checkout -q -B main --track" in m)
    check("move_bot: a failed package install stops, a real Python is asked for its version",
          m.count("if (-not (Install-Packages $py $bot)) { exit 1 }") == 2 and "Test-RealPython" in m)
    pack = m[m.index("if ($Pack) {\n"):m.index("if ($Fresh) {\n")]
    check("move_bot -Pack: no 2 GB zip limit, the zip is counted, a task that stayed is red",
          "Compress-Archive" not in pack and "CreateFromDirectory" in pack and "$inZip -ge $want" in pack and "$bad -gt 0" in pack)
    o = code("scripts/one_time_setup.ps1")
    check("one_time_setup: never a git pull / checkout of its own (the home's main branch is a README)",
          not re.search(r"& git (pull|checkout|fetch)", o) and "engine.autoupdate --pull" in o and "engine.autoupdate --connect" in o)

    # ---- stop / sleep
    s = code("scripts/stop_bot.ps1")
    check("stop_bot: a reused process number is never killed, and a server that stayed is exit 1",
          "Win32_Process" in s and s.index("Win32_Process") < s.index("Stop-Process -Id $supPid") and "still listens" in s)
    check("stop_bot: a supervisor typed in an open window is found by its start time (before its pid file), its window left open",
          re.search(r"CreationDate\.ToUniversalTime\(\) -le .*LastWriteTimeUtc", s) and "its window stays open" in s
          and "while ($serverPids -and (Test-Path -LiteralPath $StopFile)" in s)
    r = code("scripts/schedule_pc_run.ps1")
    check("the PC never hibernates on top of any account's trade (or when it cannot tell)", "--update-guard" in r and "staying awake" in r)

    # ---- downloaded alone
    for ps, bt in (("pc_status", "STATUS"), ("pc_care", "PC_CARE"), ("clean_storage", "CLEAN_STORAGE")):
        h = hashlib.sha256(raw(f"scripts/{ps}.ps1").replace(b"\r\n", b"\n")).hexdigest()
        two = [text(f"{d}{bt}.bat") for d in ("tools/bat/", "tools/web_public/pc/")]
        check(f"{bt}.bat: pins the script it downloads and passes its options on", all(h in t and "-File $t %*" in t for t in two)
              and raw(f"scripts/{ps}.ps1") == raw(f"tools/web_public/pc/{ps}.ps1"))
    # ---- undo and failure paths
    bad = [f"{f}:{i}" for f in PS1 for i, ln in enumerate(text(f).split("\n"), 1)
           if re.search(r"\$cmd\) \{ \$Python = \$cmd\.Source \}", ln)]
    check("ps1: a background task never gets the empty Microsoft Store python", not bad, bad)
    und = {"scripts/pc_care.ps1", "scripts/pc_tune.ps1", "scripts/pc_makeover.ps1", "scripts/desk/desk.ps1"}
    check("undo files: an unreadable one is kept aside, never written over", all(".unreadable-" in text(f) for f in und))
    r = text("scripts/pc_care.ps1")
    check("pc_care: a refused Administrator window is red, in the care and in the undo", "$script:SysOk = $false" in r
          and "is NOT put back yet" in r and "Only your account's part is done" in r)
    r = text("scripts/pc_tune.ps1")
    check("pc_tune undo: an old power plan that is gone falls back to Balanced", "$b = $BaseBalanced" in r)
    bad = [ln.strip()[:120] for ln in text("scripts/one_time_setup.ps1").split("\n")
           if "Set-ItemProperty -Path $" in ln and "-ErrorAction" not in ln]
    check("one_time_setup: a refused Windows Update setting is red, not [OK]", not bad, bad)
    check("ONE_TIME_SETUP.md: the pasted line runs a file that exists", "\\tools\\bat\\ONE_TIME_SETUP.bat" in text("docs/ONE_TIME_SETUP.md")
          and "; .\\ONE_TIME_SETUP.bat" not in text("docs/ONE_TIME_SETUP.md"))
    r = text("scripts/setup_everything.ps1")
    said = [ln for ln in text("scripts/live_link.ps1").split("\n") if re.search(r"(?<!UNDO_)LIVE_LINK\.bat again", ln)]
    check("setup_everything: rewrites live_link's 'open that file again' lines (the file now lives in tools\\bat)", said
          and all("double-click tools\\bat\\LIVE_LINK.bat again" in ln for ln in said) and "(tools\\\\bat\\\\)?LIVE_LINK" in r)
    check("hibernation stays on where the PC sleeps in the evening with it (make_room, big_clean)",
          all("LiquidityEngineSleep" in text(f"scripts/{f}.ps1") for f in ("make_room", "big_clean")))
    bad = [f for f in PS1 if "supervisor.pid" in text(f) and re.search(r"Get-Process -Id \$(?:sp|pidv) -ErrorAction SilentlyContinue\)", text(f))]
    check("a stale supervisor number is never taken for a running bot", not bad, bad)
    bad = [b for b in BATS if re.search(r"(?m)(?:^\s*|/min )python (?!-m pip)", text(b))]
    check("bats: every one uses the bot's own Python (LE_PYTHON) when it is set", not bad, bad)
    plans = re.findall(r"\$PlanName = '([^']+)'", text("scripts/pc_care.ps1") + text("scripts/pc_tune.ps1"))
    keep = re.search(r"-notmatch '(PC Care[^']+)'", text("scripts/pc_status.ps1")).group(1)
    check("STATUS knows both of our own power plans", len(plans) == 2 and all(re.search(keep, p) for p in plans), (plans, keep))
    bad = [f for f in PS1 if re.search(r"Unregister-ScheduledTask[^\n]*(SilentlyContinue|Confirm:\$false *(;|\n))", text(f)) and "did not remove the task" not in text(f)
           and not re.search(r"\$t\) \{ Write-Host '  \[FIX\] Could not remove", text(f)) and re.search(r"(?i)removed", text(f))]
    check("a background task is only called removed when it is gone", not bad, bad)
    r = text("scripts/move_bot.ps1")
    new = r[r.index("if ($NewPC) {"):]
    check("move_bot -NewPC: old PC quiet first, the same pack is never restored twice", new.index("Get-BeatVerdict") < new.index("Expand-Archive")
          and "moved_pack.txt" in new and "delete the BOT_MOVE folder" in new)
    r = text("scripts/stop_bot.ps1")
    check("stop_bot -RestartServer: refuses before it stops anything when no supervisor runs", 0 < r.index("no supervisor is running") < r.index("Stop-Process"))
    r = text("scripts/nt_off_onedrive.ps1")
    check("nt_off_onedrive: free space checked before the copy, one plain line on a surprise", 0 < r.index("AvailableFreeSpace") < r.index("& $robo $nt $target") and "\ntrap {" in r)
    r = text("scripts/schedule_pc.ps1")
    s = r[r.index("$sleepSet = "):]
    check("the evening hibernate is never made up later (PC off at that time)", "-StartWhenAvailable" not in s[:s.index("-MultipleInstances")]
          and "the PC was off then" in text("scripts/schedule_pc_run.ps1"))
    r = text("scripts/one_time_setup.ps1")
    u = text("UPDATE.bat")
    check("no new code goes in while the bot still runs (UPDATE, ONE_TIME_SETUP)", "goto :notstopped" in u[u.rindex("stop_bot.ps1"):u.rindex("autoupdate --pull")]
          and 0 < r.index("The bot did not stop, so nothing was changed") < r.index("engine.autoupdate --source-status"))
    check("PUBLISH_NQ: a failed publish shows red (pc_publish answers 0 unless --strict), the setup knows the task is still made",
          "$Script --strict" in text("scripts/publish_nq.ps1") and "$LASTEXITCODE -eq 3" in text("scripts/setup_everything.ps1"))
    check("PC_CARE: a missed pause of Windows search is never made up later", "if ($t[0] -eq $IdxPause) { $set.StartWhenAvailable = $false }" in text("scripts/pc_care.ps1"))
    check("Clean my PC ends when its window was closed during the work", "if ($script:Gone) { $script:Phase = 'closed' }" in text("scripts/big_clean.ps1"))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
