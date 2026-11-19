"""Replay one saved learning state and append its omitted incumbent action."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr

from .candidates import propose_candidates
from .conditional_knowledge_gradient import _draw_paths, conditional_path_kg
from .diagnose_knowledge_gradient import choose_actions
from .discrete import DiscreteDomain
from .fixed_search import _arrays, write_json
from .incumbent_policy import augment_with_incumbent
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .problem import Observation
from .sequential_kg_search import STREAM_ROLES, SequentialKGConfig, _update_models
from .statistics import ReplicateStatistics
from .terminal import greedy_terminal_selection


def _advance_integrations(rngs, n_points, config):
    # The two integrators draw these shared arrays once, then condition without
    # consuming more randomness. No earlier terminal solves need repeating.
    for role, size in (("selection", config.selection_paths),
                       ("evaluation", config.evaluation_paths)):
        for _ in range(3):
            rngs[role].standard_normal((size, n_points))
        rngs[role].standard_normal((size, 2))
        rngs[role].standard_normal(size)
        rngs[role].random(size)
    rngs["fantasy"].standard_normal((config.fantasies, 2))


def diagnose(source, output, *, target_calls=137):
    started = perf_counter()
    source, output = Path(source), Path(output)
    protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    events = [json.loads(line) for line in (source / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    config = SequentialKGConfig(**protocol["config"])
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    response_rows = [row for row in events if row["event"] == "responses"
                     and row["completed"] <= target_calls]
    scores = {row["calls"]: row for row in events if row["event"] == "action_scores"}
    candidates = {row["calls"]: row for row in events if row["event"] == "candidate"}
    first_positive = next(call for call, row in scores.items()
                          if row["zero_utility_evidence"]["baseline_utility"] > 0.)
    if target_calls != first_positive:
        raise ValueError("this diagnostic uses the first saved positive-baseline state")
    rngs = {name: np.random.default_rng(child) for name, child in
            zip(STREAM_ROLES, np.random.SeedSequence(protocol["seed"]).spawn(len(STREAM_ROLES)))}
    stats = ReplicateStatistics()

    def add(row):
        for first, second, constraint in row["values"]:
            stats.update(Observation(tuple(row["design"]), (first, second), constraint))

    for row in response_rows[:config.initialization_calls]:
        add(row)
    models, _ = _update_models(stats, domain, config, stats.n_observations)
    for call in range(config.initialization_calls, target_calls + 1):
        designs, x, counts, means, sse, violations = _arrays(stats, domain)
        objectives, risk = models
        proposal = propose_candidates(
            domain, designs, means, violations / counts, objectives, risk, rngs["candidate"],
            alpha=protocol["alpha"], n_global=config.global_proposals,
            n_guided=config.guided_proposals, archive_cap=config.archive_cap,
            n_paths=config.search_paths, origin_rule="sample_min", weight_rule="standard")
        for field in ("pool_size", "selected_pool_index"):
            if proposal.diagnostics[field] != candidates[call][field]:
                raise ValueError(f"candidate replay diverged at call {call}: {field}")
        if call == target_calls:
            break
        _advance_integrations(rngs, len(proposal.pool_designs), config)
        add(response_rows[call])
        models, _ = _update_models(stats, domain, config, stats.n_observations, models)

    predictions = [model.predict(proposal.normalized) for model in objectives]
    probability = risk.predict(proposal.normalized, covariance=True)
    means = np.column_stack([row["mean"] for row in predictions])
    actions = choose_actions(proposal.normalized, means, probability["probability"],
                             np.asarray([point in stats.by_design for point in proposal.pool_designs]),
                             alpha=protocol["alpha"])
    old_indices = [row["action_index"] for row in actions]
    if set(old_indices) != {row["action_index"] for row in scores[target_calls]["actions"]}:
        raise ValueError("reconstructed original action shortlist differs")
    settings = dict(max_selected=config.max_selected, n_validation=config.validation_replications,
                    alpha=protocol["alpha"], delta=config.delta)
    baseline_rng = deepcopy(rngs["selection"])
    base_objectives = np.stack([_draw_paths(row["mean"], row["covariance"], baseline_rng,
                                           config.selection_paths) for row in predictions], axis=2)
    base_risk = _draw_paths(probability["latent_mean"], probability["covariance"],
                            baseline_rng, config.selection_paths)
    baseline = greedy_terminal_selection(base_objectives, ndtr(base_risk), protocol["reference"], **settings)
    additions = [int(index) for index in baseline.indices if int(index) not in old_indices]
    if len(baseline.indices) != 1 or len(additions) != 1:
        raise ValueError("the first positive baseline must supply one omitted incumbent action")
    added = additions[0]
    actions.append({"action_index": added, "type": "new", "selection_reason": "saved_state_incumbent"})
    parameters = dict(objective_means=means,
                      objective_covariances=np.stack([row["covariance"] for row in predictions]),
                      noise_variances=np.column_stack([row["noise_variance"] for row in predictions]),
                      risk_mean=probability["latent_mean"], risk_covariance=probability["covariance"],
                      action_indices=np.asarray(old_indices + additions), reference=protocol["reference"])
    reconstructed_seconds = perf_counter() - started
    selected = conditional_path_kg(
        **parameters, rng=rngs["selection"], fantasy_rng=rngs["fantasy"],
        n_paths=config.selection_paths, n_fantasies=config.fantasies, **settings)
    for row, action in zip(selected["actions"], actions):
        row["type"] = action["type"]
    selected = augment_with_incumbent(selected)
    saved = {**{key: value for key, value in selected.items() if key != "actions"},
             "actions_ranked": selected["actions"]}
    evaluated = evaluate_policy_prefixes(
        **parameters, saved_calculation=saved, rng=rngs["evaluation"],
        prefixes=(config.fantasies,), n_paths=config.evaluation_paths,
        include_path_samples=True, **settings)
    path_samples = evaluated.pop("_path_samples")
    prefix = evaluated["prefixes"][0]
    by_index = {row["action_index"]: row for row in prefix["actions_ranked"]}
    fields = ("kg", "kg_standard_error", "paired_gain", "paired_gain_standard_error",
              "paired_gain_conditional_outer_mcse")
    for old in scores[target_calls]["actions"]:
        current = by_index[old["action_index"]]
        for field in fields:
            if current[field] != old[field]:
                raise ValueError(f"original action {old['action_index']} did not replay exactly: {field}")
    if selected["baseline_utility"] != scores[target_calls]["zero_utility_evidence"]["baseline_utility"]:
        raise ValueError("original selection baseline did not replay exactly")
    compact = [{"action_index": index, "design": proposal.pool_designs[index],
                "type": by_index[index]["type"], **{field: by_index[index][field] for field in fields}}
               for index in old_indices + additions]
    added_row = next(row for row in compact if row["action_index"] == added)
    old_best = scores[target_calls]["rankings"]["paired_gain"]["leading_action"]
    difference = path_samples["paired_gain"][added] - path_samples["paired_gain"][old_best]
    result = {
        "source": str(source), "source_calls": target_calls, "new_physical_calls": 0,
        "selection_paths": config.selection_paths, "fantasies": config.fantasies,
        "evaluation_paths": config.evaluation_paths, "original_action_indices": old_indices,
        "added_action": added_row,
        "added_paired_gain_rank": prefix["rankings"]["paired_gain"]["action_indices"].index(added) + 1,
        "comparison_to_original_best": {
            "original_action_index": old_best, "original_design": proposal.pool_designs[old_best],
            "paired_gain_difference": float(difference.mean()),
            "paired_path_mcse": float(np.std(difference, ddof=1) / np.sqrt(len(difference))),
        },
        "old_actions_reproduced_exactly": len(old_indices), "exactly_checked_fields": fields,
        "selection_baseline_utility": selected["baseline_utility"],
        "independent_baseline_utility": evaluated["baseline_utility"],
        "baseline_designs": [proposal.pool_designs[index] for index in selected["baseline_indices"]],
        "actions": compact, "rankings": prefix["rankings"],
        "reconstruction_seconds": reconstructed_seconds, "selection_seconds": selected["total_seconds"],
        "evaluation_seconds": evaluated["total_seconds"], "total_seconds": perf_counter() - started,
        "interpretation": "One appended incumbent action in the same historical state and shared integration streams. Truth is not read. MCSE is conditional on the saved state and finite integration; this is not an independent optimization run.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = diagnose(args.source, args.output)
    print(json.dumps({key: result[key] for key in (
        "source_calls", "new_physical_calls", "old_actions_reproduced_exactly", "added_action",
        "added_paired_gain_rank", "comparison_to_original_best", "total_seconds")}), flush=True)


if __name__ == "__main__":
    main()
