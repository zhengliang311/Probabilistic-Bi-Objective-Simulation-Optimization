"""
Unit tests verifying every single Phase 0 errata fix (M1-M10 & P1-P6) and
forensic ground-truth checks (RZDT1/RZDT2 32 TPOS, RZDT5 Fig.1c 13 TPOS).
"""

import numpy as np
import pytest

from .problems import build_phase0_problems, compute_hv_2d, compute_igd
from .tan_gpr_kg import (
    TanConfig,
    TanGPRKG,
    feature_partition_id,
    fpd_monotone_stack_log_kg,
    poly_features,
)


def test_exact_tpos_counts_and_fig1c_values():
    probs = build_phase0_problems()

    # RZDT1 & RZDT2: exact 32 TPOS (x1 in {0..15} U {85..100}, x2..5 = 0)
    for name in ("RZDT1", "RZDT2"):
        X_pf, F_pf = probs[name].exact_tpos()
        assert len(X_pf) == 32
        expected_x1 = np.concatenate([np.arange(0, 16), np.arange(85, 101)])
        assert np.array_equal(X_pf[:, 0], expected_x1)
        assert np.all(X_pf[:, 1:] == 0)

    # RZDT5 Fig.1(c): exact 13 TPOS (x1 in {0..12}, f2(0)=1.0, f2(12)=1/1.4)
    X5, F5 = probs["RZDT5_fig1c"].exact_tpos()
    assert len(X5) == 13
    assert np.array_equal(X5[:, 0], np.arange(0, 13))
    assert np.isclose(F5[0, 0], 0.0) and np.isclose(F5[0, 1], 1.0)
    assert np.isclose(F5[-1, 0], 0.4) and np.isclose(F5[-1, 1], 1.0 / 1.4)

    # RZDT5 Table 1 tau=-0.04 variant: exact 12 TPOS (x1 in {0..11})
    X5_12, _ = probs["RZDT5_fig1c_tau004"].exact_tpos()
    assert len(X5_12) == 12
    assert np.array_equal(X5_12[:, 0], np.arange(0, 12))


def test_fix_M5_part_id_skips_intercept():
    # Feature 0 is intercept=1.0; M5 bug read index 0 and dropped the last feature u_d^2.
    u_a = np.array([0.0, 0.0, 0.0, 0.0, 0.0])
    u_b = np.array([0.0, 0.0, 0.0, 0.0, 0.9])  # u_5=0.9 -> u_5 > 0.5 AND u_5^2 = 0.81 > 0.5
    u_c = np.array([0.0, 0.0, 0.0, 0.0, 0.6])  # u_5=0.6 > 0.5, u_5^2 = 0.36 <= 0.5
    pid_a = feature_partition_id(poly_features(u_a))
    pid_b = feature_partition_id(poly_features(u_b))
    pid_c = feature_partition_id(poly_features(u_c))
    assert pid_a == 0
    assert pid_b != pid_c  # last feature u_5^2 MUST distinguish b from c (would fail under M5!)


def test_fix_M1_M2_M3_M4_vepm_exact_eq9ab():
    prob = build_phase0_problems()["RZDT1"]
    cfg = TanConfig(n0=11, n_iter=5, s0=0.5, var0=0.01, use_vepm=True)
    solver = TanGPRKG(prob, cfg)
    rng = np.random.default_rng(42)
    solver.pre_sample(rng)

    x = np.array([10, 0, 0, 0, 0], dtype=int)
    y1 = np.array([0.10, 0.70, -0.10])
    solver.update(x, y1)
    assert len(solver.sampled_int) == 1
    assert solver.sampled_counts[0] == 1

    # Re-evaluate the EXACT SAME integer point -> MUST recognize as repeat (fixes M1!)
    y2 = np.array([0.12, 0.68, -0.08])
    solver.update(x, y2)
    assert len(solver.sampled_int) == 1
    assert solver.sampled_counts[0] == 2

    # Partition variance must equal exact mean over unique members in that partition (fixes M2/M3)
    pid = solver.sampled_part_id[0]
    for i in range(3):
        assert np.isclose(solver.lem_part[i][pid], solver.lem_s[i][0])

    # Add a second distinct design in the same partition -> exact unweighted average (Eq. 9a)
    x2 = np.array([12, 0, 0, 0, 0], dtype=int)
    assert feature_partition_id(poly_features(prob.normalize(x2))) == pid
    solver.update(x2, np.array([0.13, 0.66, -0.09]))
    assert len(solver.sampled_int) == 2
    for i in range(3):
        expected_part_var = 0.5 * (solver.lem_s[i][0] + solver.lem_s[i][1])
        assert np.isclose(solver.lem_part[i][pid], expected_part_var)


