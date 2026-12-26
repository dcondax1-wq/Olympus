"""One row per NQ session, every column with the time of day it is known (no look-ahead), from the futures 5m bars.

`Table.cols[id]` = float array over `Table.days`. `FEATURES[id]` = {label, unit, knownAt, from?}: `knownAt` = the first moment
(ET, "HH:MM") the number exists; `from` = for an outcome, when its window starts. A condition may only use a feature whose
knownAt is at or before the start of what it predicts (grammar.check).
Lane a-market's sessions.json, when present, adds extra condition columns (never outcomes: their windows are not stated)."""
from __future__ import annotations

import functools
import json
import os

import numpy as np
import pandas as pd

from . import OUT, ROOT
from kit import bars as B

NS = 276                                     # 5m slots 18:00 .. 16:55
FEATURES: dict = {}


def slot(hhmm: str) -> int:
    h, m = map(int, hhmm.split(":"))
    return ((h * 60 + m - 1080) % 1440) // 5


def hhmm(s: int) -> str:
    m = (1080 + s * 5) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def when(k: str) -> int:
    """minutes since 18:00 ET the evening before, so times sort inside a session."""
    h, m = map(int, k.split(":"))
    return (h * 60 + m - 1080) % 1440


def _f(id, label, unit, known, start=None):
    FEATURES[id] = {"id": id, "label": label, "unit": unit, "knownAt": known, **({"from": start} if start else {})}


class Table:
    pass


def _sh(x, k=1):
    r = np.full(len(x), np.nan)
    r[k:] = x[:-k]
    return r


