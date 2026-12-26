"""The session-table experiment: "on days like THIS, is THAT different?" Same spec and random numbers as the browser engine.

spec   {id, q, where:[{f,op,v}], outcome:{f,stat:"mean"|"median"|"prob",op?,v?}, by?, from?, to?}
result {n, base:{n,val}, val, diff, ci:[lo,hi], p, years:[{y,n,val}], verdict, by?}
Base = every session in the dates with the outcome and all condition columns present. diff = val - base.val.
ci  = 2,000 bootstrap draws of the chosen days, one mulberry32(7) stream, index floor(u*n), sorted, items 50 and 1949.
p   = 2,000 shuffles, one mulberry32(7) stream: every base row gets a u, the n smallest are the fake days; (1 + #|fake| >= |real|) / 2001."""
from __future__ import annotations

import math
import os
from statistics import NormalDist

import numpy as np

from . import table as T

_N = NormalDist()
DRAWS = 2000 if not os.environ.get("DEEPFIELD_LUCK") else 400          # luck worlds only need p to two digits
OPS = {">": np.greater, "<": np.less, ">=": np.greater_equal, "<=": np.less_equal, "==": np.equal}


def mulberry32(seed: int, n: int) -> np.ndarray:
    """the first n numbers of JS mulberry32(seed) (its state is a plain counter, so it vectorises)."""
    M = np.uint64(0xFFFFFFFF)
    a = (np.uint64(seed) + np.uint64(0x6D2B79F5) * np.arange(1, n + 1, dtype=np.uint64)) & M
    t = ((a ^ (a >> np.uint64(15))) * (a | np.uint64(1))) & M
    t = t ^ ((t + (((t ^ (t >> np.uint64(7))) * (t | np.uint64(61))) & M)) & M)
    return ((t ^ (t >> np.uint64(14))) & M).astype(float) / 4294967296.0


def mask(cols, where, n):
    m = np.ones(n, bool)
    ok = np.ones(n, bool)
    for w in where:
        v = cols.get(w["f"])
        if v is None:                                             # a column from another lane that is not here now: no day qualifies
            return np.zeros(n, bool), np.zeros(n, bool)
        ok &= np.isfinite(v)
        with np.errstate(invalid="ignore"):
            m &= np.isin(v, w["v"]) if w["op"] == "in" else OPS[w["op"]](v, w["v"])
    return m & ok, ok


def _stat(x, how):
    return float(np.median(x)) if how == "median" else float(np.mean(x))


def run(spec: dict, cols=None, iso=None) -> dict:
    if cols is None:
        t = T.load()
        cols, iso = t.cols, t.iso
    o = spec["outcome"]
    y = cols[o["f"]]
    m, ok = mask(cols, spec["where"], len(y))
    scope = ok & np.isfinite(y) & (iso >= spec.get("from", "0")) & (iso <= spec.get("to", "9"))
    x = y[scope]
    if o["stat"] == "prob":
        x = OPS[o["op"]](x, o["v"]).astype(float)
    pick = m[scope]
    yrs = np.array([d[:4] for d in iso[scope]])
    a = x[pick]
    n, N = len(a), len(x)
    if n == 0 or N == 0:
        return {"n": n, "base": {"n": N, "val": None}, "val": None, "diff": None, "ci": [None, None], "p": None, "years": [], "verdict": "too few"}
    how = o["stat"]
    val, base = _stat(a, how), _stat(x, how)
    diff = val - base
    f = np.median if how == "median" else np.mean
    u = mulberry32(7, DRAWS * n).reshape(DRAWS, n)
    bs = np.sort(f(a[(u * n).astype(int)], axis=1))
    lo, hi = float(bs[DRAWS // 40]), float(bs[DRAWS - DRAWS // 40 - 1])
    if n < N:
        u = mulberry32(7, DRAWS * N).reshape(DRAWS, N)
        fake = f(x[np.argpartition(u, n - 1, axis=1)[:, :n]], axis=1) - base
        p = float((1 + (np.abs(fake) >= abs(diff) - 1e-12).sum()) / (DRAWS + 1))
    else:
        p = 1.0
    years = [{"y": int(k), "n": int((yrs[pick] == k).sum()), "val": round(_stat(a[yrs[pick] == k], how), 4)} for k in sorted(set(yrs[pick]))]
    r = {"n": n, "base": {"n": N, "val": round(base, 4)}, "val": round(val, 4), "diff": round(diff, 4), "ci": [round(lo, 4), round(hi, 4)],
         "p": round(p, 5), "years": years}
    r["verdict"] = verdict(r)
    if spec.get("by"):
        g = cols[spec["by"]][scope]
        r["by"] = [{"k": float(k), "n": int((pick & (g == k)).sum()), "val": round(_stat(x[pick & (g == k)], how), 4)}
                   for k in np.unique(g[np.isfinite(g)])[:12] if (pick & (g == k)).any()]
    return r


def verdict(r) -> str:
    if r["n"] < 40 or r["base"]["n"] - r["n"] < 40:
        return "too few"
    if r["p"] >= 0.05:
        return "no edge"
    good = [y for y in r["years"] if y["n"] >= 8]
    same = sum((y["val"] - r["base"]["val"]) * r["diff"] > 0 for y in good)
    return "holds up" if r["p"] < 0.01 and good and same / len(good) >= 0.75 else "weak"


def fine_p(spec) -> float:
    """p for the multiple-test count: 2,000 shuffles stop at 0.0005, so below 0.003 the exact shuffle mean and spread
    (sampling without replacement) with a normal tail is used. Means and probabilities only."""
    t = T.load()
    r = run(spec)
    if r["p"] is None or r["p"] > 0.003 or spec["outcome"]["stat"] == "median":
        return r["p"] if r["p"] is not None else 1.0
    y = t.cols[spec["outcome"]["f"]]
    _, ok = mask(t.cols, spec["where"], len(y))
    x = y[ok & np.isfinite(y) & (t.iso >= spec.get("from", "0")) & (t.iso <= spec.get("to", "9"))]
    if spec["outcome"]["stat"] == "prob":
        x = OPS[spec["outcome"]["op"]](x, spec["outcome"]["v"]).astype(float)
    N, n = len(x), r["n"]
    se = x.std(ddof=1) * math.sqrt((1 / n) * (1 - n / N))
    return max(2 * _N.cdf(-abs(r["diff"]) / se), 1e-15)


def shift_p(spec) -> float:
    """correlated days: slide the whole on/off pattern of the condition along the calendar instead of shuffling single days."""
    t = T.load()
    y = t.cols[spec["outcome"]["f"]]
    m, ok = mask(t.cols, spec["where"], len(y))
    sc = ok & np.isfinite(y) & (t.iso >= spec.get("from", "0")) & (t.iso <= spec.get("to", "9"))
    x, m = y[sc], m[sc].astype(float)
    if spec["outcome"]["stat"] == "prob":
        x = OPS[spec["outcome"]["op"]](x, spec["outcome"]["v"]).astype(float)
    N, n = len(x), m.sum()
    c = np.fft.irfft(np.fft.rfft(x) * np.conj(np.fft.rfft(m)), N) / n - x.mean()
    k = c[10:N - 10]
    return float((1 + (np.abs(k) >= abs(c[0]) - 1e-9).sum()) / (len(k) + 1))
