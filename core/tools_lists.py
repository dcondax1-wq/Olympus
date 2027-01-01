"""Lists by any name, reminders that come again, one free hour, a diary, where the money goes: everyday sentences on what is kept here already.
Only his own store is read and changed. A subscription is never cancelled for him: the page where he does it is one tap away."""
import datetime as dt, re
from . import connections as C, missions, store, tools, tools_everyday as E, tools_handy as H, tools_money as MO, tools_quick as Q
from .tools import Refused, call, tool

ME, PLAN, G = "Missions and memory", "Planning", "Markets and money"; T = {"type": "string", "maxLength": 300}; n_ = E.n_
go = lambda ctx, t, **a: call(t, a, ctx["agent"], ctx["mission"], ctx["step"])
bare = lambda s: re.sub(r"^(?:my|the|our|a|an) | list$", "", s.strip(" ."), flags=re.I).lower()


# ------------------------------------------------------------------ lists
def lists(): return sorted(store.find("list", scope="real", limit=500), key=lambda x: -x["at"])
def named(s): return next((r for r in lists() if bare(r["title"]) == bare(s)), None)
@tool("list_new", "Start an empty list with any name", ME, "write", {"name": T}, need=["name"])
def list_new(ctx, name):
    k = bare(name)
    if r := named(k): n = sum(not i["done"] for i in r["items"]); return {"say": f"You have that list already, with {n_(n, 'thing')} on it.", "items": [r]}
    r = store.put("list", {"title": k, "items": []}, key=k, by="owner"); return {"say": f"Your {k} list is ready. Say: add something to {k}.", "items": [r]}
@tool("list_drop", "Put a whole list away; undo brings it back", ME, "write", {"name": T}, need=["name"])
def list_drop(ctx, name):
    if not (r := named(name)): raise Refused(f"I found no list called {bare(name)}." + (f" You have: {', '.join(bare(x['title']) for x in lists()[:6])}." if lists() else ""), "bad_input")
    store.drop(r["id"]); return {"say": f"The {bare(r['title'])} list is put away. Say undo that, and it is back.", "id": r["id"]}
@tool("list_off", "Take something off the list you used last", ME, "write", {"item": T}, need=["item"])
def list_off(ctx, item):
    m = re.fullmatch(r"(?P<w>.+?) (?:off|from|out of|on)(?: of)? (?:my|the|that|your|our) (?:(?P<l>[\w' ]+?) )?list", item.strip(" ."), re.I); item, own = (m["w"], m["l"]) if m else (item, None)          # "eggs off the shopping list"
    w = re.sub(r"^(?:the|my|those|that) ", "", item, flags=re.I).lower(); own = "shopping" if own and re.fullmatch(r"grocer(?:y|ies)|food", own, re.I) and not named(own) else own; flat = lambda x: re.sub(r"[\s-]+", " ", x.lower()); L = [r for r in lists() if own and own.lower() in r["title"].lower()] or lists(); r = next((r for r in L if any(flat(w) in flat(i["text"]) and not i["done"] for i in r["items"])), None); item = w if m else item
    if not r: raise Refused(f"I see no {w} on any list.", "bad_input")
    return go(ctx, "list_cross", item=item, list=bare(r["title"]))


# ------------------------------------------------------------------ reminders, also those that come again
def again(): return [s for s in store.find("schedule", on=True, limit=300) if str(s.get("title")).lower().startswith("remind me")]
@tool("remind_off", "Take reminders back, the ones that come again too", PLAN, "write", {"what": T})
def remind_off(ctx, what="all"):
    w = re.sub(r"^(?:to|about|for|me to) ", "", what.lower().strip(" .")); every = w in ("all", "everything", ""); L = again(); hit = [s for s in L if every or w in s["title"].lower()]
    if not hit: return go(ctx, "ring_drop", what="all" if every else what)
    one = go(ctx, "ring_drop", what="all") if every and E.rings() else {}; [store.put("schedule", {"on": False}, id=s["id"], by="owner") for s in hit]
    return {"say": "Off: " + "; ".join(re.sub(r"^remind me (?:to |about )?", "", s["title"], flags=re.I) for s in hit) + "." + (f" {one['say']}" if one.get("ok") else ""), "items": [s["id"] for s in hit]}
