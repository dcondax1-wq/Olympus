"""Wave-4 lane s-gate-rescore: score tonight's (night 12-23) finished lanes under CG-1. No re-runs, no tuning.

CG-1 code = night-1223-s-gatecheck research/foundry/s-gatecheck/rescore.py `cg1` (imported from that branch, not re-implemented).
Inputs  = each lane's results.json as pushed on its branch (read with `git show`), + playbook_cells/results.json (this lane).
MFFU    = night-1223-s-funded's corrected sim (sprop/mffu_sim.py + funded.run_chain, P0 plain, 4,000 block-bootstrap paths, seed 7),
          only for CG-1 passes, on their trades ($250 a trade on 25K, $500 on 50K, the sim's own sizing).

    python -X utf8 research/foundry/s-gate-rescore/rescore_w4.py [--paths 4000]   -> rescore.json, RESCORE.md
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
from tools.foundry.run import PERIODS, load_lanes, num, period  # noqa: E402

LANES = ["s-raschke", "s-overnight", "s-events", "s-leadlag", "s-regime"]
MAYBE = ["s-london", "s-combo", "s-ibext", "s-tod"]
GATECHECK, FUNDED, PLAYBOOK = "night-1223-s-gatecheck", "night-1223-s-funded", "night-1223-d-playbook"
TMP = tempfile.mkdtemp(prefix="gate_rescore_")


def git(*a, binary=False):
    r = subprocess.run(["git", "-C", ROOT, *a], capture_output=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def fetch(branch):
    git("fetch", "-q", "origin", f"{branch}:refs/remotes/origin/{branch}")
    return (git("rev-parse", "--short", f"origin/{branch}") or "").strip() or None


def extract(branch, path, dest):
    """git archive <branch> <path> into dest (whole folder)"""
    os.makedirs(dest, exist_ok=True)
    data = git("archive", f"origin/{branch}", path, binary=True)
    if not data:
        return False
    subprocess.run(["tar", "-x", "-C", dest], input=data, check=True)
    return True


def load_mod(name, path, extra_path=None):
    if extra_path:
        sys.path.insert(0, extra_path)
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------------------------------- MFFU (s-funded corrected sim)
def mffu_odds(rows, paths):
    F = load_mod("sfunded", os.path.join(TMP, "research/foundry/s-funded/funded.py"),
                 os.path.join(TMP, "research/foundry/s-funded/sprop"))
    F.SP.ROOT = ROOT
    cal = F.SP.calendar()
    out = {}
    for pool, start in (("all", None), ("2026", "2026-01-01")):
        for acc in ("B50", "B25", "F25"):
            ev, fu, risk = F.ACCTS[acc]
            D = F.day_lists(rows, cal, risk, (ev or fu).micros, start)
            rng = np.random.default_rng(F.SEED)
            o = [F.run_chain((D[i] for i in F.SP.boot_idx(len(D), F.EVAL_DAYS + F.FUND_DAYS + 2, rng)), ev, fu, "P0")
                 for _ in range(paths)]
            pd_ = [x["pass_day"] for x in o if x["passed"] and x["pass_day"]]
            fp = [x["first_pay_day"] for x in o if x["first_pay_day"] is not None]
            out[f"{acc}_{pool}"] = {
                "eval_pass": None if ev is None else round(float(np.mean([x["passed"] for x in o])), 3),
                "eval_days_med": float(np.median(pd_)) if pd_ else None,
                "first_payout": round(len(fp) / paths, 3), "first_payout_days_med": float(np.median(fp)) if fp else None,
                "blown_before_payout": round(float(np.mean([x["blown_first"] for x in o])), 3),
                "owner_usd_month": round(float(np.mean([x["owner_usd"] for x in o])) / 6.0, 0)}
    return out


def playbook_rows(cell_id):
    """d-playbook trades of one cell -> s-funded rows (r incl. costs per micro, stop distance, no MAE stored -> sim default)"""
    cells = {c["id"]: c for c in json.load(open(os.path.join(HERE, "playbook_cells", "results.json")))}
    p = cells[cell_id]["params"]
    t = pd.read_csv(os.path.join(TMP, "research/discretion/d-playbook/trades.csv.gz"))
    t = t[(t.setup == p["setup"]) & (t[p["context"]].astype(str) == p["bin"]) & (t.day <= "2026-12-17")]
    from zoneinfo import ZoneInfo
    et = pd.to_datetime(t["exit_t"], unit="s", utc=True).dt.tz_convert(ZoneInfo("America/New_York"))
    return [{"day": d, "entry_t": int(e), "r": float(u) / (float(rp) * 2.0), "mae_r": None, "mfe_r": None, "pts": float(rp),
             "exit_m": int(m)} for d, e, u, rp, m in zip(t["day"], t["entry_t"], t["usd"], t["risk_pts"], et.dt.hour * 60 + et.dt.minute)]


def normalize(s):
    """Input adapter only (the gate is untouched): a few lanes wrote fields in another shape than the foundry schema
    cg1 reads. Returns the list of what was adapted (shown in the report)."""
    did = []
    nb = s.get("neighbours")
    if isinstance(nb, dict):          # s-ibext: {"gap0.05": {"2021-25": {"net": ..}, "periods": [..]}, ...}
        s["neighbours"] = [{"name": k, "net_2021_25": (v.get("2021-25") or {}).get("net"), "periods": v.get("periods")}
                           if isinstance(v, dict) else {"name": k, "net_2021_25": num(v)} for k, v in nb.items()]
        # (s-combo: {"cap0.20 (A-)": 33480.0, ...} = name -> 2021-25 net)
        did.append("neighbours dict -> list")
    dd = s.get("dsr_detail")
    if isinstance(dd, dict) and "sr_daily" not in dd and isinstance(dd.get("250"), dict):
        s["dsr_detail"] = dd["250"]   # s-ibext: {"250": {..}, "1": {..}} -> the $250-risk verdict sizing
        did.append("dsr_detail['250'] used (exact)")
    e = s.get("es")
    if isinstance(e, dict) and num(e.get("net_all")) is None and isinstance(e.get("usd250_risk"), dict):
        ps = [p for p in e["usd250_risk"].get("periods") or [] if p.get("name") in PERIODS]
        if ps:
            s["es"] = dict(e, net_all=sum(num(p.get("net")) or 0 for p in ps))
            did.append("es.net_all = sum of its $250-risk ES periods")
    if isinstance(s.get("sizing"), dict) and isinstance(s["sizing"].get("usd250_risk"), dict) and not s.get("periods"):
        s["periods"] = s["sizing"]["usd250_risk"]["periods"]
        did.append("periods from sizing.usd250_risk")
    return did


def ibext_rows(lane):
    t = pd.read_csv(os.path.join(TMP, "lanes", lane, "trades_main.csv"))
    t = t[t.day <= "2026-12-17"]
    from zoneinfo import ZoneInfo
    et = pd.to_datetime(t["exit_t"], unit="s", utc=True).dt.tz_convert(ZoneInfo("America/New_York"))
    return [{"day": d, "entry_t": int(e), "r": float(u) / (float(q) * float(rp) * 2.0), "mae_r": min(float(m) / float(rp), 0.0),
             "mfe_r": None, "pts": float(rp), "exit_m": int(x)}
            for d, e, u, q, rp, m, x in zip(t["day"], t["entry_t"], t["usd"], t["qty"], t["risk_pts"], t["mae"],
                                             et.dt.hour * 60 + et.dt.minute)]


def combo_rows(lane):
    """s-combo book A (book_trades.csv: r incl. costs, $250 risk); no MAE stored -> the sim's default open loss"""
    t = pd.read_csv(os.path.join(TMP, "lanes", lane, "book_trades.csv"))
    t = t[t.day <= "2026-12-17"]
    from zoneinfo import ZoneInfo
    et = pd.to_datetime(t["exit_t"], unit="s", utc=True).dt.tz_convert(ZoneInfo("America/New_York"))
    return [{"day": d, "entry_t": int(e), "r": float(r), "mae_r": None, "mfe_r": None, "pts": float(rp), "exit_m": int(x)}
            for d, e, r, rp, x in zip(t["day"], t["entry_t"], t["r"], t["risk_pts"], et.dt.hour * 60 + et.dt.minute)]


