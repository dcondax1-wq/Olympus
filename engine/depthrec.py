r"""Order-book recorder, Python side (day-wsbrain 2026-12-07): switch, ingest and the nightly summary of ninjatrader/LE_DepthRec.cs.

The book (who is resting where, and who pulls it as price comes) is the one input the bot has never had. NinjaTrader keeps no depth
history, so it is forward only: every day recorded is a day the research can use later.

  python -m engine.depthrec enable          data/depthrec.json + le_depth\enabled.txt + le_depth\instruments.txt (NQ front contract)
  python -m engine.depthrec disable
  python -m engine.depthrec install         copy LE_DepthRec.cs into NinjaTrader's AddOns (outside 01:50-16:00 ET weekdays, flat)
  python -m engine.depthrec ingest          le_depth\NQ_<day>.csv -> data/depth/NQ_<day>.parquet (raw deleted RAW_KEEP_DAYS later)
  python -m engine.depthrec summary [--day YYYY-MM-DD]   -> data/depth_summary/<day>.json + data/depth_summary.json (latest)
  python -m engine.depthrec nightly         ingest + summary of every stored day not summarized yet (the brain's night job runs it)
  python -m engine.depthrec status | selftest

Summary per ET day (plain numbers, display / research only):
  sessions  asia 18:00-02:00 (from the day before), london 02:00-09:30, ny 09:30-16:00: median top-5 bid / ask size, book imbalance
            (bid5 - ask5) / (bid5 + ask5), median top-5 depth, contracts added / removed in the top 10 (LE_DepthRec flow columns;
            a removal is a cancel OR a fill: with the day's NQ ticks the traded volume is shown next to it), rows.
  thin      the overnight top-5 depth against the median of the last 20 summarized days: < 0.75 "thin", > 1.33 "thick".
  levels    the levels LIT hunts (prior RTH high / low, Asia 20:00-00:00 high / low, London 02:00-05:00 high / low, overnight
            18:00-09:30 high / low), each from the recorded book's own price path. At the FIRST touch after the level is known:
            the size resting AT the level in the 60 s before (max, first, last seen in the top 10) -> "pulled" (last < half of
            the max, max >= 10 lots), "stacked" (last >= 1.5 x first and >= 20 lots), "held", or "unseen" (never inside the top
            10 before the touch); + the contracts removed / added on that side in the 30 s before.
Nothing here is a trade signal; nothing in the bot imports this module (tests.test_wsbrain checks). DISK: data/depth parquet ~10 MB
a day (engine/tick_retention deletes depth days after 60 days); raw le_depth CSVs ~50 MB a day, kept RAW_KEEP_DAYS; the add-on itself
writes nothing under 10 GB free, and `enable` / `ingest` pause it (flag removed, "paused" in data/depthrec.json) under
MIN_FREE_GB and resume it above RESUME_FREE_GB.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import shutil
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from engine import fsutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
CFG_PATH = os.path.join(ROOT, "data", "depthrec.json")
SUM_DIR = os.path.join(ROOT, "data", "depth_summary")
SUM_LATEST = os.path.join(ROOT, "data", "depth_summary.json")
REC_DIR = "le_depth"
RAW_KEEP_DAYS = 2
MIN_FREE_GB = 12.0
RESUME_FREE_GB = 15.0
DAY_CAP_MB = 150            # night-1215-ofdata: LE_DepthRec stops a day's raw file at this size (le_depth\daycap_mb.txt, 5..2000)
TICK = 0.25
FLOW = ["ba", "br", "aa", "ar", "ne", "k"]
SESSIONS = (("asia", -6 * 60, 2 * 60), ("london", 2 * 60, 9 * 60 + 30), ("ny", 9 * 60 + 30, 16 * 60))   # minutes from ET midnight


# ------------------------------------------------------------------------------------------------------------ switch
def _cfg() -> dict:
    try:
        with open(CFG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def _write_cfg(cfg: dict) -> None:
    os.makedirs(os.path.dirname(CFG_PATH), exist_ok=True)
    with open(CFG_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=1)
    fsutil.replace(CFG_PATH + ".tmp", CFG_PATH)


def nt_dir() -> str | None:
    from engine import tickrec
    return tickrec.nt_dir()


def free_gb(path: str | None) -> float | None:
    o = os.environ.get("OLYMPUS_DEPTH_FREE_GB")
    if o:
        try:
            return float(o)
        except ValueError:
            pass
    try:
        return shutil.disk_usage(path).free / 1024 ** 3 if path and os.path.exists(path) else None
    except OSError:
        return None


def front(today: dt.date | None = None) -> str:
    from engine import tickrec
    return tickrec.front_names(["NQ"], today)[0]


def apply_switch(nd: str | None = None, today: dt.date | None = None) -> dict:
    """Make le_depth\\ match data/depthrec.json: flag + instruments (rolled) while enabled and the disk has room; else no flag."""
    nd = nd or nt_dir()
    cfg = _cfg()
    want = bool(cfg.get("enabled"))
    out = {"enabled": want, "nt_dir": nd}
    if not nd:
        out["why"] = "no NinjaTrader folder here"
        return out
    rd = os.path.join(nd, REC_DIR)
    flag = os.path.join(rd, "enabled.txt")
    g = free_gb(nd)
    paused = bool(cfg.get("paused"))
    if g is not None and g < MIN_FREE_GB:
        paused = True
    elif g is None or g > RESUME_FREE_GB:
        paused = False
    if paused != bool(cfg.get("paused")):
        cfg["paused"] = paused
        _write_cfg(cfg)
    out.update({"free_gb": None if g is None else round(g, 1), "paused": paused})
    try:
        if want and not paused:
            os.makedirs(rd, exist_ok=True)
            name = front(today)
            p = os.path.join(rd, "instruments.txt")
            try:
                cur = open(p, encoding="utf-8").read().strip()
            except OSError:
                cur = ""
            if cur != name:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(name + "\n")
            cap = str(max(5, min(2000, int(cfg.get("day_cap_mb") or DAY_CAP_MB))))   # night-1215-ofdata: the day budget
            cp = os.path.join(rd, "daycap_mb.txt")
            try:
                old = open(cp, encoding="utf-8").read().strip()
            except OSError:
                old = ""
            if old != cap:
                with open(cp, "w", encoding="utf-8") as f:
                    f.write(cap + "\n")
            out["day_cap_mb"] = int(cap)
            if not os.path.exists(flag):
                with open(flag, "w", encoding="utf-8") as f:
                    f.write("on " + dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds") + "\n")
            out["instrument"] = name
        elif os.path.exists(flag):
            os.remove(flag)
    except OSError as e:
        out["why"] = str(e)[:80]
    out["flag"] = os.path.exists(flag)
    return out


def set_enabled(on: bool) -> dict:
    cfg = _cfg()
    cfg["enabled"] = bool(on)
    cfg["changed"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    _write_cfg(cfg)
    return apply_switch()


def install(now=None) -> dict:
    """Put LE_DepthRec.cs into NinjaTrader's AddOns (engine/ns_sync.install rules: never 01:50-16:00 ET on a weekday, only flat)."""
    from engine import ns_sync
    nd = nt_dir()
    if not nd:
        return {"ok": False, "why": "no NinjaTrader folder here"}

    def flat():
        try:
            from engine.autoupdate import files_flat_reason
            return files_flat_reason(ROOT, time.time() if now is None else now)
        except Exception as e:  # noqa: BLE001
            return f"flat check failed: {e.__class__.__name__}"
    return ns_sync.install(ROOT, nd, "LE_DepthRec.cs", now, flat=flat)


