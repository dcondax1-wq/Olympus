"""Grade the news hub's forecast for one past day: for every release that day, the p50 / p80 band of the max run
within 15 and 60 minutes that build_news would have stated BEFORE the day (prior same-kind releases only, prior ATR14),
against the run NQ actually made.

    python -X utf8 tools/hubs/grade_news.py 2026-11-06
    from tools.hubs.grade_news import grade; g = grade("2026-11-06")

Read-only; no look-ahead in the band (the bars after the day are only used to measure what happened).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.hubs.build_news import (LABEL, MIN_PRIOR, Bars, band, calendar, kind_stats, measure,  # noqa: E402
                                   primary_events, study)


def grade(day: str, bars: Bars | None = None) -> dict:
    """{"day", "events": [{time, kind, p50/p80 15 + 60, real 15 + 60, in50/in80 ...}], "hits", "tries"}."""
    bars = bars or Bars()
    d = dt.date.fromisoformat(day)
    past = [e for e in study(bars, day)["events"]]            # only releases before `day`
    todays = primary_events(calendar(d, d))
    atr = bars.atr(d)
    out, hits, tries = [], 0, 0
    for e in todays:
        k = e["kind"]
        prior = [x for x in past if x["kind"] == k]
        row = {"time": e["time"], "kind": k, "name": LABEL.get(k, k), "n_prior": len(prior)}
        m = measure(bars, day, e["time"])
        if m is None:
            row["note"] = "no bars for this release"
        elif len(prior) < MIN_PRIOR or not atr:
            row["note"] = "no band stated (fewer than 8 past releases of this kind)"
        else:
            s = kind_stats(prior)
            for h in (15, 60):
                b50, b80 = band(s, h, atr)
                real = m.get(f"exc{h}")
                if real is None:
                    continue
                row[f"h{h}"] = {"p50": round(b50, 1), "p80": round(b80, 1), "real": round(real, 1),
                                "in50": real <= b50, "in80": real <= b80}
                tries += 1
                hits += real <= b80
            row["first5"] = round(m.get("mv5", 0.0), 1)
            row["cont"] = m.get("cont")
        out.append(row)
    return {"day": day, "atr14": round(atr, 1) if atr else None, "events": out, "hits": hits, "tries": tries,
            "what": "p80 band of the max run (15 + 60 min) held / bands graded"}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    day = argv[0] if argv else (dt.date.today() - dt.timedelta(days=1)).isoformat()
    print(json.dumps(grade(day), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
