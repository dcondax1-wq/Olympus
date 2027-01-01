"""LEADS, the engine's part (core/tools_finder.py): a whole list against the never-contact list, and the look at a website on a computer. Invented shops, no net.   python -m tests.test_n0101_leads_engine"""
import os, tempfile, unittest
from unittest import mock


class Finder(unittest.TestCase):
    def setUp(self):
        from core import store
        self.t = tempfile.TemporaryDirectory(); self.p = mock.patch.object(store, "home", lambda: __import__("pathlib").Path(self.t.name)); self.meta = {}
        self.m = mock.patch.object(store, "meta", lambda k, v=None: self.meta.get(k) if v is None else self.meta.__setitem__(k, v)); self.p.start(); self.m.start()
        from core import earn_shops, tools_finder; self.F = tools_finder; self.L = mock.patch("agency.os.leads.suppressed", lambda *a, **k: ""); self.L.start()
    def tearDown(self): self.L.stop(); self.m.stop(); self.p.stop(); self.t.cleanup()

    def test_his_word_wins_by_name_site_phone_and_mail(self):
        self.meta["earn.never"] = [{"name": "Copper Kettle Diner", "mail": ["info@kettle.example"], "site": ["kettle.example"], "tel": ["5035550177"], "day": "2026-12-30", "at": 1}]
        r = self.F.shops_may(None, [{"name": "Pine Roofing"}, {"name": "The Copper Kettle Diner"}, {"name": "X", "site": "kettle.example"}, {"name": "Y", "phone": "(503) 555-0177"}, {"name": "Z", "email": "info@kettle.example"}])
        self.assertEqual((r["no"], r["checked"]), ([1, 2, 3, 4], 5))

    def test_a_list_that_cannot_be_read_stops_everything(self):
        from core.tools import Refused
        with mock.patch("agency.os.leads.suppressed", side_effect=OSError("x")), self.assertRaises(Refused): self.F.shops_may(None, [{"name": "Pine Roofing"}])

    def test_no_machine_at_home_is_opened(self):
        for u in ("http://127.0.0.1/", "http://localhost/", "http://10.0.0.1", "file:///etc/passwd", "http://192.168.1.1", "http://a:b@example.com", "http://169.254.169.254/latest", "ftp://x.example", "http://127.0.0.1:8080"): self.assertEqual(self.F.outside(u), "", u)

    def test_the_look_gives_codes_and_short_quotes(self):
        look = lambda u: {"up": True, "why": "", "phones": ["5035550101"], "title": "Home", "found": [{"code": "old_year", "quote": "x" * 500, "fact": "a"}]} if "pine" in u else 1 / 0
        r = self.F.shops_look(None, ["https://pine.example", "https://bad.example"], look=look)
        self.assertEqual(len(r["looks"][0]["found"][0]["quote"]), 120); self.assertIsNone(r["looks"][1]["up"]); self.assertIn("1 of 2", r["say"])


if __name__ == "__main__": unittest.main()
