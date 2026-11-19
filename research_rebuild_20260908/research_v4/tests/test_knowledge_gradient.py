import json

import numpy as np
import pytest
from scipy.stats import norm

from research_v4.knowledge_gradient import _observation_weights, finite_particle_kg


@pytest.mark.parametrize("violation", [0., 1.])
def test_single_response_particle_likelihood_matches_gaussian_bernoulli_enumeration(violation):
    means = np.array([[0., 0.], [1., -1.], [.3, .5]])
    risks = np.array([.02, .1, .7])
    variances = np.array([.5, 2.])
    observation = np.array([.2, -.1, violation])
    likelihood = np.prod(norm.pdf(observation[:2], loc=means, scale=np.sqrt(variances)), axis=1)
    likelihood *= risks if violation else 1-risks
    expected = likelihood/likelihood.sum()
    posterior = _observation_weights(means, risks, variances, observation)
    np.testing.assert_allclose(posterior, expected, rtol=1e-14)
    assert not np.allclose(posterior, likelihood**8/np.sum(likelihood**8))


def test_shared_fantasies_and_posterior_terminal_utility_match_two_particle_enumeration():
    points = np.array([[[0., 0.], [.8, .8]], [[.8, .8], [0., 0.]]])
    risks = np.zeros((2, 2))
    variances = np.full((2, 2), .1)
    result = finite_particle_kg(points, risks, variances, [0, 1], [1, 1],
                                np.random.default_rng(81), n_fantasies=3, max_selected=1)
    rng = np.random.default_rng(81)
    parents = rng.integers(2, size=3)
    normals = rng.standard_normal((3, 2))
    rng.random(3)
    assert result["baseline_utility"] == pytest.approx(.52)
    assert result["fantasy_parent_indices"] == parents.tolist()
    for action, row in enumerate(result["actions"]):
        observations = np.asarray(row["fantasy_observations"])
        np.testing.assert_array_equal(observations[:, :2], points[parents, action]+normals*np.sqrt(.1))
        np.testing.assert_array_equal(observations[:, 2], np.zeros(3))
        expected_utilities, expected_incumbent = [], []
        for fantasy, observation in enumerate(observations):
            likelihood = np.prod(norm.pdf(observation[:2], points[:, action], np.sqrt(.1)), axis=1)
            posterior = likelihood/likelihood.sum()
            set_utilities = posterior@np.prod(1-points, axis=2)
            expected_utilities.append(float(set_utilities.max()))
            expected_incumbent.append(float(set_utilities[result["baseline_indices"][0]]))
            assert row["posterior_indices"][fantasy] == [int(set_utilities.argmax())]
            assert row["ess"][fantasy] == pytest.approx(1/np.sum(posterior**2))
            assert row["generating_particle_weight"][fantasy] == pytest.approx(posterior[parents[fantasy]])
        np.testing.assert_allclose(row["posterior_utilities"], expected_utilities)
        np.testing.assert_allclose(row["incumbent_posterior_utilities"], expected_incumbent)
        assert row["kg"] == pytest.approx(np.mean(expected_utilities)-.52)
        gains = np.asarray(expected_utilities)-expected_incumbent
        np.testing.assert_allclose(row["decision_gains"], gains)
        assert row["kg_control_variate"] == pytest.approx(gains.mean())
        assert row["decision_gain_standard_error"] == pytest.approx(gains.std(ddof=1)/np.sqrt(3))
    json.dumps(result, allow_nan=False)


def test_uninformative_action_has_zero_information_value_and_default_terminal_k_eight():
    points = np.array([[[0., 0.], [.8, .8], [.5, .5]],
                       [[.8, .8], [0., 0.], [.5, .5]]])
    result = finite_particle_kg(points, np.zeros((2, 3)), np.full((3, 2), .1), [2], [1, 1],
                                np.random.default_rng(1), n_fantasies=2)
    row = result["actions"][0]
    assert result["validation_cutoff"] == 13
    np.testing.assert_allclose(row["ess"], [2., 2.])
    assert row["kg"] == pytest.approx(0., abs=1e-14)
    assert row["kg_control_variate"] == pytest.approx(0., abs=1e-14)


def test_external_fantasy_preserves_negative_raw_estimate_and_consumes_no_randomness():
    points = np.array([[[0., 0.]], [[.8, .8]]])
    rng = np.random.default_rng(19)
    state = rng.bit_generator.state
    result = finite_particle_kg(points, np.zeros((2, 1)), np.full((1, 2), .01), [0], [1, 1],
                                rng, n_fantasies=1,
                                fantasy_observations=np.array([[[.8, .8, 0.]]]))
    assert rng.bit_generator.state == state
    assert result["fantasy_source"] == "external"
    assert result["fantasy_parent_indices"] is None
    row = result["actions"][0]
    assert row["generating_particle_weight"] is None
    assert row["kg"] < -.47
    assert row["kg_control_variate"] == pytest.approx(0., abs=1e-14)
    assert row["kg_standard_error"] is None
    assert row["decision_gain_standard_error"] is None
