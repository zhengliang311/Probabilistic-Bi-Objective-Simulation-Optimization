"""Pre-response G0/G1 diagnostics for the Tan short-horizon comparison.

Both working models fit the same chronological raw-G prefix. G1 differs from
G0 only in fitting design-dependent observation variance. This module does not
call a simulator, evaluate analytic truth, or select an action.
"""

from dataclasses import dataclass

import numpy as np
from scipy.special import ndtr, ndtri

from .continuous_constraint_risk import fit_constraint_risk


@dataclass(frozen=True)
class ShadowState:
    g0: object
    g1: object
    training_responses: int


def make_fixed_panel(domain, initial_designs, *, problem_code, geometry_seed,
                     stream=20261103, sample_size=256):
    """Draw the non-initial, non-axis panel before any response is observed."""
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
                     stream=20261103, previous=None):
    """Fit both risk models on exactly the available raw-G response prefix."""
    if len(rows) < 128 or any(row["call"] != i + 1 for i, row in enumerate(rows)):
        raise ValueError("shadow predictions require a consecutive 128+ response prefix")
    if previous is not None and previous.training_responses == len(rows):
        return previous
    designs = [domain.validate_design(row["design"]) for row in rows]
    raw_g = np.asarray([row["response"][2] for row in rows], dtype=float)
    x = np.asarray([domain.normalize(point) for point in designs], dtype=float)
    g0 = fit_constraint_risk(x, designs, raw_g, residual=False,
                             heteroscedastic=False)
    g1 = fit_constraint_risk(x, designs, raw_g, residual=False,
                             heteroscedastic=True)
    return ShadowState(g0, g1, len(rows))


def _risk_summary(model, x):
    prediction = model.predict(x)
    mean = np.asarray(prediction["mean"], dtype=float)
    latent = np.asarray(prediction["latent_variance"], dtype=float)
    sd = np.sqrt(np.asarray(prediction["noise_variance"], dtype=float))
    threshold = ndtri(.05) * sd
    q = np.where(latent > 0.,
                 ndtr((threshold - mean) / np.sqrt(np.maximum(latent, 1e-300))),
                 (mean <= threshold).astype(float))
    return {"p_hat": np.asarray(prediction["probability"], dtype=float),
            "Q": q, "mean_q95": mean + ndtri(.95) * sd}


def predict_shadow(state, designs, domain, *, visited_designs=(), phase,
                   arm, selected_design=None):
    """Return JSON-ready risk predictions using only the fitted prefix."""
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
    summaries = {name: _risk_summary(model, x)
                 for name, model in (("G0", state.g0), ("G1", state.g1))}
    rows = []
    for i, point in enumerate(points):
        row = {"design": list(point), "visited": point in visited}
        for name, summary in summaries.items():
            row[name] = {key: float(value[i]) for key, value in summary.items()}
        rows.append(row)
    return {"phase": phase, "arm": str(arm),
            "training_responses": state.training_responses,
            "selected_design": list(selected) if selected is not None else None,
            "points": rows,
            "g0_diagnostics": dict(state.g0.diagnostics),
            "g1_diagnostics": dict(state.g1.diagnostics)}
