"""J081-J100: what he told it, with its day, its place and its source; an older fact stays as old, a guess never sounds sure."""
import datetime as dt, json, os, pathlib, time, unittest
from unittest import mock
from tests.catalog.kit import Case, NOW, get, run, say
from core import context, missions, search, store, tools, tools_memory as M


def P(kind, key=None, **d): c = d.pop("client", ""); s = d.pop("source", ""); return store.put(kind, d, key=key, client=c, source=s)
def see(*R): context.keep(things=[{"id": r["id"], "kind": r["kind"], "title": missions.name(r)} for r in R])


class Memory(Case):
    def tearDown(self): context.temporary(False); super().tearDown()
    def go(self, id=None): store.meta("project_now", id or self.w["project"]["id"])
    def approve(self): store.meta("folders", [str(self.w["folder"])]); search.index(True)

    def test_J081_normal(self):
        r = self.ok(say("Remember that mornings are for trading."), "remember"); m = get("memory", about="preference")[0]; self.assertEqual(("mornings", "trading", "now"), (m["subject"], m["value"], m["state"])); self.assertIn("Remember that mornings are for trading", m["said"]); self.assertEqual(dt.date.today().isoformat(), m["from"][:10]); self.assertEqual(r["memory"]["id"], m["id"])
    def test_J081_edge(self):
        say("Remember that mornings are for design."); old = get("memory", value="design")[0]; r = self.ok(say("Remember that mornings are for trading."), "replaces", "mornings are for design"); self.assertEqual("old", store.get(old["id"])["state"]); self.assertTrue(store.get(old["id"])["to"]); self.assertEqual(["trading"], [m["value"] for m in M.know("preference", "mornings")]); self.assertIn(old["id"], [x["id"] for x in store.linked(r["memory"]["id"])])

    def test_J082_normal(self):
        say("Remember that mornings are for trading."); self.go(); self.ok(say("Use afternoons for this project only."), "Garden site", "only there"); m = next(m for m in M.know("preference") if m["project"]); self.assertEqual(("afternoons", self.w["project"]["id"]), (m["value"], m["project"])); store.meta("project_now", None); self.assertEqual(["trading"], [m["value"] for m in M.know("preference")], "outside the project the usual rule stays")
    def test_J082_edge(self): p2 = P("project", title="Garden shop", status="active", client="garden"); self.go(); say("Use afternoons for this project only."); self.go(p2["id"]); self.assertEqual([], [m for m in M.know("preference") if m["value"] == "afternoons"], "the same client's other project keeps its own rules")

    def test_J083_normal(self):
        self.go(); say("Remember that the launch is May 12"); m = get("memory", subject="launch")[0]; r = self.ok(say("We moved the launch to June."), "June", "May 12"); n = store.get(m["id"]); self.assertEqual("June", n["value"]); self.assertEqual(["May 12"], [h["data"]["value"] for h in store.history(m["id"])][:1]); self.assertEqual("June", M.know("fact", "launch")[0]["value"])
    def test_J083_edge(self):
        self.go(); say("Remember that the launch is May 12"); b = P("brief", title="Weekly brief", text="The launch is May 12. Colours are green.", client="garden"); r = self.ok(say("We moved the launch to June."), "Weekly brief", "out of date"); self.assertEqual([b["id"]], r["stale"]); self.assertIn("June", store.get(b["id"])["stale"]); self.assertIn("May 12", store.get(b["id"])["text"], "the brief itself is not rewritten behind his back")

    def test_J084_normal(self):
        P("note", title="Hosting offer", text="They asked $180 a month."); see(get("note")[0]); r = self.ok(say("Remember this price until Friday."), "until", "Fri"); m = r["memory"]; self.assertIn("$180", m["value"]); end = dt.datetime.fromisoformat(m["until"]); self.assertEqual((4, 23, 59), (end.weekday(), end.hour, end.minute)); self.assertEqual(1, len(M.know("price")))
        with mock.patch.object(M, "now", lambda: end + dt.timedelta(minutes=1)): self.assertEqual([], M.know("price"))
        with mock.patch.object(M, "now", lambda: end - dt.timedelta(minutes=1)): self.assertEqual(1, len(M.know("price")))
    def test_J084_edge(self):
        P("note", title="Hosting offer", text="They asked $180 a month."); see(get("note")[0]); m = say("Remember this price until Friday.")["memory"]; end = dt.datetime.fromisoformat(m["until"]).timestamp(); old = os.environ.get("TZ")
        def back(): os.environ.pop("TZ", None) if old is None else os.environ.__setitem__("TZ", old); time.tzset()
        self.addCleanup(back); os.environ["TZ"] = "Asia/Tokyo"; time.tzset(); self.assertEqual(end, dt.datetime.fromisoformat(store.get(m["id"])["until"]).timestamp(), "the same moment on another clock")
        for d, n in ((-60, 1), (60, 0)):
            with mock.patch.object(M, "now", lambda: dt.datetime.fromtimestamp(end + d).astimezone()): self.assertEqual(n, len(M.know("price")))

    def test_J085_normal(self):
        say("Remember that my old office address is 12 Cedar Lane"); self.assertTrue(say("find Cedar Lane")["items"]); self.ok(say("Forget my old office address."), "Forgotten"); self.assertEqual([], get("memory", subject="old office address")); self.assertNotIn("Cedar Lane", json.dumps(store.find("chat", limit=100))); self.assertEqual([], say("find Cedar Lane")["items"])
    def test_J085_edge(self):
        say("Remember that my old office address is 12 Cedar Lane"); m = missions.start("Post the sign", [missions.step("a", "task_list"), missions.step("b", "task_add", {"title": "Send it to 12 Cedar Lane"}, ["a"])], goal="sign", source="said"); r = self.ok(say("Forget my old office address."), "Post the sign", "waits for you"); self.work(); s = store.get(m["id"])["steps"][1]; self.assertEqual("waiting", s["status"]); self.assertNotIn("Cedar Lane", json.dumps(store.get(m["id"]))); self.assertEqual([], [t for t in get("task") if "Cedar" in t["title"]])

    def test_J086_normal(self):
        d = P("draft", title="Scope v2", body="Four pages, two revisions.", client="garden"); self.go(); see(d); self.ok(say("Keep this as the approved scope."), "Scope v2", "approved scope"); a = store.get(self.w["project"]["id"])["approved"]["scope"]; self.assertEqual((d["id"], "Four pages, two revisions."), (a["id"], a["text"])); self.assertIn("Scope v2", self.ok(say("what is the approved scope?"))["say"])
    def test_J086_edge(self): d = P("draft", title="Scope v2", body="Four pages.", client="garden"); self.go(); see(d); say("Keep this as the approved scope."); n = P("draft", title="Scope v3", body="Nine pages, scope not agreed.", client="garden"); r = self.ok(say("what is the approved scope?"), "Scope v2", "Scope v3", "not approved"); self.assertEqual("Four pages.", r["text"]); self.assertEqual([n["id"]], r["newer"])

    def test_J087_normal(self):
        f = P("note", title="Three offers compared", text="Kilnworks was the only one with a repair service."); d = P("decision", title="We take Kilnworks as the vendor", why="They repair within a day", type="vendor", at_time="2026-12-01T10:00"); store.link(d["id"], f["id"], "evidence"); r = self.ok(say("Why did we choose this vendor."), "Kilnworks", "repair within a day", "Three offers compared", "Dec 1, 2026"); self.assertEqual({d["id"], f["id"]}, {x["id"] for x in r["items"]})
    def test_J087_edge(self):
        self.approve(); f = self.w["folder"] / "Garden site" / "offers.txt"; f.write_text("Kilnworks repairs within a day.", encoding="utf-8"); search.index(True); x = next(x for x in get("file") if x["title"] == "offers.txt"); d = P("decision", title="We take Kilnworks as the vendor", why="They repair fast", type="vendor", path=str(f), same=x.get("same")); new = self.w["folder"] / "old offers.txt"; f.rename(new); r = self.ok(say("Why did we choose this vendor."), "moved", "old offers.txt"); self.assertEqual(str(new), store.get(d["id"])["path"])
        new.unlink(); r = self.ok(say("Why did we choose this vendor."), "They repair fast", "no longer in your folders")

    def test_J088_normal(self): c = self.w["maya"] if "maya" in self.w else get("contact", name="Maya Cole")[0]; store.put("contact", {"confirmed": time.time() - 86400 * 40}, id=c["id"]); see(c); r = self.ok(say("Is this contact information current."), "Maya Cole", "last confirmed"); self.assertEqual({}, r["conflict"]); self.assertTrue(r["confirmed"])
    def test_J088_edge(self): c = get("contact", name="Maya Cole")[0]; store.put("contact", {"phone": "555-0101"}, id=c["id"]); P("contact", name="Maya Cole", phone="555-0177", source="card"); see(c); r = self.ok(say("Is this contact information current."), "disagree on the phone", "555-0101", "555-0177", "Which one is right"); self.assertEqual(["phone"], list(r["conflict"]))

    def bot(self): return P("bot", title="Trend bot", status="paused")
    def test_J089_normal(self): b = self.bot(); see(b); self.ok(say("When I say Atlas I mean this bot."), "Trend bot"); see(self.w["task"]); r = self.ok(say("open Atlas")); self.assertEqual(b["id"], r["record"]["id"])
    def test_J089_edge(self):
        c = P("contact", name="Ana Reyes", company="Atlas", email="ana@atlas.example", client="atlas"); p = P("project", title="Atlas website", status="active", client="atlas"); b = self.bot(); see(b); r = self.ok(say("When I say Atlas I mean this bot."), "same name"); self.go(p["id"]); self.assertEqual(c["id"], context.one("contact", "Atlas")["id"]); store.meta("project_now", None); self.assertEqual(b["id"], self.ok(say("open Atlas"))["record"]["id"])

    def test_J090_normal(self): n = P("note", title="Fair", text="Sam Ortiz introduced me to Maya Cole at the garden fair.", client="garden"); r = say("Who introduced me to Maya."); r = say("Maya Cole") if not r["ok"] else r; self.ok(r, "Sam Ortiz", "Fair"); self.assertTrue(r["sure"]); self.assertEqual(n["id"], r["items"][0]["id"])
    def test_J090_edge(self): P("event", title="Garden fair", start=NOW(hours=-300), end=NOW(hours=-299), client="garden", text="Maya was there", **{"with": ["Sam Ortiz", "Maya Cole"]}); r = say("Who introduced me to Maya."); r = say("Maya Cole") if not r["ok"] else r; self.ok(r, "not written down", "only a guess"); self.assertFalse(r["sure"])

    def test_J091_normal(self): n = P("note", title="Ideas", text="Colours first.\nOffer recurring audits: every quarter we check the site for $90."); r = self.ok(say("Find the idea about recurring audits.")); h = r["items"][0]; self.assertEqual(n["id"], h["id"]); self.assertIn("every quarter", h["text"]); self.assertIn(str(dt.date.today().year), h["day"])
    def test_J091_edge(self):
        n = P("note", title="Ideas", text="Offer recurring audits: every quarter we check the site.", client="garden", project=self.w["project"]["id"]); o = P("note", title="Taxes", text="The office has recurring costs and audits of the tax office.", client="lund"); self.go(); r = self.ok(say("Find the idea about recurring audits.")); self.assertEqual(n["id"], r["items"][0]["id"]); x = next((h for h in r["items"] if h["id"] == o["id"]), None); self.assertTrue(x is None or x["client"] == "lund")

    def test_J092_normal(self):
        a = dt.datetime.now().replace(hour=10, minute=0) - dt.timedelta(days=dt.date.today().weekday() + 4); c = P("call", title="Call with Ana", text="I agreed to send the new logo files.", at_time=a.isoformat(timespec="minutes")); P("call", title="Old call", text="I agreed to paint the fence.", at_time=(a - dt.timedelta(days=20)).isoformat(timespec="minutes")); r = self.ok(say("What did I agree to last week."), "new logo files", "Call with Ana"); self.assertNotIn("fence", json.dumps(r)); self.assertEqual([c["id"]], [x["id"] for x in r["items"]]); self.assertAlmostEqual(a.timestamp(), r["items"][0]["at"], delta=61)
    def test_J092_edge(self):
        a = dt.datetime.now().replace(hour=10, minute=0) - dt.timedelta(days=dt.date.today().weekday() + 4); P("call", title="Call with Ana", text="I agreed to send the new logo files.", at_time=a.isoformat(timespec="minutes")); P("call", title="Second call with Ana", text="Never mind the new logo files, she has them.", at_time=(a + dt.timedelta(days=1)).isoformat(timespec="minutes")); r = self.ok(say("What did I agree to last week."), "cancelled later"); self.assertEqual("cancelled", r["items"][0]["status"])

    def test_J093_normal(self): see(P("draft", title="Mail to Maya", body="Hi")); self.ok(say("I prefer the shorter style."), "drafts are shorter"); self.assertEqual("shorter", M.style("drafts")); self.assertEqual("", M.style("reports"))
    def test_J093_edge(self): see(P("brief", title="Report", text="x")); say("I prefer the shorter style."); self.assertEqual("shorter", M.style("reports", "write the weekly report")); self.assertEqual("", M.style("reports", "write a long technical report about the outage")); self.assertEqual(1, len(M.know("style")), "the wish stays for the next time")

    def test_J094_normal(self): self.go(); P("draft", title="Mail to Maya", body="Hi", client="garden"); r = self.ok(say("Show everything you know about this project."), "Garden site", "From calls"); self.assertIn(self.w["call"]["id"], [x["id"] for x in r["groups"]["From calls"]]); self.assertEqual("draft", next(x for v in r["groups"].values() for x in v if x["title"] == "Mail to Maya")["state"]); self.assertEqual("checked", r["groups"]["From calls"][0]["state"])
    def test_J094_edge(self): n = P("note", title="Lund secret price", text="$900", client="lund"); store.link(n["id"], self.w["project"]["id"]); self.go(); r = self.ok(say("Show everything you know about this project."), "left out"); self.assertNotIn("Lund secret price", json.dumps(r["groups"])); self.assertNotIn("Lund secret price", json.dumps(r["items"])); self.assertEqual(1, r["left_out"])

    def price(self, v, a, b="", state="now"): return P("memory", text=f"The price is {v}", about="price", subject="price", value=v, project="", until="", state=state, to=b, **{"from": a})
    def test_J095_normal(self): self.price("$900", "2026-03-01T09:00"); self.price("$1,200", "2026-09-01T09:00"); r = self.ok(say("Keep both old and new pricing records."), "$900", "$1,200", "counts now"); L = r["items"]; self.assertEqual(["old", "now"], [m["state"] for m in L]); self.assertEqual("2026-09-01T09:00", L[0]["to"]); self.assertEqual(["$1,200"], [m["value"] for m in M.know("price")])
    def test_J095_edge(self): self.price("$900", "2026-03-01T09:00", "2026-11-01T09:00"); self.price("$1,200", "2026-09-01T09:00"); r = self.ok(say("Keep both old and new pricing records."), "overlapped"); self.assertEqual("2026-09-01T09:00", r["items"][0]["to"]); self.assertEqual(1, r["fixed"]); self.assertEqual(1, len(M.know("price")))

    def test_J096_normal(self): self.go(); P("note", title="Colours", text="Green like the leaves.", client="garden"); P("note", title="Lund note", text="Other.", client="lund"); r = self.ok(say("Export my project knowledge."), "Saved"); t = pathlib.Path(r["path"]).read_text(encoding="utf-8"); self.assertIn("Green like the leaves", t); self.assertIn("source:", t); self.assertIn("booking button", t); self.assertNotIn("Lund note", t)
    def test_J096_edge(self): self.go(); P("file", title="contract.pages", path="/cloud/contract.pages", cloud=True, client="garden"); r = self.ok(say("Export my project knowledge."), "contract.pages", "only in the cloud"); self.assertIn("Not in this file", r["text"]); self.assertEqual("contract.pages", r["left_out"][0][0])

    def test_J097_normal(self):
        n = len(store.find("chat", limit=500)); self.ok(say("Keep this conversation temporary."), "save nothing"); self.assertFalse(say("remember that the vault code word is bluebird")["ok"]); say("find preview"); self.assertEqual(n, len([c for c in store.find("chat", limit=500) if "temporary" not in c["text"]])); self.assertNotIn("bluebird", "".join(p.read_text(errors="ignore") for p in self.home.rglob("*") if p.is_file() and p.suffix != ".lock")); self.ok(say("end the private talk")); self.assertIsNone(context.temporary() or None); self.assertEqual([], context.talk()["things"]); self.assertTrue(say("remember that lunch is at noon")["ok"])
    def test_J097_edge(self): say("Keep this conversation temporary."); say("find preview"); self.boot(); raw = b"".join(p.read_bytes() for p in self.home.rglob("*") if p.is_file()); self.assertNotIn(b"find preview", raw, "nothing of it reached the disk, so a crash leaves nothing"); self.assertFalse(any("find preview" in c["text"] for c in store.find("chat", limit=100)))

    def old(self, title, days, **d):
        m = missions.start(title, [missions.step("a", "task_list")], goal=title, source="said"); self.work(); store.put("mission", {"ended": time.time() - days * 86400, **d}, id=m["id"]); return m
    def test_J098_normal(self): a, b = self.old("Long ago", 100), self.old("Last week", 7); r = self.ok(say("Keep completed mission summaries for 90 days."), "90 days"); due = {x["title"]: x["goes"] for x in r["due"]}; self.assertAlmostEqual(time.time() + 83 * 86400, due["Last week"], delta=60); missions.tick(); self.assertIsNone(store.get(a["id"])); self.assertTrue(store.get(b["id"]))
    def test_J098_edge(self): a = self.old("Long ago", 100, pinned=True); b = self.old("Also long ago", 100); r = self.ok(say("Keep completed mission summaries for 90 days."), "1 pinned stay"); self.assertIsNone(next(x for x in r["due"] if x["id"] == a["id"])["goes"]); missions.tick(); self.assertTrue(store.get(a["id"])); self.assertIsNone(store.get(b["id"]))

    def test_J099_normal(self): d = P("decision", title="Go live in June", why="x"); t = P("task", title="Launch the garden site", status="open", due=""); see(d); self.ok(say("Connect this decision to the launch task."), "Go live in June", "Launch the garden site"); self.assertIn(t["id"], [x["id"] for x in store.linked(d["id"])]); self.assertIn(d["id"], [x["id"] for x in store.linked(t["id"])])
    def test_J099_edge(self): d = P("decision", title="Go live in June", why="x"); t = P("task", title="Launch the garden site", status="open", due=""); store.drop(t["id"]); see(d); r = say("Connect this decision to the launch task."); self.assertFalse(r["ok"]); self.assertIn("was deleted", r["say"]); self.assertEqual([], store.linked(d["id"]))

    def test_J100_normal(self): self.go(); r = say("what did I promise Maya Cole?"); r = self.ok(say("What information influenced that answer.")); self.assertIn(self.w["call"]["id"], [x["id"] for x in r["items"]]); x = r["items"][0]; self.assertTrue(x["day"] and x["scope"] and x["title"])
    def test_J100_edge(self):
        say("remember that the offer is 20 percent off until tomorrow"); m = get("memory", subject="offer")[0]; say("find offer"); self.assertIn(m["id"], json.dumps(store.find("chat", limit=1)[0])); store.put("memory", {"until": (dt.datetime.now().astimezone() - dt.timedelta(minutes=5)).isoformat(timespec="minutes")}, id=m["id"], keep=False); r = self.ok(say("What information influenced that answer."), "Careful", "expired"); self.assertIn("expired", next(x for x in r["items"] if x["id"] == m["id"])["old"])


if __name__ == "__main__": unittest.main()
