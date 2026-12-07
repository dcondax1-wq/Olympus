"""POSEIDON drive-stack (night-of 2026-12-07): the 12-04 order-flow LEAD as one frozen, costed rule, its full-year test, and a
PAPER forward log. READ-ONLY + PAPER: it never trades, sizes, arms, routes or touches an account; no order, no Sim account.

Lead (research/findings/STRATEGY_HUNT_2026-12-04.md): on 43 RTH sessions (2026-09-28..11-25) the number of 09:30-10:00 five-minute
bars with a STACKED IMBALANCE in the drive's direction (minus those against it) predicted continuation to the close (rho +.46).

The rule (frozen 2026-12-07 BEFORE any out-of-sample day was seen; research/handoff/2026-12-07/of/REPORT.md):
  drive    close of the 09:55 bar - open of the 09:30 bar (NQ futures 5m bars from the PC's own ticks, engine/ofsum)
  Drive-T  |drive| >= 0.15 x ATR14 (daily NQ futures bars of the days BEFORE the session)
  stack    >= 3 consecutive diagonal imbalances, 3:1, min 5 contracts (buy: ask vol at p >= 3 x bid vol at p - 1 tick)
  nstack   (drive bars with a buy stack - drive bars with a sell stack) x sign(drive);  GATE = Drive-T and nstack > 0
  entry    open of the 10:00 bar in the drive's direction, 1 micro (MNQ $2 a point)
  stop     1 tick beyond the drive's opposite extreme;  ONE target k x risk (walk-forward pick from TARGETS on the sessions
           before, 2R until WARMUP gated sessions exist), else out at the 15:55 bar's close; a bar touching both = the stop
  costs    $1.90 a round trip + 1 tick slippage each side = $2.90 a trade per micro
Verdict (fixed here, before the year): on the sessions OUTSIDE the discovery sample (2026-09-27..11-26): weak while < MIN_OOS gated
trades; PASS when PF >= 1.3, net > 0, the gate's mean R beats ungated Drive-T's, and each 2026 half (Jan-Jun / Jul-Dec) with >= 5
trades has net >= 0; else FAIL.

Where it runs: (1) the cloud: tools/of_oos_night.py (data/pc_days); (2) the PC itself, nightly from engine/tickrec.autopilot, on
its own summaries (logs/datapipe/days) - so the full-year answer reaches the cloud in the status post ("tr" -> "ds", ~120 bytes)
even while the order-flow year cannot travel. Writes logs/orderflow/drivestack_*.json(l) only (gitignored). Never raises.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICK, PV = 0.25, 2.0
COST = 1.90 + 2 * TICK * PV                       # $2.90 a trade per micro
TARGETS = (0, 1.0, 1.5, 2.0, 3.0)                 # 0 = no target (out at 15:55)
WARMUP, DEFAULT_T = 10, 2.0
DRIVE_ATR = 0.15
STACK_LEN, RATIO, MIN_VOL = 3, 3.0, 5
SAMPLE = ("2026-09-27", "2026-11-26")             # the 53 days the lead was found on
FORWARD_FROM = "2026-12-07"                       # paper forward log: sessions on / after this day are truly new
MIN_OOS = 30
V = 1
OUT_DIR = os.path.join(ROOT, "logs", "orderflow")
TINY = os.path.join(OUT_DIR, "drivestack_tiny.json")
RESULT = os.path.join(OUT_DIR, "drivestack_result.json")
PAPER = os.path.join(OUT_DIR, "drivestack_paper.jsonl")
STATE = os.path.join(OUT_DIR, "drivestack_state.json")


# ------------------------------------------------------------------------------------------------ data
def load_days(days_dir: str):
    """(bars DataFrame with date / hm / file_day / row, footprint DataFrame) of every <day>/of/ summary, or (None, None)."""
    import numpy as np
    import pandas as pd
    B, F = [], []
    try:
        names = sorted(os.listdir(days_dir))
    except OSError:
        return None, None
    for d in names:
        p = os.path.join(days_dir, d, "of", "NQ_bars5m.csv.gz")
        fp = os.path.join(days_dir, d, "of", "NQ_fp5m.csv.gz")
        if len(d) != 10 or not (os.path.exists(p) and os.path.exists(fp)):
            continue
        try:
            b = pd.read_csv(p)
            f = pd.read_csv(fp)
        except Exception:  # noqa: BLE001
            continue
        if b.empty:
            continue
        b["file_day"], b["row"] = d, np.arange(len(b))
        hm = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert("America/New_York")
        drive_rows = set(b.row[(hm.dt.hour * 100 + hm.dt.minute).between(930, 955)])
        f = f[f.bar.isin(drive_rows)]                        # only the drive bars' footprint is read (a year = ~22M rows otherwise)
        f["file_day"] = d
        B.append(b)
        F.append(f)
    if not B:
        return None, None
    B = pd.concat(B, ignore_index=True)
    F = pd.concat(F, ignore_index=True)
    B = B[~B.duplicated("t", keep="first")].sort_values("t").reset_index(drop=True)
    et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["date"] = et.dt.strftime("%Y-%m-%d")
    B["hm"] = et.dt.hour * 100 + et.dt.minute
    B["cme"] = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")     # 18:00 ET opens the next trading date
    return B, F


def stacks(k, b, a, ratio: float = RATIO, minv: int = MIN_VOL) -> tuple:
    """(longest buy stack, longest sell stack) of one bar's footprint: k = ticks above the bar low, b = bid vol, a = ask vol."""
    import numpy as np
    k = np.asarray(k, dtype=int)
    if len(k) < 4:
        return 0, 0
    n = int(k.max()) + 1
    bb = np.zeros(n + 1)
    aa = np.zeros(n + 1)
    bb[k] = b
    aa[k] = a
    buy = [(aa[j] >= ratio * max(bb[j - 1], 0.5) and aa[j] >= minv) for j in range(1, n)]
    sell = [(bb[j] >= ratio * max(aa[j + 1], 0.5) and bb[j] >= minv) for j in range(0, n - 1)]

    def run(x):
        m = c = 0
        for v in x:
            c = c + 1 if v else 0
            m = max(m, c)
        return m
    return run(buy), run(sell)


