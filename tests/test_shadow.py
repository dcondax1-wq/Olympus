"""tools/shadow: replay self-test (2026 YTD vs the bundled reference lists) + the engine's own smoke test + the hook's guards.
Needs data/NQ_5m.csv, NQ_1d.csv (skips with a message if absent).  python -X utf8 -m tests.test_shadow   (< 1 min)"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "shadow"))
HAVE = os.path.exists(os.path.join(ROOT, "data", "NQ_5m.csv")) and os.path.exists(os.path.join(ROOT, "data", "NQ_1d.csv"))


class T(unittest.TestCase):
    @unittest.skipUnless(HAVE, "no data/NQ_5m.csv")
    def test_replay(self):
        import shadow
        ok, res = shadow.replay(verbose=False)
        self.assertTrue(ok, res)

    @unittest.skipUnless(HAVE, "no data/NQ_5m.csv")
    def test_engine_smoke(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "shadow", "smoke_test.py")], cwd=ROOT,
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])

    def test_registry_frozen(self):
        import shadow
        self.assertEqual(len(shadow.load_registry()["strategies"]), 7)

    def test_tick_guards(self):
        import datetime as dt
        from zoneinfo import ZoneInfo
        from tools.shadow import run_daily
        et = ZoneInfo("America/New_York")
        calls = []
        fake = lambda *a, **k: calls.append(a)
        with tempfile.TemporaryDirectory() as d:
            ts = lambda y, m, dd, h, mi: dt.datetime(y, m, dd, h, mi, tzinfo=et).timestamp()
            self.assertIn("skipped", run_daily.tick(ts(2026, 12, 4, 16, 0), d, fake))      # Fri before 16:30
            self.assertIn("skipped", run_daily.tick(ts(2026, 12, 5, 17, 0), d, fake))      # Saturday
            self.assertIn("started", run_daily.tick(ts(2026, 12, 4, 17, 0), d, fake))      # Fri after 16:30
            self.assertIn("skipped", run_daily.tick(ts(2026, 12, 4, 19, 0), d, fake))      # same ET day
            self.assertEqual(len(calls), 1)
            self.assertIn("error", run_daily.tick("x", d, fake))                           # never raises
        self.assertEqual(len(calls), 1)

    def test_card_privacy(self):
        p = os.path.join(ROOT, "tools", "web_public", "business", "shadow.json")
        raw = open(p, encoding="utf-8").read().lower()
        for bad in ("blitz", "account", "mffu"):
            self.assertNotIn(bad, raw)
        self.assertEqual(json.loads(raw)["trades"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
