"""Retention for the order-flow recorder's disk use (day-pcdisk 2026-12-01; owner's PC had 1.5 GB free, 315 tick days stored).

What grows (all written by engine/tickrec.py + ninjatrader/LE_TickRec.cs, none of it read by the bot or any strategy):
  data/ticks/<day>.parquet|.csv.gz   NQ + ES trades, ~25 MB a day (both roots), kept forever before this
  data/depth/<day>.parquet|.csv.gz   top-10 book snapshots, NQ only (research / paper bot read the day they need)
  <NinjaTrader>/le_ticks/*.csv       raw recorder files (tickrec.ingest deletes them after 7 days once stored)
  <NinjaTrader>/le_ticks/depth/*.csv raw depth files (same)
The readers (checked 2026-12-01): research/orderflow/of_study.py, of_battery.py, engine/ofsum.py, engine/of_paper.py read NQ / MNQ
rows ONLY (x[x.root == "NQ"], ofsum.pick_root). ES rows are never read.

What this does (nightly, from engine/self_heal.fix_disk; also `python -X utf8 -m engine.tick_retention [--apply]`):
  1. COMPACT  a tick day older than 3 days is rewritten with the NQ / MNQ rows only (zstd when pyarrow can) = about half the bytes;
              same file name, same columns, same file mtime (so engine/ofsum does not think the day changed and rebuild it).
  2. DEPTH    a depth day older than 60 days goes (its 5-minute summary lives in logs/datapipe/days and on the cloud).
  3. CAP      a tick day older than CAP_DAYS (400) goes; with the disk still under EMERGENCY_GB after steps 1-2 and 4, the oldest
              days beyond LOW_CAP_DAYS (270) go, oldest first, until the target is met. The newest MIN_KEEP (70) days are never removed
              (the order-flow study needs 60).
  4. RAW      with the disk low: a raw recorder csv older than 2 days whose day is already stored (stored file newer than the raw one).
Never: data/ticks / data/depth of the last 3 days (today's still arrives), anything outside those folders, data/*.json state,
accounts, NinjaTrader db / workspaces / templates, logs. Only when not trading (the caller) and the bot is flat (the caller).
Read-only towards the bot: imports no trading module. Soft: every failure is one line in the result, never an exception."""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import shutil
import time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GB = 1024 ** 3
KEEP_ROOTS = ("NQ", "MNQ")
COMPACT_AFTER_DAYS = 3
DEPTH_KEEP_DAYS = 60
CAP_DAYS = 400
LOW_CAP_DAYS = 365                       # owner 2026-11-30: keep a full year of NQ ticks (POSEIDON) unless the drive is red
MIN_KEEP = 70
EMERGENCY_GB = 2.5                       # deletions only below the red line (self_heal DISK_RED_GB 2.0 + margin)
RAW_LOW_DAYS = 2
MIN_FREE_TO_COMPACT_GB = 0.25            # a rewrite needs room for one day file (~25 MB) beside the old one
EST_COMPACT_SAVE = 0.45                  # the dry run's guess: ES rows + zstd (measured on the first real run, then in state)
_DAY = re.compile(r"(\d{4}-\d{2}-\d{2})\.(parquet|csv\.gz)$")
_RAW = re.compile(r"^(?:bf_)?([A-Za-z]+)_(\d{4}-\d{2}-\d{2})\.csv$")


def _day_age(day: str, now: float) -> int:
    today = dt.datetime.fromtimestamp(now, ET).date()
    return (today - dt.date.fromisoformat(day)).days


def _size(p: str) -> int:
    try:
        return os.path.getsize(p)
    except OSError:
        return 0


def _sig(p: str) -> str:
    try:
        return "%d:%d" % (os.path.getsize(p), int(os.path.getmtime(p)))
    except OSError:
        return ""


def _jread(p: str, default):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _jwrite(p: str, obj) -> None:
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(obj, fh)
        from . import fsutil
        fsutil.replace(p + ".tmp", p)
    except Exception:  # noqa: BLE001
        pass


