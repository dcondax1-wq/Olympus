"""PC SETUP (tools/pc_setup.py + tools/bat/PC_SETUP.bat, night-pcsetup 2026-12-15). Linux, a fake Windows (FakePC answers
powercfg / reg / PowerShell / tasklist like a real PC and remembers what was set), never a real Windows command, never the network.

  a. pure: the bots' hours, active hours in this PC's clock (NY / Chicago / LA / India), the NinjaTrader config.xml edit
  b. plan: a bad PC -> fixes; trading hours / not flat -> the network change waits; Wi-Fi only, NinjaTrader open, no admin -> hand
  c. apply on the fake PC -> every fix lands, a 2nd run changes NOTHING; old values saved first-wins; NinjaTrader backup first
  d. --undo puts every value back (NinjaTrader's file from its backup)
  e. the checklist and the phone text; main() end to end (no push) -> logs/pc_setup/last.json + the audit file with usb / ntauto
  f. static: the .bat (ASCII, CRLF, self-elevates, runs tools\\pc_setup.py), menu M -> 47, the script never arms / trades / deletes
  g. the flat rule (network / clock / NinjaTrader refused while a position may be open), Defender exclusions, the clock resync
  h. the cloud report (purpose / verify / rollback per item, scrubbed) + tools/pc_diag.py on fixed JSON + the PC data pack
  i. UNDO_PC_SETUP.bat + menu M -> 48

  python -X utf8 -m tests.test_pc_setup
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import pc_setup as P  # noqa: E402
from tools import win_audit as W  # noqa: E402

NY = ZoneInfo("America/New_York")
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:500]}"), flush=True)


def ts(y, mo, d, h, mi):
    return dt.datetime(y, mo, d, h, mi, tzinfo=NY).timestamp()


SAT_NOON = ts(2026, 12, 19, 12, 0)      # Saturday: outside the bots' hours
TUE_10 = ts(2026, 12, 15, 10, 0)        # Tuesday 10:00 ET: the bots' hours
TUE_17 = ts(2026, 12, 15, 17, 0)

NT_XML = """﻿<?xml version="1.0" encoding="utf-8"?>
<NinjaTrader>
  <Connections>
    <Connection>
      <Name>MFFU</Name>
      <Provider>Rithmic</Provider>
      <ConnectOnStartup>false</ConnectOnStartup>
    </Connection>
    <Connection>
      <Name>Simulation</Name>
      <ConnectOnStartup>false</ConnectOnStartup>
    </Connection>
    <Connection>
      <Name>Playback Connection</Name>
      <ConnectOnStartup>False</ConnectOnStartup>
    </Connection>
  </Connections>
  <Other attr="x">keep me  exactly</Other>
