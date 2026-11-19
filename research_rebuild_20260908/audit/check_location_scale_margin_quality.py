"""Check the independently derived margin table with outward CDF enclosures."""
from fractions import Fraction as F
from itertools import combinations
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from research_v3.certified_numeric import Interval, normal_cdf_interval
from research_v3.location_scale_problem import make_location_scale_problem
from research_v3.run_continuous_reference import _atomic_json, _exact_hypervolume, _sha256


def main():
    path = BASE / "reviews/location_scale_margin_quality_diagnostic.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    problem = make_location_scale_problem()
    bounds = {}
    minimum_separation = None
    for world in result["worlds"]:
        theta, variance = F(world["theta"]), F(world["variance_multiplier"])
        for key in problem.keys:
            z = Interval.point(-problem.means[key] - theta) / (Interval.point(problem.standard_deviations[key]) * Interval.point(variance).sqrt())
            enclosure = normal_cdf_interval(z)
            bounds[(world["world_index"], key)] = (F(enclosure.lo), F(enclosure.hi))
    for row in result["rows"]:
        target = F(row["probability_requirement"])
        feasible = []
        for key in problem.keys:
            lower, upper = bounds[(row["world_index"], key)]
            assert lower >= target or upper < target, "Classification is numerically unresolved"
            gap = lower - target if lower >= target else target - upper
            minimum_separation = gap if minimum_separation is None else min(minimum_separation, gap)
            if lower >= target:
                feasible.append(key)
        assert feasible == row["feasible_keys"]
        catalog = [((), F(0))]
        for size in (1, 2, 3):
            catalog.extend((keys, _exact_hypervolume(problem.objectives, keys)) for keys in combinations(feasible, size))
        best = max(value for _, value in catalog)
        optima = {keys for keys, value in catalog if value == best}
        assert best == F(row["optimal_hypervolume_exact"])
        assert optima == {tuple(keys) for keys in row["all_optimal_portfolios"]}
    report = {"source_sha256": _sha256(path), "script_sha256": _sha256(Path(__file__)),
              "world_design_cdf_enclosures": len(bounds), "threshold_classifications_checked": 128 * 6,
              "exact_optima_and_all_ties_checked": len(result["rows"]),
              "minimum_certified_probability_separation": str(minimum_separation),
              "new_simulation_calls": 0,
              "scope": "outward arithmetic confirms all original high-precision classifications; separate exact HV algorithm confirms all optima"}
    _atomic_json(BASE / "audit/location_scale_margin_quality_check.json", report)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
