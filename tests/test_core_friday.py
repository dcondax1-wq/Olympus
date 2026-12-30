"""FRIDAY: the shared record, checks, replay, incidents, experiments, tools and the screen. Records made up here are samples; the tests named real_* read the repo's own files.   python -X utf8 tests/test_core_friday.py"""
import ast, datetime as dt, functools, http.server, json, os, pathlib, random, shutil, subprocess, sys, tempfile, threading, types, unittest

os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp(prefix="friday-"); ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from core import store, tools  # noqa: E402
from friday import book as B, checks, journal as J, learn, replay as R, sources, strategies, venues as V  # noqa: E402

T0 = 1797861600                                                                                          # Mon 2026-12-21 09:00 ET
at = lambda day, h: int(dt.datetime.fromisoformat(f"{day}T{h}").replace(tzinfo=V.cme_calendar.ET).timestamp())
ev = lambda type, t, acct="a", env="sim", **k: J.event(type, T0 + t, k.pop("source", "sample"), env, acct=acct, instrument=k.pop("instrument", "MNQ"), **k)
fill = lambda t, side, qty, px, id, **k: ev("fill", t, by="broker", side=side, qty=qty, price=px, fill=id, **k)
found = lambda events, check, now=T0 + 3600, env="sim": [f for f in checks.run(events, now, env) if f["check"] == check]
BOTH = {"sim-1": {"LIT": 1, "ATLAS": 2}, "sim-2": {"ATLAS": 1}}
@functools.lru_cache(None)
def bars(day, cut=()): return R.feed(day, cut=cut)
def sim(day="2026-12-21", accounts=BOTH, names=("LIT", "ATLAS"), faults=(), cut=(), **k): f = bars(day, cut); e = R.run(list(names), f, accounts, faults, **k); return e, checks.run(e, f["now"], "sim")


class Record(unittest.TestCase):
    def test_the_same_event_twice_is_one_and_a_correction_stands_beside_it(self):
        a, x = fill(0, "buy", 1, 100, "f1", acct="t1", decision="d"), fill(0, "buy", 1, 101, "f1", acct="t1", decision="d"); r = [J.add([e], "test") for e in (a, a, x)]
        self.assertEqual([(q["new"], q["same"], q["corrected"]) for q in r], [(1, 0, 0), (0, 1, 0), (0, 0, 1)]); self.assertEqual(len([e for e in J.load("test", current=False) if e["acct"] == "t1"]), 2)
        now = [e for e in J.load("test") if e["acct"] == "t1"]; self.assertEqual([(e["data"]["price"], e["at"], e["by"]) for e in now], [(101, T0, "broker")])           # the event's own time and speaker, not the store's

    def test_two_markets_settling_in_one_second_are_two_events(self):
        s = lambda i: J.event("settle", T0, "sample", "paper", venue="kalshi", acct="k", instrument=i, result="yes"); self.assertNotEqual(s("KXA")["uid"], s("KXB")["uid"])

    def test_late_and_unusable_events_are_counted(self):
        r = J.add([fill(0, "buy", 1, 100, "f9", acct="t2", seen=T0 + 900), J.Bad("a line without a time")], "test"); self.assertEqual((r["late"], len(r["refused"])), (1, 1))
        for bad in (lambda: ev("fill", 0, side="buy", qty=1, price=1), lambda: ev("nonsense", 0), lambda: J.event("quote", None, "s", "sim"), lambda: J.event("quote", 0, "s", "real money")): self.assertRaises(J.Bad, bad)

    def test_order_of_arrival_does_not_matter(self):
        e = [fill(0, "buy", 2, 100, "1", decision="d"), fill(9, "sell", 1, 110, "2", decision="d"), fill(9, "sell", 1, 120, "3", decision="d")]; want = B.book(e)["positions"]
        for _ in range(5): random.shuffle(e); self.assertEqual(B.book(e)["positions"], want)

    def test_simulation_paper_and_live_never_mix(self):
        e = [fill(0, "buy", 1, 100, "1", env=x) for x in ("sim", "paper", "live")]; self.assertEqual({k[0]: p["qty"] for k, p in B.book(e)["positions"].items()}, {"sim": 1, "paper": 1, "live": 1})
        slow = [ev("beat", 0, env="live", source="pc")]; self.assertTrue(checks.run(slow, T0 + 9e4, "live")); self.assertFalse(checks.run(slow, T0 + 9e4, "sim"))


