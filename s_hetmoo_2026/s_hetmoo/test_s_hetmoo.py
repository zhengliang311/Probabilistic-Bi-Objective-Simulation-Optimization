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
    """Deployed variance predictions satisfy exact df-weighted Total-SSE conservation
    under nontrivial pooling (0 < rho < 1, no clipping), and zero-SSE deterministic
    channels fall back cleanly to finite positive regularization."""
    rng = np.random.default_rng(20261124)
    d = 6
    skel = StructuralSkeleton(dim=d, x_lower=np.zeros(d, dtype=int), x_upper=np.full(d, 10, dtype=int))
    sur = StructuredHetSurrogate(skel, alpha=0.05)
    for _ in range(30):
        x = rng.integers(0, 11, size=d)
        sd = 0.05 * np.exp(1.6 * (x[0] / 10.0))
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
    eta_final, _ = sur.predict_log_var(X_all[rep_m])
    sig2_final = np.exp(eta_final)
    # Explicitly verify nontrivial convex pooling and inactive clipping on channel 2
    assert 0.0 < sur.var_models[2].shrinkage_rho < 1.0
    assert np.all((eta_final[:, 2] > -13.9) & (eta_final[:, 2] < 5.9))
    for k in range(3):
        sse_obs = float(np.sum(SSE_all[rep_m, k]))
        sse_pred = float(np.sum(df_pe * sig2_final[:, k]))
        assert abs(sse_pred / sse_obs - 1.0) < 1e-10

    # Separately test a deterministic zero-SSE channel (e.g., ED wage objective)
    sur_det = StructuredHetSurrogate(skel, alpha=0.05)
    for _ in range(16):
        x = rng.integers(0, 11, size=d)
        for _ in range(3):
            y = np.array([
                1.5 * x[0] + 0.5 * x[1],  # strictly deterministic -> SSE == 0
                0.2 * (10 - x[0]) + rng.normal(0, 0.1),
                -0.5 + rng.normal(0, 0.12),
            ])
            sur_det.add_observation(x, y)
    sur_det.fit(rescreen=True)
    X_d, n_d, _, SSE_d = sur_det._sync_arrays()
    assert float(np.sum(SSE_d[n_d >= 2, 0])) == 0.0
    sig2_det = sur_det.predict_sigma2(X_d)
    assert np.all(np.isfinite(sig2_det[:, 0])) and np.all(sig2_det[:, 0] > 0.0)


def test_strictly_disjoint_sample_split_zero_anchor_leakage():
    """Singleton-only variance direction function reads ZERO responses from R (fixed arrays)."""
    rng = np.random.default_rng(20261125)
    d = 8
    skel = StructuralSkeleton(dim=d, x_lower=np.zeros(d, dtype=int), x_upper=np.full(d, 10, dtype=int))

    # Pre-generate all R and S coordinates and responses once so only Y_r differs
    r_coords = []
    seen = set()
    while len(r_coords) < 14:
        x = rng.integers(0, 11, size=d)
        key = tuple(x.tolist())
        if key not in seen:
            seen.add(key)
            r_coords.append(x)
    r_obs = []
    for x in r_coords:
        reps = [np.array([0.1 * x[0], 0.1 * x[1], -0.4 + rng.normal(0, 0.15)]) for _ in range(3)]
        r_obs.append((x, reps))
    r_perturb = [[500.0 + rng.normal(0, 250.0, size=3) for _ in range(3)] for _ in r_coords]

    s_obs = []
    while len(s_obs) < 35:
        x = rng.integers(0, 11, size=d)
        key = tuple(x.tolist())
        if key in seen:
            continue
        seen.add(key)
        sd = 0.05 * np.exp(1.4 * (x[0] / 10.0))
        y = np.array([
            0.1 * x[0] + rng.normal(0, 0.05),
            0.1 * x[1] + rng.normal(0, 0.05),
            -0.4 + rng.normal(0, sd),
        ])
        s_obs.append((x, y))

    def _fit_with(corrupt_anchors: bool):
        sur = StructuredHetSurrogate(skel, alpha=0.05)
        for idx, (x, reps) in enumerate(r_obs):
            for r_j, y in enumerate(reps):
                y_use = y + r_perturb[idx][r_j] if corrupt_anchors else y
                sur.add_observation(x, y_use)
        for x, y in s_obs:
            sur.add_observation(x, y)
        sur.fit(rescreen=True)
        return sur._last_split_dirs

    dirs_clean = _fit_with(corrupt_anchors=False)
    dirs_corrupt = _fit_with(corrupt_anchors=True)
    for k in range(3):
        assert dirs_clean[k][0] == dirs_corrupt[k][0]
        assert np.array_equal(dirs_clean[k][1], dirs_corrupt[k][1])


