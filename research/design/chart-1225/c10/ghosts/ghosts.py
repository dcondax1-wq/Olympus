"""Ghost days: which earlier days looked most like this one SO FAR, and is that worth anything? (READ ONLY research, trades nothing)

    python -X utf8 research/design/chart-1225/c10/ghosts/ghosts.py        (from anywhere, about 20 s)

Method, fixed before the score was looked at:
  session   6:00 PM to 4:00 PM New York, 264 five-minute bars of data/NQ_5m.csv. Days with a missing bar (holidays, half days) are left out.
  scale     a day's normal range = the mean high-low of its 20 previous full sessions. Every move is measured in normal ranges.
  likeness  at bar k (k just closed) both days are lined up on their price at k; distance = root mean square gap between the two
            close-to-now paths over bars 0..k, every bar counted the same. The 20 smallest distances are the ghosts.
  library   only sessions BEFORE the day asked about. Nothing after bar k of that day is read.
  ghost     its real moves after bar k, times (today's normal range / its normal range), added to today's price at k.
Score: for the last 500 full sessions, at five times of day: did the side most of the 20 took (now to 4 PM) match what the day did?
Writes library.js (whole-point bars of every session, packed) and score.js (the score, plus ghosts for the test of ghosts.js).
"""
import base64, json, math, os, zlib
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5))
NB, LOOK, N, TEST = 264, 20, 20, 500
DAYS = ["2026-12-23", "2026-12-22", "2026-12-08", "2026-12-04", "2026-12-02"]
ASK = [("4:00 AM", 120), ("9:30 AM", 186), ("10:30 AM", 198), ("noon", 216), ("2:00 PM", 240)]   # bars closed by then


def load():
    d = pd.read_csv(os.path.join(ROOT, "data/NQ_5m.csv"))
    w = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=6)
    d["day"], d["i"] = w.dt.strftime("%Y-%m-%d"), (w.dt.hour * 60 + w.dt.minute) // 5
    d = d[d.i < NB]
    out = []
    for day, g in d.groupby("day", sort=True):
        full = len(g) == NB and (g.i.values == np.arange(NB)).all()
        if full or day == DAYS[0]:
            out.append((day, full, *(np.floor(g[c].values + .5).astype(int) for c in ("high", "low", "close")), g.close.values))
    return out


def main():
    S = load()
    full = [s for s in S if s[1]]
    rng = {s[0]: int(s[2].max() - s[3].min()) for s in full}
    names = [s[0] for s in full]
    norm = {}
    for s in S:
        prev = [rng[n] for n in names if n < s[0]][-LOOK:]
        if len(prev) == LOOK:
            norm[s[0]] = sum(prev) / LOOK
    lib = [s for s in full if s[0] in norm]
    C = np.array([s[4] for s in lib], float)
    A = np.array([norm[s[0]] for s in lib])
    ld = np.array([s[0] for s in lib])

    def ask(day, close, k):
        n = int((ld < day).sum())
        a = norm[day]
        X = (C[:n, :k] - C[:n, k - 1:k]) / A[:n, None]
        y = (close[:k] - close[k - 1]) / a
        dist = np.sqrt(((X - y) ** 2).mean(1))
        o = np.argsort(dist, kind="stable")[:N]
        return o, dist[o], (C[o, NB - 1] - C[o, k - 1]) * a / A[o]

    test, rows = lib[-TEST:], []
    rnd = np.random.default_rng(1)
    for name, k in ASK:
        right = asked = up = held = wide = rr = ra = 0
        errs, flat = [], []
        for s in test:
            c = s[4].astype(float)
            o, _, mv = ask(s[0], c, k)
            real = c[-1] - c[k - 1]
            if real == 0:
                continue
            u, dn = int((mv > 0).sum()), int((mv < 0).sum())
            up += real > 0
            q = np.percentile(mv, [10, 25, 50, 75, 90])
            held += q[1] <= real <= q[3]
            wide += q[0] <= real <= q[4]
            errs.append(abs(real - q[2])); flat.append(abs(real))
            if u != dn:
                asked += 1; right += (u > dn) == (real > 0)
            n = int((ld < s[0]).sum()); p = rnd.choice(n, N, replace=False)      # the control: 20 earlier days drawn blind
            m2 = C[p, -1] - C[p, k - 1]; a, b = int((m2 > 0).sum()), int((m2 < 0).sum())
            if a != b:
                ra += 1; rr += (a > b) == (real > 0)
        T = len(errs)
        rows.append(dict(at=name, k=k, days=T, asked=asked, right=int(right), pct=round(float(100 * right / asked), 1), margin=round(196 * math.sqrt(.25 / asked), 1),
                         up=round(float(100 * up / T), 1), blind=round(float(100 * rr / ra), 1), half=round(float(100 * held / T), 1), wide=round(float(100 * wide / T), 1),
                         miss=round(float(np.mean(errs))), still=round(float(np.mean(flat)))))
        print(rows[-1])
    # packed library: per day the closes as steps, then high above close, low under close; whole points
    H = np.array([s[2] for s in lib]); L = np.array([s[3] for s in lib]); Ci = C.astype(int)
    step = np.diff(Ci, axis=1, prepend=Ci[:, :1])
    raw = np.concatenate([step.ravel(), (H - Ci).ravel(), (Ci - L).ravel()]).astype("<i2").tobytes()
    b = np.frombuffer(raw, np.uint8).reshape(-1, 2)
    pack = zlib.compress(b[:, 0].tobytes() + b[:, 1].tobytes(), 9)               # low bytes first, then high bytes: packs smaller
    meta = dict(n=len(lib), nb=NB, days=ld.tolist(), base=Ci[:, 0].tolist(), norm=[round(float(x), 4) for x in A], shown={d: round(norm[d], 4) for d in DAYS})
    with open(os.path.join(HERE, "library.js"), "w") as f:
        f.write("/* made by ghosts.py from data/NQ_5m.csv */\nwindow.GHOST_LIB=" + json.dumps({**meta, "z": base64.b64encode(pack).decode()}, separators=(",", ":")) + ";\n")
    chk = {}
    for d in DAYS:
        s = next(x for x in S if x[0] == d); c = s[4].astype(float)
        for k in (60, 120, 186, 198, 216, 240):
            o, dist, mv = ask(d, c, k)
            chk[f"{d} {k}"] = [[str(ld[i]), round(float(q), 5), round(float(m), 2)] for i, q, m in zip(o, dist, mv)]
            print(d, k, "higher", int((mv > 0).sum()), "middle", round(float(np.median(mv))), "real", int(c[-1] - c[k - 1]), "dist", round(float(dist[0]), 3), round(float(dist[-1]), 3), list(ld[o[:4]]))
    with open(os.path.join(HERE, "score.js"), "w") as f:
        f.write("/* made by ghosts.py: how often the look-alikes were right */\nwindow.GHOST_SCORE=" + json.dumps(dict(n=N, frm=test[0][0], to=test[-1][0], first=str(ld[0]), rows=rows), separators=(",", ":")) + ";\n")
    json.dump(chk, open(os.path.join(HERE, "check.json"), "w"), separators=(",", ":"))
    print(len(lib), "days", len(pack), "bytes packed", test[0][0], test[-1][0])


if __name__ == "__main__":
    main()
