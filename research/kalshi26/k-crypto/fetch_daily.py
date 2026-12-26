#!/usr/bin/env python3
"""B: 5 PM New York above/below markets, hourly quotes of the last 25 hours, strikes near the price. -> data/daily_<SYM>.json.gz
    python research/kalshi26/k-crypto/fetch_daily.py BTC|ETH
Strike names are built from the known grid; the settlement number comes from the 15-minute market that ends at the same second (same average)."""
import sys, os, json, gzip, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, "/home/user/kshare"); import kx
HERE = os.path.dirname(os.path.abspath(__file__)); NY = ZoneInfo("America/New_York")
f = lambda x: float(x) if x not in (None, "") else None


def main():
    for sym, step, wide in [x for x in (("BTC", 250, .055), ("ETH", None, .08)) if x[0] in sys.argv[1:]]:
        px = {r[0]: r[4] for r in json.load(gzip.open(os.path.join(HERE, "data", "spot1m_%s.json.gz" % sym)))}
        ev = {x[1]: float(x[4]) for x in json.load(open(os.path.join(HERE, "data", "list15_%s.json" % sym)))}
        if step is None:                                      # look the grid up once
            m = kx.get("markets", event_ticker="KXETHD-26DEC2217", limit=1000)["markets"]
            ks = sorted(float(x["floor_strike"]) for x in m); step = round(ks[1] - ks[0], 2); print("ETH grid", ks[:4], len(ks), step, flush=True)
        out, jobs, d = [], [], dt.date(2026, 11, 15)
        while d <= dt.date(2026, 12, 25):
            c = int(dt.datetime(d.year, d.month, d.day, 17, tzinfo=NY).timestamp()); e = "KX%sD-%s17" % (sym, d.strftime("%y%b%d").upper())
            s0 = px.get(c - 24 * 3600) or px.get(c - 24 * 3600 - 60)
            if s0 and c in ev:
                n0 = int(s0 / step); half = int(s0 * wide / step) + 1
                half = min(half, 16); jobs += [("%s-T%.2f" % (e, i * step - .01), i * step - .01, c, ev[c]) for i in range(n0 - half, n0 + half + 1)]
            d += dt.timedelta(1)
        by = {}
        for j in jobs: by.setdefault(j[2], []).append(j)
        days = sorted(by); i = 0
        while i < len(days):
            grp = days[i:i + 3]; i += 3; J = [j for c in grp for j in by[c]][:100]
            r = kx.get("markets/candlesticks", market_tickers=",".join(j[0] for j in J), start_ts=grp[0] - 25 * 3600, end_ts=grp[-1], period_interval=60) or {}
            q = {m["market_ticker"]: m["candlesticks"] for m in r.get("markets", [])}
            for t, k, c, e in J:
                cs = [[(c - x["end_period_ts"]) // 3600, f(x["yes_bid"].get("close_dollars")), f(x["yes_ask"].get("close_dollars")), f(x.get("volume_fp"))] for x in q.get(t, []) if c - 25 * 3600 <= x["end_period_ts"] <= c]
                if cs: out.append(dict(t=t, sym=sym, k=k, c=c, ev=e, q=cs))
            print(sym, i, len(J), len(out), flush=True)
            json.dump(out, gzip.open(os.path.join(HERE, "data", "daily_%s.json.gz" % sym), "wt"))


if __name__ == "__main__": main()
