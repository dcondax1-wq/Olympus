#!/usr/bin/env python3
"""Do the bots still behave as tested? 15 checks, 5 plain lines, read only (s-nightly, 2026-12-26).

    python tools/nightly_strategy.py            # the 5 lines (about 10 s)
    python tools/nightly_strategy.py --all      # the 15 checks under them
    python tools/nightly_strategy.py --json     # the same as JSON on the screen

It writes nothing, sends nothing, and never arms, sizes or stops a bot: a warning, not a switch. A check that cannot run says
"not checked" and never counts as green. Exit code: 0 all green, 1 amber, 2 red, 3 only unchecked gaps.
Both bots are re-run from the live code on the repo's own futures bars. Alarm levels = how often the tested months themselves were
this bad (shuffled 5-session blocks): amber under 5 nights in 100, red under 1 in 200
(trade count: 1 in 100). Plan, false alarms and power: research/wave26/s-nightly/.
After an APPROVED settings change: python tools/nightly_strategy.py --rebase  (the only thing that writes, one small file).
"""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True
import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import time  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import numpy as np  # noqa: E402

ET = ZoneInfo("America/New_York")
BASE = os.path.join(ROOT, "research", "wave26", "s-nightly", "base.json")
TESTED = ("2026-01-01", "2026-10-16")
OLD = ("2021-10-18", "2025-12-31")
NAMES = {"atlas": "ATLAS", "lit": "Zlarior (LIT)"}
AMBER, RED, FORM_RED, PATHS, SEED, USD = 5.0, 1.0, 0.5, 10000, 26, 250
ATLAS_KEYS = ("ema_lon_vix", "macd_sweep", "sr_nyreclaim")
RANK = {"GREEN": 0, "NOT CHECKED": 1, "AMBER": 2, "RED": 3}


def res(level, text, **k):
    return {"level": level, "text": text, **k}


def level(p, red=RED):
    return "RED" if p < red else "AMBER" if p < AMBER else "GREEN"


def day(d):
    return f"{d:%a %b} {d.day}"                            # no %-d: Windows cannot print it


def money(r):
    v = int(round(r * USD))
    return f"{'-' if v < 0 else '+'}${abs(v):,}"


# ------------------------------------------------------------------ trades
def one_at_a_time(members):
    """ATLAS as one account: its members in entry order, one trade at a time, 2 a day."""
    out, busy, n = [], -1, {}
    for t in sorted((x for m in members.values() for x in m), key=lambda x: (x["entry_t"], x["strategy"])):
        if t["entry_t"] >= busy and n.get(t["day"], 0) < 2:
            out.append(t); busy = t["exit_t"]; n[t["day"]] = n.get(t["day"], 0) + 1
    return out


