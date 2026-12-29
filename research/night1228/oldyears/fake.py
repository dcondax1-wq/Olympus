"""Made-up bars and a stand-in Databento server, only to prove the chain. Nothing here says anything about the market.

Worlds: "null" = a random walk with NQ's long rise, its day shape and changing swings, no edge at all. "edge" = the same, but on 4 of 10 days the cash session drifts one way (random side): a market in which opening breakouts must work.
From 2021-10-18 on both worlds carry OUR OWN real bars (cut into minutes), so the overlap check is a real test of the cleaning (NQ; the made-up ES simply runs on)."""
import datetime as dt, io, json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
import numpy as np, pandas as pd
import fetch, clean

pub = lambda j: {x: y for x, y in j.items() if x not in ("k", "z", "h")}      # what Databento would tell about a job

NYT = "America/New_York"; COL = clean.COL
LEVEL = {"NQ": (1830.0, 15139.0, .0068), "ES": (1060.0, 4460.0, .0058)}            # price in June 2010, in Oct 2021, day swing


def calendar(last):
    d = pd.bdate_range("2010-06-07", last); hol = set(); early = set()
    for y in range(2010, 2022):
        th = pd.Timestamp(y, 11, 1); th += pd.Timedelta(days=(3 - th.dayofweek) % 7 + 21); hol |= {pd.Timestamp(y, 12, 25), pd.Timestamp(y, 1, 1), th, pd.Timestamp(y, 7, 4)}; early |= {th + pd.Timedelta(days=1), pd.Timestamp(y, 12, 24)}
    return pd.DatetimeIndex([x for x in d if x not in hol]), early


def path(sym, world, seed):
    """one underlying price for every minute of 2010-06-07 .. 2021-10-15: time, o, h, l, c (floats), volume"""
    g = np.random.default_rng(seed); days, early = calendar("2021-10-15" if sym == "NQ" else "2021-12-31"); n = len(days); a, z, swing = LEVEL[sym]; mins = np.arange(1380); mod = (1080 + mins) % 1440; cash = (mod >= 570) & (mod < 960)
    shape = np.where(cash, 1.0 + 1.2 * np.exp(-np.abs(mod - 570) / 25.0) + .5 * np.exp(-np.abs(mod - 958) / 30.0), .34); shape = shape / np.sqrt((shape ** 2).sum())
    lv = np.zeros(n)
    for i in range(1, n): lv[i] = .97 * lv[i - 1] + .10 * g.standard_normal()
    sig = swing * 1.45 * np.exp(lv - lv.var() / 2); t0 = np.array([int(pd.Timestamp(x - pd.Timedelta(days=1)).tz_localize(NYT).replace(hour=18).timestamp()) for x in days])
    inc = g.standard_normal((n, 1380, 4)).astype("float32") * (shape[None, :, None] / 2.0) * sig[:, None, None]
    if world == "edge": side = np.where(g.random(n) < .4, np.where(g.random(n) < .5, 1, -1), 0); inc += (side * sig * 1.3 / (390 * 4))[:, None, None] * cash[None, :, None]
    inc += (np.log(z / a) - float(inc.sum())) / inc.size; x = np.log(a) + np.cumsum(inc.reshape(-1).astype(float)).reshape(n * 1380, 4); o = np.r_[np.log(a), x[:-1, 3]]; q = np.c_[o, x]; vr = ((shape[None, :] / 2.0 * sig[:, None]) ** 2).reshape(-1, 1)
    up = (q[:, :-1] + q[:, 1:] + np.sqrt((q[:, 1:] - q[:, :-1]) ** 2 - 2 * vr * np.log(1 - g.random((len(q), 4))))) / 2; dn = (q[:, :-1] + q[:, 1:] - np.sqrt((q[:, 1:] - q[:, :-1]) ** 2 - 2 * vr * np.log(1 - g.random((len(q), 4))))) / 2      # the true high / low between two steps (Brownian bridge): without it a stop order would be filled better than any market does
    hi, lo, op, cl = np.exp(up.max(1)), np.exp(dn.min(1)), np.exp(q[:, 0]), np.exp(q[:, 4])
    t = (t0[:, None] + mins * 60).ravel(); v = np.maximum(1, (np.tile(np.where(cash, 900, 60), n) * np.exp(.5 * g.standard_normal(n * 1380))).astype(int)); keep = np.ones(n * 1380, bool); thin = (np.repeat(days.year.to_numpy(), 1380) < 2014) & ~np.tile(cash, n); keep &= ~(thin & (g.random(len(keep)) < .15))
    keep &= ~(np.repeat(np.array([x in early for x in days]), 1380) & np.tile((mod >= 795) & (mod < 1020), n)); return pd.DataFrame(dict(time=t, open=op, high=hi, low=lo, close=cl, volume=v))[keep].reset_index(drop=True)