@tool("free_at", "Are you free at one hour", PLAN, "read", {"when": T}, need=["when"])
def free_at(ctx, when):
    from . import tools_accounts as A
    m = re.search(r"\b(\d{1,2})(?::(\d\d))? ?([ap])?\.?m?\b\.?|\b(noon)\b", when, re.I); d = H.day_of(re.sub(r"\b(?:at|on|around|from) |" + re.escape(m[0] if m else "\0"), " ", when, flags=re.I).strip() or "today") if m else None
    if not d: raise Refused("Which hour? Say: am I free tomorrow at 3 pm.", "bad_input")
    h = 12 if m[4] else int(m[1]) % 12 + (12 if (m[3] or "").lower() == "p" or not m[3] and int(m[1]) % 12 < 8 else 0) if not (m[1] and int(m[1]) > 12) else int(m[1])
    if h > 23: raise Refused("Which hour? Say: am I free tomorrow at 3 pm.", "bad_input")
    a = dt.datetime(d.year, d.month, d.day, h, int(m[2] or 0)).astimezone(); b = a + dt.timedelta(hours=1); ev = [e for e in A.between(A._day(d.isoformat()), A._day((d + dt.timedelta(1)).isoformat())) if clock_(e["start"]) < b and clock_(e.get("end") or e["start"]) > a and not e.get("allday")]; T_ = [t for t in E.rings() if a.timestamp() - 60 <= E.at_(t) < b.timestamp()]
    day = H.nice(d); at = f"{h % 12 or 12}:{a:%M} {'AM' if h < 12 else 'PM'}"; no = "" if A._seen() else " No calendar is read here, so I only know your own list."
    return {"say": (f"No. {day[0].upper() + day[1:]} at {at} you have {', '.join(e['title'] for e in ev)}." if ev else f"Yes, nothing is written down for {day} at {at}.") + (f" A reminder rings then: {', '.join(t['title'] for t in T_)}." if T_ else "") + no, "free": not ev, "events": ev}
def clock_(s): x = dt.datetime.fromisoformat(str(s)); return x if x.tzinfo else x.astimezone()


# ------------------------------------------------------------------ a diary
@tool("diary_write", "A line in your diary, with the day; it stays on this device", ME, "write", {"text": T}, need=["text"])
def diary_write(ctx, text): r = store.put("diary", {"title": f"Diary, {dt.date.today():%B} {dt.date.today().day}", "text": text.strip(), "day": dt.date.today().isoformat()}, by="owner", source="said"); return {"say": "In your diary. It stays on this device. Say read my diary to hear the last days.", "items": [r]}
@tool("diary_read", "The last days of your diary", ME, "read", {"when": T})
def diary_read(ctx, when=""):
    t = dt.date.today(); mon = t - dt.timedelta(t.weekday()); lo, hi = (mon - dt.timedelta(7), mon - dt.timedelta(1)) if "last week" in when.lower() else (mon, t) if "this week" in when.lower() else ((d := t - dt.timedelta(1)), d) if "yesterday" in when.lower() else (dt.date.min, t)
    L = [r for r in store.find("diary", scope="real", limit=400) if lo.isoformat() <= r["day"] <= hi.isoformat()]
    if not L: return {"say": f"Nothing is in your diary{' from ' + when if when else ' yet'}. Say: dear diary, and how the day was.", "items": []}
    return {"say": " ".join(f"{dt.date.fromisoformat(r['day']):%A}: {r['text'].rstrip('.')}." for r in L[:5][::-1]), "items": L[:20]}
@tool("note_last_drop", "Put your newest note away; undo brings it back", ME, "write", {})
def note_last_drop(ctx):
    L = sorted(store.find("note", scope="real", limit=300), key=lambda r: -r["at"])
    if not L: raise Refused("There is no note.", "bad_input")
    store.drop(L[0]["id"]); return {"say": f"Put away: {missions.name(L[0])}. Say undo that, and it is back.", "id": L[0]["id"]}


