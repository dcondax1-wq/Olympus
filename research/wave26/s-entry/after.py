"""s-entry, AFTER THE FACT (questions the 23 results raised; descriptions, never proposals). -> after.json

    python -X utf8 research/wave26/s-entry/after.py          # four parts at the same time, about a minute
"""
import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import entry as E  # noqa: E402

SPAN = ("2021-10-18", "2026-10-16")


class Late(E.Lab):
    """everybody enters N minutes late at market"""
    minutes = 0

    def legs(self, v, s):
        if v != "LATE":
            return super().legs(v, s)
        i0, i = self.P.at(s["entry_t"]), self.P.at(s["entry_t"] + 60 * self.minutes)
        return [(i, None, False)] if i < len(self.P.t) and self.alive(s, i0, i) else []


def late():
    out = {}
    for tf, mins in (("1m", (0, 1, 2, 3, 5, 10, 15, 30)), ("5m", (0, 5, 10, 15, 30, 60))):
        lab = Late("NQ", tf)
        out[tf] = {}
        for m in mins:
            lab.minutes = m
            rows = lab.trades("LATE")
            out[tf][m] = {**E.table(E.book(rows), "2026-01-01" if tf == "1m" else None), "signals_kept": len(rows), "signals": len(lab.sig)}
    return "late", out


def ticks():
    lab = E.Lab("NQ", "5m")
    out = {}
    for k in (0, 1, 2, 4, 6, 8, 10, 12, 16, 20):
        out[k] = E.table(E.book(lab.trades("TODAY", k)))
    # spread of fills: every signal draws one of the measured signals' own average miss (one value per live signal, not per account)
    p = os.path.join(E.ROOT, "research", "foundry", "s-fills", "fills_measured.csv")
    g = {}
    for r in csv.DictReader(open(p)):
        if r["bot"] == "ATLAS":
            g.setdefault((r["day"], r["hm"]), []).append(float(r["slip_ticks"]))
    m = np.array([np.mean(v) for v in g.values()])
    base = lab.trades("TODAY", 0)
    rng = np.random.default_rng(26)
    keep = E.book(base)                                      # fills move the $ of a trade here, not which trade is taken
    draw = {}
    for n, a, z in E.PER:
        x = [t for t in keep if a <= t["day"] <= z]
        u, q = np.array([t["usd"] for t in x]), np.array([t["q"] for t in x])
        for nm, pool in (("all", m), ("without_the_two_big_news_or_open_fills", m[np.abs(m) <= 20])):
            s = np.array([(u - q * 0.5 * pool[rng.integers(0, len(pool), len(x))]).sum() for _ in range(4000)])
            draw.setdefault(nm, {})[n] = {"p5": round(np.percentile(s, 5)), "mid": round(np.median(s)), "p95": round(np.percentile(s, 95))}
    return "ticks", {"flat": out, "live_signals": len(m), "live_median": float(np.median(m)), "live_mean": round(float(m.mean()), 1),
                     "small_ones": int((np.abs(m) <= 20).sum()), "drawn": draw}


def back():
    """how far does price come back after the entry, winners against losers (R of today's stop distance, before the exit), 5m bars"""
    lab = E.Lab("NQ", "5m")
    P, out = lab.P, {}
    rows = {t["n"]: t for t in lab.trades("TODAY")}
    for n, t in rows.items():
        s = lab.sig[n]
        i, z = P.at(s["entry_t"]), P.at(t["exit_t"])
        z = max(z, i + 1)
        _, H, L, _ = P.ds(i, z, s["dir"])
        plan = P.o[i] * s["dir"] + E.TICK
        stop_end = t["kind"] == "STOP"
        t["back"] = min(1.0, max(0.0, (plan - L.min()) / t["risk"]))
        w = P.at(s["entry_t"] + 1800)
        _, _, L30, _ = P.ds(i, min(w, z), s["dir"])
        t["back30"] = min(1.0, max(0.0, (plan - L30.min()) / t["risk"])) if len(L30) else 0.0
        t["rr"] = t["usd"] / (t["q"] * t["risk"] * 2.0)
        t["full_stop"] = stop_end
    for nm, a, z in E.PER:
        x = [t for t in rows.values() if a <= t["day"] <= z]
        big = [t for t in x if t["rr"] >= 3]
        lose = [t for t in x if t["usd"] < 0]
        f = lambda q, lim: round(100 * float(np.mean([t["back30"] >= lim for t in q])), 1) if q else None
        gains = sum(t["usd"] for t in x if t["usd"] > 0)
        out[nm] = {"trades": len(x), "big_3R": len(big), "big_share_of_gains": round(100 * sum(t["usd"] for t in big) / gains, 1),
                   "big_that_came_back_quarter_R_in_30m": f(big, 0.25), "losers_that_did": f(lose, 0.25),
                   "big_that_came_back_half_R_in_30m": f(big, 0.5), "losers_that_did_half": f(lose, 0.5)}
    return "back", out


