"""Six layers of checks over the shared record. Pure: (events, now) -> findings. A check that cannot tell says "unknown", it never guesses.

A finding = {check, layer, level: bad | warn | unknown, key (stable: the same fault keeps its key), say, bots, accts, usd, evidence: [event ids], fix}
To add a check: @check("layer") def name(c): yield c.find(...). c.ev = the events, c.now, c.env, c.book, c.of(type), c.cfg (the limits below)."""
import collections, statistics
from . import book as B, venues
from .book import eid
from .venues import usd, when

LAYERS = ("data", "decisions", "execution", "risk", "accounting", "operations")
LIMITS = dict(quote_gap_s=900, bars_old_h=30, clock_s=2, jump=.03, ack_s=15, slip_usd=10.0, usd=5.0, group_max=2.0, event_max=3, silent_s=1800, inactive_days=7)
CHECKS = []


def check(layer):
    def wrap(fn): CHECKS.append((layer, fn)); return fn
    return wrap


class Ctx:
    def __init__(self, events, now, env, cfg): self.ev, self.now, self.env, self.cfg = events, now, env, {**LIMITS, **(cfg or {})}; self.book = B.book(events); self.layer = self.check = ""
    def of(self, *types): return [e for e in self.ev if e["type"] in types]
    def find(self, key, say, ev=(), level="bad", money=None, fix="", **more):
        ev = list(ev); return dict(check=self.check, case=more.pop("case", self.check), layer=self.layer, level=level, env=self.env, key=f"{self.env}:{self.check}:{key}", say=venues.plain(say), usd=None if money is None else round(money, 2), fix=fix, evidence=[eid(e) for e in ev][:40],
                                   bots=sorted({e["bot"] for e in ev if e["bot"]}), accts=sorted({e["acct"] for e in ev if e["acct"]}), at=max((e["at"] for e in ev), default=self.now), **more)
    def users(self, instrument):
        """every signal and fill of the bots that read this price feed"""
        g = lambda i, v: (venues.get(v).parse(i) or {}).get("group"); return {e["bot"]: e for e in self.of("decision", "skip", "beat") if e["bot"] and g(e["instrument"], e["venue"]) == g(instrument, "futures")}


def run(events, now, env="live", cfg=None):
    c = Ctx([e for e in events if e["env"] == env], now, env, cfg); out = []
    for c.layer, fn in CHECKS: c.check = fn.__name__; out += list(fn(c))
    return sorted(out, key=lambda f: (("bad", "warn", "unknown").index(f["level"]), -abs(f["usd"] or 0), -f["at"]))


# ---- data
def _feeds(c):
    F = collections.defaultdict(list)
    for e in c.of("quote"): F[e["instrument"], e["source"], e["venue"]].append(e)
    return F.items()


@check("data")
def quote_gap(c):
    """no price for too long while the market was open; it hits every bot that reads this feed"""
    for (i, _, v), q in _feeds(c):
        for a, b in zip(q, q[1:]):
            n = sum(venues.get(v).open_at(t) for t in range(int(a["at"]), int(b["at"]), 300)) * 300
            if n > c.cfg["quote_gap_s"]:
                hit = c.users(i); yield {**c.find(f"{i}:{int(a['at'])}", f"No {i} price for {n // 60} minutes from {when(a['at'])}. Every bot that reads this feed was blind.", [a, b]), "bots": sorted(hit), "accts": sorted({e["acct"] for e in c.of("decision", "skip", "beat") if e["bot"] in hit and e["acct"]})}


@check("data")
def quote_stale(c):
    for (i, s, v), q in _feeds(c):
        e = q[-1]; n = sum(venues.get(v).open_at(t) for t in range(int(e["at"]), int(c.now), 3600))
        if e["data"].get("last") and n > c.cfg["bars_old_h"]: yield {**c.find(f"{i}:{s}", f"The {i} price file ends {when(e['at'])}: {n} market hours are missing. New bars come only from the PC.", [e], "warn", fix="The PC has to be on; then the nightly data pull."), "bots": sorted(c.users(i))}
        old = [x for x in q if x["seen"] and x["seen"] - x["at"] > c.cfg["quote_gap_s"] + x["data"].get("bar_s", 0)]
        if old: yield c.find(f"{i}:{s}:late", f"{len(old)} {i} prices arrived more than {c.cfg['quote_gap_s'] // 60} minutes old.", old)


