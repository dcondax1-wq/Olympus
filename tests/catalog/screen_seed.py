"""Records for the views of the JARVIS screen (test_views.cjs): one small invented case per view, on top of kit.world(). Each function returns what the test needs to know."""
import datetime as dt, json, os, pathlib, time
from core import connections as C, missions, store, tools
from tests.catalog import kit
P = store.put; day = lambda n=0: str(dt.date.today() + dt.timedelta(n)); at = lambda **k: (dt.datetime.now().astimezone() + dt.timedelta(**k)).isoformat(timespec="minutes")


def boxes():
    C.pulse("gmail:agency", account="hello@agency.example"); C.pulse("gmail:personal", account="me@home.example")
    for n, t in (("agency", "The Agency\n555-0100"), ("personal", "Me")): P("rule", {"title": f"Signature {n}", "about": "signature", "name": n, "text": t}, key=f"signature {n}")
def mail():
    """a draft with two claims, each with the page it was read on; two versions"""
    boxes(); L = P("lead", {"name": "Lowgear Cycle Repair", "status": "contacted", "email": "shop@lowgear.example"}, key="lowgear lead", client="lowgear")
    a = P("observation", {"title": "No online booking", "fact": "The page has no way to book a repair online.", "url": "https://lowgear.example/services", "checked": day(-1)}, key="lowgear booking", client="lowgear"); b = P("observation", {"title": "Hours", "fact": "The hours page still shows last winter's times.", "url": "https://lowgear.example/hours", "checked": day(-1)}, key="lowgear hours", client="lowgear")
    d = P("draft", {"title": "First email to Lowgear", "type": "mail", "status": "draft", "to": "shop@lowgear.example", "subject": "Booking repairs online", "body": "Hi there,\n\nI looked at your page. People cannot book a repair online yet.\nWould a short example help?", "attachments": [{"name": "Lowgear example.png"}], "box": "agency", "lead": L["id"], "evidence": [a["id"], b["id"]]}, key="lowgear mail", client="lowgear", by="jarvis")
    store.link(d["id"], L["id"], "for"); time.sleep(0.02)
    d = P("draft", {"body": "Hi there,\n\nI looked at your page. People cannot book a repair online yet, and the hours page still shows last winter's times.\nMay I send you a short example?", "attachments": [{"name": "Lowgear example v2.png"}]}, id=d["id"], by="jarvis"); return {"draft": d["id"], "a": a["id"], "b": b["id"], "lead": L["id"]}
def approve_mail(id):
    P("approval", {"title": "Send the email", "status": "yes", "tool": "mail_send", "args": {"draft": id}, "answered": time.time()}); time.sleep(0.02); return True
def thread():
    boxes(); t = kit.mail("Photos for the page", ("Maya Cole <maya@garden.example>", "Hi, can you send me the list of photos you need?", 50), ("me", "Sure: the shop from outside, the team, and three finished jobs.", 48))
    k = P("task", {"title": "Ask Maya again about the photos", "status": "open", "due": at(days=2), "until_reply": t["id"], "why": "She has not answered yet"}, key="ask maya photos", client="garden"); return {"thread": t["id"], "task": k["id"]}
def reply():
    """Maya answers: the waiting reminder closes by itself, through the real import"""
    kit.mail("Photos for the page", ("Maya Cole <maya@garden.example>", "Hi, can you send me the list of photos you need?", 50), ("me", "Sure: the shop from outside, the team, and three finished jobs.", 48), ("Maya Cole <maya@garden.example>", "Here they are, seven photos.", 0.01)); return True
def posts():
    X = [("Before and after: the oak table", "instagram", day(1) + "T17:00", "draft"), ("Three questions before you order a kitchen", "facebook", day(3) + "T10:00", "draft"), ("The workshop in one minute", "tiktok", day(3) + "T19:30", "draft"), ("How we oil a counter", "instagram", "", "draft")]
    return [P("draft", {"title": t, "text": t + ". Invented words for a post.", "type": "post", "platform": p, "handle": "@cedar.example", "when": w, "status": s}, key=t, client="cedar")["id"] for t, p, w, s in X]
