"""Find, price, size, decide. Strategies propose; this file does every number the same way for all of them."""
from __future__ import annotations

import time
import traceback
from datetime import timedelta

from . import risk
from .api import ApiError, OutOfTime
from .base import Ctx, num, when
from .pricing import evaluate, max_price

KEYS = ("id", "ticker", "event", "title", "contract", "side", "price", "fair", "lo", "hi", "breakeven", "gross", "fee", "slip", "net", "netLo", "roi",
        "maxLoss", "maxGain", "riskPct", "qty", "limit", "liq", "growth", "closes", "settles", "strategy", "level", "category", "group", "decision",
        "why", "evidence", "fails", "reason", "maxPrice", "order", "cancel", "source", "at", "set", "payout", "legs", "bookAt", "mid", "until", "test", "version")


def discover(api, store, cfg, seconds=None):
    """Every open event with its markets. Returns (events, complete?). Stops early, and says so, when the time is used."""
    t0, out, whole = time.monotonic(), [], True
    try:
        for e in api.events():
            out.append(e)
            if seconds and time.monotonic() - t0 > seconds:
                whole = False
                break
    except (OutOfTime, ApiError):
        whole = False
        if not out:
            raise
    now, rows = time.time(), []
    for e in out:
        for m in e.get("markets") or []:
            if num(m.get("volume_24h_fp")):
                rows.append((now, m["ticker"], num(m.get("yes_bid_dollars")), num(m.get("yes_ask_dollars")), num(m.get("yes_bid_size_fp")),
                             num(m.get("yes_ask_size_fp")), num(m.get("volume_24h_fp")), num(m.get("open_interest_fp"))))
    if store:
        store.add_quotes(rows)
    return out, whole


def load_series(api, store):
    """{series: fee type and multiplier} for every series, from one request a day. Anything missing is asked for one by one later."""
    got = store.get("series_fees", 86400) if store else None
    if got is None:
        got = {r["ticker"]: {"fee_type": r.get("fee_type"), "fee_multiplier": r.get("fee_multiplier", 1)} for r in api.series_list()}
        if store and got:
            store.put("series_fees", got)
    return got


def load_overrides(api, now):
    """Event fee overrides, newest already-started change first. {event: {fee_type_override, fee_multiplier_override}}"""
    d = api.event_fee_changes(limit=1000)
    rows = next((v for v in d.values() if isinstance(v, list)), [])
    out = {}
    for r in sorted(rows, key=lambda r: str(r.get("scheduled_ts"))):
        t = when(r.get("scheduled_ts"))
        if t and t <= now and r.get("event_ticker"):
            out[r["event_ticker"]] = r
    return out


def legs_of(sig):
    return sig.get("legs") or [{"ticker": sig["ticker"], "side": sig["side"]}]


def price_it(sig, ctx, count=1, share=1.0, limit=None):
    """Buy `count` (contracts, or whole sets) on the books held in ctx. (numbers, fills) or (None, why)."""
    pay = sig.get("payout") or 1
    fills, best, fee, cost = [], 0.0, 0.0, 0.0
    for leg in legs_of(sig):
        side = leg["side"].upper()
        bk = ctx.books.get(leg["ticker"])
        if bk is None or bk.ask(side) is None:
            return None, "nobody is selling"
        if bk.crossed():
            return None, "the book is crossed"
        ev = ctx.by_market.get(leg["ticker"], (None, None))[1]
        if ev is None:
            return None, "the market is not in the open list"
        model = ctx.fees(ev)
        if not model.known():
            return None, "unknown fee type"
        f = bk.walk(side, count, leg.get("limit") if limit is None else limit, share)
        if f.count < count:
            return None, "not enough size"
        f.fee = float(model.order_fee(f.levels))
        fills.append(f)
        best, fee, cost = best + bk.ask(side), fee + f.fee, cost + f.cost
        if len(legs_of(sig)) == 1:
            return evaluate(sig["fair"], sig["lo"], sig["hi"], f, bk.ask(side), model), fills
    c, p = (cost + fee) / count / pay, sig["fair"]
    b = best / pay
    k = risk.kelly(p, c)
    from .pricing import log_growth
    return {"price": b, "avg": cost / count / pay, "fee": fee / count / pay, "slip": cost / count / pay - b, "cost": c, "implied": b, "fair": p, "lo": sig["lo"],
            "hi": sig["hi"], "breakeven": c, "gross": p - b, "net": p - c, "netLo": sig["lo"] - c, "roi": (p - c) / c, "maxLoss": c, "maxGain": 1 - c,
            "kelly": k, "growth": log_growth(p, c, k / 4)}, fills


