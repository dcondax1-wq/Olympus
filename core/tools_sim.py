"""Simulations the owner asks for in words: money, an eval or funded account, an agency month, plain odds, simple physics.

One engine: play() runs a "what happens" function a few thousand times with a fixed seed, so the same question gives the same answer. Every result is
{say, odds {words: chance in 100}, bands {x, low, mid, high}, paths, visual (a shape jarvis/visuals.js draws), uses {what: number}, change}.
A model, never a promise: the sentence says which numbers it used and which he can change. It never says what size to trade. docs/os/MIND.md"""
import functools, json, math, pathlib, random, re
from .tools import Refused, tool

ROOT, SEED, RUNS = pathlib.Path(__file__).resolve().parent.parent, 7, 2000
usd = lambda v: f"{'-' if round(v) < 0 else ''}${abs(round(v)):,}"
pct = lambda v: f"{v * 100:g}%"
def N(lo, hi, about, ty="number"): return {"type": ty, "minimum": lo, "maximum": hi, "say": about}
def in100(p): return "under 1" if 0 < p < .005 else "over 99" if .995 < p < 1 else str(round(p * 100))


# ------------------------------------------------------------------ the engine
def play(one, runs=RUNS, seed=SEED, keep=8):
    """one(rng) -> (values over time, outcome). Returns (bands, a few of the runs, outcomes)."""
    out = [one(random.Random(seed * 1_000_003 + i)) for i in range(runs)]; long = max(len(p) for p, _ in out)
    at = sorted({round(i * (long - 1) / 11) for i in range(12)}) if long > 12 else list(range(long)); q = {"low": [], "mid": [], "high": []}
    for i in at:                                                                    # a run that ended early keeps its last value
        col = sorted(p[min(i, len(p) - 1)] for p, _ in out)
        for k, f in (("low", .1), ("mid", .5), ("high", .9)): q[k].append(round(col[int(f * (runs - 1))], 2))
    return {"x": at, **q}, [[round(p[min(i, len(p) - 1)], 2) for i in at] for p, _ in out[:keep]], [o for _, o in out]


def split(title, parts, tries):
    """chances as whole numbers that add up to 100"""
    n = [[k, int(v * 100)] for k, v in parts]; rest = sorted(range(len(n)), key=lambda i: n[i][1] - parts[i][1] * 100)
    for i in rest[:100 - sum(x[1] for x in n)]: n[i][1] += 1
    return {"kind": "split", "title": title, "unit": "in 100", "data": {"parts": n}, "from": f"A model: {tries:,} tries"}


def fan(title, b, unit, word, tries):
    """bad luck, middle, good luck over time: the middle as a line, all three as the 3D surface"""
    x = [f"{word} {i}" for i in b["x"]]
    return {"kind": "line", "title": title, "unit": unit, "from": f"A model: {tries:,} tries", "data": {"points": [[k, v] for k, v in zip(x, b["mid"])],
            **({"holo": {"kind": "surface", "data": {"xs": [str(i) for i in b["x"]], "hero": usd(b["mid"][-1]) if unit == "$" else str(b["mid"][-1]), "sub": f"the middle run, {x[-1].lower()}", "rows": [["Lucky", b["high"]], ["Middle", b["mid"]], ["Unlucky", b["low"]]]}}} if len(x) > 2 else {})}}


def done(say, odds, bands, paths, visual, uses, change, **more):
    return {"say": f"{say} It is a model, not a promise. You can change: {change}.", "odds": odds, "bands": bands, "paths": paths, "visual": visual, "uses": uses, "change": change, "model": True, **more}


# ------------------------------------------------------------------ money
@tool("sim_money", "Simulate savings, a debt, a second income or a bill", "Markets and money", params={
    "start": N(-1e7, 1e8, "saved now"), "income": N(0, 1e6, "in a month"), "bills": N(0, 1e6, "out a month"), "extra": N(0, 1e6, "second income a month"), "debt": N(0, 1e8, "owed now"),
    "apr": N(0, 100, "yearly interest on the debt, in %"), "months": N(1, 360, "how long", "integer"), "goal": N(1, 1e9, "the amount to reach"), "swing": N(0, 90, "how much a month can differ, in %")})