def money():
    m = day()[:7]; X = [("2x website, first half", "Garden & Stone", 90000, 2640, "settled", "02", "inv-1"), ("Website care", "Lund Dental", 7900, 259, "settled", "05", "inv-2"), ("Hosting", "Hosting", -1400, 0, "settled", "07", "h-1"), ("Website, first half", "Cedar Kitchens", 60000, 0, "pending", "28", "inv-3")]
    for t, w, c, f, s, d, ref in X: P("payment", {"title": t, "who": w, "cents": c, "fee": f, "currency": "USD", "status": s, "date": f"{m}-{d}", "file": "payments.csv", "ref": ref}, key=f"csv {ref}", source="payments.csv")
    return True
def twice():
    """the same receipt read a second time from another file: the same key, so it stays one payment"""
    P("payment", {"title": "Website care", "who": "Lund Dental", "cents": 7900, "fee": 259, "currency": "USD", "status": "settled", "date": day()[:7] + "-05", "file": "payments again.csv", "ref": "inv-2"}, key="csv inv-2", source="payments.csv"); return True
def runs():
    s = P("schedule", {"title": "Morning brief", "steps": [], "when": {"every": "day", "at": "07:00"}, "agent": "jarvis", "on": True, "last": time.time()}, key="morning brief"); b = P("schedule", {"title": "Check the leads", "steps": [], "when": {"every": "day", "at": "09:00"}, "agent": "edith", "on": True, "last": time.time()}, key="check leads"); n = time.time(); ago = lambda h: int(n - h * 3600)
    def one(s, t, st, ans, made=None, **k):
        r = P("mission", {"title": s["title"], "status": st, "steps": [], "answer": ans, "agent": s["agent"], "goal": "", **k}, key=f"{s['id']}:{t}", source="schedule")
        with store.db() as c: c.execute("UPDATE records SET made=? WHERE id=?", (made or t + 20, r["id"]))
        return r
    one(s, ago(26), "done", "Two meetings, one promise due."); one(b, ago(22), "partly", "Eleven of twelve leads were checked."); late = one(b, ago(9), "done", "Twelve leads, two new.", made=n - 3600, late=3); return {"late": late["id"], "s": s["id"]}
def costs():
    S = lambda i, say, tool, **out: {**missions.step(i, tool, {}, say=say), "state": "done", "tries": 1, "out": {"say": "Done.", **out}}
    P("mission", {"title": "Rewrite the service page", "status": "done", "agent": "edith", "goal": "", "answer": "", "steps": [S("a", "Ask GPT for a review", "gpt_ask", model="gpt-5.5", usage={"input_tokens": 4200, "output_tokens": 900}, cost=0.0321, route="api"), S("b", "Second look", "gpt_ask", model="a new model", usage={"input_tokens": 1800, "output_tokens": 300}, route="api")]}, key="cost 1")
    P("mission", {"title": "Compare three rivals", "status": "done", "agent": "edith", "goal": "", "answer": "", "steps": [S("a", "Claude reads the pages", "ask_anything", model="Claude", usage={"input_tokens": 9000, "output_tokens": 1200}, route="claude")]}, key="cost 2"); return True
def new_picture():
    """a page he approved gets another picture, and nothing else waits for his word"""
    for d in store.find("decision", status="proposed", limit=50): store.put("decision", {"status": "declined"}, id=d["id"], by="owner")
    from agency.os import studio as st
    for s in store.find("site", limit=50):
        x = next((x for x in st.page_of(s)["sections"] if isinstance(x.get("image"), str) and x["image"]), None)
        if x: st.approve(s["id"], st.page_of(s)["rev"]); st.edit(s["id"], x["id"] + ".image", "new.webp"); return {"site": s["id"], "section": x["id"]}
MAC = None
def mac():
    """this core stands on the pretend Mac: three windows, two displays"""
    global MAC
    from core.mac import hands
    from tests import pretend_mac
    MAC = hands.H = pretend_mac.Pretend(); return places()
