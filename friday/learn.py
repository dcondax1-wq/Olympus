"""What went wrong before, what is wrong now, and whether a repair helped. Incidents and experiments are records in the shared store; nothing here can change a live rule."""
import json, math, re
from core import store
from . import ROOT, book as B, checks, venues

KNOWN = json.loads((ROOT / "friday/known.json").read_text("utf-8"))
OPEN = ("open", "repair ready")


# ---- incidents
def file(findings, scope="real"):
    """findings of one cause become one incident. Seen again = the same incident; a closed one with NEW findings opens again; not seen any more = repaired when a repair landed, else quiet, and it stays searchable"""
    G = {}
    for f in findings: G.setdefault(f"{f['env']}:{f['case']}", []).append(f)
    was = {r["key"]: r for r in store.find("incident", scope=scope, limit=1000)}
    for key, g in G.items():
        k = KNOWN.get(g[0]["case"].split(":")[0], {}); old = was.get(key) or {}; keys = sorted(f["key"] for f in g); shut = old.get("status") == "closed"; again = shut and not set(keys) <= set(old["keys"]); money = [abs(f["usd"]) for f in g if f["usd"]]
        store.put("incident", {"title": k.get("title") or g[0]["say"][:110], "status": "closed" if shut and not again else k.get("status", "open"), "came_back": old.get("came_back", 0) + again, "layer": k.get("layer", g[0]["layer"]), "level": min((f["level"] for f in g), key=("bad", "warn", "unknown").index), "env": g[0]["env"], "say": g[0]["say"],
                               "bots": sorted({b for f in g for b in f["bots"]}), "accts": sorted({a for f in g for a in f["accts"]}), "usd": round(max(money), 2) if money else None, "times": len(g), "keys": keys, "findings": g[:30], "checks": sorted({f["check"] for f in g}), "began": min(f["at"] for f in g),
                               **{x: k[x] for x in ("component", "first_wrong", "proof", "impact", "repair", "patch", "test", "experiment", "unresolved", "next", "urgent") if x in k}}, key=key, scope=scope, source="friday/checks.py", by="friday")
    for key, r in was.items():
        if r.get("checks") and key not in G and r["status"] in OPEN: fix = KNOWN.get(key.split(":")[1], {}).get("repaired"); store.put("incident", {"status": "repaired", "repaired": fix} if fix else {"status": "quiet"}, id=r["id"], by="friday")
    return len(G)


def first(incidents):
    """what to look at next: an account that can be lost, then broken before unclear, many accounts before one, no repair yet before repair ready, then dollars"""
    return sorted((r for r in incidents if r["status"] in OPEN), key=lambda r: (r["env"] != "live", not r.get("urgent"), r["status"] == "repair ready", -(("unknown", "warn", "bad").index(r["level"]) + len(r["accts"])), -(r["usd"] or 0)))


def history(root=ROOT):
    """docs/omega/INCIDENT_HISTORY.md, the incidents found before FRIDAY, as searchable cases"""
    n = 0
    for l in (root / "docs/omega/INCIDENT_HISTORY.md").read_text("utf-8").splitlines():
        c = [x.strip() for x in l.strip("| \n").split(" | ")]
        if len(c) == 5 and re.fullmatch(r"\d{4}-\d\d-\d\d", c[0]):
            n += 1; still = bool(re.match(r"(Open|Fix queued|Owner)", c[3])); store.put("incident", {"title": c[1][:110], "say": c[1], "impact": c[2], "repair": c[3], "status": "old, not confirmed closed" if still else "closed", "layer": _layer(c[1]), "day": c[0], "seen_in": c[4], "bots": [], "accts": []}, key=f"history:{c[0]}:{c[1][:40]}", source="docs/omega/INCIDENT_HISTORY.md", by="friday")
    return n


def _layer(s): return next((l for l, w in (("accounting", r"booked|\$|balance|twin"), ("risk", "hedg|opposite|position"), ("operations", "silent|hung|stopped|update|task|alive|armed|inactiv"), ("data", "feed|bars|price")) if re.search(w, s, re.I)), "operations")
STOP = set("the a an of to and or in on for by is was it its with at no not from that this one so then had did were has as be are new bot pc account".split())
def _words(r): return {re.sub(r'(ped|ting|ing|ed|es|s|e|t)$', '', w) if len(w) > 4 else w for w in re.findall(r"[a-z]{3,}", " ".join(str(r.get(k) or "") for k in ("title", "say", "impact", "repair", "first_wrong", "layer", "component")).lower()) if w not in STOP}


