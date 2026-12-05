"""Read the PC data dock from the cloud (branch pc-data of the backup repo, written nightly by engine/pc_dock.py).

    python tools/pc_data.py                       # the days on the branch (size, trades, what was withheld)
    python tools/pc_data.py --day 2026-12-02      # one day: trades, orders + fills, the OIF order log, the bot's risk log,
                                                  # NinjaTrader's log, open records, bars (newest lines; --lines N, --grep X)
    python tools/pc_data.py --day 2026-12-02 --file oif.log.gz    # one file, raw (gunzipped)
    python tools/pc_data.py --day 2026-12-02 --out /tmp/pcday     # extract the day's files
    python tools/pc_data.py --remote olympus --no-fetch           # reuse the last fetch (refs/pcdata/tip)
Accounts are lanes (lit / atlas / b25k_2 / rapid ...), never ids. Times are ET. Read-only; never writes the repo's branches.
"""
from __future__ import annotations
try:  # no black console flashes from its git children on Windows (engine/nowindow.py, night-noflash 2026-12-05)
    import os as _nw_os, sys as _nw_sys
    _nw_d = _nw_os.path.dirname(_nw_os.path.abspath(__file__))
    while not _nw_os.path.isfile(_nw_os.path.join(_nw_d, "engine", "nowindow.py")) and _nw_os.path.dirname(_nw_d) != _nw_d:
        _nw_d = _nw_os.path.dirname(_nw_d)
    if _nw_d not in _nw_sys.path:
        _nw_sys.path.append(_nw_d)
    import engine.nowindow  # noqa: F401
except Exception:  # noqa: BLE001
    pass

import argparse
import datetime as dt
import gzip
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
BRANCH = "pc-data"
REF = "refs/pcdata/tip"


def _git(args, cwd, inp=None, timeout=120):
    return subprocess.run(["git", *args], cwd=cwd, input=inp, capture_output=True, timeout=timeout,
                          env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})


def fetch(remote: str = "olympus", cwd: str = ROOT) -> str | None:
    """Shallow fetch of pc-data into REF. Error text or None."""
    r = _git(["fetch", "-q", "--depth", "1", "--no-tags", remote, f"+refs/heads/{BRANCH}:{REF}"], cwd)
    if r.returncode:
        return (r.stderr or b"").decode("utf-8", "replace").strip()[-300:] or "fetch failed"
    return None


def tree(cwd: str = ROOT) -> dict:
    r = _git(["ls-tree", "-r", "-l", REF], cwd)
    out = {}
    for ln in (r.stdout or b"").decode("utf-8", "replace").splitlines():
        meta, _, path = ln.partition("\t")
        parts = meta.split()
        if len(parts) >= 4 and parts[1] == "blob":
            out[path] = int(parts[3]) if parts[3].isdigit() else 0
    return out


def read(path: str, cwd: str = ROOT) -> bytes | None:
    r = _git(["show", f"{REF}:{path}"], cwd)
    if r.returncode:
        return None
    b = r.stdout or b""
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def days(cwd: str = ROOT) -> dict:
    out: dict = {}
    for p, n in tree(cwd).items():
        m = re.match(r"days/(\d{4}-\d{2}-\d{2})/", p)
        if m:
            out[m.group(1)] = out.get(m.group(1), 0) + n
    return dict(sorted(out.items()))


def _rows(b: bytes | None) -> list:
    out = []
    for ln in (b or b"").decode("utf-8", "replace").splitlines():
        try:
            j = json.loads(ln)
        except ValueError:
            continue
        if isinstance(j, dict):
            out.append(j)
    return out


def _hm(t) -> str:
    try:
        return dt.datetime.fromtimestamp(int(float(t)), ET).strftime("%m-%d %H:%M:%S")
    except (TypeError, ValueError, OSError):
        return "?"


def _usd(v) -> str:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "-"
    return f"{'+' if x > 0 else '-' if x < 0 else ''}${abs(x):,.0f}"


