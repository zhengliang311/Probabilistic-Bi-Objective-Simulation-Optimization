"""Pareto differences from design lists extracted from completed Tan analyses.

Run on the research server. This diagnostic uses analytic means and risks,
performs no simulation, and does not enter search or recommendation selection.
"""

import argparse
import json
from fractions import Fraction
from pathlib import Path

import numpy as np

from .tan_stress_benchmarks import TanStressBenchmark


def coverage(reference_objectives, objectives):
    """Normalized minimization IGD+ and additive epsilon; empty sets undefined."""
    if not len(objectives):
        return {"igd_plus": None, "additive_epsilon": None,
                "per_front_igd_plus_gap": None, "per_front_epsilon_gap": None}
    difference = objectives[None, :, :] - reference_objectives[:, None, :]
    distances = np.linalg.norm(np.maximum(difference, 0.), axis=2)
    igd_gaps = distances.min(axis=1)
    epsilon_gaps = difference.max(axis=2).min(axis=1)
    return {"igd_plus": float(igd_gaps.mean()),
            "additive_epsilon": float(epsilon_gaps.max()),
            "per_front_igd_plus_gap": igd_gaps.tolist(),
            "per_front_epsilon_gap": epsilon_gaps.tolist()}


def score_designs(designs, benchmark, front):
    designs = list(dict.fromkeys(map(tuple, designs)))
    front_set = set(front)
    front_means = np.asarray([benchmark.mean_response(x)[:2] for x in front])
    lower, span = front_means.min(axis=0), np.ptp(front_means, axis=0)
    normalized_front = (front_means - lower) / span
    points, feasible_means = [], []
    for design in designs:
        means = np.asarray(benchmark.mean_response(design)[:2])
        risk = benchmark.violation_probability(design)
        feasible = risk <= benchmark.spec.max_violation_probability
        if feasible:
            feasible_means.append((means - lower) / span)
        dominators = [x for x, f in zip(front, front_means)
                      if np.all(f <= means) and np.any(f < means)]
        points.append({"design": list(design), "true_objectives": means.tolist(),
                       "true_violation_probability": risk, "true_feasible": feasible,
                       "exact_true_pareto": design in front_set,
                       "dominating_true_front_design": list(dominators[0]) if dominators else None,
                       "nearest_front_normalized_l2": float(np.linalg.norm(
                           normalized_front - (means - lower) / span, axis=1).min())})
    hits = sorted(set(designs) & front_set)
    return {"design_count": len(designs), "true_feasible_count": len(feasible_means),
            "exact_front_hit_count": len(hits), "exact_front_hits": [list(x) for x in hits],
            "exact_front_recall": len(hits) / len(front),
            "exact_front_precision": len(hits) / len(designs) if designs else None,
            "feasible_but_globally_dominated_count": sum(
                p["true_feasible"] and p["dominating_true_front_design"] is not None for p in points),
            **coverage(normalized_front, np.asarray(feasible_means)), "points": points}


def analyze(snapshot):
    if snapshot["physical_accounting"]["failed_or_unresolved_calls"] != 0:
        raise ValueError("the completed source analysis contains failed or unresolved calls")
    capacity = {row["name"]: row for row in snapshot["static_capacity_reference"]}
    benchmarks, fronts, arms = {}, {}, []
    for item in snapshot["arms"]:
        problem = item["problem"]
        benchmark = benchmarks.setdefault(problem, TanStressBenchmark(problem, "heteroscedastic_gaussian"))
        front = benchmark.reference_designs()
        front_means = np.asarray([benchmark.mean_response(x)[:2] for x in front])
        static = capacity[problem]
        if item["reference"] != [float(Fraction(x)) for x in static["reference_point_exact"]]:
            raise ValueError("the saved capacity reference uses a different HV reference point")
        fronts[problem] = {"true_front_count": len(front), "designs": [list(x) for x in front],
                           "objectives": front_means.tolist(),
                           "normalization_lower": front_means.min(axis=0).tolist(),
                           "normalization_span": np.ptp(front_means, axis=0).tolist(),
                           "hv_reference": item["reference"],
                           "best_eight_static_hv_over_full_front": float(static["H8_over_H_star"])}
        hv = item["hv"]
        arms.append({"problem": problem, "geometry_seed": item["geometry_seed"], "policy": item["policy"],
                     "visited": score_designs(item["visited_designs"], benchmark, front),
                     "recommended": score_designs(item["recommended_designs"], benchmark, front),
                     "returned": score_designs(item["returned_designs"], benchmark, front), "hv": hv,
                     "actual_returned_hv_over_best_eight_static":
                         hv["actual_returned"] / float(static["H8_over_H_star"])})
    return {"source_analysis": snapshot["source_analysis"], "analysis_kind": "retrospective descriptive diagnostic",
            "new_simulator_calls": 0, "physical_accounting": snapshot["physical_accounting"],
            "distance_definition": "Minimization; each objective normalized by the complete true Pareto front range. IGD+ averages min_a ||max(a-z,0)||_2 over every true front point z; additive epsilon is max_z min_a max_j(a_j-z_j).",
            "empty_set_definition": "Distance indicators are null when no truly feasible design remains.",
            "capacity_definition": "Best eight-point static HV before independent validation; not a validation-retained optimum.",
            "fronts": fronts, "arms": arms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    snapshot = json.loads(args.input.read_text(encoding="utf-8"))
    result = analyze(snapshot)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps({"new_simulator_calls": 0, "front_sizes": {
        name: row["true_front_count"] for name, row in result["fronts"].items()}, "arms": [{
            "problem": row["problem"], "seed": row["geometry_seed"], "policy": row["policy"],
            "visited_hits": row["visited"]["exact_front_hit_count"],
            "recommended_hits": row["recommended"]["exact_front_hit_count"],
            "returned_hits": row["returned"]["exact_front_hit_count"],
            "returned_count": row["returned"]["design_count"],
            "dominated_returned": row["returned"]["feasible_but_globally_dominated_count"],
            "igd_plus": row["returned"]["igd_plus"],
            "epsilon": row["returned"]["additive_epsilon"],
            "actual_hv": row["hv"]["actual_returned"]} for row in result["arms"]]}))


if __name__ == "__main__":
    main()