def power():
    """how large must an entry gain be for 2026 alone to show it? sd of (variant - today) a day from the runs themselves"""
    r = json.load(open(os.path.join(HERE, "results.json")))["variants"]
    out = {}
    months = 9.5                                            # Jan 1 - Oct 16
    for v in E.VARS:
        sd = r[v]["boot_2026_1m"]["sd"]
        out[v] = {"sd_total": sd, "needed_month_one_test": round((1.645 + 0.842) * sd / months), "needed_month_23_tests": round((2.85 + 0.842) * sd / months)}
    return "power", out


def push():
    """mean move our way after the signal (R of today's stop distance), standard error in "se"; and why one minute late loses signals"""
    lab, out = E.Lab("NQ", "5m"), {}
    P = lab.P
    for nm, a, z in E.PER:
        x = [s for s in lab.sig if a <= s["day"] <= z]
        out[nm] = {}
        for m in (5, 10, 15, 30, 60):
            v = []
            for s in x:
                o, e = P.o[P.at(s["entry_t"])] * s["dir"], P.o[P.at(s["entry_t"] + 60 * m)] * s["dir"]
                v.append((e - o) / (o + E.TICK - s["stop"] * s["dir"]))
            out[nm][m] = {"r": round(float(np.mean(v)), 3), "se": round(float(np.std(v) / len(v) ** 0.5), 3), "n": len(v)}
    lab = E.Lab("NQ", "1m")
    P, wide, done, flips = lab.P, 0, 0, []
    today = {t["n"]: t for t in lab.trades("TODAY")}
    for n, s in enumerate(lab.sig):
        i = P.at(s["entry_t"])
        if not lab.alive(s, i, i + 1):
            done += 1
            continue
        if (P.o[i + 1] * s["dir"] + E.TICK - s["stop"] * s["dir"]) > 80:
            wide += 1
            continue
        p = lab.position(s, i + 1, None, False, 1)
        if p and p["kind"] == "BE" and today[n]["kind"] == "TARGET":
            flips.append(round(today[n]["usd"]))
    out["one_minute_late"] = {"signals": len(lab.sig), "stop_or_target_already_hit": done, "stop_over_80_points": wide,
                              "target_became_breakeven_usd": sorted(flips, reverse=True)}
    return "push", out


def job(name):
    return {"push": push, "late": late, "ticks": ticks, "back": back, "power": power}[name]()


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex:
        res = dict(ex.map(job, ("late", "ticks", "back", "power", "push")))
    json.dump(res, open(os.path.join(HERE, "after.json"), "w"), indent=1, default=lambda x: x.item())
    for k in ("1m", "5m"):
        for m, t in res["late"][k].items():
            print("late", k, m, "min", [t[n]["net"] for n in t if isinstance(t[n], dict)], t["signals_kept"], "/", t["signals"])
    for k, t in res["ticks"]["flat"].items():
        print("ticks", k, [(t[n]["net"], t[n]["pf"]) for n in t])
    print({k: v for k, v in res["ticks"].items() if k != "flat"})
    for k, v in res["back"].items():
        print(k, v)
    print(res["push"])
    print({k: (v["needed_month_one_test"], v["needed_month_23_tests"]) for k, v in res["power"].items()})
