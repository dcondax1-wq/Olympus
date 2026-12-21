"""Factor proof WITHOUT a stock price feed: the academic return series every factor paper is tested on.

Sources (plain downloads, honest User-Agent, no key):
- Kenneth R. French Data Library (Dartmouth): monthly value-weighted portfolios built from CRSP, all US stocks.
  Long-only BIG-cap legs (what the owner can actually buy): 6 portfolios ME x prior 12-2 (momentum), ME x prior 1-0
  (short-term reversal), ME x B/M (value), ME x OP (profitability), ME x INV (investment); quintiles on variance (low vol);
  the market (Mkt-RF + RF). Long-short factors too: UMD, ST_Rev, HML, RMW, CMA.
- AQR data sets: Quality-Minus-Junk (Asness, Frazzini & Pedersen 2019) and Betting-Against-Beta (Frazzini & Pedersen 2014),
  USA column, long-short only.

Test: in-sample 2010-2018, out-of-sample 2019-latest, every decade since 1963 for context, after a cost haircut per year
(Novy-Marx & Velikov 2016, "A Taxonomy of Anomalies and Their Trading Costs", RFS 29(1): high-turnover strategies pay most).
Verdict (long-only big-cap leg vs the market): works = beat the market after costs in BOTH halves and the out-of-sample edge
survives the deflated-Sharpe haircut for every test run; weak = positive out-of-sample only; no edge = otherwise.
Also: vs NQ futures (data/NQ_1d.csv, futures return + T-bill) over the months the repo has NQ bars.
"""
from __future__ import annotations

import io
import os
import re
import zipfile

import pandas as pd

from tools.stocks import backtest as B
from tools.stocks.common import ROOT, cpath, http_get

FF = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{}.zip"
AQR = "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/{}.xlsx"

# id -> (name, French file, long-only column, long-short source, cost %/yr long-only, signal id in the stock model, paper)
TESTS = {
    "mom_12_1": ("12-1 month momentum", "6_Portfolios_ME_Prior_12_2_CSV", "BIG HiPRIOR", ("ff", "F-F_Momentum_Factor_CSV", "Mom"), 1.0,
                 "Jegadeesh & Titman (1993), J. Finance 48(1); Carhart (1997), J. Finance 52(1)"),
    "rev_1m": ("Short-term reversal (1 month)", "6_Portfolios_ME_Prior_1_0_CSV", "BIG LoPRIOR", ("ff", "F-F_ST_Reversal_Factor_CSV", "ST_Rev"), 3.6,
               "Jegadeesh (1990), J. Finance 45(3); Lehmann (1990), QJE 105(1)"),
    "value": ("Value (book-to-market)", "6_Portfolios_2x3_CSV", "BIG HiBM", ("ff", "F-F_Research_Data_5_Factors_2x3_CSV", "HML"), 0.3,
              "Fama & French (1992), J. Finance 47(2); Lakonishok, Shleifer & Vishny (1994), J. Finance 49(5)"),
    "quality": ("Profitability / quality", "6_Portfolios_ME_OP_2x3_CSV", "BIG HiOP", ("ff", "F-F_Research_Data_5_Factors_2x3_CSV", "RMW"), 0.3,
                "Novy-Marx (2013), JFE 108(1); Fama & French (2015), JFE 116(1)"),
    "investment": ("Low asset growth (investment)", "6_Portfolios_ME_INV_2x3_CSV", "BIG LoINV", ("ff", "F-F_Research_Data_5_Factors_2x3_CSV", "CMA"), 0.3,
                   "Cooper, Gulen & Schill (2008), J. Finance 63(4); Fama & French (2015), JFE 116(1)"),
    "lowvol": ("Low volatility", "Portfolios_Formed_on_VAR_CSV", "Lo 20", ("aqr", "Betting-Against-Beta-Equity-Factors-Monthly", "BAB Factors"), 0.6,
               "Ang, Hodrick, Xing & Zhang (2006), J. Finance 61(1); Frazzini & Pedersen (2014), JFE 111(1)"),
    "qmj": ("Quality minus junk (AQR)", None, None, ("aqr", "Quality-Minus-Junk-Factors-Monthly", "QMJ Factors"), 1.0,
            "Asness, Frazzini & Pedersen (2019), Quality Minus Junk, Review of Accounting Studies 24(1)"),
}