class Markets(unittest.TestCase):
    def test_futures(self):
        v = V.get("futures"); self.assertEqual(v.money("MNQ", 1, 1, 27927, 27871.75) - 2 * v.fee("MNQ", 1, 27927), -112.4); self.assertTrue(v.good_price("MNQ", 27871.75)); self.assertFalse(v.good_price("MNQ", 27871.8))
        self.assertEqual([v.open_at(at(d, h)) for d, h in (("2026-12-21", "10:00"), ("2026-12-19", "10:00"), ("2026-12-21", "17:30"), ("2026-12-20", "17:30"), ("2026-12-20", "18:05"), ("2026-12-25", "10:00"))], [True, False, False, False, True, False])

    def test_expiry_is_the_exchanges(self):
        from engine import contracts as C
        for i in ("MNQ 03-27", "ES 12-26", "NQ 06-26", "MES 09-27"): self.assertEqual(V.get("futures").parse(i)["expires"], C.expiry(C.code(i.split()[0].lstrip("M"), i)).isoformat())

    def test_a_kalshi_event_that_waits_stays_pending_until_it_settles(self):
        k = dict(venue="kalshi", acct="k", env="paper"); ask = J.event("decision", T0, "sample", instrument="KXTEST-1:yes", side="buy", qty=10, entry=.4, decision="r1", **k); buy = J.event("fill", T0, "sample", by="broker", instrument="KXTEST-1:yes", side="buy", qty=10, price=.4, fill="k1", decision="r1", **k); b = B.book([buy]); self.assertEqual((len(b["pending"]), b["pending"][0]["cost"]), (1, 4.0)); self.assertNotIn("settle", b["decisions"]["paper", "k", "r1"])
        self.assertIn("waiting", [f["check"] for f in checks.run([ask, buy], T0 + 60, "paper")]); self.assertFalse([f for f in checks.run([ask, buy], T0 + 60, "paper") if f["level"] == "bad"])
        won = B.book([buy, J.event("settle", T0 + 99, "sample", instrument="KXTEST-1", result="yes", by="broker", **k)]); self.assertFalse(won["pending"]); self.assertEqual(round(won["decisions"]["paper", "k", "r1"]["usd"], 2), round(10 - 4 - .17, 2))

    def test_a_new_market_needs_no_change_in_shared_code(self): self.assertEqual(B.book([J.event("fill", T0 + t, "sample", "sim", venue="shares", acct="s", instrument="ABC", by="broker", side=s, qty=5, price=p, fill=str(t)) for t, s, p in ((0, "buy", 10), (9, "sell", 12))])["positions"]["sim", "s", "ABC"]["qty"], 0)


