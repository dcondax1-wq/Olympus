"""Beyond NQ (night-1221-beyond): step 1 (F7 on ES) and step 3 (structural rules) of PREREG.md. Paper research only.
-> results.json, results.md, trades_<id>.csv.    python -X utf8 research/quant/beyond1221/tests.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools", "quant"), os.path.join(ROOT, "research", "quant", "study1221")]
import harness as H  # noqa: E402
from engine import cme_calendar as CAL  # noqa: E402  (read only)
from tools.quant import events_study as EVS  # noqa: E402
from common import daily  # noqa: E402  (study1221: VIX1D/VIX known at D-1)

ES_FIRST = "2025-04-14"


def atr14(sym):
    b = H.load_bars(sym, "1d")
    h, l, c = b["high"].values, b["low"].values, b["close"].values
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.c_[h - l, np.abs(h - pc), np.abs(l - pc)], axis=1)
    return pd.Series(tr, index=pd.DatetimeIndex(b["day"].values)).rolling(14).mean().shift(1)


def et(day, hhmm):
    return pd.Timestamp(f"{pd.Timestamp(day):%Y-%m-%d} {hhmm}").tz_localize(H.ET)


def rth_days(sym):
    b = H.load_bars(sym, "5m")
    r = b[b["mod"] == 570]
    return sorted(set(r["day"]))


# ------------------------------------------------------------------------------------------------ signals
def f7(sym):
    d = daily()
    q = d["vix1d_vix"].rolling(250, min_periods=60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True)
    atr = atr14(sym)
    b = H.load_bars(sym, "5m")
    first = b[b["mod"] >= 18 * 60].groupby("day")["t"].min()
    opens = b[b["mod"] == 570].groupby("day")["t"].min()
    rows = []
    for day, v in q.items():
        a = atr.get(day, np.nan)
        if not (np.isfinite(v) and v >= 2 / 3 and np.isfinite(a)) or day not in first.index or day not in opens.index:
            continue
        rows.append({"time": int(first[day]), "side": 1, "stop_pts": 0.5 * a, "exit_time": int(opens[day])})
    return pd.DataFrame(rows)


def third_friday(y, m):
    d = dt.date(y, m, 15)
    return d + dt.timedelta(days=(4 - d.weekday()) % 7)


def day_long(sym, days, stop_k=0.5):
    atr = atr14(sym)
    rows = []
    for d in days:
        a = atr.get(pd.Timestamp(d), np.nan)
        if np.isfinite(a):
            rows.append({"time": et(d, "09:30"), "side": 1, "stop_pts": stop_k * a, "exit_time": et(d, "15:55")})
    return pd.DataFrame(rows)


def calendar_sets(sym):
    days = [pd.Timestamp(x) for x in rth_days(sym)]
    S = set(days)
    out = {"tw_week": [], "tw_fri": [], "after_tw": [], "tom": [], "opex_week": [], "pre_hol": [], "q_turn": []}
    by_month = {}
    for d in days:
        by_month.setdefault((d.year, d.month), []).append(d)
    months = sorted(by_month)
    for i, ym in enumerate(months):
        tf = pd.Timestamp(third_friday(*ym))
        wk = [d for d in by_month[ym] if tf - pd.Timedelta(days=4) <= d <= tf]
        out["opex_week"] += wk
        if ym[1] in (3, 6, 9, 12):
            out["tw_week"] += wk
            if tf in S:
                out["tw_fri"].append(tf)
                nxt = [d for d in days if d > tf]
                if nxt:
                    out["after_tw"].append(nxt[0])
        last = by_month[ym][-1]
        if i + 1 < len(months):
            out["tom"] += [last] + by_month[months[i + 1]][:3]
            if ym[1] in (3, 6, 9, 12):
                out["q_turn"] += [last, by_month[months[i + 1]][0]]
    for d in days:
        n = d + pd.Timedelta(days=1)
        while n.weekday() >= 5:
            n += pd.Timedelta(days=1)
        if CAL.full_closure(n.date().isoformat()) or CAL.early_close(n.date().isoformat()) == 13 * 60:
            out["pre_hol"].append(d)
    return {k: sorted(set(v)) for k, v in out.items()}


def s2_s3(sym):
    b = H.load_bars(sym, "5m")
    atr = atr14(sym)
    cs = calendar_sets(sym)
    s2, s3 = [], []
    for fri, nxt in zip(cs["tw_fri"], cs["after_tw"] + [None] * 10):
        g = b[b["day"] == fri]
        o = g[g["mod"] == 570]["open"]
        p15 = g[g["mod"] == 900]["open"]
        c = g[g["mod"] == 950]["close"]
        a = atr.get(fri, np.nan)
        if len(o) and len(p15) and np.isfinite(a):
            mv = p15.iloc[0] - o.iloc[0]
            if mv != 0:
                s2.append({"time": et(fri, "15:00"), "side": int(np.sign(mv)), "stop_pts": 0.25 * a, "exit_time": et(fri, "15:55")})
        if nxt is not None and len(o) and len(c):
            mv = c.iloc[0] - o.iloc[0]
            a2 = atr.get(nxt, np.nan)
            if mv != 0 and np.isfinite(a2):
                s3.append({"time": et(nxt, "09:30"), "side": -int(np.sign(mv)), "stop_pts": 0.5 * a2, "exit_time": et(nxt, "15:55")})
    return pd.DataFrame(s2), pd.DataFrame(s3)


def s8(sym):
    b = H.load_bars(sym, "5m")
    atr = atr14(sym)
    rows = []
    sun = b[(b.index.dayofweek == 6) & (b["mod"] == 18 * 60)]
    for ts, r in sun.iterrows():
        prev = b[b.index < ts]
        if not len(prev):
            continue
        last = prev.iloc[-1]
        if (ts - prev.index[-1]) < pd.Timedelta(hours=40):     # must be the Friday close across the weekend
            continue
        day = r["day"]
        a = atr.get(day, np.nan)
        gap = r["open"] - last["close"]
        if not np.isfinite(a) or abs(gap) < 0.10 * a or r["seg"] != last["seg"]:
            continue
        rows.append({"time": ts + pd.Timedelta(minutes=5), "side": int(np.sign(gap)), "stop_pts": 0.5 * a, "exit_time": et(day, "09:30")})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ scoring
def evals(tr, sym):
    out = {}
    t = tr.copy()
    t["day"] = pd.to_datetime(t["day"]).dt.strftime("%Y-%m-%d")
    saved = list(EVS.PERIODS)
    try:
        if sym == "ES":
            EVS.PERIODS[0] = (saved[0][0], ES_FIRST, saved[0][2])
        for (name, _, _), (en, _, _) in zip(H.PERIODS, EVS.PERIODS):
            try:
                out[name] = EVS.eval_sim(t[["day", "entry_t", "r"]], en)
            except Exception as e:  # noqa: BLE001
                out[name] = {"error": str(e)}
    finally:
        EVS.PERIODS[:] = saved
    return out


def score(vid, name, sig, sym, n_var, n_placebo=200):
    if sig is None or len(sig) == 0:
        return {"id": vid, "name": name, "sym": sym, "trades": 0}
    v = H.verdict(sig, sym, n_variants=n_var, n_placebo=n_placebo, title=f"{vid} {name} [{sym}]")
    tr = v["trades"]
    tr.to_csv(os.path.join(HERE, f"trades_{vid}.csv"), index=False)
    st = v["stats"]
    per = [n for n, _, _ in H.PERIODS]
    tw = st.loc[per, "tr_wk"]
    first = str(H.load_bars(sym, "5m")["day"].min().date())
    corr = H.corr_with_current(H.daily(tr, sym=sym, start=first))
    return {"id": vid, "name": name, "sym": sym, "trades": int(len(tr)), "stats": st.reset_index().to_dict("records"),
            "by_year": st.attrs["by_year"], "periods_ok": bool(st.attrs["survivor_periods"]),
            "placebo_dir": v["placebo_dir"], "placebo_time": v["placebo_time"], "dsr": v["dsr"],
            "freq_ok": bool(((tw >= 2) & (tw <= 4)).all()),
            "survivor": bool(v["survivor"] and ((tw >= 2) & (tw <= 4)).all()), "corr_vs_bots": corr, "evals": evals(tr, sym)}


def main():
    res = []
    # step 1
    res.append(score("E1", "F7 VIX1D/VIX overnight long on ES (exact NQ rule)", f7("ES"), "ES", 9))
    nq = f7("NQ")
    nq_es_era = nq[pd.to_datetime(nq["time"], unit="s") >= pd.Timestamp(ES_FIRST)]
    ref = H.simulate(nq_es_era, "NQ")
    st = H.stats(ref, sym="ES")   # sym ES = per covered week / month from 2025-04-14
    res.append({"id": "E1ref", "name": "F7 on NQ, same ES-era days (reference, not a test)", "sym": "NQ", "trades": int(len(ref)),
                "stats": st.reset_index().to_dict("records")})
    es_tr = pd.read_csv(os.path.join(HERE, "trades_E1.csv"))
    j = pd.merge(es_tr[["day", "usd"]], ref[["day", "usd"]].assign(day=ref["day"].astype(str).str[:10]), on="day", suffixes=("_es", "_nq"))
    res[-1]["same_night_corr_es_nq"] = round(float(j["usd_es"].corr(j["usd_nq"])), 3) if len(j) > 5 else None
    res[-1]["same_nights"] = int(len(j))
    # step 3
    for sym in ("NQ", "ES"):
        cs = calendar_sets(sym)
        s2, s3 = s2_s3(sym)
        res.append(score(f"S1{sym}", "triple-witching week long", day_long(sym, cs["tw_week"]), sym, 12))
        res.append(score(f"S2{sym}", "rebalance close momentum (TW Fri 15:00-15:55)", s2, sym, 12))
        res.append(score(f"S3{sym}", "post-rebalance reversal (day after TW)", s3, sym, 12))
        res.append(score(f"S8{sym}", "Sunday 18:00 gap continuation", s8(sym), sym, 12))
        if sym == "ES":
            res.append(score("S4ES", "turn of month long", day_long(sym, cs["tom"]), sym, 12))
            res.append(score("S5ES", "monthly OpEx week long", day_long(sym, cs["opex_week"]), sym, 12))
            res.append(score("S6ES", "pre-holiday long", day_long(sym, cs["pre_hol"]), sym, 12))
            res.append(score("S7ES", "quarter turn long", day_long(sym, cs["q_turn"]), sym, 12))
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    md = ["| id | rule | mkt | trades | tr/wk P1/P2/P3/P4 | PF P1/P2/P3/P4 | net $ P1/P2/P3/P4 (1 micro) | $/mo ALL | maxDD | p side/day | DSR | eval pass P2 | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        if not r.get("stats"):
            md.append(f"| {r['id']} | {r['name']} | {r['sym']} | 0 | | | | | | | | | no trades |")
            continue
        s = {x["period"]: x for x in r["stats"]}
        per = [n for n, _, _ in H.PERIODS]
        f = lambda k, fmt: " / ".join(fmt(s[p][k]) for p in per)
        ev = r.get("evals", {}).get("2026H1", {})
        verdict = "-" if "placebo_dir" not in r else ("SURVIVOR" if r["survivor"] else "rejected")
        md.append(f"| {r['id']} | {r['name']} | {r['sym']} | {r['trades']} | {f('tr_wk', lambda x: f'{x:.1f}')} | {f('PF', str)} | "
                  f"{f('net$', lambda x: f'{x:+,.0f}')} | {s['ALL']['$/mo']:+,.0f} | {s['ALL']['maxDD$']:,.0f} | "
                  + (f"{r['placebo_dir']['p']} / {r['placebo_time']['p']} | {r['dsr'].get('dsr')} | " if "placebo_dir" in r else "- | - | ")
                  + (f"{ev.get('pass')}% / {ev.get('med_days')}d" if "pass" in ev else "-") + f" | {verdict} |")
    e = res[1]
    md.append(f"\nF7 ES vs NQ on the same nights: {e['same_nights']} nights, daily $ correlation {e['same_night_corr_es_nq']}")
    open(os.path.join(HERE, "results.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
