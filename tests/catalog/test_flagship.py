"""The five big sentences: ready for work, ready for a meeting, where I left off, the last proposal and what changed, what blocks the launch."""
import datetime as dt, json, os, pathlib, time, unittest
from unittest import mock
from tests.catalog.kit import Case, NOW, get, run, say
from core import context, missions, search as S, store, tools, tools_accounts as A, tools_mac


def P(kind, key=None, **d): c = d.pop("client", ""); s = d.pop("source", ""); return store.put(kind, d, key=key, client=c, source=s)


class Flagship(Case):
    def fn(self, name, f): p = mock.patch.dict(tools.TOOLS[name], fn=f, ready=None); p.start(); self.addCleanup(p.stop)
    def agents(self): self.fn("friday_brief", lambda ctx: {"say": "Trading is quiet."}); self.fn("edith_brief", lambda ctx: {"say": "Two drafts wait."})
    def steps(self, r): return {s["id"]: s for s in store.get(r["mission"])["steps"]}
    def files(self): store.meta("folders", [str(self.w["folder"])]); S.index(True)

    def test_the_power_goes_in_the_instant_the_timer_is_written(self):
        """the timer is on file, the step is not marked: it is finished once, without a question and without a second timer"""
        r = self.meet(); m = store.get(r["mission"]); store.db()
        S = [dict(s, status="done", ended=1.0) if s["id"] in ("edith", "task") else dict(s, status="running", since=0) if s["id"] == "timer" else dict(s, status="todo") for s in m["steps"]]; old = get("event", what="focus")
        [store.drop(x["id"]) for x in old]; t = next(s for s in S if s["id"] == "timer"); store.put("event", {"title": t["args"]["title"], "what": "focus", "status": "running", "start": "2026-12-30T09:00:00"}, by=t["by"]); store.put("mission", {"steps": S, "status": "running"}, id=m["id"])
        missions.recover(); now = {s["id"]: s for s in store.get(m["id"])["steps"]}; self.assertEqual("done", now["timer"]["status"]); self.assertIsNone(now["timer"].get("ask")); self.assertEqual(1, len([x for x in store.find("event") if x.get("what") == "focus"]))

    def test_J001_normal(self):
        self.agents(); store.meta("focus.minutes", 40); r = say("Get me ready for work."); self.work(); m = store.get(r["mission"]); s = self.steps(r); self.assertEqual("done", m["status"], m["steps"]); self.assertEqual({"day", "friday", "edith", "next", "timer"}, set(s)); self.assertIn("Price feed is 14 minutes old", m["answer"]); self.assertIn("Trading is quiet.", m["answer"]); self.assertIn("Two drafts wait.", m["answer"])
        o = s["next"]["out"]; self.assertTrue(o["open"].startswith("/")); f = get("event", what="focus")[0]; self.assertEqual((40, "running"), (f["minutes"], f["status"])); self.assertEqual(o["title"], f["title"]); self.assertGreaterEqual(s["next"]["since"], max(s[k]["ended"] for k in ("day", "friday", "edith")))
    def test_J001_edge(self):
        self.agents()
        def off(*a): raise tools.Refused("The calendar is not connected.", "not_ready")
        with mock.patch.object(A, "_need_calendar", off): self.fn("edith_brief", lambda ctx: off()); r = say("Get me ready for work."); self.work()
        m = store.get(r["mission"]); s = self.steps(r); self.assertEqual("done", s["next"]["status"]); self.assertIn("calendar is not connected", m["answer"]); self.assertIn("EDITH gave no answer", m["answer"]); self.assertEqual("running", get("event", what="focus")[0]["status"])

    def meet(self): r = say("Get me ready for the next client meeting."); return say("Maya Cole") if r.get("kind") == "which" else r
    def test_J002_normal(self):
        P("decision", title="Green booking button", why="She asked for it", client="garden"); r = self.meet(); self.work(); m = store.get(r["mission"]); self.assertEqual("done", m["status"], m["steps"]); b = get("brief", type="meeting")[0]; t = b["text"]; self.assertIn("mobile preview", t); self.assertIn("Green booking button", t); self.assertIn("[call: Call with Maya Cole]", t); self.assertIn("## EDITH", t); self.assertNotIn("No update.", t); self.assertNotIn("Lund", t); T = [x for x in get("task") if x["title"].startswith("Prepare for")]; self.assertEqual(1, len(T)); self.assertEqual(self.w["meeting"]["start"][:16], T[0]["due"][:16]); self.assertTrue(m["answer"]); self.assertIn(self.w["meeting"]["id"], [x["id"] for x in store.linked(b["id"])])
    def test_J002_edge(self):
        r = self.meet(); missions.work(); missions.work(); self.assertEqual(1, len([x for x in get("task") if x["title"].startswith("Prepare for")])); store.meta("project_now", None); say("show my tasks"); self.boot(); missions.recover() if hasattr(missions, "recover") else None; self.work(); self.assertEqual("done", store.get(r["mission"])["status"]); self.assertEqual(1, len([x for x in get("task") if x["title"].startswith("Prepare for")])); r2 = self.meet(); self.work(); self.assertEqual(r["mission"], r2["mission"], "asked twice, prepared once"); self.assertEqual(1, len([x for x in get("task") if x["title"].startswith("Prepare for")])); self.assertEqual(1, len(get("brief", type="meeting")))

    def test_J002_timer(self):
        store.meta("focus.minutes", 40); r = self.meet(); self.work(); self.meet(); self.boot(); self.work(); F = get("event", what="focus"); self.assertEqual([40], [f["minutes"] for f in F]); self.assertTrue(F[0]["title"].startswith("Prepare for Garden")); store.drop(F[0]["id"])
        store.put("event", {"start": NOW(minutes=14), "end": NOW(minutes=44)}, id=self.w["meeting"]["id"]); self.meet(); self.work(); f = get("event", what="focus")[0]; self.assertLess(f["minutes"], 10, "the timer ends before the meeting starts")
    def test_J002_no_calendar(self):
        """no calendar: he names the project, the rest works the same"""
        [store.purge(e["id"]) for e in get("event")]; store.meta("pulse:apple-calendar", None); r = say("Prepare me for my next client meeting"); self.assertEqual(("which", "project"), (r["kind"], r["slot"])); self.assertIn("not read a calendar", r["say"]); r = say("Garden site"); self.assertTrue(r.get("mission"), r); self.work(); m = store.get(r["mission"]); self.assertEqual("done", m["status"], m["steps"])
        b = get("brief", type="meeting")[0]; self.assertIn("mobile preview", b["text"]); self.assertIn("Garden site", b["title"]); self.assertEqual(1, len([x for x in get("task") if x["title"] == "Prepare for Garden site"])); self.assertEqual(1, len(get("event", what="focus")))

    def ago(self, r, s):
        with store.db() as c: c.execute("UPDATE records SET made=?, at=? WHERE id=?", (time.time() - s, time.time() - s, r["id"]))
    def left(self):
        self.files(); d = P("draft", title="New words for the website", body="Hi", client="garden"); store.meta("project_now", self.w["project"]["id"]); f = self.ok(run("focus_start", minutes=30))["focus"]; m = missions.start("Website text", [missions.step("a", "task_list"), missions.step("b", "today", {}, ["a"])], goal="Website text", source="said"); missions.work(); say("find preview"); chat = store.find("chat", limit=1)[0]
        for r in [x for x in store.find(None, limit=3000) if x["id"] != f["id"]]: self.ago(r, 7200)
        self.ago(chat, 7100); return d, f, m
    def test_J003_normal(self):
        d, f, m = self.left(); n = P("thread", title="Maya wrote again", box="agency", ids=[], msgs=[], last={"at": time.time(), "text": "x"}, who=[], state="needs you", client="garden"); self.boot(); r = self.ok(say("Pick up where I left off."), "Garden site", "New words for the website", "Website text, 1 of 2 steps done", "minutes", "Maya wrote again"); self.assertEqual(self.w["project"]["id"], r["project"]["id"]); self.assertEqual(d["id"], r["draft"]["id"]); self.assertEqual([m["id"]], [x["id"] for x in r["missions"]]); self.assertEqual([n["id"]], [x["id"] for x in r["changed"]]); self.assertTrue(r["files"]); self.assertEqual([], r["gone"]); self.assertIn("Nothing changed since then", say("Pick up where I left off.")["say"])
    def test_J003_edge(self): d, f, m = self.left(); x = next(x for x in get("file") if x["title"] == "Proposal v1.md"); pathlib.Path(x["path"]).unlink(); r = self.ok(say("Pick up where I left off."), "Proposal v1.md is no longer in its folder", "Garden site"); self.assertEqual(["Proposal v1.md"], [g["title"] for g in r["gone"]]); self.assertEqual(d["id"], r["draft"]["id"]); self.assertTrue(r["project"]); self.assertTrue(r["open"])

    def test_J004_normal(self):
        self.files(); store.meta("project_now", self.w["project"]["id"]); r = self.ok(say("Find the latest proposal and show what changed."), "Proposal v2.md", "Compared with Proposal v1.md", "nothing is sent"); self.assertTrue(r["changes"]); d = get("draft", type="mail")[0]; self.assertEqual({r["record"]["id"], r["before"]["id"]}, {x["id"] for x in store.linked(d["id"])}); self.assertIn(r["changes"][0]["now"], d["body"]); self.assertEqual("maya@garden.example", d["to"]); self.assertFalse(d["sent"]); self.assertTrue(r["open"])
    def test_J004_edge(self):
        g = self.w["folder"] / "Garden site"; (g / "Proposal v2 old copy.md").write_text("Old words, 3 pages"); os.utime(g / "Proposal v2 old copy.md", (time.time() + 50,) * 2); (g / "Proposal v3.md").write_text("Scope: 9 pages, not agreed"); self.files(); store.meta("project_now", self.w["project"]["id"]); v2 = next(x for x in get("file") if x["title"] == "Proposal v2.md"); context.keep(things=[{"id": v2["id"], "kind": "file", "title": v2["title"]}]); self.ok(say("Keep this as the approved proposal."))
        r = self.ok(say("Find the latest proposal and show what changed."), "The approved version is Proposal v2.md", "newer one that is not approved", "Proposal v3.md"); self.assertEqual(v2["id"], r["record"]["id"]); self.assertEqual("Proposal v1.md", r["before"]["title"])

    def launch(self): P("event", title="Garden launch", start=NOW(hours=24 * 9), end=NOW(hours=24 * 9 + 1), client="garden", busy=True, status="confirmed"); store.put("task", {"due": NOW(hours=-30)}, id=self.w["task"]["id"])
    def test_J020_normal(self):
        self.launch(); P("site", title="Garden & Stone", state="draft", client="garden"); self.fn("site_check", lambda ctx, site: {"say": "2 faults", "faults": [{"say": "The phone number is missing"}], "missing": ["Opening hours"]}); P("check", title="Booking form test", status="failed", text="The form gives no answer", project=self.w["project"]["id"], client="garden")
        r = self.ok(say("What is blocking the agency launch."), "Garden site", "mobile preview", "late since", "phone number is missing", "From the last call"); K = {b["kind"] for b in r["blockers"]}; self.assertTrue({"task", "site", "check"} <= K, K); self.assertIn("A test failed: Booking form test", [b["what"] for b in r["blockers"]]); self.assertTrue(r["next"]); m = store.get(r["mission"]["id"]); self.assertEqual("preview", m["status"]); n = len(get("task")); self.assertEqual(0, self.work()); self.assertEqual(n, len(get("task")), "only prepared"); self.assertTrue(any(s["tool"] == "event_plan" for s in m["steps"]), "a free hour from the calendar"); self.assertEqual(1, len(r["deadlines"]))
    def test_J020_edge(self):
        self.launch(); x = dt.date.today() + dt.timedelta(days=30); P("note", title="Mail from Maya", text=f"The launch is on {x:%B} {x.day}, {x.year}.", client="garden"); r = self.ok(say("What is blocking the agency launch."), "disagree on the date", "Which one counts", "Garden launch", "Mail from Maya"); self.assertEqual(2, len(r["deadlines"])); r = self.ok(say("the second one"), "Decided"); d = store.get(self.w["project"]["id"])["launch"]; self.assertIn(d, [q["day"] for q in [{"day": x.isoformat()}, {"day": (dt.datetime.now() + dt.timedelta(hours=24 * 9)).date().isoformat()}]]); r = self.ok(say("What is blocking the agency launch.")); self.assertNotIn("disagree", r["say"]); self.assertEqual([d], [q["day"] for q in r["deadlines"]])


if __name__ == "__main__": unittest.main()
