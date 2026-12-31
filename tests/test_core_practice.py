"""The practice customer (core/earn_play.py, tools_earn.py): he leaves when he should, three levels, a score only from the words that were said. No AI, no net, invented shops.
    python3 -m unittest tests.test_core_practice"""
import re, time, unittest
from tests.catalog import kit
from core import earn_play as play, planner, server, store, tools_earn as E

START = "Can we practice a call, I'm the web guy and you own a barber shop"
SALE = """how do new customers find you|do you have a website|I can fix that this week|it's 1500 dollars|can I send you a sample tomorrow|what do you charge for a cut|what is your name|who are you|when is a good time|do you get many calls|what do people ask you most|I noticed your hours are wrong on Google|my name is Dan and I build websites|let me show you|no problem|that makes sense|how many customers do you lose|how about Tuesday at 9|I understand, I will be quick|can I show you a preview|it takes two weeks|I can text you the link|half now and half when it is live|is this a bad time|open it on your phone|look at your competitor|send me your menu|how is business|how's your day going|let me check|I can add your hours and prices|what would you change about your page""".split("|")
MINE = """what's the weather|what time is it|remind me to call mom at 5|add milk to my shopping list|open my planner|what's 40 times 3|how are my accounts|set a timer for 10 minutes|what's on my calendar|good night|play some music|what did I finish this week|build a site for Mike's Barber Shop|show me my tasks|what's my balance|write a proposal|what's the news|hey Jarvis what is my plan""".split("|")


class Practice(kit.Case):
    def on(self): r = kit.say(START); self.assertTrue(r.get("scene"), r); return r
    def role(self): return bool(E.state().get("play"))

    def test_every_sales_line_stays_with_the_customer(self):
        for t in SALE: self.on(); r = kit.say(t); self.assertTrue(self.role() and r.get("scene"), (t, r.get("say")))

    def test_a_plain_request_to_jarvis_ends_it(self):
        for t in MINE: self.on(); kit.say("hi, how do people find you"); r = kit.say(t); self.assertFalse(self.role(), (t, r.get("say"))); self.assertFalse(r.get("scene"), t); r = kit.say("do you have a website"); self.assertFalse(r.get("scene"), (t, r.get("say")))

    def test_his_name_means_jarvis(self): self.assertTrue(play.aside("Jarvis, how are you")); self.assertFalse(play.aside("Jarvis, stop")); self.assertFalse(play.aside("how are you today"))

    def test_stop_ten_quiet_minutes_and_a_new_talk(self):
        self.on(); self.assertIn("out of 10", kit.say("stop")["say"].lower() if kit.say("hello, how do people find you") else ""); self.assertFalse(self.role())
        self.on(); s = E.state(); store.meta("earn", {**s, "at": time.time() - 601}); self.assertFalse((E.plan("do you have a website") or ("",))[0] == "play"); kit.say("do you have a website"); self.assertFalse(self.role())
        self.on(); s = E.state(); store.meta("earn", {**s, "at": time.time() - 590}); self.assertEqual("play", E.plan("do you have a website")[0])
        r = server.post("run", {"tool": "work_say", "args": {"text": E.OVER}}); self.assertTrue(r.get("ok"), r); self.assertFalse(self.role()); self.assertFalse(kit.say("do you have a website").get("scene"))

    def test_an_order_to_trade_is_never_the_customers(self):
        self.on(); r = kit.say("buy 2 NQ at market"); self.assertFalse(r.get("scene")); self.assertNotEqual("work_say", r.get("did"))

    def test_three_levels(self):
        for words, n, first in (("practice a sales call, you are a friendly bakery owner", 1, "how can i help"), ("practice a sales call, you own a bakery", 2, "make it quick"), ("practice a sales call, you are a rude bakery owner", 3, "don't buy on the phone")):
            r = kit.say(words); self.assertIn(f"level {n} of 3", r["say"]); self.assertIn(first, r["say"].lower())
        kit.say("stop"); self.assertIn("level 3", kit.say("practice again")["say"]); kit.say("stop"); self.assertIn("level 2", kit.say("make it easier")["say"]); self.assertIn("level 3", kit.say("make it harder")["say"]); self.assertIn("level 1", kit.say("level one")["say"])

    def test_the_hard_one_hangs_up(self):
        kit.say("practice a sales call, you are a rude bakery owner"); r = kit.say("Hi, I sell websites for 1500 dollars"); self.assertRegex(r["say"], r"Bye\.\" Out of the role\. \d out of 10\. He hung up"); self.assertFalse(self.role())
        kit.say("practice a sales call, you are a rude bakery owner"); self.assertNotIn("Bye", kit.say("Hi, how do new customers find you?")["say"]); self.assertTrue(self.role())

    def test_score_and_two_better_sentences(self):
        for t in (START, "Hi, my name is Dan, I saw your cuts in the window. How do new customers find you?", "What do people ask you most on the phone?", "One page can answer that. It is 1500 dollars.", "Can I send you a draft tomorrow?"): kit.say(t)
        good = kit.say("stop"); self.assertEqual(10, good["score"], good["detail"]); self.assertNotIn("Not yet", good["detail"])
        for t in (START, "I noticed you don't have a website", "It is 1500 dollars", "ok"): kit.say(t)
        bad = kit.say("ok stop how did I do"); self.assertLess(bad["score"], 4); self.assertEqual(2, bad["say"].count("You said:"), bad["say"]); self.assertIn("I noticed you don't have a website", bad["say"]); self.assertEqual(bad["score"], int(re.search(r"(\d+) out of 10", kit.say("how did I do")["say"])[1]))
        self.on(); r = kit.say("stop"); self.assertNotIn("out of 10", r["say"]); self.assertIn("nothing to judge", r["say"])

    def test_no_promise_and_plain_words(self):
        import inspect; src = inspect.getsource(play); self.assertNotRegex(src, r"—"); words = " ".join(re.findall(r'"([^"\n]{12,})"', src)); self.assertNotRegex(words, r"(?i)\b(?:guarantee|more calls|more customers|first page of google|our clients|!\s)")


class Anyone(kit.Case):
    def test_any_customer_will_do(self):
        for t, n in (("be a customer", 2), ("let me practice on a customer", 2), ("be a tough customer", 3), ("can you be an easy client", 1), ("I want to practice with a tough customer", 3)): self.assertRegex(kit.say(t)["say"], rf"level {n} of 3", t); kit.say("stop")
        for t in ("play my client's video", "how do I get a customer", "be a friend", "remind me to be nice to the customer", "practice guitar"): self.assertIsNone(play.start(t), t)


if __name__ == "__main__": unittest.main()
