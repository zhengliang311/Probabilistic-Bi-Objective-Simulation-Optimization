"""G1 terminal selections from the frozen v4.18 response prefixes.

This module has no simulator or analytic benchmark access. The only scientific
change from the saved G0 terminal selection is heteroscedastic raw-G fitting.
"""

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from .adaptive_b_g0_step import _history, _prefix_stats
from .conditional_knowledge_gradient import _draw_paths
from .continuous_constraint_risk import fit_constraint_risk
from .discrete import DiscreteDomain
from .fixed_search import _arrays, _json
from .objective_models import fit_objective, update_objective
from .terminal import greedy_terminal_selection_active
from .tan_v418_terminal import MAX_SELECTED, N_VALIDATION, SELECTION_PATHS, TERMINAL_STREAM


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/tan_v418_prospective_20261111"
OUTPUT = ROOT / "outputs/tan_v419_g1_terminal_20260929"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026100419, 2026100420)
CHECKPOINTS = (128, 160, 192)
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _domain(problem):
    if problem not in PROBLEMS:
        raise ValueError("unknown problem geometry")
    levels = ((range(31),) + (range(6),) * 4 if problem == "RZDT5"
              else (range(101),) * 5)
    return DiscreteDomain(levels)


def _canonical(row):
    return {key: row[key] for key in ("call", "design", "response")}


def _standardized_g1_moments(prediction):
    """Latent M(x)/sigma(x) moments with fitted design-specific noise scales."""
    mean = np.asarray(prediction["mean"], dtype=float)
    covariance = np.asarray(prediction["covariance"], dtype=float)
    noise = np.asarray(prediction["noise_variance"], dtype=float)
    if (noise.shape != mean.shape or covariance.shape != (len(mean), len(mean))
            or not np.isfinite(noise).all() or np.any(noise <= 0)):
        raise ValueError("G1 prediction requires positive design-specific noise variances")
    sigma = np.sqrt(noise)
    return mean / sigma, covariance / sigma[:, None] / sigma[None, :]


def _source_prefixes(source):
    completion = _read(source / "completion.json")
    if (completion["actual_physical_calls"] != 1152
            or completion["unresolved_attempts"] != 0):
        raise ValueError("source physical response ledger is incomplete")
    items = []
    for problem, seed in product(PROBLEMS, SEEDS):
        folder = source / f"{problem}_{seed}"
        protocol = _read(folder / "protocol.json")
        if (protocol["problem"] != problem or protocol["geometry_seed"] != seed
                or protocol["regime"] != "heteroscedastic_gaussian"
                or protocol["response_stream"] != 20261111
                or protocol["terminal_stream"] != TERMINAL_STREAM):
            raise ValueError(f"{folder}: unexpected source protocol")
        domain = _domain(problem)
        shared = [_canonical(json.loads(line)) for line in
                  (folder / "shared/responses.jsonl").read_text(
                      encoding="utf-8").splitlines()]
        if len(shared) != 128:
            raise ValueError(f"{folder}: incomplete initial prefix")
        rows = list(shared)
        for checkpoint in CHECKPOINTS:
            if checkpoint > 128:
                for call in range(len(rows) + 1, checkpoint + 1):
                    rows.append(_canonical(_read(
                        folder / "sequential" / f"response_{call}.json")))
            if (any(row["call"] != index or len(row["response"]) != 3
                    for index, row in enumerate(rows, 1))):
                raise ValueError(f"{folder}: nonconsecutive response prefix")
            saved_path = (folder / "shared" / "recommendation_128.json"
                          if checkpoint == 128 else
                          folder / "sequential" / f"recommendation_{checkpoint}.json")
            saved = _read(saved_path)
            visited = list(dict.fromkeys(tuple(domain.validate_design(row["design"]))
                                         for row in rows))
            if (saved["response_prefix"] != rows
                    or saved["visited_designs"] != [list(x) for x in visited]
                    or saved["reference"] != protocol["reference"]
                    or saved["checkpoint"] != checkpoint
                    or saved["geometry_seed"] != seed
                    or saved["problem_code"] != PROBLEM_CODES[problem]):
                raise ValueError(f"{folder}: saved G0 recommendation differs from raw prefix")
            items.append((problem, seed, checkpoint, domain,
                          protocol["reference"], list(rows)))
    return items