def similar(r, n=3, scope="real"):
    """[(score, incident, shared words)] the closest earlier cases; r = an incident, or a sentence"""
    need = 1 if isinstance(r, str) else 2; r = {"say": r} if need == 1 else r; R = [x for x in store.find("incident", scope=scope, limit=1000) if x["id"] != r.get("id")]; W = {x["id"]: _words(x) for x in R}; me = _words(r); out = []
    for x in R:
        both = me & W[x["id"]]; s = sum(math.log((1 + len(R)) / sum(w in v for v in W.values())) for w in both) / math.sqrt(len(W[x["id"]]) + 1) + (.6 if x.get("layer") == r.get("layer") else 0)
        if len(both) >= need: out.append((round(s, 2), x, sorted(both)[:6]))
    return sorted(out, key=lambda o: -o[0])[:n]


# ---- one result, traced back through the layers
def trace(events, acct, decision, env="live"):
    """-> [{"layer", "ok": True | False | None, "say", "evidence"}]: every step of one trade; the first False is where it went wrong"""
    ev = [e for e in events if e["env"] == env]; t = B.book(ev)["decisions"].get((env, acct, decision)); w, u = venues.when, venues.usd
    if not t: return []
    out = []; step = lambda layer, ok, say, *e: out.append({"layer": layer, "ok": ok, "say": venues.plain(say), "evidence": [B.eid(x) for x in e if x]})
    F = [f for f in checks.run(events, max(e["at"] for e in events), env) if f["accts"] and acct in f["accts"] and any(B.eid(e) in f["evidence"] for e in t["events"])]; bad = lambda c: next((f for f in F if f["check"] == c), None)
    q = [e for e in ev if e["type"] == "quote" and not e["data"].get("last") and e["at"] <= t["events"][0]["at"]]; g = bad("quote_gap"); step("data", False if g else True if q else None, g["say"] if g else "The price feed was running." if q else "The prices the bot saw at that moment are not in the record.", *q[-1:])
    d = t.get("decision"); step("decisions", bool(d), f"{t['strategy']} wanted to {d['data']['side']} {d['data']['qty']:g} {t['instrument']} at {w(d['at'])}, stop {venues.px(d['data']['stop']) if d['data'].get('stop') else 'not on record'}." if d else "No signal on record.", d)
    k, s = t.get("risk"), t.get("skip"); step("risk", k["data"]["ok"] if k else None, (k["data"]["why"] or "The risk checks passed.") if k else "Which risk checks ran is not in the record.", k)
    if s and not t["fills"]: step("execution", True, f"Not traded: {s['data']['why']}.", s); return out
    x = bad("slippage") or bad("order_flow"); f = t["fills"]; step("execution", None if x or not f else True, x["say"] if x else f"Filled at {venues.px(f[0]['data']['price'])}." if f else "No fill on record.", *f)
    n, how, why = B.own_result(t); c = t.get("close")
    if c: wrong = n is not None and c["data"].get("basis") != "broker" and abs(n - c["data"]["usd"]) > checks.LIMITS["usd"]; step("accounting", None if n is None else not wrong, f"The bot booked {u(c['data']['usd'])}. " + (f"The account's own numbers give {u(n)}: {why}." if n is not None else f"It cannot be checked: {why}."), c)
    bal = [e for e in ev if e["type"] == "balance" and e["acct"] == acct]; a, z = next((e for e in reversed(bal) if c and e["at"] < c["at"]), None), next((e for e in bal if c and e["at"] >= c["at"]), None)
    if a and z: step("accounting", True, f"The broker's balance went from {u(a['data']['usd'])} to {u(z['data']['usd'])} between {w(a['at'])} and {w(z['at'])}: {u(z['data']['usd'] - a['data']['usd'], True)}.", a, z)
    return out


def first_wrong(steps): return next((s for s in steps if s["ok"] is False), None)


# ---- experiments: old against repaired, on the same input
RULES = {"as today: the strategy's own result": lambda t: t["close"]["data"]["usd"],
         "own fills": lambda t: t["close"]["data"]["usd"] if (n := B.own_result(t)[0]) is None else n,
         "one more tick of cost on every trade": lambda t: t["close"]["data"]["usd"] - (.5 * t["close"]["data"].get("qty", 1) if t["venue"] == "futures" else 0)}
TODAY = "as today: the strategy's own result"


def booking_cases(events):
    """every stretch where the broker's own number says what the booked trades should add up to. Kalshi: the ledger's paid result per bet"""
    out = []
    for env in ("live", "paper", "sim"):
        ev = [e for e in events if e["env"] == env]; D = B.book(ev)["decisions"]; bal = {}
        for e in ev:
            if e["type"] == "balance" and e["by"] == "broker": bal.setdefault(e["acct"], []).append(e)
        for a, g in bal.items():
            for x, y in zip(g, g[1:]):
                T = [t for (_, n, _d), t in D.items() if n == a and "close" in t and x["at"] < t["close"]["at"] <= y["at"]]
                if T and all(B.own_result(t)[0] is not None for t in T): out.append({"case": f"{venues.NAMES.get(a, a)}, {venues.when(x['at'])} to {venues.when(y['at'])}", "env": env, "acct": a, "venue": T[0]["venue"], "strategy": T[0]["strategy"], "truth": round(y["data"]["usd"] - x["data"]["usd"], 2), "trades": T})
        for (_, a, d), t in D.items():
            if t["venue"] == "kalshi" and "close" in t and "settle" in t: out.append({"case": f"{a}, {d}", "env": env, "acct": a, "venue": "kalshi", "strategy": t["strategy"], "truth": t["close"]["data"]["usd"], "trades": [t]})
    return out


