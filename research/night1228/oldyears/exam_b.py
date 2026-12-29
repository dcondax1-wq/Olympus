"""Exam B: LIT with its real 1-minute entry on Oct 2021 - Dec 2025, one reading. PREREG_B.md fixes every number here. Paper research only, no orders.

    python -X utf8 exam_b.py [folder ...]     # NinjaTrader's minute files, default data/nt_hist. Real bars: one reading, kept in <OLDYEARS_DATA>/private (never in git)
    python -X utf8 exam_b.py --seal | --own   # --own: LIT on our own 2026 minutes (the yardstick, and the check that this is the same LIT as everywhere else)

LIT itself is engine/lit.py with live_model_lit.json, untouched. This file only feeds it older minutes, takes real fills off and judges."""
import argparse, datetime as dt, json, os, sys, time
from multiprocessing import get_context
import numpy as np, pandas as pd
from rules import HERE, REPO, sha
sys.path[:0] = [os.path.join(REPO, "tools"), REPO]
import nt_hist_1m as H  # noqa: E402
from engine import lit  # noqa: E402
from engine.data import _clean_1m, from_frame  # noqa: E402
import exam  # noqa: E402

FIRST, LAST = "2021-10-18", "2025-12-26"; YEARS = ["2022", "2023", "2024", "2025"]; P_MONEY = P_RANDOM = .05
SEALED = ["PREREG_B.md", "exam_b.py", "exam.py", "rules.py", "own_b.json", "../../../engine/lit.py", "../../../engine/data.py", "../../../tools/nt_hist_1m.py", "../../../data/NQ_5m.csv", "../../../data/NQ_rolls.json"]
LIVE = {**lit.DEFAULTS, **json.load(open(os.path.join(REPO, "live_model_lit.json")))["lit"], "wk_stop": None}                  # the weekly half size needs two micros; at one micro it cannot act
_Q = lit.qty_for; lit.qty_for = lambda r, *a, **k: min(1, _Q(r))                                                              # one micro; no trade where the live size rule gives none
M = C = B1 = B5 = TW = None; seal = lambda: {f: sha(os.path.join(HERE, f)) for f in SEALED} | {"live_model_lit.json lit": __import__("hashlib").sha256(json.dumps(LIVE, sort_keys=True).encode()).hexdigest()}


def market(true_price=True):
    """our own 5-minute bars and LIT's setups on them. true_price: the VIX target is a % of the price the contract really had, as live sees it (the joined file is up to 32% too high in 2022)"""
    global M, C, B5
    M = lit.Market(); C = lit.candidates(M, ref="cisd"); B5 = lit.bars_5m(M); R = json.load(open(os.path.join(REPO, "data", "NQ_rolls.json")))["rolls"]
    if true_price:
        for x in M.ctx:
            if x.get("vix_move"): x["vix_move"] *= (x["open18"] - sum(r["gap"] for r in R if r["switch_t"] > M.t[x["s"]])) / x["open18"]


def minutes(path, tol):
    raw = H.da.read_bars(path); c = _clean_1m(raw[["time", *exam_cols, "volume"]], M.b); return lit.bars_1m(M, src=from_frame("NQ", "1m", c.drop(columns="bucket")), tol=tol)


exam_cols = ["open", "high", "low", "close"]
pts = lambda t: (t["pnl"] / t["qty"] + lit.COMM) / lit.PV                                                                      # the engine's points: 1 tick in, 1 tick out on market exits
def usd(t, i=4, o=2): return (pts(t) - (i - 1) * .25 - ((o - 1) * .25 if t["exit"] != "TARGET" else 0)) * lit.PV - 1.90       # real fills: 4 ticks in, 2 on every exit at market, $1.90
def run(days, tf="1m", **kw): return lit.run_x(M, C, {**LIVE, "tf": tf, **kw}, sessions=days, B1=B1, B5=B5)


def again(e_t, day_k, d, risk, tp):
    """one trade entered at the open of the minute e_t, managed and closed by LIT's own exit code"""
    k = int(np.searchsorted(B1.t, e_t))
    if k >= B1.n or int(B1.t[k]) != e_t or int(B1.day[k]) != day_k: return None
    e = float(B1.dirs(d)[3][k]) + lit.SLIP; i = int(np.searchsorted(M.t, e_t, side="right") - 1); z = dict(dir=d, entry_i=i, day=M.days[day_k][0], mkt=dict(t=e_t, entry_d=e), swept=[], ind_n=0, vec=0, i=i, ext_i=i, ref_i=i, sweep_i=i)
    return lit.simulate_x(M, B1, z, e, ("pts", tp), e - risk, {**LIVE, "tf": "1m"})


