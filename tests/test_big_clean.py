"""The PC tools of 2026-12-25: scripts/big_clean.ps1 (the Clean my PC window) and scripts/desk/ (his new desktop), checked without Windows.

The real runs are on a real Windows: tests/win_harness/{big_clean,big_clean_gui,desk}_lab.ps1 through .github/workflows/big-clean-test.yml
(push a branch with "bigclean" in its name; pictures and logs land on the branches lab-<job>).
Here: ASCII, 5.1 syntax by eye rules, no gold / yellow, nothing of his money tools can ever be on the "goes" list, his files are never deleted,
the one line fits Win+R, the logo pack holds every logo the map names, nothing in it touches the bot, an order or the arm phrase.

  python -X utf8 -m tests.test_big_clean
"""
from __future__ import annotations

import io
import json
import os
import re
import struct
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = {n: os.path.join(ROOT, *n.split("/")) for n in ("scripts/big_clean.ps1", "scripts/desk/desk.ps1", "scripts/desk/go.ps1", "scripts/desk/widgets.ps1")}
SRC = {n: open(p, encoding="utf-8").read() for n, p in P.items()}
CLEAN, DESK, GO, WID = SRC.values()
FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def rx(var):
    """the PowerShell pattern $Stay / $Go / $Maker of big_clean.ps1 as a Python one"""
    return re.compile(re.search(r"\$" + var + r" = '(\(\?i\)[^']+)'", CLEAN).group(1))


STAY, GONE, MAKER = rx("Stay"), rx("Go"), rx("Maker")
CALL = [(re.compile(a), b) for a, b in re.findall(r"@\('(\(\?i\)[^']+)', '([^']+)'\)", CLEAN.split("$Call = @(")[1].split("$Maker")[0])]


def sort_one(name, pub=""):
    """Sort-One of big_clean.ps1, line by line"""
    if re.search(r"(?i)roblox", name):
        return "stay"
    if GONE.search(name) and not re.search(r"(?i)ninja ?trader|trading ?view|claude|chat ?gpt", name):
        return "go"
    if STAY.search(name):
        return "stay"
    if any(a.search(name) for a, _ in CALL):
        return "call"
    return "stay" if MAKER.search(pub) else "call"


