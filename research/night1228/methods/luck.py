"""How often luck alone looks like R1 / R7: made-up no-edge strategies that clear the other three rules with t at least T."""
import numpy as np, pandas as pd, os, core as K
D = pd.read_csv(os.path.join(K.HERE, "sims.csv.gz")); H = D[D["shape"] == "H"]; b = (H.net26 > 0) & (H.ptw <= .05) & (H.wo10 > 0)
for T in (1.0, 2.0, 2.3, 2.7, 3.0): print(T, {c: round(100 * float((b & (H.t >= T))[(H.cell == c) & (H.tpw >= 3)].mean()), 1) for c in ("PF1.00", "best of 10", "best of 50", "best of 200", "PF1.10", "PF1.20", "PF1.30", "dies 2025")})
