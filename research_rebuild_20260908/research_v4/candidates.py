"""Bounded discrete proposals and coherent posterior function draws.

The first search uses a finite one-neighborhood batch around data-selected
multistarts. All candidate values are drawn jointly before scalarization;
there is no adaptive marginal resampling at individual neighbors.
"""

from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.linalg import eigh
from scipy.special import ndtr, ndtri, roots_legendre
from scipy.stats import binom

from .discrete import DiscreteDomain, IntegerDesign
from .terminal import _marginal_gains, validation_cutoff


@dataclass
class CandidateProposal:
    pool_designs: tuple[IntegerDesign, ...]
    normalized: np.ndarray
    new_indices: np.ndarray
    selected_design: IntegerDesign | None
    diagnostics: dict


def draw_joint(model, x, rng, n_samples=1, *, risk=False):
    """Draw total latent objective means, or latent probit h when risk=True.

    Physical response noise is excluded. Repeated input rows reuse exactly
    the same latent values. The model is queried once on distinct coordinates.
    """
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if n_samples < 1 or int(n_samples) != n_samples:
        raise ValueError("n_samples must be a positive integer")
    unique, inverse = np.unique(x, axis=0, return_inverse=True)
    prediction = model.predict(unique, covariance=True) if risk else model.predict(unique)
    mean = np.asarray(prediction["latent_mean" if risk else "mean"], dtype=float)
    covariance = np.asarray(prediction["covariance"], dtype=float)
    eigenvalues, eigenvectors = eigh(.5*(covariance+covariance.T), check_finite=True)
    tolerance = 1e-8*max(1., float(np.max(np.abs(eigenvalues))))
    if eigenvalues[0] < -tolerance:
        raise FloatingPointError("materially indefinite latent posterior covariance")
    root = eigenvectors*np.sqrt(np.maximum(eigenvalues, 0.))[None, :]
    samples = mean[None, :] + rng.standard_normal((int(n_samples), len(unique))) @ root.T
    return samples[:, inverse]


def _scalarization(values, weights, origin, scale):
    weighted = ((values-origin)/scale)*weights
    return np.max(weighted, axis=-1)+.05*np.sum(weighted, axis=-1)


def _best_index(values, risks, weights, origin, scale, alpha):
    score = _scalarization(values, weights, origin, scale)
    return int(np.lexsort((np.arange(len(values)), score, np.maximum(risks-alpha, 0.)))[0])


def _retain_archive(means, risks, weights, origin, scale, alpha, cap):
    # Favor observed scalarization representatives, then retain a chronological
    # spread. All observations remain in the statistical model outside this cap.
    representatives = list(dict.fromkeys(
        _best_index(means, risks, weight, origin, scale, alpha) for weight in weights))
    chosen = representatives[:cap]
    remaining = np.array([i for i in range(len(means)) if i not in chosen], dtype=int)
    needed = min(cap-len(chosen), len(remaining))
    if needed:
        chosen.extend(remaining[np.linspace(0, len(remaining)-1, needed, dtype=int)].tolist())
    return np.asarray(chosen, dtype=int)


def _neighbor(domain, seed, rng, *, adjacent):
    mutable = [i for i, levels in enumerate(domain.levels) if len(levels) > 1]
    if not mutable:
        return seed
    if not adjacent:
        return domain.mutate(rng, seed, 1)
    coordinate = int(rng.choice(mutable))
    levels = domain.levels[coordinate]
    index = levels.index(seed[coordinate])
    if index == 0:
        index += 1
    elif index == len(levels)-1:
        index -= 1
    else:
        index += int(rng.choice((-1, 1)))
    neighbor = list(seed)
    neighbor[coordinate] = levels[index]
    return tuple(neighbor)


def _posterior_validation_retention(latent_mean, latent_variance, alpha, cutoff,
                                    n_validation, *, quadrature_order=48):
    """Integrate feasibility and binomial validation over each probit marginal.

    The deterministic Gauss-Legendre rule integrates the standard-normal CDF
    coordinate only up to the latent feasibility boundary. It does not treat
    the posterior mean violation probability as a known physical probability.
    """
    mean, variance = np.asarray(latent_mean), np.asarray(latent_variance)
    result = np.zeros_like(mean, dtype=float)
    point_mass = variance == 0
    if np.any(point_mass):
        risk = ndtr(mean[point_mass])
        result[point_mass] = (risk <= alpha) * binom.cdf(cutoff, n_validation, risk)
    uncertain = ~point_mass
    if np.any(uncertain):
        mu, sigma = mean[uncertain], np.sqrt(variance[uncertain])
        upper = ndtr((ndtri(alpha) - mu) / sigma)
        nodes, weights = roots_legendre(quadrature_order)
        u = upper[:, None] * (nodes[None, :] + 1.) / 2.
        active = upper > 0
        integrated = np.zeros_like(upper)
        if np.any(active):
            physical_risk = ndtr(mu[active, None] + sigma[active, None] * ndtri(u[active]))
            integrated[active] = upper[active] / 2. * (
                binom.cdf(cutoff, n_validation, physical_risk) @ weights)
        result[uncertain] = integrated
    return result


