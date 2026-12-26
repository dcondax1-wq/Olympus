"""s-cap: the two claims the red team left standing, rebuilt from the written rules with the captain's own code.
    python -X utf8 research/wave26/s-cap/survivors.py
1 IBX: first 5m close beyond the 09:30-10:30 range (10:30-15:00) in the gap's direction, |gap| >= 0.10 of the 20-day range, no high-impact
  news day, stop at the middle of the range, goal 2R, flat 15:55. 2 The 30% rule: ATLAS funded, skip when 1 micro risks over 30% of the room."""
import json
import os

import numpy as np
import pandas as pd

import audit as A


def ibx(B, gapmin=0.10, tr=2.0, delay=0, only=None):
    news = set(pd.read_csv(os.path.join(A.ROOT, "data", "news", "events.csv")).query("impact == 'high'")["date"].astype(str))
    f = pd.DataFrame({k: B[k] for k in ("t", "o", "h", "l", "c", "mod", "day", "seg")})
    f = f[(f["mod"] >= 570) & (f["mod"] < 960)]
    sig, rng, prevc, prevseg = [], [], None, None
    for day, g in f.groupby("day"):
        o, h, l, c, m = (g[k].to_numpy() for k in ("o", "h", "l", "c", "mod"))
        if m[0] == 570 and len(rng) >= 20 and prevc is not None and (m < 630).sum() >= 12 and str(day.date()) not in news:
            gap = (o[0] - prevc) / np.mean(rng[-20:])
            d = 1 if gap >= gapmin else -1 if gap <= -gapmin else 0
            ib = m < 630
            hi, lo = h[ib].max(), l[ib].min()
            mid = (hi + lo) / 2
            if d:
                for i in np.flatnonzero((m >= 630) & (m <= 900)):
                    if (c[i] > hi) if d > 0 else (c[i] < lo):
                        r = abs(c[i] - mid)
                        sig.append({"t": int(g["t"].iloc[i]) + 300 * (1 + delay), "side": d, "stop": mid, "target": c[i] + d * tr * r, "risk": r})
                        break
        rng.append(h.max() - l.min())
        prevc = c[-1]
    return [s for s in sig if only is None or s["risk"] * A.PV["NQ"] <= only]


def sized(B, sig, mode, sym="NQ"):
    x = A.resim(B, sig, sym)
    if mode == "250":
        q = {s["t"]: min(40, max(1, int(250 // (s["risk"] * A.PV[sym])))) for s in sig}
        x["usd"] *= x["t"].map(q)
    return x


def skip30(L, frac, days, paths=4000, seed=26):
    """Funded 25K, example start: +$400 with $500 of room (round numbers, not his account). ATLAS trades one by one, 20% of the room a trade, at least 1 micro; frac = the skip limit (None = today)."""
    rng = np.random.default_rng(seed)
    by = {d: [(r.risk_pts * 2 + 3.9, r.pts * 2 - 2.9) for r in g.itertuples()] for d, g in L.groupby("day")}
    cal = [by.get(d, []) for d in pd.bdate_range(L["day"].min(), L["day"].max())]
    lost = paid = stuck = 0
    usd = 0.0
    for _ in range(paths):
        bal, peak, got, cyc, best, k, idle = 400.0, 900.0, 0, 400.0, 0.0, 0, 0
        while k < days and bal is not None:
            s = int(rng.integers(0, len(cal)))
            for j in range(5):
                if k >= days or bal is None:
                    break
                x, floor, took = 0.0, min(peak - 1000, 100.0), False
                for risk, pnl in cal[(s + j) % len(cal)]:
                    room = bal + x - floor
                    if frac is not None and risk > frac * room:
                        continue
                    took = True
                    x += max(pnl * min(20, max(1, int(0.2 * room // risk))), -600 - x)
                    if bal + x <= floor:
                        break
                bal, cyc, best, k = bal + x, cyc + x, max(best, x), k + 1
                if bal <= floor:
                    lost, bal = lost + 1, None
                    break
                peak = max(peak, bal)
                idle = 0 if took or not cal[(s + j) % len(cal)] else idle + 1        # signal days in a row with every trade skipped
                need, ask = (1350, 250) if got == 0 else (2100, 1000)
                if got < 5 and bal >= need and best <= 0.5 * cyc:
                    paid += got == 0
                    got, bal, usd, cyc, best = got + 1, bal - ask, usd + 0.8 * ask, 0.0, 0.0
        stuck += bal is not None and (idle >= 5 or bal - min(peak - 1000, 100.0) < 200)       # alive on paper, too small to trade
    return {"first_payout%": round(100 * paid / paths), "stuck%": round(100 * stuck / paths), "lost%": round(100 * lost / paths), "usd_to_him": round(usd / paths)}


def main():
    B = A.bars("NQ")
    base = ibx(B)
    out = {"ibx": {"trades": len(base), "250_risk": A.periods(sized(B, base, "250")), "1_micro": A.periods(sized(B, base, "1")),
                   "250_only_if_it_fits": A.periods(A.resim(B, ibx(B, only=250))),
                   "month_250": A.boot_month(sized(B, base, "250")), "month_1_micro": A.boot_month(sized(B, base, "1")),
                   "one_bar_late_1_micro": A.periods(A.resim(B, ibx(B, delay=1))), "3_ticks_a_side_1_micro": A.periods(A.resim(B, base, slip_ticks=3)),
                   "random_later_days": A.random_entry_p(B, base), "neighbours_1_micro_net": {f"gap {g} goal {t}R": round(float(A.resim(B, ibx(B, g, t))["usd"].sum())) for g in (0.05, 0.10, 0.15) for t in (1.5, 2.0, 2.5)}}}
    x = sized(B, base, "250")
    d = x.groupby("day")["usd"].sum().reindex(pd.bdate_range("2021-11-15", x["day"].max()), fill_value=0.0)
    out["ibx"]["chance_real_after_tries"] = {str(k): A.sharpe_after_tries(d, k) for k in (1, 315, 1405)}
    E = A.bars("ES")
    out["ibx"]["ES_1_micro"] = A.periods(A.resim(E, ibx(E), "ES"))
    L = pd.DataFrame([r for v in json.load(open(os.path.join(A.ROOT, "research", "foundry", "s-live-cg1", "runs", "atlas_NQ_1.0.json"))).values() for r in v]).sort_values("entry_t")
    L["day"] = pd.to_datetime(L["day"])
    out["skip30"] = {nm: {f"{days} days": {lab: skip30(L[(L["day"] >= a) & (L["day"] < z)], fr, days, 4000) for lab, fr in (("today", None), ("30% limit", 0.30))} for days in (18, 126)}
                     for nm, a, z in (("2021-25", "2021", "2026"), ("2026 Jan-Jun", "2026", "2026-07"), ("2026 Jul-Dec", "2026-07", "2027"))}
    json.dump(out, open(os.path.join(A.HERE, "survivors.json"), "w"), indent=1)
    for k, v in {**out["ibx"], **out["skip30"]}.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
