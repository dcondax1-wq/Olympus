"""The bench: strategy variants on the same bars and the same costs. A variant is a function(bars) -> trades [{"at", "side", "in", "out", "qty", "regime"}]; nothing here knows what is inside it, and nothing here can reach an account."""
import copy, statistics

def usd(x): return f"{'-' if round(x) < 0 else ''}${abs(x):,.0f}"


def play(variants, bars, point=2.0):
    """{name: function} on one set of bars -> {name: [{"at", "gross", "qty", "regime"}]}; every variant gets its own copy, so none can change what the next one sees"""
    out = {}
    for n, f in variants.items():
        T = f(copy.deepcopy(bars)); lo, hi = bars[0]["at"], bars[-1]["at"]
        if early := next((t for t in T if not lo <= t["at"] <= hi), None): raise ValueError(f"{n} has a trade outside of the bars: {early}")
        out[n] = [{"at": t["at"], "gross": (t["out"] - t["in"]) * (1 if t["side"] == "long" else -1) * t["qty"] * point, "qty": t["qty"], "regime": t.get("regime") or ""} for t in T]
    return out


def tally(T, cost, cut):
    """one variant after the same costs; the later part is the one that was not used to choose it"""
    T = sorted(T, key=lambda t: t["at"]); net = [t["gross"] - cost * t["qty"] for t in T]; top = eq = dd = 0
    for x in net: eq += x; top = max(top, eq); dd = max(dd, top - eq)
    win, lose = sum(x for x in net if x > 0), -sum(x for x in net if x < 0); r2 = lambda x: round(x, 2); part = lambda k: r2(sum(x for x, t in zip(net, T) if k(t)))
    return {"trades": len(T), "gross": r2(sum(t["gross"] for t in T)), "costs": r2(sum(cost * t["qty"] for t in T)), "net": r2(sum(net)), "down": r2(dd), "pf": r2(win / lose) if lose else None, "won": sum(x > 0 for x in net), "typical": r2(statistics.median(net)) if net else 0,
            "chosen": part(lambda t: t["at"] < cut), "later": part(lambda t: t["at"] >= cut), "regimes": {g: {"trades": sum(t["regime"] == g for t in T), "net": part(lambda t: t["regime"] == g)} for g in sorted({t["regime"] for t in T if t["regime"]})}}


def judge(runs, cost, base="baseline", split=.5, need=30):
    """-> {"rows": {name: tally}, "cut", "cost", "verdicts": {name: (True | False | None, why)}}: better after costs, on the later part too, without a much deeper fall. None = too few trades to say"""
    at = sorted(t["at"] for T in runs.values() for t in T); cut = at[0] + (at[-1] - at[0]) * split if at else 0; R = {n: tally(T, cost, cut) for n, T in runs.items()}; b = R[base]; V = {}
    for n, r in R.items():
        if n == base: continue
        why = [f"before costs it is {'better' if r['gross'] > b['gross'] else 'worse'}: {usd(r['gross'])} against {usd(b['gross'])}", f"after ${cost:.2f} a contract it is {'better' if r['net'] > b['net'] else 'worse'}: {usd(r['net'])} against {usd(b['net'])}, because it trades {r['trades']} times instead of {b['trades']}"]
        if r["net"] > b["net"] and r["later"] <= b["later"]: why.append(f"on the days it was not chosen on it is not better: {usd(r['later'])} against {usd(b['later'])}")
        if r["down"] > 1.25 * max(b["down"], 1): why.append(f"its deepest fall is {usd(r['down'])}, ours {usd(b['down'])}")
        ok = r["net"] > b["net"] and r["later"] > b["later"] and r["down"] <= 1.25 * max(b["down"], 1); few = min(r["trades"], b["trades"]) < need
        V[n] = (None if few and ok else ok, "; ".join(why) + (f"; fewer than {need} trades, so even a better number would prove nothing" if few else ""))
    return {"rows": R, "cut": cut, "cost": cost, "verdicts": V}
