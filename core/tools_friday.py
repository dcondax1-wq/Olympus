"""FRIDAY as tools: what happened, where it went wrong, did the repair help. All of it reads records or runs simulations; nothing here can place, change or allow a trade."""
import datetime as dt, importlib.util, json, time
from . import store
from .tools import Refused, tool

G, OLD = "Markets and money", 12 * 3600
STR, NUM = {"type": "string", "maxLength": 300}, {"type": "number"}


def _f():
    from friday import book, checks, journal, learn, replay, sources, venues
    return dict(book=book, checks=checks, journal=journal, learn=learn, replay=replay, sources=sources, venues=venues)


def _ready():
    try: _f(); return True
    except ImportError as e: return f"The trading part needs the Python package {e.name or 'pandas'} on this computer."


def _bars():
    if (r := _ready()) is not True: return r
    from friday import ROOT
    if not importlib.util.find_spec("pandas"): return "Replays need one free package on this computer: pip install pandas. Everything else works without it."
    return (ROOT / "data/NQ_5m.csv").exists() or "The price files (data/NQ_5m.csv) are not on this computer."


def _map(): from friday import ROOT; return json.loads((ROOT / "friday/map.json").read_text("utf-8"))
def _name(a): from friday.sources import NAMES; return NAMES.get(a, a)
def _named(s): from friday.sources import NAMES; return next((k for k, v in NAMES.items() if (s or "").strip().lower() in (k, v.lower())), (s or "").strip())
def _short(r): return {**{k: r.get(k) for k in ("id", "title", "status", "layer", "level", "bots", "usd", "times", "next", "repair", "env", "say")}, "accts": [_name(a) for a in r.get("accts", [])]}
def _incidents(status=None): return [{"env": "", "level": "warn", "accts": [], "usd": 0, "say": "", "keys": [], **r} for r in store.find("incident", scope="real", limit=1000) if not status or r["status"] in status]


@tool("friday_check", "Read the trading records again and check every bot", G, "write", ready=_ready, hear=[r"^(?:check|refresh) (?:my |the )?(?:trading|bots|accounts)\b", r"^check trading$"])
def friday_check(ctx):
    f = _f(); L = f["learn"]; ev, notes = f["sources"].read(); got = f["journal"].add(ev); J = f["journal"].load(); now = time.time()
    n = L.file([x for env in ("live", "paper") for x in f["checks"].run(J, now, env)]); L.history(); L.run_booking(J); q = L.forecasts(J)
    L.experiment("Kalshi: our forecast against the market's price", "Our forecast is closer to the result than the price is.", "Kalshi lab forecasts", [], None if q["n"] < q["need"] else q["mix"] < q["price_later"], q["say"], now, metric="how far the forecast was off, judged only on later events", fails_if="the price alone is as good on the later events", numbers=q)
    store.meta("friday", {"at": now, "events": len(J), "last": max((e["at"] for e in J), default=0), "bars": max((e["session"] for e in J if e["type"] == "quote" and e["data"].get("last")), default=""), "refused": got["refused"], "notes": notes, **{k: got[k] for k in ("new", "same", "late", "corrected")}}); return {**friday_health(ctx), "new": got["new"]}


@tool("quote_check", "See how old the futures price is", G, "read", {"which": {"type": "string", "maxLength": 20}}, ready=_ready, hear=[r"(?:inspect|check|look at) (?:a |the |one |my )?(?P<which>sample )?(?:(?:stale|old|latest|newest|live) )*(?:(?:futures|nq) )*(?:quote|price)(?: feed)?\b"])
def quote_check(ctx, which="real"):
    """the same rule for a sample and for the real records: friday/checks.py quote_stale"""
    f = _f(); now = time.time(); C, J = f["checks"], f["journal"]; V = f["venues"]; sample = which == "sample"
    ev = [J.event("quote", now - 47 * 60, "sample feed", "sim", by="feed", instrument="NQ", seen=now, last=27913.5)] if sample else [e for e in J.load() if e["type"] == "quote"]
    if not ev: raise Refused("There is no futures price on this computer yet. Say: check trading.", "not_ready")
    e = max(ev, key=lambda e: e["at"]); bad = [x for x in C.quote_stale(C.Ctx([e] if sample else [x for x in ev if x["source"] == e["source"]], now, e["env"], None))]; age = (now - e["at"]) / 60; old = f"{age:.0f} minutes" if age < 120 else f"{age / 60:.0f} hours"
    px = e["data"].get("last") if sample else None; head = f"{'Sample: the' if sample else 'The newest'} NQ price{f' {px:,.2f}' if px else ''} is from {V.when(e['at'])}, {old} old."
    return {"say": head + (f" Too old to use: the limit is {C.LIMITS['quote_gap_s'] // 60} minutes." if sample else f" {bad[0]['say']}" if bad else " That is inside the limit."), "stale": bool(bad), "sample": sample, "evidence": [{k: e[k] for k in ("at", "seen", "source", "instrument", "env", "data")}], "verify": "Compare the NQ price with NinjaTrader's clock on the trading PC" + (" (from a sample)" if sample else "")}


