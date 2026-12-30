"""FRIDAY's explaining side: which bot reads what, why it did or did not trade, what the fills cost, whether two records agree. Everything here reads records. Nothing here can place, change, allow or stop a trade,
and no answer ever changes a risk limit. What is not on record is said as "not on record"."""
import collections, datetime as dt, json, re, time
from . import store, tools_accounts as A, when as clock
from .tools import Refused, call, tool

G, T, DAY = "Markets and money", {"type": "string", "maxLength": 200}, 86400
def F():
    from friday import book, checks, journal, learn, sources, venues
    return book, checks, journal, learn, sources, venues
def ready():
    try: F(); return True
    except ImportError as e: return f"The trading part needs the Python package {e.name} on this computer."
def J(env=None):
    j = F()[2].load()
    if not j: call("friday_check", {}); j = F()[2].load()
    if not j: raise Refused("There is no trading record here yet. Say: check trading.", "not_ready")
    return [e for e in j if env in (None, e["env"])]
nm = lambda a: F()[4].NAMES.get(a, a) or "no account named"; at = lambda t: F()[5].when(t); usd = lambda x, s=False: F()[5].usd(x, s); n_ = A._n
def named(q, js):
    """his words for an account -> its key, or None for "this account" """
    q = (q or "").strip().lower(); K = {e["acct"] for e in js if e["acct"]}; return next((k for k in K if q in (k.lower(), nm(k).lower())), None) or next((k for k in K if q and not re.match(r"(this|the|that|my|these|those)\b", q) and q in nm(k).lower()), None)
def group(e): return (F()[5].get(e["venue"]).parse(e["instrument"]) or {}).get("group") or e["instrument"]
def feeds(js):
    """{(instrument, source): its prices in the order they happened}"""
    g = collections.defaultdict(list)
    for e in js: g[e["instrument"], e["source"]].append(e) if e["type"] == "quote" else None
    return g
def reads(e, inst, src):
    """does this signal come from that price feed? A bot that names its own feed counts only for that one"""
    f = e["data"].get("feed"); return f == src if f else (F()[5].get("futures").parse(inst) or {}).get("group") == group(e)
def gaps(js):
    """times the market was open and a feed gave no price -> [(instrument, source, from, to, minutes, signals inside)]"""
    B, C, _, _, _, V = F(); out = []; lim = C.LIMITS["quote_gap_s"]
    for (i, s), q in feeds(js).items():
        v = V.get(q[0]["venue"])
        for a, b in zip(q, q[1:]):
            if b["at"] - a["at"] <= lim: continue
            n = sum(v.open_at(t) for t in range(int(a["at"]), int(b["at"]), 60)); hit = [e for e in js if e["type"] in ("decision", "skip") and a["at"] < e["at"] < b["at"] and reads(e, i, s)]
            out.append((i, s, a["at"], b["at"], n, hit))
    return out
def signals(js): return [e for e in js if e["type"] in ("skip", "decision")]
def pick(q, js, types):
    """the signal he means: its own name, an account, or the newest"""
    L = [e for e in js if e["type"] in types and e["decision"]]; q = (q or "").strip(); hit = [e for e in L if q and q in (e["decision"], f"{e['decision']}")] or ([e for e in L if e["acct"] == k] if (k := named(q, js)) else []) or L
    if not hit: raise Refused("There is no such signal on record.", "not_ready")
    return hit[-1]
def held(b, env, acct, inst=None):
    """what is really open by our own record: a trade the bot closed is closed, also when its exit fill never reached this record -> {instrument: qty}, trades closed without an exit fill"""
    q, blind = collections.Counter(), 0
    for (en, a, _), t in b["decisions"].items():
        if en == env and a == acct and t["qty"] and inst in (None, t["instrument"]): blind += bool(t.get("close")); q[t["instrument"]] += 0 if t.get("close") else t["qty"]
    own = collections.Counter({t_i: p["qty"] for (en, a, t_i), p in b["positions"].items() if en == env and a == acct and inst in (None, t_i)}); part = collections.Counter()
    for (en, a, _), t in b["decisions"].items():
        if en == env and a == acct: part[t["instrument"]] += t["qty"]
    return {i: x for i in set(q) | set(own) if (x := q[i] + own[i] - part[i])}, blind
def paused():
    try: from friday import ROOT; u = json.loads((ROOT / "trading_off.json").read_text("utf-8"))["until"]; return u if str(u)[:10] > dt.date.today().isoformat() else ""
    except (OSError, ValueError, KeyError, ImportError): return ""
VAL = lambda d: ", ".join(f"{k} {v}" for k, v in d.items() if k in ("side", "qty", "entry", "stop", "target", "fair", "price", "room", "limit", "ask") and v not in (None, ""))


# ------------------------------------------------------------------ bots and their data
@tool("bots_active", "Every bot with its strategy, market, account and last sign of life", G, "read", ready=ready, hear=[r"(?:what|which) bots are (?:active|running|on|alive|working)", r"(?:show |list )(?:me )?(?:all |the |my )?bots$"])
def bots_active(ctx):
    js, now, V = J(), time.time(), F()[5]; g = {}
    for e in js:
        if e["bot"]: r = g.setdefault((e["bot"], e["env"]), {"strategies": set(), "instruments": set(), "accounts": set(), "venue": e["venue"], "beat": 0, "last": 0}); r["strategies"].add(e["strategy"]); r["instruments"].add(e["instrument"].split(" ")[0] if e["venue"] == "futures" else "events"); r["accounts"].add(nm(e["acct"])); r["last"] = max(r["last"], e["at"]); r["beat"] = max(r["beat"], e["at"] if e["type"] == "beat" else 0)
    L = []
    for (b, env), r in g.items():
        t = r["beat"] or r["last"]; open_h = sum(V.get(r["venue"]).open_at(x) for x in range(int(t), int(now), 3600)) if now - t < 40 * DAY else 999; L.append({"bot": b, "env": env, "venue": r["venue"], "strategies": sorted(filter(None, r["strategies"])), "instruments": sorted(filter(None, r["instruments"])), "accounts": sorted(r["accounts"]), "last": t, "beat": bool(r["beat"]), "quiet": open_h > (1 if r["beat"] else 48), "hours": open_h})
    L.sort(key=lambda r: (r["quiet"], r["env"] != "live", -r["last"])); on = [r for r in L if not r["quiet"]]
    line = lambda r: f"{r['bot']} ({'real accounts' if r['env'] == 'live' else 'paper' if r['env'] == 'paper' else 'simulation'}, {', '.join(r['instruments'][:3])}): " + (f"stopped updating, last {'heartbeat' if r['beat'] else 'record'} {at(r['last'])}" if r["quiet"] else f"last {'heartbeat' if r['beat'] else 'record'} {at(r['last'])}")
    return {"say": (f"{n_(len(on), 'bot')} with fresh records. " if on else "No bot has a fresh record. ") + ". ".join(map(line, L[:7])) + "." + (f" Trading on the real accounts is paused until {clock.say(dt.datetime.fromisoformat(str(paused())[:10]), False)}, so quiet there is as it should be." if paused() and any(r["env"] == "live" and r["quiet"] for r in L) else "") + ("" if any(r["beat"] for r in L) else " None of them sends a heartbeat of its own: I go by its last record."), "items": L, "active": len(on)}
