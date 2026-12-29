"""The plan in PREREG.md, nothing else. python exam.py FOLDER_WITH_QUOTES -> results.json"""
import datetime as D, json, math, os, random, sys
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
N, LOOKS = 6, (-9, -8, -7, -6)
MID = int(D.datetime(2026, 12, 5, tzinfo=ET).timestamp())
fee = lambda p: math.ceil(round(7 * N * p * (1 - p), 6)) / 100               # 0.07 x n x p x (1-p), up to the cent


def sides(q, k):
    """[(side, ask, middle, volume)] of one market at the end of minute k; an ask of $1 or a missing side is no offer"""
    x = q.get(str(k))
    if not x: return []
    b, a, v = x
    out = []
    if a is not None and 0 < a < 1: out.append(("yes", round(a, 4), ((b or 0) + a) / 2, v or 0))
    if b is not None and 0 < b < 1: out.append(("no", round(1 - b, 4), 1 - (b + (1 if a is None else a)) / 2, v or 0))
    return out


def pick(ms, lo, hi):
    """first look where a side asks lo..hi: the higher middle, then the higher volume"""
    for k in LOOKS:
        c = [(mid, v, m, s, a) for m in ms for s, a, mid, v in sides(m["q"], k) if lo - 1e-9 <= a <= hi + 1e-9]
        if c:
            _, _, m, s, a = max(c, key=lambda x: (x[0], x[1]))
            nxt = [y for y in sides(m["q"], k + 1) if y[0] == s]
            return m, s, a, k, nxt[0][1] if nxt else None
    return None


def bet(c, m, s, p): return {"c": c, "t": m["t"], "side": s, "p": p, "cost": N * p + fee(p), "pnl": N * (m["r"] == s) - N * p - fee(p), "won": m["r"] == s}


def summary(bs, seed=29):
    if not bs: return {"n": 0}
    days = {}
    for b in bs: days.setdefault(D.datetime.fromtimestamp(b["c"] - 60, ET).date(), []).append(b)
    pc = [(sum(b["pnl"] for b in v), sum(b["cost"] for b in v)) for v in days.values()]
    rnd, r = random.Random(seed), []
    for _ in range(10000):
        z = rnd.choices(pc, k=len(pc)); r.append(sum(x[0] for x in z) / sum(x[1] for x in z))
    r.sort()
    tot, st = sum(b["pnl"] for b in bs), sum(b["cost"] for b in bs)
    hv = [sum(b["pnl"] for b in bs if (b["c"] - 60 >= MID) == h) for h in (False, True)]
    eq = pk = dd = 0
    for b in sorted(bs, key=lambda b: b["c"]): eq += b["pnl"]; pk = max(pk, eq); dd = max(dd, pk - eq)
    return {"n": len(bs), "won": sum(b["won"] for b in bs), "win": round(sum(b["won"] for b in bs) / len(bs), 4), "need": round(st / N / len(bs), 4), "pnl": round(tot, 2), "staked": round(st, 2),
            "per_dollar": round(tot / st, 4), "lo95": round(r[250], 4), "hi95": round(r[9749], 4), "lo99": round(r[50], 4), "halves": [round(x, 2) for x in hv], "drop": round(dd, 2), "days": len(days)}


def both(rows, series_of, lo, hi):
    now, late, n = [], [], 0
    for c, ms in rows:
        if not any(m["q"] for m in ms): continue
        n += 1; x = pick(ms, lo, hi)
        if not x: continue
        m, s, p, k, p2 = x
        now.append(bet(c, m, s, p))
        if p2 is not None and p2 <= .99: late.append(bet(c, m, s, p2))
    return n, now, late


def main(d):
    H, Q = [json.loads(l) for l in open(d + "/hourly.jsonl")], [json.loads(l) for l in open(d + "/q15.jsonl")]
    H = list({(x["s"], x["c"]): x for x in H if x.get("n")}.values()); Q = list({x["c"]: x for x in Q}.values())
    got = (len([x for x in H if x["s"] == "KXBTCD"]), len([x for x in H if x["s"] == "KXETHD"]), len(Q)); want = (1152, 1152, 2304)        # hours, hours, quarters in the plan
    if any(g < .95 * w for g, w in zip(got, want)): raise SystemExit(f"NOT COMPLETE, no result: {got} of {want}")
    out = {"span": "2026-11-11 to 2026-12-28", "contracts": N}
    hr = lambda s: [(x["c"], x["m"]) for x in H if x["s"] == s]
    qr = [(x["c"], [m]) for x in Q for m in x["m"]]
    books = {"L": (hr("KXBTCD"), .97, .98), "LE": (hr("KXETHD"), .97, .98), "H": (hr("KXBTCD"), .90, .94), "F": (qr, .955, .972), "FX": ([r for r in qr if r[1][0]["co"] != "XRP"], .955, .972)}
    for k, (rows, lo, hi) in books.items():
        n, now, late = both(rows, None, lo, hi)
        out[k] = {"windows": n, "price": [lo, hi], **summary(now), "minute_later": summary(late)}
        print(k, json.dumps(out[k]))
    coin = {}
    for r in qr: coin.setdefault(r[1][0]["co"], []).append(r)
    out["F_by_coin"] = {}
    for co, rows in coin.items():
        s = summary(both(rows, None, .955, .972)[1]); out["F_by_coin"][co] = {k: s.get(k) for k in ("n", "won", "pnl", "per_dollar")}
    print(json.dumps(out["F_by_coin"]))
    L = out["L"]; ok = [L["n"] > 0 and L["lo95"] > 0, L["n"] > 0 and min(L["halves"]) > 0, out["LE"].get("pnl", 0) > 0, L["n"] > 0 and L["minute_later"].get("pnl", 0) > 0]
    out["L_checks"] = dict(zip(("range above 0", "both halves", "Ether too", "a minute later"), ok)); out["L_alive"] = all(ok)
    print(out["L_checks"], "ALIVE" if all(ok) else "FAILS")
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w"), indent=1)


if __name__ == "__main__": main(sys.argv[1])
