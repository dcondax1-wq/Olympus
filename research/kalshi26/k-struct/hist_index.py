"""V7i: S&P 500 / Nasdaq-100 close, ranges against steps, last hour, minute by minute. python hist_index.py out.jsonl"""
import calendar
import json
import sys
import time

import structlib as s
import kx
from hist_hourly import num

DAYS = "26DEC23 26DEC22 26DEC21 26DEC18 26DEC17 26DEC16 26DEC15 26DEC14 26DEC11 26DEC10".split()


def main(out):
    for d in DAYS:
        for rng, stp in (("KXINX", "KXINXU"), ("KXNASDAQ100", "KXNASDAQ100U")):
            M = []
            for e in (rng, stp):
                r = kx.get("markets", event_ticker=f"{e}-{d}H1600", limit=1000) or {}
                M.append(r.get("markets", []))
            if not all(M):
                print(d, rng, "listing", len(M[0]), len(M[1]), flush=True)
                continue
            rules = [m[0].get("rules_primary", "")[:230] for m in M]
            t = calendar.timegm(time.strptime(M[0][0]["close_time"][:19], "%Y-%m-%dT%H:%M:%S"))
            val = s.num(M[0][0].get("expiration_value"))
            board = {}
            for m in M[0] + M[1]:
                c = s.cut(m) if hasattr(s, "cut") else None
                if c:
                    board[m["ticker"]] = c
            mid = lambda m: s.num(m.get("floor_strike")) or s.num(m.get("cap_strike")) or 0
            pick = [m["ticker"] for L in M for m in sorted(L, key=lambda m: abs(mid(m) - (val or 0)))[:49] if m["ticker"] in board]
            r = kx.get("markets/candlesticks", market_tickers=",".join(pick), start_ts=t - 3600, end_ts=t, period_interval=1) or {}
            q = {}
            for m in r.get("markets", []):
                for k in m.get("candlesticks", []):
                    q.setdefault(k["end_period_ts"], {})[m.get("market_ticker") or m.get("ticker")] = (num(k.get("yes_bid")), num(k.get("yes_ask")))
            rows, held = [], {}
            for ts in range(t - 3540, t + 1, 60):
                held.update(q.get(ts, {}))
                legs = [(k, *board[k], b if b and b > 0 else None, a if a and a < 1 else None, 1.0) for k, (b, a) in held.items() if k in board]
                x = s.cycles(legs, .01) if len(legs) > 4 else None
                rows.append({"ts": ts, "n": len(legs), "edge": round(x[0], 5) if x else 0, "legs": [(a, sd, held[a]) for a, sd in x[1]] if x else []})
            with open(out, "a") as f:
                f.write(json.dumps({"coin": rng, "hour_end": t, "contracts": len(pick), "quotes": sum(map(len, q.values())), "settled": val, "rules": rules, "minutes": rows}) + "\n")
            g = [x for x in rows if x["edge"] > 1e-6]
            print(time.strftime("%T"), d, rng, len(M[0]), len(M[1]), "used", len(pick), "quotes", sum(map(len, q.values())), "with gap", len(g), "best", max([x["edge"] for x in g], default=0), rules if d == DAYS[0] else "", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
