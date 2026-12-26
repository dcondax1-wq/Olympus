"""Part 3: the true order 2021-10 .. 2026-12 through every detector, P3 in real order at $100 a trade, per member, live fills against the test. -> replay.json"""
import json, os
import numpy as np
import core as C
from money import restart_line, PICK, LINE, M
SP = C.SP
D = json.load(open(os.path.join(C.HERE, "detect.json")))["detectors"]


def seq(member=None, name="ALL"):
    P, dates = C.pool(name, member)
    a = [(r, t, k) for k, d in enumerate(P) for r, t, *_ in d]
    return np.array([x[0] for x in a]), np.array([x[1] for x in a], float), np.array([x[2] for x in a]), dates


def onoff(r, S, dates, up, start=None):
    """the picked detector once through: alarm -> paper only -> restart -> ... (state changes count from the next trade)"""
    s, off, ev, keep = 0.0, False, [], []
    l1, l0 = np.log(M["w1"] / M["w0"]), np.log((1 - M["w1"]) / (1 - M["w0"]))
    for x, k in zip(r, S):
        if start and dates[k] < start:
            continue
        keep.append((dates[k], x, not off))
        L = l1 if x > SP.WIN else l0
        s = max(0.0, s + (L if off else -L))
        if s > (up if off else LINE):
            off, s = not off, 0.0
            ev.append((dates[k], "alarm" if off else "works again"))
    return ev, keep


def money(keep, a, z):
    x = [(r, on) for d, r, on in keep if a <= d <= z]
    al, on = np.array([r for r, _ in x]) * 100, np.array([r * o for r, o in x]) * 100
    dd = lambda v: float((np.maximum.accumulate(np.r_[0, np.cumsum(v)]) - np.r_[0, np.cumsum(v)]).max())
    return {"trades": len(x), "traded": int(sum(o for _, o in x)), "always_on": round(float(al.sum())), "dd_always": round(dd(al)), "with_alarm": round(float(on.sum())), "dd_alarm": round(dd(on))}


def pairs():
    """live ATLAS fills against the same signal in the test (s-size trade table: the backtest twin to 2026-12-22); copies on several accounts = one signal.
    Only averages leave this function."""
    X = C.xteam()
    t, _, _ = X.R.load(True)
    t = t[(t.bot == "atlas") & (t.day >= "2026-11-01")]
    tw = {(r.day, int(r.dir), int(r.entry_t)): (r.usd - C.SLIP) / r.su for r in t.itertuples()}
    d = json.load(open(os.path.join(C.ROOT, "tools", "web_public", "trading", "trades.json")))["trades"]
    lv = {}
    for x in d:
        if x["bot"] == "ATLAS" and x["src"] == "live" and x.get("r") is not None:
            lv.setdefault((x["day"], 1 if x["side"] == "LONG" else -1, int(x["t"])), []).append(float(x["r"]))
    g, used = [], set()
    for (day, side, tt), rs in lv.items():
        c = [k for k in tw if k[0] == day and k[1] == side and abs(k[2] - tt) <= 900]
        if c:
            used.add(c[0]); g.append(np.mean(rs) - tw[c[0]])
    g = np.sort(np.array(g))
    first = min(k[0] for k in lv)
    tot = [k for k in tw if k[0] >= first]
    core = g[1:]                                     # without the worst pair (one trade closed far from its plan)
    sd = float(core.std(ddof=1))
    return {"live_signals": len(lv), "pairs": len(g), "test_signals_same_weeks": len(tot), "missed_live": len([k for k in tot if k not in used]),
            "mean_gap_r": round(float(g.mean()), 2), "median_gap_r": round(float(np.median(g)), 2), "worst_gap_r": round(float(g[0]), 2),
            "mean_gap_without_worst": round(float(core.mean()), 2), "sd_without_worst": round(sd, 2),
            "sd_all": round(float(g.std(ddof=1)), 2), "pairs_to_see": {str(x): int(np.ceil(((1.64 + .84) * sd / x) ** 2)) for x in (.1, .25, .5)}}


def main():
    up = restart_line()
    r, t, S, dates = seq()
    out = {"restart_line": up, "first_ring": {}, "ring_2026": {}}
    for n in SP.NAMES:
        for key, st in (("first_ring", "2021-10-18"), ("ring_2026", "2026-01-01")):
            i = next(j for j in range(len(S)) if dates[S[j]] >= st)
            R, U, Z = r[None, i:], t[None, i:], S[None, i:]
            x = SP.stat(n, R, U, M); at = C.ring(x, Z, D[f"{n}|10"]["line"])[0]
            out[key][n] = {"day": None if at > 10 ** 5 else dates[at], "sessions": None if at > 10 ** 5 else int(at - Z[0][0]), "now": round(float(x[0, -1]), 2), "peak": round(float(x.max()), 2), "line": D[f"{n}|10"]["line"]}
    ev, keep = onoff(r, S, dates, up)
    out["events"] = ev
    out["real_order"] = {k: money(keep, *v) for k, v in {**{str(y): (f"{y}-01-01", f"{y}-12-31") for y in range(2022, 2027)}, "all": ("2021-01-01", "2026-12-31"), "OLD": C.POOLS["OLD"], "H1": C.POOLS["H1"], "H2": C.POOLS["H2"]}.items()}
    out["members"] = {}
    for m in ("S/R", "MACD", "EMA"):
        P = {k: C.pool(k, m)[0] for k in ("H1", "H2", "2026", "OLD")}
        f = lambda q: np.array([(a, b) for d in q for a, b, *_ in d], float)
        x, o = f(P["2026"]), f(P["OLD"])
        fit = SP.fit(x[:, 0], x[:, 1], o[:, 0], o[:, 1])
        go = lambda w, s: C.paths(w, 126, 3000, s, {"good": P["2026"], "old": P["OLD"]})
        row = {"n26": len(x), "r26": round(float(x[:, 0].mean()), 2), "win26": round(100 * fit["w1"], 1), "n_old": len(o), "r_old": round(float(o[:, 0].mean()), 2), "win_old": round(100 * fit["w0"], 1)}
        if fit["w1"] > fit["w0"]:
            a = go("GOOD", 1); ln = SP.line(SP.stat(PICK, a[0], a[1], fit), .10)
            b = go("DEAD", 2); at = C.ring(SP.stat(PICK, b[0], b[1], fit), b[2], ln)
            row.update(line=round(ln, 2), dead_in63=round(100 * float((at < 63).mean()), 1), dead_in126=round(100 * float((at < 126).mean()), 1))
        out["members"][m] = row
    out["pairs"] = pairs()
    json.dump(out, open(os.path.join(C.HERE, "replay.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
