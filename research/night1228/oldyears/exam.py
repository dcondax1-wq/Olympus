"""The old-years exam (exam A): 15 frozen rules, one reading. PREREG.md fixes every number here. Paper research only, no orders.

    python -X utf8 exam.py <root>     # root = the folder clean.py made. Real bars: one reading, kept in the private folder beside <root>, never in git; a second run only shows it again.
"""
import argparse, datetime as dt, hashlib, json, os, sys, time
from multiprocessing import get_context
from rules import *

REF = {"NQ": 266.0, "ES": 63.0}            # median 20-day average cash-session range Oct 2021 - Dec 2026 (ES: Apr 2025 - Dec 2026), points: the market today's costs belong to
SPANS = [("2010-13", "2010-06-06", "2013-12-31"), ("2014-17", "2014-01-01", "2017-12-31"), ("2018-21", "2018-01-01", "2021-10-15"), ("all", "2010-06-06", "2021-10-15")]
LAST = "2021-10-15"                        # our own bars start with the session of 2021-10-18
DRAWS, BLOCK, SEED = 20000, 5, 1228
P_PRIMARY, P_ALL, P_RANDOM = .05 / len(PRIMARY), .05 / len(ALL), .05
SEALED = ["PREREG.md", "rules.py", "exam.py", "clean.py", "nt.py", "frozen.json", "events_2010_2021.csv", "own_years.json"]
NAME = dict(BOOK_A="Book A (big gap + first-hour break + open drive)", NOISE="Noise-area rule", O5="Big gap", IBX="First-hour break with the gap", OD="Open drive", BOOK_B="Book B (big gap + first-hour break + noise area)",
            BOOK_C="Book C (big gap + first-hour break)", CRABEL="Crabel stretch", RANGE30="30-minute range", S3="Go-with only (S3)", MONDAY="Long on Mondays", DAY20="20-hour breakout, day session",
            R7="Keltner break, 1-hour (R7)", R1="Fisher opening-range A (R1)", DIP="Trend-day dip")
ASIDE = dict(IBX_ALL_DAYS="First-hour break, news days traded too", BOOK_B_FULL="Book B, half days left out of the averages", BOOK_C_FULL="Book C, half days left out of the averages")
REAL = ("ninjatrader", "databento")
R = None; TR = None; DAYS = None


def seal(): return {f: sha(os.path.join(HERE, f)) for f in SEALED}


