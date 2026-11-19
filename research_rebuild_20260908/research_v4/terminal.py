"""Validation-aware terminal selection from shared latent posterior samples.

Both objectives are minimized. Independent future validation retention is
integrated analytically, conditional on each joint latent posterior sample.
"""

from dataclasses import dataclass

import numpy as np
from scipy.stats import binom


def validation_cutoff(n_validation=512, alpha=0.05, delta=0.05, max_selected=8):
    """Largest count whose one-sided binomial test has size at most delta/K."""
    accepted = np.flatnonzero(
        binom.cdf(np.arange(n_validation + 1), n_validation, alpha)
        <= delta / max_selected
    )
    return int(accepted[-1]) if len(accepted) else -1


def hypervolume_2d(points, reference):
    """Exact dominated area of a finite set, relative to a fixed reference."""
    points, reference = np.asarray(points, dtype=float).reshape(-1, 2), np.asarray(reference)
    points = points[np.all(points < reference, axis=1)]
    if not len(points):
        return 0.0
    points = points[np.argsort(points[:, 0], kind="stable")]
    widths = np.diff(np.r_[points[:, 0], reference[0]])
    heights = reference[1] - np.minimum.accumulate(points[:, 1])
    return float(widths @ heights)


def _normalize_particle_weights(particle_weights, n_samples):
    if particle_weights is None:
        return None
    weights = np.asarray(particle_weights, dtype=float)
    if (weights.shape != (n_samples,) or not np.isfinite(weights).all()
            or np.any(weights < 0) or weights.sum() <= 0):
        raise ValueError("particle weights must be finite, nonnegative and have positive total mass")
    return weights / weights.sum()


def retained_hypervolume_paths(objectives, weights, reference):
    """Return each path's expected retained area for a fixed design set.

    objectives has shape (samples, points, 2); weights has shape
    (samples, points). Sweeping x and updating y coverage costs O(S N**2)
    and avoids enumerating independent retained subsets. The output has
    shape (samples,); no set selection or particle averaging is performed.
    """
    points = np.minimum(np.asarray(objectives, dtype=float), reference)
    weights, reference = np.asarray(weights, dtype=float), np.asarray(reference)
    n_samples, n_points, _ = points.shape
    if n_points == 0:
        return np.zeros(n_samples)
    rows = np.arange(n_samples)
    x_order = np.argsort(points[:, :, 0], axis=1, kind="stable")
    x_sorted = np.take_along_axis(points[:, :, 0], x_order, axis=1)
    y_left = np.sort(points[:, :, 1], axis=1)
    x_width = np.diff(np.column_stack((x_sorted, np.full(n_samples, reference[0]))), axis=1)
    y_width = np.diff(np.column_stack((y_left, np.full(n_samples, reference[1]))), axis=1)
    survival = np.ones((n_samples, n_points))
    volume = np.zeros(n_samples)
    for j in range(n_points):
        index = x_order[:, j]
        active_y = points[rows, index, 1]
        active_weight = weights[rows, index]
        survival *= np.where(y_left >= active_y[:, None], 1 - active_weight[:, None], 1)
        volume += x_width[:, j] * np.sum(y_width * (1 - survival), axis=1)
    return volume


def expected_hypervolume_2d(objectives, weights, reference, *, particle_weights=None):
    """Average retained area, keeping particle mass separate from point retention."""
    volume = retained_hypervolume_paths(objectives, weights, reference)
    particle_weights = _normalize_particle_weights(particle_weights, len(volume))
    return float(volume.mean() if particle_weights is None else particle_weights @ volume)


