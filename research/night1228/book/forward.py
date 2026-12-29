"""Paper log of the two books on NEW days only (1 MNQ a signal, fills 4 ticks worse in / 2 on stops). Frozen 2026-12-28 before the first counted day. Paper only: no orders.

    python -X utf8 research/night1228/book/forward.py      # reads data/NQ_5m.csv, writes forward.json + FORWARD.md  (exit 2 = a rule's code was edited)
"""
import hashlib, inspect, sys
from engine import *
import engine as E

START = "2026-12-29"
BOOKS = {"B3": (["O5", "IBX", "OD"], -3950.), "N3": (["O5", "IBX", "NOISE"], -4400.)}      # stop line = 1.15 x the worst drop of Oct 2021 - Dec 2026
FROZEN = "c44cd804da8a5e2c5a23d812b63138025a5823e14befc14227dea80e5b8b9c2d"


def code():
    import div_search as S
    f = (E.Mkt, E.brk, E.r_o5, E.r_ibx, E.r_od, E.fill, E.cost, E.run_rule, E.run_noise, E.noise_trade, E.book, S.walk, S.na_levels, S.na_trail, S.run_na, S.Days.__init__, S.col_of)
    return hashlib.sha256(("".join(inspect.getsource(x) for x in f) + str((T, FEE, PV, MID, FLAT, sorted(BOOKS.items())))).encode()).hexdigest()


def main():
    h = code()
    if h != FROZEN:
        print("BROKEN: a frozen rule was edited", h); return 2
    m = Mkt(); a = dn(START); J = dict(kind="book-forward", paper_only=True, start=START, through=ds(m.day[m.full][-1]), sessions=int((m.day[m.full] >= a).sum()), books={})
    R = {r: [t for t in run_rule(m, r) if t["d"] >= a] for r in ("O5", "IBX", "OD", "NOISE")}
    hm = lambda i: f"{m.M[i] // 60:02d}:{m.M[i] % 60:02d}"
    md = ""
    for b, (mem, kill) in BOOKS.items():
        tk, _, _ = book(m, [t for r in mem for t in R[r]]); tk.sort(key=lambda t: t["x"])
        c = np.r_[0, np.cumsum([t["usd"] for t in tk])]; dd = -float((np.maximum.accumulate(c) - c).max())
        L = [dict(day=ds(t["d"]), rule=t["rule"], side="long" if t["s"] > 0 else "short", risk_usd=round(t["risk"] * 2), usd=round(float(t["usd"]), 2), **{"in": hm(t["e"]), "out": hm(t["x"])}) for t in tk]
        st = "STOPPED (deeper than five years allow)" if dd <= kill else "RUNNING"
        J["books"][b] = dict(rules=mem, n=len(L), wins=sum(t["usd"] > 0 for t in L), net=round(float(c[-1]), 2), drawdown=round(dd, 2), kill=kill, status=st, trades=L)
        md += f"\n## {b}: {' + '.join(mem)}\n**{st}: {len(L)} trades, {sum(t['usd'] > 0 for t in L)} won, {c[-1]:+,.0f}$, deepest drop {dd:,.0f}$** (stop line {kill:,.0f}$)\n\n| day | rule | in | out | side | $ |\n|---|---|---|---|---|---|\n" + "".join(f"| {t['day']} | {t['rule']} | {t['in']} | {t['out']} | {t['side']} | {t['usd']:+.2f} |\n" for t in L[-40:])
    json.dump(J, open(os.path.join(HERE, "forward.json"), "w"), indent=1)
    open(os.path.join(HERE, "FORWARD.md"), "w").write(f"""# The two books on paper, new days only (1 MNQ a signal, real-fill costs)

Counts from {START}. Data through {J['through']}. No orders are sent.
Looks fixed now: B3 at 100 and 270 trades, N3 at 200 and 510 (about 5 and 14 months). If the old edge is real, the second look clears "better than luck" about half the time; at half that edge it would take about 4.5 years.
""" + md)
    print("; ".join(f"{b}: {v['status']}, {v['n']} trades, {v['net']:+.0f}$" for b, v in J["books"].items()), "through", J["through"]); return 0


if __name__ == "__main__":
    sys.exit(main())
