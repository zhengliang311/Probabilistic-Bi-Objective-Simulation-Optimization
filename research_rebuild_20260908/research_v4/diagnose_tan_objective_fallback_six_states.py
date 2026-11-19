"""Pre-response objective-area fallback on six saved Tan initial states.

All model decisions are written before the separate analytic-truth report.
There are no additional simulator calls. P0 KG comes from saved decisions;
P1 KG is recomputed with the same action and Monte Carlo budgets.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr

from .adaptive_b_g0_step import _history, action_rngs
from .conditional_knowledge_gradient import _draw_paths, conditional_path_kg
from .diagnose_knowledge_gradient import choose_actions, terminal_leave_one_out_support
from .diagnose_tan_adaptive_crossed_pool_risk import ROOT, STREAM, _models
from .diagnose_tan_shared_frontier_extrapolation import ARMS, _pools
from .diagnose_tan_zero_support_risk_action import objective_single_point_area
from .fixed_search import _json
from .g0_continuous_kg_pilot import (augment_continuous_with_incumbent,
                                     continuous_path_kg, evaluate_continuous_sets)
from .incumbent_policy import augment_with_incumbent
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .tan_benchmarks import TanBenchmark
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import greedy_terminal_selection_active


OUT = ROOT / "outputs/tan_objective_fallback_six_states_20260930"
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}


def _ordinary_p1_kg(pool, objectives, risk, observed, problem, arm_seed, policy,
                    reference):
    """Recompute the ordinary 16-action independent paired KG on P1."""
    started = perf_counter()
    domain = TanBenchmark(problem).domain
    x = np.asarray([domain.normalize(point) for point in pool])
    objective_predictions = [model.predict(x) for model in objectives]
    risk_prediction = risk.predict(x, covariance=True)
    means = np.column_stack([row["mean"] for row in objective_predictions])
    covariance = np.stack([row["covariance"] for row in objective_predictions])
    noise = np.column_stack([row["noise_variance"] for row in objective_predictions])
    mean_h, covariance_h = risk_prediction["latent_mean"], risk_prediction["covariance"]
    rngs = action_rngs(STREAM, PROBLEM_CODES[problem], arm_seed, policy, 1)
    n_paths, n_fantasies, n_eval = 128, 8, 2048
    selection_draws = {
        "base_objectives": np.stack([
            _draw_paths(means[:, j], covariance[j], rngs["selection"], n_paths)
            for j in range(2)], axis=2),
        "base_risk": _draw_paths(mean_h, covariance_h, rngs["selection"], n_paths),
        "objective_auxiliary": rngs["selection"].standard_normal((n_paths, 2)),
        "risk_auxiliary": rngs["selection"].standard_normal(n_paths),
        "risk_truncation_uniforms": rngs["selection"].random(n_paths),
    }
    terminal = dict(max_selected=8, n_validation=512, alpha=.05, delta=.05)
    support = terminal_leave_one_out_support(
        selection_draws["base_objectives"], ndtr(selection_draws["base_risk"]),
        reference, terminal_selector=greedy_terminal_selection_active, **terminal)
    actions = choose_actions(x, means, risk_prediction["probability"], observed,
                             alpha=.05, terminal_support=support)
    labels = {row["action_index"]: row["type"] for row in actions}
    parameters = dict(objective_means=means, objective_covariances=covariance,
                      noise_variances=noise, risk_mean=mean_h,
                      risk_covariance=covariance_h,
                      action_indices=np.asarray([row["action_index"] for row in actions], dtype=int),
                      reference=reference)
    if policy == "B":
        selection = conditional_path_kg(
            **parameters, rng=rngs["selection"], fantasy_rng=rngs["fantasy"],
            n_paths=n_paths, n_fantasies=n_fantasies,
            set_scoring="explicit", terminal_selector=greedy_terminal_selection_active,
            selection_draws=selection_draws, **terminal)
        for row in selection["actions"]:
            row["type"] = labels[row["action_index"]]
        selection = augment_with_incumbent(selection)
        evaluation = evaluate_policy_prefixes(
            **parameters,
            saved_calculation={**selection, "actions_ranked": selection["actions"]},
            rng=rngs["evaluation"], prefixes=(n_fantasies,), n_paths=n_eval, **terminal)
        scores = evaluation["prefixes"][0]["actions_ranked"]
    else:
        selection = continuous_path_kg(
            **parameters, selection_rng=rngs["selection"], fantasy_rng=rngs["fantasy"],
            sigma=risk_prediction["noise_sd"], n_paths=n_paths,
            n_fantasies=n_fantasies, selection_draws=selection_draws, **terminal)
        for row in selection["actions"]:
            row["type"] = labels[row["action_index"]]
        selection = augment_continuous_with_incumbent(selection)
        evaluation = evaluate_continuous_sets(
            **parameters, saved=selection, rng=rngs["evaluation"],
            sigma=risk_prediction["noise_sd"], n_paths=n_eval, **terminal)
        scores = evaluation["actions"]
    gains = np.asarray([row["paired_gain"] for row in scores])
    winner = min(scores, key=lambda row: (-row["paired_gain"], row["action_index"]))
    index = int(winner["action_index"])
    return {"all_paired_gains_exactly_zero": bool(np.all(gains == 0.)),
            "paired_gain_min": float(gains.min()), "paired_gain_max": float(gains.max()),
            "ordinary_winner": list(pool[index]),
            "ordinary_winner_type": "repeat" if observed[index] else "new",
            "ordinary_winner_rule": "max_paired_gain_tie_lowest_pool_index",
            "terminal_support_size": len(support["indices"]),
            "ordinary_action_count": len(actions),
            "seconds": perf_counter()-started}


def model_decision(problem, arm_seed):
    started = perf_counter()
    arm = ROOT / f"outputs/tan_adaptive_learning_{STREAM}/{problem}_{arm_seed}"
    protocol = json.loads((arm / "shared/protocol.json").read_text(encoding="utf-8"))
    reference = tuple(json.loads((Path(protocol["source"]) / "protocol.json").read_text(
        encoding="utf-8"))["reference"])
    rows = [json.loads(line) for line in
            (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    if len(rows) != 128:
        raise ValueError("expected 128 common pre-response calls")
    domain = TanBenchmark(problem).domain
    objectives, risks = _models(rows, domain)
    pools = _pools(arm, problem, arm_seed, objectives, risks, rows, reference)
    stats, _ = _history(rows, domain)
    cells = {}
    for pool_name, pool in pools.items():
        policy = pool_name[-2:] if pool_name.endswith("G0") else "B"
        old = np.asarray([point in stats.by_design for point in pool])
        x = np.asarray([domain.normalize(point) for point in pool])
        predicted = [model.predict(x) for model in objectives]
        area = objective_single_point_area(predicted, reference)
        shortlist = []
        for name, mask in (("new", ~old), ("repeat", old)):
            ranked = np.flatnonzero(mask)
            ranked = ranked[np.lexsort((ranked, -area[ranked]))][:8]
            shortlist.extend((int(i), name) for i in ranked)
        objective_index, objective_type = min(shortlist, key=lambda pair: (-area[pair[0]], pair[0]))
        if pool_name.startswith("P0"):
            original = json.loads((arm / policy / "decision_129.json").read_text(encoding="utf-8"))
            kg = {**original["acquisition"]["all_zero_paired_evidence"],
                  "ordinary_winner": original["selected_design"],
                  "ordinary_winner_type": original["selected_type"],
                  "ordinary_winner_rule": "saved_original_action",
                  "terminal_support_size": len(original["terminal_support"]["indices"]),
                  "ordinary_action_count": len(original["actions"]),
                  "seconds": sum(original["seconds"].values())}
        else:
            kg = _ordinary_p1_kg(pool, objectives, risks[policy], old,
                                 problem, arm_seed, policy, reference)
        cells[pool_name] = {
            "pool_size": len(pool), "ordinary_kg": kg,
            "fallback_triggered": kg["all_paired_gains_exactly_zero"],
            "objective_area_winner": list(pool[objective_index]),
            "objective_area_winner_type": objective_type,
            "objective_area": float(area[objective_index]),
            "shortlist_new": sum(name == "new" for _, name in shortlist),
            "shortlist_repeat": sum(name == "repeat" for _, name in shortlist),
            "ordinary_winner_objective_area": float(area[pool.index(tuple(kg["ordinary_winner"]))]),
        }
    return {"problem": problem, "arm_seed": arm_seed, "response_stream": STREAM,
            "training_responses": 128, "new_physical_calls": 0,
            "reference": reference, "selection_paths": 128,
            "fantasies_per_action": 8, "independent_evaluation_paths": 2048,
            "shortlist_limit_by_type": 8, "cells": cells,
            "model_decision_seconds": perf_counter()-started}


def posthoc_truth(decision):
    problem = decision["problem"]
    reference = np.asarray(decision["reference"])
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    rows = {}
    for name, cell in decision["cells"].items():
        result = {}
        for role, point in (("fallback", cell["objective_area_winner"]),
                            ("ordinary", cell["ordinary_kg"]["ordinary_winner"])):
            y = benchmark.mean_response(tuple(point))[:2]
            p = benchmark.violation_probability(tuple(point))
            result[role] = {"design": point, "true_objective_means": list(y),
                            "true_violation_probability": float(p),
                            "true_safe": bool(p <= .05),
                            "true_reference_area": float(np.prod(np.maximum(
                                reference-np.asarray(y), 0.)))}
        rows[name] = result
    return {"model_decision_file": f"{problem}_{decision['arm_seed']}_model.json",
            "new_physical_calls": 0, "cells": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    parser.add_argument("--problem", choices=tuple(PROBLEM_CODES))
    parser.add_argument("--arm-seed", type=int)
    args = parser.parse_args()
    if (args.problem is None) != (args.arm_seed is None):
        parser.error("specify both --problem and --arm-seed, or neither")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    arms = ((args.problem, args.arm_seed),) if args.problem else ARMS
    for problem, arm_seed in arms:
        model_file = args.output_dir / f"{problem}_{arm_seed}_model.json"
        truth_file = args.output_dir / f"{problem}_{arm_seed}_truth.json"
        decision = model_decision(problem, arm_seed)
        with model_file.open("x", encoding="utf-8") as stream:
            json.dump(decision, stream, ensure_ascii=False, indent=2, default=_json)
            stream.write("\n")
        with truth_file.open("x", encoding="utf-8") as stream:
            json.dump(posthoc_truth(decision), stream, ensure_ascii=False, indent=2, default=_json)
            stream.write("\n")
        print(json.dumps({"state": f"{problem}/{arm_seed}",
                          "triggered": {key: cell["fallback_triggered"]
                                        for key, cell in decision["cells"].items()},
                          "seconds": decision["model_decision_seconds"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
