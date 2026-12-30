"""The X builds that are about manners (docs/os/queue/X_BUILDS.md): JARVIS speaks up by itself, says how sure it is, asks and waits, keeps protocols and set times by voice, answers by name, stays dry and calm."""
import datetime as dt, time, unittest
from unittest import mock
from tests.catalog.kit import Case, get, run, say
from core import context, missions, planner, server, store, tools, tools_protocol
from core.missions import step


def told(level="tell"): return [l["what"] for l in store.logs(limit=500) if l["level"] == level]
def last(): return (store.logs(limit=1) or [{"n": 0}])[-1]["n"]


class Manner(Case):
    def fn(self, name, f, **k): p = mock.patch.dict(tools.TOOLS[name], fn=f, ready=None, **k); p.start(); self.addCleanup(p.stop)
    def later(self, s): p = mock.patch("time.time", return_value=time.time() + s); p.start(); self.addCleanup(lambda: p in mock._patch._active_patches and p.stop()); return p

    # ---- R01 it speaks up by itself
    def test_R01_normal(self):
        n = last(); m = missions.start("Garden report", [step("a", "task_list")], goal="Garden report", source="said"); self.later(60); self.work()
        N = server.news({"after": str(n)}); self.assertEqual(1, len(N["items"]), N); self.assertIn("Garden report is done", N["items"][0]["say"]); self.assertEqual(("mission", m["id"]), (N["items"][0]["kind"], N["items"][0]["ref"])); self.assertEqual([], server.news({"after": str(N["n"])})["items"])
        self.assertEqual([], server.news({})["items"], "a page that opens now hears nothing old")
    def test_R01_edge(self):
        store.meta("quiet", {"from": "00:00", "to": "23:59"}); n = last(); m = missions.start("Garden report", [step("a", "task_list")], source="said"); x = self.later(60); self.work(); x.stop()
        self.assertEqual([], server.news({"after": str(n)})["items"]); self.assertTrue(any("Garden report" in x for x in told("held")))                                                        # kept for the morning, not lost
        store.meta("quiet", None); m = missions.start("Quick look", [step("a", "task_list")], source="said"); self.work(); self.assertFalse(any("Quick look" in x for x in told()), "he was looking at it")

    # ---- a reminder rings at its minute, once, and again after a snooze
    def test_reminder_normal(self):
        r = self.ok(say("Remind me in 2 minutes to call the bank"), "call the bank"); t = r["task"]; self.assertTrue(t["ring"]); missions.tick(time.time() + 30); self.assertFalse(any("call the bank" in x for x in told()))
        missions.tick(time.time() + 125); missions.tick(time.time() + 150); self.assertEqual(1, sum("Reminder: call the bank" in x for x in told())); r = self.ok(say("snooze that 20 minutes"), "I remind you"); missions.tick(time.time() + 1300); self.assertEqual(2, sum("Reminder: call the bank" in x for x in told()))
        self.ok(say("Remind me tomorrow at 9 to water the plants")); say("I finished water the plants"); missions.tick(time.time() + 2 * 86400); self.assertFalse(any("water the plants" in x for x in told()), "a done one is quiet")
    def test_reminder_edge(self):
        for s, title in (("Remind me at 5 to stretch", "stretch"), ("Remind me to pay the rent tomorrow at 10am", "pay the rent"), ("remind me on friday to buy the paint", "buy the paint"), ("Tomorrow at 9 call the dentist", "call the dentist")):
            r = self.ok(say(s)); self.assertEqual(title, r["task"]["title"].lower(), s); self.assertTrue(r["task"]["due"], s)
        r = self.ok(say("remind me to ask Maya about the garden at the shop"), "Say when"); self.assertEqual("ask Maya about the garden at the shop", r["task"]["title"]); self.assertFalse(r["task"]["due"])
        store.meta("quiet", {"from": "00:00", "to": "23:59"}); say("Remind me in 1 minute to turn the oven off"); missions.tick(time.time() + 70); self.assertTrue(any("oven" in x for x in told()), "his own minute counts, also in quiet hours")
        say("Remind me in 5 minutes to read"); missions.tick(time.time() + 3600); self.assertTrue(any("I was not running then" in x for x in told()))

    # ---- R02 how sure it is
    def test_R02_normal(self):
        self.fn("task_list", lambda ctx: {"say": "Two tasks."}); m = missions.start("Look", [step("a", "task_add", {"title": "Paint the door"})], source="said"); self.work(); self.assertEqual("checked", store.get(m["id"])["sure"])
    def test_R02_edge(self):
        def lost(ctx, title="", **k): t = store.put("task", {"title": title, "status": "open"}); store.drop(t["id"]); return {"say": "Task added.", "task": t}
        self.fn("task_add", lost); m = missions.start("Look", [step("a", "task_add", {"title": "Paint the door"})], source="said"); self.later(60); self.work(); m = store.get(m["id"])
        self.assertEqual("missing", m["sure"]); self.assertFalse(any("I checked it" in x for x in told()), told())

    # ---- R03 a question from the background: his yes counts once he saw it; silence is no
    def shelf(self): self.did = []; self.fn("task_done", lambda ctx, **k: (self.did.append(1), {"say": "The shelf is tidy."})[1], level="ask", params={}, need=[]); return missions.start("Shelf", [step("a", "task_done", say="Tidy the shelf")], source="schedule")
    def test_R03_normal(self):
        m = self.shelf(); n = last(); self.work(); N = server.news({"after": str(n)})["items"]; self.assertEqual(1, len(N)); self.assertTrue(N[0]["asks"]["approval"]); self.assertIn("needs your yes", N[0]["say"]); self.assertEqual([], self.did)
        self.ok(server.post("heard", {"n": N[0]["n"]})); self.ok(say("yes")); self.work(); self.assertEqual([1], self.did); self.assertEqual("done", store.get(m["id"])["status"])
    def test_R03_edge(self):
        m = self.shelf(); n = last(); self.work(); say("yes"); self.work(); self.assertEqual([], self.did, "a question nobody showed him"); i = server.news({"after": str(n)})["items"][0]; server.post("heard", {"n": i["n"]})
        self.later(1200); say("yes"); self.work(); self.assertEqual([], self.did, "after ten minutes a yes means something else"); server.post("heard", {"n": i["n"]}); self.ok(say("no")); self.work(); self.assertEqual([], self.did); self.assertNotIn(store.get(m["id"])["status"], missions.OPEN)

    # ---- R08 what runs by itself, by voice
    def test_R08_normal(self):
        self.fn("task_list", lambda ctx: {"say": "Two tasks need you."}); r = self.ok(say("Every morning at eight, show my tasks"), "every morning at 8:00 AM"); s = r["schedule"]; self.ok(say("What runs every morning?"), "show my tasks"); r = self.ok(say("Move show my tasks to 9"), "9:00 AM"); self.assertEqual("09:00", store.get(s["id"])["when"]["at"])
        t = missions.coming(store.get(s["id"])["when"]); missions.tick(t + 1); self.work(); self.assertTrue(any(x == "Two tasks need you." for x in told()), told()); self.ok(say("Stop every morning show my tasks"), "off"); self.assertFalse(store.get(s["id"])["on"]); self.assertEqual([], missions.tick(t + 86401)); self.ok(say("Turn show my tasks back on"), "on again"); self.assertTrue(store.get(s["id"])["on"])
    def test_R08_edge(self):
        say("Every morning at 8, show my tasks"); s = get("schedule")[0]; tomorrow = dt.datetime.combine(dt.date.today() + dt.timedelta(days=1), dt.time(8)).timestamp(); self.ok(say("Skip show my tasks tomorrow"), "I skip"); store.put("schedule", {"last": tomorrow - 3600}, id=s["id"]); self.assertEqual([], missions.tick(tomorrow + 5)); self.assertEqual(1, len(missions.tick(tomorrow + 86405)))
        say("Every friday at 8, show my tasks and start a 25 minute focus session"); r = say("Turn off show my tasks"); self.assertEqual("which", r["kind"]); self.assertEqual(2, len(r["choices"])); self.assertTrue(all(x["on"] for x in get("schedule"))); r = say("Turn on the lights"); self.assertNotEqual("job_change", r.get("did"))
        self.ok(say("Every hour remind me to drink water"), "every hour"); w = next(x for x in get("schedule") if "water" in x["title"]); store.meta("quiet", {"from": "00:00", "to": "23:59"}); missions.tick(missions.coming(w["when"]) + 1); self.work(); self.assertFalse(any("water" in x for x in told() + told("held")), "not in his quiet hours, and not saved up either")
    def test_run_at(self):
        self.fn("task_list", lambda ctx: {"say": "Two tasks need you."}); r = self.ok(say("At 6 pm tell me my open tasks")); self.assertEqual("run_at", r["did"]); self.assertEqual([], [x for x in told() if "Two tasks" in x]); missions.tick(r["next"] + 1); self.work(); self.assertIn("Two tasks need you.", told()); self.assertFalse(store.get(r["schedule"]["id"])["on"])
        r = self.ok(say("Start a 50 minute focus session in 20 minutes")); self.assertEqual("run_at", r["did"]); self.assertEqual([], get("event", what="focus")); r = say("What did we decide at 3?"); self.assertNotEqual("run_at", r.get("did"))

    # ---- R09 an agent by name, from anywhere
    def test_R09_normal(self):
        self.fn("edith_brief", lambda ctx: {"say": "Two drafts wait."}); r = self.ok(say("Edith, what is open?"), "Two drafts wait."); self.assertEqual("edith", r["agent"]); r = self.ok(say("Edith?")); self.assertIn("EDITH here", r["say"]); self.assertEqual("edith", r["agent"])
    def test_R09_edge(self):
        r = self.ok(say("Jarvis")); self.assertEqual("jarvis", r["agent"]); r = self.ok(say("Friday")); self.assertIn("FRIDAY here", r["say"]); t = self.ok(say("add a task to call the bank"))["task"]; r = self.ok(say("Move call the bank to Friday")); self.assertEqual("jarvis", r["agent"]); self.assertEqual(4, dt.datetime.fromisoformat(store.get(t["id"])["due"]).weekday()); say("please")

    # ---- R10 short, calm; no joke in a warning
    def test_R10_normal(self):
        self.ok(say("Be brief"), "Short from now on"); from core import tools_memory; self.assertEqual("short", tools_memory.style("answers")); self.ok(say("Talk more")); self.assertEqual("more detailed", tools_memory.style("answers")); self.ok(say("No jokes"), "Facts only"); self.assertEqual("serious", store.meta("manner"))
    def test_R10_edge(self):
        from core import brain; self.assertIn("never in a warning", brain.manner("jarvis")); store.meta("manner", "serious"); self.assertNotIn("light remark", brain.manner("jarvis"))

    # ---- R11 protocols by name
    def test_R11_normal(self):
        r = self.ok(say("Make a protocol called game time: add a task to stretch, then start a 50 minute focus session"), "game time"); self.assertEqual(["task_add", "focus_start"], [s["tool"] for s in get("routine")[0]["steps"]]); self.assertEqual([], get("event", what="focus"))
        self.ok(say("Game time")); self.work(); self.assertEqual(50, get("event", what="focus")[0]["minutes"]); self.ok(say("What protocols do you have?"), "game time"); self.ok(say("Change game time: start a 25 minute focus session"), "1 step now"); self.ok(say("Add a task to call the bank to the game time protocol"), "2 steps"); self.ok(say("Remove step 1 from game time"), "1 step now"); self.assertEqual(["task_add"], [s["tool"] for s in get("routine")[0]["steps"]])
        self.ok(say("Delete the game time protocol")); self.assertEqual([], get("routine")); self.ok(say("undo that")); self.assertEqual(1, len(get("routine"))); r = self.ok(say("Whenever I say lights out, start a 10 minute timer")); self.ok(say("lights out")); self.work(); self.assertEqual(1, len(get("timer")))
    def test_R11_edge(self):
        r = say("Make a protocol called show my tasks: start a 25 minute focus session"); self.assertFalse(r["ok"]); self.assertIn("is a command already", r["say"]); self.assertEqual([], get("routine")); r = say("Make a protocol called rocket: fly to the moon"); self.assertFalse(r["ok"]); self.assertEqual([], get("routine"))
        self.ok(say("Make a protocol called game time: start a 25 minute focus session")); r = say("Make a protocol called game time: add a task to stretch"); self.assertEqual("which", r["kind"]); self.assertEqual("focus_start", get("routine")[0]["steps"][0]["tool"]); self.ok(say("yes")); self.assertEqual("task_add", get("routine")[0]["steps"][0]["tool"]); self.assertEqual(1, len(get("routine")))
        a, b = (missions.start(t, [step("a", "task_list")], source="said") for t in ("One", "Two")); self.ok(say("Clean slate protocol"), "on hold"); self.assertEqual({"paused"}, {store.get(x["id"])["status"] for x in (a, b)}); self.assertTrue(get("routine"), "nothing is deleted")


if __name__ == "__main__": unittest.main()