@tool("answer_keep", "Keep the last answer as a note", ME, "write", {})
def answer_keep(ctx):
    c = next((c for c in sorted(store.find("chat", limit=30), key=lambda c: -c["at"]) if c.get("say") and c.get("ok") is not False and c.get("did") != "answer_keep"), None)
    if not c: raise Refused("There is no answer to keep yet.", "bad_input")
    r = store.put("note", {"title": c["text"][:80], "text": c.get("detail") or c["say"]}, by="owner", source="said"); return {"say": f"Kept as a note: {r['title'].rstrip('.?!')}.", "items": [r]}
@tool("can_wait", "What on your list can wait", PLAN, "read", {})
def can_wait(ctx):
    from . import tools_work as K
    L = K.rank(K.open_())[::-1]; L = [t for t in L if t["urgent"] <= 40]
    if not L: return {"say": "Nothing on your list can wait: all of it is due by tomorrow, or your list is empty.", "items": []}
    return {"say": "This can wait: " + "; ".join(t["title"] for t in L[:3]) + (f", and {len(L) - 3} more" if len(L) > 3 else "") + ".", "items": L[:12]}
@tool("quiet_people", "Who you have not talked to for a while", ME, "read", {"days": {"type": "integer", "minimum": 1, "maximum": 3650}})
def quiet_people(ctx, days=14):
    P = store.find("contact", scope="real", limit=500); now = dt.datetime.now().timestamp(); L = sorted(((max([(r.get("last") or {}).get("at") or C.epoch(r.get("start") or r.get("day") or "") or r["made"] for r in store.linked(p["id"]) if r["kind"] in ("call", "thread", "event", "touch")] or [0]), p) for p in P), key=lambda x: x[0]); L = [(a, p) for a, p in L if a < now - days * 86400]
    if not P: raise Refused("Nobody is in your contacts yet. Say: add Sam Reed to my contacts.", "bad_input")
    if not L: return {"say": f"You talked to everybody in your contacts in the last {days} days.", "items": []}
    return {"say": "Longest ago: " + "; ".join(p["name"] + (f", {round((now - a) / 86400)} days" if a else ", nothing on file") for a, p in L[:3]) + ". Say write to, and the name, and I get the words ready.", "items": [p for _, p in L[:12]]}
@tool("what_name", "Ask for the one thing that is missing", ME, "read", {"what": {**T, "enum": ["project", "client", "deal", "finished"]}, "amount": T}, need=["what"])
def what_name(ctx, what, amount=""):
    q, t, a, s = {"project": ("What is the project called?", "project_save", {}, "title"), "client": ("Well done. What is the business called?", "client_add", {}, "name"), "deal": ("Well done. With which business?", "client_add", {}, "name"), "finished": ("What did you finish?", "task_done", {}, "task")}[what]
    return {"say": q, "ask": {"tool": t, "args": a, "slot": s, "want": "text" if what != "finished" else "name"}}


# ------------------------------------------------------------------ money, the short questions
def in_month(m): return [p for p in MO.done(MO.pays(m)) if p["currency"] == "USD" and p["is"] != "move"]
@tool("spent_most", "What you spent the most on this month", G, "read", {"month": T})
def spent_most(ctx, month=""):
    m = MO.month_of(month); P = [p for p in in_month(m) if p["cents"] < 0]; D = {}
    if not P: raise Refused(f"No spending is on file for {MO.mname(m)}. Say: I spent 12 dollars on lunch.", "not_ready")
    for p in P: D[p["text"]] = D.get(p["text"], 0) - p["cents"]
    L = sorted(D.items(), key=lambda x: -x[1]); return {"say": f"The most in {MO.mname(m)}: {L[0][0]}, {MO.usd(L[0][1])}." + (" Then " + ", ".join(f"{t} {MO.usd(c)}" for t, c in L[1:4]) + "." if L[1:] else "") + f" All together {MO.usd(sum(D.values()))}.", "items": P[:20]}
@tool("profit", "What came in minus what you spent, for one month", G, "read", {"month": T})
def profit(ctx, month=""):
    m = MO.month_of(month); P = in_month(m)
    if not P: raise Refused(f"No payment is on file for {MO.mname(m)}, so I cannot work out a profit. Say: Cedar paid me $500, or I spent $12 on lunch.", "not_ready")
    a, b = sum(p["cents"] for p in P if p["cents"] > 0), -sum(p["cents"] for p in P if p["cents"] < 0); return {"say": f"{MO.mname(m)}: {MO.usd(a)} came in, {MO.usd(b)} went out, so {MO.usd(abs(a - b))} {'is left' if a >= b else 'is missing'}. That is before tax, and only what is on file here.", "cents": a - b}
