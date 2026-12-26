"""s-allfive: today's five accounts on the same market days, 8 pre-registered splits (PREREG.md 2c546202). Research only.

    python -X utf8 research/wave26/s-allfive/five.py          # -> results.json, about a minute (3 processes)
"""
import importlib.util
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.dont_write_bytecode = True
_s = importlib.util.spec_from_file_location("mffu_sim", os.path.join(ROOT, "research", "foundry", "s-prop", "mffu_sim.py"))
M = importlib.util.module_from_spec(_s)
sys.modules["mffu_sim"] = M
_s.loader.exec_module(M)

WORLDS = {"2021-25": ("2021-10-18", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"), "2026 Jul-Dec": ("2026-07-01", "2026-12-21")}
DAYS, MONTH, BLOCK = 126, 21, 5
CAP = 0.6                                                # skip when 1 micro is over this share of the room
FROZEN = 10                                              # amendment 1: this many signals in a row too big for the room = lost
PATHS = int(os.environ.get("PATHS", "800"))
ACC = ("Z50", "Z25", "R1", "R2", "ATLAS")
KEY = {"Z50": "zlarior", "Z25": "fresh25", "R1": "rapid1", "R2": "rapid2", "ATLAS": "atlas"}
SPEC = {"Z50": (M.B50_EVAL, M.B50_FUND, 500.0), "Z25": (M.B25_EVAL, M.B25_FUND, 250.0), "R1": (M.R25_EVAL, M.R25_FUND, 250.0),
        "R2": (M.R25_EVAL, M.R25_FUND, 250.0), "ATLAS": (None, M.B25_FUND, 250.0)}
A3 = ("EMA", "MD", "SR")
L, LA = ("LIT",), ("LIT",) + A3
P0 = {"Z50": L, "Z25": L, "R1": LA, "R2": LA, "ATLAS": A3}
SPLITS = {"P0": {"mix": P0}, "P1": {"mix": dict.fromkeys(ACC, LA)}, "P2": {"mix": {"Z50": L, "Z25": L, "R1": A3, "R2": A3, "ATLAS": A3}},
          "P3": {"mix": P0, "turns": True}, "P4": {"mix": {"Z50": L, "Z25": ("MD",), "R1": ("EMA", "MD"), "R2": ("LIT", "SR"), "ATLAS": A3}},
          "P5": {"mix": P0, "room": 0.2, "plan": 0.5}, "P6": {"mix": P0, "room": 0.3}, "P7": {"mix": P0, "wait": True}}
KEEP = [(-3.0, -3.0, 0.0, 0)]


def signals():
    out = []
    for m, rows in json.load(open(os.path.join(ROOT, "research/foundry/s-live-cg1/runs/atlas_NQ_1.0.json"))).items():
        out += [(t["day"], t["entry_t"], t["exit_t"], m, t["pts"] * 2 - 1.9, t["risk_pts"] * 2) for t in rows]
    for t in json.load(open(os.path.join(ROOT, "research/foundry/s-live-cg1/runs/lit_base.json")))["trades"]:
        out.append((t["day"], t["entry_t"], t["exit_t"], "LIT", t["usd_micro"], t["risk"] * 2))
    return sorted(out, key=lambda x: (x[1], x[3] != "LIT"))


def by_day(sig, mix):
    """one account's trades a day: (usd, open loss, risk) per micro, one position at a time, LIT first on a tie"""
    out, busy = {}, 0
    for d, a, z, m, usd, risk in sig:
        if m in mix and a >= busy:
            out.setdefault(d, []).append((usd, min(usd, -0.5 * risk) if usd < 0 else -0.5 * risk, risk))
            busy = z
    return out


def state():
    f = json.load(open(os.path.join(ROOT, "research", "forecast", "forecast.json")))["accounts"]
    out = {}
    for a in ACC:
        s, start = f[KEY[a]]["state"], 50000 if a == "Z50" else 25000
        out[a] = (s["balance"] - start, s["floor"] - start)
    return out


def opened(a, st):
    ev, fu, _ = SPEC[a]
    x = M.Acct(ev or fu)
    x.bal, x.floor = st[a]
    x.peak = x.floor + x.spec.mll
    x.traded_days, x.days, x.started, x.cycle_traded = 10, 10, True, 10
    return x


def sized(x, rows, plan, room):
    """lazy: the size of each trade uses the room at that moment"""
    for usd, mae, risk in rows:
        left = x.bal - x.floor
        q = min(x.spec.micros, math.floor(min(plan, room * left) / risk))
        if q < 1:
            if risk > CAP * left:
                x.skips = getattr(x, "skips", 0) + 1
                continue
            q = 1
        x.skips = 0
        yield q * usd, q * mae


def life(split, days_of, st, idx, fleet_stop=99):
    """one path. idx[a] = day numbers of account a. -> (owner payout $, fees lost, [day each account was lost], passed, paid)"""
    acc = {a: opened(a, st) for a in ACC}
    pay = fees = 0.0
    lost, passed, paid, rest = [], 0, 0, set()
    plan_k, room = split.get("plan", 1.0), split.get("room", 0.4)
    for d in range(DAYS):
        for a in ACC:
            x = acc[a]
            if x is None or x.done:
                continue
            if a in rest:
                rest.discard(a)
                continue
            rows = days_of[split["mix"][a]][idx[a][d]]
            if split.get("turns") and a in ("R1", "R2") and d % 2 != (a == "R2"):
                rows = ()
            if split.get("wait") and a in ("Z25", "R2") and acc["R1"] is not None and acc["R1"].spec.target:
                rows = None
            if rows is None:
                x.day([(-3.0, -3.0)] if d % 5 == 0 else ())
            else:
                x.day(sized(x, rows, SPEC[a][2] * plan_k, room))
            if x.blown or getattr(x, "skips", 0) >= FROZEN:
                lost.append(d)
                fees += x.spec.price
                acc[a] = None
            elif x.spec.target:
                if x.passed():
                    passed += 1
                    acc[a] = M.Acct(SPEC[a][1])
                    rest.add(a)
            else:
                g = x.payout()
                if g:
                    pay += g * x.spec.split
                    paid += 1
                    if len(x.payouts) >= 5:
                        x.done = True
                    if paid >= fleet_stop:
                        return pay, fees, lost, passed, paid
    return pay, fees, lost, passed, paid


def draw(n, rng):
    out, i = [], 0
    for d in range(DAYS):
        i = int(rng.integers(n)) if d == 0 or rng.random() < 1 / BLOCK else (i + 1) % n
        out.append(i)
    return out


def close_pair(lost, k=2):
    s = sorted(lost)
    return any(s[i + k - 1] - s[i] < MONTH for i in range(len(s) - k + 1))


def calendar(a, z):
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time"]).time
    et = pd.to_datetime(d, unit="s", utc=True).dt.tz_convert("America/New_York")
    days = sorted(set((et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")))
    return [x for x in days if a <= x <= z]


def world(job):
    w, name = job
    sig, st, cal = signals(), state(), calendar(*WORLDS[w])
    stop = 5 if name.endswith("+5") else 99
    split = SPLITS["P0" if name == "APART" else name[:2]]
    days_of = {}
    for mix in set(split["mix"].values()):
        b = by_day(sig, mix)
        days_of[mix] = [b.get(d, ()) for d in cal]
    rows = []
    for p in range(PATHS):
        rng = np.random.default_rng([26, p])
        same = draw(len(cal), rng)
        idx = {a: draw(len(cal), rng) for a in ACC} if name == "APART" else dict.fromkeys(ACC, same)
        rows.append(life(split, days_of, st, idx, stop))
    return w, name, rows


def summary(rows):
    lost = [len(r[2]) for r in rows]
    n = len(rows)
    sc = np.array([r[0] - r[1] for r in rows])
    return {"score": round(float(sc.mean())), "score_p10": round(float(np.percentile(sc, 10))), "score_p50": round(float(np.median(sc))), "payouts_usd": round(float(np.mean([r[0] for r in rows]))),
            "fees_lost": round(float(np.mean([r[1] for r in rows]))), "lost_mean": round(float(np.mean(lost)), 2),
            "lost_dist": [round(sum(x == k for x in lost) / n, 3) for k in range(6)], "two_in_a_month": round(sum(close_pair(r[2]) for r in rows) / n, 3),
            "three_in_a_month": round(sum(close_pair(r[2], 3) for r in rows) / n, 3), "passed_mean": round(float(np.mean([r[3] for r in rows])), 2),
            "any_payout": round(sum(r[4] > 0 for r in rows) / n, 3)}


def together():
    """history: plan-size $ of each account a day under today's split"""
    sig = signals()
    out = {}
    for w, (a, z) in WORLDS.items():
        cal, D = calendar(a, z), {}
        for acc in ACC:
            b = by_day(sig, P0[acc])
            D[acc] = [sum(u * max(1, math.floor(SPEC[acc][2] / r)) for u, _, r in b.get(d, ())) for d in cal]
        F = pd.DataFrame(D)
        neg, act = (F < 0).sum(axis=1), (F != 0).any(axis=1)
        out[w] = {"corr": {f"{x}-{y}": round(float(F[x].corr(F[y])), 2) for i, x in enumerate(ACC) for y in ACC[i + 1:]},
                  "days_with_a_trade": int(act.sum()), "a_loss_on_1plus": int((neg >= 1).sum()), "on_3plus": int((neg >= 3).sum()), "on_all_5": int((neg == 5).sum()),
                  "worst_day_plan_size": round(float(F.sum(axis=1).min())),
                  "bets": round(float(F.sum(axis=1).var() and (F.std().sum() ** 2) / F.sum(axis=1).var()), 2)}
    return out


NAMES = list(SPLITS) + ["APART"] + [s + "+5" for s in ("P0", "P5", "P6")]


def main():
    jobs = [(w, s) for w in WORLDS for s in NAMES]
    R = {}
    with ProcessPoolExecutor(3) as ex:
        for w, s, rows in ex.map(world, jobs):
            R[(w, s)] = rows
    res = {"prereg": "2c546202 + amendment 1", "paths": PATHS, "together": together(), "splits": {}}
    rng = np.random.default_rng(5)
    ps = {}
    for s in NAMES:
        res["splits"][s] = {w: summary(R[(w, s)]) for w in WORLDS}
        if s in SPLITS and s != "P0":
            d = np.stack([[a[0] - a[1] - b[0] + b[1] for a, b in zip(R[(w, s)], R[(w, "P0")])] for w in WORLDS]).mean(0)
            m = d[rng.integers(0, len(d), (5000, len(d)))].mean(1)
            ps[s] = (1 + int((m <= 0).sum())) / 5001
    run = 0.0
    for r, (s, p) in enumerate(sorted(ps.items(), key=lambda q: q[1])):
        run = max(run, min(1.0, p * (len(ps) - r)))
        x, b = res["splits"][s], res["splits"]["P0"]
        x["holm"] = round(run, 4)
        x["win"] = run < 0.05 and all(x[w]["score"] > b[w]["score"] and x[w]["two_in_a_month"] <= b[w]["two_in_a_month"] for w in WORLDS)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    for w, t in res["together"].items():
        print(w, t)
    for s, x in res["splits"].items():
        for w in WORLDS:
            q = x[w]
            print(s, w, "score", q["score"], "p10", q["score_p10"], "med", q["score_p50"], "lost", q["lost_mean"], q["lost_dist"], "2/mo", q["two_in_a_month"], "3/mo", q["three_in_a_month"], "passed", q["passed_mean"], "paid", q["any_payout"])
        print("   ", x.get("holm"), x.get("win"))


if __name__ == "__main__":
    main()
