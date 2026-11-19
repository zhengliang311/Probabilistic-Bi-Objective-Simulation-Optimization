from copy import deepcopy
import json

import numpy as np
import pytest

from research_v4.diagnose_selection_path_allocation import (
    _policy_changes, compare_path_samples, verify_historical_evaluation,
)
from research_v4.prefix_utility_evaluation import evaluate_policy_prefixes


def test_optional_path_samples_reproduce_scores_and_are_removed_before_json():
    saved = {"baseline_indices": [0], "actions_ranked": [{
        "action_index": 0, "type": "new", "branch_probabilities": [1., 0.],
        "branch_greedy_indices": [[[1], None], [[1], None]],
        "branch_used_incumbent": [[False, None], [True, None]],
        "fantasy_objective_observations": [[.2, .4], [.4, .2]],
    }]}
    covariance = np.diag([.1, .2])
    args = (np.array([[.2, .4], [.4, .2]]), np.stack((covariance, covariance)),
            np.full((2, 2), .1), np.full(2, -100.), np.zeros((2, 2)), [0], [2., 2.], saved)
    original = evaluate_policy_prefixes(*args, np.random.default_rng(3), prefixes=(2,), n_paths=8)
    extended = evaluate_policy_prefixes(*args, np.random.default_rng(3), prefixes=(2,), n_paths=8,
                                        include_path_samples=True)
    assert "_path_samples" not in original
    samples = extended.pop("_path_samples")
    assert original["prefixes"][0]["actions_ranked"] == extended["prefixes"][0]["actions_ranked"]
    row = extended["prefixes"][0]["actions_ranked"][0]
    for metric in ("kg", "paired_gain", "greedy_kg", "greedy_paired_gain", "policy_improvement"):
        assert samples[metric][0].shape == (8,)
        assert row[metric] == pytest.approx(samples[metric][0].mean())
    np.testing.assert_allclose(samples["paired_gain"][0], samples["posterior_policy_utility"][0]
                               - samples["incumbent_posterior_utility"][0])
    np.testing.assert_allclose(samples["kg"][0], samples["posterior_policy_utility"][0]
                               - samples["prior_incumbent_utility"][0])
    json.dumps(extended, allow_nan=False)


def test_configuration_delta_uses_each_policy_baseline_and_paired_path_error():
    old_post, new_post = np.array([1., 2., 3.]), np.array([2., 4., 6.])
    old_a0, new_a0 = np.array([.5, 1., 1.5]), np.array([1., 2., 3.])
    old_prior, new_prior = np.array([.3, .6, .9]), np.array([.6, 1.2, 1.8])

    def paths(post, incumbent, prior):
        return {"paired_gain": {0: post - incumbent}, "kg": {0: post - prior},
                "posterior_policy_utility": {0: post},
                "incumbent_posterior_utility": {0: incumbent},
                "prior_incumbent_utility": {0: prior}}

    row = compare_path_samples(paths(old_post, old_a0, old_prior),
                               paths(new_post, new_a0, new_prior), {0: "repeat"})[0]
    paired_difference = (new_post - new_a0) - (old_post - old_a0)
    assert row["paired_gain_difference"] == pytest.approx(paired_difference.mean())
    assert row["paired_gain_difference_standard_error"] == pytest.approx(
        paired_difference.std(ddof=1) / np.sqrt(3))
    assert row["paired_gain_difference"] == pytest.approx(
        row["posterior_policy_utility_difference"] - row["incumbent_posterior_utility_difference"])
    assert row["kg_difference"] == pytest.approx(
        row["posterior_policy_utility_difference"] - row["prior_incumbent_utility_difference"])


def test_historical_replay_is_exact_for_baseline_and_both_action_scores():
    row = {"action_index": 3, "kg": .1, "paired_gain": .2,
           "kg_standard_error": .01, "paired_gain_standard_error": .02}
    historical = {"baseline_utility": .7, "baseline_standard_error": .03,
                  "prefixes": [{"n_fantasies": 8, "actions_ranked": [row]},
                               {"n_fantasies": 32, "actions_ranked": []}]}
    evaluated = deepcopy(historical)
    evaluated["prefixes"] = evaluated["prefixes"][:1]
    verify_historical_evaluation(evaluated, historical)
    evaluated["prefixes"][0]["actions_ranked"][0]["paired_gain"] += 1e-10
    with pytest.raises(AssertionError):
        verify_historical_evaluation(evaluated, historical)


def test_policy_change_counts_ignore_set_order_and_require_identical_fantasy_prefix():
    old_row = {
        "action_index": 2, "type": "repeat", "branch_probabilities": [1., 0.],
        "fantasy_objective_observations": [[1., 2.], [3., 4.], [5., 6.]],
        "branch_selected_indices": [[[0, 1], None], [[0], None], [[1], None]],
        "branch_greedy_indices": [[[0, 1], None], [[0], None], [[1], None]],
        "branch_used_incumbent": [[False, None], [False, None], [False, None]],
    }
    new_row = deepcopy(old_row)
    new_row["fantasy_objective_observations"] = new_row["fantasy_objective_observations"][:2]
    new_row["branch_selected_indices"] = [[[1, 0], None], [[1], None]]
    new_row["branch_greedy_indices"] = [[[1, 0], None], [[0], None]]
    new_row["branch_used_incumbent"] = [[False, None], [True, None]]
    old, new = {"actions": [old_row]}, {"actions": [new_row]}
    row = _policy_changes(old, new, n_fantasies=2)[0]
    assert row["actual_set_changes"] == row["incumbent_decision_changes"] == 1
    assert row["greedy_set_changes"] == 0
    assert row["compared_branches"] == 2
    new_row["fantasy_objective_observations"][0][0] += .1
    with pytest.raises(AssertionError):
        _policy_changes(old, new, n_fantasies=2)