def twins(a):
    """a trade moved to each of the next 20 sessions with minutes, same clock time, both sides, same stop and target distance"""
    t, later = a; ny = lambda x: dt.datetime.fromtimestamp(x, H.ET); w = ny(t["entry_t"]); risk = (t["entry_px"] - t["stop_px"]) * t["dir"]; tp = (t["target_px"] - t["entry_px"]) * t["dir"]; o = []
    for k in later:
        day = dt.date.fromisoformat(M.days[k][0]) - dt.timedelta(days=1 if w.hour >= 18 else 0); e = int(dt.datetime(day.year, day.month, day.day, w.hour, w.minute, tzinfo=H.ET).timestamp())
        for d in (1, -1):
            x = again(e, k, d, risk, tp)
            if x: o.append(usd(x))
    return np.array(o) if o else np.zeros(1)


def judge(p_money, p_random, by_year, net):
    up = sum(by_year[y] > 0 for y in YEARS); marks = dict(money=p_money < P_MONEY, three_of_four_years=up >= 3, beats_random=p_random < P_RANDOM)
    return ("PASS" if all(marks.values()) else "FAIL" if net <= 0 or up < 2 else "NOT PROVEN"), marks


def table(T, days, f=usd):
    tr = [dict(day=t["day"], t_out=t["exit_t"]) for t in T]; v = [f(t) for t in T]; return {n: exam.numbers(tr, v, a, z) for n, a, z in [("all", days[0], days[-1])] + [(y, y, y + "~") for y in sorted({d[:4] for d in days})]}


def read(days, pool=4):
    """days: the sessions that have their minutes. -> everything the page shows"""
    global TW
    exam.DAYS = (days, {d: i for i, d in enumerate(days)}); T = run(days); assert all(t["tf"] == 1 for t in T); v = [usd(t) for t in T]; ks = [k for k, (d, _, _) in enumerate(M.days) if d in exam.DAYS[1]]; at = {M.days[k][0]: i for i, k in enumerate(ks)}
    with get_context("fork").Pool(pool) as p: TW = p.map(twins, [(t, ks[at[t["day"]] + 1:at[t["day"]] + 21]) for t in T], chunksize=8)
    tr = [dict(day=t["day"]) for t in T]; A = table(T, days); p1 = exam.boot_p(exam.vec(tr, v)); p2, rm = exam.random_p(TW, sum(v)); y = {q: A.get(q, {}).get("net", 0.0) for q in YEARS}; verdict, marks = judge(p1, p2, y, A["all"]["net"])
    T5 = run(days, "5m"); s = sorted(v, reverse=True); late = run(days, entry_delay=1); d5 = exam.vec(tr, v) - exam.vec([dict(day=t["day"]) for t in T5], [usd(t) for t in T5])
    return dict(days=len(days), first=days[0], last=days[-1], verdict=verdict, marks=marks, p_money=p1, p_random=p2, random_mean=round(rm), table=A, by_year=y, without_10_best=round(sum(s[10:])), worst_fills=round(sum(usd(t, 8, 4) for t in T)), one_minute_late=round(sum(map(usd, late))),
                five_minute=table(T5, days)["all"], p_better_than_5m=exam.boot_p(d5), exits={k: sum(t["exit"] == k for t in T) for k in sorted({t["exit"] for t in T})})


def page(J, own):
    a = J["table"]["all"]; f5 = J["five_minute"]; m = lambda x: "under 0.0001" if x < 1e-4 else f"{x:.4f}"; L = []
    if J["kind"] != "ninjatrader": L += [f"> **MADE-UP MINUTES ({J['kind']}). This page only proves the machine works. No number here says anything about LIT.**", ""]
    L += [f"# Exam B: LIT with its 1-minute entry, {J['first']} to {J['last']} ({J['days']:,} sessions with minutes)", "", f"**LIT: {J['verdict']}**", "", "1 MNQ, real fills (4 ticks in, 2 on stops and market exits, $1.90), real prices of those years.", "", "| | trades | a week | win | profit factor | $ a month | $ in all | worst drop |", "|---|---|---|---|---|---|---|---|"]
    row = lambda n, x: f"| {n} | {x.get('n', 0)} | {x.get('week', 0)} | {x.get('win', 0)}% | {x.get('pf')} | {x.get('month', 0):+,.0f} | {x.get('net', 0):+,.0f} | ${x.get('drop', 0):,} |"
    L += [row("**all**", a)] + [row(y, x) for y, x in J["table"].items() if y != "all"] + [row("same days on 5-minute bars", f5), row("2026, the year it was tuned on", own), "",
          f"- Luck, money: {m(J['p_money'])} (must be under 0.05). Luck, the same trades 1-20 days later on a random side: {m(J['p_random'])} (under 0.05; those make ${J['random_mean']:+,}). Years up of 2022-25: {sum(J['by_year'][y] > 0 for y in YEARS)} of 4 (at least 3).",
          f"- Beside, not judged: better than 5-minute bars by luck {m(J['p_better_than_5m'])}; VIX target on the joined file's too-high prices ${J.get('as_coded', 0):+,}; one minute late ${J['one_minute_late']:+,}; worst fills ${J['worst_fills']:+,}; without the 10 best ${J['without_10_best']:+,}; exits {J['exits']}.", "", "PASS = all three. FAIL = lost money in all, or up in fewer than two of the four years. The rest is NOT PROVEN."]
    return "\n".join(L) + "\n"


