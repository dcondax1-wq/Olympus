"""The move detective's counts, from recorded bars only (READ ONLY: data/NQ_5m.csv, data/NQ_1m.csv). Writes history.js (window.DETECT_DATA).

    python3 -I build_history.py

A "slot" is one 5-minute candle of a session, 0 = 6:00 PM, 188 = 9:40 AM, 263 = 3:55 PM. Everything about a recorded day uses only sessions before it.
med    the middle (median) high-minus-low of that slot over the last 60 sessions that have it          rank   how many of those 60 were smaller
vrank  how many of the last 20 sessions traded fewer MNQ contracts in that slot (all 20 are on the same feed, data/SEAMS.md)    vmed their middle
lv     levels closed across by the candle itself, counted here to check the page against                lrank  share of candles within 30 minutes
       of this time, since 2021, that closed across fewer levels
crank  share of those candles that closed nearer the end they were heading for (small = this one gave little back)
cn     how many candles stand behind crank            l0     share of candles within 30 minutes of this time that closed across no level at all (for a level the count does not know, last week's)
pk     share of those candles without a poke (a wick past a level, open and close on the old side)
mrank  share of candles within 30 minutes of this time (1-minute bars, since Dec 28, 2025) whose strongest minute made a smaller part of the move; mn = how many
v20    the 20 volumes behind vrank, oldest first, then this candle's own, each as two base-36 digits of the largest of the 21 (= 1295)
soak   every New York candle recorded so far whose push was soaked up (one side 5% heavier, price 12 points or more the other way), as [day, slot]
like   [n, same]: candles since 2021 within 30 minutes of this clock time, same direction, same size class, closing across a level or not as this
       one did; same = price was further the same way 30 minutes after the candle closed (close against close)
reach  how far price travelled (high minus low) in the 30 minutes after candles like it, as a multiple of the usual for that clock time (the middle case)
base   [n, higher, lower]: every candle within 30 minutes of this clock time
floors share of 5-minute candles since Dec 28, 2025 with which 0, 1, 2 or 3 of the other floors agree: close against the close 1 hour earlier, against the
       close 15 minutes earlier, and the last minute (open to close). The shared candle reader's rule
nq     Dec 22 and 23, 9:30 AM on: NQ's own candle from the recording that also counted bought and sold (src/strip_*.json); the chart's bars are the
       micro contract and differ by a point or less"""
import json, os, warnings
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = "/home/user/olympus/data/"
DAYS = ["2026-11-20", "2026-11-25", "2026-12-22", "2026-12-23"]
NS = 276
SL = lambda h, m=0: ((h + 6) % 24 * 60 + m) // 5
def load(f):
    d = pd.read_csv(DATA + f).drop_duplicates("time").sort_values("time")
    w = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None); d["w"] = w; s = w + pd.Timedelta(hours=6)
    d["day"], d["rel"] = s.dt.strftime("%Y-%m-%d"), s.dt.hour * 60 + s.dt.minute
    return d
d = load("NQ_5m.csv"); d["slot"] = d.rel // 5
P = {k: d.pivot_table(index="day", columns="slot", values=v, aggfunc="first").reindex(columns=range(NS)) for k, v in dict(o="open", h="high", l="low", c="close", v="volume").items()}
days = list(P["o"].index); O, H, L, C, V = (P[k].to_numpy(float) for k in "ohlcv"); R = H - L; N = len(days)
print(N, "sessions", days[0], days[-1])

def roll(X, n, least):
    """for every cell: the median and the count of smaller ones among the last n sessions before it that have this slot"""
    med, rank, cnt = np.full(X.shape, np.nan), np.full(X.shape, np.nan), np.zeros(X.shape, int)
    for j in range(X.shape[1]):
        ix = np.where(~np.isnan(X[:, j]))[0]; x = X[ix, j]
        for k in range(least, len(ix)):
            w = x[max(0, k - n):k]; med[ix[k], j] = np.median(w); rank[ix[k], j] = (w < x[k]).sum(); cnt[ix[k], j] = len(w)
    return med, rank, cnt
MED, RANK, CNT = roll(R, 60, 20); VMED, VRANK, VCNT = roll(V, 20, 20)

