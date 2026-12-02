"""GRADE the order-flow brain on one day (lane `orderflow`, 2026-12-02): how did the calls do once the day happened?

Two kinds of calls, both made with data available BEFORE they are graded:
  * intraday pattern calls (tools/hubs/of_brain.py P1..P6c, walk-forward thresholds): hit = the close 60 min later moved the
    called way; compared with the same-hour drift of that day (the naive baseline);
  * next-session reads made from the PREVIOUS RTH session: N1 a poor (unfinished) high / low gets traded through, N2 the prior
    POC is touched, N3 the session closes in the direction of the prior RTH delta.

    python -X utf8 tools/hubs/grade_orderflow.py [DAY]        # default: the newest graded-able day; prints JSON
Library: grade(day, D=None, cache=None) -> dict. Read-only; no account, no trade.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import of_brain as B  # noqa: E402


def next_reads(prev: dict) -> list:
    """The next-session calls a reader makes from one RTH session (prev = of_brain.session_read)."""
    out = []
    if prev.get("poor_high"):
        out.append({"id": "N1", "what": "poor high %.2f gets traded through" % prev["hi"], "px": prev["hi"], "side": "hi"})
    if prev.get("poor_low"):
        out.append({"id": "N1", "what": "poor low %.2f gets traded through" % prev["lo"], "px": prev["lo"], "side": "lo"})
    out.append({"id": "N2", "what": "prior POC %.2f gets touched" % prev["poc"], "px": prev["poc"], "side": "poc"})
    if prev["delta"] != 0:
        d = 1 if prev["delta"] > 0 else -1
        out.append({"id": "N3", "what": "session closes %s (prior RTH delta %+d)" % ("up" if d > 0 else "down", prev["delta"]), "d": d})
    return out


def score_next(call: dict, nxt: dict) -> bool:
    if call["id"] == "N1":
        return nxt["hi"] >= call["px"] + B.TICK if call["side"] == "hi" else nxt["lo"] <= call["px"] - B.TICK
    if call["id"] == "N2":
        return nxt["lo"] <= call["px"] <= nxt["hi"]
    if call["id"] == "N3":
        return (nxt["close"] - nxt["open"]) * call["d"] > 0
    return False


def baselines_next(prev: dict, nxt: dict) -> dict:
    """Naive versions: N1 = ANY RTH extreme traded through (both, averaged), N2 = prior midpoint touched, N3 = coin flip."""
    hi = nxt["hi"] >= prev["hi"] + B.TICK
    lo = nxt["lo"] <= prev["lo"] - B.TICK
    mid = (prev["hi"] + prev["lo"]) / 2
    return {"N1": (hi + lo) / 2, "N2": float(nxt["lo"] <= mid <= nxt["hi"]), "N3": 0.5}


def grade(day: str, D: dict | None = None, cache: dict | None = None) -> dict:
    """Score the calls for `day`. cache = {"calls", "F"} from of_brain.detect to grade many days at once."""
    if D is None:
        D = B.load()
    if cache is None:
        calls, F, _ = B.detect(D, upto=day)
    else:
        calls, F = cache["calls"], cache["F"]
    days = B.signal_days(F)
    out = {"day": day, "intraday": [], "next": []}
    if day not in days:
        out["note"] = "no full RTH session recorded for this day"
        return out
    c = calls[(calls.day == day) & calls.f60.notna()] if len(calls) else calls
    w = F[(F.day == day) & (F["mod"] >= B.SIG_FROM) & (F["mod"] <= B.SIG_TO) & F.f60.notna()]
    up = w.groupby("hour").f60.apply(lambda x: (x > 0).mean())
    dn = w.groupby("hour").f60.apply(lambda x: (x < 0).mean())
    for r in c.itertuples():
        out["intraday"].append({"pat": r.pat, "d": int(r.d), "et": "%02d:%02d" % divmod(int(r.mod), 60), "px": round(float(r.px), 2),
                                "f60": round(float(r.f60), 2), "hit": bool(r.f60 > 0),
                                "base": round(float((up if r.d > 0 else dn).get(r.hour, 0.5)), 3)})
    k = days.index(day)
    if k > 0:
        prev, nxt = B.session_read(D, days[k - 1]), B.session_read(D, day)
        if prev and nxt:
            bl = baselines_next(prev, nxt)
            for call in next_reads(prev):
                out["next"].append({"id": call["id"], "what": call["what"], "from": days[k - 1], "hit": bool(score_next(call, nxt)),
                                    "base": bl[call["id"]]})
    ii = out["intraday"]
    out["hits"] = sum(x["hit"] for x in ii) + sum(x["hit"] for x in out["next"])
    out["tries"] = len(ii) + len(out["next"])
    out["base_hits"] = round(sum(x["base"] for x in ii) + sum(x["base"] for x in out["next"]), 2)
    return out


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    D = B.load()
    calls, F, _ = B.detect(D)
    days = B.signal_days(F)
    day = argv[0] if argv else days[-1]
    print(json.dumps(grade(day, D, {"calls": calls, "F": F}), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