</NinjaTrader>
"""


W32_OK = ("Leap Indicator: 0(no warning)\nStratum: 4\nLast Successful Sync Time: " + dt.datetime.now().strftime("%m/%d/%Y %I:%M:%S %p")
          + "\nSource: time.windows.com,0x9\n")
W32_OLD = "Leap Indicator: 0(no warning)\nLast Successful Sync Time: 1/2/2026 8:01:02 PM\nSource: time.windows.com,0x9\n"
W32_CMOS = "Leap Indicator: 3(not synchronized)\nSource: Local CMOS Clock\n"


class FakePC:
    """A Windows PC in a dict: powercfg AC values, registry values, adapters, NinjaTrader open or not. Logs every command."""

    def __init__(self, power=None, reg=None, nics=None, nt_open=False, reboot=False, defender=None, w32=None, diag=None):
        self.defender = defender            # {"rt": bool, "ex": [paths]} or None (not readable)
        self.w32 = w32 if w32 is not None else W32_OK
        self.diag = diag
        self.resynced = False
        self.power = dict(power or {})
        self.reg = dict(reg or {})
        self.nics = [dict(n) for n in (nics or [])]
        self.nt_open = nt_open
        self.reboot = reboot
        self.log = []

    def __call__(self, cmd, timeout=40):
        self.log.append(list(cmd))
        c = list(cmd)
        if c[:2] == ["powercfg", "/q"]:
            k = (c[3], c[4])
            if k not in self.power:
                return 1, "Invalid Parameters"
            return 0, f"    Current AC Power Setting Index: 0x{self.power[k]:08x}\n    Current DC Power Setting Index: 0x00000384\n"
        if c[:2] == ["powercfg", "/setacvalueindex"]:
            self.power[(c[3], c[4])] = int(c[5])
            return 0, ""
        if c[:2] == ["powercfg", "/setactive"]:
            return 0, ""
        if c[:2] == ["reg", "query"]:
            if c[2] == P.REBOOT_KEY:
                return (0, "") if self.reboot else (1, "ERROR: not found")
            if len(c) > 4 and c[3] == "/v":
                v = self.reg.get((c[2], c[4]))
                if v is None:
                    return 1, "ERROR: The system was unable to find the specified registry key or value."
                return 0, f"\n{c[2]}\n    {c[4]}    REG_DWORD    0x{int(v):x}\n"
            rows = [f"    {n}    REG_DWORD    0x{int(v):x}" for (k, n), v in self.reg.items() if k == c[2]]
            return (0, "\n".join([c[2]] + rows)) if rows else (1, "ERROR")
        if c[:2] == ["reg", "add"]:
            self.reg[(c[2], c[4])] = int(c[8])
            return 0, "The operation completed successfully."
        if c[:2] == ["reg", "delete"]:
            self.reg.pop((c[2], c[4]), None)
            return 0, ""
        if c[0] == "w32tm":
            if c[1] == "/resync":
                self.resynced = True
                self.w32 = W32_OK
                return 0, "The command completed successfully."
            return 0, self.w32
        if c[:2] == ["net", "start"]:
            return 0, ""
        if c[0] == "tasklist":
            return 0, ("NinjaTrader.exe   1234 Console  1  400,000 K" if self.nt_open else "INFO: No tasks are running")
        if c[0] == "powershell":
            j = " ".join(c)
            m = re.search(r"Set-NetAdapterPowerManagement -Name '((?:[^']|'')*)' -AllowComputerToTurnOffDevice (\w+)", j)
            if m:
                for n in self.nics:
                    if n["n"] == m.group(1).replace("''", "'"):
                        n["off"] = m.group(2)
                        return 0, ""
                return 1, "No MSFT_NetAdapterPowerManagementSettingData objects found"
            if "Get-WinEvent" in j:
                return (0, json.dumps(self.diag)) if self.diag is not None else (1, "")
            m = re.search(r"(Add|Remove)-MpPreference -ExclusionPath '((?:[^']|'')*)'", j)
            if m and self.defender is not None:
                p = m.group(2).replace("''", "'")
                if m.group(1) == "Add" and p not in self.defender["ex"]:
                    self.defender["ex"].append(p)
                elif m.group(1) == "Remove" and p in self.defender["ex"]:
                    self.defender["ex"].remove(p)
                return 0, ""
            if "Get-MpComputerStatus" in j:
                return (0, json.dumps(self.defender)) if self.defender is not None else (0, "")
            if "Get-NetAdapter" in j:
                rows = [n for n in self.nics if ("Where-Object Status" not in j or n.get("s") == "Up")]
                return 0, json.dumps(rows)
            return 0, ""
        return 1, ""


def bad_pc(**kw):
    power = {(sub, st): 1800 for _k, sub, st, _w in P.POWER}
    power[(W.USB_SUB, W.USB_SET)] = 1
    nics = [{"n": "Ethernet", "d": "Intel(R) Ethernet", "m": "802.3", "s": "Up", "off": "Enabled"},
            {"n": "Wi-Fi", "d": "Intel Wireless-AC", "m": "Native 802.11", "s": "Disconnected", "off": "Enabled"}]
    return FakePC(power=power, reg={}, nics=nics, **kw)


def write_nt(tmp, text=NT_XML):
    nt = os.path.join(tmp, "NinjaTrader 8")
    os.makedirs(nt, exist_ok=True)
    with open(os.path.join(nt, "config.xml"), "wb") as fh:
        fh.write(text.encode("utf-8"))
    return nt


def statuses(steps):
    return {s["key"]: s["status"] for s in steps}


# ------------------------------------------------------------------------------------------------ a. pure
def t_pure():
    check("a. Tuesday 10:00 ET = the bots' hours", P.in_trading_window(TUE_10))
    check("a. Tuesday 17:00 ET / Saturday = not", not P.in_trading_window(TUE_17) and not P.in_trading_window(SAT_NOON))
    check("a. Tuesday 01:49 ET = not yet; 01:50 = yes", not P.in_trading_window(ts(2026, 12, 15, 1, 49))
          and P.in_trading_window(ts(2026, 12, 15, 1, 50)))
    for zone, want in (("America/New_York", (1, 19)), ("America/Chicago", (0, 18)), ("America/Los_Angeles", (22, 16)),
                       ("Asia/Kolkata", None)):
        tz = ZoneInfo(zone)
        a, b = P.active_hours_local(tz, TUE_10)
        span = (b - a) % 24
        cov = W.covers(a, b, dt.datetime.fromtimestamp(TUE_10, NY), tz)
        check(f"a. active hours in {zone}: {a}-{b}, at most 18 h, cover 01:50-16:00 ET",
              (want is None or (a, b) == want) and 0 < span <= 18 and cov, (a, b, span, cov))
    a, b = P.active_hours_local(NY, ts(2026, 7, 14, 10, 0))
    check("a. summer time: still 1-19 in New York", (a, b) == (1, 19), (a, b))

    raw = NT_XML.encode("utf-8")
    f = P.flip_autoconnect(raw)
    new = (f["new"] or b"").decode("utf-8")
    check("a. config.xml: the real connection (MFFU) switched on", f["flipped"] == ["MFFU"] and new.count("<ConnectOnStartup>true<") == 1, f)
    check("a. config.xml: Simulation and Playback left alone", {n for n, _w in f["skipped"]} == {"Simulation", "Playback Connection"}
          and "<ConnectOnStartup>False</ConnectOnStartup>" in new, f["skipped"])
    check("a. config.xml: every other byte the same (BOM kept, only 'false' -> 'true')", new.startswith("﻿")
          and new.replace("<Name>MFFU</Name>\n      <Provider>Rithmic</Provider>\n      <ConnectOnStartup>true",
                          "<Name>MFFU</Name>\n      <Provider>Rithmic</Provider>\n      <ConnectOnStartup>false") == NT_XML, new[:200])
    f2 = P.flip_autoconnect(f["new"])
    check("a. config.xml: a 2nd pass changes nothing (already on)", f2["new"] is None and f2["on"] == ["MFFU"] and f2["why"] == "already on", f2)
    f3 = P.flip_autoconnect(b"<NinjaTrader><Connections><Connection><Name>MFFU</Name>")
    check("a. broken XML: never edited", f3["new"] is None and "not valid XML" in f3["why"], f3)
    f4 = P.flip_autoconnect(b"<NinjaTrader><Options><Theme>Dark</Theme></Options></NinjaTrader>")
    check("a. no 'Connect on startup' in the file: nothing edited (hand step)", f4["new"] is None and "no 'Connect on startup'" in f4["why"], f4)
    f5 = P.flip_autoconnect(b"<N><!-- <ConnectOnStartup>false</ConnectOnStartup> --><C><Name>MFFU</Name>"
                            b"<ConnectOnStartup>false</ConnectOnStartup></C></N>")
    check("a. the setting inside a comment: text and XML disagree -> not edited", f5["new"] is None and "comments" in f5["why"], f5)
    f6 = P.flip_autoconnect(b"<N><C><ConnectOnStartup>false</ConnectOnStartup></C></N>")
    check("a. no connection name next to it: not edited", f6["new"] is None and f6["skipped"] and f6["skipped"][0][0] == "?", f6)
    f7 = P.flip_autoconnect(b'<N xmlns="urn:nt"><C Name="Tradovate MFFU"><IsConnectOnStartup>false</IsConnectOnStartup></C></N>')
    check("a. a namespace + the name as an attribute: switched on", f7["flipped"] == ["Tradovate MFFU"] and b">true<" in f7["new"], f7)
    check("a. PowerShell quoting doubles a single quote", P.ps_quote("Bob's NIC") == "'Bob''s NIC'")


# ------------------------------------------------------------------------------------------------ b. plan
def t_plan():
    tmp = tempfile.mkdtemp(prefix="pcsetup_b_")
    try:
        nt = write_nt(tmp)
        pc = bad_pc()
        r = P.read_pc(pc, tmp, nt_folder=nt, env={}, now=SAT_NOON, admin=True, flat=None)
        st = statuses(P.plan(r, NY))
        check("b. a bad PC, Saturday, admin, flat: every power setting + update + adapter + NinjaTrader = fix",
              all(st[k] == "fix" for k in ("sleep", "hibernate", "disk_sleep", "usb", "wifi_power", "update", "nic", "ntauto")), st)
        check("b. cable connected: no Wi-Fi hand step; no auto sign-in -> hand step", st.get("wired") == "ok" and st["signin"] == "hand", st)
        r2 = dict(r, now=TUE_10)
        s2 = statuses(P.plan(r2, NY))
        check("b. Tuesday 10:00 ET: the adapter change waits (later), the rest still fixes", s2["nic"] == "later" and s2["sleep"] == "fix", s2)
        r3 = dict(r, flat="ninjatrader_state.json: MNQ long 1")
        s3 = P.plan(r3, NY)
        nic = [s for s in s3 if s["key"] == "nic"][0]
        check("b. a trade may be open: the adapter change waits and says why", nic["status"] == "later" and "MNQ long" in nic["hand"], nic)
        r4 = dict(r, nics=[{"n": "Wi-Fi", "d": "Intel Wireless", "m": "Native 802.11", "s": "Up", "off": "Disabled"}])
        s4 = statuses(P.plan(r4, NY))
        check("b. Wi-Fi only: plug a cable = hand step; power saving already off = ok", s4["wired"] == "hand" and s4["nic"] == "ok", s4)
        r5 = dict(r, nt_open=True)
        s5 = [s for s in P.plan(r5, NY) if s["key"] == "ntauto"][0]
        check("b. NinjaTrader open: its file is left alone, the tick is a hand step", s5["status"] == "hand" and "Connect on startup" in s5["hand"], s5)
        r6 = dict(r, admin=False)
        s6 = statuses(P.plan(r6, NY))
        check("b. no Administrator: power / update / adapter = hand (the .bat asks), NinjaTrader's file still fixes",
              s6["sleep"] == "hand" and s6["update"] == "hand" and s6["nic"] == "hand" and s6["ntauto"] == "fix", s6)
        r7 = dict(r, ntauto=None, nt_flip={"why": "the file has no 'Connect on startup' setting"})
        s7 = [s for s in P.plan(r7, NY) if s["key"] == "ntauto"][0]
        check("b. the file does not say: the 1-minute tick is the hand step", s7["status"] == "hand" and "Connections > Configure" in s7["hand"], s7)
        r8 = dict(r, od_nt=True, reboot=True)
        s8 = statuses(P.plan(r8, NY))
        check("b. NinjaTrader in OneDrive: pin = fix, the move = hand; Windows waiting to restart = hand",
              s8["onedrive"] == "fix" and s8["onedrive_move"] == "hand" and s8["reboot"] == "hand", s8)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ c. apply + idempotent, d. undo
def t_apply_undo():
    tmp = tempfile.mkdtemp(prefix="pcsetup_c_")
    try:
        nt = write_nt(tmp)
        pc = bad_pc()
        orig_power = dict(pc.power)
        r = P.read_pc(pc, tmp, nt_folder=nt, env={}, now=SAT_NOON, admin=True, flat=None)
        steps = P.apply(P.plan(r, NY), r, pc, tmp, SAT_NOON)
        sm = P.summary(steps)
        check("c. apply: every fix landed", not sm["failed"] and set(sm["fixed"]) >= {"sleep", "usb", "update", "nic", "ntauto"}, sm)
        check("c. the fake PC now: AC values 0, active hours 1-19, no auto restart, adapters never turned off",
              all(v == 0 for v in pc.power.values()) and pc.reg[(P.UX_KEY, "ActiveHoursStart")] == 1
              and pc.reg[(P.UX_KEY, "ActiveHoursEnd")] == 19 and pc.reg[(P.AU_KEY, "NoAutoRebootWithLoggedOnUsers")] == 1
              and all(n["off"] == "Disabled" for n in pc.nics), (pc.power, pc.reg, pc.nics))
        cfg = os.path.join(nt, "config.xml")
        baks = [f for f in os.listdir(nt) if ".pcsetup-" in f and f.endswith(".bak")]
        check("c. NinjaTrader: a dated backup holds the old file, config.xml now says true for MFFU",
              len(baks) == 1 and open(os.path.join(nt, baks[0]), "rb").read() == NT_XML.encode("utf-8")
              and "<ConnectOnStartup>true<" in open(cfg, encoding="utf-8-sig").read(), baks)
        st = P.load_state(tmp)
        check("c. old values saved (logs/pc_setup/state.json)", st["power"]["sleep"] == 1800 and st["power"]["usb"] == 1
              and st["reg"][P.UX_KEY + "\\ActiveHoursStart"] is None and st["nic"] == {"Ethernet": "Enabled", "Wi-Fi": "Enabled"}, st)
        n_before = len(pc.log)
        r2 = P.read_pc(pc, tmp, nt_folder=nt, env={}, now=SAT_NOON + 60, admin=True, flat=None)
        steps2 = P.apply(P.plan(r2, NY), r2, pc, tmp, SAT_NOON + 60)
        sets = [c for c in pc.log[n_before:] if c[:2] in (["powercfg", "/setacvalueindex"], ["reg", "add"])
                or "Set-NetAdapterPowerManagement" in " ".join(c)]
        check("c. a 2nd run changes NOTHING (no set command, no new backup)", not sets and not P.summary(steps2)["fixed"]
              and len([f for f in os.listdir(nt) if f.endswith(".bak")]) == 1, (sets, P.summary(steps2)))
        st2 = P.load_state(tmp)
        check("c. the 2nd run keeps the ORIGINAL old values (first wins)", st2["power"]["sleep"] == 1800, st2.get("power"))
        # NinjaTrader re-opened between the plan and the write: its file is left alone
        tmp_nt = write_nt(os.path.join(tmp, "b"))
        pc2 = bad_pc()
        rr = P.read_pc(pc2, tmp, nt_folder=tmp_nt, env={}, now=SAT_NOON, admin=True, flat=None)
        pc2.nt_open = True
        s3 = [s for s in P.apply(P.plan(rr, NY), rr, pc2, os.path.join(tmp, "b"), SAT_NOON) if s["key"] == "ntauto"][0]
        check("c. NinjaTrader opened right before the write: not edited, hand step", s3["result"].startswith("failed")
              and "open" in s3["result"] and open(os.path.join(tmp_nt, "config.xml"), "rb").read() == NT_XML.encode("utf-8"), s3)

        lines = P.undo(pc, tmp, SAT_NOON + 120)
        check("d. --undo: power values back", pc.power == orig_power, (pc.power, orig_power))
        check("d. --undo: registry values we added removed again", not any(k in pc.reg for k in
              [(P.UX_KEY, "ActiveHoursStart"), (P.AU_KEY, "NoAutoRebootWithLoggedOnUsers"), (P.POL_KEY, "SetActiveHours")]), pc.reg)
        check("d. --undo: adapters back to 'Enabled'", all(n["off"] == "Enabled" for n in pc.nics), pc.nics)
        check("d. --undo: NinjaTrader's file back to the old copy (the current one kept as a .bak)",
              open(cfg, "rb").read() == NT_XML.encode("utf-8") and any("pcsetup-undo" in f for f in os.listdir(nt)), lines)
        check("d. --undo: the state file is set aside (a 2nd undo has nothing to do)",
              P.undo(pc, tmp, SAT_NOON + 180)[0].startswith("nothing to put back"), os.listdir(os.path.join(tmp, "logs", "pc_setup")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ e. checklist + main
def t_text_main():
    tmp = tempfile.mkdtemp(prefix="pcsetup_e_")
    old = os.environ.get("NINJATRADER_FOLDER")
    try:
        nt = write_nt(tmp)
        pc = bad_pc()
        r = P.read_pc(pc, tmp, nt_folder=nt, env={}, now=SAT_NOON, admin=True, flat=None)
        steps = P.apply(P.plan(r, NY), r, pc, tmp, SAT_NOON)
        txt = P.checklist(steps)
        check("e. checklist: [DONE] lines for the fixes, a [YOU] line + its clicks for sign-in", "[DONE]" in txt and "[YOU]" in txt
              and "Autologon" in txt, txt)
        title, body = P.phone_text(steps)
        check("e. phone: '1 hand step left', 'Fixed: ...', under 1,500 chars", title == "PC setup: 1 hand step left"
              and body.startswith("Fixed: sleep") and len(body) <= 1500, (title, body))
        good = [P.S("sleep", "ok", "x")]
        check("e. phone: all set when nothing is left", P.phone_text(good)[0] == "PC setup: all set", P.phone_text(good))

        calls = []
        rc = P.main([], run=lambda c, t=40: calls.append(c) or (1, ""), root=tmp, windows=False)
        check("e. main() off Windows: 'Windows only', exit 0, no command run", rc == 0 and not calls, calls)
        os.environ["NINJATRADER_FOLDER"] = os.path.join(tmp, "m", "NinjaTrader 8")
        write_nt(os.path.join(tmp, "m"))
        pc3 = bad_pc()
        rc = P.main(["--no-push"], run=pc3, root=tmp, windows=True, admin=True, now=SAT_NOON)
        last = json.load(open(os.path.join(tmp, P.LAST_REL), encoding="utf-8"))
        check("e. main() end to end: exit 0, logs/pc_setup/last.json with what was fixed", rc == 0 and "sleep" in last["summary"]["fixed"]
              and "ntauto" in last["summary"]["fixed"], last.get("summary"))
        wa = json.load(open(os.path.join(tmp, "logs", "argus", "win_audit.json"), encoding="utf-8"))
        lv = {f["key"]: f["level"] for f in wa["findings"]}
        check("e. the audit after (what the PC report carries): sleep / usb / nic / ntauto all ok", lv.get("sleep") == "ok"
              and lv.get("usb") == "ok" and lv.get("nic") == "ok" and lv.get("ntauto") == "ok", lv)
        from engine import argus as A
        line = A.audit_line(tmp, wa["t"] + 60)
        check("e. ARGUS 'w' line no longer names sleep / usb / nic / ntauto", line is not None
              and not ({"sleep", "usb", "nic", "ntauto"} & set(line.split(","))), line)
        pc4 = bad_pc()
        n0 = len(pc4.log)
        P.main(["--check", "--no-push"], run=pc4, root=os.path.join(tmp, "chk"), windows=True, admin=True, now=SAT_NOON)
        sets = [c for c in pc4.log[n0:] if c[:2] in (["powercfg", "/setacvalueindex"], ["reg", "add"]) or "Set-NetAdapter" in " ".join(c)]
        check("e. --check changes nothing", not sets and pc4.power[("SUB_SLEEP", "STANDBYIDLE")] == 1800, sets)
    finally:
        if old is None:
            os.environ.pop("NINJATRADER_FOLDER", None)
        else:
            os.environ["NINJATRADER_FOLDER"] = old
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ f. static
def t_static():
    bat = open(os.path.join(ROOT, "tools", "bat", "PC_SETUP.bat"), "rb").read()
    check("f. PC_SETUP.bat: ASCII, CRLF, the LE_HOME header, pauses", bat.decode("ascii") and b"\n" not in bat.replace(b"\r\n", b"")
          and bat.startswith(b'@echo off\r\nset "LE_HOME=%~dp0"\r\n') and b"pause" in bat)
    check("f. PC_SETUP.bat: checks for Administrator and asks Windows (RunAs) itself", b"fltmc" in bat and b"-Verb RunAs" in bat)
    check("f. PC_SETUP.bat: runs tools\\pc_setup.py", b"tools\\pc_setup.py" in bat)
    from engine import trade_home as th
    m = [x for x in th.MORE_TOOLS if x[0] == "47"]
    check("f. TRADE HOME M -> 47 = PC setup", len(m) == 1 and m[0][2] == "tools/bat/PC_SETUP.bat", m)
    src = open(os.path.join(ROOT, "tools", "pc_setup.py"), encoding="utf-8").read()
    code = "\n".join(ln for ln in src.splitlines() if not ln.lstrip().startswith("#"))
    body = code.split('"""', 2)[2]
    bad = [w for w in ("live_model", "place_order", "arm_live", "ARM LIVE", "rmtree", "os.remove", "os.unlink", "Stop-Process",
                       "taskkill", "send_order", "/hibernate off") if w in body]
    check("f. pc_setup.py never arms, trades, kills NinjaTrader or deletes a file", not bad, bad)
    check("f. the powercfg changes are plugged-in (AC) only", "/setdcvalueindex" not in body and "/change" not in body)


