"""Read-only audit of the three-state joint-fantasy numerical comparison.

This checks saved response-prefix states and numerical roles against the
preassigned experiment, then recomputes scores from saved selection records
and 16 x 8192 paired evaluation paths. It does not call a simulator.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from . import analyze_tan_action_mc_v413 as prior_audit
from . import diagnose_tan_action_mc_v415 as run
from .conditional_knowledge_gradient import _draw_paths


PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
METHODS = ("Y0", "Y1", "F0", "F1")
SELECTIONS = ("S0", "S1")
EVALUATIONS = ("E0", "E1")
STREAMS = {
    "S0": 20261025, "S1": 20261026,
    "Y0": 20261027, "Y1": 20261028,
    "F0": 20261029, "F1": 20261030,
    "E0": 20261031, "E1": 20261032,
}
SELECTION_PATHS = 512
EVALUATION_PATHS = 8192
GEOMETRY_SEED = 2026100414


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _draw_rng(problem, role):
    code = int(problem[-1])
    return np.random.default_rng(np.random.SeedSequence([
        STREAMS[role], code, GEOMETRY_SEED*10 + 2, 160]))


def _expected_fantasy(problem, role):
    """Independent construction of the prespecified joint and reference draws."""
    rng = _draw_rng(problem, role)
    if role[0] == "Y":
        base = rng.standard_normal((2, 2))
        body = .95*(np.arange(12) + .5)/12
        tail = .95 + .05*(np.arange(4) + .5)/4
        node = np.concatenate((body, tail))
        uniform = np.repeat(node, 2)
        stratum = np.repeat(np.r_[np.zeros(12, dtype=np.int8),
                                  np.ones(4, dtype=np.int8)], 2)
        weights = np.repeat(np.r_[np.full(12, .95/24),
                                  np.full(4, .05/8)], 2)
        return {"objective_normals": np.tile(base, (16, 1)),
                "risk_uniforms": uniform, "risk_normals": ndtri(uniform),
                "stratum_by_fantasy": stratum, "fantasy_weights": weights,
                "objective_draw_index_by_fantasy": np.tile(np.arange(2), 16),
                "risk_node_index_by_fantasy": np.repeat(np.arange(16), 2)}
    if role[0] == "F":
        objectives = rng.standard_normal((64, 2))
        within = rng.random(64)
        permutation = rng.permutation(64)
        uniform = (permutation + within[permutation])/64
        return {"objective_normals": objectives,
                "risk_uniforms": uniform, "risk_normals": ndtri(uniform),
                "stratum_index_by_fantasy": permutation,
                "fantasy_weights": np.full(64, 1/64)}
    raise ValueError(f"unknown fantasy role: {role}")


def _load_draw(path):
    with np.load(path, allow_pickle=False) as saved:
        return {name: saved[name] for name in saved.files}


def _check_fantasy_draws(problem, folder):
    draws = {}
    for role in METHODS:
        saved = _load_draw(folder / f"{role}_draws.npz")
        expected = _expected_fantasy(problem, role)
        if set(expected) != set(saved) or any(
                not np.array_equal(saved[key], value)
                for key, value in expected.items()):
            raise ValueError(f"{problem}/{role}: fantasy arrays differ from fixed stream")
        uniforms = saved["risk_uniforms"]
        if (not np.allclose(ndtr(saved["risk_normals"]), uniforms,
                            rtol=0, atol=1e-15)
                or not prior_audit._close(saved["fantasy_weights"].sum(), 1.)):
            raise ValueError(f"{problem}/{role}: constraint nodes or mass differ")
        draws[role] = saved
    if (np.array_equal(draws["Y0"]["objective_normals"],
                       draws["Y1"]["objective_normals"])
            or np.array_equal(draws["F0"]["objective_normals"],
                              draws["F1"]["objective_normals"])):
        raise ValueError(f"{problem}: independent fantasy streams coincide")
    return draws


def _expected_path_draws(state, problem, role):
    rng = _draw_rng(problem, role)
    parameters = state["parameters"]
    n_paths = SELECTION_PATHS if role[0] == "S" else EVALUATION_PATHS
    means, covariances = (parameters["objective_means"],
                          parameters["objective_covariances"])
    draws = {
        "base_objectives": np.stack([
            _draw_paths(means[:, j], covariances[j], rng, n_paths)
            for j in range(2)], axis=2),
        "base_risk": _draw_paths(parameters["risk_mean"],
                                 parameters["risk_covariance"], rng, n_paths),
        "objective_auxiliary": rng.standard_normal((n_paths, 2)),
        "risk_auxiliary": rng.standard_normal(n_paths),
    }
    if role[0] == "S":
        draws["risk_truncation_uniforms"] = rng.random(n_paths)
    return draws


def _check_path_draws(state, problem, folder):
    for role in (*SELECTIONS, *EVALUATIONS):
        saved = _load_draw(folder / f"{role}_draws.npz")
        expected = _expected_path_draws(state, problem, role)
        if set(saved) != set(expected) or any(
                not np.array_equal(saved[key], value)
                for key, value in expected.items()):
            raise ValueError(f"{problem}/{role}: path arrays differ from fixed stream")


def _check_selection(row, weights, indices):
    selection = row["selection"]
    n = len(weights)
    if (selection["fantasy_weights"] != weights.tolist()
            or selection["fantasy_outer_standard_error"] is not None
            or len(selection["actions"]) != len(indices)
            or [action["action_index"] for action in selection["actions"]] != indices):
        raise ValueError(f"{row['cell']}: selection weights or action order differ")
    baseline = set(selection["baseline_indices"])
    counts = np.zeros(n, dtype=int)
    replacements = 0
    differing_by_action = {}
    for action in selection["actions"]:
        fields = ("selected_indices", "greedy_indices", "posterior_utilities",
                  "incumbent_posterior_utilities", "greedy_utilities",
                  "used_incumbent", "fantasy_objective_observations",
                  "fantasy_g_observations")
        if any(len(action[field]) != n for field in fields):
            raise ValueError(f"{row['cell']}: selection fantasy length differs")
        posterior = np.asarray(action["posterior_utilities"])
        incumbent = np.asarray(action["incumbent_posterior_utilities"])
        if (not prior_audit._close(action["kg"],
                                  weights @ posterior - selection["baseline_utility"])
                or not prior_audit._close(action["paired_gain"],
                                          weights @ (posterior-incumbent))):
            raise ValueError(f"{row['cell']}: weighted selection score differs")
        differing = []
        for j, replaced in enumerate(action["used_incumbent"]):
            if replaced:
                replacements += 1
                if (set(action["selected_indices"][j]) != baseline
                        or not prior_audit._close(posterior[j], incumbent[j])):
                    raise ValueError(f"{row['cell']}: incumbent terminal differs")
            elif (action["selected_indices"][j] != action["greedy_indices"][j]
                  or not prior_audit._close(posterior[j],
                                            action["greedy_utilities"][j])):
                raise ValueError(f"{row['cell']}: greedy terminal differs")
            if set(action["selected_indices"][j]) != baseline:
                counts[j] += 1
                differing.append(j)
        differing_by_action[str(action["action_index"])] = differing
    recorded = row["nonbaseline_by_fantasy"]
    if (selection["incumbent_replacements"] != replacements
            or recorded["nonbaseline_action_count_by_fantasy"] != counts.tolist()
            or recorded["nonbaseline_action_fantasy_slots"] != int(counts.sum())
            or recorded["nonbaseline_fantasy_indices"] != np.flatnonzero(counts).tolist()
            or recorded["nonbaseline_fantasy_indices_by_action"] != differing_by_action):
        raise ValueError(f"{row['cell']}: fantasy terminal counts differ")
    return counts


def _check_joint_product_observations(row):
    """Two objective draws are reused at every one of the 16 G nodes."""
    for action in row["selection"]["actions"]:
        objective = np.asarray(action["fantasy_objective_observations"])
        risk = np.asarray(action["fantasy_g_observations"])
        if (objective.shape != (32, 2) or risk.shape != (32,)
                or not np.array_equal(objective.reshape(16, 2, 2),
                                      np.broadcast_to(objective[:2], (16, 2, 2)))
                or not np.array_equal(risk.reshape(16, 2)[:, 0],
                                      risk.reshape(16, 2)[:, 1])):
            raise ValueError(f"{row['cell']}: Y/G Cartesian fantasy reuse differs")


def _check_scores_and_action(row, path, indices, weights, state):
    with np.load(path, allow_pickle=False) as source:
        if set(source.files) != {"action_indices", "paired_gains"}:
            raise ValueError(f"{row['cell']}: paired path fields differ")
        path_indices, gains = source["action_indices"], source["paired_gains"]
    if (path_indices.tolist() != indices
            or gains.shape != (len(indices), EVALUATION_PATHS)):
        raise ValueError(f"{row['cell']}: paired path order or size differ")
    score_rows = row["independent_action_scores"]
    if [item["action_index"] for item in score_rows] != indices:
        raise ValueError(f"{row['cell']}: independent action order differs")
    paths = dict(zip(indices, gains))
    for scored in score_rows:
        sample = paths[scored["action_index"]]
        if (not prior_audit._close(scored["paired_gain"], sample.mean())
                or not prior_audit._close(
                    scored["paired_gain_standard_error"],
                    np.std(sample, ddof=1)/np.sqrt(len(sample)))
                or scored["n_saved_fantasies"] != len(weights)):
            raise ValueError(f"{row['cell']}: score differs from paired paths")
    ranked = sorted(score_rows,
                    key=lambda item: (-item["paired_gain"], item["action_index"]))
    top, second = ranked[:2]
    gap = prior_audit._pair(paths, top["action_index"], second["action_index"])
    if not prior_audit._close(row["top_gap_paired_mcse"], gap["paired_mcse"]):
        raise ValueError(f"{row['cell']}: top-two paired MCSE differs")
    for field in ("fixed_first_new_minus_first_repeat",
                  "posthoc_best_new_minus_best_repeat"):
        prior_audit._check_recorded_pair(row, paths, field)
    first = {kind: next(index for index in indices
                        if state["labels"][index] == kind)
             for kind in ("new", "repeat")}
    best = {kind: max((item for item in score_rows if item["type"] == kind),
                      key=lambda item: (item["paired_gain"], -item["action_index"]))
            for kind in ("new", "repeat")}
    if (row["fixed_first_new_minus_first_repeat"]["first_action"] != first["new"]
            or row["fixed_first_new_minus_first_repeat"]["second_action"] != first["repeat"]
            or row["posthoc_best_new_minus_best_repeat"]["first_action"] != best["new"]["action_index"]
            or row["posthoc_best_new_minus_best_repeat"]["second_action"] != best["repeat"]["action_index"]):
        raise ValueError(f"{row['cell']}: action contrast indices differ")
    all_zero = all(scored["paired_gain"] == 0. for scored in score_rows)
    fallback = state["pool"].index(list(state["proposal"].selected_design))
    selected = fallback if all_zero else top["action_index"]
    selected_design = state["pool"][selected]
    selected_type = ("repeat" if tuple(selected_design) in state["observed_designs"]
                     else "new")
    if (row["all_zero_paired_gain"] != all_zero
            or row["acquisition"]["fallback_triggered"] != all_zero
            or row["selected_pool_index"] != selected
            or row["selected_design"] != selected_design
            or row["selected_type"] != selected_type):
        raise ValueError(f"{row['cell']}: action ranking or fallback differs")
    return {"ranked_actions": [item["action_index"] for item in ranked],
            "top_action": top["action_index"], "top_type": top["type"],
            "top_score": top["paired_gain"],
            "second_action": second["action_index"],
            "top_gap": gap["difference"],
            "top_gap_paired_mcse": gap["paired_mcse"],
            "selected_action": selected, "selected_type": selected_type,
            "all_zero": all_zero}


def _check_fixed_state(problem, folder, state):
    fixed = _read(folder / "fixed_state.json")
    original = state["original"]
    settings = original["settings"]
    if (fixed["problem"] != problem
            or fixed["geometry_seed"] != GEOMETRY_SEED
            or fixed["allocation"] != "B" or fixed["call"] != 160
            or fixed["response_prefix_calls"] != 159
            or fixed["new_physical_calls"] != 0
            or fixed["candidate_pool"] != original["candidate_pool"]
            or fixed["actions"] != original["actions"]
            or fixed["model_diagnostics"] != original["model_diagnostics"]
            or fixed["model_refit_calls"] != original["model_refit_calls"]
            or fixed["role_streams"] != STREAMS
            or fixed["terminal"] != {
                "max_selected": settings["max_selected"],
                "n_validation": settings["validation_replications"],
                "alpha": .05, "delta": settings["delta"]}
            or len(original["actions"]) != 16):
        raise ValueError(f"{problem}: saved fixed state differs from 159-response source")
    return fixed


def _check_cell(problem, folder, state, fixed, fantasy, s, method, e):
    cell = f"{s}{method}{e}"
    row = _read(folder / f"{cell}.json")
    path = folder / f"{cell}_paired_paths.npz"
    weights = fantasy[method]["fantasy_weights"]
    indices = state["parameters"]["action_indices"].tolist()
    expected_roles = {role: STREAMS[role] for role in (s, method, e)}
    settings = {"selection_paths": SELECTION_PATHS,
                "fantasies": len(weights),
                "evaluation_paths": EVALUATION_PATHS,
                "terminal": fixed["terminal"]}
    strata = (fantasy[method]["stratum_by_fantasy"] if method[0] == "Y"
              else fantasy[method]["stratum_index_by_fantasy"])
    if (row["problem"] != problem
            or row["geometry_seed"] != GEOMETRY_SEED
            or row["allocation"] != "B" or row["call"] != 160
            or row["response_prefix_calls"] != 159
            or row["new_physical_calls"] != 0
            or row["cell"] != cell
            or row["role_streams"] != expected_roles
            or row["numerical_settings"] != settings
            or row["candidate_pool_size"] != len(state["pool"])
            or row["action_indices_in_path_file_order"] != indices
            or row["paired_paths_file"] != path.name
            or row["fantasy_weights"] != weights.tolist()
            or row["fantasy_stratum_by_index"] != strata.tolist()
            or row["selection_shared_across_e"] is not True
            or "conditional on this weighted fantasy batch" not in
               row["independent_standard_error_scope"]):
        raise ValueError(f"{problem}/{cell}: metadata or numerical roles differ")
    counts = _check_selection(row, weights, indices)
    if (any(item["type"] != state["labels"][item["action_index"]]
            for item in row["selection"]["actions"])
            or any(item["type"] != state["labels"][item["action_index"]]
                   for item in row["independent_action_scores"])):
        raise ValueError(f"{problem}/{cell}: new/repeat action labels differ")
    if method[0] == "Y":
        _check_joint_product_observations(row)
    result = _check_scores_and_action(row, path, indices, weights, state)
    top_selection = next(item for item in row["selection"]["actions"]
                         if item["action_index"] == result["top_action"])
    baseline = set(row["selection"]["baseline_indices"])
    top_terminal = top_selection["selected_indices"]
    seconds = row["seconds"]
    if not all(np.isfinite(seconds[k]) and seconds[k] >= 0.
               for k in ("selection", "evaluation")):
        raise ValueError(f"{problem}/{cell}: invalid numerical timing")
    result.update({"cell": cell, "nonbaseline_slots": int(counts.sum()),
                   "top_terminal_set_count": len({tuple(x) for x in top_terminal}),
                   "top_terminal_nonbaseline_slots": sum(
                       set(x) != baseline for x in top_terminal),
                   "independent_objective_draws": 2 if method[0] == "Y" else 64,
                   "selection_seconds": seconds["selection"],
                   "evaluation_seconds": seconds["evaluation"]})
    return row, result


def analyze(root=run.OUTPUT_ROOT, source_root=run.SOURCE_ROOT,
            problems=PROBLEMS):
    if len(STREAMS) != len(set(STREAMS.values())):
        raise ValueError("numerical role streams overlap")
    report = {}
    for problem in problems:
        folder = Path(root) / f"{problem}_{GEOMETRY_SEED}_B"
        state = run.prepare_state(source_root, problem)
        fixed = _check_fixed_state(problem, folder, state)
        fantasy = _check_fantasy_draws(problem, folder)
        _check_path_draws(state, problem, folder)
        rows, cells = {}, []
        for s in SELECTIONS:
            for method in METHODS:
                for e in EVALUATIONS:
                    row, result = _check_cell(
                        problem, folder, state, fixed, fantasy, s, method, e)
                    rows[(s, method, e)] = row
                    cells.append(result)
        for s in SELECTIONS:
            for method in METHODS:
                if (rows[(s, method, "E0")]["selection"] !=
                        rows[(s, method, "E1")]["selection"]):
                    raise ValueError(f"{problem}/{s}{method}: E changed selection")
        for s in SELECTIONS:
            for e in EVALUATIONS:
                batch = [rows[(s, method, e)] for method in METHODS]
                for field in ("baseline_indices", "baseline_utility",
                              "validation_cutoff"):
                    if len({json.dumps(row["selection"][field]) for row in batch}) != 1:
                        raise ValueError(f"{problem}/{s}{e}: fantasy changed S baseline")
                if len({row["independent_baseline_utility"] for row in batch}) != 1:
                    raise ValueError(f"{problem}/{s}{e}: fantasy changed S/E baseline")
        for method in METHODS:
            for e in EVALUATIONS:
                first, second = (rows[(s, method, e)]["selection"]
                                 for s in SELECTIONS)
                for a, b in zip(first["actions"], second["actions"]):
                    if (a["action_index"] != b["action_index"]
                            or a["fantasy_objective_observations"] !=
                               b["fantasy_objective_observations"]
                            or a["fantasy_g_observations"] !=
                               b["fantasy_g_observations"]):
                        raise ValueError(f"{problem}/{method}{e}: S changed fantasy")
        computational_seconds = sum(
            rows[(s, method, "E0")]["seconds"]["selection"]
            for s in SELECTIONS for method in METHODS) + sum(
            row["seconds"]["evaluation"] for row in rows.values())
        report[problem] = {"cells_complete": len(cells),
                           "new_physical_calls": 0,
                           "numerical_seconds_excluding_duplicate_selection": computational_seconds,
                           "cells": cells}
    return {"states": report, "cells_complete": sum(
        part["cells_complete"] for part in report.values()),
        "new_physical_calls": 0,
        "interpretation": "Y0/Y1 each use only two independent objective draws, reused over 16 constraint nodes to form 32 product slots. Saved-state numerical consistency only; paired MCSE excludes fantasy and action-selection uncertainty."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=run.OUTPUT_ROOT)
    parser.add_argument("--source-root", type=Path, default=run.SOURCE_ROOT)
    parser.add_argument("--problem", choices=PROBLEMS)
    args = parser.parse_args()
    problems = (args.problem,) if args.problem else PROBLEMS
    print(json.dumps(analyze(args.root, args.source_root, problems),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
