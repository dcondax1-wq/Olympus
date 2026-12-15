r"""PC SETUP (night-pcsetup 2026-12-15): ONE double-click that makes the Windows PC trading-proof, then a plain checklist.

    double-click tools\bat\PC_SETUP.bat (TRADE HOME M -> 47): asks Windows for Administrator once, fixes what is safe, prints
    what it fixed and what still needs your hands, pushes the same short list to your phone (your private ntfy topic).

What it FIXES (each one safe to run twice: already right = left alone; the value it had is saved first, --undo puts it back):
  power      plugged-in only, on the power plan in use: never sleeps, never hibernates, disk never sleeps,
             USB selective suspend off, Wi-Fi adapter at full power (powercfg /setacvalueindex ... then /setactive)
  update     Windows Update active hours set to cover the bots' day (01:00-19:00 ET, in this PC's own clock; 18 h = Windows' max),
             "automatically adjust active hours" off, and the policy "no automatic restart while someone is signed in"
  nic        "Allow the computer to turn off this device to save power" OFF on every physical network adapter. Changing it can
             blink the adapter, so ONLY outside 01:50-16:00 ET on weekdays and only when every account is flat; else "later"
  ntauto     NinjaTrader 8 'Connect on startup' (its config.xml), ONLY while NinjaTrader is CLOSED, after a dated backup copy
             (config.xml.pcsetup-<date>.bak next to it), only for real connections (never Simulation / Playback / Replay), and only
             when the file is valid XML before and after. The file does not say -> a hand step (the 1-minute tick).
  onedrive   the NinjaTrader 8 folder inside OneDrive -> pinned "always keep on this device" (scripts\nt_off_onedrive.ps1, no
             move); moving it out stays a hand step (tools\bat\NT_OFF_ONEDRIVE.bat, Y)
What stays a HAND step (printed with the exact clicks): a network cable when the PC is on Wi-Fi only, Windows waiting to restart
(restart on Saturday), automatic sign-in (docs/PC_ALWAYS_ON.md), NinjaTrader's tick when its file does not say.

It NEVER arms live, never places or cancels an order, never starts / stops the bot or NinjaTrader, never deletes a NinjaTrader
file, never touches live_model*.json. After the fixes it runs the read-only audit (tools/win_audit.py) and saves
logs/argus/win_audit.json, so the next 15-minute PC report carries the result to the cloud (reporter.ag "w": "ok" or the keys
that still need a look, e.g. "nic,ntauto"); its own record is logs/pc_setup/last.json, the saved old values logs/pc_setup/state.json.

  python -X utf8 tools/pc_setup.py            fix + checklist + phone push (Windows, Administrator for most fixes)
  python -X utf8 tools/pc_setup.py --check    the plan only: what it WOULD change (changes nothing)
  python -X utf8 tools/pc_setup.py --undo     put back every value it changed (NinjaTrader's file from its backup, closed only)
                                              (= tools\bat\UNDO_PC_SETUP.bat, TRADE HOME M -> 48)
  --no-push   no phone message      --json   the result as JSON
  defender   Microsoft Defender exclusions for exactly two folders: the bot folder and NinjaTrader 8 (Add-MpPreference
             -ExclusionPath). Protection itself is NEVER turned off; another antivirus = left alone, a hand note
  clock      w32tm /resync when the clock drifted > 2 s, Windows says unsynchronized or the last sync is > 7 days old (only
             off-hours + flat: the clock can jump). No internet time source at all -> FIX_CLOCK.bat (a hand step)
THE FLAT RULE (lead 2026-12-15): network / clock / NinjaTrader changes are REFUSED while a position may be open
(engine.autoupdate.files_flat_reason, fails closed) and the network / clock ones also on weekdays 01:50-16:00 ET. Power, update
and Defender settings never interrupt anything and are set any time.
Every item has: the change, its purpose, how to verify it by hand, and its rollback (printed with --explain, in the report, and in
docs/PC_SETUP.md). Rollback for everything: tools\bat\UNDO_PC_SETUP.bat (= --undo).
The CLOUD REPORT: logs/pc_setup/report.json (every item's status + the read-only diagnostics of tools/pc_diag.py: events around
outages, Reliability Monitor, the bot's task history, disk health, capacity, CPU hogs, memory, antivirus, OneDrive conflicts,
startup). No paths, no user / computer names. It rides the evening PC data pack to the cloud (engine/pc_dock: pc_audit.json.gz on
branch pc-data; read it with python tools/pc_data.py) and its one-line verdict rides the phone push.
  --report    read + diagnose + write the report only (changes nothing)      --explain   print purpose / verify / rollback per item
Not done, on purpose: login / MFA. The bot needs a signed-in Windows desktop (NinjaTrader is a desktop app); auto sign-in is the
owner's own Autologon choice, and a broker / NinjaTrader login that asks for a code is never bypassed (it stays a hand step).
Tests: tests/test_pc_setup.py (the plan, the XML edit, the clocks, undo, the report; a fake Windows, never a real command).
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
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import win_audit as W  # noqa: E402

NY = ZoneInfo("America/New_York")
STATE_REL = os.path.join("logs", "pc_setup", "state.json")
LAST_REL = os.path.join("logs", "pc_setup", "last.json")
ACTIVE_ET = (1, 19)              # Windows Update may not restart 01:00-19:00 ET (covers the bots' 01:50-16:00 ET + the evening)
MAX_ACTIVE_H = 18                # Windows' longest active-hours span

# (key, powercfg subgroup, setting, what it means at 0) - the plugged-in (AC) value only; the battery value is never touched
POWER = (
    ("sleep", "SUB_SLEEP", "STANDBYIDLE", "never sleeps when plugged in"),
    ("hibernate", "SUB_SLEEP", "HIBERNATEIDLE", "never hibernates when plugged in"),
    ("disk_sleep", "SUB_DISK", "DISKIDLE", "the disk never sleeps when plugged in"),
    ("usb", W.USB_SUB, W.USB_SET, "USB selective suspend off when plugged in"),
    ("wifi_power", "19cab44c-1406-4e15-8d6c-e2e2a6327e25", "12bbebe6-58d6-4636-95bb-3217ef867c1a", "Wi-Fi adapter at full power"),
)
UX_KEY = r"HKLM\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings"
POL_KEY = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate"
AU_KEY = POL_KEY + r"\AU"
WINLOGON = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon"
REBOOT_KEY = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired"

AUTO_TAGS = ("connectonstartup", "isconnectonstartup", "autoconnect", "connectatstartup")   # = engine/pc_checklist._AUTOCONNECT
NAME_TAGS = ("name", "connectionname", "displayname")
SKIP_CONN = re.compile(r"simulat|playback|replay", re.I)
_AUTO_RE = re.compile(r"<(?:[\w.-]+:)?(ConnectOnStartup|IsConnectOnStartup|AutoConnect|ConnectAtStartup)(?:\s[^>]*)?>\s*(true|false)\s*</",
                      re.I)
NIC_PS = ("$ErrorActionPreference='SilentlyContinue'; Get-NetAdapter -Physical | ForEach-Object { "
          "$pm = Get-NetAdapterPowerManagement -Name $_.Name; [pscustomobject]@{n=$_.Name; d=$_.InterfaceDescription; "
          "m=\"$($_.PhysicalMediaType)\"; s=\"$($_.Status)\"; off=\"$($pm.AllowComputerToTurnOffDevice)\"} } | ConvertTo-Json -Compress")
DEF_PS = ("$ErrorActionPreference='SilentlyContinue'; $s=Get-MpComputerStatus; $p=Get-MpPreference; "
          "[pscustomobject]@{rt=$s.RealTimeProtectionEnabled; av=$s.AntivirusEnabled; ex=@($p.ExclusionPath)} | ConvertTo-Json -Compress")
REPORT_REL = os.path.join("logs", "pc_setup", "report.json")
DISRUPTIVE = ("nic", "clock", "ntauto")        # refused while a position may be open (the flat rule)
OFF_HOURS_ONLY = ("nic", "clock")              # ... and on weekdays 01:50-16:00 ET
UNDO = "tools\\bat\\UNDO_PC_SETUP.bat (sets the saved old value back)"

# key -> (purpose, how to verify by hand, rollback)
META = {
    "sleep": ("an asleep PC gets no bars and places no trades",
              "powercfg /q SCHEME_CURRENT SUB_SLEEP STANDBYIDLE -> 'Current AC Power Setting Index: 0x00000000'", UNDO),
    "hibernate": ("hibernation stops NinjaTrader and the bot (scripts\\schedule_pc.ps1's planned 16:35 ET hibernate after the day, "
                  "only when flat, is separate and stays)",
                  "powercfg /q SCHEME_CURRENT SUB_SLEEP HIBERNATEIDLE -> AC index 0x00000000", UNDO),
    "disk_sleep": ("a sleeping disk stalls NinjaTrader's file writes (order files) for seconds",
                   "powercfg /q SCHEME_CURRENT SUB_DISK DISKIDLE -> AC index 0x00000000", UNDO),
    "usb": ("Windows can power down a USB network adapter / dongle to save power",
            f"powercfg /q SCHEME_CURRENT {W.USB_SUB} {W.USB_SET} -> AC index 0x00000000", UNDO),
    "wifi_power": ("Wi-Fi power saving adds lag and drops",
                   "powercfg /q SCHEME_CURRENT 19cab44c-1406-4e15-8d6c-e2e2a6327e25 12bbebe6-58d6-4636-95bb-3217ef867c1a -> AC index 0x0",
                   UNDO),
    "update": ("Windows Update must not restart the PC in the bots' hours or the 16:00-17:30 ET update window; updates still "
               "install (never disabled), the restart happens 19:00-01:00 ET or when you restart",
               "Settings > Windows Update > Advanced options > Active hours; reg query "
               "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate\\AU /v NoAutoRebootWithLoggedOnUsers -> 0x1", UNDO),
    "nic": ("Windows turning the network adapter off = NinjaTrader disconnected",
            "PowerShell: Get-NetAdapterPowerManagement | Select Name,AllowComputerToTurnOffDevice -> Disabled", UNDO),
    "wired": ("a cable drops far less than Wi-Fi", "the report's net.wifi = false (the internet route is on the cable)",
              "nothing to undo (unplug the cable)"),
    "defender": ("Defender scanning every NinjaTrader / bot file write slows orders and can lock a file; ONLY these two folders "
                 "are excluded, protection stays on for the rest of the PC",
                 "PowerShell (Administrator): (Get-MpPreference).ExclusionPath lists the two folders; Windows Security still 'on'",
                 UNDO + " (Remove-MpPreference on exactly the folders it added)"),
    "clock": ("orders and the bars are timed by the clock; > 2 s off = late or early entries",
              "w32tm /query /status -> 'Last Successful Sync Time' today, Source = a time server", "none needed (a sync changes no setting)"),
    "ntauto": ("after a restart / crash NinjaTrader reopens but sits logged out unless 'Connect on startup' is ticked",
               "NinjaTrader > Connections > Configure > your MFFU connection: 'Connect on startup' ticked",
               UNDO + " (copies config.xml.pcsetup-<date>.bak back; NinjaTrader closed)"),
    "onedrive": ("OneDrive can lock or turn a NinjaTrader file into a cloud-only placeholder",
                 "File Explorer: the NinjaTrader 8 folder shows the solid green 'always keep on this device' mark",
                 "right-click the folder > Free up space (or attrib -P)"),
    "onedrive_move": ("NinjaTrader always keeps its files in Windows' Documents folder (it has no setting to move them); the "
                      "supported way out of OneDrive is to stop OneDrive backing up Documents",
                      "File Explorer > Documents > Properties > Location shows C:\\Users\\<you>\\Documents (not ...\\OneDrive\\...)",
                      "OneDrive > Settings > Sync and backup > Manage back up > Documents on"),
    "onedrive_bot": ("the bot's own files in OneDrive can be locked mid-write", "the report's onedrive item = ok",
                     "tools\\bat\\MOVE_BOT.bat moves it back"),
    "reboot": ("a restart Windows is waiting for can still come at a bad moment", "the report's reboot item gone",
               "nothing to undo"),
    "signin": ("after a power cut / update restart the bot starts only once Windows is signed in",
               "restart on a Saturday: the desktop appears without typing a password", "Autologon > Disable"),
    "bios": ("after a power cut the PC must switch itself back on", "pull the plug on a Saturday, plug back in: it starts by itself",
             "the same BIOS setting back to 'Power Off'"),
}


def _run(cmd, timeout: int = 40) -> tuple:
    return W._run(cmd, timeout)


# ------------------------------------------------------------------------------------------------ pure helpers (tests)
def in_trading_window(now=None) -> bool:
    """Weekday 01:50-16:00 ET: the bots' day (nothing here that can blink the network runs then)."""
    t = dt.datetime.fromtimestamp(now if now is not None else time.time(), NY)
    return t.weekday() < 5 and 110 <= t.hour * 60 + t.minute < 960


