"""One source = one lane's frozen rules, turned into one plain trade list. Called by tools/paper_desk.py, each in its own process
(two lanes have a module called `engine`). Research on paper: reads data/ only, no orders, no network.
    python -X utf8 research/paper_desk/adapters.py <noise|book|keltner|momentum|dip>   -> JSON on the last line:
    {"ok": {"RULE": true/false}, "hash": {"RULE": fingerprint of everything that makes its trades}, "trades": {"RULE": [[day, in, out, "long"/"short", $ on 1 MNQ after real costs], ...]}}
`ok` = the lane's own check of its frozen code. The dip had no paper log of its own, so the desk's fingerprint (kept in ledger.json) is its freeze."""
import hashlib, inspect, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
LANE = {"noise": "research/noise27", "book": "research/night1228/book", "keltner": "research/night1228/methods", "momentum": "research/night1228/momentum", "dip": "research/night1228/liquidity"}
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
src = lambda *f: "".join(inspect.getsource(x) for x in f)
hm = lambda j: "%02d:%02d" % divmod(570 + 5 * int(j), 60)                                       # column j of a 09:30 session
side = lambda s: "long" if s > 0 else "short"


def noise():
    import forward as F
    h = F.code(); B = F.S.D()
    return {"NOISE": h == F.FROZEN}, {"NOISE": sha(h + src(noise))}, {"NOISE": [[B.days[w["k"]], hm(w["j"] + 1), hm(w["exit_j"]), side(w["dir"]), float(F.usd(w))] for w in F.S.run_na(F.P, B=B)]}


def book():
    import engine as E, forward as F
    h = F.code(); m = E.Mkt(); R = {r: E.run_rule(m, r) for r in ("O5", "IBX", "NOISE")}; T = {}
    c = lambda i: f"{m.M[i] // 60:02d}:{m.M[i] % 60:02d}"
    for b in ("B", "C"):
        tk = E.book(m, [t for r in F.BOOKS[b][0] for t in R[r]])[0]
        T["BOOK-" + b] = [[E.ds(t["d"]), c(t["e"]), c(t["x"]), side(t["s"]), float(t["usd"])] for t in tk]
    return {k: h == F.FROZEN for k in T}, {k: sha(h + src(book)) for k in T}, T


def keltner():
    import core as K, ten as X
    fz = json.load(open(os.path.join(K.HERE, "paper_frozen.json")))["sha256"]; m = X.M("NQ"); ok, hs, T = {}, {}, {}
    for r, fn in (("R7", X.r7), ("R1", X.r1)):
        h = sha(src(fn, X.M, X.first, X.trades, K.walk, K.usd)); ok[r] = h == fz[r]; hs[r] = sha(h + src(keltner, K.S.Days.__init__, K.S.col_of))
        T[r] = [[m.B.days[t["k"]], hm(t["j"] + 1), hm(t["jx"]), side(t["d"]), float(K.usd(t))] for t in X.trades(m, fn)]
    return ok, hs, T


def momentum():
    import forward as F, numpy as np, pandas as pd
    m = F.m; T = {}
    for r, fn in (("MONDAY", F.monday), ("DAY20", F.day20)):
        t = fn(m); i, j = (t[k].to_numpy(np.int64) for k in "ij"); c = lambda q: pd.to_datetime(m.T[q], unit="s", utc=True).tz_convert(F.ET).strftime("%H:%M")
        T[r] = [[str(m.days[d].date()), a, z, side(s), float(u)] for d, a, z, s, u in zip(m.day[i], c(i), c(j), t["side"], F.usd(m, t))]
    h = sha(F.now + src(momentum, F.mom.H.load_bars, F.mom.H.rth_of, F.mom.H.data_sym)); return {k: F.now == F.FROZEN for k in T}, {k: h for k in T}, T


def dip():
    import dayread as G, liq as E
    S = G.S; h = sha(src(dip, E.Mkt, E.walk, E.run, G.states, G.dips, S.na_levels, S.Days.__init__, S.col_of) + str((E.TICK, E.PV, E.COMM, E.MID, E.E1500, E.E1555, S.CHECKS)))
    m = E.Mkt("NQ"); st, _ = G.states(m); W = E.run(m, G.dips(m, st, "M"), "EOD", 2)          # pick 1 of the liquidity report: two a day, out 15:55
    c = lambda i: "%02d:%02d" % divmod((int(m.e[i]) + 1080) % 1440, 60)
    return {"DIP": True}, {"DIP": h}, {"DIP": [[m.days[w["k"]], c(w["i"]), c(w["x"]), side(w["s"]), float(w["usd"])] for w in W]}


if __name__ == "__main__":
    k = sys.argv[1]; os.environ.setdefault("LIQ_CACHE", os.path.join(tempfile.gettempdir(), "paper_desk_cache")); sys.path.insert(0, os.path.join(ROOT, LANE[k])); out = sys.stdout; sys.stdout = sys.stderr
    ok, hs, T = {"noise": noise, "book": book, "keltner": keltner, "momentum": momentum, "dip": dip}[k]()
    out.write(json.dumps({"ok": ok, "hash": hs, "trades": {r: [t[:4] + [round(t[4], 2)] for t in v] for r, v in T.items()}}) + "\n")
