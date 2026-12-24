"""OLYMPUS: ONE desktop icon, 5 big buttons + More (owner 2026-12-23: "Everything needs to be more simple, I feel like I'm doing
too much - files"; docs/SIMPLE_PLAN.md part 2 + change 5). tools/bat/OLYMPUS.bat -> scripts/olympus_menu.ps1, the icon by
scripts/olympus_shortcut.ps1.

    python -X utf8 -m tests.test_olympus_menu        # < 1 s, Linux, static: no PowerShell and no .bat is run

a. the three files exist; tools/bat/OLYMPUS.bat: ASCII, CRLF, @echo off + the LE_HOME header (same as tools/bat/CLEAN_STORAGE.bat),
   no %~dp0 after it, PowerShell -NoProfile -ExecutionPolicy Bypass -File "%LE_HOME%scripts\\olympus_menu.ps1" %*
b. every file the menu and the icon script name ('...bat' / '...ps1' / '...py') exists in the repo
c. each button runs exactly its existing files: 1 BOTS_BACK (after a Y), 2 the read-only pause + the phone /pause words, L = LIT
   PAUSE, S = STOP_BOT, 3 STATUS -> CLEAN_STORAGE -> PC_CARE in that order (each behind a Y/N), 4 EXPORT_ALL, 5 PC_DOCTOR -> the PC
   report; More has at most 12 numbered rows (1..N), each an existing file; the -DryRun table lists the same files
d. safety: no live phrase anywhere, no delete / move / kill / download / web call / engine module call, nothing written into data\\
   (the pause file is only read), no Start-Process with -Verb RunAs
e. look: no Greek-theme or gold words, no Yellow / Magenta console colours; ASCII; PowerShell 5.1 structure (tests/win_harness/ps_struct)
f. the icon: WScript.Shell CreateShortcut -> tools\\bat\\OLYMPUS.bat with the bot folder as working folder, the PC icon picture
   (tools/web_public/pc/icon-512.png) with a shell32 fallback, and a name that is not the "Olympus" site icon of make_shortcuts.ps1
g. no bare moved-.bat name in the new files (tests/test_bat_menu part d), the test is in tests/run_area.py (pc + pc_care)
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
RES: list[bool] = []

MENU = "scripts/olympus_menu.ps1"
ICON = "scripts/olympus_shortcut.ps1"
BAT = "tools/bat/OLYMPUS.bat"
HEADER = ('set "LE_HOME=%~dp0"\r\nif not exist "%~dp0engine\\" if exist "%~dp0..\\..\\engine\\" '
          'for %%I in ("%~dp0..\\..") do set "LE_HOME=%%~fI\\"\r\n')
LIVE_PHRASES = ("I ACCEPT LIVE RISK", "KEEP ALIVE ON", "I ACCEPT KALSHI LIVE RISK", "SEND POSTCARDS")


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"   -> {str(detail)[:900]}"))


def read(rel, binary=False):
    p = os.path.join(ROOT, *rel.split("/"))
    with open(p, "rb") as f:
        raw = f.read()
    return raw if binary else raw.decode("utf-8")


def exists(rel_win):
    return os.path.isfile(os.path.join(ROOT, *rel_win.replace("\\", "/").split("/")))


def body(src, fn):
    """The text of PowerShell function <fn> (up to the next top-level 'function ')."""
    m = re.search(r"^function " + re.escape(fn) + r"\b.*?(?=^function |\Z)", src, re.S | re.M)
    return m.group(0) if m else ""


def code_only(src):
    from tests.win_harness.ps_struct import scan
    return scan(src)[1]


def part_a():
    for rel in (MENU, ICON, BAT):
        check(f"a. {rel} exists", os.path.isfile(os.path.join(ROOT, *rel.split("/"))))
    raw = read(BAT, binary=True)
    try:
        t = raw.decode("ascii")
    except UnicodeDecodeError:
        check("a. the .bat is ASCII", False, "not ASCII")
        return
    check("a. the .bat is CRLF only", b"\n" not in raw.replace(b"\r\n", b""))
    first, rest = t.split("\r\n", 1)
    check("a. the .bat: @echo off + the LE_HOME header (same as CLEAN_STORAGE)",
          first.lower() == "@echo off" and rest.startswith(HEADER), t[:300])
    cs = read("tools/bat/CLEAN_STORAGE.bat", binary=True).decode("ascii")
    check("a. the header is byte-for-byte CLEAN_STORAGE's", cs.split("\r\n", 1)[1].startswith(HEADER))
    check("a. no %~dp0 after the header", "%~dp0" not in rest[len(HEADER):])
    check("a. runs the menu with PowerShell -NoProfile -ExecutionPolicy Bypass and passes the switches",
          'powershell -NoProfile -ExecutionPolicy Bypass -File "%LE_HOME%scripts\\olympus_menu.ps1" %*' in t)
    check("a. checks PowerShell first and stops with a [FIX] line on old code", "where powershell" in t and "[FIX]" in t
          and 'if not exist "%LE_HOME%scripts\\olympus_menu.ps1"' in t)
    for f in sorted(set(re.findall(r"%LE_HOME%([A-Za-z0-9_\\.\-]+\.(?:bat|ps1|py))", t))):
        check(f"a. the .bat's {f} exists", exists(f))


def named_files(src):
    return sorted(set(re.findall(r"'((?:[A-Za-z0-9_]+\\)*[A-Za-z0-9_]+\.(?:bat|ps1|py))'", src)))


def part_b():
    for rel in (MENU, ICON):
        src = read(rel)
        files = named_files(src)
        miss = [f for f in files if not exists(f)]
        check(f"b. {rel}: every file it names exists ({len(files)})", files and not miss, miss)
    check("b. the PC icon picture exists", os.path.isfile(os.path.join(ROOT, "tools", "web_public", "pc", "icon-512.png")))


def runs_of(src, fn):
    return re.findall(r"Invoke-(?:Tool|Python) '([^']+)'", body(src, fn))


def part_c():
    src = read(MENU)
    want = {
        "Invoke-Button1": ["tools\\bat\\BOTS_BACK.bat"],
        "Invoke-Button2": ["tools\\bat\\LIT_PAUSE.bat", "STOP_BOT.bat"],
        "Invoke-Button3": ["tools\\bat\\STATUS.bat", "tools\\bat\\CLEAN_STORAGE.bat", "tools\\bat\\PC_CARE.bat"],
        "Invoke-Button4": ["tools\\bat\\EXPORT_ALL.bat"],
        "Invoke-Button5": ["tools\\bat\\PC_DOCTOR.bat", "tools\\pc_report.py"],
    }
    for fn, files in want.items():
        got = runs_of(src, fn)
        check(f"c. {fn} runs exactly {files} in that order", got == files, got)
    b1 = body(src, "Invoke-Button1")
    check("c. 1 TRADING ON asks Y before BOTS_BACK", b1.find("Read-YesNo") != -1 and b1.find("Read-YesNo") < b1.find("BOTS_BACK"))
    b2 = body(src, "Invoke-Button2")
    check("c. 2 PAUSE reads the running pause first and stops there when one runs",
          "Get-PauseText" in b2 and b2.find("return") < b2.find("/pause tomorrow"), b2[:400])
    check("c. 2 PAUSE gives the phone path (tell Claude / Telegram /pause) and L / S keys",
          "/pause tomorrow" in b2 and "Claude" in b2 and "-eq 'L'" in b2 and "-eq 'S'" in b2)
    gp = body(src, "Get-PauseText")
    check("c. the pause file is only read (Get-Content)", "data\\entry_pause.json" in gp and "Get-Content" in gp
          and not re.search(r"Set-Content|Out-File|WriteAll|Add-Content|New-Item", gp))
    b3 = body(src, "Invoke-Button3")
    check("c. 3: CLEAN_STORAGE and PC_CARE each sit behind a Y/N, STATUS runs first",
          b3.count("Read-YesNo") == 2 and b3.find("tools\\bat\\STATUS.bat") < b3.find("Read-YesNo"))
    b5 = body(src, "Invoke-Button5")
    check("c. 5: the phone post sits behind a Y/N after PC_DOCTOR", b5.find("PC_DOCTOR") < b5.find("Read-YesNo") < b5.find("pc_report"))
    more = re.findall(r"@\{ N = '(\d+)';\s+Says = '[^']+';\s+File = '([^']+)' \}", src)
    nums = [n for n, _f in more]
    check("c. More: 1..N, at most 12 rows", 0 < len(more) <= 12 and nums == [str(i) for i in range(1, len(more) + 1)], nums)
    check("c. More: every row's file exists", all(exists(f) for _n, f in more), [f for _n, f in more if not exists(f)])
    rows = re.findall(r"Runs = @\(([^)]*)\)", src)
    table = [x for r in rows for x in re.findall(r"'([^']+)'", r)]
    check("c. the -DryRun table lists the same files as the buttons", table == [f for fs in want.values() for f in fs], table)
    loop = src[src.rfind("while ($true)"):]
    check("c. the main keys: 1-5, M, Q (and Esc) and nothing else runs", all(f"'{k}' {{ Invoke-Button{k} }}" in loop for k in "12345")
          and "'M' { Invoke-More }" in loop and "'Q' {" in loop)


def part_d():
    for rel in (MENU, ICON, BAT):
        src = read(rel)
        hits = [p for p in LIVE_PHRASES if p.lower() in src.lower()]
        check(f"d. {rel}: no live phrase", not hits, hits)
        code = code_only(src) if rel.endswith(".ps1") else src
        bad = re.findall(r"(?i)\b(Remove-Item|Move-Item|Rename-Item|Clear-Content|Stop-Process|Invoke-WebRequest|Invoke-RestMethod|"
                         r"DownloadString|DownloadFile|Start-BitsTransfer|taskkill|del /|rmdir|rd /s|RunAs)\b", code)
        check(f"d. {rel}: no delete / move / kill / download / elevation", not bad, bad)
        check(f"d. {rel}: no web address, no API path", not re.search(r"https?://|/api/", src))
        check(f"d. {rel}: no engine module run (only existing .bat files and tools\\pc_report.py)",
              not re.search(r"-m\s+engine\.|engine\\[a-z_]+\.py", src))
    src = read(MENU)
    writes = re.findall(r"(?:Set-Content|Out-File|Add-Content|New-Item)[^\n]*", code_only(src))
    check("d. the menu writes only the icon-asked marker (not into data\\)",
          all("$asked" in w for w in writes) and len(writes) == 2 and "data\\" not in "".join(writes), writes)


def part_e():
    look = re.compile(r"(?i)\b(greek|laurel|marble|columns?|temple|parthenon|zeus|athena|meander|gold|golden|champagne|"
                      r"darkyellow|yellow|magenta|purple)\b")
    from tests.win_harness.ps_struct import check_script
    for rel in (MENU, ICON, BAT):
        raw = read(rel, binary=True)
        try:
            src = raw.decode("ascii")
        except UnicodeDecodeError:
            check(f"e. {rel}: ASCII", False, "not ASCII")
            continue
        check(f"e. {rel}: ASCII", True)
        hits = sorted(set(m.group(0) for m in look.finditer(src)))
        check(f"e. {rel}: no Greek-theme / gold / purple words or colours", not hits, hits)
        if rel.endswith(".ps1"):
            probs = check_script(src)
            check(f"e. {rel}: PowerShell 5.1 structure (brackets, strings, no PS7-only operators)", not probs, probs[:5])
    src = read(MENU)
    cols = set(re.findall(r"'(Cyan|DarkCyan|White|Gray|DarkGray|Green|Red|Black)'", src))
    check("e. menu colours: ice blue (Cyan) + white accents, Black background", {"Cyan", "White", "Black"} <= cols, cols)


def part_f():
    src = read(ICON)
    check("f. WScript.Shell CreateShortcut", "New-Object -ComObject WScript.Shell" in src and "CreateShortcut(" in src)
    check("f. target = tools\\bat\\OLYMPUS.bat, working folder = the bot folder",
          "Join-Path $Root 'tools\\bat\\OLYMPUS.bat'" in src and "$s.TargetPath = $Target" in src and "$s.WorkingDirectory = $Root" in src)
    check("f. picture from tools\\web_public\\pc\\icon-512.png, shell32 fallback",
          "tools\\web_public\\pc\\icon-512.png" in src and "shell32.dll" in src and "$IconLocation = $Fallback" in src)
    check("f. the .ico goes to %LOCALAPPDATA%\\Olympus (outside the auto-updated folder)", "$env:LOCALAPPDATA" in src
          and "olympus_pc.ico" in src)
    name = re.search(r"\$Name = '([^']+)'", src)
    menu_name = re.search(r"\$IconName = '([^']+)'", read(MENU))
    ms = read("scripts/make_shortcuts.ps1")
    taken = {n.lower() for n in re.findall(r"Name = '([^']+)'", ms)} | {"olympus"}
    check("f. icon name is the same in the menu and the icon script", name and menu_name and name.group(1) == menu_name.group(1),
          (name and name.group(1), menu_name and menu_name.group(1)))
    check("f. icon name differs (case-blind) from make_shortcuts.ps1's icons and its 'Olympus' site icon",
          name and name.group(1).lower() not in taken, (name and name.group(1), sorted(taken)))
    check("f. -DryRun says what it would make and stops before any change",
          src.find("if ($DryRun)") != -1 and src.find("if ($DryRun)") < src.find("CreateShortcut("))
    menu = read(MENU)
    check("f. the menu offers the icon once (Y/N), a No is remembered outside the bot folder",
          "Invoke-IconOffer" in menu and "olympus_icon_asked.txt" in menu and "$env:LOCALAPPDATA" in body(menu, "Invoke-IconOffer"))


def part_g():
    moved = sorted(f[:-4] for f in os.listdir(os.path.join(ROOT, "tools", "bat")) if f.endswith(".bat"))
    rx = re.compile(r"(?<![A-Za-z0-9_./\\-])(" + "|".join(re.escape(m) for m in moved) + r")\.bat(?![A-Za-z0-9_])")
    for rel in (MENU, ICON, "tests/test_olympus_menu.py", "docs/PC_PERFORMANCE.md", "docs/SIMPLE_PLAN.md"):
        hits = [m.group(0) for m in rx.finditer(read(rel))]
        check(f"g. {rel}: every moved .bat named with its tools\\bat place", not hits, hits)
    from tests import run_area
    check("g. registered in tests/run_area.py (pc + pc_care)", "olympus_menu" in run_area.AREAS.get("pc", [])
          and "olympus_menu" in run_area.AREAS.get("pc_care", []))
    doc = read("docs/BAT_FILES.md")
    check("g. docs/BAT_FILES.md lists tools\\bat\\OLYMPUS.bat", "`tools\\bat\\OLYMPUS.bat`" in doc)
    check("g. docs/PC_PERFORMANCE.md names the OLYMPUS icon", "tools\\bat\\OLYMPUS.bat" in read("docs/PC_PERFORMANCE.md"))


def main():
    for p in (part_a, part_b, part_c, part_d, part_e, part_f, part_g):
        try:
            p()
        except Exception as e:  # noqa: BLE001
            check(f"{p.__name__} ran", False, f"{e.__class__.__name__}: {e}")
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
