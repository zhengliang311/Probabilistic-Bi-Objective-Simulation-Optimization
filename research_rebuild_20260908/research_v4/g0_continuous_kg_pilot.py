"""One saved-state comparison of binary and continuous constraint-response KG.

The complete learning responses and candidate pool were saved before this
diagnostic. No simulator, benchmark truth, or validation response is opened.
"""

import argparse
from copy import deepcopy
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr
from scipy.stats import binom

from .conditional_knowledge_gradient import (
    _draw_paths, _outer_standard_error, conditional_path_kg, explicit_set_utility)
from .conditional_paths import gaussian_condition_paths
from .continuous_constraint_risk import fit_constraint_risk
from .diagnose_conditional_kg import PRIOR_DIAGNOSTIC, prepare
from .diagnose_knowledge_gradient import TERMINAL_SETTINGS
from .discrete import DiscreteDomain
from .fixed_search import write_json
from .independent_conditional_utility import evaluate_saved_sets
from .terminal import greedy_terminal_selection_active, retained_hypervolume_paths


def learning_g(source, expected_calls):
    """Read only full learning vectors preceding terminal candidate construction."""
    source = Path(source)
    protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    designs, g_values = [], []
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["event"] == "terminal_candidates":
                break
            if row["event"] != "responses" or row["phase"] not in ("initialization", "learning"):
                continue
            design = domain.validate_design(row["design"])
            for y1, y2, g in row["values"]:
                designs.append(design)
                g_values.append(float(g))
    if len(g_values) != expected_calls:
        raise ValueError("raw G prefix differs from saved learning-call count")
    x = np.asarray([domain.normalize(design) for design in designs])
    return x, designs, np.asarray(g_values)


def standardized_g0_moments(prediction):
    """Return h_i=M_i/sigma_i under the fitted single-response noise field.

    The fitted scales are held fixed in a fantasy update. A continuous G
    observation at design a becomes z=G_a/sigma_a with unit observation noise;
    the update learns the conditional mean, not the noise-field parameters.
    Constant noise retains the scalar G0 representation and arithmetic.
    """
    noise = np.asarray(prediction["noise_variance"], dtype=float)
    if not np.isfinite(noise).all() or np.any(noise <= 0):
        raise ValueError("continuous-G KG requires positive fitted noise variances")
    if np.all(noise == noise[0]):
        sigma = float(np.sqrt(noise[0]))
        return (np.asarray(prediction["mean"]) / sigma,
                np.asarray(prediction["covariance"]) / sigma**2, sigma)
    sigma = np.sqrt(noise)
    return (np.asarray(prediction["mean"]) / sigma,
            np.asarray(prediction["covariance"]) / np.outer(sigma, sigma), sigma)


def _checked_fantasy_weights(values, n_fantasies):
    if values is None:
        return None
    weights = np.asarray(values, dtype=float)
    if (weights.shape != (n_fantasies,) or not np.isfinite(weights).all()
            or np.any(weights <= 0.)
            or not np.isclose(weights.sum(), 1., rtol=0., atol=1e-12)):
        raise ValueError("fantasy weights must be positive and sum to one")
    return weights


