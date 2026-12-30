"""X12: one brief, four papers with the same facts; a fact corrected once reaches them all and his own edits stay.
    python -X utf8 -m tests.catalog.test_everywhere"""
import unittest
from core import store
from tests.catalog import kit
BRIEF = "Client: Harbor Bakery\nContact: Maya Lund\nLaunch: February 12\nPrice: $1,500\nThey want a page for the cakes.\nAdd a form for orders.\nPlease change the headline to Fresh every morning."


class X12(kit.Case):
    def start(self, text=BRIEF): store.put("note", {"title": "Bakery brief", "text": text}, key="b", by="owner"); return self.ok(kit.run("brief_everywhere", brief=text))
    def test_X12_normal(self):
        """four papers from one brief; a corrected fact is shown first, written only on his word, and lands in all of them"""
        r = self.start(); V = {v["view"]: v for v in r["views"]}; self.assertEqual(set(V), {"checklist", "outline", "mail", "request"}); [self.assertIn("February 12", v["text"]) for v in V.values()]; self.assertIn("Hi Maya", V["mail"]["text"]); self.assertIn("Order", V["request"]["text"].replace("orders", "Order"))
        p = self.ok(kit.run("fact_everywhere", name="Launch", value="March 3")); self.assertEqual(len(p["touched"]), 4); self.assertFalse(p["saved"]); self.assertIn("Nothing is changed yet", p["say"]); [self.assertIn("February 12", v["text"]) for v in p["views"]]
        s = self.ok(kit.run("fact_everywhere", name="Launch", value="March 3", save=True)); [(self.assertIn("March 3", v["text"]), self.assertNotIn("February 12", v["text"])) for v in s["views"]]
    def test_X12_edge(self):
        """his edits survive; where he wrote another value both versions stand side by side until he decides; a brief that contradicts itself is not guessed"""
        r = self.start(); V = {v["view"]: v for v in r["views"]}; m, c = V["mail"], V["checklist"]
        self.ok(kit.run("draft_edit", draft=m["id"], text=m["text"].replace("- Launch: February 12", "- We open on February 12, with coffee").replace("a short yes is enough and I start", "call me"))); self.ok(kit.run("draft_edit", draft=c["id"], text=c["text"].replace("Check: Launch is February 12", "Launch sometime in spring")))
        s = self.ok(kit.run("fact_everywhere", name="Launch", value="March 3", save=True)); V = {v["view"]: v for v in s["views"]}
        self.assertIn("We open on March 3, with coffee", V["mail"]["text"]); self.assertIn("call me", V["mail"]["text"]); self.assertIn("sometime in spring", V["checklist"]["text"]); self.assertEqual(len(V["checklist"]["ask"]), 1); self.assertIn("March 3", V["checklist"]["ask"][0]["new"])
        k = self.ok(kit.run("fact_pick", draft=c["id"], line=V["checklist"]["ask"][0]["new"], take="new")); x = next(v for v in k["views"] if v["view"] == "checklist"); self.assertIn("Launch is March 3", x["text"]); self.assertNotIn("spring", x["text"]); self.assertEqual(x["ask"], [])
        two = self.ok(kit.run("brief_everywhere", brief="Client: Corner Shop\nLaunch: April 2\nLaunch: April 9\nThey want a new page for the menu.")); self.assertIn("contradicts itself", two["say"]); self.assertIn("[Decide: April 2 or April 9]", two["views"][0]["text"])


if __name__ == "__main__": unittest.main()
