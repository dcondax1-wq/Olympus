"""k-maker, step 2: parts A and B of PREREG.md from the cached public data (no network when the cache is full).
    python research/kalshi26/k-maker/sim.py        -> results.json, bets.json"""
import collections, datetime as dt, hashlib, json, os, random, statistics as st, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../../.."), "/home/user/kshare"]
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "k-cap"))        # the tracked copy, when the lab's shared folder is not here
import kx  # noqa: E402
import fetch  # noqa: E402
from kalshilab.models import maker as mk  # noqa: E402
ts, NY = fetch.ts, dt.timezone(dt.timedelta(hours=-5))
GROUP = {"Sports": "sports", "Crypto": "crypto", "Financials": "markets", "Economics": "markets", "Commodities": "markets", "Companies": "markets",
         "Climate and Weather": "weather", "Entertainment": "talk", "Mentions": "talk", "Social": "talk"}
BANDS = ((0, .15, "under 15c"), (.15, .5, "15-50c"), (.5, .85, "50-85c"), (.85, 1.01, "over 85c"))
SPLIT = "2026-12-06"
band = lambda p: next(n for a, b, n in BANDS if a <= p < b)       # noqa: E731
F = lambda x: float(x) if x not in (None, "") else None           # noqa: E731
day = lambda t: str(dt.datetime.fromtimestamp(t, NY).date())      # noqa: E731


def cached(path, **q):
    """only what is already on disk (the fetcher may still be running)"""
    f = os.path.join(kx.CACHE, hashlib.sha1((f"{kx.BASE}/{path}?" + urllib.parse.urlencode(q)).encode()).hexdigest() + ".json")
    return json.load(open(f)) if os.path.exists(f) else None


def cached_tape(tk, t):
    for mins in (60, 10):
        out, cur = [], None
        for _ in range(4):
            q = dict(ticker=tk, min_ts=t, max_ts=t + mins * 60, limit=1000)
            if cur: q["cursor"] = cur
            r = cached("markets/trades", **q)
            if r is None: return None, 0
            out += r.get("trades", []); cur = r.get("cursor")
            if not cur or not r.get("trades"): return sorted(out, key=lambda x: x["created_time"]), mins
    return None, 0


def value(m, side):
    """(what one contract of this side is worth, settled?)"""
    if m.get("result") in ("yes", "no"): return float(m["result"] == side), True
    b, a = F(m.get("yes_bid_dollars")), F(m.get("yes_ask_dollars"))
    if b is None or a is None: return None, False
    return (b if side == "yes" else max(0, 1 - a)), False


def tick_at(m, p):
    for r in m.get("price_ranges") or []:
        if float(r["start"]) - 1e-9 <= p <= float(r["end"]) + 1e-9: return float(r["step"])
    return .01


def typical():
    """displayed size at the best bid of every open market that traded in the last day (tonight's full listing, 22:30-22:45 UTC): {group|band: [median, count, lower quarter, upper quarter]}"""
    out, f = HERE + "/typical_queue.json", fetch.OUT + "/listing.jsonl"
    if not os.path.exists(out) and os.path.exists(f):
        S, D = fetch.series(), collections.defaultdict(list)
        L = {}
        for x in open(f):
            try: m = json.loads(x)
            except ValueError: continue
            L[m["ticker"]] = m
        for k, m in L.items():
            if (F(m.get("volume_24h_fp")) or 0) <= 0: continue
            g = GROUP.get(S.get(k.split("-")[0], ("?",))[0], "politics+rest")
            for p, n in ((F(m.get("yes_bid_dollars")), F(m.get("yes_bid_size_fp"))), (1 - (F(m.get("yes_ask_dollars")) or 1), F(m.get("yes_ask_size_fp")))):
                if p and n and 0 < p < 1 and n >= 1:
                    for q in (f"{g}|{band(p)}", band(p), "all"): D[q].append(n)
        json.dump({k: [round(x) for x in (st.median(v), len(v), st.quantiles(v, n=4)[0], st.quantiles(v, n=4)[2])] for k, v in sorted(D.items())}, open(out, "w"), indent=0)
    return json.load(open(out))


def queue(T, g, p):
    k = f"{g}|{band(p)}"
    return T[k][0] if k in T and T[k][1] >= 5 else T.get(band(p), T["all"])[0]


def boot(x, d, B=10000, lo=2.5):
    """mean per contract with whole days redrawn: (mean, low, high)"""
    import numpy as np
    x = np.asarray(x, float); u, ix = np.unique(d, return_inverse=True)
    if len(u) < 3: return float(x.mean()), None, None
    a, n = np.bincount(ix, x), np.bincount(ix); k = np.random.default_rng(26).integers(0, len(u), (B, len(u)))
    e = a[k].sum(1) / n[k].sum(1)
    return float(x.mean()), float(np.percentile(e, lo)), float(np.percentile(e, 100 - lo))


