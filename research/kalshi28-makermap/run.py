"""python run.py DIR  -> the table of PREREG.md + results.json"""
import sys, os, json, collections, numpy as np, datetime as D
d = sys.argv[1]; M, S = json.load(open(d + "/markets.json")), json.load(open(d + "/series.json")); rng = np.random.default_rng(28); T = lambda s: D.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() if s else None
SK = collections.Counter(); R = []


def group(t, ts, m):
    s = t.split("-")[0]; cat, fee, title = (S.get(s) or [None] * 3); tl = (title or "").lower(); c = cat or "none"
    if c == "Crypto": return "coins 15-minute" if s.endswith("15M") else "coins hourly / daily / other"
    if any(k in s for k in ("GOLD", "SILVER", "XAU", "XAG", "COPPER", "PLAT", "WTI", "BRENT", "NATGAS", "OIL")): return "metals and oil"
    if any(k in s for k in ("INX", "NASDAQ", "DJI", "RUT", "SPX")): return "stock index"
    if c == "Climate and Weather": return "weather"
    if c == "Mentions" or "mention" in tl or "say" in tl.split(): return "mentions"
    if c == "Sports":
        e = T(m[5]); return "sports, one group" if not e else ("sports, before (3 h+ to the end)" if e - ts > 3 * 3600 else "sports, last 3 hours")
    return {"Economics": "economics", "Financials": "economics", "Politics": "politics", "Elections": "politics", "Entertainment": "entertainment"}.get(c, "the rest")


for l in open(d + "/trades.csv"):
    w, t, tm, p, n, ty = l.rstrip("\n").split(",")
    if not t: continue
    m = M.get(t)
    if not m: SK["market not found (Kalshi archived it)"] += 1; continue
    if m[0] not in ("yes", "no"): SK["still open / no yes-no result"] += 1; continue
    ts, p, n = T(tm), float(p), min(float(n), 100.0); ty = ty == "1"; res = m[0] == "yes"; fee = (S.get(t.split("-")[0]) or [0, ""])[1] or ""
    px = 1 - p if ty else p; g = ((not res) if ty else res) - px; mk = .0175 * p * (1 - p) if "maker" in fee else 0.0; R.append((group(t, ts, m), m[1], int(ts // 86400), px, g - mk, n, t.split("-")[0]))
print("trades used", len(R), dict(SK)); days = sorted({r[2] for r in R}); cut = days[len(days) // 2]; G = collections.defaultdict(list); [G[(r[0], b)].append(r) for r in R for b in ("all", "1-20c" if r[3] <= .20 else "20-80c" if r[3] < .80 else "80-99c")]


def stat(rows, N=4000):
    e, i = np.unique([r[1] for r in rows], return_inverse=True); g, n = np.array([r[4] for r in rows]), np.array([r[5] for r in rows]); a, b = np.bincount(i, g * n, len(e)), np.bincount(i, n, len(e)); out = []
    for k in range(0, N, 500): j = rng.integers(0, len(e), (500, len(e))); out.append(a[j].sum(1) / b[j].sum(1))
    v = np.concatenate(out); return len(rows), len(e), 100 * a.sum() / b.sum(), 100 * np.percentile(v, 5), 100 * np.percentile(v, 95), float((v <= 0).mean())


big = [k for k in G if len(G[k]) >= 500]; bar = .05 / len(big); print("groups with 500+ trades", len(big), "bar p <", round(bar, 5), "| second half starts", D.date.fromordinal(D.date(1970, 1, 1).toordinal() + cut)); out = {}
for k in sorted(big):
    a, b = [r for r in G[k] if r[2] < cut], [r for r in G[k] if r[2] >= cut]
    if min(len(a), len(b)) < 50: continue
    x, y = stat(a), stat(b); ok = bool(x[2] > 0 and y[2] > 0 and y[5] < bar and min(x[1], y[1]) >= 60); out["|".join(k)] = [x, y, ok]; print(f"{k[0]:33} {k[1]:7} first {x[2]:+6.2f}c ({x[1]} events) | second {y[2]:+6.2f}c ({y[3]:+.1f} to {y[4]:+.1f}) p {y[5]:.4f}, {y[1]} events, {y[0]} trades {'<<< PASS' if ok else ''}")
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w"), indent=0, default=float)
