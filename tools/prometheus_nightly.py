"""PROMETHEUS nightly walk-forward (AEGIS Doc 2): re-run the registered LIT / ATLAS baselines on the newest bars, compare with
yesterday, write a short ORACLE report. It only FLAGS: it never edits live_model*.json, second_model.json, an engine file, a
sizing or a bot (tests/test_prometheus_nightly.py checks the live files are byte-identical after a run).

    python -X utf8 tools/prometheus_nightly.py                # -> research/oracle/<date>.json + .md + latest.json
    python -X utf8 tools/prometheus_nightly.py --print        # the plain table only, nothing written
    python -X utf8 tools/prometheus_nightly.py --out-dir DIR  # write the report there (CRONOS: <out>/research/oracle)
    options: --prev FILE (yesterday's json; default <out-dir>/latest.json), --date YYYY-MM-DD, --no-cache, --strict (exit 1 on a flag)

Baselines (BASELINES below = the registered set; a new baseline is added here + in research/mnemosyne/registry.json):
  lit   LIT / Zlarior, the live settings (live_model.json "lit") through engine/lit.run_x on data/NQ_5m.csv + NQ_1m.csv
        (TradingView NQ1! futures; 1-minute entries where 1m bars exist = all of 2026, 5-minute entries in 2021-25). $ = the
        engine's LIT size rule ($800 risk a trade). Reproduction check: equal to the stored run lit_live trade for trade
        (day, entry time, $) up to its last day.
  ema / macd / sr   the three ATLAS members: the stored research trades (research/second/{ema,md,sr}_best.json, to
        2026-10-13) + the live code engine/second.run replayed on the newer bars (cut at 17:00 ET every 15 sessions, finished
        trades only, LIT's block not applied). $ = net R x $250 (a fixed $250 risk a trade, costs in). Parity check: the replay
        of the last stored weeks vs the stored trades (same entries).
Periods: 2021-25 | 2026 H1 (LIT picked here) | 2026 Jul-Oct 16 (checked here) | forward (after 2026-10-16: never used to pick).
Per period: trades, trades/week, PF, net $, $/month, max DD, mean R, win %. Sessions = the weekdays of the bar file.

Flags (warnings, never actions): data older than 3 sessions; the past changed vs yesterday (a closed period's trades or $
moved: data revision or code change); LIT does not reproduce lit_live; ATLAS replay parity < 80%; forward PF < 1.0 with
>= 10 trades; last-40-trade PF < 1.0; a member's replay errored. Cache: research/runs/_cache/oracle/ (gitignored), keyed by
the sha1 of the data files, the model files and the engine code, so a second run the same night costs ~1 s.
Typical cost: LIT ~7 s + ATLAS ~10 s on a 2-core runner. Stdlib + numpy/pandas only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ET = ZoneInfo("America/New_York")
OUT_DIR = os.path.join(ROOT, "research", "oracle")
CACHE = os.path.join(ROOT, "research", "runs", "_cache", "oracle")
REGISTERED_END = "2026-10-16"
PERIODS = (("2021-25", "2021-01-01", "2025-12-31"), ("2026 H1", "2026-01-01", "2026-06-30"),
           ("2026 Jul-Oct", "2026-07-01", REGISTERED_END), ("forward", "2026-10-17", "2099-12-31"))
CLOSED = ("2021-25", "2026 H1", "2026 Jul-Oct")
ATLAS_USD = 250.0
MEMBERS = {"ema": ("ema_lon_vix", "research/second/ema_best.json", "ATLAS EMA (London EMA pullback)"),
           "macd": ("macd_sweep", "research/second/md_best.json", "ATLAS MACD (divergence at a sweep)"),
           "sr": ("sr_nyreclaim", "research/second/sr_best.json", "ATLAS S/R (NY sweep-and-reclaim)")}
BASELINES = {"lit": "LIT / Zlarior (live settings)", **{k: v[2] for k, v in MEMBERS.items()}}
LIVE_FILES = ("live_model.json", "live_model_lit.json", "live_model_engine.json", "second_model.json")
INPUTS = ("data/NQ_5m.csv", "data/NQ_1m.csv", "data/VIX_1d.csv", "data/VXN_1d.csv", "live_model.json", "second_model.json",
          "engine/lit.py", "engine/second.py", "engine/lit_live.py", "research/second/ema_best.json",
          "research/second/md_best.json", "research/second/sr_best.json", "tools/prometheus_nightly.py")
REPLAY_EVERY = 15                     # sessions between two replay cuts (the live window keeps >= a month of bars)
STALE_SESSIONS = 3


# ------------------------------------------------------------------------------------------------ small helpers
def repo_bytes(rel: str) -> bytes | None:
    """A repo file from disk, else from git HEAD (a sparse checkout lacks research/runs); None when neither has it."""
    path = os.path.join(ROOT, rel)
    if os.path.exists(path):
        with open(path, "rb") as fh:
            return fh.read()
    try:
        p = subprocess.run(["git", "-C", ROOT, "show", f"HEAD:{rel}"], capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout if p.returncode == 0 and p.stdout else None


def repo_json(rel: str):
    raw = repo_bytes(rel)
    if raw is None:
        return None
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        return None


def fingerprint(paths=INPUTS) -> str:
    h = hashlib.sha1()
    for rel in paths:
        h.update(rel.encode())
        p = os.path.join(ROOT, rel)
        try:
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
        except OSError:
            h.update(b"missing")
    return h.hexdigest()[:16]


def file_hashes(paths=LIVE_FILES) -> dict:
    out = {}
    for rel in paths:
        try:
            with open(os.path.join(ROOT, rel), "rb") as fh:
                out[rel] = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            out[rel] = None
    return out


def trading_day(t: int) -> str:
    return (dt.datetime.fromtimestamp(int(t), ET) + dt.timedelta(hours=6)).date().isoformat()


def et_hm(t) -> str:
    return dt.datetime.fromtimestamp(int(t), ET).strftime("%H:%M") if t else ""


def sessions_from_bars(times) -> list:
    """Trading days (18:00 ET start) Mon-Fri that have 5m bars, sorted."""
    import numpy as np
    t = np.asarray(times, dtype="int64")
    days = sorted({trading_day(x) for x in np.unique(t // 3600 * 3600)})
    return [d for d in days if dt.date.fromisoformat(d).weekday() < 5]


def _f(x, n=2):
    try:
        return round(float(x), n)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------ the baselines
def lit_trades() -> list:
    """LIT with the live settings on every session of the bar files (engine/lit.run_x, = run lit_live)."""
    from engine import lit
    lm = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8-sig"))
    P = {**lit.DEFAULTS, **lm["lit"]}
    M = lit.Market(extra_boxes=P["extra_boxes"])
    C = lit.candidates(M, ref=P["ref"])
    B1 = lit.bars_1m(M) if P["tf"] == "1m" else None
    # the stored run's own sessions (its weekly-stop / Monday state depends on them), then every later session that reached
    # 15:50 ET (= tools/edge_health.lit_trades); without the stored run: every session that reached 15:50
    ref = repo_json("research/runs/lit_live.json")
    base = [d[0] for d in ref["days"]] if isinstance(ref, dict) and ref.get("days") else []
    last = base[-1] if base else ""
    sess = base + [str(d) for d, s, e in M.days if str(d) > last and int(M.mod[e - 1]) >= P["flat_mod"] - 5]
    T = lit.run_x(M, C, P, sess, B1=B1, B5=lit.bars_5m(M))
    out = []
    for t in T:
        t = {k: (v.item() if hasattr(v, "item") else v) for k, v in t.items() if not k.startswith("_")}
        out.append({"strategy": "lit", "day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]),
                    "dir": int(t["dir"]), "entry_px": _f(t["entry_px"]), "stop_px": _f(t["stop_px"]),
                    "target_px": _f(t.get("target_px")), "exit": str(t["exit"]).upper(), "r": _f(t["r"], 4),
                    "usd": _f(t["pnl"]), "risk_pts": _f(t["risk_pts"]), "qty": int(t.get("qty") or 0),
                    "entry_tf_s": 60 if int(t.get("tf") or 5) == 1 else 300, "src": "engine"})
    return sorted(out, key=lambda x: x["entry_t"])


def _norm_member(key, t, src):
    r = _f(t.get("r"), 4)
    return {"strategy": key, "day": str(t["day"]), "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]),
            "dir": int(t["dir"]), "entry_px": _f(t.get("entry")), "stop_px": _f(t.get("stop")),
            "target_px": _f(t.get("target")), "exit": str(t.get("exit_kind") or "").upper(), "r": r,
            "usd": _f((r or 0.0) * ATLAS_USD), "risk_pts": _f(abs(float(t["entry"]) - float(t["stop"]))),
            "qty": int(t.get("qty") or 0), "entry_tf_s": 300, "src": src}


def atlas_trades(log=print) -> tuple:
    """{member: [trades]}, info. Stored research rows + the live code replayed on the newer bars."""
    import numpy as np
    import pandas as pd
    from engine import second
    from engine.data import load, load_ltf
    info = {"errors": [], "parity": {}, "cuts": 0, "stored_last": {}}
    out = {}
    stored = {}
    for k, (_ck, rel, _lab) in MEMBERS.items():
        doc = repo_json(rel) or {}
        rows = [_norm_member(k, t, "research") for t in doc.get("trades", []) if t.get("exit_t")]
        stored[k] = sorted(rows, key=lambda x: x["entry_t"])
        info["stored_last"][k] = stored[k][-1]["day"] if stored[k] else None
    df5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    b1, _ = load_ltf("NQ", load("NQ", "5m"))
    T5 = df5["time"].values
    sess = sessions_from_bars(T5)
    last_stored = min(v for v in info["stored_last"].values() if v) if any(info["stored_last"].values()) else REGISTERED_END
    newer = [d for d in sess if d > last_stored]
    # parity cut: the stored research's last session (its last weeks must come out again), then every REPLAY_EVERY sessions
    cuts = [last_stored] + newer[REPLAY_EVERY - 1::REPLAY_EVERY]
    if newer and newer[-1] not in cuts:
        cuts.append(newer[-1])
    cfg = second.load_cfg()
    keys = {v[0]: k for k, v in MEMBERS.items()}
    cfg = {**cfg, "strategies": {ck: {**v, "on": True} for ck, v in cfg["strategies"].items() if ck in keys}}
    got = {k: {} for k in MEMBERS}
    par = {k: {} for k in MEMBERS}
    for d in cuts:
        now = int(dt.datetime.combine(dt.date.fromisoformat(d), dt.time(17, 0), ET).timestamp())
        cut5 = df5.iloc[:int(np.searchsorted(T5 + 300, now, side="right"))]
        cut1 = b1.slice(0, int(np.searchsorted(b1.t + 60, now, side="right"))) if b1 is not None else None
        try:
            r = second.run(cut5, one_min=cut1, now=now, cfg=cfg, lit=[])
        except Exception as e:  # noqa: BLE001 - a failing replay is a flag, never a crash
            info["errors"].append(f"{d}: {e.__class__.__name__}: {e}"[:200])
            continue
        info["cuts"] += 1
        for ck, s in (r.get("strategies") or {}).items():
            k = keys.get(ck)
            if k is None:
                continue
            if s.get("error"):
                info["errors"].append(f"{d} {k}: {s['error']}"[:200])
            for t in s.get("trades") or []:
                if not t.get("exit_t") or str(t["day"]) > d:
                    continue
                row = _norm_member(k, t, "replay")
                (par if d == last_stored else got)[k][(row["entry_t"], row["dir"])] = row
    for k in MEMBERS:
        S = stored[k]
        first_new = max([x["day"] for x in S] + [last_stored]) if S else last_stored
        fresh = [x for x in got[k].values() if x["day"] > first_new]
        out[k] = S + sorted(fresh, key=lambda x: x["entry_t"])
        # parity: the replay window of the parity cut vs the stored rows on the same days
        P = par[k]
        if P:
            lo = min(x["day"] for x in P.values())
            ref = {(x["entry_t"], x["dir"]) for x in S if lo <= x["day"] <= last_stored}
            same = len(ref & set(P))
            info["parity"][k] = {"from": lo, "to": last_stored, "stored": len(ref), "replay": len(P), "same": same,
                                 "share": _f(same / max(len(ref), len(P)), 3) if (ref or P) else None}
        else:
            info["parity"][k] = {"stored": None, "replay": 0, "same": 0, "share": None}
    log(f"  ATLAS replay: {info['cuts']} cut(s), fresh " + ", ".join(f"{k} {sum(1 for x in out[k] if x['src'] == 'replay')}" for k in MEMBERS))
    return out, info


def lit_reproduction(T: list) -> dict:
    """LIT vs the stored run lit_live (research/runs/lit_live.json) on its days: same (day, entry time, $) or not."""
    ref = repo_json("research/runs/lit_live.json")
    if not isinstance(ref, dict) or "trades" not in ref:
        return {"checked": False, "note": "stored run lit_live not readable here"}
    c = ref["trade_cols"]
    kr = [(r[c.index("day")], int(r[c.index("entry_t")]), round(float(r[c.index("pnl")]), 2)) for r in ref["trades"]]
    last = max(x[0] for x in kr) if kr else ""
    kt = [(t["day"], t["entry_t"], round(float(t["usd"]), 2)) for t in T if t["day"] <= last]
    same = kr == kt
    diff = sorted(set(kr) ^ set(kt))[:5]
    return {"checked": True, "same": same, "stored_trades": len(kr), "rerun_trades": len(kt), "to": last,
            "first_differences": [list(x) for x in diff]}


# ------------------------------------------------------------------------------------------------ numbers
def stats(T: list, sess: list) -> dict:
    """trades, trades/week, PF, net $, $/month, max DD, mean R, win % for one list of trades over these sessions."""
    import numpy as np
    n_s = len(sess)
    p = np.array([float(t["usd"] or 0.0) for t in T], float)
    r = np.array([float(t["r"] or 0.0) for t in T], float)
    gw, gl = p[p > 0].sum(), -p[p < 0].sum()
    eq = np.cumsum(p) if len(p) else np.zeros(1)
    dd = float((eq - np.maximum.accumulate(np.maximum(eq, 0.0))).min()) if len(p) else 0.0
    return {"trades": int(len(p)), "sessions": n_s, "tpw": _f(len(p) / (n_s / 5.0), 2) if n_s else None,
            "pf": _f(gw / gl, 2) if gl > 0 else (None if gw == 0 else 99.0), "net": _f(p.sum(), 0),
            "per_month": _f(p.sum() / (n_s / 21.0), 0) if n_s else None, "max_dd": _f(dd, 0),
            "mean_r": _f(r.mean(), 3) if len(r) else None, "win_pct": _f(100.0 * (r > 0.05).mean(), 1) if len(r) else None}


def period_table(T: list, sess: list) -> dict:
    out = {}
    for name, a, z in PERIODS:
        S = [d for d in sess if a <= d <= z]
        out[name] = stats([t for t in T if a <= t["day"] <= z], S)
    out["last 40 trades"] = stats(T[-40:], [d for d in sess if T and d >= T[-40:][0]["day"]])
    return out


# ------------------------------------------------------------------------------------------------ the run
def baseline_trades(use_cache=True, log=print) -> dict:
    """{"fp", "trades": {name: [...]}, "sessions", "info", "seconds"}: cached by the inputs' fingerprint."""
    fp = fingerprint()
    path = os.path.join(CACHE, f"baselines_{fp}.json")
    if use_cache and os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
            doc["cached"] = True
            return doc
        except (OSError, ValueError):
            pass
    import pandas as pd
    t0 = time.time()
    T = {"lit": lit_trades()}
    log(f"  LIT: {len(T['lit'])} trades ({time.time() - t0:.0f}s)")
    A, info = atlas_trades(log)
    T.update(A)
    info["lit_repro"] = lit_reproduction(T["lit"])
    df5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time"])
    doc = {"v": 1, "fp": fp, "trades": T, "sessions": sessions_from_bars(df5["time"].values),
           "last_bar_t": int(df5["time"].max()), "info": info, "seconds": round(time.time() - t0, 1), "cached": False}
    try:
        os.makedirs(CACHE, exist_ok=True)
        for f in os.listdir(CACHE):                          # one cache file at a time (disk is tight)
            if f.startswith("baselines_"):
                os.remove(os.path.join(CACHE, f))
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, separators=(",", ":"))
        os.replace(tmp, path)
    except OSError as e:
        log(f"  cache not written: {e}")
    return doc


