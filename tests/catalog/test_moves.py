"""One file at a time, by its name: into a folder, another name, a copy, a new folder, put away (core/tools_moves.py), and "try again". python3 -m unittest tests.catalog.test_moves"""
import unittest
from core import search, store, tools
from tests.catalog.kit import Case, get, say, yes, whole

class Moves(Case):
    def setUp(self): super().setUp(); store.meta("folders", [str(self.w["folder"])]); search.index(True); self.g = self.w["folder"] / "Garden site"
    def test_rename(self):
        r = say("Rename notes.txt to garden talk"); self.assertIn("notes.txt -> garden talk.txt", whole(r)); self.ok(yes(r)); self.assertTrue((self.g / "garden talk.txt").is_file()); self.assertEqual("garden talk.txt", store.find("file", "garden talk", limit=1)[0]["title"]); self.ok(say("Undo"), "back where it was"); self.assertTrue((self.g / "notes.txt").is_file())
    def test_which(self): r = say("Move the proposal into the archive"); self.assertEqual("which", r["kind"]); self.assertEqual(2, len(r["choices"])); r = say("the second one"); self.assertEqual("waiting", r["kind"]); say("no"); self.assertFalse((self.g / "Archive").exists())
    def test_away(self): r = say("Delete Proposal v1.md"); self.assertIn("never delete", r["say"]); self.ok(yes(r)); self.assertTrue((self.g / "Put away" / "Proposal v1.md").is_file())
    def test_copy(self): r = self.ok(say("Copy notes.txt to the archive folder"), "stays where it was"); self.assertTrue((self.g / "notes.txt").is_file()); self.assertTrue((self.g / "Archive" / "notes.txt").is_file()); self.ok(say("Copy Proposal v2.md")); self.assertTrue((self.g / "Proposal v2 (copy).md").is_file())
    def test_folder(self): self.ok(say("Make a folder called invoices"), "Invoices"); self.assertTrue((self.w["folder"] / "Invoices").is_dir()); self.ok(say("Make a folder called Invoices"), "already there"); self.ok(say("Create a folder named Photos in the garden project")); self.assertTrue((self.g / "Photos").is_dir())
    def test_never_over(self):
        (self.g / "Archive").mkdir(); (self.g / "Archive" / "notes.txt").write_text("the other one"); r = say("Move notes.txt into the archive folder"); self.assertIn("notes 2.txt", r["say"]); self.ok(yes(r)); self.assertEqual("the other one", (self.g / "Archive" / "notes.txt").read_text())
    def test_closed(self): store.meta("folders", []); r = say("Move notes.txt into the archive folder"); self.assertFalse(r["ok"]); self.assertNotIn("Traceback", r["say"]); self.assertTrue((self.g / "notes.txt").is_file())

    def test_again_after_a_fault(self):
        n = []
        def shaky(ctx):
            n.append(1)
            if len(n) < 2: raise tools.Refused("The map did not answer.", "no_connection")
            return {"say": "The map is here."}
        tools.tool("try_map", "Look at the map", "Research", "read", {}, hear=[r"^look at the test map$"])(shaky); self.addCleanup(tools.TOOLS.pop, "try_map", None); self.assertFalse(say("Look at the test map")["ok"]); self.ok(say("Try again"), "The map is here"); self.assertEqual(2, len(n))
    def test_again_not_twice(self): self.ok(say("Add a task to buy paper")); r = self.ok(say("Do it again"), "went through the first time"); self.assertEqual(1, len(get("task", "buy paper")))
    def test_again_nothing(self): self.assertIn("nothing to try again", say("Try again")["say"])


if __name__ == "__main__": unittest.main()