def day_files(folder: str) -> list:
    """[(day, path)] oldest first; a day with both formats lists both."""
    out = []
    for p in glob.glob(os.path.join(folder, "*")):
        m = _DAY.search(os.path.basename(p))
        if m and os.path.isfile(p) and os.path.basename(p) == m.group(0):
            out.append((m.group(1), p))
    return sorted(out)


def _has_pyarrow() -> bool:
    try:
        import pyarrow  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def _free_gb(path: str):
    try:
        return shutil.disk_usage(path).free / GB
    except OSError:
        return None


def compact_day(path: str, keep_roots=KEEP_ROOTS) -> dict:
    """Rewrite one day file with only the kept roots (same name, same mtime). {"ok", "before", "after", "dropped", "roots"}.
    A file with no kept-root row, no pandas, or any read problem is left exactly as it is."""
    out = {"ok": False, "before": _size(path), "after": _size(path), "dropped": 0, "roots": []}
    try:
        import pandas as pd
        is_pq = path.endswith(".parquet")
        x = pd.read_parquet(path) if is_pq else pd.read_csv(path)
        if "root" not in x.columns:
            out["why"] = "no root column"
            return out
        keep = x[x["root"].astype(str).isin(keep_roots)]
        out["roots"] = sorted(set(keep["root"].astype(str)))
        if not len(keep):
            out["why"] = "no NQ rows: left alone"
            return out
        out["dropped"] = int(len(x) - len(keep))
        keep = keep.reset_index(drop=True)
        tmp = path + ".cmp.tmp"
        if is_pq:
            try:
                keep.to_parquet(tmp, index=False, compression="zstd", compression_level=9)
            except Exception:  # noqa: BLE001
                keep.to_parquet(tmp, index=False)
        else:
            keep.to_csv(tmp, index=False, compression="gzip")
        back = pd.read_parquet(tmp) if is_pq else pd.read_csv(tmp, compression="gzip")
        if len(back) != len(keep):                      # a half-written file never replaces the day
            os.remove(tmp)
            out["why"] = "check read failed"
            return out
        st = os.stat(path)
        os.utime(tmp, (st.st_atime, st.st_mtime))       # same mtime: engine/ofsum's stale check must not see a change
        from . import fsutil
        fsutil.replace(tmp, path)
        out.update(ok=True, after=_size(path))
    except Exception as e:  # noqa: BLE001
        out["why"] = f"{e.__class__.__name__}: {str(e)[:80]}"
        try:
            os.remove(path + ".cmp.tmp")
        except OSError:
            pass
    return out


def plan(root: str = ROOT, now: float | None = None, nt: str | None = None, free_gb: float | None = None,
         cap_days: int = CAP_DAYS, low_cap_days: int = LOW_CAP_DAYS) -> list:
    """[(kind, path, bytes)] in the order they are done. kind: compact | depth | cap | cap_low | raw. No file is touched."""
    now = time.time() if now is None else now
    tdir, ddir = os.path.join(root, "data", "ticks"), os.path.join(root, "data", "depth")
    man = _jread(os.path.join(tdir, "_compact.json"), {})
    out = []
    ticks = day_files(tdir)
    days_sorted = sorted({d for d, _ in ticks})
    protected = set(days_sorted[-MIN_KEEP:])
    for d, p in ticks:
        if d in protected or _day_age(d, now) <= cap_days:
            continue
        out.append(("cap", p, _size(p)))
    gone = {p for k, p, _ in out}
    for d, p in ticks:
        if p in gone or _day_age(d, now) <= COMPACT_AFTER_DAYS or man.get(d) == _sig(p):
            continue
        out.append(("compact", p, int(_size(p) * EST_COMPACT_SAVE)))
    for d, p in day_files(ddir):
        if _day_age(d, now) > DEPTH_KEEP_DAYS:
            out.append(("depth", p, _size(p)))
    low = free_gb is not None and free_gb < EMERGENCY_GB
    if low:
        have = sum(b for k, _p, b in out)
        need = (EMERGENCY_GB - free_gb) * GB
        if have < need:                                  # emergency: the oldest days beyond low_cap_days, only as many as it takes
            for d, p in ticks:
                if have >= need:
                    break
                if d in protected or p in gone or _day_age(d, now) <= low_cap_days:
                    continue
                out.append(("cap_low", p, _size(p)))
                have += _size(p)
        for kind, base in (("raw", os.path.join(nt or "", "le_ticks")), ("raw", os.path.join(nt or "", "le_ticks", "depth"))):
            if not nt or not os.path.isdir(base):
                continue
            stored = tdir if base.endswith("le_ticks") else ddir
            for f in glob.glob(os.path.join(base, "*.csv")):
                m = _RAW.match(os.path.basename(f))
                if not m or _day_age(m.group(2), now) <= RAW_LOW_DAYS:
                    continue
                sp = [q for dd, q in day_files(stored) if dd == m.group(2)]
                try:
                    if sp and max(os.path.getmtime(q) for q in sp) >= os.path.getmtime(f):
                        out.append((kind, f, _size(f)))
                except OSError:
                    pass
    return out