def places(): return [[w["title"], w["x"], w["y"], w["w"], w["h"], w["min"]] for w in MAC.L]
def older(days):
    """everything so far happened some days ago"""
    with store.db() as c:
        for q in ("UPDATE records SET made=made-?, at=at-?", "UPDATE revisions SET at=at-?"): c.execute(q, (days * 86400,) * q.count("?"))
    return True
def trades(stale=False):
    """one invented paper day: a signal, two fills, the way out; two bots on NQ, one on ES"""
    from friday import journal as J, venues
    n = time.time(); v = venues.get("futures"); base = n - 3 * 3600; e = lambda ty, t, **k: J.event(ty, base + t, k.pop("source", "paper.log"), "paper", acct=k.pop("acct", "PAPER-1"), bot=k.pop("bot", "Paper bot A"), instrument=k.pop("instrument", "MNQ"), **k)
    E = [e("quote", 0, by="feed", source="NinjaTrader", bot="", acct="", last=21000.25), e("decision", 60, side="buy", qty=2, entry=21001, stop=20990, target=21040, why="Swept the low, came back", decision="d1"), e("order", 61, side="buy", qty=2, kind="limit", decision="d1", order="o1", by="bot"),
         e("fill", 65, side="buy", qty=1, price=21001, fee=0.6, fill="f1", order="o1", decision="d1", by="broker"), e("fill", 70, side="buy", qty=1, price=21001.5, fee=0.6, fill="f2", order="o1", decision="d1", by="broker"), e("fill", 900, side="sell", qty=2, price=21040, fee=1.2, fill="f3", order="o2", decision="d1", by="broker"),
         e("beat", 1000, bot="Paper bot B", acct="PAPER-2"), e("beat", 1000, bot="Paper bot C", acct="PAPER-3", instrument="MES"), e("quote", 3 * 3600 - 30, by="feed", source="NinjaTrader", bot="", acct="", instrument="MES", last=5900.5), e("quote", (3 * 3600 - (3000 if stale else 20)), by="feed", source="NinjaTrader", bot="", acct="", last=21012)]
    if stale: E.append(e("down", 3 * 3600 - 2900, by="feed", source="NinjaTrader", bot="", acct="", why="The connection was cut"))
    J.add(E, "real"); return {"n": len(E)}
def deadlines():
    a = P("task", {"title": "Garden site goes live", "status": "open", "due": day(4) + "T17:00", "why": "From the call", "room": "agency"}, key="garden live task", client="garden", source="call:1"); b = P("decision", {"title": "Garden site goes live", "status": "open", "due": day(6), "why": "Written in proposal v2"}, key="garden live decision", client="garden", source="file:Proposal v2.md"); return [a["id"], b["id"]]
def tidy():
    """a messy folder he approved: two photos with the same name, one already in the place it should go to"""
    from core import clean_mac as K
    d = store.home() / "Downloads"; d.mkdir(exist_ok=True); (d / "Invoice 1.pdf").write_bytes(b"%PDF-1.4 a"); (d / "Screenshot 1.png").write_bytes(b"\x89PNG a"); (d / "notes.txt").write_text("x", encoding="utf-8")
    old = time.time() - 40 * 86400; [os.utime(f, (old, old)) for f in d.iterdir()]; store.meta("clean_folders", [str(d)]); return str(d)
def secret():
    """another client's private project that must never show in a search inside the garden project"""
    P("project", {"title": "Lund private rebrand", "status": "active"}, key="lund private", client="lund"); return P("note", {"title": "Booking button for Lund", "text": "Private: the booking button of Lund Dental turns blue."}, key="lund booking", client="lund")["id"]
