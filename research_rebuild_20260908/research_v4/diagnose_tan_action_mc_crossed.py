"""Cross S, F and E integration draws at a saved Tan G0 call-160 state.

Only the call-1..159 response prefix is read. The fitted posterior, candidate
pool, 16 action indices and terminal rule are fixed across all eight cells.
Every numerical random array is drawn before scoring and passed explicitly;
the KG functions receive no RNG from which a conditional branch could draw.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .adaptive_b_g0_step import (
    AdaptiveStepSettings, _StandardizedG0Risk, _history, _prefix_stats,
    action_rngs,
)
from .candidates import propose_candidates
from .conditional_knowledge_gradient import _draw_paths
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import _arrays, _json
from .g0_continuous_kg_pilot import (
    augment_continuous_with_incumbent, continuous_path_kg,
    evaluate_continuous_sets,
)
from .objective_models import fit_objective, update_objective
from .run_tan_initial_allocation import (
    ACTION_STREAM, OUTPUT_ROOT as SOURCE_ROOT, RESPONSE_STREAM,
    _action_seed, _continuation_history, _read,
)
from .run_tan_search import REFERENCES
from .sequential_kg_search import _choose_scored_action
from .tan_stress_benchmarks import TanStressBenchmark


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_action_mc_crossed_20261004"
PROBLEM = "RZDT2"
GEOMETRY_SEED = 2026100413
CALL = 160
ARMS = ("B", "A")
PROBLEM_CODE = 2
ROLE_STREAMS = {
    "S0": 20261013, "S1": 20261014,
    "F0": 20261015, "F1": 20261016,
    "E0": 20261017, "E1": 20261018,
}
N_SELECTION = 512
N_FANTASIES = 16
N_EVALUATION = 8192


def _plain(value):
    return json.loads(json.dumps(value, ensure_ascii=False, default=_json))


def _role_rng(label, arm):
    return np.random.default_rng(np.random.SeedSequence(
        [ROLE_STREAMS[label], PROBLEM_CODE, _action_seed(GEOMETRY_SEED, arm), CALL]))


def _selection_draws(parameters, arm, label, n_paths=N_SELECTION):
    rng = _role_rng(label, arm)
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


def _fantasy_draws(arm, label, n_fantasies=N_FANTASIES):
    rng = _role_rng(label, arm)
    return {"objective_normals": rng.standard_normal((n_fantasies, 2)),
            "risk_normals": rng.standard_normal(n_fantasies)}


def _evaluation_draws(parameters, arm, label, n_paths=N_EVALUATION):
    rng = _role_rng(label, arm)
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
    }


def prepare_state(source_root, arm):
    """Rebuild one call-160 pre-response state without simulator or truth."""
    if arm not in ARMS:
        raise ValueError("the crossed diagnosis is limited to A/160 and B/160")
    source_root = Path(source_root)
    if _read(source_root / "completion.json")["actual_physical_calls"] != 2112:
        raise ValueError("the saved v4.9 physical experiment is incomplete")
    block = source_root / f"{PROBLEM}_{GEOMETRY_SEED}"
    geometry = _read(block / "geometry.json")
    original = _read(block / arm / f"decision_{CALL}.json")
    benchmark = TanStressBenchmark(PROBLEM, "heteroscedastic_gaussian")
    domain = benchmark.domain
    rows = _continuation_history(block, geometry, arm, CALL, domain)
    if (len(rows) != CALL-1 or original["calls_before"] != CALL-1
            or original["allocation"] != arm or original["policy"] != "G0"
            or original["response_stream"] != RESPONSE_STREAM
            or original["action_stream"] != ACTION_STREAM
            or len(original["actions"]) != 16):
        raise ValueError("not the saved 16-action pre-response G0 state")
    started = perf_counter()
    stats, observations = _history(rows, domain)
    designs, x, counts, means, sse, violations = _arrays(stats, domain)
    anchor = _prefix_stats(observations, 128)
    _, anchor_x, anchor_n, anchor_mean, anchor_sse, _ = _arrays(anchor, domain)
    objectives = tuple(update_objective(
        fit_objective(anchor_x, anchor_n, anchor_mean[:, j], anchor_sse[:, j],
                      residual=True, ard=False),
        x, counts, means[:, j], sse[:, j], refit=False) for j in range(2))
    response_designs = [observation.design for observation in observations]
    response_x = np.asarray([domain.normalize(point) for point in response_designs])
    g_values = np.asarray([observation.constraint for observation in observations])
    g0 = fit_constraint_risk(
        response_x, response_designs, g_values,
        residual=False, heteroscedastic=False)
    risk = _StandardizedG0Risk(g0)
    if not all(model.diagnostics["converged"] for model in objectives) or not g0.diagnostics["converged"]:
        raise RuntimeError("fixed-state model fit did not converge")
    diagnostics = _plain({
        "objectives": [model.diagnostics for model in objectives],
        "risk": g0.diagnostics,
    })
    if (diagnostics != original["model_diagnostics"]
            or original["model_refit_calls"] != {
                "objectives": 128, "risk_amplitude": None}):
        raise ValueError("fixed posterior differs from the saved decision")
    fit_seconds = perf_counter() - started

    old_settings = AdaptiveStepSettings(**original["settings"])
    candidate_rng = action_rngs(
        ACTION_STREAM, PROBLEM_CODE, _action_seed(GEOMETRY_SEED, arm),
        "G0", CALL-128)["candidate"]
    proposal = propose_candidates(
        domain, designs, means, violations/counts, objectives, risk, candidate_rng,
        alpha=.05, n_global=old_settings.global_proposals,
        n_guided=old_settings.guided_proposals,
        archive_cap=old_settings.archive_cap,
        n_paths=old_settings.search_paths, origin_rule="sample_min",
        weight_rule="standard", candidate_rule="coordinate",
        reference=REFERENCES[PROBLEM],
        max_selected=old_settings.max_selected,
        validation_replications=old_settings.validation_replications,
        delta=old_settings.delta)
    pool = [list(point) for point in proposal.pool_designs]
    if pool != original["candidate_pool"]:
        first = next((i for i, (a, b) in enumerate(
            zip(pool, original["candidate_pool"])) if a != b), None)
        raise ValueError(f"fixed candidate pool differs from the saved decision: "
                         f"sizes {len(pool)}/{len(original['candidate_pool'])}, "
                         f"first mismatch {first}")
    indices = np.asarray([row["action_index"] for row in original["actions"]], dtype=int)
    if (len(np.unique(indices)) != 16 or np.any(indices < 0)
            or np.any(indices >= len(pool))):
        raise ValueError("saved 16 actions are not distinct candidate indices")
    labels = {row["action_index"]: row["type"] for row in original["actions"]}
    if set(labels.values()) != {"new", "repeat"}:
        raise ValueError("both new and repeat actions are required")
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
        "reference": REFERENCES[PROBLEM],
    }
    terminal = {
        "max_selected": old_settings.max_selected,
        "n_validation": old_settings.validation_replications,
        "alpha": .05, "delta": old_settings.delta,
    }
    return {
        "parameters": parameters, "terminal": terminal, "labels": labels,
        "proposal": proposal, "pool": pool,
        "observed_designs": {tuple(point) for point in designs},
        "sigma": risk_prediction["noise_sd"],
        "original": original,
        "fit_seconds": fit_seconds,
        "candidate_seconds": perf_counter()-started-fit_seconds,
    }


def _summarize_selection(selection):
    return {
        "baseline_indices": selection["baseline_indices"],
        "baseline_utility": selection["baseline_utility"],
        "validation_cutoff": selection["validation_cutoff"],
        "incumbent_replacements": selection["incumbent_replacements"],
        "actions": [{
            key: row[key] for key in (
                "action_index", "type", "fantasy_objective_observations",
                "fantasy_g_observations", "greedy_indices", "selected_indices",
                "used_incumbent", "greedy_utilities", "posterior_utilities",
                "incumbent_posterior_utilities", "paired_gain", "kg",
            )} for row in selection["actions"]],
    }


def _paired_contrast(paths, first, second):
    difference = paths[first] - paths[second]
    return {
        "first_action": int(first), "second_action": int(second),
        "difference": float(difference.mean()),
        "paired_mcse": float(np.std(difference, ddof=1)/np.sqrt(len(difference))),
    }


def score_cell(state, arm, s, f, e, draws):
    """Score one explicit-path cell; no RNG object enters either KG calculation."""
    parameters, terminal = state["parameters"], state["terminal"]
    start = perf_counter()
    selection = continuous_path_kg(
        **parameters, selection_rng=None, fantasy_rng=None,
        sigma=state["sigma"], n_paths=N_SELECTION,
        n_fantasies=N_FANTASIES, selection_draws=draws[s],
        fantasy_draws=draws[f], **terminal)
    for row in selection["actions"]:
        row["type"] = state["labels"][row["action_index"]]
    selection = augment_continuous_with_incumbent(selection)
    selection_seconds = perf_counter()-start
    evaluation = evaluate_continuous_sets(
        **parameters, saved=selection, rng=None, sigma=state["sigma"],
        n_paths=N_EVALUATION, evaluation_draws=draws[e],
        return_path_gains=True, **terminal)
    evaluation_seconds = perf_counter()-start-selection_seconds
    scores = evaluation["actions"]
    paths = evaluation.pop("paired_paths_by_action")
    indices = parameters["action_indices"]
    gains = np.stack([paths[int(index)] for index in indices])
    winner = min(scores, key=lambda row: (-row["paired_gain"], row["action_index"]))
    selected, acquisition = _choose_scored_action(
        state["proposal"], selection, int(winner["action_index"]), False,
        evaluated_actions=scores, all_zero_paired_fallback=True)
    by_type = {
        kind: max((row for row in scores if row["type"] == kind),
                  key=lambda row: (row["paired_gain"], -row["action_index"]))
        for kind in ("new", "repeat")
    }
    first_by_type = {
        kind: next(int(i) for i in indices if state["labels"][int(i)] == kind)
        for kind in ("new", "repeat")
    }
    summary = {
        "problem": PROBLEM, "geometry_seed": GEOMETRY_SEED,
        "allocation": arm, "call": CALL, "response_prefix_calls": CALL-1,
        "new_physical_calls": 0,
        "cell": f"{s}{f}{e}", "role_streams": {
            s: ROLE_STREAMS[s], f: ROLE_STREAMS[f], e: ROLE_STREAMS[e]},
        "numerical_settings": {
            "selection_paths": N_SELECTION, "fantasies": N_FANTASIES,
            "evaluation_paths": N_EVALUATION, "terminal": terminal},
        "action_indices_in_path_file_order": indices.tolist(),
        "candidate_pool_size": len(state["pool"]),
        "selection": _summarize_selection(selection),
        "independent_baseline_utility": evaluation["baseline_utility"],
        "independent_baseline_standard_error": evaluation["baseline_standard_error"],
        "independent_action_scores": scores,
        "top_gap_paired_mcse": evaluation["top_gap_paired_mcse"],
        "fixed_first_new_minus_first_repeat": _paired_contrast(
            paths, first_by_type["new"], first_by_type["repeat"]),
        "posthoc_best_new_minus_best_repeat": _paired_contrast(
            paths, by_type["new"]["action_index"], by_type["repeat"]["action_index"]),
        "posthoc_contrast_interpretation": (
            "The best-new and best-repeat indices are selected using this cell's "
            "evaluated scores; their paired MCSE is conditional descriptive, "
            "not a selection-adjusted significance test."),
        "all_zero_paired_gain": all(row["paired_gain"] == 0. for row in scores),
        "acquisition": acquisition,
        "selected_pool_index": int(selected),
        "selected_design": state["pool"][selected],
        "selected_type": (
            "repeat" if tuple(state["pool"][selected]) in state["observed_designs"]
            else "new"),
        "seconds": {"selection": selection_seconds,
                    "evaluation": evaluation_seconds},
    }
    return _plain(summary), gains


def _check_saved_cell(saved, paths_path, cell, arm, indices, settings):
    """Check the stored path array is the one summarized for these 16 actions."""
    labels = {part: ROLE_STREAMS[part] for part in (cell[:2], cell[2:4], cell[4:])}
    if (saved["cell"] != cell or saved["allocation"] != arm
            or saved["action_indices_in_path_file_order"] != indices.tolist()
            or saved["numerical_settings"] != settings
            or saved["paired_paths_file"] != paths_path.name
            or saved["role_streams"] != labels):
        raise ValueError(f"saved cell differs: {cell}")
    with np.load(paths_path, allow_pickle=False) as paths:
        path_indices = paths["action_indices"]
        gains = paths["paired_gains"]
    if (not np.array_equal(path_indices, indices)
            or gains.shape != (16, N_EVALUATION)):
        raise ValueError(f"saved paired paths differ: {cell}")
    scores = {row["action_index"]: row for row in saved["independent_action_scores"]}
    if set(scores) != set(map(int, indices)):
        raise ValueError(f"saved action scores differ: {cell}")
    for index, row_paths in zip(indices, gains):
        score = scores[int(index)]
        mean = float(row_paths.mean())
        standard_error = float(np.std(row_paths, ddof=1)/np.sqrt(N_EVALUATION))
        if (not np.isclose(score["paired_gain"], mean, rtol=1e-12, atol=1e-14)
                or not np.isclose(score["paired_gain_standard_error"],
                                  standard_error, rtol=1e-12, atol=1e-14)):
            raise ValueError(f"saved path summary differs: {cell}, action {index}")


def run_state(source_root=SOURCE_ROOT, output_root=OUTPUT_ROOT, arm="B"):
    """Save each complete cell; existing cells are never overwritten."""
    if arm not in ARMS:
        raise ValueError("arm must be B or A")
    destination = Path(output_root) / arm
    destination.mkdir(parents=True, exist_ok=True)
    state = prepare_state(source_root, arm)
    parameters = state["parameters"]
    draws = {
        **{s: _selection_draws(parameters, arm, s) for s in ("S0", "S1")},
        **{f: _fantasy_draws(arm, f) for f in ("F0", "F1")},
        **{e: _evaluation_draws(parameters, arm, e) for e in ("E0", "E1")},
    }
    metadata = {
        "problem": PROBLEM, "geometry_seed": GEOMETRY_SEED, "allocation": arm,
        "call": CALL, "response_prefix_calls": CALL-1,
        "new_physical_calls": 0,
        "role_streams": ROLE_STREAMS,
        "candidate_pool": state["pool"],
        "actions": state["original"]["actions"],
        "model_diagnostics": state["original"]["model_diagnostics"],
        "model_refit_calls": state["original"]["model_refit_calls"],
        "fit_seconds": state["fit_seconds"],
        "candidate_seconds": state["candidate_seconds"],
        "numerical_settings": {
            "selection_paths": N_SELECTION, "fantasies": N_FANTASIES,
            "evaluation_paths": N_EVALUATION, "terminal": state["terminal"]},
    }
    metadata_path = destination / "fixed_state.json"
    if metadata_path.exists():
        old = _read(metadata_path)
        for key in ("problem", "geometry_seed", "allocation", "call",
                    "response_prefix_calls", "new_physical_calls",
                    "role_streams", "candidate_pool", "actions",
                    "model_diagnostics", "model_refit_calls",
                    "numerical_settings"):
            if old[key] != _plain(metadata)[key]:
                raise ValueError("saved fixed-state metadata differs")
    else:
        with metadata_path.open("x", encoding="utf-8") as out:
            json.dump(_plain(metadata), out, ensure_ascii=False, indent=2)
            out.write("\n")
    completed = []
    for s in ("S0", "S1"):
        for f in ("F0", "F1"):
            for e in ("E0", "E1"):
                cell = f"{s}{f}{e}"
                summary_path = destination / f"{cell}.json"
                paths_path = destination / f"{cell}_paired_paths.npz"
                if summary_path.exists() and paths_path.exists():
                    saved = _read(summary_path)
                    _check_saved_cell(
                        saved, paths_path, cell, arm,
                        state["parameters"]["action_indices"],
                        _plain(metadata)["numerical_settings"])
                    completed.append(cell)
                    continue
                if summary_path.exists() or paths_path.exists():
                    raise RuntimeError(f"incomplete saved cell: {cell}")
                summary, gains = score_cell(state, arm, s, f, e, draws)
                with paths_path.open("xb") as out:
                    np.savez_compressed(
                        out,
                        action_indices=state["parameters"]["action_indices"],
                        paired_gains=gains)
                summary["paired_paths_file"] = paths_path.name
                with summary_path.open("x", encoding="utf-8") as out:
                    json.dump(summary, out, ensure_ascii=False, indent=2)
                    out.write("\n")
                completed.append(cell)
                print(json.dumps({
                    "cell": cell, "selected_type": summary["selected_type"],
                    "all_zero": summary["all_zero_paired_gain"],
                    "seconds": summary["seconds"], "new_physical_calls": 0,
                }), flush=True)
    return {
        "allocation": arm, "cells_complete": completed,
        "numerical_cells": len(completed), "new_physical_calls": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "run-state"))
    parser.add_argument("--arm", choices=ARMS, default="B")
    parser.add_argument("--source-root", type=Path, default=SOURCE_ROOT)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    if args.command == "plan":
        result = {
            "first_state": "RZDT2/2026100413 B/160",
            "conditional_second_state": "RZDT2/2026100413 A/160",
            "cells_per_state": 8, "maximum_numerical_cells": 16,
            "selection_paths": N_SELECTION, "fantasies": N_FANTASIES,
            "evaluation_paths": N_EVALUATION,
            "role_streams": ROLE_STREAMS, "new_physical_calls": 0,
        }
    else:
        result = run_state(args.source_root, args.output_root, args.arm)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
