"""Paper log on NEW days only: books B and C are the main ones, A is kept for the record (1 MNQ a signal, fills 4 ticks worse in / 2 on stops).
Frozen 2026-12-28; frozen AGAIN the same night (news days put right, B and C first, PREREG Addendum 2) before the first counted day. Paper only: no orders.

    python -X utf8 research/night1228/book/forward.py      # reads data/NQ_5m.csv, writes forward.json + FORWARD.md  (exit 2 = a rule's code was edited)
"""
import hashlib, inspect, sys
from engine import *
import engine as E

START = "2026-12-29"
BOOKS = {"B": (["O5", "IBX", "NOISE"], -4400.), "C": (["O5", "IBX"], -3700.), "A": (["O5", "IBX", "OD"], -3950.)}      # stop line = 1.15 x the worst drop of Oct 2021 - Dec 2026
FROZEN = "843a67b5319f79493d535ab0e3e5ecf704e976384ffc4115cdce98989396e6fd"


def code():
    import div_search as S
    f = (E.Mkt, E.brk, E.r_o5, E.r_ibx, E.r_od, E.fill, E.cost, E.run_rule, E.run_noise, E.noise_trade, E.book, S.walk, S.na_levels, S.na_trail, S.run_na, S.Days.__init__, S.col_of)
    return hashlib.sha256(("".join(inspect.getsource(x) for x in f) + str((T, FEE, PV, MID, FLAT, sorted(BOOKS.items()), sorted(E.NEWS)))).encode()).hexdigest()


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
        md += f"\n## Book {b}{' (for the record only)' if b == 'A' else ''}: {' + '.join(mem)}\n**{st}: {len(L)} trades, {sum(t['usd'] > 0 for t in L)} won, {c[-1]:+,.0f}$, deepest drop {dd:,.0f}$** (stop line {kill:,.0f}$)\n\n| day | rule | in | out | side | $ |\n|---|---|---|---|---|---|\n" + "".join(f"| {t['day']} | {t['rule']} | {t['in']} | {t['out']} | {t['side']} | {t['usd']:+.2f} |\n" for t in L[-40:])
    json.dump(J, open(os.path.join(HERE, "forward.json"), "w"), indent=1)
    open(os.path.join(HERE, "FORWARD.md"), "w").write(f"""# Books B and C on paper, new days only (1 MNQ a signal, real-fill costs)

Counts from {START}. Data through {J['through']}. No orders are sent.
O5 = big gap, IBX = first-hour break, NOISE = noise area, OD = open drive. Exact rules: REPORT.md. News days: news_days.csv (part of the frozen fingerprint).
Looks fixed now: B at 200 and 540 trades (about 5 and 15 months), C at 80 and 230 (about 6 and 18). If the old edge is real, the second look clears "better than luck" about half the time; at half that edge it would take 5 to 6 years.
""" + md)
    print("; ".join(f"{b}: {v['status']}, {v['n']} trades, {v['net']:+.0f}$" for b, v in J["books"].items()), "through", J["through"]); return 0


if __name__ == "__main__":
    sys.exit(main())