def compare(cur: dict, prev: dict | None) -> list:
    """Flags vs yesterday's report (same strategies, same periods)."""
    flags = []
    if not isinstance(prev, dict) or not isinstance(prev.get("baselines"), dict):
        return [{"level": "info", "code": "no_previous", "text": "No earlier report to compare with: this run is the first reference."}]
    for name, b in cur["baselines"].items():
        pb = prev["baselines"].get(name)
        if not isinstance(pb, dict):
            flags.append({"level": "info", "code": "new_baseline", "strategy": name, "text": f"{BASELINES.get(name, name)}: new in the report."})
            continue
        for per in CLOSED:
            a, z = (b["periods"].get(per) or {}), (pb.get("periods", {}).get(per) or {})
            if (a.get("trades"), a.get("net")) != (z.get("trades"), z.get("net")):
                flags.append({"level": "warn", "code": "past_changed", "strategy": name, "period": per,
                              "text": f"{BASELINES.get(name, name)}: {per} changed since yesterday ({z.get('trades')} trades ${z.get('net')} -> "
                                      f"{a.get('trades')} trades ${a.get('net')}): a data revision or a code change. Find out which before trusting it."})
        new_n = b["n_trades"] - int(pb.get("n_trades") or 0)
        if new_n > 0:
            flags.append({"level": "info", "code": "new_trades", "strategy": name,
                          "text": f"{BASELINES.get(name, name)}: {new_n} new backtest trade(s) since yesterday."})
        fa, fz = (b["periods"].get("forward") or {}).get("pf"), (pb.get("periods", {}).get("forward") or {}).get("pf")
        if fa is not None and fz is not None and fz >= 1.0 > fa:
            flags.append({"level": "warn", "code": "forward_pf_crossed", "strategy": name,
                          "text": f"{BASELINES.get(name, name)}: forward PF fell below 1.0 today ({fz} -> {fa})."})
    return flags


