"""Three numerical arms on one saved state; production selection stays unchanged."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .conditional_knowledge_gradient import conditional_path_kg
from .diagnose_knowledge_gradient import choose_actions
from .fixed_search import write_json
from .incumbent_policy import augment_with_incumbent
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .profile_saved_sequential_kg import prepare_saved_acquisition, read
from .terminal import greedy_terminal_selection, greedy_terminal_selection_active


def _clone(rng):
    result = np.random.default_rng()
    result.bit_generator.state = deepcopy(rng.bit_generator.state)
    return result


def compare_arms(left, right):
    before, after = left["selection"], right["selection"]
    differences, greedy_mismatches, actual_mismatches, flag_mismatches = [], 0, 0, 0
    maximum_value_difference = 0.
    for old, new in zip(before["actions"], after["actions"]):
        assert old["action_index"] == new["action_index"]
        for fantasy, observations in enumerate(old["branch_greedy_indices"]):
            for branch, indices in enumerate(observations):
                if indices is None:
                    continue
                changed_g = indices != new["branch_greedy_indices"][fantasy][branch]
                changed_a = old["branch_selected_indices"][fantasy][branch] != new["branch_selected_indices"][fantasy][branch]
                changed_flag = old["branch_used_incumbent"][fantasy][branch] != new["branch_used_incumbent"][fantasy][branch]
                greedy_mismatches += changed_g
                actual_mismatches += changed_a
                flag_mismatches += changed_flag
                maximum_value_difference = max(maximum_value_difference, abs(
                    old["branch_greedy_utilities"][fantasy][branch] - new["branch_greedy_utilities"][fantasy][branch]))
                if changed_g or changed_a or changed_flag:
                    differences.append({
                        "action_index": old["action_index"], "fantasy_index": fantasy, "branch": branch,
                        "old_greedy": indices, "new_greedy": new["branch_greedy_indices"][fantasy][branch],
                        "old_actual": old["branch_selected_indices"][fantasy][branch],
                        "new_actual": new["branch_selected_indices"][fantasy][branch],
                        "old_used_incumbent": old["branch_used_incumbent"][fantasy][branch],
                        "new_used_incumbent": new["branch_used_incumbent"][fantasy][branch],
                        "old_greedy_value": old["branch_greedy_utilities"][fantasy][branch],
                        "new_greedy_value": new["branch_greedy_utilities"][fantasy][branch],
                        "old_incumbent_value": old["incumbent_branch_utilities"][fantasy][branch],
                        "new_incumbent_value": new["incumbent_branch_utilities"][fantasy][branch]})
    old_e, new_e = left["evaluation"]["prefixes"][0], right["evaluation"]["prefixes"][0]
    old_rows = {row["action_index"]: row for row in old_e["actions_ranked"]}
    fields = ("kg", "kg_standard_error", "kg_conditional_outer_mcse", "paired_gain",
              "paired_gain_standard_error", "paired_gain_conditional_outer_mcse")
    errors = {field: max(abs(row[field] - old_rows[row["action_index"]][field])
                        for row in new_e["actions_ranked"]) for field in fields}
    return {
        "baseline_indices_identical": before["baseline_indices"] == after["baseline_indices"],
        "baseline_utility_difference": after["baseline_utility"] - before["baseline_utility"],
        "greedy_branch_index_mismatches": greedy_mismatches,
        "actual_branch_index_mismatches": actual_mismatches,
        "incumbent_flag_mismatches": flag_mismatches,
        "maximum_branch_greedy_value_difference": maximum_value_difference,
        "branch_differences": differences, "evaluation_maximum_absolute_differences": errors,
        "all_six_evaluation_fields_exact": all(value == 0. for value in errors.values()),
        "rankings_identical": all(old_e["rankings"][metric]["action_indices"]
                                  == new_e["rankings"][metric]["action_indices"]
                                  for metric in ("raw", "paired_gain")),
        "paired_winner_identical": old_e["rankings"]["paired_gain"]["leading_action"]
                                    == new_e["rankings"]["paired_gain"]["leading_action"],
    }


def diagnose(source, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    state = prepare_saved_acquisition(source)
    config, proposal = state["config"], state["proposal"]
    x = proposal.normalized
    predictions = [model.predict(x) for model in state["objectives"]]
    probability = state["risk"].predict(x, covariance=True)
    means = np.column_stack([row["mean"] for row in predictions])
    actions = choose_actions(x, means, probability["probability"],
                             np.asarray([point in set(state["designs"]) for point in proposal.pool_designs]),
                             alpha=state["protocol"]["alpha"])
    parameters = dict(objective_means=means,
                      objective_covariances=np.stack([row["covariance"] for row in predictions]),
                      noise_variances=np.column_stack([row["noise_variance"] for row in predictions]),
                      risk_mean=probability["latent_mean"], risk_covariance=probability["covariance"],
                      action_indices=np.asarray([row["action_index"] for row in actions]),
                      reference=state["protocol"]["reference"])
    settings = dict(max_selected=config.max_selected, n_validation=config.validation_replications,
                    alpha=state["protocol"]["alpha"], delta=config.delta)
    labels = {row["action_index"]: row["type"] for row in actions}
    arms = {}
    for label, scoring, selector in (("A", "trajectory", greedy_terminal_selection),
                                      ("B", "explicit", greedy_terminal_selection),
                                      ("C", "explicit", greedy_terminal_selection_active)):
        started = perf_counter()
        selected = conditional_path_kg(
            **parameters, rng=_clone(state["rngs"]["selection"]),
            fantasy_rng=_clone(state["rngs"]["fantasy"]),
            n_paths=config.selection_paths, n_fantasies=config.fantasies,
            set_scoring=scoring, terminal_selector=selector, **settings)
        for row in selected["actions"]:
            row["type"] = labels[row["action_index"]]
        selected = augment_with_incumbent(selected)
        saved = {**{key: value for key, value in selected.items() if key != "actions"},
                 "actions_ranked": selected["actions"]}
        evaluation = evaluate_policy_prefixes(
            **parameters, saved_calculation=saved, rng=_clone(state["rngs"]["evaluation"]),
            prefixes=(config.fantasies,), n_paths=config.evaluation_paths, **settings)
        arms[label] = {"selection": selected, "evaluation": evaluation,
                       "total_seconds": perf_counter() - started}
        write_json(output / f"arm_{label}.json", arms[label])
        print(json.dumps({"arm": label, "seconds": arms[label]["total_seconds"],
                          "incumbent_replacements": selected["incumbent_replacements"],
                          "rankings": evaluation["prefixes"][0]["rankings"]}), flush=True)
    reference = read(Path("outputs/tan_kg_active_reference_20260926_01.json"))
    original = {row["action_index"]: row for row in reference["scores"]["actions"]}
    original_fields = ("kg", "kg_standard_error", "paired_gain", "paired_gain_standard_error",
                       "paired_gain_conditional_outer_mcse")
    exact_reference = all(row[field] == original[row["action_index"]][field]
                          for row in arms["A"]["evaluation"]["prefixes"][0]["actions_ranked"]
                          for field in original_fields)
    comparisons = {"A_to_B": compare_arms(arms["A"], arms["B"]),
                   "B_to_C": compare_arms(arms["B"], arms["C"])}
    summary = {
        "source": str(source), "saved_calls": state["checkpoint"]["completed"],
        "pool_size": len(proposal.pool_designs), "actions": actions,
        "selection_paths": config.selection_paths, "fantasies": config.fantasies,
        "evaluation_paths": config.evaluation_paths, "new_physical_calls": 0,
        "arm_A_reproduces_saved_reference_exactly": exact_reference,
        "comparisons": comparisons,
        "seconds": {label: {"selection": result["selection"]["total_seconds"],
                             "evaluation": result["evaluation"]["total_seconds"],
                             "total": result["total_seconds"]} for label, result in arms.items()},
        "action133": {label: next(row for row in result["evaluation"]["prefixes"][0]["actions_ranked"]
                                   if row["action_index"] == 133) for label, result in arms.items()},
        "interpretation": "One same-state numerical comparison, with identical random streams. B changes set scoring relative to A; C only reduces exact-zero candidates relative to B. Defaults remain A. Negative independent gains are retained; no physical optimization claim or automatic production adoption.",
    }
    write_json(output / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    diagnose(args.source, args.output)
