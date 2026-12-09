"""day-ofcont 2026-12-09: the pre-registered continuation pack (engine/of_cont.py, DESIGN.md) on the cloud's 53 order-flow days.
IN-SAMPLE SMOKE TEST ONLY (~44 RTH sessions, the same days every earlier order-flow lead was found on): no verdict here.

    python -X utf8 research/ofcont-2026-12-09/run.py <days_dir>     # days_dir = <day>/of/NQ_bars5m.csv.gz (branch of-days)
Writes research/ofcont-2026-12-09/results.json.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from engine import of_candidates as C  # noqa: E402
from engine import of_cont as O  # noqa: E402

SPLIT = "2026-10-27"       # first / second half of the 53 days (as research/handoff/2026-12-07/of)


def main(days_dir: str) -> dict:
    S = C.sessions(C.load_bars(days_dir))
    per = {s["date"]: O.day(s) for s in S}
    dates = sorted(per)
    n = len(dates)
    out = {"sessions": n, "first": dates[0], "last": dates[-1], "label": "IN-SAMPLE smoke test (53 days), not a verdict", "rows": {}}
    for k in O.CANDS:
        tw = O.TWIN[k]
        ca = [per[d][k] for d in dates if per[d].get(k)]
        twt = [per[d][tw] for d in dates if per[d].get(tw)]
        ag = [per[d][tw] for d in dates if per[d].get(tw) and not per[d].get(k)]
        a1 = [t for t in ca if t["date"] < SPLIT]
        a2 = [t for t in ca if t["date"] >= SPLIT]
        out["rows"][k] = {"cand": O.stats(ca, n), "twin": O.stats(twt, n), "against": O.stats(ag, n),
                          "halves_53": [round(sum(t["usd"] for t in a1)), round(sum(t["usd"] for t in a2))],
                          "placebo_p": O.placebo([t["R"] for t in ca], [t["R"] for t in twt]),
                          "trades": [{x: t[x] for x in ("date", "dir", "entry", "stop", "risk_pts", "exit", "usd", "R")} for t in ca]}
    return out


if __name__ == "__main__":
    r = main(sys.argv[1])
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(r, fh, indent=1, default=float)
    for k, x in r["rows"].items():
        c, t, a = x["cand"], x["twin"], x["against"]
        print(f"{k}: {c['n']} tr {c.get('tpw')}/wk PF {c['pf']} ${c['net']} ${c.get('per_month')}/mo DD {c.get('max_dd')} win {c.get('win')} "
              f"meanR {c['mean_R']} | twin {t['n']} PF {t['pf']} ${t['net']} meanR {t['mean_R']} | against {a['n']} ${a['net']} "
              f"meanR {a['mean_R']} | halves {x['halves_53']} | placebo p {x['placebo_p']}")
