"""Hub `edge` (team Market Brain, 2026-12-02): today's setup-quality read for LIT and ATLAS + its honest out-of-sample record.
Read only; futures data only; deterministic; no ids. Writes tools/web_public/nq/hubs/edge.json (<= 40 KB).

    python -X utf8 tools/hubs/build_edge.py            (--asof 2026-11-25T08:00 for a past read; --print)
    from tools.hubs.build_edge import build; build(asof=None) -> dict

Model = research/edge-context-2026-12-02 (pre-registered DESIGN.md): an L2 logistic P(win, R > 0.25) from 12 context facts
known at the entry, refit here on every stored trade that ended before the session. Status comes from that study's verdict:
"proven" only if a rule passed (Holm); otherwise "watch only".
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.hubs import grade_edge as G  # noqa: E402

RES = os.path.join(ROOT, "research", "edge-context-2026-12-02")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "edge.json")
BOTS = ("LIT", "ATLAS")


def _session_day(ts):
    e = dt.datetime.fromtimestamp(int(ts), G.ctx().ET)
    d = e.date() + (dt.timedelta(days=1) if e.hour >= 17 else dt.timedelta(0))
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d.isoformat()


def _load(name):
    with open(os.path.join(RES, name), encoding="utf-8") as fh:
        return json.load(fh)


def _fmt_pct(x):
    return f"{100.0 * x:.0f}%"


def quality(bot, day, t_now, px, C):
    """Fit on trades that ended before `day`; P(win) for a long and a short at the bot's usual hour and target size."""
    T = _load(f"train_{bot.lower()}.json")
    rows = [r for r in T["rows"] if r["xd"] < day]
    Xm = np.array([r["x"] for r in rows], float)
    y = np.array([r["y"] for r in rows], float)
    m = C.fit(Xm, y)
    pin = C.predict(m, Xm)
    lo, hi = float(np.quantile(pin, 0.25)), float(np.quantile(pin, 0.75))
    recent = rows[-60:]
    mod = int(np.median([r["mod"] for r in recent]))
    td = float(np.median([r["td"] for r in recent]))
    out = {"base": float(y.mean()), "lo": lo, "hi": hi, "n": len(rows), "mod": mod, "td": td}
    for side, dr in (("long", 1), ("short", -1)):
        f = C.feats(t_now, dr, px, px + dr * td, day)
        if f is None:
            out[side] = None
            continue
        f["ldn"] = int(mod < 480 or mod >= 1080)
        f["pm"] = int(720 <= mod < 1080)
        p = float(C.predict(m, C.X(f)[None, :])[0])
        out[side] = {"p": p, "tier": "low" if p < lo else "high" if p > hi else "normal", "bias": f["bias"],
                     "room_x": round(f["room_pts"] / td, 2)}
    return out