@tool("friday_health", "How the whole trading operation is doing", G, ready=_ready, hear=[r"how (?:is|are) (?:my |the )?(?:trading|bots?|accounts)\b"])
def friday_health(ctx):
    m = store.meta("friday"); L = _f()["learn"]
    if not m: raise Refused("The trading records were not read yet. Say: check trading.", "not_ready")
    todo = L.first(_incidents(L.OPEN)); rows = []
    for b in _map():
        hit = [r for r in todo if set(r["accts"]) & set(b["accts"]) or b["name"] in r["bots"]]; lv = min((r["level"] for r in hit), key=("bad", "warn", "unknown").index, default=None)
        rows.append({**{k: b[k] for k in ("name", "kind", "what", "money", "state", "record", "runs_on", "breaks")}, "accts": [{"key": a, "name": _name(a)} for a in b["accts"]], "health": {"bad": "Something is wrong", "warn": "Look at this", "unknown": "Not clear"}.get(lv, "No fault on record" if b["accts"] else "No records here"), "level": lv or ("ok" if b["accts"] else "unknown"), "incidents": [r["id"] for r in hit]})
    bad = [r for r in todo if r["level"] == "bad"]; from friday import ROOT
    try: off = json.loads((ROOT / "trading_off.json").read_text("utf-8")); off = {"until": off["until"], "keepalive": off["keepalive"]}
    except (OSError, ValueError, KeyError): off = None
    hits = sum(r["level"] == "bad" for r in rows); return {"say": f"{hits} of {sum(bool(r['accts']) for r in rows)} bots with records have something wrong, {len(todo)} open incidents." + (f" First: {todo[0]['title']}." if todo else " Nothing is open."), "read": m, "old": time.time() - m["at"] > OLD, "level": "bad" if bad else "warn" if todo else "ok", "bots": rows, "open": [_short(r) for r in todo], "next": todo and _short(todo[0]) or None, "off": off}


@tool("friday_incidents", "List the trading incidents", G, params={"status": {"type": "string", "enum": ["open", "closed", "all"]}}, ready=_ready, hear=[r"^(?:show |list )?(?:the |my )?open incidents", r"what (?:is|went) wrong with (?:my |the )?(?:trading|bots?)", r"^(?:show|list) (?:the )?incidents"])
def friday_incidents(ctx, status="open"):
    L = _f()["learn"]; R = L.first(_incidents(L.OPEN)) if status == "open" else [r for r in _incidents() if status == "all" or r["status"] not in L.OPEN]
    return {"say": f"{len(R)} {'open ' if status == 'open' else ''}incidents." + "".join(f"\n{i}. {r['title']} ({r['status']})" for i, r in enumerate(R[:8], 1)), "items": [_short(r) for r in R]}


def _get(id, kind="incident"):
    r = store.get(id) if id else None
    if not r or r["kind"] != kind: raise Refused(f"There is no such {kind}.", "bad_input")
    return r


@tool("friday_incident", "Open one incident: evidence, cause, repair, earlier cases", G, params={"id": STR}, need=["id"], ready=_ready)
def friday_incident(ctx, id):
    f = _f(); r = _get(id); J = {f["book"].eid(e): e for e in f["journal"].load()}; ids = [e for x in r.get("findings", []) for e in x["evidence"]]
    show = lambda e: {"id": f["book"].eid(e), "type": e["type"], "at": e["at"], "when": f["venues"].when(e["at"]), "acct": _name(e["acct"]), "decision": e["decision"], "by": e["by"], "source": e["source"], "data": {k: v for k, v in e["data"].items() if k not in ("raw", "text", "evidence")}}
    return {"say": r["title"] + ". " + r["say"], "incident": {**{k: v for k, v in r.items() if k != "keys"}, "accts": [_name(a) for a in r["accts"]]}, "evidence": [show(J[i]) for i in dict.fromkeys(ids) if i in J][:30],
            "alike": [{**_short(x), "score": s, "shared": w, "day": x.get("day")} for s, x, w in f["learn"].similar(r)], "experiments": [e for e in store.find("experiment", scope="real") if e["title"].startswith("booking")] if r.get("experiment") else [], "history": len(store.history(id))}


