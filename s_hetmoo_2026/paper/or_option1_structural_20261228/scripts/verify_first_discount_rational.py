"""Verify exact first-discount arithmetic, moving-geometry drop, Study 1 bounds, and CHT instrumentation."""

import importlib.util
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np


REPO = Path(__file__).resolve().parents[4]
ROOT = Path(__file__).resolve().parents[3]
VERIF = ROOT / "s_hetmoo_cov" / "verification"
DIAG = REPO / "workflow" / "03_diagnosis" / "batch_016_rpr_hetkg_stageA0_profile_and_build" / "hpc_stageA0_p6_outputs"


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = mod
    spec.loader.exec_module(mod)
    return mod


def verify_first_discount():
    beta = Fraction(1, 4)
    c = Fraction(3, 4)
    lam = Fraction(3)
    p_star = Fraction(7, 8)
    gamma = Fraction(1, 2)
    for k in range(2, 9):
        geometry = tuple((Fraction(j, k + 1), Fraction(k + 1 - j, k + 1))
                         for j in range(1, k + 1))
        assert len(geometry) == k
        assert all(x + y == 1 for x, y in geometry)
        overlap = Fraction(1, (k + 1) ** 2)
        jump = (lam - gamma) * (1 - p_star) * overlap
        assert jump == Fraction(5, 16 * (k + 1) ** 2)
        assert -jump / 2 == -Fraction(5, 32 * (k + 1) ** 2)
    assert beta == 1 - c


def verify_reconciliation_and_study1_bounds():
    source = DIAG / "A0_3b_merged_MG_B800.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    pooled = data["regret"]["levels"][1]["relative_loss"] * 100
    assert f"{pooled:.2f}" == "10.20"
    quarter = next(row for row in data["fractions"] if row["fraction"] == 0.25)
    level = next(row for row in quarter["levels"] if row["samples_per_scramble"] == 1024)
    single_loss = 100 * level["loss"] / level["best"]["gain"]
    assert f"{single_loss:.2f}" == "50.79"
    losses = [next(row for row in entry["levels"] if row["samples_per_scramble"] == 1024)["loss"]
              for entry in data["fractions"]]
    share = 100 * level["loss"] / sum(losses)
    assert f"{share:.2f}" == "89.87"
    assert level["best"]["site"] == 226 and level["best"]["b"] == 1
    assert level["chosen"]["site"] == 1755 and level["chosen"]["b"] == 2

    ab = json.loads((VERIF / "attribution_mg.json").read_text(encoding="utf-8"))
    base = ab["pre_state"]
    lev = next(v for v in ab["levels"] if v["samples_per_scramble"] == 1024)
    raw = {k: np.asarray(v, dtype=float) * 1e6 for k, v in lev["raw"].items()}
    d_leg = (raw["leg_226"] - raw["leg_1755"]).mean()
    d_lock = (raw["locked_226"] - raw["locked_1755"]).mean()
    d_w = (raw["w_226"] - raw["w_1755"]).mean()
    lock_share = 100.0 * (d_lock - d_leg) / (d_w - d_leg)
    assert f"{lock_share:.2f}" == "98.91"
    base_shift = -0.5 * (base["locked"] - base["leg"]) * 1e6
    post_shift = (d_lock - d_leg) - base_shift
    assert f"{base_shift:.2f}" == "1037.23"
    assert f"{post_shift:.2f}" == "-1475.35"
    gap0 = (base["w"] - base["locked"]) * 1e6
    hi = gap0 + raw["w_226"] - raw["locked_226"]
    lo = -gap0 - (raw["w_1755"] - raw["locked_1755"])
    bmin = (raw["leg_226"] - raw["leg_1755"]) - (raw["locked_226"] - raw["locked_1755"]) - 0.75 * hi
    bmax = (raw["leg_226"] - raw["leg_1755"]) - (raw["locked_226"] - raw["locked_1755"]) - 0.75 * lo
    assert f"{bmin.mean():.2f}" == "301.12"
    assert math.floor(bmin.mean() * 100.0) / 100.0 == 301.11
    assert math.ceil(bmax.mean() * 100.0) / 100.0 == 578.73
    assert f"{100.0 * bmin.mean() / d_leg:.2f}" == "79.60"
    locked_lo = ((raw["locked_226"] - raw["locked_1755"]) + lo).mean()
    locked_hi = ((raw["locked_226"] - raw["locked_1755"]) + hi).mean()
    assert math.floor(locked_lo * 100.0) / 100.0 == -247.32
    assert math.ceil(locked_hi * 100.0) / 100.0 == 122.84


