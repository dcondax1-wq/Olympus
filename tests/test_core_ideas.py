"""the idea judge (core/tools_ideas.py): one line, DO, PARK or DROP, an honest number or "I do not know", and silence until Sunday"""
import datetime as dt, re, unittest
from unittest import mock
from tests.catalog import kit
from core import planner, store, tools, tools_ideas as I

NEVER = re.compile(r"[\u2014\u2013!]|undefined|None\b|start_bot|\barm\b|guarantee|you will (?:earn|make)")
def wire(case, first):
    """what the Wire line in planner.route does, for as long as it is not there"""
    old = planner.route
    if "tools_ideas.first" in open(planner.__file__, encoding="utf-8").read(): return
    p = mock.patch.object(planner, "route", lambda agent, text: planner.run(*x, agent) if (x := first(text)) else old(agent, text)); p.start(); case.addCleanup(p.stop)


class Ideas(kit.Case):
    def setUp(self): super().setUp(); wire(self, I.first)
    def judge(self, s, word, *has):
        r = kit.say(s); self.assertEqual(r.get("did"), "idea_judge", f"{s}: {r.get('did')} {r['say'][:90]}"); self.assertTrue(r["say"].startswith(word + ": "), r["say"][:140]); self.assertNotRegex(r["say"] + r["detail"], NEVER, s)
        for h in has: self.assertIn(h, r["say"] + r["detail"], s)
        return r

    def test_any_idea_said_out_loud(self):
        for s, word, has in (("what if I sell stickers on Etsy", "PARK", "What kills it"), ("I have an idea: a car wash subscription app", "PARK", "I do not know"), ("idea: walk dogs", "DROP", "remote only"), ("judge this idea: buy a vending machine", "DROP", "$1,200"), ("is dropshipping worth it", "DROP", "leave it"),
            ("should I start a YouTube channel", "PARK", "1,000 subscribers"), ("what do you think about renting out my camera", "PARK", "I do not know"), ("hey jarvis what about doing notary signing", "DROP", "in person"), ("what if I made websites for dentists", "DO", "first email"), ("should I sell my old guitar", "DO", "First step"),
            ("could we do logos for bakeries", "PARK", "Hours"), ("I'm thinking about launching a dog treat brand", "PARK", "ask five people"), ("is prolific legit", "DO", "$8 an hour"), ("how much can I make with fiverr", "PARK", "$0 to $400"), ("I'm going to sell my car", "PARK", "work"), ("what about an MLM", "DROP", "FTC")): self.judge(s, word, has)

    def test_every_field_of_the_brief_is_in_the_sheet(self):
        d = self.judge("what if I sell templates", "PARK")["detail"]
        for w in ("Could earn:", "From:", "Hours:", "Costs:", "Tried before:", "What kills it:", "What would change my mind:", "start here:"): self.assertIn(w, d)

    def test_a_trade_or_a_bet_is_never_a_do(self):
        for s in ("what if I trade gold, it makes 5000 a month", "should I bet on Kalshi", "what if I sell options", "idea: buy bitcoin and hold it", "what if I trade meme coins", "idea: sell my trading signals", "somebody asked me to pay for it: a forex bot idea"):
            x = I.idea_of(s) or s; self.assertEqual(I.judge(x)["verdict"], "DROP", s)
        self.judge("what if I trade gold", "DROP"); r = kit.say("do it anyway"); self.assertIn("stays off my list", r["say"]); self.assertFalse(I.all_(("do",)))
        for k in I.KINDS:
            if k["id"] in ("kalshi", "options", "evals", "meme", "signals", "trade", "bet", "crypto", "loan", "mlm", "fake"): self.assertEqual(k["verdict"], "DROP", k["id"])

    def test_what_we_tried(self):
        self.assertIn("48 of 48", kit.say("did we already try kalshi")["say"]); self.assertIn("December 28", kit.say("have we tried options")["say"])
        self.assertFalse(I.all_())                                                              # a question writes nothing down

    def test_his_own_numbers_beat_mine(self):
        self.judge("what if I sell candles for 20 dollars", "PARK"); r = kit.say("they cost me 8 each to make, I sell 10 a week and it takes 6 hours a week"); self.assertIn("$520 a month, $20 an hour", r["say"]); self.assertIn("your own numbers, not tested", r["say"])
        r = kit.say("and it takes 40 hours a week"); self.assertIn("DROP", r["say"]); self.assertIn("less than the $8", r["say"])
        self.judge("what if I buy an ice cream machine", "PARK"); r = kit.say("it costs 3000 and brings in 200 a month"); self.assertIn("15 months", r["say"])

    def test_numbers(self):
        for s, want in (("I charge 25 a lesson, 3 lessons a week, 5 hours a week", {"price": 25, "sold": 13, "hours": 5}), ("it costs 3000 to start and brings in 200 a month", {"first": 3000, "gross": 200}), ("sell them for $5, 20 a month, costs me 3 each", {"price": 5, "sold": 20, "unit": 3}), ("I like green", {}), ("in 2027 maybe", {})): self.assertEqual({k: round(v) for k, v in I.numbers(s).items()}, want, s)

    def test_somebody_ready_to_pay_wins(self):
        self.judge("what if I make candles", "PARK"); r = kit.say("my friend offered to pay me for one"); self.assertIn("That changes it. DO", r["say"]); self.judge("my neighbor wants to pay me for a website", "DO")

    def test_a_worn_thing_still_sells(self): self.judge("should I sell my old laptop", "DO"); self.assertIn("parts or repair", kit.say("its from 2019 and the battery is dead")["say"])

    def test_why_and_the_parts(self):
        self.judge("what if I sell stickers on Etsy", "PARK")
        for s, has in (("why", "What kills it"), ("what does it cost", "$0.20"), ("how many hours", "3 a week"), ("what kills it", "audience"), ("what would change your mind", "ten people"), ("did we try it", "Not that I know of")): r = kit.say(s); self.assertEqual(r.get("did"), "idea_why", s); self.assertIn(has.lower(), (r["say"] + (r.get("detail") or "")).lower(), s)

    def test_he_decides(self):
        self.judge("idea: walk dogs", "DROP"); self.assertIn("Then we do it", kit.say("do it anyway")["say"]); self.assertIn("You decided DO", self.judge("idea: walk dogs", "DROP")["say"]); self.assertIn("Dropped", kit.say("drop it")["say"]); self.assertEqual(I.all_()[0]["status"], "drop"); self.assertEqual(len(I.all_()), 1)
        self.judge("what if I sell stickers on Etsy", "PARK"); self.assertIn("Parked", kit.say("park it")["say"]); self.assertIn("1 parked", kit.say("what ideas are parked")["say"]); self.assertIn("1 dropped", kit.say("my ideas")["say"]); self.assertIn("Dropped", kit.say("drop the stickers idea")["say"])

    def test_asked_twice(self):
        self.judge("what if I sell stickers on Etsy", "PARK"); self.assertIn("same answer", self.judge("should I sell stickers on Etsy", "PARK")["say"]); self.assertEqual(len(I.all_()), 1)

    def test_one_thing_at_a_time(self):
        self.judge("what if I made websites for dentists", "DO"); self.assertIn("finish this first: websites for dentists", self.judge("should I sell my old guitar", "DO")["say"])

    def test_an_empty_idea_gets_one_question(self):
        self.assertIn("one sentence", kit.say("I have an idea")["say"]); r = kit.say("a podcast about gardens"); self.assertTrue(r["say"].startswith("PARK"), r["say"])

    def test_only_on_sunday_and_only_one(self):
        for s in ("what if I sell templates", "what if I start a podcast", "what if I buy domains"): kit.say(s)
        with mock.patch.object(I, "today", lambda: dt.date(2027, 1, 2)): self.assertEqual(tools.call("idea_sunday", {"asked": False}, "jarvis")["say"], "")
        with mock.patch.object(I, "today", lambda: dt.date(2027, 1, 3)):
            r = tools.call("idea_sunday", {"asked": False}, "jarvis"); self.assertIn("templates", r["say"]); self.assertNotIn("domain", r["say"]); self.assertEqual(tools.call("idea_sunday", {"asked": False}, "jarvis")["say"], "")
            again = tools.call("idea_sunday", {}, "jarvis"); self.assertIn("templates", again["say"])
        with mock.patch.object(I, "today", lambda: dt.date(2027, 1, 10)): self.assertIn("podcast", tools.call("idea_sunday", {"asked": False}, "jarvis")["say"])
        self.assertIn("Parked", kit.say("keep it parked")["say"])

    def test_what_is_not_an_idea(self):
        for s in ("what if it rains tomorrow", "what do you think about the weather", "what should I sell", "should I do the dishes", "idea: call mom on sunday", "idea: blue button on the garden page", "idea: a booking page for dog groomers", "should I buy another account?", "should I quit my job", "what if nobody answers", "how much is a flight", "park the car", "drop it", "why", "remind me to sell my car tomorrow", "should I raise my price", "what about tomorrow", "should we launch this site", "can I contact this business", "its from 2019 and the battery is dead", "my rent is 900 a month"): self.assertIsNone(I.mine(s), s)

    def test_the_line_is_short_enough_to_hear(self):
        for s in ("sell stickers on Etsy", "a podcast", "vending machines", "trade gold", "websites for dentists", "dropshipping", "sell my old guitar", "real estate", "a saas for barbers", "sell options"): v = I.judge(s); self.assertLess(len(I.line(v)), 345, s); self.assertNotRegex(I.sheet(v), NEVER, s)

    def test_no_name_is_taken_twice(self): self.assertEqual(tools.BROKEN, {}, "two tools with one name switch a whole file off")

    def test_no_kind_promises(self):
        for k in I.KINDS:
            self.assertIn(k["verdict"], ("DO", "PARK", "DROP")); self.assertTrue(k["kill"] and k["why"], k["id"]); self.assertTrue(k["earn"], k["id"])
            if k["hi"]: self.assertTrue(k["src"], k["id"])                                      # a number without a source is not allowed in


if __name__ == "__main__": unittest.main()