def night():
    """what a night left behind: a question that waits, a job that broke, one that was cut off in the middle, one that is done and made something"""
    d = mail(); S = lambda i, t, st, why="", out=None: {**missions.step(i, "task_list", {}, say=t), "status": st, "why": why, "out": out, "tries": 1, "started": time.time() - 9000, "ended": time.time() - 8900 if st in ("done", "failed") else None}
    M = lambda t, st, *L: P("mission", {"title": t, "goal": t, "agent": "edith", "status": st, "steps": list(L), "ended": time.time() - 8800 if st in ("done", "partly", "failed") else None}, key=t, source="said")["id"]
    n = P("note", {"title": "Six bakeries without booking", "text": "Six invented bakeries, each with its page."}, key="bakeries"); tools.call("t_ask", {"to": "Lowgear", "text": "The preview is ready."}, "edith")
    [P("lead", {"stage": "talking", "type": "prospect", "reason": "", "next": "Answer them"}, id=x["id"]) for x in store.find("lead", limit=50) if not x.get("stage")]
    return {"done": M("Find bakeries", "done", S("a", "Look for bakeries", "done", out={"say": "Six found.", "note": {"id": n["id"], "kind": "note", "title": n["title"]}})), "bad": M("Check the client pages", "partly", S("a", "Open the first page", "done", out={"say": "It loads."}), S("b", "Open the second page", "failed", "The server of that page did not answer.")), "cut": M("Write three drafts", "paused", S("a", "Read the leads", "done", out={"say": "Three read."}), S("b", "Write the drafts", "todo", "The computer stopped in the middle; going on from here."))}
def signals(later=21010.0):
    """a recorded day with two signals: one taken with a fresh price, one left out because the price was too old. `later` = a price that came after both"""
    from friday import journal as J, venues
    d = venues.get("futures"); base = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=(dt.datetime.now(dt.timezone.utc).weekday() - 1) % 7 or 7)).replace(hour=15, minute=0, second=0, microsecond=0).timestamp(); e = lambda ty, t, **k: J.event(ty, base + t, k.pop("source", "paper.log"), "paper", acct=k.pop("acct", "PAPER-1"), bot=k.pop("bot", "Paper bot A"), instrument="MNQ", **k)
    q = lambda t, p, **k: e("quote", t, by="feed", source="NinjaTrader", bot="", acct="", last=p, uid=f"q{t}", **k)
    r = J.add([q(0, 21000.25), e("risk", 59, check="price_age", ok=True, why="60 seconds, allowed are 15 minutes", decision="s1"), e("risk", 60, check="size", ok=True, why="2 micros, allowed are 4", decision="s1"), e("decision", 60, side="buy", qty=2, entry=21001, stop=20990, target=21040, why="Swept the low, came back", decision="s1"), e("order", 61, side="buy", qty=2, kind="limit", decision="s1", order="o1", by="bot"), e("fill", 65, side="buy", qty=2, price=21001, fee=1.2, fill="f1", order="o1", decision="s1", by="broker"),
         e("fill", 900, side="sell", qty=2, price=21040, fee=1.2, fill="f3", order="o2", decision="s1", by="broker"), q(1000, 21038.5), e("risk", 3400, check="price_age", ok=False, why="40 minutes, allowed are 15", decision="s2"), e("skip", 3400, side="buy", qty=2, entry=21030, stop=21020, why="the price was 40 minutes old", decision="s2"), q(3900, later), q(3300, 21055.0, seen=base + 3950)], "real"); return {**r, "day": J.load("real")[-1]["session"]}
def leads(open_, won, lost):
    """so many leads still open, won and lost; the ones from before are gone"""
    [store.drop(x["id"]) for x in store.find("lead", limit=1000)]
    for s, n in (("new", open_), ("won", won), ("lost", lost)): [P("lead", {"name": f"Shop {s} {i}", "stage": s, "type": "prospect", "reason": "", "score": 1}, key=f"lab {s} {i}") for i in range(n)]
    return True
def shop(quote="Call 970-555-0142"):
    """one prospect whose page has a number nobody can tap; `quote` = what stands on their page when somebody looks again"""
    from agency.os import leads as L
    from tests.catalog import test_pitch as T
    [store.drop(x["id"]) for k in ("lead", "pitch", "site", "evidence", "draft") for x in store.find(k, limit=100)]; x = T.shop(); L.look = T.page(("dead_tap", quote)) if quote else T.page(up=None, why="no answer"); return x["id"]