def _get(url, name):
    p = cpath("academic", name)
    if not os.path.exists(p) or os.path.getsize(p) < 1000:
        b = http_get(url, timeout=120)
        with open(p, "wb") as fh:
            fh.write(b)
    with open(p, "rb") as fh:
        return fh.read()


def french(name: str, refresh=False) -> pd.DataFrame:
    """First monthly block of a French CSV zip -> DataFrame (index month-end, columns as in the file, in decimal)."""
    if refresh:
        try:
            os.remove(cpath("academic", name + ".zip"))
        except OSError:
            pass
    z = zipfile.ZipFile(io.BytesIO(_get(FF.format(name), name + ".zip")))
    txt = z.read(z.namelist()[0]).decode("latin-1")
    lines = txt.splitlines()
    out, cols = [], None
    for ln in lines:
        if cols is None:
            if ln.startswith(",") and len(ln.split(",")) >= 2 and ln.split(",")[1].strip():
                cols = [c.strip() for c in ln.split(",")[1:]]
            continue
        m = re.match(r"^\s*(\d{6})\s*,", ln)
        if not m:
            if out:
                break
            continue
        vals = [float(x) if x.strip() else float("nan") for x in ln.split(",")[1:]]
        out.append([m.group(1)] + vals)
    df = pd.DataFrame(out, columns=["ym"] + cols)
    df.index = pd.to_datetime(df.pop("ym"), format="%Y%m") + pd.offsets.MonthEnd(0)
    return df.where(df > -99) / 100.0


def aqr(name: str, sheet: str, col="USA") -> pd.Series:
    import openpyxl
    p = cpath("academic", name + ".xlsx")
    _get(AQR.format(name), name + ".xlsx")
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    ws = wb[sheet]
    hdr, rows = None, []
    for r in ws.iter_rows(values_only=True):
        if hdr is None:
            if r and r[0] == "DATE":
                hdr = list(r)
            continue
        if not r or r[0] is None:
            continue
        try:
            d = pd.to_datetime(r[0]) + pd.offsets.MonthEnd(0)
        except (ValueError, TypeError):
            continue
        v = r[hdr.index(col)]
        try:
            rows.append((d, float(v)))
        except (TypeError, ValueError):
            pass
    return pd.Series(dict(rows)).sort_index()


def nq_monthly() -> pd.Series:
    p = os.path.join(ROOT, "data", "NQ_1d.csv")
    if not os.path.exists(p):
        return pd.Series(dtype=float)
    d = pd.read_csv(p)
    s = pd.Series(d["close"].values, index=pd.to_datetime(d["time"], unit="s"))
    m = s.resample("ME").last()
    return m.pct_change().dropna().iloc[:-1] if len(m) > 2 else pd.Series(dtype=float)


def _win(x: pd.Series, a, b=None):
    return x[(x.index >= a) & ((x.index <= b) if b is not None else True)]


def _stats(r: pd.Series, mkt: pd.Series) -> dict:
    r, mkt = r.dropna(), mkt.reindex(r.dropna().index)
    if len(r) < 6:
        return {"n_periods": int(len(r))}
    ex = r - mkt
    sd = r.std(ddof=1)
    return {"n_periods": int(len(r)), "annual_excess_pct": round(1200 * float(ex.mean()), 2),
            "hit_rate": round(float((ex > 0).mean()), 3), "sharpe": round(float(r.mean() / sd * 12 ** 0.5), 2) if sd > 0 else 0.0,
            "ir": round(float(ex.mean() / ex.std(ddof=1) * 12 ** 0.5), 2) if ex.std(ddof=1) > 0 else 0.0,
            "max_dd_pct": round(100 * B.max_dd(r), 1), "mkt_max_dd_pct": round(100 * B.max_dd(mkt), 1),
            "cagr_pct": round(float(100 * ((1 + r).prod() ** (12 / len(r)) - 1)), 2)}