@tool("friday_close", "Close an incident with the reason", G, "write", {"id": STR, "why": STR}, need=["id", "why"], ready=_ready)
def friday_close(ctx, id, why):
    r = _get(id); store.put("incident", {"status": "closed", "closed_why": why}, id=id, by=ctx["agent"]); return {"say": f"Closed: {r['title']}. It opens again by itself when the same fault shows up in a new record.", "id": id}


@tool("friday_account", "Every trade of one account: what the bot booked and what the account's own fills give", G, params={"acct": STR}, need=["acct"], ready=_ready, hear=[r"^(?:show |list )?(?:the )?trades (?:of|on|for) (?P<acct>.+)"])
def friday_account(ctx, acct):
    f = _f(); acct = _named(acct); J = [e for e in f["journal"].load() if e["acct"] == acct]; B = f["book"]; rows = []
    if not J: raise Refused("There is no record of that account.", "bad_input")
    for (env, _, d), t in B.book(J)["decisions"].items():
        n, how, why = B.own_result(t); c, x = t.get("close"), t.get("skip"); e = t["events"][0]
        rows.append({"decision": d, "env": env, "at": e["at"], "when": f["venues"].when(e["at"]), "bot": t["bot"], "strategy": t["strategy"], "side": next((y["data"].get("side") for y in t["events"] if y["data"].get("side")), ""), "traded": bool(t["fills"]), "booked": c and c["data"]["usd"], "own": n, "basis": how, "why": x["data"].get("why") if x and not t["fills"] else why, "reason": c and c["data"].get("reason")})
    rows.sort(key=lambda r: -r["at"]); T = [r for r in rows if r["traded"]]; bal = [e for e in J if e["type"] == "balance"]; s = lambda k: round(sum(r[k] or 0 for r in T), 2)
    return {"say": f"{_name(acct)}: {len(T)} trades on record, booked {f['venues'].usd(s('booked'), True)}.", "acct": acct, "name": _name(acct), "rows": rows[:200], "trades": len(T), "booked": s("booked"), "by_strategy": {k: {"trades": len(g := [r for r in T if r["strategy"] == k]), "booked": round(sum(r["booked"] or 0 for r in g), 2)} for k in sorted({r["strategy"] for r in T})},
            "balance": bal[-1]["data"]["usd"] if bal else None, "balance_when": f["venues"].when(bal[-1]["at"]) if bal else None}


@tool("friday_trace", "Trace one trade back to the first step that went wrong", G, params={"acct": STR, "decision": STR}, need=["acct", "decision"], ready=_ready, hear=[r"^trace (?P<decision>\S+@\d+) on (?P<acct>.+)"])
def friday_trace(ctx, acct, decision):
    f = _f(); acct = _named(acct); J = f["journal"].load(); env = next((e["env"] for e in J if e["acct"] == acct and e["decision"] == decision), None); S = f["learn"].trace(J, acct, decision, env) if env else []
    if not S: raise Refused("That trade is not in the record.", "bad_input")
    w = f["learn"].first_wrong(S); open_ = [s["layer"] for s in S if s["ok"] is None]
    return {"say": (f"It first went wrong at {w['layer']}: {w['say']}" if w else "Every step that is on record fits.") + (f" Not on record: {', '.join(dict.fromkeys(open_))}." if open_ else ""), "steps": S, "wrong": w, "acct": _name(acct), "decision": decision}


@tool("friday_similar", "Find earlier incidents like this one", G, params={"text": STR}, need=["text"], ready=_ready, hear=[r"^(?:has this happened before|similar (?:cases|incidents)(?: to| for)?|find incidents like):? (?P<text>.+)"])
def friday_similar(ctx, text):
    R = _f()["learn"].similar(text, 5); return {"say": f"{len(R)} earlier cases look like it." + "".join(f"\n{x['title']} ({x['status']})" for _, x, _w in R[:3]) if R else "Nothing like it is on file.", "items": [{**_short(x), "score": s, "shared": w, "day": x.get("day")} for s, x, w in R]}


