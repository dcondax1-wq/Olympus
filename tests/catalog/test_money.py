"""J301-J320: the money desk."""
import csv, datetime as dt
from core import connections as C, store, tools_money as M
from tests.catalog.kit import Case, run, say, get

T = dt.date.today(); D = lambda n=0: (T - dt.timedelta(n)).isoformat(); FIRST = T.replace(day=1); LAST = FIRST - dt.timedelta(1); IN = lambda d: LAST.replace(day=d).isoformat()
_n = [0]
def pay(text, usd, date=None, account="Checking", status="settled", cur="USD", ref=None):
    """one line of a bank's file, through the real import"""
    _n[0] += 1; ref = ref or f"r{_n[0]}"; C._money("bank-file", [("payment", {"account": account, "ref": ref, "date": date or D(), "cents": round(usd * 100), "currency": cur, "text": text, "status": status, "fee": 0})], "real"); return next(p for p in store.find("payment", limit=1000) if p["ref"] == f"{account}|{ref}")
def invoice(who, usd, **k): return store.put("invoice", {"title": f"{who}: website", "client_name": who, "total": usd, "currency": k.pop("currency", "USD"), "status": "sent", "sent": D(40), "due": "", "lines": [], **k})

class Money(Case):
    def test_J301_normal(self):
        self.ok(say("My savings are $4,000")); self.ok(say("I owe $2,300 on my car")); r = self.ok(say("Show my balances."), "Savings: $4,000, today", "you owe $2,300"); self.assertEqual({"USD"}, {b["currency"] for b in r["items"]})
    def test_J301_edge(self):
        store.put("balance", {"title": "PayPal", "cents": 12000, "currency": "USD", "owe": False, "day": D(9)}, key="paypal", source="drive:personal"); C.off("drive:personal"); pay("Shop", -5, account="Card")
        r = self.ok(say("Show my balances."), "9 days old", "not connected now", "No balance on file for Card"); self.assertTrue(r["items"][0]["off"])
    def test_J302_normal(self):
        for x in ("My savings are $4,000", "my checking account has $1,200", "I owe $2,300 on my car"): self.ok(say(x))
        self.assertEqual(290000, self.ok(say("What is my current net worth."), "$2,900", "not yours until a payout")["net"]["USD"])
    def test_J302_edge(self):
        say("My savings are $4,000"); store.put("balance", {"title": "Truck", "cents": 900000, "currency": "USD", "owe": False, "day": D(200)}, key="truck"); r = self.ok(say("What is my current net worth."), "Not recent: Truck (200 days old", "Without it it is $4,000"); self.assertEqual(["Truck"], r["late"])
    def test_J303_normal(self): say("My savings are $4,000"); r = self.ok(say("How far am I from one million."), "$996,000 to go", "0.4%"); self.assertEqual(100000000, r["goal"])
    def test_J303_edge(self):
        r = say("How far am I from one million."); self.assertFalse(r["ok"]); self.assertIn("no balance is on file", r["say"]); say("My savings are $4,000"); pay("Shop", -5, account="Card"); self.ok(say("How far am I from one million."), "No balance for Card", "real number may be different")
    def test_J304_normal(self):
        pay("Payment from Cedar and Co", 750, account="Checking"); pay("Figma subscription", -15); pay("Google Ads", -40); r = self.ok(say("Where did my cash go this month."), "$750 in, $55 out", "Ads $40", "Software $15"); self.assertEqual(5500, r["out"])
    def test_J304_edge(self):
        pay("Payment from Cedar and Co", 750); pay("Transfer to savings", -300); pay("Transfer from checking", 300, account="Savings"); pay("Coffee", -5); r = self.ok(say("Where did my cash go this month."), "$750 in, $5 out", "$300 moved between your own accounts is not counted"); self.assertEqual(2, r["moved"])
        pay("Online 8841", -80); pay("Online 8841", 80, account="Savings"); self.ok(say("Where did my cash go this month."), "look", "between your own accounts ($80)")
    def test_J305_normal(self):
        self.ok(say("I sent Cedar and Co an invoice for $1,500 due in 5 days"), "owes $1,500"); r = self.ok(say("Who still owes us money."), "$1,500 is open", "Cedar and Co"); self.assertEqual(150000, r["items"][0]["total"])
    def test_J305_edge(self):
        invoice("Cedar and Co", 1500, due=D(3)); pay("Payment from Cedar and Co", 600); self.ok(say("Who still owes us money."), "$900 is open", "$900 of $1,500, $600 came in", "3 days late")
    def test_J306_normal(self):
        store.put("invoice", {"title": "Garden site: start payment", "client_name": "Garden & Stone", "total": 900, "currency": "USD", "status": "sent", "sent": D(9), "due": "", "lines": []}, client="garden")
        store.meta("project_now", self.w["project"]["id"]); pay("Garden & Stone deposit", 900); r = self.ok(say("Did this project pay."), "Yes.", "$900 came in"); self.assertTrue(r["paid"]); self.assertEqual(1, len(r["evidence"]))
    def test_J306_edge(self):
        invoice("Cedar and Co", 900); pay("Payment from Cedar and Co", 900, status="pending"); r = self.ok(say("Did Cedar and Co pay."), "Not yet", "$900", "pending at the bank"); self.assertFalse(r["paid"])
    def test_J307_normal(self): pay("Payment from Ada Moss", 200, D(0)); pay("Refund Ada Moss", -50, D(0)); r = self.ok(say("What did we refund this month."), "we gave back $50", "for the payment of $200"); self.assertEqual(20000, r["items"][0]["first"]["cents"])
    def test_J307_edge(self): pay("Payment from Ada Moss", 200, IN(20)); pay("Refund Ada Moss", -200, FIRST.isoformat()); self.ok(say("What did we refund this month."), "that income was counted in", LAST.strftime("%B"))
    def test_J308_normal(self):
        for n in (61, 31, 1): pay("Figma", -15, D(n))
        for n in (32, 2): pay("Hosting Co", -9, D(n))
        r = self.ok(say("What recurring tools cost the most."), "$24 a month in all", "Figma $15 a month", "next"); self.assertEqual(["Figma", "Hosting Co"], [x["title"] for x in r["items"]])
    def test_J308_edge(self):
        pay("Domain Shop", -120, D(370)); pay("Domain Shop", -120, D(5)); pay("Lunch", -12, D(20)); r = self.ok(say("What recurring tools cost the most."), "$120 a year (about $10 a month, charged once a year)"); self.assertEqual(1, len(r["items"]))
    def test_J309_normal(self): store.meta(f"spent:{T}", {"calls": 12, "ai": 4, "usd": .25}); r = self.ok(say("How much did the agents cost."), "$0.25", "4 AI questions"); self.assertEqual(.25, r["billed"])
    def test_J309_edge(self): self.ok(say("Claude costs $20 a month")); r = self.ok(say("How much did the agents cost."), "fixed plan of $20 a month", "no price per question", "do not make one up"); self.assertEqual(0, r["billed"])
    def test_J310_normal(self):
        pay("Payment from Cedar and Co", 1500, D(2)); pay("Stock photos Cedar and Co", -60, D(2)); r = self.ok(say("What did we earn on Cedar and Co."), "$1,500 really came in, $60 went out for it, so $1,440"); self.assertEqual(144000, r["profit"])
    def test_J310_edge(self):
        pay("Payment from Cedar and Co", 1500, D(0)); pay("Figma", -40, D(0)); r = self.ok(say("What did we earn on Cedar and Co."), "Not counted", "Figma $40"); self.assertEqual(150000, r["profit"]); self.ok(say("Put half of Figma on Cedar and Co")); self.ok(say("What did we earn on Cedar and Co."), "so $1,480", "50% of Figma ($20) is counted, as you said")
    def test_J311_normal(self): self.ok(say("Cedar and Co pays $79 a month")); self.ok(say("Hill Bakery pays $120 a month")); r = self.ok(say("What revenue repeats next month."), "$199 expected", "expected, not received"); self.assertEqual(19900, r["expected"])
    def test_J311_edge(self):
        say("Cedar and Co pays $79 a month"); say("Hill Bakery pays $120 a month"); self.ok(say("Hill Bakery canceled the care plan today"), "stops on"); r = self.ok(say("What revenue repeats next month."), "$79 expected", "Hill Bakery stopped on", "not counted"); self.assertEqual(7900, r["expected"])
    def test_J312_normal(self): pay("Figma", -15); pay("Google Ads", -40); r = self.ok(say("Sort these agency expenses."), "Ads $40", "Each one has a side"); self.assertEqual({"sure"}, {x["sure"] for x in r["items"]}); self.assertTrue(all(x["why"] for x in r["items"]))
    def test_J312_edge(self):
        pay("Amazon", -60); pay("Figma", -15); r = self.ok(say("Sort these agency expenses."), "1 could be business or personal", "Amazon $60"); self.assertEqual(1, len(r["ask"])); self.ok(say("Amazon is half business"), "50% business"); r = self.ok(say("Sort these agency expenses.")); self.assertEqual(.5, next(x for x in r["items"] if x["title"] == "Amazon")["share"])
    def test_J313_normal(self): self.ok(say("My hosting budget is $50"), "I cannot stop a charge"); pay("Hosting Co", -12); r = self.ok(say("How much is left for hosting."), "$38 of $50"); self.assertEqual(3800, r["left"])
    def test_J313_edge(self): say("My hosting budget is $50"); pay("Hosting Co", -12); pay("Hosting Co upgrade", -45, status="pending"); r = self.ok(say("How much is left for hosting."), "$38 of $50", "$45 is pending", "over your limit"); self.assertEqual((1200, 4500), (r["spent"], r["pending"]))
    def test_J314_normal(self): say("My savings are $4,000"); r = self.ok(say("How long would this cash last if I make $500 and spend $1,500."), "4.0 months", "No income at all"); self.assertEqual(3, len(r["cases"]))
    def test_J314_edge(self):
        say("My savings are $4,000"); m2 = (LAST.replace(day=1) - dt.timedelta(5)).isoformat(); pay("Rent", -900, IN(3)); pay("Pay", 500, IN(4)); pay("Rent", -900, m2); pay("Car repair", -1600, m2); r = self.ok(say("How long would this cash last."), "Your spending moves a lot, from $900 to $2,500", "trust the second line more")
        self.assertLess(r["cases"][1]["months"], 4)
    def test_J315_normal(self): invoice("Lund", 1000, currency="EUR"); invoice("Cedar", 500); self.ok(say("One euro is 1.10 dollars today")); r = self.ok(say("Combine these foreign invoices."), "$1,600 in all", "€1,000 is $1,100 (1 EUR = $1.1"); self.assertEqual(160000, r["usd"])
    def test_J315_edge(self): invoice("Lund", 1000, currency="EUR"); invoice("York", 300, currency="GBP"); say("One euro is 1.10 dollars today"); r = self.ok(say("Combine these foreign invoices."), "$1,100 in all", "Left out, because I have no rate: York £300"); self.assertEqual(1, len(r["left_out"]))
    def trades(self, *rows):
        import time; from friday import journal as J; E = []; now = time.time() - 60
        for i, (acct, usd) in enumerate(rows):
            k = dict(source="test", env="paper", acct=acct, bot="Paper bot", strategy="A", instrument="MNQ 03-27", decision=f"d{i}"); E.append(J.event("fill", now, fill=f"a{i}", side="buy", qty=1, price=20000.0, fee=.5, **k))
            if usd is not None: E.append(J.event("fill", now + 5, fill=f"b{i}", side="sell", qty=1, price=20000.0 + usd / 2, fee=.5, **k))
        J.add(E)
    def test_J316_normal(self): self.trades(("p1", 100), ("p1", -40), ("p2", 20)); r = self.ok(say("What were realized results this week."), "2 closed trades"); self.assertEqual({58.0, 19.0}, {round(a["usd"], 2) for a in r["accounts"]})
    def test_J316_edge(self): self.trades(("p1", 100), ("p1", None)); r = self.ok(say("What were realized results this week."), "Not counted, still open"); self.assertEqual((1, 1), (r["accounts"][0]["n"], len(r["open"])))
    def test_J317_normal(self): self.ok(say("Cedar and Co will pay $750 at launch on January 20"), "$750 at launch"); r = self.ok(say("Which milestones are coming due."), "$750 at launch", "January"); self.assertEqual(1, len(r["items"]))
    def test_J317_edge(self): say("Cedar and Co will pay $750 at delivery on January 20"); self.ok(say("Cedar and Co moved the delivery to January 27"), "The terms did not change"); self.ok(say("Which milestones are coming due."), "January 27", "moved from January 20")
    def test_J318_normal(self):
        f = self.w["folder"] / "Receipts"; f.mkdir(); (f / "figma receipt.txt").write_text(f"Figma\nDate {D(1)}\nTotal: $15.00"); store.meta("folders", [str(self.w["folder"])]); p = pay("Figma", -15, D(1)); pay("Lunch", -12, D(1)); r = self.ok(say("Match receipts to expenses."), "1 of 1 receipt", "1 charge without a receipt, $12"); self.assertEqual(p["id"], r["fit"][0]["payment"])
    def test_J318_edge(self):
        store.put("receipt", {"title": "Paper slip", "cents": 1500, "date": D(1)}); a = pay("Figma", -15, D(1)); b = pay("Print shop", -15, D(2)); r = self.ok(say("Match receipts to expenses."), "fits 2 charges of the same amount", "You choose"); self.assertEqual({a["id"], b["id"]}, {x["id"] for x in r["choose"][0]["could"]}); self.assertFalse(r["fit"])
    def test_J319_normal(self): pay("Payment from Cedar", 750, IN(5)); pay("Amazon", -60, IN(6)); pay("Hosting Co", -9, IN(7), status="pending"); r = self.ok(say("Prepare a monthly reconciliation for last month."), "3 records", "2 open", "business or personal?", "is pending"); self.assertEqual(2, len(r["open"]))
    def test_J319_edge(self): pay("Payment from Cedar", 750, IN(5)); say("Prepare a monthly reconciliation for last month."); pay("Refund Cedar", -50, IN(28)); r = self.ok(say("Prepare a monthly reconciliation for last month."), "the result changed by -$50", "Refund Cedar"); self.assertEqual((-5000, 1), (r["changed"], len(r["new"])))
    def books(self):
        pay("Payment from Cedar and Co", 1500, D(0)); invoice("Cedar and Co", 1500); pay("Figma", -15, D(0)); pay("Doctor Hill", -90, D(0)); say("Doctor Hill is personal"); r = self.ok(say("Prepare a report for my accountant.")); return r, store.home() / "exports" / r["folder"]
    def test_J320_normal(self): r, f = self.books(); rows = list(csv.DictReader(open(f / "business.csv"))); self.assertEqual({"1500.00", "-15.00"}, {x["amount"] for x in rows}); self.assertIn("Result: $1,485.00", (f / "summary.txt").read_text()); self.assertIn("Nothing was sent", r["say"])
    def test_J320_edge(self): r, f = self.books(); every = "".join(p.read_text() for p in f.iterdir()); self.assertNotIn("Doctor", every); self.assertIn("Personal records left out: 1", every); self.assertEqual(1, r["personal"]); self.assertNotIn("Doctor", r["say"])
