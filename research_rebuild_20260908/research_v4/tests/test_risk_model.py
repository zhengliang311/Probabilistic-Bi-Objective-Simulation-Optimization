"""Tests of count likelihood, correlated latent posterior, and probit integration."""

import numpy as np
import pytest
from numpy.polynomial.hermite import hermgauss
from scipy.linalg import cho_solve
from scipy.special import gammaln
from scipy.special import ndtr

from research_v4.features import matern52, tan_features
from research_v4.risk_model import _binomial_probit_terms, _laplace, _laplace_root, fit_risk


def test_likelihood_gradient_and_curvature():
    f = np.array([-7., -1.2, .2, 1.5, 6.])
    n = np.array([8, 20, 16, 9, 8])
    s = np.array([0, 3, 10, 8, 8])
    _, gradient, curvature = _binomial_probit_terms(f, n, s)
    h = 1e-5
    for i in range(len(f)):
        step = np.zeros(len(f))
        step[i] = h
        plus, grad_plus, _ = _binomial_probit_terms(f+step, n, s)
        minus, grad_minus, _ = _binomial_probit_terms(f-step, n, s)
        np.testing.assert_allclose((plus-minus)/(2*h), gradient[i], rtol=2e-6, atol=1e-7)
        np.testing.assert_allclose(-(grad_plus[i]-grad_minus[i])/(2*h), curvature[i], rtol=2e-6, atol=1e-7)


def test_aggregated_binomial_matches_individual_bernoulli_and_fit():
    x = np.array([[.1, .2], [.5, .4], [.9, .6]])
    n, s = np.array([5, 6, 7]), np.array([0, 2, 5])
    f = np.array([-1.1, -.4, .8])
    expanded_x = np.repeat(x, n, axis=0)
    expanded_s = np.concatenate([np.r_[np.ones(a), np.zeros(b-a)] for a, b in zip(s, n)])
    original = _binomial_probit_terms(f, n, s)
    expanded = _binomial_probit_terms(np.repeat(f, n), np.ones(n.sum()), expanded_s)
    np.testing.assert_allclose(original[0], expanded[0], atol=1e-13)
    starts = np.r_[0, np.cumsum(n)[:-1]]
    for i in (1, 2):
        np.testing.assert_allclose(original[i], np.add.reduceat(expanded[i], starts), atol=1e-13)
    for residual in (False, True):
        model = fit_risk(x, n, s, residual)
        expanded_model = fit_risk(expanded_x, np.ones(n.sum()), expanded_s, residual)
        query = np.array([[.2, .7], [.8, .2]])
        np.testing.assert_allclose(model.predict(query)["probability"], expanded_model.predict(query)["probability"], atol=2e-8)
        assert model.diagnostics["selected_lengthscale"] == expanded_model.diagnostics["selected_lengthscale"]
        assert model.diagnostics["selected_feature_amplitude"] == expanded_model.diagnostics["selected_feature_amplitude"]
        candidates = model.diagnostics["candidates"]
        assert len(candidates) == (18 if residual else 6)
        best = max(candidates, key=lambda candidate: candidate["log_laplace_evidence"])
        assert best["feature_amplitude"] == model.diagnostics["selected_feature_amplitude"]
        assert best["lengthscale"] == model.diagnostics["selected_lengthscale"]
        assert model.diagnostics["feature_amplitude_at_upper_boundary"] == (best["feature_amplitude"] == 100000.)
        assert model.diagnostics["feature_amplitude_at_lower_boundary"] == (best["feature_amplitude"] == 1.)


def test_predictive_probit_integrates_latent_variance():
    x = np.array([[.1, .1], [.3, .4], [.6, .8], [.8, .2]])
    model = fit_risk(x, [16]*4, [0, 0, 2, 5], residual=True)
    prediction = model.predict(np.array([[.2, .2], [.9, .9]]), covariance=True)
    mean, variance = prediction["latent_mean"], prediction["latent_variance"]
    nodes, weights = hermgauss(60)
    quadrature = np.array([np.dot(weights, ndtr(m+np.sqrt(2*v)*nodes))/np.sqrt(np.pi)
                           for m, v in zip(mean, variance)])
    np.testing.assert_allclose(prediction["probability"], quadrature, atol=1e-11)
    assert np.max(np.abs(prediction["probability"]-ndtr(mean))) > 1e-3
    assert np.all((prediction["probability"] > 0) & (prediction["probability"] < 1))
    np.testing.assert_allclose(np.diag(prediction["covariance"]), variance)
    assert np.linalg.eigvalsh(prediction["covariance"]).min() > -1e-10


