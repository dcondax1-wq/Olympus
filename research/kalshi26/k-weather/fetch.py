"""Everything the study reads. Raw files stay outside the repo (~/.cache/kweather).  python fetch.py wx|kalshi
Weather from the Iowa Environmental Mesonet (free, no key); Kalshi only through the shared `kx` clock."""
import calendar, csv, datetime as dt, gzip, io, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.expanduser("~/.cache/kweather"); os.makedirs(OUT, exist_ok=True)
sys.path[:0] = ["/home/user/kshare", os.path.join(HERE, "..", "..", "kalshi_edge_C")]
from mos_fetch import STATIONS
IEM = "https://mesonet.agron.iastate.edu/"
CITY = dict(STATIONS, SDF="KSDF", SAN="KSAN", EWR="KEWR", TTN="KTTN")
TZ = {**dict.fromkeys("KNYC KMIA KPHL KATL KBOS KDCA KEWR KTTN KSDF".split(), -5), **dict.fromkeys("KMDW KAUS KDFW KHOU KMSP KOKC KMSY KSAT".split(), -6),
      **dict.fromkeys(["KDEN", "KPHX"], -7), **dict.fromkeys("KLAX KSFO KSEA KLAS KSAN".split(), -8)}
ABROAD = {"EGLL": 0, "EHAM": 1, "EBBR": 1, "EDDB": 1, "LSGG": 1, "LTFM": 3, "RKSI": 9, "RJTT": 9, "VHHH": 8, "SBGR": -3}   # standard hours from UTC


def g(u, name):
    fn = os.path.join(OUT, name)
    if os.path.exists(fn): return gzip.open(fn, "rt").read()
    for k in range(5):
        try:
            time.sleep(1.0); r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research/1"}), timeout=170).read().decode("latin-1")
            with gzip.open(fn + ".t", "wt") as o: o.write(r)
            os.replace(fn + ".t", fn); return r
        except OSError as e: print("retry", name, repr(e)[:90], flush=True); time.sleep(6 * (k + 1))
    return ""


def wx():
    for st in sorted(set(CITY.values())):
        g(f"{IEM}json/cli.py?station={st}&year=2026", f"cli_{st}.gz")
        g(f"{IEM}cgi-bin/request/mos.py?station={st}&model=NBS&sts=2026-03-01T00:00Z&ets=2026-12-27T00:00Z&format=csv", f"nbs_{st}.gz")
        g(f"{IEM}cgi-bin/request/asos.py?station={st[1:]}&data=tmpf&data=metar&year1=2026&month1=3&day1=1&year2=2026&month2=12&day2=27&tz=Etc/UTC&format=onlycomma&latlon=no&missing=M&direct=no&report_type=3&report_type=4", f"obs_{st}.gz")
        r = g(f"{IEM}cgi-bin/afos/retrieve.py?pil=DSM{st[1:]}&sdate=2026-09-01T00:00Z&edate=2026-12-27T00:00Z&limit=9999&fmt=text", f"dsm_{st}.gz")
        print(st, len(r), flush=True)
    for st in ABROAD:
        r = g(f"{IEM}cgi-bin/request/asos.py?station={st}&data=tmpc&data=metar&year1=2026&month1=9&day1=1&year2=2026&month2=12&day2=27&tz=Etc/UTC&format=onlycomma&latlon=no&missing=M&direct=no&report_type=3&report_type=4", f"obs_{st}.gz")
        print(st, len(r), flush=True)


ts = lambda s: calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")) if s else None
f = lambda x: None if x in (None, "") else float(x)
T0 = calendar.timegm((2026, 11, 11, 6, 0, 0)); T1 = calendar.timegm((2026, 12, 26, 12, 0, 0))


def candles(ms, lo_of, hi_of, per, cap=9500):
    """fills m['k'] = [[end, bid, ask, volume, low, high]]; neighbours in time share a request"""
    import kx
    ms = sorted(ms, key=hi_of); i = 0; jobs = []
    while i < len(ms):
        lo, hi, j = lo_of(ms[i]), hi_of(ms[i]), i + 1
        while j < len(ms) and j - i < 100:
            a, b = min(lo, lo_of(ms[j])), max(hi, hi_of(ms[j]))
            if (b - a) / (60 * per) * (j - i + 1) > cap: break
            lo, hi, j = a, b, j + 1
        jobs.append((ms[i:j], lo, hi)); i = j
    print("requests", len(jobs), flush=True)
    def one(job):
        part, lo, hi = job; d = kx.get("markets/candlesticks", market_tickers=",".join(m["t"] for m in part), start_ts=int(lo), end_ts=int(hi), period_interval=per)
        by = {x["market_ticker"]: x["candlesticks"] for x in (d or {}).get("markets", [])}
        for m in part:
            m["k"] = [[c["end_period_ts"], f(c["yes_bid"].get("close_dollars")), f(c["yes_ask"].get("close_dollars")), f(c.get("volume_fp")) or 0,
                       f(c["price"].get("low_dollars")), f(c["price"].get("high_dollars"))] for c in by.get(m["t"], [])]
        print(time.strftime("%H:%M:%S"), "candles", len(part), flush=True)
    with ThreadPoolExecutor(4) as p: list(p.map(one, jobs))
    return ms


MAIN = "NY CHI MIA AUS LAX DEN PHIL TSFO TPHX TATL TSEA TBOS TDAL TDC TLV THOU TMIN TOKC TNOLA TSATX".split()
SETS = dict(high=["KXHIGH" + c for c in MAIN], abroad=["KXHIGHCRKSI", "KXHIGHCRJTT", "KXHIGHCEBBR", "KXHIGHCEGLL", "KXLOWCEGLL", "KXLOWCRKSI"],
            low=["KXLOWT" + c for c in "NYC AUS DEN CHI MIA LAX PHIL".split()])      # the traded ones; the request budget is shared by ten lanes


def kalshi(which):
    """the shared clock gives each lane only a few requests a minute: the most useful group first, each group saved on its own"""
    import kx
    def listing(s):
        ms, cur = [], None
        while True:
            q = dict(series_ticker=s, status="settled", limit=1000, min_close_ts=T0, max_close_ts=T1)
            if cur: q["cursor"] = cur
            d = kx.get("markets", **q) or {}
            for m in d.get("markets", []):
                if m.get("result") in ("yes", "no"):
                    ms.append(dict(t=m["ticker"], e=m["event_ticker"], s=s, res=m["result"], ot=ts(m["open_time"]), ct=ts(m["close_time"]), xt=ts(m.get("expected_expiration_time")),
                                   st=m.get("strike_type"), fs=m.get("floor_strike"), cs=m.get("cap_strike"), ev=m.get("expiration_value"), vol=f(m.get("volume_fp")) or 0, sub=m.get("yes_sub_title")))
            cur = d.get("cursor")
            if not cur or len(d.get("markets", [])) < 1000: break
        print(time.strftime("%H:%M:%S"), s, len(ms), flush=True)
        return ms
    with ThreadPoolExecutor(4) as p: ms = sum(p.map(listing, SETS[which]), [])
    json.dump(ms, open(f"{OUT}/list_{which}.json", "w"))
    candles(ms, lambda m: m["ct"] - 32 * 3600, lambda m: m["ct"], 60)
    with gzip.open(f"{OUT}/hourly_{which}.json.gz", "wt") as o: json.dump(ms, o)
    print("saved", which, flush=True)


if __name__ == "__main__": wx() if sys.argv[1] == "wx" else [kalshi(w) for w in sys.argv[2:] or SETS]
