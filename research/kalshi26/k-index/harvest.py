"""Fresh block, thrifty: settled S&P / Nasdaq markets Nov 14 to Dec 24 2026 with real 1-minute bid / ask (last 66 min) and hourly bid / ask of the daily ranges.
All requests go through the shared clock (kx). Hourly tickers are built from their fixed 5 / 20-point grid around the futures level one hour before the close (never around the
result), so no listing is needed. Restart = free (cache). First the daily hours, then the 16:00 close and the other hours in turn, days in random order: a stopped run is an even sample.
    python research/kalshi26/k-index/harvest.py [--build]     # --build: only write the file from what is in the cache"""
import datetime as dt, gzip, json, os, random, sys, hashlib, urllib.parse
sys.path.insert(0, os.environ.get("KX", "/home/user/kshare")); import kx
import model as M
HERE = M.HERE; ET = M.ET; ts = lambda s: int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()); MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
BUILD = "--build" in sys.argv; GRID = {"KXINXU": 5, "KXNASDAQ100U": 20}; TAG = {"KXINXU": lambda k: f"T{k - .0001:.4f}", "KXNASDAQ100U": lambda k: f"T{k - .01:.2f}"}; HALF = {"2026-11-27": 13, "2026-12-24": 13}; OFF = {"2026-11-26", "2026-12-25"}


def get(path, **q):
    if BUILD:
        f = os.path.join(kx.CACHE, hashlib.sha1((f"{kx.BASE}/{path}?" + urllib.parse.urlencode(q)).encode()).hexdigest() + ".json"); return json.load(open(f)) if os.path.exists(f) else None
    return kx.get(path, **q)


def c100(x): return None if not x or x.get("close_dollars") is None else round(float(x["close_dollars"]) * 100, 2)


def candles(tk, lo, hi, step):
    r = get("markets/candlesticks", market_tickers=",".join(tk), start_ts=lo, end_ts=hi, period_interval=step)
    if r is None: return None
    return {m.get("market_ticker") or m.get("ticker"): {k["end_period_ts"]: [c100(k.get("yes_bid")), c100(k.get("yes_ask")), round(float(k.get("volume_fp") or 0), 1)] for k in m.get("candlesticks", [])
                                                       if c100(k.get("yes_bid")) is not None and c100(k.get("yes_ask")) is not None} for m in r.get("markets", [])}


def daily_list(s):
    out, cur = [], None
    while True:
        r = get("markets", **dict(series_ticker=s, status="settled", limit=1000, **({"cursor": cur} if cur else {}))) or {}
        out += [m for m in r.get("markets", []) if m.get("result") in ("yes", "no")]; cur = r.get("cursor")
        if not cur or not r.get("markets"): return out


def ev_t(s, ct): d = dt.datetime.fromtimestamp(ct, ET); return f"{s}-{d.year % 100:02d}{MON[d.month - 1]}{d.day:02d}H{d.hour:02d}00"


def level(sym, t):            # the basis rule of the first run, kept so that the same tickers are asked and the cache holds. It only centres the strike grid
    p, b = M.price(sym, t), M.basis(sym, t, {"ES": "last", "NQ": "med7"}[sym]); return None if p is None or b is None else p - b


