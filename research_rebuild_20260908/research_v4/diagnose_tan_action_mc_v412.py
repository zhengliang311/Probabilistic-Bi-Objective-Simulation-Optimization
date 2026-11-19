"""Follow-up numerical diagnostics at the saved RZDT2 A/160 and B/160 states.

B crosses two new 64-fantasy stratified batches with the old S and E arrays.
A crosses two new 1024-path selection batches with the old F and E arrays.
All scoring uses the saved call-1..159 responses; no simulator or truth enters.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtri

from . import diagnose_tan_action_mc_crossed as prior
from .conditional_knowledge_gradient import _draw_paths
from .g0_continuous_kg_pilot import (
    augment_continuous_with_incumbent, continuous_path_kg,
    evaluate_continuous_sets,
)
from .sequential_kg_search import _choose_scored_action


OUTPUT_ROOT = prior.ROOT / "outputs/tan_action_mc_v412_20261004"
NEW_ROLE_STREAMS = {
    "F2": 20261019, "F3": 20261020,
    "S2": 20261021, "S3": 20261022,
}
ALL_ROLE_STREAMS = {**prior.ROLE_STREAMS, **NEW_ROLE_STREAMS}
EVALUATION_PATHS = 8192
FANTASY_STRATA = 64
ARM_ROLES = {
    "B": {"selection": ("S0", "S1"), "fantasy": ("F2", "F3"),
          "evaluation": ("E0", "E1"), "selection_paths": 512,
          "fantasies": 64},
    "A": {"selection": ("S2", "S3"), "fantasy": ("F0", "F1"),
          "evaluation": ("E0", "E1"), "selection_paths": 1024,
          "fantasies": 16},
}


def _rng(label, arm):
    return np.random.default_rng(np.random.SeedSequence([
        NEW_ROLE_STREAMS[label], prior.PROBLEM_CODE,
        prior._action_seed(prior.GEOMETRY_SEED, arm), prior.CALL]))


def stratified_fantasy_draws(arm, label, n_strata=FANTASY_STRATA):
    """Each permuted index has an exact N(0,1) marginal; batch is stratified."""
    if arm != "B" or label not in ("F2", "F3") or n_strata < 2:
        raise ValueError("B/F2 or B/F3 and at least two strata required")
    rng = _rng(label, arm)
    objectives = rng.standard_normal((n_strata, 2))
    within = rng.random(n_strata)
    permutation = rng.permutation(n_strata)
    uniforms = (permutation + within[permutation])/n_strata
    risk = ndtri(uniforms)
    if (not np.isfinite(risk).all()
            or not np.array_equal(np.sort(permutation), np.arange(n_strata))):
        raise RuntimeError("stratified constraint fantasy is incomplete")
    return {
        "objective_normals": objectives,
        "risk_normals": risk,
        "risk_uniforms": uniforms,
        "stratum_index_by_fantasy": permutation,
    }


def selection_draws(parameters, arm, label, n_paths=1024):
    if arm != "A" or label not in ("S2", "S3") or n_paths < 1:
        raise ValueError("A/S2 or A/S3 and positive path count required")
    rng = _rng(label, arm)
    means = parameters["objective_means"]
    covariances = parameters["objective_covariances"]
    return {
        "base_objectives": np.stack([
            _draw_paths(means[:, j], covariances[j], rng, n_paths)
            for j in range(2)], axis=2),
        "base_risk": _draw_paths(
            parameters["risk_mean"], parameters["risk_covariance"], rng, n_paths),
        "objective_auxiliary": rng.standard_normal((n_paths, 2)),
        "risk_auxiliary": rng.standard_normal(n_paths),
        "risk_truncation_uniforms": rng.random(n_paths),
    }


def _samples_match_or_save(path, arrays):
    """Save only the two newly introduced roles; compare exact arrays on resume."""
    if path.exists():
        with np.load(path, allow_pickle=False) as saved:
            if set(saved.files) != set(arrays) or any(
                    not np.array_equal(saved[key], value) for key, value in arrays.items()):
                raise ValueError(f"saved role draw arrays differ: {path}")
    else:
        with path.open("xb") as out:
            np.savez_compressed(out, **arrays)


def _fixed_state(source_root, arm):
    state = prior.prepare_state(source_root, arm)
    old = prior._read(prior.OUTPUT_ROOT / arm / "fixed_state.json")
    if (old["candidate_pool"] != state["pool"]
            or old["actions"] != state["original"]["actions"]
            or old["model_diagnostics"] != state["original"]["model_diagnostics"]
            or old["numerical_settings"]["evaluation_paths"] != EVALUATION_PATHS):
        raise ValueError("saved v4.11 state differs from rebuilt prefix")
    return state


def _draws_for_arm(parameters, arm):
    roles = ARM_ROLES[arm]
    if arm == "B":
        return {
            **{s: prior._selection_draws(parameters, arm, s)
               for s in roles["selection"]},
            **{f: stratified_fantasy_draws(arm, f)
               for f in roles["fantasy"]},
            **{e: prior._evaluation_draws(parameters, arm, e)
               for e in roles["evaluation"]},
        }
    return {
        **{s: selection_draws(parameters, arm, s)
           for s in roles["selection"]},
        **{f: prior._fantasy_draws(arm, f)
           for f in roles["fantasy"]},
        **{e: prior._evaluation_draws(parameters, arm, e)
           for e in roles["evaluation"]},
    }


def _nonbaseline_summary(selection, n_fantasies):
    baseline = set(selection["baseline_indices"])
    nonbaseline_by_fantasy = np.zeros(n_fantasies, dtype=int)
    incumbent_by_fantasy = np.zeros(n_fantasies, dtype=int)
    indices_by_action = {}
    for row in selection["actions"]:
        differing = [i for i, selected in enumerate(row["selected_indices"])
                     if set(selected) != baseline]
        indices_by_action[str(row["action_index"])] = differing
        nonbaseline_by_fantasy[differing] += 1
        incumbent_by_fantasy += np.asarray(row["used_incumbent"], dtype=int)
    return {
        "nonbaseline_action_count_by_fantasy": nonbaseline_by_fantasy.tolist(),
        "nonbaseline_fantasy_indices": np.flatnonzero(
            nonbaseline_by_fantasy).tolist(),
        "nonbaseline_fantasy_indices_by_action": indices_by_action,
        "nonbaseline_action_fantasy_slots": int(nonbaseline_by_fantasy.sum()),
        "incumbent_replacements_by_fantasy": incumbent_by_fantasy.tolist(),
    }


def score_cell(state, arm, s, f, e, draws):
    """All three role arrays are explicit and held at fixed action indices."""
    roles = ARM_ROLES[arm]
    parameters = state["parameters"]
    terminal = state["terminal"]
    started = perf_counter()
    selection = continuous_path_kg(
        **parameters, selection_rng=None, fantasy_rng=None,
        sigma=state["sigma"], n_paths=roles["selection_paths"],
        n_fantasies=roles["fantasies"],
        selection_draws=draws[s], fantasy_draws=draws[f], **terminal)
    for row in selection["actions"]:
        row["type"] = state["labels"][row["action_index"]]
    selection = augment_continuous_with_incumbent(selection)
    selection_seconds = perf_counter()-started
    evaluation = evaluate_continuous_sets(
        **parameters, saved=selection, rng=None, sigma=state["sigma"],
        n_paths=EVALUATION_PATHS, evaluation_draws=draws[e],
        return_path_gains=True, **terminal)
    evaluation_seconds = perf_counter()-started-selection_seconds
    scores = evaluation["actions"]
    path_map = evaluation.pop("paired_paths_by_action")
    indices = parameters["action_indices"]
    paired_paths = np.stack([path_map[int(i)] for i in indices])
    winner = min(scores, key=lambda row: (-row["paired_gain"], row["action_index"]))
    chosen, acquisition = _choose_scored_action(
        state["proposal"], selection, int(winner["action_index"]), False,
        evaluated_actions=scores, all_zero_paired_fallback=True)
    first = {
        kind: next(int(i) for i in indices if state["labels"][int(i)] == kind)
        for kind in ("new", "repeat")}
    best = {
        kind: max((row for row in scores if row["type"] == kind),
                  key=lambda row: (row["paired_gain"], -row["action_index"]))
        for kind in ("new", "repeat")}
    summary = {
        "problem": prior.PROBLEM, "geometry_seed": prior.GEOMETRY_SEED,
        "allocation": arm, "call": prior.CALL,
        "response_prefix_calls": prior.CALL-1, "new_physical_calls": 0,
        "cell": f"{s}{f}{e}",
        "role_streams": {role: ALL_ROLE_STREAMS[role] for role in (s, f, e)},
        "numerical_settings": {
            "selection_paths": roles["selection_paths"],
            "fantasies": roles["fantasies"],
            "evaluation_paths": EVALUATION_PATHS, "terminal": terminal},
        "candidate_pool_size": len(state["pool"]),
        "action_indices_in_path_file_order": indices.tolist(),
        "selection": prior._summarize_selection(selection),
        "nonbaseline_by_fantasy": _nonbaseline_summary(
            selection, roles["fantasies"]),
        "independent_baseline_utility": evaluation["baseline_utility"],
        "independent_baseline_standard_error":
            evaluation["baseline_standard_error"],
        "independent_action_scores": scores,
        "top_gap_paired_mcse": evaluation["top_gap_paired_mcse"],
        "fixed_first_new_minus_first_repeat": prior._paired_contrast(
            path_map, first["new"], first["repeat"]),
        "posthoc_best_new_minus_best_repeat": prior._paired_contrast(
            path_map, best["new"]["action_index"], best["repeat"]["action_index"]),
        "posthoc_contrast_interpretation": (
            "Best-new and best-repeat were chosen using these same scores; "
            "the paired MCSE is conditional description, not a "
            "selection-adjusted significance test."),
        "all_zero_paired_gain": all(
            row["paired_gain"] == 0. for row in scores),
        "acquisition": acquisition,
        "selected_pool_index": int(chosen),
        "selected_design": state["pool"][chosen],
        "selected_type": (
            "repeat" if tuple(state["pool"][chosen]) in state["observed_designs"]
            else "new"),
        "seconds": {"selection": selection_seconds,
                    "evaluation": evaluation_seconds},
    }
    return prior._plain(summary), paired_paths


def _check_saved_cell(saved, path, arm, cell, state):
    roles = ARM_ROLES[arm]
    indices = state["parameters"]["action_indices"]
    role_names = (cell[:2], cell[2:4], cell[4:])
    expected_roles = {role: ALL_ROLE_STREAMS[role] for role in role_names}
    settings = {
        "selection_paths": roles["selection_paths"],
        "fantasies": roles["fantasies"],
        "evaluation_paths": EVALUATION_PATHS,
        "terminal": state["terminal"],
    }
    if (saved["cell"] != cell or saved["allocation"] != arm
            or saved["role_streams"] != expected_roles
            or saved["numerical_settings"] != prior._plain(settings)
            or saved["paired_paths_file"] != path.name
            or saved["action_indices_in_path_file_order"] != indices.tolist()):
        raise ValueError(f"saved cell metadata differs: {cell}")
    with np.load(path, allow_pickle=False) as source:
        path_indices = source["action_indices"]
        paths = source["paired_gains"]
    if (not np.array_equal(path_indices, indices)
            or paths.shape != (16, EVALUATION_PATHS)):
        raise ValueError(f"saved paired paths differ: {cell}")
    scored = {row["action_index"]: row for row in saved["independent_action_scores"]}
    if set(scored) != set(map(int, indices)):
        raise ValueError(f"saved action scores differ: {cell}")
    for action, row_paths in zip(indices, paths):
        row = scored[int(action)]
        mean = float(row_paths.mean())
        se = float(np.std(row_paths, ddof=1)/np.sqrt(EVALUATION_PATHS))
        if (not np.isclose(row["paired_gain"], mean, atol=1e-14, rtol=1e-12)
                or not np.isclose(row["paired_gain_standard_error"], se,
                                  atol=1e-14, rtol=1e-12)):
            raise ValueError(f"saved path summary differs: {cell}/{action}")


def run_state(source_root=prior.SOURCE_ROOT, output_root=OUTPUT_ROOT, arm="B"):
    if arm not in ARM_ROLES:
        raise ValueError("arm must be B or A")
    roles = ARM_ROLES[arm]
    state = _fixed_state(source_root, arm)
    destination = Path(output_root) / arm
    destination.mkdir(parents=True, exist_ok=True)
    draws = _draws_for_arm(state["parameters"], arm)
    for role in (roles["fantasy"] if arm == "B" else roles["selection"]):
        _samples_match_or_save(destination / f"{role}_draws.npz", draws[role])
    fixed = {
        "problem": prior.PROBLEM, "geometry_seed": prior.GEOMETRY_SEED,
        "allocation": arm, "call": prior.CALL,
        "response_prefix_calls": prior.CALL-1, "new_physical_calls": 0,
        "role_streams": ALL_ROLE_STREAMS,
        "candidate_pool": state["pool"],
        "actions": state["original"]["actions"],
        "model_diagnostics": state["original"]["model_diagnostics"],
        "model_refit_calls": state["original"]["model_refit_calls"],
        "numerical_settings": {
            "selection_paths": roles["selection_paths"],
            "fantasies": roles["fantasies"],
            "evaluation_paths": EVALUATION_PATHS,
            "terminal": state["terminal"]},
        "new_role_draw_files": [
            f"{role}_draws.npz" for role in
            (roles["fantasy"] if arm == "B" else roles["selection"])],
        "fit_seconds": state["fit_seconds"],
        "candidate_seconds": state["candidate_seconds"],
    }
    fixed_path = destination / "fixed_state.json"
    if fixed_path.exists():
        prior_saved = prior._read(fixed_path)
        for key in fixed:
            if key not in ("fit_seconds", "candidate_seconds") and (
                    prior_saved[key] != prior._plain(fixed)[key]):
                raise ValueError(f"saved fixed-state metadata differs: {key}")
    else:
        with fixed_path.open("x", encoding="utf-8") as out:
            json.dump(prior._plain(fixed), out, ensure_ascii=False, indent=2)
            out.write("\n")
    completed = []
    for s in roles["selection"]:
        for f in roles["fantasy"]:
            for e in roles["evaluation"]:
                cell = f"{s}{f}{e}"
                summary_path = destination / f"{cell}.json"
                paths_path = destination / f"{cell}_paired_paths.npz"
                if summary_path.exists() and paths_path.exists():
                    _check_saved_cell(
                        prior._read(summary_path), paths_path, arm, cell, state)
                    completed.append(cell)
                    continue
                if summary_path.exists() or paths_path.exists():
                    raise RuntimeError(f"incomplete saved cell: {cell}")
                summary, paths = score_cell(state, arm, s, f, e, draws)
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
                    "nonbaseline_slots":
                        summary["nonbaseline_by_fantasy"]["nonbaseline_action_fantasy_slots"],
                    "seconds": summary["seconds"], "new_physical_calls": 0,
                }), flush=True)
    return {"allocation": arm, "numerical_cells": len(completed),
            "cells_complete": completed, "new_physical_calls": 0}


def smoke(source_root=prior.SOURCE_ROOT):
    """Read-only state and sampling check, with no full numerical cell."""
    if len(ALL_ROLE_STREAMS) != len(set(ALL_ROLE_STREAMS.values())):
        raise ValueError("numerical role streams overlap")
    states = {arm: _fixed_state(source_root, arm) for arm in ("B", "A")}
    layers = {label: stratified_fantasy_draws("B", label)
              for label in ("F2", "F3")}
    for batch in layers.values():
        if not np.array_equal(
                np.sort(batch["stratum_index_by_fantasy"]), np.arange(64)):
            raise RuntimeError("one constraint-fantasy stratum was missed")
    new_selection = {
        label: selection_draws(states["A"]["parameters"], "A", label, n_paths=2)
        for label in ("S2", "S3")}
    return {
        "B": {"candidate_pool": len(states["B"]["pool"]),
              "actions": len(states["B"]["labels"]),
              "constraint_tail_min": float(min(
                  batch["risk_normals"].min() for batch in layers.values())),
              "constraint_tail_max": float(max(
                  batch["risk_normals"].max() for batch in layers.values()))},
        "A": {"candidate_pool": len(states["A"]["pool"]),
              "actions": len(states["A"]["labels"]),
              "selection_smoke_paths": [
                  draw["base_risk"].shape[0] for draw in
                  new_selection.values()]},
        "formal_cells_run": 0, "new_physical_calls": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "smoke", "run-b", "run-a"))
    parser.add_argument("--source-root", type=Path, default=prior.SOURCE_ROOT)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    if args.command == "plan":
        result = {"states": ["B/160", "A/160"],
                  "cells_per_state": 8, "maximum_cells": 16,
                  "B": ARM_ROLES["B"], "A": ARM_ROLES["A"],
                  "evaluation_paths": EVALUATION_PATHS,
                  "new_role_streams": NEW_ROLE_STREAMS,
                  "new_physical_calls": 0}
    elif args.command == "smoke":
        result = smoke(args.source_root)
    else:
        result = run_state(
            args.source_root, args.output_root,
            "B" if args.command == "run-b" else "A")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
