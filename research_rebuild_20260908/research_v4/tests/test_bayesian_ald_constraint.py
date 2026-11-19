"""Mathematical and single-response contracts for the ALD working model."""

import numpy as np
from scipy.integrate import quad

from research_v4.bayesian_ald_constraint import (
    BayesianALDConstraint,
    _scale_features,
    _training_log_likelihood,
    ald_cdf,
    ald_logpdf,
    ald_sample,
    ald_survival,
    fit_bayesian_ald_constraint,
    initial_g_normalization,
)
from research_v4.features import tan_features


def _manual_two_particle_posterior():
    beta = np.zeros((2, 11))
    beta[:, 0] = [-.2, .2]
    beta[:, 1] = [.4, -.4]
    eta = np.zeros((2, 6))
    eta[:, 0] = np.log(.05)
    eta[:, 1] = [.4, -.4]
    return BayesianALDConstraint(beta, eta, np.array([.25, .75]), 0., 1., 128)


def test_ald_has_q95_and_correct_physical_risk_threshold():
    q = np.array([-.2, 0., .2])
    b = np.array([.05, .05, .05])
    np.testing.assert_allclose(ald_cdf(q, q, b), .95)
    event = ald_survival(0., q, b)
    assert event[0] < .05
    assert np.isclose(event[1], .05)
    assert event[2] > .05
    np.testing.assert_array_equal(event <= .05, q <= 0.)


def test_ald_density_integrates_and_sampler_follows_cdf():
    q, b = .3, .08
    mass, error = quad(lambda g: np.exp(ald_logpdf(g, q, b)),
                       -np.inf, np.inf, epsabs=1e-9)
    assert abs(mass - 1.) < 2e-8 + error
    samples = ald_sample(np.random.default_rng(371),
                         np.full(30000, q), np.full(30000, b))
    assert abs(np.mean(samples <= q) - .95) < .005
    for threshold in [-1., 0., .3, .5]:
        assert abs(np.mean(samples <= threshold) - ald_cdf(threshold, q, b)) < .008


def test_same_particle_defines_joint_q_scale_and_risk_across_candidates():
    posterior = _manual_two_particle_posterior()
    x = np.array([[0., 0., 0., 0., 0.], [1., 0., 0., 0., 0.]])
    paths = posterior.joint_paths(x)
    np.testing.assert_allclose(paths["quantile_95"], [[-.2, .2], [.2, -.2]])
    np.testing.assert_allclose(paths["ald_scale"][:, 0],
                               .05 * np.exp([-.4, .4]))
    np.testing.assert_allclose(paths["ald_scale"][:, 1],
                               .05 * np.exp([.4, -.4]))
    np.testing.assert_allclose(paths["event_probability"],
                               ald_survival(0., paths["quantile_95"], paths["ald_scale"]))
    summary = posterior.summarize(x)
    np.testing.assert_allclose(summary["posterior_feasibility_probability"], [.25, .75])


def test_one_raw_g_update_matches_one_likelihood_ratio_and_ess():
    posterior = _manual_two_particle_posterior()
    x = np.array([[0., 0., 0., 0., 0.]])
    g = .15
    paths = posterior.joint_paths(x)
    likelihood = np.exp(ald_logpdf(g, paths["quantile_95"][:, 0],
                                   paths["ald_scale"][:, 0]))
    expected = posterior.weights * likelihood
    expected /= expected.sum()
    updated = posterior.reweight_after_raw_g(x, g)
    np.testing.assert_allclose(updated.weights, expected)
    np.testing.assert_allclose(updated.effective_sample_size, 1. / np.sum(expected ** 2))
    assert updated.data_count == 129
    # B=1{G>0} is deterministic here; multiplying by its Bernoulli likelihood
    # or by the same raw-G density again would produce a different ratio.
    doubled = posterior.weights * likelihood ** 2
    doubled /= doubled.sum()
    assert not np.allclose(updated.weights, doubled)
    with np.testing.assert_raises(ValueError):
        posterior.reweight_after_raw_g(x, np.array([g, g]))


def test_fantasy_uses_physical_g_and_unchanged_normalization():
    posterior = _manual_two_particle_posterior()
    posterior = BayesianALDConstraint(posterior.beta_particles,
                                      posterior.eta_particles,
                                      posterior.weights, 3., 2., 128)
    x = np.array([[.5, 0., 0., 0., 0.]])
    raw_g, particle = posterior.sample_next_raw_g(x, np.random.default_rng(72))
    assert np.isfinite(raw_g) and particle in (0, 1)
    updated = posterior.reweight_after_raw_g(x, raw_g)
    assert updated.response_center == 3.
    assert updated.response_scale == 2.
    assert updated.data_count == 129


def test_initial_normalization_and_raw_replicate_likelihood_once():
    initial = np.linspace(-.3, .4, 128)
    center, scale = initial_g_normalization(initial)
    assert center == np.mean(initial)
    assert scale == np.std(initial, ddof=1)
    x = np.zeros((3, 5))
    g = np.array([-.1, .2, .2])
    beta = np.zeros(11)
    eta = np.r_[np.log(.05), np.zeros(5)]
    actual = _training_log_likelihood(tan_features(x), _scale_features(x),
                                      g, 0., 1., beta, eta)
    expected = np.sum(ald_logpdf(g, 0., .05))
    np.testing.assert_allclose(actual, expected)


def test_two_block_sampler_returns_finite_joint_particles():
    x = np.array([[0., 0., 0., 0., 0.], [.5, 0., 0., 0., 0.],
                  [1., 0., 0., 0., 0.], [.5, 0., 0., 0., 0.]])
    g = np.array([-.3, -.1, .2, -.05])
    posterior = fit_bayesian_ald_constraint(
        x, g, response_center=0., response_scale=1.,
        rng=np.random.default_rng(8), n_particles=8, burn=8, thin=1)
    assert posterior.beta_particles.shape == (8, 11)
    assert posterior.eta_particles.shape == (8, 6)
    assert posterior.data_count == 4
    assert posterior.effective_sample_size == 8.
    paths = posterior.joint_paths(x)
    assert all(np.isfinite(value).all() for value in paths.values())
    assert np.all((paths["event_probability"] >= 0.)
                  & (paths["event_probability"] <= 1.))
