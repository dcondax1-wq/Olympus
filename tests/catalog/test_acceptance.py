"""The owner's acceptance tests (the ones for the engine, 2 to 9), in his own words, on the invented world. Each has the normal way and the way it goes wrong. 1 and 10 are about the page: tests/catalog/*.cjs."""
import datetime as dt, json, os, pathlib, time, unittest
from unittest import mock
from core import brain, connections as C, context, missions, planner, server, store, tools, tools_mac, tools_watch, views
from core.tools import Refused
from tests.catalog.kit import NOW, Case, ai, cal, get, mail, run, say, yes

class Acceptance(Case):
    def approve(self): from core import search; store.meta("folders", [str(self.w["folder"])]); search.index(True)
    def last(self): return store.find("mission", limit=1)[0]
    def tool(self, name, fn, level="write"): tools.tool(name, name.replace("_", " "), "Missions and memory", level, {})(fn); self.addCleanup(tools.TOOLS.pop, name, None)

    TWO = "Start a 25-minute focus session and add a task to review the client proposal."
    def test_A02_normal(self):
        self.ok(say(self.TWO), "2 steps"); self.work(); f = tools_mac.focus(); self.assertTrue(f and 24 * 60 < f["ends"] - time.time() <= 25 * 60, f); T = [t for t in get("task") if "review the client proposal" in t["title"].lower()]; self.assertEqual(1, len(T))
        self.assertIn(T[0]["id"], str(run("today")), "in Today"); r = run("tasks_sync", tasks=[], had=[]); self.assertIn("review the client proposal", str(r).lower(), "and in the Planner, the same one")
    def test_A02_edge(self):
        """the same words again: one timer, one task, and it says so"""
        say(self.TWO); self.work(); end = tools_mac.focus()["ends"]; say(self.TWO); self.work(); self.assertEqual(end, tools_mac.focus()["ends"]); self.assertEqual(1, len(store.find("event", what="focus"))); self.assertEqual(1, len([t for t in get("task") if "review the client proposal" in t["title"].lower()])); self.assertIn("Already", str([s["out"]["say"] for s in self.last()["steps"]]))

    def test_A03_normal(self):
        mail("Booking page", ("Maya Cole <maya@garden.example>", "Can you send me the preview today?", 3)); store.put("task", {"title": "Send the price list", "status": "open", "due": NOW(days=-1)}, client="lund")
        r = self.ok(say("What needs my attention?"), "Send the price list", "Price feed is 14 minutes old", "Garden & Stone: website call", "Booking page"); self.assertEqual({"Calendar", "Tasks", "FRIDAY", "EDITH"}, set(r["from"])); self.assertTrue(all(store.get(x["id"]) for x in r["needs"]), "each leads to its source"); self.assertEqual([x["id"] for x in r["needs"]], list(dict.fromkeys(x["id"] for x in r["needs"])), "nothing twice")
    def test_A03_edge(self):
        """nothing connected: it does not say that all is well"""
        for k in ("task", "event", "incident", "call"): [store.drop(x["id"]) for x in get(k)]
        store.meta("pulse:apple-calendar", {}); r = self.ok(say("What needs my attention?"), "Nothing needs you right now, as far as I can see", "No calendar is connected", "No mailbox is read here", "FRIDAY has no trading record"); self.assertEqual([], r["needs"]); self.assertEqual(3, len(r["gaps"]))

    def three(self): self.did = []; [self.tool(f"acc_{n}", lambda ctx, n=n: self.did.append(n) or {"say": f"{n} done"}) for n in ("one", "two", "three")]; return missions.start("Three steps", [missions.step("a", "acc_one"), missions.step("b", "acc_two", {}, ["a"]), missions.step("c", "acc_three", {}, ["b"])], source="said")["id"]
    def test_A04_normal(self):
        m = self.three(); missions.work(); self.ok(say("Pause the mission")); self.work(); self.assertEqual(["one"], self.did); self.boot(); self.work(); self.assertEqual(["one"], self.did, "switched off and on: it stays paused"); self.ok(say("Resume the mission")); self.work(); self.assertEqual(["one", "two", "three"], self.did); self.assertEqual("done", store.get(m)["status"])
    def test_A04_edge(self):
        m = self.three(); missions.work(); self.ok(say("Cancel the mission")); self.work(); self.boot(); self.work(); self.assertEqual(["one"], self.did); self.assertEqual("cancelled", store.get(m)["status"]); say("Resume the mission"); self.work(); self.assertEqual(["one"], self.did, "cancelled stays cancelled")

    def test_A05_normal(self):
        self.approve(); r = self.ok(say("Find the file about two revision rounds"), "Proposal v2.md"); r = self.ok(say("Open the first one"), "Proposal v2.md"); src = r["record"]["id"] if r.get("record") else r["items"][0]["id"]
        r = self.ok(say("Make a report from it and link it to the garden project"), "Garden site", "names its source"); self.assertIn("Proposal v2.md", r["text"]); self.assertIn("$1,800", r["text"]); L = {x["id"] for x in store.linked(r["doc"])}; self.assertIn(self.w["project"]["id"], L); self.assertTrue({src, r["source"]} & L); self.assertIn("Price: $1,800", (self.w["folder"] / "Garden site" / "Proposal v2.md").read_text(), "the source stays as it was")
    def test_A05_edge(self):
        """outside the folder he approved, by path, by a link, and by approving the whole computer"""
        self.approve(); secret = self.home / "Private" / "pay.txt"; secret.parent.mkdir(); secret.write_text("salary list 4711"); os.symlink(secret, self.w["folder"] / "Garden site" / "harmless.txt")
        for s in (f"Read the file {secret}", f"Open {self.w['folder']}/Garden site/harmless.txt", f"Open {self.w['folder']}/../Private/pay.txt"): r = say(s); self.assertFalse(r["ok"], s); self.assertIn("not in a folder you approved", r["say"]); self.assertNotIn("4711", str(r))
        self.assertNotIn("4711", str(say("Find the file about the salary list"))); r = say("Approve the folder /etc"); r = yes(r) if r.get("approval") else r; self.assertFalse(r["ok"]); self.assertEqual([str(self.w["folder"])], store.meta("folders"))

    BOTH = "Ask EDITH for a client draft and FRIDAY for a read-only status check, and bring both into one JARVIS brief."
    def test_A06_normal(self):
        from friday import journal as J; from tests.catalog.test_trade import ev
        J.add([ev("beat")]); store.meta("friday", {"at": time.time(), "events": 1, "last": time.time(), "bars": "", "refused": 0, "notes": []}); self.ok(say(self.BOTH), "3 steps"); self.work(); m = self.last(); self.assertEqual("done", m["status"], m); self.assertEqual(["edith", "friday", "jarvis"], [s["by"] for s in m["steps"]]); b = get("brief")[0]; self.assertIn("(EDITH)", b["text"]); self.assertIn("(FRIDAY)", b["text"]); self.assertIn("not sent", b["text"]); d = get("draft")[0]; self.assertFalse(d["sent"]); self.assertEqual("edith", d["by"]); self.assertIn(m["steps"][1]["out"]["say"][:40], b["text"])
    def test_A06_edge(self):
        """FRIDAY has nothing: the brief says so and EDITH's part still comes; an order hidden in FRIDAY's part does not start"""
        self.ok(say(self.BOTH)); self.work(); b = get("brief")[0]; self.assertIn("## No answer", b["text"]); self.assertIn("not read yet", b["text"]); self.assertIn("(EDITH)", b["text"]); n = len(get("mission")); r = say("Ask FRIDAY to stop the bots and EDITH for a client draft"); self.assertFalse(r["ok"]); self.assertIn("only reads", r["say"]); self.assertEqual(n, len(get("mission")))

    def test_A07_normal(self):
        cal("Work", dt.datetime.now().astimezone() + dt.timedelta(days=40)); hour = lambda r: dt.datetime.fromisoformat(r["start"]).hour; ask = "Find me 30 minutes for a call next week"; self.ok(say("I prefer calls in the afternoon")); a = self.ok(say(ask), "as you like it"); self.assertGreaterEqual(hour(a), 12)
        self.ok(say("No, I prefer calls in the morning"), "It replaces"); b = self.ok(say(ask), "as you like it"); self.assertLess(hour(b), 12); self.ok(say("When do I like my calls?"), "in the morning")
    def test_A07_edge(self):
        """forgotten is gone: from the answers, the search and the next plan"""
        cal("Work", dt.datetime.now().astimezone() + dt.timedelta(days=40)); say("I prefer calls in the afternoon"); self.ok(say("Forget that I prefer calls in the afternoon"), "Forgotten"); self.ok(say("When do I like my calls?"), "not told me"); r = self.ok(say("Find me 30 minutes for a call next week")); self.assertEqual("", r["why"]); self.assertNotIn("afternoon", str(say("Find everything about calls in the afternoon").get("items")))


if __name__ == "__main__": unittest.main()