# ---- the levels a session knows, with the planner's windows; closed across = opened on one side, closed on the other
WIN = [("on", 0, SL(9, 30)), ("as", SL(20), SL(0)), ("lo", SL(2), SL(5)), ("or", SL(9, 30), SL(10))]
A, Z = SL(9, 30), SL(16)
X = np.zeros((N, NS), int); PK = np.zeros((N, NS), bool); prev = None
for i in range(N):
    lv = {}; side = []
    if prev is not None: lv.setdefault(prev[0], 0); lv.setdefault(prev[1], 0); side += [(prev[0], 0, 1), (prev[1], 0, -1)]
    for _, a, b in WIN:
        if np.isnan(H[i, a:b]).all(): continue
        for p in (np.nanmax(H[i, a:b]), np.nanmin(L[i, a:b])): lv[p] = min(lv.get(p, 9999), b)
        side += [(np.nanmax(H[i, a:b]), b, 1), (np.nanmin(L[i, a:b]), b, -1)]
    for p, fr in lv.items():
        up = (O[i] <= p) & (C[i] > p); dn = (O[i] >= p) & (C[i] < p); k = (up | dn); k[:fr] = False; X[i] += k
    for p, fr, sd in side:
        k = ((H[i] > p) & (O[i] <= p) & (C[i] <= p)) if sd > 0 else ((L[i] < p) & (O[i] >= p) & (C[i] >= p)); k[:fr] = False; PK[i] |= k
    if not np.isnan(H[i, A:Z]).all(): prev = (np.nanmax(H[i, A:Z]), np.nanmin(L[i, A:Z]))

F6 = np.full((N, NS), np.nan); F6[:, :NS - 6] = C[:, 6:]                          # the close half an hour later
HX, LX = np.full((N, NS), np.nan), np.full((N, NS), np.nan)
for j in range(NS - 6): HX[:, j] = np.max(H[:, j + 1:j + 7], 1); LX[:, j] = np.min(L[:, j + 1:j + 7], 1)                       # all six candles must be there
REACH = HX - LX; REACH = REACH / roll(REACH, 60, 20)[0]
UP = np.sign(C - O); RATIO = R / MED; CLS = np.where(np.isnan(RATIO), -1, np.where(RATIO < 0.67, 0, np.where(RATIO < 1.5, 1, 2)))
GIVE = np.where(UP > 0, H - C, C - L) / np.where(R > 0, R, np.nan)                  # the part of its height it gave back
# ---- the strongest minute's part of the move, for every 5-minute candle that has all its minutes
M1 = load("NQ_1m.csv"); M1["slot"] = M1.rel // 5; M1["mv"] = M1.close - M1.open
SH = np.full((N, NS), np.nan); pos = {q: i for i, q in enumerate(days)}
for (dd, sl), g in M1[M1.slot < NS].groupby(["day", "slot"]):
    if dd in pos and len(g) == 5:
        i = pos[dd]; mv = C[i, sl] - O[i, sl]
        if mv == mv and mv != 0: SH[i, sl] = max(0, (g.mv * np.sign(mv)).max()) / abs(mv)
