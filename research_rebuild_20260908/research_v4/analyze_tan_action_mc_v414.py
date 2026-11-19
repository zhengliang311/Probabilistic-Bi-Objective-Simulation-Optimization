"""Read-only audit of the saved B/160 objective-by-constraint fantasy crossing."""

import argparse
import json
from pathlib import Path

import numpy as np

from . import analyze_tan_action_mc_v413 as old_audit
from . import diagnose_tan_action_mc_v413 as old_run


OLD_ROOT = old_run.OUTPUT_ROOT
OUTPUT_ROOT = old_run.prior.ROOT / "outputs/tan_action_mc_v414_20261004"
COMBINATIONS = {"Y4G5": ("F4", "F5"), "Y5G4": ("F5", "F4")}


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def rank_matched_indices(objective_source, risk_source):
    """Pair constraint order statistics within the saved body/tail strata."""
    result = np.empty(16, dtype=np.int64)
    for stratum in (0, 1):
        yi = np.flatnonzero(objective_source["stratum_by_fantasy"] == stratum)
        gi = np.flatnonzero(risk_source["stratum_by_fantasy"] == stratum)
        if len(yi) != (12 if stratum == 0 else 4) or len(gi) != len(yi):
            raise ValueError("source body/tail strata differ from the fixed design")
        ys = yi[np.argsort(objective_source["risk_normals"][yi], kind="stable")]
        gs = gi[np.argsort(risk_source["risk_normals"][gi], kind="stable")]
        result[ys] = gs
    return result


def _check_cross_draw(saved, y_source, g_source, name):
    yi = np.arange(16)
    gi = rank_matched_indices(y_source, g_source)
    expected = {
        "objective_normals": y_source["objective_normals"],
        "risk_normals": g_source["risk_normals"][gi],
        "risk_uniforms": g_source["risk_uniforms"][gi],
        "stratum_by_fantasy": y_source["stratum_by_fantasy"],
        "fantasy_weights": y_source["fantasy_weights"],
        "objective_source_indices": yi,
        "risk_source_indices": gi,
    }
    if set(saved) != set(expected) or any(
            not np.array_equal(saved[key], value) for key, value in expected.items()):
        raise ValueError(f"{name}: crossed arrays or within-stratum rank mapping differ")
    return gi


def _check_observations(cross, original_y, original_g, risk_indices, cell):
    y_actions = original_y["selection"]["actions"]
    g_actions = original_g["selection"]["actions"]
    for action, y_action, g_action in zip(cross["selection"]["actions"],
                                          y_actions, g_actions):
        if (action["action_index"] != y_action["action_index"]
                or action["action_index"] != g_action["action_index"]
                or action["fantasy_objective_observations"] !=
                   y_action["fantasy_objective_observations"]
                or action["fantasy_g_observations"] != [
                    g_action["fantasy_g_observations"][int(j)] for j in risk_indices]):
            raise ValueError(f"{cell}: fantasy observations differ from saved Y/G sources")


