"""Step 4: do step-2 signals separate LIT / ATLAS winners from losers out of sample? (PREREG.md step 4)
-> selection.json, selection.md. Paper research only; proposals only."""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

from common import HERE, ROOT, SIGNALS, daily

sys.path.insert(0, ROOT)
from tools.quant import events_study as EVS  # noqa: E402

SPANS = {"P1": ("2021-10-01", "2025-12-31", "2021-10..2025-12", 50.5), "P2": ("2026-01-01", "2026-06-30", "2026 Jan-Jun", 6.0),
         "P3": ("2026-07-01", "2026-10-16", "2026 Jul1-Oct16", 3.5), "P4": ("2026-10-17", "2026-12-17", "FRESH Oct17-Dec17", 2.0)}
PLAN = {"LIT": {"pick": "P2", "check": ["P3"]}, "ATLAS": {"pick": "P2", "check": ["P3", "P1"]}}


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return g / l if l > 0 else np.inf


def span(df, k):
    a, z = SPANS[k][:2]
    return df[(df["day"] >= a) & (df["day"] <= z)]


def evalp(tr, k):
    t = tr[["day", "entry_t", "r"]].copy()
    try:
        e = EVS.eval_sim(t, SPANS[k][2])
        return e.get("pass"), e.get("med_days")
    except Exception:                                 # noqa: BLE001
        return None, None


def main():
    tr = pd.read_csv(os.path.join(ROOT, "research", "quant", "edge", "trades_all.csv.gz"))
    tr = tr[tr["bot"].isin(["LIT", "ATLAS"])].copy()
    d = daily()
    sig = d[SIGNALS].copy()
    sig.index = sig.index.strftime("%Y-%m-%d")
    tr = tr.join(sig, on="day")
    rng = np.random.default_rng(1221)
    rows = []
    for bot, plan in PLAN.items():
        b = tr[tr["bot"] == bot].sort_values("entry_t").reset_index(drop=True)
        base_eval = {k: evalp(b, k) for k in plan["check"] + ["P4"]}
        for s in SIGNALS:
            pk = span(b, plan["pick"])
            x = pk[s].dropna()
            r = {"bot": bot, "signal": s, "n_pick": int(len(x))}
            if len(x) < 30:
                r["verdict"] = "too little data in pick"
                rows.append(r)
                continue
            q1, q2 = np.quantile(x, [1 / 3, 2 / 3])
            lab = lambda v: np.where(np.isnan(v), -1, np.digitize(v, [q1, q2]))   # noqa: E731
            pl = lab(pk[s].to_numpy(float))
            avg = {g: float(pk.loc[pl == g, "r"].mean()) for g in (0, 1, 2) if (pl == g).sum() >= 5}
            worst = min(avg, key=avg.get) if avg else None
            r.update({"terciles": [round(float(q1), 4), round(float(q2), 4)], "pick_avgR": {str(k): round(v, 3) for k, v in avg.items()}})
            if worst is None or avg[worst] >= 0:
                r["verdict"] = "no filter (no losing third in pick)"
                rows.append(r)
                continue
            r["skip_third"] = int(worst)
            keep = lab(b[s].to_numpy(float)) != worst
            fb = b[keep]
            ok_all = True
            for k in plan["check"] + ["P4"]:
                u, f = span(b, k), span(fb, k)
                if len(u) == 0:
                    continue
                skipped = u[~u.index.isin(f.index)]
                gain = -skipped["usd"].sum()
                share = len(skipped) / len(u)
                null = []
                uu = u["usd"].to_numpy()
                for _ in range(500):
                    m = rng.random(len(uu)) < share
                    null.append(-uu[m].sum())
                p = float((1 + (np.array(null) >= gain).sum()) / 501)
                better = (f["usd"].sum() > u["usd"].sum()) and (pf(f["usd"].to_numpy()) > pf(u["usd"].to_numpy())) and (f["r"].mean() > u["r"].mean())
                ev_f = evalp(fb, k) if better else (None, None)
                r[k] = {"trades": int(len(u)), "skipped": int(len(skipped)), "net_before": round(float(u["usd"].sum())),
                        "net_after": round(float(f["usd"].sum())), "pf_before": round(pf(u["usd"].to_numpy()), 2),
                        "pf_after": round(pf(f["usd"].to_numpy()), 2), "usd_per_month": round(gain / SPANS[k][3]),
                        "p_random_skip": round(p, 3), "better": bool(better), "eval_before": base_eval.get(k), "eval_after": ev_f}
                if k in plan["check"] and not better:
                    ok_all = False
            r["verdict"] = "CANDIDATE" if ok_all else "rejected (fails a check span)"
            rows.append(r)
    json.dump(rows, open(os.path.join(HERE, "selection.json"), "w"), indent=1, default=str)
    md = ["| bot | signal | skip third | check spans: $ / month gained (p vs random skip) | fresh $/mo | verdict |", "|---|---|---|---|---|---|"]
    for r in rows:
        if "skip_third" not in r:
            md.append(f"| {r['bot']} | {r['signal']} | - | - | - | {r['verdict']} |")
            continue
        ch = "; ".join(f"{k}: {r[k]['usd_per_month']:+,} (p {r[k]['p_random_skip']}, PF {r[k]['pf_before']}->{r[k]['pf_after']})"
                       for k in PLAN[r["bot"]]["check"] if k in r)
        fr = r.get("P4", {}).get("usd_per_month")
        md.append(f"| {r['bot']} | {r['signal']} | {['low', 'mid', 'high'][r['skip_third']]} | {ch} | {fr:+,} | {r['verdict']} |")
    open(os.path.join(HERE, "selection.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))
    print("candidates:", [(r["bot"], r["signal"]) for r in rows if r["verdict"] == "CANDIDATE"])


if __name__ == "__main__" and "--ic" not in sys.argv:
    main()


def addendum_a():
    """PREREG addendum A: IC of each signal vs trade R per bot and span (diagnostic)."""
    tr = pd.read_csv(os.path.join(ROOT, "research", "quant", "edge", "trades_all.csv.gz"))
    tr = tr[tr["bot"].isin(["LIT", "ATLAS"])].copy()
    sig = daily()[SIGNALS].copy()
    sig.index = sig.index.strftime("%Y-%m-%d")
    tr = tr.join(sig, on="day")
    out, md = [], ["| bot | signal | IC vs trade R: P1 / P2 / P3 / fresh (n) | separates? |", "|---|---|---|---|"]
    for bot in ("LIT", "ATLAS"):
        b = tr[tr["bot"] == bot]
        for s in SIGNALS:
            cells = {}
            for k in ("P1", "P2", "P3", "P4"):
                u = span(b, k)[[s, "r"]].dropna()
                cells[k] = (float(u[s].rank().corr(u["r"].rank())) if len(u) >= 15 else np.nan, int(len(u)))
            ics = [cells[k][0] for k in ("P1", "P2", "P3")]
            sep = all(np.isfinite(ics)) and len({np.sign(v) for v in ics}) == 1 and min(abs(ics[1]), abs(ics[2])) >= 0.10
            out.append({"bot": bot, "signal": s, "cells": cells, "separates": bool(sep)})
            md.append(f"| {bot} | {s} | " + " / ".join("-" if not np.isfinite(v) else f"{v:+.2f} ({n})" for v, n in cells.values())
                      + f" | {'YES' if sep else 'no'} |")
    json.dump(out, open(os.path.join(HERE, "selection_ic.json"), "w"), indent=1)
    open(os.path.join(HERE, "selection_ic.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__" and "--ic" in sys.argv:
    addendum_a()
