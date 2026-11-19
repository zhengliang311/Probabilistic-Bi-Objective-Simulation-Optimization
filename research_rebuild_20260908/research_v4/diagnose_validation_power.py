"""Post hoc true-oracle validation power for a saved Tan RZDT2 state.

Analytic truth is used only here, never in the learning or terminal selector.
The saved candidate pools are replayed without simulator calls.
"""

import argparse
from itertools import product
from pathlib import Path

import numpy as np
from scipy.stats import binom

from .diagnose_two_hop_candidates import diagnose as replay_pools
from .fixed_search import write_json
from .tan_benchmarks import TanBenchmark
from .terminal import (greedy_terminal_selection, hypervolume_2d,
                       retained_hypervolume_paths, validation_cutoff)


def _expected_hv(objectives, retention, indices, reference):
    return float(retained_hypervolume_paths(
        objectives[None, indices, :], retention[None, indices], reference)[0])


def _pass_probability(objectives, retention, indices, reference, target):
    """Enumerate the at most 2**8 independent validation outcomes."""
    result = 0.0
    selected = np.asarray(indices, dtype=int)
    for mask in product((False, True), repeat=len(selected)):
        keep = np.asarray(mask, dtype=bool)
        probability = np.prod(np.where(keep, retention[selected], 1 - retention[selected]))
        if hypervolume_2d(objectives[selected[keep]], reference) >= target:
            result += float(probability)
    return result


def _oracle_greedy(pool, benchmark, reference, *, alpha, delta, k, n_validation,
                   cutoff, front_hv):
    objectives = np.asarray([benchmark.mean_response(point)[:2] for point in pool])
    risks = np.asarray([benchmark.violation_probability(point) for point in pool])
    retention = (risks <= alpha) * binom.cdf(cutoff, n_validation, risks)
    selection = greedy_terminal_selection(
        objectives[None, :, :], risks[None, :], reference, max_selected=k,
        n_validation=n_validation, alpha=alpha, delta=delta)
    indices = selection.indices
    expected = _expected_hv(objectives, retention, indices, reference)
    all_expected = _expected_hv(objectives, retention, np.arange(len(pool)), reference)
    all_deterministic = hypervolume_2d(objectives[risks <= alpha], reference)
    return {
        "pool_size": len(pool),
        "true_oracle_greedy_designs": [list(pool[i]) for i in indices],
        "greedy_expected_retained_hv": expected,
        "greedy_expected_retained_hv_ratio": expected / front_hv,
        "greedy_prevalidation_hv_ratio":
            hypervolume_2d(objectives[indices], reference) / front_hv,
        "all_candidate_expected_retained_hv": all_expected,
        "all_candidate_expected_retained_hv_ratio": all_expected / front_hv,
        "all_candidate_prevalidation_hv_ratio": all_deterministic / front_hv,
    }, objectives, risks, retention, indices


def _deterministic_front_optimum(objectives, reference, k):
    """Exact K-point area optimum for x-ascending, y-descending 2D front."""
    n = len(objectives)
    if not (np.all(np.diff(objectives[:, 0]) > 0)
            and np.all(np.diff(objectives[:, 1]) < 0)):
        raise ValueError("reference front must be monotone")
    scores = np.full((k + 1, n), -np.inf)
    previous = np.full((k + 1, n), -1, dtype=int)
    scores[1] = 0.0
    for count in range(2, k + 1):
        for i in range(n):
            for j in range(i):
                candidate = (scores[count - 1, j]
                             + (objectives[i, 0] - objectives[j, 0])
                             * (reference[1] - objectives[j, 1]))
                if candidate > scores[count, i]:
                    scores[count, i], previous[count, i] = candidate, j
    last_scores = (scores[k]
                   + (reference[0] - objectives[:, 0])
                   * (reference[1] - objectives[:, 1]))
    last = int(np.argmax(last_scores))
    indices = [last]
    for count in range(k, 1, -1):
        last = int(previous[count, last])
        indices.append(last)
    return np.asarray(indices[::-1], dtype=int)


