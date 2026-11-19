from copy import deepcopy
import json

import numpy as np
import pytest

from research_v4 import prefix_utility_evaluation as evaluation


def _saved(baseline, actions, greedy_sets, flags, fantasies):
    return {"baseline_indices": baseline, "actions_ranked": [
        {"action_index": action, "type": "new" if action == 0 else "repeat",
         "kg": .1, "paired_gain": .1, "branch_probabilities": [1., 0.],
         "branch_greedy_indices": greedy_sets, "branch_used_incumbent": flags,
         "branch_greedy_utilities": [[.2, None]] * len(fantasies),
         "fantasy_objective_observations": fantasies}
        for action in actions]}


def test_same_sets_have_zero_paired_gain_without_recomputing_prefix_or_mutating_saved_policy(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("prefix evaluation must not reselect sets")

    monkeypatch.setattr("research_v4.terminal.greedy_terminal_selection", forbidden)
    monkeypatch.setattr("research_v4.conditional_knowledge_gradient.greedy_terminal_selection", forbidden)
    saved = _saved([0, 1], [0], [[[1, 0], None]] * 4,
                   [[False, None]] * 4, [[.2, .5], [.5, .2], [.4, .3], [.3, .4]])
    before = deepcopy(saved)
    covariance = np.diag([.1, .2])
    result = evaluation.evaluate_policy_prefixes(
        np.array([[.2, .5], [.5, .2]]), np.stack((covariance, covariance)), np.full((2, 2), .1),
        np.full(2, -100.), np.zeros((2, 2)), [0], [2., 2.], saved, np.random.default_rng(33),
        prefixes=(2, 4), n_paths=16)
    assert saved == before
    assert result["saved_objective_fantasies"] == result["posterior_branch_evaluations"] == 4
    assert result["fixed_set_evaluations"] == 5
    assert result["greedy_solves"] == result["new_physical_calls"] == 0
    for prefix in result["prefixes"]:
        row = prefix["actions_ranked"][0]
        for metric in ("paired_gain", "greedy_paired_gain", "policy_improvement"):
            assert row[metric] == row[f"{metric}_standard_error"] == 0.
            assert row[f"{metric}_conditional_outer_mcse"] == 0.
        assert row["incumbent_replacements"] == 0
    json.dumps(result, allow_nan=False)


def test_policy_decisions_are_frozen_and_prefix_mcse_uses_common_paths(monkeypatch):
    first_paths = np.array([[0., .4], [.5, 1.2], [1., 1.8]])
    base_draws = iter([first_paths, np.zeros((3, 2)), np.full((3, 2), -100.)])
    monkeypatch.setattr(evaluation, "_draw_paths", lambda *args: next(base_draws).copy())

    def conditional_objectives(base, covariance, action, observation, noise, rng, **kwargs):
        paths = base.copy()
        paths[:, 1] += observation
        return paths

    monkeypatch.setattr(evaluation, "gaussian_condition_paths", conditional_objectives)
    monkeypatch.setattr(evaluation, "probit_condition_paths", lambda base, *args, **kwargs: base.copy())
    # Selection samples chose G for the first two fantasies and A0 for the
    # last two. Independent evaluation finds each of these decisions worse;
    # it must preserve them, including the negative policy-improvement score.
    saved = _saved([0], [0, 1], [[[1], None]] * 4,
                   [[False, None], [False, None], [True, None], [True, None]],
                   [[0., 0.], [0., 0.], [-1., 0.], [-1., 0.]])
    result = evaluation.evaluate_policy_prefixes(
        np.zeros((2, 2)), np.zeros((2, 2, 2)), np.ones((2, 2)), np.full(2, -100.),
        np.zeros((2, 2)), [0, 1], [3., 1.], saved, np.random.default_rng(9),
        prefixes=(2, 4), n_paths=3)
    distance = first_paths[:, 1] - first_paths[:, 0]
    path_se = distance.std(ddof=1) / np.sqrt(3)
    short, long = result["prefixes"]
    for row in short["actions_ranked"]:
        assert row["paired_gain"] == pytest.approx(-distance.mean())
        assert row["paired_gain_standard_error"] == pytest.approx(path_se)
        assert row["paired_gain_conditional_outer_mcse"] == 0.
        assert row["policy_improvement"] == 0.
    for row in long["actions_ranked"]:
        assert row["paired_gain"] == pytest.approx(-.5 * distance.mean())
        assert row["paired_gain_standard_error"] == pytest.approx(.5 * path_se)
        assert row["paired_gain_conditional_outer_mcse"] == pytest.approx(distance.mean() / (2 * np.sqrt(3)))
        assert row["greedy_paired_gain"] == pytest.approx(.5 - distance.mean())
        assert row["policy_improvement"] == pytest.approx(.5 * (distance.mean() - 1))
        assert row["policy_improvement"] < 0
        assert row["incumbent_replacements"] == 2
        assert row["incumbent_probability_weighted_frequency"] == .5
    for row in result["prefix_differences"]:
        assert row["paired_gain_difference"] == pytest.approx(.5 * distance.mean())
        assert row["paired_gain_difference_standard_error"] == pytest.approx(.5 * path_se)
        assert row["greedy_paired_gain_difference"] == pytest.approx(.5)
        assert row["greedy_paired_gain_difference_standard_error"] == pytest.approx(0., abs=1e-15)
    for prefix in result["prefixes"]:
        assert prefix["rankings"]["paired_gain"]["top_gap_paired_mcse"] == 0.
    assert result["saved_objective_fantasies"] == 8
    assert result["fixed_set_evaluations"] == 17
