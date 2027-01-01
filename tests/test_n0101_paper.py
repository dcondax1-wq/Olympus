"""One deal from the first email to the paid invoice (core/tools_path.py): python -m tests.test_n0101_paper. Every shop is invented, nothing is sent."""
import re, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import context, earn_stop, planner, store, tools, tools_deal as D, tools_path as P
from tests.catalog import kit
say = kit.say
UGLY = re.compile(r"—|!(?=\s|$)|\bNone\b|\{\w*\}|guarantee|our clients|other clients|my clients", re.I)


class Path_(kit.Case):
    def go(self, said, tool, *want):
        r = say(said); t = f"{r.get('say')}\n{r.get('detail') or ''}"; self.assertEqual(tool, r.get("did") or r.get("tool"), (said, t)); self.assertIsNone(UGLY.search(t), t)
        for w in want: (self.assertNotRegex if w[0] == "~" else self.assertRegex)(t, re.compile(w.lstrip("~"), re.I))
        self.assertFalse(any(d.get("sent") for d in store.find("draft", limit=500) if d.get("status") == "draft")); return r
    def me(self): [say(t) for t in ("I sign my emails as Sam", "my business name is Bright Pine Web", "my mailing address is PO Box 12, Rivertown, NY 10001")]
    def out(self, name="Pine Street Plumbing"): self.me(); self.go(f"write the first email to {name}, there is no phone number on their page", "deal_email"); return self.go("i sent it", "deal_sent", "follow-up is")

    def test_blanks_first(self):
        r = self.go("write the first email to Lucky Dog Grooming", "deal_email", "what did you see"); self.assertTrue(r["letter"]["saw"]); self.assertEqual([], r["apps"])
        self.go("their site is ugly", "deal_saw", "able to check"); r = self.go("theres no phone number on their page", "deal_saw", "There is no phone number on your page", r"\[YOUR MAILING ADDRESS\]"); self.assertEqual([], r["apps"]); self.assertEqual(3, len(r["letter"]["blank"]))
        r = [say(t) for t in ("I sign my emails as Sam", "my business name is Bright Pine Web", "my mailing address is PO Box 12, Rivertown, NY 10001")][-1]
        self.assertEqual([], r["letter"]["blank"]); self.assertTrue(r["apps"][0]["href"].startswith("mailto:")); self.assertRegex(r["letter"]["text"], r"Sam\nBright Pine Web\nPO Box 12, Rivertown, NY 10001\n\nIf you do not want emails")
        self.assertEqual("mail", r["visual"]["kind"]); self.assertEqual([], r["visual"]["data"]["missing"])

    def test_the_words_change(self):
        self.me(); self.go("write the first email to Pine Street Plumbing, their menu does not open on a phone", "deal_email"); a = self.go("shorter", "deal_change", "no thanks", "PO Box 12"); self.assertLess(len(a["copy"]), 420); self.go("make it warmer", "deal_change", "hope your day"); self.go("add that I live nearby", "deal_change", "live nearby")
        self.go("send it", "deal_show", "never send"); self.assertEqual("ready", P.step("Pine Street Plumbing"))

    def test_the_whole_way(self):
        self.out(); b = D.price("starter"); self.go("they asked how much", "deal_price", re.escape(D.num(b["setup"])), re.escape(D.num(b["monthly"]))); self.go("sent", "deal_sent"); self.go("they said its too expensive", "deal_dear", "nothing at the start"); self.go("they want to think about it until friday", "deal_maybe", "take your time")
        r = self.go("write the proposal", "proposal_make", "What you get", "How you pay"); self.assertEqual("paper", r["visual"]["kind"]); self.go("i sent the proposal", "deal_sent"); self.go("they said yes", "deal_yes", "shall i write"); kit.say("yes"); [kit.wait() for _ in range(1) if hasattr(kit, "wait")]

    def test_money_is_never_booked_twice(self):
        self.out(); D.tools_path = P; r = tools.call("invoice_make", {"who": "Pine Street Plumbing", "what": "first half of the starter site"}, "jarvis"); self.assertTrue(r["ok"], r); self.go("i sent it", "deal_sent" if (planner.can("i sent it").get("tool") == "deal_sent") else "invoice_sent", r"\$750")
        from core import tools_money as MO
        say("pine street plumbing paid the deposit"); n = len(MO.pays()); self.assertEqual(1, n); self.assertIn("already", say("pine street plumbing paid the deposit")["say"]); self.assertEqual(n, len(MO.pays())); self.go("where are we with pine street plumbing", "deal_where", "paid \\$750", "second half")
        say("they paid the rest"); self.assertEqual(150000, sum(p["cents"] for p in MO.pays())); self.assertEqual("paid", P.step("Pine Street Plumbing")); self.go("thank them", "deal_thanks", "one name"); self.go("i sent it", "deal_sent"); self.go("show my deals", "deal_board", "nothing is open")

    def test_loose_words(self):
        self.out(); self.go("pine street wrote back: how much?", "deal_price", "answer to Pine Street Plumbing"); store.meta("deal.now", {"name": "Pine Street Plumbing", "at": store.meta("deal.now")["at"]}); self.go("ok i sent them the price", "deal_sent", "stays quiet"); self.go("they're in", "deal_yes", "well done")

    def test_follow_ups_end(self):
        self.out(); self.go("they never answered", "deal_follow", "best sent"); self.go("sent", "deal_sent", "one more"); self.go("they still didnt answer", "deal_follow", "last note"); self.go("sent", "deal_sent", "last one"); self.assertEqual("quiet", P.step("Pine Street Plumbing")); self.go("write the follow-up for Pine Street Plumbing", "deal_follow", "no more to")

    def test_one_line_for_every_deal(self):
        self.out(); self.out("Lucky Dog Grooming"); r = self.go("show my deals", "deal_board", "2 open", r"\$3,000"); self.assertEqual(2, len(r["visual"]["data"]["items"])); self.go("how much money is open", "deal_money", "no invoice is open"); self.go("lucky dog grooming said no", "deal_no", "no follow-up"); self.go("write the follow-up for lucky dog grooming", "deal_follow", "leave it there"); self.go("show my deals", "deal_board", "1 open")

    def test_never_contact(self):
        say("never contact Copper Kettle Diner"); self.assertTrue(earn_stop.said("Copper Kettle Diner"))
        for t in ("add Copper Kettle Diner as a client", "new client Copper Kettle Diner", "add a client called Copper Kettle Diner"): self.go(t, "deal_refused", "no. you said never"); self.assertEqual([], [c for c in store.find("contact", scope="real") + store.find("company", scope="real") if "Copper" in str(c.get("name") or c.get("title"))])
        self.go("write the first email to Copper Kettle Diner", "work_say", "write nothing")

    def test_practice_has_levels(self):
        for t, n in (("practice a sales call with me", 2), ("be a tough customer", 3), ("practice a sales call with an easy customer", 1)): self.go(t, "deal_practice", f"level {n} of 3", "~Dana"); say("stop")

    def test_the_rest_of_his_life(self):
        self.out()
        for t in ("write a text to Maya that I am late", "he said yes to the date", "did they say yes", "my email is out of storage", "write a thank you note to grandma", "how much is bitcoin", "where do we stand with the sink", "add milk to my shopping list", "what time is it", "if they say yes what do I do", "she said no to dinner and I am sad", "my boss wants to think about my raise", "write a proposal for a barber who needs a booking page", "write an email to a dentist about their website"):
            h = P.first(t); self.assertIsNone(h, (t, h))
        store.meta("deal.now", {**store.meta("deal.now"), "at": 0}); self.assertIsNone(P.first("she said no")); self.assertIsNone(P.first("he said yes"))


if __name__ == "__main__": unittest.main()
