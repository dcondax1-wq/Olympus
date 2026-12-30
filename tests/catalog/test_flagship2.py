"""J005-J013: a whole job in one sentence. Invented people, real files, real studio, real records of trades; nothing leaves this computer."""
import datetime as dt, json, pathlib, re, time
from unittest import mock
from agency.os import studio
from core import context, missions, store, tools, tools_flag as F, tools_income as I
from tests.catalog.kit import Case, NOW, cal, get, run, say, yes
from tests.catalog.test_trade import T0, ev, q, trade
P = store.put


class Big(Case):
    def fn(self, name, f): p = mock.patch.dict(tools.TOOLS[name], fn=f, ready=None); p.start(); self.addCleanup(p.stop)
    def ask(self, t, *w, agent="jarvis"): return self.ok(say(t, agent), *w)
    def firm(self): P("company", {"name": "Garden & Stone", "slug": "garden", "trade": "garden studio", "stage": "client", "title": "Garden & Stone"}, key="garden", client="garden"); studio.facts_put("garden", {"areas": ["Portland", "Salem"], "phone": "503-555-0142"}, "real", "call:1"); store.meta("project_now", self.w["project"]["id"]); return studio.create("garden")
    def told(self, text): return P("call", {"text": text}, id=self.w["call"]["id"])

    # ---- J005 paid work while he is away
    def job(self, i, title, text, **k): r, why = I.judge({"title": title, "text": text, "link": f"https://jobs.example/{i}", "client": k.pop("client", "Hill Bakery")}, .06); self.assertTrue(r, why); return P("opportunity", {**r, "okey": str(i), "site": "WordPress jobs", "checked": I.day(), **k}, key=str(i), source=f"https://jobs.example/{i}")
    def night(self): self.fn("income_search", lambda ctx, **k: {"say": "Read."}); r = say("Find paid work while I'm away."); self.work(); return store.get((r.get("mission") or {}).get("id") if isinstance(r.get("mission"), dict) else r["mission"])
    def test_J005_normal(self):
        self.job(1, "New website for a bakery", "Fixed price: $600 for a WordPress website with 3 pages. AI tools are welcome."); m = self.night(); self.assertEqual("done", m["status"], [(s["id"], s["status"], s.get("why")) for s in m["steps"]]); d = get("draft", type="proposal")[0]; self.assertFalse(d["sent"]); f = pathlib.Path(d["preview"]); self.assertTrue(f.is_file()); self.assertIn("First sketch made for Hill Bakery, not their official site", f.read_text()); self.assertTrue(str(f).startswith(str(self.home)), "private"); self.assertTrue([a for a in d["attachments"] if a["path"] == str(f)]); self.assertTrue(any("proposal" in t["title"].lower() for t in get("task")))
    def test_J005_edge(self):
        shut = self.job(1, "Website for a florist", "Fixed price: $5,000 for a WordPress website. AI tools are welcome.", client="Closed Florist", status="closed", why="no longer on the site"); late = self.job(3, "Website for a cafe", "Fixed price: $4,000 for a WordPress website. AI tools are welcome.", client="Late Cafe", deadline="2026-01-02"); self.job(2, "New website for a bakery", "Fixed price: $600 for a WordPress website with 3 pages. AI tools are welcome."); m = self.night(); D = get("draft", type="proposal"); self.assertEqual(["Proposal: New website for a bakery"], [d["title"] for d in D]); c = next(s for s in m["steps"] if s["id"] == "terms")["out"]; self.assertEqual({shut["id"], late["id"]}, set(c["closed"])); self.assertIn("Left out because closed", c["say"])
        r = run("paid_preview", which=shut["id"]); self.assertFalse(r["ok"]); self.assertNotIn("Florist", json.dumps(D))

    # ---- J006 from the call to the page
    def test_J006_normal(self):
        s = self.firm(); self.told("She wants Beaverton added to the service area and a green booking button. I promised the mobile preview by tomorrow. She might add a blog later, maybe $400."); r = self.ask("Make the improvement Maya requested.", "Beaverton is in the service area: Portland, Salem and Beaverton", "one request arrives once", "only you can see it", "Left out, only a thought", "nothing is sent"); self.assertGreater(r["rev"], r["before"]); self.assertIn("Beaverton", studio.html(s["id"])); self.assertIsNone(store.get(s["id"])["approved"]); self.assertEqual(self.w["task"]["id"], r["task"], "the open promise, not a second task"); self.assertIn(self.w["call"]["id"], [x["id"] for x in store.linked(r["task"])]); d = store.get(r["draft"]); self.assertEqual("maya@garden.example", d["to"]); self.assertFalse(d["sent"]); self.assertIn("Beaverton", d["body"]); self.assertNotIn("$400", d["body"]); self.assertTrue(pathlib.Path(r["preview"]).is_file()); self.assertTrue(any("green booking button" in x for x in r["left"]), r["left"])
    def test_J006_edge(self):
        s = self.firm(); self.told("She wants Beaverton added to the service area."); studio.papers("garden"); r = self.ask("Make the improvement Maya requested."); r2 = self.ask("The service area is Portland, Beaverton and Tigard", "without Salem", "the page shows it", "none says the old one"); self.assertIn(r["draft"], r2["drafts"]); page = studio.html(s["id"]); self.assertIn("Tigard", page); self.assertNotIn("Salem", page); L = [d for d in get("draft", client="garden", limit=50) if d.get("status") not in ("replaced", "stopped")]; txt = lambda d: " ".join(str(d.get(k) or "") for k in ("subject", "body", "text")); self.assertGreaterEqual(len([d for d in L if "Tigard" in txt(d)]), 4); self.assertEqual([], [d["title"] if "title" in d else d["subject"] for d in L if "Salem" in txt(d)])

    # ---- J007 the shared feed
    def put(self, *E): from friday import journal as J; got = J.add([e for x in E for e in (x if isinstance(x, list) else [x])]); self.assertFalse(got["refused"], got)
    def feed(self): self.put(*[q(T0 + 300 * i, 20000.0 + i) for i in (0, 1, 13, 14, 15)], trade("early", at=T0 + 310), trade("d1", at=T0 + 1800), trade("d2", at=T0 + 2000, bot="Bot B", strategy="B"), trade("late", at=T0 + 4300))
    def test_J007_normal(self): self.feed(); r = self.ask("Explain the shared feed problem.", "Blind then: Bot A (A), Bot B (B)", "Bot A opened d1 on a price from", "25 minutes old", "No new trade", "2 of 2 bad ones are held back", "no bot was changed", agent="friday"); self.assertEqual(("d1", 20001.0, True), (r["first"], r["price"], r["test"]["good"])); self.assertEqual({"early", "late"}, set(r["test"]["passed"])); t = store.get(r["task"]); self.assertIn("Repair", t["title"]); self.assertIn(r["case"], [x["id"] for x in store.linked(t["id"])]); self.ask("Run the feed test.", "still go through", agent="friday")
    def test_J007_edge(self): self.feed(); self.put(trade("c1", at=T0 + 1900, bot="Bot C", strategy="C", dec={"feed": "own.csv"}), J_own(T0 + 1850)); r = self.ask("Explain the shared feed problem.", "Not touched, on a feed of their own: Bot C (C)", agent="friday"); k = store.get(r["case"]); self.assertEqual({"d1", "d2"}, set(k["must_hold"])); self.assertIn("c1", k["must_pass"] + ["c1"]); self.assertNotIn("c1", k["must_hold"]); self.assertEqual(2, len(r["hit"]))

    # ---- J008 may it go live
    def site(self): s = self.firm(); studio.project("garden"); self.ok(run("form_build", site=s["id"])); store.put("site", {"to": "https://forms.example/x"}, id=s["id"]); return studio.approve(s["id"])
    def test_J008_normal(self):
        s = self.site()
        with mock.patch.object(studio, "missing", lambda site: []): r = self.ask("Can we launch this site.", "Yes, version", "Publishing it is your step", "the form is tested", "agreed work"); self.assertTrue(r["go"]); self.assertIn("## Ready", store.get(r["brief"])["text"])
    def test_J008_edge(self):
        s = self.site(); old = s["approved"]; studio.change("garden", {"areas": ["Portland", "Tigard"]})
        with mock.patch.object(studio, "missing", lambda site: []): r = self.ask("Can we launch this site.", "Not yet", "does not count for this one", "The version that is out stays as it is", "Only your yes to version"); self.assertFalse(r["go"]); self.assertEqual(1, len(r["blocks"])); self.assertEqual(old, store.get(s["id"])["approved"])
        r = say("Yes"); self.assertEqual("waiting", r.get("kind"), r); self.assertEqual(old, store.get(s["id"])["approved"], "still only prepared"); self.ok(yes(r)); self.assertEqual(studio.page_of(s)["rev"], store.get(s["id"])["approved"]["rev"])

    # ---- J009 the work from a call
    def test_J009_normal(self): self.firm(); self.told("She wants a gallery with photos and a quote request form. We agreed on $1,800. I promised the first version by Friday."); n = len(get("task")); r = self.ask("Handle the work from this call.", "the brief and a quote of $1,800 (agreed on the call)", "A review is ready to put in your calendar", "Nothing is sent"); self.assertEqual((1800, True), (r["price"], r["agreed"])); self.assertGreaterEqual(len(get("task")), n + 1); self.assertTrue(all(self.w["call"]["id"] in [x["id"] for x in store.linked(t)] for t in r["tasks"])); self.assertIn("gallery", store.get(r["brief"])["text"]); self.assertTrue(r["files"]); m = len(get("task")); self.ask("Handle the work from this call."); self.assertEqual(m, len(get("task")), "twice is once"); self.assertEqual(1, len(get("brief", type="project")))
    def test_J009_edge(self): self.firm(); self.told("She wants a green booking page. She might add a blog later, maybe $400. I will send the quote by Friday."); r = self.ask("Handle the work from this call.", "from the price book, because no price was agreed", "Not agreed, so it is in none of them: She might add a blog later, maybe $400."); d = store.get(r["draft"]); self.assertNotIn("400", d["body"]); self.assertNotIn("blog", d["body"]); self.assertFalse(r["agreed"]); self.assertIn("$1,500", d["body"]); t = store.get(r["brief"])["text"]; self.assertLess(t.index("Only a thought"), t.index("$400"))

    # ---- J010 tidy one project
    def folder(self): g = self.w["folder"] / "Garden site"; (g / "export").mkdir(); [(g / n).write_text("the same export, many words " * 30) for n in ("Report.md", "Report copy.md", "export/Report (1).md")]; store.meta("folders", [str(self.w["folder"].resolve())]); store.meta("project_now", self.w["project"]["id"]); return g
    def test_J010_normal(self):
        g = self.folder(); before = sorted(str(x.relative_to(g)) for x in g.rglob("*") if x.is_file()); r = self.ask("Organize this project and make it easy to resume.", "6 files", "2 exact copies", "is the same as Report.md", "nothing is deleted", "run Garden site workspace"); self.assertEqual(before, sorted(str(x.relative_to(g)) for x in g.rglob("*") if x.is_file()), "only a plan"); self.ok(yes(r), "2 copies moved"); self.assertTrue((g / "Report.md").is_file()); self.assertEqual(2, len(list((g / "Duplicates").iterdir()))); self.assertTrue(store.get(r["routine"])["steps"]); self.ask("Put the copies back.", "2 files back"); self.assertEqual(before, sorted(str(x.relative_to(g)) for x in g.rglob("*") if x.is_file())); self.assertFalse((g / "Duplicates").exists())
    def test_J010_edge(self): g = self.folder(); r = self.ask("Organize this project and make it easy to resume."); (g / "Report copy.md").write_text("I changed this one"); a = self.ok(yes(r), "1 copy moved", "changed since you saw the plan"); self.assertEqual("I changed this one", (g / "Report copy.md").read_text()); self.assertEqual(1, len(a["skipped"])); self.ask("Undo the tidy-up.", "1 file back"); self.assertTrue((g / "export/Report (1).md").is_file()); self.assertEqual("I changed this one", (g / "Report copy.md").read_text())

    # ---- J011 the end of the day
    def test_J011_normal(self): self.ok(run("task_done", task=self.w["task2"]["id"])); d = P("draft", {"title": "Words for the launch mail", "body": "Hi", "type": "mail", "status": "draft"}, key="w", client="garden"); missions.start("Website text", [missions.step("a", "task_list")], goal="x", source="said"); r = self.ask("Close out my workday.", "Done today: Pay the hosting bill", "Words for the launch mail", "The day is closed", "first focus time is ready for your calendar"); self.assertIn(d["id"], r["drafts"]); self.assertTrue(r["running"]); self.assertTrue(r["files"]); self.assertEqual(r["day"], store.get(r["handoff"]["id"])["focus_at"][:10])
    def test_J011_edge(self):
        t = dt.date.today() + dt.timedelta(1); self.ok(run("day_keep", day=f"{t:%A}")); r = self.ask("Close out my workday.", "Tomorrow is off"); self.assertGreater(r["day"], t.isoformat()); self.assertLess(dt.date.fromisoformat(r["day"]).weekday(), 5); f = store.get(r["handoff"]["id"]); self.assertEqual(r["day"], f["focus_at"][:10])

    # ---- J012 the money review
    def pay(self, usd, text, **k): return P("payment", {"date": dt.date.today().isoformat(), "cents": round(usd * 100), "currency": "USD", "text": text, "title": text, "account": "Business", "status": "settled", "fee": 0, "ref": text, **k}, key=text, client=k.get("client", ""))
    def test_J012_normal(self):
        self.firm(); a = self.pay(750, "Garden & Stone start payment", client="garden"); self.pay(-20, "ANTHROPIC Claude plan"); self.pay(-15, "Vercel hosting"); self.pay(400, "MFFU payout")
        with mock.patch.object(tools, "call", wraps=tools.call): r = self.ask("Where did we actually make money.", "Agency $735", "Trading $400", "AI and agents -$20", "Together $1,115", agent="jarvis"); self.assertEqual(111500, r["net"]); self.assertIn(a["id"], r["rows"][0]["from"])
    def test_J012_edge(self): self.firm(); self.pay(750, "Garden & Stone start payment", client="garden"); self.pay(300, "Lund Dental settlement", status="pending"); P("invoice", {"title": "Second half", "total": 900, "status": "sent", "client_name": "Lund Dental", "sent": dt.date.today().isoformat(), "due": ""}, key="i2", client="lund"); r = self.ask("Where did we actually make money.", "Together $750", "Lund Dental still owes $900", "1 payment of $300 still pending, not counted"); self.assertEqual(75000, r["net"]); self.assertEqual((1, 1), (len(r["owed"]), len(r["pending"])))

    # ---- J013 take it or not
    def want(self, **k): return P("lead", {"title": "Oak Clinic website", "name": "Oak Clinic", "text": "They need a home page, a booking page and a request form.", "status": "open", **k}, key="oak", client="oak")
    def test_J013_normal(self): self.fn("friday_brief", lambda ctx: {"say": "Trading is paused; cash is flat."}); end = dt.date.today() + dt.timedelta(30); self.want(deadline=end.isoformat(), pay="$2,000"); r = self.ask("Should we take this project.", "Yes: about 16 hours", "Pay as written: $2,000", "The decision is yours"); t = store.get(r["brief"])["text"]; self.assertIn("Trading is paused", t); self.assertIn("Booking page: about 6 hours", t); self.assertEqual(dt.date.today().isoformat(), store.get(r["brief"])["day"])
    def test_J013_edge(self):
        self.fn("friday_brief", lambda ctx: {"say": "Quiet."}); d = dt.date.today() + dt.timedelta(2); P("task", {"title": "Launch the Garden site", "status": "open", "due": dt.datetime.combine(d, dt.time(12)).astimezone().isoformat()}, key="l", client="garden"); self.want(deadline=d.isoformat()); r = self.ask("Should we take this project.", "Not as it stands", "Launch the Garden site", "instead: then it fits", "No pay is written"); self.assertGreater(r["offer"], d.isoformat()); self.assertIn("Launch the Garden site", r["clash"])


def J_own(at): from friday import journal as J; return J.event("quote", at, "own.csv", "live", by="feed", instrument="NQ", price=20000.0, bar_s=300)
if __name__ == "__main__": import unittest; unittest.main()
