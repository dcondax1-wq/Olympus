"""tools/missed_ledger.py without data or network: the cause words, the live match (side, lane, combo), the stored day-folder audits,
the sums by cause / week, and the dashboard card carries no ids.
    python -X utf8 -m tests.test_missed_ledger
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import missed_ledger as L  # noqa: E402

FAILS = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
    if not ok:
        FAILS.append(name)


# ---- cause words
check("late hold words", L.classify("[ATLAS] late: this 5m open was first checked 61 s after it (max 45 s): not probed") == "late_hold")
check("refused = platform bug", L.classify("order refused (account Name bug, fixed Oct 27)") == "platform_bug")
check("PC off", L.classify("PC BOT OFF: no uptime sample from Nov 9") == "pc_off")
check("frozen = PC off", L.classify("PC bot FROZE (the server hung)") == "pc_off")
check("not armed", L.classify("bot re-set up and re-armed by hand") == "not_armed")
check("one position = rule", L.classify("ONE POSITION (rule): the combo trade was still open") == "rule_block")
check("feed stale = data gap", L.classify("feed stale 140 s") == "data_gap")
check("nothing = unknown", L.classify("no live row") == "unknown")
check("week = Monday", L.week_of("2026-12-10") == "2026-12-07" and L.week_of("2026-12-07") == "2026-12-07")

# ---- the live match
R = {"acct": "z50k", "entry_t": 10_000, "side": "LONG", "day": "2026-12-01", "when": "Tue Dec 01 09:04", "lane": "LIT",
     "kind": "MISSED", "cause": "no live row (cause not in the data we have)", "evidence": ""}
lv = [{"acct": "z50k", "bot": "LIT", "entry_t": 10_120, "dir": 1, "q": 2, "usd": 50.0, "src": "trades.json", "k": "TARGET"}]
st = L.judge(R, "LIT", lv, [], {}, "2026-12-09")
check("same lane, side, 2 min later = taken", st[0] == "taken" and st[3] == 50.0, st)
st = L.judge(R, "LIT", [{**lv[0], "dir": -1}], [], {}, "2026-12-09")
check("other side = not taken", st[0] != "taken", st)
st = L.judge(R, "LIT", [{**lv[0], "bot": "ATLAS"}], [], {}, "2026-12-09")
check("an ATLAS trade does not count for LIT", st[0] != "taken", st)
st = L.judge(R, "LIT", [{**lv[0], "entry_t": 10_000 + 3600}], [], {}, "2026-12-09")
check("an hour later is not a match -> unknown (honest default)", st[:2] == ("missed", "unknown"), st)
st = L.judge(R, "LIT", [], [], {}, "2026-11-30")
check("after the newest live ledger = unseen, not a miss", st[1] == "unseen", st)
st = L.judge(R, "LIT", [], [(10_030, "LIT seen 95 s after its 1m fill bar opened (limit 90 s) - not chasing")], {}, "2026-12-09")
check("the PC's own late line -> late_hold", st[1] == "late_hold", st)
stored = {("z50k", "2026-12-01", "09:04"): ("by_rule", "rule_block", "ONE POSITION (rule)", None)}
st = L.judge(R, "LIT", [], [], stored, "2026-12-09")
check("a stored day-folder audit wins over unknown", st[:2] == ("by_rule", "rule_block"), st)
st = L.judge({**R, "cause": "PC bot off", "evidence": "PC BOT OFF Nov 9-15"}, "LIT", [], [], {}, "2026-12-09")
check("money_audit's PC-off window -> pc_off", st[1] == "pc_off", st)
st = L.judge({**R, "kind": "NOT LIVE", "evidence": "no ATLAS row before Nov 6"}, "ATLAS", [], [], {}, "2026-12-09")
check("lane not live yet", st[1] == "not_live_yet", st)

# ---- sums
rows = [
    {"main": True, "week": "2026-11-09", "day": "2026-11-10", "status": "missed", "cause": "pc_off", "missed_usd": -300.0, "rule_usd": 0.0,
     "evidence": ""},
    {"main": True, "week": "2026-11-23", "day": "2026-11-27", "status": "missed", "cause": "platform_bug", "missed_usd": 302.0,
     "rule_usd": 0.0, "evidence": ""},
    {"main": True, "week": "2026-11-30", "day": "2026-12-01", "status": "by_rule", "cause": "rule_block", "missed_usd": 0.0,
     "rule_usd": -100.0, "evidence": ""},
    {"main": True, "week": "2026-11-30", "day": "2026-12-02", "status": "taken", "cause": None, "missed_usd": 0.0, "rule_usd": 0.0,
     "live_usd": 600.0, "slip_usd": -20.0, "evidence": "live row"},
    {"main": False, "week": "2026-11-30", "day": "2026-12-04", "status": "taken", "cause": None, "missed_usd": 0.0, "rule_usd": 0.0,
     "live_usd": 20.0, "slip_usd": -270.0, "evidence": "live row: exit HAND CLOSE"},
]
S = L.summarize(rows, "2026-12-11")
m = S["main"]
check("real misses: net / left / dodged (rule blocks are not misses)",
      (m["real_miss_usd"], m["left_on_table"], m["dodged"]) == (2.0, 302.0, -300.0), m)
check("by cause n + $", m["by_cause"]["pc_off"]["n"] == 1 and m["by_cause"]["rule_block"]["usd"] == -100.0, m["by_cause"])
check("every week listed, also empty ones", list(S["weeks"])[0] == "2026-10-19" and S["weeks"]["2026-10-26"]["signals"] == 0
      and "2026-12-07" in S["weeks"], list(S["weeks"]))
check("hand close counted apart", S["taken_gap"].get("other lanes hand close / moved stop", {}).get("usd") == -270.0, S["taken_gap"])

# ---- the card: no ids, no evidence text
R2 = {"made": "x", "since": L.SINCE, "bars_to": "2026-12-11", "live_ledger_to": "2026-12-09", **S,
      "rows": [{**r, "bot": "LIT", "member": "LIT", "lane": "LIT on the 50K", "when": "w", "side": "LONG", "twin_exit": "STOP",
                "twin_r": -1.0, "qty": 1, "twin_usd": -100.0, "evidence": "acct 123456 secret"} for r in rows]}
card = json.dumps(L.web_card(R2))
check("card carries no evidence text / ids", "123456" not in card and "evidence" not in card)

# ---- the stored file, if built
p = L.WEB
if os.path.exists(p):
    W = json.load(open(p, encoding="utf-8"))
    check("built card: signals = rows, taken <= signals", W["signals"] == len(W["rows"]) and W["taken"] <= W["signals"])
    txt = open(p, encoding="utf-8").read().lower()
    check("built card: no hidden lane, no e-mail", "blitz" not in txt and "@" not in txt)

print(f"\n{'ALL PASS' if not FAILS else f'{len(FAILS)} FAILED'}")
sys.exit(1 if FAILS else 0)
