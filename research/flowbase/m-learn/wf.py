"""Walk-forward fits (PREREG.md). python wf.py <scratch> <L|T|N> <set: P|F|PF|PFR> [ends=2020,..] [threads=2] -> <scratch>/sc_<model>_<set>.npz (scores)
Rows: BTC then ETH, same minutes. Score cube [end year][horizon][row] = P(up); NaN on training years."""
import sys, os, time, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
HS = (1, 5, 15, 60)

def cols(D, st): return [c for c in D if c[:2] in {"P": ("P_",), "F": ("F_",), "PF": ("P_", "F_"), "PFR": ("P_", "F_", "R_")}[st]]
def years(t): return (np.asarray(t, "int64") * 60).astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
def ystart(y): return int(np.datetime64(f"{y}-01-01", "m").astype("int64"))

def fit_L(X, y):
    from sklearn.linear_model import LogisticRegression
    X = np.nan_to_num(np.clip(X, -5, 5)); m, s = X.mean(0), X.std(0) + 1e-9
    k = LogisticRegression(C=0.01, max_iter=200).fit((X - m) / s, y); w, b = k.coef_[0] / s, k.intercept_[0] - (k.coef_[0] / s * m).sum()
    f = lambda Z: 1 / (1 + np.exp(-(np.nan_to_num(np.clip(Z, -5, 5)) @ w + b))); f.w = k.coef_[0]; return f
def fit_T(X, y, th=2):
    import lightgbm as lgb
    p = dict(objective="binary", learning_rate=0.03, num_leaves=31, min_data_in_leaf=2000, feature_fraction=0.7, bagging_fraction=0.7, bagging_freq=1, lambda_l2=10, verbose=-1, num_threads=th, seed=0, deterministic=True, max_bin=127)
    b = lgb.train(p, lgb.Dataset(X, y), 300); f = lambda Z: b.predict(Z, num_threads=th); f.w = b.feature_importance("gain"); return f

def fit_N(S, D, tr, te, th):
    import torch, torch.nn as nn; torch.set_num_threads(th); torch.manual_seed(0); g = np.random.default_rng(0)
    ch = {c[:3]: torch.from_numpy(np.load(f"{S}/S_{c}.npz")["ch"]) for c in ("BTCUSDT", "ETHUSDT")}; n0 = len(ch["BTC"]); full = torch.cat([ch["BTC"], ch["ETH"]])
    i = torch.from_numpy(D.i.to_numpy() + np.where(D.coin == "ETH", n0, 0)); off = torch.arange(-59, 1); Y = D[[f"y{h}" for h in HS]].to_numpy()
    lab = torch.from_numpy((Y > 0).astype("f4")); wt = torch.from_numpy((Y != 0).astype("f4"))
    class Net(nn.Module):
        def __init__(s):
            super().__init__(); s.a = nn.Conv1d(5, 24, 5); s.b = nn.Conv1d(24, 32, 5, dilation=2); s.c = nn.Conv1d(32, 32, 5, dilation=4); s.n = nn.BatchNorm1d(5); s.o = nn.Linear(96, 32); s.p = nn.Linear(32, 4); s.d = nn.Dropout(0.1)
        def forward(s, x):
            x = torch.relu(s.a(s.n(x))); x = torch.relu(s.b(x)); x = torch.relu(s.c(x)); x = torch.cat([x.mean(2), x.amax(2), x[:, :, -1]], 1); return s.p(s.d(torch.relu(s.o(x))))
    net = Net(); B = 2048; ep = 3; opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-2); tot = ep * (len(tr) // B); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-3, total_steps=tot + 1)
    for e in range(ep):
        o = g.permutation(tr)
        for j in range(len(tr) // B):
            r = torch.from_numpy(o[j * B:(j + 1) * B]); x = full[i[r][:, None] + off].transpose(1, 2); l = (nn.functional.binary_cross_entropy_with_logits(net(x), lab[r], reduction="none") * wt[r]).mean(); opt.zero_grad(); l.backward(); opt.step(); sch.step()
    net.eval(); out = []
    with torch.no_grad():
        for j in range(0, len(te), 16384): out.append(torch.sigmoid(net(full[i[torch.from_numpy(te[j:j + 16384])][:, None] + off].transpose(1, 2))).numpy())
    return np.concatenate(out).T, sum(p.numel() for p in net.parameters())

if __name__ == "__main__":
    S, M, ST = sys.argv[1:4]; ends = [int(x) for x in (sys.argv[4] if len(sys.argv) > 4 else "2020,2021,2022,2023,2024,2025").split(",")]; th = int(sys.argv[5]) if len(sys.argv) > 5 else 2
    D = pd.concat([pd.read_pickle(f"{S}/F_{c}.pkl") for c in ("BTCUSDT", "ETHUSDT")], ignore_index=True); C = cols(D, ST); X = D[C].to_numpy("f4"); t = D.t.to_numpy(); yr = years(t)
    sc = np.full((6, 4, len(D)), np.nan, "f4"); W = {}
    for e in ends:
        tr = np.where(t < ystart(e + 1) - 2 * 1440 - 61)[0]; te = np.where(yr > e)[0]; t0 = time.time()
        if M == "N": sc[e - 2020][:, te], np_ = fit_N(S, D, tr, te, th); print(M, ST, e, "weights", np_, round(time.time() - t0), "s", flush=True); continue
        for k, h in enumerate(HS):
            y = D[f"y{h}"].to_numpy()[tr]; q = tr[y != 0]; f = (fit_L if M == "L" else lambda a, b: fit_T(a, b, th))(X[q], (y[y != 0] > 0).astype(int)); sc[e - 2020, k, te] = f(X[te]); W[f"w{e}_{h}"] = f.w
        print(M, ST, e, len(tr), round(time.time() - t0), "s", flush=True)
    np.savez(f"{S}/sc_{M}_{ST}{'' if len(ends) == 6 else '_' + str(ends[0])}.npz", sc=sc, cols=np.array(C), **W)
