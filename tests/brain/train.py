"""Trains JARVIS's sentence reader and writes tools/web_public/jarvis/meaning-wish.json (read by jarvis/meaning-wish.js). Only for a computer with torch and onnxruntime; the phone never trains.
    python3 tests/brain/train.py <folder with the phone's own small model: model.onnx + tokenizer.json> [--out file] [--final]
What it is: every known word has 64 numbers (from the small model the phone already uses, all-MiniLM-L6-v2, Apache-2.0, squeezed), every piece of a word too; their mean goes through one layer -> which wish.
A second small table marks the words of the sentence: what, when, who, how much. --final also learns the held-back hand lines (the score is always printed from a run without them)."""
import base64, json, math, os, pathlib, pickle, re, sys
import numpy as np, torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import data as D
OUT = pathlib.Path(__file__).resolve().parents[2] / "tools/web_public/jarvis/meaning-wish.json"
DIM, HB, TB, VMAX = 64, 8192, 16384, 9000; TAGS = ["O"] + [b + k for k in "wtpadlg" for b in "BI"]
torch.manual_seed(1); torch.set_num_threads(4)
def fnv(s):
    h = 2166136261
    for c in s: h = ((h ^ ord(c)) * 16777619) & 0xffffffff
    return h
def pieces(t):
    T = ["^", *t, "$"]; F = ["b" + a + " " + b for a, b in zip(T, T[1:])] + ["w" + x for x in t]
    for w in t: p = "<" + w + ">"; F += ["c" + p[i:i + n] for n in (3, 4) for i in range(max(0, len(p) - n + 1))]
    return [fnv(f) % HB for f in F] or [0]
def vectors(folder):
    """one vector for each common English word, by the phone's own model -> (words, numbers)"""
    f = pathlib.Path(folder) / "words.pkl"; VB = json.load(open(pathlib.Path(folder) / "tokenizer.json"))["model"]["vocab"]
    need = sorted({w for _, s in [*D.hand()] + [x for v in D.build().values() if isinstance(v, list) for x in v] for w in D.norm(D.strip(s)) if w.isalpha()}); common = [w for w, _ in sorted(VB.items(), key=lambda x: x[1]) if re.fullmatch("[a-z]{2,}", w)]
    all_ = list(dict.fromkeys(common + need)); have = pickle.load(open(f, "rb")) if f.exists() else {}
    if miss := [w for w in all_ if w not in have]:
        import onnxruntime as ort
        S = ort.InferenceSession(str(pathlib.Path(folder) / "model.onnx"))
        for w in miss:
            P, i = [], 0
            while i < len(w):
                j = len(w)
                while j > i and (("##" if i else "") + w[i:j]) not in VB: j -= 1
                if j == i: P = [100]; break
                P.append(VB[("##" if i else "") + w[i:j]]); i = j
            a = np.array([[101, *P, 102]]); v = S.run(None, {"input_ids": a, "attention_mask": np.ones_like(a), "token_type_ids": np.zeros_like(a)})[0][0].mean(0); have[w] = (v / np.linalg.norm(v)).astype(np.float32)
        pickle.dump(have, open(f, "wb"))
    E = np.array([have[w] for w in all_]); E = E - E.mean(0); _, _, V = np.linalg.svd(E, full_matrices=False); Z = E @ V[:DIM].T; Z /= np.linalg.norm(Z, axis=1, keepdims=True); ix = {w: i for i, w in enumerate(all_)}
    keep = list(dict.fromkeys(need + common))[:max(VMAX, len(need))]; return keep, Z[[ix[w] for w in keep]]

class Reader(torch.nn.Module):
    def __init__(s, V, Z, n):
        super().__init__(); s.vi = {w: i + 1 for i, w in enumerate(V)}; s.w = torch.nn.EmbeddingBag(len(V) + 1, DIM, mode="mean", padding_idx=0); s.w.weight.data[1:] = torch.tensor(Z); s.w.weight.data[0] = 0
        s.n = torch.nn.EmbeddingBag(HB, DIM, mode="mean"); s.n.weight.data.normal_(0, .1); s.o = torch.nn.Linear(2 * DIM, n); s.d = torch.nn.Dropout(.25)
    def rows(s, L): return [([s.vi[w] for w in D.norm(D.strip(x)) if w in s.vi] or [0], pieces(D.norm(D.strip(x)))) for _, x in L]
    def forward(s, R):
        a, b = (torch.tensor([i for x in R for i in x[k]]) for k in (0, 1)); ao, bo = (torch.tensor(np.cumsum([0] + [len(x[k]) for x in R[:-1]])) for k in (0, 1)); return s.o(s.d(torch.cat([s.w(a, ao) * 4, s.n(b, bo) * 4], 1)))
