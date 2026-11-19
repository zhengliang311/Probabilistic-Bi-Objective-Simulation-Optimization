"""Score saved257 original and model-only augmented pools without new responses."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr

from .candidates import CandidateProposal
from .conditional_knowledge_gradient import conditional_path_kg
from .diagnose_knowledge_gradient import choose_actions
from .discrete import DiscreteDomain
from .fixed_search import write_json
from .incumbent_policy import augment_with_incumbent
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .sequential_kg_search import _choose_scored_action
from .terminal import greedy_terminal_selection_active


def diagnose(source, sweep_file, output, *, augmented_mean_only=False):
    source, sweep_file, output = map(Path, (source, sweep_file, output))
    if output.exists():
        raise FileExistsError(output)
    sweep = json.loads(sweep_file.read_text(encoding="utf-8"))
    state = prepare_saved_acquisition(source, expected_calls=257)
    config, protocol = state["config"], state["protocol"]
    if config.kg_numeric_rule != "explicit_active" or sweep["saved_calls"] != 257:
        raise ValueError("diagnostic requires the same saved257 explicit-active state")
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    original = tuple(state["proposal"].pool_designs)
    # Only the design field of the previously fixed model-only sweep is used.
    added = tuple(tuple(row["design"]) for row in sweep["candidate_rows"])
    if len(set(added)) != len(added) or any(point in original for point in added):
        raise ValueError("candidate list differs from saved model-only sweep")
    pools = {"original": original, "augmented": original + added}
    observed = set(state["designs"])
    result = {
        "source": str(source), "sweep_source": str(sweep_file),
        "saved_calls": 257, "new_physical_calls": 0,
        "method": "Same fitted models, explicit-active KG S128/F8/E2048, and cloned selection/fantasy/evaluation RNG states in each arm. Only fixed model-only candidates and posterior mean versus median risk in deterministic 8+8 shortlist vary. Analytic truth is never used in selection or scoring.",
        "arms": {},
    }
    for pool_name, pool in pools.items():
        if augmented_mean_only and pool_name != "augmented":
            continue
        x = np.asarray([domain.normalize(point) for point in pool])
        objective_predictions = [model.predict(x) for model in state["objectives"]]
        risk_prediction = state["risk"].predict(x, covariance=True)
        objective_means = np.column_stack([row["mean"] for row in objective_predictions])
        params = dict(
            objective_means=objective_means,
            objective_covariances=np.stack([row["covariance"] for row in objective_predictions]),
            noise_variances=np.column_stack([row["noise_variance"] for row in objective_predictions]),
            risk_mean=risk_prediction["latent_mean"],
            risk_covariance=risk_prediction["covariance"],
            reference=protocol["reference"],
        )
        settings = dict(max_selected=config.max_selected,
                        n_validation=config.validation_replications,
                        alpha=protocol["alpha"], delta=config.delta)
        observed_mask = np.asarray([point in observed for point in pool])
        proposal = CandidateProposal(pool, x, np.flatnonzero(~observed_mask),
                                     state["proposal"].selected_design, {})
        for risk_rule, short_risk in (
                ("posterior_mean", risk_prediction["probability"]),
                ("posterior_median", ndtr(risk_prediction["latent_mean"]))):
            if augmented_mean_only and risk_rule != "posterior_mean":
                continue
            started = perf_counter()
            actions = choose_actions(x, objective_means, short_risk, observed_mask,
                                     alpha=protocol["alpha"])
            indices = np.asarray([row["action_index"] for row in actions])
            rngs = {}
            for role in ("selection", "fantasy", "evaluation"):
                rngs[role] = np.random.default_rng()
                rngs[role].bit_generator.state = deepcopy(state["checkpoint"]["rng_states"][role])
            selected = conditional_path_kg(
                **params, action_indices=indices, rng=rngs["selection"],
                fantasy_rng=rngs["fantasy"], n_paths=config.selection_paths,
                n_fantasies=config.fantasies, set_scoring="explicit",
                terminal_selector=greedy_terminal_selection_active, **settings)
            types = {row["action_index"]: row["type"] for row in actions}
            for row in selected["actions"]:
                row["type"] = types[row["action_index"]]
            selected = augment_with_incumbent(selected)
            saved = {**{key: value for key, value in selected.items() if key != "actions"},
                     "actions_ranked": selected["actions"]}
            evaluated = evaluate_policy_prefixes(
                **params, action_indices=indices, saved_calculation=saved,
                rng=rngs["evaluation"], prefixes=(config.fantasies,),
                n_paths=config.evaluation_paths, **settings)
            prefix = evaluated["prefixes"][0]
            winner_index = prefix["rankings"]["paired_gain"]["leading_action"]
            chosen_index, acquisition = _choose_scored_action(
                proposal, selected, winner_index, config.zero_utility_fallback,
                evaluated_actions=prefix["actions_ranked"],
                all_zero_paired_fallback=config.all_zero_paired_fallback)
            scores = [{"index": row["action_index"], "design": list(pool[row["action_index"]]),
                       "type": types[row["action_index"]],
                       "added_by_sweep": row["action_index"] >= len(original),
                       "paired_gain": row["paired_gain"],
                       "paired_gain_standard_error": row["paired_gain_standard_error"]}
                      for row in prefix["actions_ranked"]]
            result["arms"][f"{pool_name}_{risk_rule}"] = {
                "pool_size": len(pool),
                "shortlist": [{"index": row["action_index"], "design": list(pool[row["action_index"]]),
                               "type": row["type"], "reason": row["selection_reason"]}
                              for row in actions],
                "paired_ranked_indices": prefix["rankings"]["paired_gain"]["action_indices"],
                "kg_winner": list(pool[winner_index]),
                "selected_design": list(pool[chosen_index]),
                "selected_acquisition": acquisition["acquisition"],
                "all_zero_paired_gains": acquisition["all_zero_paired_evidence"]["all_paired_gains_exactly_zero"],
                "scores": scores,
                "selection_seconds": selected["total_seconds"],
                "evaluation_seconds": evaluated["total_seconds"],
                "total_seconds": perf_counter() - started,
            }
            write_json(output, result)
            print(pool_name, risk_rule, result["arms"][f"{pool_name}_{risk_rule}"]["kg_winner"],
                  result["arms"][f"{pool_name}_{risk_rule}"]["total_seconds"], flush=True)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("sweep_file", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--augmented-mean-only", action="store_true")
    args = parser.parse_args()
    diagnose(args.source, args.sweep_file, args.output,
             augmented_mean_only=args.augmented_mean_only)


if __name__ == "__main__":
    main()