def active_hours_local(tz=None, now=None) -> tuple:
    """Windows active hours (this PC's clock, whole hours) that cover 01:00-19:00 ET today, at most 18 h. tz=None: this PC's zone."""
    now = now if now is not None else time.time()
    d = dt.datetime.fromtimestamp(now, NY).date()
    a = dt.datetime(d.year, d.month, d.day, ACTIVE_ET[0], 0, tzinfo=NY).astimezone(tz)
    b = dt.datetime(d.year, d.month, d.day, ACTIVE_ET[1], 0, tzinfo=NY).astimezone(tz)
    start = a.hour
    end = (b.hour + (1 if b.minute or b.second else 0)) % 24
    if (end - start) % 24 > MAX_ACTIVE_H:
        end = (start + MAX_ACTIVE_H) % 24
    return start, end


def nic_rows(text: str) -> list:
    t = (text or "").strip()
    return W.nic_rows(t.splitlines()[-1] if t else "")


def is_wifi(row: dict) -> bool:
    return bool(re.search(r"802\.11|wi-?fi|wireless|wlan", f"{row.get('m')} {row.get('d')}", re.I))


def ps_quote(s: str) -> str:
    return "'" + str(s).replace("'", "''") + "'"


def _local(tag) -> str:
    return str(tag).rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def _conn_name(el, parents) -> str | None:
    for node in (parents.get(el), parents.get(parents.get(el)) if parents.get(el) is not None else None):
        if node is None:
            continue
        for ch in list(node):
            if _local(ch.tag) in NAME_TAGS and (ch.text or "").strip():
                return ch.text.strip()
        for k, v in node.attrib.items():
            if _local(k) in NAME_TAGS and str(v).strip():
                return str(v).strip()
    return None


