"""python3 -m unittest tests.test_core_org     the clean-up runner, Today, search, projects and the page list. Everything runs on temporary folders (Linux): no Mac is touched."""
import json, os, pathlib, shutil, signal, subprocess, sys, tempfile, time, unittest, posixpath
TMP = pathlib.Path(tempfile.mkdtemp()).resolve(); HOME = TMP / "me"; HOME.mkdir()
os.environ.update(OLYMPUS_HOME=str(TMP / "olympus"), HOME=str(HOME))
from core import clean_mac as C, store, tools
tools.load(); from core import tools_org as O
ROOT = pathlib.Path(__file__).resolve().parent.parent; OLD = time.time() - 60 * 86400


def make(p, body="x", age=OLD): p = HOME / p; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(body if isinstance(body, bytes) else body.encode()); os.utime(p, (age, age)); return p
def tree(): return {str(p.relative_to(HOME)): (p.read_bytes() if p.is_file() and not p.is_symlink() else os.readlink(p) if p.is_symlink() else "dir", p.lstat().st_mtime_ns if not p.is_dir() else 0, p.lstat().st_ino) for p in sorted(HOME.rglob("*"))}
def yes(name, **a): r = tools.call(name, a); assert r.get("kind") == "waiting", r; tools.answer(r["approval"], True); return tools.call(name, a)


