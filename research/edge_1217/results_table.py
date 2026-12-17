"""Night 1217: one protocol table for every rule tested tonight, read from the result JSONs (no hand-copied numbers).

    python -X utf8 research/edge_1217/results_table.py      # -> TABLE.md
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SP = ("2021-25", "2026H1", "2026H2")
LBL = {"2021-25": "2021-25", "2026H1": "2026 Jan-Jun (pick)", "2026H2": "2026 Jul-Oct (check)"}


def J(name):
    p = os.path.join(HERE, name)
    return json.load(open(p)) if os.path.exists(p) else None


def cell(d):
    if not d or not d.get("n"):
        return "0 trades"
    pf = d.get("pf")
    return (f"{d['n']} / {d.get('per_wk')} / {pf if pf is not None else '-'} / {d['net']:+,} / {d.get('mo', 0):+,} / "
            f"{d.get('dd', 0):,}")


def ev(e):
    if not e:
        return "-"
    return f"{e.get('pass10', 0)}% / {e.get('fail10', 0)}% ({e.get('med_days') or '-'} d)"


def main():
    rows = []
    t = J("results_tpo.json")
    if t:
        for r, row in t["rules"].items():
            rows.append((f"TPO {r}" + (" (control)" if row.get("control") else ""), row["spans"], row.get("spans400"),
                         row.get("eval50"), row.get("placebo_p"), row.get("holm_p"), row.get("survivor")))
    d = J("results_dalton.json")
    if d:
        for r, row in d["rules"].items():
            rows.append((f"Dalton {r}", row["spans"], row.get("spans400"), row.get("eval50"), row.get("placebo_p"),
                         row.get("holm_p"), row.get("survivor")))
    lo = J("results_leftovers.json")
    if lo:
        for r in ("DIXL", "DIXS"):
            row = lo["DIX"][r]
            s400 = {s: {"n": v["n"], "net": v["net400"]} for s, v in row["spans"].items()}
            rows.append((f"DIX {r}", row["spans"], s400, row.get("eval50"), row.get("placebo_p_random_days"), row.get("holm_p"),
                         row.get("survivor")))
        for r, row in lo["IND"].items():
            rows.append((f"Indicator {r}", row["spans"], row.get("spans400"), row.get("eval50"), row.get("placebo_p"),
                         row.get("holm_p"), row.get("survivor")))
    c8 = J("c08.json")
    if c8:
        for k, v in c8["trade_test_1m"].items():
            s400 = {s: {"n": x.get("n"), "net": x.get("net400")} for s, x in v["spans"].items()}
            rows.append((f"C08 pre-release {k} (1m: 2026 only)", v["spans"], s400, None, v.get("placebo_p_2026"), v.get("holm_p"),
                         False))
    h2 = J("results_helper_v2.json")
    if h2:
        for fam in ("C11", "C20", "C23"):
            for v, row in h2[fam].items():
                S = {("2021-25" if k == "pre2026" else k): x for k, x in row["spans"].items()}
                s400 = {k: {"n": x.get("n"), "net": x.get("net400")} for k, x in S.items()}
                E = {("2021-25" if k == "pre2026" else k): x for k, x in row["eval50"].items()}
                rows.append((f"Helper {fam} {v}" + (" (ES: 2025 Apr-Dec as 2021-25)" if v.endswith("ES") else ""), S, s400, E,
                             row.get("placebo_p"), row.get("holm_p"), row.get("passes_bar")))
    L = ["Per micro: trades / trades a week / PF / net $ / $ a month / max DD $. Costs in ($2.90 a micro round trip; C08 $3.90).",
         "Eval = MFFU Builder 50K, risk 0.4 x room a trade, a start on every session: pass % / fail % within 10 sessions (median sessions to pass).",
         "",
         "| Rule | " + " | ".join(LBL[s] for s in SP) + " | net $ at $400 risk (21-25 / H1 / H2) | 50K eval 10-day pass / fail (21-25 / H1 / H2) | placebo p (Holm) | verdict |",
         "|---|" + "---|" * (len(SP) + 4)]
    for name, S, S4, E, p, h, ok in rows:
        n4 = " / ".join(f"{(S4 or {}).get(s, {}).get('net', 0) or 0:+,}" for s in SP) if S4 else "-"
        ee = " · ".join(ev((E or {}).get(s)) for s in SP) if E else "-"
        pp = "-" if p is None else (f"{p}" + (f" ({h})" if h is not None else ""))
        L.append(f"| {name} | " + " | ".join(cell(S.get(s)) for s in SP) + f" | {n4} | {ee} | {pp} | "
                 + ("PASS" if ok else ("control" if "control" in name else "REJECTED")) + " |")
    c6 = J("c06.json")
    if c6:
        s = c6["spans"]["ES-span"]
        L += ["", f"C06 noise-area basket, 2025-04-14 .. 2026-12-15 at $500 risk: NQ {s['NQ_alone_500']['net']:+,} (DD "
              f"{s['NQ_alone_500']['max_dd']:,}), ES {s['ES_alone_500']['net']:+,} (DD {s['ES_alone_500']['max_dd']:,}), basket $250 each "
              f"{s['basket_250_each']['net']:+,} (DD {s['basket_250_each']['max_dd']:,}); daily corr {s['corr_daily_pnl_all_days']}: KILLED."]
    open(os.path.join(HERE, "TABLE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
