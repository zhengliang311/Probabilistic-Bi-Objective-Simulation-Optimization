"""Mass orientation, reversibility, and MH correction for the HMC diagnostic."""

import numpy as np

from research_v4.diagnose_tan_bayesian_ald_mass_hmc import (
    conservative_inverse_mass, kinetic, mass_hmc_transition, mass_leapfrog)


def _normal_target(z):
    return -.5 * float(z @ z), -z


def test_warmup_covariance_shrinkage_is_positive_definite():
    positions = np.zeros((256, 17))
    inverse_mass, mass_cholesky, details = conservative_inverse_mass(positions)
    np.testing.assert_allclose(inverse_mass, .01 * np.eye(17))
    np.testing.assert_allclose(mass_cholesky @ mass_cholesky.T,
                               np.linalg.inv(inverse_mass))
    assert details["inverse_mass_min_eigenvalue"] > 0.


def test_nonunit_mass_changes_position_velocity_and_reverses():
    inverse_mass = np.diag([.25, 4.])
    z, p = np.zeros(2), np.ones(2)
    logp, gradient = _normal_target(z)
    one, _ = mass_leapfrog(
        z, p, gradient, _normal_target, .2, 1, inverse_mass)
    np.testing.assert_allclose(one[0], .2 * (inverse_mass @ p))
    forward, count = mass_leapfrog(
        z, p, gradient, _normal_target, .2, 5, inverse_mass)
    z1, p1, _, gradient1 = forward
    backward, reverse_count = mass_leapfrog(
        z1, -p1, gradient1, _normal_target, .2, 5, inverse_mass)
    assert count == reverse_count == 5
    np.testing.assert_allclose(backward[0], z, atol=1e-14)
    np.testing.assert_allclose(backward[1], -p, atol=1e-14)


def test_metropolis_uses_inverse_mass_kinetic_energy():
    class FixedRng:
        def __init__(self, uniform):
            self.uniform = uniform

        def normal(self, size):
            assert size == 1
            return np.array([1.])

        def random(self):
            return self.uniform

    inverse_mass = np.array([[.25]])
    mass_cholesky = np.array([[2.]])
    z = np.array([0.])
    logp, gradient = _normal_target(z)
    proposed, _ = mass_leapfrog(
        z, np.array([2.]), gradient, _normal_target, 1.5, 1, inverse_mass)
    z1, p1, logp1, _ = proposed
    expected_acceptance = np.exp(
        logp1 - kinetic(p1, inverse_mass)
        - logp + kinetic(np.array([2.]), inverse_mass))
    assert .1 < expected_acceptance < .99
    rejected = mass_hmc_transition(
        z, logp, gradient, _normal_target, FixedRng(.99),
        1.5, 1, inverse_mass, mass_cholesky)
    accepted = mass_hmc_transition(
        z, logp, gradient, _normal_target, FixedRng(.1),
        1.5, 1, inverse_mass, mass_cholesky)
    np.testing.assert_allclose(rejected[0], z)
    np.testing.assert_allclose(accepted[0], z1)
    assert not rejected[3] and accepted[3]
    np.testing.assert_allclose(rejected[4], expected_acceptance)
    np.testing.assert_allclose(accepted[4], expected_acceptance)
