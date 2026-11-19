"""Post hoc search and terminal gaps on frozen v4.18 Tan response paths.

Analytic benchmark quantities enter only after the complete six-block ledger
passes the independent v4.18 preflight. No simulation is performed here.
"""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri
from scipy.stats import binom

from .adaptive_b_g0_step import _StandardizedG0Risk, _history, _prefix_stats
from .analyze_tan_v418_prospective import (
    ALPHA, CUTOFF, K, N_VALIDATION, OUTPUT_ROOT, _expected_hv, _hv,
    _preflight, _retained_items,
)
from .candidates import _posterior_validation_retention
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import _arrays
from .objective_models import fit_objective, update_objective
from .tan_stress_benchmarks import TanStressBenchmark


CALLS = (129, 161, 192)
CHECKPOINTS = (160, 192)
DIAGNOSTIC_NAME = "gap_diagnostic.json"


def _true_expected_ratio(designs, benchmark, reference, front_hv):
    return _expected_hv(_retained_items(designs, benchmark, reference), reference) / front_hv


def _truth_greedy_eight(visited, benchmark, reference):
    """Evaluator-only greedy eight-design comparison on the visited set."""
    chosen, remaining = [], list(visited)
    current = 0.
    for _ in range(min(K, len(remaining))):
        gains = [
            _expected_hv(_retained_items([*chosen, point], benchmark, reference), reference)
            for point in remaining
        ]
        winner = int(np.argmax(gains))
        if gains[winner] <= current + 1e-12:
            break
        current = gains[winner]
        chosen.append(remaining.pop(winner))
    return chosen


def _fit_terminal_predictions(rows, domain, designs):
    """Refit exactly the saved terminal operator's 128-anchored working models."""
    stats, observations = _history(rows, domain)
    _, x, counts, means, sse, _ = _arrays(stats, domain)
    anchor = _prefix_stats(observations, 128)
    _, ax, an, am, ase, _ = _arrays(anchor, domain)
    objectives = [
        update_objective(
            fit_objective(ax, an, am[:, j], ase[:, j], residual=True, ard=False),
            x, counts, means[:, j], sse[:, j], refit=False,
        ) for j in range(2)
    ]
    response_designs = [observation.design for observation in observations]
    response_x = np.asarray([domain.normalize(point) for point in response_designs])
    responses_g = np.asarray([observation.constraint for observation in observations])
    g0 = fit_constraint_risk(response_x, response_designs, responses_g,
                             residual=False, heteroscedastic=False)
    if not all(model.diagnostics["converged"] for model in (*objectives, g0)):
        raise RuntimeError("saved-prefix terminal model did not converge")
    query_x = np.asarray([domain.normalize(point) for point in designs])
    predicted_objectives = np.column_stack([
        model.predict(query_x)["mean"] for model in objectives
    ])
    risk = _StandardizedG0Risk(g0).predict(query_x)
    retention = _posterior_validation_retention(
        risk["latent_mean"], risk["latent_variance"], ALPHA,
        CUTOFF, N_VALIDATION)
    variance = np.asarray(risk["latent_variance"])
    q = np.where(
        variance > 0,
        ndtr((ndtri(ALPHA) - risk["latent_mean"]) /
             np.sqrt(np.maximum(variance, 1e-300))),
        (np.asarray(risk["latent_mean"]) <= ndtri(ALPHA)).astype(float),
    )
    return predicted_objectives, risk["probability"], q, retention


def _terminal_state(recommendation, benchmark, reference, front_hv):
    visited = [tuple(point) for point in recommendation["visited_designs"]]
    model = [tuple(point) for point in recommendation["recommended_designs"]]
    oracle = _truth_greedy_eight(visited, benchmark, reference)
    model_ratio = _true_expected_ratio(model, benchmark, reference, front_hv)
    oracle_ratio = _true_expected_ratio(oracle, benchmark, reference, front_hv)
    upper_ratio = _true_expected_ratio(visited, benchmark, reference, front_hv)
    compared = list(dict.fromkeys([*model, *oracle]))
    predicted_y, predicted_p, q, predicted_retention = _fit_terminal_predictions(
        recommendation["response_prefix"], benchmark.domain, compared)
    counts = Counter(tuple(row["design"]) for row in recommendation["response_prefix"])
    points = []
    for index, point in enumerate(compared):
        true_y = benchmark.mean_response(point)[:2]
        true_p = benchmark.violation_probability(point)
        points.append({
            "design": list(point),
            "in_model_recommendation": point in model,
            "in_truth_greedy_eight": point in oracle,
            "training_replications": counts[point],
            "true_mean_objectives": list(true_y),
            "predicted_mean_objectives": predicted_y[index].tolist(),
            "predicted_minus_true_objectives":
                (predicted_y[index] - true_y).tolist(),
            "true_violation_probability": float(true_p),
            "predicted_violation_probability": float(predicted_p[index]),
            "predicted_minus_true_violation_probability":
                float(predicted_p[index] - true_p),
            "working_posterior_feasibility_probability": float(q[index]),
            "true_512rep_retention_probability":
                float(binom.cdf(CUTOFF, N_VALIDATION, true_p)),
            "working_posterior_512rep_feasible_retention":
                float(predicted_retention[index]),
        })
    return {
        "responses": recommendation["checkpoint"],
        "visited_designs": len(visited),
        "model_recommended_designs": [list(point) for point in model],
        "truth_greedy_eight_designs": [list(point) for point in oracle],
        "model_expected_true_feasible_hv_ratio": model_ratio,
        "truth_greedy_eight_expected_true_feasible_hv_ratio": oracle_ratio,
        "truth_greedy_eight_minus_model_ratio": oracle_ratio - model_ratio,
        "all_visited_no_size_limit_expected_true_feasible_hv_upper_ratio": upper_ratio,
        "comparison_points": points,
    }


