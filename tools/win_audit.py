r"""WINDOWS AUDIT (night-argus 2026-12-10, docs/ARGUS.md): READ-ONLY look at the Windows settings that silently stop the bots.
It prints what it finds, one fix per line that needs a look, and saves logs/argus/win_audit.json (the PC status post's short
ARGUS line "w": the keys that need a look, or "ok"). It CHANGES NOTHING: no setting, no task, no file outside logs/argus/,
never the bot, never NinjaTrader, never an order. No administrator needed (anything Windows refuses to show = "unknown").

  key       what it reads                                                              needs a look when
  sleep     powercfg: the AC sleep + hibernate timers                                  either is not "never" (0)
  update    Windows Update active hours (HKLM ...\WindowsUpdate\UX\Settings) + the     the active hours do not cover the bots' 01:50-16:00 ET
            no-auto-restart policy + a restart Windows is waiting for (RebootRequired)  or Windows waits to restart (it picks its own time)
  nic       PowerShell Get-NetAdapter / Get-NetAdapterPowerManagement (connected       "Allow the computer to turn off this device" is on,
            physical adapters)                                                          or the PC is on Wi-Fi only
  disk      free space on the bot's drive and NinjaTrader's drive                      under 10 GB (bad under 2 GB)
  time      the bot's own clock probe (logs/pc_health.json) + w32tm /query /status     drift over 2 s, no sync for 7 days, or the CMOS clock
  onedrive  the bot folder, its data\ and Documents\NinjaTrader 8 (real path, a         inside a OneDrive folder (syncing can lock / dehydrate
            junction followed)                                                          order and bar files): tools\bat\NT_OFF_ONEDRIVE.bat
  usb       powercfg: USB selective suspend, plugged in (night-pcsetup 2026-12-15)       on (Windows may power down a USB network
                                                                                        adapter / dongle)
  ntauto    NinjaTrader 8 config.xml "Connect on startup" (engine/pc_checklist)          off (a restart reopens NinjaTrader but it never
                                                                                        logs in); unknown when the file does not say
  signin    HKLM ...\Winlogon AutoAdminLogon (the flag only: never the user name or a    off (after any restart the PC waits at the sign-in
            password)                                                                   screen and nothing runs: no bot, no report)
  The fixer for all of these is tools\bat\PC_SETUP.bat (tools/pc_setup.py, Administrator, safe twice); this file only reads.

  python -X utf8 tools/win_audit.py            the audit (Windows; elsewhere every line is "unknown")
  python -X utf8 tools/win_audit.py --json     the same as JSON
  double-click tools\bat\WINDOWS_AUDIT.bat (TRADE HOME M -> 46) does the first one
Also run once a day by the 15-minute PC report (tools/pc_report.main, after the ARGUS check -> maybe_run): never 01:50-16:00 ET
on a weekday, LE_WIN_AUDIT=0 = off. Then (night-pcsetup) the read-only cloud report: tools/pc_setup.report_only ->
logs/pc_setup/report.json (+ tools/pc_diag.py, one PowerShell read up to 2 min; LE_PC_DIAG=0 = off), carried by the evening pack. Tests: tests/test_win_audit.py (the parsers on fixed text; never runs a Windows command).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")
OUT_REL = os.path.join("logs", "argus", "win_audit.json")
DISK_LOW_GB, DISK_RED_GB = 10.0, 2.0
SYNC_OLD_S = 7 * 86400
BOT_HOURS_ET = (1, 50, 16, 0)            # the bots' weekday hours the active hours must cover (01:50-16:00 ET)
EVERY_S = 23 * 3600


def _run(cmd, timeout: int = 25) -> tuple:
    """(exit code, stdout + stderr) of a read-only command; never raises, never a console window."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace",
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


def F(key, level, text, fix="") -> dict:
    return {"key": key, "level": level, "text": text, "fix": fix}


