"""60 blind days. draw: python practice.py draw | grade: python practice.py grade <round> | all: python practice.py final
The key lives in $DISC_SECRET until every round is graded. Charts carry no date, weekday, news or name; prices are base + side x (p - 10:30 price) x 1000 / ADR20."""
import hashlib
from lane import *
SEC = os.environ.get("DISC_SECRET", ""); P = os.path.join(HERE, "practice")
STRATA = [("2021", "2022-12-31"), ("2023", "2023-12-31"), ("2024", "2024-12-31"), ("2025", "2025-12-31"), ("2026", "2026-12-31")]
hm = lambda m: f"{int(m) // 60:02d}:{int(m) % 60:02d}"


def U(p, k): return k["base"] + k["m"] * (np.asarray(p, float) - k["ref"]) * 1000 / k["adr"]
def inv(u, k): return k["ref"] + k["m"] * (u - k["base"]) * k["adr"] / 1000


def draw():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, datetime as dt
    os.makedirs(SEC, exist_ok=True); seed = os.urandom(16).hex(); rng = np.random.default_rng(int(seed, 16)); M = Mkt(); B = M.B
    d = M.raw; et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York"); d["mod"] = et.dt.hour * 60 + et.dt.minute
    pos = {int(t): i for i, t in enumerate(d.time)}; first = [pos[int(t)] for t in B.t[:, 0]]
    ok = [k for k in range(25, len(B.days)) if (dt.date.fromisoformat(B.days[k]) - dt.date.fromisoformat(B.days[k - 3])).days <= 7 and first[k] - first[k - 1] > 230
          and sum(d['mod'].to_numpy()[first[k - 3]:first[k] + 1] == 570) == 4]
    rounds = [[], [], []]
    for a, z in STRATA:
        c = [k for k in ok if a <= B.days[k] <= z]; pick = []
        while len(pick) < 12:
            x = int(rng.choice(c))
            if all(abs(x - y) > 4 for y in pick): pick.append(x)
        for i, x in enumerate(pick): rounds[i % 3].append(x)
    key = {}
    for r, ks in enumerate(rounds, 1):
        mir = rng.permutation([1] * 10 + [-1] * 10); order = rng.permutation(20)
        for n, i in enumerate(order, 1):
            k = ks[i]; key[f"r{r}c{n:02d}"] = dict(k=k, day=B.days[k], m=int(mir[i]), adr=float(M.adr[k]), ref=float(B.C[k, IB - 1]), base=float(rng.integers(3000, 15001)))
    s = json.dumps(key, sort_keys=True); open(os.path.join(SEC, "key.json"), "w").write(s); open(os.path.join(SEC, "seed"), "w").write(seed)
    json.dump(dict(key_sha256=hashlib.sha256(s.encode()).hexdigest(), seed_sha256=hashlib.sha256(seed.encode()).hexdigest(), eligible=len(ok)), open(os.path.join(P, "commitment.json"), "w"), indent=1)
    O, H, L, C = (d[x].to_numpy(float) for x in ("open", "high", "low", "close")); mod = d["mod"].to_numpy()
    for name, q in key.items():
        k = q["k"]; i0, i1 = first[k - 3], first[k] + IB
        def cand(ax, x, o, h, l, c, w=.7):
            up = c >= o; ax.plot([x, x], [min(h, l), max(h, l)], color="#0a7d4b" if up else "#c0282d", lw=.9)
            ax.add_patch(plt.Rectangle((x - w / 2, min(o, c)), w, max(abs(c - o), 1.5), color="#0a7d4b" if up else "#c0282d"))
        fig, (a, b) = plt.subplots(2, 1, figsize=(11.5, 9.6), gridspec_kw=dict(height_ratios=[1, 1.35]))
        x = 0; i = i0; seen = []
        while i < i1:                                         # 30-minute candles, day by day
            j = i
            while j < i1 and (mod[j] // 30) == (mod[i] // 30) and j - i < 6: j += 1
            o, c = U(O[i], q), U(C[j - 1], q); hh, ll = U(H[i:j].max(), q), U(L[i:j].min(), q); cand(a, x, o, hh, ll, c)
            if 570 <= mod[i] < 960: a.axvspan(x - .5, x + .5, color="#3b6ea5", alpha=.10, lw=0)
            if mod[i] == 570: seen.append(x)
            x += 1; i = j
        for n, xx in enumerate(seen): a.text(xx, 1.01, ("DAY -3", "DAY -2", "DAY -1", "TODAY")[n], transform=a.get_xaxis_transform(), fontsize=10)
        a.set_xticks([]); a.grid(alpha=.25)
        s0 = first[k] - 18; n0 = 18                            # today from 08:00, 5-minute candles
        for n, i in enumerate(range(s0, i1)): cand(b, n, U(O[i], q), U(H[i], q), U(L[i], q), U(C[i], q))
        b.plot(range(n0, n0 + IB), U(B.VW[k, :IB], q), color="#7a3fb0", lw=1.6, label="VWAP"); b.plot(range(n0, n0 + IB), U(M.ema[k, :IB], q), color="#d98200", lw=1.2, label="EMA20"); b.legend(loc="upper left", fontsize=8)
        b.axvline(n0 - .5, color="#3b6ea5", lw=1.2); b.axvline(n0 + 5.5, color="#999", lw=.8, ls=":"); b.set_xticks(range(0, n0 + IB, 6)); b.set_xticklabels([hm(480 + 5 * t) for t in range(0, n0 + IB, 6)])
        r = M.R.iloc[k]; on = slice(first[k - 1] + NB, first[k]); f = lambda p: float(U(p, q))
        lv = {"YH": r.pdh, "YL": r.pdl, "YC": r.pdc, "VAH": r.vah, "VAL": r.val, "NH": H[on].max(), "NL": L[on].min()}
        if q["m"] < 0: lv = {"YH": r.pdl, "YL": r.pdh, "YC": r.pdc, "VAH": r.val, "VAL": r.vah, "NH": L[on].min(), "NL": H[on].max()}
        lv = {n: f(v) for n, v in lv.items()}; yy = [f(L[s0:i1].min()), f(H[s0:i1].max())]; lo, hi = min(yy), max(yy); pad = .3 * (hi - lo); b.set_ylim(lo - pad, hi + pad); b.set_xlim(-1, n0 + IB + 5)
        for n, v in lv.items():
            if lo - pad <= v <= hi + pad: b.axhline(v, color="#555", lw=.7, ls="--"); b.text(n0 + IB + .2, v, f"{n} {v:.0f}", fontsize=9, va="center")
        b.grid(alpha=.25); g = lambda arr: U(arr, q); th = np.sort([g(B.H[k, :6]), g(B.L[k, :6])], axis=0); ib = np.sort([g(B.H[k, :12]), g(B.L[k, :12])], axis=0)
        b.set_title(f"{name}   open {f(B.O[k, 0]):.0f}   first 30 min {th[0].min():.0f}-{th[1].max():.0f} ({r['or']:.2f} of a normal day)   IB {ib[0].min():.0f}-{ib[1].max():.0f} ({r.ibx:.2f} x normal IB)   "
                    f"last {f(B.C[k, IB - 1]):.0f}   VWAP {f(B.VW[k, IB - 1]):.0f}", fontsize=9, loc="left")
        a.set_title("  ".join(f"{n} {v:.0f}" for n, v in lv.items()) + "   (Y = yesterday 09:30-16:00, N = night)", fontsize=9, loc="right", pad=16)
        fig.tight_layout(); fig.savefig(os.path.join(P, name + ".png"), dpi=72, metadata={"Software": None}); plt.close(fig)


def play(M, q, c):
    """c = {side long/short/none, type market/stop/limit, entry, stop, target or null}, in chart units. Returns a trade (fills charged) or None."""
    if c["side"] == "none": return None
    B, k = M.B, q["k"]; d = (1 if c["side"] == "long" else -1) * q["m"]; st = float(inv(c["stop"], q)); tg = None if c.get("target") is None else float(inv(c["target"], q))
    o, h, l = B.O[k], B.H[k], B.L[k]; typ = c["type"]; f = [None, None]
    lim = None if typ == "market" else float(inv(c["entry"], q)); e = None
    if typ == "market": e, ent = IB, o[IB]
    else:
        for i in range(IB, LAST + 1):
            if typ == "stop" and ((h[i] >= lim) if d > 0 else (l[i] <= lim)): e, ent = i, max(o[i], lim) if d > 0 else min(o[i], lim); break
            if typ == "limit" and ((l[i] < lim) if d > 0 else (h[i] > lim)): e, ent = i, min(o[i], lim) if d > 0 else max(o[i], lim); break
    if e is None or (ent - st) * d <= 0: return None
    px = None; mae = 0.
    for i in range(e, NB - 1):
        if (l[i] <= st) if d > 0 else (h[i] >= st): px = st if i == e else (min(o[i], st) if d > 0 else max(o[i], st)); ex = "STOP"; mae = min(mae, (px - ent) * d); break
        mae = min(mae, (l[i] - ent) if d > 0 else (ent - h[i]))
        if tg is not None and (i > e or typ == "market") and ((h[i] > tg) if d > 0 else (l[i] < tg)): px, ex = tg, "TARGET"; break
    if px is None: i, px, ex = NB - 1, o[NB - 1], "EOD"
    pts = (px - ent) * d; ti = 0 if typ == "limit" else FILL[0]; usd = (pts - ti * T - (FILL[1] * T if ex == "STOP" else T if ex == "EOD" else 0)) * PV - COMM
    return dict(k=k, day=q["day"], d=d, entry=ent, stop=st, risk=(ent - st) * d, exit=ex, exit_px=px, pts=pts, mae=mae, usd=usd, R=usd / (((ent - st) * d + ti * T) * PV + COMM), t_in=int(B.t[k, e]), t_out=int(B.t[k, i]))


if __name__ == "__main__":
    if sys.argv[1] == "draw": draw(); print("drawn", open(os.path.join(P, "commitment.json")).read())
    if sys.argv[1] in ("grade", "final"):
        key = json.load(open(next(p for p in (os.path.join(P, "key.json"), os.path.join(SEC, "key.json")) if os.path.exists(p)))); M = Mkt(); B = M.B; r = sys.argv[2] if sys.argv[1] == "grade" else None
        if r: calls = json.load(open(os.path.join(P, f"calls_r{r}.json"))); assert len(calls) == 20
        else: calls = {k: v for i in (1, 2, 3) for k, v in json.load(open(os.path.join(P, f"calls_r{i}.json"))).items()}
        N = collections.defaultdict(list)
        for w in noise(M): N[w["k"]].append(w)
        G = []
        for c, a in calls.items():
            q = key[c]; k = q["k"]; w = play(M, q, a); fam = M.R.fam.iloc[k]; up = M.R.r1030.iloc[k] * q["m"] > 0; g = dict(chart=c, k=k, day=q["day"], m=q["m"], fam_call=a["fam"], fam=fam, dir_ok=bool(up == (a["dir"] == "up")), conf=a["conf"], side=a["side"], type=a.get("type"), usd=round(w["usd"], 2) if w else None, R=round(w["R"], 2) if w else None, exit=w["exit"] if w else None,
                     noise=round(sum(x["usd"] for x in N[k]), 2), noise1030=round(sum(x["usd"] for x in N[k] if x["j"] >= IB - 1), 2), **{s: round(pnl(z), 2) if (z := getattr(M, s.lower())(k)) else 0. for s in ("S1", "S2", "S3")})
            if w: g.update(t_in=w["t_in"], t_out=w["t_out"], entry=w["entry"], stop=w["stop"], exit_px=w["exit_px"], d=w["d"], risk=w["risk"], mae=w["mae"], pts=w["pts"])
            G.append(g)
            if r:
                u = [f"{float(U(B.C[k, j + 5], q)):.0f}" for j in range(12, 77, 6)]; hh = [float(U(x, q)) for x in (B.H[k, 12:].max(), B.L[k, 12:].min())]
                print(c, f"call {a['fam']}/{a['dir']}{a['conf']}/{a['side']} was {fam} dir {'OK ' if g['dir_ok'] else 'BAD'} ${g['usd']} R {g['R']} {g['exit']} | noise {g['noise']} S1 {g['S1']} S2 {g['S2']} S3 {g['S3']} | rest hi {max(hh):.0f} lo {min(hh):.0f} path {' '.join(u)}")
        D = pd.DataFrame(G); D = D[~D.chart.map(lambda c: calls[c].get('recognised', False))]; t = D[D.usd.notna()]; p = t.usd; gl = -p[p < 0].sum()
        S_ = dict(charts=len(D), trades=len(t), win=round(100 * (p > 0).mean(), 1), pf=round(p[p > 0].sum() / gl, 2) if gl else None, net=round(p.sum()), avg_usd=round(p.mean(), 2), avg_R=round(t.R.mean(), 3), direction_right=int(D.dir_ok.sum()), family_right=int((D.fam_call == D.fam).sum()), family_most_common=int(D.fam.value_counts().iloc[0]),
                  noise=round(D.noise.sum()), noise_from_1030=round(D.noise1030.sum()), S1=round(D.S1.sum()), S2=round(D.S2.sum()), S3=round(D.S3.sum()))
        print(S_)
        if r: json.dump(dict(summary=S_, rows=[{k: v for k, v in g.items() if k not in ("day", "k", "m", "t_in", "t_out", "entry", "stop", "exit_px", "d", "risk", "mae", "pts")} for g in G]), open(os.path.join(P, f"graded_r{r}.json"), "w"), indent=1, default=float)