def sim_money(ctx, start=0, income=0, bills=0, extra=0, debt=0, apr=0, months=None, goal=None, swing=10):
    if not (income or bills or extra or debt): raise Refused("Tell me at least what comes in or goes out each month, for example: simulate saving $300 a month for 2 years.", "bad_input")
    if not months: net = income + extra - bills - debt * apr / 1200; months = 12 if not (goal or debt) or net <= 0 else max(12, min(360, math.ceil(1.4 * ((goal or 0) + debt - start) / net)))      # long enough to see the end
    def one(r):
        cash, owe, path, free, hit, low = start, debt, [start - debt], None, 0 if goal and start >= goal and not debt else None, start < 0
        for m in range(1, months + 1):
            owe *= 1 + apr / 1200; cash += sum(v * max(0, r.gauss(1, swing / 100)) for v in (income, extra)) - bills * max(0, r.gauss(1, swing / 100)); pay = min(owe, max(0, cash)); owe -= pay; cash -= pay
            if debt and free is None and owe < .01: free = m
            if goal and hit is None and cash - owe >= goal: hit = m
            low |= cash < 0; path.append(cash - owe)
        return path, (free, hit, low)
    b, some, o = play(one); lo, mid, hi = (b[k][-1] for k in ("low", "mid", "high")); odds, s = {}, [f"After {months} months the middle run {'ends at' if mid >= 0 else 'is still down'} {usd(abs(mid))}; an unlucky one {usd(lo)}, a lucky one {usd(hi)}."]
    for on, i, what, late in ((debt, 0, "The debt is gone", "the debt is not gone"), (goal, 1, f"You reach {usd(goal or 0)}", f"you do not reach {usd(goal or 0)}")):
        if on:
            when = sorted(x[i] for x in o if x[i] is not None); p = len(when) / len(o); odds[what] = p
            s.append(f"{what} in {in100(p)} of 100 tries, usually around month {when[len(when) // 2]}." if when else f"In that time {late} in any try.")
    if any(x[2] for x in o): p = sum(x[2] for x in o) / len(o); odds["Below zero at some point"] = p; s.append(f"The account goes below zero in {in100(p)} of 100 tries.")
    uses = {"saved now": usd(start), "in a month": usd(income), **({"second income": usd(extra)} if extra else {}), "out a month": usd(bills), **({"debt": f"{usd(debt)} at {apr:g}% a year"} if debt else {}), "a month can differ by": f"about {swing:g}%"}
    return done(" ".join(s), odds, b, some, fan("Money after debt, by month", b, "$", "Month", len(o)), uses, "what comes in, what goes out, a second income, the debt and its interest, the months, the goal")


# ------------------------------------------------------------------ an eval or a funded account
@functools.cache
def plans():
    """the numbers of docs/ACCOUNT_RULES.md, read from its source file"""
    r = json.loads((ROOT / "research/lit/mffu_rules.json").read_text("utf-8")); v = lambda x, *k: v(x[k[0]], *k[1:]) if k else x["value"] if isinstance(x, dict) and "value" in x else x
    b5, f5, b2, ra = r["builder_50k"]["eval"], r["builder_50k"]["sim_funded"], r["builder_25k"], r["rapid_eod_25k"]; f2, e, f = v(b2, "funded"), v(ra, "eval"), v(ra, "sim_funded"); dll = v(ra, "dll_option")["amount"]
    fund = lambda buffer, least, most, share, best, count, days, since: dict(buffer=buffer, least=least, most=most, share=share, best=best, count=count, days=days, since=since)
    return {"Builder 50K": dict(target=v(b5, "profit_target"), room=v(b5, "max_loss")["amount"], day=v(b5, "daily_loss_limit")["amount"], best=None, days=1, price=v(b5, "price")["owner_paid"],
                                funded=fund(v(f5, "buffer"), v(f5, "payout_min"), v(f5, "payout_max"), v(f5, "split"), v(f5, "consistency"), v(f5, "max_sim_payouts"), v(f5, "payout_days_per_cycle"), v(f5, "payout_min"))),
            "Builder 25K": dict(target=v(b2, "profit_target"), room=v(b2, "max_loss")["amount"], day=v(b2, "daily_loss_limit")["amount"], best=None, days=1, price=v(b2, "price")["owner_paid"],
                                funded=fund(f2["buffer"], f2["payout_min"], f2["payout_max"], f2["split"], f2["consistency"], f2["max_sim_payouts"], f2["days_to_payout"], f2["payout_min"])),
            "Rapid EOD 25K": dict(target=e["target"], room=e["mll"], day=dll, best=e["consistency"], days=e["min_days"], price=v(ra, "price")["owner_paid"],
                                  funded=fund(f["buffer"], f["payout_min"], None, f["split"], None, None, 1, f["next_payout_since"]))}