def atr14(daily_csv: str | None, B=None) -> dict:
    """{date: ATR14 of the days BEFORE it}: the daily NQ futures file (time = 00:00 UTC of the trading date); dates it lacks come
    from the order-flow bars themselves (CME trading date, 18:00 ET start)."""
    import numpy as np
    import pandas as pd

    def _atr(dates, h, l, c):
        pc = pd.Series(c).shift(1)
        h, l = pd.Series(h), pd.Series(l)
        tr = np.maximum(h - l, np.maximum((h - pc).abs(), (l - pc).abs()))
        return dict(zip(dates, tr.rolling(14).mean().shift(1)))
    out = {}
    if B is not None and len(B):
        g = B.groupby("cme").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index()
        g = g[pd.to_datetime(g.cme).dt.weekday < 5]
        out.update({k: v for k, v in _atr(list(g.cme), g.h.values, g.l.values, g.c.values).items() if v == v})
    try:
        if daily_csv and os.path.exists(daily_csv):
            d = pd.read_csv(daily_csv)
            dates = list(pd.to_datetime(d.time, unit="s", utc=True).dt.strftime("%Y-%m-%d"))
            out.update({k: v for k, v in _atr(dates, d.high.values, d.low.values, d.close.values).items() if v == v})
    except Exception:  # noqa: BLE001
        pass
    return out


