"""Proves both exams without a key and without real old bars: python -X utf8 prove.py   (about four minutes, 4 CPUs)
Own rule trades = the lanes' trades; the till cannot be billed twice; the cap and the missing key stop it; cleaning gives our own Oct-Dec 2021 bars back; a market with no edge must not pass, a market with an edge must; one reading only. NinjaTrader files give the same bars as Databento files; a hole ends the chain; LIT on our own 2026 minutes gives the known trades."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
import fake
from rules import *
PY = [sys.executable, "-X", "utf8"]; OK = []
def ok(name, good, note=""): OK.append(bool(good)); print(f"{'ok  ' if good else 'FAIL'}  {name}{'  ' + str(note) if note != '' else ''}", flush=True)
def run(args, env=None, here=HERE): p = subprocess.run(PY + args, capture_output=True, text=True, cwd=here, env=dict(os.environ, **(env or {}))); return p.returncode, p.stdout + p.stderr
def told(code, *a):
    """run a line of Python in its own process (one root per process) and read the JSON it prints"""
    p = subprocess.run(PY + ["-W", "ignore", "-c", code, *a], capture_output=True, text=True, cwd=HERE)
    if p.returncode: raise RuntimeError(p.stderr[-600:])
    return json.loads(p.stdout.splitlines()[-1])


def digest(T_):
    """per rule: number of trades, $ at face value, and a fingerprint of every entry time, side and result up to 2026-12-22"""
    return {r: [len(x), round(sum(u for *_, u in x), 2), hashlib.sha256(json.dumps(x).encode()).hexdigest()[:16]] for r in ALL if (x := sorted([t["t_in"], t["side"], t["risk"], round(usd(t), 2)] for t in T_[r] if t["day"] <= "2026-12-22")) is not None}


def own(tmp):
    root = os.path.join(tmp, "own"); make_root(root)
    for f in ("NQ_5m.csv", "NQ_rolls.json", "news/events.csv"): shutil.copyfile(os.path.join(REPO, "data", f), os.path.join(root, "data", f))
    return told("import json,sys;from prove import *;print(json.dumps(digest(Rules(sys.argv[1]).all())))", root)


def cut(root, tmp):
    """rules must not see the future: the same bars cut off in mid-2015 must give the same trades until then"""
    c = os.path.join(tmp, "cut"); make_root(c); z = int(pd.Timestamp("2015-06-30 17:00", tz="America/New_York").timestamp()); d = pd.read_csv(f"{root}/data/NQ_5m.csv"); d[d.time < z].to_csv(f"{c}/data/NQ_5m.csv", index=False)
    for f in ("NQ_rolls.json", "news/events.csv"): shutil.copyfile(f"{root}/data/{f}", f"{c}/data/{f}")
    cmd = "import json,sys;from rules import *;T_=Rules(sys.argv[1],ref=266.).all();print(json.dumps({r:[[t['t_in'],t['side'],t['ref'],t['px']] for t in T_[r] if t['day']<'2015-06-29'] for r in ALL}))"
    with ThreadPoolExecutor(2) as p: a, b = p.map(lambda x: told(cmd, x), (root, c))
    return sum(map(len, a.values())), [r for r in ALL if a[r] != b[r]]


def world(name, seed, per_gb, faults, tmp, es):
    t = time.time(); F = fake.contracts("NQ", name, seed); G = fake.contracts("ES", name, seed + 50) if es else {k.replace("NQ", "ES"): v for k, v in F.items()}; S = fake.Server({**F, **G}, per_gb, faults=faults); d = os.path.join(tmp, name); env = dict(OLDYEARS_GATE=S.url, OLDYEARS_DATA=d, OLDYEARS_PAUSE="0", OLDYEARS_KIND=f"made-up world '{name}'")
    log = [run(["fetch.py", "cost"], env)]; free = len(S.jobs); log.append(run(["fetch.py", "buy"], env)); log.append(run(["fetch.py", "buy"], env)); n1 = len(S.jobs); shutil.rmtree(os.path.join(d, "raw")); log.append(run(["fetch.py", "buy"], env)); t1 = time.time() - t
    c = run(["clean.py"], env); t2 = time.time() - t - t1; e = run(["exam.py", os.path.join(d, "root")]); J = json.load(open(os.path.join(d, "root", "RESULT.json"))) if e[0] == 0 else None
    return dict(name=name, S=S, log=log, free=free, n1=n1, n2=len(S.jobs), clean=c, exam=e, J=J, sec=[round(t1), round(t2), round(time.time() - t - t1 - t2)], root=os.path.join(d, "root"))


def ninja(w, tmp):
    """the edge world again, as NinjaTrader files: all contracts must give the very same 5-minute file; with NQ 09-13 missing only the years after it count; without old contracts nothing is read"""
    F = fake.contracts("NQ", "edge", 12); d, h, n = (os.path.join(tmp, x, "nt") for x in ("nt_all", "nt_hole", "nt_none")); fake.mark(d, "made-up world 'edge', as NinjaTrader files"); fake.nt_old(F, d); shutil.copytree(d, h); os.remove(f"{h}/NQ_09-13_1m.csv"); os.makedirs(n); [shutil.copyfile(f"{d}/{f}", f"{n}/{f}") for f in os.listdir(d) if "_old" in f]; os.remove(f"{n}/NQ_12-21_old_1m.csv")
    with ThreadPoolExecutor(2) as p: a, b = p.map(lambda x: run(["nt.py", x], dict(OLDYEARS_DATA=os.path.dirname(x))), (d, h))
    c = run(["nt.py", n], dict(OLDYEARS_DATA=os.path.dirname(n))); r = lambda x: json.load(open(os.path.join(os.path.dirname(x), "root", "data", "meta.json"))); return a, b, c, r(d)["sha256_5m"] if a[0] == 0 else None, r(h)["chain"] if b[0] == 0 else b[1], run(["exam.py", os.path.join(os.path.dirname(h), "root")])


def exam_b(tmp):
    """LIT: our own 2026 minutes give the stored yardstick; made-up NinjaTrader files run through on a sealed copy marked as real, once; holes stop it"""
    d, bad = os.path.join(tmp, "b", "nt"), os.path.join(tmp, "bbad", "nt"); fake.nt_new(d); fake.nt_new(bad, holes=True); h = copy(os.path.join(tmp, "bcopy")); run(["exam_b.py", "--seal"], here=h); E = dict(OLDYEARS_DATA=os.path.dirname(d))
    with ThreadPoolExecutor(3) as p: o, x, a = p.submit(run, ["exam_b.py", "--own"]), p.submit(run, ["exam_b.py", bad], dict(OLDYEARS_DATA=os.path.dirname(bad))), p.submit(run, ["exam_b.py", d], E, h); o, x, a = o.result(), x.result(), a.result()
    b = run(["exam_b.py", d], E, h); os.remove(os.path.join(tmp, "b", "private", "RESULT_B.json")); open(f"{h}/PREREG_B.md", "a").write("x"); c = run(["exam_b.py", d], E, h); own = json.loads(o[1].splitlines()[-1])["true_price"]; tr = own.pop("trades"); want = json.load(open(os.path.join(HERE, "own_b.json")))
    return hashlib.sha256(json.dumps(tr).encode()).hexdigest()[:16] == want["trades_fingerprint"] and own["table"] == want["table"], own["own_exit_code_gives_the_same"], "not good enough" in x[1] and x[0] != 0, a[0] == 0 and "**LIT: " in a[1] and "GATE   READY" in a[1], "Already read" in b[1], "changed after the plan was sealed" in c[1] and c[0] != 0, a[1][-300:]


def copy(top):
    h = os.path.join(top, "research", "night1228", "oldyears"); shutil.copytree(HERE, h, ignore=shutil.ignore_patterns("RESULT*", "__pycache__")); [os.symlink(os.path.join(REPO, x), os.path.join(top, x)) for x in ("data", "engine", "tools", "live_model_lit.json", "live_model.json")]; os.symlink(os.path.join(REPO, "research", "aegis"), os.path.join(top, "research", "aegis")); return h


def guard(w, tmp):
    """a real reading happens once, and only with the sealed files: tried on a copy of this folder with the made-up bars marked as real"""
    h = copy(os.path.join(tmp, "copy")); root = os.path.join(tmp, "copyroot", "root"); shutil.copytree(w["root"], root, ignore=shutil.ignore_patterns("overlap"))
    if os.path.exists(f"{root}/data/ES_5m.csv"): os.remove(f"{root}/data/ES_5m.csv")
    m = json.load(open(f"{root}/data/meta.json")); m["kind"] = "databento"; good = dict(m); m["overlap"] = dict(ok=False); put = lambda x: json.dump(x, open(f"{root}/data/meta.json", "w")); run(["exam.py", "--seal"], here=h)
    put(m); a = run(["exam.py", root], here=h); put(good); b = run(["exam.py", root], here=h); c = run(["exam.py", root], here=h); kept = os.path.join(tmp, "copyroot", "private"); inside = [f for f in os.listdir(h) if f.startswith("RESULT")]; secret = "PRIVATE" in open(f"{kept}/RESULT.md").read(); os.remove(f"{kept}/RESULT.json"); open(f"{h}/PREREG.md", "a").write("x"); d = run(["exam.py", root], here=h)
    return "overlap check has not passed" in a[1] and a[0] != 0, b[0] == 0, "Already read" in c[1], "changed after the plan was sealed" in d[1] and d[0] != 0, not inside and secret


if __name__ == "__main__":
    t0 = time.time(); tmp = tempfile.mkdtemp(prefix="oldyears_", dir=os.environ.get("OLDYEARS_TMP")); check_frozen(); one = {k: v.head(5) for k, v in fake.contracts("NQ", "null", 9).items()}
    try:
        S = fake.Server(one, 100, key=False); c, o = run(["fetch.py", "buy"], dict(OLDYEARS_GATE=S.url, OLDYEARS_DATA=f"{tmp}/nokey", OLDYEARS_PAUSE="0")); ok("no key: stops, orders nothing", c != 0 and "credential" in o and not S.jobs)
        S = fake.Server({**one, **{k.replace("NQ", "ES"): v for k, v in one.items()}}, 6e6); c, o = run(["fetch.py", "buy"], dict(OLDYEARS_GATE=S.url, OLDYEARS_DATA=f"{tmp}/dear", OLDYEARS_PAUSE="0")); ok("above $60: prints the price, stops, orders nothing", c != 0 and "above the $60 cap" in o and not S.jobs, o.splitlines()[0])
        S = fake.Server({**one, **{k.replace("NQ", "ES"): v for k, v in one.items()}}, 100, faults=("lose",)); E = dict(OLDYEARS_GATE=S.url, OLDYEARS_DATA=f"{tmp}/odd", OLDYEARS_PAUSE="0"); run(["fetch.py", "buy"], E); n = len(S.jobs); S.faults.add("odd"); c, o = run(["fetch.py", "buy"], E); ok("an existing order it cannot read: stops, orders nothing more", c != 0 and n == len(S.jobs) == 10 and "cannot place" in o)
        with ThreadPoolExecutor(5) as p:
            nb = p.submit(exam_b, tmp); f = p.submit(own, tmp); a = p.submit(world, "null", 11, 120, ("lose", "cut", "busy"), tmp, True); b = p.submit(world, "edge", 12, 200, ("lose",), tmp, False); mine, wn, we = f.result(), a.result(), b.result(); EB = nb.result()
        want = json.load(open(os.path.join(HERE, "own_trades.json"))); ok("our own bars: all 15 rules give the lanes' trades", mine == want["rules"], {r: v[0] for r, v in mine.items()})
        for w, plan in ((wn, 96), (we, 48)):
            S = w["S"]; L = w["log"]; ok(f"world {w['name']}: price check is free", L[0][0] == 0 and w["free"] == 0, L[0][1].splitlines()[0]); ok(f"world {w['name']}: answer lost at order 10 -> stops; run again -> takes it over", L[1][0] != 0 and "Run the same command again" in L[1][1] and L[2][0] == 0)
            ok(f"world {w['name']}: every contract ordered once, also after the files were lost", w["n1"] == w["n2"] == plan == len({j["k"] for j in S.jobs}) and L[3][0] == 0, f"{plan} orders, till ${S.billed}"); ok(f"world {w['name']}: cleaned, Oct-Dec 2021 equals our bars", w["clean"][0] == 0 and "-> OK" in w["clean"][1], "\n      " + w["clean"][1].strip().replace("\n", "\n      ")); ok(f"world {w['name']}: exam ran", w["J"] is not None, "" if w["J"] else w["exam"][1][-600:])
        V = lambda w: {r: x["verdict"] for r, x in w["J"]["rules"].items()} if w["J"] else {}; vn, ve = V(wn), V(we); ok("no-edge world: nothing passes", vn and "PASS" not in vn.values(), vn); ok("edge world: all three primaries pass", ve and all(ve[r] == "PASS" for r in PRIMARY), ve)
        with ThreadPoolExecutor(3) as p: g, q, z = p.submit(guard, we, tmp), p.submit(cut, wn["root"], tmp), p.submit(ninja, we, tmp); g, (n, bad), (na, nh, nn, sh, why, ne) = g.result(), q.result(), z.result()
        ok("NinjaTrader files: the very same 5-minute bars as from Databento's files", na[0] == 0 and sh == json.load(open(f"{we['root']}/data/meta.json"))["sha256_5m"], na[1].splitlines()[0]); ok("NinjaTrader, one contract missing: only the years after the hole, and the exam still reads them", nh[0] == 0 and "NQU13 has 0" in str(why) and ne[0] == 0, why)
        ok("NinjaTrader without old contracts: stops, nothing used up", nn[0] != 0 and "no old years" in nn[1]); ok("exam B: our own 2026 minutes give the stored LIT result, its exit code repeats every trade", EB[0], EB[1]); ok("exam B: minutes with holes stop it", EB[2]); ok("exam B: NinjaTrader files run through, one reading, then only shown, never after a change to the plan", all(EB[3:6]), "" if all(EB[3:6]) else EB[3:])
        ok("real bars: no reading before the overlap check, one reading, then only shown, never after a change to the plan; Databento results stay private", all(g), g); ok("no look ahead: bars cut off in 2015 give the same trades until then", not bad and n > 3000, f"{n} trades")
        for w in (wn, we): shutil.copyfile(os.path.join(w["root"], "RESULT.md"), os.path.join(HERE, "proof", f"made_up_{w['name']}.md")) if os.path.isdir(os.path.join(HERE, "proof")) else None
        print(f"\n{sum(OK)} of {len(OK)} checks ok, {time.time() - t0:.0f} seconds (fetch / clean / exam: null {wn['sec']}, edge {we['sec']})")
    finally: shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if all(OK) else 1)
