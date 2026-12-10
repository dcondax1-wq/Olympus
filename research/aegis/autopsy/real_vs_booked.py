"""AEGIS autopsy round 2: what the bots BOOKED vs what the accounts REALLY made, Dec 1-9 2026, per day and per account.
Read-only; writes research/aegis/forensics/real_vs_booked_2026-12-01_09.json. No account numbers, no topic names.

    python -X utf8 research/aegis/autopsy/real_vs_booked.py

Sources (nothing new was asked of the PC):
  packs    the PC's datapipe day packs for Dec 3-10 (trades / fills, cached from the data topic), run through
           tools/trade_forensics.py --pack; the sanitized results are research/aegis/forensics/<day>_cloud.json
  export   tools/web_public/trading/trades.json live rows (the bots' own books; Dec 2-3)
  state    STATE.md 2026-12-02 (the Dec 1 hand closes: booked $0.21 / $0.10 / $0.10, NinjaTrader +$662 / +$333 / +$335)
  ledger   research/findings/LEDGER.md finder rounds (truth_check balances after Dec 3)
  status   the PC's status posts (Nov 30 20:45, Dec 6, Dec 8 04:15 ET: 50K and ATLAS balances)
  nt       Dec 9 NinjaTrader day P&L (round 1, DEC9_AUTOPSY.md)
real = NinjaTrader (balance change or realized $) when a source has it ("evidence"), else the fill to the stop / target price
("math": a stop fills at its price, a target limit at its price). A day is flagged when |booked - real| > $50 over the accounts
whose real $ is known.
"""
from __future__ import annotations

import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(REPO, "research", "aegis", "forensics", "real_vs_booked_2026-12-01_09.json")
FLAG = 50.0

# (day, account, booked $, booked source, real $ or None, real source, real kind)
ROWS = [
    ("2026-12-01", "50K", 0.21, "state: hand close booked by the old code", 662.00,
     "state: NinjaTrader realized; status: balance $50,401.00 (Nov 30) -> $51,063 (Dec 1 close)", "evidence"),
    ("2026-12-01", "1-micro lane (account not named in the source)", 0.10, "state: hand close booked by the old code", 333.00,
     "state: NinjaTrader realized", "evidence"),
    ("2026-12-01", "1-micro lane (account not named in the source)", 0.10, "state: hand close booked by the old code", 335.00,
     "state: NinjaTrader realized", "evidence"),
    ("2026-12-02", "50K", 1014.30, "export: 02:30 long, 3 micros, TARGET", 1015.80,
     "fill 27,257.25 to the 27,427.50 target; balance $51,063 -> $51,867 over Dec 2-3 agrees", "math"),
    ("2026-12-02", "ATLAS funded", 676.20, "export: 02:30 long, 2 micros, TARGET", 674.20, "fill 27,258.00 to the 27,427.50 target", "math"),
    ("2026-12-02", "Rapid", 338.10, "export: 02:30 long, 1 micro, TARGET", 339.60, "fill 27,256.75 to the 27,427.50 target", "math"),
    ("2026-12-02", "25K #2", 338.10, "export: 02:30 long, 1 micro, TARGET", 338.60, "fill 27,257.25 to the 27,427.50 target", "math"),
    ("2026-12-03", "50K", -212.80, "pack ledger: 04:29 LIT long, 2 micros, STOP", -211.80,
     "fill 27,386.75 to the 27,334.75 stop; ledger truth_check 'today -$212'", "math"),
    ("2026-12-03", "25K #2", -212.80, "export only: the pack ledger has NO row for this lane (its fill is in the pack)", -211.80,
     "pack fill 2 micros at 27,386.75 to the 27,334.75 stop", "math"),
    ("2026-12-04", "50K", 61.12, "pack ledger: 10:15 S/R long, HAND CLOSE", 59.58,
     "balance $51,867 (ledger, rounded) -> $51,926.58 (status Dec 6 and Dec 8)", "evidence"),
    ("2026-12-04", "ATLAS funded", -15.90, "pack exit row labelled 'paper': STOP moved by hand", -15.92,
     "balance $25,883 (ledger, rounded) -> $25,867.08 (status Dec 6 and Dec 8)", "evidence"),
    ("2026-12-04", "25K #2", 28.56, "pack exit row labelled 'paper': HAND CLOSE", 27.00,
     "balance $25,670 (ledger) -> $25,697 (Dec 9 NinjaTrader $25,454 + $243); both rounded to $1", "evidence"),
    ("2026-12-04", "Rapid", 18.06, "pack exit row labelled 'paper': HAND CLOSE", 18.06,
     "the exit row's own NinjaTrader realized $ (pnl_src nt_realized); no balance in the sources to cross-check", "evidence (not cross-checked)"),
    ("2026-12-04", "Rapid #2", 19.56, "pack exit row labelled 'paper': HAND CLOSE", 19.56,
     "the exit row's own NinjaTrader realized $ (pnl_src nt_realized); no balance in the sources to cross-check", "evidence (not cross-checked)"),
    ("2026-12-07", "all", 0.0, "pack: no entries", 0.0, "pack: no fills; status: 50K and ATLAS balances unchanged", "evidence"),
    ("2026-12-08", "all", 0.0, "pack: no entries", 0.0, "pack: no fills; status: 50K and ATLAS balances unchanged", "evidence"),
    ("2026-12-09", "50K", -396.19, "pack ledger: EMA -240.79 + MACD -155.40", -361.64, "nt: NinjaTrader day", "evidence"),
    ("2026-12-09", "ATLAS funded", -275.79, "pack ledger: EMA -120.39 + MACD -155.40", -231.76, "nt: NinjaTrader day", "evidence"),
    ("2026-12-09", "25K #2", -275.79, "pack ledger: EMA -120.39 + MACD -155.40", -243.00, "nt: NinjaTrader day", "evidence"),
    ("2026-12-09", "Rapid", -120.39, "pack ledger: EMA -120.39 (MACD not routed)", -130.00, "nt: NinjaTrader day", "evidence"),
    ("2026-12-09", "Rapid #2", -120.39, "pack ledger: EMA -120.39 (MACD not routed)", -127.00, "nt: NinjaTrader day", "evidence"),
]
WHY = {
    "2026-12-01": "The old code booked hand closes at about $0. Fixed that evening (engine/hand_truth.py, NinjaTrader's realized $).",
    "2026-12-09": "Booked $ is the MODEL's entry and stop, not the fills: the EMA fills were worse than the model (real loss bigger), "
                  "the MACD fills better (real loss smaller).",
    "2026-12-04": "Hand closes booked at NinjaTrader's realized $ (the Dec 1 fix working). Four of the five exit rows were packed "
                  "with mode 'paper' for LIVE entries (fixed in engine/datapipe.py on this branch); the Rapid #3 slot sent 2 micros "
                  "that never filled.",
    "2026-12-03": "The 25K #2 LIT lane filled 2 micros but has no row in the pack's ledger (it is in the export).",
}