def diagnose(source, output, *, expected_calls=257):
    source, output = Path(source), Path(output)
    if output.exists():
        raise FileExistsError(output)
    replay = replay_pools(source, None, expected_calls=expected_calls, return_pools=True)
    state = replay["state"]
    protocol, config = state["protocol"], state["config"]
    if protocol["metadata"].get("problem") != "RZDT2":
        raise ValueError("this analytic oracle diagnostic is for RZDT2")
    benchmark = TanBenchmark("RZDT2", dimension=len(protocol["domain_levels"]))
    reference = np.asarray(protocol["reference"], dtype=float)
    alpha, k, n_validation, delta = (protocol["alpha"], config.max_selected,
                                      config.validation_replications, config.delta)
    cutoff = validation_cutoff(n_validation, alpha, delta, k)
    front = benchmark.reference_designs()
    front_hv = hypervolume_2d(
        [benchmark.mean_response(point)[:2] for point in front], reference)
    pools = {"archive": tuple(state["designs"]), **replay["pools"]}
    results = {}
    for name, pool in pools.items():
        results[name] = _oracle_greedy(
            pool, benchmark, reference, alpha=alpha, delta=delta, k=k,
            n_validation=n_validation, cutoff=cutoff, front_hv=front_hv)[0]
    front_result, objectives, risks, retention, greedy = _oracle_greedy(
        front, benchmark, reference, alpha=alpha, delta=delta, k=k,
        n_validation=n_validation, cutoff=cutoff, front_hv=front_hv)
    optimal = _deterministic_front_optimum(objectives, reference, k)
    target = 0.9 * front_hv
    front_result.update(
        greedy_probability_retained_hv_at_least_90pct=
            _pass_probability(objectives, retention, greedy, reference, target),
        deterministic_hv_optimal_designs=[list(front[i]) for i in optimal],
        deterministic_hv_optimal_prevalidation_ratio=
            hypervolume_2d(objectives[optimal], reference) / front_hv,
        deterministic_hv_optimal_expected_retained_ratio=
            _expected_hv(objectives, retention, optimal, reference) / front_hv,
        deterministic_hv_optimal_probability_retained_hv_at_least_90pct=
            _pass_probability(objectives, retention, optimal, reference, target),
        front_design_retention=[{
            "first_coordinate": point[0], "true_violation_probability": float(risks[i]),
            "validation_retention_probability": float(retention[i])}
            for i, point in enumerate(front)])
    result = {
        "source": str(source), "saved_calls": expected_calls,
        "new_physical_calls": 0, "reference": reference.tolist(),
        "max_selected": k, "n_validation": n_validation, "alpha": alpha,
        "delta": delta, "validation_cutoff": cutoff, "full_true_front_hv": front_hv,
        "front": front_result, "pools": results,
        "method": "Tan analytic truth is post hoc only. Independent binomial validation retention is integrated exactly for each fixed set; the true-oracle K8 sets use greedy selection. Only the deterministic-HV-optimal true-front K8 set uses exact dynamic programming. Pass probabilities enumerate 2**8 retention outcomes. Full-pool expectations bound K8 from above but generally are not K8-achievable.",
    }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-calls", type=int, default=257)
    args = parser.parse_args()
    result = diagnose(args.source, args.output, expected_calls=args.expected_calls)
    print({"full_true_front_hv": result["full_true_front_hv"],
           "front_oracle_k8_expected_ratio":
               result["front"]["greedy_expected_retained_hv_ratio"],
           "front_oracle_k8_pass_probability":
               result["front"]["greedy_probability_retained_hv_at_least_90pct"],
           "pool_oracle_expected_ratios":
               {name: row["greedy_expected_retained_hv_ratio"]
                for name, row in result["pools"].items()}})


if __name__ == "__main__":
    main()