def own_minutes():
    """our real 5-minute bars of 2021-10-17 .. 12-31 (raw prices) cut into five minutes that add up to them again"""
    d = clean.unadjust(os.path.join(clean.REPO, "data", "NQ_5m.csv"), os.path.join(clean.REPO, "data", "NQ_rolls.json")); d = d[d.time < int(pd.Timestamp("2021-12-31 17:00", tz=NYT).timestamp())].copy(); d[COL] = (d[COL] / .25).round() * .25; x = minutes_of(d); return x[x.volume > 0].reset_index(drop=True)


def contracts(sym, world, seed, gap=-5.25):
    """window key -> Databento-style csv text, priced per contract (the carry fades to expiry, so every contract change has a gap)"""
    S = path(sym, world, seed); own = own_minutes() if sym == "NQ" else None; g = np.random.default_rng(seed + 1); W = fetch.windows(sym); out = {}; ts = S.time.to_numpy(); sec = lambda x: int(x.timestamp())
    for i, w in enumerate(W):
        a, z = sec(w[1]), sec(w[2]); x = S[(ts >= a) & (ts < z)].copy(); yrs = (sec(w[3]) + 4 * 86400 - x.time.to_numpy()) / 31557600; carry = .002 if w[1].year < 2016 else .015 if w[1].year < 2020 else -.004
        f = np.exp(carry * yrs)[:, None]; x[COL] = np.round(x[COL].to_numpy() * f / .25) * .25
        if own is not None and z > clean.OWN_FIRST:
            y = own[(own.time >= a) & (own.time < z)].copy()
            if w[0] == "NQH2": s = sec(W[i - 1][3]); y.loc[y.time < s, COL] += gap
            x = pd.concat([x[x.time < clean.OWN_FIRST], y])
        if i in (2, 5): e = x.iloc[[1000]].copy(); e["time"] = int(pd.Timestamp("2010-11-10 17:10" if i == 2 else "2011-08-10 17:05", tz=NYT).timestamp()); x = pd.concat([x, e, x.iloc[[50]]]).sort_values("time", kind="stable")       # a bar in the 17:00 break, a doubled minute
        if i == 7: x.iloc[500, x.columns.get_loc("low")] = x.high.iloc[500] + 1                                     # one impossible bar
        px = {c: np.round(x[c].to_numpy() * 1e9).astype("int64") for c in COL}; out[fetch.key(w)] = pd.DataFrame({"ts_event": x.time.to_numpy() * 10 ** 9, "rtype": 33, "publisher_id": 1, "instrument_id": 1000 + i, **px, "volume": x.volume.to_numpy(), "symbol": w[0]})
    return out


