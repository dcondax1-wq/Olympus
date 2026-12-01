"""Factory spec: end-of-month rebalancing flow, fade a big month into the last two sessions (NQ 5m)."""
import datetime as dt
import numpy as np

DESIGN = {
    "name": "month_end_flow",
    "hypothesis": "Pension / balanced funds rebalance at month end: after a strong NQ month they sell equities into the last two "
                  "sessions, after a weak month they buy. Fade the month-to-date move from 13:30 into the close with a stop "
                  "1 tick beyond the afternoon extreme.",
    "new_angle": "Turn of the month (long-only calendar drift, whole-day) was rejected in edge-c; this is a directional, conditional "
                 "(sign of the MTD move beyond a threshold), last-2-sessions-only afternoon trade in the rebalancing window.",
    "symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"th": 0.03, "sess": 2}, {"th": 0.05, "sess": 2}, {"th": 0.03, "sess": 3}, {"th": 0.05, "sess": 3}],
    "expect_trades_week": 0.3,
}
TICK = 0.25


def _last_bdays(d, k):
    """True if date d is within the last k weekdays of its month (holidays ignored)."""
    x = dt.date.fromisoformat(d)
    n = 0
    y = x
    while True:
        y += dt.timedelta(days=1)
        if y.month != x.month:
            break
        if y.weekday() < 5:
            n += 1
    return n < k


def signals(day_bars, context, params):
    daily = context.get("daily") or []
    if len(daily) < 5 or not _last_bdays(context["date"], params["sess"]):
        return []
    mon = context["date"][:7]
    prevm = [s for s in daily if s["date"][:7] != mon]
    if not prevm:
        return []
    base = prevm[-1]["close"]
    cur = daily[-1]["close"]
    mtd = cur / base - 1
    if abs(mtd) < params["th"]:
        return []
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    ix = np.flatnonzero((m >= 13 * 60 + 30) & (m < 15 * 60 + 45))
    if len(ix) < 1 or m[ix[0]] != 13 * 60 + 30:
        return []
    i = ix[0]                                      # signal at the 13:30 bar close; stop = that bar's extreme
    if mtd > 0:
        stop = h[i] + TICK
        risk = stop - c[i]
        if risk > 0:
            return [{"i": int(i), "dir": -1, "stop": float(stop), "target": None, "tag": "me_fade_up"}]
    else:
        stop = l[i] - TICK
        risk = c[i] - stop
        if risk > 0:
            return [{"i": int(i), "dir": 1, "stop": float(stop), "target": None, "tag": "me_fade_dn"}]
    return []
