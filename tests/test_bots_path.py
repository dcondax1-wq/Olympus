"""The decision path (tools/web_public/renaissance/bots-path.js path()) + the calm PC-off states of the Live page and PC Health.
Fixtures only, node only, no network, no browser. Run: python -X utf8 tests/test_bots_path.py
  a. planned day off + pause: rest, never bad, the PC is the first stop, no strategy rule is judged
  b. unplanned silence and a stopped bot = bad; c. PC on + pause = rest at the pause; d. switched off = wait
  e. rules judged only when the bot really runs; f. no report = one honest line; g. no arm / phrase words, no account digits
  h. Live: planned rest is idle, NinjaTrader's cash replaces the stopped bot's paper book, no digits leak; without off days nothing changes; j. the pause from trading_state.json
  i. PC Health: a planned rest asks for nothing in red; the asks wait for the next start"""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "tools", "web_public")
BAD = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(info)[:500]}"))
    if not ok:
        BAD.append(name)


JS = r"""
const P = await import(process.argv[1]), L = await import(process.argv[2]);
const { createRequire } = await import('node:module'); const H = createRequire(import.meta.url)(process.argv[3]);
const T = Date.parse('2026-12-24T20:00:00Z') / 1000, day = ['2026-12-24'], o = {};
const lite = (age, run, x) => ({ t: T - age, reporter: { t: T - age }, pc: { running: run, adapter: run ? 'ninjatrader' : 'paper' }, ar: { lit: [1, 1], atlas: [1, 1], rapid: [1, 1] }, ...x });
const ep = { until: T + 9e5, label: 'Tue Jan 5', ka: true };
const s = (m) => ({ tone: m.tone, at: m.at, id: m.at < 0 ? null : m.gates[m.at].id, head: m.head, sub: m.sub, st: m.gates.map((g) => g.state), ids: m.gates.map((g) => g.id), txt: JSON.stringify(m.gates.map((g) => [g.label, g.say, g.saw])) });
const go = (l, off, k) => s(P.path(k || 'lit', l, T, off || []));
const ts = { pause: { from: '2026-12-22', until: '2027-01-05', keepalive: true } }, gp = (l, off, st, t) => { const m = P.path('lit', l, t || T, off || [], st), g = m.gates.find((x) => x.id === 'pause'); return g ? { state: g.state, say: g.say, sub: m.sub, head: m.head } : { sub: m.sub }; };
o.pz = { file: gp(null, day, ts), noFile: gp(null, day, null), stale: gp(lite(9000, true), [], ts), staleNo: gp(lite(9000, true), [], null), none: gp(null, [], ts), fresh: gp(lite(60, true), [], ts), later: gp(null, ['2027-01-05'], ts, Date.parse('2027-01-05T15:00:00Z') / 1000), junk: gp(null, day, { pause: { until: 5 } }) };
const dp = P.pauseFrom(ts, T); o.lp = [L.health(null, T, day, dp), L.health(lite(60, true), T, day, dp)].map((h) => h.paused && h.paused.label);
o.plan = ['lit', 'atlas', 'rapid', 'poseidon'].map((k) => go(lite(9000, false, { ep }), day, k));
o.quiet = go(lite(9000, true)); o.stopped = go(lite(60, false)); o.paused = go(lite(60, true, { ep }));
o.off = go(lite(60, true, { ar: { lit: [1, 0] } })); o.run = go(lite(60, true)); o.none = go(null); o.noneToday = go(null, day); o.down = go(lite(60, true, { pc_verdict: { code: 'DOWN' } })); o.nolane = go(lite(60, true, { ar: {} }));
const full = lite(9000, false, { ep, nt: { t: T - 90000, a: [['0001', null, null, 0, 51238, 0, 1]] }, arm: { a: [['Zlarior (LIT)', '...0001', 1, 1, '']] } });
o.health = L.health(full, T, day); o.healthOld = L.health(full, T); o.cash = L.ntLast(full); o.cashRun = L.ntLast({ ...full, pc: { running: true, adapter: 'ninjatrader' } });
const r = H.checks(full, { now: T }); o.pcRed = r.overall; const q = H.rest(full, r, day, T); o.pc = { overall: q.overall, say: q.say, states: q.checks.map((c) => c.state), n: q.checks.length, n0: r.checks.length };
o.pcNull = H.rest(null, H.checks(null, { now: T }), day, T).overall; o.per = L.periods(null, [{ key: 'zlarior', name: 'x' }], T); o.pcNo = H.rest(full, r, [], T); o.pcOn = H.rest(lite(60, true), H.checks(lite(60, true), { now: T }), day, T);
const rd = (x) => H.checks({ ...lite(60, true, x), rd: { s: 'no', b: 'Bot is not running', f: 'Dashboard > Start.' } }, { now: T }).checks.find((c) => c.id === 'ready'); o.rdP = rd({ ep }); o.rdN = rd({});
console.log(JSON.stringify(o));
"""
u = lambda *p: "file://" + os.path.join(W, *p)
r = subprocess.run(["node", "--input-type=module", "-e", JS, u("renaissance", "bots-path.js"), u("nq", "livecore.js"), os.path.join(W, "nq", "pchealth_core.js")], capture_output=True, text=True, timeout=60, cwd=ROOT)
if r.returncode:
    print(r.stderr[-1500:]); sys.exit(1)
