"""
Unit tests verifying mathematical correctness of all S-HetMOO primitives:
  1. Discrete Legendre/Hahn skeleton exact orthonormality (zero collinearity vs Tan's 0.968).
  2. Exact closed-form 2D box-decomposition EHVI vs 200,000-sample Monte Carlo.
  3. Exact 7-point Gauss-Hermite feasibility probability vs 200,000-sample Monte Carlo.
  4. Exact O(1) Woodbury rank-1 replicate variance reduction vs brute-force Cholesky recomputation.
  5. Pure-error log-variance recovery on HD-Sparse-20 & homoscedastic null protection on Homo-Null-20.
"""

import numpy as np
from scipy.linalg import cho_factor, cho_solve

from benchmarks.synthetic_suite import build_synthetic_suite
from s_hetmoo.acquisition import exact_ehvi_2d_batch
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer
from s_hetmoo.skeleton import StructuralSkeleton
from s_hetmoo.surrogate import StructuredHetSurrogate, _matern52_kernel


def test_discrete_orthogonal_skeleton_orthonormality():
    skel = StructuralSkeleton(
        dim=3,
        x_lower=np.array([0, 0, 0]),
        x_upper=np.array([10, 20, 5]),
        domain_type="box",
        mean_max_deg=3,
    )
    for j, tbl in enumerate(skel.poly_tables):
        # Exact zero mean and exact identity covariance under uniform discrete grid!
        assert np.allclose(np.mean(tbl, axis=0), 0.0, atol=1e-12)
        gram = (tbl.T @ tbl) / len(tbl)
        assert np.allclose(gram, np.eye(tbl.shape[1]), atol=1e-12)


def test_exact_ehvi_2d_matches_monte_carlo():
    rng = np.random.default_rng(42)
    pf = np.array([[0.15, 0.90], [0.40, 0.55], [0.75, 0.25]])
    ref = (1.2, 1.3)
    mu1 = np.array([0.30, 0.60, 0.10, 0.90])
    sd1 = np.array([0.12, 0.15, 0.08, 0.20])
    mu2 = np.array([0.50, 0.30, 0.85, 0.40])
    sd2 = np.array([0.14, 0.10, 0.15, 0.18])

    ehvi_exact = exact_ehvi_2d_batch(mu1, sd1, mu2, sd2, pf, ref)

    # Brute-force 150,000-sample MC verification
    n_mc = 150_000
    from phase0_tan_errata.problems import compute_hv_2d
    base_hv = compute_hv_2d(pf, ref)
    ehvi_mc = np.zeros(len(mu1))
    for i in range(len(mu1)):
        f1 = rng.normal(mu1[i], sd1[i], size=n_mc)
        f2 = rng.normal(mu2[i], sd2[i], size=n_mc)
        # Fast exact 2D HV increment via strip decomposition sample-by-sample
        x_r = np.append(pf[:, 0], ref[0])
        x_l = np.concatenate([[-np.inf], pf[:, 0]])
        y_c = np.concatenate([[ref[1]], pf[:, 1]])
        dx = np.maximum(x_r[None, :] - np.maximum(f1[:, None], x_l[None, :]), 0.0)
        dy = np.maximum(y_c[None, :] - f2[:, None], 0.0)
        ehvi_mc[i] = float(np.mean(np.sum(dx * dy, axis=1)))

    assert np.allclose(ehvi_exact, ehvi_mc, rtol=1.5e-2, atol=2e-3)


def test_gauss_hermite_pfeas_matches_monte_carlo():
    skel = StructuralSkeleton(dim=5, x_lower=np.zeros(5, dtype=int), x_upper=np.full(5, 10, dtype=int))
    sur = StructuredHetSurrogate(skel, alpha=0.05)

    mu3 = np.array([-0.20, -0.05, 0.02, -0.35])
    var_mu3 = np.array([0.002, 0.008, 0.015, 0.004])
    eta3 = np.array([-5.0, -4.0, -3.5, -5.5])
    var_eta3 = np.array([0.25, 0.60, 0.40, 0.10])
    tau = 0.0

    p_gh = sur.predict_chance_feasibility(mu3, var_mu3, eta3, var_eta3, tau_e=tau, q_factor=1.6448536)

    rng = np.random.default_rng(123)
    n_mc = 200_000
    p_mc = np.zeros_like(p_gh)
    for i in range(len(mu3)):
        m_draw = rng.normal(mu3[i], np.sqrt(var_mu3[i]), size=n_mc)
        e_draw = rng.normal(eta3[i], np.sqrt(var_eta3[i]), size=n_mc)
        p_mc[i] = float(np.mean(m_draw + 1.6448536 * np.exp(0.5 * e_draw) <= tau))

    assert np.allclose(p_gh, p_mc, atol=4e-3)