# ------------------------------------------------------------------------------------------------ g. the flat rule, Defender, clock
def t_flat_defender_clock():
    tmp = tempfile.mkdtemp(prefix="pcsetup_g_")
    try:
        nt = write_nt(tmp)
        pc = bad_pc(defender={"rt": True, "ex": []}, w32=W32_OLD)
        r = P.read_pc(pc, tmp, nt_folder=nt, env={}, now=SAT_NOON, admin=True, flat="data/live_state.json: open MNQ")
        st = statuses(P.plan(r, NY))
        check("g. a position may be open: network / clock / NinjaTrader REFUSED (later)",
              st["nic"] == "later" and st["clock"] == "later" and st["ntauto"] == "later", st)
        check("g. ... power / update / Defender still go ahead", st["sleep"] == "fix" and st["update"] == "fix" and st["defender"] == "fix", st)
        n0 = len(pc.log)
        steps = P.apply(P.plan(r, NY), r, pc, tmp, SAT_NOON)
        touched = [c for c in pc.log[n0:] if "Set-NetAdapter" in " ".join(c) or c[:2] == ["w32tm", "/resync"]]
        check("g. ... and apply() really sends no network / clock command, NinjaTrader's file unchanged", not touched
              and open(os.path.join(nt, "config.xml"), "rb").read() == NT_XML.encode("utf-8"), touched)
        check("g. Defender: exactly the bot folder + NinjaTrader 8 excluded, nothing else", sorted(pc.defender["ex"]) == sorted([tmp, nt])
              and pc.defender["rt"] is True, pc.defender)
        r2 = P.read_pc(pc, tmp, nt_folder=nt, env={}, now=SAT_NOON, admin=True, flat=None)
        st2 = statuses(P.plan(r2, NY))
        check("g. Defender 2nd run: already excluded = ok (no 2nd add)", st2["defender"] == "ok", st2)
        check("g. clock: last sync months ago + flat + Saturday = resync", st2["clock"] == "fix", st2)
        P.apply(P.plan(r2, NY), r2, pc, tmp, SAT_NOON)
        check("g. clock: w32tm /resync ran", pc.resynced)
        r3 = dict(r2, now=TUE_10, w32=P.W.w32tm_status(W32_OLD))
        check("g. clock: in the bots' hours the resync waits", statuses(P.plan(r3, NY))["clock"] == "later")
        r4 = dict(r2, w32=P.W.w32tm_status(W32_CMOS))
        c4 = [s for s in P.plan(r4, NY) if s["key"] == "clock"][0]
        check("g. clock: no internet time source = FIX_CLOCK.bat hand step", c4["status"] == "hand" and "FIX_CLOCK" in c4["hand"], c4)
        r5 = dict(r2, defender={"rt": False, "ex": []})
        d5 = [s for s in P.plan(r5, NY) if s["key"] == "defender"][0]
        check("g. Defender off (another antivirus): nothing changed, never switched", d5["status"] == "info" and not d5["cmds"], d5)
        lines = P.undo(pc, tmp, SAT_NOON + 600)
        check("g. --undo removes exactly the exclusions it added", pc.defender["ex"] == [] and any("Defender" in x for x in lines), lines)
        allk = {s["key"] for s in P.plan(r2, NY)}
        miss = [k for k in allk if not all(P.META.get(k, ("", "", ""))[i] for i in range(3))]
        check("g. every item has a purpose, a way to verify and a rollback", not miss, miss)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


