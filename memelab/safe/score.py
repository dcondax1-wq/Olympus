"""Facts in, danger points and plain reasons out. The same sums as score.js (memelab/tests/test_safe.py proves it). All numbers live in rules.json.

score(facts) -> {score, points (red flags only, no doubt), level, say, flagged, reasons: [{id, group, points, text}], passed: [label], unchecked: [label], checked, total}
A fact that is missing or null was NOT checked: it adds doubt points and is listed, it never counts as passed.
"""
from __future__ import annotations

import json
import math
import os

RULES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules.json")


def rules():
    with open(RULES_PATH, encoding="utf-8") as f:
        return json.load(f)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _known(v, tiers):
    return isinstance(v, bool) if tiers[0]["op"] == "is" else _num(v)


def _hit(v, t):
    return v is t["v"] if t["op"] == "is" else v >= t["v"] if t["op"] == "gte" else v < t["v"]


def _fill(say, v):
    if not _num(v):
        return say
    whole = "{:,}".format(math.floor(v + 0.5))
    return say.replace("{$}", "$" + whole).replace("{v}", whole)


def score(facts, r=None):
    r = r or rules()
    reasons, passed, unchecked, total, doubt = [], [], [], 0, 0
    for rule in r["rules"]:
        v = facts.get(rule["fact"])
        if not _known(v, rule["tiers"]):
            unchecked.append(rule["label"])
            doubt += r["doubt"].get(rule["fact"], 0)
            continue
        t = next((t for t in rule["tiers"] if _hit(v, t)), None)
        if t is None:
            passed.append(rule["label"])
        else:
            total += t["points"]
            reasons.append({"id": rule["id"], "group": rule["group"], "points": t["points"], "text": _fill(t["say"], v)})
    reasons.sort(key=lambda x: -x["points"])                    # stable: ties keep the order of the rules
    s = min(r["cap"], total + min(r["doubt_cap"], doubt))        # not knowing alone can never reach "high danger"
    level = next(x for x in r["levels"] if s >= x["at"])
    unknown = [k for k in r["doubt"] if not _known(facts.get(k), next(x["tiers"] for x in r["rules"] if x["fact"] == k))]
    thin = len(unknown)
    blind = level["id"] == "none" and "cannot_sell" in unknown      # nobody tested a sale: "no red flag found" would be too kind
    if s < r["flag_at"] and (blind or thin >= r["thin"]["unchecked"]):
        level = r["thin"]
    out = {"score": s, "level": level["id"], "say": level["say"], "flagged": s >= r["flag_at"], "points": total, "reasons": reasons, "passed": passed, "unchecked": unchecked,
           "checked": len(r["rules"]) - len(unchecked), "total": len(r["rules"]), "doubt": ""}
    if unchecked:
        out["doubt"] = r["doubt_say"].replace("{names}", ", ".join(unchecked).lower())
    return out
