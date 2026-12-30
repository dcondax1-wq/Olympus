"""After the yes (core/tools_paid.py): paid, a discount, one more line, the month, what they sent, launch day, a no; and the sentences that must not write money down. python3 -m unittest tests.catalog.test_paid"""
import datetime as dt
from unittest import mock
from core import brain, planner, store, tools, tools_money as MO
from tests.catalog.kit import Case, get, say
YEAR = dt.date.today().year


class Paid(Case):
    def setUp(self): super().setUp(); p = mock.patch.object(brain, "claude_ready", lambda *a: "No key here."); p.start(); self.addCleanup(p.stop)
    def inv(self): return sorted((i for i in get("invoice") if i.get("number")), key=lambda i: i["number"])
    def yes(self): self.ok(say("Garden and Stone said yes to the starter site")); self.ok(say("yes")); self.work()

    def test_paid_normal(self):
        self.yes(); self.ok(say("send the invoice"), "I do not send it myself"); self.ok(say("I sent the invoice")); self.ok(say("has garden and stone paid the deposit?"), "$750 open"); self.ok(say("when is garden and stone's invoice due"), "$750 open", "January" if dt.date.today().month == 12 else "due"); self.ok(say("they paid"), "$750 from Garden & Stone"); self.ok(say("how much did garden and stone pay"), "$750 so far"); self.ok(say("who paid me this month"), "$750"); self.assertEqual(1, len(MO.pays()))
        self.assertIn("nothing down", say("the invoice is paid")["say"]); self.assertEqual(1, len(MO.pays()), "said twice is paid once")
    def test_paid_edge(self):
        """a question, an "if" or a "not" never writes money down"""
        self.yes(); self.ok(say("I sent the invoice"))
        for q in ("Has Garden and Stone paid the deposit?", "Garden and Stone has not paid the deposit", "Garden and Stone never paid", "If Garden and Stone paid the deposit", "I think Garden and Stone paid the invoice", "Did they pay?", "Garden and Stone hasn't paid yet", "Garden and Stone paid the deposit?"): say(q); self.assertEqual([], MO.pays(), q)
        self.ok(say("Garden and Stone has not paid the invoice"), "The reminder is ready"); self.assertNotIn(planner.can("Garden and Stone has not said yes")["tool"], ("yes_plan",))
        say("make an invoice for cedar 90"); say("I sent the invoice"); r = say("the client paid the deposit"); self.assertIn("Which one", r["say"]); self.assertEqual([], MO.pays()); self.ok(say("Garden & Stone"), "$750"); self.ok(say("mark the cedar invoice as paid"), "$90"); self.assertEqual([9000, 75000], sorted(p["cents"] for p in MO.pays()))

    def test_discount_normal(self):
        self.ok(say("make an invoice for cedar for the starter site")); r = self.ok(say("give cedar 10 percent off"), "$1,350", "$675 first"); self.assertIn("Discount, 10%: -$150", r["paper"]["text"]); self.assertIn("Now: $675", r["paper"]["text"]); self.assertEqual(135000, self.inv()[0]["cents"])
        self.ok(say("add 200 to the invoice for a logo"), "$1,550"); self.assertEqual(["Starter site", "Discount, 10%", "A logo"], [x[0] for x in self.inv()[0]["lines"]]); self.ok(say("I sent the invoice")); self.ok(say("who owes me money"), "$1,550")
    def test_discount_edge(self):
        self.yes(); self.ok(say("give garden and stone 10 percent off"), "$675", "second half stays $750"); say("delete the invoice for garden and stone"); say("yes")
        self.ok(say("make an invoice for cedar 500")); self.assertIn("How much off", say("give cedar a discount")["say"]); self.ok(say("ten percent"), "$450"); self.assertIn("as much as the whole", say("take 450 off the invoice")["say"]); self.ok(say("I sent the invoice")); self.assertIn("is out already", say("give cedar 50 dollars off")["say"]); self.assertEqual(45000, self.inv()[0]["cents"]); self.assertIn("$149 a month for 12 months", say("cedar wants a discount")["say"])

    def test_month_normal(self):
        self.yes(); r = self.ok(say("make the monthly invoice for garden and stone"), "$79"); self.assertIn("Care plan, ", r["paper"]["text"]); self.assertIn("already", say("invoice garden and stone monthly")["say"]); self.ok(say("invoice garden and stone for next month"), "$79"); self.assertEqual([75000, 7900, 7900], [i["cents"] for i in self.inv()]); self.assertEqual(2, len({i["lines"][0][0] for i in self.inv()[1:]}))
    def test_month_edge(self): r = say("invoice harbor bakes monthly"); self.assertIn("Which one does Harbor Bakes have", r["say"]); self.ok(say("call engine"), "$299"); self.ok(say("invoice cedar 79 for december"), "$79"); self.assertEqual("December", self.inv()[-1]["lines"][0][0])

    def test_work_normal(self):
        self.yes(); self.ok(say("garden and stone sent the photos and the logo"), "Still missing: the services, the opening hours and the web address"); t = next(t for t in get("task") if t["title"].startswith("Get from")); self.assertIn("services, opening hours, web address", t["title"]); r = self.ok(say("what do we still need from garden and stone"), "3 things", "Already here"); self.assertNotIn("logo", r["text"].lower()); self.assertEqual(1, len([x for x in get("task") if x["title"].startswith("Get from")])); self.ok(say("garden and stone sent everything"), "the build can start"); self.ok(say("what do we need from garden and stone"), "Nothing is missing"); self.assertEqual("done", store.get(t["id"])["status"])
        self.ok(say("I sent the invoice")); self.ok(say("garden and stone paid the deposit")); r = self.ok(say("the garden and stone site is live"), "Well done", "second half", "due today", "$79 a month"); self.assertEqual("$750", r["paper"]["total"]); self.assertEqual(dt.date.today().isoformat(), self.inv()[-1]["due"]); self.assertEqual(2, len(self.inv())); self.ok(say("we launched garden and stone")); self.assertEqual(2, len(self.inv()), "said twice makes no second invoice")
    def test_work_edge(self):
        for q in ("Sam sent the photos", "The new season is live", "Cedar said no", "Maya wants to cancel", "What do I need from the store"): self.assertNotIn(planner.can(q)["tool"], ("needs_got", "launch_note", "no_note", "cancel_terms", "needs_list"), q)
        self.ok(say("make an invoice for cedar for the starter site")); self.ok(say("I sent the invoice")); self.ok(say("cedar paid the deposit")); self.ok(say("cedar is live"), "$750 of invoice", "due today"); self.assertEqual(1, len(self.inv()))
    def test_launch_before_the_money(self): self.yes(); self.ok(say("I sent the invoice")); self.ok(say("the garden and stone site is live"), "$750 for the second half", "first half is still open too: $750"); self.assertEqual([], MO.pays())
    def test_no_and_stop(self):
        self.ok(say("make an invoice for harbor bakes 90")); say("harbor bakes said yes to the starter site"); self.ok(say("harbor bakes said no"), "The plan for them is off", "unsent invoice"); self.assertIn("no plan", say("go")["say"].lower()); self.assertEqual(1, len(self.inv()), "nothing is thrown away by a no"); self.ok(say("harbor bakes wants to cancel"), "before launch you keep the first payment", "30 days")
    def test_packages(self): r = self.ok(say("how much is the starter site"), "$1,500", "$750 to start", "$79 a month"); self.assertIn("Up to 5 pages", r["detail"]); self.ok(say("what does the call engine cost"), "$500", "$299 a month", "3 months"); self.assertEqual([], get("invoice"))
    def test_part_and_late(self):
        """a part of the money, a late invoice, the year, and an invoice that was paid is not cancelled by a slip"""
        self.ok(say("make an invoice for harbor bakes for 300 dollars")); self.ok(say("harbor bakes paid 100"), "$100"); self.ok(say("has harbor bakes paid"), "Partly", "$200 open"); self.assertIn("None", say("which invoices are late")["say"]); i = self.inv()[0]; store.put("invoice", {"due": (dt.date.today() - dt.timedelta(3)).isoformat()}, id=i["id"]); self.ok(say("which invoices are late"), "Harbor Bakes, $200, 3 days late"); r = say("cancel the invoice"); self.assertIn("$100 came in", r["say"]); self.assertEqual("sent", store.get(i["id"])["status"]); self.ok(say("yes"), "is cancelled")
        self.assertEqual("void", store.get(i["id"])["status"]); self.assertNotEqual("part_paid", planner.can("Sam paid 100")["tool"])
    def test_year_and_clients(self): self.ok(say("cedar paid me $90")); self.ok(say("what did I earn this year"), "$90", str(YEAR)); self.assertIn("No payment", say("how much did I make in 2019")["say"]); self.yes(); self.ok(say("who are my clients"), "Garden & Stone, an invoice still to send"); self.ok(say("change the due date of the invoice to january 20"), "January 20"); self.ok(say("show me garden and stone's agreement"), "$1,500")
    def test_every_part_starts(self): self.assertEqual({}, tools.BROKEN, "two tools with one name switch a whole file off")
    def test_proposal(self): self.ok(say("write a quote for a dentist for the call engine"), "$500"); self.ok(say("dentist said yes"), "the invoice for $250"); self.assertIn("For which one", say("write a proposal for a roofer")["say"]); self.ok(say("starter"), "$1,500"); self.ok(say("start a project for the bakery"), "Saved: Bakery"); n = len(get("project")); say("start a project for the bakery"); self.assertEqual(n, len(get("project")))
    def test_block_normal(self): r = self.ok(say("block tomorrow afternoon for the bakery site"), "The bakery site", "1:00 PM"); d = next(d for d in get("draft") if d.get("type") == "event"); self.assertEqual(4, round((dt.datetime.fromisoformat(d["end"]) - dt.datetime.fromisoformat(d["start"])).total_seconds() / 3600)); self.assertIn("BEGIN:VEVENT", str(r))
    def test_block_edge(self): [self.assertNotEqual("part_block", planner.can(q)["tool"], q) for q in ("block the caller", "keep every friday free", "keep the morning clear for research", "keep the evening light on", "good evening")]
    def test_expenses_and_the_price(self): self.ok(say("i paid $15 for hosting")); self.ok(say("show my expenses"), "$15"); self.assertIn("Compared to what", say("what do I say when they say it is too expensive")["say"])
    def test_table_normal(self): self.ok(say("i paid $15 for hosting")); self.ok(say("cedar paid me $90")); f = self.ok(say("make a spreadsheet of my expenses"), "1 row")["files"][0]; self.assertTrue(f["name"].endswith(".csv")); self.assertIn("hosting,-15.00,USD", f["text"]); self.assertNotIn("90.00", f["text"]); self.ok(say("make an invoice for cedar 200")); f = self.ok(say("export my invoices"))["files"][0]; self.assertIn("Cedar", f["text"]); self.assertIn("200.00", f["text"])
    def test_table_edge(self): self.assertNotIn("files", say("make a spreadsheet of my expenses")); MO.told("=HYPERLINK(1)", -500, "USD"); self.assertIn("'=HYPERLINK", say("export my expenses")["files"][0]["text"], "a name can not run as a formula")
    def test_a_client_known_by_the_business(self):
        """the yes knows only the name of the business: it is one name, and every tool finds it"""
        self.ok(say("salt and pepper said yes to the starter site")); self.ok(say("yes")); self.work(); r = self.ok(say("text salt and pepper that the site is ready"), "Salt and Pepper", "The site is ready"); self.assertNotIn("And pepper", str(r)); self.ok(say("write salt and pepper that their site is ready"), "Salt and Pepper", "site is ready"); self.assertNotIn("do not know anybody", say("when did I last talk to salt and pepper")["say"]); self.assertNotIn("do not know anybody", say("salt and pepper went quiet")["say"])
        self.assertIn("do not know", say("when did I last talk to mint and basil")["say"])
    def test_change_normal(self): self.yes(); r = self.ok(say("garden and stone asked for a change"), "2 rounds of changes are included"); self.ok(say("garden and stone wants another page"), "another page"); self.assertEqual(2, len([t for t in get("task") if t["title"].startswith("Garden & Stone: ")])); self.ok(say("the garden and stone site is live")); self.ok(say("garden and stone wants new photos"), "30 minutes a month")
    def test_change_edge(self): [self.assertNotEqual("client_change", planner.can(q)["tool"], q) for q in ("Mom wants new photos", "The garden needs more color")]; self.assertIn("not told me", say("can they pay by card")["say"]); self.ok(say("clients pay me by check")); self.ok(say("can they pay by card"), "Check", "I take no payments")
    def test_make_an_invoice_step_by_step(self): self.assertIn("For whom", say("make an invoice")["say"]); self.assertIn("How much", say("it is for cedar")["say"]); self.ok(say("500"), "Cedar", "$500")

    def test_they_paid_the_draft_i_just_made(self):
        """an invoice made a minute ago is still a draft here; "they paid" means that one, and with two he is asked"""
        say("make an invoice for Birch Cafe for 500 for the website"); r = say("they paid"); self.assertIn("$500 from Birch Cafe", r["say"]); self.assertIn("paid in full", r["say"])
        say("make an invoice for Oak Shop for 300 for a logo"); say("make an invoice for Pine Shop for 200 for a logo"); r = say("they paid"); self.assertIn("Which one", r["say"]); self.assertIn("Oak Shop", r["say"])
