"""The captain's own check kit: public GET only, own cache, own fee code, own bootstrap (it shares no code with the lanes it checks).
Prices are always the side's real ask or a real public trade at or after the decision, never the middle."""
import fcntl, hashlib, json, math, os, random, time, urllib.error, urllib.parse, urllib.request
import numpy as np
BASE = "https://api.elections.kalshi.com/trade-api/v2"
CACHE = os.environ.get("KCAP_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "kcap"))
GATE = os.path.join(CACHE, "gate")             # one clock for every helper on this machine: at most 2 requests a second together


def gate(gap=.52, hold=0.0):
    os.makedirs(CACHE, exist_ok=True)
    with open(GATE, "a+") as g:
        fcntl.flock(g, fcntl.LOCK_EX); g.seek(0); nxt = float(g.read() or 0)
        if hold:                               # Kalshi said wait: everybody waits
            nxt = max(nxt, time.time() + hold)
        else:
            time.sleep(min(60, max(0, nxt - time.time()))); nxt = time.time() + gap
        g.seek(0); g.truncate(); g.write(repr(nxt)); g.flush()


def get(path, fresh=False, **q):
    url = f"{BASE}/{path}" + ("?" + urllib.parse.urlencode(q) if q else "")
    f = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if not fresh and os.path.exists(f):
        return json.load(open(f))
    for k in range(12):
        gate()
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research/1", "Accept": "application/json"}), timeout=25))
            os.makedirs(CACHE, exist_ok=True); json.dump(r, open(f + str(os.getpid()), "w")); os.replace(f + str(os.getpid()), f); return r
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if e.code == 403: raise
            gate(hold=min(30, float(e.headers.get("x-ratelimit-reset") or 2 ** k) + .3 * k + random.random() / 2))      # as long as Kalshi says
        except (OSError, ValueError):
            time.sleep(min(30, 2 ** k))
    raise RuntimeError("no answer: " + path)


def fee(p, n=1, mult=1.0, rate=.07):
    """dollars, direct member, up to the next $0.0001"""
    return math.ceil(rate * mult * n * p * (1 - p) * 1e4 - 1e-9) / 1e4


def trades(ticker, t0, t1):
    out, cur = [], None
    while True:
        q = dict(ticker=ticker, min_ts=int(t0), max_ts=int(t1), limit=1000)
        if cur: q["cursor"] = cur
        r = get("markets/trades", **q) or {}
        out += r.get("trades", []); cur = r.get("cursor")
        if not cur or not r.get("trades"): return sorted(out, key=lambda x: x["created_time"])


def boot(pnl, cost, day, B=10000, seed=26):
    """pnl per $ of cost with whole days redrawn: (point, lo, hi, share of redraws at or under zero)"""
    pnl, cost, day = map(np.asarray, (pnl, cost, day)); u, ix = np.unique(day, return_inverse=True)
    a, c = np.bincount(ix, pnl), np.bincount(ix, cost); k = np.random.default_rng(seed).integers(0, len(u), (B, len(u)))
    e = a[k].sum(1) / c[k].sum(1)
    return float(a.sum() / c.sum()), *map(float, np.percentile(e, [2.5, 97.5])), float((e <= 0).mean())


def weekly(bank, edge, price, fill, per_week, stake=.02, slots=1.0):
    """expected $ a week: stake share of the bankroll in WHOLE contracts, never more than `fill` contracts a bet"""
    n = min(int(bank * stake / price), int(fill))
    return n * edge * per_week * slots, n


def client():
    """kalshilab's own client behind the same machine-wide clock"""
    import sys
    sys.path.insert(0, os.getcwd())
    from kalshilab import api
    def http(url, headers, timeout):
        gate(); r = api._http(url, headers, timeout)
        if r[0] == 429: gate(hold=min(30, float({k.lower(): v for k, v in r[1].items()}.get("x-ratelimit-reset") or 3) + .5))
        return r
    return api.Client(http=http)
