"""Sanity checks for research/discretion/atlas.py (NQ Market Atlas). Fast (< 30 s): synthetic bars + the stored facts.json.

    python -X utf8 -m pytest -q tests/test_discretion_atlas.py      or      python -X utf8 tests/test_discretion_atlas.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "research", "discretion"), os.path.join(ROOT, "research", "structure")):
    if p not in sys.path:
        sys.path.insert(0, p)
import atlas as A  # noqa: E402


def test_open_type_drive_up():
    o = np.array([100, 101, 103, 105, 107, 109.0])
    h, l, c = o + 1.5, o - 0.05, o + 1.4
    assert A.open_type(o, h, l, c) == ("OD", 1)


def test_open_type_auction():
    o = np.array([100, 102, 98, 101, 99, 100.0])
    h, l, c = o + 2, o - 2, o
    assert A.open_type(o, h, l, c)[0] == "OA"


def test_interact_break_and_hold():
    # level 105 approached from below, then all closes above it for 30 min
    c = np.array([100, 103, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123.0])
    o = np.r_[99.5, c[:-1]]
    h, l = np.maximum(o, c) + 0.5, np.minimum(o, c) - 0.5
    r = A.interact(o, h, l, c, 0, 105.0, 10.0)
    assert r["touch"] == 1 and r["hold15"] == 1 and r["hold30"] == 1 and r["rej30"] == 0
    assert r["ft_hold_pts"] > 0 and abs(r["ft_hold"] - r["ft_hold_pts"] / 10.0) < 1e-12


def test_interact_reject_and_untouched():
    c = np.array([100, 103, 104, 102, 101, 100, 99, 98, 97, 96, 95, 94, 93, 92, 91, 90, 89, 88, 87, 86.0])
    o = np.r_[99.5, c[:-1]]
    h, l = np.maximum(o, c) + 1.5, np.minimum(o, c) - 0.5
    r = A.interact(o, h, l, c, 0, 105.0, 10.0)
    assert r["touch"] == 1 and r["rej30"] == 1 and r["hold30"] == 0
    assert A.interact(o, h, l, c, 0, 200.0, 10.0)["touch"] == 0


def test_judges():
    assert A.judge_base("rate", 0.45, 500, 0.47, 400, 30)[0]
    assert not A.judge_base("rate", 0.45, 500, 0.60, 400, 30)[0]
    # lift +12 pts LEARN, +10 pts CHECK, significant -> stable; sign flip -> not
    assert A.judge_edge("rate", 0.57, 300, 0.45, 0.57, 200, 0.47, 30, 4.0)[0]
    assert not A.judge_edge("rate", 0.57, 300, 0.45, 0.40, 200, 0.47, 30, 4.0)[0]
    assert not A.judge_edge("rate", 0.57, 20, 0.45, 0.57, 200, 0.47, 30, 4.0)[0]


def test_facts_file_shape():
    path = os.path.join(ROOT, "research", "discretion", "facts.json")
    d = json.load(open(path, encoding="utf-8"))
    F = d["facts"]
    assert len(F) > 500 and d["summary"]["n_stable"] > 0
    for f in F:
        assert {"id", "area", "condition", "outcome", "learn", "check", "base", "stable", "note"} <= set(f)
    ids = [f["id"] for f in F]
    assert len(ids) == len(set(ids)), "duplicate fact ids"
    # placebo must find far fewer stable edges than the real data
    s = d["summary"]
    assert max(s["placebo_edge_stable"]) < s["edge_stable"]
    # every stable fact has enough samples in both periods
    for f in F:
        if f["stable"] and f["kind"] != "band":
            assert f["learn"]["n"] >= 20 and f["check"]["n"] >= 20, f["id"]


if __name__ == "__main__":
    for k, fn in list(globals().items()):
        if k.startswith("test_"):
            fn()
    print("ok")