def sessions(B, F, atr: dict) -> list:
    """One dict per full RTH session (>= 76 bars 09:30-15:55): drive, nstack, ATR, the 10:00-15:55 bars."""
    fp = {key: g for key, g in F.groupby(["file_day", "bar"])}
    out = []
    for d, g in B[(B.hm >= 930) & (B.hm <= 1555)].groupby("date"):
        if len(g) < 76:
            continue
        g = g.set_index("hm")
        if 1000 not in g.index:
            continue
        dr = g.loc[930:955]
        if len(dr) < 6:
            continue
        drive = float(dr.c.iloc[-1] - dr.o.iloc[0])
        sgn = 1 if drive > 0 else (-1 if drive < 0 else 0)
        bs = ss = 0
        for _hm, r in dr.iterrows():
            x = fp.get((r.file_day, int(r.row)))
            b, s = stacks(x.k.values, x.b.values, x.a.values) if x is not None else (0, 0)
            bs += b >= STACK_LEN
            ss += s >= STACK_LEN
        after = g.loc[1000:1555]
        a = atr.get(d)
        out.append(dict(date=d, drive=drive, dir=sgn, nstack=int((bs - ss) * sgn), buy_st=int(bs), sell_st=int(ss),
                        hi=float(dr.h.max()), lo=float(dr.l.min()), atr=float(a) if a is not None else float("nan"),
                        o=[float(x) for x in after.o], h=[float(x) for x in after.h], l=[float(x) for x in after.l],
                        c=[float(x) for x in after.c]))
    return out


# ------------------------------------------------------------------------------------------------ rule + one trade
def is_drive(s) -> bool:
    return s["dir"] != 0 and s["atr"] == s["atr"] and abs(s["drive"]) >= DRIVE_ATR * s["atr"]


def gated(s) -> bool:
    return is_drive(s) and s["nstack"] > 0


def trade(s: dict, k: float, stop_mode: str = "struct") -> dict | None:
    d = s["dir"]
    if d == 0 or not s["o"]:
        return None
    e = s["o"][0]
    stop = (s["lo"] - TICK if d > 0 else s["hi"] + TICK) if stop_mode == "struct" else e - d * 0.6 * s["atr"]
    risk = (e - stop) * d
    if not risk > 0:
        return None
    tgt = e + d * k * risk if k else None
    px, how, bars = s["c"][-1], "close", len(s["o"])
    for i in range(len(s["o"])):
        if (s["l"][i] <= stop) if d > 0 else (s["h"][i] >= stop):
            px, how, bars = stop, "stop", i + 1
            break
        if tgt is not None and ((s["h"][i] >= tgt) if d > 0 else (s["l"][i] <= tgt)):
            px, how, bars = tgt, "target", i + 1
            break
    pts = (px - e) * d
    usd = pts * PV - COST
    return dict(date=s["date"], dir=d, entry=e, stop=stop, risk_pts=risk, risk_usd=risk * PV, k=k, exit=how, bars=bars,
                pts=pts, usd=usd, R=usd / (risk * PV))


def book(S: list, gate=gated, k_fixed=None, stop_mode: str = "struct") -> list:
    """Trades of the sessions passing gate; target fixed (k_fixed) or walk-forward (best net $ on the gated sessions before)."""
    out, past = [], []
    for s in S:
        if not gate(s):
            continue
        if k_fixed is not None:
            k = k_fixed
        elif len(past) < WARMUP:
            k = DEFAULT_T
        else:
            k = max(TARGETS, key=lambda kk: sum((trade(p, kk, stop_mode) or {}).get("usd", 0.0) for p in past))
        t = trade(s, k, stop_mode)
        if t:
            out.append(t)
        past.append(s)
    return out


def stats(tr: list, n_sessions: int) -> dict:
    if not tr:
        return dict(n=0, tpw=0.0, pf=None, net=0.0, per_month=0.0, max_dd=0.0, win_pct=None, mean_R=None)
    u = [t["usd"] for t in tr]
    eq, peak, dd = 0.0, 0.0, 0.0
    for x in u:
        eq += x
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    gw, gl = sum(x for x in u if x > 0), -sum(x for x in u if x < 0)
    weeks = max(n_sessions / 5.0, 1e-9)
    return dict(n=len(tr), tpw=round(len(tr) / weeks, 2), pf=round(gw / gl, 2) if gl > 0 else None, net=round(sum(u)),
                per_month=round(sum(u) / weeks * 52 / 12), max_dd=round(dd), win_pct=round(100.0 * sum(x > 0 for x in u) / len(u)),
                mean_R=round(sum(t["R"] for t in tr) / len(tr), 3), avg_risk_usd=round(sum(t["risk_usd"] for t in tr) / len(tr)))


