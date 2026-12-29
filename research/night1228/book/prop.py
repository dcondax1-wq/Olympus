"""Stage 4: size, daily stop, daily goal, trades a day, risk cap. Whole tables. python -X utf8 prop.py"""
import pickle
from multiprocessing import Pool
from accts import *

GRID = [("size", s) for s in (1, 2, 3, 4)] + [("loss", v) for v in (100, 150, 200, 300, 400, 600)] + [("gain", v) for v in (150, 300, 500, 800)] + \
       [("maxn", v) for v in (1, 2, 3, 4)] + [("cap", v) for v in (100, 150, 200, 300)]


def cell(a):
    b, (k, v) = a
    tk, _, D = book(m, trades(BOOKS[b]), **{k: v})
    s = {p: round(sum(t["usd"] for t in tk if SPAN[p][0] <= t["d"] <= SPAN[p][1])) for p in ("2021-25", "2026H1", "2026H2")}
    o = dict(net=s, wk=round(len(tk) / m.full.sum() * 5, 2))
    for plan in PLAN:
        if plan == "25K" and k == "size" and v > 2: continue
        for pool in ("2021-25", "2025-26"):
            o[f"{plan}|{pool}"] = full(D, pool, plan)
    return b, k, v, o


if __name__ == "__main__":
    J = [(b, g) for b in ("B3", "B2", "N3") for g in GRID]
    with Pool(4) as p: Q = p.map(cell, J, chunksize=2)
    json.dump([(b, k, v, o) for b, k, v, o in Q], open(os.path.join(HERE, "stage4.json"), "w"), indent=1, default=float)
    for b in ("B3", "B2", "N3"):
        base = next(o for bb, k, v, o in Q if bb == b and k == "size" and v == 1)
        print(f"\n{b} {BOOKS[b]}  columns: pass% / first payout% / $ a month after fees; pools 2021-25 then 2025-26")
        for bb, k, v, o in Q:
            if bb != b: continue
            c = lambda pl, po: f"{o[f'{pl}|{po}']['passed']:3.0f}/{o[f'{pl}|{po}']['first_pay']:3.0f}/{o[f'{pl}|{po}']['net_mo']:+5.0f}" if f"{pl}|{po}" in o else "      -     "
            up = [pl for pl in PLAN if f"{pl}|2021-25" in o and all(o[f"{pl}|{po}"]["first_pay"] > base[f"{pl}|{po}"]["first_pay"] for po in ("2021-25", "2025-26"))]
            print(f"  {k:5s}{v:4d}  {o['wk']:.1f}/wk net {o['net']['2021-25']:+7,d} {o['net']['2026H1']:+6,d} {o['net']['2026H2']:+6,d} | 50K {c('50K','2021-25')}  {c('50K','2025-26')} | 25K {c('25K','2021-25')}  {c('25K','2025-26')}  {'better odds in both: ' + ', '.join(up) if up else ''}")
