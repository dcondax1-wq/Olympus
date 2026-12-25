"""2016-2021 free NQ / ES 1m bars (years we do not hold): completeness, tick grid, jumps, NQ vs ES agreement, plus options flow coverage.
  python check_old_years.py DIR"""
import duckdb, json, os, sys
D = sys.argv[1]; c = duckdb.connect(); c.execute("set TimeZone='America/New_York'"); out = {}
for s in ("NQ", "ES"):
    q = f"""with a as (select *, ts::date d, hour(ts)*60+minute(ts) m, lag(close) over (order by ts) pc, lag(ts) over (order by ts) pt from '{D}/{s}1m.parquet'),
    r as (select year(d) y, d, count(*) filter (where m between 570 and 959) rth from a group by 1,2 having rth>0)
    select y, count(*), median(rth), sum((rth>=389)::int) from r group by 1 order by 1"""
    out[s + "_year_days_medianRTHminutes_fullDays"] = [list(x) for x in c.sql(q).fetchall()]
    q = f"""with a as (select *, lag(close) over (order by ts) pc, lag(ts) over (order by ts) pt from '{D}/{s}1m.parquet')
    select year(ts), round(avg((abs(close*4-round(close*4))<1e-6)::int),4), sum((abs(open/pc-1)>0.01 and ts-pt<=interval 2 minute)::int), sum((high<low or high<close or low>close)::int), round(min(close)), round(max(close)) from a group by 1 order by 1"""
    out[s + "_year_onTick_jumps1pct_badbars_min_max"] = [list(x) for x in c.sql(q).fetchall()]
q = f"""with n as (select ts::date d, arg_max(close,ts)/arg_min(open,ts)-1 r from '{D}/NQ1m.parquet' where hour(ts)*60+minute(ts) between 570 and 959 group by 1),
 e as (select ts::date d, arg_max(close,ts)/arg_min(open,ts)-1 r from '{D}/ES1m.parquet' where hour(ts)*60+minute(ts) between 570 and 959 group by 1) select year(d), round(corr(n.r,e.r),3) from n join e using(d) group by 1 order by 1"""
out["NQ_ES_day_return_corr"] = [list(x) for x in c.sql(q).fetchall()]
F = f"'{D}/ofd*.parquet'"
out["flow_types"] = [list(map(str, x[:2])) for x in c.sql(f"describe select * from {F}").fetchall()]
out["flow_symbols"] = [list(map(str, x)) for x in c.sql(f"select symbol, count(*), min(ts), max(ts) from {F} group by 1 having symbol ilike '%QQQ%' or symbol ilike '%SPX%' or symbol ilike 'SPY%' or symbol ilike 'NDX%' order by 1 limit 20").fetchall()]
out["flow_example"] = [list(map(str, x)) for x in c.sql(f"select * from {F} limit 2").fetchall()]
json.dump(out, open(os.path.join(os.path.dirname(__file__), "check_old_years.json"), "w"), indent=1)
for k, v in out.items(): print(k, v)
