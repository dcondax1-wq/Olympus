"""Grade the TWINS hub: was the analog call for a past day's LIT / ATLAS trades right?

    python -X utf8 tools/hubs/grade_twins.py [YYYY-MM-DD]     (default: the latest day with a backtest trade)
    from tools.hubs.grade_twins import grade; grade("2026-11-30")

For every trade that day the twins call is rebuilt from trades that exited before it (the same call the hub would have
shown), then checked against what the trade did. Call = 'better' or 'worse than a typical trade of this bot'.
Read-only; returns {"day", "graded", "right", "naive_right", "rows": [...]}.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.hubs import twins as TW  # noqa: E402


def grade(day: str | None = None, mem=None) -> dict:
    mem = TW.memory() if mem is None else mem
    if day is None:
        day = max(t["day"] for t in mem)
    rows = []
    for t in mem:
        if t["day"] != day:
            continue
        tw = TW.twins_for(t, mem=mem)
        if not tw.get("ok"):
            rows.append({"bot": t["bot"], "member": t["member"], "graded": False, "why": tw.get("why")})
            continue
        s = tw["summary"]
        call = "better" if s["mean_r"] > s["base_mean_r"] else "worse"
        was = "better" if t["R"] > s["base_mean_r"] else "worse"
        rows.append({"bot": t["bot"], "member": t["member"], "graded": True, "call": call, "twin_r": s["mean_r"],
                     "twin_win": s["win"], "typical_r": s["base_mean_r"], "actual_r": t["R"], "exit": t["exit_kind"],
                     "right": call == was, "naive_right": was == "worse"})
    g = [r for r in rows if r["graded"]]
    return {"day": day, "graded": len(g), "right": sum(r["right"] for r in g),
            "naive_right": sum(r["naive_right"] for r in g), "rows": rows}


if __name__ == "__main__":
    print(json.dumps(grade(sys.argv[1] if len(sys.argv) > 1 else None), indent=1))