def life(r, P, funded, win, reward, risk, per_day, cost, days, profit, room):
    """one account, trade by trade: the floor follows the best close and stops at +$100, a soft day stop, the payout rules of its plan"""
    bal, floor, path, best, since, traded, paid = profit, min(100, profit - room), [profit], 0, 0, 0, []; F = P["funded"]
    for d in range(1, days + 1):
        day = 0
        for _ in range(per_day):
            x = (reward * risk if r.random() < win else -risk) - cost; day += x; bal += x
            if bal <= floor: return path + [bal], ("lost", d, paid)
            if day <= -P["day"] or (not funded and bal >= P["target"]): break
        since += day; best = max(best, day); traded += 1; floor = max(floor, min(100, bal - P["room"]))
        if not funded:
            if bal >= P["target"] and d >= P["days"] and (P["best"] is None or best <= P["best"] * bal): return path + [bal], ("passed", d, paid)
        else:
            want = F["least"] if not paid or not F["most"] else F["most"]                 # his plan: the first one at the minimum, then the most a request allows
            if bal >= F["buffer"] + want and traded >= F["days"] and (not paid or since >= F["since"]) and (F["best"] is None or best <= F["best"] * since):
                ask = min(F["most"] or 1e9, bal - F["buffer"]); bal -= ask; paid.append((d, ask * F["share"])); since = best = traded = 0; floor = 100
                if F["count"] and len(paid) >= F["count"]: return path + [bal], ("live", d, paid)
        path.append(bal)
    return path, ("open", days, paid)


@tool("sim_account", "Simulate an eval or a funded account: pass odds, payouts, what each risk does", "Markets and money", params={
    "plan": {"type": "string", "enum": ["Builder 50K", "Builder 25K", "Rapid EOD 25K"]}, "stage": {"type": "string", "enum": ["eval", "funded"]}, "win": N(1, 99, "wins, in %"), "reward": N(.1, 20, "a win, in times the risk"),
    "risk": N(1, 5000, "lost on a losing trade, $"), "trades": N(1, 20, "trades a day", "integer"), "cost": N(0, 200, "fees a trade, $"), "days": N(5, 250, "trading days", "integer"), "profit": N(-5000, 50000, "profit so far, $"), "room": N(1, 5000, "room to the floor now, $")})
def sim_account(ctx, plan="Builder 50K", stage="eval", win=45, reward=1.5, risk=None, trades=1, cost=5, days=60, profit=0, room=None):
    P = plans()[plan]; funded = stage == "funded"; guess = risk is None; risk = risk or P["room"] / 10; room = room or P["room"]; edge = win / 100 * reward * risk - (1 - win / 100) * risk - cost
    run = lambda k, n: play(lambda r: life(r, P, funded, win / 100, reward, k, trades, cost, days, profit, room), n)
    b, some, o = run(risk, RUNS); n = len(o); share = lambda w: sum(x[0] == w for x in o) / n; first = [x[2][0][0] for x in o if x[2]]; good = (lambda x: bool(x[2])) if funded else (lambda x: x[0] == "passed")
    sizes = [[usd(k), round(100 * sum(map(good, l)) / len(l))] for k in (risk / 2, risk, risk * 2, risk * 3) for l in [o if k == risk else run(k, 500)[2]]]
    if funded:
        got = [sum(a for _, a in x[2]) for x in o]; odds = {"At least one payout": len(first) / n, "Account lost": share("lost")}
        s = f"{plan} funded, {days} trading days: at least one payout in {in100(len(first) / n)} of 100 tries" + (f", usually on day {sorted(first)[len(first) // 2]}" if first else "") + f"; on average {usd(sum(got) / n)} reaches you. The account is lost in {in100(share('lost'))} of 100."
        parts = [("Paid, still alive", sum(bool(x[2]) and x[0] != "lost" for x in o) / n), ("Paid, then lost", sum(bool(x[2]) and x[0] == "lost" for x in o) / n), ("Lost, no payout", sum(not x[2] and x[0] == "lost" for x in o) / n), ("No payout yet", sum(not x[2] and x[0] != "lost" for x in o) / n)]
    else:
        t = sorted(x[1] for x in o if x[0] == "passed"); odds = {"Passes": share("passed"), "Fails": share("lost"), "Still going": share("open")}; parts = [("Passes", share("passed")), ("Fails", share("lost")), ("Still going", share("open"))]
        s = f"{plan} eval, {days} trading days: it passes in {in100(odds['Passes'])} of 100 tries" + (f", usually on day {t[len(t) // 2]}" if t else "") + f", and fails in {in100(odds['Fails'])}."
    s += f" The average trade is worth {usd(edge) if abs(edge) >= 1 else 'nothing'} after fees." + (f" Risking {usd(risk)} a trade is only my example number." if guess else "") + " The same at other risks: " + ", ".join(f"{k} {v} of 100" for k, v in sizes) + ". That is how the maths behaves, not a size to use."
    uses = {"plan": f"{plan} {stage}", "wins": f"{win:g}%", "a win": f"{reward:g} times the risk", "risk a trade": usd(risk), "trades a day": trades, "fees a trade": usd(cost), "profit so far": usd(profit), "room": usd(room), "not in the model": "open losses during a trade, news, a change in the market"}
    return done(s, odds, b, some, split(f"{plan} {stage}: {days} days", parts, n), uses, "the plan, wins, size of a win, risk, trades a day, fees, days, profit so far, room", by_risk={"kind": "bars", "title": "In 100 tries that work, by risk a trade", "unit": "", "data": {"items": sizes}, "from": "A model: at least 500 tries each"}, source="docs/ACCOUNT_RULES.md")