@tool("budgets_show", "Every budget you set and what is left of it", G, "read", {})
def budgets_show(ctx):
    L = store.find("budget", scope="real", limit=100)
    if not L: raise Refused("No budget is set. Say: my food budget is $200.", "not_ready")
    return {"say": " ".join(go(ctx, "budget_left", what=b["title"]).get("say", "") for b in L[:5]), "items": L}
@tool("invoices_all", "Your invoices: drafts, open and paid", G, "read", {})
def invoices_all(ctx):
    L = MO.bills(); D = [i for i in store.find("invoice", scope="real", limit=500) if i.get("status") == "draft"]; op = [i for i in L if i["got"] < i["total"]]; paid = [i for i in L if i not in op]
    if not L and not D: raise Refused("No invoice is on file. Say: make an invoice for Cedar for $500.", "not_ready")
    f = lambda X: ", ".join(missions.name(i) for i in X[:4]) + (f" and {len(X) - 4} more" if len(X) > 4 else ""); return {"say": " ".join(s for s in (f"Open: {f(op)}." if op else "", f"Drafts, not sent: {f(D)}." if D else "", f"Paid: {f(paid)}." if paid else "") if s), "items": [*op, *D, *paid][:20]}
@tool("best_client", "Who paid you the most", G, "read", {})
def best_client(ctx):
    D, since = {}, (dt.date.today() - dt.timedelta(365)).isoformat()
    for p in in_month(None):
        if p["cents"] > 0 and p["date"][:10] >= since: n = p.get("client_name") or p["text"]; D[n] = D.get(n, 0) + p["cents"]
    if not D: raise Refused("No payment from a client is on file. Say: Cedar paid me $500.", "not_ready")
    L = sorted(D.items(), key=lambda x: -x[1]); return {"say": f"{L[0][0]} paid the most in the last 12 months: {MO.usd(L[0][1])}." + (" Then " + ", ".join(f"{n} {MO.usd(c)}" for n, c in L[1:3]) + "." if L[1:] else "")}
SUBS = {"netflix": "https://www.netflix.com/cancelplan", "spotify": "https://www.spotify.com/account", "hulu": "https://secure.hulu.com/account", "disney plus": "https://www.disneyplus.com/account", "amazon prime": "https://www.amazon.com/mc", "youtube premium": "https://www.youtube.com/paid_memberships", "icloud": "https://support.apple.com/billing", "apple music": "https://support.apple.com/billing", "audible": "https://www.audible.com/account", "canva": "https://www.canva.com/settings/billing", "max": "https://auth.max.com/subscription", "paypal": "https://www.paypal.com/myaccount/autopay"}
@tool("sub_cancel", "Where you cancel a subscription yourself", G, "read", {"what": T}, need=["what"])
def sub_cancel(ctx, what): k = re.sub(r"^my | (?:subscription|membership)$", "", what.lower().strip(" .")).replace("disney+", "disney plus"); return {"say": f"I never cancel or pay for you. Tap for the page where you cancel {what.strip()} yourself. Look for the last paid day first.", "sources": [{"title": f"Cancel {k}", "url": SUBS.get(k) or f"https://www.google.com/search?q={re.sub(r'[^a-z0-9]+', '+', k)}+cancel+subscription"}]}
@tool("tax_days", "The usual days US taxes are due, and what to set aside", G, "read", {"what": T})
def tax_days(ctx, what=""):
    t = dt.date.today(); w = lambda d: d + dt.timedelta({5: 2, 6: 1}.get(d.weekday(), 0)); D = sorted(w(dt.date(y, m, 15)) for y in (t.year, t.year + 1) for m in (1, 4, 6, 9)); n = next(d for d in D if d >= t); f = lambda d: f"{d:%B} {d.day}, {d.year}"; y = next(d for d in D if d >= t and d.month == 4)
    return {"say": ("I cannot say what you owe: that depends on your whole year, and I am no tax adviser. " if what else "") + f"The yearly federal return is usually due {f(y)}. If you work for yourself, the next quarterly payment is usually due {f(n)}. Holidays can move a day, and your state has its own. Many people who work for themselves set a quarter to a third of each payment aside. Check with the IRS or a tax adviser.", "sources": [{"title": "IRS: when to pay", "url": "https://www.irs.gov/payments"}]}


