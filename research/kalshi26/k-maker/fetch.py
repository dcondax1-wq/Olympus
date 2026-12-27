"""k-maker, step 1: public data for the simulator (all through the shared kx clock and cache). Writes only to ~/.cache/kmaker (raw data stays out of the repo).
    python research/kalshi26/k-maker/fetch.py pages|results|orders"""
import datetime as dt, hashlib, json, os, random, sys, urllib.parse
sys.path.insert(0, "/home/user/kshare")
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "k-cap"))        # the tracked copy, when the lab's shared folder is not here
import kx  # noqa: E402
OUT = os.path.expanduser("~/.cache/kmaker"); os.makedirs(OUT, exist_ok=True)
D0, DAYS = dt.datetime(2026, 11, 15, 5, tzinfo=dt.timezone.utc), 41      # New York days Nov 15 .. Dec 25
KEEP = ("ticker", "event_ticker", "status", "result", "close_time", "yes_bid_dollars", "yes_ask_dollars", "price_ranges", "price_level_structure", "settlement_ts", "volume_fp")
FETCH = False
ts = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()       # noqa: E731


def moments():
    r = random.Random(26)
    return [int(D0.timestamp()) + d * 86400 + r.randrange(86400) for d in range(DAYS) for _ in range(2)]


def page(t):
    """the public trades just before t, combos out; [] when the page was never fetched (only `pages` asks Kalshi)"""
    return [x for x in ((kx.get if FETCH else have)("markets/trades", min_ts=t - 3600, max_ts=t, limit=1000) or {}).get("trades", []) if not x["ticker"].startswith("KXMVE")]


def have(path, **q):
    f = os.path.join(kx.CACHE, hashlib.sha1((f"{kx.BASE}/{path}?" + urllib.parse.urlencode(q)).encode()).hexdigest() + ".json")
    return json.load(open(f)) if os.path.exists(f) else None


def day(t): return str((dt.datetime.fromtimestamp(t, dt.timezone.utc) - dt.timedelta(hours=5)).date())


def sample(t, n=60):
    """60 random markets of a page (part A)"""
    a = sorted({x["ticker"] for x in page(t)}); random.Random(t).shuffle(a); return a[:n]


def series():
    return {s["ticker"]: (s["category"], s["fee_type"], float(s["fee_multiplier"])) for s in kx.get("series")["series"]}


def picks(half=0):
    """5 markets a moment, one per category first, from what had traded just before it"""
    S, out = series(), []
    for i, t in enumerate(moments()):
        if i % 2 != half: continue
        r = random.Random(1000 + i); cat = {}
        for tk in sorted({x["ticker"] for x in page(t)}):
            cat.setdefault(S.get(tk.split("-")[0], ("?",))[0], []).append(tk)
        for v in cat.values(): r.shuffle(v)
        order = sorted(cat); r.shuffle(order); got = []
        while len(got) < 5 and any(cat.values()):
            for c in order:
                if cat[c] and len(got) < 5: got.append(cat[c].pop())
        out.append((t, got))
    return out


def tape(tk, t):
    """(trades after t, minutes covered)"""
    for mins in (60, 10):
        out, cur = [], None
        for _ in range(4):
            q = dict(ticker=tk, min_ts=t, max_ts=t + mins * 60, limit=1000)
            if cur: q["cursor"] = cur
            r = kx.get("markets/trades", **q) or {}; out += r.get("trades", []); cur = r.get("cursor")
            if not cur or not r.get("trades"): return sorted(out, key=lambda x: x["created_time"]), mins
    return None, 0


def main():
    global FETCH
    w = sys.argv[1]; FETCH = w == "pages"; half = int(sys.argv[2]) if len(sys.argv) > 2 else 0       # 0 = the first moment of each day, 1 = the second
    MO = moments()[half::2]
    if w == "pages":
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(3) as ex:                 # newest days first: the second half of the test needs them
            for t, n in zip(MO[::-1], ex.map(lambda t: len(page(t)), MO[::-1])): print(day(t), n, flush=True)
    if w == "results":
        tks = sorted({k for t in MO for k in sample(t)} | {k for _, g in picks(half) for k in g}); f = OUT + "/markets.json"
        M = json.load(open(f)) if os.path.exists(f) else {}
        first = [k for _, g in picks(half) for k in g]                      # the simulator's markets before part A's
        need = [x for x in dict.fromkeys(first + tks) if x not in M]
        for i in range(0, len(need), 100):
            for m in (kx.get("markets", tickers=",".join(need[i:i + 100]), limit=100) or {}).get("markets", []): M[m["ticker"]] = {k: m.get(k) for k in KEEP}
            json.dump(M, open(f, "w")); print(i, len(need), len(M), flush=True)
    if w == "orders":                                    # moments in random order: any stopping point is a random set of moments
        from concurrent.futures import ThreadPoolExecutor
        P = [p for p in picks(half) if p[1]]; random.Random(3).shuffle(P)
        if len(sys.argv) > 3: P = [p for p in P if day(p[0]) >= sys.argv[3]]       # only the later days

        def one(p):
            t, tks = p
            kx.get("markets/candlesticks", market_tickers=",".join(tks), start_ts=t - 3600, end_ts=t + 5700, period_interval=1)
            for tk in tks: tape(tk, t)
            print(day(t), flush=True)
        with ThreadPoolExecutor(3) as ex: list(ex.map(one, P))


if __name__ == "__main__":
    main()