TRADES = {"s-ibext": ibext_rows, "s-combo": combo_rows}
NOT_CANDIDATE = ("SENSITIVITY", "REPORT")     # a lane's neighbour / reference rows: scored and shown, never a pick (CG-1)


def daily_of(rows, risk=250.0):
    """$ per day at the s-funded sizing (for correlations between passes)"""
    by = {}
    for x in rows:
        q = max(1, int(np.floor(risk / (x["pts"] * 2.0))))
        by[x["day"]] = by.get(x["day"], 0.0) + x["r"] * q * x["pts"] * 2.0
    return pd.Series(by)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=4000)
    a = ap.parse_args()
    refs = {}
    for b in [GATECHECK, FUNDED, PLAYBOOK]:
        refs[b] = fetch(b)
    extract(GATECHECK, "research/foundry/s-gatecheck", TMP)
    extract(FUNDED, "research/foundry/s-funded", TMP)
    extract(PLAYBOOK, "research/discretion/d-playbook", TMP)
    G = load_mod("gatecheck_rescore", os.path.join(TMP, "research/foundry/s-gatecheck/rescore.py"))
    root = os.path.join(TMP, "lanes")
    not_ready = []
    remote = git("ls-remote", "origin") or ""
    for lane in LANES + MAYBE:
        b = f"night-1223-{lane}"
        if f"refs/heads/{b}" not in remote:
            not_ready.append(f"{lane}: no branch pushed")
            continue
        refs[b] = fetch(b)
        txt = git("show", f"origin/{b}:research/foundry/{lane}/results.json")
        if not txt:
            not_ready.append(f"{lane}: branch has no results.json yet (PREREG only)")
            continue
        os.makedirs(os.path.join(root, lane), exist_ok=True)
        open(os.path.join(root, lane, "results.json"), "w", encoding="utf-8").write(txt)
        for fn in ("trades_main.csv", "book_trades.csv"):
            tm = git("show", f"origin/{b}:research/foundry/{lane}/{fn}")
            if tm:
                open(os.path.join(root, lane, fn), "w", encoding="utf-8").write(tm)
    os.makedirs(os.path.join(root, "d-playbook"), exist_ok=True)
    pc = json.load(open(os.path.join(HERE, "playbook_cells", "results.json")))
    json.dump(pc, open(os.path.join(root, "d-playbook", "results.json"), "w"))
    strats, notes = load_lanes(root)
    rows = []
    for s in [s for s in strats if not s.get("pending")]:
        adapted = normalize(s)
        r = G.cg1(s)
        failed = [k for k, (ok, _) in r.items() if not ok]
        cand = str(s.get("verdict") or "").upper() not in NOT_CANDIDATE
        p0 = period(s, PERIODS[0]) or {}
        rows.append({"id": s.get("id"), "name": s.get("name"), "lane": s["lane"], "failed": failed, "pass": not failed and cand,
                     "candidate": cand, "cg1_all_six": not failed,
                     "rules": {k: {"ok": ok, "why": w} for k, (ok, w) in r.items()}, "periods": s.get("periods"),
                     "eval": s.get("eval"), "corr_live": s.get("corr_live"), "per_week": num(p0.get("per_week")),
                     "pf_2125": num(p0.get("pf")), "net_2125": num(p0.get("net")), "usd_month_2125": num(p0.get("usd_month")),
                     "max_dd_2125": num(p0.get("max_dd")), "variants": int(num(s.get("variants")) or 3),
                     "prop_note": s.get("prop_note"), "es_detail": s.get("es") if s["lane"] == "d-playbook" else None,
                     "neighbours": s.get("neighbours") if s["lane"] == "d-playbook" else None,
                     "adapted": adapted, "lane_verdict": s.get("verdict")})
    rows.sort(key=lambda r: (len(r["failed"]), -(r["net_2125"] or -1e12)))
    dl = {}
    for r in rows:
        if r["pass"]:
            if r["lane"] == "d-playbook":
                tr = playbook_rows(r["id"])
            elif r["lane"] in TRADES:
                tr = TRADES[r["lane"]](r["lane"])
            else:
                r["mffu"] = "no trades loader for this lane yet"
                continue
            r["mffu"] = mffu_odds(tr, a.paths)
            dl[r["id"]] = daily_of(tr)
    cm = pd.DataFrame(dl).fillna(0.0)
    pair = {f"{x} | {y}": round(float(cm[x].corr(cm[y])), 3) for i, x in enumerate(cm) for y in list(cm)[i + 1:]}
    out = {"gate": "CG-1 (night-1223-s-gatecheck GATE_PREREG.md, commit 0a82588d; cg1() imported from rescore.py)",
           "made": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "refs": refs, "not_ready": not_ready,
           "notes": notes, "tested": len(rows), "passed": sum(r["pass"] for r in rows),
           "fail_counts": {k: sum(k in r["failed"] for r in rows) for k in rows[0]["rules"]},
           "pass_pair_corr_days": pair, "rows": rows}
    json.dump(out, open(os.path.join(HERE, "rescore.json"), "w"), indent=1, default=str)
    print(out["passed"], "pass of", out["tested"], out["fail_counts"], "not ready:", not_ready)
    for r in rows[:10]:
        print(len(r["failed"]), r["lane"], r["id"], r["failed"])
    for r in rows:
        if r["pass"]:
            print(r["id"], json.dumps(r["mffu"]))
    print(pair)


if __name__ == "__main__":
    main()
