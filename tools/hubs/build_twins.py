"""Build the TWINS hub: tools/web_public/nq/hubs/twins.json (Market Brain hub contract, <= 40 KB, no ids).

    python -X utf8 tools/hubs/build_twins.py          (also importable: build(asof=None) -> dict)

"I've seen this setup before": the latest LIT and ATLAS backtest signal, the 30 most similar past trades of the same bot
(only trades closed before it), and the honest walk-forward score of that memory. Read-only; deterministic for the same
data (asof aside). The study behind it: research/twins-2026-12-02/ (PLAN.md written before the numbers, RESULT.md).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.hubs import twins as TW  # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "twins.json")
STUDY = os.path.join(ROOT, "research", "twins-2026-12-02", "result.json")
ET = ZoneInfo("America/New_York")
SPANS = {"2021-25": ("2021-01-01", "2025-12-31"), "Jan-Jun 2026": ("2026-01-01", "2026-06-30"),
         "Jul-Nov 2026": ("2026-07-01", "2026-12-31")}
USD = 500.0


def _rank(a):
    a = np.asarray(a, dtype=float)
    _, inv, cnt = np.unique(a, return_inverse=True, return_counts=True)
    o = np.argsort(a, kind="stable"); r = np.empty(len(a)); r[o] = np.arange(len(a))
    s = np.zeros(len(cnt)); np.add.at(s, inv, r)
    return (s / cnt)[inv]


def spearman(x, y):
    if len(x) < 3:
        return float("nan")
    return float(np.corrcoef(_rank(x), _rank(y))[0, 1])


def call_right(row):
    """The analog call 'better / worse than a typical trade of this bot' vs what the trade did."""
    return (row["er"] > row["base"]) == (row["R"] > row["base"])


def _hm(t):
    return dt.datetime.fromtimestamp(int(t), ET).strftime("%a %b %d %H:%M ET")


def _signal_items(bot, t, tw):
    s = tw["summary"]
    side = "long" if t["dir"] > 0 else "short"
    mem = f" {t['member']}" if bot == "ATLAS" else ""
    what = f"{_hm(t['entry_t'])} {side}{mem} @ {t['entry']:.2f}, stop {abs(t['entry'] - t['stop']):.2f} pts"
    res = f"it ended {t['exit_kind'].lower()} {t['R']:+.2f}R"
    mae, mfe = s["mae_r_q"], s["mfe_r_q"]
    out = [{"k": f"{bot} latest signal", "v": what, "why": f"backtest = live rules; {res}"},
           {"k": f"{bot} twins say", "v": f"{round(100 * s['win'])}% win, {s['mean_r']:+.2f}R avg, {round(100 * s['target'])}% target",
            "why": f"{s['n']} closest of {tw['pool']} past {bot} trades; typical {bot} trade {s['base_mean_r']:+.2f}R"},
           {"k": f"{bot} twins path", "v": f"heat {mae[1]:.2f}R (mid), best {mfe[1]:.2f}R (mid)",
            "why": (f"target ~{int(s['min_to_target'])} min, stop ~{int(s['min_to_stop'])} min"
                    if s.get("min_to_target") and s.get("min_to_stop") else "time to exit too thin to say")}]
    return out


def build(asof=None) -> dict:
    now = asof or dt.datetime.now(ET).replace(microsecond=0).isoformat()
    mem = TW.memory()
    study = json.load(open(STUDY, encoding="utf-8")) if os.path.exists(STUDY) else {}
    today, stats, latest = [], [], {}
    hits = tries = naive = 0
    for bot in ("LIT", "ATLAS"):
        T = [t for t in mem if t["bot"] == bot]
        t = T[-1]
        tw = TW.twins_for(t, mem=mem)
        if tw.get("ok"):
            today += _signal_items(bot, t, tw)
            latest[bot] = {"day": t["day"], "sentence": tw["sentence"], "twin_days": tw["summary"]["days"]}
        rows = TW.walk_forward(bot, mem=mem)
        for sp, (a, b) in SPANS.items():
            R_ = [r for r in rows if a <= r["day"] <= b]
            if not R_:
                continue
            rho = spearman([r["er"] for r in R_], [r["R"] for r in R_])
            p = (study.get("holm") or {}).get(f"{bot} {sp}")
            stats.append({"k": f"{bot} {sp}: does twin R rank trades?",
                          "v": f"rank corr {rho:+.2f}" + (f" (Holm p {p:.2f})" if p is not None else ""), "n": len(R_)})
            if sp != "2021-25":
                hits += sum(call_right(r) for r in R_)
                naive += sum(r["R"] <= r["base"] for r in R_)
                tries += len(R_)
        oos = [r for r in rows if r["day"] >= "2026-01-01"]
        ok = sum(call_right(r) for r in oos)
        stats.append({"k": f"{bot} 2026 better/worse calls right", "v": f"{ok} of {len(oos)} ({round(100 * ok / max(1, len(oos)))}%)",
                      "n": len(oos)})
    verdict = study.get("verdict") or {}
    ranks = any(v == "RANKS" for v in verdict.values())
    head = ("The bot's memory finds the past trades most like today's, but it does NOT pick winners: in honest walk-forward "
            "tests the twins' average did not rank LIT or ATLAS trades, so read it as context, never as a reason to skip or size.")
    if ranks:
        head = "The bot's memory ranks trades out-of-sample for " + ", ".join(k for k, v in verdict.items() if v == "RANKS") + \
               " (see the score); still research only, nothing live changes."
    today.append({"k": "How to use it", "v": "context only",
                  "why": "twin stats did not beat 'every trade is a typical trade' (2021-26, costs in)"})
    rec = {"id": "twins", "title": "Twins: I've seen this before", "asof": now, "headline": head,
           "today": today, "stats": stats,
           "score": {"hits": int(hits), "tries": int(tries),
                     "what": ("2026 walk-forward: twins said 'better' or 'worse than a typical trade of this bot'; right this "
                              f"often. Naive 'always worse than typical' (most trades end below the average, a few big "
                              f"winners lift it) was right {naive} of {tries}. Only trades closed before each call were used."),
                     "naive_hits": int(naive)},
           "latest": latest,
           "verdict": verdict or {"LIT": "unknown", "ATLAS": "unknown"},
           "src": "tools/hubs/build_twins.py",
           "method": ("k=30 nearest past trades of the same bot (exited before entry), 17 entry-time features z-scored on the "
                      "past pool; study research/twins-2026-12-02 (plan written before results).")}
    return rec


def write(rec, path=OUT):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s = json.dumps(rec, ensure_ascii=False, separators=(",", ":"))
    assert len(s.encode("utf-8")) <= 40_000, "twins hub over 40 KB"
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(s)
    os.replace(tmp, path)
    return path


def main():
    rec = build()
    p = write(rec)
    print(f"twins hub -> {os.path.relpath(p, ROOT)} ({os.path.getsize(p)} bytes): {rec['headline'][:90]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
