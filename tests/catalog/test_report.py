"""The morning report that opens the work (X32): every line carries the record it speaks of, unfinished stays unfinished, a source that could not be read is said, and what runs next.
    python -X utf8 -m tests.catalog.test_report"""
import os, time, unittest
from unittest import mock
from core import connections as C, missions, store, tools
from core.missions import step
from tests.catalog import kit
from tests.catalog.kit import get, run, say


class Report(kit.Case):
    def rows(self, r): return {p["title"]: p["lines"] for p in r["rows"]}
    def end(self, m): self.work(); return store.get(m["id"])

    def test_X32_normal(self):
        good = self.end(missions.start("Find bakeries", [step("a", "task_list")])); bad = self.end(missions.start("Send the summary", [step("a", "task_list"), step("b", "file_read", {"path": "/nowhere/at-all.txt"}, ["a"], say="Read the summary")]))
        d = store.put("draft", {"title": "First email", "type": "mail", "status": "draft", "to": "shop@lowgear.example", "body": "Hello"}, key="d1"); ask = store.put("approval", {"title": "Send it", "say": "Send the first email", "tool": "mail_send", "status": "waiting", "args": {"draft": d["id"]}, "agent": "edith", "mission": None}, key="a1")
        missions.schedule("Agency day", [step("a", "task_list")], {"every": "day", "at": "05:00"}, "edith", key="day"); r = self.ok(say("morning report")); R = self.rows(r); self.assertEqual(r["rows"], store.get(r["brief"])["rows"], "the saved report opens the same work later")
        self.assertEqual([ask["id"]], [x["id"] for x in R["Needs you"]]); self.assertIn(good["id"], [x["id"] for x in R["Done"]]); self.assertNotIn(bad["id"], [x["id"] for x in R["Done"]]); f = R["Stuck or missing"][0]; self.assertEqual((bad["id"], "b", "failed"), (f["id"], f["step"], f["state"])); self.assertIn(d["id"], [x["id"] for x in R["Drafts to read"]]); self.assertIn(self.w["task"]["id"], [x["id"] for x in R["To do"]])
        n = R["What runs next by itself"]; self.assertRegex(n[0]["text"], r"^Agency day, (today|tomorrow) at 5:00 AM$"); self.assertEqual("schedule", store.get(n[0]["id"])["kind"]); self.assertIn("Closing the window does not stop it", n[-1]["text"])
        with mock.patch.dict(os.environ, {"OLYMPUS_KEPT": "1"}): self.assertIn("runs with the window closed", self.rows(run("morning_brief"))["What runs next by itself"][-1]["text"])
        with mock.patch("sys.platform", "emscripten"): self.assertIn("only while this page is open", self.rows(run("morning_brief"))["What runs next by itself"][-1]["text"])
        for p in r["rows"]:
            for x in p["lines"]:
                if x.get("id"): self.assertEqual(x["kind"], (store.get(x["id"]) or {}).get("kind"), x)          # each line opens a record that is really there
                if x.get("tool"): self.assertIn(x["tool"], tools.TOOLS)
        self.assertNotIn("Nothing waits", r["say"]); self.assertIn("1 thing needs you. 1 job is not finished.", r["say"])

    def test_X32_edge(self):
        """the computer goes off in the middle of a job and one mailbox cannot be read: the report after the start says both, and calls nothing finished that is not"""
        m = missions.start("Client pages", [step("a", "task_list"), step("b", "task_list", {}, ["a"], say="Check the second page"), step("c", "task_list", {}, ["b"])])
        self.work(); S = store.get(m["id"])["steps"]; S[1].update(status="running", out=None, ended=None); S[2].update(status="todo", out=None, ended=None); store.put("mission", {"status": "running", "steps": S}, id=m["id"])
        with mock.patch.object(missions, "tick", lambda *a, **k: []), mock.patch.object(missions, "kick", lambda *a, **k: None, create=True):
            missions.recover(); C.pulse("gmail:agency", account="me@agency.example", error="signed out", why="The sign-in ran out", state="expired"); r = self.ok(run("morning_brief")); R = self.rows(r)
        x = store.get(m["id"]); self.assertNotEqual("done", x["status"]); self.assertNotIn(m["id"], [l.get("id") for l in R.get("Done", [])], "unfinished work is never called done"); L = [l for l in R.get("Not finished yet", []) + R.get("Stuck or missing", []) if l["id"] == m["id"]]; self.assertEqual(1, len(L), r["text"]); self.assertRegex(L[0]["text"], r"1 of 3 steps done.*computer stopped in the middle|computer")
        self.assertRegex(r["say"], r"1 job is not finished\."); old = store.put("mission", {"at": time.time()}, id=m["id"]); self.assertTrue(old)
        with mock.patch.dict(tools.TOOLS, {"edith_brief": {**tools.TOOLS["edith_brief"], "fn": lambda ctx: (_ for _ in ()).throw(tools.Refused("The agency's file is locked.", "busy"))}}): r = self.ok(run("morning_brief"))
        R = self.rows(r); g = next(v for k, v in R.items() if k.startswith("Could not be read")); self.assertTrue(any("EDITH could not answer" in l["text"] for l in g), g); self.assertTrue(all(l["tool"] == "connection_list" for l in g)); self.assertNotIn("EDITH, agency", R); self.assertIn("Careful:", r["say"])


if __name__ == "__main__": unittest.main()