@unittest.skipIf(os.name == "nt", "the clean-up runner is for the Mac")
class Clean(unittest.TestCase):
    def setUp(self):
        shutil.rmtree(HOME); HOME.mkdir(); shutil.rmtree(store.home() / "clean", ignore_errors=True); store.meta("clean_folders", None); store.meta("stop", None)
        make("Downloads/report.pdf", "same bytes"); make("Downloads/Filed/report final.pdf", "same bytes"); make("Downloads/report (1).pdf", "same bytes"); make("Downloads/other.pdf", "SAME bytes")
        for n in range(4): make(f"Downloads/Screenshot 2026-10-0{n + 1} at 10.00.00.png", f"shot{n}")
        make("Downloads/tool.dmg", "disk"); make("Downloads/orders.csv", "a,b"); make("Downloads/Oak Street proposal.pdf", "offer"); make("Downloads/Work/Oak Street/readme.txt", "hi")
        self.p = store.put("project", {"title": "Oak Street", "folder": str(HOME / "Downloads/Work/Oak Street")}, key="oak-street"); yes("clean_folder_add", path=str(HOME / "Downloads"))
    def batch(self, kind): self.plan = C.preview(); return next(b for b in self.plan["batches"] if b["kind"] == kind)
    def go(self, kind): b = self.batch(kind); return C.run(self.plan["id"], b["n"], b["stamp"])
    def names(self, plan): return {pathlib.Path(i["from"]).name for b in plan["batches"] for i in b["items"]}

    def test_preview_moves_nothing_and_every_batch_undoes_to_the_byte(self):
        was = tree(); plan = C.preview(); self.assertEqual(was, tree()); self.assertEqual(["dup", "shot", "setup", "export", "project"], [b["kind"] for b in plan["batches"]])
        dup = plan["batches"][0]; self.assertEqual({"report.pdf", "report (1).pdf"}, {pathlib.Path(i["from"]).name for i in dup["items"]}); self.assertTrue(all(i["keep"].endswith("Filed/report final.pdf") for i in dup["items"])); self.assertEqual(10 * 2 + 4, plan["extra"])
        done = [yes("clean_run", plan=plan["id"], batch=b["n"], stamp=b["stamp"]) for b in plan["batches"]]; self.assertEqual([2, 4, 1, 1, 1], [r["report"]["moved"] for r in done])
        self.assertEqual("offer", (HOME / "Downloads/Work/Oak Street/Oak Street proposal.pdf").read_text()); self.assertEqual({v[1] for v in was.values()}, {v[1] for v in tree().values()})
        for r in reversed(done): self.assertTrue(yes("clean_undo", run=r["report"]["run"])["ok"])
        self.assertEqual(was, tree())
    def test_the_yes_covers_exactly_the_list_he_saw(self):
        b = self.batch("shot"); f = store.home() / "clean" / f"plan-{self.plan['id']}.json"; d = json.loads(f.read_text()); next(x for x in d["batches"] if x["kind"] == "shot")["items"][0]["from"] = str(HOME / "Downloads/other.pdf"); f.write_text(json.dumps(d))
        with self.assertRaises(C.Refused): C.run(self.plan["id"], b["n"], b["stamp"])
        with self.assertRaises(C.Refused): C.run("../../x", 1, "y")
        self.assertEqual("waiting", tools.call("clean_run", {"plan": self.plan["id"], "batch": b["n"], "stamp": b["stamp"]})["kind"]); self.assertTrue((HOME / "Downloads/other.pdf").exists())
    def test_what_must_stay_is_never_proposed(self):
        D = HOME / "Downloads"; shot = "Screenshot 2026-09-01 at 09.0{}.00.png"; keep = [make(f"Downloads/{n}", "k" * 9).name for n in ("passwords export.csv", "id_rsa", "server.pem", "my backup 2026.dmg", ".hidden.dmg", "half.dmg.part")]
        os.symlink(D / "tool.dmg", D / "link.dmg"); a = make("Downloads/linked.dmg", "L"); os.link(a, D / "Filed/twin.dmg"); make("Downloads/repo/.git/HEAD", "ref"); make("Downloads/repo/big.csv", "same bytes"); make("Downloads/Pics.photoslibrary/a.png", "same bytes"); make("Downloads/repo/page.html", f'<img src="/x/{shot.format(1).replace(" ", "%20")}">')
        make("Downloads/" + shot.format(1)); make("Downloads/" + shot.format(2), age=time.time()); held = open(make("Downloads/" + shot.format(3)))
        with open(D / "cloud.dmg", "wb") as f: f.truncate(5000)                                     # size without a single block on the disk = what a cloud placeholder looks like
        os.utime(D / "cloud.dmg", (OLD, OLD)); plan = C.preview(); held.close(); got = self.names(plan); self.assertFalse(got & {*keep, "link.dmg", "linked.dmg", "cloud.dmg", "big.csv", "a.png", *(shot.format(i) for i in (1, 2, 3))}, got)
        left = {pathlib.Path(p).name: w for p, w in plan["left"]}; self.assertIn("points at it", left[shot.format(1)]); self.assertIn("last day", left[shot.format(2)]); self.assertIn("open", left[shot.format(3)]); self.assertNotIn("password", json.dumps(plan["left"])); self.assertEqual(1, plan["folders"][0]["left"]["only in the cloud"])
    def test_closed_folders(self):
        make("Library/x/a"); make(".ssh/a"); make("code/.git/HEAD"); make("code/sub/a"); os.symlink("/etc", HOME / "etc")
        for p in ("", "Library/x", ".ssh", "code", "code/sub", "etc", "nope", "../.."): self.assertEqual("bad_input", self.refused(HOME / p), p)
        make("Library/CloudStorage/Drive/a.dmg"); self.assertTrue(C.allowed(HOME / "Library/CloudStorage/Drive")); store.meta("clean_folders", [str(HOME / "Library/CloudStorage/Drive")]); self.assertEqual([], C.preview()["batches"])
    def refused(self, p):
        try: C.allowed(p); return "allowed"
        except C.Refused as e: return e.kind
    def test_changed_since_the_preview(self):
        b = self.batch("shot"); f = [pathlib.Path(i["from"]) for i in b["items"]]; to = pathlib.Path(b["items"][3]["to"]); f[0].write_text("edited"); f[1].unlink(); to.parent.mkdir(parents=True); to.write_text("mine"); os.symlink("/etc/hostname", f[1])
        r = C.run(self.plan["id"], b["n"], b["stamp"]); self.assertEqual((1, 3), (r["moved"], len(r["left"]))); self.assertEqual(("mine", "edited"), (to.read_text(), f[0].read_text())); self.assertTrue(f[3].exists())
        d = self.batch("dup"); (HOME / "Downloads/Filed/report final.pdf").write_text("same Bytes"); self.assertEqual(0, C.run(self.plan["id"], d["n"], d["stamp"])["moved"])
        e = self.batch("setup"); shutil.rmtree(HOME / "Downloads/Olympus Archive", ignore_errors=True); (HOME / "away").mkdir(); os.symlink(HOME / "away", HOME / "Downloads/Olympus Archive"); self.assertEqual(0, C.run(self.plan["id"], e["n"], e["stamp"])["moved"]); self.assertEqual([], list((HOME / "away").iterdir()))
    def test_same_name_twice_and_strange_names(self):
        make("Downloads/Screenshots/2026-10/x"); m = time.strftime("%Y-%m", time.localtime(OLD)); make(f"Downloads/Screenshots/{m}/SCREENSHOT 2026-10-01 at 10.00.00.png", "older"); odd = make("Downloads/Screenshot é\n\"q\" 'z'.png", "odd"); was = tree()
        r = self.go("shot"); self.assertEqual(5, r["moved"]); self.assertEqual("older", (HOME / f"Downloads/Screenshots/{m}/SCREENSHOT 2026-10-01 at 10.00.00.png").read_text()); self.assertTrue((HOME / f"Downloads/Screenshots/{m}/Screenshot 2026-10-01 at 10.00.00 2.png").exists()); self.assertFalse(odd.exists()); C.undo(r["run"]); self.assertEqual(was, tree())
    def test_never_replaces(self):
        a, b = make("a", "1"), make("b", "2")
        with self.assertRaises(FileExistsError): C.move(a, b)
        self.assertEqual("12", a.read_text() + b.read_text())
    def test_killed_in_the_middle(self):
        """a real SIGKILL just before and just after a move, in the run and in the undo"""
        code = "import os,signal,sys\nfrom core import clean_mac as C\nn,after,what=int(sys.argv[1]),sys.argv[2]=='after',sys.argv[3:]\nreal,k=C.move,[0]\ndef m(a,b):\n k[0]+=1\n if k[0]==n and not after: os.kill(os.getpid(),signal.SIGKILL)\n real(a,b)\n if k[0]==n: os.kill(os.getpid(),signal.SIGKILL)\nC.move=m\nC.undo(what[0]) if len(what)==1 else C.run(what[0],int(what[1]),what[2])"
        kill = lambda *a: self.assertEqual(-signal.SIGKILL, subprocess.run([sys.executable, "-c", code, *map(str, a)], cwd=ROOT).returncode)
        was = tree()
        for when, there in (("before", 1), ("after", 2)):
            b = self.batch("shot"); kill(2, when, self.plan["id"], b["n"], b["stamp"]); rid = f"run-{self.plan['id']}-{b['n']}"; self.assertEqual((there, 4 - there), (C.report(rid)["moved"], C.report(rid)["todo"]))
            with open(store.home() / "clean" / f"{rid}.jsonl", "a") as f: f.write('{"i": 3, "s": "mo')   # and the last line torn in half
            r = C.run(self.plan["id"], b["n"], b["stamp"]); self.assertEqual((4, 0), (r["moved"], r["todo"])); kill(2, when, rid); self.assertEqual(there, C.report(rid)["back"]); C.undo(rid); self.assertEqual(4, C.report(rid)["back"]); self.assertEqual(was, tree())
        b = self.batch("shot"); kill(3, "after", self.plan["id"], b["n"], b["stamp"]); out = subprocess.run([sys.executable, "-m", "core.clean_mac", "undo", f"run-{self.plan['id']}-{b['n']}"], cwd=ROOT, capture_output=True, text=True); self.assertIn("3 back", out.stdout + out.stderr); self.assertEqual(was, tree())
    def test_undo_meets_a_new_file_and_the_stop_switch(self):
        r = self.go("shot"); p = make("Downloads/Screenshot 2026-10-01 at 10.00.00.png", "new"); u = C.undo(r["run"]); self.assertEqual((3, 1), (u["back"], u["moved"])); self.assertEqual("new", p.read_text()); p.unlink(); self.assertEqual(4, C.undo(r["run"])["back"])
        b = self.batch("shot"); n = []; r = C.run(self.plan["id"], b["n"], b["stamp"], lambda: len(n) == 2 or n.append(1)); self.assertEqual((2, 2), (r["moved"], r["todo"])); store.meta("stop", True); self.assertEqual("stopped", tools.call("clean_undo", {"run": r["run"]})["kind"]); store.meta("stop", None); C.undo(r["run"])


