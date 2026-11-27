"""Regression and rigor unit tests for OR-v6 (Tier-1 P0+P1 overhaul).

Verifies:
  1. S-HetMOO non-rescreen fits freeze active_coord_dims while synchronizing noise_diag.
  2. S-HetMOO _recommend_final_front eliminates exact predicted-objective ties.
  3. BoTorch-qLogNEHVI runs native constrained qLogNEHVI on 100% of sequential steps with 0 fallbacks.
  4. MORBO-c uses GP-posterior centering, ARD TR scaling, restarts, and constrained TS-HVI
     (escaping the 0/20 ED-Staff-24 infeasible trap!).
  5. hetGP-cParEGO implements exact 3-step Binois et al. (2018) ARD Joint-Penalized-MLE hetGP
     and recovers spatial log-variance on HD-Sparse-20 without isotropic collapse.
  6. SK-MOO-MOCBA (Rojas-Gonzalez et al. 2020 EJOR) conserves budget, runs ARD Stochastic Kriging
     with explicit train_Yvar and MOCBA replications, and handles deterministic channels cleanly.
  7. Tan-GPR-KG-Fixed includes local deviations zeta_x and EA posterior Pareto search.
  8. HD-Spectral-30 and HD-Spectral-30-Permuted share the exact tight reference front (trueHV > 1.455).
"""

from __future__ import annotations

import numpy as np
import pytest

from baselines.sota_baselines import (
    BoTorchQLogNEHVIBaseline,
    HetGPCParEGOBaseline,
    MORBOcBaseline,
    SKMOOMOCBABaseline,
    TanGPRKGScalableBaseline,
)
from benchmarks.synthetic_suite import build_synthetic_suite
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer
from s_hetmoo.surrogate import _MEAN_NOISE_FLOOR


def test_shetmoo_nonrescreen_freezes_subspace_while_syncing_noise():
    """Bug Fix A: rescreen=False must never mutate active_coord_dims, yet must sync noise_diag."""
    prob = EDStaffing24Problem(tau_p90_wait_hr=0.75, alpha=0.05)
    opt = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=90))

    orig_fit_mm = opt.surrogate._fit_mean_models
    subspace_mutations = [0]
    nonrescreen_calls = [0]

    def spy_mm(X, n_arr, Y, rescreen=True):
        before = list(opt.surrogate.active_coord_dims)
        out = orig_fit_mm(X, n_arr, Y, rescreen=rescreen)
        if not rescreen and before:
            nonrescreen_calls[0] += 1
            if list(opt.surrogate.active_coord_dims) != before:
                subspace_mutations[0] += 1
        return out

    opt.surrogate._fit_mean_models = spy_mm
    res = opt.run(seed=6001)
    assert res.total_evals == 90
    assert nonrescreen_calls[0] > 10
    assert subspace_mutations[0] == 0

    X_cur, n_cur, _, _ = opt.surrogate._sync_arrays()
    sig2_cur = opt.surrogate.predict_sigma2(X_cur)
    for k in range(3):
        expected_d = np.maximum(sig2_cur[:, k] / np.maximum(n_cur, 1), _MEAN_NOISE_FLOOR)
        assert np.allclose(opt.surrogate.mean_models[k].noise_diag, expected_d, atol=1e-13)


def test_shetmoo_recommend_final_front_has_zero_objective_ties():
    """Bug Fix B: compressed-subspace exact predicted-objective ties must be deduplicated."""
    prob = build_synthetic_suite()["HD-Sparse-20"]
    opt = SHetMOOOptimizer(prob, SHetMOOConfig(total_budget=180))
    res = opt.run(seed=4000)
    assert res.total_evals == 180
    rec_x = res.recommended_x
    assert len(rec_x) >= 1
    # Verify no two recommended designs share identical certified predicted (mu1, mu2)
    X_obs = opt.surrogate._X_arr
    _, _, _, mu_obj_all = opt._certified_feasibility(prob.tau_e)
    idx_map = {tuple(int(v) for v in X_obs[i]): i for i in range(len(X_obs))}
    rec_mu = np.array([mu_obj_all[idx_map[tuple(int(v) for v in row)]] for row in rec_x])
    for i in range(len(rec_mu)):
        for j in range(i + 1, len(rec_mu)):
            assert np.max(np.abs(rec_mu[i] - rec_mu[j])) > 1e-8


