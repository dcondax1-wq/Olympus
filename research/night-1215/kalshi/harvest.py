"""F2 / F3 harvest (pre-registered in PREREG.md): settled markets + bid/ask candles from Kalshi's PUBLIC API (GET only, no key).
Uses the batch candle endpoint (up to 20 tickers a call) so a rate-limited connection still finishes in about an hour.
    python research/night-1215/kalshi/harvest.py f2|f3
Writes data/<job>/snap_<series>.jsonl (one row per settled market: ticker, series, close epoch, result, volume, quotes)."""
from __future__ import annotations
import calendar, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kpub  # noqa: E402

JOBS = {
    "f2": {"series": ["KXBTC15M", "KXETH15M", "KXSOL15M", "KXXRP15M", "KXDOGE15M", "KXBTCD", "KXETHD", "KXINXU", "KXNASDAQ100U"],
           "lo": "2026-11-11T00:00:00", "hi": "2026-12-15T00:00:00", "offs": [10, 20, 30], "period": 1, "back": 5, "span": 30 * 60,
           "cap": 6000, "pools": [["KXBTC15M", "KXETH15M", "KXSOL15M", "KXXRP15M", "KXDOGE15M"], ["KXBTCD"], ["KXETHD"], ["KXINXU"], ["KXNASDAQ100U"]]},
    "f3": {"series": ["KXAAAGASD"], "lo": "2026-11-10T00:00:00", "hi": "2026-12-15T00:00:00", "offs": [180], "period": 60, "back": 2,
           "span": 0},
}
MINVOL = 20.0


def ts(s):
    return calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S"))


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def markets(series, lo, hi):
    out, cur = {}, None
    for _ in range(200):
        d = kpub.get("/markets", {"series_ticker": series, "status": "settled", "min_close_ts": lo, "max_close_ts": hi, "limit": 1000,
                                  "cursor": cur})
        if not d:
            break
        for m in d.get("markets") or []:
            if m.get("result") in ("yes", "no") and (f(m.get("volume_fp")) or 0) >= MINVOL:
                out[m["ticker"]] = m
        cur = d.get("cursor")
        if not cur or not d.get("markets"):
            break
    return sorted(out.values(), key=lambda m: m["close_time"])


def quotes(cs, ct, offs, period, back):
    by = {k["end_period_ts"]: k for k in cs}
    q = {}
    for off in offs:
        target = ct - off * 60
        target -= target % (period * 60)
        for b in range(back + 1):
            k = by.get(target - b * period * 60)
            if not k:
                continue
            a, bd = f((k.get("yes_ask") or {}).get("close_dollars")), f((k.get("yes_bid") or {}).get("close_dollars"))
            if a is None or bd is None:
                continue
            q[str(off)] = [a, bd, f(k.get("volume_fp")) or 0.0, f(k.get("open_interest_fp")) or 0.0, b]
            break
    return q


def run(job):
    J = JOBS[job]
    out_dir = os.path.join(HERE, "data", job)
    os.makedirs(out_dir, exist_ok=True)
    lo, hi = ts(J["lo"]), ts(J["hi"])
    pools = J.get("pools") or [[s] for s in J["series"]]
    only = os.environ.get("POOLS")                          # e.g. POOLS=KXINXU,KXNASDAQ100U: a second process on other pools
    if only:
        pools = [p for p in pools if "+".join(p) in only.split(",")]
    for pool in pools:
        s = "+".join(pool)
        path = os.path.join(out_dir, f"snap_{s}.jsonl")
        if os.path.exists(path):
            print(s, "cached", flush=True)
            continue
        t0 = time.time()
        ms = sorted([m for x in pool for m in markets(x, lo, hi)], key=lambda m: m["close_time"])
        cap = J.get("cap")
        if cap and len(ms) > cap:                              # Team A's cap (6000 a series), sampled by whole event so batches stay full
            import random
            ev = sorted({m["event_ticker"] for m in ms})
            random.Random(7).shuffle(ev)
            keep, n = set(), 0
            per = {}
            for m in ms:
                per[m["event_ticker"]] = per.get(m["event_ticker"], 0) + 1
            for e in ev:
                if n >= cap:
                    break
                keep.add(e); n += per[e]
            ms = [m for m in ms if m["event_ticker"] in keep]
            print(f"  {s}: capped to {len(ms)} markets ({len(keep)} of {len(ev)} events)", flush=True)
        print(f"{s}: {len(ms)} markets listed in {time.time() - t0:.0f}s", flush=True)
        part = path + ".part"                                  # rows so far (resume: done tickers are skipped)
        done = set()
        if os.path.exists(part):
            for ln in open(part):
                try:
                    done.add(json.loads(ln)["t"])
                except (ValueError, KeyError):
                    pass
        tried = path + ".tried"                                # tickers asked for (answered, even with no quote)
        if os.path.exists(tried):
            done |= set(open(tried).read().split())
        ms = [m for m in ms if m["ticker"] not in done]
        print(f"  {s}: {len(done)} already done, {len(ms)} to go", flush=True)
        i, calls, fails = 0, 0, 0
        maxoff = max(J["offs"]) * 60 + (J["back"] + 1) * J["period"] * 60
        pf, tf = open(part, "a"), open(tried, "a")
        while i < len(ms):
            grp = [ms[i]]
            c0 = ts(ms[i]["close_time"])
            j = i + 1
            while j < len(ms) and len(grp) < 20 and ts(ms[j]["close_time"]) - c0 <= J["span"]:
                grp.append(ms[j]); j += 1
            cts = [ts(m["close_time"]) for m in grp]
            d = kpub.get("/markets/candlesticks", {"market_tickers": ",".join(m["ticker"] for m in grp),
                                                   "start_ts": min(cts) - maxoff, "end_ts": max(cts), "period_interval": J["period"]})
            calls += 1
            if d is None:                                      # refused after the retries: left for the next pass, not lost
                fails += 1
                i = j
                continue
            got = {x.get("market_ticker"): x.get("candlesticks") or [] for x in d.get("markets") or []}
            for m, ct in zip(grp, cts):
                q = quotes(got.get(m["ticker"]) or [], ct, J["offs"], J["period"], J["back"])
                if q:
                    pf.write(json.dumps({"t": m["ticker"], "s": m["ticker"].split("-")[0], "ct": ct, "res": m["result"],
                                         "vol": f(m.get("volume_fp")), "ev": m.get("event_ticker"), "q": q}, separators=(",", ":")) + "\n")
                tf.write(m["ticker"] + "\n")
            pf.flush(); tf.flush()
            if calls % 50 == 0:
                print(f"  {s}: {calls} calls ({fails} refused), {i}/{len(ms)} markets, {time.time() - t0:.0f}s", flush=True)
            i = j
        pf.close(); tf.close()
        if fails:
            print(f"  {s}: {fails} batches refused; run again to fill them (resume)", flush=True)
            continue
        rows = [json.loads(l) for l in open(part)]
        os.replace(part, path)
        print(f"{s}: rows {len(rows)}, calls {calls}, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    run(sys.argv[1])
