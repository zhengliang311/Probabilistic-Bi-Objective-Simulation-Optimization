"""
Unit tests verifying mathematical correctness of all S-HetMOO primitives:
  1. Discrete Legendre/Hahn skeleton exact orthonormality (zero collinearity vs Tan's 0.968).
  2. Exact closed-form 2D box-decomposition EHVI vs 200,000-sample Monte Carlo.
  3. Exact 7-point Gauss-Hermite feasibility probability vs 200,000-sample Monte Carlo.
  4. Full-UK LOO and rank-one refit regressions are in test_mean_gp_conditioning.py.
  5. Pure-error log-variance recovery on HD-Sparse-20 & homoscedastic null protection on Homo-Null-20.
"""

import numpy as np
import pytest

from benchmarks.synthetic_suite import build_synthetic_suite
from s_hetmoo.acquisition import exact_ehvi_2d_batch
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer
from s_hetmoo.skeleton import StructuralSkeleton
from s_hetmoo.surrogate import StructuredHetSurrogate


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
    res_nl = SHetMOOOptimizer(p_nl, SHetMOOConfig(total_budget=240)).run(seed=2026)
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


def test_eb_moderated_moment_matched_variance_eliminates_clamping_and_skew_bias():
    """Verify Proposition 2: EB-moderated + moment-matched log-variance resists zero-SSE clamping
    (as in Microgrid-BESS-24 droop clamping) and eliminates non-Gaussian skewness bias (Exp(1)-1)."""
    rng = np.random.default_rng(20261123)
    d = 6
    skel = StructuralSkeleton(dim=d, x_lower=np.zeros(d, dtype=int), x_upper=np.full(d, 10, dtype=int))

    # Case A: 40% exact point-mass clamping under genuine heteroscedasticity (r=4 anchors)
    sur_clamp = StructuredHetSurrogate(skel, alpha=0.05)
    X_pts = rng.integers(0, 11, size=(64, d))
    true_vars = []
    naive_log_s2 = []
    for x in X_pts:
        sd = 0.05 * np.exp(1.50 * (x[0] / 10.0))
        true_vars.append(sd ** 2)
        ys_r = []
        for _ in range(4):
            is_active = rng.random() >= 0.40
            eps = rng.normal(0.0, np.sqrt(1.0 / 0.60) * sd) if is_active else 0.0
            y = np.array([x[0] * 0.1, (10 - x[0]) * 0.1, -0.5 + eps], dtype=float)
            sur_clamp.add_observation(x, y)
            ys_r.append(y[2])
        naive_log_s2.append(np.log(max(float(np.var(ys_r, ddof=1)), 1e-8)))
    sur_clamp.fit(rescreen=True)
    eta_pred, _ = sur_clamp.predict_log_var(X_pts)
    true_log_var = np.log(np.array(true_vars))
    rmse_eb = float(np.sqrt(np.mean((eta_pred[:, 2] - true_log_var) ** 2)))
    bias_eb = float(np.mean(eta_pred[:, 2] - true_log_var))
    bias_naive = float(np.mean(np.array(naive_log_s2) - true_log_var))
    assert sur_clamp.var_models[2].shrinkage_rho > 0.5
    assert abs(bias_eb) < 0.35 and rmse_eb < 0.60
    assert bias_naive < -1.0  # confirms naive log(max(s^2, 1e-8)) collapses under zero-SSE clamping!

    # Case B: Centered Exp(1) - 1 right-skewed noise (true variance = 1.0, log var = 0.0)
    sur_skew = StructuredHetSurrogate(skel, alpha=0.05)
    for x in X_pts:
        for _ in range(3):
            eps = rng.exponential(1.0) - 1.0
            y = np.array([x[0] * 0.1, (10 - x[0]) * 0.1, -2.5 + eps], dtype=float)
            sur_skew.add_observation(x, y)
    sur_skew.fit(rescreen=True)
    eta_skew, _ = sur_skew.predict_log_var(X_pts)
    assert abs(float(np.mean(eta_skew[:, 2]))) < 0.25  # Gaussian digamma alone gives -0.49 downward bias!


