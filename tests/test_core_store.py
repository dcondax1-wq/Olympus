"""python3 -m unittest tests.test_core_store   (the shared store and the tool registry)"""
import os, tempfile, threading, unittest
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp()
from core import store, tools

RUNS = []
@tools.tool("t_look", "Look", "Research", "read", {"q": {"type": "string", "maxLength": 9}}, need=["q"], hear=[r"look (?:at|for) (?P<q>.+)"])
def t_look(ctx, q): return {"say": q}
@tools.tool("t_ask", "Move", "Mac and Olympus", "ask", {"n": {"type": "integer", "minimum": 0, "maximum": 5}}, need=["n"], hear=[r"move (?P<n>\d+)", r"look at the move (?P<n>\d+) now"])
def t_ask(ctx, n): RUNS.append(n); return {"say": f"moved {n}"}
@tools.tool("t_off", "Needs a key", "Research", ready=lambda: "Add the key first.")
def t_off(ctx): return {}
@tools.tool("t_boom", "Breaks", "Research")
def t_boom(ctx): raise RuntimeError("api_key=supersecretvalue1")


class Store(unittest.TestCase):
    def test_same_key_is_one_record_and_owner_edits_stay(self):
        a = store.put("lead", {"name": "Oak LLC", "city": "Reno"}, key="oak.com"); b = store.put("lead", {"name": "Oak LLC"}, key="oak.com"); self.assertEqual((a["id"], 1), (b["id"], b["rev"]))
        store.put("lead", {"name": "Oak"}, id=a["id"], by="owner"); c = store.put("lead", {"name": "Import", "phone": "555"}, key="oak.com"); self.assertEqual(("Oak", "555"), (c["name"], c["phone"]))
        self.assertEqual([], store.find("lead", scope="sample")); self.assertNotEqual(a["id"], store.put("lead", {"name": "Oak"}, key="oak.com", scope="sample")["id"]); self.assertNotEqual(a["id"], store.put("lead", {}, key="oak.com", client="other")["id"])
    def test_search_history_undo_drop_purge(self):
        a = store.put("memory", {"text": "The first payout opens at 1350", "tags": ["money"]}); store.put("memory", {"text": "changed"}, id=a["id"])
        self.assertEqual("changed", store.find("memory", "chang")[0]["text"]); self.assertIn("payout", store.undo(a["id"])["text"]); self.assertEqual(a["id"], store.find("memory", "payout money")[0]["id"]); self.assertEqual([], store.find("memory", '" OR 1=1 --'))
        b = store.put("task", {"title": "x"}); store.link(b["id"], a["id"], "from"); self.assertEqual(b["id"], store.linked(a["id"], "from", "task")[0]["id"]); store.drop(a["id"]); self.assertEqual([], store.find("memory", "payout")); store.purge(a["id"]); self.assertIsNone(store.get(a["id"])); self.assertEqual([], store.history(a["id"]))
    def test_all_or_nothing_and_many_writers(self):
        with self.assertRaises(ZeroDivisionError):
            with store.db(): store.put("task", {"title": "ghost"}, key="ghost"); 1 / 0
        self.assertEqual([], store.find("task", key="ghost") + store.find("task", "ghost")); T = [threading.Thread(target=lambda: [store.put("hit", {"n": i}, key="same") for i in range(20)]) for _ in range(6)]; [t.start() for t in T]; [t.join() for t in T]; self.assertEqual(1, len(store.find("hit")))
    def test_no_secret_in_the_log(self):
        store.log("jarvis", "sent sk-abcdefghijklmnop", token_line="password: hunter2hunter2"); self.assertNotIn("hunter2", str(store.logs())); self.assertNotIn("sk-abc", str(store.logs())); self.assertIn((store.home() / "core.db").stat().st_mode & 0o777, (0o600,) if os.name == "posix" else (0o666, 0o600))


class Tools(unittest.TestCase):
    def test_bad_input_never_runs(self):
        for a in ({"q": 5}, {"q": "x" * 10}, {"q": "a", "z": 1}, [1]): self.assertEqual("bad_input", tools.call("t_look", a)["kind"], a)
        r = tools.call("t_look", {}); self.assertEqual(("which", "q"), (r["kind"], r["slot"]))      # something is missing: it asks for it, and does not run
        self.assertTrue(tools.call("t_look", {"q": "hi"})["ok"]); self.assertEqual("bad_input", tools.call("rm -rf")["kind"])
    def test_one_yes_is_one_run_of_exactly_that(self):
        r = tools.call("t_ask", {"n": 3}); self.assertEqual("waiting", r["kind"]); self.assertEqual(r["approval"], tools.call("t_ask", {"n": 3})["approval"]); tools.answer(r["approval"], True); self.assertEqual("waiting", tools.call("t_ask", {"n": 4})["kind"])
        self.assertTrue(tools.call("t_ask", {"n": 3})["ok"]); self.assertEqual("waiting", tools.call("t_ask", {"n": 3})["kind"]); self.assertEqual([3], RUNS)
        with self.assertRaises(tools.Refused): tools.answer(r["approval"], True)
        n = tools.call("t_ask", {"n": 1}); tools.answer(n["approval"], False); self.assertEqual("denied", tools.call("t_ask", {"n": 1})["kind"])
    def test_words_find_the_tool(self):
        self.assertEqual(("t_look", {"q": "gold"}), tools.match("Please look for gold!")); self.assertEqual(("t_ask", {"n": 4}), tools.match("look at the move 4 now")); self.assertIsNone(tools.match("hello")); self.assertEqual("t_look", tools.match("jarvis, can you look for a reason to move 3")[0])
    def test_stop_not_ready_and_failures_are_plain(self):
        self.assertEqual("Add the key first.", tools.call("t_off")["say"]); self.assertEqual("needs setup", tools.listing("needs key")[0]["state"]); self.assertNotIn("supersecret", tools.call("t_boom")["say"])
        store.meta("stop", True); self.assertEqual("stopped", tools.call("t_look", {"q": "a"})["kind"]); store.meta("stop", None); self.assertTrue(tools.call("t_look", {"q": "a"})["ok"])


if __name__ == "__main__": unittest.main()