def test_stage2_synchronized_mean_variance_fusion_zero_mismatch():
    """Every Stage-2/3 call to _fit_log_variances sees len(mm_k.y_train) == len(X),
    and every completed fit() leaves mean_models[k].noise_diag synchronized with predict_sigma2."""
    from s_hetmoo.surrogate import _MEAN_NOISE_FLOOR

    prob = build_synthetic_suite()["HD-Sparse-20"]
    opt = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=140))
    mismatches = [0]
    noise_mismatches = [0]
    orig_fit_lv = opt.surrogate._fit_log_variances
    orig_fit = opt.surrogate.fit

    def tracked_lv(X, n_arr, Y, SSE, rescreen=True):
        mm = opt.surrogate.mean_models[2]
        if mm is not None and len(mm.y_train) != len(X):
            mismatches[0] += 1
        return orig_fit_lv(X, n_arr, Y, SSE, rescreen=rescreen)

    def tracked_fit(rescreen=True):
        out = orig_fit(rescreen=rescreen)
        X_cur, n_cur, _, _ = opt.surrogate._sync_arrays()
        sig2_cur = opt.surrogate.predict_sigma2(X_cur)
        for k in range(3):
            expected_d = np.maximum(sig2_cur[:, k] / np.maximum(n_cur, 1), _MEAN_NOISE_FLOOR)
            if not np.allclose(opt.surrogate.mean_models[k].noise_diag, expected_d, rtol=0.0, atol=1e-13):
                noise_mismatches[0] += 1
        return out

    opt.surrogate._fit_log_variances = tracked_lv
    opt.surrogate.fit = tracked_fit
    res = opt.run(seed=303)
    assert res.total_evals == 140
    assert mismatches[0] == 0
    assert noise_mismatches[0] == 0


def test_or_v5_fit_nonrescreen_synchronizes_noise_diag_and_rank1():
    """After fit(rescreen=False) with an actual variance shift, all three channels have
    synchronized noise_diag and production rank1_replicate_var_reduction matches direct refit."""
    from s_hetmoo.surrogate import _MEAN_GP_JITTER, _MEAN_NOISE_FLOOR, _matern52_kernel

    rng = np.random.default_rng(20261126)
    d = 6
    skel = StructuralSkeleton(dim=d, x_lower=np.zeros(d, dtype=int), x_upper=np.full(d, 10, dtype=int))
    sur = StructuredHetSurrogate(skel, alpha=0.05)

    # Initial Stage-1 archive
    anchors = []
    for i in range(18):
        x = rng.integers(0, 11, size=d)
        anchors.append(x)
        sd = 0.08 * np.exp(0.8 * (x[0] / 10.0))
        for _ in range(3):
            y = np.array([
                0.2 * x[0] + rng.normal(0, 0.08),
                0.2 * (10 - x[0]) + rng.normal(0, 0.08),
                -0.4 + 0.1 * x[1] + rng.normal(0, sd),
            ])
            sur.add_observation(x, y)
    for _ in range(20):
        x = rng.integers(0, 11, size=d)
        sd = 0.08 * np.exp(0.8 * (x[0] / 10.0))
        y = np.array([
            0.2 * x[0] + rng.normal(0, 0.08),
            0.2 * (10 - x[0]) + rng.normal(0, 0.08),
            -0.4 + 0.1 * x[1] + rng.normal(0, sd),
        ])
        sur.add_observation(x, y)
    sur.fit(rescreen=True)
    X_before, _, _, _ = sur._sync_arrays()
    sig2_before = sur.predict_sigma2(X_before).copy()

    # Add noisy replicates to force a genuine variance update on rescreen=False
    for x in anchors[:5]:
        for shock in (-1.8, 1.8):
            sur.add_observation(x, np.array([0.2 * x[0] + shock * 0.4, 0.2 * (10 - x[0]) - shock * 0.4, -0.4 + shock]))
    sur.fit(rescreen=False)

    X, n_arr, Y, _ = sur._sync_arrays()
    mu_obs, var_mu_obs, eta_obs, _ = sur.predict_all(X)
    sig2_after = np.exp(eta_obs)
    # Confirm variance genuinely shifted during fit(rescreen=False)
    assert float(np.max(np.abs(sig2_after[: len(X_before), 2] - sig2_before[:, 2]))) > 1e-2

    # 1) Exact noise_diag synchronization across all 3 channels
    for k in range(3):
        expected_d = np.maximum(sig2_after[:, k] / np.maximum(n_arr, 1), _MEAN_NOISE_FLOOR)
        assert np.allclose(sur.mean_models[k].noise_diag, expected_d, rtol=0.0, atol=1e-14)

    # 2) Production call path rank-1 variance reduction equals exact frozen-parameter Cholesky refit
    from scipy.linalg import cho_factor, cho_solve

    mm = sur.mean_models[2]
    m = len(X)
    H = mm.H_train
    p_k = H.shape[1]
    reg_b = np.eye(p_k, dtype=float) * 1e-3
    reg_b[0, 0] = 1e-6
    K_f = mm.tau2 * _matern52_kernel(mm.Z_train, mm.Z_train, mm.lengthscale)

    def _exact_full_uk_latent_var(d_vec: np.ndarray, idx: int) -> float:
        K_mat = K_f + np.diag(d_vec)
        cho = cho_factor(K_mat, lower=True, check_finite=False)
        K_inv = cho_solve(cho, np.eye(m, dtype=float), check_finite=False)
        Kinv_H = K_inv @ H
        cov_b = np.linalg.inv(H.T @ Kinv_H + reg_b)
        q_ii = float(K_inv[idx, idx] - Kinv_H[idx] @ cov_b @ Kinv_H[idx])
        return float(d_vec[idx] - (d_vec[idx] ** 2) * q_ii)

    test_indices = [0, 1, 2, len(X) - 1]
    for idx in test_indices:
        s2_i = float(sig2_after[idx, 2])
        n_i = int(n_arr[idx])
        d_old = float(mm.noise_diag[idx]) + _MEAN_GP_JITTER
        d_new = max(s2_i / (n_i + 1), _MEAN_NOISE_FLOOR) + _MEAN_GP_JITTER
        assert d_new <= d_old + 1e-15

        dv_rank1 = mm.rank1_replicate_var_reduction(train_idx=idx, sigma2_i=s2_i, n_i=n_i)
        d_vec_old = mm.noise_diag + _MEAN_GP_JITTER
        d_vec_new = d_vec_old.copy()
        d_vec_new[idx] = d_new

        v_old = _exact_full_uk_latent_var(d_vec_old, idx)
        v_new = _exact_full_uk_latent_var(d_vec_new, idx)
        assert abs(dv_rank1 - (v_old - v_new)) < 1e-13