def recorder_status(nd: str | None = None) -> dict:
    nd = nd or nt_dir()
    try:
        line = open(os.path.join(nd, REC_DIR, "le_depthrec_status.txt"), encoding="utf-8").read().strip()
    except Exception:  # noqa: BLE001
        return {}
    out = {"t": line.split(",")[0]}
    for part in line.split(",")[1:]:
        if "=" in part:
            k, v = part.split("=", 1)
            out[k] = v
    return out


# ------------------------------------------------------------------------------------------------------------ ingest
def read_csv(path: str) -> pd.DataFrame:
    """One le_depth\\<ROOT>_<day>.csv: the 42 LE_TickRec depth columns + the flow columns (a torn last line is dropped)."""
    from engine import tickrec
    base = tickrec.read_depth_csv(path)
    x = pd.read_csv(path, on_bad_lines="skip", usecols=lambda c: c in ["t_ms"] + FLOW)
    x = x.apply(pd.to_numeric, errors="coerce").dropna(subset=["t_ms"])
    x["t_ms"] = x["t_ms"].astype(np.int64)
    for c in FLOW:
        x[c] = x[c].fillna(0).astype(np.int64) if c in x.columns else 0
    x = x.drop_duplicates("t_ms", keep="last")
    out = base.merge(x[["t_ms"] + FLOW], on="t_ms", how="left")
    for c in FLOW:
        out[c] = out[c].fillna(0).astype(np.int64)
    return out