# ------------------------------------------------------------------ what only the phone knows, in one sentence
Q.TAPS.update({"storage": "Open Settings, then General, then iPhone Storage.", "restart": "Hold the side button and a volume button until the slider shows, slide it, wait, then hold the side button until the apple shows.", "calls": "Open the green Phone app and tap Recents.", "texts": "Open the green Messages app."})
@tool("traffic", "The traffic around you on the map", ME, "read", {})
def traffic(ctx): return {"say": "Tap the map: red roads are slow, green ones are free. I do not see the traffic myself.", "sources": [{"title": "Traffic on the map", "url": "https://www.google.com/maps/@?api=1&map_action=map&layer=traffic"}]}
@tool("flights", "Flights to a place, to look through with a tap", ME, "read", {"to": T}, need=["to"])
def flights(ctx, to): return {"say": f"Tap for flights to {to.strip(' .')}. You choose and you book; I never book or pay. When you have one, tell me the day and I put it in your list.", "sources": [{"title": f"Flights to {to.strip(' .')}", "url": "https://www.google.com/travel/flights?q=" + re.sub(r"[^\w]+", "+", f"flights to {to}".strip())}]}
@tool("net_test", "How to see if the internet works, and how fast it is", ME, "read", {})
def net_test(ctx): return {"say": "Tap fast.com: it measures your internet in ten seconds. If the page does not open, you are offline. Then turn airplane mode on and off once, or stand closer to the router.", "sources": [{"title": "Measure my internet", "url": "https://fast.com/"}]}
@tool("market_look", "The market or the days of the big US news, with a tap", G, "read", {"what": {**T, "enum": ["price", "news"]}}, need=["what"])
def market_look(ctx, what):
    if what == "news": return {"say": "I read no news calendar here, so I do not know today's times. Tap: the Fed and the Bureau of Labor Statistics print their own days.", "sources": [{"title": "Days of the Fed (FOMC)", "url": "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"}, {"title": "Days of CPI and jobs", "url": "https://www.bls.gov/schedule/news_release/"}]}
    return {"say": "I read no live price here. Tap to see the Nasdaq futures right now; how your own accounts stand, FRIDAY knows.", "sources": [{"title": "NQ futures now", "url": "https://www.tradingview.com/symbols/CME_MINI-NQ1!/"}]}
SAYS = {"visitors": "I do not count visitors, so I will not guess. The place where a site is hosted usually shows them under Analytics or Statistics.", "post_day": "I never post by myself. Say: write a post about, and what; then say: remind me Friday at 9 to post it.", "routine": "Do the things once, one after the other. Then say: save my setup as morning, and later: run morning.",
        "undo_all": "I take back one thing at a time, so nothing is lost by accident. Say: undo that. Say it again for the one before.", "mission": "Tell me in one sentence what should be done, for example: find three quiet bakeries and write a draft to each.", "name": "Jarvis. Edith and Friday work with me: Edith looks after your business, Friday after the markets.", "age": "I am new. Every night I learn a little more, so in years I am zero.", "sleep": "No. While you sleep I keep the timers, the reminders and the jobs you gave me.", "door": "No lock is connected to me, so I cannot lock or open a door. I can remind you to do it: say remind me at 10 pm to lock the door.", "files": "Drop a file here or tap the plus, and it is kept with its name. Say show my files to see them, or open and a name."}
@tool("say_simple", "One plain sentence about JARVIS or what it cannot reach", ME, "read", {"what": T}, need=["what"])
def say_simple(ctx, what): return {"say": SAYS.get(what, "Say it once more in other words, and I try again.")}


