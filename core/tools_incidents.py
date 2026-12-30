"""FRIDAY: one trouble, every bot it touched. Futures, prop accounts and Kalshi are read from the same trading record; what went wrong is joined only where they really share something
(the same price feed, the same account, the same venue) and lies close in time. Read only: nothing here changes a record, and the replay happens in memory."""
import collections, time
from . import tools_trade as TR
from .tools import Refused, tool

G, T = "Markets and money", {"type": "string", "maxLength": 200}; NEAR = 2 * 3600; n_ = TR.n_


def odd(js, now=None):
    """everything irregular on record, oldest first -> [{at, to, what, kind, feed, venue, acct, bots, uids}]"""
    _, C, _, _, _, V = TR.F(); now = now or time.time(); out = []; name = {k: e for e in js for k in (e["uid"], e.get("id"))}
    for i, s, a, b, n, hit in TR.gaps(js):
        if n * 60 <= C.LIMITS["quote_gap_s"]: continue
        users = {e["bot"] for e in js if e["bot"] and e["type"] in ("decision", "skip", "beat", "order") and TR.reads(e, i, s)}; out.append({"at": a, "to": b, "what": f"the {i} prices from {s.split('/')[-1]} stopped for {n} open minutes", "kind": "feed", "feed": (i, s), "venue": "", "acct": "", "bots": sorted(users), "uids": []})
    for e in js:
        t = e["type"]; w = {"reject": "an order was rejected", "down": "the connection was lost", "restart": "it was started again"}.get(t) or ("a signal was not taken: " + str(e["data"].get("why") or "no reason written down") if t == "skip" and str(e["data"].get("cause") or "") in ("stale", "feed", "data", "late", "old price") or t == "skip" and ("stale" in str(e["data"].get("why")).lower() or "old price" in str(e["data"].get("why")).lower()) else "")
        if w: out.append({"at": e["at"], "to": e["at"], "what": w + (f" ({e['data']['why']})" if t == "reject" and e["data"].get("why") else ""), "kind": t, "feed": None, "venue": e["venue"], "acct": e["acct"], "bots": [e["bot"]] if e["bot"] else [], "uids": [e["uid"]], "e": e})
    for env in sorted({e["env"] for e in js}):
        for f in C.run(js, now, env):
            if f["check"] in ("quote_gap", "quote_stale", "not_taken", "no_signal", "keep_alive", "silent", "waiting", "lost_link", "clock", "version_change"): continue
            U = [x for x in f["evidence"] if x in name]
            if any({y for z in U for y in (z, name[z]["uid"])} & set(x["uids"]) and x["kind"] in ("reject", "down", "restart") for x in out): continue                    # the same event, already told
            out.append({"at": min((name[x]["at"] for x in U), default=f["at"]), "to": f["at"], "what": f["say"].rstrip("."), "kind": f["check"], "feed": None, "venue": next((name[x]["venue"] for x in U), ""), "acct": (f["accts"] or [""])[0], "bots": f["bots"], "uids": U})
    return sorted(out, key=lambda x: x["at"])
def join(L, js):
    """irregular things that share a feed, an account or a bot and lie close together become one trouble; the same hour alone joins nothing"""
    P = list(range(len(L)))
    def top(i):
        while P[i] != i: i = P[i]
        return i
    for i, a in enumerate(L):
        for j in range(i):
            b = L[j]; close = a["at"] - max(b["to"], b["at"]) <= NEAR; fd = b if b["feed"] else a if a["feed"] else None; o = a if fd is b else b
            same = a["feed"] and a["feed"] == b["feed"] or fd and o.get("e") and TR.reads(o["e"], *fd["feed"]) or fd and not o["feed"] and set(o["bots"]) & set(fd["bots"]) and o["at"] >= fd["at"] or not fd and (a["acct"] and a["acct"] == b["acct"] or a["venue"] and a["venue"] == b["venue"] and a["kind"] in ("down", "reject") and b["kind"] in ("down", "reject"))
            if close and same: P[top(i)] = top(j)
    C = collections.defaultdict(list); [C[top(i)].append(x) for i, x in enumerate(L)]; return sorted(C.values(), key=lambda g: g[0]["at"])
def around(js, g):
    """the bots that were at work then: {bot: a record of it}"""
    lo, hi = g[0]["at"] - 86400, max(x["to"] for x in g) + 86400; return {e["bot"]: e for e in js if e["bot"] and lo <= e["at"] <= hi and e["type"] in ("decision", "skip", "beat", "order", "fill")}
def why_not(e, g):
    """what keeps a bot out of a trouble, in words that can be checked"""
    f = next((x["feed"] for x in g if x["feed"]), None)
    if f: return f"reads {e['data'].get('feed', '').split('/')[-1] or 'a feed'} of its own" if e["data"].get("feed") and e["data"]["feed"] != f[1] else f"trades {'events on ' + e['venue'].capitalize() if e['venue'] != 'futures' else e['instrument']}, which does not use {f[0]} prices"
    a = next((x["acct"] for x in g if x["acct"]), ""); return f"trades on {TR.nm(e['acct'])}" if a and e["acct"] != a else "nothing irregular on record for it"
