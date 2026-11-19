from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.special import logsumexp
from scipy.stats import multivariate_normal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from finite_reference import (FiniteReferenceLearner, GaussianEnvironment, best_portfolio,
                              hypervolume, make_reference_family)


def test_joint_predictive_density_and_pre_response_update():
    family = make_reference_family()
    learner = FiniteReferenceLearner(family)
    environment = GaussianEnvironment(family, truth_index=5, seed=700)
    y = environment.observe(2)
    log_f = np.array([multivariate_normal.logpdf(y, mean=family.means[h, 2], cov=family.covariances[h, 2])
                      for h in range(family.hypothesis_count)])
    expected_q = logsumexp(log_f) - np.log(family.hypothesis_count)
    record = learner.observe(2, y)
    assert record["pre_response_log_q"] == pytest.approx(expected_q)
    np.testing.assert_allclose(learner.log_e, expected_q - log_f, atol=1e-12)
    np.testing.assert_allclose(np.exp(learner.log_weights).sum(), 1.)
    # Updating the prediction with the same response changes q and is forbidden.
    assert abs(learner.predictive_log_density(2, y) - expected_q) > 1e-5


def test_prequential_product_telescopes_to_prior_mixture_likelihood():
    family = make_reference_family()
    learner = FiniteReferenceLearner(family)
    environment = GaussianEnvironment(family, truth_index=11, seed=70)
    previous_maximum = learner.max_log_e.copy()
    for key in (0, 7, 12, 5, 9):
        learner.observe(key, environment.observe(key))
        expected = logsumexp(learner.log_prior + learner.log_likelihood)
        assert learner.cumulative_log_q == pytest.approx(expected, abs=1e-10)
        assert np.all(learner.max_log_e >= previous_maximum)
        previous_maximum = learner.max_log_e.copy()


def test_unique_exact_keys_and_environment_evaluation_independence():
    family = make_reference_family()
    learner = FiniteReferenceLearner(family)
    environment = GaussianEnvironment(family, truth_index=0, seed=123)
    learner.observe(1, environment.observe(1))
    with pytest.raises(ValueError, match="only once"):
        learner.observe(1, np.zeros(3))
    with pytest.raises(ValueError, match="one simulation"):
        environment.observe(1)
    before = learner.log_e.copy()
    recommendation = learner.recommend()
    environment.evaluate(recommendation, q=3, alpha=.05, independent_draws=20)
    np.testing.assert_array_equal(learner.log_e, before)
    assert isinstance(recommendation.keys, tuple)


def test_bounds_project_full_remaining_family_and_empty_set_abstains():
    family = make_reference_family()
    learner = FiniteReferenceLearner(family)
    lower, upper = learner.probability_bounds()
    np.testing.assert_allclose(lower, family.probabilities().min(axis=0))
    np.testing.assert_allclose(upper, family.probabilities().max(axis=0))
    learner.max_log_e[:] = np.log(1 / learner.delta) + 1
    recommendation = learner.recommend()
    assert recommendation.keys == ()
    assert recommendation.status == "abstain_empty_confidence_set"
    lower, upper = learner.probability_bounds()
    assert np.all(lower == 0) and np.all(upper == 1)


def test_portfolio_optimum_and_capacity():
    points = np.array([[.1, .8], [.3, .4], [.6, .2]])
    assert hypervolume(points) == pytest.approx(.54)
    selection, value = best_portfolio(points, (0, 1, 2), 2)
    assert selection == (1, 2)
    assert value == pytest.approx(.5)
    with pytest.raises(ValueError):
        best_portfolio(points, (0, 1, 2), 4)


def test_information_uses_joint_law_and_never_selects_used_design():
    family = make_reference_family()
    kl = family.pairwise_kl()
    np.testing.assert_allclose(kl[np.arange(family.hypothesis_count), np.arange(family.hypothesis_count)], 0, atol=1e-12)
    assert np.all(kl >= 0)
    learner = FiniteReferenceLearner(family)
    environment = GaussianEnvironment(family, truth_index=8, seed=44)
    rng = np.random.default_rng(10)
    for _ in family.keys:
        key = learner.select("decision_information", rng)
        assert key not in learner.observed_keys
        learner.observe(key, environment.observe(key))
    with pytest.raises(ValueError, match="No unused"):
        learner.select("uniform", rng)


def test_tail_mixture_changes_event_probability_without_changing_means_covariances():
    family = make_reference_family()
    learner = FiniteReferenceLearner(family)
    recommendation = learner.recommend()
    gaussian = GaussianEnvironment(family, truth_index=13, seed=3).evaluate(recommendation, q=3, alpha=.05, independent_draws=10)
    mixture = GaussianEnvironment(family, truth_index=13, seed=3, regime="same_moments_tail_mixture").evaluate(recommendation, q=3, alpha=.05, independent_draws=10)
    assert .5 * .2 + .5 * 1.8 == pytest.approx(1.)
    assert not np.allclose(gaussian["true_probabilities"], mixture["true_probabilities"])
    assert gaussian["coverage_claim_applies"] is True
    assert mixture["coverage_claim_applies"] is False


def test_computable_finite_family_regret_envelope_contains_each_remaining_world():
    family = make_reference_family()
    learner = FiniteReferenceLearner(family)
    recommendation = learner.recommend()
    upper = learner.regret_upper_bound(recommendation)
    for truth_index in np.flatnonzero(learner.active):
        evaluation = GaussianEnvironment(family, truth_index=int(truth_index), seed=80).evaluate(
            recommendation, q=3, alpha=.05, independent_draws=5)
        assert evaluation["feasible_hypervolume_regret"] <= upper + 1e-12
    learner.max_log_e[:] = 1000
    assert learner.regret_upper_bound(learner.recommend()) is None


def test_information_near_ties_choose_smallest_unused_exact_key():
    family = make_reference_family()
    learner = FiniteReferenceLearner(family)
    learner._kl = np.ones((family.hypothesis_count, family.hypothesis_count, len(family.keys)))
    learner._kl[:, :, 12] += 1e-13
    assert learner.select("decision_information", np.random.default_rng(2)) == 0
    learner.observed_keys.append(0)
    assert learner.select("decision_information", np.random.default_rng(2)) == 1


def test_relevant_pairs_include_full_portfolio_disagreements():
    family = make_reference_family()
    learner = FiniteReferenceLearner(family, portfolio_capacity=3)
    relevance = learner.decision_relevance()
    portfolios = family.model_optimal_portfolios(alpha=.05, q=3)
    for left, right in ((20, 21), (22, 23)):
        assert portfolios[left] != portfolios[right]
        assert relevance[left, right] and relevance[right, left]
    assert not np.any(np.diag(relevance))
    with pytest.raises(ValueError, match="capacity must match"):
        learner.recommend(2)
