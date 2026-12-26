#!/usr/bin/env python3
"""A: the last minute of undecided 15-minute markets: Coinbase second prices + the real Kalshi prints. -> data/last.jsonl (not committed: raw prints)
    python research/kalshi26/k-crypto/fetch_last.py MINUTES BTC|ETH 0|1"""
import sys, os, json, gzip, math, random, time
sys.path.insert(0, "/home/user/kshare"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kx, spot
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data", "last_%s.jsonl" % "".join(sys.argv[2:4]))
def window(sym, i):
    """one request a market. ETH: 46 to 3 s before the end. BTC prints about 50 trades a second, so by turns (fixed before): the slice for the 30 s rule, or for the 12 s rule"""
    return (-46, -3) if sym == "ETH" else ((-30, -21) if i // 2 % 2 == 0 else (-12, -3))


def markets(sym):
    f = os.path.join(HERE, "data", "list15_%s.json" % sym)
    if os.path.exists(f): return json.load(open(f))
    out, cur = [], None
    while True:
        q = dict(series_ticker="KX%s15M" % sym, status="settled", limit=1000)
        if cur: q["cursor"] = cur
        r = kx.get("markets", **q); ms = r["markets"]
        out += [[m["ticker"], int(spot.ts(m["close_time"])), m["floor_strike"], m["result"], m["expiration_value"], m["volume_fp"]] for m in ms if m["result"] in ("yes", "no") and m.get("floor_strike")]
        cur = r.get("cursor"); print(sym, len(out), ms and ms[-1]["close_time"], flush=True)
        if not cur or not ms or ms[-1]["close_time"] < "2026-11-18": break
    json.dump(out, open(f, "w")); return out


def pick():
    q = {}
    for sym in ("BTC", "ETH"):
        px = {r[0]: r[4] for r in json.load(gzip.open(os.path.join(HERE, "data", "spot1m_%s.json.gz" % sym)))}
        L, n = [], 0
        for t, c, k, res, ev, vol in markets(sym):
            if c < 1794960000: continue                         # Nov 18 00:00 UTC
            p = [px.get(c - 120 - 60 * i) for i in range(61)]   # candle that starts at c-120 ends at c-60: known at the decision
            if None in p: continue
            n += 1; sg = math.sqrt(sum(math.log(p[i] / p[i + 1]) ** 2 for i in range(60)) / 60)
            if abs(math.log(p[0] / k)) < 2 * sg: L.append(dict(t=t, sym=sym, c=c, k=float(k), res=res, ev=float(ev), vol=float(vol), sg=sg, s60=p[0]))
        random.Random(26).shuffle(L); L.sort(key=lambda m: abs(math.log(m['s60'] / m['k'])) >= .7 * m['sg']); q[sym] = L; print(sym, "undecided at 60 s:", len(L), "of", n, flush=True)
    return [x for p in zip(q["BTC"], q["ETH"]) for x in p]


def secs(sym, t0, t1):
    """last trade price at each whole second t0..t1"""
    tr = spot.trades(sym, t0 - 20, t1 + 1); out, i, p = [], 0, None
    for s in range(t0, t1 + 1):
        while i < len(tr) and tr[i][1] <= s: p = tr[i][2]; i += 1
        out.append(p)
    return out


def main(stop):
    done = {json.loads(l)["t"] for l in open(OUT)} if os.path.exists(OUT) else set(); L = pick()
    import glob
    done |= {json.loads(l)['t'] for f in glob.glob(os.path.join(HERE, 'data', 'last_*.jsonl')) for l in open(f)}
    for i, m in enumerate(L):
        if m["sym"] != sys.argv[2] or i // 2 // 2 % 2 != int(sys.argv[3]): continue
        if time.time() > stop: break
        if m["t"] in done: continue
        c = m["c"]; w0, w1 = window(m["sym"], i); m["to"] = w1
        try:
            m["cb"] = secs(m["sym"], c - 62, c); m["prev"] = secs(m["sym"], c - 962, c - 900)
        except Exception as e:
            print("skip", m["t"], e, flush=True); continue
        P, cur, pages, full = [], None, 0, False
        while pages < 1:
            q = dict(ticker=m["t"], min_ts=c + w0, max_ts=c + w1, limit=1000)
            if cur: q["cursor"] = cur
            r = kx.get("markets/trades", **q) or {}; pages += 1; tt = r.get("trades", [])
            P += [[round(spot.ts(x["created_time"]) - c, 3), 1 if x["taker_side"] == "yes" else 0, float(x["yes_price_dollars"]), float(x["count_fp"])] for x in tt]
            cur = r.get("cursor")
            if not cur or len(tt) < 1000: full = True; break
        m["P"] = sorted(P); m["from"] = w0 if full else (m["P"][0][0] if P else 0)
        with open(OUT, "a") as fh: fh.write(json.dumps(m, separators=(",", ":")) + "\n")
        print(time.strftime("%H:%M:%S"), m["t"], len(P), m["from"], flush=True)


if __name__ == "__main__": main(time.time() + 60 * float(sys.argv[1]))
