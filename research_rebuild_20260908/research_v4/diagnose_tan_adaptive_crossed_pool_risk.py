"""Post-run 2x2 candidate-pool/risk-posterior diagnosis on one shared prefix.

The four counterfactual cells make no physical calls and never revise saved
actions. Analytic benchmark truth is attached only after all model calculations.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri
from scipy.stats import binom

from .adaptive_b_g0_step import _StandardizedG0Risk, _history
from .candidates import _model_terminal_set, _posterior_validation_retention
from .conditional_knowledge_gradient import _draw_paths
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import _arrays, _json
from .objective_models import fit_objective
from .risk_model import fit_risk
from .tan_benchmarks import TanBenchmark
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import (expected_hypervolume_2d, greedy_terminal_selection_active,
                       retained_hypervolume_paths, validation_cutoff)


STREAM = 20260930
PROBLEM = "RZDT2"
PROBLEM_CODE = 2
ARM_SEED = 2026092714
ALPHA = DELTA = .05
K = 8
N_VALIDATION = 512
SELECTION_PATHS = 128
EVALUATION_PATHS = 2048
REFERENCE = (1.1, 1.1)
SEEDS = {
    "selection_objectives": [STREAM, PROBLEM_CODE, ARM_SEED, 91, 1],
    "selection_risk": [STREAM, PROBLEM_CODE, ARM_SEED, 92, 1],
    "evaluation_objectives": [STREAM, PROBLEM_CODE, ARM_SEED, 91, 2],
    "evaluation_risk": [STREAM, PROBLEM_CODE, ARM_SEED, 92, 2],
}
ROOT = Path(__file__).resolve().parents[1]
ARM = ROOT / f"outputs/tan_adaptive_learning_{STREAM}/{PROBLEM}_{ARM_SEED}"
OUTPUT = ROOT / f"outputs/tan_adaptive_crossed_pool_risk_{PROBLEM}_{ARM_SEED}_{STREAM}.json"


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _draw_objectives(predictions, seed, count):
    rng = np.random.default_rng(np.random.SeedSequence(seed))
    return np.stack([_draw_paths(prediction["mean"], prediction["covariance"],
                                 rng, count) for prediction in predictions], axis=2)


def _draw_risk(prediction, seed, count):
    rng = np.random.default_rng(np.random.SeedSequence(seed))
    return ndtr(_draw_paths(prediction["latent_mean"], prediction["covariance"],
                            rng, count))


def _fixed_set_paths(y, probabilities, indices, cutoff):
    if not indices:
        return np.zeros(len(y))
    values = probabilities[:, indices]
    retention = (values <= ALPHA) * binom.cdf(cutoff, N_VALIDATION, values)
    return retained_hypervolume_paths(y[:, indices], retention, REFERENCE)


def _models(shared_rows, domain):
    stats, observations = _history(shared_rows, domain)
    if len(observations) != 128:
        raise ValueError("crossed diagnosis requires exactly shared128 responses")
    _, x, counts, means, sse, violations = _arrays(stats, domain)
    objectives = tuple(fit_objective(x, counts, means[:, j], sse[:, j],
                                     residual=True, ard=False) for j in range(2))
    binary = fit_risk(x, counts, violations, residual=False)
    designs = [observation.design for observation in observations]
    response_x = np.asarray([domain.normalize(design) for design in designs])
    g = np.asarray([observation.constraint for observation in observations])
    continuous = fit_constraint_risk(response_x, designs, g, residual=False,
                                     heteroscedastic=False)
    if not all(model.diagnostics["converged"] for model in (*objectives, binary, continuous)):
        raise RuntimeError("shared-prefix model fit did not converge")
    return objectives, {"B": binary, "G0": _StandardizedG0Risk(continuous)}


def model_cells(arm=ARM):
    """Score saved pools under both fitted risk models with common Y paths."""
    arm = Path(arm)
    shared_rows = [json.loads(line) for line in
                   (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    domain = TanBenchmark(PROBLEM).domain
    objectives, risks = _models(shared_rows, domain)
    decisions = {policy: _read(arm / policy / "decision_129.json")
                 for policy in ("B", "G0")}
    if any(row["calls_before"] != 128 or row["policy"] != policy
           for policy, row in decisions.items()):
        raise ValueError("saved candidate pools are not both pre-response call129")
    pools = {policy: tuple(domain.validate_design(point)
                           for point in decision["candidate_pool"])
             for policy, decision in decisions.items()}
    union = tuple(dict.fromkeys((*pools["B"], *pools["G0"])))
    lookup = {point: index for index, point in enumerate(union)}
    subset = {policy: np.asarray([lookup[point] for point in pool], dtype=int)
              for policy, pool in pools.items()}
    x_union = np.asarray([domain.normalize(point) for point in union])
    objective_predictions = [model.predict(x_union) for model in objectives]
    objective_means = np.column_stack([row["mean"] for row in objective_predictions])
    risk_predictions = {policy: risk.predict(x_union, covariance=True)
                        for policy, risk in risks.items()}
    y_selection = _draw_objectives(objective_predictions,
                                   SEEDS["selection_objectives"], SELECTION_PATHS)
    y_evaluation = _draw_objectives(objective_predictions,
                                    SEEDS["evaluation_objectives"], EVALUATION_PATHS)
    p_selection = {policy: _draw_risk(prediction, SEEDS["selection_risk"],
                                     SELECTION_PATHS)
                   for policy, prediction in risk_predictions.items()}
    p_evaluation = {policy: _draw_risk(prediction, SEEDS["evaluation_risk"],
                                      EVALUATION_PATHS)
                    for policy, prediction in risk_predictions.items()}
    cutoff = validation_cutoff(N_VALIDATION, ALPHA, DELTA, K)
    cells = {}
    for pool_name, indices in subset.items():
        x_pool, y_pool, y_eval = (objective_means[indices],
                                  y_selection[:, indices], y_evaluation[:, indices])
        mean_rectangle = np.all(x_pool < REFERENCE, axis=1)
        for risk_name, prediction in risk_predictions.items():
            mean_h, variance = (prediction["latent_mean"][indices],
                                prediction["latent_variance"][indices])
            p_bar = prediction["probability"][indices]
            posterior_safe = np.where(
                variance > 0,
                ndtr((ndtri(ALPHA) - mean_h)/np.sqrt(np.maximum(variance, 1e-300))),
                (mean_h <= ndtri(ALPHA)).astype(float))
            marginal_retention = _posterior_validation_retention(
                mean_h, variance, ALPHA, cutoff, N_VALIDATION)
            plug_in_set = _model_terminal_set(x_pool, marginal_retention,
                                               REFERENCE, K)
            plug_in_utility = expected_hypervolume_2d(
                x_pool[np.asarray(plug_in_set, dtype=int)][None, :, :],
                marginal_retention[np.asarray(plug_in_set, dtype=int)][None, :],
                REFERENCE)
            p_pool, p_eval = (p_selection[risk_name][:, indices],
                              p_evaluation[risk_name][:, indices])
            rectangle = np.all(y_pool < REFERENCE, axis=2)
            retention = (p_pool <= ALPHA) * binom.cdf(cutoff, N_VALIDATION, p_pool)
            support = rectangle & (retention > 0)
            chosen = greedy_terminal_selection_active(
                y_pool, p_pool, REFERENCE, max_selected=K,
                n_validation=N_VALIDATION, alpha=ALPHA, delta=DELTA)
            chosen_indices = [int(index) for index in chosen.indices]
            independent_paths = _fixed_set_paths(y_eval, p_eval, chosen_indices, cutoff)
            cells[f"{pool_name}_pool__{risk_name}_risk"] = {
                "pool_size": len(indices),
                "minimum_tail_coordinate_sum": min(sum(point[1:]) for point in pools[pool_name]),
                "mean_objective_inside_reference": int(mean_rectangle.sum()),
                "minimum_predicted_second_objective": float(x_pool[:, 1].min()),
                "predictive_p_le_alpha": int(np.count_nonzero(p_bar <= ALPHA)),
                "posterior_safe_probability_ge_95pct": int(np.count_nonzero(posterior_safe >= .95)),
                "mean_rectangle_and_marginal_retention": int(np.count_nonzero(
                    mean_rectangle & (marginal_retention > 0))),
                "plug_in_set_size": len(plug_in_set),
                "plug_in_marginal_retention_utility": plug_in_utility,
                "selection_paths_with_any_objective_rectangle": int(rectangle.any(axis=1).sum()),
                "selection_paths_with_any_risk_le_alpha": int((p_pool <= ALPHA).any(axis=1).sum()),
                "selection_paths_with_joint_support": int(support.any(axis=1).sum()),
                "candidate_count_with_joint_path_support": int(support.any(axis=0).sum()),
                "selected_set_size": len(chosen_indices),
                "selected_designs": [list(pools[pool_name][index]) for index in chosen_indices],
                "selection_utility": float(_fixed_set_paths(
                    y_pool, p_pool, chosen_indices, cutoff).mean()),
                "independent_fixed_set_utility": float(independent_paths.mean()),
                "independent_fixed_set_mcse": float(
                    independent_paths.std(ddof=1)/np.sqrt(EVALUATION_PATHS)),
            }
    return {"problem": PROBLEM, "arm_seed": ARM_SEED, "response_stream": STREAM,
            "shared_training_responses": 128, "new_physical_calls": 0,
            "candidate_union_size": len(union),
            "candidate_pool_overlap": len(set(pools["B"]) & set(pools["G0"])),
            "settings": {"reference": REFERENCE, "alpha": ALPHA, "delta": DELTA,
                         "K": K, "n_validation": N_VALIDATION,
                         "selection_paths": SELECTION_PATHS,
                         "evaluation_paths": EVALUATION_PATHS, "cutoff": cutoff,
                         "seeds": SEEDS},
            "cells": cells}, pools


def posthoc_truth(pools):
    """Evaluator-only pool audit after all six adaptive arms are finished."""
    benchmark = TanStressBenchmark(PROBLEM, "heteroscedastic_gaussian")
    result = {}
    for name, pool in pools.items():
        relevant = [point for point in pool
                    if (benchmark.violation_probability(point) <= ALPHA
                        and all(value < limit for value, limit in
                                zip(benchmark.mean_response(point)[:2], REFERENCE)))]
        result[name] = {"true_safe_inside_reference_count": len(relevant),
                        "true_safe_inside_reference_designs": [list(point) for point in relevant]}
    return result


def run(arm=ARM):
    result, pools = model_cells(arm)
    result["posthoc_truth_by_pool"] = posthoc_truth(pools)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", type=Path, default=ARM)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    result = run(args.arm)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, ensure_ascii=False, indent=2, default=_json)
        out.write("\n")
    print(json.dumps({"cells": {key: {
        "joint_support_paths": row["selection_paths_with_joint_support"],
        "independent_utility": row["independent_fixed_set_utility"]}
        for key, row in result["cells"].items()},
        "posthoc_truth": result["posthoc_truth_by_pool"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
