"""Save one response-prefix terminal recommendation before subsequent simulation.

This module uses fitted objective and continuous-G risk models only. It does not access
benchmark means, violation probabilities, reference fronts, or future responses.
"""

import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from .adaptive_b_g0_step import _StandardizedG0Risk, _history, fit_prefix_objectives
from .conditional_knowledge_gradient import _draw_paths
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import _arrays, _json
from .terminal import greedy_terminal_selection_active


TERMINAL_STREAM = 20261115
SELECTION_PATHS = 2048
MAX_SELECTED = 8
N_VALIDATION = 512
CHECKPOINTS = (128, 160, 192, 512, 1024, 2048, 4096)


def _canonical_prefix(rows, observations):
    return [{"call": index, "design": list(observation.design),
             "response": [*observation.objectives, observation.constraint]}
            for index, observation in enumerate(observations, 1)]


def save_checkpoint_recommendation(path, rows, domain, reference, *, problem_code,
                                   geometry_seed, checkpoint, stream=TERMINAL_STREAM,
                                   risk_policy="G0"):
    """Save a max-eight visited-set recommendation from calls 1..checkpoint.

    Existing output is reused only for exactly the same response prefix and
    experiment identity. A new recommendation is written once, before the
    caller is allowed to issue the following physical response.
    """
    if checkpoint not in CHECKPOINTS or len(rows) != checkpoint:
        raise ValueError("terminal checkpoint must match a supported response count")
    if risk_policy not in ("G0", "G1"):
        raise ValueError("terminal risk policy must be G0 or G1")
    reference = [float(value) for value in reference]
    if len(reference) != 2 or not np.isfinite(reference).all():
        raise ValueError("finite two-objective reference required")
    stats, observations = _history(rows, domain)
    prefix = _canonical_prefix(rows, observations)
    identity = {"checkpoint": checkpoint, "training_responses": checkpoint,
                "problem_code": int(problem_code), "geometry_seed": int(geometry_seed),
                "reference": reference, "terminal_stream": int(stream),
                "selection_paths": SELECTION_PATHS, "max_selected": MAX_SELECTED,
                "nominal_validation_replications": N_VALIDATION,
                "response_prefix": prefix}
    if risk_policy == "G1":
        identity["risk_policy"] = risk_policy
    path = Path(path)
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if (saved.get("risk_policy", "G0") != risk_policy
                or any(saved.get(key) != value for key, value in identity.items())):
            raise ValueError(f"saved terminal recommendation differs from response prefix: {path}")
        return saved

    designs, x, *_ = _arrays(stats, domain)
    objectives, _ = fit_prefix_objectives(stats, observations, domain)
    raw_designs = [observation.design for observation in observations]
    raw_x = np.asarray([domain.normalize(point) for point in raw_designs])
    raw_g = np.asarray([observation.constraint for observation in observations])
    g0 = fit_constraint_risk(raw_x, raw_designs, raw_g,
                             residual=False, heteroscedastic=(risk_policy == "G1"))
    if not all(model.diagnostics["converged"] for model in (*objectives, g0)):
        raise RuntimeError("terminal working model did not converge")

    risk = _StandardizedG0Risk(g0).predict(x, covariance=True)
    objective_predictions = [model.predict(x) for model in objectives]
    rng = np.random.default_rng(np.random.SeedSequence(
        [stream, problem_code, geometry_seed, 1, checkpoint]))
    objective_paths = np.stack([
        _draw_paths(prediction["mean"], prediction["covariance"], rng, SELECTION_PATHS)
        for prediction in objective_predictions], axis=2)
    risk_paths = ndtr(_draw_paths(risk["latent_mean"], risk["covariance"],
                                  rng, SELECTION_PATHS))
    selected = greedy_terminal_selection_active(
        objective_paths, risk_paths, reference, max_selected=MAX_SELECTED,
        n_validation=N_VALIDATION, alpha=.05, delta=.05)
    record = {**identity,
              "visited_designs": [list(point) for point in designs],
              "recommended_indices": selected.indices.tolist(),
              "recommended_designs": [list(designs[index]) for index in selected.indices],
              "predicted_utility_trajectory": selected.utility_trajectory.tolist(),
              "validation_cutoff_used_in_working_rule": selected.cutoff,
              "new_physical_calls": 0}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=2, default=_json)
        handle.write("\n")
    return record