def cut(s, VB):
    """wordpieces, as the phone's own model cuts them"""
    P = [101]
    for w in re.findall(r"[a-z0-9]+|[^\sa-z0-9]", s.lower())[:60]:
        Q, i = [], 0
        while i < len(w):
            j = len(w)
            while j > i and (("##" if i else "") + w[i:j]) not in VB: j -= 1
            if j == i: Q = [100]; break
            Q.append(VB[("##" if i else "") + w[i:j]]); i = j
        P += Q
    return P + [102]
def meant(folder, L):
    """the whole sentence as 384 numbers, by the phone's own model (kept in sent.pkl)"""
    F = pathlib.Path(folder); f = F / "sent.pkl"; have = pickle.load(open(f, "rb")) if f.exists() else {}; VB = json.load(open(F / "tokenizer.json"))["model"]["vocab"]; L = [D.strip(s) for _, s in L]
    if miss := sorted({x for x in L if x not in have}, key=lambda x: len(cut(x, VB))):
        import onnxruntime as ort
        S = ort.InferenceSession(str(F / "model.onnx"))
        for a in range(0, len(miss), 32):
            T = [cut(x, VB) for x in miss[a:a + 32]]; n = max(map(len, T)); I = np.zeros((len(T), n), np.int64); A = I.copy()
            for i, t in enumerate(T): I[i, :len(t)] = t; A[i, :len(t)] = 1
            z = S.run(None, {"input_ids": I, "attention_mask": A, "token_type_ids": np.zeros_like(I)})[0]; v = (z * A[..., None]).sum(1) / A.sum(1, keepdims=True); v /= np.linalg.norm(v, axis=1, keepdims=True); have.update({x: y.astype(np.float16) for x, y in zip(miss[a:a + 32], v)})
        pickle.dump(have, open(f, "wb"))
    return torch.tensor(np.array([have[x] for x in L], np.float32)) * 6
def fit_meant(X, y, W, n, ep=25):
    m = torch.nn.Linear(X.shape[1], n); o = torch.optim.Adam(m.parameters(), lr=.02)
    for e in range(ep):
        for g in o.param_groups: g["lr"] = .02 * (1 - e / ep)
        for b in torch.randperm(len(y)).split(128): l = (torch.nn.functional.cross_entropy(m(torch.nn.functional.dropout(X[b], .1)), y[b], label_smoothing=.05, reduction="none") * W[b]).mean(); o.zero_grad(); l.backward(); o.step()
    return m