# ------------------------------------------------------------------ how people say it
NM = r"[\w' &-]+?"; MONTH = r"(?: (?:in |during |for )?(?P<month>this month|last month|january|february|march|april|may|june|july|august|september|october|november|december))?"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (rf"(?:make|start|create|begin|new|i need)(?: me)? (?:a |an )?(?:new )?(?:empty )?list(?: called| named| for| of|:) (?:my |the )?(?P<name>{NM})|(?:make|start|create)(?: me)? (?:a |an )?(?:new )?(?P<name2>(?!to-?do|check|task|price|reading|shopping list for|packing list for|new|short|full)[\w' &-]+?) list", "list_new", {}), (rf"(?:delete|remove|throw away|drop) (?:my |the )?(?P<name>{NM}) list|(?:delete|remove) (?:my |the )?list (?:called |named )?(?P<name2>{NM})", "list_drop", {}),
    (r"(?:is there|are there|any)(?: any)?(?: (?:big|high impact|high-impact|important|red|market|us))*(?: news| fomc| cpi| nfp| jobs report| fed)(?: (?:meeting|minutes|event|release|news))?(?: (?:today|tomorrow|this week))|when is (?:the )?(?:next )?(?:fomc|cpi|nfp|jobs report|fed meeting)(?: meeting| release)?", "market_look", {"what": "news"}),
    (r"(?:what(?:'s| is)|how(?:'s| is)|where(?:'s| is)) (?:the )?(?:nq|es|nasdaq|s&p|s&p 500|stock market|market|markets)(?: (?:at|doing|trading at|looking))?(?: right now| now| today)?", "market_look", {"what": "price"}),
    (r"(?:who|how many (?:people|visitors)) (?:has |have |did )?(?:visited|visit|looked at|came to|saw|i have|i get)(?: (?:on )?(?:my|the) (?:web)?(?:site|page))?(?: today| this week| this month)?|how many visitors (?:did|do|does|have|has) .+", "say_simple", {"what": "visitors"}), (r"schedule (?:a|my|the) post(?: for .+)?", "say_simple", {"what": "post_day"}),
    (r"(?:create|make|build|set up|start)(?: me)? (?:a |my )(?:new )?(?:morning |evening )?routine(?: (?:called|named) .+)?|new routine", "say_simple", {"what": "routine"}), (r"undo (?:everything|it all|all(?: of (?:it|that))?)", "say_simple", {"what": "undo_all"}), (r"(?:start |create |make )?(?:a )?new mission|(?:start|create|make) a mission", "say_simple", {"what": "mission"}),
    (r"how much (?:more|else) (?:do i (?:need|have)|must i)(?: to)? (?:make|earn|save)(?: .+)?|how far am i(?: from it)?", "goal_show", {}), (r"what (?:did|have) you learn(?:ed)?(?: about me)?(?: today| so far)?", "recall", {"q": "me"}),
    (r"(?:end|finish|close|wrap up) (?:my|the) (?:work ?)?day|(?:my|the) day is (?:over|done)", "day_close", {}), (r"(?:save|keep) (?:that|this|it)(?: answer)?(?: as a note| in my notes| for later)?|(?:make|take) (?:that|this|it) (?:into )?a note", "answer_keep", {}), (r"(?:make|create|start|add)(?: me)? a (?:task|to-?do)", "task_ask", {}), (r"(?:(?:make|create|set|add)(?: me)? a |a )?(?:new )?reminder", "remind_ask", {}), (r"what (?:can|could) wait(?: until tomorrow)?|what is not urgent", "can_wait", {}),
    (r"(?:which|what) missions? (?:is|are) (?:running|open|going|active)", "mission_list", {}), (r"(?:show me |tell me )?what (?:did you do|you did|have you done)(?: for me)?(?: today| so far)?", "activity", {}), (r"what(?:'s| is) connected|(?:show )?(?:my )?connected accounts", "connection_list", {}), (r"(?:run|do) a (?:self )?check(?: on yourself)?|(?:fix|check) yourself|is everything ok(?:ay)?", "self_state", {}),
    (r"who (?:haven't i|have i not|did i not) (?:talked|spoken|written) to(?: in a while| lately| for a while)?|who should i (?:follow up with|check in with|call back|write to|catch up with)(?: today)?|who (?:did i forget|have i forgotten)", "quiet_people", {}),
    (r"(?:(?:make|create|start|add)(?: me)? a )?new project|(?:make|create|start)(?: me)? a project", "what_name", {"what": "project"}), (r"i (?:just )?(?:signed|got|landed|won) (?:a|another|my first) (?:new )?(?:client|customer)", "what_name", {"what": "client"}), (r"i (?:just )?(?:closed|won|made) (?:a|another) (?:deal|sale)(?: (?:for|worth) .+)?", "what_name", {"what": "deal"}), (r"i(?:'m| am)? (?:just )?(?:finished|done)", "what_name", {"what": "finished"}),
    (r"(?:turn|switch) on (?:focus|focus mode|work mode)|(?:start )?focus mode(?: on)?", "focus_start", {}), (r"i have (?:a |an )?(?:call|meeting|appointment) in (?P<length>\d+ (?:minutes?|mins?)|an hour|half an hour)", "timer_set", {"title": "Your call"}),
    (r"(?:show|list|read|what are|open)(?: me)? (?:all )?(?:of )?(?:my |the )lists|my lists|all my lists", "list_read", {}), (r"(?:take|cross|strike|remove|delete) (?P<item>(?!it|that|this|everything|all)[\w' -]+?) (?:off|from) (?:the|my) list", "list_off", {}),
    (r"(?:cancel|delete|remove|clear|stop|turn off) (?P<what>all) (?:of )?(?:my |the )?reminders?|(?:cancel|delete|remove|stop|turn off) (?:the |my )?(?:daily |hourly |weekly )?reminders? (?:to|for|about) (?P<what2>.+)|(?:stop|quit) reminding me(?: (?:to|about) (?P<what3>.+))?|(?:don't|do not) remind me (?:anymore )?(?:to|about) (?P<what4>.+?)(?: anymore)?", "remind_off", {}),
    (r"(?:am i|are we|will i be) (?:free|busy|available)(?: on| at| for)? (?P<when>.*\d.*|.*\bnoon\b.*)|do i have (?:time|anything|something) (?P<when2>(?:today|tomorrow|on \w+day|\w+day)? ?at (?:\d.*|noon))", "free_at", {}), (r"what(?:'s| is) waiting(?: for me| on me)?", "attention", {}),
    (r"dear diary,?:? (?P<text>.+)|(?:write|put|add)(?: this)? (?:in|into|to) (?:my )?(?:diary|journal):? (?P<text2>.+)|(?:diary|journal)(?: entry)?: ?(?P<text3>.+)", "diary_write", {}), (r"(?:show|read|open)(?: me)? (?:my )?(?:diary|journal)|(?:start|keep) (?:a |my )?(?:diary|journal)|how (?:was|have) i (?:feeling|been feeling|been)(?: (?P<when>yesterday|last week|this week))?|what did i write (?:in my diary )?(?P<when2>yesterday|last week)", "diary_read", {}),
    (r"(?:delete|remove|throw away|forget|drop) (?:my |the )?(?:last|newest|latest) note", "note_last_drop", {}), (r"(?:what did i (?:ask|say|tell)(?: you)?|what did we (?:do|talk about)) (?P<day>yesterday|today)", "talked_about", {}),
    (rf"what(?:'s| is| was) my (?:biggest|largest|highest) (?:expense|cost|spending)s?{MONTH}|what (?:do|did) i spend (?:the )?most on{MONTH.replace('<month>', '<month2>')}|where does (?:all )?my money go", "spent_most", {}), (rf"(?:what(?:'s| is| was)|show(?: me)?) my profit{MONTH}|how much profit (?:did|do|have) i (?:make|made){MONTH.replace('<month>', '<month2>')}|did i make (?:a )?profit{MONTH.replace('<month>', '<month3>')}", "profit", {}),
    (r"(?:what(?:'s| is| are)|show(?: me)?|list) my budgets?", "budgets_show", {}), (r"(?:show|list|open)(?: me)? (?:all )?(?:of )?(?:my |the )?invoices|my invoices", "invoices_all", {}), (r"(?:who|which client) (?:pays?|paid) (?:me )?(?:the )?most|who (?:is|are) my (?:best|biggest|top) (?:clients?|customers?)|(?:what|which) (?:client|customer) (?:is|was) (?:the |my )?(?:best|biggest)", "best_client", {}), (r"(?:which|what) (?:client|customer|company) owes me(?: the)? (?:most|money)|who owes me the most", "who_owes", {}),
    (rf"(?:how do i |i want to |can you |help me )?(?:cancel|unsubscribe from|get rid of|end) (?P<what>(?:my )?(?:{'|'.join(map(re.escape, SUBS))}|disney\+|gym)(?: subscription| membership)?|(?:my )?[\w' ]+ (?:subscription|membership))", "sub_cancel", {}), (r"how much (?:in )?tax(?:es)? (?:do|will|should) i (?:owe|pay)|how much should i (?:save|set aside|put aside) for tax(?:es)?", "tax_days", {"what": "sum"}), (r"when (?:are|is) (?:my |the )?tax(?:es| day| return)?(?: due)?|when do i (?:have to |need to )?(?:pay|file)(?: my)? taxes", "tax_days", {}),
    (r"(?:how much|what) (?:storage|space|memory) (?:do i have|is left)(?: left)?(?: on (?:my |the |this )?phone)?|(?:is )?my (?:phone|storage) (?:is )?full", "phone_taps", {"what": "storage"}), (r"(?:restart|reboot|reset) (?:my |the |this )?(?:i?phone)", "phone_taps", {"what": "restart"}), (r"who (?:called|rang|phoned)(?: me)?(?: today)?|(?:any |did i (?:get|have) (?:any )?)?missed calls?|did (?:any|some)(?:one|body) call(?: me)?", "phone_taps", {"what": "calls"}), (r"(?:read|show|check)(?: me)? my (?:texts?|text messages|sms|imessages?)|(?:do i have )?(?:any )?new texts", "phone_taps", {"what": "texts"}),
    (r"(?:is there|how(?:'s| is)|how bad is|what(?:'s| is))(?: the| any| much)? traffic(?: like)?(?: today| now| right now)?", "traffic", {}), (r"(?:find|show|search|look for|get)(?: me)? (?:a |some |cheap |the cheapest )*flights? to (?P<to>.+)|how much is a flight to (?P<to2>.+)", "flights", {}), (r"(?:is|does) (?:my |the )?(?:internet|wi-?fi|connection) (?:working|down|slow|work|ok|up)|(?:test|check|measure) (?:my |the )?(?:internet|wi-?fi|connection)(?: speed)?|how fast is my (?:internet|wi-?fi)|am i online", "net_test", {}),
    (r"what(?:'s| is) your name|what are you called", "say_simple", {"what": "name"}), (r"how old are you", "say_simple", {"what": "age"}), (r"do you (?:ever )?(?:sleep|rest|get tired)|are you (?:tired|asleep|awake)", "say_simple", {"what": "sleep"}), (r"(?:lock|unlock|open|close) (?:the |my )?(?:front |back |garage |car )?doors?", "say_simple", {"what": "door"}), (r"(?:what|which) files did i (?:add|drop|give you|upload)", "say_simple", {"what": "files"}), (r"(?:make|build|give|show)(?: me)? (?:a |my |our |the )?(?:price ?(?:list|book)|prices)|what (?:should|do|can|could) (?:i|we) charge(?: (?:for|a) .+)?|what are (?:my|our) prices|how much (?:should|do|can|could) (?:i|we) charge(?: (?:for|a) .+)?|how much is (?:a|one) (?:web ?site|site) from us", "our_prices", {}),
)]
LAST = {"list_new"}
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_lists"]
ADD = re.compile(r"^(?:please )?(?:add|put) (?P<items>.+) (?:to|on|onto|in) (?:my |the )?(?P<list>[\w' &-]+?)(?: list)?$", re.I)
def early_lists(text):
    if (m := ADD.match(text)) and (r := named(m["list"])): return "list_put", {"items": m["items"], "list": bare(r["title"])}                                  # "add a scarf to gifts": only when a list of that name is there
    hit = E.everyday(text, [x for x in _new if x[1] not in LAST]); return None if hit and (hit[0] == "remind_off" and not again() or hit[1].get("what") == "storage" and not Q.phone() and "phone" not in text.lower()) else hit
tools.EARLY.insert(0, early_lists)
E.SAY += [x for x in _new if not any(x[0].pattern == y[0].pattern for y in E.SAY)]