def test_separation_and_zero_counts_keep_proper_prior_uncertainty():
    x = np.linspace(0, 1, 8)[:, None]
    for residual in (False, True):
        low_model = fit_risk(x, [16]*8, [0]*8, residual)
        high_model = fit_risk(x, [16]*8, [16]*8, residual)
        low, high = low_model.predict(x), high_model.predict(x)
        assert low_model.diagnostics["maximum_mode_equation_error"] < 1e-7
        assert high_model.diagnostics["maximum_mode_equation_error"] < 1e-7
        np.testing.assert_allclose(low_model.diagnostics["maximum_training_latent_variance"],
                                   np.max(low["latent_variance"]), atol=1e-11)
        assert np.all(np.isfinite(low["latent_mean"]))
        assert np.all(low["latent_variance"] > 0)
        # Zero observed violations move risk below its symmetric prior mean;
        # they do not establish a fixed feasibility threshold under Laplace.
        assert np.all((low["probability"] > 0) & (low["probability"] < .5))
        np.testing.assert_allclose(low["probability"]+high["probability"], 1, atol=1e-10)
        prior = fit_risk(x, [0]*8, [0]*8, residual).predict(x)
        np.testing.assert_allclose(prior["probability"], .5)
        assert np.all(prior["latent_variance"] > 0)


def test_largest_feature_amplitude_satisfies_mode_equation():
    x = np.column_stack((np.linspace(0, 1, 8), np.linspace(1, 0, 8)**2))
    features = tan_features(x)
    base = (100000./features.shape[1])*(features @ features.T)
    counts, violations = np.full(8, 16.), np.array([0, 0, 1, 2, 8, 13, 16, 16.])
    for kernel in (base, base+matern52(x, x, .2)):
        a, mode, _, _, evidence, _ = _laplace(kernel, counts, violations)
        gradient = _binomial_probit_terms(mode, counts, violations)[1]
        np.testing.assert_allclose(mode, kernel @ a, atol=1e-8)
        np.testing.assert_allclose(mode, kernel @ gradient, atol=2e-5, rtol=0)
        assert np.isfinite(evidence)


@pytest.mark.parametrize("amplitude", [1., 1000., 100000.])
def test_coefficient_laplace_matches_dense_probability_covariance_and_evidence(amplitude):
    x = np.column_stack((np.linspace(0, 1, 9), np.linspace(1, 0, 9)**2))
    query = np.array([[.2, .8], [.6, .3], [.9, .9]])
    features, query_features = tan_features(x), tan_features(query)
    scale = amplitude/features.shape[1]
    counts, violations = np.full(9, 16.), np.array([0, 0, 1, 2, 5, 8, 13, 16, 16.])
    root, query_root = np.sqrt(scale)*features, np.sqrt(scale)*query_features
    weights, mode, _, coefficient_factor, evidence, _ = _laplace_root(root, counts, violations)
    kernel = root @ root.T
    a, dense_mode, sqrt_w, dense_factor, _, _ = _laplace(kernel, counts, violations)
    cross = scale*(query_features @ features.T)
    weighted = cross*sqrt_w[None, :]
    dense_covariance = scale*(query_features @ query_features.T) - weighted @ cho_solve(dense_factor, weighted.T)
    coefficient_covariance = query_root @ cho_solve(coefficient_factor, query_root.T)
    mean, dense_mean = query_root @ weights, cross @ a
    np.testing.assert_allclose(mode, dense_mode, atol=2e-8)
    np.testing.assert_allclose(mean, dense_mean, atol=1e-7)
    np.testing.assert_allclose(coefficient_covariance, dense_covariance, atol=2e-7, rtol=1e-8)
    np.testing.assert_allclose(ndtr(mean/np.sqrt(1+np.diag(coefficient_covariance))),
                               ndtr(dense_mean/np.sqrt(1+np.diag(dense_covariance))), atol=1e-8)
    # Reference evidence retains the original observation-space determinant.
    constant = np.sum(gammaln(counts+1)-gammaln(violations+1)-gammaln(counts-violations+1))
    dense_evidence = (_binomial_probit_terms(dense_mode, counts, violations)[0] + constant
                      - .5*np.dot(dense_mode, a) - np.log(np.diag(dense_factor[0])).sum())
    assert evidence == pytest.approx(dense_evidence, abs=2e-8)