@check("data")
def clock(c):
    bad = [e for e in c.ev if e["seen"] and e["at"] - e["seen"] > c.cfg["clock_s"]]
    if bad: yield c.find(bad[0]["source"], f"{len(bad)} events carry a time later than the moment they were received (worst {max(e['at'] - e['seen'] for e in bad):.0f} s): one of the two clocks is wrong.", bad)


@check("data")
def price(c):
    """a price that cannot exist, or a jump between two bars"""
    for e in c.of("fill", "quote"):
        p, v = e["data"].get("price"), venues.get(e["venue"])
        if v.parse(e["instrument"]) and not e["data"].get("avg") and not v.good_price(e["instrument"], p): yield c.find(eid(e), f"{e['instrument']} at {p:g} is not a price that market can print.", [e])
    for (i, _, v), q in _feeds(c):
        for a, b in zip(q, q[1:]):
            if abs(b["data"]["price"] / a["data"]["price"] - 1) > c.cfg["jump"]: yield c.find(f"{i}:{int(b['at'])}", f"{i} jumps from {a['data']['price']:g} to {b['data']['price']:g} between two prices: a contract change or a bad tick.", [a, b])


@check("data")
def instrument(c):
    for e in c.of("decision", "order", "fill"):
        m = venues.get(e["venue"]).parse(e["instrument"])
        if not m: yield c.find(eid(e), f"{e['instrument'] or 'No instrument'} is not a name the {e['venue']} market knows.", [e])
        elif m.get("expires") and e["session"] > m["expires"]: yield c.find(eid(e), f"{e['instrument']} was used on {e['session']}, after it expired on {m['expires']}: the contract roll was missed.", [e])


@check("data")
def shut(c):
    bad = [e for e in c.of("fill") if not venues.get(e["venue"]).open_at(e["at"])]
    if bad: yield c.find(eid(bad[0]), f"{len(bad)} fills carry a time when the market was shut.", bad)


# ---- decisions
@check("decisions")
def missing_input(c):
    for e in c.of("decision"):
        gone = [k for k, v in (e["data"].get("inputs") or {}).items() if v is None] + (["stop"] if "stop" in e["data"] and e["data"]["stop"] is None else [])
        if gone: yield c.find(f"{e['acct']}:{e['decision']}", f"{e['strategy']} gave a signal without: {', '.join(gone)}.", [e])


@check("decisions")
def no_signal(c):
    """a fill nobody decided"""
    for (_, a, d), t in c.book["decisions"].items():
        if t["fills"] and "decision" not in t: yield c.find(f"{a}:{d}", f"{a} has a fill for {d}, and no signal on record asked for it.", t["fills"])
    lone = [e for e in c.of("fill") if not e["decision"] and e["by"] != "owner"]
    if lone: yield c.find(f"{lone[0]['acct']}:lone", f"{len(lone)} fills belong to no signal and no hand trade on record.", lone)


@check("decisions")
def not_taken(c):
    """signals an account did not take although no rule held them back"""
    R = collections.defaultdict(list)
    for e in c.of("skip"): R[e["data"].get("cause")].append(e)
    if u := R.get("unknown"): yield c.find("unknown", f"{len(u)} signals were not traded and no record says why.", u, "unknown", money=-sum(e["data"].get("would_have") or 0 for e in u), fix="The PC writes a line for every signal it holds back; that line has to reach the day folder.")


@check("decisions")
def version_change(c):
    V = collections.defaultdict(dict)
    for e in c.of("decision"):
        if e["version"]: V[e["strategy"]].setdefault(e["version"], e)
    for s, v in V.items():
        if len(v) > 1: yield c.find(f"{s}:{len(v)}", f"{s} ran on {len(v)} versions of its rules: results from before and after do not add up as one strategy.", v.values(), "warn")


@check("decisions")
def conflict(c):
    """long and short the same thing at the same time, on any two accounts (the prop firm bans it across all of them)"""
    held = collections.defaultdict(lambda: collections.defaultdict(int)); told = set(); once = {(e["acct"], e["fill"]): e for e in reversed(c.of("fill"))}
    for e in sorted(once.values(), key=lambda e: (e["at"], e["data"]["side"])):
        m = venues.get(e["venue"]).parse(e["instrument"])
        if not m or e["venue"] != "futures": continue
        h = held[m["group"]]; h[e["acct"]] += (1 if e["data"]["side"] == "buy" else -1) * e["data"]["qty"]
        if any("close" in t and not B.own_exit_known(t) for t in c.book["decisions"].values() if e in t["fills"]): h[e["acct"]] = 0           # no exit on record: cannot say it is still held
        L, S = [a for a, n in h.items() if n > 0], [a for a, n in h.items() if n < 0]
        if L and S and (k := (m["group"], e["session"])) not in told: told.add(k); yield c.find(f"{k[0]}:{k[1]}", f"{', '.join(L)} was long and {', '.join(S)} short {m['group']} at the same time ({when(e['at'])}).", [e])