B36 = "0123456789abcdefghijklmnopqrstuvwxyz"; two = lambda v, m: (lambda q: B36[q // 36] + B36[q % 36])(int(round(v / m * 1295)))
out = {"from": days[int(np.where((CNT > 0).any(1))[0][0])], "days": {}}
print("counting starts", out["from"])
for day in DAYS:
    i = days.index(day); e = {k: [] for k in ("med", "rank", "vmed", "vrank", "lv", "lrank", "l0", "pk", "crank", "cn", "mrank", "mn", "v20", "like", "base", "reach")}
    for j in range(264):
        a, b = max(0, j - 6), min(NS, j + 7); ok = ~np.isnan(F6[:i, a:b]) & (CLS[:i, a:b] >= 0); nxt = np.sign(F6[:i, a:b] - C[:i, a:b])
        have = not np.isnan(R[i, j]) and CNT[i, j] >= 20
        e["med"].append(float(MED[i, j]) if have else None); e["rank"].append(int(RANK[i, j]) if have else None)
        hv = not np.isnan(V[i, j]) and VCNT[i, j] == 20
        e["vmed"].append(float(VMED[i, j]) if hv else None); e["vrank"].append(int(VRANK[i, j]) if hv else None)
        e["lv"].append(int(X[i, j])); q = ~np.isnan(C[:i, a:b])
        e["lrank"].append(round(float((X[:i, a:b][q] < X[i, j]).mean()), 4) if have else None)
        e["l0"].append(round(float((X[:i, a:b][q] == 0).mean()), 4)); e["pk"].append(round(float((~PK[:i, a:b][q]).mean()), 4))
        w = SH[:i, a:b]; w = w[~np.isnan(w)]; e["mrank"].append(round(float((w < SH[i, j] - 1e-9).mean()), 4) if SH[i, j] == SH[i, j] and len(w) > 50 else None); e["mn"].append(int(len(w)))
        if hv: x = V[:i, j]; x = list(x[~np.isnan(x)][-20:]) + [V[i, j]]; e["v20"].append("".join(two(v, max(x)) for v in x))
        else: e["v20"].append(None)
        g = GIVE[:i, a:b]; z = q & (CLS[:i, a:b] == CLS[i, j]) & (UP[:i, a:b] != 0) & ~np.isnan(g)
        e["crank"].append(round(float((g[z] > GIVE[i, j]).mean()), 4) if have and UP[i, j] != 0 and z.sum() > 50 else None)
        e["cn"].append(int(z.sum()))
        e["base"].append([int(ok.sum()), int((ok & (nxt > 0)).sum()), int((ok & (nxt < 0)).sum())])
        if have and UP[i, j] != 0:
            s = ok & (UP[:i, a:b] == UP[i, j]) & (CLS[:i, a:b] == CLS[i, j]) & ((X[:i, a:b] > 0) == (X[i, j] > 0)); e["like"].append([int(s.sum()), int((s & (nxt == UP[i, j])).sum())]); r = REACH[:i, a:b][s]; e["reach"].append(round(float(np.nanmedian(r)), 3) if (~np.isnan(r)).sum() > 50 else None)
        else: e["like"].append(None); e["reach"].append(None)
    out["days"][day] = e
    if day >= "2026-12-01":
        st = json.load(open(os.path.join(HERE, "src", f"strip_{day}.json"))); assert st["day"] == day
        e["nq"] = {}
        for b in st["bars"]: h, m = map(int, b["t"].split(":")); e["nq"][SL(h, m)] = [b[k] for k in "ohlc"]
    j = 188; print(day, "9:40", {k: e[k][j] for k in e if k != "nq"})
i = days.index("2026-12-23")
print("10:15", {k: out["days"]["2026-12-23"][k][SL(10, 15)] for k in out["days"]["2026-12-23"] if k != "nq"})

# ---- how often the time floors agree (1-minute bars exist since Dec 28, 2025); each floor = its own last finished candle
m = load("NQ_1m.csv"); m = m[m.day < DAYS[0]]; m["abs"] = (m.w.astype("datetime64[s]").astype("int64"))
g5 = m.groupby(m["abs"] // 300); o5, k5 = g5.open.first(), g5.close.last(); g1 = m.groupby(m["abs"] // 60); s1 = np.sign(g1.close.last() - g1.open.first())
ix = k5.index.to_numpy(); u = np.sign(k5.to_numpy() - o5.to_numpy()); ago = lambda n: np.sign(k5.to_numpy() - k5.reindex(ix - n).to_numpy()); h1, q1, m1 = ago(12), ago(3), s1.reindex(ix * 5 + 4).to_numpy()
agree = sum((z == u).astype(int) for z in (h1, q1, m1)); ok = (u != 0) & ~np.isnan(h1) & ~np.isnan(q1) & ~np.isnan(m1)
out["floors"] = {"n": int(ok.sum()), "k": [int((agree[ok] == k).sum()) for k in range(4)], "from": str(m.day.min())}; print("floors", out["floors"], [round(x / ok.sum(), 3) for x in out["floors"]["k"]])
# ---- soaked-up New York candles in every recording there is (read only, from git)
import gzip, io, subprocess
sk = []; git = lambda p: subprocess.run(["git", "-C", "/home/user/olympus", "show", p], capture_output=True, check=True).stdout
def soaked(day, slot, b, s, o, c):
    if 186 <= slot < 264 and b + s and abs(b - s) / (b + s) >= .05 and np.sign(b - s) == -np.sign(c - o) and abs(c - o) >= 12: sk.append([day, int(slot)])
for p in git("origin/of-days:research/orderflow/real_days").decode().split():
    if p[:2] != "20": continue
    b = pd.read_csv(io.BytesIO(gzip.decompress(git(f"origin/of-days:research/orderflow/real_days/{p.strip('/')}/NQ_bars5m.csv.gz")))); w = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=6)
    for t, r in zip(w, b.itertuples()): soaked(t.strftime("%Y-%m-%d"), (t.hour * 60 + t.minute) // 5, r.buy, r.sell, r.o, r.c)
for day in DAYS[2:]:
    for b in json.load(open(os.path.join(HERE, "src", f"strip_{day}.json")))["bars"]: h, m = map(int, b["t"].split(":")); soaked(day, SL(h, m), sum(c[1] for c in b["cells"]), sum(c[2] for c in b["cells"]), b["o"], b["c"])
out["soak"] = sorted(sk); print("soaked-up New York candles recorded:", len(sk), out["soak"])
open(os.path.join(HERE, "history.js"), "w").write("/* made by build_history.py from recorded bars */\nwindow.DETECT_DATA=" + json.dumps(out, separators=(",", ":")) + ";\n"); print(os.path.getsize(os.path.join(HERE, "history.js")), "bytes")