def _check_cell(row, path, state, fixed_settings, source_rows, batches, risk_map,
                combination, s, e):
    cell = f"{s}{combination}{e}"
    y, g = COMBINATIONS[combination]
    indices = state["parameters"]["action_indices"].tolist()
    weights = batches[y]["fantasy_weights"]
    strata = batches[y]["stratum_by_fantasy"]
    expected_roles = {name: old_run.ALL_ROLE_STREAMS[name] for name in (s, y, g, e)}
    expected_sources = {
        "objective": {"label": y, "seed": old_run.ALL_ROLE_STREAMS[y]},
        "risk": {"label": g, "seed": old_run.ALL_ROLE_STREAMS[g]},
    }
    if (row["cell"] != cell or row["fantasy_batch"] != combination
            or row["role_streams"] != expected_roles
            or row["source_streams"] != expected_sources
            or row["problem"] != old_run.prior.PROBLEM
            or row["geometry_seed"] != old_run.prior.GEOMETRY_SEED
            or row["allocation"] != "B" or row["call"] != 160
            or row["response_prefix_calls"] != 159
            or row["new_physical_calls"] != 0
            or row["numerical_settings"] != fixed_settings
            or row["candidate_pool_size"] != len(state["pool"])
            or row["action_indices_in_path_file_order"] != indices
            or row["paired_paths_file"] != path.name
            or row["fantasy_stratum_by_index"] != strata.tolist()
            or row["fantasy_weights"] != weights.tolist()
            or row["objective_source_indices"] != list(range(16))
            or row["risk_source_indices"] != risk_map.tolist()):
        raise ValueError(f"{cell}: cell metadata or role weights differ")
    y_row, g_row = source_rows[f"{s}{y}{e}"], source_rows[f"{s}{g}{e}"]
    for field in ("baseline_indices", "baseline_utility", "validation_cutoff"):
        if row["selection"][field] != y_row["selection"][field]:
            raise ValueError(f"{cell}: fixed selection baseline changed")
    if row["independent_baseline_utility"] != y_row["independent_baseline_utility"]:
        raise ValueError(f"{cell}: fixed S/E evaluation baseline changed")
    _check_observations(row, y_row, g_row, risk_map, cell)
    counts = old_audit._check_selection(row, weights, indices)
    with np.load(path, allow_pickle=False) as source:
        if set(source.files) != {"action_indices", "paired_gains"}:
            raise ValueError(f"{cell}: paired path fields differ")
        path_indices = source["action_indices"].tolist()
        gains = source["paired_gains"]
    if path_indices != indices or gains.shape != (16, 8192):
        raise ValueError(f"{cell}: paired path order or shape differs")
    paths = dict(zip(indices, gains))
    scores = row["independent_action_scores"]
    if (len(scores) != 16
            or [action["action_index"] for action in scores] != indices):
        raise ValueError(f"{cell}: independent action order differs")
    for action in scores:
        sample = paths[action["action_index"]]
        if (not old_audit._close(action["paired_gain"], sample.mean())
                or not old_audit._close(action["paired_gain_standard_error"],
                                        np.std(sample, ddof=1)/np.sqrt(len(sample)))
                or action["n_saved_fantasies"] != 16):
            raise ValueError(f"{cell}: action score differs from paired paths")
    ranked = sorted(scores, key=lambda action:
                    (-action["paired_gain"], action["action_index"]))
    top, second = ranked[:2]
    gap = old_audit._pair(paths, top["action_index"], second["action_index"])
    if not old_audit._close(row["top_gap_paired_mcse"], gap["paired_mcse"]):
        raise ValueError(f"{cell}: top-two paired MCSE differs")
    old_audit._check_recorded_pair(row, paths, "fixed_first_new_minus_first_repeat")
    old_audit._check_recorded_pair(row, paths, "posthoc_best_new_minus_best_repeat")
    all_zero = all(action["paired_gain"] == 0. for action in scores)
    selected = (state["pool"].index(list(state["proposal"].selected_design))
                if all_zero else top["action_index"])
    if (row["all_zero_paired_gain"] != all_zero
            or row["acquisition"]["fallback_triggered"] != all_zero
            or row["selected_pool_index"] != selected
            or row["selected_design"] != state["pool"][selected]
            or row["selected_type"] != (
                "repeat" if tuple(row["selected_design"]) in state["observed_designs"]
                else "new")):
        raise ValueError(f"{cell}: final action or all-zero fallback differs")
    return {"cell": cell, "selected_type": row["selected_type"],
            "selected_action": selected, "all_zero": all_zero,
            "nonbaseline_slots": int(counts.sum()),
            "body_slots": int(counts[strata == 0].sum()),
            "tail_slots": int(counts[strata == 1].sum()),
            "top_gap": gap["difference"],
            "top_gap_paired_mcse": gap["paired_mcse"]}