# ---- execution
@check("execution")
def order_flow(c):
    """slow answers, the same order sent twice, orders refused, orders nobody finished"""
    O = collections.defaultdict(list)
    for e in c.ev:
        if e["order"]: O[e["acct"], e["order"]].append(e)
    sent = collections.defaultdict(list)
    for (a, o), g in O.items():
        t = {e["type"]: e for e in g}; q = t.get("order")
        if q: sent[a, q["decision"], q["data"]["side"], q["data"].get("kind")].append(q)
        if q and "ack" in t and (n := t["ack"]["at"] - q["at"]) > c.cfg["ack_s"]: yield c.find(f"{a}:{o}:ack", f"The broker needed {n:.0f} s to confirm order {o}.", [q, t["ack"]], "warn")
        if "reject" in t: yield c.find(f"{a}:{o}:no", f"Order {o} was refused: {t['reject']['data'].get('why', 'no reason given')}.", g)
        got = {e["fill"]: e["data"]["qty"] for e in g if e["type"] == "fill"}
        if q and 0 < sum(got.values()) < q["data"]["qty"]: yield c.find(f"{a}:{o}:part", f"Order {o} got {sum(got.values())} of {q['data']['qty']}" + (", the rest was cancelled." if "cancel" in t else ", and nothing says what became of the rest."), g, "warn" if "cancel" in t else "bad")
        if q and not got and not {"reject", "cancel"} & set(t): yield c.find(f"{a}:{o}:lost", f"Order {o} was sent and nothing came back: it may still be working.", g, "unknown")
    for (a, d, *_), q in sent.items():
        if len(q) > 1 and d: yield c.find(f"{a}:{d}:twice", f"The same order for {d} was sent {len(q)} times.", q)


@check("execution")
def slippage(c):
    """a fill far from the price the signal asked for, or far from what another account got on the same signal"""
    G = collections.defaultdict(list)
    for (_, a, d), t in c.book["decisions"].items():
        if t["fills"] and "decision" in t: G[d].append((a, t))
    for d, g in G.items():
        want = next((t["decision"]["data"]["entry"] for _, t in g if t["decision"]["data"].get("entry") is not None), None); base = want if want is not None else statistics.median_low([t["fills"][0]["data"]["price"] for _, t in g])
        for a, t in g:
            f = t["fills"][0]; n = -venues.get(t["venue"]).money(t["instrument"], 1 if f["data"]["side"] == "buy" else -1, f["data"]["qty"], base, f["data"]["price"]); o = next((e for e in t["events"] if e["type"] == "order"), None)
            why = f"The order left {o['at'] - t['decision']['at']:.0f} seconds after the signal and filled {f['at'] - o['at']:.0f} seconds later." if o else "The send and answer times are not on record, so the reason is open."
            if n < -c.cfg["slip_usd"]: yield c.find(f"{a}:{d}", f"{a} paid ${-n:.2f} more than {'the signal asked' if want is not None else 'another account'} on {d} ({venues.px(f['data']['price'])} against {venues.px(base)}). {why}", [f, t["decision"]], "warn", money=n)


@check("execution")
def lost_link(c):
    """a lost connection or restart, and nobody asked the broker afterwards what is held"""
    for a in {e["acct"] for e in c.of("fill", "position", "order") if e["acct"]}:
        ok, why = B.position_known(c.ev, c.env, a)
        if not ok: yield {**c.find(a, f"{a}: {why}. No new entry until it does.", [e for e in c.of("down", "restart") if e["acct"] in ("", a)][-1:]), "accts": [a], "bots": sorted({e["bot"] for e in c.ev if e["acct"] == a and e["bot"]})}


