"""Attack 3: two claims from November, asked again on markets that closed AFTER they were written (Nov 18 - Dec 26 2026). Rules copied, nothing chosen.
half public (110 bets, +4.4%): buy the late favourite at 80 to 98.5c, spread up to 6c, quote at most 3 h old, a fixed number of hours before the close.
near certain (98 of 98): buy at 97 to 99c, 7 / 21 / 60 days before the close, spread up to 5c, earliest of the three per market. (Here the clock is the real close: kind to the claim.)
Price = the ask (NO = 1 - YES bid) of the last finished candle. $10 a bet, fee to $0.0001. Also written down: did anybody trade in that hour / day, and how old was the quote."""
import collections, datetime as dt, json, os, sys
import numpy as np
sys.path.insert(0, "/home/user/kshare"); import kx
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = "2026-11-18T12:00:00Z"
HP = {"KXYTVIEWSW": 12, "KXTRUTHSOCIAL": 5, "KXTRUTHSOCIALD": 1, "KXTSAW": 8, "KXAPPRANKFREE": 1}
NC = ["KXRT", "KXLLM1", "KXFEDDECISION", "KXFED", "KXINXY"]
ts = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def listing(s):
    out, cur = {}, None
    while True:
        q = dict(series_ticker=s, status="settled", limit=1000, min_close_ts=int(ts(T0)))
        if cur: q["cursor"] = cur
        r = kx.get("markets", **q) or {}
        for m in r.get("markets", []):
            if m.get("result") in ("yes", "no") and m["close_time"] >= T0 and float(m.get("volume_fp") or 0) > 0: out[m["ticker"]] = m
        cur = r.get("cursor")
        if not cur or not r.get("markets"): return list(out.values())


def candles(ms, back, iv, span):
    """{ticker: candles} for the `back` seconds before each close; markets that close within `span` seconds share a request"""
    ms, C = sorted(ms, key=lambda m: m["close_time"]), {}
    while ms:
        c0 = ts(ms[0]["close_time"]); part = [m for m in ms[:100] if ts(m["close_time"]) <= c0 + span]; ms = ms[len(part):]
        j = kx.get("markets/candlesticks", market_tickers=",".join(m["ticker"] for m in part), start_ts=int(c0 - back), end_ts=int(max(ts(m["close_time"]) for m in part)), period_interval=iv) or {}
        for x in j.get("markets", []): C[x["market_ticker"]] = x["candlesticks"]
    return C


def quote(cs, T, stale, spread):
    b = None
    for k in cs or []:
        try: q = (float(k["yes_bid"]["close_dollars"]), float(k["yes_ask"]["close_dollars"]))
        except (TypeError, KeyError): continue
        if k["end_period_ts"] <= T: b = (k["end_period_ts"], *q, float(k.get("volume_fp") or k.get("volume") or 0))
    return None if not b or T - b[0] > stale or not 0 < b[1] < b[2] < 1.0001 or b[2] - b[1] > spread + 1e-9 else b


def bet(m, side, p, T, b, s, h):
    n = int(10 / p); w = m["result"] == side; f = kx.fee(p, n)
    return dict(t=m["ticker"], e=m["event_ticker"], s=s, h=h, side=side, p=round(p, 4), win=w, pnl=round(n * (w - p) - f, 4), cost=round(n * p, 4), day=m["close_time"][:10], at=int(T), quote_age_h=round((T - b[0]) / 3600, 2), traded=b[3] > 0)


def st(B):
    if not B: return {"n": 0}
    e, lo, hi, z = kx.boot([b["pnl"] for b in B], [b["cost"] for b in B], [b["e"] for b in B]); n, k = len(B), sum(not b["win"] for b in B); ev = len({b["e"] for b in B})
    need = 1 - float(np.mean([b["p"] + kx.fee(b["p"]) for b in B]))
    return dict(n=n, events=ev, lost=k, price=round(float(np.mean([b["p"] for b in B])), 4), per1=round(e, 4), lo=round(lo, 4), hi=round(hi, 4), loss_rate=round(k / n, 4), breakeven_loss=round(need, 4),
                nobody_traded_that_hour=round(1 - float(np.mean([b["traded"] for b in B])), 3))


if __name__ == "__main__":
    NCO = sys.argv[1:] == ["nc"]; HP = {} if NCO else HP          # "nc" = only the second claim, own file
    out = {"about": __doc__, "half public": {}, "near certain": {}}; A, N = [], []
    for s, h in HP.items():
        ms = listing(s); C = candles(ms, (h + 4) * 3600, 60, 72 * 3600); B = []
        for m in ms:
            T = ts(m["close_time"]) - h * 3600; q = quote(C.get(m["ticker"]), T, 3 * 3600, .06)
            if q and T > ts(m["open_time"]): B += [bet(m, sd, p, T, q, s, f"{h}h") for sd, p in (("yes", q[2]), ("no", 1 - q[1])) if .8 <= p < .985]
        A += B; out["half public"][s] = {"markets": len(ms), **st(B)}; print(s, out["half public"][s], flush=True)
    out["half public"]["all five"] = st(A)
    for s in NC:
        ms = listing(s); C = candles(ms, 63 * 86400, 1440, 30 * 86400); B = []
        for m in ms:
            for d in (60, 21, 7):
                T = ts(m["close_time"]) - d * 86400
                if T < ts(m["open_time"]): continue
                q = quote(C.get(m["ticker"]), T, 36 * 3600, .05)
                hit = [(sd, p) for sd, p in (("yes", q[2]), ("no", 1 - q[1])) if .965 <= p <= .99501] if q else []
                if hit: B += [bet(m, *hit[0], T, q, s, f"{d}d")]; break
        N += B; out["near certain"][s] = {"markets": len(ms), **st(B)}; print(s, out["near certain"][s], flush=True)
    out["near certain"]["all"] = st(N); out["bets"] = A + N
    json.dump(out, open(f"{HERE}/fresh_check{'_nc' if NCO else ''}.json", "w"), indent=0); print(out["half public"]["all five"]); print(out["near certain"]["all"])