def _model_terminal_set(means, retention, reference, max_selected):
    """Greedy K-point set under plug-in objective means and marginal retention."""
    selected = []
    for _ in range(min(max_selected, len(means))):
        gains = _marginal_gains(means[None, :, :], retention[None, :],
                                selected, reference)
        gains[selected] = -np.inf
        index = int(np.argmax(gains))
        if gains[index] <= 0:
            break
        selected.append(index)
    return selected


def _coordinate_retained_indices(n_final, gains, cap=64):
    """Keep distinct final sweep points first, then stable highest-gain extras."""
    gains = np.asarray(gains)
    if n_final >= cap:
        return np.argsort(-gains[:n_final], kind="stable")[:cap]
    extras = np.argsort(-gains[n_final:], kind="stable")[:cap-n_final] + n_final
    return np.r_[np.arange(n_final), extras]


def _coordinate_candidates(domain, pool, seen, new_indices, objectives, risk_model,
                           alpha, origin, scale, weights, reference, max_selected,
                           n_validation, delta):
    """Truth-blind two-pass coordinate search and validation-aware retention."""
    if not len(new_indices):
        return [], {"coordinate_anchors": [], "coordinate_final_new": 0,
                    "coordinate_ranked_new": 0, "coordinate_added": 0}
    x_old = np.asarray([domain.normalize(point) for point in pool])
    predictions = [model.predict(x_old) for model in objectives]
    old_means = np.column_stack([row["mean"] for row in predictions])
    old_risks = risk_model.predict(x_old)["probability"]
    prediction_calls, prediction_rows, coordinate_scans = 3, 3 * len(pool), 0
    anchor_weights = ((.05, .95), (.35, .65), (.65, .35), (.95, .05))
    anchors = []
    for weight in anchor_weights:
        local = _best_index(old_means[new_indices], old_risks[new_indices],
                            weight, origin, scale, alpha)
        index = int(new_indices[local])
        if index not in anchors:
            anchors.append(index)
    while len(anchors) < min(4, len(new_indices)):
        remaining = np.asarray([int(i) for i in new_indices if i not in anchors])
        distance = np.sum((x_old[remaining, None] - x_old[anchors][None, :]) ** 2,
                          axis=2).min(axis=1)
        anchors.append(int(remaining[np.argmax(distance)]))

    final, ranked = [], []
    for index in anchors:
        for weight in weights:
            point = pool[index]
            for sweep in range(2):
                for coordinate, levels in enumerate(domain.levels):
                    alternatives = [point[:coordinate] + (value,) + point[coordinate + 1:]
                                    for value in levels]
                    x = np.asarray([domain.normalize(row) for row in alternatives])
                    means = np.column_stack([model.predict(x)["mean"] for model in objectives])
                    risks = risk_model.predict(x)["probability"]
                    coordinate_scans += 1
                    prediction_calls += 3
                    prediction_rows += 3 * len(alternatives)
                    score = _scalarization(means, weight, origin, scale)
                    order = np.lexsort((np.arange(len(alternatives)), score,
                                        np.maximum(risks - alpha, 0.)))
                    if sweep == 1:
                        ranked.extend(alternatives[int(i)] for i in order[:8])
                    point = alternatives[int(order[0])]
            final.append(point)
    excluded = set(pool) | seen
    final_new = list(dict.fromkeys(point for point in final if point not in excluded))
    ranked_new = list(dict.fromkeys(
        point for point in ranked if point not in excluded and point not in final_new))
    candidates = final_new + ranked_new
    if not candidates:
        return [], {"coordinate_anchors": [list(pool[i]) for i in anchors],
                    "coordinate_final_new": 0, "coordinate_ranked_new": 0,
                    "coordinate_added": 0,
                    "coordinate_scans": coordinate_scans,
                    "coordinate_model_prediction_calls": prediction_calls,
                    "coordinate_model_prediction_rows": prediction_rows}

    all_points = pool + candidates
    x = np.asarray([domain.normalize(point) for point in all_points])
    means = np.column_stack([model.predict(x)["mean"] for model in objectives])
    risk = risk_model.predict(x)
    prediction_calls += 3
    prediction_rows += 3 * len(all_points)
    cutoff = validation_cutoff(n_validation, alpha, delta, max_selected)
    retention = _posterior_validation_retention(
        risk["latent_mean"], risk["latent_variance"], alpha, cutoff, n_validation)
    baseline = _model_terminal_set(means[:len(pool)], retention[:len(pool)],
                                   reference, max_selected)
    gains = _marginal_gains(means[None, :, :], retention[None, :],
                            baseline, reference)[len(pool):]
    n_final = len(final_new)
    chosen = _coordinate_retained_indices(n_final, gains)
    added = [candidates[int(i)] for i in chosen]
    return added, {
        "coordinate_anchors": [list(pool[i]) for i in anchors],
        "coordinate_final_new": n_final,
        "coordinate_ranked_new": len(ranked_new),
        "coordinate_added": len(added),
        "coordinate_scans": coordinate_scans,
        "coordinate_model_prediction_calls": prediction_calls,
        "coordinate_model_prediction_rows": prediction_rows,
        "coordinate_baseline_terminal": [list(pool[i]) for i in baseline],
        "coordinate_validation_cutoff": cutoff,
        "coordinate_retention_rule": "marginal probit integration and posterior mean objectives",
        "coordinate_best_marginal_gain": float(np.max(gains)),
    }