@tool("data_stale", "Which price feeds are old, next to what they should give", G, "read", ready=ready, hear=[r"(?:which|what) (?:data|feeds?|prices?) (?:is|are) (?:stale|old|late|behind)", r"is (?:any|the) (?:data|feed) (?:stale|old)"])
def data_stale(ctx):
    js, now, (B, C, _, _, _, V) = J(), time.time(), F(); L = []
    for (i, s), q in feeds(js).items():
        e, v = q[-1], V.get(q[-1]["venue"]); bar = e["data"].get("bar_s") or 60; miss = sum(v.open_at(t) for t in range(int(e["at"]) + bar, int(now), 60)); open_ = bool(v.open_at(now)); L.append({"instrument": i, "source": s, "at": e["at"], "seen": e["seen"], "every": bar, "missing_min": miss, "open": open_, "lag": e["seen"] - e["at"] if e["seen"] else None, "state": "old" if miss * 60 > max(C.LIMITS["quote_gap_s"], 2 * bar) else "closed" if not open_ else "fresh"})
    if not L: raise Refused("No price feed is on record.", "not_ready")
    L.sort(key=lambda r: -r["missing_min"]); m = lambda n: f"{n} minutes" if n < 120 else f"{n // 60} hours"
    line = lambda r: f"{r['instrument']} from {r['source'].split('/')[-1]}: newest price {at(r['at'])}, " + (f"{m(r['missing_min'])} of open market are missing" if r["state"] == "old" else "the market is closed now, so nothing is late" if r["state"] == "closed" else "on time") + (f", and it reached us {m(round(r['lag'] / 60))} after it happened" if r["lag"] and r["lag"] > 120 + r["every"] else "")
    return {"say": f"{n_(sum(r['state'] == 'old' for r in L), 'feed')} of {len(L)} are old. " + ". ".join(map(line, L[:5])) + ".", "items": L, "old": [r["source"] for r in L if r["state"] == "old"]}
@tool("session_gaps", "Missing stretches in the prices, and which signals fell inside", G, "read", ready=ready, hear=[r"(?:find|show|are there)(?: me)?(?: any| the)? (?:gaps|holes|missing (?:records|data|bars))(?: in| for)?(?: this| the| today's| my)?(?: session| data| feed| prices)?"])
def session_gaps(ctx):
    js = J(); L = gaps(js); real, rest = [g for g in L if g[4] * 60 > F()[1].LIMITS["quote_gap_s"]], [g for g in L if g[4] * 60 <= F()[1].LIMITS["quote_gap_s"]]
    line = lambda g: f"{g[0]}, {at(g[2])} to {at(g[3])}: {g[4]} open minutes without a price" + (f", {n_(len(g[5]), 'signal')} inside it ({', '.join(sorted({e['bot'] or e['strategy'] for e in g[5]}))})" if g[5] else ", no signal inside it")
    return {"say": (f"{n_(len(real), 'gap')}. " + ". ".join(map(line, real[-5:])) + "." if real else "No price is missing while the market was open.") + (f" {n_(len(rest), 'break')} where the market itself was closed {'is' if len(rest) == 1 else 'are'} normal." if rest else ""), "items": [{"instrument": g[0], "source": g[1], "from": g[2], "to": g[3], "minutes": g[4], "signals": [e["decision"] for e in g[5]]} for g in real], "breaks": len(rest)}
@tool("feed_hurt", "Which strategies a feed problem touched, and which not", G, "read", ready=ready, hear=[r"which (?:strategies|bots) (?:suffered|were hit|were hurt|were affected|are affected)(?: (?:from|by) (?:the |this )?(?:feed|data)(?: problem| outage| gap)?)?"])
def feed_hurt(ctx):
    js = J(); real = [g for g in gaps(js) if g[4] * 60 > F()[1].LIMITS["quote_gap_s"]]
    if not real: return {"say": "No feed problem is on record, so nobody suffered from one.", "hit": [], "safe": []}
    i, s, a, b, n, hit = max(real, key=lambda g: (len(g[5]), g[3])); near = {(e["bot"], e["strategy"]): e for e in js if e["type"] in ("decision", "skip", "beat") and e["bot"] and group(e) == ((F()[5].get("futures").parse(i) or {}).get("group"))}; bad, ok = [k for k, e in near.items() if reads(e, i, s)], [k for k, e in near.items() if not reads(e, i, s)]
    say = lambda k: k[0] + (f" ({k[1]})" if k[1] and k[1] != k[0] else "")
    return {"say": f"The {i} feed from {s.split('/')[-1]} was silent for {n} open minutes from {at(a)}. " + (f"Blind then: {', '.join(map(say, bad))}. " if bad else "") + (f"Not touched, on a feed of their own: {', '.join(map(say, ok))}. " if ok else "") + (f"Signals inside it: {', '.join(e['decision'] + ' (' + (e['bot'] or e['strategy']) + ')' for e in hit[:6])}." if hit else "No signal is on record inside it, so what was missed cannot be counted."), "hit": [list(k) for k in bad], "safe": [list(k) for k in ok], "signals": [e["decision"] for e in hit]}


