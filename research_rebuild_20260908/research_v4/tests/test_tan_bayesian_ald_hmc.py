"""Gradient and Metropolis contracts for the fixed ALD numerical diagnostic."""

import warnings

import numpy as np

from research_v4.bayesian_ald_constraint import (
    _BETA_MEAN, _BETA_SD, _ETA_MEAN, _ETA_SD,
    _scale_features, _training_log_likelihood)
from research_v4.diagnose_tan_bayesian_ald_hmc import (
    hmc_transition, leapfrog, logposterior_and_gradient)
from research_v4.features import tan_features


def _toy_target(z):
    return -.5 * float(z @ z), -z


def test_whitened_gradient_matches_finite_difference_and_fixed_prior():
    x = np.array([[0., .2, .4, .6, .8], [.8, .6, .4, .2, 0.],
                  [.3, .7, .1, .9, .5], [.7, .1, .9, .3, .5]])
    phi, psi = tan_features(x), _scale_features(x)
    g = np.array([-.3, .1, .5, -.4])
    z = np.linspace(-.2, .2, 17)
    value, gradient = logposterior_and_gradient(z, phi, psi, g, .2, 1.3)
    beta = _BETA_MEAN + _BETA_SD * z[:11]
    eta = _ETA_MEAN + _ETA_SD * z[11:]
    expected = _training_log_likelihood(phi, psi, g, .2, 1.3, beta, eta)
    np.testing.assert_allclose(value, expected - .5 * (z @ z))
    finite_difference = np.empty(17)
    for index in range(17):
        offset = np.zeros(17)
        offset[index] = 1e-6
        plus = logposterior_and_gradient(z + offset, phi, psi, g, .2, 1.3)[0]
        minus = logposterior_and_gradient(z - offset, phi, psi, g, .2, 1.3)[0]
        finite_difference[index] = (plus - minus) / (2e-6)
    np.testing.assert_allclose(gradient, finite_difference, rtol=2e-6, atol=2e-6)

    empty_value, empty_gradient = logposterior_and_gradient(
        z, np.empty((0, 11)), np.empty((0, 6)), np.empty(0), .2, 1.3)
    np.testing.assert_allclose(empty_gradient, -z)
    np.testing.assert_allclose(empty_value, -.5 * (z @ z))


def test_leapfrog_is_reversible_with_unchanged_hamiltonian_target():
    z, momentum = np.array([.3, -.7]), np.array([-.4, .2])
    logp, gradient = _toy_target(z)
    forward, count = leapfrog(z, momentum, logp, gradient, _toy_target, .2, 5)
    assert count == 5
    z1, p1, logp1, gradient1 = forward
    backward, reverse_count = leapfrog(
        z1, -p1, logp1, gradient1, _toy_target, .2, 5)
    assert reverse_count == 5
    z0, p0, _, _ = backward
    np.testing.assert_allclose(z0, z, atol=1e-14)
    np.testing.assert_allclose(p0, -momentum, atol=1e-14)


def test_metropolis_rejects_or_accepts_from_hamiltonian_ratio():
    class FixedRng:
        def __init__(self, uniform):
            self.uniform = uniform

        def normal(self, size):
            assert size == 1
            return np.array([1.])

        def random(self):
            return self.uniform

    z = np.array([0.])
    logp, gradient = _toy_target(z)
    proposal, _ = leapfrog(z, np.array([1.]), logp, gradient,
                           _toy_target, 1.5, 1)
    z1, p1, logp1, _ = proposal
    expected_acceptance = np.exp(logp1 - .5 * (p1 @ p1) - logp + .5)
    assert 0. < expected_acceptance < 1.
    rejected = hmc_transition(
        z, logp, gradient, _toy_target, FixedRng(.9), 1.5, 1)
    accepted = hmc_transition(
        z, logp, gradient, _toy_target, FixedRng(.1), 1.5, 1)
    np.testing.assert_allclose(rejected[0], z)
    np.testing.assert_allclose(accepted[0], z1)
    assert not rejected[3] and accepted[3]
    np.testing.assert_allclose(rejected[4], expected_acceptance)
    np.testing.assert_allclose(accepted[4], expected_acceptance)


def test_reachable_warmup_overflow_rejects_without_warning():
    x = np.zeros((1, 5))
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        value, gradient = logposterior_and_gradient(
            np.full(17, 1e200), tan_features(x), _scale_features(x),
            np.array([-.1]), 0., 1.)
    assert value == -np.inf
    assert np.isnan(gradient).all()