def verify_moving_geometry_and_cht():
    cov = _load(ROOT / "s_hetmoo_cov" / "coverage_dp.py")
    leg = _load(ROOT / "s_hetmoo_v8" / "pareto_dp_v8.py")
    eps = 1.0 / 64.0
    w0 = cov.solve_coverage_all_deletions([[0.2, 0.2], [0.2 - eps, 0.5]], [0.875, 1.0], 0.25).value
    w_lo = cov.solve_coverage_all_deletions([[0.2, 0.2], [0.2 - 3 * eps, 0.5]], [0.875, 1.0], 0.25).value
    w_hi = cov.solve_coverage_all_deletions([[0.2, 0.2], [0.2 + eps, 0.5]], [0.875, 1.0], 0.25).value
    assert abs(0.5 * (w_lo + w_hi) - w0 + 0.06) < 1e-13

    rng = np.random.default_rng(1705)
    real_hull = leg._hull
    unit_calls = 0

    def count_unit(slopes, intercepts, queries):
        nonlocal unit_calls
        unit_calls += 1
        return real_hull(slopes, intercepts, queries)

    leg._hull = count_unit
    try:
        for m in (25, 50, 100, 200, 400, 600):
            x = np.arange(1, m + 1) / (m + 1)
            for f in (np.column_stack((x, 1.0 - x)), rng.random((m, 2))):
                p = rng.uniform(0.75, 1.0, m)
                leg.solve_robust_pareto_all_deletions(f, p)
    finally:
        leg._hull = real_hull
    assert unit_calls == 0

    rng2 = np.random.default_rng(720)
    dense_calls = dense_deletions = 0

    def check_hull(slopes, intercepts, queries):
        nonlocal dense_calls
        vals, ids = real_hull(slopes, intercepts, queries)
        direct_max = (queries[:, None] * slopes + intercepts).max(axis=1)
        np.testing.assert_array_equal(vals, direct_max)
        dense_calls += 1
        return vals, ids

    leg._hull = check_hull
    try:
        for m in (140, 180, 194):
            for k in range(8):
                f = np.column_stack([np.arange(m), np.arange(m)[::-1]])
                if k % 2:
                    f += rng2.integers(-1, 2, size=f.shape)
                f = f.astype(float) / 1024.0
                p = 0.75 + rng2.integers(0, 4, m) / 16.0
                perm = rng2.permutation(m)
                a = leg.solve_robust_pareto_all_deletions(f[perm], p[perm])
                b = leg.solve_robust_pareto_cubic(f[perm], p[perm])
                assert a.lower == b.lower
                np.testing.assert_array_equal(a.deletion_values, b.deletion_values)
                dense_deletions += m
    finally:
        leg._hull = real_hull
    assert dense_calls == 2988 and dense_deletions == 4112


if __name__ == "__main__":
    verify_first_discount()
    verify_reconciliation_and_study1_bounds()
    verify_moving_geometry_and_cht()
    print(
        "PASS: first-discount k=2..8; MG reconciliation (10.20%, 50.79%, 89.87%); "
        "Study 1 outward bounds ([301.11, 578.73], [-247.32, +122.84], 79.60%, 98.91% locked); moving-geometry -0.06; "
        "CHT scaling 0/12 hull calls and 2,988/4,112 dense-chain checks."
    )
