"""For friday/patches/funded_split.patch: fails without it, passes with it. From the repo root: python -X utf8 friday/patches/test_funded_split.py [folder of the code to test]
Uses the page's own trade file, read only."""
import json, os, sys

R = os.path.abspath(sys.argv.pop(1) if len(sys.argv) > 1 else os.getcwd()); sys.path.insert(0, R)
import unittest
from tools import trading_export as TE  # noqa: E402

ROWS = json.load(open(os.path.join(R, "tools/web_public/trading/trades.json"), encoding="utf-8"))["trades"]


class T(unittest.TestCase):
    def test_the_two_accounts_are_kept_apart(self):
        A = TE.money(ROWS, {})["by_account"]; mine = lambda f: round(sum(r["usd"] for r in ROWS if r["src"] == "live" and r["ak"] == "atlas25f" and f(r["day"])), 2)
        self.assertEqual(A["atlas25f"]["usd"], mine(lambda d: d >= "2026-11-18")); self.assertEqual(A["atlas25e"]["usd"], mine(lambda d: d < "2026-11-18")); self.assertGreaterEqual(A["atlas25f"]["from"], "2026-11-18")

    def test_every_other_account_and_the_total_stay_the_same(self):
        M = TE.money(ROWS, {}); L = [r for r in ROWS if r["src"] == "live"]; self.assertAlmostEqual(sum(a["usd"] for a in M["by_account"].values()), sum(r["usd"] for r in L), 1)
        for k in ("z50k", "z25k2", "rapid25", "rapid2"): self.assertAlmostEqual(M["by_account"][k]["usd"], sum(r["usd"] for r in L if r["ak"] == k), 1)


if __name__ == "__main__": unittest.main()