def day_text(day: str, cwd: str = ROOT, lines: int = 40, grep: str | None = None) -> str:
    base = f"days/{day}/"
    man = json.loads(read(base + "manifest.json", cwd) or b"{}")
    if not man:
        return f"{day}: not on branch {BRANCH} (python tools/pc_data.py lists the days)"
    rx = re.compile(grep, re.I) if grep else None
    o = [f"== PC data {day}  (made {_hm(man.get('made_t'))} ET{', PARTIAL' if man.get('partial') else ''}; code {man.get('code')}; "
         f"lanes {', '.join(man.get('lanes') or []) or '-'})",
         "files: " + ", ".join(f"{p} {v.get('bytes', 0) // 1024} KB" for p, v in (man.get("files") or {}).items())]
    for k, v in (man.get("withheld") or {}).items():
        o.append(f"  withheld {k}: {v}")
    tr = _rows(read(base + "trades.jsonl.gz", cwd))
    o.append(f"\n-- trades ({len(tr)})")
    for r in tr:
        res = r.get("result") if isinstance(r.get("result"), dict) else {}
        o.append(f"{_hm(r.get('entry_t') or r.get('t'))}  {str(r.get('bot')):8} {str(r.get('acct') or r.get('src')):10} "
                 f"{str(r.get('mode')):5} {str(r.get('side') or r.get('reason')):6} entry {r.get('entry', r.get('entry_px', '-'))} "
                 f"stop {r.get('stop', '-')} tgt {r.get('target', r.get('tp', '-'))} exit {r.get('exit', r.get('exit_px', '-'))} "
                 f"{r.get('exit_kind') or r.get('outcome') or ''} {_usd(r.get('pnl_usd', r.get('usd', res.get('pnl_usd'))))}")
    fl = _rows(read(base + "fills.jsonl.gz", cwd))
    o.append(f"\n-- orders sent + fills ({len(fl)})")
    for r in fl:
        o.append(f"{_hm(r.get('send_t'))}  {str(r.get('lane')):10} {str(r.get('account')):8} {str(r.get('leg')):6} "
                 f"{str(r.get('action') or r.get('order_type')):5} qty {r.get('qty', '-')} want {r.get('intended_px', '-')} "
                 f"fill {r.get('fill_px', '-')} at {_hm(r.get('fill_t')) if r.get('fill_t') else '-'} slip {r.get('slip_ticks', '-')}")
    rk = json.loads(read(base + "risk.json.gz", cwd) or b"{}")
    if rk.get("open_records_now"):
        o.append("\n-- bot records still OPEN at pack time: " + json.dumps(rk["open_records_now"], default=str)[:800])
    legs = {k: v for k, v in (rk.get("adapter_legs_now") or {}).items() if (v or {}).get("legs")}
    if legs:
        o.append("-- adapter legs still open at pack time: " + json.dumps(legs, default=str)[:800])
    for name, title in (("oif.log.gz", "OIF order log (what the bot wrote to NinjaTrader)"),
                        ("botlog.jsonl.gz", "bot risk log"), ("nt_log.txt.gz", "NinjaTrader's own log"),
                        ("server.log.gz", "server log (filtered)")):
        b = read(base + name, cwd)
        if b is None:
            continue
        if name.endswith(".jsonl.gz"):
            ls = [f"{_hm(r.get('t'))}  {r.get('type', '')}: {r.get('text', '')}" for r in sorted(_rows(b), key=lambda r: int(r.get("t") or 0))]
        else:
            ls = b.decode("utf-8", "replace").splitlines()
        if rx:
            ls = [x for x in ls if rx.search(x)]
        o.append(f"\n-- {title}: {len(ls)} lines" + (f" (newest {lines})" if len(ls) > lines else ""))
        o.extend(ls[-lines:])
    bars = {p[len(base):]: n for p, n in tree(cwd).items() if p.startswith(base + "bars/")}
    if bars:
        o.append("\n-- bars: " + ", ".join(f"{p} {n // 1024} KB" for p, n in bars.items()))
    return "\n".join(o)


def extract(day: str, out: str, cwd: str = ROOT) -> int:
    n = 0
    base = f"days/{day}/"
    for p in tree(cwd):
        if p.startswith(base):
            r = _git(["show", f"{REF}:{p}"], cwd)
            if r.returncode:
                continue
            fp = os.path.join(out, *p[len(base):].split("/"))
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            with open(fp, "wb") as fh:
                fh.write(r.stdout)
            n += 1
    return n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python tools/pc_data.py", description="the PC's nightly data (branch pc-data)")
    ap.add_argument("--day")
    ap.add_argument("--file", help="print one file of the day, raw (gunzipped)")
    ap.add_argument("--out", help="extract the day's files into this folder")
    ap.add_argument("--remote", default="olympus")
    ap.add_argument("--repo", default=ROOT, help="the git checkout to fetch into (default this one)")
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--lines", type=int, default=40)
    ap.add_argument("--grep")
    a = ap.parse_args(argv)
    if not a.no_fetch:
        err = fetch(a.remote, a.repo)
        if err:
            print(f"could not fetch {BRANCH} from {a.remote}: {err}")
            return 1
    ds = days(a.repo)
    if not a.day:
        if not ds:
            print(f"branch {BRANCH} has no days yet (the PC sends one after 17:02 ET when flat)")
            return 0
        print(f"{len(ds)} days on {BRANCH}:")
        for d, n in ds.items():
            man = json.loads(read(f"days/{d}/manifest.json", a.repo) or b"{}")
            c = man.get("counts") or {}
            w = man.get("withheld") or {}
            print(f"  {d}  {n / 1e6:5.2f} MB  trades {c.get('trades', '-')}  orders {c.get('fills', '-')}  "
                  f"bot log {c.get('botlog', '-')}{'  withheld: ' + ', '.join(w) if w else ''}")
        return 0
    day = a.day if a.day != "last" else (list(ds)[-1] if ds else "")
    if a.file:
        b = read(f"days/{day}/{a.file}", a.repo)
        if b is None:
            print(f"no {a.file} for {day}")
            return 1
        sys.stdout.write(b.decode("utf-8", "replace"))
        return 0
    if a.out:
        n = extract(day, a.out, a.repo)
        print(f"{n} files -> {a.out}")
        return 0 if n else 1
    print(day_text(day, a.repo, a.lines, a.grep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