# ------------------------------------------------------------------ why it decided what it decided
@tool("skip_why", "Why a signal was not traded, from what was written down at that moment", G, "read", {"which": T}, ready=ready, hear=[r"why (?:did|was|has) (?:the |my |this )?(?:bot |it |signal |trade )?(?:skip|not take|not trade|skipped|ignore|pass on)(?: (?:this|the|that|a))?(?: (?:signal|trade|entry))?(?: (?P<which>\S+@\S+))?"])
def skip_why(ctx, which=""):
    js = J(); e = pick(which, js, ("skip",)); d = e["data"]; same = [x for x in js if x["decision"] == e["decision"] and x["at"] <= e["at"] and x["id"] != e["id"]]; R = [x for x in same if x["type"] == "risk"]; took = [nm(x["acct"]) for x in js if x["decision"] == e["decision"] and x["type"] == "fill" and x["acct"] != e["acct"]]
    head = f"{e['bot'] or e['strategy']} on {nm(e['acct'])}, {at(e['at'])}: "
    if d.get("cause") == "unknown" or not str(d.get("why") or "").strip(): return {"say": head + "the signal was not traded and nobody wrote down why. I will not guess." + (f" Other accounts did take it: {', '.join(took)}." if took else "") + " What would settle it next time: one line from the bot for every signal it holds back.", "known": False, "id": e["id"], "decision": e["decision"]}
    return {"say": head + f"not traded, because {d['why']}." + (f" It knew then: {VAL(d) or ''}{'; ' if VAL(d) and R else ''}{'; '.join(str(x['data'].get('why') or VAL(x['data'])) for x in R)}." if VAL(d) or R else "") + (f" The record behind it: {d['evidence']}." if d.get("evidence") else "") + (f" Taken on: {', '.join(took)}." if took else ""), "known": True, "why": d["why"], "id": e["id"], "decision": e["decision"], "checks": [x["data"] for x in R]}
@tool("decision_again", "Rebuild a decision from only what was known at that moment", G, "read", {"which": T}, ready=ready, hear=[r"(?:recreate|rebuild|replay|reconstruct) (?:this|the|that|my)(?: last)? (?:decision|trade|signal|entry)(?: (?P<which>\S+@\S+))?"])
def decision_again(ctx, which=""):
    js = J(); e = pick(which, js, ("decision", "skip")); t = e["at"]; g = group(e); near = [x for x in js if x["type"] == "quote" and (F()[5].get(x["venue"]).parse(x["instrument"]) or {}).get("group", x["instrument"]) == g]; knew = [x for x in near if (x["seen"] or x["at"]) <= t]; later = [x for x in near if (x["seen"] or x["at"]) > t and x["at"] < t + DAY]
    known, held = F()[0].position_known([x for x in js if x["at"] <= t], e["env"], e["acct"]); before = [x for x in js if x["acct"] == e["acct"] and x["type"] == "fill" and x["at"] < t]; q = knew[-1] if knew else None
    return {"say": f"{at(t)}, {e['bot'] or e['strategy']} on {nm(e['acct'])}: {'signal ' if e['type'] == 'decision' else 'signal, not traded, '}{VAL(e['data']) or 'without numbers on record'}. " + (f"The newest price it could have seen: {q['data'].get('price')}, {max(0, round((t - q['at']) / 60))} minutes old. " if q else "No price from before that moment is on record. ") + ("What the account held was known. " if known else f"What the account held was not known: {held}. ") + (f"{n_(len(later), 'later price')} left out on purpose: {'it was' if len(later) == 1 else 'they were'} not known then." if later else "Nothing later was used."), "at": t, "used": [x["id"] for x in knew[-20:]], "left_out": len(later), "price": q and q["data"].get("price"), "fills_before": len(before), "decision": e["decision"]}
@tool("replay_differs", "The first moment a replay and the real record disagree", G, "read", {"which": T}, ready=ready, hear=[r"where (?:did|does) (?:the |my )?(?:replay|simulation|test|backtest) (?:differ|go wrong|diverge|part ways)", r"compare (?:the |my )?(?:replay|simulation) (?:with|to|and) (?:the |my )?(?:real|live|record).*"])
def replay_differs(ctx, which=""):
    js = J() + F()[2].load("sample"); real, sim = [[e for e in js if e["env"] == x and e["decision"]] for x in ("live", "sim")]; real = real or [e for e in js if e["env"] == "paper" and e["decision"]]
    if not sim: raise Refused("There is no replay on record to compare. Say for example: replay 2026-12-22.", "not_ready")
    key = lambda e: (e["at"], ("decision", "risk", "order", "fill", "close").index(e["type"]) if e["type"] in ("decision", "risk", "order", "fill", "close") else 9, e["seq"] or 0); per = lambda L: {d: sorted((e for e in L if e["decision"] == d and e["type"] in ("decision", "skip", "order", "fill", "close")), key=key) for d in {e["decision"] for e in L}}
    R, S = per(real), per(sim); D = []; both = set(R) & set(S)
    for d in both:
        for a, b in zip(R[d], S[d]):
            bad = f"the record has a {a['type']}, the replay a {b['type']}" if a["type"] != b["type"] else next((f"{k}: {a['data'].get(k)} on record, {b['data'].get(k)} in the replay" for k in ("side", "qty", "price", "usd", "reason") if a["data"].get(k) is not None and b["data"].get(k) is not None and a["data"][k] != b["data"][k]), "")
            if bad: D.append((min(a["at"], b["at"]), d, a["type"], bad, a["id"], b["id"])); break
        else:
            if len(R[d]) != len(S[d]): x = (R[d] if len(R[d]) > len(S[d]) else S[d])[min(len(R[d]), len(S[d]))]; D.append((x["at"], d, x["type"], f"only the {'record' if len(R[d]) > len(S[d]) else 'replay'} has a {x['type']}", x["id"], ""))
    for d in set(S) ^ set(R):
        L = (R.get(d) or S.get(d)); D.append((L[0]["at"], d, L[0]["type"], f"only the {'record' if d in R else 'replay'} has this signal", L[0]["id"], "")) if any(min(x["at"] for x in sim) - DAY <= L[0]["at"] <= max(x["at"] for x in sim) + DAY for _ in (0,)) else None
    D.sort(); return {"say": (f"First at {at(D[0][0])}, {D[0][1]}: {D[0][3]}. After that {n_(len(D) - 1, 'other signal')} differ{'s' if len(D) == 2 else ''} too; look at the first one first, the rest can follow from it." if D else f"Nowhere: {n_(len(both), 'signal')} are the same in both.") + " Sorted by when things happened, not by when the lines arrived.", "first": D and {"at": D[0][0], "decision": D[0][1], "type": D[0][2], "what": D[0][3], "evidence": [x for x in D[0][4:] if x]}, "differ": len(D), "same": len(both) - sum(d[1] in both for d in D)}


