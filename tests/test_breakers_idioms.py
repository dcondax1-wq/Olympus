"""WHAT PEOPLE ONLY SAY (GUARD, 2027-01-02): "i should call it a day" put a task "call it a day" on his list; "i have to be honest", "i need to get a life" the same. What he really has to do still goes on it.
    python3 -X utf8 -W ignore -m unittest tests.test_breakers_idioms        (fix: tests/fixtures/guard/idioms.patch)"""
import unittest
from tests.catalog import kit
from core import planner, tools

TALK = ["i should call it a day", "i should call it a night", "i need to get a life", "i have to say that was great", "i need to take a break", "i have to be honest", "i need to get some rest", "i have to agree", "i need to take it easy", "i need to let it go", "i have to laugh", "i need to make up my mind",
        "i need to get out of here", "i need to calm down", "i need to clear my head", "i have to tell you something", "i need to ask you something", "i need to get back to work", "i need to get going", "i need to win the lottery", "i need to give up"]
DO = ["i need to call the dentist", "i need to buy a new tire", "i have to pay the gas bill", "i need to get a haircut", "i need to move the couch", "i need to tell Sam about the party", "i need to get back to Nora about the lease", "add a task take a break", "remind me to relax at 3 pm"]


class Idioms(kit.Case):
    def count(self): return len((tools.call("task_list", {}, "jarvis").get("items")) or [])
    def test_talk_is_no_task(self):
        for t in TALK:
            n = self.count(); said = planner.say("jarvis", t)["say"]
            with self.subTest(t): self.assertEqual(self.count(), n, said)
    def test_a_real_one_still_is(self):
        for t in DO:
            n = self.count(); said = planner.say("jarvis", t)["say"]
            with self.subTest(t): self.assertEqual(self.count(), n + 1, said)


if __name__ == "__main__": unittest.main()