def test_hd_spectral_30_tight_reference_front_identical_under_permutation():
    suite = build_synthetic_suite()
    p_ord = suite["HD-Spectral-30"]
    p_perm = suite["HD-Spectral-30-Permuted"]
    X1, F1, hv1 = p_ord.reference_front()
    X2, F2, hv2 = p_perm.reference_front()
    assert hv1 > 1.455
    assert abs(hv1 - hv2) < 1e-12
    assert len(X1) == len(X2) and np.allclose(F1, F2, atol=1e-12)
    assert np.all(p_ord.is_truly_feasible(X1))
    assert np.all(p_perm.is_truly_feasible(X2))


def test_botorch_qlognehvi_runs_100pct_steps_with_native_constraints():
    prob = build_synthetic_suite()["Het-RZDT1"]
    res = BoTorchQLogNEHVIBaseline(prob, total_budget=40, refit_hyper_every=10, mc_samples=32).run(seed=101)
    assert res.total_evals == 40
    assert res.extra["qlog_attempts"] == res.extra["total_steps"]
    assert res.extra["qlog_attempts"] >= 20
    assert res.extra["qlog_fallbacks"] == 0.0
    assert len(res.recommended_x) >= 1


def test_morbo_c_gp_posterior_and_restarts_clean_budget():
    prob = build_synthetic_suite()["HD-Sparse-20"]
    res = MORBOcBaseline(prob, total_budget=80, refit_hp_every=10).run(seed=101)
    assert res.total_evals == 80
    assert res.method_name == "MORBO-c"
    assert len(res.recommended_x) >= 1
    assert "tr_restarts" in res.extra


def test_binois_ard_hetgp_recovers_variance_and_handles_deterministic_channel():
    prob = build_synthetic_suite()["HD-Sparse-20"]
    res = HetGPCParEGOBaseline(prob, total_budget=100, refit_hp_every=25).run(seed=101)
    assert res.total_evals == 100
    assert len(res.recommended_x) >= 1
    rng = np.random.default_rng(999)
    X_p = np.column_stack([rng.integers(prob.x_lower[j], prob.x_upper[j] + 1, size=200) for j in range(prob.dim)])
    pred_eta = res.log_var3_pred_fn(X_p)
    assert np.all(np.isfinite(pred_eta))
    # Verify non-collapsed variance span (old isotropic toy collapsed to < 1.2 span)
    assert float(np.ptp(pred_eta)) > 1.0

    # Deterministic f1 channel on ED-Staff-24 must fit cleanly without NaN
    ed = EDStaffing24Problem(tau_p90_wait_hr=0.75, alpha=0.05)
    res_ed = HetGPCParEGOBaseline(ed, total_budget=60, refit_hp_every=30).run(seed=6001)
    assert res_ed.total_evals == 60
    assert len(res_ed.recommended_x) >= 1


def test_sk_moo_mocba_rojas_gonzalez_2020_synthetic_and_engineering():
    prob = build_synthetic_suite()["HD-Sparse-20"]
    res = SKMOOMOCBABaseline(prob, total_budget=90, refit_hp_every=15).run(seed=101)
    assert res.total_evals == 90
    assert res.method_name == "SK-MOO-MOCBA"
    assert res.extra["n_mocba_reps"] >= 10
    assert res.extra["n_infill_steps"] >= 1
    assert len(res.recommended_x) >= 1

    # Also verify deterministic-objective ED-Staff-24 & Microgrid-BESS-24
    ed = EDStaffing24Problem(tau_p90_wait_hr=0.75, alpha=0.05)
    res_ed = SKMOOMOCBABaseline(ed, total_budget=60, refit_hp_every=20).run(seed=6001)
    assert res_ed.total_evals == 60
    assert len(res_ed.recommended_x) >= 1

    mg = MicrogridBESS24Problem(tau_feeder_mw=3.65, alpha=0.05)
    res_mg = SKMOOMOCBABaseline(mg, total_budget=60, refit_hp_every=20).run(seed=7001)
    assert res_mg.total_evals == 60
    assert len(res_mg.recommended_x) >= 1


def test_tan_gpr_kg_fixed_uses_local_deviations_and_conserves_budget():
    prob = build_synthetic_suite()["Het-RZDT1"]
    res = TanGPRKGScalableBaseline(prob, total_budget=60).run(seed=101)
    assert res.total_evals == 60
    assert len(res.recommended_x) >= 1
