"""Shared S-only predictive draws and exact empirical hypervolume selection.

Predictive acceptance is a working-model calculation in binary64.  Its Boolean
samples feed an exact integer-area greedy objective, not a safety certificate.
Objectives and acceptance columns must have the same order.
"""
from fractions import Fraction as F
from itertools import combinations
from math import isfinite, lcm

import numpy as np

SELECTION_DEGREES = 776
VALIDATION_DEGREES = 2337


def draw_validation_predictive(beta_s, sse_s, cov_sum, size, seed_entropy):
    """Return shared beta_V[M,6] and sigmahat_V[M], using independent Qs,Qv,Z.

    PCG64 draws Qs, then Qv, then row-major Z, in that fixed order.  No design
    receives a separate draw of the regression parameter or variance multiplier.
    """
    beta = np.asarray(beta_s, dtype=float)
    covariance = np.asarray(cov_sum, dtype=float)
    sse = float(sse_s)
    if (beta.shape != (6,) or covariance.shape != (6, 6)
            or not np.isfinite(beta).all() or not np.isfinite(covariance).all()
            or not isfinite(sse) or sse <= 0 or type(size) is not int or size <= 0):
        raise ValueError('Require six finite coefficients, a 6x6 covariance, positive SSE and size')
    factor = np.linalg.cholesky(covariance)
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed_entropy)))
    qs = rng.chisquare(SELECTION_DEGREES, size=size)
    qv = rng.chisquare(VALIDATION_DEGREES, size=size)
    z = rng.standard_normal((size, 6))
    sigma = np.sqrt(sse / qs)
    return beta + sigma[:, None] * (z @ factor.T), sigma * np.sqrt(qv / VALIDATION_DEGREES)


def acceptance(features, offsets, margins, beta_v, sigmahat_v):
    """Return Boolean predictive acceptance samples[M,n]; margins include z*s."""
    phi, offset, margin = (np.asarray(x, dtype=float) for x in (features, offsets, margins))
    beta, scale = (np.asarray(x, dtype=float) for x in (beta_v, sigmahat_v))
    if (phi.ndim != 2 or phi.shape[1] != 6 or beta.ndim != 2 or beta.shape[1] != 6
            or offset.shape != (len(phi),) or margin.shape != (len(phi),)
            or scale.shape != (len(beta),)):
        raise ValueError('Predictive coefficients, features, offsets and margins must align')
    risk = beta @ phi.T
    risk += offset
    risk += scale[:, None] * margin
    return risk <= 0


def _lattice(objectives):
    points = tuple(tuple(map(F, xy)) for xy in objectives)
    if any(len(xy) != 2 or any(x < 0 or x > 1 for x in xy) for xy in points):
        raise ValueError('Two minimization objectives in [0,1] are required')
    dx = lcm(*(xy[0].denominator for xy in points))
    dy = lcm(*(xy[1].denominator for xy in points))
    widths = [dx - x.numerator * (dx // x.denominator) for x, y in points]
    heights = [dy - y.numerator * (dy // y.denominator) for x, y in points]
    return widths, heights, dx * dy


def _samples(accepted, n):
    a = np.asarray(accepted)
    if a.dtype != np.bool_ or a.ndim != 2 or a.shape[1] != n or not len(a):
        raise ValueError('Require a nonempty Boolean sample matrix with one column per objective')
    return a


def greedy_expected_hv(objectives, accepted, capacity=3):
    """Return keys, exact empirical mean HV, and exact successive mean gains.

    At each step counts of shared acceptance events multiply exact rectangle
    intersections.  Ties use the smallest key; zero marginal gain stops early.
    """
    if type(capacity) is not int or not 0 <= capacity <= 3:
        raise ValueError('Capacity must be an integer from zero through three')
    widths, heights, denominator = _lattice(objectives)
    a = _samples(accepted, len(widths))
    counts = a.sum(axis=0)
    singleton = [w * h * int(c) for w, h, c in zip(widths, heights, counts)]
    selected, gains = [], []
    for _ in range(min(capacity, len(widths))):
        scores = singleton.copy()
        for size in range(1, len(selected) + 1):
            for subset in combinations(selected, size):
                mask = a[:, subset].all(axis=1)
                joint_counts = np.logical_and(a, mask[:, None]).sum(axis=0)
                w, h = min(widths[s] for s in subset), min(heights[s] for s in subset)
                sign = -1 if size % 2 else 1
                for key, count in enumerate(joint_counts):
                    scores[key] += sign * min(w, widths[key]) * min(h, heights[key]) * int(count)
        key = max(range(len(widths)), key=lambda k: (scores[k], -k))
        if scores[key] == 0:
            break
        selected.append(key)
        gains.append(F(scores[key], len(a) * denominator))
    return tuple(selected), sum(gains, F(0)), tuple(gains)


def sample_hv(objectives, accepted, keys):
    """Return per-sample int64 area numerators and their common denominator.

    At most three keys index columns of accepted and the aligned objectives.
    A union-of-two-portfolios evaluation may therefore use six local columns.
    """
    widths, heights, denominator = _lattice(objectives)
    a, keys = _samples(accepted, len(widths)), tuple(keys)
    if (len(keys) > 3 or len(set(keys)) != len(keys)
            or any(type(k) is not int or not 0 <= k < len(widths) for k in keys)):
        raise ValueError('At most three distinct valid local keys are required')
    if denominator > np.iinfo(np.int64).max // 7:
        raise ValueError('Objective lattice is too fine for int64 rectangle accumulation')
    areas = np.zeros(len(a), dtype=np.int64)
    for size in range(1, len(keys) + 1):
        for subset in combinations(keys, size):
            rectangle = min(widths[k] for k in subset) * min(heights[k] for k in subset)
            sign = 1 if size % 2 else -1
            areas += sign * rectangle * a[:, subset].all(axis=1)
    return areas, denominator


def empirical_hv(objectives, accepted, keys):
    """Exact mean of the supplied acceptance samples for one fixed portfolio."""
    areas, denominator = sample_hv(objectives, accepted, keys)
    return F(sum(map(int, areas)), len(areas) * denominator)
