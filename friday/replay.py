"""Strategies + bars + things that go wrong -> the same events the real bots write, on simulated accounts (env "sim"). Same input, same output. It has no way to reach a broker."""
import heapq
from . import ROOT, book as B, strategies, venues
from .journal import event


def feed(day, back=60, cut=()):
    """the repo's own NQ bars up to the close of `day`. cut = [(from, to)]: the feed was down then, for everybody"""
    import datetime as dt, pandas as pd
    end = int(dt.datetime.fromisoformat(day + "T16:05").replace(tzinfo=venues.cme_calendar.ET).timestamp()); out = {"now": end + 300, "day": day}
    for k in ("5m", "1m"):
        b = pd.read_csv(ROOT / f"data/NQ_{k}.csv"); b = b[(b.time < end) & (b.time > end - back * 86400)]
        for x, y in cut: b = b[~((b.time >= x) & (b.time < y))]
        out[k] = b.reset_index(drop=True)
    return out


def by_model(t): return t["model"]                                    # how the engine books today: the strategy's own result, whatever the account filled at
def by_fills(t): return t["own"]                                      # the repair: this account's own entry and exit


def run(names, f, accounts, faults=(), rule=by_fills, guard=True, days=None):
    """names: strategy names or objects with the same interface; accounts {acct: {strategy name: units}}; days = sessions to trade (default: the feed's last)
    faults: {"do": "down", "from", "to", "tells"} · {"do": "restart", "at", "tells"} · {"do": "twice"} an exit fill reported twice · {"do": "part", "first": n} an entry filled in two parts · {"do": "slip", "points": x}
            each may name an "acct" and a "strategy"; `tells` = the broker says afterwards what is held"""
    S = [strategies.all()[n] if isinstance(n, str) else n for n in names]; days = days or [f["day"]]; ev, Q, n = [], [], 0
    def push(t, turn, *a): nonlocal n; n += 1; heapq.heappush(Q, (t, turn, n, a))
    def hits(do, a, s): return next((x for x in faults if x["do"] == do and x.get("acct", a) == a and x.get("strategy", s) in (s, "")), None)
    for t, c in zip(f["5m"].time, f["5m"].close):
        if venues.day(int(t)) in days: [push(int(t) + 300, 0, "quote", r, float(c)) for r in sorted({r for s in S for r in s.READS})]
    q0 = Q[0][0] if Q else f["now"]
    for s in S:
        for acct, m in accounts.items():
            if m.get(s.NAME): ev += [event("beat", t, source=f"replay {s.BOT} {acct}", env="sim", acct=acct, bot=s.BOT, venue=s.VENUE, instrument=r) for t in (q0, f["now"]) for r in s.READS]      # the bot is up and reads this feed, trades or not
        for d in s.decide(f):
            if venues.day(d["at"]) in days: [push(d["at"], 2, "enter", s, d, a, m[s.NAME]) for a, m in accounts.items() if m.get(s.NAME)]
    for x in faults:
        if x["do"] in ("down", "restart"): push(x.get("from", x.get("at")), 1, "break", x)
    while Q:
        t, _, _, (what, *a) = heapq.heappop(Q); base = dict(source="replay", env="sim")
        gone = lambda acct: next((x["to"] for x in faults if x["do"] == "down" and x.get("acct", acct) == acct and x["from"] <= t < x["to"]), None)
        if what == "quote": ev.append(event("quote", t, by="feed", instrument=a[0], price=a[1], **base))
        elif what == "break":
            x = a[0]; ev.append(event(x["do"], t, acct=x.get("acct", ""), what="the link to the broker" if x["do"] == "down" else "the bot", **base)); back = x.get("to", t + 60)
            if x["do"] == "down": push(back, 1, "up", x)
            if x.get("tells"): push(back + 5, 4, "tell", x)
        elif what == "up": ev.append(event("up", t, acct=a[0].get("acct", ""), **base))
        elif what == "tell":
            for (_, acct, i), p in B.book(ev)["positions"].items():
                if a[0].get("acct", acct) == acct: ev.append(event("position", t, by="broker", acct=acct, instrument=i, known=True, qty=p["qty"], **base))
            for acct in accounts:
                if a[0].get("acct", acct) == acct and not any(e["type"] == "position" and e["acct"] == acct and e["at"] == t for e in ev): ev.append(event("position", t, by="broker", acct=acct, instrument="MNQ", known=True, qty=0, **base))
        elif what == "enter":
            s, d, acct, q = a; v = venues.get(s.VENUE); sid = f"{d['strategy']}@{d['at']}"; k = dict(base, venue=s.VENUE, acct=acct, bot=s.BOT, strategy=d["strategy"], instrument=d.get("instrument", s.INSTRUMENT), decision=sid)
            ev.append(event("decision", t, side=d["side"], qty=q, entry=d["entry"], stop=d["stop"], target=d["target"], inputs=d["inputs"], **k))
            ok, why = B.position_known(ev, "sim", acct) if guard else (True, ""); ev.append(event("risk", t, check="is the position known", ok=ok, why=why, **k))
            if not ok: ev.append(event("skip", t, why=why, cause="position unknown", **k)); continue
            o = f"{acct}.{sid}"; sign = 1 if d["side"] == "buy" else -1; slip = (hits("slip", acct, s.NAME) or {}).get("points", 0); px = d["entry"] + sign * slip
            ev += [event("order", t, side=d["side"], qty=q, kind="entry", order=o, **k), event("ack", t + 1, by="broker", order=o, **k)]
            part = hits("part", acct, s.NAME); cuts = [part["first"], q - part["first"]] if part and q > part["first"] else [q]
            ev += [event("fill", t + 1 + 2 * j, by="broker", order=o, fill=f"{o}.in{j}", side=d["side"], qty=c, price=px, **k) for j, c in enumerate(cuts)]
            push(max(d["exit_at"], t + 10), 3, "leave", s, d, acct, q, px, k, o)
        elif what == "leave":
            s, d, acct, q, px, k, o = a; v = venues.get(s.VENUE); sign = 1 if d["side"] == "buy" else -1; i = k["instrument"]; out = dict(side="sell" if sign > 0 else "buy", qty=q, price=d["exit"])
            x = event("fill", t, by="broker", order=o + ".x", fill=o + ".out", seen=gone(acct), **out, **k); ev.append(x)          # the stop sits at the broker: it fills although we are cut off, we only hear it later
            if hits("twice", acct, s.NAME): ev.append(event("fill", t, by="broker", order=o + ".x", fill=o + ".out", seen=t + 30, uid=x["uid"] + "again", again=True, **out, **k))
            cost = v.fee(i, q, d["entry"]) + v.fee(i, q, d["exit"]); T = {"model": v.money(i, sign, q, d["entry"], d["exit"]) - cost, "own": v.money(i, sign, q, px, d["exit"]) - cost}
            ev.append(event("close", t, usd=round(rule(T), 2), reason=d["reason"], qty=q, basis="fills" if rule is by_fills else "model", **k))
    return ev
