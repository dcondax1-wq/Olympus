"""NEWS HUB (brain-news 2026-12-02, team "Market Brain" hub id `news`): tools/hubs/build_news.py -> tools/web_public/nq/hubs/news.json
and tools/hubs/grade_news.py (grades one past day).

  a. contract: id / title / asof / headline / today[k,v,why] / stats[k,v,n] / score{hits,tries,what} / src / method, <= 40 KB,
     no account ids / emails, finite numbers only, deterministic (two builds at one as-of are identical)
  b. no look-ahead: a build at an as-of moment reads no bar at or after it, and no event on or after its day enters the study
  c. honesty: the walk-forward p80 band of the 60-min run holds 70-90% of releases, the p50 band 40-65%; the hub says plainly that
     surprise data is missing and direction is not forecast; LIT's "no news pause" is stated
  d. grade_news: a past NFP day is graded with the band built only from earlier releases, equal to the walk-forward band
Run: python -X utf8 -m tests.test_hub_news
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.hubs import build_news as B  # noqa: E402
from tools.hubs.grade_news import grade  # noqa: E402

RESULTS = []
ASOF = "2026-12-02T12:15"


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:600]))


def _finite(o):
    if isinstance(o, float):
        return math.isfinite(o)
    if isinstance(o, dict):
        return all(_finite(v) for v in o.values())
    if isinstance(o, list):
        return all(_finite(v) for v in o)
    return True


def main() -> int:
    hub = B.build(ASOF)
    txt = json.dumps(hub, ensure_ascii=False, allow_nan=False)
    # a. contract
    check("a1 id / src", hub["id"] == "news" and hub["src"] == "tools/hubs/build_news.py")
    for k in ("title", "asof", "headline", "method"):
        check(f"a2 {k} is a non-empty string", isinstance(hub.get(k), str) and hub[k].strip(), hub.get(k))
    check("a3 today rows k/v/why", hub["today"] and all({"k", "v", "why"} <= set(t) for t in hub["today"]), hub["today"][:2])
    check("a4 stats rows k/v/n", hub["stats"] and all({"k", "v", "n"} <= set(s) and isinstance(s["n"], int) for s in hub["stats"]))
    sc = hub["score"]
    check("a5 score hits <= tries, tries > 100", 0 <= sc["hits"] <= sc["tries"] and sc["tries"] > 100 and sc["what"], sc)
    check("a6 <= 40 KB", len(txt.encode()) <= 40_000, len(txt))
    check("a7 no emails / long digit ids", not re.search(r"@[a-z0-9-]+\.[a-z]", txt, re.I) and not re.search(r"\b\d{7,}\b", txt))
    check("a8 finite numbers", _finite(hub))
    check("a9 deterministic", json.dumps(B.build(ASOF), sort_keys=True) == json.dumps(hub, sort_keys=True))
    check("a10 next 5 trading days hold NFP Fri 12-04", any(e["kind"] == "nfp" and e["date"] == "2026-12-04" for e in hub["next"]), hub["next"])
    check("a11 headline leads with the big one", "NFP" in hub["headline"] and "$" in hub["headline"], hub["headline"])

    # b. no look-ahead
    bars = B.Bars(asof_ts=B._ts("2026-11-06", "08:00"))
    check("b1 bars stop before the as-of", bars.t5.max() < B._ts("2026-11-06", "08:00") and (not len(bars.t1) or bars.t1.max() < B._ts("2026-11-06", "08:00")))
    st = B.study(bars, "2026-11-06")
    check("b2 no event on / after the as-of day", st["events"] and max(e["date"] for e in st["events"]) < "2026-11-06")
    check("b3 the as-of day's NFP is not measurable from cut bars", B.measure(bars, "2026-11-06", "08:30") is None)

    # c. honesty + calibration
    by = sc["by_h"]["60"]
    p80, p50 = by["in80"] / by["n"], by["in50"] / by["n"]
    check("c1 p80 band holds 70-90% out of sample", 0.70 <= p80 <= 0.90, p80)
    check("c2 p50 band holds 40-65% out of sample", 0.40 <= p50 <= 0.65, p50)
    check("c3 naive plain-day p80 holds far less", by["naive80"] / by["naive_n"] < p80 - 0.15, by)
    check("c4 surprise gap said", any("Surprise" in s["k"] for s in hub["stats"]) and "direction" in hub["score"]["what"].lower())
    check("c5 LIT no news pause stated", "LIT does not pause" in hub["bot_window"])
    check("c6 trade split costs in", any("LIT backtest on high-impact days" in s["k"] for s in hub["stats"]))

    # d. grade
    full = B.Bars()
    g = grade("2026-11-06", full)
    nfp = [e for e in g["events"] if e["kind"] == "nfp"]
    check("d1 graded the NFP", nfp and "h60" in nfp[0], g)
    st2 = B.study(full, "2026-11-07")
    wf = [r for r in B.walk_forward(st2["events"], st2["base"], 60) if r["date"] == "2026-11-06" and r["kind"] == "nfp"]
    check("d2 grade band = walk-forward band", nfp and wf and abs(nfp[0]["h60"]["p80"] - wf[0]["p80"]) < 0.2, (nfp, wf))
    check("d3 hits <= tries", 0 <= g["hits"] <= g["tries"])

    bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - bad}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