DIAG = {"events": [{"t": SAT_NOON - 3600, "l": "System", "s": "Microsoft-Windows-Kernel-Power", "i": 41, "v": 1},
                   {"t": SAT_NOON - 3500, "l": "System", "s": "e1dexpress", "i": 27, "v": 2},
                   {"t": SAT_NOON - 86400 * 2, "l": "Application", "s": "Application Error", "i": 1000, "v": 2}],
        "reliab": [{"t": SAT_NOON - 3600, "s": "Application Error", "p": "NinjaTrader.exe", "e": 1000}],
        "tasks": [{"n": "LiquidityEngine", "st": "Ready", "lr": SAT_NOON - 600, "res": 0, "miss": 0, "lt": "Interactive", "rc": 3,
                   "trig": ["Logon"]},
                  {"n": "OlympusPCReport", "st": "Ready", "lr": SAT_NOON - 600, "res": 2147942402, "miss": 4, "lt": "Interactive", "rc": 0,
                   "trig": ["Time"]}],
        "disks": [{"m": "SSD", "b": "NVMe", "h": "Warning", "o": "OK", "gb": 238, "tmp": 72, "wear": 85, "rerr": 0, "werr": 0, "poh": 9000}],
        "volumes": [{"d": "C", "free": 6.2, "size": 237.0}], "cores": 8,
        "cpu": [{"n": "MsMpEng", "c": 320, "mb": 300}, {"n": "NinjaTrader", "c": 400, "mb": 1200}, {"n": "python#2", "c": 8, "mb": 90}],
        "mem": {"tot": 8192, "free": 500, "commit": 93, "pps": 120}, "boot": SAT_NOON - 7200,
        "defender": {"rt": True, "av": True, "svc": True, "other": ["Windows Defender"]},
        "gw": {"n": "Wi-Fi", "m": "Native 802.11", "d": "Intel Wireless", "sp": "144 Mbps"}}