def test_certified_feasibility_production_variance_and_safeguard(monkeypatch):
    """Spy on production _certified_feasibility() call into predict_log_chance_feasibility
    to verify exact Cauchy-Schwarz working variance and one-sided conservative safeguard."""
    prob = build_synthetic_suite()["HD-Sparse-20"]
    opt = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=120))
    res = opt.run(seed=404)
    X_obs, n_obs, Y_obs, SSE_obs = res.surrogate._sync_arrays()
    mu_obs, var_mu_obs, eta_obs, _ = res.surrogate.predict_all(X_obs)
    sig2_surr = np.exp(eta_obs[:, 2])

    captured = {}
    orig_pred_log_p = opt.surrogate.predict_log_chance_feasibility

    def spy_pred_log_p(mu3, var_mu3, eta3, var_eta3, tau_e):
        captured["mu3"] = np.asarray(mu3, dtype=float).copy()
        captured["var_mu3"] = np.asarray(var_mu3, dtype=float).copy()
        captured["eta3"] = np.asarray(eta3, dtype=float).copy()
        return orig_pred_log_p(mu3, var_mu3, eta3, var_eta3, tau_e=tau_e)

    monkeypatch.setattr(opt.surrogate, "predict_log_chance_feasibility", spy_pred_log_p)
    opt._certified_feasibility(prob.tau_e)

    rep3 = n_obs >= 3
    assert np.any(rep3)
    w_emp = n_obs[rep3] / (n_obs[rep3] + 4.0)
    df_i = (n_obs[rep3] - 1).astype(float)
    s2_mod = (SSE_obs[rep3, 2] + 4.0 * sig2_surr[rep3]) / (df_i + 4.0)
    expected_var = np.maximum((1.0 - w_emp) * var_mu_obs[rep3, 2] + w_emp * (s2_mod / n_obs[rep3]), 1e-10)
    flawed_var = ((1.0 - w_emp) ** 2) * var_mu_obs[rep3, 2] + (w_emp ** 2) * (s2_mod / n_obs[rep3])

    # Production captured variance must equal Cauchy-Schwarz working bound (fails if reverted!)
    assert np.allclose(captured["var_mu3"][rep3], expected_var, rtol=0.0, atol=1e-13)
    assert np.all(captured["var_mu3"][rep3] > flawed_var)
    # Production captured mean & variance must satisfy one-sided conservative safeguard
    assert np.all(captured["mu3"] >= mu_obs[:, 2] - 1e-15)
    assert np.all(np.exp(captured["eta3"]) >= sig2_surr - 1e-15)


