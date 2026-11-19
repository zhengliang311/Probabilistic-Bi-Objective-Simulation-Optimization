"""Joint objective fantasy and fixed constraint-quantile numerical comparison.

Rebuild three saved B/160 decisions from responses 1..159. All subsequent
actions use explicit, saved numerical draws; this module never simulates a
physical response or reads analytic benchmark truth.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtri

from . import diagnose_tan_action_mc_crossed as prior
from . import diagnose_tan_action_mc_v412 as v412
from .adaptive_b_g0_step import (
    AdaptiveStepSettings, _StandardizedG0Risk, _history, _prefix_stats,
    action_rngs,
)
from .candidates import propose_candidates
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import _arrays
from .g0_continuous_kg_pilot import (
    augment_continuous_with_incumbent, continuous_path_kg,
    evaluate_continuous_sets,
)
from .objective_models import fit_objective, update_objective
from .run_tan_initial_allocation import (
    ACTION_STREAM, OUTPUT_ROOT as SOURCE_ROOT, PROBLEM_CODES,
    RESPONSE_STREAM, _action_seed, _continuation_history, _read,
)
from .run_tan_search import REFERENCES
from .sequential_kg_search import _choose_scored_action
from .tan_stress_benchmarks import TanStressBenchmark


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_action_mc_v415_20261004"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
GEOMETRY_SEED = 2026100414
ARM = "B"
CALL = 160
ROLE_STREAMS = {
    "S0": 20261025, "S1": 20261026,
    "Y0": 20261027, "Y1": 20261028,
    "F0": 20261029, "F1": 20261030,
    "E0": 20261031, "E1": 20261032,
}
SELECTION_PATHS = 512
EVALUATION_PATHS = 8192
BODY_COUNT, TAIL_COUNT = 12, 4
BODY_MASS, TAIL_MASS = .95, .05
OBJECTIVE_DRAWS = 2
QUADRATURE_FANTASIES = (BODY_COUNT + TAIL_COUNT) * OBJECTIVE_DRAWS
REFERENCE_FANTASIES = 64
BATCHES = ("Y0", "Y1", "F0", "F1")


def prepare_state(source_root, problem):
    """Reconstruct the original pool and posterior from the fixed prefix."""
    if problem not in PROBLEMS:
        raise ValueError("the saved-state panel has RZDT1, RZDT2 and RZDT5")
    source_root = Path(source_root)
    if _read(source_root / "completion.json")["actual_physical_calls"] != 2112:
        raise ValueError("the saved physical response panel is incomplete")
    block = source_root / f"{problem}_{GEOMETRY_SEED}"
    geometry = _read(block / "geometry.json")
    original = _read(block / ARM / f"decision_{CALL}.json")
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    domain = benchmark.domain
    rows = _continuation_history(block, geometry, ARM, CALL, domain)
    if (len(rows) != CALL-1 or original["calls_before"] != CALL-1
            or original["allocation"] != ARM or original["policy"] != "G0"
            or original["problem_code"] != PROBLEM_CODES[problem]
            or original["arm_seed"] != _action_seed(GEOMETRY_SEED, ARM)
            or original["response_stream"] != RESPONSE_STREAM
            or original["action_stream"] != ACTION_STREAM
            or len(original["actions"]) != 16):
        raise ValueError("the saved B/160 response-before state differs")
    start = perf_counter()
    stats, observations = _history(rows, domain)
    designs, x, counts, means, sse, violations = _arrays(stats, domain)
    anchor = _prefix_stats(observations, 128)
    _, anchor_x, anchor_n, anchor_mean, anchor_sse, _ = _arrays(anchor, domain)
    objectives = tuple(update_objective(
        fit_objective(anchor_x, anchor_n, anchor_mean[:, j], anchor_sse[:, j],
                      residual=True, ard=False),
        x, counts, means[:, j], sse[:, j], refit=False) for j in range(2))
    response_designs = [row.design for row in observations]
    response_x = np.asarray([domain.normalize(point) for point in response_designs])
    g_values = np.asarray([row.constraint for row in observations])
    g0 = fit_constraint_risk(
        response_x, response_designs, g_values,
        residual=False, heteroscedastic=False)
    risk = _StandardizedG0Risk(g0)
    if (not all(model.diagnostics["converged"] for model in objectives)
            or not g0.diagnostics["converged"]):
        raise RuntimeError("saved-state model fit did not converge")
    diagnostics = prior._plain({
        "objectives": [model.diagnostics for model in objectives],
        "risk": g0.diagnostics,
    })
    if (diagnostics != original["model_diagnostics"]
            or original["model_refit_calls"] != {
                "objectives": 128, "risk_amplitude": None}):
        raise ValueError("rebuilt posterior differs from the saved decision")
    fit_seconds = perf_counter()-start

    settings = AdaptiveStepSettings(**original["settings"])
    candidate_rng = action_rngs(
        ACTION_STREAM, PROBLEM_CODES[problem], _action_seed(GEOMETRY_SEED, ARM),
        "G0", CALL-128)["candidate"]
    proposal = propose_candidates(
        domain, designs, means, violations/counts, objectives, risk, candidate_rng,
        alpha=.05, n_global=settings.global_proposals,
        n_guided=settings.guided_proposals, archive_cap=settings.archive_cap,
        n_paths=settings.search_paths, origin_rule="sample_min",
        weight_rule="standard", candidate_rule="coordinate",
        reference=REFERENCES[problem], max_selected=settings.max_selected,
        validation_replications=settings.validation_replications,
        delta=settings.delta)
    pool = [list(point) for point in proposal.pool_designs]
    if pool != original["candidate_pool"]:
        raise ValueError("rebuilt candidate pool differs from the saved decision")
    indices = np.asarray([row["action_index"] for row in original["actions"]], dtype=int)
    if (len(np.unique(indices)) != 16 or np.any(indices < 0)
            or np.any(indices >= len(pool))):
        raise ValueError("saved 16 actions differ from candidate pool")
    labels = {row["action_index"]: row["type"] for row in original["actions"]}
    if set(labels.values()) != {"new", "repeat"}:
        raise ValueError("saved actions do not include new and repeat")
    x_pool = proposal.normalized
    objective_predictions = [model.predict(x_pool) for model in objectives]
    risk_prediction = risk.predict(x_pool, covariance=True)
    parameters = {
        "objective_means": np.column_stack(
            [row["mean"] for row in objective_predictions]),
        "objective_covariances": np.stack(
            [row["covariance"] for row in objective_predictions]),
        "noise_variances": np.column_stack(
            [row["noise_variance"] for row in objective_predictions]),
        "risk_mean": risk_prediction["latent_mean"],
        "risk_covariance": risk_prediction["covariance"],
        "action_indices": indices,
        "reference": REFERENCES[problem],
    }
    terminal = {
        "max_selected": settings.max_selected,
        "n_validation": settings.validation_replications,
        "alpha": .05, "delta": settings.delta,
    }
    return {
        "problem": problem, "parameters": parameters, "terminal": terminal,
        "labels": labels, "proposal": proposal, "pool": pool,
        "observed_designs": {tuple(point) for point in designs},
        "sigma": risk_prediction["noise_sd"], "original": original,
        "fit_seconds": fit_seconds,
        "candidate_seconds": perf_counter()-start-fit_seconds,
    }


def role_rng(problem, label):
    """Use disjoint named streams within each fixed problem and B allocation."""
    if problem not in PROBLEMS or label not in ROLE_STREAMS:
        raise ValueError("unknown fixed problem or numerical role")
    return np.random.default_rng(np.random.SeedSequence([
        ROLE_STREAMS[label], PROBLEM_CODES[problem],
        _action_seed(GEOMETRY_SEED, ARM), CALL]))


def quadrature_fantasies(problem, label):
    if label not in ("Y0", "Y1"):
        raise ValueError("quadrature objective role must be Y0 or Y1")
    objective = role_rng(problem, label).standard_normal((OBJECTIVE_DRAWS, 2))
    body = BODY_MASS*(np.arange(BODY_COUNT)+.5)/BODY_COUNT
    tail = BODY_MASS + TAIL_MASS*(np.arange(TAIL_COUNT)+.5)/TAIL_COUNT
    uniforms = np.concatenate((body, tail))
    strata = np.concatenate((
        np.zeros(BODY_COUNT, dtype=np.int8),
        np.ones(TAIL_COUNT, dtype=np.int8)))
    weights = np.concatenate((
        np.full(BODY_COUNT, BODY_MASS/BODY_COUNT/OBJECTIVE_DRAWS),
        np.full(TAIL_COUNT, TAIL_MASS/TAIL_COUNT/OBJECTIVE_DRAWS)))
    return {
        "objective_normals": np.tile(objective, (BODY_COUNT+TAIL_COUNT, 1)),
        "risk_normals": np.repeat(ndtri(uniforms), OBJECTIVE_DRAWS),
        "risk_uniforms": np.repeat(uniforms, OBJECTIVE_DRAWS),
        "stratum_by_fantasy": np.repeat(strata, OBJECTIVE_DRAWS),
        "fantasy_weights": np.repeat(weights, OBJECTIVE_DRAWS),
        "objective_draw_index_by_fantasy": np.tile(
            np.arange(OBJECTIVE_DRAWS), BODY_COUNT+TAIL_COUNT),
        "risk_node_index_by_fantasy": np.repeat(
            np.arange(BODY_COUNT+TAIL_COUNT), OBJECTIVE_DRAWS),
    }


def reference_fantasies(problem, label):
    if label not in ("F0", "F1"):
        raise ValueError("reference role must be F0 or F1")
    rng = role_rng(problem, label)
    objective = rng.standard_normal((REFERENCE_FANTASIES, 2))
    within = rng.random(REFERENCE_FANTASIES)
    permutation = rng.permutation(REFERENCE_FANTASIES)
    uniforms = (permutation + within[permutation])/REFERENCE_FANTASIES
    return {
        "objective_normals": objective,
        "risk_normals": ndtri(uniforms),
        "risk_uniforms": uniforms,
        "stratum_index_by_fantasy": permutation,
        "fantasy_weights": np.full(REFERENCE_FANTASIES,
                                   1./REFERENCE_FANTASIES),
    }


def role_draws(state):
    problem, parameters = state["problem"], state["parameters"]
    draws = {}
    for label in ("S0", "S1"):
        # The established path constructor accepts a role RNG through a
        # temporary local wrapper only; no old global stream is modified.
        rng = role_rng(problem, label)
        draws[label] = _paths(parameters, rng, SELECTION_PATHS, selection=True)
    for label in ("Y0", "Y1"):
        draws[label] = quadrature_fantasies(problem, label)
    for label in ("F0", "F1"):
        draws[label] = reference_fantasies(problem, label)
    for label in ("E0", "E1"):
        rng = role_rng(problem, label)
        draws[label] = _paths(parameters, rng, EVALUATION_PATHS, selection=False)
    return draws


def _paths(parameters, rng, n_paths, *, selection):
    from .conditional_knowledge_gradient import _draw_paths
    means = parameters["objective_means"]
    covariances = parameters["objective_covariances"]
    result = {
        "base_objectives": np.stack([
            _draw_paths(means[:, j], covariances[j], rng, n_paths)
            for j in range(2)], axis=2),
        "base_risk": _draw_paths(
            parameters["risk_mean"], parameters["risk_covariance"], rng, n_paths),
        "objective_auxiliary": rng.standard_normal((n_paths, 2)),
        "risk_auxiliary": rng.standard_normal(n_paths),
    }
    if selection:
        result["risk_truncation_uniforms"] = rng.random(n_paths)
    return result


def _save_or_match_npz(path, arrays):
    v412._samples_match_or_save(path, arrays)


def _save_or_match_json(path, value):
    value = prior._plain(value)
    if path.exists():
        saved = _read(path)
        for key in value:
            if key not in ("fit_seconds", "candidate_seconds") and saved[key] != value[key]:
                raise ValueError(f"saved numerical state differs: {path}/{key}")
    else:
        with path.open("x", encoding="utf-8") as out:
            json.dump(value, out, ensure_ascii=False, indent=2)
            out.write("\n")


def _selection(state, selection_draws, fantasy_draws):
    weights = fantasy_draws["fantasy_weights"]
    start = perf_counter()
    selected = continuous_path_kg(
        **state["parameters"], selection_rng=None, fantasy_rng=None,
        sigma=state["sigma"], n_paths=SELECTION_PATHS,
        n_fantasies=len(weights), selection_draws=selection_draws,
        fantasy_draws=fantasy_draws, fantasy_weights=weights,
        **state["terminal"])
    for row in selected["actions"]:
        row["type"] = state["labels"][row["action_index"]]
    return augment_continuous_with_incumbent(selected), perf_counter()-start


def _evaluate(state, s, batch, e, draws, selection, selection_seconds):
    fantasy = draws[batch]
    weights = fantasy["fantasy_weights"]
    start = perf_counter()
    evaluation = evaluate_continuous_sets(
        **state["parameters"], saved=selection, rng=None,
        sigma=state["sigma"], n_paths=EVALUATION_PATHS,
        evaluation_draws=draws[e], fantasy_weights=weights,
        return_path_gains=True, **state["terminal"])
    evaluation_seconds = perf_counter()-start
    scores = evaluation["actions"]
    paths = evaluation.pop("paired_paths_by_action")
    indices = state["parameters"]["action_indices"]
    gains = np.stack([paths[int(index)] for index in indices])
    winner = min(scores, key=lambda row: (-row["paired_gain"], row["action_index"]))
    chosen, acquisition = _choose_scored_action(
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
    cell = f"{s}{batch}{e}"
    summary = {
        "problem": state["problem"], "geometry_seed": GEOMETRY_SEED,
        "allocation": ARM, "call": CALL,
        "response_prefix_calls": CALL-1, "new_physical_calls": 0,
        "cell": cell,
        "role_streams": {role: ROLE_STREAMS[role] for role in (s, batch, e)},
        "numerical_settings": {
            "selection_paths": SELECTION_PATHS,
            "fantasies": len(weights),
            "evaluation_paths": EVALUATION_PATHS,
            "terminal": state["terminal"]},
        "candidate_pool_size": len(state["pool"]),
        "action_indices_in_path_file_order": indices.tolist(),
        "fantasy_weights": weights.tolist(),
        "fantasy_stratum_by_index": fantasy.get(
            "stratum_by_fantasy", fantasy.get("stratum_index_by_fantasy")).tolist(),
        "selection": selection_summary,
        "nonbaseline_by_fantasy": v412._nonbaseline_summary(
            selection, len(weights)),
        "independent_baseline_utility": evaluation["baseline_utility"],
        "independent_baseline_standard_error":
            evaluation["baseline_standard_error"],
        "independent_action_scores": scores,
        "independent_standard_error_scope": evaluation["standard_error_scope"],
        "top_gap_paired_mcse": evaluation["top_gap_paired_mcse"],
        "fixed_first_new_minus_first_repeat": prior._paired_contrast(
            paths, first["new"], first["repeat"]),
        "posthoc_best_new_minus_best_repeat": prior._paired_contrast(
            paths, best["new"]["action_index"], best["repeat"]["action_index"]),
        "all_zero_paired_gain": all(row["paired_gain"] == 0. for row in scores),
        "acquisition": acquisition,
        "selected_pool_index": int(chosen),
        "selected_design": state["pool"][chosen],
        "selected_type": (
            "repeat" if tuple(state["pool"][chosen]) in state["observed_designs"]
            else "new"),
        "seconds": {"selection": selection_seconds,
                    "evaluation": evaluation_seconds},
        "selection_shared_across_e": True,
    }
    return prior._plain(summary), gains


def _check_saved_cell(saved, path, state, s, batch, e, draws):
    cell = f"{s}{batch}{e}"
    indices = state["parameters"]["action_indices"]
    fantasy = draws[batch]
    if (saved["problem"] != state["problem"] or saved["cell"] != cell
            or saved["response_prefix_calls"] != CALL-1
            or saved["new_physical_calls"] != 0
            or saved["role_streams"] != {
                role: ROLE_STREAMS[role] for role in (s, batch, e)}
            or saved["fantasy_weights"] != fantasy["fantasy_weights"].tolist()
            or saved["selection"]["fantasy_weights"] != saved["fantasy_weights"]
            or saved["action_indices_in_path_file_order"] != indices.tolist()
            or saved["paired_paths_file"] != path.name):
        raise ValueError(f"saved numerical cell metadata differs: {cell}")
    with np.load(path, allow_pickle=False) as source:
        path_indices = source["action_indices"]
        gains = source["paired_gains"]
    if (not np.array_equal(path_indices, indices)
            or gains.shape != (16, EVALUATION_PATHS)):
        raise ValueError(f"saved paired paths differ: {cell}")
    scored = {row["action_index"]: row for row in saved["independent_action_scores"]}
    for index, row_paths in zip(indices, gains):
        row = scored[int(index)]
        mean = float(row_paths.mean())
        se = float(np.std(row_paths, ddof=1)/np.sqrt(EVALUATION_PATHS))
        if (not np.isclose(row["paired_gain"], mean, rtol=1e-12, atol=1e-14)
                or not np.isclose(row["paired_gain_standard_error"], se,
                                  rtol=1e-12, atol=1e-14)):
            raise ValueError(f"saved paired path summary differs: {cell}/{index}")


def run_state(problem, source_root=SOURCE_ROOT, output_root=OUTPUT_ROOT):
    state = prepare_state(source_root, problem)
    draws = role_draws(state)
    folder = Path(output_root) / f"{problem}_{GEOMETRY_SEED}_{ARM}"
    folder.mkdir(parents=True, exist_ok=True)
    for role, arrays in draws.items():
        _save_or_match_npz(folder / f"{role}_draws.npz", arrays)
    fixed = {
        "problem": problem, "geometry_seed": GEOMETRY_SEED,
        "allocation": ARM, "call": CALL, "response_prefix_calls": CALL-1,
        "new_physical_calls": 0, "role_streams": ROLE_STREAMS,
        "candidate_pool": state["pool"],
        "actions": state["original"]["actions"],
        "model_diagnostics": state["original"]["model_diagnostics"],
        "model_refit_calls": state["original"]["model_refit_calls"],
        "terminal": state["terminal"],
        "role_draw_files": [f"{role}_draws.npz" for role in ROLE_STREAMS],
        "fit_seconds": state["fit_seconds"],
        "candidate_seconds": state["candidate_seconds"],
    }
    _save_or_match_json(folder / "fixed_state.json", fixed)
    completed = []
    for s in ("S0", "S1"):
        for batch in BATCHES:
            targets = [(e, folder / f"{s}{batch}{e}.json",
                        folder / f"{s}{batch}{e}_paired_paths.npz")
                       for e in ("E0", "E1")]
            missing = []
            for e, summary_path, paths_path in targets:
                if summary_path.exists() and paths_path.exists():
                    _check_saved_cell(
                        _read(summary_path), paths_path, state, s, batch, e, draws)
                    completed.append(f"{s}{batch}{e}")
                elif summary_path.exists() or paths_path.exists():
                    raise RuntimeError(f"incomplete saved numerical cell: {s}{batch}{e}")
                else:
                    missing.append((e, summary_path, paths_path))
            if not missing:
                continue
            selection, selection_seconds = _selection(state, draws[s], draws[batch])
            for e, summary_path, paths_path in missing:
                summary, gains = _evaluate(
                    state, s, batch, e, draws, selection, selection_seconds)
                with paths_path.open("xb") as out:
                    np.savez_compressed(
                        out, action_indices=state["parameters"]["action_indices"],
                        paired_gains=gains)
                summary["paired_paths_file"] = paths_path.name
                with summary_path.open("x", encoding="utf-8") as out:
                    json.dump(summary, out, ensure_ascii=False, indent=2)
                    out.write("\n")
                completed.append(summary["cell"])
                print(json.dumps({
                    "problem": problem, "cell": summary["cell"],
                    "selected_type": summary["selected_type"],
                    "all_zero": summary["all_zero_paired_gain"],
                    "nonbaseline_slots": summary["nonbaseline_by_fantasy"][
                        "nonbaseline_action_fantasy_slots"],
                    "seconds": summary["seconds"], "new_physical_calls": 0,
                }), flush=True)
    return {"problem": problem, "geometry_seed": GEOMETRY_SEED,
            "allocation": ARM, "numerical_cells": len(completed),
            "cells_complete": completed, "new_physical_calls": 0}


def smoke(source_root=SOURCE_ROOT):
    if len(set(ROLE_STREAMS.values())) != len(ROLE_STREAMS):
        raise ValueError("numerical role streams overlap")
    states = {problem: prepare_state(source_root, problem) for problem in PROBLEMS}
    for problem in PROBLEMS:
        for label in ("Y0", "Y1"):
            draw = quadrature_fantasies(problem, label)
            if (len(draw["fantasy_weights"]) != QUADRATURE_FANTASIES
                    or not np.isclose(draw["fantasy_weights"].sum(), 1.)
                    or not np.isclose(draw["fantasy_weights"][
                        draw["stratum_by_fantasy"] == 1].sum(), TAIL_MASS)):
                raise RuntimeError("joint quadrature fantasies differ from fixed rule")
        for label in ("F0", "F1"):
            draw = reference_fantasies(problem, label)
            if not np.array_equal(
                    np.sort(draw["stratum_index_by_fantasy"]),
                    np.arange(REFERENCE_FANTASIES)):
                raise RuntimeError("reference fantasies miss a constraint stratum")
    return {
        "states": {problem: {
            "candidate_pool": len(state["pool"]),
            "actions": len(state["labels"]),
            "response_prefix_calls": CALL-1}
            for problem, state in states.items()},
        "planned_numerical_cells": len(PROBLEMS)*2*len(BATCHES)*2,
        "formal_cells_run": 0, "new_physical_calls": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "smoke", "run"))
    parser.add_argument("--problem", choices=PROBLEMS)
    parser.add_argument("--source-root", type=Path, default=SOURCE_ROOT)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    if args.command == "plan":
        result = {
            "states": [f"{problem}/{GEOMETRY_SEED} B/160" for problem in PROBLEMS],
            "selection_streams": ("S0", "S1"), "batches": BATCHES,
            "evaluation_streams": ("E0", "E1"),
            "selection_paths": SELECTION_PATHS,
            "evaluation_paths": EVALUATION_PATHS,
            "joint_fantasies": QUADRATURE_FANTASIES,
            "reference_fantasies": REFERENCE_FANTASIES,
            "numerical_cells": 48, "new_physical_calls": 0,
        }
    elif args.command == "smoke":
        result = smoke(args.source_root)
    elif args.problem is None:
        result = {problem: run_state(problem, args.source_root, args.output_root)
                  for problem in PROBLEMS}
    else:
        result = run_state(args.problem, args.source_root, args.output_root)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
