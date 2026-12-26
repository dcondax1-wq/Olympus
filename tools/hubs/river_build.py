"""Data hub "Order river" (wave 12-26, lane d-river): bought minus sold, day after day, as a river. Writes nq/hubs/river.json.

  days     one row per recorded order-flow day (nq/of_days.json, 9:30 AM to 4 PM New York): net contracts (hit the ask minus hit the bid),
           volume, NQ at the open and the close (data/NQ_5m.csv, one price level for all days). MEASURED, never estimated.
  shape    inside the day, every 15 minutes: net so far, NQ from the day's open, how fast that quarter hour was against its own normal.
           Net inside the day needs the 5-minute recording (data/pc_days, `python tools/of_backfill.py --restore-only`); a day without it
           keeps the shape the last file had, or gets null (the page then draws the day's total as a straight line and says so).
  same     does price go the way of the net? For 5 minutes up to the whole day: share of pieces that agree, a by-day bootstrap range.
  next     and the piece after it: the same count, all pieces and the strongest 10%.

    python -X utf8 tools/hubs/river_build.py              # writes the file
    python -X utf8 tools/hubs/river_build.py --offline    # the same: this hub never uses the network
    python -X utf8 tools/hubs/river_build.py --out X

Derived numbers only: no ticks, no bars by price, no fills, no account. When a source cannot be read the last good file stays.
Tests: python -X utf8 tests/test_w26_d-river.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "tools", "web_public", "nq")
OUT = os.path.join(WEB, "hubs", "river.json")
STEPS = [1, 3, 6, 12, 39, 78]          # pieces of the day in 5-minute bars: 5 min, 15, 30, 1 hour, half the day, the day


def et(t):
    return pd.to_datetime(t, unit="s", utc=True).dt.tz_convert("America/New_York")


def price() -> pd.DataFrame:
    b = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time")
    b = b[b["time"] >= b["time"].iloc[-1] - 400 * 86400]
    e = et(b["time"])
    b["s"] = (e.dt.hour * 60 + e.dt.minute - 570) // 5
    b["day"] = e.dt.strftime("%Y-%m-%d")
    return b[(b["s"] >= 0) & (b["s"] < 78)]


def flow(root: str = ROOT) -> dict:
    """{day: 78 net values, 78 volumes} of the days whose 5-minute recording is on this machine (all of 9:30 to 4 PM only)."""
    out = {}
    for base in (os.path.join(root, "logs", "datapipe", "days"), os.path.join(root, "data", "pc_days")):
        for d in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            p = os.path.join(base, d, "of", "NQ_bars5m.csv.gz")
            if not os.path.exists(p):
                continue
            b = pd.read_csv(p, usecols=["t", "vol", "buy", "sell"])
            e = et(b["t"])
            b["s"] = (e.dt.hour * 60 + e.dt.minute - 570) // 5
            b = b[(e.dt.strftime("%Y-%m-%d") == d) & (b["s"] >= 0) & (b["s"] < 78)].drop_duplicates("s").set_index("s")
            if len(b) == 78:
                b = b.sort_index()
                out[d] = ((b["buy"] - b["sell"]).to_numpy(float), b["vol"].to_numpy(float))
    return out


def _max(a, axis):
    return pd.DataFrame(a).max(axis=1).to_numpy()


def _min(a, axis):
    return pd.DataFrame(a).min(axis=1).to_numpy()


def boot(a: np.ndarray, use: np.ndarray, seed: int = 1226, n: int = 2000) -> list:
    """95% range of the share of True, days drawn with replacement (pieces of one day are not independent)."""
    rng = np.random.default_rng(seed)
    k, m = (a & use).sum(1), use.sum(1)
    i = rng.integers(0, len(a), (n, len(a)))
    s = 100 * k[i].sum(1) / np.maximum(1, m[i].sum(1))
    return [round(float(x)) for x in np.percentile(s, [2.5, 97.5])]


def agree(net: np.ndarray, o: np.ndarray, c: np.ndarray) -> list:
    """net, open, close: days x 78. For each piece length: does price go the way of the net, in that piece and in the next one?"""
    out = []
    for k in STEPS:
        n = 78 // k
        d = np.stack([net[:, i * k:(i + 1) * k].sum(1) for i in range(n)], 1)
        r = np.stack([c[:, (i + 1) * k - 1] - o[:, i * k] for i in range(n)], 1)
        use = (d != 0) & (r != 0)
        a = np.sign(d) == np.sign(r)
        if not use.any():
            continue
        row = {"min": k * 5, "n": int(use.sum()), "same": round(100 * float(a[use].mean())), "ci": boot(a, use), "r": round(float(np.corrcoef(d[use], r[use])[0, 1]), 2)}
        if n > 2:
            u2 = (d[:, :-1] != 0) & (r[:, 1:] != 0)
            a2 = np.sign(d[:, :-1]) == np.sign(r[:, 1:])
            big = u2 & (np.abs(d[:, :-1]) >= np.quantile(np.abs(d[:, :-1]), 0.9))
            row["next"] = {"n": int(u2.sum()), "same": round(100 * float(a2[u2].mean())), "ci": boot(a2, u2),
                           "bigN": int(big.sum()), "big": round(100 * float(a2[big].mean())), "bigCi": boot(a2, big)}
        out.append(row)
    return out


def build(old: dict | None = None) -> dict:
    src = json.load(open(os.path.join(WEB, "of_days.json"), encoding="utf-8"))
    P, F = price(), flow()
    was = {r["d"]: r for r in (old or {}).get("days", [])}
    piv = {k: P.pivot_table(index="day", columns="s", values=k) for k in ("open", "high", "low", "close")}
    rng5 = (piv["high"] - piv["low"])
    q = lambda a, f: np.stack([f(a[:, i * 3:i * 3 + 3], axis=1) for i in range(26)], 1)
    hi, lo = q(piv["high"].reindex(columns=range(78)).to_numpy(), _max), q(piv["low"].reindex(columns=range(78)).to_numpy(), _min)
    normal = np.nanmedian((hi - lo), axis=0)                      # usual points of each quarter hour over the last 400 days
    row_of = {d: i for i, d in enumerate(piv["close"].index)}
    rows, N, O, C, used = [], [], [], [], []
    for r in src["days"]:
        day, net, vol = r[0], int(r[1]), int(r[2])
        if day not in row_of:
            continue
        o5, c5 = piv["open"].loc[day].reindex(range(78)).to_numpy(), piv["close"].loc[day].reindex(range(78)).to_numpy()
        if np.isnan(o5[0]):
            continue
        last = int(np.where(~np.isnan(c5))[0][-1])
        cl = pd.Series(c5).ffill().to_numpy()
        i = row_of[day]
        fast = np.nan_to_num((hi[i] - lo[i]) / normal, nan=0.0)
        row = {"d": day, "net": net, "vol": vol, "o": float(o5[0]), "c": float(cl[last]), "short": int(last < 77),
               "px": [int(round(cl[3 * k + 2] - o5[0])) for k in range(26)], "fast": [round(float(x), 1) for x in fast], "cum": None}
        f = F.get(day)
        if f is not None and abs(f[0].sum() - net) <= max(5, 0.02 * vol):
            row["cum"] = [int(x) for x in np.cumsum(f[0])[2::3]]
            if last == 77 and not np.isnan(o5).any():
                N.append(f[0]); O.append(o5); C.append(cl); used.append(day)
        elif day in was and was[day].get("cum") and was[day]["net"] == net:
            row["cum"] = was[day]["cum"]
        rows.append(row)
    if len(rows) < 20:
        raise ValueError("only %d recorded days" % len(rows))
    full = [r for r in rows if not r["short"]]
    mv, nt = np.array([r["c"] - r["o"] for r in full]), np.array([r["net"] for r in full], float)
    ok = (mv != 0) & (nt != 0)
    ag = np.sign(mv) == np.sign(nt)
    whole = {"n": int(ok.sum()), "same": int((ag & ok).sum()), "ci": boot(ag[:, None], ok[:, None]), "r": round(float(np.corrcoef(mv, nt)[0, 1]), 2),
             "up": int((mv > 0).sum()), "buy": int((nt > 0).sum())}
    # the day after: only when the next exchange day is recorded too
    alld = sorted(row_of)
    nx = [(full[i]["net"], full[i + 1]["c"] - full[i + 1]["o"]) for i in range(len(full) - 1) if alld.index(full[i + 1]["d"]) == alld.index(full[i]["d"]) + 1]
    nd = {"n": len(nx), "same": sum(a * b > 0 for a, b in nx), "up": sum(b > 0 for _a, b in nx)}
    if len(used) >= 20:
        same, basis = agree(np.array(N), np.array(O), np.array(C)), {"n": len(used), "from": used[0], "to": used[-1]}
    elif old and old.get("same"):
        same, basis = old["same"], old["basis"]
    else:
        raise ValueError("no 5-minute recording and no earlier file")
    miss = []
    for a, b in zip(rows, rows[1:]):
        k = alld.index(b["d"]) - alld.index(a["d"]) - 1
        if k > 0:
            miss.append({"after": a["d"], "before": b["d"], "n": k})
    return {"v": 1, "made": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%MZ"), "from": rows[0]["d"], "to": rows[-1]["d"], "n": len(rows),
            "shaped": sum(r["cum"] is not None for r in rows), "days": rows, "miss": miss, "same": same, "basis": basis, "day": whole, "nextDay": nd,
            "source": "NQ futures order flow recorded trade by trade, 9:30 AM to 4 PM New York; NQ futures 5-minute prices",
            "notes": ["Bought = the buyer took the seller's price, sold = the seller took the buyer's price. Every trade has both a buyer and a seller."]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    old = None
    try:
        old = json.load(open(OUT, encoding="utf-8"))
    except (OSError, ValueError):
        pass
    try:
        d = build(old)
    except Exception as e:  # noqa: BLE001
        print("river: kept the last good file:", e)
        return 0 if os.path.exists(a.out) else 1
    raw = json.dumps(d, separators=(",", ":"), allow_nan=False)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(raw)
    os.replace(a.out + ".tmp", a.out)
    print("river: %d days %s to %s, %d with a shape, %d KB" % (d["n"], d["from"], d["to"], d["shaped"], len(raw) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