def _candidate_state(decision, visited, benchmark, reference, front_hv):
    """Truth-known one-new-design increments; never KG or repeat value."""
    base = _true_expected_ratio(visited, benchmark, reference, front_hv)
    pool = [tuple(point) for point in decision["candidate_pool"]]
    visited_set = set(visited)
    new_indices = [index for index, point in enumerate(pool)
                   if point not in visited_set]
    scored = {row["action_index"]: row for row in decision["independent_action_scores"]}
    scored_new = [index for index in new_indices if index in scored]
    increments = {
        index: max(0., _true_expected_ratio([*visited, pool[index]], benchmark,
                                            reference, front_hv) - base)
        for index in new_indices
    }

    def best(indices):
        if not indices:
            return None
        index = max(indices, key=lambda i: (increments[i], -i))
        return {"pool_index": index, "design": list(pool[index]),
                "truth_known_immediate_expected_hv_ratio_increment": increments[index],
                "in_scored_sixteen": index in scored}

    ranked = sorted(scored.values(), key=lambda row:
                    (-row["paired_gain"], row["action_index"]))
    ranking = {row["action_index"]: rank for rank, row in enumerate(ranked, 1)}
    selected_index = decision["selected_pool_index"]
    selected_new = selected_index in increments
    top = [{"pool_index": row["action_index"], "design": row["design"],
            "type": row["type"], "kg_paired_gain": row["paired_gain"],
            "kg_paired_gain_mcse": row["paired_gain_standard_error"],
            "truth_known_immediate_new_design_increment":
                increments.get(row["action_index"])} for row in ranked[:3]]
    return {
        "decision_call": decision["calls_before"] + 1,
        "responses_before": decision["calls_before"],
        "visited_expected_true_feasible_hv_ratio": base,
        "new_designs_in_full_pool": len(new_indices),
        "new_designs_in_scored_sixteen": len(scored_new),
        "best_new_in_full_pool": best(new_indices),
        "best_new_in_scored_sixteen": best(scored_new),
        "selected_design": decision["selected_design"],
        "selected_type": decision["selected_type"],
        "selected_kg_rank_among_scored_sixteen": ranking.get(selected_index),
        "selected_truth_known_immediate_new_design_increment":
            increments[selected_index] if selected_new else None,
        "kg_fallback_triggered": decision["acquisition"]["fallback_triggered"],
        "top_three_saved_kg_scores": top,
        "top_two_kg_paired_gain_gap":
            ranked[0]["paired_gain"] - ranked[1]["paired_gain"] if len(ranked) > 1 else None,
    }


def analyze(output_root=OUTPUT_ROOT):
    blocks = _preflight(output_root)
    results = []
    for block in blocks:
        if block["problem"] not in ("RZDT1", "RZDT2"):
            continue
        benchmark = TanStressBenchmark(block["problem"], "heteroscedastic_gaussian")
        reference = block["protocol"]["reference"]
        front_hv = _hv(benchmark.reference_designs(), benchmark, reference)
        if front_hv <= 0.:
            raise ValueError("analytic true front must have positive HV")
        terminal = {
            str(checkpoint): _terminal_state(
                block["recommendations"][checkpoint], benchmark, reference, front_hv)
            for checkpoint in CHECKPOINTS
        }
        candidates = {}
        for call in CALLS:
            prefix = [*block["initial"], *[
                entry["response"] for entry in block["actions"][:call - 129]
            ]]
            visited = list(dict.fromkeys(tuple(row["design"]) for row in prefix))
            decision = block["actions"][call - 129]["decision"]
            candidates[str(call)] = _candidate_state(
                decision, visited, benchmark, reference, front_hv)
        results.append({"problem": block["problem"],
                        "geometry_seed": block["geometry_seed"],
                        "terminal": terminal, "candidate_states": candidates})
    return {
        "new_physical_calls": 0,
        "actual_independent_terminal_validation_calls": 0,
        "truth_opened_after_six_block_preflight": True,
        "nominal_validation_replications_per_design": N_VALIDATION,
        "validation_cutoff": CUTOFF,
        "truth_known_immediate_new_design_increment_is_not_KG": True,
        "repeat_actions_have_no_immediate_new_design_increment_but_can_have_information_value": True,
        "blocks": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()
    result = analyze(args.output_root)
    target = args.json_output or Path(args.output_root) / DIAGNOSTIC_NAME
    with target.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"output": str(target), "blocks": len(result["blocks"]),
                      "new_physical_calls": 0}))


if __name__ == "__main__":
    main()