def ingest(nd: str | None = None, today: str | None = None) -> dict:
    """le_depth\\*.csv -> data/depth/<ROOT>_<day>.parquet (the store engine.tickrec.read_depth / engine.ofsum read). Never raises."""
    from engine import tickrec
    try:
        nd = nd or nt_dir()
        if not nd:
            return {"ok": False, "why": "no NinjaTrader folder"}
        sw = apply_switch(nd)
        fs = sorted(glob.glob(os.path.join(nd, REC_DIR, "*_????-??-??.csv")))
        man_p = os.path.join(os.path.dirname(CFG_PATH), "depthrec_ingested.json")
        try:
            man = json.load(open(man_p, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            man = {}
        today = today or tickrec._et_today()
        n, rows, removed = 0, 0, []
        os.makedirs(tickrec.DEPTH_DIR, exist_ok=True)
        for f in fs:
            b = os.path.basename(f)
            root, day = b[:-15], b[-14:-4]
            try:
                sig = "%d:%d" % (os.path.getsize(f), int(os.path.getmtime(f)))
            except OSError:
                continue
            if man.get(b) != sig:
                try:
                    x = read_csv(f)
                    p = tickrec.depth_path(day, root)
                    if p.endswith(".parquet"):
                        x.to_parquet(p + ".tmp", index=False)
                    else:
                        x.to_csv(p + ".tmp", index=False, compression="gzip")
                    fsutil.replace(p + ".tmp", p)
                    man[b] = sig
                    n += 1
                    rows += len(x)
                except Exception as e:  # noqa: BLE001
                    print("depthrec: skip", b, e)
                    continue
            try:
                if man.get(b) == sig and (dt.date.fromisoformat(today) - dt.date.fromisoformat(day)).days > RAW_KEEP_DAYS:
                    os.remove(f)
                    man.pop(b, None)
                    removed.append(b)
            except (OSError, ValueError):
                pass
        os.makedirs(os.path.dirname(man_p), exist_ok=True)
        with open(man_p + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(man, fh)
        fsutil.replace(man_p + ".tmp", man_p)
        return {"ok": True, "files": n, "rows": rows, "removed_raw": removed, "switch": sw}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:80]}"}


# ------------------------------------------------------------------------------------------------------------ summary
def _et_min(t_ms: np.ndarray, day: str) -> np.ndarray:
    """Minutes from ET midnight of `day` (negative = the evening before)."""
    mid = pd.Timestamp(day, tz=ET).value // 1_000_000
    return (np.asarray(t_ms, np.int64) - mid) / 60_000.0


def _load(day: str, root: str = "NQ") -> pd.DataFrame | None:
    from engine import tickrec
    x = tickrec.read_depth(day, root)
    if x is None or not len(x):
        return None
    x = x.copy()
    for c in FLOW:
        if c not in x.columns:
            x[c] = 0
    return x


def _book(x: pd.DataFrame) -> pd.DataFrame:
    """Per row: bid5, ask5 (top-5 sizes), best bid / ask price."""
    bs = x[[f"bs{k}" for k in range(1, 6)]].clip(lower=0).sum(axis=1)
    as_ = x[[f"as{k}" for k in range(1, 6)]].clip(lower=0).sum(axis=1)
    ask = x["bp"] + x["ad1"].where(x["ad1"] >= 0, 1) * TICK
    return pd.DataFrame({"t_ms": x.t_ms.values, "bid5": bs.values, "ask5": as_.values, "bid": x.bp.values, "ask": ask.values})


def size_at(x_row: pd.Series, price: float) -> int | None:
    """Size resting at `price` in one snapshot (None = the price is outside the recorded top 10)."""
    bp = float(x_row["bp"])
    for side, d, s in (("b", "bd", "bs"), ("a", "ad", "as")):
        for k in range(1, 11):
            off = int(x_row[f"{d}{k}"])
            if off < 0:
                continue
            px = bp - off * TICK if side == "b" else bp + off * TICK
            if abs(px - price) < TICK / 2:
                return int(x_row[f"{s}{k}"])
    return None


def _levels(prev: pd.DataFrame | None, cur: pd.DataFrame, day: str) -> list:
    """(name, price, known-from minute, side 'hi' | 'lo') from the recorded price path (best bid / ask), all known before use."""
    both = pd.concat([p for p in (prev, cur) if p is not None], ignore_index=True)
    bk = _book(both)
    m = _et_min(bk.t_ms.values, day)
    out = []

    def hl(name, a, b, known):
        sel = (m >= a) & (m < b)
        if sel.sum() >= 5:
            out.append((name + " high", float(bk.ask[sel].max()), known, "hi"))
            out.append((name + " low", float(bk.bid[sel].min()), known, "lo"))
    hl("prior NY", -24 * 60 + 9 * 60 + 30, -24 * 60 + 16 * 60, -6 * 60)
    hl("Asia", -4 * 60, 0, 0)
    hl("London", 2 * 60, 5 * 60, 5 * 60)
    hl("overnight", -6 * 60, 9 * 60 + 30, 9 * 60 + 30)
    return out


def level_reads(x: pd.DataFrame, levels: list, day: str) -> list:
    bk = _book(x)
    m = _et_min(bk.t_ms.values, day)
    out = []
    for name, px, known, side in levels:
        after = m >= known
        hit = after & ((bk.ask.values >= px) if side == "hi" else (bk.bid.values <= px))
        row = {"name": name, "price": round(px, 2), "touched": bool(hit.any())}
        if not hit.any():
            out.append(row)
            continue
        i = int(np.argmax(hit))
        t = int(bk.t_ms.iloc[i])
        row["t"] = pd.Timestamp(t, unit="ms", tz="UTC").tz_convert(ET).strftime("%H:%M:%S")
        win = x[(x.t_ms >= t - 60_000) & (x.t_ms <= t - 2_000)]
        sizes = [s for s in (size_at(r, px) for _, r in win.iterrows()) if s is not None]
        f30 = x[(x.t_ms >= t - 30_000) & (x.t_ms < t)]
        if side == "hi":
            row.update({"removed_30s": int(f30.ar.sum()), "added_30s": int(f30.aa.sum())})
        else:
            row.update({"removed_30s": int(f30.br.sum()), "added_30s": int(f30.ba.sum())})
        if not sizes:
            row["read"] = "unseen"
        else:
            mx, first, last = max(sizes), sizes[0], sizes[-1]
            row.update({"max": mx, "first": first, "last": last})
            if mx >= 10 and last < 0.5 * mx:
                row["read"] = "pulled"
            elif last >= 20 and last >= 1.5 * max(first, 1):
                row["read"] = "stacked"
            else:
                row["read"] = "held"
        out.append(row)
    return out


def _prev_days(day: str, n: int = 20) -> list:
    fs = sorted(glob.glob(os.path.join(SUM_DIR, "????-??-??.json")))
    return [f for f in fs if os.path.basename(f)[:10] < day][-n:]


def _traded(day: str) -> dict:
    """NQ volume bought / sold per session from the tick store (None when the day has no ticks)."""
    try:
        from engine import tickrec
        t = tickrec.read_day(day)
        if t is None or not len(t):
            return {}
        t = t[t.root == "NQ"]
        mm = _et_min(t.t_ns.values // 1_000_000, day)
        out = {}
        for name, a, b in SESSIONS:
            s = t[(mm >= a) & (mm < b)]
            out[name] = {"bought": int(s["size"][s.side > 0].sum()), "sold": int(s["size"][s.side < 0].sum())}
        return out
    except Exception:  # noqa: BLE001
        return {}


def summarize(day: str, root: str = "NQ") -> dict | None:
    """The day's book summary (see the module doc) or None when the day has no stored book."""
    cur = _load(day, root)
    if cur is None:
        return None
    prev_day = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
    prev = _load(prev_day, root)
    both = pd.concat([p for p in (prev, cur) if p is not None], ignore_index=True)
    bk = _book(both)
    m = _et_min(bk.t_ms.values, day)
    traded = _traded(day)
    ses = {}
    for name, a, b in SESSIONS:
        sel = (m >= a) & (m < b)
        if sel.sum() < 20:
            continue
        s = bk[sel]
        tot = (s.bid5 + s.ask5).replace(0, np.nan)
        fl = both[sel]
        ses[name] = {"rows": int(sel.sum()), "bid5": float(s.bid5.median()), "ask5": float(s.ask5.median()),
                     "depth5": float((s.bid5 + s.ask5).median()),
                     "imb": round(float(((s.bid5 - s.ask5) / tot).mean()), 3),
                     "added": int(fl.ba.sum() + fl.aa.sum()), "removed": int(fl.br.sum() + fl.ar.sum())}
        if name in traded:
            ses[name]["traded"] = traded[name]["bought"] + traded[name]["sold"]
    on_sel = (m >= -6 * 60) & (m < 9 * 60 + 30)
    on_depth = float((bk.bid5 + bk.ask5)[on_sel].median()) if on_sel.sum() >= 20 else None
    hist = []
    for f in _prev_days(day):
        try:
            v = json.load(open(f, encoding="utf-8")).get("overnight_depth5")
            if v:
                hist.append(float(v))
        except Exception:  # noqa: BLE001
            pass
    ratio = round(on_depth / float(np.median(hist)), 2) if on_depth and len(hist) >= 5 else None
    thin = None if ratio is None else ("thin" if ratio < 0.75 else "thick" if ratio > 1.33 else "normal")
    lv = level_reads(cur, _levels(prev, cur, day), day)
    return {"day": day, "root": root, "rows": int(len(cur)), "sessions": ses, "overnight_depth5": on_depth,
            "thin_ratio": ratio, "thin": thin, "thin_days": len(hist), "levels": lv,
            "pulled": sum(1 for x in lv if x.get("read") == "pulled"), "stacked": sum(1 for x in lv if x.get("read") == "stacked"),
            "note": "display / research only; a removal is a cancel or a fill (traded = the day's NQ ticks)",
            "made": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}


def write_summary(day: str) -> dict | None:
    s = summarize(day)
    if s is None:
        return None
    os.makedirs(SUM_DIR, exist_ok=True)
    p = os.path.join(SUM_DIR, day + ".json")
    for path in (p, SUM_LATEST):
        if path == SUM_LATEST:
            try:
                old = json.load(open(SUM_LATEST, encoding="utf-8"))
                if str(old.get("day") or "") > day:
                    continue                                   # an older day re-summarized never replaces the newest
            except Exception:  # noqa: BLE001
                pass
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(s, f, default=str)
        fsutil.replace(path + ".tmp", path)
    return s


def nightly(nd: str | None = None) -> dict:
    """ingest + a summary for every stored NQ book day (not today) that has none yet. Never raises."""
    from engine import tickrec
    try:
        ing = ingest(nd)
        today = tickrec._et_today()
        days = sorted(os.path.basename(f)[3:13] for f in glob.glob(os.path.join(tickrec.DEPTH_DIR, "NQ_????-??-??.*")))
        done = []
        for d in days:
            if d < today and not os.path.exists(os.path.join(SUM_DIR, d + ".json")):
                if write_summary(d):
                    done.append(d)
        return {"ok": True, "ingest": ing, "summarized": done}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:80]}"}