def in_sample(d: str) -> bool:
    return SAMPLE[0] <= d <= SAMPLE[1]


def verdict(S: list) -> dict:
    """The pre-registered verdict on the sessions outside the discovery sample (see the module doc)."""
    oos = [s for s in S if not in_sample(s["date"])]
    g = book(oos)
    base = book(oos, is_drive)
    st, sb = stats(g, len(oos)), stats(base, len(oos))
    halves = {}
    for nm, lo, hi in (("h1_2026", "2026-01-01", "2026-06-30"), ("h2_2026", "2026-07-01", "2026-12-31"), ("dec_2025", "2025-01-01", "2025-12-31")):
        ss = [s for s in oos if lo <= s["date"] <= hi]
        halves[nm] = stats([t for t in g if lo <= t["date"] <= hi], len(ss))
    if st["n"] < MIN_OOS:
        v, why = "weak", f"{st['n']} out-of-sample trades (needs {MIN_OOS})"
    else:
        h_ok = all(h["n"] < 5 or h["net"] >= 0 for k, h in halves.items() if k != "dec_2025")
        beat = (st["mean_R"] or -9) > (sb["mean_R"] or -9)
        ok = (st["pf"] or 0) >= 1.3 and st["net"] > 0 and beat and h_ok
        v = "pass" if ok else "fail"
        why = (f"{st['n']} out-of-sample trades, PF {st['pf']}, ${st['net']:+,} per micro, mean {st['mean_R']:+.2f}R vs "
               f"{(sb['mean_R'] or 0):+.2f}R ungated" + ("" if h_ok else ", a 2026 half below $0"))
    return {"verdict": v, "why": why, "oos": st, "oos_ungated": sb, "halves": halves, "oos_sessions": len(oos)}


def run(days_dir: str, daily_csv: str | None = None) -> dict:
    """Every book on every session of days_dir + the verdict. {"error"} when there is nothing to read."""
    B, F = load_days(days_dir)
    if B is None:
        return {"error": f"no order-flow days in {days_dir}"}
    S = sessions(B, F, atr14(daily_csv, B))
    n = len(S)
    nfiles = int(B.file_day.nunique())
    if not n:
        return {"error": "no full RTH session in the order-flow days"}
    wf = book(S)
    fwd = [s for s in S if s["date"] >= FORWARD_FROM]
    res = {"v": V, "made": int(time.time()), "summary_days": nfiles, "sessions": n, "first": S[0]["date"], "last": S[-1]["date"],
           "drive_days": sum(1 for s in S if is_drive(s)), "gated_days": sum(1 for s in S if gated(s)),
           "all": stats(wf, n), "ungated": stats(book(S, is_drive), n),
           "against": stats(book(S, lambda s: is_drive(s) and s["nstack"] <= 0), n),
           "forward": stats([t for t in wf if t["date"] >= FORWARD_FROM], len(fwd)), "forward_sessions": len(fwd),
           **verdict(S)}
    res["trades"] = [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in t.items()} for t in wf]
    res["_S"] = S
    return res


def tiny(res: dict) -> dict:
    """<= ~130 bytes for the PC's status post ("tr" -> "ds")."""
    o = res.get("oos") or {}
    f = res.get("forward") or {}
    return {"v": {"pass": "P", "fail": "F"}.get(res.get("verdict"), "W"), "sd": res.get("summary_days"), "s": res.get("sessions"), "n": o.get("n"), "pf": o.get("pf"),
            "net": o.get("net"), "pm": o.get("per_month"), "dd": o.get("max_dd"), "fn": f.get("n"), "fnet": f.get("net"),
            "l": res.get("last")}


# ------------------------------------------------------------------------------------------------ the PC's nightly step
def _quiet(now: float) -> bool:
    from zoneinfo import ZoneInfo
    e = dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York"))
    return e.weekday() >= 5 or not (9 * 60 + 25 <= e.hour * 60 + e.minute <= 16 * 60 + 10)


