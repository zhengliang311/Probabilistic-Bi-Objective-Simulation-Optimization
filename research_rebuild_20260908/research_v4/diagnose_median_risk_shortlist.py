"""Zero-response KG comparison for two risk summaries on one saved pool."""

import argparse
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr

from .candidates import CandidateProposal, _best_index, draw_joint
from .conditional_knowledge_gradient import conditional_path_kg
from .diagnose_knowledge_gradient import choose_actions
from .diagnose_two_hop_candidates import diagnose as prepare_two_hop
from .discrete import DiscreteDomain
from .fixed_search import _arrays, write_json
from .incumbent_policy import augment_with_incumbent
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .sequential_kg_search import _choose_scored_action
from .terminal import greedy_terminal_selection_active


def _fallback_proposal(pool, x, state, rng_state):
    """Reapply the unchanged four-path scalarization to the matched new pool."""
    protocol, config = state["protocol"], state["config"]
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    _, _, _, observed_means, _, _ = _arrays(state["statistics"], domain)
    span = np.ptp(observed_means, axis=0)
    scale = np.where(span > 1e-12, span, 1.)
    first_weights = np.linspace(.05, .95, 9)
    weights = np.column_stack((first_weights, 1. - first_weights))
    rng = np.random.default_rng()
    rng.bit_generator.state = deepcopy(rng_state)
    objective_paths = np.stack([
        draw_joint(model, x, rng, config.search_paths)
        for model in state["objectives"]], axis=-1)
    risk_paths = ndtr(draw_joint(state["risk"], x, rng, config.search_paths, risk=True))
    observed = set(state["designs"])
    new_indices = np.asarray([i for i, point in enumerate(pool) if point not in observed])
    winners = np.empty((config.search_paths, len(weights)), dtype=int)
    for path in range(config.search_paths):
        origin = objective_paths[path].min(axis=0)
        for j, weight in enumerate(weights):
            offset = _best_index(objective_paths[path, new_indices],
                                 risk_paths[path, new_indices], weight,
                                 origin, scale, protocol["alpha"])
            winners[path, j] = new_indices[offset]
    selected_path = int(rng.integers(config.search_paths))
    selected_weight = int(rng.integers(len(weights)))
    selected = pool[int(winners[selected_path, selected_weight])]
    return CandidateProposal(tuple(pool), x, new_indices, selected,
                             {"selected_path": selected_path,
                              "selected_weight_index": selected_weight})


