from copy import deepcopy
import json

import numpy as np
import pytest
from scipy.special import ndtr, ndtri

from research_v4 import independent_conditional_utility as independent


def _saved(baseline, actions, masses, selections, fantasies):
    return {"baseline_indices": baseline, "actions_ranked": [
        {"action_index": action, "type": "new" if action == 0 else "repeat",
         "kg": .02, "paired_gain": .03, "branch_probabilities": masses,
         "fantasy_objective_observations": fantasies,
         "branch_selected_indices": selections}
        for action in actions]}


def test_identical_fixed_sets_have_exact_zero_paired_gain_and_saved_objects_are_unchanged(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("fixed-set evaluation must not run greedy selection")

    monkeypatch.setattr("research_v4.terminal.greedy_terminal_selection", forbidden)
    monkeypatch.setattr("research_v4.conditional_knowledge_gradient.greedy_terminal_selection", forbidden)
    means = np.array([[.2, .5], [.5, .2]])
    covariance = np.diag([.1, .2])
    risk_mean, risk_covariance = np.full(2, -4.), np.diag([.1, .1])
    pbar = float(ndtr(-4 / np.sqrt(1.1)))
    saved = _saved([0, 1], [0, 1], [1-pbar, pbar],
                   [[[1, 0], [1, 0]], [[0, 1], [1, 0]]], [[.2, .5], [.5, .2]])
    before = deepcopy(saved)
    result = independent.evaluate_saved_sets(
        means, np.stack((covariance, covariance)), np.full((2, 2), .1),
        risk_mean, risk_covariance, [0, 1], [2., 2.], saved,
        np.random.default_rng(31), n_paths=64)
    assert saved == before
    for action in result["actions_ranked"]:
        assert action["paired_gain"] == action["paired_gain_standard_error"] == 0.
        assert action["paired_gain_minus_original"] == -.03
    assert result["fixed_set_evaluations"] == 9
    assert result["posterior_branch_evaluations"] == 8
    assert result["greedy_solves"] == result["new_physical_calls"] == 0
    assert result["rankings"]["paired_gain"]["top_gap_paired_mcse"] == 0.
    json.dumps(result, allow_nan=False)


def test_branch_and_fantasy_averaging_precede_path_mcse_and_cross_action_gap_is_paired(monkeypatch):
    # Fixed paths make both levels of averaging and the evaluation-path SE
    # explicit. Conditional-distribution helper mathematics has separate tests.
    first_paths = np.array([[0., .4], [.5, 1.2], [1., 1.8]])
    base_draws = iter([first_paths, np.zeros((3, 2)), np.full((3, 2), -100.)])
    monkeypatch.setattr(independent, "_draw_paths", lambda *args: next(base_draws).copy())
    monkeypatch.setattr(independent, "gaussian_condition_paths",
                        lambda base, covariance, action, observation, noise, rng, **kwargs: base + observation)
    monkeypatch.setattr(independent, "probit_condition_paths",
                        lambda base, *args, **kwargs: np.full_like(base, -100.))
    saved = _saved([0], [0, 1], [.75, .25],
                   [[[0], [1]], [[0], [1]]], [[0., 0.], [.5, 0.]])
    result = independent.evaluate_saved_sets(
        np.zeros((2, 2)), np.zeros((2, 2, 2)), np.ones((2, 2)),
        np.full(2, ndtri(.25)), np.zeros((2, 2)), [0, 1], [3., 1.], saved,
        np.random.default_rng(5), n_paths=3)
    paired_paths = -.25 * (first_paths[:, 1] - first_paths[:, 0])
    raw_paths = paired_paths - .25
    expected_se = paired_paths.std(ddof=1) / np.sqrt(3)
    for action in result["actions_ranked"]:
        assert action["paired_gain"] == pytest.approx(paired_paths.mean())
        assert action["kg"] == pytest.approx(raw_paths.mean())
        assert action["paired_gain_standard_error"] == pytest.approx(expected_se)
        assert action["kg_standard_error"] == pytest.approx(expected_se)
        assert action["kg"] < 0
    assert result["baseline_utility"] == pytest.approx(2.5)
    assert result["baseline_standard_error"] == pytest.approx(np.std([3., 2.5, 2.], ddof=1) / np.sqrt(3))
    for ranking in result["rankings"].values():
        assert ranking["top_gap"] == ranking["top_gap_paired_mcse"] == 0.
    assert result["saved_objective_fantasies"] == 4
    assert result["posterior_branch_evaluations"] == 8
    assert result["fixed_set_evaluations"] == 13


def test_zero_probability_branch_none_is_skipped_and_mismatched_saved_probability_rejected():
    args = (np.zeros((1, 2)), np.zeros((2, 1, 1)), np.ones((1, 2)),
            np.array([-100.]), np.zeros((1, 1)), [0], [1., 1.])
    saved = _saved([0], [0], [1., 0.], [[[0], None]], [[0., 0.]])
    result = independent.evaluate_saved_sets(*args, saved, np.random.default_rng(1), n_paths=4)
    assert result["posterior_branch_evaluations"] == 1
    assert result["fixed_set_evaluations"] == 2
    assert result["actions_ranked"][0]["paired_gain"] == 0.
    saved["actions_ranked"][0]["branch_probabilities"] = [.9, .1]
    with pytest.raises(ValueError, match="Bernoulli probabilities differ"):
        independent.evaluate_saved_sets(*args, saved, np.random.default_rng(1), n_paths=4)
