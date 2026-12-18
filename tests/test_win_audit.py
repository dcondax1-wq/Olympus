"""WINDOWS AUDIT (tools/win_audit.py, night-argus 2026-12-10; docs/ARGUS.md). The parsers on fixed Windows text, the checks with a
fake command runner, the daily run's clock, the saved file ARGUS reads, and a static check that it only READS. Never runs a real
Windows command, never the network.

  a. powercfg / reg / w32tm / PowerShell text -> values
  b. each check: ok and needs-a-look cases (sleep, update hours + pending restart, adapter power saving / Wi-Fi only, time, OneDrive)
  c. audit() + save() -> logs/argus/win_audit.json -> engine/argus.audit_line ("sleep,nic"): the status post's short line
  d. maybe_run: Windows only, never 01:50-16:00 ET on a weekday, once a day, LE_WIN_AUDIT=0 off
  e. static: no command that changes a setting; tools/bat/WINDOWS_AUDIT.bat (ASCII, CRLF, menu M -> 46); pc_report runs it after ARGUS

  python -X utf8 -m tests.test_win_audit
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import win_audit as W  # noqa: E402
from engine import argus as A  # noqa: E402

ET = ZoneInfo("America/New_York")
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:400]}"), flush=True)


def ts(y, mo, d, h, mi):
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


PCFG = """Power Scheme GUID: 381b4222-f694-41f0-9685-ff5bb260df2e  (Balanced)
  Subgroup GUID: 238c9fa8-0aad-41ed-83f4-97be242c8f20  (Sleep)
    GUID Alias: SUB_SLEEP
    Power Setting GUID: 29f6c1db-86da-48c5-9fdb-f2b67b1f44da  (Sleep after)
      GUID Alias: STANDBYIDLE
      Minimum Possible Setting: 0x00000000
      Maximum Possible Setting: 0xffffffff
      Possible Settings increment: 0x00000001
      Possible Settings units: Seconds
    Current AC Power Setting Index: {ac}
    Current DC Power Setting Index: 0x00000384
"""
REG_UX = """
HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\WindowsUpdate\\UX\\Settings
    ActiveHoursEnd    REG_DWORD    {end}
    ActiveHoursStart    REG_DWORD    {start}
    SmartActiveHoursState    REG_DWORD    0x0
