"""F2 / F3 score (PREREG.md). Per contract: pnl = win - p - fee, cost = p; edge = sum pnl / sum cost; 95% range = cluster bootstrap.
Fee as the earlier teams scored it (0.07 p (1-p), unrounded) AND Kalshi's real rounding (per order, up to the cent) at $1 / $10 bets."""
import glob, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
DAYS = {"f2": 34.0, "f3": 35.0}


def rows(job):
    out = []
    for fn in sorted(glob.glob(os.path.join(HERE, "data", job, "snap_*.jsonl"))):
        out += [json.loads(l) for l in open(fn)]
    return out


def klass(s):
    if s.endswith("15M"):
        return "15min crypto"
    if s.startswith(("KXINX", "KXNASDAQ")):
        return "index"
    return "hourly crypto above/below"


def bets(job):
    out = []
    for r in rows(job):
        if job == "f2":
            q = next((r["q"][o] for o in ("10", "20", "30") if o in r["q"]), None)
            lo, hi, cl = 0.90, 0.995, klass(r["s"]) + "|" + str(r["ct"] // 60)
        else:
            q = r["q"].get("180")
            lo, hi, cl = 0.95, 0.99, str(r["ct"] // 86400)
        if not q:
            continue
        ask, bid = q[0], q[1]
        if ask - bid > 0.04 + 1e-9 or ask <= 0 or bid >= 1 or ask < bid:
            continue
        p = round(1 - bid, 4)
        if not (lo - 1e-9 <= p <= hi + 1e-9):
            continue
        win = 1 if r["res"] == "no" else 0
        out.append({"t": r["t"], "s": r["s"], "p": p, "win": win, "cl": cl, "ct": r["ct"]})
    return out


def fee_real(p, n):
    return math.ceil(0.07 * n * p * (1 - p) * 100 - 1e-9) / 100.0


def stats(bs, stake=None, seed=7):
    if not bs:
        return {"n": 0}
    if stake is None:
        pnl = [b["win"] - b["p"] - 0.07 * b["p"] * (1 - b["p"]) for b in bs]; cost = [b["p"] for b in bs]
    else:
        pnl, cost = [], []
        for b in bs:
            n = max(1, int(stake / b["p"]))
            f = fee_real(b["p"], n)
            pnl.append(n * b["win"] - n * b["p"] - f); cost.append(n * b["p"] + f)
    by = {}
    for b, x, c in zip(bs, pnl, cost):
        v = by.setdefault(b["cl"], [0.0, 0.0]); v[0] += x; v[1] += c
    keys = list(by); rs = random.Random(seed); boots = []
    for _ in range(4000):
        s = [by[keys[rs.randrange(len(keys))]] for _ in keys]
        boots.append(sum(a for a, _ in s) / sum(c for _, c in s))
    boots.sort()
    e = sum(pnl) / sum(cost)
    return {"n": len(bs), "clusters": len(keys), "won": sum(b["win"] for b in bs), "lost": len(bs) - sum(b["win"] for b in bs),
            "avg_price": round(sum(b["p"] for b in bs) / len(bs), 4), "edge_per_usd": round(e, 4),
            "ci95": [round(boots[100], 4), round(boots[3899], 4)], "net_usd": round(sum(pnl), 2)}


def main(job):
    bs = bets(job)
    days = DAYS[job]
    out = {"job": job, "teams_fee": stats(bs), "real_fee_1usd": stats(bs, 1.0), "real_fee_10usd": stats(bs, 10.0)}
    for k in ("real_fee_1usd", "real_fee_10usd"):
        if out[k].get("n"):
            out[k]["usd_month"] = round(out[k]["net_usd"] / days * 30.4, 2)
            out[k]["bets_month"] = round(out[k]["n"] / days * 30.4, 1)
    if job == "f2":
        for kl in ("15min crypto", "hourly crypto above/below", "index"):
            out["by_class_" + kl] = stats([b for b in bs if b["cl"].startswith(kl)])
    t = out["teams_fee"]
    passed = t.get("n", 0) >= (300 if job == "f2" else 100) and t["edge_per_usd"] > 0 and t["ci95"][0] > 0
    out["verdict"] = "PASS" if passed else ("WATCH" if t.get("n") and t["edge_per_usd"] > 0 else "FAIL")
    out["losses"] = [b for b in bs if not b["win"]][:30]
    json.dump(out, open(os.path.join(HERE, f"{job}_result.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "losses"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
