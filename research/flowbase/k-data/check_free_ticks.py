"""Quality check of two free NQ tick sources against our own files (no trading rule is tested here).

  python check_free_ticks.py --sync DIR --tick FILE.csv.zst [--smoke]

--sync: folder with the 68 NQ_tick_*.parquet files of huggingface syncster-data/historical-market-data
--tick: tickstream free preview nq-ticks-free-preview-2mo.csv.zst
Needs duckdb, pyarrow, pandas. Raw ticks stay in a temp folder and are never committed; only statistics are written.
Side in the syncster files: only the ask price is given, so buy = trade at or above the ask, sell = below it.
"""
import argparse, glob, json, os
import duckdb, pandas as pd, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
ap = argparse.ArgumentParser()
ap.add_argument("--sync"); ap.add_argument("--tick"); ap.add_argument("--smoke", action="store_true")
a = ap.parse_args()
con = duckdb.connect(); con.execute("set TimeZone='UTC'")
bars = pd.read_csv(f"{ROOT}/data/NQ_5m.csv").set_index("time")
own = pd.read_parquet(f"{ROOT}/research/athena/of_bars5m.parquet").set_index("t")
out = {}

def score(g, name):
    """g: 5m bars t,o,h,l,c,vol,buy,sell from the outside source."""
    g = g.set_index("t").sort_index()
    r = {"bars": len(g), "first": str(pd.to_datetime(g.index[0], unit="s")), "last": str(pd.to_datetime(g.index[-1], unit="s"))}
    j = g.join(bars[["high", "low", "close", "volume"]], how="inner")
    d = pd.to_datetime(j.index, unit="s").strftime("%Y-%m-%d")
    off = (j.close - j.c).groupby(d).transform("median")          # roll adjustment is a constant per day
    r["vs_our_5m"] = {"bars_matched": len(j), "ours_in_span": int(((bars.index >= g.index[0]) & (bars.index <= g.index[-1])).sum()),
        "close_within_1_tick": round(float(((j.close - j.c - off).abs() <= .25).mean()), 4),
        "high_low_within_1_tick": round(float((((j.high - j.h - off).abs() <= .25) & ((j.low - j.l - off).abs() <= .25)).mean()), 4),
        "volume_ratio": round(float(j.vol.sum() / j.volume.sum()), 4), "volume_corr": round(float(j.vol.corr(j.volume)), 4)}
    dv = (j.vol.groupby(d).sum() / j.volume.groupby(d).sum())
    r["daily_volume_ratio_p05_p50_p95"] = [round(float(x), 3) for x in dv.quantile([.05, .5, .95])]
    r["days"] = len(dv); r["days_volume_within_5pct"] = int(((dv - 1).abs() <= .05).sum())
    r["unknown_side_share"] = round(float(1 - (g.buy + g.sell).sum() / g.vol.sum()), 4)
    r["buy_share"] = round(float(g.buy.sum() / g.vol.sum()), 4)
    k = g.join(own, how="inner", rsuffix="_own")
    if len(k) > 50:
        x, y = k.buy - k.sell, k.buy_own - k.sell_own
        r["vs_our_recorded_flow"] = {"bars": len(k), "volume_ratio": round(float(k.vol.sum() / k.vol_own.sum()), 4),
            "delta_corr": round(float(x.corr(y)), 4), "delta_same_sign": round(float((np.sign(x) == np.sign(y)).mean()), 4),
            "delta_mean_theirs_ours": [round(float(x.mean()), 1), round(float(y.mean()), 1)]}
    j["m"] = pd.to_datetime(j.index, unit="s").strftime("%Y-%m")
    r["by_month_volume_ratio"] = {m: round(float(q.vol.sum() / q.volume.sum()), 3) for m, q in j.groupby("m")}
    b = (g.c - g.o); r["delta_vs_bar_move_corr"] = round(float((g.buy - g.sell).corr(b)), 4)
    r["by_month_delta_vs_move_corr"] = {m: round(float((q.buy - q.sell).corr(q.c - q.o)), 3) for m, q in j.groupby("m")}
    out[name] = r

AGG = """select (epoch_us(ts)//300000000)*300 t, arg_min(price,(ts,rn)) o, max(price) h, min(price) l, arg_max(price,(ts,rn)) c,
 sum(v)::bigint vol, sum(case when s>0 then v else 0 end)::bigint buy, sum(case when s<0 then v else 0 end)::bigint sell from ({q}) group by 1 order by 1"""

if a.sync:
    fs = sorted(glob.glob(a.sync + "/NQ_tick_*.parquet"))
    if a.smoke: fs = fs[-3:]
    con.execute("create table raw as select ts, price, volume v, ask, filename f, file_row_number rn from read_parquet($1, filename=true, file_row_number=true)", [fs])
    # files overlap: for each UTC day keep the one file with the most rows
    con.execute("create table pick as select d, arg_max(f,n) f from (select ts::date d, f, count(*) n from raw group by 1,2) group by 1")
    con.execute("create view t as select raw.* from raw join pick on raw.ts::date=pick.d and raw.f=pick.f")
    n = con.sql("select (select count(*) from raw), count(*), avg((price>ask)::int), avg((price=ask)::int), avg((price<ask)::int), avg((ask is null or ask<=0)::int), median(ask-price), count(distinct ts::date) from t").fetchall()[0]
    score(con.sql(AGG.format(q="select ts,price,v,rn, case when ask is null or ask<=0 then 0 when price>=ask then 1 else -1 end s from t")).df(), "syncster_NQ")
    out["syncster_NQ"].update(dict(zip(["rows_raw", "rows_dedup", "above_ask", "at_ask", "below_ask", "no_ask", "median_ask_minus_price", "utc_days"], [round(float(x), 4) for x in n])))
if a.tick:
    lim = "limit 2000000" if a.smoke else ""
    q = f"select make_timestamptz(ts) ts, price, size v, side s, row_number() over () rn from (select * from read_csv('{a.tick}') {lim})"
    score(con.sql(AGG.format(q=q)).df(), "tickstream_preview")
p = os.path.join(os.path.dirname(__file__), "check_free_ticks.json")
if not a.smoke: json.dump(out, open(p, "w"), indent=1)
print(json.dumps(out, indent=1))