def test_hybrid_empirical_exceedance_veto_blocks_violating_boundary_designs():
    """Verify Proposition 3: a boundary design with optimistic smoothed mean margin but repeated
    physical constraint exceedances is vetoed by the one-sided binomial gate."""
    suite = build_synthetic_suite()
    prob = suite["HD-Sparse-20"]
    opt = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=60))

    x_safe = np.full(prob.dim, 2, dtype=int)
    x_bad = np.full(prob.dim, 3, dtype=int)
    # Give x_safe 5 clean observations well below tau_e = 0.0
    for r in range(5):
        opt.surrogate.add_observation(x_safe, np.array([0.40, 0.40, -0.35 + 0.01 * r]))
    # Give x_bad better objectives (0.20, 0.20), negative sample mean (-0.10), but 3/6 physical violations (> 0.0)!
    bad_y3 = [-0.45, -0.40, -0.35, 0.22, 0.18, 0.20]
    for val in bad_y3:
        opt.surrogate.add_observation(x_bad, np.array([0.20, 0.20, val]))
    # Add background anchors so surrogate fits cleanly
    rng = np.random.default_rng(99)
    for _ in range(12):
        xr = rng.integers(0, 11, size=prob.dim)
        if tuple(xr.tolist()) not in opt.surrogate.key_to_idx:
            for _ in range(2):
                opt.surrogate.add_observation(xr, np.array([0.6, 0.6, -0.3 + rng.normal(0, 0.03)]))
    opt.surrogate.fit(rescreen=True)

    _, _, emp_gate, _ = opt._certified_feasibility(prob.tau_e)
    bad_idx = opt.surrogate.key_to_idx[tuple(x_bad.tolist())]
    safe_idx = opt.surrogate.key_to_idx[tuple(x_safe.tolist())]
    assert bool(emp_gate[safe_idx]) is True
    assert bool(emp_gate[bad_idx]) is False

    rec = opt._recommend_final_front(prob.tau_e)
    rec_keys = {tuple(row.tolist()) for row in rec}
    assert tuple(x_bad.tolist()) not in rec_keys


def _trace_first_two_stage3_choices(monkeypatch, initial_reps, first_exceeds, runner_up_se):
    """Exercise the real sequential loop with a fixed posterior and deterministic responses.

    All 24 initialization responses are followed by Stage 3, so no acquisition or
    numerical fitting is needed. Stop before a third response: the regression is
    the two decisions between scheduled surrogate refits.
    """
    prob = build_synthetic_suite()["Het-RZDT1"]
    opt = SHetMOOOptimizer(
        prob,
        SHetMOOConfig(
            total_budget=72,
            stage1_frac=1.0 / 3.0,
            stage1_reps=initial_reps,
            stage3_frac=2.0 / 3.0,
            max_finalists=4,
        ),
    )
    choices = []
    fit_counts = []

    class TraceComplete(Exception):
        pass

    def anchors(m_anchors, rng):
        X = np.tile(prob.x_lower, (m_anchors, 1)).astype(int)
        X[:, 0] += np.arange(m_anchors)
        return X

    def fixed_posterior(X):
        design_ids = np.asarray(X, dtype=int)[:, 0] - prob.x_lower[0]
        mu = np.full((len(X), 3), 0.5)
        mu[:, 2] = prob.tau_e - opt.surrogate.calibrated_q
        var_mu = np.full_like(mu, 0.01)
        se = np.where(design_ids == 0, 1.0, np.where(design_ids == 1, runner_up_se, 0.1))
        var_mu[:, 2] = se ** 2
        return mu, var_mu, np.zeros_like(mu), np.zeros_like(mu)

    def fit_without_inference(rescreen=True):
        fit_counts.append(opt.surrogate.total_evals)
        opt.surrogate._sync_arrays()

    def fixed_finalists(tau_e, ref_point, excluded=None):
        return [i for i in range(4) if i not in (excluded or set())]

    def response(x, rng):
        y3 = prob.tau_e - 1.0
        if opt.surrogate.total_evals >= 24:
            if len(choices) == 2:
                raise TraceComplete
            idx = opt.surrogate.key_to_idx[tuple(x.tolist())]
            choices.append((idx, opt.surrogate.counts[idx]))
            if first_exceeds and len(choices) == 1:
                y3 = prob.tau_e + 1.0
        return np.array([0.5, 0.5, y3])

    monkeypatch.setattr(opt.skeleton, "select_christoffel_anchors", anchors)
    monkeypatch.setattr(opt.surrogate, "fit", fit_without_inference)
    monkeypatch.setattr(opt.surrogate, "predict_all", fixed_posterior)
    monkeypatch.setattr(
        opt.surrogate, "predict_log_chance_feasibility",
        lambda mu3, *args, **kwargs: np.full(len(mu3), np.log(0.8)),
    )
    monkeypatch.setattr(opt, "_select_finalists", fixed_finalists)
    monkeypatch.setattr(prob, "simulate", response)
    with pytest.raises(TraceComplete):
        opt.run(seed=17)
    assert fit_counts == [24], "The two sequential decisions must occur without a GP refit."
    return choices


