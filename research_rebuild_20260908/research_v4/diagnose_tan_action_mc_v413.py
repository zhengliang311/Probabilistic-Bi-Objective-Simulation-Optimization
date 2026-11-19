"""Weighted 16-fantasy tail diagnostic on the saved RZDT2 B/160 state.

Two preassigned fantasy batches cross the old S0/S1 and E0/E1 arrays. There
are no simulator calls or analytic-truth reads in this module.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtri

from . import diagnose_tan_action_mc_crossed as prior
from . import diagnose_tan_action_mc_v412 as v412
from .g0_continuous_kg_pilot import (
    augment_continuous_with_incumbent, continuous_path_kg,
    evaluate_continuous_sets,
)
from .sequential_kg_search import _choose_scored_action


OUTPUT_ROOT = prior.ROOT / "outputs/tan_action_mc_v413_20261004"
NEW_FANTASY_STREAMS = {"F4": 20261023, "F5": 20261024}
ALL_ROLE_STREAMS = {**v412.ALL_ROLE_STREAMS, **NEW_FANTASY_STREAMS}
BODY_COUNT, TAIL_COUNT = 12, 4
FANTASIES = BODY_COUNT + TAIL_COUNT
BODY_MASS, TAIL_MASS = .95, .05
SELECTION_PATHS = 512
EVALUATION_PATHS = 8192


def _fantasy_rng(label):
    return np.random.default_rng(np.random.SeedSequence([
        NEW_FANTASY_STREAMS[label], prior.PROBLEM_CODE,
        prior._action_seed(prior.GEOMETRY_SEED, "B"), prior.CALL]))


def weighted_fantasy_draws(label):
    """Two independent strata with each index carrying its fixed mass."""
    if label not in NEW_FANTASY_STREAMS:
        raise ValueError("fantasy role must be F4 or F5")
    rng = _fantasy_rng(label)
    objectives = rng.standard_normal((FANTASIES, 2))
    body = BODY_MASS*rng.random(BODY_COUNT)
    tail = BODY_MASS + TAIL_MASS*rng.random(TAIL_COUNT)
    uniforms = np.concatenate((body, tail))
    strata = np.concatenate((
        np.zeros(BODY_COUNT, dtype=np.int8),
        np.ones(TAIL_COUNT, dtype=np.int8)))
    weights = np.concatenate((
        np.full(BODY_COUNT, BODY_MASS/BODY_COUNT),
        np.full(TAIL_COUNT, TAIL_MASS/TAIL_COUNT)))
    order = rng.permutation(FANTASIES)
    uniforms, strata, weights = (
        array[order] for array in (uniforms, strata, weights))
    risk = ndtri(uniforms)
    if not np.isfinite(risk).all():
        raise RuntimeError("fantasy normal scores must be finite")
    return {
        "objective_normals": objectives,
        "risk_normals": risk,
        "risk_uniforms": uniforms,
        "stratum_by_fantasy": strata,
        "fantasy_weights": weights,
        "permutation": order,
    }


def _draws(parameters):
    return {
        **{s: prior._selection_draws(parameters, "B", s)
           for s in ("S0", "S1")},
        **{f: weighted_fantasy_draws(f) for f in ("F4", "F5")},
        **{e: prior._evaluation_draws(parameters, "B", e)
           for e in ("E0", "E1")},
    }


def score_cell(state, s, f, e, draws):
    """The same fantasy weights enter selection and independent evaluation."""
    parameters, terminal = state["parameters"], state["terminal"]
    weights = draws[f]["fantasy_weights"]
    started = perf_counter()
    selection = continuous_path_kg(
        **parameters, selection_rng=None, fantasy_rng=None,
        sigma=state["sigma"], n_paths=SELECTION_PATHS,
        n_fantasies=FANTASIES, selection_draws=draws[s],
        fantasy_draws=draws[f], fantasy_weights=weights, **terminal)
    for row in selection["actions"]:
        row["type"] = state["labels"][row["action_index"]]
    selection = augment_continuous_with_incumbent(selection)
    selection_seconds = perf_counter()-started
    evaluation = evaluate_continuous_sets(
        **parameters, saved=selection, rng=None, sigma=state["sigma"],
        n_paths=EVALUATION_PATHS, evaluation_draws=draws[e],
        fantasy_weights=weights, return_path_gains=True, **terminal)
    evaluation_seconds = perf_counter()-started-selection_seconds
    scores = evaluation["actions"]
    paths = evaluation.pop("paired_paths_by_action")
    indices = parameters["action_indices"]
    paired = np.stack([paths[int(index)] for index in indices])
    winner = min(scores, key=lambda row: (-row["paired_gain"], row["action_index"]))
    selected, acquisition = _choose_scored_action(
        state["proposal"], selection, int(winner["action_index"]), False,
        evaluated_actions=scores, all_zero_paired_fallback=True)
    first = {
        kind: next(int(index) for index in indices
                   if state["labels"][int(index)] == kind)
        for kind in ("new", "repeat")}
    best = {
        kind: max((row for row in scores if row["type"] == kind),
                  key=lambda row: (row["paired_gain"], -row["action_index"]))
        for kind in ("new", "repeat")}
    selection_summary = prior._summarize_selection(selection)
    selection_summary["fantasy_weights"] = selection["fantasy_weights"]
    selection_summary["fantasy_outer_standard_error"] = None
    summary = {
        "problem": prior.PROBLEM, "geometry_seed": prior.GEOMETRY_SEED,
        "allocation": "B", "call": prior.CALL,
        "response_prefix_calls": prior.CALL-1, "new_physical_calls": 0,
        "cell": f"{s}{f}{e}",
        "role_streams": {role: ALL_ROLE_STREAMS[role] for role in (s, f, e)},
        "numerical_settings": {
            "selection_paths": SELECTION_PATHS, "fantasies": FANTASIES,
            "evaluation_paths": EVALUATION_PATHS, "terminal": terminal},
        "candidate_pool_size": len(state["pool"]),
        "action_indices_in_path_file_order": indices.tolist(),
        "fantasy_stratum_by_index": draws[f]["stratum_by_fantasy"].tolist(),
        "fantasy_weights": weights.tolist(),
        "fantasy_weight_interpretation": (
            "body mass .95/12 and upper-tail mass .05/4; "
            "selection outer IID standard errors are not used"),
        "selection": selection_summary,
        "nonbaseline_by_fantasy": v412._nonbaseline_summary(selection, FANTASIES),
        "independent_baseline_utility": evaluation["baseline_utility"],
        "independent_baseline_standard_error":
            evaluation["baseline_standard_error"],
        "independent_action_scores": scores,
        "independent_standard_error_scope":
            evaluation["standard_error_scope"],
        "top_gap_paired_mcse": evaluation["top_gap_paired_mcse"],
        "fixed_first_new_minus_first_repeat": prior._paired_contrast(
            paths, first["new"], first["repeat"]),
        "posthoc_best_new_minus_best_repeat": prior._paired_contrast(
            paths, best["new"]["action_index"], best["repeat"]["action_index"]),
        "all_zero_paired_gain": all(
            row["paired_gain"] == 0. for row in scores),
        "acquisition": acquisition,
        "selected_pool_index": int(selected),
        "selected_design": state["pool"][selected],
        "selected_type": (
            "repeat" if tuple(state["pool"][selected]) in state["observed_designs"]
            else "new"),
        "seconds": {"selection": selection_seconds,
                    "evaluation": evaluation_seconds},
    }
    return prior._plain(summary), paired


def _check_saved_cell(saved, path, cell, state, draws):
    indices = state["parameters"]["action_indices"]
    s, f, e = cell[:2], cell[2:4], cell[4:]
    weights = draws[f]["fantasy_weights"]
    expected_settings = {
        "selection_paths": SELECTION_PATHS, "fantasies": FANTASIES,
        "evaluation_paths": EVALUATION_PATHS, "terminal": state["terminal"]}
    if (saved["cell"] != cell or saved["allocation"] != "B"
            or saved["role_streams"] != {
                role: ALL_ROLE_STREAMS[role] for role in (s, f, e)}
            or saved["numerical_settings"] != prior._plain(expected_settings)
            or saved["action_indices_in_path_file_order"] != indices.tolist()
            or saved["paired_paths_file"] != path.name
            or saved["fantasy_weights"] != weights.tolist()
            or saved["selection"]["fantasy_weights"] != weights.tolist()):
        raise ValueError(f"saved weighted cell metadata differs: {cell}")
    with np.load(path, allow_pickle=False) as source:
        path_indices = source["action_indices"]
        gains = source["paired_gains"]
    if (not np.array_equal(path_indices, indices)
            or gains.shape != (16, EVALUATION_PATHS)):
        raise ValueError(f"saved weighted paired paths differ: {cell}")
    scores = {row["action_index"]: row for row in saved["independent_action_scores"]}
    for index, row_paths in zip(indices, gains):
        if int(index) not in scores:
            raise ValueError(f"saved weighted action score missing: {index}")
        mean = float(row_paths.mean())
        se = float(np.std(row_paths, ddof=1)/np.sqrt(EVALUATION_PATHS))
        row = scores[int(index)]
        if (not np.isclose(row["paired_gain"], mean, rtol=1e-12, atol=1e-14)
                or not np.isclose(row["paired_gain_standard_error"], se,
                                  rtol=1e-12, atol=1e-14)):
            raise ValueError(f"saved weighted path summary differs: {cell}/{index}")


def run_state(source_root=prior.SOURCE_ROOT, output_root=OUTPUT_ROOT):
    state = v412._fixed_state(source_root, "B")
    destination = Path(output_root) / "B"
    destination.mkdir(parents=True, exist_ok=True)
    draws = _draws(state["parameters"])
    for f in ("F4", "F5"):
        v412._samples_match_or_save(destination / f"{f}_draws.npz", draws[f])
    metadata = {
        "problem": prior.PROBLEM, "geometry_seed": prior.GEOMETRY_SEED,
        "allocation": "B", "call": prior.CALL,
        "response_prefix_calls": prior.CALL-1,
        "new_physical_calls": 0,
        "role_streams": ALL_ROLE_STREAMS,
        "candidate_pool": state["pool"],
        "actions": state["original"]["actions"],
        "model_diagnostics": state["original"]["model_diagnostics"],
        "model_refit_calls": state["original"]["model_refit_calls"],
        "numerical_settings": {
            "selection_paths": SELECTION_PATHS, "fantasies": FANTASIES,
            "evaluation_paths": EVALUATION_PATHS, "terminal": state["terminal"]},
        "new_role_draw_files": ["F4_draws.npz", "F5_draws.npz"],
        "fit_seconds": state["fit_seconds"],
        "candidate_seconds": state["candidate_seconds"],
    }
    metadata_path = destination / "fixed_state.json"
    if metadata_path.exists():
        old = prior._read(metadata_path)
        for key in metadata:
            if key not in ("fit_seconds", "candidate_seconds") and (
                    old[key] != prior._plain(metadata)[key]):
                raise ValueError(f"saved weighted state metadata differs: {key}")
    else:
        with metadata_path.open("x", encoding="utf-8") as out:
            json.dump(prior._plain(metadata), out, ensure_ascii=False, indent=2)
            out.write("\n")
    completed = []
    for s in ("S0", "S1"):
        for f in ("F4", "F5"):
            for e in ("E0", "E1"):
                cell = f"{s}{f}{e}"
                summary_path = destination / f"{cell}.json"
                paths_path = destination / f"{cell}_paired_paths.npz"
                if summary_path.exists() and paths_path.exists():
                    _check_saved_cell(
                        prior._read(summary_path), paths_path, cell, state, draws)
                    completed.append(cell)
                    continue
                if summary_path.exists() or paths_path.exists():
                    raise RuntimeError(f"incomplete saved weighted cell: {cell}")
                summary, gains = score_cell(state, s, f, e, draws)
                with paths_path.open("xb") as out:
                    np.savez_compressed(
                        out, action_indices=state["parameters"]["action_indices"],
                        paired_gains=gains)
                summary["paired_paths_file"] = paths_path.name
                with summary_path.open("x", encoding="utf-8") as out:
                    json.dump(summary, out, ensure_ascii=False, indent=2)
                    out.write("\n")
                completed.append(cell)
                print(json.dumps({
                    "cell": cell, "selected_type": summary["selected_type"],
                    "all_zero": summary["all_zero_paired_gain"],
                    "nonbaseline_slots":
                        summary["nonbaseline_by_fantasy"]["nonbaseline_action_fantasy_slots"],
                    "seconds": summary["seconds"], "new_physical_calls": 0,
                }), flush=True)
    return {"state": "RZDT2/2026100413 B/160",
            "numerical_cells": len(completed), "cells_complete": completed,
            "new_physical_calls": 0}


def smoke(source_root=prior.SOURCE_ROOT):
    """Read-only real-prefix and fixed-stratum verification."""
    if len(set(ALL_ROLE_STREAMS.values())) != len(ALL_ROLE_STREAMS):
        raise ValueError("numerical role streams overlap")
    state = v412._fixed_state(source_root, "B")
    batches = {label: weighted_fantasy_draws(label)
               for label in ("F4", "F5")}
    for draw in batches.values():
        strata, weights = draw["stratum_by_fantasy"], draw["fantasy_weights"]
        if (np.count_nonzero(strata == 0) != BODY_COUNT
                or np.count_nonzero(strata == 1) != TAIL_COUNT
                or not np.isclose(weights.sum(), 1.)
                or not np.isclose(weights[strata == 1].sum(), TAIL_MASS)):
            raise RuntimeError("weighted fantasy strata do not match the fixed design")
    return {
        "candidate_pool": len(state["pool"]), "actions": len(state["labels"]),
        "response_prefix_calls": 159,
        "fantasy_batches": {
            label: {"body": int(np.count_nonzero(draw["stratum_by_fantasy"] == 0)),
                    "tail": int(np.count_nonzero(draw["stratum_by_fantasy"] == 1)),
                    "weight_sum": float(draw["fantasy_weights"].sum()),
                    "tail_weight": float(draw["fantasy_weights"][
                        draw["stratum_by_fantasy"] == 1].sum())}
            for label, draw in batches.items()},
        "formal_cells_run": 0, "new_physical_calls": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "smoke", "run"))
    parser.add_argument("--source-root", type=Path, default=prior.SOURCE_ROOT)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    if args.command == "plan":
        result = {
            "state": "RZDT2/2026100413 B/160",
            "selection_streams": ["S0", "S1"],
            "fantasy_streams": NEW_FANTASY_STREAMS,
            "evaluation_streams": ["E0", "E1"],
            "fantasies": FANTASIES, "body_count": BODY_COUNT,
            "tail_count": TAIL_COUNT,
            "body_weight_each": BODY_MASS/BODY_COUNT,
            "tail_weight_each": TAIL_MASS/TAIL_COUNT,
            "numerical_cells": 8, "new_physical_calls": 0}
    elif args.command == "smoke":
        result = smoke(args.source_root)
    else:
        result = run_state(args.source_root, args.output_root)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
