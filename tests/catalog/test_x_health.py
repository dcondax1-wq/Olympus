"""X24: how sure each source is, said one by one; something that only looks live is never called live. No network, invented data."""
import json, shutil, time
from unittest import mock
from core import connections as C, store
from tests.catalog.kit import Case, cal, run, say, whole
from tests.catalog import screen_seed as seed

def read(id, ago=0, account="This Mac", **k): t = time.time() - ago; return C.pulse(id, ok=t, tried=t, read=t, account=account, trouble=None, runs=[{"at": t, "ok": True, "say": "Checked.", "n": 1}], **k)
class Health(Case):
    def setUp(self): super().setUp(); store.meta("folders", [str(self.w["folder"])]); p = mock.patch.object(C, "ready", lambda p: True); p.start(); self.addCleanup(p.stop)
    def level(self, r, name): return next((g["level"] for g in r["groups"] for x in g["sources"] if name in x["name"]), None)
    def test_X24_normal(self):
        cal("Standup", __import__("datetime").datetime.now().astimezone()); read("apple-calendar", 240); read("reminders", 5 * 86400); read("notes", 60); store.put("connection", {"slug": "notes", "off": True}, key="notes"); read("contacts", 3600); C.pulse("contacts", trouble={"kind": "failed", "say": "The service answered with an error (500).", "at": time.time()})
        r = self.ok(say("Give me a health report"), "4 minutes ago", "5 days ago", "error (500)", "turned it off"); self.assertEqual(["confirmed", "stale", "disconnected", "unavailable"], [self.level(r, n) for n in ("Apple Calendar", "Apple Reminders", "Apple Notes", "Apple Contacts")]); self.assertEqual({"confirmed": 1, "stale": 1, "disconnected": 1, "unavailable": 1, "sample": 0}, r["counts"])
        self.assertIn("On this computer I can still check", whole(r)); self.assertTrue(any("Google Drive" in x for x in r["never"])); self.assertNotIn("Google Drive", json.dumps(r["groups"])); at = next(x["at"] for g in r["groups"] for x in g["sources"] if x["name"] == "Apple Calendar"); self.assertAlmostEqual(time.time() - 240, at, delta=5)
        self.assertTrue(self.ok(say("Is my apple calendar live?"), "Yes. Confirmed")["live"]); r = self.ok(say("Are my reminders still up to date?"), "No. Stale"); self.assertFalse(r["live"]); self.assertEqual(4, len(self.ok(say("How sure are you about your sources?"))["groups"]))
    def test_X24_edge(self):
        """a page or a file that says "live" now: without a reading of our own it is not confirmed; invented accounts and sample prices are samples"""
        now = time.time(); C.pulse("apple-calendar", ok=now, tried=now, read=now, account="This Mac", trouble=None); self.assertEqual("verified", C.state("apple-calendar")[0]); r = self.ok(say("Give me a health report"), "no reading of my own"); self.assertEqual("stale", self.level(r, "Apple Calendar")); self.assertEqual(0, r["counts"]["confirmed"]); r = say("Is my calendar live?"); self.assertFalse(r["live"]); self.assertTrue(r["say"].startswith("No."))
        read("gmail:agency", 0, "hello@agency.example"); r = self.ok(say("Give me a health report")); self.assertEqual("sample", self.level(r, "Gmail (agency)")); self.assertIn("Only a sample, not live", r["say"]); self.assertFalse(say("Is my mail live?")["live"])
        from friday import journal as J; J.add([J.event("quote", now, "NinjaTrader", "paper", by="feed", instrument="NQ", last=21000.0)], "sample"); r = self.ok(say("Give me a health report")); self.assertEqual("sample", self.level(r, "Price of NQ")); r = say("Is the price feed live?"); self.assertFalse(r["live"], r)
        seed.trades(); r = say("Is the price feed live?"); self.assertIn("Confirmed: Price of MNQ", r["say"]); self.assertFalse(r["live"], "one of them is a sample"); self.assertNotIn("live", " ".join(x["why"] for g in self.ok(say("Give me a health report"))["groups"] if g["level"] == "confirmed" for x in g["sources"]))
    def test_X24_edge_nothing(self):
        r = self.ok(say("Give me a health report"), "0 sources confirmed"); self.assertEqual([], [g for g in r["groups"] if g["level"] == "confirmed"]); r = say("Is my mail live?"); self.assertFalse(r["live"]); self.assertIn("not connected", r["say"]); shutil.move(self.w["folder"], str(self.w["folder"]) + " old"); r = say("What can you still verify?"); self.assertEqual("unavailable", next(x["level"] for x in r["here"] if "Work" in x["name"])); self.assertNotIn("the folder Work", r["say"])
