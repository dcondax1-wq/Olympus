"""Live check, paper: tomorrow's max / min from 122 ensemble runs a city (GEFS, ECMWF, ICON through Open-Meteo, free, no key), kept in ensembles.jsonl because no free archive keeps the
members. Later days can then be tested with the true ensemble spread.
python forward.py log            one row a city and kind for tomorrow (and today), no Kalshi request
python forward.py calm            tonight's paper picks; `settle` reads their results
python forward.py score          rows whose day is over, against the NWS climate report"""
import json, time, urllib.request, zoneinfo
from lib import *
LOG = os.path.join(HERE, "ensembles.jsonl")
LL = dict(KNYC=(40.7789, -73.9692), KMDW=(41.7842, -87.7553), KMIA=(25.788, -80.3169), KAUS=(30.1831, -97.6799), KLAX=(33.9382, -118.3866), KDEN=(39.8466, -104.6562), KPHL=(39.8733, -75.2268), KSFO=(37.6196, -122.3656),
          KPHX=(33.4278, -112.0037), KATL=(33.6301, -84.4418), KSEA=(47.4447, -122.3144), KBOS=(42.3606, -71.0097), KDFW=(32.8978, -97.0189), KDCA=(38.8472, -77.0345), KLAS=(36.0719, -115.1634), KHOU=(29.6375, -95.2824),
          KMSP=(44.8831, -93.2289), KOKC=(35.3889, -97.6006), KMSY=(29.9933, -90.2511), KSAT=(29.5443, -98.4839))
MODELS = dict(gefs="gfs025", ecmwf="ecmwf_ifs025", icon="icon_seamless")


def fetch(model, days=3):
    """{station: [(hour stamps), member rows]} of hourly temperatures in F"""
    k = list(LL); u = ("https://ensemble-api.open-meteo.com/v1/ensemble?latitude=" + ",".join(str(LL[s][0]) for s in k) + "&longitude=" + ",".join(str(LL[s][1]) for s in k)
                       + f"&hourly=temperature_2m&models={model}&forecast_days={days}&temperature_unit=fahrenheit&timeformat=unixtime&timezone=GMT")
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research/1"}), timeout=90)); out = {}
    for s, x in zip(k, r):
        h = x["hourly"]; out[s] = np.array(h["time"]), np.array([[np.nan if z is None else z for z in v] for n, v in h.items() if n != "time"], float)
    return out


def log():
    now = time.time(); G = {n: fetch(m) for n, m in MODELS.items()}; n = 0
    with open(LOG, "a") as o:
        for s in LL:
            for ahead in (0, 1):
                d = str((dt.datetime.fromtimestamp(now, dt.timezone.utc) + dt.timedelta(hours=TZ[s])).date() + dt.timedelta(ahead)); a = day0(s, d)
                for k in "xn":
                    row = dict(at=dt.datetime.fromtimestamp(now, dt.timezone.utc).isoformat(timespec="seconds"), st=s, day=d, k=k); al = []
                    for mn, g in G.items():
                        t, v = g[s]; z = v[:, (t >= a) & (t < a + 86400)]
                        if z.shape[1] < 22 or np.isnan(z).any(): continue
                        z = z.max(1) if k == "x" else z.min(1); al += list(z); row[mn] = [round(float(z.mean()), 1), round(float(z.std()), 2), len(z)]
                    if al: row["all"] = [round(float(np.mean(al)), 1), round(float(np.std(al)), 2), len(al)]; o.write(json.dumps(row) + "\n"); n += 1
    print("rows", n)


def calm():
    """tonight's paper picks of the calm-favourite rule at the real ask, with what was on offer. Run once an evening from 15:00 to midnight local. -> forward_bets.jsonl"""
    import kx
    sys.path.insert(0, os.path.join(HERE, "../../..")); from kalshilab.strategies.k_weather_calm import CITIES, blend, FROM, CALM
    now = dt.datetime.now(dt.timezone.utc); F = os.path.join(HERE, "forward_bets.jsonl"); had = {json.loads(l)["event"] for l in open(F)} if os.path.exists(F) else set()
    for s, (city, st, off) in CITIES.items():
        loc = now + dt.timedelta(hours=off); day = loc.date() + dt.timedelta(1); ev = f"{s}-{day.strftime('%y%b%d').upper()}"
        if ev in had or loc.hour < FROM: continue
        b = blend(st, day, now)
        if not b or b[1] > CALM: continue
        ms = (kx.get("markets", fresh=True, event_ticker=ev) or {}).get("markets", []); q = [(float(m["yes_bid_dollars"] or 0), float(m["yes_ask_dollars"] or 1), m) for m in ms]
        if len(q) < 4: continue
        x = max(q, key=lambda z: z[0] + z[1]); m = x[2]; ok = x[1] - x[0] <= .0601 and .02 <= x[1] <= .98
        row = dict(at=now.isoformat(timespec="seconds"), event=ev, ticker=m["ticker"], bucket=m.get("yes_sub_title"), side="yes", bid=x[0], ask=x[1], fee=fee(x[1]), on_offer=float(m.get("yes_ask_size_fp") or 0), blend=b[0], spread=b[1], bet=ok)
        open(F, "a").write(json.dumps(row) + "\n"); print(row)


def settle():
    """results of the paper picks whose market is settled"""
    import kx
    R = [json.loads(l) for l in open(os.path.join(HERE, "forward_bets.jsonl"))]; res = {m["ticker"]: m.get("result") for i in range(0, len(R), 100) for m in kx.get("markets", fresh=True, tickers=",".join(r["ticker"] for r in R[i:i + 100]))["markets"]}
    P = [(res[r["ticker"]] == "yes") - r["ask"] - r["fee"] for r in R if r["bet"] and res.get(r["ticker"]) in ("yes", "no")]; print("settled", len(P), "won", sum(p > 0 for p in P), "cents a contract", round(100 * float(np.mean(P)), 1) if P else None)


def score():
    c = {}; P = collections.defaultdict(list)
    for l in open(LOG):
        r = json.loads(l); s = r["st"]
        if s not in c: c[s] = {x["valid"]: (x["high"], x["low"]) for x in json.load(urllib.request.urlopen(f"https://mesonet.agron.iastate.edu/json/cli.py?station={s}&year={r['day'][:4]}", timeout=60))["results"]}
        y = c[s].get(r["day"], (None, None))[r["k"] == "n"]
        if isinstance(y, (int, float)) and r["at"][:10] <= r["day"]:
            for m in ("gefs", "ecmwf", "icon", "all"):
                if m in r: P[r["k"], m].append((y - r[m][0], r[m][1]))
    for k, v in sorted(P.items()): e = np.array(v); print(k, "n", len(v), "bias", round(e[:, 0].mean(), 2), "typical miss", round(float(np.sqrt((e[:, 0] ** 2).mean())), 2), "ensemble spread", round(e[:, 1].mean(), 2))


if __name__ == "__main__": dict(log=log, score=score, calm=calm, settle=settle)[sys.argv[1]]()
