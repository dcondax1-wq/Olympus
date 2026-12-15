"""day-1215-flow runner (DESIGN.md). Paper research only.
    python -X utf8 research/day-1215-flow/run.py [days_dir] [proxy_csv]
1. IN-SAMPLE SMOKE of engine/of_flow on the cloud's real order-flow days (data/pc_days, restored from night-1215-ofdata);
2. history 2021-10..2026-12 on TradingView NQ1! 5m: twins (price only) + HCX / DFX with the calibrated delta proxy;
3. eval speed (Builder 25K / 50K); 4. trade-flow-imbalance diagnostic. -> results.json (tables only, no bars)."""
from __future__ import annotations

import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine import of_candidates as C  # noqa: E402
from engine import of_flow as F  # noqa: E402
from engine import of_hunt as H  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
_sp = importlib.util.spec_from_file_location("ofhunt_run", os.path.join(ROOT, "research", "ofhunt-2026-12-14", "run.py"))
HR = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(HR)
SPLIT = "2026-10-01"


def table(tr, nses):
    st = F.stats(tr, nses)
    st["stress_pf"] = None
    if tr:
        u = [t.get("stress", t["usd"] - F.SLIP) for t in tr]
        gl = -sum(x for x in u if x < 0)
        st["stress_pf"] = round(sum(x for x in u if x > 0) / gl, 2) if gl else None
    return st


def smoke(days_dir):
    B, fps = H.load(days_dir)
    S = F.sessions(B, fps)
    days, ref = {}, {"HC": [], "DF": []}
    for s in S:
        r = F.day(s)
        if r.get("thin"):
            continue
        days[s["date"]] = r
        for k in ref:
            t = C.signal(k, s)
            if t:
                ref[k].append(t)
    dates = sorted(days)
    n = len(dates)
    out = {"sessions": n, "first": dates[0], "last": dates[-1], "rules": {}}
    ps = {}
    for k in F.CANDS:
        tr = [days[d][k] for d in dates if days[d].get(k)]
        tw = [days[d][F.TWIN[k]] for d in dates if days[d].get(F.TWIN[k])]
        pool = [r for d in dates for r, _f in days[d]["pool"][k]]
        against = [t for d in dates for t in [days[d].get(F.TWIN[k])] if t and not days[d].get(k)]
        a = [d for d in dates if d < SPLIT]
        b = [d for d in dates if d >= SPLIT]
        row = table(tr, n)
        row.update(twin=table(tw, n), flow_against=table(against, n),
                   half_a=table([days[d][k] for d in a if days[d].get(k)], len(a)),
                   half_b=table([days[d][k] for d in b if days[d].get(k)], len(b)),
                   placebo_p=F.placebo([t["R"] for t in tr], pool), pool_n=len(pool),
                   pool_mean_R=round(float(np.mean(pool)), 3) if pool else None,
                   exits={e: sum(1 for t in tr if t["exit"] == e) for e in ("stop", "be", "t2", "close")})
        ps[k] = row["placebo_p"]
        for nm, (st, tg, ml, mx) in {"b25": (25000, 1500, 1000, 20), "b50": (50000, 3000, 2000, 40)}.items():
            row[nm] = HR.eval_speed(tr, dates, st, tg, ml, mx, False)
        out["rules"][k] = row
    out["holm"] = H.holm(ps)
    out["ref_2R"] = {k: table(v, n) for k, v in ref.items()}
    return out, days


def tfi(days_dir):
    """corr(delta/vol of bar i, return of bar i) and (.., return of bar i+1), RTH bars of the real days."""
    B, _ = H.load(days_dir)
    B = B[(B.wd < 5) & (B.hm >= 930) & (B.hm <= 1555) & (B.vol > 0)].copy()
    B["imb"] = B.delta / B.vol
    B["ret"] = B.c - B.o
    B["nxt"] = B.groupby("date").ret.shift(-1)
    B["nxt3"] = B.groupby("date").c.shift(-3) - B.c
    x = B.dropna()
    q = x.imb.quantile([0.1, 0.9]).values
    top, bot = x[x.imb >= q[1]], x[x.imb <= q[0]]
    return {"bars": len(x), "corr_same_bar": round(float(x.imb.corr(x.ret)), 3),
            "corr_next_bar": round(float(x.imb.corr(x.nxt)), 3), "corr_next_3_bars": round(float(x.imb.corr(x.nxt3)), 3),
            "next_bar_pts_top_decile_imb": round(float(top.nxt.mean()), 2), "next_bar_pts_bottom_decile_imb": round(float(bot.nxt.mean()), 2),
            "cost_pts_round_trip_per_micro": round(F.COST / F.PV, 2)}


def history(csv, proxy_csv):
    x = pd.read_csv(csv)
    p = pd.read_csv(proxy_csv)[["time", "dproxy"]]
    x = x.merge(p, on="time", how="left")
    B = pd.DataFrame({"t": x.time.astype(np.int64), "o": x.open, "h": x.high, "l": x.low, "c": x.close, "vol": x.volume,
                      "buy": 0.0, "sell": 0.0, "b20": 0.0})
    et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["date"], B["hm"], B["wd"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 100 + et.dt.minute, et.dt.weekday
    B["delta"] = x.dproxy.fillna(0.0).values
    S = F.sessions(B, {}, poc_from_bars=True)
    names = [F.TWIN[k] for k in F.CANDS] + ["HCX~", "DFX~"]
    tr = {k: [] for k in names}
    for s in S:
        if float(np.median(s["vol"])) < F.MIN_MED_VOL:
            continue
        for k in F.CANDS:
            evs = F.EVENTS[k](s)
            got_tw = got_fl = False
            for e in evs:
                t = F.so_trade(s, e["e"], e["d"], e["stop"], F.CAPS[k], F.TWIN[k], F.T2R[k], e.get("opp"))
                if not t:
                    continue
                if not got_tw:
                    tr[F.TWIN[k]].append(t)
                    got_tw = True
                if k in ("HCX", "DFX") and e["flow"] and not got_fl:
                    tr[k + "~"].append(t)
                    got_fl = True
                if got_tw and (got_fl or k not in ("HCX", "DFX")):
                    break
    periods = [(str(y), f"{y}-01-01", f"{y}-12-31") for y in range(2021, 2026)] + \
        [("2021-25", "2021-01-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("2026H2", "2026-07-01", "2026-12-31")]
    nses = {p: sum(1 for s in S if lo <= s["date"] <= hi) for p, lo, hi in periods}
    return {"sessions": len(S), "first": S[0]["date"], "last": S[-1]["date"],
            **{k: {p: table([t for t in tr[k] if lo <= t["date"] <= hi], nses[p]) for p, lo, hi in periods} for k in names}}


def main(argv):
    dd = argv[1] if len(argv) > 1 else os.path.join(ROOT, "data", "pc_days")
    pr = argv[2] if len(argv) > 2 else None
    res = {}
    res["smoke"], _ = smoke(dd)
    res["tfi"] = tfi(dd)
    if pr and os.path.exists(pr):
        res["history"] = history(os.path.join(ROOT, "data", "NQ_5m.csv"), pr)
    with open(os.path.join(HERE, "results.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=str)
    print("wrote results.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