def both(a, b): g = np.sqrt(a * b); return g / g.sum(1, keepdims=True)
def fit(tr, wt, C, V, Z, ep=16):
    m = Reader(V, Z, len(C)); ci = {c: i for i, c in enumerate(C)}; R = m.rows(tr); y = torch.tensor([ci[w] for w, _ in tr]); W = torch.tensor(wt); G = [(m.w, 1e-3), (m.n, .01), (m.o, .01)]; o = torch.optim.Adam([{"params": g.parameters(), "lr": l} for g, l in G]); n = len(tr); tot, k = ep * (n // 128 + 1), 0
    for _ in range(ep):
        for b in torch.randperm(n).split(128):
            l = (torch.nn.functional.cross_entropy(m([R[i] for i in b]), y[b], label_smoothing=.05, reduction="none") * W[b]).mean(); o.zero_grad(); l.backward(); o.step(); k += 1
            for g, (_, l0) in zip(o.param_groups, G): g["lr"] = l0 * (1 - k / tot)
    return m.eval()
def read(m, L):
    with torch.no_grad(): return m(m.rows(L)).softmax(1).numpy()

# ---- which words are the "what", the "when", the "who"
def words(s):
    """the sentence as he said it, cut at the blanks, with the mark of each word"""
    out = []
    for i, p in enumerate(re.split(r"(\{\w:[^}]*\})", s)):
        k = p[1] if p.startswith("{") else ""; W = (p[3:-1] if k else p).split()
        out += [(w, (("B" if j == 0 else "I") + k) if k else "O") for j, w in enumerate(W)]
    return out
def key(w): x = D.norm(w); return " ".join(x) or "."
def marks(T, i, wish):
    g = lambda j: T[j] if 0 <= j < len(T) else ("^" if j < 0 else "$"); a, b, c, d, e = (g(i + j) for j in (-2, -1, 0, 1, 2))
    F = ["0" + c, "1" + b, "2" + d, "3" + b + " " + c, "4" + c + " " + d, "5" + a + " " + b, "6" + d + " " + e, "7" + b + " " + d, "8" + wish, "9" + wish + " " + c, "a" + wish + " " + b, "b" + wish + " " + d, "c" + wish + " " + str(min(i, 4)), "d" + wish + " " + str(min(len(T) - 1 - i, 3)), "e" + c[-3:], "f" + c[:3], "g" + wish + " " + a + " " + b, "h" + a, "i" + e]
    return [fnv(f) % TB for f in F]
def fit_marks(tr, ep=8):
    X, Y = [], []
    for w, s in tr:
        W = words(s); T = [key(x) for x, _ in W]
        for i, (_, t) in enumerate(W): X.append(marks(T, i, w)); Y.append(TAGS.index(t))
    X, Y = torch.tensor(X), torch.tensor(Y); m = torch.nn.EmbeddingBag(TB, len(TAGS), mode="sum"); m.weight.data.zero_(); o = torch.optim.Adam(m.parameters(), lr=.03)
    for e in range(ep):
        for g in o.param_groups: g["lr"] = .03 * (1 - e / ep)
        for b in torch.randperm(len(Y)).split(512): l = torch.nn.functional.cross_entropy(m(X[b]), Y[b]) + 2e-6 * (m.weight ** 2).sum(); o.zero_grad(); l.backward(); o.step()
    return m
def mark(m, s, wish):
    W = [w for w, _ in words(s)]; T = [key(w) for w in W]; z = m(torch.tensor([marks(T, i, wish) for i in range(len(T))])).detach().numpy() if T else np.zeros((0, len(TAGS))); return best(z)
def best(z):
    """the likeliest marks in a row: an I only after its own B or I"""
    n, k = z.shape
    if not n: return []
    ok = np.array([[0 if TAGS[j][0] != "I" or i and TAGS[i][1:] == TAGS[j][1:] else -1e9 for j in range(k)] for i in range(k)]); s = z[0] + ok[0]; back = []
    for t in range(1, n): a = s[:, None] + ok; back.append(a.argmax(0)); s = a.max(0) + z[t]
    p = [int(s.argmax())]
    for b in reversed(back): p.append(int(b[p[-1]]))
    return [TAGS[i] for i in reversed(p)]
def pack(a):
    s = np.abs(a).max() / 127; return {"k": float(s), "b": base64.b64encode(np.clip(np.round(a / s), -127, 127).astype(np.int8).tobytes()).decode()}

if __name__ == "__main__":
    A = sys.argv[1:]; out = pathlib.Path(A[A.index("--out") + 1]) if "--out" in A else OUT; B = D.build(); C = sorted({w for w, _ in B["train_hand"]}); ci = {c: i for i, c in enumerate(C)}; V, Z = vectors(A[0]); T, P = B["train_hand"], B["train_pattern"]
    def learn(T, P): L = T + P; w = [1.5] * len(T) + [1.] * len(P); return fit(L, w, C, V, Z), fit_marks(T * 2 + P), fit_meant(meant(A[0], L), torch.tensor([ci[w] for w, _ in L]), torch.tensor(w), len(C))
    def score(tag, m, g, e):
        for k in ("held_hand", "held_pattern"):
            L_ = B[k]; y = np.array([ci[w] for w, _ in L_]); has = [(w, s) for w, s in L_ if "{" in s]; right = sum(mark(g, s, w) == [t for _, t in words(s)] for w, s in has); a = read(m, L_)
            with torch.no_grad(): b = e(meant(A[0], L_)).softmax(1).numpy()
            for n, p in (("alone", a), ("with the phone's small model", both(a, b))): print(f"{tag} {k}, {n}: wish {(p.argmax(1) == y).mean():.3f} of {len(y)}; sure (0.6) {(p.max(1) >= .6).mean():.2f}, then right {(p.argmax(1) == y)[p.max(1) >= .6].mean():.3f}")
            print(f"{tag} {k}: every slot right {right / len(has):.3f} of {len(has)}")
    m, g, e = learn(T, P); score("held back", m, g, e)
    if "--final" in A: T = T + B["held_hand"]; P = P + B["held_pattern"]; m, g, e = learn(T, P)
    j = {"v": 1, "dim": DIM, "hb": HB, "tb": TB, "wishes": C, "tags": TAGS, "words": " ".join(V), "W": pack(m.w.weight.detach().numpy()[1:]), "N": pack(m.n.weight.detach().numpy()), "O": pack(m.o.weight.detach().numpy()), "B": [round(float(x), 4) for x in m.o.bias.detach().numpy()], "T": pack(g.weight.detach().numpy()), "E": pack(e.weight.detach().numpy()), "EB": [round(float(x), 4) for x in e.bias.detach().numpy()]}
    out.write_text(json.dumps(j, separators=(",", ":"))); print(out, round(out.stat().st_size / 1e6, 2), "MB", "learned from", len(T) + len(P))
