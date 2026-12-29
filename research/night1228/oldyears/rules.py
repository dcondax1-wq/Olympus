"""The 15 frozen rules on any 5-minute history. The rule code itself is a byte-for-byte copy of the six lanes (frozen/, hashes in frozen.json);
this file only points it at another data folder and puts every trade into one common form. Paper research only, no orders.

A "root" is a folder laid out like the repo: root/data/{NQ,ES}_5m.csv + _rolls.json + news/events.csv, root/tools, root/research/... One root per process."""
import ast, hashlib, inspect, json, os, shutil, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); FROZEN = os.path.join(HERE, "frozen")
PLACE = {"div_search.py": "tools", "harness.py": "tools/quant", "instruments.py": "tools/quant", "instruments.json": "tools/quant", "book_engine.py": "research/night1228/book", "orb_engine.py": "research/night1228/orb",
         "discretion_lane.py": "research/night1228/discretion", "momentum_mom.py": "research/night1228/momentum", "momentum_picks.py": "research/night1228/momentum", "amt.py": "research/day-1215-amt",
         "methods_core.py": "research/night1228/methods", "methods_ten.py": "research/night1228/methods", "liquidity_liq.py": "research/night1228/liquidity", "liquidity_dayread.py": "research/night1228/liquidity", "bstops_core.py": "research/flowbase/b-stops"}
NAMED = {"methods_core.py": "core.py", "methods_ten.py": "ten.py", "liquidity_liq.py": "liq.py", "liquidity_dayread.py": "dayread.py", "bstops_core.py": "core.py"}      # the name the file has in its own lane
SINGLE = ["NOISE", "O5", "IBX", "OD", "CRABEL", "RANGE30", "S3", "MONDAY", "DAY20", "R7", "R1", "DIP"]
BOOKS = {"BOOK_A": ["O5", "IBX", "OD"], "BOOK_B": ["O5", "IBX", "NOISE"], "BOOK_C": ["O5", "IBX"]}
PRIMARY = ["NOISE", "BOOK_B", "BOOK_C"]; ALL = PRIMARY + ["BOOK_A", "O5", "IBX", "OD", "CRABEL", "RANGE30", "S3", "MONDAY", "DAY20", "R7", "R1", "DIP"]
BESIDE = ["IBX_ALL_DAYS", "BOOK_B_FULL", "BOOK_C_FULL"]                 # shown beside, never judged: the first-hour break without its news skip; books B and C with half days left out of the averages
T, FEE, PV = .25, 1.90, {"NQ": 2.0, "ES": 5.0}
FLOOR = {"NQ": 10.0, "ES": 2.5}                       # smallest stop of the noise rule, S3, R7 and R1, in points, at 2021-26 price levels
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()


def check_frozen():
    want = json.load(open(os.path.join(HERE, "frozen.json"))); bad = [f for f, h in want["sha256"].items() if sha(os.path.join(FROZEN, f)) != h]
    if bad or set(want["sha256"]) != set(PLACE): raise SystemExit(f"BROKEN: frozen rule code was changed: {bad or 'file list'}")


def make_root(root):
    """copy the frozen code into root at the paths it expects; root/data is made by clean.py (or a copy of the repo's data)"""
    check_frozen()
    for f, d in PLACE.items(): os.makedirs(os.path.join(root, d), exist_ok=True); shutil.copyfile(os.path.join(FROZEN, f), os.path.join(root, d, NAMED.get(f, f)))
    os.makedirs(os.path.join(root, "data", "news"), exist_ok=True); [shutil.copyfile(os.path.join(REPO, "data", f), os.path.join(root, "data", f)) for f in ("VXN_1d.csv", "VIX_1d.csv")]      # read by the shared class, used by none of these rules


