"""One goal and one money move (owner 2026-12-31: "I feel like I'm just spitting ideas and don't really know what to do."). No AI, no network, nothing leaves the device.

    the goal line     "what is my goal", "how far am I from my first client": where he stands on the way to the first paying client, and the one next step. Counted from what was really sent, never guessed
    the money move    one thing each morning, the same one all day: a date that would cost him money comes first, then money owed to him, then somebody ready to pay, then the next first email
When the same move stays undone three days it gets smaller, not louder. No kind of trade, account or bot is ever a move."""
import datetime as dt, re, time
from . import context, store, tools, tools_bills as B, tools_ideas as I, when as clock
from .tools import Refused, tool
from .tools_money import usd

G = "Markets and money"
today, out, n_ = lambda: dt.date.today(), B.out, B.n_
biz = lambda n: f"{n} business{'' if n == 1 else 'es'}"
RATE = 30                                                                                    # emails until he knows his own rate (core/tools_earn.py says the same)


def asked():
    from . import tools_earn as E
    return (store.meta("earn.log") or {}).get("asked", 0) + len(E.asked())
def client():
    from . import tools_earn as E
    return bool(E.clients())
def goal(): return next((g for g in store.find("goal", scope="real", limit=50, status="active") if re.search(r"\bclients?\b", g["title"], re.I)), None)
def papers(): return [d for d in store.find("draft", scope="real", limit=2000) if "proposal" in str(d.get("type") or "").lower() and d.get("sent")]


