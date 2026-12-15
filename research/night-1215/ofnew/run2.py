"""Order flow ROUND 2, cloud run (night-1215-ofnew). Rules: engine/of_new2.py, pre-registered in DESIGN2.md (commit 0af4ef2f).
    python -X utf8 research/night-1215/ofnew/run2.py [days_dir] [nq_5m_csv]      # -> results2.json + tables
Paper research only.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine import of_new as O  # noqa: E402
from engine import of_new2 as T2  # noqa: E402
import run as R1  # noqa: E402  (round 1's money / eval helpers)


def calib(A, P) -> dict:
    ia = {int(t): i for i, t in enumerate(A["t"])}
    pairs = [(ia[int(t)], j) for j, t in enumerate(P["t"]) if int(t) in ia]
    ra, rp = np.array([i for i, _ in pairs]), np.array([j for _, j in pairs])
    dr, dp = (A["buy"] - A["sell"])[ra], (P["buy"] - P["sell"])[rp]
    out = {"bars": len(pairs)}
    for n in (1, 6, 12):
        a, p = np.convolve(dr, np.ones(n), "valid"), np.convolve(dp, np.ones(n), "valid")
        out[f"{n}bar"] = {"corr": round(float(np.corrcoef(a, p)[0, 1]), 3), "same_sign": round(float(np.mean(np.sign(a) == np.sign(p))), 3)}
    return out


def money_rows(rows, test):
    """The test's trades as round-1 money rows: kept / modified R."""
    key, bot, kind = T2._keyed(test)
    m = [x for x in rows if x["strat"] == bot and x.get(key) is not None]
    if kind == "filter":
        new = [dict(day=x["day"], entry_t=x["entry_t"], R=x["R"]) for x in m if x[key]]
    else:
        new = [dict(day=x["day"], entry_t=x["entry_t"], R=x[key]) for x in m]
    base = [dict(day=x["day"], entry_t=x["entry_t"], R=x["R"]) for x in m]
    return bot, base, new