class TwoStrategies(unittest.TestCase):
    """the real rules of LIT and ATLAS on the repo's own bars of Dec 21 and 22, on simulated accounts"""
    def test_clean_day_reconciles_once_per_account(self):
        e, f = sim(); self.assertEqual(f, []); P = B.book(e)["positions"]; n = lambda a: sum(x["data"]["qty"] for x in e if x["type"] == "fill" and x["acct"] == a)
        for a in ("sim-1", "sim-2"): p = P["sim", a, "MNQ"]; self.assertEqual(p["qty"], 0); self.assertAlmostEqual(p["fees"], n(a) * .95); self.assertAlmostEqual(p["usd"], sum(x["data"]["usd"] for x in e if x["type"] == "close" and x["acct"] == a), 2)
        self.assertEqual({x["bot"] for x in e if x["type"] == "fill"}, {"Zlarior", "ATLAS"}); self.assertEqual([x["uid"] for x in e], [x["uid"] for x in sim()[0]])

    def test_overlap_on_one_account_is_one_position(self):
        e, _ = sim(); m = [x for x in e if x["at"] <= at("2026-12-21", "03:23") + 5]; x = B.exposure(B.book(m), "sim"); self.assertEqual((B.book(m)["positions"]["sim", "sim-1", "MNQ"]["qty"], round(x["sim", "sim-1", "NQ"]["gross"], 2)), (-3, .3)); self.assertLess(x["sim", "all", "NQ"]["net"], x["sim", "sim-1", "NQ"]["net"])
        self.assertEqual({(g["check"], a) for g in checks.run(m, m[-1]["at"], "sim", {"group_max": .2}) if g["layer"] == "risk" for a in g["accts"]}, {("too_much", "sim-1")})

    def test_a_feed_failure_hits_both_and_a_strategy_fault_only_its_own_bot(self):
        g = [x for x in sim(cut=((at("2026-12-21", "02:30"), at("2026-12-21", "05:00")),))[1] if x["check"] == "quote_gap"]; self.assertEqual((len(g), g[0]["bots"], g[0]["accts"]), (1, ["ATLAS", "Zlarior"], ["sim-1", "sim-2"]))
        real = strategies.all()["ATLAS"]; broken = types.SimpleNamespace(**{k: getattr(real, k) for k in ("NAME", "BOT", "VENUE", "INSTRUMENT", "READS")}, decide=lambda f: [{**d, "stop": None} for d in real.decide(f)])
        f = sim(names=("LIT", broken))[1]; self.assertTrue(f); self.assertEqual({b for x in f for b in x["bots"]}, {"ATLAS"}); self.assertEqual({x["check"] for x in f}, {"missing_input"})

    def test_duplicate_and_partial_fills(self):
        c = B.book(sim()[0])["positions"]; key = lambda P: {k: (p["qty"], p["usd"], round(p["fees"], 2)) for k, p in P.items()}
        e, f = sim(faults=[{"do": "twice", "acct": "sim-1", "strategy": "ATLAS"}]); self.assertEqual(key(B.book(e)["positions"]), key(c)); self.assertEqual({x["check"] for x in f}, {"double_fill"})
        e, f = sim(faults=[{"do": "part", "first": 1, "strategy": "ATLAS"}]); self.assertEqual((key(B.book(e)["positions"]), f), (key(c), [])); self.assertGreater(sum(x["type"] == "fill" for x in e), sum(x["type"] == "fill" for x in sim()[0]))

    def test_after_a_disconnect_or_restart_no_entry_until_the_position_is_known(self):
        d = "2026-12-21"; cut = {"do": "down", "from": at(d, "03:21"), "to": at(d, "03:22"), "acct": "sim-1"}
        for x in (cut, {"do": "restart", "at": at(d, "03:21"), "acct": "sim-1"}):
            e, f = sim(faults=[x]); held = [y for y in e if y["type"] == "skip"]; self.assertTrue(held); self.assertEqual({(y["acct"], y["data"]["cause"]) for y in held}, {("sim-1", "position unknown")}); self.assertEqual([y["check"] for y in f], ["lost_link"])
            self.assertFalse({y["decision"] for y in held} & {y["decision"] for y in e if y["type"] in ("order", "fill") and y["acct"] == "sim-1"}); self.assertEqual(B.book(e)["positions"]["sim", "sim-1", "MNQ"]["qty"], 0)
        e, f = sim(faults=[{**cut, "tells": True}]); self.assertFalse([y for y in e if y["type"] == "skip"]); self.assertEqual(f, [])
        e, _ = sim(faults=[cut], guard=False); self.assertFalse([y for y in e if y["type"] == "skip"])                    # without the guard the entry goes in blind: the test can fail

    def test_a_third_strategy_through_the_interface_only(self):
        self.assertIn("First hour", strategies.all()); shared = "".join(p.read_text("utf-8") for p in (ROOT / "friday").glob("*.py")); self.assertNotIn("First hour", shared); self.assertNotIn("first_hour", shared)
        for d in ("2026-12-21", "2026-12-22"): e, f = sim(d, {"sim-3": {"First hour": 1, "LIT": 1}}, ("LIT", "First hour")); self.assertEqual(f, [])
        self.assertIn("Paper desk", {x["bot"] for x in e})


