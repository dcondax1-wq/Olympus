import numpy as np
def rnd(x):
    if isinstance(x, dict): return {str(k): rnd(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [rnd(v) for v in x]
    if isinstance(x, (float, np.floating)): return None if not np.isfinite(x) else (round(float(x), 4) if abs(x) > 1e-3 or x == 0 else float(f"{x:.2e}"))
    return int(x) if isinstance(x, np.integer) else x
def dedupe(X): return X.sort_values(["b", "px"]).drop_duplicates(["b", "d", "ctl", "draw"])
def split(E): y = E.day.str[:4]; return E[y < "2026"], E[y >= "2026"]
