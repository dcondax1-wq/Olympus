"""Data hub "storm" (wave 12-26, d-fear): the VIX close of every day since 1990 as weather, and what each kind of weather turned into.

    python -X utf8 tools/hubs/storm_build.py            # FRED VIXCLS + NASDAQCOM (2 requests) -> tools/web_public/nq/hubs/storm.json
    python -X utf8 tools/hubs/storm_build.py --offline  # keeps the last good file

After-numbers: Nasdaq Composite (FRED, price only) from the close of the day, since 1990; the NQ row uses this repo's NQ futures bars, since 2021.
Every average sits next to the plain average of all days, its day count, and a luck check (the same pattern slid to 2,000 random places)."""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fear_core as F  # noqa: E402

BANDS = [("Glassy", 0, 13), ("Calm", 13, 17), ("Breezy", 17, 22), ("Rough", 22, 30), ("Storm", 30, 40), ("Hurricane", 40, 999)]
NAMES = {"1990-08": "Kuwait invaded", "1991-01": "Gulf War starts", "1997-10": "Asian crisis", "1998-10": "Russia and LTCM", "2001-09": "September 11", "2002-08": "Dot-com low", "2008-11": "Bank crisis",
         "2010-05": "Flash crash", "2011-08": "US downgrade", "2015-08": "China scare", "2018-02": "Volatility funds blow up", "2018-12": "Rate fear", "2020-03": "Covid", "2020-10": "Election and Covid",
         "2022-03": "Ukraine and rates", "2024-08": "Yen unwind", "2025-04": "Tariffs"}


def ahead(c: np.ndarray, n: int) -> np.ndarray:
    r = np.full(len(c), np.nan); r[:-n] = c[n:] / c[:-n] - 1
    return r


def pc(v) -> int | None:
    return round(100 * float(v)) if np.isfinite(v) else None


def cell(r: np.ndarray, m: np.ndarray) -> dict:
    x = r[m & np.isfinite(r)]
    return {"avg": round(100 * float(x.mean()), 1), "up": round(100 * float((x > 0).mean())), "n": len(x)} if len(x) else {"avg": None, "up": None, "n": 0}


def spells(f: np.ndarray, gap: int) -> list:
    """Separate stretches: days that are on, joined when fewer than `gap` sessions apart."""
    out = []
    for i in np.flatnonzero(f):
        if out and i - out[-1][1] <= gap: out[-1][1] = int(i)
        else: out.append([int(i), int(i)])
    return out


