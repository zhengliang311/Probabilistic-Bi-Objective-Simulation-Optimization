"""Post hoc true validation outcomes for two saved model-selected terminal sets."""

import argparse
from copy import deepcopy
from itertools import product
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr
from scipy.stats import binom

from .conditional_knowledge_gradient import _draw_paths
from .fixed_search import write_json
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .tan_benchmarks import TanBenchmark
from .terminal import (greedy_terminal_selection_active, hypervolume_2d,
                       retained_hypervolume_paths)


def _original_model_set(state):
    proposal, config, protocol = state["proposal"], state["config"], state["protocol"]
    objectives = [model.predict(proposal.normalized) for model in state["objectives"]]
    risk = state["risk"].predict(proposal.normalized, covariance=True)
    rng = np.random.default_rng()
    rng.bit_generator.state = deepcopy(state["checkpoint"]["rng_states"]["selection"])
    objective_paths = np.stack([
        _draw_paths(row["mean"], row["covariance"], rng, config.selection_paths)
        for row in objectives], axis=2)
    risk_paths = ndtr(_draw_paths(risk["latent_mean"], risk["covariance"],
                                 rng, config.selection_paths))
    selection = greedy_terminal_selection_active(
        objective_paths, risk_paths, protocol["reference"],
        max_selected=config.max_selected,
        n_validation=config.validation_replications,
        alpha=protocol["alpha"], delta=config.delta)
    return tuple(proposal.pool_designs[int(i)] for i in selection.indices), {
        "pool_size": len(proposal.pool_designs),
        "indices": selection.indices.tolist(),
        "model_cumulative_utility": float(selection.utility_trajectory[-1]),
    }


def _assess(designs, benchmark, reference, front_hv, cutoff, n_validation,
            alpha, target_ratio):
    objectives = np.asarray([benchmark.mean_response(point)[:2] for point in designs])
    risk = np.asarray([benchmark.violation_probability(point) for point in designs])
    retention = binom.cdf(cutoff, n_validation, risk)
    truly_feasible = risk <= alpha
    expected_accepted = retained_hypervolume_paths(
        objectives[None, :, :], retention[None, :], reference)[0]
    expected_truly_feasible = retained_hypervolume_paths(
        objectives[None, :, :], (retention * truly_feasible)[None, :], reference)[0]
    pass_accepted = pass_truly_feasible = 0.0
    target = target_ratio * front_hv
    for outcome in product((False, True), repeat=len(designs)):
        keep = np.asarray(outcome, dtype=bool)
        probability = np.prod(np.where(keep, retention, 1 - retention))
        if hypervolume_2d(objectives[keep], reference) >= target:
            pass_accepted += float(probability)
        if hypervolume_2d(objectives[keep & truly_feasible], reference) >= target:
            pass_truly_feasible += float(probability)
    return {
        "designs": [{
            "design": list(point), "true_mean_objectives": objectives[i].tolist(),
            "true_violation_probability": float(risk[i]),
            "true_feasible": bool(truly_feasible[i]),
            "validation_retention_probability": float(retention[i]),
        } for i, point in enumerate(designs)],
        "all_accepted_hv_ratio": hypervolume_2d(objectives, reference) / front_hv,
        "all_truly_feasible_hv_ratio":
            hypervolume_2d(objectives[truly_feasible], reference) / front_hv,
        "expected_accepted_hv_ratio": float(expected_accepted / front_hv),
        "expected_truly_feasible_accepted_hv_ratio":
            float(expected_truly_feasible / front_hv),
        "probability_accepted_hv_at_least_target": pass_accepted,
        "probability_truly_feasible_accepted_hv_at_least_target": pass_truly_feasible,
        "probability_any_true_infeasible_design_accepted":
            float(1 - np.prod(1 - retention[~truly_feasible])),
    }


def diagnose(source, fixed_baseline_file, output):
    source, fixed_baseline_file, output = map(Path, (source, fixed_baseline_file, output))
    if output.exists():
        raise FileExistsError(output)
    state = prepare_saved_acquisition(source, expected_calls=257)
    baseline = json.loads(fixed_baseline_file.read_text(encoding="utf-8"))
    config, protocol = state["config"], state["protocol"]
    if baseline["saved_calls"] != 257 or baseline["validation_cutoff"] != 13:
        raise ValueError("unexpected saved fixed-pool terminal baseline")
    benchmark = TanBenchmark("RZDT2", dimension=len(protocol["domain_levels"]))
    reference = np.asarray(protocol["reference"])
    front_hv = hypervolume_2d(
        [benchmark.mean_response(point)[:2] for point in benchmark.reference_designs()],
        reference)
    original, original_model = _original_model_set(state)
    expanded = tuple(tuple(row["design"]) for row in baseline["baseline_set"])
    settings = (benchmark, reference, front_hv, baseline["validation_cutoff"],
                config.validation_replications, protocol["alpha"], 0.9)
    result = {
        "source": str(source), "fixed_baseline_source": str(fixed_baseline_file),
        "new_physical_calls": 0, "full_true_front_hv": front_hv,
        "reference": reference.tolist(), "validation_replications":
            config.validation_replications, "cutoff": baseline["validation_cutoff"],
        "target_ratio": 0.9,
        "original_289_model_set": {**original_model, **_assess(original, *settings)},
        "expanded_440_model_set": {
            "pool_size": baseline["pool_size"],
            "indices": baseline["baseline_indices"],
            "model_explicit_utility": baseline["baseline_explicit_utility"],
            **_assess(expanded, *settings),
        },
        "method": "The two eight-design sets were selected using only saved model paths and RNG. Tan analytic truth is applied afterward. Independent BinomCDF(cutoff; n, p) retention is integrated exactly; 2**8 outcomes give pass probabilities. The accepted-set area and truly-feasible accepted-set area are reported separately.",
    }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("fixed_baseline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = diagnose(args.source, args.fixed_baseline, args.output)
    print({name: {key: row[key] for key in (
        "all_accepted_hv_ratio", "expected_accepted_hv_ratio",
        "probability_accepted_hv_at_least_target",
        "probability_any_true_infeasible_design_accepted")}
        for name, row in result.items() if name.endswith("model_set")})


if __name__ == "__main__":
    main()
