"""Isolate analytic-tail conservatism with known parameters; zero raw calls."""
from fractions import Fraction as F
from itertools import combinations
import argparse
from pathlib import Path
import json

from research_v3.certified_numeric import Interval, normal_cdf_interval
from research_v3.continuous_reference import _exp_partial
from research_v3.location_scale_problem import make_location_scale_problem, exact_hypervolume
from research_v3.run_continuous_reference import _atomic_json, _sha256


def _best(problem, eligible):
    best, keys = F(0), ()
    for size in range(1, min(problem.capacity, len(eligible))+1):
        for subset in combinations(eligible, size):
            value = exact_hypervolume(problem.objectives, subset)
            if value > best:
                best, keys = value, subset
    return {"keys": keys, "hypervolume_exact": str(best), "hypervolume": float(best)}


def run(output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Choose a fresh output directory")
    output.mkdir(parents=True)
    problem, rows = make_location_scale_problem(), []
    _atomic_json(output / "protocol.json", {
        "role": "known_parameter_analytic_bound_diagnostic", "raw_trajectory_calls": 0,
        "anchors": problem.anchor_parameters, "threshold_probability": str(1-problem.alpha),
        "interpretation": "isolates analytic tail bound slack; no parameter uncertainty, learning or optimization performance",
        "source_hashes": {str(path.name): _sha256(path) for path in (Path(__file__),
            Path(__file__).parent / "research_v3/certified_numeric.py",
            Path(__file__).parent / "research_v3/continuous_reference.py",
            Path(__file__).parent / "research_v3/location_scale_problem.py")}})
    for theta, variance in problem.anchor_parameters:
        tight, old, numeric_widths, differences, unresolved = [], [], [], [], []
        for key, (mean, sd) in enumerate(zip(problem.means, problem.standard_deviations)):
            margin = problem.threshold-mean-theta
            z = Interval.point(margin)/(Interval.point(variance).sqrt()*Interval.point(sd))
            probability = normal_cdf_interval(z)
            old_bound = F(0) if margin < 0 else 1-F(1,2)/_exp_partial(margin**2/(2*variance*sd**2))
            lower, upper = F(probability.lo), F(probability.hi)
            if lower >= 1-problem.alpha:
                tight.append(key)
            elif upper >= 1-problem.alpha:
                unresolved.append(key)
            if old_bound >= 1-problem.alpha:
                old.append(key)
            numeric_widths.append(float(upper-lower))
            differences.append(float(lower-old_bound))
        rows.append({"theta": str(theta), "variance_multiplier": str(variance),
            "tight_accepted_keys": tight, "old_accepted_keys": old, "numerically_unresolved_keys": unresolved,
            "tight_optimum": _best(problem, tight), "old_optimum": _best(problem, old),
            "maximum_CDF_interval_width": max(numeric_widths),
            "maximum_tight_lower_minus_old_bound": max(differences)})
    _atomic_json(output / "results.json", rows)
    summary = {"anchors": len(rows), "raw_trajectory_calls": 0,
        "anchors_with_old_bound_abstention": sum(not row["old_accepted_keys"] for row in rows),
        "anchors_with_tight_bound_abstention": sum(not row["tight_accepted_keys"] for row in rows),
        "unresolved_feasibility_classifications": sum(len(row["numerically_unresolved_keys"]) for row in rows),
        "maximum_CDF_interval_width": max(row["maximum_CDF_interval_width"] for row in rows),
        "maximum_tight_lower_minus_old_bound": max(row["maximum_tight_lower_minus_old_bound"] for row in rows),
        "mean_old_relative_optimal_hypervolume": sum(row["old_optimum"]["hypervolume"] / row["tight_optimum"]["hypervolume"] for row in rows)/len(rows)}
    _atomic_json(output / "summary.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(json.dumps(run(parser.parse_args().output), indent=2))
