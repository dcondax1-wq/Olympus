"""Owner tables from results.json (research/payoutmax-2026-12-02). python -X utf8 research/payoutmax-2026-12-02/tables.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json")))
SP = ("H1", "H2", "REF")


def beats(rows, nm, key="diff_d90", guard=True):
    """beats today on every period: mean gain > 2 SE, and P(lost before payout 4) not worse by > 2 points."""
    ok = True
    for sp in SP:
        r, b = rows[sp][nm], rows[sp]["TODAY"]
        if not (r[key] > 2 * r[key + "_se"] and r[key] > 0):
            ok = False
        if guard and r["p_lost_before_4th_90d"] > b["p_lost_before_4th_90d"] + 2.0:
            ok = False
    return ok


def main():
    out = []
    for acct, A in R["accounts"].items():
        rows = A["rows"]
        out.append(f"\n### {acct}\n")
        out.append("| policy | 90-day cash to owner H1 / H2 / 2021-25 | 30 d / 60 d (H2) | 12-mo cash H1 / H2 / 2021-25 | P(lost before 1st) H1/H2/REF | P(lost before 4th) H1/H2/REF | vs today 90 d (H1 / H2 / REF, ±SE) |")
        out.append("|---|---|---|---|---|---|---|")
        names = list(rows["H1"].keys())
        best90 = {sp: max(names, key=lambda n: rows[sp][n]["d90"]) for sp in SP}
        for nm in names:
            g = lambda k: " / ".join(f"${rows[sp][nm][k]:,}" for sp in SP)
            p = lambda k: " / ".join(f"{rows[sp][nm][k]:g}%" for sp in SP)
            d = "-" if nm == "TODAY" else " / ".join(f"{rows[sp][nm]['diff_d90']:+,} ±{rows[sp][nm]['diff_d90_se']:.0f}" for sp in SP)
            tag = ""
            if nm != "TODAY" and beats(rows, nm):
                tag = " **beats today in all 3**"
            out.append(f"| {nm}{tag} | {g('d90')} | ${rows['H2'][nm]['d30']:,} / ${rows['H2'][nm]['d60']:,} | {g('life12m')} | "
                       f"{p('p_lost_before_1st_90d')} | {p('p_lost_before_4th_90d')} | {d} |")
        out.append("")
        out.append("best 90-day policy per period: " + ", ".join(f"{sp}: {best90[sp]}" for sp in SP))
        w90 = [nm for nm in names if nm != "TODAY" and beats(rows, nm)]
        wl = [nm for nm in names if nm != "TODAY" and beats(rows, nm, "diff_life12m")]
        out.append(f"\nbeats today on 90-day cash in H1 AND H2 AND 2021-25 (gain > 2 SE, no more than +2 pts lost-before-4th): {w90 or 'none'}")
        out.append(f"beats today on 12-month cash in all three: {wl or 'none'}")
    txt = "\n".join(out)
    open(os.path.join(HERE, "tables.md"), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
