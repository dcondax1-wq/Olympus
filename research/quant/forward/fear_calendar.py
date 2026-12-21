"""Forward paper log for the fear + calendar lead (research/quant/beyond1221/cards/FEAR_CALENDAR_LEAD.md). Paper only.

The rules are FROZEN as tested on 12-21 (no tuning here): F7 = VIX1D/VIX in its top third of the last 250 days -> long at the
18:00 open, stop 0.5 x ATR14, out at the 09:30 open (NQ and ES); turn of month = last day + first 3 trading days of each month,
long 09:30 -> flat time, stop 0.5 x ATR14 (NQ). Costs in (1 tick slippage + commission, harness.simulate).
Only trades that START on or after 2026-12-22 count: everything before is the backtest, not the forward test.

    python -X utf8 research/quant/forward/fear_calendar.py      # -> fear_calendar.json + fear_calendar.md (beside this file)

Nightly: research/runner/JOBS.md. No orders, no broker, nothing live; the yes/no card comes after ~25 forward trades.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BEYOND = os.path.join(ROOT, "research", "quant", "beyond1221")
sys.path[:0] = [BEYOND, ROOT]

START = "2026-12-22"          # forward test starts here (the day after the rules were found)
CARD_AT = 25                  # forward trades before a yes/no card
RISK = 250.0                  # $ risk a trade the card quotes (owner's usual budget)


def legs():
    import run_markets as RM  # noqa: E402  (beyond1221: the exact builders used in the test)
    return [("F7 overnight on NQ", "NQ", lambda: RM.f7_style("NQ")), ("F7 overnight on ES", "ES", lambda: RM.f7_style("ES")),
            ("Turn of month on NQ", "NQ", lambda: RM.tom("NQ"))]


def tonight_reading():
    """Is the next session an F7 night? VIX1D/VIX's rank among the last 250 closes (needs the latest close)."""
    import run_markets as RM
    d = RM.T.daily()
    s = d["vix1d_vix"].dropna()
    if len(s) < 60:
        return None
    w = s.iloc[-250:]
    q = float((w.iloc[:-1] < w.iloc[-1]).mean())
    return {"asof": str(s.index[-1].date()), "vix1d_vix": round(float(s.iloc[-1]), 3), "rank": round(q, 2), "f7_night": q >= 2 / 3}


def build():
    import run_markets as RM
    H = RM.H
    out, allf = [], []
    for name, sym, mk in legs():
        sig = mk()
        tr = H.simulate(sig, sym) if len(sig) else None
        rows = []
        if tr is not None and len(tr):
            for _, r in tr.iterrows():
                day = str(r["day"])[:10]
                if day >= START:
                    usd = float(r.get("usd", 0.0))
                    rows.append({"day": day, "usd_1_micro": round(usd, 2), "exit": str(r.get("reason", ""))})
        wins = sum(1 for x in rows if x["usd_1_micro"] > 0)
        out.append({"leg": name, "sym": sym, "forward_trades": len(rows), "wins": wins, "net_usd_1_micro": round(sum(x["usd_1_micro"] for x in rows), 2),
                    "trades": rows[-50:]})
        allf += rows
    n = len(allf)
    return {"id": "fear_calendar_forward", "start": START, "card_at": CARD_AT, "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "status": "waiting for the first forward trade" if not n else ("card due" if n >= CARD_AT else f"{n} of {CARD_AT} forward trades"),
            "forward_trades": n, "net_usd_1_micro": round(sum(x["usd_1_micro"] for x in allf), 2), "legs": out,
            "tonight": tonight_reading(), "orders": "never: paper log only", "rules": "frozen 2026-12-21 (FEAR_CALENDAR_LEAD.md)"}


def write(doc):
    json.dump(doc, open(os.path.join(HERE, "fear_calendar.json"), "w"), indent=1)
    t = doc.get("tonight") or {}
    md = [f"# Fear + calendar forward log (paper) - {doc['status']}", "",
          f"Forward since {doc['start']}: {doc['forward_trades']} trades, net ${doc['net_usd_1_micro']:+,.0f} on 1 micro (costs in). Card at {doc['card_at']}.",
          (f"Latest VIX1D/VIX {t.get('vix1d_vix')} = rank {t.get('rank')} on {t.get('asof')}: {'an F7 night' if t.get('f7_night') else 'not an F7 night'}." if t else ""),
          "", "| leg | trades | wins | net $ (1 micro) |", "|---|---|---|---|"]
    md += [f"| {g['leg']} | {g['forward_trades']} | {g['wins']} | {g['net_usd_1_micro']:+,.0f} |" for g in doc["legs"]]
    open(os.path.join(HERE, "fear_calendar.md"), "w").write("\n".join(md) + "\n")


def main() -> int:
    doc = build()
    write(doc)
    t = doc.get("tonight") or {}
    print(f"fear+calendar forward: {doc['status']} | net ${doc['net_usd_1_micro']:+,.0f} (1 micro) | "
          f"F7 tonight: {'yes' if t.get('f7_night') else 'no'} (rank {t.get('rank')}, {t.get('asof')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