def make(vix: pd.Series, comp: pd.Series, nq: pd.Series) -> dict:
    v = vix[vix.index >= "1990-01-01"]; c = comp.reindex(v.index).ffill().to_numpy(); x = v.to_numpy(); ix = v.index; every = np.ones(len(x), bool)
    r = {n: ahead(c, n) for n in (21, 63, 252)}; bands = []
    for name, lo, hi in BANDS:
        m = (x >= lo) & (x < hi)
        bands.append({"name": name, "lo": lo, "hi": hi if hi < 999 else None, "share": round(100 * float(m.mean()), 1), "days": int(m.sum()), "spells": len(spells(m, 21)),
                      "m1": cell(r[21], m), "m3": cell(r[63], m), "y1": cell(r[252], m), "luck_m1": F.shift_p(m, r[21]), "luck_y1": F.shift_p(m, r[252])})
    storms = []
    for a, b in spells(x >= 35, 63):
        k = a + int(np.argmax(x[a:b + 1])); pk = max(0, k - 252); hi = pk + int(np.argmax(c[pk:k + 1])); calm = np.flatnonzero(x[k:] < 20)
        storms.append({"d": str(ix[k].date()), "i": k, "vix": round(float(x[k]), 1), "days30": int((x[a:b + 1] >= 30).sum()), "fall": round(100 * (c[k] / c[hi] - 1)), "name": NAMES.get(str(ix[k].date())[:7], ix[k].strftime("%B %Y")),
                       "first": str(ix[a].date()), "f3": pc(r[63][a]), "f12": pc(r[252][a]), "more": pc(c[a:a + 253].min() / c[a] - 1),
                       "calm_days": int(calm[0]) if len(calm) else None})
    fut = np.array([x[i + 1:i + 64].max() if i + 63 < len(x) else np.nan for i in range(len(x))]); ok = np.isfinite(fut); st30 = fut >= 30
    turn = {b["name"]: round(100 * float(st30[ok & (x >= lo) & (x < hi)].mean())) for b, (_, lo, hi) in zip(bands, BANDS)}; turn["all"] = round(100 * float(st30[ok].mean()))
    q = vix.reindex(nq.index).ffill().to_numpy(); nc = nq.to_numpy(); nr = ahead(nc, 21); mv = np.abs(np.r_[nc[1:] / nc[:-1] - 1, np.nan])
    ng = [{"name": n, **{"m1": cell(nr, (q >= lo) & (q < hi)), "day": round(100 * float(np.nanmean(mv[(q >= lo) & (q < hi)])), 2) if ((q >= lo) & (q < hi)).sum() > 5 else None}} for n, lo, hi in (("Calm, under 17", 0, 17), ("Middle, 17 to 22", 17, 22), ("Rough, 22 and up", 22, 999))]
    wk = v.groupby(v.index.to_period("W-FRI")).max(); w0 = wk.index[0].start_time                     # the view: the highest close of each week, no gaps
    wk = wk.reindex(pd.period_range(wk.index[0], wk.index[-1], freq="W-FRI")).ffill()
    f12 = [z["f12"] for z in storms if z["f12"] is not None]; m30 = x >= 30; quiet = x < 17
    one = np.zeros(len(x), bool); one[[a for a, _ in spells(m30, 63)]] = True                         # each storm once, from its first close at 30 or above
    last = float(x[-1]); bi = next(i for i, (_, lo, hi) in enumerate(BANDS) if lo <= last < hi)
    return {"id": "storm", "v": 1, "built": F.now(), "asof": str(ix[-1].date()), "from": str(ix[0].date()), "source": "FRED VIXCLS (Cboe), NASDAQCOM; NQ futures bars of this site",
            "last": round(last, 2), "band": BANDS[bi][0], "calmer_than": round(100 * float((x > last).mean())), "bands": bands, "all": {"m1": cell(r[21], every), "m3": cell(r[63], every), "y1": cell(r[252], every)},
            "storms": storms, "to_storm": turn, "nq": {"from": str(nq.index[0].date()), "to": str(nq.index[-1].date()), "rows": ng, "all": {"m1": cell(nr, np.ones(len(nr), bool)), "day": round(100 * float(np.nanmean(mv)), 2)}},
            "s30": {"m1": cell(r[21], m30), "m3": cell(r[63], m30), "y1": cell(r[252], m30), "once": {"y1": cell(r[252], one), "m1": cell(r[21], one), "ups": int((r[252][one & np.isfinite(r[252])] > 0).sum())}, "days": int(m30.sum()), "spells": len(spells(m30, 63)), "luck_m1": F.shift_p(m30, r[21]), "luck_y1": F.shift_p(m30, r[252])},
            "quiet": {"m1": cell(r[21], quiet), "y1": cell(r[252], quiet), "luck_y1": F.shift_p(quiet, r[252])}, "first": {"n": len(f12), "up": sum(z > 0 for z in f12), "mid": round(float(np.median(f12))), "worst_more": min(z["more"] for z in storms)},
            "season": season([int(z["d"][5:7]) for z in storms]), "w0": str(w0.date()), "week": [round(float(z), 1) for z in wk]}


def season(m: list) -> dict:
    """The four months in a row with the most storm peaks, and how often 18 random months would bunch up as much (the best window is picked afterwards, so the check picks it too)."""
    win = lambda a: np.stack([sum((a == (k + j) % 12).astype(int) for j in range(4)).sum(axis=1) for k in range(12)], axis=1)
    o = win(np.array([m]) - 1)[0]; k = int(o.argmax()); g = np.random.default_rng(26).integers(0, 12, (20000, len(m)))
    return {"from": k + 1, "to": (k + 3) % 12 + 1, "k": int(o[k]), "n": len(m), "luck": round(float((win(g).max(axis=1) >= o[k]).mean()), 2)}


def build() -> dict:
    return make(F.fred("VIXCLS"), F.fred("NASDAQCOM"), F.nq_daily())


if __name__ == "__main__":
    raise SystemExit(F.run("storm", build))
