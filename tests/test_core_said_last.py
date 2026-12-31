"""The thing said last, in the engine: lists, the task just made, the person last talked about, the day in a line he told. Invented people.   python3 -m unittest tests.test_core_said_last"""
import unittest
from unittest import mock
from tests.catalog.kit import Case, get, say
from core import brain, planner, tools


class SaidLast(Case):
    def talk(self, *T): return [say(t).get("say", "") for t in T]
    def test_list(self):
        r = self.talk("Start a shopping list with milk and eggs", "and coffee", "actually take the eggs off", "read it back"); self.assertIn("coffee", r[1]); self.assertEqual("Your shopping list: milk, coffee.", r[3]); self.assertNotIn("coffee", [x.get("title") for x in get("list")])
    def test_list_is_not_everything(self): self.talk("Start a shopping list with milk"); self.assertNotIn("call mom", self.talk("and call mom tomorrow", "read it back")[1] + self.talk("what's on the shopping list")[0])
    def test_task(self):
        r = self.talk("Remind me to call Priya tomorrow at 4 pm", "no make it 5", "not Priya I meant Devon", "when is that again", "actually forget it cancel that one"); self.assertRegex(r[1], "5 PM"); self.assertRegex(r[2], "call Devon.*5 PM"); self.assertRegex(r[3], "5:00 PM"); self.assertRegex(r[4], "^Off your list: call Devon"); self.assertFalse([t for t in get("task") if "Priya" in t["title"] and t["status"] == "open"])
    def test_left(self): r = self.talk("Add a task renew the car tag on Friday", "and one to email Devon the invoice", "the car one is done", "so what's left on my list"); self.assertIn("email Devon the invoice", r[3]); self.assertNotIn("car tag", r[3])
    def test_people(self):
        r = self.talk("Remember that Tomas is allergic to peanuts", "and his birthday is May 12", "he's coming over for dinner what can't he eat", "forget the peanut thing", "yes forget it", "so when is his birthday"); self.assertIn("peanuts", r[2]); self.assertIn("Forgotten", r[3]); self.assertIn("gone already", r[4]); self.assertIn("May 12", r[5])
        self.assertIn("Tomas's birthday is May 12", [m["text"] for m in get("memory")]); self.assertNotIn("peanuts", self.talk("what can't he eat")[0])
    def test_two_people_are_never_guessed(self): self.talk("Remember that Tomas and Marek are brothers", "Remember that his birthday is May 12"); self.assertIn("his birthday is May 12", [m["text"] for m in get("memory")])
    def test_told(self): r = self.talk("Remember that the garage code word is quartz otter", "What time is it", "ok he left its just me what's the garage code word"); self.assertIn("quartz otter", r[2])
    def test_his_numbers_are_not_a_memory(self):
        self.talk("Remember that my account balance is 5 dollars", "Remember that the market is closed on Monday")
        for q in ("what is my account balance", "is the market closed", "what is the plan", "how is the agency doing"): self.assertNotEqual("told_you", say(q).get("did"), q)
    def test_day(self):
        r = self.talk("Remember the wedding is on June 19", "how long till that", "what day of the week is that", "remind me a week before"); self.assertRegex(r[1], r"^\d+ days"); self.assertRegex(r[2], r"day, June 19"); self.assertRegex(r[3], "June 12, 9 AM"); self.assertTrue(any("wedding" in t["title"] for t in get("task")))
    def test_timer(self): self.assertIn("stopped", self.talk("Set a timer for 10 minutes for the pasta", "ok kill it")[1])
    def test_no_ai_reads_a_line_he_told(self):
        sent = []; self.talk("Remember that the garage code word is quartz otter", "what's the garage code word")
        with mock.patch.object(planner, "mind", lambda p, *a, **k: sent.append(p) or "{}"), mock.patch.object(brain, "claude_ready", lambda *a: True):
            planner.think("plan a nice evening for two people in the garden")
            n = len(sent); r = say("Remember that Tomas is allergic to peanuts"); self.assertEqual((n, "remember"), (len(sent), r["did"]))
        self.assertTrue(sent); self.assertNotIn("otter", " ".join(sent)); self.assertNotIn("garage", " ".join(sent))
    def test_one_memory(self): self.talk("Remember that Tomas is allergic to peanuts"); L = tools.call("told_list", {}, "jarvis")["lines"]; self.assertEqual(["Tomas is allergic to peanuts"], [x["text"] for x in L]); self.assertTrue(tools.call("forget", {"id": L[0]["id"]}, "jarvis")["ok"]); self.assertEqual([], tools.call("told_list", {}, "jarvis")["lines"])


if __name__ == "__main__": unittest.main()
