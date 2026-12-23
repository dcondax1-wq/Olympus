"""d-pm: sizing.json + scorecard.json + fills.json -> the markdown tables used in RESULT.md (printed). Research only.
    python -X utf8 research/discretion/d-pm/table.py > research/discretion/d-pm/TABLES.md
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SZ = json.load(open(os.path.join(HERE, "sizing.json")))["cells"]
SC = json.load(open(os.path.join(HERE, "scorecard.json")))
FI = json.load(open(os.path.join(HERE, "fills.json")))
POOLS = ["2021-25", "2026H1", "Jul1-Oct16", "2026"]
SINGLE = ["ATLAS", "IBX", "A-", "RG", "PBIB", "PBOD"]


def m(x):
    return "-" if x is None else f"${x:,.0f}"


def cellv(lab, kind, pool, acc):
    return SZ.get(f"{lab}|{kind}|{pool}", {}).get(acc)


def judge(lab, kind, base_kind, acc):
    """PREREG rule: higher 6-month $/month AND blow-ups not higher in >= 3 of 4 pools incl 2021-25"""
    wins, w2125 = 0, False
    for p in POOLS:
        a, b = cellv(lab, kind, p, acc), cellv(lab, base_kind, p, acc)
        if not a or not b:
            continue
        ok = a["biz_usd_month"] > b["biz_usd_month"] and a["biz_blowups_6m"] <= b["biz_blowups_6m"]
        wins += ok
        w2125 |= ok and p == "2021-25"
    return wins, (wins >= 3 and w2125)


def main():
    L = []
    # ---------------- fills
    L += ["## Fill model re-run ($250 risk a trade, net $ / PF)", "", "| run | " + " | ".join(["2021-25", "2026 H1", "Jul1-Oct16", "FRESH", "2026"]) + " |",
          "|---|---|---|---|---|---|"]
    for k, v in FI["IBX"]["runs"].items():
        L.append(f"| IBX {k} | " + " | ".join(f"{m(x['net'])} / {x['pf']}" for x in v["periods"].values()) + " |")
    for k in [k for k in FI["ATLAS"] if k != "stats"]:
        L.append(f"| ATLAS {k} | " + " | ".join(f"{m(x['net'])} / {x['pf']}" for x in FI["ATLAS"][k].values()) + " |")
    L += ["", f"ATLAS units checked: {FI['ATLAS']['stats']}", ""]
    # ---------------- scorecard
    L += ["## Scorecard (flat $250 a trade, 2021-10-18 .. 2026-12-17)", "",
          "| strategy | $/mo 2021-25 | $/mo 26H1 | $/mo Jul-Oct | $/mo FRESH | Sharpe all (21-25 / 2026) | Sortino | MAR | max DD $ | days under water | worst month | losing months | top-5 trades share | trades/wk |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in SINGLE + ["LIT"]:
        s = SC["streams"][n]
        a = s["ALL"]
        L.append(f"| {n} | {m(s['2021-25']['usd_month'])} | {m(s['2026H1']['usd_month'])} | {m(s['Jul1-Oct16']['usd_month'])} | "
                 f"{m(s['FRESH']['usd_month'])} | {a['sharpe']} ({s['2021-25']['sharpe']} / {s['2026']['sharpe']}) | {a['sortino']} | {a['mar']} | "
                 f"{m(a['max_dd'])} | {a['dd_days']} | {m(a['worst_month'])} ({a['worst_month_at']}) | {a['losing_months']}/{a['months']} | "
                 f"{a['top5_share']:.0%} | {a['per_week']} |")
    L += ["", "Power: trades needed for t = 2 at each stream's 2021-25 average (vs trades it had): " + "; ".join(
        f"{n} {SC['streams'][n]['2021-25'].get('trades_for_t2')} (had {SC['streams'][n]['2021-25']['trades']}, t {SC['streams'][n]['2021-25'].get('t_stat')})"
        for n in SINGLE + ["LIT"]), ""]
    # correlations
    C = SC["corr_all"]
    cols = SINGLE + ["LIT", "NQ"]
    L += ["## Daily P&L correlation (all days, zeros in)", "", "| | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for r in cols:
        L.append(f"| {r} | " + " | ".join(f"{C[c][r]:.2f}" for c in cols) + " |")
    # marginal
    M = SC["marginal"]
    L += ["", "## Book at flat $250 each (one account's sum): what each member adds", "", "| book | $/mo | Sharpe | max DD $ | days under water |", "|---|---|---|---|---|"]
    for k, v in M.items():
        if isinstance(v, dict) and "sharpe" in v:
            L.append(f"| {k} | {m(v['usd_month'])} | {v['sharpe']} | {m(v['max_dd'])} | {v['dd_days']} |")
    L += ["", "Risk share vs profit share at flat $250: " + "; ".join(f"{n} {M['risk_share'][n]:.0%} risk / {M['profit_share'][n]:.0%} profit" for n in SINGLE), ""]
    # regimes
    L += ["## Regime map (net $ at $250; labels from the prior day's close; n in brackets)", "",
          "| strategy | VIX <15 | VIX 15-20 | VIX >20 | NQ above 50d | NQ below 50d | vol low | vol mid | vol high |", "|---|---|---|---|---|---|---|---|---|"]
    for n in SINGLE + ["LIT"]:
        R = SC["regimes"][n]
        def c(key, lab):
            x = R[key].get(lab)
            return "-" if not x else f"{m(x['net'])} ({x['n']}){'*' if x['n'] < 20 else ''}"
        L.append(f"| {n} | {c('vix', '<15')} | {c('vix', '15-20')} | {c('vix', '>20')} | {c('trend', 'up')} | {c('trend', 'down')} | "
                 f"{c('vol', 'low')} | {c('vol', 'mid')} | {c('vol', 'high')} |")
    L += ["", "Same split, 2021-25 / 2026 (net $): " + "; ".join(
        f"{n}: " + ", ".join(f"{k} " + "/".join(f"{lab} {m(SC['regimes'][n]['split']['2021-25'][k].get(lab))}|{m(SC['regimes'][n]['split']['2026'][k].get(lab))}"
                                                 for lab in (('<15', '15-20', '>20') if k == 'vix' else ('up', 'down') if k == 'trend' else ('low', 'mid', 'high')))
                             for k in ("vix", "trend", "vol")) for n in ["ATLAS", "IBX"]), ""]
    # audit numbers
    A = SC["audit"]
    L += ["## Audit numbers from the trade lists ($250 a trade)", "",
          "| strategy | net, integer micros | net, fractional (R x $250) | costs $ | net if costs x1.5 | median stop pts | avg micros | trades where 1 micro > $250 | avg real risk $ | max DD closed / with open loss |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for n in SINGLE + ["LIT"]:
        a = A[n]
        L.append(f"| {n} | {m(a['net_integer_micros'])} | {m(a['net_fractional_r_x_250'])} | {m(a['costs_usd'])} | {m(a['net_if_costs_x1_5'])} | "
                 f"{a['median_stop_pts']} | {a['avg_micros']} | {a['trades_1micro_over_250']} | {m(a['avg_risk_usd'])} | "
                 f"{m(a.get('max_dd_closed'))} / {m(a.get('max_dd_with_open_loss'))} |")
    # sizing
    for acc, title in (("B25", "Builder 25K seat"), ("B50", "Builder 50K seat"), ("R25", "Rapid 25K seat")):
        L += ["", f"## Sizing on a {title}: 6 months, new eval after every blow-up (owner $/month net of fees / blow-ups per 6 months / P(any payout))", "",
              "| stream | sizing | avg risk $ | " + " | ".join(POOLS) + " | beats FLAT (pools) |", "|---|---|---|---|---|---|---|---|"]
        for lab in SINGLE + ["ALL6", "PAIR", "ATLAS-R", "ATLAS-6T", "IBX-R", "IBX-6T"]:
            kinds = ["BOOK-FLAT", "BOOK-RB"] if lab in ("ALL6", "PAIR") else (["FLAT", "KELLY"] if "-" in lab and lab not in ("A-",) else ["FLAT", "VOL", "KELLY"])
            for kind in kinds:
                v0 = cellv(lab, kind, "2026", acc)
                if not v0:
                    continue
                base = "BOOK-FLAT" if lab in ("ALL6", "PAIR") else "FLAT"
                j = "" if kind == base else ("{} of 4{}".format(*judge(lab, kind, base, acc)[:1], " YES" if judge(lab, kind, base, acc)[1] else ""))
                L.append(f"| {lab} | {kind} | {m(v0['avg_risk'])} | " + " | ".join(
                    (lambda x: f"{m(x['biz_usd_month'])} / {x['biz_blowups_6m']} / {x['biz_p_paid']:.0%}")(cellv(lab, kind, p, acc)) for p in POOLS) + f" | {j} |")
    L += ["", "## First payout odds (chain: eval -> funded; F25 = funded 25K from $0) and blown before the first payout", "",
          "| stream | sizing | " + " | ".join(f"B50 {p}" for p in POOLS) + " | " + " | ".join(f"F25 {p}" for p in POOLS) + " |", "|---" * 10 + "|"]
    for lab in SINGLE + ["ALL6", "PAIR", "ATLAS-6T", "IBX-6T"]:
        kinds = ["BOOK-FLAT", "BOOK-RB"] if lab in ("ALL6", "PAIR") else (["FLAT", "KELLY"] if lab.endswith("6T") else ["FLAT", "VOL", "KELLY"])
        for kind in kinds:
            L.append(f"| {lab} | {kind} | " + " | ".join(
                (lambda x: f"{x['first_payout']:.0%} / {x['blown_before_payout']:.0%}")(cellv(lab, kind, p, a)) for a in ("B50", "F25") for p in POOLS) + " |")
    print("\n".join(L))


if __name__ == "__main__":
    main()
