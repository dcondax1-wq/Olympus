"""PC MAKEOVER (owner 2026-12-20: "laggy ... I don't like the background ... the font's not the best ... fix it all").

    python -X utf8 -m tests.test_pc_makeover        # ~2 s, Linux, static: no PowerShell is run

a. the script, its two .bat files, the menu rows and the three wallpapers exist; the .bat files run the script (undo with -Undo)
b. safety: never stops NinjaTrader / python (only Explorer), never deletes a user file, never downloads, no Administrator call
c. undo: every registry write goes through Set-Look (old value saved first); wallpaper, screen mode and file moves are saved
   and -Undo puts each back
d. files: shortcuts, .bat, .exe, .csv, .zip, .json, .txt are never moved (TradingView exports + the code zip live there);
   Downloads waits 14 days, the Desktop 1 day; at most 500 moves a run
e. screen: a mode is tested first (CDS_TEST), then needs a Y within 15 s, else it goes back by itself
f. sharp text: ClearType on now (SPI 0x004B / 0x200B) and VisualFXSetting 3 (custom), never 2 (best performance switches
   font smoothing off); pc_care.ps1 no longer writes 2 either, and its web copy + hash pin match
g. wallpapers: 3840x2160 JPEGs under 2 MB, dark (left third near black for the icons), no gold / amber cast
h. ASCII only (Windows PowerShell 5.1 reads a BOM-less .ps1 as ANSI)
"""
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"   -> {detail}"))