def build(asof=None):
    C = G.ctx()
    D = C._load()
    if asof is None:
        t_now = int(D["t"][-1]) + 300
    else:
        a = dt.datetime.fromisoformat(str(asof))
        if a.tzinfo is None:
            a = a.replace(tzinfo=C.ET)
        t_now = int(a.timestamp())
    k = int(np.searchsorted(D["t"], t_now - 300, side="right"))
    px = float(D["c"][k - 1])
    day = _session_day(D["t"][k - 1] + 300 if asof is None else t_now)
    V = _load("verdict.json")
    rows = V["rows"]
    n_rules = sum(1 for r in rows.values() if r["rule"] != "live")
    n_pass = sum(1 for r in rows.values() if r.get("verdict") == "PASS")
    status = "proven" if n_pass else "watch only"
    Q = {b: quality(b, day, t_now, px, C) for b in BOTS}
    b = G.bias_at(day, t_cut=min(t_now, G._ts(day, 9, 30))) or {}
    if not b:                                   # before the session opens: prior close location only
        r = C.daily_prior(day)
        if r is not None:
            rg = float(r["high"] - r["low"]) or 1.0
            clv = (float(r["close"]) - float(r["low"])) / rg
            cl = 1 if clv >= 0.7 else -1 if clv <= 0.3 else 0
            b = {"cl": cl, "inv": 0, "score": cl, "atr": float(r["atr14"])}
    today = []
    for bot in BOTS:
        q = Q[bot]
        hh = f"{q['mod'] // 60:02d}:{q['mod'] % 60:02d} ET"
        for side in ("long", "short"):
            x = q[side]
            if not x:
                continue
            today.append({"k": f"{bot} {side} quality", "v": f"{_fmt_pct(x['p'])} win chance ({x['tier']})",
                          "why": f"typical {bot} setup near {hh}, target {q['td']:.0f} pts; bot average {_fmt_pct(q['base'])}; "
                                 f"bias {x['bias']:+d}, room {x['room_x']}x target. {status}: do not change size on this"})
    if b:
        sc = b["score"]
        word = "up" if sc > 0 else "down" if sc < 0 else "no lean"
        today.append({"k": "Higher-timeframe lean", "v": f"{word} ({sc:+d})",
                      "why": f"prior close location {b['cl']:+d} + overnight inventory {b['inv']:+d}; graded below vs 'always up'"})
        today.append({"k": "Expected range", "v": f"{b['atr']:.0f} pts",
                      "why": "average of the last 14 sessions; the room rule uses session extreme +/- this"})
    # out-of-sample record
    stats = []
    hits = tries = 0
    for bot in BOTS:
        cal = V["calib"][bot]
        for sp in ("2022-25", "2026"):
            c = cal.get(sp)
            if not c:
                continue
            t = {x["t"]: x for x in c["terciles"]}
            stats.append({"k": f"{bot} model {sp} (walk-forward)",
                          "v": f"AUC {c['auc']:.2f}; top third won {_fmt_pct(t['high']['hit'])} vs bottom {_fmt_pct(t['low']['hit'])} "
                               f"(all {_fmt_pct(c['win'])}); Brier {c['brier']:.3f} vs {c['brier_base']:.3f} naive",
                          "n": c["n"]})
        ca = cal.get("all")
        if ca:
            th = [x for x in ca["terciles"] if x["t"] == "high"][0]
            tries += th["n"]
            hits += int(round(th["hit"] * th["n"]))
    lit0, at0 = rows["L-live"], rows["A-live"]
    best = sorted((r for r in rows.values() if r["rule"] != "live"),
                  key=lambda r: -(r["pm"]["H2"] - (lit0 if r["bot"] == "LIT" else at0)["pm"]["H2"]))[0]
    stats.append({"k": "Context rules tested (pre-registered, Holm)", "v": f"{n_pass} of {n_rules} pass", "n": n_rules})
    stats.append({"k": "LIT live $/month (Jan-Jun / Jul-Nov / 2021-25)",
                  "v": f"${lit0['pm']['H1']:,} / ${lit0['pm']['H2']:,} / ${lit0['pm']['2021-25']:,}", "n": V["calib"]["LIT"]["all"]["n"]})
    stats.append({"k": "ATLAS live $/month at $500 (Jan-Jun / Jul-Nov / 2021-25)",
                  "v": f"${at0['pm']['H1']:,} / ${at0['pm']['H2']:,} / ${at0['pm']['2021-25']:,}", "n": V["calib"]["ATLAS"]["all"]["n"]})
    stats.append({"k": f"Closest rule ({best['bot']} {best['rule']})",
                  "v": f"${best['pm']['H1']:,} / ${best['pm']['H2']:,} / ${best['pm']['2021-25']:,} a month: "
                       f"{'; '.join(best['why'][:2])}", "n": n_rules})
    last = [d for d in sorted({C._load()["dates"][i] for i in range(len(C._load()["dates"]))}) if d < day][-250:]
    tr = G.track(last)
    if tr["called"]:
        stats.append({"k": "Lean called the 09:30-16:00 direction",
                      "v": f"{_fmt_pct(tr['hits'] / tr['called'])} vs {_fmt_pct(tr['always_up_hits'] / tr['called'])} for 'always up'",
                      "n": tr["called"]})
        stats.append({"k": "Session range inside 0.6-1.4x expected", "v": _fmt_pct(tr["range_inside"] / tr["sessions"]),
                      "n": tr["sessions"]})
    levels = []
    if b.get("sess_hi") is not None:
        levels = [{"price": round(b["sess_lo"] + b["atr"], 2), "name": "Expected high if the session low holds", "kind": "range"},
                  {"price": round(b["sess_hi"] - b["atr"], 2), "name": "Expected low if the session high holds", "kind": "range"}]
    tiers = [(bot, side, Q[bot][side]) for bot in BOTS for side in ("long", "short") if Q[bot].get(side)]
    odd = [f"{bot} {side}s {x['tier']} ({_fmt_pct(x['p'])} vs {_fmt_pct(Q[bot]['base'])} usual)" for bot, side, x in tiers if x["tier"] != "normal"]
    lean = ("; ".join(odd) + " today") if odd else "every setup scores in the normal band today"
    ca = V["calib"]["ATLAS"]["all"]["terciles"]
    ratio = ca[2]["hit"] / ca[0]["hit"] if ca[0]["hit"] else 0
    headline = (f"Context ranks setups (ATLAS top-third trades won {ratio:.1f}x as often as the bottom third, out of sample) but no "
                f"skip or size rule made more money: {n_pass} of {n_rules} passed, so this is {status}; {lean}.")
    asof_s = dt.datetime.fromtimestamp(t_now, C.ET).isoformat(timespec="minutes")
    return {"id": "edge", "title": "Edge: does context make money?", "asof": asof_s, "headline": headline,
            "status": status, "session": day, "today": today, "stats": stats,
            "score": {"hits": hits, "tries": tries,
                      "what": "walk-forward, out-of-sample: wins among trades the model put in its top third (LIT + ATLAS 2022-26); "
                              f"all trades won {_fmt_pct((V['calib']['LIT']['all']['win'] * V['calib']['LIT']['all']['n'] + V['calib']['ATLAS']['all']['win'] * V['calib']['ATLAS']['all']['n']) / (V['calib']['LIT']['all']['n'] + V['calib']['ATLAS']['all']['n']))}"},
            "levels": levels, "src": "tools/hubs/build_edge.py",
            "method": "walk-forward L2 logistic on 12 pre-trade context facts; rules pre-registered in research/edge-context-2026-12-02"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--asof")
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args(argv)
    h = build(a.asof)
    s = json.dumps(h, indent=1, ensure_ascii=False)
    assert len(s.encode()) <= 40_000, len(s)
    if a.print:
        print(s)
    else:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write(s + "\n")
        print(f"edge hub -> {OUT} ({len(s)} bytes): {h['headline']}")


if __name__ == "__main__":
    main()