class Incident(unittest.TestCase):
    SLIP = [{"do": "slip", "points": 13.5, "acct": "sim-1", "strategy": "ATLAS"}]
    def test_the_failure_before_and_after_the_repair(self):
        A = {"sim-1": {"ATLAS": 1}, "sim-2": {"ATLAS": 1}}; before, after = (sim("2026-12-22", A, ("ATLAS",), self.SLIP, rule=r) for r in (R.by_model, R.by_fills)); wrong = lambda r: [f for f in r[1] if f["check"] == "booked_wrong"]
        self.assertTrue(wrong(before)); self.assertEqual({a for f in wrong(before) for a in f["accts"]}, {"sim-1"}); self.assertFalse(wrong(after))                          # sim-2 is the healthy case: silent both times
        got = lambda r, a: next(x["data"]["usd"] for x in r[0] if x["type"] == "close" and x["acct"] == a and x["strategy"] == "MACD"); self.assertEqual([got(before, "sim-1"), got(after, "sim-1"), got(before, "sim-2"), got(after, "sim-2")], [-85.9, -112.9, -85.9, -85.9])

    def test_real_the_strategy_run_again_gives_exactly_what_the_book_says(self):
        d = next(x for x in strategies.all()["ATLAS"].decide(bars("2026-12-22")) if x["at"] == 1797930600); self.assertEqual((d["entry"], round((d["exit"] - d["entry"]) * 2 - 1.9, 2)), (27913.5, -85.9))

    def test_real_the_records_prove_the_fault_and_only_the_true_repair_is_accepted(self):
        E = [e for e in sources.read()[0] if isinstance(e, dict)]; x, y = (r if isinstance(r, dict) else store.get(r) for r in learn.run_booking(E, "test"))
        self.assertEqual([x["verdict"], y["verdict"]], ["accepted", "rejected"]); self.assertTrue(any(r["broken"] and r["old"] > 20 and r["new"] < 1 for r in x["rows"])); self.assertIn("kalshi", x["by_market"])
        s = learn.trace(E, "z50k", "MACD@1797930600"); self.assertEqual(learn.first_wrong(s)["layer"], "accounting"); self.assertIn("-$112.40", learn.first_wrong(s)["say"]); self.assertIsNone(learn.first_wrong(learn.trace(E, "atlas25f", "MACD@1797841200")))

    def test_a_change_that_fixes_nothing_is_rejected(self):
        c = lambda t, b: {"case": f"c{t}", "env": "live", "acct": "a", "venue": "futures", "strategy": "s", "truth": t, "trades": [b]}; bad, ok = c(-112, -86), c(50, 50)
        for cases, new, want in (([bad, ok], lambda b: b, False), ([bad, ok], lambda b: b - 26, False), ([bad, ok], lambda b: -112 if b < 0 else b, True), ([ok], lambda b: b, False)): self.assertEqual(learn.compare(cases, lambda b: b, new)[1], want)

    def test_seen_again_is_one_incident_and_a_closed_one_opens_on_new_findings(self):
        f = lambda k: {"check": "lost_link", "case": "lost_link", "layer": "execution", "level": "bad", "env": "sim", "key": k, "say": "The link broke.", "usd": None, "fix": "", "evidence": [], "bots": ["x"], "accts": ["a"], "at": T0}; one = lambda: [r for r in store.find("incident", scope="test") if r["key"] == "sim:lost_link"]
        learn.file([f("1")], "test"); learn.file([f("1")], "test"); self.assertEqual(len(one()), 1); store.put("incident", {"status": "closed"}, id=one()[0]["id"]); learn.file([f("1")], "test"); self.assertEqual(one()[0]["status"], "closed")
        learn.file([f("1"), f("2")], "test"); self.assertEqual((one()[0]["status"], one()[0]["came_back"]), ("open", 1)); learn.file([], "test"); self.assertEqual(one()[0]["status"], "quiet")

    def test_a_landed_repair_reads_repaired_and_opens_again_if_the_fault_is_back(self):
        f = {"check": "page_wrong", "case": "page_wrong", "layer": "operations", "level": "bad", "env": "live", "key": "k", "say": "x", "usd": 5, "fix": "", "evidence": [], "bots": [], "accts": ["a"], "at": T0}; now = lambda: next(r["status"] for r in store.find("incident", scope="test") if r["key"] == "live:page_wrong")
        seen = []
        for F in ([f], [], [f]): learn.file(F, "test"); seen.append(now())
        self.assertEqual(seen, ["open", "repaired", "open"])

    def test_forecasts_wait_for_evidence_and_overlaps_are_left_out(self):
        k = dict(venue="kalshi", acct="k", env="paper"); E = [e for i in range(20) for e in (J.event("skip", T0 + i * 100, "s", decision=f"q{i}@1", why="x", fair=.5, **k), J.event("report", T0 + i * 100 + 450, "s", sid=f"q{i}", forecast=.6, price=.5, won=i % 2, **k))]; q = learn.forecasts(E); self.assertEqual(q["n"], 20); self.assertGreater(q["left_out"], 0); self.assertEqual(q["learned_on"] + q["judged_on"] + q["left_out"], 20); self.assertIn("100 are needed", q["say"])