def diagnose(source, output, *, expected_calls=257):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    prepared = prepare_two_hop(source, None, expected_calls=expected_calls, return_pools=True)
    state, pools = prepared["state"], prepared["pools"]
    config, protocol = state["config"], state["protocol"]
    global_end = prepared["global_end"]
    guided_limit = min(len(pool) - global_end for pool in pools.values())
    pool = tuple(pools["model_two_hop"][:global_end + guided_limit])
    target = (85, 1, 0, 4, 3)
    target_index = pool.index(target)
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    x = np.asarray([domain.normalize(point) for point in pool])
    objective_predictions = [model.predict(x) for model in state["objectives"]]
    risk_prediction = state["risk"].predict(x, covariance=True)
    objective_means = np.column_stack([row["mean"] for row in objective_predictions])
    observed = set(state["designs"])
    observed_mask = np.asarray([point in observed for point in pool])
    proposal = _fallback_proposal(pool, x, state, prepared["candidate_rng_state"])
    parameters = dict(
        objective_means=objective_means,
        objective_covariances=np.stack([row["covariance"] for row in objective_predictions]),
        noise_variances=np.column_stack([row["noise_variance"] for row in objective_predictions]),
        risk_mean=risk_prediction["latent_mean"],
        risk_covariance=risk_prediction["covariance"], reference=protocol["reference"])
    settings = dict(max_selected=config.max_selected,
                    n_validation=config.validation_replications,
                    alpha=protocol["alpha"], delta=config.delta)
    arms = {}
    for name, probabilities in (
        ("integrated_mean_risk", risk_prediction["probability"]),
        ("posterior_median_risk", ndtr(risk_prediction["latent_mean"]))):
        started = perf_counter()
        actions = choose_actions(x, objective_means, probabilities, observed_mask,
                                 alpha=protocol["alpha"])
        indices = np.asarray([row["action_index"] for row in actions])
        rngs = {}
        for role in ("selection", "fantasy", "evaluation"):
            rngs[role] = np.random.default_rng()
            rngs[role].bit_generator.state = deepcopy(
                state["checkpoint"]["rng_states"][role])
        selected = conditional_path_kg(
            **parameters, action_indices=indices,
            rng=rngs["selection"], fantasy_rng=rngs["fantasy"],
            n_paths=config.selection_paths, n_fantasies=config.fantasies,
            set_scoring="explicit", terminal_selector=greedy_terminal_selection_active,
            **settings)
        label = {row["action_index"]: row["type"] for row in actions}
        for row in selected["actions"]:
            row["type"] = label[row["action_index"]]
        selected = augment_with_incumbent(selected)
        saved = {**{key: value for key, value in selected.items() if key != "actions"},
                 "actions_ranked": selected["actions"]}
        evaluated = evaluate_policy_prefixes(
            **parameters, action_indices=indices, saved_calculation=saved,
            rng=rngs["evaluation"], prefixes=(config.fantasies,),
            n_paths=config.evaluation_paths, **settings)
        prefix = evaluated["prefixes"][0]
        kg_winner = prefix["rankings"]["paired_gain"]["leading_action"]
        winner, acquisition = _choose_scored_action(
            proposal, selected, kg_winner, config.zero_utility_fallback,
            evaluated_actions=prefix["actions_ranked"],
            all_zero_paired_fallback=config.all_zero_paired_fallback)
        rows = [{"index": row["action_index"], "type": label[row["action_index"]],
                 "design": list(pool[row["action_index"]]),
                 "paired_gain": row["paired_gain"],
                 "paired_gain_standard_error": row["paired_gain_standard_error"]}
                for row in prefix["actions_ranked"]]
        by_index = {row["index"]: row for row in rows}
        arms[name] = {
            "new_actions": [{"index": row["action_index"], "reason": row["selection_reason"]}
                            for row in actions if row["type"] == "new"],
            "repeat_actions": [{"index": row["action_index"], "reason": row["selection_reason"]}
                               for row in actions if row["type"] == "repeat"],
            "target_in_shortlist": target_index in indices,
            "kg_winner": by_index[kg_winner],
            "selected_index": winner, "selected_design": list(pool[winner]),
            "selected_acquisition": acquisition["acquisition"],
            "selected_score": by_index.get(winner),
            "target_score": by_index.get(target_index),
            "paired_ranked_indices": prefix["rankings"]["paired_gain"]["action_indices"],
            "actions": rows,
            "selection_seconds": selected["total_seconds"],
            "evaluation_seconds": evaluated["total_seconds"],
            "total_seconds": perf_counter() - started,
        }
    result = {
        "source": str(source), "saved_calls": expected_calls,
        "new_physical_calls": 0, "pool_size": len(pool),
        "new_pool_candidates": int((~observed_mask).sum()),
        "target_index": target_index, "target_design": list(target),
        "target_integrated_mean_risk": float(risk_prediction["probability"][target_index]),
        "target_posterior_median_risk":
            float(ndtr(risk_prediction["latent_mean"][target_index])),
        "arms": arms,
        "interpretation": "Only the risk summary supplied to the deterministic 8+8 shortlist differs. Fitted models, candidate pool, full latent risk posterior in KG, S128/F8/E2048 and copied integration RNG states are identical. No simulator or evaluator truth is queried.",
    }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-calls", type=int, default=257)
    args = parser.parse_args()
    result = diagnose(args.source, args.output, expected_calls=args.expected_calls)
    print({name: {key: arm[key] for key in (
        "target_in_shortlist", "kg_winner", "selected_design", "selected_acquisition",
        "target_score", "selection_seconds", "evaluation_seconds")}
        for name, arm in result["arms"].items()})


if __name__ == "__main__":
    main()
