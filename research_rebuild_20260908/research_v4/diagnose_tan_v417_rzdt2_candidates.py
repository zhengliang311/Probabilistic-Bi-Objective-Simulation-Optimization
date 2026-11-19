"""Post hoc candidate reachability for validated HV in four RZDT2 states.

Truth-known marginal values locate candidate versus ranking failures; they
are never used to change the frozen actions or propose an implementable rule.
"""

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
OUTPUT = ROOT / "outputs/tan_v417_terminal_diagnostic_20260929/rzdt2_candidate_capacity.json"
SEEDS = (2026100417, 2026100418)
DECISIONS = (145, 153)
CUTOFF = validation_cutoff(N, .05, .05, 8)


def analyze():
    benchmark = TanStressBenchmark("RZDT2", "heteroscedastic_gaussian")
    reference = REFERENCES["RZDT2"]
    front = hypervolume_2d(
        [benchmark.mean_response(x)[:2] for x in benchmark.reference_designs()],
        reference)

    def item(design):
        p = benchmark.violation_probability(design)
        y = benchmark.mean_response(design)[:2]
        if p > .05 or not (y[0] < reference[0] and y[1] < reference[1]):
            return None
        return float(y[0]), float(y[1]), float(binom.cdf(CUTOFF, N, p))

    results = []
    for seed in SEEDS:
        folder = SOURCE / f"RZDT2_{seed}"
        initial = [json.loads(line)["design"] for line in
                   (folder / "shared/responses.jsonl").read_text(
                       encoding="utf-8").splitlines()]
        for call in DECISIONS:
            decision = json.loads((folder / "sequential" /
                                   f"decision_{call}.json").read_text(encoding="utf-8"))
            earlier = [json.loads((folder / "sequential" /
                                   f"response_{i}.json").read_text(
                                       encoding="utf-8"))["design"]
                       for i in range(129, call)]
            visited = set(map(tuple, initial + earlier))
            archive = [value for design in visited
                       if (value := item(design)) is not None]
            base = expected_hv(archive, reference) / front
            candidates = []
            for index, design in enumerate(decision["candidate_pool"]):
                if tuple(design) in visited:
                    continue
                value = item(design)
                if value is None:
                    continue
                gain = expected_hv([*archive, value], reference) / front - base
                candidates.append({"index": index, "design": design,
                                   "truth_known_marginal_gain": gain})
            candidates.sort(key=lambda row: row["truth_known_marginal_gain"],
                            reverse=True)
            scored = {row["action_index"] for row in decision["actions"]
                      if row["type"] == "new"}
            best_scored = next((row for row in candidates
                                if row["index"] in scored), None)
            selected = next((row for row in candidates
                             if row["index"] == decision["selected_pool_index"]), None)
            results.append({"geometry_seed": seed, "decision_call": call,
                            "archive_validation_upper_ratio_before": base,
                            "selected_design": decision["selected_design"],
                            "selected_type": decision["selected_type"],
                            "selected_truth_known_marginal_gain":
                                0. if selected is None else selected[
                                    "truth_known_marginal_gain"],
                            "best_new_in_full_pool": candidates[0] if candidates else None,
                            "best_new_among_scored": best_scored,
                            "true_feasible_reference_relevant_new_pool":
                                len(candidates)})
    return {"new_physical_calls": 0, "actual_validation_calls": 0,
            "truth_known_candidate_values_are_post_hoc_only": True,
            "states": results}


if __name__ == "__main__":
    with OUTPUT.open("x", encoding="utf-8") as handle:
        json.dump(analyze(), handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(OUTPUT)
