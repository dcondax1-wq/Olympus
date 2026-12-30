"""Events -> what is held, what was made, what waits, what nobody knows. Pure: same events in, same book out, whatever order they arrive in."""
from . import venues


def eid(e): return e.get("id") or e["uid"]


def book(events):
    """{"positions": {(env, acct, instrument): {qty, avg, usd, fees, fills, state}}, "decisions": {(env, acct, decision): {...}}, "double": [...], "pending": [...]}
    qty is signed. usd = result after fees of what is closed. state: known | unknown (after a lost connection or a restart, until the broker says what is held)"""
    P, D, seen, double, paid = {}, {}, {}, [], {}
    for e in sorted(events, key=lambda e: (e["at"], TURN.get(e["type"], 1), e["uid"])):
        k, d, v = (e["env"], e["acct"], e["instrument"]), e["data"], venues.get(e["venue"])
        if e["decision"]:
            t = D.setdefault((e["env"], e["acct"], e["decision"]), dict(bot=e["bot"], strategy=e["strategy"], instrument=e["instrument"], venue=e["venue"], events=[], fills=[], usd=0.0, fees=0.0, qty=0))
            t["events"].append(e); t[e["type"]] = e; t["bot"] = t["bot"] or e["bot"]
        if e["type"] in ("down", "restart"):
            for q, p in P.items():
                if q[0] == e["env"] and e["acct"] in ("", q[1]): p["state"] = "unknown"
        elif e["type"] == "position" and d["known"]:
            P.setdefault(k, _flat(e))["state"] = "known"; P[k]["broker"] = d.get("qty"); P[k]["broker_at"] = e["at"]
        elif e["type"] == "fill":
            f = (e["env"], e["venue"], e["acct"], e["fill"])
            if f in seen: double.append({"fill": e["fill"], "acct": e["acct"], "first": seen[f], "again": eid(e)}); continue
            seen[f] = eid(e); s = d["qty"] * (1 if d["side"] == "buy" else -1); fee = d["fee"] if d.get("fee") is not None else v.fee(e["instrument"], d["qty"], d["price"])
            p = P.setdefault(k, _flat(e)); _fill(p, v, e["instrument"], s, d["price"], fee); p["fills"].append(eid(e))
            if e["decision"]: _fill(t["leg"] if "leg" in t else t.setdefault("leg", _flat(e)), v, e["instrument"], s, d["price"], fee); t["fills"].append(e); t.update(usd=t["leg"]["usd"], fees=t["leg"]["fees"], qty=t["leg"]["qty"])
        elif e["type"] == "settle":
            for q, p in P.items():
                if q[0] == e["env"] and p["venue"] == e["venue"] and p["qty"] and (at := v.parse(q[2])) and at["ticker"] == e["instrument"] and (px := v.settle_price(q[2], d["result"])) is not None:
                    _fill(p, v, q[2], -p["qty"], px, 0.0); paid[q] = eid(e)
                    for (env, a, _), t in D.items():
                        if (env, a, t["instrument"]) == q and t["qty"]: _fill(t["leg"], v, q[2], -t["qty"], px, 0.0); t.update(usd=t["leg"]["usd"], qty=0, settle=e)
    pending = [{"env": q[0], "acct": q[1], "instrument": q[2], "qty": p["qty"], "cost": round(abs(p["qty"]) * p["avg"], 2), "since": p["since"]} for q, p in P.items() if p["qty"] and p["venue"] == "kalshi"]
    return {"positions": P, "decisions": D, "double": double, "pending": pending}


def position_known(events, env, acct):
    """(True, "") or (False, why): after a lost connection or a restart nothing is known until the broker says what is held"""
    last = None
    for e in sorted(events, key=lambda e: (e["at"], TURN.get(e["type"], 1))):
        if e["env"] != env or e["acct"] not in ("", acct): continue
        if e["type"] in ("down", "restart"): last = e
        elif e["type"] == "position" and e["data"]["known"] and e["acct"] == acct: last = None
    return (True, "") if not last else (False, f"{'the connection was lost' if last['type'] == 'down' else 'the bot restarted'} at {venues.when(last['at'])} and the broker has not said since what is held")


TURN = {"decision": 0, "fill": 2, "close": 3, "settle": 3, "position": 4, "balance": 5}      # at the same second: signal, order, fill, result, then what the broker says
def _flat(e): return dict(venue=e["venue"], qty=0, avg=0.0, usd=0.0, fees=0.0, fills=[], state="known", since=e["at"], broker=None, broker_at=None)


def _fill(p, v, i, s, price, fee):
    p["fees"] = round(p["fees"] + fee, 6); p["usd"] -= fee
    if p["qty"] * s < 0:                                             # closing: what it made
        n = min(abs(s), abs(p["qty"])); p["usd"] += v.money(i, 1 if p["qty"] > 0 else -1, n, p["avg"], price)
        rest = abs(s) - n; p["qty"] += s; p["avg"] = price if rest else p["avg"] if p["qty"] else 0.0
    else: p["avg"] = (p["avg"] * abs(p["qty"]) + price * abs(s)) / abs(p["qty"] + s); p["qty"] += s
    p["usd"] = round(p["usd"], 6)


def exposure(b, env=None):
    """{(env, acct or "all", group): {"net", "gross", "bots"}}: what moves together, across accounts, micros counted as a tenth"""
    X = {}
    for (en, a, i), p in b["positions"].items():
        if not p["qty"] or env not in (None, en): continue
        m = venues.get(p["venue"]).parse(i) or {"group": i, "weight": 1.0}; n = p["qty"] * m["weight"]
        for who in (a, "all"): x = X.setdefault((en, who, m["group"]), {"net": 0.0, "gross": 0.0}); x["net"] += n; x["gross"] += abs(n)
    return X


def own_result(t):
    """what THIS account made on one decision, from its own fills: (usd, "fills" | "bracket" | None, why)
    "bracket" = the entry fill is on record, the exit fill is not, and the trade ended at its own stop / target / entry: an estimate, said as one"""
    d, c = (t.get("decision") or {}).get("data") or {}, (t.get("close") or {}).get("data") or {}
    if t["fills"] and not t["qty"]: return round(t["usd"], 2), "fills", "its own entry and exit fills"
    if not t["fills"]: return None, None, "no fill on record"
    lvl = {"STOP": d.get("stop"), "TARGET": d.get("target"), "BE": t["leg"]["avg"]}.get(str(c.get("reason")).upper())
    if lvl is None: return None, None, f"no exit fill on record and the way out was {c.get('reason') or 'not written down'}"
    v, i, q = venues.get(t["venue"]), t["instrument"], t["qty"]
    return round(t["usd"] + v.money(i, 1 if q > 0 else -1, abs(q), t["leg"]["avg"], lvl) - v.fee(i, abs(q), lvl), 2), "bracket", f"its own entry fill and its {c['reason'].lower()} at {venues.px(lvl)} (the exit fill is not on record)"


def own_exit_known(t): return bool(t["fills"]) and not t["qty"]
