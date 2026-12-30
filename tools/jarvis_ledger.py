"""The progress list of the owner's 700 JARVIS tasks + 32 builds, written from test results only.
    python3 tools/jarvis_ledger.py            run tests/catalog (py + cjs), write docs/os/queue/LEDGER.json and LEDGER.md
    python3 tools/jarvis_ledger.py --probe    say all 700 inputs to JARVIS in the invented world and list who answered (no AI): the baseline
proven = its normal case and its hard case both pass; part = one of them; failing = a test exists and is red; open = no test yet; "needs" = docs/os/queue/needs.json {id: the one thing only the owner can do}"""
import collections, concurrent.futures as futures, io, json, pathlib, re, subprocess, sys, time, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); Q = ROOT / "docs/os/queue"; ID = re.compile(r"([JX]\d{2,3})_(normal|edge)")

def one(name):
    """one test file, in a process of its own: they set clocks and folders"""
    R = {}
    class T(unittest.TextTestResult):
        def note(self, t, ok, why=""):
            name = t.id().rsplit(".", 1)[-1]
            for i, k in ID.findall(name): R.setdefault(i, {})[k] = {"ok": ok, "test": t.id(), **({"why": why[-300:]} if why else {})}
        def addSuccess(self, t): super().addSuccess(t); self.note(t, True)
        def addFailure(self, t, e): super().addFailure(t, e); self.note(t, False, self._exc_info_to_string(e, t))
        def addError(self, t, e): super().addError(t, e); self.note(t, False, self._exc_info_to_string(e, t))
        def addSkip(self, t, r): super().addSkip(t, r); self.note(t, False, "skipped: " + r)
    unittest.TextTestRunner(stream=io.StringIO(), resultclass=T).run(unittest.defaultTestLoader.loadTestsFromName(name)); return R
def page(f):
    out = subprocess.run(["node", str(f)], cwd=ROOT, capture_output=True, text=True, timeout=1500).stdout; R = {}
    for ok, i, k, w in re.findall(r"^\s*(PASS|FAIL) ([JX]\d{2,3}) (normal|edge)\b(.*)$", out, re.M): R.setdefault(i, {})[k] = {"ok": ok == "PASS", "test": f.name, **({"why": w.strip()} if ok == "FAIL" else {})}
    return R
def results():
    py = lambda f: json.loads(subprocess.run([sys.executable, "-X", "utf8", __file__, "--one", f"tests.catalog.{f.stem}"], cwd=ROOT, capture_output=True, text=True, timeout=600).stdout.strip().split("\n")[-1] or "{}"); D, R = ROOT / "tests/catalog", {}
    with futures.ThreadPoolExecutor(3) as x: L = list(x.map(py, sorted(D.glob("test_*.py"))))
    with futures.ThreadPoolExecutor(2) as x: L += list(x.map(page, sorted(D.glob("test_*.cjs"))))
    for q in L:
        for i, v in q.items(): R.setdefault(i, {}).update(v)
    return R

def state(r): return "open" if not r else "proven" if len(r) == 2 and all(x["ok"] for x in r.values()) else "part" if any(x["ok"] for x in r.values()) else "failing"

def main():
    C = json.loads((Q / "catalog.json").read_text(encoding="utf-8")); C += [{"id": i, "title": t, "section": "The 32 extra builds", "owner": o} for i, t, o in re.findall(r"^\*\*(X\d\d) · (.+?)\*\* — (.+?)\.", (Q / "X_BUILDS.md").read_text(encoding="utf-8"), re.M)]
    needs = json.loads((Q / "needs.json").read_text(encoding="utf-8")) if (Q / "needs.json").is_file() else {}; R = results()
    L = {c["id"]: {"title": c["title"], "section": c["section"], "state": state(R.get(c["id"])), **({"needs": needs[c["id"]]} if c["id"] in needs else {}), **{k: v for k, v in (R.get(c["id"]) or {}).items()}} for c in C}
    (Q / "LEDGER.json").write_text(json.dumps(L, indent=0, ensure_ascii=False), encoding="utf-8"); n = collections.Counter(x["state"] for x in L.values()); S = collections.defaultdict(collections.Counter)
    for x in L.values(): S[x["section"]][x["state"]] += 1
    T = [f"# JARVIS: {n['proven']} of {len(L)} tasks proven", "", f"Written by `tools/jarvis_ledger.py` from the tests on {time.strftime('%Y-%m-%d %H:%M')}. Proven = the task's normal case and its hard case both pass here, with invented data. What only the owner's own Mac, phone or accounts can show is in `needs.json`.", "", "| Section | Proven | Part | Red | Open |", "|---|---|---|---|---|"]
    T += [f"| {s} | {c['proven']} | {c['part']} | {c['failing']} | {c['open']} |" for s, c in S.items()]; T += ["", "## Not proven yet"] + [f"- {i} {x['title']}: {x['state']}" + (f" ({x['needs']})" if x.get("needs") else "") for i, x in L.items() if x["state"] != "proven"]
    (Q / "LEDGER.md").write_text("\n".join(T) + "\n", encoding="utf-8"); print(dict(n)); [print("RED", i, k, x[k]["test"], "|", x[k].get("why", "").strip().splitlines()[-1][:160]) for i, x in L.items() for k in ("normal", "edge") if k in x and not x[k]["ok"]]

def probe():
    from tests.catalog.kit import Case, say
    class P(Case):
        def runTest(self): pass
    C = json.loads((Q / "catalog.json").read_text(encoding="utf-8")); n = collections.Counter()
    for c in C:
        if c["input"].startswith("The live interaction"): continue
        t = P(); t.setUp()
        try: r = say(c["input"]); n["tool" if r.get("did") else "mission" if r.get("mission") else r.get("route", "?")] += 1; print(c["id"], "|", c["input"][:60], "|", r.get("did") or ("mission" if r.get("mission") else r.get("route")), "|", "ok" if r.get("ok") else "NO", "|", r.get("say", "")[:110].replace("\n", " "))
        finally: t.doCleanups()
    print(dict(n))

if __name__ == "__main__": print(json.dumps(one(sys.argv[2]))) if "--one" in sys.argv else probe() if "--probe" in sys.argv else main()
