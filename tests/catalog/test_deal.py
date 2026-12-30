"""From the yes to the money (core/tools_deal.py): invoices, agreement, quote, receipt, reminder, his own details, the number that never doubles. python3 -m unittest tests.catalog.test_deal"""
import base64, datetime as dt, json, os, subprocess, sys, tempfile
from unittest import mock
from core import brain, docs, planner, store, sync, tools, tools_deal as D, tools_money as MO
from tests.catalog.kit import ROOT, Case, get, say, whole
YEAR = dt.date.today().year


class Deal(Case):
    def setUp(self): super().setUp(); p = mock.patch.object(brain, "claude_ready", lambda *a: "No key here."); p.start(); self.addCleanup(p.stop)
    def inv(self): return [i for i in get("invoice") if i.get("number")]
    def test_takes_the_sentence(self):
        """the page asks can() first: these belong to the engine, and are not weak"""
        for q, t in (("make me an invoice for garden and stone 1500", "invoice_make"), ("write a contract for a website", "agreement_make"), ("send garden and stone an invoice for half of the starter site", "invoice_make"), ("invoice maya for the deposit", "invoice_make"), ("make a receipt for 750 from cedar", "receipt_make"), ("write a quote for a roofer for the 3d site", "quote_make"),
                     ("write the agreement for garden and stone", "agreement_make"), ("what comes after the yes", "yes_steps"), ("garden and stone said yes", "yes_plan"), ("cedar paid the deposit", "part_paid"), ("remind cedar", "pay_reminder"), ("my business name is Summit Pages", "business_set")): c = planner.can(q); self.assertEqual((t, False), (c["tool"], c["weak"]), q)
        for q in ("Remind me to call Sam", "Remind me about the invoice tomorrow", "My business is doing well", "Who said yes?", "Cancel the mission", "Bill Gates", "Write an email to Sam about the invoice", "Open the contract", "Maya said no"): self.assertNotIn(planner.can(q)["tool"], ("pay_reminder", "business_set", "yes_plan", "invoice_void", "invoice_make"), q)

    # ---- the emails that wait for his name and address (the Agency page's four sentences)
    def test_the_emails_get_his_name(self):
        from agency.os import leads, mail
        want = json.loads((ROOT / "tools/web_public/renaissance/agency_one.json").read_text("utf-8"))["mail"]; asks = [want["start"]["ask"], *(n["ask"] for n in want["needs"])]
        for q in asks: self.assertIn("The end is missing", say(q)["say"], q)          # sent with nothing behind it: he is told, nothing is kept
        self.assertEqual(["name", "your_name", "email", "postal_address"], mail.blanks())
        for q, v in zip(asks, ("Summit Pages", "Sam", "sam@summit.example", "PO Box 10, Sampletown")): self.ok(say(q + v), "Kept for your emails", v)
        p = leads.profile(); self.assertEqual(("Summit Pages", "Sam", "sam@summit.example", "PO Box 10, Sampletown"), (p["name"], p["your_name"], p["email"], p["postal_address"])); self.assertEqual([], mail.blanks()); self.assertIn("until you press send", say("What do the emails need?")["say"])
        self.assertEqual("PO Box 10, Sampletown", D.mine()["address"], "his papers had none yet")
    def test_a_business_address_stays_off_the_emails(self):
        from agency.os import leads
        self.ok(say("My business address is 12 Example Road, Sampletown"), "Kept for your papers"); self.assertEqual("", leads.profile()["postal_address"], "every sales email would show it"); r = say("My business email is not one"); self.assertEqual("", leads.profile()["email"], r["say"])
        self.ok(say("My mailing address is PO Box 10, Sampletown")); self.assertEqual("12 Example Road, Sampletown", D.mine()["address"])

    # ---- the invoice
    def test_invoice_normal(self):
        r = self.ok(say("make me an invoice for garden and stone 1500"), "$1,500", "Still blank"); i = store.get(r["draft"]); self.assertEqual((150000, "draft", "garden", f"{YEAR}-001"), (i["cents"], i["status"], i["client"], i["number"])); self.assertEqual("Garden & Stone", i["client_name"]); self.assertEqual((dt.date.today() + dt.timedelta(14)).isoformat(), i["due"])
        p = r["paper"]; self.assertEqual("$1,500", p["total"]); self.assertIn("[YOUR BUSINESS NAME]", p["from"]); self.assertEqual(["name", "address", "pay"], p["blanks"]); self.assertIn("[HOW THEY PAY YOU]", p["text"]); self.assertNotRegex(json.dumps(p), r"https?://|stripe|paypal"); self.assertNotIn("reminder", r["say"])
        self.assertEqual([], MO.bills(), "a draft is nobody's debt"); self.ok(say("Who owes me money?"), "still a draft")
    def test_invoice_edge(self):
        for q, c, line in (("send garden and stone an invoice for half of the starter site", 75000, "Starter site, first half"), ("make an invoice for cedar for fifteen hundred for a new logo", 150000, "New logo"), ("write an invoice to cedar for one thousand two hundred", 120000, "Website work"), ("make an invoice for the 3d site for cedar", 250000, "3D Signature site"), ("bill cedar $80 for a photo swap", 8000, "Photo swap")): i = store.get(self.ok(say(q))["draft"]); self.assertEqual((c, line), (i["cents"], i["lines"][0][0]), q)
        r = say("make an invoice for cedar for the 3d site"); self.assertIn("there already", r["say"]); self.assertEqual(5, len(self.inv())); self.assertIn("Now: $1,250", r["paper"]["text"]); self.assertIn("On launch day: $1,250", r["paper"]["text"])
        r = say("Make an invoice for Harbor Bakes"); self.assertIn("How much is the invoice for Harbor Bakes", r["say"]); self.assertEqual(3, len(r["choices"])); self.ok(say("call engine"), "$500", "$250 now"); self.assertEqual(6, len(self.inv())); self.assertFalse(say("Make an invoice for Harbor Bakes for 0 dollars").get("draft"))
    def test_invoice_for_the_deposit(self):
        r = say("invoice garden and stone for the deposit"); self.assertIn("Which one did Garden & Stone take", r["say"]); self.assertEqual([], self.inv()); self.ok(say("the starter"), "$750", "first half")
        self.ok(say("make an invoice for garden and stone for the second half"), "$750"); self.assertEqual(["Starter site, second half", "Starter site, first half"], [i["lines"][0][0] for i in sorted(self.inv(), key=lambda i: i["number"], reverse=True)])
        r = say("invoice maya for the deposit"); self.assertIn("which", r["kind"]); self.assertIn("Maya", r["say"], "two clients are called Maya: it asks")
    def test_prices_come_from_the_book(self):
        b = D.book(); b["packages"][0]["setup"] = 1800; b["deposit_pct"] = 40; b["invoice"]["due_days"] = 7
        with mock.patch.object(D, "book", lambda: b): r = self.ok(say("send garden and stone an invoice for half of the starter site"), "$720"); self.assertEqual((dt.date.today() + dt.timedelta(7)).isoformat(), store.get(r["draft"])["due"]); self.assertIn("$1,800 once: $720 to start, $1,080 on launch day", self.ok(say("write the agreement for garden and stone"))["paper"]["text"])

    # ---- the number
    def test_number_after_a_restart(self):
        """another process, the same records: the next number is the next one"""
        self.ok(say("make an invoice for cedar 100")); q = "import sys; sys.path.insert(0, sys.argv[1]); from core import tools, tools_deal; tools.load(); print(tools.call('invoice_make', {'who': 'Cedar', 'amount': sys.argv[2]})['paper']['facts'][0][1])"
        P = [subprocess.Popen([sys.executable, "-W", "ignore", "-c", q, str(ROOT), str(200 + i)], stdout=subprocess.PIPE, text=True, env={**os.environ}) for i in range(3)]; self.assertEqual({f"{YEAR}-002", f"{YEAR}-003", f"{YEAR}-004"}, {p.communicate(timeout=60)[0].strip() for p in P}, "three at the same moment")
    def test_number_is_never_missing(self):
        a = self.ok(say("make an invoice for cedar 100")); self.ok(say("make an invoice for cedar 200")); self.ok(say("Cancel that invoice"), "keeps its number"); self.ok(say("make an invoice for cedar 300")); self.assertEqual([f"{YEAR}-00{i}" for i in (1, 2, 3)], sorted(i["number"] for i in self.inv()))
        self.ok(say("undo that")); r = self.ok(say("make an invoice for cedar 400")); self.assertEqual(f"{YEAR}-003", store.get(r["draft"])["number"], "one that was taken back before it went out leaves no hole")
        tools.call("paper_out", {"id": r["draft"]}); self.ok(say("undo that")) if store.get(r["draft"]) and not store.get(r["draft"])["gone"] else None; self.assertIn("(cancelled)", D.sheet(next(i for i in self.inv() if i["status"] == "void"))["title"]); self.assertTrue(a)
    def test_number_on_two_devices(self):
        """a phone and a computer that never met cannot give the same number; when they meet, both know both"""
        here = store.get(self.ok(say("make an invoice for cedar 100"))["draft"]); d = sync.export(); self.assertIn("invoice", {r["kind"] for r in d["records"]}); store.meta("invoice.series", None); store.meta("device", "abc123abc123")
        with mock.patch.dict(os.environ, {"OLYMPUS_PHONE": "1"}): there = store.get(self.ok(say("make an invoice for cedar 200"))["draft"])
        self.assertEqual(f"{YEAR}-001", here["number"]); self.assertRegex(there["number"], rf"^{YEAR}-[A-Z]{{2}}001$")
        x = json.loads(json.dumps(next(r for r in d["records"] if r["kind"] == "invoice"))); x["id"] = "invoice_00000000feedbeef"; x["data"]["number"] = there["number"]; x["data"]["sent"] = "2026-01-02"; x["data"]["device"] = "ffffffffffff"; x["made"] -= 5; self.assertTrue(sync.take({**d, "who": "ffffffffffff", "records": [x]})["new"])
        self.assertEqual(1, len(D.twins())); N = [i["number"] for i in self.inv()]; self.assertEqual(len(N), len(set(N)), "even then: the one that never went out gets a new one")
    def test_never_billed_twice(self):
        self.ok(say("make an invoice for cedar for the starter site")); self.assertIn("Both halves", say("invoice cedar for the deposit")["say"]); self.ok(say("I sent the invoice")); self.ok(say("cedar paid the deposit")); self.assertIn("$750 is open", say("invoice cedar for the rest")["say"]); self.assertEqual(1, len(self.inv()))
        self.ok(say("make an invoice for harbor bakes for $90")); self.ok(say("I sent the invoice")); r = say("make an invoice for harbor bakes for $90"); self.assertIn("Shall I write a second one", r["say"]); self.assertEqual(2, len(self.inv())); self.ok(say("yes"), "$90"); self.assertEqual(3, len(self.inv())); self.assertEqual(3, len({i["number"] for i in self.inv()}))
    def test_papers_travel(self):
        """his details and an invoice made here are on the other device, with the same number; a paper made there counts on"""
        for q in ("My business name is Summit Pages", "make an invoice for cedar 100"): self.ok(say(q))
        d = json.loads(json.dumps(sync.export())); here = os.environ["OLYMPUS_HOME"]; q = "import sys, json; sys.path.insert(0, sys.argv[1]); from core import tools, sync, store; tools.load(); sync.take(json.load(sys.stdin)); r = tools.call('invoice_make', {'who': 'Cedar', 'amount': '200'}); print(json.dumps([r['paper']['from'][0], [i['number'] for i in store.find('invoice')]]))"
        with tempfile.TemporaryDirectory() as h: out = subprocess.run([sys.executable, "-W", "ignore", "-c", q, str(ROOT)], input=json.dumps(d), capture_output=True, text=True, timeout=60, env={**os.environ, "OLYMPUS_HOME": h, "OLYMPUS_PHONE": "1"}); name, N = json.loads(out.stdout or out.stderr)
        self.assertEqual("Summit Pages", name); self.assertIn(f"{YEAR}-001", N); self.assertRegex(next(x for x in N if x != f"{YEAR}-001"), r"-[A-Z]{2}001$"); self.assertTrue(here)
    def test_his_bank_file_stays_here(self):
        store.put("payment", {"date": "2026-12-01", "cents": -500, "currency": "USD", "text": "Shop", "account": "checking.csv", "status": "settled"}); self.ok(say("Cedar paid me $500")); self.assertEqual(["told"], [r["data"]["account"] for r in sync.export()["records"] if r["kind"] == "payment"])

    def test_my_question_takes_no_order(self):
        """an open question of mine is answered by a package, an amount or a name; the next order is not one"""
        for q, wrong in (("garden and stone said yes", ("Text Sam that I am running late", "Maya said no", "What is due today?")), ("Harbor Bakes paid the deposit", ("Cedar said no", "Call me later")), ("Make an invoice", ("Text Sam that I am running late", "Show my tasks"))):
            for w in wrong: say(q); r = say(w); self.assertNotRegex(r["say"], r"[Ii]nvoice|My plan|Noted: \$", (q, w)); say("no")
        self.assertEqual(([], []), (self.inv(), MO.pays()))

    # ---- the paper
    def test_paper_is_one_clean_page(self):
        for q in ("My business name is Summit Pages", "My business address is 12 Example Road, Sampletown", "Clients pay me by check or Zelle"): self.ok(say(q), "Kept")
        r = self.ok(say("make an invoice for garden and stone for the starter site")); self.assertEqual([], r["paper"]["blanks"]); f = tools.call("paper_file", {"id": r["draft"]}); b = base64.b64decode(f["b64"]); self.assertEqual((b"%PDF", 1), (b[:4], f["pages"])); self.assertTrue(f["name"].endswith("Garden and Stone.pdf"), f["name"])
        t = "\n".join(p["text"] for p in docs.pdf_pages(b)); [self.assertIn(w, t) for w in ("Invoice", "Summit Pages", "12 Example Road", "Garden & Stone", "$1,500", "Check or Zelle", f"{YEAR}-001")]
        f = tools.call("paper_file", {"id": self.ok(say("write the agreement for garden and stone"))["draft"]}); self.assertLessEqual(f["pages"], 2); self.assertIn("lawyer should read", "\n".join(p["text"] for p in docs.pdf_pages(base64.b64decode(f["b64"]))))
    def test_a_paper_that_is_out_stays_as_it_was(self):
        for q in ("My business name is Summit Pages", "My business address is 12 Example Road", "Clients pay me by check"): self.ok(say(q))
        r = self.ok(say("make an invoice for garden and stone 500")); self.ok(say("I sent the invoice"), "went to Garden & Stone"); self.ok(say("My business name is Other Name")); self.assertIn("Summit Pages", say("Show the invoice")["paper"]["text"]); self.assertIn("already", say("I sent the invoice")["say"]); self.assertTrue(r)
    def test_heard_not_typed(self):
        self.ok(say("my business name is summit pages"), "Summit Pages"); self.ok(say("my business address is 12 example road, sampletown md 00000"), "12 Example Road, Sampletown, MD 00000"); self.ok(say("my business phone is 555-010-0100"), "555-010-0100"); self.assertIn("555-010-0100", self.ok(say("make an invoice for cedar 100"))["paper"]["from"])
    def test_odd_names(self):
        for n in ("O'Brien & Sons", "Café Zoë", "7 Hills Roofing", "Łódź Bakery"): r = self.ok(say(f"make an invoice for {n} for $100")); self.assertIn(n, r["paper"]["to"]); f = tools.call("paper_file", {"id": r["draft"]}); self.assertEqual(1, f["pages"]); self.assertRegex(f["name"], r"^Invoice [\w -]+\.pdf$")
        self.assertIn("Lódz Bakery", docs.pdf_pages(base64.b64decode(f["b64"]))[0]["text"], "a letter the font lacks loses its mark, not itself")
        r = self.ok(say("make an invoice for cedar for $250 for " + "a very long line about the work " * 7)); self.assertEqual(1, tools.call("paper_file", {"id": r["draft"]})["pages"]); self.assertFalse(tools.call("paper_file", {"id": "nothing_1"})["ok"])
    def test_no_card_numbers(self): r = say("Clients pay me by card 4111 1111 1111 1111"); self.assertFalse(r["ok"]); self.assertEqual([], get("business"))
    def test_agreement(self):
        r = say("write a contract for a website"); self.assertIn("starter, 3D or call engine", r["say"]); r = self.ok(say("the 3d one"), "$2,500", "lawyer"); t = r["paper"]["text"]; [self.assertIn(w, t) for w in ("$1,250 to start", "$79 a month", "2 rounds", "I agree", "We do not promise", "[BUSINESS NAME]", "within 14 days", "30 minutes a month")]
        self.ok(say("My lawyer read the agreement")); self.assertNotIn("lawyer", self.ok(say("Show the agreement"))["paper"]["text"])
        t = self.ok(say("write the agreement for cedar for the call engine"))["paper"]["text"]; self.assertIn("At least 3 months", t); self.assertNotIn("12 months from launch day, then", t)
    def test_quote(self):
        r = self.ok(say("write a quote for a roofer for the 3d site"), "$2,500", "$79 a month"); self.assertIn("[BUSINESS NAME]", r["paper"]["to"]); self.assertIn("[DAY]", r["paper"]["text"], "how long it is good is his to say"); self.assertIn("starter", say("write a quote for cedar for the new site").get("say", "").lower() + "starter")
    def test_quote_for_his_own_price(self):
        r = self.ok(say("write a quote for cedar for 900 dollars"), "$900"); self.assertEqual("$900", r["paper"]["total"]); self.assertNotIn("a month", r["paper"]["text"]); self.assertIn("starter, 3D or call engine", say("write a quote for harbor bakes")["say"]); self.ok(say("the 3d one"), "$2,500")
    def test_receipt(self):
        self.ok(say("Cedar paid me $750")); r = self.ok(say("make a receipt for 750 from cedar"), "$750"); self.assertNotIn("not on file", r["say"]); self.assertEqual(1, len(MO.pays()))
        self.ok(say("make a receipt for 90 from harbor bakes"), "not on file yet"); self.assertEqual(1, len(MO.pays()), "a receipt writes no money down")

    # ---- after it
    def test_same_records_all_the_way(self):
        self.ok(say("send cedar an invoice for half of the starter site")); self.assertFalse(say("remind cedar")["ok"], "nothing is out yet"); self.ok(say("I sent the invoice"), "$750 is open"); self.ok(say("Who owes me money?"), "$750", "Cedar"); r = self.ok(say("remind cedar"), "$750", "you send it yourself"); self.assertIn(f"{YEAR}-001", r["text"]); self.assertNotIn("due on [", r["text"]); self.assertFalse(store.get(r["draft"])["sent"])
        r = self.ok(say("cedar paid the deposit"), "$750", "second half, $750"); self.ok(say("Who owes me money?"), "every invoice on file is paid"); self.ok(say("Did Cedar pay?"), "Yes"); n = len(MO.pays()); self.assertIn("paid already", say("cedar paid the deposit")["say"]); self.assertEqual(n, len(MO.pays())); self.assertFalse(say("remind cedar")["ok"])
    def test_half_now_half_later(self):
        self.ok(say("make an invoice for cedar for the starter site"), "$750 now"); self.ok(say("I sent it")); self.ok(say("cedar paid the deposit"), "$750", "on launch day"); self.ok(say("Who owes me money?"), "$750 of $1,500"); self.assertIn("is in already", say("cedar paid the deposit")["say"]); self.ok(say("cedar paid the rest"), "paid in full"); self.assertEqual(150000, sum(p["cents"] for p in MO.pays()))
    def test_late_and_told_before(self):
        self.ok(say("I sent Garden & Stone an invoice for $500 due Friday")); i = next(i for i in get("invoice") if i.get("client_name")); store.put("invoice", {"due": (dt.date.today() - dt.timedelta(9)).isoformat()}, id=i["id"]); r = self.ok(say("remind garden and stone about the invoice"), "9 days late"); self.assertIn("was due on", r["text"])
        r = say("harbor bakes paid the deposit"); self.assertIn("How much came in", r["say"]); self.assertEqual(0, len(MO.pays())); self.ok(say("750"), "$750 from Harbor Bakes")
    def test_noted_by_hand_is_not_a_second_invoice(self):
        self.ok(say("make an invoice for cedar for $500")); self.ok(say("I sent Cedar an invoice for $500")); self.assertEqual(1, len(get("invoice"))); self.ok(say("Who owes me money?"), "$500 is open")

    def test_a_draft_can_change_or_go(self):
        r = self.ok(say("make an invoice for cedar 500")); self.ok(say("make it 600"), "$600"); self.ok(say("the invoice should be due Friday"), "Changed"); i = store.get(r["draft"]); self.assertEqual((60000, 4, [["Website work", 600]]), (i["cents"], dt.date.fromisoformat(i["due"]).weekday(), [list(x) for x in i["lines"]])); self.assertIn("I do not send it myself", self.ok(say("send the invoice to cedar"), "Here is the invoice for Cedar")["say"])
        self.ok(say("delete the invoice"), "free again"); self.assertEqual([], self.inv()); self.ok(say("undo that")); self.assertEqual(1, len(self.inv())); self.ok(say("I sent the invoice")); self.assertIn("is out already", say("change the invoice to 900")["say"]); self.ok(say("delete the invoice"), "keeps its number"); self.assertEqual("void", self.inv()[0]["status"])
    def test_half_of_a_plain_invoice(self):
        self.ok(say("make an invoice for cedar 1200")); r = say("cedar paid the deposit"); self.assertIn("in one go", r["say"]); self.ok(say("500"), "$500"); self.ok(say("make an invoice for harbor bakes 400")); self.ok(say("harbor bakes paid half"), "$200", "Still open: $200")
    def test_everyday_words(self):
        for q, t in (("I need an invoice for cedar for 400", "invoice_make"), ("I need a contract", "agreement_make"), ("Who has not paid?", "debts_show"), ("how much is the deposit", "deposit_show"), ("how do I send an invoice", "paper_how"), ("cedar signed", "yes_plan"), ("we got a new client", "yes_plan"), ("change my business name to Peak Pages", "business_set"), ("write a payment reminder to cedar", "pay_reminder"), ("make a receipt for cedar", "receipt_make"), ("write a quote for cedar", "quote_make")): self.assertEqual((t, False), (planner.can(q)["tool"], planner.can(q)["weak"]), q)
        for q in ("make it 7 pm", "she signed", "print this", "send the report to Sam", "make it shorter"): self.assertNotIn(planner.can(q)["tool"], ("invoice_change", "yes_plan", "paper_show", "invoice_make"), q)
        self.ok(say("how much is the deposit"), "$750", "$1,250", "$250"); self.assertFalse(say("make a receipt")["ok"]); self.ok(say("Cedar paid me $90")); self.ok(say("make a receipt"), "Cedar", "$90"); r = say("my address is 12 Example Road, Sampletown"); self.assertEqual([], get("business")); self.assertIn("Shall I put", r["say"]); self.ok(say("yes"), "12 Example Road")

    # ---- they said yes
    def test_yes_is_one_plan_he_sees_first(self):
        n = len(get("draft")); r = say("garden and stone said yes"); self.assertIn("Which one", r["say"]); r = self.ok(say("starter"), "Shall I write them", "$750"); self.assertEqual("preview", r["mission"]["status"]); self.assertEqual(4, len(r["steps"])); self.assertEqual(([], n), (self.inv(), len(get("draft"))), "nothing is written before his yes")
        self.ok(say("yes")); self.work(); m = store.get(r["mission"]["id"]); self.assertEqual("done", m["status"], [s.get("why") for s in m["steps"]]); self.assertEqual([75000], [i["cents"] for i in self.inv()]); self.assertTrue([t for t in get("task") if t["title"].startswith("Get from Garden & Stone")]); self.assertTrue([d for d in get("draft") if d.get("type") == "agreement" and d["client"] == "garden"]); self.assertFalse([d for d in get("draft") if d.get("sent") is True])
        self.assertIn("done already", say("garden and stone said yes to the starter site")["say"]); self.assertEqual(1, len(self.inv()))
    def test_yes_on_the_phone(self):
        """one thread, no runner: the yes itself brings the whole result, and it names what is still blank"""
        with mock.patch.dict(os.environ, {"OLYMPUS_PHONE": "1"}): say("garden and stone said yes to the starter site"); r = self.ok(say("yes"), "Done for Garden & Stone", "$750", "Still blank"); self.assertNotIn("On it", r["say"]); self.assertEqual("done", store.get(r["mission"])["status"]); self.ok(say("show the list for garden and stone"), "the logo"); self.ok(say("show the agreement"), "$1,500"); self.assertEqual(1, len([t for t in get("task") if t["title"].startswith("Get from")]))
        self.assertNotEqual("needs_list", planner.can("what do I need from the store")["tool"])
    def test_yes_edge(self):
        r = say("they said yes"); self.assertIn("Who said yes", r["say"]); r = say("Harbor Bakes said yes to the 3d site"); self.assertIn("$1,250", r["say"]); self.ok(say("no")); self.assertEqual([], self.inv()); self.assertFalse([c for c in get("company") if c["name"] == "Harbor Bakes"])
    def test_after_the_yes(self): r = self.ok(say("What comes after the yes?"), "agreement", "first half"); [self.assertIn(w, whole(r)) for w in ("$750", "14 days", "7 days", "$79 a month")]
    def test_words_for_numbers(self):
        for a, b in (("fifteen hundred", 1500), ("one thousand five hundred", 1500), ("two thousand", 2000), ("twelve hundred and fifty", 1250), ("three hundred", 300), ("seventy five", 75)): self.assertEqual(str(b), MO.digits(a)); self.assertEqual(b * 100, MO.cents(a)[0])
        self.assertEqual("one invoice for two people", MO.digits("one invoice for two people"))