def healed(js, g):
    """the same record in memory, with the feed whole: every missing price filled with the last one -> the events, nothing is stored"""
    out = list(js)
    for x in g:
        if not x["feed"]: continue
        i, s = x["feed"]; last = next(e for e in js if e["type"] == "quote" and (e["instrument"], e["source"]) == (i, s) and e["at"] == x["at"]); step = last["data"].get("bar_s") or 60
        out += [{**last, "at": t, "seen": t, "uid": f"replay-{i}-{t}", "id": f"replay-{i}-{t}"} for t in range(int(x["at"]) + step, int(x["to"]), step)]
    return sorted(out, key=lambda e: e["at"])
def without(js, g):
    """in the replay a signal that was held back only because the price was old is no trouble any more"""
    f = [x for x in g if x["feed"]]; out = [x for x in odd(healed(js, g)) if not (x["kind"] == "skip" and any(TR.reads(x["e"], *y["feed"]) and y["at"] <= x["at"] <= y["to"] + 600 for y in f))]; have = {(x["kind"], x["at"], x["what"]) for x in out}; return [x for x in g if (x["kind"], x["at"], x["what"]) in have]


@tool("incident_map", "One trouble across all bots: what went wrong first, who it touched, who not and why, and what a replay without it shows", G, "read", {"what": T}, ready=TR.ready, hear=[
    r"^(?:show |open |draw )?(?:me )?(?:the |a )?(?:cross[- ]bot )?incident map(?: (?:for|of) (?P<what>.+?))?$", r"^what (?:broke|failed|went wrong) first(?: (?:on|for|in|with) (?P<what>.+?))?$", r"^which bots (?:share|have|had) (?:the |this )?(?:same )?(?:problem|trouble|incident)s?$", r"^(?:are|were) (?:these|the) (?:incidents|problems|troubles) (?:connected|related|the same)$"])
def incident_map(ctx, what=""):
    js = TR.J(); A = join(odd(js), js); W = (what or "").lower()
    if W and (M := [g for g in A if any(W in f"{x['what']} {' '.join(x['bots'])} {TR.nm(x['acct'])} {x['venue']}".lower() for x in g)]): A = M
    elif W: raise Refused(f"Nothing irregular is on record for {what}.", "bad_input")
    if not A: return {"say": "Nothing irregular is on record, for any bot.", "groups": [], "bots": []}
    def tell(g):
        f = g[0]; feed = next((x for x in g if x["feed"]), None); hit = {b for x in g for b in x["bots"]}; T_ = around(js, g); no = {b: why_not(e, g) for b, e in T_.items() if b not in hit}; still = without(js, g) if feed else None
        return {"first": {"at": f["at"], "what": f["what"], "feed": f["feed"], "account": TR.nm(f["acct"]) if f["acct"] else "", "venue": f["venue"]}, "from": f["at"], "to": max(x["to"] for x in g), "bots": sorted(hit), "how": {b: (f"reads the {feed['feed'][0]} prices from {feed['feed'][1].split('/')[-1]}" if feed and b in feed["bots"] else f"trades on {TR.nm(next(x['acct'] for x in g if b in x['bots']))}") for b in sorted(hit)}, "safe": no,
                "steps": [{"at": x["at"], "what": x["what"], "bots": x["bots"], "records": x["uids"]} for x in g], "replay": None if still is None else {"left": [x["what"] for x in still], "explained": len(g) - len(still)}}
    L = [tell(g) for g in A]; best = max(L, key=lambda g: (len(g["bots"]), g["from"])); f = best["first"]; rest = best["steps"][1:]
    say = f"First, {TR.at(f['at'])}: {f['what']}. " + (f"Touched: " + "; ".join(f"{b} ({w})" for b, w in best["how"].items()) + ". " if best["how"] else "No bot was working on it. ") + ("Not touched: " + "; ".join(f"{b} ({w})" for b, w in list(best["safe"].items())[:3]) + ". " if best["safe"] else "") + (f"After it: " + "; ".join(f"{TR.at(s['at'])}, {', '.join(s['bots']) or 'no bot'}: {s['what']}" for s in rest[:3]) + "." if rest else "")
    if best["replay"]: r = best["replay"]; say += f" Replayed in memory with the prices whole: " + ("none of it happens, so this one cause explains it all." if not r["left"] else f"{n_(len(r['left']), 'thing')} would still have gone wrong: {r['left'][0]}. That has another cause.")
    return {"say": say.strip() + (f" {n_(len(L) - 1, 'other trouble')} on record, not connected with this one." if L[1:] else ""), "groups": L[::-1], "bots": best["bots"], "safe": best["safe"], "first": best["first"], "steps": best["steps"], "replay": best["replay"]}