def compare(cases, old, new, good=1.0):
    """error = dollars away from the broker. Accepted only if the broken case comes within `good`, no healthy case gets worse, and something was broken to begin with"""
    R = []
    for c in cases:
        e = [round(abs(c["truth"] - sum(f(t) for t in c["trades"])), 2) for f in (old, new)]; R.append({**{k: c[k] for k in ("case", "env", "acct", "venue", "strategy", "truth")}, "old": e[0], "new": e[1], "broken": e[0] > checks.LIMITS["usd"]})
    broken, worse = [r for r in R if r["broken"]], [r for r in R if not r["broken"] and r["new"] > r["old"] + .01]; left = [r for r in broken if r["new"] > good]
    why = "nothing in these cases was broken, so it cannot show a gain" if not broken else f"it makes {len(worse)} healthy case{'s' * (len(worse) > 1)} worse, first {worse[0]['case']}" if worse else f"the failure is still there: {usd(left[0]['new'])} off, it was {usd(left[0]['old'])}" if left else ""
    return R, not why, why or f"{len(broken)} broken case{'s' * (len(broken) > 1)} now within {usd(good)} of the broker, {len(R) - len(broken)} healthy cases no worse"
usd = venues.usd


def experiment(name, hypothesis, component, rows, ok, why, cutoff, scope="real", **more):
    """keeps the result, a rejected idea too; new evidence = a new version of the same record"""
    by = lambda k: {v: {"cases": len(g := [r for r in rows if r[k] == v]), "old": round(sum(r["old"] for r in g), 2), "new": round(sum(r["new"] for r in g), 2)} for v in sorted({r[k] for r in rows})}
    return store.put("experiment", {"title": name, "hypothesis": hypothesis, "component": component, "verdict": "accepted" if ok else "rejected" if ok is False else "not enough data yet", "why": why, "cutoff": cutoff, "rows": [r for r in rows if r["old"] or r["new"]][:20] or rows[:5], "cases": len(rows),
                                    "by_strategy": by("strategy"), "by_account": by("acct"), "by_market": by("venue"), "live": "Nothing changed on a real account. A live change needs the owner's yes.", **more}, key=f"experiment:{name}", scope=scope, source="friday/learn.py", by="friday")


def run_booking(events, scope="real"):
    cases = booking_cases(events); cut = max((e["at"] for e in events), default=0); out = []
    for new, hyp in (("own fills", "The error comes from copying the strategy's result. Booking the account's own entry and exit removes it."),
                     ("one more tick of cost on every trade", "The error is only a cost that was set too low.")):
        rows, ok, why = compare(cases, RULES[TODAY], RULES[new]); out.append(experiment(f"booking: {new}", hyp, "the step that books a finished trade", rows, ok, why, cut, scope, baseline=TODAY, metric="dollars away from the broker's balance", fails_if="the broken case stays more than $1 off, or any healthy case gets worse"))
    return out


def forecasts(events, need=100):
    """Kalshi: is our forecast better than the market's price? Fit on what was finished first, judge only on later events. A forecast given before the line whose result came after it is in neither part."""
    asked = {}
    for e in events:
        if e["venue"] == "kalshi" and e["type"] in ("skip", "decision") and e["data"].get("fair") is not None: asked.setdefault(e["decision"].rsplit("@", 1)[0], e["at"])
    R = sorted(({"asked": asked.get(e["data"]["sid"], e["at"]), "done": e["at"], **e["data"]} for e in events if e["type"] == "report" and "forecast" in e["data"]), key=lambda r: r["done"]); n = len(R); brier = lambda g, k: round(sum((r[k] - r["won"]) ** 2 for r in g) / len(g), 4) if g else None
    cut = R[n // 2]["done"] if R else 0; train, test = [r for r in R if r["done"] < cut], [r for r in R if r["asked"] >= cut]
    w = min((i / 10 for i in range(11)), key=lambda w: sum((w * r["forecast"] + (1 - w) * r["price"] - r["won"]) ** 2 for r in train)) if train else None
    late = [{**r, "mix": w * r["forecast"] + (1 - w) * r["price"]} for r in test] if train else []
    return {"n": n, "need": need, "forecast": brier(R, "forecast"), "price": brier(R, "price"), "learned_on": len(train), "judged_on": len(late), "left_out": n - len(train) - len(test), "mix": brier(late, "mix"), "price_later": brier(late, "price"),
            "say": f"{n} finished forecasts, {need} are needed before a verdict. " + (f"So far our forecast is off by {brier(R, 'forecast')}, the market's price by {brier(R, 'price')} (lower is better)." if R else "")}