def kind_of(dirs):
    """made-up folders carry a MADE_UP.txt (fake.py writes it); every other folder is real and gets one reading"""
    m = [open(p).read().strip() for d in dirs if os.path.exists(p := os.path.join(d, "MADE_UP.txt"))]; return m[0] if m else "ninjatrader"


def main(dirs):
    global B1
    t0 = time.time(); base = os.environ.get("OLDYEARS_DATA", os.path.expanduser("~/oldyears_data")); kind = kind_of(dirs); real = kind == "ninjatrader"; out = exam.private(os.path.join(base, "b")) if real else os.path.join(base, "b"); os.makedirs(os.path.join(base, "b"), exist_ok=True); keep = os.path.join(out, "RESULT_B.json")
    if real:
        want = json.load(open(os.path.join(HERE, "seal_b.json")))["sha256"]; bad = [f for f, h in seal().items() if want.get(f) != h]
        if bad: raise SystemExit(f"STOP: changed after the plan was sealed: {bad}. Run it from the commit that holds the seal.")
        if os.path.exists(keep): print("Already read on", json.load(open(keep))["read_at"], "- one reading only, showing it again.\n"); print(open(keep[:-5] + ".md").read()); return
    r = H.build(dirs, "auto", out=os.path.join(base, "b", "NQNT_1m.csv"), check=os.path.join(base, "b", "nt_check.json"))
    if r.get("status") == "NO DATA": raise SystemExit("STOP: " + r["say"])
    g = r["gate"]; print("GATE  ", g["status"], "-", g["say"])
    if g["status"] != "READY" or g.get("warn"): raise SystemExit(f"STOP: the minutes are not good enough ({g.get('warn') or g['say']}). No reading, nothing is used up.")
    market(); B1 = minutes(os.path.join(base, "b", "NQNT_1m.csv"), None if g["primary"] == "exact" else H.LIVE_TOL); days = [M.days[k][0] for k in sorted(B1.full) if FIRST <= M.days[k][0] <= LAST]
    J = dict(kind=kind, read_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), seal=seal(), gate=g, **read(days)); market(False); J["as_coded"] = round(sum(map(usd, run(days)))); J["seconds"] = round(time.time() - t0); md = page(J, json.load(open(os.path.join(HERE, "own_b.json")))["table"]["all"]); json.dump(J, open(keep, "w"), indent=1, default=float); open(keep[:-5] + ".md", "w").write(md); print(md); print("seconds", J["seconds"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("src", nargs="*"); p.add_argument("--seal", action="store_true"); p.add_argument("--own", action="store_true"); a = p.parse_args()
    if a.seal: json.dump(dict(sealed_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), sha256=seal()), open(os.path.join(HERE, "seal_b.json"), "w"), indent=1); print("sealed", len(SEALED) + 1, "parts")
    elif a.own:
        out = {}
        for true in (False, True):
            market(true); B1 = lit.bars_1m(M); days = [M.days[k][0] for k in sorted(B1.full) if "2026-01-01" <= M.days[k][0] <= "2026-12-23"]; J = read(days); T = run(days); same = [(x := again(t["entry_t"], int(M.day_of[t["entry_i"]]), t["dir"], (t["entry_px"] - t["stop_px"]) * t["dir"], (t["target_px"] - t["entry_px"]) * t["dir"])) and x["exit_t"] == t["exit_t"] and abs(x["pnl"] - t["pnl"]) < .011 for t in T]
            J["own_exit_code_gives_the_same"] = f"{sum(map(bool, same))} of {len(T)}"; J["trades"] = [[t["day"], t["entry_t"], t["dir"], round(usd(t), 2)] for t in T]; out["true_price" if true else "as_coded"] = J
        print(json.dumps(out, default=float))
    else: main(a.src or [os.path.join(REPO, "data", "nt_hist")])