def flip_autoconnect(raw: bytes) -> dict:
    """NinjaTrader's config.xml bytes -> {"new": bytes | None, "flipped": [names], "skipped": [(name, why)], "why": str}.
    Only the true/false text of a 'Connect on startup' element of a REAL connection changes (a text edit: every other byte stays);
    the result must parse again. new=None = nothing to change or not safe (why says which)."""
    out = {"new": None, "flipped": [], "skipped": [], "on": [], "why": ""}
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        out["why"] = f"not valid XML ({e})"
        return out
    bom = raw.startswith(b"\xef\xbb\xbf")
    try:
        txt = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        out["why"] = "not UTF-8"
        return out
    parents = {c: p for p in root.iter() for c in p}
    els = [e for e in root.iter() if _local(e.tag) in AUTO_TAGS and (e.text or "").strip().lower() in ("true", "false")]
    hits = list(_AUTO_RE.finditer(txt))
    if not els:
        out["why"] = "the file has no 'Connect on startup' setting"
        return out
    if len(hits) != len(els):
        out["why"] = f"the setting shows up {len(hits)} times in the text but {len(els)} in the XML (comments?): not edited"
        return out
    spans = []
    for e, m in zip(els, hits):
        name = _conn_name(e, parents)
        val = e.text.strip().lower()
        if name and val == "true":
            out["on"].append(name)
        if val != "false":
            continue
        if not name:
            out["skipped"].append(("?", "no connection name next to it"))
        elif SKIP_CONN.search(name):
            out["skipped"].append((name, "simulation / playback: left as it is"))
        else:
            spans.append((m.start(2), m.end(2), m.group(2)))
            out["flipped"].append(name)
    if not spans:
        out["why"] = "already on" if out["on"] else "no real connection to switch on"
        return out
    parts, last = [], 0
    for s, e, old in spans:
        parts += [txt[last:s], "TRUE" if old.isupper() else "True" if old[0].isupper() else "true"]
        last = e
    parts.append(txt[last:])
    new = ("\ufeff" if bom else "") + "".join(parts)
    nb = new.encode("utf-8")
    try:
        ET.fromstring(nb)
    except ET.ParseError as e:  # pragma: no cover - a value swap cannot break the XML, but never write a file that does not parse
        out["why"] = f"the edit would not parse ({e})"
        out["flipped"] = []
        return out
    out["new"] = nb
    return out


# ------------------------------------------------------------------------------------------------ reading the PC
def is_admin() -> bool:
    if os.name != "nt":
        return False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        return False


def nt_running(run=_run) -> bool:
    _c, o = run(["tasklist", "/FI", "IMAGENAME eq NinjaTrader.exe", "/NH"])
    return "ninjatrader.exe" in (o or "").lower()


