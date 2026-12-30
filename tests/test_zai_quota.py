#!/usr/bin/env python3
"""Unit tests for the zai-quota token-window label logic (INFRAS-076).

Loads bin/zai-quota as a module (it has no .py suffix) and exercises
learn_and_disambiguate against synthetic reset histories. The real
~/.local/state history file is never touched: tests point HISTORY_PATH
at a temp directory.
"""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
from importlib.machinery import SourceFileLoader
from pathlib import Path

HOUR = 3_600_000
DAY = 24 * HOUR

BIN = Path(__file__).resolve().parent.parent / "bin" / "zai-quota"
loader = SourceFileLoader("zq_test_target", str(BIN))
spec = importlib.util.spec_from_loader(loader.name, loader)
zq = importlib.util.module_from_spec(spec)
loader.exec_module(zq)

TMP = tempfile.mkdtemp(prefix="zai-quota-test-")


def entry(unit, number, nrt, pct=50):
    return {"type": "TOKENS_LIMIT", "unit": unit, "number": number,
            "label": "5-hour window", "used_pct": pct,
            "next_reset_epoch_ms": nrt, "next_reset_local": "t",
            "resets_in": "1h 00m", "remaining_pct": 100 - pct}


def with_history(records):
    zq.HISTORY_PATH = os.path.join(TMP, f"h{len(records)}.json")
    zq.save_history(records)
    return zq.HISTORY_PATH


def case_learned():
    """Rolling (1h gaps) vs fixed (7d gaps) resolves the collision."""
    with_history({"6x1": {"nrts": [1000, 1000 + HOUR]},
                  "3x5": {"nrts": [1000, 1000 + 7 * DAY]}})
    a = entry(6, 1, 2000)
    b = entry(3, 5, 1000 + 7 * DAY + 1000)  # 1s drift on the weekly reading
    zq.learn_and_disambiguate([a, b])
    assert (a["label"], b["label"]) == ("5-hour window", "weekly window"), \
        (a["label"], b["label"])
    print("ok: learned collision resolves")


def case_unlearned():
    """No history: honest generic labels, never a wrong guess."""
    with_history({})
    a = entry(6, 1, 3000)
    b = entry(3, 5, 4000)
    zq.learn_and_disambiguate([a, b])
    assert "5-hour window" not in {a["label"], b["label"]}, \
        (a["label"], b["label"])
    print("ok: unlearned collision stays honest")


def case_one_verdict():
    """One proven rolling window decides the pair (z.ai has exactly two)."""
    with_history({"6x1": {"nrts": [1000, 1000 + HOUR]}})
    a = entry(6, 1, 5000)
    b = entry(3, 5, 6000)
    zq.learn_and_disambiguate([a, b])
    assert (a["label"], b["label"]) == ("5-hour window", "weekly window"), \
        (a["label"], b["label"])
    print("ok: one rolling verdict decides the pair")


def case_sparse_sampling():
    """Daily sampling of the rolling window puts distinct reset times ~25h
    apart (24h between samples, +/- up to 5h of reset offset): that sits in
    the dead zone, so the verdict stays unknown and labels stay honest."""
    with_history({"6x1": {"nrts": [1000 + 1 * HOUR, 1000 + 24 * HOUR + 2 * HOUR]}})
    a = entry(6, 1, 1000 + 48 * HOUR + 3 * HOUR)
    b = entry(3, 5, 6000)
    zq.learn_and_disambiguate([a, b])
    assert "5-hour window" not in {a["label"], b["label"]}, \
        (a["label"], b["label"])
    print("ok: sparse sampling stays honest")


def case_no_collision():
    """A lone 5-hour window keeps its heuristic label."""
    with_history({})
    a = entry(5, 1, 3000, pct=10)
    zq.learn_and_disambiguate([a])
    assert a["label"] == "5-hour window", a["label"]
    print("ok: no collision leaves the heuristic label")


def case_drift():
    """Sub-hour reset drift replaces the stored reading, never appends."""
    path = with_history({})
    a = entry(3, 5, 1000)
    b = entry(6, 1, 2000)
    zq.learn_and_disambiguate([a, b])
    a2 = entry(3, 5, 1500)
    b2 = entry(6, 1, 2500)
    zq.learn_and_disambiguate([a2, b2])
    stored = json.load(open(path))
    assert len(stored["3x5"]["nrts"]) == 1, stored
    assert stored["3x5"]["nrts"][0] == 1500, stored
    assert stored["6x1"]["nrts"] == [2500], stored
    print("ok: sub-hour drift replaces")


def case_malformed_history():
    """A hand-edited or truncated history file must not crash."""
    zq.HISTORY_PATH = os.path.join(TMP, "bad.json")
    with open(zq.HISTORY_PATH, "w") as f:
        json.dump({"3x5": {"bogus": True}, "6x1": [1, 2]}, f)
    a = entry(3, 5, 4000)
    b = entry(6, 1, 5000)
    zq.learn_and_disambiguate([a, b])  # must not raise
    assert "5-hour window" not in {a["label"], b["label"]}
    print("ok: malformed history tolerated")


def case_non_integer_history():
    """String or boolean values inside nrts are dropped, not crash fodder."""
    zq.HISTORY_PATH = os.path.join(TMP, "strs.json")
    with open(zq.HISTORY_PATH, "w") as f:
        json.dump({"6x1": {"nrts": ["not-a-number", True, 1000, 1000 + HOUR]},
                   "3x5": {"nrts": [1000, 1000 + 7 * DAY]}}, f)
    a = entry(6, 1, 2000)
    b = entry(3, 5, 1000 + 7 * DAY + 1000)
    zq.learn_and_disambiguate([a, b])  # must not raise
    assert (a["label"], b["label"]) == ("5-hour window", "weekly window"), \
        (a["label"], b["label"])
    print("ok: non-integer history filtered")


def case_fresh_directory():
    """A first run with no state directory must still record and save."""
    zq.HISTORY_PATH = os.path.join(TMP, "nested", "deep", "window-history.json")
    a = entry(6, 1, 3000)
    b = entry(3, 5, 4000)
    zq.learn_and_disambiguate([a, b])  # must not raise
    stored = json.load(open(zq.HISTORY_PATH))
    assert stored["6x1"]["nrts"] == [3000], stored
    print("ok: fresh directory created and recorded")


if __name__ == "__main__":
    try:
        case_learned()
        case_unlearned()
        case_one_verdict()
        case_sparse_sampling()
        case_no_collision()
        case_drift()
        case_malformed_history()
        case_non_integer_history()
        case_fresh_directory()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print("ALL PASS")
