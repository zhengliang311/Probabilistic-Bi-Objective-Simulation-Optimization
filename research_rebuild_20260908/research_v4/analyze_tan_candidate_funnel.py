"""Replay saved Tan candidate streams and diagnose periodic action attrition.

Only saved responses and working models determine the replayed candidate pool
and action. Tan analytic truth is queried afterward for a post hoc, pre-action
safe-archive hypervolume diagnostic. No simulator is called.
"""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from .analyze_tan_prospective_panel import _resolve
from .analyze_tan_risk_aware_action import _check_arm
from .candidates import propose_candidates
from .fixed_search import _arrays, write_json
from .problem import Observation
from .sequential_kg_search import (
    STREAM_ROLES, SequentialKGConfig, _periodic_lcb_action,
    _posterior_risk_feasibility, _risk_aware_periodic_lcb_action,
    _update_models,
)
from .statistics import ReplicateStatistics
from .terminal import hypervolume_2d


def _events(source):
    kinds = {"responses": [], "model": {}, "candidate": {}, "action_scores": {}}
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            kind = row["event"]
            if kind == "responses":
                kinds[kind].append(row)
            elif kind in kinds:
                call = row["calls"]
                if call in kinds[kind]:
                    raise ValueError(f"{source}: duplicate {kind} at {call}")
                kinds[kind][call] = row
    if (len(kinds["responses"]) != 257
            or sorted(kinds["model"]) != list(range(128, 258))
            or sorted(kinds["candidate"]) != list(range(128, 257))
            or sorted(kinds["action_scores"]) != list(range(128, 257))):
        raise ValueError(f"{source}: incomplete saved sequence")
    return kinds


def _append(stats, row):
    for first, second, constraint in row["values"]:
        stats.update(Observation(tuple(row["design"]), (first, second), constraint))


def _matching(expected, actual, label):
    """Check deterministic logged values, allowing only float roundoff."""
    if isinstance(expected, dict):
        if set(expected) != set(actual):
            raise ValueError(f"{label}: fields differ")
        for key in expected:
            _matching(expected[key], actual[key], f"{label}.{key}")
    elif isinstance(expected, (list, tuple)):
        if len(expected) != len(actual):
            raise ValueError(f"{label}: lengths differ")
        for i, (left, right) in enumerate(zip(expected, actual)):
            _matching(left, right, f"{label}[{i}]")
    elif isinstance(expected, (float, np.floating)):
        if not np.isclose(expected, actual, rtol=1e-9, atol=1e-11):
            raise ValueError(f"{label}: {expected} != {actual}")
    elif expected != actual:
        raise ValueError(f"{label}: {expected} != {actual}")


def _check_model(state, logged, call):
    objectives, risk = state
    for j, (model, saved) in enumerate(zip(objectives, logged["objectives"])):
        for key in ("training_designs", "training_replicates", "output_offset",
                    "output_scale", "pooled_within_noise_variance", "feature_variance",
                    "residual_variance", "residual_lengthscale"):
            _matching(saved[key], model.diagnostics[key], f"model {call}/objective{j}/{key}")
    for key in ("training_observations", "training_violations",
                "selected_feature_amplitude"):
        _matching(logged["risk"][key], risk.diagnostics[key], f"model {call}/risk/{key}")


def _check_candidate(proposal, logged, call):
    absent = {"candidate_seconds", "coordinate_seconds"}
    expected = {key: value for key, value in logged.items()
                if key not in absent | {"event", "calls"}}
    actual = {key: value for key, value in proposal.diagnostics.items() if key not in absent}
    _matching(expected, actual, f"candidate {call}")