def continuous_path_kg(objective_means, objective_covariances, noise_variances,
                       risk_mean, risk_covariance, action_indices, reference,
                       selection_rng, fantasy_rng, *, sigma, n_paths, n_fantasies,
                       max_selected=8, n_validation=512, alpha=.05, delta=.05,
                       selection_draws=None, fantasy_draws=None,
                       fantasy_weights=None):
    """Optimize a terminal set after each complete (Y1,Y2,G) fantasy.

    ``sigma`` is either the constant G0 scale or the fitted design-dependent
    scale vector. The scale field stays fixed across conditional fantasies.
    """
    means, covariances, noise = map(np.asarray,
                                    (objective_means, objective_covariances, noise_variances))
    mean_h, covariance_h = map(np.asarray, (risk_mean, risk_covariance))
    sigmas = np.broadcast_to(np.asarray(sigma, dtype=float), (len(means),))
    weights = _checked_fantasy_weights(fantasy_weights, n_fantasies)
    if selection_draws is None:
        base_y = np.stack([_draw_paths(means[:, j], covariances[j], selection_rng, n_paths)
                           for j in range(2)], axis=2)
        base_h = _draw_paths(mean_h, covariance_h, selection_rng, n_paths)
        inner_y_noise = selection_rng.standard_normal((n_paths, 2))
        inner_g_noise = selection_rng.standard_normal(n_paths)
    else:
        base_y = np.asarray(selection_draws["base_objectives"])
        base_h = np.asarray(selection_draws["base_risk"])
        inner_y_noise = np.asarray(selection_draws["objective_auxiliary"])
        inner_g_noise = np.asarray(selection_draws["risk_auxiliary"])
        if (base_y.shape != (n_paths, len(means), 2)
                or base_h.shape != (n_paths, len(means))
                or inner_y_noise.shape != (n_paths, 2)
                or inner_g_noise.shape != (n_paths,)):
            raise ValueError("saved continuous selection draws must match pool and path count")
    if fantasy_draws is None:
        outer_y_noise = fantasy_rng.standard_normal((n_fantasies, 2))
        outer_g_noise = fantasy_rng.standard_normal(n_fantasies)
    else:
        outer_y_noise = np.asarray(fantasy_draws["objective_normals"])
        outer_g_noise = np.asarray(fantasy_draws["risk_normals"])
        if (outer_y_noise.shape != (n_fantasies, 2)
                or outer_g_noise.shape != (n_fantasies,)):
            raise ValueError("saved continuous fantasy draws must match fantasy count")
    settings = dict(max_selected=max_selected, n_validation=n_validation, alpha=alpha, delta=delta)
    baseline_p = ndtr(base_h)
    baseline = greedy_terminal_selection_active(base_y, baseline_p, reference, **settings)
    baseline_indices = np.sort(baseline.indices)
    baseline_utility = explicit_set_utility(base_y, baseline_p, baseline_indices,
                                            reference, baseline.cutoff, n_validation, alpha)
    rows = []
    for action in action_indices:
        action = int(action)
        y_scale = np.sqrt(covariances[:, action, action] + noise[action])
        y_fantasies = means[action] + outer_y_noise * y_scale
        g_fantasies_h = mean_h[action] + outer_g_noise * np.sqrt(covariance_h[action, action] + 1.)
        posterior, incumbent, selections = [], [], []
        for y, g_h in zip(y_fantasies, g_fantasies_h):
            conditional_y = np.stack([
                gaussian_condition_paths(base_y[:, :, j], covariances[j], action, y[j],
                                         noise[action, j], selection_rng,
                                         standard_normals=inner_y_noise[:, j])
                for j in range(2)], axis=2)
            conditional_h = gaussian_condition_paths(
                base_h, covariance_h, action, g_h, 1., selection_rng,
                standard_normals=inner_g_noise)
            probabilities = ndtr(conditional_h)
            chosen = greedy_terminal_selection_active(
                conditional_y, probabilities, reference, **settings)
            selections.append(chosen.indices.tolist())
            incumbent.append(explicit_set_utility(
                conditional_y, probabilities, baseline_indices, reference,
                baseline.cutoff, n_validation, alpha))
            posterior.append(explicit_set_utility(
                conditional_y, probabilities, chosen.indices, reference,
                baseline.cutoff, n_validation, alpha))
        gains = np.asarray(posterior) - incumbent
        if weights is None:
            kg = float(np.mean(posterior) - baseline_utility)
            paired_gain = float(gains.mean())
            kg_se = _outer_standard_error(posterior)
            paired_se = _outer_standard_error(gains)
        else:
            kg = float(np.dot(weights, posterior) - baseline_utility)
            paired_gain = float(np.dot(weights, gains))
            kg_se = paired_se = None
        rows.append(dict(action_index=action,
                         fantasy_objective_observations=y_fantasies.tolist(),
                         fantasy_g_observations=(sigmas[action] * g_fantasies_h).tolist(),
                         selected_indices=selections, posterior_utilities=posterior,
                         incumbent_posterior_utilities=incumbent,
                         kg=kg, paired_gain=paired_gain,
                         kg_standard_error=kg_se,
                         paired_gain_standard_error=paired_se))
    answer = dict(baseline_indices=baseline_indices.tolist(), baseline_utility=baseline_utility,
                  validation_cutoff=int(baseline.cutoff), actions=rows,
                  n_paths=n_paths, n_fantasies=n_fantasies,
                  posterior_terminal_solves=len(rows)*n_fantasies,
                  new_physical_calls=0)
    if weights is not None:
        answer["fantasy_weights"] = weights.tolist()
        answer["fantasy_outer_standard_error"] = None
    return answer


