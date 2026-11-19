"""The new numerical role draws must match the intended crossed design."""

from types import SimpleNamespace

import numpy as np
from scipy.special import ndtr

from research_v4 import diagnose_tan_action_mc_crossed as prior
from research_v4 import diagnose_tan_action_mc_v412 as diagnostic


def _toy():
    return {
        "objective_means": np.asarray([[.5, .5], [.55, .55]]),
        "objective_covariances": np.asarray([np.eye(2)*.25, np.eye(2)*.25]),
        "noise_variances": np.full((2, 2), .05),
        "risk_mean": np.full(2, -4.),
        "risk_covariance": np.eye(2)*.04,
        "action_indices": np.asarray([1, 0]),
        "reference": (2., 2.),
    }


def test_new_fantasy_batches_have_exact_one_per_normal_stratum():
    assert len(set(diagnostic.ALL_ROLE_STREAMS.values())) == 10
    first = diagnostic.stratified_fantasy_draws("B", "F2")
    second = diagnostic.stratified_fantasy_draws("B", "F3")
    for label, batch in (("F2", first), ("F3", second)):
        objectives = batch["objective_normals"]
        risk = batch["risk_normals"]
        uniforms = batch["risk_uniforms"]
        strata = batch["stratum_index_by_fantasy"]
        assert objectives.shape == (64, 2)
        assert risk.shape == uniforms.shape == strata.shape == (64,)
        assert np.isfinite(objectives).all() and np.isfinite(risk).all()
        np.testing.assert_array_equal(np.sort(strata), np.arange(64))
        np.testing.assert_array_equal(np.floor(64*uniforms).astype(int), strata)
        np.testing.assert_allclose(ndtr(risk), uniforms, rtol=0., atol=1e-15)
        assert risk.min() < -2.15 and risk.max() > 2.15
        rng = diagnostic._rng(label, "B")
        np.testing.assert_array_equal(objectives, rng.standard_normal((64, 2)))
        assert not np.array_equal(objectives[:, 0], objectives[:, 1])
    assert not np.array_equal(first["risk_uniforms"], second["risk_uniforms"])
    assert not np.array_equal(first["objective_normals"], second["objective_normals"])


def test_new_selection_dimensions_and_fixed_old_role_arrays():
    parameters = _toy()
    b = diagnostic._draws_for_arm(parameters, "B")
    a = diagnostic._draws_for_arm(parameters, "A")
    assert set(b) == {"S0", "S1", "F2", "F3", "E0", "E1"}
    assert set(a) == {"S2", "S3", "F0", "F1", "E0", "E1"}
    assert b["S0"]["base_objectives"].shape == (512, 2, 2)
    assert a["S2"]["base_objectives"].shape == (1024, 2, 2)
    assert a["S3"]["base_risk"].shape == (1024, 2)
    assert b["F2"]["risk_normals"].shape == (64,)
    assert a["F0"]["risk_normals"].shape == (16,)
    for arm, draws in (("B", b), ("A", a)):
        for label in ("E0", "E1"):
            old = prior._evaluation_draws(parameters, arm, label)
            assert draws[label]["base_objectives"].shape == (8192, 2, 2)
            for key in old:
                np.testing.assert_array_equal(draws[label][key], old[key])
    for label in ("S0", "S1"):
        old = prior._selection_draws(parameters, "B", label)
        for key in old:
            np.testing.assert_array_equal(b[label][key], old[key])
    for label in ("F0", "F1"):
        old = prior._fantasy_draws("A", label)
        for key in old:
            np.testing.assert_array_equal(a[label][key], old[key])
    assert not np.array_equal(a["S2"]["base_risk"], a["S3"]["base_risk"])


def test_cell_uses_explicit_aligned_paths_and_correct_scaled_metadata(monkeypatch):
    parameters = _toy()
    state = {
        "parameters": parameters,
        "terminal": {"max_selected": 1, "n_validation": 512,
                     "alpha": .05, "delta": .05},
        "labels": {1: "new", 0: "repeat"},
        "sigma": 1., "pool": [[0], [1]],
        "observed_designs": {(0,)},
        "proposal": SimpleNamespace(
            pool_designs=[(0,), (1,)], selected_design=(0,)),
    }
    roles = dict(diagnostic.ARM_ROLES["B"], selection_paths=8, fantasies=4)
    monkeypatch.setitem(diagnostic.ARM_ROLES, "B", roles)
    monkeypatch.setattr(diagnostic, "EVALUATION_PATHS", 16)
    draws = {
        "S0": prior._selection_draws(parameters, "B", "S0", n_paths=8),
        "F2": diagnostic.stratified_fantasy_draws("B", "F2", n_strata=4),
        "E0": prior._evaluation_draws(parameters, "B", "E0", n_paths=16),
    }
    before = {key: value.copy() for key, value in draws["E0"].items()}
    summary, paired = diagnostic.score_cell(
        state, "B", "S0", "F2", "E0", draws)
    repeated, repeated_paths = diagnostic.score_cell(
        state, "B", "S0", "F2", "E0", draws)
    assert summary["numerical_settings"]["selection_paths"] == 8
    assert summary["numerical_settings"]["fantasies"] == 4
    assert summary["numerical_settings"]["evaluation_paths"] == 16
    assert summary["action_indices_in_path_file_order"] == [1, 0]
    assert paired.shape == (2, 16)
    np.testing.assert_array_equal(paired, repeated_paths)
    assert summary["independent_action_scores"] == repeated["independent_action_scores"]
    assert len(summary["nonbaseline_by_fantasy"][
        "nonbaseline_action_count_by_fantasy"]) == 4
    assert all("used_incumbent" in row for row in summary["selection"]["actions"])
    for key, array in before.items():
        np.testing.assert_array_equal(draws["E0"][key], array)


def test_a_1024_selection_paths_keep_fantasy_observations_aligned(monkeypatch):
    parameters = _toy()
    state = {
        "parameters": parameters,
        "terminal": {"max_selected": 1, "n_validation": 512,
                     "alpha": .05, "delta": .05},
        "labels": {1: "new", 0: "repeat"},
        "sigma": 1., "pool": [[0], [1]],
        "observed_designs": {(0,)},
        "proposal": SimpleNamespace(
            pool_designs=[(0,), (1,)], selected_design=(0,)),
    }
    monkeypatch.setattr(diagnostic, "EVALUATION_PATHS", 16)
    draws = {
        "S2": diagnostic.selection_draws(parameters, "A", "S2"),
        "S3": diagnostic.selection_draws(parameters, "A", "S3"),
        "F0": prior._fantasy_draws("A", "F0"),
        "E0": prior._evaluation_draws(parameters, "A", "E0", n_paths=16),
    }
    first, _ = diagnostic.score_cell(state, "A", "S2", "F0", "E0", draws)
    second, _ = diagnostic.score_cell(state, "A", "S3", "F0", "E0", draws)
    assert first["numerical_settings"]["selection_paths"] == 1024
    assert first["numerical_settings"]["fantasies"] == 16
    assert first["numerical_settings"]["evaluation_paths"] == 16
    assert first["action_indices_in_path_file_order"] == [1, 0]
    for a, b in zip(first["selection"]["actions"], second["selection"]["actions"]):
        assert a["fantasy_objective_observations"] == b["fantasy_objective_observations"]
        assert a["fantasy_g_observations"] == b["fantasy_g_observations"]
