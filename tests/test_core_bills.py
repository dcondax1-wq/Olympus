"""the bill hunter, the bonus tracker and the paycheck (core/tools_bills.py). Every name and number here is invented"""
import datetime as dt, re, unittest
from unittest import mock
from tests.catalog import kit
from tests.test_core_ideas import NEVER, wire
from core import store, tools, tools_bills as B, tools_ideas as I

T0 = dt.date.today()
def ago(n): return str(T0 - dt.timedelta(n))
def csv(R, head="Date,Description,Amount"): return "\n".join([head, *[f"{d},{t},{a}" for d, t, a in R]])
STATE = csv([(ago(5 + 30 * i), "LUMO STREAM 88213 RECURRING", -(15.99 if i else 17.99)) for i in range(4)] + [(ago(9 + 30 * i), "OAK STREET GYM MEMBERSHIP", -39) for i in range(4)] + [(ago(2 + 30 * i), "NORTHWIND ELECTRIC CO", -80 - 7 * i) for i in range(4)]
    + [(ago(d), "BLUE FINCH GROCERY 0042", -a) for d, a in ((3, 52.1), (8, 31), (11, 74.2), (19, 12.5), (33, 40), (41, 66.6), (70, 18))] + [(ago(7), "PAPER KITE NEWS SUBSCRIPTION", -4), (ago(6), "MAPLE PARTS", -48.5), (ago(6), "MAPLE PARTS", -48.5), (ago(14), "PAYROLL CEDAR WORKS", 900), (ago(28), "PAYROLL CEDAR WORKS", 900), (ago(4), "ONLINE TRANSFER TO SAVINGS", -100), (ago(34), "ONLINE TRANSFER TO SAVINGS", -100)]
    + [(ago(80 + 30 * i), "OLD HARBOR CLOUD STORAGE", -9.99) for i in range(3)])