# ------------------------------------------------------------------ fills, positions, costs
@tool("fills_check", "Match every fill with its order and count none twice", G, "read", ready=ready, hear=[r"(?:check|verify|match) (?:these |the |my |all )?(?:recorded )?fills"])
def fills_check(ctx):
    js = J(); every = F()[2].load(current=False); b = F()[0].book(js); fills = {(e["env"], e["acct"], e["fill"]): e for e in js if e["type"] == "fill"}; two = len([1 for k, n in collections.Counter((e["env"], e["acct"], e["fill"]) for e in every if e["type"] == "fill").items() if n > 1]); O = {(e["env"], e["acct"], e["order"]): e for e in js if e["type"] == "order" and e["order"]}; got = collections.defaultdict(float); lone, over, part = [], [], []
    for (env, a, _), e in fills.items():
        if e["order"] and (env, a, e["order"]) in O: got[env, a, e["order"]] += e["data"]["qty"]
        else: lone.append(e)
    for k, o in O.items(): q = o["data"]["qty"]; (over if got[k] > q + 1e-9 else part if got[k] < q - 1e-9 else []).append((k, q, got[k]))
    ok = len(O) - len(over) - len(part)
    return {"say": f"{n_(len(fills), 'fill')} on record, {n_(ok, 'order')} filled in full." + "".join(f" Order {k[2]} on {nm(k[1])}: {g:g} of {q:g} filled." for k, q, g in part[:4]) + "".join(f" Order {k[2]} on {nm(k[1])} has more fills ({g:g}) than it asked for ({q:g}): look at this one." for k, q, g in over[:3]) + (f" {n_(two, 'fill')} came in twice and {'is' if two == 1 else 'are'} counted once." if two else "") + (f" {n_(len(lone), 'fill')} {'has' if len(lone) == 1 else 'have'} no order on record: the export does not carry the order numbers." if lone else ""), "orders": len(O), "full": ok, "part": [k[2] for k, _, _ in part], "over": [k[2] for k, _, _ in over], "twice": two, "no_order": len(lone)}
@tool("positions_compare", "What our fills add up to against what the broker says", G, "read", ready=ready, hear=[r"compare (?:the |my )?bots?(?:'s)? (?:and|with|to) (?:the )?brokers?(?:'s)?(?: positions?)?", r"(?:do|does) (?:the |my )?(?:bot|positions?) (?:match|agree with) (?:the )?broker"])
def positions_compare(ctx):
    js = J(); b = F()[0].book(js); L = []; now = time.time()
    for (env, a, i), p in b["positions"].items():
        if env == "sim" or p["venue"] != "futures": continue
        if (ours := held(b, env, a, i)[0].get(i, 0)) != p["qty"]: p = {**p, "qty": ours}
        after = [e for e in js if e["type"] == "fill" and e["acct"] == a and e["instrument"] == i and p["broker_at"] and e["at"] > p["broker_at"]]; st = "no word" if p["broker_at"] is None else "old" if after or now - p["broker_at"] > DAY else "same" if p["broker"] == p["qty"] else "differs"; L.append({"account": nm(a), "env": env, "instrument": i, "ours": p["qty"], "broker": p["broker"], "at": p["broker_at"], "state": st, "after": len(after)})
    if not L: raise Refused("No position is on record.", "not_ready")
    g = collections.defaultdict(list); [g[x["state"]].append(x) for x in L]
    return {"say": "".join(f"{x['account']}: our fills say {x['ours']:+g} {x['instrument']}, the broker says {x['broker']:+g}. " for x in g["differs"]) + (f"{n_(len(g['same']), 'position')} agree{'s' if len(g['same']) == 1 else ''}. " if g["same"] else "") + "".join(f"{x['account']}: the broker's last word is from {at(x['at'])}" + (f", {n_(x['after'], 'fill')} came after it" if x["after"] else "") + ", so it proves nothing about now. " for x in g["old"]) + (f"The broker's own position is not on record for {', '.join(sorted({x['account'] for x in g['no word']}))}." if g["no word"] else ""), "items": L}
@tool("account_bots", "Which bots trade an account and what they hold together", G, "read", {"acct": T}, ready=ready, hear=[r"(?:which|what) bots (?:use|trade|are on|share) (?P<acct>.+)"])
def account_bots(ctx, acct="this account"):
    js = J(); k = named(acct, js); K = [k] if k else sorted({e["acct"] for e in js if e["acct"] and e["env"] != "sim" and e["venue"] == "futures"}); b = F()[0].book(js); L = []
    for a in K:
        D = [t | {"env": x[0]} for x, t in b["decisions"].items() if x[1] == a and t["fills"]]; bots = sorted({t["bot"] or t["strategy"] for t in D}); H = held(b, D[0]["env"], a)[0] if D else {}; by = collections.Counter(); [by.update({(t["bot"] or t["strategy"], t["instrument"]): t["qty"]}) for t in D if t["qty"] and not t.get("close")]; both = [i for i in H if len({n for n, j in by if j == i}) > 1]; L.append({"account": nm(a), "bots": bots, "held": H, "by_bot": [[n, i, q] for (n, i), q in by.items()], "overlap": both})
    return {"say": " ".join(f"{x['account']}: {', '.join(x['bots']) or 'no bot has a fill there'}" + (f", holding {', '.join(f'{q:+g} {i}' for i, q in x['held'].items())} in all" if x["held"] else ", nothing open") + (f". {' and '.join(sorted({n for n, i, _ in x['by_bot'] if i in x['overlap']}))} overlap in {', '.join(x['overlap'])}: one position at the broker, counted once" if x["overlap"] else "") + "." for x in L[:6]), "items": L}