def _wj(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, default=str, separators=(",", ":"))
    from . import fsutil                              # Windows: a reader holding the file must not break the write
    fsutil.replace(tmp, path)


def pc_nightly(root: str = ROOT, now: float | None = None, out_dir: str | None = None, days_dir: str | None = None) -> dict:
    """Once an ET day, outside 09:25-16:10 ET: the full test on the PC's own summaries + one paper row per new session (forward
    log). LE_OFDRIVESTACK=0 = off. Never raises."""
    try:
        now = float(now if now is not None else time.time())
        if os.environ.get("LE_OFDRIVESTACK") == "0":
            return {"ran": False, "why": "off"}
        if not _quiet(now):
            return {"ran": False, "why": "trading hours"}
        od = out_dir or os.path.join(root, "logs", "orderflow")
        sp = os.path.join(od, os.path.basename(STATE))
        from zoneinfo import ZoneInfo
        today = dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York")).date().isoformat()
        dd = days_dir or os.path.join(root, "logs", "datapipe", "days")
        try:
            have_n = sum(1 for d in os.listdir(dd) if os.path.exists(os.path.join(dd, d, "of", "NQ_meta.json")))
        except OSError:
            have_n = 0
        try:                                           # once a day, again only when the PC built new summary days since
            st = json.load(open(sp, encoding="utf-8"))
            if st.get("day") == today and int(st.get("n") or 0) == have_n:
                return {"ran": False, "why": "already ran today"}
        except Exception:  # noqa: BLE001
            pass
        res = run(dd, os.path.join(root, "data", "NQ_1d.csv"))
        if res.get("error"):
            _wj(sp, {"day": today, "n": have_n, "error": res["error"]})
            return {"ran": False, "why": res["error"]}
        S = res.pop("_S")
        _wj(os.path.join(od, os.path.basename(RESULT)), res)
        _wj(os.path.join(od, os.path.basename(TINY)), {**tiny(res), "t": int(now)})
        pp = os.path.join(od, os.path.basename(PAPER))                  # forward paper log: one row per new session, never twice
        have = set()
        try:
            with open(pp, encoding="utf-8") as fh:
                have = {json.loads(ln).get("date") for ln in fh if ln.strip()}
        except OSError:
            pass
        wf = {t["date"]: t for t in res["trades"]}
        rows = []
        for s in S:
            if s["date"] < FORWARD_FROM or s["date"] in have:
                continue
            t = wf.get(s["date"])
            rows.append({"v": V, "date": s["date"], "drive": round(s["drive"], 2), "nstack": s["nstack"],
                         "atr": round(s["atr"], 1) if s["atr"] == s["atr"] else None, "paper": bool(t),
                         **({k: t[k] for k in ("dir", "entry", "stop", "k", "exit", "usd", "R")} if t else
                            {"why": "no Drive-T drive" if not is_drive(s) else "flow not with the drive"})})
        if rows:
            os.makedirs(od, exist_ok=True)
            with open(pp, "a", encoding="utf-8") as fh:
                for r in rows:
                    fh.write(json.dumps(r, separators=(",", ":"), default=float) + "\n")
        _wj(sp, {"day": today, "n": have_n, "sessions": res["sessions"], "verdict": res["verdict"]})
        return {"ran": True, "sessions": res["sessions"], "verdict": res["verdict"], "paper_rows": len(rows)}
    except Exception as e:  # noqa: BLE001
        return {"ran": False, "error": f"{e.__class__.__name__}: {str(e)[:80]}"}


def read_tiny(root: str = ROOT) -> dict | None:
    try:
        with open(os.path.join(root, "logs", "orderflow", os.path.basename(TINY)), encoding="utf-8") as fh:
            x = json.load(fh)
        return x if isinstance(x, dict) else None
    except Exception:  # noqa: BLE001
        return None


if __name__ == "__main__":
    import sys
    r = run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days"), os.path.join(ROOT, "data", "NQ_1d.csv"))
    r.pop("_S", None)
    print(json.dumps({k: v for k, v in r.items() if k != "trades"}, indent=1, default=str))
