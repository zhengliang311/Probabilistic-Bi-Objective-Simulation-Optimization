"""Cross two selection streams with two fantasy streams on one saved G0 state.

The fixed candidate pool and learning responses precede this diagnostic. Four
cells share one independent evaluation stream; no simulator or truth is read.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .continuous_constraint_risk import fit_constraint_risk
from .diagnose_conditional_kg import PRIOR_DIAGNOSTIC, prepare
from .diagnose_knowledge_gradient import TERMINAL_SETTINGS
from .fixed_search import write_json
from .g0_continuous_kg_pilot import (
    continuous_path_kg, evaluate_continuous_sets, learning_g,
    standardized_g0_moments, summarize_evaluation)


SELECTION_SEEDS = (2026092812, 2026092813)
FANTASY_SEEDS = (2026092823, 2026092824)
EVALUATION_SEED = 2026092835
FIXED_CONTRAST = (314, 276)
STANDARD_PATHS = 128
STANDARD_FANTASIES = 8
STANDARD_EVALUATION_PATHS = 2048
def _best_by_type(rows, kind):
    return max((r for r in rows if r["type"] == kind),
               key=lambda r: (r["paired_gain"], -r["action_index"]))


def selection_summary(selection):
    rows = selection["actions"]
    ranked = sorted(rows, key=lambda row: (-row["paired_gain"], row["action_index"]))
    new, repeat = (_best_by_type(rows, kind) for kind in ("new", "repeat"))
    return dict(baseline_indices=selection["baseline_indices"],
                leader=ranked[0]["action_index"],
                runner_up=ranked[1]["action_index"],
                top_gap=ranked[0]["paired_gain"]-ranked[1]["paired_gain"],
                best_new=new["action_index"], best_new_gain=new["paired_gain"],
                best_repeat=repeat["action_index"],
                best_repeat_gain=repeat["paired_gain"],
                action_paired_gains={str(row["action_index"]): row["paired_gain"]
                                     for row in rows})


def evaluation_summary(evaluation, pool):
    rows = evaluation["actions"]
    leader = summarize_evaluation(evaluation, pool)
    new, repeat = (_best_by_type(rows, kind) for kind in ("new", "repeat"))
    return dict(leader=leader, fixed_314_minus_276=evaluation["fixed_contrast"],
                preselected_new_vs_repeat=evaluation["preselected_new_vs_repeat"],
                best_new_gain=new["paired_gain"],
                best_repeat_gain=repeat["paired_gain"],
                actions=[dict(action_index=row["action_index"], type=row["type"],
                              paired_gain=row["paired_gain"],
                              paired_gain_standard_error=row["paired_gain_standard_error"])
                         for row in rows])


def crossed_differences(cells):
    """Descriptive changes in the fixed 314 minus 276 contrast, not ANOVA."""
    def value(selection_seed, fantasy_seed):
        return cells[f"{selection_seed}_{fantasy_seed}"]["evaluation"][
            "fixed_314_minus_276"]["difference"]
    return dict(
        fantasy_change_at_selection_2026092812=
            value(SELECTION_SEEDS[0], FANTASY_SEEDS[1])
            - value(SELECTION_SEEDS[0], FANTASY_SEEDS[0]),
        fantasy_change_at_selection_2026092813=
            value(SELECTION_SEEDS[1], FANTASY_SEEDS[1])
            - value(SELECTION_SEEDS[1], FANTASY_SEEDS[0]),
        selection_change_at_fantasy_2026092823=
            value(SELECTION_SEEDS[1], FANTASY_SEEDS[0])
            - value(SELECTION_SEEDS[0], FANTASY_SEEDS[0]),
        selection_change_at_fantasy_2026092824=
            value(SELECTION_SEEDS[1], FANTASY_SEEDS[1])
            - value(SELECTION_SEEDS[0], FANTASY_SEEDS[1]),
    )


def assert_crossed_controls(selection, selection_seed, fantasy_seed,
                            baseline_by_seed, fantasies_by_seed):
    """Require exact row baselines and column fantasy observations."""
    baseline = (selection["baseline_indices"], selection["baseline_utility"])
    if selection_seed in baseline_by_seed:
        if baseline != baseline_by_seed[selection_seed]:
            raise RuntimeError("selection paths changed while holding their seed fixed")
    else:
        baseline_by_seed[selection_seed] = baseline
    fantasies = {
        row["action_index"]: (row["fantasy_objective_observations"],
                              row["fantasy_g_observations"])
        for row in selection["actions"]}
    if fantasy_seed in fantasies_by_seed:
        if fantasies != fantasies_by_seed[fantasy_seed]:
            raise RuntimeError("fantasies changed while holding their seed fixed")
    else:
        fantasies_by_seed[fantasy_seed] = fantasies


def run(output, *, prior_folder=PRIOR_DIAGNOSTIC):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    if len(set((*SELECTION_SEEDS, *FANTASY_SEEDS, EVALUATION_SEED))) != 5:
        raise ValueError("selection, fantasy and evaluation streams must be distinct")
    state, actions, objective_parameters, prior_file = prepare(
        "RZDT5_isotropic", prior_folder)
    source = Path(state["source"])
    x, designs, g = learning_g(source, state["learning_calls"])
    g0 = fit_constraint_risk(x, designs, g, residual=False, heteroscedastic=False)
    if not g0.diagnostics["converged"] or g0.diagnostics["training_replicates"] != len(g):
        raise RuntimeError("G0 fit did not converge on the complete learning prefix")
    h_mean, h_covariance, sigma = standardized_g0_moments(
        g0.predict(state["normalized"]))
    parameters = {**objective_parameters, "risk_mean": h_mean,
                  "risk_covariance": h_covariance}
    labels = {row["action_index"]: row["type"] for row in actions}
    result = dict(state="RZDT5_isotropic", source=str(source),
                  prior_result_file=str(prior_file), learning_calls=len(g),
                  pool_size=len(state["pool"]), n_actions=len(actions),
                  selection_seeds=SELECTION_SEEDS, fantasy_seeds=FANTASY_SEEDS,
                  evaluation_seed=EVALUATION_SEED,
                  selection_paths=STANDARD_PATHS, fantasies=STANDARD_FANTASIES,
                  independent_evaluation_paths=STANDARD_EVALUATION_PATHS,
                  terminal=TERMINAL_SETTINGS, g0_noise_sd=sigma,
                  fixed_contrast=dict(first_action=FIXED_CONTRAST[0],
                                      second_action=FIXED_CONTRAST[1]),
                  new_physical_calls=0, cells={})
    baseline_by_seed, fantasies_by_seed = {}, {}
    for selection_seed in SELECTION_SEEDS:
        for fantasy_seed in FANTASY_SEEDS:
            selection = continuous_path_kg(
                **parameters,
                selection_rng=np.random.default_rng(selection_seed),
                fantasy_rng=np.random.default_rng(fantasy_seed),
                sigma=sigma, n_paths=STANDARD_PATHS,
                n_fantasies=STANDARD_FANTASIES, **TERMINAL_SETTINGS)
            for row in selection["actions"]:
                row["type"] = labels[row["action_index"]]
            assert_crossed_controls(selection, selection_seed, fantasy_seed,
                                    baseline_by_seed, fantasies_by_seed)
            selected_new = _best_by_type(selection["actions"], "new")["action_index"]
            selected_repeat = _best_by_type(selection["actions"], "repeat")["action_index"]
            evaluation = evaluate_continuous_sets(
                **parameters, saved=selection,
                rng=np.random.default_rng(EVALUATION_SEED), sigma=sigma,
                n_paths=STANDARD_EVALUATION_PATHS,
                fixed_contrast=FIXED_CONTRAST,
                preselected_type_pair=(selected_new, selected_repeat),
                **TERMINAL_SETTINGS)
            key = f"{selection_seed}_{fantasy_seed}"
            result["cells"][key] = dict(
                selection_seed=selection_seed, fantasy_seed=fantasy_seed,
                selection_and_fantasy_recomputed_on_one_fitted_state=True,
                selection=selection_summary(selection),
                evaluation=evaluation_summary(evaluation, state["pool"]))
            write_json(output, result)
            print(json.dumps({"cell": key,
                              "leader": result["cells"][key]["evaluation"]["leader"],
                              "fixed_contrast": result["cells"][key]["evaluation"][
                                  "fixed_314_minus_276"],
                              "new_physical_calls": 0}), flush=True)
    result["crossed_differences"] = crossed_differences(result["cells"])
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.output)


if __name__ == "__main__":
    main()
