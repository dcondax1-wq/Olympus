r"""PC DIAGNOSTICS (night-pcsetup 2026-12-15, the lead's "Windows hardening" list): a READ-ONLY look at why the PC went quiet.
It changes nothing. tools/pc_setup.py calls it after its fixes and puts the result in the cloud report; alone:

  python -X utf8 tools/pc_diag.py          prints the summary (Windows; elsewhere "Windows only")

What it reads (one PowerShell call, ~10-60 s, every part optional: a part Windows refuses = "unknown"):
  events     System + Application log, Critical + Error, the last 7 days: counts by source / id, and which ones fell within
             15 min of an ARGUS outage (logs/argus/incidents.jsonl: a state change to a not-fine state)
  reliab     Reliability Monitor records (Win32_ReliabilityRecords) of the last 7 days: app crashes / hangs, Windows failures
  tasks      the bot's scheduled tasks (LiquidityEngine*, Olympus*): state, last run, last result, missed runs, logon type, restarts
  disks      Get-PhysicalDisk + Get-StorageReliabilityCounter: health, temperature, wear, uncorrected read/write errors
  volumes    free / size per drive letter
  cpu        the top background CPU users right now (% of the whole PC) and their private memory
  memory     RAM in use %, commit charge %, hard page faults / s
  defender   real-time protection on, which antivirus Windows Security knows
  gw         the adapter that carries the internet route (Wi-Fi or a cable?)
  boot       last start of Windows
  onedrive   OneDrive conflict copies ("<file>-<COMPUTERNAME>.ext") in the NinjaTrader 8 and bot data folders (Python, not PS)
  startup    the bot's autostart: data/autostart.json, the LiquidityEngine logon task, the keeper task
NO personal data leaves the PC: no user / computer names, no paths, no event message text (only source, id, time, count).
Tests: tests/test_pc_setup.py (part g: the parser on fixed JSON).
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

DAYS = 7
NEAR_S = 15 * 60
FINE_STATES = ("HEALTHY", "RECONCILING", "DEGRADED")
TASK_RX = r"^(LiquidityEngine|Olympus)"

DIAG_PS = r"""$ErrorActionPreference='SilentlyContinue'
$since=(Get-Date).AddDays(-%(days)d); $ep=[datetime]'1970-01-01'
function E($d){ if($d){ return [int64](($d.ToUniversalTime()-$ep).TotalSeconds) }; return $null }
$o=[ordered]@{}
$ev=@(); foreach($l in 'System','Application'){ $ev += @(Get-WinEvent -FilterHashtable @{LogName=$l; Level=1,2; StartTime=$since} -MaxEvents 400 | ForEach-Object { [pscustomobject]@{t=(E $_.TimeCreated); l=$l; s=$_.ProviderName; i=$_.Id; v=$_.Level} }) }
$o.events=$ev
$o.reliab=@(Get-CimInstance -ClassName Win32_ReliabilityRecords | Where-Object { $_.TimeGenerated -gt $since } | Select-Object -First 300 | ForEach-Object { [pscustomobject]@{t=(E $_.TimeGenerated); s=$_.SourceName; p=$_.ProductName; e=$_.EventIdentifier} })
$o.tasks=@(Get-ScheduledTask | Where-Object { $_.TaskName -match '%(task_rx)s' } | ForEach-Object { $i = $_ | Get-ScheduledTaskInfo; [pscustomobject]@{n=$_.TaskName; st="$($_.State)"; lr=(E $i.LastRunTime); res=$i.LastTaskResult; nr=(E $i.NextRunTime); miss=$i.NumberOfMissedRuns; lt="$($_.Principal.LogonType)"; rc=$_.Settings.RestartCount; trig=@($_.Triggers | ForEach-Object { $_.CimClass.CimClassName -replace '^MSFT_Task','' -replace 'Trigger$','' })} })
$o.disks=@(Get-PhysicalDisk | ForEach-Object { $c = $_ | Get-StorageReliabilityCounter; [pscustomobject]@{m="$($_.MediaType)"; b="$($_.BusType)"; h="$($_.HealthStatus)"; o="$($_.OperationalStatus)"; gb=[int]($_.Size/1GB); tmp=$c.Temperature; wear=$c.Wear; rerr=$c.ReadErrorsUncorrected; werr=$c.WriteErrorsUncorrected; poh=$c.PowerOnHours} })
$o.volumes=@(Get-Volume | Where-Object DriveLetter | ForEach-Object { [pscustomobject]@{d="$($_.DriveLetter)"; free=[math]::Round($_.SizeRemaining/1GB,1); size=[math]::Round($_.Size/1GB,1)} })
$cs=Get-CimInstance Win32_ComputerSystem; $o.cores=$cs.NumberOfLogicalProcessors
$o.cpu=@(Get-CimInstance Win32_PerfFormattedData_PerfProc_Process | Where-Object { $_.Name -notin '_Total','Idle' } | Sort-Object PercentProcessorTime -Descending | Select-Object -First 8 | ForEach-Object { [pscustomobject]@{n=($_.Name -replace '#\d+$',''); c=$_.PercentProcessorTime; mb=[int]($_.WorkingSetPrivate/1MB)} })
$os=Get-CimInstance Win32_OperatingSystem; $pm=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
$o.mem=[pscustomobject]@{tot=[int]($os.TotalVisibleMemorySize/1024); free=[int]($os.FreePhysicalMemory/1024); commit=$pm.PercentCommittedBytesInUse; pps=$pm.PagesPerSec}
$o.boot=(E $os.LastBootUpTime)
$ms=Get-MpComputerStatus; $o.defender=[pscustomobject]@{rt=$ms.RealTimeProtectionEnabled; av=$ms.AntivirusEnabled; svc=$ms.AMServiceEnabled; other=@(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct | ForEach-Object { $_.displayName })}
$r=Get-NetRoute -DestinationPrefix '0.0.0.0/0' | Sort-Object RouteMetric | Select-Object -First 1
if($r){ $a=Get-NetAdapter -InterfaceIndex $r.ifIndex; $o.gw=[pscustomobject]@{n=$a.Name; m="$($a.PhysicalMediaType)"; d=$a.InterfaceDescription; sp="$($a.LinkSpeed)"} }
$o | ConvertTo-Json -Depth 5 -Compress
"""


def ps_script(days: int = DAYS) -> str:
    return DIAG_PS % {"days": int(days), "task_rx": TASK_RX}


def _list(x) -> list:
    return x if isinstance(x, list) else [x] if isinstance(x, dict) else []


def _num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def outages(root: str = ROOT, since: float = 0.0) -> list:
    """ARGUS incident times when the state went to a not-fine one (DATA_STALE, ORDER_CONNECTION_LOST ...), since `since`."""
    out = []
    try:
        with open(os.path.join(root, "logs", "argus", "incidents.jsonl"), encoding="utf-8") as fh:
            for ln in fh:
                try:
                    e = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(e, dict) and e.get("to") and e.get("to") not in FINE_STATES and _num(e.get("t")) and e["t"] >= since:
                    out.append(float(e["t"]))
    except OSError:
        pass
    return out


def is_wifi_text(*parts) -> bool:
    return bool(re.search(r"802\.11|wi-?fi|wireless|wlan", " ".join(str(p) for p in parts), re.I))


def conflict_copies(folders, computer: str | None, cap_files: int = 20000) -> int | None:
    """OneDrive's conflict copies ("<name>-<COMPUTER>.ext", "<name>-<COMPUTER>-2.ext") inside the folders, None = not readable."""
    if not computer:
        return None
    rx = re.compile(r"-" + re.escape(computer) + r"(-\d+)?(\.[^.\\/]+)?$", re.I)
    n, seen, any_ok = 0, 0, False
    for f in folders or []:
        if not f or not os.path.isdir(f):
            continue
        any_ok = True
        for dp, dns, fns in os.walk(f):
            dns[:] = [d for d in dns if d.lower() not in ("db", "cache", "tmp")]
            for fn in fns:
                seen += 1
                if rx.search(fn):
                    n += 1
            if seen > cap_files:
                break
    return n if any_ok else None


