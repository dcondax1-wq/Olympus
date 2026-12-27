"""python -X utf8 -m tests.test_w26_m_paper : the paper desk's own tests, and the real ledger in the repo is unbroken. SIMULATED money, no network."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from memelab.paper import ledger                      # noqa: E402
from memelab.tests.test_paper import *                # noqa: E402,F401,F403


class TheRealOne(unittest.TestCase):
    def test_unbroken_and_forward_only(self):
        for k in ("live", "chain"):
            p = os.path.join(ledger.HERE, "ledger", k + ".jsonl")
            if not os.path.exists(p):
                continue
            rows = ledger.Ledger(p).rows              # raises when a line was changed
            start = rows[0]["at"]
            for r in rows:
                if r["ev"] == "buy":
                    self.assertGreater(r["t"], start)
                    self.assertGreaterEqual(r["t"], r["decided"] + 60)
                    self.assertLessEqual(r["usd"], 1000 if r["desk"] == "bitcoin" else 25)

    def test_the_page_file(self):
        p = os.path.join(ROOT, "research", "memelab", "paper_state.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                self.assertIs(json.load(f)["simulated"], True)


if __name__ == "__main__":
    unittest.main()
