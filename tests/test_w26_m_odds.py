"""python -X utf8 -m tests.test_w26_m_odds : the odds file says what its rows say. No network."""
import json
import os
import unittest

from memelab.tests.test_odds import *  # noqa: F401,F403  (the package's own tests run here too)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cells(c):
    for k in ("odds", "by_age", "by_liquidity", "by_volume", "by_type", "by_chain", "older_half", "newer_half"):
        for x in c.get(k) or []:
            yield k, x


class File(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "research", "memelab", "odds.json"), encoding="utf-8") as f:
            cls.o = json.load(f)

    def test_every_row_adds_up(self):
        for c in self.o["cohorts"]:
            for k, x in cells(c):
                self.assertEqual(x["seen"], x["n"] + x["not_buyable"] + x["not_read"], (c["id"], k))
                self.assertLessEqual(x["seen"], c["births"])
                if x.get("money"):
                    s = x["states"]
                    self.assertGreaterEqual(x["known"], 30)
                    self.assertEqual(sum(s[i]["k"] for i in ("up", "down", "down90", "dead")) + s["unknown"]["k"], x["n"])
                    self.assertTrue(all(v["lo"] <= v["p"] <= v["hi"] for v in s.values()))
                    m = x["money"]["100"]
                    self.assertLessEqual(m["mean"], m["pool_buys_back"]["mean"] + 1e-6)
                    self.assertLessEqual(m["mean_without_best"], m["mean"] + 1e-6)

    def test_bias_and_method_travel_with_the_numbers(self):
        self.assertTrue(all(len(c["bias"]) > 40 for c in self.o["cohorts"]))
        self.assertTrue(self.o["paper_only"] and self.o["not_known"] and self.o["pass_mark"])

    def test_no_code_or_address_for_a_reader_to_follow(self):
        with open(os.path.join(ROOT, "research", "memelab", "odds.md"), encoding="utf-8") as f:
            t = f.read()
        self.assertNotIn("http", t)
        self.assertNotRegex(t, r"0x[0-9a-f]{40}|pump\b.*[1-9A-HJ-NP-Za-km-z]{40}")


if __name__ == "__main__":
    unittest.main()