def build(use_cache=True, prev=None, today=None, log=print) -> dict:
    t0 = time.time()
    before = file_hashes()
    doc = baseline_trades(use_cache, log)
    sess = doc["sessions"]
    last_day = trading_day(doc["last_bar_t"])
    today = today or dt.datetime.now(ET).date().isoformat()
    behind = [d for d in sessions_between(last_day, today)]
    flags = []
    if len(behind) > STALE_SESSIONS:
        flags.append({"level": "warn", "code": "data_stale",
                      "text": f"Newest bar {last_day}: {len(behind)} weekday sessions behind {today}. The PC's bars or a TradingView export are missing; "
                              "every number below stops there."})
    base = {}
    for name, T in doc["trades"].items():
        T = sorted(T, key=lambda x: x["entry_t"])
        per = period_table(T, sess)
        base[name] = {"label": BASELINES.get(name, name), "n_trades": len(T), "last_trade": T[-1]["day"] if T else None,
                      "periods": per, "usd_note": "LIT size rule ($800 risk a trade)" if name == "lit" else f"fixed ${ATLAS_USD:.0f} risk a trade"}
        fw = per["forward"]
        if (fw.get("trades") or 0) >= 10 and fw.get("pf") is not None and fw["pf"] < 1.0:
            flags.append({"level": "warn", "code": "forward_pf", "strategy": name,
                          "text": f"{base[name]['label']}: forward (after {REGISTERED_END}) PF {fw['pf']} on {fw['trades']} trades, net ${fw['net']:,.0f}."})
        l40 = per["last 40 trades"]
        if l40.get("pf") is not None and l40["pf"] < 1.0:
            flags.append({"level": "warn", "code": "last40_pf", "strategy": name,
                          "text": f"{base[name]['label']}: last 40 trades PF {l40['pf']}, net ${l40['net']:,.0f} (since {T[-40]['day'] if len(T) >= 40 else T[0]['day']})."})
    info = doc["info"]
    rep = info.get("lit_repro") or {}
    if rep.get("checked") and not rep.get("same"):
        flags.append({"level": "warn", "code": "lit_not_reproduced",
                      "text": f"LIT re-run does not equal the stored run lit_live up to {rep.get('to')} ({rep.get('rerun_trades')} vs {rep.get('stored_trades')} trades)."})
    for k, p in (info.get("parity") or {}).items():
        if p.get("share") is not None and p["share"] < 0.8:
            flags.append({"level": "warn", "code": "atlas_parity", "strategy": k,
                          "text": f"{BASELINES[k]}: the live-code replay matches only {p['same']} of {max(p['stored'] or 0, p['replay'])} stored trades "
                                  f"({p['from']}..{p['to']}): research and live code disagree."})
    for e in info.get("errors") or []:
        flags.append({"level": "warn", "code": "replay_error", "text": f"ATLAS replay error: {e}"})
    flags += compare({"baselines": base}, prev)
    after = file_hashes()
    if after != before:                                   # never expected: a guard, not a feature
        flags.append({"level": "bad", "code": "live_file_changed", "text": "A live model file changed during the run. Investigate now."})
    return {"v": 1, "kind": "prometheus-nightly", "date": today, "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "data_last_bar": last_day, "data_last_bar_t": doc["last_bar_t"], "fingerprint": doc["fp"], "cached": doc.get("cached", False),
            "registered_end": REGISTERED_END, "periods": [p[0] for p in PERIODS], "baselines": base, "flags": flags,
            "checks": {"lit_reproduction": rep, "atlas_parity": info.get("parity"), "atlas_replay_cuts": info.get("cuts"),
                       "atlas_stored_last": info.get("stored_last")},
            "live_files_unchanged": after == before, "seconds": round(time.time() - t0, 1),
            "note": "Research only: flags, never actions. Backtest numbers on TradingView NQ1! futures bars, costs in; not money made."}


