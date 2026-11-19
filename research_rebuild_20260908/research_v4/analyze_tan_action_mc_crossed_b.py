"""Read-only audit of saved A/160 or B/160 G0 S/F/E numerical cells.

This reads numerical diagnostics only. It never opens benchmark truth or calls
the simulator, and prints a compact JSON summary without writing files.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .diagnose_tan_action_mc_crossed import N_EVALUATION, OUTPUT_ROOT, ROLE_STREAMS


CELLS = tuple(f"S{s}F{f}E{e}" for s in (0, 1) for f in (0, 1) for e in (0, 1))


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _contrast(paths, first, second):
    difference = paths[first] - paths[second]
    return {
        "first_action": first,
        "second_action": second,
        "difference": float(difference.mean()),
        "paired_mcse": float(np.std(difference, ddof=1) / np.sqrt(len(difference))),
    }


def analyze(root=OUTPUT_ROOT, arm="B"):
    if arm not in ("A", "B"):
        raise ValueError("arm must be A or B")
    folder = Path(root) / arm
    fixed = _read(folder / "fixed_state.json")
    if (fixed["problem"] != "RZDT2" or fixed["geometry_seed"] != 2026100413
            or fixed["allocation"] != arm or fixed["call"] != 160
            or fixed["response_prefix_calls"] != 159
            or fixed["new_physical_calls"] != 0):
        raise ValueError(f"not the planned {arm}/160 pre-response state")
    actions = fixed["actions"]
    indices = [row["action_index"] for row in actions]
    if (len(indices) != 16 or len(set(indices)) != 16
            or sum(row["type"] == "new" for row in actions) != 8
            or sum(row["type"] == "repeat" for row in actions) != 8):
        raise ValueError("not the fixed eight-new/eight-repeat action list")
    first_new = next(row["action_index"] for row in actions if row["type"] == "new")
    first_repeat = next(row["action_index"] for row in actions if row["type"] == "repeat")

    saved, report = {}, []
    for cell in CELLS:
        record = _read(folder / f"{cell}.json")
        path_file = folder / f"{cell}_paired_paths.npz"
        labels = {role: ROLE_STREAMS[role]
                  for role in (cell[:2], cell[2:4], cell[4:])}
        if (record["cell"] != cell or record["allocation"] != arm
                or record["problem"] != "RZDT2"
                or record["geometry_seed"] != 2026100413
                or record["call"] != 160 or record["response_prefix_calls"] != 159
                or record["new_physical_calls"] != 0
                or record["role_streams"] != labels
                or record["numerical_settings"] != fixed["numerical_settings"]
                or record["action_indices_in_path_file_order"] != indices
                or record["paired_paths_file"] != path_file.name):
            raise ValueError(f"cell metadata does not match fixed state: {cell}")
        with np.load(path_file, allow_pickle=False) as payload:
            file_indices = payload["action_indices"].tolist()
            gains = payload["paired_gains"]
        if file_indices != indices or gains.shape != (16, N_EVALUATION):
            raise ValueError(f"paired path order or shape differs: {cell}")
        paths = dict(zip(indices, gains))
        scores = record["independent_action_scores"]
        if len(scores) != 16 or {row["action_index"] for row in scores} != set(indices):
            raise ValueError(f"independent action scores differ: {cell}")
        for row in scores:
            samples = paths[row["action_index"]]
            mean = float(samples.mean())
            mcse = float(np.std(samples, ddof=1) / np.sqrt(N_EVALUATION))
            if (not np.isclose(mean, row["paired_gain"], rtol=1e-12, atol=1e-14)
                    or not np.isclose(mcse, row["paired_gain_standard_error"],
                                      rtol=1e-12, atol=1e-14)):
                raise ValueError(f"score disagrees with path data: {cell}, {row['action_index']}")
        contrast = _contrast(paths, first_new, first_repeat)
        recorded = record["fixed_first_new_minus_first_repeat"]
        if (recorded["first_action"] != first_new
                or recorded["second_action"] != first_repeat
                or not np.isclose(contrast["difference"], recorded["difference"],
                                  rtol=1e-12, atol=1e-14)
                or not np.isclose(contrast["paired_mcse"], recorded["paired_mcse"],
                                  rtol=1e-12, atol=1e-14)):
            raise ValueError(f"fixed path contrast disagrees: {cell}")
        selection = record["selection"]
        baseline_set = set(selection["baseline_indices"])
        slots = [item for row in selection["actions"] for item in row["selected_indices"]]
        replacements = sum(bool(flag) for row in selection["actions"]
                           for flag in row["used_incumbent"])
        all_estimates_zero = all(row["paired_gain"] == 0. for row in scores)
        if all_estimates_zero != record["all_zero_paired_gain"]:
            raise ValueError(f"all-zero summary disagrees: {cell}")
        if fixed["candidate_pool"][record["selected_pool_index"]] != record["selected_design"]:
            raise ValueError(f"selected pool index and design disagree: {cell}")
        leader = min(scores, key=lambda row: (-row["paired_gain"], row["action_index"]))
        if not record["acquisition"]["fallback_triggered"]:
            if record["selected_pool_index"] != leader["action_index"]:
                raise ValueError(f"non-fallback selection differs from score leader: {cell}")
        report.append({
            "cell": cell,
            "leader_action": leader["action_index"],
            "leader_type": leader["type"],
            "selected_design": record["selected_design"],
            "selected_type": record["selected_type"],
            "all_zero_estimates": all_estimates_zero,
            "fallback": bool(record["acquisition"]["fallback_triggered"]),
            "nonzero_estimates": sum(row["paired_gain"] != 0. for row in scores),
            "nonzero_path_actions": int(np.count_nonzero(np.any(gains != 0., axis=1))),
            "incumbent_replacements": replacements,
            "selected_slots_equal_baseline": sum(set(item) == baseline_set for item in slots),
            "total_fantasy_action_slots": len(slots),
            "fixed_new_minus_repeat": contrast,
        })
        saved[cell] = record

    for s in (0, 1):
        for f in (0, 1):
            left = saved[f"S{s}F{f}E0"]["selection"]
            right = saved[f"S{s}F{f}E1"]["selection"]
            if left != right:
                raise ValueError(f"E changed selection or fantasy results: S{s}F{f}")
    for s in (0, 1):
        for e in (0, 1):
            left, right = (saved[f"S{s}F{f}E{e}"] for f in (0, 1))
            for field in ("baseline_indices", "baseline_utility", "validation_cutoff"):
                if left["selection"][field] != right["selection"][field]:
                    raise ValueError(f"F changed S-only baseline: S{s}E{e}")
            if left["independent_baseline_utility"] != right["independent_baseline_utility"]:
                raise ValueError(f"F changed fixed-S/E independent baseline: S{s}E{e}")
    for f in (0, 1):
        for e in (0, 1):
            left, right = (saved[f"S{s}F{f}E{e}"]["selection"] for s in (0, 1))
            for a, b in zip(left["actions"], right["actions"]):
                if (a["action_index"] != b["action_index"]
                        or a["fantasy_objective_observations"] !=
                           b["fantasy_objective_observations"]
                        or a["fantasy_g_observations"] != b["fantasy_g_observations"]):
                    raise ValueError(f"S changed F-only fantasy draws: F{f}E{e}")

    by_cell = {row["cell"]: row for row in report}
    def difference(first, second):
        return (by_cell[second]["fixed_new_minus_repeat"]["difference"]
                - by_cell[first]["fixed_new_minus_repeat"]["difference"])
    contrasts = {
        "E_effects_at_fixed_SF": {
            f"S{s}F{f}": difference(f"S{s}F{f}E0", f"S{s}F{f}E1")
            for s in (0, 1) for f in (0, 1)},
        "F_effects_at_fixed_SE": {
            f"S{s}E{e}": difference(f"S{s}F0E{e}", f"S{s}F1E{e}")
            for s in (0, 1) for e in (0, 1)},
        "S_effects_at_fixed_FE": {
            f"F{f}E{e}": difference(f"S0F{f}E{e}", f"S1F{f}E{e}")
            for f in (0, 1) for e in (0, 1)},
    }
    return {
        "state": f"RZDT2/2026100413 {arm}/160",
        "cells_complete": len(report),
        "new_physical_calls": 0,
        "first_new_action": first_new,
        "first_repeat_action": first_repeat,
        "cells": report,
        "fixed_contrast_changes": contrasts,
        "interpretation": (
            "Descriptive S/F/E numerical sensitivity only. Paired MCSE conditions on "
            "the fixed S/F state and does not include selection, fantasy, or "
            "post-selection uncertainty. No benchmark truth was read."),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--arm", choices=("A", "B"), default="B")
    args = parser.parse_args()
    print(json.dumps(analyze(args.root, args.arm), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
