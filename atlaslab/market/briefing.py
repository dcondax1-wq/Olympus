"""The morning briefing for the next session: only what is known now, each line with its source, and what is missing said out loud."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from . import cal, sessions as S
from .health import last_trade_time
from .stat import boot_ci, r4


def range_forecast(rows, vxn_now):
    """Cash range % = VXN x its usual ratio (last 250 sessions). The band is tested walking forward, never on days it learned from."""
    use = [r for r in rows if r["rth_rng_pts"] and r["vxn_prev"] and not r["half_day"]]
    k = np.array([r["rth_rng_pts"] / r["px_open"] * 100 / r["vxn_prev"] for r in use])
    hit = [np.percentile(k[i - 250:i], 10) <= k[i] <= np.percentile(k[i - 250:i], 90) for i in range(250, len(k))]
    miss = [abs(np.log(k[i] / np.median(k[i - 250:i]))) for i in range(250, len(k))]
    lo, mid, hi = np.percentile(k[-250:], [10, 50, 90]) * vxn_now
    return dict(low=r4(lo, 2), mid=r4(mid, 2), high=r4(hi, 2), tested=dict(n=len(hit), inside=r4(np.mean(hit), 3), typical_miss=r4(np.exp(np.mean(miss)) - 1, 3)))


def season(rows, day):
    """The same stretch of the calendar in earlier years: Christmas to New Year, or the same half-month and weekday."""
    if day.month == 12 and day.day >= 26:
        w, name = (lambda d: d[5:] >= "12-26"), "Between Christmas and New Year"
    else:
        w, name = (lambda d: d[5:7] == f"{day.month:02d}" and (int(d[8:]) > 15) == (day.day > 15)), f"{'Second' if day.day > 15 else 'First'} half of {day:%B}"
    a = [r for r in rows if r["ret_atr"] is not None and not r["half_day"]]
    v, o = [r for r in a if w(r["date"]) and r["date"] < day.isoformat()], [r for r in a if not w(r["date"])]
    if len(v) < 8:
        return None
    g = lambda f, q: np.array([r[f] for r in q if r[f] is not None], float)
    return dict(name=name, n=len(v), years=sorted({r["date"][:4] for r in v}), range_atr=r4(g("rth_rng_atr", v).mean(), 2), range_atr_other=r4(g("rth_rng_atr", o).mean(), 2), range_ci=boot_ci(g("rth_rng_atr", v)),
                up=r4(g("up", v).mean(), 2), up_other=r4(g("up", o).mean(), 2), up_ci=boot_ci(g("up", v)), ret_atr=r4(g("ret_atr", v).mean(), 2), ret_ci=boot_ci(g("ret_atr", v)))


def run(rows, bars, day, reg, sim, unk, health):
    r = next(x for x in rows if x["date"] == day.isoformat())
    eve = day - cal.ONE
    lastbar = bars.iloc[-1]
    b_at = pd.Timestamp(min(int(lastbar["time"]) + 300, last_trade_time()), unit="s", tz="UTC").tz_convert("America/New_York")
    price, offs = float(lastbar["close"]), S.raw_offset(np.array([lastbar["time"]]), S.load_rolls())[0]
    price -= offs
    vix, vxn = r["vix_prev"], r["vxn_prev"]
    vixd = S.load_daily()["vix"]["date"].iloc[-1]
    f = range_forecast(rows, vxn) if vxn else None
    ev = [dict(date=e[0], time=e[1], title=e[3], impact=e[4], source=e[5]) for e in cal.events() if day.isoformat() <= e[0] <= (day + dt.timedelta(days=11)).isoformat() and e[2] != "fomc_press"]
    today_ev = [e for e in ev if e["date"] == day.isoformat()]
    sea = season(rows, day)
    # sessions the files do not have yet
    missing, d = [], dt.date.fromisoformat(health["sessions"]["last_complete"])
    d = cal.next_trading(d)
    while d < day:
        missing.append(d.isoformat())
        d = cal.next_trading(d)
    L = []

    def line(id_, label, text, kind, source, at=None):
        L.append(dict(id=id_, label=label, text=text, kind=kind, source=source, at=at))
    line("when", "Session", f"Opens {eve:%A %b} {eve.day} at 18:00 ET. Cash open {day:%A} 09:30, close {'13:00 (early)' if r['half_day'] else '16:00'} ET.", "recorded", "exchange calendar rules")
    line("vol", "Volatility", f"VIX closed at {vix:.2f} ({r['vix_chg']:+.1f}%), lower than or equal to {100 - r['vix_rank']:.0f}% of the last year. VXN closed at {vxn:.2f}.", "recorded", "Cboe daily closes", vixd)
    if f:
        pts = [round(price * x / 100 / 5) * 5 for x in (f["low"], f["mid"], f["high"])]
        line("range", "Expected cash range", f"About {pts[1]} points (${pts[1] * 2:,} on 1 MNQ), 80% band {pts[0]} to {pts[2]}. Walking forward, {f['tested']['inside'] * 100:.0f}% of {f['tested']['n']} sessions landed in that band; the middle guess is off by {f['tested']['typical_miss'] * 100:.0f}% on a typical day.",
             "estimate", "VXN x its usual ratio over 250 sessions", S.now())
        f.update(low_pts=pts[0], mid_pts=pts[1], high_pts=pts[2], price_used=price)
    line("gamma", "Dealer gamma", f"{r['gex_prev']:+.1f} billion dollars, dark-pool buying share {r['dix_prev'] * 100:.0f}%.", "recorded", "SqueezeMetrics, last session") if r["gex_prev"] is not None else None
    if sea:
        q = "smaller" if sea["range_ci"][1] < sea["range_atr_other"] else "bigger" if sea["range_ci"][0] > sea["range_atr_other"] else "not clearly different"
        line("season", sea["name"], f"{sea['n']} sessions in {len(sea['years'])} earlier years: cash range {sea['range_atr']:.2f} ATR against {sea['range_atr_other']:.2f} on other days ({q}), closed above the open {sea['up'] * 100:.0f}% (95% range {sea['up_ci'][0] * 100:.0f} to {sea['up_ci'][1] * 100:.0f}%).", "tested", "session table")
    c = reg["current"]
    line("regime", "Market environment", f"\"{c['name']}\" at {max(c['odds']) * 100:.0f}% after the {c['after']} close. {reg['verdict']}", "tested", "regimes.json", c["after"])
    q = next((q for q in sim["queries"] if q["date"] == day.isoformat()), None)
    if q:
        s = q["stats"]["rth_rng_atr"]
        line("similar", "Look-alikes", f"The {q['n']} closest past sessions had a middle cash range of {s['p50']:.2f} ATR (all sessions {s['base_p50']:.2f}) and closed above the open {q['probs']['up']['p'] * 100:.0f}% of the time (usual {q['probs']['up']['base'] * 100:.0f}%). "
             + ("Rough match: " + q["warning"] if q.get("warning") else ""), "tested", "similar.json")
    line("news", "News on the day", "; ".join(f"{e['time']} {e['title']}" for e in today_ev) if today_ev else "No CPI, jobs report, PPI or Fed decision on the calendar.", "recorded", "official release schedules")
    nx = [e for e in ev if e["date"] > day.isoformat()][:4]
    if nx:
        line("ahead", "Coming up", "; ".join(f"{dt.date.fromisoformat(e['date']):%a %b} {int(e['date'][8:])} {e['time']} {e['title']}" for e in nx) + ".", "recorded", "official release schedules")
    gaps = []
    if missing:
        gaps.append(f"NQ bars end {b_at:%a %b} {b_at.day} {b_at:%H:%M} ET. The sessions {', '.join(missing)} are not complete in the files, so yesterday's range, the gap and the trend facts cannot be stated.")
    gaps.append("Overnight range, gap and opening facts do not exist until the session trades.")
    unk_line = unk["headline"]
    head = f"{day:%A}: " + ("early close, " if r["half_day"] else "") + ("no major release" if not today_ev else today_ev[0]["title"]) + f", VIX {vix:.1f}" + (f", expect a cash range near {f['mid_pts']} points" if f else "") + ". No direction edge is known."
    return dict(v=1, at=S.now(), session=day.isoformat(), opens=f"{eve.isoformat()} 18:00 ET", cash_open=f"{day.isoformat()} 09:30 ET", headline=head, lines=L, forecast=f, season=sea, events=ev,
                last_price=dict(value=price, at=b_at.strftime("%Y-%m-%d %H:%M ET"), kind="recorded", note="last recorded bar, not a live price"), missing=missing, gaps=gaps,
                research=unk_line, facts=[dict(id=x["id"], label=x["label"], value=r[x["id"]], unit=x["unit"]) for x in S.F if x["knownAt"] <= "08:00" and x["knownAt"] != "02:00" and r[x["id"]] is not None],
                note="Research only. Nothing here is an instruction to trade.")
