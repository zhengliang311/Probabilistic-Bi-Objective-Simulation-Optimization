"""Posthoc objective and chance-risk extrapolation on six shared128 states.

All models and candidate pools use only the saved shared response prefix.
Analytic benchmark values enter solely in the final diagnostic comparison.
The candidate pools are dependent search outputs, not independent test data.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtri

from .adaptive_b_g0_step import AdaptiveStepSettings, _history, action_rngs
from .candidates import propose_candidates
from .continuous_constraint_risk import fit_constraint_risk
from .diagnose_tan_adaptive_crossed_pool_risk import ROOT, STREAM, _models
from .diagnose_tan_objective_progress_branch import (
    PROBLEM_CODES, _objective_progress_coordinate_points,
)
from .fixed_search import _arrays, _json
from .tan_benchmarks import TanBenchmark
from .tan_stress_benchmarks import TanStressBenchmark


ALPHA = 0.05
Z95 = float(ndtri(0.95))
ARMS = tuple((problem, seed) for problem in PROBLEM_CODES
             for seed in (2026092713, 2026092714))


def _mean_errors(predicted, truth, mask):
    if not np.any(mask):
        return None
    residual = predicted[mask] - truth[mask]
    return {
        "count": int(np.count_nonzero(mask)),
        "signed_bias": [float(value) for value in residual.mean(axis=0)],
        "mean_absolute_error": [float(value) for value in np.abs(residual).mean(axis=0)],
        "root_mean_square_error": [float(value) for value in np.sqrt((residual**2).mean(axis=0))],
    }


def _pareto_mask(values):
    if len(values) == 0:
        return np.zeros(0, dtype=bool)
    weakly_better = np.all(values[None, :, :] <= values[:, None, :], axis=2)
    strictly_better = np.any(values[None, :, :] < values[:, None, :], axis=2)
    return ~np.any(weakly_better & strictly_better, axis=1)


def _pools(arm, problem, arm_seed, objectives, risks, rows, reference):
    domain = TanBenchmark(problem).domain
    stats, _ = _history(rows, domain)
    designs, _, counts, means, _, violations = _arrays(stats, domain)
    saved = {policy: json.loads((arm / policy / "decision_129.json").read_text(encoding="utf-8"))
             for policy in ("B", "G0")}
    if any(row["calls_before"] != 128 or row["policy"] != policy
           for policy, row in saved.items()):
        raise ValueError("expected both saved pre-response call129 decisions")
    settings = AdaptiveStepSettings(**saved["B"]["settings"])
    if saved["G0"]["settings"] != saved["B"]["settings"]:
        raise ValueError("B and G0 candidate settings differ")
    args = dict(alpha=ALPHA, n_global=settings.global_proposals,
                n_guided=settings.guided_proposals, archive_cap=settings.archive_cap,
                n_paths=settings.search_paths, origin_rule="sample_min",
                weight_rule="standard", reference=reference,
                max_selected=settings.max_selected,
                validation_replications=settings.validation_replications,
                delta=settings.delta)
    pools = {}
    for policy in ("B", "G0"):
        original = tuple(domain.validate_design(point)
                         for point in saved[policy]["candidate_pool"])
        rng = action_rngs(STREAM, PROBLEM_CODES[problem], arm_seed, policy, 1)["candidate"]
        base = propose_candidates(domain, designs, means, violations/counts,
                                  objectives, risks[policy], rng,
                                  candidate_rule="baseline", **args)
        if base.pool_designs != original[:len(base.pool_designs)]:
            raise RuntimeError(f"{problem}/{arm_seed}/{policy}: saved pool prefix differs from reconstruction")
        added, _ = _objective_progress_coordinate_points(
            domain, base.pool_designs, base.new_indices, designs,
            np.asarray(base.diagnostics["objective_origin"]),
            np.asarray(base.diagnostics["objective_scale"]),
            objectives, risks[policy], reference)
        pools[f"P0_{policy}"] = original
        pools[f"P1_{policy}"] = tuple(base.pool_designs) + tuple(added)
    return pools


def diagnose_arm(problem, arm_seed):
    arm = ROOT / f"outputs/tan_adaptive_learning_{STREAM}/{problem}_{arm_seed}"
    expected = json.loads((ROOT / (f"outputs/tan_objective_progress_four_pool_"
                                  f"{problem}_{arm_seed}_{STREAM}.json")).read_text(encoding="utf-8"))
    reference = tuple(expected["reference"])
    rows = [json.loads(line) for line in
            (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    if len(rows) != 128:
        raise ValueError("diagnosis uses exactly the shared128 responses")
    domain = TanBenchmark(problem).domain
    objectives, risks = _models(rows, domain)
    pools = _pools(arm, problem, arm_seed, objectives, risks, rows, reference)
    union = tuple(dict.fromkeys(point for pool in pools.values() for point in pool))
    lookup = {point: i for i, point in enumerate(union)}
    indices = {name: np.asarray([lookup[point] for point in pool], dtype=int)
               for name, pool in pools.items()}
    x = np.asarray([domain.normalize(point) for point in union])
    predicted_y = np.column_stack([model.predict(x)["mean"] for model in objectives])
    probabilities = {name: model.predict(x)["probability"] for name, model in risks.items()}
    _, observations = _history(rows, domain)
    response_designs = [row.design for row in observations]
    response_x = np.asarray([domain.normalize(point) for point in response_designs])
    response_g = np.asarray([row.constraint for row in observations])
    continuous_models = {"G0": risks["G0"].model}
    g1_status = {}
    try:
        g1 = fit_constraint_risk(response_x, response_designs, response_g,
                                 residual=False, heteroscedastic=True)
        g1_status = {"converged": bool(g1.diagnostics["converged"]),
                     "message": g1.diagnostics["optimizer_message"],
                     "iterations": g1.diagnostics["iterations"],
                     "training_unique_designs": g1.diagnostics["training_designs"],
                     "projected_gradient_inf_norm": g1.diagnostics["projected_gradient_inf_norm"],
                     "requested_gradient_tolerance_met":
                         bool(g1.diagnostics["projected_gradient_inf_norm"] <= 1e-5),
                     "fitted_noise_range": g1.diagnostics["fitted_noise_range"]}
        if g1_status["converged"]:
            continuous_models["G1"] = g1
            probabilities["G1"] = g1.predict(x)["probability"]
    except (RuntimeError, ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        g1_status = {"converged": False, "message": f"{type(error).__name__}: {error}"}
    q95 = {}
    for name, model in continuous_models.items():
        predicted = model.predict(x)
        q95[name] = predicted["mean"] + Z95*np.sqrt(predicted["noise_variance"])
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    true_y = np.asarray([benchmark.mean_response(point)[:2] for point in union])
    true_p = np.asarray([benchmark.violation_probability(point) for point in union])
    true_q95 = np.asarray([benchmark.mean_response(point)[2]
                           + Z95*benchmark.noise_scale(point) for point in union])
    if len(union) != expected["candidate_union_size"]:
        raise RuntimeError("candidate union size differs from saved four-pool analysis")
    pool_results = {}
    for name, ix in indices.items():
        recorded = expected["cells"][f"{name}_pool__B_risk"]
        if (len(ix) != recorded["pool_size"]
                or min(sum(point[1:]) for point in pools[name])
                != recorded["minimum_tail_coordinate_sum"]):
            raise RuntimeError(f"{name}: reconstructed pool summary differs from saved analysis")
        y, yhat, p = true_y[ix], predicted_y[ix], true_p[ix]
        objective_inside = np.all(y < reference, axis=1)
        predicted_inside = np.all(yhat < reference, axis=1)
        safe = p <= ALPHA
        relevant = objective_inside & safe
        if int(relevant.sum()) != expected["posthoc_truth_by_pool"][name]["true_safe_inside_reference_count"]:
            raise RuntimeError(f"{name}: posthoc truth count differs from saved four-pool analysis")
        pareto = np.zeros(len(ix), dtype=bool)
        pareto[np.where(relevant)[0]] = _pareto_mask(y[relevant])
        objective = {
            "true_inside_reference": int(objective_inside.sum()),
            "predicted_inside_reference": int(predicted_inside.sum()),
            "missed_true_inside_reference": int(np.count_nonzero(objective_inside & ~predicted_inside)),
            "predicted_inside_but_true_outside": int(np.count_nonzero(predicted_inside & ~objective_inside)),
            "errors_all": _mean_errors(yhat, y, np.ones(len(ix), dtype=bool)),
            "errors_true_safe_inside_reference": _mean_errors(yhat, y, relevant),
            "errors_candidate_pareto": _mean_errors(yhat, y, pareto),
            "candidate_pareto_count": int(pareto.sum()),
        }
        model_results = {}
        for model_name, full_pred in probabilities.items():
            phat = full_pred[ix]
            model_safe = phat <= ALPHA
            joint = model_safe & predicted_inside
            risk_result = {
                "predicted_safe_count": int(model_safe.sum()),
                "true_safe_count": int(safe.sum()),
                "true_safe_covered": int(np.count_nonzero(model_safe & safe)),
                "false_accept_count": int(np.count_nonzero(model_safe & ~safe)),
                "severe_false_accept_count": int(np.count_nonzero(model_safe & (p > .10))),
                "true_reference_relevant_covered": int(np.count_nonzero(model_safe & relevant)),
                "mean_absolute_probability_error": float(np.abs(phat-p).mean()),
                "mean_signed_probability_error": float((phat-p).mean()),
                "reference_relevant_probability_mae":
                    float(np.abs(phat[relevant]-p[relevant]).mean()) if relevant.any() else None,
                "predicted_joint_objective_and_safe": int(joint.sum()),
                "true_reference_relevant_joint_recovered": int(np.count_nonzero(joint & relevant)),
                "joint_false_accept": int(np.count_nonzero(joint & ~safe)),
                "joint_severe_false_accept": int(np.count_nonzero(joint & (p > .10))),
            }
            if model_name in q95:
                risk_result["conditional_q95_mae"] = float(np.abs(q95[model_name][ix]-true_q95[ix]).mean())
                risk_result["conditional_q95_bias"] = float((q95[model_name][ix]-true_q95[ix]).mean())
                risk_result["reference_relevant_q95_mae"] = (
                    float(np.abs(q95[model_name][ix][relevant]-true_q95[ix][relevant]).mean())
                    if relevant.any() else None)
            model_results[model_name] = risk_result
        pool_results[name] = {"size": len(ix), "objective": objective, "risk": model_results}
    return {
        "problem": problem, "arm_seed": arm_seed, "response_stream": STREAM,
        "shared_training_responses": 128, "new_physical_calls": 0,
        "reference": reference,
        "risk_classification_rule":
            "posterior predictive next-event probability <= 0.05; not posterior safety probability >= 0.95",
        "candidate_union_size": len(union),
        "interpretation": "posthoc selected-candidate diagnostic; points within a pool are dependent",
        "g1_fit": g1_status, "pools": pool_results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--problem", choices=tuple(PROBLEM_CODES))
    parser.add_argument("--arm-seed", type=int)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if (args.problem is None) != (args.arm_seed is None):
        parser.error("specify both --problem and --arm-seed, or neither for all six")
    arms = ((args.problem, args.arm_seed),) if args.problem else ARMS
    result = {f"{problem}_{seed}": diagnose_arm(problem, seed) for problem, seed in arms}
    output = args.output or ROOT / "outputs/tan_shared_frontier_extrapolation_final_20260930.json"
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, default=_json)
        stream.write("\n")
    print(json.dumps({key: {"union": value["candidate_union_size"],
                            "g1_converged": value["g1_fit"]["converged"],
                            "true_relevant": {name: pool["objective"]["errors_true_safe_inside_reference"]["count"]
                                               if pool["objective"]["errors_true_safe_inside_reference"] else 0
                                               for name, pool in value["pools"].items()}}
                      for key, value in result.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