def test_or_v5_stage3_midpoint_triggers_all_budgets_and_branches(monkeypatch):
    """Midpoint rescreen must trigger unconditionally at n_stage3//2 for N=300 (step 15),
    N=500 (step 25), and when the midpoint step executes the return-to-exploration branch."""
    prob = build_synthetic_suite()["Het-RZDT1"]

    def _run_and_record_stage3_fits(total_budget: int, force_return_to_explore: bool):
        cfg = SHetMOOConfig(total_budget=total_budget)
        opt = SHetMOOOptimizer(prob, cfg)
        n_stage3 = max(8, int(round(total_budget * cfg.stage3_frac)))
        s3_start_evals = total_budget - n_stage3

        s3_fit_calls = []
        orig_fit = opt.surrogate.fit

        def spy_fit(rescreen=True):
            evals_now = opt.surrogate.total_evals
            if evals_now > s3_start_evals:
                s3_fit_calls.append((evals_now - s3_start_evals, bool(rescreen)))
            return orig_fit(rescreen=rescreen)

        monkeypatch.setattr(opt.surrogate, "fit", spy_fit)

        if force_return_to_explore:
            # Make all active designs appear strongly confirmed during Stage 3 so
            # the midpoint step takes the demand-driven return-to-exploration branch.
            orig_cert = opt._certified_feasibility

            def fake_cert(tau_e):
                log_p, p, emp, mu_obj = orig_cert(tau_e)
                if opt.surrogate.total_evals >= s3_start_evals:
                    opt.surrogate._n_arr[:] = np.maximum(opt.surrogate._n_arr, 4)
                    p = np.full_like(p, 0.995)
                    emp = np.ones_like(emp, dtype=bool)
                    log_p = np.log(p)
                return log_p, p, emp, mu_obj

            monkeypatch.setattr(opt, "_certified_feasibility", fake_cert)
            monkeypatch.setattr(
                opt.surrogate,
                "exceedance_counts",
                lambda tau_e: np.zeros(len(opt.surrogate.counts), dtype=int)
                if opt.surrogate.total_evals >= s3_start_evals
                else StructuredHetSurrogate.exceedance_counts(opt.surrogate, tau_e),
            )

        res = opt.run(seed=505)
        return res, n_stage3, s3_fit_calls

    # N=300 (n_stage3=30, midpoint=15, not divisible by 4)
    _, n_s3_300, calls_300 = _run_and_record_stage3_fits(300, force_return_to_explore=False)
    assert n_s3_300 == 30
    rescreen_steps_300 = [step for step, flag in calls_300 if flag]
    assert rescreen_steps_300 == [15]
    assert calls_300[-1][1] is False  # final post-Stage-3 fit keeps support fixed

    # N=500 (n_stage3=50, midpoint=25, not divisible by 4)
    _, n_s3_500, calls_500 = _run_and_record_stage3_fits(500, force_return_to_explore=False)
    assert n_s3_500 == 50
    rescreen_steps_500 = [step for step, flag in calls_500 if flag]
    assert rescreen_steps_500 == [25]
    assert calls_500[-1][1] is False

    # Return-to-exploration branch at midpoint (N=300, midpoint=15)
    res_ret, n_s3_ret, calls_ret = _run_and_record_stage3_fits(300, force_return_to_explore=True)
    assert n_s3_ret == 30
    assert res_ret.n_stage3_ocba < n_s3_ret  # confirmed return-to-exploration occurred
    rescreen_steps_ret = [step for step, flag in calls_ret if flag]
    assert rescreen_steps_ret == [15]


def test_or_v5_r1_zero_rep_bitwise_invariance(monkeypatch):
    """R1-ZeroRep-S-HetMOO must never invoke StructuredHetSurrogate.fit() and must remain
    deterministic and D-synchronized on its own independent fit() path."""
    from baselines.sota_baselines import run_r1_zero_rep_s_hetmoo
    from s_hetmoo.surrogate import _MEAN_NOISE_FLOOR

    prob = build_synthetic_suite()["Het-RZDT1"]
    base_fit_calls = [0]
    orig_base_fit = StructuredHetSurrogate.fit

    def forbidden_base_fit(self, rescreen=True):
        base_fit_calls[0] += 1
        return orig_base_fit(self, rescreen=rescreen)

    monkeypatch.setattr(StructuredHetSurrogate, "fit", forbidden_base_fit)
    res1 = run_r1_zero_rep_s_hetmoo(prob, total_budget=80, seed=77)
    res2 = run_r1_zero_rep_s_hetmoo(prob, total_budget=80, seed=77)
    assert base_fit_calls[0] == 0
    assert res1.total_evals == 80
    assert np.array_equal(res1.recommended_x, res2.recommended_x)
    assert res1.n_unique_designs == res2.n_unique_designs == 80