# ---- risk
@check("risk")
def position_gap(c):
    for (_, a, i), p in c.book["positions"].items():
        if p["broker"] is not None and not any(f["at"] > p["broker_at"] for f in c.of("fill") if f["acct"] == a and f["instrument"] == i) and p["broker"] != p["qty"]:
            yield {**c.find(f"{a}:{i}", f"{a}: our fills add up to {p['qty']:+g} {i}, the broker says {p['broker']:+g}.", [e for e in c.of("position", "fill") if e["acct"] == a and e["instrument"] == i])}


@check("risk")
def too_much(c):
    """the most that was ever held at once in things that move together, on one account"""
    top = {}; H = collections.defaultdict(float)
    known = {eid(f) for t in c.book["decisions"].values() if B.own_exit_known(t) or "close" not in t for f in t["fills"]}; seen = set()
    for e in c.of("fill", "settle"):
        v = venues.get(e["venue"])
        if e["type"] == "settle":
            for k in [k for k in H if k[1] == (v.parse(e["instrument"] + ":yes") or {}).get("group")]: H[k] = 0
            continue
        m = v.parse(e["instrument"]); f = (e["acct"], e["fill"])
        if not m or eid(e) not in known or f in seen: continue
        seen.add(f); k = (e["acct"], m["group"], e["venue"]); H[k] += m["weight"] * e["data"]["qty"] * (1 if e["data"]["side"] == "buy" else -1)
        if abs(H[k]) > abs(top.get(k, (0,))[0]): top[k] = (H[k], e)
    for (a, g, v), (n, e) in top.items():
        lim = c.cfg["event_max"] * 10 if v == "kalshi" else c.cfg["group_max"]
        if abs(n) > lim: yield c.find(f"{a}:{g}", f"{a} held {abs(n):g} {g} at once, all bots together; its limit is {lim:g}.", [x for x in c.of("fill") if x["acct"] == a and x["session"] == e["session"]])


# ---- accounting
@check("accounting")
def double_fill(c):
    for x in c.book["double"]: yield c.find(f"{x['acct']}:{x['fill']}", f"Fill {x['fill']} came in twice. It is counted once.", [e for e in c.of("fill") if e["fill"] == x["fill"] and e["acct"] == x["acct"]], "warn")


@check("accounting")
def booked_wrong(c):
    """the bot's booked dollars against what the account's own fills say"""
    for (_, a, d), t in c.book["decisions"].items():
        if "close" not in t: continue
        n, how, why = B.own_result(t); x = t["close"]["data"]
        if n is not None and x.get("basis") != "broker" and abs(n - x["usd"]) > c.cfg["usd"]:
            yield c.find(f"{a}:{d}", f"{a}, {d}: the bot booked {usd(x['usd'])}, the account's own numbers give {usd(n)} ({why}).", [t["decision"], *t["fills"], t["close"]] if "decision" in t else [*t["fills"], t["close"]],
                         "bad" if how == "fills" else "warn", money=n - x["usd"], fix="Book a result from the account's own fills, never from the strategy's model.", decision=d)


@check("accounting")
def broker_gap(c):
    """between two balances the broker gave, the money moved by more or less than what was booked"""
    A = collections.defaultdict(list)
    for e in c.of("balance"): A[e["acct"]].append(e)
    for a, g in A.items():
        g.sort(key=lambda e: e["at"]); pts = ([] if g[0]["by"] == "model" else [(None, g[0]["data"]["start"])] if g[0]["data"].get("start") else []) + [(e, e["data"]["usd"]) for e in g]
        for (e0, u0), (e1, u1) in zip(pts, pts[1:]):
            T = [t for (_, x, _d), t in c.book["decisions"].items() if x == a and "close" in t and (e0["at"] if e0 else 0) < t["close"]["at"] <= e1["at"]]; had = sum(t["close"]["data"]["usd"] for t in T); own = [B.own_result(t)[0] for t in T]; off = round(u1 - u0 - had, 2)
            if abs(off) <= c.cfg["usd"]: continue
            fits = bool(T) and None not in own and abs(u1 - u0 - sum(own)) <= 1; frm = when(e0["at"]) if e0 else "the start"
            yield c.find(f"{a}:{int(e1['at'])}", f"{a}: from {frm} to {when(e1['at'])} the account moved {usd(u1 - u0, True)}, the bot's book says {usd(had, True)}." + (f" The account's own fills give {usd(sum(own), True)}: they are right, the book is wrong." if fits else f" {usd(off, True)} belongs to trades that are not in the record."),
                         [x for x in (e0, e1) if x] + [t["close"] for t in T], "bad" if fits or not e0 else "warn", money=off, case="booked_wrong" if fits else "broker_gap", fix="Book from the account's own fills." if fits else "Pull the PC's day folders for that time, or NinjaTrader's own trade list.")


