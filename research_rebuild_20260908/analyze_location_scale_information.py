"""A fixed unsafe parameter witness inside the exact confidence construction.

Zero simulation calls. This diagnoses the particular predictable-density
confidence sequence, not an impossibility theorem for every inference method.
"""
from fractions import Fraction as F
from pathlib import Path
import argparse
import json

from research_v3.certified_numeric import Interval, normal_cdf_interval
from research_v3.location_scale_problem import make_location_scale_problem
from research_v3.run_continuous_reference import _atomic_json, _sha256


def run(sources, output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Use a new diagnostic output directory")
    sources = tuple(Path(source).resolve() for source in sources)
    problem = make_location_scale_problem()
    theta, variance = problem.theta_bounds[1], problem.variance_multiplier_bounds[1]
    output.mkdir(parents=True)
    _atomic_json(output / "protocol.json", {
        "raw_calls": 0, "witness": {"theta": theta, "variance_multiplier": variance},
        "witness_selection": "the fixed upper corner of the public parameter rectangle, common to every run",
        "sources": [{"path": str(source), "protocol_sha256": _sha256(source/"protocol.json")} for source in sources],
        "scope": "a sufficient obstruction for this predictable-density confidence sequence on these observations; not an all-method lower bound",
        "latent_response_assumption": "each ideal response lies in its recorded rational interval",
        "source_hashes": {path.name: _sha256(path) for path in (Path(__file__),
            Path(__file__).parent/"research_v3/certified_numeric.py")}})
    maximum_probability_upper = max(F(normal_cdf_interval(
        Interval.point(problem.threshold-mean-theta)/(Interval.point(variance).sqrt()*Interval.point(sd))).hi)
        for mean, sd in zip(problem.means, problem.standard_deviations))
    unsafe = maximum_probability_upper < 1-problem.alpha
    cutoff_lower = F(Interval.point(20).log().lo)
    rows, seen = [], set()
    for source in sources:
        evaluations = json.loads((source/"run_results.json").read_text(encoding="utf-8"))
        prefixes = {}
        with (source/"execution_events.jsonl").open(encoding="utf-8") as handle:
            for line in handle:
                event = json.loads(line)
                if event["state"] != "inference_updated":
                    continue
                stats = event["inference_state"]["statistics"]
                n = stats["count"]
                residual = F(stats["weighted_square"])-2*theta*F(stats["weighted_location"])+theta**2*F(stats["precision"])
                exact_rest = residual/(2*variance)-F(stats["predictive_square_loss"])+F(stats["rounding_error_bound"])
                upper = F((F(n,2)*Interval.point(variance).log()+Interval.point(exact_rest)).hi)
                prefixes.setdefault(event["run_id"], []).append((n, upper))
        for evaluation in evaluations:
            identity = (evaluation["world_index"], evaluation["seed"], evaluation["policy"], evaluation["budget"])
            if identity in seen:
                raise ValueError("Duplicate observational row across the supplied sources")
            seen.add(identity)
            budget = evaluation["budget"]
            values = [bound for n, bound in prefixes[evaluation["run_id"]] if n <= budget]
            if len(values) != budget:
                raise ValueError("Missing prefix records")
            retained = max(values) <= cutoff_lower
            row = {"run_id": evaluation["run_id"], "world_index": evaluation["world_index"],
                   "policy": evaluation["policy"], "seed": evaluation["seed"], "budget": budget,
                   "recorded_abstention": evaluation["abstention"], "all_designs_unsafe_at_witness": unsafe,
                   "witness_in_every_exact_confidence_set_through_budget": retained,
                   "largest_log_ratio_upper": str(max(values)), "log20_lower": str(cutoff_lower),
                   "refinement_cannot_remove_this_abstention_obstruction": retained and unsafe}
            if row["refinement_cannot_remove_this_abstention_obstruction"] and not row["recorded_abstention"]:
                raise ArithmeticError("A claimed feasible recommendation contradicts the retained unsafe witness")
            rows.append(row)
    summary = {"rows": len(rows), "raw_trajectory_calls": 0, "witness": [str(theta), str(variance)],
               "witness_maximum_probability_upper": str(maximum_probability_upper),
               "all_designs_unsafe_at_witness": unsafe, "groups": []}
    for budget in sorted({row["budget"] for row in rows}):
        subset = [row for row in rows if row["budget"] == budget]
        summary["groups"].append({"budget": budget, "rows": len(subset),
            "abstentions": sum(row["recorded_abstention"] for row in subset),
            "abstentions_with_proved_fixed_witness_obstruction": sum(row["refinement_cannot_remove_this_abstention_obstruction"] for row in subset)})
    _atomic_json(output/"results.json", rows)
    _atomic_json(output/"summary.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.sources, args.output), indent=2))