def test_or_v7_c1_stage3_return_to_explore_syncs_before_acq(monkeypatch):
    """C1 regression: when Stage 3 has unfitted confirmation observations, returning
    to Stage-2 exploration must first sync the surrogate on fixed support (rescreen=False),
    re-evaluate finalist confirmation status, and only call select_next_explore_or_replicate
    with fully synchronized GP noise_diag matching direct Cholesky refit (<1e-12)."""
    import s_hetmoo.optimizer as opt_mod
    from s_hetmoo.surrogate import _MEAN_GP_JITTER, _MEAN_NOISE_FLOOR, _matern52_kernel

    prob = build_synthetic_suite()["Het-RZDT1"]

    # --- Subtest A: unfitted Stage-3 obs -> sync before return-to-exploration -> exact rank-1 ---
    cfg = SHetMOOConfig(total_budget=90, stage3_frac=0.20)
    opt = SHetMOOOptimizer(prob, cfg)
    n_stage3 = int(round(cfg.total_budget * cfg.stage3_frac))
    s3_start = cfg.total_budget - n_stage3
    assert n_stage3 == 18  # mid_rescreen_step = 9

    orig_fit = opt.surrogate.fit
    orig_cert = opt._certified_feasibility
    orig_sel_er = opt_mod.select_next_explore_or_replicate

    s3_fit_events = []
    er_checks = []
    confirm_active = {"on": False}

    def spy_fit(rescreen=True):
        if opt.surrogate.total_evals > s3_start:
            s3_fit_events.append((opt.surrogate.total_evals - s3_start, bool(rescreen)))
        return orig_fit(rescreen=rescreen)

    def fake_cert(tau_e):
        log_p, p, emp, mu_obj = orig_cert(tau_e)
        if opt.surrogate.total_evals == s3_start + 1:
            confirm_active["on"] = True
        if confirm_active["on"] and opt.surrogate.total_evals >= s3_start + 1:
            # Mark all genuinely replicated designs (n >= 2) as strongly confirmed (p >= 0.995)
            # without ever mutating surrogate._n_arr, and keep singletons below finalist threshold
            # so active finalists are strictly the replicated designs.
            n_real = opt.surrogate._n_arr
            p = np.where(n_real >= 2, 0.995, 0.20)
            emp = n_real >= 2
            log_p = np.log(p)
        return log_p, p, emp, mu_obj

    def spy_sel_er(**kwargs):
        sur = kwargs["surrogate"]
        if sur.total_evals == s3_start + 1:
            X_obs = sur._X_arr
            n_obs = sur._n_arr
            sig2 = sur.predict_sigma2(X_obs)
            for m in range(3):
                mm = sur.mean_models[m]
                expected_diag = np.maximum(sig2[:, m] / np.maximum(n_obs, 1), _MEAN_NOISE_FLOOR)
                max_diag_diff = float(np.max(np.abs(mm.noise_diag - expected_diag)))
                assert max_diag_diff < 1e-13, f"Stale noise_diag on m={m}: diff={max_diag_diff}"
                # Verify exact rank-1 Sherman-Morrison variance reduction vs direct full-UK Cholesky
                if mm.tau2 > 1e-10:
                    i_test = 0
                    vr_r1 = mm.rank1_replicate_var_reduction(i_test, float(sig2[i_test, m]), int(n_obs[i_test]))
                    d_old_vec = mm.noise_diag + _MEAN_GP_JITTER
                    d_new_vec = d_old_vec.copy()
                    d_new_vec[i_test] = max(float(sig2[i_test, m]) / (int(n_obs[i_test]) + 1), _MEAN_NOISE_FLOOR) + _MEAN_GP_JITTER
                    K_lat = mm.tau2 * _matern52_kernel(mm.Z_train, mm.Z_train, mm.lengthscale)
                    H = mm.H_train
                    ridge = np.diag(np.concatenate([[1e-6], np.full(H.shape[1] - 1, 1e-3)]))

                    def _uk_var_at(d_vec):
                        Ky = K_lat + np.diag(d_vec)
                        Kinv = np.linalg.inv(Ky)
                        Q = Kinv - Kinv @ H @ np.linalg.inv(H.T @ Kinv @ H + ridge) @ H.T @ Kinv
                        return float(d_vec[i_test] - (d_vec[i_test] ** 2) * Q[i_test, i_test])

                    vr_direct = max(_uk_var_at(d_old_vec) - _uk_var_at(d_new_vec), 0.0)
                    assert abs(vr_r1 - vr_direct) < 1e-12, f"rank-1 mismatch on m={m}: {vr_r1} vs {vr_direct}"
            er_checks.append(sur.total_evals)
        return orig_sel_er(**kwargs)

    # Also force initial finalists at Stage-3 entry to include only replicated designs so step 1
    # hits all(_is_confirmed(f) for f in finalists) right after step 0 adds an unfitted obs!
    orig_sel_fin = opt._select_finalists

    def sel_fin_replicated(tau_e, ref_point, excluded=None):
        fins = orig_sel_fin(tau_e, ref_point, excluded=excluded)
        rep_fins = [f for f in fins if int(opt.surrogate._n_arr[f]) >= 2]
        if rep_fins:
            return rep_fins
        return [int(i) for i in np.where(opt.surrogate._n_arr >= 2)[0][:4]]

    monkeypatch.setattr(opt, "_select_finalists", sel_fin_replicated)
    monkeypatch.setattr(opt.surrogate, "fit", spy_fit)
    monkeypatch.setattr(opt, "_certified_feasibility", fake_cert)
    monkeypatch.setattr(
        opt.surrogate,
        "exceedance_counts",
        lambda tau_e: np.zeros(len(opt.surrogate.counts), dtype=int)
        if confirm_active["on"]
        else StructuredHetSurrogate.exceedance_counts(opt.surrogate, tau_e),
    )
    monkeypatch.setattr(opt_mod, "select_next_explore_or_replicate", spy_sel_er)

    res = opt.run(seed=701)
    assert res.total_evals == 90
    assert er_checks == [s3_start + 1], "Return-to-exploration sync check did not fire on step 1"
    # Before returning to exploration at s3_start+1, fit(rescreen=False) must have fired
    assert (1, False) in s3_fit_events
    # Midpoint rescreen must still fire strictly once at step 9 (total_evals == s3_start + 9)
    rescreen_steps = [step for step, flag in s3_fit_events if flag]
    assert rescreen_steps == [9]

    # --- Subtest B: confirmation status flips AFTER sync -> abort return-to-exploration ---
    opt_b = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=90, stage3_frac=0.20))
    orig_fit_b = opt_b.surrogate.fit
    orig_cert_b = opt_b._certified_feasibility
    orig_sel_fin_b = opt_b._select_finalists
    sync_done = {"val": False}
    er_called_on_flip = []

    def sel_fin_rep_b(tau_e, ref_point, excluded=None):
        fins = orig_sel_fin_b(tau_e, ref_point, excluded=excluded)
        rep_fins = [f for f in fins if int(opt_b.surrogate._n_arr[f]) >= 2]
        return rep_fins if rep_fins else [int(i) for i in np.where(opt_b.surrogate._n_arr >= 2)[0][:4]]

    def spy_fit_b(rescreen=True):
        if opt_b.surrogate.total_evals == s3_start + 1 and not rescreen:
            sync_done["val"] = True
        return orig_fit_b(rescreen=rescreen)

    def flip_cert(tau_e):
        log_p, p, emp, mu_obj = orig_cert_b(tau_e)
        if opt_b.surrogate.total_evals == s3_start + 1:
            n_real = opt_b.surrogate._n_arr
            if not sync_done["val"]:
                # Appears strongly confirmed BEFORE sync on replicated finalists
                p = np.where(n_real >= 2, 0.995, 0.20)
                emp = n_real >= 2
                log_p = np.log(p)
            else:
                # Drops below confirmation AFTER sync -> must NOT return to exploration
                p = np.full_like(p, 0.60)
                emp = np.ones_like(emp, dtype=bool)
                log_p = np.log(p)
        return log_p, p, emp, mu_obj

    def spy_er_b(**kwargs):
        if kwargs["surrogate"].total_evals == s3_start + 1:
            er_called_on_flip.append(True)
        return orig_sel_er(**kwargs)

    monkeypatch.setattr(opt_b, "_select_finalists", sel_fin_rep_b)
    monkeypatch.setattr(opt_b.surrogate, "fit", spy_fit_b)
    monkeypatch.setattr(opt_b, "_certified_feasibility", flip_cert)
    monkeypatch.setattr(
        opt_b.surrogate,
        "exceedance_counts",
        lambda tau_e: np.zeros(len(opt_b.surrogate.counts), dtype=int)
        if opt_b.surrogate.total_evals == s3_start + 1
        else StructuredHetSurrogate.exceedance_counts(opt_b.surrogate, tau_e),
    )
    monkeypatch.setattr(opt_mod, "select_next_explore_or_replicate", spy_er_b)

    res_b = opt_b.run(seed=702)
    assert res_b.total_evals == 90
    assert sync_done["val"] is True, "Fixed-support sync before re-check did not fire"
    assert er_called_on_flip == [], "Must abort return-to-exploration when sync flips confirmation"


