"""Validation-power calculations for a fixed portfolio under a specified truth."""
from fractions import Fraction as F
from math import isfinite

import numpy as np

from .predictive_validation_selection import sample_hv

VALIDATION_DEGREES = 2337


def draw_validation_statistics(beta_true, variance_true, cov_v, size, seed_entropy):
    """Draw Q, then Z; return beta_V[M,6] and sigmahat_V[M].

    The true variance multiplier is fixed.  Only the validation estimator
    covariance enters; there is no selection covariance or posterior mixing.
    """
    beta = np.asarray(beta_true, dtype=float)
    covariance = np.asarray(cov_v, dtype=float)
    variance = float(variance_true)
    if (beta.shape != (6,) or covariance.shape != (6, 6)
            or not np.isfinite(beta).all() or not np.isfinite(covariance).all()
            or not isfinite(variance) or variance <= 0
            or type(size) is not int or size <= 0):
        raise ValueError('Require six coefficients, validation covariance, positive variance and size')
    factor = np.linalg.cholesky(covariance)
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed_entropy)))
    q = rng.chisquare(VALIDATION_DEGREES, size=size)
    z = rng.standard_normal((size, 6))
    return (beta + np.sqrt(variance) * (z @ factor.T),
            np.sqrt(variance * q / VALIDATION_DEGREES))


def outcome_counts(objectives, accepted, optimum, rho=F(9, 10)):
    """Count quality after deletion for at most three fixed candidate points.

    Pattern mask bit j denotes acceptance of point j.  Counts and exact HV
    strings are indexed by mask.  Every sample is classified by its pattern;
    only the at most eight distinct hypervolumes require exact comparison.
    """
    objectives = tuple(objectives)
    a = np.asarray(accepted)
    optimum, rho = F(optimum), F(rho)
    k = len(objectives)
    if (not 1 <= k <= 3 or a.dtype != np.bool_ or a.ndim != 2
            or a.shape[1] != k or not len(a) or optimum <= 0 or not 0 < rho <= 1):
        raise ValueError('Require one to three points, Boolean samples, positive optimum and quality ratio')
    patterns = np.array([[(mask >> j) & 1 for j in range(k)]
                         for mask in range(1 << k)], dtype=bool)
    areas, denominator = sample_hv(objectives, patterns, tuple(range(k)))
    hypervolumes = [F(int(area), denominator) for area in areas]
    threshold = rho * optimum
    if hypervolumes[-1] < threshold:
        raise ValueError('The full fixed portfolio must already meet the specified quality target')
    quality_patterns = [mask for mask, value in enumerate(hypervolumes) if value >= threshold]
    masks = a @ (1 << np.arange(k, dtype=np.int64))
    counts = np.bincount(masks, minlength=1 << k)
    quality = sum(int(counts[mask]) for mask in quality_patterns)
    mean = sum((value * int(count) for value, count in zip(hypervolumes, counts)), F(0)) / len(a)
    return {
        'sample_size': len(a), 'portfolio_size': k,
        'quality_count': quality, 'all_retained_count': int(counts[-1]),
        'empty_count': int(counts[0]),
        'retained_size_counts': [sum(int(counts[mask]) for mask in range(1 << k)
                                    if mask.bit_count() == size) for size in range(k + 1)],
        'acceptance_pattern_counts': list(map(int, counts)),
        'quality_patterns': quality_patterns,
        'pattern_hv_exact': list(map(str, hypervolumes)),
        'full_portfolio_hv_exact': str(hypervolumes[-1]),
        'quality_threshold_exact': str(threshold), 'rho_exact': str(rho),
        'mean_HV_exact': str(mean), 'mean_relative_HV_exact': str(mean / optimum),
    }
