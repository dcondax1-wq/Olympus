"""PC dock day -> cloud data/ (e5-datapath 2026-12-02). The PC's nightly branch pc-data (engine/pc_dock.py) must be importable by
tools/data_pull.py (gather -> import_bars): its manifest carries every bars file's row count and the chart contract per root, and the
reader refuses (fails closed) a day whose chart contract is unknown or not the roll file's anchor. Offline, synthetic bars.

  python -X utf8 -m tests.test_pc_dock_bars        # ~3 s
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
sys.path.insert(0, ROOT)

import pandas as pd  # noqa: E402

from engine import pc_dock as D  # noqa: E402
from tools import data_pull as P  # noqa: E402

ET = ZoneInfo("America/New_York")
DAY = "2026-12-02"
RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def frame(tf_min: int) -> pd.DataFrame:
    lo = int(dt.datetime.combine(dt.date.fromisoformat(DAY) - dt.timedelta(days=1), dt.time(18, 0), ET).timestamp())
    t = list(range(lo, lo + 23 * 3600, tf_min * 60))
    px = [21000.0 + (i % 40) * 0.25 for i in range(len(t))]
    return pd.DataFrame({"time": t, "open": px, "high": [p + 1 for p in px], "low": [p - 1 for p in px], "close": px,
                         "volume": [10.0] * len(t)})


def nt_folder(tmp, contract: str | None) -> str:
    nt = os.path.join(tmp, "nt")
    fd = os.path.join(nt, "le_feed")
    os.makedirs(fd, exist_ok=True)
    if contract:
        with open(os.path.join(fd, "MNQ_instrument.txt"), "w", encoding="utf-8") as fh:
            fh.write(contract + "\n")
    return nt


def data_dir(tmp) -> str:
    d = os.path.join(tmp, "data")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "NQ_rolls.json"), "w", encoding="utf-8") as fh:
        json.dump({"sym": "NQ", "anchor": "NQZ26", "rolls": []}, fh)
    return d


def pack(tmp, contract, name):
    frames = {("MNQ", "1m"): frame(1), ("MNQ", "5m"): frame(5)}
    root = os.path.join(tmp, "pc")
    os.makedirs(root, exist_ok=True)
    now = int(dt.datetime.combine(dt.date.fromisoformat(DAY), dt.time(17, 40), ET).timestamp())
    files = D.build_day(DAY, root=root, folder=nt_folder(os.path.join(tmp, name), contract), now=now, frames=frames,
                        work=os.path.join(tmp, name, "w"))
    out = os.path.join(tmp, name, "pc_days")
    D.write_local(DAY, files, out)
    return out, json.loads(files["manifest.json"])


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="dockbars_")
    try:
        dd = data_dir(tmp)
        out, man = pack(tmp, "MNQ 12-26", "ok")
        f1 = (man.get("files") or {}).get("bars/MNQ_1m.csv.gz") or {}
        check("a. dock manifest: every bars file has its row count (+ first / last bar)", f1.get("rows") == 23 * 60
              and f1.get("first") and f1.get("last"), f1)
        check("a. dock manifest: the chart contract per root (MNQ 12-26)", (man.get("chart") or {}).get("MNQ") == "MNQ 12-26",
              man.get("chart"))
        check("a. dock manifest: a finished day is not partial", man.get("partial") is False, man.get("partial"))
        check("b. data_pull.complete_days reads the dock day", P.complete_days(out) == [DAY], P.complete_days(out))
        F, notes = P.gather(out, "NQ", data_dir=dd)
        check("b. data_pull.gather: the dock day's MNQ 1m + 5m bars come through (NQ else MNQ)",
              len(F["1m"]) == 23 * 60 and len(F["5m"]) == 23 * 12, (len(F["1m"]), len(F["5m"]), notes))
        # an old dock day (no rows, no chart): rows read from the file, the unknown contract refused (fails closed at the roll)
        mp = os.path.join(out, DAY, "manifest.json")
        old = json.load(open(mp, encoding="utf-8"))
        for v in old["files"].values():
            for k in ("rows", "first", "last"):
                v.pop(k, None)
        old.pop("chart", None)
        json.dump(old, open(mp, "w", encoding="utf-8"))
        F, notes = P.gather(out, "NQ", data_dir=dd)
        check("c. a manifest without the chart contract: nothing imported, said why", not len(F["1m"]) and not len(F["5m"])
              and any("contract" in n for n in notes), notes)
        out2, _m = pack(tmp, "MNQ 03-27", "roll")
        F, notes = P.gather(out2, "NQ", data_dir=dd)
        check("c. a chart on the next contract (03-27 vs anchor Z26): refused with the roll fix", not len(F["1m"])
              and any("record the roll" in n for n in notes), notes)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
