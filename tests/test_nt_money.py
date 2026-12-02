"""day-autotruth 2026-12-01: the board's money = NinjaTrader's money, all day (engine/nt_money + tools/pc_report.full / _fit_core).
The 12-01 case: the board said ATLAS funded profit $319.58 while MFFU / NinjaTrader showed ~$880 (yesterday's close ~$580 + today's
hand close +$333) and the 50K $50,401 while NinjaTrader's realized today was +$662.

  a. money(): balance = cash, profit from the start, today = realized, room = cash - the card's floor (closed, like the book), to_target; MFFU zero-based
     funded cash read as start + cash; stale / insane / Sim rows never laid over
  b. overlay(): board.lit / board.atlas + the accounts block get NinjaTrader's numbers + src "nt"; a stale row = the bot's book +
     src "bot"; a zero-based book card stays zero-based; the cloud paper twin is never touched; matched by last 4 digits too
  c. pc_report.full(): the 12-01 numbers on the cards, through split() + the privacy pass (no full account name); the cloud readers
     (tools/truth_check.truth_of) read the NinjaTrader numbers
  d. _fit_core: the bot's accounts keep NinjaTrader's cash unless the post is still over size after the accounts block went
     (then the cash goes before the nt block itself); the last-resort core keeps balance / profit / src
Run: python -X utf8 -m tests.test_nt_money
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import nt_money as M  # noqa: E402
from tools import pc_report as P  # noqa: E402

RES = []
NOW = 1_796_166_000          # 2026-12-01 ~ 17:00 ET
A50, AF = "MFFUEVAL50K118812", "MFFUFUND25K6018"


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {str(info)[:500]}"))


def row(cash, realized=0.0, unreal=0.0, age=20):
    return {"cash": cash, "realized": realized, "unrealized": unreal, "t": NOW - age, "age_s": age, "fresh": age <= M.FRESH_S}


def nt_folder(td, rows):
    os.makedirs(os.path.join(td, "le_feed"), exist_ok=True)
    with open(os.path.join(td, "le_feed", "accounts.csv"), "w", encoding="utf-8") as fh:
        fh.write("name,time,cash,realized,unrealized,netliq\n")
        for r in rows:
            fh.write(",".join("" if x is None else str(x) for x in r) + "\n")
    return td


def money_case():
    m = M.money(row(51062.4, 662.0), 50000, 2000, 3000, floor=48000.0, target_balance=53000.0)
    check("a. 50K: balance = NinjaTrader cash, profit, today = realized", m and m["balance"] == 51062.4 and m["profit"] == 1062.4
          and m["today_pnl"] == 662.0, m)
    check("a. 50K: room = cash - floor, to_target", m["room"] == 3062.4 and m["to_target"] == 1937.6, m)
    m = M.money(row(880.0, 333.0), 25000, 1000, 1500, floor=24100.0)
    check("a. MFFU funded zero-based cash $880 = $25,880, profit $880 (red team: never -$24,120)", m and m["balance"] == 25880.0
          and m["profit"] == 880.0 and m["today_pnl"] == 333.0 and m["room"] == 1780.0, m)
    m = M.money(row(25880.0, 333.0, unreal=-200.0), 25000, 1000, 1500, floor=100.0)
    check("a. a zero-based floor ($100 = $25,100) next to a start-based balance; room = cash - floor, the open $ NOT in it "
          "(red team: the book's room is closed; risk_alarm / the phone add the open $ themselves)", m and m["room"] == 780.0, m)
    check("a. stale row = None", M.money(row(51062.4, age=900), 50000, 2000, 3000) is None)
    check("a. a Sim at $100,000 / another plan's cash = None", M.money(row(100000.0), 50000, 2000, 3000) is None
          and M.money(row(51000.0), 25000, 1000, 1500) is None)
    check("a. no cash / zero cash = None", M.money(row(None), 50000, 2000, 3000) is None and M.money(row(0), 50000, 2000, 3000) is None)
    check("a. room never below 0", M.money(row(47900.0), 50000, 2000, 3000, floor=48000.0)["room"] == 0.0)


def board(bal_lit=50401.0, bal_atlas=25319.58):
    full = {"lit": {"id": "lit", "broker": A50, "source": "PC bot"}, "atlas": {"id": "atlas", "broker": AF, "source": "PC bot (account B)"}}
    out = {"board": {"lit": {"id": "lit", "balance": bal_lit, "floor": 48000.0, "room": 2401.0, "mll": 2000.0, "profit": 401.0,
                             "today_pnl": 0.0, "to_target": 2599.0, "target_balance": 53000.0, "room_frac": 1.0},
                     "atlas": {"id": "atlas", "balance": bal_atlas, "floor": 24100.0, "room": 1219.58, "mll": 1000.0, "profit": 319.58,
                               "today_pnl": -82.0, "status": "funded"}}}
    return full, out


def overlay_case():
    full, out = board()
    L = {"board": full, "accounts": [{"id": "mffu50k_eval", "broker_account": A50, "source": "pc"}]}
    out["accounts"] = [{"id": "mffu50k_eval", "source": "pc", "pnl": {"today": 0.0, "week": 10.0},
                        "eval": {"start_balance": 50000.0, "balance": 50401.0, "profit": 401.0, "floor": 48000.0, "room": 2401.0,
                                 "today": 0.0, "to_target": 2599.0, "target_balance": 53000.0}}]
    rws = {A50: row(51062.4, 662.0), "MFFU-FUND-25K-6018": row(880.0, 333.0), "Sim101": row(100000.0)}
    done = M.overlay(out, L, now=NOW, rws=rws)
    lit, at, ev = out["board"]["lit"], out["board"]["atlas"], out["accounts"][0]["eval"]
    check("b. lit card: NinjaTrader's balance / today / room, src nt", lit["balance"] == 51062.4 and lit["today_pnl"] == 662.0
          and lit["room"] == 3062.4 and lit["src"] == "nt" and lit["room_frac"] == 1.0 and lit["profit"] == 1062.4, lit)
    check("b. ATLAS funded: profit $880, today +$333 (matched by last 4 digits)", at["profit"] == 880.0 and at["balance"] == 25880.0
          and at["today_pnl"] == 333.0 and at["src"] == "nt", at)
    check("b. accounts block: eval + pnl.today from NinjaTrader, src nt", ev["balance"] == 51062.4 and ev["today"] == 662.0
          and out["accounts"][0]["pnl"] == {"today": 662.0, "week": 10.0} and out["accounts"][0]["src"] == "nt" and "src" not in ev, out["accounts"])
    check("b. what was laid", done == {"lit": "nt", "atlas": "nt", "mffu50k_eval": "nt"}, done)
    full, out = board()
    M.overlay(out, {"board": full}, now=NOW, rws={A50: row(51062.4, 662.0, age=900)})
    check("b. stale NinjaTrader row: the bot's book stays, src bot", out["board"]["lit"]["balance"] == 50401.0
          and out["board"]["lit"]["src"] == "bot" and out["board"]["atlas"]["src"] == "bot", out["board"])
    full, out = board(bal_atlas=319.58)
    M.overlay(out, {"board": full}, now=NOW, rws={AF: row(880.0, 333.0)})
    check("b. a zero-based book card stays zero-based ($880)", out["board"]["atlas"]["balance"] == 880.0
          and out["board"]["atlas"]["profit"] == 880.0, out["board"]["atlas"])
    full, out = board()
    full["lit"]["source"] = "cloud paper"
    M.overlay(out, {"board": full}, now=NOW, rws={A50: row(51062.4, 662.0)})
    check("b. the cloud's paper twin card is never touched", out["board"]["lit"]["balance"] == 50401.0 and "src" not in out["board"]["lit"])
    full, out = board()
    check("b. no NinjaTrader rows: nothing changes", M.overlay(out, {"board": full}, now=NOW, rws={}) == {} and "src" not in out["board"]["lit"])
    check("b. bad input never raises", M.overlay(None, None, now="x", rws={A50: 1}) == {})
    two = {"MFFUA8812": row(51000.0), "MFFUB8812": row(51100.0)}
    check("b. two rows with the same last 4: no guess", M.find(two, "MFFUX8812") is None and M.find(two, "MFFUA8812") is two["MFFUA8812"])


def pc_report_case():
    full, _ = board()
    live = {"board": {"t": NOW, "lit": {**full["lit"], "name": "Zlarior", "balance": 50401.0, "floor": 48000.0, "room": 2401.0, "mll": 2000.0,
                                        "profit": 401.0, "today_pnl": 0.0, "to_target": 2599.0, "target_balance": 53000.0, "status": "open"},
                      "atlas": {**full["atlas"], "name": "ATLAS", "balance": 25319.58, "floor": 24100.0, "room": 1219.58, "mll": 1000.0,
                                "profit": 319.58, "today_pnl": -82.0, "status": "funded"}},
            "accounts": [{"id": "mffu50k_eval", "broker_account": A50, "source": "pc", "kind": "eval",
                          "eval": {"start_balance": 50000.0, "balance": 50401.0, "profit": 401.0, "floor": 48000.0, "room": 2401.0, "today": 0.0}},
                         {"id": "atlas", "broker_account": AF, "source": "pc", "kind": "funded",
                          "eval": {"start_balance": 25000.0, "balance": 25319.58, "profit": 319.58, "floor": 24100.0, "room": 1219.58,
                                   "today": -82.0, "status": "funded"}}]}
    snap = {"t": NOW, "hb": None, "hb_t": None, "hb_age": None, "server": True, "nt": True, "market_open": False, "entry_hours": False,
            "mode": None, "live": live}
    with tempfile.TemporaryDirectory() as td:
        f = nt_folder(td, [(A50, NOW - 30, 51062.4, 662.0, 0, ""), (AF, NOW - 30, 880.0, 333.0, 0, "")])
        out = P.full({**snap, "nt_folder": f})
        b = out.get("board") or {}
        check("c. full(): the 50K card = NinjaTrader ($51,062.40, today +$662)", b.get("lit", {}).get("balance") == 51062.4
              and b["lit"].get("today_pnl") == 662.0 and b["lit"].get("src") == "nt", b.get("lit"))
        check("c. full(): ATLAS funded profit $880, today +$333", b.get("atlas", {}).get("profit") == 880.0
              and b["atlas"].get("today_pnl") == 333.0, b.get("atlas"))
        core, exts = P.split(out)
        txt = json.dumps([core, exts])
        check("c. the core post carries the NinjaTrader numbers + src", core["board"]["lit"]["balance"] == 51062.4
              and core["board"]["atlas"]["src"] == "nt", core.get("board"))
        check("c. never a full NinjaTrader name in the posts", A50 not in txt and AF not in txt)
        check("c. the core keeps NinjaTrader's cash for the bot's accounts", all(r[4] is not None for r in core["nt"]["a"] if r[1]), core["nt"])
        from tools import truth_check as TC
        T = TC.truth_of(core, NOW + 60)
        check("c. tools/truth_check reads the NinjaTrader numbers", T.get("z50k", {}).get("balance") == 51062.4
              and T.get("z50k", {}).get("today") == 662.0 and T.get("atlas", {}).get("balance") == 25880.0, T)
        f2 = nt_folder(td, [(A50, NOW - 3000, 51062.4, 662.0, 0, "")])
        o2 = P.full({**snap, "nt_folder": f2})
        check("c. NinjaTrader stale: the book, src bot", o2["board"]["lit"]["balance"] == 50401.0 and o2["board"]["lit"]["src"] == "bot", o2["board"]["lit"])
        o3 = P.full(snap)
        check("c. a hand-made snap (no nt_folder): untouched, no src", o3["board"]["lit"]["balance"] == 50401.0 and "src" not in o3["board"]["lit"])
        fp0 = P.fingerprint(out)
        o4 = P.full({**snap, "nt_folder": nt_folder(td, [(A50, NOW - 30, 51062.0, 662.3, 0, ""), (AF, NOW - 30, 880.4, 333.0, 0, "")])})
        check("c. cents moving alone: same fingerprint (no extra post)", P.fingerprint(o4) == fp0)
        o5 = P.full({**snap, "nt_folder": nt_folder(td, [(A50, NOW - 30, 51262.4, 862.0, 0, ""), (AF, NOW - 30, 880.0, 333.0, 0, "")])})
        check("c. a new realized $ (a fill / hand close): a new fingerprint (an event post)", P.fingerprint(o5) != fp0)


def fit_case():
    nt = {"t": NOW, "a": [["8812", "mffu50k_eval", "F", 0, 51062, 662, 0], ["6018", "atlas", "F", 0, 880, 333, 0],
                          ["7441", None, "F", 0, 24995, 0, 30]]}
    big = {"v": 1, "kind": "le-live", "lite": True, "src": "pc_report", "t": NOW, "pc": {"running": True}, "reporter": {"t": NOW},
           "accounts": [{"id": "a%d" % i, "name": "x" * 300} for i in range(4)], "nt": json.loads(json.dumps(nt)),
           "board": {"t": NOW, "lit": {"id": "lit", "balance": 51062.4, "profit": 1062.4, "src": "nt", "room": 3062.4}}}
    lim = P._size({**big, "accounts": [], "trimmed": True}) + 40
    fit = P._fit_core(json.loads(json.dumps(big)), lim)
    a = {r[0]: r for r in fit["nt"]["a"]}
    check("d. a squeeze: ages + the other account's cash go, the bot's accounts keep their cash", "accounts" not in fit
          and a["8812"][4] == 51062 and a["6018"][4] == 880 and a["7441"][4] is None and all(r[6] is None for r in fit["nt"]["a"]), fit.get("nt"))
    lean = {k: v for k, v in big.items() if k != "accounts"}
    lim2 = P._size({**lean, "trimmed": True, "nt": {"t": NOW, "a": [[r[0], r[1], r[2], r[3], None, r[5], None] for r in nt["a"]]}})
    big2 = json.loads(json.dumps(big))
    big2["nt"]["a"][1][4] = 25880                    # 5-digit cash: "null" is 1 byte shorter each
    fit2 = P._fit_core(big2, lim2)
    check("d. truly over size: every cash goes before the nt block itself", isinstance(fit2.get("nt"), dict)
          and all(r[4] is None for r in fit2["nt"]["a"]) and P._size(fit2) <= lim2, (P._size(fit2), lim2, fit2.get("nt")))
    roomy = P._fit_core(json.loads(json.dumps(big)), 10_000)
    check("d. room enough: nt untouched", roomy["nt"] == nt)
    last = P._fit_core(json.loads(json.dumps({**big, "pc_verdict": {"reason": "y" * 3000}})), 900)
    check("d. the last-resort core keeps balance / profit / src", last["board"]["lit"]["src"] == "nt" and last["board"]["lit"]["profit"] == 1062.4, last.get("board"))


def main() -> int:
    money_case()
    overlay_case()
    pc_report_case()
    fit_case()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
