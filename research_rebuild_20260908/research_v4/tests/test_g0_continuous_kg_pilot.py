"""Continuous-G conditioning, response chronology and independent scoring."""

import json
from io import StringIO

import numpy as np
import pytest

from research_v4 import g0_continuous_kg_pilot as pilot
from research_v4.conditional_paths import gaussian_condition_paths
from research_v4.terminal import TerminalSelection


def test_continuous_incumbent_policy_replaces_only_lower_utility_fantasy():
    selected = {
        "baseline_indices": [0], "baseline_utility": .4,
        "actions": [{"action_index": 1,
                     "selected_indices": [[1], [1]],
                     "posterior_utilities": [.1, .7],
                     "incumbent_posterior_utilities": [.3, .2]}],
    }
    policy = pilot.augment_continuous_with_incumbent(selected)
    assert selected["actions"][0]["selected_indices"] == [[1], [1]]
    action = policy["actions"][0]
    assert action["greedy_indices"] == [[1], [1]]
    assert action["selected_indices"] == [[0], [1]]
    assert action["used_incumbent"] == [True, False]
    assert action["posterior_utilities"] == [.3, .7]
    assert action["paired_gain"] == pytest.approx(.25)
    assert policy["incumbent_replacements"] == 1


def test_learning_g_stops_before_terminal_and_counts_each_physical_vector(monkeypatch):
    rows = [
        {"event": "responses", "phase": "initialization", "design": [0],
         "values": [[1., 2., -0.3], [2., 3., 0.4]]},
        {"event": "terminal_candidates"},
        {"event": "responses", "phase": "validation", "design": [1],
         "values": [[5., 6., 99.]]},
    ]
    class SavedText:
        def __init__(self, name):
            self.name = name

        def __truediv__(self, name):
            return SavedText(name)

        def read_text(self, encoding=None):
            assert self.name == "protocol.json"
            return json.dumps({"domain_levels": [[0, 1]]})

        def open(self, encoding=None):
            assert self.name == "events.jsonl"
            return StringIO("\n".join(map(json.dumps, rows)))

    monkeypatch.setattr(pilot, "Path", lambda source: SavedText(source))
    x, designs, g = pilot.learning_g("unused", 2)
    np.testing.assert_array_equal(x, [[0.], [0.]])
    assert designs == [(0,), (0,)]
    np.testing.assert_array_equal(g, [-0.3, 0.4])
    with pytest.raises(ValueError, match="learning-call count"):
        pilot.learning_g("unused", 3)


def test_g0_standardization_and_full_pool_gaussian_conditioning():
    mean = np.array([-0.4, -0.2, 0.1])
    covariance = np.array([[0.16, 0.08, 0.02],
                           [0.08, 0.25, 0.10],
                           [0.02, 0.10, 0.36]])
    sigma = 0.2
    h, kh, fitted_sigma = pilot.standardized_g0_moments({
        "mean": mean, "covariance": covariance,
        "noise_variance": np.full(3, sigma**2)})
    assert fitted_sigma == pytest.approx(sigma)
    np.testing.assert_allclose(h, mean/sigma)
    np.testing.assert_allclose(kh, covariance/sigma**2)
    base = np.tile(h, (2, 1))
    low, high = -0.3, -0.1  # Both raw G observations have B=0.
    conditioned = [gaussian_condition_paths(base, kh, 1, g/sigma, 1.,
                                           np.random.default_rng(1),
                                           standard_normals=np.zeros(2))
                   for g in (low, high)]
    gain = covariance[:, 1]/(covariance[1, 1] + sigma**2)
    np.testing.assert_allclose(conditioned[0][0]*sigma,
                               mean + gain*(low-mean[1]))
    np.testing.assert_allclose(conditioned[1][0]*sigma,
                               mean + gain*(high-mean[1]))
    assert conditioned[0][0, 0] != conditioned[1][0, 0]
    assert conditioned[0][0, 2] != conditioned[1][0, 2]
    rng = np.random.default_rng(21)
    prior = rng.multivariate_normal(h, kh, size=40_000)
    posterior = gaussian_condition_paths(
        prior, kh, 1, low/sigma, 1., rng,
        standard_normals=rng.standard_normal(len(prior)))
    expected_covariance = kh - np.outer(kh[:, 1], kh[1, :])/(kh[1, 1] + 1.)
    np.testing.assert_allclose(posterior.mean(axis=0), conditioned[0][0], atol=.025)
    np.testing.assert_allclose(np.cov(posterior, rowvar=False), expected_covariance,
                               atol=.15)
    with pytest.raises(ValueError, match="positive fitted"):
        pilot.standardized_g0_moments({
            "mean": mean, "covariance": covariance,
            "noise_variance": [0.04, 0., 0.04]})


