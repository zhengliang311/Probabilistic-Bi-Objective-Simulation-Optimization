"""Pre-response G0/R* risk diagnostics for the bounded Tan comparison.

This module never calls a simulator or an analytic benchmark evaluator. R*
observes raw G only and cannot enter candidate generation or action scoring.
"""

from dataclasses import dataclass

import numpy as np
from scipy.special import ndtr, ndtri

from .continuous_constraint_risk import fit_constraint_risk
from .shrunk_hetero_constraint import fit_shrunk_hetero_constraint


@dataclass(frozen=True)
class ShadowState:
    g0: object
    rstar: object
    training_responses: int


def make_fixed_panel(domain, initial_designs, *, problem_code, geometry_seed,
                     stream=20261012, sample_size=256):
    """Draw 256 designs disjoint from the public axis before responses."""
    axis = tuple((first,) + tuple(levels[0] for levels in domain.levels[1:])
                 for first in domain.levels[0])
    excluded = set(map(domain.validate_design, initial_designs)) | set(axis)
    if domain.cardinality - len(excluded) < sample_size:
        raise ValueError("not enough non-initial, non-axis designs for the panel")
    rng = np.random.default_rng(np.random.SeedSequence(
        [int(stream), int(problem_code), int(geometry_seed), 0]))
    sample = []
    while len(sample) < sample_size:
        point = domain.sample(rng)
        if point not in excluded:
            excluded.add(point)
            sample.append(point)
    return tuple(sample)


def fit_shadow_state(rows, domain, *, problem_code, geometry_seed, arm_code,
                     stream=20261011, n_particles=256, previous=None):
    """Fit G0 to a prefix; propagate R* by one raw-G update per new response."""
    if len(rows) < 128 or any(row["call"] != i + 1 for i, row in enumerate(rows)):
        raise ValueError("shadow predictions require a consecutive 128+ response prefix")
    designs = [domain.validate_design(row["design"]) for row in rows]
    raw_g = np.asarray([row["response"][2] for row in rows], dtype=float)
    x = np.asarray([domain.normalize(point) for point in designs], dtype=float)
    g0 = fit_constraint_risk(x, designs, raw_g, residual=False,
                             heteroscedastic=False)
    if previous is not None and previous.training_responses == len(rows):
        rstar = previous.rstar
    elif previous is not None and previous.training_responses == len(rows) - 1:
        rstar = previous.rstar.update_with_raw_g(x[-1:], float(raw_g[-1]))
    else:
        # One common initial draw is reused by both arms. Later R* updates have
        # no random draws, so the arms differ only through their own responses.
        rng = np.random.default_rng(np.random.SeedSequence(
            [int(stream), int(problem_code), int(geometry_seed), 0]))
        rstar = fit_shrunk_hetero_constraint(
            x[:128], raw_g[:128], rng=rng, initial_count=128,
            n_particles=n_particles)
        for point, value in zip(x[128:], raw_g[128:]):
            rstar = rstar.update_with_raw_g(point[None, :], float(value))
    return ShadowState(g0, rstar, len(rows))


def predict_shadow(state, designs, domain, *, visited_designs=(), phase,
                   arm, selected_design=None):
    """Return JSON-ready physical risk summaries, with no analytic labels."""
    if phase not in ("query", "checkpoint"):
        raise ValueError("phase must be query or checkpoint")
    points = tuple(map(domain.validate_design, designs))
    if phase == "query":
        selected = domain.validate_design(selected_design)
        if points != (selected,):
            raise ValueError("one selected design is required for a query prediction")
    else:
        selected = None
    visited = set(map(domain.validate_design, visited_designs))
    x = np.asarray([domain.normalize(point) for point in points], dtype=float)
    g0_prediction = state.g0.predict(x)
    mean = np.asarray(g0_prediction["mean"], dtype=float)
    latent = np.asarray(g0_prediction["latent_variance"], dtype=float)
    sd = np.sqrt(np.asarray(g0_prediction["noise_variance"], dtype=float))
    threshold = ndtri(.05) * sd
    g0_q = np.where(latent > 0.,
                    ndtr((threshold - mean) / np.sqrt(np.maximum(latent, 1e-300))),
                    (mean <= threshold).astype(float))
    rstar = state.rstar.summarize(x)
    rows = []
    for i, point in enumerate(points):
        rows.append({
            "design": list(point), "visited": point in visited,
            "G0": {"p_hat": float(g0_prediction["probability"][i]),
                   "Q": float(g0_q[i]),
                   "mean_q95": float(mean[i] + ndtri(.95) * sd[i])},
            "Rstar": {
                "p_hat": float(rstar["posterior_mean_event_probability"][i]),
                "Q": float(rstar["posterior_feasibility_probability"][i]),
                "mean_q95": float(rstar["posterior_mean_quantile_95"][i])},
        })
    return {"phase": phase, "arm": str(arm),
            "training_responses": state.training_responses,
            "selected_design": list(selected) if selected is not None else None,
            "points": rows,
            "rstar_diagnostics": dict(state.rstar.diagnostics),
            "g0_diagnostics": dict(state.g0.diagnostics)}