def run(log=print) -> dict:
    f3 = french("F-F_Research_Data_Factors_CSV")
    rf = f3["RF"]
    mkt = f3["Mkt-RF"] + rf
    nq = nq_monthly()
    tests, oos_ex = {}, {}
    n_trials = 0
    for sid, (name, file, col, ls, cost, paper) in TESTS.items():
        t = {"name": name, "paper": paper, "cost_pct_per_year": cost}
        try:
            if file:
                lo = french(file)[col] - cost / 1200.0          # long-only leg after costs
                t["long_only"] = {"is": _stats(_win(lo, "2010-01-01", "2018-12-31"), mkt),
                                  "oos": _stats(_win(lo, "2019-01-01"), mkt),
                                  "decades": {f"{y}s": _stats(_win(lo, f"{y}-01-01", f"{y + 9}-12-31"), mkt).get("annual_excess_pct")
                                              for y in range(1960, 2030, 10)},
                                  "since_1963": _stats(_win(lo, "1963-07-01"), mkt), "source": f"Fama-French {file} '{col}'"}
                if not nq.empty:
                    nqx = (nq + rf.reindex(nq.index).fillna(0.0)).dropna()
                    t["long_only"]["vs_nq"] = _stats(lo.reindex(nqx.index).dropna(), nqx)
                    t["long_only"]["vs_nq"]["window"] = f"{nqx.index[0]:%Y-%m}..{nqx.index[-1]:%Y-%m}"
                oos_ex[sid] = (_win(lo, "2019-01-01") - mkt).dropna()
                n_trials += 1
            kind, src, c2 = ls
            if kind == "ff":
                f = french(src)
                c2 = c2 if c2 in f.columns else [c for c in f.columns if c.strip().lower() == c2.lower()][0]
                s = f[c2] - 2 * cost / 1200.0
                srcname = f"Fama-French {src} '{c2}'"
            else:
                s = aqr(src, c2) - 2 * cost / 1200.0
                srcname = f"AQR {src} USA"
            zero = pd.Series(0.0, index=s.index)
            t["long_short"] = {"is": _stats(_win(s, "2010-01-01", "2018-12-31"), zero), "oos": _stats(_win(s, "2019-01-01"), zero),
                               "since_1963": _stats(_win(s, "1963-07-01"), zero), "source": srcname}
            if not file:
                oos_ex[sid] = _win(s, "2019-01-01").dropna()
            n_trials += 1
        except Exception as e:  # noqa: BLE001
            t["error"] = f"{e.__class__.__name__}: {e}"[:160]
            log(f"  factor {sid}: {t['error']}")
        tests[sid] = t
    for sid, t in tests.items():
        leg = t.get("long_only") or t.get("long_short")
        if not leg or sid not in oos_ex:
            t["verdict"], t["dsr"] = "no edge", 0.0
            continue
        t["dsr"] = B.deflated_sharpe(oos_ex[sid], n_trials)
        i, o = leg["is"].get("annual_excess_pct", 0), leg["oos"].get("annual_excess_pct", 0)
        t["verdict"] = "works" if (i > 0 and o > 0 and t["dsr"] >= 0.5) else "weak" if o > 0 else "no edge"
        t["judged_on"] = "long-only big caps vs market" if t.get("long_only") else "long-short factor"
    last = max((t["long_only"]["oos"].get("n_periods", 0) for t in tests.values() if t.get("long_only")), default=0)
    return {"tests": tests, "n_trials": n_trials, "latest_month": f"{mkt.dropna().index[-1]:%Y-%m}", "oos_months": last,
            "source": "Kenneth R. French Data Library (CRSP) + AQR data sets"}


if __name__ == "__main__":
    import json
    r = run()
    for sid, t in r["tests"].items():
        lo = t.get("long_only", {})
        print(sid, t["verdict"], "dsr", t.get("dsr"), "IS", lo.get("is", {}).get("annual_excess_pct"), "OOS", lo.get("oos", {}).get("annual_excess_pct"),
              "LS oos", t.get("long_short", {}).get("oos", {}).get("annual_excess_pct"), "nq", lo.get("vs_nq", {}).get("annual_excess_pct"),
              lo.get("decades"), t.get("error", ""))
    print(r["latest_month"], r["n_trials"])
