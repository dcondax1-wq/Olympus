"""The shared record. One event = one thing that happened, in one format for every bot, account and market.

  type      quote decision skip risk order ack reject cancel fill close settle position balance beat down up restart manual report
  at        when it happened (epoch seconds) · seen = when we heard of it (None = the record does not say)
  source    which file or feed · by = bot | broker | feed | owner | model (who says so: a model result is never a fill)
  env       sim | paper | live, never mixed · venue, acct, bot, strategy, version, instrument, session
  decision  the id that ties a signal to its orders, fills and result · order, fill = the broker's ids
  data      what this type needs (below) · raw = the record exactly as it came

  decision {side, qty, entry, stop, target, inputs, why}   skip {why, cause}   risk {check, ok, why}   order {side, qty, kind}
  fill {side, qty, price, fee}   close {usd, reason, basis: "model" | "fills"}   settle {result}   position {qty, known}   balance {usd, start}

Append only. The same event again is not stored twice. A different version of it is stored beside the first with `corrects`; nothing is ever changed or removed."""
import hashlib, json, time
from core import store
from . import venues

KIND, ENVS, WHO = "trade_event", ("sim", "paper", "live"), ("bot", "broker", "feed", "owner", "model")
TYPES = "quote decision skip risk order ack reject cancel fill close settle position balance beat down up restart manual report".split()
NEED = {"fill": ("side", "qty", "price"), "decision": ("side",), "close": ("usd",), "order": ("side", "qty"), "balance": ("usd",), "position": ("known",), "skip": ("why",), "settle": ("result",)}
LATE_S = 120


class Bad(ValueError): pass


def event(type, at, source, env, by="bot", venue="futures", acct="", bot="", strategy="", version="", instrument="", decision="", order="", fill="", seen=None, seq=None, uid=None, raw=None, **data):
    if type not in TYPES or env not in ENVS or by not in WHO: raise Bad(f"unknown type, env or by: {type}, {env}, {by}")
    if not isinstance(at, (int, float)) or isinstance(at, bool): raise Bad(f"{type}: no time")
    if miss := [k for k in NEED.get(type, ()) if data.get(k) is None]: raise Bad(f"{type} without {', '.join(miss)}")
    if type == "fill" and not (fill and data["qty"] > 0 and data["side"] in ("buy", "sell")): raise Bad("a fill needs its id, a size and buy or sell")
    venues.get(venue)
    e = dict(type=type, at=at, seen=seen, source=source, env=env, by=by, venue=venue, acct=acct, bot=bot, strategy=strategy, version=version, instrument=instrument,
             session=venues.day(at) if venue == "futures" else "", decision=decision, order=order, fill=fill, seq=seq, data=data, raw=raw)
    # the broker's own ids name an event wherever it is read; without them its source, time and content do
    ids = [env, venue, acct, type] + ([fill] if fill else [order, type] if order else [source, decision, instrument, at, "" if decision else data])
    e["uid"] = uid or hashlib.sha1(json.dumps(ids, sort_keys=True, default=str).encode()).hexdigest()[:16]
    return e


def _mark(e): return hashlib.sha1(json.dumps([e["at"], e["env"], e["acct"], e["instrument"], e["data"]], sort_keys=True, default=str).encode()).hexdigest()[:10]


def add(events, scope="real"):
    """-> {"new", "same", "corrected", "late", "refused": [why]}. All or nothing per call; safe to run again."""
    out = {"new": 0, "same": 0, "corrected": 0, "late": 0, "refused": []}
    with store.db():
        have, newest = {}, {}
        for r in load(scope): have.setdefault(r["uid"], []).append(r); newest[r["source"], r["acct"]] = max(r["at"], newest.get((r["source"], r["acct"]), 0))
        for e in events:
            if isinstance(e, Exception): out["refused"].append(str(e)); continue
            m, old = _mark(e), have.get(e["uid"], [])
            if any(o["mark"] == m for o in old): out["same"] += 1; continue
            late = bool(e["seen"] and e["seen"] - e["at"] > LATE_S) or e["at"] < newest.get((e["source"], e["acct"]), 0) - LATE_S
            r = store.put(KIND, {**e, "when": e["at"], "who": e["by"], "mark": m, "late": late, "got": time.time(), "corrects": old[-1]["id"] if old else None}, key=f"{e['uid']}~{len(old)}", scope=scope, source=e["source"], by="friday")
            have.setdefault(e["uid"], []).append(r); out["corrected" if old else "new"] += 1; out["late"] += late
    return out


def load(scope="real", current=False, **where):
    """events in the order they happened. current=True leaves out versions that were corrected later (they stay in the record)"""
    rows = sorted(({**r, "at": r["when"], "by": r["who"]} for r in store.find(KIND, scope=scope, limit=10 ** 7, **where)), key=lambda r: (r["at"], r["made"]))      # the store keeps its own `at` and `by`
    if not current: return rows
    old = {r["corrects"] for r in rows if r.get("corrects")}; return [r for r in rows if r["id"] not in old]
