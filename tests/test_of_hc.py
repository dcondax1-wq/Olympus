"""w1211 of-live: engine/of_hc.py (POSEIDON's HC / DF decided live, bar by bar) == engine/of_candidates (FROZEN, the PC's
full-year test), bar for bar.
  a. first_event + of_candidates.trade == of_candidates.signal on every session (HC, DF, HP)
  b. LIVE replay: the session grown bar by bar (session() from the day's + earlier days' bars), decide() after each bar close
     with the next bar's open as the entry -> the same trades (day, side, entry, stop) as of_candidates.signal
  c. session(): the partial live session has the SAME levels (PDH / PDL / ONH / ONL) as of_candidates.sessions
  d. day_pick: one trade a day, HC first; a DF event after an HC trade is skipped with a reason
Days: the 53 real tick days (env OF_DAYS=<dir with <day>/of/NQ_bars5m.csv.gz>, else git ref origin/of-days when present), else
120 synthetic random-walk days (tests/test_of_cands.write_days). Both when the real days exist.
    python -X utf8 -m tests.test_of_hc
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import of_candidates as C  # noqa: E402
from engine import of_hc as H  # noqa: E402

RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def real_days(td) -> str | None:
    env = os.environ.get("OF_DAYS")
    if env and os.path.isdir(env):
        return env
    try:
        ls = subprocess.run(["git", "ls-tree", "-r", "--name-only", "origin/of-days", "--", "research/orderflow/real_days"],
                            cwd=ROOT, capture_output=True, text=True, timeout=60)
        files = [f for f in ls.stdout.split() if f.endswith("NQ_bars5m.csv.gz")]
        if not files:
            return None
        base = os.path.join(td, "real")
        for f in files:
            d = os.path.basename(os.path.dirname(f))
            os.makedirs(os.path.join(base, d, "of"), exist_ok=True)
            b = subprocess.run(["git", "show", f"origin/of-days:{f}"], cwd=ROOT, capture_output=True, timeout=60).stdout
            with open(os.path.join(base, d, "of", "NQ_bars5m.csv.gz"), "wb") as fh:
                fh.write(b)
        return base
    except Exception:  # noqa: BLE001
        return None


def key(t):
    return None if t is None else (t["date"], t["dir"], round(t["entry"], 2), round(t["stop"], 2), t["exit"], round(t["usd"], 2))


def run_set(label, days_dir):
    import pandas as pd
    B = C.load_bars(days_dir)
    S = C.sessions(B)
    # a. first_event + trade == signal
    bad = []
    n_ev = {"HC": 0, "DF": 0, "HP": 0}
    for s in S:
        for nm in ("HC", "DF", "HP"):
            ev = H.first_event(nm, s)
            want = C.signal(nm, s)
            got = None
            if ev is not None:
                n_ev[nm] += 1
                if ev[0] < len(s["o"]):
                    got = C.trade(s, ev[0], ev[1], ev[2], C.CAPS[nm], nm)
            if key(got) != key(want):
                bad.append((s["date"], nm, key(got), key(want)))
    check(f"{label} a. first_event + trade == of_candidates.signal on {len(S)} sessions (events HC {n_ev['HC']}, "
          f"DF {n_ev['DF']}, HP {n_ev['HP']})", not bad and len(S) > 0, bad[:5])
    # b + c. live replay, bar by bar, from the raw day frames
    frames = {}
    for d in sorted(os.listdir(days_dir)):
        p = os.path.join(days_dir, d, "of", "NQ_bars5m.csv.gz")
        if os.path.exists(p):
            frames[d] = pd.read_csv(p, usecols=["t", "o", "h", "l", "c", "vol", "buy", "sell", "b20"])
    names = sorted(frames)
    lv_bad, live_bad, n_live = [], [], 0
    by_date = {s["date"]: s for s in S}
    for i, day in enumerate(names):
        if day not in by_date:
            continue
        full = by_date[day]
        ctx = [frames[x] for x in names[max(0, i - 4):i + 1]]
        s_full = H.session(ctx, day)
        if s_full is None or s_full["lv"] != full["lv"]:
            lv_bad.append((day, None if s_full is None else s_full["lv"], full["lv"]))
            continue
        want = {nm: C.signal(nm, full) for nm in ("HC", "DF")}
        got = {"HC": None, "DF": None}
        done = {"HC": False, "DF": False}
        n = len(full["o"])
        for k in range(0, n - 1):
            sk = {kk: (v[:k + 1] if hasattr(v, "__len__") and not isinstance(v, (dict, str)) else v) for kk, v in full.items()}
            for nm in ("HC", "DF"):
                if done[nm]:
                    continue
                r = H.decide(nm, sk, k, float(full["o"][k + 1]))
                if r is None:
                    continue
                done[nm] = True
                if "skip" not in r:
                    got[nm] = C.trade(full, r["entry_i"], r["d"], r["stop"], C.CAPS[nm], nm)
        for nm in ("HC", "DF"):
            n_live += got[nm] is not None
            if key(got[nm]) != key(want[nm]):
                live_bad.append((day, nm, key(got[nm]), key(want[nm])))
    check(f"{label} c. session(): live levels (PDH / PDL / ONH / ONL) == of_candidates.sessions on every day",
          not lv_bad, lv_bad[:3])
    check(f"{label} b. live replay bar by bar (decide after each close, entry = next open) == of_candidates.signal "
          f"({n_live} trades)", not live_bad and n_live > 0, live_bad[:5])
    return S


def main():
    with tempfile.TemporaryDirectory() as td:
        rd = real_days(td)
        if rd:
            run_set("REAL 53 days:", rd)
        else:
            print("[SKIP] real tick days (no OF_DAYS, no origin/of-days ref): synthetic days only")
        from tests.test_of_cands import write_days
        syn = os.path.join(td, "syn")
        write_days(syn, "2026-03-01", "2026-06-30", seed=11)
        S = run_set("SYNTHETIC:", syn)
        # d. day_pick: HC first, one a day
        s = next(x for x in S if H.first_event("HC", x) and H.first_event("HC", x)[0] == 12)
        sk = {kk: (v[:12] if hasattr(v, "__len__") and not isinstance(v, (dict, str)) else v) for kk, v in s.items()}
        r1 = H.day_pick(sk, 11, float(s["o"][12]), set())
        r2 = H.day_pick(sk, 11, float(s["o"][12]), {"HC", "HC+"})
        r3 = H.day_pick(sk, 11, float(s["o"][12]), {"DF", "DF+"})
        check("d. day_pick at 10:25's close: HC's trade (or its risk skip); with HC done nothing more from HC",
              r1 is not None and r1.get("rule") == "HC" and (r2 is None or "skip" in r2), (r1, r2))
        check("d. a DF that traded earlier today -> HC's event is skipped (one trade a day), with the reason",
              r3 is not None and r3.get("skip", "").startswith("HC: DF already traded"), r3)
        fake = {"o": [1.0] * 5, "h": [1.0] * 5, "l": [1.0] * 5, "c": [1.0] * 5, "delta": [0.0] * 5, "hm": [930, 935, 940, 945, 950],
                "lv": {}}
        check("d. decide() on a session whose length is not k + 1 -> None (never a stale decision)",
              H.decide("HC", fake, 2, 1.0) is None and H.decide("DF", fake, 4, 1.0) is None)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