def test_feature_fit_prediction_uses_coefficient_covariance_for_many_designs():
    rng = np.random.default_rng(192)
    x = rng.uniform(size=(80, 5))
    counts = np.full(len(x), 16)
    violations = rng.binomial(counts, ndtr(2*x[:, 0]-2))
    model = fit_risk(x, counts, violations, residual=False)
    assert model.factor[0].shape == (11, 11)
    query = rng.uniform(size=(20, 5))
    result = model.predict(query, covariance=True)
    root = np.sqrt(model.feature_scale)*tan_features(query)
    expected = root @ cho_solve(model.factor, root.T)
    np.testing.assert_allclose(result["covariance"], expected, atol=1e-12)
    assert np.linalg.eigvalsh(result["covariance"]).min() > -1e-10


def test_fixed_feature_amplitude_reproduces_selected_posterior_and_default_grid():
    x = np.array([[.1, .2], [.4, .7], [.6, .1], [.9, .8]])
    counts, violations = [8, 8, 8, 8], [0, 1, 2, 5]
    default = fit_risk(x, counts, violations, residual=False)
    explicit = fit_risk(x, counts, violations, residual=False, fixed_feature_amplitude=None)
    amplitude = default.diagnostics["selected_feature_amplitude"]
    fixed = fit_risk(x, counts, violations, residual=False, fixed_feature_amplitude=amplitude)
    query = np.array([[.2, .3], [.8, .5]])
    expected = default.predict(query, covariance=True)
    for result in (explicit.predict(query, covariance=True), fixed.predict(query, covariance=True)):
        for key in ("latent_mean", "latent_variance", "covariance", "probability"):
            np.testing.assert_array_equal(result[key], expected[key])
    assert default.diagnostics == explicit.diagnostics
    assert default.diagnostics["feature_amplitude_grid"] == [1., 10., 100., 1000., 10000., 100000.]
    assert len(default.diagnostics["candidates"]) == 6
    assert len(fixed.diagnostics["candidates"]) == 1
    assert fixed.diagnostics["feature_amplitude_fixed"]
    assert fixed.diagnostics["selected_feature_amplitude"] == amplitude
    assert not fixed.diagnostics["feature_amplitude_at_lower_boundary"]
    assert not fixed.diagnostics["feature_amplitude_at_upper_boundary"]


def test_fixed_amplitude_updates_all_counts_for_single_new_and_repeat_observations():
    x = np.array([[.1, .2], [.4, .7], [.6, .1], [.9, .8]])
    counts, violations = np.full(4, 8), np.array([0, 1, 2, 5])
    previous = fit_risk(x, counts, violations, residual=False)
    amplitude = previous.diagnostics["selected_feature_amplitude"]
    next_x = np.vstack((x, [[.7, .9]]))
    next_counts, next_violations = np.r_[counts, 1], np.r_[violations, 1]
    next_counts[0] += 1
    next_violations[0] += 1
    updated = fit_risk(next_x, next_counts, next_violations, residual=False,
                       fixed_feature_amplitude=amplitude)
    expanded_x = np.repeat(next_x, next_counts, axis=0)
    expanded_violations = np.concatenate([
        np.r_[np.ones(s), np.zeros(n-s)] for n, s in zip(next_counts, next_violations)])
    expanded = fit_risk(expanded_x, np.ones(next_counts.sum()), expanded_violations,
                        residual=False, fixed_feature_amplitude=amplitude)
    assert updated.diagnostics["training_observations"] == 34
    assert updated.diagnostics["training_observations"] == previous.diagnostics["training_observations"]+2
    assert updated.diagnostics["training_unique_designs"] == 5
    assert updated.diagnostics["training_violations"] == int(violations.sum())+2
    assert updated.diagnostics["selected_feature_amplitude"] == amplitude
    query = np.array([[.1, .2], [.7, .9]])
    result = updated.predict(query, covariance=True)
    reference = expanded.predict(query, covariance=True)
    for key in ("latent_mean", "latent_variance", "covariance", "probability"):
        np.testing.assert_allclose(result[key], reference[key], rtol=1e-10, atol=1e-10)
    assert not np.allclose(result["probability"], previous.predict(query)["probability"])