def sessions_between(a: str, b: str) -> list:
    """Weekdays after a up to and including b (ISO dates)."""
    out, d = [], dt.date.fromisoformat(a) + dt.timedelta(days=1)
    end = dt.date.fromisoformat(b)
    while d <= end:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _money(x):
    return "-" if x is None else (f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}")


def report_md(rep: dict) -> str:
    L = [f"# ORACLE nightly report {rep['date']}", "",
         f"PROMETHEUS re-ran the registered baselines on the bars to **{rep['data_last_bar']}** (fingerprint `{rep['fingerprint']}`"
         f"{', cached' if rep.get('cached') else ''}, {rep['seconds']} s). Research only: flags, never actions. Backtest $ on futures bars, costs in.", ""]
    warn = [f for f in rep["flags"] if f["level"] in ("warn", "bad")]
    L.append(f"**Flags: {len(warn)} warning(s).**" if warn else "**No warnings.**")
    for f in rep["flags"]:
        L.append(f"- [{f['level']}] {f['text']}")
    L += ["", "| Strategy | Period | Trades | /week | PF | Net $ | $/month | Max DD | Mean R |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name, b in rep["baselines"].items():
        for per, s in b["periods"].items():
            L.append(f"| {b['label']} | {per} | {s['trades']} | {s['tpw'] if s['tpw'] is not None else '-'} | {s['pf'] if s['pf'] is not None else '-'} | "
                     f"{_money(s['net'])} | {_money(s['per_month'])} | {_money(s['max_dd'])} | {s['mean_r'] if s['mean_r'] is not None else '-'} |")
    c = rep["checks"]
    lr = c.get("lit_reproduction") or {}
    L += ["", "Checks:",
          f"- LIT vs stored run lit_live: " + (("same trade for trade" if lr.get("same") else f"DIFFERENT ({lr.get('first_differences')})")
                                               + f" to {lr.get('to')} ({lr.get('stored_trades')} trades)" if lr.get("checked") else lr.get("note", "not checked")),
          "- ATLAS live-code replay vs stored research: " + "; ".join(
              f"{k} {p.get('same')}/{max(p.get('stored') or 0, p.get('replay') or 0)}" for k, p in (c.get("atlas_parity") or {}).items()),
          f"- $ basis: LIT = its size rule ($800 risk); ATLAS members = a fixed ${ATLAS_USD:.0f} risk a trade.",
          f"- Periods: 2026 H1 = where LIT was picked; Jul-Oct = its check; forward = after {REGISTERED_END}, never used to pick.", ""]
    return "\n".join(L) + "\n"


def write(rep: dict, out_dir: str) -> list:
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for name, body in ((f"{rep['date']}.json", json.dumps(rep, indent=1)), (f"{rep['date']}.md", report_md(rep)),
                       ("latest.json", json.dumps(rep, indent=1))):
        p = os.path.join(out_dir, name)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        os.replace(tmp, p)
        paths.append(p)
    return paths


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--prev", default=None, help="yesterday's report json (default <out-dir>/latest.json)")
    ap.add_argument("--date", default=None)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--print", action="store_true", help="print the report, write nothing")
    ap.add_argument("--strict", action="store_true", help="exit 1 when a warning flag is raised")
    a = ap.parse_args(argv)
    prev_path = a.prev or os.path.join(a.out_dir, "latest.json")
    prev = None
    if os.path.exists(prev_path):
        try:
            prev = json.load(open(prev_path, encoding="utf-8"))
        except ValueError:
            prev = None
    rep = build(use_cache=not a.no_cache, prev=prev, today=a.date)
    if a.print:
        print(report_md(rep))
    else:
        for p in write(rep, a.out_dir):
            print("wrote", os.path.relpath(p, ROOT))
    n = sum(1 for f in rep["flags"] if f["level"] in ("warn", "bad"))
    print(f"PROMETHEUS nightly: {len(rep['baselines'])} baselines, {n} warning flag(s), data to {rep['data_last_bar']}, {rep['seconds']} s")
    return 1 if (a.strict and n) else 0


if __name__ == "__main__":
    sys.exit(main())