class Rules:
    def __init__(s, root, sym="NQ", ref=None, literal=False):
        """ref = the daily range of 2021-26 that today's costs and the 10-point floor belong to; None or literal = the floor stays at 10 points"""
        root = os.path.abspath(root)
        for d in ("tools/quant", "tools", "research/day-1215-amt", "research/night1228/momentum", "research/night1228/discretion", "research/night1228/orb", "research/night1228/book", "research/night1228/methods", "research/night1228/liquidity"): sys.path.insert(0, os.path.join(root, d))
        import book_engine as E, div_search as S, orb_engine as G, discretion_lane as L, momentum_mom as M
        if not all(os.path.abspath(x.__file__).startswith(root + os.sep) for x in (E, S, G, L, M)): raise SystemExit("rule code was loaded from another folder: use one process per root")
        s.E, s.S, s.G, s.L, s.M, s.sym, s.root = E, S, G, L, M, sym, root
        s.m = E.Mkt(sym); s.B = E._days(s.m)[1]; s.day_no = {d: k for k, d in enumerate(s.B.days)}
        s.adr = {E.ds(s.m.day[k]): v for k, v in s.m.adr20.items()}; s.ref = ref
        s.scale = lambda d: 1.0 if ref is None or not np.isfinite(s.adr.get(d, np.nan)) else s.adr[d] / ref      # daily range then / daily range of 2021-26
        s.fl = {d: FLOOR[sym] * (1.0 if literal else s.scale(d)) for d in s.B.days}
        src = inspect.getsource(S.run_na); assert src.count("max(10.0, 0.25 * sg)") == 1
        ns = dict(S.__dict__); ns["_FL"] = [s.fl[d] for d in s.B.days]; exec(src.replace("max(10.0, 0.25 * sg)", "max(_FL[k], 0.25 * sg)"), ns); s.run_na = ns["run_na"]
        t = ast.parse(open(os.path.join(root, PLACE["momentum_picks.py"], "momentum_picks.py")).read()); ns = dict(M.__dict__)      # only the two rule functions; the rest of that file is a report
        exec(compile(ast.Module([n for n in t.body if isinstance(n, ast.FunctionDef) and n.name in ("day20", "monday")], []), "picks", "exec"), ns); s._day20, s._monday = ns["day20"], ns["monday"]
        s.mm = None
        def part(folder, f, names, ns):                                                        # only the named functions of a lane file; its report code stays out
            t = ast.parse(open(os.path.join(root, folder, f)).read()); body = [n for n in t.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]; assert len(body) == len(names); exec(compile(ast.Module(body, []), f, "exec"), ns); return ns
        s._part = part

    # ---- one common trade: day, entry / exit time, side, prices before costs, why it ended, stop distance, target, deepest open loss (points)
    def _t(s, rule, d, ti, to, side, ref, px, why, risk, tgt=None): return dict(rule=rule, day=d, t_in=int(ti), t_out=int(to), side=int(side), ref=float(ref), px=float(px), why=why, risk=float(risk), tgt=None if tgt is None else float(tgt))
    def _book(s, rule, u): return dict(s._t(rule, s.E.ds(u["d"]), s.m.T[u["e"]], s.m.T[u["x"]], u["s"], u["ref"], u["px"], u["why"], u["risk"], u["tg"]), raw=u)

    def noise(s): B = s.B; s.S._D["d"] = B; return [s._book("NOISE", s.E.noise_trade(s.m, B, w)) for w in s.run_na(dict(fam="NA", vm=1.0, start=(10, 0), maxn=99, exit="trail", upd="check", lb=14), B=B)]
    def dalton(s, r): return [s._book(r, u) for u in s.E.run_rule(s.m, r)]

    def orb(s, r):
        if not hasattr(s, "gm"): s.gm = s.G.market(s.sym)
        t = s.G.cr_rule(s.gm) if r == "CRABEL" else s.G.t_rule(s.gm, 30, True); B = s.B
        return [s._t(r, B.days[a.k], B.t[a.k, a.j], B.t[a.k, a.jx], a.d, a.e, a.x, "STOP" if a.stop else "TIME", abs(a.e - a.s)) for a in t.itertuples()]

    def s3(s):
        F = s.fl
        class Mk(s.L.Mkt):
            def walk(q, k, *a, **kw): q.floor = F[q.B.days[k]]; return super().walk(k, *a, **kw)
        q = Mk(s.sym); R = q.R; out = []
        for k, a, l in zip(R.k, R.adr, R["loc"]):
            if a == a and l == l and (w := q.s3(int(k))): out.append(s._t("S3", w["day"], w["t_in"], w["t_out"], w["d"], w["entry"], w["exit_px"], {"EOD": "TIME"}.get(w["exit"], w["exit"]), w["risk"]))
        return out

    def trend(s, r):
        if s.mm is None: s.mm = s.M.Mkt(s.sym)
        m = s.mm; t = s._day20(m) if r == "DAY20" else s._monday(m); K = {1: "STOP", 2: "SIGNAL", 3: "TIME"}
        return [s._t(r, str(m.days[m.day[int(a[0])]].date()), m.T[int(a[0])], m.T[int(a[1])], a[2], a[3], a[4], K[int(a[5])], a[7]) for a in t.to_numpy()]

    def methods(s, r):
        """R7 Keltner break and R1 Fisher "A" (lane methods). Their smallest stop is read per day, the rest is their code."""
        if not hasattr(s, "tm"):
            import core as K; assert os.path.abspath(K.__file__).startswith(s.root + os.sep)
            ns = s._part("research/night1228/methods", "ten.py", ("M", "first", "r1", "r7"), dict(K=K, np=np, pd=pd, os=os, NB=78, LASTJ=65)); t = open(os.path.join(s.root, "research/night1228/methods/ten.py")).read(); a = t.index("def trades(m, fn, late=0, **kw):"); f = t[a:t.index("\n\n\n", a)]
            assert f.count("m.minstop") == 2; exec(f.replace("m.minstop", "m.fl[k]"), ns); s.tm = ns["M"](s.sym); s.tm.fl = [s.fl[d] for d in s.tm.B.days]; s.tn = ns
        B = s.tm.B; return [s._t(r, B.days[t["k"]], B.t[t["k"], t["j"] + 1], B.t[t["k"], t["jx"]], t["d"], t["e"], t["x"], t["why"], t["risk"]) for t in s.tn["trades"](s.tm, s.tn[r.lower()])]

    def dip(s):
        """the trend-day dip (lane liquidity, pick 1 = G2|M|EOD|2), prices before costs"""
        import liq as Q; assert os.path.abspath(Q.__file__).startswith(s.root + os.sep); m = Q.Mkt(s.sym); ns = s._part("research/night1228/liquidity", "dayread.py", ("states", "fr", "dips"), dict(E=Q, S=s.S, np=np)); st, _ = ns["states"](m, s.sym, 1.0, s.B)
        return [s._t("DIP", str(m.days[w["k"]]), m.B.t[w["i"]], m.B.t[w["x"]], w["s"], w["fill"], w["px"], w["why"], w["risk"]) for w in Q.run(m, ns["dips"](m, st, "M"), "EOD", 2, (0, 0, 0))]

    def beside(s, noise):
        """the other readings of the same words (PREREG.md 2), for the lines beside the table"""
        E, m = s.E, s.m; news = E.NEWS
        try: E.NEWS = set(); out = dict(IBX_ALL_DAYS=s.dalton("IBX"))
        finally: E.NEWS = news
        rt = [int(k) for k in m.rt]; keep = m.adr20, m.atr; R_, A_, Rf, Af, pc = {}, {}, [], [], np.nan
        for k in rt:
            R_[k], A_[k] = (np.mean(Rf[-20:]) if len(Rf) >= 20 else np.nan), (np.mean(Af[-14:]) if len(Af) >= 14 else np.nan)
            if m.full[k]: Rf.append(m.rh[k] - m.rl[k]); Af.append(np.fmax(m.rh[k], pc) - np.fmin(m.rl[k], pc))
            pc = m.rc[k]
        try:
            m.adr20, m.atr = R_, A_; F = dict(O5=s.dalton("O5"), IBX=s.dalton("IBX"), NOISE=noise)
        finally: m.adr20, m.atr = keep
        for b in ("BOOK_B", "BOOK_C"): out[b + "_FULL"] = s.book(b, F)[0]
        return out

    def one(s, r): return s.methods(r) if r in ("R7", "R1") else s.dip() if r == "DIP" else s.noise() if r == "NOISE" else s.dalton(r) if r in ("O5", "IBX", "OD") else s.orb(r) if r in ("CRABEL", "RANGE30") else s.s3() if r == "S3" else s.trend(r)

    def book(s, name, T_):
        """one account, 1 micro a signal, no long and short at once (the book lane's own function decides what is skipped)"""
        raw = [dict(t["raw"], _i=(r, i)) for r in BOOKS[name] for i, t in enumerate(T_[r])]; taken, skipped, _ = s.E.book(s.m, raw); return [T_[u["_i"][0]][u["_i"][1]] for u in taken], skipped

    def all(s, only=None):
        need = only or ALL; T_ = {r: s.one(r) for r in SINGLE if r in need or any(r in BOOKS[b] for b in BOOKS if b in need)}; s.skipped = {}
        for b in BOOKS:
            if b in need: T_[b], s.skipped[b] = s.book(b, T_)
        return T_


COST = {"mid": (4, 2), "worst": (8, 4)}


def usd(t, sym="NQ", scale=1.0, fills="mid"):
    """$ on 1 micro. scale = daily range then / daily range of 2021-26: the price move is blown up to today's size and today's costs are taken off (scale 1 = the trade at face value)"""
    e, x = COST[fills]; pts = (t["px"] - t["ref"]) * t["side"] / scale; return (pts - (e + {"STOP": x, "SIGNAL": x, "TIME": 1, "LAST": 1, "TARGET": 0}[t["why"]]) * T) * PV[sym] - FEE
