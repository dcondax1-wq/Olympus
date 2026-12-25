"""Free 1-minute NQ / ES bars (syncster, 2016-2026) against our 5m bars, year by year; options flow file coverage.
  python check_free_1m.py DIR   (DIR holds NQ1m.parquet, ES1m.parquet, ofd*.parquet). Data quality only."""
import duckdb, pandas as pd, sys, json, os
D = sys.argv[1]; R = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
con = duckdb.connect(); con.execute("set TimeZone='UTC'"); out = {}
for s in ("NQ", "ES"):
    g = con.sql(f"""select (epoch(ts)::bigint//300)*300 t, arg_min(open,ts) o, max(high) h, min(low) l, arg_max(close,ts) c, sum(volume) v, count(*) n
      from '{D}/{s}1m.parquet' group by 1 order by 1""").df().set_index("t")
    info = con.sql(f"select count(*), count(distinct ts), min(ts)::varchar, max(ts)::varchar from '{D}/{s}1m.parquet'").fetchall()[0]
    b = pd.read_csv(f"{R}/data/{s}_5m.csv").set_index("time"); b = b[b.index < 1792195200]
    j = b.join(g, how="left"); dt = pd.to_datetime(j.index, unit="s"); d = dt.strftime("%Y-%m-%d")
    off = (j.close - j.c).groupby(d).transform("median"); j["y"] = dt.strftime("%Y")
    j["okc"] = (j.close - j.c - off).abs() <= .25; j["okhl"] = ((j.high - j.h - off).abs() <= .25) & ((j.low - j.l - off).abs() <= .25)
    m = j[j.c.notna()]
    out[s] = {"rows": info[0], "distinct_minutes": info[1], "first": info[2], "last": info[3],
      "by_year": {y: {"our_bars": len(q), "found": round(float(q.c.notna().mean()), 3), "close_ok": round(float(q[q.c.notna()].okc.mean()), 3),
        "high_low_ok": round(float(q[q.c.notna()].okhl.mean()), 3), "volume_ratio": round(float(q[q.c.notna()].v.sum() / q[q.c.notna()].volume.sum()), 3)} for y, q in j.groupby("y")}}
r = con.sql(f"""select symbol, count(*) n, min(ts)::varchar a, max(ts)::varchar b, sum(try_cast(call_volume as double)+try_cast(put_volume as double)) vol,
  sum(try_cast(call_ask_volume as double)+try_cast(call_bid_volume as double)+try_cast(put_ask_volume as double)+try_cast(put_bid_volume as double)) sided from '{D}/ofd*.parquet' where symbol in ('QQQ','SPY','SPX','SPXW','NDX','NVDA','TQQQ') group by 1 order by 1""").fetchall()
out["options_flow_daily"] = [dict(zip(["symbol", "days", "first", "last", "contracts", "contracts_with_side"], x)) for x in r]
r = con.sql(f"select year(ts::timestamp) y, count(*), avg(try_cast(call_volume as double)+try_cast(put_volume as double))::bigint, avg((try_cast(call_ask_volume as double)+try_cast(call_bid_volume as double)+try_cast(put_ask_volume as double)+try_cast(put_bid_volume as double)))::bigint from '{D}/ofd*.parquet' where symbol='QQQ' group by 1 order by 1").fetchall()
out["QQQ_by_year_days_volume_sided"] = [list(x) for x in r]
json.dump(out, open(os.path.join(os.path.dirname(__file__), "check_free_1m.json"), "w"), indent=1); print(json.dumps(out))
