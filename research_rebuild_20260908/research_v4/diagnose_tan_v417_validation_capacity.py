"""Truth-known post-validation archive capacity, with zero new responses.

The all-visited value is an upper bound even if more than eight designs could
be validated. The greedy eight-design value is only a diagnostic lower bound.
Neither set is available to a black-box optimizer.
"""

import json
from pathlib import Path

from scipy.stats import binom

from .analyze_tan_v417_validation_retention import N, K, OUTPUT as RETENTION
from .run_tan_search import REFERENCES
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import hypervolume_2d


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/tan_v417_terminal_diagnostic_20260929/recommendations.json"
OUTPUT = ROOT / "outputs/tan_v417_terminal_diagnostic_20260929/validation_capacity.json"


def expected_hv(items, reference):
    """Expected union of independently retained two-objective rectangles."""
    if not items:
        return 0.
    xs = sorted({x for x, _, _ in items} | {reference[0]})
    area = 0.
    for left, right in zip(xs[:-1], xs[1:]):
        survival, height = 1., 0.
        for y, retain in sorted((y, retain) for x, y, retain in items
                                if x <= left and y < reference[1]):
            height += (reference[1] - y) * retain * survival
            survival *= 1. - retain
        area += (right - left) * height
    return area


def analyze():
    saved = json.loads(SOURCE.read_text(encoding="utf-8"))
    retention = json.loads(RETENTION.read_text(encoding="utf-8"))
    cutoff = retention["validation_cutoff"]
    blocks = []
    for row, baseline in zip(saved["blocks"], retention["blocks"], strict=True):
        if (row["problem"], row["geometry_seed"]) != (
                baseline["problem"], baseline["geometry_seed"]):
            raise ValueError("recommendation and retention blocks differ")
        benchmark = TanStressBenchmark(row["problem"], "heteroscedastic_gaussian")
        reference = REFERENCES[row["problem"]]
        front = hypervolume_2d(
            [benchmark.mean_response(x)[:2]
             for x in benchmark.reference_designs()], reference)

        def item(design):
            p = benchmark.violation_probability(design)
            y = benchmark.mean_response(design)[:2]
            if p > .05 or not (y[0] < reference[0] and y[1] < reference[1]):
                return None
            return (float(y[0]), float(y[1]), float(binom.cdf(cutoff, N, p)))

        archive = [(design, value) for design in row["visited_designs"]
                   if (value := item(design)) is not None]
        model_items = [value for design in row["recommended_designs"]
                       if (value := item(design)) is not None]
        model_ratio = expected_hv(model_items, reference) / front
        if abs(model_ratio - baseline[
                "expected_true_feasible_hv_ratio_after_validation"]) > 1e-10:
            raise ValueError("rectangle integral differs from exact subset enumeration")
        chosen, remaining = [], list(archive)
        for _ in range(min(K, len(remaining))):
            best = max(remaining, key=lambda pair: expected_hv(
                [value for _, value in chosen] + [pair[1]], reference))
            chosen.append(best)
            remaining.remove(best)
        greedy_ratio = expected_hv([value for _, value in chosen], reference) / front
        upper_ratio = expected_hv([value for _, value in archive], reference) / front
        if not model_ratio <= upper_ratio + 1e-10 or not greedy_ratio <= upper_ratio + 1e-10:
            raise ValueError("candidate value exceeds all-visited capacity")
        blocks.append({"problem": row["problem"],
                       "geometry_seed": row["geometry_seed"],
                       "model_recommendation_expected_hv_ratio": model_ratio,
                       "truth_guided_greedy_8_expected_hv_ratio": greedy_ratio,
                       "all_visited_unlimited_validation_upper_ratio": upper_ratio,
                       "true_feasible_reference_relevant_visited": len(archive),
                       "truth_guided_greedy_8_designs": [d for d, _ in chosen]})
    return {"new_physical_calls": 0, "actual_validation_calls": 0,
            "all_visited_value_is_unlimited_validation_upper_bound": True,
            "truth_guided_sets_are_not_implementable": True, "blocks": blocks}


if __name__ == "__main__":
    with OUTPUT.open("x", encoding="utf-8") as handle:
        json.dump(analyze(), handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(OUTPUT)
