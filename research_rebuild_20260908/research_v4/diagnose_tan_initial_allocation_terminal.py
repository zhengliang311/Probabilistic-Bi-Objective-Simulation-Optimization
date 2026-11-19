"""Post-response, zero-simulation terminal diagnosis for the v4.9 Tan study.

The ``select`` command saves all 18 posterior-selected sets using only logged
responses. ``score`` requires every selection before consulting analytic Tan
truth. No validation response is drawn; the 512-replication rule enters only
through its binomial retention probability during model selection.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from .adaptive_b_g0_step import _StandardizedG0Risk, _history, _prefix_stats
from .analyze_tan_initial_allocation import _preflight
from .conditional_knowledge_gradient import _draw_paths
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import _arrays
from .objective_models import fit_objective, update_objective
from .run_tan_initial_allocation import (ARM_CODES, ARMS, BLOCKS, OUTPUT_ROOT,
                                         PROBLEM_CODES, REFERENCES, ROOT)
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import (greedy_terminal_selection_active, hypervolume_2d,
                       validation_cutoff)


SELECTION_ROOT = ROOT / "outputs/tan_initial_allocation_terminal_20261004"
REPORT = ROOT / "reviews/tan_initial_allocation_terminal_diagnostic_20260928.md"
TERMINAL_STREAM = 20261007
PATHS = 128
K = 8
N_VALIDATION = 512
ALPHA = DELTA = .05


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _selection_path(root, problem, seed, arm):
    return Path(root) / f"{problem}_{seed}" / f"{arm}.json"


def _rows(saved_arm):
    initial = list(saved_arm["initial"])
    learning = [{"call": response["call"], "design": response["design"],
                 "response": response["response"]}
                for _, response in saved_arm["actions"]]
    return initial + learning


def _fit_g0_terminal_models(rows, domain):
    """Match the action model schedule: objective anchor 128, update to 160."""
    stats, observations = _history(rows, domain)
    if stats.n_observations != 160:
        raise ValueError("terminal model requires exactly 160 complete responses")
    anchor = _prefix_stats(observations, 128)
    _, anchor_x, anchor_n, anchor_mean, anchor_sse, _ = _arrays(anchor, domain)
    designs, x, counts, means, sse, _ = _arrays(stats, domain)
    objectives = tuple(update_objective(
        fit_objective(anchor_x, anchor_n, anchor_mean[:, j], anchor_sse[:, j],
                      residual=True, ard=False),
        x, counts, means[:, j], sse[:, j], refit=False)
        for j in range(2))
    response_designs = [row.design for row in observations]
    response_x = np.asarray([domain.normalize(point) for point in response_designs])
    g = np.asarray([row.constraint for row in observations])
    continuous = fit_constraint_risk(response_x, response_designs, g,
                                     residual=False, heteroscedastic=False)
    if not all(model.diagnostics["converged"] for model in objectives) or not continuous.diagnostics["converged"]:
        raise RuntimeError("post-response terminal model did not converge")
    return designs, x, objectives, _StandardizedG0Risk(continuous)


def _model_select(saved_arm, problem, seed, arm):
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    designs, x, objectives, risk = _fit_g0_terminal_models(_rows(saved_arm), domain)
    predictions = [model.predict(x) for model in objectives]
    risk_prediction = risk.predict(x, covariance=True)
    rng = np.random.default_rng(np.random.SeedSequence(
        [TERMINAL_STREAM, PROBLEM_CODES[problem], seed, ARM_CODES[arm]]))
    objective_paths = np.stack([
        _draw_paths(row["mean"], row["covariance"], rng, PATHS)
        for row in predictions], axis=2)
    risk_paths = ndtr(_draw_paths(risk_prediction["latent_mean"],
                                risk_prediction["covariance"], rng, PATHS))
    answer = greedy_terminal_selection_active(
        objective_paths, risk_paths, REFERENCES[problem], max_selected=K,
        n_validation=N_VALIDATION, alpha=ALPHA, delta=DELTA)
    selected = [list(designs[int(index)]) for index in answer.indices]
    return {
        "problem": problem, "geometry_seed": seed, "allocation": arm,
        "response_stream": 20261004, "terminal_stream": TERMINAL_STREAM,
        "complete_responses": 160, "candidate_rule": "evaluated_designs_only",
        "terminal_paths": PATHS, "max_selected": K,
        "hypothetical_validation_replications": N_VALIDATION,
        "alpha": ALPHA, "delta": DELTA, "validation_cutoff": int(answer.cutoff),
        "archive_designs": [list(point) for point in designs],
        "selected_indices": answer.indices.tolist(),
        "selected_designs": selected,
        "model_expected_retained_hv": float(answer.utility_trajectory[-1]),
        "actual_validation_calls": 0,
    }


def _check_selection(selection, saved_arm, problem, seed, arm):
    archive = list(dict.fromkeys(tuple(row["design"]) for row in _rows(saved_arm)))
    indices = selection["selected_indices"]
    if (selection["problem"] != problem or selection["geometry_seed"] != seed
            or selection["allocation"] != arm or selection["complete_responses"] != 160
            or selection["candidate_rule"] != "evaluated_designs_only"
            or selection["terminal_stream"] != TERMINAL_STREAM
            or selection["terminal_paths"] != PATHS
            or selection["max_selected"] != K
            or selection["hypothetical_validation_replications"] != N_VALIDATION
            or selection["validation_cutoff"] != validation_cutoff(N_VALIDATION, ALPHA, DELTA, K)
            or selection["actual_validation_calls"] != 0
            or selection["archive_designs"] != [list(point) for point in archive]
            or len(indices) > K or len(set(indices)) != len(indices)
            or any(type(index) is not int or not 0 <= index < len(archive)
                   for index in indices)
            or selection["selected_designs"] != [list(archive[index]) for index in indices]):
        raise ValueError(f"{problem}/{seed}/{arm}: saved terminal selection differs")


def select_all(source=OUTPUT_ROOT, destination=SELECTION_ROOT):
    """Save every model set before any analytic evaluator label is requested."""
    _, blocks = _preflight(source)
    selected = []
    for block in blocks:
        problem, seed = block["problem"], block["geometry_seed"]
        for arm in ARMS:
            path = _selection_path(destination, problem, seed, arm)
            if path.exists():
                record = _read(path)
            else:
                record = _model_select(block["arms"][arm], problem, seed, arm)
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("x", encoding="utf-8") as stream:
                    json.dump(record, stream, ensure_ascii=False, indent=2)
                    stream.write("\n")
            _check_selection(record, block["arms"][arm], problem, seed, arm)
            selected.append(record)
    return {"saved_model_sets": len(selected), "physical_calls_added": 0,
            "actual_validation_calls": 0,
            "selected_sizes": [len(row["selected_indices"]) for row in selected]}


def _oracle_k_hv(objectives, reference, max_selected=K):
    """Exact best ≤K true-known 2D hypervolume among an evaluated archive."""
    reference = np.asarray(reference, dtype=float)
    points = np.asarray(objectives, dtype=float).reshape(-1, 2)
    points = points[np.all(points < reference, axis=1)]
    if not len(points):
        return 0.
    points = np.unique(points, axis=0)
    dominates = (np.all(points[:, None, :] <= points[None, :, :], axis=2)
                 & np.any(points[:, None, :] < points[None, :, :], axis=2))
    front = points[~dominates.any(axis=0)]
    front = front[np.argsort(front[:, 0])]
    x, y = front.T
    n = len(front)
    dp = np.full((min(max_selected, n) + 1, n), -np.inf)
    dp[1] = (reference[0] - x) * (reference[1] - y)
    for count in range(2, len(dp)):
        for j in range(count - 1, n):
            dp[count, j] = np.max(dp[count - 1, :j]
                                  + (reference[0] - x[j]) * (y[:j] - y[j]))
    return float(np.max(dp[1:]))


def _score_selection(selection, benchmark, reference, front_hv):
    archive = [tuple(point) for point in selection["archive_designs"]]
    chosen = [tuple(point) for point in selection["selected_designs"]]
    feasible_archive = [point for point in archive
                        if benchmark.violation_probability(point) <= ALPHA]
    feasible_chosen = [point for point in chosen
                       if benchmark.violation_probability(point) <= ALPHA]
    archive_y = [benchmark.mean_response(point)[:2] for point in feasible_archive]
    chosen_y = [benchmark.mean_response(point)[:2] for point in feasible_chosen]
    selected_hv = hypervolume_2d(chosen_y, reference)
    oracle_k = _oracle_k_hv(archive_y, reference)
    all_visited = hypervolume_2d(archive_y, reference)
    if not (selected_hv >= -1e-10 and selected_hv <= oracle_k + 1e-10
            and oracle_k <= all_visited + 1e-10):
        raise ValueError("terminal set exceeds its true-known evaluated archive bound")
    return {
        "selected_count": len(chosen), "selected_true_feasible": len(feasible_chosen),
        "selected_true_infeasible": len(chosen) - len(feasible_chosen),
        "selected_severely_infeasible": sum(
            benchmark.violation_probability(point) > .10 for point in chosen),
        "selected_true_feasible_hv_ratio": selected_hv / front_hv,
        "evaluated_oracle_k8_hv_ratio": oracle_k / front_hv,
        "evaluated_all_true_feasible_hv_ratio": all_visited / front_hv,
        "gap_to_evaluated_oracle_k8_ratio": max(0., oracle_k - selected_hv) / front_hv,
        "k8_capacity_gap_ratio": max(0., all_visited - oracle_k) / front_hv,
        "selected_designs": selection["selected_designs"],
    }


def score_all(source=OUTPUT_ROOT, selections=SELECTION_ROOT):
    """Consult Tan truth only after all 18 saved model selections validate."""
    _, blocks = _preflight(source)
    records = []
    for block in blocks:
        problem, seed = block["problem"], block["geometry_seed"]
        for arm in ARMS:
            record = _read(_selection_path(selections, problem, seed, arm))
            _check_selection(record, block["arms"][arm], problem, seed, arm)
            records.append(record)
    results = []
    for block in blocks:
        problem, seed = block["problem"], block["geometry_seed"]
        benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
        reference = REFERENCES[problem]
        front_hv = hypervolume_2d(
            [benchmark.mean_response(point)[:2]
             for point in benchmark.reference_designs()], reference)
        arms = {}
        for arm in ARMS:
            selection = _read(_selection_path(selections, problem, seed, arm))
            arms[arm] = _score_selection(selection, benchmark, reference, front_hv)
        results.append({"problem": problem, "geometry_seed": seed,
                        "reference": list(reference), "arms": arms})
    return {"source_physical_calls": 2112, "physical_calls_added": 0,
            "actual_validation_calls": 0, "hypothetical_validation_replications": 512,
            "validation_cutoff": validation_cutoff(), "blocks": results}


def markdown(result):
    lines = ["# Tan 初始评价分配的事后终端选集诊断", "",
             "以每臂 160 次历史拟合现行等向目标与 G0 风险模型，在已访问设计中"
             "用 128 条联合后验路径选择至多 8 点。18 套模型选集先保存，随后才"
             "读取 Tan 解析真值。新增仿真评价和实际独立验证均为 0；512 次验证"
             "仅用于模型选集中的解析留存概率。", "",
             "| 问题/序列 | 臂 | 选点/真可行 | 选集真可行 HV/真前沿 | "
             "已访问真值知晓 K8 上界 | 上界差 | K8 容量差 |", 
             "|---|---|---:|---:|---:|---:|---:|"]
    for block in result["blocks"]:
        label = f"{block['problem']}/{str(block['geometry_seed'])[-2:]}"
        for arm in ARMS:
            row = block["arms"][arm]
            lines.append(
                f"| {label} | {arm} | {row['selected_count']}/"
                f"{row['selected_true_feasible']} | "
                f"{row['selected_true_feasible_hv_ratio']:.3f} | "
                f"{row['evaluated_oracle_k8_hv_ratio']:.3f} | "
                f"{row['gap_to_evaluated_oracle_k8_ratio']:.3f} | "
                f"{row['k8_capacity_gap_ratio']:.3f} |")
    lines += ["", "真值知晓 K8 上界仅在本臂已访问设计内事后求得，"
              "不是可实施的模型策略；容量差是全部已访问真可行设计的超体积与"
              "该 K8 上界之差。选集真可行超体积由解析真值事后计算，尚未进行"
              "独立验证，因此不是经验证的最终推荐性能。", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("select", "score"))
    parser.add_argument("--source", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--destination", type=Path, default=SELECTION_ROOT)
    args = parser.parse_args()
    if args.command == "select":
        print(json.dumps(select_all(args.source, args.destination)))
    else:
        result = score_all(args.source, args.destination)
        output = args.destination / "terminal_diagnosis.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        with REPORT.open("x", encoding="utf-8") as stream:
            stream.write(markdown(result))
        print(json.dumps({"blocks": len(result["blocks"]),
                          "physical_calls_added": 0, "actual_validation_calls": 0}))


if __name__ == "__main__":
    main()