def analyze(root=OUTPUT_ROOT, old_root=OLD_ROOT,
            source_root=old_run.prior.SOURCE_ROOT):
    # The predecessor audit checks the unchanged 159-response state and all eight
    # original cells before any comparison with the two crossed batches.
    old_audit.analyze(old_root, source_root)
    state = old_run.v412._fixed_state(source_root, "B")
    old_folder, folder = Path(old_root) / "B", Path(root) / "B"
    previous, fixed = _read(old_folder / "fixed_state.json"), _read(folder / "fixed_state.json")
    for key in ("problem", "geometry_seed", "allocation", "call",
                "response_prefix_calls", "candidate_pool", "actions",
                "model_diagnostics", "model_refit_calls", "numerical_settings"):
        if fixed[key] != previous[key]:
            raise ValueError(f"fixed B/160 state changed: {key}")
    if fixed["new_physical_calls"] != 0:
        raise ValueError("crossed diagnostic records physical simulation calls")
    batches = {}
    for label in ("F4", "F5"):
        with np.load(old_folder / f"{label}_draws.npz", allow_pickle=False) as file:
            batches[label] = {key: file[key] for key in file.files}
    originals = {f"{s}{f}{e}": _read(old_folder / f"{s}{f}{e}.json")
                 for s in ("S0", "S1") for f in ("F4", "F5")
                 for e in ("E0", "E1")}
    checked, rows, report = {}, {}, []
    for combination, (y, g) in COMBINATIONS.items():
        with np.load(folder / f"{combination}_draws.npz", allow_pickle=False) as file:
            draw = {key: file[key] for key in file.files}
        checked[combination] = _check_cross_draw(draw, batches[y], batches[g], combination)
        for s in ("S0", "S1"):
            for e in ("E0", "E1"):
                cell = f"{s}{combination}{e}"
                row = _read(folder / f"{cell}.json")
                rows[cell] = row
                report.append(_check_cell(
                    row, folder / f"{cell}_paired_paths.npz", state,
                    fixed["numerical_settings"], originals, batches,
                    checked[combination], combination, s, e))
    for s in ("S0", "S1"):
        for combination in COMBINATIONS:
            if rows[f"{s}{combination}E0"]["selection"] != rows[f"{s}{combination}E1"]["selection"]:
                raise ValueError(f"{s}{combination}: E changed fixed selection")
    by_cell = {row["cell"]: row for row in report}
    factorial = []
    for s in ("S0", "S1"):
        for e in ("E0", "E1"):
            four = {
                name: originals[f"{s}{source}{e}"] if source else rows[f"{s}{name}{e}"]
                for name, source in (("Y4G4", "F4"), ("Y4G5", None),
                                     ("Y5G4", None), ("Y5G5", "F5"))}
            factorial.append({
                "selection": s, "evaluation": e,
                "outcomes": {
                    name: {"selected_type": row["selected_type"],
                           "selected_action": row["selected_pool_index"],
                           "all_zero": row["all_zero_paired_gain"],
                           "nonbaseline_slots": row["nonbaseline_by_fantasy"][
                               "nonbaseline_action_fantasy_slots"]}
                    for name, row in four.items()},
            })
    return {"state": "RZDT2/2026100413 B/160", "cells_complete": 8,
            "new_physical_calls": 0,
            "crossed_rank_maps": {name: indices.tolist() for name, indices in checked.items()},
            "groups": [{"selection": s, "combination": combination,
                        "E0": by_cell[f"{s}{combination}E0"],
                       "E1": by_cell[f"{s}{combination}E1"]}
                       for s in ("S0", "S1") for combination in COMBINATIONS],
            "factorial": factorial,
            "interpretation": "Fixed-batch mechanism comparison; paired MCSE excludes fantasy and action-selection uncertainty."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--old-root", type=Path, default=OLD_ROOT)
    parser.add_argument("--source-root", type=Path, default=old_run.prior.SOURCE_ROOT)
    args = parser.parse_args()
    print(json.dumps(analyze(args.root, args.old_root, args.source_root),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
