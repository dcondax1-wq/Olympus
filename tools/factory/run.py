"""Strategy factory runner. PAPER RESEARCH ONLY. Contract: research/factory/SPEC.md.

    python tools/factory/run.py tools/factory/specs/orb_breakout.py
    python tools/factory/run.py tools/factory/specs/*.py --batch nightly

Per spec: pick ONE pre-registered variant on 2026 Jan-Jun (net $), then report it on Jul-Nov and 2021-25: trades/week, PF, net $,
$/month, max DD, MFFU 50K / 25K rolling evals, direction-flip placebo, correlation with LIT / ATLAS / BLITZ, verdict PASS / WATCH / NO.
Writes research/factory/<name>/{CARD.md, card.json, trades.csv}; a batch also writes research/factory/_batch/<tag>.{md,json}
with Holm-adjusted placebo p across every spec in the batch.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import core as K  # noqa: E402
import books as BK  # noqa: E402

OUT_DIR = os.path.join(ROOT, "research", "factory")


def evaluate(path: str, books=None, placebo_runs: int = K.PLACEBO_RUNS, say=print) -> dict:
    t0 = time.time()
    mod, D = K.load_spec(path)
    ctxs = K.contexts(D["symbol"], D["tf"], D.get("other_symbols") or ())
    pick_dates = K.split_dates(ctxs, "PICK")
    if not pick_dates:
        raise ValueError(f"{D['name']}: no {D['symbol']} {D['tf']} bars in 2026 Jan-Jun")
    # 1) pick on Jan-Jun only (look-ahead check on every signal)
    vrows = []
    for vi, params in enumerate(D["variants"]):
        r = K.run_variant(mod, D, params, [c for c in ctxs if K.in_split(c[0], "PICK")])
        s = K.stats(r["trades"], pick_dates)
        vrows.append({"variant": vi, "params": params, "pick_net": s["net"], "pick_pf": s["pf"], "pick_trades": s["trades"],
                      "lookahead": r["counts"]["lookahead"]})
    best = max(vrows, key=lambda v: (v["lookahead"] == 0, v["pick_net"]))
    params = D["variants"][best["variant"]]
    # 2) the picked variant on every session
    r = K.run_variant(mod, D, params, ctxs)
    T = r["trades"]
    splits, evs = {}, {}
    for sp in ("PICK", "CHECK", "REF"):
        dates = K.split_dates(ctxs, sp)
        if dates:
            splits[sp] = K.stats(T, dates)
            evs[sp] = K.evals(T, dates)
    hold = set(K.split_dates(ctxs, "CHECK")) | set(K.split_dates(ctxs, "REF"))
    plc = K.placebo_p(T, r["flips"], hold, runs=placebo_runs)
    card = {"name": D["name"], "spec": os.path.relpath(path, ROOT), "design": {k: v for k, v in D.items()},
            "design_hash": K.design_hash(D), "run_at": dt.datetime.now(ZoneInfo('America/New_York')).isoformat(timespec="seconds"),
            "data": f"data/{D['symbol']}_{D['tf']}.csv ({ctxs[0][0]} -> {ctxs[-1][0]}, {len(ctxs)} sessions)",
            "costs": {"comm_rt": K.COMM, "entry_slip_ticks": D["entry_slip_ticks"], "stop_slip_ticks": K.STOP_SLIP_TICKS,
                      "target_through_ticks": K.TARGET_THR_TICKS},
            "variants": vrows, "picked": best["variant"], "params": params, "counts": r["counts"],
            "lookahead_examples": r["lookahead_examples"], "splits": splits, "evals": evs, "placebo": plc,
            "portfolio": K.portfolio(T, books, [c[0] for c in ctxs]), "seconds": None}
    card["verdict"], card["why"] = K.verdict(card, None)
    card["seconds"] = round(time.time() - t0, 1)
    card["_trades"] = T
    say(f"  {D['name']}: {card['verdict']}  PICK ${splits['PICK']['net']:,.0f} / CHECK "
        f"${splits.get('CHECK', {}).get('net', 0):,.0f} / REF ${splits.get('REF', {}).get('net', 0):,.0f}  "
        f"placebo p {plc['p']}  ({card['seconds']}s)")
    return card


def _m(x, money=True):
    if x is None:
        return "-"
    return f"${x:,.0f}" if money else f"{x}"


def card_md(c: dict) -> str:
    S, E = c["splits"], c["evals"]
    L = [f"# {c['name']}: **{c['verdict']}**", "",
         f"{c['design'].get('hypothesis', '')}", "",
         f"- Spec `{c['spec']}` (design hash {c['design_hash']}, pre-registered variants {len(c['variants'])}, picked "
         f"#{c['picked']} on 2026 Jan-Jun: `{json.dumps(c['params'])}`)",
         f"- Data {c['data']}; costs ${c['costs']['comm_rt']}/micro RT, entry slip {c['costs']['entry_slip_ticks']} tk, "
         f"stop/time exit {c['costs']['stop_slip_ticks']} tk, target needs {c['costs']['target_through_ticks']} tk through; "
         f"${c['design']['risk_usd']} risk a trade (size follows the stop).", "",
         "| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    names = {"PICK": "2026 Jan-Jun (pick)", "CHECK": "2026 Jul-Nov (check)", "REF": "2021-25 (ref)"}
    for sp in ("PICK", "CHECK", "REF"):
        if sp not in S:
            L.append(f"| {names[sp]} | no bars | | | | | | | | |")
            continue
        s, e = S[sp], E[sp]
        e5, e2 = e.get("50K") or {}, e.get("25K") or {}
        L.append(f"| {names[sp]} | {s['trades']} | {s['per_week']} | {_m(s['win_pct'], False)} | {_m(s['pf'], False)} | "
                 f"{_m(s['net'])} | {_m(s['per_month'])} | {_m(s['max_dd'])} | {e5.get('pass_pct')} / {e5.get('fail_pct')} "
                 f"({e5.get('median_sessions_to_pass')}) | {e2.get('pass_pct')} / {e2.get('fail_pct')} |")
    p = c["placebo"]
    L += ["", f"- Placebo (direction flips, {p['n']} hold-out trades): p {p['p']}"
          + (f", Holm-adjusted in batch: {c['holm_p']}" if c.get("holm_p") is not None else "")
          + f"; real hold-out net {_m(p['real'])} vs placebo median {_m(p.get('placebo_median'))}."]
    pf_ = c["portfolio"]
    if pf_.get("available"):
        L.append(f"- Portfolio (books through {pf_['books_through']}, fixed ${pf_['risk_usd_books']:.0f} risk): adds to LIT+ATLAS = "
                 f"**{'yes' if pf_['adds'] else 'no'}**")
        for sp, row in pf_["splits"].items():
            L.append(f"  - {sp}: corr LIT {row['corr_LIT']} / ATLAS {row['corr_ATLAS']} / BLITZ {row['corr_BLITZ']}; Sharpe "
                     f"{row['sharpe_base']} -> {row['sharpe_with']}; net/DD {row['net_over_dd_base']} -> {row['net_over_dd_with']}")
    else:
        L.append(f"- Portfolio: {pf_.get('note')}")
    cn = c["counts"]
    L += [f"- Signals {cn['signals']}: skipped busy {cn['busy']}, no fill {cn['no_fill']}, invalid stop/target {cn['invalid']}, "
          f"too wide for the $ risk {cn['too_wide']}, look-ahead {cn['lookahead']}.", "",
          "## Variants (all pre-registered, scored on Jan-Jun only)", "", "| # | params | trades | PF | net $ |", "|---|---|---|---|---|"]
    for v in c["variants"]:
        L.append(f"| {v['variant']}{' (picked)' if v['variant'] == c['picked'] else ''} | `{json.dumps(v['params'])}` | "
                 f"{v['pick_trades']} | {v['pick_pf']} | {_m(v['pick_net'])} |")
    L += ["", "## Why", ""] + [f"- {w}" for w in c["why"]] + ["", "PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change."]
    return "\n".join(L) + "\n"


def write_card(c: dict) -> str:
    d = os.path.join(OUT_DIR, c["name"])
    os.makedirs(d, exist_ok=True)
    T = c.pop("_trades", [])
    with open(os.path.join(d, "card.json"), "w") as f:
        json.dump(c, f, indent=1, default=str)
    with open(os.path.join(d, "CARD.md"), "w") as f:
        f.write(card_md(c))
    cols = ["date", "entry_t", "exit_t", "dir", "fill", "stop", "target", "exit", "kind", "qty", "risk_pts", "pts", "usd", "mae_usd", "tag"]
    with open(os.path.join(d, "trades.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(T)
    return d


def rejected_line(c: dict) -> str:
    S = c["splits"]
    g = lambda sp, k: S.get(sp, {}).get(k)  # noqa: E731
    return (f"- **Factory: {c['name']} ({dt.datetime.now(ZoneInfo('America/New_York')).date().isoformat()}, `research/factory/{c['name']}/CARD.md`, pre-registered "
            f"{len(c['variants'])} variants, picked on Jan-Jun):** {c['design'].get('hypothesis', '')} PF / net Jan-Jun "
            f"{g('PICK', 'pf')} / ${g('PICK', 'net') or 0:,.0f}, Jul-Nov {g('CHECK', 'pf')} / ${g('CHECK', 'net') or 0:,.0f}, "
            f"2021-25 {g('REF', 'pf')} / ${g('REF', 'net') or 0:,.0f}; {g('CHECK', 'per_week')} trades/wk; placebo p "
            f"{c.get('holm_p', c['placebo']['p'])}. {c['verdict']}: {'; '.join(c['why'])}.")


def batch_md(tag: str, cards: list) -> str:
    L = [f"# Factory batch `{tag}` ({dt.datetime.now(ZoneInfo('America/New_York')).strftime('%Y-%m-%d %H:%M')} ET)", "",
         f"{len(cards)} specs; Holm across the batch on the direction-flip placebo p (hold-out = Jul-Nov 2026 + 2021-25).", "",
         "| spec | verdict | Jan-Jun net / PF | Jul-Nov net / PF | 2021-25 net / PF | trades/wk | $/month (Jul-Nov) | 50K pass % (Jul-Nov) | p / Holm p | adds |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for c in cards:
        S = c["splits"]
        cell = lambda sp: (f"${S[sp]['net']:,.0f} / {S[sp]['pf']}" if sp in S else "-")  # noqa: E731
        e = (c["evals"].get("CHECK") or {}).get("50K") or {}
        L.append(f"| [{c['name']}]({c['name']}/CARD.md) | **{c['verdict']}** | {cell('PICK')} | {cell('CHECK')} | {cell('REF')} | "
                 f"{S.get('CHECK', {}).get('per_week')} | {_m(S.get('CHECK', {}).get('per_month'))} | {e.get('pass_pct')} | "
                 f"{c['placebo']['p']} / {c.get('holm_p')} | {c['portfolio'].get('adds')} |")
    nos = [c for c in cards if c["verdict"] == "NO"]
    if nos:
        L += ["", "## Ready lines for docs/TESTED_AND_REJECTED.md (NO verdicts)", ""] + [rejected_line(c) for c in nos]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("specs", nargs="+", help="spec files (globs ok)")
    ap.add_argument("--batch", default=None, help="batch tag: Holm across all specs + research/factory/_batch/<tag>.md")
    ap.add_argument("--placebo", type=int, default=K.PLACEBO_RUNS)
    ap.add_argument("--registry", default=None, help="append one row per card to this experiments.jsonl (research/registry/SCHEMA.md)")
    a = ap.parse_args(argv)
    paths = []
    for s in a.specs:
        paths += sorted(glob.glob(s)) or [s]
    paths = [p for p in paths if os.path.basename(p) != "__init__.py"]
    books = BK.load()
    print(f"factory: {len(paths)} spec(s); books {'loaded' if books else 'MISSING (python tools/factory/books.py)'}")
    cards, errors = [], []
    for p in paths:
        try:
            cards.append(evaluate(p, books, a.placebo))
        except Exception as e:  # one broken spec must not kill the nightly batch
            errors.append({"spec": p, "error": f"{type(e).__name__}: {e}"})
            print(f"  ERROR {p}: {e}")
    if cards:
        adj = K.holm([c["placebo"]["p"] for c in cards])
        for c, hp in zip(cards, adj):
            c["holm_p"] = hp
            c["verdict"], c["why"] = K.verdict(c, hp)
    for c in cards:
        tag_tr = c["_trades"]
        write_card(c)
        c["_trades"] = tag_tr
    if a.batch:
        bd = os.path.join(OUT_DIR, "_batch")
        os.makedirs(bd, exist_ok=True)
        with open(os.path.join(bd, f"{a.batch}.md"), "w") as f:
            f.write(batch_md(a.batch, cards))
        with open(os.path.join(bd, f"{a.batch}.json"), "w") as f:
            json.dump({"tag": a.batch, "run_at": dt.datetime.now(ZoneInfo('America/New_York')).isoformat(timespec="seconds"), "errors": errors,
                       "specs": [{k: c[k] for k in ("name", "verdict", "why", "holm_p", "placebo", "splits", "picked", "params")}
                                 for c in cards]}, f, indent=1, default=str)
        print(f"batch -> research/factory/_batch/{a.batch}.md")
    for c in cards:
        print(f"  {c['name']}: {c['verdict']} (Holm p {c['holm_p']}) -> research/factory/{c['name']}/CARD.md")
    if a.registry and cards:
        reg = registry_module()
        for c in cards:
            try:
                reg.append(reg.row_from_factory_card(c), a.registry)
                print(f"  registry: +1 row {c['name']} -> {a.registry}")
            except ValueError as e:   # duplicate id (same spec design, same day) or a bad row: report, never crash the batch
                print(f"  registry: {c['name']} NOT added ({e})")
    return 1 if errors and not cards else 0


def registry_module():
    """research/registry/check.py (the experiment registry: validate + append)."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("registry_check", os.path.join(ROOT, "research", "registry", "check.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


if __name__ == "__main__":
    sys.exit(main())
