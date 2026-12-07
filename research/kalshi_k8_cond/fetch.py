"""K8 conditions study (night-kalshi9 2026-12-07): extend the public tape to the newest settled windows and fetch the 15-minute
gold / silver market list (target + settle) for the regime features. Kalshi PUBLIC GET only (no key, <= 1 request/s, generic UA).
    python research/kalshi_k8_cond/fetch.py [--start 2026-11-16] [--end 2026-12-06]
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, sys, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from engine import kalshi_adapt as KA, kalshi_clock as KC  # noqa: E402
TAPE = os.path.join(HERE, "data", "tape.jsonl")
MK = os.path.join(HERE, "data", "mk_{}.jsonl")


def _http(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "python-research-client/1.0", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""


def markets(pub, series, start, end):
    """Every settled 15-minute market of the series closing in [start, end] -> data/mk_<series>.jsonl (ticker, close, fs, ev, res)."""
    lo = int(dt.datetime.combine(start, dt.time(0), dt.timezone.utc).timestamp())
    hi = int(dt.datetime.combine(end + dt.timedelta(days=1), dt.time(0), dt.timezone.utc).timestamp())
    out, cur = {}, None
    for path in ("/markets", "/historical/markets"):
        cur = None
        for _ in range(40):
            j = pub.get(path, {"series_ticker": series, "min_close_ts": lo, "max_close_ts": hi, "limit": 1000, "cursor": cur})
            if not j:
                break
            for m in j.get("markets") or []:
                if m.get("result") in ("yes", "no") and m.get("ticker") not in out:
                    out[m["ticker"]] = {"ticker": m["ticker"], "close_time": m.get("close_time"), "floor_strike": m.get("floor_strike"),
                                        "expiration_value": m.get("expiration_value"), "result": m.get("result")}
            cur = j.get("cursor")
            if not cur:
                break
    with open(MK.format(series), "w", encoding="utf-8") as fh:
        for r in sorted(out.values(), key=lambda r: r["close_time"] or ""):
            fh.write(json.dumps(r, separators=(",", ":")) + "\n")
    return len(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-11-16")
    ap.add_argument("--end", default=dt.date.today().isoformat())
    a = ap.parse_args(argv)
    s, e = dt.date.fromisoformat(a.start), dt.date.fromisoformat(a.end)
    cfg = KC.load_config()[0]
    pub = KA.Public(http=_http, gap=1.05)
    r = KA.fetch_tape(pub, TAPE, s, e, cfg)
    mk = {x: markets(pub, x, s - dt.timedelta(days=10), e) for x in ("KXGOLD15M", "KXSILVER15M")}
    print(json.dumps({**r, "markets": mk, "errors": pub.errors, "rows": len(KA.read_tape(TAPE))}))


if __name__ == "__main__":
    main()