@tool("fills_cost", "Fees and slippage from the recorded prices", G, "read", ready=ready, hear=[r"what did (?:the |my |these )?(?:fills|trades|executions) cost(?: me| us)?", r"(?:show )?(?:my |the )?slippage"])
def fills_cost(ctx):
    js = J(); b = F()[0].book(js); V = F()[5]; fee, slip, n, none, worst = 0.0, 0.0, 0, 0, None
    for (env, a, d), t in b["decisions"].items():
        if env == "sim" or not t["fills"] or t["venue"] != "futures": continue
        fee += t["fees"]; e = t["fills"][0]; want = ((t.get("decision") or {}).get("data") or {}).get("entry") or ((t.get("order") or {}).get("data") or {}).get("price")
        if want is None: none += 1; continue
        x = V.get(t["venue"]).money(t["instrument"], 1 if e["data"]["side"] == "buy" else -1, e["data"]["qty"], want, e["data"]["price"]); slip += x; n += 1; worst = max(worst or (x, d), (x, d))
    if not n and not none: raise Refused("No futures fill is on record.", "not_ready")
    return {"say": f"Fees: {usd(fee)} on {n_(n + none, 'trade')}. " + (f"Slippage on the {n} with a price asked for: {usd(slip)} worse than asked" + (f", the worst {usd(worst[0])} on {worst[1]}. " if worst and worst[0] > 0 else ". ") if n else "") + (f"{n_(none, 'trade')} {'has' if none == 1 else 'have'} no expected price on record, so {'its' if none == 1 else 'their'} slippage is unknown and not counted as zero." if none else ""), "fees": round(fee, 2), "slippage": round(slip, 2), "measured": n, "unknown": none}
@tool("roll_check", "A change of futures contract, each contract on its own", G, "read", ready=ready, hear=[r"(?:check|show) (?:the )?(?:transition|roll|rollover|switch)(?: to (?:a |the )?new contract)?", r"did the (?:roll|rollover|contract change) .+"])
def roll_check(ctx):
    js = J(); V = F()[5]; v = V.get("futures"); g = collections.defaultdict(lambda: collections.defaultdict(list))
    for e in js:
        if e["venue"] == "futures" and (p := v.parse(e["instrument"])): g[e["env"], p["group"]][e["instrument"], p["expires"]].append(e)
    b = F()[0].book(js); L, bare = [], 0
    for (env, root), C in g.items():
        dated = sorted((k for k in C if k[1]), key=lambda k: k[1]); bare += sum(len([e for e in C[k] if e["type"] == "fill"]) for k in C if not k[1])
        for i, x in dated: E = C[i, x]; P = [p for (en, a, ins), p in b["positions"].items() if en == env and ins == i]; q = [e for e in E if e["type"] == "quote"]; L.append({"env": env, "root": root, "contract": i, "expires": x, "from": E[0]["at"], "to": E[-1]["at"], "fills": sum(e["type"] == "fill" for e in E), "usd": round(sum(p["usd"] for p in P), 2), "open": sum(p["qty"] for p in P), "first": q[0]["data"].get("price") if q else None, "last": q[-1]["data"].get("price") if q else None})
    pairs = [(a, c) for a, c in zip(L, L[1:]) if a["root"] == c["root"] and a["env"] == c["env"] and a["contract"].split()[0].lstrip("M") == c["contract"].split()[0].lstrip("M")]
    if not L: return {"say": f"The records name no contract month: {n_(bare, 'fill')} only say MNQ. So I cannot tell one contract from the next, and I do not mix them into one price line.", "items": [], "unnamed": bare}
    return {"say": ". ".join(f"{x['contract']} (ends {clock.say(dt.datetime.fromisoformat(x['expires']), False)}): {n_(x['fills'], 'fill')}, {usd(x['usd'], True)}" + (f", {x['open']:+g} still open" if x["open"] else "") for x in L) + "." + "".join(f" From {a['contract']} to {c['contract']} the price itself steps {c['first'] - a['last']:+,.2f}: that is the change of contract, not a gain or a loss, and it is in no result." for a, c in pairs if a["last"] and c["first"]) + "".join(f" {a['contract']} still holds {a['open']:+g} after {c['contract']} began." for a, c in pairs if a["open"]) + (f" {n_(bare, 'fill')} name no month and stand apart." if bare else ""), "items": L, "unnamed": bare}


# ------------------------------------------------------------------ rules, outcomes, evidence
PLAN = lambda a: "builder_25k" if "25" in a and "rapid" not in a else "rapid_eod_25k" if "rapid" in a else "builder_50k"
@tool("limit_note", "Write down that a rule of an account changed, from a day on", G, "write", {"what": T, "acct": T, "amount": T, "since": T}, ready=ready, hear=[r"the (?P<what>target|loss limit|profit target) (?:of|on|for) (?P<acct>.+?) (?:is now|changed to|went to|is) \$?(?P<amount>[\d,]+)(?: (?:since|from|on) (?P<since>.+))?"])
def limit_note(ctx, what, acct, amount, since=""):
    js = J(); a = named(acct, js); d = clock.at(since, A._now()) if since else None
    if not a: raise Refused(f"I have no account called {acct}.", "bad_input")
    w = "loss" if "loss" in what else "target"; r = store.put("account_rule", {"title": f"{nm(a)}: {what}", "acct": a, "what": w, "value": float(amount.replace(",", "")), "since": (d.start.date() if d else dt.date.today()).isoformat()}, source="you", by="owner"); return {"say": f"Noted: the {what} of {nm(a)} is ${r['value']:,.0f} from {clock.say(dt.datetime.fromisoformat(r['since']), False)}. This is a note for the progress report. It changes nothing in the bot.", "id": r["id"]}