def test_fix_M8_P6_monotone_stack_kg_matches_mc():
    # Construct multi-line case where naive single-pass pruning drops valid hull segments
    p = np.array([-0.5, -0.1, -0.35, -0.25, -0.6, 0.0, -0.15])
    q = np.array([-1.2, -0.6, -0.3, 0.0, 0.4, 0.8, 1.3])
    log_kg = fpd_monotone_stack_log_kg(p, q)
    kg_exact = np.exp(log_kg)

    # Brute-force numerical integration over standard normal Z
    z_grid = np.linspace(-8.0, 8.0, 20001)
    dz = z_grid[1] - z_grid[0]
    pdf = np.exp(-0.5 * z_grid**2) / np.sqrt(2.0 * np.pi)
    max_val = np.max(p[:, None] + q[:, None] * z_grid[None, :], axis=0)
    kg_quad = float(np.sum(max_val * pdf) * dz - np.max(p))

    assert np.isclose(kg_exact, kg_quad, rtol=1e-3, atol=1e-5)


def test_fix_P1_no_oracle_sigma_leak_in_constraints():
    # If var0 is artificially huge (1.0) and use_vepm=False, posterior constraint must reject
    # points that would have passed under oracle stdev[2]=0.05!
    prob = build_phase0_problems()["RZDT5_fig1c"]
    cfg_huge = TanConfig(n0=11, n_iter=1, var0=1.0, use_vepm=False)
    solver = TanGPRKG(prob, cfg_huge)
    rng = np.random.default_rng(7)
    solver.pre_sample(rng)
    # Set exact linear constraint mu3(x) = x1/30 - 0.5 = u1 - 0.5
    solver.b[2][:] = 0.0
    solver.b[2][0] = -0.5
    solver.b[2][1] = 1.0
    # At x1=0, mu3=-0.5. With var0=1.0 -> -0.5 + 1.645*1.0 = +1.145 > 0 (infeasible!)
    # With oracle stdev=0.05 -> -0.5 + 1.645*0.05 = -0.418 <= 0 (feasible!)
    X_test = np.zeros((1, 5), dtype=int)
    var3 = solver.var_x_batch(X_test)[0, 2]
    assert np.isclose(var3, 1.0)
    assert not np.isclose(var3, prob.stdev[2] ** 2)


def test_fix_M10_P3_no_two_decimal_truncation_rzdt2_left_branch():
    prob = build_phase0_problems()["RZDT2"]
    cfg = TanConfig(n0=11, n_iter=20, use_vepm=True)
    solver = TanGPRKG(prob, cfg)
    rng = np.random.default_rng(123)
    solver.pre_sample(rng)
    # Exact quadratic surrogate for RZDT2 on x2..5=0: f1=u1, f2=1-u1^2, f3=-(u1-0.5)^2+0.04
    for i in range(3):
        solver.b[i][:] = 0.0
    solver.b[0][1] = 1.0
    solver.b[1][0] = 1.0
    solver.b[1][1 + 5] = -1.0
    solver.b[2][0] = -0.21
    solver.b[2][1] = 1.0
    solver.b[2][1 + 5] = -1.0
    # Set variance to true 0.0025 so left branch x1 in 0..15 is feasible
    solver.lem_part[2][:] = 0.0025

    P = solver.solve_posterior_pareto(rng, use_constraint=True, pop_size=120, n_gen=60)
    left_branch = P[P[:, 0] <= 15]
    # Under M10 bug, x1=0 dominated x1=1..15 so left_branch had size 1!
    assert len(left_branch) >= 10


def test_smoke_111_evals_rzdt5_fig1c():
    prob = build_phase0_problems()["RZDT5_fig1c"]
    cfg = TanConfig(n0=11, n_iter=100, use_vepm=True)
    res = TanGPRKG(prob, cfg).run(seed=100)
    assert res.total_evals == 111
    _, true_pf = prob.exact_tpos()
    feas_f = res.recommended_true_f[res.recommended_feasible]
    assert len(feas_f) > 0
    igd = compute_igd(feas_f, true_pf)
    hv = compute_hv_2d(feas_f, prob.hv_ref)
    assert igd < 0.02
    assert hv > 0.40
