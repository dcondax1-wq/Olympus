"""Tests 6 + 9: every knob one step down / up (one at a time), the true price level, and the book without each member. -> wobble.json"""
import copy, json, os, sys, time
from multiprocessing import Pool
import lib as L

PERS = {**L.PER, "2026 Jul-Dec": ("2026-07-01", L.END), "all": (L.SINCE, L.END)}
V = []


def v(m, name, fn, kind="number"):
    V.append((m, name, fn, kind))


def setp(m, *path_val):
    *path, val = path_val
    def f(G, P):
        x = P[m]
        for k in path[:-1]:
            x = x[k]
        x[path[-1]] = val
    return f


def ema_win(a, z):
    def f(G, P):
        G.SE.WINS["wob"] = (a, z); P["EMA"]["E"]["win"] = "wob"
    return f


def ema_stop(lo, hi):
    def f(G, P):
        G.SE.MIN_STOP, G.SE.MAX_STOP = lo, hi; G.d.pop("cand", None)
    return f


def md_kz(*w):
    def f(G, P):
        G.SM.KZ["wob"] = w; P["MD"]["flt"]["kz"] = "wob"
    return f


def md_stop(lo, hi):
    def f(G, P):
        G.SM.MIN_STOP, G.SM.MAX_STOP = lo, hi
    return f


def md_vk(k):
    def f(G, P):
        for x in G.M.ctx:
            if x.get("vix_move"):
                x["vix_move"] *= k
    return f


def sr_win(a, z):
    def f(G, P):
        G.SR.WINDOWS["wob"] = (a, z); P["SR"]["key"]["win"] = "wob"
    return f


def sr_tg(x):
    def f(G, P):
        G.SR.TGTS = tuple(G.SR.TGTS) + (x,); P["SR"]["key"]["tg"] = x
    return f


def sr_min(lo):
    def f(G, P):
        a = G.SR.outcomes.__defaults__; G.SR.outcomes.__defaults__ = (a[0], lo, a[2])
    return f


for a, z, n in ((150, 570, "start 02:30"), (210, 570, "start 03:30"), (180, 540, "end 09:00"), (180, 600, "end 10:00")):
    v("EMA", n, ema_win(a, z))
for k, a in (("be", (0.75, 1.25)), ("beo", (0.25, 2.25)), ("vk", (0.8, 1.2)), ("min_rr", (1.25, 1.75)), ("bank", (6.0, 10.0))):
    for x in a:
        v("EMA", f"{k} {x}", setp("EMA", "X", k, x))
v("EMA", "trigger candle 0.25 ATR", setp("EMA", "E", "disp", 0.25))
v("EMA", "stop range 4-60", ema_stop(4.0, 60.0)); v("EMA", "stop range 8-100", ema_stop(8.0, 100.0))
for k, x, n in (("trend", "t15", "15m trend only"), ("trend", "t60", "1h trend only"), ("trend", "all3", "15m + 1h + 4h trend"), ("pull", "e21", "pullback to EMA 21"),
                ("pull", "any", "any pullback"), ("sweep", 0, "no sweep needed"), ("reg", "none", "Mondays too")):
    v("EMA", n, setp("EMA", "E", k, x), "switch")
v("EMA", "no breakeven", setp("EMA", "X", "be", None), "switch"); v("EMA", "15-minute check on", setp("EMA", "X", "tchk", (3, 0.3, 0.5)), "switch")

for w in (18, 30):
    v("MD", f"wait {w} bars", setp("MD", "gen", "W", w))
for w in (36, 60):
    v("MD", f"look back {w} bars", setp("MD", "gen", "LB", w))
for x in (0.4, 0.6):
    v("MD", f"sweep depth {x}", setp("MD", "flt", "depth", x))