class Patches(unittest.TestCase):
    """the engine repairs stay files until they land after hours: they must still fit, fail without and pass with"""
    def test_they_fit_and_do_what_they_say(self):
        P = ROOT / "friday/patches"; tmp = pathlib.Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, tmp, True); go = lambda t, where: subprocess.run([sys.executable, "-X", "utf8", str(P / t), str(where)], cwd=where, capture_output=True, text=True, timeout=50).returncode
        for d in ("engine", "tools", "tests"): (tmp / d).mkdir(); [shutil.copy(f, tmp / d) for f in (ROOT / d).glob("*.py")]
        for f in ("tools/web_public/trading/trades.json", *(str(p.relative_to(ROOT)) for p in ROOT.glob("*.json"))): (tmp / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(ROOT / f, tmp / f)
        patch, both = P / "book_own_fills.patch", ("test_book_own_fills.py", "test_booking_cases.py"); fits = not subprocess.run(["git", "apply", "--check", str(patch)], cwd=ROOT, capture_output=True).returncode
        if fits:                                                             # not landed yet
            for t in both: self.assertNotEqual(go(t, tmp), 0, t)
            subprocess.run(["git", "apply", str(patch)], cwd=tmp, check=True, capture_output=True, env={**os.environ, "GIT_CEILING_DIRECTORIES": str(tmp.parent)})
        for t in both: self.assertEqual(go(t, tmp if fits else ROOT), 0, f"{t}: {'the patch does not do its job' if fits else 'the patch no longer fits and the code does not do its job either'}")


class Safe(unittest.TestCase):
    def test_the_funded_account_stays_apart_from_the_test_account(self):
        self.assertEqual(subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "friday/patches/test_funded_split.py"), str(ROOT)], cwd=ROOT, capture_output=True, timeout=50).returncode, 0)

    def test_nothing_here_can_reach_a_broker_a_shell_or_the_net(self):
        bad = {"subprocess", "socket", "urllib", "requests", "http", "ctypes", "engine.live", "engine.ninjatrader", "engine.account_b", "engine.remote_ctl", "engine.golive", "engine.tradovate"}
        for p in [*(ROOT / "friday").glob("*.py"), *(ROOT / "friday/strategies").glob("*.py"), ROOT / "core/tools_friday.py"]:
            for n in ast.walk(ast.parse(p.read_text("utf-8"))):
                names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or "", *(f"{n.module}.{a.name}" for a in n.names)] if isinstance(n, ast.ImportFrom) else []; self.assertFalse(bad & set(names), p.name)
        L = tools.load(); self.assertEqual({t["level"] for n, t in L.items() if n.startswith("friday_")}, {"read", "write"})

    def test_no_account_ids_in_what_ships(self):
        import re
        for p in [*(ROOT / "friday").rglob("*.*"), ROOT / "core/tools_friday.py", ROOT / "docs/os/FRIDAY.md", ROOT / "tools/web_public/renaissance/os/friday.js"]:
            if "__pycache__" not in p.parts and p.is_file(): self.assertFalse(re.search(r"MFFU[A-Z]*\d{4,}|@(?:gmail|icloud)\.", p.read_text("utf-8")), p.name)