def rule(a, what, day):
    """the account's rule on a day -> (value, since or checked, earlier values)"""
    R = sorted((r for r in store.find("account_rule", scope="real", limit=1000, acct=a) if r["what"] == what), key=lambda r: r["since"]); on = [r for r in R if r["since"] <= day]
    try: from friday import ROOT; p = json.loads((ROOT / "research/lit/mffu_rules.json").read_text("utf-8")); e = p.get(PLAN(a)) or {}; e = e.get("eval") if "profit_target" in (e.get("eval") or {}) else {**e, **{k: {"value": v, "checked": e["eval"].get("checked")} for k, v in ((e.get("eval") or {}).get("value") or {}).items()}}; f = next((e[k] for k in (("profit_target", "target") if what == "target" else ("max_loss", "mll")) if k in e), None)
    except (OSError, ValueError): f = None
    v = f and f.get("value"); v = next((v[k] for k in ("usd", "amount", "value") if k in v), None) if isinstance(v, dict) else v
    return (on[-1]["value"], on[-1]["since"], [(v, (f or {}).get("checked"))] * bool(v and v != on[-1]["value"]) + [(r["value"], r["since"]) for r in on[:-1]]) if on else (v, (f or {}).get("checked"), [])
@tool("eval_progress", "Each evaluation against its own rules, with the day of every number", G, "read", {"acct": T}, ready=ready, hear=[r"(?:show |what is )?(?:my |the )?eval(?:uation)?s?(?: account)? progress(?: (?:of|for|on) (?P<acct>.+))?", r"how far (?:is|are) (?:my |the )?eval(?:uation)?s?(?: .+)?"])
def eval_progress(ctx, acct=""):
    js = J("live") or J(); k = named(acct, js) if acct else None; last = {}
    for e in js:
        if e["type"] == "balance" and e["venue"] == "futures" and k in (None, e["acct"]): last[e["acct"]] = e
    if not last: raise Refused("No balance of an account is on record.", "not_ready")
    L, funded = [], []
    for a, e in last.items():
        day = dt.datetime.fromtimestamp(e["at"]).date().isoformat(); (tv, ts, tw), (lv, ls, lw) = rule(a, "target", day), rule(a, "loss", day); made = e["data"]["usd"] - float(e["data"].get("start") or 0)
        if "funded" in nm(a).lower(): funded.append(f"{nm(a)} {usd(made, True)}"); continue
        L.append({"account": nm(a), "acct": a, "at": e["at"], "made": round(made, 2), "target": tv, "target_since": ts, "loss": lv, "changed": [["target", *x] for x in tw] + [["loss limit", *x] for x in lw]})
    line = lambda x: f"{x['account']}: {usd(x['made'], True)}" + (f" of {usd(x['target'])} ({max(0, x['made'] / x['target']):.0%})" if x["target"] else ", its target is not on record") + f", balance of {at(x['at'])}" + (f", loss limit {usd(x['loss'])}" if x["loss"] else "") + "".join(f". The {w} was {usd(v)} before {clock.say(dt.datetime.fromisoformat(x['target_since'] if w == 'target' else x['target_since'] or x['target_since']), False) if x['target_since'] else 'that'}: days before the change are judged by the old one" for w, v, _ in x["changed"][:2])
    return {"say": ". ".join(map(line, L)) + "." + (f" Already funded, so no test any more: {', '.join(funded)}." if funded else "") + " A trailing loss limit moves with the best day: the firm's own page has the last word.", "items": L}
@tool("events_resolved", "Which event contracts are decided and which still wait", G, "read", ready=ready, hear=[r"(?:which|what) (?:events|contracts|bets|markets) (?:are|have been|got) (?:resolved|settled|decided)", r"(?:show )?(?:my |the )?(?:kalshi )?settlements"])
def events_resolved(ctx):
    js = [e for e in J() if e["venue"] == "kalshi"]; b = F()[0].book(js); now = time.time(); S = [e for e in js if e["type"] == "settle"]; res = {e["instrument"]: e["data"]["result"] for e in S}; W = []
    if not js: raise Refused("No event contract is on record.", "not_ready")
    for p in b["pending"]:
        e = next((x for x in reversed(js) if x["instrument"] == p["instrument"] and x["data"].get("deadline")), None)
        try: end = dt.datetime.fromisoformat(e["data"]["deadline"].replace("Z", "+00:00")).timestamp() if e else None
        except ValueError: end = None
        W.append({"contract": p["instrument"], "cost": p["cost"], "closed": bool(end and end < now), "deadline": end})
    D = [t for (_, _, d), t in b["decisions"].items() if t.get("settle") or t["fills"] and not t["qty"]]; won = sum(t["usd"] > 0 for t in D)
    return {"say": f"{n_(len(res), 'event')} decided on record; {n_(len(D), 'bet')} finished, {won} won, {usd(sum(t['usd'] for t in D), True)} after fees (paper money). " + (f"Waiting: " + "; ".join(f"{w['contract']}, {usd(w['cost'])} in it" + (", closed for trading but the exchange has not named the result, so it is open money and not a win or a loss" if w["closed"] else "") for w in W[:5]) + "." if W else "Nothing is waiting."), "decided": res, "finished": len(D), "won": won, "pending": W}