def propose_candidates(domain: DiscreteDomain, archive_designs, observed_means,
                       observed_risks, objective_models, risk_model, rng, *,
                       alpha=.05, n_global=64, n_guided=192, archive_cap=256,
                       n_paths=4, n_starts=8, origin_rule="observed", weight_rule="standard",
                       candidate_rule="baseline", reference=None, max_selected=8,
                       validation_replications=512, delta=.05):
    """Select one fresh design for the first fixed-replication baseline.

    Each proposal attempt is bounded, including collisions. Neighborhoods use
    empirical-risk/mean representatives and random archive multistarts. Nine
    fixed positive objective weights are evaluated on each joint posterior
    path; a uniformly chosen path/weight pair determines the next design.
    ``sample_min`` uses that path's componentwise minimum over the full pool
    as the action-scoring origin. Archive retention and multistarts always
    use observed means, and the empirical objective scales stay unchanged.
    ``extreme`` changes only the first and last action-scoring weights to
    (.001, .999) and (.999, .001); archive weights remain the original nine.
    """
    archive = tuple(domain.validate_design(point) for point in archive_designs)
    means, risks = np.asarray(observed_means, dtype=float), np.asarray(observed_risks, dtype=float)
    if (not archive or len(set(archive)) != len(archive)
            or means.shape != (len(archive), 2) or risks.shape != (len(archive),)
            or not np.isfinite(means).all() or not np.isfinite(risks).all()
            or np.any((risks < 0) | (risks > 1))):
        raise ValueError("distinct archive designs and matching finite observed means/risks are required")
    if (len(objective_models) != 2 or not 0 < alpha < 1 or not 0 <= n_global <= 64
            or not 0 <= n_guided <= 192 or not 1 <= archive_cap <= 256
            or n_paths < 1 or n_starts < 1 or origin_rule not in ("observed", "sample_min")
            or weight_rule not in ("standard", "extreme")
            or candidate_rule not in ("baseline", "coordinate")):
        raise ValueError("invalid biobjective candidate settings or proposal limits")
    if candidate_rule == "coordinate" and reference is None:
        raise ValueError("coordinate candidates require a fixed hypervolume reference")
    first_weights = np.linspace(.05, .95, 9)
    archive_weights = np.column_stack((first_weights, 1.-first_weights))
    weights = archive_weights.copy()
    if weight_rule == "extreme":
        weights[[0, -1]] = [[.001, .999], [.999, .001]]
    origin = means.min(axis=0)
    observed_range = np.ptp(means, axis=0)
    scale = np.where(observed_range > 1e-12, observed_range, 1.)
    retained = _retain_archive(means, risks, archive_weights, origin, scale, alpha, archive_cap)

    seed_indices = []
    for weight in archive_weights[np.linspace(0, len(archive_weights)-1, max(1, n_starts//2), dtype=int)]:
        index = _best_index(means[retained], risks[retained], weight, origin, scale, alpha)
        seed_indices.append(int(retained[index]))
    seed_indices = list(dict.fromkeys(seed_indices))
    other = [int(i) for i in retained if i not in seed_indices]
    if other:
        seed_indices += rng.choice(other, size=min(n_starts-len(seed_indices), len(other)),
                                   replace=False).tolist()
    seed_indices = seed_indices[:n_starts]

    pool = [archive[i] for i in retained]
    seen, pool_set = set(archive), set(pool)
    accepted_global, accepted_guided = 0, 0
    for _ in range(n_global):
        point = domain.sample(rng)
        if point not in seen and point not in pool_set:
            pool.append(point)
            pool_set.add(point)
            accepted_global += 1
    for attempt in range(n_guided):
        seed = archive[seed_indices[attempt % len(seed_indices)]]
        point = _neighbor(domain, seed, rng, adjacent=(attempt // len(seed_indices)) % 2 == 0)
        if point not in seen and point not in pool_set:
            pool.append(point)
            pool_set.add(point)
            accepted_guided += 1

    x = np.asarray([domain.normalize(point) for point in pool])
    new_indices = np.arange(len(retained), len(pool), dtype=int)
    diagnostics = {
        "archive_retained": len(retained), "archive_observed": len(archive),
        "global_attempts": n_global, "global_new": accepted_global,
        "guided_attempts": n_guided, "guided_new": accepted_guided,
        "multistarts": len(seed_indices), "pool_size": len(pool),
        "neighborhood": "single finite batch; alternating adjacent and span coordinate moves",
        "objective_origin": origin.tolist(), "objective_scale": scale.tolist(),
        "origin_rule": origin_rule,
        "weight_rule": weight_rule, "archive_weights": archive_weights.tolist(),
        "weights": weights.tolist(), "augmentation": .05,
        "posterior_paths": n_paths, "posterior_prediction_points": 0,
    }
    selected = None
    if len(new_indices):
        objective_paths = np.stack([draw_joint(model, x, rng, n_paths) for model in objective_models], axis=-1)
        risk_paths = ndtr(draw_joint(risk_model, x, rng, n_paths, risk=True))
        path_origins = (objective_paths.min(axis=1) if origin_rule == "sample_min"
                        else np.tile(origin, (n_paths, 1)))
        winners = np.empty((n_paths, len(weights)), dtype=int)
        for path in range(n_paths):
            for j, weight in enumerate(weights):
                offset = _best_index(objective_paths[path, new_indices], risk_paths[path, new_indices],
                                     weight, path_origins[path], scale, alpha)
                winners[path, j] = new_indices[offset]
        selected_path, selected_weight = int(rng.integers(n_paths)), int(rng.integers(len(weights)))
        selected_index = int(winners[selected_path, selected_weight])
        selected = pool[selected_index]
        diagnostics.update(
            posterior_prediction_points=3*len(pool),
            scalarization_point_evaluations=n_paths*len(weights)*len(new_indices),
            distinct_path_weight_winners=len(np.unique(winners)),
            selected_path=selected_path, selected_weight_index=selected_weight,
            selected_weight=weights[selected_weight].tolist(), selected_pool_index=selected_index,
            posterior_path_origins=path_origins.tolist(),
            selected_origin=path_origins[selected_path].tolist(),
            candidates_below_observed_origin=np.any(
                objective_paths[:, new_indices] < origin, axis=2).sum(axis=1).tolist(),
            selected_sample_risk=float(risk_paths[selected_path, selected_index]))
    if candidate_rule == "coordinate":
        coordinate_started = perf_counter()
        extra, coordinate_diagnostics = _coordinate_candidates(
            domain, pool, seen, new_indices, objective_models, risk_model, alpha,
            origin, scale, archive_weights, np.asarray(reference, dtype=float),
            max_selected, validation_replications, delta)
        pool.extend(extra)
        x = np.asarray([domain.normalize(point) for point in pool])
        new_indices = np.arange(len(retained), len(pool), dtype=int)
        diagnostics.update(candidate_rule=candidate_rule,
                           coordinate_seconds=perf_counter() - coordinate_started,
                           **coordinate_diagnostics,
                           pool_size=len(pool))
    return CandidateProposal(tuple(pool), x, new_indices, selected, diagnostics)
