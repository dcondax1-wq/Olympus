"""Calibrated bar-based DELTA PROXY vs the real footprint days (night-1215-ofdata, research only, paper).

Question: how well can delta (aggressor buy - sell volume) be guessed from plain OHLCV bars - the only thing that exists for
2021-25 - so the order-flow lane (ofnew) can run 2021-25 with a KNOWN error instead of none?

Truth: the PC's real tick summaries (engine/ofsum NQ_bars5m: buy / sell by the quote rule) in data/pc_days/<day>/of/
(110 days 2026-07-23..12-11 tonight; restore: research/night-1215/ofdata/store -> data/of_store -> tools/of_backfill.restore()).
When the PC's 1-minute files (engine/of1m NQ_of1m) are here too, the per-MINUTE check runs as well.
Proxies, computed from TradingView NQ1! bars (data/NQ_1m.csv 2025-12-29.., data/NQ_5m.csv 2021-10..) AND, as a ceiling, from
the real bars' own OHLCV:
  tick   V * sign(c - o)
  clv    V * ((c - l) - (h - c)) / (h - l)                         (close location value)
  bvc    V * (2 * Phi(dc / sigma) - 1), dc = close - previous close, sigma = rolling std of dc over W bars (Easley, Lopez de
         Prado & O'Hara 2012); W in 50 / 100 / 390; Student-t(nu) variant
  blend  OLS of real delta on [bvc, clv, tick] fitted on the FIRST half of the days only, scored on the second half
Scores per 5 minutes and per 30 minutes (clock buckets), all hours and RTH 09:30-16:00 ET: Pearson r, sign agreement (bars with
|real delta| >= 5% of volume), slope k of real ~ k * proxy (fit half), residual sd as a share of real delta's sd, and the
session-cumulative delta r (RTH, per day). Split: the first half of the same-data days = fit, the second half = check (time order).

    python -X utf8 research/night-1215/ofdata/delta_proxy.py [--src data/pc_days] [--out research/night-1215/ofdata/proxy_results.json]

Use (ofnew): the path has a dash (not importable): run `--emit data/NQ_5m.csv --emit-out <scratch>/NQ_5m_dproxy.csv` to get a
per-bar `dproxy` (the calibrated blend, contracts) + `err_sd` (its known error) for any bar file, or copy `proxy_frame()`.
Volume-based proxies are NQ-volume calibrated: across the 2026-10-17 MNQ seam (data/SEAMS.md) use `dp` (points) or rescale.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HERE = os.path.dirname(os.path.abspath(__file__))
ET = ZoneInfo("America/New_York")
SPLIT = "2026-10-01"
WINDOWS = (50, 100, 390)


_ERF = np.vectorize(math.erf, otypes=[float])


def _phi(z):
    return 0.5 * (1.0 + _ERF(np.asarray(z, float) / math.sqrt(2.0)))


def _tcdf(z, nu=2.0):
    """Student-t CDF, nu = 2 only (closed form; no scipy on the PC)."""
    z = np.asarray(z, float)
    return 0.5 + z / (2.0 * np.sqrt(2.0 + z * z))


def proxy_frame(b: pd.DataFrame, windows=WINDOWS) -> pd.DataFrame:
    """b: time (unix s, bar open), open, high, low, close, volume (one contiguous series) -> proxy columns per bar."""
    o, h, l, c, v = (b[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    out = pd.DataFrame({"time": b["time"].to_numpy(np.int64), "volume": v})
    out["tick"] = v * np.sign(c - o)
    rng = h - l
    out["clv"] = np.where(rng > 0, v * ((c - l) - (h - c)) / np.where(rng > 0, rng, 1), 0.0)
    dc = np.diff(c, prepend=c[0])
    gap = np.diff(b["time"].to_numpy(np.int64), prepend=b["time"].iloc[0])
    dc = np.where(gap > 6 * 3600, c - o, dc)                     # a session break / weekend: use the bar's own body
    out["dp"] = dc                                               # price change in points (no volume: robust to volume mismatch)
    for w in windows:
        sd = pd.Series(dc).rolling(w, min_periods=max(10, w // 4)).std().to_numpy()
        z = np.where(sd > 0, dc / np.where(sd > 0, sd, 1), 0.0)
        out[f"bvc{w}"] = v * (2 * _phi(z) - 1)
        if w == 100:
            out["bvct100"] = v * (2 * _tcdf(z, 2.0) - 1)
            out["zsv100"] = z * np.sqrt(v)                       # z x sqrt(volume): BVC's sign and size, damped volume tails
    return out


# ------------------------------------------------------------------------------------------------ data
def real_5m(src: str) -> pd.DataFrame:
    rows = []
    for d in sorted(os.listdir(src)):
        p = os.path.join(src, d, "of", "NQ_bars5m.csv.gz")
        if os.path.exists(p):
            x = pd.read_csv(p, usecols=["t", "o", "h", "l", "c", "vol", "buy", "sell"])
            x["day"] = d
            rows.append(x)
    r = pd.concat(rows, ignore_index=True).drop_duplicates("t", keep="last").sort_values("t").reset_index(drop=True)
    r["delta"] = r.buy - r.sell
    return r


def real_1m(src: str) -> pd.DataFrame | None:
    rows = []
    for d in sorted(os.listdir(src)):
        p = os.path.join(src, d, "of", "NQ_of1m.csv.gz")
        if os.path.exists(p):
            x = pd.read_csv(p)
            x["day"] = d
            rows.append(x)
    if not rows:
        return None
    r = pd.concat(rows, ignore_index=True).drop_duplicates("t", keep="last").sort_values("t").reset_index(drop=True)
    r["delta"] = r.buy - r.sell
    return r


def tv(path: str) -> pd.DataFrame:
    return pd.read_csv(path).sort_values("time").drop_duplicates("time", keep="last").reset_index(drop=True)


def to_5m(p1: pd.DataFrame, cols) -> pd.DataFrame:
    g = p1.assign(t5=p1.time // 300 * 300).groupby("t5")
    return g[["volume", *cols]].sum().reset_index().rename(columns={"t5": "time"})


# ------------------------------------------------------------------------------------------------ scoring
def bucket30(df: pd.DataFrame, cols) -> pd.DataFrame:
    return df.assign(t30=df.time // 1800 * 1800).groupby("t30")[cols].sum().reset_index()


def rth(df: pd.DataFrame) -> pd.Series:
    t = pd.to_datetime(df.time, unit="s", utc=True).dt.tz_convert(ET)
    m = t.dt.hour * 60 + t.dt.minute
    return (m >= 570) & (m < 960) & (t.dt.weekday < 5)


def score(y, x, vol, fit_mask) -> dict:
    y, x, vol = np.asarray(y, float), np.asarray(x, float), np.asarray(vol, float)
    ok = np.isfinite(x) & np.isfinite(y)
    y, x, vol, fit_mask = y[ok], x[ok], vol[ok], np.asarray(fit_mask)[ok]
    out = {"n": int(len(y))}
    if len(y) < 30:
        return out
    r = float(np.corrcoef(x, y)[0, 1])
    big = np.abs(y) >= 0.05 * np.maximum(vol, 1)
    sign = float(np.mean(np.sign(x[big]) == np.sign(y[big]))) if big.any() else float("nan")
    xf, yf = x[fit_mask], y[fit_mask]
    k = float((xf @ yf) / (xf @ xf)) if (xf @ xf) > 0 else 0.0
    res = y[~fit_mask] - k * x[~fit_mask]
    out.update(r=round(r, 3), r_fit=round(float(np.corrcoef(xf, yf)[0, 1]), 3) if len(xf) > 30 else None,
               r_check=round(float(np.corrcoef(x[~fit_mask], y[~fit_mask])[0, 1]), 3) if (~fit_mask).sum() > 30 else None,
               sign=round(sign, 3), k=round(k, 4),
               resid_sd_share=round(float(np.std(res) / np.std(y[~fit_mask])), 3) if (~fit_mask).sum() > 30 else None)
    return out


def blend_fit(df: pd.DataFrame, fit_mask, cols=("dp", "zsv100", "bvc100", "clv")):
    X = df[list(cols)].to_numpy(float)
    y = df["delta"].to_numpy(float)
    beta, *_ = np.linalg.lstsq(X[fit_mask], y[fit_mask], rcond=None)
    return dict(zip(cols, [round(float(b), 5) for b in beta])), X @ beta


def evaluate(df: pd.DataFrame, cols, label: str) -> dict:
    """df: time, delta, volume (real), proxy columns. Per bar and per 30 min, all hours and RTH."""
    day = pd.to_datetime(df.time, unit="s", utc=True).dt.tz_convert(ET).dt.date.astype(str)
    fit = (day < SPLIT).to_numpy()
    coef, df["blend"] = blend_fit(df, fit)
    cols = [*cols, "blend"]
    res = {"label": label, "bars": int(len(df)), "fit_days": int(day[fit].nunique()), "check_days": int(day[~fit].nunique()),
           "blend_coef": coef}
    for scope, m in (("all", np.ones(len(df), bool)), ("rth", rth(df).to_numpy())):
        d = df[m]
        res[f"{label}_{scope}"] = {c: score(d.delta, d[c], d.real_vol, fit[m]) for c in cols}
        b = bucket30(d, ["delta", "real_vol", *cols])
        fb = (pd.to_datetime(b.t30, unit="s", utc=True).dt.tz_convert(ET).dt.date.astype(str) < SPLIT).to_numpy()
        res[f"30m_{scope}"] = {c: score(b.delta, b[c], b.real_vol, fb) for c in cols}
    d = df[rth(df).to_numpy()].assign(day=day[rth(df).to_numpy()].to_numpy())
    cum = d.groupby("day")[["delta", *cols]].sum()
    fd = (cum.index < SPLIT)
    res["session_rth"] = {c: score(cum.delta, cum[c], d.groupby("day").real_vol.sum(), fd) for c in cols}
    return res


def emit(path: str, out_csv: str, results: str) -> int:
    """Per-bar calibrated delta proxy for any OHLCV bar file: time, dproxy (the fitted blend, contracts), dp, bvc100, err_sd
    (the residual sd of real delta around it, as fitted: the KNOWN error to add as noise in a robustness run)."""
    res = json.load(open(results, encoding="utf-8"))
    key = "B_tv1m_to5m" if "1m" in os.path.basename(path) else "A_tv5m"
    coef = res[key]["blend_coef"]
    f = proxy_frame(tv(path))
    f["dproxy"] = sum(f[c] * float(v) for c, v in coef.items())
    share = float(res[key]["5m_rth"]["blend"]["resid_sd_share"])
    f["err_sd"] = share * f["dproxy"].rolling(500, min_periods=50).std() / max(1e-9, float(res[key]["5m_rth"]["blend"]["r"]))
    f[["time", "dproxy", "dp", "bvc100", "err_sd"]].round(2).to_csv(out_csv, index=False)
    print(f"wrote {out_csv}: {len(f)} bars, coefficients {coef} ({key})")
    return 0


def main(argv=None) -> int:
    global SPLIT                                                     # fit = the first half of the same-data days, check = the rest
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.join(ROOT, "data", "pc_days"))
    ap.add_argument("--out", default=os.path.join(HERE, "proxy_results.json"))
    ap.add_argument("--emit", default=None, help="a bar file (time,open,high,low,close,volume): write its calibrated proxy")
    ap.add_argument("--emit-out", default=None, help="with --emit: the output CSV (default <file>_dproxy.csv in the scratch dir)")
    a = ap.parse_args(argv)
    if a.emit:
        return emit(a.emit, a.emit_out or os.path.splitext(os.path.basename(a.emit))[0] + "_dproxy.csv", a.out)
    real = real_5m(a.src)
    pcols = ["tick", "clv", "dp", "zsv100", *[f"bvc{w}" for w in WINDOWS], "bvct100"]
    out = {"truth_days": int(real.day.nunique()), "first": real.day.min(), "last": real.day.max(), "split": SPLIT}

    # A. 5m TradingView bars (what 2021-25 has)
    t5 = proxy_frame(tv(os.path.join(ROOT, "data", "NQ_5m.csv")))
    j = real[["t", "delta", "vol", "day"]].rename(columns={"t": "time", "vol": "real_vol"}).merge(t5, on="time", how="inner")
    out["vol_r_tv5_all_days"] = round(float(np.corrcoef(j.volume, j.real_vol)[0, 1]), 3)
    # same-data check: a day counts only when TradingView's volume IS the PC's (r >= 0.98, ratio 0.9-1.1). Other days = another
    # contract around a roll, or the PC's recorder missed part of the day; their delta is not comparable bar by bar.
    q = j.groupby("day").apply(lambda g: pd.Series({"r": np.corrcoef(g.volume, g.real_vol)[0, 1] if len(g) > 20 else 0.0,
                                                    "ratio": g.volume.sum() / max(1, g.real_vol.sum())}), include_groups=False)
    good = set(q[(q.r >= 0.98) & (q.ratio.between(0.9, 1.1))].index)
    out["days_same_data"] = len(good)
    out["days_dropped"] = sorted(set(q.index) - good)
    # E. the days after the data seam (data/SEAMS.md: from 2026-10-17 data/NQ_*.csv are the PC's MNQ chart, MNQ volume): the
    # volume-free proxy dp (points) still works there; the volume-based ones need a rescale (MNQ ~4-5x NQ)
    jb = real[~real.day.isin(good)][["t", "delta", "vol", "day"]].rename(columns={"t": "time", "vol": "real_vol"}).merge(t5, on="time")
    if len(jb) > 100:
        fit_e = (jb.day < sorted(jb.day.unique())[len(jb.day.unique()) // 2]).to_numpy()
        out["E_after_seam_dp"] = {"days": int(jb.day.nunique()), "5m_all": score(jb.delta, jb.dp, jb.real_vol, fit_e),
                                  "5m_rth": score(jb[rth(jb).to_numpy()].delta, jb[rth(jb).to_numpy()].dp, jb[rth(jb).to_numpy()].real_vol,
                                                  fit_e[rth(jb).to_numpy()])}
    real = real[real.day.isin(good)].reset_index(drop=True)
    kept = sorted(good)
    SPLIT = kept[len(kept) // 2]
    out["split"] = SPLIT
    j = j[j.day.isin(good)].drop(columns="day").reset_index(drop=True)
    out["vol_r_tv5"] = round(float(np.corrcoef(j.volume, j.real_vol)[0, 1]), 3)
    out["A_tv5m"] = evaluate(j, pcols, "5m")

    # B. 1m TradingView bars -> 5m (what 2026 has)
    t1 = tv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    p1 = proxy_frame(t1)
    p15 = to_5m(p1, pcols)
    j1 = real[["t", "delta", "vol"]].rename(columns={"t": "time", "vol": "real_vol"}).merge(p15, on="time", how="inner")
    out["B_tv1m_to5m"] = evaluate(j1, pcols, "5m")

    # C. ceiling: the proxy from the REAL bars' own OHLCV (no data mismatch)
    rb = real.rename(columns={"t": "time", "o": "open", "h": "high", "l": "low", "c": "close", "vol": "volume"})
    pr = proxy_frame(rb[["time", "open", "high", "low", "close", "volume"]])
    jr = real[["t", "delta", "vol"]].rename(columns={"t": "time", "vol": "real_vol"}).merge(pr, on="time")
    out["C_real5m_ceiling"] = evaluate(jr, pcols, "5m")

    # D. per minute (only when the PC's NQ_of1m files are here)
    r1 = real_1m(a.src)
    if r1 is not None:
        j2 = r1[["t", "delta", "vol"]].rename(columns={"t": "time", "vol": "real_vol"}).merge(p1, on="time", how="inner")
        out["D_tv1m_per_minute"] = evaluate(j2, pcols, "1m")
    else:
        out["D_tv1m_per_minute"] = "no NQ_of1m files yet (engine/of1m, switch data/of1m.on): per-minute truth arrives with them"

    json.dump(out, open(a.out, "w", encoding="utf-8"), indent=1, default=str)
    for key in ("A_tv5m", "B_tv1m_to5m", "C_real5m_ceiling"):
        e = out[key]
        print(f"\n{key}  ({e['bars']} bars, fit {e['fit_days']} days / check {e['check_days']} days)  blend {e['blend_coef']}")
        for sc in ("5m_all", "5m_rth", "30m_all", "30m_rth", "session_rth"):
            row = e.get(sc) or {}
            print(f"  {sc:12s} " + "  ".join(f"{c}: r {v.get('r')} chk {v.get('r_check')} sign {v.get('sign')}" for c, v in row.items()
                                              if c in ("tick", "bvc100", "dp", "zsv100", "blend")))
    print("\nvolume r (TV 5m vs real), same-data days:", out["vol_r_tv5"], "all days:", out["vol_r_tv5_all_days"],
          "| days kept", out["days_same_data"], "dropped", len(out["days_dropped"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