def summ(rows, key="pnl", lo=2.5):
    if not rows: return {"n": 0}
    m, a, b = boot([r[key] for r in rows], [r["day"] for r in rows], lo=lo)
    c = lambda x: None if x is None else round(100 * x, 2)       # noqa: E731
    h = {k: [r[key] for r in rows if (r["day"] < SPLIT) == (k == "first")] for k in ("first", "second")}
    return {"n": len(rows), "days": len({r["day"] for r in rows}), "cents": c(m), "lo": c(a), "hi": c(b), "price": round(st.mean(r["price"] for r in rows), 3),
            "won": round(st.mean(r["worth"] for r in rows), 3), "first": [len(h["first"]), c(st.mean(h["first"])) if h["first"] else None], "second": [len(h["second"]), c(st.mean(h["second"])) if h["second"] else None]}


def part_a(M, S):
    rows, miss = [], 0
    for t in fetch.moments():
        pg = cached("markets/trades", min_ts=t - 3600, max_ts=t, limit=1000)
        if not pg: continue
        P = [x for x in pg["trades"] if not x["ticker"].startswith("KXMVE")]; keep = sorted({x["ticker"] for x in P}); random.Random(t).shuffle(keep); keep = set(keep[:60])
        for x in P:
            if x["ticker"] not in keep: continue
            m = M.get(x["ticker"])
            if not m: miss += 1; continue
            side = "no" if x["taker_side"] == "yes" else "yes"; p = float(x[side + "_price_dollars"]); w, done = value(m, side)
            if w is None or not 0 < p < 1: continue
            s = S.get(x["ticker"].split("-")[0], ("?", "", 1)); fee = 0.0175 * s[2] * p * (1 - p) if "maker" in s[1] else 0
            rows.append(dict(day=day(t), price=p, worth=w, done=done, pnl=w - p - fee, side=side, group=GROUP.get(s[0], "politics+rest"), band=band(p), n=float(x["count_fp"]), taker=.07 * s[2] * p * (1 - p)))
    out = {"trades": len(rows), "no_result_file": miss, "settled_share": round(st.mean(r["done"] for r in rows), 3) if rows else None, "all": summ(rows), "settled_only": summ([r for r in rows if r["done"]])}
    if rows:
        out["by_size"] = round(100 * sum(r["pnl"] * r["n"] for r in rows) / sum(r["n"] for r in rows), 2)
        for k in ("group", "band", "side"): out[k] = {v: summ([r for r in rows if r[k] == v]) for v in sorted({r[k] for r in rows})}
        out["resting_at_2c_or_less"] = summ([r for r in rows if r["price"] <= .02])
        out["cells"] = {f"{g}|{b}|{s}": summ(q) for g in sorted({r["group"] for r in rows}) for _, _, b in BANDS for s in ("yes", "no") if len(q := [r for r in rows if (r["group"], r["band"], r["side"]) == (g, b, s)]) >= 100}
    return out


def orders(M, S, T, size=10):
    """every virtual order of part B with its result under each queue setting"""
    out, used = [], 0
    for half in (0, 1):
        for t, tks in fetch.picks(half) if half == 0 or cached("markets/trades", min_ts=fetch.moments()[-1] - 3600, max_ts=fetch.moments()[-1], limit=1000) else []:
            c = cached("markets/candlesticks", market_tickers=",".join(tks), start_ts=t - 3600, end_ts=t + 5700, period_interval=1)
            if not c: continue
            C = {x["market_ticker"]: x["candlesticks"] for x in c["markets"]}
            for tk in tks:
                tape, mins = cached_tape(tk, t); m = M.get(tk)
                if not tape and not mins or not m: continue
                q = [(x["end_period_ts"], F(x["yes_bid"].get("close_dollars")), F(x["yes_ask"].get("close_dollars"))) for x in C.get(tk, [])]
                q = [x for x in q if x[1] is not None and x[2] is not None]; now = [x for x in q if x[0] <= t]
                if not now: continue
                bid, ask = now[-1][1:]; used += 1; close = ts(m["close_time"]) if m.get("close_time") else 9e12
                if close <= t or not 0 <= bid < ask <= 1: continue
                s = S.get(tk.split("-")[0], ("?", "", 1)); g = GROUP.get(s[0], "politics+rest")
                tr = [(ts(x["created_time"]), x) for x in tape if t < ts(x["created_time"]) < close]

                def quote(at):
                    b = [x for x in q if x[0] <= at]
                    return b[-1][1:] if b and b[-1][0] > at - 7200 else (None, None)
                for side, b0, a0 in (("yes", bid, ask), ("no", 1 - ask, 1 - bid)):
                    for place in ("join", "improve"):
                        p = round(b0 + (tick_at(m, b0) if place == "improve" else 0), 4)
                        if not 0 < p < 1 or p >= a0 - 1e-9: continue
                        w, done = value(m, side)
                        if w is None: continue
                        fee = mk.maker_fee(p, size, s[1], s[2]) / size; Q = queue(T, g, p)
                        o = dict(ticker=tk, day=day(t), t=t, side=side, place=place, price=p, band=band(p), group=g, worth=w, done=done, spread=round(a0 - b0, 4), fee=fee, mins=mins, queue=Q, pnl0=w - p - fee)
                        for name, ah in (("x1", Q), ("x0.25", Q / 4), ("x4", Q * 4), ("through", 9e12)) if place == "join" else (("x1", 0),):
                            r = mk.fill(tr, side, p, size, ah); n = sum(k for _, k in r["fills"])
                            o[name] = [r["fills"][0][0], round(n, 2)] if n > 0 else None
                        if o["x1"]:
                            f = o["x1"][0]
                            for k in (1, 5, 30):
                                b, a = quote(f + 60 * k)
                                if f + 60 * k >= close: o[f"m{k}"] = w - p
                                elif b is not None: o[f"m{k}"] = ((b + a) / 2 if side == "yes" else 1 - (b + a) / 2) - p
                            b, a = quote(f + 1800)
                            e = None if b is None else b if side == "yes" else 1 - a
                            o["exit30"] = o["pnl0"] if f + 1800 >= close else None if e is None else e - p - fee - .07 * s[2] * e * (1 - e)
                        out.append(o)
    return out, used