class Org(unittest.TestCase):
    @classmethod
    def tearDownClass(cls): cls.setUp(cls)          # leaves the shared store empty for the next test file
    def setUp(self):
        with store.db() as c: [c.execute(f"DELETE FROM {t}") for t in ("records", "links", "words", "log", "revisions", "meta")]
        self.site = {"business/decisions.json": {"todo": [{"id": "pc", "what": "Turn the computer on", "do": "Press the button", "until": "2099-01-01"}, {"id": "old", "what": "Gone", "until": "2020-01-01"}]},
                     "renaissance/trading_state.json": {"pause": {"until": "2099-01-01", "keepalive": True}}, "board/board.json": {"accounts": [{"status": "live", "src_t": time.time() - 3 * 86400}]}}; O.site = self.site.get
    def run_(self, name, **a): r = tools.call(name, a); self.assertTrue(r["ok"], r); return r
    def task(self, title, days=0, **d): return store.put("task", {"title": title, "status": "open", "due": O.iso(O.dt.datetime.now() + O.dt.timedelta(days=days)), **d})

    def test_today_ranks_and_says_how_old(self):
        self.task("late one", -2); self.task("next month", 30); store.put("task", {"title": "sample", "status": "open", "due": "2020-01-01T10:00+00:00"}, scope="sample"); l = store.put("lead", {"name": "Oak", "follow": "2020-01-01T10:00+00:00"}); store.put("lead", {"name": "Quiet"})
        r = self.run_("today"); self.assertEqual(["Oak", "late one"], [i["title"] for i in r["items"]]); self.assertEqual({"next month", "Turn the computer on"}, {i["title"] for i in r["later"]}); self.assertIn("off until Thu Jan 1, 2099", r["trading"][0]["title"]); self.assertEqual(("old", True), (r["trading"][1]["state"], "3 days ago" in r["trading"][1]["title"]))
        t = self.task("Call Oak", -1); store.link(t["id"], l["id"]); self.assertNotIn("Oak", [i["title"] for i in self.run_("today")["items"]])       # the follow-up and its task are one line
        tools.call("clean_undo", {"run": "x"}); self.assertEqual("approval", self.run_("today")["items"][0]["kind"])
        O.site = lambda p: None; self.assertEqual([], self.run_("today")["trading"])
    def test_the_sites_list_is_one_task(self):
        self.run_("today"); t = store.find("task", "computer")[0]; self.run_("task_done", task=t["id"]); self.run_("today"); self.assertEqual("done", store.get(t["id"])["status"]); self.assertEqual(1, len(store.find("task")))
        self.site["business/decisions.json"]["todo"] = [{"id": "new", "what": "Other", "until": "2099-01-01"}]; self.run_("today"); n = store.find("task", "other")[0]; self.site["business/decisions.json"]["todo"] = []; self.run_("today"); self.assertEqual("done", store.get(n["id"])["status"])
    def test_planner_and_records_are_one_list(self):
        self.site.clear(); a = self.task("From JARVIS", 1); P = [{"id": "t1", "text": "Call the bank", "due": "2099-03-01", "time": "", "done": False, "dept": "money"}, {"id": "t2", "text": "old", "done": True}, {"text": "no id"}, "x"]
        r = self.run_("tasks_sync", tasks=P); self.assertEqual([a["id"]], [c["id"] for c in r["change"]]); t = store.find("task", "bank")[0]; self.assertEqual(("money", "23:59"), (t["room"], t["due"][11:16])); P = [P[0], {**r["change"][0]}]; had = r["have"]; self.assertEqual(([], had), (lambda x: (x["change"], x["have"]))(self.run_("tasks_sync", tasks=P, had=had))); self.assertEqual(2, len(store.find("task")))
        self.run_("task_done", task=t["id"]); r = self.run_("tasks_sync", tasks=P, had=had); self.assertEqual([("t1", True)], [(c["id"], c["done"]) for c in r["change"]]); P[0]["done"] = True                      # done here -> done there
        P[1]["done"] = True; self.run_("tasks_sync", tasks=P, had=had); self.assertEqual("done", store.get(a["id"])["status"]); P[0]["done"] = False; self.run_("tasks_sync", tasks=P, had=had); self.assertEqual("open", store.get(t["id"])["status"])
        self.run_("task_set", task=t["id"], due="2099-04-02"); P[0]["text"] = "Call the bank again"; c = self.run_("tasks_sync", tasks=P, had=had)["change"][0]; self.assertEqual(("Call the bank again", "2099-04-02", ""), (c["text"], c["due"], c["time"])); P[0].update(c)     # both sides changed something: both stay
        self.assertEqual(["t1"], [c["id"] for c in self.run_("tasks_sync", tasks=[], had=[])["change"]]); self.assertIsNone(store.get(t["id"])["gone"])      # an empty new browser deletes nothing
        self.run_("tasks_sync", tasks=[P[1]], had=had); self.assertTrue(store.get(t["id"])["gone"]); self.assertEqual(["t1"], self.run_("tasks_sync", tasks=P, had=had)["remove"])
    def test_search_keeps_clients_and_samples_apart(self):
        store.put("note", {"title": "Roof offer"}, client="oak"); store.put("note", {"title": "Roof price"}, client="elm"); store.put("note", {"title": "Roof sample"}, scope="sample")
        self.assertEqual(["Roof offer"], [i["title"] for i in self.run_("find_all", q="roof", client="oak")["items"]]); self.assertEqual({"Roof offer", "Roof price"}, {i["title"] for i in self.run_("find_all", q="roof")["items"] if i["kind"] == "note"}); r = self.run_("find_all", q="replay")["items"]; self.assertEqual("/nq/replay.html", r[0]["open"]); self.assertFalse(tools.call("find_all", {"q": "?!"})["ok"])
    def test_get_me_ready_and_come_back_after_a_restart(self):
        shutil.rmtree(HOME); HOME.mkdir(); make("Work/oak/plan.txt", "x"); make("Work/oak/.env", "k"); store.meta("clean_folders", [str(HOME / "Work")]); make("secret.txt")
        self.run_("project_save", title="Oak site", client="oak", folder=str(HOME / "Work/oak"), links=[{"name": "Preview", "url": "https://oak.example/"}], next="Send the draft"); self.run_("project_add", project="Oak site", title="Blue, not green"); self.run_("project_add", project="Oak site", kind="task", title="Pick photos", due="tomorrow"); self.run_("project_add", project="Oak site", kind="file", path=str(HOME / "Work/oak/plan.txt"))
        self.assertEqual("bad_input", tools.call("project_add", {"project": "Oak site", "kind": "file", "path": str(HOME / "secret.txt")})["kind"]); x = store.put("note", {"title": "Elm's secret"}, client="elm"); self.assertEqual("denied", tools.call("project_add", {"project": "Oak site", "id": x["id"]})["kind"]); store.link(x["id"], store.find("project")[0]["id"]); self.assertEqual("bad_input", tools.call("project_save", {"title": "z", "links": [{"url": "javascript:alert(1)"}]})["kind"])
        self.assertEqual("project_ready", tools.match("Get me ready for the Oak site project")[0]); r = self.run_("project_ready", project="oak site"); self.assertEqual(("Send the draft", ["Pick photos"], ["Blue, not green"], ["plan.txt"]), (r["next"], [t["title"] for t in r["tasks"]], [d["title"] for d in r["decisions"]], [f["title"] for f in r["files"]])); self.assertNotIn("Elm", json.dumps(r)); self.assertIn("another client", r["say"]); self.assertEqual("Oak site", self.run_("project_ready")["project"]["title"])
        self.run_("project_save", title="Oak Site", client="oak", links=[{"name": "Code", "url": "https://code.example/"}]); self.assertEqual((1, 2), (len(store.find("project")), len(store.find("project")[0]["links"])))
    def test_his_words_reach_the_right_tool(self):
        for text, name in (("what is on today", "today"), ("What matters today?", "today"), ("what's waiting for me", "inbox"), ("clean up my Mac", "clean_preview"), ("organize my downloads", "clean_preview"), ("how full is my desktop", "clean_look"), ("undo the last clean-up", "clean_history"), ("which folders may you look in", "clean_folders"),
                           ("let the clean-up look in ~/Downloads", "clean_folder_add"), ("weekly tidy-up", "week_tidy"), ("search everything for oak", "find_all"), ("start a project called Oak site", "project_save"), ("move call the bank to friday", "task_set"), ("add a task to call Bo", "task_add")): self.assertEqual(name, (tools.match(text) or [None])[0], text)
    def test_weekly_tidy_up(self):
        self.assertIn("All in order", self.run_("week_tidy")["say"]); self.task("forgotten", -9); [store.put("contact", {"name": n, "phone": p}) for n, p in (("Ann", "(555) 010-1234"), ("Anne", "+1 555 010 1234"), ("Bo", ""), ("Cy", ""))]; store.put("connection", {"name": "Mail", "status": "expired"}); p = store.put("project", {"title": "Dusty"})
        with store.db() as c: c.execute("UPDATE records SET at=at-3e6 WHERE id=?", (p["id"],))
        got = {i["title"]: i["items"] for i in self.run_("week_tidy")["items"]}; self.assertEqual({"Projects nobody touched for 3 weeks": ["Dusty"], "Tasks more than a week late": ["forgotten"], "Connections that need you": ["Mail"], "People saved twice": ["Ann and Anne"]}, got)
    def test_the_page_list_is_in_step_with_the_site(self):
        """a new page = one line in renaissance/rooms.js and one in core/rooms.json"""
        import re
        web = ROOT / "tools/web_public"; R = O.ROOMS; self.assertEqual(len(R), len({r["id"] for r in R})); self.assertEqual({"home", "trading", "data", "jarvis", "planner", "money", "prop-accounts", "agency", "personal"}, set(O.PAGE)); self.assertEqual([], [r["file"] for r in R if not (web / r["file"].split("#")[0].split("?")[0]).is_file()])
        have = {r["file"].split("#")[0].split("?")[0] for r in R if not r.get("hidden")}; m = json.loads(re.search(r"/\*ROOMS\*/(.*?)/\*END ROOMS\*/", (web / "renaissance/rooms.js").read_text(), re.S)[1])
        for i in (i for r in m for i in r["items"]): f = posixpath.normpath("renaissance/" + i["href"].split("#")[0].split("?")[0]); f += "/index.html" if (web / f).is_dir() else ""; self.assertIn(f, have)


if __name__ == "__main__": unittest.main()