def augment_continuous_with_incumbent(selection):
    """Compare each saved continuous-G fantasy set with its fixed incumbent."""
    result = deepcopy(selection)
    weights = (None if result.get("fantasy_weights") is None else
               _checked_fantasy_weights(
                   result["fantasy_weights"],
                   len(result["actions"][0]["posterior_utilities"])))
    baseline = result["baseline_indices"]
    baseline_set = set(baseline)
    total = 0
    for row in result["actions"]:
        row["greedy_indices"] = deepcopy(row["selected_indices"])
        row["greedy_utilities"] = row["posterior_utilities"].copy()
        flags = []
        for j, (indices, greedy, incumbent) in enumerate(zip(
                row["selected_indices"], row["posterior_utilities"],
                row["incumbent_posterior_utilities"])):
            use_incumbent = set(indices) != baseline_set and incumbent > greedy
            flags.append(use_incumbent)
            if use_incumbent:
                row["selected_indices"][j] = baseline.copy()
                row["posterior_utilities"][j] = incumbent
                total += 1
        gains = np.asarray(row["posterior_utilities"]) - row["incumbent_posterior_utilities"]
        if weights is None:
            paired_gain = float(gains.mean())
            paired_se = _outer_standard_error(gains)
            kg = float(np.mean(row["posterior_utilities"]) - result["baseline_utility"])
            kg_se = _outer_standard_error(row["posterior_utilities"])
        else:
            paired_gain = float(np.dot(weights, gains))
            paired_se = None
            kg = float(np.dot(weights, row["posterior_utilities"])
                       - result["baseline_utility"])
            kg_se = None
        row.update(used_incumbent=flags, incumbent_replacements=sum(flags),
                   paired_gain=paired_gain, paired_gain_standard_error=paired_se,
                   kg=kg, kg_standard_error=kg_se)
    result["incumbent_replacements"] = total
    return result