def _recommend(rows, domain, reference, *, problem, seed, checkpoint):
    stats, observations = _history(rows, domain)
    designs, x, counts, means, sse, _ = _arrays(stats, domain)
    if checkpoint == 128:
        objectives = [fit_objective(x, counts, means[:, j], sse[:, j],
                                    residual=True, ard=False) for j in range(2)]
    else:
        anchor = _prefix_stats(observations, 128)
        _, ax, an, am, ase, _ = _arrays(anchor, domain)
        objectives = [update_objective(
            fit_objective(ax, an, am[:, j], ase[:, j], residual=True, ard=False),
            x, counts, means[:, j], sse[:, j], refit=False)
            for j in range(2)]
    raw_x = np.asarray([domain.normalize(item.design) for item in observations])
    raw_designs = [item.design for item in observations]
    raw_g = np.asarray([item.constraint for item in observations])
    g1 = fit_constraint_risk(raw_x, raw_designs, raw_g,
                             residual=False, heteroscedastic=True)
    if not all(model.diagnostics["converged"] for model in (*objectives, g1)):
        raise RuntimeError("one or more G1 terminal models did not converge")
    latent_mean, latent_covariance = _standardized_g1_moments(
        g1.predict(x))
    objective_predictions = [model.predict(x) for model in objectives]
    rng = np.random.default_rng(np.random.SeedSequence(
        [TERMINAL_STREAM, PROBLEM_CODES[problem], seed, 1, checkpoint]))
    objective_paths = np.stack([
        _draw_paths(row["mean"], row["covariance"], rng, SELECTION_PATHS)
        for row in objective_predictions], axis=2)
    risk_paths = ndtr(_draw_paths(latent_mean, latent_covariance,
                                  rng, SELECTION_PATHS))
    selection = greedy_terminal_selection_active(
        objective_paths, risk_paths, reference, max_selected=MAX_SELECTED,
        n_validation=N_VALIDATION, alpha=.05, delta=.05)
    return {"checkpoint": checkpoint, "training_responses": checkpoint,
            "problem_code": PROBLEM_CODES[problem], "geometry_seed": seed,
            "reference": reference, "terminal_stream": TERMINAL_STREAM,
            "selection_paths": SELECTION_PATHS, "max_selected": MAX_SELECTED,
            "nominal_validation_replications": N_VALIDATION,
            "response_prefix": rows,
            "visited_designs": [list(point) for point in designs],
            "recommended_indices": selection.indices.tolist(),
            "recommended_designs": [list(designs[i]) for i in selection.indices],
            "predicted_utility_trajectory": selection.utility_trajectory.tolist(),
            "validation_cutoff_used_in_working_rule": selection.cutoff,
            "risk_model": "G1_design_dependent_variance",
            "source_action_model": "G0",
            "new_physical_calls": 0}


def predict(source=SOURCE, output=OUTPUT):
    source, output = Path(source), Path(output)
    inputs = _source_prefixes(source)
    for problem, seed, checkpoint, domain, reference, rows in inputs:
        path = output / f"{problem}_{seed}" / f"recommendation_{checkpoint}.json"
        if path.exists():
            existing = _read(path)
            if (existing.get("response_prefix") != rows
                    or existing.get("risk_model") != "G1_design_dependent_variance"):
                raise ValueError(f"saved G1 recommendation differs: {path}")
            continue
        record = _recommend(rows, domain, reference, problem=problem,
                            seed=seed, checkpoint=checkpoint)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as handle:
            json.dump(record, handle, ensure_ascii=False, indent=2, default=_json)
            handle.write("\n")
    completion = {"source": str(source), "risk_model": "G1_design_dependent_variance",
                  "recommendations": len(inputs), "new_physical_calls": 0,
                  "actual_independent_terminal_validation_calls": 0}
    path = output / "prediction_completion.json"
    if path.exists():
        if _read(path) != completion:
            raise ValueError("G1 prediction completion record differs")
    else:
        with path.open("x", encoding="utf-8") as handle:
            json.dump(completion, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    return completion


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    print(json.dumps(predict(args.source, args.output)))


if __name__ == "__main__":
    main()
