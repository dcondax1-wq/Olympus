"""ONE LIST, TWO NAMES (GUARD, 2027-01-01): "add milk to my grocery list" went on the shopping list, "what is on my grocery list" then said it was empty.
    python3 -X utf8 -W ignore -m unittest tests.test_p0101_guard_lists"""
import unittest
from tests.catalog import kit
from core import planner


class Lists(kit.Case):
    def say(self, t): return planner.say("jarvis", t)["say"]
    def test_grocery_is_shopping(self):
        self.say("add milk and bread to my grocery list")
        for q in ("what is on my grocery list", "what's on my groceries list", "what is on my shopping list"): self.assertIn("milk", self.say(q).lower(), q)
        self.say("take milk off my grocery list"); got = self.say("what is on my grocery list").lower(); self.assertNotIn("milk", got); self.assertIn("bread", got)
    def test_a_word_with_a_dash(self):
        self.say("add gluten-free bread to my shopping list"); got = self.say("take gluten-free bread off my shopping list"); self.assertNotIn("gluten", self.say("what is on my shopping list").lower(), got)
    def test_heard_without_its_dash(self):
        self.say("add gluten-free bread to my grocery list"); kit.run("list_off", item="gluten free bread off my grocery list"); self.assertNotIn("gluten", self.say("what is on my shopping list").lower())
    def test_another_list_stays_another(self):
        self.say("add tent to my packing list"); self.assertNotIn("tent", self.say("what is on my grocery list").lower()); self.assertIn("tent", self.say("what is on my packing list").lower())


if __name__ == "__main__": unittest.main()
