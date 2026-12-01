"""Missed-trade audit, 2026-11-01 .. 2026-12-01 (research only: never trades, never touches a live file).

    python -X utf8 research/missed-audit-2026-12-01/audit.py      # -> rows.json next to this file + the table by cause

1. tools/money_audit.audit(): the backtest twins (LIT = engine/lit.run_x live params, ATLAS = engine/second.run 3 members) on
   data/NQ_1m / NQ_5m (end 2026-11-27 13:14 ET) x every lane, with the lanes' own sizing, lined up against the live rows
   (trades.json, data/pc_days day folders when present, the PC's status post rebuilt from evidence_pc_post_2026-12-01.json).
2. Nov 30 / Dec 1 are past the cloud bars: their twin trades come from the PC's own records (model_state, paper twin row,
   the live rows of the lanes that did trade) and the PC's 5m chart post (mnq_5m_pc_chart_2026-11-30_12-01.csv) for the
   exits / one-position checks. Each such row says so.
3. Every row gets one cause bucket (CAUSES) and $ = live minus the lane's twin at the lane's size (minus = money left).
"""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
FROM = "2026-11-01"
EV = json.load(open(os.path.join(HERE, "evidence_pc_post_2026-12-01.json"), encoding="utf-8"))
ID = {"Zlarior 50K": "mffu50k_eval", "Zlarior 25K #2": "b25k_2", "Rapid EOD 25K": "rapid", "ATLAS funded 25K": "atlas"}
KEYS = ["entry_t", "exit_t", "dir", "qty", "entry", "stop", "target", "exit", "usd", "r"]


def feed_from_evidence() -> dict:
    """The parts of the PC's 12-01 09:25 ET status post money_audit reads (at, mf, brd, board.trades)."""
    return {"at": {"a": [{"id": ID[n], "tr": [[t[k] for k in KEYS] for t in rows]} for n, rows in EV["at"].items()]},
            "mf": {"a": [{"id": ID[n], "bd": bd} for n, bd in EV["mf_best_day"].items() if bd]},
            "brd": {"ev": EV["events"]}, "board": {"trades": EV["board_trades"]}}


# cause buckets (the brief's list) -> (legitimate?, fix, fixed already?)
CAUSES = {
    "bot stopped (PC off)": (False, "report task + hang guard + Telegram /status + hands-free restart (Nov 16-26)", "yes"),
    "stuck record (torn NinjaTrader state -> STARTUP DISARMED)": (
        False, "day-moneyaudit-bot: ninjatrader._flat_by_account_row clears the hold from NinjaTrader's account row + live_guard push",
        "yes (proved Dec 1: ATLAS funded + 25K #2 took the 03:00 EMA)"),
    "stuck record (owner's hand close not booked)": (
        False, "day-handclose (Nov 30, on the PC since 16:00 Nov 30) books a hand close; day-handclose-cancel(-rt) (today) covers "
               "NinjaTrader's Close button, which cancels the OCO legs first and fell into the 'bracket leg lost' path",
        "partly: the Close-button case still sticks on the PC until day-handclose-cancel lands"),
    "not armed": (False, "auto-resume / START prints 'Auto-resume ON'; Telegram /resume (hands-free)", "yes"),
    "sizing 0 by rule": (True, "-", "-"),
    "one position by rule (the account's twin held a trade too)": (True, "-", "-"),
    "traded": (True, "-", "-"),
}


def bucket(r) -> str:
    c = str(r.get("cause") or "")
    if r["kind"] in ("IDENTICAL", "SLIPPED", "SIZE", "TRADED"):
        return "traded"
    if r["kind"] == "BY DESIGN":
        return "sizing 0 by rule"
    if "PC bot off" in c:
        return "bot stopped (PC off)"
    if "STARTUP DISARMED" in c:
        return "stuck record (torn NinjaTrader state -> STARTUP DISARMED)"
    if "not armed" in c:
        return "not armed"
    return c