def _funnel(proposal, allocation, risk, prior, benchmark, reference, alpha,
            rule, call):
    """Post hoc truth enters only after the replayed action matched the log."""
    indices = np.asarray(proposal.new_indices, dtype=int)
    risk_prediction = risk.predict(proposal.normalized)
    q = _posterior_risk_feasibility(risk_prediction, alpha)
    eligible = indices[q[indices] >= .5]
    top = np.asarray([row["pool_index"] for row in allocation["top_primary"]], dtype=int)
    selected = int(allocation["selected_pool_index"])

    prior_safe = [benchmark.mean_response(point)[:2] for point in prior
                  if benchmark.violation_probability(point) <= alpha]
    base = hypervolume_2d(prior_safe, reference)
    tolerance = 1e-12 * max(1., base)
    gain = {}
    true_p = {}
    for index in set(indices.tolist()) | {selected}:
        point = proposal.pool_designs[index]
        true_p[index] = benchmark.violation_probability(point)
        gain[index] = (max(0., hypervolume_2d(
            [*prior_safe, benchmark.mean_response(point)[:2]], reference) - base)
                       if true_p[index] <= alpha else 0.)

    def layer(group):
        useful = [int(i) for i in group if gain[int(i)] > tolerance]
        best = max(useful, key=lambda i: gain[i]) if useful else None
        return {"candidate_count": len(group), "true_safe_positive_hv_count": len(useful),
                "best_marginal_hv": float(gain[best]) if best is not None else 0.,
                "best_design": list(proposal.pool_designs[best]) if best is not None else None}

    generated = layer(indices)
    q_eligible = layer(eligible)
    top16 = layer(top)
    chosen = layer([selected])
    best = max(indices, key=lambda i: gain[int(i)])
    if gain[int(best)] <= tolerance:
        loss_stage = "no_generated_safe_hv_gain"
    elif rule == "feasible" and int(best) not in eligible:
        loss_stage = "risk_screen"
    elif int(best) not in top:
        loss_stage = "primary_top16"
    elif int(best) != selected:
        loss_stage = "secondary_selection"
    else:
        loss_stage = "selected"
    return {
        "calls_before": call, "learning_step": call - 127,
        "primary_objective": allocation["primary_objective"],
        "generated": generated,
        "posterior_q_at_least_half": q_eligible,
        "actual_top16": top16, "actual_selected": chosen,
        "blind_arm_q_layer_is_unexecuted_counterfactual": rule == "blind",
        "best_generated_safe_hv_loss_stage": loss_stage,
        "best_generated_safe_hv_design": (list(proposal.pool_designs[int(best)])
                                          if gain[int(best)] > tolerance else None),
        "selected_design": list(proposal.pool_designs[selected]),
        "selected_true_violation_probability": float(true_p[selected]),
        "selected_true_chance_infeasible": bool(true_p[selected] > alpha),
        "selected_posterior_q": float(q[selected]),
        "selected_predicted_violation_probability":
            float(risk_prediction["probability"][selected]),
    }