def part_b(O):
    J = [dict(o, pnl=o["pnl0"]) for o in O if o["place"] == "join"]; I = [dict(o, pnl=o["pnl0"]) for o in O if o["place"] == "improve"]
    fl = lambda R, k="x1": [r for r in R if r.get(k)]       # noqa: E731
    long_ = [r for r in J if r["side"] == "no" and r["price"] >= .8]
    res = {"orders": len(O), "markets": len({(o["ticker"], o["t"]) for o in O}), "settled": round(st.mean(o["done"] for o in O), 3)}
    for n, R in (("H1 join", J), ("H2 sell long shots", long_), ("H3 improve", I)):
        r = {"orders": len(R), "fill_odds": {k: round(len(fl(R, k)) / len(R), 3) for k in ("x0.25", "x1", "x4", "through") if R and k in R[0]}, "hold": {k: summ(fl(R, k)) for k in ("x1", "x0.25", "x4", "through") if R and k in R[0]},
             "placebo": summ(R), "exit30": summ([dict(x, pnl=x["exit30"]) for x in fl(R) if x.get("exit30") is not None]), "life5": summ([x for x in fl(R) if x["x1"][0] <= x["t"] + 300]),
             "after": {k: summ([dict(x, pnl=x[k]) for x in fl(R) if x.get(k) is not None]) for k in ("m1", "m5", "m30")}, "wait_min": round(st.median((x["x1"][0] - x["t"]) / 60 for x in fl(R)), 1) if fl(R) else None}
        res[n] = r
    cells = {}
    for pl, R in (("join", J), ("improve", I)):
        for g in ("sports", "crypto", "markets", "weather", "talk", "politics+rest"):
            for _, _, b in BANDS:
                for s in ("yes", "no"):
                    q = [r for r in fl(R) if (r["group"], r["band"], r["side"]) == (g, b, s)]
                    if q: cells[f"{pl}|{g}|{b}|{s}"] = summ(q, lo=2.5 / 96)
    res["cells"] = cells; res["cells_looked_at"] = 96 + 3 + 3 + 3 + 3
    res["carried"] = {k: v for k, v in cells.items() if v["first"][0] >= 20 and v["first"][1] > 0}
    return res


def rows(O):
    iso = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")       # noqa: E731
    r = [dict(ticker=o["ticker"], side=o["side"], placed=iso(o["t"]), filled=iso(o["x1"][0]), price=o["price"], count=o["x1"][1], queue_ahead=round(o["queue"]) if o["place"] == "join" else 0, place=o["place"],
              result=o["worth"] if o["done"] else None, mark=None if o["done"] else o["worth"], fee=round(o["fee"], 5), day=o["day"]) for o in sorted(O, key=lambda x: (x["place"] != "join", x["t"])) if o["x1"]]
    return r[:1500]


def main():
    M = json.load(open(fetch.OUT + "/markets.json")); S = fetch.series(); T = typical()
    O, used = orders(M, S, T); A = part_a(M, S); B = part_b(O)
    f = HERE + "/results.json"; R = json.load(open(f)) if os.path.exists(f) else {}
    R.update(A=A, B=B, made=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    json.dump(R, open(f, "w"), indent=1); b = rows(O); open(HERE + "/bets.json", "w").write("[\n" + ",\n".join(json.dumps(x) for x in b) + "\n]\n")
    print("A", {k: A[k] for k in ("trades", "settled_share", "all", "settled_only", "by_size")}); print(json.dumps({k: A[k] for k in ("group", "band", "side")}, indent=0))
    for k in ("H1 join", "H2 sell long shots", "H3 improve"): print(k, json.dumps(B[k]))
    print("markets", B["markets"], "carried", json.dumps(B["carried"], indent=0)); print("rows", len(b))


if __name__ == "__main__":
    main()
