"""python -X utf8 tests/test_w26_m_tests.py : the meme coin rule tests (package tests) and the published numbers agree with their own marks. No network."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from memelab.strategies import engine as E, score as S      # noqa: E402
from memelab.tests.test_strategies import *                 # noqa: E402,F401,F403

OUT = os.path.join(ROOT, "research", "memelab", "tests.json")


@unittest.skipUnless(os.path.exists(OUT), "not run yet")
class Published(unittest.TestCase):
    def setUp(self):
        with open(OUT, encoding="utf-8") as f:
            self.d = json.load(f)

    def test_all_twelve_are_shown(self):
        self.assertEqual([r["key"] for r in self.d["rules"]], [r["key"] for r in E.rules()["rules"]])
        self.assertEqual(self.d["tries"], 15)

    def test_words_follow_from_the_marks(self):
        for r in self.d["rules"]:
            self.assertEqual(r["marks"], S.marks(r), r["key"])
            self.assertEqual(r["verdict"], S.verdict(r), r["key"])
            self.assertEqual(r["all"]["trades"], r["older"]["trades"] + r["newer"]["trades"])

    def test_rules_were_written_first_and_did_not_move(self):
        self.assertRegex(self.d["written_first"]["commit"], r"^[0-9a-f]{40}$")
        self.assertLess(self.d["written_first"]["at"][:10], "2026-12-28")
        self.assertFalse(self.d["written_first"]["rules_changed_since"])


if __name__ == "__main__":
    unittest.main()