def main():
    days = {}
    for day, acct, bk, bsrc, real, rsrc, kind in ROWS:
        days.setdefault(day, []).append({"account": acct, "booked": bk, "booked_src": bsrc, "real": real, "real_src": rsrc,
                                         "real_kind": kind,
                                         "diff": None if real is None else round(bk - real, 2),
                                         "flag": real is not None and abs(bk - real) > FLAG})
    out = []
    for day, rows in sorted(days.items()):
        known = [r for r in rows if r["real"] is not None]
        bk_k = round(sum(r["booked"] for r in known), 2)
        rl_k = round(sum(r["real"] for r in known), 2)
        out.append({"day": day, "rows": rows, "booked_all": round(sum(r["booked"] for r in rows), 2), "booked_known": bk_k,
                    "real_known": rl_k, "diff_known": round(bk_k - rl_k, 2), "unknown_accounts": len(rows) - len(known),
                    "flag": abs(bk_k - rl_k) > FLAG, "why": WHY.get(day, "")})
    res = {"v": 1, "kind": "aegis-real-vs-booked", "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "flag_usd": FLAG, "days": out,
           "no_source": ["2026-12-01: which accounts the two 1-micro hand closes were on, and any other Dec 1 trade (no pack, "
                         "no export rows)", "2026-12-04: a balance to cross-check Rapid and Rapid #2 (their real $ is the exit row's NinjaTrader number)",
                         "2026-12-05 / 06 are not sessions (weekend); 2026-12-10 pack partial, no trades in it"]}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    os.replace(OUT + ".tmp", OUT)
    for d in out:
        print(d["day"], "booked", d["booked_all"], "real(known)", d["real_known"], "diff", d["diff_known"], "unknown", d["unknown_accounts"],
              "FLAG" if d["flag"] else "")


if __name__ == "__main__":
    main()
