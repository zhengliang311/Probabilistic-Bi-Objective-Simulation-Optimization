"""Deterministic Tan-front/capacity/validation reference; no simulator calls.

Run from the research root:
python -m reviews.tan_first_round_budget_reference_20260924
"""

import json
from fractions import Fraction as F
from itertools import combinations
from math import comb
from pathlib import Path

import mpmath as mp

from research_v4.tan_benchmarks import TanBenchmark


def ordered_hv(points, reference):
    value, previous_y = 0, reference[1]
    for x, y in points:
        value += (reference[0] - x) * (previous_y - y)
        previous_y = y
    return value


def capacity_hv(points, reference, capacity):
    """Ordered-front O(capacity * n**2) DP, preserving input scalar arithmetic."""
    choose = lambda values: min(values, key=lambda v: (-v[0], v[1]))
    states = [((reference[0] - x) * (reference[1] - y), (j,))
              for j, (x, y) in enumerate(points)]
    best = choose([(0, ())] + states)
    for count in range(2, min(capacity, len(points)) + 1):
        next_states = [None] * len(points)
        for j in range(count - 1, len(points)):
            x, y = points[j]
            next_states[j] = choose([
                (states[i][0] + (reference[0] - x) * (points[i][1] - y), states[i][1] + (j,))
                for i in range(count - 2, j) if states[i] is not None
            ])
        states = next_states
        best = choose([best] + [state for state in states if state is not None])
    return (0, ()) if capacity == 0 else best


def check_dp_small_front():
    """Independent union inclusion-exclusion over every small subset."""
    points = [(F(0), F(1)), (F(1, 4), F(3, 4)), (F(1, 2), F(1, 3)), (F(3, 4), F(0))]
    reference = (F(1), F(1))
    for capacity in range(5):
        brute = F(0)
        for count in range(capacity + 1):
            for ids in combinations(range(len(points)), count):
                union = F(0)
                for size in range(1, len(ids) + 1):
                    for subset in combinations(ids, size):
                        union += (-1) ** (size + 1) * (1 - max(points[i][0] for i in subset)) * (1 - max(points[i][1] for i in subset))
                brute = max(brute, union)
        value, selected = capacity_hv(points, reference, capacity)
        assert value == brute == ordered_hv([points[i] for i in selected], reference)
    return {"status": "passed", "front_size": 4, "capacities_checked": [0, 1, 2, 3, 4]}


def as_mp(value):
    return mp.mpf(value.numerator) / value.denominator if isinstance(value, F) else mp.mpf(value)


def objective_and_risk(benchmark, first):
    x = F(first, 30 if benchmark.name == "RZDT5" else 100)
    if benchmark.name == "RZDT5":
        y, mu = F(benchmark.dimension - 1, first + 1), x - F(1, 2)
    else:
        y = 1 - mp.sqrt(as_mp(x)) if benchmark.name == "RZDT1" else 1 - x * x
        mu = F(1, 25) - (x - F(1, 2)) ** 2
    p = mp.erfc(-as_mp(mu / F(str(benchmark.noise_sd))) / mp.sqrt(2)) / 2
    return (x, y), p


def acceptance_power(n, cutoff, p):
    return mp.fsum(mp.mpf(comb(n, j)) * p ** j * (1 - p) ** (n - j)
                   for j in range(cutoff + 1))