o = json.loads(r.stdout.strip().splitlines()[-1])
check("a. planned off: rest at the PC for every bot, 'your choice', nothing passed or judged after it",
      all(m["tone"] == "rest" and m["id"] == "pc" and "your choice" in m["head"] and set(m["st"][1:]) <= {"wait", "hold"} for m in o["plan"]), o["plan"])
check("a2. the pause and the keep-alive are said", "Tue Jan 5" in o["plan"][0]["sub"] and "keep-alive" in o["plan"][0]["sub"], o["plan"][0]["sub"])
check("b. an unplanned silence is a real problem", o["quiet"]["tone"] == "bad" and o["quiet"]["id"] == "pc", o["quiet"])
check("b2. a stopped bot on a normal day is a real problem", o["stopped"]["tone"] == "bad" and o["stopped"]["id"] == "bot", o["stopped"])
check("b3. the PC's own verdict DOWN stops the path at the bot", o["down"]["tone"] == "bad" and o["down"]["id"] == "bot", o["down"])
check("c. PC on, entries paused: calm, stopped at the pause after 2 passes", o["paused"]["tone"] == "rest" and o["paused"]["id"] == "pause" and o["paused"]["st"][:2] == ["pass", "pass"], o["paused"])
check("d. a bot that is switched off stops there", o["off"]["tone"] == "wait" and o["off"]["id"] == "lane", o["off"])
check("e. running: the first four checks pass and a strategy rule is where it stands", o["run"]["st"][:4] == ["pass"] * 4 and (o["run"]["at"] < 0 or o["run"]["at"] >= 4), o["run"])
check("e2. a missing switch is left open, never guessed", o["nolane"]["st"][3] == "wait", o["nolane"])
check("f. no report: nothing passed, one honest line", o["none"]["tone"] == "none" and set(o["none"]["st"]) == {"wait"} and "No report" in o["none"]["head"], o["none"])
check("f2. no report on a planned day off: calm, off by his choice", o["noneToday"]["tone"] == "rest" and "your choice" in o["noneToday"]["head"] and "pass" not in o["noneToday"]["st"][:2], o["noneToday"])
z = o["pz"]
check("j. the pause without the PC: from his dates, never passed", all(z[k]["state"] in ("stop", "hold") and z[k]["say"] == "Paused until Tue Jan 5, your call" for k in ("file", "stale")) and "Tue Jan 5" in z["file"]["sub"] and "Tue Jan 5" in z["none"]["sub"], z)
check("j2. no dates (or junk, or past their end): not known, never passed", all(z[k]["state"] == "wait" and "Not known" in z[k]["say"] for k in ("noFile", "staleNo", "later", "junk")), z)
check("j3. a talking PC that names no pause wins; Live says the same", z["fresh"]["state"] == "pass" and o["lp"] == ["Tue Jan 5", None], [z["fresh"], o["lp"]])
words = json.dumps([o["plan"], o["quiet"], o["stopped"], o["paused"], o["off"], o["run"]]) + open(os.path.join(W, "renaissance", "bots-path.js"), encoding="utf-8").read()
check("g. no arm phrase, no order words, no account digits", not re.search(r"I ACCEPT|type (the|your) phrase|type your arm|\.\.\.\d{4}", words, re.I))
check("h. Live on a planned day: idle, 'your choice', no bot marked stopped", o["health"]["level"] == "idle" and "your choice" in o["health"]["title"] and not o["health"]["bots"], o["health"])
check("h2. without a planned day the page still says there is a problem", o["healthOld"]["level"] == "bad" and not o["healthOld"].get("rest"), o["healthOld"])
check("h3. a stopped bot's paper book gives way to NinjaTrader's cash with its time; a running bot keeps its own", o["cash"].get("zlarior", {}).get("cash") == 51238 and o["cash"]["zlarior"]["t"] and o["cashRun"] == {}, [o["cash"], o["cashRun"]])
check("h4. no account digits come out", "0001" not in json.dumps(o["cash"]) + json.dumps(o["health"]))
check("i. PC Health on a planned day: rest, no red / amber, every line kept", o["pc"]["overall"] == "rest" and not {"red", "amber"} & set(o["pc"]["states"]) and o["pc"]["n"] == o["pc"]["n0"], o["pc"])
check("i2. only on a planned day and only while it is quiet or stopped", o["pcNo"] is None and o["pcOn"] is None and o["pcRed"] in ("red", "amber"), [o["pcNo"], o["pcOn"], o["pcRed"]])
check("i4. no report at all on a planned day: PC Health rests; Live shows unknown, never $0", o["pcNull"] == "rest" and o["per"][0]["week"] is None and o["per"][0]["month"] is None, [o["pcNull"], o["per"]])
check("i3. entries paused: NOT READY is the plan (grey, no Start line); not paused: still red", o["rdP"]["state"] == "grey" and not o["rdP"]["fix"] and o["rdN"]["state"] == "red", [o["rdP"], o["rdN"]])
print("ALL PASS" if not BAD else f"{len(BAD)} FAILED"); sys.exit(1 if BAD else 0)