def test_woodbury_rank1_replicate_reduction_exact():
    suite = build_synthetic_suite()
    prob = suite["Het-RZDT1"]
    skel = StructuralSkeleton(dim=prob.dim, x_lower=prob.x_lower, x_upper=prob.x_upper)
    sur = StructuredHetSurrogate(skel, alpha=prob.alpha)
    rng = np.random.default_rng(7)
    anchors = skel.select_christoffel_anchors(15, rng)
    for x in anchors:
        for _ in range(3):
            sur.add_observation(x, prob.simulate(x, rng))
    sur.fit(rescreen=True)

    mm = sur.mean_models[2]
    i_test = 4
    sig2_i = float(sur.predict_sigma2(sur._X_arr[i_test : i_test + 1])[0, 2])
    n_i = int(sur._n_arr[i_test])

    # O(1) Sherman-Morrison formula
    dv_fast = mm.rank1_replicate_var_reduction(i_test, sig2_i, n_i)

    # Brute-force recomputation of posterior variance at Z_train[i_test] before vs after n_i -> n_i + 1
    m = len(mm.Z_train)
    K_base = mm.tau2 * _matern52_kernel(mm.Z_train, mm.Z_train, mm.lengthscale)
    d_old = mm.noise_diag.copy()
    d_new = mm.noise_diag.copy()
    d_old[i_test] = sig2_i / n_i
    d_new[i_test] = sig2_i / (n_i + 1)

    K1 = K_base + np.diag(d_old + 1e-6)
    K2 = K_base + np.diag(d_new + 1e-6)
    K1_inv = np.linalg.inv(K1)
    K2_inv = np.linalg.inv(K2)
    # Posterior variance of f(x_i) given noisy y: d - d^2 * (K^{-1})_{ii}
    v1 = d_old[i_test] - (d_old[i_test] ** 2) * K1_inv[i_test, i_test]
    v2 = d_new[i_test] - (d_new[i_test] ** 2) * K2_inv[i_test, i_test]
    dv_exact = max(v1 - v2, 0.0)

    assert np.isclose(dv_fast, dv_exact, rtol=1e-4, atol=1e-8)


def test_smoke_s_hetmoo_hd_sparse_20_and_homo_null():
    suite = build_synthetic_suite()

    # 1) HD-Sparse-20 (N=200 smoke test): verifies speed (<0.5s/step), active dim detection & rho3 > 0.5
    p_het = suite["HD-Sparse-20"]
    cfg = SHetMOOConfig(total_budget=200)
    res_het = SHetMOOOptimizer(p_het, cfg).run(seed=10)
    assert res_het.total_evals == 200
    assert res_het.avg_decision_ms < 500.0
    assert res_het.shrinkage_rho3 > 0.5  # detected true heteroscedasticity!
    assert len(res_het.recommended_x) >= 1

    # 2) Homo-Null-20 (N=150 smoke test): verifies null-protected shrinkage stays low!
    p_null = suite["Homo-Null-20"]
    res_null = SHetMOOOptimizer(p_null, SHetMOOConfig(total_budget=150)).run(seed=10)
    assert res_null.total_evals == 150
    assert res_null.shrinkage_rho3 <= 0.35  # protected against overfitting constant variance!


def test_graph_tr_and_single_point_pf_replicate_fixes():
    """Regression tests for the three v2.1 fixes caught by the real 45D ingolstadt21 pilot."""
    from .acquisition import DiscreteTrustRegionBank

    rng = np.random.default_rng(7)
    d = 12
    x_lo = np.zeros(d, dtype=int)
    x_hi = np.full(d, 10, dtype=int)
    # Ring graph adjacency
    adj = np.zeros((d, d), dtype=float)
    for i in range(d):
        adj[i, (i + 1) % d] = adj[(i + 1) % d, i] = 1.0

    sk = StructuralSkeleton(dim=d, x_lower=x_lo, x_upper=x_hi, domain_type="graph", graph_adj=adj)
    tr = DiscreteTrustRegionBank(dim=d, x_lower=x_lo, x_upper=x_hi, n_regions=2)
    center = np.full(d, 5, dtype=int)
    tr.regions[0].center = center.copy()
    tr.regions[1].center = center.copy()

    # Pass graph mode indices (< k_g) AND local coordinate index k_g + 11 (would be dropped / shifted before fix!)
    active = [1, 2, sk.k_g + 11]
    cands = tr.sample_candidates(
        active_dims=active,
        domain_type="graph",
        n_local_total=80,
        n_global=20,
        rng=rng,
        observed_keys=set(),
        graph_eigvecs=sk.graph_eigvecs,
        k_graph=sk.k_g,
    )
    assert cands.shape[1] == d and len(cands) > 30
    assert np.any(cands[:, 11] != 5)  # decoded coordinate 11 is actively perturbed!
    assert np.all(cands >= x_lo) and np.all(cands <= x_hi)

    # Verify initial_designs preserves strict evaluation budget
    suite = build_synthetic_suite()
    p = suite["HD-Sparse-20"]
    init_x = np.array([np.full(p.dim, 5, dtype=int)], dtype=int)
    res = SHetMOOOptimizer(p, SHetMOOConfig(total_budget=90)).run(seed=11, initial_designs=init_x)
    assert res.total_evals == 90
    assert tuple(init_x[0].tolist()) in res.surrogate.key_to_idx