class Tools(unittest.TestCase):
    call = staticmethod(lambda n, **a: tools.call(n, a, "friday"))
    def test_the_whole_round(self):
        tools.load(); self.assertGreater(self.call("friday_check")["read"]["events"], 400); h = self.call("friday_check"); self.assertEqual(h["new"], 0); self.assertTrue(h["open"]); self.assertEqual(h["off"]["keepalive"], True)
        i = next(r for r in h["open"] if "strategy's result" in r["title"]); d = self.call("friday_incident", id=i["id"]); self.assertTrue(d["evidence"] and d["alike"] and d["incident"]["patch"] and d["experiments"])
        self.assertEqual(self.call("friday_trace", acct="Zlarior 50K", decision="MACD@1797930600")["wrong"]["layer"], "accounting"); self.assertTrue(all(x["title"] and x["state"] and x["evidence"] for x in self.call("friday_brief")["items"])); self.assertGreater(self.call("friday_account", acct="Zlarior 50K")["trades"], 5)
        for n, a in (("friday_replay", {"day": "never"}), ("friday_account", {"acct": "nobody"}), ("friday_trace", {"acct": "z50k", "decision": "x@1"}), ("friday_incident", {"id": "nope"})): r = self.call(n, **a); self.assertFalse(r["ok"]); self.assertEqual(r["kind"], "bad_input")
        self.assertTrue(self.call("friday_close", id=i["id"], why="sample")["ok"]); self.assertNotIn(i["id"], [r["id"] for r in self.call("friday_check")["open"]]); store.undo(i["id"])

    def test_without_extra_packages_only_the_replay_is_missing(self):
        code = "import sys\nclass B:\n    def find_spec(s, n, p=None, t=None):\n        if n.split('.')[0] in ('pandas', 'numpy'): raise ModuleNotFoundError(n, name=n)\nsys.meta_path.insert(0, B())\nfrom core import tools\ntools.load()\nprint(*[tools.call(n, a)['ok'] for n, a in (('friday_check', {}), ('friday_brief', {}), ('friday_account', {'acct': 'z50k'}), ('friday_replay', {'day': '2026-12-22'}))])"
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=ROOT, env={**os.environ, "OLYMPUS_HOME": tempfile.mkdtemp()}, capture_output=True, text=True, timeout=40); self.assertEqual(r.stdout.split(), ["True", "True", "True", "False"], r.stderr)

    def test_how_the_owner_says_it(self):
        tools.load()
        for s, n in (("check trading", "friday_check"), ("show open incidents", "friday_incidents"), ("what is wrong with my bots", "friday_incidents"), ("how is trading", "friday_health"), ("replay 2026-12-22 with the feed", "friday_replay"), ("did the repair help", "friday_experiments"), ("trades on Zlarior 50K", "friday_account")): self.assertEqual((tools.match(s) or [None])[0], n, s)

    def test_the_stop_switch_stops_it(self):
        tools.load(); store.meta("stop", True)
        try: self.assertEqual(self.call("friday_check")["kind"], "stopped")
        finally: store.meta("stop", False)


