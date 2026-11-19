"""Raw-G conjugacy, physical risk, and cross-design path tests for R*."""

import numpy as np
import pytest
from scipy.special import ndtr, ndtri
from scipy.stats import multivariate_normal

from research_v4.features import tan_features
from research_v4.shrunk_hetero_constraint import (
    ShrunkHeteroConstraint, _conditional, _scale_features,
    fit_shrunk_hetero_constraint,
)


def _posterior(gamma, beta_mean=None, beta_covariance=None, weights=None,
               center=0., scale=1.):
    gamma = np.atleast_2d(np.asarray(gamma, dtype=float))
    n = len(gamma)
    means = np.zeros((n, 11)) if beta_mean is None else np.asarray(beta_mean, dtype=float)
    covariances = (np.repeat((np.eye(11) * .04)[None], n, axis=0)
                   if beta_covariance is None else np.asarray(beta_covariance, dtype=float))
    weights = np.full(n, 1. / n) if weights is None else np.asarray(weights, dtype=float)
    return ShrunkHeteroConstraint(gamma, weights, means, covariances,
                                  center, scale, 4, {})


def test_constant_scale_physical_event_quantile_and_posterior_safety():
    gamma = np.zeros((1, 6))
    gamma[0, 0] = np.log(.2)
    mean = np.zeros((1, 11))
    mean[0, 0] = -.3
    covariance = np.repeat((np.eye(11) * 1e-6)[None], 1, axis=0)
    covariance[0, 0, 0] = .04
    model = _posterior(gamma, mean, covariance, center=.1, scale=2.)
    x = np.array([[0., 0., 0., 0., 0.], [1., 1., 1., 1., 1.]])
    summary = model.summarize(x)
    h = tan_features(x)
    latent = np.einsum("ij,jk,ik->i", h, covariance[0], h)
    sigma = .2
    expected_event = ndtr((.1 / 2. + h @ mean[0]) / np.sqrt(sigma ** 2 + latent))
    expected_safety = ndtr((ndtri(.05) * sigma - .1 / 2. - h @ mean[0])
                           / np.sqrt(latent))
    np.testing.assert_allclose(summary["posterior_mean_event_probability"], expected_event)
    np.testing.assert_allclose(summary["posterior_feasibility_probability"], expected_safety)
    np.testing.assert_allclose(summary["posterior_mean_quantile_95"],
                               .1 + 2. * (h @ mean[0] + ndtri(.95) * sigma))
    paths = model.joint_paths(x, np.random.default_rng(45), n_paths=250)
    np.testing.assert_allclose(paths["event_probability"],
                               ndtr(paths["mean"] / paths["noise_sd"]))
    np.testing.assert_array_equal(paths["event_probability"] <= .05,
                                  paths["quantile_95"] <= 0.)
    np.testing.assert_allclose(paths["noise_sd"], .4)


def test_one_beta_draw_is_shared_across_designs_in_each_path():
    gamma = np.zeros((1, 6))
    covariance = np.repeat((np.eye(11) * 1e-8)[None], 1, axis=0)
    covariance[0, 0, 0] = .08
    covariance[0, 1, 1] = .04
    model = _posterior(gamma, beta_covariance=covariance)
    x = np.array([[0., 0., 0., 0., 0.], [1., 0., 0., 0., 0.]])
    paths = model.joint_paths(x, np.random.default_rng(86), n_paths=30000)
    expected_covariance = tan_features(x)[0] @ covariance[0] @ tan_features(x)[1]
    actual_covariance = np.cov(paths["mean"], rowvar=False, ddof=0)[0, 1]
    assert abs(actual_covariance - expected_covariance) < .003
    assert paths["mean"].shape == (30000, 2)


def test_collapsed_gamma_density_includes_full_gaussian_marginal():
    x = np.array([[0., 0., 0., 0., 0.], [.3, .2, .1, .4, .5],
                  [.7, .4, .2, .1, .5], [1., 0., 0., 0., 0.]])
    phi, psi = tan_features(x), _scale_features(x)
    y = np.array([-.4, -.2, .3, .5])
    gamma = np.array([-.6, .1, -.2, .2, 0., .15])
    beta_mean, beta_sd = np.r_[.1, np.zeros(10)], np.r_[1.5, np.full(10, .7)]
    actual = _conditional(phi, psi, y, gamma, beta_mean, beta_sd)
    covariance = (np.diag(np.exp(2. * psi @ gamma))
                  + (phi * beta_sd ** 2) @ phi.T)
    expected = multivariate_normal.logpdf(y, mean=phi @ beta_mean,
                                          cov=covariance)
    assert actual[2] == pytest.approx(expected, abs=1e-11)
    for j in range(6):
        direction = np.eye(6)[j] * 1e-5
        plus = _conditional(phi, psi, y, gamma + direction,
                            beta_mean, beta_sd)[2]
        minus = _conditional(phi, psi, y, gamma - direction,
                             beta_mean, beta_sd)[2]
        assert actual[3][j] == pytest.approx((plus - minus) / 2e-5, abs=1e-7)