def startup_info(root: str, tasks: list) -> dict:
    names = {str(t.get("n")): t for t in tasks}
    bot = names.get("LiquidityEngine")
    keep = [t for n, t in names.items() if "keeper" in n.lower()]
    return {"autostart": os.path.isfile(os.path.join(root, "data", "autostart.json")),
            "bot_task": None if bot is None else {"state": bot.get("st"), "logon": "Logon" in (bot.get("trig") or []),
                                                    "restarts": bot.get("rc"), "type": bot.get("lt")},
            "keeper": bool(keep)}


def summarize(raw: dict, now=None, outage_t=(), conflicts=None, root: str = ROOT) -> dict:
    """The PowerShell JSON -> the cloud report's 'diag' block (counts and flags only) + 'look' (what needs a look, plain words)."""
    now = now if now is not None else time.time()
    raw = raw if isinstance(raw, dict) else {}
    look = []
    ev = [e for e in _list(raw.get("events")) if isinstance(e, dict)]
    by = {}
    for e in ev:
        k = f"{str(e.get('l'))[:3]}:{str(e.get('s'))[:40]}:{e.get('i')}"
        by[k] = by.get(k, 0) + 1
    near = {}
    for e in ev:
        t = _num(e.get("t"))
        if t is not None and any(abs(t - o) <= NEAR_S for o in outage_t):
            k = f"{str(e.get('s'))[:40]}:{e.get('i')}"
            near[k] = near.get(k, 0) + 1
    crit = sum(1 for e in ev if e.get("v") == 1)
    kp = [k for k in by if ":Microsoft-Windows-Kernel-Power:41" in k]
    if kp:
        look.append(f"Windows lost power or froze {by[kp[0]]}x in {DAYS} days (Kernel-Power 41): a UPS / power settings")
    rel = [r for r in _list(raw.get("reliab")) if isinstance(r, dict)]
    crashes = {}
    for r in rel:
        if r.get("e") in (1000, 1002) or "error" in str(r.get("s")).lower():
            p = str(r.get("p") or r.get("s") or "?")[:40]
            crashes[p] = crashes.get(p, 0) + 1
    hot = {p: n for p, n in crashes.items() if re.search(r"ninjatrader|python", p, re.I)}
    if hot:
        look.append("crashes / hangs: " + ", ".join(f"{p} {n}x" for p, n in hot.items()))
    tasks = []
    for t in _list(raw.get("tasks")):
        if not isinstance(t, dict):
            continue
        res = t.get("res")
        ok = res in (0, 267009, 267011, 267014, None)   # 0 ok, 0x41301 running, 0x41303 not yet run, 0x41306 stopped by the user
        tasks.append({"n": str(t.get("n"))[:40], "st": t.get("st"), "lr": t.get("lr"), "res": res, "ok": ok, "miss": t.get("miss"),
                      "lt": t.get("lt"), "rc": t.get("rc")})
        if not ok:
            look.append(f"task {str(t.get('n'))[:40]} last result {res} (not 0)")
        if t.get("st") == "Disabled" and str(t.get("n")) in ("LiquidityEngine",):
            look.append("the bot's logon task is DISABLED")
    disks = []
    for d in _list(raw.get("disks")):
        if not isinstance(d, dict):
            continue
        disks.append({k: d.get(k) for k in ("m", "b", "h", "o", "gb", "tmp", "wear", "rerr", "werr", "poh")})
        if d.get("h") not in (None, "", "Healthy"):
            look.append(f"a {d.get('m')} disk says {d.get('h')}: back up, plan a new disk")
        if (_num(d.get("tmp")) or 0) >= 70:
            look.append(f"a disk runs hot ({d.get('tmp')} C)")
        if (_num(d.get("wear")) or 0) >= 80:
            look.append(f"an SSD is {d.get('wear')}% worn")
        if (_num(d.get("rerr")) or 0) > 0 or (_num(d.get("werr")) or 0) > 0:
            look.append("a disk has uncorrected read / write errors")
    vols = [{"d": str(v.get("d"))[:1], "free": v.get("free"), "size": v.get("size")} for v in _list(raw.get("volumes")) if isinstance(v, dict)]
    for v in vols:
        if _num(v["free"]) is not None and v["free"] < 10 and (_num(v["size"]) or 0) > 20:
            look.append(f"drive {v['d']}: only {v['free']} GB free")
    cores = _num(raw.get("cores")) or 1
    cpu = []
    for c in _list(raw.get("cpu")):
        if not isinstance(c, dict) or _num(c.get("c")) is None:
            continue
        pct = round(float(c["c"]) / cores, 1)
        cpu.append({"n": str(c.get("n"))[:30], "pct": pct, "mb": c.get("mb")})
    hogs = [c for c in cpu if c["pct"] >= 25 and not re.search(r"ninjatrader|python", c["n"], re.I)]
    if hogs:
        look.append("background CPU hogs right now: " + ", ".join(f"{c['n']} {c['pct']}%" for c in hogs))
    m = raw.get("mem") if isinstance(raw.get("mem"), dict) else {}
    mem = None
    if _num(m.get("tot")):
        used = round(100 * (1 - (_num(m.get("free")) or 0) / m["tot"]), 1)
        mem = {"gb": round(m["tot"] / 1024, 1), "used_pct": used, "commit_pct": m.get("commit"), "pages_s": m.get("pps")}
        if used >= 90 or (_num(m.get("commit")) or 0) >= 90:
            look.append(f"memory pressure: {used}% RAM used, commit {m.get('commit')}%")
    dfd = raw.get("defender") if isinstance(raw.get("defender"), dict) else {}
    defender = {"rt": dfd.get("rt"), "av": dfd.get("av"), "others": [str(x)[:40] for x in _list(dfd.get("other")) if isinstance(x, str)]
                if isinstance(dfd.get("other"), list) else ([str(dfd.get("other"))[:40]] if dfd.get("other") else [])}
    if dfd and dfd.get("rt") is False and not [o for o in defender["others"] if "defender" not in o.lower()]:
        look.append("no real-time antivirus protection is on (turn Windows Security back on; never off for the bot)")
    gw = raw.get("gw") if isinstance(raw.get("gw"), dict) else None
    net = None
    if gw:
        net = {"wifi": is_wifi_text(gw.get("m"), gw.get("d")), "speed": str(gw.get("sp") or "")[:20]}
        if net["wifi"]:
            look.append("the internet goes over Wi-Fi (a cable drops far less)")
    boot = _num(raw.get("boot"))
    out = {"t": int(now), "days": DAYS, "events": {"n": len(ev), "critical": crit, "top": sorted(by.items(), key=lambda kv: -kv[1])[:10],
                                                   "near_outage": sorted(near.items(), key=lambda kv: -kv[1])[:10],
                                                   "outages": len(outage_t)},
           "reliab": {"n": len(rel), "crashes": sorted(crashes.items(), key=lambda kv: -kv[1])[:8]},
           "tasks": tasks, "disks": disks, "volumes": vols, "cpu": cpu[:6], "mem": mem, "defender": defender, "net": net,
           "boot_h_ago": round((now - boot) / 3600, 1) if boot else None, "onedrive_conflicts": conflicts,
           "startup": startup_info(root, _list(raw.get("tasks")))}
    st = out["startup"]
    if not st["autostart"]:
        look.append("data/autostart.json is missing: after a restart the bot does not start by itself")
    if st["bot_task"] is None and raw.get("tasks") is not None:
        look.append("no LiquidityEngine logon task: double-click SETUP_EVERYTHING.bat once")
    if conflicts:
        look.append(f"{conflicts} OneDrive conflict copies in the NinjaTrader / bot folders")
    out["look"] = look
    return out


def collect(run=None, root: str = ROOT, nt_folder=None, env=None, now=None) -> dict:
    """Runs the one PowerShell read + the Python parts -> summarize(). Never raises (a failed read = an empty part)."""
    from tools import win_audit as W
    run = run or W._run
    now = now if now is not None else time.time()
    raw = {}
    try:
        c, o = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script()], 120)
        t = (o or "").strip()
        raw = json.loads(t.splitlines()[-1]) if t else {}
    except Exception:  # noqa: BLE001
        raw = {}
    e = os.environ if env is None else env
    conf = None
    try:
        conf = conflict_copies([nt_folder, os.path.join(root, "data")], e.get("COMPUTERNAME"))
    except Exception:  # noqa: BLE001
        conf = None
    return summarize(raw, now, outages(root, now - DAYS * 86400), conf, root)


def main(argv=None) -> int:
    if os.name != "nt":
        print("PC DIAGNOSTICS (read only): Windows only.")
        return 0
    try:
        from engine.self_heal import nt_folder
        nf = nt_folder()
    except Exception:  # noqa: BLE001
        nf = None
    d = collect(root=ROOT, nt_folder=nf)
    print(json.dumps(d, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