FAULTS = {"none": "nothing goes wrong", "feed": "the shared price feed is down from 02:30 to 05:00 ET", "link": "one account loses the broker from 03:21 to 05:00 ET", "restart": "the bot restarts at 03:22 ET", "twice": "a fill is reported twice", "part": "an entry fills in two parts", "slip": "one account fills 13.5 points worse"}
@tool("friday_replay", "Replay a day in simulation, with a fault if you want one", G, params={"day": {"type": "string", "maxLength": 10}, "fault": {"type": "string", "enum": list(FAULTS)}, "booking": {"type": "string", "enum": ["own fills", "as today"]}}, need=["day"], ready=_bars, hear=[r"^replay (?P<day>\d{4}-\d\d-\d\d)(?: with (?:a |the )?(?P<fault>feed|link|restart|twice|part|slip))?"])
def friday_replay(ctx, day, fault="none", booking="own fills"):
    f = _f(); R, V = f["replay"], f["venues"]
    try: at = lambda h: int(dt.datetime.fromisoformat(f"{day}T{h}").replace(tzinfo=V.cme_calendar.ET).timestamp()); at("02:30")
    except ValueError: raise Refused("The day looks like 2026-12-22.", "bad_input")
    A = {"sim-1": {"LIT": 1, "ATLAS": 1, "First hour": 1}, "sim-2": {"ATLAS": 1}}; bars = R.feed(day, cut=[(at("02:30"), at("05:00"))] if fault == "feed" else ())
    if not len(bars["5m"]) or V.day(int(bars["5m"].time.iloc[-1])) != day: raise Refused("Our price files have no bars for that day.", "bad_input")
    x = {"link": [{"do": "down", "from": at("03:21"), "to": at("05:00"), "acct": "sim-1"}], "restart": [{"do": "restart", "at": at("03:22"), "acct": "sim-1"}], "twice": [{"do": "twice", "acct": "sim-1"}], "part": [{"do": "part", "first": 1}], "slip": [{"do": "slip", "points": 13.5, "acct": "sim-1", "strategy": "ATLAS"}]}.get(fault, [])
    if fault == "part": A["sim-1"]["ATLAS"] = 2
    ev = R.run(["LIT", "ATLAS", "First hour"], bars, A, x, R.by_model if booking == "as today" else R.by_fills); b = f["book"].book(ev); found = f["checks"].run(ev, bars["now"], "sim"); f["journal"].add(ev, "sample")         # kept as a sample, so "where did the replay differ" can put it next to the real record
    P = [{"acct": a, "instrument": i, "usd": p["usd"], "fees": round(p["fees"], 2), "held": p["qty"]} for (_, a, i), p in b["positions"].items()]
    return {"say": f"Simulation of {day}, {FAULTS[fault]}: {len({(e['acct'], e['decision']) for e in ev if e['type'] == 'fill'})} trades, {len(found) or 'no'} finding{'s' * (len(found) != 1)}." + "".join(f"\n{x['say']}" for x in found[:4]), "sim": True, "accounts": P, "findings": [{k: x[k] for k in ("layer", "level", "say", "bots", "accts")} for x in found], "blocked": [{"acct": e["acct"], "decision": e["decision"], "why": e["data"]["why"]} for e in ev if e["type"] == "skip"]}


@tool("friday_experiments", "Experiments: what was tried, what was rejected and why", G, ready=_ready, hear=[r"^(?:show |list )?(?:the )?(?:trading )?experiments$", r"did the (?:repair|fix) (?:help|work)"])
def friday_experiments(ctx):
    R = [r for r in store.find("experiment", scope="real", limit=200) if r.get("verdict")]; W = {"accepted": "It helped", "rejected": "It did not help"}; good = [r["title"].split(": ")[-1] for r in R if r.get("verdict") == "accepted"]
    return {"say": (f"Yes, one repair helped: {dict([('own fills', 'booking what each account really paid and got')]).get(good[0], good[0])}." if len(good) == 1 else f"{len(good)} of {len(R)} repairs helped.") + " Nothing is changed on a real account." + "".join(f"\n{r['title'].split(': ')[-1].capitalize()}. {W.get(r['verdict'], 'Not enough data yet')}: {r['why']}" for r in R[:6]) if R else "No experiment on file yet. Say: check trading.", "items": R}


@tool("friday_brief", "The trading part of the morning report", G, ready=_ready, hear=[r"^trading (?:report|brief)"])
def friday_brief(ctx):
    h = friday_health(ctx); when = _f()["venues"].when; E = [r for r in store.find("experiment", scope="real") if r.get("verdict") == "accepted"]
    return {"say": h["say"] + f" The newest record is from {when(h['read']['last'])}." + (" Trading is off, keep-alive only." if h["off"] else ""), "items": [{"title": r["title"], "state": r["next"] or r["status"], "evidence": r["say"], "id": r["id"]} for r in h["open"]] + [{"title": f"Experiment {r['title']}", "state": f"{r['verdict']}, {r['why']}", "evidence": f"{r['cases']} cases on record", "id": r["id"]} for r in E], "level": h["level"]}


@tool("friday_map", "What every bot really is and where its numbers come from", G, ready=_ready, hear=[r"^(?:show )?(?:the )?(?:trading )?system map", r"^which bots do (?:i|we) have"])
def friday_map(ctx): M = _map(); return {"say": f"{len(M)} entries.\n" + "\n".join(f"{m['name']}: {m['what']} Now: {m['state']}." for m in M), "items": M}