@check("accounting")
def waiting(c):
    """a bet on an event nobody has decided is open money, not a result"""
    for p in c.book["pending"]:
        dl = next((e["data"].get("deadline") for e in c.of("decision") if e["instrument"] == p["instrument"] and e["data"].get("deadline")), None)
        yield {**c.find(f"{p['acct']}:{p['instrument']}", f"{p['qty']:g} {p['instrument']} is waiting for its result{f' (decided after {dl})' if dl else ''}: ${p['cost']:.2f} paid, nothing won or lost yet.", [e for e in c.of("fill") if e["instrument"] == p["instrument"]], "unknown"), "pending": True}


# ---- operations
@check("operations")
def silent(c):
    B_ = collections.defaultdict(list)
    for e in c.of("beat"): B_[e["source"]].append(e)
    for s, g in B_.items():
        e = g[-1]; n = c.now - e["at"]
        if n > c.cfg["silent_s"]:
            on = {x["bot"] for x in c.of("decision") if x["bot"]}
            yield {"case": f"silent:{int(e['at'])}", **c.find(f"{s}:{int(e['at'])}", f"Nothing heard since {when(e['at'])}, {n / 3600:.0f} hours. Whether the PC is off, asleep or only offline cannot be seen from here.", [e], fix="Someone has to look at the PC; its own logs around that minute say which it was."), "bots": sorted({e["bot"]} - {""} or on), "accts": sorted({x["acct"] for x in c.of("balance") if x["source"] == s})}


@check("operations")
def missed_job(c):
    for e in c.of("beat"):
        if (due := e["data"].get("next_due")) and c.now > due + 600 and not any(x["at"] >= due - 60 for x in c.of("beat") if x["source"] == e["source"]): yield c.find(f"{e['source']}:{int(due)}", f"{e['source']} was due at {when(due)} and did not run.", [e])


@check("operations")
def page_wrong(c):
    """what a page shows against the record behind it"""
    for e in c.of("report"):
        d = e["data"]
        if "page" not in d: continue
        n = round(sum(t["close"]["data"]["usd"] for (_, a, _d), t in c.book["decisions"].items() if a == e["acct"] and "close" in t), 2)
        if abs(n - d["usd"]) > .05: yield c.find(f"{e['acct']}:{d['page']}", f"The {d['page']} shows {usd(d['usd'])} for {e['acct']}, the record behind it adds up to {usd(n)}.", [e], money=d["usd"] - n)


@check("operations")
def keep_alive(c):
    """the 7-day rule: which day the count really stands on. The owner's word is shown, it does not stop the clock"""
    if not c.of("manual", "balance"): return
    import datetime as dt
    said = [e for e in c.of("manual") if not e["data"].get("confirmed")]; today = dt.date.fromisoformat(venues.day(c.now)); risk = []
    for a in sorted({e["acct"] for e in c.of("balance") if e["venue"] == "futures"}):
        f = [e for e in c.of("fill") if e["acct"] == a]
        if f and (today - dt.date.fromisoformat(f[-1]["session"])).days >= c.cfg["inactive_days"]: risk.append(f[-1])
    def moved(a):                                                     # a balance that changed without a trade on record: something traded in between, day unknown
        g = [e for e in c.of("balance") if e["acct"] == a]; return next((f", but its balance moved between {when(x['at'])} and {when(y['at'])}" for x, y in zip(g, g[1:]) if abs(x["data"]["usd"] - y["data"]["usd"]) > 1 and not any(x["at"] < f["at"] <= y["at"] for f in c.of("fill") if f["acct"] == a)), "")
    if risk: yield c.find("clock", f"{len(risk)} accounts have no trade on record in the last {c.cfg['inactive_days']} days ({'; '.join(e['acct'] + ' last ' + e['session'] + moved(e['acct']) for e in risk)}). "
                          + ("The owner said on " + when(said[-1]["at"]) + " that all five were traded by hand; no broker record here shows it yet." if said else "Nobody said otherwise."), risk + said[-1:], "unknown", fix="Read each account's last trade day in NinjaTrader or on the prop firm's page.")
