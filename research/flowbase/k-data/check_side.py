"""Can the missing trade side of the syncster NQ ticks be recovered? Compare with the flow our PC recorded.
  python check_side.py DIR      (Jul 23 .. Oct 16 2026 files only, about 30 s). Data quality only, no trading rule."""
import duckdb, glob, json, os, re, sys
import numpy as np, pandas as pd
R = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
fs = [f for f in sorted(glob.glob(sys.argv[1] + "/NQ_tick_*.parquet")) if re.findall(r"_(\d{8})\.parquet", f)[0] >= "20260723"]
con = duckdb.connect(); con.execute("set TimeZone='UTC'")
con.execute("create table raw as select ts, price, volume v, ask, filename f, file_row_number rn from read_parquet($1, filename=true, file_row_number=true) where ts>='2026-07-23'", [fs])
con.execute("create table pick as select d, arg_max(f,n) f from (select ts::date d, f, count(*) n from raw group by 1,2) group by 1")
con.execute("""create table t as select *, price-lag(price) over w dp, ask-lag(ask) over w da from (select raw.* from raw join pick on raw.ts::date=pick.d and raw.f=pick.f) window w as (order by ts, rn)""")
con.execute("""create table u as select *, last_value(case when dp<>0 then sign(dp) end ignore nulls) over (order by ts, rn rows between unbounded preceding and current row) tr from t""")
g = con.sql("""select (epoch_us(ts)//300000000)*300 t, max(price) h, min(price) l, sum(v)::bigint vol, sum(v*tr)::double d_tick, max(ask) ha from u group by 1 order by 1""").df().set_index("t")
own = pd.read_parquet(f"{R}/research/athena/of_bars5m.parquet").set_index("t")
k = g.join(own, how="inner", rsuffix="_own"); k["delta"] = k.buy - k.sell
full = k[(k.vol / k.vol_own - 1).abs() < .02]
q = lambda s: {str(x): round(float(y), 3) for x, y in s.round(2).value_counts(normalize=True).head(5).items()}
out = {"bars": len(k), "bars_same_volume_2pct": len(full), "their_high_minus_our_high": q(full.h - full.h_own), "their_low_minus_our_low": q(full.l - full.l_own),
 "tick_rule_delta_corr_with_ours": round(float(full.d_tick.corr(full.delta)), 3), "tick_rule_same_sign": round(float((np.sign(full.d_tick) == np.sign(full.delta)).mean()), 3),
 "ours_delta_vs_bar_move_corr": round(float(full.delta.corr(full.c - full.o)), 3), "ours_all_91_sessions_delta_vs_bar_move_corr": round(float((own.buy - own.sell).corr(own.c - own.o)), 3),
 "tick_rule_vs_bar_move_corr": round(float(full.d_tick.corr(full.c - full.o)), 3),
 "days": {str(d): round(float(x.vol.sum() / x.vol_own.sum()), 2) for d, x in k.groupby("day")}}
json.dump(out, open(os.path.join(os.path.dirname(__file__), "check_side.json"), "w"), indent=1); print(json.dumps(out))
