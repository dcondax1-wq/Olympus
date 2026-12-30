"""Learning by use (J321-J340): rating, his own forms, recurring failures, taught routines, before and after. python3 -m unittest tests.catalog.test_learning"""
import json, time
from unittest import mock
from tests.catalog.kit import Case, get, run, say
from core import brain, context, missions, planner, store, tools

DAY = 86400
def step(id, tool, args=None, need=(), **k): return missions.step(id, tool, args, need, **k)


class Learning(Case):
    def fn(self, name, f, **more): p = mock.patch.dict(tools.TOOLS, {name: {**tools.TOOLS.get(name, tools.TOOLS["today"]), "name": name, "ready": None, "fn": f, **more}}); p.start(); self.addCleanup(p.stop)
    def ago(self, days):
        """from here on the clock says: this many days ago"""
        real = time.time; p = mock.patch.object(time, "time", lambda: real() - days * DAY); p.start(); return p
    def ran(self, r, n, days, secs=60, bad=False, args=None, **more):
        """n finished runs of a routine, some days ago, each step that long"""
        for i in range(n):
            t = time.time() - days * DAY + i * 600; S = [{**step("a", "task_list", args or {}, say="Read the list"), "status": "done", "out": {"ok": True, "say": "x"}, "since": t, "ended": t + secs}, {**step("b", "today", {}, ["a"], say="Read the day"), "status": "failed" if bad else "done", "why": "The calendar did not answer." if bad else "", "out": None if bad else {"ok": True, "say": "y"}, "since": t + secs, "ended": t + secs + 5}]
            m = store.put("mission", {"title": r["title"], "goal": r["title"], "agent": "jarvis", "steps": S, "status": "partly" if bad else "done", "routine": r["id"], **more}, source="said")
            with store.db() as c: c.execute("UPDATE records SET made=?, at=? WHERE id=?", (t, t, m["id"]))
    def routine(self, title="Follow-up", steps=None, **k): return store.put("routine", {"title": title, "steps": steps or [step("a", "task_list", say="Read the list"), step("b", "today", {}, ["a"], say="Read the day")], "params": {}, "goal": title, **k}, key=title.lower())
    def age(self, id, days):
        with store.db() as c: c.execute("UPDATE revisions SET at=? WHERE id=?", (time.time() - days * DAY, id))

    def test_J321_normal(self):
        say("show my tasks"); c = get("chat")[0]; r = self.ok(say("Was that answer useful.")); self.assertIn("yes, partly, or no", r["say"]); r = self.ok(say("yes")); L = get("rating"); self.assertEqual(["yes"], [x["score"] for x in L]); self.assertEqual(c["id"], L[0]["of"]); self.assertIn(L[0]["id"], [x["id"] for x in store.linked(c["id"])])
    def test_J321_edge(self): say("show my tasks"); say("Was that answer useful."); r = self.ok(say("partly, the dates were missing"), "partly"); x = get("rating")[0]; self.assertEqual(("partly", "dates were missing"), (x["score"], x["wrong"])); self.assertEqual("task_list", x["did"], "tied to the one answer, not to JARVIS as a whole")

    def two(self, client="garden"):
        d = store.put("draft", {"title": "Proposal for Garden & Stone", "type": "proposal", "text": "# Proposal\n\n## Steps\n- One\n\n## Price\n$1,500"}, key="p1", client=client); return store.put("draft", {"text": "# Proposal\n\n## Price\n$1,500\n\n## Steps\n- One\n- Two"}, id=d["id"], by="owner")
    def test_J322_normal(self):
        d = self.two(""); r = self.ok(say("Use the new proposal format next time.")); m = r["memory"]; self.assertEqual(d["id"], m["example"]); self.assertTrue(any(x.startswith("+ - Two") for x in r["changes"]), r["changes"]); out = run("brief_proposal", brief="They want a booking page and a contact form."); T = out["text"]; self.assertLess(T.index("## Price"), T.index("## Steps"), "the next one has his order"); self.assertIn("## What I assume", T, "and loses nothing")
    def test_J322_edge(self):
        self.two(); r = self.ok(say("Use the new proposal format next time."), "Only for this client", "Garden & Stone"); from core.tools_learn import form; self.assertIsNone(form("proposal", "lund")); self.assertEqual(r["memory"]["id"], form("proposal", "garden")["id"])

    def broke(self, tool, why, days=0): return store.log("jarvis", why, level="warn", tool=tool, kind="failed")
    def test_J323_normal(self):
        for i in range(3): self.broke("mail_today", f"mail_today failed: TimeoutError: box {i} at 10:0{i}")
        self.broke("agenda_show", "agenda_show failed: KeyError"); r = self.ok(say("Which failures keep coming back."), "3 times"); self.assertEqual([3, 1], [g["count"] for g in r["groups"]]); self.assertEqual(3, len(r["groups"][0]["runs"]))
    def test_J323_edge(self):
        for t in ("mail_today", "agenda_show") * 2: self.broke(t, "The server did not answer.")
        r = self.ok(say("Which failures keep coming back."), "count them apart"); self.assertEqual({"mail_today", "agenda_show"}, {g["tool"] for g in r["groups"]}); self.assertEqual([2, 2], [g["count"] for g in r["groups"]])

    def did(self, day, *T):
        with mock.patch.object(time, "time", lambda t=time.time() - day * DAY: t): [store.put("chat", {"agent": "jarvis", "text": t, "say": "ok", "did": t, "ok": True, "mission": None, "things": []}) for t in T]
    def test_J324_normal(self): [self.did(d, "agenda_show", "mail_today", "task_list") for d in (1, 2, 3)]; r = self.ok(say("Which tasks do I repeat."), "3 days"); self.assertEqual(["agenda_show", "mail_today", "task_list"], r["sequences"][0]["tools"]); self.assertEqual(1, len(r["sequences"]))
    def test_J324_edge(self): [self.did(d, "agenda_show", "mail_today") for d in (1, 2)]; r = self.ok(say("Which tasks do I repeat."), "chance"); self.assertEqual([], r["sequences"])

    def test_J325_normal(self):
        self.ok(say("Teach JARVIS my morning setup."), "watching"); say("show my tasks"); say("add a task to water the plants"); r = self.ok(say("that's it"), "Learned", "2 steps"); x = get("routine")[0]; self.assertEqual(["task_list", "task_add"], [s["tool"] for s in x["steps"]]); self.assertIn("title", x["params"]); n = len(get("task")); say("run morning setup"); self.work(); self.assertEqual(n, len(get("task")), "the same task is not made twice"); self.assertEqual("done", get("mission")[0]["status"])
        say("add a task to call home"); self.assertEqual(2, len(get("routine")[0]["steps"]), "after that I do not watch any more")
    def test_J325_edge(self):
        say("Teach JARVIS my morning setup."); r = say("add a task to pay account 12345678901"); self.assertIn("only the last four digits", r["say"]); self.assertNotIn("12345678901", json.dumps(get("task"))); self.assertIn("ending 8901", json.dumps(get("task"))); say("add a task to write to maya@garden.example"); r = self.ok(say("that's it"), "looked private"); [self.assertNotIn(x, json.dumps([get("routine"), store.meta("teach")])) for x in ("12345678901", "maya@garden")]; d = run("try_dry", what="my morning routine"); self.assertIn("still needs: title", d["say"])

    def plan(self): s = store.put("site", {"title": "Garden website", "pages": []}, key="site g", client="garden"); return missions.start("Client report for Garden & Stone", [step("a", "site_look", {"client": "Maya Cole"}, say="Check the website of Garden & Stone"), step("b", "site_check", {"site": s["id"]}, ["a"], say="Check the pages"), step("c", "task_add", {"title": "Call Garden & Stone"}, ["b"])], "jarvis", client="garden", source="said", status="paused")
    def test_J326_normal(self):
        s = store.put("site", {"title": "Lund website", "pages": []}, key="site l", client="lund"); self.plan(); r = say("Use this on another client."); self.assertEqual("which", r["kind"]); r = self.ok(say("Maya Lund"), "Lund Dental"); x = r["routine"]; T = json.dumps(x["steps"]) + json.dumps(x["params"]); self.assertNotIn("Garden", T); self.assertNotIn("Maya Cole", T); self.assertIn(s["id"], x["params"].values()); self.assertEqual("Call Lund Dental", x["params"]["title"])
    def test_J326_edge(self): self.plan(); r = self.ok(say("Use this on client Maya Lund."), "has no website here"); self.assertEqual(["site"], [g["input"] for g in r["gaps"]]); self.assertEqual("", r["params"]["site"])

    def test_J327_normal(self):
        n = len(get("task")); self.routine(steps=[step("a", "task_list", say="Read the list"), step("b", "task_add", {"title": "Water {what}"}, ["a"], say="Add a task")], title="Garden"); r = self.ok(say("Try this without changing anything."), "Garden", "Read the list"); self.assertEqual(["ran", "input missing"], [x["state"] for x in r["steps"]]); self.assertEqual(["what"], r["steps"][1]["open"]); self.assertEqual(n, len(get("task"))); self.assertEqual([], get("mission"))
    def test_J327_edge(self): n = len(get("task")); self.routine(steps=[step("a", "task_add", {"title": "Water"}, say="Add a task")]); r = self.ok(say("Try this without changing anything."), "cannot say what comes out", "not done"); self.assertEqual("only checked", r["steps"][0]["state"]); self.assertEqual(n, len(get("task")))

    def changed(self, before, after, args=None):
        r = self.routine(); self.ran(r, 4, 6, before); r = store.put("routine", {"steps": r["steps"][:1]}, id=r["id"], by="owner")
        with store.db() as c: c.execute("UPDATE records SET at=? WHERE id=?", (time.time() - 3 * DAY, r["id"]))
        self.ran(r, 4, 1, after, args=args); return r
    def test_J328_normal(self): self.changed(300, 60); r = self.ok(say("Did the update save time."), "Yes", "You had to step in"); self.assertEqual("faster", r["verdict"]); self.assertEqual((4, 4), (len(r["before"]), len(r["after"])))
    def test_J328_edge(self): self.changed(300, 60, {"q": "x" * 900}); r = self.ok(say("Did the update save time."), "cannot compare"); self.assertEqual("different cases", r["verdict"])

    def test_J330_normal(self): self.ok(say("I prefer shorter answers.")); r = self.ok(say("Does it remember my preferred format."), "answers: shorter"); self.assertTrue(r["passed"]); self.assertLess(len(r["checks"][0]["sample"].split()), 12)
    def test_J330_edge(self): say("I prefer shorter answers."); say("I prefer more detailed answers."); r = self.ok(say("Does it remember my preferred format."), "changed your mind"); self.assertEqual(["more detailed"], [m["value"] for m in r["items"]]); self.assertGreater(len(r["checks"][0]["sample"].split()), 20)

    def answers(self, route, n, ok=True, secs=4.0, cost=None, rate=""):
        for i in range(n): c = store.put("chat", {"agent": "jarvis", "text": f"{route} {i}", "say": "x", "ok": ok, "route": route, "seconds": secs, "cost": cost}); rate and store.put("rating", {"title": "r", "score": rate, "of": c["id"]})
    def test_J331_normal(self): self.answers("claude", 6, rate="yes"); self.answers("gpt", 6, secs=9.0, cost=.01, rate="no"); r = self.ok(say("Which provider handles this best."), "Claude so far", "6 of 6", "$0.06"); self.assertEqual("Claude", r["best"])
    def test_J331_edge(self): self.answers("claude", 6); self.answers("gpt", 1, secs=1.0); r = self.ok(say("Which provider handles this best."), "GPT has only 1 run"); self.assertIsNone(r["best"])

    BRIEF = "The site has five pages. The price is $1,800. Launch is in March. The colour is dark green."
    def models(self, **A): p = mock.patch.object(brain, "one_model", lambda name, q: {"say": A[name], "cost": None}); p.start(); self.addCleanup(p.stop)
    def test_J332_normal(self):
        store.put("brief", {"title": "Garden brief", "text": self.BRIEF}, key="b"); full = json.dumps({"summary": "The site has five pages. The price is $1,800.", "points": ["Launch is in March", "The colour is dark green"]}); self.models(sonnet=full, haiku=json.dumps({"summary": "The site has nine pages for $2,500.", "points": []}))
        r = self.ok(say("Test two models on the same brief."), "Claude Sonnet did better", "made up"); self.assertEqual(4, len(r["criteria"])); a, b = r["results"]; self.assertEqual((1.0, []), (a["covered"], a["extra"])); self.assertEqual(["2,500"], b["extra"]); self.assertEqual(1, len(get("experiment")))
    def test_J332_edge(self): store.put("brief", {"title": "Garden brief", "text": self.BRIEF}, key="b"); self.models(sonnet=json.dumps({"summary": self.BRIEF, "points": ["x"]}), haiku="Sure! Here it is: {summary: five pages"); r = self.ok(say("Test two models on the same brief."), "not in the form"); self.assertEqual([True, False], [x["valid"] for x in r["results"]]); self.assertEqual(0, r["results"][1]["points"])

    def test_J333_normal(self):
        def no(ctx): raise ValueError("no such day")
        self.fn("agenda_show", no); run("agenda_show"); r = self.ok(say("Save this failure as a test."), "Kept as a test"); c = get("case")[0]; self.assertEqual(("agenda_show", "it works"), (c["tool"], c["expect"])); self.assertIn("no such day", c["got"])
    def test_J333_edge(self):
        m = missions.start("x", [step("a", "mail_find", {"words": "account MFX-50K-20093341 of maya@garden.example"})]); S = m["steps"]; S[0].update(status="failed", why="Account MFX-50K-20093341 is not known to maya@garden.example", ended=time.time()); store.put("mission", {"steps": S, "status": "failed"}, id=m["id"])
        r = self.ok(say("Save this failure as a test."), "stand-ins"); T = json.dumps(get("case")); [self.assertNotIn(x, T) for x in ("20093341", "maya@garden")]

    def yesterday(self, tool, why="It broke.", **more): return store.put("case", {"title": f"{tool}: {why}", "tool": tool, "args": {}, "expect": "it works", "got": why, "at_time": time.time() - DAY, "level": "read", "around": __import__("core.tools_learn", fromlist=["x"]).around(tool), "last": None, **more}, key=f"case:{tool}")
    def test_J334_normal(self):
        def no(ctx): raise ValueError("still")
        self.yesterday("task_list"); self.fn("today", no); self.yesterday("today"); self.fn("mission_list", no); self.yesterday("mission_list", last="works"); r = self.ok(say("Run yesterday's failures again.")); self.assertEqual((1, 1, 1), tuple(len(r[k]) for k in ("fixed", "still", "new")), r["say"]); self.assertEqual("works", get("case", tool="task_list")[0]["last"])
    def test_J334_edge(self): self.yesterday("task_list", around={"there": True, "ready": "ready", "inputs": ["other"]}); r = self.ok(say("Run yesterday's failures again."), "surroundings changed"); self.assertEqual((1, 0), (len(r["changed"]), len(r["fixed"])))

    def test_J335_normal(self): r0 = self.routine(); self.ran(r0, 5, 9); self.ran(r0, 2, 2); self.ran(r0, 3, 1, bad=True); r = self.ok(say("Has this routine become less reliable."), "Yes", "Read the day"); self.assertTrue(r["worse"]); self.assertEqual([0, .6], r["rates"])
    def test_J335_edge(self): r0 = self.routine(); self.ran(r0, 2, 3); self.ran(r0, 1, 1, bad=True); r = self.ok(say("Has this routine become less reliable."), "too few"); self.assertFalse(r["enough"])

    def test_J336_normal(self): self.ok(say("We are trying the green button because more people should book.")); self.ok(say("The test with the green button worked twice as well.")); self.ok(say("keep the green button"), "Decided"); r = self.ok(say("What did we try and why."), "more people should book", "worked twice as well", "keep the green button"); d = next(x for x in get("decision") if x["source"] == r["items"][0]["id"]); self.assertIn(d["id"], [x["id"] for x in store.linked(r["items"][0]["id"])])
    def test_J336_edge(self): say("We are trying the green button because more people should book."); r = self.ok(say("What did we try and why."), "nobody wrote down how it ended", "1 without an outcome"); self.assertEqual(1, len(r["open"]))

    def test_J337_normal(self):
        r0 = self.routine(); self.ran(r0, 2, 2); self.ran(r0, 3, 1, bad=True); r = self.ok(say("Improve the follow-up workflow."), "failed in 3 of 5", "Target"); self.assertEqual("optional", r["change"]["do"]); self.assertFalse(get("routine")[0]["steps"][1].get("may")); self.ok(say("yes"), "Changed"); x = get("routine")[0]; self.assertTrue(x["steps"][1]["may"]); self.assertEqual(1, len(get("experiment")))
    def test_J337_edge(self):
        self.fn("doc_create", lambda ctx, **k: {"say": "x"}, level="ask"); r0 = self.routine(steps=[step("a", "doc_create", {"title": "x"}, say="Write the letter")]); t = time.time() - 900
        for i in range(3): store.put("mission", {"title": r0["title"], "goal": "", "agent": "jarvis", "status": "done", "routine": r0["id"], "steps": [{**step("a", "doc_create", say="Write the letter"), "status": "done", "since": t, "ended": t + 600, "out": {"ok": True}}]}, source="said")
        r = self.ok(say("Improve the follow-up workflow."), "never take your OK out"); self.assertIsNone(r["change"]); self.assertEqual(["Write the letter"], r["kept"])

    def mind(self, f): p = mock.patch.object(planner, "mind", f); p.start(); self.addCleanup(p.stop)
    def test_J338_normal(self): n = len(get("task")); self.mind(lambda q: json.dumps({"do": "plan", "title": "x", "steps": [{"id": "a", "tool": "today", "args": {}}, {"id": "b", "tool": "task_list", "args": {}}, {"id": "c", "tool": "task_add", "args": {"title": "x"}}, {"id": "d", "tool": "search", "args": {"q": "x"}}, {"id": "e", "tool": "focus_start", "args": {"minutes": 25}}]})); r = self.ok(say("Test the new planner on sample jobs."), "every needed step in 4"); self.assertTrue(r["passed"]); self.assertEqual((n, 0), (len(get("task")), len(get("mission"))), "nothing runs")
    def test_J338_edge(self): self.mind(lambda q: json.dumps({"do": "plan", "title": "x", "steps": [{"id": "a", "tool": "task_list", "args": {}}]})); r = self.ok(say("Test the new planner on sample jobs."), "leaves out", "built-in one keeps going first"); self.assertFalse(r["passed"])

    def old(self, steps):
        r = self.routine("Morning", steps); store.put("routine", {"steps": [step("z", "task_list", say="New way")]}, id=r["id"], by="owner")
        with store.db() as c: c.execute("UPDATE revisions SET at=? WHERE id=?", (time.time() - 12 * DAY, r["id"]))
        return r
    def test_J339_normal(self): r0 = self.old([step("a", "today", say="Old way")]); r = self.ok(say("Restore last week's routine."), "back to version 1"); x = store.get(r0["id"]); self.assertEqual(["Old way"], [s["say"] for s in x["steps"]]); self.assertEqual("New way", store.history(r0["id"])[-1]["data"]["steps"][0]["say"], "the newer version is kept")
    def test_J339_edge(self): r0 = self.old([step("a", "today", say="Old way"), step("b", "quote_fetch", {"q": 1}, ["a"], say="Ask the old service"), step("c", "task_list", {"page": 2}, ["b"], say="List")]); r = self.ok(say("Restore last week's routine."), "the tool behind it is gone", "no longer takes page"); self.assertEqual(["Old way"], [s["say"] for s in store.get(r0["id"])["steps"]])

    def test_J340_normal(self): self.ok(say("Writing a recap takes me 15 minutes.")); say("write a recap"); say("write a recap"); r = self.ok(say("What work did you take off my plate."), "Counted", "Estimated"); self.assertEqual(30, r["minutes"]); self.assertEqual(2, next(x["count"] for x in r["actions"] if x["tool"] == "recap_write"))
    def test_J340_edge(self): say("add a task to water the plants"); r = self.ok(say("What work did you take off my plate."), "no number of yours"); self.assertIsNone(r["minutes"])


if __name__ == "__main__": import unittest; unittest.main()
