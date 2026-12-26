"""s-search: a plain MFFU Builder eval on resampled days (closed-day money only, so real odds are a little worse). Paper research only."""
import numpy as np


def ev(day, target, room, soft, n=4000, cap=120, seed=3):
    """day = daily $; runs of about 5 days in a row are drawn; the floor trails the best close by `room` and stops at start + $100; a day never loses more than `soft`"""
    rng = np.random.default_rng(seed); T = len(day); passed, failed, took = 0, 0, []
    for _ in range(n):
        eq = peak = 0.0; i = int(rng.integers(T))
        for s in range(cap):
            eq += max(day[i], -soft)
            if eq <= min(peak - room, 100): failed += 1; break
            peak = max(peak, eq)
            if eq >= target: passed += 1; took.append(s + 1); break
            i = int(rng.integers(T)) if rng.random() < .2 else (i + 1) % T
    return dict(pass_pct=round(100 * passed / n, 1), fail_pct=round(100 * failed / n, 1), median_sessions=int(np.median(took)) if took else None)