def latest() -> dict | None:
    try:
        return json.load(open(SUM_LATEST, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def status() -> dict:
    from engine import tickrec
    nd = nt_dir()
    days = sorted(os.path.basename(f)[3:13] for f in glob.glob(os.path.join(tickrec.DEPTH_DIR, "NQ_????-??-??.*")))
    mb = 0.0
    fs = sorted(glob.glob(os.path.join(tickrec.DEPTH_DIR, "NQ_????-??-??.*")))[-5:]
    if fs:
        mb = round(sum(os.path.getsize(f) for f in fs) / len(fs) / 1e6, 1)
    return {"config": _cfg(), "nt_dir": nd, "recorder": recorder_status(nd) if nd else {}, "book_days": len(days),
            "last_day": days[-1] if days else None, "stored_mb_per_day": mb, "latest_summary": (latest() or {}).get("day")}


def selftest() -> bool:
    row = pd.Series({"bp": 100.0, **{f"bd{k}": k - 1 for k in range(1, 11)}, **{f"bs{k}": 10 * k for k in range(1, 11)},
                     **{f"ad{k}": k for k in range(1, 11)}, **{f"as{k}": 5 * k for k in range(1, 11)}})
    assert size_at(row, 100.0) == 10 and size_at(row, 99.5) == 30 and size_at(row, 100.5) == 10 and size_at(row, 110) is None
    print("depthrec selftest OK")
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m engine.depthrec", description="order-book recorder (read-only, data only)")
    ap.add_argument("cmd", choices=["status", "enable", "disable", "install", "ingest", "summary", "nightly", "selftest"])
    ap.add_argument("--day")
    a = ap.parse_args(argv)
    if a.cmd == "status":
        print(json.dumps(status(), indent=1, default=str))
    elif a.cmd in ("enable", "disable"):
        print(json.dumps(set_enabled(a.cmd == "enable"), indent=1, default=str))
    elif a.cmd == "install":
        print(json.dumps(install(), indent=1))
    elif a.cmd == "ingest":
        print(json.dumps(ingest(), indent=1, default=str))
    elif a.cmd == "summary":
        from engine import tickrec
        day = a.day or (dt.date.fromisoformat(tickrec._et_today()) - dt.timedelta(days=1)).isoformat()
        print(json.dumps(write_summary(day) or {"day": day, "why": "no stored book for this day"}, indent=1, default=str))
    elif a.cmd == "nightly":
        print(json.dumps(nightly(), indent=1, default=str))
    elif a.cmd == "selftest":
        return 0 if selftest() else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
