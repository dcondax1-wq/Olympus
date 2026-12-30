"""What JARVIS keeps an eye on and how he is told (J441-J460, J329). python3 -m unittest tests.catalog.test_watch"""
import datetime as dt, json, time
from unittest import mock
from core import connections, context, missions, store, tools, tools_watch as W
from core.tools import Refused
from tests.catalog.kit import NOW, Case, cal, get, mail, run, say

DAY = 86400
class Watch(Case):
    def told(self, lvl="tell"): return [l["what"] for l in store.logs(limit=1000) if l["level"] == lvl]
    def point(self, *R): context.keep(things=[{"id": r["id"], "kind": r["kind"], "title": ""} for r in R])
    def write(self, who, text, title="Your website", n=0, client=""):
        return store.put("thread", {"title": title, "who": [who], "msgs": [{"mid": f"{who}{n}", "mine": False, "bulk": False, "from": who, "name": who.split("@")[0].title(), "at": time.time() + 1 + n, "text": text}], "last": {"at": time.time() + 1 + n, "mine": False}}, key=f"{who}:{title}:{n}", client=client)

    def test_J441_normal(self):
        say("open project garden"); r = self.ok(say("Tell me if Maya approves the preview."), "Maya Cole", "Garden site"); w = store.get(r["lookout"]["id"]); self.assertEqual(([self.w["project"]["id"]], self.w["maya"]["id"]), (w["for"], w["who"])); W.looks(); self.assertEqual([], self.told())
        self.write("maya@garden.example", "The preview looks great, go ahead!", client="garden"); W.looks(); W.looks(time.time() + 60); self.assertEqual(1, len(self.told())); self.assertIn("The preview looks great", self.told()[0])
    def test_J441_edge(self):
        say("open project garden"); say("Tell me if Maya approves the preview."); self.write("maya@lund.example", "I approve the preview.", client="lund"); self.write("maya@garden.example", "I will approve the preview once you change the button.", n=1, client="garden"); self.write("maya@garden.example", "Thanks!\nOn Monday, you wrote:\n> The preview is approved", n=2, client="garden"); W.looks(); self.assertEqual([], self.told(), "another Maya, a yes with an if, and a quoted yes")
        store.meta("project_now", None); r = say("Tell me if Maya approves the logo."); self.assertEqual("which", r["kind"])

    def test_J442_normal(self):
        store.meta("limits", {"ai": 10}); r = self.ok(say("Notify me if usage approaches the budget."), "at 80%", "0 of 10"); W.looks(); self.assertEqual([], self.told()); store.meta(f"spent:{dt.date.today()}", {"calls": 1, "ai": 8, "usd": 0}); W.looks(time.time() + 400); self.assertIn("80%", self.told()[0]); self.assertIn("8 of 10 used", self.told()[0]); W.looks(time.time() + 900); self.assertEqual(1, len(self.told()))
        store.meta(f"spent:{dt.date.today()}", {"calls": 1, "ai": 10, "usd": 0}); W.looks(time.time() + 1500); self.assertIn("100%", self.told()[1])
    def test_J442_edge(self):
        say("my software budget is $50"); r = self.ok(say("Notify me if usage approaches the budget."), "reports late")
        with mock.patch.object(W, "usage", lambda: [{"id": "b:2026-12", "name": "the software budget", "used": 3000, "waits": 1200, "of": 5000, "till": "2026-12-28", "ref": None, "show": lambda v: f"${v / 100:.2f}"}]): W.look(store.get(r["lookout"]["id"]))
        self.assertIn("$12.00 still pending", self.told()[0]); self.assertIn("84%", self.told()[0])

    def site(self): store.put("project", {"live": "https://garden.example/booking"}, id=self.w["project"]["id"])
    def net(self, *A):
        L = list(A); p = mock.patch.object(W, "reach", lambda u: (_ for _ in ()).throw(a) if isinstance(a := L.pop(0) if len(L) > 1 else L[0], Exception) else a); p.start(); self.addCleanup(p.stop); q = mock.patch.object(W.web, "public", lambda u: u); q.start(); self.addCleanup(q.stop)
    def test_J443_normal(self):
        self.site(); self.net((True, "answered with 200"), (False, "answered with 500")); r = self.ok(say("Alert me if the booking page fails."), "garden.example every ten minutes", "answered with 200"); self.assertTrue(store.get(r["check"])["ok"]); t = time.time(); W.looks(t + 700); self.assertEqual([], self.told()); W.looks(t + 800); self.assertEqual(1, len(self.told())); self.assertIn("Booking page fails: 2 checks", self.told()[0]); W.looks(t + 900); self.assertEqual((1, 2), (len(self.told()), get("alert")[0]["count"])); self.assertEqual(4, len(get("check")))
    def test_J443_edge(self): self.site(); self.net((True, "answered with 200"), Refused("garden.example did not answer (TimeoutError).", "no_connection"), (True, "answered with 200")); say("Alert me if the booking page fails."); t = time.time(); [W.looks(t + s) for s in (700, 800, 1500)]; self.assertEqual(([], []), (self.told(), get("alert"))); self.assertEqual([True, False, True], [c["ok"] for c in sorted(get("check"), key=lambda c: c["made"])][:3])

    def form(self): from agency.os import calls; f = calls.company_for("Fern Co", "real", phone="555-555-0100", slug="fern"); return self.ok(run("site_new", client="fern"))
    def test_J444_normal(self):
        self.form(); r = self.ok(say("Check our test form daily."), "one request arrived once", "Every day"); self.assertTrue(r["check"]["ok"]); self.assertEqual(([], []), (store.find("inquiry"), [t for t in store.find("task", limit=100) if "Olympus" in t["title"]])); W.looks(time.time() + DAY + 5); self.assertEqual(2, len(get("check")))
        from agency.os import studio
        with mock.patch.object(studio, "inquiry", side_effect=Refused("The form could not be read.", "failed")): W.looks(time.time() + 2 * DAY + 9)
        self.assertIn("The form could not be read", self.told()[0])
    def test_J444_edge(self):
        self.form(); s = store.find("site", limit=1)[0]; store.put("site", {"live": "https://fern.example"}, id=s["id"]); real = store.put("inquiry", {"name": "Real Person", "email": "p@buyer.example", "phone": "", "message": "Hello", "site": s["id"], "test": False}, key="realform1", client="fern"); r = self.ok(say("Check our test form daily."), "never fill in that one"); self.assertEqual([real["id"]], [i["id"] for i in store.find("inquiry", limit=50)]); self.assertEqual(real["rev"], store.get(real["id"])["rev"])

    def logo(self): t = store.put("task", {"title": "Print the flyer", "status": "open", "due": "", "why": "", "room": "", "needs": "brand logo"}, client="garden"); return t
    def drop(self, name, days=0):
        import os, pathlib
        p = pathlib.Path(self.w["project"]["folder"]) / name; p.write_text("x"); os.utime(p, (time.time() - days * DAY,) * 2)
    def test_J445_normal(self): t = self.logo(); r = self.ok(say("Watch for the missing brand file."), "Print the flyer"); W.looks(); self.assertEqual([], self.told()); self.drop("brand-logo.svg"); W.looks(time.time() + 90); self.assertIn("brand-logo.svg is here", self.told()[0]); f = get("file")[0]; self.assertIn(f["id"], [x["id"] for x in store.linked(t["id"])]); self.assertEqual("", store.get(t["id"])["needs"]); self.assertFalse(store.get(r["lookout"]["id"])["on"])
    def test_J445_edge(self): self.drop("logo v3.svg"); t = self.logo(); say("Watch for the missing brand file."); self.drop("logo v2.svg", days=30); W.looks(time.time() + 90); self.assertIn("older version than logo v3.svg", self.told()[0]); self.assertEqual("brand logo", store.get(t["id"])["needs"]); self.assertTrue(get("lookout")[0]["on"])

    def move(self, **d): e = self.w["meeting"]; return store.put("event", d, id=e["id"])
    def test_J446_normal(self): r = self.ok(say("Tell me if the call moves."), "Garden & Stone: website call"); self.assertEqual(self.w["meeting"]["id"], r["event"]); W.looks(); self.move(start=NOW(days=1, hours=3), end=NOW(days=1, hours=4)); W.looks(time.time() + 30); W.looks(time.time() + 60); self.assertEqual(1, len(self.told())); t = self.told()[0]; self.assertIn("moved: from", t); self.assertIn("calendar Work", t)
    def test_J446_edge(self): say("Tell me if the call moves."); self.move(color="green", note="bring the plan"); W.looks(time.time() + 30); self.assertEqual([], self.told()); self.move(status="cancelled"); W.looks(time.time() + 60); self.assertIn("was cancelled", self.told()[0])

    def test_J447_normal(self): p = self.w["project"]; store.put("project", {"due": (dt.date.today() + dt.timedelta(2)).isoformat()}, id=p["id"]); store.put("task", {"minutes": 1500}, id=self.w["task"]["id"]); r = self.ok(say("Flag projects at risk."), "Garden site", "25 hours of work"); self.assertEqual([p["id"]], [x["id"] for x in r["items"]]); W.looks(time.time() + 4000); self.assertEqual([], self.told(), "he has just seen it"); q = store.put("project", {"title": "Shop", "status": "active", "due": (dt.date.today() + dt.timedelta(1)).isoformat()}, client="shop"); store.put("task", {"title": "Build it", "status": "open", "minutes": 900, "due": ""}, client="shop"); W.looks(time.time() + 9000); self.assertIn("Shop is at risk", self.told()[0])
    def test_J447_edge(self): r = self.ok(say("Flag projects at risk."), "Garden site has no date", "cannot tell"); self.assertEqual(([], [self.w["project"]["id"]]), (r["risk"], r["no_date"]))

    def test_J448_normal(self): say("open project garden"); r = self.ok(say("Notify me about new project decisions."), "Garden site"); t = self.write("maya@garden.example", "Hi there. We decided to take the green button. See you.", client="garden"); W.looks(time.time() + 90); self.assertEqual(1, len(self.told())); self.assertIn("We decided to take the green button", self.told()[0]); a = get("alert")[0]; self.assertEqual(t["id"], a["ref"]); self.assertIn(t["id"], [x["id"] for x in store.linked(a["id"])])
    def test_J448_edge(self): say("open project garden"); say("Notify me about new project decisions."); self.write("maya@garden.example", "Thanks for the summary.\nOn Tue, Dec 1, 2026 you wrote:\n> We decided on two revision rounds.", client="garden"); self.write("sam@other.example", "We agreed on blue.", n=1, client="other"); self.write("maya@garden.example", "Maybe we could take blue?", n=2, client="garden"); W.looks(time.time() + 90); self.assertEqual([], self.told())

    def plan(self, **d): return store.put("agreement", {"title": "Hosting contract", "cents": 24000, "currency": "USD", "every": "year", "until": (dt.date.today() + dt.timedelta(40)).isoformat(), "status": "active", **d}, client="garden")
    def test_J449_normal(self): a = self.plan(); r = self.ok(say("Remind me before the renewal."), "Hosting contract", "$240.00", "every year", "Next step"); from core import tools_work; tools_work.reminders(r["at"] + 60); self.assertIn("$240.00", self.told()[0]); self.assertEqual(a["id"], r["reminder"]["of"]); self.assertAlmostEqual(33, (r["at"] - time.time()) / DAY, delta=1.5)
    def test_J449_edge(self): self.plan(auto=True, notice_days=14); r = self.ok(say("Remind me before the renewal."), "renews by itself", "cancel it before", "14 days' notice"); self.assertAlmostEqual(23, (r["at"] - time.time()) / DAY, delta=1.5)

    def gmail(self, *bad):
        L = [p["id"] for p in connections.TABLE if "gmail" in p["name"].lower()]; self.assertGreater(len(L), 1); [connections.pulse(i, ok=time.time()) for i in L]; p = mock.patch.object(connections, "ready", lambda p: True); p.start(); self.addCleanup(p.stop); return L
    def test_J450_normal(self): L = self.gmail(); missions.schedule("Morning report", [missions.step("a", "morning_brief")], {"every": "day", "at": "07:00"}); self.ok(say("Tell me when Gmail disconnects."), "what stops with it"); W.looks(); self.assertEqual([], self.told()); [connections.pulse(i, trouble={"kind": "expired", "say": "Google asks you to sign in again.", "at": time.time()}) for i in L]; W.looks(time.time() + 90); self.assertIn("Morning report", self.told()[0]); self.assertIn("To fix it", self.told()[0])
    def test_J450_edge(self): L = self.gmail(); say("Tell me when Gmail disconnects."); connections.pulse(L[1], trouble={"kind": "expired", "say": "Google asks you to sign in again.", "at": time.time()}); W.looks(time.time() + 90); self.assertEqual(1, len(self.told())); self.assertIn(connections.provider(L[1])["name"] + " is not connected", self.told()[0]); self.assertIn(connections.provider(L[0])["name"] + " still works", self.told()[0])

    def broke(self, title, tool="connection_sync", why="The mailbox did not answer.", at=0, **more): m = missions.start(title, [missions.step("a", tool), missions.step("b", "week_tidy", {}, ["a"]), missions.step("c", "put_off", {}, ["b"])], source="schedule"); S = m["steps"]; S[0].update(status="failed", why=why, ended=time.time() - at); [s.update(status="skipped", why="It needed the step before.") for s in S[1:]]; store.put("mission", {"steps": S, "status": "failed"}, id=m["id"]); return m
    def test_J451_normal(self): [self.broke("Read the mail", at=d * DAY) for d in (3, 2, 0)]; r = self.ok(say("Group recurring job failures."), "3 times", "first"); g = r["groups"][0]; self.assertEqual(3, g["count"]); self.assertLess(g["first"], g["last"]); self.assertIn("Read the mail", json.dumps(g["hit"]))
    def test_J451_edge(self): [self.broke("Read the mail", at=d * DAY) for d in (1, 0)]; r = self.ok(say("Group recurring job failures."), "4 steps after it"); self.assertEqual(1, len(r["groups"])); self.assertEqual(4, r["groups"][0]["after"])

    def routine(self): s = missions.schedule("Lead search", [missions.step("a", "week_tidy")], {"every": "day", "at": "07:00"}); return s, missions.start("Lead search", s["steps"], key=f"{s['id']}:1", source="schedule")
    def test_J452_normal(self):
        s, m = self.routine(); self.point(s); r = self.ok(say("Mute this routine until Monday."), "Lead search is quiet until Monday"); self.assertEqual(0, dt.datetime.fromtimestamp(r["until"]).weekday()); missions.tell("Three new leads.", m["id"]); missions.tell("Something else."); self.assertEqual((["Something else."], ["Three new leads."]), (self.told(), self.told("held"))); self.assertTrue(store.get(s["id"])["on"]); missions.tell("Two new leads.", m["id"], now=r["until"] + 60); self.assertIn("Two new leads.", self.told())
    def test_J452_edge(self): s, m = self.routine(); self.point(s); say("Mute this routine until Monday."); missions.tell("The lead list was deleted.", m["id"], urgent=True); self.assertEqual(["The lead list was deleted."], self.told())

    def test_J453_normal(self): self.point(self.w["alert"]); r = self.ok(say("Raise this issue if still open tomorrow."), "Price feed is 14 minutes old"); at = r["lookout"]["then"]; self.assertEqual(dt.date.today() + dt.timedelta(1), dt.date.fromtimestamp(at)); W.looks(at - 100); self.assertEqual([], self.told()); W.looks(at + 30); W.looks(at + 90); self.assertEqual(1, len(self.told())); self.assertIn("still open", self.told()[0]); self.assertTrue(get("alert")[0]["urgent"])
    def test_J453_edge(self): self.point(self.w["alert"]); r = say("Raise this issue if still open tomorrow."); store.put("incident", {"status": "closed"}, id=self.w["alert"]["id"]); W.looks(r["lookout"]["then"] + 30); self.assertEqual([], self.told()); self.assertEqual("solved in time", store.get(r["lookout"]["id"])["ended"])

    def alarm(self, name, about, key="down", t=0): w = W.keep("site", f"{name} fails", key=f"{name}{about}", url=about, name=name, about=about); return W.raise_(w, {"key": key, "say": f"{name} does not answer.", "ref": self.w["task"]["id"], "saw": f"answered with 500 ({name})", "about": about}, time.time() + t)
    def test_J454_normal(self): a, b = self.alarm("Booking page", "https://garden.example"), self.alarm("Contact form", "https://garden.example", t=9); r = self.ok(say("Combine these alerts about one issue."), "One alert now", "2 findings"); x = store.get(a["id"]); self.assertEqual(([a["id"]], [b["id"]]), (r["joined"], x["joined"])); self.assertEqual({"answered with 500 (Booking page)", "answered with 500 (Contact form)"}, {e["saw"] for e in x["evidence"]}); self.assertEqual("merged", store.get(b["id"])["status"])
    def test_J454_edge(self): a, b = self.alarm("Booking page", "https://garden.example"), self.alarm("Booking page", "https://lund.example"); r = self.ok(say("Combine these alerts about one issue."), "two different things", "stay apart"); self.assertEqual([], r["joined"]); self.assertEqual({"open"}, {store.get(x["id"])["status"] for x in (a, b)})

    def far(self): L = []; p = mock.patch.object(missions, "FAR", [lambda t, u, r: L.append(t)]); p.start(); self.addCleanup(p.stop); return L
    def test_J455_normal(self): L = self.far(); self.ok(say("Keep project notices inside Olympus."), "no pop-up"); missions.tell("The garden page has a new version.", self.w["project"]["id"]); missions.tell("Your tea is ready."); self.assertEqual(["Your tea is ready."], L); self.assertEqual(2, len(self.told()), "nothing is lost in Olympus")
    def test_J455_edge(self):
        from core import tools_mac
        with mock.patch.object(tools_mac, "MAC", True), mock.patch.dict("os.environ", {"OLYMPUS_TEST": ""}), mock.patch.object(tools_mac, "notify", side_effect=OSError("notices are switched off")): missions.tell("Something new.")
        self.assertEqual(["Something new."], self.told()); self.ok(say("Keep project notices inside Olympus."), "blocks my pop-ups", "switched off")

    def test_J456_normal(self):
        r = self.ok(say("Show nonurgent updates at five."), "5:00 PM"); self.assertEqual("17:00", r["rules"]["at"]); missions.tell("Two new leads."); missions.tell("A draft is ready."); missions.tell("The site is down.", urgent=True); self.assertEqual(["The site is down."], self.told()); five = dt.datetime.combine(dt.date.today() + dt.timedelta(1), dt.time(17, 0, 10)).timestamp()
        self.assertIsNone(W.digest(time.time() + 1)); b = W.digest(five); self.assertIn("Two new leads.", b["text"]); self.assertIn("A draft is ready", self.told()[-1]); self.assertIsNone(W.digest(five + 60))
    def test_J456_edge(self): say("Show nonurgent updates at five."); missions.tell("Two new leads."); late = dt.datetime.combine(dt.date.today() + dt.timedelta(3), dt.time(21, 40)).timestamp(); self.assertIsNotNone(W.digest(late)); self.assertIsNone(W.digest(late + 60)); self.assertEqual(1, len(self.told()), "once after waking up, not once for each missed day")

    def test_J457_normal(self): self.net((True, "answered with 200")); a = self.alarm("Booking page", "https://garden.example"); self.point(a); r = self.ok(say("Mark the issue fixed."), "Closed", "answered with 200"); self.assertEqual(("closed", "checked"), (store.get(a["id"])["status"], store.get(a["id"])["closed_by"]))
    def test_J457_edge(self):
        self.net((False, "answered with 500"), (True, "answered with 200"), (False, "answered with 500")); a = self.alarm("Booking page", "https://garden.example"); self.point(a); self.ok(say("Mark the issue fixed."), "not over yet"); self.assertEqual("open", store.get(a["id"])["status"]); self.point(a); self.ok(say("Mark the issue fixed."), "Closed"); n = len(self.told()); t = time.time(); [W.looks(t + s) for s in (700, 800, 900)]; b = store.get(a["id"]); self.assertEqual(("open", 1), (b["status"], b["again"])); self.assertTrue(self.told()[n].startswith("It is back.")); self.assertEqual(1, len(get("alert")))

    def test_J458_normal(self): say("Tell me if the call moves."); self.move(start=NOW(days=1, hours=3), end=NOW(days=1, hours=4)); W.looks(time.time() + 30); r = self.ok(say("Why did I get this notification."), "You asked me to tell you when Garden & Stone: website call moves", "I saw"); self.assertFalse(r["changed"]); self.assertIn(self.w["meeting"]["id"], [x["id"] for x in r["items"]])
    def test_J458_edge(self): self.test_J458_normal(); saw = get("alert")[0]["evidence"][0]["saw"]; self.move(start=NOW(days=2), end=NOW(days=2, hours=1)); r = self.ok(say("Why did I get this notification."), "changed since then", "kept here"); self.assertTrue(r["changed"]); self.assertEqual(saw, r["saw"])

    def test_J459_normal(self): say("open project garden"); say("Notify me about new project decisions."); s = missions.schedule("Garden site check", [missions.step("a", "week_tidy")], {"every": "day", "at": "07:00"}); r = self.ok(say("Stop monitoring this project temporarily."), "2 checks paused", "keep their settings"); self.write("maya@garden.example", "We decided to take blue.", client="garden"); W.looks(time.time() + 90); self.assertEqual([], self.told()); self.assertFalse(store.get(s["id"])["on"]); self.ok(say("watch this project again"), "2 checks on again"); self.assertTrue(store.get(s["id"])["on"]); W.looks(time.time() + 200); self.assertEqual(1, len(self.told()))
    def test_J459_edge(self):
        self.site(); say("open project garden"); self.net((True, "answered with 200")); say("Alert me if the booking page fails."); w = get("lookout")[0]; store.put("lookout", {"fails": 1, "every": 0}, id=w["id"])
        def slow(u): say("Stop monitoring this project temporarily."); return (False, "answered with 500")
        with mock.patch.object(W, "reach", slow): W.looks(time.time() + 700)
        self.assertEqual(([], []), (self.told(), get("alert"))); self.assertIn("fails", store.get(w["id"])["missed"][0]); self.assertFalse([c for c in get("check") if c["ok"]] == [], "the check itself is kept")

    def test_J460_normal(self): self.site(); say("open project garden"); self.net((True, "answered with 200")); say("Alert me if the booking page fails."); w = get("lookout")[0]; store.put("project", {"status": "archived"}, id=self.w["project"]["id"]); r = self.ok(say("Stop checks for an archived site."), "1 check ended", "1 result"); self.assertEqual([], get("lookout")); self.assertEqual(1, len(get("check"))); self.assertEqual([], W.looks() or []); self.assertTrue(store.get(w["id"])["gone"], "put away, not erased")
    def test_J460_edge(self):
        self.site(); say("open project garden"); self.net((True, "answered with 200")); say("Alert me if garden.example/booking fails."); q = store.put("project", {"title": "Garden shop", "status": "active", "live": "https://garden.example/booking"}, client="garden2"); store.meta("project_now", q["id"]); store.put("project", {"live": "https://garden.example/booking"}, id=q["id"]); run("watch_site", what="shop page"); w = get("lookout"); self.assertEqual(1, len(w)); W.keep("site", w[0]["title"], self.w["project"], key=w[0]["key"].split(":", 1)[1])
        store.put("project", {"status": "archived"}, id=self.w["project"]["id"]); r = self.ok(say("Stop checks for an archived site."), "goes on, because Garden shop uses it too"); self.assertEqual([q["id"]], get("lookout")[0]["for"]); self.assertTrue(get("lookout")[0]["on"])

    def test_J329_normal(self): self.ok(say("Reduce low-priority notices."), "waits for the morning report"); missions.tell("Two new leads."); self.assertEqual(([], ["Two new leads."]), (self.told(), self.told("held"))); self.ok(say("morning report"), "Two new leads"); self.ok(say("show me all notices again")); missions.tell("Three new leads."); self.assertIn("Three new leads.", self.told())
    def test_J329_edge(self): self.ok(say("Reduce trading notices.")); missions.tell("A paper trade closed.", agent="friday"); missions.tell("The price feed is dead.", agent="friday", urgent=True); missions.tell("A draft is ready."); self.assertEqual(["The price feed is dead.", "A draft is ready."], self.told())

    def test_one_that_breaks_never_stops_the_others(self):
        W.keep("site", "a", key="a", url="x", name="A"); say("Tell me if the call moves."); self.move(start=NOW(days=1, hours=3), end=NOW(days=1, hours=4))
        with mock.patch.dict(W.LOOK, {"site": mock.Mock(side_effect=ValueError("broken"))}): missions.tick(time.time() + 700)
        self.assertEqual(1, len(self.told())); self.assertIn("broken", next(w for w in get("lookout") if w["type"] == "site")["trouble"])


if __name__ == "__main__": import unittest; unittest.main()