def main():
    for n, s in SRC.items():
        check(f"{n}: plain ASCII (Windows PowerShell 5.1 reads it as ANSI)", s.isascii())
        check(f"{n}: no yellow or gold", not re.search(r"(?i)\byellow\b|\bgold\b|DarkYellow", s))
        bad = [w for w in (r"\?\?", r"\s&&\s", r"\s\|\|\s", r"-Parallel\b", r"ForEach-Object -AsJob") if re.search(w, re.sub(r"(?s)@'.*?'@|<#.*?#>", "", s))]
        check(f"{n}: no PowerShell 7 syntax", not bad, str(bad))
        web = [ln for ln in s.splitlines() if "Invoke-WebRequest" in ln and "-UseBasicParsing" not in ln]
        check(f"{n}: every download is a basic one", not web)
        check(f"{n}: never an order, an arm phrase or a bot start", not re.search(r"(?i)START_BOT\.bat|--arm\b|live phrase|submit|place.?order|config[\\/]accounts", re.sub(r"(?s)<#.*?#>", "", s)))
    keep = ["NinjaTrader 8", "TradingView", "Claude", "ChatGPT", "Notion", "Obsidian", "Python 3.12.4 (64-bit)", "Git", "GitHub Desktop", "Node.js", "Roblox Player for me", "Roblox Studio",
            "ROBLOXCORPORATION.ROBLOX", "Google Chrome", "Microsoft Edge", "Microsoft Edge WebView2 Runtime", "Microsoft OneDrive", "Microsoft Visual C++ 2015-2022 Redistributable (x64)",
            "Lively Wallpaper", "Microsoft 365 - en-us", "QuickBooks Desktop", "TurboTax 2026", "Tailscale", "Malwarebytes", "Olympus", "Windows Terminal", "Microsoft .NET Runtime 8"]
    miss = [k for k in keep if sort_one(k) != "stay"]
    check("his money tools, Roblox and what they need can never be ticked", not miss, str(miss))
    makers = [("Realtek Audio Driver", "Realtek"), ("Acer Quick Access", "Acer Incorporated"), ("GeForce Experience", "NVIDIA Corporation"), ("G HUB", "Logitech"), ("iCUE", "Corsair")]
    check("the PC maker's and the hardware's programs stay", all(sort_one(a, b) == "stay" for a, b in makers), str([a for a, b in makers if sort_one(a, b) != "stay"]))
    go = ["Epic Games Launcher", "Fortnite", "Steam", "EA app", "Ubisoft Connect", "Battle.net", "Riot Client", "Minecraft Launcher", "Microsoft.SkypeApp", "Microsoft Teams", "Microsoft.MicrosoftSolitaireCollection", "Clipchamp.Clipchamp", "Overwolf", "uTorrent Web", "Driver Booster 11"]
    check("games, launchers and junk go", all(sort_one(k) == "go" for k in go), str([k for k in go if sort_one(k) != "go"]))
    ask = ["Discord", "Spotify", "Zoom Workplace", "OBS Studio", "Mozilla Firefox (x64 en-US)", "McAfee", "Some program nobody knows"]
    check("his daily apps and unknown ones are his call, never ticked for him", all(sort_one(k) == "call" for k in ask), str([k for k in ask if sort_one(k) != "call"]))
    check("Obsidian is not OBS", sort_one("Obsidian") == "stay" and "@('obs', '^obs\\b')" in DESK)
    check("nothing goes before the button", CLEAN.index("while ($script:Phase -eq 'choose')") < CLEAN.index("$ok = Remove-Part $r.Kind"))
    check("market hours with NinjaTrader open: it stops", "exit 2" in CLEAN and "Test-Trading" in CLEAN and "in market hours" in GO)
    dele = [ln.strip()[:120] for ln in CLEAN.splitlines() if "Remove-Item" in ln and not re.search(r"\$Dir|\$D\.File|\$e -Force|foreach \(\$f in \$D\)", ln)]
    check("the only files it deletes itself: a game folder with its mark, and the installers he ticked", not dele, str(dele))
    check("a game folder needs the launcher's own mark and is never a personal or system one", "Test-GameDir" in CLEAN and "'.egstore'" in CLEAN and "steamapps" in CLEAN and "$env:SystemRoot, $Prof" in CLEAN)
    check("the window never runs under the taskbar", "WorkArea" in CLEAN and "$wa.Height - 16" in CLEAN)
    # the desktop
    check("the desktop installer deletes none of his files", not re.search(r"Remove-Item[^\n]*(\$Desk\b|\$Files\b|\$f\.)", DESK))
    check("his wallpaper is never set", not re.search(r"(?i)SystemParametersInfo|SetWallpaper|-Name 'Wallpaper'", DESK + GO + WID))
    check("every shortcut is copied before it changes, and -Undo is in the Start menu", DESK.index("Copy-Item -LiteralPath $File -Destination $b") < DESK.index("SetIconLocation") and "Old desktop back.lnk" in DESK)
    z = zipfile.ZipFile(os.path.join(ROOT, "scripts", "desk", "look.zip"))
    keys = re.findall(r"@\('(\w+)', '", DESK.split("$Map = @(")[1].split("function Get-Key")[0]) + ["bin"]
    names = z.namelist()
    check("every logo the installer names is in the pack", all(f"ico/{k}.ico" in names for k in keys), str([k for k in keys if f"ico/{k}.ico" not in names]))
    sizes = set()
    for k in keys:
        b = z.read(f"ico/{k}.ico")
        n = struct.unpack("<HHH", b[:6])[2]
        sizes.add(tuple((b[6 + 16 * i] or 256) for i in range(n)))
    check("each logo is sharp at every size Windows asks for", len(sizes) == 1 and {16, 24, 32, 48, 64, 96, 128}.issubset(next(iter(sizes))) and 256 in next(iter(sizes)), str(sizes))
    line = re.search(r'powershell -NoProfile[^\n]*\| iex"', GO).group(0)
    check("the owner's one line fits the Run box", len(line) < 255, str(len(line)))
    j = json.load(io.open(os.path.join(ROOT, "scripts", "desk", "next.json"), encoding="utf-8"))
    check("next.json: UTC times, short words", all(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", e["t"]) and len(e["x"]) <= 26 and len(e["d"]) <= 12 for e in j["next"]))
    check("public file: no account number, balance or name in next.json", not re.search(r"\$\d|MFFU|FFN|@", json.dumps(j)))
    check("the widgets only read: no bot folder, no port, no order", not re.search(r"(?i)127\.0\.0\.1|localhost|server\.py|liquidity|ninjatrader[\\/]", re.sub(r"(?s)<#.*?#>", "", WID)))
    print(f"{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
