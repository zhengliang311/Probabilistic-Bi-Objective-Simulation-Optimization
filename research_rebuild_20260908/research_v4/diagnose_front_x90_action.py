"""Append saved440 unobserved x90 as a 17th KG action; no new response."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .conditional_knowledge_gradient import conditional_path_kg
from .diagnose_knowledge_gradient import choose_actions
from .discrete import DiscreteDomain
from .fixed_search import write_json
from .incumbent_policy import augment_with_incumbent
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .terminal import greedy_terminal_selection_active


def diagnose(source, sweep_file, original_score_file, output):
    started = perf_counter()
    source, sweep_file, original_score_file, output = map(
        Path, (source, sweep_file, original_score_file, output))
    if output.exists():
        raise FileExistsError(output)
    state = prepare_saved_acquisition(source, expected_calls=257)
    sweep = json.loads(sweep_file.read_text(encoding="utf-8"))
    previous = json.loads(original_score_file.read_text(encoding="utf-8"))[
        "arms"]["augmented_posterior_mean"]
    config, protocol = state["config"], state["protocol"]
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    pool = tuple(state["proposal"].pool_designs) + tuple(
        tuple(row["design"]) for row in sweep["candidate_rows"])
    x = np.asarray([domain.normalize(point) for point in pool])
    predictions = [model.predict(x) for model in state["objectives"]]
    risk = state["risk"].predict(x, covariance=True)
    means = np.column_stack([row["mean"] for row in predictions])
    observed = set(state["designs"])
    actions = choose_actions(x, means, risk["probability"],
                             np.asarray([point in observed for point in pool]),
                             alpha=protocol["alpha"])
    first16 = [row["action_index"] for row in actions]
    x90 = pool.index((90, 0, 0, 0, 0))
    if x90 in first16 or pool[x90] in observed or len(pool) != 440:
        raise ValueError("requires saved440 unobserved x90 omitted from shortlist")
    action_indices = np.asarray(first16 + [x90])
    params = dict(
        objective_means=means,
        objective_covariances=np.stack([row["covariance"] for row in predictions]),
        noise_variances=np.column_stack([row["noise_variance"] for row in predictions]),
        risk_mean=risk["latent_mean"], risk_covariance=risk["covariance"],
        action_indices=action_indices, reference=protocol["reference"])
    settings = dict(max_selected=config.max_selected,
                    n_validation=config.validation_replications,
                    alpha=protocol["alpha"], delta=config.delta)
    rngs = {}
    for role in ("selection", "fantasy", "evaluation"):
        rngs[role] = np.random.default_rng()
        rngs[role].bit_generator.state = deepcopy(state["checkpoint"]["rng_states"][role])
    selected = conditional_path_kg(
        **params, rng=rngs["selection"], fantasy_rng=rngs["fantasy"],
        n_paths=config.selection_paths, n_fantasies=config.fantasies,
        set_scoring="explicit", terminal_selector=greedy_terminal_selection_active,
        **settings)
    for row, action in zip(selected["actions"], actions + [{"type": "new"}]):
        row["type"] = action["type"]
    selected = augment_with_incumbent(selected)
    saved = {**{key: value for key, value in selected.items() if key != "actions"},
             "actions_ranked": selected["actions"]}
    evaluated = evaluate_policy_prefixes(
        **params, saved_calculation=saved, rng=rngs["evaluation"],
        prefixes=(config.fantasies,), n_paths=config.evaluation_paths,
        include_path_samples=True, **settings)
    path_samples = evaluated.pop("_path_samples")["paired_gain"]
    prefix = evaluated["prefixes"][0]
    rows = {row["action_index"]: row for row in prefix["actions_ranked"]}
    old_rows = {row["index"]: row for row in previous["scores"]}
    for index in first16:
        for field in ("paired_gain", "paired_gain_standard_error"):
            if rows[index][field] != old_rows[index][field]:
                raise ValueError(f"first16 action {index} failed exact {field} replay")
    old_best = pool.index(tuple(previous["kg_winner"]))
    difference = path_samples[x90] - path_samples[old_best]
    ranking = prefix["rankings"]["paired_gain"]["action_indices"]
    result = {
        "source": str(source), "sweep_source": str(sweep_file),
        "original_score_source": str(original_score_file),
        "saved_calls": 257, "pool_size": len(pool), "new_physical_calls": 0,
        "selection_paths": config.selection_paths, "fantasies": config.fantasies,
        "evaluation_paths": config.evaluation_paths,
        "first16_scores_replayed_exactly": len(first16),
        "first16_action_indices": first16,
        "baseline_indices": selected["baseline_indices"],
        "baseline_utility": selected["baseline_utility"],
        "x90": {"index": x90, "design": list(pool[x90]),
                "paired_gain": rows[x90]["paired_gain"],
                "paired_gain_standard_error": rows[x90]["paired_gain_standard_error"],
                "rank": ranking.index(x90) + 1},
        "old_best": {"index": old_best, "design": list(pool[old_best]),
                     "paired_gain": rows[old_best]["paired_gain"],
                     "paired_gain_standard_error": rows[old_best]["paired_gain_standard_error"]},
        "x90_minus_old_best_paired_gain": float(difference.mean()),
        "x90_minus_old_best_paired_path_mcse": float(
            np.std(difference, ddof=1) / np.sqrt(len(difference))),
        "new_leading_design": list(pool[ranking[0]]),
        "ranked_designs": [list(pool[index]) for index in ranking],
        "selection_seconds": selected["total_seconds"],
        "evaluation_seconds": evaluated["total_seconds"],
        "total_seconds": perf_counter() - started,
        "method": "Only x90 is appended to the unchanged mean-risk 8+8 action order on the same 440-point pool. Saved objective/risk models, explicit-active S128/F8/E2048 rules and all three cloned RNG streams match the original arm. The first 16 evaluated scores are checked exactly; no benchmark truth or simulator is read.",
    }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("sweep_file", type=Path)
    parser.add_argument("original_score_file", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = diagnose(args.source, args.sweep_file, args.original_score_file, args.output)
    print({key: result[key] for key in (
        "first16_scores_replayed_exactly", "x90", "old_best",
        "x90_minus_old_best_paired_gain", "x90_minus_old_best_paired_path_mcse",
        "new_leading_design", "total_seconds")})


if __name__ == "__main__":
    main()
