"""Retain learned feasible-front candidates for terminal set selection."""

import numpy as np

from .candidates import CandidateProposal, _best_index


def _nondominated_indices(values):
    dominates = (np.all(values[:, None, :] <= values[None, :, :], axis=2)
                 & np.any(values[:, None, :] < values[None, :, :], axis=2))
    return np.flatnonzero(~dominates.any(axis=0))


def _crowding_order(values, indices):
    """Normalized neighbor distances; stable coordinate and chronological ties.

    Constant coordinates contribute zero. Identical objective vectors remain
    distinct designs; chronological order resolves equal crowding distances.
    """
    distances = np.zeros(len(values))
    for coordinate in range(values.shape[1]):
        order = np.argsort(values[:, coordinate], kind="stable")
        span = values[order[-1], coordinate] - values[order[0], coordinate]
        if span == 0.:
            continue
        distances[order[[0, -1]]] = np.inf
        distances[order[1:-1]] += (
            values[order[2:], coordinate] - values[order[:-2], coordinate]) / span
    return np.lexsort((indices, -distances))


def replace_terminal_archive(proposal, domain, archive_designs, observed_means,
                             observed_risks, objective_models, risk_model, *,
                             alpha, archive_cap):
    """Replace only retained learned designs, without draws or evaluations.

    Preserve the original observed scalarization representatives first. Add
    posterior-mean nondominated designs after filtering by predicted physical
    violation probability, then fill remaining slots chronologically. If the
    remaining front exceeds capacity, use crowding distance on that front.
    The existing fresh candidates retain their identity and relative order.
    """
    archive = tuple(domain.validate_design(point) for point in archive_designs)
    cap = proposal.diagnostics["archive_retained"]
    if min(archive_cap, len(archive)) != cap:
        raise ValueError("terminal archive replacement must preserve the original retained count")
    means = np.asarray(observed_means, dtype=float)
    risks = np.asarray(observed_risks, dtype=float)
    first_weights = np.linspace(.05, .95, 9)
    weights = np.column_stack((first_weights, 1.-first_weights))
    origin = means.min(axis=0)
    observed_range = np.ptp(means, axis=0)
    scale = np.where(observed_range > 1e-12, observed_range, 1.)
    chosen = list(dict.fromkeys(
        _best_index(means, risks, weight, origin, scale, alpha) for weight in weights))[:cap]

    x = np.asarray([domain.normalize(point) for point in archive])
    predicted_risks = np.asarray(risk_model.predict(x)["probability"])
    predicted_means = np.column_stack([model.predict(x)["mean"] for model in objective_models])
    feasible = np.flatnonzero(predicted_risks <= alpha)
    front = feasible[_nondominated_indices(predicted_means[feasible])]
    available_front = np.asarray([int(i) for i in front if i not in chosen], dtype=int)
    remaining_cap = cap - len(chosen)
    if len(available_front) > remaining_cap:
        order = _crowding_order(predicted_means[available_front], available_front)
        available_front = available_front[order[:remaining_cap]]
    chosen.extend(available_front.tolist())
    remaining = np.asarray([i for i in range(len(archive)) if i not in chosen], dtype=int)
    needed = cap - len(chosen)
    if needed:
        chosen.extend(remaining[np.linspace(0, len(remaining)-1, needed, dtype=int)].tolist())

    new_candidates = tuple(proposal.pool_designs[i] for i in proposal.new_indices)
    retained_designs = tuple(archive[i] for i in chosen)
    pool = retained_designs + new_candidates
    stale_fields = {"posterior_path_origins", "candidates_below_observed_origin",
                    "distinct_path_weight_winners"}
    diagnostics = {key: value for key, value in proposal.diagnostics.items()
                   if not key.startswith("selected_") and key not in stale_fields}
    diagnostics.update(
        terminal_archive_rule="predicted_front", front_count=len(front),
        front_retained=len(set(chosen).intersection(front.tolist())),
        archive_replaced=len(set(retained_designs) - set(proposal.pool_designs[:cap])),
        terminal_archive_prediction_points=3*len(archive), pool_size=len(pool))
    return CandidateProposal(
        pool, np.asarray([domain.normalize(point) for point in pool]),
        np.arange(cap, len(pool), dtype=int), None, diagnostics)