# ------------------------------------------------------------------------------------------------ pure parsers (tests)
def powercfg_ac(text: str):
    """powercfg /q SCHEME_CURRENT <sub> <setting>: the AC value (the second-to-last hex number), None if not shown."""
    hx = re.findall(r"0x[0-9a-fA-F]+", text or "")
    return int(hx[-2], 16) if len(hx) >= 2 else None


def reg_data(text: str, name: str):
    m = re.search(rf"^\s*{re.escape(name)}\s+REG_\w+\s+(\S+)", text or "", re.M)
    if not m:
        return None
    v = m.group(1)
    try:
        return int(v, 16) if v.lower().startswith("0x") else int(v)
    except ValueError:
        return v


def covers(start_h, end_h, now=None, tz=None) -> bool | None:
    """Do Windows active hours [start_h, end_h) (the PC's local clock, may wrap midnight) cover 01:50-16:00 ET today?"""
    if start_h is None or end_h is None:
        return None
    now = now or dt.datetime.now(ET)
    d = now.astimezone(ET).date()
    a = dt.datetime(d.year, d.month, d.day, BOT_HOURS_ET[0], BOT_HOURS_ET[1], tzinfo=ET).astimezone(tz)
    b = dt.datetime(d.year, d.month, d.day, BOT_HOURS_ET[2], BOT_HOURS_ET[3], tzinfo=ET).astimezone(tz)
    hours = set()
    h = int(start_h) % 24
    while h != int(end_h) % 24 and len(hours) < 24:
        hours.add(h)
        h = (h + 1) % 24
    need = set()
    t = a.replace(minute=0)
    while t < b:
        need.add(t.hour)
        t += dt.timedelta(hours=1)
    return need <= hours


def nic_rows(text: str) -> list:
    """The PowerShell JSON (one object or a list) -> [{"n", "d", "m", "off"}]."""
    try:
        j = json.loads(text or "null")
    except ValueError:
        return []
    j = [j] if isinstance(j, dict) else j if isinstance(j, list) else []
    return [r for r in j if isinstance(r, dict)]


def w32tm_status(text: str) -> dict:
    """w32tm /query /status -> {"source", "last" (text), "leap" (int), "denied": bool}."""
    t = text or ""
    out = {"denied": bool(re.search(r"access is denied|0x80070005", t, re.I))}
    m = re.search(r"^Source:\s*(.+)$", t, re.M)
    out["source"] = m.group(1).strip() if m else None
    m = re.search(r"^Last Successful Sync Time:\s*(.+)$", t, re.M)
    out["last"] = m.group(1).strip() if m else None
    m = re.search(r"^Leap Indicator:\s*(\d)", t, re.M)
    out["leap"] = int(m.group(1)) if m else None
    return out