def reg_value(run, key: str, name: str):
    c, o = run(["reg", "query", key, "/v", name])
    return W.reg_data(o, name) if c == 0 else None


def flat_why(root: str = ROOT) -> str | None:
    """Why NOT every account is flat (engine/autoupdate.files_flat_reason), None = flat. Not readable = not flat (fails closed)."""
    try:
        from engine.autoupdate import files_flat_reason
        return files_flat_reason(root)
    except Exception as e:  # noqa: BLE001
        return f"flat check not readable ({e.__class__.__name__})"


def read_pc(run=_run, root: str = ROOT, nt_folder=..., env=None, now=None, admin=None, nt_open=None, flat=...) -> dict:
    """Every reading the plan needs, in one dict (the tests pass a fake runner + fixed answers)."""
    if nt_folder is ...:
        try:
            from engine.self_heal import nt_folder as _f
            nt_folder = _f(env)
        except Exception:  # noqa: BLE001
            nt_folder = None
    r = {"now": now if now is not None else time.time(), "admin": is_admin() if admin is None else bool(admin),
         "nt_folder": nt_folder, "root": root, "power": {}, "reg": {}}
    for key, sub, st, _w in POWER:
        _c, o = run(["powercfg", "/q", "SCHEME_CURRENT", sub, st])
        r["power"][key] = W.powercfg_ac(o)
    for k, n in ((UX_KEY, "ActiveHoursStart"), (UX_KEY, "ActiveHoursEnd"), (UX_KEY, "SmartActiveHoursState"),
                 (POL_KEY, "SetActiveHours"), (POL_KEY, "ActiveHoursStart"), (POL_KEY, "ActiveHoursEnd"),
                 (AU_KEY, "NoAutoRebootWithLoggedOnUsers"), (WINLOGON, "AutoAdminLogon")):
        r["reg"][k + "\\" + n] = reg_value(run, k, n)
    c, _o = run(["reg", "query", REBOOT_KEY])
    r["reboot"] = c == 0
    _c, o = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", NIC_PS], 60)
    r["nics"] = nic_rows(o)
    _c, o = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", DEF_PS], 60)
    d = nic_rows(o)
    r["defender"] = d[0] if d else None
    _c, o = run(["w32tm", "/query", "/status"])
    r["w32"] = W.w32tm_status(o)
    try:
        from engine.self_heal import clock_drift
        r["drift"] = clock_drift(root, r["now"])
    except Exception:  # noqa: BLE001
        r["drift"] = None
    r["nt_open"] = nt_running(run) if nt_open is None else bool(nt_open)
    r["ntauto"] = None
    r["nt_cfg"] = os.path.join(nt_folder, "config.xml") if nt_folder else None
    if r["nt_cfg"] and os.path.isfile(r["nt_cfg"]):
        try:
            with open(r["nt_cfg"], "rb") as fh:
                f = flip_autoconnect(fh.read())
            r["ntauto"] = True if (f["on"] and not f["flipped"]) else False if f["flipped"] else None
            r["nt_flip"] = {k: f[k] for k in ("flipped", "skipped", "on", "why")}
        except OSError:
            pass
    roots = W.onedrive_roots(env)
    r["od_nt"] = bool(nt_folder and os.path.exists(nt_folder) and W.under(nt_folder, roots))
    r["od_bot"] = bool(W.under(root, roots)) if roots else False
    r["flat"] = flat_why(root) if flat is ... else flat
    return r


# ------------------------------------------------------------------------------------------------ the plan
def S(key, status, label, cmds=None, hand="", admin=True, kind="cmd", before=None) -> dict:
    """status: ok (already right) | fix (will change) | later (safe only off-hours / flat) | hand (your step) | info."""
    m = META.get(key, ("", "", ""))
    return {"key": key, "status": status, "label": label, "cmds": cmds or [], "hand": hand, "admin": admin, "kind": kind,
            "before": before or {}, "purpose": m[0], "verify": m[1], "rollback": m[2]}


