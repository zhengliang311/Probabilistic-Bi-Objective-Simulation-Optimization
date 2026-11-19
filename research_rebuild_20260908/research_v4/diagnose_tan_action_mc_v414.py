"""Cross the saved F4/F5 objective and constraint fantasies at B/160.

Within each fixed body/tail stratum, a constraint value from the other batch
replaces the value at the same constraint rank. No simulation or analytic
truth is used; the v4.13 S/E arrays are reconstructed from their fixed seeds.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from . import diagnose_tan_action_mc_crossed as prior
from . import diagnose_tan_action_mc_v412 as v412
from . import diagnose_tan_action_mc_v413 as v413


OUTPUT_ROOT = prior.ROOT / "outputs/tan_action_mc_v414_20261004"
SOURCE_BATCH_ROOT = v413.OUTPUT_ROOT / "B"
CROSSES = {"Y4G5": ("F4", "F5"), "Y5G4": ("F5", "F4")}


def load_saved_fantasies(source_batch_root=SOURCE_BATCH_ROOT):
    """Use the F4/F5 arrays actually saved before the original eight cells."""
    root = Path(source_batch_root)
    batches = {}
    for label in ("F4", "F5"):
        with np.load(root / f"{label}_draws.npz", allow_pickle=False) as saved:
            batches[label] = {key: saved[key].copy() for key in saved.files}
        expected = v413.weighted_fantasy_draws(label)
        if set(batches[label]) != set(expected) or any(
                not np.array_equal(batches[label][key], value)
                for key, value in expected.items()):
            raise ValueError(f"saved {label} fantasies differ from the original draw")
    return batches


def rank_cross_batch(objective_source, risk_source):
    """Pair sorted G ranks separately in the body and upper-tail strata."""
    y_strata = objective_source["stratum_by_fantasy"]
    g_strata = risk_source["stratum_by_fantasy"]
    source_indices = np.empty(v413.FANTASIES, dtype=np.int64)
    for stratum, count in ((0, v413.BODY_COUNT), (1, v413.TAIL_COUNT)):
        y_indices = np.flatnonzero(y_strata == stratum)
        g_indices = np.flatnonzero(g_strata == stratum)
        if len(y_indices) != count or len(g_indices) != count:
            raise ValueError("saved fantasy stratum counts changed")
        y_rank_order = y_indices[np.argsort(
            objective_source["risk_normals"][y_indices], kind="stable")]
        g_rank_order = g_indices[np.argsort(
            risk_source["risk_normals"][g_indices], kind="stable")]
        source_indices[y_rank_order] = g_rank_order
    weights = objective_source["fantasy_weights"].copy()
    if (not np.array_equal(np.sort(source_indices), np.arange(v413.FANTASIES))
            or not np.array_equal(g_strata[source_indices], y_strata)
            or not np.isclose(weights.sum(), 1.)
            or not np.isclose(weights[y_strata == 0].sum(), v413.BODY_MASS)
            or not np.isclose(weights[y_strata == 1].sum(), v413.TAIL_MASS)):
        raise ValueError("crossed fantasy mapping does not preserve strata")
    return {
        "objective_normals": objective_source["objective_normals"].copy(),
        "risk_normals": risk_source["risk_normals"][source_indices].copy(),
        "risk_uniforms": risk_source["risk_uniforms"][source_indices].copy(),
        "stratum_by_fantasy": y_strata.copy(),
        "fantasy_weights": weights,
        "objective_source_indices": np.arange(v413.FANTASIES, dtype=np.int64),
        "risk_source_indices": source_indices,
    }


def cross_batches(batches):
    return {
        label: rank_cross_batch(batches[y_label], batches[g_label])
        for label, (y_label, g_label) in CROSSES.items()
    }


def _role_streams(s, batch, e):
    y_label, g_label = CROSSES[batch]
    return {
        s: v413.ALL_ROLE_STREAMS[s],
        y_label: v413.ALL_ROLE_STREAMS[y_label],
        g_label: v413.ALL_ROLE_STREAMS[g_label],
        e: v413.ALL_ROLE_STREAMS[e],
    }


def score_cell(state, s, batch, e, draws):
    """Use the unchanged weighted v4.13 score path for each crossed batch."""
    alias_draws = {s: draws[s], "F4": draws[batch], e: draws[e]}
    summary, paths = v413.score_cell(state, s, "F4", e, alias_draws)
    y_label, g_label = CROSSES[batch]
    summary["cell"] = f"{s}{batch}{e}"
    summary["fantasy_batch"] = batch
    summary["role_streams"] = _role_streams(s, batch, e)
    summary["source_streams"] = {
        "objective": {"label": y_label, "seed": v413.ALL_ROLE_STREAMS[y_label]},
        "risk": {"label": g_label, "seed": v413.ALL_ROLE_STREAMS[g_label]},
    }
    summary["objective_source_indices"] = draws[batch][
        "objective_source_indices"].tolist()
    summary["risk_source_indices"] = draws[batch]["risk_source_indices"].tolist()
    return summary, paths


def _check_saved_cell(saved, paths_path, state, s, batch, e, draws):
    cell = f"{s}{batch}{e}"
    indices = state["parameters"]["action_indices"]
    expected_settings = {
        "selection_paths": v413.SELECTION_PATHS,
        "fantasies": v413.FANTASIES,
        "evaluation_paths": v413.EVALUATION_PATHS,
        "terminal": state["terminal"],
    }
    if (saved["cell"] != cell or saved["fantasy_batch"] != batch
            or saved["role_streams"] != _role_streams(s, batch, e)
            or saved["numerical_settings"] != prior._plain(expected_settings)
            or saved["action_indices_in_path_file_order"] != indices.tolist()
            or saved["paired_paths_file"] != paths_path.name
            or saved["fantasy_weights"] != draws[batch]["fantasy_weights"].tolist()
            or saved["risk_source_indices"] != draws[batch]["risk_source_indices"].tolist()):
        raise ValueError(f"saved crossed cell metadata differs: {cell}")
    with np.load(paths_path, allow_pickle=False) as saved_paths:
        path_indices = saved_paths["action_indices"]
        gains = saved_paths["paired_gains"]
    if (not np.array_equal(path_indices, indices)
            or gains.shape != (len(indices), v413.EVALUATION_PATHS)):
        raise ValueError(f"saved crossed paired paths differ: {cell}")
    scored = {row["action_index"]: row for row in saved["independent_action_scores"]}
    if set(scored) != set(map(int, indices)):
        raise ValueError(f"saved crossed action scores differ: {cell}")
    for index, path in zip(indices, gains):
        row = scored[int(index)]
        mean = float(path.mean())
        se = float(np.std(path, ddof=1)/np.sqrt(v413.EVALUATION_PATHS))
        if (not np.isclose(row["paired_gain"], mean, rtol=1e-12, atol=1e-14)
                or not np.isclose(row["paired_gain_standard_error"], se,
                                  rtol=1e-12, atol=1e-14)):
            raise ValueError(f"saved crossed path summary differs: {cell}/{index}")


def run_state(source_root=prior.SOURCE_ROOT,
              source_batch_root=SOURCE_BATCH_ROOT, output_root=OUTPUT_ROOT):
    state = v412._fixed_state(source_root, "B")
    source_batches = load_saved_fantasies(source_batch_root)
    crossed = cross_batches(source_batches)
    draws = {
        **{s: prior._selection_draws(state["parameters"], "B", s)
           for s in ("S0", "S1")},
        **crossed,
        **{e: prior._evaluation_draws(state["parameters"], "B", e)
           for e in ("E0", "E1")},
    }
    destination = Path(output_root) / "B"
    destination.mkdir(parents=True, exist_ok=True)
    for batch, arrays in crossed.items():
        v412._samples_match_or_save(destination / f"{batch}_draws.npz", arrays)
    fixed = {
        "problem": prior.PROBLEM, "geometry_seed": prior.GEOMETRY_SEED,
        "allocation": "B", "call": prior.CALL,
        "response_prefix_calls": prior.CALL-1, "new_physical_calls": 0,
        "candidate_pool": state["pool"],
        "actions": state["original"]["actions"],
        "model_diagnostics": state["original"]["model_diagnostics"],
        "model_refit_calls": state["original"]["model_refit_calls"],
        "source_fantasy_draw_files": [
            str(Path(source_batch_root) / "F4_draws.npz"),
            str(Path(source_batch_root) / "F5_draws.npz")],
        "crossed_fantasy_draw_files": [
            f"{batch}_draws.npz" for batch in CROSSES],
        "numerical_settings": {
            "selection_paths": v413.SELECTION_PATHS,
            "fantasies": v413.FANTASIES,
            "evaluation_paths": v413.EVALUATION_PATHS,
            "terminal": state["terminal"]},
    }
    fixed_path = destination / "fixed_state.json"
    if fixed_path.exists():
        if prior._read(fixed_path) != prior._plain(fixed):
            raise ValueError("saved crossed fixed state differs")
    else:
        with fixed_path.open("x", encoding="utf-8") as out:
            json.dump(prior._plain(fixed), out, ensure_ascii=False, indent=2)
            out.write("\n")
    completed = []
    for s in ("S0", "S1"):
        for batch in CROSSES:
            for e in ("E0", "E1"):
                cell = f"{s}{batch}{e}"
                summary_path = destination / f"{cell}.json"
                paths_path = destination / f"{cell}_paired_paths.npz"
                if summary_path.exists() and paths_path.exists():
                    _check_saved_cell(
                        prior._read(summary_path), paths_path,
                        state, s, batch, e, draws)
                    completed.append(cell)
                    continue
                if summary_path.exists() or paths_path.exists():
                    raise RuntimeError(f"incomplete crossed cell: {cell}")
                summary, paths = score_cell(state, s, batch, e, draws)
                with paths_path.open("xb") as out:
                    np.savez_compressed(
                        out, action_indices=state["parameters"]["action_indices"],
                        paired_gains=paths)
                summary["paired_paths_file"] = paths_path.name
                with summary_path.open("x", encoding="utf-8") as out:
                    json.dump(summary, out, ensure_ascii=False, indent=2)
                    out.write("\n")
                completed.append(cell)
                print(json.dumps({
                    "cell": cell, "selected_type": summary["selected_type"],
                    "all_zero": summary["all_zero_paired_gain"],
                    "nonbaseline_slots": summary["nonbaseline_by_fantasy"][
                        "nonbaseline_action_fantasy_slots"],
                    "seconds": summary["seconds"], "new_physical_calls": 0,
                }), flush=True)
    return {"state": "RZDT2/2026100413 B/160",
            "numerical_cells": len(completed), "cells_complete": completed,
            "new_physical_calls": 0}


def smoke(source_root=prior.SOURCE_ROOT,
          source_batch_root=SOURCE_BATCH_ROOT):
    state = v412._fixed_state(source_root, "B")
    crossed = cross_batches(load_saved_fantasies(source_batch_root))
    return {
        "candidate_pool": len(state["pool"]),
        "actions": len(state["parameters"]["action_indices"]),
        "response_prefix_calls": prior.CALL-1,
        "crossed_batches": {
            label: {"body": int(np.count_nonzero(
                        draw["stratum_by_fantasy"] == 0)),
                    "tail": int(np.count_nonzero(
                        draw["stratum_by_fantasy"] == 1)),
                    "weight_sum": float(draw["fantasy_weights"].sum()),
                    "tail_weight": float(draw["fantasy_weights"][
                        draw["stratum_by_fantasy"] == 1].sum())}
            for label, draw in crossed.items()},
        "formal_cells_run": 0, "new_physical_calls": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "smoke", "run"))
    parser.add_argument("--source-root", type=Path, default=prior.SOURCE_ROOT)
    parser.add_argument("--source-batch-root", type=Path,
                        default=SOURCE_BATCH_ROOT)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    if args.command == "plan":
        result = {
            "state": "RZDT2/2026100413 B/160",
            "crosses": CROSSES, "selection_streams": ["S0", "S1"],
            "evaluation_streams": ["E0", "E1"],
            "selection_paths": v413.SELECTION_PATHS,
            "fantasies": v413.FANTASIES,
            "evaluation_paths": v413.EVALUATION_PATHS,
            "numerical_cells": 8, "new_physical_calls": 0}
    elif args.command == "smoke":
        result = smoke(args.source_root, args.source_batch_root)
    else:
        result = run_state(
            args.source_root, args.source_batch_root, args.output_root)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
