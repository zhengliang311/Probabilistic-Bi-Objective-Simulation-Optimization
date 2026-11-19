"""Zero-response, fixed-prefix test of one objective-only coordinate branch.

This reconstructs the saved B call-129 candidate pool, then changes one of
four coordinate-search anchors while keeping the same base proposal attempts,
coordinate scan count, and maximum number of retained coordinate points.
Analytic benchmark truth is evaluated only after model-only scoring.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import binom

from .adaptive_b_g0_step import AdaptiveStepSettings, _history, action_rngs
from .candidates import (_best_index, _coordinate_retained_indices,
                         _model_terminal_set, _posterior_validation_retention,
                         _scalarization, propose_candidates)
from .diagnose_tan_adaptive_crossed_pool_risk import (
    ALPHA, DELTA, EVALUATION_PATHS, K, N_VALIDATION, ROOT, SELECTION_PATHS,
    STREAM, _draw_objectives, _draw_risk, _models)
from .discrete import DiscreteDomain
from .fixed_search import _arrays, _json
from .tan_benchmarks import TanBenchmark
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import (_marginal_gains, greedy_terminal_selection_active,
                       hypervolume_2d, retained_hypervolume_paths,
                       validation_cutoff)


PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}


def _seeds(problem_code, arm_seed):
    return {
        "selection_objectives": [STREAM, problem_code, arm_seed, 91, 1],
        "selection_risk": [STREAM, problem_code, arm_seed, 92, 1],
        "evaluation_objectives": [STREAM, problem_code, arm_seed, 91, 2],
        "evaluation_risk": [STREAM, problem_code, arm_seed, 92, 2],
    }


def _fixed_set_paths(y, probabilities, indices, cutoff, reference):
    if not indices:
        return np.zeros(len(y))
    retention = (probabilities[:, indices] <= ALPHA) * binom.cdf(
        cutoff, N_VALIDATION, probabilities[:, indices])
    return retained_hypervolume_paths(y[:, indices], retention, reference)


def _posthoc_truth(pools, problem, reference):
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    result = {}
    for name, pool in pools.items():
        relevant = [point for point in pool
                    if (benchmark.violation_probability(point) <= ALPHA
                        and all(value < limit for value, limit in
                                zip(benchmark.mean_response(point)[:2], reference)))]
        result[name] = {"true_safe_inside_reference_count": len(relevant),
                        "true_safe_inside_reference_designs": [list(point) for point in relevant]}
    return result


def _objective_progress_coordinate_points(domain: DiscreteDomain, base_pool, new_indices,
                                          seen, observed_origin, observed_scale,
                                          objectives, risk_model, reference):
    """Replace the fourth risk-led anchor by one objective-led anchor.

    Original: four anchors x nine weights x two sweeps x five coordinates.
    Here the first three anchors stay risk-led; the fourth starts from the
    lowest predicted f2 and ranks legal coordinate levels by objective alone.
    """
    pool = list(base_pool)
    x_old = np.asarray([domain.normalize(point) for point in pool])
    old_means = np.column_stack([model.predict(x_old)["mean"] for model in objectives])
    old_risks = risk_model.predict(x_old)["probability"]
    first_weights = np.linspace(.05, .95, 9)
    weights = np.column_stack((first_weights, 1.-first_weights))
    anchor_weights = ((.05, .95), (.35, .65), (.65, .35), (.95, .05))
    anchors = []
    for weight in anchor_weights:
        local = _best_index(old_means[new_indices], old_risks[new_indices],
                            weight, observed_origin, observed_scale, ALPHA)
        index = int(new_indices[local])
        if index not in anchors:
            anchors.append(index)
    while len(anchors) < min(4, len(new_indices)):
        remaining = np.asarray([int(i) for i in new_indices if i not in anchors])
        distance = np.sum((x_old[remaining, None] - x_old[anchors][None, :]) ** 2,
                          axis=2).min(axis=1)
        anchors.append(int(remaining[np.argmax(distance)]))
    if len(anchors) != 4:
        raise ValueError("this fixed-state test requires four distinct new anchors")
    original_anchors = anchors.copy()
    objective_order = np.argsort(old_means[new_indices, 1], kind="stable")
    objective_anchor = next(int(new_indices[i]) for i in objective_order
                            if int(new_indices[i]) not in anchors[:3])
    anchors[3] = objective_anchor

    final, ranked = [], []
    risk_prediction_rows, objective_prediction_rows = 0, 0
    coordinate_scans = 0
    for anchor_number, index in enumerate(anchors):
        objective_only = anchor_number == 3
        for weight in weights:
            point = pool[index]
            for sweep in range(2):
                for coordinate, levels in enumerate(domain.levels):
                    alternatives = [point[:coordinate] + (value,) + point[coordinate+1:]
                                    for value in levels]
                    x = np.asarray([domain.normalize(row) for row in alternatives])
                    means = np.column_stack([model.predict(x)["mean"] for model in objectives])
                    objective_prediction_rows += 2*len(alternatives)
                    coordinate_scans += 1
                    score = _scalarization(means, weight, observed_origin, observed_scale)
                    if objective_only:
                        order = np.lexsort((np.arange(len(alternatives)), score))
                    else:
                        risks = risk_model.predict(x)["probability"]
                        risk_prediction_rows += len(alternatives)
                        order = np.lexsort((np.arange(len(alternatives)), score,
                                            np.maximum(risks-ALPHA, 0.)))
                    if sweep == 1:
                        ranked.extend(alternatives[int(i)] for i in order[:8])
                    point = alternatives[int(order[0])]
            final.append(point)

    excluded = set(pool) | set(seen)
    final_new = list(dict.fromkeys(point for point in final if point not in excluded))
    ranked_new = list(dict.fromkeys(
        point for point in ranked if point not in excluded and point not in final_new))
    candidates = final_new + ranked_new
    x = np.asarray([domain.normalize(point) for point in pool+candidates])
    means = np.column_stack([model.predict(x)["mean"] for model in objectives])
    risk = risk_model.predict(x)
    cutoff = validation_cutoff(N_VALIDATION, ALPHA, DELTA, K)
    retention = _posterior_validation_retention(
        risk["latent_mean"], risk["latent_variance"], ALPHA, cutoff, N_VALIDATION)
    baseline = _model_terminal_set(means[:len(pool)], retention[:len(pool)], reference, K)
    gains = _marginal_gains(means[None, :, :], retention[None, :], baseline,
                            reference)[len(pool):]
    chosen = _coordinate_retained_indices(len(final_new), gains)
    added = [candidates[int(i)] for i in chosen]
    branch_final = set(final[-9:])
    return added, {
        "original_anchor_designs": [list(pool[i]) for i in original_anchors],
        "branch_anchor_design": list(pool[objective_anchor]),
        "branch_final_designs": [list(point) for point in final[-9:]],
        "branch_final_new": sum(point in final_new for point in branch_final),
        "branch_final_retained": sum(point in added for point in branch_final),
        "coordinate_scans": coordinate_scans,
        "coordinate_objective_prediction_rows": objective_prediction_rows,
        "coordinate_risk_prediction_rows": risk_prediction_rows,
        "coordinate_final_new": len(final_new),
        "coordinate_ranked_new": len(ranked_new),
        "coordinate_added": len(added),
        "coordinate_cap": 64,
    }


def _score_pools(pools, objectives, risks, domain, reference, seeds):
    union = tuple(dict.fromkeys(point for pool in pools.values() for point in pool))
    lookup = {point: i for i, point in enumerate(union)}
    indices = {name: np.asarray([lookup[point] for point in pool], dtype=int)
               for name, pool in pools.items()}
    x = np.asarray([domain.normalize(point) for point in union])
    objective_predictions = [model.predict(x) for model in objectives]
    y_selection = _draw_objectives(objective_predictions,
                                   seeds["selection_objectives"], SELECTION_PATHS)
    y_evaluation = _draw_objectives(objective_predictions,
                                    seeds["evaluation_objectives"], EVALUATION_PATHS)
    risk_predictions = {name: model.predict(x, covariance=True)
                        for name, model in risks.items()}
    p_selection = {name: _draw_risk(prediction, seeds["selection_risk"],
                                    SELECTION_PATHS)
                   for name, prediction in risk_predictions.items()}
    p_evaluation = {name: _draw_risk(prediction, seeds["evaluation_risk"],
                                     EVALUATION_PATHS)
                    for name, prediction in risk_predictions.items()}
    cutoff = validation_cutoff(N_VALIDATION, ALPHA, DELTA, K)
    cells = {}
    for pool_name, ix in indices.items():
        y_pool, y_eval = y_selection[:, ix], y_evaluation[:, ix]
        mean_obj = np.column_stack([row["mean"] for row in objective_predictions])[ix]
        objective_rectangle = np.all(y_pool < reference, axis=2)
        for risk_name in risks:
            p_pool = p_selection[risk_name][:, ix]
            p_eval = p_evaluation[risk_name][:, ix]
            retention = (p_pool <= ALPHA) * binom.cdf(cutoff, N_VALIDATION, p_pool)
            support = objective_rectangle & (retention > 0)
            terminal = greedy_terminal_selection_active(
                y_pool, p_pool, reference, max_selected=K,
                n_validation=N_VALIDATION, alpha=ALPHA, delta=DELTA)
            chosen = [int(i) for i in terminal.indices]
            paths = _fixed_set_paths(y_eval, p_eval, chosen, cutoff, reference)
            cells[f"{pool_name}_pool__{risk_name}_risk"] = {
                "pool_size": len(ix),
                "minimum_tail_coordinate_sum": min(sum(point[1:]) for point in pools[pool_name]),
                "minimum_predicted_second_objective": float(mean_obj[:, 1].min()),
                "selection_paths_with_any_objective_rectangle": int(objective_rectangle.any(axis=1).sum()),
                "selection_paths_with_joint_support": int(support.any(axis=1).sum()),
                "candidate_count_with_joint_path_support": int(support.any(axis=0).sum()),
                "selected_set_size": len(chosen),
                "selected_designs": [list(pools[pool_name][i]) for i in chosen],
                "independent_fixed_set_utility": float(paths.mean()),
                "independent_fixed_set_mcse": float(paths.std(ddof=1)/np.sqrt(EVALUATION_PATHS)),
            }
    return cells, len(union)


def run(arm, problem, arm_seed):
    arm = Path(arm)
    problem_code = PROBLEM_CODES[problem]
    domain = TanBenchmark(problem).domain
    protocol = json.loads((arm / "shared/protocol.json").read_text(encoding="utf-8"))
    if (protocol["problem"] != problem or protocol["arm_seed"] != arm_seed
            or protocol["response_stream"] != STREAM):
        raise ValueError("arm protocol differs from requested frozen state")
    reference = tuple(json.loads((Path(protocol["source"]) / "protocol.json").read_text(
        encoding="utf-8"))["reference"])
    rows = [json.loads(line) for line in
            (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    stats, _ = _history(rows, domain)
    if len(rows) != 128:
        raise ValueError("this fixed-state test requires exactly the shared128 prefix")
    designs, _, counts, means, _, violations = _arrays(stats, domain)
    objectives, risks = _models(rows, domain)
    saved = {policy: json.loads((arm / policy / "decision_129.json").read_text(
        encoding="utf-8")) for policy in ("B", "G0")}
    settings = AdaptiveStepSettings(**saved["B"]["settings"])
    if saved["G0"]["settings"] != saved["B"]["settings"]:
        raise ValueError("B/G0 fixed-state numerical settings differ")
    args = dict(alpha=ALPHA, n_global=settings.global_proposals,
                n_guided=settings.guided_proposals, archive_cap=settings.archive_cap,
                n_paths=settings.search_paths, origin_rule="sample_min",
                weight_rule="standard", reference=reference,
                max_selected=K, validation_replications=N_VALIDATION, delta=DELTA)
    pools, checks, budgets, branch_diagnostics = {}, {}, {}, {}
    for policy in ("B", "G0"):
        def candidate_rng():
            return action_rngs(STREAM, problem_code, arm_seed, policy, 1)["candidate"]
        original = propose_candidates(
            domain, designs, means, violations/counts, objectives, risks[policy],
            candidate_rng(), candidate_rule="coordinate", **args)
        base = propose_candidates(
            domain, designs, means, violations/counts, objectives, risks[policy],
            candidate_rng(), candidate_rule="baseline", **args)
        saved_pool = tuple(domain.validate_design(point)
                           for point in saved[policy]["candidate_pool"])
        checks[policy] = {
            "original_pool_pointwise_reconstructed": original.pool_designs == saved_pool,
            "base_pool_matches_original_prefix": (
                base.pool_designs == saved_pool[:len(base.pool_designs)])}
        if not all(checks[policy].values()):
            raise RuntimeError(f"{problem}/{arm_seed}: original {policy} candidate pool did not reconstruct")
        origin = np.asarray(base.diagnostics["objective_origin"])
        scale = np.asarray(base.diagnostics["objective_scale"])
        added, diagnostics = _objective_progress_coordinate_points(
            domain, base.pool_designs, base.new_indices, designs, origin, scale,
            objectives, risks[policy], reference)
        pools[f"P0_{policy}"] = saved_pool
        pools[f"P1_{policy}"] = tuple(base.pool_designs) + tuple(added)
        budgets[policy] = {
            "global_attempts": base.diagnostics["global_attempts"],
            "guided_attempts": base.diagnostics["guided_attempts"],
            "original_coordinate_scans": original.diagnostics["coordinate_scans"],
            "original_coordinate_added": original.diagnostics["coordinate_added"],
            "P1_coordinate_scans": diagnostics["coordinate_scans"],
            "P1_coordinate_added": diagnostics["coordinate_added"]}
        branch_diagnostics[policy] = diagnostics
    seeds = _seeds(problem_code, arm_seed)
    cells, union_size = _score_pools(pools, objectives, risks, domain,
                                     reference, seeds)
    result = {
        "problem": problem, "arm_seed": arm_seed, "response_stream": STREAM,
        "shared_training_responses": 128, "new_physical_calls": 0,
        "candidate_seeds": {policy: [STREAM, problem_code, arm_seed, code, 1, 11]
                            for policy, code in (("B", 1), ("G0", 2))},
        "posterior_seeds": seeds, "reference": reference,
        "reconstruction_checks": checks,
        "budgets": budgets,
        "branch_diagnostics": branch_diagnostics,
        "candidate_union_size": union_size,
        "cells": cells,
    }
    result["posthoc_truth_by_pool"] = _posthoc_truth(pools, problem, reference)
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    result["posthoc_selected_sets"] = {
        name: {"true_safe_count": sum(benchmark.violation_probability(point) <= ALPHA
                                      for point in cell["selected_designs"]),
               "true_safe_reference_hv": float(hypervolume_2d(
                   [benchmark.mean_response(point)[:2] for point in cell["selected_designs"]
                    if benchmark.violation_probability(point) <= ALPHA], reference))}
        for name, cell in cells.items()}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--problem", choices=tuple(PROBLEM_CODES), default="RZDT2")
    parser.add_argument("--arm-seed", type=int, default=2026092714)
    parser.add_argument("--arm", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    arm = args.arm or ROOT / f"outputs/tan_adaptive_learning_{STREAM}/{args.problem}_{args.arm_seed}"
    output = args.output or ROOT / (
        f"outputs/tan_objective_progress_four_pool_{args.problem}_{args.arm_seed}_{STREAM}.json")
    result = run(arm, args.problem, args.arm_seed)
    with output.open("x", encoding="utf-8") as out:
        json.dump(result, out, ensure_ascii=False, indent=2, default=_json)
        out.write("\n")
    print(json.dumps({"reconstructed": result["reconstruction_checks"],
                      "budget": result["budgets"],
                      "cells": {key: value["selection_paths_with_joint_support"]
                                for key, value in result["cells"].items()},
                      "true_safe_reference_counts": {
                          key: value["true_safe_inside_reference_count"]
                          for key, value in result["posthoc_truth_by_pool"].items()}},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
