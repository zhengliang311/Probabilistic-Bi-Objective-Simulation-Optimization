import numpy as np
import pytest
from scipy.integrate import quad
from scipy.special import ndtr
from scipy.stats import norm, truncnorm

from research_v4.conditional_paths import gaussian_condition_paths, probit_condition_paths


def test_gaussian_conditional_paths_match_correlated_analytic_mean_and_covariance():
    mean = np.array([.2, -.3, .7])
    covariance = np.array([[1., .6, .2], [.6, 1.5, -.1], [.2, -.1, .8]])
    base = np.random.default_rng(193).multivariate_normal(mean, covariance, size=150000)
    original = base.copy()
    q, y, noise = 1, .4, .3
    updated = gaussian_condition_paths(base, covariance, q, y, noise, np.random.default_rng(194))
    column = covariance[:, q]
    expected_mean = mean+column/(covariance[q, q]+noise)*(y-mean[q])
    expected_covariance = covariance-np.outer(column, column)/(covariance[q, q]+noise)
    np.testing.assert_allclose(updated.mean(axis=0), expected_mean, atol=.008)
    np.testing.assert_allclose(np.cov(updated.T), expected_covariance, atol=.013)
    np.testing.assert_array_equal(base, original)


def test_probit_branch_moments_match_numerical_integration_and_mix_back_to_prior():
    mean, variance = .4, 1.3
    n = 180000
    base = np.random.default_rng(301).normal(mean, np.sqrt(variance), size=(n, 1))
    branch_moments, branch_probabilities = [], []
    for branch in (0, 1):
        def density(h):
            return norm.pdf(h, mean, np.sqrt(variance))*ndtr(h if branch else -h)
        probability = quad(density, -np.inf, np.inf, epsabs=1e-11)[0]
        expected_mean = quad(lambda h: h*density(h), -np.inf, np.inf, epsabs=1e-11)[0]/probability
        expected_second = quad(lambda h: h*h*density(h), -np.inf, np.inf, epsabs=1e-11)[0]/probability
        paths = probit_condition_paths(base, [mean], [[variance]], 0, branch,
                                        np.random.default_rng(302+branch))[:, 0]
        np.testing.assert_allclose(paths.mean(), expected_mean, atol=.01)
        np.testing.assert_allclose(paths.var(), expected_second-expected_mean**2, atol=.018)
        branch_probabilities.append(probability)
        branch_moments.append([paths.mean(), np.mean(paths**2)])
    mixed = np.asarray(branch_probabilities)@np.asarray(branch_moments)
    assert mixed[0] == pytest.approx(mean, abs=.012)
    assert mixed[1]-mixed[0]**2 == pytest.approx(variance, abs=.02)
    assert branch_probabilities[1] == pytest.approx(ndtr(mean/np.sqrt(variance+1)), abs=1e-11)


@pytest.mark.parametrize("mean", [-12., 12.])
@pytest.mark.parametrize("branch", [0, 1])
def test_probit_extreme_predictive_probabilities_have_finite_correct_branch_moments(mean, branch):
    variance = .2
    base = np.random.default_rng(411).normal(mean, np.sqrt(variance), size=(60000, 1))
    paths = probit_condition_paths(base, [mean], [[variance]], 0, branch,
                                    np.random.default_rng(412))[:, 0]
    scale_t = np.sqrt(1+variance)
    cutoff = -mean/scale_t
    lower, upper = (-np.inf, cutoff) if branch == 0 else (cutoff, np.inf)
    truncated_mean, truncated_variance = truncnorm.stats(lower, upper, moments="mv")
    gain = variance/(1+variance)
    expected_mean = mean+gain*scale_t*truncated_mean
    expected_variance = variance-variance**2/(1+variance)+gain**2*(1+variance)*truncated_variance
    assert np.isfinite(paths).all()
    assert paths.mean() == pytest.approx(expected_mean, abs=.008)
    assert paths.var() == pytest.approx(expected_variance, abs=.007)


def test_supplied_integration_draws_reproduce_updates_without_consuming_rng_or_changing_inputs():
    base = np.array([[.2, -.1], [.4, .8], [-.5, .2]])
    mean = np.array([.1, -.2])
    covariance = np.array([[1., .3], [.3, .8]])
    eta, uniforms = np.array([.3, -.6, .1]), np.array([.2, .7, .4])
    rng = np.random.default_rng(513)
    state, original = rng.bit_generator.state, base.copy()
    gaussian = gaussian_condition_paths(base, covariance, 0, .5, .2, rng, standard_normals=eta)
    expected_gaussian = base+((.5-base[:, 0]-np.sqrt(.2)*eta)/1.2)[:, None]*covariance[:, 0]
    np.testing.assert_allclose(gaussian, expected_gaussian, rtol=1e-14, atol=1e-14)
    probit = probit_condition_paths(base, mean, covariance, 0, 1, rng,
                                    auxiliary_normals=eta, truncation_uniforms=uniforms)
    t = mean[0]+np.sqrt(2)*truncnorm.ppf(uniforms, -mean[0]/np.sqrt(2), np.inf)
    expected_probit = base+((t-base[:, 0]-eta)/2)[:, None]*covariance[:, 0]
    np.testing.assert_allclose(probit, expected_probit, rtol=1e-14, atol=1e-14)
    assert rng.bit_generator.state == state
    np.testing.assert_array_equal(base, original)


def test_correlated_probit_branch_updates_other_designs_and_cross_design_covariance():
    mean = np.array([.3, -.4, .8])
    covariance = np.array([[1., -.5, .2], [-.5, 1.4, .6], [.2, .6, 1.1]])
    action = 1
    base = np.random.default_rng(617).multivariate_normal(mean, covariance, size=180000)
    column = covariance[:, action]
    variance_t = covariance[action, action]+1.
    gain = column/variance_t
    residual_covariance = covariance-np.outer(column, column)/variance_t
    cutoff = -mean[action]/np.sqrt(variance_t)
    for branch in (0, 1):
        lower, upper = (-np.inf, cutoff) if branch == 0 else (cutoff, np.inf)
        truncated_mean, truncated_variance = truncnorm.stats(lower, upper, moments="mv")
        expected_mean = mean+gain*np.sqrt(variance_t)*truncated_mean
        expected_covariance = residual_covariance+np.outer(gain, gain)*variance_t*truncated_variance
        updated = probit_condition_paths(base, mean, covariance, action, branch,
                                         np.random.default_rng(618+branch))
        np.testing.assert_allclose(updated.mean(axis=0), expected_mean, atol=.012)
        np.testing.assert_allclose(np.cov(updated.T), expected_covariance, atol=.016)
        # Both unobserved designs change, with opposite mean shifts because
        # their covariances with the observed design have opposite signs.
        assert np.all(np.abs(expected_mean[[0, 2]]-mean[[0, 2]]) > .15)
        assert abs(expected_covariance[0, 2]-covariance[0, 2]) > .06