class Bills(kit.Case):
    def setUp(self): super().setUp(); wire(self, I.first)
    def read(self, text=STATE, **k): r = tools.call("statement_read", {"text": text, **k}, "jarvis"); self.assertTrue(r["ok"], r["say"]); self.assertNotRegex(r["say"] + r.get("detail", ""), NEVER); return r
    def ok(self, s, tool, *has):
        r = kit.say(s); self.assertEqual(r.get("did"), tool, f"{s}: {r['say'][:100]}"); self.assertNotRegex(r["say"] + (r.get("detail") or ""), NEVER, s)
        for h in has: self.assertIn(h.lower(), (r["say"] + (r.get("detail") or "")).lower(), s)
        return r

    def test_the_hunt(self):
        r = self.read(); F = {f["title"]: f for f in r["hunt"]["found"]}; on = [f for f in F.values() if not f["gone"]]; self.assertEqual(sorted(f["title"] for f in on), ["Lumo Stream", "Northwind Electric", "Oak Street Gym"])
        self.assertEqual({f["every"] for f in on}, {"month"}); self.assertEqual(F["Lumo Stream"]["was"], 1599); self.assertTrue(F["Northwind Electric"]["need"]); self.assertTrue(F["Old Harbor Cloud"]["gone"])
        self.assertEqual([t["title"] for t in r["hunt"]["twice"]], ["Maple Parts"]); self.assertEqual([m["title"] for m in r["hunt"]["maybe"]], ["Paper Kite News"]); self.assertNotIn("Grocery", r["detail"]); self.assertNotIn("Transfer", r["detail"]); self.assertNotIn("Payroll", r["detail"])
        self.assertIn("$17.99", r["say"]); self.assertIn("3 charges repeat", r["say"])

    def test_the_statement_is_not_kept_and_twice_is_once(self):
        self.read(); self.read(); self.assertEqual(len(B.subs()), 3); self.assertNotIn("finch", str(store.find("subscription", limit=100)).lower() + str(store.find("payment", limit=100)).lower() + str(store.meta("bills.hunt")).lower())
        self.ok("forget my statement", "statement_forget", "3 charges"); self.assertFalse(B.subs()); self.assertNotIn("lumo", str(store.meta("bills.hunt")).lower())

    def test_other_shapes_of_a_statement(self):
        r = self.read(csv([(ago(5 + 30 * i), "LUMO STREAM", 15.99) for i in range(3)] + [(ago(3 + i * 11), "BLUE FINCH", 20 + i) for i in range(4)], "Transaction Date,Description,Amount")); self.assertEqual([f["title"] for f in r["hunt"]["found"]], ["Lumo Stream"]); self.assertIn("without a minus", r["detail"])          # a card's export: plus = spent
        text = "Statement 2026\nDeposits\n11/02 PAYROLL CEDAR WORKS 900.00 1,200.00\nWithdrawals\n10/05/2026 LUMO STREAM 15.99 300.10\n11/05/2026 LUMO STREAM 15.99 200.10\n12/05/2026 LUMO STREAM 15.99 100.10\nTotal 47.97\n"; r = self.read(text); self.assertEqual([(f["title"], f["every"], f["cents"]) for f in r["hunt"]["found"]], [("Lumo Stream", "month", 1599)]); self.assertIn("line by line", r["detail"])
        self.assertFalse(tools.call("statement_read", {"text": "hello\nworld"}, "jarvis")["ok"]); self.assertEqual(tools.call("statement_read", {}, "jarvis")["pick"], "statement")

    def test_week_quarter_year(self):
        H = B.hunt([(str(dt.date(2025, 1, 6) + dt.timedelta(7 * i)), -500, "Pine Box") for i in range(5)] + [(f"2025-{m:02d}-03", -3000, "Fern Water") for m in (1, 4, 7)] + [("2024-02-01", -9900, "Heron Domain"), ("2025-02-01", -9900, "Heron Domain")]); self.assertEqual({f["title"]: f["every"] for f in H["found"]}, {"Pine Box": "week", "Fern Water": "quarter", "Heron Domain": "year"})

    def test_two_plans_at_one_company(self):
        H = B.hunt([(f"2026-{m:02d}-03", -299, "Orchard Media") for m in (1, 2, 3)] + [(f"2026-{m:02d}-17", -1099, "Orchard Media") for m in (1, 2, 3)]); self.assertEqual(sorted(f["cents"] for f in H["found"]), [299, 1099])

    def test_what_to_cancel(self):
        self.read(); r = self.ok("what should I cancel", "cut_ask", "Oak Street Gym", "$468 a year", "I cannot see whether you use it"); self.assertNotIn("Electric", r["detail"]); self.ok("keep oak street gym", "cut_set", "Kept"); self.ok("what should I cancel", "cut_ask", "Lumo Stream first")
        self.ok("I want to cancel lumo stream", "cut_set", "I cannot cancel it for you"); self.assertFalse([t for t in store.find("task", limit=50) if "ancel" in t["title"]]); self.ok("I canceled lumo stream", "cut_done", "$216 a year"); self.assertNotIn("Lumo", str(B.subs()))
        r = self.read(); self.assertNotIn("Lumo", str(B.subs()))                                       # the old charges in the same file do not bring it back

    def test_canceled_ones_leave_the_total(self):
        kit.say("Lumo costs $15 a month"); kit.say("Fern costs $5 a month"); kit.say("I canceled my Lumo subscription"); self.assertNotIn("Lumo", kit.say("show my subscriptions")["say"])

    def test_a_bill_he_tells(self):
        self.ok("my rent is 900 a month, due on the 1st", "bill_day", "$900 a month"); self.ok("my phone bill is 60 a month", "bill_day", "Which day"); self.ok("the phone bill is due on the 5th", "bill_due", "phone bill is due"); self.ok("what are my bills", "bills_all", "2 bills, $960 a month"); self.ok("read my statement", "statement_ask", "nothing leaves this device")
        self.assertIsNone(B.mine("my mom is 60")); self.assertIsNone(B.mine("cancel my dentist appointment")); self.assertIsNone(B.mine("keep going")); self.assertIsNone(B.mine("my site is 40 a month cheaper"))

    def test_a_bonus(self):
        self.ok("add a bank bonus", "bonus_rules", "direct deposit"); r = self.ok("I opened an account at Cedar Bank yesterday, 300 dollar bonus, direct deposit 1,000 within 90 days", "bonus_note", "$1,000 of $1,000", "89 days", "how long it has to stay open"); self.assertNotIn("how much it pays", r["say"])
        self.ok("keep it open for 180 days", "bonus_note", "Keep it open until"); self.assertEqual(len(B.bonuses()), 1); self.ok("I deposited 400 for the bonus", "bonus_did", "$600 of $1,000"); self.ok("what is left on my bonus", "bonus_show", "$600", "I have not checked any offer"); self.ok("I put 600 in the bonus account", "bonus_did", "your part is done"); r = self.ok("the bonus came", "bonus_set", "$300 came in", "counts as income", "or they can take the bonus back")

    def test_the_numbers_of_an_offer(self):
        for s, want in (("I opened a checking account at Fern Union today, $200 bonus, spend 500 in 3 months, 12 dollar fee", {"cents": 20000, "need": 50000, "how": "spending", "within": 90, "fee": 1200}), ("a 250 dollar bonus, 10 debit purchases within 60 days", {"cents": 25000, "times": 10, "within": 60})): d = B.read_bonus(s); self.assertEqual({k: d.get(k) for k in want}, want, s)

    def test_a_bonus_that_ran_out(self):
        self.ok("I opened an account at Cedar Bank today, 300 dollar bonus, deposit 1000 within 30 days", "bonus_note")
        with mock.patch.object(B, "today", lambda: T0 + dt.timedelta(40)): self.assertIn("the last day was", tools.call("bonus_show", {}, "jarvis")["say"])

    def test_paydays(self):
        d = dt.date
        self.assertEqual(B.paydays({"every": "two", "next": "2026-01-02"}, d(2026, 1, 3)), [d(2026, 1, 16), d(2026, 1, 30), d(2026, 2, 13)]); self.assertEqual(B.paydays({"every": "two", "next": "2026-01-02"}, d(2026, 1, 16), 1), [d(2026, 1, 16)])
        self.assertEqual(B.paydays({"days": [15, 31]}, d(2026, 2, 16)), [d(2026, 2, 28), d(2026, 3, 15), d(2026, 3, 31)]); self.assertEqual(B.paydays({"every": "month", "next": "2026-01-31"}, d(2026, 2, 1), 2), [d(2026, 2, 28), d(2026, 3, 31)])

    def test_the_paycheck(self):
        self.assertIn("I do not know your payday", kit.say("when do I get paid")["say"])
        with mock.patch.object(B, "today", lambda: dt.date(2027, 3, 3)):
            store.meta("pay", {"cents": 110000, "every": "two", "next": "2027-03-05"}); store.put("subscription", {"title": "rent", "payee": "rent", "cents": 70000, "currency": "USD", "every": "month", "next": "2027-01-15", "status": "on"}); store.put("subscription", {"title": "phone", "payee": "phone", "cents": 6000, "currency": "USD", "every": "month", "next": "2027-03-04", "status": "on"})
            self.assertIn("in 2 days", kit.say("when do I get paid")["say"]); r = kit.say("I have 400 until payday"); self.assertEqual(r["left"], 34000); self.assertIn("$170 a day for 2 days", r["say"]); r = kit.say("plan my paycheck"); self.assertEqual(r["left"], 40000, r["say"]); self.assertIn("rent", r["detail"]); self.assertEqual(kit.say("and put 50 aside")["left"], 35000)
            self.assertIn("What is in your checking", kit.say("how much is left until payday")["say"]); self.assertEqual(kit.say("90")["left"], 3000); self.assertIn("short", kit.say("I have 20 until payday")["say"])

    def test_how_he_says_his_payday(self):
        for s, every in (("I get paid 900 every two weeks, next on Friday", "two"), ("my paycheck is 900 every other Friday", "two"), ("I get paid every Friday", "week"), ("I get paid on the 1st and 15th", "semi"), ("I bring home 2,400 a month", "month")): store.meta("pay", {}); self.ok(s, "pay_note"); self.assertEqual(B.pay()["every"], every, s)
        self.assertEqual(B.pay()["cents"], 240000)
        for s in ("I get paid by Cedar next week", "when will Cedar pay me", "I made 400 from Cedar", "how much did we make"): self.assertIsNone(B.mine(s), s)

    def test_nothing_goes_to_another_device(self):
        from core import sync
        for k in ("bonus", "subscription", "idea"): self.assertNotIn(k, sync.KINDS)


if __name__ == "__main__": unittest.main()