def parse_sync_time(s):
    """'12/9/2026 8:01:02 PM' (the PC's local clock) -> epoch seconds, None when another format."""
    for fmt in ("%m/%d/%Y %I:%M:%S %p", "%d/%m/%Y %H:%M:%S", "%m/%d/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return time.mktime(dt.datetime.strptime(str(s).strip(), fmt).timetuple())
        except (ValueError, TypeError, OverflowError):
            continue
    return None


def onedrive_roots(env=None) -> list:
    e = os.environ if env is None else env
    out = []
    for k in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        v = e.get(k)
        if v and os.path.normcase(v) not in [os.path.normcase(x) for x in out]:
            out.append(v)
    return out


def under(path: str, roots) -> bool:
    try:
        p = os.path.normcase(os.path.realpath(path))
    except (OSError, ValueError):
        return False
    for r in roots or []:
        rr = os.path.normcase(os.path.realpath(r))
        if p == rr or p.startswith(rr.rstrip("\\/") + os.sep):
            return True
    return "\\onedrive" in p.replace("/", "\\") and not roots


# ------------------------------------------------------------------------------------------------ the checks
def check_sleep(run=_run) -> dict:
    _c, o1 = run(["powercfg", "/q", "SCHEME_CURRENT", "SUB_SLEEP", "STANDBYIDLE"])
    _c, o2 = run(["powercfg", "/q", "SCHEME_CURRENT", "SUB_SLEEP", "HIBERNATEIDLE"])
    sl, hb = powercfg_ac(o1), powercfg_ac(o2)
    if sl is None and hb is None:
        return F("sleep", "unknown", "sleep / hibernate timers not readable")
    if (sl or 0) == 0 and (hb or 0) == 0:
        return F("sleep", "ok", "never sleeps or hibernates by itself on AC power")
    return F("sleep", "warn", f"on AC power the PC sleeps after {sl // 60 if sl else 0} min / hibernates after {hb // 60 if hb else 0} min "
             "(0 = never): asleep = no bars, no trades", "Settings > System > Power > Screen and sleep: 'Never' when plugged in "
             "(or python -X utf8 tools/pc_always_on.py --apply in an Administrator window)")


def check_update(run=_run, now=None, tz=None) -> dict:
    key = r"HKLM\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings"
    _c, o = run(["reg", "query", key])
    a, b = reg_data(o, "ActiveHoursStart"), reg_data(o, "ActiveHoursEnd")
    cov = covers(a, b, now, tz) if isinstance(a, int) and isinstance(b, int) else None
    c2, _o = run(["reg", "query", r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired"])
    pending = c2 == 0
    _c, o3 = run(["reg", "query", r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "/v", "NoAutoRebootWithLoggedOnUsers"])
    norb = reg_data(o3, "NoAutoRebootWithLoggedOnUsers") == 1
    bits = []
    lvl = "ok"
    if cov is None:
        bits.append("active hours not readable / not set")
        lvl = "warn"
    elif not cov:
        bits.append(f"active hours {a}:00-{b}:00 (this PC's clock) do not cover the bots' 01:50-16:00 ET")
        lvl = "warn"
    else:
        bits.append(f"active hours {a}:00-{b}:00 cover the bots' hours")
    if pending:
        bits.append("Windows is WAITING TO RESTART (it may pick its own time)")
        lvl = "warn"
    if norb:
        bits.append("no forced restart while signed in")
    else:   # 12-16 and 12-17: Windows restarted the PC by itself at ~20:00 ET, right after the active hours ended
        bits.append("the no-forced-restart policy is not set (Windows may restart the PC by itself after the active hours)")
        lvl = "warn"
    fix = ""
    if lvl != "ok":
        fix = ("Settings > Windows Update > Advanced options > Active hours: Manually, 1 AM to 7 PM (Eastern); restart yourself on "
               "Saturday when it waits" if (cov is not True or pending) else "")
        if not norb:
            fix = (fix + "; " if fix else "") + "double-click tools\\bat\\PC_SETUP.bat and click Yes (sets the no-forced-restart policy)"
    return F("update", lvl, "; ".join(bits), fix)


def check_nic(run=_run) -> dict:
    ps = ("$ErrorActionPreference='SilentlyContinue'; Get-NetAdapter -Physical | Where-Object Status -eq 'Up' | ForEach-Object { "
          "$pm = Get-NetAdapterPowerManagement -Name $_.Name; [pscustomobject]@{n=$_.Name; d=$_.InterfaceDescription; "
          "m=\"$($_.PhysicalMediaType)\"; off=\"$($pm.AllowComputerToTurnOffDevice)\"} } | ConvertTo-Json -Compress")
    _c, o = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], 40)
    rows = nic_rows(o.strip().splitlines()[-1] if o.strip() else "")
    if not rows:
        return F("nic", "unknown", "network adapters not readable")
    wifi = [r for r in rows if re.search(r"802\.11|wi-?fi|wireless|wlan", f"{r.get('m')} {r.get('d')}", re.I)]
    saver = [str(r.get("n"))[:30] for r in rows if str(r.get("off")).lower() == "enabled"]
    unk = [str(r.get("n"))[:30] for r in rows if str(r.get("off")).lower() not in ("enabled", "disabled", "unsupported")]
    bits, lvl = [], "ok"
    if saver:
        bits.append("Windows may turn off " + ", ".join(saver) + " to save power")
        lvl = "warn"
    if wifi and len(wifi) == len(rows):
        bits.append("the PC is on Wi-Fi only (a cable drops less)")
        lvl = "warn"
    if unk and not saver:
        bits.append("power setting not readable for " + ", ".join(unk))
        lvl = "unknown" if lvl == "ok" else lvl
    if not bits:
        bits.append(f"{len(rows)} connected adapter(s), power saving off" + (" (Wi-Fi + cable)" if wifi else ""))
    return F("nic", lvl, "; ".join(bits), "Device Manager > Network adapters > (the adapter) > Power Management: untick 'Allow the "
             "computer to turn off this device to save power'" if saver else "")


def check_disk(root: str = ROOT, nt_folder: str | None = None) -> dict:
    seen, bits, worst = set(), [], "ok"
    for label, p in (("bot", root), ("NinjaTrader", nt_folder)):
        if not p or not os.path.exists(p):
            continue
        try:
            u = shutil.disk_usage(p)
        except OSError:
            continue
        dev = os.path.splitdrive(os.path.realpath(p))[0] or "/"
        if dev in seen:
            continue
        seen.add(dev)
        g = u.free / 1024 ** 3
        lv = "bad" if g < DISK_RED_GB else "warn" if g < DISK_LOW_GB else "ok"
        worst = lv if ("ok", "warn", "bad").index(lv) > ("ok", "warn", "bad").index(worst) else worst
        bits.append(f"{label} drive {dev or '/'}: {g:.1f} GB free")
    if not bits:
        return F("disk", "unknown", "disk not readable")
    return F("disk", worst, "; ".join(bits), "double-click tools\\bat\\MAKE_ROOM.bat (cleans + moves research files)" if worst != "ok" else "")


def check_time(root: str = ROOT, run=_run, now=None) -> dict:
    now = now or time.time()
    drift = None
    try:
        from engine.self_heal import clock_drift
        drift = clock_drift(root, now)
    except Exception:  # noqa: BLE001
        drift = None
    _c, o = run(["w32tm", "/query", "/status"])
    st = w32tm_status(o)
    bits, lvl = [], "ok"
    if drift is not None:
        bits.append(f"clock {abs(drift):.1f} s {'behind' if drift > 0 else 'ahead'}")
        if abs(drift) > 2.0:
            lvl = "bad"
    last = parse_sync_time(st.get("last")) if st.get("last") else None
    if st.get("source"):
        bits.append(f"synced from {st['source'].split(',')[0][:40]}")
        if "cmos" in st["source"].lower() or "free-running" in st["source"].lower():
            lvl = "warn" if lvl == "ok" else lvl
            bits.append("(no internet time source)")
    if last is not None and now - last > SYNC_OLD_S:
        bits.append(f"last sync {int((now - last) // 86400)} days ago")
        lvl = "warn" if lvl == "ok" else lvl
    if st.get("leap") == 3:
        bits.append("Windows says not synchronized")
        lvl = "warn" if lvl == "ok" else lvl
    if not bits:
        return F("time", "unknown", "time sync not readable" + (" (w32tm needs an Administrator window)" if st.get("denied") else ""))
    return F("time", lvl, "; ".join(bits), "double-click FIX_CLOCK.bat once (right-click > Run as administrator)" if lvl != "ok" else "")


def check_onedrive(root: str = ROOT, nt_folder: str | None = None, env=None) -> dict:
    roots = onedrive_roots(env)
    inside = []
    for label, p in (("the bot folder", root), ("the bot's data folder", os.path.join(root, "data")), ("NinjaTrader 8", nt_folder)):
        if p and os.path.exists(p) and under(p, roots):
            inside.append(label)
    if not roots and os.name == "nt":
        return F("onedrive", "ok", "OneDrive not set up for this Windows user")
    if inside:
        return F("onedrive", "warn", ", ".join(inside) + " inside OneDrive (syncing can lock or empty order / bar files)",
                 "NinjaTrader: double-click tools\\bat\\NT_OFF_ONEDRIVE.bat (keeps it on this PC); the bot folder: tools\\bat\\MOVE_BOT.bat")
    return F("onedrive", "ok" if os.name == "nt" else "unknown", "bot folder, data and NinjaTrader 8 outside OneDrive")


USB_SUB, USB_SET = "2a737441-1930-4402-8d77-b2bebba308a3", "48e6b7a6-50f5-4782-a5d4-53bb8f07e226"


def check_usb(run=_run) -> dict:
    _c, o = run(["powercfg", "/q", "SCHEME_CURRENT", USB_SUB, USB_SET])
    v = powercfg_ac(o)
    if v is None:
        return F("usb", "unknown", "USB selective suspend not readable (not on this power plan / PC)")
    if v == 0:
        return F("usb", "ok", "USB selective suspend off when plugged in")
    return F("usb", "warn", "USB selective suspend is ON: Windows may power down a USB network adapter or dongle",
             "double-click tools\\bat\\PC_SETUP.bat (turns it off, plugged-in only)")


def check_ntauto(nt_folder: str | None = None) -> dict:
    try:
        from engine.pc_checklist import nt_autoconnect
        v = nt_autoconnect(nt_folder)
    except Exception:  # noqa: BLE001
        v = None
    if v is True:
        return F("ntauto", "ok", "NinjaTrader 'Connect on startup' is on (a restart logs in by itself)")
    if v is False:
        return F("ntauto", "warn", "NinjaTrader 'Connect on startup' is OFF: after a restart it opens but never logs in",
                 "double-click tools\\bat\\PC_SETUP.bat with NinjaTrader closed, or NinjaTrader > Connections > Configure > "
                 "your MFFU connection > tick 'Connect on startup' > OK")
    return F("ntauto", "unknown", "NinjaTrader 'Connect on startup' not readable from its config file")


WINLOGON = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon"


def check_signin(run=_run) -> dict:
    """Does Windows sign in by itself after a restart? Reads ONLY the AutoAdminLogon flag (never the user name, never a password).
    Off = after any restart (Windows Update, a power cut) the PC waits at the sign-in screen: the bot, NinjaTrader and every report
    task need a signed-in desktop, so the PC goes silent until someone signs in. Turning it on is the owner's own choice
    (docs/PC_ALWAYS_ON.md 'Auto sign-in', Microsoft's free Autologon tool); this only reports it."""
    code, o = run(["reg", "query", WINLOGON, "/v", "AutoAdminLogon"])
    missing = code == 1 and "ERROR:" in (o or "")       # reg's own "unable to find the specified registry key or value" = never set
    if code != 0 and not missing:
        return F("signin", "unknown", "Windows auto sign-in not readable")
    v = reg_data(o, "AutoAdminLogon") if code == 0 else None
    if str(v).strip() == "1":
        return F("signin", "ok", "Windows signs in by itself after a restart (the bot comes back on its own)")
    return F("signin", "warn", "Windows does NOT sign in by itself: after any restart the PC waits at the sign-in screen and "
             "nothing runs (no bot, no report) until someone signs in",
             "once, your choice: Microsoft's free Autologon tool (docs/PC_ALWAYS_ON.md, 'Auto sign-in'); your password stays in "
             "Windows, never in the repo")


def audit(root: str = ROOT, run=_run, env=None, nt_folder=..., now=None) -> list:
    if nt_folder is ...:
        try:
            from engine.self_heal import nt_folder as _f
            nt_folder = _f(env)
        except Exception:  # noqa: BLE001
            nt_folder = None
    if os.name != "nt" and run is _run:
        out = [F(k, "unknown", "Windows only") for k in ("sleep", "update", "nic", "time")]
        return out + [check_disk(root, nt_folder), check_onedrive(root, nt_folder, env), F("usb", "unknown", "Windows only"),
                      check_ntauto(nt_folder), F("signin", "unknown", "Windows only")]
    out = []
    for fn in (lambda: check_sleep(run), lambda: check_update(run), lambda: check_nic(run), lambda: check_disk(root, nt_folder),
               lambda: check_time(root, run, now), lambda: check_onedrive(root, nt_folder, env), lambda: check_usb(run),
               lambda: check_ntauto(nt_folder), lambda: check_signin(run)):
        try:
            out.append(fn())
        except Exception as e:  # noqa: BLE001
            out.append(F("error", "unknown", f"check failed softly ({e.__class__.__name__})"))
    return out


def save(findings: list, root: str = ROOT, now=None) -> str:
    p = os.path.join(root, OUT_REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"v": 1, "t": int(now or time.time()), "findings": findings}, fh, indent=1)
    os.replace(tmp, p)
    return p


