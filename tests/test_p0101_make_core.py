"""His feature orders and the second copy of his panels (core/tools_make.py): python3 -X utf8 -m tests.test_p0101_make_core"""
import json, re, time, unittest
from tests.catalog import kit
from core import store, tools, tools_make as M

ROOT = kit.ROOT; A = "Add a login to the planner page"; B = "Make the Kalshi page show yesterday too"
DOC = {"v": 1, "things": [{"id": "mpush1", "kind": "counter", "title": "Push-ups", "n": 40}, {"id": "mnote1", "kind": "note", "title": "Remember", "text": "zzwater the plants"}], "cmds": [{"id": "cnight1", "when": "good night", "steps": ["what is on tomorrow"]}], "look": {"colour": "red", "name": ""}}
def order(t=A, **k): return tools.call("make_order", {"title": t, **k})


class Orders(kit.Case):
    def test_written_down_once(self):
        r = self.ok(order(what="x", why="I drive at night", done=["Open Planner on your iPhone: a login is there.", "", 5, *["y"] * 9])); self.assertEqual("On your feature list: Add a login to the planner page.", r["say"]); self.assertEqual(("open", "I drive at night", 5), (r["order"]["status"], r["order"]["why"], len(r["order"]["done"])))
        r = self.ok(order("add a LOGIN to the planner page.")); self.assertTrue(r["again"]); self.assertEqual(1, len(store.find("feature")))
        with unittest.mock.patch.object(time, "time", lambda t=time.time(): t + 2 * 86400): self.assertNotIn("again", self.ok(order()))
    def test_what_is_never_written_down(self):
        for t in ("Make the bot buy 2 contracts at the open", "Add a button that arms atlas", "Build a page that places trades", "Turn on the bots from the home page", "go long nq"): r = order(t); self.assertEqual("denied", r["kind"], t)
        for t in ("Add a note: my password is hunter22",): self.assertEqual("denied", order(t)["kind"])
        self.assertFalse(tools.call("make_order", {"title": A}, mission="mission_x")["ok"]); self.assertEqual("which", order("  ")["kind"] if not order("  ")["ok"] else ""); self.assertEqual([], store.find("feature"))
        for t in ("Close the accounts tab by itself", "Add a counter to the trades page", "Show the sell price on the Kalshi page", "Sort the orders list by day"): self.ok(order(t))
    def test_the_list_by_voice(self):
        for s in ("show my feature orders", "what did I order for jarvis", "What features did I order?", "what did I ask Claude to build"): self.assertIn("no open feature orders", self.ok(kit.say(s))["say"], s)
        order(done=["Open Planner on your iPhone: a login is there."]); order(B)
        for s in ("show my feature orders", "hey jarvis, what did I order for jarvis?", "what did I order", "what are my open feature orders"): r = self.ok(kit.say(s)); self.assertIn("2 features on order", r["say"], s); self.assertIn("login", r["say"])
        r = self.ok(kit.say("is the login done?")); self.assertIn("is still open", r["say"]); self.assertIn("It is done when this is true: Open Planner", r["say"])
    def test_done_dropped_and_back(self):
        order(); order(B); self.assertIn("Done: Add a login", self.ok(kit.say("the login order is done"))["say"]); self.assertIn("marked done", self.ok(kit.say("is the login done"))["say"]); self.ok(kit.say("undo that")); self.assertIn("2 features", kit.say("show my feature orders")["say"])
        self.assertIn("Off the list: Make the Kalshi", self.ok(kit.say("drop the kalshi order"))["say"]); self.assertIn("1 feature on order", kit.say("show my feature orders")["say"]); self.ok(kit.say("undo that")); self.assertIn("2 features", kit.say("show my feature orders")["say"])
        r = tools.call("make_order_drop", {}); self.assertEqual("which", r["kind"]); self.assertEqual(2, len(r["choices"])); self.assertIn("no open feature order like that", tools.call("make_order_done", {"order": "the piano"})["say"])
    def test_by_voice_alone(self): self.assertIn("On your feature list: Add a dark map", self.ok(kit.say("order a feature: add a dark map to the home page"))["say"]); self.assertEqual(("make_order", {"title": "add sleep to the planner"}), tools.match("new feature request: add sleep to the planner"))


