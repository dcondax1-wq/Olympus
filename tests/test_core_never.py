"""Never contact them again (core/earn_stop.py): a name, an address or a number of anybody, known or not, at once, and it wins over everything later. A client added by name is found in the next sentence. A site for a new name just starts.
Invented shops and 555-01xx numbers.      python3 -m unittest tests.test_core_never"""
import re, unittest
from unittest import mock
from tests.catalog import kit
from core import earn_stop as N, store, tools


class Never(kit.Case):
    def go(self, said, want, no=""):
        r = kit.say(said); t = f"{r.get('say')}\n{r.get('detail') or ''}"; self.assertRegex(t, re.compile(want, re.I), said)
        if no: self.assertNotRegex(t, re.compile(no, re.I), said)
        return r

    def test_somebody_nobody_knows(self):
        for stop, later in (("never contact Copper Kettle Diner", ("write the first email for Copper Kettle Diner", "call Copper Kettle", "draft an email to the Copper Kettle Diner", "remind me to call Copper Kettle Diner tomorrow", "write the proposal for Copper Kettle Diner for $1200", "build a site for Copper Kettle Diner")),
                            ("never contact 555-0177", ("text 555-0177 that the page is ready", "call 410-555-0177")), ("put 410-555-0166 on the do not contact list", ("call (410) 555-0166",)),
                            ("never email info@copperpot.example again", ("write an email to info@copperpot.example", "write an email to anna@copperpot.example")), ("Birch Lane Cafe said don't call me again", ("write the follow-up for Birch Lane Cafe",)), ("don't ever call Mike's Barber Shop", ("call Mikes Barber Shop",))):
            self.go(stop, "off for good")
            for t in later: self.go(t, r"^No\. You said never to contact", "not sent|draft")
        self.go("who is on my do not contact list", "^6 on your")

    def test_it_wins_over_what_comes_later(self):
        self.go("never contact Copper Kettle Diner, 410-555-0177", "with 410-555-0177"); self.go("add Copper Kettle Diner as a client", "client"); self.go("write the proposal for Copper Kettle Diner for $1200", "^No")
        self.go("I emailed Copper Kettle Diner", "that stays"); self.go("which shops do I follow up with today", "", "call copper|write copper")
        for a in ({"name": "Copper Kettle Diner"}, {"name": "The Copper Kettle"}, {"name": "Somebody", "phone": "+1 (410) 555-0177"}): self.assertFalse(tools.call("shop_may", a, "jarvis")["may"], a)
        self.assertTrue(tools.call("shop_may", {"name": "Copper Pot", "phone": "410-555-0178"}, "jarvis")["may"])

    def test_the_tool_itself_takes_anybody(self):
        self.assertIn("never-contact list", tools.call("contact_stop", {"lead": "Sunny Side Diner"}, "jarvis")["say"]); self.assertTrue(N.said("Sunny Side Diner"))
        for x in ("the invoice", "my mom"): self.assertFalse(tools.call("contact_stop", {"lead": x}, "jarvis")["ok"], x)
        from agency.os import leads as L
        tools.call("contact_stop", {"lead": "410-555-0199"}, "jarvis"); self.assertTrue(L.suppressed(phone="(410) 555-0199"))

    def test_the_agency_part_may_fail_the_list_does_not(self):
        from agency.os import leads as L
        with mock.patch.object(L, "suppress", side_effect=OSError("gone")): self.go("never contact info@copperpot.example", "off for good")
        self.assertTrue(N.said(email="info@copperpot.example"))

    def test_who_and_back(self):
        self.go("never contact them again", "^Who"); self.go("Sunny Side Diner", "off for good"); self.go("take Sunny Side Diner off the never contact list", "themselves"); self.go("no", "stays"); self.assertTrue(N.said("Sunny Side Diner"))
        self.go("take Sunny Side Diner off the never contact list", "themselves"); self.go("yes", "off your own list"); self.assertEqual("", N.said("Sunny Side Diner"))
        self.go("I talked to Fern Hill Dental", "noted"); self.go("never contact them again", "Fern Hill Dental is off")

    def test_only_when_he_means_it(self):
        for t in ("don't call the plumber today", "stop texting me", "don't email the invoice", "never text while driving", "don't write a post", "never contact my mom", "don't call Maya until Friday", "never mind", "stop", "don't call me sir", "never contact the invoice", "I called Oak Street Garage and they said don't call me again"): self.assertNotEqual("stop", (N.plan(t) or ("",))[0], t)

    def test_free_mail_is_one_person(self):
        self.go("never email copperpot@gmail.com", "off for good"); self.assertEqual("", N.said(email="anna@gmail.com"))


class NewNames(kit.Case):
    def test_a_client_is_there_in_the_next_sentence(self):
        for n, add in (("Tidewater Plumbing", "add a client called Tidewater Plumbing"), ("Maple Print", "add a new client named Maple Print, with Joe Hart"), ("Lakeside Bikes", "create a client: called Lakeside Bikes")):
            self.assertIn("your client now", kit.say(add)["say"], add); [self.assertIn(f"{n} is active", kit.say(f"{q} {n}")["say"], q) for q in ("where do we stand with", "what do we know about", "tell me about", "what's the status of")]; self.assertIn(f"for {n}", kit.say(f"write the invoice for {n} for the starter site")["say"])

    def test_a_task_never_lands_in_a_text(self):
        kit.say("write a text to Maya that I am late"); r = kit.say("add a task: send the photos"); self.assertEqual("task_add", r.get("did"), r)

    def test_a_site_for_a_new_name_starts(self):
        for t, n in (("build a site for Juniper Cakes", "Juniper Cakes"), ("make a website for my new client Zeta Nine", "Zeta Nine"), ("start a website for a new business called Oat and Rye", "Oat and Rye"), ("Harbor Lane Books needs a website", "Harbor Lane Books"), ("build a site for Fade Theory in Salem", "Fade Theory")):
            r = kit.say(t); self.assertRegex(r["say"], rf"^{n} is new, .*first page for {n} is there.*not online", t); self.assertEqual(1, len(store.find("site", client=re.sub(r'[^a-z]+', '-', n.lower()))), t)
        n = len(store.find("company", limit=100)); kit.say("build a site for Juniper Cakes"); self.assertEqual(n, len(store.find("company", limit=100)))
        self.assertRegex(kit.say("build a site for a barber")["say"], "What is the barber called"); self.assertIn("Low Tide is new", kit.say("Low Tide")["say"])
        for t in ("build a site for the planner", "I need a website", "how do I build a site for a client"): self.assertNotIn("is new", kit.say(t).get("say") or "", t)


if __name__ == "__main__": unittest.main()