v("MD", "London 01:30-04:30", md_kz((90, 270), (570, 660))); v("MD", "London 02:30-05:30", md_kz((150, 330), (570, 660)))
v("MD", "NY to 10:30", md_kz((120, 300), (570, 630))); v("MD", "NY to 11:30", md_kz((120, 300), (570, 690)))
v("MD", "stop range 4-60", md_stop(4.0, 60.0)); v("MD", "stop range 8-100", md_stop(8.0, 100.0))
v("MD", "vk 0.8", md_vk(0.8)); v("MD", "vk 1.2", md_vk(1.2))
for p, x, n in ((("gen", "tf"), 15, "15m MACD"), (("gen", "osc"), "hist", "histogram"), (("gen", "lv"), "sess", "session levels only"), (("sim", "ent"), "lim", "limit entry"),
                (("sim", "be"), 1.25, "breakeven at 1R"), (("sim", "tc"), False, "no 15-minute check"), (("flt", "maxpd"), 2, "2 a day"), (("flt", "kz"), "ny", "NY only"), (("flt", "kz"), "lon", "London only")):
    v("MD", n, setp("MD", *p, x), "switch")

for k, a in (("W", (3, 5)), ("disp", (0.2, 0.4)), ("max_stop", (60.0, 100.0))):
    for x in a:
        v("SR", f"{k} {x}", setp("SR", "key", k, x))
v("SR", "depth 0.1 ATR", setp("SR", "key", "depth", 0.1)); v("SR", "min stop 4", sr_min(4.0)); v("SR", "min stop 8", sr_min(8.0))
v("SR", "target 1.75R", sr_tg(1.75)); v("SR", "target 2.25R", sr_tg(2.25))
v("SR", "from 09:45", sr_win(585, 720)); v("SR", "to 11:30", sr_win(570, 690)); v("SR", "to 12:30", sr_win(570, 750))
for k, x, n in (("lv", "all", "no opening range level"), ("lv", "pdon", "yesterday + overnight only"), ("conf", "cisd", "CISD close"), ("idm", False, "no inducement"), ("entry", "lim", "limit entry"),
                ("maxpd", 2, "2 a day"), ("be", 1.25, "breakeven at 1R"), ("tc", False, "no 15-minute check")):
    v("SR", n, setp("SR", "key", k, x), "switch")

W = None


def job(i):
    global W
    if W is None:
        W = L.world()
    base = json.load(open(os.path.join(os.environ["ATL_TMP"], "T.json")))
    if i == "true":
        T = L.Gen(L.tape(), true_price=True, one_min=True).all()
        json.dump(T, open(os.path.join(os.environ["ATL_TMP"], "T_true.json"), "w"))
        m, name, kind, changed = "ALL", "true price level", "data", None
    elif isinstance(i, str):
        T, m, name, kind = base, i, f"book without {i}", "drop"
    else:
        m, name, fn, kind = V[i]
        G = L.Gen(L.tape(), one_min=(m == "MD"))
        P = L.live_params(); fn(G, P)
        T = {**base, m: {"EMA": G.ema, "MD": G.md, "SR": G.sr}[m](P[m])}
    B = L.book(T, W, tuple(x for x in L.MEM if not (kind == "drop" and x == m)))
    f = lambda U: {c: {p: L.st(U, *z, c) for p, z in PERS.items()} for c in ("C1", "CM")}
    return {"m": m, "name": name, "kind": kind, "member": f(T[m]) if m in T and kind != "drop" else ({k: f(T[k]) for k in L.MEM} if m == "ALL" else None), "book": f(B)}


if __name__ == "__main__":
    t0 = time.time()
    base = json.load(open(os.path.join(os.environ["ATL_TMP"], "T.json")))
    f = lambda U: {c: {p: L.st(U, *z, c) for p, z in PERS.items()} for c in L.COSTS}
    live = {"member": {m: f(base[m]) for m in L.MEM}, "book": f(L.book(base, L.world()))}
    with Pool(int(sys.argv[1]), maxtasksperchild=1) as po:      # one variant a process: patched module settings can never leak
        R = po.map(job, ["true", *L.MEM, *range(len(V))], chunksize=1)
    json.dump({"live": live, "rows": R}, open(os.path.join(L.HERE, "wobble.json"), "w"), indent=0)
    print(len(R), "rows", f"{time.time() - t0:.0f}s")
