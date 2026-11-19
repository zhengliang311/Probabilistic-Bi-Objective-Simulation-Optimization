from itertools import product

import numpy as np
import pytest
from scipy.stats import binom

from research_v4.terminal import (
    expected_hypervolume_2d,
    greedy_terminal_selection,
    greedy_terminal_selection_active,
    hypervolume_2d,
    retained_hypervolume_paths,
    validation_cutoff,
)


def _enumerated_expected_hv(points, weights, reference):
    result = 0.0
    for retained in product((False, True), repeat=len(points)):
        retained = np.asarray(retained)
        probability = np.prod(np.where(retained, weights, 1 - weights))
        result += probability * hypervolume_2d(points[retained], reference)
    return result


def test_exact_hypervolume_handles_overlap_dominance_duplicates_and_reference():
    points = [[0.2, 0.7], [0.5, 0.3], [0.8, 0.8], [0.2, 0.7], [1.2, -1]]
    assert hypervolume_2d(points, [1, 1]) == pytest.approx(0.3 * 0.3 + 0.5 * 0.7)
    assert hypervolume_2d([], [1, 1]) == 0


def test_weighted_hypervolume_matches_independent_retention_enumeration():
    points = np.array([[[0.2, 0.7], [0.5, 0.3], [0.2, 0.7], [1.2, -1]],
                       [[0.1, 0.6], [0.5, 0.4], [0.8, 0.2], [-0.2, 1.1]]])
    weights = np.array([[0.2, 0.8, 0.6, 0.7], [1, 0, 0.3, 0.2]])
    expected_paths = np.array([_enumerated_expected_hv(p, w, [1, 1]) for p, w in zip(points, weights)])
    actual_paths = retained_hypervolume_paths(points, weights, [1, 1])
    assert actual_paths.shape == (len(points),)
    np.testing.assert_allclose(actual_paths, expected_paths, atol=1e-14)
    assert expected_hypervolume_2d(points, weights, [1, 1]) == pytest.approx(expected_paths.mean(), abs=1e-14)


def test_empty_fixed_set_has_zero_utility_on_every_path_and_under_weighted_average():
    points, retention = np.empty((3, 0, 2)), np.empty((3, 0))
    np.testing.assert_array_equal(retained_hypervolume_paths(points, retention, [1, 1]), np.zeros(3))
    assert expected_hypervolume_2d(points, retention, [1, 1]) == 0.
    assert expected_hypervolume_2d(points, retention, [1, 1], particle_weights=[1., 2., 4.]) == 0.


def test_greedy_gains_match_brute_retention_comparison_at_each_step():
    points = np.array([[[0.2, 0.7], [0.5, 0.3], [0.8, 0.1], [0.1, 0.9]],
                       [[0.1, 0.6], [0.6, 0.4], [0.7, 0.2], [0.05, 0.7]]])
    risks = np.array([[0.03, 0.12, 0.25, 0.1], [0.08, 0.25, 0.03, 0.1]])
    result = greedy_terminal_selection(points, risks, [1, 1], max_selected=3,
                                       n_validation=40, alpha=0.2, delta=0.1)
    weights = (risks <= 0.2) * binom.cdf(result.cutoff, 40, risks)
    selected = []
    assert len(np.unique(result.indices)) == len(result.indices) == 3
    assert np.all(np.diff(result.utility_trajectory) > 0)
    for step, chosen in enumerate(result.indices, start=1):
        utilities = []
        for candidate in range(points.shape[1]):
            if candidate in selected:
                utilities.append(-np.inf)
            else:
                indices = selected + [candidate]
                utilities.append(np.mean([
                    _enumerated_expected_hv(p[indices], w[indices], [1, 1])
                    for p, w in zip(points, weights)
                ]))
        assert chosen == np.argmax(utilities)
        assert result.utility_trajectory[step] == pytest.approx(utilities[chosen], abs=1e-14)
        selected.append(int(chosen))


def test_risk_is_integrated_per_latent_sample_not_at_posterior_mean():
    points = np.zeros((2, 1, 2))
    risks = np.array([[0.001], [0.2]])
    result = greedy_terminal_selection(points, risks, [1, 1])
    np.testing.assert_array_equal(result.indices, [0])
    assert result.utility_trajectory[-1] == pytest.approx(0.5, abs=1e-12)
    assert risks.mean() > 0.05  # Plug-in risk would incorrectly give zero utility.


def test_validation_cutoff_and_no_acceptance_configuration():
    assert validation_cutoff() == 13
    assert binom.cdf(13, 512, 0.05) <= 0.05 / 8 < binom.cdf(14, 512, 0.05)
    assert validation_cutoff(n_validation=1) == -1
    result = greedy_terminal_selection(np.zeros((2, 1, 2)), np.zeros((2, 1)),
                                       [1, 1], n_validation=1)
    assert result.cutoff == -1
    assert result.indices.size == 0
    np.testing.assert_array_equal(result.utility_trajectory, [0])