def test_heteroscedastic_standardization_preserves_raw_g_conditioning():
    mean = np.array([-.4, -.2, .1])
    covariance = np.array([[.16, .08, .02],
                           [.08, .25, .10],
                           [.02, .10, .36]])
    sigma = np.array([.2, .3, .5])
    h, kh, fitted_sigma = pilot.standardized_g0_moments({
        "mean": mean, "covariance": covariance,
        "noise_variance": sigma**2})
    np.testing.assert_array_equal(fitted_sigma, sigma)
    rng = np.random.default_rng(113)
    raw_paths = rng.multivariate_normal(mean, covariance, size=64)
    auxiliary = rng.standard_normal(len(raw_paths))
    for action, raw_g in enumerate((-.3, -.1, .2)):
        raw_conditional = gaussian_condition_paths(
            raw_paths, covariance, action, raw_g, sigma[action]**2, rng,
            standard_normals=auxiliary)
        h_conditional = gaussian_condition_paths(
            raw_paths/sigma, kh, action, raw_g/sigma[action], 1., rng,
            standard_normals=auxiliary)
        np.testing.assert_allclose(h_conditional*sigma, raw_conditional,
                                   rtol=1e-13, atol=1e-13)
        raw_mean = (mean + covariance[:, action]
                    * (raw_g-mean[action])/(covariance[action, action]+sigma[action]**2))
        h_mean = h + kh[:, action]*(raw_g/sigma[action]-h[action])/(kh[action, action]+1.)
        raw_cov = (covariance - np.outer(covariance[:, action], covariance[action])
                   / (covariance[action, action]+sigma[action]**2))
        h_cov = kh - np.outer(kh[:, action], kh[action])/(kh[action, action]+1.)
        np.testing.assert_allclose(h_mean*sigma, raw_mean)
        np.testing.assert_allclose(h_cov*np.outer(sigma, sigma), raw_cov)


def test_raw_fantasy_conversion_uses_each_action_scale_and_preserves_g0():
    means = np.array([[.2, .4], [.3, .3], [.4, .2]])
    ycov = np.stack([np.eye(3)*.04]*2)
    noise = np.full((3, 2), .02)
    h = np.array([-2.2, -1.8, -1.9])
    kh = np.array([[.2, .04, .05], [.04, .3, .06], [.05, .06, .25]])
    common = dict(objective_means=means, objective_covariances=ycov,
                  noise_variances=noise, risk_mean=h, risk_covariance=kh,
                  action_indices=[0, 1, 2], reference=[1., 1.],
                  n_paths=24, n_fantasies=3, max_selected=2)

    def select(sigma):
        result = pilot.continuous_path_kg(
            **common, selection_rng=np.random.default_rng(42),
            fantasy_rng=np.random.default_rng(53), sigma=sigma)
        for row in result["actions"]:
            row["type"] = "new"
        return result

    scalar = select(.2)
    constant = select(np.full(3, .2))
    assert scalar == constant
    sigmas = np.array([.1, .3, .7])
    varying = select(sigmas)
    for original, altered in zip(scalar["actions"], varying["actions"]):
        action = original["action_index"]
        np.testing.assert_allclose(np.asarray(altered["fantasy_g_observations"])/sigmas[action],
                                   np.asarray(original["fantasy_g_observations"])/.2)
        assert altered["selected_indices"] == original["selected_indices"]
        assert altered["posterior_utilities"] == original["posterior_utilities"]

    evaluation_args = {key: value for key, value in common.items()
                       if key not in ("n_fantasies", "n_paths")}
    evaluated = [pilot.evaluate_continuous_sets(
        **evaluation_args, saved=saved, rng=np.random.default_rng(65),
        sigma=sigma, n_paths=48)
        for saved, sigma in ((scalar, .2), (constant, np.full(3, .2)),
                             (varying, sigmas))]
    assert evaluated[0] == evaluated[1]
    for original, altered in zip(evaluated[0]["actions"], evaluated[2]["actions"]):
        assert altered["kg"] == pytest.approx(original["kg"], abs=1e-14)
        assert altered["paired_gain"] == pytest.approx(original["paired_gain"], abs=1e-14)


def test_selection_and_independent_evaluation_use_continuous_g(monkeypatch):
    seen = []

    def choose(y, probabilities, reference, **kwargs):
        seen.append(np.asarray(probabilities).copy())
        return TerminalSelection(np.array([0]), np.array([0., 1.]), 13)

    monkeypatch.setattr(pilot, "greedy_terminal_selection_active", choose)

    class FantasyRng:
        def standard_normal(self, size):
            if size == (2, 2):
                return np.zeros(size)
            if size == 2:
                return np.array([0.1, 1.0])
            raise AssertionError(size)

    means = np.array([[0.2, 0.2], [0.3, 0.3]])
    ycov = np.zeros((2, 2, 2))
    noise = np.full((2, 2), 2.)
    h = np.array([-2., -2.])
    kh = np.array([[0.25, 0.2], [0.2, 0.25]])
    selected = pilot.continuous_path_kg(
        means, ycov, noise, h, kh, [0], [1., 1.],
        np.random.default_rng(4), FantasyRng(), sigma=1.,
        n_paths=16, n_fantasies=2, max_selected=1)
    assert len(seen) == 3  # Baseline and each complete-vector fantasy.
    assert all(g < 0 for g in selected["actions"][0]["fantasy_g_observations"])
    assert not np.allclose(seen[1][:, 1], seen[2][:, 1])
    selected["actions"][0]["type"] = "new"
    original = pilot.evaluate_continuous_sets(
        means, ycov, noise, h, kh, [0], [1., 1.], selected,
        np.random.default_rng(8), sigma=1., n_paths=64, max_selected=1)
    selected["actions"][0]["fantasy_g_observations"][1] -= 0.5
    altered = pilot.evaluate_continuous_sets(
        means, ycov, noise, h, kh, [0], [1., 1.], selected,
        np.random.default_rng(8), sigma=1., n_paths=64, max_selected=1)
    assert original["actions"][0]["kg"] != altered["actions"][0]["kg"]
