"""Post hoc pool/shortlist coverage at one saved RZDT2 learning state."""

import argparse
from copy import deepcopy
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from .conditional_knowledge_gradient import _draw_paths, explicit_set_utility
from .diagnose_knowledge_gradient import choose_actions
from .fixed_search import write_json
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .tan_benchmarks import TanBenchmark
from .terminal import greedy_terminal_selection_active, hypervolume_2d


def diagnose(source, output, *, expected_calls=257):
    state = prepare_saved_acquisition(source, expected_calls=expected_calls)
    protocol, config, proposal = state["protocol"], state["config"], state["proposal"]
    if protocol["metadata"].get("problem") != "RZDT2" or config.kg_numeric_rule != "explicit_active":
        raise ValueError("this post hoc diagnostic targets the RZDT2 explicit-active run")
    reference, alpha = protocol["reference"], protocol["alpha"]
    benchmark = TanBenchmark("RZDT2", dimension=len(protocol["domain_levels"]))
    observed = set(state["designs"])
    pool = proposal.pool_designs
    retained = proposal.diagnostics["archive_retained"]
    global_end = retained + proposal.diagnostics["global_new"]
    if global_end + proposal.diagnostics["guided_new"] != len(pool):
        raise ValueError("candidate source accounting differs from the rebuilt pool")

    def truth(point):
        return benchmark.mean_response(point)[:2], benchmark.violation_probability(point)

    archive_points = [truth(point)[0] for point in observed if truth(point)[1] <= alpha]
    archive_hv = hypervolume_2d(archive_points, reference)
    front_hv = hypervolume_2d([benchmark.mean_response(point)[:2]
                               for point in benchmark.reference_designs()], reference)
    if front_hv <= 0:
        raise ValueError("the declared reference has no feasible Tan front area")

    predictions = [model.predict(proposal.normalized) for model in state["objectives"]]
    risk_prediction = state["risk"].predict(proposal.normalized, covariance=True)
    means = np.column_stack([row["mean"] for row in predictions])
    probabilities = risk_prediction["probability"]
    actions = choose_actions(proposal.normalized, means, probabilities,
                             np.asarray([point in observed for point in pool]), alpha=alpha)
    shortlisted = {row["action_index"] for row in actions}
    shortlist_new = {row["action_index"] for row in actions if row["type"] == "new"}

    rows = []
    for index, point in enumerate(pool):
        objective, risk = truth(point)
        feasible_inside = risk <= alpha and all(value < bound for value, bound in zip(objective, reference))
        gain = (hypervolume_2d(archive_points + [objective], reference) - archive_hv
                if feasible_inside and point not in observed else 0.)
        rows.append({
            "index": index, "design": list(point),
            "source": "archive" if index < retained else "global" if index < global_end else "guided",
            "observed": point in observed, "shortlisted": index in shortlisted,
            "true_feasible_inside_reference": feasible_inside,
            "true_single_point_hv_gain": float(gain),
            "predicted_mean": means[index].tolist(),
            "predicted_violation_probability": float(probabilities[index]),
        })
    new = [row for row in rows if not row["observed"]]
    improving = [row for row in new if row["true_single_point_hv_gain"] > 0.]
    all_new_safe = [truth(point)[0] for point in pool[retained:]
                    if benchmark.violation_probability(point) <= alpha]
    proposed = proposal.selected_design
    proposed_index = pool.index(proposed) if proposed is not None else None
    by_index = {row["index"]: row for row in rows}
    top = sorted(improving, key=lambda row: (-row["true_single_point_hv_gain"], row["index"]))
    a0 = None
    if improving:
        rng = np.random.default_rng()
        rng.bit_generator.state = deepcopy(state["rngs"]["selection"].bit_generator.state)
        objectives = np.stack([_draw_paths(row["mean"], row["covariance"], rng,
                                            config.selection_paths) for row in predictions], axis=2)
        risks = ndtr(_draw_paths(risk_prediction["latent_mean"], risk_prediction["covariance"],
                                 rng, config.selection_paths))
        selection = greedy_terminal_selection_active(
            objectives, risks, reference, max_selected=config.max_selected,
            n_validation=config.validation_replications, alpha=alpha, delta=config.delta)
        a0 = {
            "indices": selection.indices.tolist(),
            "explicit_utility": explicit_set_utility(
                objectives, risks, selection.indices, reference, selection.cutoff,
                config.validation_replications, alpha),
            "points": [{key: by_index[int(index)][key] for key in (
                "index", "design", "observed", "shortlisted", "true_single_point_hv_gain")}
                for index in selection.indices],
        }
    result = {
        "source": str(source), "saved_calls": state["checkpoint"]["completed"],
        "objective_anchor_calls": state["checkpoint"]["last_objective_refit_calls"],
        "new_physical_calls": 0, "reference": reference, "alpha": alpha,
        "archive_true_hv_ratio": archive_hv / front_hv,
        "archive_plus_entire_new_pool_true_hv_ratio":
            hypervolume_2d(archive_points + all_new_safe, reference) / front_hv,
        "candidate_counts": {"archive": retained, "global_new": proposal.diagnostics["global_new"],
                             "guided_new": proposal.diagnostics["guided_new"], "pool": len(pool)},
        "new_true_feasible_inside_reference": sum(row["true_feasible_inside_reference"] for row in new),
        "new_positive_single_point_gain": len(improving),
        "positive_gain_by_source": {source_name: sum(row["source"] == source_name for row in improving)
                                    for source_name in ("global", "guided")},
        "shortlist": {
            "new": len(shortlist_new), "repeat": len(actions) - len(shortlist_new),
            "new_feasible_inside_reference": sum(by_index[i]["true_feasible_inside_reference"]
                                                   for i in shortlist_new),
            "new_positive_single_point_gain": sum(by_index[i]["true_single_point_hv_gain"] > 0.
                                                   for i in shortlist_new),
            "indices": [row["action_index"] for row in actions],
        },
        "top_positive_pool_candidates": top[:10],
        "proposal_selected": by_index[proposed_index] if proposed_index is not None else None,
        "model_baseline_set": a0,
        "model_reconstruction_seconds": state["model_seconds"],
        "candidate_proposal_seconds": state["proposal_seconds"],
        "interpretation": "Analytic Tan truth is used only for this post hoc diagnostic. No simulator or future response is queried; copied selection RNG is not committed.",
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
    print({key: result[key] for key in (
        "saved_calls", "new_physical_calls", "archive_true_hv_ratio",
        "archive_plus_entire_new_pool_true_hv_ratio", "candidate_counts",
        "new_positive_single_point_gain", "shortlist", "model_baseline_set")})


if __name__ == "__main__":
    main()
