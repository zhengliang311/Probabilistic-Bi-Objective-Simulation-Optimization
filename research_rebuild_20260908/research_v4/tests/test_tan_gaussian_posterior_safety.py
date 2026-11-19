"""Conditional chance-feasibility formula and its zero-variance limit."""

import numpy as np
from scipy.special import ndtr, ndtri

from research_v4.diagnose_tan_gaussian_posterior_safety import (
    conditional_safe_probability,
)


def test_gaussian_physical_quantile_and_probit_event_thresholds():
    mu = np.array([-.2, .1])
    latent_v = np.array([.04, .09])
    sigma = np.array([.1, .2])
    threshold = -ndtri(.95) * sigma
    probability = conditional_safe_probability(mu, latent_v, threshold)
    np.testing.assert_allclose(probability,
                               ndtr((threshold - mu) / np.sqrt(latent_v)))
    assert probability[0] > probability[1]

    binary = conditional_safe_probability(np.array([ndtri(.05)]),
                                          np.array([.25]), ndtri(.05))
    np.testing.assert_allclose(binary, [.5])


def test_zero_latent_variance_uses_closed_feasibility_boundary():
    probability = conditional_safe_probability(np.array([-.1, 0., .1]),
                                               np.zeros(3), 0.)
    np.testing.assert_array_equal(probability, [1., 1., 0.])
