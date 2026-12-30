"""The sentences he says when he wants to move: three things for today, money he got, a reminder that keeps its small word."""
import unittest

from tests.catalog.kit import Case, say


class Forward(Case):
    def test_three_things(self):
        for q in ("make me the best I can be", "lock in", "what is the biggest thing I should do today", "what should I focus on", "coach me"):
            r = say(q); self.assertEqual("best_day", r["did"], q); self.assertIn("For money:", r["say"]); self.assertIn("For you:", r["say"])
    def test_habit_first_then_done(self):
        say("track my stretching as a habit"); self.assertIn("stretching", say("lock in")["say"]); say("I did my stretching"); self.assertNotIn("stretching", say("lock in")["say"])
    def test_paid_today_is_no_answer_to_an_older_question(self):
        self.assertIn("640?", say("I got paid 640 today")["say"]); self.assertIn("200?", say("I made 200 yesterday")["say"]); self.assertIn("$200 from Cedar", say("Cedar")["say"])
    def test_small_word_stays(self):
        self.assertIn("turn the PC on, Thu", say("remind me to turn the PC on Thursday at 2")["say"]); self.assertIn("turn the lamp off", say("remind me to turn the lamp off on Friday")["say"]); self.assertIn("turn the mattress,", say("remind me to turn the mattress on Friday")["say"])


if __name__ == "__main__": unittest.main()
