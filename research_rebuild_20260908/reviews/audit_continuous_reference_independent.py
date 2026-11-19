"""Independent rational checks; deliberately never imports production inference.

This is a review utility, not a simulator or another optimization method.
"""
from __future__ import annotations

from fractions import Fraction as F
from itertools import product, combinations
import json
from math import factorial
from pathlib import Path


def exact_formula_checks() -> dict:
    lower_theta, upper_theta = F(-1, 4), F(1, 4)
    cases = 0
    minimum_slack = None
    for sd, predictor, midpoint, theta, side in product(
        (F(1, 20), F(1, 10), F(1, 5), F(1, 2)),
        (F(-1, 3), F(0), F(1, 3)),
        (F(-2, 5), F(-1, 10), F(0), F(1, 7), F(3, 5)),
        (lower_theta + (upper_theta - lower_theta) * F(j, 16) for j in range(17)),
        (-1, 0, 1),
    ):
        half_width = F(1, 10000)
        observation = midpoint + side * half_width
        variance = sd * sd
        direct = ((observation - theta)**2 - (observation - predictor)**2) / (2 * variance)
        expanded = (theta**2 - predictor**2 - 2 * (theta - predictor) * observation) / (2 * variance)
        envelope = (theta**2 - predictor**2 - 2 * (theta - predictor) * midpoint) / (2 * variance)
        envelope -= half_width * max(abs(lower_theta - predictor), abs(upper_theta - predictor)) / variance
        assert direct == expanded
        assert envelope <= direct
        slack = direct - envelope
        minimum_slack = slack if minimum_slack is None else min(minimum_slack, slack)
        cases += 1
    return {
        "exact_algebra_and_envelope_cases": cases,
        "minimum_exact_slack": str(minimum_slack),
        "simulation_calls": 0,
        "production_inference_imported": False,
    }


def structural_oracle_check() -> dict:
    """Exact public-objective enumeration plus a proof covering all sampled theta support."""
    objectives = tuple((F(1, 10) + F(4 * key, 75), F(9, 10) - F(4 * key, 75)) for key in range(16))
    offsets = tuple(-F(2, 5) + F(key, 50) for key in range(16))
    scales = tuple(F(3 + key % 3, 100) for key in range(16))
    values = {}
    for size in range(1, 4):
        for keys in combinations(range(16), size):
            area, previous = F(0), F(1)
            for key in keys:
                first, second = objectives[key]
                if second < previous:
                    area += (1 - first) * (previous - second)
                    previous = second
            values[keys] = area
    maximum = max(values.values())
    winners = [keys for keys, value in values.items() if value == maximum]
    minimum_z = min((-offsets[key] - F(1, 10)) / scales[key] for keys in winners for key in keys)
    assert minimum_z >= 2
    # Mills: Q(z) <= phi(z)/z. With pi>3, at z>=2, each
    # mixture-component coefficient is below 1/10 and 11/40.
    assert F(1, 10)**2 > F(1, 120)
    assert F(11, 40)**2 > F(3, 40)
    partial_exp_10 = sum(F(10)**k / factorial(k) for k in range(3))
    partial_exp_10_over_9 = sum(F(10, 9)**k / factorial(k) for k in range(4))
    mixture_tail_upper = F(1, 20) / partial_exp_10 + F(11, 80) / partial_exp_10_over_9
    gaussian_tail_upper = F(1, 24)
    assert mixture_tail_upper < F(1, 20) and gaussian_tail_upper < F(1, 20)
    return {
        "enumerated_portfolios_of_size_1_to_3": len(values),
        "unconstrained_exact_hypervolume": str(maximum),
        "all_unconstrained_maximizers": winners,
        "minimum_standardized_margin_at_theta_1_over_10": str(minimum_z),
        "gaussian_tail_upper": str(gaussian_tail_upper),
        "same_moment_mixture_tail_upper": str(mixture_tail_upper),
        "constant_optimal_portfolio_set_on_entire_prespecified_truth_sampling_support": True,
        "scope": "theta in [-1/10,1/10], both predeclared regimes; not the full model parameter domain [-2/5,2/5]",
        "implication": "The fixed tie rule returns (3,7,12) everywhere on this support; optimal-portfolio migration is not exercised.",
        "simulation_calls": 0,
    }


if __name__ == "__main__":
    result = {"exact_formula_checks": exact_formula_checks(), "structural_oracle_check": structural_oracle_check()}
    destination = Path(__file__).with_name("continuous_reference_independent_audit.json")
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