def run(root: str = ROOT, now: float | None = None, nt: str | None = None, apply: bool = False, free_gb: float | None = None,
        cap_days: int = CAP_DAYS, low_cap_days: int = LOW_CAP_DAYS) -> dict:
    """{"n", "bytes", "kinds": {kind: bytes}, "errors", "apply", "lines"}: bytes = freed (a dry run: the estimate). Never raises."""
    now = time.time() if now is None else now
    res = {"n": 0, "bytes": 0, "kinds": {}, "errors": 0, "apply": apply, "compacted": 0, "lines": []}
    try:
        free = _free_gb(root) if free_gb is None else free_gb
        items = plan(root, now, nt, free, cap_days, low_cap_days)
        tdir = os.path.join(root, "data", "ticks")
        man_p, roots_p = os.path.join(tdir, "_compact.json"), os.path.join(tdir, "_roots.json")
        man, cache = _jread(man_p, {}), _jread(roots_p, {})
        for kind, p, est in items:
            got = est
            if apply:
                try:
                    if kind == "compact":
                        f = _free_gb(root)
                        if f is not None and f < MIN_FREE_TO_COMPACT_GB:
                            res["lines"].append("compact skipped: the disk has no room to rewrite a day")
                            continue
                        r = compact_day(p)
                        if not r["ok"]:
                            if r.get("why", "").startswith("no NQ"):
                                man[_DAY.search(os.path.basename(p)).group(1)] = _sig(p)     # do not look again
                            else:
                                res["errors"] += 1
                            continue
                        d = _DAY.search(os.path.basename(p)).group(1)
                        man[d] = _sig(p)
                        cache[d] = {"sig": _sig(p), "roots": r["roots"]}           # engine/tickrec.nq_days reads this cache
                        got = max(0, r["before"] - r["after"])
                        res["compacted"] += 1
                    else:
                        os.remove(p)
                        m = _DAY.search(os.path.basename(p))
                        if m and kind in ("cap", "cap_low"):
                            man.pop(m.group(1), None)
                            cache.pop(m.group(1), None)
                except OSError:
                    res["errors"] += 1
                    continue
            res["n"] += 1
            res["bytes"] += got
            res["kinds"][kind] = res["kinds"].get(kind, 0) + got
        if apply and items:
            _jwrite(man_p, man)
            _jwrite(roots_p, cache)
    except Exception as e:  # noqa: BLE001
        res["errors"] += 1
        res["lines"].append(f"tick retention failed softly ({e.__class__.__name__}: {str(e)[:80]})")
    return res


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Order-flow tick / depth retention (dry run unless --apply).")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--nt", default=None, help="NinjaTrader 8 folder (for the raw le_ticks files; low disk only)")
    a = ap.parse_args(argv)
    nt = a.nt
    if nt is None:
        try:
            from . import self_heal
            nt = self_heal.nt_folder()
        except Exception:  # noqa: BLE001
            nt = None
    r = run(ROOT, nt=nt, apply=a.apply)
    print(("freed " if a.apply else "would free ") + f"{r['bytes'] / GB:.2f} GB in {r['n']} file(s): "
          + ", ".join(f"{k} {v / GB:.2f}" for k, v in sorted(r["kinds"].items())) + (f" ({r['errors']} error(s))" if r["errors"] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
