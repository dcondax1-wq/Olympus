"""Data hub "NQ heartbeat" (wave 12-26, lane d-heart): the normal move of every minute of the CME day, nq/hubs/nqbeat.json (not heartbeat.json: that name is the PC's private file).

  minute   for each of the 1,380 minutes from 6 PM to 5 PM New York time: how far NQ travels inside that minute (high minus low), as the
           10 / 25 / 50 / 75 / 90 / 95 / 99 percent points over every full session in data/NQ_1m.csv (2026). So any move can be placed:
           "faster than 9 in 10 of the 10:31 minutes".
  lately   the last 20 sessions against the year: the page multiplies the normal by it (tested walk-forward below, `check`).
  beats    the minutes that stand out from the 20 minutes around them (releases, opens, the top of the hour), found by the file, not typed.
  after    what followed a fast minute (top 10% for its own minute, the limit taken from the OTHER months): how long the speed stays up and
           whether price kept the direction, with n, a by-session bootstrap range and the all-minutes base rate.
  stops    from a start every 10 minutes: how far price went against you within 5 / 15 / 30 / 60 minutes, buyers and sellers together, as
           percent points; so a stop of X points at 10:30 reads as "touched within 15 minutes on 38 of 100 days". Checked walk-forward.
  years    the same day shape from data/NQ_5m.csv for each year since 2021, in % of price: is it the same heart?

    python -X utf8 tools/hubs/heartbeat_build.py              # writes the file
    python -X utf8 tools/hubs/heartbeat_build.py --offline    # the same: this hub never uses the network
    python -X utf8 tools/hubs/heartbeat_build.py --out X

NQ futures bars only. Derived numbers only: no bars, no fills, no account is read or written. When the bars cannot be read or are too few, the
last good file stays. Tests: python -X utf8 tests/test_w26_d-heart.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "nqbeat.json")
QS = [10, 25, 50, 75, 90, 95, 99]
MIN = 1380                    # minutes from 18:00 to 17:00 ET
LATE = 20                     # sessions in "lately"


def load(tf: str, path: str | None = None) -> pd.DataFrame:
    """Bars with their CME session date `day` and `m`, minutes since 18:00 ET (bar open stamps)."""
    df = pd.read_csv(path or os.path.join(DATA, "NQ_%s.csv" % tf)).drop_duplicates("time").sort_values("time")
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    df["m"] = (et.dt.hour * 60 + et.dt.minute + 360) % 1440
    df["day"] = (et + pd.Timedelta(hours=6)).dt.normalize()
    return df[(df["m"] < MIN) & (df["day"].dt.dayofweek < 5)].reset_index(drop=True)


def grid(df: pd.DataFrame, step: int, need: float):
    """day x minute tables of the full sessions (at least `need` of the bars there): (days, {open, high, low, close})."""
    n = MIN // step
    df = df[df["m"] % step == 0]
    cnt = df.groupby("day").size()
    days = cnt.index[cnt >= need * n]
    df = df[df["day"].isin(days)]
    r = np.searchsorted(days.values, df["day"].values)
    c = (df["m"] // step).to_numpy()
    out = {}
    for k in ("open", "high", "low", "close"):
        a = np.full((len(days), n), np.nan)
        a[r, c] = df[k].to_numpy(float)
        out[k] = a
    return days, out


def clock(m: int) -> str:
    """minutes since 18:00 -> '9:30 AM'"""
    t = (m + 1080) % 1440
    return "%d:%02d %s" % ((t // 60 + 11) % 12 + 1, t % 60, "AM" if t < 720 else "PM")


def lately(rng: np.ndarray, med: np.ndarray, k: int = LATE) -> np.ndarray:
    """for each session: the usual size of the k sessions BEFORE it against `med` (median over minutes of range / normal)."""
    day = np.nanmedian(rng / np.where(med > 0, med, np.nan), axis=1)
    out = np.full(len(day), np.nan)
    for i in range(k, len(day)):
        out[i] = np.median(day[i - k:i])
    return out


def boot(num: np.ndarray, den: np.ndarray, reps: int = 2000, seed: int = 7) -> list:
    """95% range of sum(num) / sum(den) with whole sessions drawn again (minutes of one day are not separate proof)."""
    g = np.random.default_rng(seed).integers(0, len(num), (reps, len(num)))
    v = num[g].sum(1) / np.maximum(den[g].sum(1), 1)
    return [round(100 * float(x), 1) for x in np.percentile(v, [2.5, 97.5])]


def beats(med: np.ndarray, p90: np.ndarray, top: int = 12) -> list:
    """minutes whose normal (or whose top-10% move) stands above the 20 minutes around it, strongest first."""
    out = []
    for m in range(MIN):
        a, b = max(0, m - 10), min(MIN, m + 11)
        idx = [i for i in range(a, b) if i != m]
        k, k9 = med[m] / np.median(med[idx]), p90[m] / np.median(p90[idx])
        out.append((max(k, k9), m, k, k9))
    out.sort(reverse=True)
    keep = []
    for s, m, k, k9 in out:
        if all(abs(m - x["m"]) > 4 for x in keep):
            keep.append({"m": m, "x": round(float(k), 2), "x90": round(float(k9), 2)})
        if len(keep) >= top:
            break
    return keep


def after_fast(days, g) -> dict:
    """the minutes in the top 10% for their own minute of the day; the limit comes from the other months, so no day sets its own bar."""
    rng, body, close = g["high"] - g["low"], g["close"] - g["open"], g["close"]
    mon = np.array([d.year * 12 + d.month for d in days])
    lim, nor = np.full_like(rng, np.nan), np.full_like(rng, np.nan)
    for x in np.unique(mon):
        oth = rng[mon != x]
        lim[mon == x], nor[mon == x] = np.nanpercentile(oth, 90, axis=0), np.nanmedian(oth, axis=0)
    fast = (rng >= lim) & (rng > 0)
    rel = rng / np.where(nor > 0, nor, np.nan)
    speed, way = [], []
    for k in (1, 5, 15, 30, 60):
        f, r2 = fast[:, :-k], rel[:, k:]
        speed.append({"k": k, "x": round(float(np.nanmedian(r2[f])), 2), "all": round(float(np.nanmedian(r2)), 2)})
        mv = close[:, k:] - close[:, :-k]
        b = body[:, :-k]
        ok = (b != 0) & (mv != 0) & np.isfinite(mv) & np.isfinite(b)
        same = np.sign(mv) == np.sign(b)
        a, n = (same & ok & f).sum(1), (ok & f).sum(1)
        way.append({"k": k, "n": int(n.sum()), "same": round(100 * a.sum() / n.sum(), 1), "ci": boot(a, n),
                    "base": round(100 * float((same & ok).sum() / ok.sum()), 1)})
    return {"n": int(fast.sum()), "share": round(100 * float(fast.sum() / np.isfinite(rng).sum()), 1), "speed": speed, "way": way}


def check(rng: np.ndarray) -> dict:
    """walk forward: the normal from the sessions before a day (60 at least), with and without the 'lately' factor. A fair top-10% line is
    crossed by 10 in 100 minutes; `raw` / `adj` are how often it was, `raw_off` / `adj_off` the usual miss of a single day (points of %)."""
    raw, adj = [], []
    for i in range(60, len(rng)):
        past = rng[:i]
        med, p90 = np.nanmedian(past, axis=0), np.nanpercentile(past, 90, axis=0)
        f = float(np.median(np.nanmedian(past[-LATE:] / np.where(med > 0, med, np.nan), axis=1)))
        ok = np.isfinite(rng[i])
        raw.append(100 * np.mean(rng[i][ok] > p90[ok]))
        adj.append(100 * np.mean(rng[i][ok] > p90[ok] * f))
    raw, adj = np.array(raw), np.array(adj)
    return {"n": len(raw), "raw": round(float(raw.mean()), 1), "adj": round(float(adj.mean()), 1),
            "raw_off": round(float(np.abs(raw - 10).mean()), 1), "adj_off": round(float(np.abs(adj - 10).mean()), 1)}


SQ = [5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 99]
HZ = [5, 15, 30, 60]


def against(g, m: int, k: int) -> np.ndarray:
    """points against a buyer and against a seller within k minutes of the open of minute m (days with a gap there are left out)"""
    o, hi, lo = g["open"][:, m], g["high"][:, m:m + k], g["low"][:, m:m + k]
    ok = np.isfinite(o) & (np.isfinite(hi).mean(1) >= 0.9)
    return np.stack([o - np.nanmin(np.where(ok[:, None], lo, 0), 1), np.nanmax(np.where(ok[:, None], hi, 0), 1) - o]).T * np.where(ok, 1, np.nan)[:, None]


def stops(g, rng) -> dict:
    """per horizon and 10-minute start the percent points of `against`; `check`: how often the next days passed their own 50 line"""
    ms = list(range(0, MIN, 10))
    out = {"m0": 0, "step": 10, "qs": SQ, "hz": HZ, "q": [], "n": 0}
    for k in HZ:
        row = []
        for m in ms:
            if m + k > MIN:
                row.append(None)
                continue
            x = against(g, m, k)
            row.append([int(round(v * 4)) for v in np.nanpercentile(x, SQ)])
            out["n"] = max(out["n"], int(np.isfinite(x[:, 0]).sum()))
        out["q"].append(row)
    hit = {50: [], 80: []}
    pre = {m: against(g, m, 15) for m in range(930, 1300, 30)}
    for i in range(60, len(rng)):
        med = np.nanmedian(rng[:i], axis=0)
        f = float(np.median(np.nanmedian(rng[i - LATE:i] / np.where(med > 0, med, np.nan), axis=1)))
        for x in pre.values():
            if np.isfinite(x[i]).all():
                for p in hit:
                    hit[p].append(float(np.mean(x[i] >= np.nanpercentile(x[:i], 100 - p) * f)))
    out["check"] = {"n": len(hit[50]), "p50": round(100 * float(np.mean(hit[50])), 1), "p80": round(100 * float(np.mean(hit[80])), 1)}
    return out


def years() -> dict:
    """5-minute ranges in % of price: one line of 276 points a year and how alike the shapes are (rank correlation with 2026)."""
    days, g = grid(load("5m"), 5, 0.95)
    rel = 100 * (g["high"] - g["low"]) / g["close"]
    yr = np.array([d.year for d in days])
    rows, line = [], {}
    for y in np.unique(yr):
        s = rel[yr == y]
        if len(s) < 30:
            continue
        line[int(y)] = np.nanmedian(s, axis=0)
        i930, i935 = (570 + 360) // 5, (570 + 360) // 5 + 78
        rows.append({"y": int(y), "n": int(len(s)), "night": round(float(np.nanmedian(np.nanmean(s[:, :150], axis=1))), 4),
                     "rth": round(float(np.nanmedian(np.nanmean(s[:, i930:i935], axis=1))), 4)})
    ref = line[max(line)]
    for r in rows:
        r["alike"] = round(float(pd.Series(line[r["y"]]).rank().corr(pd.Series(ref).rank())), 2)
        r["line"] = [round(float(x) * 1000) for x in line[r["y"]]]           # thousandths of a percent
    return {"n": int(len(days)), "from": str(days[0].date()), "to": str(days[-1].date()), "rows": rows}


def build() -> dict:
    days, g = grid(load("1m"), 1, 0.97)
    if len(days) < 100:
        raise ValueError("only %d full sessions" % len(days))
    rng = g["high"] - g["low"]
    qs = np.nanpercentile(rng, QS, axis=0)
    med, p90 = qs[2], qs[4]
    last = rng[-LATE:]
    late = float(np.median(np.nanmedian(last / np.where(med > 0, med, np.nan), axis=1)))
    price = float(np.nanmedian(g["close"][-1]))
    sess = lambda a, b: round(float(np.median(med[a:b])), 2)
    i930, i1600, i1200, i1330 = 930, 1320, 1080, 1170
    fast_m, slow_m = int(np.argmax(med)), int(np.argmin(np.convolve(med, np.ones(30) / 30, "valid")))
    slow30, open30 = float(np.mean(med[slow_m:slow_m + 30])), float(np.mean(med[i930:i930 + 30]))
    aft = after_fast(days, g)
    return {
        "id": "nqbeat", "asof_et": str(days[-1].date()), "source": "NQ futures, 1-minute bars (own files); 5-minute bars for the years",
        "from": str(days[0].date()), "to": str(days[-1].date()), "n": int(len(days)), "qs": QS, "price": round(price, 2),
        "q": [[int(round(x * 4)) for x in row] for row in qs],                       # quarter points (one tick = 1)
        "late": round(late, 3), "late_n": LATE,
        "fast": {"m": fast_m, "t": clock(fast_m), "pts": round(float(med[fast_m]), 2)},
        "slow": {"m": slow_m, "t": clock(slow_m), "t2": clock(slow_m + 30), "pts": round(slow30, 2)},
        "open30": round(open30, 2), "ratio": round(open30 / slow30, 1),
        "parts": {"asia": sess(0, 540), "london": sess(540, 930), "ny": sess(i930, i1600), "lunch": sess(i1200, i1330)},
        "beats": beats(med, p90), "after": aft, "check": check(rng), "stops": stops(g, rng), "years": years(),
        "headline": "A usual minute in the first half hour after 9:30 travels %.1fx as far as one in the quietest half hour (from %s)." % (open30 / slow30, clock(slow_m)),
        "notes": ["From Oct 16 2026 the bars are MNQ (wicks about 0.6 points longer than NQ).", "Sessions with under 97% of their minutes (holidays, half days, gaps) are left out."],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="NQ heartbeat hub file")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="accepted for the nightly run; this hub never uses the network")
    a = ap.parse_args(argv)
    try:
        d = build()
    except Exception as e:                                       # noqa: BLE001 - the last good file stays
        print("heartbeat: kept the last good file (%s: %s)" % (type(e).__name__, e))
        return 1
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), allow_nan=False)
    os.replace(tmp, a.out)
    print("heartbeat:", d["n"], "sessions to", d["to"], os.path.getsize(a.out), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