def rerun():
    from tools import prometheus_nightly as P
    import pandas as pd
    quiet = lambda *a, **k: None
    lit = P.lit_trades()
    mem, info = P.atlas_trades(quiet)
    sess = P.sessions_from_bars(pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time"])["time"].values)
    return {"lit": lit, "atlas": one_at_a_time(mem), "info": info, "sess": sess}


# ------------------------------------------------------------------ how the tested months looked
def stats(r):
    """last-20 mean, last-60 mean, losing run now, drop now from the best point of the last 60 (all in R)"""
    r = np.asarray(r, float)[-60:]
    run = 0
    for x in r[::-1]:
        if x > 0:
            break
        run += 1
    eq = np.concatenate([[0.0], np.cumsum(r)])
    return float(r[-20:].mean()), float(r.mean()), run, float(eq.max() - eq[-1])


def shuffled(by_day, paths=PATHS, seed=SEED):
    """paths x (4 stats, trades in 40 sessions) from 5-session blocks of the tested sessions; by_day = list of lists of R"""
    rng, n = np.random.default_rng(seed), len(by_day)
    out = np.zeros((paths, 5))
    for i in range(paths):
        r, s = [], 0
        while len(r) < 60 or s < 40:
            a = int(rng.integers(0, n))
            for j in range(5):
                r += by_day[(a + j) % n]; s += 1
                if s == 40:
                    out[i, 4] = len(r)
        out[i, :4] = stats(r)
    return out


def by_day(trades, sess, a, z):
    d = {s: [] for s in sess if a <= s <= z}
    for t in trades:
        if t["day"] in d:
            d[t["day"]].append(float(t["r"]))
    return list(d.values())


def form(bot, rs, ref):
    """the three form checks of one bot from its newest R results; ref = shuffled()"""
    if len(rs) < 60:
        return [res("NOT CHECKED", f"{NAMES[bot]}: only {len(rs)} trades, 60 needed")] * 3
    m20, m60, run, dd = stats(rs)
    p20, p60 = 100 * float((ref[:, 0] <= m20).mean()), 100 * float((ref[:, 1] <= m60).mean())
    prun, pdd = 100 * float((ref[:, 2] >= run).mean()), 100 * float((ref[:, 3] >= dd - 1e-9).mean())
    typ20, typ60 = float(np.median(ref[:, 0])), float(np.median(ref[:, 1]))
    say = lambda n, m, typ, p: f"last {n} replayed trades {money(m * n)} at ${USD} risk each; the tested months usually made {money(typ * n)}, this bad {odds(p)}"
    worst = min(prun, pdd) * 2                             # two looks in one check: each gets half the level
    return [res(level(p20, FORM_RED), say(20, m20, typ20, p20), p=round(p20, 2), usd=round(m20 * 20 * USD)),
            res(level(p60, FORM_RED), say(60, m60, typ60, p60), p=round(p60, 2), usd=round(m60 * 60 * USD)),
            res(level(worst, FORM_RED), f"{run} losing trade{'s' if run != 1 else ''} in a row now ({odds(prun)}), ${dd * USD:,.0f} below its best of the last 60 trades ({odds(pdd)})",
                p=round(min(worst, 100.0), 2), run=run, drop=round(dd * USD))]


def odds(p):
    return "less than 1 night in 100" if p < 1 else f"{p:.0f} nights in 100"


# ------------------------------------------------------------------ the 15 checks
def bars(name):
    import pandas as pd
    return pd.read_csv(os.path.join(ROOT, "data", name))


def c_fresh(now):
    from tools import data_health as H
    last = dt.datetime.fromtimestamp(int(bars("NQ_5m.csv")["time"].iloc[-1]), ET)
    n = H.sessions_behind(H.trading_day(last), now)
    lv = "RED" if n > 3 else "AMBER" if n >= 2 else "GREEN"
    return res(lv, f"newest NQ bar is from {day(last)}" + (f", {n} trading day{'s' if n != 1 else ''} missing since" if n else ", up to date"), behind=n)


def c_gaps(df=None):
    from engine import cme_calendar as C
    df = bars("NQ_5m.csv").iloc[-9000:] if df is None else df
    t = df["time"].values.astype("int64")
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    end, have = int(t[-1]), set(t.tolist())
    days, x, want, miss = [], end, {}, {}
    while len(days) < 21 and x > t[0]:
        td = C.trading_date(x)
        if td.weekday() < 5 and dt.datetime.fromtimestamp(x, ET).hour != 17 and not C.halted(x):
            d = td.isoformat()
            if d not in want:
                days.append(d)
            want[d] = want.get(d, 0) + 1
            miss[d] = miss.get(d, 0) + (x not in have)
        x -= 300
    days = days[:20]
    if len(days) < 20:
        return res("NOT CHECKED", "under 20 sessions of bars")
    m = t >= end - 40 * 86400
    bad = int((~np.isfinite(o + h + l + c) | (h < np.maximum(o, c)) | (l > np.minimum(o, c)) | (l <= 0))[m].sum() + (np.diff(t[m]) <= 0).sum())
    whole = [d for d in days if miss[d] >= 0.9 * want[d]]
    part = 100 * sum(miss[d] for d in days if d not in whole) / max(1, sum(want[d] for d in days if d not in whole))
    lv = "RED" if bad or len(whole) >= 3 else "AMBER" if whole or part > 2 else "GREEN"
    tx = "last 20 sessions complete" if lv == "GREEN" else f"last 20 sessions: {len(whole)} missing whole, {part:.1f}% of the other bars missing, {bad} impossible bars"
    return res(lv, tx, whole=whole, part=round(part, 2), bad=bad)


def c_1m5m():
    a, b = bars("NQ_1m.csv").iloc[-16000:], bars("NQ_5m.csv").iloc[-3200:]
    last = a.groupby(a["time"].values // 300 * 300)["close"].last()
    k = b.set_index("time")["close"]
    j = last.index.intersection(k.index)[1:-1]
    j = j[-2760:]
    if len(j) < 500:
        return res("NOT CHECKED", "too few shared 1-minute and 5-minute bars")
    p = 100 * float(((last[j] - k[j]).abs() > 0.2501).mean())
    return res("RED" if p > 5 else "AMBER" if p > 1 else "GREEN", f"1-minute and 5-minute bars {'agree' if p <= 1 else 'disagree'} ({p:.1f}% differ)", pct=round(p, 2))


def _json(p):
    with open(os.path.join(ROOT, p), encoding="utf-8-sig") as f:
        return json.load(f)


def settings():
    """fingerprints of what decides a trade: LIT's rules and sizes, ATLAS's three members"""
    a, b, s = _json("live_model.json"), _json("live_model_lit.json"), _json("second_model.json")
    fp = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()[:16]
    mem = {k: {x: y for x, y in s["strategies"][k].items() if x not in ("label", "note", "route")} for k in ATLAS_KEYS}
    return {"lit": fp([a["lit"], a["lit_sizing"]]), "lit_copy": fp([b["lit"], b["lit_sizing"]]), "atlas": fp(mem)}


def c_settings(base):
    s = settings()
    off = [NAMES[b] for b in ("lit", "atlas") if s[b] != base["settings"][b]]
    if s["lit"] != s["lit_copy"]:
        return res("RED", "the two LIT settings files do not agree")
    return res("RED", " and ".join(off) + " settings differ from the tested ones") if off else res("GREEN", "settings are the tested ones")


def past(T):
    return [[t["day"], t["entry_t"], t["dir"], round(t["r"], 2)] for t in T if t["day"] <= TESTED[1]]


def digest(rows):
    y = {}
    for d, e, s, r in rows:
        k = d[:7]
        a = y.setdefault(k, [0, 0.0]); a[0] += 1; a[1] = round(a[1] + r, 2)
    return y


def c_past(T, base):
    now, was = digest(past(T["lit"])), base["lit_past"]
    months = [k for k in sorted(set(now) | set(was)) if now.get(k, [0, 0])[0] != was.get(k, [0, 0])[0] or abs(now.get(k, [0, 0])[1] - was.get(k, [0, 0])[1]) > 0.1]
    lit = 100 * len(months) / max(1, len(was))
    par = [v for v in T["info"]["parity"].values() if v.get("stored")]
    if len(par) < 3 or T["info"]["errors"]:
        return res("RED", "ATLAS could not be replayed on its old weeks")
    miss = sum(max(v["stored"], v["replay"]) - v["same"] for v in par)
    n = sum(max(v["stored"], v["replay"]) for v in par)
    known = base.get("atlas_known_diff", 0)
    new = max(0, miss - known)
    at = 100 * new / n
    lv = "RED" if max(lit, at) > 10 else "AMBER" if months or new else "GREEN"
    tx = "old trades come out the same" if lv == "GREEN" else f"old trades changed: LIT in {len(months)} of {len(was)} months, ATLAS {new} of {n}"
    return res(lv, tx, lit_months=months, atlas_diff=miss, atlas_n=n)


def c_rate(T, ref):
    out, last = [], set(T["sess"][-40:])
    for b in ("atlas", "lit"):
        n = sum(t["day"] in last for t in T[b])
        x = ref[b][:, 4]
        p = 200 * min(float((x <= n).mean()), float((x >= n).mean()))
        out.append((p, f"{NAMES[b]} found {n} trades in the last 40 sessions, the tested months usually {np.median(x):.0f}"))
    worst = min(out)[0]
    say = [t for p, t in out if level(p) != "GREEN"] or ["both bots trade about as often as tested"]
    return res(level(worst), "; ".join(say), p=round(min(worst, 100), 2), each=[t for _, t in out])


def ranges():
    df = bars("NQ_1d.csv")
    d = [dt.datetime.fromtimestamp(int(t), ET) + dt.timedelta(hours=6) for t in df["time"]]
    r = 100 * (df["high"].values - df["low"].values) / df["close"].values
    return [x.date().isoformat() for x in d], np.convolve(r, np.ones(20) / 20, mode="full")[:len(r)]


def c_market():
    days, m = ranges()
    v = bars("VIX_1d.csv")
    kd = v.columns[0]
    vd = [str(x)[:10] if not str(x).isdigit() else dt.datetime.fromtimestamp(int(x), ET).date().isoformat() for x in v[kd]]
    vc = v["close"].values.astype(float)
    out, worst, words = {}, 0.0, []
    for nm, dd, x in (("NQ's average day range", days, m), ("VIX", vd, vc)):
        ref = [a for d, a in zip(dd, x) if TESTED[0] <= d <= TESTED[1]]
        lo, hi, now = min(ref), max(ref), float(x[-1])
        o = max(0.0, (lo - now) / lo, (now - hi) / hi)
        worst = max(worst, o)
        words.append(f"{nm} {now:.1f}{'%' if nm[0] == 'N' else ''} (tested {lo:.1f} to {hi:.1f})")
    return res("RED" if worst > 0.25 else "AMBER" if worst > 0 else "GREEN", ", ".join(words), outside=round(worst, 3))


def c_pause(base, now, data=None):
    from engine import entry_pause as E
    data = data or os.path.join(ROOT, "data")
    if not os.path.exists(os.path.join(data, "live_state.json")):
        return res("NOT CHECKED", "trading pause not checked (only the trading PC knows)")
    p = E.active(now.timestamp(), path=os.path.join(data, E.NAME))
    if p:
        return res("GREEN", f"no new trades until {day(dt.datetime.fromtimestamp(float(p['until']), ET))}")
    if now.date().isoformat() < base["pause_until"]:
        return res("RED", f"the trading pause is OFF, but it was ordered until {base['pause_until']}")
    return res("GREEN", "no pause ordered")


def c_pages(now):
    from tools import data_health as H
    b = dt.datetime.fromisoformat(_json("tools/web_public/edge.json")["built"].replace("Z", "+00:00")).astimezone(ET)
    n = H.sessions_behind(H.trading_day(b), now)
    return res("RED" if n > 10 else "AMBER" if n > 3 else "GREEN", f"the bot health on his pages is from {day(b)}", behind=n)


def guard(fn, what, k=1):
    """a check that breaks says so; it is never green"""
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        r = res("NOT CHECKED", f"{what} could not be checked ({e.__class__.__name__})")
        return r if k == 1 else [r] * k


def run(now=None):
    t0, now = time.time(), now or dt.datetime.now(ET)
    base = guard(lambda: json.load(open(BASE, encoding="utf-8")), "the tested settings")
    T = guard(rerun, "the bots")
    broken = lambda x: isinstance(x, dict) and "level" in x
    need = lambda *xs: next((x for x in xs if broken(x)), None)
    ref = None if broken(T) else {b: shuffled(by_day(T[b], T["sess"], *TESTED)) for b in NAMES}
    f = {b: [T] * 3 if broken(T) else guard(lambda: form(b, [t["r"] for t in T[b]], ref[b]), NAMES[b], 3) for b in NAMES}
    groups = [("Price data", [guard(lambda: c_fresh(now), "data age"), guard(c_gaps, "missing bars"), guard(c_1m5m, "1-minute bars")]),
              ("Rules", [need(base) or guard(lambda: c_settings(base), "settings"), need(T, base) or guard(lambda: c_past(T, base), "old trades"),
                         need(T) or guard(lambda: c_rate(T, ref), "number of trades")]),
              ("ATLAS", f["atlas"]), ("Zlarior (LIT)", f["lit"]),
              ("Market + safety", [guard(c_market, "market range"), need(base) or guard(lambda: c_pause(base, now), "pause"), guard(lambda: c_pages(now), "page age")])]
    lines = []
    since = {} if broken(T) else {NAMES[b]: [t["r"] for t in T[b] if t["day"] > TESTED[1]] for b in NAMES}
    for nm, cs in groups:
        w = max(cs, key=lambda c: RANK[c["level"]])
        gaps = [c for c in cs if c["level"] == "NOT CHECKED" and c is not w]
        lines.append({"name": nm, "level": w["level"], "text": w["text"] + ("; " + "; ".join(c["text"] for c in gaps) if gaps else "")
                      + (f". Since the tests ended (Oct 16): {len(since[nm])} trades, {money(sum(since[nm]))}" if since.get(nm) else ""), "checks": cs})
    return {"made": now.strftime("%Y-%m-%d %H:%M ET"), "seconds": round(time.time() - t0, 1), "lines": lines}


def show(out, full=False):
    for x in out["lines"]:
        print(f"{x['level']:<12}{x['name']}: {x['text']}.")
        if full:
            for c in x["checks"]:
                print(f"    {c['level']:<12}{c['text']}")


def code(out):
    lv = {x["level"] for x in out["lines"]}
    return 2 if "RED" in lv else 1 if "AMBER" in lv else 3 if "NOT CHECKED" in lv else 0


def rebase():
    T = rerun()
    par = T["info"]["parity"].values()
    s = settings()
    if s["lit"] != s["lit_copy"]:
        sys.exit("The two LIT settings files do not agree: fix that first")
    doc = {"what": "what tools/nightly_strategy.py compares with; rebuilt only after an approved settings change", "settings": {k: s[k] for k in ("lit", "atlas")},
           "lit_past": digest(past(T["lit"])), "atlas_known_diff": sum(max(v["stored"], v["replay"]) - v["same"] for v in par), "pause_until": "2027-01-05"}
    json.dump(doc, open(BASE, "w", encoding="utf-8"), indent=1)


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if "--rebase" in a:
        rebase(); print("saved"); return 0
    out = run()
    if "--json" in a:
        print(json.dumps(out, indent=1))
    else:
        show(out, "--all" in a)
    return code(out)


if __name__ == "__main__":
    sys.exit(main())
