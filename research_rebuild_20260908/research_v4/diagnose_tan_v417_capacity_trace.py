"""Post hoc validated-quality archive trajectory on frozen v4.17 paths."""

import json
from pathlib import Path

from scipy.stats import binom

from .analyze_tan_v417_validation_retention import N
from .diagnose_tan_v417_validation_capacity import expected_hv
from .run_tan_search import REFERENCES
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import hypervolume_2d, validation_cutoff


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/tan_v417_prospective_20261101"
OUTPUT = ROOT / "outputs/tan_v417_terminal_diagnostic_20260929/validation_capacity_trace.json"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026100417, 2026100418)
CALLS = (128, 136, 144, 152, 160)
CUTOFF = validation_cutoff(N, .05, .05, 8)


def analyze():
    completion = json.loads((SOURCE / "completion.json").read_text(encoding="utf-8"))
    if completion["actual_physical_calls"] != 1152:
        raise ValueError("the saved v4.17 experiment is incomplete")
    blocks = []
    for problem in PROBLEMS:
        for seed in SEEDS:
            folder = SOURCE / f"{problem}_{seed}"
            benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
            reference = REFERENCES[problem]
            front = hypervolume_2d(
                [benchmark.mean_response(x)[:2]
                 for x in benchmark.reference_designs()], reference)
            initial = [json.loads(line)["design"] for line in
                       (folder / "shared/responses.jsonl").read_text(
                           encoding="utf-8").splitlines()]
            traces = {}
            for arm in ("sequential", "fixed8"):
                added = [json.loads((folder / arm / f"response_{call}.json").read_text(
                    encoding="utf-8"))["design"] for call in range(129, 161)]
                trajectory = []
                for call in CALLS:
                    visited = list(dict.fromkeys(tuple(x) for x in
                                                 initial + added[:call-128]))
                    feasible = [x for x in visited
                                if benchmark.violation_probability(x) <= .05]
                    hv = hypervolume_2d(
                        [benchmark.mean_response(x)[:2] for x in feasible], reference)
                    items = []
                    for design in feasible:
                        y = benchmark.mean_response(design)[:2]
                        if y[0] < reference[0] and y[1] < reference[1]:
                            p = benchmark.violation_probability(design)
                            items.append((float(y[0]), float(y[1]),
                                          float(binom.cdf(CUTOFF, N, p))))
                    trajectory.append({"physical_calls_per_arm": call,
                                       "visited_true_feasible_hv_ratio": hv/front,
                                       "all_visited_validation_upper_ratio":
                                           expected_hv(items, reference)/front,
                                       "unique_visited": len(visited)})
                traces[arm] = trajectory
            blocks.append({"problem": problem, "geometry_seed": seed,
                           "arms": traces})
    return {"new_physical_calls": 0, "actual_validation_calls": 0,
            "truth_used_only_after_v417_paths_frozen": True,
            "all_visited_value_is_unlimited_validation_upper_bound": True,
            "blocks": blocks}


if __name__ == "__main__":
    with OUTPUT.open("x", encoding="utf-8") as handle:
        json.dump(analyze(), handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(OUTPUT)
