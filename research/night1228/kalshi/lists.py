"""python lists.py OUTDIR -> OUTDIR/mk_<series>.jsonl : every settled market of the non-crypto, non-currency 15-minute series (target, settle, result).
Kalshi PUBLIC GET only: no key, no order. Raw lists are not committed."""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "kalshi27-combos")); import kget
kget.GAP = 0.55
SERIES = "KXGOLD15M KXSILVER15M KXWTI15M KXBRENT15M KXNATGAS15M KXCOPPER15M KXPLATINUM15M KXPALLADIUM15M KXCOFFEE15M KXINX15M KXNDQ15M KXDJIA15M".split()


def pull(series, lo=1785470400, hi=1798520400):       # Jul 31 2026 .. Dec 29 05:00 UTC
    out = {}
    for path in ("/historical/markets", "/markets"):
        cur = None
        while True:
            q = {"series_ticker": series, "limit": 1000}
            if path == "/markets": q.update(min_close_ts=lo, max_close_ts=hi)
            if cur: q["cursor"] = cur
            j = kget.get(path, **q)
            if "markets" not in j: print(series, path, j); break
            for m in j["markets"]:
                if m.get("result") in ("yes", "no"):
                    out[m["ticker"]] = dict(t=m["ticker"], o=m.get("open_time"), c=m.get("close_time"), fs=m.get("floor_strike"), ev=m.get("expiration_value"), r=m["result"], v=m.get("volume_fp") or m.get("volume"), st=m.get("strike_type"))
            cur = j.get("cursor")
            if not cur or not j["markets"]: break
    return out


if __name__ == "__main__":
    o = sys.argv[1]; os.makedirs(o, exist_ok=True)
    for s in SERIES:
        p = f"{o}/mk_{s}.jsonl"
        if os.path.exists(p) and "--again" not in sys.argv: continue
        d = sorted(pull(s).values(), key=lambda x: x["c"] or "")
        with open(p, "w") as fh: fh.writelines(json.dumps(x, separators=(",", ":")) + "\n" for x in d)
        print(s, len(d), d[0]["c"] if d else "", d[-1]["c"] if d else "", len({x["c"][:10] for x in d}), "requests", kget.N, flush=True)
