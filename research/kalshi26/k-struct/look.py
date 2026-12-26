"""Read the real books of candidate sets, every leg of a set within seconds, and size them. python look.py sets.json looks.jsonl [tag]
Run it again minutes later: the same sets, new books, one more line a set. That is how gap life is measured."""
import json
import sys
import time
import urllib.request

import structlib as s
import kx

SER = {}


def poly_book(token):
    time.sleep(.52)                                                   # at most 2 a second
    q = urllib.request.Request("https://clob.polymarket.com/book?token_id=" + token, headers={"User-Agent": "research/1", "Accept": "application/json"})
    for k in range(4):
        try:
            b = json.load(urllib.request.urlopen(q, timeout=20))
            return sorted((float(x["price"]), float(x["size"])) for x in b.get("asks") or []), time.time()
        except OSError as e:
            if getattr(e, "code", 0) == 404:
                return [], time.time()
            time.sleep(2 ** k)
    return [], time.time()


def mult(t):
    if not SER:
        SER.update({x["ticker"]: x for x in kx.get("series")["series"]})
    v = (SER.get(t.split("-")[0]) or {}).get("fee_multiplier")
    return 1.0 if v is None else float(v)


def look(sets):
    """sets are packed so that all Kalshi legs of one set sit in one request; Polymarket legs are read right after it"""
    out, i = [], 0
    while i < len(sets):
        pack, tick = [], []
        while i < len(sets):
            t = [x["ticker"] for x in sets[i]["legs"] if x.get("venue", "K") == "K"]
            new = [y for y in t if y not in tick]
            if pack and (len(tick) + len(new) > 100 or sum(x.get("venue") == "P" for z in pack for x in z["legs"]) > 8):
                break
            tick += new
            pack.append(sets[i])
            i += 1
        B, tk = {}, time.time()
        for j in range(0, len(tick), 100):
            r = kx.get("markets/orderbooks", fresh=True, tickers=",".join(tick[j:j + 100]))
            B |= {b["ticker"]: b for b in r["orderbooks"]}
        tk = time.time()
        for z in pack:
            legs, tp = [], tk
            for x in z["legs"]:
                if x.get("venue", "K") == "K":
                    legs.append(s.Leg(s.kalshi_asks(B.get(x["ticker"], {}), x["side"]), .07 * mult(x["ticker"])))
                else:
                    a, tp = poly_book(x["token"])
                    legs.append(s.Leg(a, x["rate"], 1e-5, 5))
            n, profit, cost, fees, one = s.size(legs, z["pay"])
            out.append({"id": z["id"], "utc": round(tk), "spread_s": round(tp - tk, 1), "n": n, "profit": round(profit, 4), "cost": round(cost, 4), "fees": round(fees, 4),
                        "edge1": None if one is None else round(one, 5), "tops": [x.asks[0] if x.asks else None for x in legs]})
    return out


if __name__ == "__main__":
    S = json.load(open(sys.argv[1]))
    tag = sys.argv[3] if len(sys.argv) > 3 else ""
    with open(sys.argv[2], "a") as f:
        for r in look(S):
            r["look"] = tag
            f.write(json.dumps(r) + "\n")
            print(r["id"], "n", r["n"], "profit", r["profit"], "cost", r["cost"], "1 set", r["edge1"], r["tops"][:4], flush=True)