def table(rows, label, span="all"):
    res = T2.evaluate(rows, span)
    print(f"\n## {label}")
    print("| test | bot | measured | changed | net $ base -> new | $/month base -> new | PF base -> new | max DD $ base -> new | adds $ | p | Holm | halves adds R (H1 / H2) | eval pass % base -> new |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for t in T2.GRADED:
        g = res[t]
        if not g.get("measured"):
            print(f"| {t} | {T2._keyed(t)[1]} | 0 | | | | | | | | | | |")
            continue
        bot, base, new = money_rows(rows, t)
        wk = O._weeks(base)
        a, b = R1.money(base, bot, wk), R1.money(new, bot, wk)
        ea, eb = R1.eval_speed(base, bot), R1.eval_speed(new, bot) if new else {"pass": 0}
        g["money_base"], g["money_new"], g["eval_base"], g["eval_new"] = a, b, ea, eb
        h = g["halves"]
        print(f"| {t} | {bot} | {g['measured']} | {g['changed']} | {a.get('net')} -> {b.get('net')} | {a.get('per_month')} -> {b.get('per_month')} | "
              f"{a.get('pf')} -> {b.get('pf')} | {a.get('maxdd')} -> {b.get('maxdd')} | {g['adds_usd']:+} | {g['p']} | {res['holm'].get(t)} | "
              f"{h['h1_2026']['adds_R']} ({h['h1_2026']['n']}) / {h['h2_2026']['adds_R']} ({h['h2_2026']['n']}) | {ea['pass']} -> {eb['pass']} |")
    for t in ("B1", "B2"):
        print(f"| {t} (PC only) | LIT | {res[t]['measured']} | x1.5 on {res[t]['x1.5_n']} | | | | | {res[t]['adds_usd']:+} | {res[t]['p']} | | | |")
    e = [x for x in rows if x["strat"] == "ATLAS" and x.get("E0") is not None]
    if e:
        f = [x for x in e if x["fill"]]
        miss = [x for x in e if not x["fill"]]
        res["E0_ref"] = {"n": len(e), "fill_pct": round(100 * len(f) / len(e)), "adds_usd": round(sum(x["E0"] - x["R"] for x in e) * 250),
                         "missed_R": round(sum(x["R"] for x in miss), 2), "missed_winners_3R": sum(1 for x in miss if x["R"] >= 3)}
        print(f"E0 always-limit reference: {res['E0_ref']}")
    return res


def why(path=os.path.join(HERE, "results.json")) -> dict:
    """Section A: round 1's skipped trades by member, session, big winners."""
    r = json.load(open(path))
    tr = r["real_trades"]
    E = {(x["day"], round(x["R"], 3), x["strat"]): x for x in O.load_entries()}
    out = {}
    for f in O.FEATS:
        for b in O.BOTS:
            m = [x for x in tr if x["bot"] == b and x.get(f) is not None]
            sk = [x for x in m if not x[f]]
            if not m:
                continue
            big = [x for x in m if x["R"] >= 3]
            mem = {}
            for x in sk:
                e = E.get((x["day"], round(x["R"], 3), b), {})
                mem[e.get("member", "?")] = mem.get(e.get("member", "?"), 0) + 1
            pre = sum(1 for x in sk if int(O.dt.datetime.fromtimestamp(E.get((x["day"], round(x["R"], 3), b), {}).get("entry_t", 0), O._et()).strftime("%H%M")) < 930)
            out[f"{b}_{f}"] = {"measured": len(m), "skipped": len(sk), "skipped_before_0930": pre, "by_member": mem,
                               "big_winners_3R": len(big), "big_winners_skipped": sum(1 for x in big if not x[f]),
                               "skipped_sumR": round(sum(x["R"] for x in sk), 2),
                               "skipped_sumR_without_3R_winners": round(sum(x["R"] for x in sk if x["R"] < 3), 2)}
    return out


def main(argv=None) -> int:
    argv = argv or sys.argv
    days_dir = argv[1] if len(argv) > 1 else os.path.join(ROOT, "data", "pc_days")
    nq = argv[2] if len(argv) > 2 else os.path.join(ROOT, "data", "NQ_5m.csv")
    E = O.load_entries(T2.LEDGER2)
    old = [e for e in O.load_entries(os.path.join(HERE, "entries2_2021_25.json")) if e["day"] < "2025-11-01"]
    out = {"design": "research/night-1215/ofnew/DESIGN2.md (0af4ef2f)", "why_round1": why()}
    print("## A. why round 1 failed\n" + json.dumps(out["why_round1"], indent=0))
    A = O.load_real(days_dir)
    b = pd.read_csv(nq)
    P = O.proxy_from_bars(b.time.values, b.open.values, b.high.values, b.low.values, b.close.values, b.volume.values)
    out["proxy_calibration"] = calib(A, P)
    print("\nproxy vs real 5m delta:", out["proxy_calibration"])
    real = [x for x in T2.score(A, E) if len(x) > 5]
    out["real_insample"] = table(real, f"real flow, cloud days, IN-SAMPLE SMOKE ({len(real)} entries)")
    out["retest_R"] = table(real, "R1-R3 CLEAN RE-TEST (real flow, entries outside 2026-09-27..11-26)", "retest")
    out["retest_days"] = sorted({x["day"] for x in real if x["strat"] == "ATLAS" and not (T2.OLD_SAMPLE[0] <= x["day"] <= T2.OLD_SAMPLE[1])})
    pn = T2.score(P, E)
    po = T2.score(P, old)
    out["proxy_2021_25"] = table(po, "PROXY 2021-10..2025-10")
    out["proxy_h1"] = table([x for x in pn if x["day"] <= "2026-06-30"], "PROXY 2025-11..2026-06")
    out["proxy_h2"] = table([x for x in pn if x["day"] >= "2026-07-01"], "PROXY 2026-07..12")
    lead = {}
    for t in T2.GRADED:
        a, h1, h2 = (out[k][t] for k in ("proxy_2021_25", "proxy_h1", "proxy_h2"))
        lead[t] = bool(a.get("adds_R", 0) > 0 and h1.get("adds_R", 0) > 0 and h2.get("adds_R", 0) > 0 and (a.get("p") or 1) < 0.10)
    out["proxy_lead"] = lead
    print("\nproxy LEAD (adds $ 2021-25 + both 2026 halves, 2021-25 p < 0.10):", lead)
    with open(os.path.join(HERE, "results2.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