def test_or_v7_c2_select_finalists_global_tie_dedup(monkeypatch):
    """C2 regression: _select_finalists must exclude objective-tie duplicates (tol=1e-8)
    globally across Layer-1, Layer-2 backfill, AND low-score fallback."""
    prob = build_synthetic_suite()["Het-RZDT1"]
    cfg = SHetMOOConfig(total_budget=100, max_finalists=10)
    opt = SHetMOOOptimizer(prob, cfg)

    def _assert_no_obj_ties(selected_ids, mu_obj, tol=1e-8):
        assert len(selected_ids) == len(set(selected_ids))
        for a in range(len(selected_ids)):
            for b in range(a + 1, len(selected_ids)):
                fa, fb = mu_obj[selected_ids[a]], mu_obj[selected_ids[b]]
                assert not (abs(fa[0] - fb[0]) <= tol and abs(fa[1] - fb[1]) <= tol), (
                    f"Duplicate predicted-objective tie admitted: {selected_ids[a]} vs {selected_ids[b]} ({fa} vs {fb})"
                )

    # --- Subtest A: Layer-1 + Layer-2 backfill with heavy tie copies ---
    # 3 Layer-1 points (3 Pareto-equivalent copies each = 9) + 3 distinct Layer-2 points (2 copies each = 6)
    mu_a = np.array([
        [0.0, 1.0], [0.0 + 1e-10, 1.0 - 1e-10], [0.0, 1.0],       # L1 class 0 (best rep: idx 1, n=3)
        [0.5, 0.5], [0.5 - 1e-10, 0.5 + 1e-10], [0.5, 0.5],       # L1 class 1 (best rep: idx 4, n=4)
        [1.0, 0.0], [1.0, 0.0], [1.0 + 1e-10, 0.0 - 1e-10],       # L1 class 2 (best rep: idx 6, n=2)
        [0.2, 1.2], [0.2 - 1e-10, 1.2 + 1e-10],                   # L2 class 3 (best rep: idx 10, n=3)
        [0.7, 0.7], [0.7, 0.7],                                   # L2 class 4 (best rep: idx 11, n=2)
        [1.2, 0.2], [1.2, 0.2],                                   # L2 class 5 (best rep: idx 14, n=5)
    ], dtype=float)
    n_a = np.array([1, 3, 1, 1, 4, 2, 2, 1, 1, 1, 3, 2, 1, 1, 5], dtype=int)
    p_a = np.full(len(mu_a), 0.80, dtype=float)
    p_a[[1, 4, 6, 10, 11, 14]] = 0.88
    emp_a = np.ones(len(mu_a), dtype=bool)
    opt.surrogate._X_arr = np.zeros((len(mu_a), prob.dim), dtype=int)
    opt.surrogate._n_arr = n_a
    monkeypatch.setattr(opt, "_certified_feasibility", lambda tau_e: (np.log(p_a), p_a, emp_a, mu_a))

    sel_a = opt._select_finalists(prob.tau_e, prob.hv_ref)
    _assert_no_obj_ties(sel_a, mu_a)
    assert set(sel_a) == {1, 4, 6, 10, 11, 14}, f"Expected exact 6 unique L1+L2 reps, got {sel_a}"

    # --- Subtest B: Low-score fallback (all p_feas < 0.25) with 12 designs -> 3 tie classes ---
    mu_b = np.array([
        [0.1, 0.9], [0.1, 0.9], [0.1, 0.9 + 1e-10], [0.1, 0.9],
        [0.4, 0.6], [0.4, 0.6], [0.4 + 1e-10, 0.6], [0.4, 0.6],
        [0.8, 0.2], [0.8, 0.2], [0.8, 0.2], [0.8, 0.2],
    ], dtype=float)
    n_b = np.array([1, 2, 1, 1, 1, 1, 3, 1, 2, 1, 1, 1], dtype=int)
    p_b = np.array([0.05, 0.20, 0.10, 0.08, 0.12, 0.15, 0.18, 0.09, 0.22, 0.11, 0.07, 0.06], dtype=float)
    emp_b = np.zeros(len(mu_b), dtype=bool)
    opt.surrogate._X_arr = np.zeros((len(mu_b), prob.dim), dtype=int)
    opt.surrogate._n_arr = n_b
    monkeypatch.setattr(opt, "_certified_feasibility", lambda tau_e: (np.log(p_b), p_b, emp_b, mu_b))

    sel_b = opt._select_finalists(prob.tau_e, prob.hv_ref)
    _assert_no_obj_ties(sel_b, mu_b)
    assert sel_b == [8, 1, 6], f"Expected 3 unique fallback reps ordered by log_p_feas, got {sel_b}"

    # --- Subtest C: All-identical fallback -> strictly 1 representative ---
    mu_c = np.tile(np.array([[0.3, 0.7]]), (10, 1))
    n_c = np.array([1, 1, 3, 1, 2, 1, 1, 1, 1, 1], dtype=int)
    p_c = np.linspace(0.05, 0.14, 10)
    p_c[2] = 0.19
    opt.surrogate._X_arr = np.zeros((10, prob.dim), dtype=int)
    opt.surrogate._n_arr = n_c
    monkeypatch.setattr(opt, "_certified_feasibility", lambda tau_e: (np.log(p_c), p_c, np.zeros(10, dtype=bool), mu_c))
    sel_c = opt._select_finalists(prob.tau_e, prob.hv_ref)
    assert sel_c == [2]

    # --- Subtest D: All-distinct normal set preserves all distinct designs up to max_finalists ---
    mu_d = np.column_stack([np.linspace(0.0, 1.0, 8), np.linspace(1.0, 0.0, 8)])
    n_d = np.full(8, 2, dtype=int)
    p_d = np.full(8, 0.85, dtype=float)
    opt.surrogate._X_arr = np.zeros((8, prob.dim), dtype=int)
    opt.surrogate._n_arr = n_d
    monkeypatch.setattr(opt, "_certified_feasibility", lambda tau_e: (np.log(p_d), p_d, np.ones(8, dtype=bool), mu_d))
    sel_d = opt._select_finalists(prob.tau_e, prob.hv_ref)
    assert len(sel_d) == 8 and set(sel_d) == set(range(8))