class Server:
    """Databento's price, order, list and download calls, with a till that counts. faults: lose = the answer to that order is lost after it was booked, cut = first download of every 7th file breaks off, busy = that order is turned away once, odd = existing orders are described in a way we cannot read"""
    def __init__(s, frames, per_gb, key=True, faults=()):
        import zstandard; s.frames, s.per_gb, s.key, s.faults = frames, per_gb, key, set(faults); s.jobs, s.tries, s.calls = [], {}, {}; s.zip = lambda b: zstandard.ZstdCompressor(level=1).compress(b); me = s
        class H(BaseHTTPRequestHandler):
            def log_message(q, *a): pass
            def reply(q, o, code=200, raw=False, head=()):
                b = o if raw else json.dumps(o).encode(); q.send_response(code); [q.send_header(*h) for h in head]; q.send_header("Content-Length", str(len(b))); q.end_headers(); q.wfile.write(b)
            def do_POST(q): q.go({k: v[0] for k, v in parse_qs(q.rfile.read(int(q.headers["Content-Length"])).decode()).items()})
            def do_GET(q): q.go({k: v[0] for k, v in parse_qs(urlparse(q.path).query).items()})
            def go(q, a):
                p = urlparse(q.path).path.replace("/v0/", ""); me.calls[p.split("/")[0] if p.startswith("batch/") else p] = me.calls.get(p, 0) + 1
                if not me.key: return q.reply(dict(detail="Authentication failed."), 401)
                k = f"{a.get('symbols')}_{a.get('start', '')[:10].replace('-', '')}"; cost = lambda k: round(len(me.frames[k]) * 56 / 1e9 * me.per_gb, 6)
                if p == "metadata.get_cost": return q.reply(cost(k))
                if p == "metadata.get_dataset_condition": return q.reply([dict(date="2013-05-01", condition="degraded"), dict(date="2013-05-02", condition="available")])
                if p == "batch.submit_job":
                    n = len(me.jobs)
                    if "busy" in me.faults and n == 4: me.faults.discard("busy"); return q.reply({}, 429, head=[("Retry-After", "0")])
                    me.jobs.append(dict(id=f"JOB-{n}", k=k, state="done", symbols=a["symbols"], schema=a["schema"], start=a["start"] + ".000000000Z", end=a["end"] + ".000000000Z", cost_usd=cost(k), ts_received=time.time()))
                    if "lose" in me.faults and n == 9: me.faults.discard("lose"); q.connection.close(); return
                    return q.reply(pub(me.jobs[-1]))
                if p == "batch.list_jobs": return q.reply([dict(id=j["id"], state=j["state"], ts_received=j["ts_received"]) for j in me.jobs])
                j = next((j for j in me.jobs if j["id"] == a.get("job_id", p.split("/")[-1])), None)
                if p == "batch.get_job_details": return q.reply(pub(j) if "odd" not in me.faults else dict(pub(j), start="06/06/2010"))
                if j is None: return q.reply({}, 404)
                if "z" not in j:
                    import hashlib; j["z"] = me.zip(me.frames[j["k"]].to_csv(index=False).encode()); j["h"] = hashlib.sha256(j["z"]).hexdigest()
                if p == "batch.list_files": return q.reply([dict(filename="manifest.json", size=2, hash="sha256:0", urls=dict(https="x")), dict(filename="glbx-mdp3.ohlcv-1m.csv.zst", size=len(j["z"]), hash="sha256:" + j["h"], urls=dict(https=f"{me.url}/v0/batch/download/{j['id']}"))])
                me.tries[j["id"]] = me.tries.get(j["id"], 0) + 1; b = j["z"]
                if "cut" in me.faults and int(j["id"][4:]) % 7 == 3 and me.tries[j["id"]] == 1: b = b[:len(b) // 2]
                q.reply(b, raw=True)
        s.http = ThreadingHTTPServer(("127.0.0.1", 0), H); s.url = f"http://127.0.0.1:{s.http.server_port}"; threading.Thread(target=s.http.serve_forever, daemon=True).start()
    billed = property(lambda s: round(sum(j["cost_usd"] for j in s.jobs), 2))


def minutes_of(d):
    """5-minute bars cut into five minutes that add up to them again (the minutes in between are made up)"""
    v = d.volume.to_numpy("int64"); up = (d.close >= d.open).to_numpy(); O, H, L, C = (d[c].to_numpy() for c in COL); a, b = np.where(up, L, H), np.where(up, H, L); pts = [O, O, a, b, C, C]
    out = [pd.DataFrame(dict(time=d.time.to_numpy() + 60 * i, open=pts[i], high=np.maximum(pts[i], pts[i + 1]), low=np.minimum(pts[i], pts[i + 1]), close=pts[i + 1], volume=np.where(i < 4, v // 5, v - 4 * (v // 5)))) for i in range(5)]
    return pd.concat(out).sort_values("time", ignore_index=True)


def mark(d, what): os.makedirs(d, exist_ok=True); open(f"{d}/MADE_UP.txt", "w").write(what)
def nt_write(name, x, d, hand=False):
    """one contract the way NinjaTrader leaves it: the exporter's csv (open time, UTC), or a hand-made export (close time, New York clock)"""
    os.makedirs(d, exist_ok=True); x = x[["time", *COL, "volume"]]
    if not hand: return x.to_csv(f"{d}/{name}_1m.csv", index=False)
    s = pd.to_datetime(x.time + 60, unit="s", utc=True).dt.tz_convert(NYT).dt.strftime("%Y%m%d %H%M%S"); pd.DataFrame(dict(s=s, **{c: x[c] for c in COL}, v=x.volume)).to_csv(f"{d}/{name.replace('_', ' ')}.Last.txt", sep=";", header=False, index=False)


MM = {"H": "03", "M": "06", "U": "09", "Z": "12"}
def nt_old(frames, d, first=2010):
    """the made-up old contracts (same bars as the Databento world) as NinjaTrader files, from the contracts of `first` on"""
    for k, f in frames.items():
        w = next(w for w in fetch.windows("NQ") if fetch.key(w) == k)
        if w[3].year >= first: nt_write(f"NQ_{MM[k[2]]}-{w[3].year % 100:02d}" + ("_old" if k[:4] in ("NQZ1", "NQH2") else ""), pd.DataFrame(dict(time=f.ts_event // 10 ** 9, **{c: f[c] / 1e9 for c in COL}, volume=f.volume)), d)


def nt_new(d, holes=False, hand=("NQM23",)):
    """the 18 contracts of the export list, made of OUR bars: real 5-minute bars with made-up minutes inside to 2025-12-28, our real minutes after. holes: every third session loses its cash hours"""
    import sys; sys.path.insert(0, os.path.join(clean.REPO, "tools")); import nt_hist_1m as H; g = lambda n: os.path.join(clean.REPO, "data", n); R = json.load(open(g("NQ_rolls.json")))["rolls"]
    x = minutes_of(clean.unadjust(g("NQ_5m.csv"), g("NQ_rolls.json"))); x = x[(x.time >= H.START_T) & (x.time < H.END_T) & (x.volume > 0)]; y = clean.unadjust(g("NQ_1m.csv"), g("NQ_rolls.json")); x = pd.concat([x, y[y.time < H.OVERLAP_TO][x.columns]], ignore_index=True)
    if holes: day = (x.time + 3600) // 86400; mod = (x.time // 60) % 1440; x = x[~((day % 3 == 0) & (mod > 870) & (mod < 1000))]
    for c, a, z in H.segments(json.load(open(g("NQ_rolls.json")))):
        p = x[(x.time >= a) & (x.time < z)]; gap = next((r["gap"] for r in R if r["to"] == c), 0.0); q = x[(x.time >= a - 2 * 86400) & (x.time < a)].copy(); q[COL] += gap; nt_write(f"NQ_{MM[c[2]]}-{c[3:]}", pd.concat([q, p]), d, c in hand)
