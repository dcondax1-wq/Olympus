import json, os, sys
import numpy as np
import pandas as pd
G = np.dtype([("t","<i8")]+[(c,"<i4") for c in "bid ask bs as_ bn an d10b d10a d20b d20a d40b d40a buy sell nbuy nsell sbuy ssell lbuy lsell ofi addb adda canb cana refb refa nadd ncan nmod bigb biga hi2 lo2".split()]+[("sprint","<f4"),("cb","<f4",6),("cs","<f4",6)])
T = np.dtype([("t","<i8")]+[(c,"<i4") for c in "side vol p0 p1 n stop rest".split()]+[("age","<i8")]+[(c,"<i4") for c in "bid ask bs as_ prevpx bid1 ask1".split()]+[("oid","<i8")])
L = np.dtype([("t0","<i8"),("t1","<i8")]+[(c,"<i4") for c in "side size maxshown dist0 dist1 nmod nmove filled refills end snap".split()])
F = np.dtype([("t","<i8"),("tq","<i8")]+[(c,"<i4") for c in "side px sz bid ask stop_agg shown".split()])
E = np.dtype([("t0","<i8"),("t1","<i8")]+[(c,"<i4") for c in "side px d0 vol can add ref end".split()])
H = np.dtype([("t","<i8")]+[(c,"<i4") for c in "side px V left d0".split()]+[("t0","<i8")])
K = np.dtype([("t","<i8")]+[(c,"<i4") for c in "side px sz dist bid ask".split()]+[("oid","<i8"),("isnew","<i4")])
S = 1_000_000_000
OPEN = 1787522400 * S                      # Sun 18:00 ET
RTH0, RTH1 = 1787578200 * S, 1787601600 * S  # Mon 09:30 and 16:00 ET
FEE = 0.95                                 # points per micro round trip ($1.90 at $2 a point)
BRIEF = FEE + 0.5                          # brief: plus 1 tick each fill
HZ = [1, 2, 5, 10, 30, 60, 120, 300, 600, 900]
def load(d, name, dt): return np.fromfile(os.path.join(d, name + ".bin"), dt)
def q(x, p=(10, 50, 90, 99)): return {f"p{k}": round(float(np.percentile(x, k)), 4) for k in p} if len(x) else {}