def evaluate_continuous_sets(objective_means, objective_covariances, noise_variances,
                             risk_mean, risk_covariance, action_indices, reference,
                             saved, rng, *, sigma, n_paths, max_selected=8,
                             n_validation=512, alpha=.05, delta=.05,
                             fixed_contrast=None, preselected_type_pair=None,
                             evaluation_draws=None, return_path_gains=False,
                             fantasy_weights=None):
    """Fresh paths evaluate saved sets with the same fitted scale field.

    Each saved raw G fantasy at action a is divided by sigma_a to update joint
    h with unit observation noise. No noise parameters are refitted here.
    """
    means, covariances, noise = map(np.asarray,
                                    (objective_means, objective_covariances, noise_variances))
    mean_h, covariance_h = map(np.asarray, (risk_mean, risk_covariance))
    sigmas = np.broadcast_to(np.asarray(sigma, dtype=float), (len(means),))
    if evaluation_draws is None:
        base_y = np.stack([_draw_paths(means[:, j], covariances[j], rng, n_paths)
                           for j in range(2)], axis=2)
        base_h = _draw_paths(mean_h, covariance_h, rng, n_paths)
        inner_y_noise = rng.standard_normal((n_paths, 2))
        inner_g_noise = rng.standard_normal(n_paths)
    else:
        base_y = np.asarray(evaluation_draws["base_objectives"])
        base_h = np.asarray(evaluation_draws["base_risk"])
        inner_y_noise = np.asarray(evaluation_draws["objective_auxiliary"])
        inner_g_noise = np.asarray(evaluation_draws["risk_auxiliary"])
        if (base_y.shape != (n_paths, len(means), 2)
                or base_h.shape != (n_paths, len(means))
                or inner_y_noise.shape != (n_paths, 2)
                or inner_g_noise.shape != (n_paths,)):
            raise ValueError("saved continuous evaluation draws must match pool and path count")
    cutoff = saved["validation_cutoff"]
    baseline_indices = np.asarray(saved["baseline_indices"], dtype=int)
    records = {row["action_index"]: row for row in saved["actions"]}
    if set(records) != set(map(int, action_indices)):
        raise ValueError("independent evaluation requires all saved actions")
    saved_weights = saved.get("fantasy_weights")
    if fantasy_weights is not None and saved_weights is not None and not np.array_equal(
            np.asarray(fantasy_weights), np.asarray(saved_weights)):
        raise ValueError("evaluation fantasy weights differ from saved selection")
    weighted = fantasy_weights if fantasy_weights is not None else saved_weights
    weights = (None if weighted is None else _checked_fantasy_weights(
        weighted, len(next(iter(records.values()))["fantasy_g_observations"])))

    def utility_paths(y, h, indices):
        indices = np.asarray(indices, dtype=int)
        p = ndtr(h[:, indices])
        retention = (p <= alpha) * binom.cdf(cutoff, n_validation, p)
        return retained_hypervolume_paths(y[:, indices], retention, reference)

    baseline_paths = utility_paths(base_y, base_h, baseline_indices)
    results, paired_paths = [], {}
    for action in action_indices:
        action = int(action)
        row = records[action]
        ys = np.asarray(row["fantasy_objective_observations"])
        gs = np.asarray(row["fantasy_g_observations"]) / sigmas[action]
        if ys.shape != (len(gs), 2) or len(gs) != len(row["selected_indices"]):
            raise ValueError("saved continuous fantasies and decisions differ")
        posterior, incumbent = np.zeros(n_paths), np.zeros(n_paths)
        for fantasy_index, (y, g_h, indices) in enumerate(
                zip(ys, gs, row["selected_indices"])):
            indices = np.asarray(indices, dtype=int)
            needed = np.union1d(baseline_indices, indices)
            baseline_local = np.searchsorted(needed, baseline_indices)
            selected_local = np.searchsorted(needed, indices)
            conditional_y = np.stack([
                base_y[:, needed, j]
                + (y[j] - base_y[:, action, j]
                   - np.sqrt(noise[action, j])*inner_y_noise[:, j])[:, None]
                * (covariances[j, needed, action]
                   / (covariances[j, action, action]+noise[action, j]))[None, :]
                for j in range(2)], axis=2)
            conditional_h = (
                base_h[:, needed]
                + (g_h - base_h[:, action]
                   - np.sqrt(1.)*inner_g_noise)[:, None]
                * (covariance_h[needed, action]
                   / (covariance_h[action, action]+1.))[None, :])
            incumbent_path = utility_paths(conditional_y, conditional_h, baseline_local)
            selected_path = utility_paths(conditional_y, conditional_h, selected_local)
            if weights is None:
                posterior += selected_path
                incumbent += incumbent_path
            else:
                posterior += weights[fantasy_index]*selected_path
                incumbent += weights[fantasy_index]*incumbent_path
        if weights is None:
            posterior /= len(gs)
            incumbent /= len(gs)
        raw, paired = posterior - baseline_paths, posterior - incumbent
        paired_paths[action] = paired
        mcse = lambda v: float(np.std(v, ddof=1) / np.sqrt(n_paths))
        results.append(dict(action_index=action, type=row["type"],
                            kg=float(raw.mean()), kg_standard_error=mcse(raw),
                            paired_gain=float(paired.mean()),
                            paired_gain_standard_error=mcse(paired),
                            n_saved_fantasies=len(gs)))
    ranked = sorted(results, key=lambda row: (-row["paired_gain"], row["action_index"]))
    gap_paths = (paired_paths[ranked[0]["action_index"]]
                 - paired_paths[ranked[1]["action_index"]]) if len(ranked) > 1 else None
    evaluation = dict(baseline_utility=float(baseline_paths.mean()),
                      baseline_standard_error=float(np.std(baseline_paths, ddof=1)/np.sqrt(n_paths)),
                      actions=results, n_paths=n_paths, new_physical_calls=0,
                      standard_error_scope=(
                          "independent evaluation paths conditional on saved fantasies and sets"),
                      top_gap_paired_mcse=(float(np.std(gap_paths, ddof=1)/np.sqrt(n_paths))
                                           if gap_paths is not None else None))
    if weights is not None:
        evaluation["fantasy_weights"] = weights.tolist()
        evaluation["standard_error_scope"] = (
            "independent evaluation paths conditional on this weighted fantasy batch")

    if fixed_contrast is not None:
        first, second = map(int, fixed_contrast)
        evaluation["fixed_contrast"] = paired_path_contrast(paired_paths, first, second)
    if preselected_type_pair is not None:
        new, repeat = map(int, preselected_type_pair)
        by_index = {row["action_index"]: row for row in results}
        if by_index[new]["type"] != "new" or by_index[repeat]["type"] != "repeat":
            raise ValueError("preselected type contrast requires new then repeat")
        evaluation["preselected_new_vs_repeat"] = paired_path_contrast(
            paired_paths, new, repeat)
    if return_path_gains:
        evaluation["paired_paths_by_action"] = paired_paths
    return evaluation


def paired_path_contrast(paired_paths, first, second):
    """Difference and MCSE using the same independent paths for both actions."""
    difference = np.asarray(paired_paths[first]) - np.asarray(paired_paths[second])
    return dict(first_action=first, second_action=second,
                difference=float(difference.mean()),
                paired_mcse=float(np.std(difference, ddof=1)/np.sqrt(len(difference))))