"""
W32 = """Leap Indicator: {leap}(no warning)
Stratum: 4 (secondary reference - syncd by (S)NTP)
Precision: -23 (119.209ns per tick)
Last Successful Sync Time: {last}
Source: {src}
Poll Interval: 10 (1024s)
"""


def fake(table: dict):
    """A runner: the first key found in the joined command -> (code, text); anything else = (1, "")."""
    def run(cmd, timeout=25):
        j = " ".join(cmd)
        for k, v in table.items():
            if k in j:
                return v
        return 1, ""
    return run


# ------------------------------------------------------------------------------------------------ a. parsers
def t_parsers():
    check("a. powercfg: the AC index (the second-to-last hex), 0x708 = 1800 s", W.powercfg_ac(PCFG.format(ac="0x00000708")) == 1800)
    check("a. powercfg: nothing readable = None", W.powercfg_ac("Access is denied.") is None)
    t = REG_UX.format(end="0x13", start="0x1")
    check("a. reg query: DWORD hex -> int (start 1, end 19); a missing name = None", W.reg_data(t, "ActiveHoursStart") == 1
          and W.reg_data(t, "ActiveHoursEnd") == 19 and W.reg_data(t, "Nope") is None)
    st = W.w32tm_status(W32.format(leap=0, last="12/9/2026 8:01:02 PM", src="time.windows.com,0x9"))
    check("a. w32tm: source, last sync, leap", st["source"] == "time.windows.com,0x9" and st["last"] == "12/9/2026 8:01:02 PM"
          and st["leap"] == 0 and not st["denied"], st)
    check("a. w32tm: access denied is seen", W.w32tm_status("The following error occurred: Access is denied. (0x80070005)")["denied"])
    check("a. the sync time parses (US format)", W.parse_sync_time("12/9/2026 8:01:02 PM") is not None
          and W.parse_sync_time("junk") is None)
    rows = W.nic_rows('{"n":"Ethernet","d":"Intel(R) Ethernet","m":"802.3","off":"Disabled"}')
    check("a. PowerShell JSON: one adapter (an object) or a list", len(rows) == 1 and len(W.nic_rows('[{"n":"a"},{"n":"b"}]')) == 2
          and W.nic_rows("not json") == [], rows)
    day = dt.datetime(2026, 12, 10, 12, 0, tzinfo=ET)
    check("a. active hours 8-17 do NOT cover the bots' 01:50-16:00 ET", W.covers(8, 17, day, ET) is False)
    check("a. active hours 1-19 cover them; a midnight wrap (23-17) too", W.covers(1, 19, day, ET) and W.covers(23, 17, day, ET))
    ct = ZoneInfo("America/Chicago")
    check("a. a PC on Chicago time: 0-18 covers (00:50-15:00 CT), 1-19 does not", W.covers(0, 18, day, ct) and not W.covers(1, 19, day, ct))
    check("a. unknown hours = None", W.covers(None, 17, day, ET) is None)


# ------------------------------------------------------------------------------------------------ b. checks
def t_checks():
    ok = W.check_sleep(fake({"STANDBYIDLE": (0, PCFG.format(ac="0x00000000")), "HIBERNATEIDLE": (0, PCFG.format(ac="0x00000000"))}))
    check("b. sleep: never on AC = ok", ok["level"] == "ok", ok)
    bad = W.check_sleep(fake({"STANDBYIDLE": (0, PCFG.format(ac="0x00000708")), "HIBERNATEIDLE": (0, PCFG.format(ac="0x00000000"))}))
    check("b. sleep after 30 min on AC = needs a look, with the fix", bad["level"] == "warn" and "30 min" in bad["text"] and "Never" in bad["fix"], bad)
    check("b. sleep unreadable = unknown", W.check_sleep(fake({}))["level"] == "unknown")
    day = dt.datetime(2026, 12, 10, 12, 0, tzinfo=ET)
    u = W.check_update(fake({"UX\\Settings": (0, REG_UX.format(end="0x13", start="0x1")),
                             "NoAutoReboot": (0, "    NoAutoRebootWithLoggedOnUsers    REG_DWORD    0x1\n")}), now=day, tz=ET)
    check("b. update: hours 1-19 + no forced restart + nothing pending = ok", u["level"] == "ok" and "no forced restart" in u["text"], u)
    u = W.check_update(fake({"UX\\Settings": (0, REG_UX.format(end="0x11", start="0x8")), "RebootRequired": (0, "HKEY...\\RebootRequired\n")}),
                       now=day, tz=ET)
    check("b. update: hours 8-17 + a restart waiting = needs a look (both said), with the fix",
          u["level"] == "warn" and "do not cover" in u["text"] and "WAITING TO RESTART" in u["text"] and "Active hours" in u["fix"], u)
    u = W.check_update(fake({"UX\\Settings": (0, REG_UX.format(end="0x13", start="0x1"))}), now=day, tz=ET)
    check("b. update: hours 1-19, nothing pending, but NO no-forced-restart policy = needs a look (12-16/12-17: Windows restarted "
          "the PC itself ~20:00 ET), fix = PC_SETUP only", u["level"] == "warn" and "not set" in u["text"] and "PC_SETUP" in u["fix"]
          and "Active hours" not in u["fix"], u)
    WL = "    AutoAdminLogon    REG_SZ    {v}\n"
    s1 = W.check_signin(fake({"AutoAdminLogon": (0, WL.format(v="1"))}))
    check("b. sign-in: AutoAdminLogon 1 = ok (the PC comes back by itself)", s1["key"] == "signin" and s1["level"] == "ok", s1)
    s0 = W.check_signin(fake({"AutoAdminLogon": (0, WL.format(v="0"))}))
    check("b. sign-in: AutoAdminLogon 0 = needs a look, the fix names the Autologon tool", s0["level"] == "warn"
          and "sign-in screen" in s0["text"] and "Autologon" in s0["fix"], s0)
    sm = W.check_signin(fake({"AutoAdminLogon": (1, "ERROR: The system was unable to find the specified registry key or value.\n")}))
    check("b. sign-in: the value never set (reg says ERROR, exits 1) = off = needs a look", sm["level"] == "warn", sm)
    su = W.check_signin(lambda cmd, timeout=25: (1, "[WinError 2] The system cannot find the file specified"))
    check("b. sign-in: reg failed to run / timed out = unknown (never a false alarm)", su["level"] == "unknown", su)
    nic = lambda js: W.check_nic(fake({"powershell": (0, js)}))   # noqa: E731
    n = nic('[{"n":"Ethernet","d":"Intel Ethernet","m":"802.3","off":"Disabled"}]')
    check("b. network: a cable adapter, power saving off = ok", n["level"] == "ok", n)
    n = nic('[{"n":"Ethernet","d":"Intel Ethernet","m":"802.3","off":"Enabled"}]')
    check("b. network: 'Allow the computer to turn off this device' on = needs a look, the Device Manager fix", n["level"] == "warn"
          and "Ethernet" in n["text"] and "Power Management" in n["fix"], n)
    n = nic('{"n":"Wi-Fi","d":"Intel Wi-Fi 6 AX201","m":"Native 802.11","off":"Disabled"}')
    check("b. network: Wi-Fi only = needs a look", n["level"] == "warn" and "Wi-Fi only" in n["text"], n)
    n = nic('[{"n":"Ethernet","d":"Realtek","m":"802.3","off":""}]')
    check("b. network: the power setting not readable = unknown (never a false ok)", n["level"] == "unknown", n)
    check("b. network: PowerShell failed = unknown", nic("")["level"] == "unknown")

    tmp = tempfile.mkdtemp(prefix="winaudit_b_")
    try:
        now = 1765400000
        os.makedirs(os.path.join(tmp, "logs"))
        with open(os.path.join(tmp, "logs", "pc_health.json"), "w", encoding="utf-8") as fh:
            json.dump({"t": now - 60, "lines": [{"key": "clock", "value": 0.4}]}, fh)
        last = dt.datetime.fromtimestamp(now - 3600).strftime("%m/%d/%Y %I:%M:%S %p")
        tm = W.check_time(tmp, fake({"w32tm": (0, W32.format(leap=0, last=last, src="time.windows.com,0x9"))}), now)
        check("b. time: 0.4 s off, synced an hour ago = ok", tm["level"] == "ok" and "0.4 s" in tm["text"], tm)
        with open(os.path.join(tmp, "logs", "pc_health.json"), "w", encoding="utf-8") as fh:
            json.dump({"t": now - 60, "lines": [{"key": "clock", "value": 3.5}]}, fh)
        tm = W.check_time(tmp, fake({"w32tm": (0, W32.format(leap=0, last=last, src="time.windows.com,0x9"))}), now)
        check("b. time: 3.5 s off = fix (FIX_CLOCK.bat)", tm["level"] == "bad" and "FIX_CLOCK" in tm["fix"], tm)
        os.remove(os.path.join(tmp, "logs", "pc_health.json"))
        old = dt.datetime.fromtimestamp(now - 10 * 86400).strftime("%m/%d/%Y %I:%M:%S %p")
        tm = W.check_time(tmp, fake({"w32tm": (0, W32.format(leap=3, last=old, src="Local CMOS Clock"))}), now)
        check("b. time: the CMOS clock, 10 days without a sync = needs a look", tm["level"] == "warn" and "10 days" in tm["text"]
              and "no internet time source" in tm["text"], tm)
        tm = W.check_time(tmp, fake({"w32tm": (1, "Access is denied. (0x80070005)")}), now)
        check("b. time: nothing readable = unknown (says w32tm needs Administrator)", tm["level"] == "unknown" and "Administrator" in tm["text"], tm)

        od = os.path.join(tmp, "OneDrive")
        bot = os.path.join(od, "Documents", "bot")
        os.makedirs(os.path.join(bot, "data"))
        nt = os.path.join(tmp, "Docs", "NinjaTrader 8")
        os.makedirs(nt)
        o = W.check_onedrive(bot, nt, env={"OneDrive": od})
        check("b. OneDrive: the bot folder + its data inside OneDrive = needs a look, names the fix", o["level"] == "warn"
              and "the bot folder" in o["text"] and "NinjaTrader 8" not in o["text"] and "NT_OFF_ONEDRIVE" in o["fix"], o)
        o = W.check_onedrive(os.path.join(tmp, "Docs"), nt, env={"OneDrive": od})
        check("b. OneDrive: everything outside it = fine", o["level"] in ("ok", "unknown") and "outside" in o["text"], o)
        d = W.check_disk(tmp, nt)
        check("b. disk: free GB of the bot's drive (one line per drive)", d["key"] == "disk" and d["level"] in ("ok", "warn", "bad")
              and "GB free" in d["text"] and d["text"].count("GB free") == 1, d)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ c. audit -> file -> ARGUS line
def t_audit_file():
    tmp = tempfile.mkdtemp(prefix="winaudit_c_")
    try:
        run = fake({"STANDBYIDLE": (0, PCFG.format(ac="0x00000708")), "HIBERNATEIDLE": (0, PCFG.format(ac="0x00000000")),
                    "UX\\Settings": (0, REG_UX.format(end="0x13", start="0x1")),
                    "powershell": (0, '[{"n":"Ethernet","d":"Intel","m":"802.3","off":"Enabled"}]'),
                    "w32tm": (1, "Access is denied.")})
        f = W.audit(tmp, run=run, env={}, nt_folder=None)
        keys = [x["key"] for x in f]
        check("c. audit(): the nine checks, in order", keys == ["sleep", "update", "nic", "disk", "time", "onedrive", "usb", "ntauto", "signin"], keys)
        now = 1765400000
        p = W.save(f, tmp, now)
        j = json.load(open(p, encoding="utf-8"))
        check("c. saved at logs/argus/win_audit.json (the file ARGUS reads) with its time", p.endswith(os.path.join("logs", "argus", "win_audit.json"))
              and j["t"] == now and len(j["findings"]) == 9, p)
        line = A.audit_line(tmp, now + 60)
        check("c. engine/argus.audit_line: the keys that need a look -> the status post's 'w'", line and {"sleep", "nic"} <= set(line.split(","))
              and "time" not in line, line)
        txt = W.text(f)
        check("c. the printout: one line per check, the fix under each one that needs a look", "[LOOK] sleep" in txt and "-> " in txt, txt)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ d. the daily run
def t_maybe_run():
    tmp = tempfile.mkdtemp(prefix="winaudit_d_")
    try:
        run = fake({})
        kw = dict(env={}, run=run, windows=True)
        check("d. a weekday 10:00 ET (bot hours) = not now", W.maybe_run(tmp, now=ts(2026, 12, 10, 10, 0), **kw) is None)
        check("d. a weekday 03:00 ET (LIT's session) = not now", W.maybe_run(tmp, now=ts(2026, 12, 10, 3, 0), **kw) is None)
        r = W.maybe_run(tmp, now=ts(2026, 12, 10, 18, 30), **kw)
        check("d. a weekday 18:30 ET = runs, saves the file", r and os.path.isfile(os.path.join(tmp, W.OUT_REL)), r)
        check("d. ... not again within the day", W.maybe_run(tmp, now=ts(2026, 12, 10, 22, 0), **kw) is None)
        check("d. ... the next evening again", W.maybe_run(tmp, now=ts(2026, 12, 11, 18, 30), **kw) is not None)
        check("d. Sunday noon = runs (no bot hours)", W.maybe_run(tmp, now=ts(2026, 12, 13, 12, 0), **kw) is not None)
        check("d. LE_WIN_AUDIT=0 = off; not Windows = off", W.maybe_run(tmp, now=ts(2026, 12, 14, 18, 30), env={"LE_WIN_AUDIT": "0"}, run=run,
                                                                       windows=True) is None
              and W.maybe_run(tmp, now=ts(2026, 12, 14, 18, 30), env={}, run=run, windows=False) is None)
        said = []
        W.maybe_run(tmp, now=ts(2026, 12, 14, 19, 0), say=said.append, **kw)
        check("d. the run log line says what needs a look (or nothing)", said and "Windows audit (read only)" in said[0], said)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ e. static
def t_static():
    src = open(os.path.join(ROOT, "tools", "win_audit.py"), encoding="utf-8").read()
    code = "\n".join(ln.split("#", 1)[0] for ln in src.splitlines() if not ln.lstrip().startswith("#"))
    calls = [ln for ln in code.splitlines() if "run([" in ln]
    joined = " ".join(calls).lower()
    bad = [w for w in ("/change", "/setacvalueindex", "/setactive", "reg\", \"add", "reg\", \"delete", "set-net", "disable-", "enable-",
                       "sc\", \"config", "/resync", "/config", "schtasks", "taskkill", "remove-") if w in joined]
    import re
    verbs = sorted(set(re.findall(r"\b(Set|Disable|Enable|Remove|New|Stop|Restart|Start|Rename|Reset|Clear)-[A-Z][A-Za-z]+", code)))
    check("e. every command it runs only READS (powercfg /q, reg query, PowerShell Get-* only, w32tm /query)", not bad and calls and not verbs
          and all(('"/q"' in c or '"query"' in c or '"/query"' in c or '"powershell"' in c) for c in calls), (bad, verbs, calls))
    check("e. the sign-in check reads ONLY the AutoAdminLogon flag (never the user name or a password)",
          "DefaultPassword" not in code and "DefaultUserName" not in code and code.count("AutoAdminLogon") >= 1)
    check("e. the only file it writes is logs/argus/win_audit.json", src.count("open(") == 2 and "OUT_REL" in src and "os.replace" in src)
    bat = open(os.path.join(ROOT, "tools", "bat", "WINDOWS_AUDIT.bat"), "rb").read()
    check("e. tools/bat/WINDOWS_AUDIT.bat: ASCII, CRLF, runs tools\\win_audit.py, pauses", bat.decode("ascii")
          and b"\n" not in bat.replace(b"\r\n", b"") and b"tools\\win_audit.py" in bat and b"pause" in bat)
    from engine import trade_home as th
    m46 = [m for m in th.MORE_TOOLS if m[0] == "46"]
    check("e. TRADE HOME M -> 46 = the Windows audit", len(m46) == 1 and m46[0][2] == "tools/bat/WINDOWS_AUDIT.bat", m46)
    rep = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    i_rec, i_wa = rep.find("_ag.maybe_recover("), rep.find("_wa.maybe_run(")
    check("e. pc_report's full run (never the keeper's tick) runs the daily audit after the ARGUS check", 0 < i_rec < i_wa
          and rep.count("_wa.maybe_run(") == 1)


def main() -> int:
    for fn in (t_parsers, t_checks, t_audit_file, t_maybe_run, t_static):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{fn.__name__} raised {e.__class__.__name__}: {e}", False)
    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    for f in FAIL:
        print("FAILED:", f)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
