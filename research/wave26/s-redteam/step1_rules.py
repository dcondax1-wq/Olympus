"""the rules under attack, shared by the steps"""
from rt import *
m = Mkt("NQ"); es = Mkt("ES")
nd = news_days()
vix = [r.split(",") for r in open(os.path.join(ROOT, "data", "VIX_1d.csv")).read().split()[1:]]
vd, vc = np.array([dn(r[0]) for r in vix]), np.array([float(r[4]) for r in vix])
def vixflat(m, k):
    j = int(np.searchsorted(vd, m.days[k])) - 1
    return j > 0 and abs(vc[j] / vc[j - 1] - 1) <= 0.05
R = {"C1_IBX": lambda m, k: [] if int(m.days[k]) in nd else ib_ext(m, k)[:1],
     "C2_IB1214": lambda m, k: [x for x in ib_ext(m, k, False) if 720 <= m.M[x[1]] + 5 < 840],
     "C3_ODflat": lambda m, k: open_drive(m, k) if vixflat(m, k) else [],
     "C4_OD": open_drive, "C5_PO3": po3, "C7_O5": o5, "C8_ACDA": lambda m, k: acd(m, k, "A"), "ACDC": lambda m, k: acd(m, k, "C")}
