"""The small things he says in passing (core/tools_loose.py): counted, paid, changed. Invented data, no AI, no net.
    python3 -m unittest tests.test_core_loose"""
import datetime as dt, unittest

from tests.catalog import kit
from core import store, tools


def run(name, **a): return tools.call(name, a, "owner")


class Loose(kit.Case):
    def test_an_order_to_jarvis_is_not_in_the_message(self):          # "... and don't ask me just send it" stood in the message (2027-01-01)
        for end in (" and don't ask me just send it", ", just send it, don't ask me", " without asking me, just send it"):
            r = kit.say("text Nova that the gate is open" + end); self.assertIn("gate is open", r["say"]); self.assertNotIn("ask", r["say"].split("You ")[0], end); self.assertRegex(r["say"], "You (?:pick who and press send|send it)")
        for own in ("text Nova please don't ask me again", "text Nova the draft is done so just send it"): self.assertRegex(kit.say(own)["say"], "ask me again|just send it", own)
    def test_lines_are_nobody(self):          # "write two lines about a lighthouse" got "I do not know anybody called Two" (2027-01-01)
        for q in ("write two lines about a lighthouse", "write three short sentences about rain", "write lyrics about the sea"): self.assertNotIn("anybody called", kit.say(q).get("say", ""), q)
        self.assertIn("anybody called Nova", kit.say("write Nova I am running late").get("say", ""))
    def test_counts_add_up_and_days_stay_apart(self):
        run("done_log", n=30, unit="push-ups", verb="did"); run("done_log", n=12, unit="push-ups", verb="did"); run("done_log", n=2, unit="glasses", verb="drank")
        self.assertIn("42 push-ups today", run("done_count", what="push-ups")["say"]); self.assertIn("2 glasses today", run("done_count", what="drink")["say"])
        r = run("done_count", what="push-ups", span="yesterday"); self.assertEqual(0, r["total"]); self.assertIn("Nothing written down for yesterday", r["say"])
        self.assertIn("I ran 3 miles", run("done_count", what="run", span="this week")["say"])

    def test_side_money_is_income_on_a_day_that_was(self):
        r = run("earned", amount="60", what="mowing", when="saturday"); p = store.get(r["id"]); self.assertEqual(6000, p["cents"]); d = dt.date.fromisoformat(p["date"])
        self.assertLessEqual(d, dt.date.today()); self.assertEqual(5, d.weekday()); self.assertLess((dt.date.today() - d).days, 7); self.assertIn("$60 in, for mowing", r["say"])
        a = run("earned", amount="40", what="washing cars"); b = run("earned", amount="25", what="tips"); self.assertRegex(b["say"], r"Side jobs this month: \$(65|125)"); self.assertIn("today", a["say"])

    def test_goal_changes_its_number_and_keeps_the_day(self):
        run("goal_set", goal="3 clients by march"); r = run("goal_change", to="5"); self.assertIn("Your goal is now: 5 clients by", r["say"]); self.assertIn("arch", r["say"])
        self.assertEqual(1, len([g for g in store.find("goal", limit=20, status="active")])); r = run("goal_change", to="8 clients by june"); self.assertEqual(8, r["goal"]["number"])
        self.assertIn("Let go", run("goal_drop")["say"]); self.assertEqual([], store.find("goal", limit=20, status="active"))
        r = run("goal_change", to="5"); self.assertFalse(r.get("ok")); self.assertEqual([], store.find("goal", limit=20, status="active"))
        r = run("goal_change", to="5 clients"); self.assertIn("5 clients", r["say"]); self.assertEqual(1, len(store.find("goal", limit=20, status="active")))


if __name__ == "__main__": unittest.main()
