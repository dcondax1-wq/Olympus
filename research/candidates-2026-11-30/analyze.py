"""sh_asia / sh_trend re-verification (2026-11-30, research only; nothing live touched).
Inputs: trades_<name>.json from rerun.py (today's engine/stophunt.py + tools/stophunt.py FINAL on today's data/NQ_5m.csv + NQ_1m.csv),
LIT book (research/lab/backtest_live.json + research/strats_refresh/lit.json), ATLAS members (research/anatomy/trades_atlas.json +
research/strats_refresh/atlas.json). Output: analyze.json (+ printed tables)."""
import collections, datetime as dt, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from tools.factory import core as K
from engine import analytics as AN
import pandas as pd

RISK = 500.0
NAMES = {"sh_asia": "sh_asia_resweep", "sh_trend": "sh_trend_idm5"}
SPL = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-11-27"), "2025": ("2025-01-01", "2025-12-31"),
       "2021-24": ("2021-11-01", "2024-12-31"), "2021-25": ("2021-11-01", "2025-12-31"), "FWD": ("2026-10-17", "2026-11-27")}

# ---------------------------------------------------------------- sessions (CME days with 5m bars)
df = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time"])
ts = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
sday = (ts + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")       # 18:00 ET belongs to the next day
wd = (ts + pd.Timedelta(hours=6)).dt.weekday
SESS = sorted(set(sday[wd < 5]))
SESS = [d for d in SESS if d >= "2021-11-01"]


def dates(sp):
    a, z = SPL[sp]
    return [d for d in SESS if a <= d <= z]


def daily(trs, ds):
    by = {d: 0.0 for d in ds}
    for t in trs:
        if t["day"] in by:
            by[t["day"]] += t["usd"]
    return np.array([by[d] for d in ds])


def st(trs, ds):
    s = set(ds)
    x = [t for t in trs if t["day"] in s]
    u = np.array([t["usd"] for t in x])
    dl = daily(x, ds)
    n, wk, mo = len(u), len(ds) / 5, len(ds) / 21
    gl = -u[u < 0].sum() if n else 0
    return {"trades": n, "per_week": round(n / wk, 2), "win": round(100 * float((u > 0).mean()), 1) if n else None,
            "pf": round(float(u[u > 0].sum() / gl), 2) if gl else None, "net": round(float(u.sum())),
            "per_month": round(float(u.sum()) / mo), "max_dd": round(K.max_dd(dl)), "sharpe": K.sharpe(dl)}


# ---------------------------------------------------------------- books
def hunts(key, cost="base"):
    rows = json.load(open(os.path.join(HERE, f"trades_{NAMES[key]}.json")))
    out = []
    for r in rows:
        u = r["pnl_usd"]
        if cost == "factory" and r["exit_kind"] != "TARGET":      # stop / BE / time / flat exits 2 ticks (engine 1)
            u -= r["qty"] * 0.5
        if cost == "plus1":                                           # +1 tick on entry and on exit
            u -= r["qty"] * 1.0
        out.append({"day": r["day"], "t0": r["entry_t"], "t1": r["exit_t"], "usd": u, "r": r["r"], "src": key, "dir": r["dir"]})
    return out


def lit_book():
    a = json.load(open(os.path.join(ROOT, "research", "lab", "backtest_live.json")))["trades"]
    b = json.load(open(os.path.join(ROOT, "research", "strats_refresh", "lit.json")))["trades"]
    return [{"day": t["day"], "t0": t["entry_t"], "t1": t["exit_t"], "usd": t["r"] * RISK, "r": t["r"], "src": "LIT",
             "dir": 1 if t["side"] == "LONG" else -1} for t in a + b]


def atlas_book():
    d = json.load(open(os.path.join(ROOT, "research", "anatomy", "trades_atlas.json")))
    C = {c: i for i, c in enumerate(d["cols"])}
    out = [{"day": r[C["day"]], "t0": r[C["entry_t"]], "t1": r[C["exit_t"]], "usd": r[C["r"]] * RISK, "r": r[C["r"]],
            "src": r[C["src"]], "dir": r[C["dir"]]} for r in d["rows"]]
    end = max(t["day"] for t in out)
    for t in json.load(open(os.path.join(ROOT, "research", "strats_refresh", "atlas.json")))["trades"]:
        if t["day"] > end:
            out.append({"day": t["day"], "t0": t["entry_t"], "t1": t["exit_t"], "usd": t["r"] * RISK, "r": t["r"],
                        "src": t["member"], "dir": t["dir"]})
    return out


def first_in(*books):
    """One position per account, first in wins (an entry while another trade is open is skipped)."""
    allt = sorted([t for b in books for t in b], key=lambda t: (t["t0"], 0 if t["src"] in ("LIT", "EMA", "MD", "SR") else 1))
    took, skipped, busy = [], [], 0
    for t in allt:
        if t["t0"] < busy:
            skipped.append(t)
            continue
        took.append(t)
        busy = t["t1"]
    return took, skipped


def evals(trs, ds, plan, scale=1.0):
    dl = daily(trs, ds) * scale
    r = AN.rolling_evals([{"date": d, "pnl": p} for d, p in zip(ds, dl)], plan)
    runs = r["runs"]
    n = len(runs)
    p = [x["days"] for x in runs if x["result"] == "PASS"]
    p10 = sum(1 for x in runs if x["result"] == "PASS" and x["days"] <= 10)
    f10 = sum(1 for x in runs if x["result"] == "FAIL" and x["days"] <= 10)
    return {"pass": round(100 * len(p) / n, 1), "fail": round(100 * r["fail"] / n, 1), "open": round(100 * r["open"] / n, 1),
            "pass_2wk": round(100 * p10 / n, 1), "fail_2wk": round(100 * f10 / n, 1),
            "median_sessions": float(np.median(p)) if p else None}


if __name__ == "__main__":
    LIT, ATL = lit_book(), atlas_book()
    end_books = "2026-11-26"   # both refresh books (strats_refresh lit / atlas) re-ran the data to 2026-11-26 (no trade = none taken)
    R = {"sessions_last": SESS[-1], "books_end": {"LIT": max(t["day"] for t in LIT), "ATLAS": max(t["day"] for t in ATL)}}
    H = {k: hunts(k) for k in NAMES}
    both, both_sk = first_in(H["sh_asia"], H["sh_trend"])
    H["both"] = both
    # 1. standalone stats + cost stress
    R["stats"] = {k: {sp: st(v, dates(sp)) for sp in SPL} for k, v in H.items()}
    R["stress"] = {k: {c: {sp: st(hunts(k, c), dates(sp)) for sp in ("H1", "H2", "2021-25", "FWD")} for c in ("factory", "plus1")}
                   for k in NAMES}
    R["fwd_trades"] = {k: [(t["day"], t["dir"], round(t["r"], 2), round(t["usd"])) for t in H[k] if t["day"] >= "2026-10-17"] for k in NAMES}
    # 2. standalone evals (rolling start every session): 50K at $500 risk, 25K at $250 (= x0.5)
    P50, P25 = K.PLAN_50K, K.PLAN_25K
    R["evals"] = {k: {sp: {"50K@$500": evals(H[k], dates(sp), P50), "25K@$250": evals(H[k], dates(sp), P25, 0.5)}
                      for sp in ("H1", "H2", "2021-25")} for k in ("sh_asia", "sh_trend", "both")}
    # 3. correlation of daily $ (all sessions of the split, $500 a trade for every book)
    mem = {m: [t for t in ATL if t["src"] == m] for m in ("EMA", "MD", "SR")}
    R["corr"] = {}
    for k in ("sh_asia", "sh_trend"):
        R["corr"][k] = {}
        for sp in ("H1", "H2", "2021-25"):
            ds = [d for d in dates(sp) if d <= end_books]
            me = daily(H[k], ds)
            row = {}
            for nm, b in (("LIT", LIT), ("ATLAS", ATL), ("EMA", mem["EMA"]), ("MACD", mem["MD"]), ("S/R", mem["SR"]),
                          ("other hunt", H["sh_trend" if k == "sh_asia" else "sh_asia"])):
                x = daily(b, ds)
                row[nm] = round(float(np.corrcoef(me, x)[0, 1]), 3)
            hd = {t["day"] for t in H[k] if t["day"] in set(ds)}
            row["hunt days that ATLAS also trades %"] = round(100 * len(hd & {t["day"] for t in ATL}) / max(1, len(hd)), 1)
            row["hunt days that LIT also trades %"] = round(100 * len(hd & {t["day"] for t in LIT}) / max(1, len(hd)), 1)
            R["corr"][k][sp] = row
    # 4. same account: ATLAS (+ hunt) one position first-in; LIT (+ hunt) first-in
    R["combo"] = {}
    for acct, base_b in (("ATLAS", ATL), ("LIT", LIT)):
        for add in ("none", "sh_asia", "sh_trend", "both"):
            books = [base_b] + ([] if add == "none" else ([H["sh_asia"], H["sh_trend"]] if add == "both" else [H[add]]))
            took, sk = first_in(*books)
            key = f"{acct} + {add}"
            R["combo"][key] = {}
            for sp in ("H1", "H2", "2021-25", "FWD"):
                ds = [d for d in dates(sp) if d <= end_books]
                s = set(ds)
                o = st(took, ds)
                o["base_trades_lost"] = sum(1 for t in sk if t["day"] in s and t["src"] not in NAMES)
                o["base_usd_lost"] = round(sum(t["usd"] for t in sk if t["day"] in s and t["src"] not in NAMES))
                o["hunt_trades_skipped"] = sum(1 for t in sk if t["day"] in s and t["src"] in NAMES)
                if acct == "ATLAS":
                    o["evals_25K@x0.5"] = evals(took, ds, P25, 0.5)
                R["combo"][key][sp] = o
    json.dump(R, open(os.path.join(HERE, "analyze.json"), "w"), indent=1)
    print(json.dumps(R, indent=1)[:200])