def fix_rows(rows):
    """The overrides the evidence pins (each one says why)."""
    out = []
    for r in rows:
        if r["day"] < FROM or r["kind"] in ("NOT LIVE", "PC ONLY"):
            continue
        if r["acct"] == "atlas25" and r["day"] >= "2026-11-20" and r.get("size_estimate"):
            q = 1                                   # funded 40% sizing: 1 micro on every funded trade since Nov 20 (Nov 20, Dec 1)
            r.update(lane_qty=q, twin_usd=round(r["twin_usd"] / r["lane_qty"] * q, 2) if r.get("lane_qty") else 0.0,
                     lane_size_why=["funded: 1 micro (live size on Nov 20 and Dec 1; test_atlas_miss: the funded 40% sizing)"])
            if r["kind"] == "MISSED":
                r["gap_usd"] = -r["twin_usd"]
        if r["day"] == "2026-11-27" and r["lane"] == "ATLAS combo" and r["acct"] == "z50k":
            r.update(kind="IDENTICAL", cause="live = the lane's twin", gap_usd=0.0, live_qty=1, live_usd=304.1,
                     live_src="data/pc_days/2026-11-27 (main) in research/moneyaudit/AUDIT.json of Nov 28; PC post mf best day 11-27 +$304")
        if r["day"] == "2026-11-30" and r["lane"] == "ATLAS combo":
            r.update(kind="BY RULE", cause="one position by rule (the account's twin held a trade too)", gap_usd=0.0,
                     evidence="LIT's 02:10 SHORT on this account was open in the twin until its 12:50-12:54 stop (PC chart: 12:50 high "
                              "27,193.5 > stop 27,166.75); combo = first_in, one position. In reality the owner had closed it by hand "
                              "(50K ~08:25, 25K #2 ~10:05) and the bot still counted it: the same skip either way.")
        if r["day"] == "2026-11-30" and r["acct"] == "atlas25":
            r.update(cause="stuck record (owner's hand close not booked)",
                     evidence="the PC's paper ATLAS twin was flat and took the 11:25 S/R SHORT (qty 3, -1.017R); the Rapid's ATLAS lane "
                              "took it (1 micro, -$140.40); account B still held the 02:10 SHORT the owner closed by hand ~10:05 "
                              "(STATE 11-30: +$180), booked only at 12:54. Not proved: the PC's 11-30 gaps.json (not pulled yet) "
                              "names the hold.")
        out.append(r)
    return out


def pc_record_rows():
    """Nov 30 / Dec 1 twin trades the cloud bars do not reach, from the PC's own records."""
    at = EV["at"]
    R = []

    def row(day, when, lane, acct, account, member, side, twin_exit, twin_r, q, twin_usd, kind, cause, ev, live_q=None, live_usd=None):
        R.append({"lane": lane, "acct": acct, "account": account, "day": day, "when": when, "member": member, "side": side,
                  "twin_exit": twin_exit, "twin_r": twin_r, "lane_qty": q, "twin_usd": twin_usd, "kind": kind, "cause": cause,
                  "evidence": ev, "live_qty": live_q, "live_usd": live_usd,
                  "gap_usd": 0.0 if kind != "MISSED" else round(-(twin_usd or 0.0), 2), "src": "PC records (bars past data/)"})
    z = at["Zlarior 50K"][0]
    # LIT SHORT Mon 11-30 02:10: stop 27,166.75 hit 12:50-12:54 (chart), the bot's own exit 12:54 STOP -1.01R
    row("2026-11-30", "Mon Nov 30 02:10", "LIT", "z50k", "Zlarior 50K", "LIT", "SHORT", "STOP", -1.01, 3, z["usd"], "TRADED",
        "traded", "PC 'at' row: 3 MNQ, entry 27,126.25. The owner closed it by hand ~08:25 (~+$900, STATE 11-30); the bot booked "
        "-$245.70 at the stop at 12:54 (hand close not booked: day-handclose landed that afternoon)", 3, z["usd"])
    b = at["Zlarior 25K #2"][0]
    row("2026-11-30", "Mon Nov 30 02:10", "LIT", "z25k2", "Zlarior 25K #2", "LIT", "SHORT", "STOP", -1.01, 1, b["usd"], "TRADED",
        "traded", "PC 'at' row: 1 MNQ; owner closed by hand ~10:05, bot booked -$81.90 at 12:54", 1, b["usd"])
    row("2026-11-30", "Mon Nov 30 02:10", "LIT", "rapid25k", "Rapid EOD 25K (LIT lane)", "LIT", "SHORT", "STOP", -1.01, 0, 0.0,
        "BY RULE", "sizing 0 by rule", "Rapid's 30% best-day guard: target 317 pts = $632 a micro > the $427 day cap "
        "(engine/rapid.best_day_cap; lit_bank off) -> 0 micros")
    # ATLAS EMA LONG Tue 12-01 03:00: every lane that should trade it did; still open in the twin at 09:25 ET
    for acct, name, q in (("atlas25", "ATLAS funded 25K", 1), ("z50k", "Zlarior 50K (ATLAS combo)", 2), ("z25k2", "Zlarior 25K #2 (ATLAS combo)", 1)):
        row("2026-12-01", "Tue Dec 01 03:00", "ATLAS" if acct == "atlas25" else "ATLAS combo", acct, name, "EMA", "LONG", "OPEN", None, q,
            None, "TRADED", "traded", f"PC 'at' + Board combo_trade: {q} MNQ at 27,176.25. The owner closed it by NinjaTrader's Close "
            "(NinjaTrader flat, realized today: 50K +$662, ATLAS funded +$333, 25K #2 +$335 = +$1,330); the bot still shows it OPEN "
            "(Close cancels the OCO legs first -> 'bracket leg lost' path, not the hand-close sync: day-handclose-cancel)", q, None)
    row("2026-12-01", "Tue Dec 01 03:00", "ATLAS", "rapid25k", "Rapid EOD 25K (ATLAS lane)", "EMA", "LONG", "OPEN", None, 0, 0.0,
        "BY RULE", "sizing 0 by rule", "PC post abl: Rapid 'size 0 ($250 risk (min $250, 30% of the $853 room, the day l...'")
    # LIT LONG Tue 12-01 09:04: STOP -1.02R ($-306 at 3 MNQ = model_state)
    rp = [t for t in at["Rapid EOD 25K"] if t["entry_t"] == 1796133840][0]
    row("2026-12-01", "Tue Dec 01 09:04", "LIT", "rapid25k", "Rapid EOD 25K (LIT lane)", "LIT", "LONG", "STOP", -1.02, 1, rp["usd"],
        "TRADED", "traded", "PC 'at' row: 1 MNQ 27,242.25 -> stop 09:11, -$101.90", 1, rp["usd"])
    for acct, name, q, usd in (("z50k", "Zlarior 50K", 3, -306.0), ("z25k2", "Zlarior 25K #2", 1, rp["usd"])):
        row("2026-12-01", "Tue Dec 01 09:04", "LIT", acct, name, "LIT", "LONG", "STOP", -1.02, q, usd, "BY RULE",
            "one position by rule (the account's twin held a trade too)",
            "the ATLAS EMA combo (03:00) was still open in the twin at 09:04 (PC chart: lows after the stop moved to 27,177.5 stay "
            ">= 27,181.25 to 09:10, target 27,456.5 not reached); first_in keeps the account. In reality the account was flat (the "
            "owner's Close, ~06:00-08:05) and the bot still counted the EMA: the same skip either way. model_state: 'LIT: done for "
            "today (STOP -1.02R, $-306)'")
    return R