@tool("goal_line", "One line: how far it is to the first paying client, and the next step", G, "read", {"any": {"type": "boolean"}})
def goal_line(ctx, any=False):
    g = goal(); others = store.find("goal", scope="real", limit=5, status="active")
    if any and not g and others: return tools.call("goal_show", {}, ctx["agent"])
    n, p = asked(), len(papers()); by = g and g.get("by_day"); left = (dt.date.fromisoformat(by) - today()).days if by else None; when = f", {n_(left, 'day')} left" if left is not None and left > 0 else ", its day is over: say a new one" if by else ""
    if client(): return out(f"The first paying client is on file{when if g else ''}. The next one comes easiest from the first: ask them who else needs a site.", line={"asked": n, "of": RATE, "paid": True}, follow=["What's my money move?"])
    where = "nobody has been asked yet" if not n else f"{biz(n)} asked" + (f", {n_(p, 'proposal')} out" if p else "") + ", no payment yet"; more = max(0, RATE - n); weeks = max(1, (left or 0) / 7); a = -(-more // weeks) if left and left > 0 else 0
    pace = f" About {a:.0f} {'email' if a == 1 else 'emails'} a week brings you to {RATE} asked by then." if a and more else ""; step = move_client(n)
    return out(f"Goal: the first paying client{when}. {B.cap(where)}.{pace} Next: {step['do']}, {step['min']} minutes.", f"Goal: the first paying client{when}.\nWhere you are: {where}.{pace}\n{RATE} asked is where you know your own rate. It is a count you can keep, not a promise of a client.\nNext: {step['do']}. {step['why']}" + ("" if g else "\nNo day is set. Say: my goal is my first paying client by March."), line={"asked": n, "of": RATE, "paid": False}, follow=["What's my money move?", *([] if g else ["My goal is my first paying client by March"])])


# ------------------------------------------------------------------ the move
def move_client(n):
    from . import tools_earn as E
    half = E.usd(E.book()["half"])
    if client(): return dict(id="refer", do="ask your client who else needs a website", why="A name from somebody happy beats ten cold emails.", min=10, say="write a text to ask for a referral")
    if n < 1: return dict(id="client", do="write the first email to one business", why=f"Nobody has been asked yet, so nobody can say yes. A yes is {half} at the start.", min=15, say="help me get a client")
    if n < 10: return dict(id="client", do="send one more first email", why=f"{biz(n)} asked so far. Ten is the first number that tells you anything.", min=15, say="help me get a client")
    return dict(id="follow", do="follow up once with everyone who did not answer", why=f"{n} asked. One short follow-up after three days is where many answers come from.", min=20, say="write a text to follow up on the website")


def moves():
    """every move there is today, the best first. Dates that cost money, money owed, somebody ready to pay, the first client, then the small ones"""
    L, t = [], today()
    for b in B.bonuses():
        if b["status"] == "open" and b.get("until") and 0 <= (d := (dt.date.fromisoformat(b["until"]) - t).days) <= 7: L.append(dict(id=f"bonus {b['id']}", do=f"finish the {b['title']} bonus", why=B.state(b), min=10, say="what is left on my bonus"))
    for r in B.subs():
        if r.get("status") == "cut" and r["next"] and (dt.date.fromisoformat(r["next"]) - t).days <= 3: L.append(dict(id=f"cut {r['id']}", do=f"cancel {r['title']} yourself", why=f"It takes {usd(r['cents'])} again on {store.nice(dt.date.fromisoformat(r['next']), '%B %d')}, {B.year_(r)} a year.", min=10, say=f"where do I cancel {r['title']}"))
    from . import tools_money as M
    late = [i for i in M.bills() if i["got"] + i["pending"] < i["total"] and str(i["due"] or "9999")[:10] < str(t)]
    for i in sorted(late, key=lambda i: str(i["due"]))[:1]: d = (t - dt.date.fromisoformat(str(i["due"])[:10])).days; L.append(dict(id=f"late {i['id']}", do=f"write to {i['client'] or i['title']} about the {usd(i['total'] - i['got'], i['currency'])} they owe", why=f"It is {n_(d, 'day')} late, and it is money you earned already.", min=5, say="who owes me money"))
    D = [r for r in I.all_(("do",)) if r.get("said") == "DO" or r.get("yours") == "do"]; ready = [r for r in D if I.READY.search(r["text"]) and r.get("of") != "client"]
    for r in ready[:1]: L.append(dict(id=f"idea {r['id']}", do=f"answer the person who wants to pay: {I.low(r['title'])}", why="Somebody ready to pay goes before every other idea.", min=15, say="my ideas"))
    L.append(move_client(asked()))
    for r in [r for r in D if r not in ready and r.get("of") != "client"][:1]: v = I.judge(r["text"], r.get("his")); L.append(dict(id=f"idea {r['id']}", do=v["step"] or f"take the first step on {I.low(r['title'])}", why=f"It belongs to your idea: {I.low(r['title'])}.", min=20, say="my ideas"))
    if not store.meta("bills.hunt"): L.append(dict(id="statement", do="open one bank statement and let me look for charges you forgot", why="It costs ten minutes, and what it finds is saved every month.", min=10, say="read my statement"))
    elif c := next((r for r in B.subs() if not r["need"] and not r.get("kept") and r.get("status") != "cut"), None): L.append(dict(id=f"look {c['id']}", do=f"decide on {c['title']}: keep it or cancel it", why=f"It is {B.year_(c)} a year.", min=5, say="what should I cancel"))
    return L


SMALL = {"client": dict(do="write down the name of one business with a bad website", why="The email stayed undone for three days, so today is only the name. The email is for tomorrow.", min=5), "follow": dict(do="follow up with one business, only one", why="The whole list stayed undone for three days. One is enough today.", min=5)}
def past(): return store.meta("moves") or []
def pick(skip=()):
    """today's move: the one of this morning while it still stands, else the best that was not put away today"""
    H = past(); L = moves(); t = str(today()); now = next((h for h in H if h["day"] == t and h["state"] in ("open", "done")), None); off = {h["id"] for h in H if h["day"] == t and h["state"] == "other"} | set(skip)
    if now and now["state"] == "open" and now["id"] == "client" and asked() > now.get("asked", 0): now = mark("done") or now          # he said "I sent 3 emails": that was it
    if now and now["state"] == "done": return now
    if now and now["id"] not in off and any(m["id"] == now["id"] for m in L): return now
    m = next((m for m in L if m["id"] not in off), None)
    if not m: return None
    B4 = [h for h in H if h["day"] < t and h["state"] != "other"][-3:]
    if m["id"] in SMALL and len(B4) == 3 and all(h["id"] == m["id"] and h["state"] == "open" and not h.get("small") for h in B4): m = {**m, **SMALL[m["id"]], "small": True}
    m = {**m, "day": t, "state": "open", "asked": asked()}; store.meta("moves", [*[h for h in H if not (h["day"] == t and h["state"] == "open")], m][-60:]); return m
def mark(state):
    t = str(today()); H = past(); i = next((i for i, h in reversed(list(enumerate(H))) if h["day"] == t and h["state"] == "open"), None)
    if i is None: return None
    H[i] = {**H[i], "state": state}; store.meta("moves", H); return H[i]


@tool("move_today", "The one money move of today", G, "write", {"morning": {"type": "boolean"}})
def move_today(ctx, morning=False):
    m = pick()
    if not m: return out("That was every move I have for today. Rest is allowed.")
    if m["state"] == "done": return {"say": "", "quiet": True} if morning else out(f"Done for today: {m['do']}. The next one comes tomorrow.", move=m)
    return out(f"Today's money move: {m['do']}. {m['why']} {m['min']} minutes.", move={k: m[k] for k in ("do", "why", "min", "say")}, follow=[B.cap(m["say"]), "Did it", "Another one"])


@tool("move_mark", "He did today's money move, or wants another one", G, "write", {"to": {"type": "string", "enum": ["done", "other", "rest"]}}, need=["to"])
def move_mark(ctx, to):
    if to == "other":
        m = mark("other")
        if not m: return move_today(ctx)
        return move_today(ctx)
    m = mark("done" if to == "done" else "rest")
    if not m: return out("No move is open today. Say: what's my money move.")
    if to == "rest": return out("Fine, not today. A new one comes tomorrow.")
    k = len({h["day"] for h in past() if h["state"] == "done" and h["day"] > str(today() - dt.timedelta(7))}); return out(f"Counted. {n_(k, 'day')} with a money move in the last seven." + (" How many emails went out? Say: I sent 2 emails." if m["id"] in ("client", "follow") and not m.get("small") else ""), follow=["What is my goal?"])


HEAR = [(re.compile(r + r"[ .!?]*", re.I), n, a) for r, n, a in (
    (r"(?:what(?:'s| is)|tell me|show me|say) (?:my |the |our )(?:one |main |big |only |number one |money |biggest )?goal(?: again| right now| line)?|(?:my |the )?goal line|what am i (?:working (?:toward|towards|for)|doing (?:all )?this for)", "goal_line", {"any": True}),
    (r"(?:how (?:far|close) am i|how (?:far|close) are we|where am i|where do i stand|am i (?:close|getting closer|on (?:track|the way))|how (?:is|'s) it going)(?: still)? (?:from|to|with|on|for) (?:getting |landing |finding )?(?:my |the |a )?first (?:paying |real )?(?:client|customer)", "goal_line", {}),
    (r"(?:what(?:'s| is| are)|give me|tell me|show me|do i have) (?:my |the |a |today's |one |your )*(?:daily |morning |next )?money moves?(?: (?:of|for) (?:today|the day|this morning)| today| this morning| now)?|(?:my |today's |one |the )?(?:daily )?money move(?: of the day| today| please)?", "move_today", {}))]
ON = [(re.compile(r, re.I), to) for r, to in ((r"(?:i )?(?:just )?(?:did it|did that|done|finished(?: it)?|it(?:'s| is) done|that(?:'s| is) done|did (?:my |the )?(?:money )?move)", "done"), (r"(?:give me )?(?:another|a different|something else|another (?:one|move)|a different (?:one|move))(?: please)?|not that(?: one)?|what else", "other"), (r"not today|skip (?:it|today|that)|no(?:t)? (?:money )?move today|leave me alone(?: today)?", "rest"))]
OWN = re.compile(r"(?:i )?(?:just )?(?:did|finished|done with) (?:my|the|today's) (?:daily )?money move(?: today)?", re.I)


def mine(text):
    t = I.bare(text)
    if not t or len(t) > 160: return None
    if OWN.fullmatch(t): return "move_mark", {"to": "done"}
    for r, n, a in HEAR:
        if r.fullmatch(t): return n, dict(a)
    did = context.talk().get("did") or []
    if did and did[0]["tool"] in ("move_today", "move_mark") and time.time() - did[0]["at"] < 12 * 3600:
        for r, to in ON:
            if r.fullmatch(t): return "move_mark", {"to": to}
    return None


def early_goals(text):
    try: return mine(text)
    except Exception as e: store.log("jarvis", f"tools_goals could not read a sentence: {type(e).__name__}", level="warn"); return None
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_goals"]; tools.EARLY.insert(0, early_goals)