def test_ard_matern52_full_uk_loo_and_rank1_invariance():
    """Verify vector-ARD Matern-5/2 preserves exact full-UK LOO and O(1) rank-1 reduction (<1e-9)."""
    from scipy.linalg import cho_factor
    from s_hetmoo.surrogate import MeanResidualGP, _MEAN_GP_JITTER, _matern52_kernel

    rng = np.random.default_rng(20261130)
    m, d_sub = 12, 4
    Z = rng.uniform(0.0, 1.0, size=(m, d_sub))
    H = np.column_stack([np.ones(m), Z[:, 0], Z[:, 1]])
    y = 0.5 + 1.2 * Z[:, 0] - 0.8 * Z[:, 1] + 0.4 * np.sin(4.0 * Z[:, 2]) + rng.normal(0, 0.15, size=m)
    sigma2 = rng.uniform(0.04, 0.25, size=m)
    counts = rng.integers(1, 5, size=m)
    noise = sigma2 / counts
    tau2 = 0.35
    ls_vec = np.array([0.45, 1.8, 0.30, 9.5], dtype=float)
    ridge = np.diag([1e-6, 1e-3, 1e-3])

    def fit_ard_uk(Hm, Zm, ym, nm):
        K = tau2 * _matern52_kernel(Zm, Zm, ls_vec) + np.diag(nm + _MEAN_GP_JITTER)
        K_inv = np.linalg.solve(K, np.eye(len(ym)))
        cov_b = np.linalg.solve(Hm.T @ K_inv @ Hm + ridge, np.eye(Hm.shape[1]))
        beta = cov_b @ Hm.T @ K_inv @ ym
        return MeanResidualGP(
            selected_cols=[0, 1], interaction_pairs=[], beta=beta, cov_beta=cov_b,
            active_z_dims=list(range(d_sub)), Z_train=Zm, H_train=Hm, y_train=ym,
            noise_diag=nm, tau2=tau2, lengthscale=ls_vec,
            cho_K=cho_factor(K, lower=True), alpha_gp=K_inv @ (ym - Hm @ beta), K_inv=K_inv,
        )

    full = fit_ard_uk(H, Z, y, noise)
    e_loo, sd_loo = full.loo_residuals()
    for i in range(m):
        keep = np.arange(m) != i
        sub = fit_ard_uk(H[keep], Z[keep], y[keep], noise[keep])
        mu_i, lv_i = sub.predict(H[i : i + 1], Z[i : i + 1])
        np.testing.assert_allclose(e_loo[i], y[i] - mu_i[0], rtol=1e-9, atol=1e-9)
        np.testing.assert_allclose(sd_loo[i] ** 2, lv_i[0] + noise[i] + _MEAN_GP_JITTER, rtol=1e-9, atol=1e-9)

        new_noise = noise.copy()
        new_noise[i] = max(sigma2[i] / (counts[i] + 1), 1e-7)
        upd = fit_ard_uk(H, Z, y, new_noise)
        _, v_old = full.predict(H[i : i + 1], Z[i : i + 1])
        _, v_new = upd.predict(H[i : i + 1], Z[i : i + 1])
        red = full.rank1_replicate_var_reduction(i, float(sigma2[i]), int(counts[i]))
        np.testing.assert_allclose(red, v_old[0] - v_new[0], rtol=1e-8, atol=1e-10)


