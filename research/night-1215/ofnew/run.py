"""Order-flow FILTERS round 2, cloud run (night-1215-ofnew). Rules: engine/of_new.py, pre-registered in DESIGN.md (commit 31527b18)
before any outcome. IN-SAMPLE SMOKE ONLY on the cloud's 112 order-flow day files; the verdict is the PC's (entries before 2026-07-23).

    python -X utf8 research/night-1215/ofnew/run.py [days_dir] [nq_5m_csv]      # -> results.json next to this file + tables

Paper research only: reads summaries / bar files, never trades.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine import of_new as N  # noqa: E402

USD = {"LIT": 500.0, "ATLAS": 250.0}            # $ a trade at 1R (the earlier filter packs' convention)
ACCT = {"LIT": dict(name="Builder 50K", target=3000.0, maxloss=2000.0),
        "ATLAS": dict(name="Builder 25K", target=1500.0, maxloss=1000.0)}
ROOM_F, STUCK = 0.4, 100.0


def money(rows: list, bot: str, weeks: float) -> dict:
    r = [float(x["R"]) for x in rows]
    if not r:
        return {"n": 0}
    u = USD[bot]
    eq = np.cumsum(r) * u
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min())
    w = sum(x for x in r if x > 0)
    lz = -sum(x for x in r if x < 0)
    return {"n": len(r), "per_week": round(len(r) / weeks, 2), "pf": round(w / lz, 2) if lz else None,
            "net": round(sum(r) * u), "per_month": round(sum(r) * u / (weeks / 4.345)), "maxdd": round(min(0.0, dd)),
            "win": round(100 * sum(1 for x in r if x > 0) / len(r)), "meanR": round(sum(r) / len(r), 3)}


def eval_speed(rows: list, bot: str) -> dict:
    """Rolling starts on every trade day; risk = 40% of the room a trade; EOD trailing floor (no lock); pass / fail / undecided."""
    a = ACCT[bot]
    rows = sorted(rows, key=lambda x: x["entry_t"])
    days = sorted({x["day"] for x in rows})
    res = []
    for d0 in days:
        bal, peak, floor = 0.0, 0.0, -a["maxloss"]
        out, n_days, last = "undecided", 0, None
        for x in rows:
            if x["day"] < d0:
                continue
            if x["day"] != last:
                if last is not None:                 # end of the previous trading day
                    peak = max(peak, bal)
                    floor = max(floor, peak - a["maxloss"])
                n_days += 1
                last = x["day"]
            room = bal - floor
            if room < STUCK:
                out = "fail"
                break
            bal += float(x["R"]) * ROOM_F * room
            if bal <= floor:
                out = "fail"
                break
            if bal >= a["target"]:
                out = "pass"
                break
        res.append((out, n_days))
    n = len(res) or 1
    ps = [k for o, k in res if o == "pass"]
    return {"acct": a["name"], "starts": len(res), "pass": round(100 * len(ps) / n), "fail": round(100 * sum(1 for o, _ in res if o == "fail") / n),
            "undecided": round(100 * sum(1 for o, _ in res if o == "undecided") / n),
            "days_to_pass_median": statistics.median(ps) if ps else None}


def table(rows: list, label: str, with_eval: bool = True) -> dict:
    out = {"label": label}
    ps = {}
    for b in N.BOTS:
        rb = [x for x in rows if x["strat"] == b]
        wk = N._weeks(rb)
        for f in N.FEATS:
            m = [x for x in rb if x["f"].get(f) is not None]
            keep = [x for x in m if x["f"][f]]
            skip = [x for x in m if not x["f"][f]]
            g = N.grade(rb, f, wk)
            c = {"measured": len(m), "all": money(m, b, wk), "kept": money(keep, b, wk), "skipped": money(skip, b, wk),
                 "adds_usd": round(-sum(float(x["R"]) for x in skip) * USD[b]),
                 "p": g["p"], "halves": g["halves"], "keep_share": g["keep_share"], "rule_verdict": g["verdict"]}
            if with_eval and m:
                c["eval_all"], c["eval_kept"] = eval_speed(m, b), eval_speed(keep, b)
            out[f"{b}_{f}"] = c
            ps[f"{b}_{f}"] = g["p"]
    out["holm"] = N.holm(ps)
    return out


def main(argv=None) -> int:
    argv = argv or sys.argv
    days_dir = argv[1] if len(argv) > 1 else os.path.join(ROOT, "data", "pc_days")
    nq = argv[2] if len(argv) > 2 else os.path.join(ROOT, "data", "NQ_5m.csv")
    E = N.load_entries()
    old = [e for e in N.load_entries(os.path.join(HERE, "entries_2021_25.json")) if e["day"] < "2025-11-01"]
    out = {"design": "research/night-1215/ofnew/DESIGN.md (31527b18)"}
    # 1) REAL order flow, in-sample smoke (every entry the cloud's day files cover)
    A = N.load_real(days_dir)
    real = [x for x in N.score(A, E) if any(x["f"].get(k) is not None for k in N.FEATS)]
    out["real_insample"] = table(real, f"real order flow, cloud day files ({len(real)} entries measured), IN-SAMPLE SMOKE ONLY")
    out["real_insample"]["first"] = min((x["day"] for x in real), default=None)
    out["real_insample"]["last"] = max((x["day"] for x in real), default=None)
    out["real_trades"] = [{"id": i, "bot": x["strat"], "day": x["day"], "R": x["R"],
                           **{k: x["f"].get(k) for k in N.FEATS}, **x["f"].get("raw", {})} for i, x in enumerate(real)]
    # 2) bar PROXY (BVC + even volume at price) on 2021-25 and the 2026 halves
    b = pd.read_csv(nq)
    P = N.proxy_from_bars(b.time.values, b.open.values, b.high.values, b.low.values, b.close.values, b.volume.values)
    px_new = N.score(P, E)
    px_old = N.score(P, old)
    out["proxy_2021_25"] = table(px_old, "bar proxy 2021-10..2025-10")
    out["proxy_2026_h1"] = table([x for x in px_new if x["day"] <= "2026-06-30"], "bar proxy 2025-11..2026-06 (the PC's out-of-sample span)")
    out["proxy_2026_h2"] = table([x for x in px_new if x["day"] >= "2026-07-01"], "bar proxy 2026-07..12")
    # proxy vs real agreement on the same entries
    pm = {(x["entry_t"], x["strat"]): x for x in px_new}
    ag = {}
    for f in N.FEATS:
        pr = [(x["f"][f], pm[(x["entry_t"], x["strat"])]["f"][f]) for x in real if (x["entry_t"], x["strat"]) in pm]
        pr = [p for p in pr if None not in p]
        ag[f] = {"n": len(pr), "agree": round(sum(1 for a, c in pr if a == c) / len(pr), 2) if pr else None}
    out["proxy_agreement"] = ag
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=str)
    for key in ("real_insample", "proxy_2021_25", "proxy_2026_h1", "proxy_2026_h2"):
        t = out[key]
        print(f"\n## {t['label']}")
        print("| test | measured | kept n/wk | all PF -> kept PF | all net $ -> kept net $ | $/month all -> kept | max DD all -> kept | skipped n, mean R | filter adds $ | p | Holm | eval pass% all -> kept |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for b in N.BOTS:
            for f in N.FEATS:
                c = t[f"{b}_{f}"]
                if not c["measured"]:
                    print(f"| {b} {f} | 0 | | | | | | | | | | |")
                    continue
                a, k, s = c["all"], c["kept"], c["skipped"]
                ev = f"{c['eval_all']['pass']} -> {c['eval_kept']['pass']}" if "eval_all" in c else ""
                print(f"| {b} {f} | {c['measured']} | {k.get('n', 0)} / {k.get('per_week', '-')} | {a.get('pf')} -> {k.get('pf')} | "
                      f"{a.get('net')} -> {k.get('net')} | {a.get('per_month')} -> {k.get('per_month')} | {a.get('maxdd')} -> {k.get('maxdd')} | "
                      f"{s.get('n', 0)}, {s.get('meanR')} | {c['adds_usd']:+} | {c['p']} | {t['holm'].get(f'{b}_{f}')} | {ev} |")
    print("\nproxy agreement with real flow:", json.dumps(out["proxy_agreement"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