# ------------------------------------------------------------------------------------------------ h. the cloud report + diagnostics
def t_report_diag():
    from tools import pc_diag as D
    tmp = tempfile.mkdtemp(prefix="pcsetup_h_")
    old = os.environ.get("NINJATRADER_FOLDER")
    try:
        os.makedirs(os.path.join(tmp, "logs", "argus"))
        with open(os.path.join(tmp, "logs", "argus", "incidents.jsonl"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": SAT_NOON - 3400, "from": "HEALTHY", "to": "DATA_STALE", "c": "feed"}) + "\n")
            fh.write(json.dumps({"t": SAT_NOON - 100, "from": "DATA_STALE", "to": "HEALTHY"}) + "\n")
        ot = D.outages(tmp, SAT_NOON - 86400 * 7)
        check("h. outages: only changes to a not-fine state", ot == [SAT_NOON - 3400], ot)
        d = D.summarize(DIAG, SAT_NOON, ot, 3, tmp)
        look = " | ".join(d["look"])
        check("h. diag: Kernel-Power 41 (power lost / froze) named", "Kernel-Power 41" in look, look)
        check("h. diag: the events within 15 min of the outage", dict(d["events"]["near_outage"]).get("Microsoft-Windows-Kernel-Power:41") == 1
              and dict(d["events"]["near_outage"]).get("e1dexpress:27") == 1 and d["events"]["critical"] == 1, d["events"])
        check("h. diag: NinjaTrader crash from Reliability Monitor", "NinjaTrader.exe 1x" in look, look)
        check("h. diag: a task whose last result is not 0", "OlympusPCReport last result 2147942402" in look, look)
        check("h. diag: disk Warning, hot, worn; C: low", all(x in look for x in ("says Warning", "72 C", "85% worn", "6.2 GB free")), look)
        check("h. diag: CPU % of the whole PC (MsMpEng 40%), NinjaTrader / python not called hogs",
              "MsMpEng 40.0%" in look and "NinjaTrader 50" not in look, d["cpu"])
        check("h. diag: memory pressure + Wi-Fi route + OneDrive conflicts", "memory pressure" in look and "Wi-Fi" in look
              and "3 OneDrive conflict" in look, look)
        check("h. diag: startup: no autostart.json named; the bot's logon task with 3 restarts", "autostart.json is missing" in look
              and d["startup"]["bot_task"] == {"state": "Ready", "logon": True, "restarts": 3, "type": "Interactive"}, d["startup"])
        e = D.summarize({}, SAT_NOON, [], None, tmp)
        check("h. diag: nothing readable = empty parts, never raises", e["events"]["n"] == 0 and e["mem"] is None and e["net"] is None, e)
        cf = os.path.join(tmp, "cf")
        os.makedirs(os.path.join(cf, "workspaces"))
        for fn in ("Untitled 1.xml", "Untitled 1-DESKTOP-AB12.xml", "Config-DESKTOP-AB12-2.xml", "DESKTOP-AB12.txt"):
            open(os.path.join(cf, "workspaces", fn), "w").close()
        check("h. OneDrive conflict copies counted by the '-<COMPUTER>' name", D.conflict_copies([cf], "DESKTOP-AB12") == 2
              and D.conflict_copies([cf], None) is None)
        check("h. the PowerShell script fills its days and task names", "AddDays(-7)" in D.ps_script() and "LiquidityEngine|Olympus" in D.ps_script())

        nt = os.path.join(tmp, "m", "NinjaTrader 8")
        write_nt(os.path.join(tmp, "m"))
        os.environ["NINJATRADER_FOLDER"] = nt
        pc = bad_pc(defender={"rt": True, "ex": []}, diag=DIAG)
        env = {"COMPUTERNAME": "DESKTOP-AB12", "USERNAME": "traderjoe"}
        P.main(["--no-push"], run=pc, root=tmp, windows=True, admin=True, now=SAT_NOON, env=env)
        rep = json.load(open(os.path.join(tmp, P.REPORT_REL), encoding="utf-8"))
        blob = json.dumps(rep)
        keys = {i["key"] for i in rep["items"]}
        check("h. report: every item with change / purpose / verify / rollback", {"sleep", "update", "nic", "defender", "clock", "ntauto",
              "signin", "bios"} <= keys and all(i["purpose"] and i["verify"] and i["rollback"] for i in rep["items"]), keys)
        check("h. report: the diagnostics and the audit ride along", rep["diag"] and rep["diag"]["events"]["n"] == 3
              and rep["audit"].get("ntauto") == "ok", list(rep))
        check("h. report: no path, no computer / user name", tmp not in blob and "DESKTOP-AB12" not in blob and "traderjoe" not in blob
              and "C:\\" not in blob, [x for x in (tmp, "DESKTOP-AB12") if x in blob])
        check("h. report: a one-line verdict (steps for you + diagnostic notes)", "step(s) for you" in rep["verdict"]
              and "diagnostic note" in rep["verdict"], rep["verdict"])
        try:
            from engine import pc_dock
            files = pc_dock.build_day("2026-12-19", root=tmp, folder=None, now=SAT_NOON + 60, work=os.path.join(tmp, "w"))
            import gzip
            got = json.loads(gzip.decompress(files["pc_audit.json.gz"])) if "pc_audit.json.gz" in files else None
            check("h. the evening PC data pack carries it to the cloud (pc_audit.json.gz)", got and got["verdict"] == rep["verdict"],
                  sorted(files))
        except Exception as e:  # noqa: BLE001
            check("h. the evening PC data pack carries it to the cloud (pc_audit.json.gz)", False, repr(e))
        n1 = len(pc.log)
        os.remove(os.path.join(tmp, P.REPORT_REL))
        W.maybe_run(tmp, now=SAT_NOON + 86400, env=env, run=pc, windows=True)
        sets = [c for c in pc.log[n1:] if c[:2] in (["powercfg", "/setacvalueindex"], ["reg", "add"]) or "Add-Mp" in " ".join(c)]
        check("h. the daily audit (Saturday) also refreshes the cloud report, read only",
              os.path.isfile(os.path.join(tmp, P.REPORT_REL)) and not sets, sets)
        os.remove(os.path.join(tmp, P.REPORT_REL))
        W.maybe_run(tmp, now=SAT_NOON + 2 * 86400, env=dict(env, LE_PC_DIAG="0"), run=pc, windows=True)
        check("h. LE_PC_DIAG=0: no report refresh", not os.path.isfile(os.path.join(tmp, P.REPORT_REL)))
        n0 = len(pc.log)
        P.main(["--report"], run=pc, root=tmp, windows=True, admin=True, now=SAT_NOON, env=env)
        sets = [c for c in pc.log[n0:] if c[:2] in (["powercfg", "/setacvalueindex"], ["reg", "add"]) or "Add-Mp" in " ".join(c)]
        check("h. --report changes nothing and pushes nothing", not sets, sets)
    finally:
        if old is None:
            os.environ.pop("NINJATRADER_FOLDER", None)
        else:
            os.environ["NINJATRADER_FOLDER"] = old
        shutil.rmtree(tmp, ignore_errors=True)


def t_undo_bat():
    bat = open(os.path.join(ROOT, "tools", "bat", "UNDO_PC_SETUP.bat"), "rb").read()
    check("i. UNDO_PC_SETUP.bat: ASCII, CRLF, LE_HOME header, self-elevates, runs --undo", bat.decode("ascii")
          and b"\n" not in bat.replace(b"\r\n", b"") and bat.startswith(b'@echo off\r\nset "LE_HOME=%~dp0"\r\n')
          and b"fltmc" in bat and b"-Verb RunAs" in bat and b"tools\\pc_setup.py --undo" in bat)
    from engine import trade_home as th
    m = [x for x in th.MORE_TOOLS if x[0] == "48"]
    check("i. TRADE HOME M -> 48 = undo PC setup", len(m) == 1 and m[0][2] == "tools/bat/UNDO_PC_SETUP.bat", m)


def main() -> int:
    for fn in (t_pure, t_plan, t_apply_undo, t_text_main, t_static, t_flat_defender_clock, t_report_diag, t_undo_bat):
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
