"""Independent scoring of frozen, fixed-pool G0/G1 action replays.

True immediate new-design increments are diagnostic quantities, not KG scores.
The study generates no physical responses and no terminal validation outcomes.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .analyze_tan_v418_prospective import (
    OUTPUT_ROOT as SOURCE, _expected_hv, _hv, _preflight, _read,
    _retained_items, _risk_score,
)
from .tan_stress_benchmarks import TanStressBenchmark
from .run_tan_v420_g1_actions import _assert_same


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs/tan_v420_g1_actions_20260930"
CALLS = (129, 161, 192)


def _check_decision(decision, original, policy, visited):
    pool = original["candidate_pool"]
    scores = decision["independent_action_scores"]
    actions = decision["actions"]
    index = decision["selected_pool_index"]
    if (decision["policy"] != policy
            or decision["calls_before"] != original["calls_before"]
            or decision["candidate_pool"] != pool
            or decision["settings"] != original["settings"]
            or len(actions) != 16 or len(scores) != 16
            or {row["action_index"] for row in actions}
               != {row["action_index"] for row in scores}
            or decision["selected_design"] != pool[index]
            or decision["model_diagnostics"]["objectives"]
               != original["model_diagnostics"]["objectives"]):
        raise ValueError("replay does not match fixed response, objective and pool settings")
    if policy == "G0":
        _assert_same(original, decision)
    replay = decision["replay"]
    if (replay["training_responses"] != original["calls_before"]
            or replay["internal_rng_policy"] != "G0"
            or replay["new_physical_calls"] != 0):
        raise ValueError("replay prefix or internal Monte Carlo stream differs")
    eligible = {row["action_index"]: row["type"] for row in actions}
    for row in scores:
        action_index = row["action_index"]
        actual_type = "repeat" if tuple(pool[action_index]) in visited else "new"
        if (row["design"] != pool[action_index] or row["type"] != actual_type
                or eligible[action_index] != actual_type):
            raise ValueError("scored action identity or new/repeat status differs")
    if decision["selected_type"] != (
            "repeat" if tuple(pool[index]) in visited else "new"):
        raise ValueError("selected new/repeat status differs from response prefix")
    if (decision["evaluation_standard_error_scope"] !=
            "independent evaluation paths conditional on saved fantasies and sets"
            or (policy == "G1" and
                decision["constraint_fantasy_noise_field"] != "fixed_at_prefix_fit")):
        raise ValueError("KG integration approximation or Monte Carlo scope differs")


def _checked_states(source, output):
    blocks = _preflight(source)
    complete = _read(Path(output) / "completion.json")
    if (complete["states"] != 18 or complete["decisions"] != 36
            or complete["new_physical_calls"] != 0):
        raise ValueError("all G0/G1 states must be saved before scoring")
    states = []
    for block in blocks:
        folder = Path(output) / f"{block['problem']}_{block['geometry_seed']}"
        for call in CALLS:
            original = block["actions"][call-129]["decision"]
            rows = [*block["initial"], *[
                {key: entry["response"][key] for key in ("call", "design", "response")}
                for entry in block["actions"][:call-129]
            ]]
            state = _read(folder / f"state_{call}.json")
            if (state["response_prefix"] != rows
                    or state["candidate_pool"] != original["candidate_pool"]):
                raise ValueError("saved state differs from decision-time response prefix")
            risk = _read(folder / f"risk_pool_{call}.json")
            points = risk["points"]
            visited = set(tuple(row["design"]) for row in rows)
            if (risk["training_responses"] != len(rows)
                    or risk["source_call"] != call
                    or [point["design"] for point in points] != original["candidate_pool"]):
                raise ValueError("risk prediction geometry differs from frozen pool")
            for point in points:
                if point["visited"] != (tuple(point["design"]) in visited):
                    raise ValueError("candidate visited status differs")
                for model in ("G0", "G1"):
                    if (not np.isfinite([point[model][key] for key in
                                         ("p_hat", "Q", "mean_q95")]).all()
                            or not 0 <= point[model]["p_hat"] <= 1
                            or not 0 <= point[model]["Q"] <= 1):
                        raise ValueError("nonfinite or invalid risk prediction")
            decisions = {model: _read(folder / f"decision_{model}_{call}.json")
                         for model in ("G0", "G1")}
            for model, decision in decisions.items():
                _check_decision(decision, original, model, visited)
                index = decision["selected_pool_index"]
                if decision["model_diagnostics"]["risk"] != risk[
                        "g0_diagnostics" if model == "G0" else "g1_diagnostics"]:
                    raise ValueError("risk panel fit differs from action prefix fit")
                if not np.isclose(points[index][model]["p_hat"],
                                  decision["selected_predictive_violation_probability"],
                                  rtol=1e-8, atol=1e-10):
                    raise ValueError("saved risk panel differs from action risk prediction")
            states.append({"problem": block["problem"],
                           "geometry_seed": block["geometry_seed"], "call": call,
                           "reference": block["protocol"]["reference"], "rows": rows,
                           "points": points, "decisions": decisions})
    return states


def _expected_ratio(designs, benchmark, reference, front_hv):
    return _expected_hv(_retained_items(designs, benchmark, reference), reference)/front_hv


def _action_summary(decision, rows, benchmark, reference, front_hv, base):
    chosen = tuple(decision["selected_design"])
    scores = sorted(decision["independent_action_scores"],
                    key=lambda row: (-row["paired_gain"], row["action_index"]))
    score = next((row for row in scores if row["action_index"] ==
                  decision["selected_pool_index"]), None)
    visited = list(dict.fromkeys(tuple(row["design"]) for row in rows))
    return {
        "selected_design": list(chosen), "selected_type": decision["selected_type"],
        "selected_true_violation_probability": benchmark.violation_probability(chosen),
        "selected_predictive_violation_probability":
            decision["selected_predictive_violation_probability"],
        "selected_model_conditional_safety_probability":
            decision["selected_model_conditional_safety_probability"],
        "selected_truth_known_immediate_new_design_hv_ratio_increment":
            max(0., _expected_ratio([*visited, chosen], benchmark, reference, front_hv)-base)
            if decision["selected_type"] == "new" else None,
        "selected_saved_kg_paired_gain": None if score is None else score["paired_gain"],
        "fallback_triggered": decision["acquisition"]["fallback_triggered"],
        "leading_scored_kg_gain": scores[0]["paired_gain"],
        "top_two_scored_kg_gain_gap": scores[0]["paired_gain"]-scores[1]["paired_gain"],
        "top_gap_conditional_evaluation_mcse":
            decision.get("evaluation_top_gap_paired_mcse"),
        "decision_compute_seconds": sum(decision["seconds"].values()),
    }


def _candidate_capacity(state, benchmark, front_hv, base):
    visited = list(dict.fromkeys(tuple(row["design"]) for row in state["rows"]))
    observed = set(visited)
    pool = [tuple(point["design"]) for point in state["points"]]
    increments = {index: max(0., _expected_ratio([*visited, point], benchmark,
                                               state["reference"], front_hv)-base)
                  for index, point in enumerate(pool) if point not in observed}
    best = max(increments, key=lambda i: (increments[i], -i))
    sets = {model: {row["action_index"] for row in decision["actions"]
                    if row["type"] == "new"}
            for model, decision in state["decisions"].items()}
    return {
        "best_new_in_full_pool": {
            "design": list(pool[best]), "pool_index": best,
            "truth_known_immediate_expected_hv_ratio_increment": increments[best],
            "in_G0_scored_new_actions": best in sets["G0"],
            "in_G1_scored_new_actions": best in sets["G1"],
            "G0_prediction": state["points"][best]["G0"],
            "G1_prediction": state["points"][best]["G1"],
        },
        "best_true_immediate_increment_in_new_shortlist": {
            model: max(increments[index] for index in indices)
            for model, indices in sets.items()},
    }


def analyze(source=SOURCE, output=OUTPUT):
    states = _checked_states(source, output)
    results = []
    for state in states:
        benchmark = TanStressBenchmark(state["problem"], "heteroscedastic_gaussian")
        reference = state["reference"]
        front_hv = _hv(benchmark.reference_designs(), benchmark, reference)
        visited = list(dict.fromkeys(tuple(row["design"]) for row in state["rows"]))
        base = _expected_ratio(visited, benchmark, reference, front_hv)
        decisions = state["decisions"]
        shortlists = {model: {row["action_index"] for row in decision["actions"]}
                      for model, decision in decisions.items()}
        common = shortlists["G0"] & shortlists["G1"]
        scores = {model: {row["action_index"]: row for row in
                          decision["independent_action_scores"]}
                  for model, decision in decisions.items()}
        results.append({
            "problem": state["problem"], "geometry_seed": state["geometry_seed"],
            "call": state["call"], "response_prefix_calls": len(state["rows"]),
            "fixed_pool_size": len(state["points"]),
            "shortlist_overlap": len(common),
            "new_shortlist_overlap": len({row["action_index"] for row in
                decisions["G0"]["actions"] if row["type"] == "new"} &
                {row["action_index"] for row in decisions["G1"]["actions"]
                 if row["type"] == "new"}),
            "selected_design_changed": decisions["G0"]["selected_design"] !=
                                       decisions["G1"]["selected_design"],
            "selected_type_changed": decisions["G0"]["selected_type"] !=
                                     decisions["G1"]["selected_type"],
            "working_models": {model: _action_summary(decision, state["rows"],
                benchmark, reference, front_hv, base)
                for model, decision in decisions.items()},
            "common_actions_kg_scores": [
                {"pool_index": index, "design": state["points"][index]["design"],
                 **{model: scores[model][index]["paired_gain"] for model in scores}}
                for index in sorted(common)],
            "candidate_capacity": _candidate_capacity(state, benchmark, front_hv, base),
            "risk_full_pool": _risk_score(state["points"], benchmark),
            "risk_unvisited_pool": _risk_score(
                [point for point in state["points"] if not point["visited"]], benchmark),
        })
    return {"new_physical_calls": 0, "actual_independent_terminal_validation_calls": 0,
            "states": results, "changed_selected_designs": sum(
                row["selected_design_changed"] for row in results),
            "changed_new_repeat_types": sum(row["selected_type_changed"] for row in results),
            "changed_shortlists": sum(row["shortlist_overlap"] != 16 for row in results),
            "mcse_scope": "independent evaluation paths conditional on saved fantasies and sets",
            "scientific_scope": "fixed G0 pool and trajectory; native G0/G1 shortlists and conditional-scale KG",
            "immediate_increment_scope": (
                "all visited designs plus one new design, without set-size restriction; "
                "true-feasible expected retained hypervolume with 512 binomial replications "
                "per design and the existing eight-design validation cutoff"),
            "truth_known_immediate_new_design_increment_is_not_KG": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    result = analyze(args.source, args.output)
    with (args.output / "analysis.json").open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({key: result[key] for key in (
        "new_physical_calls", "changed_selected_designs", "changed_new_repeat_types",
        "changed_shortlists")}))


if __name__ == "__main__":
    main()
