"""V7h: past hours, minute by minute. python hist_hourly.py out.jsonl COIN n_hours"""
import calendar
import json
import sys
import time
import urllib.request

import structlib as s
import kx

STEP = {"BTC": 100.0, "ETH": 5.0}


def spot(coin, lo, hi):
    u = f"https://api.exchange.coinbase.com/products/{coin}-USD/candles?granularity=3600&start={lo}&end={hi}"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research/1"}), timeout=20))
    return {x[0]: x[3] for x in r}                                              # hour start -> open


def num(x):
    return s.num((x or {}).get("close_dollars"))


def main(out, coin, hours):
    now = int(time.time())
    last = now // 3600 * 3600
    ends = [last - 3600 * i for i in range(hours)]
    px = spot(coin, ends[-1] - 7200, now)
    code = lambda t: time.strftime("%y%b%d%H", time.gmtime(t - 5 * 3600)).upper()
    q15 = [f"KX{coin}15M-{code(t)}00-00" for t in ends]
    k15 = {}
    for i in range(0, len(q15), 100):
        for m in (kx.get("markets", tickers=",".join(q15[i:i + 100]), limit=100) or {}).get("markets", []):
            k15[m["ticker"]] = s.num(m.get("floor_strike"))
    print(coin, "15-minute strikes", len(k15), flush=True)
    st = STEP[coin]
    for t, m15 in zip(ends, q15):
        if t - 3600 not in px:
            continue
        c0 = round(px[t - 3600] / st) * st
        board = {}
        for i in range(-24, 25):
            x = c0 + i * st
            board[f"KX{coin}D-{code(t)}-T{x - .01:.2f}"] = ((round(x - .01, 2), 1), "HI")
            mid = x + st / 2 if coin == "BTC" else x + 2
            board[f"KX{coin}-{code(t)}-B{mid:.0f}"] = ((x, 0), (round(x + st - .01, 2), 1))
        if k15.get(m15):
            board[m15] = ((k15[m15], 0), "HI")
        r = kx.get("markets/candlesticks", market_tickers=",".join(list(board)[:99] if m15 not in board else [m15] + [b for b in board if b != m15][:99]), start_ts=t - 3600, end_ts=t, period_interval=1) or {}
        q = {}
        for m in r.get("markets", []):
            tk = m.get("market_ticker") or m.get("ticker")
            for k in m.get("candlesticks", []):
                q.setdefault(k["end_period_ts"], {})[tk] = (num(k.get("yes_bid")), num(k.get("yes_ask")))
        rows, held = [], {}
        for ts in range(t - 3540, t + 1, 60):                                    # a contract without a new quote keeps its last one
            held.update(q.get(ts, {}))
            legs = [(k, *board[k], b if b and b > 0 else None, a if a and a < 1 else None, 1.0) for k, (b, a) in held.items() if k in board]
            if len(legs) < 10:
                continue
            x = s.cycles(legs, .01)
            rows.append({"ts": ts, "n": len(legs), "edge": round(x[0], 5) if x else 0, "legs": [(a, sd, held[a]) for a, sd in x[1]] if x else [], "with15m": m15 in held})
        with open(out, "a") as f:
            f.write(json.dumps({"coin": coin, "hour_end": t, "contracts": len(r.get("markets", [])), "quotes": sum(map(len, q.values())), "minutes": rows}) + "\n")
        g = [x for x in rows if x["edge"] > 1e-6]
        print(time.strftime("%T"), code(t), len(r.get("markets", [])), "minutes", len(rows), "with gap", len(g), "best", max([x["edge"] for x in g], default=0), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
