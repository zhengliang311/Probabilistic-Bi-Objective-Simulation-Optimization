"""Focused checks for the independent saved-state numerical audit."""

from io import BytesIO
from types import SimpleNamespace

import numpy as np
import pytest

from research_v4 import analyze_tan_action_mc_v415 as audit
from research_v4 import diagnose_tan_action_mc_v415 as run


def test_joint_fantasy_has_two_reused_objective_draws_and_fixed_tail_mass():
    for problem in audit.PROBLEMS:
        for role in ("Y0", "Y1"):
            expected = audit._expected_fantasy(problem, role)
            actual = run.quadrature_fantasies(problem, role)
            assert set(expected) == set(actual)
            for key in expected:
                np.testing.assert_array_equal(actual[key], expected[key])
            objective = actual["objective_normals"].reshape(16, 2, 2)
            np.testing.assert_array_equal(
                objective, np.broadcast_to(objective[0], objective.shape))
            assert len(np.unique(actual["risk_uniforms"])) == 16
            assert actual["fantasy_weights"].sum() == pytest.approx(1.)
            assert actual["fantasy_weights"][
                actual["stratum_by_fantasy"] == 1].sum() == pytest.approx(.05)
        for role in ("F0", "F1"):
            expected = audit._expected_fantasy(problem, role)
            actual = run.reference_fantasies(problem, role)
            for key in expected:
                np.testing.assert_array_equal(actual[key], expected[key])
            np.testing.assert_array_equal(
                np.sort(actual["stratum_index_by_fantasy"]), np.arange(64))


def test_joint_product_observation_audit_catches_unshared_objective():
    objective = np.tile([[1., 2.], [3., 4.]], (16, 1))
    risk = np.repeat(np.arange(16, dtype=float), 2)
    row = {"cell": "toy", "selection": {"actions": [{
        "fantasy_objective_observations": objective.tolist(),
        "fantasy_g_observations": risk.tolist()}]}}
    audit._check_joint_product_observations(row)
    row["selection"]["actions"][0]["fantasy_objective_observations"][2][0] += .1
    with pytest.raises(ValueError, match="Cartesian fantasy reuse"):
        audit._check_joint_product_observations(row)


def test_path_score_audit_separates_internal_rank_from_all_zero_fallback(
        monkeypatch):
    monkeypatch.setattr(audit, "EVALUATION_PATHS", 8)
    indices = [1, 0]
    samples = np.zeros((2, 8))
    path = BytesIO()
    np.savez_compressed(path, action_indices=indices, paired_gains=samples)
    path.seek(0)
    state = {
        "pool": [[0], [1], [2]],
        "proposal": SimpleNamespace(selected_design=(2,)),
        "observed_designs": {(0,)},
        "labels": {1: "new", 0: "repeat"},
    }
    pair = {"first_action": 1, "second_action": 0,
            "difference": 0., "paired_mcse": 0.}
    row = {
        "cell": "toy", "top_gap_paired_mcse": 0.,
        "independent_action_scores": [
            {"action_index": 1, "type": "new", "paired_gain": 0.,
             "paired_gain_standard_error": 0., "n_saved_fantasies": 32},
            {"action_index": 0, "type": "repeat", "paired_gain": 0.,
             "paired_gain_standard_error": 0., "n_saved_fantasies": 32},
        ],
        "fixed_first_new_minus_first_repeat": pair.copy(),
        "posthoc_best_new_minus_best_repeat": pair.copy(),
        "all_zero_paired_gain": True,
        "acquisition": {"fallback_triggered": True},
        "selected_pool_index": 2, "selected_design": [2], "selected_type": "new",
    }
    result = audit._check_scores_and_action(
        row, path, indices, np.full(32, 1/32), state)
    assert result["top_action"] == 0
    assert result["selected_action"] == 2
    row["selected_pool_index"] = result["top_action"]
    row["selected_design"] = state["pool"][result["top_action"]]
    path.seek(0)
    with pytest.raises(ValueError, match="action ranking or fallback"):
        audit._check_scores_and_action(
            row, path, indices, np.full(32, 1/32), state)
