"""python3 tests/test_p0101_memory_lists.py      "take it off my list" is the thing he just put there, and "please" is no part of a thing. Said to the real door, no internet."""
import os, pathlib, sys, tempfile, time, unittest
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp(); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from core import server, store, tools
tools.load()
def say(t):
    return server.post("say", {"text": t})

class Lists(unittest.TestCase):
    def test_talk(self):
        for q, want, no in (("add bread to my list", "bread", ""), ("can you take bread off my list please", "Off your shopping list: bread", "please"), ("put batteries on my list", "batteries", ""), ("take it off my list", "Off your list: batteries", "no it"),
                            ("add eggs to my list", "eggs", ""), ("take them off the list please", "Off your shopping list: eggs", ""), ("add glue to my shopping list", "glue", ""), ("take it off my list off my shopping list", "Off your shopping list: glue", "no it"), ("add milk and tape to my list", "tape", ""), ("take tape off my list", "Off your shopping list: tape", "")):
            with self.subTest(q): r = say(q); s = str(r.get("say") or r); self.assertIn(want, s); self.assertTrue(not no or no not in s, s)
    def test_the_page_put_it_there(self):
        """the page itself ran list_put, so the talk does not know: the newest thing on the newest list; several at once = he is asked"""
        say("add bread to my list"); r = store.find("list")[0]
        time.sleep(1.2); store.put("list", {"items": [*r["items"], {"text": "batteries", "done": False}]}, id=r["id"])
        s = say("take it off my list")["say"]; self.assertRegex(s, r"^Off your shopping list: batteries\b")
        say("add tea, rice and salt to my list"); self.assertIn("Which one", say("take it off my list")["say"])
if __name__ == "__main__": unittest.main()
