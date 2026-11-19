"""Check the ordinary paired KG trigger on the fixed P1+B candidate pool."""

import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr

from .adaptive_b_g0_step import action_rngs, _history
from .conditional_knowledge_gradient import _draw_paths, conditional_path_kg
from .diagnose_knowledge_gradient import choose_actions, terminal_leave_one_out_support
from .diagnose_tan_adaptive_crossed_pool_risk import ARM, ROOT, STREAM, _models
from .diagnose_tan_shared_frontier_extrapolation import _pools
from .fixed_search import _json
from .incumbent_policy import augment_with_incumbent
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .tan_benchmarks import TanBenchmark
from .terminal import greedy_terminal_selection_active


OUTPUT = ROOT / "outputs/tan_p1_b_kg_trigger_RZDT2_2026092714_20260930.json"
PROBLEM, SEED, REFERENCE = "RZDT2", 2026092714, (1.1, 1.1)


def run(arm=ARM):
    started = perf_counter()
    arm = Path(arm)
    rows = [json.loads(line) for line in
            (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    if len(rows) != 128:
        raise ValueError("expected only shared128 physical responses")
    domain = TanBenchmark(PROBLEM).domain
    objectives, risks = _models(rows, domain)
    pool = _pools(arm, PROBLEM, SEED, objectives, risks, rows,
                  REFERENCE)["P1_B"]
    x = np.asarray([domain.normalize(point) for point in pool])
    observed_stats, _ = _history(rows, domain)
    observed = np.asarray([point in observed_stats.by_design for point in pool])
    objective_predictions = [model.predict(x) for model in objectives]
    risk_prediction = risks["B"].predict(x, covariance=True)
    means = np.column_stack([row["mean"] for row in objective_predictions])
    covariance = np.stack([row["covariance"] for row in objective_predictions])
    noise = np.column_stack([row["noise_variance"] for row in objective_predictions])
    mean_h, covariance_h = (risk_prediction["latent_mean"],
                             risk_prediction["covariance"])
    rngs = action_rngs(STREAM, 2, SEED, "B", 1)
    n_paths, n_fantasies, n_eval = 128, 8, 2048
    selection_draws = {
        "base_objectives": np.stack([
            _draw_paths(means[:, j], covariance[j], rngs["selection"], n_paths)
            for j in range(2)], axis=2),
        "base_risk": _draw_paths(mean_h, covariance_h,
                                 rngs["selection"], n_paths),
        "objective_auxiliary": rngs["selection"].standard_normal((n_paths, 2)),
        "risk_auxiliary": rngs["selection"].standard_normal(n_paths),
        "risk_truncation_uniforms": rngs["selection"].random(n_paths),
    }
    terminal = dict(max_selected=8, n_validation=512, alpha=.05, delta=.05)
    support = terminal_leave_one_out_support(
        selection_draws["base_objectives"], ndtr(selection_draws["base_risk"]),
        REFERENCE, terminal_selector=greedy_terminal_selection_active, **terminal)
    actions = choose_actions(x, means, risk_prediction["probability"], observed,
                             alpha=.05, terminal_support=support)
    action_indices = np.asarray([row["action_index"] for row in actions], dtype=int)
    parameters = dict(objective_means=means, objective_covariances=covariance,
                      noise_variances=noise, risk_mean=mean_h,
                      risk_covariance=covariance_h, action_indices=action_indices,
                      reference=REFERENCE)
    selection = conditional_path_kg(
        **parameters, rng=rngs["selection"], fantasy_rng=rngs["fantasy"],
        n_paths=n_paths, n_fantasies=n_fantasies, selection_draws=selection_draws,
        set_scoring="explicit", terminal_selector=greedy_terminal_selection_active,
        **terminal)
    labels = {row["action_index"]: row["type"] for row in actions}
    for row in selection["actions"]:
        row["type"] = labels[row["action_index"]]
    selection = augment_with_incumbent(selection)
    evaluation = evaluate_policy_prefixes(
        **parameters, saved_calculation={**selection,
                                         "actions_ranked": selection["actions"]},
        rng=rngs["evaluation"], prefixes=(n_fantasies,), n_paths=n_eval,
        **terminal)
    scored = evaluation["prefixes"][0]["actions_ranked"]
    gains = np.asarray([row["paired_gain"] for row in scored])
    return {"problem": PROBLEM, "arm_seed": SEED, "response_stream": STREAM,
            "shared_training_responses": 128, "new_physical_calls": 0,
            "candidate_pool": "P1_B", "pool_size": len(pool),
            "settings": {"selection_paths": n_paths, "fantasies": n_fantasies,
                         "evaluation_paths": n_eval, **terminal},
            "terminal_support": support,
            "actions": [{"design": list(pool[row["action_index"]]),
                         "type": row["type"],
                         "paired_gain": row["paired_gain"],
                         "paired_gain_standard_error": row["paired_gain_standard_error"]}
                        for row in scored],
            "independent_all_paired_gains_exactly_zero": bool(np.all(gains == 0.)),
            "independent_paired_gain_min": float(gains.min()),
            "independent_paired_gain_max": float(gains.max()),
            "selection_baseline_utility": selection["baseline_utility"],
            "evaluation_baseline_utility": evaluation["baseline_utility"],
            "seconds": {"selection": selection["total_seconds"],
                        "evaluation": evaluation["total_seconds"],
                        "total": perf_counter()-started}}


def main():
    result = run()
    with OUTPUT.open("x", encoding="utf-8") as out:
        json.dump(result, out, ensure_ascii=False, indent=2, default=_json)
        out.write("\n")
    print(json.dumps({"all_zero": result["independent_all_paired_gains_exactly_zero"],
                      "gain_min": result["independent_paired_gain_min"],
                      "gain_max": result["independent_paired_gain_max"],
                      "seconds": result["seconds"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
