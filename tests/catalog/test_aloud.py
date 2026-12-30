"""What he hears: one or two sentences out of a whole answer (core/aloud.py). Every sentence of every other test goes through aloud.wrong() as well (kit.say)."""
import json
from tests.catalog.kit import Case, ai, run, say, whole
from core import aloud, store
S = aloud.said

class Aloud(Case):
    def test_long_answer_is_short_and_whole(self):
        """he hears the point, the screen has all of it, and what he hears is in what he sees"""
        for i in range(12): store.put("task", {"title": f"Check page {i} of the long list with the printer in Salem", "status": "open", "due": ""})
        r = self.ok(say("Show me my tasks")); self.assertLessEqual(len(r["say"]), aloud.LIMIT); self.assertGreaterEqual(len(whole(r)), len(r["say"])); self.assertEqual("", aloud.wrong(r))
        ai("The first point is this. " + "Then comes a much longer explanation of the second point. " * 20 + "Shall I go on?", self); r = self.ok(say("Why do bakeries open so early?")); self.assertLessEqual(len(r["say"]), aloud.AI + 20); self.assertTrue(r["say"].startswith("The first point is this.")); self.assertTrue(r["say"].endswith("Shall I go on?")); self.assertGreater(len(r["detail"]), 1000); c = store.find("chat", limit=1)[0]; self.assertGreater(len(c["say"]), 1000, "what he can ask about later is the whole answer")
    def test_what_stays(self):
        """the question, the warning, and both things he has to choose between"""
        self.assertRegex(S("5 pages are ready. " + "This one has a long and boring story about its colors and its fonts and its margins. " * 4 + "Careful: the phone number is missing. Put it online?"), r"^5 pages are ready\. .*Careful: the phone number is missing\. Put it online\?$")
        self.assertIn("personal@me.example", S("2 folders are called Garden: Garden (My Drive, of personal@me.example); Garden (Clients, of agency@me.example). Which one?")); self.assertIn("agency@me.example", S("2 folders are called Garden: Garden (My Drive, of personal@me.example); Garden (Clients, of agency@me.example). Which one?"))
        self.assertTrue(S("Six posts are written. " + "They stand in the plan with their days and pictures. " * 6 + "Nothing is sent.").endswith("Nothing is sent."))
    def test_lists(self):
        """a list gives its first two and the right number of the others; where the number is not sure, none is said"""
        self.assertEqual("7 steps: get the words, check the phone and 5 more.", S("7 steps: get the words; check the phone; test the form; check the hours; get a yes; go live; look again."))
        self.assertEqual("16 steps, the best first: Say Allow, Sign in and 14 more.", S("16 steps, the best first: 1. Say Allow; 2. Sign in; 3. Add the bank; 4. Add the shop; and 12 more."))
        self.assertEqual("5 slides: Garden & Stone, What you told us and 3 more.", S("5 slides: Garden & Stone, What you told us, What we build, Why us and Price and next step.")); self.assertEqual("To pack: passport, phone and more.", S("To pack: passport, phone, keys, wallet and plug."))
        self.assertEqual("Two reasons. First: They are 16 months apart, and 2 more.", S("Two reasons. 1. They are 16 months apart. 2. They count other things. 3. They ask other people.")); self.assertEqual("4 dates: Tuesday, February 2, 9:00 AM, Tuesday, February 9, 9:00 AM.", S("4 dates: Tuesday, February 2, 9:00 AM, Tuesday, February 9, 9:00 AM."))
    def test_nothing_unspeakable(self):
        """no path, no id, no version code, no link, no second line; a file keeps its name, an address with a dot stays whole"""
        for t, want in (("Saved in /Users/sam/Work/Garden site/Proposal v2.md.", "Saved in Proposal v2.md."), ("Read docs/os/LINK.md first.", "Read LINK.md first."), ("logo.png -> Garden site/logo.png (its name says garden)", "logo.png to Garden site (its name says garden)."), ("a.png -> Screens/Garden 1.png", "a.png to Screens as Garden 1.png."),
                        ("Yes to version ff6a13f4, once.", "Yes to this version, once."), ("The tested version ab12cd34 from Dec 30 is open.", "The tested version from Dec 30 is open."), ("The last good run was Dec 30 at ab12cd34.", "The last good run was Dec 30."), ("Opening for Maya (company_1a2c5c1717a6d56ef): Hi Maya,\n\nI opened it.", "Opening for Maya: Hi Maya. I opened it."), ("Look at https://garden.example/a/b?c=1 now.", "Look at garden.example now."), ("Copy .env.example to .env there.", "Copy .env.example to .env there."), ("Prices: 1, 2, 3, 4, 5, 6 and 7.", "Prices: 1, 2 and 5 more."), ("Dr. Reed called at 9 a.m. about v1.2.", "Dr. Reed called at 9 a.m. about v1.2.")):
            self.assertEqual(want, S(t), t); self.assertEqual("", aloud.wrong({"say": S(t)}))
        self.assertTrue(aloud.wrong({"say": "x" * 400})); self.assertTrue(aloud.wrong({"say": "in /Users/sam/a.md"})); self.assertTrue(aloud.wrong({"say": "two\nlines"})); self.assertTrue(aloud.wrong({"say": "task_1a2c5c1717a6d56ef is done"}))
    def test_what_is_read_to_him_stays_long(self):
        """a draft he wants to hear is read to the end; a tool's own long version stays; a short answer stays as it is"""
        t = "Hi Maya, thank you for the call. " * 20; self.assertEqual({"ok": True, "say": t, "read": True}, aloud.short({"ok": True, "say": t, "read": True})); self.assertGreater(len(aloud.short({"say": t, "did": "draft_read"})["say"]), 600)
        r = aloud.short({"say": t, "detail": "mine"}); self.assertTrue(r["detail"].endswith("mine") and r["detail"].startswith(t[:400]) and r["aloud"], "what he does not hear stands on the screen, next to the tool's own words"); self.assertEqual("mine", aloud.short({"say": "Two sites.", "detail": "mine"})["detail"]); r = {"ok": True, "say": "Task added: call Maya."}; self.assertEqual(r, aloud.short(dict(r))); self.assertNotIn("detail", aloud.short(dict(r))); self.assertEqual(7, aloud.short({"say": "x. " * 200, "read": 7})["read"])