def summarize_evaluation(evaluation, pool, metric="paired_gain"):
    rows = evaluation.get("actions", evaluation.get("actions_ranked"))
    ranked = sorted(rows, key=lambda row: (-row[metric], row["action_index"]))
    top = ranked[0]
    return dict(leading_index=top["action_index"], leading_design=pool[top["action_index"]],
                leading_type=top["type"], top_gain=top[metric],
                top_mcse=top[f"{metric}_standard_error"],
                top_gap=top[metric]-ranked[1][metric],
                top_gap_paired_mcse=(evaluation["top_gap_paired_mcse"]
                                     if "top_gap_paired_mcse" in evaluation else
                                     evaluation["rankings"][metric]["top_gap_paired_mcse"]),
                runner_up_index=ranked[1]["action_index"])


def run(state_name, prior_folder, output, *, n_paths=32, n_fantasies=4,
        evaluation_paths=256, seed=2026092812):
    state, actions, b_parameters, prior_file = prepare(state_name, prior_folder)
    source = Path(state["source"])
    history_x, history_designs, g = learning_g(source, state["learning_calls"])
    g0 = fit_constraint_risk(history_x, history_designs, g,
                             residual=False, heteroscedastic=False)
    if not g0.diagnostics["converged"] or g0.diagnostics["training_replicates"] != len(g):
        raise RuntimeError("G0 fit did not converge on the complete learning prefix")
    h_mean, h_covariance, sigma = standardized_g0_moments(g0.predict(state["normalized"]))
    g_parameters = {**b_parameters, "risk_mean": h_mean, "risk_covariance": h_covariance}
    labels = {row["action_index"]: row["type"] for row in actions}
    b_selection = conditional_path_kg(
        **b_parameters, rng=np.random.default_rng(seed),
        fantasy_rng=np.random.default_rng(seed+1), n_paths=n_paths,
        n_fantasies=n_fantasies, set_scoring="explicit",
        terminal_selector=greedy_terminal_selection_active, **TERMINAL_SETTINGS)
    for row in b_selection["actions"]:
        row["type"] = labels[row["action_index"]]
    g_selection = continuous_path_kg(
        **g_parameters, selection_rng=np.random.default_rng(seed),
        fantasy_rng=np.random.default_rng(seed+1), sigma=sigma,
        n_paths=n_paths, n_fantasies=n_fantasies, **TERMINAL_SETTINGS)
    for row in g_selection["actions"]:
        row["type"] = labels[row["action_index"]]
    for b_row, g_row in zip(b_selection["actions"], g_selection["actions"]):
        if b_row["action_index"] != g_row["action_index"]:
            raise ValueError("paired policies lost the fixed action order")
        np.testing.assert_array_equal(b_row["fantasy_objective_observations"],
                                      g_row["fantasy_objective_observations"])
    # Separate streams and fresh latent paths: selection samples cannot score themselves.
    b_evaluation = evaluate_saved_sets(
        **b_parameters, saved_calculation={**b_selection,
                                          "actions_ranked": b_selection["actions"]},
        rng=np.random.default_rng(seed+2), n_paths=evaluation_paths,
        **TERMINAL_SETTINGS)
    g_evaluation = evaluate_continuous_sets(
        **g_parameters, saved=g_selection, rng=np.random.default_rng(seed+2),
        sigma=sigma, n_paths=evaluation_paths, **TERMINAL_SETTINGS)
    result = dict(state=state_name, source=str(source), prior_result_file=str(prior_file),
                  learning_calls=len(g), learning_designs=state["learning_designs"],
                  pool_size=len(state["pool"]), actions=actions,
                  settings=dict(n_paths=n_paths, n_fantasies=n_fantasies,
                                evaluation_paths=evaluation_paths, seed=seed,
                                terminal=TERMINAL_SETTINGS),
                  g0_noise_sd=sigma, g0_diagnostics=g0.diagnostics,
                  b_selection=b_selection, g0_selection=g_selection,
                  b_evaluation=b_evaluation, g0_evaluation=g_evaluation,
                  b_leader=summarize_evaluation(b_evaluation, state["pool"]),
                  g0_leader=summarize_evaluation(g_evaluation, state["pool"]),
                  new_physical_calls=0)
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--state", default="RZDT5_isotropic")
    parser.add_argument("--prior", type=Path, default=PRIOR_DIAGNOSTIC)
    parser.add_argument("--paths", type=int, default=32)
    parser.add_argument("--fantasies", type=int, default=4)
    parser.add_argument("--evaluation-paths", type=int, default=256)
    parser.add_argument("--seed", type=int, default=2026092812)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = run(args.state, args.prior, args.output, n_paths=args.paths,
                 n_fantasies=args.fantasies, evaluation_paths=args.evaluation_paths,
                 seed=args.seed)
    print(json.dumps({key: result[key] for key in
                      ("state", "learning_calls", "pool_size", "b_leader",
                       "g0_leader", "new_physical_calls")}), flush=True)


if __name__ == "__main__":
    main()
