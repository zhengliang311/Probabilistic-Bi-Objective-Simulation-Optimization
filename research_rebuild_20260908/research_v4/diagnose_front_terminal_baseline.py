"""Fixed440 posterior terminal-set and candidate valuation; no simulator/truth."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr

from .conditional_knowledge_gradient import _draw_paths, explicit_set_utility
from .diagnose_knowledge_gradient import choose_actions
from .discrete import DiscreteDomain
from .fixed_search import write_json
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .terminal import greedy_terminal_selection_active


def diagnose(source, sweep_file, output):
    started = perf_counter()
    source, sweep_file, output = map(Path, (source, sweep_file, output))
    if output.exists():
        raise FileExistsError(output)
    state = prepare_saved_acquisition(source, expected_calls=257)
    sweep = json.loads(sweep_file.read_text(encoding="utf-8"))
    config, protocol = state["config"], state["protocol"]
    if sweep["first_coordinate_top"] != 5 or config.kg_numeric_rule != "explicit_active":
        raise ValueError("requires fixed440 top-five explicit-active diagnostic")
    old_pool = tuple(state["proposal"].pool_designs)
    new = tuple(tuple(row["design"]) for row in sweep["candidate_rows"])
    pool = old_pool + new
    if len(pool) != 440:
        raise ValueError("saved candidate pool size differs")
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    x = np.asarray([domain.normalize(point) for point in pool])
    objectives = [model.predict(x) for model in state["objectives"]]
    risk = state["risk"].predict(x, covariance=True)
    means = np.column_stack([row["mean"] for row in objectives])
    observed = set(state["designs"])
    actions = choose_actions(x, means, risk["probability"],
                             np.asarray([point in observed for point in pool]),
                             alpha=protocol["alpha"])
    new_actions = [row["action_index"] for row in actions if row["type"] == "new"]
    target_indices = [pool.index((first, 0, 0, 0, 0)) for first in (89, 90)]
    rng = np.random.default_rng()
    rng.bit_generator.state = deepcopy(state["checkpoint"]["rng_states"]["selection"])
    paths = np.stack([_draw_paths(row["mean"], row["covariance"], rng,
                                   config.selection_paths) for row in objectives], axis=2)
    risk_paths = ndtr(_draw_paths(risk["latent_mean"], risk["covariance"], rng,
                                 config.selection_paths))
    selection = greedy_terminal_selection_active(
        paths, risk_paths, protocol["reference"], max_selected=config.max_selected,
        n_validation=config.validation_replications, alpha=protocol["alpha"],
        delta=config.delta)
    baseline = tuple(int(index) for index in selection.indices)

    def utility(indices):
        return explicit_set_utility(paths, risk_paths, indices, protocol["reference"],
                                    selection.cutoff, config.validation_replications,
                                    protocol["alpha"])

    baseline_utility = utility(baseline)
    comparison = []
    for index in target_indices + new_actions:
        replacements = ([] if index in baseline else [
            utility([candidate for candidate in baseline if candidate != drop] + [index])
            for drop in baseline])
        comparison.append({
            "index": index, "design": list(pool[index]),
            "target": index in target_indices, "in_new_shortlist": index in new_actions,
            "in_baseline_set": index in baseline,
            "predicted_objective_mean": means[index].tolist(),
            "predicted_risk_mean": float(risk["probability"][index]),
            "single_point_expected_retained_hv": utility([index]),
            "best_k8_replacement_gain": (max(replacements) - baseline_utility
                                         if replacements else 0.),
            "best_replaced_design": (list(pool[baseline[int(np.argmax(replacements))]])
                                     if replacements else None),
        })
    by_single = sorted(comparison, key=lambda row: -row["single_point_expected_retained_hv"])
    by_replace = sorted(comparison, key=lambda row: -row["best_k8_replacement_gain"])
    single_rank = {row["index"]: rank for rank, row in enumerate(by_single, start=1)}
    replace_rank = {row["index"]: rank for rank, row in enumerate(by_replace, start=1)}
    for row in comparison:
        row["single_point_rank_among_10"] = single_rank[row["index"]]
        row["replacement_rank_among_10"] = replace_rank[row["index"]]
    result = {
        "source": str(source), "sweep_source": str(sweep_file), "saved_calls": 257,
        "new_physical_calls": 0, "pool_size": len(pool),
        "selection_paths": config.selection_paths, "terminal_numeric_rule": config.kg_numeric_rule,
        "baseline_indices": list(baseline),
        "baseline_set": [{"index": index, "design": list(pool[index]),
                          "observed": pool[index] in observed} for index in baseline],
        "baseline_explicit_utility": baseline_utility,
        "validation_cutoff": selection.cutoff,
        "comparison": comparison,
        "total_seconds": perf_counter() - started,
        "method": "Cloned saved selection RNG; same S128 joint objective/risk paths and explicit-active K8 selector as KG baseline. Individual scores use model-only expected retained HV; best replacement holds K=8 and the baseline paths fixed. Analytic benchmark truth and physical simulator are never accessed.",
    }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("sweep_file", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = diagnose(args.source, args.sweep_file, args.output)
    print({key: result[key] for key in ("pool_size", "baseline_set", "baseline_explicit_utility",
          "validation_cutoff", "comparison", "total_seconds")})


if __name__ == "__main__":
    main()