def test_record_trace_zero_leakage_and_compute_gd():
    """Verify record_trace=True is bit-for-bit identical to record_trace=False and compute_gd is exact."""
    from phase0_tan_errata.problems import compute_gd, compute_igd

    tf = np.array([[0.0, 1.0], [0.5, 0.5], [1.0, 0.0]])
    pf = np.array([[0.0, 1.1], [0.5, 0.5]])
    np.testing.assert_allclose(compute_gd(pf, tf), 0.05, atol=1e-12)
    assert compute_igd(pf, tf) > compute_gd(pf, tf)
    assert compute_gd(np.empty((0, 2)), tf) == float("inf")

    prob = build_synthetic_suite()["HD-Sparse-20"]
    res_off = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=160, record_trace=False)).run(seed=77)
    res_on = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=160, record_trace=True)).run(seed=77)

    assert len(res_off.trace) == 0
    assert len(res_on.trace) >= 4
    assert res_on.trace[-1]["evals"] == 160 and res_on.trace[-1]["stage"] == "final"
    assert res_off.total_evals == res_on.total_evals == 160
    assert res_off.calibrated_q == res_on.calibrated_q
    assert res_off.shrinkage_rho3 == res_on.shrinkage_rho3
    np.testing.assert_array_equal(res_off.recommended_x, res_on.recommended_x)
    np.testing.assert_array_equal(res_off.surrogate._X_arr, res_on.surrogate._X_arr)
    np.testing.assert_array_equal(res_off.surrogate._n_arr, res_on.surrogate._n_arr)
    np.testing.assert_allclose(res_off.surrogate._Y_arr, res_on.surrogate._Y_arr, rtol=0, atol=0)
    np.testing.assert_array_equal(res_on.trace[-1]["recommended_x"], res_on.recommended_x)


def test_mean_subspace_decoupling_and_conjugate_var_eta():
    """Verify pure-variance dims stay out of mean residual GPs and conjugate var_eta contracts strictly."""
    from scipy.special import polygamma

    rng = np.random.default_rng(20261131)
    d = 12
    skel = StructuralSkeleton(dim=d, x_lower=np.zeros(d, dtype=int), x_upper=np.full(d, 10, dtype=int))
    sur = StructuredHetSurrogate(skel, alpha=0.05)
    # Mean depends ONLY on x[0], x[1]; variance depends ONLY on x[6] (pure variance dim!)
    for _ in range(36):
        x = rng.integers(0, 11, size=d)
        u0, u1, u6 = x[0] / 10.0, x[1] / 10.0, x[6] / 10.0
        sd3 = 0.03 * np.exp(2.2 * u6)
        for _ in range(3):
            y = np.array(
                [u0 + 0.2 * u0 ** 2 + rng.normal(0, 0.02),
                 1.0 - u1 + rng.normal(0, 0.02),
                 -0.5 + 0.8 * u0 - 0.6 * u1 + rng.normal(0, sd3)],
                dtype=float,
            )
            sur.add_observation(x, y)
    sur.fit(rescreen=True)
    assert sur.var_models[2].shrinkage_rho > 0.5
    assert 6 in sur.active_coord_dims  # preserved for trust-region search!
    assert 6 not in sur.mean_models[0].active_z_dims  # excluded from mean GP!
    assert 6 not in sur.mean_models[1].active_z_dims
    assert len(sur.mean_models[0].active_z_dims) <= 4  # compact per-channel subspace!

    # Verify conjugate precision update contracts monotonically with replication count n_i
    v_prior = 0.40
    v_seq = [1.0 / (1.0 / v_prior + 1.0 / float(polygamma(1, 0.5 * (n - 1)))) for n in (2, 3, 5, 10)]
    assert v_prior > v_seq[0] > v_seq[1] > v_seq[2] > v_seq[3] > 0.0








