"""Made-up files for tests/test_k_dash.py and for looking at the Kalshi Lab page (tools/web_public/kalshilab/). Invented numbers, never shipped to the site."""
import math
import random


def files(now):
    """name -> object, shaped as docs/projects/PLAN.md section 1. now = epoch seconds."""
    r = random.Random(4)
    iso = lambda t: __import__("datetime").datetime.fromtimestamp(t, __import__("datetime").timezone.utc).isoformat().replace("+00:00", "Z")
    H = 3600
    base = [("NYC high temperature on Dec 26", "38° to 39°", "YES", .31, .40, .355, .445, "weather_highs", 2, "PAPER", 9),
            ("Chicago high temperature on Dec 26", "27° or below", "NO", .62, .69, .645, .73, "weather_highs", 2, "PAPER", 11),
            ("Austin high temperature on Dec 26", "71° to 72°", "YES", .22, .25, .20, .30, "weather_highs", 2, "WATCH", 12),
            ("Will December CPI rise more than 0.2%?", "Above 0.2%", "YES", .54, .575, .49, .66, "cpi_nowcast", 1, "WATCH", 430),
            ("Fed decision in January", "Hold", "YES", .93, .925, .90, .95, "favorite_longshot", 1, "PASS", 790),
            ("Bitcoin price today at 5pm", "$96,000 or above", "NO", .47, .465, .43, .50, "short_crypto", 0, "PASS", 4),
            ("Miami high temperature on Dec 26", "80° to 81°", "YES", .36, .345, .30, .39, "weather_highs", 2, "PASS", 10)]
    opp = []
    for i, (t, c, s, p, f, lo, hi, st, lv, d, hrs) in enumerate(base):
        fee, slip = math.ceil(7 * p * (1 - p)) / 100, .005
        be = p + fee + slip
        opp.append(dict(id="T%d-%s" % (i, s), ticker="KXTEST-%d" % i, event=t, title=t, contract=c, side=s, price=p, fair=f, lo=lo, hi=hi, breakeven=round(be, 4), gross=round(f - p, 4), fee=fee, slip=slip,
                        net=round(f - be, 4), roi=round((f - be) / be, 4), maxLoss=round(be, 3), maxGain=round(1 - be, 3), riskPct={"PAPER": 1.2 - i * .3}.get(d, 0), liq=[140, 85, 60, 900, 4200, 310, 44][i],
                        closes=iso(now + hrs * H), settles=iso(now + (hrs + 6) * H), strategy=st, level=lv, decision=d, why="The forecast moved two degrees warmer at noon and the price has not followed.",
                        evidence="Test text: past forecasts from this station were off by 2.1 degrees on average.", fails="The station reads differently from the city forecast, or the front arrives early.",
                        maxPrice=round(f - fee - .01, 3), order="Limit at the ask, good for 10 minutes", cancel="The forecast changes by a degree, or the price moves above the limit.", source="NWS daily climate report"))
    trades, eq, e = [], [[iso(now - 40 * 86400), 100]], 100.0
    for i in range(64):
        p = round(r.uniform(.15, .8), 2); fair = min(.96, p + r.uniform(.03, .09)); won = r.random() < fair - .03; q = r.randint(1, 4); fee = math.ceil(7 * q * p * (1 - p)) / 100
        pnl = q * ((1 if won else 0) - p) - fee; e += pnl; t = now - (40 - i * .62) * 86400
        st, cat = r.choice([("weather_highs", "weather")] * 4 + [("favorite_longshot", "sports"), ("cpi_nowcast", "economics")])
        trades.append(dict(id="P%d" % i, ticker="KXT%d" % i, event="Event %d" % (i // 2), title="%s high temperature" % r.choice(["NYC", "Chicago", "Austin", "Miami", "Denver"]), contract="%d° or above" % r.randint(30, 80), side=r.choice(["YES", "NO"]),
                           price=p, fair=round(fair, 3), qty=q, fee=fee, slip=.005, cost=round(p * q + fee, 2), pnl=round(pnl, 2), won=won, strategy=st, category=cat, opened=iso(t - 9 * H), settled=iso(t)))
        eq.append([iso(t), round(e, 2)])
    pos = [dict(id="O1", event=base[0][0], title=base[0][0], contract=base[0][1], side="YES", price=.30, qty=4, cost=1.26, strategy="weather_highs", category="weather", opened=iso(now - 2 * H), settles=iso(now + 15 * H)),
           dict(id="O2", event=base[0][0], title=base[0][0], contract="40° to 41°", side="NO", price=.71, qty=2, cost=1.45, strategy="weather_highs", category="weather", opened=iso(now - 2 * H), settles=iso(now + 15 * H)),
           dict(id="O3", event=base[3][0], title=base[3][0], contract="Above 0.2%", side="YES", price=.52, qty=2, cost=1.08, strategy="cpi_nowcast", category="economics", opened=iso(now - 30 * H), settles=iso(now + 430 * H))]
    dep = sum(p["cost"] for p in pos)
    hi, mdd = 0, 0
    for _, v in eq:
        hi = max(hi, v); mdd = max(mdd, (1 - v / hi) * 100)
    S = lambda i, n, lv, v: dict(id=i, name=n, rank=len(st_) + 1, level=lv, hypothesis="People anchor on the round number and on yesterday's weather.", edge="A calibrated forecast from public data.", evidence="Test text, not a result.",
                                 data="NWS forecasts and climate reports", risk="Many cities share one weather system.", capital="Small", scale="Thin books cap the size.", competition="Several automated traders.", fails="A better model on the other side.", verdict=v, numbers={"bets": 212, "winRate": .48, "avgPrice": .47, "netPer$1": .014, "ciLow": -.06, "ciHigh": .09})
    st_ = []
    for a in (("weather_highs", "Daily high temperature", 2, "Keep testing on paper. The range still includes zero."), ("ladder", "Ranges that must add up to one", 1, "Rare, and gone in seconds."), ("cpi_nowcast", "Inflation nowcast", 1, "Too few releases to know."),
              ("favorite_longshot", "Cheap longshots cost too much", 2, "Real for buyers, smaller than the fee at most prices."), ("short_crypto", "Hourly bitcoin prices", 0, "No reason yet to think we know more than the price.")):
        st_.append(S(*a))
    bins = []
    for p, n in ((.08, 60), (.21, 74), (.34, 51), (.47, 66), (.62, 48), (.76, 39), (.9, 44)):
        w = min(n, max(0, round(n * (p + r.uniform(-.07, .06))))); a = w / n; z = 1.96 * math.sqrt(max(a * (1 - a), .01) / n)
        bins.append(dict(p=p, n=n, won=w, lo=round(max(0, a - z), 3), hi=round(min(1, a + z), 3)))
    pol = lambda i, n, m, a, b, c, d, dd, ruin, dbl: dict(id=i, name=n, median=m, p5=a, p10=b, p90=c, p95=d, dd=dict(zip(("10", "25", "50", "75", "90"), dd)), ruin=ruin, double=dbl)
    return {
        "state": dict(v=1, at=iso(now - 300), mode="paper", live=False, sources=[dict(id="kalshi", name="Kalshi prices", ok=True, at=iso(now - 300), note="Public read, no key"), dict(id="nws", name="Weather Service forecast", ok=True, at=iso(now - 1500), note=""), dict(id="cli", name="Station climate reports", ok=False, at=iso(now - 30 * H), note="No answer at the last try")],
                      policy=dict(kellyFraction=.25, maxPerTradePct=2, maxPerEventPct=3, maxCorrelatedPct=6, maxTotalPct=20, minCashPct=50, stopDrawdownPct=25), account=dict(start=100, equity=round(e, 2), cash=round(e - dep, 2), deployed=round(dep, 2), realized=round(e - 100, 2), unrealized=.18, dd=round((1 - e / hi) * 100, 2), maxDd=round(mdd, 2))),
        "scan": dict(at=iso(now - 420), scanned=dict(events=412, markets=6188, books=344), rejected=dict(no_edge_after_costs=291, thin_book=1204, spread_too_wide=2210, no_model=2436, stale_price=40), opportunities=opp),
        "paper": dict(positions=pos, trades=trades, equity=eq, byStrategy={}, byCategory={}, stats={}), "strategies": dict(strategies=st_), "calib": dict(bins=bins, byCategory={}),
        "sims": dict(note="Test numbers: 500 bets, the edge half as big as believed.", policies=[pol("full", "Full Kelly", 1.9, .12, .21, 14, 31, (100, 98, 82, 41, 14), 9, 61), pol("half", "Half Kelly", 1.8, .45, .62, 5.1, 7.2, (100, 81, 29, 3, 0), .4, 52), pol("quarter", "Quarter Kelly", 1.42, .73, .85, 2.4, 2.9, (92, 34, 2, 0, 0), 0, 21), pol("fixed", "Flat 1%", 1.21, .78, .87, 1.7, 1.86, (80, 14, .3, 0, 0), 0, 3)]),
    }
