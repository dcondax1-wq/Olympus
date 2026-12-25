"""How many complete NQ sessions (18:00-17:00 ET) do the free syncster ticks give, before and after our own flow sample starts (2026-07-23)?
  python fresh_days.py DIR"""
import duckdb, glob, json, os, sys, pandas as pd
R = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")); c = duckdb.connect(); c.execute("set TimeZone='UTC'")
fs = sorted(glob.glob(sys.argv[1] + "/NQ_tick_*.parquet"))
g = c.execute("""with a as (select filename f, ts::date d, (epoch_us(ts)//300000000)*300 t, sum(volume) v, count(*) n from read_parquet($1, filename=true) group by 1,2,3),
 p as (select d, arg_max(f,n) f from (select d,f,sum(n) n from a group by 1,2) group by 1) select t, sum(v) v from a join p using(d,f) group by 1""", [fs]).df().set_index("t")
b = pd.read_csv(f"{R}/data/NQ_5m.csv").set_index("time"); b = b[(b.index >= 1758240000) & (b.index < 1792195200)]
j = b[["volume"]].join(g).fillna(0); et = pd.to_datetime(j.index, unit="s", utc=True).tz_convert("America/New_York")
j["day"] = (et + pd.Timedelta(hours=6)).strftime("%Y-%m-%d"); s = j.groupby("day").agg(ours=("volume", "sum"), theirs=("v", "sum"), bars=("v", "size"))
s = s[s.bars > 150]; s["r"] = s.theirs / s.ours; ok = s.r.between(.98, 1.02)
o = {"sessions": len(s), "complete_within_2pct": int(ok.sum()), "complete_before_2026-07-23": int((ok & (s.index < "2026-07-23")).sum()),
 "incomplete": {d: round(float(x), 2) for d, x in s.r[~ok].items()}}
json.dump(o, open(os.path.join(os.path.dirname(__file__), "fresh_days.json"), "w"), indent=1); print(json.dumps(o))