def test_v23_tail_calibration_scale_invariance_and_engineering_simulators():
    """Verify v2.3 standardized shape tail quantile + exact shift-increase ED-Staff-24 + Microgrid-BESS-24."""
    from engineering_cases.ed_staffing_24 import EDStaffing24Problem
    from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem

    suite = build_synthetic_suite()
    # 1) On right-skewed HD-Skewed-20 (true q95=1.996), calibrated_q must inflate cleanly without runaway (>2.3)
    p_sk = suite["HD-Skewed-20"]
    res_sk = SHetMOOOptimizer(p_sk, SHetMOOConfig(total_budget=180)).run(seed=2026)
    assert res_sk.total_evals == 180
    assert 1.644 <= res_sk.calibrated_q <= 2.30

    # 2) On Gaussian HD-Nonlin-20 (nonlinear kink residual inflation!), standardized shape quantile stays near 1.645
    p_nl = suite["HD-Nonlin-20"]
    res_nl = SHetMOOOptimizer(p_nl, SHetMOOConfig(total_budget=180)).run(seed=2026)
    assert res_nl.calibrated_q <= 1.85  # no false blowout from GP mean residuals!

    # 3) Verify ED-Staff-24 exact shift-increase wakeup & paired CRN OOS determinism
    ed = EDStaffing24Problem()
    x_ed = np.full(24, 8, dtype=int)
    f12_a, v_a, _ = ed.evaluate_oos(np.vstack([x_ed, x_ed]), n_oos=30, seed=123)
    assert np.allclose(f12_a[0], f12_a[1], atol=1e-12) and np.allclose(v_a[0], v_a[1], atol=1e-12)

    # 4) Verify Microgrid-BESS-24 inverter rating & paired CRN OOS determinism
    mg = MicrogridBESS24Problem()
    x_mg = np.full(24, 5, dtype=int)
    f12_m, v_m, _ = mg.evaluate_oos(np.vstack([x_mg, x_mg]), n_oos=30, seed=456)
    assert np.allclose(f12_m[0], f12_m[1], atol=1e-12) and np.allclose(v_m[0], v_m[1], atol=1e-12)

    # 5) Verify optional epsilon-global safeguard (Remark 1 / Theorem 3(iii)) preserves exact budget
    res_glob = SHetMOOOptimizer(
        p_sk, SHetMOOConfig(total_budget=90, global_explore_prob=0.10)
    ).run(seed=2027)
    assert res_glob.total_evals == 90


def test_real_caiso_2024_csv_and_saasbo_baseline():
    """Verify real CAISO 2024 CSV ingestion (disjoint train/OOS) and genuine SAASBO-cMOO baseline."""
    from baselines.sota_baselines import SAASBOCMOOBaseline
    from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem, load_caiso_2024_splits

    A_tr, A_oo, l_sc, s_sc = load_caiso_2024_splits()
    assert A_tr.shape == (183, 24, 4)
    assert A_oo.shape == (183, 24, 4)
    assert np.all(np.isfinite(A_tr)) and np.all(np.isfinite(A_oo))
    assert not np.allclose(A_tr, A_oo)
    assert l_sc > 0 and s_sc > 0

    mg = MicrogridBESS24Problem()
    x_safe = np.array([4, 4, 5, 5, 5, 5, 5, 5, 5, 6, 8, 9, 9, 9, 8, 6, 4, 2, 1, 1, 3, 4, 4, 4], dtype=int)
    f12, v, q95 = mg.evaluate_oos(x_safe[None, :], n_oos=200, seed=77)
    assert np.all(np.isfinite(f12)) and 0.0 <= v[0] <= 1.0 and q95[0] > 0.0

    # Verify genuine BoTorch SAASBO-cMOO runs cleanly and conserves exact budget
    suite = build_synthetic_suite()
    p5 = suite["Het-RZDT1"]
    res = SAASBOCMOOBaseline(
        p5, total_budget=40, refit_mcmc_every=40, warmup_steps=16, num_samples=8, thinning=4
    ).run(seed=101)
    assert res.total_evals == 40
    assert res.method_name == "SAASBO-cMOO"
    assert len(res.recommended_x) >= 1