def seen_now(*found):
    from agency.os import leads as L
    from tests.catalog import test_pitch as T
    L.look = T.page(*found); return True
def big():
    """one client with a paid half, a refund, a cancelled and an unsent invoice; two versions of a strategy; two agents on one brief; a yes and a choice that wait"""
    from tests.catalog import test_trade as TR; from friday import journal as J; from core import context, tools_docs as D, tools_review as RV
    P("company", {"name": "Garden & Stone", "slug": "garden", "status": "client", "title": "Garden & Stone"}, key="garden", client="garden"); ago = lambda n: day(-n); W = dict(client_name="Garden & Stone", currency="USD", due="", lines=[])
    P("inquiry", {"name": "Maya Cole", "message": "We need a website"}, client="garden", source="site"); P("draft", {"title": "Proposal for Garden & Stone", "step": "proposal", "text": "5 pages", "status": "ready"}, client="garden"); P("decision", {"title": "Maya agreed to the offer", "why": "She said yes on the call"}, client="garden")
    i = P("invoice", {"title": "Garden & Stone: website", "total": 1800.0, "status": "sent", "sent": ago(20), **W}, client="garden"); P("invoice", {"title": "Garden & Stone: extra page", "total": 400.0, "status": "void", "sent": ago(9), **W}, client="garden"); P("invoice", {"title": "Garden & Stone: 3D page", "total": 2500.0, "status": "draft", **W}, client="garden")
    C._money("bank-file", [("payment", {"account": "Checking", "ref": f"big{n}", "date": ago(d), "cents": c, "currency": "USD", "text": t, "status": "settled", "fee": 0}) for n, (t, c, d) in enumerate((("Garden & Stone deposit", 90000, 10), ("Refund Garden & Stone deposit", -20000, 3), ("Photo licence", -4500, 5)))], "real")
    store.link(next(p for p in store.find("payment", limit=50) if p["ref"].endswith("big0"))["id"], i["id"], "pays"); P("split", {"title": "Photo licence", "payee": "photo licence", "client_name": "Garden & Stone", "share": 1}, client="garden")
    S = lambda v: dict(env="sim", acct=v, version=v); J.add([e for i in range(40) for e in TR.trade(f"b{i}", 12, at=TR.T0 + i * 600, dec={"regime": "trend"}, **S("baseline"))] + [e for i in range(196) for e in TR.trade(f"c{i}", 3, at=TR.T0 + i * 120, dec={"regime": "trend" if i % 2 else "range"}, **S("candidate"))])
    for n, w, t in (("goal", "jarvis", "More calls"), ("price", "edith", "$1,800, half at the start"), ("time", "friday", "Four weeks")): d = D.save({"agent": "jarvis"}, "Website brief", "brief", [{"id": "goal", "head": "Goal", "text": "More calls", "who": "jarvis", "when": time.time()}, {"id": "price", "head": "Price", "text": "$1,800, half at the start", "who": "edith", "when": time.time()}, {"id": "time", "head": "Timeline", "text": "Four weeks", "who": "friday", "when": time.time()}], client="garden")
    if "post_fake" not in tools.TOOLS: tools.tool("post_fake", "Send the proposal", "Agency", "ask", {k: {"type": "string"} for k in ("to", "account", "path", "text")})(lambda ctx, **k: {"say": f"Gone to {k['to']}."})
    from core import tools_big; tools_big.BOUND.add("post_fake"); store.meta("project_now", next(p["id"] for p in store.find("project", limit=5) if p["client"] == "garden")); f = next(pathlib.Path(x) for x in store.meta("folders")) / "Garden site/Proposal v2.md"
    tools.call("post_fake", {"to": "maya@garden.example", "account": "agency@me.example", "path": str(f), "text": "Hi Maya, here is the proposal we talked about."}, "edith"); return True
def site():
    from agency.os import studio; studio.facts_put("garden", {"areas": ["Portland"], "phone": "503-555-0142"}, "real"); s = studio.create("garden"); tools.call("form_build", {"site": "Garden & Stone"}, "edith"); return s["id"]
