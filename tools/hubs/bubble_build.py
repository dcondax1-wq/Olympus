"""Data hub "bubble" (wave 12-26, d-fear): the Nasdaq against company profits and the economy, every quarter since 1971, next to 2000.

    python -X utf8 tools/hubs/bubble_build.py            # FRED, 5 requests -> tools/web_public/nq/hubs/bubble.json
    python -X utf8 tools/hubs/bubble_build.py --offline  # keeps the last good file

skin = Nasdaq Composite at the quarter's last close divided by US GDP; core = after-tax company profits divided by GDP. Both are set to 1.00 at the
average of 1971-2026, so skin / core = the price paid for a unit of profit against its own average.
mult = value of all US nonfinancial company shares (Fed Z.1, NCBEILQ027S) divided by a year of after-tax profits: a rough whole-market price tag."""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fear_core as F  # noqa: E402


def make(comp, gdp, cp, eq, y10) -> dict:
    q = lambda s: s.groupby(s.index.to_period("Q")).last()
    n, g, p, e, y = q(comp), q(gdp), q(cp), q(eq), q(y10); per = [k for k in n.index if k in g.index and k in p.index and k >= pd.Period("1971Q1")]
    cur = n.index[-1]; live = cur not in per                               # today's close against the newest published quarter of GDP and profits
    N = np.array([n[k] for k in per] + ([n[cur]] if live else [])); G = np.array([g[k] for k in per] + ([g[per[-1]]] if live else [])); P = np.array([p[k] for k in per] + ([p[per[-1]]] if live else []))
    lab = [str(k) for k in per] + ([str(cur)] if live else []); E = np.array([e.get(k, np.nan) for k in per] + ([np.nan] if live else [])) / 1000
    sk, co = N / G, P / G; sk, co = sk / sk.mean(), co / co.mean(); ratio = sk / co; mult = E / P
    r = {k: np.r_[N[k:] / N[:-k] - 1, np.full(k, np.nan)] for k in (4, 40)}; full = len(per)
    ranks = lambda a: pd.Series(a).rank().to_numpy()
    def link(k):
        m = np.isfinite(r[k][:full]); a, b = ratio[:full][m], r[k][:full][m]; return {"rank_corr": round(float(np.corrcoef(ranks(a), ranks(b))[0, 1]), 2), "n": int(m.sum()), "separate": int(m.sum() // k)}
    top = lambda k, hi: (lambda m: {"avg": round(100 * float(np.nanmean(r[k][:full][m]))), "up": round(100 * float((r[k][:full][m & np.isfinite(r[k][:full])] > 0).mean())), "n": int((m & np.isfinite(r[k][:full])).sum())})(ratio[:full] >= np.quantile(ratio[:full], .75) if hi else ratio[:full] < np.quantile(ratio[:full], .25))
    pk = int(np.argmax(np.where([x < "2002" for x in lab], ratio, 0))); at = lambda i: {"q": lab[i], "nasdaq": round(float(N[i]), 1), "skin": round(float(sk[i]), 3), "core": round(float(co[i]), 3), "ratio": round(float(ratio[i]), 3),
          "mult": round(float(mult[i]), 1) if np.isfinite(mult[i]) else None, "y10": round(float(y.get(pd.Period(lab[i], "Q"), np.nan)), 2), "profit_gdp": round(100 * float(P[i] / G[i]), 1)}
    o = {"id": "bubble", "v": 1, "built": F.now(), "asof": str(comp.index[-1].date()), "gdp_q": lab[full - 1], "source": "FRED: NASDAQCOM, GDP, CP, NCBEILQ027S, DGS10", "now": at(len(N) - 1), "then": at(pk), "last_full": at(full - 1),
         "rank_pct": round(100 * float((ratio < ratio[-1]).mean())), "skin_vs_then": round(float(sk[-1] / sk[pk]), 2), "ratio_vs_then": round(float(ratio[-1] / ratio[pk]), 2),
         "after": {"y1": link(4), "y10": link(40), "high_y1": top(4, True), "low_y1": top(4, False), "high_y10": top(40, True), "low_y10": top(40, False), "all_y1": round(100 * float(np.nanmean(r[4]))), "all_y1_up": round(100 * float((r[4][np.isfinite(r[4])] > 0).mean())), "all_y10": round(100 * float(np.nanmean(r[40])))},
         "q": lab, "skin": [round(float(z), 3) for z in sk], "core": [round(float(z), 3) for z in co], "nasdaq": [round(float(z), 1) for z in N], "mult": [round(float(z), 1) if np.isfinite(z) else None for z in mult]}
    m = [z for z in o["mult"] if z]; o["mult_now"], o["mult_avg"], o["mult_max"] = m[-1], round(float(np.mean(m)), 1), max(m); o["mult_max_q"] = lab[o["mult"].index(max(m))]
    c = comp[comp.index >= "1999-01-01"]; t = c[:"2001"].idxmax(); lo = c[t:"2004"].idxmin(); back = c[c.index > lo]; back = back[back > c[t]].index[0]
    o["crash"] = {"top": str(t.date()), "top_v": round(float(c[t]), 1), "low": str(lo.date()), "fall": round(100 * float(c[lo] / c[t] - 1)), "back": str(back.date())}
    since = [z for z in lab if z < o["then"]["q"]]; first = next(z for z, a in zip(lab, ratio) if a >= ratio[-1]); i = lab.index(first)
    o["same_price"] = {"q": first, "nasdaq": round(float(N[i])), "to_top": round(100 * float(c[t] / N[i] - 1)), "to_low": round(100 * float(c[lo] / N[i] - 1)), "quarters_before": len(since) - i}
    o["what_if"] = {"at_2000": round(float(N[-1] * ratio[pk] / ratio[-1])), "at_avg": round(float(N[-1] / ratio[-1]))}
    return o


def build() -> dict:
    return make(*(F.fred(s) for s in ("NASDAQCOM", "GDP", "CP", "NCBEILQ027S", "DGS10")))


if __name__ == "__main__":
    raise SystemExit(F.run("bubble", build))