def _marginal_gains(points, weights, selected, reference, particle_weights=None):
    """All candidate gains using only the selected set's rectangle cells.

    k selected rectangles induce (k+1)**2 cells. Within each cell the
    probability of remaining uncovered is constant. Intersect each candidate
    rectangle with these cells; multiply its area by that probability and its
    retention weight. Cost is O(S N k**2 + S k**3), with k <= 8 here.
    """
    n_samples = len(points)
    chosen = np.minimum(points[:, selected, :], reference)
    chosen_weights = weights[:, selected]
    x_sorted, y_sorted = np.sort(chosen[:, :, 0], axis=1), np.sort(chosen[:, :, 1], axis=1)
    x_right = np.column_stack((x_sorted, np.full(n_samples, reference[0])))
    y_right = np.column_stack((y_sorted, np.full(n_samples, reference[1])))
    x_left = np.column_stack((np.full(n_samples, -np.inf), x_sorted))
    y_left = np.column_stack((np.full(n_samples, -np.inf), y_sorted))
    covered = ((chosen[:, None, None, :, 0] < x_right[:, :, None, None])
               & (chosen[:, None, None, :, 1] < y_right[:, None, :, None]))
    uncovered = np.prod(1 - chosen_weights[:, None, None, :] * covered, axis=-1)
    widths = np.maximum(0, x_right[:, None, :] - np.maximum(x_left[:, None, :], points[:, :, 0, None]))
    heights = np.maximum(0, y_right[:, None, :] - np.maximum(y_left[:, None, :], points[:, :, 1, None]))
    area = np.einsum("snj,sjl,snl->sn", widths, uncovered, heights, optimize=True)
    gains = weights * area
    return np.mean(gains, axis=0) if particle_weights is None else particle_weights @ gains


@dataclass
class TerminalSelection:
    indices: np.ndarray
    utility_trajectory: np.ndarray
    cutoff: int


def greedy_terminal_selection(objectives, probabilities, reference, *, max_selected=8,
                              n_validation=512, alpha=0.05, delta=0.05,
                              particle_weights=None):
    """Greedily select at most K designs using a fixed shared MC sample set.

    The first trajectory value is zero. Subsequent values are the retained
    feasible hypervolume utility after each selection. Probabilities are
    latent per-sample physical risks, not their posterior means. Optional
    particle weights are normalized once and weight only the outer average.
    """
    points, probabilities = np.asarray(objectives, dtype=float), np.asarray(probabilities, dtype=float)
    reference = np.asarray(reference, dtype=float)
    if points.ndim != 3 or points.shape[-1] != 2 or probabilities.shape != points.shape[:2]:
        raise ValueError("Expected objectives (S,N,2) and probabilities (S,N).")
    particle_weights = _normalize_particle_weights(particle_weights, len(points))
    cutoff = validation_cutoff(n_validation, alpha, delta, max_selected)
    weights = (probabilities <= alpha) * binom.cdf(cutoff, n_validation, probabilities)
    selected, trajectory = [], [0.0]
    for _ in range(min(max_selected, points.shape[1])):
        gains = _marginal_gains(points, weights, selected, reference, particle_weights)
        gains[selected] = -np.inf
        index = int(np.argmax(gains))
        if gains[index] <= 0:
            break
        selected.append(index)
        trajectory.append(trajectory[-1] + float(gains[index]))
    return TerminalSelection(np.asarray(selected, dtype=int), np.asarray(trajectory), cutoff)


def greedy_terminal_selection_active(objectives, probabilities, reference, *, max_selected=8,
                                     n_validation=512, alpha=0.05, delta=0.05,
                                     particle_weights=None):
    """Run the same greedy rule after removing candidates with zero support.

    A retained candidate must have positive validation retention and a
    positive reference rectangle on at least one positive-mass sample path.
    All removed candidates have zero marginal utility for every selected set.
    The original candidate order, output indices, K and cutoff are preserved.
    Cumulative floating-point utilities may differ from full-pool evaluation;
    compare final sets using an explicit fixed-set utility when needed.
    """
    points, probabilities = np.asarray(objectives, dtype=float), np.asarray(probabilities, dtype=float)
    reference = np.asarray(reference, dtype=float)
    if points.ndim != 3 or points.shape[-1] != 2 or probabilities.shape != points.shape[:2]:
        raise ValueError("Expected objectives (S,N,2) and probabilities (S,N).")
    cutoff = validation_cutoff(n_validation, alpha, delta, max_selected)
    retention = (probabilities <= alpha) * binom.cdf(cutoff, n_validation, probabilities)
    supported = (retention > 0) & np.all(points < reference, axis=2)
    mass = _normalize_particle_weights(particle_weights, len(points))
    if mass is not None:
        supported &= mass[:, None] > 0
    active = np.flatnonzero(np.any(supported, axis=0))
    result = greedy_terminal_selection(
        points[:, active], probabilities[:, active], reference, max_selected=max_selected,
        n_validation=n_validation, alpha=alpha, delta=delta, particle_weights=particle_weights)
    return TerminalSelection(active[result.indices], result.utility_trajectory, result.cutoff)
