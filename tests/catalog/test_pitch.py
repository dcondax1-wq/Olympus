"""X13: a pitch stands on something seen on their page, and is held when that page changed.
    python -X utf8 -m tests.catalog.test_pitch"""
import unittest
from unittest import mock
from agency.os import leads as L
from core import store
from tests.catalog import kit
SITE = "https://lowgear.example/"


def shop(code="dead_tap", quote="Call 970-555-0142", **k):
    L.start_lists()
    c = store.put("company", {"name": "Lowgear Cycle Repair", "slug": "lowgear", "trade": "bike repair", "phone": "970-555-0142", "email": "shop@lowgear.example", "site": SITE}, key="lowgear", client="lowgear")
    x = store.put("lead", {"name": "Lowgear Cycle Repair", "stage": "new", "type": "prospect", "reason": "", "company": c["id"], "route": {"value": "shop@lowgear.example"}, "score": 45, **k}, key="lg", client="lowgear")
    if code: L.prove(x["id"], code, "The phone number on their page is only text: tapping it does nothing.", quote, SITE)
    return x
def page(*found, up=True, why=""): return lambda url, *a, **k: {"up": up, "why": why, "found": [{"code": c, "fact": "The phone number on their page is only text: tapping it does nothing.", "quote": q, "url": SITE, "how": "page"} for c, q in found], "checked": L.iso(), "url": SITE, "mails": [], "phones": []}


class X13(kit.Case):
    def test_X13_normal(self):
        """preview, audit, email and proposal from one real finding; the changed part names its proof; nothing is shared or sent"""
        x = shop(); r = self.ok(kit.run("pitch_make", lead="Lowgear")); p = r["pitch"]; self.assertTrue(p["good"]); self.assertEqual(p["spot"], "call"); self.assertEqual(p["because"]["quote"], "Call 970-555-0142"); self.assertEqual(p["because"]["url"], SITE); self.assertIn('href="tel:+19705550142"', r["html"]); self.assertIn("not their official site", r["html"]); self.assertNotRegex(r["html"].split("<body")[1].split("<script")[0], r"\{\w+\}"); self.assertIn("hours", p["left_out"])
        self.assertIn("Tapping the number starts a call", r["offer"]["text"]); self.assertIn("Not included", r["offer"]["text"]); self.assertTrue(r["draft"]["text"]); s = store.get(p["site"]); self.assertEqual(s["shared"], 0); self.assertIsNone(s["approved"]); self.assertNotIn(store.get(r["draft"]["id"])["status"], ("sent", "approved", "delivered")); self.assertEqual(store.get(x["id"])["client"], "lowgear")
        with mock.patch.object(L, "look", page(("dead_tap", "Call 970-555-0142"))): self.assertIn("still stands", self.ok(kit.run("pitch_check", pitch="Lowgear"))["say"])
    def test_X13_edge(self):
        """the page changed: the pitch, its email and its proposal are held; a page that does not answer is not called fine; no finding, no pitch"""
        shop(); r = self.ok(kit.run("pitch_make", lead="Lowgear"))
        with mock.patch.object(L, "look", page(up=None, why="no answer")): b = self.ok(kit.run("pitch_check", pitch="Lowgear")); self.assertNotIn("I looked at their page just now", b["say"]); self.assertTrue(b["blind"])
        with mock.patch.object(L, "look", page(("mail_broken", "mailto:shop"))): c = self.ok(kit.run("pitch_check", pitch="Lowgear"))
        self.assertFalse(c["pitch"]["good"]); self.assertIn("Do not send", c["say"]); self.assertEqual(store.get(r["offer"]["id"])["status"], "stale"); self.assertEqual(store.get(r["draft"]["id"])["status"], "stale")
        n = self.ok(kit.run("pitch_make", lead="Lowgear")); self.assertEqual(n["pitch"]["spot"], "form"); self.assertTrue(n["pitch"]["good"]); self.assertEqual(store.get(r["offer"]["id"])["status"], "draft")
        with mock.patch.object(L, "look", page()): g = self.ok(kit.run("pitch_check", pitch="Lowgear")); self.assertTrue(g["pitch"]["off"]); self.assertIn("off the list", g["say"])
        z = kit.run("pitch_make", lead="Lowgear"); self.assertFalse(z["ok"]); self.assertIn("off the list", z["say"])
        store.drop(store.find("lead", limit=1)[0]["id"]); shop(code=""); q = kit.run("pitch_make", lead="Lowgear"); self.assertFalse(q["ok"]); self.assertIn("no honest pitch", q["say"])


if __name__ == "__main__": unittest.main()