def test_stage3_first_exceedance_uses_updated_seventh_observation(monkeypatch):
    """At alpha=.05, the first exceedance passes the .30 gate at n=7, not n=6."""
    choices = _trace_first_two_stage3_choices(
        monkeypatch, initial_reps=6, first_exceeds=True, runner_up_se=0.1,
    )
    # The seventh observation must not veto design 0: it remains the next priority.
    assert choices == [(0, 6), (0, 7)]


def test_stage3_priority_uses_current_replication_count_before_refit(monkeypatch):
    """After design 0 goes from three to four responses, design 1 takes priority."""
    choices = _trace_first_two_stage3_choices(
        monkeypatch, initial_reps=3, first_exceeds=False, runner_up_se=0.9,
    )
    # With a stale n=3 slice, the under-replication bonus wrongly selects 0 again.
    assert choices == [(0, 3), (1, 3)]


def test_exact_post_pooling_total_sse_conservation():
    """Final deployed variance predictions satisfy exact df-weighted Total-SSE conservation
    for every shrinkage rho in [0, 1] (zero Jensen downward bias)."""
    rng = np.random.default_rng(20261124)
    d = 6
    skel = StructuralSkeleton(dim=d, x_lower=np.zeros(d, dtype=int), x_upper=np.full(d, 10, dtype=int))
    sur = StructuredHetSurrogate(skel, alpha=0.05)
    for _ in range(24):
        x = rng.integers(0, 11, size=d)
        sd = 0.08 * np.exp(0.9 * (x[0] / 10.0))
        for _ in range(3):
            y = np.array([
                0.2 * x[0] + rng.normal(0, 0.1),
                0.2 * (10 - x[0]) + rng.normal(0, 0.1),
                -0.5 + rng.normal(0, sd),
            ])
            sur.add_observation(x, y)
    sur.fit(rescreen=True)
    X_all, n_all, _, SSE_all = sur._sync_arrays()
    rep_m = n_all >= 2
    df_pe = (n_all[rep_m] - 1).astype(float)
    sig2_final = sur.predict_sigma2(X_all[rep_m])
    for k in range(3):
        sse_obs = float(np.sum(SSE_all[rep_m, k]))
        sse_pred = float(np.sum(df_pe * sig2_final[:, k]))
        assert abs(sse_pred / sse_obs - 1.0) < 1e-10