def plan(r: dict, tz=None) -> list:
    out = []
    pw = r.get("power") or {}
    for key, sub, st, what in POWER:
        v = pw.get(key)
        if v == 0:
            out.append(S(key, "ok", what))
        elif v is None and key in ("usb", "wifi_power"):
            out.append(S(key, "info", f"{what}: not on this PC's power plan (nothing to set)"))
        else:
            out.append(S(key, "fix", what, [["powercfg", "/setacvalueindex", "SCHEME_CURRENT", sub, st, "0"],
                                              ["powercfg", "/setactive", "SCHEME_CURRENT"]], before={"power": {key: v}}))
    a, b = active_hours_local(tz, r.get("now"))
    want = {UX_KEY + "\\ActiveHoursStart": a, UX_KEY + "\\ActiveHoursEnd": b, UX_KEY + "\\SmartActiveHoursState": 0,
            POL_KEY + "\\SetActiveHours": 1, POL_KEY + "\\ActiveHoursStart": a, POL_KEY + "\\ActiveHoursEnd": b,
            AU_KEY + "\\NoAutoRebootWithLoggedOnUsers": 1}
    rg = r.get("reg") or {}
    diff = {k: v for k, v in want.items() if rg.get(k) != v}
    lbl = f"Windows Update never restarts {a}:00-{b}:00 (this PC's clock = 01:00-19:00 ET) or while you are signed in"
    if diff:
        cmds = [["reg", "add", k.rsplit("\\", 1)[0], "/v", k.rsplit("\\", 1)[1], "/t", "REG_DWORD", "/d", str(v), "/f"]
                for k, v in diff.items()]
        out.append(S("update", "fix", lbl, cmds, before={"reg": {k: rg.get(k) for k in diff}}))
    else:
        out.append(S("update", "ok", lbl))
    nics = r.get("nics") or []
    saver = [n for n in nics if str(n.get("off")).lower() == "enabled"]
    if not nics:
        out.append(S("nic", "hand", "network adapters not readable here",
                     hand="Device Manager > Network adapters > each adapter > Power Management: untick 'Allow the computer to turn "
                          "off this device to save power'", admin=False))
    elif saver:
        names = ", ".join(str(n.get("n"))[:30] for n in saver)
        cmds = [["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 f"Set-NetAdapterPowerManagement -Name {ps_quote(n.get('n'))} -AllowComputerToTurnOffDevice Disabled -ErrorAction Stop"]
                for n in saver]
        out.append(S("nic", "fix", f"Windows may no longer turn off {names} to save power", cmds,
                     before={"nic": {str(n.get('n')): "Enabled" for n in saver}}))
    else:
        out.append(S("nic", "ok", "network adapters: Windows never turns them off to save power"))
    up = [n for n in nics if str(n.get("s")).lower() == "up"]
    if up and all(is_wifi(n) for n in up):
        out.append(S("wired", "hand", "the PC is on Wi-Fi only",
                     hand="plug a network cable from the router into the PC (a cable drops far less than Wi-Fi)", admin=False))
    elif up:
        out.append(S("wired", "ok", "a network cable is connected"))
    na = r.get("ntauto")
    tick = "NinjaTrader > Connections > Configure > your MFFU connection > tick 'Connect on startup' > OK (1 minute, once)"
    flip = r.get("nt_flip") or {}
    if na is True:
        out.append(S("ntauto", "ok", "NinjaTrader 'Connect on startup' is on (" + ", ".join(flip.get("on") or [])[:60] + ")",
                     admin=False))
    elif na is False and r.get("nt_open"):
        out.append(S("ntauto", "hand", "NinjaTrader 'Connect on startup' is OFF (NinjaTrader is open: its file is left alone)",
                     hand=tick + ". Or close NinjaTrader after 16:00 ET when flat and double-click PC_SETUP again", admin=False))
    elif na is False:
        out.append(S("ntauto", "fix", "NinjaTrader 'Connect on startup' ON for " + ", ".join(flip.get("flipped") or []),
                     kind="nt_xml", admin=False))
    else:
        why = flip.get("why") or ("NinjaTrader 8 folder not found" if not r.get("nt_folder") else "its config.xml not found")
        out.append(S("ntauto", "hand", f"NinjaTrader 'Connect on startup' not readable from its file ({why})", hand=tick, admin=False))
    if r.get("od_nt"):
        out.append(S("onedrive", "fix", "NinjaTrader 8 folder pinned 'always keep on this device' (OneDrive never empties a file)",
                     [["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                       os.path.join(ROOT, "scripts", "nt_off_onedrive.ps1")]], kind="cmd", admin=False))
        out.append(S("onedrive_move", "hand", "the NinjaTrader 8 folder is inside OneDrive (NinjaTrader cannot move it itself)",
                     hand="after 16:00 ET, flat, NinjaTrader closed: first copy Documents\\NinjaTrader 8 to a USB stick (backup); "
                          "then OneDrive (cloud icon) > Settings > Sync and backup > Manage back up > turn OFF Documents > Stop "
                          "backup (Documents goes back to this PC). Open NinjaTrader: your workspaces + Connections must be there; "
                          "then double-click PC_SETUP again (it checks). Not sure? tools\\bat\\NT_OFF_ONEDRIVE.bat only pins it",
                     admin=False))
    else:
        out.append(S("onedrive", "ok", "NinjaTrader 8 folder outside OneDrive", admin=False))
    if r.get("od_bot"):
        out.append(S("onedrive_bot", "hand", "the bot folder is inside OneDrive",
                     hand="after 16:00 ET: double-click tools\\bat\\MOVE_BOT.bat", admin=False))
    if r.get("reboot"):
        out.append(S("reboot", "hand", "Windows is waiting to restart (it may pick its own time)",
                     hand="restart the PC yourself on Saturday (Start > Power > Update and restart)", admin=False))
    out += defender_steps(r)
    out.append(clock_step(r))
    out.append(S("bios", "info", "after a power cut the PC switches itself back on (BIOS: a one-time check by hand)",
                 hand="once, on a Saturday: restart, press the BIOS key at the logo (Del / F2 / F10 / Esc, the screen says which), "
                      "find 'Restore on AC Power Loss' / 'AC Recovery' / 'After Power Failure' (Power or Advanced tab), set it to "
                      "'Power On' (or 'Last State'), Save and Exit (F10). Surface / laptops: plug in = starts; nothing to set",
                 admin=False))
    al = (r.get("reg") or {}).get(WINLOGON + "\\AutoAdminLogon")
    if str(al) == "1":
        out.append(S("signin", "ok", "Windows signs in by itself after a restart", admin=False))
    else:
        out.append(S("signin", "hand", "Windows does not sign in by itself after a restart (the bot starts only after sign-in)",
                     hand="once: Microsoft's free Autologon tool (docs/PC_ALWAYS_ON.md, 'Auto sign-in'); your password stays in "
                          "Windows, never in the repo", admin=False))
    gate(out, r)
    if not r.get("admin"):
        for s in out:
            if s["status"] in ("fix", "later") and s["admin"]:
                s["status"] = "hand"
                s["hand"] = "needs Administrator: double-click tools\\bat\\PC_SETUP.bat and click Yes"
    return out


def _covered(p: str, excl) -> bool:
    pp = os.path.normcase(os.path.normpath(p)).rstrip("\\/")
    for e in excl or []:
        ee = os.path.normcase(os.path.normpath(str(e))).rstrip("\\/")
        if ee and (pp == ee or pp.startswith(ee + "\\") or pp.startswith(ee + "/")):
            return True
    return False


def defender_steps(r: dict) -> list:
    d = r.get("defender")
    if not isinstance(d, dict) or d.get("rt") is None:
        return [S("defender", "info", "Microsoft Defender not readable (another antivirus, or no Administrator)",
                  hand="another antivirus: add the bot folder and Documents\\NinjaTrader 8 as its exclusions (never switch it off)",
                  admin=False)]
    if d.get("rt") is not True:
        return [S("defender", "info", "Defender real-time protection is off here (another antivirus?): nothing changed",
                  hand="never leave the PC without an antivirus; in yours, exclude only the bot folder and NinjaTrader 8", admin=False)]
    ex = d.get("ex") if isinstance(d.get("ex"), list) else [d.get("ex")] if d.get("ex") else []
    want = [p for p in (r.get("root") or ROOT, r.get("nt_folder")) if p]
    miss = [p for p in want if not _covered(p, ex)]
    lbl = f"Defender skips only the bot folder and NinjaTrader 8 ({len(want)} folder{'s' * (len(want) != 1)}); protection stays on"
    if not miss:
        return [S("defender", "ok", lbl)]
    cmds = [["powershell", "-NoProfile", "-NonInteractive", "-Command", f"Add-MpPreference -ExclusionPath {ps_quote(p)} -ErrorAction Stop"]
            for p in miss]
    return [S("defender", "fix", lbl, cmds, before={"defender": {p: "added" for p in miss}})]


def clock_step(r: dict) -> dict:
    w = r.get("w32") or {}
    drift = r.get("drift")
    src = str(w.get("source") or "")
    last = W.parse_sync_time(w.get("last")) if w.get("last") else None
    now = r.get("now") or time.time()
    bits = []
    if drift is not None and abs(drift) > 2.0:
        bits.append(f"{abs(drift):.1f} s off")
    if w.get("leap") == 3:
        bits.append("Windows says not synchronized")
    if last is not None and now - last > W.SYNC_OLD_S:
        bits.append(f"last sync {int((now - last) // 86400)} days ago")
    if re.search(r"cmos|free-running|local", src, re.I):
        return S("clock", "hand", "the clock has no internet time source (" + src[:30] + ")",
                 hand="right-click FIX_CLOCK.bat > Run as administrator, once (sets the time server)", admin=False)
    if bits:
        return S("clock", "fix", "clock synced now (" + ", ".join(bits) + ")",
                 [["net", "start", "w32time"], ["w32tm", "/resync", "/force"]])
    if not src and drift is None:
        return S("clock", "info", "clock sync not readable" + (" (needs Administrator)" if w.get("denied") else ""), admin=False)
    return S("clock", "ok", "clock in sync" + (f" ({abs(drift):.1f} s)" if drift is not None else ""))


def gate(out: list, r: dict) -> None:
    """THE FLAT RULE: network / clock / NinjaTrader changes wait ('later') while a position may be open, and the network / clock
    ones also in the bots' hours. Power / update / Defender settings never interrupt anything and go ahead."""
    flat = r.get("flat")
    tw = in_trading_window(r.get("now"))
    for s in out:
        if s["status"] != "fix" or s["key"] not in DISRUPTIVE:
            continue
        why = (f"a position may be open ({str(flat)[:80]})" if flat else
               "the bots' hours (weekdays 01:50-16:00 ET): it could blink the network / jump the clock"
               if (tw and s["key"] in OFF_HOURS_ONLY) else "")
        if why:
            s["status"] = "later"
            s["hand"] = f"refused now: {why}. Double-click PC_SETUP again after 16:00 ET when every account is flat"


# ------------------------------------------------------------------------------------------------ state (old values) + apply
def load_state(root: str = ROOT) -> dict:
    try:
        with open(os.path.join(root, STATE_REL), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_json(rel: str, obj: dict, root: str = ROOT) -> str:
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1)
    os.replace(tmp, p)
    return p


def remember(state: dict, before: dict) -> None:
    """The FIRST value seen wins: a second run never overwrites the original with our own value."""
    for grp, vals in (before or {}).items():
        g = state.setdefault(grp, {})
        for k, v in vals.items():
            g.setdefault(k, v)


def fix_nt_xml(cfg: str, run=_run, now=None) -> tuple:
    """(ok, text). NinjaTrader must be closed (checked again right before the write); a dated backup first; atomic replace."""
    if nt_running(run):
        return False, "NinjaTrader is open: its file is left alone"
    try:
        with open(cfg, "rb") as fh:
            raw = fh.read()
    except OSError as e:
        return False, f"cannot read config.xml ({e.__class__.__name__})"
    f = flip_autoconnect(raw)
    if not f["new"]:
        return False, f["why"] or "nothing to change"
    stamp = dt.datetime.fromtimestamp(now or time.time()).strftime("%Y%m%d-%H%M%S")
    bak = f"{cfg}.pcsetup-{stamp}.bak"
    shutil.copy2(cfg, bak)
    tmp = cfg + ".pcsetup.tmp"
    with open(tmp, "wb") as fh:
        fh.write(f["new"])
    os.replace(tmp, cfg)
    return True, bak


def apply(steps: list, r: dict, run=_run, root: str = ROOT, now=None) -> list:
    """Runs every 'fix' step; the old values are saved BEFORE the first change. -> the steps with 'result' (fixed / failed: why)."""
    state = load_state(root)
    for s in steps:
        if s["status"] == "fix":
            remember(state, s["before"])
    state["t"] = int(now or time.time())
    save_json(STATE_REL, state, root)
    for s in steps:
        if s["status"] != "fix":
            continue
        if s["kind"] == "nt_xml":
            ok, why = fix_nt_xml(r["nt_cfg"], run, now)
            if ok:
                state.setdefault("nt", {}).setdefault("backup", why)
                state["nt"]["cfg"] = r["nt_cfg"]
                save_json(STATE_REL, state, root)
                s["result"] = "fixed"
            else:
                s["result"] = "failed: " + why
                s["hand"] = "NinjaTrader > Connections > Configure > your MFFU connection > tick 'Connect on startup' > OK"
            continue
        bad = []
        for c in s["cmds"]:
            code, o = run(c)
            if code != 0:
                bad.append((o or "").strip().splitlines()[-1][:90] if (o or "").strip() else f"exit {code}")
        s["result"] = "fixed" if not bad else "failed: " + bad[0]
        if bad and s["key"] == "nic":
            s["hand"] = ("Device Manager > Network adapters > the adapter > Power Management: untick 'Allow the computer to turn off "
                         "this device to save power'")
    return steps


def undo(run=_run, root: str = ROOT, now=None) -> list:
    """Puts back every value apply() saved. -> lines."""
    st = load_state(root)
    lines = []
    sub = {k: (s, t) for k, s, t, _w in POWER}
    for k, v in (st.get("power") or {}).items():
        if v is None or k not in sub:
            continue
        c, _o = run(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", *sub[k], str(int(v))])
        lines.append(f"{k}: back to {v}" if c == 0 else f"{k}: could not put back")
    if st.get("power"):
        run(["powercfg", "/setactive", "SCHEME_CURRENT"])
    for full, v in (st.get("reg") or {}).items():
        key, name = full.rsplit("\\", 1)
        cmd = (["reg", "delete", key, "/v", name, "/f"] if v is None else
               ["reg", "add", key, "/v", name, "/t", "REG_DWORD", "/d", str(int(v)), "/f"])
        c, _o = run(cmd)
        lines.append(f"{name}: {'removed (was not set)' if v is None else f'back to {v}'}" if c == 0 else f"{name}: could not put back")
    for path, v in (st.get("defender") or {}).items():
        if v != "added":
            continue
        c, _o = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                     f"Remove-MpPreference -ExclusionPath {ps_quote(path)} -ErrorAction Stop"])
        lines.append("Defender: the exclusion PC_SETUP added is removed again" if c == 0 else "Defender: could not remove an exclusion")
    for n, v in (st.get("nic") or {}).items():
        c, _o = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                     f"Set-NetAdapterPowerManagement -Name {ps_quote(n)} -AllowComputerToTurnOffDevice {v} -ErrorAction Stop"])
        lines.append(f"{n}: power saving back to {v}" if c == 0 else f"{n}: could not put back")
    nt = st.get("nt") or {}
    if nt.get("backup") and nt.get("cfg"):
        if nt_running(run):
            lines.append("NinjaTrader's file: NinjaTrader is open, left alone (close it and run --undo again)")
            nt = None
        elif os.path.isfile(nt["backup"]):
            stamp = dt.datetime.fromtimestamp(now or time.time()).strftime("%Y%m%d-%H%M%S")
            shutil.copy2(nt["cfg"], f"{nt['cfg']}.pcsetup-undo-{stamp}.bak")
            shutil.copy2(nt["backup"], nt["cfg"])
            lines.append("NinjaTrader's config.xml: back to the copy from before PC_SETUP")
        else:
            lines.append("NinjaTrader's file: the backup is gone, left alone")
    if nt is not None:
        p = os.path.join(root, STATE_REL)
        if os.path.isfile(p):
            os.replace(p, p[:-5] + f".undone-{int(now or time.time())}.json")
    return lines or ["nothing to put back (PC_SETUP changed nothing on this PC)"]


# ------------------------------------------------------------------------------------------------ the checklist
TAG = {"ok": "[OK]  ", "fixed": "[DONE]", "failed": "[FIX] ", "later": "[LATER]", "hand": "[YOU] ", "info": "[..]  ", "fix": "[WILL]"}


def outcome(s: dict) -> str:
    res = s.get("result") or ""
    if res == "fixed":
        return "fixed"
    if res.startswith("failed"):
        return "failed"
    return s["status"]


def checklist(steps: list) -> str:
    lines = []
    for s in steps:
        o = outcome(s)
        lines.append(f"  {TAG.get(o, '[..]  '):<7} {s['label']}" + (f"  ({s['result'][8:]})" if o == "failed" else ""))
        if s.get("hand") and o in ("hand", "later", "failed", "info"):
            lines.append(f"          -> {s['hand']}")
    return "\n".join(lines)


def summary(steps: list) -> dict:
    by = {}
    for s in steps:
        by.setdefault(outcome(s), []).append(s["key"])
    return {k: by.get(k, []) for k in ("fixed", "ok", "fix", "later", "hand", "failed", "info")}


def phone_text(steps: list) -> tuple:
    sm = summary(steps)
    todo = sm["hand"] + sm["failed"] + sm["later"]
    title = "PC setup: " + ("all set" if not todo else f"{len(todo)} hand step{'s' * (len(todo) != 1)} left")
    body = []
    if sm["fixed"]:
        body.append("Fixed: " + ", ".join(sm["fixed"]))
    for s in steps:
        if outcome(s) in ("hand", "failed", "later") and s.get("hand"):
            body.append(f"- {s['key']}: {s['hand']}"[:220])
    if not body:
        body.append("Nothing needed changing.")
    return title, "\n".join(body)[:1500]


def push(steps: list, verdict: str = "") -> str:
    try:
        from engine import alert_bus as AB
        title, body = phone_text(steps)
        if verdict:
            body = (f"Verdict: {verdict}\n" + body)[:1500]
        res, why = AB.send_ntfy(title, body, silent=True, tags="computer")
        return "sent to your phone" if res else f"phone: not sent ({why})"
    except Exception as e:  # noqa: BLE001
        return f"phone: not sent ({e.__class__.__name__})"


_PATH_RX = re.compile(r"[A-Za-z]:\\[^\s,;)]*|/(?:home|Users)/[^\s,;)]*")


def scrub(text, env=None) -> str:
    """No paths, no user / computer name in anything the report sends."""
    e = os.environ if env is None else env
    t = _PATH_RX.sub("<path>", str(text or ""))
    for k in ("USERNAME", "COMPUTERNAME", "USERDOMAIN"):
        v = str(e.get(k) or "").strip()
        if len(v) >= 3:
            t = re.sub(re.escape(v), "<" + k.lower() + ">", t, flags=re.I)
    return t


def build_report(steps: list, r: dict, diag: dict | None, audit=None, now=None, env=None, check_only: bool = False) -> dict:
    """The cloud report (logs/pc_setup/report.json): every item with its change / purpose / verify / rollback / status, the
    read-only diagnostics, the audit's levels and one verdict line. Scrubbed: no paths, no user / computer name."""
    items = []
    for s in steps:
        items.append({k: scrub(v, env) if isinstance(v, str) else v for k, v in
                      {"key": s["key"], "out": outcome(s), "change": s["label"], "purpose": s.get("purpose", ""),
                       "verify": s.get("verify", ""), "rollback": s.get("rollback", ""), "hand": s.get("hand", ""),
                       "result": s.get("result", "")}.items()})
    sm = summary(steps)
    look = list((diag or {}).get("look") or [])
    todo = sm["hand"] + sm["failed"] + sm["later"]
    verdict = ("trading-proof" if not todo and not look else
               f"{len(todo)} step(s) for you" + (f", {len(look)} diagnostic note(s)" if look else ""))
    rep = {"v": 1, "t": int(now or time.time()), "check_only": check_only, "admin": bool(r.get("admin")),
           "flat": r.get("flat") is None, "trading_window": in_trading_window(r.get("now")), "verdict": verdict,
           "summary": sm, "items": items,
           "audit": {f["key"]: f["level"] for f in (audit or []) if isinstance(f, dict)},
           "diag": json.loads(scrub(json.dumps(diag, default=str), env)) if diag else None}
    return rep


def report_only(root: str = ROOT, run=None, env=None, now=None, diag_fn=None, audit=None) -> dict | None:
    """The daily refresh (tools/win_audit.maybe_run, off-hours, once a day): read + plan + diagnose + save the cloud report.
    CHANGES NOTHING, prints nothing, never raises."""
    try:
        run = run or _run
        r = read_pc(run, root, env=env, now=now)
        steps = plan(r)
        diag = None
        try:
            from tools import pc_diag
            diag = (diag_fn or pc_diag.collect)(run=run, root=root, nt_folder=r.get("nt_folder"), env=env, now=now)
        except Exception:  # noqa: BLE001
            diag = None
        rep = build_report(steps, r, diag, audit, now, env, True)
        save_json(REPORT_REL, rep, root)
        return rep
    except Exception:  # noqa: BLE001
        return None


def explain(steps: list) -> str:
    out = []
    for s in steps:
        out.append(f"  {s['key']}: {s['label']}")
        for k in ("purpose", "verify", "rollback"):
            if s.get(k):
                out.append(f"      {k:<8} {s[k]}")
    return "\n".join(out)


def main(argv=None, run=None, root: str = ROOT, windows=None, admin=None, now=None, env=None, diag_fn=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    win = (os.name == "nt") if windows is None else bool(windows)
    run = run or _run
    print("PC SETUP: makes this PC trading-proof (never arms, never trades, never deletes NinjaTrader files)\n")
    if not win:
        print("  Windows only: nothing to do on this computer.")
        return 0
    if "--undo" in a:
        for ln in undo(run, root, now):
            print("  " + ln)
        return 0
    r = read_pc(run, root, env=env, admin=admin, now=now)
    steps = plan(r)
    check_only = "--check" in a or "--report" in a
    if r.get("flat"):
        print(f"  [STOP] A position may be open ({str(r['flat'])[:80]}): network / clock / NinjaTrader changes are REFUSED.\n"
              "         Power, update and Defender settings still go ahead (they never interrupt anything).\n")
    if not check_only:
        apply(steps, r, run, root, now)
    print(checklist(steps))
    if "--explain" in a:
        print("\n" + explain(steps))
    f = None
    try:
        f = W.audit(root, run=run, env=env)
        W.save(f, root, now)
        look = [x["key"] for x in f if x["level"] in ("warn", "bad")]
        print("\n  Read-only audit after: " + (", ".join(look) + " still need a look" if look else "everything looks right")
              + " (the next PC report carries this to the cloud)")
    except Exception as e:  # noqa: BLE001
        print(f"\n  Read-only audit after: failed softly ({e.__class__.__name__})")
    diag = None
    try:
        from tools import pc_diag
        diag = (diag_fn or pc_diag.collect)(run=run, root=root, nt_folder=r.get("nt_folder"), env=env, now=now)
        for ln in (diag or {}).get("look") or []:
            print("  [NOTE] " + ln)
    except Exception as e:  # noqa: BLE001
        print(f"  diagnostics: failed softly ({e.__class__.__name__})")
    rep = build_report(steps, r, diag, f, now, env, check_only)
    rec = {"t": rep["t"], "check_only": check_only, "admin": r.get("admin"), "summary": rep["summary"], "verdict": rep["verdict"],
           "steps": [{"key": s["key"], "out": outcome(s), "label": s["label"], "hand": s.get("hand", "")} for s in steps]}
    try:
        save_json(LAST_REL, rec, root)
        save_json(REPORT_REL, rep, root)
    except OSError:
        pass
    if "--json" in a:
        print(json.dumps(rep, indent=1))
    if "--no-push" not in a and "--report" not in a:
        print("  " + push(steps, rep["verdict"]))
    sm = rep["summary"]
    left = sm["hand"] + sm["failed"] + sm["later"]
    print(f"\n  Verdict: {rep['verdict']}. "
          + (f"Your steps left: {len(left)} (the [YOU] / [LATER] / [FIX] lines above)." if left else "Nothing left for you.")
          + "\n  Undo everything: tools\\bat\\UNDO_PC_SETUP.bat")
    return 0


if __name__ == "__main__":
    sys.exit(main())