def skipped(raw, strat, ctx, why):
    """A window of a rule on trial that could not be bought still goes into the record, before its result is known. No price, no bet."""
    if not raw.get("test"):
        return ctx.reject(why)
    m, e = ctx.by_market.get(raw["ticker"], (None, None))
    m, e = m or {}, e or {}
    ctx.reject(why)
    s = {"title": m.get("title") or e.get("title"), "contract": m.get("yes_sub_title") or raw["ticker"], "event": e.get("event_ticker"), "category": e.get("category"), "closes": m.get("close_time"),
         "settles": m.get("expected_expiration_time") or m.get("close_time") or raw.get("closes"), **{k: v for k, v in raw.items() if v is not None and k != "skip"}}
    return {**s, "strategy": strat.id, "level": strat.level, "id": f"{strat.id}|{raw['ticker']}|{raw['side']}|", "at": ctx.now.isoformat(timespec="seconds"),
            "decision": "PASS", "qty": 0, "reason": f"skipped: {why}", "net": None, "growth": 0.0, "riskPct": 0.0}


def complete(raw, strat, ctx, pf, cfg):
    """One strategy proposal -> one finished signal with a decision, or None when it cannot be priced (counted in ctx.rejected)."""
    s = dict(raw)
    s.setdefault("level", strat.level)
    s["strategy"] = strat.id
    m, e = ctx.by_market.get(legs_of(s)[0]["ticker"], (None, None))
    if raw.get("skip") or m is None:
        return skipped(raw, strat, ctx, raw.get("skip") or "not an open market")
    if not all(ctx.by_market.get(x["ticker"]) and ctx.tradable(ctx.by_market[x["ticker"]][0]) for x in legs_of(s)):
        return skipped(raw, strat, ctx, "closing now or not trading")
    if s.get("fair") is None or not 0 <= float(s["fair"]) <= 1:
        return ctx.reject("no fair value")
    s["fair"] = float(s["fair"])
    ranged = s.get("lo") is not None and s.get("hi") is not None
    s["lo"], s["hi"] = (float(s["lo"]), float(s["hi"])) if ranged else (0.0, 1.0)
    if not s["lo"] <= s["fair"] <= s["hi"]:
        return ctx.reject("the range does not hold the fair value")
    s.setdefault("event", e["event_ticker"])
    s.setdefault("title", m.get("title") or e.get("title"))
    s.setdefault("contract", m.get("yes_sub_title") or m["ticker"])
    s.setdefault("category", e.get("category"))
    s.setdefault("closes", m.get("close_time"))
    s.setdefault("settles", m.get("expected_expiration_time") or m.get("close_time"))
    s.setdefault("group", f"{e.get('series_ticker')}:{str(s['settles'])[:10]}")
    s.setdefault("source", ", ".join(x.get("name", "") for x in (e.get("settlement_sources") or [])[:2]) or "see the contract terms")
    s.setdefault("order", "limit at the ask, take or cancel")
    s.setdefault("cancel", "the ask is above the maximum price, or the book is stale")
    for k in ("why", "evidence", "fails"):
        s.setdefault(k, "")
    s["at"] = ctx.now.isoformat(timespec="seconds")
    s["id"] = f"{s['strategy']}|{s['ticker']}|{s['side']}|{s.get('set') or ''}"
    x, why = price_it(s, ctx)
    if x is None:
        return skipped(raw, strat, ctx, why)
    pol, pay, books = cfg["policy"], s.get("payout") or 1, [ctx.books[g["ticker"]] for g in legs_of(s)]
    s["bookAt"] = min(b.at for b in books)
    if time.time() - s["bookAt"] > cfg["scan"]["max_book_age_s"]:
        return ctx.reject("stale book")
    if s.get("legs"):
        s["legs"] = [{**g, "price": b.ask(g["side"]), "limit": b.ask(g["side"])} for g, b in zip(s["legs"], books)]
        s["maxPrice"] = round(s["fair"] - x["fee"] - pol["min_net_edge"], 4)
        depth = min(int(b.ask_size(g["side"])) for g, b in zip(s["legs"], books))
    else:
        s["maxPrice"] = s["test"]["cap"] if s.get("test") else max_price(risk.careful_p(s["fair"], s["lo"], pol), ctx.fees(e), pol["min_net_edge"])
        depth = books[0].depth(s["side"], max(s["maxPrice"], x["price"]))
        s["mid"] = ((books[0].bid(s["side"]) or 0.0) + books[0].ask(s["side"])) / 2      # what the market thinks: our forecast is scored against this, not the ask
    z = risk.size({**s, "cost": x["cost"]}, pf, pol, depth)
    if z["count"] > 1:                                   # price the size really wanted; walk down until it still makes sense
        n = z["count"]
        while n >= 1:
            y, _ = price_it(s, ctx, n, limit=None if s.get("legs") else max(s["maxPrice"], x["price"]))
            if y and (s.get("test") or y["net"] >= pol["min_net_edge"]):
                x = y
                break
            n //= 2
        z = {**z, "count": max(n, 0), "dollars": max(n, 0) * x["cost"] * pay}
    if s.get("test"):                                    # a frozen rule on trial: the record must hold every bet the rule makes, not only the ones we like
        dec, reason = (("PASS", f"skipped: over {100 * s['maxPrice']:.0f}c, the tested rule's limit") if x["price"] > s["maxPrice"] else ("WATCH", z["limit"]) if z["count"] < 1 else
                       ("PAPER", "paper test of the frozen rule: one contract for every $100, at any price up to its limit"))
    elif x["net"] <= 0:
        gap = 100 * (1 - x["cost"])
        dec, reason = "PASS", (f"costs {-x['net'] * 100:.1f}c more than it is worth after the fee" if not s.get("legs") else
                               f"costs {-gap:.2f}c more than it must pay, fees in" if gap <= 0 else
                               f"a real gap, but only {gap:.2f}c under what it must pay, fees in: less than the {100 * (1 - s['fair']):.1f}c kept back for rule and fill risk")
        dec = "WATCH" if s.get("legs") and gap > 0 else dec                    # a true gap goes into the record even when it is too small to trade
    elif x["net"] < pol["min_net_edge"]:
        dec, reason = "PASS", "the edge left after costs is under half a cent"
    elif not ranged:
        dec, reason = "WATCH", "the strategy gave no range for its estimate"
    elif z["count"] < 1:
        dec, reason = "WATCH", z["limit"]
    else:
        dec, reason = "PAPER", f"size set by the {z['limit']}"
    s.update({k: x[k] for k in ("price", "breakeven", "gross", "fee", "slip", "net", "netLo", "roi", "maxLoss", "maxGain", "growth")})
    s.update(cost=x["cost"], liq=depth, qty=z["count"] if dec == "PAPER" else 0, limit=z["limit"], decision=dec, reason=reason,
             riskPct=100 * z["dollars"] / pf.equity if dec == "PAPER" and pf.equity > 0 else 0.0)
    return s


