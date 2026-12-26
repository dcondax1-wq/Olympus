"""s-highin: is the day's high or low already in? PREREG.md (62b9a10f). Research only.
    python -X utf8 research/wave26/s-highin/highin.py facts | exits | habit | table"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "research", "wave26", "s-exit"))
sys.dont_write_bytecode = True

NB = 264                                                     # 5m bars 18:00 .. 15:55
SCOPES = {"REG": 186, "FULL": 0}                             # first bar: 09:30 / 18:00
JUDGE = [("2025", "2025-01-01", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-31")]


def clock(b):
    """time at which bar b CLOSES (the moment a fact is known)"""
    m = (1080 + (b + 1) * 5) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def load(sym):
    d = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_5m.csv"))
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    d["b"] = ((et.dt.hour * 60 + et.dt.minute - 1080) % 1440) // 5
    d["day"] = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
    d["i"] = np.arange(len(d))
    d = d[d.b < NB]
    n = d.groupby("day").b.agg(["size", "max", lambda x: (x >= 186).sum()])
    good = n[(n["size"] >= 240) & (n["max"] == NB - 1) & (n.iloc[:, 2] >= 76)].index
    d = d[d.day.isin(good)]
    day = {x: j for j, x in enumerate(good)}
    j = d.day.map(day).to_numpy()
    A = {k: np.full((len(good), NB), np.nan) for k in ("open", "high", "low", "close")}
    for k in A:
        A[k][j, d.b] = d[k]
    ix = np.full((len(good), NB), -1)
    ix[j, d.b] = d.i
    c = pd.DataFrame(A["close"]).ffill(axis=1).to_numpy()
    first = np.array([r[~np.isnan(r)][0] for r in A["open"]])[:, None]
    prev = np.c_[first, c[:, :-1]]
    prev = np.where(np.isnan(prev), first, prev)
    for k in A:
        A[k] = np.where(np.isnan(A[k]), prev, A[k])
    return {"days": np.array(good), "O": A["open"], "H": A["high"], "L": A["low"], "C": A["close"], "ix": ix}


def past(x, n=20):
    """mean of the n days before (a day never sees itself)"""
    return pd.DataFrame(x).rolling(n, min_periods=n).mean().shift(1).to_numpy()


def facts(D, scope):
    s = SCOPES[scope]
    O, H, L, C = (D[k][:, s:] for k in "OHLC")
    hi, lo = np.maximum.accumulate(H, 1), np.minimum.accumulate(L, 1)
    fh = np.c_[np.maximum.accumulate(H[:, ::-1], 1)[:, ::-1][:, 1:], np.full(len(H), -np.inf)]
    fl = np.c_[np.minimum.accumulate(L[:, ::-1], 1)[:, ::-1][:, 1:], np.full(len(H), np.inf)]
    more = (np.maximum(fh - C, 0) + np.maximum(C - fl, 0)) / 2
    more[:, -1] = 0
    norm = past(more)
    rng = hi - lo
    with np.errstate(divide="ignore", invalid="ignore"):
        pace = rng / past(rng)
        lean = np.where(rng > 0, (C - O[:, :1]) / rng, 0)
        room = np.stack([(hi - C) / norm, (C - lo) / norm])
    return {"in": np.stack([fh <= hi, fl >= lo]), "room": room, "pace": pace, "lean": np.stack([lean, -lean]), "hi": hi, "lo": lo, "days": D["days"], "s": s}


def coin(D, scope, rng):
    """the same bars, each move flipped up or down at random"""
    s = SCOPES[scope]
    O, H, L, C = (D[k][:, s:] for k in "OHLC")
    p = np.c_[O[:, 0], C[:, :-1]]
    up = rng.random(C.shape) < .5
    dc = np.where(up, C - p, p - C)
    c = np.cumsum(dc, 1)
    q = np.c_[np.zeros(len(c)), c[:, :-1]]
    h, l = q + np.where(up, H - p, p - L), q + np.where(up, L - p, p - H)
    hi, lo = np.maximum.accumulate(h, 1), np.minimum.accumulate(l, 1)
    fh = np.c_[np.maximum.accumulate(h[:, ::-1], 1)[:, ::-1][:, 1:], np.full(len(h), -np.inf)]
    fl = np.c_[np.minimum.accumulate(l[:, ::-1], 1)[:, ::-1][:, 1:], np.full(len(h), np.inf)]
    return np.stack([fh <= hi, fl >= lo]), np.stack([hi - c, c - lo])


# ------------------------------------------------------------------------------------------------ models
FE = {"M1": 4, "M2": 6, "M3": 8}


def design(F, m, a, z):
    """rows (side, day, slot a..z) -> feature cube"""
    r, p = np.clip(F["room"][:, :, a:z], 0, 8), np.clip(F["pace"][:, a:z], .1, 6)
    p = np.stack([p, p])
    n = z - a
    sl = np.broadcast_to((np.arange(n) - n / 2) / 12, r.shape)
    lr = np.log(r + .05)
    X = [np.ones_like(r), sl, lr, r]
    if FE[m] > 4:
        X += [np.log(p), np.log(p) * lr]
    if FE[m] > 6:
        X += [F["lean"][:, :, a:z], np.abs(F["lean"][:, :, a:z])]
    return np.stack(X, -1)


def newton(X, y, ridge=1.0):
    w = np.zeros(X.shape[1])
    for _ in range(30):
        q = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (y - q) - ridge * w * np.r_[0, np.ones(len(w) - 1)]
        Hs = (X * (q * (1 - q) + 1e-9)[:, None]).T @ X + ridge * np.eye(len(w))
        st = np.linalg.solve(Hs, g)
        w += st
        if abs(st).max() < 1e-6:
            break
    return w


def blocks(F):
    n = F["room"].shape[2] - 1                               # the last close has nothing left to come
    st = 6 if F["s"] else 12
    return [(a, min(a + st, n)) for a in range(0, n, st)]


def fit(F, m, days):
    ok = np.isfinite(F["room"][:, :, :-1]).all((0, 2)) & np.isfinite(F["pace"][:, :-1]).all(1) & days
    assert ok.sum() > 100, "no days to learn from"
    return [newton(design(F, m, a, z)[:, ok].reshape(-1, FE[m]), F["in"][:, ok, a:z].reshape(-1).astype(float)) for a, z in blocks(F)]


def predict(F, m, W):
    P = np.full(F["room"].shape, np.nan)
    for (a, z), w in zip(blocks(F), W):
        P[:, :, a:z] = 1 / (1 + np.exp(-np.clip(design(F, m, a, z) @ w, -30, 30)))
    return P


# ------------------------------------------------------------------------------------------------ the facts
ROOMS = [(0, .1), (.1, .25), (.25, .5), (.5, .75), (.75, 1), (1, 1.5), (1.5, 2), (2, 99)]


def run_facts():
    D, out = load("NQ"), {}
    E = load("ES")
    rg = np.random.default_rng(7)
    for sc in SCOPES:
        F, FE_ = facts(D, sc), facts(E, sc)
        y, d, s = F["in"], F["days"], F["s"]
        n = y.shape[2] - 1
        co = [coin(D, sc, rg)[0] for _ in range(20)]
        slots = [b for b in range(n) if clock(b + s)[3:] in ("00", "30")]
        cl = {}
        for b in slots:
            cb = np.stack([c[:, :, b] for c in co])
            row = {"high": y[0, :, b].mean(), "low": y[1, :, b].mean(), "one_or_both": y[:, :, b].any(0).mean(), "both": y[:, :, b].all(0).mean(),
                   "coin_side": cb.mean(), "coin_one_or_both": cb.any(1).mean(), "coin_both": cb.all(1).mean(),
                   "es_side": FE_["in"][:, :, b].mean(), "es_one_or_both": FE_["in"][:, :, b].any(0).mean()}
            for nm, a, z in [("2021-24", "2021-10-01", "2024-12-31")] + JUDGE:
                row["one " + nm] = y[:, (d >= a) & (d <= z), b].any(0).mean()
            cl[clock(b + s)] = {k: round(float(v), 3) for k, v in row.items()}
        # models
        tr = d <= "2024-12-31"
        P = {"M0": np.broadcast_to(y[:, tr].mean((0, 1)), y.shape)}
        for m in FE:
            P[m] = predict(F, m, fit(F, m, tr))
        fin = np.isfinite(P["M3"][:, :, :n]).all((0, 2))
        br, rb = {}, np.random.default_rng(11)
        for nm, a, z in JUDGE:
            k = np.flatnonzero((d >= a) & (d <= z) & fin)
            e = {m: ((P[m][:, k, :n] - y[:, k, :n]) ** 2).mean((0, 2)) for m in P}
            ix = rb.integers(len(k), size=(1000, len(k)))
            br[nm] = {"days": len(k), **{m: round(float(x.mean()), 4) for m, x in e.items()}}
            for x, w in (("M1", "M0"), ("M2", "M1"), ("M3", "M2")):
                q = (e[x] - e[w])[ix].mean(1)
                br[nm][f"{x}-{w}"] = [round(float(v), 4) for v in (np.percentile(q, 5), (e[x] - e[w]).mean(), np.percentile(q, 95))]
        k = (d >= "2025-01-01") & fin
        q, t = P["M2"][:, k, :n].ravel(), y[:, k, :n].ravel()
        cal = [{"said": round(float(q[w].mean()), 3), "was": round(float(t[w].mean()), 3), "n": int(w.sum())} for a in np.arange(0, 1, .1) if (w := (q >= a) & (q < a + .1)).sum() > 100]
        # chart table: clock x room, plain counts
        tab = {}
        for b in slots:
            sm = slice(max(0, b - 2), min(n, b + 3))
            cells = []
            for a, z in ROOMS:
                w = (F["room"][:, :, sm] >= a) & (F["room"][:, :, sm] < z)
                nd = int(w.any((0, 2)).sum())
                cells.append(None if w.sum() < 200 or nd < 40 else {"p": round(float(y[:, :, sm][w].mean()), 3), "days": nd})
            tab[clock(b + s)] = {"base": round(float(y[:, :, sm].mean()), 3), "cells": cells}
        out[sc] = {"days": int(len(d)), "first": d[0], "last": d[-1], "es_days": int(len(FE_["days"])), "clock": cl, "brier": br, "calibration_M2_2025_on": cal, "rooms": ROOMS, "table": tab}
    json.dump(out, open(os.path.join(HERE, "facts.json"), "w"), indent=1)
    for sc, o in out.items():
        print(sc, o["days"], o["first"], o["last"], "ES", o["es_days"])
        for t, r in o["clock"].items():
            if sc == "REG" or t[3:] == "00":
                print("  ", t, r)
        print(json.dumps(o["brier"], indent=None))
        print(o["calibration_M2_2025_on"])
        for t, r in o["table"].items():
            if sc == "REG":
                print("  ", t, r["base"], [c and c["p"] for c in r["cells"]])


def run_habit(copies=50):
    """real day against coin-flip days at the same clock and ROOM"""
    D = load("NQ")
    F, d, rg = facts(D, "REG"), D["days"], np.random.default_rng(21)
    norm = (F["hi"] - D["C"][:, 186:]) / F["room"][0]
    norm = np.where(np.isfinite(norm), norm, (D["C"][:, 186:] - F["lo"]) / F["room"][1])
    slots = [b for b in range(77) if clock(b + 186)[3:] in ("00", "30")]
    cs, cn = np.zeros((len(slots), len(ROOMS))), np.zeros((len(slots), len(ROOMS)))
    for _ in range(copies):
        y, dist = coin(D, "REG", rg)
        for i, b in enumerate(slots):
            r = dist[:, :, b] / norm[:, b]
            for j, (a, z) in enumerate(ROOMS):
                w = (r >= a) & (r < z)
                cs[i, j] += y[:, :, b][w].sum()
                cn[i, j] += w.sum()
    coinp = cs / np.maximum(cn, 1)
    out = {}
    for i, b in enumerate(slots):
        row = []
        for j, (a, z) in enumerate(ROOMS):
            w = (F["room"][:, :, b] >= a) & (F["room"][:, :, b] < z)
            if w.sum() < 100 or cn[i, j] < 2000:
                row.append(None)
                continue
            p, n = F["in"][:, :, b][w].mean(), int(w.sum())
            se = np.sqrt(coinp[i, j] * (1 - coinp[i, j]) / n)
            per = [w & ((d >= x) & (d <= y))[None] for x, y in (("2021", "2024-12-31"), ("2025", "2025-12-31"), ("2026", "2026-12-31"))]
            df = [round(float(F["in"][:, :, b][q].mean() - coinp[i, j]), 3) if q.sum() else 0.0 for q in per]
            zz = float((p - coinp[i, j]) / se)
            row.append({"real": round(float(p), 3), "coin": round(float(coinp[i, j]), 3), "n": n, "z": round(zz, 1), "by_period": df,
                        "habit": bool(abs(zz) > 3.4 and (all(x > 0 for x in df) or all(x < 0 for x in df)))})
        out[clock(b + 186)] = row
    c = [x for r in out.values() for x in r if x]
    z = np.array([x["z"] for x in c])
    res = {"cells": len(c), "habits": sum(x["habit"] for x in c), "mean_abs_gap": round(float(np.mean([abs(x["real"] - x["coin"]) for x in c])), 3),
           "z_sd": round(float(z.std()), 2), "biggest_z": float(z[np.argmax(abs(z))]), "table": out}
    json.dump(res, open(os.path.join(HERE, "habit.json"), "w"), indent=1)
    print({k: v for k, v in res.items() if k != "table"})
    for t, r in out.items():
        print(t, [x and (x["real"], x["coin"], x["z"]) for x in r])


def run_table():
    """the small derived file for the chart: tools/web_public/nq/highin.json"""
    D = load("NQ")
    f = json.load(open(os.path.join(HERE, "facts.json")))["REG"]
    H, L, C = (D[k][-20:, 186:] for k in "HLC")
    fh = np.maximum.accumulate(H[:, ::-1], 1)[:, ::-1]
    fl = np.minimum.accumulate(L[:, ::-1], 1)[:, ::-1]
    more = ((np.maximum(fh[:, 1:] - C[:, :-1], 0) + np.maximum(C[:, :-1] - fl[:, 1:], 0)) / 2).mean(0)
    lab = ["0-0.1", "0.1-0.25", "0.25-0.5", "0.5-0.75", "0.75-1", "1-1.5", "1.5-2", "2+"]
    res = {"what": "How often the regular session's high (or low) so far was still the high (or low) at 16:00", "kind": "recorded, NQ 5-minute bars",
           "from": f["first"], "to": f["last"], "days": f["days"], "times": "New York, at the close of the 5-minute bar",
           "how": "room = (high so far - price) / normal further move; the same for the low with (price - low so far)",
           "honest": "This is mostly arithmetic: random prices with the same rhythm give nearly the same odds. No trade rule built on it beat ATLAS.",
           "room": lab, "clock": {t: {"high_in": r["high"], "low_in": r["low"], "one_or_both": r["one_or_both"], "both": r["both"], "random": r["coin_side"],
                                      "normal_further_pts": round(float(more[[clock(b + 186) for b in range(77)].index(t)]), 1),
                                      "odds": [c and c["p"] for c in f["table"][t]["cells"]], "days": [c and c["days"] for c in f["table"][t]["cells"]]}
                                  for t, r in f["clock"].items()}}
    p = os.path.join(ROOT, "tools", "web_public", "nq", "highin.json")
    json.dump(res, open(p, "w"), indent=1)
    print(os.path.getsize(p), "bytes", {t: (x["normal_further_pts"], x["odds"][5]) for t, x in res["clock"].items()})


# ------------------------------------------------------------------------------------------------ the exits
def attach(M, sym, W=None):
    """M.pin / M.ext per 5m index and direction, from quarterly refits on earlier days only. ES uses the NQ fits."""
    F = facts(D := load(sym), "FULL")
    d = F["days"]
    P = np.zeros(F["in"].shape)
    fits = {}
    for q in pd.period_range("2022Q3", "2026Q4", freq="Q"):
        a, z = str(q.start_time.date()), str(q.end_time.date())
        fits[a] = w = fit(F, "M2", d < a) if W is None else W[a]
        k = (d >= a) & (d <= z)
        P[:, k] = np.nan_to_num(predict(F, "M2", w)[:, k])
    n = len(M.t)
    M.pin, M.ext = {1: [0.0] * n, -1: [0.0] * n}, {1: [0.0] * n, -1: [0.0] * n}
    for (j, b), i in np.ndenumerate(D["ix"]):
        if i >= 0:
            M.pin[1][i], M.pin[-1][i] = P[0, j, b], P[1, j, b]
            M.ext[1][i], M.ext[-1][i] = F["hi"][j, b], -F["lo"][j, b]
    return fits


def run_exits():
    import exits as X
    V = {"TODAY": {}} | {f"{n}{int(p * 100)}": {"pin": p, "how": h} for n, h in (("X", "out"), ("W", "won"), ("G", "goal")) for p in (.8, .9, .95)}
    X.V.clear()
    X.V.update(V)
    M, ME = X._w(), X.Mkt("ES")
    fits = attach(M, "NQ")
    attach(ME, "ES", fits)
    ent, es = X.N.load_entries("NQ_1.0"), X.N.load_entries("ES_1.0")
    B = {v: X.book(X.run_set(M, ent, v)) for v in V}
    B3 = {v: X.book(X.run_set(M, ent, v, xs=.75)) for v in V}
    esn = {v: sum(r["usd250"] for r in X.book(X.run_set(ME, es, v, 5.0, one=()))) for v in V}
    raw = {v: X.run_set(M, ent, v) for v in V}
    days = sorted({d for d in M.day if "2021-10-18" <= d <= "2026-12-22" and pd.Timestamp(d).weekday() < 5})
    base, ids = X.daily(B["TODAY"], days), [v for v in V if v != "TODAY"]
    fam, own, lo, hi = X.reality_check(np.column_stack([X.daily(B[v], days) - base for v in ids]))
    T, T3 = [X.net(B["TODAY"], i) for i in range(4)], [X.net(B3["TODAY"], i) for i in range(4)]
    out = {}
    for v in V:
        g, g3 = [X.net(B[v], i) - T[i] for i in range(4)], [X.net(B3[v], i) - T3[i] for i in range(4)]
        out[v] = {"periods": [X.stats(B[v], a, z, n) for n, a, z in X.PER], "gain": [round(x) for x in g], "gain_3_ticks": [round(x) for x in g3], "es": round(esn[v]),
                  "changed": sum(abs(a["usd250"] - b["usd250"]) > .01 for a, b in zip(raw[v], raw["TODAY"]))}
        if v != "TODAY":
            j = ids.index(v)
            out[v] |= {"family_p": round(fam[j], 3), "own_p": round(own[j], 3), "month_90": [round(float(lo[j])), round(float(hi[j]))]}
            out[v]["pass"] = bool(all(x > 0 for x in g[:3]) and g[3] >= -250 and fam[j] < .05 and esn[v] >= esn["TODAY"] and all(x > 0 for x in g3[:3]))
        print(v, [p["net"] for p in out[v]["periods"]], {k: x for k, x in out[v].items() if k != "periods"})
    json.dump(out, open(os.path.join(HERE, "exits.json"), "w"), indent=1, default=int)


if __name__ == "__main__":
    {"facts": run_facts, "exits": run_exits, "habit": run_habit, "table": run_table}[sys.argv[1]]()