class Hears(kit.Case):
    def test_no_sentence_is_stolen(self):
        """every sentence of the catalog and of this folder's own talks means what it meant before, with no order and with two"""
        S = {x for r in kit.CATALOG.values() for v in r.values() if isinstance(v, str) for x in (v, *re.findall(r'"([^"]{4,160})"', v))}
        for f in ("test_everyday", "test_quick", "test_change", "test_short", "test_team", "test_tired", "test_moves", "test_handy", "test_lists"): S |= set(re.findall(r'"([A-Za-z][^"\\{}]{5,120})"', (ROOT / f"tests/catalog/{f}.py").read_text(encoding="utf-8")))
        S |= {"what did I order from Amazon", "is the coffee ready", "is the market open", "are the bots live", "cancel my order", "drop the milk", "forget the login", "the invoice is done", "is the proposal done", "show my orders", "what is my order status", "cancel the planner meeting", "is my page live", "is kalshi live", "is the login page live", "has Claude finished", "remove the kalshi task", "what is done", "is it done yet", "mark the preview task done", "the planner task is done"}
        for n in range(2):
            if n: order(); order(B)
            took = [s for s in S if (x := M.early_make(s))]; self.assertEqual([], took)
        self.assertGreater(len(S), 1200)


class Copy(kit.Case):
    def keep(self, d, **k): return tools.call("make_keep", {"doc": d, **k})
    def test_there_and_back(self):
        self.assertEqual((None, 0), tuple(tools.call("make_read")[k] for k in ("doc", "n"))); r = self.ok(self.keep(DOC)); self.assertTrue(r["kept"] and r["private"]); r = self.ok(tools.call("make_read")); self.assertEqual(DOC, r["doc"]); self.assertTrue(r["private"]); self.assertIn("3 things", r["say"]); self.assertNotIn("zzwater", r["say"])
    def test_an_empty_browser_takes_nothing_away(self):
        self.keep(DOC); none = {"v": 1, "things": [], "cmds": [], "look": {"colour": "", "name": ""}}; self.assertFalse(self.keep(none)["kept"]); self.assertEqual(DOC, tools.call("make_read")["doc"])
        self.assertTrue(self.keep(none, gone=True)["kept"]); self.assertEqual([], tools.call("make_read")["doc"]["things"]); self.assertEqual(DOC, tools.call("make_read", {"before": True})["doc"])
    def test_only_his_record(self):
        T = DOC["things"][0]; bad = [{"things": "x"}, {"evil": 1}, {"things": [{**T, "kind": "hologram"}]}, {"things": [{**T, "id": "../x"}]}, {"things": [T] * 25}, {"things": [1]}, {"things": [{**T, "title": "x" * 99}]}, {"cmds": [{"id": "cnight1", "when": "x", "steps": "rm"}]}, {"cmds": [{"id": "cnight1", "when": "x", "steps": [1]}]}, {"look": []}, {"things": [{**T, "n": float("nan")}]}, {"things": [{**T, "text": "x" * 300_001}]}]
        for d in bad: r = self.keep(d); self.assertFalse(r["ok"], str(d)[:80]); self.assertNotRegex(r["say"], r"Traceback|Error|make_keep failed")
        self.assertFalse(self.keep("x")["ok"]); self.assertFalse(tools.call("make_keep", {"doc": DOC}, mission="mission_x")["ok"]); self.assertFalse(tools.call("make_read", {}, mission="mission_x")["ok"]); self.assertEqual(0, tools.call("make_read")["n"])
    def test_private(self):
        """nothing that stands on a panel is found by a search, stands in the log, or comes back by "undo that" """
        order(); self.keep(DOC); self.assertEqual([], store.find(None, "zzwater")); self.assertNotIn("zzwater", json.dumps(store.logs(limit=500))); self.ok(kit.say("undo that")); self.assertEqual(DOC, tools.call("make_read")["doc"]); self.assertEqual([], M.open_())
    def test_the_same_kinds_as_the_page(self):
        s = (ROOT / "tools/web_public/jarvis/make/spec.js").read_text(encoding="utf-8"); self.assertEqual(list(M.KINDS), re.findall(r"'(\w+)'", re.search(r"export const KINDS = \[([^\]]+)\]", s)[1])); X = dict(re.findall(r"(\w+): (\d+)", re.search(r"export const MAX = \{([^}]+)\}", s)[1])); self.assertEqual(("24", "40"), (X["things"], X["cmds"]))


if __name__ == "__main__": unittest.main()
