"""One command, under a minute: python smoke.py. Five made-up days. In them basket flow moves QQQ over the FOLLOWING seconds (planted) and
QQQ's own flow says nothing. The pipeline must find the first and not the second. Also feeds the parser hand-made ITCH messages."""
import numpy as np, os, json, tempfile, subprocess, sys, struct
H = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(); rng = np.random.default_rng(7); n = 25500
def day(d):
    os.makedirs(f"{T}/{d}"); a = np.zeros((n, 16, 19), "f4"); ofi = rng.standard_normal((n, 16)) * 1000; a[:, :, 6] = ofi; a[:, :, 8] = 500 + rng.standard_normal((n, 16)) * 50; a[:, :, 9] = 500; a[:, :, 18] = rng.uniform(-1, 1, (n, 16))
    com = rng.standard_normal(n) * .2; b = ofi[:, 1:].mean(1) / 1000 * np.sqrt(15); r = com + .05 * np.concatenate([[0], b[:-1]])
    R = np.column_stack([r] + [com + rng.standard_normal(n) * .3 for _ in range(15)]); m = 600 * np.exp(np.cumsum(R, 0) / 1e4); a[:, :, 0] = m - .01; a[:, :, 1] = m + .01
    a.tofile(f"{T}/{d}/sec.bin"); np.repeat(m, 10, 0).astype("f4").tofile(f"{T}/{d}/mid100.bin"); json.dump({}, open(f"{T}/{d}/meta.json", "w"))
for d in "S112825-v50 S120825-v50 S120925-v50 S121025-v50 S121125-v50 S121225-v50 S121625-v50".split(): day(d)
p = subprocess.run([sys.executable, H + "/analyze.py", T], capture_output=True, text=True); assert p.returncode == 0, p.stderr[-2000:]
s = json.load(open(T + "/stats.json"))["tests"]; a, d = s["Q1 A H1"], s["Q1 D H1"]; print("planted A:", a["mean"], a["p"], "| empty D:", d["mean"], d["p"]); assert a["p"] < .001 and a["mean"] > .1 and abs(d["mean"]) < .02
# parser: bid 100 @ 600.00, ask 200 @ 600.02; a trade hits the bid for 40 -> SELL aggressor; then the rest is cancelled
def msg(ty, t, body): b = ty + struct.pack(">HH", 7, 0) + int(t * 1e9).to_bytes(6, "big") + body; return struct.pack(">H", len(b)) + b
A = lambda t, r, s, q, px: msg(b"A", t, struct.pack(">Q", r) + s + struct.pack(">I", q) + b"QQQ     " + struct.pack(">I", round(px * 1e4)))
t = 36000; x = msg(b"R", 100, b"QQQ     " + b"\0" * 20) + A(t + .1, 1, b"B", 100, 600) + A(t + .2, 2, b"S", 200, 600.02) + A(t + .3, 3, b"B", 50, 599.99) + msg(b"E", t + 1.5, struct.pack(">QIQ", 1, 40, 9)) + msg(b"D", t + 2.5, struct.pack(">Q", 1)) + msg(b"U", t + 3.5, struct.pack(">QQII", 2, 4, 70, 6000100))
o = T + "/p"; os.makedirs(o); subprocess.check_call(["g++", "-O2", "-std=c++17", "-o", T + "/itch", H + "/itch.cpp"]); subprocess.run([T + "/itch", o], input=x, check=True)
r = np.fromfile(o + "/sec.bin", "f4").reshape(-1, 16, 19)[3600:3604, 0]; exp = [(600, 600.02, 100, 200), (600, 600.02, 60, 200), (599.99, 600.02, 50, 200), (599.99, 600.01, 50, 70)]
assert np.allclose(r[:, :4], exp, atol=1e-3) and r[1, 9] == 40 and r[1, 8] == 0 and r[1, 6] == -40 and r[2, 6] == -60 and r[3, 6] == -70, r
print("parser OK; smoke OK")