def test_particle_weights_match_retention_enumeration_without_scaling_point_probabilities():
    points = np.array([[[.2, .7], [.5, .3]], [[.1, .6], [.5, .4]]])
    retention = np.array([[.3, .8], [.7, .4]])
    mass = np.array([1., 3.])
    expected = sum(q*_enumerated_expected_hv(p, w, [1, 1])
                   for q, p, w in zip(mass/mass.sum(), points, retention))
    assert expected_hypervolume_2d(points, retention, [1, 1], particle_weights=mass) == pytest.approx(expected)
    per_path = retained_hypervolume_paths(points, retention, [1, 1])
    assert per_path@(mass/mass.sum()) == pytest.approx(expected)
    wrong = expected_hypervolume_2d(points, retention*(mass/mass.sum())[:, None], [1, 1])
    assert abs(wrong-expected) > .01


def test_particle_weighted_greedy_matches_enumerated_candidate_utilities():
    points = np.array([[[.2, .7], [.5, .3], [.8, .1], [.1, .9]],
                       [[.1, .6], [.6, .4], [.7, .2], [.05, .7]]])
    risks = np.array([[.03, .12, .25, .1], [.08, .25, .03, .1]])
    mass = np.array([.85, .15])
    answer = greedy_terminal_selection(points, risks, [1, 1], max_selected=3,
                                       n_validation=40, alpha=.2, delta=.1, particle_weights=mass)
    retention = (risks <= .2)*binom.cdf(answer.cutoff, 40, risks)
    selected = []
    for step, chosen in enumerate(answer.indices, start=1):
        utilities = []
        for candidate in range(points.shape[1]):
            indices = selected+[candidate]
            utilities.append(-np.inf if candidate in selected else sum(
                q*_enumerated_expected_hv(p[indices], w[indices], [1, 1])
                for q, p, w in zip(mass, points, retention)))
        assert chosen == np.argmax(utilities)
        assert answer.utility_trajectory[step] == pytest.approx(utilities[chosen], abs=1e-14)
        selected.append(int(chosen))
    original = greedy_terminal_selection(points, risks, [1, 1])
    uniform = greedy_terminal_selection(points, risks, [1, 1], particle_weights=np.ones(2))
    np.testing.assert_array_equal(original.indices, uniform.indices)
    np.testing.assert_allclose(original.utility_trajectory, uniform.utility_trajectory, atol=1e-14)


@pytest.mark.parametrize("selector", [greedy_terminal_selection, greedy_terminal_selection_active])
def test_reference_boundaries_and_infeasibility_have_zero_utility(selector):
    points = np.array([[[1., .1], [.1, 1.], [1.2, -.3], [.1, .1]]]*2)
    risks = np.array([[0., 0., 0., .051]]*2)
    answer = selector(points, risks, [1, 1])
    assert answer.cutoff == 13
    assert answer.indices.size == 0
    np.testing.assert_array_equal(answer.utility_trajectory, [0.])


@pytest.mark.parametrize("selector", [greedy_terminal_selection, greedy_terminal_selection_active])
def test_original_indices_ties_and_k_cutoff_are_preserved(selector):
    points = np.array([[[1., .1], [.2, .7], [.1, 1.], [.2, .7], [.5, .3]]]*2)
    answer = selector(points, np.zeros((2, 5)), [1, 1])
    np.testing.assert_array_equal(answer.indices, [4, 1])
    np.testing.assert_allclose(answer.utility_trajectory, [0., .35, .44], atol=1e-14)
    assert answer.cutoff == validation_cutoff(max_selected=8) == 13


@pytest.mark.parametrize("selector", [greedy_terminal_selection, greedy_terminal_selection_active])
def test_zero_mass_paths_contribute_no_utility(selector):
    points = np.array([[[0., 0.], [.2, .2], [.3, .3]],
                       [[1., 0.], [.2, .2], [0., 0.]]])
    risks = np.array([[0., 0., 0.], [0., 0., .1]])
    answer = selector(points, risks, [1, 1], particle_weights=[0., 1.])
    np.testing.assert_array_equal(answer.indices, [1])
    np.testing.assert_allclose(answer.utility_trajectory, [0., .64], atol=1e-14)


@pytest.mark.parametrize("selector", [greedy_terminal_selection, greedy_terminal_selection_active])
def test_dominated_design_can_have_positive_retention_value(selector):
    points = np.array([[[.1, .1], [.2, .2], [1., .1]]])
    risks = np.full((1, 3), .04)
    answer = selector(points, risks, [1, 1])
    retention = binom.cdf(answer.cutoff, 512, .04)
    np.testing.assert_array_equal(answer.indices, [0, 1])
    expected = .81*retention + .64*retention*(1-retention)
    assert answer.utility_trajectory[-1] == pytest.approx(expected, abs=1e-14)
    assert answer.utility_trajectory[-1] > answer.utility_trajectory[1]