def _roll(x, n, how="mean"):
    return getattr(pd.Series(x).rolling(n, min_periods=max(5, n // 2)), how)().to_numpy()


def _prior_close(name, days):
    """daily index file value of the last date strictly before each session (published after the close)."""
    d = B.context_1d(name)
    d = d[~d.index.duplicated(keep="last")].sort_index()
    j = np.searchsorted(d.index.values.astype("datetime64[D]"), days.values.astype("datetime64[D]"), side="left") - 1
    c = d["close"].to_numpy(float)
    a = np.where(j >= 0, c[np.clip(j, 0, None)], np.nan)
    b = np.where(j >= 1, c[np.clip(j - 1, 0, None)], np.nan)
    return a, b


@functools.lru_cache(maxsize=1)
def load() -> Table:
    b = B.load_bars("NQ", "5m")
    n_r = b[b.rth].groupby("day").size()
    days = pd.DatetimeIndex(n_r[n_r >= 36].index)               # keeps early closes (13:00), drops holidays
    x = b[b.day.isin(days)]
    di = days.get_indexer(x["day"])
    si = (((x["mod"].to_numpy() - 1080) % 1440) // 5).astype(int)
    ok = si < NS
    M = {}
    for k, c in (("T", "t"), ("O", "open"), ("H", "high"), ("L", "low"), ("C", "close"), ("V", "volume")):
        a = np.full((len(days), NS), np.nan)
        a[di[ok], si[ok]] = x[c].to_numpy(float)[ok]
        M[k] = a
    t = Table()
    t.days, t.M = days, M
    t.iso = np.array([d.strftime("%Y-%m-%d") for d in days])
    O, H, L, C, V = (M[k] for k in "OHLCV")
    s = slot
    F = {}
    with np.errstate(all="ignore"):
        import warnings
        warnings.simplefilter("ignore", RuntimeWarning)

        def hi(a, z): return np.nanmax(H[:, s(a):s(z)], axis=1)
        def lo(a, z): return np.nanmin(L[:, s(a):s(z)], axis=1)
        def at(a): return O[:, s(a)]
        def last(z):                                             # last close before z (early closes: the last one there is)
            c = pd.DataFrame(C[:, s("09:30"):s(z)]).ffill(axis=1).to_numpy()
            return c[:, -1]
        r_o = np.where(np.isnan(at("09:30")), O[:, s("09:35")], at("09:30"))
        rh, rl, rc = np.nanmax(H[:, s("09:30"):s("16:00")], 1), np.nanmin(L[:, s("09:30"):s("16:00")], 1), last("16:00")
        rng = rh - rl
        atr = _sh(_roll(rng, 20))                                # 20 prior sessions' cash range
        t.atr = atr
        ph, pl, pc, po = _sh(rh), _sh(rl), _sh(rc), _sh(r_o)
        onh, onl = np.nanmax(H[:, :s("09:30")], 1), np.nanmin(L[:, :s("09:30")], 1)
        ash, asl = np.nanmax(H[:, :s("02:00")], 1), np.nanmin(L[:, :s("02:00")], 1)
        ldh, ldl = hi("03:00", "08:30"), lo("03:00", "08:30")
        eo = pd.DataFrame(O[:, :24]).bfill(axis=1).to_numpy()[:, 0]
        t.lv = {"pdh": ph, "pdl": pl, "pdc": pc, "onh": onh, "onl": onl, "ash": ash, "asl": asl, "ldh": ldh, "ldl": ldl}
        t.lv_known = {"pdh": "18:00", "pdl": "18:00", "pdc": "18:00", "onh": "09:30", "onl": "09:30", "ash": "02:00", "asl": "02:00",
                      "ldh": "08:30", "ldl": "08:30"}

        def put(id, v, label, unit, known, start=None):
            F[id] = np.where(np.isfinite(v), v, np.nan).astype(float)
            _f(id, label, unit, known, start)
        A = atr
        # ---- known before or at the cash open
        put("on_range", (onh - onl) / A, "overnight range", "of a normal day", "09:30")
        put("on_ret", (r_o - eo) / A, "overnight move", "of a normal day", "09:30")
        put("on_pos", (r_o - onl) / (onh - onl), "where it opens inside the overnight range", "0 low, 1 high", "09:30")
        put("gap", (r_o - pc) / A, "gap from yesterday's close", "of a normal day", "09:30")
        put("gap_abs", np.abs(r_o - pc) / A, "size of the gap", "of a normal day", "09:30")
        put("open_loc", np.where(r_o > ph, 1.0, np.where(r_o < pl, -1.0, np.where(np.isnan(ph), np.nan, 0.0))),
            "open against yesterday's range", "1 above, 0 inside, -1 below", "09:30")
        put("asia_range", (ash - asl) / A, "Asia range", "of a normal day", "02:00")
        put("london_range", (ldh - ldl) / A, "London range", "of a normal day", "08:30")
        put("london_took_asia", np.where(ldh > ash, 1.0, 0) - np.where(ldl < asl, 1.0, 0), "London broke Asia's range",
            "1 up only, -1 down only, 0 both or none", "08:30")
        put("on_took_pdh", (onh > ph).astype(float), "overnight traded above yesterday's high", "1 yes", "09:30")
        put("on_took_pdl", (onl < pl).astype(float), "overnight traded below yesterday's low", "1 yes", "09:30")
        put("prev_ret", _sh((rc - r_o) / A), "yesterday's open to close", "of a normal day", "18:00")
        put("prev_range", _sh(rng / A), "yesterday's range", "of a normal day", "18:00")
        put("prev_close_pos", _sh((rc - rl) / rng), "where yesterday closed in its range", "0 low, 1 high", "18:00")
        put("prev_eff", _sh(np.abs(rc - r_o) / rng), "how one-way yesterday was", "0 to 1", "18:00")
        put("prev_last_hour", _sh((rc - at("15:00")) / A), "yesterday's last hour", "of a normal day", "18:00")
        put("ret5", (pc - _sh(rc, 6)) / A, "last five days' move", "of a normal day", "18:00")
        put("ret20", (pc - _sh(rc, 21)) / A, "last twenty days' move", "of a normal day", "18:00")
        put("vs_ma20", (pc - _sh(_roll(rc, 20))) / A, "yesterday's close against the 20-day average", "of a normal day", "18:00")
        put("range_trend", _sh(_roll(rng, 5) / _roll(rng, 20)), "last 5 days' range against 20 days", "ratio", "18:00")
        nr = pd.Series(rng).rolling(7).min().to_numpy()
        put("nr7", _sh((rng <= nr).astype(float)), "yesterday was the narrowest of 7 days", "1 yes", "18:00")
        put("inside_day", _sh(((rh < _sh(rh)) & (rl > _sh(rl))).astype(float)), "yesterday was an inside day", "1 yes", "18:00")
        up = np.sign(rc - _sh(rc))
        streak = np.zeros(len(up))
        for i in range(1, len(up)):
            streak[i] = up[i] if up[i] != np.sign(streak[i - 1]) else streak[i - 1] + up[i]
        put("streak", _sh(streak), "closes in a row", "+ up, - down", "18:00")
        vx, vx1 = _prior_close("VIX", days)
        vn, _ = _prior_close("VXN", days)
        put("vix", vx, "VIX, last close", "points", "18:00")
        put("vix_chg", (vx - vx1) / vx1 * 100, "VIX change, last close", "%", "18:00")
        put("vxn_vix", vn - vx, "Nasdaq fear above S&P fear (VXN - VIX)", "points", "18:00")
        put("vix_rel", vx / _sh(_roll(vx, 20)), "VIX against its 20-day average", "ratio", "18:00")
        put("dow", days.dayofweek.to_numpy() + 1.0, "weekday", "1 Monday to 5 Friday", "18:00")
        put("month", days.month.to_numpy() * 1.0, "month", "1 to 12", "18:00")
        dom = pd.Series(np.arange(len(days))).groupby([days.year, days.month]).cumcount().to_numpy() + 1.0
        put("tdom", dom, "trading day of the month", "count", "18:00")
        wk3 = np.array([(d.day - 1) // 7 == 2 for d in (days + pd.to_timedelta(4 - days.dayofweek.to_numpy(), unit="D"))])
        put("opex_week", wk3.astype(float), "monthly options expiry week", "1 yes", "18:00")
        ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
        for id, pat, lab in (("cpi_day", "CPI", "CPI day"), ("jobs_day", "Non-Farm", "jobs report day"), ("fomc_day", "FOMC rate", "Fed decision day"),
                             ("ppi_day", "PPI", "PPI day")):
            put(id, np.isin(t.iso, ev[ev.event.str.contains(pat)].date.to_numpy()).astype(float), lab, "1 yes", "18:00")
        put("news_day", np.maximum.reduce([F[k] for k in ("cpi_day", "jobs_day", "fomc_day", "ppi_day")]), "big news day (CPI, PPI, jobs, Fed)", "1 yes", "18:00")
        vr = np.nansum(V[:, :s("09:30")], 1)
        put("on_vol", vr / _sh(_roll(vr, 20, "median")), "overnight volume against the last 20 nights", "ratio", "09:30")
        # ---- known during the cash session
        for z, tag, lab in (("09:35", "f5", "first 5 minutes"), ("09:45", "f15", "first 15 minutes"), ("10:00", "f30", "first 30 minutes"), ("10:30", "f60", "first hour")):
            put(f"{tag}_ret", (last(z) - r_o) / A, f"{lab}: move", "of a normal day", z)
            put(f"{tag}_range", (hi("09:30", z) - lo("09:30", z)) / A, f"{lab}: range", "of a normal day", z)
        put("f30_eff", np.abs(last("10:00") - r_o) / (hi("09:30", "10:00") - lo("09:30", "10:00")), "first 30 minutes: how one-way", "0 to 1", "10:00")
        v30 = np.nansum(V[:, s("09:30"):s("10:00")], 1)
        put("f30_vol", v30 / _sh(_roll(v30, 20, "median")), "first 30 minutes: volume against 20 days", "ratio", "10:00")
        put("gap_filled_10", np.where(r_o > pc, lo("09:30", "10:00") <= pc, hi("09:30", "10:00") >= pc).astype(float), "gap filled by 10:00", "1 yes", "10:00")
        put("took_onh_10", (hi("09:30", "10:00") > onh).astype(float), "overnight high broken by 10:00", "1 yes", "10:00")
        put("took_onl_10", (lo("09:30", "10:00") < onl).astype(float), "overnight low broken by 10:00", "1 yes", "10:00")
        put("am_ret", (last("12:00") - r_o) / A, "morning move (to 12:00)", "of a normal day", "12:00")
        put("am_range", (hi("09:30", "12:00") - lo("09:30", "12:00")) / A, "morning range (to 12:00)", "of a normal day", "12:00")
        put("day_ret_15", (last("15:00") - r_o) / A, "day so far at 15:00", "of a normal day", "15:00")
        put("day_pos_15", (last("15:00") - lo("09:30", "15:00")) / (hi("09:30", "15:00") - lo("09:30", "15:00")), "place in the day's range at 15:00", "0 low, 1 high", "15:00")
        # ---- outcomes (window start in `from`)
        full = np.nansum(~np.isnan(C[:, s("09:30"):s("16:00")]), 1) >= 72

        def out(id, v, label, unit, a, z="16:00"):
            put(id, np.where(full, v, np.nan), label, unit, z, a)
        out("o_day", (rc - r_o) / A, "open to close", "of a normal day", "09:30")
        out("o_30", (last("10:00") - r_o) / A, "09:30 to 10:00", "of a normal day", "09:30", "10:00")
        out("o_60", (last("10:30") - r_o) / A, "09:30 to 10:30", "of a normal day", "09:30", "10:30")
        out("o_10_16", (rc - at("10:00")) / A, "10:00 to the close", "of a normal day", "10:00")
        out("o_1030_16", (rc - at("10:30")) / A, "10:30 to the close", "of a normal day", "10:30")
        out("o_12_16", (rc - at("12:00")) / A, "12:00 to the close", "of a normal day", "12:00")
        out("o_15_16", (rc - at("15:00")) / A, "the last hour", "of a normal day", "15:00")
        out("o_range", rng / A, "the day's range", "of a normal day", "09:30")
        out("o_eff", np.abs(rc - r_o) / rng, "how one-way the day is", "0 to 1", "09:30")
        out("o_range_pm", (hi("12:00", "16:00") - lo("12:00", "16:00")) / A, "afternoon range", "of a normal day", "12:00")
        out("o_fill", np.where(r_o > pc, rl <= pc, rh >= pc).astype(float), "gap filled by the close", "1 yes", "09:30")
        out("o_both", ((hi("10:00", "16:00") > hi("09:30", "10:00")) & (lo("10:00", "16:00") < lo("09:30", "10:00"))).astype(float),
            "both sides of the first 30 minutes broken", "1 yes", "10:00")
    # the volume seam (data/SEAMS.md): MNQ volume from 2026-10-17 on; blank the 20 sessions whose look-back mixes both sides
    j = int(np.searchsorted(t.iso, "2026-10-17"))
    for k in ("on_vol", "f30_vol"):
        F[k][j:j + 20] = np.nan
    # a "luck world" (deepfield luck): the direction of every session is flipped by a coin, so no rule can truly know it
    t.flip = None
    if os.environ.get("DEEPFIELD_LUCK"):
        t.flip = np.random.default_rng(int(os.environ["DEEPFIELD_LUCK"])).choice([-1, 1], len(days))
        for k in ("o_day", "o_30", "o_60", "o_10_16", "o_1030_16", "o_12_16", "o_15_16"):
            F[k] = F[k] * t.flip
    F["atr"] = atr
    _f("atr", "normal day range (20 sessions)", "points", "18:00")
    t.cols = F
    _merge_market(t)
    return t


def _merge_market(t, folder=None):
    """extra condition columns from lane a-market (ids prefixed m_), only those with a clock time of 16:00 the day before .. 15:55."""
    t.market = 0
    folder = folder or OUT
    try:
        S = json.load(open(os.path.join(folder, "sessions.json"), encoding="utf-8"))
        D = {f["id"]: f for f in json.load(open(os.path.join(folder, "features.json"), encoding="utf-8"))["features"]}
        ix = {r[0]: r for r in S["rows"]}
    except (OSError, ValueError, KeyError, IndexError):
        return
    have = [v for k, v in t.cols.items() if not k.startswith("o_")]
    for j, id in enumerate(S["cols"]):
        f = D.get(id)
        k = str((f or {}).get("knownAt", ""))
        if j == 0 or id in ("px_open", "atr14_pts") or len(k) != 5 or not k[:2].isdigit() or not k < "15:55":
            continue
        k = "18:00" if k == "00:00" else k                        # their 00:00 = known from the session before
        v = np.array([r[j] if (r := ix.get(d)) is not None and isinstance(r[j], (int, float)) else np.nan for d in t.iso], float)
        if np.isfinite(v).sum() < 400 or np.unique(v[np.isfinite(v)]).size < 2 or any(_same(v, h) for h in have):
            continue                                              # the same number under another name would only waste tries
        have.append(v)
        t.cols["m_" + id] = v
        FEATURES["m_" + id] = {"id": "m_" + id, "label": f["label"][:1].lower() + f["label"][1:] if f["label"][1:2].islower() else f["label"],
                               "unit": "1 yes" if f.get("unit") == "0/1" else f.get("unit", ""), "knownAt": k}
        t.market += 1


def _same(a, b):
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < 300:
        return False
    x, y = pd.Series(a[m]).rank().to_numpy(), pd.Series(b[m]).rank().to_numpy()
    return x.std() > 0 and y.std() > 0 and abs(np.corrcoef(x, y)[0, 1]) > 0.88


def between(t, a, z):
    return (t.iso >= a) & (t.iso <= z)
