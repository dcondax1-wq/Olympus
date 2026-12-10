"""Oversize risk brief (night-livegap round 2, 2026-12-10). READ ONLY RESEARCH: never trades, sizes or edits live code.

For every live trade on an EVAL account since Oct 19 whose size and real balance the evidence covers, the sizer the PC runs
is called on the account's REAL profit before the trade (NinjaTrader cash, reconstructed from the PC's own posts) and its real
room, and compared with the live micros. When live > rule-on-real, the bot sized from a book BELOW the real balance (the
"need" rule asks for more when it thinks less profit is banked; engine/broker_balance.cap_state caps the ROOM at the real
room but never the profit). The book range = the profits (same real room) at which the sizer gives the live micros.

    python -X utf8 research/aegis/livegap/sizing_brief.py      # prints the tables, writes sizing_brief.json next to it
Sizers (the live code, called as is): LIT 50K = engine/sizing.two_week_qty (live_model.json lit_sizing.two_week, 50K plan);
LIT 25K #2 = the same on engine/multi_account's mffu_builder_25k preset; ATLAS combo on the 50K / 25K #2 =
engine/combo50k.atlas_qty (account_b need size x atlas_size_factor eval 0.5, min 1); ATLAS's own 25K eval (Nov 6 / Nov 17,
before it passed) = engine/account_b.qty on builder25k. Funded and Rapid accounts are not "need" sized (room / $ caps only:
a book below the real balance makes them SMALLER), so they are out of scope.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from engine import account_b as AB     # noqa: E402
from engine import combo50k as CB      # noqa: E402
from engine import lit as L            # noqa: E402
from engine import multi_account as MA  # noqa: E402
from engine import sizing as S         # noqa: E402

LM = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8"))["lit_sizing"]
A50 = {"target": 3000.0, "mll": 2000.0, "lock": 100.0, "dll": 1000.0, "max_micros": 40, "scale": 1.0}
SPEC25 = MA.normalize({"id": "b25k_x", "name": "Builder 25K #2", "preset": "mffu_builder_25k", "mode": "two_week",
                       "eval_start": "2026-11-18", "adapter": "paper"})
LSZ25 = MA.sizing_cfg(LM, SPEC25)
A25 = LSZ25["two_week"]["acct"]
FLOOR_MLL = {"z50k": (2000.0, 100.0), "z25k2": (1000.0, 100.0), "atlas25": (1000.0, 100.0)}
AB_ATLAS = AB.normalize({"account": "atlas25", "plan": "builder25k", "eval_start": "2026-10-19",
                         "strategies": ["ema_lon_vix", "macd_sweep", "sr_nyreclaim"]}, lit_account=None)

# REAL profit (NinjaTrader cash - start) before each day's first trade, and the EOD peak so far (sets the trailing floor).
# Sources: the PC's posts. 50K: board 2026-11-24 $49,214; Nov 27 combo S/R +$304.10; Nov 30 hand close ~+$919 (= the 12-01
# post's NinjaTrader numbers back from Dec 1); Dec 1 NinjaTrader realized +$662 (12-01 09:25 post); Dec 2 on: the 12-09 post's
# balance curve (x.mf eq ... 1,099, 2,113, 1,900, 1,961, 1,565 = NinjaTrader cash $51,565). Early peak +$168 (the 50K once
# closed a day at ~$50,168: research/livegap/LIVEGAP.json extra_note; floor $48,168 = room $1,025 at -$807 on Nov 17, STATE.md).
# 25K #2: the 12-09 post's curve (x.mf eq 658, 576, 576, 914, 701, 730, 454 = NinjaTrader $25,454) with its two hand closes
# (Nov 30 ~+$217, Dec 1 +$335 realized) put back; Nov 24 board $25,024.
# Before Nov 27 (inferred, marked "~"): 50K Oct 28 <= +$168 (the early peak: an unseen winner came first); Nov 16 = the
# owner's Nov 17 balance $49,192.78 + the Nov 16 loss $129.40 = -$678. ATLAS 25K eval: passed at $26,946.10 right after the
# Nov 17 +$1,791.89 -> +$154 before it; Nov 6 = that + the Nov 6 loss $168.81 = +$323 (no other ATLAS eval row in between).
REAL = {
    "atlas25": {"2026-11-06": 323.0, "2026-11-17": 154.0},
    "z50k": {"2026-10-28": 168.0, "2026-11-16": -678.0, "2026-11-27": -786.0, "2026-11-30": -482.0, "2026-12-01": 437.0, "2026-12-02": 1099.0, "2026-12-03": 2113.0,
             "2026-12-04": 1900.0, "2026-12-09": 1961.0},
    "z25k2": {"2026-11-30": 24.0, "2026-12-01": 241.0, "2026-12-02": 576.0, "2026-12-03": 914.0, "2026-12-04": 701.0,
              "2026-12-09": 730.0},
}
PEAK = {"z50k": {"2026-12-03": 2113.0, "2026-12-04": 2113.0, "2026-12-09": 2113.0}, "z25k2": {"2026-12-03": 914.0, "2026-12-04": 914.0,
        "2026-12-09": 914.0}}
EARLY_PEAK = {"z50k": 168.0, "z25k2": 24.0, "atlas25": 323.0}
# the bot's LEDGER-only book (no NinjaTrader anchor) where the PC posts show it: the hand closes booked at the stop / $0
LEDGER_GAP = {"z50k": {"2026-12-01": 919.0 + 245.7, "2026-12-02": 919.0 + 245.7 + 662.0},
              "z25k2": {"2026-12-01": 217.0 + 81.9, "2026-12-02": 217.0 + 81.9 + 335.0, "2026-12-03": 634.0, "2026-12-04": 634.0,
                        "2026-12-09": 634.0}}

# live trades with a known size on the eval accounts that run "need" sizing (PC posts: the 12-01 and 12-09 'at' blocks,
# trades.json). (account, day, HH:MM ET, lane, member, risk pts, target pts, live micros, $ result, source)
TRADES = [
    ("z50k", "2026-10-28", "03:43", "LIT", "lit", 42.5, 279.25, 5, -437.00, "trades.json (sizer then: room_f 0.8) ~real"),
    ("atlas25", "2026-11-06", "04:00", "ATLAS eval", "ema_lon_vix", 43.25, 325.75, 2, -168.81, "trades.json ~real"),
    ("z50k", "2026-11-16", "06:16", "LIT", "lit", 64.25, 374.5, 1, -129.40, "trades.json ~real"),
    ("atlas25", "2026-11-17", "08:20", "ATLAS eval", "ema_lon_vix", 68.0, 446.0, 2, 1791.89, "trades.json (passed) ~real"),
    ("z50k", "2026-11-27", "10:10", "ATLAS combo", "sr_nyreclaim", 76.5, 153.0, 1, 304.10, "STATE_HISTORY 11-27 (combo +$304.10)"),
    ("z50k", "2026-11-30", "02:10", "ATLAS combo", "macd_sweep", 40.5, 317.25, 3, -245.70, "12-01 post 'at' (hand-closed ~+$900)"),
    ("z50k", "2026-12-01", "03:00", "ATLAS combo", "ema_lon_vix", 63.75, 280.25, 2, 662.0, "12-01 post 'at' + NinjaTrader realized"),
    ("z50k", "2026-12-02", "02:30", "ATLAS combo", "macd_sweep", 21.25, 170.0, 3, 1014.30, "trades.json"),
    ("z50k", "2026-12-03", "04:29", "LIT", "lit", 52.0, 298.88, 2, -212.80, "trades.json + 12-09 post 'at'"),
    ("z50k", "2026-12-09", "03:05", "ATLAS combo", "ema_lon_vix", 59.0, 134.75, 2, -240.79, "12-09 post 'at'"),
    ("z50k", "2026-12-09", "09:30", "ATLAS combo", "macd_sweep", 76.5, 263.75, 1, -155.40, "12-09 post 'at' (2nd trade of the day)"),
    ("z25k2", "2026-11-30", "02:10", "ATLAS combo", "macd_sweep", 39.75, 318.0, 1, -81.90, "12-01 post 'at' (hand-closed ~+$217)"),
    ("z25k2", "2026-12-01", "03:00", "ATLAS combo", "ema_lon_vix", 63.75, 280.25, 1, 335.0, "12-01 post 'at' + NinjaTrader realized"),
    ("z25k2", "2026-12-02", "02:30", "ATLAS combo", "macd_sweep", 21.25, 170.0, 1, 338.10, "trades.json"),
    ("z25k2", "2026-12-03", "04:29", "LIT", "lit", 52.0, 298.88, 2, -212.80, "trades.json + 12-09 post 'at'"),
    ("z25k2", "2026-12-04", "10:15", "ATLAS combo", "sr_nyreclaim", 73.25, 146.5, 1, 28.56, "12-09 post 'at' (hand close)"),
    ("z25k2", "2026-12-09", "03:05", "ATLAS combo", "ema_lon_vix", 59.0, 134.75, 1, -120.39, "12-09 post 'at'"),
    ("z25k2", "2026-12-09", "09:30", "ATLAS combo", "macd_sweep", 76.5, 263.75, 1, -155.40, "12-09 post 'at' (2nd trade of the day)"),
]
DAY_BEFORE = {("z50k", "2026-12-09", "09:30"): -240.79, ("z25k2", "2026-12-09", "09:30"): -120.39}   # today's closed $ before it
ROOM_F = {("z50k", "2026-10-28"): 0.8}                  # live_model.json two_week.room_f on that day (0.4 from 2026-11-14)


def real_room(acct, profit, peak):
    mll, lock = FLOOR_MLL[acct]
    return profit - min(max(-mll, max(peak, profit) - mll), lock)


def state(profit, room, cum=0.0, n_today=0):
    """The eval state the sizers read; room is given (cap_state: min(book room, real room) = the real room here)."""
    return {"profit": profit, "cum": cum, "room": room, "session": 30, "n_today": n_today, "days_traded": 5,
            "floor": profit - room}


def size(acct, lane, member, risk, tgt, profit, room, cum=0.0, n_today=0, room_f=None):
    st = state(profit, room, cum, n_today)
    t = {"risk_pts": risk, "tgt_pts": tgt, "size_mult": 1.0}
    if lane == "LIT":                                      # the live path: engine/live._equity_qty -> sizing.lit_qty
        cfg = json.loads(json.dumps(LM if acct == "z50k" else LSZ25))
        if room_f:
            cfg["two_week"]["room_f"] = room_f
        return int(S.lit_qty(int(L.qty_for(float(risk))), t, cfg, room=room, state=st).get("qty") or 0)
    if lane == "ATLAS eval":
        return int(AB.qty(AB_ATLAS, t, st, key=member).get("qty") or 0)
    plan = "builder50k" if acct == "z50k" else "builder25k"
    rules = {**CB.load_rules(root=ROOT, plan=plan), "plan": plan}      # as engine/combo25.spec_for / the 50K lane carry it
    r = CB.atlas_qty(rules, {**t, "entry_t": 0}, st, "2026-10-19" if acct == "z50k" else "2026-11-18", stage="eval", key=member)
    return int(r.get("qty") or 0)


def loss1(risk):
    return (risk + 0.5) * 2.0 + 1.90           # a full stop-out of 1 micro: stop + 2 ticks + $1.90 (the sizers' day-loss price)


def book_range(acct, lane, member, risk, tgt, q_live, room, cum, n_today, room_f):
    """Book profits (step $10, -$1,900..+$2,900; the room held at the real room) at which the sizer gives the live micros."""
    ok = [p for p in range(-1900, 2901, 10) if size(acct, lane, member, risk, tgt, float(p), room, cum, n_today, room_f) == q_live]
    return (min(ok), max(ok)) if ok else None


def flip_below(acct, lane, member, risk, tgt, q_real, real, room, cum, n_today, room_f):
    """How far (in $1 steps, up to $1,000) the book must sit below the real profit before the sizer adds a micro."""
    for d in range(1, 1001):
        if size(acct, lane, member, risk, tgt, real - d, room, cum, n_today, room_f) > q_real:
            return d
    return None


def main():
    rows = []
    for acct, day, hm, lane, member, risk, tgt, q_live, usd, src in TRADES:
        real = REAL[acct][day]
        peak = max(PEAK.get(acct, {}).get(day, EARLY_PEAK[acct]), EARLY_PEAK[acct])
        room = real_room(acct, real, peak)
        cum = DAY_BEFORE.get((acct, day, hm), 0.0)
        n_today = 1 if cum else 0
        rf = ROOM_F.get((acct, day))
        q_real = size(acct, lane, member, risk, tgt, real, room, cum, n_today, rf)
        gap = LEDGER_GAP.get(acct, {}).get(day)
        q_ledger = size(acct, lane, member, risk, tgt, real - gap, room, cum, n_today, rf) if gap else None
        br = book_range(acct, lane, member, risk, tgt, q_live, room, cum, n_today, rf)
        flip = flip_below(acct, lane, member, risk, tgt, q_real, real, room, cum, n_today, rf)
        extra = q_live - q_real
        rows.append({"account": acct, "day": day, "hm": hm, "lane": lane, "member": member, "risk_pts": risk, "live_q": q_live,
                     "rule_q_real": q_real, "real_profit_before": real, "inferred": "~real" in src, "room_real": round(room, 2),
                     "ledger_only_q": q_ledger, "ledger_gap_usd": gap, "book_range_for_live_q": br, "book_lag_for_plus1": flip,
                     "extra_micros": extra, "extra_risk_usd": round(extra * loss1(risk), 2), "usd": usd,
                     "extra_usd_result": round(extra * usd / q_live, 2) if q_live else 0.0, "src": src,
                     "verdict": ("book BELOW real: oversized" if extra > 0 else "undersized (book above real, or a room / older cap)"
                                 if extra < 0 else "= the rule on the real balance")})
    # today (after the 12-09 day-close anchor, book = NinjaTrader cash): what "need from fresh NinjaTrader cash when it is above
    # the book" changes per account on typical trades, now and on a day the book lags by $150 / $300 / $634 (the 25K #2's
    # Nov 30 + Dec 1 hand closes booked at the stop / $0: the biggest lag the posts show).
    today = []
    real_now = {"z50k": (1564.94, 2113.0), "z25k2": (454.0, 914.0)}        # (NinjaTrader profit 12-09 close, EOD peak)
    typ = [("LIT", "lit", 52.0, 290.0, "LIT (52-pt stop, 5.6R)"),
           ("ATLAS combo", "ema_lon_vix", 60.0, 135.0, "ATLAS EMA (60-pt stop, 2.2R)"),
           ("ATLAS combo", "macd_sweep", 40.0, 300.0, "ATLAS MACD (40-pt stop, 7.5R)")]
    for acct, (p, pk) in real_now.items():
        room = real_room(acct, p, pk)
        for lane, member, risk, tgt, lab in typ:
            q_real = size(acct, lane, member, risk, tgt, p, room)
            row = {"account": acct, "trade": lab, "real_profit": p, "real_room": round(room, 2), "q_with_change": q_real,
                   "risk_with_change_usd": round(q_real * loss1(risk), 2), "lag": {}}
            for lag in (0, 150, 300, 634):
                qb = size(acct, lane, member, risk, tgt, p - lag, room)
                row["lag"][str(lag)] = {"q_now": qb, "risk_now_usd": round(qb * loss1(risk), 2),
                                        "extra_risk_usd": round((qb - q_real) * loss1(risk), 2)}
            today.append(row)
    out = {"made": "2026-12-10", "trades": rows, "today": today,
           "note": "rule_q_real = the live sizer on the real (NinjaTrader) profit and room; book_range = book profits (same room) "
                   "that give the live micros; book_lag_for_plus1 = $ the book must lag the real balance before the sizer adds a "
                   "micro. Reconstructed balances carry about +/-$40 (hand-close $ approximate); rows marked inferred more."}
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sizing_brief.json"), "w"), indent=1)
    for r in rows:
        print(f"{r['account']:7s} {r['day']} {r['hm']} {r['lane']:11s} {r['member']:12s} risk {r['risk_pts']:5.1f} live {r['live_q']} "
              f"rule@real {r['rule_q_real']} (real {r['real_profit_before']:+.0f}{'~' if r['inferred'] else ''}, room {r['room_real']:.0f}) "
              f"ledger-only {r['ledger_only_q']} book {r['book_range_for_live_q']} lag+1 {r['book_lag_for_plus1']} "
              f"extra {r['extra_micros']:+d} ${r['extra_risk_usd']:+.0f} risk ${r['extra_usd_result']:+.0f} result")
    for t in today:
        print("TODAY", t["account"], t["trade"], "real", t["real_profit"], "room", t["real_room"], "change", t["q_with_change"],
              t["risk_with_change_usd"], {k: (v["q_now"], v["extra_risk_usd"]) for k, v in t["lag"].items()})


if __name__ == "__main__":
    main()
