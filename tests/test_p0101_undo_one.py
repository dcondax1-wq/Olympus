"""TAKE BACK THE ONE THING (2027-01-01): "cancel that" names the newest thing he made, "undo" the last one; neither ever reaches the thing before.
    python3 -X utf8 -m unittest tests.test_p0101_undo_one
Found that day: joining the Planner's list with the engine's (a second after every new task) counted as "changed since then", so "undo" took nothing back."""
import unittest
from tests.catalog import kit
from core import store, tools


def pair():
    """what the Planner does after an answer: it hands its list over and writes down what comes back"""
    pair.held = {t["id"]: t for t in pair.held.values()}; r = tools.call("tasks_sync", {"tasks": list(pair.held.values()), "had": list(pair.held)})
    for t in r["change"]: pair.held[t["id"]] = {**pair.held.get(t["id"], {}), **{k: t[k] for k in ("id", "text", "done", "due", "time")}}
    for i in r["remove"]: pair.held.pop(i, None)
    return pair.held
task = lambda w: next((t for t in store.find("task", limit=500) if w in t["title"]), None); his = lambda w: next((t for t in pair.held.values() if w in t["text"]), None)


class One(kit.Case):
    def setUp(self): super().setUp(); pair.held = {}; pair()

    def test_one_record_and_nothing_else(self):
        a = tools.call("task_add", {"title": "call the dentist"})["task"]; n = tools.call("note_write", {"text": "the gate code is on the fridge"}); note = next(r for r in store.find("note", limit=9) if "gate code" in (r.get("text") or r.get("title")))
        b = tools.call("task_add", {"title": "call Priya"})["task"]; r = tools.call("undo_last", {"record": note["id"]}); self.assertTrue(n["ok"] and r["ok"], r); self.assertEqual([note["id"]], [x["id"] for x in r["items"]])
        self.assertFalse(any(x["id"] == note["id"] for x in store.find("note", limit=99))); self.assertTrue(all(not store.get(i["id"])["gone"] for i in (a, b)))
        r = tools.call("undo_last", {"record": note["id"]}); self.assertFalse(r["ok"]); r = tools.call("undo_last", {"record": "note_nothing"}); self.assertFalse(r["ok"]); self.assertTrue(all(not store.get(i["id"])["gone"] for i in (a, b)))

    def test_undo_after_the_lists_met(self):
        tools.call("task_add", {"title": "call Priya", "due": "tomorrow at 4 pm"}); pair(); pair(); self.assertTrue(his("Priya"))
        r = tools.call("undo_last", {}); self.assertEqual(["call Priya"], [x["title"] for x in r["items"]], r["say"]); pair(); self.assertIsNone(task("Priya")); self.assertIsNone(his("Priya"))

    def test_undo_of_a_new_hour_after_the_lists_met(self):
        tools.call("task_add", {"title": "call Priya", "due": "tomorrow at 4 pm"}); pair(); tools.call("task_set", {"task": "call Priya", "due": "tomorrow at 5 pm"}); pair(); self.assertEqual("17:00", his("Priya")["time"])
        r = tools.call("undo_last", {}); self.assertTrue(r["items"], r["say"]); pair(); pair(); self.assertEqual("16:00", his("Priya")["time"]); self.assertIn("T16:00", task("Priya")["due"])

    def test_what_he_changed_himself_stays(self):
        t = tools.call("task_add", {"title": "call Priya", "due": "tomorrow at 4 pm"})["task"]; pair(); store.put("task", {"why": "she asked twice"}, id=t["id"], by="owner"); pair()
        r = tools.call("undo_last", {}); self.assertEqual(([], ["call Priya"]), (r["items"], [x["title"] for x in r["kept"]])); pair(); self.assertEqual("she asked twice", task("Priya")["why"]); self.assertEqual("16:00", his("Priya")["time"])


if __name__ == "__main__": unittest.main()