@tool("forecast_grade", "How often things happened next to how likely the forecast said", G, "read", ready=ready, hear=[r"how (?:well|good) (?:did|do|are|were) (?:my |the |our )?(?:forecasts|predictions|probabilities)(?: (?:match|fit|do).*)?", r"(?:show )?(?:the |my )?calibration"])
def forecast_grade(ctx):
    js = J(); R = {}
    for e in js:
        if e["type"] == "report" and e["data"].get("forecast") is not None and e["data"].get("won") is not None: R[e["data"].get("sid") or e["id"]] = (float(e["data"]["forecast"]), float(e["data"]["won"]))
    b = F()[0].book([e for e in js if e["venue"] == "kalshi"])
    for (_, _, d), t in b["decisions"].items():
        p = ((t.get("decision") or {}).get("data") or {}).get("fair")
        if p is not None and t.get("settle") and d.rsplit("@", 1)[0] not in R: R[d] = (float(p), F()[5].get("kalshi").settle_price(t["instrument"], t["settle"]["data"]["result"]))
    if not R: raise Refused("No finished forecast is on record.", "not_ready")
    g = collections.defaultdict(list); [g[min(int(p * 5), 4)].append((p, w)) for p, w in R.values()]; G_ = [{"from": k * 20, "to": k * 20 + 20, "n": len(L), "said": sum(p for p, _ in L) / len(L), "was": sum(w for _, w in L) / len(L)} for k, L in sorted(g.items())]; n = len(R); small = n < 100
    return {"say": f"{n_(n, 'finished forecast')}. " + ". ".join(f"Said {x['from']} to {x['to']}%: {x['n']} times, said {x['said']:.0%} on average, happened {x['was']:.0%}" for x in G_) + ". " + (f"Too few to judge: with {n} it can be luck. A verdict needs about 100, and at least 10 in each group." if small else f"The average miss is {sum(abs(x['said'] - x['was']) * x['n'] for x in G_) / n:.0%}."), "groups": G_, "n": n, "enough": not small}
@tool("versions_compare", "The version we use against a candidate: same signals, same fees, same days", G, "read", ready=ready, hear=[r"compare (?:the )?(?:baseline|current version|old version) (?:and|with|to|against) (?:the )?(?:candidate|new version).*"])
def versions_compare(ctx):
    js = [e for e in J() if e["env"] == "sim" and e["version"]]; V_ = sorted({e["version"] for e in js}, key=lambda v: v != "baseline")
    if len(V_) < 2: raise Refused("I need two versions replayed on the same days. Only " + (f"{V_[0]} is" if V_ else "nothing is") + " on record.", "not_ready")
    a, c = V_[0], V_[-1]; E = {v: [e for e in js if e["version"] == v] for v in (a, c)}; lo, hi = max(E[v][0]["at"] for v in (a, c)), min(E[v][-1]["at"] for v in (a, c)); ahead = [e for e in js if e["type"] == "decision" and any(isinstance(e["data"].get(k), (int, float)) and e["data"][k] > e["at"] for k in ("inputs_until", "asof", "uses"))]; bad = sorted({e["version"] for e in ahead}); R = {}
    for v in (a, c): D = [t for t in F()[0].book([e for e in E[v] if lo <= e["at"] <= hi])["decisions"].values() if t["fills"] and not t["qty"]]; q = sum(e["data"]["qty"] for t in D for e in t["fills"]); R[v] = {"trades": len(D), "usd": round(sum(t["usd"] for t in D), 2), "fee": round(sum(t["fees"] for t in D) / q, 3) if q else 0, "won": sum(t["usd"] > 0 for t in D)}
    fair = abs(R[a]["fee"] - R[c]["fee"]) < .02; s = lambda v: f"{v}: {n_(R[v]['trades'], 'trade')}, {R[v]['won']} won, {usd(R[v]['usd'], True)}"
    if bad: return {"say": f"No comparison: {', '.join(bad)} used numbers from after its own signal ({ahead[0]['decision']}, {round((max(ahead[0]['data'].get(k) or 0 for k in ('inputs_until', 'asof', 'uses')) - ahead[0]['at']) / 60)} minutes ahead). In real trading nobody has those, so its result counts for nothing.", "valid": False, "why": "future data", "results": R}
    return {"say": f"Same days ({at(lo)} to {at(hi)}). {s(a)}. {s(c)}. " + ("" if fair else "They paid different fees, so the dollars do not compare. ") + (f"Fewer than 30 trades: no reason to change anything." if min(r["trades"] for r in R.values()) < 30 else f"{c if R[c]['usd'] > R[a]['usd'] else a} made more here. It still has to hold on days nobody looked at.") + " Nothing changes by itself.", "valid": fair, "results": R}
@tool("shadow_result", "What a change would have done on the recorded signals, without an order", G, "read", ready=ready, hear=[r"what would (?:this|the|that) (?:change|candidate|version) have done", r"(?:show )?(?:the )?shadow (?:results?|evaluation|test)"])
def shadow_result(ctx):
    js = J(); base = {e["decision"]: e for e in js if e["type"] in ("decision", "skip") and e["env"] in ("live", "paper")}; sh = [e for e in js if e["type"] in ("decision", "skip") and e["env"] == "sim" and e["version"] and e["version"] != "baseline"]; same, other, diff = [], [], []
    if not sh: raise Refused("No shadow run is on record. It has to run on new signals first.", "not_ready")
    for e in sh:
        o = base.get(e["decision"])
        if not o: other.append((e, "the real bot has no such signal")); continue
        a, c = o["data"].get("inputs"), e["data"].get("inputs")
        if a and c and a != c: other.append((e, "the two saw different inputs")); continue
        same.append(e); diff += [(e, o)] if (e["type"], e["data"].get("side"), e["data"].get("qty")) != (o["type"], o["data"].get("side"), o["data"].get("qty")) else []
    bk = F()[0].book([e for e in js if e["env"] == "sim" and e["version"] and e["version"] != "baseline"])["decisions"]; rl = F()[0].book([e for e in js if e["env"] in ("live", "paper")])["decisions"]; u = lambda D: round(sum(t["usd"] for (_, _, d), t in D.items() if d in {e["decision"] for e in same} and t["fills"] and not t["qty"]), 2); word = lambda e: "no trade" if e["type"] == "skip" else VAL(e["data"]) or "a trade"
    return {"say": f"{n_(len(same), 'signal')} with the same inputs: it decided differently on {len(diff)}. " + ". ".join(f"{e['decision']}: {word(e)} instead of {word(o)}" for e, o in diff[:4]) + (". " if diff else "") + f"Its result on them {usd(u(bk), True)}, ours {usd(u(rl), True)}. " + (f"{len(other)} left out ({other[0][1]}). " if other else "") + "No order was ever sent for it.", "same": len(same), "different": len(diff), "left_out": len(other), "shadow": u(bk), "real": u(rl)}
