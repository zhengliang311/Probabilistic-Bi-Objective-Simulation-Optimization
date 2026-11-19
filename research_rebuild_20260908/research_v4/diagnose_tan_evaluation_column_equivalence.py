"""Read-only pathwise comparison against saved full-pool G0 evaluations.

The saved v4.12 cells predate the column-restricted evaluator. Rebuild only
the pre-response posterior and the E0 numerical arrays; never run a simulator.
"""

import argparse
import json
from time import perf_counter

import numpy as np

from . import diagnose_tan_action_mc_crossed as prior
from . import diagnose_tan_action_mc_v412 as v412
from .g0_continuous_kg_pilot import evaluate_continuous_sets


CELLS = {"B": "S0F2E0", "A": "S2F0E0"}
SCORE_FIELDS = (
    "kg", "kg_standard_error", "paired_gain",
    "paired_gain_standard_error",
)


def compare(arm):
    """Return exact numerical differences and one-cell compute time, no writes."""
    if arm not in CELLS:
        raise ValueError("arm must be B or A")
    state = v412._fixed_state(prior.SOURCE_ROOT, arm)
    cell = CELLS[arm]
    folder = v412.OUTPUT_ROOT / arm
    saved = prior._read(folder / f"{cell}.json")
    indices = state["parameters"]["action_indices"]
    if (saved["action_indices_in_path_file_order"] != indices.tolist()
            or saved["response_prefix_calls"] != 159
            or saved["numerical_settings"]["selection_paths"] !=
            v412.ARM_ROLES[arm]["selection_paths"]
            or saved["numerical_settings"]["fantasies"] !=
            v412.ARM_ROLES[arm]["fantasies"]):
        raise ValueError("saved full-pool comparison state differs")
    with np.load(folder / f"{cell}_paired_paths.npz", allow_pickle=False) as source:
        if not np.array_equal(source["action_indices"], indices):
            raise ValueError("saved path action indices differ")
        old_paths = source["paired_gains"]
    evaluation_draws = prior._evaluation_draws(
        state["parameters"], arm, "E0")
    start = perf_counter()
    evaluation = evaluate_continuous_sets(
        **state["parameters"], saved=saved["selection"], rng=None,
        sigma=state["sigma"], n_paths=v412.EVALUATION_PATHS,
        evaluation_draws=evaluation_draws, return_path_gains=True,
        **state["terminal"])
    new_seconds = perf_counter() - start
    new_paths = np.stack([
        evaluation["paired_paths_by_action"][int(index)] for index in indices])
    if old_paths.shape != new_paths.shape:
        raise ValueError("saved and current path matrices have different shapes")
    old_scores = {
        row["action_index"]: row for row in saved["independent_action_scores"]}
    new_scores = {
        row["action_index"]: row for row in evaluation["actions"]}
    if set(old_scores) != set(new_scores):
        raise ValueError("saved and current scored actions differ")
    differences = np.abs(old_paths-new_paths)
    score_differences = {
        field: max(abs(old_scores[int(index)][field]
                       - new_scores[int(index)][field]) for index in indices)
        for field in SCORE_FIELDS}
    old_ranking = sorted(
        map(int, indices),
        key=lambda index: (-old_scores[index]["paired_gain"], index))
    new_ranking = sorted(
        map(int, indices),
        key=lambda index: (-new_scores[index]["paired_gain"], index))
    return {
        "arm": arm, "cell": cell, "actions": len(indices),
        "evaluation_paths": v412.EVALUATION_PATHS,
        "saved_full_pool_evaluation_seconds": saved["seconds"]["evaluation"],
        "column_restricted_evaluation_seconds": new_seconds,
        "pathwise_bitwise_equal": bool(np.array_equal(old_paths, new_paths)),
        "paths_differing": int(np.count_nonzero(old_paths != new_paths)),
        "max_path_absolute_difference": float(differences.max()),
        "score_field_max_absolute_differences": score_differences,
        "old_action_ranking": old_ranking,
        "new_action_ranking": new_ranking,
        "ranking_unchanged": old_ranking == new_ranking,
        "new_physical_calls": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=("B", "A"), required=True)
    args = parser.parse_args()
    result = compare(args.arm)
    print(json.dumps(result, ensure_ascii=False))
    if (not result["pathwise_bitwise_equal"]
            or any(value != 0. for value in
                   result["score_field_max_absolute_differences"].values())
            or not result["ranking_unchanged"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