def scan(api, store, cfg, strategies, pf, events, now=None, series=None, overrides=None):
    """Run every strategy over the events. (finished signals ranked, ctx, problems)"""
    ctx = Ctx(api, store, cfg, now=now, events=events, series=series, overrides=overrides)
    for m, _ in ctx.by_market.values():
        yb, _, ya, _ = ctx.quote(m)
        if yb is None and ya is None:
            ctx.reject("nobody is quoting")
        elif not ctx.tradable(m):
            ctx.reject("closing now, too far out, or not a yes/no market")
    props, bad = [], []
    for st in strategies:
        try:
            for r in st.scan(ctx) or []:
                props.append((st, r))
        except OutOfTime:
            bad.append({"id": st.id, "error": "ran out of time"})
        except Exception as e:  # noqa: BLE001  one strategy must not stop the scan
            bad.append({"id": st.id, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc(limit=3)})
    props.sort(key=lambda sr: bool(sr[1].get("legs")))   # single bets first: some live for seconds, and sets need many books
    out, seen, books = [], set(), 0
    cap = cfg["scan"]["max_books"]
    for i in range(0, len(props), 40):                   # price in small batches so no book is old when it is used
        part = props[i:i + 40]
        need = [g["ticker"] for _, r in part for g in legs_of(r) if g.get("ticker")]
        if books + len(need) > cap:
            ctx.reject("over the book limit of one scan", len(props) - i)
            break
        books += len(need)
        try:
            for t in need:                               # fee rules first: they are slow to fetch and do not go stale
                if t in ctx.by_market:
                    ctx.fees(ctx.by_market[t][1])
            ctx.load_books(need)
            for st, r in part:
                try:
                    s = complete(r, st, ctx, pf, cfg)
                except (KeyError, TypeError, ValueError) as e:
                    bad.append({"id": st.id, "error": f"bad signal: {type(e).__name__}: {e}"})
                    continue
                if s and s["id"] not in seen:
                    seen.add(s["id"])
                    out.append(s)
                    if s["decision"] == "PAPER":          # later signals see this one as already held
                        pf.add(s, s["qty"] * s["cost"] * (s.get("payout") or 1))
        except OutOfTime:
            ctx.reject("ran out of time", len(props) - i)
            break
        except ApiError as e:
            bad.append({"id": "order books", "error": str(e)})
            ctx.reject("order book not available", len(part))
    rank = {"PAPER": 0, "WATCH": 1, "PASS": 2}
    out.sort(key=lambda s: (rank[s["decision"]], -s["growth"] if s["decision"] != "PASS" else 0, -(-9.0 if s["net"] is None else s["net"])))
    return out, ctx, bad


def public(s) -> dict:
    """The signal as the page and the ledger store it: known keys only, sensible digits."""
    r = {}
    for k in KEYS:
        if k in s and s[k] is not None:
            v = s[k]
            r[k] = round(v, 6 if k == "growth" else 4) + 0.0 if isinstance(v, float) else v
    if "bookAt" in r:
        from datetime import datetime, timezone
        r["bookAt"] = datetime.fromtimestamp(s["bookAt"], timezone.utc).isoformat(timespec="seconds")
    return r


def horizon(sig, now):
    t = when(sig.get("settles"))
    return max(timedelta(0), t - now) if t else None