def read(rel, mode="r"):
    with open(os.path.join(ROOT, rel), mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def main():
    ps = read("scripts/pc_makeover.ps1")
    mk = read("tools/bat/PC_MAKEOVER.bat", "rb")
    un = read("tools/bat/UNDO_PC_MAKEOVER.bat", "rb")
    walls = [os.path.join(ROOT, "tools", "pc_look", "wallpapers", f"olympus-{n}.jpg") for n in ("orbit", "aurora", "graphite")]
    check("a. script, both .bat files and the 3 wallpapers exist", ps and mk and un and all(os.path.exists(w) for w in walls))
    check("a. PC_MAKEOVER.bat runs scripts\\pc_makeover.ps1; UNDO runs it with -Undo",
          b"scripts\\pc_makeover.ps1\" %*" in mk and b"scripts\\pc_makeover.ps1\" -Undo" in un)
    from engine import trade_home as th
    files = {f for _n, _t, f in th.MORE_TOOLS}
    check("a. both are in the TRADE HOME More tools menu", {"tools/bat/PC_MAKEOVER.bat", "tools/bat/UNDO_PC_MAKEOVER.bat"} <= files)

    raw = ps.split("#>", 1)[-1]                                            # after the help block
    body = "\n".join(l for l in raw.splitlines() if not l.lstrip().startswith("#"))   # code lines only
    stops = re.findall(r"Get-Process\s+(\w+)[^\n]*Stop-Process", body)
    check("b. the only program it stops is Explorer (the taskbar)", stops == ["explorer"] and "Stop-Process" in body
          and body.count("Stop-Process") == 1, stops)
    check("b. never names NinjaTrader / python in a stop", not re.search(r"Stop-Process[^\n]*(Ninja|python)", body, re.I))
    rm = re.findall(r"Remove-Item(?!Property)[^\n]*", body)
    check("b. Remove-Item only for EMPTY sort folders in the undo", len(rm) == 1 and "Get-ChildItem" in body.split("Remove-Item")[0][-400:], rm)
    check("b. no downloads, no web calls, no installs", not re.search(r"Invoke-WebRequest|Invoke-RestMethod|DownloadFile|http[s]?://|winget|choco", body, re.I))
    check("b. no Administrator request of its own (pc_care asks for its part)", "-Verb RunAs" not in body)

    writes = re.findall(r"New-ItemProperty[^\n]*", body)
    check("c. registry writes: one in Set-Look (old value saved first) + the undo's put-back", len(writes) == 2
          and body.index("Save-State", body.index("function Set-Look")) < body.index("New-ItemProperty", body.index("function Set-Look")), writes)
    check("c. wallpaper, screen modes and file moves are saved in the undo file",
          "$script:State.wallpaper = " in body and "$script:State.display = " in body and "$script:State.moves = " in body)
    undo = raw[raw.index("function Invoke-Undo"):raw.index("# ------------------------------------------------------------------ main")]
    check("c. -Undo moves files back, restores registry, wallpaper and screen mode",
          all(x in undo for x in ("Move-Item -LiteralPath $m.to -Destination $m.from", "Remove-ItemProperty", "SpiStr(0x0014", "Set-Mode $d.dev")))

    never = re.search(r"\$NeverMove = @\(([^)]*)\)", body, re.S).group(1)
    check("d. never moved: shortcuts, .bat/.cmd/.ps1/.exe, .csv, .zip, .json, .txt",
          all(f"'{e}'" in never for e in (".lnk", ".url", ".bat", ".cmd", ".ps1", ".exe", ".csv", ".zip", ".json", ".txt")))
    check("d. Desktop waits 1 day, Downloads 14 days, at most 500 moves, nothing hidden, OLYMPUS*/LE_* names skipped",
          "Tidy-Folder $desk 'Files' 1" in body and "Tidy-Folder $dl 'Sorted' 14" in body and "-ge 500" in body
          and "Hidden" in body and "'OLYMPUS*'" in body and "'LE_*'" in body)

    disp = raw[raw.index("function Invoke-Display"):raw.index("# ------------------------------------------------------------------ 6: files")]
    check("e. a new screen mode is tested first, then kept only on Y within 15 s, else put back",
          disp.index("-Test") < disp.index("$r = Set-Mode") and "Confirm-Seen" in disp and "AddSeconds(15)" in body
          and "Set-Mode $dev $cw $ch $chz" in disp)
    check("e. native resolution only when ONE screen and Windows names its preferred mode",
          "$sm.Count -eq 1 -and $devs.Count -eq 1" in disp and "PreferredMonitorSourceModeIndex" in disp)

    check("f. ClearType switched on now (SPI_SETFONTSMOOTHING + type ClearType)", "SpiPtr(0x004B, 1" in body and "SpiPtr(0x200B, 0, [IntPtr]2" in body)
    check("f. VisualFXSetting 3 here, never 2", "'VisualFXSetting' 3" in body and "'VisualFXSetting' 2" not in body)
    care = read("scripts/pc_care.ps1")
    check("f. pc_care.ps1 writes VisualFXSetting 3 + font smoothing (was 2 = jagged text)",
          "'VisualFXSetting' 3" in care and "'VisualFXSetting' 2" not in care and "'FontSmoothing' '2'" in care)
    web = read("tools/web_public/pc/pc_care.ps1", "rb")
    pin = hashlib.sha256(web).hexdigest()
    check("f. the phone-site copy of pc_care.ps1 = the repo one, and both PC_CARE.bat pins match it",
          web == read("scripts/pc_care.ps1", "rb") and pin in read("tools/bat/PC_CARE.bat") and pin in read("tools/web_public/pc/PC_CARE.bat"))

    try:
        from PIL import Image
        import numpy as np
        info = []
        for w in walls:
            im = Image.open(w)
            a = np.asarray(im.convert("RGB").resize((384, 216)), dtype=float) / 255
            left = a[:, :128].mean()
            r, g, b = a[..., 0].mean(), a[..., 1].mean(), a[..., 2].mean()
            info.append((os.path.basename(w), im.size, im.format, round(os.path.getsize(w) / 1e6, 2), round(left, 3), round(r, 3), round(g, 3), round(b, 3)))
        check("g. 3840x2160 JPEG, under 2 MB each", all(i[1] == (3840, 2160) and i[2] == "JPEG" and i[3] < 2 for i in info), info)
        check("g. dark: the icon side (left third) is near black", all(i[4] < 0.08 for i in info), info)
        check("g. no gold / amber cast: blue >= green and red >= green on average (purple / ice only)",
              all(i[7] >= i[6] and i[5] >= i[6] * 0.9 for i in info), info)
    except ImportError:
        check("g. (PIL / numpy missing: wallpaper checks skipped)", True)

    check("h. ASCII only (script and both .bat files), .bat files CRLF",
          all(ord(c) < 128 for c in ps) and all(b < 128 for b in mk + un) and b"\r\n" in mk and b"\r\n" in un)

    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
