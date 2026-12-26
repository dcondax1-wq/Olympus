"""python research/memelab/captain/listed_hold.py <folder made by fetch_daily.py> : writes listed_hold.json"""
import glob, json, os, statistics as st, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from memelab import costs
src = sys.argv[1]
day = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t))
btc = {r[0]: r for r in json.load(open(os.path.join(src, "d_BTC.json")))}
rows = []
for f in sorted(glob.glob(os.path.join(src, "d_*.json"))):
    s = os.path.basename(f)[2:-5]
    if s == "BTC":
        continue
    d = json.load(open(f))
    a, z = d[1], d[-1]
    back = lambda p0, p1: round(costs.listed_round_trip(100, p0, p1)["back"], 2)
    rows.append(dict(coin=s, bought=day(a[0]), held_to=day(z[0]), days=len(d) - 1, back_100=back(a[1], z[4]), btc_back_100=back(btc[a[0]][1], btc[z[0]][4]), below_peak=round(z[4] / max(r[2] for r in d) - 1, 3)))
b = [r["back_100"] for r in rows]
out = dict(kind="tested", source="Coinbase daily candles", made=day(time.time()), note="survivor list, still worse than bitcoin. Bought on the second day on Coinbase, held to the last closed day. SHIB cost about 8 times more on Coinbase than on Binance that day: about $43 at the Binance price", n=len(rows), ended_up=sum(x > 100 for x in b), beat_btc=sum(r["back_100"] > r["btc_back_100"] for r in rows),
           median_back_100=round(st.median(b), 2), mean_back_100=round(st.mean(b), 2), btc_median_back_100=round(st.median(r["btc_back_100"] for r in rows), 2), median_days=st.median(r["days"] for r in rows), btc_mean_back_100=round(st.mean(r["btc_back_100"] for r in rows), 2), rows=rows)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "listed_hold.json"), "w"), indent=1)
print({k: v for k, v in out.items() if k != "rows"})