def strikes(s, ct, n):
    lv = level(M.SYM[s], ct - 3600)
    if lv is None: return []
    g = GRID[s]; k0 = round(lv / g); return [(f"{ev_t(s, ct)}-{TAG[s](k * g)}", k * g) for k in range(k0 - n // 2, k0 - n // 2 + n)]


def main():
    cts, d = [], dt.date(2026, 11, 14)
    while d <= dt.date(2026, 12, 24):
        if d.weekday() < 5 and d.isoformat() not in OFF: cts += [int(dt.datetime(d.year, d.month, d.day, h, tzinfo=ET).timestamp()) for h in range(10, HALF.get(d.isoformat(), 16) + 1)]
        d += dt.timedelta(1)
    p = os.path.join(HERE, "data", "fresh_events.json"); EV = {k: {s: v for s, v in e.items() if v[1]} for k, e in (json.load(open(p)) if os.path.exists(p) else {}).items()}
    dl = {s: [m for m in daily_list(s) if ts(m["close_time"]) >= cts[0]] for s in ("KXINX", "KXNASDAQ100")}; print({s: len(v) for s, v in dl.items()}, flush=True)
    for s, v in dl.items():
        for m in v:
            if m.get("expiration_value"): EV.setdefault(str(ts(m["close_time"])), {})[s] = [m["event_ticker"], m["expiration_value"], m.get("settlement_ts"), 0]
    # settle value of every hourly event: a strike near the previous evening's level exists in all of them
    need = []
    for ct in cts:
        for s in GRID:
            q, b = M.price(M.SYM[s], ct - 3600), M._pr(M.SYM[s])[1]
            if q and s not in EV.get(str(ct), {}) and not BUILD: need.append(f"{ev_t(s, ct)}-{TAG[s](round((q - b[-1]) / GRID[s]) * GRID[s])}")
    for i in range(0, len(need), 100):
        for m in (kx.get("markets", tickers=",".join(need[i:i + 100]), limit=1000) or {}).get("markets", []):
            if m.get("expiration_value"): EV.setdefault(str(ts(m["close_time"])), {})[m["event_ticker"].split("-")[0]] = [m["event_ticker"], m["expiration_value"], m.get("settlement_ts"), 0]
    json.dump(EV, open(p, "w"), indent=0); M._pr.cache_clear(); print("events", len(EV), "asked", len(need), flush=True)
    rows = {}
    def put(s, t, ct, st, fs, cs, vol=0):
        e = float(EV[str(ct)][s][1]); y = (e > fs - .0001 if st in M_UP else e < cs if st == "less" else fs <= e <= cs + .0001)
        return rows.setdefault(t, dict(s=s, t=t, e=t.rsplit("-", 1)[0], ct=ct, st=st, fs=fs, cs=cs, res="yes" if y else "no", ev=e, vol=vol, m={}, h={}))
    # daily ranges: 13 nearest to the level 6 h before the close, four days a request
    D = {}
    for s, v in dl.items():
        for m in v:
            ct = ts(m["close_time"]); lv = level(M.SYM[s], ct - 6 * 3600) or level(M.SYM[s], ct - 3600)
            if lv: D.setdefault(ct, {}).setdefault(s, []).append((abs(((m.get("floor_strike") or m["cap_strike"]) + (m.get("cap_strike") or m["floor_strike"])) / 2 - lv), m))
    D = {ct: [m for s in v for _, m in sorted(v[s], key=lambda x: x[0])[:13]] for ct, v in D.items()}; key = sorted(D); bad = 0
    for i in range(0, len(key), 3):
        g = key[i:i + 3]; r = candles([m["ticker"] for ct in g for m in D[ct]], g[0] - 26 * 3600, g[-1], 60)
        print("daily hours", i // 3 + 1, "held" if r else "missing", dt.datetime.now(ET).strftime("%H:%M"), flush=True)
        for ct in g:
            for m in D[ct]:
                if m["ticker"].split("-")[0] not in EV.get(str(ct), {}): continue
                x = put(m["ticker"].split("-")[0], m["ticker"], ct, m["strike_type"], m.get("floor_strike"), m.get("cap_strike"), float(m.get("volume_fp") or 0)); bad += x["res"] != m["result"]
                x["h"] = {str((ct - k) // 3600): q for k, q in ((r or {}).get(m["ticker"]) or {}).items() if 0 <= ct - k <= 26 * 3600}
    print("daily markets", len(rows), "result differs from the settle value:", bad, flush=True)
    def minutes(tk, lo, hi):          # tk: ticker -> (s, ct, st, fs, cs)
        r = candles(list(tk), lo, hi, 1)
        for t, (s, ct, st, fs, cs) in tk.items():
            c = (r or {}).get(t)
            if c and str(ct) in EV and s in EV[str(ct)]: put(s, t, ct, st, fs, cs)["m"].update({str((ct - k) // 60): q for k, q in c.items() if 0 <= ct - k <= 66 * 60})
        return r is not None
    done = 0; last = [ct for ct in cts if ct in D]; jobs = []
    for ct in last:
        tk = {m["ticker"]: (m["ticker"].split("-")[0], ct, m["strike_type"], m.get("floor_strike"), m.get("cap_strike")) for m in D[ct]}
        for s, n in (("KXINXU", 38), ("KXNASDAQ100U", 36)): tk.update({t: (s, ct, "greater_or_equal", k, None) for t, k in strikes(s, ct, n)})
        jobs.append((tk, ct - 4020, ct))
    rest = []
    for ct in cts:
        if ct in D or ct + 3600 in rest or dt.datetime.fromtimestamp(ct, ET).hour % 2: continue
        g = [c for c in (ct, ct + 3600) if c not in D and c in cts]; tk = {t: (s, c, "greater_or_equal", k, None) for c in g for s in GRID for t, k in strikes(s, c, 19)}; rest.append((tk, ct - 4020, g[-1]))
    random.Random(26).shuffle(rest)
    random.Random(7).shuffle(jobs); mix = [x for p in zip(jobs, rest) for x in p]; mix += rest[len(jobs):]          # the 16:00 close and the other hours in turn, days in random order
    held = set()
    if not BUILD:                                 # what earlier runs already hold is read from the cache, nothing is asked twice
        for tk, lo, hi in mix:
            f = os.path.join(kx.CACHE, hashlib.sha1((f"{kx.BASE}/markets/candlesticks?" + urllib.parse.urlencode(dict(market_tickers=",".join(tk), start_ts=lo, end_ts=hi, period_interval=1))).encode()).hexdigest() + ".json")
            if os.path.exists(f): done += minutes(tk, lo, hi); held |= {v[1] for v in tk.values()}
    # amendment 3: from here on the S&P alone, three settle hours a request
    sp = []
    for ct in cts:
        h = dt.datetime.fromtimestamp(ct, ET).hour
        if h not in (10, 13): continue
        g = [c for c in (ct, ct + 3600, ct + 7200) if c in cts and c not in D]; tk = {t: ("KXINXU", c, "greater_or_equal", k, None) for c in g for t, k in strikes("KXINXU", c, 17)}
        if tk: sp.append((tk, ct - 4020, g[-1], g))
    random.Random(3).shuffle(sp)
    for tk, lo, hi in mix if BUILD else []: done += minutes(tk, lo, hi)
    for tk, lo, hi, g in sp:
        if not BUILD and set(g) <= held: continue
        ok = minutes(tk, lo, hi); done += ok
        if ok and not BUILD: print("S&P hours", [dt.datetime.fromtimestamp(c, ET).strftime("%m-%d %H") for c in g], dt.datetime.now(ET).strftime("%H:%M"), len(rows), flush=True)
    rr = [r for r in rows.values() if r["m"] or r["h"]]
    with gzip.open(os.path.join(HERE, "data", "fresh.jsonl.gz"), "wt") as f:
        for r in sorted(rr, key=lambda r: (r["ct"], r["t"])): f.write(json.dumps(r, separators=(",", ":")) + "\n")
    print("done", len(rr), "of", len(jobs) + len(rest), "requests held:", done)


M_UP = {"greater", "greater_or_equal"}
if __name__ == "__main__": main()
