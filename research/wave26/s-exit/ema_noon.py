"""s-exit addendum C: the EMA trade after midday. python -X utf8 research/wave26/s-exit/ema_noon.py -> ema_noon.json"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exits as X  # noqa: E402

CELLS = {f"flat {h}:00": {"clock": h * 60} for h in (11, 12, 13, 14)}
CELLS |= {f"half goal {h}:00": {"decay": "half", "start": h * 60} for h in (11, 12, 13, 14)}
CELLS |= {f"line from {h}:00": {"decay": "line", "start": h * 60} for h in (10, 11, 12, 13)}
MAIN = "half goal 12:00"


def install():
    keep = {"TODAY": {}} | CELLS
    X.V.clear()
    X.V.update(keep)                                          # placebo_job walks X.V, so it runs exactly these cells


def job(a):
    install()
    return X.placebo_job(a)


def main():
    install()
    M, ME = X._w(), X.Mkt("ES")
    ent, es = X.N.load_entries("NQ_1.0"), X.N.load_entries("ES_1.0")
    ema, rest = [t for t in ent if t["mem"] == "EMA"], [t for t in ent if t["mem"] != "EMA"]
    es = [t for t in es if t["mem"] == "EMA"]
    raw = {v: X.run_set(M, ema, v) for v in X.V}
    raw3 = {v: X.run_set(M, ema, v, xs=.75) for v in ("TODAY", MAIN)}
    o, o3 = X.run_set(M, rest, "TODAY"), X.run_set(M, rest, "TODAY", xs=.75)
    esn = {v: sum(r["usd250"] for r in X.run_set(ME, es, v, 5.0, one=())) for v in X.V}
    days = sorted({d for d in M.day if "2021-10-18" <= d <= "2026-12-22" and pd.Timestamp(d).weekday() < 5})
    base = X.daily(raw["TODAY"], days)
    ids = list(CELLS)
    fam, own, lo, hi = X.reality_check(np.column_stack([X.daily(raw[v], days) - base for v in ids]))
    with ProcessPoolExecutor(4) as ex:
        pl = list(ex.map(job, [(ema, 8000 + i) for i in range(200)], chunksize=5))
    T, B, B3 = ([X.net(r, i) for i in range(4)] for r in (raw["TODAY"], X.book(raw["TODAY"] + o), X.book(raw3["TODAY"] + o3)))
    res = {"cells": {}, "today_ema": [round(x) for x in T], "es_today": round(esn["TODAY"])}
    for j, v in enumerate(ids):
        g = [X.net(raw[v], i) - T[i] for i in range(4)]
        real = sum(r["usd250"] for r in raw[v]) - sum(r["usd250"] for r in raw["TODAY"])
        yr = pd.Series([a["usd250"] - b["usd250"] for a, b in zip(raw[v], raw["TODAY"])]).groupby([r["day"][:4] for r in raw["TODAY"]]).sum().round().to_dict()
        bk = X.book(raw[v] + o)
        res["cells"][v] = {"gain": [round(x) for x in g], "book_gain": [round(X.net(bk, i) - B[i]) for i in range(4)], "by_year": yr,
                           "changed": sum(abs(a["usd250"] - b["usd250"]) > .01 for a, b in zip(raw[v], raw["TODAY"])),
                           "own_p": round(own[j], 3), "family_p": round(fam[j], 3), "month_90": [round(float(lo[j])), round(float(hi[j]))],
                           "es_gain": round(esn[v] - esn["TODAY"]), "moved_mean": round(float(np.mean([p[v] for p in pl]))),
                           "placebo_p": round((1 + sum(p[v] >= real for p in pl)) / 201, 3)}
    c, m = res["cells"], res["cells"][MAIN]
    b3 = X.book(raw3[MAIN] + o3)
    res["rules"] = {"1_plateau": sum(all(x > 0 for x in y["gain"][:3]) for y in c.values()), "2_family_p": m["family_p"], "3_placebo_p": m["placebo_p"],
                    "4_es": [m["es_gain"], sum(y["es_gain"] > 0 for y in c.values())], "5_book": m["book_gain"], "5_book_3_ticks": [round(X.net(b3, i) - B3[i]) for i in range(4)]}
    r = res["rules"]
    res["real"] = bool(r["1_plateau"] >= 10 and m["family_p"] < .05 and m["placebo_p"] < .05 and m["es_gain"] > 0 and r["4_es"][1] >= 9
                       and all(x > 0 for x in m["book_gain"][:3]) and all(x > 0 for x in r["5_book_3_ticks"][:3]))
    json.dump(res, open(os.path.join(X.HERE, "ema_noon.json"), "w"), indent=1)
    for v, x in c.items():
        print(v, x)
    print(res["today_ema"], res["es_today"], r, "REAL:", res["real"])


if __name__ == "__main__":
    main()