# ------------------------------------------------------------------ an agency month
@tool("sim_agency", "Simulate agency months: calls to clients to dollars", "Agency", params={
    "calls": N(1, 300, "calls a working day", "integer"), "months": N(1, 36, "months", "integer"), "reach": N(1, 100, "calls that reach the owner, in %"), "look": N(1, 100, "owners who agree to look, in %"), "buy": N(1, 100, "who buy after looking, in %"),
    "setup": N(0, 1e5, "paid at the start, $"), "care": N(0, 1e4, "paid a month, $"), "goal": N(1, 1e6, "a month to reach, $")})
def sim_agency(ctx, calls=5, months=6, reach=None, look=None, buy=None, setup=1500, care=79, goal=5000):
    A = json.loads((ROOT / "agency/pricing.json").read_text("utf-8"))["assumptions"]; days = A["working_days_per_month"]; reach, look, buy = reach or 100 / A["dials_per_conversation"], look or 100 / A["conversations_per_demo_view"], buy or 100 / A["demo_views_per_sale"]
    p, fee = reach * look * buy / 1e6, 1 - A["stripe_fee"]
    def one(r):
        have, path, sold = 0, [], []
        for _ in range(months): new = sum(r.random() < p for _ in range(calls * days)); have = sum(r.random() > A["care_churn_per_month"] for _ in range(have)) + new; sold.append(new); path.append((new * setup + have * care) * fee)
        return path, (sold, path[-1] >= goal, sum(path))
    b, some, o = play(one, 1000); n = len(o); b["x"] = [i + 1 for i in b["x"]]; none = sum(x[0][0] == 0 for x in o) / n; hit = sum(x[1] for x in o) / n; mid = sorted(x[2] for x in o)[n // 2]; month = calls * days
    s = f"{calls} calls a working day is {month} a month: about {month * reach / 100:.0f} talks, {month * reach * look / 1e4:.0f} who look, {month * p:.1f} new clients. Month {months} brings {usd(b['mid'][-1])} in the middle run, {usd(b['low'][-1])} in an unlucky one, {usd(b['high'][-1])} in a lucky one; {usd(mid)} in all. {usd(goal)} in that month happens in {in100(hit)} of 100 tries, and a first month with no client at all in {in100(none)}. The call rates are estimates until your own calls replace them."
    uses = {"calls a day": calls, "working days a month": days, "reach the owner": pct(reach / 100), "agree to look": pct(look / 100), "buy": pct(buy / 100), "to start": usd(setup), "each month": usd(care), "clients who leave a month": pct(A["care_churn_per_month"]), "card fees": pct(A["stripe_fee"])}
    v = {"kind": "bars", "title": "One average month", "unit": "", "from": f"A model: {n:,} tries", "data": {"items": (I := [["Calls", month], ["Talks", round(month * reach / 100)], ["Looked", round(month * reach * look / 1e4)], ["Clients", round(month * p, 1)]]), "holo": {"kind": "funnel", "data": {"items": I}}}}
    return done(s, {f"{usd(goal)} in month {months}": hit, "No client in month 1": none}, b, some, v, uses, "calls a day, the three rates, the prices, the months, the goal", over_time=fan("Dollars a month", b, "$", "Month", n), source="agency/pricing.json, docs/AGENCY.md")


# ------------------------------------------------------------------ plain odds
def dice_sums(n):
    s = {0: 1}
    for _ in range(n): s = {t: sum(s.get(t - f, 0) for f in range(1, 7)) for t in range(min(s) + 1, max(s) + 7)}
    return s
def streak(n, k, p):
    """chance of k in a row somewhere in n tries, exact"""
    at, hit = [1.0] + [0.0] * (k - 1), 0.0
    for _ in range(n): hit += at[-1] * p; at = [sum(at) * (1 - p)] + [x * p for x in at[:-1]]
    return hit


@tool("sim_odds", "Work out odds: coins, dice, streaks, waiting in line", "Research", params={
    "kind": {"type": "string", "enum": ["coins", "dice", "six", "streak", "line"]}, "n": N(1, 1000, "how many", "integer"), "k": N(0, 6000, "how many to hit", "integer"), "p": N(0, 100, "chance of one, in %"), "exactly": {"type": "boolean"},
    "hour": N(1, 1000, "people an hour"), "minutes": N(.1, 240, "minutes each"), "staff": N(1, 50, "people serving", "integer"), "wait": N(1, 480, "too long, minutes")}, need=["kind"])
def sim_odds(ctx, kind, n=None, k=None, p=50, exactly=False, hour=20, minutes=5, staff=2, wait=10):
    if kind == "line":
        def one(r):
            free, t, w = [0.0] * staff, 0.0, []
            while (t := t + r.expovariate(hour / 60)) < 240: i = min(range(staff), key=free.__getitem__); go = max(t, free[i]); w.append(go - t); free[i] = go + r.expovariate(1 / minutes)
            return w or [0], w or [0]
        b, some, o = play(one, 400); w = [x for y in o for x in y]; late = sum(x > wait for x in w) / len(w); busy = hour * minutes / 60 / staff
        return done(f"{hour:g} people an hour, about {minutes:g} minutes each, {staff} serving: the average wait is {sum(w) / len(w):.0f} minutes, and {in100(late)} of 100 people wait more than {wait:g}." + (" More people come than can be served, so the line only grows." if busy >= 1 else ""), {f"Waits over {wait:g} minutes": late}, b, some,
                    split(f"Waiting over {wait:g} minutes", [("Waits longer", late), ("Fine", 1 - late)], 400), {"people an hour": hour, "minutes each": minutes, "serving": staff, "length": "4 hours, 400 days"}, "people an hour, minutes each, how many serve, what is too long")
    if kind == "coins" or kind == "streak":
        n = n or 10; k = min(k if k is not None else (n + 1) // 2 if kind == "coins" else 5, n); q = p / 100
        if kind == "coins": f = lambda i: math.comb(n, i) * q ** i * (1 - q) ** (n - i); exact = f(k) if exactly else sum(map(f, range(k, n + 1))); what = f"{'exactly' if exactly else 'at least'} {k} out of {n}"; hit = lambda r: (c := sum(r.random() < q for _ in range(n))) == k or (c > k and not exactly)
        else:
            if not k: raise Refused("A streak needs at least 1 in a row.", "bad_input")
            exact, what = streak(n, k, q), f"{k} in a row somewhere in {n}"
            def hit(r):
                run = 0
                for _ in range(n):
                    run = run + 1 if r.random() < q else 0
                    if run == k: return True
                return False
        uses, change = {"tries": n, "needed": k, "chance of one": pct(q)}, "how many, how many to hit, the chance of one"
    else:
        n = min(n or 2, 50)
        if kind == "six": exact, what, hit, uses = 1 - (5 / 6) ** n, f"at least one six in {n} roll{'s' * (n > 1)}", lambda r: any(r.randrange(6) == 5 for _ in range(n)), {"rolls": n}
        else:
            k = 7 if k is None else k; s = dice_sums(n); exact = sum(v for t, v in s.items() if t == k or (t > k and not exactly)) / 6 ** n; what = f"{k}{'' if exactly else ' or more'} with {n} {'die' if n == 1 else 'dice'}"; uses = {"dice": n, "total": k}
            hit = lambda r: (c := sum(r.randint(1, 6) for _ in range(n))) == k or (c > k and not exactly)
        change = "how many dice, the total"
    def one(r): h = hit(r); return [int(h)], h
    _, _, o = play(one); tried = sum(o) / len(o); so = [sum(o[:i]) / i * 100 for i in (10, 30, 100, 300, 1000, 2000)]
    say = f"The chance of {what} is {exact * 100:.3g}%" + (f", about 1 in {1 / exact:,.0f}" if 0 < exact < .5 else "") + f". I also tried it {len(o):,} times and it happened in {tried * 100:.3g}%."
    return done(say, {what: exact}, {"x": [10, 30, 100, 300, 1000, 2000], "low": so, "mid": so, "high": so}, [], split(what[0].upper() + what[1:], [("Happens", exact), ("Does not", 1 - exact)], len(o)), uses, change, exact=exact, tried=tried)


# ------------------------------------------------------------------ physics worth looking at
@tool("sim_physics", "Simulate a throw, a fall or two nearly equal pendulums", "Research", params={"kind": {"type": "string", "enum": ["throw", "fall", "pendulum"]}, "speed": N(1, 1000, "miles an hour"), "angle": N(1, 89, "degrees up"), "height": N(0, 30000, "feet"), "gravity": N(.1, 30, "1 = Earth")}, need=["kind"])
def sim_physics(ctx, kind, speed=60, angle=45, height=None, gravity=1):
    g, FT = 9.81 * gravity, .3048
    if kind == "pendulum":
        def swing(a):                                       # two equal arms and weights, small steps (Runge-Kutta)
            def d(s):
                a, b, u, v = s; c = a - b; m = 3 - math.cos(2 * c)
                return u, v, (-3 * g * math.sin(a) - g * math.sin(a - 2 * b) - 2 * math.sin(c) * (v * v + u * u * math.cos(c))) / m, 2 * math.sin(c) * (2 * u * u + 2 * g * math.cos(a) + v * v * math.cos(c)) / m
            s, h, out = (math.radians(a), math.radians(a), 0, 0), .005, []
            for i in range(4001):
                if i % 100 == 0: out.append(s[1])
                k1 = d(s); k2 = d([x + h / 2 * y for x, y in zip(s, k1)]); k3 = d([x + h / 2 * y for x, y in zip(s, k2)]); k4 = d([x + h * y for x, y in zip(s, k3)]); s = [x + h / 6 * (p + 2 * q + 2 * r + t) for x, p, q, r, t in zip(s, k1, k2, k3, k4)]
            return out
        A, B = swing(120), swing(120.1); far = [abs(math.degrees(math.remainder(x - y, math.tau))) for x, y in zip(A, B)]; t = next((i / 2 for i, x in enumerate(far) if x > 30), None); some = [[round(math.degrees(x), 1) for x in y] for y in (A, B)]
        say = "Two double pendulums start one tenth of a degree apart. " + (f"After {t:g} seconds they are more than 30 degrees apart: a tiny difference at the start makes the end impossible to guess." if t else "In 20 seconds they stay close."); pts = [[f"{i / 2:g} s", round(x, 1)] for i, x in enumerate(far)][::2]; uses, change, unit, title = {"start": "120 and 120.1 degrees", "gravity": f"{gravity:g} x Earth"}, "the gravity", "", "Degrees apart, second by second"
    else:
        m, drag = .145, .5 * 1.2 * .35 * math.pi * .0366 ** 2 / .145                              # a baseball in air at sea level
        v0, up = (speed * .44704, math.radians(angle)) if kind == "throw" else (0, 0); h = height if height is not None else 5 if kind == "throw" else 100
        def fly(v, a, air=drag):
            x, y, vx, vy, t, out = 0.0, h * FT, v * math.cos(a), v * math.sin(a), 0.0, [(0, h, 0)]
            while y > 0 or t == 0: s = math.hypot(vx, vy); vx -= air * s * vx * .005; vy -= (g + air * s * vy) * .005; x += vx * .005; y += vy * .005; t += .005; out.append((x / FT, max(0, y / FT), t))
            return out, math.hypot(vx, vy) / .44704
        path, hit = fly(v0, up); bare, bhit = fly(v0, up, 0); i = [round(j * (len(path) - 1) / 14) for j in range(15)]; top = max(p[1] for p in path); some = [[round(path[j][1], 1) for j in i]]; unit = ""
        if kind == "throw": say = f"Thrown at {speed:g} mph, {angle:g} degrees up: it lands {path[-1][0]:,.0f} feet away after {path[-1][2]:.1f} seconds and reaches {top:,.0f} feet. Without air it would go {bare[-1][0]:,.0f} feet."; pts = [[f"{path[j][0]:.0f} ft", round(path[j][1], 1)] for j in i]; title = "Height in feet along the way"
        else: say = f"Dropped from {h:,g} feet: it lands after {path[-1][2]:.1f} seconds at {hit:.0f} mph. Without air it would hit at {bhit:.0f} mph."; pts = [[f"{path[j][2]:.1f} s", round(path[j][1], 1)] for j in i]; title = "Height in feet, second by second"
        uses, change = {**({"speed": f"{speed:g} mph", "angle": f"{angle:g} degrees"} if kind == "throw" else {}), "from": f"{h:,g} feet up", "the object": "a baseball in air at sea level", "gravity": f"{gravity:g} x Earth"}, "the speed, the angle, the height, the gravity" if kind == "throw" else "the height, the gravity"
    y = [p[1] for p in pts]; return done(say, {}, {"x": [p[0] for p in pts], "low": y, "mid": y, "high": y}, some, {"kind": "line", "title": title, "unit": unit, "data": {"points": pts}, "from": "The laws of motion, worked out here"}, uses, change)


# ------------------------------------------------------------------ his words -> the right simulation with his numbers
NUM = r"(\d+(?:\.\d+)?)"
def _n(rx, t, k=1): m = re.search(rx, t); return float(m[k]) if m else None
def _some(**a): return {k: int(v) if k in INTS else v for k, v in a.items() if v is not None}
INTS = {"months", "trades", "days", "calls", "n", "k", "staff"}
WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twenty": 20, "a dozen": 12}
HEAR = r"(?:simulat|what if (?:i|we|my)\b.*\$\d|(?:odds|chances?|probability) (?:of|that|to)\b.*\b(?:heads|tails|coins?|flips?|dice|die|rolls?|sixes|six|in a row|streak|eval|funded|payout)|how long (?:until|till|to|would|will).*\$\d.*(?:a month|/mo|per month)|\b(?:throw|toss)(?:ing)? a ball\b|\bdropp?(?:ed)? .*\b(?:feet|ft)\b|double pendulum)"


def from_words(text):
    """("sim_money", {...}) or None when it is not a simulation; raises Refused with what to say when a number is missing"""
    t = text.lower().replace("’", "'"); t = re.sub(r"(\d),(?=\d{3}\b)", r"\1", t); t = re.sub(r"\$? ?" + NUM + r"( ?k)? ?(?:dollars?|bucks|usd)\b", r"$\1\2", t)      # as it is spoken: 400 dollars
    t = re.sub(NUM + r" ?k\b(?! (?:eval|funded|account))(?<!25k)(?<!50k)", lambda m: str(float(m[1]) * 1000), t); t = re.sub(r"\b(" + "|".join(WORDS) + r")\b(?! month)", lambda m: str(WORDS[m[1]]), t) if not re.search(r"\bat least (?:one|a) six\b", t) else t
    if not re.search(HEAR, t): return None
    years = _n(NUM + r" ?(?:years?|yrs?)\b", t); months = _n(NUM + r" ?(?:months?|mos?)\b", t) or (years and years * 12); goal = _n(r"(?:goal(?: of)?|reach|get to|hit|until i have|save up) \$?" + NUM, t); win = _n(NUM + r" ?(?:%|percent) ?(?:of the time |chance of )?(?:win|wins|winners|win rate)\b", t) or _n(r"win(?:s|ning)?(?: rate)?(?: of| is| at)? " + NUM + r" ?(?:%|percent)", t)
    if re.search(r"pendulum", t): return "sim_physics", {"kind": "pendulum"}
    if re.search(r"\b(throw|toss|thrown|throwing|tossing)\b", t) and re.search(r"mph|miles an hour|ball|degrees", t): return "sim_physics", _some(kind="throw", speed=_n(NUM + r" ?(?:mph|miles)", t), angle=_n(NUM + r" ?degrees", t), height=_n(r"from " + NUM + r" ?(?:feet|ft)", t))
    if re.search(r"\b(drop|fall|falls|dropped|dropping)\b", t) and re.search(r"feet|ft\b", t): return "sim_physics", _some(kind="fall", height=_n(NUM + r" ?(?:feet|ft)", t))
    if re.search(r"\b(line|queue|waiting room)\b", t) and re.search(r"an hour|per hour|minutes", t): return "sim_odds", _some(kind="line", hour=_n(NUM + r" ?(?:people|customers|clients|cars|patients)?,? (?:an|per|every) hour", t), minutes=_n(NUM + r" ?minutes?(?: each| per)?", t), staff=_n(NUM + r" ?(?:staff|cashiers?|workers?|barbers?|serving|people serving|counters?)", t))
    if re.search(r"in a row|streak", t): return "sim_odds", _some(kind="streak", k=_n(NUM + r" ?(?:\w+ ){0,2}?(?:in a row|straight)", t) or _n(r"streak of " + NUM, t) or _n(NUM + r"[- ](?:\w+[- ])?streak", t), n=_n(r"(?:in|out of|over) " + NUM + r" ?(?:trades?|tries|flips?|games?|days?|rolls?|calls?)", t), p=(100 - win if win and re.search(r"los(?:s|ses|ing|ers)", t) else win) or _n(NUM + r" ?(?:%|percent)", t))
    if re.search(r"\b(coins?|heads|tails|flips?)\b", t): return "sim_odds", _some(kind="coins", k=_n(NUM + r" ?(?:heads|tails)", t), n=_n(r"(?:in|out of|with|flip(?:ping)?) " + NUM, t), exactly=True if "exactly" in t else None)
    if re.search(r"at least (?:one|a|1) six|\ba six\b", t): return "sim_odds", _some(kind="six", n=_n(r"(?:in|with) " + NUM, t) or next((WORDS[w] for w in WORDS if re.search(rf"in {w}\b", t)), None))
    if re.search(r"\b(dice|die)\b", t): return "sim_odds", _some(kind="dice", n=_n(NUM + r" ?(?:dice|die)", t), k=_n(r"(?:rolling|roll|a|total(?: of)?|get|getting|exactly|least) (?:a |an )?" + NUM + r"(?! ?dic?e)", t), exactly=None if re.search(r"at least|or more|or higher", t) else True)
    if re.search(r"\b(eval|funded|payouts?|prop account|rapid|builder|atlas|zlarior)\b", t):
        plan = "Rapid EOD 25K" if "rapid" in t else "Builder 25K" if re.search(r"\b25k|\b25000|atlas", t) else "Builder 50K"
        return "sim_account", _some(plan=plan, stage="funded" if re.search(r"funded|payout|atlas", t) and not re.search(r"\beval\b|\bpass", t) else None, win=win, reward=_n(r"(?:1 ?(?:to|:) ?)" + NUM, t) or _n(NUM + r" ?(?:r\b|x\b|times)", t), risk=_n(r"risk(?:ing)?(?: of| is)? \$?" + NUM, t) or _n(r"\$" + NUM + r" ?(?:risk|a trade|per trade)", t), trades=_n(NUM + r" ?trades? (?:a|per|each) day", t), days=_n(NUM + r" ?(?:trading )?days", t), profit=_n(r"(?:up|profit(?: of)?|made) \$" + NUM, t), room=_n(r"room(?: of)? \$" + NUM, t) or _n(r"\$" + NUM + r" (?:of )?room", t))
    if re.search(r"\b(agency|calls?|cold call|clients?)\b", t): return "sim_agency", _some(calls=_n(NUM + r" ?(?:cold )?calls?(?: (?:a|per|each|every)\b)?", t), months=months, buy=_n(NUM + r" ?(?:%|percent) (?:buy|close|say yes)", t) or _n(r"clos(?:e|ing) (?:rate )?(?:of |at )?" + NUM + r" ?(?:%|percent)", t), reach=_n(NUM + r" ?(?:%|percent) (?:answer|pick up|reach)", t), setup=_n(r"\$" + NUM + r" ?(?:a |per )?(?:site|to start|setup|up ?front)", t), goal=goal)
    a = dict(months=months, goal=goal, apr=_n(NUM + r" ?(?:%|percent)", t)); WHAT = (("extra", r"second|extra|side|more (?:a|per) month|part[- ]time"), ("debt", r"debt|owe|owing|loan|credit card"), ("bills", r"bills?|rent|spend|expenses?|costs?|out a month|car payment"), ("income", r"mak(?:e|ing)|earn|income|salary|sav(?:e|ing)|put(?:ting)? away|bring|pay(?:ing)?\b"), ("start", r"have|saved|start|in the bank|savings"))
    for bit in re.split(r"[,;]|\band\b|\bwith\b|\bbut\b|\bwhile\b|\bif\b|\bthen\b|\bto (?=pay|reach|clear)|\bon (?=a |my |the )?(?=\$)", t):
        m = re.search(r"\$" + NUM, bit)
        if m and float(m[1]) != goal:
            k = next((k for k, w in WHAT if re.search(w, bit)), None); k = "income" if k == "debt" and re.search(r"pay(?:ing)?\b", bit) else "start" if k == "income" and re.search(r"already|\bhave\b", bit) else k
            if k and k not in a: a[k] = float(m[1])
    if not set(a) - {"months", "goal", "apr"}: raise Refused("I can simulate that with your numbers. Say it like: simulate saving $300 a month for 2 years; simulate a $4,000 debt at 24% and paying $250 a month; simulate the 50K eval with 45% wins; simulate 10 calls a day for the agency.", "bad_input")
    return "sim_money", _some(**a)


@tool("simulate", "Simulate it in your own words: money, an account, the agency, odds, physics", "Research", params={"about": {"type": "string", "maxLength": 600}}, need=["about"], hear=[r"(?P<about>.*" + HEAR + r".*)"])
def simulate(ctx, about):
    from . import tools
    got = from_words(about)
    if not got: raise Refused("That is not something I can simulate yet. I can do money, an eval or funded account, an agency month, odds, a throw or a fall.", "bad_input")
    t = tools.TOOLS[got[0]]; tools.check(t, got[1]); return {**t["fn"](ctx, **got[1]), "ran": got[0], "with": got[1]}
