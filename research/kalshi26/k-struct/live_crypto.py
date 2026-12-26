"""V7 live: the hourly price ladder, the hourly ranges and (last 15 minutes) the 15-minute up/down market of one coin settle on the SAME 60-second
average, so their prices must fit together. One batch request reads every book of a pass, so all prices are from the same moment.
python live_crypto.py list.jsonl CODE out.jsonl until_epoch gap_s   (CODE like 26DEC2618)"""
import json
import sys
import time

import structlib as s
import kx

COINS = "BTC ETH SOL XRP".split()


def strikes(path, code):
    out = {c: {} for c in COINS}
    for line in open(path):
        m = json.loads(line)
        if not m["event_ticker"].endswith("-" + code):
            continue
        for c in COINS:
            if m["event_ticker"].split("-")[0] in ("KX" + c, "KX" + c + "D", "KX" + c + "E") or c == "SOL" and m["event_ticker"].startswith("KXSOL"):
                if s.cut(m):
                    out[c][m["ticker"]] = m
    return out


def mids(ms, books):
    """rough price: where the ladder crosses 50c"""
    best = None
    for t, m in ms.items():
        if m["strike_type"] == "greater" and t in books:
            b = books[t]
            a, n = s.kalshi_asks(b, "YES"), s.kalshi_asks(b, "NO")
            if a and n:
                p = (a[0][0] + 1 - n[0][0]) / 2
                if best is None or abs(p - .5) < abs(best[1] - .5):
                    best = (s.num(m["floor_strike"]), p)
    return best and best[0]


def main(path, code, out, until, gap):
    S = strikes(path, code)
    cen = {}
    for c, ms in S.items():                                                   # first centre from the list's quotes
        x = [(abs((s.quote(m)[0] or 0) / 2 + (s.quote(m)[1] or 1) / 2 - .5), s.num(m["floor_strike"])) for m in ms.values() if m["strike_type"] == "greater"]
        cen[c] = min(x)[1] if x else None
    up15 = {}
    while time.time() < until:
        t = []
        lt = time.gmtime(time.time() - 5 * 3600)
        for c, ms in S.items():
            near = sorted(ms.values(), key=lambda m: (abs((s.num(m.get("floor_strike")) or 1e12) - cen[c]), m["ticker"]))[:24]
            t += [m["ticker"] for m in near]
            if lt.tm_min >= 45 and code.endswith(f"{lt.tm_hour + 1:02d}"):
                tk = f"KX{c}15M-{code}00-00"
                if tk not in up15:
                    r = (kx.get("markets", fresh=True, tickers=",".join(f"KX{x}15M-{code}00-00" for x in COINS)) or {}).get("markets", [])
                    for m in r:
                        if s.num(m.get("floor_strike")):
                            up15[m["ticker"]] = m
                if tk in up15:
                    t.append(tk)
        r = kx.get("markets/orderbooks", fresh=True, tickers=",".join(t[:100]))
        now, B = time.time(), {b["ticker"]: b for b in r["orderbooks"]}
        for c, ms in S.items():
            M = {k: m for k, m in {**ms, **up15}.items() if k in B and (k in ms or k.startswith(f"KX{c}15M"))}
            legs, bid = [], 0
            for k, m in M.items():
                a, n = s.kalshi_asks(B[k], "YES"), s.kalshi_asks(B[k], "NO")
                legs.append((k, *s.cut(m), round(1 - n[0][0], 6) if n else None, a[0][0] if a else None, 1.0))
            cen[c] = mids(M, B) or cen[c]
            grid = s.bucket_grid(list(ms.values()))
            row = {"utc": round(now, 1), "coin": c, "contracts": len(legs), "with15m": any("15M" in x[0] for x in legs)}
            x = s.cycles(legs, grid)
            if x and x[0] > 1e-6:
                L = [s.Leg(s.kalshi_asks(B[a], sd), .07) for a, sd in x[1]]
                pay = round(x[0] + sum(y.asks[0][0] + s.fee1(y.asks[0][0]) for y in L))
                n, profit, cost, fees, one = s.size(L, pay)
                row |= {"edge": round(x[0], 5), "pay": pay, "legs": [(a, sd, y.asks[0]) for (a, sd), y in zip(x[1], L)], "n": n, "profit": round(profit, 4), "cost": round(cost, 3), "fees": round(fees, 4)}
                print(time.strftime("%T"), c, row["edge"], row["legs"], "n", n, "$", row["profit"], flush=True)
            with open(out, "a") as f:
                f.write(json.dumps(row) + "\n")
        time.sleep(gap)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]))