NODE = r"""
const { chromium } = require('playwright'); (async () => { const b = await chromium.launch(), out = [];
for (const [w, th] of [[402, 'light'], [1440, 'dark']]) { const p = await b.newPage({ viewport: { width: w, height: 900 } }); p.setDefaultTimeout(8000); const err = []; p.on('pageerror', (e) => err.push(e.message)); await p.goto(process.argv[2] + '?' + th);
  const back = async () => { await p.click('.fr .back'); }; await p.waitForSelector('.fr .next'); const bots = await p.locator('.fr h3:text-is("Bots") ~ button.r').count();
  await p.click('.fr button.r:has-text("The bot books")'); await p.waitForSelector('text=Where it first went wrong'); const small = await p.evaluate(() => [...document.querySelectorAll('.fr *')].filter((e) => e.textContent && parseFloat(getComputedStyle(e).fontSize) < 15).length); await back(); await p.waitForSelector('.fr .next');
  await p.click('.fr button.r:has(b:text-is("Zlarior"))'); await p.click('.fr button.r:has(b:text-is("Zlarior 50K"))'); await p.waitForSelector('text=By strategy'); await p.click('.fr button.r:has-text("Tue Dec 22 04:10 ET")'); await p.waitForSelector('text=First wrong step'); await back(); await back(); await back();
  await p.click('.fr .b:text-is("Replay")'); await p.waitForSelector('text=/^Simulation of/'); out.push({ w, bots, small, err, wide: await p.evaluate(() => document.documentElement.scrollWidth - innerWidth) }); await p.close(); }
console.log(JSON.stringify(out)); await b.close(); })().catch((e) => { console.error(e.message); process.exit(1); });"""


class Screen(unittest.TestCase):
    def test_in_a_browser(self):
        if not shutil.which("node") or subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode: self.skipTest("no browser here")
        tools.load(); page = b"<!doctype html><meta name=viewport content='width=device-width'><html><body style='margin:16px;font:16px sans-serif'><div id=d></div><script type=module>document.documentElement.dataset.theme=location.search.slice(1);import('/friday.js').then((m)=>m.mount(document.getElementById('d'),{get:async()=>({}),run:async(t,a)=>(await fetch('/run',{method:'POST',body:JSON.stringify([t,a||{}])})).json()}))</script>"
        class H(http.server.BaseHTTPRequestHandler):
            def out(s, b, k): s.send_response(200); s.send_header("Content-Type", k); s.end_headers(); s.wfile.write(b)
            def do_GET(s): s.out((ROOT / "tools/web_public/renaissance/os/friday.js").read_bytes(), "text/javascript") if s.path == "/friday.js" else s.out(page, "text/html; charset=utf-8")
            def do_POST(s): n, a = json.loads(s.rfile.read(int(s.headers["Content-Length"]))); s.out(json.dumps(tools.call(n, a, "friday"), default=str).encode(), "application/json")
            def log_message(s, *a): pass
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); self.addCleanup(srv.shutdown); f = pathlib.Path(os.environ["OLYMPUS_HOME"]) / "s.js"; f.write_text(NODE)
        r = subprocess.run(["node", str(f), f"http://127.0.0.1:{srv.server_address[1]}/"], capture_output=True, text=True, timeout=60); self.assertEqual(r.returncode, 0, r.stderr)
        for x in json.loads(r.stdout): self.assertEqual((x["err"], x["small"], max(x["wide"], 0)), ([], 0, 0), x); self.assertGreaterEqual(x["bots"], 8)


if __name__ == "__main__": unittest.main()