@pytest.mark.parametrize("action", [[0., 0., 0., 0., 0.], [.7, .4, .2, .1, .9]])
def test_one_raw_g_update_matches_fixed_gamma_batch_posterior(action):
    x = np.array([[0., 0., 0., 0., 0.], [.3, .4, .5, .6, .7],
                  [0., 0., 0., 0., 0.], [1., 0., .3, .4, .5]])
    y = np.array([-.2, .6, -.1, .4])
    gammas = np.array([[np.log(.2), .1, -.2, 0., 0., 0.],
                       [np.log(.7), -.3, .2, 0., 0., 0.]])
    prior_mean, prior_sd = np.zeros(11), np.r_[1.5, np.full(10, .75)]
    phi, psi = tan_features(x), _scale_features(x)
    fitted = [_conditional(phi, psi, y, gamma, prior_mean, prior_sd)
              for gamma in gammas]
    model = _posterior(gammas, np.stack([item[0] for item in fitted]),
                       np.stack([item[1] for item in fitted]),
                       weights=[.3, .7], center=.12, scale=1.7)
    raw_g = .34
    updated = model.update_with_raw_g([action], raw_g)
    new_y = (raw_g - model.response_center) / model.response_scale
    x_full, y_full = np.vstack((x, action)), np.r_[y, new_y]
    exact = [_conditional(tan_features(x_full), _scale_features(x_full), y_full,
                          gamma, prior_mean, prior_sd) for gamma in gammas]
    np.testing.assert_allclose(updated.beta_means, [item[0] for item in exact], atol=1e-12)
    np.testing.assert_allclose(updated.beta_covariances,
                               [item[1] for item in exact], atol=1e-12)
    log_ratio = np.array([exact[k][2] - fitted[k][2] for k in range(2)])
    expected = model.weights * np.exp(log_ratio - np.max(log_ratio))
    expected /= expected.sum()
    np.testing.assert_allclose(updated.weights, expected, atol=1e-12)
    assert updated.data_count == model.data_count + 1
    assert updated.diagnostics["importance_ess"] == pytest.approx(updated.effective_sample_size)


def test_equal_sign_different_magnitudes_are_different_observations():
    gammas = np.array([[np.log(.1), 0., 0., 0., 0., 0.],
                       [np.log(.8), 0., 0., 0., 0., 0.]])
    model = _posterior(gammas, weights=[.5, .5])
    x = [[.4, .3, .2, .1, .5]]
    small = model.update_with_raw_g(x, .1)
    large = model.update_with_raw_g(x, .9)
    assert .1 > 0. and .9 > 0.
    assert not np.allclose(small.weights, large.weights)
    assert not np.allclose(small.summarize(x)["posterior_mean_event_probability"],
                           large.summarize(x)["posterior_mean_event_probability"])


def test_fit_uses_only_initial_replicates_to_fix_normalization():
    rng = np.random.default_rng(83)
    designs = np.repeat(np.array([[0., 0., 0., 0., 0.],
                                  [1., 0., 0., 0., 0.]]), 4, axis=0)
    raw = np.array([-.4, -.2, -.3, -.35, .15, .25, .2, .3])
    x = np.vstack((designs, [0., 1., 0., 0., 0.]))
    g = np.r_[raw, .8]
    model = fit_shrunk_hetero_constraint(x, g, rng=rng,
                                         initial_count=8, n_particles=64)
    assert model.response_center == pytest.approx(np.mean(raw))
    assert model.response_scale == pytest.approx(np.std(raw, ddof=1))
    assert model.data_count == 9
    assert 0. < model.effective_sample_size <= 64.
    assert np.isfinite(model.summarize([[.5, 0., 0., 0., 0.]])
                       ["posterior_mean_quantile_95"]).all()
