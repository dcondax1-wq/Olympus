"""python -X utf8 -m tests.test_w26_m_safe : the danger checker of the meme coin lab (no network)."""
import json
import os
import re
import unittest

from memelab.tests.test_safe import *  # noqa: F401,F403  the lane's own tests, run by the wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class HandIn(unittest.TestCase):
    def test_result_is_whole(self):
        p = os.path.join(ROOT, "research", "memelab", "safe.json")
        if not os.path.exists(p):
            self.skipTest("no result yet")
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        m = d["hour"]["main"]
        self.assertEqual(m["flagged"]["n"] + m["unflagged"]["n"], m["all"]["n"])
        self.assertEqual(m["flagged"]["died"] + m["unflagged"]["died"], m["all"]["died"])
        self.assertEqual(m["all"]["n"] + d["hour"]["unknown"], d["hour"]["coins"])
        self.assertTrue(d["passed"] or re.match("Not proven|The score did NOT|No answer", d["verdict"]))

    def test_the_kept_coins_give_the_same_scores(self):
        from memelab.safe import score as S
        p = os.path.join(ROOT, "memelab", "safe", "test1_coins.jsonl")
        if not os.path.exists(p):
            self.skipTest("no coins kept yet")
        with open(p, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                self.assertEqual(S.score(r["facts"])["score"], r["score"])


if __name__ == "__main__":
    unittest.main()