def main():
    mp.mp.dps = 80
    alpha, delta, capacity, n_val = F(1, 20), F(1, 20), 8, 512
    tail = delta / capacity
    cdfs = []
    running = F(0)
    for j in range(n_val + 1):
        running += F(comb(n_val, j) * 19 ** (n_val - j), 20 ** n_val)
        cdfs.append(running)
    cutoff = max(j for j, value in enumerate(cdfs) if value <= tail)
    assert cdfs[cutoff] <= tail < cdfs[cutoff + 1]
    text = lambda value: mp.nstr(as_mp(value), 24)
    output = {
        "status": "completed", "dp_check": check_dp_small_front(),
        "resource_counts": {"simulator_calls": 0, "random_samples": 0, "full_domain_enumerations": 0},
        "validation": {
            "alpha_exact": str(alpha), "delta_exact": str(delta), "maximum_portfolio_size": capacity,
            "per_point_delta_exact": str(tail), "calls_per_point": n_val,
            "maximum_validation_calls": capacity * n_val, "accept_if_violations_at_most": cutoff,
            "cdf_at_cutoff": text(cdfs[cutoff]), "cdf_at_cutoff_plus_one": text(cdfs[cutoff + 1]),
            "cutoff_comparison_uses_exact_fractions": True,
            "physical_boundary_acceptance_power": text(cdfs[cutoff]),
            "interpretation": "One-sided exact binomial test for each of up to 8 preselected points, with fresh iid validation and Bonferroni delta/8. Physical risk alpha is not the probability of passing this test.",
        }, "models": [],
    }
    for name in ("RZDT1", "RZDT2", "RZDT5"):
        benchmark = TanBenchmark(name)
        reference = (F(11, 10), F(22, 5) if name == "RZDT5" else F(11, 10))
        tail_zero = (0,) * (benchmark.dimension - 1)
        scanned = [(first, *objective_and_risk(benchmark, first)) for first in benchmark.domain.levels[0]]
        front = [(first, xy, p) for first, xy, p in scanned if p <= as_mp(alpha)]
        designs = tuple((first,) + tail_zero for first, _, _ in front)
        assert designs == benchmark.reference_designs()
        points = [xy for _, xy, _ in front]
        numeric_reference = reference
        if name == "RZDT1":
            points = [tuple(map(as_mp, point)) for point in points]
            numeric_reference = tuple(map(as_mp, reference))
        assert all(points[i][0] < points[i + 1][0] and points[i][1] > points[i + 1][1] for i in range(len(points) - 1))
        assert all(x < numeric_reference[0] and y < numeric_reference[1] for x, y in points)
        full = ordered_hv(points, numeric_reference)
        limited, indices = capacity_hv(points, numeric_reference, capacity)
        ratio = limited / full
        boundaries = []
        for feasible in (True, False):
            group = [(first, p) for first, _, p in scanned if (p <= as_mp(alpha)) == feasible]
            bound_p = max(p for _, p in group) if feasible else min(p for _, p in group)
            nearest = [first for first, p in group if abs(p - bound_p) < mp.mpf("1e-70")]
            boundaries.append({"feasible": feasible, "first_coordinate_values": nearest,
                               "other_coordinates": "all zero", "violation_probability": text(bound_p),
                               "validation_acceptance_probability": text(acceptance_power(n_val, cutoff, bound_p))})
        model = {
            "name": name, "dimension": benchmark.dimension,
            "levels_per_coordinate": [len(axis) for axis in benchmark.domain.levels],
            "integer_bounds": benchmark.domain.bounds, "domain_cardinality": benchmark.domain.cardinality,
            "scanned_first_coordinate_values": len(scanned), "true_front_size": len(front),
            "reference_point_exact": list(map(str, reference)),
            "H_star": text(full), "H8_star": text(limited), "H8_over_H_star": text(ratio),
            "capacity_8_allows_90_percent": bool(ratio >= (as_mp(F(9, 10)) if name == "RZDT1" else F(9, 10))),
            "H8_optimizer_designs": [designs[i] for i in indices], "boundary_validation_power": boundaries,
            "arithmetic": "mpmath 80 decimal digits (square-root objective)" if name == "RZDT1" else "exact Fraction DP",
        }
        if name != "RZDT1":
            model.update(H_star_exact=str(full), H8_star_exact=str(limited), H8_over_H_star_exact=str(ratio))
        output["models"].append(model)
    path = Path(__file__).with_suffix(".json")
    path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(path), "cutoff": cutoff, "physical_boundary_power": text(cdfs[cutoff]),
                      "models": [{"name": m["name"], "front_size": m["true_front_size"],
                                  "capacity_ratio": m["H8_over_H_star"],
                                  "nearest_feasible_power": m["boundary_validation_power"][0]["validation_acceptance_probability"]}
                                 for m in output["models"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