def boot_p(v):
    """one-sided p: how often a market with this swing and NO edge gives a mean at least this good (5-day blocks, studentised)"""
    n = len(v) // BLOCK
    if n < 10 or v.std() == 0: return 1.0
    x = np.r_[v, v[:BLOCK]]; b = np.array([x[i:i + BLOCK].mean() for i in range(len(v))]); obs = v.mean() / (b.std() / n ** .5); c = b - v.mean(); rng = np.random.default_rng(SEED); hit = 0
    for _ in range(DRAWS // 2000): d = c[rng.integers(0, len(c), (2000, n))]; hit += int((d.mean(1) / (d.std(1) / n ** .5) >= obs).sum())
    return (1 + hit) / (DRAWS + 1)


def vec(tr, val):
    v = np.zeros(len(DAYS[0]))
    for t, x in zip(tr, val):
        if t["day"] in DAYS[1]: v[DAYS[1][t["day"]]] += x
    return v


def numbers(tr, val, a, z):
    q = np.array([a <= d <= z for d in DAYS[0]]); X = [(t["t_out"], x) for t, x in zip(tr, val) if a <= t["day"] <= z and t["day"] in DAYS[1]]; x = np.array([y for _, y in sorted(X)]); nd = int(q.sum())
    if len(x) < 3 or not nd: return dict(n=len(x), days=nd, net=round(float(x.sum()), 2))
    e = np.r_[0, np.cumsum(x)]; loss = -x[x < 0].sum(); mo = {}
    for d, y in zip([d for d, k in zip(DAYS[0], q) if k], vec(tr, val)[q]): mo[d[:7]] = mo.get(d[:7], 0) + y
    return dict(n=len(x), days=nd, week=round(len(x) / nd * 5, 1), win=round(100 * float((x > 0).mean())), pf=round(float(x[x > 0].sum() / loss), 2) if loss else None, net=round(float(x.sum()), 2), month=round(float(x.sum() / nd * 21), 2),
                a_trade=round(float(x.mean()), 2), drop=round(float((np.maximum.accumulate(e) - e).max())), losing_months=f"{sum(v < 0 for v in mo.values())}/{len(mo)}")


def week_of(tr):
    """per Monday trade the same long trade on every weekday of its own week, $ in today's size (Monday itself included)"""
    mm = R.mm; by = {}
    for a in R.M.clocked(mm, 1080, 955, np.ones(mm.nd)).to_numpy(): d = mm.days[mm.day[int(a[0])]]; by.setdefault(tuple(d.isocalendar())[:2], []).append((a[3], a[4]))
    return [np.array([usd(dict(ref=p, px=q, side=1, why="TIME"), R.sym, R.scale(t["day"])) for p, q in by[tuple(pd.Timestamp(t["day"]).isocalendar())[:2]]]) for t in tr]


def p_money(r, tr, v):
    """MONDAY must also beat the average weekday of its own week: in a market that rose eightfold, being long is no edge"""
    p = boot_p(vec(tr, v)); return max(p, boot_p(vec(tr, [x - w.mean() for x, w in zip(v, week_of(tr))]))) if r == "MONDAY" else p


# ---------------------------------------------------------------- the random check: every trade moved 1 to 20 sessions later, same clock time, random side, same stop / target distance, same kind of exit
def twins(rule):
    """per trade the $ of its 40 twins (20 later sessions x 2 sides), in today's size. MONDAY: the same long trade on every weekday of its own week."""
    m, S, B, E = R.m, R.S, R.B, R.E; full = [int(k) for k in np.flatnonzero(m.full)]; at = {k: i for i, k in enumerate(full)}; out = []
    if rule == "MONDAY": return rule, week_of(TR["MONDAY"])
    tr = TR[rule]; ks = np.searchsorted(m.day, [E.dn(t["day"]) for t in tr]); trail = {d: S.na_trail(B, 1.0, 14, d) for d in (1, -1)}
    for t, k in zip(tr, ks):
        k = int(k); g = R.scale(t["day"]); o = []
        if k not in at: out.append(np.zeros(1)); continue                       # half day: no cash-session twin (DAY20 only)
        off = m.tix[t["t_in"]] - m.f[k]; xm = E.FLAT if t["why"] != "SIGNAL" else int(m.M[m.tix[t["t_out"]]]); td = None if t["tgt"] is None else abs(t["tgt"] - t["ref"])
        for q in full[at[k] + 1:at[k] + 21]:
            for d in (1, -1):
                if rule == "NOISE":
                    b = B.pos[E.ds(m.day[q])]; j = off - 1; en = B.O[b, j + 1] + d * T; w = S.walk(B, b, j, d, en - d * (t["risk"] + T), "trail", trail=trail[d], upd="check"); u = E.noise_trade(m, B, w) if w else None
                else:
                    e = m.f[q] + off; u = E.fill(m, e, d, m.O[e] - d * t["risk"], None if td is None else m.O[e] + d * td, max(xm, int(m.M[e]) + 5))
                if u: o.append(usd(dict(ref=u["ref"], px=u["px"], side=d, why=u["why"]), R.sym, g))
        out.append(np.array(o) if o else np.zeros(1))
    return rule, out


def random_p(tw, real):
    rng = np.random.default_rng(SEED); s = np.zeros(DRAWS)
    for o in tw: s += o[rng.integers(0, len(o), DRAWS)]
    return (1 + int((s >= real).sum())) / (DRAWS + 1), float(s.mean())


# ---------------------------------------------------------------- a fresh Builder 50K on these days, in today's size (information only)
def evals(tr):
    m, G = R.m, R.G; D = {}
    for t in sorted(tr, key=lambda t: t["t_in"]):
        if t["day"] not in DAYS[1]: continue
        a, z = m.tix[t["t_in"]], m.tix[t["t_out"]]; g = R.scale(t["day"]); p = usd(t, R.sym, g); w = ((m.L[a:z].min() - t["ref"]) if t["side"] > 0 else (t["ref"] - m.H[a:z].max())) if z > a else 0.0
        D.setdefault(t["day"], []).append((p, min(p, (w / g - 1) * PV[R.sym] - FEE)))
    mean = np.mean([p for v in D.values() for p, _ in v]); out = {}
    for nm, sub in (("as_tested", 0.0), ("no_edge", mean)):
        pl = []
        for d in DAYS[0]:
            c = lo = 0.0
            for p, w in D.get(d, []): lo = min(lo, c + w); c += p - sub
            pl.append((c, min(lo, c)))
        out[nm] = G.evaluate(np.array(pl), N=4000)
    return out


def setup(root, sym, literal=False, last=LAST):
    global R, TR, DAYS
    R = Rules(root, sym, REF[sym], literal); TR = R.all(); m = R.m
    d = [x for x in (R.E.ds(m.day[k]) for k in m.rt) if np.isfinite(R.adr.get(x, np.nan)) and x <= last]; DAYS = (d, {x: i for i, x in enumerate(d)})
    for r in TR: TR[r] = [t for t in TR[r] if t["day"] in DAYS[1]]                       # the same days for every rule: from the 21st session on
    return R


def read(root, sym="NQ", spans=SPANS, last=LAST, pool=4, light=False):
    setup(root, sym, last=last); sc = lambda t: R.scale(t["day"]); today = {r: [usd(t, sym, sc(t)) for t in TR[r]] for r in ALL}; out = {}
    tw = {} if light else dict(get_context("fork").Pool(pool).map(twins, sorted(SINGLE, key=lambda r: r != "NOISE"), chunksize=1)); ident = {r: {id(t): i for i, t in enumerate(TR[r])} for r in SINGLE}
    for r in ALL:
        tr, v = TR[r], today[r]; o = dict(name=NAME[r], role="primary" if r in PRIMARY else "secondary", today={n: numbers(tr, v, a, z) for n, a, z in spans}); w = vec(tr, v); s = sorted(v, reverse=True); o["p_money"] = p_money(r, tr, v); o["t"] = round(float(w.mean() / w.std() * len(w) ** .5), 2) if w.std() else 0.0
        o["without_10_best"] = round(sum(s[10:])); o["worst_fills"] = {n: numbers(tr, [usd(t, sym, sc(t), "worst") for t in tr], a, z).get("month") for n, a, z in spans}; o["long"] = round(sum(x for t, x in zip(tr, v) if t["side"] > 0)); o["short"] = round(sum(v)) - o["long"]
        o["face"] = {n: numbers(tr, [usd(t, sym) for t in tr], a, z) for n, a, z in spans}                                                      # fixed ticks and fee at the old price level
        cost = lambda t, g: (4 + {"STOP": 2, "SIGNAL": 2, "TARGET": 0}.get(t["why"], 1)) * T + FEE / PV[sym]
        o["cost_share_fixed"] = {n: round(100 * float(np.mean([cost(t, 1) / R.adr[t["day"]] for t in tr if a <= t["day"] <= z] or [np.nan])), 1) for n, a, z in spans}; o["cost_share_today"] = round(100 * float(np.mean([cost(t, 1) for t in tr] or [np.nan])) / REF[sym], 1)
        if not light:
            T2 = [tw[t["rule"]][ident[t["rule"]][id(t)]] for t in tr]; o["p_random"], o["random_mean"] = random_p(T2, sum(v)); o["eval_50k"] = evals(tr) if tr else None
        out[r] = o
    if not light:
        out_b = {}
        for r, tr in R.beside(TR["NOISE"]).items(): tr = [t for t in tr if t["day"] in DAYS[1]]; v = [usd(t, sym, sc(t)) for t in tr]; out_b[r] = {n: {q: x.get(q) for q in ("n", "month", "pf")} for n, a, z in spans for x in [numbers(tr, v, a, z)]}
        judge(out, [n for n, _, _ in spans if n != "all"])
    return dict(sym=sym, days=len(DAYS[0]), first=DAYS[0][0], last=DAYS[0][-1], skipped=R.skipped, ref=REF[sym], rules=out, beside=None if light else out_b)


def judge(out, spans):
    for r, o in out.items():
        lim = P_PRIMARY if o["role"] == "primary" else P_ALL; plus = [o["today"][n]["net"] > 0 for n in spans if o["today"][n]["days"] >= 200]; net = o["today"]["all"]["net"]      # a span that was not bought does not count
        marks = dict(money=o["p_money"] < lim, every_span=len(plus) >= 2 and all(plus), beats_random=o["p_random"] < P_RANDOM); o["limit"], o["marks"], o["p_times_all"] = lim, marks, round(min(1.0, o["p_money"] * len(out)), 4)
        o["verdict"] = "PASS" if all(marks.values()) else "FAIL" if net <= 0 or len(plus) - sum(plus) >= 2 else "NOT PROVEN"; o["strong"] = bool(o["verdict"] == "PASS" and o["p_money"] < P_ALL)


# ---------------------------------------------------------------- report
def report(J, kind, own):
    pp = lambda p, n=4: f"under {10 ** -n:.{n}f}" if p < 10 ** -n else f"{p:.{n}f}"
    f = lambda x: "-" if x is None else f"{x:+,.0f}"; A = J["rules"]; sp = [n for n, _, _ in SPANS if n != "all"]; L = []
    pr = {r: A[r]["verdict"] for r in PRIMARY}; head = " ; ".join(f"{A[r]['name']}: {v}{' (strong)' if A[r]['strong'] else ''}" for r, v in pr.items())
    if kind == "databento": L += ["> **PRIVATE. Made from Databento bars: their licence covers internal use only, results included. Never commit this page, never put its numbers in STATE.md or on a site.**", ""]
    if kind not in REAL: L += [f"> **MADE-UP BARS ({kind}). This page only proves the machine works. No number here says anything about the market.**", ""]
    L += [f"# Old-years exam, {J['first']} to {J['last']} ({J['days']:,} days)", "", f"**{head}**", "", f"$ a month on 1 M{J['sym']}, in **today's size**: the old day's move is blown up to a {J['ref']:.0f}-point daily range and today's costs are taken off ($1.90, 4 ticks in, 2 on stops).", "",
          "| Rule | trades a week | " + " | ".join(sp) + " | **all years** | our years (2021-26) | profit factor | worst drop | luck, money | luck, random days | verdict |", "|" + "---|" * (len(sp) + 9)]
    def row(r):
        o = A[r]; t = o["today"]; a = t["all"]; return f"| {'**' if r in PRIMARY else ''}{o['name']}{'**' if r in PRIMARY else ''} | {a.get('week', 0)} | " + " | ".join(f(t[n].get("month")) for n in sp) + f" | **{f(a.get('month'))}** | {f(own.get(r))} | {a.get('pf')} | ${a.get('drop', 0):,} | {pp(o['p_money'])} (limit {o['limit']:.4f}) | {pp(o['p_random'], 3)} | **{o['verdict']}** |"
    L += [row(r) for r in PRIMARY] + ["| *secondary, cannot rescue a primary* |" + " |" * (len(sp) + 8)] + [row(r) for r in ALL if r not in PRIMARY]
    L += [""] + [f"- Beside, not judged: {ASIDE[r]}: " + ", ".join(f"{n} {f(x[n]['month'])}" for n in sp + ["all"]) + " $ a month" for r, x in J["beside"].items()]
    L += ["", "PASS = luck under the limit, money made in every span with enough sessions (at least two), and better than the same trades moved 1-20 days later on a random side (under 0.05). FAIL = lost money in all, or in two of three spans. The rest is NOT PROVEN.", "",
          "## The same trades at the old price level, fixed ticks (information, does not decide)", "", "| Rule | " + " | ".join(f"{n}: $ a month / cost in % of the daily range" for n in sp) + " | cost share today | worst fills, today's size, all years | without the 10 best | long / short |", "|" + "---|" * (len(sp) + 5)]
    L += [f"| {A[r]['name']} | " + " | ".join(f"{f(A[r]['face'][n].get('month'))} / {A[r]['cost_share_fixed'][n]}%" for n in sp) + f" | {A[r]['cost_share_today']}% | {f(A[r]['worst_fills']['all'])} | {f(A[r]['without_10_best'])} | {f(A[r]['long'])} / {f(A[r]['short'])} |" for r in ALL]
    L += ["", "## A fresh Builder 50K on such days, today's size, one year (information)", "", "| Rule | passes | same trades without their edge | days to pass |", "|---|---|---|---|"] + [f"| {A[r]['name']} | {e['as_tested']['pas']}% | {e['no_edge']['pas']}% | {e['as_tested']['days']} |" for r in ALL if (e := A[r]["eval_50k"])]
    return "\n".join(L).replace("nan%", "-") + "\n"


def private(root):
    """real results live beside the bars, outside git"""
    d = os.path.join(os.path.dirname(os.path.abspath(root)), "private")
    if d.startswith(REPO + os.sep): raise SystemExit("STOP: real bars and results may not lie inside the repo folder")
    os.makedirs(d, exist_ok=True); return d


def main(a):
    t0 = time.time(); meta = json.load(open(os.path.join(a.root, "data", "meta.json"))); real = meta["kind"] in REAL; out = private(a.root) if real else a.root; keep = os.path.join(out, "RESULT.json")
    if real:
        want = json.load(open(os.path.join(HERE, "seal.json")))["sha256"]; bad = [f for f, h in seal().items() if want.get(f) != h]
        if bad: raise SystemExit(f"STOP: changed after the plan was sealed: {bad}. The exam may only run with the sealed files.")
        if os.path.exists(keep): J = json.load(open(keep)); print("Already read on", J["read_at"], "- one reading only, showing it again.\n"); print(open(os.path.join(out, "RESULT.md")).read()); return J
        if not meta.get("overlap", {}).get("ok"): raise SystemExit("STOP: the Oct-Dec 2021 overlap check has not passed. No reading.")
        yr = {int(y): n["full"] for y, n in meta["NQ"]["sessions_by_year"].items()}; has = [n for n, x, z in SPANS[:3] if sum(yr.get(y, 0) for y in range(int(x[:4]), int(z[:4]) + 1)) >= 260]                      # 260: the 2021 bars after the exam and the first 20 sessions do not count
        if len(has) < 2: raise SystemExit(f"STOP: only {has or 'no span'} has enough sessions; the plan needs two spans. No reading, nothing used up.")
    J = dict(kind=meta["kind"], read_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), seal=seal(), data={k: v for k, v in meta.items() if k != "kind"}, **read(a.root, a.sym))
    if os.path.exists(os.path.join(a.root, "data", "ES_5m.csv")) and a.sym == "NQ" and not a.no_es:                                             # side check, never part of a verdict
        import subprocess; p = subprocess.run([sys.executable, "-X", "utf8", os.path.abspath(__file__), a.root, "--es-only"], capture_output=True, text=True); J["ES"] = json.loads(p.stdout.splitlines()[-1]) if p.returncode == 0 else dict(error=p.stderr[-400:])
    J["seconds"] = round(time.time() - t0); own = json.load(open(os.path.join(HERE, "own_years.json")))["month_today_size"]; md = report(J, J["kind"], own)
    if "ES" in J and "error" not in J["ES"]: md += "\n## ES side check, 1 MES, today's size, $ a month (never part of a verdict)\n\n" + "\n".join(f"- {NAME[r]}: " + ", ".join(f"{n} {v:+,.0f}" for n, v in x.items()) for r, x in J["ES"].items()) + "\n"
    json.dump(J, open(keep, "w"), indent=1, default=float); open(os.path.join(out, "RESULT.md"), "w").write(md); print(md); print("seconds", J["seconds"]); return J


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("root", nargs="?"); p.add_argument("--sym", default="NQ"); p.add_argument("--no-es", action="store_true"); p.add_argument("--es-only", action="store_true"); p.add_argument("--seal", action="store_true"); a = p.parse_args()
    if a.seal: json.dump(dict(sealed_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), sha256=seal()), open(os.path.join(HERE, "seal.json"), "w"), indent=1); print("sealed", len(SEALED), "files")
    elif a.es_only: J = read(a.root, "ES", light=True); print(json.dumps({r: {n: x.get("month") or 0.0 for n, x in o["today"].items()} for r, o in J["rules"].items()}))
    else: main(a)