def text(findings: list) -> str:
    tag = {"ok": "[OK]  ", "warn": "[LOOK]", "bad": "[FIX] ", "unknown": "[??]  "}
    lines = []
    for f in findings:
        lines.append(f"  {tag.get(f['level'], '[??]  ')} {f['key']:<9} {f['text']}")
        if f.get("fix") and f["level"] in ("warn", "bad"):
            lines.append(f"         {'':<9} -> {f['fix']}")
    return "\n".join(lines)


def maybe_run(root: str = ROOT, now=None, env=None, say=None, run=None, windows=None) -> dict | None:
    """The PC report's daily run (tools/pc_report.main, after the ARGUS check): Windows only, once every ~23 h, never 01:50-16:00 ET
    on a weekday, LE_WIN_AUDIT=0 = off. run / windows: the tests' fakes. Never raises."""
    try:
        e = os.environ if env is None else env
        win = (os.name == "nt") if windows is None else bool(windows)
        if str(e.get("LE_WIN_AUDIT", "")).lower() in ("0", "off", "no", "false") or not win:
            return None
        now = now or time.time()
        t = dt.datetime.fromtimestamp(now, ET)
        if t.weekday() < 5 and 110 <= t.hour * 60 + t.minute < 960:
            return None
        try:
            with open(os.path.join(root, OUT_REL), encoding="utf-8") as fh:
                last = float(json.load(fh).get("t") or 0)
        except Exception:  # noqa: BLE001
            last = 0.0
        if now - last < EVERY_S:
            return None
        f = audit(root, run=run or _run, env=env)
        save(f, root, now)
        if str(e.get("LE_PC_DIAG", "")).lower() not in ("0", "off", "no", "false"):   # night-pcsetup: the cloud report, read only
            try:
                from tools import pc_setup as _ps
                _ps.report_only(root, run=run or _run, env=env, now=now, audit=f)
            except Exception:  # noqa: BLE001
                pass
        if say:
            look = [x["key"] for x in f if x["level"] in ("warn", "bad")]
            say("  [..]  Windows audit (read only): " + (", ".join(look) + " need a look" if look else "nothing needs a look"))
        return {"findings": f}
    except Exception:  # noqa: BLE001
        return None


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    print("WINDOWS AUDIT (read only: nothing is changed)\n")
    f = audit()
    try:
        p = save(f)
    except OSError:
        p = None
    if "--json" in a:
        print(json.dumps(f, indent=1))
    else:
        print(text(f))
    look = [x["key"] for x in f if x["level"] in ("warn", "bad")]
    print("\n  " + ("Needs a look: " + ", ".join(look) if look else "Nothing needs a look.")
          + (f"  (saved for the phone's status: {os.path.relpath(p, ROOT)})" if p else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