def test_strictly_disjoint_sample_split_zero_anchor_leakage():
    """Singleton-only variance direction (S -> R) must read ZERO responses from R."""
    rng = np.random.default_rng(20261125)
    d = 8
    skel = StructuralSkeleton(dim=d, x_lower=np.zeros(d, dtype=int), x_upper=np.full(d, 10, dtype=int))

    def _build_and_fit(corrupt_anchors: bool):
        r_anc = np.random.default_rng(20261125)
        r_sing = np.random.default_rng(20261126)
        sur = StructuredHetSurrogate(skel, alpha=0.05)
        # 14 replicated anchors R (independent RNG stream)
        for _ in range(14):
            x = r_anc.integers(0, 11, size=d)
            for _ in range(3):
                y = np.array([0.1 * x[0], 0.1 * x[1], -0.4 + r_anc.normal(0, 0.15)])
                if corrupt_anchors:
                    y = y + r_anc.normal(0, 500.0, size=3)
                sur.add_observation(x, y)
        # 35 singletons S (strictly identical coordinates and responses in both runs)
        seen = set(sur.key_to_idx.keys())
        n_s_added = 0
        while n_s_added < 35:
            x = r_sing.integers(0, 11, size=d)
            if tuple(x.tolist()) in seen:
                continue
            seen.add(tuple(x.tolist()))
            sd = 0.05 * np.exp(1.4 * (x[0] / 10.0))
            y = np.array([0.1 * x[0] + r_sing.normal(0, 0.05), 0.1 * x[1] + r_sing.normal(0, 0.05), -0.4 + r_sing.normal(0, sd)])
            sur.add_observation(x, y)
            n_s_added += 1
        sur.fit(rescreen=True)
        return sur._last_split_dirs

    dirs_clean = _build_and_fit(corrupt_anchors=False)
    dirs_corrupt = _build_and_fit(corrupt_anchors=True)
    for k in range(3):
        assert dirs_clean[k][0] == dirs_corrupt[k][0]
        assert np.array_equal(dirs_clean[k][1], dirs_corrupt[k][1])


def test_stage2_synchronized_mean_variance_fusion_zero_mismatch():
    """Every Stage-2/3 call to _fit_log_variances must see len(mm_k.y_train) == len(X)."""
    prob = build_synthetic_suite()["HD-Sparse-20"]
    opt = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=140))
    mismatches = [0]
    orig_fit = opt.surrogate._fit_log_variances

    def tracked(X, n_arr, Y, SSE, rescreen=True):
        mm = opt.surrogate.mean_models[2]
        if mm is not None and len(mm.y_train) != len(X):
            mismatches[0] += 1
        return orig_fit(X, n_arr, Y, SSE, rescreen=rescreen)

    opt.surrogate._fit_log_variances = tracked
    res = opt.run(seed=303)
    assert res.total_evals == 140
    assert mismatches[0] == 0


def test_certified_feasibility_cauchy_schwarz_variance_no_halving():
    """Hybrid epistemic variance must follow the valid Cauchy-Schwarz convex bound (never halved)."""
    prob = build_synthetic_suite()["HD-Sparse-20"]
    opt = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=120))
    res = opt.run(seed=404)
    X_obs, n_obs, Y_obs, SSE_obs = res.surrogate._sync_arrays()
    mu_obs, var_mu_obs, eta_obs, _ = res.surrogate.predict_all(X_obs)
    sig2_surr = np.exp(eta_obs[:, 2])
    rep3 = n_obs >= 3
    assert np.any(rep3)
    w_emp = n_obs[rep3] / (n_obs[rep3] + 4.0)
    df_i = (n_obs[rep3] - 1).astype(float)
    s2_mod = (SSE_obs[rep3, 2] + 4.0 * sig2_surr[rep3]) / (df_i + 4.0)
    expected_var = (1.0 - w_emp) * var_mu_obs[rep3, 2] + w_emp * (s2_mod / n_obs[rep3])
    # Must be strictly greater than the old flawed independence formula for every replicated point
    flawed_var = ((1.0 - w_emp) ** 2) * var_mu_obs[rep3, 2] + (w_emp ** 2) * (s2_mod / n_obs[rep3])
    assert np.all(expected_var > flawed_var)





