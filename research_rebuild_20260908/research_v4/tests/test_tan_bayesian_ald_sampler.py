"""Ensure the numerical comparison reproduces the current blocked kernel."""

import numpy as np

from research_v4.bayesian_ald_constraint import fit_bayesian_ald_constraint
from research_v4.diagnose_tan_bayesian_ald_sampler import fit_sampler


def test_comparison_blocked_kernel_matches_production_fit_at_same_seed():
    x = np.array([[0., 0., 0., 0., 0.], [.5, 0., 0., 0., 0.],
                  [1., 0., 0., 0., 0.]])
    g = np.array([-.3, -.1, .2])
    first = fit_bayesian_ald_constraint(
        x, g, response_center=0., response_scale=1.,
        rng=np.random.default_rng(183), n_particles=6, burn=8, thin=2)
    second, timing = fit_sampler(
        x, g, 0., 1., rng=np.random.default_rng(183), method="blocked",
        n_particles=6, burn=8, thin=2)
    np.testing.assert_array_equal(second.beta_particles, first.beta_particles)
    np.testing.assert_array_equal(second.eta_particles, first.eta_particles)
    assert timing["likelihood_evaluations"] >= 1 + 2 * (8 + 2 * 6)


def test_joint_kernel_keeps_one_valid_coefficient_particle_per_draw():
    x = np.array([[0., 0., 0., 0., 0.], [1., 0., 0., 0., 0.]])
    g = np.array([-.2, .2])
    posterior, timing = fit_sampler(
        x, g, 0., 1., rng=np.random.default_rng(91), method="joint",
        n_particles=8, burn=8, thin=1)
    paths = posterior.joint_paths(x)
    assert paths["quantile_95"].shape == (8, 2)
    assert all(np.isfinite(value).all() for value in paths.values())
    assert timing["likelihood_evaluations"] >= 1 + 8 + 8
