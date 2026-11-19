"""Exact post-validation expectation for frozen v4.17 terminal recommendations.

This is an analytic diagnostic under known Tan probabilities, not observed
independent validation. No simulator calls or new recommendations are made.
"""

from itertools import product
import json
from pathlib import Path

from scipy.stats import binom

from .run_tan_search import REFERENCES
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import hypervolume_2d, validation_cutoff


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/tan_v417_terminal_diagnostic_20260929/recommendations.json"
OUTPUT = ROOT / "outputs/tan_v417_terminal_diagnostic_20260929/validation_retention.json"
N = 512
K = 8
ALPHA = DELTA = .05


def analyze(source=SOURCE):
    saved = json.loads(Path(source).read_text(encoding="utf-8"))
    cutoff = validation_cutoff(N, ALPHA, DELTA, K)
    blocks = []
    for row in saved["blocks"]:
        benchmark = TanStressBenchmark(row["problem"], "heteroscedastic_gaussian")
        reference = REFERENCES[row["problem"]]
        front = hypervolume_2d(
            [benchmark.mean_response(x)[:2]
             for x in benchmark.reference_designs()], reference)
        designs = row["recommended_designs"]
        if len(designs) != K:
            raise ValueError("this diagnostic requires exactly eight saved recommendations")
        true_p = [benchmark.violation_probability(x) for x in designs]
        retention = [float(binom.cdf(cutoff, N, p)) for p in true_p]
        expected_hv = probability_at_least_90 = 0.
        for mask in product((False, True), repeat=K):
            mass = 1.
            for keep, chance in zip(mask, retention):
                mass *= chance if keep else 1. - chance
            feasible_objectives = [benchmark.mean_response(x)[:2]
                                   for x, p, keep in zip(designs, true_p, mask)
                                   if keep and p <= ALPHA]
            ratio = hypervolume_2d(feasible_objectives, reference) / front
            expected_hv += mass * ratio
            probability_at_least_90 += mass * (ratio >= .90)
        probability_any_infeasible_retained = 1.
        for p, chance in zip(true_p, retention):
            if p > ALPHA:
                probability_any_infeasible_retained *= 1. - chance
        blocks.append({
            "problem": row["problem"], "geometry_seed": row["geometry_seed"],
            "expected_true_feasible_hv_ratio_after_validation": expected_hv,
            "probability_true_feasible_hv_ratio_at_least_090":
                probability_at_least_90,
            "probability_any_true_infeasible_design_retained":
                1. - probability_any_infeasible_retained,
            "expected_retained_true_feasible_designs": sum(
                chance for p, chance in zip(true_p, retention) if p <= ALPHA),
            "true_violation_probabilities": true_p,
            "per_design_retention_probabilities": retention,
        })
    return {"new_physical_calls": 0, "actual_validation_calls": 0,
            "analytic_independent_binomial_validation": True,
            "replications_per_design": N, "validation_cutoff": cutoff,
            "chance_constraint_alpha": ALPHA, "familywise_delta": DELTA,
            "blocks": blocks}


if __name__ == "__main__":
    result = analyze()
    with OUTPUT.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"cutoff": result["validation_cutoff"],
                      "expected_hv": [round(b[
                          "expected_true_feasible_hv_ratio_after_validation"], 4)
                          for b in result["blocks"]]}))