def analyze_arm(source, problem, seed, rule, output):
    source, output = Path(source), Path(output)
    if output.exists():
        raise FileExistsError(output)
    protocol, _, benchmark = _check_arm(source, problem, seed, rule)
    events = _events(source)
    config = SequentialKGConfig(**protocol["config"])
    stats = ReplicateStatistics()
    responses = events["responses"]
    for call, row in enumerate(responses):
        if (row["completed"] != call + 1 or row["attempted"] != call + 1
                or row["phase"] != ("initialization" if call < 128 else "learning")
                or len(row["values"]) != 1):
            raise ValueError(f"{source}: response sequence differs at {call}")
        if call < 128:
            _append(stats, row)
    model_state = None
    candidate_seed = np.random.SeedSequence(seed).spawn(len(STREAM_ROLES))[
        STREAM_ROLES.index("candidate")]
    candidate_rng = np.random.default_rng(candidate_seed)
    periodic = []
    for call in range(128, 257):
        saved_model = events["model"][call]
        model_state, _ = _update_models(
            stats, benchmark.domain, config, call, model_state,
            fixed_risk_amplitude=saved_model["risk"]["selected_feature_amplitude"])
        _check_model(model_state, saved_model, call)
        objectives, risk = model_state
        designs, _, counts, means, _, violations = _arrays(stats, benchmark.domain)
        proposal = propose_candidates(
            benchmark.domain, designs, means, violations / counts, objectives, risk,
            candidate_rng, alpha=protocol["alpha"], n_global=config.global_proposals,
            n_guided=config.guided_proposals, archive_cap=config.archive_cap,
            n_paths=config.search_paths, origin_rule="sample_min", weight_rule="standard",
            candidate_rule=config.candidate_rule, reference=protocol["reference"],
            max_selected=config.max_selected,
            validation_replications=config.validation_replications, delta=config.delta)
        _check_candidate(proposal, events["candidate"][call], call)
        action = events["action_scores"][call]
        response = responses[call]
        if (action["calls"] != call or tuple(action["selected_design"]) != tuple(response["design"])
                or (action["selected_type"] == "repeat") != (tuple(response["design"]) in designs)):
            raise ValueError(f"{source}: action/response disagree at {call}")
        if (call - 127) % 4 == 0:
            logged = action["periodic_lcb_allocation"]
            original = tuple(logged["original_action_design"])
            original_index = proposal.pool_designs.index(original)
            if rule == "blind":
                selected, recomputed = _periodic_lcb_action(
                    proposal, objectives, call - 127)
            else:
                selected, recomputed = _risk_aware_periodic_lcb_action(
                    proposal, objectives, risk, call - 127, protocol["alpha"],
                    original_index)
            _matching(recomputed, {key: logged[key] for key in recomputed},
                      f"periodic action {call}")
            if (tuple(proposal.pool_designs[selected]) != tuple(action["selected_design"])
                    or logged["action_changed"] != (selected != original_index)):
                raise ValueError(f"{source}: periodic selection differs at {call}")
            periodic.append(_funnel(
                proposal, recomputed, risk, designs, benchmark,
                protocol["reference"], protocol["alpha"], rule, call))
        _append(stats, response)
        if (call - 127) % 32 == 0:
            print(json.dumps({"problem": problem, "seed": seed, "rule": rule,
                              "replayed_learning_steps": call - 127}), flush=True)
    if len(periodic) != 32 or stats.n_observations != 257:
        raise ValueError(f"{source}: periodic sequence incomplete")
    checkpoint = json.loads((source / "checkpoint.json").read_text(encoding="utf-8"))
    if checkpoint["completed"] != 257 or checkpoint["stage"] != "ready":
        raise ValueError(f"{source}: final checkpoint differs")
    _matching(checkpoint["rng_states"]["candidate"], candidate_rng.bit_generator.state,
              "final candidate RNG state")
    stages = ("generated", "posterior_q_at_least_half", "actual_top16", "actual_selected")
    by_primary = {}
    for objective in (1, 2):
        rows = [row for row in periodic if row["primary_objective"] == objective]
        by_primary[str(objective)] = {
            "steps": len(rows),
            "steps_with_true_safe_positive_hv": {
                name: sum(row[name]["true_safe_positive_hv_count"] > 0 for row in rows)
                for name in stages},
            "selected_true_chance_infeasible": sum(
                row["selected_true_chance_infeasible"] for row in rows),
            "selected_true_unsafe_despite_q_at_least_half": sum(
                row["selected_true_chance_infeasible"] and
                row["selected_posterior_q"] >= .5 for row in rows),
        }
    result = {
        "source": str(source), "problem": problem, "seed": seed, "rule": rule,
        "new_physical_responses": 0, "replayed_candidate_steps": 129,
        "replayed_periodic_steps": 32,
        "funnel": {name: {
            "steps_with_true_safe_positive_hv": sum(
                row[name]["true_safe_positive_hv_count"] > 0 for row in periodic),
            "total_true_safe_positive_hv_candidates": sum(
                row[name]["true_safe_positive_hv_count"] for row in periodic),
        } for name in stages},
        "selected_true_chance_infeasible": sum(
            row["selected_true_chance_infeasible"] for row in periodic),
        "selected_true_unsafe_despite_q_at_least_half": sum(
            row["selected_true_chance_infeasible"] and row["selected_posterior_q"] >= .5
            for row in periodic),
        "by_primary_objective": by_primary,
        "best_generated_safe_hv_loss_stage": dict(Counter(
            row["best_generated_safe_hv_loss_stage"] for row in periodic)),
        "periodic_steps": periodic,
        "interpretation": "Analytic Tan truth is used only after exact replay of the saved candidate pool and periodic action. Each marginal HV gain uses the true-safe evaluated archive immediately before that action. The blind arm's q>=0.5 layer is an unexecuted counterfactual and does not enter loss-stage attribution; its selected-unsafe-with-q>=0.5 count is only a post hoc prediction label. No counterfactual physical response or terminal validation is claimed.",
    }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("problem", choices=("RZDT1", "RZDT2", "RZDT5"))
    parser.add_argument("seed", type=int)
    parser.add_argument("rule", choices=("blind", "feasible"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = analyze_arm(_resolve(args.source), args.problem, args.seed,
                         args.rule, args.output)
    print(json.dumps({key: result[key] for key in (
        "problem", "seed", "rule", "new_physical_responses", "funnel",
        "selected_true_chance_infeasible", "selected_true_unsafe_despite_q_at_least_half",
        "best_generated_safe_hv_loss_stage")}))


if __name__ == "__main__":
    main()
