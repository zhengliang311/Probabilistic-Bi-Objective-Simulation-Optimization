import json

import numpy as np
import pytest

from research_v4 import conditional_knowledge_gradient as kg


def test_binary_branches_are_optimized_separately_before_predictive_averaging(monkeypatch):
    # The terminal choice switches between branches. Optimizing a mixture first
    # can only obtain half the unit utility achieved by branchwise decisions.
    def conditional_risk(base, mean, covariance, action, branch, rng, **kwargs):
        return np.tile([-12., 12.] if branch == 0 else [12., -12.], (len(base), 1))

    monkeypatch.setattr(kg, "probit_condition_paths", conditional_risk)
    result = kg.conditional_path_kg(
        np.zeros((2, 2)), np.zeros((2, 2, 2)), np.ones((2, 2)),
        np.zeros(2), np.array([[9., -9.], [-9., 9.]]), [0], [1., 1.],
        np.random.default_rng(23), n_paths=16, n_fantasies=3, max_selected=1)
    action = result["actions"][0]
    assert action["branch_probabilities"] == [.5, .5]
    assert action["branch_selected_indices"] == [[[0], [1]]] * 3
    np.testing.assert_allclose(action["branch_utilities"], np.ones((3, 2)))
    np.testing.assert_allclose(action["posterior_utilities"], np.ones(3))
    assert result["posterior_terminal_solves"] == 6
    expected_gain = np.asarray(action["posterior_utilities"]) - action["incumbent_posterior_utilities"]
    np.testing.assert_allclose(action["decision_gains"], expected_gain)
    assert action["paired_gain"] == pytest.approx(expected_gain.mean())


def test_outer_fantasies_include_single_response_noise_and_conditional_update_receives_it(monkeypatch):
    forwarded_noise = []
    original = kg.gaussian_condition_paths

    def capture_noise(base, covariance, action, observation, noise, rng, **kwargs):
        forwarded_noise.append(noise)
        return original(base, covariance, action, observation, noise, rng, **kwargs)

    monkeypatch.setattr(kg, "gaussian_condition_paths", capture_noise)
    means, observations = np.array([[.25, .5]]), []
    for noise in (np.array([[.25, 4.]]), np.array([[1., 16.]])):
        result = kg.conditional_path_kg(
            means, np.zeros((2, 1, 1)), noise, np.array([-100.]), np.zeros((1, 1)),
            [0], [1., 1.], np.random.default_rng(45), n_paths=4, n_fantasies=8)
        observations.append(np.asarray(result["actions"][0]["fantasy_objective_observations"]))
    assert np.all(np.std(observations[0], axis=0) > 0)
    np.testing.assert_allclose(observations[1] - means, 2 * (observations[0] - means), atol=1e-14)
    assert forwarded_noise[:16] == [.25, 4.] * 8
    assert forwarded_noise[16:] == [1., 16.] * 8


def test_default_terminal_k_is_eight_not_action_count_and_zero_mass_branch_is_skipped():
    first = np.linspace(0., 1., 16)
    means = np.column_stack((first, 1. - first))
    result = kg.conditional_path_kg(
        means, np.zeros((2, 16, 16)), np.full((16, 2), .1),
        np.full(16, -100.), np.zeros((16, 16)), np.arange(16), [1.1, 1.1],
        np.random.default_rng(9), n_paths=2, n_fantasies=1)
    assert len(result["baseline_indices"]) == 8
    assert result["validation_cutoff"] == 13
    assert result["posterior_terminal_solves"] == 16
    for action in result["actions"]:
        assert action["branch_probabilities"] == [1., 0.]
        assert action["branch_utilities"][0][1] is None
        assert action["branch_selected_indices"][0][1] is None
        assert len(action["branch_selected_indices"][0][0]) == 8
        assert action["kg"] == pytest.approx(0., abs=1e-12)
        assert action["paired_gain"] == pytest.approx(0., abs=1e-12)
        assert action["kg_standard_error"] is None
    json.dumps(result, allow_nan=False)


def test_uninformative_action_reuses_inner_paths_without_spurious_resampling_gain():
    means = np.array([[0., 1.], [1., 0.], [.7, .7]])
    covariance = np.diag([.3, .3, 0.])
    result = kg.conditional_path_kg(
        means, np.stack((covariance, covariance)), np.full((3, 2), .1),
        np.array([-3., -3., -100.]), np.diag([.5, .5, 0.]), [2], [2., 2.],
        np.random.default_rng(91), n_paths=16, n_fantasies=3, max_selected=1)
    action = result["actions"][0]
    np.testing.assert_allclose(action["posterior_utilities"], result["baseline_utility"], atol=1e-14)
    assert action["kg"] == pytest.approx(0., abs=1e-14)
    assert action["paired_gain"] == pytest.approx(0., abs=1e-14)


def test_separate_fantasy_stream_preserves_selection_paths_and_shared_prefix():
    covariance = np.array([[.1, .03], [.03, .2]])
    results, states = [], []
    for fantasies in (2, 5):
        selection_rng = np.random.default_rng(221)
        results.append(kg.conditional_path_kg(
            np.array([[.2, .7], [.6, .2]]), np.stack((covariance, covariance)),
            np.full((2, 2), .1), np.full(2, -2.), covariance, [0, 1], [1., 1.],
            selection_rng, n_paths=12, n_fantasies=fantasies, max_selected=1,
            fantasy_rng=np.random.default_rng(222)))
        states.append(selection_rng.bit_generator.state)
    short, long = results
    assert states[0] == states[1]
    assert short["baseline_indices"] == long["baseline_indices"]
    assert short["baseline_utility"] == long["baseline_utility"]
    for first, second in zip(short["actions"], long["actions"]):
        for key in ("fantasy_objective_observations", "branch_selected_indices", "branch_utilities",
                    "incumbent_branch_utilities", "posterior_utilities"):
            assert first[key] == second[key][:2]
        assert len(first["fantasy_seconds"]) == 2
        assert len(second["fantasy_seconds"]) == 5
        assert first["action_setup_seconds"] >= 0
        assert sum(first["fantasy_seconds"])+first["action_setup_seconds"] <= first["seconds"]


def test_explicit_none_fantasy_rng_preserves_historical_random_stream():
    results, states = [], []
    for kwargs in ({}, {"fantasy_rng": None}):
        rng = np.random.default_rng(321)
        results.append(kg.conditional_path_kg(
            np.array([[.2, .5]]), np.full((2, 1, 1), .1), np.full((1, 2), .1),
            np.array([-2.]), np.array([[.1]]), [0], [1., 1.], rng,
            n_paths=6, n_fantasies=2, **kwargs))
        states.append(rng.bit_generator.state)
    assert states[0] == states[1]
    assert results[0]["baseline_utility"] == results[1]["baseline_utility"]
    first, second = results[0]["actions"][0], results[1]["actions"][0]
    timing = {"seconds", "action_setup_seconds", "fantasy_seconds"}
    assert {k: v for k, v in first.items() if k not in timing} == {
        k: v for k, v in second.items() if k not in timing}