def main():
    from tools import money_audit as MA
    A = MA.audit(feed_from_evidence())
    rows = fix_rows(A["rows"])
    seen = {(r["day"], r["when"], r["acct"], r["lane"]) for r in rows}
    for r in pc_record_rows():
        if (r["day"], r["when"], r["acct"], r["lane"]) not in seen:
            rows.append(r)
    for r in rows:
        r["bucket"] = bucket(r) if r["kind"] != "BY RULE" else r["cause"]
    rows.sort(key=lambda r: (r["day"], r["when"], r["lane"], r["acct"]))
    by = collections.defaultdict(lambda: {"n": 0, "lost": 0.0, "dodged": 0.0, "net": 0.0})
    for r in rows:
        b = by[r["bucket"]]
        b["n"] += 1
        g = float(r.get("gap_usd") or 0.0) if r["kind"] == "MISSED" else 0.0
        b["net"] += g
        b["lost" if g < 0 else "dodged"] += g
    res = {"from": FROM, "to": "2026-12-01", "bars_to": A["bars_to"], "pc_days": [d for d in A["pc_days"] if d >= FROM],
           "rows": rows, "by_cause": {k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in by.items()},
           "causes": {k: {"legit": v[0], "fix": v[1], "fixed": v[2]} for k, v in CAUSES.items()}}
    with open(os.path.join(HERE, "rows.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    for r in rows:
        print(f"{r['when']:17s} {r['lane']:11s} {r['account'][:30]:30s} {str(r['member']):4s} {r['side']:5s} {str(r['twin_exit']):7s} "
              f"q{r.get('lane_qty')} twin ${r.get('twin_usd')} | live q{r.get('live_qty')} ${r.get('live_usd')} | {r['kind']:9s} "
              f"{float(r.get('gap_usd') or 0):+8.2f} {r['bucket']}")
    print("\ncause / rows / lost / dodged / net (live - twin)")
    for k, v in sorted(by.items(), key=lambda kv: kv[1]["lost"]):
        print(f"  {k[:70]:70s} {v['n']:3d} {v['lost']:+9.2f} {v['dodged']:+9.2f} {v['net']:+9.2f}")


if __name__ == "__main__":
    main()
