"""day-1215-regime-trend: paper module = backtest, OFF by default, not wired into the bot. Run: python -m tests.test_regime_trend"""
import ast, os, sys, importlib.util
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "research", "day-1215-regime-trend")
sys.path.insert(0, D)
ok = fail = 0


def check(name, cond):
    global ok, fail
    ok += bool(cond); fail += (not cond)
    print(("PASS " if cond else "FAIL ") + name)


import odr_quiet as Q
import trend as T

check("module OFF by default", Q.ENABLED is False)
for f in ("server.py", "engine/live.py", "engine/lit_live.py"):
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        src = open(p, encoding="utf-8", errors="ignore").read()
        names = {n.module or "" for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)} | \
                {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
        check(f"{f} does not import odr_quiet / trend", not any("odr_quiet" in x or "regime_trend" in x or x == "trend" for x in names) and "odr_quiet" not in src)

# synthetic: an up drive on a quiet night
o = [100, 104, 108, 112]; h = [104.5, 108.5, 112.5, 113]; l = [99.9, 103.5, 107.5, 111]; c = [104, 108, 112, 112.5]
p = Q.plan(o, h, l, c, adr=60.0, quiet=True)
check("synthetic long drive -> long plan", p and p["d"] == 1 and p["stop"] == 99.9 - 0.25 and abs(p["target"] - (112 + 2 * (112 - 99.65))) < 1e-9)
check("busy overnight -> no plan", Q.plan(o, h, l, c, adr=60.0, quiet=False) is None)
check("small drive -> no plan", Q.plan(o, h, l, c, adr=200.0, quiet=True) is None)
check("quiet_overnight needs 120 history", Q.quiet_overnight(10, 5, 50, [0.5] * 50) is None)
check("quiet_overnight below median", Q.quiet_overnight(110, 100, 50, [0.5] * 200) is True)
check("sizing 0.4 x room", Q.micros(100, 0, -1000) == 1 and Q.micros(100, 0, -2000) == 3 and Q.micros(300, 0, -1000) == 0)

# module = backtest on real data (every ODR:G5 trade in 2024-01..2026-12-11)
days = T.load_days()
R = T.regimes(days)
bt = {t["day"]: t for t in T.all_trades(days)["ODR"] if R[t["day"]]["H5"] is True}
onr = [((x.on_h - x.on_l) / x.adr) if x.on_h is not None and x.adr == x.adr else float("nan") for x in days]
mine = {}
for k, x in enumerate(days):
    if x.date < T.START:
        continue
    q = Q.quiet_overnight(x.on_h, x.on_l, x.adr, onr[:k])
    pl = Q.plan(x.o, x.h, x.l, x.c, x.adr, q)
    if pl:
        mine[x.date] = pl
check(f"module trade days == backtest ODR:G5 days ({len(bt)})", set(mine) == set(bt))
check("same direction and risk", all(mine[d]["d"] == bt[d]["d"] and abs(mine[d]["risk_pts"] - bt[d]["risk"]) < 1e-9 for d in bt))
print(f"{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