@tool("repair_check", "Did a repair fix its own fault and break nothing else", G, "read", {"what": T}, ready=ready, hear=[r"did (?:this|the|that|our) (?:repair|fix) (?:really )?(?:work|help|hold)(?: .+)?"])
def repair_check(ctx, what=""):
    R = sorted((r for r in store.find("experiment", scope="real", limit=300) if isinstance(r.get("rows"), list) and r["rows"]), key=lambda r: r["at"]); R = [x for x in R if x.get("component") == R[-1].get("component")]; r = next((x for x in reversed(R) if x.get("verdict") == "accepted"), R[-1] if R else None) if R else None
    if not r: raise Refused("No repair was replayed yet. Say: check trading.", "not_ready")
    g = collections.defaultdict(lambda: [0.0, 0.0, 0]); bad_ = [x for x in r["rows"] if abs(x.get("old") or 0) > 1]
    for x in r["rows"]: k = x.get("strategy") or x.get("acct") or x.get("env") or "all"; g[k][0] += abs(x["old"] or 0); g[k][1] += abs(x["new"] or 0); g[k][2] += 1
    worse = [k for k, (o, n, _) in g.items() if n > o + .01]; better = [k for k, (o, n, _) in g.items() if n < o - .01]; say = lambda k: f"{nm(k)} from {usd(g[k][0])} off to {usd(g[k][1])}"
    return {"say": f"{r['title']}: " + ("yes. " if better and not worse else "no. " if worse else "it changed nothing. ") + (f"Better: {', '.join(map(say, better))}. " if better else "") + (f"But it breaks {', '.join(map(say, worse))}, so it does not go in. " if worse else f"{n_(len(g) - len(better), 'healthy case')} stayed as good as before. " if len(g) > len(better) else "") + "Tested on records only.", "accepted": bool(better and not worse), "worse": worse, "better": better, "id": r["id"]}
@tool("blocks_show", "Which checks held entries back, with the count and the record", G, "read", ready=ready, hear=[r"(?:which|what) (?:checks|rules|limits) (?:blocked|stopped|held back|prevented)(?: (?:the |my )?(?:entries|trades|signals|bots?))?", r"(?:show )?(?:the |my )?risk status"])
def blocks_show(ctx):
    js = J(); env = "live" if any(e["env"] == "live" for e in js) else js[-1]["env"]; js = [e for e in js if e["env"] == env]; g = collections.defaultdict(list)
    for e in js:
        if e["type"] == "skip" or e["type"] == "risk" and e["data"].get("ok") is False: g[str(e["data"].get("why") or "no reason on record")].append(e)
    unk = [a for a in sorted({e["acct"] for e in js if e["acct"]}) if not F()[0].position_known(js, env, a)[0]]; L = sorted(g.items(), key=lambda x: -len(x[1]))
    if not L and not unk: raise Refused("No blocked entry is on record.", "not_ready")
    return {"say": f"{sum(len(v) for _, v in L)} entries were held back. " + ". ".join(f"{len(v)} times: {k} (last {at(v[-1]['at'])}, {nm(v[-1]['acct'])})" for k, v in L[:5]) + "." + (f" On {', '.join(map(nm, unk))} it is not known what is held since the connection was lost. Until the broker says so, unknown counts as 'do not enter'." if unk else "") + " I report the limits. I cannot change them.", "items": [{"why": k, "count": len(v), "last": v[-1]["at"], "evidence": [e["id"] for e in v[-5:]]} for k, v in L], "unknown": unk}
@tool("research_next", "The next trading questions worth testing, each with what would prove it wrong", G, "read", ready=ready, hear=[r"what should (?:friday|we|i) (?:investigate|research|test|look at|study) next", r"(?:show )?(?:the )?research backlog"])
def research_next(ctx):
    js = J(); L = []; sk = [e for e in js if e["type"] == "skip" and e["data"].get("cause") == "unknown"]; b = F()[0].book([e for e in js if e["env"] == "live"]); noexit = [t for t in b["decisions"].values() if t["fills"] and t["qty"] and t.get("close")]; n = sum(1 for t in b["decisions"].values() if t["fills"]); q = F()[3].forecasts(js); done_ = [e for e in store.find("experiment", scope="real", limit=300)]
    if noexit: L.append({"title": "Book every exit at the account's own fill", "gap": f"{len(noexit)} of {n} real trades have no exit fill on record", "test": "Export one week with exit fills and compare the sum with the broker's balance", "fails_if": "the sum is still more than $1 off on any account", "size": len(noexit)})
    if sk: L.append({"title": "Write down why each signal was held back", "gap": f"{len(sk)} signals were not traded and nobody knows why", "test": "Log one line per held-back signal for two weeks", "fails_if": "one is still without a reason", "size": len(sk)})
    if q["n"] < q["need"]: L.append({"title": "Is our Kalshi forecast better than the market's price", "gap": f"{q['n']} finished forecasts of {q['need']} needed", "test": "Keep recording on paper, judge only on events after today", "fails_if": "the price alone is as close to the results", "size": q["need"] - q["n"]})
    base = n >= 100
    if not base: L.insert(0, {"title": "A baseline we can trust", "gap": f"only {n} real trades are on record, too few to call any version good or bad", "test": "Run the current version untouched on paper until 100 trades are on file", "fails_if": "its result is below zero after costs: then there is nothing to improve, only to replace", "size": 100 - n})
    if not L: return {"say": "No gap in the evidence stands out.", "items": []}
    return {"say": " ".join(f"{i}. {x['title']}: {x['gap']}. Test: {x['test'][0].lower() + x['test'][1:]}. It fails if {x['fails_if']}." for i, x in enumerate(L[:4], 1)) + (" The first one comes first: without it no other answer means much." if not base else "") + f" {n_(len(done_), 'experiment')} on file so far. None of this touches a live limit.", "items": L, "baseline": base}
